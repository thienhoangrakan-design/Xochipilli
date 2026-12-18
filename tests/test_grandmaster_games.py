"""Comprehensive tests for Phase 5 Grandmaster Games: Chinese Checkers, Monopoly, Go, and Shogi."""

from __future__ import annotations

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from games.chinese_checkers import (
    CORNER_HOLES,
    STAR_BOARD,
    ChineseCheckersGame,
    get_legal_moves_for_piece,
)
from games.go import GoGame
from games.monopoly import BOARD_SPACES, MonopolyGame
from games.shogi import ShogiGame
from net.client import LanClient
from net.server import LanHostServer
from net.session import GameSession


def _wait_until(pred, timeout: float = 2.5) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if pred():
            return True
        time.sleep(0.015)
    return pred()


# ---------------------------------------------------------------------------
# 1. Chinese Checkers
# ---------------------------------------------------------------------------
def test_chinese_checkers_121_board_multihop_win_and_lan():
    assert len(STAR_BOARD) == 121
    for cid in range(6):
        assert len(CORNER_HOLES[cid]) == 10

    # Test 2, 3, 4, 6 player counts
    for seats in (2, 3, 4, 6):
        sess = GameSession.offline("chinese_checkers", seat_count=seats)
        g = ChineseCheckersGame(None, sess, None)
        assert g.num_players == seats
        for pid in range(seats):
            assert sum(1 for v in g.board.values() if v == pid) == 10

    # Multi-hop chain jump over multiple marbles (no mixing slide+hop)
    g = ChineseCheckersGame(None, GameSession.offline("chinese_checkers", seat_count=2), None)
    g.board = {pos: None for pos in STAR_BOARD}
    g.board[(0, 0)] = 0
    g.board[(0, -1)] = 1  # pivot 1 -> lands (0, -2)
    g.board[(-1, -2)] = 1  # pivot 2 from (0, -2) -> lands (-2, -2)
    g.board[(0, 2)] = 1  # pivot only reachable AFTER a 1-step slide to (0, 1) -> forbidden!
    legal = get_legal_moves_for_piece(g.board, (0, 0))
    assert (0, -2) in legal and len(legal[(0, -2)]) == 2
    assert (-2, -2) in legal and len(legal[(-2, -2)]) == 3
    # Adjacent 1-step slide to (0, 1) cannot extend into a jump over (0, 2) to (0, 3)
    assert (0, 1) in legal and len(legal[(0, 1)]) == 2
    assert (0, 3) not in legal

    ok, err = g.apply_action(0, {"type": "move", "src": [0, 0], "dst": [-2, -2]})
    assert ok, err
    assert g.board[(-2, -2)] == 0 and g.board[(0, 0)] is None

    # Win when filling all 10 goal holes (corner 3 for P0)
    g.board = {pos: None for pos in STAR_BOARD}
    goal_list = sorted(CORNER_HOLES[g.goal_corners[0]])
    for h in goal_list[:-1]:
        g.board[h] = 0
    last_goal = goal_list[-1]
    # Place P0 marble adjacent to last_goal
    adj_src = next((last_goal[0] + dq, last_goal[1] + dr) for dq, dr in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)) if (last_goal[0] + dq, last_goal[1] + dr) in STAR_BOARD and (last_goal[0] + dq, last_goal[1] + dr) not in goal_list)
    g.board[adj_src] = 0
    g.turn = 0
    g.winner = None
    assert g.apply_action(0, {"type": "move", "src": list(adj_src), "dst": list(last_goal)})[0]
    assert g.is_game_over() and g.get_winner() == 0

    # Easy & Hard Bot valid move
    for diff in ("easy", "hard"):
        g.reset(seed=7)
        act = g.get_bot_action(0, difficulty=diff)
        assert act is not None and g.apply_action(0, act)[0]

    # 2P LAN sync
    srv = LanHostServer("CC", "chinese_checkers", "HOST", port=0, max_players=2, enable_discovery=False)
    assert srv.start()[0]
    h_sess = GameSession.host("chinese_checkers", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("chinese_checkers", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "chinese_checkers")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        hg = ChineseCheckersGame(None, h_sess, None)
        cg = ChineseCheckersGame(None, c_sess, None)
        h_sess.start_lan_match(hg)
        c_sess.attach_game(cg)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        act = hg.get_bot_action(0, difficulty="hard")
        assert act is not None and h_sess.submit_action(act)
        assert _wait_until(lambda: (c_sess.poll() or True) and cg.move_count == 1)
    finally:
        c_sess.close()
        h_sess.close()


# ---------------------------------------------------------------------------
# 2. Monopoly
# ---------------------------------------------------------------------------
def test_monopoly_40_spaces_auction_even_building_mortgage_jail_and_bankrupt():
    assert len(BOARD_SPACES) == 40
    sess = GameSession.offline("monopoly", seat_count=3)
    m = MonopolyGame(None, sess, None)
    m.reset(seed=10)
    assert m.bank_houses == 32 and m.bank_hotels == 12

    # 1. Mandatory Auction when declining to buy
    m.positions[0] = 1
    m.phase = "buy_or_auction"
    m.pending_space = 1
    m.auction_after_phase = "await_end"
    assert m.apply_action(0, {"type": "decline_buy"})[0]
    assert m.phase == "auction" and m.auction_space == 1
    assert m.apply_action(0, {"type": "bid", "amount": 25})[0]
    assert m.apply_action(1, {"type": "auction_pass"})[0]
    assert m.apply_action(2, {"type": "auction_pass"})[0]
    assert m.owners[1] == 0 and m.cash[0] == 1500 - 25 and m.phase == "await_end"

    # 2. Even building + 32 house scarcity + hotel
    m.reset(seed=11)
    m.owners[1] = 0
    m.owners[3] = 0
    m.turn = 0
    m.phase = "await_end"
    assert m.apply_action(0, {"type": "build_house", "space": 1})[0]
    # Cannot build 2nd house on 1 before building 1st on 3 (Even Building rule)
    assert not m.apply_action(0, {"type": "build_house", "space": 1})[0]
    assert m.apply_action(0, {"type": "build_house", "space": 3})[0]
    assert m.bank_houses == 30
    # Upgrade both to Hotel (4 -> 5) and check 4 houses return to bank
    m.cash[0] = 5000
    for _ in range(3):
        assert m.apply_action(0, {"type": "build_house", "space": 1})[0]
        assert m.apply_action(0, {"type": "build_house", "space": 3})[0]
    assert m.houses[1] == 4 and m.houses[3] == 4 and m.bank_houses == 24
    assert m.apply_action(0, {"type": "build_house", "space": 1})[0]
    assert m.houses[1] == 5 and m.bank_hotels == 11 and m.bank_houses == 28

    # 3. Mortgage (50%, $0 rent) & Unmortgage (55%)
    m.reset(seed=12)
    m.owners[6] = 0
    m.phase = "await_end"
    assert m.apply_action(0, {"type": "mortgage", "space": 6})[0]
    assert m.mortgaged[6] and m.cash[0] == 1550
    assert m.calculate_rent(6, 7) == 0
    assert m.apply_action(0, {"type": "unmortgage", "space": 6})[0]
    assert not m.mortgaged[6] and m.cash[0] == 1550 - 55

    # 4. 3 consecutive doubles -> Jail, and Pay Jail escape
    m.reset(seed=13)
    m.doubles_count = 2
    m._rng.randint = lambda a, b: 3  # forces (3, 3) double
    assert m.apply_action(0, {"type": "roll"})[0]
    assert m.in_jail[0] and m.positions[0] == 10
    m.turn = 0
    m.phase = "await_roll"
    assert m.apply_action(0, {"type": "pay_jail"})[0]
    assert not m.in_jail[0] and m.cash[0] == 1450

    # 5. Debt & Bankruptcy transfers property to creditor
    m.reset(seed=14)
    m.owners[39] = 1
    m.owners[1] = 0
    m.cash[0] = 10
    assert not m._charge_player(0, 50, creditor=1, resume_phase="await_end")
    assert m.phase == "debt_resolve"
    assert m.apply_action(0, {"type": "declare_bankrupt"})[0]
    assert m.bankrupt[0] and m.owners[1] == 1 and m.cash[1] == 1510

    # 6. Bot & LAN sync
    m.reset(seed=15)
    for diff in ("easy", "hard"):
        act = m.get_bot_action(0, difficulty=diff)
        assert act is not None and m.apply_action(0, act)[0]

    srv = LanHostServer("MONO", "monopoly", "HOST", port=0, max_players=2, enable_discovery=False)
    assert srv.start()[0]
    h_sess = GameSession.host("monopoly", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("monopoly", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "monopoly")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        hg = MonopolyGame(None, h_sess, None)
        cg = MonopolyGame(None, c_sess, None)
        h_sess.start_lan_match(hg)
        c_sess.attach_game(cg)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        assert h_sess.submit_action({"type": "roll"})
        assert _wait_until(lambda: (c_sess.poll() or True) and cg.positions[0] > 0 or cg.in_jail[0])
    finally:
        c_sess.close()
        h_sess.close()


# ---------------------------------------------------------------------------
# 3. Go (Weiqi)
# ---------------------------------------------------------------------------
def test_go_capture_no_suicide_ko_chinese_scoring_and_bot():
    g = GoGame(None, GameSession.offline("go", options={"board_size": 9}), None)
    assert g.board_size == 9 and g.komi == 6.5

    # Capture corner stone (0,0)
    g.apply_action(0, {"type": "place", "r": 0, "c": 1})
    g.apply_action(1, {"type": "place", "r": 0, "c": 0})
    assert g.apply_action(0, {"type": "place", "r": 1, "c": 0})[0]
    assert g.board[0][0] is None and g.captures[0] == 1

    # Suicide rejected at (0,0) for White, EXCEPT capture-to-live is allowed!
    ok, reason = g.apply_action(1, {"type": "place", "r": 0, "c": 0})
    assert not ok and reason == "suicide"

    # Surround Black's (0,1) so White playing (0,0) captures (0,1) and lives!
    g.board = [[None] * 9 for _ in range(9)]
    g.board[0][1] = 0
    g.board[0][2] = 1
    g.board[1][1] = 1
    g.turn = 1
    g.prev_board_hash = None
    assert g.apply_action(1, {"type": "place", "r": 0, "c": 0})[0]
    assert g.board[0][1] is None and g.board[0][0] == 1

    # Ko rule setup
    g.reset()
    # Black stones around (2,2), White around (2,1)
    # . B W .
    # B . B W  -> Black plays (1,2) capturing (1,1)? Let's set exact classic Ko:
    # (0,1)=B, (1,0)=B, (2,1)=B, (1,2)=W -> White at (1,1) has 1 liberty? No:
    # Put B at (0,1), (2,1), (1,0). Put W at (0,2), (2,2), (1,3), (1,1).
    g.board = [[None] * 9 for _ in range(9)]
    for r, c in ((0, 1), (2, 1), (1, 0)):
        g.board[r][c] = 0
    for r, c in ((0, 2), (2, 2), (1, 3), (1, 1)):
        g.board[r][c] = 1
    g.turn = 0
    g.prev_board_hash = None
    assert g.apply_action(0, {"type": "place", "r": 1, "c": 2})[0]  # captures White (1,1)
    assert g.board[1][1] is None
    # Immediate recapture at (1,1) by White violates Ko!
    ok, reason = g.apply_action(1, {"type": "place", "r": 1, "c": 1})
    assert not ok and reason == "ko"

    # Two consecutive passes -> Scoring -> Chinese Area Score with Komi
    g.reset()
    g.apply_action(0, {"type": "place", "r": 4, "c": 4})  # 1 Black stone on empty board -> all 80 empty = Black terr!
    assert g.apply_action(1, {"type": "pass"})[0]
    assert g.apply_action(0, {"type": "pass"})[0]
    assert g.phase == "scoring"
    sc = g.compute_chinese_score()
    assert sc["black"] == 81.0 and sc["white"] == 6.5
    assert g.apply_action(0, {"type": "confirm_score"})[0]
    assert g.apply_action(1, {"type": "confirm_score"})[0]
    assert g.is_game_over() and g.get_winner() == 0

    # Easy & Hard Bot speed & validity
    for diff in ("easy", "hard"):
        g.reset(seed=22)
        t0 = time.perf_counter()
        act = g.get_bot_action(0, difficulty=diff)
        elapsed = time.perf_counter() - t0
        assert act is not None and elapsed < 0.6
        assert g.apply_action(0, act)[0]

    # 2P LAN sync
    srv = LanHostServer("GO", "go", "HOST", port=0, max_players=2, enable_discovery=False)
    assert srv.start()[0]
    h_sess = GameSession.host("go", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("go", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "go")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        hg = GoGame(None, h_sess, None)
        cg = GoGame(None, c_sess, None)
        h_sess.start_lan_match(hg)
        c_sess.attach_game(cg)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        assert h_sess.submit_action({"type": "place", "r": 4, "c": 4})
        assert _wait_until(lambda: (c_sess.poll() or True) and cg.board[4][4] == 0)
    finally:
        c_sess.close()
        h_sess.close()


# ---------------------------------------------------------------------------
# 4. Shogi
# ---------------------------------------------------------------------------
def test_shogi_promotion_komadai_three_drop_bans_checkmate_and_bot():
    # Standard 9x9 & Minishogi 5x5 init
    s9 = ShogiGame(None, GameSession.offline("shogi", options={"board_size": 9}), None)
    assert len(s9.board) == 9 and s9.board[8][4]["type"] == "K" and s9.board[0][4]["type"] == "K"
    s5 = ShogiGame(None, GameSession.offline("shogi", options={"board_size": 5}), None)
    assert len(s5.board) == 5 and s5.board[4][0]["type"] == "K" and s5.board[0][4]["type"] == "K"

    # Promotion: mandatory on last rank for Pawn
    s5.board = [[None] * 5 for _ in range(5)]
    s5.board[4][0] = {"owner": 0, "type": "K", "promoted": False}
    s5.board[0][4] = {"owner": 1, "type": "K", "promoted": False}
    s5.board[1][0] = {"owner": 0, "type": "P", "promoted": False}
    s5.turn = 0
    assert not s5.apply_action(0, {"type": "move", "src": [1, 0], "dst": [0, 0], "promote": False})[0]
    assert s5.apply_action(0, {"type": "move", "src": [1, 0], "dst": [0, 0], "promote": True})[0]
    assert s5.board[0][0]["promoted"] is True

    # 3 Drop Prohibitions
    # 1) Nifu: unpromoted friendly Pawn on same file blocks Pawn drop; promoted Tokin does NOT!
    s5.reset()
    s5.board = [[None] * 5 for _ in range(5)]
    s5.board[4][0] = {"owner": 0, "type": "K", "promoted": False}
    s5.board[0][4] = {"owner": 1, "type": "K", "promoted": False}
    s5.board[2][2] = {"owner": 0, "type": "P", "promoted": False}
    s5.board[2][3] = {"owner": 0, "type": "P", "promoted": True}  # Tokin
    s5.hands[0]["P"] = 1
    s5.turn = 0
    ok, reason = s5.apply_action(0, {"type": "drop", "piece": "P", "dst": [3, 2]})
    assert not ok and reason == "nifu"
    # Can drop on file 3 where only a promoted +P exists
    assert s5.apply_action(0, {"type": "drop", "piece": "P", "dst": [3, 3]})[0]

    # 2) Dead Drop: Pawn/Lance on rank 0, Knight on rank 0 or 1 (9x9)
    s9.board = [[None] * 9 for _ in range(9)]
    s9.board[8][4] = {"owner": 0, "type": "K", "promoted": False}
    s9.board[0][4] = {"owner": 1, "type": "K", "promoted": False}
    s9.hands[0]["P"] = 1
    s9.hands[0]["L"] = 1
    s9.hands[0]["N"] = 1
    s9.turn = 0
    assert s9.apply_action(0, {"type": "drop", "piece": "P", "dst": [0, 0]}) == (False, "dead_drop")
    assert s9.apply_action(0, {"type": "drop", "piece": "L", "dst": [0, 0]}) == (False, "dead_drop")
    assert s9.apply_action(0, {"type": "drop", "piece": "N", "dst": [1, 0]}) == (False, "dead_drop")

    # 3) Uchifuzume: Pawn drop causing immediate Checkmate is FORBIDDEN; non-mate Pawn check IS allowed!
    s5.reset()
    s5.board = [[None] * 5 for _ in range(5)]
    s5.board[4][0] = {"owner": 0, "type": "K", "promoted": False}
    s5.board[0][2] = {"owner": 1, "type": "K", "promoted": False}
    # Block King's 4 side/diagonal escapes with Gote's own Pawns (which move down and cannot capture (1,2))
    s5.board[0][1] = {"owner": 1, "type": "P", "promoted": False}
    s5.board[0][3] = {"owner": 1, "type": "P", "promoted": False}
    s5.board[1][1] = {"owner": 1, "type": "P", "promoted": False}
    s5.board[1][3] = {"owner": 1, "type": "P", "promoted": False}
    # Sente Gold at (2,2) defends (1,2) so Gote King cannot capture the dropped Pawn
    s5.board[2][2] = {"owner": 0, "type": "G", "promoted": False}
    s5.hands[0]["P"] = 1
    s5.turn = 0
    ok, reason = s5.apply_action(0, {"type": "drop", "piece": "P", "dst": [1, 2]})
    assert not ok and reason == "uchifuzume"
    # Dropping Gold instead at (1,2) IS legal and delivers Checkmate!
    s5.hands[0]["G"] = 1
    assert s5.apply_action(0, {"type": "drop", "piece": "G", "dst": [1, 2]})[0]
    assert s5.is_game_over() and s5.get_winner() == 0

    # Non-mate Pawn drop check (King can step away) IS allowed
    s5.reset()
    s5.board = [[None] * 5 for _ in range(5)]
    s5.board[4][0] = {"owner": 0, "type": "K", "promoted": False}
    s5.board[0][2] = {"owner": 1, "type": "K", "promoted": False}
    s5.hands[0]["P"] = 1
    s5.turn = 0
    assert s5.apply_action(0, {"type": "drop", "piece": "P", "dst": [1, 2]})[0]
    assert s5.in_check and not s5.is_game_over()

    # Bot check (Easy & Hard on 5x5 and 9x9)
    for bsz in (5, 9):
        for diff in ("easy", "hard"):
            sg = ShogiGame(None, GameSession.offline("shogi", options={"board_size": bsz}), None)
            act = sg.get_bot_action(0, difficulty=diff)
            assert act is not None and sg.apply_action(0, act)[0]

    # 2P LAN sync
    srv = LanHostServer("SHOGI", "shogi", "HOST", port=0, max_players=2, enable_discovery=False)
    assert srv.start()[0]
    h_sess = GameSession.host("shogi", srv, "HOST")
    cli = LanClient()
    c_sess = GameSession.join("shogi", cli, "GUEST")
    try:
        assert cli.connect("127.0.0.1", srv.actual_port, "GUEST", "shogi")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and (c_sess.poll() or True) and srv.connected_count() == 1)
        hg = ShogiGame(None, h_sess, None)
        cg = ShogiGame(None, c_sess, None)
        h_sess.start_lan_match(hg)
        c_sess.attach_game(cg)
        assert _wait_until(lambda: (c_sess.poll() or True) and c_sess.game_started)
        assert h_sess.submit_action({"type": "move", "src": [6, 2], "dst": [5, 2], "promote": False})
        assert _wait_until(lambda: (c_sess.poll() or True) and cg.move_count == 1)
    finally:
        c_sess.close()
        h_sess.close()
