"""
UI  –  HUD, menus, notifications, fullscreen map overlay, note reader.

Phase 3 additions
─────────────────
  • TAB full-screen map  (only when map_pieces > 0)
  • PauseMenu with  Resume / Save / Settings / Exit
  • SettingsMenu   (volume sliders, debug toggle)
  • SaveMenu       (slot picker with timestamps)
  • Damage flash overlay
  • NoteOverlay   – full-screen paper note display
  • ExitOverlay   – "Level Complete" screen
"""

from __future__ import annotations
import math
import pygame
import settings
from systems.inventory import Inventory

# ── Palette ───────────────────────────────────────────────────────────────────
C_WHITE  = (255, 255, 255)
C_GREY   = (120, 120, 120)
C_DARK   = ( 20,  20,  25)
C_RED    = (220,  50,  50)
C_GREEN  = ( 50, 200,  80)
C_YELLOW = (255, 210,  50)
C_BLUE   = ( 80, 130, 220)

KEY_COLORS = {
    "red":    (220,  40,  40),
    "blue":   ( 40,  80, 220),
    "green":  ( 40, 180,  60),
    "golden": (220, 180,   0),
}


# ── Notification ─────────────────────────────────────────────────────────────
class Notification:
    DURATION = 2.5

    def __init__(self, text: str) -> None:
        self.text   = text
        self.timer  = self.DURATION
        self.active = True

    def update(self, dt: float) -> None:
        self.timer -= dt
        if self.timer <= 0:
            self.active = False

    @property
    def alpha(self) -> int:
        return max(0, int(255 * (self.timer / self.DURATION)))


