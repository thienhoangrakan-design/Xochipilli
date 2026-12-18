"""Shared Card Table Engine: cards, decks, chips, pots, profiler, Hanafuda spec & pixel-art renderer."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum, IntEnum
from statistics import median
from typing import Any, Optional, Sequence

import pygame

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
    PARCHMENT,
    RETRO_FELT,
    RETRO_ICE,
    RETRO_WOOD,
    RGB,
    dim_color,
)
from core.pixel_art import compile_matrix, draw_panel

DEFAULT_STARTING_CHIPS = 500
MIN_BET = 5


# ---------------------------------------------------------------------------
# Standard 52-card Playing Cards & Deck
# ---------------------------------------------------------------------------
class Suit(Enum):
    """Card suits with code, color flag, and Retro Arcade palette ink."""

    SPADES = ("♠", "black", "S")
    HEARTS = ("♥", "red", "H")
    DIAMONDS = ("♦", "red", "D")
    CLUBS = ("♣", "black", "C")

    @property
    def symbol(self) -> str:
        return self.value[0]

    @property
    def color(self) -> str:
        return self.value[1]

    @property
    def code(self) -> str:
        return self.value[2]

    @property
    def is_red(self) -> bool:
        return self.color == "red"

    @property
    def pixel_color(self) -> RGB:
        return DANGER_RED if self.is_red else INK_BLACK


class Rank(IntEnum):
    """Standard poker card ranks (Ace high = 14)."""

    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14

    @property
    def label(self) -> str:
        labels = {
            Rank.JACK: "J",
            Rank.QUEEN: "Q",
            Rank.KING: "K",
            Rank.ACE: "A",
        }
        return labels.get(self, str(int(self)))

    @property
    def blackjack_value(self) -> int:
        if self is Rank.ACE:
            return 11
        if self >= Rank.TEN:
            return 10
        return int(self)


@dataclass
class Card:
    """Standard playing card with mutable face_up state and JSON serialization."""

    rank: Rank
    suit: Suit
    face_up: bool = True

    @property
    def short_name(self) -> str:
        return f"{self.rank.label}{self.suit.symbol}"

    @property
    def code(self) -> str:
        rank_code = "T" if self.rank is Rank.TEN else self.rank.label
        return f"{rank_code}{self.suit.code}"

    @property
    def is_red(self) -> bool:
        return self.suit.is_red

    @property
    def blackjack_value(self) -> int:
        return self.rank.blackjack_value

    def to_dict(self, hidden: bool = False) -> dict[str, Any]:
        if hidden or not self.face_up:
            return {"hidden": True}
        return {"code": self.code, "face_up": True}

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> Card | None:
        if not data or data.get("hidden"):
            return None
        code = str(data.get("code", ""))
        if not code:
            return None
        c = parse_card(code)
        c.face_up = bool(data.get("face_up", True))
        return c

    def _sort_key(self) -> tuple[int, str]:
        return (int(self.rank), self.suit.code)

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Card):
            return NotImplemented
        return self._sort_key() < other._sort_key()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Card):
            return NotImplemented
        return self.rank == other.rank and self.suit == other.suit

    def __hash__(self) -> int:
        return hash((self.rank, self.suit))

    def __str__(self) -> str:
        return self.short_name if self.face_up else "??"


def parse_card(code: str) -> Card:
    """Parse a compact card code such as 'AS', 'TH', '7D', '10C' into a Card."""
    cleaned = code.strip().upper()
    if len(cleaned) < 2:
        raise ValueError(f"Invalid card code: {code!r}")

    suit_char = cleaned[-1]
    rank_str = cleaned[:-1]

    suit_map = {
        "S": Suit.SPADES,
        "♠": Suit.SPADES,
        "H": Suit.HEARTS,
        "♥": Suit.HEARTS,
        "D": Suit.DIAMONDS,
        "♦": Suit.DIAMONDS,
        "C": Suit.CLUBS,
        "♣": Suit.CLUBS,
    }
    rank_map = {
        "2": Rank.TWO,
        "3": Rank.THREE,
        "4": Rank.FOUR,
        "5": Rank.FIVE,
        "6": Rank.SIX,
        "7": Rank.SEVEN,
        "8": Rank.EIGHT,
        "9": Rank.NINE,
        "10": Rank.TEN,
        "T": Rank.TEN,
        "J": Rank.JACK,
        "Q": Rank.QUEEN,
        "K": Rank.KING,
        "A": Rank.ACE,
    }

    if rank_str not in rank_map or suit_char not in suit_map:
        raise ValueError(f"Invalid card code: {code!r}")
    return Card(rank=rank_map[rank_str], suit=suit_map[suit_char])


class Deck:
    """Shufflable standard 52-card deck / multi-deck shoe with discard & zone transfer."""

    def __init__(self, num_decks: int = 1, seed: Optional[int] = None) -> None:
        if num_decks < 1:
            raise ValueError("num_decks must be >= 1")
        self.num_decks = num_decks
        self._rng = random.Random(seed)
        self._cards: list[Card] = []
        self.discard_pile: list[Card] = []
        self.custom_cards: bool = False
        self.reset(shuffle=True)

    @property
    def remaining(self) -> int:
        return len(self._cards)

    def reset(self, shuffle: bool = True) -> None:
        """Rebuild the deck/shoe and optionally shuffle it."""
        self.custom_cards = False
        self._cards = [
            Card(rank=rank, suit=suit)
            for _ in range(self.num_decks)
            for suit in Suit
            for rank in Rank
        ]
        self.discard_pile = []
        if shuffle:
            self.shuffle()

    def shuffle(self) -> None:
        self._rng.shuffle(self._cards)

    def draw(self, face_up: bool = True) -> Card:
        if not self._cards:
            raise IndexError("Cannot draw from an empty deck")
        card = self._cards.pop()
        card.face_up = face_up
        return card

    def deal(self, count: int, face_up: bool = True) -> list[Card]:
        if count < 0:
            raise ValueError("count must be >= 0")
        if count > len(self._cards):
            raise IndexError(f"Requested {count} cards, only {len(self._cards)} left")
        return [self.draw(face_up=face_up) for _ in range(count)]

    def discard(self, card: Card) -> None:
        card.face_up = True
        self.discard_pile.append(card)

    @staticmethod
    def move_card(src: list[Card], dst: list[Card], card: Card, face_up: bool | None = None) -> bool:
        """Move a card cleanly between zones (Deck/Hand/Table/Discard)."""
        if card not in src:
            return False
        src.remove(card)
        if face_up is not None:
            card.face_up = face_up
        dst.append(card)
        return True

    def needs_reshuffle(self, min_cards: int = 20) -> bool:
        return len(self._cards) < min_cards

    def set_cards(self, cards: list[Card]) -> None:
        self._cards = list(cards)
        self.custom_cards = True


# ---------------------------------------------------------------------------
# Chips & Side-Pot Manager (adapted from real-or-lies-cards/core/chips.py)
# ---------------------------------------------------------------------------
@dataclass
class ChipStack:
    """Tracks a single player's chip balance."""

    balance: int = DEFAULT_STARTING_CHIPS

    def __post_init__(self) -> None:
        if self.balance < 0:
            raise ValueError("Chip balance cannot be negative")

    @property
    def is_busted(self) -> bool:
        return self.balance <= 0

    def can_afford(self, amount: int) -> bool:
        return amount >= 0 and self.balance >= amount

    def bet(self, amount: int) -> int:
        if amount < 0:
            raise ValueError("Bet amount cannot be negative")
        if amount > self.balance:
            raise ValueError(f"Insufficient chips: tried to bet {amount}, have {self.balance}")
        self.balance -= amount
        return amount

    def bet_up_to(self, amount: int) -> int:
        if amount < 0:
            raise ValueError("Bet amount cannot be negative")
        actual = min(self.balance, amount)
        self.balance -= actual
        return actual

    def credit(self, amount: int) -> int:
        if amount < 0:
            raise ValueError("Credit amount cannot be negative")
        self.balance += amount
        return self.balance

    def reset(self, amount: int = DEFAULT_STARTING_CHIPS) -> None:
        if amount < 0:
            raise ValueError("Reset amount cannot be negative")
        self.balance = amount


