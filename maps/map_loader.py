"""
MapLoader  –  reads a .txt level file and exposes a 2-D grid plus metadata.

Map legend
──────────
  #   solid wall
  .   empty floor
  P   player spawn
  E   level exit
  D   normal door  (press E)
  R   red key door
  B   blue key door
  G   green key door
  O   golden key door
  r   red key    (item)
  b   blue key   (item)
  g   green key  (item)
  o   golden key (item)
  m   medkit     (item)
  c   coin       (item)
  M   map piece  (item)
  t   battery    (item)
  1   note #1    (item — index 0)
  2   note #2    (item — index 1)
  3   note #3    (item — index 2)
  4   note #4    (item — index 3)
"""

from __future__ import annotations
from pathlib import Path
from typing import NamedTuple
import settings


class SpawnPoint(NamedTuple):
    x: float
    y: float


# Tiles that block movement
SOLID_TILES: frozenset[str] = frozenset({"#", "D", "R", "B", "G", "O"})


class GameMap:
    """Parsed tile grid with spawn, items, doors and exit metadata."""

    def __init__(
        self,
        grid: list[list[str]],
        spawn: SpawnPoint,
        items: list[tuple[int, int, str]],
        doors: list[tuple[int, int, str]],
        exit_pos: tuple[int, int] | None,
    ) -> None:
        self._grid    = grid
        self.spawn    = spawn
        self.items    = items      # (col, row, kind)
        self.doors    = doors      # (col, row, kind)
        self.exit_pos = exit_pos   # (col, row) or None
        self.rows     = len(grid)
        self.cols     = max(len(row) for row in grid) if grid else 1

    # ── Grid ──────────────────────────────────────────────────────────────────

    def is_wall(self, col: int, row: int) -> bool:
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            return True
        tile = self._grid[row][col] if col < len(self._grid[row]) else " "
        return tile in SOLID_TILES

    def tile_at(self, col: int, row: int) -> str:
        if row < 0 or row >= self.rows or col < 0 or col >= self.cols:
            return " "
        return self._grid[row][col] if col < len(self._grid[row]) else " "

    def set_tile(self, col: int, row: int, tile: str) -> None:
        if 0 <= row < self.rows and 0 <= col < len(self._grid[row]):
            self._grid[row][col] = tile

    def world_is_wall(self, wx: float, wy: float) -> bool:
        return self.is_wall(int(wx // settings.TILE_SIZE),
                            int(wy // settings.TILE_SIZE))


class MapLoader:
    """Reads a .txt level file and returns a GameMap."""

    ITEM_CHARS: dict[str, str] = {
        "r": "key_red",
        "b": "key_blue",
        "g": "key_green",
        "o": "key_golden",
        "m": "medkit",
        "c": "coin",
        "M": "map_piece",
        "t": "battery",
        "1": "note_0",
        "2": "note_1",
        "3": "note_2",
        "4": "note_3",
    }

    DOOR_CHARS: dict[str, str] = {
        "D": "door_normal",
        "R": "door_red",
        "B": "door_blue",
        "G": "door_green",
        "O": "door_golden",
    }

    @staticmethod
    def load(path: str | Path) -> GameMap:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Level file not found: {path}")

        grid:     list[list[str]]         = []
        spawn:    SpawnPoint | None       = None
        items:    list[tuple[int,int,str]]= []
        doors:    list[tuple[int,int,str]]= []
        exit_pos: tuple[int,int] | None   = None

        with path.open("r", encoding="utf-8") as fh:
            for r, raw_line in enumerate(fh):
                line = raw_line.rstrip("\n")
                row_chars: list[str] = []
                for c, ch in enumerate(line):
                    if ch == "P":
                        spawn = SpawnPoint(
                            x=(c + 0.5) * settings.TILE_SIZE,
                            y=(r + 0.5) * settings.TILE_SIZE,
                        )
                        row_chars.append(".")
                    elif ch == "E":
                        exit_pos = (c, r)
                        row_chars.append(".")   # exit tile is walkable
                    elif ch in MapLoader.ITEM_CHARS:
                        items.append((c, r, MapLoader.ITEM_CHARS[ch]))
                        row_chars.append(".")
                    elif ch in MapLoader.DOOR_CHARS:
                        doors.append((c, r, MapLoader.DOOR_CHARS[ch]))
                        row_chars.append(ch)
                    else:
                        row_chars.append(ch)
                grid.append(row_chars)

        if spawn is None:
            rows = len(grid)
            cols = max(len(row) for row in grid) if grid else 1
            spawn = SpawnPoint(
                x=(cols / 2) * settings.TILE_SIZE,
                y=(rows / 2) * settings.TILE_SIZE,
            )

        return GameMap(grid, spawn, items, doors, exit_pos)
