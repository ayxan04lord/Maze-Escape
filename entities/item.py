"""
Item  –  world-space collectible.

Phase 3 additions
─────────────────
  • note_0 … note_3  → readable paper notes
  • exit proximity check handled in Game, not here
"""

from __future__ import annotations
import settings

PICKUP_RADIUS: float = settings.TILE_SIZE * 0.65

# Stat / inventory effects per item kind
ITEM_EFFECTS: dict[str, dict] = {
    "medkit":     {"health":  30},
    "battery":    {"battery": 40},
    "coin":       {"coins":    1},
    "key_red":    {"key_red":  1},
    "key_blue":   {"key_blue": 1},
    "key_green":  {"key_green":1},
    "key_golden": {"key_golden":1},
    "map_piece":  {"map_piece":1},
    "note_0":     {"note": 0},
    "note_1":     {"note": 1},
    "note_2":     {"note": 2},
    "note_3":     {"note": 3},
}

# Minimap dot colours
ITEM_COLORS: dict[str, tuple[int, int, int]] = {
    "medkit":     (220,  60,  60),
    "battery":    (240, 200,  50),
    "coin":       (255, 215,   0),
    "key_red":    (220,  30,  30),
    "key_blue":   ( 30,  80, 220),
    "key_green":  ( 30, 180,  60),
    "key_golden": (255, 200,   0),
    "map_piece":  (100, 200, 255),
    "note_0":     (230, 210, 160),
    "note_1":     (230, 210, 160),
    "note_2":     (230, 210, 160),
    "note_3":     (230, 210, 160),
}

# Note texts shown when the player walks over a note tile
NOTE_TEXTS: dict[int, list[str]] = {
    0: [
        "NOTE #1",
        "",
        "I found THREE coloured keys",
        "hidden in separate rooms.",
        "",
        "Red key  → North-East room",
        "Blue key → North room",
        "Green key→ North-West room",
        "",
        "Each key opens its matching",
        "coloured door.  Find all",
        "three to reach the exit!",
    ],
    1: [
        "NOTE #2",
        "",
        "The doors are colour-coded:",
        "",
        "  R  Red door   (needs red key)",
        "  B  Blue door  (needs blue key)",
        "  G  Green door (needs green key)",
        "",
        "Walk up to a door and press",
        "  [ E ]  to open it.",
        "",
        "The exit lies beyond the",
        "final green door.",
    ],
    2: [
        "NOTE #3",
        "",
        "I nearly made it out...",
        "",
        "The normal wooden door  (D)",
        "at the end of the corridor",
        "opens without a key.",
        "",
        "Just press  [ E ]  when",
        "you stand close to it.",
        "",
        "Medkit and battery are",
        "inside — stock up first!",
    ],
    3: [
        "NOTE #4",
        "",
        "EMERGENCY INSTRUCTIONS",
        "",
        "1. Collect all 3 colour keys.",
        "2. Open R → B → G doors",
        "   in the main hall.",
        "3. Enter the lit corridor.",
        "4. Open the wooden door (D).",
        "5. Step on the EXIT marker.",
        "",
        "Good luck.  — The Warden",
    ],
}


class Item:
    """A single collectible placed in the world."""

    def __init__(self, col: int, row: int, kind: str) -> None:
        self.col   = col
        self.row   = row
        self.kind  = kind
        self.active = True
        self.world_x = (col + 0.5) * settings.TILE_SIZE
        self.world_y = (row + 0.5) * settings.TILE_SIZE
        self.color   = ITEM_COLORS.get(kind, (255, 255, 255))

    def is_near(self, px: float, py: float) -> bool:
        if not self.active:
            return False
        dx = px - self.world_x
        dy = py - self.world_y
        return (dx * dx + dy * dy) <= PICKUP_RADIUS ** 2

    def collect(self) -> dict:
        """Mark inactive and return the effect dict."""
        self.active = False
        return ITEM_EFFECTS.get(self.kind, {})

    @property
    def is_note(self) -> bool:
        return self.kind.startswith("note_")

    @property
    def note_index(self) -> int:
        """Return the note index (0-3) for note items."""
        return int(self.kind.split("_")[1]) if self.is_note else -1
