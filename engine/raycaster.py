"""
Raycaster  –  DDA (Digital Differential Analysis) raycasting engine.

For each screen column we fire one ray and find the nearest wall hit.
Returns a list of RayHit objects consumed by the Renderer.
"""

from __future__ import annotations
import math
from typing import NamedTuple
import settings
from maps.map_loader import GameMap


class RayHit(NamedTuple):
    """All data the renderer needs for one screen column."""
    distance: float        # corrected (cos) distance to wall
    wall_x: float          # fractional hit position on wall face (0-1)
    side: int              # 0 = NS face, 1 = EW face
    map_col: int           # tile column that was hit
    map_row: int           # tile row that was hit
    ray_angle: float       # absolute angle of this ray


class Raycaster:
    """Performs DDA raycasting for every screen column each frame."""

    def __init__(self, game_map: GameMap) -> None:
        self._map = game_map

    # ── Public API ────────────────────────────────────────────────────────────

    def cast(self, px: float, py: float, angle: float) -> list[RayHit]:
        """
        Cast *NUM_RAYS* rays from position (px, py) centred on *angle*.
        Returns one RayHit per ray (left-to-right screen order).
        """
        hits: list[RayHit] = []
        ts = settings.TILE_SIZE
        ray_angle = angle - settings.HALF_FOV

        for _ in range(settings.NUM_RAYS):
            ray_angle = ray_angle % (2 * math.pi)
            hit = self._dda(px, py, ray_angle, ts)
            hits.append(hit)
            ray_angle += settings.DELTA_ANGLE

        return hits

    # ── DDA core ──────────────────────────────────────────────────────────────

    def _dda(self, px: float, py: float, ray_angle: float, ts: int) -> RayHit:
        cos_a = math.cos(ray_angle)
        sin_a = math.sin(ray_angle)

        # Avoid division by zero
        cos_a = cos_a or 1e-9
        sin_a = sin_a or 1e-9

        # Current map tile
        map_col = int(px // ts)
        map_row = int(py // ts)

        # Ray direction
        ray_dir_x = cos_a
        ray_dir_y = sin_a

        # Length of ray from one x/y-side to next x/y-side
        delta_dist_x = abs(1 / ray_dir_x)
        delta_dist_y = abs(1 / ray_dir_y)

        # Step direction and initial side distances
        if ray_dir_x < 0:
            step_x = -1
            side_dist_x = (px / ts - map_col) * delta_dist_x
        else:
            step_x = 1
            side_dist_x = (map_col + 1.0 - px / ts) * delta_dist_x

        if ray_dir_y < 0:
            step_y = -1
            side_dist_y = (py / ts - map_row) * delta_dist_y
        else:
            step_y = 1
            side_dist_y = (map_row + 1.0 - py / ts) * delta_dist_y

        # DDA loop
        side = 0
        for _ in range(settings.MAX_DEPTH * 2):
            if side_dist_x < side_dist_y:
                side_dist_x += delta_dist_x
                map_col += step_x
                side = 0
            else:
                side_dist_y += delta_dist_y
                map_row += step_y
                side = 1

            if self._map.is_wall(map_col, map_row):
                break

        # Distance (perpendicular to camera plane to fix fish-eye)
        if side == 0:
            perp_dist = (side_dist_x - delta_dist_x) * ts
        else:
            perp_dist = (side_dist_y - delta_dist_y) * ts

        # Fish-eye correction
        corrected_dist = perp_dist * math.cos(ray_angle - settings.HALF_FOV * 0)
        # We pass the camera-plane corrected distance:
        corrected_dist = perp_dist  # DDA already gives perpendicular dist

        # Wall hit fraction (for future texture mapping)
        if side == 0:
            wall_x = (py + perp_dist * ray_dir_y / ts) % 1.0
        else:
            wall_x = (px + perp_dist * ray_dir_x / ts) % 1.0

        return RayHit(
            distance=max(corrected_dist, 0.1),
            wall_x=wall_x,
            side=side,
            map_col=map_col,
            map_row=map_row,
            ray_angle=ray_angle,
        )
