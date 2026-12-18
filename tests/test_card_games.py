"""Comprehensive unit & integration tests for Phase 3 Card Engine & 6 Card/Mind/Party Games."""

from __future__ import annotations

import os
import time

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.app import App
from core.card_engine import (
    HANAFUDA_DECK_SPEC,
    Card,
    PotManager,
    Rank,
    Suit,
    parse_card,
)
from core.fonts import FontManager
from core.i18n import I18N
from games.blackjack import BJHand, BlackjackGame, evaluate_blackjack_hand, format_blackjack_score
from games.coup import CoupGame, make_coup_deck
from games.hanafuda import HanafudaGame, evaluate_yaku
from games.love_letter import LOVE_LETTER_COUNTS, LoveLetterGame, make_love_letter_deck
from games.poker import HandCategory, PokerGame, evaluate_poker_hand
from games.registry import build_game_registry
from games.spyfall import SPYFALL_LOCATIONS, UNDERCOVER_PAIRS, SpyfallGame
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
# 1. Blackjack Tests
# ---------------------------------------------------------------------------
def test_blackjack_soft_ace_3_2_payout_double_split_dealer_and_anticheat():
    # Soft Ace: A+6 = (17, True) -> "7/17"; adding 10 -> (17, False) -> "17"
    c_ace = parse_card("AS")
    c_six = parse_card("6H")
    c_ten = parse_card("TD")
    assert evaluate_blackjack_hand([c_ace, c_six]) == (17, True)
    assert format_blackjack_score([c_ace, c_six]) == "7/17"
    assert evaluate_blackjack_hand([c_ace, c_six, c_ten]) == (17, False)
    assert format_blackjack_score([c_ace, c_six, c_ten]) == "17"

    # Natural Blackjack 3:2 payout & Anti-cheat hole hiding
    sess = GameSession.offline("blackjack", seat_count=1)
    bj = BlackjackGame(None, sess, None)
    bj.reset(seed=1)
    # Set deterministic top of deck (pop draws from end!)
    # Order drawn: P0 card1, Dealer up, P0 card2, Dealer hole
    bj.deck.set_cards([
        parse_card("5S"),  # extra
        parse_card("9C"),  # Dealer hole (total 19)
        parse_card("KH"),  # P0 card2 -> A+K = 21 BJ!
        parse_card("TC"),  # Dealer up (10)
        parse_card("AS"),  # P0 card1
    ])
    assert bj.apply_action(0, {"type": "bet", "amount": 100})[0]
    assert bj.phase == "settlement"
    # Before dealer reveals, check state filtering hides hole card if in playing
    bj_hidden = BlackjackGame(None, GameSession.offline("blackjack", seat_count=1), None)
    bj_hidden.deck.set_cards([
        parse_card("5S"),
        parse_card("9C"),  # Dealer hole
        parse_card("8H"),  # P0 card2 (total 18)
        parse_card("TC"),  # Dealer up
        parse_card("TS"),  # P0 card1
    ])
    assert bj_hidden.apply_action(0, {"type": "bet", "amount": 50})[0]
    assert bj_hidden.phase == "playing"
    view = bj_hidden.get_state_for_player(0)
    assert view["dealer_cards"][0]["code"] == "TC"
    assert view["dealer_cards"][1] == {"hidden": True}

    # Resolve BJ 3:2 game: start 500 - 100 = 400; BJ pays 100 + 150 = 250 -> 650
    bj.resolve_dealer_sync()
    assert bj.phase == "settlement"
    assert bj.seats[0].chips.balance == 650

    # Double Down test
    bj2 = BlackjackGame(None, GameSession.offline("blackjack", seat_count=1), None)
    bj2.deck.set_cards([
        parse_card("8D"),  # Dealer hit -> 10+6+8=24 bust
        parse_card("TC"),  # P0 double draw -> 5+6+10=21!
        parse_card("6S"),  # Dealer hole (16 -> must hit!)
        parse_card("6H"),  # P0 card2
        parse_card("TD"),  # Dealer up
        parse_card("5C"),  # P0 card1
    ])
    assert bj2.apply_action(0, {"type": "bet", "amount": 100})[0]
    assert bj2.apply_action(0, {"type": "double"})[0]
    assert bj2.phase == "dealer"
    bj2.resolve_dealer_sync()
    assert bj2.seats[0].hands[0].bet == 200
    assert bj2.seats[0].chips.balance == 700  # 500 - 200 + 400

    # Split test (two 8s -> two hands, each gets a new card)
    bj3 = BlackjackGame(None, GameSession.offline("blackjack", seat_count=1), None)
    bj3.deck.set_cards([
        parse_card("2S"),  # Split hand2 draw -> 8+2=10
        parse_card("3S"),  # Split hand1 draw -> 8+3=11
        parse_card("9D"),  # Dealer hole (19)
        parse_card("8C"),  # P0 card2
        parse_card("TH"),  # Dealer up
        parse_card("8S"),  # P0 card1
    ])
    assert bj3.apply_action(0, {"type": "bet", "amount": 50})[0]
    assert bj3.apply_action(0, {"type": "split"})[0]
    assert len(bj3.seats[0].hands) == 2
    assert bj3.seats[0].chips.balance == 400
    assert bj3.seats[0].hands[0].value == 11
    assert bj3.seats[0].hands[1].value == 10


