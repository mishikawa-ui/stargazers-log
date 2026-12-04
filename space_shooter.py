import math
import random
from array import array

import pygame

# A self-contained Pygame arcade shooter. No external assets are required.
# The constants below define audio timing, screen layout, gameplay tuning, colors,
# enemy stats, upgrade prices, difficulty modifiers, and victory-wave targets.

MUSIC_SAMPLE_RATE = 22050
MUSIC_TEMPO = 96
MUSIC_BEAT_DURATION = 60.0 / MUSIC_TEMPO
MUSIC_BAR_DURATION = MUSIC_BEAT_DURATION * 4
MUSIC_LOOP_BARS = 4
MUSIC_LOOP_DURATION = MUSIC_BAR_DURATION * MUSIC_LOOP_BARS
MUSIC_VOLUME = 0.22

SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 720
PLAY_WIDTH = 760
HUD_HEIGHT = 78
SIDEBAR_X = 775
FPS = 60
PLAYER_Y = 625
PLAY_LANE_COUNT = 8
PLAYER_BULLET_BASE_SPEED = 820.0
PLAYER_BULLET_SPEED_UPGRADES = [
    (120, 75),
    (160, 150),
    (200, 250),
    (240, 375),
    (300, 550),
]
HEART_DROP_CHANCE = 0.12
HEART_HEAL_AMOUNT = 20

BLACK = (5, 7, 18)
WHITE = (238, 244, 255)
CYAN = (67, 226, 255)
GREEN = (85, 255, 143)
RED = (255, 83, 100)
GOLD = (255, 211, 76)
MUTED = (145, 164, 190)
PANEL = (13, 22, 42)

ENEMY_TYPES = {
    "Basic": {
        "size": (42, 36), "health": 30, "speed": 78, "coins": 10,
        "leak_damage": 12, "fire_rate": 0,
        "variants": [(63, 163, 255), (70, 229, 135), (184, 105, 255)],
    },
    "Fast": {
        "size": (36, 30), "health": 20, "speed": 150, "coins": 15,
        "leak_damage": 10, "fire_rate": 0,
        "variants": [(255, 229, 74), (255, 148, 61), (255, 103, 174)],
    },
    "Tank": {
        "size": (58, 46), "health": 110, "speed": 38, "coins": 30,
        "leak_damage": 22, "fire_rate": 0,
        "variants": [(143, 157, 170), (156, 101, 68), (227, 234, 241)],
    },
    "Shooter": {
        "size": (48, 40), "health": 50, "speed": 70, "coins": 25,
        "leak_damage": 15, "fire_rate": 1.55,
        "variants": [(255, 78, 83), (255, 142, 67), (255, 102, 169)],
    },
    "Boss": {
        "size": (128, 72), "health": 420, "speed": 34, "coins": 100,
        "leak_damage": 38, "fire_rate": 0.82,
        "variants": [(255, 199, 45), (238, 67, 191), (190, 207, 224)],
    },
}

DAMAGE_UPGRADES = [
    (5, 50),
    (10, 100),
    (15, 200),
    (25, 350),
    (40, 500),
]

HEALTH_UPGRADES = [
    (25, 50),
    (25, 100),
    (50, 200),
    (75, 350),
    (100, 500),
]

REPAIR_AMOUNT = 35
REPAIR_COST = 50
EXTRA_LIFE_COST = 250
MAX_EXTRA_LIVES = 3
BONUS_SHIP_REWARD = 250
BONUS_SHIP_SCORE = 2500
BONUS_SHIP_INTERVAL = (14.0, 22.0)

DIFFICULTIES = {
    "Easy": {"enemy_speed": 1.25, "enemy_health": 0.85, "spawn_rate": 1.0, "fire_rate": 0.8, "bullet_speed": 1.0},
    "Medium": {"enemy_speed": 1.55, "enemy_health": 1.0, "spawn_rate": 1.3, "fire_rate": 1.0, "bullet_speed": 1.2},
    "Hard": {"enemy_speed": 1.9, "enemy_health": 1.25, "spawn_rate": 1.6, "fire_rate": 1.25, "bullet_speed": 1.45},
}


# Build the looping soundtrack directly as PCM samples so no music asset is needed.
def create_background_music():
    """Synthesize a gentle looping space-synth track as signed 16-bit stereo audio."""
    melody = [
        659.25, 0, 783.99, 0, 880.00, 0, 783.99, 0,
        659.25, 0, 587.33, 0, 523.25, 0, 587.33, 0,
        587.33, 0, 659.25, 0, 783.99, 0, 659.25, 0,
        523.25, 0, 587.33, 0, 659.25, 0, 523.25, 0,
    ]
    bass_notes = [110.00, 82.41, 98.00, 73.42]
    chords = [
        (220.00, 261.63, 329.63),
        (164.81, 196.00, 246.94),
        (196.00, 246.94, 293.66),
        (146.83, 174.61, 220.00),
    ]
    eighth_note_duration = MUSIC_BEAT_DURATION / 2
    sample_count = int(MUSIC_SAMPLE_RATE * MUSIC_LOOP_DURATION)
    samples = array("h")

    for sample_index in range(sample_count):
        time_seconds = sample_index / MUSIC_SAMPLE_RATE
        bar_position = time_seconds % MUSIC_BAR_DURATION
        bar_index = int(time_seconds / MUSIC_BAR_DURATION) % MUSIC_LOOP_BARS
        melody_index = int(time_seconds / eighth_note_duration) % len(melody)
        melody_frequency = melody[melody_index]
        note_position = time_seconds % eighth_note_duration
        note_envelope = max(0.0, min(1.0, note_position / 0.025, (eighth_note_duration - note_position) / 0.04))
        bass_envelope = max(0.0, min(1.0, bar_position / 0.04, (MUSIC_BAR_DURATION - bar_position) / 0.08))

        pad = sum(math.sin(2 * math.pi * frequency * time_seconds) for frequency in chords[bar_index]) / 3
        bass = math.sin(2 * math.pi * bass_notes[bar_index] * time_seconds) * bass_envelope
        lead = 0.0
        if melody_frequency:
            lead_phase = 2 * math.pi * melody_frequency * time_seconds
            lead = (math.sin(lead_phase) + 0.22 * math.sin(lead_phase * 2)) * note_envelope

        amplitude = max(-1.0, min(1.0, 0.07 * pad + 0.20 * bass + 0.13 * lead))
        sample = int(amplitude * 32767)
        samples.append(sample)
        samples.append(sample)

    return samples.tobytes()


# Difficulty-specific wave totals determine when each run is won.
WIN_WAVES = {"Easy": 15, "Medium": 20, "Hard": 20}


