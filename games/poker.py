"""Texas Hold'em Poker — No-Limit 2-6 seats, Side Pots, 7-card Evaluator & Real-or-Lies mode."""

from __future__ import annotations

import random
import time
from collections import Counter
from dataclasses import dataclass, field
from enum import IntEnum
from itertools import combinations
from typing import Any, Sequence

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import (
    ActionLog,
    Card,
    CardRenderer,
    ChipStack,
    Deck,
    PlayerProfiler,
    PotManager,
    Verdict,
    draw_chip_stack,
    parse_card,
)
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
    RETRO_FELT,
    dim_color,
)
from core.pixel_art import ParticleSystem, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

POKER_START_CHIPS = 1000
SMALL_BLIND = 10
BIG_BLIND = 20


class HandCategory(IntEnum):
    """Standard 5-card Poker hand rankings from lowest (0) to highest (9)."""

    HIGH_CARD = 0
    ONE_PAIR = 1
    TWO_PAIR = 2
    THREE_OF_A_KIND = 3
    STRAIGHT = 4
    FLUSH = 5
    FULL_HOUSE = 6
    FOUR_OF_A_KIND = 7
    STRAIGHT_FLUSH = 8
    ROYAL_FLUSH = 9


@dataclass(frozen=True, order=True)
class HandRank:
    """Comparable evaluated 5-card poker hand."""

    category: HandCategory
    tiebreakers: tuple[int, ...]
    best_five: tuple[Card, ...] = field(compare=False, default=())


def _coerce_cards(cards: Sequence[Card | str]) -> list[Card]:
    out: list[Card] = []
    for c in cards:
        out.append(c if isinstance(c, Card) else parse_card(str(c)))
    return out


