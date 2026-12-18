"""Shared Grid & Graph Board Engine: layouts, BFS, connected components & Alpha-Beta."""

from __future__ import annotations

import random
import time
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable

import pygame

DEFAULT_BOT_DELAY = 0.35
PLAY_AREA = pygame.Rect(0, 32, 640, 328)


@dataclass
class GridLayout:
    """Computes centered board & side-panel geometry inside PLAY_AREA (640x328)."""

    rows: int
    cols: int
    cell_size: int
    origin_x: int
    origin_y: int
    board_w: int
    board_h: int
    panel: pygame.Rect
    mode: str = "cells"  # "cells" | "intersections"

    @classmethod
    def centered(
        cls,
        rows: int,
        cols: int,
        cell_size: int | None = None,
        play_area: pygame.Rect = PLAY_AREA,
        right_panel_w: int = 240,
        pad: int = 12,
        mode: str = "cells",
    ) -> GridLayout:
        """Center a grid or intersection board in the left zone beside a right info panel."""
        assert mode in ("cells", "intersections")
        board_zone_w = max(64, play_area.w - right_panel_w - pad * 3)
        board_zone_h = max(64, play_area.h - pad * 2)
        panel = pygame.Rect(
            play_area.right - right_panel_w - pad,
            play_area.top + pad,
            right_panel_w,
            play_area.h - pad * 2,
        )

        span_c = cols if mode == "cells" else max(1, cols - 1)
        span_r = rows if mode == "cells" else max(1, rows - 1)

        if cell_size is None:
            cell_size = max(8, min(board_zone_w // span_c, board_zone_h // span_r))

        board_w = span_c * cell_size
        board_h = span_r * cell_size
        origin_x = play_area.left + pad + (board_zone_w - board_w) // 2
        origin_y = play_area.top + pad + (board_zone_h - board_h) // 2
        return cls(
            rows=rows,
            cols=cols,
            cell_size=cell_size,
            origin_x=origin_x,
            origin_y=origin_y,
            board_w=board_w,
            board_h=board_h,
            panel=panel,
            mode=mode,
        )

    def board_rect(self) -> pygame.Rect:
        return pygame.Rect(self.origin_x, self.origin_y, self.board_w, self.board_h)

    def panel_rect(self) -> pygame.Rect:
        return self.panel

    def cell_rect(self, r: int, c: int) -> pygame.Rect:
        return pygame.Rect(
            self.origin_x + c * self.cell_size,
            self.origin_y + r * self.cell_size,
            self.cell_size,
            self.cell_size,
        )

    def cell_center(self, r: int, c: int) -> tuple[int, int]:
        return (
            self.origin_x + c * self.cell_size + self.cell_size // 2,
            self.origin_y + r * self.cell_size + self.cell_size // 2,
        )

    def node_pos(self, r: int, c: int) -> tuple[int, int]:
        if self.mode == "intersections":
            return (self.origin_x + c * self.cell_size, self.origin_y + r * self.cell_size)
        return self.cell_center(r, c)

    def pos_to_cell(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        mx, my = pos
        if not (
            self.origin_x <= mx < self.origin_x + self.cols * self.cell_size
            and self.origin_y <= my < self.origin_y + self.rows * self.cell_size
        ):
            return None
        c = (mx - self.origin_x) // self.cell_size
        r = (my - self.origin_y) // self.cell_size
        if 0 <= r < self.rows and 0 <= c < self.cols:
            return (int(r), int(c))
        return None

    def pos_to_node(self, pos: tuple[int, int], max_radius: int | None = None) -> tuple[int, int] | None:
        mx, my = pos
        radius = max_radius if max_radius is not None else max(10, int(self.cell_size * 0.42))
        best: tuple[int, int] | None = None
        best_d2 = radius * radius + 1
        for r in range(self.rows):
            for c in range(self.cols):
                nx, ny = self.node_pos(r, c)
                d2 = (mx - nx) ** 2 + (my - ny) ** 2
                if d2 < best_d2:
                    best_d2 = d2
                    best = (r, c)
        return best


class GraphLayout:
    """Maps normalized [0..1] graph node coordinates into centered pixel coordinates."""

    def __init__(
        self,
        normalized_points: dict[int, tuple[float, float]],
        play_area: pygame.Rect = PLAY_AREA,
        right_panel_w: int = 240,
        pad: int = 12,
        inner_pad: int = 22,
    ) -> None:
        board_zone_w = max(64, play_area.w - right_panel_w - pad * 3)
        board_zone_h = max(64, play_area.h - pad * 2)
        side = min(board_zone_w, board_zone_h)
        bx = play_area.left + pad + (board_zone_w - side) // 2
        by = play_area.top + pad + (board_zone_h - side) // 2
        self._board = pygame.Rect(bx, by, side, side)
        self.panel = pygame.Rect(
            play_area.right - right_panel_w - pad,
            play_area.top + pad,
            right_panel_w,
            play_area.h - pad * 2,
        )

        span = max(16, side - inner_pad * 2)
        ox = bx + inner_pad
        oy = by + inner_pad
        self._positions: dict[int, tuple[int, int]] = {
            nid: (int(round(ox + nx * span)), int(round(oy + ny * span)))
            for nid, (nx, ny) in normalized_points.items()
        }

    def board_rect(self) -> pygame.Rect:
        return self._board

    def panel_rect(self) -> pygame.Rect:
        return self.panel

    def node_pos(self, node_id: int) -> tuple[int, int]:
        return self._positions[node_id]

    def pos_to_node(self, pos: tuple[int, int], hit_radius: int = 14) -> int | None:
        mx, my = pos
        best: int | None = None
        best_d2 = hit_radius * hit_radius + 1
        for nid, (nx, ny) in self._positions.items():
            d2 = (mx - nx) ** 2 + (my - ny) ** 2
            if d2 < best_d2:
                best_d2 = d2
                best = nid
        return best


def bfs_shortest_path(
    start: Any,
    goal_fn: Callable[[Any], bool] | set[Any] | frozenset[Any],
    neighbors_fn: Callable[[Any], Any],
) -> list[Any] | None:
    """Return shortest path [start, ..., goal] via BFS, or None if unreachable."""
    is_goal = (lambda n: n in goal_fn) if isinstance(goal_fn, (set, frozenset)) else goal_fn
    if is_goal(start):
        return [start]

    queue: deque[Any] = deque([start])
    parent: dict[Any, Any] = {start: None}
    while queue:
        cur = queue.popleft()
        for nb in neighbors_fn(cur):
            if nb in parent:
                continue
            parent[nb] = cur
            if is_goal(nb):
                path = [nb]
                step = cur
                while step is not None:
                    path.append(step)
                    step = parent[step]
                path.reverse()
                return path
            queue.append(nb)
    return None


def bfs_distance(
    start: Any,
    goal_fn: Callable[[Any], bool] | set[Any] | frozenset[Any],
    neighbors_fn: Callable[[Any], Any],
) -> int | None:
    """Return shortest step distance from start to a goal node, or None if unreachable."""
    is_goal = (lambda n: n in goal_fn) if isinstance(goal_fn, (set, frozenset)) else goal_fn
    if is_goal(start):
        return 0

    queue: deque[tuple[Any, int]] = deque([(start, 0)])
    visited: set[Any] = {start}
    while queue:
        cur, dist = queue.popleft()
        for nb in neighbors_fn(cur):
            if nb in visited:
                continue
            if is_goal(nb):
                return dist + 1
            visited.add(nb)
            queue.append((nb, dist + 1))
    return None


def connected_component(
    start: Any,
    neighbors_fn: Callable[[Any], Any],
    match_fn: Callable[[Any], bool],
) -> set[Any]:
    """Flood-fill connected component starting from start where match_fn(node) is True."""
    if not match_fn(start):
        return set()
    comp: set[Any] = {start}
    queue: deque[Any] = deque([start])
    while queue:
        cur = queue.popleft()
        for nb in neighbors_fn(cur):
            if nb not in comp and match_fn(nb):
                comp.add(nb)
                queue.append(nb)
    return comp


def all_connected_components(
    nodes: Any,
    neighbors_fn: Callable[[Any], Any],
    match_fn: Callable[[Any], bool],
) -> list[set[Any]]:
    """Partition all matching nodes into connected components."""
    visited: set[Any] = set()
    groups: list[set[Any]] = []
    for node in nodes:
        if node in visited or not match_fn(node):
            continue
        comp = connected_component(node, neighbors_fn, match_fn)
        visited.update(comp)
        groups.append(comp)
    return groups


def group_liberties(
    component: set[Any],
    neighbors_fn: Callable[[Any], Any],
    is_empty_fn: Callable[[Any], bool],
) -> set[Any]:
    """Return all empty neighboring nodes (liberties) adjacent to component."""
    liberties: set[Any] = set()
    for node in component:
        for nb in neighbors_fn(node):
            if is_empty_fn(nb):
                liberties.add(nb)
    return liberties


class _SearchTimeout(Exception):
    """Internal signal raised when alpha_beta_search reaches its time budget."""


def alpha_beta_search(
    state: Any,
    max_depth: int,
    is_maximizing: bool,
    get_moves_fn: Callable[[Any, bool], list[Any]],
    apply_move_fn: Callable[[Any, Any, bool], Any],
    evaluate_fn: Callable[[Any], float],
    is_terminal_fn: Callable[[Any], bool] | None = None,
    time_limit: float = 0.25,
    noise: float = 0.0,
    rng: random.Random | None = None,
) -> tuple[Any | None, float]:
    """Generic depth- & time-bounded Minimax with Alpha-Beta pruning."""
    moves = get_moves_fn(state, is_maximizing)
    if not moves:
        return None, evaluate_fn(state)

    prng = rng or random
    deadline = time.perf_counter() + max(0.02, time_limit)
    nodes_visited = 0

    def alphabeta(st: Any, depth: int, alpha: float, beta: float, maximizing: bool) -> float:
        nonlocal nodes_visited
        nodes_visited += 1
        if (nodes_visited & 63) == 0 and time.perf_counter() >= deadline:
            raise _SearchTimeout()
        if depth <= 0 or (is_terminal_fn is not None and is_terminal_fn(st)):
            return evaluate_fn(st)

        child_moves = get_moves_fn(st, maximizing)
        if not child_moves:
            return evaluate_fn(st)

        if maximizing:
            val = float("-inf")
            for mv in child_moves:
                nxt = apply_move_fn(st, mv, True)
                val = max(val, alphabeta(nxt, depth - 1, alpha, beta, False))
                alpha = max(alpha, val)
                if alpha >= beta:
                    break
            return val
        else:
            val = float("inf")
            for mv in child_moves:
                nxt = apply_move_fn(st, mv, False)
                val = min(val, alphabeta(nxt, depth - 1, alpha, beta, True))
                beta = min(beta, val)
                if alpha >= beta:
                    break
            return val

    best_score = float("-inf") if is_maximizing else float("inf")
    best_moves: list[Any] = [moves[0]]
    alpha = float("-inf")
    beta = float("inf")

    for idx, mv in enumerate(moves):
        try:
            nxt = apply_move_fn(state, mv, is_maximizing)
            score = alphabeta(nxt, max_depth - 1, alpha, beta, not is_maximizing)
            if noise > 0.0:
                score += prng.uniform(-noise, noise)
        except _SearchTimeout:
            if idx == 0:
                return moves[0], evaluate_fn(apply_move_fn(state, moves[0], is_maximizing))
            break

        if is_maximizing:
            if score > best_score + 1e-9:
                best_score = score
                best_moves = [mv]
            elif abs(score - best_score) <= 1e-9:
                best_moves.append(mv)
            alpha = max(alpha, best_score)
        else:
            if score < best_score - 1e-9:
                best_score = score
                best_moves = [mv]
            elif abs(score - best_score) <= 1e-9:
                best_moves.append(mv)
            beta = min(beta, best_score)

    return prng.choice(best_moves), best_score
