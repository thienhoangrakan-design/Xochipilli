"""Deterministic 2D circle physics engine with fixed-timestep sub-stepping and raycasting."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class RigidBody2D:
    """2D circular rigid body for top-down arcade sports simulations."""

    body_id: str | int
    x: float
    y: float
    vx: float = 0.0
    vy: float = 0.0
    radius: float = 8.0
    mass: float = 1.0
    restitution: float = 0.9
    friction: float = 0.0
    linear_damping: float = 0.0
    active: bool = True
    curl_force: float = 0.0
    friction_scale: float = 1.0
    curl_scale: float = 1.0
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def speed(self) -> float:
        return math.hypot(self.vx, self.vy)

    @property
    def inv_mass(self) -> float:
        return 0.0 if self.mass <= 0.0 else 1.0 / self.mass

    def is_moving(self, threshold: float = 3.5) -> bool:
        return self.active and self.inv_mass > 0.0 and self.speed > threshold

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.body_id,
            "x": round(self.x, 3),
            "y": round(self.y, 3),
            "vx": round(self.vx, 3),
            "vy": round(self.vy, 3),
            "active": bool(self.active),
            "curl": round(self.curl_force, 3),
            "f_scale": round(self.friction_scale, 3),
            "c_scale": round(self.curl_scale, 3),
            "meta": dict(self.metadata),
        }

    def apply_dict(self, data: dict[str, Any]) -> None:
        self.x = float(data.get("x", self.x))
        self.y = float(data.get("y", self.y))
        self.vx = float(data.get("vx", self.vx))
        self.vy = float(data.get("vy", self.vy))
        self.active = bool(data.get("active", self.active))
        self.curl_force = float(data.get("curl", self.curl_force))
        self.friction_scale = float(data.get("f_scale", self.friction_scale))
        self.curl_scale = float(data.get("c_scale", self.curl_scale))
        meta = data.get("meta")
        if isinstance(meta, dict):
            self.metadata = dict(meta)


@dataclass
class WallSegment:
    """Line-segment collider (used for billiards cushions, pocket jaws, and lane rails)."""

    x1: float
    y1: float
    x2: float
    y2: float
    restitution: float = 0.85
    wall_id: str = ""

    def closest_point(self, px: float, py: float) -> tuple[float, float, float]:
        """Return (closest_x, closest_y, t in [0, 1]) on this segment to (px, py)."""
        dx = self.x2 - self.x1
        dy = self.y2 - self.y1
        len_sq = dx * dx + dy * dy
        if len_sq <= 1e-12:
            return self.x1, self.y1, 0.0
        t = ((px - self.x1) * dx + (py - self.y1) * dy) / len_sq
        if t < 0.0:
            t = 0.0
        elif t > 1.0:
            t = 1.0
        return self.x1 + dx * t, self.y1 + dy * t, t


@dataclass
class CollisionEvent:
    """Collision record emitted during simulation for SFX and particle bursts."""

    kind: str  # "body" | "wall"
    body_a: RigidBody2D
    body_b: RigidBody2D | None
    wall: WallSegment | None
    impact_speed: float
    x: float
    y: float


@dataclass
class RaycastHit:
    """First obstacle hit by a circle cast (ghost-ball aim preview & AI)."""

    hit_type: str  # "body" | "wall"
    distance: float
    ghost_x: float
    ghost_y: float
    hit_x: float
    hit_y: float
    normal_x: float
    normal_y: float
    body: RigidBody2D | None = None
    wall: WallSegment | None = None
    target_dir: tuple[float, float] | None = None
    deflect_dir: tuple[float, float] | None = None


def _ray_circle(
    ox: float,
    oy: float,
    ux: float,
    uy: float,
    cx: float,
    cy: float,
    radius: float,
) -> float | None:
    """Return smallest non-negative ray hit distance t against circle, or None."""
    ocx = ox - cx
    ocy = oy - cy
    b = ocx * ux + ocy * uy
    c = ocx * ocx + ocy * ocy - radius * radius
    if c <= 0.0:
        # Origin already touching/inside expanded circle
        return 0.0 if b < 0.0 else None
    disc = b * b - c
    if disc < 0.0:
        return None
    t = -b - math.sqrt(disc)
    return t if t >= 0.0 else None


def _ray_segment(
    ox: float,
    oy: float,
    ux: float,
    uy: float,
    ax: float,
    ay: float,
    bx: float,
    by: float,
) -> float | None:
    """Return non-negative ray hit distance t against segment AB, or None."""
    sx = bx - ax
    sy = by - ay
    denom = ux * sy - uy * sx
    if abs(denom) <= 1e-12:
        return None
    qpx = ax - ox
    qpy = ay - oy
    t = (qpx * sy - qpy * sx) / denom
    u = (qpx * uy - qpy * ux) / denom
    if t >= 0.0 and 0.0 <= u <= 1.0:
        return t
    return None


class Physics2DEngine:
    """Deterministic 2D circle physics engine with anti-tunneling sub-stepping."""

    def __init__(
        self,
        fixed_dt: float = 1.0 / 360.0,
        max_dt: float = 0.05,
        stop_threshold: float = 3.5,
    ) -> None:
        self.fixed_dt = float(fixed_dt)
        self.max_dt = float(max_dt)
        self.stop_threshold = float(stop_threshold)
        self.bodies: list[RigidBody2D] = []
        self.walls: list[WallSegment] = []
        self._accum: float = 0.0

    def add_body(self, body: RigidBody2D) -> RigidBody2D:
        self.bodies.append(body)
        return body

    def remove_body(self, body_id: str | int) -> None:
        self.bodies = [b for b in self.bodies if b.body_id != body_id]

    def get_body(self, body_id: str | int) -> RigidBody2D | None:
        for b in self.bodies:
            if b.body_id == body_id:
                return b
        return None

    def clear_bodies(self) -> None:
        self.bodies.clear()

    def clear_walls(self) -> None:
        self.walls.clear()

    def clear(self) -> None:
        self.bodies.clear()
        self.walls.clear()
        self._accum = 0.0

    def add_wall(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        restitution: float = 0.85,
        wall_id: str = "",
    ) -> WallSegment:
        seg = WallSegment(x1, y1, x2, y2, restitution=restitution, wall_id=wall_id)
        self.walls.append(seg)
        return seg

    def add_rect_walls(
        self,
        left: float,
        top: float,
        right: float,
        bottom: float,
        restitution: float = 0.85,
        prefix: str = "bound",
    ) -> list[WallSegment]:
        return [
            self.add_wall(left, top, right, top, restitution=restitution, wall_id=f"{prefix}_top"),
            self.add_wall(right, top, right, bottom, restitution=restitution, wall_id=f"{prefix}_right"),
            self.add_wall(right, bottom, left, bottom, restitution=restitution, wall_id=f"{prefix}_bottom"),
            self.add_wall(left, bottom, left, top, restitution=restitution, wall_id=f"{prefix}_left"),
        ]

    def all_stopped(self, threshold: float | None = None) -> bool:
        thr = self.stop_threshold if threshold is None else float(threshold)
        for b in self.bodies:
            if b.active and b.inv_mass > 0.0 and b.speed > thr:
                return False
        return True

    def update(
        self,
        dt: float,
        on_step: Callable[[list[CollisionEvent]], None] | None = None,
    ) -> list[CollisionEvent]:
        """Advance physics using a clamped fixed-timestep accumulator."""
        clamped = min(max(0.0, float(dt)), self.max_dt)
        self._accum += clamped
        all_events: list[CollisionEvent] = []
        while self._accum >= self.fixed_dt:
            self._accum -= self.fixed_dt
            all_events.extend(self._step_single(self.fixed_dt, on_step=on_step))
        return all_events

    def step_fixed(
        self,
        steps: int = 1,
        on_step: Callable[[list[CollisionEvent]], None] | None = None,
    ) -> list[CollisionEvent]:
        """Execute an exact number of fixed_dt steps (deterministic headless stepping)."""
        all_events: list[CollisionEvent] = []
        for _ in range(max(0, int(steps))):
            all_events.extend(self._step_single(self.fixed_dt, on_step=on_step))
        return all_events

    def _step_single(
        self,
        h: float,
        on_step: Callable[[list[CollisionEvent]], None] | None = None,
    ) -> list[CollisionEvent]:
        active_dyn = [b for b in self.bodies if b.active and b.inv_mass > 0.0]
        if not active_dyn:
            return []

        max_speed = max(b.speed for b in active_dyn)
        min_r = min(max(1.0, b.radius) for b in active_dyn)
        max_disp = max_speed * h
        safe_disp = min_r * 0.35
        micro = 1 if max_disp <= safe_disp else min(64, int(math.ceil(max_disp / safe_disp)))
        sub_dt = h / micro

        emitted: list[CollisionEvent] = []
        for _ in range(micro):
            step_events: list[CollisionEvent] = []

            # 1. Lateral curl steering (energy-preserving) & position integration
            for b in self.bodies:
                if not b.active or b.inv_mass <= 0.0:
                    continue
                spd = b.speed
                if b.curl_force != 0.0 and spd > self.stop_threshold:
                    ux = b.vx / spd
                    uy = b.vy / spd
                    lat = b.curl_force * b.curl_scale * sub_dt
                    nvx = b.vx + (-uy) * lat
                    nvy = b.vy + ux * lat
                    nspd = math.hypot(nvx, nvy)
                    if nspd > 1e-9:
                        b.vx = nvx * (spd / nspd)
                        b.vy = nvy * (spd / nspd)
                b.x += b.vx * sub_dt
                b.y += b.vy * sub_dt

            # 2. Circle-Circle collisions
            n = len(self.bodies)
            for i in range(n):
                a = self.bodies[i]
                if not a.active:
                    continue
                for j in range(i + 1, n):
                    b = self.bodies[j]
                    if not b.active:
                        continue
                    total_inv = a.inv_mass + b.inv_mass
                    if total_inv <= 0.0:
                        continue
                    dx = b.x - a.x
                    dy = b.y - a.y
                    r_sum = a.radius + b.radius
                    dist_sq = dx * dx + dy * dy
                    if dist_sq >= r_sum * r_sum:
                        continue

                    dist = math.sqrt(dist_sq)
                    if dist > 1e-9:
                        nx = dx / dist
                        ny = dy / dist
                    else:
                        nx = 1.0
                        ny = 0.0

                    # Positional separation
                    pen = r_sum - dist
                    a.x -= nx * pen * (a.inv_mass / total_inv)
                    a.y -= ny * pen * (a.inv_mass / total_inv)
                    b.x += nx * pen * (b.inv_mass / total_inv)
                    b.y += ny * pen * (b.inv_mass / total_inv)

                    # Relative normal velocity impulse
                    rvn = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
                    if rvn < 0.0:
                        e = min(a.restitution, b.restitution)
                        imp = -(1.0 + e) * rvn / total_inv
                        a.vx -= imp * a.inv_mass * nx
                        a.vy -= imp * a.inv_mass * ny
                        b.vx += imp * b.inv_mass * nx
                        b.vy += imp * b.inv_mass * ny
                        cx = a.x + nx * a.radius
                        cy = a.y + ny * a.radius
                        step_events.append(
                            CollisionEvent(
                                kind="body",
                                body_a=a,
                                body_b=b,
                                wall=None,
                                impact_speed=-rvn,
                                x=cx,
                                y=cy,
                            )
                        )

            # 3. Circle-WallSegment collisions
            for b in self.bodies:
                if not b.active or b.inv_mass <= 0.0:
                    continue
                for wall in self.walls:
                    cx, cy, _ = wall.closest_point(b.x, b.y)
                    dx = b.x - cx
                    dy = b.y - cy
                    dist_sq = dx * dx + dy * dy
                    if dist_sq >= b.radius * b.radius:
                        continue
                    dist = math.sqrt(dist_sq)
                    if dist > 1e-9:
                        nx = dx / dist
                        ny = dy / dist
                    else:
                        wx = wall.x2 - wall.x1
                        wy = wall.y2 - wall.y1
                        wlen = math.hypot(wx, wy) or 1.0
                        nx = -wy / wlen
                        ny = wx / wlen
                    pen = b.radius - dist
                    b.x += nx * pen
                    b.y += ny * pen

                    vn = b.vx * nx + b.vy * ny
                    if vn < 0.0:
                        e = min(b.restitution, wall.restitution)
                        b.vx -= (1.0 + e) * vn * nx
                        b.vy -= (1.0 + e) * vn * ny
                        step_events.append(
                            CollisionEvent(
                                kind="wall",
                                body_a=b,
                                body_b=None,
                                wall=wall,
                                impact_speed=-vn,
                                x=cx,
                                y=cy,
                            )
                        )

            # 4. Friction & clean stop
            for b in self.bodies:
                if not b.active or b.inv_mass <= 0.0:
                    continue
                eff_fric = b.friction * b.friction_scale
                if eff_fric <= 0.0 and b.linear_damping <= 0.0:
                    continue
                spd = b.speed
                if spd <= 0.0:
                    continue
                new_spd = spd * max(0.0, 1.0 - b.linear_damping * sub_dt) - eff_fric * sub_dt
                if new_spd <= self.stop_threshold:
                    b.vx = 0.0
                    b.vy = 0.0
                else:
                    ratio = new_spd / spd
                    b.vx *= ratio
                    b.vy *= ratio

            if step_events:
                emitted.extend(step_events)
            if on_step is not None:
                on_step(step_events)

        return emitted

    def circle_cast(
        self,
        x: float,
        y: float,
        dx: float,
        dy: float,
        radius: float,
        max_dist: float = 800.0,
        ignore_ids: set[str | int] | None = None,
    ) -> RaycastHit | None:
        """Cast a circle of given radius along (dx, dy) and return the earliest hit."""
        dlen = math.hypot(dx, dy)
        if dlen <= 1e-9:
            return None
        ux = dx / dlen
        uy = dy / dlen
        ignored = ignore_ids or set()

        best_t = max_dist
        best_hit: RaycastHit | None = None

        # Check bodies
        for b in self.bodies:
            if not b.active or b.body_id in ignored:
                continue
            r_comb = radius + b.radius
            t = _ray_circle(x, y, ux, uy, b.x, b.y, r_comb)
            if t is not None and t < best_t:
                best_t = t
                gx = x + ux * t
                gy = y + uy * t
                nx = (gx - b.x) / max(1e-9, r_comb)
                ny = (gy - b.y) / max(1e-9, r_comb)
                tx, ty = -ny, nx
                if ux * tx + uy * ty < 0.0:
                    tx, ty = -tx, -ty
                best_hit = RaycastHit(
                    hit_type="body",
                    distance=t,
                    ghost_x=gx,
                    ghost_y=gy,
                    hit_x=b.x + nx * b.radius,
                    hit_y=b.y + ny * b.radius,
                    normal_x=nx,
                    normal_y=ny,
                    body=b,
                    wall=None,
                    target_dir=(-nx, -ny),
                    deflect_dir=(tx, ty),
                )

        # Check wall capsules (offset parallel lines + endpoint circles)
        for wall in self.walls:
            wx = wall.x2 - wall.x1
            wy = wall.y2 - wall.y1
            wlen = math.hypot(wx, wy)
            if wlen <= 1e-9:
                continue
            wnx = -wy / wlen
            wny = wx / wlen

            candidates: list[tuple[float, float, float, bool]] = []
            for sign in (1.0, -1.0):
                ox1 = wall.x1 + wnx * radius * sign
                oy1 = wall.y1 + wny * radius * sign
                ox2 = wall.x2 + wnx * radius * sign
                oy2 = wall.y2 + wny * radius * sign
                t = _ray_segment(x, y, ux, uy, ox1, oy1, ox2, oy2)
                if t is not None:
                    candidates.append((t, wnx * sign, wny * sign, False))
            for ex, ey in ((wall.x1, wall.y1), (wall.x2, wall.y2)):
                t = _ray_circle(x, y, ux, uy, ex, ey, radius)
                if t is not None:
                    candidates.append((t, ex, ey, True))

            for t, val1, val2, is_ep in candidates:
                if t < best_t:
                    best_t = t
                    gx = x + ux * t
                    gy = y + uy * t
                    if is_ep:
                        nx = (gx - val1) / max(1e-9, radius)
                        ny = (gy - val2) / max(1e-9, radius)
                        hx, hy = val1, val2
                    else:
                        nx, ny = val1, val2
                        if ux * nx + uy * ny > 0.0:
                            nx, ny = -nx, -ny
                        hx = gx - nx * radius
                        hy = gy - ny * radius
                    vn = ux * nx + uy * ny
                    rx = ux - 2.0 * vn * nx
                    ry = uy - 2.0 * vn * ny
                    best_hit = RaycastHit(
                        hit_type="wall",
                        distance=t,
                        ghost_x=gx,
                        ghost_y=gy,
                        hit_x=hx,
                        hit_y=hy,
                        normal_x=nx,
                        normal_y=ny,
                        body=None,
                        wall=wall,
                        target_dir=None,
                        deflect_dir=(rx, ry),
                    )

        return best_hit

    def snapshot(self) -> list[dict[str, Any]]:
        return [b.to_dict() for b in self.bodies]

    def apply_snapshot(self, items: list[dict[str, Any]]) -> None:
        by_id = {str(b.body_id): b for b in self.bodies}
        for item in items:
            bid = str(item.get("id"))
            body = by_id.get(bid)
            if body is not None:
                body.apply_dict(item)
