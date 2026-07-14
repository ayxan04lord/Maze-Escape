"""
Renderer  –  draws the 3-D raycasted view.

Phase 2 additions
─────────────────
  • Procedurally generated wall textures (brick pattern, no image files needed)
  • Door tile colours
  • Item dots on minimap
  • Door markers on minimap
"""

from __future__ import annotations
import math
import pygame
import settings
from engine.raycaster import RayHit
from maps.map_loader import GameMap


# Wall-type → base colour (doors get their own colours via RayHit.tile)
WALL_COLOR   = (180, 140, 100)
DOOR_COLORS: dict[str, tuple[int,int,int]] = {
    "D": (160, 120,  60),
    "R": (180,  40,  40),
    "B": ( 40,  80, 200),
    "G": ( 40, 160,  60),
    "O": (200, 170,   0),
}


class Renderer:
    """Renders one frame of the 3-D view."""

    def __init__(self, screen: pygame.Surface, game_map: GameMap) -> None:
        self._screen   = screen
        self._map      = game_map
        # Pre-build a 64×64 brick texture entirely in code
        self._wall_tex = self._make_brick_texture(64, (180, 140, 100), (130, 100, 70))

    # ── Texture factory ───────────────────────────────────────────────────────

    @staticmethod
    def _make_brick_texture(
        size: int,
        brick_color: tuple[int,int,int],
        mortar_color: tuple[int,int,int],
    ) -> pygame.Surface:
        """Generate a simple procedural brick texture."""
        surf = pygame.Surface((size, size))
        surf.fill(brick_color)
        mortar = 3
        row_h  = 16
        for row in range(size // row_h + 1):
            y = row * row_h
            # Horizontal mortar line
            pygame.draw.rect(surf, mortar_color, (0, y, size, mortar))
            # Vertical mortar lines (offset every other row)
            offset = (row % 2) * (size // 2)
            for vx in range(0, size + 1, size // 2):
                x = (vx + offset) % size
                pygame.draw.rect(surf, mortar_color, (x, y, mortar, row_h))
        return surf

    # ── Public API ────────────────────────────────────────────────────────────

    def draw(
        self,
        hits: list[RayHit],
        player_x: float,
        player_y: float,
        player_angle: float,
        flashlight_on: bool,
        flashlight_battery: float,
        items: list | None = None,
        doors: list | None = None,
        exit_pos: tuple[int, int] | None = None,
    ) -> None:
        self._draw_background()
        self._draw_walls(hits, flashlight_on, flashlight_battery)
        if flashlight_on:
            self._draw_flashlight_vignette(flashlight_battery)
        self._draw_minimap(player_x, player_y, player_angle,
                           items or [], doors or [], exit_pos)

    # ── Background ────────────────────────────────────────────────────────────

    def _draw_background(self) -> None:
        half_h = settings.SCREEN_HEIGHT // 2
        self._screen.fill(settings.CEILING_COLOR,
                          (0, 0, settings.SCREEN_WIDTH, half_h))
        self._screen.fill(settings.FLOOR_COLOR,
                          (0, half_h, settings.SCREEN_WIDTH, half_h))

    # ── Wall slices ───────────────────────────────────────────────────────────

    def _draw_walls(
        self,
        hits: list[RayHit],
        flashlight_on: bool,
        flashlight_battery: float,
    ) -> None:
        screen_h  = settings.SCREEN_HEIGHT
        col_width = settings.SCREEN_WIDTH // settings.NUM_RAYS
        shade_dist = settings.SHADE_DISTANCE * settings.TILE_SIZE
        tex_w = self._wall_tex.get_width()
        tex_h = self._wall_tex.get_height()

        for i, hit in enumerate(hits):
            dist = max(hit.distance, 1.0)
            wall_height = int(settings.DIST_TO_PROJ_PLANE * settings.TILE_SIZE / dist)
            wall_top    = (screen_h - wall_height) // 2
            x           = i * col_width

            # ── Choose base colour (door or wall) ──
            tile = self._map.tile_at(hit.map_col, hit.map_row)
            if tile in DOOR_COLORS:
                base = DOOR_COLORS[tile]
            else:
                base = WALL_COLOR

            # ── Distance + side shading ──
            shade = 1.0 - min(dist / shade_dist, 1.0)
            if hit.side == 1:
                shade *= 0.72

            # ── Flashlight ──
            if not flashlight_on:
                shade *= 0.30
            else:
                bat = flashlight_battery / settings.FLASHLIGHT_MAX_BATTERY
                shade *= 0.38 + 0.62 * bat

            # ── Texture column sampling ──
            tex_col = int(hit.wall_x * tex_w) % tex_w
            # Blit a 1-pixel-wide strip from the texture, scaled to wall_height
            if wall_height > 0 and tile not in DOOR_COLORS:
                strip = pygame.Surface((1, tex_h))
                strip.blit(self._wall_tex, (0, 0), (tex_col, 0, 1, tex_h))
                scaled = pygame.transform.scale(strip, (col_width, max(wall_height, 1)))
                # Apply shading via multiply
                shade_surf = pygame.Surface(scaled.get_size())
                sv = int(255 * shade)
                shade_surf.fill((sv, sv, sv))
                scaled.blit(shade_surf, (0, 0), special_flags=pygame.BLEND_MULT)
                self._screen.blit(scaled, (x, wall_top))
            else:
                # Solid colour for doors
                r = int(base[0] * shade)
                g = int(base[1] * shade)
                b = int(base[2] * shade)
                color = (max(0,min(r,255)), max(0,min(g,255)), max(0,min(b,255)))
                pygame.draw.rect(self._screen, color,
                                 (x, wall_top, col_width, max(wall_height, 1)))

    # ── Flashlight vignette ───────────────────────────────────────────────────

    def _draw_flashlight_vignette(self, battery: float) -> None:
        w, h   = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        cx, cy = w // 2, h // 2
        radius = int(200 + 150 * (battery / settings.FLASHLIGHT_MAX_BATTERY))

        overlay = pygame.Surface((w, h), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        pygame.draw.circle(overlay, (0, 0, 0, 0), (cx, cy), radius)
        for i in range(25):
            pygame.draw.circle(overlay, (0, 0, 0, int(7 * i)),
                               (cx, cy), radius + i * 4)
        self._screen.blit(overlay, (0, 0))

    # ── Minimap ───────────────────────────────────────────────────────────────

    def _draw_minimap(
        self,
        player_x: float,
        player_y: float,
        player_angle: float,
        items: list,
        doors: list,
        exit_pos: tuple[int, int] | None = None,
    ) -> None:
        scale  = settings.MINIMAP_SCALE
        rows   = self._map.rows
        cols   = self._map.cols
        margin = 8

        mm = pygame.Surface((cols * scale, rows * scale), pygame.SRCALPHA)
        mm.fill((0, 0, 0, settings.MINIMAP_ALPHA))

        # Tiles
        for r in range(rows):
            for c in range(cols):
                tile = self._map.tile_at(c, r)
                if tile == "#":
                    col = (180, 180, 180, 230)
                elif tile in DOOR_COLORS:
                    dc = DOOR_COLORS[tile]
                    col = (dc[0], dc[1], dc[2], 230)
                else:
                    col = (55, 55, 55, 100)
                pygame.draw.rect(mm, col,
                                 (c * scale, r * scale, scale - 1, scale - 1))

        # Active items
        for item in items:
            if item.active:
                ix = int(item.world_x / settings.TILE_SIZE * scale)
                iy = int(item.world_y / settings.TILE_SIZE * scale)
                ic = item.color + (255,)
                pygame.draw.circle(mm, ic, (ix, iy), max(scale // 3, 2))

        # Exit marker (bright green pulsing star)
        if exit_pos is not None:
            ex_mm = int((exit_pos[0] + 0.5) * scale)
            ey_mm = int((exit_pos[1] + 0.5) * scale)
            pygame.draw.circle(mm, (0, 255, 100, 255), (ex_mm, ey_mm), max(scale // 2, 3))
            pygame.draw.circle(mm, (255, 255, 255, 200), (ex_mm, ey_mm), max(scale // 2 - 1, 1))

        # Player
        px = int(player_x / settings.TILE_SIZE * scale)
        py = int(player_y / settings.TILE_SIZE * scale)
        pygame.draw.circle(mm, (255, 80, 80, 255), (px, py), max(scale // 2, 2))
        ex = int(px + math.cos(player_angle) * scale * 2)
        ey = int(py + math.sin(player_angle) * scale * 2)
        pygame.draw.line(mm, (255, 200, 50, 255), (px, py), (ex, ey), 2)

        self._screen.blit(mm, (margin, margin))
