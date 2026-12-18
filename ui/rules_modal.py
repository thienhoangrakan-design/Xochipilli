"""Bilingual quick-rules modal popup."""

from __future__ import annotations

from typing import Callable

import pygame

from core.base_game import GameMeta
from core.palette import (
    ARCADE_VOID,
    COIN_GOLD,
    CRISP_WHITE,
    CRT_SLATE,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    INK_BLACK,
)
from core.pixel_art import draw_panel


class RulesModal:
    """Centered modal overlay showing bilingual quick rules for a game."""

    def __init__(self, app, meta: GameMeta, on_close: Callable[[], None]) -> None:
        self.app = app
        self.meta = meta
        self.on_close = on_close
        self.box = pygame.Rect(88, 48, 464, 264)
        self.close_btn_rect = pygame.Rect(self.box.centerx - 58, self.box.bottom - 34, 116, 22)
        self._hovered = False

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.app.audio.play("click")
            self.on_close()
            return True
        if event.type == pygame.MOUSEMOTION:
            self._hovered = self.close_btn_rect.collidepoint(event.pos)
            return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.close_btn_rect.collidepoint(event.pos) or not self.box.collidepoint(event.pos):
                self.app.audio.play("click")
                self.on_close()
            return True
        return True

    def draw(self, surface: pygame.Surface) -> None:
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((6, 5, 16, 205))
        surface.blit(dim, (0, 0))

        draw_panel(surface, self.box, fill=DEEP_CABINET, border=ELECTRIC_CYAN, accent=COIN_GOLD)

        title = f"{self.app.i18n.t('rules.title')} — {self.app.i18n.t(self.meta.name_key)}"
        self.app.fonts.draw_text(
            surface,
            title,
            (self.box.centerx, self.box.top + 16),
            size="md",
            color=COIN_GOLD,
            bold=True,
            align="center",
        )
        pygame.draw.line(
            surface,
            CRT_SLATE,
            (self.box.left + 16, self.box.top + 32),
            (self.box.right - 16, self.box.top + 32),
        )

        body = self.app.i18n.t(self.meta.rules_key)
        lines = self.app.fonts.wrap_text(body, self.box.w - 40, size="sm")
        y = self.box.top + 42
        for line in lines[:12]:
            color = ELECTRIC_CYAN if line.endswith(":") else CRISP_WHITE
            self.app.fonts.draw_text(
                surface,
                line,
                (self.box.left + 20, y),
                size="sm",
                color=color,
                bold=line.endswith(":"),
                shadow_color=INK_BLACK,
            )
            y += 15

        border = ELECTRIC_CYAN if self._hovered else CRT_SLATE
        fill = CRT_SLATE if self._hovered else ARCADE_VOID
        draw_panel(surface, self.close_btn_rect, fill=fill, border=border, shadow=True)
        self.app.fonts.draw_text(
            surface,
            self.app.i18n.t("rules.close"),
            self.close_btn_rect.center,
            size="sm",
            color=CRISP_WHITE,
            bold=True,
            align="center",
        )
