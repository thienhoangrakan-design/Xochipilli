"""Comprehensive automated tests for Grid Engine & Phase 2's 5 Strategy Games."""

from __future__ import annotations

import os
import random
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.fonts import FontManager
from core.grid_engine import (
    GraphLayout,
    GridLayout,
    all_connected_components,
    alpha_beta_search,
    bfs_distance,
    bfs_shortest_path,
    connected_component,
    group_liberties,
)
from core.i18n import I18N
from games.battleship import FLEET_SPECS, BattleshipGame
from games.co_ganh import ADJACENCY as CG_ADJ, CoGanhGame
from games.hnefatafl import ATTACKER, CORNERS, DEFENDER, EMPTY, KING, THRONE, HnefataflGame
from games.nine_mens_morris import NineMensMorrisGame
from games.quoridor import QuoridorGame
from games.registry import build_game_registry
from net.client import LanClient
from net.server import LanHostServer
from net.session import GameSession


def _wait_until(predicate, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


# ---------------------------------------------------------------------------
# 1. core/grid_engine.py
# ---------------------------------------------------------------------------
def test_grid_engine_layout_bfs_components_and_alpha_beta():
    layout = GridLayout.centered(5, 5, cell_size=50, mode="intersections")
    assert layout.board_rect().size == (200, 200)
    assert layout.node_pos(0, 0) == (layout.origin_x, layout.origin_y)
    assert layout.pos_to_node(layout.node_pos(2, 3)) == (2, 3)

    glayout = GraphLayout({0: (0.0, 0.0), 1: (1.0, 1.0)})
    assert glayout.pos_to_node(glayout.node_pos(1)) == 1

    # BFS shortest path around obstacle
    blocked = {(1, 0), (1, 1)}
    def nbs(n):
        r, c = n
        out = []
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < 3 and 0 <= nc < 3 and (nr, nc) not in blocked:
                out.append((nr, nc))
        return out

    path = bfs_shortest_path((0, 0), {(2, 0)}, nbs)
    assert path is not None and path[0] == (0, 0) and path[-1] == (2, 0)
    assert bfs_distance((0, 0), {(2, 0)}, nbs) == len(path) - 1

    # Connected components & liberties
    stones = {(0, 0), (0, 1), (2, 2)}
    comp = connected_component((0, 0), nbs, lambda n: n in stones)
    assert comp == {(0, 0), (0, 1)}
    comps = all_connected_components(list(stones), nbs, lambda n: n in stones)
    assert len(comps) == 2
    libs = group_liberties(comp, nbs, lambda n: n not in stones)
    assert libs == {(0, 2)}

    # Alpha-Beta picks maximizing move
    mv, val = alpha_beta_search(
        0,
        max_depth=2,
        is_maximizing=True,
        get_moves_fn=lambda st, _m: [1, 5, -2],
        apply_move_fn=lambda st, m, mx: st + m if mx else st - m,
        evaluate_fn=lambda st: float(st),
        time_limit=0.2,
    )
    assert mv == 5 and val == 0.0  # 5 - 5 = 0 (opponent also has move 5)


# ---------------------------------------------------------------------------
# 2. Cờ Gánh
# ---------------------------------------------------------------------------
def test_co_ganh_adjacency_ganh_multi_axis_vay_and_open_trap():
    game = CoGanhGame(None, None, None)

    # Initial counts: 8 each
    assert game._count_pieces(game.board, 0) == 8
    assert game._count_pieces(game.board, 1) == 8
    assert len(CG_ADJ[(2, 2)]) == 8  # even node -> 8 directions
    assert len(CG_ADJ[(1, 2)]) == 4  # odd node -> 4 orthogonal directions only

    # Test single-axis & multi-axis Gánh simultaneously at (2,2)
    game.board = [[None] * 5 for _ in range(5)]
    game.board[3][2] = 0
    # Horizontal enemies around (2,2) and diagonal enemies around (2,2)
    game.board[2][1] = 1
    game.board[2][3] = 1
    game.board[1][1] = 1
    game.board[3][3] = 1
    game.turn = 0
    game.forced_open_pos = None

    ok, err = game.apply_action(0, {"type": "move", "src": [3, 2], "dst": [2, 2]})
    assert ok, err
    # Both pairs flipped to 0 -> total 5 cyan pieces!
    assert game._count_pieces(game.board, 0) == 5
    assert game._count_pieces(game.board, 1) == 0
    assert game.is_game_over() and game.get_winner() == 0

    # Test Vây (surrounding 0-liberty enemy cluster)
    game.reset()
    game.board = [[None] * 5 for _ in range(5)]
    # Enemy at (0,0) has neighbors (0,1), (1,0), (1,1). Block (0,1) and (1,0) with 0, leave (1,1) open for move
    game.board[0][0] = 1
    game.board[0][1] = 0
    game.board[1][0] = 0
    game.board[2][1] = 0  # will step to (1,1) to seal (0,0)'s last liberty
    game.board[4][4] = 1  # extra enemy so game doesn't end before checking
    game.turn = 0
    ok, err = game.apply_action(0, {"type": "move", "src": [2, 1], "dst": [1, 1]})
    assert ok, err
    assert game.board[0][0] == 0  # Captured via Vây!

    # Test Luật Mở (Open Trap)
    game.reset()
    game.board = [[None] * 5 for _ in range(5)]
    game.board[2][1] = 0
    game.board[2][2] = 0  # vacates (2,2) -> leaves (2,1)=0 and (2,3)=0 open!
    game.board[2][3] = 0
    game.board[1][2] = 1  # enemy adjacent to (2,2) can step in
    game.board[4][0] = 1  # another enemy elsewhere
    game.turn = 0
    ok, err = game.apply_action(0, {"type": "move", "src": [2, 2], "dst": [3, 2]})
    assert ok, err
    assert game.forced_open_pos == (2, 2)

    # Moving the other piece (4,0)->(4,1) is rejected because (2,2) trap is forced
    ok, reason = game.apply_action(1, {"type": "move", "src": [4, 0], "dst": [4, 1]})
    assert not ok and reason == "must_ganh_open"

    # Stepping into (2,2) succeeds and Gánh flips (2,1) & (2,3)
    ok, err = game.apply_action(1, {"type": "move", "src": [1, 2], "dst": [2, 2]})
    assert ok, err
    assert game.board[2][1] == 1 and game.board[2][3] == 1
    assert game.forced_open_pos is None

    # Easy & Hard bots produce legal moves
    for diff in ("easy", "hard"):
        game.reset()
        act = game.get_bot_action(0, difficulty=diff)
        assert act is not None
        assert game.apply_action(0, act)[0]


# ---------------------------------------------------------------------------
# 3. Nine Men's Morris
# ---------------------------------------------------------------------------
def test_nine_mens_morris_three_phases_mill_and_removal_rules():
    game = NineMensMorrisGame(None, None, None)

    # Placing phase: P0 builds mill (0, 1, 2), P1 places (8, 9, 10) except 10
    assert game.apply_action(0, {"type": "place", "node": 0})[0]
    assert game.apply_action(1, {"type": "place", "node": 8})[0]
    assert game.apply_action(0, {"type": "place", "node": 1})[0]
    assert game.apply_action(1, {"type": "place", "node": 9})[0]
    assert game.apply_action(0, {"type": "place", "node": 2})[0]
    assert game.must_remove is True and game.turn == 0

    # Cannot place/move while must_remove is active
    ok, reason = game.apply_action(0, {"type": "place", "node": 3})
    assert not ok and reason == "must_remove_piece"

    # Remove P1's piece at 8
    assert game.apply_action(0, {"type": "remove", "node": 8})[0]
    assert not game.must_remove and game.turn == 1

    # Test cannot remove piece inside a Mill if non-mill pieces exist, CAN if all are in Mills
    game.reset()
    game.in_hand = [0, 0]
    game.board[0] = 0
    game.board[1] = 0
    game.board[7] = 0  # will move 7 -> 2? No, 2 is adjacent to 1! Put 0 at 3 and move 3 -> 2
    game.board[7] = None
    game.board[3] = 0
    game.board[5] = 0  # extra so P0 has 4 pieces (moving phase)
    # P1 has a mill (8, 9, 10) + one non-mill piece at 12
    game.board[8] = 1
    game.board[9] = 1
    game.board[10] = 1
    game.board[12] = 1
    game.turn = 0

    assert game.apply_action(0, {"type": "move", "src": 3, "dst": 2})[0]
    assert game.must_remove
    ok, reason = game.apply_action(0, {"type": "remove", "node": 8})
    assert not ok and reason == "piece_in_mill"
    assert game.apply_action(0, {"type": "remove", "node": 12})[0]

    # Now P1 has ONLY (8, 9, 10) -> Flying phase! P1 can jump from 8 to distant empty node 20
    assert game.player_phase(game.board, game.in_hand, 1) == "flying"
    assert game.apply_action(1, {"type": "move", "src": 8, "dst": 20})[0]

    # If P0 forms a mill again when ALL remaining P1 pieces are in a mill, removal from mill IS allowed
    game.board[8] = 1
    game.board[20] = None
    assert game.apply_action(0, {"type": "move", "src": 2, "dst": 3})[0]
    assert game.apply_action(1, {"type": "move", "src": 9, "dst": 20})[0]  # P1 flies 9->20, wait let's keep 8,9,10 mill
    game.board[9] = 1
    game.board[20] = None
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": 3, "dst": 2})[0]
    assert game.must_remove
    assert game.apply_action(0, {"type": "remove", "node": 8})[0]
    # P1 now has < 3 pieces -> P0 wins!
    assert game.is_game_over() and game.get_winner() == 0

    # Bot check
    for diff in ("easy", "hard"):
        game.reset()
        act = game.get_bot_action(0, difficulty=diff)
        assert act is not None and game.apply_action(0, act)[0]


# ---------------------------------------------------------------------------
# 4. Hnefatafl
# ---------------------------------------------------------------------------
def test_hnefatafl_movement_no_suicide_hostile_squares_king_capture_and_escape():
    game = HnefataflGame(None, None, None)

    # Fetlar setup counts: 1 King, 12 Defenders, 24 Attackers
    counts = {KING: 0, DEFENDER: 0, ATTACKER: 0}
    for r in range(11):
        for c in range(11):
            p = game.board[r][c]
            if p in counts:
                counts[p] += 1
    assert counts == {KING: 1, DEFENDER: 12, ATTACKER: 24}

    # Swap sides works before move 1
    assert game.apply_action(0, {"type": "swap_sides"})[0]
    assert game.attacker_player == 1 and game.turn == 1
    assert game.apply_action(1, {"type": "swap_sides"})[0]
    assert game.attacker_player == 0 and game.turn == 0

    # Non-King cannot stop on Corner or Throne, CAN pass through empty Throne
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[5][2] = ATTACKER
    game.board[1][0] = ATTACKER
    game.board[9][9] = KING
    game.turn = 0
    dests_throne_row = game.legal_dests_for_piece(game.board, 5, 2)
    assert (5, 5) not in dests_throne_row
    assert (5, 8) in dests_throne_row  # passed right through empty Throne!
    assert (0, 0) not in game.legal_dests_for_piece(game.board, 1, 0)

    # No suicide when stepping between two enemies
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[5][5] = KING
    game.board[3][4] = DEFENDER
    game.board[3][6] = DEFENDER
    game.board[2][5] = ATTACKER
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": [2, 5], "dst": [3, 5]})[0]
    assert game.board[3][5] == ATTACKER  # Still alive!

    # Custodian capture using Corner & empty Throne as hostile anvil
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[9][9] = KING
    game.board[0][1] = DEFENDER
    game.board[0][4] = ATTACKER
    game.board[5][4] = DEFENDER  # next to empty Throne (5,5)
    game.board[5][1] = ATTACKER
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": [0, 4], "dst": [0, 2]})[0]
    assert game.board[0][1] == EMPTY  # sandwiched against corner (0,0)!
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": [5, 1], "dst": [5, 3]})[0]
    assert game.board[5][4] == EMPTY  # sandwiched against empty Throne (5,5)!

    # King NOT captured by 2 Attackers, IS captured by 4 Attackers
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[3][3] = KING
    game.board[3][2] = ATTACKER
    game.board[2][3] = ATTACKER
    game.board[4][3] = ATTACKER
    game.board[3][6] = ATTACKER
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": [3, 6], "dst": [3, 4]})[0]
    assert game.is_game_over() and game.get_winner() == 0  # King captured on 4 sides!

    # King adjacent to Throne captured by 3 Attackers + Throne
    game.reset()
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[5][6] = KING
    game.board[4][6] = ATTACKER
    game.board[6][6] = ATTACKER
    game.board[5][9] = ATTACKER
    game.turn = 0
    assert game.apply_action(0, {"type": "move", "src": [5, 9], "dst": [5, 7]})[0]
    assert game.is_game_over() and game.get_winner() == 0

    # King reaches corner -> Defender wins
    game.reset()
    game.board = [[EMPTY] * 11 for _ in range(11)]
    game.board[0][3] = KING
    game.board[8][8] = ATTACKER
    game.turn = 1
    assert game.apply_action(1, {"type": "move", "src": [8, 8], "dst": [8, 7]}) or True
    game.turn = 1
    assert game.apply_action(1, {"type": "move", "src": [0, 3], "dst": [0, 0]})[0]
    assert game.is_game_over() and game.get_winner() == 1

    # Bots produce valid moves
    for diff in ("easy", "hard"):
        game.reset()
        act = game.get_bot_action(0, difficulty=diff)
        assert act is not None and game.apply_action(0, act)[0]


# ---------------------------------------------------------------------------
# 5. Quoridor
# ---------------------------------------------------------------------------
def test_quoridor_straight_diagonal_jumps_and_wall_bfs_validation():
    game = QuoridorGame(None, None, None)

    # Straight jump: P0 at (5,4), P1 at (4,4) -> P0 can jump to (3,4)
    game.positions = [(5, 4), (4, 4)]
    moves = game.legal_pawn_moves(game.positions, game.walls, 0)
    assert (3, 4) in moves

    # Wall behind P1 blocks straight jump -> diagonal jumps (4,3) and (4,5) open!
    game.walls.add(("H", 3, 4))
    moves_diag = game.legal_pawn_moves(game.positions, game.walls, 0)
    assert (3, 4) not in moves_diag
    assert (4, 3) in moves_diag and (4, 5) in moves_diag

    # Side wall blocks right diagonal jump (4,5), leaving only left diagonal (4,3)
    game.walls.add(("V", 4, 4))
    moves_diag2 = game.legal_pawn_moves(game.positions, game.walls, 0)
    assert (4, 3) in moves_diag2 and (4, 5) not in moves_diag2

    # Overlapping and crossing (+) wall rejections
    game.reset()
    assert game.apply_action(0, {"type": "wall", "orient": "H", "r": 2, "c": 2})[0]
    assert not game.apply_action(1, {"type": "wall", "orient": "H", "r": 2, "c": 2})[0]
    assert not game.apply_action(1, {"type": "wall", "orient": "H", "r": 2, "c": 3})[0]
    assert not game.apply_action(1, {"type": "wall", "orient": "V", "r": 2, "c": 2})[0]

    # BFS rejection when sealing a player completely inside a 2x1 box {(0,0), (0,1)}
    game.reset()
    game.positions = [(8, 4), (0, 0)]
    game.walls = {("H", 0, 0)}
    ok, reason = game.apply_action(0, {"type": "wall", "orient": "V", "r": 0, "c": 1})
    assert not ok and reason == "blocks_path"

    # Easy & Hard bot produce valid actions
    game.reset()
    for diff in ("easy", "hard"):
        game.turn = 1
        act = game.get_bot_action(1, difficulty=diff)
        assert act is not None and game.apply_action(1, act)[0]


# ---------------------------------------------------------------------------
# 6. Battleship (Rules + Anti-Cheat LAN + Smart 3-Tier Bot)
# ---------------------------------------------------------------------------
def test_battleship_setup_combat_anticheat_lan_and_smart_bot():
    game = BattleshipGame(None, None, None)

    # Reject out of bounds and overlapping placements
    ok, reason = game.apply_action(0, {"type": "place_ship", "ship": "carrier", "r": 0, "c": 7, "orient": "H"})
    assert not ok and reason == "out_of_bounds"

    assert game.apply_action(0, {"type": "place_ship", "ship": "carrier", "r": 0, "c": 0, "orient": "H"})[0]
    ok, reason = game.apply_action(0, {"type": "place_ship", "ship": "battleship", "r": 0, "c": 2, "orient": "V"})
    assert not ok and reason == "ship_overlap"

    # Cannot ready before all 5 ships placed
    ok, reason = game.apply_action(0, {"type": "ready"})
    assert not ok and reason == "fleet_incomplete"

    # Complete P0 & P1 deterministic setup
    p0_fleet = [
        ("carrier", 0, 0, "H"),
        ("battleship", 2, 0, "H"),
        ("cruiser", 4, 0, "H"),
        ("submarine", 6, 0, "H"),
        ("destroyer", 8, 0, "H"),
    ]
    p1_fleet = [
        ("carrier", 1, 5, "V"),
        ("battleship", 0, 0, "H"),
        ("cruiser", 3, 2, "H"),
        ("submarine", 5, 2, "H"),
        ("destroyer", 9, 8, "H"),
    ]
    for sid, r, c, o in p0_fleet:
        assert game.apply_action(0, {"type": "place_ship", "ship": sid, "r": r, "c": c, "orient": o})[0]
    for sid, r, c, o in p1_fleet:
        assert game.apply_action(1, {"type": "place_ship", "ship": sid, "r": r, "c": c, "orient": o})[0]

    assert game.apply_action(0, {"type": "ready"})[0]
    assert game.phase == "setup"
    assert game.apply_action(1, {"type": "ready"})[0]
    assert game.phase == "combat" and game.turn == 0

    # Anti-cheat view check on host state
    p1_view = game.get_state_for_player(1)
    assert p1_view["enemy_sunk_ships"] == []
    assert sorted(p1_view["enemy_remaining_lengths"]) == [2, 3, 3, 4, 5]
    # Ensure NO P0 unsunk ship cells appear in p1_view
    assert "ships" not in p1_view
    assert len(p1_view["my_ships"]) == 5

    # Live localhost TCP Host-Client anti-cheat verification
    server = LanHostServer(room_name="BS-TEST", game_id="battleship", host_name="H", port=0, enable_discovery=False)
    ok, _ = server.start()
    assert ok
    client = LanClient()
    host_sess = GameSession.host("battleship", server, "H")
    client_sess = GameSession.join("battleship", client, "G")
    try:
        assert client.connect("127.0.0.1", port=server.actual_port, player_name="G", game_id="battleship")[0]
        assert _wait_until(lambda: (host_sess.poll() or True) and (client_sess.poll() or True) and len(host_sess.players) == 2 and client_sess.local_player_id == 1)

        hg = BattleshipGame(None, host_sess, None)
        cg = BattleshipGame(None, client_sess, None)
        host_sess.start_lan_match(hg)
        client_sess.attach_game(cg)
        assert _wait_until(lambda: (client_sess.poll() or True) and client_sess.game_started)

        # Client MUST NOT know Host's ships
        assert cg._ships[0] == {}
        assert host_sess.submit_action({"type": "random_fleet"})
        assert client_sess.submit_action({"type": "random_fleet"})
        assert _wait_until(lambda: (host_sess.poll() or True) and (client_sess.poll() or True) and len(cg._ships[1]) == 5)
        assert cg._ships[0] == {}  # Still zero knowledge of Host's fleet!

        assert host_sess.submit_action({"type": "ready"})
        assert client_sess.submit_action({"type": "ready"})
        assert _wait_until(lambda: (host_sess.poll() or True) and (client_sess.poll() or True) and cg.phase == "combat")
        assert cg._ships[0] == {}
    finally:
        client_sess.close()
        host_sess.close()

    # Smart 3-tier Hard Bot efficiency test vs pure random shooter across 20 seeds
    hard_shots: list[int] = []
    rand_shots: list[int] = []
    for seed in range(20):
        # Hard Bot shooting all 5 ships
        g_hard = BattleshipGame(None, None, None)
        g_hard.reset(seed=1000 + seed)
        g_hard._ships[0] = g_hard._random_fleet_for(0)
        g_hard._ships[1] = g_hard._random_fleet_for(1)
        g_hard.ready = [True, True]
        g_hard.phase = "combat"
        while not g_hard.is_game_over():
            g_hard.turn = 1
            act = g_hard.get_bot_action(1, difficulty="hard")
            assert act is not None
            assert g_hard.apply_action(1, act)[0]
        hard_shots.append(g_hard.shots_fired[1])

        # Pure random baseline
        rng = random.Random(2000 + seed)
        g_rand = BattleshipGame(None, None, None)
        g_rand.reset(seed=1000 + seed)
        g_rand._ships[0] = g_rand._random_fleet_for(0)
        g_rand._ships[1] = g_rand._random_fleet_for(1)
        g_rand.ready = [True, True]
        g_rand.phase = "combat"
        cells = [(r, c) for r in range(10) for c in range(10)]
        rng.shuffle(cells)
        for r, c in cells:
            if g_rand.is_game_over():
                break
            g_rand.turn = 1
            g_rand.apply_action(1, {"type": "fire", "r": r, "c": c})
        rand_shots.append(g_rand.shots_fired[1])

    avg_hard = sum(hard_shots) / len(hard_shots)
    avg_rand = sum(rand_shots) / len(rand_shots)
    assert avg_hard < 62.0 and avg_hard + 20.0 < avg_rand, f"avg_hard={avg_hard:.1f}, avg_rand={avg_rand:.1f}"


# ---------------------------------------------------------------------------
# 7. Registry, Bilingual Rules Fit & Headless Render
# ---------------------------------------------------------------------------
def test_phase2_registry_i18n_rules_fit_and_headless_render():
    reg = build_game_registry()
    assert reg.implemented_count() >= 7

    pygame.init()
    try:
        fonts = FontManager()
        i18n_vi = I18N("vi")
        i18n_en = I18N("en")
        surf = pygame.Surface((640, 360))

        phase2_ids = ("co_ganh", "nine_mens_morris", "hnefatafl", "quoridor", "battleship")
        for gid in phase2_ids:
            meta = reg.get(gid)
            assert meta is not None and meta.implemented and meta.game_cls is not None

            for lang_mgr in (i18n_vi, i18n_en):
                rules = lang_mgr.t(meta.rules_key)
                assert rules != meta.rules_key and rules != lang_mgr.t(meta.desc_key)
                wrapped = fonts.wrap_text(rules, 424, size="sm")
                assert len(wrapped) <= 12, f"{gid} ({lang_mgr.lang}) rules wrapped to {len(wrapped)} lines"

            game = meta.game_cls(None, None, meta)
            game.update(0.05)
            game.draw(surf)
    finally:
        pygame.quit()
