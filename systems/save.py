"""
SaveSystem  –  JSON-based save / load.

Saves to:  saves/slot_<n>.json
Auto-loads the most recent save on startup.

Saved data
──────────
  position   (x, y, angle)
  health
  stamina
  flashlight_battery
  flashlight_on
  inventory
  level
  collected_items   list of (col, row) already picked up
  opened_doors      list of (col, row) already opened
  timestamp
"""

from __future__ import annotations
import json
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from entities.player import Player
    from entities.item import Item
    from entities.door import Door


SAVE_DIR = Path("saves")
MAX_SLOTS = 3


class SaveSystem:
    """Handles serialising and deserialising game state to/from disk."""

    def __init__(self) -> None:
        SAVE_DIR.mkdir(exist_ok=True)

    # ── Save ──────────────────────────────────────────────────────────────────

    def save(
        self,
        slot: int,
        player: "Player",
        items: list["Item"],
        doors: list["Door"],
        level: int,
    ) -> None:
        """Serialise current game state into slot file."""
        data = {
            "timestamp":    time.time(),
            "level":        level,
            "position": {
                "x":     player.x,
                "y":     player.y,
                "angle": player.angle,
            },
            "health":             player.health,
            "stamina":            player.stamina,
            "flashlight_battery": player.flashlight_battery,
            "flashlight_on":      player.flashlight_on,
            "inventory":          player.inventory.to_dict(),
            "collected_items":    [
                [it.col, it.row] for it in items if not it.active
            ],
            "opened_doors":       [
                [d.col, d.row] for d in doors if d.open
            ],
        }
        path = self._slot_path(slot)
        path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ── Load ──────────────────────────────────────────────────────────────────

    def load(self, slot: int) -> dict | None:
        """Return raw save dict for *slot*, or None if it doesn't exist."""
        path = self._slot_path(slot)
        if not path.exists():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

    def apply(
        self,
        data: dict,
        player: "Player",
        items: list["Item"],
        doors: list["Door"],
    ) -> int:
        """
        Apply loaded save data to live objects.
        Returns the saved level number.
        """
        from systems.inventory import Inventory

        pos = data.get("position", {})
        player.x = pos.get("x", player.x)
        player.y = pos.get("y", player.y)
        player.camera.angle = pos.get("angle", player.angle)

        player.health             = data.get("health", player.health)
        player.stamina            = data.get("stamina", player.stamina)
        player.flashlight_battery = data.get("flashlight_battery",
                                             player.flashlight_battery)
        player.flashlight_on      = data.get("flashlight_on", False)
        player.inventory          = Inventory.from_dict(
                                        data.get("inventory", {}))

        # Restore collected items
        collected = {tuple(pair) for pair in data.get("collected_items", [])}
        for it in items:
            if (it.col, it.row) in collected:
                it.active = False

        # Restore opened doors
        opened = {tuple(pair) for pair in data.get("opened_doors", [])}
        for d in doors:
            if (d.col, d.row) in opened:
                d._do_open()   # noqa: SLF001  (internal call intentional)

        return data.get("level", 1)

    # ── Slot helpers ──────────────────────────────────────────────────────────

    def latest_slot(self) -> int | None:
        """Return the slot index with the most recent timestamp, or None."""
        best_slot: int | None = None
        best_time: float = -1.0
        for slot in range(MAX_SLOTS):
            data = self.load(slot)
            if data and data.get("timestamp", -1) > best_time:
                best_time = data["timestamp"]
                best_slot = slot
        return best_slot

    def slot_info(self, slot: int) -> str:
        """Human-readable one-line summary of a save slot."""
        data = self.load(slot)
        if data is None:
            return "— Empty —"
        ts  = time.strftime("%d/%m/%Y %H:%M", time.localtime(data["timestamp"]))
        lvl = data.get("level", "?")
        hp  = data.get("health", "?")
        return f"Level {lvl}  HP:{hp}  [{ts}]"

    @staticmethod
    def _slot_path(slot: int) -> Path:
        return SAVE_DIR / f"slot_{slot}.json"
