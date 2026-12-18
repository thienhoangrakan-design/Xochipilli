"""Procedural pixel-art sprite compiler, CRT overlay, textures, and particle FX."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from core.palette import (
    ARCADE_MAGENTA,
    ARCADE_VOID,
    CHAR_PALETTE,
    COIN_GOLD,
    CRT_SLATE,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    INK_BLACK,
    RGB,
    dim_color,
    with_alpha,
)


def compile_matrix(
    matrix: list[str],
    palette: dict[str, RGB] | None = None,
    scale: int = 1,
) -> pygame.Surface:
    """Compile a character-matrix sprite into a crisp nearest-neighbor Surface."""
    pal = palette or CHAR_PALETTE
    height = len(matrix)
    width = max((len(row) for row in matrix), default=1)
    surf = pygame.Surface((width, height), pygame.SRCALPHA)
    for y, row in enumerate(matrix):
        for x, ch in enumerate(row):
            if ch in (".", " "):
                continue
            color = pal.get(ch)
            if color is not None:
                surf.set_at((x, y), (*color, 255))
    if scale > 1:
        return pygame.transform.scale(surf, (width * scale, height * scale))
    return surf


def make_arcade_grid_bg(
    width: int,
    height: int,
    bg: RGB = ARCADE_VOID,
    grid_color: RGB = DEEP_CABINET,
    spacing: int = 16,
) -> pygame.Surface:
    """Generate a subtle tiled arcade grid background surface."""
    surf = pygame.Surface((width, height))
    surf.fill(bg)
    for x in range(0, width, spacing):
        pygame.draw.line(surf, grid_color, (x, 0), (x, height))
    for y in range(0, height, spacing):
        pygame.draw.line(surf, grid_color, (0, y), (width, y))
    return surf


def make_crt_overlay(width: int = 640, height: int = 360) -> pygame.Surface:
    """Generate a pre-baked ~12% horizontal scanline + soft 4-corner vignette overlay."""
    overlay = pygame.Surface((width, height), pygame.SRCALPHA)
    # Horizontal scanlines every 2 pixels (~12% opacity -> alpha 30)
    for y in range(1, height, 2):
        pygame.draw.line(overlay, (0, 0, 0, 30), (0, y), (width, y))

    # Subtle edge/corner vignette rings
    for i in range(16):
        alpha = max(0, int((16 - i) * 3.5))
        rect = pygame.Rect(i, i, width - 2 * i, height - 2 * i)
        if rect.w > 0 and rect.h > 0:
            pygame.draw.rect(overlay, (0, 0, 0, alpha), rect, 1)
    return overlay


def draw_panel(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: RGB = DEEP_CABINET,
    border: RGB = CRT_SLATE,
    accent: RGB | None = None,
    shadow: bool = True,
) -> None:
    """Draw a retro beveled arcade panel with optional shadow and neon corner pixels."""
    if shadow:
        sh_rect = rect.move(2, 2)
        pygame.draw.rect(surface, INK_BLACK, sh_rect)
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, border, rect, 1)
    if accent is not None:
        # Top accent stripe and corner highlights
        pygame.draw.line(surface, accent, (rect.left + 1, rect.top + 1), (rect.right - 2, rect.top + 1))
        for cx, cy in (
            (rect.left, rect.top),
            (rect.right - 2, rect.top),
            (rect.left, rect.bottom - 2),
            (rect.right - 2, rect.bottom - 2),
        ):
            pygame.draw.rect(surface, accent, (cx, cy, 2, 2))


def draw_neon_line(
    surface: pygame.Surface,
    color: RGB,
    start: tuple[int, int],
    end: tuple[int, int],
    width: int = 3,
) -> None:
    """Draw a crisp 2-pass pixel neon line."""
    glow = dim_color(color, 0.45)
    pygame.draw.line(surface, glow, start, end, width + 4)
    pygame.draw.line(surface, color, start, end, width)


# 24x24 Aztec Neon Flower Mask ("Xochipilli") logo sprite
AZTEC_MASK_MATRIX: list[str] = [
    "........GGGGGGGG........",
    "......GGCCCCCCCCGG......",
    "....GGCCMMMMMMMMCCGG....",
    "...GCMMMGGGGGGGGMMMCG...",
    "..GCMGLLGGGGGGGGLLGMCG..",
    "..GMGLCCKKKKKKKKCCLGMC..",
    ".GGMKCKKKKKKKKKKKKCKMGG.",
    ".GCKKGGGGGGGGGGGGGGKKCG.",
    ".GCKGCCCCGGGGGGCCCCGKCG.",
    "GGCKGCKWCKGGGGKCWCKGKCG.",
    "GCKKGCCCCKGGGGKCCCCGKKCG",
    "GCKKKKKKKKGGGGKKKKKKKKCG",
    "GCKKMMMMKKGGGGKKMMMMKKCG",
    "GGCKMMMMKKMGGMKKMMMMKCG.",
    ".GCKKKKKKMMGGMMKKKKKKCG.",
    ".GCKGGGGGGGGGGGGGGGGKCG.",
    "..GMKGCCCCWWWWCCCCGKMG..",
    "..GCMGCWWKKKKKKWWCGMCG..",
    "...GCMCKKKKKKKKKKCMCG...",
    "....GGCKKGGGGGGKKCGG....",
    ".....GGMMCCCCCCMMGG.....",
    ".......GGGGGGGGGG.......",
    "........GGMMMMGG........",
    "..........GGGG..........",
]

# 16x16 Memory Card Back (Aztec diamond motif)
MEMORY_CARD_BACK_MATRIX: list[str] = [
    "SSSSSSSSSSSSSSSS",
    "SBBBBBBBBBBBBBBS",
    "SBCCCCCCCCCCCCBS",
    "SBCBBBBBBBBBBCBS",
    "SBCBBBGGGGGBBCBS",
    "SBCBBGMMMMMGBCBS",
    "SBCBGMMWWWMGBCBS",
    "SBCBMWWCCCWMBCBS",
    "SBCBMWWCCCWMBCBS",
    "SBCBGMMWWWMGBCBS",
    "SBCBBGMMMMMGBCBS",
    "SBCBBBGGGGGBBCBS",
    "SBCBBBBBBBBBBCBS",
    "SBCCCCCCCCCCCCBS",
    "SBBBBBBBBBBBBBBS",
    "SSSSSSSSSSSSSSSS",
]

# 8 distinct 16x16 Arcade/Aztec icons for Memory
MEMORY_ICONS: dict[str, list[str]] = {
    "crown": [
        "................",
        "................",
        "..G....GG....G..",
        "..GG..GGGG..GG..",
        "..GMGGGGGGGGMG..",
        "..GGGGGGGGGGGG..",
        "..GGCGGGGCGGCG..",
        "..GGGGGGGGGGGG..",
        "..GGGGGGGGGGGG..",
        "..GCCCCCCCCCCG..",
        "..GGGGGGGGGGGG..",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
        "................",
    ],
    "dice": [
        "................",
        "..WWWWWWWWWWWW..",
        ".WKKKKKKKKKKKKW.",
        ".WKKWWKKKKWWKKW.",
        ".WKKWWKKKKWWKKW.",
        ".WKKKKKKKKKKKKW.",
        ".WKKKKKMMKKKKKW.",
        ".WKKKKKMMKKKKKW.",
        ".WKKKKKKKKKKKKW.",
        ".WKKWWKKKKWWKKW.",
        ".WKKWWKKKKWWKKW.",
        ".WKKKKKKKKKKKKW.",
        "..WWWWWWWWWWWW..",
        "................",
        "................",
        "................",
    ],
    "heart": [
        "................",
        "................",
        "...RRR....RRR...",
        "..RRRRR..RRRRR..",
        ".RRWWRRRRRRRRRR.",
        ".RRWRRRRRRRRRRR.",
        ".RRRRRRRRRRRRRR.",
        "..RRRRRRRRRRRR..",
        "...RRRRRRRRRR...",
        "....RRRRRRRR....",
        ".....RRRRRR.....",
        "......RRRR......",
        ".......RR.......",
        "................",
        "................",
        "................",
    ],
    "bolt": [
        "................",
        ".......GGGGG....",
        "......GGGGGG....",
        ".....GGGGG......",
        "....GGGGG.......",
        "...GGGGGGGGGG...",
        "..GGGGGGGGGGG...",
        ".......GGGGG....",
        "......GGGGG.....",
        ".....GGGG.......",
        "....GGGG........",
        "...GGG..........",
        "..GG............",
        "................",
        "................",
        "................",
    ],
    "sword": [
        "................",
        "............CC..",
        "...........CCC..",
        "..........CCCW..",
        ".........CCCW...",
        "........CCCW....",
        ".......CCCW.....",
        "..GG..CCCW......",
        "...GGCCCW.......",
        "....GGG.........",
        "...DGGGG........",
        "..DD..GG........",
        ".DD.............",
        "................",
        "................",
        "................",
    ],
    "shield": [
        "................",
        "..CCCCCCCCCCCC..",
        ".CCWWWWWWWWWWCC.",
        ".CCWIIIIIIIIWCC.",
        ".CCWIIGGGGIIWCC.",
        ".CCWIIGGGGIIWCC.",
        ".CCWIIGGGGIIWCC.",
        ".CCWIIIIIIIIWCC.",
        "..CCWIIIIIIWCC..",
        "..CCWIIIIIIWCC..",
        "...CCWIIIIWCC...",
        "....CCWIIWCC....",
        ".....CCWWCC.....",
        "......CCCC......",
        "................",
        "................",
    ],
    "gem": [
        "................",
        "................",
        "....MMMMMMMM....",
        "...MMWWMMMMMM...",
        "..MMWWMMMMMMMM..",
        ".MMMMMMMMMMMMMM.",
        ".MMPPPPPPPPPPMM.",
        "..MMPPPPPPPPMM..",
        "...MMPPPPPPMM...",
        "....MMPPPPMM....",
        ".....MMPPMM.....",
        "......MMMM......",
        ".......MM.......",
        "................",
        "................",
        "................",
    ],
    "star": [
        "................",
        ".......LL.......",
        "......LLLL......",
        "......LLLL......",
        ".LLLLLLLLLLLLLL.",
        "..LLLLWWWWLLLL..",
        "...LLLLLLLLLL...",
        "....LLLLLLLL....",
        "....LLL..LLL....",
        "...LLL....LLL...",
        "..LLL......LLL..",
        "..LL........LL..",
        "................",
        "................",
        "................",
        "................",
    ],
}


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: RGB
    size: int = 2


class ParticleSystem:
    """Lightweight pixel particle emitter for arcade juice."""

    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self._rng = random.Random()

    def clear(self) -> None:
        self.particles.clear()

    def emit_burst(
        self,
        x: float,
        y: float,
        colors: list[RGB] | None = None,
        count: int = 20,
        speed: float = 95.0,
        life: float = 0.55,
        size: int = 2,
    ) -> None:
        palette = colors or [COIN_GOLD, ELECTRIC_CYAN, ARCADE_MAGENTA]
        for _ in range(count):
            angle = self._rng.uniform(0.0, math.tau)
            mag = self._rng.uniform(speed * 0.35, speed)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(angle) * mag,
                    vy=math.sin(angle) * mag,
                    life=self._rng.uniform(life * 0.6, life),
                    max_life=life,
                    color=self._rng.choice(palette),
                    size=size,
                )
            )

    def emit_sparkle(self, x: float, y: float, color: RGB = COIN_GOLD) -> None:
        self.emit_burst(x, y, colors=[color], count=8, speed=45.0, life=0.35, size=2)

    def update(self, dt: float) -> None:
        alive: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life > 0:
                p.x += p.vx * dt
                p.y += p.vy * dt
                p.vy += 120.0 * dt
                alive.append(p)
        self.particles = alive

    def draw(self, surface: pygame.Surface) -> None:
        for p in self.particles:
            ratio = max(0.0, p.life / max(0.001, p.max_life))
            sz = max(1, int(p.size * ratio + 0.5))
            pygame.draw.rect(surface, p.color, (int(p.x), int(p.y), sz, sz))


class ScreenShake:
    """Subtle pixel screen-shake helper."""

    def __init__(self) -> None:
        self.timer = 0.0
        self.magnitude = 0
        self._rng = random.Random()

    def trigger(self, magnitude: int = 3, duration: float = 0.16) -> None:
        self.magnitude = max(self.magnitude, magnitude)
        self.timer = max(self.timer, duration)

    def update(self, dt: float) -> None:
        if self.timer > 0:
            self.timer = max(0.0, self.timer - dt)
            if self.timer == 0.0:
                self.magnitude = 0

    def get_offset(self) -> tuple[int, int]:
        if self.timer <= 0 or self.magnitude <= 0:
            return (0, 0)
        return (
            self._rng.randint(-self.magnitude, self.magnitude),
            self._rng.randint(-self.magnitude, self.magnitude),
        )
