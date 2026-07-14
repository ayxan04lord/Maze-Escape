"""
main.py  –  Maze Escape  |  Phase 3 (complete)
──────────────────────────────────────────────
Game states
  PLAYING   normal gameplay
  PAUSED    ESC overlay
  SAVE      save-slot picker
  SETTINGS  settings screen
  MAP       TAB full-screen map
  NOTE      reading a paper note  (blocks movement)
  EXIT      level-complete screen
"""

from __future__ import annotations
import sys
import pygame
import settings
from maps.map_loader import MapLoader
from engine.raycaster import Raycaster
from engine.renderer import Renderer
from entities.player import Player
from entities.item import Item, NOTE_TEXTS
from entities.door import Door, TILE_TO_TYPE
from entities.enemy import Enemy
from systems.ui import (HUD, PauseMenu, SaveMenu, SettingsMenu,
                        MapOverlay, NoteOverlay, ExitOverlay)
from systems.save import SaveSystem
from systems.audio import AudioSystem
from systems.animation import AnimationSystem


class GS:
    PLAYING  = "playing"
    PAUSED   = "paused"
    SAVE     = "save"
    SETTINGS = "settings"
    MAP      = "map"
    NOTE     = "note"
    EXIT     = "exit"


# Radius within which the player triggers the EXIT tile
EXIT_RADIUS: float = settings.TILE_SIZE * 0.7