@dataclass(frozen=True)
class SidePot:
    """Represents a main pot or side pot slice with eligible contenders."""

    amount: int
    eligible_player_ids: tuple[Any, ...]


@dataclass
class PotManager:
    """Manages total pot, multi-way all-in side pots, and showdown distribution."""

    contributions: dict[Any, int] = field(default_factory=dict)
    folded: set[Any] = field(default_factory=set)

    def reset(self) -> None:
        self.contributions.clear()
        self.folded.clear()

    def add_bet(self, player_id: Any, amount: int) -> None:
        if amount < 0:
            raise ValueError("Contribution cannot be negative")
        if amount == 0:
            return
        self.contributions[player_id] = self.contributions.get(player_id, 0) + amount

    def mark_folded(self, player_id: Any) -> None:
        self.folded.add(player_id)

    @property
    def total_pot(self) -> int:
        return sum(self.contributions.values())

    def contribution_of(self, player_id: Any) -> int:
        return self.contributions.get(player_id, 0)

    def calculate_side_pots(self) -> list[SidePot]:
        positive = {pid: amt for pid, amt in self.contributions.items() if amt > 0}
        if not positive:
            return []

        levels = sorted(set(positive.values()))
        raw_pots: list[tuple[int, tuple[Any, ...]]] = []
        prev_level = 0

        for level in levels:
            delta = level - prev_level
            contributors = [pid for pid, amt in positive.items() if amt >= level]
            slice_amount = delta * len(contributors)
            eligible = tuple(sorted((pid for pid in contributors if pid not in self.folded), key=str))
            prev_level = level

            if slice_amount <= 0:
                continue

            if not eligible:
                if raw_pots:
                    last_amt, last_elig = raw_pots[-1]
                    raw_pots[-1] = (last_amt + slice_amount, last_elig)
                continue

            if raw_pots and raw_pots[-1][1] == eligible:
                last_amt, last_elig = raw_pots[-1]
                raw_pots[-1] = (last_amt + slice_amount, last_elig)
            else:
                raw_pots.append((slice_amount, eligible))

        return [SidePot(amount=amt, eligible_player_ids=elig) for amt, elig in raw_pots]

    def distribute_pots(
        self,
        hand_ranks: dict[Any, Any],
        seat_order: Sequence[Any],
    ) -> dict[Any, int]:
        payouts: dict[Any, int] = {}
        order_index = {pid: idx for idx, pid in enumerate(seat_order)}

        for pot in self.calculate_side_pots():
            contenders = [pid for pid in pot.eligible_player_ids if pid in hand_ranks]
            if not contenders:
                if len(pot.eligible_player_ids) == 1:
                    sole = pot.eligible_player_ids[0]
                    payouts[sole] = payouts.get(sole, 0) + pot.amount
                continue

            best_rank = max(hand_ranks[pid] for pid in contenders)
            winners = [pid for pid in contenders if hand_ranks[pid] == best_rank]
            winners.sort(key=lambda pid: order_index.get(pid, 10**6))

            share, remainder = divmod(pot.amount, len(winners))
            for idx, winner_id in enumerate(winners):
                won = share + (1 if idx < remainder else 0)
                payouts[winner_id] = payouts.get(winner_id, 0) + won

        return payouts


# ---------------------------------------------------------------------------
# Real or Lies Psychological Profiler (adapted from real-or-lies-cards/core/profiler.py)
# ---------------------------------------------------------------------------
class Verdict(Enum):
    """Psychological verdict used by optional Real or Lies mode."""

    NEUTRAL = "neutral"
    SUSPICIOUS = "suspicious"
    LIES = "lies"
    REAL = "real"

    @property
    def badge_color(self) -> RGB:
        return {
            Verdict.NEUTRAL: CRT_SLATE,
            Verdict.SUSPICIOUS: COIN_GOLD,
            Verdict.LIES: DANGER_RED,
            Verdict.REAL: ELECTRIC_CYAN,
        }[self]


@dataclass(frozen=True)
class ShowdownRecord:
    game_mode: str
    had_spike: bool
    was_hesitant: bool
    was_aggressive: bool
    hand_strength: float
    was_bluff: bool


@dataclass(frozen=True)
class ProfileAssessment:
    verdict: Verdict
    bluff_probability: float
    real_probability: float
    suspicion_score: float
    bet_spike_score: float
    hesitation_score: float
    showdown_bluff_rate: float
    reason_tags: tuple[str, ...]
    summary_key: str


def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


