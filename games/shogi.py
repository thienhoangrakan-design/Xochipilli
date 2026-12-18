"""Shogi (Cờ Tướng Nhật) — 9x9 Standard & 5x5 Minishogi with Promotion, Komadai Drops, 3 Drop Prohibitions & Alpha-Beta Bot."""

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
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

HAND_ORDER: tuple[str, ...] = ("R", "B", "G", "S", "N", "L", "P")
PROMOTABLE_TYPES: frozenset[str] = frozenset({"R", "B", "S", "N", "L", "P"})

PIECE_VALUES: dict[str, int] = {
    "K": 15000,
    "R": 900,
    "B": 800,
    "G": 500,
    "S": 450,
    "N": 350,
    "L": 300,
    "P": 100,
}

PROMOTED_VALUES: dict[str, int] = {
    "R": 1200,
    "B": 1100,
    "S": 520,
    "N": 500,
    "L": 490,
    "P": 450,
}

# Step offsets in Sente local coords (dr = -1 is forward)
GOLD_STEPS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, 0))
KING_STEPS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
SILVER_STEPS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 0), (-1, 1), (1, -1), (1, 1))
KNIGHT_STEPS: tuple[tuple[int, int], ...] = ((-2, -1), (-2, 1))
PAWN_STEPS: tuple[tuple[int, int], ...] = ((-1, 0),)
ORTHO_DIRS: tuple[tuple[int, int], ...] = ((-1, 0), (1, 0), (0, -1), (0, 1))
DIAG_DIRS: tuple[tuple[int, int], ...] = ((-1, -1), (-1, 1), (1, -1), (1, 1))

# Crisp 7x7 procedural Kanji pixel bitmaps (100% font-independent)
KANJI_7X7: dict[str, tuple[str, ...]] = {
    "K": ("#######", "...#...", ".#####.", "...#...", "...#.#.", "...#...", "#######"),  # 玉
    "R": (".#####.", ".....#.", ".#####.", "...#...", "..###..", ".#.#.#.", "#..#..#"),  # 飛
    "B": ("..###..", ".#...#.", ".#####.", ".#.#.#.", ".#####.", ".#...#.", "#.....#"),  # 角
    "G": ("...#...", "..#.#..", ".#####.", "...#...", ".#####.", ".#.#.#.", "#######"),  # 金
    "S": ("..#.##.", ".#..#..", "###.###", ".#..#..", ".#..##.", ".#..#..", "#.#..#."),  # 銀
    "N": (".#..#..", "###.###", ".#..#..", "###.###", ".#..#..", "#.#.#..", "...###."),  # 桂
    "L": ("..###..", "...#...", "#######", "...#...", ".#####.", ".#...#.", ".#####."),  # 香
    "P": ("...#...", "...###.", "#######", "...#...", ".#.#.#.", "#..#..#", "..###.."),  # 歩
    "+R": ("..#..#.", ".###.#.", "..#..#.", ".###.##", ".#.#.#.", ".###.#.", "#....##"),  # 龍
    "+B": (".#####.", "...#...", ".#####.", ".#...#.", ".#####.", "#.#.#.#", "......#"),  # 馬
    "+P": ("..#..#.", "..#.#..", "..##...", ".#..#..", "#....#.", "#....#.", ".#####."),  # と
}

LABELS_VI: dict[str, str] = {"K": "V", "R": "X", "B": "T", "G": "K", "S": "B", "N": "M", "L": "H", "P": "P"}
LABELS_EN: dict[str, str] = {"K": "K", "R": "R", "B": "B", "G": "G", "S": "S", "N": "N", "L": "L", "P": "P"}


def _make_piece(owner: int, ptype: str, promoted: bool = False) -> dict[str, Any]:
    return {"owner": owner, "type": ptype, "promoted": promoted}


def _clone_board(board: list[list[dict[str, Any] | None]]) -> list[list[dict[str, Any] | None]]:
    return [[dict(cell) if cell is not None else None for cell in row] for row in board]


def _clone_hands(hands: list[dict[str, int]]) -> list[dict[str, int]]:
    return [dict(h) for h in hands]


