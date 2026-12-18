"""Mode selection Lobby Screen: Offline vs Bot, Host LAN, and Join LAN / Direct IP."""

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
    DANGER_RED,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    LASER_GREEN,
    NEON_ORANGE,
    dim_color,
)
from core.pixel_art import compile_matrix, draw_panel, make_arcade_grid_bg
from net.client import LanClient, LanScanner
from net.protocol import DEFAULT_TCP_PORT, DISCOVERY_UDP_PORT
from net.server import LanHostServer, get_local_ip
from net.session import GameSession
from ui.rules_modal import RulesModal
from ui.widgets import GameScreen, PixelButton, TextInput


class LobbyScreen(BaseScene):
    """Pre-match screen supporting Offline Bot, LAN Host, and LAN/Direct IP Join."""

    def __init__(self, app, meta: GameMeta) -> None:
        super().__init__(app)
        self.meta = meta
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H)
        self.icon_surf = compile_matrix(meta.icon_matrix, scale=2)

        self.mode_tab = "offline"  # "offline" | "host" | "join"
        self.difficulty = "easy"   # "easy" | "hard"
        self.rules_modal: RulesModal | None = None

        default_seats = {
            "blackjack": 3,
            "poker": 4,
            "love_letter": 4,
            "coup": 4,
            "spyfall": 4,
            "bowling": 2,
            "chinese_checkers": 2,
            "monopoly": 3,
        }.get(meta.id, meta.max_players)
        self.seat_count = max(meta.min_players, min(meta.max_players, default_seats))
        self.fill_bots = meta.id != "spyfall"
        self.bowling_frames: int = 10
        self.go_board_size: int = 9
        self.shogi_board_size: int = 9
        self.monopoly_fast: bool = False

        # Networking state
        self.local_ip = get_local_ip()
        self.host_server: LanHostServer | None = None
        self.host_session: GameSession | None = None
        self.client_conn: LanClient | None = None
        self.client_session: GameSession | None = None
        self.scanner: LanScanner | None = None
        self.status_msg = ""
        self.status_color = ELECTRIC_CYAN
        self._launching_match = False

        # Header buttons
        self.btn_back = PixelButton((8, 5, 58, 22), "", self._back_to_hub, hover_border=ARCADE_MAGENTA, font_size="xs")
        self.btn_rules = PixelButton((72, 5, 68, 22), "", self._open_rules, hover_border=COIN_GOLD, font_size="xs")
        self.btn_crt = PixelButton((462, 5, 56, 22), "", app.toggle_crt, font_size="xs")
        self.btn_sfx = PixelButton((522, 5, 56, 22), "", app.toggle_mute, font_size="xs")
        self.btn_lang = PixelButton((582, 5, 48, 22), "", app.toggle_lang, hover_border=COIN_GOLD, font_size="xs")

        # Mode tabs
        self.tab_offline = PixelButton((24, 42, 190, 24), "", lambda: self._switch_tab("offline"), font_size="sm")
        self.tab_host = PixelButton((225, 42, 190, 24), "", lambda: self._switch_tab("host"), font_size="sm")
        self.tab_join = PixelButton((426, 42, 190, 24), "", lambda: self._switch_tab("join"), font_size="sm")

        # Offline widgets
        self.btn_easy = PixelButton((42, 126, 124, 28), "", lambda: self._set_diff("easy"), font_size="sm")
        self.btn_hard = PixelButton((178, 126, 124, 28), "", lambda: self._set_diff("hard"), font_size="sm")
        self.btn_seats_minus = PixelButton((202, 162, 26, 22), "-", lambda: self._adj_seats(-1), font_size="sm")
        self.btn_seats_plus = PixelButton((276, 162, 26, 22), "+", lambda: self._adj_seats(1), font_size="sm")
        self.btn_bowl_frames = PixelButton((42, 190, 260, 22), "", self._cycle_game_option, font_size="xs")
        self.btn_start_offline = PixelButton(
            (42, 272, 260, 34),
            "",
            self._start_offline,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="md",
        )

        # Host widgets
        default_name = str(app.storage.get_setting("player_name", "PLAYER"))
        default_port = str(app.storage.get_setting("last_port", DEFAULT_TCP_PORT))
        default_ip = str(app.storage.get_setting("last_ip", "127.0.0.1"))

        self.in_host_room = TextInput((160, 96, 200, 22), text=f"{meta.id.upper()}-ROOM", max_len=18)
        self.in_host_name = TextInput((160, 126, 200, 22), text=default_name, max_len=14)
        self.in_host_port = TextInput((160, 156, 90, 22), text=default_port, max_len=5, allowed_chars="0123456789")
        self.btn_host_seats_minus = PixelButton((392, 156, 24, 22), "-", lambda: self._adj_seats(-1), font_size="sm")
        self.btn_host_seats_plus = PixelButton((460, 156, 24, 22), "+", lambda: self._adj_seats(1), font_size="sm")
        self.btn_fill_bots = PixelButton((492, 156, 104, 22), "", self._toggle_fill_bots, font_size="xs")
        self.btn_host_toggle = PixelButton(
            (42, 194, 176, 28),
            "",
            self._toggle_hosting,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="sm",
        )
        self.btn_host_start = PixelButton(
            (230, 194, 176, 28),
            "",
            self._start_host_match,
            border=COIN_GOLD,
            hover_border=LASER_GREEN,
            font_size="sm",
        )
        self.btn_host_bowl_frames = PixelButton((418, 194, 178, 28), "", self._cycle_game_option, font_size="xs")

        # Join widgets
        self.in_join_ip = TextInput((130, 250, 148, 22), text=default_ip, max_len=45, allowed_chars="0123456789.abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ:-")
        self.in_join_port = TextInput((350, 250, 68, 22), text=default_port, max_len=5, allowed_chars="0123456789")
        self.in_join_name = TextInput((130, 280, 148, 22), text=default_name, max_len=14)
        self.btn_refresh_rooms = PixelButton((488, 86, 110, 20), "", self._refresh_rooms, font_size="xs")
        self.btn_connect = PixelButton(
            (434, 248, 164, 54),
            "",
            self._toggle_connect,
            border=ELECTRIC_CYAN,
            hover_border=LASER_GREEN,
            font_size="sm",
        )

        self._room_row_rects: list[tuple[dict, pygame.Rect]] = []

    def _cleanup_network(self) -> None:
        if self.host_session is not None:
            self.host_session.close()
            self.host_session = None
            self.host_server = None
        elif self.host_server is not None:
            self.host_server.stop()
            self.host_server = None

        if self.client_session is not None:
            self.client_session.close()
            self.client_session = None
            self.client_conn = None
        elif self.client_conn is not None:
            self.client_conn.disconnect()
            self.client_conn = None

        if self.scanner is not None:
            self.scanner.stop()
            self.scanner = None

    def on_exit(self) -> None:
        if not self._launching_match:
            self._cleanup_network()
        elif self.scanner is not None:
            self.scanner.stop()
            self.scanner = None

    def _back_to_hub(self) -> None:
        from ui.hub_screen import HubScreen

        self._cleanup_network()
        self.app.change_scene(HubScreen(self.app))

    def _open_rules(self) -> None:
        self.rules_modal = RulesModal(self.app, self.meta, on_close=lambda: setattr(self, "rules_modal", None))

    def _switch_tab(self, tab: str) -> None:
        if tab == self.mode_tab:
            return
        self._cleanup_network()
        self.status_msg = ""
        self.mode_tab = tab
        if tab == "join":
            self.scanner = LanScanner(DISCOVERY_UDP_PORT)
            self.scanner.start()

    def _set_diff(self, diff: str) -> None:
        self.difficulty = diff

    def _adj_seats(self, delta: int) -> None:
        if self.host_server is not None:
            return
        if self.meta.id == "chinese_checkers":
            valid = [2, 3, 4, 6]
            idx = valid.index(self.seat_count) if self.seat_count in valid else 0
            nxt = max(0, min(len(valid) - 1, idx + delta))
            self.seat_count = valid[nxt]
            return
        lo = self.meta.min_players
        hi = self.meta.max_players
        self.seat_count = max(lo, min(hi, self.seat_count + delta))

    def _toggle_fill_bots(self) -> None:
        if self.meta.id == "spyfall":
            self.fill_bots = False
            return
        self.fill_bots = not self.fill_bots

    def _has_extra_option(self) -> bool:
        return self.meta.id in ("bowling", "go", "shogi", "monopoly")

    def _cycle_game_option(self) -> None:
        if self.host_server is not None:
            return
        if self.meta.id == "bowling":
            self.bowling_frames = 5 if self.bowling_frames == 10 else 10
        elif self.meta.id == "go":
            sizes = (9, 13, 19)
            self.go_board_size = sizes[(sizes.index(self.go_board_size) + 1) % len(sizes)]
        elif self.meta.id == "shogi":
            self.shogi_board_size = 5 if self.shogi_board_size == 9 else 9
        elif self.meta.id == "monopoly":
            self.monopoly_fast = not self.monopoly_fast

    def _option_label(self, t) -> str:
        if self.meta.id == "bowling":
            return t("lobby.frames_10") if self.bowling_frames == 10 else t("lobby.frames_5")
        if self.meta.id == "go":
            return t("lobby.go_board_n", n=self.go_board_size)
        if self.meta.id == "shogi":
            return t("lobby.shogi_9x9") if self.shogi_board_size == 9 else t("lobby.shogi_5x5")
        if self.meta.id == "monopoly":
            return t("lobby.mono_fast") if self.monopoly_fast else t("lobby.mono_classic")
        return ""

    def _build_session_options(self) -> dict | None:
        if self.meta.id == "bowling":
            return {"frames": self.bowling_frames}
        if self.meta.id == "go":
            return {"board_size": self.go_board_size}
        if self.meta.id == "shogi":
            return {"board_size": self.shogi_board_size}
        if self.meta.id == "monopoly":
            return {"fast_rounds": self.monopoly_fast}
        return None

    def _create_game(self, session: GameSession):
        assert self.meta.game_cls is not None
        return self.meta.game_cls(self.app, session, self.meta)

    def _start_offline(self) -> None:
        self._cleanup_network()
        is_party = self.meta.id == "spyfall"
        seats = self.seat_count if self.meta.max_players > 2 else 2
        opts = self._build_session_options()
        session = GameSession.offline(
            self.meta.id,
            difficulty=self.difficulty,
            player_name=str(self.app.storage.get_setting("player_name", "PLAYER")),
            seat_count=seats,
            pass_and_play=is_party,
            options=opts,
        )
        game = self._create_game(session)
        self._launching_match = True
        self.app.change_scene(GameScreen(self.app, self.meta, session, game))

    def _parse_port(self, raw: str) -> int | None:
        try:
            p = int(raw.strip())
            if 1 <= p <= 65535:
                return p
        except ValueError:
            pass
        return None

    def _toggle_hosting(self) -> None:
        t = self.app.i18n.t
        if self.host_server is not None:
            self._cleanup_network()
            self.status_msg = ""
            return

        port = self._parse_port(self.in_host_port.text)
        if port is None:
            self.status_msg = t("lobby.invalid_port")
            self.status_color = DANGER_RED
            self.app.audio.play("error")
            return

        host_name = self.in_host_name.text.strip() or "HOST"
        room_name = self.in_host_room.text.strip() or f"{self.meta.id}-ROOM"
        self.app.storage.set_setting("player_name", host_name, auto_save=False)
        self.app.storage.set_setting("last_port", port)

        max_p = self.seat_count if self.meta.max_players > 2 else self.meta.max_players
        srv = LanHostServer(
            room_name=room_name,
            game_id=self.meta.id,
            host_name=host_name,
            port=port,
            max_players=max_p,
        )
        ok, err = srv.start(allow_port_fallback=True)
        if not ok:
            self.status_msg = t("lobby.host_fail", port=port, err=err)
            self.status_color = DANGER_RED
            self.app.audio.play("error")
            return
        if srv.actual_port != port:
            self.in_host_port.text = str(srv.actual_port)
            self.app.storage.set_setting("last_port", srv.actual_port)

        self.host_server = srv
        opts = self._build_session_options()
        self.host_session = GameSession.host(
            self.meta.id,
            srv,
            player_name=host_name,
            seat_count=max_p,
            fill_bots=self.fill_bots and (self.meta.id != "spyfall"),
            difficulty=self.difficulty,
            options=opts,
        )
        self.status_msg = t("lobby.waiting_guest")
        self.status_color = LASER_GREEN
        self.app.audio.play("connect")

    def _start_host_match(self) -> None:
        if self.host_server is None or self.host_session is None:
            return
        guests = self.host_server.connected_count()
        min_guests = 2 if self.meta.id == "spyfall" else 1
        if guests < min_guests:
            return
        self.host_session.seat_count = self.seat_count if self.meta.max_players > 2 else 2
        self.host_session.fill_bots = self.fill_bots and (self.meta.id != "spyfall")
        self.host_session.finalize_host_roster()
        game = self._create_game(self.host_session)
        self.host_session.start_lan_match(game)
        self._launching_match = True
        self.app.change_scene(GameScreen(self.app, self.meta, self.host_session, game))

    def _refresh_rooms(self) -> None:
        if self.scanner is not None:
            self.scanner.clear()

    def _toggle_connect(self) -> None:
        t = self.app.i18n.t
        if self.client_session is not None:
            self._cleanup_network()
            self.scanner = LanScanner(DISCOVERY_UDP_PORT)
            self.scanner.start()
            self.status_msg = ""
            return

        ip = self.in_join_ip.text.strip()
        if not ip:
            self.status_msg = t("lobby.invalid_ip")
            self.status_color = DANGER_RED
            self.app.audio.play("error")
            return

        port = self._parse_port(self.in_join_port.text)
        if port is None:
            self.status_msg = t("lobby.invalid_port")
            self.status_color = DANGER_RED
            self.app.audio.play("error")
            return

        name = self.in_join_name.text.strip() or "GUEST"
        self.app.storage.set_setting("player_name", name, auto_save=False)
        self.app.storage.set_setting("last_ip", ip, auto_save=False)
        self.app.storage.set_setting("last_port", port)

        client = LanClient()
        ok, err = client.connect(ip, port=port, player_name=name, game_id=self.meta.id, timeout=3.5)
        if not ok:
            self.status_msg = t("lobby.connect_fail", err=err)
            self.status_color = DANGER_RED
            self.app.audio.play("error")
            return

        self.client_conn = client
        self.client_session = GameSession.join(self.meta.id, client, player_name=name)
        self.status_msg = t("lobby.connected_wait")
        self.status_color = LASER_GREEN
        self.app.audio.play("connect")

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.rules_modal is not None:
            self.rules_modal.handle_event(event)
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self._back_to_hub()
            return

        for btn in (self.btn_back, self.btn_rules, self.btn_crt, self.btn_sfx, self.btn_lang):
            if btn.handle_event(event, audio=self.app.audio):
                return
        for btn in (self.tab_offline, self.tab_host, self.tab_join):
            if btn.handle_event(event, audio=self.app.audio):
                return

        if self.mode_tab == "offline":
            btns = [self.btn_start_offline]
            if self.meta.id != "spyfall":
                btns.extend([self.btn_easy, self.btn_hard])
            if self.meta.max_players > 2:
                btns.extend([self.btn_seats_minus, self.btn_seats_plus])
            if self._has_extra_option():
                btns.append(self.btn_bowl_frames)
            for btn in btns:
                if btn.handle_event(event, audio=self.app.audio):
                    return
        elif self.mode_tab == "host":
            for inp in (self.in_host_room, self.in_host_name, self.in_host_port):
                inp.handle_event(event)
            if self.meta.max_players > 2 and self.host_server is None:
                for btn in (self.btn_host_seats_minus, self.btn_host_seats_plus):
                    if btn.handle_event(event, audio=self.app.audio):
                        return
                if self.meta.id != "spyfall" and self.btn_fill_bots.handle_event(event, audio=self.app.audio):
                    return
            if self._has_extra_option() and self.host_server is None:
                if self.btn_host_bowl_frames.handle_event(event, audio=self.app.audio):
                    return
            if self.btn_host_toggle.handle_event(event, audio=self.app.audio):
                return
            if self.btn_host_start.handle_event(event, audio=self.app.audio):
                return
        elif self.mode_tab == "join":
            for inp in (self.in_join_ip, self.in_join_port, self.in_join_name):
                inp.handle_event(event)
            if self.btn_refresh_rooms.handle_event(event, audio=self.app.audio):
                return
            if self.btn_connect.handle_event(event, audio=self.app.audio):
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.client_session is None:
                for room, r in self._room_row_rects:
                    if r.collidepoint(event.pos):
                        self.in_join_ip.text = room["ip"]
                        self.in_join_port.text = str(room["port"])
                        self.app.audio.play("click")
                        self._toggle_connect()
                        return

    def update(self, dt: float) -> None:
        for inp in (
            self.in_host_room,
            self.in_host_name,
            self.in_host_port,
            self.in_join_ip,
            self.in_join_port,
            self.in_join_name,
        ):
            inp.update(dt)

        if self.host_session is not None:
            self.host_session.poll()

        if self.client_session is not None:
            self.client_session.poll()
            if self.client_session.disconnected:
                reason = self.client_session.disconnect_reason or "closed"
                self.status_msg = self.app.i18n.t("net.disconnected_body", reason=reason)
                self.status_color = DANGER_RED
                self.app.audio.play("disconnect")
                self._cleanup_network()
                self.scanner = LanScanner(DISCOVERY_UDP_PORT)
                self.scanner.start()
            elif self.client_session.last_error:
                self.status_msg = self.client_session.last_error
                self.status_color = DANGER_RED
            elif self.client_session.game_started:
                game = self._create_game(self.client_session)
                self.client_session.attach_game(game)
                self._launching_match = True
                self.app.change_scene(GameScreen(self.app, self.meta, self.client_session, game))

    def draw(self, surface: pygame.Surface) -> None:
        surface.blit(self.bg_surf, (0, 0))
        t = self.app.i18n.t

        # Header
        pygame.draw.rect(surface, DEEP_CABINET, (0, 0, VIRTUAL_W, 32))
        pygame.draw.line(surface, CRT_SLATE, (0, 31), (VIRTUAL_W, 31))
        self.btn_back.draw(surface, self.app.fonts, label_override=t("lobby.back"))
        self.btn_rules.draw(surface, self.app.fonts, label_override=t("hud.rules"))

        surface.blit(self.icon_surf, (152, 0))
        self.app.fonts.draw_text(
            surface,
            t(self.meta.name_key),
            (190, 16),
            size="md",
            color=COIN_GOLD,
            bold=True,
            align="midleft",
        )

        self.btn_crt.active = self.app.crt_enabled
        self.btn_crt.draw(surface, self.app.fonts, label_override=t("hud.crt_on") if self.app.crt_enabled else t("hud.crt_off"))
        self.btn_sfx.active = not self.app.audio.muted
        self.btn_sfx.draw(surface, self.app.fonts, label_override=t("hud.sfx_off") if self.app.audio.muted else t("hud.sfx_on"))
        self.btn_lang.draw(surface, self.app.fonts, label_override=t("hud.lang"))

        # Mode tabs
        self.tab_offline.active = self.mode_tab == "offline"
        self.tab_host.active = self.mode_tab == "host"
        self.tab_join.active = self.mode_tab == "join"
        self.tab_offline.draw(surface, self.app.fonts, label_override=t("lobby.tab_offline"))
        self.tab_host.draw(surface, self.app.fonts, label_override=t("lobby.tab_host"))
        self.tab_join.draw(surface, self.app.fonts, label_override=t("lobby.tab_join"))

        main_box = pygame.Rect(24, 74, 592, 268)
        draw_panel(surface, main_box, fill=DEEP_CABINET, border=CRT_SLATE, accent=self.meta.accent_color)

        if self.mode_tab == "offline":
            self._draw_offline(surface, t)
        elif self.mode_tab == "host":
            self._draw_host(surface, t)
        else:
            self._draw_join(surface, t)

        if self.rules_modal is not None:
            self.rules_modal.draw(surface)

    def _draw_offline(self, surface: pygame.Surface, t) -> None:
        if self.meta.id == "spyfall":
            self.app.fonts.draw_text(surface, t("lobby.party_mode"), (42, 96), size="md", color=ELECTRIC_CYAN, bold=True)
            self.app.fonts.draw_text(surface, t("lobby.pass_and_play_desc"), (42, 122), size="xs", color=COIN_GOLD)
        else:
            self.app.fonts.draw_text(surface, t("lobby.bot_diff"), (42, 96), size="md", color=ELECTRIC_CYAN, bold=True)
            self.btn_easy.active = self.difficulty == "easy"
            self.btn_hard.active = self.difficulty == "hard"
            self.btn_easy.draw(surface, self.app.fonts, label_override=t("lobby.easy"))
            self.btn_hard.draw(surface, self.app.fonts, label_override=t("lobby.hard"))

        if self.meta.max_players > 2:
            self.app.fonts.draw_text(surface, t("lobby.seats_label"), (42, 173), size="xs", color=CRISP_WHITE, align="midleft")
            self.btn_seats_minus.enabled = self.seat_count > self.meta.min_players
            self.btn_seats_plus.enabled = self.seat_count < self.meta.max_players
            self.btn_seats_minus.draw(surface, self.app.fonts)
            if self.meta.id == "bowling" and self.seat_count == 1:
                seat_txt = t("lobby.solo_tag")
                seat_sz = "xs"
            else:
                seat_txt = str(self.seat_count)
                seat_sz = "sm"
            self.app.fonts.draw_text(surface, seat_txt, (252, 173), size=seat_sz, color=COIN_GOLD, bold=True, align="center")
            self.btn_seats_plus.draw(surface, self.app.fonts)
            if self._has_extra_option():
                self.btn_bowl_frames.active = True
                self.btn_bowl_frames.draw(surface, self.app.fonts, label_override=self._option_label(t))
                desc_y = 218
            else:
                desc_y = 194
        elif self._has_extra_option():
            self.btn_bowl_frames.active = True
            self.btn_bowl_frames.draw(surface, self.app.fonts, label_override=self._option_label(t))
            desc_y = 218
        else:
            desc_y = 174

        desc_lines = self.app.fonts.wrap_text(t(self.meta.desc_key), 262, size="sm")
        y = desc_y
        max_lines = 3 if self._has_extra_option() else 4
        for line in desc_lines[:max_lines]:
            self.app.fonts.draw_text(surface, line, (42, y), size="sm", color=CRISP_WHITE)
            y += 16

        self.btn_start_offline.draw(surface, self.app.fonts, label_override=t("lobby.start_game"))

        # Top 5 High Scores panel on the right
        hs_box = pygame.Rect(334, 94, 264, 224)
        draw_panel(surface, hs_box, fill=ARCADE_VOID, border=COIN_GOLD)
        self.app.fonts.draw_text(
            surface,
            t("lobby.high_scores"),
            (hs_box.centerx, hs_box.top + 16),
            size="sm",
            color=COIN_GOLD,
            bold=True,
            align="center",
        )
        scores = self.app.storage.get_high_scores(self.meta.id, limit=5)
        if not scores:
            lines = self.app.fonts.wrap_text(t("lobby.no_records"), hs_box.w - 30, size="xs")
            sy = hs_box.top + 80
            for line in lines:
                self.app.fonts.draw_text(surface, line, (hs_box.centerx, sy), size="xs", color=dim_color(CRISP_WHITE, 0.7), align="center")
                sy += 15
        else:
            sy = hs_box.top + 44
            for idx, entry in enumerate(scores, start=1):
                row_col = COIN_GOLD if idx == 1 else CRISP_WHITE
                self.app.fonts.draw_text(
                    surface,
                    f"#{idx}  {entry.get('initials', 'AAA')}",
                    (hs_box.left + 20, sy),
                    size="sm",
                    color=row_col,
                    bold=idx == 1,
                )
                self.app.fonts.draw_text(
                    surface,
                    f"{entry.get('score', 0)} {entry.get('meta', '')}".strip(),
                    (hs_box.right - 20, sy),
                    size="sm",
                    color=LASER_GREEN,
                    bold=idx == 1,
                    align="topright",
                )
                sy += 28

    def _draw_host(self, surface: pygame.Surface, t) -> None:
        self.app.fonts.draw_text(surface, t("lobby.room_name"), (42, 107), size="xs", color=CRISP_WHITE, align="midleft")
        self.app.fonts.draw_text(surface, t("lobby.player_name"), (42, 137), size="xs", color=CRISP_WHITE, align="midleft")
        self.app.fonts.draw_text(surface, t("lobby.port"), (42, 167), size="xs", color=CRISP_WHITE, align="midleft")

        self.in_host_room.draw(surface, self.app.fonts)
        self.in_host_name.draw(surface, self.app.fonts)
        self.in_host_port.draw(surface, self.app.fonts)

        hosting = self.host_server is not None
        if self.meta.max_players > 2:
            self.app.fonts.draw_text(surface, t("lobby.seats_short"), (284, 167), size="xs", color=CRISP_WHITE, align="midleft")
            self.btn_host_seats_minus.enabled = (not hosting) and self.seat_count > self.meta.min_players
            self.btn_host_seats_plus.enabled = (not hosting) and self.seat_count < self.meta.max_players
            self.btn_host_seats_minus.draw(surface, self.app.fonts)
            self.app.fonts.draw_text(surface, str(self.seat_count), (438, 167), size="sm", color=COIN_GOLD, bold=True, align="center")
            self.btn_host_seats_plus.draw(surface, self.app.fonts)
            if self.meta.id != "spyfall":
                self.btn_fill_bots.enabled = not hosting
                self.btn_fill_bots.active = self.fill_bots
                lbl = t("lobby.fill_bots_on") if self.fill_bots else t("lobby.fill_bots_off")
                self.btn_fill_bots.draw(surface, self.app.fonts, label_override=lbl)

        self.btn_host_toggle.draw(
            surface,
            self.app.fonts,
            label_override=t("lobby.stop_host") if hosting else t("lobby.start_host"),
        )
        guests = self.host_server.connected_count() if self.host_server else 0
        min_guests = 2 if self.meta.id == "spyfall" else 1
        self.btn_host_start.enabled = hosting and guests >= min_guests
        self.btn_host_start.draw(surface, self.app.fonts, label_override=t("lobby.start_match"))
        if self._has_extra_option():
            self.btn_host_bowl_frames.enabled = not hosting
            self.btn_host_bowl_frames.active = True
            self.btn_host_bowl_frames.draw(surface, self.app.fonts, label_override=self._option_label(t))

        # LAN IP box & guest status
        info_box = pygame.Rect(42, 236, 554, 90)
        draw_panel(surface, info_box, fill=ARCADE_VOID, border=CRT_SLATE)
        port_shown = self.host_server.actual_port if self.host_server else self.in_host_port.text
        self.app.fonts.draw_text(
            surface,
            t("lobby.lan_ip_info", ip=self.local_ip, port=port_shown),
            (info_box.left + 12, info_box.top + 16),
            size="xs",
            color=COIN_GOLD,
            bold=True,
        )
        if hosting and self.host_session is not None:
            roster = self.host_session.players
            if len(roster) >= 2:
                guest_names = ", ".join(p["name"] for p in roster[1:])
                msg = t("lobby.guest_joined", name=guest_names)
                if self.meta.max_players > 2 and self.fill_bots and self.meta.id != "spyfall":
                    bots_n = max(0, self.seat_count - len(roster))
                    if bots_n > 0:
                        msg = f"{msg} (+{bots_n} BOT)"
                col = LASER_GREEN
            else:
                msg = t("lobby.waiting_guest")
                col = ELECTRIC_CYAN
            lines = self.app.fonts.wrap_text(msg, info_box.w - 24, size="sm")
            ly = info_box.top + 38
            for line in lines[:2]:
                self.app.fonts.draw_text(surface, line, (info_box.left + 12, ly), size="sm", color=col, bold=True)
                ly += 16
        elif self.status_msg:
            self.app.fonts.draw_text(surface, self.status_msg, (info_box.left + 12, info_box.top + 42), size="sm", color=self.status_color)

    def _draw_join(self, surface: pygame.Surface, t) -> None:
        self.app.fonts.draw_text(surface, t("lobby.scan_rooms"), (42, 96), size="xs", color=ELECTRIC_CYAN, bold=True, align="midleft")
        self.btn_refresh_rooms.draw(surface, self.app.fonts, label_override=t("lobby.refresh"))

        list_box = pygame.Rect(42, 112, 556, 122)
        draw_panel(surface, list_box, fill=ARCADE_VOID, border=CRT_SLATE)
        rooms = self.scanner.get_rooms(game_id=self.meta.id) if self.scanner is not None else []
        self._room_row_rects.clear()

        if not rooms:
            self.app.fonts.draw_text(
                surface,
                t("lobby.no_rooms"),
                list_box.center,
                size="xs",
                color=dim_color(CRISP_WHITE, 0.65),
                align="center",
            )
        else:
            ry = list_box.top + 8
            for room in rooms[:4]:
                r = pygame.Rect(list_box.left + 8, ry, list_box.w - 16, 24)
                self._room_row_rects.append((room, r))
                draw_panel(surface, r, fill=DEEP_CABINET, border=LASER_GREEN if not room["in_game"] else NEON_ORANGE, shadow=False)
                self.app.fonts.draw_text(
                    surface,
                    f"{room['room_name']} ({room['host_name']})",
                    (r.left + 8, r.centery),
                    size="xs",
                    color=COIN_GOLD,
                    bold=True,
                    align="midleft",
                )
                self.app.fonts.draw_text(
                    surface,
                    f"{room['ip']}:{room['port']}  •  {t('lobby.room_players', cur=room['players'], max=room['max_players'])}",
                    (r.right - 8, r.centery),
                    size="xs",
                    color=CRISP_WHITE,
                    align="midright",
                )
                ry += 28

        self.app.fonts.draw_text(surface, t("lobby.ip"), (42, 261), size="xs", color=CRISP_WHITE, align="midleft")
        self.app.fonts.draw_text(surface, t("lobby.port"), (286, 261), size="xs", color=CRISP_WHITE, align="midleft")
        self.app.fonts.draw_text(surface, t("lobby.player_name"), (42, 291), size="xs", color=CRISP_WHITE, align="midleft")

        self.in_join_ip.draw(surface, self.app.fonts)
        self.in_join_port.draw(surface, self.app.fonts)
        self.in_join_name.draw(surface, self.app.fonts)

        connected = self.client_session is not None
        self.btn_connect.draw(
            surface,
            self.app.fonts,
            label_override=t("lobby.disconnect") if connected else t("lobby.connect"),
        )

        if self.status_msg:
            self.app.fonts.draw_text(
                surface,
                self.status_msg,
                (42, 318),
                size="xs",
                color=self.status_color,
                bold=True,
            )
