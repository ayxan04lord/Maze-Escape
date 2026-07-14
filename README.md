# 🌀 Maze Escape

A first-person raycasting maze game built from scratch with **Python** and **Pygame** — inspired by classic titles like Wolfenstein 3D. Explore dark dungeons, collect keys, outsmart enemies, and find the exit before your flashlight dies.

---

## 📸 Preview

> *Run the game to see it in action — no external assets required.*

---

## 🎮 Gameplay

You wake up inside a maze. The exit is locked behind key-coded doors. Find the keys, open the doors, survive the enemies, and escape.

- Navigate through multi-room labyrinths in first-person 3D
- Collect **coloured keys** (🔑 Red, Blue, Green, Golden) to unlock matching doors
- Pick up **medkits**, **batteries**, and **coins** scattered across the map
- Read **paper notes** left behind — they may hint at the path forward
- Find **map pieces** to unlock the TAB minimap overlay
- Reach the **EXIT tile** to complete the level

---

## ✨ Features

| Feature | Description |
|---|---|
| 🔦 DDA Raycasting Engine | Smooth pseudo-3D rendering using Digital Differential Analysis |
| 🤖 Enemy AI | Patrol → Chase → Search → Attack state machine |
| 🚪 Door System | Normal + 4 coloured key-locked doors |
| 🎒 Inventory | Keys, coins, medkits, batteries, map pieces, notes |
| 🔦 Flashlight | Battery drains over time — find batteries to refill |
| 🗺️ Map Overlay | Full-screen map view (TAB) once a map piece is collected |
| 💾 Save / Load | 3 save slots + auto-save on exit |
| 🎵 Audio System | Background music + SFX (footsteps, pickups, doors) |
| ⚙️ Settings Menu | Audio volume controls in-game |
| 🏃 Sprint | Hold Shift to sprint — stamina drains and regenerates |

---

## 🕹️ Controls

| Key | Action |
|---|---|
| `W A S D` | Move |
| `Mouse` | Look around |
| `Left Shift` | Sprint |
| `E` | Interact with doors / pick up notes |
| `F` | Toggle flashlight |
| `TAB` | Open map (requires map piece) |
| `ESC` | Pause menu |
| `F3` | Toggle debug info |

---

## 🗂️ Project Structure

```
maze-escape/
├── main.py               # Game loop, state machine
├── settings.py           # All constants and tunable values
├── engine/
│   ├── raycaster.py      # DDA raycasting core
│   ├── renderer.py       # 3D wall/floor/ceiling drawing
│   ├── camera.py         # Player camera & mouse look
│   └── collision.py      # Circle-based collision system
├── entities/
│   ├── player.py         # Player movement, stats, flashlight
│   ├── enemy.py          # Enemy AI state machine
│   ├── door.py           # Coloured key-locked doors
│   ├── item.py           # Pickups (keys, medkits, coins, notes)
│   └── npc.py            # Non-player characters
├── maps/
│   ├── map_loader.py     # Parses .txt level files
│   └── levels/
│       ├── level_01.txt  # Room-based dungeon layout
│       └── level_02.txt  # Spiral maze layout
├── systems/
│   ├── ui.py             # HUD, menus, overlays
│   ├── inventory.py      # Player inventory logic
│   ├── save.py           # Save/load system (JSON)
│   ├── audio.py          # Music & SFX manager
│   └── animation.py      # Sprite animation system
└── assets/
    ├── textures/
    ├── sounds/
    ├── music/
    └── fonts/
```

---

## 🗺️ Map Format

Levels are plain `.txt` files. Each character represents one tile:

| Char | Tile |
|---|---|
| `#` | Wall |
| `.` | Empty floor |
| `P` | Player spawn |
| `E` | Exit |
| `D` | Normal door |
| `R` `B` `G` `O` | Red / Blue / Green / Golden door |
| `r` `b` `g` `o` | Matching key pickups |
| `1` `2` `3` `4` | Note pickups |
| `m` | Medkit |
| `t` | Battery |
| `c` | Coin |

---

## ⚙️ Requirements

- Python **3.10+**
- Pygame **2.x**

```bash
pip install pygame
```

---

## 🚀 Running the Game

```bash
git clone https://github.com/ayxan04lord/Maze-Escape.git
cd Maze-Escape
python main.py
```

---

## 🔧 Configuration

All game constants live in `settings.py` — no magic numbers in the codebase.

```python
SCREEN_WIDTH  = 1280
SCREEN_HEIGHT = 720
TARGET_FPS    = 60
FOV           = 1.0472   # 60 degrees
TILE_SIZE     = 64
PLAYER_SPEED  = 3.0
```

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).
