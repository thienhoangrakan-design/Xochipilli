"""Reusable retro pixel widgets, HUD bar, High Score modal, and GameScreen wrapper."""

from __future__ import annotations

from typing import Callable

import pygame

from core.app import VIRTUAL_W, BaseScene
from core.base_game import BaseGame, GameMeta
from core.palette import (
    ARCADE_MAGENTA,
    ARCADE_VOID,
    COIN_GOLD,
    CRISP_WHITE,
    CRT_SLATE,
    DANGER_RED,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    INK_BLACK,
    LASER_GREEN,
    RGB,
    dim_color,
)
from core.pixel_art import ParticleSystem, draw_panel
from net.session import GameSession
from ui.rules_modal import RulesModal


class PixelButton:
    """Crisp pixel-art button with hover/active highlight and dynamic label support."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        label: str,
        on_click: Callable[[], None] | None = None,
        bg: RGB = DEEP_CABINET,
        border: RGB = CRT_SLATE,
        text_color: RGB = CRISP_WHITE,
        hover_border: RGB = ELECTRIC_CYAN,
        active: bool = False,
        enabled: bool = True,
        font_size: str = "sm",
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.bg = bg
        self.border = border
        self.text_color = text_color
        self.hover_border = hover_border
        self.active = active
        self.enabled = enabled
        self.font_size = font_size
        self.hovered = False

    def handle_event(self, event: pygame.event.Event, audio=None) -> bool:
        if not self.enabled:
            self.hovered = False
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                if audio is not None:
                    audio.play("click")
                if self.on_click is not None:
                    self.on_click()
                return True
        return False

    def draw(self, surface: pygame.Surface, fonts, label_override: str | None = None) -> None:
        text = label_override if label_override is not None else self.label
        if not self.enabled:
            bg = dim_color(self.bg, 0.7)
            border = dim_color(self.border, 0.6)
            fg = dim_color(CRISP_WHITE, 0.45)
        elif self.active:
            bg = CRT_SLATE
            border = self.hover_border
            fg = COIN_GOLD
        elif self.hovered:
            bg = CRT_SLATE
            border = self.hover_border
            fg = self.text_color
        else:
            bg = self.bg
            border = self.border
            fg = self.text_color

        draw_panel(surface, self.rect, fill=bg, border=border, shadow=True)
        fonts.draw_text(
            surface,
            text,
            self.rect.center,
            size=self.font_size,
            color=fg,
            bold=True,
            align="center",
        )


class TextInput:
    """Single-line retro text input box for IP, Port, Room Name, and Player Name."""

    def __init__(
        self,
        rect: pygame.Rect | tuple[int, int, int, int],
        text: str = "",
        placeholder: str = "",
        max_len: int = 24,
        allowed_chars: str | None = None,
        font_size: str = "sm",
    ) -> None:
        self.rect = pygame.Rect(rect)
        self.text = text
        self.placeholder = placeholder
        self.max_len = max_len
        self.allowed_chars = allowed_chars
        self.font_size = font_size
        self.focused = False
        self._cursor_timer = 0.0

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.focused = self.rect.collidepoint(event.pos)
            return self.focused
        if event.type == pygame.KEYDOWN and self.focused:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
                return True
            if event.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_TAB):
                self.focused = False
                return True
            ch = event.unicode
            if ch and ch.isprintable() and len(self.text) < self.max_len:
                if self.allowed_chars is None or ch in self.allowed_chars:
                    self.text += ch
                return True
        return False

    def update(self, dt: float) -> None:
        self._cursor_timer = (self._cursor_timer + dt) % 1.0

    def draw(self, surface: pygame.Surface, fonts) -> None:
        border = ELECTRIC_CYAN if self.focused else CRT_SLATE
        draw_panel(surface, self.rect, fill=ARCADE_VOID, border=border, shadow=False)
        shown = self.text if self.text else self.placeholder
        color = CRISP_WHITE if self.text else dim_color(CRISP_WHITE, 0.45)
        if self.focused and self._cursor_timer < 0.55:
            shown = f"{self.text}_"
            color = CRISP_WHITE
        fonts.draw_text(
            surface,
            shown,
            (self.rect.left + 6, self.rect.centery),
            size=self.font_size,
            color=color,
            align="midleft",
            shadow_color=INK_BLACK,
        )


class HudBar:
    """Shared 32px top arcade HUD used inside all playable games."""

    HEIGHT = 32

    def __init__(
        self,
        app,
        meta: GameMeta,
        session: GameSession,
        on_hub: Callable[[], None],
        on_restart: Callable[[], None],
        on_rules: Callable[[], None],
    ) -> None:
        self.app = app
        self.meta = meta
        self.session = session

        self.btn_hub = PixelButton((6, 5, 48, 22), "", on_hub, hover_border=ARCADE_MAGENTA, font_size="xs")
        self.btn_restart = PixelButton((58, 5, 68, 22), "", on_restart, hover_border=LASER_GREEN, font_size="xs")
        self.btn_rules = PixelButton((130, 5, 64, 22), "", on_rules, hover_border=COIN_GOLD, font_size="xs")

        self.btn_crt = PixelButton((462, 5, 60, 22), "", app.toggle_crt, font_size="xs")
        self.btn_sfx = PixelButton((526, 5, 60, 22), "", app.toggle_mute, font_size="xs")
        self.btn_lang = PixelButton((590, 5, 44, 22), "", app.toggle_lang, hover_border=COIN_GOLD, font_size="xs")

        self.buttons = [
            self.btn_hub,
            self.btn_restart,
            self.btn_rules,
            self.btn_crt,
            self.btn_sfx,
            self.btn_lang,
        ]

    def handle_event(self, event: pygame.event.Event) -> bool:
        for btn in self.buttons:
            if btn.handle_event(event, audio=self.app.audio):
                return True
        return False

    def draw(self, surface: pygame.Surface) -> None:
        pygame.draw.rect(surface, DEEP_CABINET, (0, 0, VIRTUAL_W, self.HEIGHT))
        pygame.draw.line(surface, CRT_SLATE, (0, self.HEIGHT - 1), (VIRTUAL_W, self.HEIGHT - 1))

        t = self.app.i18n.t
        self.btn_hub.draw(surface, self.app.fonts, label_override=t("hud.hub"))
        self.btn_restart.draw(surface, self.app.fonts, label_override=t("hud.restart"))
        self.btn_rules.draw(surface, self.app.fonts, label_override=t("hud.rules"))

        self.btn_crt.active = self.app.crt_enabled
        self.btn_crt.draw(
            surface,
            self.app.fonts,
            label_override=t("hud.crt_on") if self.app.crt_enabled else t("hud.crt_off"),
        )
        self.btn_sfx.active = not self.app.audio.muted
        self.btn_sfx.draw(
            surface,
            self.app.fonts,
            label_override=t("hud.sfx_off") if self.app.audio.muted else t("hud.sfx_on"),
        )
        self.btn_lang.draw(surface, self.app.fonts, label_override=t("hud.lang"))

        # Center title + mode badge
        title = t(self.meta.name_key)
        if self.session.mode == "offline":
            diff_lbl = t("lobby.easy") if self.session.difficulty == "easy" else t("lobby.hard")
            mode_tag = diff_lbl
            tag_color = ELECTRIC_CYAN
        elif self.session.mode == "host":
            mode_tag = t("hud.mode_host")
            tag_color = LASER_GREEN
        else:
            mode_tag = t("hud.mode_client")
            tag_color = ARCADE_MAGENTA

        self.app.fonts.draw_text(
            surface,
            title,
            (328, 10),
            size="sm",
            color=COIN_GOLD,
            bold=True,
            align="center",
        )
        self.app.fonts.draw_text(
            surface,
            mode_tag,
            (328, 22),
            size="xs",
            color=tag_color,
            align="center",
        )


class HighScoreModal:
    """Arcade 3-character initials entry modal for qualifying high scores."""

    CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

    def __init__(
        self,
        app,
        game_id: str,
        score: int,
        meta_tag: str,
        on_done: Callable[[], None],
    ) -> None:
        self.app = app
        self.game_id = game_id
        self.score = score
        self.meta_tag = meta_tag
        self.on_done = on_done

        self.slots = ["A", "A", "A"]
        self.cursor = 0
        self._blink_timer = 0.0
        self.particles = ParticleSystem()
        self.particles.emit_burst(320, 120, [COIN_GOLD, ELECTRIC_CYAN, ARCADE_MAGENTA, LASER_GREEN], count=28, speed=110.0, life=0.55, size=2)
        if hasattr(app, "audio"):
            app.audio.play("highscore")
        self.box = pygame.Rect(160, 84, 320, 192)
        self.btn_save = PixelButton(
            (self.box.left + 32, self.box.bottom - 38, 118, 24),
            "",
            self._save,
            hover_border=LASER_GREEN,
        )
        self.btn_skip = PixelButton(
            (self.box.right - 150, self.box.bottom - 38, 118, 24),
            "",
            self._skip,
            hover_border=ARCADE_MAGENTA,
        )

    def _save(self) -> None:
        initials = "".join(self.slots)
        self.app.storage.add_high_score(self.game_id, initials, self.score, meta=self.meta_tag)
        self.app.audio.play("coin")
        self.on_done()

    def _skip(self) -> None:
        self.on_done()

    def _cycle_slot(self, delta: int) -> None:
        idx = self.CHARS.find(self.slots[self.cursor])
        idx = (idx + delta) % len(self.CHARS)
        self.slots[self.cursor] = self.CHARS[idx]
        self.app.audio.play("move")

    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.btn_save.handle_event(event, audio=self.app.audio):
            return True
        if self.btn_skip.handle_event(event, audio=self.app.audio):
            return True
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self._skip()
                return True
            if event.key == pygame.K_RETURN:
                self._save()
                return True
            if event.key == pygame.K_LEFT:
                self.cursor = (self.cursor - 1) % 3
                self.app.audio.play("move")
                return True
            if event.key == pygame.K_RIGHT:
                self.cursor = (self.cursor + 1) % 3
                self.app.audio.play("move")
                return True
            if event.key == pygame.K_UP:
                self._cycle_slot(1)
                return True
            if event.key == pygame.K_DOWN:
                self._cycle_slot(-1)
                return True
            if event.key == pygame.K_BACKSPACE:
                self.cursor = max(0, self.cursor - 1)
                self.slots[self.cursor] = "A"
                return True
            ch = event.unicode.upper()
            if ch and ch in self.CHARS:
                self.slots[self.cursor] = ch
                self.cursor = min(2, self.cursor + 1)
                self.app.audio.play("click")
                return True
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            start_x = self.box.centerx - 62
            for i in range(3):
                r = pygame.Rect(start_x + i * 44, self.box.top + 88, 36, 44)
                if r.collidepoint(event.pos):
                    self.cursor = i
                    self._cycle_slot(1)
                    return True
        return True

    def update(self, dt: float) -> None:
        self._blink_timer += dt
        self.particles.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((6, 5, 16, 200))
        surface.blit(dim, (0, 0))

        draw_panel(surface, self.box, fill=DEEP_CABINET, border=COIN_GOLD, accent=ELECTRIC_CYAN)
        t = self.app.i18n.t
        blink_col = COIN_GOLD if int(self._blink_timer * 5) % 2 == 0 else ELECTRIC_CYAN
        self.app.fonts.draw_text(
            surface,
            t("hs.title"),
            (self.box.centerx, self.box.top + 20),
            size="lg",
            color=blink_col,
            bold=True,
            align="center",
        )
        self.app.fonts.draw_text(
            surface,
            f"{t('hs.score_label')} {self.score}",
            (self.box.centerx, self.box.top + 44),
            size="md",
            color=LASER_GREEN,
            bold=True,
            align="center",
        )
        self.app.fonts.draw_text(
            surface,
            t("hs.subtitle"),
            (self.box.centerx, self.box.top + 66),
            size="xs",
            color=CRISP_WHITE,
            align="center",
        )

        start_x = self.box.centerx - 62
        for i in range(3):
            r = pygame.Rect(start_x + i * 44, self.box.top + 88, 36, 44)
            is_sel = i == self.cursor
            draw_panel(
                surface,
                r,
                fill=ARCADE_VOID,
                border=ELECTRIC_CYAN if is_sel else CRT_SLATE,
                accent=COIN_GOLD if is_sel else None,
            )
            self.app.fonts.draw_text(
                surface,
                self.slots[i],
                r.center,
                size="xl",
                color=COIN_GOLD if is_sel else CRISP_WHITE,
                bold=True,
                align="center",
            )

        self.btn_save.draw(surface, self.app.fonts, label_override=t("hs.save"))
        self.btn_skip.draw(surface, self.app.fonts, label_override=t("hs.skip"))
        self.particles.draw(surface)


class DisconnectModal:
    """Clean LAN disconnection overlay returning user safely to Lobby."""

    def __init__(self, app, reason: str, on_confirm: Callable[[], None]) -> None:
        self.app = app
        self.reason = reason
        self.on_confirm = on_confirm
        self.box = pygame.Rect(140, 106, 360, 148)
        self.btn_back = PixelButton(
            (self.box.centerx - 76, self.box.bottom - 38, 152, 24),
            "",
            on_confirm,
            hover_border=ELECTRIC_CYAN,
        )

    def handle_event(self, event: pygame.event.Event) -> bool:
        if self.btn_back.handle_event(event, audio=self.app.audio):
            return True
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_ESCAPE):
            self.on_confirm()
            return True
        return True

    def draw(self, surface: pygame.Surface) -> None:
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill((6, 5, 16, 205))
        surface.blit(dim, (0, 0))

        draw_panel(surface, self.box, fill=DEEP_CABINET, border=DANGER_RED, accent=ARCADE_MAGENTA)
        t = self.app.i18n.t
        self.app.fonts.draw_text(
            surface,
            t("net.disconnected_title"),
            (self.box.centerx, self.box.top + 26),
            size="lg",
            color=DANGER_RED,
            bold=True,
            align="center",
        )
        lines = self.app.fonts.wrap_text(
            t("net.disconnected_body", reason=self.reason),
            self.box.w - 36,
            size="sm",
        )
        y = self.box.top + 56
        for line in lines[:3]:
            self.app.fonts.draw_text(
                surface,
                line,
                (self.box.centerx, y),
                size="sm",
                color=CRISP_WHITE,
                align="center",
            )
            y += 16

        self.btn_back.draw(surface, self.app.fonts, label_override=t("net.back_lobby"))


class GameScreen(BaseScene):
    """Host/Client/Offline gameplay shell wrapping BaseGame + HudBar + modals."""

    BOT_THINK_DELAY = 0.35

    def __init__(self, app, meta: GameMeta, session: GameSession, game: BaseGame) -> None:
        super().__init__(app)
        self.meta = meta
        self.session = session
        self.game = game
        self.session.attach_game(self.game)

        self.hud = HudBar(
            app,
            meta,
            session,
            on_hub=self._go_hub,
            on_restart=self._restart,
            on_rules=self._open_rules,
        )
        self.rules_modal: RulesModal | None = None
        self.hs_modal: HighScoreModal | None = None
        self.disconnect_modal: DisconnectModal | None = None

        self._bot_timer = 0.0
        self._hs_prompted = False

    def _go_hub(self) -> None:
        from ui.hub_screen import HubScreen

        self.session.close()
        self.app.change_scene(HubScreen(self.app))

    def _go_lobby(self) -> None:
        from ui.lobby_screen import LobbyScreen

        self.session.close()
        self.app.change_scene(LobbyScreen(self.app, self.meta))

    def _restart(self) -> None:
        self._bot_timer = 0.0
        self._hs_prompted = False
        self.session.request_restart()

    def _open_rules(self) -> None:
        self.rules_modal = RulesModal(self.app, self.meta, on_close=self._close_rules)

    def _close_rules(self) -> None:
        self.rules_modal = None

    def on_exit(self) -> None:
        self.session.close()

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.disconnect_modal is not None:
            self.disconnect_modal.handle_event(event)
            return
        if self.rules_modal is not None:
            self.rules_modal.handle_event(event)
            return
        if self.hs_modal is not None:
            self.hs_modal.handle_event(event)
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if self.game.handle_escape():
                return
            self._go_hub()
            return

        if self.hud.handle_event(event):
            return

        self.game.handle_event(event)

    def update(self, dt: float) -> None:
        self.session.poll()

        if self.session.disconnected and self.disconnect_modal is None:
            self.app.audio.play("disconnect")
            self.disconnect_modal = DisconnectModal(
                self.app,
                self.session.disconnect_reason or "connection_closed",
                self._go_lobby,
            )

        self.game.update(dt)
        if self.hs_modal is not None:
            self.hs_modal.update(dt)

        # If Host game had an async timer transition (e.g. Memory mismatch resolve), sync clients
        if self.session.mode == "host" and self.game.consume_dirty_sync():
            self.session.sync_all_clients()

        # Offline / Host-with-bots Bot turn pacing
        if self.session.mode in ("offline", "host") and not self.game.is_game_over():
            bot_pid = self.game.get_bot_turn_player()
            if bot_pid is not None and self.session.is_bot_player(bot_pid):
                self._bot_timer += dt
                if self._bot_timer >= self.BOT_THINK_DELAY:
                    self._bot_timer = 0.0
                    action = self.game.get_bot_action(bot_pid, self.session.difficulty)
                    if action is not None:
                        ok, _ = self.game.apply_action(bot_pid, action)
                        if ok and self.session.mode == "host":
                            self.session.sync_all_clients()
            else:
                self._bot_timer = 0.0

        # Check offline High Score qualification once when match ends
        if (
            self.session.mode == "offline"
            and self.game.is_game_over()
            and not self._hs_prompted
            and self.hs_modal is None
        ):
            self._hs_prompted = True
            cand = self.game.get_high_score_candidate()
            if cand is not None:
                score, tag = cand
                if self.app.storage.is_high_score(self.meta.id, score):
                    self.hs_modal = HighScoreModal(
                        self.app,
                        self.meta.id,
                        score,
                        tag,
                        on_done=self._close_hs_modal,
                    )
        elif not self.game.is_game_over():
            self._hs_prompted = False

    def _close_hs_modal(self) -> None:
        self.hs_modal = None

    def draw(self, surface: pygame.Surface) -> None:
        self.game.draw(surface)
        self.hud.draw(surface)
        if self.rules_modal is not None:
            self.rules_modal.draw(surface)
        if self.hs_modal is not None:
            self.hs_modal.draw(surface)
        if self.disconnect_modal is not None:
            self.disconnect_modal.draw(surface)