class ShogiGame(BaseGame):
    """Japanese Shogi supporting 9x9 Standard and 5x5 Minishogi with full drop rules & Alpha-Beta AI."""

    MAX_MOVES_DRAW = 320

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        raw_size = int(session.options.get("board_size", 9)) if session is not None else 9
        self.board_size: int = raw_size if raw_size in (5, 9) else 9
        cell_sz = 54 if self.board_size == 5 else 33
        self.layout = GridLayout.centered(
            self.board_size,
            self.board_size,
            cell_size=cell_sz,
            right_panel_w=292,
            pad=10,
            mode="cells",
        )

        self.board: list[list[dict[str, Any] | None]] = []
        self.hands: list[dict[str, int]] = []
        self.turn: int = 0
        self.winner: int | None = None
        self.is_draw: bool = False
        self.in_check: bool = False
        self.last_move: dict[str, Any] | None = None
        self.position_counts: dict[str, int] = {}
        self.move_count: int = 0
        self.win_streak: int = 0

        self.use_kanji: bool = False
        self._selected_cell: tuple[int, int] | None = None
        self._selected_drop: str | None = None
        self._legal_dests: set[tuple[int, int]] = set()
        self._hover_cell: tuple[int, int] | None = None
        self._hover_hand_piece: str | None = None
        self._promo_prompt: tuple[tuple[int, int], tuple[int, int]] | None = None

        self._hand_rects_p0: dict[str, pygame.Rect] = {}
        self._hand_rects_p1: dict[str, pygame.Rect] = {}

        panel = self.layout.panel_rect()
        self.btn_kanji = PixelButton((panel.left + 10, panel.bottom - 30, 88, 22), "ABC / 漢字", self._toggle_kanji, hover_border=COIN_GOLD, font_size="xs")
        self.btn_resign = PixelButton((panel.right - 98, panel.bottom - 30, 88, 22), "", lambda: self._act({"type": "resign"}), hover_border=DANGER_RED, font_size="xs")
        self.btn_promo_yes = PixelButton((panel.left + 10, panel.top + 132, 130, 24), "", lambda: self._resolve_promo(True), hover_border=COIN_GOLD, font_size="xs")
        self.btn_promo_no = PixelButton((panel.right - 140, panel.top + 132, 130, 24), "", lambda: self._resolve_promo(False), hover_border=ELECTRIC_CYAN, font_size="xs")

        self.reset()

    def _act(self, action: dict[str, Any]) -> None:
        if not self.submit_action(action):
            self.play_sfx("error")

    def _toggle_kanji(self) -> None:
        self.use_kanji = not self.use_kanji

    def _resolve_promo(self, promote: bool) -> None:
        if self._promo_prompt is None:
            return
        src, dst = self._promo_prompt
        self._promo_prompt = None
        self._act({"type": "move", "src": [src[0], src[1]], "dst": [dst[0], dst[1]], "promote": promote})

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        n = self.board_size
        self.board = [[None] * n for _ in range(n)]
        if n == 9:
            back_gote = ("L", "N", "S", "G", "K", "G", "S", "N", "L")
            for c, pt in enumerate(back_gote):
                self.board[0][c] = _make_piece(1, pt)
                self.board[8][c] = _make_piece(0, pt)
            self.board[1][1] = _make_piece(1, "R")
            self.board[1][7] = _make_piece(1, "B")
            self.board[7][7] = _make_piece(0, "R")
            self.board[7][1] = _make_piece(0, "B")
            for c in range(9):
                self.board[2][c] = _make_piece(1, "P")
                self.board[6][c] = _make_piece(0, "P")
        else:
            # 5x5 Minishogi
            gote_row = ("R", "B", "S", "G", "K")
            sente_row = ("K", "G", "S", "B", "R")
            for c in range(5):
                self.board[0][c] = _make_piece(1, gote_row[c])
                self.board[4][c] = _make_piece(0, sente_row[c])
            self.board[1][4] = _make_piece(1, "P")
            self.board[3][0] = _make_piece(0, "P")

        self.hands = [{pt: 0 for pt in HAND_ORDER}, {pt: 0 for pt in HAND_ORDER}]
        self.turn = 0
        self.winner = None
        self.is_draw = False
        self.in_check = False
        self.last_move = None
        self.move_count = 0
        self._selected_cell = None
        self._selected_drop = None
        self._legal_dests = set()
        self._promo_prompt = None
        h = self._state_hash(self.board, self.hands, self.turn)
        self.position_counts = {h: 1}

    def _promo_ranks(self, owner: int) -> frozenset[int]:
        if self.board_size == 5:
            return frozenset({0}) if owner == 0 else frozenset({4})
        return frozenset({0, 1, 2}) if owner == 0 else frozenset({6, 7, 8})

    def _must_promote(self, owner: int, ptype: str, dst_r: int) -> bool:
        n = self.board_size
        if ptype in ("P", "L"):
            return dst_r == (0 if owner == 0 else n - 1)
        if ptype == "N":
            return dst_r <= 1 if owner == 0 else dst_r >= n - 2
        return False

    def _can_promote(self, owner: int, piece: dict[str, Any], src_r: int, dst_r: int) -> bool:
        if piece["promoted"] or piece["type"] not in PROMOTABLE_TYPES:
            return False
        pr = self._promo_ranks(owner)
        return src_r in pr or dst_r in pr

    def _pseudo_dests(
        self,
        board: list[list[dict[str, Any] | None]],
        r: int,
        c: int,
    ) -> list[tuple[int, int]]:
        piece = board[r][c]
        if piece is None:
            return []
        n = self.board_size
        owner = piece["owner"]
        ptype = piece["type"]
        prom = piece["promoted"]
        fwd = 1 if owner == 0 else -1
        dests: list[tuple[int, int]] = []

        def add_step(dr: int, dc: int) -> None:
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n:
                t = board[nr][nc]
                if t is None or t["owner"] != owner:
                    dests.append((nr, nc))

        def add_ray(dr: int, dc: int) -> None:
            nr, nc = r + dr, c + dc
            while 0 <= nr < n and 0 <= nc < n:
                t = board[nr][nc]
                if t is None:
                    dests.append((nr, nc))
                else:
                    if t["owner"] != owner:
                        dests.append((nr, nc))
                    break
                nr += dr
                nc += dc

        if prom and ptype in ("S", "N", "L", "P"):
            for dr, dc in GOLD_STEPS:
                add_step(dr * fwd, dc)
            return dests

        if ptype == "K":
            for dr, dc in KING_STEPS:
                add_step(dr, dc)
        elif ptype == "G":
            for dr, dc in GOLD_STEPS:
                add_step(dr * fwd, dc)
        elif ptype == "S":
            for dr, dc in SILVER_STEPS:
                add_step(dr * fwd, dc)
        elif ptype == "N":
            for dr, dc in KNIGHT_STEPS:
                add_step(dr * fwd, dc)
        elif ptype == "P":
            for dr, dc in PAWN_STEPS:
                add_step(dr * fwd, dc)
        elif ptype == "L":
            add_ray(-fwd, 0)
        elif ptype == "R":
            for dr, dc in ORTHO_DIRS:
                add_ray(dr, dc)
            if prom:
                for dr, dc in DIAG_DIRS:
                    add_step(dr, dc)
        elif ptype == "B":
            for dr, dc in DIAG_DIRS:
                add_ray(dr, dc)
            if prom:
                for dr, dc in ORTHO_DIRS:
                    add_step(dr, dc)
        return dests

    def _find_king(self, board: list[list[dict[str, Any] | None]], owner: int) -> tuple[int, int] | None:
        n = self.board_size
        for r in range(n):
            for c in range(n):
                p = board[r][c]
                if p is not None and p["owner"] == owner and p["type"] == "K":
                    return (r, c)
        return None

    def is_in_check(self, board: list[list[dict[str, Any] | None]], owner: int) -> bool:
        kpos = self._find_king(board, owner)
        if kpos is None:
            return True
        enemy = 1 - owner
        n = self.board_size
        for r in range(n):
            for c in range(n):
                p = board[r][c]
                if p is not None and p["owner"] == enemy:
                    if kpos in self._pseudo_dests(board, r, c):
                        return True
        return False

    def _is_dead_drop(self, owner: int, ptype: str, dst_r: int) -> bool:
        n = self.board_size
        if ptype in ("P", "L") and dst_r == (0 if owner == 0 else n - 1):
            return True
        if ptype == "N" and (dst_r <= 1 if owner == 0 else dst_r >= n - 2):
            return True
        return False

    def _has_nifu(self, board: list[list[dict[str, Any] | None]], owner: int, col: int) -> bool:
        for r in range(self.board_size):
            p = board[r][col]
            if p is not None and p["owner"] == owner and p["type"] == "P" and not p["promoted"]:
                return True
        return False

    def _has_any_escape_move(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        defender: int,
    ) -> bool:
        """Used for Uchifuzume check: does defender have any legal move or drop?"""
        n = self.board_size
        for sr in range(n):
            for sc in range(n):
                p = board[sr][sc]
                if p is None or p["owner"] != defender:
                    continue
                for dr, dc in self._pseudo_dests(board, sr, sc):
                    nb = _clone_board(board)
                    nb[dr][dc] = dict(p)
                    nb[sr][sc] = None
                    if not self.is_in_check(nb, defender):
                        return True
        # Drops that can block or capture? Note: P drop can't capture, only block; non-P drops too
        for pt in HAND_ORDER:
            if hands[defender].get(pt, 0) <= 0:
                continue
            for dr in range(n):
                if self._is_dead_drop(defender, pt, dr):
                    continue
                for dc in range(n):
                    if board[dr][dc] is not None:
                        continue
                    if pt == "P" and self._has_nifu(board, defender, dc):
                        continue
                    nb = _clone_board(board)
                    nb[dr][dc] = _make_piece(defender, pt, False)
                    if not self.is_in_check(nb, defender):
                        return True
        return False

    def get_legal_moves_for_cell(
        self,
        board: list[list[dict[str, Any] | None]],
        owner: int,
        sr: int,
        sc: int,
    ) -> list[tuple[int, int, bool]]:
        """Return list of (dr, dc, promote_flag) legal moves from (sr, sc)."""
        p = board[sr][sc]
        if p is None or p["owner"] != owner:
            return []
        out: list[tuple[int, int, bool]] = []
        for dr, dc in self._pseudo_dests(board, sr, sc):
            nb = _clone_board(board)
            moved = dict(p)
            nb[dr][dc] = moved
            nb[sr][sc] = None
            if self.is_in_check(nb, owner):
                continue
            must_p = self._must_promote(owner, p["type"], dr)
            can_p = self._can_promote(owner, p, sr, dr)
            if must_p:
                out.append((dr, dc, True))
            elif can_p:
                out.append((dr, dc, True))
                out.append((dr, dc, False))
            else:
                out.append((dr, dc, False))
        return out

    def get_legal_drops_for_piece(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        owner: int,
        ptype: str,
    ) -> list[tuple[int, int]]:
        if hands[owner].get(ptype, 0) <= 0:
            return []
        n = self.board_size
        out: list[tuple[int, int]] = []
        for dr in range(n):
            if self._is_dead_drop(owner, ptype, dr):
                continue
            for dc in range(n):
                if board[dr][dc] is not None:
                    continue
                if ptype == "P" and self._has_nifu(board, owner, dc):
                    continue
                nb = _clone_board(board)
                nb[dr][dc] = _make_piece(owner, ptype, False)
                if self.is_in_check(nb, owner):
                    continue
                # Uchifuzume: cannot drop Pawn to deliver immediate checkmate
                if ptype == "P" and self.is_in_check(nb, 1 - owner):
                    nh = _clone_hands(hands)
                    nh[owner]["P"] -= 1
                    if not self._has_any_escape_move(nb, nh, 1 - owner):
                        continue
                out.append((dr, dc))
        return out

    def get_all_legal_actions(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        owner: int,
    ) -> list[dict[str, Any]]:
        actions: list[dict[str, Any]] = []
        n = self.board_size
        for sr in range(n):
            for sc in range(n):
                p = board[sr][sc]
                if p is not None and p["owner"] == owner:
                    for dr, dc, prom in self.get_legal_moves_for_cell(board, owner, sr, sc):
                        actions.append({"type": "move", "src": [sr, sc], "dst": [dr, dc], "promote": prom})
        for pt in HAND_ORDER:
            if hands[owner].get(pt, 0) > 0:
                for dr, dc in self.get_legal_drops_for_piece(board, hands, owner, pt):
                    actions.append({"type": "drop", "piece": pt, "dst": [dr, dc]})
        return actions

    def _state_hash(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        turn: int,
    ) -> str:
        rows: list[str] = []
        for row in board:
            cells = []
            for p in row:
                if p is None:
                    cells.append(".")
                else:
                    cells.append(f"{p['owner']}{p['type']}{'+' if p['promoted'] else ''}")
            rows.append(",".join(cells))
        h0 = "".join(f"{pt}{hands[0][pt]}" for pt in HAND_ORDER)
        h1 = "".join(f"{pt}{hands[1][pt]}" for pt in HAND_ORDER)
        return f"{turn}|{'/'.join(rows)}|{h0}|{h1}"

    def _apply_to_state(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        owner: int,
        action: dict[str, Any],
    ) -> tuple[list[list[dict[str, Any] | None]], list[dict[str, int]], bool]:
        nb = _clone_board(board)
        nh = _clone_hands(hands)
        captured = False
        if action["type"] == "move":
            sr, sc = int(action["src"][0]), int(action["src"][1])
            dr, dc = int(action["dst"][0]), int(action["dst"][1])
            prom = bool(action.get("promote", False))
            piece = nb[sr][sc]
            assert piece is not None
            target = nb[dr][dc]
            if target is not None and target["type"] != "K":
                nh[owner][target["type"]] = nh[owner].get(target["type"], 0) + 1
                captured = True
            moved = dict(piece)
            if prom:
                moved["promoted"] = True
            nb[dr][dc] = moved
            nb[sr][sc] = None
        else:
            pt = str(action["piece"])
            dr, dc = int(action["dst"][0]), int(action["dst"][1])
            nh[owner][pt] -= 1
            nb[dr][dc] = _make_piece(owner, pt, False)
        return nb, nh, captured

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        atype = action.get("type")

        if atype == "resign":
            if player_id not in (0, 1):
                return False, "invalid_player"
            self.winner = 1 - player_id
            if self.session is not None and self.session.mode == "offline":
                self.win_streak = self.win_streak + 1 if self.winner == 0 else 0
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            return True, ""

        if player_id != self.turn:
            return False, "not_your_turn"

        n = self.board_size
        if atype == "move":
            src = action.get("src")
            dst = action.get("dst")
            if not (isinstance(src, (list, tuple)) and isinstance(dst, (list, tuple)) and len(src) == 2 and len(dst) == 2):
                return False, "invalid_coords"
            sr, sc = int(src[0]), int(src[1])
            dr, dc = int(dst[0]), int(dst[1])
            if not (0 <= sr < n and 0 <= sc < n and 0 <= dr < n and 0 <= dc < n):
                return False, "out_of_board"
            p = self.board[sr][sc]
            if p is None or p["owner"] != player_id:
                return False, "not_your_piece"

            promote = bool(action.get("promote", False))
            legal = self.get_legal_moves_for_cell(self.board, player_id, sr, sc)
            if (dr, dc, promote) not in legal:
                return False, "illegal_move"

            nb, nh, captured = self._apply_to_state(self.board, self.hands, player_id, {"type": "move", "src": [sr, sc], "dst": [dr, dc], "promote": promote})
            self.board = nb
            self.hands = nh
            self.last_move = {"type": "move", "src": [sr, sc], "dst": [dr, dc], "promote": promote}
            px, py = self.layout.cell_center(dr, dc)
            if promote and not p["promoted"]:
                self.play_sfx("promote")
                self.particles.emit_burst(px, py, [COIN_GOLD, CRISP_WHITE], count=10, speed=75.0, life=0.28, size=2)
            elif captured:
                self.play_sfx("capture")
                self.particles.emit_burst(px, py, [ELECTRIC_CYAN, COIN_GOLD], count=8, speed=60.0, life=0.22, size=2)
            else:
                self.play_sfx("place")

        elif atype == "drop":
            pt = str(action.get("piece", ""))
            dst = action.get("dst")
            if pt not in HAND_ORDER or self.hands[player_id].get(pt, 0) <= 0:
                return False, "no_piece_in_hand"
            if not (isinstance(dst, (list, tuple)) and len(dst) == 2):
                return False, "invalid_coords"
            dr, dc = int(dst[0]), int(dst[1])
            if not (0 <= dr < n and 0 <= dc < n):
                return False, "out_of_board"
            if self.board[dr][dc] is not None:
                return False, "occupied"
            if self._is_dead_drop(player_id, pt, dr):
                return False, "dead_drop"
            if pt == "P" and self._has_nifu(self.board, player_id, dc):
                return False, "nifu"

            legal_drops = self.get_legal_drops_for_piece(self.board, self.hands, player_id, pt)
            if (dr, dc) not in legal_drops:
                # Specifically distinguish Uchifuzume or self-check
                nb_tmp = _clone_board(self.board)
                nb_tmp[dr][dc] = _make_piece(player_id, pt, False)
                if self.is_in_check(nb_tmp, player_id):
                    return False, "leaves_king_in_check"
                return False, "uchifuzume"

            nb, nh, _ = self._apply_to_state(self.board, self.hands, player_id, {"type": "drop", "piece": pt, "dst": [dr, dc]})
            self.board = nb
            self.hands = nh
            self.last_move = {"type": "drop", "piece": pt, "dst": [dr, dc]}
            self.play_sfx("place")
        else:
            return False, "invalid_action"

        self._selected_cell = None
        self._selected_drop = None
        self._legal_dests = set()
        self._promo_prompt = None
        self.move_count += 1

        opp = 1 - player_id
        self.turn = opp
        self.in_check = self.is_in_check(self.board, opp)
        opp_actions = self.get_all_legal_actions(self.board, self.hands, opp)
        if not opp_actions:
            self.winner = player_id
            if self.session is not None and self.session.mode == "offline":
                self.win_streak = self.win_streak + 1 if self.winner == 0 else 0
            self.shake.trigger(4, 0.25)
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            return True, ""

        if self.in_check:
            self.play_sfx("check")

        sh = self._state_hash(self.board, self.hands, self.turn)
        self.position_counts[sh] = self.position_counts.get(sh, 0) + 1
        if self.position_counts[sh] >= 4 or self.move_count >= self.MAX_MOVES_DRAW:
            self.is_draw = True
            self.play_sfx("draw")

        return True, ""

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "board_size": self.board_size,
            "board": [[dict(c) if c is not None else None for c in row] for row in self.board],
            "hands": [dict(h) for h in self.hands],
            "turn": self.turn,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "in_check": self.in_check,
            "last_move": self.last_move,
            "move_count": self.move_count,
            "win_streak": self.win_streak,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        new_size = int(state.get("board_size", self.board_size))
        if new_size != self.board_size:
            self.board_size = new_size
            cell_sz = 54 if self.board_size == 5 else 33
            self.layout = GridLayout.centered(self.board_size, self.board_size, cell_size=cell_sz, right_panel_w=292, pad=10, mode="cells")
        self.board = state.get("board", self.board)
        self.hands = state.get("hands", self.hands)
        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))
        self.in_check = bool(state.get("in_check", False))
        self.last_move = state.get("last_move")
        self.move_count = int(state.get("move_count", 0))
        self.win_streak = int(state.get("win_streak", 0))
        self._selected_cell = None
        self._selected_drop = None
        self._legal_dests = set()
        self._promo_prompt = None

    def _evaluate_state(self, board: list[list[dict[str, Any] | None]], hands: list[dict[str, int]], bot_id: int) -> float:
        n = self.board_size
        score = 0.0
        for r in range(n):
            for c in range(n):
                p = board[r][c]
                if p is None:
                    continue
                val = PROMOTED_VALUES.get(p["type"], PIECE_VALUES[p["type"]]) if p["promoted"] else PIECE_VALUES[p["type"]]
                # Advancement bonus toward enemy camp
                adv = (n - 1 - r) if p["owner"] == 0 else r
                pos_bonus = adv * (4.0 if p["type"] != "K" else -3.0)
                if p["owner"] == bot_id:
                    score += val + pos_bonus
                else:
                    score -= val + pos_bonus
        for pt in HAND_ORDER:
            score += hands[bot_id].get(pt, 0) * PIECE_VALUES[pt] * 1.08
            score -= hands[1 - bot_id].get(pt, 0) * PIECE_VALUES[pt] * 1.08
        return score

    def _ordered_actions_for_ai(
        self,
        board: list[list[dict[str, Any] | None]],
        hands: list[dict[str, int]],
        owner: int,
        max_drops: int = 18,
    ) -> list[dict[str, Any]]:
        n = self.board_size
        scored: list[tuple[int, dict[str, Any]]] = []
        for sr in range(n):
            for sc in range(n):
                p = board[sr][sc]
                if p is None or p["owner"] != owner:
                    continue
                for dr, dc, prom in self.get_legal_moves_for_cell(board, owner, sr, sc):
                    pri = 0
                    tgt = board[dr][dc]
                    if tgt is not None:
                        pri += 1000 + PIECE_VALUES.get(tgt["type"], 100)
                    if prom and not p["promoted"]:
                        pri += 300
                    scored.append((pri, {"type": "move", "src": [sr, sc], "dst": [dr, dc], "promote": prom}))

        drops: list[tuple[int, dict[str, Any]]] = []
        for pt in HAND_ORDER:
            if hands[owner].get(pt, 0) <= 0:
                continue
            for dr, dc in self.get_legal_drops_for_piece(board, hands, owner, pt):
                pri = 80 if pt in ("R", "B", "G", "S") else 30
                drops.append((pri, {"type": "drop", "piece": pt, "dst": [dr, dc]}))
        drops.sort(key=lambda x: x[0], reverse=True)
        scored.extend(drops[:max_drops])
        scored.sort(key=lambda x: x[0], reverse=True)
        return [act for _, act in scored]

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        return self.turn

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over() or player_id != self.turn:
            return None

        actions = self._ordered_actions_for_ai(self.board, self.hands, player_id, max_drops=24)
        if not actions:
            return None

        if difficulty == "easy":
            scored_easy: list[tuple[float, dict[str, Any]]] = []
            for act in actions[:32]:
                nb, nh, _ = self._apply_to_state(self.board, self.hands, player_id, act)
                sc = self._evaluate_state(nb, nh, player_id) + self._rng.uniform(-120.0, 120.0)
                if self.is_in_check(nb, 1 - player_id):
                    sc += 80.0
                scored_easy.append((sc, act))
            scored_easy.sort(key=lambda x: x[0], reverse=True)
            return scored_easy[0][1]

        # Hard Bot: Alpha-Beta Minimax via shared Grid Engine
        root_state = (_clone_board(self.board), _clone_hands(self.hands))

        def get_moves(st, is_max):
            b, h = st
            mover = player_id if is_max else (1 - player_id)
            return self._ordered_actions_for_ai(b, h, mover, max_drops=10)[:28]

        def apply_mv(st, mv, is_max):
            b, h = st
            mover = player_id if is_max else (1 - player_id)
            nb, nh, _ = self._apply_to_state(b, h, mover, mv)
            return (nb, nh)

        def eval_fn(st):
            b, h = st
            return self._evaluate_state(b, h, player_id)

        depth = 3 if self.board_size == 5 else 2
        best_act, _ = alpha_beta_search(
            root_state,
            max_depth=depth,
            is_maximizing=True,
            get_moves_fn=get_moves,
            apply_move_fn=apply_mv,
            evaluate_fn=eval_fn,
            time_limit=0.30,
            noise=6.0,
            rng=self._rng,
        )
        return best_act or actions[0]

    def is_game_over(self) -> bool:
        return self.winner is not None or self.is_draw

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.winner == 0 and self.win_streak > 0:
            diff = self.session.difficulty.upper() if self.session is not None else "EASY"
            return (self.win_streak, f"{self.board_size}x{self.board_size}({diff})")
        return None

    def handle_escape(self) -> bool:
        if self._promo_prompt is not None:
            self._promo_prompt = None
            return True
        if self._selected_cell is not None or self._selected_drop is not None:
            self._selected_cell = None
            self._selected_drop = None
            self._legal_dests = set()
            return True
        return False

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            return

        if self._promo_prompt is not None:
            for btn in (self.btn_promo_yes, self.btn_promo_no):
                if btn.handle_event(event, audio=self.app.audio if self.app else None):
                    return
            return

        if self.btn_kanji.handle_event(event, audio=self.app.audio if self.app else None):
            return
        if self.turn == self.local_player_id and self.btn_resign.handle_event(event, audio=self.app.audio if self.app else None):
            return

        if event.type == pygame.MOUSEMOTION:
            self._hover_cell = self.layout.pos_to_cell(event.pos)
            self._hover_hand_piece = None
            for pt, r in self._hand_rects_p0.items():
                if r.collidepoint(event.pos) and self.hands[0].get(pt, 0) > 0:
                    self._hover_hand_piece = pt
                    break
            if self._hover_hand_piece is None:
                for pt, r in self._hand_rects_p1.items():
                    if r.collidepoint(event.pos) and self.hands[1].get(pt, 0) > 0:
                        self._hover_hand_piece = pt
                        break
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.turn != self.local_player_id:
                return

            # Click own Komadai hand piece
            hand_rects = self._hand_rects_p0 if self.local_player_id == 0 else self._hand_rects_p1
            for pt, r in hand_rects.items():
                if r.collidepoint(event.pos) and self.hands[self.local_player_id].get(pt, 0) > 0:
                    self._selected_cell = None
                    self._selected_drop = pt
                    self._legal_dests = set(self.get_legal_drops_for_piece(self.board, self.hands, self.local_player_id, pt))
                    self.play_sfx("move")
                    return

            cell = self.layout.pos_to_cell(event.pos)
            if cell is None:
                self._selected_cell = None
                self._selected_drop = None
                self._legal_dests = set()
                return

            dr, dc = cell
            # Execute drop
            if self._selected_drop is not None and cell in self._legal_dests:
                self._act({"type": "drop", "piece": self._selected_drop, "dst": [dr, dc]})
                return

            # Execute board move
            if self._selected_cell is not None and cell in self._legal_dests:
                sr, sc = self._selected_cell
                legal_for_dst = [m for m in self.get_legal_moves_for_cell(self.board, self.local_player_id, sr, sc) if (m[0], m[1]) == cell]
                if len(legal_for_dst) == 2:
                    self._promo_prompt = ((sr, sc), (dr, dc))
                    self.play_sfx("click")
                elif len(legal_for_dst) == 1:
                    self._act({"type": "move", "src": [sr, sc], "dst": [dr, dc], "promote": legal_for_dst[0][2]})
                return

            # Select own piece on board
            p = self.board[dr][dc]
            if p is not None and p["owner"] == self.local_player_id:
                self._selected_drop = None
                self._selected_cell = cell
                self._legal_dests = {(m[0], m[1]) for m in self.get_legal_moves_for_cell(self.board, self.local_player_id, dr, dc)}
                self.play_sfx("move")
            else:
                self._selected_cell = None
                self._selected_drop = None
                self._legal_dests = set()

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)

    def _draw_kanji_glyph(self, surface: pygame.Surface, key: str, cx: int, cy: int, color: tuple[int, int, int], scale: int = 2) -> None:
        pat = KANJI_7X7.get(key)
        if pat is None:
            return
        w = len(pat[0]) * scale
        h = len(pat) * scale
        ox = cx - w // 2
        oy = cy - h // 2
        for ry, row in enumerate(pat):
            for rx, ch in enumerate(row):
                if ch == "#":
                    pygame.draw.rect(surface, color, (ox + rx * scale, oy + ry * scale, scale, scale))

    def _piece_label(self, ptype: str, promoted: bool) -> str:
        lang = self.app.i18n.lang if self.app is not None else "en"
        base = LABELS_VI[ptype] if lang == "vi" else LABELS_EN[ptype]
        return f"+{base}" if promoted else base

    def _draw_shogi_piece(self, surface: pygame.Surface, rect: pygame.Rect, piece: dict[str, Any], is_selected: bool) -> None:
        owner = piece["owner"]
        ptype = piece["type"]
        prom = piece["promoted"]
        m = 3 if self.board_size == 9 else 5
        cx, cy = rect.center
        if owner == 0:  # Point UP
            pts = [
                (cx, rect.top + m),
                (rect.right - m - 2, rect.top + m + 6),
                (rect.right - m, rect.bottom - m),
                (rect.left + m, rect.bottom - m),
                (rect.left + m + 2, rect.top + m + 6),
            ]
            trim = COIN_GOLD if prom else ELECTRIC_CYAN
        else:  # Point DOWN
            pts = [
                (rect.left + m, rect.top + m),
                (rect.right - m, rect.top + m),
                (rect.right - m - 2, rect.bottom - m - 6),
                (cx, rect.bottom - m),
                (rect.left + m + 2, rect.bottom - m - 6),
            ]
            trim = COIN_GOLD if prom else ARCADE_MAGENTA

        pygame.draw.polygon(surface, PARCHMENT, pts)
        pygame.draw.polygon(surface, COIN_GOLD if is_selected else RETRO_WOOD, pts, 2 if is_selected else 1)
        pygame.draw.line(surface, trim, pts[0], pts[1], 1)

        fg = DANGER_RED if prom else INK_BLACK
        if self.use_kanji:
            k_key = f"+{ptype}" if (prom and f"+{ptype}" in KANJI_7X7) else ptype
            self._draw_kanji_glyph(surface, k_key, cx, cy + (1 if owner == 0 else -1), fg, scale=2 if self.board_size == 9 else 3)
        elif self.app is not None:
            lbl = self._piece_label(ptype, prom)
            self.app.fonts.draw_text(
                surface,
                lbl,
                (cx, cy + (2 if owner == 0 else -1)),
                size="xs" if self.board_size == 9 else "md",
                color=fg,
                bold=True,
                align="center",
                shadow_color=None,
            )

    def _draw_mini_move_diagram(self, surface: pygame.Surface, box: pygame.Rect, piece: dict[str, Any] | None) -> None:
        draw_panel(surface, box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        t = self.app.i18n.t if self.app is not None else (lambda k, **_: k)
        if self.app is not None:
            self.app.fonts.draw_text(surface, t("shogi.move_guide"), (box.left + 8, box.top + 8), size="xs", color=COIN_GOLD, bold=True)

        grid_x = box.right - 58
        grid_y = box.top + 8
        csz = 16
        for r in range(3):
            for c in range(3):
                cr = pygame.Rect(grid_x + c * csz, grid_y + r * csz, csz - 1, csz - 1)
                pygame.draw.rect(surface, DEEP_CABINET, cr)
                pygame.draw.rect(surface, CRT_SLATE, cr, 1)
        pygame.draw.rect(surface, COIN_GOLD, (grid_x + csz + 3, grid_y + csz + 3, csz - 7, csz - 7))

        if piece is None:
            if self.app is not None:
                self.app.fonts.draw_text(surface, t("shogi.hover_piece"), (box.left + 8, box.top + 28), size="xs", color=dim_color(CRISP_WHITE, 0.7))
            return

        ptype = piece["type"]
        prom = piece["promoted"]
        if self.app is not None:
            pname = t(f"shogi.p_{ptype}{'_p' if prom else ''}")
            self.app.fonts.draw_text(surface, pname, (box.left + 8, box.top + 26), size="xs", color=DANGER_RED if prom else ELECTRIC_CYAN, bold=True)

        # Show 1-step & ray markers relative to Sente orientation (up = -1)
        steps: list[tuple[int, int]] = []
        rays: list[tuple[int, int]] = []
        if prom and ptype in ("S", "N", "L", "P"):
            steps.extend(GOLD_STEPS)
        elif ptype == "K":
            steps.extend(KING_STEPS)
        elif ptype == "G":
            steps.extend(GOLD_STEPS)
        elif ptype == "S":
            steps.extend(SILVER_STEPS)
        elif ptype == "N":
            steps.extend([(-1, -1), (-1, 1)])  # Knight jump icon indicator
        elif ptype == "P":
            steps.extend(PAWN_STEPS)
        elif ptype == "L":
            rays.append((-1, 0))
        elif ptype == "R":
            rays.extend(ORTHO_DIRS)
            if prom:
                steps.extend(DIAG_DIRS)
        elif ptype == "B":
            rays.extend(DIAG_DIRS)
            if prom:
                steps.extend(ORTHO_DIRS)

        for dr, dc in steps:
            cx = grid_x + (1 + dc) * csz + csz // 2
            cy = grid_y + (1 + dr) * csz + csz // 2
            col = NEON_COLOR = LASER_GREEN if ptype != "N" else COIN_GOLD
            pygame.draw.circle(surface, col, (cx, cy), 3)
        for dr, dc in rays:
            cx = grid_x + (1 + dc) * csz + csz // 2
            cy = grid_y + (1 + dr) * csz + csz // 2
            pygame.draw.line(surface, ELECTRIC_CYAN, (grid_x + csz + csz // 2, grid_y + csz + csz // 2), (cx, cy), 2)

    def _draw_komadai(self, surface: pygame.Surface, rect: pygame.Rect, owner: int, label: str, out_rects: dict[str, pygame.Rect]) -> None:
        out_rects.clear()
        is_cur = (self.turn == owner) and not self.is_game_over()
        bcol = (ELECTRIC_CYAN if owner == 0 else ARCADE_MAGENTA) if is_cur else CRT_SLATE
        draw_panel(surface, rect, fill=ARCADE_VOID, border=bcol, shadow=False)
        if self.app is not None:
            self.app.fonts.draw_text(surface, label, (rect.left + 8, rect.top + 6), size="xs", color=ELECTRIC_CYAN if owner == 0 else ARCADE_MAGENTA, bold=True)

        sx = rect.left + 8
        sy = rect.top + 20
        bw = 36
        for idx, pt in enumerate(HAND_ORDER):
            r = pygame.Rect(sx + idx * (bw + 2), sy, bw, 24)
            out_rects[pt] = r
            cnt = self.hands[owner].get(pt, 0)
            is_sel = owner == self.local_player_id and self._selected_drop == pt
            if cnt > 0:
                draw_panel(surface, r, fill=CRT_SLATE if is_sel else DEEP_CABINET, border=COIN_GOLD if is_sel else CRT_SLATE, shadow=False)
                if self.app is not None:
                    self.app.fonts.draw_text(surface, f"{self._piece_label(pt, False)}{cnt}", r.center, size="xs", color=CRISP_WHITE, bold=True, align="center", shadow_color=None)
            else:
                pygame.draw.rect(surface, dim_color(CRT_SLATE, 0.35), r, 1)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        ox, oy = self.shake.get_offset()
        t = self.app.i18n.t if self.app is not None else (lambda k, **_: k)
        n = self.board_size

        # Wooden Shogi Board
        b_rect = self.layout.board_rect().inflate(12, 12).move(ox, oy)
        draw_panel(surface, b_rect, fill=RETRO_WOOD, border=COIN_GOLD)

        for r in range(n):
            for c in range(n):
                cr = self.layout.cell_rect(r, c).move(ox, oy)
                is_last = self.last_move is not None and self.last_move.get("dst") == [r, c]
                is_sel = self._selected_cell == (r, c)
                fill = dim_color(COIN_GOLD, 0.45) if is_last else PARCHMENT
                if is_sel:
                    fill = COIN_GOLD
                pygame.draw.rect(surface, fill, cr)
                pygame.draw.rect(surface, RETRO_WOOD, cr, 1)

                if (r, c) in self._legal_dests:
                    pygame.draw.circle(surface, LASER_GREEN, cr.center, 5)
                    pygame.draw.circle(surface, INK_BLACK, cr.center, 5, 1)

                piece = self.board[r][c]
                if piece is not None:
                    self._draw_shogi_piece(surface, cr, piece, is_sel)

        # Right Panel
        panel = self.layout.panel_rect().move(ox, oy)
        draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=COIN_GOLD)

        if self.app is not None:
            fonts = self.app.fonts
            # Status banner
            if self.winner is not None:
                banner = t("shogi.win_sente") if self.winner == 0 else t("shogi.win_gote")
                bcol = COIN_GOLD
            elif self.is_draw:
                banner = t("shogi.draw_sennichite")
                bcol = COIN_GOLD
            elif self.in_check:
                banner = t("shogi.check_alert")
                bcol = DANGER_RED
            elif self.turn == self.local_player_id:
                banner = t("common.your_turn")
                bcol = ELECTRIC_CYAN
            else:
                banner = t("common.wait_turn")
                bcol = ARCADE_MAGENTA

            fonts.draw_text(surface, banner, (panel.centerx, panel.top + 14), size="sm", color=bcol, bold=True, align="center")

            # Gote Komadai (Top)
            self._draw_komadai(surface, pygame.Rect(panel.left + 8, panel.top + 28, panel.w - 16, 48), 1, t("shogi.gote_hand"), self._hand_rects_p1)

            # Promo modal OR 3x3 Move guide
            mid_box = pygame.Rect(panel.left + 8, panel.top + 84, panel.w - 16, 62)
            if self._promo_prompt is not None:
                draw_panel(surface, mid_box, fill=ARCADE_VOID, border=COIN_GOLD, shadow=False)
                fonts.draw_text(surface, t("shogi.promo_ask"), (mid_box.centerx, mid_box.top + 14), size="xs", color=COIN_GOLD, bold=True, align="center")
                self.btn_promo_yes.label = t("shogi.promote_yes")
                self.btn_promo_no.label = t("shogi.promote_no")
                self.btn_promo_yes.draw(surface, fonts)
                self.btn_promo_no.draw(surface, fonts)
            else:
                inspected = None
                if self._selected_cell is not None:
                    inspected = self.board[self._selected_cell[0]][self._selected_cell[1]]
                elif self._selected_drop is not None:
                    inspected = _make_piece(self.local_player_id, self._selected_drop, False)
                elif self._hover_cell is not None:
                    inspected = self.board[self._hover_cell[0]][self._hover_cell[1]]
                elif self._hover_hand_piece is not None:
                    inspected = _make_piece(self.local_player_id, self._hover_hand_piece, False)
                self._draw_mini_move_diagram(surface, mid_box, inspected)

            # Sente Komadai (Bottom-Mid)
            self._draw_komadai(surface, pygame.Rect(panel.left + 8, panel.top + 166, panel.w - 16, 48), 0, t("shogi.sente_hand"), self._hand_rects_p0)

            fonts.draw_text(surface, f"{self.board_size}x{self.board_size}  •  {t('shogi.moves_n', n=self.move_count)}", (panel.centerx, panel.bottom - 44), size="xs", color=CRISP_WHITE, align="center")

            self.btn_kanji.active = self.use_kanji
            self.btn_kanji.draw(surface, fonts)
            self.btn_resign.label = t("go.btn_resign")
            self.btn_resign.enabled = (not self.is_game_over()) and (self.turn == self.local_player_id)
            self.btn_resign.draw(surface, fonts)

        self.particles.draw(surface)
