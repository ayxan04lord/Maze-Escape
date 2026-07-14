"""
Player  –  first-person character.

Phase 2 additions
─────────────────
  • Inventory integration
  • Item pickup via interaction system (called from Game)
  • Key display property
"""

from __future__ import annotations
import math
import pygame
import settings
from engine.camera import Camera
from engine.collision import CollisionSystem
from maps.map_loader import GameMap
from systems.inventory import Inventory


class Player:
    """Represents the human-controlled first-person character."""

    def __init__(self, x: float, y: float, game_map: GameMap) -> None:
        self.x: float = x
        self.y: float = y

        self.camera: Camera = Camera(angle=0.0)
        self._collision: CollisionSystem = CollisionSystem(game_map)

        # Stats
        self.health: int = settings.PLAYER_MAX_HEALTH
        self.stamina: float = settings.PLAYER_MAX_STAMINA
        self.flashlight_battery: float = settings.FLASHLIGHT_MAX_BATTERY
        self.flashlight_on: bool = False

        # Inventory
        self.inventory: Inventory = Inventory()

        # Runtime
        self._sprinting: bool = False

        # One-shot event flags (read by Game each frame, then cleared)
        self.wants_interact: bool = False

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        self._handle_rotation(dt, keys)
        self._handle_movement(dt, keys)
        self._handle_stamina(dt, keys)
        self._handle_flashlight(dt)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_f:
                self.flashlight_on = not self.flashlight_on
            if event.key == pygame.K_e:
                self.wants_interact = True
        elif event.type == pygame.MOUSEMOTION:
            self.camera.apply_mouse(event.rel[0])

    # ── Movement ──────────────────────────────────────────────────────────────

    def _handle_rotation(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        self.camera.update(dt, keys)

    def _handle_movement(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        angle = self.camera.angle
        speed = settings.PLAYER_SPEED * settings.TILE_SIZE * dt

        self._sprinting = bool(keys[pygame.K_LSHIFT]) and self.stamina > 0
        if self._sprinting:
            speed *= settings.PLAYER_SPRINT_MULT

        dx = dy = 0.0
        if keys[pygame.K_w]:
            dx += math.cos(angle) * speed
            dy += math.sin(angle) * speed
        if keys[pygame.K_s]:
            dx -= math.cos(angle) * speed
            dy -= math.sin(angle) * speed
        strafe = angle + math.pi / 2
        if keys[pygame.K_a]:
            dx -= math.cos(strafe) * speed
            dy -= math.sin(strafe) * speed
        if keys[pygame.K_d]:
            dx += math.cos(strafe) * speed
            dy += math.sin(strafe) * speed

        if dx or dy:
            self.x, self.y = self._collision.move(self.x, self.y, dx, dy)

    # ── Stats ─────────────────────────────────────────────────────────────────

    def _handle_stamina(self, dt: float, keys: pygame.key.ScancodeWrapper) -> None:
        moving = any(keys[k] for k in (pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d))
        if self._sprinting and moving:
            self.stamina = max(0.0, self.stamina - settings.PLAYER_STAMINA_DRAIN * dt)
        else:
            self.stamina = min(
                settings.PLAYER_MAX_STAMINA,
                self.stamina + settings.PLAYER_STAMINA_REGEN * dt,
            )

    def _handle_flashlight(self, dt: float) -> None:
        if self.flashlight_on:
            self.flashlight_battery = max(
                0.0, self.flashlight_battery - settings.FLASHLIGHT_DRAIN * dt
            )
            if self.flashlight_battery == 0.0:
                self.flashlight_on = False

    # ── Item effect application ───────────────────────────────────────────────

    def apply_item_effect(self, effect: dict) -> None:
        """Apply collected item stats directly or delegate to inventory."""
        if "health" in effect:
            self.heal(effect["health"])
        if "battery" in effect:
            self.flashlight_battery = min(
                settings.FLASHLIGHT_MAX_BATTERY,
                self.flashlight_battery + effect["battery"],
            )
        # Everything else goes to the inventory
        self.inventory.apply_effect({k: v for k, v in effect.items()
                                     if k not in ("health", "battery")})

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def angle(self) -> float:
        return self.camera.angle

    def is_alive(self) -> bool:
        return self.health > 0

    def take_damage(self, amount: int) -> None:
        self.health = max(0, self.health - amount)

    def heal(self, amount: int) -> None:
        self.health = min(settings.PLAYER_MAX_HEALTH, self.health + amount)
