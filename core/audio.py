"""Procedural 8-bit chiptune sound synthesizer using pure Python math + array."""

from __future__ import annotations

import array
import logging
import math
import random

import pygame

_LOGGER = logging.getLogger("xochipilli")


class ChiptuneSynth:
    """Synthesizes retro arcade sound effects into pygame.mixer.Sound at startup."""

    SAMPLE_RATE = 22050

    def __init__(self, muted: bool = False) -> None:
        self.muted = muted
        self.available = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._init_mixer()
        if self.available:
            try:
                self._build_all_sounds()
            except Exception as exc:
                _LOGGER.warning("Audio sound build failed (%s); continuing muted", exc)
                self.available = False
                self._sounds = {}

    def _init_mixer(self) -> None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(
                    frequency=self.SAMPLE_RATE,
                    size=-16,
                    channels=1,
                    buffer=512,
                )
            self.available = pygame.mixer.get_init() is not None
        except Exception as exc:
            _LOGGER.warning("Audio mixer unavailable (%s); continuing without sound", exc)
            self.available = False

    def _synth_wave(
        self,
        freq_start: float,
        freq_end: float,
        duration: float,
        wave: str = "square",
        volume: float = 0.3,
        duty: float = 0.5,
        fade_out: float = 0.02,
    ) -> array.array:
        n_samples = max(1, int(self.SAMPLE_RATE * duration))
        out = array.array("h")
        phase = 0.0
        rng = random.Random(42)
        fade_samples = min(n_samples, max(1, int(self.SAMPLE_RATE * fade_out)))
        max_amp = 32767 * max(0.0, min(1.0, volume))

        for i in range(n_samples):
            t = i / max(1, n_samples - 1)
            freq = freq_start + (freq_end - freq_start) * t
            phase = (phase + freq / self.SAMPLE_RATE) % 1.0

            if wave == "square":
                raw = 1.0 if phase < duty else -1.0
            elif wave == "triangle":
                raw = 4.0 * abs(phase - 0.5) - 1.0
            elif wave == "saw":
                raw = 2.0 * phase - 1.0
            elif wave == "noise":
                raw = rng.uniform(-1.0, 1.0)
            else:
                raw = math.sin(2.0 * math.pi * phase)

            env = 1.0
            if i >= n_samples - fade_samples:
                env = (n_samples - i) / fade_samples

            sample = int(raw * max_amp * env)
            out.append(max(-32767, min(32767, sample)))
        return out

    def _compile(self, segments: list[tuple[float, float, float, str, float]]) -> pygame.mixer.Sound:
        buf = array.array("h")
        for f0, f1, dur, wave, vol in segments:
            buf.extend(self._synth_wave(f0, f1, dur, wave=wave, volume=vol))
        return pygame.mixer.Sound(buffer=buf)

    def _build_all_sounds(self) -> None:
        self._sounds = {
            "coin": self._compile([
                (987.77, 987.77, 0.07, "square", 0.28),
                (1318.51, 1318.51, 0.26, "square", 0.28),
            ]),
            "click": self._compile([
                (720.0, 520.0, 0.045, "square", 0.22),
            ]),
            "hover": self._compile([
                (540.0, 620.0, 0.025, "triangle", 0.14),
            ]),
            "move": self._compile([
                (440.0, 580.0, 0.04, "triangle", 0.22),
            ]),
            "place": self._compile([
                (330.0, 520.0, 0.05, "square", 0.24),
                (660.0, 660.0, 0.04, "triangle", 0.22),
            ]),
            "flip": self._compile([
                (480.0, 860.0, 0.055, "triangle", 0.24),
            ]),
            "match": self._compile([
                (523.25, 523.25, 0.06, "square", 0.24),
                (659.25, 659.25, 0.06, "square", 0.24),
                (783.99, 783.99, 0.12, "square", 0.26),
            ]),
            "miss": self._compile([
                (280.0, 180.0, 0.12, "saw", 0.20),
            ]),
            "win": self._compile([
                (523.25, 523.25, 0.08, "square", 0.25),
                (659.25, 659.25, 0.08, "square", 0.25),
                (783.99, 783.99, 0.08, "square", 0.25),
                (1046.50, 1046.50, 0.24, "square", 0.28),
            ]),
            "lose": self._compile([
                (392.00, 349.23, 0.11, "saw", 0.22),
                (329.63, 261.63, 0.13, "saw", 0.22),
                (220.00, 146.83, 0.22, "saw", 0.22),
            ]),
            "draw": self._compile([
                (440.0, 440.0, 0.09, "triangle", 0.24),
                (392.0, 392.0, 0.14, "triangle", 0.24),
            ]),
            "error": self._compile([
                (180.0, 130.0, 0.14, "square", 0.24),
            ]),
            "connect": self._compile([
                (440.0, 440.0, 0.05, "square", 0.22),
                (659.25, 880.0, 0.11, "square", 0.24),
            ]),
            "disconnect": self._compile([
                (520.0, 220.0, 0.18, "saw", 0.22),
            ]),
            "capture": self._compile([
                (520.0, 740.0, 0.055, "square", 0.25),
                (880.0, 1046.5, 0.08, "square", 0.24),
            ]),
            "wall": self._compile([
                (220.0, 140.0, 0.07, "square", 0.24),
            ]),
            "hit": self._compile([
                (240.0, 90.0, 0.11, "noise", 0.26),
                (190.0, 110.0, 0.09, "saw", 0.22),
            ]),
            "sunk": self._compile([
                (260.0, 70.0, 0.18, "noise", 0.30),
                (160.0, 65.0, 0.22, "saw", 0.25),
            ]),
            "deal": self._compile([
                (700.0, 950.0, 0.025, "noise", 0.18),
                (520.0, 640.0, 0.025, "triangle", 0.18),
            ]),
            "chip": self._compile([
                (1100.0, 1480.0, 0.05, "square", 0.22),
            ]),
            "bluff": self._compile([
                (240.0, 420.0, 0.12, "saw", 0.22),
            ]),
            "bell": self._compile([
                (880.0, 880.0, 0.05, "square", 0.24),
                (1320.0, 1320.0, 0.08, "square", 0.24),
            ]),
            "clack_low": self._compile([
                (420.0, 260.0, 0.032, "square", 0.24),
                (300.0, 160.0, 0.015, "noise", 0.16),
            ]),
            "clack_mid": self._compile([
                (720.0, 460.0, 0.030, "square", 0.26),
                (520.0, 280.0, 0.014, "noise", 0.18),
            ]),
            "clack_high": self._compile([
                (1080.0, 740.0, 0.028, "square", 0.28),
                (820.0, 460.0, 0.014, "noise", 0.20),
            ]),
            "cushion": self._compile([
                (180.0, 110.0, 0.045, "triangle", 0.26),
                (140.0, 90.0, 0.018, "noise", 0.12),
            ]),
            "pocket": self._compile([
                (420.0, 140.0, 0.11, "triangle", 0.26),
                (160.0, 110.0, 0.035, "square", 0.20),
            ]),
            "sweep": self._compile([
                (900.0, 1400.0, 0.06, "noise", 0.18),
            ]),
            "pin_hit": self._compile([
                (640.0, 410.0, 0.035, "square", 0.24),
                (480.0, 240.0, 0.025, "noise", 0.20),
            ]),
            "strike": self._compile([
                (523.25, 523.25, 0.07, "square", 0.26),
                (659.25, 659.25, 0.07, "square", 0.26),
                (783.99, 783.99, 0.07, "square", 0.26),
                (1046.50, 1046.50, 0.14, "square", 0.30),
            ]),
            "spare": self._compile([
                (783.99, 783.99, 0.06, "square", 0.25),
                (987.77, 987.77, 0.06, "square", 0.25),
                (1174.66, 1174.66, 0.10, "square", 0.26),
            ]),
            "gutter": self._compile([
                (320.0, 110.0, 0.22, "saw", 0.22),
            ]),
            "cue_shot": self._compile([
                (520.0, 280.0, 0.028, "square", 0.24),
                (380.0, 190.0, 0.014, "noise", 0.16),
            ]),
            "stone_slide": self._compile([
                (300.0, 480.0, 0.09, "noise", 0.16),
            ]),
            "hop": self._compile([
                (520.0, 820.0, 0.045, "square", 0.22),
            ]),
            "dice": self._compile([
                (440.0, 320.0, 0.03, "noise", 0.22),
                (620.0, 480.0, 0.03, "square", 0.18),
                (540.0, 680.0, 0.035, "noise", 0.22),
            ]),
            "promote": self._compile([
                (523.25, 523.25, 0.05, "square", 0.24),
                (659.25, 659.25, 0.05, "square", 0.24),
                (1046.50, 1046.50, 0.11, "square", 0.28),
            ]),
            "check": self._compile([
                (880.0, 880.0, 0.06, "square", 0.26),
                (659.25, 659.25, 0.09, "square", 0.26),
            ]),
            "ko": self._compile([
                (310.0, 130.0, 0.16, "saw", 0.26),
            ]),
            "highscore": self._compile([
                (523.25, 523.25, 0.06, "square", 0.26),
                (659.25, 659.25, 0.06, "square", 0.26),
                (783.99, 783.99, 0.06, "square", 0.26),
                (1046.50, 1046.50, 0.08, "square", 0.28),
                (1318.51, 1318.51, 0.22, "square", 0.30),
            ]),
        }

    def set_muted(self, muted: bool) -> None:
        self.muted = bool(muted)

    def toggle_mute(self) -> bool:
        self.muted = not self.muted
        return self.muted

    def play(self, name: str) -> None:
        if self.muted or not self.available:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            try:
                snd.play()
            except Exception:
                pass

    def play_impact(self, kind: str, impact_speed: float, max_speed: float = 400.0) -> None:
        """Play an impact sound whose pitch tier and volume scale with impact_speed."""
        if self.muted or not self.available:
            return
        intensity = max(0.08, min(1.0, impact_speed / max(1.0, max_speed)))
        if kind in ("clack", "body"):
            if intensity < 0.33:
                snd_name = "clack_low"
            elif intensity < 0.66:
                snd_name = "clack_mid"
            else:
                snd_name = "clack_high"
        else:
            snd_name = kind
        snd = self._sounds.get(snd_name)
        if snd is not None:
            try:
                ch = snd.play()
                if ch is not None:
                    ch.set_volume(0.18 + 0.82 * intensity)
            except Exception:
                pass