@dataclass
class PlayerProfiler:
    """Tracks betting spikes, decision hesitation & showdown bluff rate."""

    max_history: int = 40
    bet_history: list[int] = field(default_factory=list)
    decision_times: list[float] = field(default_factory=list)
    showdown_records: list[ShowdownRecord] = field(default_factory=list)

    _low_bet_streak: int = 0
    _hand_max_spike: float = 0.0
    _hand_max_hesitation: float = 0.0
    _hand_aggressive: bool = False
    _last_assessment: ProfileAssessment = field(
        default_factory=lambda: ProfileAssessment(
            verdict=Verdict.NEUTRAL,
            bluff_probability=0.30,
            real_probability=0.30,
            suspicion_score=10.0,
            bet_spike_score=0.0,
            hesitation_score=0.0,
            showdown_bluff_rate=0.50,
            reason_tags=(),
            summary_key="rol.sum_neutral",
        )
    )

    def reset_all(self) -> None:
        self.bet_history.clear()
        self.decision_times.clear()
        self.showdown_records.clear()
        self._low_bet_streak = 0
        self.start_new_hand()
        self._last_assessment = ProfileAssessment(
            verdict=Verdict.NEUTRAL,
            bluff_probability=0.30,
            real_probability=0.30,
            suspicion_score=10.0,
            bet_spike_score=0.0,
            hesitation_score=0.0,
            showdown_bluff_rate=0.50,
            reason_tags=(),
            summary_key="rol.sum_neutral",
        )

    def start_new_hand(self) -> None:
        self._hand_max_spike = 0.0
        self._hand_max_hesitation = 0.0
        self._hand_aggressive = False

    @property
    def last_assessment(self) -> ProfileAssessment:
        return self._last_assessment

    @property
    def avg_decision_time(self) -> float:
        if not self.decision_times:
            return 2.5
        return sum(self.decision_times) / len(self.decision_times)

    @property
    def baseline_bet(self) -> float:
        if not self.bet_history:
            return 20.0
        return float(median(self.bet_history))

    def _spike_bluff_prior(self) -> float:
        spike_recs = [r for r in self.showdown_records if r.had_spike]
        bluffs = sum(1 for r in spike_recs if r.was_bluff)
        return (bluffs + 1.3) / (len(spike_recs) + 2.4)

    def _hesitation_bluff_prior(self) -> float:
        hes_recs = [r for r in self.showdown_records if r.was_hesitant]
        bluffs = sum(1 for r in hes_recs if r.was_bluff)
        return (bluffs + 1.2) / (len(hes_recs) + 2.2)

    def _overall_bluff_rate(self) -> float:
        if not self.showdown_records:
            return 0.45
        return sum(1 for r in self.showdown_records if r.was_bluff) / len(self.showdown_records)

    def observe_action(
        self,
        *,
        game_mode: str,
        street: str,
        action_type: str,
        bet_amount: int = 0,
        pot_size: int = 0,
        stack_size: int = 500,
        decision_time_sec: float = 2.0,
        slider_changes: int = 0,
    ) -> ProfileAssessment:
        act = action_type.lower()
        aggressive_actions = {"bet", "raise", "all_in", "double", "wager"}
        is_aggressive = act in aggressive_actions and bet_amount > 0

        baseline = max(10.0, self.baseline_bet)
        ratio_vs_baseline = bet_amount / baseline if bet_amount > 0 else 0.0
        pot_ratio = bet_amount / max(20.0, float(pot_size)) if pot_size > 0 and bet_amount > 0 else 0.0
        stack_ratio = bet_amount / max(1.0, float(stack_size + bet_amount)) if bet_amount > 0 else 0.0

        spike = 0.0
        tags: list[str] = []
        if bet_amount > 0:
            if self._low_bet_streak >= 2 and (ratio_vs_baseline >= 2.2 or bet_amount >= baseline + 35):
                spike = _clamp(0.55 + (ratio_vs_baseline - 2.0) * 0.14 + self._low_bet_streak * 0.05)
                tags.append("low_streak_spike")
            elif ratio_vs_baseline >= 2.5 and bet_amount >= 35:
                spike = _clamp(0.42 + (ratio_vs_baseline - 2.2) * 0.14)
                tags.append("bet_spike")
            if pot_size >= 20 and pot_ratio >= 1.15:
                spike = max(spike, _clamp(0.48 + (pot_ratio - 1.0) * 0.28))
                if "bet_spike" not in tags and "low_streak_spike" not in tags:
                    tags.append("overbet")
            if act == "all_in" or stack_ratio >= 0.45:
                spike = max(spike, 0.78 if len(self.bet_history) >= 2 and baseline <= 40 else 0.55)
                tags.append("all_in_spike" if act == "all_in" else "big_commit")
        spike_score = round(_clamp(spike), 3)

        dt = max(0.1, min(30.0, float(decision_time_sec)))
        base_t = max(1.0, self.avg_decision_time)
        t_ratio = dt / base_t
        t_score = 0.0
        if dt >= 2.2 and t_ratio >= 1.35:
            t_score = _clamp((t_ratio - 1.25) / 1.35)
            tags.append("slow_decision")
        elif dt >= 6.0:
            t_score = _clamp((dt - 4.0) / 6.0)
            tags.append("slow_decision")
        s_score = 0.0
        if slider_changes >= 2:
            s_score = _clamp((slider_changes - 1) / 3.5)
            tags.append("slider_fidget")
        hesitation_score = round(_clamp(max(t_score, s_score) * 0.72 + min(t_score, s_score) * 0.45), 3)
        if dt <= base_t * 0.75 and dt <= 2.2 and slider_changes <= 1:
            tags.append("fast_confident")

        baseline_before = self.baseline_bet
        self.decision_times.append(max(0.2, min(30.0, dt)))
        if len(self.decision_times) > self.max_history:
            self.decision_times.pop(0)

        if bet_amount > 0 and act in {"bet", "raise", "all_in", "call", "wager", "double"}:
            low_thresh = max(20.0, baseline_before * 0.90)
            if bet_amount <= low_thresh and spike_score < 0.35:
                self._low_bet_streak += 1
            elif spike_score >= 0.40:
                self._low_bet_streak = 0
            else:
                self._low_bet_streak = max(0, self._low_bet_streak - 1)
            self.bet_history.append(int(bet_amount))
            if len(self.bet_history) > self.max_history:
                self.bet_history.pop(0)

        self._hand_max_spike = max(self._hand_max_spike, spike_score)
        self._hand_max_hesitation = max(self._hand_max_hesitation, hesitation_score)
        if is_aggressive:
            self._hand_aggressive = True

        p_bluff_spike = self._spike_bluff_prior()
        p_bluff_hes = self._hesitation_bluff_prior()
        spike_recs_count = sum(1 for r in self.showdown_records if r.had_spike)

        bluff_prob = 0.28
        real_prob = 0.28
        if act == "fold":
            bluff_prob, real_prob = 0.15, 0.10
            suspicion = round(hesitation_score * 25.0, 1)
            verdict = Verdict.NEUTRAL
            summary_key = "rol.sum_fold"
        else:
            if spike_score > 0.15:
                if spike_recs_count >= 2 and p_bluff_spike < 0.38:
                    real_prob += spike_score * (1.0 - p_bluff_spike) * 0.62
                    bluff_prob += spike_score * p_bluff_spike * 0.28
                    tags.append("proven_value_bettor")
                else:
                    bluff_prob += spike_score * (0.35 + 0.45 * p_bluff_spike)
                    real_prob += spike_score * (1.0 - p_bluff_spike) * 0.35
                    if spike_recs_count >= 2 and p_bluff_spike >= 0.65:
                        tags.append("known_bluffer")
            if hesitation_score > 0.15:
                bluff_prob += hesitation_score * (0.28 + 0.38 * p_bluff_hes)
                real_prob -= hesitation_score * 0.12
            if is_aggressive and "fast_confident" in tags and hesitation_score < 0.20:
                if spike_score < 0.45 or (spike_recs_count >= 2 and p_bluff_spike < 0.42):
                    real_prob += 0.34
                    bluff_prob -= 0.08
                else:
                    real_prob += 0.18
            if is_aggressive and spike_score < 0.25 and hesitation_score < 0.20 and bet_amount >= 20:
                real_prob += 0.20
            if not is_aggressive and hesitation_score >= 0.45:
                bluff_prob = max(bluff_prob, 0.46 + hesitation_score * 0.22)

            bluff_prob = round(_clamp(bluff_prob, 0.05, 0.96), 3)
            real_prob = round(_clamp(real_prob, 0.05, 0.96), 3)
            suspicion = round(
                _clamp(spike_score * 0.48 + hesitation_score * 0.42 + max(0.0, bluff_prob - 0.35) * 0.55) * 100.0,
                1,
            )

            if bluff_prob >= 0.60 and bluff_prob >= real_prob + 0.08:
                verdict = Verdict.LIES
                summary_key = "rol.sum_lies"
            elif real_prob >= 0.58 and real_prob >= bluff_prob + 0.10:
                verdict = Verdict.REAL
                summary_key = "rol.sum_real"
            elif suspicion >= 35.0 or bluff_prob >= 0.45:
                verdict = Verdict.SUSPICIOUS
                summary_key = "rol.sum_suspicious"
            else:
                verdict = Verdict.NEUTRAL
                summary_key = "rol.sum_neutral"

        assessment = ProfileAssessment(
            verdict=verdict,
            bluff_probability=bluff_prob,
            real_probability=real_prob,
            suspicion_score=suspicion,
            bet_spike_score=spike_score,
            hesitation_score=hesitation_score,
            showdown_bluff_rate=round(self._overall_bluff_rate(), 3),
            reason_tags=tuple(dict.fromkeys(tags)),
            summary_key=summary_key,
        )
        self._last_assessment = assessment
        return assessment

    def record_showdown(self, *, game_mode: str, hand_strength: float, was_aggressive: bool | None = None) -> ShowdownRecord:
        strength = _clamp(hand_strength, 0.0, 1.0)
        had_spike = self._hand_max_spike >= 0.40
        was_hesitant = self._hand_max_hesitation >= 0.35
        aggressive = self._hand_aggressive if was_aggressive is None else was_aggressive
        was_bluff = (aggressive or had_spike) and strength < 0.42

        rec = ShowdownRecord(
            game_mode=game_mode,
            had_spike=had_spike,
            was_hesitant=was_hesitant,
            was_aggressive=aggressive,
            hand_strength=round(strength, 3),
            was_bluff=was_bluff,
        )
        self.showdown_records.append(rec)
        if len(self.showdown_records) > self.max_history:
            self.showdown_records.pop(0)
        return rec


