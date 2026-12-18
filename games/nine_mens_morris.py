"""Nine Men's Morris — Classic 24-node Mill strategy with Placing, Moving & Flying phases."""

from __future__ import annotations

import math
import random
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.grid_engine import GraphLayout, alpha_beta_search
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
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

# Normalized [0..1] coordinates for 24 intersections (3 concentric rings: 0..7, 8..15, 16..23)
NODE_POINTS: dict[int, tuple[float, float]] = {
    # Outer ring
    0: (0.0, 0.0),
    1: (0.5, 0.0),
    2: (1.0, 0.0),
    3: (1.0, 0.5),
    4: (1.0, 1.0),
    5: (0.5, 1.0),
    6: (0.0, 1.0),
    7: (0.0, 0.5),
    # Middle ring
    8: (1 / 6, 1 / 6),
    9: (0.5, 1 / 6),
    10: (5 / 6, 1 / 6),
    11: (5 / 6, 0.5),
    12: (5 / 6, 5 / 6),
    13: (0.5, 5 / 6),
    14: (1 / 6, 5 / 6),
    15: (1 / 6, 0.5),
    # Inner ring
    16: (2 / 6, 2 / 6),
    17: (0.5, 2 / 6),
    18: (4 / 6, 2 / 6),
    19: (4 / 6, 0.5),
    20: (4 / 6, 4 / 6),
    21: (0.5, 4 / 6),
    22: (2 / 6, 4 / 6),
    23: (2 / 6, 0.5),
}

MILLS: tuple[tuple[int, int, int], ...] = (
    # Outer
    (0, 1, 2), (2, 3, 4), (4, 5, 6), (6, 7, 0),
    # Middle
    (8, 9, 10), (10, 11, 12), (12, 13, 14), (14, 15, 8),
    # Inner
    (16, 17, 18), (18, 19, 20), (20, 21, 22), (22, 23, 16),
    # Radial spokes
    (1, 9, 17), (3, 11, 19), (5, 13, 21), (7, 15, 23),
)


def _build_morris_graph() -> tuple[
    dict[int, tuple[int, ...]],
    dict[int, tuple[tuple[int, int, int], ...]],
    list[tuple[int, int]],
]:
    adj: dict[int, set[int]] = {i: set() for i in range(24)}
    edges: set[tuple[int, int]] = set()
    for ring_base in (0, 8, 16):
        for k in range(8):
            a = ring_base + k
            b = ring_base + ((k + 1) % 8)
            adj[a].add(b)
            adj[b].add(a)
            edges.add((min(a, b), max(a, b)))
    for spoke in ((1, 9, 17), (3, 11, 19), (5, 13, 21), (7, 15, 23)):
        for a, b in ((spoke[0], spoke[1]), (spoke[1], spoke[2])):
            adj[a].add(b)
            adj[b].add(a)
            edges.add((min(a, b), max(a, b)))

    mills_by_node: dict[int, list[tuple[int, int, int]]] = {i: [] for i in range(24)}
    for m in MILLS:
        for n in m:
            mills_by_node[n].append(m)

    return (
        {k: tuple(sorted(v)) for k, v in adj.items()},
        {k: tuple(v) for k, v in mills_by_node.items()},
        sorted(edges),
    )


ADJACENCY, MILLS_BY_NODE, BOARD_EDGES = _build_morris_graph()


