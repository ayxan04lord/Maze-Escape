"""
Inventory  –  tracks everything the player is carrying.

Intentionally flat and data-driven so new item types need only a new key.
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Inventory:
    """Player inventory.  All quantities are non-negative integers."""

    keys: dict[str, int]  = field(default_factory=lambda: {
        "red": 0, "blue": 0, "green": 0, "golden": 0
    })
    coins:      int = 0
    medkits:    int = 0
    batteries:  int = 0
    map_pieces: int = 0
    notes:      list[str] = field(default_factory=list)
    special:    list[str] = field(default_factory=list)

    # ── Mutation helpers ──────────────────────────────────────────────────────

    def apply_effect(self, effect: dict) -> None:
        """Apply an item-effect dict returned by Item.collect()."""
        for k, v in effect.items():
            if k == "coins":
                self.coins += v
            elif k == "map_piece":
                self.map_pieces += v
            elif k.startswith("key_"):
                colour = k.split("_", 1)[1]
                self.keys[colour] = self.keys.get(colour, 0) + v
            # health / battery are handled directly on the Player

    def has_key(self, colour: str) -> bool:
        return self.keys.get(colour, 0) > 0

    def use_key(self, colour: str) -> bool:
        """Consume one key of *colour*.  Returns False if none available."""
        if self.has_key(colour):
            self.keys[colour] -= 1
            return True
        return False

    def add_note(self, text: str) -> None:
        self.notes.append(text)

    # ── Serialisation (Phase 3 save system) ──────────────────────────────────

    def to_dict(self) -> dict:
        return {
            "keys":       dict(self.keys),
            "coins":      self.coins,
            "medkits":    self.medkits,
            "batteries":  self.batteries,
            "map_pieces": self.map_pieces,
            "notes":      list(self.notes),
            "special":    list(self.special),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Inventory":
        inv = cls()
        inv.keys       = data.get("keys", {})
        inv.coins      = data.get("coins", 0)
        inv.medkits    = data.get("medkits", 0)
        inv.batteries  = data.get("batteries", 0)
        inv.map_pieces = data.get("map_pieces", 0)
        inv.notes      = data.get("notes", [])
        inv.special    = data.get("special", [])
        return inv