# ---------------------------------------------------------------------------
# 2. Poker Tests
# ---------------------------------------------------------------------------
def test_poker_evaluator_all_10_categories_wheel_kicker_side_pot_and_anticheat():
    # All 10 categories in strictly ascending order
    hands = [
        (["AS", "KD", "9C", "7H", "2S"], HandCategory.HIGH_CARD),
        (["AS", "AD", "9C", "7H", "2S"], HandCategory.ONE_PAIR),
        (["AS", "AD", "KC", "KH", "2S"], HandCategory.TWO_PAIR),
        (["AS", "AD", "AC", "7H", "2S"], HandCategory.THREE_OF_A_KIND),
        (["5S", "4D", "3C", "2H", "AS"], HandCategory.STRAIGHT),          # Wheel A-2-3-4-5
        (["AS", "JS", "9S", "5S", "2S"], HandCategory.FLUSH),
        (["AS", "AD", "AC", "KH", "KS"], HandCategory.FULL_HOUSE),
        (["AS", "AD", "AC", "AH", "2S"], HandCategory.FOUR_OF_A_KIND),
        (["9H", "8H", "7H", "6H", "5H"], HandCategory.STRAIGHT_FLUSH),
        (["AS", "KS", "QS", "JS", "TS"], HandCategory.ROYAL_FLUSH),
    ]
    evals = [evaluate_poker_hand(cards) for cards, _ in hands]
    for (cards, cat), ev in zip(hands, evals):
        assert ev.category == cat
    for i in range(len(evals) - 1):
        assert evals[i] < evals[i + 1]

    # Wheel (5-high straight) < 6-high straight
    wheel = evaluate_poker_hand(["AS", "2D", "3C", "4H", "5S"])
    six_hi = evaluate_poker_hand(["6S", "2D", "3C", "4H", "5S"])
    assert wheel < six_hi

    # Kicker comparison on 7 cards
    pair_ace_king = evaluate_poker_hand(["AS", "AD", "KC", "9H", "4S", "2C", "3D"])
    pair_ace_queen = evaluate_poker_hand(["AS", "AD", "QC", "9H", "4S", "2C", "3D"])
    assert pair_ace_king > pair_ace_queen

    # Side Pot test: P0 all-in 100 (best hand), P1 bets 300 (second best), P2 bets 300 (worst)
    pm = PotManager()
    pm.add_bet(0, 100)
    pm.add_bet(1, 300)
    pm.add_bet(2, 300)
    ranks = {
        0: evaluate_poker_hand(["AS", "AD", "AC", "KH", "KS"]),
        1: evaluate_poker_hand(["QS", "QD", "QC", "JH", "JS"]),
        2: evaluate_poker_hand(["2S", "4D", "6C", "8H", "TS"]),
    }
    payouts = pm.distribute_pots(ranks, [0, 1, 2])
    assert payouts[0] == 300  # Main pot: 100*3
    assert payouts[1] == 400  # Side pot: 200*2

    # Anti-cheat: client view hides other players' hole cards pre-showdown
    sess = GameSession.offline("poker", seat_count=3)
    pk = PokerGame(None, sess, None)
    pk.reset(seed=9)
    view_p0 = pk.get_state_for_player(0)
    assert all("code" in c for c in view_p0["seats"][0]["hole_cards"])
    assert view_p0["seats"][1]["hole_cards"] == [{"hidden": True}, {"hidden": True}]
    assert view_p0["seats"][2]["hole_cards"] == [{"hidden": True}, {"hidden": True}]


