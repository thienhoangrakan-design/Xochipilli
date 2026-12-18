"""Bowling Mini — 2D Physics & Classic 10-Frame Arcade Bowling for Xochipilli."""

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
    PARCHMENT,
    RETRO_WOOD,
    dim_color,
    lerp_color,
)
from core.physics_engine import CollisionEvent, Physics2DEngine, RigidBody2D
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel


class BowlingScorer:
    """Exact 10-frame (or configurable N-frame) Bowling scoring engine."""

    def __init__(self, total_frames: int = 10) -> None:
        self.total_frames = max(1, int(total_frames))
        self.rolls: list[int] = []
        self.current_frame = 0
        self.frame_roll = 0
        self.pins_standing = 10
        self._final_rolls: list[int] = []
        self._done = False

    def is_complete(self) -> bool:
        return self._done

    def record_roll(self, pins_knocked: int) -> str:
        """Record a roll [0..pins_standing] and return 'strike'|'spare'|'gutter'|'open'."""
        if self._done:
            raise ValueError("Game is already complete")
        pins = int(pins_knocked)
        if pins < 0 or pins > self.pins_standing:
            raise ValueError(f"Invalid pins_knocked={pins} with standing={self.pins_standing}")

        self.rolls.append(pins)
        is_final = self.current_frame == self.total_frames - 1

        if not is_final:
            if self.frame_roll == 0:
                if pins == 10:
                    self.current_frame += 1
                    self.frame_roll = 0
                    self.pins_standing = 10
                    return "strike"
                self.frame_roll = 1
                self.pins_standing = 10 - pins
                return "gutter" if pins == 0 else "open"
            else:
                prev = self.rolls[-2]
                is_spare = (prev + pins == 10)
                self.current_frame += 1
                self.frame_roll = 0
                self.pins_standing = 10
                if is_spare:
                    return "spare"
                return "gutter" if pins == 0 else "open"

        # Final frame (supports up to 3 rolls)
        self._final_rolls.append(pins)
        r_idx = len(self._final_rolls) - 1
        if r_idx == 0:
            if pins == 10:
                self.pins_standing = 10
                self.frame_roll = 1
                return "strike"
            self.pins_standing = 10 - pins
            self.frame_roll = 1
            return "gutter" if pins == 0 else "open"

        if r_idx == 1:
            r0 = self._final_rolls[0]
            if r0 == 10:
                if pins == 10:
                    self.pins_standing = 10
                    self.frame_roll = 2
                    return "strike"
                self.pins_standing = 10 - pins
                self.frame_roll = 2
                return "gutter" if pins == 0 else "open"
            if r0 + pins == 10:
                self.pins_standing = 10
                self.frame_roll = 2
                return "spare"
            self._done = True
            self.pins_standing = 0
            return "gutter" if pins == 0 else "open"

        # r_idx == 2
        self._done = True
        self.pins_standing = 0
        r0, r1 = self._final_rolls[0], self._final_rolls[1]
        if r0 == 10 and r1 < 10 and r1 + pins == 10:
            return "spare"
        if pins == 10:
            return "strike"
        return "gutter" if pins == 0 else "open"

    @staticmethod
    def _pin_sym(val: int) -> str:
        return "-" if val == 0 else str(val)

    def frame_symbols(self) -> list[list[str]]:
        """Return per-frame display symbols (2 slots for frames 1..N-1, 3 slots for final frame)."""
        out: list[list[str]] = []
        idx = 0
        n_rolls = len(self.rolls)
        for f in range(self.total_frames):
            if f < self.total_frames - 1:
                if idx >= n_rolls:
                    out.append(["", ""])
                elif self.rolls[idx] == 10:
                    out.append(["X", ""])
                    idx += 1
                elif idx + 1 >= n_rolls:
                    out.append([self._pin_sym(self.rolls[idx]), ""])
                    idx += 1
                else:
                    r0, r1 = self.rolls[idx], self.rolls[idx + 1]
                    s1 = "/" if (r0 + r1 == 10) else self._pin_sym(r1)
                    out.append([self._pin_sym(r0), s1])
                    idx += 2
            else:
                slots = ["", "", ""]
                rem = self.rolls[idx:]
                if len(rem) >= 1:
                    slots[0] = "X" if rem[0] == 10 else self._pin_sym(rem[0])
                if len(rem) >= 2:
                    if rem[0] == 10:
                        slots[1] = "X" if rem[1] == 10 else self._pin_sym(rem[1])
                    else:
                        slots[1] = "/" if rem[0] + rem[1] == 10 else self._pin_sym(rem[1])
                if len(rem) >= 3:
                    if rem[0] == 10 and rem[1] < 10 and rem[1] + rem[2] == 10:
                        slots[2] = "/"
                    elif rem[2] == 10:
                        slots[2] = "X"
                    else:
                        slots[2] = self._pin_sym(rem[2])
                out.append(slots)
        return out

    def frame_scores(self) -> list[int | None]:
        """Return cumulative score for each frame (None if bonus rolls pending)."""
        scores: list[int | None] = []
        running = 0
        idx = 0
        n_rolls = len(self.rolls)
        for f in range(self.total_frames):
            if f < self.total_frames - 1:
                if idx >= n_rolls:
                    scores.append(None)
                elif self.rolls[idx] == 10:
                    if idx + 2 < n_rolls:
                        running += 10 + self.rolls[idx + 1] + self.rolls[idx + 2]
                        scores.append(running)
                    else:
                        scores.append(None)
                    idx += 1
                elif idx + 1 >= n_rolls:
                    scores.append(None)
                    idx += 1
                elif self.rolls[idx] + self.rolls[idx + 1] == 10:
                    if idx + 2 < n_rolls:
                        running += 10 + self.rolls[idx + 2]
                        scores.append(running)
                    else:
                        scores.append(None)
                    idx += 2
                else:
                    running += self.rolls[idx] + self.rolls[idx + 1]
                    scores.append(running)
                    idx += 2
            else:
                if self._done:
                    running += sum(self.rolls[idx:])
                    scores.append(running)
                else:
                    scores.append(None)
        return scores

    def total_score(self) -> int:
        """Current highest resolved cumulative score (or partial sum if mid-frame)."""
        for val in reversed(self.frame_scores()):
            if val is not None:
                return val
        return sum(self.rolls)

    def to_dict(self) -> dict[str, Any]:
        return {
            "total_frames": self.total_frames,
            "rolls": list(self.rolls),
            "current_frame": self.current_frame,
            "frame_roll": self.frame_roll,
            "pins_standing": self.pins_standing,
            "final_rolls": list(self._final_rolls),
            "done": self._done,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> BowlingScorer:
        sc = cls(total_frames=int(data.get("total_frames", 10)))
        sc.rolls = [int(r) for r in data.get("rolls", [])]
        sc.current_frame = int(data.get("current_frame", 0))
        sc.frame_roll = int(data.get("frame_roll", 0))
        sc.pins_standing = int(data.get("pins_standing", 10))
        sc._final_rolls = [int(r) for r in data.get("final_rolls", [])]
        sc._done = bool(data.get("done", False))
        return sc


class BowlingGame(BaseGame):
    """Left-to-right 2D Physics Bowling Mini with 10-frame scoring, gutters, and hook spin."""

    LANE_RECT = pygame.Rect(18, 82, 604, 152)
    TOP_GUTTER_RECT = pygame.Rect(18, 62, 604, 20)
    BOT_GUTTER_RECT = pygame.Rect(18, 234, 604, 20)
    TOP_GUTTER_Y = 72.0
    BOT_GUTTER_Y = 244.0

    START_X = 92.0
    FOUL_X = 116.0
    PIT_X = 604.0
    PIN_HEAD_X = 505.0
    PIN_HEAD_Y = 158.0

    BALL_R = 11.5
    BALL_MASS = 3.2
    PIN_R = 7.5
    PIN_MASS = 0.75
    BALL_MIN_Y = 96.0
    BALL_MAX_Y = 220.0

    MIN_LAUNCH_SPEED = 265.0
    MAX_LAUNCH_SPEED = 455.0
    HOOK_ACCEL = 42.0
    PIN_KNOCK_IMPULSE = 20.0
    PIN_KNOCK_DISP = 9.0

    MIN_ANGLE = -0.22
    MAX_ANGLE = 0.22

    PIN_OFFSETS: tuple[tuple[float, float], ...] = (
        (0.0, 0.0),
        (23.0, -14.0), (23.0, 14.0),
        (46.0, -28.0), (46.0, 0.0), (46.0, 28.0),
        (69.0, -42.0), (69.0, -14.0), (69.0, 14.0), (69.0, 42.0),
    )

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self.physics = Physics2DEngine(fixed_dt=1.0 / 360.0, max_dt=0.05, stop_threshold=4.0)
        self.particles = ParticleSystem()
        self.shake = ScreenShake()
        self._rng = random.Random()
        self._alley_surf: pygame.Surface | None = None

        self.player_count = max(1, min(4, session.seat_count if session is not None else 2))
        opts = session.options if session is not None else {}
        self.total_frames = 5 if int(opts.get("frames", 10)) == 5 else 10

        self.scorers: list[BowlingScorer] = []
        self.turn = 0
        self.phase = "aiming"  # "aiming" | "simulating" | "banner" | "game_over"
        self.aim_step = "position"  # "position" | "aim" | "power"
        self.winner: int | None = None

        self.ball_y = self.PIN_HEAD_Y
        self.aim_angle = 0.0
        self.aim_hook = 0
        self.aim_power = 0.72
        self.power_dir = 1

        self.in_gutter = False
        self.sim_timer = 0.0
        self.banner_timer = 0.0
        self.banner_key = ""
        self.banner_color = COIN_GOLD
        self.pins_standing_mask = [True] * 10
        self.pins_fallen_state: list[dict[str, Any]] = []

        self._sync_timer = 0.0
        self._fx_seq = 0
        self._last_fx = ""
        self._last_fx_x = 0.0
        self._last_fx_y = 0.0
        self._client_fx_seq = 0

        self.btn_hook_up = pygame.Rect(426, 36, 56, 20)
        self.btn_hook_mid = pygame.Rect(486, 36, 56, 20)
        self.btn_hook_dn = pygame.Rect(546, 36, 56, 20)

        self.reset()

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.physics.clear()
        self.particles.clear()
        self.scorers = [BowlingScorer(self.total_frames) for _ in range(self.player_count)]
        self.turn = 0
        self.phase = "aiming"
        self.aim_step = "position"
        self.winner = None

        self.ball_y = self.PIN_HEAD_Y
        self.aim_angle = 0.0
        self.aim_hook = 0
        self.aim_power = 0.72
        self.power_dir = 1

        self.in_gutter = False
        self.sim_timer = 0.0
        self.banner_timer = 0.0
        self.banner_key = ""
        self.pins_standing_mask = [True] * 10
        self._setup_rack([True] * 10)
        self._fx_seq = 0
        self._client_fx_seq = 0
        self._dirty_sync = True

    def _setup_rack(self, standing_mask: list[bool]) -> None:
        self.physics.clear()
        self.pins_standing_mask = list(standing_mask)
        self.pins_fallen_state = []
        for idx, (ox, oy) in enumerate(self.PIN_OFFSETS):
            px = self.PIN_HEAD_X + ox
            py = self.PIN_HEAD_Y + oy
            alive = bool(standing_mask[idx])
            pin = RigidBody2D(
                body_id=f"pin_{idx}",
                x=px,
                y=py,
                radius=self.PIN_R,
                mass=self.PIN_MASS,
                restitution=0.78,
                friction=115.0,
                active=alive,
                metadata={
                    "kind": "pin",
                    "idx": idx,
                    "home_x": px,
                    "home_y": py,
                    "fallen": not alive,
                    "fall_angle": 0.0,
                },
            )
            self.physics.add_body(pin)
            self.pins_fallen_state.append({"idx": idx, "fallen": not alive, "x": px, "y": py, "angle": 0.0})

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
        if self.phase == "aiming" and self._is_local_turn():
            if self.aim_step == "power":
                self.aim_step = "aim"
                return True
            if self.aim_step == "aim":
                self.aim_step = "position"
                return True
        return False

    def _launch_ball(self, start_y: float, angle: float, power: float, hook: int) -> None:
        by = max(self.BALL_MIN_Y, min(self.BALL_MAX_Y, float(start_y)))
        ang = max(self.MIN_ANGLE, min(self.MAX_ANGLE, float(angle)))
        pwr = max(0.0, min(1.0, float(power)))
        hk = -1 if hook < 0 else (1 if hook > 0 else 0)
        spd = self.MIN_LAUNCH_SPEED + pwr * (self.MAX_LAUNCH_SPEED - self.MIN_LAUNCH_SPEED)

        self.ball_y = by
        self.aim_angle = ang
        self.aim_power = pwr
        self.aim_hook = hk
        self.in_gutter = False
        self.sim_timer = 0.0

        # Ensure rack matches current standing mask before spawning ball
        self._setup_rack(self.pins_standing_mask)
        ball = RigidBody2D(
            body_id="ball",
            x=self.START_X,
            y=by,
            vx=math.cos(ang) * spd,
            vy=math.sin(ang) * spd,
            radius=self.BALL_R,
            mass=self.BALL_MASS,
            restitution=0.75,
            friction=14.0,
            curl_force=hk * self.HOOK_ACCEL,
            metadata={"kind": "ball"},
        )
        self.physics.add_body(ball)
        self.phase = "simulating"
        self.play_sfx("stone_slide")
        self._emit_fx("throw", self.START_X, by)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if action.get("type") != "throw":
            return False, "unknown_action"
        if self.phase != "aiming":
            return False, "wrong_phase"
        if player_id != self.turn:
            return False, "not_your_turn"

        start_y = float(action.get("y", self.ball_y))
        angle = float(action.get("angle", self.aim_angle))
        power = float(action.get("power", self.aim_power))
        hook = int(action.get("hook", self.aim_hook))
        self._launch_ball(start_y, angle, power, hook)
        return True, ""

    def _on_physics_step(self, events: list[CollisionEvent]) -> None:
        ball = self.physics.get_body("ball")
        if ball is not None and ball.active:
            # Gutter capture before pin deck
            if not self.in_gutter and ball.x < self.PIN_HEAD_X - 12.0:
                if ball.y <= self.LANE_RECT.top + 2.0:
                    self.in_gutter = True
                    ball.y = self.TOP_GUTTER_Y
                    ball.vy = 0.0
                    ball.curl_force = 0.0
                    self.play_sfx("gutter")
                    self.banner_key = "bowl.gutter"
                    self.banner_color = DANGER_RED
                    self._emit_fx("gutter", ball.x, ball.y)
                elif ball.y >= self.LANE_RECT.bottom - 2.0:
                    self.in_gutter = True
                    ball.y = self.BOT_GUTTER_Y
                    ball.vy = 0.0
                    ball.curl_force = 0.0
                    self.play_sfx("gutter")
                    self.banner_key = "bowl.gutter"
                    self.banner_color = DANGER_RED
                    self._emit_fx("gutter", ball.x, ball.y)
            elif self.in_gutter:
                ball.vy = 0.0
                ball.curl_force = 0.0

            if ball.x >= self.PIT_X:
                ball.active = False
                ball.vx = 0.0
                ball.vy = 0.0

        # Pin knockdowns from collision impulses
        for ev in events:
            if ev.kind != "body" or ev.body_b is None:
                continue
            for body in (ev.body_a, ev.body_b):
                if body.metadata.get("kind") == "pin" and not body.metadata.get("fallen"):
                    if ev.impact_speed >= self.PIN_KNOCK_IMPULSE:
                        self._knock_pin(body, ev.impact_speed)

        # Pin displacement knockdown & pit exit
        for b in self.physics.bodies:
            if b.metadata.get("kind") != "pin" or not b.active:
                continue
            if not b.metadata.get("fallen"):
                hx = float(b.metadata["home_x"])
                hy = float(b.metadata["home_y"])
                if math.hypot(b.x - hx, b.y - hy) >= self.PIN_KNOCK_DISP:
                    self._knock_pin(b, max(45.0, b.speed))
            if b.x >= self.PIT_X or b.y <= self.TOP_GUTTER_RECT.top + 3.0 or b.y >= self.BOT_GUTTER_RECT.bottom - 3.0:
                b.active = False
                b.vx = 0.0
                b.vy = 0.0

    def _knock_pin(self, pin: RigidBody2D, impact_speed: float) -> None:
        pin.metadata["fallen"] = True
        ang = math.atan2(pin.vy, pin.vx) if pin.speed > 5.0 else (0.4 * ((int(pin.metadata["idx"]) % 3) - 1))
        pin.metadata["fall_angle"] = ang
        self.play_impact_sfx("pin_hit", impact_speed, max_speed=360.0)
        self.particles.emit_burst(
            pin.x,
            pin.y,
            colors=[CRISP_WHITE, DANGER_RED, COIN_GOLD],
            count=6,
            speed=65.0,
            life=0.25,
            size=2,
        )
        self._emit_fx("pin_hit", pin.x, pin.y)

    def _finish_roll(self) -> None:
        # Count pins knocked down during this roll
        before_standing = sum(1 for s in self.pins_standing_mask if s)
        new_mask = list(self.pins_standing_mask)
        for b in self.physics.bodies:
            if b.metadata.get("kind") == "pin":
                idx = int(b.metadata["idx"])
                if self.pins_standing_mask[idx] and bool(b.metadata.get("fallen")):
                    new_mask[idx] = False

        after_standing = sum(1 for s in new_mask if s)
        knocked = max(0, before_standing - after_standing)

        scorer = self.scorers[self.turn]
        prev_frame = scorer.current_frame
        outcome = scorer.record_roll(knocked)

        if scorer.pins_standing == 10:
            self.pins_standing_mask = [True] * 10
        else:
            self.pins_standing_mask = new_mask

        # Banner & SFX feedback
        if outcome == "strike":
            self.banner_key = "bowl.strike"
            self.banner_color = COIN_GOLD
            self.play_sfx("strike")
            self.shake.trigger(3, 0.16)
        elif outcome == "spare":
            self.banner_key = "bowl.spare"
            self.banner_color = ELECTRIC_CYAN
            self.play_sfx("spare")
        elif outcome == "gutter" or knocked == 0:
            self.banner_key = "bowl.gutter"
            self.banner_color = DANGER_RED
            if not self.in_gutter:
                self.play_sfx("gutter")
        else:
            self.banner_key = ""

        # Advance turn if frame changed or this player finished final frame
        frame_done = (scorer.current_frame != prev_frame) or scorer.is_complete()
        if frame_done:
            if all(sc.is_complete() for sc in self.scorers):
                self._resolve_winner()
                self.phase = "game_over"
                self._dirty_sync = True
                return
            self.turn = (self.turn + 1) % self.player_count
            self.pins_standing_mask = [True] * 10

        self._setup_rack(self.pins_standing_mask)
        self.ball_y = self.PIN_HEAD_Y
        self.aim_angle = 0.0
        self.aim_step = "position"
        if self.banner_key:
            self.phase = "banner"
            self.banner_timer = 1.25
        else:
            self.phase = "aiming"
        self._dirty_sync = True

    def _resolve_winner(self) -> None:
        if self.player_count == 1:
            self.winner = 0
            self.play_sfx("win")
            return
        totals = [sc.total_score() for sc in self.scorers]
        best = max(totals)
        leaders = [i for i, v in enumerate(totals) if v == best]
        self.winner = leaders[0] if len(leaders) == 1 else None
        if self.winner == self.local_player_id:
            self.play_sfx("win")
        elif self.winner is None:
            self.play_sfx("draw")
        else:
            self.play_sfx("lose")

    def step_simulation(self, dt: float) -> None:
        if self.phase != "simulating":
            return
        self.sim_timer += dt
        self.physics.update(dt, on_step=self._on_physics_step)
        ball = self.physics.get_body("ball")
        ball_done = (ball is None) or (not ball.active) or (ball.speed <= 12.0 and ball.x >= self.PIN_HEAD_X - 20.0)
        if (self.physics.all_stopped() and ball_done) or self.sim_timer >= 4.2:
            self._finish_roll()

    def simulate_to_rest(self, max_seconds: float = 5.0) -> None:
        """Deterministic fixed-step simulation helper for automated tests."""
        steps = int(max_seconds / self.physics.fixed_dt)
        for _ in range(steps):
            if self.phase != "simulating":
                break
            self.sim_timer += self.physics.fixed_dt
            self.physics.step_fixed(1, on_step=self._on_physics_step)
            ball = self.physics.get_body("ball")
            ball_done = (ball is None) or (not ball.active)
            if (self.physics.all_stopped() and ball_done) or self.sim_timer >= 4.2:
                self._finish_roll()
                break

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        ball = self.physics.get_body("ball")
        pins_data = []
        for b in self.physics.bodies:
            if b.metadata.get("kind") == "pin":
                pins_data.append({
                    "idx": int(b.metadata["idx"]),
                    "x": round(b.x, 2),
                    "y": round(b.y, 2),
                    "active": b.active,
                    "fallen": bool(b.metadata.get("fallen", False)),
                    "fall_angle": round(float(b.metadata.get("fall_angle", 0.0)), 2),
                })
        return {
            "player_count": self.player_count,
            "total_frames": self.total_frames,
            "scorers": [sc.to_dict() for sc in self.scorers],
            "turn": self.turn,
            "phase": self.phase,
            "winner": self.winner,
            "ball_y": round(self.ball_y, 2),
            "aim_angle": round(self.aim_angle, 4),
            "aim_hook": self.aim_hook,
            "aim_power": round(self.aim_power, 3),
            "in_gutter": self.in_gutter,
            "banner_key": self.banner_key,
            "pins_standing_mask": list(self.pins_standing_mask),
            "ball": ball.to_dict() if ball is not None else None,
            "pins": pins_data,
            "fx_seq": self._fx_seq,
            "last_fx": self._last_fx,
            "fx_x": round(self._last_fx_x, 1),
            "fx_y": round(self._last_fx_y, 1),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.player_count = int(state.get("player_count", self.player_count))
        self.total_frames = int(state.get("total_frames", self.total_frames))
        sc_list = state.get("scorers")
        if isinstance(sc_list, list) and sc_list:
            self.scorers = [BowlingScorer.from_dict(d) for d in sc_list]
        self.turn = int(state.get("turn", self.turn))
        prev_phase = self.phase
        self.phase = str(state.get("phase", self.phase))
        self.winner = state.get("winner")
        if self.phase != "aiming" or not self._is_local_turn():
            self.ball_y = float(state.get("ball_y", self.ball_y))
            self.aim_angle = float(state.get("aim_angle", self.aim_angle))
            self.aim_hook = int(state.get("aim_hook", self.aim_hook))
            self.aim_power = float(state.get("aim_power", self.aim_power))
        elif prev_phase != "aiming" and self.phase == "aiming":
            self.aim_step = "position"
            self.ball_y = float(state.get("ball_y", self.PIN_HEAD_Y))
            self.aim_angle = 0.0

        self.in_gutter = bool(state.get("in_gutter", False))
        self.banner_key = str(state.get("banner_key", ""))
        self.banner_color = COIN_GOLD if self.banner_key == "bowl.strike" else (ELECTRIC_CYAN if self.banner_key == "bowl.spare" else DANGER_RED)
        self.pins_standing_mask = [bool(x) for x in state.get("pins_standing_mask", self.pins_standing_mask)]

        # Rebuild physics bodies for rendering on client
        self.physics.clear()
        for pd in state.get("pins", []):
            idx = int(pd["idx"])
            ox, oy = self.PIN_OFFSETS[idx]
            pin = RigidBody2D(
                body_id=f"pin_{idx}",
                x=float(pd["x"]),
                y=float(pd["y"]),
                radius=self.PIN_R,
                mass=self.PIN_MASS,
                active=bool(pd["active"]),
                metadata={
                    "kind": "pin",
                    "idx": idx,
                    "home_x": self.PIN_HEAD_X + ox,
                    "home_y": self.PIN_HEAD_Y + oy,
                    "fallen": bool(pd.get("fallen", False)),
                    "fall_angle": float(pd.get("fall_angle", 0.0)),
                },
            )
            self.physics.add_body(pin)

        bd = state.get("ball")
        if isinstance(bd, dict):
            ball = RigidBody2D(
                body_id="ball",
                x=float(bd["x"]),
                y=float(bd["y"]),
                vx=float(bd.get("vx", 0.0)),
                vy=float(bd.get("vy", 0.0)),
                radius=self.BALL_R,
                mass=self.BALL_MASS,
                active=bool(bd.get("active", True)),
                metadata={"kind": "ball"},
            )
            self.physics.add_body(ball)

        fx_seq = int(state.get("fx_seq", 0))
        if fx_seq > self._client_fx_seq:
            self._client_fx_seq = fx_seq
            fx = str(state.get("last_fx", ""))
            fx_x = float(state.get("fx_x", self.PIN_HEAD_X))
            fx_y = float(state.get("fx_y", self.PIN_HEAD_Y))
            if fx == "throw":
                self.play_sfx("stone_slide")
            elif fx == "gutter":
                self.play_sfx("gutter")
            elif fx == "pin_hit":
                self.play_impact_sfx("pin_hit", 220.0, max_speed=360.0)
                self.particles.emit_burst(fx_x, fx_y, colors=[CRISP_WHITE, DANGER_RED, COIN_GOLD], count=6, speed=60.0, life=0.25)

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "aiming":
            return self.turn
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase != "aiming" or player_id != self.turn:
            return None

        if difficulty == "easy":
            y = self._rng.uniform(118.0, 198.0)
            ang = self._rng.uniform(-0.10, 0.10)
            pwr = self._rng.uniform(0.48, 0.85)
            hook = self._rng.choice([-1, 0, 1])
            return {"type": "throw", "y": y, "angle": ang, "power": pwr, "hook": hook}

        # Hard Bot: aim at pocket (1-3) on full rack, or centroid of remaining standing pins
        standing = [i for i, st in enumerate(self.pins_standing_mask) if st]
        if len(standing) == 10:
            # Classic pocket line with light hook
            start_y = self.PIN_HEAD_Y + 18.0
            target_x = self.PIN_HEAD_X + 6.0
            target_y = self.PIN_HEAD_Y + 8.0
            ang = math.atan2(target_y - start_y, target_x - self.START_X) - 0.032
            return {"type": "throw", "y": start_y, "angle": ang, "power": 0.84, "hook": -1}

        if standing:
            xs = [self.PIN_HEAD_X + self.PIN_OFFSETS[i][0] for i in standing]
            ys = [self.PIN_HEAD_Y + self.PIN_OFFSETS[i][1] for i in standing]
            tx = sum(xs) / len(xs)
            ty = sum(ys) / len(ys)
            start_y = max(self.BALL_MIN_Y, min(self.BALL_MAX_Y, ty))
            ang = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(ty - start_y, tx - self.START_X)))
            return {"type": "throw", "y": start_y, "angle": ang, "power": 0.80, "hook": 0}

        return {"type": "throw", "y": self.PIN_HEAD_Y, "angle": 0.0, "power": 0.8, "hook": 0}

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.phase == "game_over" and self.scorers:
            sc = self.scorers[0].total_score()
            if sc > 0:
                return (sc, f"{self.total_frames}F")
        return None

    def _confirm_aim_step(self) -> None:
        if self.aim_step == "position":
            self.aim_step = "aim"
            self.play_sfx("click")
        elif self.aim_step == "aim":
            self.aim_step = "power"
            self.aim_power = 0.45
            self.power_dir = 1
            self.play_sfx("click")
        elif self.aim_step == "power":
            self.submit_action({
                "type": "throw",
                "y": self.ball_y,
                "angle": self.aim_angle,
                "power": self.aim_power,
                "hook": self.aim_hook,
            })

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.phase != "aiming" or not self._is_local_turn():
            return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_q:
                self.aim_hook = max(-1, self.aim_hook - 1)
                self.play_sfx("click")
            elif event.key == pygame.K_e:
                self.aim_hook = min(1, self.aim_hook + 1)
                self.play_sfx("click")
            elif event.key == pygame.K_UP:
                if self.aim_step == "position":
                    self.ball_y = max(self.BALL_MIN_Y, self.ball_y - 6.0)
                elif self.aim_step == "aim":
                    self.aim_angle = max(self.MIN_ANGLE, self.aim_angle - 0.025)
            elif event.key == pygame.K_DOWN:
                if self.aim_step == "position":
                    self.ball_y = min(self.BALL_MAX_Y, self.ball_y + 6.0)
                elif self.aim_step == "aim":
                    self.aim_angle = min(self.MAX_ANGLE, self.aim_angle + 0.025)
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self._confirm_aim_step()
            return

        if event.type == pygame.MOUSEMOTION:
            mx, my = event.pos
            if self.aim_step == "position":
                if self.TOP_GUTTER_RECT.top <= my <= self.BOT_GUTTER_RECT.bottom:
                    self.ball_y = max(self.BALL_MIN_Y, min(self.BALL_MAX_Y, float(my)))
            elif self.aim_step == "aim":
                dx = max(40.0, mx - self.START_X)
                dy = my - self.ball_y
                self.aim_angle = max(self.MIN_ANGLE, min(self.MAX_ANGLE, math.atan2(dy, dx)))
            return

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:
                self.handle_escape()
                return
            if event.button == 1:
                if self.btn_hook_up.collidepoint(event.pos):
                    self.aim_hook = -1
                    self.play_sfx("click")
                    return
                if self.btn_hook_mid.collidepoint(event.pos):
                    self.aim_hook = 0
                    self.play_sfx("click")
                    return
                if self.btn_hook_dn.collidepoint(event.pos):
                    self.aim_hook = 1
                    self.play_sfx("click")
                    return
                if self.PLAY_AREA.collidepoint(event.pos):
                    self._confirm_aim_step()

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)

        if self.phase == "aiming" and self.aim_step == "power" and self._is_local_turn():
            self.aim_power += self.power_dir * dt * 1.45
            if self.aim_power >= 1.0:
                self.aim_power = 1.0
                self.power_dir = -1
            elif self.aim_power <= 0.35:
                self.aim_power = 0.35
                self.power_dir = 1

        if not self.is_authoritative:
            return

        if self.phase == "simulating":
            self.step_simulation(dt)
            self._sync_timer += dt
            if self._sync_timer >= 1.0 / 30.0:
                self._sync_timer = 0.0
                self._dirty_sync = True
        elif self.phase == "banner":
            self.banner_timer -= dt
            if self.banner_timer <= 0.0:
                self.phase = "aiming"
                self.banner_key = ""
                self._dirty_sync = True

    def _build_alley_surface(self) -> pygame.Surface:
        surf = pygame.Surface((604, 192))
        surf.fill(INK_BLACK)
        # Top & Bottom Gutters (y=0..20, y=172..192)
        gutter_col = lerp_color(ARCADE_VOID, CRT_SLATE, 0.35)
        pygame.draw.rect(surf, gutter_col, (0, 0, 604, 20))
        pygame.draw.rect(surf, gutter_col, (0, 172, 604, 20))

        # Wood Lane (y=20..172)
        lane_rect = pygame.Rect(0, 20, 604, 152)
        pygame.draw.rect(surf, RETRO_WOOD, lane_rect)
        light_plank = lerp_color(RETRO_WOOD, PARCHMENT, 0.14)
        dark_plank = lerp_color(RETRO_WOOD, INK_BLACK, 0.18)
        for idx, py in enumerate(range(20, 172, 12)):
            col = light_plank if idx % 2 == 0 else dark_plank
            pygame.draw.line(surf, col, (0, py), (604, py))

        # Approach foul line
        foul_rx = int(self.FOUL_X - self.LANE_RECT.x)
        pygame.draw.line(surf, DANGER_RED, (foul_rx, 20), (foul_rx, 172), 2)

        # Alignment arrows at x ~ 230
        arrow_rx = 212
        for ay in (54, 75, 96, 117, 138):
            pts = [(arrow_rx - 6, ay - 3), (arrow_rx + 6, ay), (arrow_rx - 6, ay + 3)]
            pygame.draw.polygon(surf, COIN_GOLD, pts)

        # Pin deck shadow strip
        deck_rx = int(self.PIN_HEAD_X - self.LANE_RECT.x) - 14
        pygame.draw.rect(surf, dark_plank, (deck_rx, 20, 604 - deck_rx, 152), 1)
        return surf

    def _draw_pin(self, surface: pygame.Surface, pin: RigidBody2D, sx: int, sy: int) -> None:
        if not pin.active:
            return
        px = int(pin.x + sx)
        py = int(pin.y + sy)
        if pin.metadata.get("fallen"):
            ang = float(pin.metadata.get("fall_angle", 0.3))
            dx = math.cos(ang) * 7
            dy = math.sin(ang) * 7
            pygame.draw.line(surface, INK_BLACK, (int(px - dx + 1), int(py - dy + 1)), (int(px + dx + 1), int(py + dy + 1)), 5)
            pygame.draw.line(surface, CRISP_WHITE, (int(px - dx), int(py - dy)), (int(px + dx), int(py + dy)), 4)
            pygame.draw.circle(surface, DANGER_RED, (int(px + dx * 0.4), int(py + dy * 0.4)), 2)
        else:
            r = int(self.PIN_R)
            pygame.draw.circle(surface, INK_BLACK, (px + 1, py + 2), r)
            pygame.draw.circle(surface, CRISP_WHITE, (px, py), r)
            pygame.draw.circle(surface, DANGER_RED, (px, py), r - 3)
            pygame.draw.circle(surface, CRISP_WHITE, (px, py), 2)

    def _draw_ball(self, surface: pygame.Surface, x: int, y: int) -> None:
        r = int(self.BALL_R)
        pygame.draw.circle(surface, INK_BLACK, (x + 1, y + 2), r)
        pygame.draw.circle(surface, ELECTRIC_CYAN if self.turn % 2 == 0 else ARCADE_MAGENTA, (x, y), r)
        pygame.draw.circle(surface, CRISP_WHITE, (x, y), r, 1)
        # Finger holes
        pygame.draw.rect(surface, INK_BLACK, (x - 3, y - 3, 2, 2))
        pygame.draw.rect(surface, INK_BLACK, (x + 1, y - 3, 2, 2))
        pygame.draw.rect(surface, INK_BLACK, (x - 1, y + 2, 2, 2))

    def _draw_scoreboard(self, surface: pygame.Surface, fonts) -> None:
        board_rect = pygame.Rect(18, 258, 604, 96)
        draw_panel(surface, board_rect, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)

        # Show up to 2 player rows cleanly (active player always visible)
        if self.player_count <= 2:
            shown_pids = list(range(self.player_count))
        else:
            start_pid = (self.turn // 2) * 2
            shown_pids = [start_pid, min(self.player_count - 1, start_pid + 1)]
            if shown_pids[0] == shown_pids[1]:
                shown_pids = [self.player_count - 2, self.player_count - 1]

        row_h = 44 if len(shown_pids) == 2 else 74
        top_y = board_rect.top + (4 if len(shown_pids) == 2 else 11)

        name_w = 56
        tot_w = 54
        frames_w = board_rect.w - name_w - tot_w - 12
        fw = frames_w // self.total_frames

        for r_i, pid in enumerate(shown_pids):
            ry = top_y + r_i * (row_h + 2)
            sc = self.scorers[pid]
            syms = sc.frame_symbols()
            f_scores = sc.frame_scores()
            is_active = pid == self.turn and not self.is_game_over()

            row_rect = pygame.Rect(board_rect.left + 4, ry, board_rect.w - 8, row_h)
            pygame.draw.rect(surface, ARCADE_VOID, row_rect)
            pygame.draw.rect(surface, COIN_GOLD if is_active else CRT_SLATE, row_rect, 1)

            pname = self._player_label(pid)
            pcol = ELECTRIC_CYAN if pid == 0 else (ARCADE_MAGENTA if pid == 1 else LASER_GREEN)
            fonts.draw_text(surface, pname, (row_rect.left + 6, row_rect.centery), size="xs", color=pcol, bold=True, align="midleft")

            fx0 = row_rect.left + name_w
            for f in range(self.total_frames):
                cell = pygame.Rect(fx0 + f * fw, ry, fw, row_h)
                pygame.draw.rect(surface, CRT_SLATE, cell, 1)
                # Frame header + roll boxes
                sub_h = row_h // 2
                s_list = syms[f]
                n_slots = len(s_list)
                sw = max(8, fw // n_slots)
                for si, s_val in enumerate(s_list):
                    sr = pygame.Rect(cell.left + si * sw, cell.top, sw, sub_h)
                    pygame.draw.rect(surface, CRT_SLATE, sr, 1)
                    scol = COIN_GOLD if s_val == "X" else (ELECTRIC_CYAN if s_val == "/" else CRISP_WHITE)
                    if s_val:
                        fonts.draw_text(surface, s_val, sr.center, size="xs", color=scol, bold=(s_val in ("X", "/")), align="center")
                val = f_scores[f]
                if val is not None:
                    fonts.draw_text(surface, str(val), (cell.centerx, cell.bottom - sub_h // 2), size="xs", color=LASER_GREEN, bold=True, align="center")

            tot_rect = pygame.Rect(fx0 + self.total_frames * fw, ry, row_rect.right - (fx0 + self.total_frames * fw), row_h)
            pygame.draw.rect(surface, DEEP_CABINET, tot_rect)
            pygame.draw.rect(surface, COIN_GOLD if is_active else CRT_SLATE, tot_rect, 1)
            fonts.draw_text(surface, str(sc.total_score()), tot_rect.center, size="sm", color=COIN_GOLD, bold=True, align="center")

    def _player_label(self, pid: int) -> str:
        if pid == 0:
            return "P1" if self.player_count > 1 else "SOLO"
        if self.session is not None and self.session.is_bot_player(pid):
            return f"BOT{pid}" if self.player_count > 2 else "BOT"
        return f"P{pid + 1}"

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(ARCADE_VOID, self.PLAY_AREA)
        if self.app is None:
            return
        fonts = self.app.fonts

        if self._alley_surf is None:
            self._alley_surf = self._build_alley_surface()

        sx, sy = self.shake.get_offset()
        alley_pos = (self.TOP_GUTTER_RECT.x + sx, self.TOP_GUTTER_RECT.y + sy)
        pygame.draw.rect(surface, CRT_SLATE, pygame.Rect(alley_pos[0] - 2, alley_pos[1] - 2, 608, 196), 1)
        surface.blit(self._alley_surf, alley_pos)

        # Top Status Strip
        draw_panel(surface, pygame.Rect(18, 35, 396, 22), fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
        cur_sc = self.scorers[self.turn]
        fr_lbl = self.t("bowl.frame_status", cur=min(self.total_frames, cur_sc.current_frame + 1), tot=self.total_frames, p=self._player_label(self.turn))
        if self.phase == "game_over":
            if self.player_count == 1:
                status = self.t("bowl.final_score", score=self.scorers[0].total_score())
            elif self.winner is None:
                status = self.t("common.draw")
            elif self.winner == self.local_player_id:
                status = self.t("common.win")
            else:
                status = self.t("common.lose")
            st_col = COIN_GOLD
        elif self.banner_key:
            status = self.t(self.banner_key)
            st_col = self.banner_color
        elif self.phase == "aiming":
            if not self._is_local_turn():
                status = f"{fr_lbl} • {self.t('common.wait_turn')}"
            elif self.aim_step == "position":
                status = f"{fr_lbl} • {self.t('bowl.step_pos')}"
            elif self.aim_step == "aim":
                status = f"{fr_lbl} • {self.t('bowl.step_aim')}"
            else:
                status = f"{fr_lbl} • {self.t('bowl.step_pwr')}"
            st_col = CRISP_WHITE
        else:
            status = fr_lbl
            st_col = ELECTRIC_CYAN
        fonts.draw_text(surface, status, (216, 46), size="xs", color=st_col, bold=True, align="center")

        # Hook Selector Buttons
        for rect, hval, lbl in (
            (self.btn_hook_up, -1, self.t("bowl.hook_up")),
            (self.btn_hook_mid, 0, self.t("bowl.hook_mid")),
            (self.btn_hook_dn, 1, self.t("bowl.hook_dn")),
        ):
            act = self.aim_hook == hval
            draw_panel(surface, rect, fill=CRT_SLATE if act else DEEP_CABINET, border=ELECTRIC_CYAN if act else CRT_SLATE, shadow=False)
            fonts.draw_text(surface, lbl, rect.center, size="xs", color=COIN_GOLD if act else CRISP_WHITE, bold=act, align="center")

        # Draw pins & ball
        for b in self.physics.bodies:
            if b.metadata.get("kind") == "pin":
                self._draw_pin(surface, b, sx, sy)

        ball = self.physics.get_body("ball")
        if ball is not None and ball.active:
            self._draw_ball(surface, int(ball.x + sx), int(ball.y + sy))
        elif self.phase == "aiming":
            self._draw_ball(surface, int(self.START_X + sx), int(self.ball_y + sy))
            # Dotted aim trajectory
            dx = math.cos(self.aim_angle)
            dy = math.sin(self.aim_angle)
            for step in range(1, 16):
                t = step * 18.0
                px = int(self.START_X + dx * t + sx)
                # Subtle curve preview for hook
                py = int(self.ball_y + dy * t + self.aim_hook * 0.00028 * t * t + sy)
                if self.LANE_RECT.top <= py <= self.LANE_RECT.bottom:
                    pygame.draw.rect(surface, COIN_GOLD, (px - 1, py - 1, 3, 3))

            # Power bar overlay near start when in power step
            if self.aim_step == "power":
                pbar = pygame.Rect(24, 102, 16, 112)
                draw_panel(surface, pbar, fill=ARCADE_VOID, border=COIN_GOLD, shadow=False)
                fh = max(2, int((pbar.h - 4) * self.aim_power))
                pcol = LASER_GREEN if self.aim_power < 0.72 else (COIN_GOLD if self.aim_power < 0.90 else NEON_ORANGE)
                pygame.draw.rect(surface, pcol, (pbar.x + 2, pbar.bottom - 2 - fh, pbar.w - 4, fh))

        # Big neon banner overlay for STRIKE / SPARE / GUTTER
        if self.banner_key and self.phase in ("banner", "simulating"):
            b_rect = pygame.Rect(210, 134, 220, 44)
            draw_panel(surface, b_rect, fill=ARCADE_VOID, border=self.banner_color, accent=CRISP_WHITE)
            fonts.draw_text(surface, self.t(self.banner_key), b_rect.center, size="lg", color=self.banner_color, bold=True, align="center")

        self.particles.draw(surface)
        self._draw_scoreboard(surface, fonts)