def _evaluate_five(cards: Sequence[Card]) -> HandRank:
    if len(cards) != 5:
        raise ValueError(f"Expected 5 cards, got {len(cards)}")
    ranks = sorted((int(c.rank) for c in cards), reverse=True)
    suits = [c.suit for c in cards]
    is_flush = len(set(suits)) == 1

    unique_ranks = sorted(set(ranks), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique_ranks) == 5:
        if unique_ranks[0] - unique_ranks[4] == 4:
            is_straight = True
            straight_high = unique_ranks[0]
        elif unique_ranks == [14, 5, 4, 3, 2]:  # Wheel A-2-3-4-5
            is_straight = True
            straight_high = 5

    counts = Counter(ranks)
    groups = sorted(counts.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    freq_pattern = tuple(freq for _, freq in groups)
    ordered_ranks = tuple(rank for rank, _ in groups)
    best_tuple = tuple(sorted(cards, key=lambda c: (int(c.rank), c.suit.code), reverse=True))

    if is_straight and is_flush:
        if straight_high == 14:
            return HandRank(HandCategory.ROYAL_FLUSH, (14,), best_tuple)
        return HandRank(HandCategory.STRAIGHT_FLUSH, (straight_high,), best_tuple)
    if freq_pattern == (4, 1):
        return HandRank(HandCategory.FOUR_OF_A_KIND, ordered_ranks, best_tuple)
    if freq_pattern == (3, 2):
        return HandRank(HandCategory.FULL_HOUSE, ordered_ranks, best_tuple)
    if is_flush:
        return HandRank(HandCategory.FLUSH, tuple(ranks), best_tuple)
    if is_straight:
        return HandRank(HandCategory.STRAIGHT, (straight_high,), best_tuple)
    if freq_pattern == (3, 1, 1):
        return HandRank(HandCategory.THREE_OF_A_KIND, ordered_ranks, best_tuple)
    if freq_pattern == (2, 2, 1):
        return HandRank(HandCategory.TWO_PAIR, ordered_ranks, best_tuple)
    if freq_pattern == (2, 1, 1, 1):
        return HandRank(HandCategory.ONE_PAIR, ordered_ranks, best_tuple)
    return HandRank(HandCategory.HIGH_CARD, tuple(ranks), best_tuple)


def evaluate_poker_hand(cards: Sequence[Card | str]) -> HandRank:
    """Evaluate the best 5-card Poker hand from 5 to 7 cards (supports Card or 'AS' strings)."""
    coerced = _coerce_cards(cards)
    if len(coerced) < 5:
        raise ValueError(f"Need at least 5 cards, got {len(coerced)}")
    if len(coerced) == 5:
        return _evaluate_five(coerced)
    return max(_evaluate_five(combo) for combo in combinations(coerced, 5))


def estimate_poker_strength(hole_cards: Sequence[Card], community_cards: Sequence[Card]) -> float:
    """Chen-inspired preflop + postflop hand strength estimator in [0.0, 1.0]."""
    if len(hole_cards) < 2:
        return 0.25
    if not community_cards:
        c1, c2 = sorted(hole_cards[:2], key=lambda c: int(c.rank), reverse=True)
        r1, r2 = int(c1.rank), int(c2.rank)
        suited = c1.suit == c2.suit
        gap = r1 - r2
        high_pts = {14: 10.0, 13: 8.0, 12: 7.0, 11: 6.0}.get(r1, r1 / 2.0)
        score = max(5.0, high_pts * 2.0) if r1 == r2 else high_pts
        if r1 != r2:
            if suited:
                score += 2.0
            if gap == 1 and r1 < 12:
                score += 1.0
            elif gap == 2:
                score -= 1.0
            elif gap == 3:
                score -= 2.0
            elif gap == 4:
                score -= 4.0
            elif gap >= 5:
                score -= 5.0
        return round(max(0.10, min(0.96, (score + 2.0) / 22.0)), 3)

    all_cards = list(hole_cards) + list(community_cards)
    if len(all_cards) >= 5:
        hr = evaluate_poker_hand(all_cards)
        base_by_cat = {
            HandCategory.HIGH_CARD: 0.16,
            HandCategory.ONE_PAIR: 0.44,
            HandCategory.TWO_PAIR: 0.68,
            HandCategory.THREE_OF_A_KIND: 0.78,
            HandCategory.STRAIGHT: 0.85,
            HandCategory.FLUSH: 0.89,
            HandCategory.FULL_HOUSE: 0.94,
            HandCategory.FOUR_OF_A_KIND: 0.98,
            HandCategory.STRAIGHT_FLUSH: 0.99,
            HandCategory.ROYAL_FLUSH: 1.00,
        }[hr.category]
        top_tb = hr.tiebreakers[0] if hr.tiebreakers else 7
        kicker_bonus = ((top_tb - 2) / 12.0) * 0.14
        if hr.category is HandCategory.ONE_PAIR:
            board_max = max(int(c.rank) for c in community_cards)
            if top_tb >= board_max:
                kicker_bonus += 0.08
        draw_bonus = 0.0
        if len(community_cards) < 5:
            suit_counts = Counter(c.suit for c in all_cards)
            if max(suit_counts.values()) == 4:
                draw_bonus += 0.12
            u_vals = sorted(set(int(c.rank) for c in all_cards))
            if 14 in u_vals:
                u_vals = [1] + u_vals
            for i in range(len(u_vals) - 3):
                if u_vals[i + 3] - u_vals[i] <= 4:
                    draw_bonus += 0.08
                    break
        return round(min(1.0, base_by_cat + kicker_bonus + draw_bonus), 3)
    return 0.35


@dataclass
class PokerSeat:
    player_id: int
    name: str
    is_bot: bool
    personality: str = "balanced"  # "tight" | "aggressive" | "balanced" | "calculating"
    chips: ChipStack = field(default_factory=lambda: ChipStack(POKER_START_CHIPS))
    hole_cards: list[Card] = field(default_factory=list)
    current_bet: int = 0
    total_hand_bet: int = 0
    folded: bool = False
    all_in: bool = False
    has_acted: bool = False
    status_tag: str = ""
    verdict: str = Verdict.NEUTRAL.value

    @property
    def in_hand(self) -> bool:
        return not self.folded and len(self.hole_cards) > 0

    @property
    def can_act(self) -> bool:
        return self.in_hand and not self.all_in and self.chips.balance > 0


_BOT_PERSONALITIES = ("tight", "aggressive", "balanced", "calculating")


class PokerGame(BaseGame):
    """Texas Hold'em No-Limit for 2-6 seats with Side Pots, smart AI & Real-or-Lies toggle."""

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=4)

        self.deck = Deck(num_decks=1)
        self.pot_manager = PotManager()
        self.seats: list[PokerSeat] = []
        self.community_cards: list[Card] = []
        self.street: str = "preflop"  # "preflop" | "flop" | "turn" | "river" | "showdown"
        self.dealer_index: int = -1
        self.small_blind_index: int = -1
        self.big_blind_index: int = -1
        self.current_player_index: int | None = None
        self.current_bet: int = 0
        self.min_raise: int = BIG_BLIND
        self.hand_number: int = 0
        self.won_by_fold: bool = False
        self.last_payouts: dict[int, int] = {}
        self.peak_chips: int = POKER_START_CHIPS
        self.match_over: bool = False
        self.winner: int | None = None

        # Real or Lies psychological profiler toggle
        self.real_or_lies_mode: bool = True
        self.profiler = PlayerProfiler()
        self.last_verdict: str = Verdict.NEUTRAL.value
        self._turn_start_ts: float = time.monotonic()
        self._slider_changes: int = 0
        self.raise_target: int = BIG_BLIND * 2

        self._client_view: dict[str, Any] | None = None

        # UI controls (bottom action bar y = 324..354)
        self.btn_rol = PixelButton((12, 38, 134, 20), "", lambda: self.submit_action({"type": "toggle_real_or_lies"}), font_size="xs")
        self.btn_fold = PixelButton((14, 326, 62, 26), "", lambda: self.submit_action({"type": "fold"}), border=DANGER_RED, font_size="xs")
        self.btn_call = PixelButton((82, 326, 106, 26), "", self._on_call_or_check, border=ELECTRIC_CYAN, font_size="xs")
        self.btn_minus = PixelButton((194, 326, 24, 26), "-", lambda: self._adj_raise(-BIG_BLIND), font_size="sm")
        self.btn_plus = PixelButton((278, 326, 24, 26), "+", lambda: self._adj_raise(BIG_BLIND), font_size="sm")
        self.btn_raise = PixelButton((308, 326, 78, 26), "", self._on_raise, border=COIN_GOLD, font_size="xs")
        self.btn_half_pot = PixelButton((392, 326, 46, 26), "1/2", lambda: self._preset_raise(0.5), font_size="xs")
        self.btn_pot = PixelButton((444, 326, 46, 26), "POT", lambda: self._preset_raise(1.0), font_size="xs")
        self.btn_allin = PixelButton((496, 326, 130, 26), "ALL-IN", lambda: self.submit_action({"type": "all_in"}), border=ARCADE_MAGENTA, font_size="xs")

        self.btn_next_hand = PixelButton((235, 326, 170, 26), "", lambda: self.submit_action({"type": "next_hand"}), border=LASER_GREEN, font_size="sm")
        self.btn_play_again = PixelButton((235, 326, 170, 26), "", self._on_play_again, border=LASER_GREEN, font_size="sm")

        self.reset()

    def _build_seats(self) -> list[PokerSeat]:
        if self.session is not None and self.session.players:
            out: list[PokerSeat] = []
            bot_i = 0
            for p in self.session.players[:6]:
                pid = int(p["player_id"])
                is_bot = self.session.is_bot_player(pid)
                pers = _BOT_PERSONALITIES[bot_i % len(_BOT_PERSONALITIES)] if is_bot else "balanced"
                if is_bot:
                    bot_i += 1
                out.append(PokerSeat(player_id=pid, name=str(p.get("name", f"P{pid + 1}"))[:11], is_bot=is_bot, personality=pers))
            if len(out) >= 2:
                return out
        return [
            PokerSeat(player_id=0, name="YOU", is_bot=False),
            PokerSeat(player_id=1, name="BOT 1", is_bot=True, personality="tight"),
            PokerSeat(player_id=2, name="BOT 2", is_bot=True, personality="aggressive"),
            PokerSeat(player_id=3, name="BOT 3", is_bot=True, personality="calculating"),
        ]

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.deck = Deck(num_decks=1, seed=seed)
        self.pot_manager.reset()
        self.seats = self._build_seats()
        self.community_cards = []
        self.dealer_index = -1
        self.hand_number = 0
        self.won_by_fold = False
        self.last_payouts = {}
        self.peak_chips = POKER_START_CHIPS
        self.match_over = False
        self.winner = None
        self._client_view = None
        self.profiler.reset_all()
        self.last_verdict = Verdict.NEUTRAL.value
        self.log.clear()
        self._start_hand()

    def _seat_by_id(self, player_id: int) -> PokerSeat | None:
        for s in self.seats:
            if s.player_id == player_id:
                return s
        return None

    def _next_index_matching(self, start_idx: int, pred) -> int | None:
        n = len(self.seats)
        for offset in range(1, n + 1):
            idx = (start_idx + offset) % n
            if pred(self.seats[idx]):
                return idx
        return None

    def _active_chip_indices(self) -> list[int]:
        return [i for i, s in enumerate(self.seats) if not s.chips.is_busted]

    def _start_hand(self) -> bool:
        eligible = self._active_chip_indices()
        if len(eligible) < 2:
            self.match_over = True
            self.street = "showdown"
            self.current_player_index = None
            if eligible:
                self.winner = self.seats[eligible[0]].player_id
            return False

        self.hand_number += 1
        self.deck.reset(shuffle=True)
        self.pot_manager.reset()
        self.community_cards = []
        self.won_by_fold = False
        self.last_payouts = {}
        self.profiler.start_new_hand()

        for s in self.seats:
            s.hole_cards = []
            s.current_bet = 0
            s.total_hand_bet = 0
            s.folded = s.chips.is_busted
            s.all_in = False
            s.has_acted = False
            s.status_tag = "BUST" if s.chips.is_busted else ""

        if self.dealer_index < 0:
            self.dealer_index = eligible[0]
        else:
            nxt = self._next_index_matching(self.dealer_index, lambda pl: not pl.chips.is_busted)
            self.dealer_index = nxt if nxt is not None else eligible[0]

        if len(eligible) == 2:
            # Heads-Up: Dealer is SB
            self.small_blind_index = self.dealer_index
            bb_idx = self._next_index_matching(self.small_blind_index, lambda pl: not pl.chips.is_busted)
            assert bb_idx is not None
            self.big_blind_index = bb_idx
        else:
            sb_idx = self._next_index_matching(self.dealer_index, lambda pl: not pl.chips.is_busted)
            assert sb_idx is not None
            self.small_blind_index = sb_idx
            bb_idx = self._next_index_matching(self.small_blind_index, lambda pl: not pl.chips.is_busted)
            assert bb_idx is not None
            self.big_blind_index = bb_idx

        for idx in eligible:
            self.seats[idx].hole_cards = self.deck.deal(2, face_up=True)

        self._post_blind(self.small_blind_index, SMALL_BLIND, "SB")
        self._post_blind(self.big_blind_index, BIG_BLIND, "BB")

        self.current_bet = max(
            self.seats[self.small_blind_index].current_bet,
            self.seats[self.big_blind_index].current_bet,
        )
        self.min_raise = BIG_BLIND
        self.street = "preflop"
        self.current_player_index = self._next_index_matching(self.big_blind_index, lambda pl: pl.can_act)
        self._sync_raise_target()
        self._turn_start_ts = time.monotonic()
        self._slider_changes = 0
        self.log.push(self.t("pk.log_hand", n=self.hand_number))

        if self._should_auto_runout():
            self._runout_to_showdown()
        return True

    def _post_blind(self, idx: int, amt: int, lbl: str) -> None:
        s = self.seats[idx]
        posted = s.chips.bet_up_to(amt)
        s.current_bet += posted
        s.total_hand_bet += posted
        self.pot_manager.add_bet(s.player_id, posted)
        if s.chips.balance == 0:
            s.all_in = True
            s.status_tag = f"{lbl} ALL-IN"
        else:
            s.status_tag = f"{lbl} ${posted}"

    def _current_actor(self) -> PokerSeat | None:
        if self.current_player_index is None or self.street == "showdown":
            return None
        return self.seats[self.current_player_index]

    def get_legal_actions(self, player_id: int) -> dict[str, Any]:
        seat = self._seat_by_id(player_id)
        actor = self._current_actor()
        if seat is None or actor is None or actor.player_id != player_id or not seat.can_act:
            return {"actions": [], "to_call": 0, "min_raise_to": 0, "max_bet_to": 0}
        to_call = max(0, self.current_bet - seat.current_bet)
        max_bet_to = seat.current_bet + seat.chips.balance
        actions = ["fold"]
        if to_call == 0:
            actions.append("check")
            min_bet_to = min(max_bet_to, BIG_BLIND)
            if seat.chips.balance > 0:
                if seat.chips.balance > min_bet_to - seat.current_bet:
                    actions.extend(["bet", "raise"])
                actions.append("all_in")
            return {"actions": actions, "to_call": 0, "min_raise_to": min_bet_to, "max_bet_to": max_bet_to}

        if seat.chips.balance <= to_call:
            actions.append("all_in")
            return {"actions": actions, "to_call": to_call, "min_raise_to": max_bet_to, "max_bet_to": max_bet_to}

        actions.append("call")
        min_raise_to = min(max_bet_to, self.current_bet + max(self.min_raise, BIG_BLIND))
        if max_bet_to > self.current_bet:
            if max_bet_to > min_raise_to:
                actions.extend(["bet", "raise"])
            actions.append("all_in")
        return {"actions": actions, "to_call": to_call, "min_raise_to": min_raise_to, "max_bet_to": max_bet_to}

    def _sync_raise_target(self) -> None:
        actor = self._current_actor()
        if actor is not None:
            legal = self.get_legal_actions(actor.player_id)
            self.raise_target = int(legal["min_raise_to"])

    def _should_auto_runout(self) -> bool:
        in_hand = [s for s in self.seats if s.in_hand]
        if len(in_hand) <= 1:
            return False
        can_bet = [s for s in in_hand if s.can_act]
        if len(can_bet) == 0:
            return True
        if len(can_bet) == 1:
            return can_bet[0].current_bet >= self.current_bet
        return False

    def _is_round_complete(self) -> bool:
        actors = [s for s in self.seats if s.can_act]
        if not actors:
            return True
        return all(s.has_acted and s.current_bet == self.current_bet for s in actors)

    def _advance_street(self) -> None:
        if self.street == "preflop":
            self.community_cards.extend(self.deck.deal(3, True))
            self.street = "flop"
        elif self.street == "flop":
            self.community_cards.extend(self.deck.deal(1, True))
            self.street = "turn"
        elif self.street == "turn":
            self.community_cards.extend(self.deck.deal(1, True))
            self.street = "river"
        elif self.street == "river":
            self._resolve_showdown()
            return

        self.current_bet = 0
        self.min_raise = BIG_BLIND
        for s in self.seats:
            s.current_bet = 0
            s.has_acted = False
            if s.in_hand and not s.all_in:
                s.status_tag = ""

        # Post-flop: first active player left of Dealer
        self.current_player_index = self._next_index_matching(self.dealer_index, lambda pl: pl.can_act)
        self._sync_raise_target()
        self._turn_start_ts = time.monotonic()
        self._slider_changes = 0
        if self.current_player_index is None or self._should_auto_runout():
            self._runout_to_showdown()

    def _runout_to_showdown(self) -> None:
        while len(self.community_cards) < 5:
            self.community_cards.append(self.deck.draw(True))
        self._resolve_showdown()

    def _finish_by_fold(self, winner: PokerSeat) -> None:
        self.street = "showdown"
        self.current_player_index = None
        self.won_by_fold = True
        pot = self.pot_manager.total_pot
        winner.chips.credit(pot)
        self.last_payouts = {winner.player_id: pot}
        self.log.push(f"{winner.name} +{pot} (FOLD)")
        self._post_hand_checks()

    def _resolve_showdown(self) -> None:
        self.street = "showdown"
        self.current_player_index = None
        self.won_by_fold = False

        contenders = [s for s in self.seats if s.in_hand]
        hand_ranks: dict[int, HandRank] = {}
        for s in contenders:
            hand_ranks[s.player_id] = evaluate_poker_hand(s.hole_cards + self.community_cards)

        n = len(self.seats)
        seat_order = [self.seats[(self.dealer_index + 1 + off) % n].player_id for off in range(n)]
        payouts = self.pot_manager.distribute_pots(hand_ranks, seat_order)
        self.last_payouts = {int(pid): int(won) for pid, won in payouts.items()}

        for pid, won in self.last_payouts.items():
            seat = self._seat_by_id(pid)
            if seat is not None:
                seat.chips.credit(won)
                seat.status_tag = f"WIN +{won}"

        if self.last_payouts:
            top_pid = max(self.last_payouts, key=lambda k: self.last_payouts[k])
            top_seat = self._seat_by_id(top_pid)
            if top_seat is not None and top_pid in hand_ranks:
                cat_name = hand_ranks[top_pid].category.name.replace("_", " ")
                self.log.push(f"{top_seat.name} +{self.last_payouts[top_pid]} ({cat_name})")

        self._post_hand_checks()

    def _post_hand_checks(self) -> None:
        p0 = self._seat_by_id(0)
        if p0 is not None:
            self.peak_chips = max(self.peak_chips, p0.chips.balance)
            if p0.hole_cards:
                strength = estimate_poker_strength(p0.hole_cards, self.community_cards)
                self.profiler.record_showdown(game_mode="poker", hand_strength=strength)
            if p0.player_id in self.last_payouts:
                self.play_sfx("win")
                self.particles.emit_burst(320, 210, [COIN_GOLD, ELECTRIC_CYAN])

        eligible = self._active_chip_indices()
        if len(eligible) < 2 or (p0 is not None and p0.chips.is_busted):
            self.match_over = True
            if eligible:
                best_idx = max(eligible, key=lambda i: self.seats[i].chips.balance)
                self.winner = self.seats[best_idx].player_id
            else:
                self.winner = None

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if not isinstance(action, dict):
            return False, "invalid_action"
        atype = action.get("type")

        if atype == "toggle_real_or_lies":
            self.real_or_lies_mode = not self.real_or_lies_mode
            return True, ""

        if atype == "next_hand":
            if self.street != "showdown" or self.match_over:
                return False, "cannot_start_next_hand"
            self._start_hand()
            self.play_sfx("deal")
            return True, ""

        if self.street == "showdown" or self.match_over:
            return False, "hand_over"

        actor = self._current_actor()
        if actor is None or actor.player_id != player_id:
            return False, "not_your_turn"

        legal = self.get_legal_actions(player_id)
        allowed: list[str] = legal["actions"]
        to_call: int = legal["to_call"]
        min_raise_to: int = legal["min_raise_to"]
        max_bet_to: int = legal["max_bet_to"]

        target_bet_to = int(action.get("amount", 0) or 0)
        if atype in ("bet", "raise") and target_bet_to >= max_bet_to:
            atype = "all_in"

        if atype not in allowed:
            return False, "illegal_action"

        bet_for_prof = 0
        if atype == "fold":
            actor.folded = True
            actor.has_acted = True
            actor.status_tag = "FOLD"
            self.pot_manager.mark_folded(actor.player_id)
            self.log.push(f"{actor.name}: FOLD")
            self.play_sfx("click")

        elif atype == "check":
            actor.has_acted = True
            actor.status_tag = "CHECK"
            self.log.push(f"{actor.name}: CHECK")
            self.play_sfx("click")

        elif atype == "call":
            added = actor.chips.bet_up_to(to_call)
            actor.current_bet += added
            actor.total_hand_bet += added
            self.pot_manager.add_bet(actor.player_id, added)
            actor.has_acted = True
            bet_for_prof = added
            if actor.chips.balance == 0:
                actor.all_in = True
                actor.status_tag = f"ALL-IN {actor.current_bet}"
            else:
                actor.status_tag = f"CALL {added}"
            self.log.push(f"{actor.name}: CALL {added}")
            self.play_sfx("chip")

        elif atype in ("bet", "raise"):
            bet_to = max(min_raise_to, min(max_bet_to, target_bet_to))
            need = bet_to - actor.current_bet
            added = actor.chips.bet(need)
            prev_bet = self.current_bet
            actor.current_bet += added
            actor.total_hand_bet += added
            self.pot_manager.add_bet(actor.player_id, added)
            bet_for_prof = added

            raise_diff = actor.current_bet - prev_bet
            if raise_diff >= self.min_raise:
                self.min_raise = raise_diff
            self.current_bet = actor.current_bet
            for other in self.seats:
                if other.player_id != actor.player_id and other.can_act:
                    other.has_acted = False
            actor.has_acted = True
            actor.status_tag = f"RAISE {actor.current_bet}"
            self.log.push(f"{actor.name}: RAISE {actor.current_bet}")
            self.play_sfx("chip")

        elif atype == "all_in":
            added = actor.chips.bet(actor.chips.balance)
            prev_bet = self.current_bet
            actor.current_bet += added
            actor.total_hand_bet += added
            self.pot_manager.add_bet(actor.player_id, added)
            actor.all_in = True
            actor.has_acted = True
            bet_for_prof = added
            actor.status_tag = f"ALL-IN {actor.current_bet}"
            if actor.current_bet > prev_bet:
                raise_diff = actor.current_bet - prev_bet
                if raise_diff >= self.min_raise:
                    self.min_raise = raise_diff
                self.current_bet = actor.current_bet
                for other in self.seats:
                    if other.player_id != actor.player_id and other.can_act:
                        other.has_acted = False
            self.log.push(f"{actor.name}: ALL-IN {actor.current_bet}")
            self.play_sfx("bluff")

        if actor.player_id == 0 and self.real_or_lies_mode:
            dt = max(0.2, time.monotonic() - self._turn_start_ts)
            assess = self.profiler.observe_action(
                game_mode="poker",
                street=self.street,
                action_type=atype,
                bet_amount=bet_for_prof,
                pot_size=max(BIG_BLIND, self.pot_manager.total_pot),
                stack_size=actor.chips.balance,
                decision_time_sec=dt,
                slider_changes=self._slider_changes,
            )
            self.last_verdict = assess.verdict.value
            for s in self.seats:
                if s.is_bot:
                    s.verdict = assess.verdict.value

        remaining = [s for s in self.seats if s.in_hand]
        if len(remaining) == 1:
            self._finish_by_fold(remaining[0])
            return True, ""

        if self._is_round_complete():
            if self._should_auto_runout():
                self._runout_to_showdown()
            else:
                self._advance_street()
            return True, ""

        assert self.current_player_index is not None
        self.current_player_index = self._next_index_matching(self.current_player_index, lambda pl: pl.can_act)
        self._sync_raise_target()
        self._turn_start_ts = time.monotonic()
        self._slider_changes = 0
        return True, ""

    def get_bot_turn_player(self) -> int | None:
        if self.street == "showdown" or self.match_over:
            return None
        actor = self._current_actor()
        if actor is not None and actor.is_bot:
            return actor.player_id
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        seat = self._seat_by_id(player_id)
        if seat is None or self.street == "showdown":
            return None
        legal = self.get_legal_actions(player_id)
        allowed: list[str] = legal["actions"]
        to_call: int = legal["to_call"]
        min_raise_to: int = legal["min_raise_to"]
        max_bet_to: int = legal["max_bet_to"]
        if not allowed:
            return None

        raw_str = estimate_poker_strength(seat.hole_cards, self.community_cards)
        pot = max(1, self.pot_manager.total_pot)
        pot_odds = to_call / (pot + to_call) if to_call > 0 else 0.0

        params = {
            "tight": {"bias": -0.07, "raise_t": 0.72, "bluff": 0.06, "read_w": 0.85},
            "aggressive": {"bias": 0.06, "raise_t": 0.56, "bluff": 0.24, "read_w": 1.05},
            "balanced": {"bias": 0.00, "raise_t": 0.64, "bluff": 0.13, "read_w": 1.00},
            "calculating": {"bias": 0.02, "raise_t": 0.62, "bluff": 0.16, "read_w": 1.35},
        }[seat.personality]

        psych = 0.0
        want_rebluff = False
        if self.real_or_lies_mode and difficulty == "hard":
            assess = self.profiler.last_assessment
            if assess.verdict is Verdict.LIES:
                psych = +0.16 * params["read_w"] * assess.bluff_probability
                if seat.personality in ("aggressive", "calculating"):
                    want_rebluff = self._rng.random() < (0.35 * assess.bluff_probability)
            elif assess.verdict is Verdict.REAL:
                psych = -0.14 * params["read_w"] * assess.real_probability

        noise = self._rng.uniform(-0.04, 0.04)
        eff = max(0.02, min(1.0, raw_str + params["bias"] + psych + noise))

        if to_call == 0:
            should_bet = eff >= params["raise_t"]
            can_bluff = self._rng.random() < (params["bluff"] * (0.5 if difficulty == "easy" else 1.0))
            if (should_bet or can_bluff or want_rebluff) and ("raise" in allowed or "all_in" in allowed):
                desired = max(min_raise_to, int(round((pot * 0.65) / 10.0) * 10))
                desired = min(max_bet_to, desired)
                if "raise" in allowed and desired < max_bet_to:
                    return {"type": "raise", "amount": desired}
                if eff >= 0.84 and "all_in" in allowed:
                    return {"type": "all_in"}
            return {"type": "check"}

        if (eff >= params["raise_t"] + 0.12 or (want_rebluff and raw_str >= 0.34)) and "raise" in allowed:
            r_amt = max(min_raise_to, self.current_bet + max(self.min_raise, int(pot * 0.6)))
            r_amt = min(max_bet_to, int(round(r_amt / 10.0) * 10))
            if r_amt < max_bet_to:
                return {"type": "raise", "amount": r_amt}
        if eff >= 0.85 and "all_in" in allowed:
            return {"type": "all_in"}

        call_thresh = max(0.24, pot_odds + 0.08)
        if eff >= call_thresh:
            if "call" in allowed:
                return {"type": "call"}
            if "all_in" in allowed and eff >= call_thresh + 0.06:
                return {"type": "all_in"}
        return {"type": "fold"}

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        reveal_showdown = self.street == "showdown" and not self.won_by_fold
        seats_out = []
        for s in self.seats:
            can_see_hole = (s.player_id == player_id) or (reveal_showdown and s.in_hand)
            cards_out = [c.to_dict(hidden=not can_see_hole) for c in s.hole_cards]
            seats_out.append(
                {
                    "player_id": s.player_id,
                    "name": s.name,
                    "is_bot": s.is_bot,
                    "personality": s.personality,
                    "chips": s.chips.balance,
                    "hole_cards": cards_out,
                    "current_bet": s.current_bet,
                    "total_hand_bet": s.total_hand_bet,
                    "folded": s.folded,
                    "all_in": s.all_in,
                    "status_tag": s.status_tag,
                    "verdict": s.verdict,
                }
            )
        return {
            "street": self.street,
            "hand_number": self.hand_number,
            "dealer_index": self.dealer_index,
            "small_blind_index": self.small_blind_index,
            "big_blind_index": self.big_blind_index,
            "current_player_index": self.current_player_index,
            "current_bet": self.current_bet,
            "min_raise": self.min_raise,
            "total_pot": self.pot_manager.total_pot,
            "community_cards": [c.to_dict(hidden=False) for c in self.community_cards],
            "seats": seats_out,
            "won_by_fold": self.won_by_fold,
            "real_or_lies_mode": self.real_or_lies_mode,
            "last_verdict": self.last_verdict,
            "match_over": self.match_over,
            "winner": self.winner,
            "log": self.log.export(),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self._client_view = state
        self.street = str(state.get("street", "preflop"))
        self.hand_number = int(state.get("hand_number", 1))
        self.dealer_index = int(state.get("dealer_index", 0))
        self.small_blind_index = int(state.get("small_blind_index", 0))
        self.big_blind_index = int(state.get("big_blind_index", 1))
        self.current_player_index = state.get("current_player_index")
        self.current_bet = int(state.get("current_bet", 0))
        self.min_raise = int(state.get("min_raise", BIG_BLIND))
        self.won_by_fold = bool(state.get("won_by_fold", False))
        self.real_or_lies_mode = bool(state.get("real_or_lies_mode", True))
        self.last_verdict = str(state.get("last_verdict", Verdict.NEUTRAL.value))
        self.match_over = bool(state.get("match_over", False))
        self.winner = state.get("winner")
        self.log.load(state.get("log", []))

        self.community_cards = [c for c in (Card.from_dict(cd) for cd in state.get("community_cards", [])) if c is not None]
        rebuilt: list[PokerSeat] = []
        for sd in state.get("seats", []):
            holes = []
            for cd in sd.get("hole_cards", []):
                parsed = Card.from_dict(cd)
                if parsed is not None:
                    holes.append(parsed)
                else:
                    holes.append(Card(parse_card("2S").rank, parse_card("2S").suit, face_up=False))
            rebuilt.append(
                PokerSeat(
                    player_id=int(sd["player_id"]),
                    name=str(sd["name"]),
                    is_bot=bool(sd.get("is_bot", False)),
                    personality=str(sd.get("personality", "balanced")),
                    chips=ChipStack(int(sd.get("chips", 0))),
                    hole_cards=holes,
                    current_bet=int(sd.get("current_bet", 0)),
                    total_hand_bet=int(sd.get("total_hand_bet", 0)),
                    folded=bool(sd.get("folded", False)),
                    all_in=bool(sd.get("all_in", False)),
                    status_tag=str(sd.get("status_tag", "")),
                    verdict=str(sd.get("verdict", Verdict.NEUTRAL.value)),
                )
            )
        if rebuilt:
            self.seats = rebuilt
        self._sync_raise_target()

    def is_game_over(self) -> bool:
        return self.match_over

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.match_over and self.peak_chips > POKER_START_CHIPS:
            return (self.peak_chips, "CHIPS")
        return None

    def _on_call_or_check(self) -> None:
        legal = self.get_legal_actions(self.local_player_id)
        if "check" in legal["actions"]:
            self.submit_action({"type": "check"})
        elif "call" in legal["actions"]:
            self.submit_action({"type": "call"})

    def _adj_raise(self, delta: int) -> None:
        legal = self.get_legal_actions(self.local_player_id)
        lo, hi = int(legal["min_raise_to"]), int(legal["max_bet_to"])
        if hi <= 0:
            return
        self.raise_target = max(lo, min(hi, self.raise_target + delta))
        self._slider_changes += 1

    def _preset_raise(self, pot_mult: float) -> None:
        legal = self.get_legal_actions(self.local_player_id)
        lo, hi = int(legal["min_raise_to"]), int(legal["max_bet_to"])
        if hi <= 0:
            return
        pot_val = self._client_view.get("total_pot", self.pot_manager.total_pot) if self._client_view else self.pot_manager.total_pot
        target = int(round((self.current_bet + pot_val * pot_mult) / 10.0) * 10)
        self.raise_target = max(lo, min(hi, target))
        self._slider_changes += 1

    def _on_raise(self) -> None:
        self.submit_action({"type": "raise", "amount": self.raise_target})

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if self.btn_rol.handle_event(event, audio=audio):
            return

        if self.match_over:
            if self.is_authoritative:
                self.btn_play_again.handle_event(event, audio=audio)
            return

        if self.street == "showdown":
            if self.is_authoritative:
                self.btn_next_hand.handle_event(event, audio=audio)
            return

        actor = self._current_actor()
        if actor is not None and actor.player_id == self.local_player_id:
            for btn in (
                self.btn_fold,
                self.btn_call,
                self.btn_minus,
                self.btn_plus,
                self.btn_raise,
                self.btn_half_pot,
                self.btn_pot,
                self.btn_allin,
            ):
                if btn.handle_event(event, audio=audio):
                    return

    def update(self, dt: float) -> None:
        self.particles.update(dt)

    def _opponent_slots(self, count: int) -> list[tuple[int, int]]:
        slots_map = {
            1: [(257, 44)],
            2: [(172, 44), (318, 44)],
            3: [(16, 130), (257, 44), (498, 130)],
            4: [(16, 114), (172, 44), (318, 44), (498, 114)],
            5: [(16, 108), (16, 172), (257, 44), (498, 108), (498, 172)],
        }
        return slots_map.get(count, slots_map[5])

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None
        table = pygame.Rect(8, 36, 624, 280)
        draw_panel(surface, table, fill=RETRO_FELT, border=COIN_GOLD, accent=ELECTRIC_CYAN, shadow=False)

        # Top-left ROL toggle + info
        self.btn_rol.active = self.real_or_lies_mode
        if fonts is not None:
            self.btn_rol.draw(surface, fonts, label_override=self.t("bj.rol_on") if self.real_or_lies_mode else self.t("bj.rol_off"))
            fonts.draw_text(surface, self.t("pk.hand_blinds", n=self.hand_number, sb=SMALL_BLIND, bb=BIG_BLIND), (14, 64), size="xs", color=CRISP_WHITE)

        # Top-right Action Log
        self.log.draw(surface, pygame.Rect(458, 40, 166, 56), fonts, title=self.t("card.log"))

        # Center pot + 5 community cards
        pot_val = self._client_view.get("total_pot", self.pot_manager.total_pot) if self._client_view else self.pot_manager.total_pot
        if fonts is not None:
            fonts.draw_text(surface, f"POT: ${pot_val}  •  {self.street.upper()}", (320, 114), size="xs", color=COIN_GOLD, bold=True, align="center")

        for i in range(5):
            cx = 223 + i * 40
            cy = 128
            cr = pygame.Rect(cx, cy, 34, 48)
            if i < len(self.community_cards):
                CardRenderer.draw_playing_card(surface, cr, self.community_cards[i], fonts=fonts)
            else:
                pygame.draw.rect(surface, dim_color(RETRO_FELT, 0.7), cr)
                pygame.draw.rect(surface, dim_color(COIN_GOLD, 0.4), cr, 1)

        # Rotate seat order so local_player_id is at bottom
        local_idx = next((i for i, s in enumerate(self.seats) if s.player_id == self.local_player_id), 0)
        n = len(self.seats)
        ordered = [(local_idx + off) % n for off in range(n)]
        my_seat = self.seats[ordered[0]]
        opp_indices = ordered[1:]
        actor = self._current_actor()

        # Draw opponent pods
        opp_slots = self._opponent_slots(len(opp_indices))
        for idx, (sx, sy) in zip(opp_indices, opp_slots):
            s = self.seats[idx]
            pod = pygame.Rect(sx, sy, 126, 54)
            is_turn = actor is not None and actor.player_id == s.player_id
            verdict_col = Verdict(s.verdict).badge_color if (self.real_or_lies_mode and s.verdict in {v.value for v in Verdict}) else CRT_SLATE
            border = COIN_GOLD if is_turn else (DANGER_RED if s.folded else verdict_col)
            draw_panel(surface, pod, fill=dim_color(DEEP_CABINET, 0.85 if s.folded else 1.0), border=border, shadow=False)

            role_badge = "D" if idx == self.dealer_index else ("SB" if idx == self.small_blind_index else ("BB" if idx == self.big_blind_index else ""))
            if fonts is not None:
                lbl = f"{s.name}" + (f" [{role_badge}]" if role_badge else "")
                fonts.draw_text(surface, lbl[:15], (pod.left + 5, pod.top + 4), size="xs", color=CRISP_WHITE if not s.folded else dim_color(CRISP_WHITE, 0.5), bold=is_turn)
                fonts.draw_text(surface, f"${s.chips.balance}", (pod.left + 5, pod.top + 18), size="xs", color=COIN_GOLD, bold=True)
                if s.status_tag:
                    fonts.draw_text(surface, s.status_tag[:12], (pod.left + 5, pod.top + 33), size="xs", color=ELECTRIC_CYAN if not s.folded else DANGER_RED)

            for ci, c in enumerate(s.hole_cards[:2]):
                CardRenderer.draw_playing_card(surface, pygame.Rect(pod.right - 46 + ci * 20, pod.top + 14, 22, 32), c, fonts=fonts)

        # Draw local player pod at bottom center
        my_pod = pygame.Rect(204, 212, 232, 98)
        my_turn = actor is not None and actor.player_id == my_seat.player_id
        draw_panel(surface, my_pod, fill=DEEP_CABINET, border=COIN_GOLD if my_turn else ELECTRIC_CYAN, accent=COIN_GOLD if my_turn else None, shadow=False)
        my_badge = "D" if local_idx == self.dealer_index else ("SB" if local_idx == self.small_blind_index else ("BB" if local_idx == self.big_blind_index else ""))
        if fonts is not None:
            hdr = f"{my_seat.name}" + (f" [{my_badge}]" if my_badge else "")
            fonts.draw_text(surface, hdr, (my_pod.left + 8, my_pod.top + 6), size="sm", color=ELECTRIC_CYAN, bold=True)
            draw_chip_stack(surface, my_pod.left + 16, my_pod.top + 32, my_seat.chips.balance, fonts=fonts)
            if my_seat.status_tag:
                fonts.draw_text(surface, my_seat.status_tag, (my_pod.left + 8, my_pod.top + 52), size="xs", color=COIN_GOLD, bold=True)
            if my_seat.in_hand and len(my_seat.hole_cards) == 2 and len(self.community_cards) >= 3 and my_seat.hole_cards[0].face_up:
                hr = evaluate_poker_hand(my_seat.hole_cards + self.community_cards)
                fonts.draw_text(surface, self.t(f"pk.cat_{hr.category.value}"), (my_pod.left + 8, my_pod.top + 74), size="xs", color=LASER_GREEN, bold=True)

        for ci, c in enumerate(my_seat.hole_cards[:2]):
            CardRenderer.draw_playing_card(surface, pygame.Rect(my_pod.right - 88 + ci * 40, my_pod.top + 22, 36, 52), c, fonts=fonts, highlight=COIN_GOLD if my_turn else None)

        # Bottom action bar
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))

        if fonts is not None:
            if self.match_over:
                if self.is_authoritative:
                    self.btn_play_again.draw(surface, fonts, label_override=self.t("common.play_again"))
            elif self.street == "showdown":
                if self.is_authoritative:
                    self.btn_next_hand.draw(surface, fonts, label_override=self.t("pk.next_hand"))
                else:
                    fonts.draw_text(surface, self.t("bj.wait_host_next"), (VIRTUAL_W // 2, 340), size="sm", color=ELECTRIC_CYAN, align="center")
            elif my_turn:
                legal = self.get_legal_actions(my_seat.player_id)
                allowed = legal["actions"]
                to_call = legal["to_call"]
                self.btn_fold.enabled = "fold" in allowed
                self.btn_call.enabled = ("check" in allowed) or ("call" in allowed)
                can_r = "raise" in allowed
                self.btn_minus.enabled = can_r
                self.btn_plus.enabled = can_r
                self.btn_raise.enabled = can_r
                self.btn_half_pot.enabled = can_r
                self.btn_pot.enabled = can_r
                self.btn_allin.enabled = "all_in" in allowed

                self.btn_fold.draw(surface, fonts, label_override=self.t("pk.fold"))
                call_lbl = self.t("pk.check") if to_call == 0 else self.t("pk.call_n", n=to_call)
                self.btn_call.draw(surface, fonts, label_override=call_lbl)
                self.btn_minus.draw(surface, fonts)
                draw_panel(surface, pygame.Rect(222, 326, 52, 26), fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
                fonts.draw_text(surface, f"${self.raise_target}", (248, 339), size="xs", color=COIN_GOLD, bold=True, align="center")
                self.btn_plus.draw(surface, fonts)
                self.btn_raise.draw(surface, fonts, label_override=self.t("pk.raise"))
                self.btn_half_pot.draw(surface, fonts)
                self.btn_pot.draw(surface, fonts)
                self.btn_allin.draw(surface, fonts)
            else:
                lbl = self.t("common.bot_thinking") if (actor and actor.is_bot) else self.t("common.wait_turn")
                fonts.draw_text(surface, lbl, (VIRTUAL_W // 2, 340), size="sm", color=COIN_GOLD, align="center")

        self.particles.draw(surface)
