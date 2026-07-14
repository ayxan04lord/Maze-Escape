"""
NPC  –  non-hostile character stub for Phase 5 (dialogue, story).

Kept minimal so the architecture is ready without bloating Phase 3/4.
"""

from __future__ import annotations
import settings


class NPC:
    """A stationary or roaming friendly character."""

    def __init__(
        self,
        x: float,
        y: float,
        name: str,
        dialogue: list[str] | None = None,
    ) -> None:
        self.x    = x
        self.y    = y
        self.name = name
        self._dialogue      = dialogue or ["..."]
        self._dialogue_idx  = 0
        self.talk_radius    = settings.TILE_SIZE * 1.2

    def is_near(self, px: float, py: float) -> bool:
        import math
        return math.hypot(self.x - px, self.y - py) <= self.talk_radius

    def next_line(self) -> str:
        """Advance dialogue and return the current line."""
        line = self._dialogue[self._dialogue_idx]
        self._dialogue_idx = (self._dialogue_idx + 1) % len(self._dialogue)
        return line

    def reset_dialogue(self) -> None:
        self._dialogue_idx = 0