# Gameplay and sprite helpers shared by the game objects below.
def lane_center(lane_index):
    """Return the horizontal center of a playfield movement lane."""
    return (lane_index + 0.5) * PLAY_WIDTH / PLAY_LANE_COUNT


# Convert small character grids into scaled pixel-art sprites.
def create_pixel_sprite(pattern, base_color, size):
    """Build and scale a crisp, asset-free sprite from a tiny pixel grid."""
    width = max(len(row) for row in pattern)
    height = len(pattern)
    dark = tuple(channel * 2 // 5 for channel in base_color)
    light = tuple(min(255, channel + 65) for channel in base_color)
    palette = {
        "X": base_color,
        "D": dark,
        "L": light,
        "C": (171, 244, 255),
        "I": (19, 27, 44),
        "O": (255, 166, 67),
        "R": (255, 91, 109),
    }
    sprite = pygame.Surface((width, height), pygame.SRCALPHA)
    for y, row in enumerate(pattern):
        x_offset = (width - len(row)) // 2
        for x, pixel in enumerate(row):
            color = palette.get(pixel)
            if color is not None:
                sprite.set_at((x_offset + x, y), color)
    return pygame.transform.scale(sprite, size).convert_alpha()


# Character grids define the three player-ship tiers and each enemy's pixel-art look.
SHIP_PATTERNS = {
    1: [
        ".......L........",
        ".......X........",
        "......XXX.......",
        "......XCX.......",
        ".....DXXXD......",
        "....DXXXXXD....",
        "...DXXXXXXXD...",
        "..DXXX.XXXD..",
        ".DXXX..X..XXXD.",
        "DXXX...X...XXXD",
        "XX....XXX....XX",
        "......XXX.......",
        "......XXX.......",
        "......OOO.......",
        "......O.O.......",
        ".......O........",
    ],
    2: [
        ".......L........",
        ".......X........",
        "......XXX.......",
        "......XCX.......",
        ".....DXXXD......",
        "...DDXXXXXDD....",
        "..DXXXXXXXXXD...",
        ".DXXX.XXX.XXXD..",
        "DXXX..XXX..XXXD.",
        "XXXX..XXX..XXXX.",
        "XX....XXX....XX.",
        "......XXX.......",
        ".....XOXOX......",
        "....OOX.XOO.....",
        "....O.X.X.O.....",
        "......O.O.......",
    ],
    3: [
        ".......L........",
        ".......X........",
        "......XXX.......",
        "......XCX.......",
        ".....DXXXD......",
        "..DDXXXXXXXDD...",
        ".DXXXXXXXXXXXD..",
        "DXXX.XXXXX.XXXD.",
        "XXXX.XXXXX.XXXX.",
        "XXXX.XXXXX.XXXX.",
        "XXX..XXXXX..XXX.",
        "XX...XXXXX...XX.",
        ".XX..XX.XX..XX..",
        ".XXO.XX.XX.OXX..",
        "..OO.XX.XX.OO...",
        "...O.O...O.O....",
    ],
}


ENEMY_PATTERNS = {
    "Basic": [
        "....DDDDDD....",
        "...DXXXXXXD...",
        "..DXXXXXXXXD..",
        ".DXX..CC..XXD.",
        "DXXX..CC..XXXD",
        "DXXXXXXXXXXXXD",
        "XX..XXXXXXXX..XX",
        "....XX....XX....",
        "...XX......XX...",
        "..XX........XX..",
    ],
    "Fast": [
        ".......L.......",
        "......XXX......",
        ".....XXXXX.....",
        "....XXXXXXX....",
        "...XXXXXXXXX...",
        "..XXXXXXXXXXX..",
        ".XXX.XXXXX.XXX.",
        "XX...XXX...XX",
        ".....XXX.....",
        "....XX.XX....",
    ],
    "Tank": [
        "...DDDDDDDD...",
        "..DXXXXXXXXD..",
        ".DXXXXXXXXXXD.",
        "DXXDXXXXXXDXXD",
        "DXXDXXCCXXDXXD",
        "DXXXXXXXXXXXXD",
        "DXXDXXXXXXDXXD",
        "DXXXXXXXXXXXXD",
        ".DXXXXXXXXXXD.",
        "..DDXX..XXDD..",
        "..OO......OO..",
    ],
    "Shooter": [
        ".......D.......",
        "......XXX......",
        ".....XXXXX.....",
        "....XXCCCXX....",
        "...XXXXXXXXX...",
        "..XX..XXX..XX..",
        ".XX...XXX...XX.",
        "XX....XXX....XX",
        "......XXX......",
        ".....XOXOX.....",
    ],
    "Boss": [
        "......DDDD......",
        "...DDDXXXXDDD...",
        "..DXXXXXXXXXXD..",
        ".DXX..XXXX..XXD.",
        "DXXX..XCCX..XXXD",
        "DXXXXXXXXXXXXXXD",
        "XX..XXXXXXXX..XX",
        "....XX.XX.XX....",
        "...XX..XX..XX...",
        "..XX...XX...XX..",
    ],
}


def create_ship_sprite(level):
    """Create one of the three pixel-art ship tiers based on the supplied references."""
    return create_pixel_sprite(SHIP_PATTERNS[level], (204, 225, 237), (64, 72))


def create_enemy_sprite(kind, color, size):
    """Create a color variant of a pixel-art enemy category."""
    return create_pixel_sprite(ENEMY_PATTERNS[kind], color, size)


# Lightweight world objects: background stars, projectiles, and collectible health.
class Star:
    def __init__(self):
        self.x = random.randrange(PLAY_WIDTH)
        self.y = random.randrange(SCREEN_HEIGHT)
        self.speed = random.uniform(35, 190)
        self.size = random.choice((1, 1, 1, 2))
        self.brightness = random.randint(110, 245)

    def update(self, dt):
        self.y += self.speed * dt
        if self.y >= SCREEN_HEIGHT:
            self.y = random.randint(-25, -2)
            self.x = random.randrange(PLAY_WIDTH)

    def draw(self, screen):
        color = (self.brightness, self.brightness, min(255, self.brightness + 8))
        pygame.draw.circle(screen, color, (int(self.x), int(self.y)), self.size)


class PlayerBullet:
    def __init__(self, x, y, speed=PLAYER_BULLET_BASE_SPEED):
        self.x = float(x)
        self.y = float(y)
        self.speed = float(speed)
        self.width = 5
        self.height = 19

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.width / 2), int(self.y), self.width, self.height)

    def update(self, dt):
        self.y -= self.speed * dt

    def draw(self, screen):
        pygame.draw.rect(screen, (62, 239, 255), self.rect, border_radius=2)
        pygame.draw.rect(screen, WHITE, (self.rect.x + 1, self.rect.y + 2, 2, 10), border_radius=1)


