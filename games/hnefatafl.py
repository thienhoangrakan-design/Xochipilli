"""Hnefatafl (Fetlar 11x11) — Asymmetric Viking Tafl with King escape & 4-side capture."""

from __future__ import annotations

import random
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.grid_engine import GridLayout, alpha_beta_search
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
    PARCHMENT,
    RETRO_WOOD,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, compile_matrix, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

BOARD_N = 11
EMPTY = 0
ATTACKER = 1
DEFENDER = 2
KING = 3

THRONE: tuple[int, int] = (5, 5)
CORNERS: frozenset[tuple[int, int]] = frozenset({(0, 0), (0, 10), (10, 0), (10, 10)})
RESTRICTED: frozenset[tuple[int, int]] = CORNERS | {THRONE}
DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))

INIT_DEFENDERS: tuple[tuple[int, int], ...] = (
    (3, 5), (4, 4), (4, 5), (4, 6),
    (5, 3), (5, 4), (5, 6), (5, 7),
    (6, 4), (6, 5), (6, 6), (7, 5),
)
INIT_ATTACKERS: tuple[tuple[int, int], ...] = (
    (0, 3), (0, 4), (0, 5), (0, 6), (0, 7), (1, 5),
    (10, 3), (10, 4), (10, 5), (10, 6), (10, 7), (9, 5),
    (3, 0), (4, 0), (5, 0), (6, 0), (7, 0), (5, 1),
    (3, 10), (4, 10), (5, 10), (6, 10), (7, 10), (5, 9),
)

CROWN_MATRIX: list[str] = [
    "........",
    ".G.GG.G.",
    ".GGGGGG.",
    ".GWGWGG.",
    ".GGGGGG.",
    ".KKKKKK.",
    "........",
    "........",
]


