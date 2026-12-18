"""Curling (Ice Stone Sliding) — 2D Physics Sports Game for Xochipilli."""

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
    RETRO_ICE,
    RETRO_WOOD,
    dim_color,
    lerp_color,
)
from core.physics_engine import CollisionEvent, Physics2DEngine, RigidBody2D
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel


class CurlingGame(BaseGame):
    """Left-to-right 2D physics Curling with curl spin, ice sweeping, and Hammer rules."""

    RINK_RECT = pygame.Rect(24, 62, 592, 232)
    HACK_X = 68.0
    HACK_Y = 178.0
    HOG_LINE_X = 285.0
    BUTTON_X = 505.0
    BUTTON_Y = 178.0
    BACK_LINE_X = 584.0

    HOUSE_R_OUTER = 74.0
    HOUSE_R_MID = 50.0
    HOUSE_R_INNER = 28.0
    BUTTON_R = 9.0

    STONE_R = 11.0
    BASE_FRICTION = 72.0
    CURL_ACCEL = 22.0
    MIN_LAUNCH_SPEED = 110.0
    MAX_LAUNCH_SPEED = 385.0

    TOTAL_ENDS = 3
    STONES_PER_PLAYER = 4
    TOTAL_STONES_PER_END = STONES_PER_PLAYER * 2

    MIN_ANGLE = -0.32
    MAX_ANGLE = 0.32

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self.physics = Physics2DEngine(fixed_dt=1.0 / 360.0, max_dt=0.05, stop_threshold=3.5)
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self._rng = random.Random()
        self._ice_surf: pygame.Surface | None = None

        # Match state
        self.current_end = 1
        self.scores = [0, 0]
        self.hammer_player = 1
        self.turn = 0
        self.stones_thrown_in_end = 0
        self.stones_left = [self.STONES_PER_PLAYER, self.STONES_PER_PLAYER]
        self.phase = "aiming"  # "aiming" | "simulating" | "end_summary" | "game_over"
        self.winner: int | None = None

        # Aim / delivery state
        self.aim_angle = 0.0
        self.aim_curl = 0  # -1 (up), 0 (straight), +1 (down)
        self.aim_power = 0.52
        self.charging = False
        self.charge_dir = 1
        self.drag_aiming = False
        self.drag_origin: tuple[int, int] | None = None

        # Active stone & sweeping state
        self.active_stone_id: str | None = None
        self.thrown_touched_other = False
        self.sweep_timer = 0.0
        self.broom_phase = 0.0
        self.end_summary_timer = 0.0
        self.last_end_scorer: int | None = None
        self.last_end_points = 0
        self.status_banner_key = ""
        self.status_banner_timer = 0.0

        # Networking helpers
        self._sync_timer = 0.0
        self._aim_sync_timer = 0.0
        self._fx_seq = 0
        self._last_fx = ""
        self._last_fx_x = 0.0
        self._last_fx_y = 0.0
        self._client_fx_seq = 0
        self._stone_seq = 0

        # Bottom control rects
        self.btn_curl_up = pygame.Rect(24, 304, 82, 24)
        self.btn_curl_mid = pygame.Rect(110, 304, 82, 24)
        self.btn_curl_dn = pygame.Rect(196, 304, 82, 24)
        self.power_bar_rect = pygame.Rect(292, 308, 160, 16)
        self.btn_next_end = pygame.Rect(466, 304, 150, 24)

        self.reset()

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.physics.clear()
        self.particles.clear()
        self.current_end = 1
        self.scores = [0, 0]
        self.hammer_player = 1
        self.turn = 0  # Non-hammer throws first
        self.stones_thrown_in_end = 0
        self.stones_left = [self.STONES_PER_PLAYER, self.STONES_PER_PLAYER]
        self.phase = "aiming"
        self.winner = None

        self.aim_angle = 0.0
        self.aim_curl = 0
        self.aim_power = 0.52
        self.charging = False
        self.charge_dir = 1
        self.drag_aiming = False
        self.drag_origin = None

        self.active_stone_id = None
        self.thrown_touched_other = False
        self.sweep_timer = 0.0
        self.broom_phase = 0.0
        self.end_summary_timer = 0.0
        self.last_end_scorer = None
        self.last_end_points = 0
        self.status_banner_key = ""
        self.status_banner_timer = 0.0
        self._stone_seq = 0
        self._fx_seq = 0
        self._client_fx_seq = 0
        self._dirty_sync = True

    def _start_next_end(self) -> None:
        self.physics.clear_bodies()
        self.particles.clear()
        self.current_end += 1
        self.stones_thrown_in_end = 0
        self.stones_left = [self.STONES_PER_PLAYER, self.STONES_PER_PLAYER]
        self.turn = 1 - self.hammer_player
        self.phase = "aiming"
        self.aim_angle = 0.0
        self.aim_curl = 0
        self.charging = False
        self.drag_aiming = False
        self.active_stone_id = None
        self.thrown_touched_other = False
        self.sweep_timer = 0.0
        self.end_summary_timer = 0.0
        self._dirty_sync = True

    def _emit_fx(self, kind: str, x: float, y: float) -> None:
        self._fx_seq += 1
        self._last_fx = kind
        self._last_fx_x = x
        self._last_fx_y = y

    def _is_local_turn(self) -> bool:
        if self.session is not None and self.session.mode == "offline" and self.turn != 0:
            return False
        return self.turn == self.local_player_id

    def _can_sweep_now(self) -> bool:
        if self.phase != "simulating" or not self.active_stone_id:
            return False
        if self.thrown_touched_other:
            return False
        stone = self.physics.get_body(self.active_stone_id)
        if stone is None or not stone.active:
            return False
        return stone.x >= self.HOG_LINE_X - 45.0

    def handle_escape(self) -> bool:
        if self.charging or self.drag_aiming:
            self.charging = False
            self.drag_aiming = False
            self.drag_origin = None
            return True
        return False

    def _launch_stone(self, player_id: int, angle: float, power: float, curl: int) -> None:
        ang = max(self.MIN_ANGLE, min(self.MAX_ANGLE, float(angle)))
        pwr = max(0.0, min(1.0, float(power)))
        crl = -1 if curl < 0 else (1 if curl > 0 else 0)
        spd = self.MIN_LAUNCH_SPEED + pwr * (self.MAX_LAUNCH_SPEED - self.MIN_LAUNCH_SPEED)

        self._stone_seq += 1
        bid = f"s_{self.current_end}_{self._stone_seq}"
        stone = RigidBody2D(
            body_id=bid,
            x=self.HACK_X,
            y=self.HACK_Y,
            vx=math.cos(ang) * spd,
            vy=math.sin(ang) * spd,
            radius=self.STONE_R,
            mass=1.0,
            restitution=0.90,
            friction=self.BASE_FRICTION,
            curl_force=crl * self.CURL_ACCEL,
            metadata={"player": player_id},
        )
        self.physics.add_body(stone)
        self.active_stone_id = bid
        self.thrown_touched_other = False
        self.sweep_timer = 0.0
        self.stones_left[player_id] = max(0, self.stones_left[player_id] - 1)
        self.phase = "simulating"
        self.charging = False
        self.drag_aiming = False
        self.play_sfx("stone_slide")
        self._emit_fx("stone_slide", self.HACK_X, self.HACK_Y)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        atype = action.get("type")
        if atype == "aim":
            if self.phase != "aiming" or player_id != self.turn:
                return False, "not_aiming"
            self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, float(action.get("angle", 0.0))))
            if "curl" in action:
                c = int(action["curl"])
                self.aim_curl = -1 if c < 0 else (1 if c > 0 else 0)
            if "power" in action:
                self.aim_power = max(0.0, min(1.0, float(action["power"])))
            return True, ""

        if atype == "shoot":
            if self.phase != "aiming":
                return False, "wrong_phase"
            if player_id != self.turn:
                return False, "not_your_turn"
            if self.stones_left[player_id] <= 0:
                return False, "no_stones"
            angle = float(action.get("angle", self.aim_angle))
            power = float(action.get("power", self.aim_power))
            curl = int(action.get("curl", self.aim_curl))
            self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, angle))
            self.aim_power = max(0.0, min(1.0, power))
            self.aim_curl = -1 if curl < 0 else (1 if curl > 0 else 0)
            self._launch_stone(player_id, self.aim_angle, self.aim_power, self.aim_curl)
            return True, ""

        if atype == "sweep":
            if self.phase != "simulating" or player_id != self.turn:
                return False, "cannot_sweep"
            if not self._can_sweep_now():
                return False, "sweep_zone"
            stone = self.physics.get_body(self.active_stone_id or "")
            if stone is None or not stone.active:
                return False, "no_stone"
            self.sweep_timer = 0.28
            stone.friction_scale = 0.56
            stone.curl_scale = 0.40
            self.play_sfx("sweep")
            self.particles.emit_burst(
                stone.x + 14,
                stone.y,
                colors=[CRISP_WHITE, ELECTRIC_CYAN],
                count=7,
                speed=55.0,
                life=0.25,
                size=2,
            )
            self._emit_fx("sweep", stone.x + 14, stone.y)
            return True, ""

        if atype == "next_end":
            if self.phase != "end_summary":
                return False, "not_end_summary"
            self._start_next_end()
            return True, ""

        return False, "unknown_action"

    def _on_physics_step(self, events: list[CollisionEvent]) -> None:
        # Handle collisions (FX + touched-other flag)
        for ev in events:
            if ev.kind == "body" and ev.body_b is not None:
                if self.active_stone_id in (ev.body_a.body_id, ev.body_b.body_id):
                    self.thrown_touched_other = True
                    active = self.physics.get_body(self.active_stone_id or "")
                    if active is not None:
                        active.friction_scale = 1.0
                        active.curl_scale = 1.0
                    self.sweep_timer = 0.0
                if ev.impact_speed >= 12.0:
                    self.play_impact_sfx("clack", ev.impact_speed, max_speed=360.0)
                    self.particles.emit_burst(
                        ev.x,
                        ev.y,
                        colors=[CRISP_WHITE, ELECTRIC_CYAN, COIN_GOLD],
                        count=8,
                        speed=min(110.0, 35.0 + ev.impact_speed * 0.25),
                        life=0.30,
                        size=2,
                    )
                    if ev.impact_speed > 130.0:
                        self.shake.trigger(2, 0.10)
                    self._emit_fx("clack", ev.x, ev.y)

        # Remove stones hitting top/bottom sheet bounds or passing Back Line
        top_lim = self.RINK_RECT.top + self.STONE_R
        bot_lim = self.RINK_RECT.bottom - self.STONE_R
        back_lim = self.BACK_LINE_X + self.STONE_R
        for b in self.physics.bodies:
            if not b.active:
                continue
            if b.y <= top_lim or b.y >= bot_lim or b.x > back_lim:
                b.active = False
                b.vx = 0.0
                b.vy = 0.0
                self.play_sfx("miss")
                self.particles.emit_burst(
                    max(self.RINK_RECT.left + 8, min(self.RINK_RECT.right - 8, b.x)),
                    max(self.RINK_RECT.top + 8, min(self.RINK_RECT.bottom - 8, b.y)),
                    colors=[CRISP_WHITE, ELECTRIC_CYAN],
                    count=10,
                    speed=65.0,
                    life=0.35,
                    size=2,
                )
                self._emit_fx("out", b.x, b.y)
                if b.body_id == self.active_stone_id:
                    self.status_banner_key = "curl.out_bounds"
                    self.status_banner_timer = 1.6

    def compute_end_score(self) -> tuple[int | None, int]:
        """Compute (scoring_player, points) from stones resting inside/touching the House."""
        max_dist = self.HOUSE_R_OUTER + self.STONE_R
        in_house: list[tuple[float, int]] = []
        for b in self.physics.bodies:
            if not b.active:
                continue
            d = math.hypot(b.x - self.BUTTON_X, b.y - self.BUTTON_Y)
            if d <= max_dist:
                in_house.append((d, int(b.metadata.get("player", 0))))
        if not in_house:
            return None, 0

        in_house.sort(key=lambda item: item[0])
        scoring_player = in_house[0][1]
        opp_dists = [d for d, p in in_house if p != scoring_player]
        opp_best = min(opp_dists) if opp_dists else float("inf")
        pts = sum(1 for d, p in in_house if p == scoring_player and d < opp_best)
        return scoring_player, pts

    def _finish_delivery(self) -> None:
        stone = self.physics.get_body(self.active_stone_id or "")
        if stone is not None and stone.active and stone.x < self.HOG_LINE_X:
            stone.active = False
            stone.vx = 0.0
            stone.vy = 0.0
            self.play_sfx("miss")
            self.particles.emit_burst(stone.x, stone.y, colors=[DANGER_RED, CRISP_WHITE], count=12, speed=75.0)
            self.status_banner_key = "curl.hog_foul"
            self.status_banner_timer = 1.8

        self.active_stone_id = None
        self.sweep_timer = 0.0
        self.stones_thrown_in_end += 1

        if self.stones_thrown_in_end >= self.TOTAL_STONES_PER_END:
            scorer, pts = self.compute_end_score()
            self.last_end_scorer = scorer
            self.last_end_points = pts
            if scorer is not None and pts > 0:
                self.scores[scorer] += pts
                # Team that scored gives Hammer to opponent
                self.hammer_player = 1 - scorer

            if self.current_end >= self.TOTAL_ENDS:
                self.phase = "game_over"
                if self.scores[0] > self.scores[1]:
                    self.winner = 0
                elif self.scores[1] > self.scores[0]:
                    self.winner = 1
                else:
                    self.winner = None
                if self.winner == self.local_player_id:
                    self.play_sfx("win")
                elif self.winner is None:
                    self.play_sfx("draw")
                else:
                    self.play_sfx("lose")
            else:
                self.phase = "end_summary"
                self.end_summary_timer = 2.6
                self.play_sfx("match" if pts > 0 else "draw")
        else:
            self.turn = 1 - self.turn
            self.phase = "aiming"

        self._dirty_sync = True

    def step_simulation(self, dt: float) -> None:
        """Advance authoritative simulation by dt (used by update() and deterministic tests)."""
        if self.phase != "simulating":
            return

        if self.sweep_timer > 0.0:
            self.sweep_timer = max(0.0, self.sweep_timer - dt)
            self.broom_phase += dt * 18.0
            if self.sweep_timer == 0.0 and self.active_stone_id:
                stone = self.physics.get_body(self.active_stone_id)
                if stone is not None:
                    stone.friction_scale = 1.0
                    stone.curl_scale = 1.0

        self.physics.update(dt, on_step=self._on_physics_step)
        if self.physics.all_stopped():
            self._finish_delivery()

    def simulate_to_rest(self, max_seconds: float = 12.0) -> None:
        """Deterministic helper that steps fixed_dt until the current delivery stops."""
        steps = int(max_seconds / self.physics.fixed_dt)
        for _ in range(steps):
            if self.phase != "simulating":
                break
            if self.sweep_timer > 0.0:
                self.sweep_timer = max(0.0, self.sweep_timer - self.physics.fixed_dt)
                if self.sweep_timer == 0.0 and self.active_stone_id:
                    stone = self.physics.get_body(self.active_stone_id)
                    if stone is not None:
                        stone.friction_scale = 1.0
                        stone.curl_scale = 1.0
            self.physics.step_fixed(1, on_step=self._on_physics_step)
            if self.physics.all_stopped():
                self._finish_delivery()
                break

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "current_end": self.current_end,
            "scores": list(self.scores),
            "hammer_player": self.hammer_player,
            "turn": self.turn,
            "stones_thrown_in_end": self.stones_thrown_in_end,
            "stones_left": list(self.stones_left),
            "phase": self.phase,
            "winner": self.winner,
            "aim_angle": round(self.aim_angle, 4),
            "aim_curl": self.aim_curl,
            "aim_power": round(self.aim_power, 3),
            "active_stone_id": self.active_stone_id,
            "thrown_touched_other": self.thrown_touched_other,
            "sweep_timer": round(self.sweep_timer, 3),
            "last_end_scorer": self.last_end_scorer,
            "last_end_points": self.last_end_points,
            "status_banner_key": self.status_banner_key,
            "bodies": [
                {
                    "id": b.body_id,
                    "x": round(b.x, 3),
                    "y": round(b.y, 3),
                    "vx": round(b.vx, 3),
                    "vy": round(b.vy, 3),
                    "active": b.active,
                    "curl": round(b.curl_force, 3),
                    "f_scale": round(b.friction_scale, 3),
                    "c_scale": round(b.curl_scale, 3),
                    "player": int(b.metadata.get("player", 0)),
                }
                for b in self.physics.bodies
            ],
            "fx_seq": self._fx_seq,
            "last_fx": self._last_fx,
            "fx_x": round(self._last_fx_x, 1),
            "fx_y": round(self._last_fx_y, 1),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.current_end = int(state.get("current_end", self.current_end))
        self.scores = [int(x) for x in state.get("scores", self.scores)]
        self.hammer_player = int(state.get("hammer_player", self.hammer_player))
        self.turn = int(state.get("turn", self.turn))
        self.stones_thrown_in_end = int(state.get("stones_thrown_in_end", self.stones_thrown_in_end))
        self.stones_left = [int(x) for x in state.get("stones_left", self.stones_left)]
        self.phase = str(state.get("phase", self.phase))
        self.winner = state.get("winner")
        if self.phase != "aiming" or not self._is_local_turn():
            self.aim_angle = float(state.get("aim_angle", self.aim_angle))
            self.aim_curl = int(state.get("aim_curl", self.aim_curl))
            self.aim_power = float(state.get("aim_power", self.aim_power))
        self.active_stone_id = state.get("active_stone_id")
        self.thrown_touched_other = bool(state.get("thrown_touched_other", False))
        self.sweep_timer = float(state.get("sweep_timer", 0.0))
        self.last_end_scorer = state.get("last_end_scorer")
        self.last_end_points = int(state.get("last_end_points", 0))
        banner = str(state.get("status_banner_key", ""))
        if banner and banner != self.status_banner_key:
            self.status_banner_key = banner
            self.status_banner_timer = 1.6

        # Rebuild or update bodies cleanly
        new_bodies: list[RigidBody2D] = []
        for bd in state.get("bodies", []):
            rb = RigidBody2D(
                body_id=bd["id"],
                x=float(bd["x"]),
                y=float(bd["y"]),
                vx=float(bd["vx"]),
                vy=float(bd["vy"]),
                radius=self.STONE_R,
                mass=1.0,
                restitution=0.90,
                friction=self.BASE_FRICTION,
                active=bool(bd["active"]),
                curl_force=float(bd.get("curl", 0.0)),
                friction_scale=float(bd.get("f_scale", 1.0)),
                curl_scale=float(bd.get("c_scale", 1.0)),
                metadata={"player": int(bd.get("player", 0))},
            )
            new_bodies.append(rb)
        self.physics.bodies = new_bodies

        fx_seq = int(state.get("fx_seq", 0))
        if fx_seq > self._client_fx_seq:
            self._client_fx_seq = fx_seq
            fx = str(state.get("last_fx", ""))
            fx_x = float(state.get("fx_x", self.BUTTON_X))
            fx_y = float(state.get("fx_y", self.BUTTON_Y))
            if fx == "stone_slide":
                self.play_sfx("stone_slide")
            elif fx == "sweep":
                self.play_sfx("sweep")
                self.particles.emit_burst(fx_x, fx_y, colors=[CRISP_WHITE, ELECTRIC_CYAN], count=7, speed=50.0, life=0.25)
            elif fx == "clack":
                self.play_impact_sfx("clack", 220.0, max_speed=360.0)
                self.particles.emit_burst(fx_x, fx_y, colors=[CRISP_WHITE, ELECTRIC_CYAN, COIN_GOLD], count=8, speed=75.0, life=0.30)
            elif fx == "out":
                self.play_sfx("miss")

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "aiming":
            return self.turn
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase != "aiming" or player_id != self.turn:
            return None

        if difficulty == "easy":
            ang = self._rng.uniform(-0.11, 0.11)
            pwr = self._rng.uniform(0.42, 0.64)
            curl = self._rng.choice([-1, 0, 1])
            return {"type": "shoot", "angle": ang, "power": pwr, "curl": curl}

        # Hard Bot: Takeout opponent shot stone if clear line exists, else precise Draw to Button
        in_house: list[tuple[float, RigidBody2D]] = []
        for b in self.physics.bodies:
            if not b.active:
                continue
            d = math.hypot(b.x - self.BUTTON_X, b.y - self.BUTTON_Y)
            if d <= self.HOUSE_R_OUTER + self.STONE_R:
                in_house.append((d, b))
        in_house.sort(key=lambda it: it[0])

        if in_house and int(in_house[0][1].metadata.get("player", 0)) != player_id:
            target = in_house[0][1]
            dx = target.x - self.HACK_X
            dy = target.y - self.HACK_Y
            hit = self.physics.circle_cast(self.HACK_X, self.HACK_Y, dx, dy, self.STONE_R, max_dist=560.0)
            if hit is not None and hit.hit_type == "body" and hit.body is target:
                ang = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, dx)))
                return {"type": "shoot", "angle": ang, "power": 0.88, "curl": 0}

        # Draw shot (check if direct center line is blocked; if so, curl around guard)
        target_x = self.BUTTON_X
        target_y = self.BUTTON_Y
        curl = 0
        direct = self.physics.circle_cast(
            self.HACK_X,
            self.HACK_Y,
            target_x - self.HACK_X,
            target_y - self.HACK_Y,
            self.STONE_R,
            max_dist=target_x - self.HACK_X,
        )
        if direct is not None and direct.hit_type == "body":
            if direct.body is not None and direct.body.y <= self.BUTTON_Y:
                target_y = self.BUTTON_Y + 26.0
                curl = -1
            else:
                target_y = self.BUTTON_Y - 26.0
                curl = 1

        dx = target_x - self.HACK_X
        dy = target_y - self.HACK_Y
        dist = math.hypot(dx, dy)
        req_speed = math.sqrt(2.0 * self.BASE_FRICTION * dist)
        power = (req_speed - self.MIN_LAUNCH_SPEED) / (self.MAX_LAUNCH_SPEED - self.MIN_LAUNCH_SPEED)
        power = max(0.08, min(0.95, power))
        ang = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, dx)))
        return {"type": "shoot", "angle": ang, "power": power, "curl": curl}

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.phase == "game_over" and self.winner == 0:
            return (self.scores[0], f"{self.scores[0]}-{self.scores[1]}")
        return None

    def _submit_aim_preview(self) -> None:
        if self.session is not None and self.session.mode == "client":
            return
        # Update local aim; on LAN only send throttled aim preview
        if self.session is not None and self.session.mode == "host":
            if self._aim_sync_timer <= 0.0:
                self._aim_sync_timer = 0.08
                self._dirty_sync = True

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.phase == "game_over":
            return

        if self.phase == "end_summary":
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.btn_next_end.collidepoint(event.pos) and self.is_authoritative:
                    self.submit_action({"type": "next_end"})
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                if self.is_authoritative:
                    self.submit_action({"type": "next_end"})
            return

        if self.phase == "simulating":
            if not self._is_local_turn():
                return
            if self._can_sweep_now():
                if (event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE) or (
                    event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.RINK_RECT.collidepoint(event.pos)
                ):
                    self.submit_action({"type": "sweep"})
            return

        # Aiming phase
        if not self._is_local_turn():
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.aim_angle = max(self.MIN_ANGLE, self.aim_angle - 0.025)
                self._submit_aim_preview()
            elif event.key == pygame.K_DOWN:
                self.aim_angle = min(self.MAX_ANGLE, self.aim_angle + 0.025)
                self._submit_aim_preview()
            elif event.key == pygame.K_q:
                self.aim_curl = max(-1, self.aim_curl - 1)
                self.play_sfx("click")
                self._submit_aim_preview()
            elif event.key == pygame.K_e:
                self.aim_curl = min(1, self.aim_curl + 1)
                self.play_sfx("click")
                self._submit_aim_preview()
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN) and not self.charging:
                self.charging = True
                self.aim_power = 0.15
                self.charge_dir = 1
        elif event.type == pygame.KEYUP:
            if event.key in (pygame.K_SPACE, pygame.K_RETURN) and self.charging:
                self.charging = False
                self.submit_action({
                    "type": "shoot",
                    "angle": self.aim_angle,
                    "power": self.aim_power,
                    "curl": self.aim_curl,
                })
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:
                self.handle_escape()
                return
            if event.button == 1:
                if self.btn_curl_up.collidepoint(event.pos):
                    self.aim_curl = -1
                    self.play_sfx("click")
                    self._submit_aim_preview()
                    return
                if self.btn_curl_mid.collidepoint(event.pos):
                    self.aim_curl = 0
                    self.play_sfx("click")
                    self._submit_aim_preview()
                    return
                if self.btn_curl_dn.collidepoint(event.pos):
                    self.aim_curl = 1
                    self.play_sfx("click")
                    self._submit_aim_preview()
                    return
                if self.RINK_RECT.collidepoint(event.pos):
                    # Check if clicking near hack for slingshot pullback, else hold-charge
                    if math.hypot(event.pos[0] - self.HACK_X, event.pos[1] - self.HACK_Y) <= 32.0:
                        self.drag_aiming = True
                        self.drag_origin = event.pos
                    else:
                        dx = max(40.0, event.pos[0] - self.HACK_X)
                        dy = event.pos[1] - self.HACK_Y
                        self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, dx)))
                        self.charging = True
                        self.aim_power = 0.15
                        self.charge_dir = 1
        elif event.type == pygame.MOUSEMOTION:
            if self.drag_aiming:
                mx, my = event.pos
                # Pullback vector from mouse to hack points forward
                dx = self.HACK_X - mx
                dy = self.HACK_Y - my
                pull = math.hypot(dx, dy)
                if pull > 6.0:
                    self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, max(12.0, dx))))
                    self.aim_power = max(0.05, min(1.0, pull / 70.0))
            elif not self.charging and self.RINK_RECT.collidepoint(event.pos):
                dx = max(40.0, event.pos[0] - self.HACK_X)
                dy = event.pos[1] - self.HACK_Y
                self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, dx)))
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            if self.drag_aiming:
                self.drag_aiming = False
                if self.aim_power >= 0.08:
                    self.submit_action({
                        "type": "shoot",
                        "angle": self.aim_angle,
                        "power": self.aim_power,
                        "curl": self.aim_curl,
                    })
            elif self.charging:
                self.charging = False
                self.submit_action({
                    "type": "shoot",
                    "angle": self.aim_angle,
                    "power": self.aim_power,
                    "curl": self.aim_curl,
                })

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)
        if self.status_banner_timer > 0.0:
            self.status_banner_timer = max(0.0, self.status_banner_timer - dt)
            if self.status_banner_timer == 0.0:
                self.status_banner_key = ""

        if self._aim_sync_timer > 0.0:
            self._aim_sync_timer = max(0.0, self._aim_sync_timer - dt)

        if self.phase == "aiming" and self.charging and self._is_local_turn():
            self.aim_power += self.charge_dir * dt * 1.15
            if self.aim_power >= 1.0:
                self.aim_power = 1.0
                self.charge_dir = -1
            elif self.aim_power <= 0.12:
                self.aim_power = 0.12
                self.charge_dir = 1

        if not self.is_authoritative:
            if self.sweep_timer > 0.0:
                self.sweep_timer = max(0.0, self.sweep_timer - dt)
                self.broom_phase += dt * 18.0
            return

        # Authoritative simulation
        if self.phase == "simulating":
            # Hard bot sweeps intelligently when its draw is slowing short of button
            if (
                self.session is not None
                and self.session.is_bot_player(self.turn)
                and self.session.difficulty == "hard"
                and self._can_sweep_now()
                and self.sweep_timer <= 0.05
            ):
                stone = self.physics.get_body(self.active_stone_id or "")
                if stone is not None and stone.x < self.BUTTON_X - 18.0:
                    est_stop_dist = (stone.speed * stone.speed) / (2.0 * self.BASE_FRICTION)
                    if stone.x + est_stop_dist < self.BUTTON_X - 8.0:
                        self.apply_action(self.turn, {"type": "sweep"})

            self.step_simulation(dt)
            self._sync_timer += dt
            if self._sync_timer >= 1.0 / 30.0:
                self._sync_timer = 0.0
                self._dirty_sync = True

        elif self.phase == "end_summary":
            self.end_summary_timer -= dt
            if self.end_summary_timer <= 0.0:
                self._start_next_end()

    def _build_ice_surface(self) -> pygame.Surface:
        surf = pygame.Surface((self.RINK_RECT.w, self.RINK_RECT.h))
        surf.fill(RETRO_ICE)
        rng = random.Random(1988)
        band_col = lerp_color(RETRO_ICE, CRISP_WHITE, 0.08)
        dark_col = lerp_color(RETRO_ICE, DEEP_CABINET, 0.14)
        for x in range(0, self.RINK_RECT.w, 18):
            pygame.draw.line(surf, band_col, (x, 0), (x, self.RINK_RECT.h))
        for _ in range(140):
            sx = rng.randint(4, self.RINK_RECT.w - 20)
            sy = rng.randint(4, self.RINK_RECT.h - 4)
            slen = rng.randint(6, 22)
            col = band_col if rng.random() > 0.35 else dark_col
            pygame.draw.line(surf, col, (sx, sy), (sx + slen, sy))

        # Rink lines relative to RINK_RECT
        ox, oy = self.RINK_RECT.x, self.RINK_RECT.y
        cy = int(self.BUTTON_Y - oy)
        pygame.draw.line(surf, lerp_color(RETRO_ICE, CRISP_WHITE, 0.18), (0, cy), (self.RINK_RECT.w, cy), 1)
        hog_rx = int(self.HOG_LINE_X - ox)
        back_rx = int(self.BACK_LINE_X - ox)
        bx = int(self.BUTTON_X - ox)

        # Hog line (thick red/slate line)
        pygame.draw.line(surf, DANGER_RED, (hog_rx, 0), (hog_rx, self.RINK_RECT.h), 3)
        # Tee line & Back line
        pygame.draw.line(surf, CRISP_WHITE, (bx, 0), (bx, self.RINK_RECT.h), 1)
        pygame.draw.line(surf, CRT_SLATE, (back_rx, 0), (back_rx, self.RINK_RECT.h), 2)

        # House concentric rings
        pygame.draw.circle(surf, ELECTRIC_CYAN, (bx, cy), int(self.HOUSE_R_OUTER))
        pygame.draw.circle(surf, CRISP_WHITE, (bx, cy), int(self.HOUSE_R_MID))
        pygame.draw.circle(surf, DANGER_RED, (bx, cy), int(self.HOUSE_R_INNER))
        pygame.draw.circle(surf, COIN_GOLD, (bx, cy), int(self.BUTTON_R))
        pygame.draw.circle(surf, INK_BLACK, (bx, cy), int(self.HOUSE_R_OUTER), 1)

        # Hack pad
        hx = int(self.HACK_X - ox)
        pygame.draw.rect(surf, INK_BLACK, (hx - 10, cy - 10, 6, 20))
        pygame.draw.rect(surf, COIN_GOLD, (hx - 10, cy - 10, 6, 20), 1)
        return surf

    def _draw_stone(self, surface: pygame.Surface, x: int, y: int, player: int, is_shot: bool = False) -> None:
        r = int(self.STONE_R)
        pygame.draw.circle(surface, INK_BLACK, (x + 1, y + 2), r)
        body_col = CRT_SLATE
        ring_col = ELECTRIC_CYAN if player == 0 else ARCADE_MAGENTA
        pygame.draw.circle(surface, body_col, (x, y), r)
        pygame.draw.circle(surface, CRISP_WHITE, (x, y), r, 1)
        pygame.draw.circle(surface, ring_col, (x, y), r - 3)
        # Pixel handle
        pygame.draw.rect(surface, INK_BLACK, (x - 4, y - 2, 8, 4))
        pygame.draw.rect(surface, CRISP_WHITE, (x - 3, y - 1, 6, 2))
        if is_shot:
            pygame.draw.circle(surface, COIN_GOLD, (x, y), r + 2, 1)

    def _draw_top_hud(self, surface: pygame.Surface, fonts) -> None:
        # P0 Panel
        p0_active = self.turn == 0 and self.phase in ("aiming", "simulating")
        p1_active = self.turn == 1 and self.phase in ("aiming", "simulating")
        draw_panel(surface, pygame.Rect(24, 36, 176, 22), fill=DEEP_CABINET, border=ELECTRIC_CYAN if p0_active else CRT_SLATE, shadow=False)
        p0_lbl = f"P1: {self.scores[0]}"
        fonts.draw_text(surface, p0_lbl, (32, 47), size="xs", color=ELECTRIC_CYAN, bold=True, align="midleft")
        # Remaining stone dots + Hammer badge
        for i in range(self.STONES_PER_PLAYER):
            col = ELECTRIC_CYAN if i < self.stones_left[0] else dim_color(CRT_SLATE, 0.7)
            pygame.draw.circle(surface, col, (112 + i * 10, 47), 3)
        if self.hammer_player == 0:
            pygame.draw.rect(surface, COIN_GOLD, (164, 42, 12, 5))
            pygame.draw.rect(surface, RETRO_WOOD, (169, 47, 2, 6))

        # Center End / Status
        draw_panel(surface, pygame.Rect(208, 36, 224, 22), fill=ARCADE_VOID, border=COIN_GOLD, shadow=False)
        if self.status_banner_key:
            banner = self.t(self.status_banner_key)
            bcol = DANGER_RED
        elif self.phase == "end_summary":
            if self.last_end_scorer is None or self.last_end_points == 0:
                banner = self.t("curl.blank_end")
            else:
                pname = self.t("common.p1") if self.last_end_scorer == 0 else self.t("common.p2")
                banner = self.t("curl.end_pts", player=pname, pts=self.last_end_points)
            bcol = COIN_GOLD
        elif self._can_sweep_now() and self._is_local_turn():
            banner = self.t("curl.sweep_now")
            bcol = LASER_GREEN
        elif self.phase == "game_over":
            if self.winner is None:
                banner = self.t("common.draw")
            elif self.winner == self.local_player_id:
                banner = self.t("common.win")
            else:
                banner = self.t("common.lose")
            bcol = COIN_GOLD
        else:
            end_str = self.t("curl.end_label", cur=self.current_end, tot=self.TOTAL_ENDS)
            turn_str = self.t("common.your_turn") if self._is_local_turn() else self.t("common.wait_turn")
            banner = f"{end_str} • {turn_str}"
            bcol = CRISP_WHITE
        fonts.draw_text(surface, banner, (320, 47), size="xs", color=bcol, bold=True, align="center")

        # P1 Panel
        draw_panel(surface, pygame.Rect(440, 36, 176, 22), fill=DEEP_CABINET, border=ARCADE_MAGENTA if p1_active else CRT_SLATE, shadow=False)
        opp_name = "BOT" if (self.session and self.session.mode == "offline") else "P2"
        fonts.draw_text(surface, f"{opp_name}: {self.scores[1]}", (608, 47), size="xs", color=ARCADE_MAGENTA, bold=True, align="midright")
        for i in range(self.STONES_PER_PLAYER):
            col = ARCADE_MAGENTA if i < self.stones_left[1] else dim_color(CRT_SLATE, 0.7)
            pygame.draw.circle(surface, col, (488 + i * 10, 47), 3)
        if self.hammer_player == 1:
            pygame.draw.rect(surface, COIN_GOLD, (452, 42, 12, 5))
            pygame.draw.rect(surface, RETRO_WOOD, (457, 47, 2, 6))

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(ARCADE_VOID, self.PLAY_AREA)
        if self.app is None:
            return
        fonts = self.app.fonts

        if self._ice_surf is None:
            self._ice_surf = self._build_ice_surface()

        sx, sy = self.shake.get_offset()
        rink = self.RINK_RECT.move(sx, sy)

        # Wood rails around ice sheet
        pygame.draw.rect(surface, RETRO_WOOD, rink.inflate(8, 8))
        pygame.draw.rect(surface, CRT_SLATE, rink.inflate(8, 8), 1)
        surface.blit(self._ice_surf, rink.topleft)

        # Determine closest stone for gold ring indicator
        closest_bid: str | int | None = None
        best_d = self.HOUSE_R_OUTER + self.STONE_R
        for b in self.physics.bodies:
            if b.active:
                d = math.hypot(b.x - self.BUTTON_X, b.y - self.BUTTON_Y)
                if d <= best_d:
                    best_d = d
                    closest_bid = b.body_id

        # Draw resting/moving stones
        for b in self.physics.bodies:
            if not b.active:
                continue
            self._draw_stone(
                surface,
                int(b.x + sx),
                int(b.y + sy),
                int(b.metadata.get("player", 0)),
                is_shot=(b.body_id == closest_bid),
            )

        # Broom sweep animation ahead of active stone
        if self.phase == "simulating" and self.sweep_timer > 0.0 and self.active_stone_id:
            st = self.physics.get_body(self.active_stone_id)
            if st is not None and st.active:
                off = int(math.sin(self.broom_phase) * 9)
                bx = int(st.x + 15 + sx)
                by = int(st.y + off + sy)
                pygame.draw.line(surface, RETRO_WOOD, (bx - 12, by - 12), (bx, by), 2)
                pygame.draw.rect(surface, COIN_GOLD, (bx - 4, by - 4, 8, 8))

        # Aim preview stone & trajectory ray
        if self.phase == "aiming":
            self._draw_stone(surface, int(self.HACK_X + sx), int(self.HACK_Y + sy), self.turn)
            dx = math.cos(self.aim_angle)
            dy = math.sin(self.aim_angle)
            hit = self.physics.circle_cast(self.HACK_X, self.HACK_Y, dx, dy, self.STONE_R, max_dist=460.0)
            end_x = hit.ghost_x if hit is not None else self.HACK_X + dx * 200.0
            end_y = hit.ghost_y if hit is not None else self.HACK_Y + dy * 200.0
            # Dotted pixel line
            dist = math.hypot(end_x - self.HACK_X, end_y - self.HACK_Y)
            steps = max(2, int(dist // 14))
            for i in range(1, steps):
                t = i / steps
                px = int(self.HACK_X + (end_x - self.HACK_X) * t + sx)
                py = int(self.HACK_Y + (end_y - self.HACK_Y) * t + sy)
                pygame.draw.rect(surface, COIN_GOLD, (px - 1, py - 1, 3, 3))
            if hit is not None and hit.hit_type == "body":
                pygame.draw.circle(surface, COIN_GOLD, (int(hit.ghost_x + sx), int(hit.ghost_y + sy)), int(self.STONE_R), 1)
                if hit.target_dir is not None:
                    tx, ty = hit.target_dir
                    assert hit.body is not None
                    pygame.draw.line(
                        surface,
                        LASER_GREEN,
                        (int(hit.body.x + sx), int(hit.body.y + sy)),
                        (int(hit.body.x + tx * 28 + sx), int(hit.body.y + ty * 28 + sy)),
                        2,
                    )
            # Curl indicator arrow next to hack
            if self.aim_curl != 0:
                cy_off = -18 if self.aim_curl < 0 else 18
                pygame.draw.line(surface, LASER_GREEN, (int(self.HACK_X), int(self.HACK_Y)), (int(self.HACK_X + 18), int(self.HACK_Y + cy_off)), 2)

        self.particles.draw(surface)
        self._draw_top_hud(surface, fonts)

        # Bottom controls bar
        for rect, curl_val, lbl in (
            (self.btn_curl_up, -1, self.t("curl.curl_up")),
            (self.btn_curl_mid, 0, self.t("curl.curl_none")),
            (self.btn_curl_dn, 1, self.t("curl.curl_dn")),
        ):
            act = self.aim_curl == curl_val
            draw_panel(surface, rect, fill=CRT_SLATE if act else DEEP_CABINET, border=ELECTRIC_CYAN if act else CRT_SLATE, shadow=False)
            fonts.draw_text(surface, lbl, rect.center, size="xs", color=COIN_GOLD if act else CRISP_WHITE, bold=act, align="center")

        # Power meter
        draw_panel(surface, self.power_bar_rect, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
        fill_w = max(0, int((self.power_bar_rect.w - 4) * self.aim_power))
        pcol = LASER_GREEN if self.aim_power < 0.65 else (COIN_GOLD if self.aim_power < 0.85 else DANGER_RED)
        if fill_w > 0:
            pygame.draw.rect(surface, pcol, (self.power_bar_rect.x + 2, self.power_bar_rect.y + 2, fill_w, self.power_bar_rect.h - 4))
        fonts.draw_text(surface, f"{int(self.aim_power * 100)}%", self.power_bar_rect.center, size="xs", color=CRISP_WHITE, bold=True, align="center")

        if self.phase == "end_summary" and self.is_authoritative:
            draw_panel(surface, self.btn_next_end, fill=DEEP_CABINET, border=LASER_GREEN, shadow=False)
            fonts.draw_text(surface, self.t("curl.next_end"), self.btn_next_end.center, size="xs", color=LASER_GREEN, bold=True, align="center")
        else:
            hint = self.t("curl.hint_sweep") if self.phase == "simulating" else self.t("curl.hint_aim")
            fonts.draw_text(surface, hint, (466, 316), size="xs", color=dim_color(CRISP_WHITE, 0.8), align="midleft")
