"""Go / Weiqi (Cờ Vây) — 9x9 / 13x13 / 19x19 with Capture, No-Suicide, Ko, Chinese Area Scoring & MC Bot."""

from __future__ import annotations

import random
import time
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.grid_engine import (
    GridLayout,
    all_connected_components,
    connected_component,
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
    PARCHMENT,
    RETRO_WOOD,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

HOSHI_POINTS: dict[int, tuple[tuple[int, int], ...]] = {
    9: ((2, 2), (2, 6), (4, 4), (6, 2), (6, 6)),
    13: ((3, 3), (3, 6), (3, 9), (6, 3), (6, 6), (6, 9), (9, 3), (9, 6), (9, 9)),
    19: (
        (3, 3), (3, 9), (3, 15),
        (9, 3), (9, 9), (9, 15),
        (15, 3), (15, 9), (15, 15),
    ),
}


class GoGame(BaseGame):
    """Weiqi / Go supporting 9x9, 13x13, and 19x19 with Ko, Chinese Scoring & Monte Carlo Hard Bot."""

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        raw_size = int(session.options.get("board_size", 9)) if session is not None else 9
        self.board_size: int = raw_size if raw_size in (9, 13, 19) else 9
        self.komi: float = 7.5 if self.board_size == 19 else 6.5

        self.layout = GridLayout.centered(
            self.board_size,
            self.board_size,
            right_panel_w=264,
            pad=14,
            mode="intersections",
        )

        self.board: list[list[int | None]] = []
        self.turn: int = 0  # 0 = Black, 1 = White
        self.captures: list[int] = [0, 0]
        self.consecutive_passes: int = 0
        self.prev_board_hash: str | None = None
        self.last_move: list[int] | None = None
        self.phase: str = "playing"  # playing | scoring | game_over
        self.dead_stones: set[tuple[int, int]] = set()
        self.score_confirmed: list[bool] = [False, False]
        self.final_scores: dict[str, float] | None = None
        self.winner: int | None = None
        self.resigned_by: int | None = None
        self.win_streak: int = 0

        self.ko_flash_timer: float = 0.0
        self.status_msg_key: str = ""
        self._hover_node: tuple[int, int] | None = None

        panel = self.layout.panel_rect()
        bx = panel.left + 12
        bw = (panel.w - 30) // 2
        self.btn_pass = PixelButton((bx, panel.bottom - 62, bw, 24), "", lambda: self._act({"type": "pass"}), hover_border=COIN_GOLD, font_size="xs")
        self.btn_resign = PixelButton((bx + bw + 6, panel.bottom - 62, bw, 24), "", lambda: self._act({"type": "resign"}), hover_border=DANGER_RED, font_size="xs")
        self.btn_confirm_score = PixelButton((bx, panel.bottom - 62, bw, 24), "", lambda: self._act({"type": "confirm_score"}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_resume_play = PixelButton((bx + bw + 6, panel.bottom - 62, bw, 24), "", lambda: self._act({"type": "resume_play"}), hover_border=ELECTRIC_CYAN, font_size="xs")

        self.reset()

    def _act(self, action: dict[str, Any]) -> None:
        if not self.submit_action(action):
            self.play_sfx("error")

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        n = self.board_size
        self.board = [[None] * n for _ in range(n)]
        self.turn = 0
        self.captures = [0, 0]
        self.consecutive_passes = 0
        self.prev_board_hash = None
        self.last_move = None
        self.phase = "playing"
        self.dead_stones = set()
        self.score_confirmed = [False, False]
        self.final_scores = None
        self.winner = None
        self.resigned_by = None
        self.ko_flash_timer = 0.0
        self.status_msg_key = ""

    def _neighbors(self, pos: tuple[int, int]) -> list[tuple[int, int]]:
        r, c = pos
        n = self.board_size
        out: list[tuple[int, int]] = []
        if r > 0:
            out.append((r - 1, c))
        if r + 1 < n:
            out.append((r + 1, c))
        if c > 0:
            out.append((r, c - 1))
        if c + 1 < n:
            out.append((r, c + 1))
        return out

    @staticmethod
    def _hash_board(board: list[list[int | None]]) -> str:
        return "".join("." if cell is None else str(cell) for row in board for cell in row)

    def _try_place_on(
        self,
        board: list[list[int | None]],
        r: int,
        c: int,
        color: int,
        forbidden_hash: str | None,
    ) -> tuple[bool, str, list[list[int | None]] | None, int]:
        n = self.board_size
        if not (0 <= r < n and 0 <= c < n):
            return False, "out_of_board", None, 0
        if board[r][c] is not None:
            return False, "occupied", None, 0

        cand = [row[:] for row in board]
        cand[r][c] = color
        enemy = 1 - color
        captured = 0

        # 1. Remove any adjacent enemy clusters with 0 liberties
        for nb in self._neighbors((r, c)):
            nr, nc = nb
            if cand[nr][nc] == enemy:
                grp = connected_component(nb, self._neighbors, lambda p: cand[p[0]][p[1]] == enemy)
                libs = group_liberties(grp, self._neighbors, lambda p: cand[p[0]][p[1]] is None)
                if not libs:
                    for gr, gc in grp:
                        cand[gr][gc] = None
                    captured += len(grp)

        # 2. Check own cluster liberties (No Suicide!)
        own_grp = connected_component((r, c), self._neighbors, lambda p: cand[p[0]][p[1]] == color)
        own_libs = group_liberties(own_grp, self._neighbors, lambda p: cand[p[0]][p[1]] is None)
        if not own_libs:
            return False, "suicide", None, 0

        # 3. Check Ko repetition
        cand_hash = self._hash_board(cand)
        if forbidden_hash is not None and cand_hash == forbidden_hash:
            return False, "ko", None, 0

        return True, "", cand, captured

    def compute_chinese_score(self) -> dict[str, Any]:
        """Chinese Area Scoring: live stones + surrounded empty territory + Komi."""
        n = self.board_size
        clean = [row[:] for row in self.board]
        for dr, dc in self.dead_stones:
            if 0 <= dr < n and 0 <= dc < n:
                clean[dr][dc] = None

        live_black = sum(1 for r in range(n) for c in range(n) if clean[r][c] == 0)
        live_white = sum(1 for r in range(n) for c in range(n) if clean[r][c] == 1)

        empty_nodes = [(r, c) for r in range(n) for c in range(n) if clean[r][c] is None]
        empty_regions = all_connected_components(
            empty_nodes,
            self._neighbors,
            lambda p: clean[p[0]][p[1]] is None,
        )
        black_terr: set[tuple[int, int]] = set()
        white_terr: set[tuple[int, int]] = set()

        for reg in empty_regions:
            border_colors: set[int] = set()
            for node in reg:
                for nr, nc in self._neighbors(node):
                    val = clean[nr][nc]
                    if val is not None:
                        border_colors.add(val)
            if border_colors == {0}:
                black_terr.update(reg)
            elif border_colors == {1}:
                white_terr.update(reg)

        b_score = float(live_black + len(black_terr))
        w_score = float(live_white + len(white_terr)) + self.komi
        return {
            "black": b_score,
            "white": w_score,
            "black_stones": live_black,
            "white_stones": live_white,
            "black_terr": black_terr,
            "white_terr": white_terr,
        }

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        atype = action.get("type")

        if atype == "resign":
            if player_id not in (0, 1):
                return False, "invalid_player"
            self.resigned_by = player_id
            self.winner = 1 - player_id
            self.phase = "game_over"
            if self.session is not None and self.session.mode == "offline":
                self.win_streak = self.win_streak + 1 if self.winner == 0 else 0
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            return True, ""

        if self.phase == "scoring":
            if atype == "toggle_dead":
                r, c = int(action.get("r", -1)), int(action.get("c", -1))
                if not (0 <= r < self.board_size and 0 <= c < self.board_size):
                    return False, "out_of_board"
                color = self.board[r][c]
                if color is None:
                    return False, "empty_node"
                grp = connected_component((r, c), self._neighbors, lambda p: self.board[p[0]][p[1]] == color)
                if (r, c) in self.dead_stones:
                    self.dead_stones.difference_update(grp)
                else:
                    self.dead_stones.update(grp)
                self.score_confirmed = [False, False]
                self.play_sfx("flip")
                return True, ""
            if atype == "confirm_score":
                if player_id not in (0, 1):
                    return False, "invalid_player"
                self.score_confirmed[player_id] = True
                self.play_sfx("click")
                if self.score_confirmed[0] and self.score_confirmed[1]:
                    sc = self.compute_chinese_score()
                    self.final_scores = {"black": sc["black"], "white": sc["white"]}
                    self.winner = 0 if sc["black"] > sc["white"] else 1
                    self.phase = "game_over"
                    if self.session is not None and self.session.mode == "offline":
                        self.win_streak = self.win_streak + 1 if self.winner == 0 else 0
                    self.play_sfx("win" if self.winner == self.local_player_id else "lose")
                return True, ""
            if atype == "resume_play":
                self.phase = "playing"
                self.consecutive_passes = 0
                self.dead_stones.clear()
                self.score_confirmed = [False, False]
                self.turn = 0 if player_id == 1 else 1
                self.play_sfx("click")
                return True, ""
            return False, "scoring_phase"

        if player_id != self.turn:
            return False, "not_your_turn"

        if atype == "pass":
            self.consecutive_passes += 1
            self.prev_board_hash = None
            self.last_move = None
            self.status_msg_key = "go.msg_pass"
            self.play_sfx("click")
            if self.consecutive_passes >= 2:
                self.phase = "scoring"
                self.dead_stones.clear()
                self.score_confirmed = [False, False]
                self.status_msg_key = "go.msg_scoring"
            else:
                self.turn = 1 - self.turn
            return True, ""

        if atype == "place":
            r = int(action.get("r", -1))
            c = int(action.get("c", -1))
            old_hash = self._hash_board(self.board)
            ok, reason, new_board, captured = self._try_place_on(self.board, r, c, player_id, self.prev_board_hash)
            if not ok or new_board is None:
                if reason == "ko":
                    self.ko_flash_timer = 1.2
                    self.status_msg_key = "go.ko_alert"
                    self.play_sfx("ko")
                elif reason == "suicide":
                    self.status_msg_key = "go.suicide_alert"
                    self.play_sfx("error")
                return False, reason

            self.prev_board_hash = old_hash
            self.board = new_board
            self.captures[player_id] += captured
            self.consecutive_passes = 0
            self.last_move = [r, c]
            self.status_msg_key = ""
            self.turn = 1 - self.turn

            px, py = self.layout.node_pos(r, c)
            if captured > 0:
                self.play_sfx("capture")
                self.shake.trigger(3, 0.14)
                self.particles.emit_burst(px, py, [COIN_GOLD, ELECTRIC_CYAN], count=10, speed=70.0, life=0.25, size=2)
            else:
                self.play_sfx("place")
            return True, ""

        return False, "invalid_action"

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board_size": self.board_size,
            "komi": self.komi,
            "board": [row[:] for row in self.board],
            "turn": self.turn,
            "captures": list(self.captures),
            "consecutive_passes": self.consecutive_passes,
            "prev_board_hash": self.prev_board_hash,
            "last_move": self.last_move,
            "phase": self.phase,
            "dead_stones": [[r, c] for r, c in sorted(self.dead_stones)],
            "score_confirmed": list(self.score_confirmed),
            "final_scores": self.final_scores,
            "winner": self.winner,
            "resigned_by": self.resigned_by,
            "win_streak": self.win_streak,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        new_size = int(state.get("board_size", self.board_size))
        if new_size != self.board_size:
            self.board_size = new_size
            self.layout = GridLayout.centered(self.board_size, self.board_size, right_panel_w=264, pad=14, mode="intersections")
        self.komi = float(state.get("komi", self.komi))
        self.board = [list(row) for row in state.get("board", self.board)]
        self.turn = int(state.get("turn", 0))
        self.captures = [int(x) for x in state.get("captures", [0, 0])]
        self.consecutive_passes = int(state.get("consecutive_passes", 0))
        self.prev_board_hash = state.get("prev_board_hash")
        self.last_move = state.get("last_move")
        self.phase = str(state.get("phase", "playing"))
        self.dead_stones = {(int(p[0]), int(p[1])) for p in state.get("dead_stones", [])}
        self.score_confirmed = [bool(x) for x in state.get("score_confirmed", [False, False])]
        self.final_scores = state.get("final_scores")
        self.winner = state.get("winner")
        self.resigned_by = state.get("resigned_by")
        self.win_streak = int(state.get("win_streak", 0))

    def _is_true_eye(self, board: list[list[int | None]], r: int, c: int, color: int) -> bool:
        n = self.board_size
        for nr, nc in self._neighbors((r, c)):
            if board[nr][nc] != color:
                return False
        diag_enemy = 0
        diag_total = 0
        for dr, dc in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            rr, cc = r + dr, c + dc
            if 0 <= rr < n and 0 <= cc < n:
                diag_total += 1
                if board[rr][cc] == (1 - color):
                    diag_enemy += 1
        if diag_total < 4:
            return diag_enemy == 0
        return diag_enemy <= 1

    def _score_candidate_move(
        self,
        board: list[list[int | None]],
        r: int,
        c: int,
        color: int,
        new_board: list[list[int | None]],
        captured: int,
    ) -> float:
        n = self.board_size
        enemy = 1 - color
        score = captured * 14.0

        # Check rescuing own group in Atari
        for nr, nc in self._neighbors((r, c)):
            if board[nr][nc] == color:
                grp = connected_component((nr, nc), self._neighbors, lambda p: board[p[0]][p[1]] == color)
                if len(group_liberties(grp, self._neighbors, lambda p: board[p[0]][p[1]] is None)) == 1:
                    new_grp = connected_component((r, c), self._neighbors, lambda p: new_board[p[0]][p[1]] == color)
                    new_libs = len(group_liberties(new_grp, self._neighbors, lambda p: new_board[p[0]][p[1]] is None))
                    if new_libs >= 2:
                        score += 8.0 + len(grp) * 2.0

        # Putting enemy in Atari
        for nr, nc in self._neighbors((r, c)):
            if new_board[nr][nc] == enemy:
                egrp = connected_component((nr, nc), self._neighbors, lambda p: new_board[p[0]][p[1]] == enemy)
                if len(group_liberties(egrp, self._neighbors, lambda p: new_board[p[0]][p[1]] is None)) == 1:
                    score += 4.5 + len(egrp)

        # Self-atari penalty
        own_grp = connected_component((r, c), self._neighbors, lambda p: new_board[p[0]][p[1]] == color)
        own_libs = len(group_liberties(own_grp, self._neighbors, lambda p: new_board[p[0]][p[1]] is None))
        if own_libs == 1 and captured == 0:
            score -= 10.0

        # Hoshi / 3rd-4th line opening preference
        if (r, c) in HOSHI_POINTS.get(n, ()):
            score += 3.2
        edge_d = min(r, c, n - 1 - r, n - 1 - c)
        if edge_d in (2, 3):
            score += 1.6
        elif edge_d == 0:
            score -= 1.5

        return score

    def _quick_rollout(self, start_board: list[list[int | None]], next_color: int, bot_color: int) -> float:
        n = self.board_size
        b = [row[:] for row in start_board]
        cur = next_color
        max_steps = min(34, n * n // 2)
        empties = [(r, c) for r in range(n) for c in range(n) if b[r][c] is None]
        self._rng.shuffle(empties)

        steps = 0
        passes = 0
        while steps < max_steps and passes < 2 and empties:
            placed = False
            for idx in range(min(8, len(empties))):
                r, c = empties[idx]
                if b[r][c] is not None or self._is_true_eye(b, r, c, cur):
                    continue
                ok, _, nb, _ = self._try_place_on(b, r, c, cur, None)
                if ok and nb is not None:
                    b = nb
                    empties.pop(idx)
                    placed = True
                    passes = 0
                    break
            if not placed:
                passes += 1
            cur = 1 - cur
            steps += 1

        # Fast Chinese area estimate
        b_cnt = 0
        w_cnt = 0
        for r in range(n):
            for c in range(n):
                v = b[r][c]
                if v == 0:
                    b_cnt += 1
                elif v == 1:
                    w_cnt += 1
                else:
                    # Attribute empty to neighbor majority
                    nb_b = sum(1 for nr, nc in self._neighbors((r, c)) if b[nr][nc] == 0)
                    nb_w = sum(1 for nr, nc in self._neighbors((r, c)) if b[nr][nc] == 1)
                    if nb_b > nb_w:
                        b_cnt += 1
                    elif nb_w > nb_b:
                        w_cnt += 1
        margin = (b_cnt - (w_cnt + self.komi)) if bot_color == 0 else ((w_cnt + self.komi) - b_cnt)
        return 1.0 if margin > 0 else 0.0

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        if self.phase == "scoring":
            for pid in (0, 1):
                if not self.score_confirmed[pid]:
                    return pid
            return None
        return self.turn

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over():
            return None
        if self.phase == "scoring":
            if not self.score_confirmed[player_id]:
                return {"type": "confirm_score"}
            return None
        if player_id != self.turn:
            return None

        n = self.board_size
        candidates: list[tuple[float, int, int, list[list[int | None]]]] = []
        for r in range(n):
            for c in range(n):
                if self.board[r][c] is not None:
                    continue
                if self._is_true_eye(self.board, r, c, player_id):
                    continue
                ok, _, nb, cap = self._try_place_on(self.board, r, c, player_id, self.prev_board_hash)
                if ok and nb is not None:
                    sc = self._score_candidate_move(self.board, r, c, player_id, nb, cap)
                    candidates.append((sc, r, c, nb))

        if not candidates:
            return {"type": "pass"}

        # If opponent just passed and all remaining moves are negative/low value, pass!
        candidates.sort(key=lambda item: item[0], reverse=True)
        if self.consecutive_passes >= 1 and candidates[0][0] <= 0.5:
            return {"type": "pass"}

        if difficulty == "easy":
            top = candidates[: min(6, len(candidates))]
            _, r, c, _ = self._rng.choice(top)
            return {"type": "place", "r": r, "c": c}

        # Hard Bot: Monte Carlo Rollouts on top heuristic candidates within 0.25s budget
        top_k = candidates[: min(8 if n == 9 else 6, len(candidates))]
        deadline = time.perf_counter() + 0.24
        wins = [0.0] * len(top_k)
        visits = [0] * len(top_k)
        idx = 0
        while time.perf_counter() < deadline:
            _, r, c, nb = top_k[idx]
            wins[idx] += self._quick_rollout(nb, 1 - player_id, player_id)
            visits[idx] += 1
            idx = (idx + 1) % len(top_k)
            if visits[-1] >= 12:
                break

        best_idx = max(
            range(len(top_k)),
            key=lambda i: (wins[i] / max(1, visits[i])) + top_k[i][0] * 0.02,
        )
        _, br, bc, _ = top_k[best_idx]
        return {"type": "place", "r": br, "c": bc}

    def is_game_over(self) -> bool:
        return self.phase == "game_over" or self.winner is not None

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.winner == 0 and self.win_streak > 0:
            diff = self.session.difficulty.upper() if self.session is not None else "EASY"
            return (self.win_streak, f"{self.board_size}x{self.board_size}({diff})")
        return None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            return

        if self.phase == "scoring":
            for btn in (self.btn_confirm_score, self.btn_resume_play):
                if btn.handle_event(event, audio=self.app.audio if self.app else None):
                    return
        elif self.turn == self.local_player_id:
            for btn in (self.btn_pass, self.btn_resign):
                if btn.handle_event(event, audio=self.app.audio if self.app else None):
                    return

        if event.type == pygame.MOUSEMOTION:
            self._hover_node = self.layout.pos_to_node(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            node = self.layout.pos_to_node(event.pos)
            if node is None:
                return
            r, c = node
            if self.phase == "scoring":
                if self.board[r][c] is not None:
                    self._act({"type": "toggle_dead", "r": r, "c": c})
            elif self.phase == "playing" and self.turn == self.local_player_id:
                self._act({"type": "place", "r": r, "c": c})

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)
        if self.ko_flash_timer > 0.0:
            self.ko_flash_timer = max(0.0, self.ko_flash_timer - dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        ox, oy = self.shake.get_offset()
        t = self.app.i18n.t if self.app is not None else (lambda k, **_: k)
        n = self.board_size

        # Wooden goban backdrop
        b_rect = self.layout.board_rect().inflate(22, 22).move(ox, oy)
        draw_panel(surface, b_rect, fill=RETRO_WOOD, border=COIN_GOLD)
        inner_r = self.layout.board_rect().move(ox, oy)
        pygame.draw.rect(surface, PARCHMENT, inner_r)

        # Grid lines
        for i in range(n):
            p0 = self.layout.node_pos(i, 0)
            p1 = self.layout.node_pos(i, n - 1)
            pygame.draw.line(surface, INK_BLACK, (p0[0] + ox, p0[1] + oy), (p1[0] + ox, p1[1] + oy), 1)
            q0 = self.layout.node_pos(0, i)
            q1 = self.layout.node_pos(n - 1, i)
            pygame.draw.line(surface, INK_BLACK, (q0[0] + ox, q0[1] + oy), (q1[0] + ox, q1[1] + oy), 1)

        # Hoshi star points
        for hr, hc in HOSHI_POINTS.get(n, ()):
            hx, hy = self.layout.node_pos(hr, hc)
            pygame.draw.rect(surface, INK_BLACK, (hx + ox - 2, hy + oy - 2, 5, 5))

        # Territory visualization in scoring/finished phase
        live_score = self.compute_chinese_score() if self.phase in ("scoring", "game_over") else None
        if live_score is not None:
            for tr, tc in live_score["black_terr"]:
                tx, ty = self.layout.node_pos(tr, tc)
                pygame.draw.rect(surface, INK_BLACK, (tx + ox - 3, ty + oy - 3, 6, 6))
            for tr, tc in live_score["white_terr"]:
                tx, ty = self.layout.node_pos(tr, tc)
                pygame.draw.rect(surface, CRISP_WHITE, (tx + ox - 3, ty + oy - 3, 6, 6))
                pygame.draw.rect(surface, ELECTRIC_CYAN, (tx + ox - 3, ty + oy - 3, 6, 6), 1)

        stone_r = max(5, min(14, int(self.layout.cell_size * 0.44)))

        # Stones
        for r in range(n):
            for c in range(n):
                val = self.board[r][c]
                if val is None:
                    continue
                sx, sy = self.layout.node_pos(r, c)
                px, py = sx + ox, sy + oy
                is_dead = (r, c) in self.dead_stones
                if val == 0:
                    col = dim_color(CRT_SLATE, 0.7) if is_dead else INK_BLACK
                    pygame.draw.circle(surface, col, (px, py), stone_r)
                    pygame.draw.circle(surface, CRT_SLATE, (px, py), stone_r, 1)
                    if not is_dead:
                        pygame.draw.circle(surface, CRT_SLATE, (px - stone_r // 3, py - stone_r // 3), max(1, stone_r // 4))
                else:
                    col = dim_color(CRISP_WHITE, 0.45) if is_dead else CRISP_WHITE
                    pygame.draw.circle(surface, col, (px, py), stone_r)
                    pygame.draw.circle(surface, ELECTRIC_CYAN if not is_dead else CRT_SLATE, (px, py), stone_r, 1)
                if is_dead:
                    pygame.draw.line(surface, DANGER_RED, (px - 4, py - 4), (px + 4, py + 4), 2)
                    pygame.draw.line(surface, DANGER_RED, (px + 4, py - 4), (px - 4, py + 4), 2)

        # Last move ring
        if self.last_move is not None:
            lr, lc = self.last_move
            lx, ly = self.layout.node_pos(lr, lc)
            pygame.draw.circle(surface, COIN_GOLD, (lx + ox, ly + oy), max(3, stone_r // 2), 2)

        # Hover ghost
        if self.phase == "playing" and self.turn == self.local_player_id and self._hover_node is not None:
            hr, hc = self._hover_node
            if self.board[hr][hc] is None:
                hx, hy = self.layout.node_pos(hr, hc)
                gcol = ELECTRIC_CYAN if self.local_player_id == 0 else ARCADE_MAGENTA
                pygame.draw.circle(surface, gcol, (hx + ox, hy + oy), stone_r, 1)

        # Right Info Panel
        panel = self.layout.panel_rect().move(ox, oy)
        draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=RETRO_WOOD)

        if self.app is not None:
            fonts = self.app.fonts
            if self.ko_flash_timer > 0.0:
                banner = t("go.ko_alert")
                bcol = DANGER_RED
            elif self.winner is not None:
                banner = t("go.winner_black") if self.winner == 0 else t("go.winner_white")
                bcol = COIN_GOLD
            elif self.phase == "scoring":
                banner = t("go.scoring_phase")
                bcol = LASER_GREEN
            elif self.turn == self.local_player_id:
                banner = t("common.your_turn")
                bcol = ELECTRIC_CYAN
            else:
                banner = t("common.wait_turn")
                bcol = ARCADE_MAGENTA

            fonts.draw_text(surface, banner, (panel.centerx, panel.top + 16), size="sm", color=bcol, bold=True, align="center")
            fonts.draw_text(surface, f"{n}x{n}  •  Komi {self.komi}", (panel.centerx, panel.top + 34), size="xs", color=COIN_GOLD, align="center")

            # Player cards
            for pid, label_k, pcol in ((0, "go.black", INK_BLACK), (1, "go.white", CRISP_WHITE)):
                pr = pygame.Rect(panel.left + 12, panel.top + 52 + pid * 46, panel.w - 24, 40)
                is_cur = (pid == self.turn) and self.phase == "playing"
                draw_panel(surface, pr, fill=CRT_SLATE if is_cur else ARCADE_VOID, border=ELECTRIC_CYAN if is_cur else CRT_SLATE, shadow=False)
                pygame.draw.circle(surface, pcol, (pr.left + 16, pr.centery), 8)
                pygame.draw.circle(surface, ELECTRIC_CYAN if pid == 0 else ARCADE_MAGENTA, (pr.left + 16, pr.centery), 8, 1)
                fonts.draw_text(surface, t(label_k), (pr.left + 32, pr.top + 12), size="xs", color=CRISP_WHITE, bold=True)
                fonts.draw_text(surface, t("go.captures_n", n=self.captures[pid]), (pr.left + 32, pr.top + 26), size="xs", color=COIN_GOLD)

            # Live Chinese Area Scoring box
            sc_box = pygame.Rect(panel.left + 12, panel.top + 150, panel.w - 24, 78)
            draw_panel(surface, sc_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
            if live_score is not None:
                fonts.draw_text(surface, t("go.area_score"), (sc_box.centerx, sc_box.top + 12), size="xs", color=LASER_GREEN, bold=True, align="center")
                fonts.draw_text(surface, f"B: {live_score['black']:.1f}", (sc_box.left + 14, sc_box.top + 32), size="sm", color=ELECTRIC_CYAN, bold=True)
                fonts.draw_text(surface, f"W: {live_score['white']:.1f}", (sc_box.right - 14, sc_box.top + 32), size="sm", color=CRISP_WHITE, bold=True, align="topright")
                fonts.draw_text(surface, t("go.dead_hint"), (sc_box.centerx, sc_box.top + 56), size="xs", color=COIN_GOLD, align="center")
            else:
                hint = t(self.status_msg_key) if self.status_msg_key else t("go.hint_play")
                lines = fonts.wrap_text(hint, sc_box.w - 16, size="xs")
                hy = sc_box.top + 16
                for line in lines[:3]:
                    fonts.draw_text(surface, line, (sc_box.centerx, hy), size="xs", color=CRISP_WHITE, align="center")
                    hy += 15

            if self.phase == "scoring":
                self.btn_confirm_score.label = t("go.btn_confirm")
                self.btn_resume_play.label = t("go.btn_resume")
                self.btn_confirm_score.enabled = not self.score_confirmed[self.local_player_id]
                self.btn_confirm_score.draw(surface, fonts)
                self.btn_resume_play.draw(surface, fonts)
            elif not self.is_game_over():
                self.btn_pass.label = t("go.btn_pass")
                self.btn_resign.label = t("go.btn_resign")
                can_act = self.turn == self.local_player_id
                self.btn_pass.enabled = can_act
                self.btn_resign.enabled = can_act
                self.btn_pass.draw(surface, fonts)
                self.btn_resign.draw(surface, fonts)

        self.particles.draw(surface)