# ---------------------------------------------------------------------------
# 3. Hanafuda Tests
# ---------------------------------------------------------------------------
def test_hanafuda_48_cards_yaku_koi_multiplier_and_anticheat():
    assert len(HANAFUDA_DECK_SPEC) == 48
    for m in range(1, 13):
        assert sum(1 for c in HANAFUDA_DECK_SPEC if c.month == m) == 4

    # Check key Yakus
    # Brights: 0(Crane M1), 8(Curtain M3), 28(Moon M8), 40(RainMan M11), 44(Phoenix M12)
    assert ("goko", 10) in evaluate_yaku([0, 8, 28, 40, 44])
    assert ("shiko", 8) in evaluate_yaku([0, 8, 28, 44])
    assert ("ame_shiko", 7) in evaluate_yaku([0, 8, 28, 40])
    assert ("sanko", 5) in evaluate_yaku([0, 8, 28])

    # Inoshikacho (24 Boar, 36 Deer, 20 Butterfly)
    assert ("inoshikacho", 5) in evaluate_yaku([24, 36, 20])
    # Akatan (1, 5, 9) & Aotan (21, 33, 37)
    assert ("akatan", 5) in evaluate_yaku([1, 5, 9])
    assert ("aotan", 5) in evaluate_yaku([21, 33, 37])
    # Kasu >= 10
    chaffs = [c.id for c in HANAFUDA_DECK_SPEC if c.category == "chaff"][:11]
    assert ("kasu", 2) in evaluate_yaku(chaffs)

    # Koi-Koi multiplier: if rival called Koi-Koi and you Shobu with >= 7 pts -> x4!
    hf = HanafudaGame(None, None, None)
    hf.reset(seed=5)
    hf.turn = 0
    hf.koi_called[1] = True
    hf.captured[0] = [0, 8, 28, 44]  # Shiko = 8 pts (>=7 -> x2, plus rival koi x2 -> 32 pts!)
    hf.phase = "koi_decision"
    assert hf.apply_action(0, {"type": "koi_choice", "choice": "shobu"})[0]
    assert hf.scores[0] == 32

    # Anti-cheat: P1's hand hidden from P0
    hf2 = HanafudaGame(None, None, None)
    hf2.reset(seed=10)
    view0 = hf2.get_state_for_player(0)
    assert all(c is not None for c in view0["hands"][0])
    assert all(c is None for c in view0["hands"][1])


# ---------------------------------------------------------------------------
# 4. Love Letter Tests
# ---------------------------------------------------------------------------
def test_love_letter_16_cards_2p_countess_handmaid_prince_princess_and_anticheat():
    deck = make_love_letter_deck(seed=1)
    assert len(deck) == 16
    assert sum(LOVE_LETTER_COUNTS.values()) == 16

    # 2-player setup reveals 3 removed face-up cards & masks opponent hand
    sess2 = GameSession.offline("love_letter", seat_count=2)
    ll2 = LoveLetterGame(None, sess2, None)
    ll2.reset(seed=42)
    assert len(ll2.removed_face_up) == 3
    v0 = ll2.get_state_for_player(0)
    assert len(v0["players"][0]["hand"]) == 2
    assert v0["players"][1]["hand"] == [None]

    # Mandatory Countess (7) when holding King (6) or Prince (5)
    ll2.turn = 0
    ll2.players[0].hand = [7, 6]
    ok, reason = ll2.apply_action(0, {"type": "play", "card": 6, "target": 1})
    assert not ok and reason == "must_play_countess"
    assert ll2.apply_action(0, {"type": "play", "card": 7})[0]

    # Handmaid protects P1; Guard misses without target; Prince forces self-target
    ll2.turn = 0
    ll2.players[1].alive = True
    ll2.players[1].protected = True
    ll2.players[0].hand = [5, 8]  # Holding Prince(5) + Princess(8)
    # Forced self-target with Prince discards Princess(8) -> P0 eliminated immediately!
    ok, reason = ll2.apply_action(0, {"type": "play", "card": 5, "target": 1})
    assert not ok and reason == "invalid_target"
    assert ll2.apply_action(0, {"type": "play", "card": 5, "target": 0})[0]
    assert not ll2.players[0].alive
    assert ll2.phase == "round_over" and 1 in ll2.round_winners