class EnemyBullet:
    def __init__(self, x, y, speed):
        self.x = float(x)
        self.y = float(y)
        self.speed = float(speed)
        self.width = 7
        self.height = 14

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.width / 2), int(self.y), self.width, self.height)

    def update(self, dt):
        self.y += self.speed * dt

    def draw(self, screen):
        pygame.draw.rect(screen, (255, 91, 116), self.rect, border_radius=3)
        pygame.draw.rect(screen, (255, 208, 218), (self.rect.x + 2, self.rect.y + 2, 3, 5), border_radius=2)


class HealthPickup:
    """A falling heart that restores a small amount of hull health."""

    def __init__(self, x, y):
        """Create a heart pickup at the defeated enemy's position."""
        self.x = float(x)
        self.y = float(y)
        self.size = 24
        self.speed = 105.0

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.size / 2), int(self.y - self.size / 2), self.size, self.size)

    def update(self, dt):
        """Move the pickup down the playfield."""
        self.y += self.speed * dt

    def draw(self, screen):
        """Draw the heart-shaped health pickup."""
        center_x = int(self.x)
        center_y = int(self.y)
        color = (255, 83, 125)
        pygame.draw.circle(screen, color, (center_x - 5, center_y - 3), 7)
        pygame.draw.circle(screen, color, (center_x + 5, center_y - 3), 7)
        pygame.draw.polygon(screen, color, [
            (center_x - 11, center_y), (center_x + 11, center_y),
            (center_x, center_y + 12),
        ])
        pygame.draw.rect(screen, WHITE, (center_x - 2, center_y - 7, 4, 12), border_radius=1)
        pygame.draw.rect(screen, WHITE, (center_x - 6, center_y - 3, 12, 4), border_radius=1)


# Enemies scale with wave and difficulty, move in lanes, and some fire back.
class Enemy:
    def __init__(self, kind, x, y, wave, variant_sprites, difficulty):
        self.kind = kind
        definition = ENEMY_TYPES[kind]
        self.width, self.height = definition["size"]
        self.x = float(x)
        self.y = float(y)
        self.max_health = max(1, int(definition["health"] * (1.0 + min(wave - 1, 18) * 0.045) * difficulty["enemy_health"]))
        self.health = self.max_health
        self.speed = definition["speed"] * (1.0 + min(wave - 1, 15) * 0.025) * difficulty["enemy_speed"]
        self.coins = definition["coins"]
        self.leak_damage = definition["leak_damage"]
        self.fire_rate = definition["fire_rate"] / difficulty["fire_rate"] if definition["fire_rate"] else 0
        self.fire_timer = random.uniform(0.35, max(0.5, self.fire_rate)) if self.fire_rate else 0
        self.variant_index = random.randrange(len(definition["variants"]))
        self.color = definition["variants"][self.variant_index]
        self.sprite = variant_sprites[self.variant_index]
        valid_lanes = [
            lane for lane in range(PLAY_LANE_COUNT)
            if self.width / 2 + 8 <= lane_center(lane) <= PLAY_WIDTH - self.width / 2 - 8
        ]
        self.min_lane = min(valid_lanes) if valid_lanes else 0
        self.max_lane = max(valid_lanes) if valid_lanes else PLAY_LANE_COUNT - 1
        self.lane_index = min(
            range(self.min_lane, self.max_lane + 1),
            key=lambda lane: abs(lane_center(lane) - self.x),
        )
        self.x = lane_center(self.lane_index)
        self.lane_change_timer = random.uniform(1.5, 2.6)

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.width / 2), int(self.y), self.width, self.height)

    def update(self, dt, elapsed):
        self.y += self.speed * dt
        if self.kind in ("Shooter", "Boss"):
            self.lane_change_timer -= dt
            if self.lane_change_timer <= 0:
                next_lanes = [lane for lane in (self.lane_index - 1, self.lane_index + 1) if self.min_lane <= lane <= self.max_lane]
                if next_lanes:
                    self.lane_index = random.choice(next_lanes)
                    self.x = lane_center(self.lane_index)
                self.lane_change_timer = random.uniform(1.5, 2.6)
        if self.fire_rate:
            self.fire_timer -= dt

    def should_fire(self):
        if self.fire_rate and self.fire_timer <= 0:
            self.fire_timer = self.fire_rate * random.uniform(0.78, 1.22)
            return True
        return False

    def draw(self, screen):
        rect = self.rect
        screen.blit(self.sprite, rect.topleft)
        bar_y = rect.bottom + 4
        pygame.draw.rect(screen, (50, 27, 40), (rect.x, bar_y, rect.width, 4))
        health_width = int(rect.width * max(0, self.health) / self.max_health)
        if health_width > 0:
            pygame.draw.rect(screen, (94, 255, 137), (rect.x, bar_y, health_width, 4))


# A timed optional target that crosses the screen for a larger reward.
class BonusShip:
    """A fast, high-reward target that periodically crosses the playfield."""

    def __init__(self, direction):
        """Create the bonus ship entering from the selected screen edge."""
        self.width = 88
        self.height = 42
        self.y = HUD_HEIGHT + 34
        self.direction = direction
        self.x = -self.width / 2 if direction > 0 else PLAY_WIDTH + self.width / 2
        self.speed = 155.0
        self.max_health = 120
        self.health = self.max_health

    @property
    def rect(self):
        return pygame.Rect(int(self.x - self.width / 2), int(self.y - self.height / 2), self.width, self.height)

    def update(self, dt):
        """Move the ship and report when it has left the playfield."""
        self.x += self.direction * self.speed * dt
        return self.x < -self.width or self.x > PLAY_WIDTH + self.width

    def draw(self, screen):
        """Draw the ship and its remaining-health bar."""
        def point(local_x, local_y):
            return (int(self.x + local_x * self.direction), int(self.y + local_y))

        pygame.draw.polygon(screen, (255, 191, 55), [
            point(-39, -8), point(13, -9), point(27, -20), point(34, -18),
            point(29, -7), point(44, 0), point(29, 7), point(34, 18),
            point(27, 20), point(13, 9), point(-39, 8), point(-25, 0),
        ])
        pygame.draw.polygon(screen, (255, 239, 163), [
            point(-16, -4), point(18, -4), point(30, 0), point(18, 4), point(-16, 4),
        ])
        pygame.draw.circle(screen, (87, 233, 255), (int(self.x), int(self.y)), 6)
        bar_rect = pygame.Rect(int(self.x - 31), int(self.y - 27), 62, 4)
        pygame.draw.rect(screen, (54, 39, 35), bar_rect)
        health_width = int(bar_rect.width * max(0, self.health) / self.max_health)
        if health_width > 0:
            pygame.draw.rect(screen, GOLD, (bar_rect.x, bar_rect.y, health_width, bar_rect.height))


