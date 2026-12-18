"""Blackjack (21) — Retro Arcade Casino table with Soft Ace, Split, Double, S17 & Real-or-Lies mode."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass, field
from typing import Any, Sequence

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import (
    DEFAULT_STARTING_CHIPS,
    ActionLog,
    Card,
    CardRenderer,
    ChipStack,
    Deck,
    PlayerProfiler,
    Rank,
    Verdict,
    draw_chip_stack,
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


def evaluate_blackjack_hand(cards: Sequence[Card]) -> tuple[int, bool]:
    """Return (best_value, is_soft) for a Blackjack hand."""
    total = sum(card.blackjack_value for card in cards)
    aces_as_eleven = sum(1 for card in cards if card.rank is Rank.ACE)
    while total > 21 and aces_as_eleven > 0:
        total -= 10
        aces_as_eleven -= 1
    return total, aces_as_eleven > 0


def format_blackjack_score(cards: Sequence[Card]) -> str:
    """Format hand score cleanly, showing soft Ace dual value (e.g. '7/17')."""
    if not cards:
        return "0"
    val, is_soft = evaluate_blackjack_hand(cards)
    if is_soft and val < 21:
        return f"{val - 10}/{val}"
    return str(val)


@dataclass
class BJHand:
    """Represents one Blackjack hand (a player may have two after Split)."""

    bet: int
    cards: list[Card] = field(default_factory=list)
    is_stood: bool = False
    is_doubled: bool = False
    is_split_hand: bool = False
    result: str = ""  # "blackjack" | "win" | "lose" | "push" | "bust"
    payout: int = 0

    @property
    def value(self) -> int:
        v, _ = evaluate_blackjack_hand(self.cards)
        return v

    @property
    def is_soft(self) -> bool:
        _, s = evaluate_blackjack_hand(self.cards)
        return s

    @property
    def is_bust(self) -> bool:
        return self.value > 21

    @property
    def is_blackjack(self) -> bool:
        return (not self.is_split_hand) and len(self.cards) == 2 and self.value == 21

    @property
    def is_finished(self) -> bool:
        return self.is_stood or self.is_bust or self.value == 21

    @property
    def can_split_cards(self) -> bool:
        if len(self.cards) != 2:
            return False
        return self.cards[0].blackjack_value == self.cards[1].blackjack_value


@dataclass
class BJSeat:
    """Seated human or bot player at the Blackjack table."""

    player_id: int
    name: str
    is_bot: bool
    chips: ChipStack = field(default_factory=lambda: ChipStack(DEFAULT_STARTING_CHIPS))
    hands: list[BJHand] = field(default_factory=list)
    active_hand_index: int = 0
    pending_bet: int = 0
    status_tag: str = ""


class BlackjackGame(BaseGame):
    """1-4 Seat Blackjack vs Host Dealer with Soft Ace, Double, Split, S17 & Real-or-Lies toggle."""

    SHOE_DECKS = 6
    RESHUFFLE_THRESHOLD = int(52 * 6 * 0.25)  # 78 cards (< 25%)

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=4)

        self.deck = Deck(num_decks=self.SHOE_DECKS)
        self.seats: list[BJSeat] = []
        self.dealer_cards: list[Card] = []
        self.dealer_hole_revealed: bool = False
        self.phase: str = "betting"  # "betting" | "playing" | "dealer" | "settlement" | "match_over"
        self.active_seat_idx: int = 0
        self.round_number: int = 0
        self.peak_chips: int = DEFAULT_STARTING_CHIPS
        self.match_over: bool = False
        self.winner: int | None = None

        # Optional Real or Lies psychological profiler mode
        self.real_or_lies_mode: bool = True
        self.profiler = PlayerProfiler()
        self.dealer_verdict: str = Verdict.NEUTRAL.value
        self.dealer_quip_key: str = "rol.sum_neutral"
        self._turn_start_ts: float = time.monotonic()

        self._dealer_timer: float = 0.0
        self._client_view: dict[str, Any] | None = None

        # UI Buttons
        self.btn_rol_toggle = PixelButton((12, 38, 134, 20), "", self._on_toggle_rol, font_size="xs")
        self.bet_buttons: list[tuple[int, PixelButton]] = [
            (10, PixelButton((16, 326, 62, 26), "10", lambda: self._submit_bet(10), border=COIN_GOLD, font_size="sm")),
            (25, PixelButton((84, 326, 62, 26), "25", lambda: self._submit_bet(25), border=COIN_GOLD, font_size="sm")),
            (50, PixelButton((152, 326, 62, 26), "50", lambda: self._submit_bet(50), border=COIN_GOLD, font_size="sm")),
            (100, PixelButton((220, 326, 68, 26), "100", lambda: self._submit_bet(100), border=COIN_GOLD, font_size="sm")),
            (-1, PixelButton((294, 326, 94, 26), "ALL-IN", self._submit_all_in, border=ARCADE_MAGENTA, font_size="sm")),
        ]
        self.btn_cash_out = PixelButton((496, 326, 130, 26), "", self._on_cash_out, border=ELECTRIC_CYAN, font_size="xs")

        self.btn_hit = PixelButton((50, 326, 118, 26), "", lambda: self.submit_action({"type": "hit"}), border=LASER_GREEN, font_size="sm")
        self.btn_stand = PixelButton((178, 326, 118, 26), "", lambda: self.submit_action({"type": "stand"}), border=COIN_GOLD, font_size="sm")
        self.btn_double = PixelButton((306, 326, 136, 26), "", lambda: self.submit_action({"type": "double"}), border=ELECTRIC_CYAN, font_size="sm")
        self.btn_split = PixelButton((452, 326, 136, 26), "", lambda: self.submit_action({"type": "split"}), border=ARCADE_MAGENTA, font_size="sm")

        self.btn_next_round = PixelButton((190, 326, 150, 26), "", lambda: self.submit_action({"type": "next_round"}), border=LASER_GREEN, font_size="sm")
        self.btn_play_again = PixelButton((240, 326, 160, 26), "", self._on_play_again, border=LASER_GREEN, font_size="sm")

        self.reset()

    def _build_seats(self) -> list[BJSeat]:
        if self.session is not None and self.session.players:
            out: list[BJSeat] = []
            for p in self.session.players[:4]:
                pid = int(p["player_id"])
                out.append(
                    BJSeat(
                        player_id=pid,
                        name=str(p.get("name", f"P{pid + 1}"))[:12],
                        is_bot=self.session.is_bot_player(pid),
                    )
                )
            if out:
                return out
        return [
            BJSeat(player_id=0, name="YOU", is_bot=False),
            BJSeat(player_id=1, name="BOT 1", is_bot=True),
            BJSeat(player_id=2, name="BOT 2", is_bot=True),
        ]

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.deck = Deck(num_decks=self.SHOE_DECKS, seed=seed)
        self.seats = self._build_seats()
        self.dealer_cards = []
        self.dealer_hole_revealed = False
        self.phase = "betting"
        self.active_seat_idx = 0
        self.round_number = 0
        self.peak_chips = DEFAULT_STARTING_CHIPS
        self.match_over = False
        self.winner = None
        self._dealer_timer = 0.0
        self._client_view = None
        self.profiler.reset_all()
        self.dealer_verdict = Verdict.NEUTRAL.value
        self.dealer_quip_key = "rol.sum_neutral"
        self._turn_start_ts = time.monotonic()
        self.log.clear()
        self.log.push(self.t("bj.log_welcome"))

    def _seat_by_id(self, player_id: int) -> BJSeat | None:
        for s in self.seats:
            if s.player_id == player_id:
                return s
        return None

    def _active_seat(self) -> BJSeat | None:
        if self.phase != "playing":
            return None
        if 0 <= self.active_seat_idx < len(self.seats):
            return self.seats[self.active_seat_idx]
        return None

    def _ensure_shoe_ready(self) -> None:
        if not self.deck.custom_cards and self.deck.needs_reshuffle(self.RESHUFFLE_THRESHOLD):
            self.deck.reset(shuffle=True)
            self.log.push(self.t("bj.log_reshuffle"))

    def _deal_card(self, face_up: bool = True) -> Card:
        if self.deck.remaining == 0:
            self.deck.reset(shuffle=True)
        return self.deck.draw(face_up=face_up)

    def _bot_pick_bet(self, seat: BJSeat) -> int:
        if seat.chips.balance <= 0:
            seat.chips.credit(100)
        choices = [10, 25, 50]
        affordable = [c for c in choices if c <= seat.chips.balance]
        return self._rng.choice(affordable) if affordable else seat.chips.balance

    def _start_round(self) -> None:
        self._ensure_shoe_ready()
        self.round_number += 1
        self.dealer_cards = []
        self.dealer_hole_revealed = False
        self.profiler.start_new_hand()

        for s in self.seats:
            s.hands = []
            s.active_hand_index = 0
            s.status_tag = ""
            if s.is_bot and s.pending_bet <= 0:
                s.pending_bet = self._bot_pick_bet(s)
            if s.pending_bet > 0:
                wager = s.chips.bet_up_to(s.pending_bet)
                s.hands = [BJHand(bet=wager)]
                s.status_tag = f"${wager}"
            s.pending_bet = 0

        active = [s for s in self.seats if s.hands]
        for s in active:
            s.hands[0].cards.append(self._deal_card(True))
        self.dealer_cards.append(self._deal_card(True))
        for s in active:
            s.hands[0].cards.append(self._deal_card(True))
        self.dealer_cards.append(self._deal_card(False))

        # Check Dealer natural Blackjack peek
        dealer_val, _ = evaluate_blackjack_hand(self.dealer_cards)
        if dealer_val == 21:
            self.dealer_hole_revealed = True
            self.dealer_cards[1].face_up = True
            self.log.push(self.t("bj.log_dealer_bj"))
            self._settle_round()
            return

        for s in active:
            if s.hands[0].is_blackjack:
                s.hands[0].is_stood = True
                s.status_tag = "BJ!"

        self.active_seat_idx = 0
        self.phase = "playing"
        self._advance_to_next_playable_seat()

    def _advance_to_next_playable_seat(self) -> None:
        while self.active_seat_idx < len(self.seats):
            seat = self.seats[self.active_seat_idx]
            while seat.active_hand_index < len(seat.hands) and seat.hands[seat.active_hand_index].is_finished:
                seat.active_hand_index += 1
            if seat.active_hand_index < len(seat.hands):
                self._turn_start_ts = time.monotonic()
                return
            self.active_seat_idx += 1

        # All player hands done -> Dealer turn
        self._enter_dealer_turn()

    def _enter_dealer_turn(self) -> None:
        self.phase = "dealer"
        self.dealer_hole_revealed = True
        if len(self.dealer_cards) >= 2:
            self.dealer_cards[1].face_up = True
        self._dealer_timer = 0.0

        any_live = any((not h.is_bust) and (not h.is_blackjack) for s in self.seats for h in s.hands)
        if not any_live:
            self._settle_round()

    def step_dealer_once(self) -> bool:
        """Advance Dealer's S17 draw by 1 step; return True when settled."""
        if self.phase != "dealer":
            return self.phase == "settlement"
        self.dealer_hole_revealed = True
        if len(self.dealer_cards) >= 2:
            self.dealer_cards[1].face_up = True
        val, _ = evaluate_blackjack_hand(self.dealer_cards)
        if val < 17:
            c = self._deal_card(True)
            self.dealer_cards.append(c)
            self.play_sfx("deal")
            new_val, _ = evaluate_blackjack_hand(self.dealer_cards)
            self.log.push(self.t("bj.log_dealer_hit", card=c.short_name, val=new_val))
            if new_val >= 17:
                self._settle_round()
                return True
            return False
        self._settle_round()
        return True

    def resolve_dealer_sync(self) -> None:
        """Synchronously finish Dealer draws (useful for deterministic tests)."""
        if self.phase != "dealer":
            return
        while self.phase == "dealer":
            self.step_dealer_once()

    def _settle_round(self) -> None:
        self.dealer_hole_revealed = True
        for c in self.dealer_cards:
            c.face_up = True
        dealer_val, _ = evaluate_blackjack_hand(self.dealer_cards)
        dealer_bj = len(self.dealer_cards) == 2 and dealer_val == 21
        dealer_bust = dealer_val > 21

        for s in self.seats:
            tags: list[str] = []
            for h in s.hands:
                if h.is_bust:
                    h.result = "bust"
                    h.payout = 0
                elif h.is_blackjack and not dealer_bj:
                    h.result = "blackjack"
                    h.payout = h.bet + (h.bet * 3) // 2
                    s.chips.credit(h.payout)
                elif dealer_bj and not h.is_blackjack:
                    h.result = "lose"
                    h.payout = 0
                elif h.is_blackjack and dealer_bj:
                    h.result = "push"
                    h.payout = h.bet
                    s.chips.credit(h.payout)
                elif dealer_bust or h.value > dealer_val:
                    h.result = "win"
                    h.payout = h.bet * 2
                    s.chips.credit(h.payout)
                elif h.value == dealer_val:
                    h.result = "push"
                    h.payout = h.bet
                    s.chips.credit(h.payout)
                else:
                    h.result = "lose"
                    h.payout = 0
                tags.append(h.result.upper())
            s.status_tag = "/".join(tags)

        p0 = self._seat_by_id(0)
        if p0 is not None:
            self.peak_chips = max(self.peak_chips, p0.chips.balance)
            if p0.hands:
                best = max(p0.hands, key=lambda h: 0 if h.is_bust else h.value)
                strength = 1.0 if best.is_blackjack else (0.05 if best.is_bust else min(0.95, max(0.15, (best.value - 11) / 10.0)))
                self.profiler.record_showdown(game_mode="blackjack", hand_strength=strength)
                net = sum(h.payout - h.bet for h in p0.hands)
                if net > 0:
                    self.play_sfx("win")
                    self.particles.emit_burst(320, 220, [COIN_GOLD, LASER_GREEN])
                elif net == 0:
                    self.play_sfx("draw")
                else:
                    self.play_sfx("lose")
        self.phase = "settlement"
        self.log.push(self.t("bj.log_settled", val=dealer_val))

    def _legal_actions_for_seat(self, seat: BJSeat) -> list[str]:
        if self.phase != "playing":
            return []
        if not (0 <= seat.active_hand_index < len(seat.hands)):
            return []
        h = seat.hands[seat.active_hand_index]
        if h.is_finished:
            return []
        acts = ["hit", "stand"]
        if len(h.cards) == 2 and seat.chips.can_afford(h.bet):
            acts.append("double")
            if len(seat.hands) == 1 and h.can_split_cards:
                acts.append("split")
        return acts

    def _record_profiler(self, seat: BJSeat, act: str, bet_amt: int) -> None:
        if seat.player_id != 0 or not self.real_or_lies_mode:
            return
        dt = max(0.2, time.monotonic() - self._turn_start_ts)
        assess = self.profiler.observe_action(
            game_mode="blackjack",
            street=self.phase,
            action_type=act,
            bet_amount=bet_amt,
            pot_size=max(20, bet_amt * 2),
            stack_size=seat.chips.balance,
            decision_time_sec=dt,
        )
        self.dealer_verdict = assess.verdict.value
        self.dealer_quip_key = assess.summary_key

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if not isinstance(action, dict):
            return False, "invalid_action"
        atype = action.get("type")

        if atype == "toggle_real_or_lies":
            self.real_or_lies_mode = not self.real_or_lies_mode
            return True, ""

        if atype == "cash_out":
            if self.phase in ("betting", "settlement") and player_id == 0:
                self.match_over = True
                self.phase = "match_over"
                p0 = self._seat_by_id(0)
                if p0 is not None:
                    self.peak_chips = max(self.peak_chips, p0.chips.balance)
                self.winner = 0 if (p0 and p0.chips.balance >= DEFAULT_STARTING_CHIPS) else None
                return True, ""
            return False, "cannot_cash_out_now"

        if atype == "next_round":
            if self.phase != "settlement":
                return False, "not_settlement"
            for s in self.seats:
                s.hands = []
                s.active_hand_index = 0
                s.pending_bet = 0
                s.status_tag = ""
                if s.chips.is_busted:
                    s.chips.credit(100)
                    s.status_tag = "+100"
            self.dealer_cards = []
            self.dealer_hole_revealed = False
            self.phase = "betting"
            self._turn_start_ts = time.monotonic()
            self.log.push(self.t("bj.log_place_bets"))
            return True, ""

        seat = self._seat_by_id(player_id)
        if seat is None:
            return False, "unknown_player"

        if atype == "bet":
            if self.phase != "betting":
                return False, "not_betting"
            if seat.chips.is_busted:
                seat.chips.credit(100)
            try:
                amt = int(action.get("amount", 0))
            except (TypeError, ValueError):
                return False, "invalid_bet"
            if amt <= 0 or amt > seat.chips.balance:
                return False, "invalid_bet"
            seat.pending_bet = amt
            seat.status_tag = f"BET {amt}"
            self._record_profiler(seat, "wager", amt)
            self.play_sfx("chip")
            self.log.push(f"{seat.name}: {amt}")

            # Deal once all human seats have placed bets
            if all(s.is_bot or s.pending_bet > 0 for s in self.seats):
                self._start_round()
                self.play_sfx("deal")
            return True, ""

        if self.phase != "playing":
            return False, "not_playing"
        actor = self._active_seat()
        if actor is None or actor.player_id != player_id:
            return False, "not_your_turn"

        legal = self._legal_actions_for_seat(actor)
        if atype not in legal:
            return False, "illegal_action"

        hand = actor.hands[actor.active_hand_index]
        if atype == "hit":
            c = self._deal_card(True)
            hand.cards.append(c)
            self.play_sfx("deal")
            self._record_profiler(actor, "hit", 0)
            if hand.is_bust:
                hand.result = "bust"
                actor.status_tag = f"BUST ({hand.value})"
                self.log.push(f"{actor.name}: HIT {c.short_name} -> BUST")
            else:
                actor.status_tag = f"HIT ({format_blackjack_score(hand.cards)})"
                self.log.push(f"{actor.name}: HIT {c.short_name}")

        elif atype == "stand":
            hand.is_stood = True
            self._record_profiler(actor, "stand", 0)
            actor.status_tag = f"STAND ({hand.value})"
            self.log.push(f"{actor.name}: STAND ({hand.value})")

        elif atype == "double":
            extra = actor.chips.bet(hand.bet)
            hand.bet += extra
            hand.is_doubled = True
            c = self._deal_card(True)
            hand.cards.append(c)
            hand.is_stood = True
            self.play_sfx("chip")
            self._record_profiler(actor, "double", extra)
            if hand.is_bust:
                hand.result = "bust"
                actor.status_tag = f"2X BUST ({hand.value})"
            else:
                actor.status_tag = f"2X ({hand.value})"
            self.log.push(f"{actor.name}: DOUBLE {c.short_name}")

        elif atype == "split":
            extra = actor.chips.bet(hand.bet)
            c1, c2 = hand.cards[0], hand.cards[1]
            h1 = BJHand(bet=hand.bet, cards=[c1, self._deal_card(True)], is_split_hand=True)
            h2 = BJHand(bet=extra, cards=[c2, self._deal_card(True)], is_split_hand=True)
            if h1.value == 21:
                h1.is_stood = True
            if h2.value == 21:
                h2.is_stood = True
            actor.hands = [h1, h2]
            actor.active_hand_index = 0
            actor.status_tag = "SPLIT"
            self.play_sfx("deal")
            self._record_profiler(actor, "double", extra)
            self.log.push(f"{actor.name}: SPLIT")

        self._advance_to_next_playable_seat()
        return True, ""

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "betting":
            for s in self.seats:
                if s.is_bot and s.pending_bet <= 0:
                    return None  # Bots bet automatically when humans lock bets
            return None
        if self.phase == "playing":
            actor = self._active_seat()
            if actor is not None and actor.is_bot:
                return actor.player_id
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        seat = self._seat_by_id(player_id)
        if seat is None or self.phase != "playing":
            return None
        legal = self._legal_actions_for_seat(seat)
        if not legal:
            return None
        hand = seat.hands[seat.active_hand_index]
        val = hand.value
        dealer_up = self.dealer_cards[0].blackjack_value if self.dealer_cards else 10

        if difficulty == "easy":
            return {"type": "hit"} if val < 16 else {"type": "stand"}

        # Basic strategy (Hard bot)
        if "split" in legal:
            r = hand.cards[0].blackjack_value
            if r in (11, 8) or (r == 9 and dealer_up not in (7, 10, 11)):
                return {"type": "split"}
        if "double" in legal:
            if val == 11 or (val == 10 and dealer_up <= 9) or (val == 9 and 3 <= dealer_up <= 6):
                return {"type": "double"}
        if hand.is_soft:
            if val <= 17 or (val == 18 and dealer_up >= 9):
                return {"type": "hit"}
            return {"type": "stand"}
        if val <= 11:
            return {"type": "hit"}
        if val == 12:
            return {"type": "stand" if 4 <= dealer_up <= 6 else "hit"}
        if 13 <= val <= 16:
            return {"type": "stand" if 2 <= dealer_up <= 6 else "hit"}
        return {"type": "stand"}

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        dealer_out = []
        for idx, c in enumerate(self.dealer_cards):
            hide = idx == 1 and not self.dealer_hole_revealed
            dealer_out.append(c.to_dict(hidden=hide))

        seats_out = []
        for s in self.seats:
            seats_out.append(
                {
                    "player_id": s.player_id,
                    "name": s.name,
                    "is_bot": s.is_bot,
                    "chips": s.chips.balance,
                    "pending_bet": s.pending_bet,
                    "active_hand_index": s.active_hand_index,
                    "status_tag": s.status_tag,
                    "hands": [
                        {
                            "bet": h.bet,
                            "cards": [c.to_dict(hidden=False) for c in h.cards],
                            "is_stood": h.is_stood,
                            "is_doubled": h.is_doubled,
                            "is_split_hand": h.is_split_hand,
                            "result": h.result,
                            "payout": h.payout,
                        }
                        for h in s.hands
                    ],
                }
            )
        return {
            "phase": self.phase,
            "round_number": self.round_number,
            "active_seat_idx": self.active_seat_idx,
            "dealer_hole_revealed": self.dealer_hole_revealed,
            "dealer_cards": dealer_out,
            "seats": seats_out,
            "shoe_remaining": self.deck.remaining,
            "real_or_lies_mode": self.real_or_lies_mode,
            "dealer_verdict": self.dealer_verdict,
            "dealer_quip_key": self.dealer_quip_key,
            "peak_chips": self.peak_chips,
            "match_over": self.match_over,
            "winner": self.winner,
            "log": self.log.export(),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self._client_view = state
        self.phase = str(state.get("phase", "betting"))
        self.round_number = int(state.get("round_number", 0))
        self.active_seat_idx = int(state.get("active_seat_idx", 0))
        self.dealer_hole_revealed = bool(state.get("dealer_hole_revealed", False))
        self.real_or_lies_mode = bool(state.get("real_or_lies_mode", True))
        self.dealer_verdict = str(state.get("dealer_verdict", Verdict.NEUTRAL.value))
        self.dealer_quip_key = str(state.get("dealer_quip_key", "rol.sum_neutral"))
        self.peak_chips = int(state.get("peak_chips", DEFAULT_STARTING_CHIPS))
        self.match_over = bool(state.get("match_over", False))
        self.winner = state.get("winner")
        self.log.load(state.get("log", []))

        self.dealer_cards = []
        for cd in state.get("dealer_cards", []):
            parsed = Card.from_dict(cd)
            if parsed is not None:
                self.dealer_cards.append(parsed)
            else:
                self.dealer_cards.append(Card(Rank.TWO, self.dealer_cards[0].suit if self.dealer_cards else parse_fallback_suit(), face_up=False))

        rebuilt: list[BJSeat] = []
        for sd in state.get("seats", []):
            hands = []
            for hd in sd.get("hands", []):
                cards = [c for c in (Card.from_dict(cd) for cd in hd.get("cards", [])) if c is not None]
                hands.append(
                    BJHand(
                        bet=int(hd.get("bet", 0)),
                        cards=cards,
                        is_stood=bool(hd.get("is_stood", False)),
                        is_doubled=bool(hd.get("is_doubled", False)),
                        is_split_hand=bool(hd.get("is_split_hand", False)),
                        result=str(hd.get("result", "")),
                        payout=int(hd.get("payout", 0)),
                    )
                )
            rebuilt.append(
                BJSeat(
                    player_id=int(sd["player_id"]),
                    name=str(sd["name"]),
                    is_bot=bool(sd.get("is_bot", False)),
                    chips=ChipStack(int(sd.get("chips", 0))),
                    hands=hands,
                    active_hand_index=int(sd.get("active_hand_index", 0)),
                    pending_bet=int(sd.get("pending_bet", 0)),
                    status_tag=str(sd.get("status_tag", "")),
                )
            )
        if rebuilt:
            self.seats = rebuilt

    def is_game_over(self) -> bool:
        return self.match_over

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.match_over and self.peak_chips > DEFAULT_STARTING_CHIPS:
            return (self.peak_chips, "CHIPS")
        return None

    def _on_toggle_rol(self) -> None:
        self.submit_action({"type": "toggle_real_or_lies"})

    def _submit_bet(self, amount: int) -> None:
        self.submit_action({"type": "bet", "amount": amount})

    def _submit_all_in(self) -> None:
        me = self._seat_by_id(self.local_player_id)
        if me is not None:
            amt = me.chips.balance if me.chips.balance > 0 else 100
            self.submit_action({"type": "bet", "amount": amt})

    def _on_cash_out(self) -> None:
        self.submit_action({"type": "cash_out"})

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if self.btn_rol_toggle.handle_event(event, audio=audio):
            return

        me = self._seat_by_id(self.local_player_id)
        if self.phase == "betting" and me is not None and me.pending_bet == 0:
            for _, btn in self.bet_buttons:
                if btn.handle_event(event, audio=audio):
                    return
            if self.round_number > 0 and self.local_player_id == 0:
                if self.btn_cash_out.handle_event(event, audio=audio):
                    return

        elif self.phase == "playing":
            actor = self._active_seat()
            if actor is not None and actor.player_id == self.local_player_id:
                for btn in (self.btn_hit, self.btn_stand, self.btn_double, self.btn_split):
                    if btn.handle_event(event, audio=audio):
                        return

        elif self.phase == "settlement" and self.is_authoritative:
            if self.btn_next_round.handle_event(event, audio=audio):
                return
            if self.local_player_id == 0 and self.btn_cash_out.handle_event(event, audio=audio):
                return

        elif self.phase == "match_over" and self.is_authoritative:
            self.btn_play_again.handle_event(event, audio=audio)

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        if self.is_authoritative and self.phase == "dealer":
            self._dealer_timer += dt
            if self._dealer_timer >= 0.42:
                self._dealer_timer = 0.0
                self.step_dealer_once()
                self._dirty_sync = True

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None

        # Felt table mat inside PLAY_AREA
        table_rect = pygame.Rect(8, 36, 624, 282)
        draw_panel(surface, table_rect, fill=RETRO_FELT, border=COIN_GOLD, accent=ELECTRIC_CYAN, shadow=False)

        # Top-left status & Real-or-Lies toggle
        shoe_rem = self._client_view.get("shoe_remaining", self.deck.remaining) if self._client_view else self.deck.remaining
        self.btn_rol_toggle.active = self.real_or_lies_mode
        rol_lbl = self.t("bj.rol_on") if self.real_or_lies_mode else self.t("bj.rol_off")
        self.btn_rol_toggle.draw(surface, fonts, label_override=rol_lbl) if fonts else None
        if fonts is not None:
            fonts.draw_text(
                surface,
                self.t("bj.round_shoe", r=self.round_number, cards=shoe_rem),
                (14, 64),
                size="xs",
                color=CRISP_WHITE,
            )
            fonts.draw_text(
                surface,
                self.t("bj.peak", val=self.peak_chips),
                (14, 78),
                size="xs",
                color=COIN_GOLD,
                bold=True,
            )

        # Dealer area (top-center)
        dealer_box = pygame.Rect(198, 40, 244, 86)
        draw_panel(surface, dealer_box, fill=dim_color(RETRO_FELT, 0.72), border=CRT_SLATE, shadow=False)
        if fonts is not None:
            d_score = "?"
            if self.dealer_cards:
                if self.dealer_hole_revealed:
                    d_score = format_blackjack_score(self.dealer_cards)
                else:
                    d_score = f"{self.dealer_cards[0].blackjack_value}+?"
            fonts.draw_text(
                surface,
                f"{self.t('bj.dealer')} [{d_score}]",
                (dealer_box.centerx, dealer_box.top + 8),
                size="xs",
                color=COIN_GOLD,
                bold=True,
                align="center",
            )
        for idx, card in enumerate(self.dealer_cards):
            cx = dealer_box.left + 14 + idx * 30
            cy = dealer_box.top + 22
            c_rect = pygame.Rect(cx, cy, 36, 50)
            CardRenderer.draw_playing_card(surface, c_rect, card, fonts=fonts)

        # Top-right: Real-or-Lies verdict + Action Log
        right_box = pygame.Rect(450, 40, 174, 86)
        if self.real_or_lies_mode:
            verdict_enum = Verdict(self.dealer_verdict) if self.dealer_verdict in {v.value for v in Verdict} else Verdict.NEUTRAL
            draw_panel(surface, right_box, fill=ARCADE_VOID, border=verdict_enum.badge_color, shadow=False)
            if fonts is not None:
                fonts.draw_text(
                    surface,
                    f"ROL: {self.t('rol.verdict_' + verdict_enum.value)}",
                    (right_box.left + 6, right_box.top + 5),
                    size="xs",
                    color=verdict_enum.badge_color,
                    bold=True,
                )
                quip_lines = fonts.wrap_text(self.t(self.dealer_quip_key), right_box.w - 12, size="xs")
                qy = right_box.top + 18
                for ql in quip_lines[:2]:
                    fonts.draw_text(surface, ql, (right_box.left + 6, qy), size="xs", color=CRISP_WHITE)
                    qy += 11
                for idx, entry in enumerate(self.log.entries[-2:]):
                    fonts.draw_text(surface, entry[:26], (right_box.left + 6, right_box.top + 48 + idx * 12), size="xs", color=dim_color(CRISP_WHITE, 0.75))
        else:
            self.log.draw(surface, right_box, fonts, title=self.t("card.log"))

        # Player seats row (1..4 seats)
        n_seats = max(1, len(self.seats))
        pod_w = min(150, (608 - (n_seats - 1) * 8) // n_seats)
        total_w = n_seats * pod_w + (n_seats - 1) * 8
        start_x = (VIRTUAL_W - total_w) // 2
        actor = self._active_seat()

        for i, seat in enumerate(self.seats):
            px = start_x + i * (pod_w + 8)
            pod = pygame.Rect(px, 134, pod_w, 174)
            is_turn = actor is not None and actor.player_id == seat.player_id
            is_me = seat.player_id == self.local_player_id
            border = COIN_GOLD if is_turn else (ELECTRIC_CYAN if is_me else CRT_SLATE)
            draw_panel(surface, pod, fill=DEEP_CABINET if is_me else dim_color(DEEP_CABINET, 0.85), border=border, accent=COIN_GOLD if is_turn else None, shadow=False)

            if fonts is not None:
                name_col = ELECTRIC_CYAN if is_me else CRISP_WHITE
                fonts.draw_text(surface, seat.name, (pod.left + 6, pod.top + 6), size="xs", color=name_col, bold=True)
                draw_chip_stack(surface, pod.left + 12, pod.top + 26, seat.chips.balance, fonts=fonts)
                if seat.status_tag:
                    tag_col = LASER_GREEN if "WIN" in seat.status_tag or "BJ" in seat.status_tag else (DANGER_RED if "BUST" in seat.status_tag or "LOSE" in seat.status_tag else COIN_GOLD)
                    fonts.draw_text(surface, seat.status_tag[:15], (pod.right - 6, pod.top + 6), size="xs", color=tag_col, bold=True, align="topright")

            # Draw seat hands
            for h_idx, hand in enumerate(seat.hands[:2]):
                hy = pod.top + 42 + h_idx * 62
                cw, ch = (32, 44) if len(seat.hands) == 2 else (36, 50)
                is_active_h = is_turn and h_idx == seat.active_hand_index
                for c_idx, card in enumerate(hand.cards[:5]):
                    cx = pod.left + 6 + c_idx * (20 if len(hand.cards) > 3 else 24)
                    c_rect = pygame.Rect(cx, hy, cw, ch)
                    hi = COIN_GOLD if is_active_h else None
                    CardRenderer.draw_playing_card(surface, c_rect, card, fonts=fonts, highlight=hi)
                if fonts is not None:
                    sc = format_blackjack_score(hand.cards)
                    sc_col = DANGER_RED if hand.is_bust else (LASER_GREEN if hand.value == 21 else CRISP_WHITE)
                    fonts.draw_text(
                        surface,
                        f"[{sc}] ${hand.bet}",
                        (pod.left + 6, hy + ch + 3),
                        size="xs",
                        color=sc_col,
                        bold=is_active_h,
                    )

        # Bottom control bar (y = 322..356)
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))

        me = self._seat_by_id(self.local_player_id)
        if fonts is not None:
            if self.phase == "betting":
                if me is not None and me.pending_bet == 0:
                    for amt, btn in self.bet_buttons:
                        btn.enabled = amt == -1 or me.chips.can_afford(amt)
                        btn.draw(surface, fonts)
                    if self.round_number > 0 and self.local_player_id == 0:
                        self.btn_cash_out.draw(surface, fonts, label_override=self.t("bj.cash_out"))
                else:
                    fonts.draw_text(surface, self.t("common.wait_turn"), (VIRTUAL_W // 2, 340), size="sm", color=ELECTRIC_CYAN, align="center")
            elif self.phase == "playing":
                if actor is not None and actor.player_id == self.local_player_id:
                    legal = self._legal_actions_for_seat(actor)
                    self.btn_hit.enabled = "hit" in legal
                    self.btn_stand.enabled = "stand" in legal
                    self.btn_double.enabled = "double" in legal
                    self.btn_split.enabled = "split" in legal
                    self.btn_hit.draw(surface, fonts, label_override=self.t("bj.hit"))
                    self.btn_stand.draw(surface, fonts, label_override=self.t("bj.stand"))
                    self.btn_double.draw(surface, fonts, label_override=self.t("bj.double"))
                    self.btn_split.draw(surface, fonts, label_override=self.t("bj.split"))
                else:
                    lbl = self.t("common.bot_thinking") if (actor and actor.is_bot) else self.t("common.wait_turn")
                    fonts.draw_text(surface, lbl, (VIRTUAL_W // 2, 340), size="sm", color=COIN_GOLD, align="center")
            elif self.phase == "dealer":
                fonts.draw_text(surface, self.t("bj.dealer_turn"), (VIRTUAL_W // 2, 340), size="sm", color=NEON_ORANGE, bold=True, align="center")
            elif self.phase == "settlement":
                if self.is_authoritative:
                    self.btn_next_round.draw(surface, fonts, label_override=self.t("bj.next_round"))
                    if self.local_player_id == 0:
                        self.btn_cash_out.draw(surface, fonts, label_override=self.t("bj.cash_out"))
                else:
                    fonts.draw_text(surface, self.t("bj.wait_host_next"), (VIRTUAL_W // 2, 340), size="sm", color=ELECTRIC_CYAN, align="center")
            elif self.phase == "match_over":
                if self.is_authoritative:
                    self.btn_play_again.draw(surface, fonts, label_override=self.t("common.play_again"))

        self.particles.draw(surface)


def parse_fallback_suit():
    from core.card_engine import Suit

    return Suit.SPADES
