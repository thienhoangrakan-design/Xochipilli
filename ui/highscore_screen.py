"""Hall of Fame screen showcasing top arcade records across all 20 Xochipilli games."""

from __future__ import annotations

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W, BaseScene
from core.base_game import GameMeta
from core.palette import (
    ARCADE_MAGENTA,
    ARCADE_VOID,
    COIN_GOLD,
    CRISP_WHITE,
    CRT_SLATE,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    LASER_GREEN,
    dim_color,
)
from core.pixel_art import compile_matrix, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton


class HallOfFameScreen(BaseScene):
    """Unified 20-game Hall of Fame leaderboard accessible from the Arcade Hub."""

    ROW_H = 38
    ROW_GAP = 6
    VIEW_TOP = 66
    VIEW_BOTTOM = 332

    def __init__(self, app) -> None:
        super().__init__(app)
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H)
        self._icon_cache: dict[str, pygame.Surface] = {}
        self.shelf_filter: int | None = None
        self.scroll_y = 0
        self.max_scroll = 0
        self.cursor_idx = 0

        self.btn_back = PixelButton((8, 5, 64, 22), "", self._back_to_hub, hover_border=ARCADE_MAGENTA, font_size="xs")
        self.btn_crt = PixelButton((462, 5, 56, 22), "", app.toggle_crt, font_size="xs")
        self.btn_sfx = PixelButton((522, 5, 56, 22), "", app.toggle_mute, font_size="xs")
        self.btn_lang = PixelButton((582, 5, 48, 22), "", app.toggle_lang, hover_border=COIN_GOLD, font_size="xs")

        self.filter_btns: list[tuple[int | None, PixelButton]] = [
            (None, PixelButton((10, 34, 98, 22), "", lambda: self._set_filter(None), font_size="xs")),
            (1, PixelButton((114, 34, 122, 22), "", lambda: self._set_filter(1), font_size="xs")),
            (2, PixelButton((242, 34, 122, 22), "", lambda: self._set_filter(2), font_size="xs")),
            (3, PixelButton((370, 34, 122, 22), "", lambda: self._set_filter(3), font_size="xs")),
            (4, PixelButton((498, 34, 132, 22), "", lambda: self._set_filter(4), font_size="xs")),
        ]

        self._rows: list[tuple[GameMeta, pygame.Rect]] = []
        self._rebuild_rows()

    def _get_icon(self, meta: GameMeta) -> pygame.Surface:
        if meta.id not in self._icon_cache:
            self._icon_cache[meta.id] = compile_matrix(meta.icon_matrix, scale=2)
        return self._icon_cache[meta.id]

    def _set_filter(self, shelf: int | None) -> None:
        self.shelf_filter = shelf
        self.scroll_y = 0
        self.cursor_idx = 0
        self._rebuild_rows()

    def _rebuild_rows(self) -> None:
        games = self.app.registry.get_by_shelf(self.shelf_filter)
        self._rows = []
        y = 4
        for meta in games:
            self._rows.append((meta, pygame.Rect(14, y, VIRTUAL_W - 34, self.ROW_H)))
            y += self.ROW_H + self.ROW_GAP
        view_h = self.VIEW_BOTTOM - self.VIEW_TOP
        self.max_scroll = max(0, y - view_h)
        self.scroll_y = max(0, min(self.max_scroll, self.scroll_y))

    def _back_to_hub(self) -> None:
        from ui.hub_screen import HubScreen

        self.app.change_scene(HubScreen(self.app))

    def _open_lobby(self, meta: GameMeta) -> None:
        from ui.lobby_screen import LobbyScreen

        self.app.audio.play("click")
        self.app.change_scene(LobbyScreen(self.app, meta))

    def _ensure_visible(self) -> None:
        if not self._rows:
            return
        _, rect = self._rows[self.cursor_idx]
        view_h = self.VIEW_BOTTOM - self.VIEW_TOP
        if rect.top < self.scroll_y:
            self.scroll_y = rect.top
        elif rect.bottom > self.scroll_y + view_h:
            self.scroll_y = min(self.max_scroll, rect.bottom - view_h)

    def handle_event(self, event: pygame.event.Event) -> None:
        for btn in (self.btn_back, self.btn_crt, self.btn_sfx, self.btn_lang):
            if btn.handle_event(event, audio=self.app.audio):
                return
        for _, btn in self.filter_btns:
            if btn.handle_event(event, audio=self.app.audio):
                return

        if event.type == pygame.MOUSEWHEEL:
            self.scroll_y = max(0, min(self.max_scroll, self.scroll_y - event.y * 32))
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._back_to_hub()
                return
            if event.key == pygame.K_DOWN and self._rows:
                self.cursor_idx = min(len(self._rows) - 1, self.cursor_idx + 1)
                self._ensure_visible()
                self.app.audio.play("move")
                return
            if event.key == pygame.K_UP and self._rows:
                self.cursor_idx = max(0, self.cursor_idx - 1)
                self._ensure_visible()
                self.app.audio.play("move")
                return
            if event.key in (pygame.K_RETURN, pygame.K_SPACE) and self._rows:
                self._open_lobby(self._rows[self.cursor_idx][0])
                return

        if event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            if self.VIEW_TOP <= my <= self.VIEW_BOTTOM:
                cy = my - self.VIEW_TOP + self.scroll_y
                for idx, (_, r) in enumerate(self._rows):
                    if r.collidepoint((mx, cy)):
                        self.cursor_idx = idx
                        break

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.VIEW_TOP <= my <= self.VIEW_BOTTOM:
                cy = my - self.VIEW_TOP + self.scroll_y
                for idx, (meta, r) in enumerate(self._rows):
                    if r.collidepoint((mx, cy)):
                        self.cursor_idx = idx
                        self._open_lobby(meta)
                        return

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.bg_surf, (0, 0))
        t = self.app.i18n.t

        # Header
        pygame.draw.rect(surface, DEEP_CABINET, (0, 0, VIRTUAL_W, 30))
        pygame.draw.line(surface, CRT_SLATE, (0, 29), (VIRTUAL_W, 29))
        self.btn_back.draw(surface, self.app.fonts, label_override=t("lobby.back"))

        self.app.fonts.draw_text(surface, t("hof.title"), (84, 15), size="md", color=COIN_GOLD, bold=True, align="midleft")
        games_rec = self.app.storage.get_games_with_records_count()
        total_rec = self.app.storage.get_total_records_count()
        self.app.fonts.draw_text(
            surface,
            t("hof.summary", games=games_rec, total=total_rec),
            (270, 15),
            size="xs",
            color=ELECTRIC_CYAN,
            align="midleft",
        )

        self.btn_crt.active = self.app.crt_enabled
        self.btn_crt.draw(surface, self.app.fonts, label_override=t("hud.crt_on") if self.app.crt_enabled else t("hud.crt_off"))
        self.btn_sfx.active = not self.app.audio.muted
        self.btn_sfx.draw(surface, self.app.fonts, label_override=t("hud.sfx_off") if self.app.audio.muted else t("hud.sfx_on"))
        self.btn_lang.draw(surface, self.app.fonts, label_override=t("hud.lang"))

        tab_labels = {
            None: t("hub.filter_all"),
            1: t("hub.shelf_short_1"),
            2: t("hub.shelf_short_2"),
            3: t("hub.shelf_short_3"),
            4: t("hub.shelf_short_4"),
        }
        for shelf_val, btn in self.filter_btns:
            btn.active = self.shelf_filter == shelf_val
            btn.draw(surface, self.app.fonts, label_override=tab_labels[shelf_val])

        clip_rect = pygame.Rect(0, self.VIEW_TOP, VIRTUAL_W, self.VIEW_BOTTOM - self.VIEW_TOP)
        prev_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        for idx, (meta, rect) in enumerate(self._rows):
            dr = rect.move(0, self.VIEW_TOP - self.scroll_y)
            if dr.bottom < self.VIEW_TOP or dr.top > self.VIEW_BOTTOM:
                continue
            is_sel = idx == self.cursor_idx
            draw_panel(
                surface,
                dr,
                fill=CRT_SLATE if is_sel else DEEP_CABINET,
                border=COIN_GOLD if is_sel else CRT_SLATE,
                accent=meta.accent_color,
                shadow=False,
            )
            surface.blit(self._get_icon(meta), (dr.left + 8, dr.top + 3))
            self.app.fonts.draw_text(
                surface,
                t(meta.name_key),
                (dr.left + 48, dr.top + 10),
                size="sm",
                color=CRISP_WHITE,
                bold=True,
                align="midleft",
            )
            self.app.fonts.draw_text(
                surface,
                t(f"hub.shelf_short_{meta.shelf}"),
                (dr.left + 48, dr.top + 26),
                size="xs",
                color=dim_color(ELECTRIC_CYAN, 0.85),
                align="midleft",
            )

            scores = self.app.storage.get_high_scores(meta.id, limit=3)
            if not scores:
                self.app.fonts.draw_text(
                    surface,
                    t("hof.no_entry"),
                    (dr.right - 12, dr.centery),
                    size="xs",
                    color=dim_color(CRISP_WHITE, 0.5),
                    align="midright",
                )
            else:
                top = scores[0]
                champ_txt = f"#1 {top.get('initials', 'AAA')}  {top.get('score', 0)} {top.get('meta', '')}".strip()
                self.app.fonts.draw_text(
                    surface,
                    champ_txt,
                    (dr.right - 12, dr.top + 11),
                    size="sm",
                    color=COIN_GOLD,
                    bold=True,
                    align="midright",
                )
                runners = "  |  ".join(
                    f"#{i + 2} {e.get('initials', 'AAA')} {e.get('score', 0)}"
                    for i, e in enumerate(scores[1:])
                )
                if runners:
                    self.app.fonts.draw_text(
                        surface,
                        runners,
                        (dr.right - 12, dr.top + 26),
                        size="xs",
                        color=LASER_GREEN,
                        align="midright",
                    )

        surface.set_clip(prev_clip)

        if self.max_scroll > 0:
            track = pygame.Rect(VIRTUAL_W - 10, self.VIEW_TOP + 2, 5, self.VIEW_BOTTOM - self.VIEW_TOP - 4)
            pygame.draw.rect(surface, ARCADE_VOID, track)
            thumb_h = max(24, int(track.h * (track.h / (track.h + self.max_scroll))))
            thumb_y = track.top + int((track.h - thumb_h) * (self.scroll_y / self.max_scroll))
            pygame.draw.rect(surface, COIN_GOLD, (track.left, thumb_y, track.w, thumb_h))

        # Footer hint
        pygame.draw.rect(surface, DEEP_CABINET, (0, self.VIEW_BOTTOM, VIRTUAL_W, VIRTUAL_H - self.VIEW_BOTTOM))
        pygame.draw.line(surface, CRT_SLATE, (0, self.VIEW_BOTTOM), (VIRTUAL_W, self.VIEW_BOTTOM))
        self.app.fonts.draw_text(
            surface,
            t("hof.footer_hint"),
            (VIRTUAL_W // 2, self.VIEW_BOTTOM + 14),
            size="xs",
            color=ELECTRIC_CYAN,
            align="center",
        )
