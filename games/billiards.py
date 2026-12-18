"""8-Ball Pool (Bida) — Top-down 2D Physics Billiards for Xochipilli."""

from __future__ import annotations

import math
import random
from typing import Any

import pygame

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
    NEON_ORANGE,
    NEON_PURPLE,
    RETRO_FELT,
    RETRO_WOOD,
    RGB,
    dim_color,
    lerp_color,
)
from core.physics_engine import CollisionEvent, Physics2DEngine, RigidBody2D
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel


def _ball_color(bid: int) -> RGB:
    maroon = lerp_color(DANGER_RED, RETRO_WOOD, 0.45)
    base = {
        1: COIN_GOLD,
        2: ELECTRIC_CYAN,
        3: DANGER_RED,
        4: NEON_PURPLE,
        5: NEON_ORANGE,
        6: LASER_GREEN,
        7: maroon,
        8: INK_BLACK,
    }
    if bid == 0:
        return CRISP_WHITE
    if bid <= 8:
        return base[bid]
    return base[bid - 8]


class BilliardsGame(BaseGame):
    """2:1 Top-down 8-Ball Pool with Ghost-Ball aiming, Spin, Ball-in-Hand, and Smart Bot."""

    TABLE_LEFT = 100.0
    TABLE_TOP = 78.0
    TABLE_RIGHT = 540.0
    TABLE_BOTTOM = 298.0
    TABLE_CX = 320.0
    TABLE_CY = 188.0

    HEAD_SPOT_X = 210.0
    HEAD_SPOT_Y = 188.0
    FOOT_SPOT_X = 420.0
    FOOT_SPOT_Y = 188.0

    BALL_R = 6.5
    BALL_FRICTION = 56.0
    MIN_SHOT_SPEED = 95.0
    MAX_SHOT_SPEED = 470.0

    POCKETS: tuple[tuple[float, float, float], ...] = (
        (100.0, 78.0, 14.5),   # 0: Top-Left
        (320.0, 75.0, 13.5),   # 1: Top-Mid
        (540.0, 78.0, 14.5),   # 2: Top-Right
        (100.0, 298.0, 14.5),  # 3: Bot-Left
        (320.0, 301.0, 13.5),  # 4: Bot-Mid
        (540.0, 298.0, 14.5),  # 5: Bot-Right
    )

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self.physics = Physics2DEngine(fixed_dt=1.0 / 360.0, max_dt=0.05, stop_threshold=3.5)
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self._rng = random.Random()
        self._table_surf: pygame.Surface | None = None

        self.turn = 0
        self.phase = "aiming"  # "aiming" | "simulating" | "game_over"
        self.winner: int | None = None

        self.is_break_shot = True
        self.player_groups: dict[int, str | None] = {0: None, 1: None}
        self.ball_in_hand = False
        self.called_pocket: int | None = None
        self.status_key = ""

        # Aim / shot state
        self.aim_angle = 0.0
        self.aim_power = 0.65
        self.aim_spin = 0  # -1 Draw, 0 Center, +1 Follow
        self.charging = False
        self.charge_dir = 1
        self.drag_aiming = False
        self.hover_cue_pos: tuple[float, float] = (self.HEAD_SPOT_X, self.HEAD_SPOT_Y)

        # Per-shot tracking
        self._shot_shooting_eight = False
        self._shot_first_hit: int | None = None
        self._shot_pocketed: list[tuple[int, int]] = []
        self._shot_spin_applied = False
        self._pre_impact_cue_dir: tuple[float, float] = (1.0, 0.0)
        self._sim_timer = 0.0

        # Networking
        self._sync_timer = 0.0
        self._aim_sync_timer = 0.0
        self._fx_seq = 0
        self._last_fx = ""
        self._last_fx_x = 0.0
        self._last_fx_y = 0.0
        self._client_fx_seq = 0

        # Bottom UI controls
        self.btn_spin_draw = pygame.Rect(100, 326, 72, 22)
        self.btn_spin_center = pygame.Rect(176, 326, 72, 22)
        self.btn_spin_follow = pygame.Rect(252, 326, 72, 22)
        self.power_bar_rect = pygame.Rect(336, 329, 130, 16)

        self.reset()

    def _build_walls(self) -> None:
        self.physics.clear_walls()
        L, T, R, B = self.TABLE_LEFT, self.TABLE_TOP, self.TABLE_RIGHT, self.TABLE_BOTTOM
        MX = self.TABLE_CX
        cg = 16.0
        sg = 14.0
        rest = 0.86

        # 6 cushion rails
        self.physics.add_wall(L + cg, T, MX - sg, T, restitution=rest, wall_id="top_l")
        self.physics.add_wall(MX + sg, T, R - cg, T, restitution=rest, wall_id="top_r")
        self.physics.add_wall(L + cg, B, MX - sg, B, restitution=rest, wall_id="bot_l")
        self.physics.add_wall(MX + sg, B, R - cg, B, restitution=rest, wall_id="bot_r")
        self.physics.add_wall(L, T + cg, L, B - cg, restitution=rest, wall_id="left")
        self.physics.add_wall(R, T + cg, R, B - cg, restitution=rest, wall_id="right")

        # Pocket jaw cheeks (guide balls cleanly into pockets)
        self.physics.add_wall(L + cg, T, L + 10.0, T - 8.0, restitution=rest, wall_id="jaw_tl1")
        self.physics.add_wall(L, T + cg, L - 8.0, T + 10.0, restitution=rest, wall_id="jaw_tl2")
        self.physics.add_wall(R - cg, T, R - 10.0, T - 8.0, restitution=rest, wall_id="jaw_tr1")
        self.physics.add_wall(R, T + cg, R + 8.0, T + 10.0, restitution=rest, wall_id="jaw_tr2")

        self.physics.add_wall(L + cg, B, L + 10.0, B + 8.0, restitution=rest, wall_id="jaw_bl1")
        self.physics.add_wall(L, B - cg, L - 8.0, B - 10.0, restitution=rest, wall_id="jaw_bl2")
        self.physics.add_wall(R - cg, B, R - 10.0, B + 8.0, restitution=rest, wall_id="jaw_br1")
        self.physics.add_wall(R, B - cg, R + 8.0, B - 10.0, restitution=rest, wall_id="jaw_br2")

        self.physics.add_wall(MX - sg, T, MX - 10.0, T - 8.0, restitution=rest, wall_id="jaw_tm1")
        self.physics.add_wall(MX + sg, T, MX + 10.0, T - 8.0, restitution=rest, wall_id="jaw_tm2")
        self.physics.add_wall(MX - sg, B, MX - 10.0, B + 8.0, restitution=rest, wall_id="jaw_bm1")
        self.physics.add_wall(MX + sg, B, MX + 10.0, B + 8.0, restitution=rest, wall_id="jaw_bm2")

        # Outer safety containment backstop
        self.physics.add_rect_walls(L - 14.0, T - 14.0, R + 14.0, B + 14.0, restitution=0.75, prefix="safety")

    def _spawn_rack(self) -> None:
        self.physics.clear_bodies()
        cue = RigidBody2D(
            body_id=0,
            x=self.HEAD_SPOT_X,
            y=self.HEAD_SPOT_Y,
            radius=self.BALL_R,
            mass=1.0,
            restitution=0.94,
            friction=self.BALL_FRICTION,
            metadata={"num": 0},
        )
        self.physics.add_body(cue)

        # Standard 15-ball rack: Ball 1 at apex, Ball 8 at center (col=2, row=1),
        # bottom/top rear corners always 1 Solid (6) and 1 Stripe (15).
        rack_order = [
            1,
            9, 2,
            3, 8, 10,
            11, 4, 12, 5,
            6, 13, 7, 14, 15,
        ]
        dx = self.BALL_R * math.sqrt(3.0) + 0.35
        dy = self.BALL_R * 2.0 + 0.35

        idx = 0
        for col in range(5):
            cx = self.FOOT_SPOT_X + col * dx
            start_y = self.FOOT_SPOT_Y - (col * dy) * 0.5
            for row in range(col + 1):
                bid = rack_order[idx]
                idx += 1
                cy = start_y + row * dy
                self.physics.add_body(
                    RigidBody2D(
                        body_id=bid,
                        x=cx,
                        y=cy,
                        radius=self.BALL_R,
                        mass=1.0,
                        restitution=0.94,
                        friction=self.BALL_FRICTION,
                        metadata={"num": bid},
                    )
                )

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.physics.clear()
        self.particles.clear()
        self._build_walls()
        self._spawn_rack()

        self.turn = 0
        self.phase = "aiming"
        self.winner = None
        self.is_break_shot = True
        self.player_groups = {0: None, 1: None}
        self.ball_in_hand = False
        self.called_pocket = None
        self.status_key = "pool.break_now"

        self.aim_angle = 0.0
        self.aim_power = 0.72
        self.aim_spin = 0
        self.charging = False
        self.charge_dir = 1
        self.drag_aiming = False
        self.hover_cue_pos = (self.HEAD_SPOT_X, self.HEAD_SPOT_Y)

        self._shot_shooting_eight = False
        self._shot_first_hit = None
        self._shot_pocketed = []
        self._shot_spin_applied = False
        self._sim_timer = 0.0
        self._fx_seq = 0
        self._client_fx_seq = 0
        self._dirty_sync = True

    @staticmethod
    def group_of(ball_id: int) -> str | None:
        if 1 <= ball_id <= 7:
            return "solid"
        if 9 <= ball_id <= 15:
            return "stripe"
        return None

    def remaining_group_balls(self, group: str) -> list[int]:
        out: list[int] = []
        for b in self.physics.bodies:
            if not b.active:
                continue
            bid = int(b.body_id)
            if self.group_of(bid) == group:
                out.append(bid)
        return sorted(out)

    def is_shooting_eight(self, player_id: int) -> bool:
        grp = self.player_groups.get(player_id)
        return grp is not None and len(self.remaining_group_balls(grp)) == 0

    def legal_target_ids(self, player_id: int) -> list[int]:
        grp = self.player_groups.get(player_id)
        if grp is None:
            return [int(b.body_id) for b in self.physics.bodies if b.active and 1 <= int(b.body_id) <= 15 and int(b.body_id) != 8]
        rem = self.remaining_group_balls(grp)
        if rem:
            return rem
        eight = self.physics.get_body(8)
        return [8] if (eight is not None and eight.active) else []

    def is_valid_cue_pos(self, x: float, y: float) -> bool:
        margin = self.BALL_R + 1.5
        if not (self.TABLE_LEFT + margin <= x <= self.TABLE_RIGHT - margin):
            return False
        if not (self.TABLE_TOP + margin <= y <= self.TABLE_BOTTOM - margin):
            return False
        min_d = self.BALL_R * 2.0 + 1.0
        for b in self.physics.bodies:
            if not b.active or int(b.body_id) == 0:
                continue
            if math.hypot(b.x - x, b.y - y) < min_d:
                return False
        return True

    def _find_safe_cue_pos(self, pref_x: float, pref_y: float) -> tuple[float, float]:
        if self.is_valid_cue_pos(pref_x, pref_y):
            return pref_x, pref_y
        for r in range(8, 120, 8):
            for k in range(12):
                ang = (k / 12.0) * math.tau
                tx = pref_x + math.cos(ang) * r
                ty = pref_y + math.sin(ang) * r
                if self.is_valid_cue_pos(tx, ty):
                    return tx, ty
        return self.HEAD_SPOT_X, self.HEAD_SPOT_Y

    def _emit_fx(self, kind: str, x: float, y: float) -> None:
        self._fx_seq += 1
        self._last_fx = kind
        self._last_fx_x = x
        self._last_fx_y = y

    def _is_local_turn(self) -> bool:
        if self.session is not None and self.session.mode == "offline":
            return self.turn == 0
        return self.turn == self.local_player_id

    def handle_escape(self) -> bool:
        if self.charging or self.drag_aiming:
            self.charging = False
            self.drag_aiming = False
            return True
        return False

    def _launch_shot(self, angle: float, power: float, spin: int, called_pocket: int | None = None) -> None:
        cue = self.physics.get_body(0)
        if cue is None:
            return
        if not cue.active:
            cx, cy = self._find_safe_cue_pos(self.HEAD_SPOT_X, self.HEAD_SPOT_Y)
            cue.x, cue.y = cx, cy
            cue.active = True

        pwr = max(0.05, min(1.0, float(power)))
        spd = self.MIN_SHOT_SPEED + pwr * (self.MAX_SHOT_SPEED - self.MIN_SHOT_SPEED)
        spn = -1 if spin < 0 else (1 if spin > 0 else 0)

        self.aim_angle = float(angle)
        self.aim_power = pwr
        self.aim_spin = spn
        if called_pocket is not None and 0 <= int(called_pocket) < len(self.POCKETS):
            self.called_pocket = int(called_pocket)

        ux = math.cos(self.aim_angle)
        uy = math.sin(self.aim_angle)
        cue.vx = ux * spd
        cue.vy = uy * spd

        self._shot_shooting_eight = self.is_shooting_eight(self.turn)
        self._shot_first_hit = None
        self._shot_pocketed = []
        self._shot_spin_applied = False
        self._pre_impact_cue_dir = (ux, uy)
        self._sim_timer = 0.0
        self.ball_in_hand = False
        self.charging = False
        self.drag_aiming = False
        self.phase = "simulating"
        self.status_key = ""
        self.play_sfx("cue_shot")
        self._emit_fx("cue_shot", cue.x, cue.y)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        atype = action.get("type")
        if self.phase != "aiming":
            return False, "wrong_phase"
        if player_id != self.turn:
            return False, "not_your_turn"

        if atype == "place_cue":
            if not self.ball_in_hand:
                return False, "no_ball_in_hand"
            x = float(action.get("x", self.HEAD_SPOT_X))
            y = float(action.get("y", self.HEAD_SPOT_Y))
            if not self.is_valid_cue_pos(x, y):
                return False, "invalid_cue_pos"
            cue = self.physics.get_body(0)
            if cue is not None:
                cue.x = x
                cue.y = y
                cue.vx = 0.0
                cue.vy = 0.0
                cue.active = True
            self.ball_in_hand = False
            self.play_sfx("place")
            self._dirty_sync = True
            return True, ""

        if atype == "call_pocket":
            pi = int(action.get("pocket", -1))
            if not (0 <= pi < len(self.POCKETS)):
                return False, "invalid_pocket"
            self.called_pocket = pi
            self.play_sfx("click")
            self._dirty_sync = True
            return True, ""

        if atype == "aim":
            self.aim_angle = float(action.get("angle", self.aim_angle))
            if "spin" in action:
                s = int(action["spin"])
                self.aim_spin = -1 if s < 0 else (1 if s > 0 else 0)
            return True, ""

        if atype == "shoot":
            if self.ball_in_hand:
                # Allow direct shoot only if cue ball is already validly placed
                cue = self.physics.get_body(0)
                if cue is None or not cue.active or not self.is_valid_cue_pos(cue.x, cue.y):
                    return False, "must_place_cue"
                self.ball_in_hand = False
            angle = float(action.get("angle", self.aim_angle))
            power = float(action.get("power", self.aim_power))
            spin = int(action.get("spin", self.aim_spin))
            cp = action.get("called_pocket", self.called_pocket)
            self._launch_shot(angle, power, spin, cp)
            return True, ""

        return False, "unknown_action"

    def _on_physics_step(self, events: list[CollisionEvent]) -> None:
        for ev in events:
            if ev.kind == "body" and ev.body_b is not None:
                a_id = int(ev.body_a.body_id)
                b_id = int(ev.body_b.body_id)
                if 0 in (a_id, b_id):
                    other_id = b_id if a_id == 0 else a_id
                    if self._shot_first_hit is None:
                        self._shot_first_hit = other_id
                        if self.aim_spin != 0 and not self._shot_spin_applied:
                            self._shot_spin_applied = True
                            cue = self.physics.get_body(0)
                            if cue is not None and cue.active:
                                ux, uy = self._pre_impact_cue_dir
                                boost = self.aim_spin * 0.42 * ev.impact_speed
                                cue.vx += ux * boost
                                cue.vy += uy * boost
                if ev.impact_speed >= 10.0:
                    self.play_impact_sfx("clack", ev.impact_speed, max_speed=420.0)
                    self._emit_fx("clack", ev.x, ev.y)
                    if ev.impact_speed >= 260.0:
                        self.shake.trigger(2, 0.08)
            elif ev.kind == "wall" and ev.impact_speed >= 15.0:
                self.play_impact_sfx("cushion", ev.impact_speed, max_speed=420.0)

        # Pocket checks
        for b in self.physics.bodies:
            if not b.active:
                continue
            for p_idx, (px, py, pr) in enumerate(self.POCKETS):
                if math.hypot(b.x - px, b.y - py) <= pr:
                    b.active = False
                    b.vx = 0.0
                    b.vy = 0.0
                    bid = int(b.body_id)
                    self._shot_pocketed.append((bid, p_idx))
                    self.play_sfx("pocket")
                    self.particles.emit_burst(
                        px,
                        py,
                        colors=[COIN_GOLD, _ball_color(bid), CRISP_WHITE],
                        count=12,
                        speed=80.0,
                        life=0.35,
                        size=2,
                    )
                    self._emit_fx("pocket", px, py)
                    break

    def _resolve_shot(self) -> None:
        shooter = self.turn
        opp = 1 - shooter
        pocketed_ids = [bid for bid, _ in self._shot_pocketed]
        cue_scratched = 0 in pocketed_ids
        eight_pocket = next((pi for bid, pi in self._shot_pocketed if bid == 8), None)
        eight_pocketed = eight_pocket is not None

        # Determine Foul
        foul = False
        foul_reason = ""
        my_grp = self.player_groups.get(shooter)

        if cue_scratched:
            foul = True
            foul_reason = "pool.foul_scratch"
        elif self._shot_first_hit is None:
            foul = True
            foul_reason = "pool.foul_no_hit"
        elif self._shot_shooting_eight:
            if self._shot_first_hit != 8:
                foul = True
                foul_reason = "pool.foul_wrong_ball"
        elif my_grp is not None:
            if self.group_of(self._shot_first_hit) != my_grp:
                foul = True
                foul_reason = "pool.foul_wrong_ball"
        elif not self.is_break_shot and self._shot_first_hit == 8:
            foul = True
            foul_reason = "pool.foul_wrong_ball"

        # 8-Ball Win / Loss check
        if eight_pocketed:
            if (not self._shot_shooting_eight) or foul:
                self.winner = opp
                self.phase = "game_over"
                self.status_key = "pool.lose_early_8" if not self._shot_shooting_eight else "pool.lose_foul_8"
            elif self.called_pocket is not None and eight_pocket != self.called_pocket:
                self.winner = opp
                self.phase = "game_over"
                self.status_key = "pool.lose_wrong_pocket"
            else:
                self.winner = shooter
                self.phase = "game_over"
                self.status_key = "pool.win_8"

            if self.winner == self.local_player_id:
                self.play_sfx("win")
            else:
                self.play_sfx("lose")
            self._dirty_sync = True
            return

        # Open Table group assignment (after break shot, on a clean shot)
        if not foul and not self.is_break_shot and self.player_groups[0] is None:
            obj_pocketed = [bid for bid in pocketed_ids if bid not in (0, 8)]
            if obj_pocketed:
                first_grp = self.group_of(obj_pocketed[0])
                if first_grp in ("solid", "stripe"):
                    self.player_groups[shooter] = first_grp
                    self.player_groups[opp] = "stripe" if first_grp == "solid" else "solid"

        # Restore cue ball if scratched
        if cue_scratched:
            cue = self.physics.get_body(0)
            if cue is not None:
                cx, cy = self._find_safe_cue_pos(self.HEAD_SPOT_X, self.HEAD_SPOT_Y)
                cue.x, cue.y = cx, cy
                cue.vx, cue.vy = 0.0, 0.0
                cue.active = True

        # Turn / Ball-in-Hand resolution
        if foul:
            self.turn = opp
            self.ball_in_hand = True
            self.status_key = foul_reason
            self.play_sfx("miss")
        else:
            if self.is_break_shot:
                scored = any(bid in range(1, 16) for bid in pocketed_ids)
            elif self.player_groups[shooter] is None:
                scored = any(bid not in (0, 8) for bid in pocketed_ids)
            else:
                grp = self.player_groups[shooter]
                scored = any(self.group_of(bid) == grp for bid in pocketed_ids)

            if scored:
                self.turn = shooter
                self.status_key = "pool.keep_turn"
            else:
                self.turn = opp
                self.status_key = ""

        self.is_break_shot = False
        self.called_pocket = None
        self.phase = "aiming"
        self._dirty_sync = True

    def step_simulation(self, dt: float) -> None:
        if self.phase != "simulating":
            return
        self._sim_timer += dt
        self.physics.update(dt, on_step=self._on_physics_step)
        if self.physics.all_stopped() or self._sim_timer >= 14.0:
            for b in self.physics.bodies:
                b.vx = 0.0
                b.vy = 0.0
            self._resolve_shot()

    def simulate_to_rest(self, max_seconds: float = 14.0) -> None:
        """Deterministic fixed-step helper for unit tests."""
        steps = int(max_seconds / self.physics.fixed_dt)
        for _ in range(steps):
            if self.phase != "simulating":
                break
            self._sim_timer += self.physics.fixed_dt
            self.physics.step_fixed(1, on_step=self._on_physics_step)
            if self.physics.all_stopped():
                self._resolve_shot()
                break

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "turn": self.turn,
            "phase": self.phase,
            "winner": self.winner,
            "is_break_shot": self.is_break_shot,
            "player_groups": {str(k): v for k, v in self.player_groups.items()},
            "ball_in_hand": self.ball_in_hand,
            "called_pocket": self.called_pocket,
            "status_key": self.status_key,
            "aim_angle": round(self.aim_angle, 4),
            "aim_spin": self.aim_spin,
            "balls": [
                {
                    "id": int(b.body_id),
                    "x": round(b.x, 3),
                    "y": round(b.y, 3),
                    "vx": round(b.vx, 3),
                    "vy": round(b.vy, 3),
                    "active": b.active,
                }
                for b in self.physics.bodies
            ],
            "fx_seq": self._fx_seq,
            "last_fx": self._last_fx,
            "fx_x": round(self._last_fx_x, 1),
            "fx_y": round(self._last_fx_y, 1),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.turn = int(state.get("turn", self.turn))
        self.phase = str(state.get("phase", self.phase))
        self.winner = state.get("winner")
        self.is_break_shot = bool(state.get("is_break_shot", self.is_break_shot))
        pg = state.get("player_groups", {})
        self.player_groups = {0: pg.get("0"), 1: pg.get("1")}
        self.ball_in_hand = bool(state.get("ball_in_hand", False))
        self.called_pocket = state.get("called_pocket")
        self.status_key = str(state.get("status_key", ""))
        if self.phase != "aiming" or not self._is_local_turn():
            self.aim_angle = float(state.get("aim_angle", self.aim_angle))
            self.aim_spin = int(state.get("aim_spin", self.aim_spin))

        by_id = {int(b.body_id): b for b in self.physics.bodies}
        for bd in state.get("balls", []):
            bid = int(bd["id"])
            body = by_id.get(bid)
            if body is not None:
                body.x = float(bd["x"])
                body.y = float(bd["y"])
                body.vx = float(bd["vx"])
                body.vy = float(bd["vy"])
                body.active = bool(bd["active"])

        fx_seq = int(state.get("fx_seq", 0))
        if fx_seq > self._client_fx_seq:
            self._client_fx_seq = fx_seq
            fx = str(state.get("last_fx", ""))
            fx_x = float(state.get("fx_x", self.TABLE_CX))
            fx_y = float(state.get("fx_y", self.TABLE_CY))
            if fx == "cue_shot":
                self.play_sfx("cue_shot")
            elif fx == "clack":
                self.play_impact_sfx("clack", 240.0, max_speed=420.0)
            elif fx == "pocket":
                self.play_sfx("pocket")
                self.particles.emit_burst(fx_x, fx_y, colors=[COIN_GOLD, CRISP_WHITE], count=10, speed=75.0, life=0.35)

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "aiming":
            return self.turn
        return None

    def _best_hard_shot(self, player_id: int, cue_x: float, cue_y: float) -> tuple[float, float, int | None, float] | None:
        """Evaluate all (legal_target, pocket) Ghost-Ball shots; return (angle, power, pocket_idx, score)."""
        targets = self.legal_target_ids(player_id)
        if not targets:
            return None

        best: tuple[float, float, int | None, float] | None = None
        best_score = -1e9
        margin = self.BALL_R + 1.5

        for tid in targets:
            tb = self.physics.get_body(tid)
            if tb is None or not tb.active:
                continue
            for p_idx, (px, py, _) in enumerate(self.POCKETS):
                pt_dx = px - tb.x
                pt_dy = py - tb.y
                pt_dist = math.hypot(pt_dx, pt_dy)
                if pt_dist <= 1e-6:
                    continue
                ux = pt_dx / pt_dist
                uy = pt_dy / pt_dist

                # Ghost ball center at impact
                gx = tb.x - ux * (2.0 * self.BALL_R)
                gy = tb.y - uy * (2.0 * self.BALL_R)
                if not (self.TABLE_LEFT + margin <= gx <= self.TABLE_RIGHT - margin):
                    continue
                if not (self.TABLE_TOP + margin <= gy <= self.TABLE_BOTTOM - margin):
                    continue

                cg_dx = gx - cue_x
                cg_dy = gy - cue_y
                cg_dist = math.hypot(cg_dx, cg_dy)
                if cg_dist <= 1e-6:
                    continue
                cg_ux = cg_dx / cg_dist
                cg_uy = cg_dy / cg_dist

                cos_cut = cg_ux * ux + cg_uy * uy
                if cos_cut < 0.28:
                    continue

                # Check unobstructed path Cue -> Ghost (must hit target first)
                hit1 = self.physics.circle_cast(
                    cue_x, cue_y, cg_ux, cg_uy, self.BALL_R, max_dist=cg_dist + 6.0, ignore_ids={0}
                )
                if hit1 is None or hit1.hit_type != "body" or hit1.body is not tb:
                    continue

                # Check unobstructed path Target -> Pocket
                hit2 = self.physics.circle_cast(
                    tb.x, tb.y, ux, uy, self.BALL_R, max_dist=max(1.0, pt_dist - 10.0), ignore_ids={0, tid}
                )
                if hit2 is not None and hit2.hit_type == "body":
                    continue

                score = cos_cut * 120.0 - (cg_dist + pt_dist) * 0.14
                if score > best_score:
                    best_score = score
                    ang = math.atan2(cg_dy, cg_dx)
                    pwr = max(0.32, min(0.90, 0.28 + (cg_dist + pt_dist) / 880.0 / max(0.45, cos_cut)))
                    best = (ang, pwr, p_idx, score)

        return best

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase != "aiming" or player_id != self.turn:
            return None

        # Ball-in-Hand placement first
        if self.ball_in_hand:
            if difficulty == "hard":
                targets = self.legal_target_ids(player_id)
                best_pos: tuple[float, float] | None = None
                best_dist = 1e9
                for tid in targets:
                    tb = self.physics.get_body(tid)
                    if tb is None or not tb.active:
                        continue
                    for px, py, _ in self.POCKETS:
                        pt_dx = px - tb.x
                        pt_dy = py - tb.y
                        pt_d = math.hypot(pt_dx, pt_dy)
                        if pt_d <= 1e-6:
                            continue
                        ux, uy = pt_dx / pt_d, pt_dy / pt_d
                        hit_t = self.physics.circle_cast(
                            tb.x, tb.y, ux, uy, self.BALL_R, max_dist=max(1.0, pt_d - 10.0), ignore_ids={0, tid}
                        )
                        if hit_t is not None and hit_t.hit_type == "body":
                            continue
                        for d_cue in (42.0, 65.0, 28.0):
                            cx = tb.x - ux * (2.0 * self.BALL_R + d_cue)
                            cy = tb.y - uy * (2.0 * self.BALL_R + d_cue)
                            if self.is_valid_cue_pos(cx, cy):
                                h1 = self.physics.circle_cast(cx, cy, ux, uy, self.BALL_R, max_dist=d_cue + 10.0, ignore_ids={0})
                                if h1 is not None and h1.hit_type == "body" and h1.body is tb:
                                    if pt_d < best_dist:
                                        best_dist = pt_d
                                        best_pos = (cx, cy)
                if best_pos is not None:
                    return {"type": "place_cue", "x": best_pos[0], "y": best_pos[1]}

            cx, cy = self._find_safe_cue_pos(self.HEAD_SPOT_X, self.HEAD_SPOT_Y)
            return {"type": "place_cue", "x": cx, "y": cy}

        cue = self.physics.get_body(0)
        if cue is None or not cue.active:
            return None

        if self.is_break_shot:
            ang = self._rng.uniform(-0.02, 0.02) if difficulty == "easy" else 0.0
            return {"type": "shoot", "angle": ang, "power": 0.94, "spin": 0}

        if difficulty == "hard":
            best = self._best_hard_shot(player_id, cue.x, cue.y)
            if best is not None:
                ang, pwr, p_idx, _ = best
                cp = p_idx if self.is_shooting_eight(player_id) else None
                return {"type": "shoot", "angle": ang, "power": pwr, "spin": 0, "called_pocket": cp}

        # Fallback (Easy Bot or Hard safety contact)
        targets = self.legal_target_ids(player_id)
        self._rng.shuffle(targets)
        for tid in targets:
            tb = self.physics.get_body(tid)
            if tb is None or not tb.active:
                continue
            dx = tb.x - cue.x
            dy = tb.y - cue.y
            ang = math.atan2(dy, dx)
            if difficulty == "easy":
                ang += self._rng.uniform(-0.08, 0.08)
                pwr = self._rng.uniform(0.45, 0.78)
                return {"type": "shoot", "angle": ang, "power": pwr, "spin": 0}
            hit = self.physics.circle_cast(cue.x, cue.y, dx, dy, self.BALL_R, max_dist=500.0, ignore_ids={0})
            if hit is not None and hit.hit_type == "body" and hit.body is tb:
                return {"type": "shoot", "angle": ang, "power": 0.45, "spin": 0}

        if targets:
            tb = self.physics.get_body(targets[0])
            if tb is not None:
                return {"type": "shoot", "angle": math.atan2(tb.y - cue.y, tb.x - cue.x), "power": 0.55, "spin": 0}
        return {"type": "shoot", "angle": 0.0, "power": 0.5, "spin": 0}

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.phase == "game_over" and self.winner == 0:
            rem = sum(1 for b in self.physics.bodies if b.active and 1 <= int(b.body_id) <= 15)
            score = max(1, 15 - rem)
            return (score, "8BALL")
        return None

    def _aim_toward(self, mx: float, my: float) -> None:
        cue = self.physics.get_body(0)
        if cue is None:
            return
        dx = mx - cue.x
        dy = my - cue.y
        if math.hypot(dx, dy) > 3.0:
            self.aim_angle = math.atan2(dy, dx)

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.phase != "aiming" or not self._is_local_turn():
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self.aim_spin = -1
                self.play_sfx("click")
            elif event.key == pygame.K_2:
                self.aim_spin = 0
                self.play_sfx("click")
            elif event.key == pygame.K_3:
                self.aim_spin = 1
                self.play_sfx("click")
            elif event.key == pygame.K_LEFT:
                self.aim_angle -= 0.03
            elif event.key == pygame.K_RIGHT:
                self.aim_angle += 0.03
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN) and not self.ball_in_hand and not self.charging:
                self.charging = True
                self.aim_power = 0.25
                self.charge_dir = 1
            return

        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN) and self.charging:
                self.charging = False
                self.submit_action({
                    "type": "shoot",
                    "angle": self.aim_angle,
                    "power": self.aim_power,
                    "spin": self.aim_spin,
                    "called_pocket": self.called_pocket,
                })
            return

        if event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            if self.ball_in_hand:
                margin = self.BALL_R + 1.5
                cx = max(self.TABLE_LEFT + margin, min(self.TABLE_RIGHT - margin, float(mx)))
                cy = max(self.TABLE_TOP + margin, min(self.TABLE_BOTTOM - margin, float(my)))
                self.hover_cue_pos = (cx, cy)
            elif self.drag_aiming:
                cue = self.physics.get_body(0)
                if cue is not None:
                    dx = cue.x - mx
                    dy = cue.y - my
                    pull = math.hypot(dx, dy)
                    if pull > 8.0:
                        self.aim_angle = math.atan2(dy, dx)
                        self.aim_power = max(0.10, min(1.0, pull / 75.0))
            elif not self.charging:
                if self.TABLE_TOP - 18 <= my <= self.TABLE_BOTTOM + 18:
                    self._aim_toward(mx, my)
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:
                self.handle_escape()
                return
            if event.button == 1:
                if self.btn_spin_draw.collidepoint(event.pos):
                    self.aim_spin = -1
                    self.play_sfx("click")
                    return
                if self.btn_spin_center.collidepoint(event.pos):
                    self.aim_spin = 0
                    self.play_sfx("click")
                    return
                if self.btn_spin_follow.collidepoint(event.pos):
                    self.aim_spin = 1
                    self.play_sfx("click")
                    return

                if self.ball_in_hand:
                    cx, cy = self.hover_cue_pos
                    if self.is_valid_cue_pos(cx, cy):
                        self.submit_action({"type": "place_cue", "x": cx, "y": cy})
                    else:
                        self.play_sfx("error")
                    return

                # Optional pocket calling when shooting for 8-ball
                if self.is_shooting_eight(self.turn):
                    for p_idx, (px, py, pr) in enumerate(self.POCKETS):
                        if math.hypot(event.pos[0] - px, event.pos[1] - py) <= pr + 4.0:
                            self.submit_action({"type": "call_pocket", "pocket": p_idx})
                            return

                if self.TABLE_TOP - 20 <= event.pos[1] <= self.TABLE_BOTTOM + 20:
                    cue = self.physics.get_body(0)
                    if cue is not None and math.hypot(event.pos[0] - cue.x, event.pos[1] - cue.y) <= 20.0:
                        self.drag_aiming = True
                    else:
                        self._aim_toward(*event.pos)
                        self.charging = True
                        self.aim_power = 0.20
                        self.charge_dir = 1
            return

        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.drag_aiming:
                self.drag_aiming = False
                if self.aim_power >= 0.08:
                    self.submit_action({
                        "type": "shoot",
                        "angle": self.aim_angle,
                        "power": self.aim_power,
                        "spin": self.aim_spin,
                        "called_pocket": self.called_pocket,
                    })
            elif self.charging:
                self.charging = False
                self.submit_action({
                    "type": "shoot",
                    "angle": self.aim_angle,
                    "power": self.aim_power,
                    "spin": self.aim_spin,
                    "called_pocket": self.called_pocket,
                })

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)

        if self.phase == "aiming" and self.charging and self._is_local_turn():
            self.aim_power += self.charge_dir * dt * 1.2
            if self.aim_power >= 1.0:
                self.aim_power = 1.0
                self.charge_dir = -1
            elif self.aim_power <= 0.15:
                self.aim_power = 0.15
                self.charge_dir = 1

        if not self.is_authoritative:
            return

        if self.phase == "simulating":
            self.step_simulation(dt)
            self._sync_timer += dt
            if self._sync_timer >= 1.0 / 30.0:
                self._sync_timer = 0.0
                self._dirty_sync = True

    def _build_table_surface(self) -> pygame.Surface:
        w = int(self.TABLE_RIGHT - self.TABLE_LEFT) + 36
        h = int(self.TABLE_BOTTOM - self.TABLE_TOP) + 36
        surf = pygame.Surface((w, h))
        surf.fill(ARCADE_VOID)
        # Wood rail cabinet
        pygame.draw.rect(surf, RETRO_WOOD, (0, 0, w, h))
        pygame.draw.rect(surf, INK_BLACK, (0, 0, w, h), 2)
        pygame.draw.rect(surf, COIN_GOLD, (3, 3, w - 6, h - 6), 1)

        # Felt bed
        felt_rect = pygame.Rect(18, 18, int(self.TABLE_RIGHT - self.TABLE_LEFT), int(self.TABLE_BOTTOM - self.TABLE_TOP))
        pygame.draw.rect(surf, RETRO_FELT, felt_rect)
        dark_felt = lerp_color(RETRO_FELT, INK_BLACK, 0.22)
        light_felt = lerp_color(RETRO_FELT, LASER_GREEN, 0.08)
        for y in range(felt_rect.top, felt_rect.bottom, 6):
            pygame.draw.line(surf, light_felt if (y // 6) % 2 == 0 else dark_felt, (felt_rect.left, y), (felt_rect.right - 1, y))
        pygame.draw.rect(surf, dark_felt, felt_rect, 2)

        # Head string & foot spot
        head_rx = int(self.HEAD_SPOT_X - self.TABLE_LEFT) + 18
        pygame.draw.line(surf, lerp_color(RETRO_FELT, CRISP_WHITE, 0.25), (head_rx, felt_rect.top + 2), (head_rx, felt_rect.bottom - 2), 1)
        pygame.draw.circle(surf, CRISP_WHITE, (head_rx, felt_rect.centery), 2)
        foot_rx = int(self.FOOT_SPOT_X - self.TABLE_LEFT) + 18
        pygame.draw.circle(surf, CRISP_WHITE, (foot_rx, felt_rect.centery), 2)

        # Diamond sights on wood rails
        for fx in (0.25, 0.5, 0.75):
            dx = 18 + int(felt_rect.w * fx)
            if abs(fx - 0.5) > 0.05:
                pygame.draw.rect(surf, CRISP_WHITE, (dx - 1, 8, 3, 3))
                pygame.draw.rect(surf, CRISP_WHITE, (dx - 1, h - 11, 3, 3))
        for fy in (0.25, 0.5, 0.75):
            dy = 18 + int(felt_rect.h * fy)
            pygame.draw.rect(surf, CRISP_WHITE, (8, dy - 1, 3, 3))
            pygame.draw.rect(surf, CRISP_WHITE, (w - 11, dy - 1, 3, 3))

        # 6 pockets
        ox = int(self.TABLE_LEFT) - 18
        oy = int(self.TABLE_TOP) - 18
        for px, py, pr in self.POCKETS:
            rx, ry = int(px - ox), int(py - oy)
            pygame.draw.circle(surf, COIN_GOLD, (rx, ry), int(pr) + 1)
            pygame.draw.circle(surf, INK_BLACK, (rx, ry), int(pr) - 1)
        return surf

    def _draw_ball(self, surface: pygame.Surface, x: int, y: int, bid: int, radius: int | None = None) -> None:
        r = radius if radius is not None else int(round(self.BALL_R))
        pygame.draw.circle(surface, INK_BLACK, (x + 1, y + 1), r)
        col = _ball_color(bid)
        if bid == 0:
            pygame.draw.circle(surface, CRISP_WHITE, (x, y), r)
            pygame.draw.rect(surface, DANGER_RED, (x - 1, y - 1, 2, 2))
        elif bid == 8:
            pygame.draw.circle(surface, INK_BLACK, (x, y), r)
            pygame.draw.circle(surface, CRISP_WHITE, (x, y), 2)
        elif bid >= 9:
            pygame.draw.circle(surface, CRISP_WHITE, (x, y), r)
            pygame.draw.rect(surface, col, (x - r + 1, y - 3, (r - 1) * 2, 6))
        else:
            pygame.draw.circle(surface, col, (x, y), r)
            pygame.draw.circle(surface, CRISP_WHITE, (x - 2, y - 2), 1)
        pygame.draw.circle(surface, INK_BLACK, (x, y), r, 1)

    def _draw_top_hud(self, surface: pygame.Surface, fonts) -> None:
        for pid, rect_x, align_col in ((0, 18, ELECTRIC_CYAN), (1, 446, ARCADE_MAGENTA)):
            rect = pygame.Rect(rect_x, 35, 176, 24)
            is_act = self.turn == pid and not self.is_game_over()
            draw_panel(surface, rect, fill=DEEP_CABINET, border=align_col if is_act else CRT_SLATE, shadow=False)
            pname = "P1" if pid == 0 else ("BOT" if (self.session and self.session.mode == "offline") else "P2")
            grp = self.player_groups.get(pid)
            if grp == "solid":
                glbl = self.t("pool.solids")
                rem = self.remaining_group_balls("solid")
            elif grp == "stripe":
                glbl = self.t("pool.stripes")
                rem = self.remaining_group_balls("stripe")
            else:
                glbl = self.t("pool.open")
                rem = []
            fonts.draw_text(surface, f"{pname}: {glbl}", (rect.left + 6, rect.top + 6), size="xs", color=align_col, bold=True)
            for idx, bid in enumerate(rem[:7]):
                self._draw_ball(surface, rect.left + 12 + idx * 11, rect.bottom - 7, bid, radius=4)
            if grp is not None and not rem:
                self._draw_ball(surface, rect.left + 12, rect.bottom - 7, 8, radius=4)

        # Center status
        c_rect = pygame.Rect(202, 35, 236, 24)
        draw_panel(surface, c_rect, fill=ARCADE_VOID, border=COIN_GOLD, shadow=False)
        if self.phase == "game_over":
            msg = self.t(self.status_key) if self.status_key else (self.t("common.win") if self.winner == self.local_player_id else self.t("common.lose"))
            col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
        elif self.ball_in_hand and self._is_local_turn():
            msg = self.t("pool.ball_in_hand")
            col = LASER_GREEN
        elif self.status_key:
            msg = self.t(self.status_key)
            col = DANGER_RED if "foul" in self.status_key else COIN_GOLD
        elif self.is_shooting_eight(self.turn):
            msg = self.t("pool.shoot_8")
            col = COIN_GOLD
        else:
            msg = self.t("common.your_turn") if self._is_local_turn() else self.t("common.wait_turn")
            col = CRISP_WHITE
        fonts.draw_text(surface, msg, c_rect.center, size="xs", color=col, bold=True, align="center")

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(ARCADE_VOID, self.PLAY_AREA)
        if self.app is None:
            return
        fonts = self.app.fonts

        if self._table_surf is None:
            self._table_surf = self._build_table_surface()

        sx, sy = self.shake.get_offset()
        table_pos = (int(self.TABLE_LEFT) - 18 + sx, int(self.TABLE_TOP) - 18 + sy)
        surface.blit(self._table_surf, table_pos)

        # Highlight called pocket (or all pockets on 8-ball turn)
        if self.phase == "aiming" and self.is_shooting_eight(self.turn):
            for p_idx, (px, py, pr) in enumerate(self.POCKETS):
                if self.called_pocket == p_idx:
                    pygame.draw.circle(surface, LASER_GREEN, (int(px + sx), int(py + sy)), int(pr) + 3, 2)
                elif self.called_pocket is None:
                    pygame.draw.circle(surface, COIN_GOLD, (int(px + sx), int(py + sy)), int(pr) + 2, 1)

        # Draw balls (object balls first, then cue ball)
        for b in self.physics.bodies:
            if not b.active or int(b.body_id) == 0:
                continue
            self._draw_ball(surface, int(round(b.x + sx)), int(round(b.y + sy)), int(b.body_id))

        cue = self.physics.get_body(0)
        if cue is not None and cue.active and not self.ball_in_hand:
            self._draw_ball(surface, int(round(cue.x + sx)), int(round(cue.y + sy)), 0)

        # Ball-in-Hand ghost preview
        if self.phase == "aiming" and self.ball_in_hand and self._is_local_turn():
            hx, hy = self.hover_cue_pos
            valid = self.is_valid_cue_pos(hx, hy)
            col = LASER_GREEN if valid else DANGER_RED
            self._draw_ball(surface, int(round(hx)), int(round(hy)), 0)
            pygame.draw.circle(surface, col, (int(round(hx)), int(round(hy))), int(self.BALL_R) + 4, 2)

        # Ghost-Ball Aim Ray + Cue Stick
        elif self.phase == "aiming" and cue is not None and cue.active and not self.ball_in_hand:
            ux = math.cos(self.aim_angle)
            uy = math.sin(self.aim_angle)
            hit = self.physics.circle_cast(cue.x, cue.y, ux, uy, self.BALL_R, max_dist=520.0, ignore_ids={0})
            end_x = hit.ghost_x if hit is not None else cue.x + ux * 160.0
            end_y = hit.ghost_y if hit is not None else cue.y + uy * 160.0

            dist = math.hypot(end_x - cue.x, end_y - cue.y)
            steps = max(2, int(dist // 10))
            for i in range(1, steps):
                t = i / steps
                px = int(cue.x + (end_x - cue.x) * t + sx)
                py = int(cue.y + (end_y - cue.y) * t + sy)
                pygame.draw.rect(surface, CRISP_WHITE, (px, py, 2, 2))

            if hit is not None:
                gx, gy = int(hit.ghost_x + sx), int(hit.ghost_y + sy)
                pygame.draw.circle(surface, COIN_GOLD, (gx, gy), int(self.BALL_R), 1)
                if hit.hit_type == "body" and hit.target_dir is not None and hit.body is not None:
                    tx, ty = hit.target_dir
                    pygame.draw.line(
                        surface,
                        LASER_GREEN,
                        (int(hit.body.x + sx), int(hit.body.y + sy)),
                        (int(hit.body.x + tx * 28.0 + sx), int(hit.body.y + ty * 28.0 + sy)),
                        2,
                    )
                if hit.deflect_dir is not None:
                    dx, dy = hit.deflect_dir
                    pygame.draw.line(surface, ELECTRIC_CYAN, (gx, gy), (int(gx + dx * 18.0), int(gy + dy * 18.0)), 1)

            # Cue stick behind cue ball (pulls back with power while charging/dragging)
            pull = (self.aim_power * 22.0) if (self.charging or self.drag_aiming) else 6.0
            c0x = cue.x - ux * (self.BALL_R + 4.0 + pull) + sx
            c0y = cue.y - uy * (self.BALL_R + 4.0 + pull) + sy
            c1x = cue.x - ux * (self.BALL_R + 74.0 + pull) + sx
            c1y = cue.y - uy * (self.BALL_R + 74.0 + pull) + sy
            pygame.draw.line(surface, RETRO_WOOD, (int(c0x), int(c0y)), (int(c1x), int(c1y)), 3)
            pygame.draw.line(surface, ELECTRIC_CYAN, (int(c0x), int(c0y)), (int(c0x - ux * 6.0), int(c0y - uy * 6.0)), 3)

        self.particles.draw(surface)
        self._draw_top_hud(surface, fonts)

        # Bottom spin & power bar
        for rect, sval, lbl in (
            (self.btn_spin_draw, -1, self.t("pool.spin_draw")),
            (self.btn_spin_center, 0, self.t("pool.spin_center")),
            (self.btn_spin_follow, 1, self.t("pool.spin_follow")),
        ):
            act = self.aim_spin == sval
            draw_panel(surface, rect, fill=CRT_SLATE if act else DEEP_CABINET, border=ELECTRIC_CYAN if act else CRT_SLATE, shadow=False)
            fonts.draw_text(surface, lbl, rect.center, size="xs", color=COIN_GOLD if act else CRISP_WHITE, bold=act, align="center")

        draw_panel(surface, self.power_bar_rect, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
        fw = max(0, int((self.power_bar_rect.w - 4) * self.aim_power))
        pcol = LASER_GREEN if self.aim_power < 0.65 else (COIN_GOLD if self.aim_power < 0.85 else DANGER_RED)
        if fw > 0:
            pygame.draw.rect(surface, pcol, (self.power_bar_rect.x + 2, self.power_bar_rect.y + 2, fw, self.power_bar_rect.h - 4))
        fonts.draw_text(surface, f"{int(self.aim_power * 100)}%", self.power_bar_rect.center, size="xs", color=CRISP_WHITE, bold=True, align="center")

        hint = self.t("pool.hint_8") if self.is_shooting_eight(self.turn) else self.t("pool.hint_aim")
        fonts.draw_text(surface, hint, (476, 337), size="xs", color=dim_color(CRISP_WHITE, 0.78), align="midleft")
