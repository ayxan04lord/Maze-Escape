"""
Enemy  –  Phase 4 AI entity (skeleton ready for full implementation).

State machine
─────────────
  PATROL  →  moves along a patrol path
  CHASE   →  runs toward the player
  SEARCH  →  investigates last known player position
  ATTACK  →  strikes the player when in range
  DEAD    →  plays death, then removed

All AI logic is in _tick_<state>() methods so each state is isolated
and easy to extend or replace.
"""

from __future__ import annotations
import math
import pygame
import settings
from engine.collision import CollisionSystem
from maps.map_loader import GameMap


class EnemyState:
    PATROL = "patrol"
    CHASE  = "chase"
    SEARCH = "search"
    ATTACK = "attack"
    DEAD   = "dead"


class Enemy:
    """Base enemy class.  Subclass to create specific enemy types."""

    def __init__(
        self,
        x: float,
        y: float,
        game_map: GameMap,
        patrol_points: list[tuple[float, float]] | None = None,
        hp:           int   = 50,
        speed:        float = 1.8,
        damage:       int   = 10,
        vision_range: float = 6.0,   # in tile units
        hearing_range:float = 4.0,
        attack_range: float = 0.8,
    ) -> None:
        self.x = x
        self.y = y
        self.hp           = hp
        self.max_hp       = hp
        self.speed        = speed * settings.TILE_SIZE
        self.damage       = damage
        self.vision_range = vision_range * settings.TILE_SIZE
        self.hearing_range= hearing_range * settings.TILE_SIZE
        self.attack_range = attack_range * settings.TILE_SIZE

        self.state: str = EnemyState.PATROL
        self.alive: bool = True

        self._collision    = CollisionSystem(game_map)
        self._map          = game_map
        self._patrol_pts   = patrol_points or []
        self._patrol_idx   = 0
        self._last_seen_x  = 0.0
        self._last_seen_y  = 0.0
        self._attack_cd    = 0.0   # cooldown timer
        self._search_timer = 0.0

    # ── Update ────────────────────────────────────────────────────────────────

    def update(self, dt: float, player_x: float, player_y: float) -> int:
        """
        Tick the enemy AI.
        Returns damage dealt to the player this frame (0 most of the time).
        """
        if not self.alive:
            return 0

        self._attack_cd = max(0.0, self._attack_cd - dt)
        dist = self._dist(player_x, player_y)

        # ── State transitions ──
        if self.state != EnemyState.DEAD:
            if dist <= self.attack_range:
                self.state = EnemyState.ATTACK
            elif self._can_see(player_x, player_y, dist):
                self._last_seen_x = player_x
                self._last_seen_y = player_y
                self.state = EnemyState.CHASE
            elif self.state == EnemyState.CHASE:
                # Lost sight → search
                self.state = EnemyState.SEARCH
                self._search_timer = 3.0

        # ── State tick ──
        damage = 0
        if   self.state == EnemyState.PATROL: self._tick_patrol(dt)
        elif self.state == EnemyState.CHASE:  self._tick_chase(dt, player_x, player_y)
        elif self.state == EnemyState.SEARCH: self._tick_search(dt)
        elif self.state == EnemyState.ATTACK: damage = self._tick_attack(dt)

        return damage

    # ── State handlers ────────────────────────────────────────────────────────

    def _tick_patrol(self, dt: float) -> None:
        if not self._patrol_pts:
            return
        tx, ty = self._patrol_pts[self._patrol_idx]
        if self._move_toward(tx, ty, dt):
            self._patrol_idx = (self._patrol_idx + 1) % len(self._patrol_pts)

    def _tick_chase(self, dt: float, px: float, py: float) -> None:
        self._move_toward(px, py, dt)

    def _tick_search(self, dt: float) -> None:
        self._search_timer -= dt
        self._move_toward(self._last_seen_x, self._last_seen_y, dt)
        if self._search_timer <= 0:
            self.state = EnemyState.PATROL

    def _tick_attack(self, dt: float) -> int:
        if self._attack_cd <= 0:
            self._attack_cd = 1.2   # attack once per 1.2 seconds
            return self.damage
        return 0

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _move_toward(self, tx: float, ty: float, dt: float) -> bool:
        """Move one step toward (tx, ty).  Returns True when arrived."""
        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        if dist < 4.0:
            return True
        step = self.speed * dt / dist
        nx, ny = self._collision.move(self.x, self.y, dx * step, dy * step)
        self.x, self.y = nx, ny
        return False

    def _dist(self, px: float, py: float) -> float:
        return math.hypot(self.x - px, self.y - py)

    def _can_see(self, px: float, py: float, dist: float) -> bool:
        """Simple LOS check using DDA step — returns True if unobstructed."""
        if dist > self.vision_range:
            return False
        steps = int(dist / (settings.TILE_SIZE * 0.3))
        if steps < 1:
            return True
        dx = (px - self.x) / steps
        dy = (py - self.y) / steps
        for i in range(1, steps):
            cx = self.x + dx * i
            cy = self.y + dy * i
            if self._map.world_is_wall(cx, cy):
                return False
        return True

    def take_damage(self, amount: int) -> None:
        self.hp = max(0, self.hp - amount)
        if self.hp == 0:
            self.alive = False
            self.state = EnemyState.DEAD

    # ── Sprite data (Phase 5 billboard rendering) ─────────────────────────────

    @property
    def screen_color(self) -> tuple[int, int, int]:
        """Colour used for minimap dot (replace with sprite in Phase 5)."""
        return (220, 80, 80)