class Game:
    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption(settings.TITLE)
        self._screen = pygame.display.set_mode(
            (settings.SCREEN_WIDTH, settings.SCREEN_HEIGHT)
        )
        self._clock = pygame.time.Clock()

        self._save  = SaveSystem()
        self._audio = AudioSystem()
        self._anim  = AnimationSystem()

        self._hud      = HUD(self._screen)
        self._pause    = PauseMenu(self._screen)
        self._save_ui  = SaveMenu(self._screen, self._save)
        self._sett_ui  = SettingsMenu(self._screen, self._audio)
        self._map_ui   = MapOverlay(self._screen)
        self._note_ui  = NoteOverlay(self._screen)
        self._exit_ui  = ExitOverlay(self._screen)

        self._state     = GS.PLAYING
        self._running   = True
        self._level_idx = 0
        self._load_level(self._level_idx, auto_restore=True)

        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)

    # ── Level loading ─────────────────────────────────────────────────────────

    def _load_level(self, idx: int, auto_restore: bool = False) -> None:
        paths = settings.LEVEL_PATHS
        path  = paths[idx % len(paths)]

        self._game_map = MapLoader.load(path)

        self._items: list[Item] = [
            Item(col, row, kind)
            for col, row, kind in self._game_map.items
        ]
        self._doors: list[Door] = [
            Door(col, row, TILE_TO_TYPE.get(self._kind_to_char(kind), "D"),
                 self._game_map)
            for col, row, kind in self._game_map.doors
        ]
        self._enemies: list[Enemy] = []

        self._raycaster = Raycaster(self._game_map)
        self._renderer  = Renderer(self._screen, self._game_map)

        spawn = self._game_map.spawn
        self._player = Player(spawn.x, spawn.y, self._game_map)

        # Exit world position
        ep = self._game_map.exit_pos
        self._exit_wx: float | None = (ep[0] + 0.5) * settings.TILE_SIZE if ep else None
        self._exit_wy: float | None = (ep[1] + 0.5) * settings.TILE_SIZE if ep else None

        if auto_restore:
            slot = self._save.latest_slot()
            if slot is not None:
                data = self._save.load(slot)
                if data:
                    restored = self._save.apply(
                        data, self._player, self._items, self._doors
                    )
                    self._level_idx = restored - 1
                    self._hud.notify("Save loaded  ·  Press E near doors")

        # Always show hint on start
        self._hud.notify("Collect keys → open doors → find EXIT")
        self._hud.notify("Walk over  📄  to read notes  |  E = interact")

    @staticmethod
    def _kind_to_char(kind: str) -> str:
        reverse = {v: k for k, v in TILE_TO_TYPE.items()}
        return reverse.get(kind, "D")

    # ── Main loop ─────────────────────────────────────────────────────────────

    def run(self) -> None:
        while self._running:
            dt = min(self._clock.tick(settings.TARGET_FPS) / 1000.0, 0.05)
            self._handle_events()

            if self._state == GS.PLAYING:
                self._update(dt)

            self._render()

            # Overlay layers drawn on top of 3-D view
            if self._state == GS.PAUSED:
                self._pause.draw()
            elif self._state == GS.SAVE:
                self._pause.draw()
                self._save_ui.draw()
            elif self._state == GS.SETTINGS:
                self._pause.draw()
                self._sett_ui.draw()
            elif self._state == GS.MAP:
                self._map_ui.draw(
                    self._game_map,
                    self._player.x, self._player.y, self._player.angle,
                    self._items, self._doors,
                )
            elif self._state == GS.NOTE:
                self._note_ui.draw()
            elif self._state == GS.EXIT:
                self._exit_ui.draw()

            pygame.display.flip()

        self._quit()

    # ── Events ────────────────────────────────────────────────────────────────

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._running = False

            # Note overlay catches input first
            if self._state == GS.NOTE:
                if self._note_ui.handle_event(event):
                    self._state = GS.PLAYING
                continue

            # Exit overlay
            if self._state == GS.EXIT:
                if self._exit_ui.handle_event(event):
                    self._next_level()
                continue

            if event.type == pygame.KEYDOWN:
                self._handle_keydown(event)

            if self._state == GS.PLAYING:
                self._player.handle_event(event)
            elif self._state == GS.PAUSED:
                self._handle_pause_event(event)
            elif self._state == GS.SAVE:
                self._handle_save_event(event)
            elif self._state == GS.SETTINGS:
                self._handle_settings_event(event)

    def _handle_keydown(self, event: pygame.event.Event) -> None:
        k = event.key
        if k == pygame.K_ESCAPE:
            if self._state == GS.PLAYING:
                self._enter_pause()
            elif self._state in (GS.PAUSED, GS.SAVE, GS.SETTINGS, GS.MAP):
                self._exit_pause()
        if k == pygame.K_F3:
            settings.DEBUG_MODE = not settings.DEBUG_MODE
        if k == pygame.K_TAB:
            if self._state == GS.PLAYING:
                if self._player.inventory.map_pieces > 0:
                    self._state = GS.MAP
                    self._audio.play("ui_select")
                else:
                    self._hud.notify("Find a MAP PIECE first!")
            elif self._state == GS.MAP:
                self._state = GS.PLAYING

    def _handle_pause_event(self, event: pygame.event.Event) -> None:
        action = self._pause.handle_event(event)
        if   action == "resume":   self._exit_pause()
        elif action == "save":
            self._state = GS.SAVE
            self._audio.play("ui_select")
        elif action == "settings":
            self._state = GS.SETTINGS
            self._audio.play("ui_select")
        elif action == "exit":
            self._auto_save()
            self._running = False

    def _handle_save_event(self, event: pygame.event.Event) -> None:
        result = self._save_ui.handle_event(event)
        if result is None:
            return
        if result == -1:
            self._state = GS.PAUSED
            self._audio.play("ui_back")
        else:
            self._save.save(result, self._player,
                            self._items, self._doors, self._level_idx + 1)
            self._hud.notify(f"Game saved  (slot {result + 1})")
            self._audio.play("save_ok")
            self._state = GS.PAUSED

    def _handle_settings_event(self, event: pygame.event.Event) -> None:
        if self._sett_ui.handle_event(event) == "back":
            self._state = GS.PAUSED
            self._audio.play("ui_back")

    def _enter_pause(self) -> None:
        self._state = GS.PAUSED
        pygame.mouse.set_visible(True)
        pygame.event.set_grab(False)

    def _exit_pause(self) -> None:
        self._state = GS.PLAYING
        pygame.mouse.set_visible(False)
        pygame.event.set_grab(True)

    # ── Update ────────────────────────────────────────────────────────────────

    def _update(self, dt: float) -> None:
        keys    = pygame.key.get_pressed()
        moving  = any(keys[k] for k in (
            pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d))

        self._player.update(dt, keys)
        self._hud.update(dt)
        self._anim.update(dt)
        self._audio.update(dt, moving)

        self._check_item_pickups()
        self._check_door_interactions()
        self._check_enemies(dt)
        self._check_exit()

    # ── Item pickups ──────────────────────────────────────────────────────────

    def _check_item_pickups(self) -> None:
        px, py = self._player.x, self._player.y
        for item in self._items:
            if not item.is_near(px, py):
                continue
            effect = item.collect()

            if item.is_note:
                # Open note reader instead of giving stat effect
                idx   = item.note_index
                lines = NOTE_TEXTS.get(idx, [f"Note {idx + 1}", "", "(empty)"])
                self._note_ui.show(lines)
                self._state = GS.NOTE
                self._audio.play("pickup_bat")
            else:
                self._player.apply_item_effect(effect)
                msg = self._pickup_msg(item.kind)
                self._hud.notify(msg)
                self._audio.play(self._pickup_sound(item.kind))

    # ── Door interactions ─────────────────────────────────────────────────────

    def _check_door_interactions(self) -> None:
        if not self._player.wants_interact:
            return
        self._player.wants_interact = False
        px, py = self._player.x, self._player.y

        for door in self._doors:
            if not door.is_near(px, py):
                continue
            ok = door.try_open(self._player.inventory)
            if ok:
                self._hud.notify("Door opened!")
                self._audio.play("door_open")
                # Show hint note after opening the last key door
                self._maybe_show_exit_hint(door)
            else:
                colour = door.kind.capitalize()
                self._hud.notify(
                    f"Locked!  Need the  {colour} Key"
                )
                self._audio.play("door_locked")
            break

    def _maybe_show_exit_hint(self, door: Door) -> None:
        """After opening a key door, check if all key doors are now open
        and if so remind the player where the exit is."""
        key_doors = [d for d in self._doors
                     if d.kind in ("red", "blue", "green", "golden")]
        all_open  = all(d.open for d in key_doors)
        if all_open and key_doors:
            hint_lines = [
                "ALL DOORS OPEN!",
                "",
                "You unlocked every key door.",
                "The wooden door (D) at the end",
                "of the corridor opens without",
                "a key — just press  [ E ].",
                "",
                "Beyond it lies the EXIT  ( E ).",
                "Step on it to escape!",
            ]
            self._note_ui.show(hint_lines)
            self._state = GS.NOTE

    # ── Exit detection ────────────────────────────────────────────────────────

    def _check_exit(self) -> None:
        if self._exit_wx is None:
            return
        import math
        dist = math.hypot(
            self._player.x - self._exit_wx,
            self._player.y - self._exit_wy,
        )
        if dist <= EXIT_RADIUS:
            total  = len(self._items)
            found  = sum(1 for it in self._items if not it.active)
            self._exit_ui.show(
                level       = self._level_idx + 1,
                health      = self._player.health,
                coins       = self._player.inventory.coins,
                items_found = found,
                items_total = total,
            )
            self._state = GS.EXIT
            self._audio.play("save_ok")

    def _next_level(self) -> None:
        self._level_idx += 1
        if self._level_idx >= len(settings.LEVEL_PATHS):
            # No more levels — back to level 1
            self._level_idx = 0
        self._load_level(self._level_idx)
        self._state = GS.PLAYING

    # ── Enemies ───────────────────────────────────────────────────────────────

    def _check_enemies(self, dt: float) -> None:
        px, py = self._player.x, self._player.y
        for enemy in self._enemies:
            dmg = enemy.update(dt, px, py)
            if dmg > 0:
                self._player.take_damage(dmg)
                self._hud.flash_damage()
        self._enemies = [e for e in self._enemies if e.alive]

    # ── Render ────────────────────────────────────────────────────────────────

    def _render(self) -> None:
        hits = self._raycaster.cast(
            self._player.x, self._player.y, self._player.angle
        )
        self._renderer.draw(
            hits,
            self._player.x, self._player.y, self._player.angle,
            self._player.flashlight_on,
            self._player.flashlight_battery,
            items  = self._items,
            doors  = self._doors,
            exit_pos = self._game_map.exit_pos,
        )
        self._hud.draw_crosshair()
        self._hud.draw(
            health        = self._player.health,
            stamina       = self._player.stamina,
            battery       = self._player.flashlight_battery,
            flashlight_on = self._player.flashlight_on,
            fps           = self._clock.get_fps(),
            level         = self._level_idx + 1,
            inventory     = self._player.inventory,
            debug         = settings.DEBUG_MODE,
        )

    # ── Helpers ───────────────────────────────────────────────────────────────

    @staticmethod
    def _pickup_msg(kind: str) -> str:
        return {
            "medkit":     "+ Health  (+30)",
            "battery":    "+ Battery (+40)",
            "coin":       "Coin collected!",
            "key_red":    "🔑 Red Key  — find the Red Door (R)",
            "key_blue":   "🔑 Blue Key — find the Blue Door (B)",
            "key_green":  "🔑 Green Key — find the Green Door (G)",
            "key_golden": "🔑 Golden Key — find the Golden Door (O)",
            "map_piece":  "Map piece found!  Press TAB to view map",
        }.get(kind, f"Picked up {kind}")

    @staticmethod
    def _pickup_sound(kind: str) -> str:
        if "key" in kind:    return "pickup_key"
        if kind == "medkit": return "pickup_med"
        if kind == "coin":   return "pickup_coin"
        return "pickup_bat"

    def _auto_save(self) -> None:
        self._save.save(settings.AUTO_SAVE_SLOT, self._player,
                        self._items, self._doors, self._level_idx + 1)

    def _quit(self) -> None:
        pygame.event.set_grab(False)
        pygame.mouse.set_visible(True)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
