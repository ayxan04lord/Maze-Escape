"""
Camera  –  stores the player's view direction and handles rotation.

The camera is separate from the Player so we can later add cut-scenes,
spectator mode, or attach it to other entities.
"""

from __future__ import annotations
import math
import pygame
import settings


class Camera:
    """Represents a first-person view direction."""

    def __init__(self, angle: float = 0.0) -> None:
        self.angle: float = angle   # radians; 0 = facing +X

    # ── Update ────────────────────────────────────────────────────────────────

    def rotate(self, delta: float) -> None:
        """Rotate by *delta* radians (positive = clockwise when Y is down)."""
        self.angle = (self.angle + delta) % (2 * math.pi)

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        """Handle keyboard rotation; mouse delta injected separately."""
        if keys[pygame.K_LEFT]:
            self.rotate(-settings.PLAYER_ROT_SPEED * dt)
        if keys[pygame.K_RIGHT]:
            self.rotate(settings.PLAYER_ROT_SPEED * dt)

    def apply_mouse(self, dx: int) -> None:
        """Apply mouse horizontal movement."""
        self.rotate(dx * settings.MOUSE_SENSITIVITY)

    # ── Direction vectors ─────────────────────────────────────────────────────

    @property
    def dir_x(self) -> float:
        return math.cos(self.angle)

    @property
    def dir_y(self) -> float:
        return math.sin(self.angle)
