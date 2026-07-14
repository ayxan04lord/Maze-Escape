"""
Door  –  interactive tile that can block or allow passage.

Door types
──────────
  normal   – press E to open (no key required)
  red      – requires red key
  blue     – requires blue key
  green    – requires green key
  golden   – requires golden key

Opening a door mutates the GameMap tile to '.' so raycasting stops treating
it as a wall.
"""

from __future__ import annotations
import settings
from maps.map_loader import GameMap

# Distance within which the player can interact with a door
INTERACT_RADIUS: float = settings.TILE_SIZE * 1.2

# Map tile char → door type string
TILE_TO_TYPE: dict[str, str] = {
    "D": "normal",
    "R": "red",
    "B": "blue",
    "G": "green",
    "O": "golden",
}

# Door type → required key colour (None = no key needed)
REQUIRED_KEY: dict[str, str | None] = {
    "normal": None,
    "red":    "red",
    "blue":   "blue",
    "green":  "green",
    "golden": "golden",
}

# Colour to draw the door slice in the 3-D view
DOOR_COLORS: dict[str, tuple[int, int, int]] = {
    "normal": (160, 120, 60 ),
    "red":    (180, 40,  40 ),
    "blue":   (40,  80,  200),
    "green":  (40,  160, 60 ),
    "golden": (200, 170, 0  ),
}


class Door:
    """One door tile in the world."""

    def __init__(self, col: int, row: int, kind: str, game_map: GameMap) -> None:
        self.col = col
        self.row = row
        self.kind = kind          # 'normal', 'red', etc.
        self.open: bool = False
        self._map = game_map

        self.world_x: float = (col + 0.5) * settings.TILE_SIZE
        self.world_y: float = (row + 0.5) * settings.TILE_SIZE
        self.color: tuple[int, int, int] = DOOR_COLORS.get(kind, (140, 100, 50))

    # ── Interaction ───────────────────────────────────────────────────────────

    def is_near(self, px: float, py: float) -> bool:
        """True when the player is within interaction range."""
        if self.open:
            return False
        dx = px - self.world_x
        dy = py - self.world_y
        return (dx * dx + dy * dy) <= INTERACT_RADIUS ** 2

    def try_open(self, inventory) -> bool:
        """
        Attempt to open the door using the player's inventory.
        Returns True on success, False if the required key is missing.
        """
        if self.open:
            return True

        required = REQUIRED_KEY.get(self.kind)
        if required is None:
            # Normal door – always opens
            self._do_open()
            return True
        elif inventory.use_key(required):
            self._do_open()
            return True
        return False

    # ── Internals ─────────────────────────────────────────────────────────────

    def _do_open(self) -> None:
        self.open = True
        # Mutate the map so rays and collision pass through
        self._map.set_tile(self.col, self.row, ".")
