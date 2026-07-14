"""
AudioSystem  –  wraps pygame.mixer for music + procedural/positional SFX.

Since we have no audio asset files, all sounds are generated procedurally
using numpy-style math through pygame's sndarray (or fallback sine waves).
This means the game works out-of-the-box with zero external files.

Sound channels
──────────────
  0  footsteps
  1  doors
  2  items / keys
  3  UI
  4  ambient / wind
  5-7  reserved for enemies (Phase 4)

Positional audio
────────────────
For 3-D sounds we compute left/right volume from the angle between the
player's facing direction and the sound source.
"""

from __future__ import annotations
import math
import array
import pygame
import settings

# ── Constants ─────────────────────────────────────────────────────────────────
SAMPLE_RATE   = 22050
CHANNELS_OUT  = 2          # stereo
BUFFER        = 512
NUM_CHANNELS  = 8


def _sine_wave(freq: float, duration: float, volume: float = 0.4) -> pygame.Sound:
    """Generate a simple sine-wave sound."""
    n_samples = int(SAMPLE_RATE * duration)
    buf = array.array("h")   # signed 16-bit
    peak = int(32767 * volume)
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        val = int(peak * math.sin(2 * math.pi * freq * t))
        buf.append(val)
        buf.append(val)   # second channel (stereo)
    sound = pygame.sndarray.make_sound(
        __import__("numpy").frombuffer(buf, dtype="int16").reshape(-1, 2)
        if _has_numpy() else _buf_to_surface(buf)
    )
    return sound


def _has_numpy() -> bool:
    try:
        import numpy  # noqa: F401
        return True
    except ImportError:
        return False


def _buf_to_surface(buf: array.array) -> pygame.Surface:
    """Fallback: create sound directly from array without numpy."""
    snd = pygame.sndarray.make_sound(
        pygame.sndarray.array(pygame.mixer.Sound(buffer=bytes(buf)))
    )
    return snd


def _make_sound_direct(freq: float, duration: float, volume: float = 0.4) -> pygame.Sound:
    """Generate sound using only stdlib — works without numpy."""
    n_samples = int(SAMPLE_RATE * duration)
    peak      = int(32767 * volume)
    buf       = bytearray(n_samples * 4)   # 16-bit stereo = 4 bytes/sample
    for i in range(n_samples):
        t   = i / SAMPLE_RATE
        val = int(peak * math.sin(2 * math.pi * freq * t))
        val = max(-32768, min(32767, val))
        lo  = val & 0xFF
        hi  = (val >> 8) & 0xFF
        idx = i * 4
        buf[idx]     = lo; buf[idx + 1] = hi   # left
        buf[idx + 2] = lo; buf[idx + 3] = hi   # right
    return pygame.mixer.Sound(buffer=bytes(buf))


