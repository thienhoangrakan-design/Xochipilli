"""Chinese Checkers (Cờ Nhảy Sao) — 121-hole axial star board with chain hopping & 2-6P LAN/Bot."""

from __future__ import annotations

import math
import random
from collections import deque
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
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
    NEON_PURPLE,
    RGB,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg

HEX_DIRS: tuple[tuple[int, int], ...] = (
    (1, 0),
    (-1, 0),
    (0, 1),
    (0, -1),
    (1, -1),
    (-1, 1),
)


def build_star_board() -> frozenset[tuple[int, int]]:
    """Generate the exact 121-hole 6-pointed Chinese Checkers star in axial (q, r) coords."""
    holes: set[tuple[int, int]] = set()
    for q in range(-8, 9):
        for r in range(-8, 9):
            s = -q - r
            if (q <= 4 and r <= 4 and s <= 4) or (q >= -4 and r >= -4 and s >= -4):
                holes.add((q, r))
    return frozenset(holes)


STAR_BOARD: frozenset[tuple[int, int]] = build_star_board()

# 6 corner triangles (10 holes each):
# 0: Bottom (s < -4), 1: Bottom-Left (r > 4), 2: Top-Left (q < -4),
# 3: Top (s > 4), 4: Top-Right (r < -4), 5: Bottom-Right (q > 4)
CORNER_HOLES: dict[int, frozenset[tuple[int, int]]] = {
    0: frozenset(pos for pos in STAR_BOARD if (-pos[0] - pos[1]) < -4),
    1: frozenset(pos for pos in STAR_BOARD if pos[1] > 4),
    2: frozenset(pos for pos in STAR_BOARD if pos[0] < -4),
    3: frozenset(pos for pos in STAR_BOARD if (-pos[0] - pos[1]) > 4),
    4: frozenset(pos for pos in STAR_BOARD if pos[1] < -4),
    5: frozenset(pos for pos in STAR_BOARD if pos[0] > 4),
}

CORNER_TIPS: dict[int, tuple[int, int]] = {
    0: (4, 4),
    1: (-4, 8),
    2: (-8, 4),
    3: (-4, -4),
    4: (4, -8),
    5: (8, -4),
}

OPPOSITE_CORNER: dict[int, int] = {0: 3, 1: 4, 2: 5, 3: 0, 4: 1, 5: 2}

CORNER_ASSIGNMENTS: dict[int, tuple[int, ...]] = {
    2: (0, 3),
    3: (0, 2, 4),
    4: (0, 1, 3, 4),
    6: (0, 1, 2, 3, 4, 5),
}

PLAYER_COLORS: tuple[RGB, ...] = (
    ELECTRIC_CYAN,
    ARCADE_MAGENTA,
    COIN_GOLD,
    LASER_GREEN,
    NEON_ORANGE,
    NEON_PURPLE,
)


def hex_distance(a: tuple[int, int], b: tuple[int, int]) -> int:
    """Exact axial hex grid distance between two coordinates."""
    dq = a[0] - b[0]
    dr = a[1] - b[1]
    ds = (-a[0] - a[1]) - (-b[0] - b[1])
    return (abs(dq) + abs(dr) + abs(ds)) // 2


def get_legal_moves_for_piece(
    board: dict[tuple[int, int], int | None],
    src: tuple[int, int],
) -> dict[tuple[int, int], list[tuple[int, int]]]:
    """Return {dst: hop_path} for all 1-step slides and BFS multi-hop chain jumps from src."""
    if src not in STAR_BOARD or board.get(src) is None:
        return {}

    moves: dict[tuple[int, int], list[tuple[int, int]]] = {}

    # 1. Single adjacent step (cannot combine with jumps)
    sq, sr = src
    for dq, dr in HEX_DIRS:
        nb = (sq + dq, sr + dr)
        if nb in STAR_BOARD and board.get(nb) is None:
            moves[nb] = [src, nb]

    # 2. Unlimited chain hops via BFS
    jump_paths: dict[tuple[int, int], list[tuple[int, int]]] = {src: [src]}
    queue: deque[tuple[int, int]] = deque([src])
    while queue:
        cq, cr = queue.popleft()
        cur = (cq, cr)
        for dq, dr in HEX_DIRS:
            mid = (cq + dq, cr + dr)
            if mid not in STAR_BOARD:
                continue
            # Piece at src has lifted off, so only other marbles act as jump pivots
            if mid == src or board.get(mid) is None:
                continue
            land = (cq + 2 * dq, cr + 2 * dr)
            if land not in STAR_BOARD:
                continue
            if land != src and board.get(land) is not None:
                continue
            if land not in jump_paths:
                jump_paths[land] = jump_paths[cur] + [land]
                queue.append(land)

    for dst, path in jump_paths.items():
        if dst != src:
            moves[dst] = path

    return moves