class NineMensMorrisGame(BaseGame):
    """Nine Men's Morris (24 nodes, 9 pieces/side, Mill captures, 3-piece Flying)."""

    MAX_NO_CAPTURE_PLIES = 80

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self.layout = GraphLayout(NODE_POINTS, right_panel_w=252, pad=12, inner_pad=24)

        self.board: list[int | None] = [None] * 24
        self.in_hand: list[int] = [9, 9]
        self.turn: int = 0
        self.must_remove: bool = False
        self.winner: int | None = None
        self.is_draw: bool = False
        self.no_capture_plies: int = 0
        self.last_event: dict[str, Any] | None = None

        self._selected: int | None = None
        self._hover_node: int | None = None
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
        self.board = [None] * 24
        self.in_hand = [9, 9]
        self.turn = 0
        self.must_remove = False
        self.winner = None
        self.is_draw = False
        self.no_capture_plies = 0
        self.last_event = None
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
            return (self._on_board(self.board, 0) * 100, f"NMM({diff})")
        return None

    @staticmethod
    def _on_board(board: list[int | None], pid: int) -> int:
        return sum(1 for v in board if v == pid)

    @classmethod
    def player_phase(cls, board: list[int | None], in_hand: list[int], pid: int) -> str:
        if in_hand[pid] > 0:
            return "placing"
        if cls._on_board(board, pid) == 3:
            return "flying"
        return "moving"

    @staticmethod
    def forms_mill(board: list[int | None], node: int, pid: int) -> bool:
        for a, b, c in MILLS_BY_NODE[node]:
            if board[a] == pid and board[b] == pid and board[c] == pid:
                return True
        return False

    @classmethod
    def removable_nodes(cls, board: list[int | None], opp: int) -> list[int]:
        opp_nodes = [i for i, v in enumerate(board) if v == opp]
        non_mill = [i for i in opp_nodes if not cls.forms_mill(board, i, opp)]
        return non_mill if non_mill else opp_nodes

    @classmethod
    def legal_move_dests(cls, board: list[int | None], in_hand: list[int], pid: int, src: int) -> list[int]:
        if in_hand[pid] > 0 or board[src] != pid:
            return []
        if cls._on_board(board, pid) == 3:
            return [i for i in range(24) if board[i] is None]
        return [nb for nb in ADJACENCY[src] if board[nb] is None]

    @classmethod
    def has_any_legal_move(cls, board: list[int | None], in_hand: list[int], pid: int) -> bool:
        if in_hand[pid] > 0:
            return any(v is None for v in board)
        if cls._on_board(board, pid) == 3:
            return any(v is None for v in board)
        for i, v in enumerate(board):
            if v == pid:
                if any(board[nb] is None for nb in ADJACENCY[i]):
                    return True
        return False

    def _finish_turn(self, mover: int) -> None:
        opp = 1 - mover
        self.must_remove = False
        self._selected = None

        if self.in_hand[opp] == 0:
            if self._on_board(self.board, opp) < 3 or not self.has_any_legal_move(self.board, self.in_hand, opp):
                self.winner = mover
                self._trigger_end_fx()
                return

        if self.no_capture_plies >= self.MAX_NO_CAPTURE_PLIES:
            self.is_draw = True
            self._trigger_end_fx()
            return

        self.turn = opp

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        if player_id != self.turn:
            return False, "not_your_turn"

        atype = action.get("type")
        opp = 1 - player_id

        if self.must_remove:
            if atype != "remove":
                return False, "must_remove_piece"
            node = action.get("node")
            if not isinstance(node, int) or not (0 <= node < 24):
                return False, "invalid_node"
            if self.board[node] != opp:
                return False, "not_opponent_piece"
            allowed = self.removable_nodes(self.board, opp)
            if node not in allowed:
                return False, "piece_in_mill"

            self.board[node] = None
            self.no_capture_plies = 0
            self.last_event = {"type": "remove", "node": node, "by": player_id}
            nx, ny = self.layout.node_pos(node)
            self.particles.emit_burst(nx, ny, colors=[DANGER_RED, COIN_GOLD, CRISP_WHITE], count=16, speed=85.0)
            self.shake.trigger(magnitude=3, duration=0.16)
            self.play_sfx("capture")
            self._finish_turn(player_id)
            return True, ""

        if atype == "place":
            if self.in_hand[player_id] <= 0:
                return False, "no_pieces_in_hand"
            node = action.get("node")
            if not isinstance(node, int) or not (0 <= node < 24):
                return False, "invalid_node"
            if self.board[node] is not None:
                return False, "node_occupied"

            self.board[node] = player_id
            self.in_hand[player_id] -= 1
            self.last_event = {"type": "place", "node": node, "by": player_id}
            nx, ny = self.layout.node_pos(node)
            col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
            self.particles.emit_sparkle(nx, ny, color=col)
            self.play_sfx("place")

            if self.forms_mill(self.board, node, player_id):
                self.must_remove = True
                self.play_sfx("match")
            else:
                self._finish_turn(player_id)
            return True, ""

        if atype == "move":
            if self.in_hand[player_id] > 0:
                return False, "still_placing"
            src = action.get("src")
            dst = action.get("dst")
            if not isinstance(src, int) or not isinstance(dst, int) or not (0 <= src < 24 and 0 <= dst < 24):
                return False, "invalid_node"
            if self.board[src] != player_id:
                return False, "not_your_piece"
            if self.board[dst] is not None:
                return False, "node_occupied"
            if dst not in self.legal_move_dests(self.board, self.in_hand, player_id, src):
                return False, "illegal_move"

            self.board[src] = None
            self.board[dst] = player_id
            self.last_event = {"type": "move", "src": src, "dst": dst, "by": player_id}
            nx, ny = self.layout.node_pos(dst)
            col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
            self.particles.emit_sparkle(nx, ny, color=col)
            self.play_sfx("move")

            if self.forms_mill(self.board, dst, player_id):
                self.must_remove = True
                self.play_sfx("match")
            else:
                self.no_capture_plies += 1
                self._finish_turn(player_id)
            return True, ""

        return False, "invalid_action"

    def _trigger_end_fx(self) -> None:
        if self.is_draw:
            self.play_sfx("draw")
        elif self.winner is not None:
            col = ELECTRIC_CYAN if self.winner == 0 else ARCADE_MAGENTA
            cx, cy = self.layout.board_rect().center
            self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, CRISP_WHITE], count=26, speed=110.0)
            self.shake.trigger(magnitude=4, duration=0.20)
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board": list(self.board),
            "in_hand": list(self.in_hand),
            "turn": self.turn,
            "must_remove": self.must_remove,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "no_capture_plies": self.no_capture_plies,
            "last_event": self.last_event,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_over = self.is_game_over()
        old_evt = self.last_event

        self.board = list(state.get("board", [None] * 24))
        self.in_hand = list(state.get("in_hand", [9, 9]))
        self.turn = int(state.get("turn", 0))
        self.must_remove = bool(state.get("must_remove", False))
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.no_capture_plies = int(state.get("no_capture_plies", 0))
        self.last_event = state.get("last_event")
        self._selected = None

        if self.last_event and self.last_event != old_evt:
            etype = self.last_event.get("type")
            by = int(self.last_event.get("by", 0))
            col = ELECTRIC_CYAN if by == 0 else ARCADE_MAGENTA
            if etype == "remove":
                nx, ny = self.layout.node_pos(int(self.last_event["node"]))
                self.particles.emit_burst(nx, ny, colors=[DANGER_RED, COIN_GOLD, CRISP_WHITE], count=14, speed=80.0)
                self.play_sfx("capture")
            elif etype == "place":
                nx, ny = self.layout.node_pos(int(self.last_event["node"]))
                self.particles.emit_sparkle(nx, ny, color=col)
                self.play_sfx("match" if self.must_remove else "place")
            elif etype == "move":
                nx, ny = self.layout.node_pos(int(self.last_event["dst"]))
                self.particles.emit_sparkle(nx, ny, color=col)
                self.play_sfx("match" if self.must_remove else "move")

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    @staticmethod
    def _count_mills_and_twos(board: list[int | None], pid: int) -> tuple[int, int]:
        mills = 0
        twos = 0
        for a, b, c in MILLS:
            vals = (board[a], board[b], board[c])
            cnt = vals.count(pid)
            if cnt == 3:
                mills += 1
            elif cnt == 2 and vals.count(None) == 1:
                twos += 1
        return mills, twos

    def _choose_best_removal(self, board: list[int | None], opp: int) -> int:
        rem = self.removable_nodes(board, opp)
        best_n = rem[0]
        best_sc = -999.0
        for n in rem:
            sc = 0.0
            for a, b, c in MILLS_BY_NODE[n]:
                vals = (board[a], board[b], board[c])
                if vals.count(opp) == 2 and vals.count(None) == 1:
                    sc += 12.0
            sc += sum(1 for nb in ADJACENCY[n] if board[nb] is None) * 1.5
            if sc > best_sc:
                best_sc = sc
                best_n = n
        return best_n

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or self.turn != player_id:
            return None
        opp = 1 - player_id

        if self.must_remove:
            rem = self.removable_nodes(self.board, opp)
            if not rem:
                return None
            if difficulty == "easy":
                return {"type": "remove", "node": self._rng.choice(rem)}
            return {"type": "remove", "node": self._choose_best_removal(self.board, opp)}

        if difficulty == "easy":
            if self.in_hand[player_id] > 0:
                empty = [i for i, v in enumerate(self.board) if v is None]
                for n in empty:
                    self.board[n] = player_id
                    is_m = self.forms_mill(self.board, n, player_id)
                    self.board[n] = None
                    if is_m:
                        return {"type": "place", "node": n}
                if self._rng.random() < 0.55:
                    for n in empty:
                        self.board[n] = opp
                        is_m = self.forms_mill(self.board, n, opp)
                        self.board[n] = None
                        if is_m:
                            return {"type": "place", "node": n}
                return {"type": "place", "node": self._rng.choice(empty)}
            moves = [
                (i, d)
                for i, v in enumerate(self.board)
                if v == player_id
                for d in self.legal_move_dests(self.board, self.in_hand, player_id, i)
            ]
            if not moves:
                return None
            for s, d in moves:
                self.board[s] = None
                self.board[d] = player_id
                is_m = self.forms_mill(self.board, d, player_id)
                self.board[d] = None
                self.board[s] = player_id
                if is_m:
                    return {"type": "move", "src": s, "dst": d}
            s, d = self._rng.choice(moves)
            return {"type": "move", "src": s, "dst": d}

        # Hard: Alpha-Beta depth 3 using composite (move, optional remove) plies
        root_state = (list(self.board), list(self.in_hand), player_id)

        def get_plies(st: Any, _is_max: bool) -> list[tuple[str, int, int | None, int | None]]:
            b, hand, cur = st
            enemy = 1 - cur
            plies: list[tuple[int, tuple[str, int, int | None, int | None]]] = []
            if hand[cur] > 0:
                for n in range(24):
                    if b[n] is None:
                        b[n] = cur
                        mk_mill = self.forms_mill(b, n, cur)
                        if mk_mill:
                            rem = self.removable_nodes(b, enemy)
                            # Top 2 removal targets
                            rem_sorted = sorted(
                                rem,
                                key=lambda rn: sum(
                                    1 for a, x, c in MILLS_BY_NODE[rn]
                                    if (b[a], b[x], b[c]).count(enemy) == 2
                                ),
                                reverse=True,
                            )[:2]
                            for rn in rem_sorted:
                                plies.append((50, ("place", n, None, rn)))
                        else:
                            b[n] = enemy
                            blk_mill = self.forms_mill(b, n, enemy)
                            plies.append((20 if blk_mill else len(ADJACENCY[n]), ("place", n, None, None)))
                        b[n] = None
            else:
                for s in range(24):
                    if b[s] == cur:
                        for d in self.legal_move_dests(b, hand, cur, s):
                            b[s] = None
                            b[d] = cur
                            mk_mill = self.forms_mill(b, d, cur)
                            if mk_mill:
                                rem = self.removable_nodes(b, enemy)
                                rn = self._choose_best_removal(b, enemy) if rem else None
                                plies.append((50, ("move", s, d, rn)))
                            else:
                                plies.append((len(ADJACENCY[d]), ("move", s, d, None)))
                            b[d] = None
                            b[s] = cur
            plies.sort(key=lambda x: x[0], reverse=True)
            return [p for _, p in plies[:24]]

        def apply_ply(st: Any, ply: tuple[str, int, int | None, int | None], _is_max: bool) -> Any:
            b, hand, cur = st
            nb = list(b)
            nh = list(hand)
            kind, a, d, rm = ply
            if kind == "place":
                nb[a] = cur
                nh[cur] -= 1
            else:
                nb[a] = None
                nb[d] = cur
            if rm is not None:
                nb[rm] = None
            return (nb, nh, 1 - cur)

        def is_term(st: Any) -> bool:
            b, hand, cur = st
            if hand[cur] == 0 and (self._on_board(b, cur) < 3 or not self.has_any_legal_move(b, hand, cur)):
                return True
            return False

        def evaluate(st: Any) -> float:
            b, hand, cur = st
            my_tot = self._on_board(b, player_id) + hand[player_id]
            op_tot = self._on_board(b, opp) + hand[opp]
            if hand[opp] == 0 and (self._on_board(b, opp) < 3 or (cur == opp and not self.has_any_legal_move(b, hand, opp))):
                return 10000.0
            if hand[player_id] == 0 and (self._on_board(b, player_id) < 3 or (cur == player_id and not self.has_any_legal_move(b, hand, player_id))):
                return -10000.0

            my_mills, my_twos = self._count_mills_and_twos(b, player_id)
            op_mills, op_twos = self._count_mills_and_twos(b, opp)
            my_mob = sum(len(self.legal_move_dests(b, hand, player_id, i)) for i in range(24) if b[i] == player_id) if hand[player_id] == 0 else 0
            op_mob = sum(len(self.legal_move_dests(b, hand, opp, i)) for i in range(24) if b[i] == opp) if hand[opp] == 0 else 0
            return (
                (my_tot - op_tot) * 30.0
                + (my_mills - op_mills) * 18.0
                + (my_twos - op_twos) * 9.0
                + (my_mob - op_mob) * 2.0
            )

        best_ply, _ = alpha_beta_search(
            root_state,
            max_depth=3,
            is_maximizing=True,
            get_moves_fn=get_plies,
            apply_move_fn=apply_ply,
            evaluate_fn=evaluate,
            is_terminal_fn=is_term,
            time_limit=0.25,
            noise=0.0,
            rng=self._rng,
        )
        if best_ply is None:
            return None
        kind, a, d, _ = best_ply
        if kind == "place":
            return {"type": "place", "node": a}
        return {"type": "move", "src": a, "dst": d}

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_node = self.layout.pos_to_node(event.pos, hit_radius=14)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            node = self.layout.pos_to_node(event.pos, hit_radius=14)
            if node is None:
                return
            if self.is_game_over() or self.turn != self.local_player_id:
                self.play_sfx("error")
                return

            if self.must_remove:
                opp = 1 - self.local_player_id
                if self.board[node] == opp and node in self.removable_nodes(self.board, opp):
                    self.submit_action({"type": "remove", "node": node})
                else:
                    self.play_sfx("error")
                return

            if self.in_hand[self.local_player_id] > 0:
                if self.board[node] is None:
                    self.submit_action({"type": "place", "node": node})
                else:
                    self.play_sfx("error")
                return

            # Moving / Flying phase
            if self.board[node] == self.local_player_id:
                if self.legal_move_dests(self.board, self.in_hand, self.local_player_id, node):
                    self._selected = node
                    self.play_sfx("click")
                else:
                    self._selected = None
                    self.play_sfx("error")
                return

            if self._selected is not None and self.board[node] is None:
                dests = self.legal_move_dests(self.board, self.in_hand, self.local_player_id, self._selected)
                if node in dests:
                    self.submit_action({"type": "move", "src": self._selected, "dst": node})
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
        draw_panel(surface, brect.move(sx, sy), fill=DEEP_CABINET, border=NEON_ORANGE, accent=COIN_GOLD)

        inner = brect.inflate(-18, -18).move(sx, sy)
        pygame.draw.rect(surface, ARCADE_VOID, inner)
        pygame.draw.rect(surface, CRT_SLATE, inner, 1)

        # Draw edges
        for a, b in BOARD_EDGES:
            pa = self.layout.node_pos(a)
            pb = self.layout.node_pos(b)
            pygame.draw.line(surface, dim_color(PARCHMENT, 0.72), (pa[0] + sx, pa[1] + sy), (pb[0] + sx, pb[1] + sy), 2)

        # Highlight formed mills subtly
        for a, b, c in MILLS:
            if self.board[a] is not None and self.board[a] == self.board[b] == self.board[c]:
                col = ELECTRIC_CYAN if self.board[a] == 0 else ARCADE_MAGENTA
                pa = self.layout.node_pos(a)
                pc = self.layout.node_pos(c)
                pygame.draw.line(surface, dim_color(col, 0.65), (pa[0] + sx, pa[1] + sy), (pc[0] + sx, pc[1] + sy), 3)

        is_my_turn = not self.is_game_over() and self.turn == self.local_player_id
        removable = set(self.removable_nodes(self.board, 1 - self.local_player_id)) if (is_my_turn and self.must_remove) else set()
        legal_dests = (
            set(self.legal_move_dests(self.board, self.in_hand, self.local_player_id, self._selected))
            if (is_my_turn and not self.must_remove and self._selected is not None)
            else set()
        )
        pulse = 0.5 + 0.5 * math.sin(self._anim_t * 7.5)

        for idx in range(24):
            nx, ny = self.layout.node_pos(idx)
            nx += sx
            ny += sy
            pygame.draw.circle(surface, PARCHMENT, (nx, ny), 3)

            if is_my_turn and not self.must_remove and self.in_hand[self.local_player_id] > 0 and self.board[idx] is None:
                if self._hover_node == idx:
                    pygame.draw.circle(surface, ELECTRIC_CYAN, (nx, ny), 9, 2)

            if idx in legal_dests:
                col = LASER_GREEN if self._hover_node == idx else dim_color(LASER_GREEN, 0.78)
                pygame.draw.circle(surface, col, (nx, ny), 9, 2)
                pygame.draw.circle(surface, LASER_GREEN, (nx, ny), 3)

            val = self.board[idx]
            if val is not None:
                scol = ELECTRIC_CYAN if val == 0 else ARCADE_MAGENTA
                pygame.draw.circle(surface, INK_BLACK, (nx + 1, ny + 2), 11)
                pygame.draw.circle(surface, dim_color(scol, 0.55), (nx, ny), 11)
                pygame.draw.circle(surface, scol, (nx, ny), 9)
                pygame.draw.circle(surface, CRISP_WHITE, (nx - 2, ny - 2), 2)

                if self._selected == idx:
                    pygame.draw.circle(surface, COIN_GOLD, (nx, ny), 13, 2)
                elif idx in removable:
                    ring_col = DANGER_RED if pulse > 0.5 else COIN_GOLD
                    pygame.draw.circle(surface, ring_col, (nx, ny), int(12 + 2 * pulse), 2)
                elif is_my_turn and not self.must_remove and self.in_hand[self.local_player_id] == 0 and val == self.local_player_id and self._hover_node == idx:
                    pygame.draw.circle(surface, CRISP_WHITE, (nx, ny), 12, 1)

        # Right Panel
        if self.app is not None:
            t = self.app.i18n.t
            panel = self.layout.panel_rect()
            draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=NEON_ORANGE)

            if self.is_game_over():
                if self.is_draw:
                    status, st_col = t("common.draw"), COIN_GOLD
                else:
                    status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                    st_col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
            elif is_my_turn and self.must_remove:
                status, st_col = t("nmm.remove_now"), DANGER_RED
            elif is_my_turn:
                status, st_col = t("common.your_turn"), ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status, st_col = t("common.bot_thinking"), ARCADE_MAGENTA
            else:
                status, st_col = t("common.wait_turn"), ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (panel.centerx, panel.top + 22), size="md", color=st_col, bold=True, align="center")

            for pid, y_off, col in ((0, 48, ELECTRIC_CYAN), (1, 114, ARCADE_MAGENTA)):
                box = pygame.Rect(panel.left + 12, panel.top + y_off, panel.w - 24, 58)
                active = (self.turn == pid) and not self.is_game_over()
                draw_panel(surface, box, fill=ARCADE_VOID, border=col if active else CRT_SLATE, shadow=False)

                if pid == 0:
                    lbl = f"P1 • {t('common.you')}" if self.local_player_id == 0 else "P1"
                else:
                    opp_name = self.session.opponent_name() if self.session else "P2"
                    lbl = f"P2 • {t('common.you')}" if self.local_player_id == 1 else opp_name

                ph = self.player_phase(self.board, self.in_hand, pid)
                ph_txt = t(f"nmm.phase_{ph}")
                on_b = self._on_board(self.board, pid)

                self.app.fonts.draw_text(surface, lbl, (box.left + 8, box.top + 13), size="sm", color=col, bold=True, align="midleft")
                self.app.fonts.draw_text(surface, ph_txt, (box.right - 8, box.top + 13), size="xs", color=COIN_GOLD, bold=True, align="midright")

                # Reserve pips
                for k in range(9):
                    px = box.left + 12 + k * 12
                    py = box.top + 38
                    filled = k < self.in_hand[pid]
                    pygame.draw.circle(surface, col if filled else CRT_SLATE, (px, py), 4, 0 if filled else 1)

                self.app.fonts.draw_text(
                    surface,
                    t("nmm.board_count", n=on_b),
                    (box.right - 8, box.top + 38),
                    size="xs",
                    color=CRISP_WHITE,
                    align="midright",
                )

            # Current hint box
            hint_box = pygame.Rect(panel.left + 12, panel.top + 182, panel.w - 24, 68)
            draw_panel(surface, hint_box, fill=ARCADE_VOID, border=DANGER_RED if self.must_remove else CRT_SLATE, shadow=False)
            cur_ph = self.player_phase(self.board, self.in_hand, self.turn)
            if self.must_remove:
                h_txt = t("nmm.hint_remove")
            elif cur_ph == "placing":
                h_txt = t("nmm.hint_place")
            elif cur_ph == "flying":
                h_txt = t("nmm.hint_fly")
            else:
                h_txt = t("nmm.hint_move")
            lines = self.app.fonts.wrap_text(h_txt, hint_box.w - 14, size="xs")
            ly = hint_box.top + 12
            for line in lines[:3]:
                self.app.fonts.draw_text(surface, line, (hint_box.centerx, ly), size="xs", color=CRISP_WHITE, align="center")
                ly += 15

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