class AudioSystem:
    """Central audio manager.  Call update() every frame for footsteps."""

    def __init__(self) -> None:
        if not pygame.mixer.get_init():
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16,
                              channels=CHANNELS_OUT, buffer=BUFFER)
        pygame.mixer.set_num_channels(NUM_CHANNELS)

        self._enabled       = True
        self._music_volume  = 0.4
        self._sfx_volume    = 0.6

        # Pre-generate procedural sounds
        self._sounds: dict[str, pygame.Sound] = self._build_sounds()

        # Footstep timer
        self._step_timer    = 0.0
        self._step_interval = 0.45   # seconds between footstep clicks

        # Channel assignments
        self._ch_foot   = pygame.mixer.Channel(0)
        self._ch_door   = pygame.mixer.Channel(1)
        self._ch_item   = pygame.mixer.Channel(2)
        self._ch_ui     = pygame.mixer.Channel(3)
        self._ch_amb    = pygame.mixer.Channel(4)

        # Start ambient loop
        self._start_ambient()

    # ── Sound bank ────────────────────────────────────────────────────────────

    def _build_sounds(self) -> dict[str, pygame.Sound]:
        mk = _make_sound_direct
        return {
            # short click for footsteps
            "footstep":   mk(180,  0.06, 0.15),
            # door creak (low thud)
            "door_open":  mk(120,  0.25, 0.35),
            "door_locked":mk(350,  0.12, 0.25),
            # item pickup tones
            "pickup_key": mk(880,  0.18, 0.30),
            "pickup_med": mk(660,  0.20, 0.30),
            "pickup_coin":mk(1200, 0.10, 0.25),
            "pickup_bat": mk(760,  0.15, 0.28),
            # UI
            "ui_select":  mk(700,  0.08, 0.20),
            "ui_back":    mk(400,  0.08, 0.20),
            # save
            "save_ok":    mk(550,  0.30, 0.25),
            # ambient wind (very quiet low rumble)
            "ambient":    mk(55,   1.00, 0.05),
        }

    # ── Ambient ───────────────────────────────────────────────────────────────

    def _start_ambient(self) -> None:
        if not self._enabled:
            return
        snd = self._sounds.get("ambient")
        if snd:
            snd.set_volume(self._sfx_volume * 0.12)
            self._ch_amb.play(snd, loops=-1)

    # ── Public API ────────────────────────────────────────────────────────────

    def update(self, dt: float, player_moving: bool) -> None:
        """Tick footstep timer."""
        if not self._enabled or not player_moving:
            self._step_timer = 0.0
            return
        self._step_timer += dt
        if self._step_timer >= self._step_interval:
            self._step_timer = 0.0
            self._play_sfx("footstep", self._ch_foot)

    def play(self, name: str) -> None:
        """Play a named sound on an appropriate channel."""
        if not self._enabled:
            return
        channel_map = {
            "door_open":   self._ch_door,
            "door_locked": self._ch_door,
            "pickup_key":  self._ch_item,
            "pickup_med":  self._ch_item,
            "pickup_coin": self._ch_item,
            "pickup_bat":  self._ch_item,
            "ui_select":   self._ch_ui,
            "ui_back":     self._ch_ui,
            "save_ok":     self._ch_ui,
        }
        ch = channel_map.get(name, self._ch_ui)
        self._play_sfx(name, ch)

    def play_positional(
        self,
        name: str,
        src_x: float, src_y: float,
        player_x: float, player_y: float,
        player_angle: float,
        max_dist: float = 400.0,
    ) -> None:
        """Play a sound with left/right panning based on source direction."""
        if not self._enabled:
            return
        dx = src_x - player_x
        dy = src_y - player_y
        dist = math.hypot(dx, dy)
        if dist > max_dist:
            return

        volume = self._sfx_volume * (1.0 - dist / max_dist)
        angle_to  = math.atan2(dy, dx)
        rel_angle = (angle_to - player_angle) % (2 * math.pi)

        # pan: -1 = full left, +1 = full right
        pan = math.sin(rel_angle)
        l_vol = volume * (1.0 - max(pan, 0.0))
        r_vol = volume * (1.0 + min(pan, 0.0))

        snd = self._sounds.get(name)
        if snd:
            snd.set_volume(max(l_vol, r_vol))
            self._ch_item.play(snd)

    def toggle(self) -> None:
        self._enabled = not self._enabled
        if not self._enabled:
            pygame.mixer.pause()
        else:
            pygame.mixer.unpause()

    def set_sfx_volume(self, v: float) -> None:
        self._sfx_volume = max(0.0, min(v, 1.0))

    def set_music_volume(self, v: float) -> None:
        self._music_volume = max(0.0, min(v, 1.0))
        pygame.mixer.music.set_volume(self._music_volume)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _play_sfx(self, name: str, channel: pygame.mixer.Channel) -> None:
        snd = self._sounds.get(name)
        if snd:
            snd.set_volume(self._sfx_volume)
            channel.play(snd)
