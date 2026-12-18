"""Quoridor — 9x9 Maze Race with straight/diagonal jumps, wall grooves & BFS validation."""

from __future__ import annotations

import random
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.grid_engine import bfs_distance, bfs_shortest_path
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

GRID_N = 9
WALL_N = 8
DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))


class QuoridorGame(BaseGame):
    """9x9 Quoridor with straight & diagonal pawn jumps and strict BFS wall validation."""

    BOARD_X = 42
    BOARD_Y = 46
    CELL = 26
    GAP = 6
    PITCH = CELL + GAP  # 32px -> total board = 9*26 + 8*6 = 282px

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        self.positions: list[tuple[int, int]] = [(8, 4), (0, 4)]
        self.walls_left: list[int] = [10, 10]
        self.walls: set[tuple[str, int, int]] = set()
        self.turn: int = 0
        self.winner: int | None = None
        self.last_action: dict[str, Any] | None = None

        # Local UI interaction state
        self.input_mode: str = "move"  # "move" | "wall"
        self.wall_orient: str = "H"    # "H" | "V"
        self._hover_cell: tuple[int, int] | None = None
        self._hover_wall: tuple[int, int] | None = None

        self.panel = pygame.Rect(354, 44, 272, 288)
        self.btn_mode_move = PixelButton(
            (self.panel.left + 12, self.panel.top + 150, 120, 26),
            "MOVE",
            lambda: self._set_input_mode("move"),
            border=ELECTRIC_CYAN,
            hover_border=COIN_GOLD,
            font_size="xs",
        )
        self.btn_mode_wall = PixelButton(
            (self.panel.left + 140, self.panel.top + 150, 120, 26),
            "WALL (W)",
            lambda: self._set_input_mode("wall"),
            border=NEON_ORANGE,
            hover_border=COIN_GOLD,
            font_size="xs",
        )
        self.btn_rotate = PixelButton(
            (self.panel.left + 12, self.panel.top + 182, 248, 24),
            "ROTATE (R)",
            self._toggle_orient,
            border=COIN_GOLD,
            hover_border=ELECTRIC_CYAN,
            font_size="xs",
        )
        self.btn_again = PixelButton(
            (self.panel.left + 16, self.panel.bottom - 38, self.panel.w - 32, 28),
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
        self.positions = [(8, 4), (0, 4)]
        self.walls_left = [10, 10]
        self.walls = set()
        self.turn = 0
        self.winner = None
        self.last_action = None
        self.input_mode = "move"
        self.wall_orient = "H"
        self.particles.clear()

    def _set_input_mode(self, mode: str) -> None:
        self.input_mode = mode

    def _toggle_orient(self) -> None:
        self.wall_orient = "V" if self.wall_orient == "H" else "H"

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def is_game_over(self) -> bool:
        return self.winner is not None

    def get_winner(self) -> int | None:
        return self.winner

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        return 1 if self.turn == 1 else None

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.is_game_over() and self.winner == 0:
            diff = self.session.difficulty.upper() if self.session else "BOT"
            return (100 + self.walls_left[0] * 25, f"QDR({diff})")
        return None

    @staticmethod
    def is_blocked(walls: set[tuple[str, int, int]], a: tuple[int, int], b: tuple[int, int]) -> bool:
        """Return True if a wall blocks direct orthogonal movement between adjacent cells a and b."""
        ar, ac = a
        br, bc = b
        if ar == br:
            c_left = min(ac, bc)
            return ("V", ar, c_left) in walls or ("V", ar - 1, c_left) in walls
        if ac == bc:
            r_top = min(ar, br)
            return ("H", r_top, ac) in walls or ("H", r_top, ac - 1) in walls
        return True

    @classmethod
    def open_neighbors(cls, walls: set[tuple[str, int, int]], cell: tuple[int, int]) -> list[tuple[int, int]]:
        r, c = cell
        out: list[tuple[int, int]] = []
        for dr, dc in DIRS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < GRID_N and 0 <= nc < GRID_N and not cls.is_blocked(walls, cell, (nr, nc)):
                out.append((nr, nc))
        return out

    @classmethod
    def bfs_dist_to_goal(cls, walls: set[tuple[str, int, int]], pos: tuple[int, int], pid: int) -> int | None:
        goal_row = 0 if pid == 0 else GRID_N - 1
        return bfs_distance(
            pos,
            lambda n: n[0] == goal_row,
            lambda n: cls.open_neighbors(walls, n),
        )

    @classmethod
    def bfs_path_to_goal(cls, walls: set[tuple[str, int, int]], pos: tuple[int, int], pid: int) -> list[tuple[int, int]] | None:
        goal_row = 0 if pid == 0 else GRID_N - 1
        return bfs_shortest_path(
            pos,
            lambda n: n[0] == goal_row,
            lambda n: cls.open_neighbors(walls, n),
        )

    @classmethod
    def legal_pawn_moves(
        cls,
        positions: list[tuple[int, int]],
        walls: set[tuple[str, int, int]],
        pid: int,
    ) -> list[tuple[int, int]]:
        cur = positions[pid]
        opp = positions[1 - pid]
        moves: list[tuple[int, int]] = []

        for dr, dc in DIRS:
            nr, nc = cur[0] + dr, cur[1] + dc
            if not (0 <= nr < GRID_N and 0 <= nc < GRID_N):
                continue
            if cls.is_blocked(walls, cur, (nr, nc)):
                continue

            if (nr, nc) != opp:
                moves.append((nr, nc))
                continue

            # Opponent stands adjacent with no wall between: straight or diagonal jump
            jr, jc = opp[0] + dr, opp[1] + dc
            if 0 <= jr < GRID_N and 0 <= jc < GRID_N and not cls.is_blocked(walls, opp, (jr, jc)):
                moves.append((jr, jc))
            else:
                perp_dirs = ((0, -1), (0, 1)) if dr != 0 else ((-1, 0), (1, 0))
                for pdr, pdc in perp_dirs:
                    sr, sc = opp[0] + pdr, opp[1] + pdc
                    if 0 <= sr < GRID_N and 0 <= sc < GRID_N and not cls.is_blocked(walls, opp, (sr, sc)):
                        moves.append((sr, sc))
        return moves

    @classmethod
    def validate_wall(
        cls,
        positions: list[tuple[int, int]],
        walls: set[tuple[str, int, int]],
        orient: str,
        wr: int,
        wc: int,
    ) -> tuple[bool, str]:
        if orient not in ("H", "V"):
            return False, "invalid_orient"
        if not (0 <= wr < WALL_N and 0 <= wc < WALL_N):
            return False, "wall_out_of_bounds"

        other = "V" if orient == "H" else "H"
        if (orient, wr, wc) in walls:
            return False, "wall_overlap"
        if (other, wr, wc) in walls:
            return False, "wall_cross"
        if orient == "H":
            if ("H", wr, wc - 1) in walls or ("H", wr, wc + 1) in walls:
                return False, "wall_overlap"
        else:
            if ("V", wr - 1, wc) in walls or ("V", wr + 1, wc) in walls:
                return False, "wall_overlap"

        test_walls = set(walls)
        test_walls.add((orient, wr, wc))
        if cls.bfs_dist_to_goal(test_walls, positions[0], 0) is None:
            return False, "blocks_path"
        if cls.bfs_dist_to_goal(test_walls, positions[1], 1) is None:
            return False, "blocks_path"
        return True, ""

    @staticmethod
    def _parse_coord(raw: Any) -> tuple[int, int] | None:
        if not isinstance(raw, (list, tuple)) or len(raw) != 2:
            return None
        r, c = raw[0], raw[1]
        if not isinstance(r, int) or not isinstance(c, int):
            return None
        if 0 <= r < GRID_N and 0 <= c < GRID_N:
            return (r, c)
        return None

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        if player_id != self.turn:
            return False, "not_your_turn"

        atype = action.get("type")
        if atype == "move":
            dst = self._parse_coord(action.get("dst"))
            if dst is None:
                return False, "invalid_coord"
            if dst not in self.legal_pawn_moves(self.positions, self.walls, player_id):
                return False, "illegal_move"

            self.positions[player_id] = dst
            self.last_action = {"type": "move", "dst": [dst[0], dst[1]], "by": player_id}
            cx, cy = self._cell_center(dst[0], dst[1])
            col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
            self.particles.emit_sparkle(cx, cy, color=col)
            self.play_sfx("move")

            goal_row = 0 if player_id == 0 else GRID_N - 1
            if dst[0] == goal_row:
                self.winner = player_id
                self._trigger_end_fx()
            else:
                self.turn = 1 - player_id
            return True, ""

        if atype == "wall":
            if self.walls_left[player_id] <= 0:
                return False, "no_walls_left"
            orient = action.get("orient")
            wr = action.get("r")
            wc = action.get("c")
            if not isinstance(orient, str) or not isinstance(wr, int) or not isinstance(wc, int):
                return False, "invalid_wall"
            ok, reason = self.validate_wall(self.positions, self.walls, orient, wr, wc)
            if not ok:
                return False, reason

            self.walls.add((orient, wr, wc))
            self.walls_left[player_id] -= 1
            self.last_action = {"type": "wall", "orient": orient, "r": wr, "c": wc, "by": player_id}
            wx, wy = self._wall_center(wr, wc)
            self.particles.emit_sparkle(wx, wy, color=NEON_ORANGE)
            self.play_sfx("wall")
            self.turn = 1 - player_id
            return True, ""

        return False, "invalid_action"

    def _trigger_end_fx(self) -> None:
        if self.winner is not None:
            col = ELECTRIC_CYAN if self.winner == 0 else ARCADE_MAGENTA
            cx, cy = self._cell_center(self.positions[self.winner][0], self.positions[self.winner][1])
            self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, CRISP_WHITE], count=26, speed=110.0)
            self.shake.trigger(magnitude=4, duration=0.22)
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "positions": [[p[0], p[1]] for p in self.positions],
            "walls_left": list(self.walls_left),
            "walls": [[o, r, c] for (o, r, c) in sorted(self.walls)],
            "turn": self.turn,
            "winner": self.winner,
            "last_action": self.last_action,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_over = self.is_game_over()
        old_last = self.last_action

        pos_raw = state.get("positions", [[8, 4], [0, 4]])
        self.positions = [(int(pos_raw[0][0]), int(pos_raw[0][1])), (int(pos_raw[1][0]), int(pos_raw[1][1]))]
        self.walls_left = list(state.get("walls_left", [10, 10]))
        self.walls = {(str(w[0]), int(w[1]), int(w[2])) for w in state.get("walls", [])}
        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.last_action = state.get("last_action")

        if self.last_action and self.last_action != old_last:
            if self.last_action.get("type") == "move":
                d = self.last_action["dst"]
                cx, cy = self._cell_center(int(d[0]), int(d[1]))
                by = int(self.last_action.get("by", 0))
                self.particles.emit_sparkle(cx, cy, color=ELECTRIC_CYAN if by == 0 else ARCADE_MAGENTA)
                self.play_sfx("move")
            elif self.last_action.get("type") == "wall":
                wx, wy = self._wall_center(int(self.last_action["r"]), int(self.last_action["c"]))
                self.particles.emit_sparkle(wx, wy, color=NEON_ORANGE)
                self.play_sfx("wall")

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    def _candidate_walls_near_opponent(self, opp: int) -> list[tuple[str, int, int]]:
        """Collect valid candidate walls along opponent's shortest path & immediate neighborhood."""
        candidates: set[tuple[str, int, int]] = set()
        path = self.bfs_path_to_goal(self.walls, self.positions[opp], opp) or [self.positions[opp]]
        anchors = path[:5]
        for ar, ac in anchors:
            for dr in (-1, 0):
                for dc in (-1, 0):
                    wr, wc = ar + dr, ac + dc
                    if 0 <= wr < WALL_N and 0 <= wc < WALL_N:
                        candidates.add(("H", wr, wc))
                        candidates.add(("V", wr, wc))
        valid: list[tuple[str, int, int]] = []
        for o, wr, wc in candidates:
            ok, _ = self.validate_wall(self.positions, self.walls, o, wr, wc)
            if ok:
                valid.append((o, wr, wc))
        return valid

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or self.turn != player_id:
            return None

        opp = 1 - player_id
        legal_moves = self.legal_pawn_moves(self.positions, self.walls, player_id)
        if not legal_moves:
            return None

        goal_row = 0 if player_id == 0 else GRID_N - 1
        for mv in legal_moves:
            if mv[0] == goal_row:
                return {"type": "move", "dst": [mv[0], mv[1]]}

        if difficulty == "easy":
            if self.walls_left[player_id] > 0 and self._rng.random() < 0.22:
                cands = self._candidate_walls_near_opponent(opp)
                if cands:
                    o, wr, wc = self._rng.choice(cands)
                    return {"type": "wall", "orient": o, "r": wr, "c": wc}

            # Follow BFS shortest path
            scored_moves: list[tuple[int, tuple[int, int]]] = []
            for mv in legal_moves:
                d = self.bfs_dist_to_goal(self.walls, mv, player_id)
                if d is not None:
                    scored_moves.append((d, mv))
            if scored_moves:
                best_d = min(d for d, _ in scored_moves)
                best_mvs = [mv for d, mv in scored_moves if d == best_d]
                pick = self._rng.choice(best_mvs)
            else:
                pick = self._rng.choice(legal_moves)
            return {"type": "move", "dst": [pick[0], pick[1]]}

        # Hard Bot: BFS distance delta evaluation comparing pawn progress vs strategic wall placement
        d_bot_cur = self.bfs_dist_to_goal(self.walls, self.positions[player_id], player_id) or 99
        d_opp_cur = self.bfs_dist_to_goal(self.walls, self.positions[opp], opp) or 99

        best_score = float("-inf")
        best_action: dict[str, Any] | None = None

        for mv in legal_moves:
            d_after = self.bfs_dist_to_goal(self.walls, mv, player_id)
            if d_after is None:
                continue
            sc = (d_opp_cur - d_after) * 10.0 - d_after * 0.5
            # Slight center preference
            sc -= abs(mv[1] - 4) * 0.05
            if sc > best_score:
                best_score = sc
                best_action = {"type": "move", "dst": [mv[0], mv[1]]}

        # Consider placing a wall if opponent is close or threatening to overtake
        if self.walls_left[player_id] > 0 and (d_opp_cur <= d_bot_cur + 2 or d_opp_cur <= 5):
            wall_cost = 4.5 if self.walls_left[player_id] >= 5 else 7.5
            cur_diff = d_opp_cur - d_bot_cur
            for o, wr, wc in self._candidate_walls_near_opponent(opp):
                tw = set(self.walls)
                tw.add((o, wr, wc))
                d_opp_w = self.bfs_dist_to_goal(tw, self.positions[opp], opp)
                d_bot_w = self.bfs_dist_to_goal(tw, self.positions[player_id], player_id)
                if d_opp_w is None or d_bot_w is None:
                    continue
                new_diff = d_opp_w - d_bot_w
                if new_diff <= cur_diff:
                    continue
                sc = new_diff * 10.0 - d_bot_w * 0.5 - wall_cost
                if sc > best_score:
                    best_score = sc
                    best_action = {"type": "wall", "orient": o, "r": wr, "c": wc}

        if best_action is None:
            pick = legal_moves[0]
            best_action = {"type": "move", "dst": [pick[0], pick[1]]}
        return best_action

    def _cell_rect(self, r: int, c: int) -> pygame.Rect:
        return pygame.Rect(self.BOARD_X + c * self.PITCH, self.BOARD_Y + r * self.PITCH, self.CELL, self.CELL)

    def _cell_center(self, r: int, c: int) -> tuple[int, int]:
        return self._cell_rect(r, c).center

    def _wall_center(self, wr: int, wc: int) -> tuple[int, int]:
        x = self.BOARD_X + wc * self.PITCH + self.CELL + self.GAP // 2
        y = self.BOARD_Y + wr * self.PITCH + self.CELL + self.GAP // 2
        return (x, y)

    def _wall_rect(self, orient: str, wr: int, wc: int) -> pygame.Rect:
        if orient == "H":
            x = self.BOARD_X + wc * self.PITCH
            y = self.BOARD_Y + wr * self.PITCH + self.CELL
            return pygame.Rect(x, y, self.CELL * 2 + self.GAP, self.GAP)
        x = self.BOARD_X + wc * self.PITCH + self.CELL
        y = self.BOARD_Y + wr * self.PITCH
        return pygame.Rect(x, y, self.GAP, self.CELL * 2 + self.GAP)

    def _pos_to_cell(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        mx, my = pos
        for r in range(GRID_N):
            for c in range(GRID_N):
                if self._cell_rect(r, c).collidepoint(mx, my):
                    return (r, c)
        return None

    def _pos_to_wall_slot(self, pos: tuple[int, int]) -> tuple[int, int] | None:
        mx, my = pos
        best: tuple[int, int] | None = None
        best_d2 = 18 * 18
        for wr in range(WALL_N):
            for wc in range(WALL_N):
                wx, wy = self._wall_center(wr, wc)
                d2 = (mx - wx) ** 2 + (my - wy) ** 2
                if d2 < best_d2:
                    best_d2 = d2
                    best = (wr, wc)
        return best

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return

        audio = self.app.audio if self.app else None
        if self.btn_mode_move.handle_event(event, audio=audio):
            return
        if self.btn_mode_wall.handle_event(event, audio=audio):
            return
        if self.btn_rotate.handle_event(event, audio=audio):
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_w:
                self.input_mode = "wall" if self.input_mode == "move" else "move"
                self.play_sfx("click")
                return
            if event.key == pygame.K_r:
                self._toggle_orient()
                self.play_sfx("click")
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_cell = self._pos_to_cell(event.pos)
            self._hover_wall = self._pos_to_wall_slot(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._toggle_orient()
            self.play_sfx("click")
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_game_over() or self.turn != self.local_player_id:
                if self._pos_to_cell(event.pos) or self._pos_to_wall_slot(event.pos):
                    self.play_sfx("error")
                return

            if self.input_mode == "wall":
                slot = self._pos_to_wall_slot(event.pos)
                if slot is None:
                    return
                if self.walls_left[self.local_player_id] <= 0:
                    self.play_sfx("error")
                    return
                ok, _ = self.validate_wall(self.positions, self.walls, self.wall_orient, slot[0], slot[1])
                if not ok:
                    self.play_sfx("error")
                    return
                self.submit_action({"type": "wall", "orient": self.wall_orient, "r": slot[0], "c": slot[1]})
                return

            cell = self._pos_to_cell(event.pos)
            if cell is None:
                return
            if cell in self.legal_pawn_moves(self.positions, self.walls, self.local_player_id):
                self.submit_action({"type": "move", "dst": [cell[0], cell[1]]})
            else:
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
        total_px = GRID_N * self.CELL + WALL_N * self.GAP
        frame = pygame.Rect(self.BOARD_X - 8 + sx, self.BOARD_Y - 8 + sy, total_px + 16, total_px + 16)
        draw_panel(surface, frame, fill=DEEP_CABINET, border=NEON_ORANGE, accent=COIN_GOLD)

        is_my_turn = not self.is_game_over() and self.turn == self.local_player_id
        legal_moves = set(self.legal_pawn_moves(self.positions, self.walls, self.local_player_id)) if (is_my_turn and self.input_mode == "move") else set()

        # Draw 9x9 cells
        for r in range(GRID_N):
            for c in range(GRID_N):
                cr = self._cell_rect(r, c).move(sx, sy)
                if r == 0:
                    fill = dim_color(ELECTRIC_CYAN, 0.22)
                elif r == GRID_N - 1:
                    fill = dim_color(ARCADE_MAGENTA, 0.22)
                else:
                    fill = ARCADE_VOID
                border = CRT_SLATE
                if (r, c) in legal_moves:
                    border = LASER_GREEN
                    if self._hover_cell == (r, c):
                        fill = dim_color(LASER_GREEN, 0.35)
                pygame.draw.rect(surface, fill, cr)
                pygame.draw.rect(surface, border, cr, 1)

                if (r, c) in legal_moves:
                    pygame.draw.circle(surface, LASER_GREEN, cr.center, 4)

        # Placed walls
        for orient, wr, wc in self.walls:
            wrect = self._wall_rect(orient, wr, wc).move(sx, sy)
            pygame.draw.rect(surface, RETRO_WOOD, wrect)
            pygame.draw.rect(surface, COIN_GOLD, wrect, 1)

        # Wall hover preview
        if is_my_turn and self.input_mode == "wall" and self._hover_wall is not None:
            wr, wc = self._hover_wall
            ok = self.walls_left[self.local_player_id] > 0 and self.validate_wall(self.positions, self.walls, self.wall_orient, wr, wc)[0]
            prect = self._wall_rect(self.wall_orient, wr, wc).move(sx, sy)
            col = LASER_GREEN if ok else DANGER_RED
            pygame.draw.rect(surface, dim_color(col, 0.45), prect)
            pygame.draw.rect(surface, col, prect, 2)

        # Pawns
        for pid, pos in enumerate(self.positions):
            cr = self._cell_rect(pos[0], pos[1]).move(sx, sy)
            cx, cy = cr.center
            col = ELECTRIC_CYAN if pid == 0 else ARCADE_MAGENTA
            pygame.draw.circle(surface, INK_BLACK, (cx + 1, cy + 2), 9)
            pygame.draw.circle(surface, dim_color(col, 0.55), (cx, cy), 9)
            pygame.draw.circle(surface, col, (cx, cy), 7)
            pygame.draw.circle(surface, CRISP_WHITE, (cx - 2, cy - 2), 2)
            if pid == self.turn and not self.is_game_over():
                pygame.draw.circle(surface, COIN_GOLD, (cx, cy), 10, 1)

        # Right Panel
        if self.app is not None:
            t = self.app.i18n.t
            draw_panel(surface, self.panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=NEON_ORANGE)

            if self.is_game_over():
                status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                st_col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
            elif is_my_turn:
                status, st_col = t("common.your_turn"), ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status, st_col = t("common.bot_thinking"), ARCADE_MAGENTA
            else:
                status, st_col = t("common.wait_turn"), ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (self.panel.centerx, self.panel.top + 22), size="lg", color=st_col, bold=True, align="center")

            for pid, y_off, col, goal_txt in (
                (0, 46, ELECTRIC_CYAN, t("qdr.goal_top")),
                (1, 96, ARCADE_MAGENTA, t("qdr.goal_bot")),
            ):
                box = pygame.Rect(self.panel.left + 12, self.panel.top + y_off, self.panel.w - 24, 42)
                active = (self.turn == pid) and not self.is_game_over()
                draw_panel(surface, box, fill=ARCADE_VOID, border=col if active else CRT_SLATE, shadow=False)
                if pid == 0:
                    lbl = f"P1 • {t('common.you')}" if self.local_player_id == 0 else "P1"
                else:
                    opp = self.session.opponent_name() if self.session else "P2"
                    lbl = f"P2 • {t('common.you')}" if self.local_player_id == 1 else opp

                self.app.fonts.draw_text(surface, lbl, (box.left + 8, box.top + 13), size="sm", color=col, bold=True, align="midleft")
                self.app.fonts.draw_text(surface, goal_txt, (box.left + 8, box.top + 30), size="xs", color=PARCHMENT, align="midleft")
                self.app.fonts.draw_text(
                    surface,
                    t("qdr.walls_n", n=self.walls_left[pid]),
                    (box.right - 8, box.centery),
                    size="xs",
                    color=COIN_GOLD,
                    bold=True,
                    align="midright",
                )

            self.btn_mode_move.active = self.input_mode == "move"
            self.btn_mode_wall.active = self.input_mode == "wall"
            self.btn_mode_move.draw(surface, self.app.fonts, label_override=t("qdr.mode_move"))
            self.btn_mode_wall.draw(surface, self.app.fonts, label_override=t("qdr.mode_wall"))
            orient_lbl = t("qdr.orient_h") if self.wall_orient == "H" else t("qdr.orient_v")
            self.btn_rotate.draw(surface, self.app.fonts, label_override=orient_lbl)

            hint = t("qdr.hint_wall") if self.input_mode == "wall" else t("qdr.hint_move")
            lines = self.app.fonts.wrap_text(hint, self.panel.w - 28, size="xs")
            ly = self.panel.top + 216
            for line in lines[:2]:
                self.app.fonts.draw_text(surface, line, (self.panel.centerx, ly), size="xs", color=CRISP_WHITE, align="center")
                ly += 14

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