# Owns game setup, state, simulation, input handling, and all screen rendering.
class SpaceShooter:
    def __init__(self):
        pygame.mixer.pre_init(MUSIC_SAMPLE_RATE, -16, 2, 512)
        pygame.init()
        pygame.display.set_caption("STARFALL // Arcade Defense")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.music_sound = None
        if pygame.mixer.get_init() is not None:
            try:
                self.music_sound = pygame.mixer.Sound(buffer=create_background_music())
                self.music_sound.set_volume(MUSIC_VOLUME)
                self.music_channel = self.music_sound.play(loops=-1)
            except pygame.error:
                self.music_sound = None
        self.font = pygame.font.SysFont("arial", 18)
        self.small_font = pygame.font.SysFont("arial", 14)
        self.large_font = pygame.font.SysFont("arial", 46, bold=True)
        self.title_font = pygame.font.SysFont("arial", 23, bold=True)
        self.text_cache = {}
        self.ship_sprites = [create_ship_sprite(level) for level in (1, 2, 3)]
        self.enemy_sprites = {
            kind: [
                create_enemy_sprite(kind, color, ENEMY_TYPES[kind]["size"])
                for color in ENEMY_TYPES[kind]["variants"]
            ]
            for kind in ENEMY_TYPES
        }
        self.background = pygame.Surface((PLAY_WIDTH, SCREEN_HEIGHT)).convert()
        self.background.fill(BLACK)
        for _ in range(65):
            star_x = random.randrange(PLAY_WIDTH)
            star_y = random.randrange(SCREEN_HEIGHT)
            brightness = random.randint(110, 245)
            star_color = (brightness, brightness, min(255, brightness + 8))
            pygame.draw.circle(self.background, star_color, (star_x, star_y), random.choice((1, 1, 1, 2)))
        self.shop_overlay = pygame.Surface((PLAY_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT), pygame.SRCALPHA)
        self.shop_overlay.fill((0, 0, 0, 180))
        self.game_over_overlay = pygame.Surface((PLAY_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        self.game_over_overlay.fill((0, 0, 0, 205))
        self.game_state = "menu"
        self.difficulty_index = 1
        self.difficulty_name = list(DIFFICULTIES)[self.difficulty_index]
        self.difficulty = DIFFICULTIES[self.difficulty_name]
        self.running = True
        self.reset_run()

    # Reset per-run state and immediately prepare the first wave.
    def reset_run(self):
        self.difficulty_name = list(DIFFICULTIES)[self.difficulty_index]
        self.difficulty = DIFFICULTIES[self.difficulty_name]
        self.player_lane = PLAY_LANE_COUNT // 2
        self.player_x = lane_center(self.player_lane)
        self.health = 100
        self.max_health = 100
        self.damage = 10
        self.player_bullet_speed = PLAYER_BULLET_BASE_SPEED
        self.player_bullet_speed_upgrade_level = 0
        self.coins = 200 if self.difficulty_name == "Hard" else 0
        self.score = 0
        self.damage_upgrade_level = 0
        self.health_upgrade_level = 0
        self.extra_lives = 0
        self.guaranteed_heart_dropped_this_wave = False
        self.health_pickups = []
        self.kills = {kind: 0 for kind in ENEMY_TYPES}
        self.player_bullets = []
        self.enemy_bullets = []
        self.enemies = []
        self.bonus_ship = None
        self.bonus_ship_timer = random.uniform(*BONUS_SHIP_INTERVAL)
        self.shot_cooldown = 0
        self.damage_cooldown = 0
        self.elapsed = 0
        self.wave = 0
        self.pending_spawns = []
        self.spawn_timer = 0
        self.intermission = 0
        self.shop_open = False
        self.notice = ""
        self.notice_timer = 0
        self.start_wave()

    def begin_run(self):
        self.reset_run()
        self.game_state = "playing"


    # Advance wave progression, queue enemies, and trigger victory at the cap.
    def start_wave(self):
        self.wave += 1
        self.guaranteed_heart_dropped_this_wave = False
        self.intermission = 0
        if self.wave > WIN_WAVES[self.difficulty_name]:
            self.wave = WIN_WAVES[self.difficulty_name]
            self.pending_spawns = []
            self.game_state = "won"
            self.set_notice("Victory! Wave " + str(self.wave) + " cleared.")
            return
        enemy_count = min(4 + self.wave * 2, 18)
        self.pending_spawns = [self.pick_enemy_type() for _ in range(enemy_count)]
        if self.wave % 5 == 0:
            self.pending_spawns.append("Boss")
        self.spawn_timer = 0.65


    def pick_enemy_type(self):
        if self.wave == 1:
            return random.choices(["Basic", "Fast", "Shooter"], weights=[65, 20, 15])[0]
        return random.choices(
            ["Basic", "Fast", "Tank", "Shooter"],
            weights=[36, 22, 17, 25],
        )[0]

    def set_notice(self, text):
        self.notice = text
        self.notice_timer = 2.0

    # Apply shop purchases after validating stock limits and available coins.
    def buy_upgrade(self, category):
        """Purchase an affordable run upgrade, repair, or reserve life."""
        if category == "damage":
            level = self.damage_upgrade_level
            upgrades = DAMAGE_UPGRADES
            if level >= len(upgrades):
                self.set_notice("Laser damage is already MAXED.")
                return
            amount, price = upgrades[level]
            if self.coins < price:
                self.set_notice("Not enough coins for that upgrade.")
                return
            self.coins -= price
            self.damage += amount
            self.damage_upgrade_level += 1
            self.set_notice("Laser damage increased to " + str(self.damage) + ".")
        elif category == "laser_speed":
            level = self.player_bullet_speed_upgrade_level
            if level >= len(PLAYER_BULLET_SPEED_UPGRADES):
                self.set_notice("Laser speed is already MAXED.")
                return
            amount, price = PLAYER_BULLET_SPEED_UPGRADES[level]
            if self.coins < price:
                self.set_notice("Not enough coins for a laser-speed upgrade.")
                return
            self.coins -= price
            self.player_bullet_speed += amount
            self.player_bullet_speed_upgrade_level += 1
            self.set_notice("Laser speed increased to " + str(int(self.player_bullet_speed)) + ".")
        elif category == "health":
            level = self.health_upgrade_level
            if level >= len(HEALTH_UPGRADES):
                self.set_notice("Maximum hull is already MAXED.")
                return
            amount, price = HEALTH_UPGRADES[level]
            if self.coins < price:
                self.set_notice("Not enough coins for that upgrade.")
                return
            self.coins -= price
            self.max_health += amount
            self.health_upgrade_level += 1
            self.set_notice("Maximum hull increased to " + str(self.max_health) + ". Buy a repair to restore health.")
        elif category == "repair":
            if self.health >= self.max_health:
                self.set_notice("Your hull is already fully repaired.")
                return
            if self.coins < REPAIR_COST:
                self.set_notice("Not enough coins for a hull repair.")
                return
            self.coins -= REPAIR_COST
            self.health = min(self.max_health, self.health + REPAIR_AMOUNT)
            self.set_notice("Hull repaired to " + str(self.health) + "/" + str(self.max_health) + ".")
        elif category == "life":
            if self.extra_lives >= MAX_EXTRA_LIVES:
                self.set_notice("You already have the maximum reserve lives.")
                return
            if self.coins < EXTRA_LIFE_COST:
                self.set_notice("Not enough coins for an extra life.")
                return
            self.coins -= EXTRA_LIFE_COST
            self.extra_lives += 1
            self.set_notice("Reserve life purchased. Extra lives: " + str(self.extra_lives) + ".")


    def restore_from_extra_life(self):
        """Consume one purchased life when the ship's health reaches zero."""
        if self.health > 0 or self.extra_lives <= 0:
            return
        self.extra_lives -= 1
        self.health = self.max_health
        self.enemy_bullets.clear()
        self.player_bullets.clear()
        self.damage_cooldown = 1.5
        self.set_notice("Reserve life used. Extra lives remaining: " + str(self.extra_lives) + ".")

    # Translate window and keyboard events into menu, movement, and shop actions.
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if self.game_state == "menu":
                    if event.key in (pygame.K_LEFT, pygame.K_a):
                        self.difficulty_index = (self.difficulty_index - 1) % len(DIFFICULTIES)
                        self.difficulty_name = list(DIFFICULTIES)[self.difficulty_index]
                        self.difficulty = DIFFICULTIES[self.difficulty_name]
                    elif event.key in (pygame.K_RIGHT, pygame.K_d):
                        self.difficulty_index = (self.difficulty_index + 1) % len(DIFFICULTIES)
                        self.difficulty_name = list(DIFFICULTIES)[self.difficulty_index]
                        self.difficulty = DIFFICULTIES[self.difficulty_name]
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        self.begin_run()
                    continue

                if self.game_state == "won":
                    if event.key in (pygame.K_r, pygame.K_SPACE):
                        self.begin_run()
                    continue

                if self.health <= 0:
                    if event.key in (pygame.K_r, pygame.K_SPACE):
                        self.begin_run()
                    continue
                if not self.shop_open and event.key in (pygame.K_LEFT, pygame.K_a):
                    self.player_lane = max(0, self.player_lane - 1)
                    self.player_x = lane_center(self.player_lane)
                elif not self.shop_open and event.key in (pygame.K_RIGHT, pygame.K_d):
                    self.player_lane = min(PLAY_LANE_COUNT - 1, self.player_lane + 1)
                    self.player_x = lane_center(self.player_lane)
                elif event.key == pygame.K_e:
                    self.shop_open = True
                elif event.key in (pygame.K_q, pygame.K_ESCAPE):
                    self.shop_open = False
                elif self.shop_open and event.key == pygame.K_1:
                    self.buy_upgrade("damage")
                elif self.shop_open and event.key == pygame.K_2:
                    self.buy_upgrade("health")
                elif self.shop_open and event.key == pygame.K_3:
                    self.buy_upgrade("repair")
                elif self.shop_open and event.key == pygame.K_4:
                    self.buy_upgrade("life")
                elif self.shop_open and event.key == pygame.K_5:
                    self.buy_upgrade("laser_speed")


    # Choose an open lane near the top of the playfield for a new enemy.
    def spawn_enemy(self, kind):
        width, _ = ENEMY_TYPES[kind]["size"]
        valid_lanes = [
            lane for lane in range(PLAY_LANE_COUNT)
            if width / 2 + 8 <= lane_center(lane) <= PLAY_WIDTH - width / 2 - 8
        ]
        random.shuffle(valid_lanes)
        candidate = lane_center(valid_lanes[0])
        for lane in valid_lanes:
            candidate = lane_center(lane)
            clear = all(
                enemy.y >= HUD_HEIGHT + 85
                or abs(enemy.x - candidate) >= (enemy.width + width) * 0.65
                for enemy in self.enemies
            )
            if clear:
                break
        self.enemies.append(Enemy(kind, candidate, HUD_HEIGHT + 12, self.wave, self.enemy_sprites[kind], self.difficulty))

    # Advance combat, collisions, rewards, pickups, and wave timing for one frame.
    def update(self, dt):
        if self.game_state != "playing" or self.health <= 0 or self.shop_open:
            return

        self.elapsed += dt
        self.shot_cooldown = max(0, self.shot_cooldown - dt)
        self.damage_cooldown = max(0, self.damage_cooldown - dt)
        self.notice_timer = max(0, self.notice_timer - dt)

        if self.bonus_ship is None:
            self.bonus_ship_timer -= dt
            if self.bonus_ship_timer <= 0:
                direction = random.choice((-1, 1))
                self.bonus_ship = BonusShip(direction)
                self.bonus_ship_timer = random.uniform(*BONUS_SHIP_INTERVAL)
        elif self.bonus_ship.update(dt):
            self.bonus_ship = None

        keys = pygame.key.get_pressed()
        if keys[pygame.K_SPACE] and self.shot_cooldown <= 0 and len(self.player_bullets) < 28:
            self.player_bullets.append(PlayerBullet(self.player_x, PLAYER_Y - 29, self.player_bullet_speed))
            self.shot_cooldown = 0.15

        if self.pending_spawns:
            self.spawn_timer -= dt
            if self.spawn_timer <= 0:
                self.spawn_enemy(self.pending_spawns.pop(0))
                self.spawn_timer = max(0.28, (0.68 - self.wave * 0.015) / self.difficulty["spawn_rate"])

        for enemy in self.enemies:
            enemy.update(dt, self.elapsed)
            if enemy.should_fire() and len(self.enemy_bullets) < 40:
                fire_speed = (320 + min(self.wave * 6, 120)) * self.difficulty["bullet_speed"]
                self.enemy_bullets.append(EnemyBullet(enemy.x, enemy.y + enemy.height, fire_speed))

        remaining_player_bullets = []
        for bullet in self.player_bullets:
            bullet.update(dt)
            if bullet.y + bullet.height < HUD_HEIGHT:
                continue
            hit_enemy = False
            bullet_rect = bullet.rect
            if self.bonus_ship is not None and bullet_rect.colliderect(self.bonus_ship.rect):
                self.bonus_ship.health -= self.damage
                hit_enemy = True
                if self.bonus_ship.health <= 0:
                    self.coins += BONUS_SHIP_REWARD
                    self.score += BONUS_SHIP_SCORE
                    self.bonus_ship = None
            if not hit_enemy:
                for enemy in self.enemies:
                    if bullet_rect.colliderect(enemy.rect):
                        enemy.health -= self.damage
                        hit_enemy = True
                        break
            if not hit_enemy:
                remaining_player_bullets.append(bullet)
        self.player_bullets = remaining_player_bullets

        survivors = []
        for enemy in self.enemies:
            if enemy.health <= 0:
                self.coins += enemy.coins
                self.score += enemy.coins * 10
                self.kills[enemy.kind] += 1
                guaranteed_drop = not self.guaranteed_heart_dropped_this_wave
                if guaranteed_drop or random.random() < HEART_DROP_CHANCE:
                    self.health_pickups.append(HealthPickup(enemy.x, enemy.y + enemy.height / 2))
                    if guaranteed_drop:
                        self.guaranteed_heart_dropped_this_wave = True
            elif enemy.y >= SCREEN_HEIGHT - 18:
                self.health = max(0, self.health - enemy.leak_damage)
            else:
                survivors.append(enemy)
        self.enemies = survivors

        remaining_enemy_bullets = []
        player_rect = pygame.Rect(int(self.player_x - 25), PLAYER_Y - 29, 50, 58)
        for bullet in self.enemy_bullets:
            bullet.update(dt)
            if bullet.y > SCREEN_HEIGHT:
                continue
            if bullet.rect.colliderect(player_rect):
                if self.damage_cooldown <= 0:
                    self.health = max(0, self.health - 12)
                    self.damage_cooldown = 0.65
                continue
            remaining_enemy_bullets.append(bullet)
        self.enemy_bullets = remaining_enemy_bullets
        self.restore_from_extra_life()

        remaining_health_pickups = []
        for pickup in self.health_pickups:
            pickup.update(dt)
            if pickup.rect.colliderect(player_rect):
                old_health = self.health
                self.health = min(self.max_health, self.health + HEART_HEAL_AMOUNT)
                if self.health > old_health:
                    self.set_notice("Heart collected: +" + str(HEART_HEAL_AMOUNT) + " health.")
            elif pickup.y < SCREEN_HEIGHT:
                remaining_health_pickups.append(pickup)
        self.health_pickups = remaining_health_pickups

        if not self.pending_spawns and not self.enemies:
            if not self.guaranteed_heart_dropped_this_wave:
                self.health_pickups.append(HealthPickup(lane_center(random.randrange(PLAY_LANE_COUNT)), HUD_HEIGHT + 18))
                self.guaranteed_heart_dropped_this_wave = True
            if self.intermission <= 0:
                self.intermission = 1.25
            else:
                self.intermission -= dt
                if self.intermission <= 0:
                    self.start_wave()

    # Shared text rendering and screen-specific interface drawing helpers.
    def draw_text(self, text, x, y, color=WHITE, font=None):
        font = font or self.font
        text = str(text)
        key = (text, tuple(color), id(font))
        image = self.text_cache.get(key)
        if image is None:
            image = font.render(text, True, color)
            if len(self.text_cache) >= 512:
                self.text_cache.clear()
            self.text_cache[key] = image
        self.screen.blit(image, (int(x), int(y)))

    # Draw the persistent status bar with hull, upgrades, wave, and currency.
    def draw_hud(self):
        pygame.draw.rect(self.screen, (9, 14, 29), (0, 0, SCREEN_WIDTH, HUD_HEIGHT))
        pygame.draw.line(self.screen, (36, 67, 100), (0, HUD_HEIGHT - 1), (SCREEN_WIDTH, HUD_HEIGHT - 1), 2)
        self.draw_text("STARFALL", 16, 7, CYAN, self.title_font)
        self.draw_text("HEALTH", 17, 43, MUTED, self.small_font)
        bar_x, bar_y, bar_w, bar_h = 78, 46, 165, 13
        pygame.draw.rect(self.screen, (44, 51, 70), (bar_x, bar_y, bar_w, bar_h), border_radius=6)
        health_ratio = max(0, self.health) / max(1, self.max_health)
        health_color = GREEN if health_ratio > 0.35 else RED
        if health_ratio > 0:
            pygame.draw.rect(self.screen, health_color, (bar_x, bar_y, int(bar_w * health_ratio), bar_h), border_radius=6)
        self.draw_text(str(max(0, self.health)) + " / " + str(self.max_health), 250, 42, WHITE, self.small_font)
        self.draw_text("DMG " + str(self.damage), 337, 42, (111, 227, 255), self.small_font)
        self.draw_text("LASER SPD " + str(int(self.player_bullet_speed)), 337, 59, CYAN, self.small_font)
        self.draw_text("WAVE " + str(self.wave), 440, 15, GOLD, self.title_font)
        self.draw_text("COINS  " + str(self.coins), 570, 19, GOLD, self.font)
        self.draw_text("SCORE " + str(self.score), 440, 43, CYAN, self.small_font)
        self.draw_text("E  SHOP", 690, 22, MUTED, self.small_font)
        lives_color = GOLD if self.extra_lives > 0 else MUTED
        self.draw_text("EXTRA LIVES  " + str(self.extra_lives), 816, 22, lives_color, self.small_font)

    # Render the title screen, difficulty selection, and quick control guide.
    def draw_start_screen(self):
        self.screen.blit(self.background, (0, 0))
        pygame.draw.rect(self.screen, (9, 14, 29), (PLAY_WIDTH, 0, SCREEN_WIDTH - PLAY_WIDTH, SCREEN_HEIGHT))
        pygame.draw.line(self.screen, (36, 67, 100), (PLAY_WIDTH, 0), (PLAY_WIDTH, SCREEN_HEIGHT), 2)
        panel = pygame.Rect(58, 82, 644, 548)
        pygame.draw.rect(self.screen, (11, 20, 39), panel, border_radius=16)
        pygame.draw.rect(self.screen, (45, 99, 139), panel, 2, border_radius=16)

        self.draw_text("STARFALL", 232, 110, CYAN, self.large_font)
        self.draw_text("ARCADE SPACE DEFENSE", 257, 164, MUTED, self.font)
        self.screen.blit(self.ship_sprites[2], self.ship_sprites[2].get_rect(center=(380, 264)))
        self.draw_text("CHOOSE YOUR DIFFICULTY", 214, 330, WHITE, self.title_font)

        descriptions = ["Relaxed pace", "Balanced pace", "Fast + tough"]
        option_width = 170
        option_gap = 22
        first_x = 102
        option_y = 378
        for index, name in enumerate(DIFFICULTIES):
            x = first_x + index * (option_width + option_gap)
            selected = index == self.difficulty_index
            color = CYAN if selected else (45, 69, 95)
            rect = pygame.Rect(x, option_y, option_width, 76)
            pygame.draw.rect(self.screen, (18, 34, 58), rect, border_radius=8)
            pygame.draw.rect(self.screen, color, rect, 3 if selected else 1, border_radius=8)
            self.draw_text(name.upper(), x + 43, option_y + 12, color, self.title_font)
            self.draw_text(descriptions[index], x + 28, option_y + 45, WHITE, self.small_font)

        self.draw_text("A / D or LEFT / RIGHT: choose", 229, 490, MUTED, self.font)
        self.draw_text("ENTER or SPACE: start game", 241, 524, GOLD, self.font)
        self.draw_text("Move: A / D switch lanes     Fire: SPACE", 187, 576, WHITE, self.small_font)

        self.draw_text("5 ENEMY CLASSES", SIDEBAR_X, 138, CYAN, self.title_font)
        self.draw_text("Basic  Fast  Tank", SIDEBAR_X, 188, WHITE, self.font)
        self.draw_text("Shooter  Boss", SIDEBAR_X, 218, WHITE, self.font)
        self.draw_text("Upgrade your ship", SIDEBAR_X, 290, GOLD, self.font)
        self.draw_text("Earn coins and buy", SIDEBAR_X, 328, MUTED, self.small_font)
        self.draw_text("damage, hull, speed,", SIDEBAR_X, 348, MUTED, self.small_font)
        self.draw_text("repair, and extra lives.", SIDEBAR_X, 368, MUTED, self.small_font)
        self.draw_text("SHOP: E open  /  ESC close", SIDEBAR_X, 405, WHITE, self.small_font)
        self.draw_text("1 dmg  2 hull  3 repair", SIDEBAR_X, 429, WHITE, self.small_font)
        self.draw_text("4 life  5 laser speed", SIDEBAR_X, 453, GOLD, self.small_font)
        self.draw_text("WIN: Easy 15 / Medium 20", SIDEBAR_X, 493, CYAN, self.small_font)
        self.draw_text("Hard: win at 20 / +200 coins", SIDEBAR_X, 513, MUTED, self.small_font)
        self.draw_text("Bonus ship: +" + str(BONUS_SHIP_SCORE) + " pts", SIDEBAR_X, 535, GOLD, self.small_font)

    # Show enemy kill totals, control hints, and current upgrade levels.
    def draw_sidebar(self):
        pygame.draw.rect(self.screen, (9, 14, 29), (PLAY_WIDTH, HUD_HEIGHT, SCREEN_WIDTH - PLAY_WIDTH, SCREEN_HEIGHT - HUD_HEIGHT))
        pygame.draw.line(self.screen, (36, 67, 100), (PLAY_WIDTH, HUD_HEIGHT), (PLAY_WIDTH, SCREEN_HEIGHT), 2)
        self.draw_text("KILL RECORD", SIDEBAR_X, 103, CYAN, self.title_font)
        pygame.draw.line(self.screen, (42, 66, 95), (SIDEBAR_X, 137), (SCREEN_WIDTH - 18, 137), 1)
        colors = {
            "Basic": (99, 175, 255),
            "Fast": (255, 218, 86),
            "Tank": (183, 193, 203),
            "Shooter": (255, 112, 126),
            "Boss": (238, 130, 234),
        }
        y = 154
        for kind in ENEMY_TYPES:
            pygame.draw.rect(self.screen, colors[kind], (SIDEBAR_X, y + 5, 9, 9), border_radius=2)
            self.draw_text(kind.upper(), SIDEBAR_X + 17, y, MUTED, self.small_font)
            self.draw_text(self.kills[kind], SCREEN_WIDTH - 49, y - 1, WHITE, self.font)
            y += 36

        pygame.draw.line(self.screen, (42, 66, 95), (SIDEBAR_X, y + 5), (SCREEN_WIDTH - 18, y + 5), 1)
        self.draw_text("CONTROLS", SIDEBAR_X, y + 20, CYAN, self.title_font)
        control_lines = [
            ("MOVE", "A / D switch lanes"),
            ("FIRE", "SPACE"),
            ("SHOP", "E open  /  ESC close"),
            ("BUY", "1 dmg  2 hull  3 repair"),
            ("LIFE / SPD", "4 life  5 laser speed"),
        ]
        y += 57
        for label, keys in control_lines:
            self.draw_text(label, SIDEBAR_X, y, MUTED, self.small_font)
            self.draw_text(keys, SIDEBAR_X, y + 16, WHITE, self.small_font)
            y += 44

        pygame.draw.line(self.screen, (42, 66, 95), (SIDEBAR_X, y + 1), (SCREEN_WIDTH - 18, y + 1), 1)
        self.draw_text("UPGRADES", SIDEBAR_X, y + 14, CYAN, self.title_font)
        self.draw_text("Damage  " + str(self.damage_upgrade_level) + "/5", SIDEBAR_X, y + 47, WHITE, self.small_font)
        self.draw_text("Health  " + str(self.health_upgrade_level) + "/5", SIDEBAR_X, y + 68, WHITE, self.small_font)
        self.draw_text("Laser speed  " + str(self.player_bullet_speed_upgrade_level) + "/5", SIDEBAR_X, y + 88, WHITE, self.small_font)

    def draw_player(self):
        if self.damage_cooldown > 0 and int(self.elapsed * 16) % 2 == 0:
            return
        # Progress through the three supplied ship looks as damage upgrades are bought.
        ship_tier = min(2, self.damage_upgrade_level * 3 // len(DAMAGE_UPGRADES))
        ship = self.ship_sprites[ship_tier]
        ship_rect = ship.get_rect(center=(int(self.player_x), PLAYER_Y))
        self.screen.blit(ship, ship_rect)

    def draw_shop_offer(self, y, title, details, available):
        """Draw one offer using yellow when purchasable and gray otherwise."""
        rect = pygame.Rect(88, y, 584, 62)
        border_color = GOLD if available else (75, 86, 107)
        title_color = GOLD if available else (123, 136, 157)
        detail_color = WHITE if available else (112, 124, 143)
        pygame.draw.rect(self.screen, (19, 31, 54), rect, border_radius=8)
        pygame.draw.rect(self.screen, border_color, rect, 2, border_radius=8)
        self.draw_text(title, 106, y + 4, title_color, self.title_font)
        self.draw_text(details, 106, y + 35, detail_color, self.small_font)

    # Present upgrade and repair offers, affordability, notices, and key hints.
    def draw_shop(self):
        self.screen.blit(self.shop_overlay, (0, HUD_HEIGHT))
        panel = pygame.Rect(67, 76, 626, 610)
        pygame.draw.rect(self.screen, (15, 26, 49), panel, border_radius=14)
        pygame.draw.rect(self.screen, (73, 188, 224), panel, 2, border_radius=14)
        self.draw_text("UPGRADE BAY", 92, 87, CYAN, self.large_font)
        self.draw_text("Available coins: " + str(self.coins), 94, 140, GOLD, self.font)
        self.draw_text("Dmg " + str(self.damage) + "  HP " + str(self.health) + "/" + str(self.max_health) + "  Lives " + str(self.extra_lives) + "  Laser " + str(int(self.player_bullet_speed)), 94, 164, WHITE, self.small_font)
        pygame.draw.line(self.screen, (50, 78, 112), (92, 190), (667, 190), 1)

        damage_available = False
        if self.damage_upgrade_level < len(DAMAGE_UPGRADES):
            amount, price = DAMAGE_UPGRADES[self.damage_upgrade_level]
            damage_available = self.coins >= price
            damage_details = "+" + str(amount) + " damage  |  " + str(price) + " coins  |  " + str(self.damage_upgrade_level) + "/5 bought"
        else:
            damage_details = "MAX  |  All five damage upgrades purchased"
        self.draw_shop_offer(202, "1  LASER DAMAGE", damage_details, damage_available)

        hull_available = False
        if self.health_upgrade_level < len(HEALTH_UPGRADES):
            amount, price = HEALTH_UPGRADES[self.health_upgrade_level]
            hull_available = self.coins >= price
            hull_details = "+" + str(amount) + " maximum HP  |  " + str(price) + " coins  |  " + str(self.health_upgrade_level) + "/5 bought"
        else:
            hull_details = "MAX  |  All five maximum-hull upgrades purchased"
        self.draw_shop_offer(270, "2  MAXIMUM HULL", hull_details, hull_available)

        repair_available = self.health < self.max_health and self.coins >= REPAIR_COST
        repair_details = "Restore up to " + str(REPAIR_AMOUNT) + " HP  |  " + str(REPAIR_COST) + " coins  |  current " + str(self.health) + "/" + str(self.max_health)
        if self.health >= self.max_health:
            repair_details = "Hull is full  |  " + str(REPAIR_COST) + " coins"
        self.draw_shop_offer(338, "3  HULL REPAIR", repair_details, repair_available)

        life_available = self.extra_lives < MAX_EXTRA_LIVES and self.coins >= EXTRA_LIFE_COST
        life_details = "+1 reserve life  |  " + str(EXTRA_LIFE_COST) + " coins  |  owned " + str(self.extra_lives) + "/" + str(MAX_EXTRA_LIVES)
        if self.extra_lives >= MAX_EXTRA_LIVES:
            life_details = "MAX  |  You own the maximum reserve lives"
        self.draw_shop_offer(406, "4  EXTRA LIFE", life_details, life_available)

        speed_available = False
        if self.player_bullet_speed_upgrade_level < len(PLAYER_BULLET_SPEED_UPGRADES):
            amount, price = PLAYER_BULLET_SPEED_UPGRADES[self.player_bullet_speed_upgrade_level]
            speed_available = self.coins >= price
            speed_details = "+" + str(amount) + " projectile speed  |  " + str(price) + " coins  |  " + str(self.player_bullet_speed_upgrade_level) + "/5 bought"
        else:
            speed_details = "MAX  |  All five laser-speed upgrades purchased"
        self.draw_shop_offer(474, "5  LASER SPEED", speed_details, speed_available)

        if self.notice_timer > 0:
            self.draw_text(self.notice, 94, 550, GOLD, self.small_font)
        self.draw_text("Press 1–5 to buy  |  ESC or Q to return to battle", 94, 638, MUTED, self.small_font)

    # draw end-of-run summaries for defeat and successful completion.
    def draw_game_over(self):
        self.screen.blit(self.game_over_overlay, (0, 0))
        self.draw_text("GAME OVER", 205, 186, RED, self.large_font)
        self.draw_text("You reached wave " + str(self.wave) + "   |   Score: " + str(self.score) + "   |   Coins: " + str(self.coins), 214, 248, WHITE, self.font)
        self.draw_text("FINAL KILL STATISTICS", 214, 300, CYAN, self.title_font)
        y = 342
        for kind in ENEMY_TYPES:
            self.draw_text(kind, 235, y, MUTED, self.font)
            self.draw_text(self.kills[kind], 525, y, WHITE, self.font)
            y += 34
        self.draw_text("Press SPACE or R to launch a new run", 214, 535, GOLD, self.font)

    def draw_win_screen(self):
        """Show the victory summary after the difficulty's final wave."""
        self.screen.blit(self.game_over_overlay, (0, 0))
        self.draw_text("VICTORY!", 272, 190, GOLD, self.large_font)
        self.draw_text(self.difficulty_name + " cleared at wave " + str(self.wave), 254, 255, WHITE, self.font)
        self.draw_text("Final score: " + str(self.score) + "   |   Coins: " + str(self.coins), 254, 295, CYAN, self.font)
        self.draw_text("Press SPACE or R to launch a new run", 214, 535, GOLD, self.font)

    # Compose the current frame by drawing the playfield, interface, and overlays.
    def draw(self):
        if self.game_state == "menu":
            self.screen.fill(BLACK)
            self.draw_start_screen()
            pygame.display.flip()
            return

        self.screen.fill(BLACK)
        self.screen.blit(self.background, (0, 0))
        self.draw_hud()
        self.draw_sidebar()

        for bullet in self.player_bullets:
            bullet.draw(self.screen)
        for bullet in self.enemy_bullets:
            bullet.draw(self.screen)
        for pickup in self.health_pickups:
            pickup.draw(self.screen)
        for enemy in self.enemies:
            enemy.draw(self.screen)
        if self.bonus_ship is not None:
            self.bonus_ship.draw(self.screen)
            label_x = max(4, min(PLAY_WIDTH - 245, int(self.bonus_ship.x - 120)))
            self.draw_text("BONUS SHIP: " + str(BONUS_SHIP_SCORE) + " PTS +" + str(BONUS_SHIP_REWARD) + " COINS", label_x, HUD_HEIGHT + 1, GOLD, self.small_font)
        self.draw_player()

        if self.pending_spawns and not self.shop_open and self.health > 0:
            self.draw_text("INCOMING: " + str(len(self.pending_spawns)), 17, HUD_HEIGHT + 10, (146, 173, 205), self.small_font)
        elif not self.enemies and not self.pending_spawns and self.health > 0 and not self.shop_open:
            self.draw_text("WAVE CLEAR", 17, HUD_HEIGHT + 10, GOLD, self.small_font)

        if self.shop_open and self.health > 0:
            self.draw_shop()
        if self.game_state == "won":
            self.draw_win_screen()
        elif self.health <= 0:
            self.draw_game_over()
        pygame.display.flip()

    # Run the fixed-rate event, simulation, and rendering cycle until quit.
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


if __name__ == "__main__":
    SpaceShooter().run()

