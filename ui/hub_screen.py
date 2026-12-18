"""Main 4-Shelf Arcade Hub showcasing all 20 games (2 unlocked in Phase 1)."""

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
    INK_BLACK,
    LASER_GREEN,
    NEON_ORANGE,
    dim_color,
)
from core.pixel_art import AZTEC_MASK_MATRIX, compile_matrix, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton


class HubScreen(BaseScene):
    """Scrollable 4-shelf arcade cabinet gallery displaying all 20 tabletop games."""

    COLS = 4
    CARD_W = 144
    CARD_H = 80
    CARD_GAP_X = 10
    CARD_GAP_Y = 8
    MARGIN_X = 14
    VIEWPORT_TOP = 64
    VIEWPORT_BOTTOM = 318

    def __init__(self, app) -> None:
        super().__init__(app)
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H)
        self.mini_mask = compile_matrix(AZTEC_MASK_MATRIX, scale=1)
        self._icon_cache: dict[str, pygame.Surface] = {}

        self.shelf_filter: int | None = None  # None = all 4 shelves
        self.scroll_y = 0
        self.max_scroll = 0
        self.hovered_id: str | None = None
        self.selected_id: str | None = None
        self.toast_text = ""
        self.toast_timer = 0.0

        # Top-bar controls
        self.btn_hof = PixelButton((346, 5, 110, 20), "", self._open_hof, border=COIN_GOLD, hover_border=ELECTRIC_CYAN, text_color=COIN_GOLD, font_size="xs")
        self.btn_crt = PixelButton((462, 5, 56, 20), "", app.toggle_crt, font_size="xs")
        self.btn_sfx = PixelButton((522, 5, 56, 20), "", app.toggle_mute, font_size="xs")
        self.btn_lang = PixelButton((582, 5, 48, 20), "", app.toggle_lang, hover_border=COIN_GOLD, font_size="xs")

        # Shelf filter tabs
        self.filter_btns: list[tuple[int | None, PixelButton]] = [
            (None, PixelButton((10, 34, 98, 22), "", lambda: self._set_filter(None), font_size="xs")),
            (1, PixelButton((114, 34, 122, 22), "", lambda: self._set_filter(1), font_size="xs")),
            (2, PixelButton((242, 34, 122, 22), "", lambda: self._set_filter(2), font_size="xs")),
            (3, PixelButton((370, 34, 122, 22), "", lambda: self._set_filter(3), font_size="xs")),
            (4, PixelButton((498, 34, 132, 22), "", lambda: self._set_filter(4), font_size="xs")),
        ]

        self._card_rects: list[tuple[GameMeta, pygame.Rect]] = []
        self._rebuild_layout()

    def _open_hof(self) -> None:
        from ui.highscore_screen import HallOfFameScreen

        self.app.change_scene(HallOfFameScreen(self.app))

    def _set_filter(self, shelf: int | None) -> None:
        self.shelf_filter = shelf
        self.scroll_y = 0
        self._rebuild_layout()
        if self._card_rects:
            self.selected_id = self._card_rects[0][0].id

    def _get_icon(self, meta: GameMeta) -> pygame.Surface:
        if meta.id not in self._icon_cache:
            self._icon_cache[meta.id] = compile_matrix(meta.icon_matrix, scale=2)
        return self._icon_cache[meta.id]

    def _rebuild_layout(self) -> None:
        self._card_rects.clear()
        shelves = [1, 2, 3, 4] if self.shelf_filter is None else [self.shelf_filter]
        y = 4
        for shelf in shelves:
            games = self.app.registry.get_by_shelf(shelf)
            if not games:
                continue
            y += 22  # shelf header height
            for idx, meta in enumerate(games):
                col = idx % self.COLS
                row = idx // self.COLS
                cx = self.MARGIN_X + col * (self.CARD_W + self.CARD_GAP_X)
                cy = y + row * (self.CARD_H + self.CARD_GAP_Y)
                self._card_rects.append((meta, pygame.Rect(cx, cy, self.CARD_W, self.CARD_H)))
            rows = (len(games) + self.COLS - 1) // self.COLS
            y += rows * (self.CARD_H + self.CARD_GAP_Y) + 8

        view_h = self.VIEWPORT_BOTTOM - self.VIEWPORT_TOP
        self.max_scroll = max(0, y - view_h)
        self.scroll_y = max(0, min(self.max_scroll, self.scroll_y))

    def _open_cabinet(self, meta: GameMeta) -> None:
        self.selected_id = meta.id
        if not meta.implemented:
            self.app.audio.play("error")
            self.toast_text = self.app.i18n.t("hub.coming_soon_toast")
            self.toast_timer = 2.0
            return
        from ui.lobby_screen import LobbyScreen

        self.app.audio.play("click")
        self.app.change_scene(LobbyScreen(self.app, meta))

    def _move_cursor(self, delta: int) -> None:
        if not self._card_rects:
            return
        ids = [m.id for m, _ in self._card_rects]
        cur_id = self.selected_id or self.hovered_id
        idx = ids.index(cur_id) if cur_id in ids else 0
        nxt = max(0, min(len(ids) - 1, idx + delta))
        self.selected_id = ids[nxt]
        self.hovered_id = self.selected_id
        rect = self._card_rects[nxt][1]
        view_h = self.VIEWPORT_BOTTOM - self.VIEWPORT_TOP
        if rect.top < self.scroll_y:
            self.scroll_y = max(0, rect.top - 22)
        elif rect.bottom > self.scroll_y + view_h:
            self.scroll_y = min(self.max_scroll, rect.bottom - view_h + 8)
        self.app.audio.play("move")

    def handle_event(self, event: pygame.event.Event) -> None:
        for btn in (self.btn_hof, self.btn_crt, self.btn_sfx, self.btn_lang):
            if btn.handle_event(event, audio=self.app.audio):
                return
        for _, btn in self.filter_btns:
            if btn.handle_event(event, audio=self.app.audio):
                return

        if event.type == pygame.MOUSEWHEEL:
            self.scroll_y = max(0, min(self.max_scroll, self.scroll_y - event.y * 28))
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RIGHT:
                self._move_cursor(1)
            elif event.key == pygame.K_LEFT:
                self._move_cursor(-1)
            elif event.key == pygame.K_DOWN:
                self._move_cursor(self.COLS)
            elif event.key == pygame.K_UP:
                self._move_cursor(-self.COLS)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                cid = self.selected_id or self.hovered_id or (self._card_rects[0][0].id if self._card_rects else None)
                if cid:
                    meta = self.app.registry.get(cid)
                    if meta is not None:
                        self._open_cabinet(meta)
            elif event.key == pygame.K_h:
                self._open_hof()
            elif event.key in (pygame.K_0, pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                shelf_map = {pygame.K_0: None, pygame.K_1: 1, pygame.K_2: 2, pygame.K_3: 3, pygame.K_4: 4}
                self._set_filter(shelf_map[event.key])
                self.app.audio.play("click")
            elif event.key == pygame.K_ESCAPE:
                from ui.title_screen import TitleScreen

                self.app.change_scene(TitleScreen(self.app))
            return

        if event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            self.hovered_id = None
            if self.VIEWPORT_TOP <= my <= self.VIEWPORT_BOTTOM:
                content_y = my - self.VIEWPORT_TOP + self.scroll_y
                for meta, rect in self._card_rects:
                    if rect.collidepoint((mx, content_y)):
                        self.hovered_id = meta.id
                        break

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mx, my = event.pos
            if self.VIEWPORT_TOP <= my <= self.VIEWPORT_BOTTOM:
                content_y = my - self.VIEWPORT_TOP + self.scroll_y
                for meta, rect in self._card_rects:
                    if rect.collidepoint((mx, content_y)):
                        self._open_cabinet(meta)
                        return

    def update(self, dt: float) -> None:
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
            if self.toast_timer == 0.0:
                self.toast_text = ""

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.bg_surf, (0, 0))
        t = self.app.i18n.t

        # Header bar
        pygame.draw.rect(surface, DEEP_CABINET, (0, 0, VIRTUAL_W, 30))
        pygame.draw.line(surface, CRT_SLATE, (0, 29), (VIRTUAL_W, 29))
        surface.blit(self.mini_mask, (8, 3))
        self.app.fonts.draw_text(
            surface,
            t("hub.header_title"),
            (38, 15),
            size="md",
            color=COIN_GOLD,
            bold=True,
            align="midleft",
        )
        done = self.app.registry.implemented_count()
        total = len(self.app.registry.all_games())
        self.app.fonts.draw_text(
            surface,
            t("hub.unlocked", done=done, total=total),
            (256, 15),
            size="xs",
            color=LASER_GREEN,
            bold=True,
            align="midleft",
        )

        self.btn_hof.draw(surface, self.app.fonts, label_override=t("hub.hall_of_fame"))
        self.btn_crt.active = self.app.crt_enabled
        self.btn_crt.draw(surface, self.app.fonts, label_override=t("hud.crt_on") if self.app.crt_enabled else t("hud.crt_off"))
        self.btn_sfx.active = not self.app.audio.muted
        self.btn_sfx.draw(surface, self.app.fonts, label_override=t("hud.sfx_off") if self.app.audio.muted else t("hud.sfx_on"))
        self.btn_lang.draw(surface, self.app.fonts, label_override=t("hud.lang"))

        # Filter tabs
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

        # Scrollable 4-shelf rack clipped to viewport
        clip_rect = pygame.Rect(0, self.VIEWPORT_TOP, VIRTUAL_W, self.VIEWPORT_BOTTOM - self.VIEWPORT_TOP)
        prev_clip = surface.get_clip()
        surface.set_clip(clip_rect)

        shelves = [1, 2, 3, 4] if self.shelf_filter is None else [self.shelf_filter]
        y_cursor = 4
        for shelf in shelves:
            games = self.app.registry.get_by_shelf(shelf)
            if not games:
                continue
            header_y = self.VIEWPORT_TOP + y_cursor - self.scroll_y
            pygame.draw.rect(surface, DEEP_CABINET, (14, header_y, VIRTUAL_W - 36, 18))
            pygame.draw.line(surface, ELECTRIC_CYAN, (14, header_y + 17), (VIRTUAL_W - 22, header_y + 17))
            self.app.fonts.draw_text(
                surface,
                t(f"hub.shelf_{shelf}"),
                (20, header_y + 9),
                size="xs",
                color=ELECTRIC_CYAN,
                bold=True,
                align="midleft",
            )
            y_cursor += 22
            rows = (len(games) + self.COLS - 1) // self.COLS
            y_cursor += rows * (self.CARD_H + self.CARD_GAP_Y) + 8

        for meta, rect in self._card_rects:
            draw_rect = rect.move(0, self.VIEWPORT_TOP - self.scroll_y)
            if draw_rect.bottom < self.VIEWPORT_TOP or draw_rect.top > self.VIEWPORT_BOTTOM:
                continue
            is_hover = self.hovered_id == meta.id
            if meta.implemented:
                border = COIN_GOLD if is_hover else LASER_GREEN
                fill = CRT_SLATE if is_hover else DEEP_CABINET
                accent = meta.accent_color
            else:
                border = ELECTRIC_CYAN if is_hover else CRT_SLATE
                fill = dim_color(DEEP_CABINET, 0.8)
                accent = None

            draw_panel(surface, draw_rect, fill=fill, border=border, accent=accent, shadow=True)
            icon_surf = self._get_icon(meta)
            icon_x = draw_rect.left + 8
            icon_y = draw_rect.top + 10
            pygame.draw.rect(surface, ARCADE_VOID, (icon_x - 2, icon_y - 2, 36, 36))
            pygame.draw.rect(surface, CRT_SLATE, (icon_x - 2, icon_y - 2, 36, 36), 1)
            surface.blit(icon_surf, (icon_x, icon_y))

            # Game name wrapped to right of icon
            name_lines = self.app.fonts.wrap_text(t(meta.name_key), draw_rect.w - 52, size="xs", bold=True)
            ny = draw_rect.top + 10
            for line in name_lines[:2]:
                self.app.fonts.draw_text(
                    surface,
                    line,
                    (draw_rect.left + 48, ny),
                    size="xs",
                    color=CRISP_WHITE if meta.implemented else dim_color(CRISP_WHITE, 0.72),
                    bold=meta.implemented,
                )
                ny += 12

            # Status badge at bottom of cabinet card
            badge_rect = pygame.Rect(draw_rect.left + 8, draw_rect.bottom - 22, draw_rect.w - 16, 15)
            if meta.implemented:
                pygame.draw.rect(surface, LASER_GREEN, badge_rect)
                self.app.fonts.draw_text(
                    surface,
                    t("hub.play"),
                    badge_rect.center,
                    size="xs",
                    color=INK_BLACK,
                    bold=True,
                    align="center",
                    shadow_color=None,
                )
            else:
                pygame.draw.rect(surface, ARCADE_VOID, badge_rect)
                pygame.draw.rect(surface, CRT_SLATE, badge_rect, 1)
                self.app.fonts.draw_text(
                    surface,
                    t("hub.coming_soon"),
                    badge_rect.center,
                    size="xs",
                    color=NEON_ORANGE,
                    align="center",
                    shadow_color=None,
                )

        surface.set_clip(prev_clip)

        # Scrollbar indicator
        if self.max_scroll > 0:
            track = pygame.Rect(VIRTUAL_W - 10, self.VIEWPORT_TOP + 2, 5, self.VIEWPORT_BOTTOM - self.VIEWPORT_TOP - 4)
            pygame.draw.rect(surface, ARCADE_VOID, track)
            pygame.draw.rect(surface, CRT_SLATE, track, 1)
            thumb_h = max(24, int(track.h * (track.h / (track.h + self.max_scroll))))
            thumb_y = track.top + int((track.h - thumb_h) * (self.scroll_y / self.max_scroll))
            pygame.draw.rect(surface, ELECTRIC_CYAN, (track.left, thumb_y, track.w, thumb_h))

        # Bottom info bar
        info_rect = pygame.Rect(0, self.VIEWPORT_BOTTOM, VIRTUAL_W, VIRTUAL_H - self.VIEWPORT_BOTTOM)
        pygame.draw.rect(surface, DEEP_CABINET, info_rect)
        pygame.draw.line(surface, CRT_SLATE, (0, self.VIEWPORT_BOTTOM), (VIRTUAL_W, self.VIEWPORT_BOTTOM))

        active_id = self.hovered_id or self.selected_id
        active_meta = self.app.registry.get(active_id) if active_id else None
        if self.toast_text:
            self.app.fonts.draw_text(
                surface,
                self.toast_text,
                (VIRTUAL_W // 2, self.VIEWPORT_BOTTOM + 21),
                size="sm",
                color=NEON_ORANGE,
                bold=True,
                align="center",
            )
        elif active_meta is not None:
            self.app.fonts.draw_text(
                surface,
                f"{t(active_meta.name_key)} — {t(active_meta.desc_key)}",
                (14, self.VIEWPORT_BOTTOM + 12),
                size="xs",
                color=CRISP_WHITE,
                bold=True,
            )
            p_txt = (
                t("hub.players_fixed", min=active_meta.min_players)
                if active_meta.min_players == active_meta.max_players
                else t("hub.players", min=active_meta.min_players, max=active_meta.max_players)
            )
            scores = self.app.storage.get_high_scores(active_meta.id, limit=1)
            if scores:
                hs_txt = t("hub.best_score", val=f"{scores[0]['initials']} {scores[0]['score']}")
            else:
                hs_txt = t("hub.no_score")
            self.app.fonts.draw_text(
                surface,
                f"{p_txt}   •   {hs_txt}",
                (14, self.VIEWPORT_BOTTOM + 26),
                size="xs",
                color=COIN_GOLD if scores else ELECTRIC_CYAN,
            )
        else:
            self.app.fonts.draw_text(
                surface,
                t("hub.select_hint"),
                (VIRTUAL_W // 2, self.VIEWPORT_BOTTOM + 21),
                size="xs",
                color=ELECTRIC_CYAN,
                align="center",
            )