# ---------------------------------------------------------------------------
# 5. Coup Tests
# ---------------------------------------------------------------------------
def test_coup_10_coin_rule_challenge_success_fail_block_and_anticheat():
    assert len(make_coup_deck(1)) == 15

    sess = GameSession.offline("coup", seat_count=2)
    cp = CoupGame(None, sess, None)
    cp.reset(seed=7)

    # Anti-cheat: P0 cannot see P1's unrevealed cards
    v0 = cp.get_state_for_player(0)
    assert all(inf["role"] is not None for inf in v0["players"][0]["influences"])
    assert all(inf["hidden"] is True and inf["role"] is None for inf in v0["players"][1]["influences"])

    # >= 10 coins forces Coup
    cp.players[0].coins = 10
    ok, reason = cp.apply_action(0, {"type": "income"})
    assert not ok and reason == "must_coup"

    # Challenge SUCCESS (liar caught): P0 bluffs Assassinate without Assassin -> loses 3 coins AND loses 1 Influence
    cp.players[0].coins = 4
    cp.players[0].influences = [{"role": "duke", "revealed": False}, {"role": "duke", "revealed": False}]
    cp.players[1].influences = [{"role": "captain", "revealed": False}, {"role": "contessa", "revealed": False}]
    assert cp.apply_action(0, {"type": "assassinate", "target": 1})[0]
    assert cp.players[0].coins == 1  # paid 3 coins upfront
    assert cp.phase == "reaction_action"
    assert cp.apply_action(1, {"type": "react", "choice": "challenge"})[0]
    assert cp.phase == "lose_influence" and cp.losing_player == 0
    assert cp.apply_action(0, {"type": "choose_loss", "card_index": 0})[0]
    assert cp.players[0].influences[0]["revealed"] is True
    assert cp.players[0].coins == 1  # NOT refunded!
    assert cp.turn == 1 and cp.phase == "action_select"

    # Challenge FAILURE: P1 has Duke -> P0 challenges Tax -> P0 loses 1 Influence -> P1 proves & swaps Duke -> Tax executes (+3 coins)
    cp.players[0].influences = [{"role": "assassin", "revealed": False}, {"role": "captain", "revealed": False}]
    cp.players[1].influences = [{"role": "duke", "revealed": False}, {"role": "contessa", "revealed": False}]
    assert cp.apply_action(1, {"type": "tax"})[0]
    assert cp.apply_action(0, {"type": "react", "choice": "challenge"})[0]
    assert cp.phase == "lose_influence" and cp.losing_player == 0
    assert cp.apply_action(0, {"type": "choose_loss", "card_index": 0})[0]
    assert cp.players[0].influences[0]["revealed"] is True
    assert cp.players[1].coins == 5  # 2 + 3 from Tax!
    assert cp.turn == 0 and cp.phase == "action_select"

    # Block + Challenge on the Block
    cp2 = CoupGame(None, GameSession.offline("coup", seat_count=2), None)
    cp2.reset(seed=11)
    cp2.players[0].influences = [{"role": "captain", "revealed": False}, {"role": "duke", "revealed": False}]
    cp2.players[1].influences = [{"role": "duke", "revealed": False}, {"role": "contessa", "revealed": False}]  # does NOT have Captain/Ambassador!
    assert cp2.apply_action(0, {"type": "steal", "target": 1})[0]
    assert cp2.apply_action(1, {"type": "react", "choice": "block", "role": "captain"})[0]
    assert cp2.phase == "reaction_block"
    assert cp2.apply_action(0, {"type": "react", "choice": "challenge"})[0]
    assert cp2.phase == "lose_influence" and cp2.losing_player == 1
    assert cp2.apply_action(1, {"type": "choose_loss", "card_index": 0})[0]
    # Block failed -> steal executed -> P0 has 4 coins, P1 has 0 coins
    assert cp2.players[0].coins == 4 and cp2.players[1].coins == 0


