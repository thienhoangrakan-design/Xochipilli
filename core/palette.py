"""Retro Arcade 16-color palette and color utilities for Xochipilli."""

from __future__ import annotations

RGB = tuple[int, int, int]
RGBA = tuple[int, int, int, int]

ARCADE_VOID: RGB = (11, 10, 26)       # #0B0A1A
DEEP_CABINET: RGB = (27, 25, 56)     # #1B1938
CRT_SLATE: RGB = (53, 52, 92)        # #35345C
ELECTRIC_CYAN: RGB = (0, 229, 255)   # #00E5FF
ARCADE_MAGENTA: RGB = (255, 46, 136) # #FF2E88
COIN_GOLD: RGB = (255, 211, 0)       # #FFD300
LASER_GREEN: RGB = (46, 230, 107)    # #2EE66B
DANGER_RED: RGB = (255, 59, 48)      # #FF3B30
NEON_ORANGE: RGB = (255, 122, 0)     # #FF7A00
NEON_PURPLE: RGB = (157, 78, 221)    # #9D4EDD
RETRO_FELT: RGB = (19, 78, 58)       # #134E3A
RETRO_ICE: RGB = (42, 92, 130)       # #2A5C82
RETRO_WOOD: RGB = (124, 77, 58)      # #7C4D3A
PARCHMENT: RGB = (232, 222, 200)     # #E8DEC8
CRISP_WHITE: RGB = (244, 246, 255)   # #F4F6FF
INK_BLACK: RGB = (20, 18, 29)        # #14121D

HEX_PALETTE: dict[str, str] = {
    "ARCADE_VOID": "#0B0A1A",
    "DEEP_CABINET": "#1B1938",
    "CRT_SLATE": "#35345C",
    "ELECTRIC_CYAN": "#00E5FF",
    "ARCADE_MAGENTA": "#FF2E88",
    "COIN_GOLD": "#FFD300",
    "LASER_GREEN": "#2EE66B",
    "DANGER_RED": "#FF3B30",
    "NEON_ORANGE": "#FF7A00",
    "NEON_PURPLE": "#9D4EDD",
    "RETRO_FELT": "#134E3A",
    "RETRO_ICE": "#2A5C82",
    "RETRO_WOOD": "#7C4D3A",
    "PARCHMENT": "#E8DEC8",
    "CRISP_WHITE": "#F4F6FF",
    "INK_BLACK": "#14121D",
}

PALETTE_COLORS: dict[str, RGB] = {
    "ARCADE_VOID": ARCADE_VOID,
    "DEEP_CABINET": DEEP_CABINET,
    "CRT_SLATE": CRT_SLATE,
    "ELECTRIC_CYAN": ELECTRIC_CYAN,
    "ARCADE_MAGENTA": ARCADE_MAGENTA,
    "COIN_GOLD": COIN_GOLD,
    "LASER_GREEN": LASER_GREEN,
    "DANGER_RED": DANGER_RED,
    "NEON_ORANGE": NEON_ORANGE,
    "NEON_PURPLE": NEON_PURPLE,
    "RETRO_FELT": RETRO_FELT,
    "RETRO_ICE": RETRO_ICE,
    "RETRO_WOOD": RETRO_WOOD,
    "PARCHMENT": PARCHMENT,
    "CRISP_WHITE": CRISP_WHITE,
    "INK_BLACK": INK_BLACK,
}

# Single-character lookup used when compiling ASCII/char pixel art matrices.
CHAR_PALETTE: dict[str, RGB] = {
    "A": ARCADE_VOID,
    "B": DEEP_CABINET,
    "S": CRT_SLATE,
    "C": ELECTRIC_CYAN,
    "M": ARCADE_MAGENTA,
    "G": COIN_GOLD,
    "L": LASER_GREEN,
    "R": DANGER_RED,
    "O": NEON_ORANGE,
    "P": NEON_PURPLE,
    "F": RETRO_FELT,
    "I": RETRO_ICE,
    "D": RETRO_WOOD,
    "V": PARCHMENT,
    "W": CRISP_WHITE,
    "K": INK_BLACK,
}


def with_alpha(color: RGB, alpha: int) -> RGBA:
    """Return an RGBA tuple with alpha clamped to [0, 255]."""
    a = max(0, min(255, int(alpha)))
    return (color[0], color[1], color[2], a)


def dim_color(color: RGB, factor: float) -> RGB:
    """Scale RGB intensity by factor in [0, 1+]."""
    f = max(0.0, factor)
    return (
        max(0, min(255, int(color[0] * f))),
        max(0, min(255, int(color[1] * f))),
        max(0, min(255, int(color[2] * f))),
    )


def lerp_color(c1: RGB, c2: RGB, t: float) -> RGB:
    """Linearly interpolate between two RGB colors."""
    k = max(0.0, min(1.0, float(t)))
    return (
        int(c1[0] + (c2[0] - c1[0]) * k),
        int(c1[1] + (c2[1] - c1[1]) * k),
        int(c1[2] + (c2[2] - c1[2]) * k),
    )
