"""
AnimationSystem  –  manages timed visual transitions.

Current animations
──────────────────
  door_open   – door swings open (tile colour fade)
  item_pickup – brief flash on screen centre
  damage_flash– red screen flash when player is hit

All animations are purely data — they affect render parameters, not geometry.
"""

from __future__ import annotations
from dataclasses import dataclass, field


@dataclass
class Animation:
    name:     str
    duration: float
    timer:    float = 0.0
    data:     dict  = field(default_factory=dict)

    @property
    def progress(self) -> float:
        """0.0 = start, 1.0 = end."""
        if self.duration <= 0:
            return 1.0
        return min(self.timer / self.duration, 1.0)

    @property
    def active(self) -> bool:
        return self.timer < self.duration


class AnimationSystem:
    """Tracks and ticks all running animations."""

    def __init__(self) -> None:
        self._anims: list[Animation] = []

    # ── Public API ────────────────────────────────────────────────────────────

    def play(self, name: str, duration: float, **data) -> None:
        """Start an animation, replacing any existing one with the same name."""
        self._anims = [a for a in self._anims if a.name != name]
        self._anims.append(Animation(name=name, duration=duration, data=data))

    def update(self, dt: float) -> None:
        for anim in self._anims:
            anim.timer += dt
        self._anims = [a for a in self._anims if a.active]

    def get(self, name: str) -> Animation | None:
        for a in self._anims:
            if a.name == name:
                return a
        return None

    def progress(self, name: str) -> float:
        """Return animation progress 0-1, or 1.0 if not running."""
        a = self.get(name)
        return a.progress if a else 1.0

    def is_playing(self, name: str) -> bool:
        a = self.get(name)
        return a is not None and a.active
