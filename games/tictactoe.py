"""Tic-Tac-Toe (3x3) with Neon X/O visuals, Minimax Hard AI, Win Streak & LAN sync."""

from __future__ import annotations

import random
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
    DANGER_RED,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    INK_BLACK,
    LASER_GREEN,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_neon_line, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton


WIN_LINES: tuple[tuple[int, int, int], ...] = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


class TicTacToeGame(BaseGame):
    """Retro Neon 3x3 Tic-Tac-Toe supporting Offline Bot (Easy/Hard) and 2P LAN."""

    BOARD_X = 68
    BOARD_Y = 62
    CELL_SIZE = 86
    BOARD_PX = CELL_SIZE * 3

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        self.board: list[int | None] = [None] * 9
        self.turn: int = 0
        self.winner: int | None = None
        self.is_draw: bool = False
        self.win_line: list[int] | None = None
        self.scores: list[int] = [0, 0, 0]  # [P0 wins, P1 wins, Draws]
        self.win_streak: int = 0
        self.best_streak: int = 0
        self.last_move: int | None = None

        self._cell_pop: list[float] = [0.0] * 9
        self._hover_cell: int | None = None

        self.btn_again = PixelButton(
            (378, 286, 224, 30),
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
        self.board = [None] * 9
        self.turn = 0
        self.winner = None
        self.is_draw = False
        self.win_line = None
        self.last_move = None
        self._cell_pop = [0.0] * 9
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
        if self.best_streak > 0 and self.winner == 0:
            diff = self.session.difficulty.upper() if self.session else "BOT"
            return (self.best_streak, f"WIN({diff})")
        return None

    def _cell_center(self, idx: int) -> tuple[int, int]:
        r, c = divmod(idx, 3)
        cx = self.BOARD_X + c * self.CELL_SIZE + self.CELL_SIZE // 2
        cy = self.BOARD_Y + r * self.CELL_SIZE + self.CELL_SIZE // 2
        return (cx, cy)

    def _check_outcome(self, board: list[int | None]) -> tuple[int | None, list[int] | None, bool]:
        for a, b, c in WIN_LINES:
            if board[a] is not None and board[a] == board[b] == board[c]:
                return board[a], [a, b, c], False
        if all(cell is not None for cell in board):
            return None, None, True
        return None, None, False

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        if player_id != self.turn:
            return False, "not_your_turn"
        if action.get("type") != "place":
            return False, "invalid_action"

        cell = action.get("cell")
        if not isinstance(cell, int) or not (0 <= cell < 9):
            return False, "invalid_cell"
        if self.board[cell] is not None:
            return False, "cell_occupied"

        self.board[cell] = player_id
        self.last_move = cell
        self._cell_pop[cell] = 0.01
        self._trigger_place_fx(cell, player_id)

        winner, line, is_draw = self._check_outcome(self.board)
        if winner is not None:
            self.winner = winner
            self.win_line = line
            self.scores[winner] += 1
            if winner == 0:
                self.win_streak += 1
                self.best_streak = max(self.best_streak, self.win_streak)
            else:
                self.win_streak = 0
            self._trigger_end_fx()
        elif is_draw:
            self.is_draw = True
            self.scores[2] += 1
            self._trigger_end_fx()
        else:
            self.turn = 1 - self.turn

        return True, ""

    def _trigger_place_fx(self, cell: int, player_id: int) -> None:
        cx, cy = self._cell_center(cell)
        col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
        self.particles.emit_sparkle(cx, cy, color=col)
        self.play_sfx("place")

    def _trigger_end_fx(self) -> None:
        if self.winner is not None and self.win_line:
            col = ELECTRIC_CYAN if self.winner == 0 else ARCADE_MAGENTA
            for idx in self.win_line:
                cx, cy = self._cell_center(idx)
                self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, CRISP_WHITE], count=16, speed=90.0)
            self.shake.trigger(magnitude=3, duration=0.18)
            if self.session is not None and self.session.mode == "client":
                self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            else:
                self.play_sfx("win" if self.winner == 0 else "lose")
        elif self.is_draw:
            self.play_sfx("draw")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board": list(self.board),
            "turn": self.turn,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "win_line": list(self.win_line) if self.win_line else None,
            "scores": list(self.scores),
            "last_move": self.last_move,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_board = list(self.board)
        old_over = self.is_game_over()

        self.board = list(state.get("board", [None] * 9))
        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.win_line = state.get("win_line")
        self.scores = list(state.get("scores", [0, 0, 0]))
        self.last_move = state.get("last_move")

        for i in range(9):
            if old_board[i] is None and self.board[i] is not None:
                self._cell_pop[i] = 0.01
                self._trigger_place_fx(i, int(self.board[i]))
            elif self.board[i] is None:
                self._cell_pop[i] = 0.0

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or self.turn != player_id:
            return None
        empty = [i for i, v in enumerate(self.board) if v is None]
        if not empty:
            return None

        if difficulty == "easy":
            # Simple 35% tactical awareness, otherwise random
            if self._rng.random() < 0.35:
                for move in empty:
                    test = list(self.board)
                    test[move] = player_id
                    if self._check_outcome(test)[0] == player_id:
                        return {"type": "place", "cell": move}
                opp = 1 - player_id
                for move in empty:
                    test = list(self.board)
                    test[move] = opp
                    if self._check_outcome(test)[0] == opp:
                        return {"type": "place", "cell": move}
            return {"type": "place", "cell": self._rng.choice(empty)}

        # Hard: Unbeatable Minimax
        best_move = self._minimax_best(list(self.board), player_id)
        return {"type": "place", "cell": best_move}

    def _minimax_best(self, board: list[int | None], ai_player: int) -> int:
        # Fast opening symmetry when board is empty
        empty = [i for i, v in enumerate(board) if v is None]
        if len(empty) == 9:
            return 4

        opp = 1 - ai_player

        def minimax(b: list[int | None], current: int, depth: int) -> int:
            winner, _, is_draw = self._check_outcome(b)
            if winner == ai_player:
                return 10 - depth
            if winner == opp:
                return depth - 10
            if is_draw:
                return 0

            if current == ai_player:
                best = -999
                for idx in range(9):
                    if b[idx] is None:
                        b[idx] = current
                        best = max(best, minimax(b, opp, depth + 1))
                        b[idx] = None
                return best
            else:
                best = 999
                for idx in range(9):
                    if b[idx] is None:
                        b[idx] = current
                        best = min(best, minimax(b, ai_player, depth + 1))
                        b[idx] = None
                return best

        best_score = -999
        best_moves: list[int] = []
        for idx in empty:
            board[idx] = ai_player
            score = minimax(board, opp, 0)
            board[idx] = None
            if score > best_score:
                best_score = score
                best_moves = [idx]
            elif score == best_score:
                best_moves.append(idx)
        return self._rng.choice(best_moves)

    def _pos_to_cell(self, pos: tuple[int, int]) -> int | None:
        mx, my = pos
        if not (self.BOARD_X <= mx < self.BOARD_X + self.BOARD_PX and self.BOARD_Y <= my < self.BOARD_Y + self.BOARD_PX):
            return None
        col = (mx - self.BOARD_X) // self.CELL_SIZE
        row = (my - self.BOARD_Y) // self.CELL_SIZE
        idx = int(row * 3 + col)
        return idx if 0 <= idx < 9 else None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_cell = self._pos_to_cell(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = self._pos_to_cell(event.pos)
            if cell is None:
                return
            if self.is_game_over() or self.turn != self.local_player_id:
                self.play_sfx("error")
                return
            if self.board[cell] is not None:
                self.play_sfx("error")
                return
            self.submit_action({"type": "place", "cell": cell})

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)
        for i in range(9):
            if 0.0 < self._cell_pop[i] < 1.0:
                self._cell_pop[i] = min(1.0, self._cell_pop[i] + dt * 6.5)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        sx, sy = self.shake.get_offset()
        bx = self.BOARD_X + sx
        by = self.BOARD_Y + sy

        # Board cabinet frame
        frame = pygame.Rect(bx - 10, by - 10, self.BOARD_PX + 20, self.BOARD_PX + 20)
        draw_panel(surface, frame, fill=DEEP_CABINET, border=ELECTRIC_CYAN, accent=COIN_GOLD)

        # Cells
        for idx in range(9):
            r, c = divmod(idx, 3)
            rx = bx + c * self.CELL_SIZE
            ry = by + r * self.CELL_SIZE
            cell_rect = pygame.Rect(rx + 2, ry + 2, self.CELL_SIZE - 4, self.CELL_SIZE - 4)

            is_win = self.win_line is not None and idx in self.win_line
            is_hover = (
                self._hover_cell == idx
                and self.board[idx] is None
                and not self.is_game_over()
                and self.turn == self.local_player_id
            )
            fill = CRT_SLATE if is_win else (dim_color(CRT_SLATE, 0.75) if is_hover else ARCADE_VOID)
            border = COIN_GOLD if is_win else (ELECTRIC_CYAN if is_hover else CRT_SLATE)
            pygame.draw.rect(surface, fill, cell_rect)
            pygame.draw.rect(surface, border, cell_rect, 1)

            val = self.board[idx]
            if val is not None:
                pop = self._cell_pop[idx] if self._cell_pop[idx] > 0 else 1.0
                cx, cy = cell_rect.center
                half = max(6, int(24 * pop))
                if val == 0:
                    draw_neon_line(surface, ELECTRIC_CYAN, (cx - half, cy - half), (cx + half, cy + half), 4)
                    draw_neon_line(surface, ELECTRIC_CYAN, (cx + half, cy - half), (cx - half, cy + half), 4)
                else:
                    pygame.draw.circle(surface, dim_color(ARCADE_MAGENTA, 0.4), (cx, cy), half + 2, 6)
                    pygame.draw.circle(surface, ARCADE_MAGENTA, (cx, cy), half, 4)

        # Neon victory line
        if self.win_line is not None:
            p0 = self._cell_center(self.win_line[0])
            p1 = self._cell_center(self.win_line[-1])
            draw_neon_line(surface, COIN_GOLD, (p0[0] + sx, p0[1] + sy), (p1[0] + sx, p1[1] + sy), 4)

        # Right Info Panel
        if self.app is not None:
            t = self.app.i18n.t
            panel = pygame.Rect(364, 52, 252, 278)
            draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=ARCADE_MAGENTA)

            # Turn / Result Banner
            if self.winner is not None:
                if self.session is not None and self.session.mode == "offline":
                    status = t("common.win") if self.winner == 0 else t("common.lose")
                elif self.session is not None and self.session.mode in ("host", "client"):
                    status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                else:
                    status = t("common.p1_win") if self.winner == 0 else t("common.p2_win")
                st_col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
            elif self.is_draw:
                status = t("common.draw")
                st_col = COIN_GOLD
            elif self.turn == self.local_player_id:
                status = t("common.your_turn")
                st_col = ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status = t("common.bot_thinking")
                st_col = ARCADE_MAGENTA
            else:
                status = t("common.wait_turn")
                st_col = ARCADE_MAGENTA

            self.app.fonts.draw_text(
                surface,
                status,
                (panel.centerx, panel.top + 28),
                size="lg",
                color=st_col,
                bold=True,
                align="center",
            )

            # Player Badges
            p1_label = f"X • {t('common.you')}" if self.local_player_id == 0 else "X • P1"
            opp_name = self.session.opponent_name() if self.session else "P2"
            p2_label = f"O • {t('common.you')}" if self.local_player_id == 1 else f"O • {opp_name}"

            p1_box = pygame.Rect(panel.left + 16, panel.top + 56, panel.w - 32, 34)
            p2_box = pygame.Rect(panel.left + 16, panel.top + 98, panel.w - 32, 34)
            draw_panel(surface, p1_box, fill=ARCADE_VOID, border=ELECTRIC_CYAN if self.turn == 0 and not self.is_game_over() else CRT_SLATE, shadow=False)
            draw_panel(surface, p2_box, fill=ARCADE_VOID, border=ARCADE_MAGENTA if self.turn == 1 and not self.is_game_over() else CRT_SLATE, shadow=False)

            self.app.fonts.draw_text(surface, p1_label, (p1_box.left + 10, p1_box.centery), size="sm", color=ELECTRIC_CYAN, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, str(self.scores[0]), (p1_box.right - 10, p1_box.centery), size="md", color=COIN_GOLD, bold=True, align="midright")

            self.app.fonts.draw_text(surface, p2_label, (p2_box.left + 10, p2_box.centery), size="sm", color=ARCADE_MAGENTA, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, str(self.scores[1]), (p2_box.right - 10, p2_box.centery), size="md", color=COIN_GOLD, bold=True, align="midright")

            # Score summary & streak
            self.app.fonts.draw_text(
                surface,
                t("ttt.score_line", x=self.scores[0], d=self.scores[2], o=self.scores[1]),
                (panel.centerx, panel.top + 154),
                size="xs",
                color=CRISP_WHITE,
                align="center",
            )
            if self.session is None or self.session.mode == "offline":
                self.app.fonts.draw_text(
                    surface,
                    t("ttt.streak", n=self.win_streak),
                    (panel.centerx, panel.top + 182),
                    size="sm",
                    color=LASER_GREEN,
                    bold=True,
                    align="center",
                )
                self.app.fonts.draw_text(
                    surface,
                    t("ttt.best", n=self.best_streak),
                    (panel.centerx, panel.top + 202),
                    size="xs",
                    color=COIN_GOLD,
                    align="center",
                )

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