# ---------------------------------------------------------------------------
# Hanafuda 48-Card Specification (12 months x 4 cards)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class HanafudaCard:
    id: int
    month: int
    category: str   # "bright" | "animal" | "ribbon" | "chaff"
    subtype: str    # specific motif / yaku tag
    name_vi: str
    name_en: str


_HANAFUDA_MONTHS_VI = {
    1: "T1 Thông",
    2: "T2 Mơ",
    3: "T3 Anh đào",
    4: "T4 Tử đằng",
    5: "T5 Diên vĩ",
    6: "T6 Mẫu đơn",
    7: "T7 Cỏ ba lá",
    8: "T8 Cỏ lau",
    9: "T9 Hoa cúc",
    10: "T10 Lá phong",
    11: "T11 Liễu",
    12: "T12 Hắc đồng",
}

_HANAFUDA_MONTHS_EN = {
    1: "M1 Pine",
    2: "M2 Plum",
    3: "M3 Sakura",
    4: "M4 Wisteria",
    5: "M5 Iris",
    6: "M6 Peony",
    7: "M7 Clover",
    8: "M8 Pampas",
    9: "M9 Mum",
    10: "M10 Maple",
    11: "M11 Willow",
    12: "M12 Paulownia",
}


def _build_hanafuda_spec() -> tuple[HanafudaCard, ...]:
    raw = [
        # M1 Pine
        (1, "bright", "crane", "Hạc & Thông", "Crane & Pine"),
        (1, "ribbon", "poetry_red", "Dải thơ đỏ Thông", "Pine Red Poetry"),
        (1, "chaff", "plain", "Thông thường A", "Pine Chaff A"),
        (1, "chaff", "plain", "Thông thường B", "Pine Chaff B"),
        # M2 Plum Blossom
        (2, "animal", "warbler", "Oanh & Hoa mơ", "Bush Warbler"),
        (2, "ribbon", "poetry_red", "Dải thơ đỏ Mơ", "Plum Red Poetry"),
        (2, "chaff", "plain", "Hoa mơ thường A", "Plum Chaff A"),
        (2, "chaff", "plain", "Hoa mơ thường B", "Plum Chaff B"),
        # M3 Cherry Blossom
        (3, "bright", "curtain", "Màn che Anh đào", "Sakura Curtain"),
        (3, "ribbon", "poetry_red", "Dải thơ đỏ Anh đào", "Sakura Red Poetry"),
        (3, "chaff", "plain", "Anh đào thường A", "Sakura Chaff A"),
        (3, "chaff", "plain", "Anh đào thường B", "Sakura Chaff B"),
        # M4 Wisteria
        (4, "animal", "cuckoo", "Chim cu & Tử đằng", "Cuckoo"),
        (4, "ribbon", "plain_ribbon", "Dải đỏ Tử đằng", "Wisteria Ribbon"),
        (4, "chaff", "plain", "Tử đằng thường A", "Wisteria Chaff A"),
        (4, "chaff", "plain", "Tử đằng thường B", "Wisteria Chaff B"),
        # M5 Iris
        (5, "animal", "bridge", "Cầu ván & Diên vĩ", "Eight-Plank Bridge"),
        (5, "ribbon", "plain_ribbon", "Dải đỏ Diên vĩ", "Iris Ribbon"),
        (5, "chaff", "plain", "Diên vĩ thường A", "Iris Chaff A"),
        (5, "chaff", "plain", "Diên vĩ thường B", "Iris Chaff B"),
        # M6 Peony
        (6, "animal", "butterfly", "Bướm & Mẫu đơn", "Butterflies"),
        (6, "ribbon", "blue_ribbon", "Dải xanh Mẫu đơn", "Peony Blue Ribbon"),
        (6, "chaff", "plain", "Mẫu đơn thường A", "Peony Chaff A"),
        (6, "chaff", "plain", "Mẫu đơn thường B", "Peony Chaff B"),
        # M7 Bush Clover
        (7, "animal", "boar", "Lợn rừng & Cỏ", "Wild Boar"),
        (7, "ribbon", "plain_ribbon", "Dải đỏ Cỏ ba lá", "Clover Ribbon"),
        (7, "chaff", "plain", "Cỏ ba lá thường A", "Clover Chaff A"),
        (7, "chaff", "plain", "Cỏ ba lá thường B", "Clover Chaff B"),
        # M8 Pampas Grass
        (8, "bright", "moon", "Trăng tròn", "Full Moon"),
        (8, "animal", "geese", "Đàn ngỗng trời", "Flying Geese"),
        (8, "chaff", "plain", "Cỏ lau thường A", "Pampas Chaff A"),
        (8, "chaff", "plain", "Cỏ lau thường B", "Pampas Chaff B"),
        # M9 Chrysanthemum
        (9, "animal", "sake_cup", "Chén rượu Sake", "Sake Cup"),
        (9, "ribbon", "blue_ribbon", "Dải xanh Hoa cúc", "Mum Blue Ribbon"),
        (9, "chaff", "plain", "Hoa cúc thường A", "Mum Chaff A"),
        (9, "chaff", "plain", "Hoa cúc thường B", "Mum Chaff B"),
        # M10 Maple
        (10, "animal", "deer", "Hươu & Lá phong", "Deer & Maple"),
        (10, "ribbon", "blue_ribbon", "Dải xanh Lá phong", "Maple Blue Ribbon"),
        (10, "chaff", "plain", "Lá phong thường A", "Maple Chaff A"),
        (10, "chaff", "plain", "Lá phong thường B", "Maple Chaff B"),
        # M11 Willow
        (11, "bright", "rain_man", "Người che ô (Mưa)", "Rain Man"),
        (11, "animal", "swallow", "Chim én & Liễu", "Swallow"),
        (11, "ribbon", "plain_ribbon", "Dải đỏ Liễu", "Willow Ribbon"),
        (11, "chaff", "lightning", "Sấm sét (Liễu)", "Lightning Chaff"),
        # M12 Paulownia
        (12, "bright", "phoenix", "Phượng hoàng", "Phoenix"),
        (12, "chaff", "plain", "Hắc đồng thường A", "Paulownia Chaff A"),
        (12, "chaff", "plain", "Hắc đồng thường B", "Paulownia Chaff B"),
        (12, "chaff", "plain", "Hắc đồng thường C", "Paulownia Chaff C"),
    ]
    return tuple(
        HanafudaCard(id=idx, month=m, category=cat, subtype=sub, name_vi=nvi, name_en=nen)
        for idx, (m, cat, sub, nvi, nen) in enumerate(raw)
    )


