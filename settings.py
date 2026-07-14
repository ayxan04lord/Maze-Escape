"""
Global game settings and constants.
All tunable parameters live here — no magic numbers scattered through the code.
"""

# ── Window ────────────────────────────────────────────────────────────────────
SCREEN_WIDTH: int = 1280
SCREEN_HEIGHT: int = 720
TITLE: str = "Maze Escape"
TARGET_FPS: int = 60

# ── Raycasting ────────────────────────────────────────────────────────────────
FOV: float = 1.0472          # 60 degrees in radians
HALF_FOV: float = FOV / 2
NUM_RAYS: int = SCREEN_WIDTH // 2   # one ray per 2 pixels → good perf
MAX_DEPTH: int = 20          # maximum ray travel distance (in map units)
HALF_NUM_RAYS: int = NUM_RAYS // 2

DELTA_ANGLE: float = FOV / NUM_RAYS
DIST_TO_PROJ_PLANE: float = HALF_NUM_RAYS / (DELTA_ANGLE and 1) * 0  # computed below

import math
DIST_TO_PROJ_PLANE = HALF_NUM_RAYS / math.tan(HALF_FOV)

# ── Map / Tile ─────────────────────────────────────────────────────────────────
TILE_SIZE: int = 64          # each map cell is 64 × 64 world units
HALF_TILE: int = TILE_SIZE // 2

# ── Player ────────────────────────────────────────────────────────────────────
PLAYER_SPEED: float = 3.0        # world-units per second
PLAYER_ROT_SPEED: float = 2.5    # radians per second (keyboard turn)
MOUSE_SENSITIVITY: float = 0.003 # radians per pixel
PLAYER_RADIUS: float = 20.0      # collision circle radius (world units)
PLAYER_MAX_HEALTH: int = 100
PLAYER_MAX_STAMINA: float = 100.0
PLAYER_STAMINA_DRAIN: float = 30.0   # per second while sprinting
PLAYER_STAMINA_REGEN: float = 15.0   # per second while not sprinting
PLAYER_SPRINT_MULT: float = 1.7      # speed multiplier when sprinting

# ── Flashlight ────────────────────────────────────────────────────────────────
FLASHLIGHT_MAX_BATTERY: float = 100.0
FLASHLIGHT_DRAIN: float = 2.0        # per second when on
FLASHLIGHT_REGEN: float = 0.0        # batteries must be picked up

# ── Rendering ─────────────────────────────────────────────────────────────────
CEILING_COLOR: tuple[int, int, int] = (20, 20, 30)
FLOOR_COLOR: tuple[int, int, int]   = (40, 35, 30)
WALL_BASE_COLOR: tuple[int, int, int] = (180, 140, 100)
SHADE_DISTANCE: float = 8.0   # distance at which walls are fully dark

# ── Enemy ─────────────────────────────────────────────────────────────────────
ENEMY_DEFAULT_HP:     int   = 50
ENEMY_DEFAULT_SPEED:  float = 1.8
ENEMY_DEFAULT_DAMAGE: int   = 10

# ── Audio ─────────────────────────────────────────────────────────────────────
SFX_VOLUME:   float = 0.6
MUSIC_VOLUME: float = 0.4

# ── Save ──────────────────────────────────────────────────────────────────────
SAVE_DIR: str = "saves"
AUTO_SAVE_SLOT: int = 0    # slot used for auto-save on exit

# ── Levels ────────────────────────────────────────────────────────────────────
LEVEL_PATHS: list[str] = [
    "maps/levels/level_01.txt",
    "maps/levels/level_02.txt",
]

# ── Debug ─────────────────────────────────────────────────────────────────────
DEBUG_MODE: bool = False       # show FPS, ray count, etc.
SHOW_MINIMAP: bool = True      # always-on minimap (small, corner)
MINIMAP_SCALE: int = 6         # pixels per map tile in minimap
MINIMAP_ALPHA: int = 160       # transparency 0-255
