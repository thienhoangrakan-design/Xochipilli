"""Cờ Gánh — Traditional Vietnamese 5x5 Alquerque flanking & surrounding board game."""

from __future__ import annotations

import math
import random
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.grid_engine import (
    GridLayout,
    all_connected_components,
    alpha_beta_search,
    group_liberties,
)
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
    NEON_ORANGE,
    PARCHMENT,
    RETRO_WOOD,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

BOARD_N = 5
ALL_NODES: tuple[tuple[int, int], ...] = tuple((r, c) for r in range(BOARD_N) for c in range(BOARD_N))

P0_INIT: tuple[tuple[int, int], ...] = (
    (4, 0), (4, 1), (4, 2), (4, 3), (4, 4), (3, 0), (3, 4), (2, 4),
)
P1_INIT: tuple[tuple[int, int], ...] = (
    (0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 0), (1, 4), (2, 0),
)


def _build_alquerque_graph() -> tuple[
    dict[tuple[int, int], tuple[tuple[int, int], ...]],
    dict[tuple[int, int], tuple[tuple[tuple[int, int], tuple[int, int]], ...]],
    list[tuple[tuple[int, int], tuple[int, int]]],
]:
    adj: dict[tuple[int, int], tuple[tuple[int, int], ...]] = {}
    axes: dict[tuple[int, int], tuple[tuple[tuple[int, int], tuple[int, int]], ...]] = {}
    edges_set: set[tuple[tuple[int, int], tuple[int, int]]] = set()

    for r in range(BOARD_N):
        for c in range(BOARD_N):
            dirs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
            if (r + c) % 2 == 0:
                dirs.extend([(-1, -1), (-1, 1), (1, -1), (1, 1)])
            nbs = []
            for dr, dc in dirs:
                nr, nc = r + dr, c + dc
                if 0 <= nr < BOARD_N and 0 <= nc < BOARD_N:
                    nbs.append((nr, nc))
                    a, b = (r, c), (nr, nc)
                    if a < b:
                        edges_set.add((a, b))
                    else:
                        edges_set.add((b, a))
            adj[(r, c)] = tuple(nbs)

            ax_dirs = [(0, 1), (1, 0)]
            if (r + c) % 2 == 0:
                ax_dirs.extend([(1, 1), (1, -1)])
            node_axes = []
            for dr, dc in ax_dirs:
                p1 = (r - dr, c - dc)
                p2 = (r + dr, c + dc)
                if 0 <= p1[0] < BOARD_N and 0 <= p1[1] < BOARD_N and 0 <= p2[0] < BOARD_N and 0 <= p2[1] < BOARD_N:
                    node_axes.append((p1, p2))
            axes[(r, c)] = tuple(node_axes)

    return adj, axes, sorted(edges_set)


ADJACENCY, AXES_AT, BOARD_EDGES = _build_alquerque_graph()