HANAFUDA_DECK_SPEC: tuple[HanafudaCard, ...] = _build_hanafuda_spec()
HANAFUDA_BY_ID: dict[int, HanafudaCard] = {c.id: c for c in HANAFUDA_DECK_SPEC}


def make_hanafuda_deck(seed: int | None = None) -> list[int]:
    """Return a shuffled list of all 48 Hanafuda card IDs (0..47)."""
    ids = [c.id for c in HANAFUDA_DECK_SPEC]
    random.Random(seed).shuffle(ids)
    return ids


def hanafuda_month_label(month: int, lang: str = "vi") -> str:
    return (_HANAFUDA_MONTHS_VI if lang == "vi" else _HANAFUDA_MONTHS_EN).get(month, str(month))


# ---------------------------------------------------------------------------
# Procedural Pixel Art Matrices (Suits & Role Icons)
# ---------------------------------------------------------------------------
_SUIT_PATTERNS: dict[Suit, list[str]] = {
    Suit.SPADES: [
        "...#...",
        "..###..",
        ".#####.",
        "#######",
        "#######",
        ".##.##.",
        "...#...",
        "..###..",
    ],
    Suit.HEARTS: [
        ".......",
        ".##.##.",
        "#######",
        "#######",
        ".#####.",
        "..###..",
        "...#...",
        ".......",
    ],
    Suit.DIAMONDS: [
        "...#...",
        "..###..",
        ".#####.",
        "#######",
        ".#####.",
        "..###..",
        "...#...",
        ".......",
    ],
    Suit.CLUBS: [
        "..###..",
        "..###..",
        ".#####.",
        "#######",
        "#######",
        ".##.##.",
        "...#...",
        "..###..",
    ],
}