class HnefataflGame(BaseGame):
    """Fetlar 11x11 Hnefatafl with side swapping before move 1, AI & LAN sync."""

    MAX_MOVES = 200

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self._crown_sprite = compile_matrix(CROWN_MATRIX, scale=2) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self.layout = GridLayout.centered(
            BOARD_N,
            BOARD_N,
            cell_size=27,
            right_panel_w=252,
            pad=12,
            mode="cells",
        )

        self.board: list[list[int]] = [[EMPTY] * BOARD_N for _ in range(BOARD_N)]
        self.attacker_player: int = 0
        self.turn: int = 0
        self.move_count: int = 0
        self.winner: int | None = None
        self.is_draw: bool = False
        self.last_move: dict[str, Any] | None = None

        self._selected: tuple[int, int] | None = None
        self._hover_cell: tuple[int, int] | None = None

        panel = self.layout.panel_rect()
        self.btn_swap = PixelButton(
            (panel.left + 14, panel.top + 178, panel.w - 28, 26),
            "SWAP SIDE",
            self._on_swap_sides,
            border=COIN_GOLD,
            hover_border=ELECTRIC_CYAN,
            font_size="xs",
        )
        self.btn_again = PixelButton(
            (panel.left + 14, panel.bottom - 40, panel.w - 28, 28),
            "PLAY AGAIN",
            self._on_play_again,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="sm",
        )
        self.reset()

    @property
    def defender_player(self) -> int:
        return 1 - self.attacker_player

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        self.board = [[EMPTY] * BOARD_N for _ in range(BOARD_N)]
        self.board[THRONE[0]][THRONE[1]] = KING
        for r, c in INIT_DEFENDERS:
            self.board[r][c] = DEFENDER
        for r, c in INIT_ATTACKERS:
            self.board[r][c] = ATTACKER
        self.attacker_player = 0
        self.turn = self.attacker_player
        self.move_count = 0
        self.winner = None
        self.is_draw = False
        self.last_move = None
        self._selected = None
        self.particles.clear()

    def _on_swap_sides(self) -> None:
        if self.move_count == 0 and not self.is_game_over():
            self.submit_action({"type": "swap_sides"})

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def is_game_over(self) -> bool:
        return self.winner is not None or self.is_draw

    def get_winner(self) -> int | None:
        return self.winner

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        return 1 if self.turn == 1 else None

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.is_game_over() and self.winner == 0:
            diff = self.session.difficulty.upper() if self.session else "BOT"
            score = max(100, 1000 - self.move_count * 10)
            return (score, f"HN({diff})")
        return None

    @staticmethod
    def _clone_board(board: list[list[int]]) -> list[list[int]]:
        return [list(row) for row in board]

    @staticmethod
    def _find_king(board: list[list[int]]) -> tuple[int, int] | None:
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                if board[r][c] == KING:
                    return (r, c)
        return None

    @staticmethod
    def _piece_belongs_to_side(piece: int, is_attacker: bool) -> bool:
        if is_attacker:
            return piece == ATTACKER
        return piece in (DEFENDER, KING)

    @staticmethod
    def legal_dests_for_piece(board: list[list[int]], r: int, c: int) -> list[tuple[int, int]]:
        piece = board[r][c]
        if piece == EMPTY:
            return []
        is_king = piece == KING
        dests: list[tuple[int, int]] = []
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            while 0 <= nr < BOARD_N and 0 <= nc < BOARD_N:
                if board[nr][nc] != EMPTY:
                    break
                if is_king or (nr, nc) not in RESTRICTED:
                    dests.append((nr, nc))
                # Non-king can pass THROUGH empty THRONE, so continue ray
                nr += dr
                nc += dc
        return dests

    @classmethod
    def get_all_legal_moves(cls, board: list[list[int]], is_attacker: bool) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        moves: list[tuple[tuple[int, int], tuple[int, int]]] = []
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                if cls._piece_belongs_to_side(board[r][c], is_attacker):
                    for dst in cls.legal_dests_for_piece(board, r, c):
                        moves.append(((r, c), dst))
        return moves

    @classmethod
    def _simulate_move(
        cls,
        board: list[list[int]],
        is_attacker: bool,
        src: tuple[int, int],
        dst: tuple[int, int],
    ) -> tuple[list[list[int]], list[tuple[int, int]], bool]:
        nb = cls._clone_board(board)
        piece = nb[src[0]][src[1]]
        nb[src[0]][src[1]] = EMPTY
        nb[dst[0]][dst[1]] = piece

        captured: list[tuple[int, int]] = []
        r, c = dst
        enemy_target = DEFENDER if is_attacker else ATTACKER

        for dr, dc in DIRS:
            ar, ac = r + dr, c + dc
            fr, fc = r + 2 * dr, c + 2 * dc
            if not (0 <= ar < BOARD_N and 0 <= ac < BOARD_N and 0 <= fr < BOARD_N and 0 <= fc < BOARD_N):
                continue
            if nb[ar][ac] != enemy_target:
                continue

            far_piece = nb[fr][fc]
            anvil = False
            if cls._piece_belongs_to_side(far_piece, is_attacker):
                anvil = True
            elif (fr, fc) in CORNERS:
                anvil = True
            elif (fr, fc) == THRONE:
                if far_piece == EMPTY:
                    anvil = True
                elif far_piece == KING and not is_attacker:
                    anvil = True

            if anvil:
                nb[ar][ac] = EMPTY
                captured.append((ar, ac))

        king_captured = False
        if is_attacker:
            kpos = cls._find_king(nb)
            if kpos is not None:
                kr, kc = kpos
                surrounded = True
                for dr, dc in DIRS:
                    nr, nc = kr + dr, kc + dc
                    if not (0 <= nr < BOARD_N and 0 <= nc < BOARD_N):
                        surrounded = False
                        break
                    if nb[nr][nc] != ATTACKER and (nr, nc) != THRONE:
                        surrounded = False
                        break
                if surrounded:
                    nb[kr][kc] = EMPTY
                    king_captured = True
                    captured.append((kr, kc))

        return nb, captured, king_captured

    @staticmethod
    def _parse_coord(raw: Any) -> tuple[int, int] | None:
        if not isinstance(raw, (list, tuple)) or len(raw) != 2:
            return None
        r, c = raw[0], raw[1]
        if not isinstance(r, int) or not isinstance(c, int):
            return None
        if 0 <= r < BOARD_N and 0 <= c < BOARD_N:
            return (r, c)
        return None

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"

        atype = action.get("type")
        if atype == "swap_sides":
            if self.move_count != 0:
                return False, "already_started"
            self.attacker_player = 1 - self.attacker_player
            self.turn = self.attacker_player
            self._selected = None
            self.play_sfx("flip")
            return True, ""

        if player_id != self.turn:
            return False, "not_your_turn"
        if atype != "move":
            return False, "invalid_action"

        src = self._parse_coord(action.get("src"))
        dst = self._parse_coord(action.get("dst"))
        if src is None or dst is None:
            return False, "invalid_coord"

        is_att = player_id == self.attacker_player
        if not self._piece_belongs_to_side(self.board[src[0]][src[1]], is_att):
            return False, "not_your_piece"
        if dst not in self.legal_dests_for_piece(self.board, src[0], src[1]):
            return False, "illegal_move"

        nb, captured, king_captured = self._simulate_move(self.board, is_att, src, dst)
        self.board = nb
        self.move_count += 1
        self._selected = None
        self.last_move = {
            "src": [src[0], src[1]],
            "dst": [dst[0], dst[1]],
            "captured": [[p[0], p[1]] for p in captured],
            "by": player_id,
        }
        self._trigger_move_fx(dst, captured, player_id)

        kpos = self._find_king(self.board)
        opp = 1 - player_id
        opp_is_att = opp == self.attacker_player

        if king_captured or kpos is None:
            self.winner = self.attacker_player
            self._trigger_end_fx()
        elif kpos in CORNERS:
            self.winner = self.defender_player
            self._trigger_end_fx()
        elif not self.get_all_legal_moves(self.board, opp_is_att):
            self.winner = player_id
            self._trigger_end_fx()
        elif self.move_count >= self.MAX_MOVES:
            self.is_draw = True
            self._trigger_end_fx()
        else:
            self.turn = opp

        return True, ""

    def _trigger_move_fx(self, dst: tuple[int, int], captured: list[tuple[int, int]], player_id: int) -> None:
        col = ARCADE_MAGENTA if player_id == self.attacker_player else ELECTRIC_CYAN
        dx, dy = self.layout.cell_center(dst[0], dst[1])
        self.particles.emit_sparkle(dx, dy, color=col)
        if captured:
            for cr, cc in captured:
                cx, cy = self.layout.cell_center(cr, cc)
                self.particles.emit_burst(cx, cy, colors=[DANGER_RED, COIN_GOLD, CRISP_WHITE], count=12, speed=75.0)
            self.shake.trigger(magnitude=3, duration=0.15)
            self.play_sfx("capture")
        else:
            self.play_sfx("move")

    def _trigger_end_fx(self) -> None:
        if self.is_draw:
            self.play_sfx("draw")
        elif self.winner is not None:
            col = ARCADE_MAGENTA if self.winner == self.attacker_player else COIN_GOLD
            cx, cy = self.layout.board_rect().center
            self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, CRISP_WHITE], count=28, speed=110.0)
            self.shake.trigger(magnitude=4, duration=0.22)
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board": [list(row) for row in self.board],
            "attacker_player": self.attacker_player,
            "turn": self.turn,
            "move_count": self.move_count,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "last_move": self.last_move,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_over = self.is_game_over()
        old_last = self.last_move

        self.board = [list(row) for row in state.get("board", [[EMPTY] * BOARD_N for _ in range(BOARD_N)])]
        self.attacker_player = int(state.get("attacker_player", 0))
        self.turn = int(state.get("turn", 0))
        self.move_count = int(state.get("move_count", 0))
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.last_move = state.get("last_move")
        self._selected = None

        if self.last_move and self.last_move != old_last:
            dst = (int(self.last_move["dst"][0]), int(self.last_move["dst"][1]))
            cap = [(int(p[0]), int(p[1])) for p in self.last_move.get("captured", [])]
            by = int(self.last_move.get("by", 0))
            self._trigger_move_fx(dst, cap, by)

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    @classmethod
    def _king_escape_rays(cls, board: list[list[int]], kr: int, kc: int) -> int:
        open_edges = 0
        for dr, dc in DIRS:
            nr, nc = kr + dr, kc + dc
            blocked = False
            while 0 <= nr < BOARD_N and 0 <= nc < BOARD_N:
                if board[nr][nc] != EMPTY:
                    blocked = True
                    break
                nr += dr
                nc += dc
            if not blocked:
                open_edges += 1
        return open_edges

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or self.turn != player_id:
            return None
        bot_is_att = player_id == self.attacker_player
        legal = self.get_all_legal_moves(self.board, bot_is_att)
        if not legal:
            return None

        # Immediate winning move check for both difficulties
        for src, dst in legal:
            if not bot_is_att and self.board[src[0]][src[1]] == KING and dst in CORNERS:
                return {"type": "move", "src": [src[0], src[1]], "dst": [dst[0], dst[1]]}
            if bot_is_att:
                _, _, kcap = self._simulate_move(self.board, True, src, dst)
                if kcap:
                    return {"type": "move", "src": [src[0], src[1]], "dst": [dst[0], dst[1]]}

        if difficulty == "easy":
            caps = []
            for src, dst in legal:
                _, cap, _ = self._simulate_move(self.board, bot_is_att, src, dst)
                if cap:
                    caps.append((src, dst))
            if caps and self._rng.random() < 0.70:
                mv = self._rng.choice(caps)
            else:
                mv = self._rng.choice(legal)
            return {"type": "move", "src": [mv[0][0], mv[0][1]], "dst": [mv[1][0], mv[1][1]]}

        # Hard: Shallow Alpha-Beta (depth 2) over top candidate moves
        root_state = (self._clone_board(self.board), bot_is_att)

        def order_moves(st: Any, _is_max: bool) -> list[tuple[tuple[int, int], tuple[int, int]]]:
            b, is_att = st
            kpos = self._find_king(b)
            mvs = self.get_all_legal_moves(b, is_att)
            scored: list[tuple[float, tuple[tuple[int, int], tuple[int, int]]]] = []
            for src, dst in mvs:
                sc = 0.0
                piece = b[src[0]][src[1]]
                _, cap, kcap = self._simulate_move(b, is_att, src, dst)
                if kcap or (piece == KING and dst in CORNERS):
                    sc += 5000.0
                sc += len(cap) * 40.0
                if piece == KING:
                    min_d = min(abs(dst[0] - cr) + abs(dst[1] - cc) for cr, cc in CORNERS)
                    sc += (20 - min_d) * 5.0
                elif is_att and kpos is not None:
                    d_king = abs(dst[0] - kpos[0]) + abs(dst[1] - kpos[1])
                    if d_king == 1:
                        sc += 28.0
                    elif d_king <= 3:
                        sc += 10.0
                    if dst[0] in (0, 1, 9, 10) or dst[1] in (0, 1, 9, 10):
                        sc += 6.0
                elif not is_att and kpos is not None:
                    if abs(dst[0] - kpos[0]) <= 2 and abs(dst[1] - kpos[1]) <= 2:
                        sc += 8.0
                scored.append((sc, (src, dst)))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [mv for _, mv in scored[:28]]

        def apply_st(st: Any, mv: tuple[tuple[int, int], tuple[int, int]], _is_max: bool) -> Any:
            b, is_att = st
            nb, _, _ = self._simulate_move(b, is_att, mv[0], mv[1])
            return (nb, not is_att)

        def is_term(st: Any) -> bool:
            b, _ = st
            kpos = self._find_king(b)
            return kpos is None or kpos in CORNERS

        def evaluate(st: Any) -> float:
            b, _ = st
            kpos = self._find_king(b)
            if kpos is None:
                return 10000.0 if bot_is_att else -10000.0
            if kpos in CORNERS:
                return -10000.0 if bot_is_att else 10000.0

            att_cnt = 0
            def_cnt = 0
            for r in range(BOARD_N):
                for c in range(BOARD_N):
                    if b[r][c] == ATTACKER:
                        att_cnt += 1
                    elif b[r][c] == DEFENDER:
                        def_cnt += 1

            kr, kc = kpos
            min_corner_dist = min(abs(kr - cr) + abs(kc - cc) for cr, cc in CORNERS)
            king_rays = self._king_escape_rays(b, kr, kc)
            adj_att = sum(
                1
                for dr, dc in DIRS
                if 0 <= kr + dr < BOARD_N
                and 0 <= kc + dc < BOARD_N
                and (b[kr + dr][kc + dc] == ATTACKER or (kr + dr, kc + dc) == THRONE)
            )

            # Defender-positive score
            def_score = (
                (def_cnt * 18.0 - att_cnt * 10.0)
                + (20 - min_corner_dist) * 4.5
                + king_rays * 14.0
                - adj_att * 16.0
            )
            return -def_score if bot_is_att else def_score

        best_mv, _ = alpha_beta_search(
            root_state,
            max_depth=2,
            is_maximizing=True,
            get_moves_fn=order_moves,
            apply_move_fn=apply_st,
            evaluate_fn=evaluate,
            is_terminal_fn=is_term,
            time_limit=0.25,
            noise=0.0,
            rng=self._rng,
        )
        if best_mv is None:
            best_mv = legal[0]
        return {"type": "move", "src": [best_mv[0][0], best_mv[0][1]], "dst": [best_mv[1][0], best_mv[1][1]]}

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return
        elif self.move_count == 0 and (self.session is None or self.session.mode in ("offline", "host")):
            if self.btn_swap.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_cell = self.layout.pos_to_cell(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = self.layout.pos_to_cell(event.pos)
            if cell is None:
                return
            if self.is_game_over() or self.turn != self.local_player_id:
                self.play_sfx("error")
                return

            r, c = cell
            local_is_att = self.local_player_id == self.attacker_player
            if self._piece_belongs_to_side(self.board[r][c], local_is_att):
                if self.legal_dests_for_piece(self.board, r, c):
                    self._selected = (r, c)
                    self.play_sfx("click")
                else:
                    self._selected = None
                    self.play_sfx("error")
                return

            if self._selected is not None and self.board[r][c] == EMPTY:
                dests = self.legal_dests_for_piece(self.board, self._selected[0], self._selected[1])
                if (r, c) in dests:
                    self.submit_action({
                        "type": "move",
                        "src": [self._selected[0], self._selected[1]],
                        "dst": [r, c],
                    })
                else:
                    self.play_sfx("error")
                return

            self.play_sfx("error")

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        sx, sy = self.shake.get_offset()
        brect = self.layout.board_rect()
        frame = pygame.Rect(brect.x - 6 + sx, brect.y - 6 + sy, brect.w + 12, brect.h + 12)
        draw_panel(surface, frame, fill=DEEP_CABINET, border=COIN_GOLD, accent=RETRO_WOOD)

        legal_dests = (
            set(self.legal_dests_for_piece(self.board, self._selected[0], self._selected[1]))
            if (self._selected is not None and not self.is_game_over() and self.turn == self.local_player_id)
            else set()
        )

        # Draw 11x11 cells
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                cr = self.layout.cell_rect(r, c).move(sx, sy)
                if (r, c) in CORNERS:
                    fill = dim_color(COIN_GOLD, 0.25)
                    border = COIN_GOLD
                elif (r, c) == THRONE:
                    fill = dim_color(RETRO_WOOD, 0.75)
                    border = COIN_GOLD
                else:
                    fill = DEEP_CABINET if (r + c) % 2 == 0 else ARCADE_VOID
                    border = CRT_SLATE

                pygame.draw.rect(surface, fill, cr)
                pygame.draw.rect(surface, border, cr, 1)

                # Viking rune X mark on Throne & Corners
                if (r, c) in RESTRICTED:
                    pygame.draw.line(surface, dim_color(COIN_GOLD, 0.7), (cr.left + 4, cr.top + 4), (cr.right - 5, cr.bottom - 5), 1)
                    pygame.draw.line(surface, dim_color(COIN_GOLD, 0.7), (cr.right - 5, cr.top + 4), (cr.left + 4, cr.bottom - 5), 1)

                if (r, c) in legal_dests:
                    dot_col = LASER_GREEN if self._hover_cell == (r, c) else dim_color(LASER_GREEN, 0.75)
                    pygame.draw.rect(surface, dot_col, cr.inflate(-4, -4), 1)
                    pygame.draw.circle(surface, LASER_GREEN, cr.center, 4)

        if self.last_move:
            lr, lc = self.last_move["dst"]
            lrect = self.layout.cell_rect(lr, lc).move(sx, sy)
            pygame.draw.rect(surface, COIN_GOLD, lrect, 1)

        # Pieces
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                p = self.board[r][c]
                if p == EMPTY:
                    continue
                cr = self.layout.cell_rect(r, c).move(sx, sy)
                cx, cy = cr.center
                if p == KING:
                    pygame.draw.circle(surface, INK_BLACK, (cx + 1, cy + 1), 10)
                    pygame.draw.circle(surface, COIN_GOLD, (cx, cy), 10)
                    pygame.draw.circle(surface, CRISP_WHITE, (cx, cy), 10, 1)
                    if self._crown_sprite is not None:
                        s_rect = self._crown_sprite.get_rect(center=(cx, cy))
                        surface.blit(self._crown_sprite, s_rect)
                elif p == DEFENDER:
                    pygame.draw.circle(surface, INK_BLACK, (cx + 1, cy + 1), 9)
                    pygame.draw.circle(surface, dim_color(ELECTRIC_CYAN, 0.55), (cx, cy), 9)
                    pygame.draw.circle(surface, ELECTRIC_CYAN, (cx, cy), 7)
                    pygame.draw.circle(surface, CRISP_WHITE, (cx - 2, cy - 2), 2)
                else:
                    pygame.draw.circle(surface, INK_BLACK, (cx + 1, cy + 1), 9)
                    pygame.draw.circle(surface, dim_color(ARCADE_MAGENTA, 0.55), (cx, cy), 9)
                    pygame.draw.circle(surface, ARCADE_MAGENTA, (cx, cy), 7)
                    pygame.draw.circle(surface, PARCHMENT, (cx - 2, cy - 2), 2)

                if self._selected == (r, c):
                    pygame.draw.rect(surface, COIN_GOLD, cr.inflate(-2, -2), 2)
                elif self._hover_cell == (r, c) and not self.is_game_over() and self.turn == self.local_player_id:
                    if self._piece_belongs_to_side(p, self.local_player_id == self.attacker_player):
                        pygame.draw.rect(surface, CRISP_WHITE, cr.inflate(-2, -2), 1)

        # Right Panel
        if self.app is not None:
            t = self.app.i18n.t
            panel = self.layout.panel_rect()
            draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=COIN_GOLD)

            if self.is_game_over():
                if self.is_draw:
                    status, st_col = t("common.draw"), COIN_GOLD
                else:
                    status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                    st_col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
            elif self.turn == self.local_player_id:
                status, st_col = t("common.your_turn"), ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status, st_col = t("common.bot_thinking"), ARCADE_MAGENTA
            else:
                status, st_col = t("common.wait_turn"), ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (panel.centerx, panel.top + 22), size="lg", color=st_col, bold=True, align="center")

            att_cnt = sum(1 for r in range(BOARD_N) for c in range(BOARD_N) if self.board[r][c] == ATTACKER)
            def_cnt = sum(1 for r in range(BOARD_N) for c in range(BOARD_N) if self.board[r][c] in (DEFENDER, KING))

            att_lbl = t("hn.attackers")
            def_lbl = t("hn.defenders")
            att_who = t("common.you") if self.attacker_player == self.local_player_id else (self.session.opponent_name() if self.session else "P2")
            def_who = t("common.you") if self.defender_player == self.local_player_id else (self.session.opponent_name() if self.session else "P2")

            b_att = pygame.Rect(panel.left + 12, panel.top + 48, panel.w - 24, 48)
            b_def = pygame.Rect(panel.left + 12, panel.top + 104, panel.w - 24, 48)
            draw_panel(surface, b_att, fill=ARCADE_VOID, border=ARCADE_MAGENTA if self.turn == self.attacker_player and not self.is_game_over() else CRT_SLATE, shadow=False)
            draw_panel(surface, b_def, fill=ARCADE_VOID, border=ELECTRIC_CYAN if self.turn == self.defender_player and not self.is_game_over() else CRT_SLATE, shadow=False)

            self.app.fonts.draw_text(surface, f"{att_lbl} ({att_who})", (b_att.left + 8, b_att.top + 13), size="xs", color=ARCADE_MAGENTA, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, f"{att_cnt}/24", (b_att.right - 8, b_att.top + 34), size="sm", color=COIN_GOLD, bold=True, align="midright")

            self.app.fonts.draw_text(surface, f"{def_lbl} ({def_who})", (b_def.left + 8, b_def.top + 13), size="xs", color=ELECTRIC_CYAN, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, f"{def_cnt}/13", (b_def.right - 8, b_def.top + 34), size="sm", color=COIN_GOLD, bold=True, align="midright")

            if self.move_count == 0 and not self.is_game_over() and (self.session is None or self.session.mode in ("offline", "host")):
                self.btn_swap.draw(surface, self.app.fonts, label_override=t("hn.swap_side"))
            else:
                hint = t("hn.hint_att") if self.turn == self.attacker_player else t("hn.hint_def")
                lines = self.app.fonts.wrap_text(hint, panel.w - 28, size="xs")
                ly = panel.top + 178
                for line in lines[:3]:
                    self.app.fonts.draw_text(surface, line, (panel.centerx, ly), size="xs", color=CRISP_WHITE, align="center")
                    ly += 15

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