def _pos_key(pos: tuple[int, int]) -> str:
    return f"{pos[0]},{pos[1]}"


def _parse_pos_key(key: str) -> tuple[int, int]:
    q_s, r_s = key.split(",")
    return (int(q_s), int(r_s))


class ChineseCheckersGame(BaseGame):
    """6-pointed 121-hole Chinese Checkers supporting 2, 3, 4, or 6 players (Bot & LAN)."""

    BOARD_CENTER = (182, 196)
    STEP_Y = 17.4
    STEP_X = STEP_Y / math.sqrt(3.0)
    PANEL_RECT = pygame.Rect(344, 44, 282, 304)
    MAX_MOVES_DRAW = 400

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        raw_seats = session.seat_count if session is not None else 2
        if raw_seats not in CORNER_ASSIGNMENTS:
            raw_seats = 4 if raw_seats == 5 else max(2, min(6, raw_seats))
        self.num_players: int = raw_seats

        self.board: dict[tuple[int, int], int | None] = {}
        self.start_corners: dict[int, int] = {}
        self.goal_corners: dict[int, int] = {}
        self.player_colors: dict[int, RGB] = {}
        self.turn: int = 0
        self.winner: int | None = None
        self.is_draw: bool = False
        self.move_count: int = 0
        self.last_path: list[list[int]] = []
        self.win_streak: int = 0

        self._selected: tuple[int, int] | None = None
        self._legal_dests: dict[tuple[int, int], list[tuple[int, int]]] = {}
        self._hover_hole: tuple[int, int] | None = None

        # Hop bounce animation state
        self._anim_path: list[tuple[int, int]] = []
        self._anim_seg: int = 0
        self._anim_t: float = 0.0
        self._anim_owner: int | None = None

        self._pixel_cache: dict[tuple[int, int], tuple[int, int]] = {
            pos: self.axial_to_pixel(pos) for pos in STAR_BOARD
        }
        self._board_edges: list[tuple[tuple[int, int], tuple[int, int]]] = self._build_edges()

        self.reset()

    def _build_edges(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        edges: set[tuple[tuple[int, int], tuple[int, int]]] = set()
        for q, r in STAR_BOARD:
            for dq, dr in HEX_DIRS:
                nb = (q + dq, r + dr)
                if nb in STAR_BOARD:
                    a, b = (q, r), nb
                    edges.add((a, b) if a < b else (b, a))
        return sorted(edges)

    @classmethod
    def axial_to_pixel(cls, pos: tuple[int, int]) -> tuple[int, int]:
        q, r = pos
        cx, cy = cls.BOARD_CENTER
        px = cx + (q - r) * cls.STEP_X
        py = cy + (q + r) * cls.STEP_Y
        return (int(round(px)), int(round(py)))

    def pixel_to_hole(self, pos: tuple[int, int], radius: int = 10) -> tuple[int, int] | None:
        mx, my = pos
        best: tuple[int, int] | None = None
        best_d2 = radius * radius + 1
        for hole, (hx, hy) in self._pixel_cache.items():
            d2 = (mx - hx) ** 2 + (my - hy) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best = hole
        return best

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        self.board = {pos: None for pos in STAR_BOARD}
        corners = CORNER_ASSIGNMENTS.get(self.num_players, CORNER_ASSIGNMENTS[2])
        self.start_corners = {}
        self.goal_corners = {}
        self.player_colors = {}

        for pid, corner_id in enumerate(corners):
            self.start_corners[pid] = corner_id
            self.goal_corners[pid] = OPPOSITE_CORNER[corner_id]
            self.player_colors[pid] = PLAYER_COLORS[corner_id % len(PLAYER_COLORS)]
            for hole in CORNER_HOLES[corner_id]:
                self.board[hole] = pid

        self.turn = 0
        self.winner = None
        self.is_draw = False
        self.move_count = 0
        self.last_path = []
        self._selected = None
        self._legal_dests = {}
        self._anim_path = []
        self._anim_seg = 0
        self._anim_t = 0.0
        self._anim_owner = None

    def _check_player_won(self, player_id: int, moved_dst: tuple[int, int]) -> bool:
        goal_holes = CORNER_HOLES[self.goal_corners[player_id]]
        if all(self.board[h] == player_id for h in goal_holes):
            return True
        # Anti-camping rule: if every hole in goal is filled (no empty holes) and player just
        # moved into goal with at least 1 piece in goal while opponents refuse to vacate
        if moved_dst in goal_holes:
            has_empty = any(self.board[h] is None for h in goal_holes)
            has_own = any(self.board[h] == player_id for h in goal_holes)
            if (not has_empty) and has_own:
                return True
        return False

    def _trigger_bounce_anim(self, path: list[tuple[int, int]], owner: int) -> None:
        if len(path) >= 2:
            self._anim_path = list(path)
            self._anim_seg = 0
            self._anim_t = 0.0
            self._anim_owner = owner
            self.play_sfx("hop" if len(path) > 2 else "place")

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        if player_id != self.turn:
            return False, "not_your_turn"
        if action.get("type") != "move":
            return False, "invalid_action"

        src_raw = action.get("src")
        dst_raw = action.get("dst")
        if not (isinstance(src_raw, (list, tuple)) and isinstance(dst_raw, (list, tuple))):
            return False, "invalid_coords"
        if len(src_raw) != 2 or len(dst_raw) != 2:
            return False, "invalid_coords"

        src = (int(src_raw[0]), int(src_raw[1]))
        dst = (int(dst_raw[0]), int(dst_raw[1]))
        if src not in STAR_BOARD or dst not in STAR_BOARD:
            return False, "out_of_board"
        if self.board.get(src) != player_id:
            return False, "not_your_piece"

        legal = get_legal_moves_for_piece(self.board, src)
        if dst not in legal:
            return False, "illegal_move"

        path = legal[dst]
        self.board[src] = None
        self.board[dst] = player_id
        self.move_count += 1
        self.last_path = [[p[0], p[1]] for p in path]
        self._selected = None
        self._legal_dests = {}

        self._trigger_bounce_anim(path, player_id)
        px, py = self._pixel_cache[dst]
        self.particles.emit_burst(px, py, [self.player_colors[player_id], CRISP_WHITE], count=8, speed=60.0, life=0.28, size=2)

        if self._check_player_won(player_id, dst):
            self.winner = player_id
            if self.session is not None and self.session.mode == "offline":
                if player_id == 0:
                    self.win_streak += 1
                else:
                    self.win_streak = 0
            self.shake.trigger(4, 0.22)
            self.play_sfx("win" if player_id == self.local_player_id else "lose")
        elif self.move_count >= self.MAX_MOVES_DRAW:
            self.is_draw = True
            self.play_sfx("draw")
        else:
            self.turn = (self.turn + 1) % self.num_players

        return True, ""

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "num_players": self.num_players,
            "board": {_pos_key(pos): owner for pos, owner in self.board.items() if owner is not None},
            "turn": self.turn,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "move_count": self.move_count,
            "last_path": self.last_path,
            "win_streak": self.win_streak,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.num_players = int(state.get("num_players", self.num_players))
        corners = CORNER_ASSIGNMENTS.get(self.num_players, CORNER_ASSIGNMENTS[2])
        self.start_corners = {pid: cid for pid, cid in enumerate(corners)}
        self.goal_corners = {pid: OPPOSITE_CORNER[cid] for pid, cid in enumerate(corners)}
        self.player_colors = {pid: PLAYER_COLORS[cid % len(PLAYER_COLORS)] for pid, cid in enumerate(corners)}

        self.board = {pos: None for pos in STAR_BOARD}
        raw_board = state.get("board", {})
        for k, owner in raw_board.items():
            pos = _parse_pos_key(k)
            if pos in self.board:
                self.board[pos] = int(owner)

        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.move_count = int(state.get("move_count", 0))
        new_path = state.get("last_path", [])
        if new_path != self.last_path and len(new_path) >= 2:
            path_tuples = [(int(p[0]), int(p[1])) for p in new_path]
            owner = self.board.get(path_tuples[-1])
            if owner is not None:
                self._trigger_bounce_anim(path_tuples, owner)
        self.last_path = new_path
        self.win_streak = int(state.get("win_streak", 0))
        self._selected = None
        self._legal_dests = {}

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        return self.turn

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or player_id != self.turn:
            return None

        own_pieces = [pos for pos, owner in self.board.items() if owner == player_id]
        goal_id = self.goal_corners[player_id]
        goal_holes = CORNER_HOLES[goal_id]
        start_tip = CORNER_TIPS[self.start_corners[player_id]]
        goal_tip = CORNER_TIPS[goal_id]

        # Furthest unfilled goal hole from our start corner (deepest target)
        empty_goals = [h for h in goal_holes if self.board[h] is None]
        if empty_goals:
            target_focus = max(empty_goals, key=lambda h: hex_distance(h, start_tip))
        else:
            target_focus = goal_tip

        candidates: list[tuple[float, tuple[int, int], tuple[int, int]]] = []
        for src in own_pieces:
            legal = get_legal_moves_for_piece(self.board, src)
            for dst, path in legal.items():
                # Check instant win
                self.board[src] = None
                self.board[dst] = player_id
                won = self._check_player_won(player_id, dst)
                self.board[dst] = None
                self.board[src] = player_id
                if won:
                    return {"type": "move", "src": [src[0], src[1]], "dst": [dst[0], dst[1]]}

                d_before = hex_distance(src, target_focus)
                d_after = hex_distance(dst, target_focus)
                gain = d_before - d_after

                if difficulty == "easy":
                    score = gain + self._rng.uniform(-0.85, 0.85)
                    if src in goal_holes and dst not in goal_holes:
                        score -= 4.0
                else:
                    # Hard Bot: prioritize stragglers (pieces far from goal_tip) + multi-hop chains
                    straggler_dist = hex_distance(src, goal_tip)
                    hop_bonus = 0.14 * max(0, len(path) - 2)
                    score = gain * 1.45 + (0.35 * straggler_dist if gain > 0 else 0.0) + hop_bonus
                    if dst in goal_holes and src not in goal_holes:
                        score += 2.4
                    elif src in goal_holes and dst not in goal_holes:
                        score -= 8.5
                    elif src in goal_holes and dst in goal_holes:
                        # Encourage clearing entrance holes toward tip inside goal
                        score += (hex_distance(src, goal_tip) - hex_distance(dst, goal_tip)) * 1.1
                    # Subtle center-line bonus to keep jumping bridges connected
                    center_bias = abs(hex_distance(dst, start_tip) - hex_distance(dst, goal_tip))
                    score -= 0.01 * center_bias
                    score += self._rng.uniform(-0.04, 0.04)

                candidates.append((score, src, dst))

        if not candidates:
            return None

        candidates.sort(key=lambda item: item[0], reverse=True)
        if difficulty == "easy":
            top_k = candidates[: min(4, len(candidates))]
            _, src, dst = self._rng.choice(top_k)
        else:
            _, src, dst = candidates[0]
        return {"type": "move", "src": [src[0], src[1]], "dst": [dst[0], dst[1]]}

    def is_game_over(self) -> bool:
        return self.winner is not None or self.is_draw

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.winner == 0 and self.win_streak > 0:
            diff = self.session.difficulty.upper() if self.session is not None else "EASY"
            return (self.win_streak, f"WIN({diff})")
        return None

    def _goal_progress(self, player_id: int) -> int:
        goal_holes = CORNER_HOLES[self.goal_corners[player_id]]
        return sum(1 for h in goal_holes if self.board.get(h) == player_id)

    def _player_label(self, pid: int) -> str:
        if self.session is not None:
            for p in self.session.players:
                if p.get("player_id") == pid:
                    return str(p.get("name", f"P{pid + 1}"))[:10]
        return f"P{pid + 1}"

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            return

        if event.type == pygame.MOUSEMOTION:
            self._hover_hole = self.pixel_to_hole(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.turn != self.local_player_id:
                return
            hole = self.pixel_to_hole(event.pos)
            if hole is None:
                self._selected = None
                self._legal_dests = {}
                return

            if self._selected is not None and hole in self._legal_dests:
                ok = self.submit_action(
                    {"type": "move", "src": [self._selected[0], self._selected[1]], "dst": [hole[0], hole[1]]}
                )
                if not ok:
                    self.play_sfx("error")
                return

            if self.board.get(hole) == self.local_player_id:
                self._selected = hole
                self._legal_dests = get_legal_moves_for_piece(self.board, hole)
                self.play_sfx("move")
            else:
                self._selected = None
                self._legal_dests = {}

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)
        if self._anim_path and self._anim_seg < len(self._anim_path) - 1:
            self._anim_t += dt * 7.5
            while self._anim_t >= 1.0 and self._anim_seg < len(self._anim_path) - 1:
                self._anim_t -= 1.0
                self._anim_seg += 1
                if self._anim_seg < len(self._anim_path) - 1:
                    self.play_sfx("hop")
            if self._anim_seg >= len(self._anim_path) - 1:
                self._anim_path = []

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        ox, oy = self.shake.get_offset()
        t = self.app.i18n.t if self.app is not None else (lambda k, **_: k)

        # Left Star Board Backdrop
        board_box = pygame.Rect(14 + ox, 40 + oy, 322, 312)
        draw_panel(surface, board_box, fill=DEEP_CABINET, border=CRT_SLATE)

        # Draw faint connecting lattice lines
        for a, b in self._board_edges:
            ax, ay = self._pixel_cache[a]
            bx, by = self._pixel_cache[b]
            pygame.draw.line(surface, dim_color(CRT_SLATE, 0.55), (ax + ox, ay + oy), (bx + ox, by + oy), 1)

        # Draw last jump path trail
        if len(self.last_path) >= 2:
            pts = [
                (self._pixel_cache[(p[0], p[1])][0] + ox, self._pixel_cache[(p[0], p[1])][1] + oy)
                for p in self.last_path
                if (p[0], p[1]) in self._pixel_cache
            ]
            if len(pts) >= 2:
                pygame.draw.lines(surface, dim_color(COIN_GOLD, 0.7), False, pts, 2)

        # Corner tints for active players
        hole_corner_tint: dict[tuple[int, int], RGB] = {}
        for pid, start_cid in self.start_corners.items():
            col = dim_color(self.player_colors[pid], 0.45)
            for h in CORNER_HOLES[start_cid]:
                hole_corner_tint[h] = col

        anim_target = self._anim_path[-1] if self._anim_path else None

        # Draw holes and marbles
        for hole in STAR_BOARD:
            hx, hy = self._pixel_cache[hole]
            px, py = hx + ox, hy + oy
            tint = hole_corner_tint.get(hole, CRT_SLATE)
            pygame.draw.circle(surface, ARCADE_VOID, (px, py), 6)
            pygame.draw.circle(surface, tint, (px, py), 6, 1)

            if hole in self._legal_dests:
                is_hov = self._hover_hole == hole
                ring_col = COIN_GOLD if is_hov else LASER_GREEN
                pygame.draw.circle(surface, dim_color(ring_col, 0.35), (px, py), 5)
                pygame.draw.circle(surface, ring_col, (px, py), 6, 1)
                if len(self._legal_dests[hole]) > 2:
                    pygame.draw.circle(surface, COIN_GOLD, (px, py), 2)

            owner = self.board.get(hole)
            if owner is not None and not (self._anim_path and hole == anim_target):
                col = self.player_colors.get(owner, CRISP_WHITE)
                pygame.draw.circle(surface, INK_BLACK, (px + 1, py + 1), 6)
                pygame.draw.circle(surface, col, (px, py), 6)
                pygame.draw.circle(surface, CRISP_WHITE, (px - 2, py - 2), 1)
                if hole == self._selected:
                    pygame.draw.circle(surface, COIN_GOLD, (px, py), 8, 2)
                elif hole == self._hover_hole and owner == self.local_player_id and self.turn == self.local_player_id:
                    pygame.draw.circle(surface, CRISP_WHITE, (px, py), 7, 1)

        # Draw animated bouncing marble
        if self._anim_path and self._anim_seg < len(self._anim_path) - 1 and self._anim_owner is not None:
            a = self._pixel_cache[self._anim_path[self._anim_seg]]
            b = self._pixel_cache[self._anim_path[self._anim_seg + 1]]
            frac = max(0.0, min(1.0, self._anim_t))
            ax = int(round(a[0] + (b[0] - a[0]) * frac)) + ox
            ay = int(round(a[1] + (b[1] - a[1]) * frac - math.sin(math.pi * frac) * 9.0)) + oy
            col = self.player_colors.get(self._anim_owner, CRISP_WHITE)
            pygame.draw.circle(surface, INK_BLACK, (ax + 1, ay + 1), 6)
            pygame.draw.circle(surface, col, (ax, ay), 6)
            pygame.draw.circle(surface, CRISP_WHITE, (ax - 2, ay - 2), 1)

        # Right Info Panel
        panel = self.PANEL_RECT.move(ox, oy)
        draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=LASER_GREEN)

        if self.app is not None:
            fonts = self.app.fonts
            # Turn / Winner Banner
            if self.winner is not None:
                win_name = self._player_label(self.winner)
                banner = t("cc.winner", name=win_name)
                b_col = COIN_GOLD if self.winner == self.local_player_id else ARCADE_MAGENTA
            elif self.is_draw:
                banner = t("common.draw")
                b_col = COIN_GOLD
            elif self.turn == self.local_player_id:
                banner = t("common.your_turn")
                b_col = ELECTRIC_CYAN
            elif self.session is not None and self.session.is_bot_player(self.turn):
                banner = f"{self._player_label(self.turn)}: {t('common.bot_thinking')}"
                b_col = self.player_colors[self.turn]
            else:
                banner = t("cc.turn_player", name=self._player_label(self.turn))
                b_col = self.player_colors[self.turn]

            fonts.draw_text(surface, banner, (panel.centerx, panel.top + 16), size="sm", color=b_col, bold=True, align="center")
            pygame.draw.line(surface, CRT_SLATE, (panel.left + 10, panel.top + 30), (panel.right - 10, panel.top + 30))

            # Player progress rows
            ry = panel.top + 42
            for pid in range(self.num_players):
                pcol = self.player_colors[pid]
                is_cur = (pid == self.turn) and not self.is_game_over()
                row_r = pygame.Rect(panel.left + 10, ry, panel.w - 20, 22)
                draw_panel(
                    surface,
                    row_r,
                    fill=CRT_SLATE if is_cur else ARCADE_VOID,
                    border=pcol if is_cur else CRT_SLATE,
                    shadow=False,
                )
                pygame.draw.circle(surface, pcol, (row_r.left + 12, row_r.centery), 5)
                goal_cnt = self._goal_progress(pid)
                fonts.draw_text(surface, self._player_label(pid), (row_r.left + 24, row_r.centery), size="xs", color=CRISP_WHITE, bold=is_cur, align="midleft")
                fonts.draw_text(surface, f"{goal_cnt}/10", (row_r.right - 8, row_r.centery), size="xs", color=COIN_GOLD if goal_cnt == 10 else pcol, bold=True, align="midright")
                ry += 26

            # Goal indicator & hint box
            hint_box = pygame.Rect(panel.left + 10, panel.bottom - 94, panel.w - 20, 82)
            draw_panel(surface, hint_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
            fonts.draw_text(surface, t("cc.moves_n", n=self.move_count), (hint_box.left + 8, hint_box.top + 10), size="xs", color=COIN_GOLD)
            hint_key = "cc.hint_hop" if self._selected is not None else "cc.hint_select"
            lines = fonts.wrap_text(t(hint_key), hint_box.w - 16, size="xs")
            hy = hint_box.top + 28
            for line in lines[:3]:
                fonts.draw_text(surface, line, (hint_box.left + 8, hy), size="xs", color=CRISP_WHITE)
                hy += 13

        self.particles.draw(surface)
