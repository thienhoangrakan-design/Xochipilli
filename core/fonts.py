"""Font management ensuring crisp Vietnamese and English rendering at 640x360."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pygame

from core.palette import CRISP_WHITE, INK_BLACK, RGB


class FontManager:
    """Loads system fonts with full Vietnamese diacritics and caches crisp renders."""

    FONT_PRIORITY: tuple[str, ...] = (
        "consolas",
        "dejavusansmono",
        "segoeui",
        "arial",
    )

    SIZE_MAP: dict[str, int] = {
        "xs": 10,
        "sm": 11,
        "md": 13,
        "lg": 16,
        "xl": 22,
        "xxl": 28,
    }

    MAX_CACHE_ENTRIES = 1024

    def __init__(self) -> None:
        if not pygame.font.get_init():
            pygame.font.init()
        self.font_path: str | None = self._resolve_font_path()
        self._fonts: dict[tuple[int, bool], pygame.font.Font] = {}
        self._text_cache: dict[tuple[str, int, RGB, bool, RGB | None, tuple[int, int], bool], pygame.Surface] = {}

    def _resolve_font_path(self) -> str | None:
        for name in self.FONT_PRIORITY:
            matched = pygame.font.match_font(name)
            if matched and os.path.isfile(matched):
                return matched
        if sys.platform == "win32":
            win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
            for filename in ("consola.ttf", "segoeui.ttf", "arial.ttf", "tahoma.ttf"):
                candidate = win_fonts / filename
                if candidate.is_file():
                    return str(candidate)
        return pygame.font.get_default_font()

    def _resolve_size(self, size: str | int) -> int:
        if isinstance(size, int):
            return max(8, size)
        return self.SIZE_MAP.get(size, 13)

    def get_font(self, size: str | int = "md", bold: bool = False) -> pygame.font.Font:
        """Return a cached pygame Font for the requested size and weight."""
        px = self._resolve_size(size)
        key = (px, bold)
        if key not in self._fonts:
            try:
                font = pygame.font.Font(self.font_path, px)
            except Exception:
                font = pygame.font.SysFont(",".join(self.FONT_PRIORITY), px)
            font.set_bold(bold)
            self._fonts[key] = font
        return self._fonts[key]

    def render(
        self,
        text: str,
        size: str | int = "md",
        color: RGB = CRISP_WHITE,
        bold: bool = False,
        shadow_color: RGB | None = None,
        shadow_offset: tuple[int, int] = (1, 1),
        antialias: bool = False,
    ) -> pygame.Surface:
        """Render text cleanly with optional pixel drop shadow and bounded cache."""
        px = self._resolve_size(size)
        key = (text, px, color, bold, shadow_color, shadow_offset, antialias)
        cached = self._text_cache.get(key)
        if cached is not None:
            return cached

        if len(self._text_cache) >= self.MAX_CACHE_ENTRIES:
            self._text_cache.clear()

        font = self.get_font(px, bold=bold)
        fg_surf = font.render(text, antialias, color)
        if shadow_color is None:
            self._text_cache[key] = fg_surf
            return fg_surf

        ox, oy = shadow_offset
        w = fg_surf.get_width() + abs(ox)
        h = fg_surf.get_height() + abs(oy)
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        sh_surf = font.render(text, antialias, shadow_color)
        out.blit(sh_surf, (max(0, ox), max(0, oy)))
        out.blit(fg_surf, (max(0, -ox), max(0, -oy)))
        self._text_cache[key] = out
        return out

    def draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        pos: tuple[int, int],
        size: str | int = "md",
        color: RGB = CRISP_WHITE,
        bold: bool = False,
        align: str = "topleft",
        shadow_color: RGB | None = INK_BLACK,
        shadow_offset: tuple[int, int] = (1, 1),
    ) -> pygame.Rect:
        """Draw aligned text onto target surface and return its bounding rect."""
        surf = self.render(
            text,
            size=size,
            color=color,
            bold=bold,
            shadow_color=shadow_color,
            shadow_offset=shadow_offset,
            antialias=False,
        )
        rect = surf.get_rect()
        setattr(rect, align, pos)
        surface.blit(surf, rect)
        return rect

    def wrap_text(
        self,
        text: str,
        max_width: int,
        size: str | int = "sm",
        bold: bool = False,
    ) -> list[str]:
        """Wrap multi-line text to fit inside max_width pixels."""
        font = self.get_font(size, bold=bold)
        lines: list[str] = []
        for paragraph in text.split("\n"):
            if not paragraph.strip():
                lines.append("")
                continue
            words = paragraph.split(" ")
            current = ""
            for word in words:
                candidate = word if not current else f"{current} {word}"
                if font.size(candidate)[0] <= max_width:
                    current = candidate
                else:
                    if current:
                        lines.append(current)
                    current = word
            if current:
                lines.append(current)
        return lines
