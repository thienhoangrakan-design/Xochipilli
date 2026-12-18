"""Battleship — 10x10 Retro Radar naval combat with LAN anti-cheat & 3-tier Probability AI."""

from __future__ import annotations

import math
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
    LASER_GREEN,
    NEON_ORANGE,
    PARCHMENT,
    RETRO_ICE,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

GRID_N = 10
COL_LABELS = "ABCDEFGHIJ"

FLEET_SPECS: tuple[tuple[str, int], ...] = (
    ("carrier", 5),
    ("battleship", 4),
    ("cruiser", 3),
    ("submarine", 3),
    ("destroyer", 2),
)
FLEET_LENGTHS: dict[str, int] = dict(FLEET_SPECS)


class BattleshipGame(BaseGame):
    """10x10 Battleship with parallel LAN setup, strict anti-cheat filtering & Probability AI."""

    CELL = 17
    GRID_PX = GRID_N * CELL  # 170
    LEFT_X = 28
    RIGHT_X = 450
    GRID_Y = 74

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        self.phase: str = "setup"  # "setup" | "combat" | "game_over"
        self.turn: int = 0
        self.winner: int | None = None
        self.ready: list[bool] = [False, False]

        # Authoritative ship placements: _ships[pid][ship_id] = list of (r, c)
        self._ships: list[dict[str, list[tuple[int, int]]]] = [{}, {}]
        # shots[attacker_pid][r][c] = None | "hit" | "miss"
        self.shots: list[list[list[str | None]]] = [
            [[None] * GRID_N for _ in range(GRID_N)],
            [[None] * GRID_N for _ in range(GRID_N)],
        ]
        self.shots_fired: list[int] = [0, 0]
        self.last_event: dict[str, Any] | None = None

        # Client-side filtered views of enemy fleet (populated on LAN client via apply_remote_state)
        self.enemy_sunk_ships_view: list[dict[str, Any]] = []
        self.enemy_remaining_lengths_view: list[int] = [l for _, l in FLEET_SPECS]

        # Local setup UI state
        self.selected_ship: str = FLEET_SPECS[0][0]
        self.place_orient: str = "H"
        self._hover_left: tuple[int, int] | None = None
        self._hover_right: tuple[int, int] | None = None
        self._anim_t: float = 0.0

        self.panel = pygame.Rect(212, 46, 214, 298)
        self._ship_btn_rects: dict[str, pygame.Rect] = {}
        for idx, (sid, _) in enumerate(FLEET_SPECS):
            self._ship_btn_rects[sid] = pygame.Rect(self.panel.left + 12, self.panel.top + 54 + idx * 26, self.panel.w - 24, 22)

        self.btn_rotate = PixelButton(
            (self.panel.left + 12, self.panel.top + 194, 92, 26),
            "ROTATE (R)",
            self._toggle_orient,
            border=COIN_GOLD,
            hover_border=ELECTRIC_CYAN,
            font_size="xs",
        )
        self.btn_random = PixelButton(
            (self.panel.left + 110, self.panel.top + 194, 92, 26),
            "RANDOM",
            self._on_random,
            border=ELECTRIC_CYAN,
            hover_border=COIN_GOLD,
            font_size="xs",
        )
        self.btn_ready = PixelButton(
            (self.panel.left + 12, self.panel.top + 228, self.panel.w - 24, 30),
            "READY!",
            self._on_ready,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="sm",
        )
        self.btn_again = PixelButton(
            (self.panel.left + 12, self.panel.bottom - 38, self.panel.w - 24, 28),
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
        self.phase = "setup"
        self.turn = 0
        self.winner = None
        self.ready = [False, False]
        self._ships = [{}, {}]
        self.shots = [
            [[None] * GRID_N for _ in range(GRID_N)],
            [[None] * GRID_N for _ in range(GRID_N)],
        ]
        self.shots_fired = [0, 0]
        self.last_event = None
        self.enemy_sunk_ships_view = []
        self.enemy_remaining_lengths_view = [l for _, l in FLEET_SPECS]
        self.selected_ship = FLEET_SPECS[0][0]
        self.place_orient = "H"
        self.particles.clear()

    def _toggle_orient(self) -> None:
        self.place_orient = "V" if self.place_orient == "H" else "H"

    def _on_random(self) -> None:
        if self.phase == "setup":
            self.submit_action({"type": "random_fleet"})

    def _on_ready(self) -> None:
        if self.phase == "setup" and len(self._ships[self.local_player_id]) == len(FLEET_SPECS):
            self.submit_action({"type": "ready"})

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "setup":
            if self.ready[0] and not self.ready[1]:
                return 1
            return None
        if self.phase == "combat" and self.turn == 1:
            return 1
        return None

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.is_game_over() and self.winner == 0:
            diff = self.session.difficulty.upper() if self.session else "BOT"
            score = max(100, 1200 - self.shots_fired[0] * 10)
            return (score, f"BS({diff})")
        return None

    @staticmethod
    def compute_ship_cells(ship_id: str, r: int, c: int, orient: str) -> list[tuple[int, int]] | None:
        length = FLEET_LENGTHS.get(ship_id)
        if length is None or orient not in ("H", "V"):
            return None
        cells: list[tuple[int, int]] = []
        for i in range(length):
            nr = r + (i if orient == "V" else 0)
            nc = c + (i if orient == "H" else 0)
            if not (0 <= nr < GRID_N and 0 <= nc < GRID_N):
                return None
            cells.append((nr, nc))
        return cells

    def _can_place_ship(self, pid: int, ship_id: str, r: int, c: int, orient: str) -> tuple[bool, str, list[tuple[int, int]] | None]:
        cells = self.compute_ship_cells(ship_id, r, c, orient)
        if cells is None:
            return False, "out_of_bounds", None
        occupied = {
            cell
            for sid, scells in self._ships[pid].items()
            if sid != ship_id
            for cell in scells
        }
        if any(cell in occupied for cell in cells):
            return False, "ship_overlap", None
        return True, "", cells

    def _random_fleet_for(self, pid: int) -> dict[str, list[tuple[int, int]]]:
        fleet: dict[str, list[tuple[int, int]]] = {}
        occupied: set[tuple[int, int]] = set()
        for sid, length in FLEET_SPECS:
            placements: list[list[tuple[int, int]]] = []
            for orient in ("H", "V"):
                for r in range(GRID_N):
                    for c in range(GRID_N):
                        cells = self.compute_ship_cells(sid, r, c, orient)
                        if cells is not None and not any(cell in occupied for cell in cells):
                            placements.append(cells)
            chosen = self._rng.choice(placements)
            fleet[sid] = chosen
            occupied.update(chosen)
        return fleet

    def _is_ship_sunk(self, owner_pid: int, ship_id: str) -> bool:
        cells = self._ships[owner_pid].get(ship_id)
        if not cells:
            return False
        attacker = 1 - owner_pid
        return all(self.shots[attacker][r][c] == "hit" for r, c in cells)

    def _all_ships_sunk(self, owner_pid: int) -> bool:
        if len(self._ships[owner_pid]) < len(FLEET_SPECS):
            return False
        return all(self._is_ship_sunk(owner_pid, sid) for sid, _ in FLEET_SPECS)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if player_id not in (0, 1):
            return False, "invalid_player"
        atype = action.get("type")

        if self.phase == "setup":
            if atype == "place_ship":
                ship_id = action.get("ship")
                r = action.get("r")
                c = action.get("c")
                orient = action.get("orient")
                if not isinstance(ship_id, str) or not isinstance(r, int) or not isinstance(c, int) or not isinstance(orient, str):
                    return False, "invalid_ship_action"
                ok, reason, cells = self._can_place_ship(player_id, ship_id, r, c, orient)
                if not ok or cells is None:
                    return False, reason
                self._ships[player_id][ship_id] = cells
                self.ready[player_id] = False
                self.play_sfx("place")
                # Advance selection to next unplaced ship on local player
                if player_id == self.local_player_id:
                    for sid, _ in FLEET_SPECS:
                        if sid not in self._ships[player_id]:
                            self.selected_ship = sid
                            break
                return True, ""

            if atype == "random_fleet":
                self._ships[player_id] = self._random_fleet_for(player_id)
                self.ready[player_id] = False
                self.play_sfx("flip")
                return True, ""

            if atype == "ready":
                if len(self._ships[player_id]) != len(FLEET_SPECS):
                    return False, "fleet_incomplete"
                self.ready[player_id] = True
                self.play_sfx("click")
                if self.ready[0] and self.ready[1]:
                    self.phase = "combat"
                    self.turn = 0
                    self.play_sfx("connect")
                return True, ""

            if atype == "auto_ready":
                if len(self._ships[player_id]) != len(FLEET_SPECS):
                    self._ships[player_id] = self._random_fleet_for(player_id)
                self.ready[player_id] = True
                if self.ready[0] and self.ready[1]:
                    self.phase = "combat"
                    self.turn = 0
                return True, ""

            return False, "invalid_setup_action"

        if self.phase != "combat":
            return False, "game_over"
        if player_id != self.turn:
            return False, "not_your_turn"
        if atype != "fire":
            return False, "invalid_action"

        r = action.get("r")
        c = action.get("c")
        if not isinstance(r, int) or not isinstance(c, int) or not (0 <= r < GRID_N and 0 <= c < GRID_N):
            return False, "invalid_coord"
        if self.shots[player_id][r][c] is not None:
            return False, "already_fired"

        opp = 1 - player_id
        self.shots_fired[player_id] += 1

        hit_ship: str | None = None
        for sid, cells in self._ships[opp].items():
            if (r, c) in cells:
                hit_ship = sid
                break

        if hit_ship is not None:
            self.shots[player_id][r][c] = "hit"
            sunk = self._is_ship_sunk(opp, hit_ship)
            result = "sunk" if sunk else "hit"
            self.last_event = {
                "result": result,
                "ship": hit_ship if sunk else None,
                "by": player_id,
                "r": r,
                "c": c,
            }
            self._trigger_shot_fx(player_id, r, c, result)
            if self._all_ships_sunk(opp):
                self.phase = "game_over"
                self.winner = player_id
                self._trigger_end_fx()
            else:
                self.turn = opp
        else:
            self.shots[player_id][r][c] = "miss"
            self.last_event = {"result": "miss", "ship": None, "by": player_id, "r": r, "c": c}
            self._trigger_shot_fx(player_id, r, c, "miss")
            self.turn = opp

        return True, ""

    def _trigger_shot_fx(self, shooter: int, r: int, c: int, result: str) -> None:
        base_x = self.RIGHT_X if shooter == self.local_player_id else self.LEFT_X
        cx = base_x + c * self.CELL + self.CELL // 2
        cy = self.GRID_Y + r * self.CELL + self.CELL // 2
        if result == "sunk":
            self.particles.emit_burst(cx, cy, colors=[DANGER_RED, COIN_GOLD, NEON_ORANGE, CRISP_WHITE], count=26, speed=105.0)
            self.shake.trigger(magnitude=4, duration=0.22)
            self.play_sfx("sunk")
        elif result == "hit":
            self.particles.emit_burst(cx, cy, colors=[DANGER_RED, NEON_ORANGE, COIN_GOLD], count=14, speed=75.0)
            self.shake.trigger(magnitude=2, duration=0.14)
            self.play_sfx("hit")
        else:
            self.particles.emit_sparkle(cx, cy, color=CRISP_WHITE)
            self.play_sfx("miss")

    def _trigger_end_fx(self) -> None:
        if self.winner is not None:
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        """Return strictly filtered state: NEVER reveal opponent's unsunk ship coordinates."""
        opp = 1 - player_id
        my_ships_list = [
            {
                "id": sid,
                "length": FLEET_LENGTHS[sid],
                "cells": [[r, c] for r, c in self._ships[player_id][sid]],
                "sunk": self._is_ship_sunk(player_id, sid),
            }
            for sid, _ in FLEET_SPECS
            if sid in self._ships[player_id]
        ]

        enemy_sunk: list[dict[str, Any]] = []
        enemy_rem_lengths: list[int] = []
        for sid, length in FLEET_SPECS:
            if sid in self._ships[opp] and self._is_ship_sunk(opp, sid):
                enemy_sunk.append({
                    "id": sid,
                    "length": length,
                    "cells": [[r, c] for r, c in self._ships[opp][sid]],
                })
            else:
                enemy_rem_lengths.append(length)

        return {
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "ready": list(self.ready),
            "shots_fired": list(self.shots_fired),
            "my_ships": my_ships_list,
            "my_shots": [list(row) for row in self.shots[player_id]],
            "enemy_shots": [list(row) for row in self.shots[opp]],
            "enemy_sunk_ships": enemy_sunk,
            "enemy_remaining_lengths": sorted(enemy_rem_lengths, reverse=True),
            "last_event": self.last_event,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_over = self.is_game_over()
        old_evt = self.last_event
        pid = int(state.get("your_id", self.local_player_id))
        opp = 1 - pid

        self.phase = str(state.get("phase", "setup"))
        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.ready = list(state.get("ready", [False, False]))
        self.shots_fired = list(state.get("shots_fired", [0, 0]))

        # Client only stores its OWN ships and filtered shot matrices
        self._ships[pid] = {
            item["id"]: [(int(cell[0]), int(cell[1])) for cell in item["cells"]]
            for item in state.get("my_ships", [])
        }
        self._ships[opp] = {}

        if "my_shots" in state:
            self.shots[pid] = [list(row) for row in state["my_shots"]]
        if "enemy_shots" in state:
            self.shots[opp] = [list(row) for row in state["enemy_shots"]]

        self.enemy_sunk_ships_view = list(state.get("enemy_sunk_ships", []))
        self.enemy_remaining_lengths_view = list(state.get("enemy_remaining_lengths", []))
        self.last_event = state.get("last_event")

        if self.last_event and self.last_event != old_evt:
            self._trigger_shot_fx(
                int(self.last_event["by"]),
                int(self.last_event["r"]),
                int(self.last_event["c"]),
                str(self.last_event["result"]),
            )

        if not old_over and self.is_game_over():
            self._trigger_end_fx()

    def _sunk_and_unsunk_hits_for(self, pid: int) -> tuple[set[tuple[int, int]], list[tuple[int, int]], list[int]]:
        opp = 1 - pid
        if self._ships[opp]:
            sunk_cells: set[tuple[int, int]] = set()
            rem_lengths: list[int] = []
            for sid, length in FLEET_SPECS:
                if self._is_ship_sunk(opp, sid):
                    sunk_cells.update(self._ships[opp][sid])
                else:
                    rem_lengths.append(length)
        else:
            sunk_cells = {
                (int(cell[0]), int(cell[1]))
                for item in self.enemy_sunk_ships_view
                for cell in item.get("cells", [])
            }
            rem_lengths = list(self.enemy_remaining_lengths_view)

        unsunk_hits = [
            (r, c)
            for r in range(GRID_N)
            for c in range(GRID_N)
            if self.shots[pid][r][c] == "hit" and (r, c) not in sunk_cells
        ]
        return sunk_cells, unsunk_hits, rem_lengths

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase == "setup":
            if not self.ready[player_id]:
                return {"type": "auto_ready"}
            return None
        if self.phase != "combat" or self.turn != player_id:
            return None

        my_shots = self.shots[player_id]
        unshot = [(r, c) for r in range(GRID_N) for c in range(GRID_N) if my_shots[r][c] is None]
        if not unshot:
            return None

        sunk_cells, unsunk_hits, rem_lengths = self._sunk_and_unsunk_hits_for(player_id)
        unsunk_set = set(unsunk_hits)

        if difficulty == "easy":
            if unsunk_hits:
                adj_cands: list[tuple[int, int]] = []
                for hr, hc in unsunk_hits:
                    for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        nr, nc = hr + dr, hc + dc
                        if 0 <= nr < GRID_N and 0 <= nc < GRID_N and my_shots[nr][nc] is None:
                            adj_cands.append((nr, nc))
                if adj_cands:
                    pick = self._rng.choice(adj_cands)
                    return {"type": "fire", "r": pick[0], "c": pick[1]}
            pick = self._rng.choice(unshot)
            return {"type": "fire", "r": pick[0], "c": pick[1]}

        # Hard Bot: 3-tier Target Mode (axis alignment) + Checkerboard Parity + Probability Density Heatmap
        heat = [[0.0] * GRID_N for _ in range(GRID_N)]
        if not rem_lengths:
            rem_lengths = [2]

        for length in rem_lengths:
            for orient in ("H", "V"):
                r_max = GRID_N if orient == "H" else GRID_N - length + 1
                c_max = GRID_N - length + 1 if orient == "H" else GRID_N
                for r in range(r_max):
                    for c in range(c_max):
                        cells = (
                            [(r, c + i) for i in range(length)]
                            if orient == "H"
                            else [(r + i, c) for i in range(length)]
                        )
                        valid = True
                        hits_covered = 0
                        for cr, cc in cells:
                            if my_shots[cr][cc] == "miss" or (cr, cc) in sunk_cells:
                                valid = False
                                break
                            if (cr, cc) in unsunk_set:
                                hits_covered += 1
                        if not valid:
                            continue

                        if unsunk_hits:
                            if hits_covered == 0:
                                continue
                            weight = float(200 * (hits_covered * hits_covered))
                        else:
                            weight = 1.0

                        for cr, cc in cells:
                            if my_shots[cr][cc] is None:
                                heat[cr][cc] += weight

        if unsunk_hits:
            # Bonus for orthogonal neighbors (especially continuing collinear hits)
            for hr, hc in unsunk_hits:
                for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nr, nc = hr + dr, hc + dc
                    if 0 <= nr < GRID_N and 0 <= nc < GRID_N and my_shots[nr][nc] is None:
                        collinear = (hr - dr, hc - dc) in unsunk_set
                        heat[nr][nc] += 180.0 if collinear else 40.0
            candidates = unshot
        else:
            min_len = max(2, min(rem_lengths))
            parity_cells = [(r, c) for (r, c) in unshot if (r + c) % min_len == 0]
            if not parity_cells or max(heat[r][c] for r, c in parity_cells) <= 0:
                parity_cells = [(r, c) for (r, c) in unshot if (r + c) % 2 == 0]
            candidates = parity_cells if parity_cells and max(heat[r][c] for r, c in parity_cells) > 0 else unshot

        max_h = max(heat[r][c] for r, c in candidates)
        best_cells = [(r, c) for r, c in candidates if heat[r][c] >= max_h - 1e-9]
        pick = self._rng.choice(best_cells)
        return {"type": "fire", "r": pick[0], "c": pick[1]}

    def _grid_cell_at(self, pos: tuple[int, int], base_x: int) -> tuple[int, int] | None:
        mx, my = pos
        if not (base_x <= mx < base_x + self.GRID_PX and self.GRID_Y <= my < self.GRID_Y + self.GRID_PX):
            return None
        c = (mx - base_x) // self.CELL
        r = (my - self.GRID_Y) // self.CELL
        if 0 <= r < GRID_N and 0 <= c < GRID_N:
            return (int(r), int(c))
        return None

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=audio):
                return

        if self.phase == "setup":
            if self.btn_rotate.handle_event(event, audio=audio):
                return
            if self.btn_random.handle_event(event, audio=audio):
                return
            self.btn_ready.enabled = len(self._ships[self.local_player_id]) == len(FLEET_SPECS) and not self.ready[self.local_player_id]
            if self.btn_ready.handle_event(event, audio=audio):
                return

            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                self._toggle_orient()
                self.play_sfx("click")
                return
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                self._toggle_orient()
                self.play_sfx("click")
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_left = self._grid_cell_at(event.pos, self.LEFT_X)
            self._hover_right = self._grid_cell_at(event.pos, self.RIGHT_X)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.phase == "setup":
                for sid, rect in self._ship_btn_rects.items():
                    if rect.collidepoint(event.pos):
                        self.selected_ship = sid
                        self.play_sfx("click")
                        return
                cell = self._grid_cell_at(event.pos, self.LEFT_X)
                if cell is not None:
                    ok, _, _ = self._can_place_ship(self.local_player_id, self.selected_ship, cell[0], cell[1], self.place_orient)
                    if ok:
                        self.submit_action({
                            "type": "place_ship",
                            "ship": self.selected_ship,
                            "r": cell[0],
                            "c": cell[1],
                            "orient": self.place_orient,
                        })
                    else:
                        self.play_sfx("error")
                return

            if self.phase == "combat":
                cell = self._grid_cell_at(event.pos, self.RIGHT_X)
                if cell is None:
                    return
                if self.turn != self.local_player_id:
                    self.play_sfx("error")
                    return
                if self.shots[self.local_player_id][cell[0]][cell[1]] is not None:
                    self.play_sfx("error")
                    return
                self.submit_action({"type": "fire", "r": cell[0], "c": cell[1]})

    def update(self, dt: float) -> None:
        self._anim_t += dt
        self.particles.update(dt)
        self.shake.update(dt)

    def _draw_grid_frame(self, surface: pygame.Surface, base_x: int, title: str, accent_col, sx: int, sy: int) -> None:
        frame = pygame.Rect(base_x - 16 + sx, self.GRID_Y - 28 + sy, self.GRID_PX + 22, self.GRID_PX + 34)
        draw_panel(surface, frame, fill=DEEP_CABINET, border=CRT_SLATE, accent=accent_col)
        if self.app is not None:
            self.app.fonts.draw_text(surface, title, (base_x + self.GRID_PX // 2 + sx, self.GRID_Y - 20 + sy), size="xs", color=accent_col, bold=True, align="center")
            for i in range(GRID_N):
                self.app.fonts.draw_text(surface, COL_LABELS[i], (base_x + i * self.CELL + self.CELL // 2 + sx, self.GRID_Y - 7 + sy), size="xs", color=PARCHMENT, align="center")
                self.app.fonts.draw_text(surface, str(i + 1), (base_x - 8 + sx, self.GRID_Y + i * self.CELL + self.CELL // 2 + sy), size="xs", color=PARCHMENT, align="center")

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        sx, sy = self.shake.get_offset()
        pid = self.local_player_id
        opp = 1 - pid

        left_title = self.t("bs.my_fleet") if self.app else "MY FLEET"
        right_title = self.t("bs.radar") if self.app else "RADAR"
        self._draw_grid_frame(surface, self.LEFT_X, left_title, ELECTRIC_CYAN, sx, sy)
        self._draw_grid_frame(surface, self.RIGHT_X, right_title, ARCADE_MAGENTA, sx, sy)

        # Left Grid: My Fleet + enemy shots on me
        my_ship_cells = {cell: sid for sid, cells in self._ships[pid].items() for cell in cells}
        preview_cells: list[tuple[int, int]] = []
        preview_ok = False
        if self.phase == "setup" and self._hover_left is not None:
            ok, _, pcells = self._can_place_ship(pid, self.selected_ship, self._hover_left[0], self._hover_left[1], self.place_orient)
            preview_ok = ok
            if pcells is not None:
                preview_cells = pcells
            else:
                # Show partial out-of-bounds preview clipped to grid
                length = FLEET_LENGTHS[self.selected_ship]
                for i in range(length):
                    pr = self._hover_left[0] + (i if self.place_orient == "V" else 0)
                    pc = self._hover_left[1] + (i if self.place_orient == "H" else 0)
                    if 0 <= pr < GRID_N and 0 <= pc < GRID_N:
                        preview_cells.append((pr, pc))
        preview_set = set(preview_cells)

        for r in range(GRID_N):
            for c in range(GRID_N):
                cr = pygame.Rect(self.LEFT_X + c * self.CELL + sx, self.GRID_Y + r * self.CELL + sy, self.CELL, self.CELL)
                pygame.draw.rect(surface, dim_color(RETRO_ICE, 0.55), cr)
                pygame.draw.rect(surface, dim_color(ELECTRIC_CYAN, 0.45), cr, 1)

                if (r, c) in my_ship_cells:
                    pygame.draw.rect(surface, CRT_SLATE, cr.inflate(-2, -2))
                    pygame.draw.rect(surface, ELECTRIC_CYAN, cr.inflate(-2, -2), 1)

                if (r, c) in preview_set:
                    pcol = LASER_GREEN if preview_ok else DANGER_RED
                    pygame.draw.rect(surface, dim_color(pcol, 0.55), cr.inflate(-2, -2))
                    pygame.draw.rect(surface, pcol, cr.inflate(-2, -2), 2)

                shot = self.shots[opp][r][c]
                if shot == "hit":
                    pygame.draw.rect(surface, DANGER_RED, cr.inflate(-4, -4))
                    pygame.draw.line(surface, COIN_GOLD, (cr.left + 3, cr.top + 3), (cr.right - 4, cr.bottom - 4), 2)
                    pygame.draw.line(surface, COIN_GOLD, (cr.right - 4, cr.top + 3), (cr.left + 3, cr.bottom - 4), 2)
                elif shot == "miss":
                    pygame.draw.circle(surface, CRISP_WHITE, cr.center, 3, 1)

        # Right Grid: Enemy Radar (NEVER shows unsunk enemy ships!)
        sunk_enemy_cells = (
            {cell for sid, cells in self._ships[opp].items() if self._is_ship_sunk(opp, sid) for cell in cells}
            if self._ships[opp]
            else {(int(cell[0]), int(cell[1])) for item in self.enemy_sunk_ships_view for cell in item.get("cells", [])}
        )
        for r in range(GRID_N):
            for c in range(GRID_N):
                cr = pygame.Rect(self.RIGHT_X + c * self.CELL + sx, self.GRID_Y + r * self.CELL + sy, self.CELL, self.CELL)
                is_hov = self.phase == "combat" and self.turn == pid and self._hover_right == (r, c) and self.shots[pid][r][c] is None
                fill = dim_color(RETRO_ICE, 0.85 if is_hov else 0.45)
                pygame.draw.rect(surface, fill, cr)
                pygame.draw.rect(surface, dim_color(ELECTRIC_CYAN, 0.42), cr, 1)

                shot = self.shots[pid][r][c]
                if (r, c) in sunk_enemy_cells:
                    pygame.draw.rect(surface, dim_color(DANGER_RED, 0.5), cr.inflate(-2, -2))
                    pygame.draw.rect(surface, DANGER_RED, cr.inflate(-2, -2), 1)

                if shot == "hit":
                    pygame.draw.circle(surface, DANGER_RED, cr.center, 5)
                    pygame.draw.circle(surface, COIN_GOLD, cr.center, 2)
                elif shot == "miss":
                    pygame.draw.circle(surface, CRISP_WHITE, cr.center, 4, 1)
                elif is_hov:
                    pygame.draw.rect(surface, COIN_GOLD, cr.inflate(-2, -2), 1)
                    pygame.draw.line(surface, COIN_GOLD, (cr.centerx - 4, cr.centery), (cr.centerx + 4, cr.centery), 1)
                    pygame.draw.line(surface, COIN_GOLD, (cr.centerx, cr.centery - 4), (cr.centerx, cr.centery + 4), 1)

        # Center Panel & Bottom Fleet Bars
        if self.app is not None:
            t = self.app.i18n.t
            draw_panel(surface, self.panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=COIN_GOLD)

            if self.is_game_over():
                status = t("common.win") if self.winner == pid else t("common.lose")
                st_col = LASER_GREEN if self.winner == pid else DANGER_RED
            elif self.phase == "setup":
                status = t("bs.ready_wait") if self.ready[pid] else t("bs.setup_title")
                st_col = LASER_GREEN if self.ready[pid] else COIN_GOLD
            elif self.turn == pid:
                status, st_col = t("common.your_turn"), ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status, st_col = t("common.bot_thinking"), ARCADE_MAGENTA
            else:
                status, st_col = t("common.wait_turn"), ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (self.panel.centerx, self.panel.top + 22), size="md", color=st_col, bold=True, align="center")

            if self.phase == "setup":
                for sid, length in FLEET_SPECS:
                    brect = self._ship_btn_rects[sid]
                    placed = sid in self._ships[pid]
                    sel = sid == self.selected_ship
                    draw_panel(
                        surface,
                        brect,
                        fill=CRT_SLATE if sel else ARCADE_VOID,
                        border=COIN_GOLD if sel else (LASER_GREEN if placed else CRT_SLATE),
                        shadow=False,
                    )
                    sname = t(f"bs.ship_{sid}")
                    self.app.fonts.draw_text(surface, f"{sname} ({length})", (brect.left + 8, brect.centery), size="xs", color=CRISP_WHITE, bold=sel, align="midleft")
                    mark = "OK" if placed else "--"
                    self.app.fonts.draw_text(surface, mark, (brect.right - 8, brect.centery), size="xs", color=LASER_GREEN if placed else PARCHMENT, bold=placed, align="midright")

                self.btn_rotate.draw(surface, self.app.fonts, label_override=t("bs.rotate_h") if self.place_orient == "H" else t("bs.rotate_v"))
                self.btn_random.draw(surface, self.app.fonts, label_override=t("bs.random"))
                self.btn_ready.enabled = len(self._ships[pid]) == len(FLEET_SPECS) and not self.ready[pid]
                self.btn_ready.draw(surface, self.app.fonts, label_override=t("bs.ready"))
            else:
                # Combat / Game Over telemetry
                evt_box = pygame.Rect(self.panel.left + 12, self.panel.top + 50, self.panel.w - 24, 72)
                draw_panel(surface, evt_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
                if self.last_event:
                    res = self.last_event["result"]
                    coord_str = f"{COL_LABELS[self.last_event['c']]}{self.last_event['r'] + 1}"
                    who = t("common.you") if self.last_event["by"] == pid else (self.session.opponent_name() if self.session else "P2")
                    if res == "sunk":
                        msg = t("bs.evt_sunk", who=who, ship=t(f"bs.ship_{self.last_event['ship']}"))
                        ecol = DANGER_RED
                    elif res == "hit":
                        msg = t("bs.evt_hit", who=who, coord=coord_str)
                        ecol = NEON_ORANGE
                    else:
                        msg = t("bs.evt_miss", who=who, coord=coord_str)
                        ecol = CRISP_WHITE
                else:
                    msg = t("bs.fire_prompt")
                    ecol = ELECTRIC_CYAN

                lines = self.app.fonts.wrap_text(msg, evt_box.w - 14, size="xs")
                ly = evt_box.top + 16
                for line in lines[:3]:
                    self.app.fonts.draw_text(surface, line, (evt_box.centerx, ly), size="xs", color=ecol, bold=True, align="center")
                    ly += 16

                self.app.fonts.draw_text(
                    surface,
                    t("bs.shots_stat", me=self.shots_fired[pid], opp=self.shots_fired[opp]),
                    (self.panel.centerx, self.panel.top + 146),
                    size="xs",
                    color=PARCHMENT,
                    align="center",
                )

                # Fleet survival summary
                my_alive = sum(1 for sid, _ in FLEET_SPECS if sid in self._ships[pid] and not self._is_ship_sunk(pid, sid))
                if self._ships[opp]:
                    opp_alive = sum(1 for sid, _ in FLEET_SPECS if not self._is_ship_sunk(opp, sid))
                else:
                    opp_alive = len(self.enemy_remaining_lengths_view)

                self.app.fonts.draw_text(surface, t("bs.alive_stat", n=my_alive), (self.panel.centerx, self.panel.top + 178), size="sm", color=ELECTRIC_CYAN, bold=True, align="center")
                self.app.fonts.draw_text(surface, t("bs.enemy_alive_stat", n=opp_alive), (self.panel.centerx, self.panel.top + 200), size="sm", color=ARCADE_MAGENTA, bold=True, align="center")

                if self.is_game_over():
                    self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

            # Bottom left: My fleet status pips
            my_bar = pygame.Rect(12, 254, 190, 90)
            draw_panel(surface, my_bar, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
            for idx, (sid, length) in enumerate(FLEET_SPECS):
                sy_pos = my_bar.top + 10 + idx * 16
                sunk = sid in self._ships[pid] and self._is_ship_sunk(pid, sid)
                placed = sid in self._ships[pid]
                col = DANGER_RED if sunk else (ELECTRIC_CYAN if placed else CRT_SLATE)
                self.app.fonts.draw_text(surface, t(f"bs.ship_{sid}"), (my_bar.left + 8, sy_pos + 4), size="xs", color=col, align="midleft")
                for k in range(length):
                    pygame.draw.rect(surface, col, (my_bar.right - 14 - k * 10, sy_pos, 8, 8))

            # Bottom right: Enemy fleet status pips
            en_bar = pygame.Rect(434, 254, 194, 90)
            draw_panel(surface, en_bar, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
            sunk_ids = (
                {sid for sid, _ in FLEET_SPECS if self._ships[opp] and self._is_ship_sunk(opp, sid)}
                if self._ships[opp]
                else {item["id"] for item in self.enemy_sunk_ships_view}
            )
            for idx, (sid, length) in enumerate(FLEET_SPECS):
                sy_pos = en_bar.top + 10 + idx * 16
                sunk = sid in sunk_ids
                col = DANGER_RED if sunk else ARCADE_MAGENTA
                self.app.fonts.draw_text(surface, t(f"bs.ship_{sid}"), (en_bar.left + 8, sy_pos + 4), size="xs", color=col, align="midleft")
                for k in range(length):
                    if sunk:
                        pygame.draw.rect(surface, DANGER_RED, (en_bar.right - 14 - k * 10, sy_pos, 8, 8))
                    else:
                        pygame.draw.rect(surface, ARCADE_MAGENTA, (en_bar.right - 14 - k * 10, sy_pos, 8, 8), 1)

        self.particles.draw(surface)