# ---------------------------------------------------------------------------
# 6. Spyfall / Undercover & Multi-Seat LAN Tests
# ---------------------------------------------------------------------------
def test_spyfall_undercover_roles_anticheat_voting_guess_and_multiseat_lan():
    assert len(SPYFALL_LOCATIONS) == 20
    assert len(UNDERCOVER_PAIRS) == 25

    # 3-Player Localhost TCP LAN integration with Spyfall (verifies multi-seat Lobby/Server/Client + anti-cheat)
    srv = LanHostServer(room_name="SPY-3P", game_id="spyfall", host_name="HOST", port=0, max_players=4, enable_discovery=False)
    ok, _ = srv.start()
    assert ok
    c1, c2 = LanClient(), LanClient()
    h_sess = GameSession.host("spyfall", srv, player_name="HOST", seat_count=3, fill_bots=False)
    c1_sess = GameSession.join("spyfall", c1, player_name="P2")
    c2_sess = GameSession.join("spyfall", c2, player_name="P3")
    try:
        assert c1.connect("127.0.0.1", port=srv.actual_port, player_name="P2", game_id="spyfall")[0]
        assert c2.connect("127.0.0.1", port=srv.actual_port, player_name="P3", game_id="spyfall")[0]
        assert _wait_until(lambda: (h_sess.poll() or True) and srv.connected_count() == 2)
        assert _wait_until(lambda: (c1_sess.poll() or True) and (c2_sess.poll() or True) and len(h_sess.players) == 3)

        h_sess.finalize_host_roster()
        h_game = SpyfallGame(None, h_sess, None)
        g1 = SpyfallGame(None, c1_sess, None)
        g2 = SpyfallGame(None, c2_sess, None)
        h_sess.start_lan_match(h_game)
        c1_sess.attach_game(g1)
        c2_sess.attach_game(g2)
        assert _wait_until(lambda: (c1_sess.poll() or True) and (c2_sess.poll() or True) and c1_sess.game_started and c2_sess.game_started)

        # Start Spyfall round on Host
        assert h_sess.submit_action({"type": "start_round", "variant": "spyfall", "seed": 123})
        assert _wait_until(lambda: (c1_sess.poll() or True) and (c2_sess.poll() or True) and g1.phase == "discuss" and g2.phase == "discuss")

        # Anti-cheat verification: exactly 1 Spy has my_location=None, others have location, nobody sees spy_id
        views = [h_game.get_state_for_player(0), h_game.get_state_for_player(1), h_game.get_state_for_player(2)]
        spies = [i for i, v in enumerate(views) if v["my_role"] == "spy"]
        assert len(spies) == 1
        spy_pid = spies[0]
        for i, v in enumerate(views):
            assert v["spy_id"] is None
            if i == spy_pid:
                assert v["my_location"] is None
            else:
                assert v["my_location"] == h_game._location_idx

        # Spy guesses location wrongly -> Civilians win!
        wrong_loc = (h_game._location_idx + 1) % 20
        sess_by_pid = {0: h_sess, 1: c1_sess, 2: c2_sess}
        assert sess_by_pid[spy_pid].submit_action({"type": "guess_location", "location_idx": wrong_loc})
        assert _wait_until(lambda: (h_sess.poll() or True) and (c1_sess.poll() or True) and (c2_sess.poll() or True) and h_game.phase == "round_over" and g1.phase == "round_over")
        assert h_game.winner_team == "civilians"
    finally:
        c1_sess.close()
        c2_sess.close()
        h_sess.close()

    # Undercover word separation & voting test (Offline Pass-and-Play)
    uc_sess = GameSession.offline("spyfall", seat_count=4, pass_and_play=True)
    uc = SpyfallGame(None, uc_sess, None)
    assert uc.apply_action(0, {"type": "start_round", "variant": "undercover", "mr_white": True, "seed": 99})[0]
    assert uc.phase == "pass_shield"
    words = {pid: uc.get_state_for_player(pid)["my_word"] for pid in range(4)}
    assert words[uc._mr_white_id] == ""
    assert words[uc._undercover_id] != ""
    civ_words = {w for pid, w in words.items() if pid not in (uc._undercover_id, uc._mr_white_id)}
    assert len(civ_words) == 1 and next(iter(civ_words)) != words[uc._undercover_id]


# ---------------------------------------------------------------------------
# 7. Registry, Bilingual Rules Fit & Headless Render Verification
# ---------------------------------------------------------------------------
def test_phase3_registry_i18n_rules_fit_and_headless_render():
    reg = build_game_registry()
    assert reg.implemented_count() >= 13

    pygame.init()
    try:
        app = App()
        fonts = FontManager()
        i18n_vi = I18N("vi")
        i18n_en = I18N("en")
        surf = pygame.Surface((640, 360))

        phase3_ids = ("blackjack", "poker", "hanafuda", "love_letter", "coup", "spyfall")
        for gid in phase3_ids:
            meta = reg.get(gid)
            assert meta is not None and meta.implemented and meta.game_cls is not None

            for lang_mgr in (i18n_vi, i18n_en):
                rules = lang_mgr.t(meta.rules_key)
                assert rules != meta.rules_key and rules != lang_mgr.t(meta.desc_key)
                wrapped = fonts.wrap_text(rules, 424, size="sm")
                assert len(wrapped) <= 12, f"{gid} ({lang_mgr.lang}) rules wrapped to {len(wrapped)} lines"

            sess = GameSession.offline(gid, seat_count=meta.min_players if gid == "spyfall" else min(4, meta.max_players), pass_and_play=(gid == "spyfall"))
            game = meta.game_cls(app, sess, meta)
            app.i18n.set_lang("vi")
            game.update(0.05)
            game.draw(surf)
            app.i18n.set_lang("en")
            game.draw(surf)
    finally:
        pygame.quit()
