"""Comprehensive unit & integration tests for Phase 4 2D Physics Engine & 3 Sports Games."""

from __future__ import annotations

import math
import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.app import App
from core.fonts import FontManager
from core.i18n import I18N
from core.physics_engine import Physics2DEngine, RigidBody2D
from games.billiards import BilliardsGame
from games.bowling import BowlingGame, BowlingScorer
from games.curling import CurlingGame
from games.registry import build_game_registry
from net.client import LanClient
from net.server import LanHostServer
from net.session import GameSession


def _wait_until(pred, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if pred():
            return True
        time.sleep(0.01)
    return False


# ---------------------------------------------------------------------------
# 1. Physics2DEngine Core Tests
# ---------------------------------------------------------------------------
def test_physics_engine_momentum_antitunneling_friction_and_determinism():
    # A. Elastic head-on collision: momentum & kinetic energy conservation (unequal masses)
    eng = Physics2DEngine(fixed_dt=1.0 / 360.0)
    a = RigidBody2D("a", x=100.0, y=100.0, vx=180.0, vy=0.0, radius=10.0, mass=2.0, restitution=1.0, friction=0.0)
    b = RigidBody2D("b", x=160.0, y=100.0, vx=-60.0, vy=0.0, radius=10.0, mass=1.0, restitution=1.0, friction=0.0)
    eng.add_body(a)
    eng.add_body(b)
    p0 = a.mass * a.vx + b.mass * b.vx
    ke0 = 0.5 * a.mass * (a.vx ** 2) + 0.5 * b.mass * (b.vx ** 2)

    events = eng.step_fixed(180)
    assert any(ev.kind == "body" for ev in events)
    p1 = a.mass * a.vx + b.mass * b.vx
    ke1 = 0.5 * a.mass * (a.vx ** 2) + 0.5 * b.mass * (b.vx ** 2)
    assert abs(p1 - p0) < 1e-6
    assert abs(ke1 - ke0) < 1e-3
    assert a.vx < 180.0 and b.vx > 0.0

    # B. Anti-tunneling at extreme speed (5000 px/s) vs WallSegment and thin circle
    eng_fast = Physics2DEngine(fixed_dt=1.0 / 360.0)
    eng_fast.add_wall(300.0, 20.0, 300.0, 200.0, restitution=1.0, wall_id="right_wall")
    bullet = RigidBody2D("bullet", x=50.0, y=100.0, vx=5000.0, vy=0.0, radius=6.5, mass=1.0, restitution=1.0, friction=0.0)
    target = RigidBody2D("target", x=200.0, y=100.0, vx=0.0, vy=0.0, radius=6.5, mass=1.0, restitution=1.0, friction=0.0)
    eng_fast.add_body(bullet)
    eng_fast.add_body(target)
    ev_fast = eng_fast.step_fixed(60)  # 60/360 = 0.167s -> 833px travel!
    assert any(ev.kind == "body" for ev in ev_fast)
    assert any(ev.kind == "wall" for ev in ev_fast)
    assert bullet.x <= 300.0 - bullet.radius + 1e-3
    assert target.x <= 300.0 - target.radius + 1e-3

    # C. Friction clean stop to exact 0.0
    eng_fric = Physics2DEngine(fixed_dt=1.0 / 360.0, stop_threshold=3.5)
    disk = RigidBody2D("d", x=50.0, y=50.0, vx=200.0, vy=40.0, radius=10.0, mass=1.0, friction=80.0)
    eng_fric.add_body(disk)
    eng_fric.step_fixed(360 * 4)
    assert eng_fric.all_stopped()
    assert disk.vx == 0.0 and disk.vy == 0.0

    # D. 100% Determinism across two independent runs
    def _run_sim():
        e = Physics2DEngine(fixed_dt=1.0 / 360.0)
        e.add_rect_walls(0.0, 0.0, 300.0, 200.0, restitution=0.9)
        e.add_body(RigidBody2D(1, 60.0, 100.0, vx=260.0, vy=35.0, radius=8.0, friction=45.0))
        e.add_body(RigidBody2D(2, 160.0, 104.0, vx=0.0, vy=0.0, radius=8.0, friction=45.0))
        e.add_body(RigidBody2D(3, 174.0, 96.0, vx=0.0, vy=0.0, radius=8.0, friction=45.0))
        e.step_fixed(360 * 6)
        return [(b.x, b.y, b.vx, b.vy) for b in e.bodies]

    assert _run_sim() == _run_sim()

    # E. circle_cast ghost-ball accuracy
    eng_ray = Physics2DEngine()
    eng_ray.add_body(RigidBody2D("t", x=200.0, y=100.0, radius=10.0))
    hit = eng_ray.circle_cast(100.0, 100.0, 1.0, 0.0, radius=10.0, max_dist=300.0)
    assert hit is not None and hit.hit_type == "body"
    assert abs(hit.ghost_x - 180.0) < 1e-4 and abs(hit.ghost_y - 100.0) < 1e-4
    assert hit.target_dir is not None and hit.target_dir[0] > 0.99


# ---------------------------------------------------------------------------
# 2. Curling Tests
# ---------------------------------------------------------------------------
def test_curling_hog_back_line_scoring_sweep_hammer_and_ai():
    game = CurlingGame(None, None, None)
    game.reset(seed=42)

    # A. Short shot stopping before Hog Line is removed
    assert game.apply_action(0, {"type": "shoot", "angle": 0.0, "power": 0.0, "curl": 0})[0]
    game.simulate_to_rest()
    assert not game.physics.bodies[-1].active
    assert game.stones_thrown_in_end == 1 and game.turn == 1

    # B. Back line / sideline out-of-bounds removal
    assert game.apply_action(1, {"type": "shoot", "angle": 0.0, "power": 1.0, "curl": 0})[0]
    game.simulate_to_rest()
    assert not game.physics.bodies[-1].active

    # C. Sweeping extends distance traveled compared to identical unswept shot
    g_nosweep = CurlingGame(None, None, None)
    g_nosweep.reset(seed=7)
    g_nosweep.apply_action(0, {"type": "shoot", "angle": 0.0, "power": 0.42, "curl": 0})
    g_nosweep.simulate_to_rest()
    x_nosweep = g_nosweep.physics.bodies[0].x

    g_sweep = CurlingGame(None, None, None)
    g_sweep.reset(seed=7)
    g_sweep.apply_action(0, {"type": "shoot", "angle": 0.0, "power": 0.42, "curl": 0})
    # Step until stone reaches sweep zone, then apply sweep pulses
    for _ in range(360 * 5):
        if g_sweep.phase != "simulating":
            break
        if g_sweep._can_sweep_now() and g_sweep.sweep_timer <= 0.02:
            g_sweep.apply_action(0, {"type": "sweep"})
        g_sweep.physics.step_fixed(1, on_step=g_sweep._on_physics_step)
        if g_sweep.sweep_timer > 0.0:
            g_sweep.sweep_timer = max(0.0, g_sweep.sweep_timer - g_sweep.physics.fixed_dt)
            if g_sweep.sweep_timer == 0.0 and g_sweep.active_stone_id:
                st = g_sweep.physics.get_body(g_sweep.active_stone_id)
                if st is not None:
                    st.friction_scale = 1.0
                    st.curl_scale = 1.0
        if g_sweep.physics.all_stopped():
            g_sweep._finish_delivery()
            break
    x_sweep = g_sweep.physics.bodies[0].x
    assert x_sweep > x_nosweep + 40.0

    # D. End scoring & Hammer transfer (P0 has 2 stones closer than P1's closest)
    game.reset(seed=10)
    game.physics.clear_bodies()
    game.physics.add_body(RigidBody2D("a1", x=game.BUTTON_X + 6.0, y=game.BUTTON_Y, radius=game.STONE_R, metadata={"player": 0}))
    game.physics.add_body(RigidBody2D("a2", x=game.BUTTON_X + 18.0, y=game.BUTTON_Y, radius=game.STONE_R, metadata={"player": 0}))
    game.physics.add_body(RigidBody2D("b1", x=game.BUTTON_X + 26.0, y=game.BUTTON_Y, radius=game.STONE_R, metadata={"player": 1}))
    game.physics.add_body(RigidBody2D("a3", x=game.BUTTON_X + 40.0, y=game.BUTTON_Y, radius=game.STONE_R, metadata={"player": 0}))
    scorer, pts = game.compute_end_score()
    assert scorer == 0 and pts == 2

    # Trigger end resolution on last stone -> P0 scores +2, P1 keeps/gets Hammer
    game.stones_thrown_in_end = game.TOTAL_STONES_PER_END - 1
    game.active_stone_id = None
    game._finish_delivery()
    assert game.scores == [2, 0]
    assert game.hammer_player == 1
    assert game.phase == "end_summary"

    # E. Hard Bot Draw & Takeout actions + LAN sync
    game.reset(seed=11)
    act_draw = game.get_bot_action(0, difficulty="hard")
    assert act_draw is not None and game.apply_action(0, act_draw)[0]
    game.simulate_to_rest()
    # Add an enemy stone right on Button and verify P0 Hard Bot shoots a fast takeout
    game.turn = 0
    game.phase = "aiming"
    game.physics.clear_bodies()
    game.physics.add_body(RigidBody2D("opp", x=game.BUTTON_X, y=game.BUTTON_Y, radius=game.STONE_R, friction=game.BASE_FRICTION, metadata={"player": 1}))
    act_take = game.get_bot_action(0, difficulty="hard")
    assert act_take is not None and act_take["power"] >= 0.8

    srv = LanHostServer("CURL", "curling", "HOST", port=0, max_players=2, enable_discovery=False)
    ok, err = srv.start()
    assert ok, err
    h_sess = GameSession.host("curling", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("curling", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "curling")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        h_game = CurlingGame(None, h_sess, None)
        c_game = CurlingGame(None, c_sess, None)
        h_sess.start_lan_match(h_game)
        c_sess.attach_game(c_game)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        assert h_sess.submit_action({"type": "shoot", "angle": 0.0, "power": 0.5, "curl": 0})
        assert _wait_until(lambda: (c_sess.poll() or True) and len(c_game.physics.bodies) == 1)
    finally:
        c_sess.close()
        h_sess.close()


# ---------------------------------------------------------------------------
# 3. Bowling Tests
# ---------------------------------------------------------------------------
def test_bowling_scorer_classic_games_and_physics():
    # A. Perfect Game (12 strikes = 300)
    sc_perf = BowlingScorer(10)
    for _ in range(12):
        sc_perf.record_roll(10)
    assert sc_perf.is_complete()
    assert sc_perf.total_score() == 300
    assert sc_perf.frame_scores() == [30, 60, 90, 120, 150, 180, 210, 240, 270, 300]

    # B. All Spares (21 rolls of 5 = 150)
    sc_spare = BowlingScorer(10)
    for _ in range(21):
        sc_spare.record_roll(5)
    assert sc_spare.is_complete()
    assert sc_spare.total_score() == 150

    # C. All Gutters (20 rolls of 0 = 0)
    sc_gutter = BowlingScorer(10)
    for _ in range(20):
        sc_gutter.record_roll(0)
    assert sc_gutter.is_complete()
    assert sc_gutter.total_score() == 0

    # D. Mixed Frame 10 (9+1 spare + 10 strike = 20 in frame 10)
    sc_mix = BowlingScorer(10)
    for _ in range(9):
        sc_mix.record_roll(10)
    sc_mix.record_roll(9)
    sc_mix.record_roll(1)
    sc_mix.record_roll(10)
    assert sc_mix.is_complete()
    # Frames 1-7: 7*30 = 210; Frame 8: 10+10+9 = 29 (239); Frame 9: 10+9+1 = 20 (259); Frame 10: 20 -> 279
    assert sc_mix.total_score() == 279

    # E. 5-Frame quick mode (7 strikes = 150)
    sc_5 = BowlingScorer(5)
    for _ in range(7):
        sc_5.record_roll(10)
    assert sc_5.is_complete()
    assert sc_5.total_score() == 150

    # F. Physics: Gutter ball knocks 0 pins; center pocket shot knocks pins & Roll 2 keeps standing pins
    sess = GameSession.offline("bowling", seat_count=1)
    bowl = BowlingGame(None, sess, None)
    assert bowl.player_count == 1
    assert bowl.apply_action(0, {"type": "throw", "y": 96.0, "angle": -0.20, "power": 0.7, "hook": 0})[0]
    bowl.simulate_to_rest()
    assert bowl.in_gutter or bowl.scorers[0].rolls[0] == 0

    bowl.reset(seed=99)
    assert bowl.apply_action(0, {"type": "throw", "y": bowl.PIN_HEAD_Y, "angle": 0.0, "power": 0.85, "hook": 0})[0]
    bowl.simulate_to_rest()
    first_knocked = bowl.scorers[0].rolls[0]
    assert first_knocked >= 6, f"Center shot should knock >= 6 pins, got {first_knocked}"

    # Verify Hard Bot produces valid shot
    bowl.reset(seed=5)
    bot_act = bowl.get_bot_action(0, difficulty="hard")
    assert bot_act is not None and bowl.apply_action(0, bot_act)[0]


# ---------------------------------------------------------------------------
# 4. Billiards (8-Ball Pool) Tests
# ---------------------------------------------------------------------------
def test_billiards_rack_groups_fouls_eight_ball_and_hard_bot():
    pool = BilliardsGame(None, None, None)
    pool.reset(seed=123)

    # A. Initial rack: 16 balls, Ball 1 at apex, Ball 8 at col 2 center, rear corners 1 Solid & 1 Stripe
    assert len(pool.physics.bodies) == 16
    b1 = pool.physics.get_body(1)
    b8 = pool.physics.get_body(8)
    b6 = pool.physics.get_body(6)
    b15 = pool.physics.get_body(15)
    assert b1 is not None and b8 is not None and b6 is not None and b15 is not None
    assert abs(b1.x - pool.FOOT_SPOT_X) < 1e-3 and abs(b1.y - pool.FOOT_SPOT_Y) < 1e-3
    assert abs(b8.y - pool.FOOT_SPOT_Y) < 1e-3 and b8.x > b1.x
    assert pool.group_of(6) == "solid" and pool.group_of(15) == "stripe"

    # B. Group assignment on post-break legal Solid pot & keep turn
    pool.is_break_shot = False
    pool._shot_first_hit = 2
    pool._shot_pocketed = [(2, 0)]
    pool._resolve_shot()
    assert pool.player_groups == {0: "solid", 1: "stripe"}
    assert pool.turn == 0 and not pool.ball_in_hand

    # C. Wrong first hit -> Foul + Opponent Ball-in-Hand
    pool._shot_first_hit = 10  # P0 is solid, hit stripe 10!
    pool._shot_pocketed = []
    pool._resolve_shot()
    assert pool.turn == 1 and pool.ball_in_hand

    # Ball-in-Hand place_cue validation
    assert not pool.apply_action(1, {"type": "place_cue", "x": 10.0, "y": 10.0})[0]
    assert pool.apply_action(1, {"type": "place_cue", "x": 200.0, "y": 188.0})[0]
    assert not pool.ball_in_hand

    # D. No-contact foul -> Ball-in-Hand
    pool._shot_first_hit = None
    pool._shot_pocketed = []
    pool._resolve_shot()
    assert pool.turn == 0 and pool.ball_in_hand

    # E. Early 8-ball pot -> Immediate loss
    pool.reset(seed=5)
    pool.is_break_shot = False
    pool.player_groups = {0: "solid", 1: "stripe"}
    pool.turn = 0
    pool._shot_first_hit = 8
    pool._shot_shooting_eight = False
    pool._shot_pocketed = [(8, 2)]
    pool._resolve_shot()
    assert pool.is_game_over() and pool.get_winner() == 1

    # F. 8-ball pocketed WITH cue scratch after clearing group -> Immediate loss
    pool.reset(seed=6)
    pool.is_break_shot = False
    pool.player_groups = {0: "solid", 1: "stripe"}
    for sid in range(1, 8):
        pool.physics.get_body(sid).active = False
    pool.turn = 0
    pool._shot_first_hit = 8
    pool._shot_shooting_eight = True
    pool._shot_pocketed = [(8, 2), (0, 0)]
    pool._resolve_shot()
    assert pool.is_game_over() and pool.get_winner() == 1

    # G. Clean 8-ball pocket after clearing 7 group balls -> Immediate win!
    pool.reset(seed=7)
    pool.is_break_shot = False
    pool.player_groups = {0: "solid", 1: "stripe"}
    for sid in range(1, 8):
        pool.physics.get_body(sid).active = False
    pool.turn = 0
    pool._shot_first_hit = 8
    pool._shot_shooting_eight = True
    pool._shot_pocketed = [(8, 5)]
    pool._resolve_shot()
    assert pool.is_game_over() and pool.get_winner() == 0

    # H. Hard Bot Ghost-Ball pocketing & Ball-in-Hand straight alignment
    pool.reset(seed=8)
    pool.is_break_shot = False
    pool.player_groups = {0: "solid", 1: "stripe"}
    # Keep only cue ball and solid ball 3 near Top-Right pocket (540, 78)
    for b in pool.physics.bodies:
        if int(b.body_id) not in (0, 3):
            b.active = False
    cue = pool.physics.get_body(0)
    b3 = pool.physics.get_body(3)
    assert cue is not None and b3 is not None
    cue.x, cue.y = 430.0, 145.0
    b3.x, b3.y = 500.0, 102.0
    pool.turn = 0
    act = pool.get_bot_action(0, difficulty="hard")
    assert act is not None and act["type"] == "shoot"
    assert pool.apply_action(0, act)[0]
    pool.simulate_to_rest()
    assert not b3.active, "Hard Bot Ghost-Ball shot should pocket Ball 3 cleanly"

    # Ball-in-Hand placement by Hard Bot aligns straight behind target->pocket
    pool.ball_in_hand = True
    b3.active = True
    b3.x, b3.y = 490.0, 110.0
    place_act = pool.get_bot_action(0, difficulty="hard")
    assert place_act is not None and place_act["type"] == "place_cue"
    assert pool.is_valid_cue_pos(place_act["x"], place_act["y"])

    # I. 2P LAN Host-Client sync
    srv = LanHostServer("POOL", "pool", "HOST", port=0, max_players=2, enable_discovery=False)
    ok, err = srv.start()
    assert ok, err
    h_sess = GameSession.host("pool", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("pool", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "pool")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        h_game = BilliardsGame(None, h_sess, None)
        c_game = BilliardsGame(None, c_sess, None)
        h_sess.start_lan_match(h_game)
        c_sess.attach_game(c_game)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        assert h_sess.submit_action({"type": "shoot", "angle": 0.0, "power": 0.85, "spin": 0})
        assert _wait_until(lambda: (c_sess.poll() or True) and c_game.phase == "simulating")
    finally:
        c_sess.close()
        h_sess.close()


# ---------------------------------------------------------------------------
# 5. Registry, Bilingual Rules Fit & Headless Render Verification
# ---------------------------------------------------------------------------
def test_phase4_registry_i18n_rules_fit_and_headless_render():
    reg = build_game_registry()
    assert reg.implemented_count() >= 16

    pygame.init()
    try:
        app = App()
        fonts = FontManager()
        i18n_vi = I18N("vi")
        i18n_en = I18N("en")
        surf = pygame.Surface((640, 360))

        for gid in ("curling", "bowling", "pool"):
            meta = reg.get(gid)
            assert meta is not None and meta.implemented and meta.game_cls is not None

            for lang_mgr in (i18n_vi, i18n_en):
                rules = lang_mgr.t(meta.rules_key)
                assert rules != meta.rules_key and rules != lang_mgr.t(meta.desc_key)
                wrapped = fonts.wrap_text(rules, 424, size="sm")
                assert len(wrapped) <= 12, f"{gid} ({lang_mgr.lang}) rules wrapped to {len(wrapped)} lines"

            sess = GameSession.offline(gid, seat_count=2)
            game = meta.game_cls(app, sess, meta)
            app.i18n.set_lang("vi")
            game.update(0.05)
            game.draw(surf)
            app.i18n.set_lang("en")
            game.draw(surf)
    finally:
        pygame.quit()