# ── HUD ───────────────────────────────────────────────────────────────────────
class HUD:
    """In-game heads-up display."""

    def __init__(self, screen: pygame.Surface) -> None:
        self._screen = screen
        self._f_lg   = pygame.font.SysFont("consolas", 22, bold=True)
        self._f_sm   = pygame.font.SysFont("consolas", 16)
        self._f_xs   = pygame.font.SysFont("consolas", 13)
        self._notifs: list[Notification] = []
        self._dmg_flash  = 0.0   # seconds remaining

    # ── Notifications / damage ────────────────────────────────────────────────

    def notify(self, text: str) -> None:
        self._notifs.append(Notification(text))

    def flash_damage(self) -> None:
        self._dmg_flash = 0.25

    def update(self, dt: float) -> None:
        for n in self._notifs:
            n.update(dt)
        self._notifs    = [n for n in self._notifs if n.active]
        self._dmg_flash = max(0.0, self._dmg_flash - dt)

    # ── Main draw ─────────────────────────────────────────────────────────────

    def draw(
        self,
        health: int,
        stamina: float,
        battery: float,
        flashlight_on: bool,
        fps: float,
        level: int,
        inventory: Inventory,
        debug: bool = False,
    ) -> None:
        self._draw_bars(health, stamina, battery, flashlight_on)
        self._draw_keys(inventory)
        self._draw_coins(inventory.coins)
        self._draw_level(level)
        self._draw_notifications()
        if self._dmg_flash > 0:
            self._draw_damage_flash()
        if debug:
            self._draw_debug(fps)

    def draw_crosshair(self) -> None:
        cx = settings.SCREEN_WIDTH  // 2
        cy = settings.SCREEN_HEIGHT // 2
        pygame.draw.line(self._screen, C_GREY, (cx - 8, cy), (cx + 8, cy), 1)
        pygame.draw.line(self._screen, C_GREY, (cx, cy - 8), (cx, cy + 8), 1)

    # ── Bars ──────────────────────────────────────────────────────────────────

    def _draw_bars(self, health, stamina, battery, flashlight_on) -> None:
        sh = settings.SCREEN_HEIGHT
        W, H, pad, gap = 160, 11, 12, 18
        x = pad
        y = sh - pad - H * 3 - gap * 2
        self._bar(x, y,       W, H, health / settings.PLAYER_MAX_HEALTH,     C_RED,   "HP")
        self._bar(x, y+gap,   W, H, stamina / settings.PLAYER_MAX_STAMINA,   C_GREEN, "ST")
        bc = C_YELLOW if flashlight_on else C_GREY
        self._bar(x, y+gap*2, W, H, battery / settings.FLASHLIGHT_MAX_BATTERY, bc,   "FL")

    def _bar(self, x, y, w, h, frac, color, label) -> None:
        frac = max(0.0, min(frac, 1.0))
        pygame.draw.rect(self._screen, (25, 25, 25), (x, y, w, h))
        fw = int(w * frac)
        if fw:
            pygame.draw.rect(self._screen, color, (x, y, fw, h))
        pygame.draw.rect(self._screen, C_GREY, (x, y, w, h), 1)
        s = self._f_xs.render(label, True, C_WHITE)
        self._screen.blit(s, (x + w + 5, y))

    # ── Keys & coins ──────────────────────────────────────────────────────────

    def _draw_keys(self, inv: Inventory) -> None:
        x = 12
        y = settings.SCREEN_HEIGHT - 110
        for colour, kc in KEY_COLORS.items():
            cnt   = inv.keys.get(colour, 0)
            alpha = 255 if cnt > 0 else 45
            s = pygame.Surface((14, 14), pygame.SRCALPHA)
            pygame.draw.circle(s, kc + (alpha,), (7, 7), 5)
            self._screen.blit(s, (x, y))
            if cnt > 1:
                n = self._f_xs.render(str(cnt), True, C_WHITE)
                self._screen.blit(n, (x + 11, y))
            x += 22

    def _draw_coins(self, coins: int) -> None:
        s = self._f_sm.render(f"¢ {coins}", True, C_YELLOW)
        self._screen.blit(s, (12, settings.SCREEN_HEIGHT - 130))

    # ── Level ─────────────────────────────────────────────────────────────────

    def _draw_level(self, level: int) -> None:
        s = self._f_lg.render(f"LEVEL {level}", True, C_WHITE)
        self._screen.blit(s, (settings.SCREEN_WIDTH - s.get_width() - 10, 10))

    # ── Notifications ─────────────────────────────────────────────────────────

    def _draw_notifications(self) -> None:
        sw = settings.SCREEN_WIDTH
        y  = settings.SCREEN_HEIGHT // 2 + 80
        for n in reversed(self._notifs):
            s = self._f_sm.render(n.text, True, C_WHITE)
            s.set_alpha(n.alpha)
            self._screen.blit(s, (sw // 2 - s.get_width() // 2, y))
            y += 22

    # ── Damage flash ──────────────────────────────────────────────────────────

    def _draw_damage_flash(self) -> None:
        alpha = int(120 * (self._dmg_flash / 0.25))
        ov = pygame.Surface(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT), pygame.SRCALPHA
        )
        ov.fill((200, 0, 0, alpha))
        self._screen.blit(ov, (0, 0))

    # ── Debug ─────────────────────────────────────────────────────────────────

    def _draw_debug(self, fps: float) -> None:
        lines = [f"FPS: {fps:.1f}", f"Rays: {settings.NUM_RAYS}"]
        for i, line in enumerate(lines):
            s = self._f_xs.render(line, True, (0, 255, 0))
            self._screen.blit(
                s, (settings.SCREEN_WIDTH - s.get_width() - 8,
                    settings.SCREEN_HEIGHT - 18 * (len(lines) - i))
            )


# ── Full-screen map overlay ───────────────────────────────────────────────────
class MapOverlay:
    """TAB key — full-screen map view.  Only shown when map_pieces > 0."""

    def __init__(self, screen: pygame.Surface) -> None:
        self._screen = screen
        self._font   = pygame.font.SysFont("consolas", 14)

    def draw(self, game_map, player_x: float, player_y: float,
             player_angle: float, items: list, doors: list) -> None:
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT

        # Dark background
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 210))
        self._screen.blit(ov, (0, 0))

        # Calculate scale to fit map on screen with margin
        margin = 60
        scale_x = (sw - margin * 2) / game_map.cols
        scale_y = (sh - margin * 2) / game_map.rows
        scale   = min(scale_x, scale_y)
        off_x   = (sw - game_map.cols * scale) / 2
        off_y   = (sh - game_map.rows * scale) / 2

        # Draw tiles
        for r in range(game_map.rows):
            for c in range(game_map.cols):
                tile = game_map.tile_at(c, r)
                rx = int(off_x + c * scale)
                ry = int(off_y + r * scale)
                rw = max(int(scale) - 1, 1)
                if tile == "#":
                    color = (200, 200, 200)
                elif tile in ("D","R","B","G","O"):
                    color = (160, 120, 50)
                else:
                    color = (50, 50, 50)
                pygame.draw.rect(self._screen, color, (rx, ry, rw, rw))

        # Items
        for item in items:
            if item.active:
                ix = int(off_x + item.world_x / settings.TILE_SIZE * scale)
                iy = int(off_y + item.world_y / settings.TILE_SIZE * scale)
                pygame.draw.circle(self._screen, item.color, (ix, iy), max(int(scale//2), 3))

        # Player
        px = int(off_x + player_x / settings.TILE_SIZE * scale)
        py = int(off_y + player_y / settings.TILE_SIZE * scale)
        pygame.draw.circle(self._screen, (255, 80, 80), (px, py), max(int(scale // 2), 4))
        ex = int(px + math.cos(player_angle) * scale * 2)
        ey = int(py + math.sin(player_angle) * scale * 2)
        pygame.draw.line(self._screen, (255, 200, 50), (px, py), (ex, ey), 2)

        # Title
        t = self._font.render("MAP  (TAB to close)", True, C_WHITE)
        self._screen.blit(t, (sw // 2 - t.get_width() // 2, 20))


# ── Pause Menu ────────────────────────────────────────────────────────────────
class PauseMenu:
    """ESC pause overlay — Resume / Save / Settings / Exit."""

    ITEMS = ["RESUME", "SAVE", "SETTINGS", "EXIT"]

    def __init__(self, screen: pygame.Surface) -> None:
        self._screen   = screen
        self._f_ttl    = pygame.font.SysFont("consolas", 48, bold=True)
        self._f_itm    = pygame.font.SysFont("consolas", 30)
        self._selected = 0

    @property
    def selected(self) -> int:
        return self._selected

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._selected = (self._selected - 1) % len(self.ITEMS)
            elif event.key == pygame.K_DOWN:
                self._selected = (self._selected + 1) % len(self.ITEMS)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self.ITEMS[self._selected].lower()
            elif event.key == pygame.K_ESCAPE:
                return "resume"
        return None

    def draw(self) -> None:
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 170))
        self._screen.blit(ov, (0, 0))

        ttl = self._f_ttl.render("PAUSED", True, C_WHITE)
        self._screen.blit(ttl, (sw // 2 - ttl.get_width() // 2, sh // 3))

        for i, item in enumerate(self.ITEMS):
            col = C_YELLOW if i == self._selected else C_WHITE
            s   = self._f_itm.render(item, True, col)
            self._screen.blit(s, (sw // 2 - s.get_width() // 2, sh // 2 + i * 50))


# ── Save Menu ─────────────────────────────────────────────────────────────────
class SaveMenu:
    """Slot-picker shown when player chooses Save from pause menu."""

    def __init__(self, screen: pygame.Surface, save_system) -> None:
        self._screen   = screen
        self._save     = save_system
        self._f_ttl    = pygame.font.SysFont("consolas", 36, bold=True)
        self._f_slot   = pygame.font.SysFont("consolas", 22)
        self._selected = 0

    def handle_event(self, event: pygame.event.Event) -> int | None:
        """Returns chosen slot index, or None if cancelled."""
        if event.type == pygame.KEYDOWN:
            from systems.save import MAX_SLOTS
            if event.key == pygame.K_UP:
                self._selected = (self._selected - 1) % MAX_SLOTS
            elif event.key == pygame.K_DOWN:
                self._selected = (self._selected + 1) % MAX_SLOTS
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self._selected
            elif event.key == pygame.K_ESCAPE:
                return -1   # cancelled
        return None

    def draw(self) -> None:
        from systems.save import MAX_SLOTS
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 190))
        self._screen.blit(ov, (0, 0))

        ttl = self._f_ttl.render("SAVE GAME", True, C_WHITE)
        self._screen.blit(ttl, (sw // 2 - ttl.get_width() // 2, sh // 4))

        for slot in range(MAX_SLOTS):
            info  = self._save.slot_info(slot)
            label = f"[{slot + 1}]  {info}"
            col   = C_YELLOW if slot == self._selected else C_WHITE
            s     = self._f_slot.render(label, True, col)
            self._screen.blit(s, (sw // 2 - s.get_width() // 2,
                                  sh // 3 + slot * 50))

        hint = self._f_slot.render("ENTER = save   ESC = back", True, C_GREY)
        self._screen.blit(hint, (sw // 2 - hint.get_width() // 2, sh - 60))


# ── Settings Menu ─────────────────────────────────────────────────────────────
class SettingsMenu:
    """Simple settings overlay: SFX volume, music volume, debug toggle."""

    ITEMS = ["SFX VOLUME", "MUSIC VOLUME", "DEBUG MODE", "BACK"]

    def __init__(self, screen: pygame.Surface, audio_system) -> None:
        self._screen   = screen
        self._audio    = audio_system
        self._f_ttl    = pygame.font.SysFont("consolas", 36, bold=True)
        self._f_itm    = pygame.font.SysFont("consolas", 22)
        self._selected = 0
        self._sfx_vol  = 6    # 0-10
        self._mus_vol  = 4

    def handle_event(self, event: pygame.event.Event) -> str | None:
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_UP:
            self._selected = (self._selected - 1) % len(self.ITEMS)
        elif event.key == pygame.K_DOWN:
            self._selected = (self._selected + 1) % len(self.ITEMS)
        elif event.key == pygame.K_LEFT:
            self._adjust(-1)
        elif event.key == pygame.K_RIGHT:
            self._adjust(+1)
        elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.ITEMS[self._selected] == "BACK":
                return "back"
            if self.ITEMS[self._selected] == "DEBUG MODE":
                settings.DEBUG_MODE = not settings.DEBUG_MODE
        elif event.key == pygame.K_ESCAPE:
            return "back"
        return None

    def _adjust(self, delta: int) -> None:
        idx = self._selected
        if idx == 0:
            self._sfx_vol = max(0, min(10, self._sfx_vol + delta))
            self._audio.set_sfx_volume(self._sfx_vol / 10)
        elif idx == 1:
            self._mus_vol = max(0, min(10, self._mus_vol + delta))
            self._audio.set_music_volume(self._mus_vol / 10)

    def draw(self) -> None:
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 190))
        self._screen.blit(ov, (0, 0))

        ttl = self._f_ttl.render("SETTINGS", True, C_WHITE)
        self._screen.blit(ttl, (sw // 2 - ttl.get_width() // 2, sh // 5))

        rows = [
            f"SFX VOLUME   {'█' * self._sfx_vol}{'░' * (10 - self._sfx_vol)}",
            f"MUSIC VOLUME {'█' * self._mus_vol}{'░' * (10 - self._mus_vol)}",
            f"DEBUG MODE   {'ON ' if settings.DEBUG_MODE else 'OFF'}",
            "BACK",
        ]
        for i, row in enumerate(rows):
            col = C_YELLOW if i == self._selected else C_WHITE
            s   = self._f_itm.render(row, True, col)
            self._screen.blit(s, (sw // 2 - s.get_width() // 2,
                                  sh // 3 + i * 50))

        hint = self._f_itm.render("← → adjust   ENTER select", True, C_GREY)
        self._screen.blit(hint, (sw // 2 - hint.get_width() // 2, sh - 60))


# ── Note Overlay ──────────────────────────────────────────────────────────────
class NoteOverlay:
    """
    Full-screen parchment-style note display.
    Shown when the player walks over a note tile.
    Press E or ESC to dismiss.
    """

    def __init__(self, screen: pygame.Surface) -> None:
        self._screen  = screen
        self._f_title = pygame.font.SysFont("consolas", 22, bold=True)
        self._f_body  = pygame.font.SysFont("consolas", 18)
        self._f_hint  = pygame.font.SysFont("consolas", 14)
        self._lines:  list[str] = []
        self.visible: bool      = False

    def show(self, lines: list[str]) -> None:
        self._lines  = lines
        self.visible = True

    def dismiss(self) -> None:
        self.visible = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Returns True when the note is dismissed."""
        if not self.visible:
            return False
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_e, pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE
        ):
            self.dismiss()
            return True
        return False

    def draw(self) -> None:
        if not self.visible:
            return
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT

        # Dark overlay
        bg = pygame.Surface((sw, sh), pygame.SRCALPHA)
        bg.fill((0, 0, 0, 180))
        self._screen.blit(bg, (0, 0))

        # Paper background
        pw, ph = 520, min(80 + len(self._lines) * 26, sh - 80)
        px = (sw - pw) // 2
        py = (sh - ph) // 2
        paper = pygame.Surface((pw, ph), pygame.SRCALPHA)
        paper.fill((240, 225, 185, 245))
        pygame.draw.rect(paper, (180, 150, 90), (0, 0, pw, ph), 3)
        self._screen.blit(paper, (px, py))

        # Lines of text
        y = py + 20
        for i, line in enumerate(self._lines):
            if i == 0:
                surf = self._f_title.render(line, True, (80, 40, 10))
            else:
                surf = self._f_body.render(line,  True, (50, 30,  5))
            self._screen.blit(surf, (px + 24, y))
            y += 26

        # Dismiss hint
        hint = self._f_hint.render(
            "[ E ] or [ ESC ] to close", True, (140, 100, 50)
        )
        self._screen.blit(hint, (px + pw // 2 - hint.get_width() // 2,
                                  py + ph - 28))


# ── Exit / Level Complete Overlay ─────────────────────────────────────────────
class ExitOverlay:
    """
    Shown when the player steps on the EXIT tile.
    Displays level stats and waits for ENTER to continue.
    """

    def __init__(self, screen: pygame.Surface) -> None:
        self._screen  = screen
        self._f_big   = pygame.font.SysFont("consolas", 52, bold=True)
        self._f_med   = pygame.font.SysFont("consolas", 26)
        self._f_sm    = pygame.font.SysFont("consolas", 20)
        self.visible: bool = False
        self._stats:  dict = {}

    def show(self, level: int, health: int, coins: int,
             items_found: int, items_total: int) -> None:
        self.visible = True
        self._stats  = {
            "level":       level,
            "health":      health,
            "coins":       coins,
            "items_found": items_found,
            "items_total": items_total,
        }

    def handle_event(self, event: pygame.event.Event) -> bool:
        """Returns True when player confirms (proceed to next level)."""
        if not self.visible:
            return False
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_RETURN, pygame.K_SPACE, pygame.K_e
        ):
            self.visible = False
            return True
        return False

    def draw(self) -> None:
        if not self.visible:
            return
        sw, sh = settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT
        s = self._stats

        # Full dark overlay
        ov = pygame.Surface((sw, sh), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 210))
        self._screen.blit(ov, (0, 0))

        # "LEVEL COMPLETE"
        title = self._f_big.render("LEVEL COMPLETE!", True, C_YELLOW)
        self._screen.blit(title, (sw // 2 - title.get_width() // 2, sh // 5))

        # Stats
        rows = [
            f"Level         {s['level']}",
            f"Health        {s['health']} / 100",
            f"Coins         {s['coins']}",
            f"Items found   {s['items_found']} / {s['items_total']}",
        ]
        y = sh // 3 + 20
        for row in rows:
            surf = self._f_med.render(row, True, C_WHITE)
            self._screen.blit(surf, (sw // 2 - surf.get_width() // 2, y))
            y += 44

        # Continue prompt
        hint = self._f_sm.render(
            "[ ENTER ]  to continue", True, C_GREY
        )
        self._screen.blit(hint, (sw // 2 - hint.get_width() // 2, sh - 80))