class CoGanhGame(BaseGame):
    """Vietnamese 5x5 Cờ Gánh with Gánh, Vây (Surround), Open Trap (Luật Mở) & Alpha-Beta AI."""

    MAX_NO_CAPTURE_PLIES = 80

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self.layout = GridLayout.centered(
            BOARD_N,
            BOARD_N,
            cell_size=56,
            right_panel_w=252,
            pad=12,
            mode="intersections",
        )

        self.board: list[list[int | None]] = [[None] * BOARD_N for _ in range(BOARD_N)]
        self.turn: int = 0
        self.forced_open_pos: tuple[int, int] | None = None
        self.winner: int | None = None
        self.is_draw: bool = False
        self.no_capture_plies: int = 0
        self.last_move: dict[str, Any] | None = None

        self._selected: tuple[int, int] | None = None
        self._hover_node: tuple[int, int] | None = None
        self._anim_t: float = 0.0

        panel = self.layout.panel_rect()
        self.btn_again = PixelButton(
            (panel.left + 16, panel.bottom - 40, panel.w - 32, 28),
            "PLAY AGAIN",
            self._on_play_again,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="sm",
        )
        self.reset()

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        self.board = [[None] * BOARD_N for _ in range(BOARD_N)]
        for r, c in P0_INIT:
            self.board[r][c] = 0
        for r, c in P1_INIT:
            self.board[r][c] = 1
        self.turn = 0
        self.forced_open_pos = None
        self.winner = None
        self.is_draw = False
        self.no_capture_plies = 0
        self.last_move = None
        self._selected = None
        self.particles.clear()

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
            return (self._count_pieces(self.board, 0) * 10, f"CG({diff})")
        return None

    @staticmethod
    def _clone_board(board: list[list[int | None]]) -> list[list[int | None]]:
        return [list(row) for row in board]

    @staticmethod
    def _count_pieces(board: list[list[int | None]], pid: int) -> int:
        return sum(1 for r in range(BOARD_N) for c in range(BOARD_N) if board[r][c] == pid)

    @staticmethod
    def _has_any_raw_move(board: list[list[int | None]], pid: int) -> bool:
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                if board[r][c] == pid:
                    for nr, nc in ADJACENCY[(r, c)]:
                        if board[nr][nc] is None:
                            return True
        return False

    @classmethod
    def _simulate_move(
        cls,
        board: list[list[int | None]],
        pid: int,
        src: tuple[int, int],
        dst: tuple[int, int],
    ) -> tuple[list[list[int | None]], list[tuple[int, int]], list[tuple[int, int]]]:
        nb = cls._clone_board(board)
        opp = 1 - pid
        nb[src[0]][src[1]] = None
        nb[dst[0]][dst[1]] = pid

        ganh_flipped: list[tuple[int, int]] = []
        for p1, p2 in AXES_AT[dst]:
            if nb[p1[0]][p1[1]] == opp and nb[p2[0]][p2[1]] == opp:
                if nb[p1[0]][p1[1]] != pid:
                    nb[p1[0]][p1[1]] = pid
                    ganh_flipped.append(p1)
                if nb[p2[0]][p2[1]] != pid:
                    nb[p2[0]][p2[1]] = pid
                    ganh_flipped.append(p2)

        vay_flipped: list[tuple[int, int]] = []
        opp_groups = all_connected_components(
            ALL_NODES,
            lambda n: ADJACENCY[n],
            lambda n: nb[n[0]][n[1]] == opp,
        )
        for comp in opp_groups:
            libs = group_liberties(
                comp,
                lambda n: ADJACENCY[n],
                lambda n: nb[n[0]][n[1]] is None,
            )
            if not libs:
                for cr, cc in comp:
                    nb[cr][cc] = pid
                    vay_flipped.append((cr, cc))

        return nb, ganh_flipped, vay_flipped

    @classmethod
    def _detect_open_trap(
        cls,
        board: list[list[int | None]],
        mover: int,
        vacated: tuple[int, int],
    ) -> tuple[int, int] | None:
        """Check if vacating `vacated` without capture opens a mandatory Gánh trap for opponent."""
        if board[vacated[0]][vacated[1]] is not None:
            return None
        opp = 1 - mover
        opp_adj = any(board[nr][nc] == opp for nr, nc in ADJACENCY[vacated])
        if not opp_adj:
            return None
        for p1, p2 in AXES_AT[vacated]:
            if board[p1[0]][p1[1]] == mover and board[p2[0]][p2[1]] == mover:
                return vacated
        return None

    @classmethod
    def get_legal_moves_for(
        cls,
        board: list[list[int | None]],
        pid: int,
        forced_open_pos: tuple[int, int] | None,
    ) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        """Return legal (src, dst) moves respecting Luật Mở (unless a non-trap move wins immediately)."""
        raw_moves: list[tuple[tuple[int, int], tuple[int, int]]] = []
        for r in range(BOARD_N):
            for c in range(BOARD_N):
                if board[r][c] == pid:
                    for nr, nc in ADJACENCY[(r, c)]:
                        if board[nr][nc] is None:
                            raw_moves.append(((r, c), (nr, nc)))
        if forced_open_pos is None:
            return raw_moves

        opp = 1 - pid
        trap_moves = [mv for mv in raw_moves if mv[1] == forced_open_pos]
        if not trap_moves:
            return raw_moves

        # Exception: any move that immediately wins the game is also allowed
        allowed = list(trap_moves)
        for mv in raw_moves:
            if mv in trap_moves:
                continue
            nb, _, _ = cls._simulate_move(board, pid, mv[0], mv[1])
            if cls._count_pieces(nb, opp) == 0 or not cls._has_any_raw_move(nb, opp):
                allowed.append(mv)
        return allowed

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
        if player_id != self.turn:
            return False, "not_your_turn"
        if action.get("type") != "move":
            return False, "invalid_action"

        src = self._parse_coord(action.get("src"))
        dst = self._parse_coord(action.get("dst"))
        if src is None or dst is None:
            return False, "invalid_coord"
        if self.board[src[0]][src[1]] != player_id:
            return False, "not_your_piece"
        if dst not in ADJACENCY[src]:
            return False, "not_adjacent"
        if self.board[dst[0]][dst[1]] is not None:
            return False, "dest_occupied"

        legal = self.get_legal_moves_for(self.board, player_id, self.forced_open_pos)
        if (src, dst) not in legal:
            return False, "must_ganh_open"

        nb, ganh_flips, vay_flips = self._simulate_move(self.board, player_id, src, dst)
        self.board = nb
        all_flips = ganh_flips + [p for p in vay_flips if p not in ganh_flips]
        opp = 1 - player_id

        if all_flips:
            self.no_capture_plies = 0
            self.forced_open_pos = None
        else:
            self.no_capture_plies += 1
            self.forced_open_pos = self._detect_open_trap(self.board, player_id, src)

        self.last_move = {
            "src": [src[0], src[1]],
            "dst": [dst[0], dst[1]],
            "flips": [[p[0], p[1]] for p in all_flips],
            "by": player_id,
        }
        self._selected = None
        self._trigger_move_fx(dst, all_flips, player_id)

        opp_count = self._count_pieces(self.board, opp)
        if opp_count == 0 or not self._has_any_raw_move(self.board, opp):
            self.winner = player_id
            self._trigger_end_fx()
        elif self.no_capture_plies >= self.MAX_NO_CAPTURE_PLIES:
            self.is_draw = True
            self._trigger_end_fx()
        else:
            self.turn = opp

        return True, ""

    def _trigger_move_fx(
        self,
        dst: tuple[int, int],
        flips: list[tuple[int, int]],
        player_id: int,
    ) -> None:
        col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
        dx, dy = self.layout.node_pos(dst[0], dst[1])
        self.particles.emit_sparkle(dx, dy, color=col)
        if flips:
            for fr, fc in flips:
                fx, fy = self.layout.node_pos(fr, fc)
                self.particles.emit_burst(fx, fy, colors=[col, COIN_GOLD, CRISP_WHITE], count=12, speed=72.0)
            self.shake.trigger(magnitude=2, duration=0.14)
            self.play_sfx("capture")
        else:
            self.play_sfx("move")

    def _trigger_end_fx(self) -> None:
        if self.is_draw:
            self.play_sfx("draw")
        elif self.winner is not None:
            col = ELECTRIC_CYAN if self.winner == 0 else ARCADE_MAGENTA
            cx, cy = self.layout.board_rect().center
            self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, CRISP_WHITE], count=28, speed=110.0)
            self.shake.trigger(magnitude=4, duration=0.22)
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board": [list(row) for row in self.board],
            "turn": self.turn,
            "forced_open_pos": list(self.forced_open_pos) if self.forced_open_pos is not None else None,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "no_capture_plies": self.no_capture_plies,
            "last_move": self.last_move,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_over = self.is_game_over()
        old_last = self.last_move

        self.board = [list(row) for row in state.get("board", [[None] * BOARD_N for _ in range(BOARD_N)])]
        self.turn = int(state.get("turn", 0))
        fpos = state.get("forced_open_pos")
        self.forced_open_pos = (int(fpos[0]), int(fpos[1])) if isinstance(fpos, list) and len(fpos) == 2 else None
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.no_capture_plies = int(state.get("no_capture_plies", 0))
        self.last_move = state.get("last_move")
        self._selected = None

        if self.last_move and self.last_move != old_last:
            dst = (int(self.last_move["dst"][0]), int(self.last_move["dst"][1]))
            flips = [(int(p[0]), int(p[1])) for p in self.last_move.get("flips", [])]
            by = int(self.last_move.get("by", 0))
            self._trigger_move_fx(dst, flips, by)

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or self.turn != player_id:
            return None
        legal = self.get_legal_moves_for(self.board, player_id, self.forced_open_pos)
        if not legal:
            return None

        if difficulty == "easy":
            capturing: list[tuple[tuple[int, int], tuple[int, int]]] = []
            for mv in legal:
                _, g, v = self._simulate_move(self.board, player_id, mv[0], mv[1])
                if g or v:
                    capturing.append(mv)
            if capturing and self._rng.random() < 0.65:
                mv = self._rng.choice(capturing)
            else:
                mv = self._rng.choice(legal)
            return {"type": "move", "src": [mv[0][0], mv[0][1]], "dst": [mv[1][0], mv[1][1]]}

        # Hard: Alpha-Beta depth 3
        opp = 1 - player_id
        root_state = (self._clone_board(self.board), player_id, self.forced_open_pos)

        def order_moves(st: Any, _is_max: bool) -> list[tuple[tuple[int, int], tuple[int, int]]]:
            b, cur, fpos = st
            mvs = self.get_legal_moves_for(b, cur, fpos)
            scored: list[tuple[int, tuple[tuple[int, int], tuple[int, int]]]] = []
            for mv in mvs:
                _, g, v = self._simulate_move(b, cur, mv[0], mv[1])
                sc = len(g) * 10 + len(v) * 12 + (3 if (mv[1][0] + mv[1][1]) % 2 == 0 else 0)
                scored.append((sc, mv))
            scored.sort(key=lambda x: x[0], reverse=True)
            return [mv for _, mv in scored]

        def apply_st(st: Any, mv: tuple[tuple[int, int], tuple[int, int]], _is_max: bool) -> Any:
            b, cur, _ = st
            nb, g, v = self._simulate_move(b, cur, mv[0], mv[1])
            next_fpos = None if (g or v) else self._detect_open_trap(nb, cur, mv[0])
            return (nb, 1 - cur, next_fpos)

        def is_term(st: Any) -> bool:
            b, cur, _ = st
            return (
                self._count_pieces(b, 0) == 0
                or self._count_pieces(b, 1) == 0
                or not self._has_any_raw_move(b, cur)
            )

        def evaluate(st: Any) -> float:
            b, cur, _ = st
            my_c = self._count_pieces(b, player_id)
            op_c = self._count_pieces(b, opp)
            if op_c == 0 or (cur == opp and not self._has_any_raw_move(b, opp)):
                return 10000.0
            if my_c == 0 or (cur == player_id and not self._has_any_raw_move(b, player_id)):
                return -10000.0

            score = (my_c - op_c) * 22.0
            my_mob = 0
            op_mob = 0
            for r in range(BOARD_N):
                for c in range(BOARD_N):
                    val = b[r][c]
                    if val is None:
                        # Potential immediate ganh threat
                        for p1, p2 in AXES_AT[(r, c)]:
                            v1, v2 = b[p1[0]][p1[1]], b[p2[0]][p2[1]]
                            if v1 == player_id and v2 == player_id:
                                if any(b[nr][nc] == opp for nr, nc in ADJACENCY[(r, c)]):
                                    score -= 3.5
                            elif v1 == opp and v2 == opp:
                                if any(b[nr][nc] == player_id for nr, nc in ADJACENCY[(r, c)]):
                                    score += 3.5
                        continue

                    pos_bonus = 4.0 if (r, c) == (2, 2) else (1.8 if (r + c) % 2 == 0 else 0.4)
                    mob = sum(1 for nr, nc in ADJACENCY[(r, c)] if b[nr][nc] is None)
                    if val == player_id:
                        score += pos_bonus
                        my_mob += mob
                    else:
                        score -= pos_bonus
                        op_mob += mob

            return score + (my_mob - op_mob) * 0.5

        best_mv, _ = alpha_beta_search(
            root_state,
            max_depth=3,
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

    def _legal_dests_from(self, src: tuple[int, int]) -> set[tuple[int, int]]:
        legal = self.get_legal_moves_for(self.board, self.local_player_id, self.forced_open_pos)
        return {dst for s, dst in legal if s == src}

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_node = self.layout.pos_to_node(event.pos, max_radius=18)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            node = self.layout.pos_to_node(event.pos, max_radius=18)
            if node is None:
                return
            if self.is_game_over() or self.turn != self.local_player_id:
                self.play_sfx("error")
                return

            val = self.board[node[0]][node[1]]
            if val == self.local_player_id:
                legal = self.get_legal_moves_for(self.board, self.local_player_id, self.forced_open_pos)
                if any(s == node for s, _ in legal):
                    self._selected = node
                    self.play_sfx("click")
                else:
                    self._selected = None
                    self.play_sfx("error")
                return

            if self._selected is not None and val is None:
                legal_dsts = self._legal_dests_from(self._selected)
                if node in legal_dsts:
                    self.submit_action({
                        "type": "move",
                        "src": [self._selected[0], self._selected[1]],
                        "dst": [node[0], node[1]],
                    })
                else:
                    self.play_sfx("error")
                return

            self.play_sfx("error")

    def update(self, dt: float) -> None:
        self._anim_t += dt
        self.particles.update(dt)
        self.shake.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        sx, sy = self.shake.get_offset()
        brect = self.layout.board_rect()
        frame = pygame.Rect(brect.x - 24 + sx, brect.y - 24 + sy, brect.w + 48, brect.h + 48)
        draw_panel(surface, frame, fill=DEEP_CABINET, border=RETRO_WOOD, accent=COIN_GOLD)

        inner_pad = pygame.Rect(brect.x - 14 + sx, brect.y - 14 + sy, brect.w + 28, brect.h + 28)
        pygame.draw.rect(surface, ARCADE_VOID, inner_pad)
        pygame.draw.rect(surface, CRT_SLATE, inner_pad, 1)

        # Edges
        for (r1, c1), (r2, c2) in BOARD_EDGES:
            p1 = self.layout.node_pos(r1, c1)
            p2 = self.layout.node_pos(r2, c2)
            is_diag = (r1 != r2) and (c1 != c2)
            col = dim_color(PARCHMENT, 0.52) if is_diag else dim_color(PARCHMENT, 0.78)
            pygame.draw.line(surface, col, (p1[0] + sx, p1[1] + sy), (p2[0] + sx, p2[1] + sy), 2)

        # Last move highlight
        if self.last_move:
            ms = self.layout.node_pos(self.last_move["src"][0], self.last_move["src"][1])
            md = self.layout.node_pos(self.last_move["dst"][0], self.last_move["dst"][1])
            pygame.draw.circle(surface, dim_color(COIN_GOLD, 0.45), (ms[0] + sx, ms[1] + sy), 6, 1)
            pygame.draw.circle(surface, COIN_GOLD, (md[0] + sx, md[1] + sy), 17, 1)

        legal_dsts = (
            self._legal_dests_from(self._selected)
            if (self._selected is not None and not self.is_game_over() and self.turn == self.local_player_id)
            else set()
        )

        # Nodes & Stones
        pulse = 0.5 + 0.5 * math.sin(self._anim_t * 6.5)
        for r, c in ALL_NODES:
            nx, ny = self.layout.node_pos(r, c)
            nx += sx
            ny += sy
            is_even = (r + c) % 2 == 0
            pygame.draw.circle(surface, PARCHMENT if is_even else CRT_SLATE, (nx, ny), 3)

            # Forced open trap warning halo
            if self.forced_open_pos == (r, c) and not self.is_game_over():
                rad = int(14 + 3 * pulse)
                pygame.draw.circle(surface, NEON_ORANGE, (nx, ny), rad, 2)
                pygame.draw.circle(surface, COIN_GOLD, (nx, ny), 7, 2)

            if (r, c) in legal_dsts:
                col = LASER_GREEN if self._hover_node == (r, c) else dim_color(LASER_GREEN, 0.75)
                pygame.draw.circle(surface, col, (nx, ny), 9, 2)
                pygame.draw.circle(surface, LASER_GREEN, (nx, ny), 4)

            val = self.board[r][c]
            if val is not None:
                stone_col = ELECTRIC_CYAN if val == 0 else ARCADE_MAGENTA
                pygame.draw.circle(surface, INK_BLACK, (nx + 1, ny + 2), 14)
                pygame.draw.circle(surface, dim_color(stone_col, 0.55), (nx, ny), 14)
                pygame.draw.circle(surface, stone_col, (nx, ny), 11)
                pygame.draw.circle(surface, CRISP_WHITE, (nx - 3, ny - 3), 3)

                if self._selected == (r, c):
                    pygame.draw.circle(surface, COIN_GOLD, (nx, ny), 16, 2)
                elif self._hover_node == (r, c) and val == self.local_player_id and self.turn == self.local_player_id and not self.is_game_over():
                    pygame.draw.circle(surface, CRISP_WHITE, (nx, ny), 15, 1)

        # Right Info Panel
        if self.app is not None:
            t = self.app.i18n.t
            panel = self.layout.panel_rect()
            draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=COIN_GOLD)

            if self.is_game_over():
                if self.is_draw:
                    status = t("common.draw")
                    st_col = COIN_GOLD
                else:
                    status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                    st_col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
            elif self.turn == self.local_player_id:
                status = t("common.your_turn")
                st_col = ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status = t("common.bot_thinking")
                st_col = ARCADE_MAGENTA
            else:
                status = t("common.wait_turn")
                st_col = ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (panel.centerx, panel.top + 24), size="lg", color=st_col, bold=True, align="center")

            p0_cnt = self._count_pieces(self.board, 0)
            p1_cnt = self._count_pieces(self.board, 1)

            p1_lbl = f"P1 • {t('common.you')}" if self.local_player_id == 0 else "P1"
            opp_name = self.session.opponent_name() if self.session else "P2"
            p2_lbl = f"P2 • {t('common.you')}" if self.local_player_id == 1 else opp_name

            b0 = pygame.Rect(panel.left + 14, panel.top + 52, panel.w - 28, 36)
            b1 = pygame.Rect(panel.left + 14, panel.top + 96, panel.w - 28, 36)
            draw_panel(surface, b0, fill=ARCADE_VOID, border=ELECTRIC_CYAN if self.turn == 0 and not self.is_game_over() else CRT_SLATE, shadow=False)
            draw_panel(surface, b1, fill=ARCADE_VOID, border=ARCADE_MAGENTA if self.turn == 1 and not self.is_game_over() else CRT_SLATE, shadow=False)

            self.app.fonts.draw_text(surface, p1_lbl, (b0.left + 10, b0.centery), size="sm", color=ELECTRIC_CYAN, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, f"{p0_cnt}/16", (b0.right - 10, b0.centery), size="md", color=COIN_GOLD, bold=True, align="midright")

            self.app.fonts.draw_text(surface, p2_lbl, (b1.left + 10, b1.centery), size="sm", color=ARCADE_MAGENTA, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, f"{p1_cnt}/16", (b1.right - 10, b1.centery), size="md", color=COIN_GOLD, bold=True, align="midright")

            # Trap indicator or hint
            info_rect = pygame.Rect(panel.left + 14, panel.top + 148, panel.w - 28, 92)
            draw_panel(
                surface,
                info_rect,
                fill=ARCADE_VOID,
                border=NEON_ORANGE if self.forced_open_pos is not None and not self.is_game_over() else CRT_SLATE,
                shadow=False,
            )
            if self.forced_open_pos is not None and not self.is_game_over():
                msg = t("cg.open_trap_active", r=self.forced_open_pos[0] + 1, c=self.forced_open_pos[1] + 1)
                col = COIN_GOLD
            else:
                msg = t("cg.hint_select") if self._selected is None else t("cg.hint_move")
                col = CRISP_WHITE
            lines = self.app.fonts.wrap_text(msg, info_rect.w - 16, size="xs")
            ly = info_rect.top + 14
            for line in lines[:4]:
                self.app.fonts.draw_text(surface, line, (info_rect.centerx, ly), size="xs", color=col, align="center")
                ly += 15

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
