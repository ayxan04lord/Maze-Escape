"""
CollisionSystem  –  axis-aligned sliding collision against the tile map.

Uses a simple circle vs. AABB approach:
  1. Try to move fully.
  2. If blocked, try X-only.
  3. If still blocked, try Y-only.
  4. Allows sliding along walls.
"""

from __future__ import annotations
import settings
from maps.map_loader import GameMap


class CollisionSystem:
    """Handles movement + wall collision for any entity with a position."""

    def __init__(self, game_map: GameMap) -> None:
        self._map = game_map

    # ── Public API ────────────────────────────────────────────────────────────

    def move(self, x: float, y: float, dx: float, dy: float) -> tuple[float, float]:
        """
        Attempt to move a circular entity from (x, y) by (dx, dy).
        Returns the new (x, y) after collision resolution.
        """
        r = settings.PLAYER_RADIUS

        # Try full movement
        nx, ny = x + dx, y + dy
        if not self._circle_hits_wall(nx, ny, r):
            return nx, ny

        # Try X only
        if not self._circle_hits_wall(x + dx, y, r):
            return x + dx, y

        # Try Y only
        if not self._circle_hits_wall(x, y + dy, r):
            return x, y + dy

        # Fully blocked
        return x, y

    # ── Internals ─────────────────────────────────────────────────────────────

    def _circle_hits_wall(self, cx: float, cy: float, radius: float) -> bool:
        """Return True if a circle at (cx, cy) with *radius* overlaps a wall tile."""
        ts = settings.TILE_SIZE
        # Check the four cardinal probe points + centre
        probes = [
            (cx,          cy),
            (cx + radius, cy),
            (cx - radius, cy),
            (cx,          cy + radius),
            (cx,          cy - radius),
        ]
        for px, py in probes:
            col = int(px // ts)
            row = int(py // ts)
            if self._map.is_wall(col, row):
                return True
        return False