ROLE_ICONS: dict[str, list[str]] = {
    # Love Letter (8)
    "guard": [
        "................",
        ".....CCCCCC.....",
        "....CCCCCCCC....",
        "...CCCCCCCCCC...",
        "...CCWWWWWWCC...",
        "....CWWKKWWC....",
        "....CCCCCCCC....",
        "...CCSSSSSSCC...",
        "..CCSSGGGGSSCC..",
        "..CCSSSSSSSSCC..",
        "...CCSSSSSSCC...",
        "....CC....CC....",
        "....CC....CC....",
        "...CCC....CCC...",
        "................",
        "................",
    ],
    "priest": [
        "................",
        "......GGGG......",
        "......GGGG......",
        "....GGGGGGGG....",
        "......GGGG......",
        "......GGGG......",
        "....PPPPPPPP....",
        "...PPPPPPPPPP...",
        "...PPWWWWWWPP...",
        "...PPPPPPPPPP...",
        "....PPPPPPPP....",
        "....PPGGGGPP....",
        "....PPPPPPPP....",
        "...PPPPPPPPPP...",
        "................",
        "................",
    ],
    "baron": [
        "................",
        ".......CC.......",
        "......CCCC......",
        "......CCCC......",
        "......CCCC......",
        "......CCCC......",
        "......CCCC......",
        "......CCCC......",
        "...GGGGGGGGGG...",
        "....GGGGGGGG....",
        "......GGGG......",
        "......DDDD......",
        "......DDDD......",
        ".....GGGGGG.....",
        "................",
        "................",
    ],
    "handmaid": [
        "................",
        "....CCCCCCCC....",
        "...CCWWWWWWCC...",
        "...CCWIIIIWCC...",
        "...CCWIGGIWCC...",
        "...CCWIGGIWCC...",
        "...CCWIIIIWCC...",
        "....CCWWWWCC....",
        "....CCIIIIIC....",
        ".....CCIIICC....",
        "......CCCCC.....",
        ".......CCC......",
        "........C.......",
        "................",
        "................",
        "................",
    ],
    "prince": [
        "................",
        "....OO....OO....",
        "....OO.OO.OO....",
        "....OOOOOOOO....",
        ".....OOOOOO.....",
        ".....VVVVVV.....",
        ".....VKKVKV.....",
        ".....VVVVVV.....",
        "....CCCCCCCC....",
        "...CCGGGGGGCC...",
        "...CCCCCCCCCC...",
        "....CCCCCCCC....",
        "....CC....CC....",
        "...CCC....CCC...",
        "................",
        "................",
    ],
    "king": [
        "................",
        "..G....GG....G..",
        "..GG..GGGG..GG..",
        "..GGGGGGGGGGGG..",
        "..GGCGGGGCGGCG..",
        "..GGGGGGGGGGGG..",
        "...VVVVVVVVVV...",
        "...VVKKVVKKVV...",
        "...VVVVVVVVVV...",
        "..RRRRRRRRRRRR..",
        "..RRGGGGGGGGRR..",
        "..RRRRRRRRRRRR..",
        "...RRRRRRRRRR...",
        "................",
        "................",
        "................",
    ],
    "countess": [
        "................",
        ".....MM..MM.....",
        "....MMMMMMMM....",
        "....MMGGGGMM....",
        "....PPPPPPPP....",
        "....PVVVVVVP....",
        ".....VVVVVV.....",
        "...MMMMMMMMMM...",
        "..MMGGGGGGGGMM..",
        "..MMMMMMMMMMMM..",
        "...MMMMMMMMMM...",
        "...MM......MM...",
        "................",
        "................",
        "................",
        "................",
    ],
    "princess": [
        "................",
        "......GGGG......",
        "....GGMMMMGG....",
        "....GGGGGGGG....",
        ".....VVVVVV.....",
        ".....VKKVKV.....",
        "....MMMMMMMM....",
        "...MMWWWWWWMM...",
        "..MMMWWWWWWMMA..".replace("A", "."),
        "..MMMMMMMMMMMM..",
        "...MMMMMMMMMM...",
        "....MM....MM....",
        "................",
        "................",
        "................",
        "................",
    ],
    # Coup (5)
    "duke": [
        "................",
        "...GGGGGGGGGG...",
        "..GGGGGGGGGGGG..",
        "..GGMMMMMMMMGG..",
        "..GGGGGGGGGGGG..",
        "..GGGGCCCCGGGG..",
        "..GGGGGGGGGGGG..",
        "...PPPPPPPPPP...",
        "..PPPPGGGGPPPP..",
        "..PPPPPPPPPPPP..",
        "...PPPPPPPPPP...",
        "....PP....PP....",
        "................",
        "................",
        "................",
        "................",
    ],
    "assassin": [
        "................",
        "...........RR...",
        "..........RRR...",
        ".........RRWR...",
        "........RRWR....",
        ".......RRWR.....",
        "......RRWR......",
        "..KK.RRWR.......",
        "...KKRWR........",
        "....KKK.........",
        "...DDKKK........",
        "..DD..KK........",
        "................",
        "................",
        "................",
        "................",
    ],
    "captain": [
        "................",
        "....CCCCCCCC....",
        "...CCWWWWWWCC...",
        "......CCCC......",
        "......CCCC......",
        "..CCCCCCCCCCCC..",
        "......CCCC......",
        "......CCCC......",
        "...CC.CCCC.CC...",
        "...CCCGGGGCCC...",
        "....CCCCCCCC....",
        ".....CCCCCC.....",
        "................",
        "................",
        "................",
        "................",
    ],
    "ambassador": [
        "................",
        ".....LLLLLL.....",
        "...LLLLLLLLLL...",
        "..LLLWWLLWWLLL..",
        "..LLLLLLLLLLLL..",
        "...LLLLLLLLLL...",
        ".....LLLLLL.....",
        "...GGGGGGGGGG...",
        "..GGWWWWWWWWGG..",
        "..GGSSSSSSSSGG..",
        "..GGGGGGGGGGGG..",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "contessa": [
        "................",
        "....RRR..RRR....",
        "...RRRRRRRRRR...",
        "..RRWWRRRRRRRR..",
        "..RRWRRRRRRRRR..",
        "..RRRRRRRRRRRR..",
        "...RRRRRRRRRR...",
        "....RRRRRRRR....",
        ".....RRRRRR.....",
        "......RRRR......",
        ".......RR.......",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    # Spyfall / Undercover (4)
    "spy": [
        "................",
        "....KKKKKKKK....",
        "...KKKKKKKKKK...",
        "..KKKKKKKKKKKK..",
        ".KKKKKKKKKKKKKK.",
        "...MMMMMMMMMM...",
        "..MMWWMMMMWWMM..",
        "...MMMMMMMMMM...",
        "....KKKKKKKK....",
        "...KKKRRRRKKK...",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "civilian": [
        "................",
        ".....CCCCCC.....",
        "....CCCCCCCC....",
        "....CCVVVVCC....",
        "....CCKVKVCC....",
        ".....VVVVVV.....",
        "...LLLLLLLLLL...",
        "..LLLWWWWWWLLL..",
        "..LLLLLLLLLLLL..",
        "...LLLLLLLLLL...",
        "....LL....LL....",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "undercover": [
        "................",
        "....OOOOOOOO....",
        "...OOOOOOOOOO...",
        "..OOOKKKKKKOOO..",
        "...OOKWWWWKOO...",
        "....OOOOOOOO....",
        "...SSSSSSSSSS...",
        "..SSSOOOOOOSSS..",
        "..SSSSSSSSSSSS..",
        "...SSSSSSSSSS...",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
    "mr_white": [
        "................",
        ".....WWWWWW.....",
        "...WWWWWWWWWW...",
        "..WWWWKKKKWWWW..",
        "..WWWWWWWWWWWW..",
        "......WWWW......",
        "......WWWW......",
        "................",
        "......WWWW......",
        "......WWWW......",
        "................",
        "................",
        "................",
        "................",
        "................",
        "................",
    ],
}


# ---------------------------------------------------------------------------
# Procedural Pixel-Art Card & Table Renderer
# ---------------------------------------------------------------------------
class CardRenderer:
    """100% procedural pixel-art renderer for playing, role, and Hanafuda cards."""

    _back_cache: dict[tuple[int, int], pygame.Surface] = {}
    _suit_cache: dict[tuple[Suit, int], pygame.Surface] = {}
    _role_cache: dict[tuple[str, int], pygame.Surface] = {}

    @classmethod
    def get_card_back(cls, w: int, h: int) -> pygame.Surface:
        key = (w, h)
        cached = cls._back_cache.get(key)
        if cached is not None:
            return cached
        surf = pygame.Surface((w, h))
        surf.fill(DEEP_CABINET)
        pygame.draw.rect(surf, ELECTRIC_CYAN, (0, 0, w, h), 1)
        if w >= 12 and h >= 14:
            pygame.draw.rect(surf, CRT_SLATE, (2, 2, w - 4, h - 4), 1)
        if w >= 18 and h >= 22:
            pygame.draw.rect(surf, ARCADE_MAGENTA, (4, 4, w - 8, h - 8), 1)
            cx, cy = w // 2, h // 2
            r = max(3, min(w, h) // 5)
            pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
            pygame.draw.polygon(surf, COIN_GOLD, pts)
            pygame.draw.polygon(surf, ELECTRIC_CYAN, pts, 1)
            surf.set_at((cx, cy), CRISP_WHITE)
        cls._back_cache[key] = surf
        return surf

    @classmethod
    def get_suit_sprite(cls, suit: Suit, scale: int = 1) -> pygame.Surface:
        key = (suit, scale)
        cached = cls._suit_cache.get(key)
        if cached is not None:
            return cached
        pal = {"#": suit.pixel_color}
        surf = compile_matrix(_SUIT_PATTERNS[suit], palette=pal, scale=scale)
        cls._suit_cache[key] = surf
        return surf

    @classmethod
    def get_role_sprite(cls, role_id: str, scale: int = 1) -> pygame.Surface:
        key = (role_id, scale)
        cached = cls._role_cache.get(key)
        if cached is not None:
            return cached
        mat = ROLE_ICONS.get(role_id, ROLE_ICONS["guard"])
        surf = compile_matrix(mat, scale=scale)
        cls._role_cache[key] = surf
        return surf

    @classmethod
    def draw_playing_card(
        cls,
        surface: pygame.Surface,
        rect: pygame.Rect,
        card_data: Card | dict[str, Any] | None,
        fonts=None,
        highlight: RGB | None = None,
        selected: bool = False,
    ) -> None:
        r = rect.move(0, -3) if selected else rect
        # Shadow
        pygame.draw.rect(surface, INK_BLACK, r.move(1, 2))

        card_obj: Card | None = None
        if isinstance(card_data, Card):
            card_obj = card_data if card_data.face_up else None
        elif isinstance(card_data, dict):
            card_obj = Card.from_dict(card_data)

        if card_obj is None:
            back = cls.get_card_back(r.w, r.h)
            surface.blit(back, r.topleft)
            if highlight is not None:
                pygame.draw.rect(surface, highlight, r, 1)
            return

        # Face-up card on PARCHMENT
        pygame.draw.rect(surface, PARCHMENT, r)
        border_col = highlight if highlight is not None else INK_BLACK
        pygame.draw.rect(surface, border_col, r, 2 if highlight is not None else 1)
        pygame.draw.rect(surface, CRISP_WHITE, (r.left + 1, r.top + 1, r.w - 2, r.h - 2), 1)

        ink = card_obj.suit.pixel_color
        rank_lbl = card_obj.rank.label
        if fonts is not None:
            fonts.draw_text(
                surface,
                rank_lbl,
                (r.left + 3, r.top + 2),
                size="xs",
                color=ink,
                bold=True,
                shadow_color=None,
            )

        small_suit = cls.get_suit_sprite(card_obj.suit, scale=1)
        surface.blit(small_suit, (r.left + 3, r.top + 12))

        center_scale = 2 if r.w >= 30 and r.h >= 42 else 1
        big_suit = cls.get_suit_sprite(card_obj.suit, scale=center_scale)
        bx = r.centerx - big_suit.get_width() // 2 + 2
        by = r.centery - big_suit.get_height() // 2 + 3
        surface.blit(big_suit, (bx, by))

        if fonts is not None and r.w >= 34 and r.h >= 46:
            fonts.draw_text(
                surface,
                rank_lbl,
                (r.right - 3, r.bottom - 2),
                size="xs",
                color=ink,
                bold=True,
                align="bottomright",
                shadow_color=None,
            )

    @classmethod
    def draw_role_card(
        cls,
        surface: pygame.Surface,
        rect: pygame.Rect,
        role_id: str | None,
        title: str = "",
        badge_text: str = "",
        accent: RGB = COIN_GOLD,
        fonts=None,
        face_up: bool = True,
        eliminated: bool = False,
        selected: bool = False,
        hovered: bool = False,
    ) -> None:
        r = rect.move(0, -3) if selected else rect
        pygame.draw.rect(surface, INK_BLACK, r.move(1, 2))
        if not face_up or role_id is None:
            surface.blit(cls.get_card_back(r.w, r.h), r.topleft)
            if hovered or selected:
                pygame.draw.rect(surface, ELECTRIC_CYAN, r, 1)
            return

        fill = dim_color(DEEP_CABINET, 0.75) if eliminated else DEEP_CABINET
        border = DANGER_RED if eliminated else (COIN_GOLD if selected else (ELECTRIC_CYAN if hovered else accent))
        draw_panel(surface, r, fill=fill, border=border, accent=None if eliminated else accent, shadow=False)

        if badge_text and fonts is not None:
            badge_col = dim_color(CRT_SLATE, 0.8) if eliminated else accent
            pygame.draw.rect(surface, badge_col, (r.left + 2, r.top + 2, 13, 12))
            fonts.draw_text(
                surface,
                badge_text,
                (r.left + 8, r.top + 8),
                size="xs",
                color=INK_BLACK,
                bold=True,
                align="center",
                shadow_color=None,
            )

        scale = 2 if r.w >= 54 and r.h >= 66 else 1
        sprite = cls.get_role_sprite(role_id, scale=scale)
        sy = r.top + (14 if badge_text else 6)
        surface.blit(sprite, (r.centerx - sprite.get_width() // 2, sy))

        if title and fonts is not None:
            col = dim_color(CRISP_WHITE, 0.5) if eliminated else CRISP_WHITE
            fonts.draw_text(
                surface,
                title,
                (r.centerx, r.bottom - 4),
                size="xs",
                color=col,
                bold=True,
                align="midbottom",
            )

        if eliminated:
            pygame.draw.line(surface, DANGER_RED, (r.left + 4, r.top + 4), (r.right - 4, r.bottom - 4), 2)
            pygame.draw.line(surface, DANGER_RED, (r.right - 4, r.top + 4), (r.left + 4, r.bottom - 4), 2)

    @classmethod
    def draw_hanafuda_card(
        cls,
        surface: pygame.Surface,
        rect: pygame.Rect,
        card_id: int | None,
        fonts=None,
        face_up: bool = True,
        highlight: RGB | None = None,
        selected: bool = False,
    ) -> None:
        r = rect.move(0, -3) if selected else rect
        pygame.draw.rect(surface, INK_BLACK, r.move(1, 2))
        if not face_up or card_id is None or card_id not in HANAFUDA_BY_ID:
            surface.blit(cls.get_card_back(r.w, r.h), r.topleft)
            if highlight is not None:
                pygame.draw.rect(surface, highlight, r, 1)
            return

        card = HANAFUDA_BY_ID[card_id]
        cat_border = {
            "bright": COIN_GOLD,
            "animal": ELECTRIC_CYAN,
            "ribbon": ARCADE_MAGENTA,
            "chaff": RETRO_WOOD,
        }[card.category]
        bg = PARCHMENT if card.category != "chaff" else dim_color(PARCHMENT, 0.88)
        pygame.draw.rect(surface, bg, r)
        border = highlight if highlight is not None else cat_border
        pygame.draw.rect(surface, border, r, 2 if (card.category == "bright" or highlight is not None) else 1)

        # Month pill in top-left
        pill_w = 13 if card.month >= 10 else 10
        pygame.draw.rect(surface, INK_BLACK, (r.left + 2, r.top + 2, pill_w, 10))
        if fonts is not None:
            fonts.draw_text(
                surface,
                str(card.month),
                (r.left + 2 + pill_w // 2, r.top + 7),
                size="xs",
                color=COIN_GOLD if card.category == "bright" else CRISP_WHITE,
                bold=True,
                align="center",
                shadow_color=None,
            )

        # Category badge pip in top-right
        if card.category == "bright":
            pygame.draw.rect(surface, COIN_GOLD, (r.right - 7, r.top + 3, 4, 4))
        elif card.category == "animal":
            pygame.draw.circle(surface, ELECTRIC_CYAN, (r.right - 5, r.top + 5), 2)
        elif card.category == "ribbon":
            rib_col = DANGER_RED if card.subtype in ("poetry_red", "plain_ribbon") else RETRO_ICE
            pygame.draw.rect(surface, rib_col, (r.right - 7, r.top + 3, 4, 5))

        # Procedural pixel motif per card subtype
        cx, cy = r.centerx, r.centery + 3
        if card.subtype in ("crane", "curtain"):
            pygame.draw.circle(surface, DANGER_RED, (cx, cy - 5), 6)
            pygame.draw.rect(surface, INK_BLACK, (r.left + 4, r.bottom - 10, r.w - 8, 5))
            if card.subtype == "curtain":
                pygame.draw.rect(surface, ARCADE_MAGENTA, (r.left + 4, cy + 1, r.w - 8, 5))
            else:
                pygame.draw.line(surface, CRISP_WHITE, (cx - 4, cy + 3), (cx + 4, cy - 1), 2)
        elif card.subtype == "moon":
            pygame.draw.rect(surface, DEEP_CABINET, (r.left + 3, r.top + 13, r.w - 6, r.h - 16))
            pygame.draw.circle(surface, CRISP_WHITE, (cx, cy - 3), 7)
            pygame.draw.rect(surface, RETRO_WOOD, (r.left + 3, r.bottom - 8, r.w - 6, 4))
        elif card.subtype == "rain_man":
            pygame.draw.rect(surface, RETRO_ICE, (r.left + 3, r.top + 13, r.w - 6, r.h - 16))
            pygame.draw.arc(surface, COIN_GOLD, (cx - 7, cy - 8, 14, 10), 0.0, 3.14, 2)
            pygame.draw.rect(surface, INK_BLACK, (cx - 2, cy - 2, 4, 8))
        elif card.subtype == "phoenix":
            pygame.draw.circle(surface, COIN_GOLD, (cx, cy - 2), 6)
            pygame.draw.line(surface, DANGER_RED, (cx - 7, cy + 2), (cx + 7, cy - 6), 2)
            pygame.draw.line(surface, LASER_GREEN, (cx - 6, cy - 5), (cx + 6, cy + 5), 2)
        elif card.subtype == "sake_cup":
            pygame.draw.rect(surface, DANGER_RED, (cx - 7, cy - 3, 14, 7))
            pygame.draw.rect(surface, COIN_GOLD, (cx - 5, cy - 2, 10, 3))
            pygame.draw.rect(surface, INK_BLACK, (cx - 3, cy + 4, 6, 3))
        elif card.subtype in ("boar", "deer", "warbler", "cuckoo", "butterfly", "geese", "swallow", "bridge"):
            body_col = {
                "boar": RETRO_WOOD,
                "deer": NEON_ORANGE,
                "warbler": LASER_GREEN,
                "cuckoo": RETRO_ICE,
                "butterfly": NEON_PURPLE,
                "geese": INK_BLACK,
                "swallow": DEEP_CABINET,
                "bridge": DANGER_RED,
            }[card.subtype]
            pygame.draw.rect(surface, body_col, (cx - 7, cy - 3, 14, 8))
            pygame.draw.rect(surface, ELECTRIC_CYAN, (cx - 5, cy - 1, 3, 3))
            pygame.draw.rect(surface, COIN_GOLD, (cx + 2, cy - 5, 4, 4))
        elif card.category == "ribbon":
            rib_col = DANGER_RED if card.subtype in ("poetry_red", "plain_ribbon") else ELECTRIC_CYAN
            pygame.draw.rect(surface, rib_col, (cx - 4, r.top + 14, 8, r.h - 20))
            pygame.draw.rect(surface, INK_BLACK, (cx - 4, r.top + 14, 8, r.h - 20), 1)
            if card.subtype == "poetry_red":
                pygame.draw.line(surface, CRISP_WHITE, (cx, r.top + 17), (cx, r.bottom - 10), 1)
        else:
            # Chaff: simple stylized flower / grass stems
            stem_col = DANGER_RED if card.subtype == "lightning" else RETRO_FELT
            pygame.draw.line(surface, stem_col, (cx - 4, r.bottom - 5), (cx - 4, cy - 3), 2)
            pygame.draw.line(surface, stem_col, (cx + 3, r.bottom - 5), (cx + 3, cy - 6), 2)
            if card.subtype == "lightning":
                pygame.draw.line(surface, COIN_GOLD, (cx - 3, cy - 5), (cx + 4, cy + 2), 2)
            else:
                pygame.draw.circle(surface, NEON_ORANGE if card.month in (2, 7, 10) else RETRO_WOOD, (cx, cy - 5), 3)


# ---------------------------------------------------------------------------
# Table Utilities: Chips, Tooltip, Tweens, ActionLog & ReactionTimer
# ---------------------------------------------------------------------------
def draw_chip_stack(
    surface: pygame.Surface,
    x: int,
    y: int,
    amount: int,
    fonts=None,
    color: RGB = COIN_GOLD,
) -> None:
    """Draw a compact retro stacked-chip icon plus numeric amount."""
    if amount <= 0:
        return
    layers = min(4, max(1, (amount // 25) + 1))
    for i in range(layers):
        cy = y - i * 3
        pygame.draw.ellipse(surface, INK_BLACK, (x - 6, cy - 2, 13, 6))
        pygame.draw.ellipse(surface, color, (x - 6, cy - 3, 12, 5))
        pygame.draw.ellipse(surface, CRISP_WHITE, (x - 6, cy - 3, 12, 5), 1)
    if fonts is not None:
        fonts.draw_text(
            surface,
            str(amount),
            (x + 9, y - 2),
            size="xs",
            color=COIN_GOLD,
            bold=True,
            align="midleft",
        )


def draw_tooltip(
    surface: pygame.Surface,
    pos: tuple[int, int],
    title: str,
    body: str,
    fonts,
    accent: RGB = ELECTRIC_CYAN,
) -> None:
    """Draw a compact pixel tooltip box safely clamped within 640x360."""
    if fonts is None:
        return
    lines = fonts.wrap_text(body, 176, size="xs") if body else []
    w = max(110, min(192, max([fonts.get_font("xs", True).size(title)[0]] + [fonts.get_font("xs").size(l)[0] for l in lines]) + 14))
    h = 20 + len(lines) * 12 + (4 if lines else 0)
    x = min(636 - w, max(4, pos[0] + 10))
    y = min(356 - h, max(34, pos[1] - h - 6))
    box = pygame.Rect(x, y, w, h)
    draw_panel(surface, box, fill=ARCADE_VOID, border=accent, accent=COIN_GOLD)
    fonts.draw_text(surface, title, (box.left + 7, box.top + 5), size="xs", color=COIN_GOLD, bold=True)
    ly = box.top + 19
    for line in lines[:4]:
        fonts.draw_text(surface, line, (box.left + 7, ly), size="xs", color=CRISP_WHITE)
        ly += 12


@dataclass
class CardTween:
    key: str
    start_pos: tuple[float, float]
    end_pos: tuple[float, float]
    duration: float = 0.22
    elapsed: float = 0.0

    @property
    def done(self) -> bool:
        return self.elapsed >= self.duration

    def current_pos(self) -> tuple[int, int]:
        t = min(1.0, max(0.0, self.elapsed / max(0.001, self.duration)))
        ease = 1.0 - (1.0 - t) * (1.0 - t)
        x = self.start_pos[0] + (self.end_pos[0] - self.start_pos[0]) * ease
        y = self.start_pos[1] + (self.end_pos[1] - self.start_pos[1]) * ease
        return int(round(x)), int(round(y))


class TweenManager:
    def __init__(self) -> None:
        self._tweens: dict[str, CardTween] = {}

    def add(self, key: str, start: tuple[float, float], end: tuple[float, float], duration: float = 0.22) -> None:
        self._tweens[key] = CardTween(key=key, start_pos=start, end_pos=end, duration=duration)

    def update(self, dt: float) -> None:
        finished: list[str] = []
        for k, tw in self._tweens.items():
            tw.elapsed += dt
            if tw.done:
                finished.append(k)
        for k in finished:
            del self._tweens[k]

    def get_pos(self, key: str, default: tuple[int, int]) -> tuple[int, int]:
        tw = self._tweens.get(key)
        return tw.current_pos() if tw is not None else default


class ActionLog:
    """Short bounded action log displayed inside card/mind game tables."""

    def __init__(self, max_lines: int = 4) -> None:
        self.max_lines = max_lines
        self.entries: list[str] = []

    def clear(self) -> None:
        self.entries.clear()

    def push(self, text: str) -> None:
        if text:
            self.entries.append(text)
            if len(self.entries) > self.max_lines:
                self.entries = self.entries[-self.max_lines :]

    def export(self) -> list[str]:
        return list(self.entries)

    def load(self, items: Sequence[str]) -> None:
        self.entries = [str(x) for x in items][-self.max_lines :]

    def draw(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        fonts,
        title: str = "",
        border: RGB = CRT_SLATE,
    ) -> None:
        draw_panel(surface, rect, fill=ARCADE_VOID, border=border, shadow=False)
        if fonts is None:
            return
        y = rect.top + 4
        if title:
            fonts.draw_text(surface, title, (rect.left + 6, y), size="xs", color=COIN_GOLD, bold=True)
            y += 12
        for line in self.entries[-self.max_lines :]:
            wrapped = fonts.wrap_text(line, rect.w - 12, size="xs")
            if wrapped:
                fonts.draw_text(surface, wrapped[0], (rect.left + 6, y), size="xs", color=CRISP_WHITE)
                y += 12
            if y > rect.bottom - 10:
                break


class ReactionTimer:
    """Countdown progress bar for timed reaction windows (Coup / Party)."""

    def __init__(self, duration: float = 6.0) -> None:
        self.duration = max(0.5, float(duration))
        self.remaining = 0.0
        self.active = False

    def start(self, duration: float | None = None) -> None:
        if duration is not None:
            self.duration = max(0.5, float(duration))
        self.remaining = self.duration
        self.active = True

    def stop(self) -> None:
        self.active = False
        self.remaining = 0.0

    def update(self, dt: float) -> bool:
        """Advance timer; return True exactly when it expires."""
        if not self.active:
            return False
        self.remaining = max(0.0, self.remaining - dt)
        if self.remaining <= 0.0:
            self.active = False
            return True
        return False

    @property
    def ratio(self) -> float:
        return max(0.0, min(1.0, self.remaining / max(0.001, self.duration)))

    def draw(self, surface: pygame.Surface, rect: pygame.Rect, label: str = "", fonts=None) -> None:
        pygame.draw.rect(surface, ARCADE_VOID, rect)
        pygame.draw.rect(surface, CRT_SLATE, rect, 1)
        fill_w = int((rect.w - 2) * self.ratio)
        if fill_w > 0:
            col = LASER_GREEN if self.ratio > 0.4 else (COIN_GOLD if self.ratio > 0.2 else DANGER_RED)
            pygame.draw.rect(surface, col, (rect.left + 1, rect.top + 1, fill_w, rect.h - 2))
        if label and fonts is not None:
            fonts.draw_text(surface, label, rect.center, size="xs", color=CRISP_WHITE, bold=True, align="center")
