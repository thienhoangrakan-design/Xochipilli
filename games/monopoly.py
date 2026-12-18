"""Monopoly (Cờ Tỷ Phú) — 40-space Retro Arcade board with Auctions, Housing Scarcity, Trading & Smart AI."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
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
    NEON_PURPLE,
    PARCHMENT,
    RETRO_FELT,
    RETRO_ICE,
    RETRO_WOOD,
    RGB,
    dim_color,
)
from core.pixel_art import ParticleSystem, ScreenShake, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton


@dataclass(frozen=True)
class SpaceDef:
    index: int
    kind: str  # "go", "prop", "cc", "tax", "rr", "chance", "jail", "util", "parking", "goto_jail"
    name_key: str
    group: str = ""
    price: int = 0
    house_cost: int = 0
    rents: tuple[int, ...] = ()
    tax: int = 0


GROUP_COLORS: dict[str, RGB] = {
    "brown": RETRO_WOOD,
    "lightblue": ELECTRIC_CYAN,
    "pink": ARCADE_MAGENTA,
    "orange": NEON_ORANGE,
    "red": DANGER_RED,
    "yellow": COIN_GOLD,
    "green": LASER_GREEN,
    "darkblue": NEON_PURPLE,
    "rr": CRISP_WHITE,
    "util": RETRO_ICE,
}

PLAYER_COLORS: tuple[RGB, ...] = (
    ELECTRIC_CYAN,
    ARCADE_MAGENTA,
    COIN_GOLD,
    LASER_GREEN,
)

BOARD_SPACES: tuple[SpaceDef, ...] = (
    SpaceDef(0, "go", "mono.sp.0"),
    SpaceDef(1, "prop", "mono.sp.1", "brown", 60, 50, (2, 10, 30, 90, 160, 250)),
    SpaceDef(2, "cc", "mono.sp.2"),
    SpaceDef(3, "prop", "mono.sp.3", "brown", 60, 50, (4, 20, 60, 180, 320, 450)),
    SpaceDef(4, "tax", "mono.sp.4", tax=200),
    SpaceDef(5, "rr", "mono.sp.5", "rr", 200),
    SpaceDef(6, "prop", "mono.sp.6", "lightblue", 100, 50, (6, 30, 90, 270, 400, 550)),
    SpaceDef(7, "chance", "mono.sp.7"),
    SpaceDef(8, "prop", "mono.sp.8", "lightblue", 100, 50, (6, 30, 90, 270, 400, 550)),
    SpaceDef(9, "prop", "mono.sp.9", "lightblue", 120, 50, (8, 40, 100, 300, 450, 600)),
    SpaceDef(10, "jail", "mono.sp.10"),
    SpaceDef(11, "prop", "mono.sp.11", "pink", 140, 100, (10, 50, 150, 450, 625, 750)),
    SpaceDef(12, "util", "mono.sp.12", "util", 150),
    SpaceDef(13, "prop", "mono.sp.13", "pink", 140, 100, (10, 50, 150, 450, 625, 750)),
    SpaceDef(14, "prop", "mono.sp.14", "pink", 160, 100, (12, 60, 180, 500, 700, 900)),
    SpaceDef(15, "rr", "mono.sp.15", "rr", 200),
    SpaceDef(16, "prop", "mono.sp.16", "orange", 180, 100, (14, 70, 200, 550, 750, 950)),
    SpaceDef(17, "cc", "mono.sp.17"),
    SpaceDef(18, "prop", "mono.sp.18", "orange", 180, 100, (14, 70, 200, 550, 750, 950)),
    SpaceDef(19, "prop", "mono.sp.19", "orange", 200, 100, (16, 80, 220, 600, 800, 1000)),
    SpaceDef(20, "parking", "mono.sp.20"),
    SpaceDef(21, "prop", "mono.sp.21", "red", 220, 150, (18, 90, 250, 700, 875, 1050)),
    SpaceDef(22, "chance", "mono.sp.22"),
    SpaceDef(23, "prop", "mono.sp.23", "red", 220, 150, (18, 90, 250, 700, 875, 1050)),
    SpaceDef(24, "prop", "mono.sp.24", "red", 240, 150, (20, 100, 300, 750, 925, 1100)),
    SpaceDef(25, "rr", "mono.sp.25", "rr", 200),
    SpaceDef(26, "prop", "mono.sp.26", "yellow", 260, 150, (22, 110, 330, 800, 975, 1150)),
    SpaceDef(27, "prop", "mono.sp.27", "yellow", 260, 150, (22, 110, 330, 800, 975, 1150)),
    SpaceDef(28, "util", "mono.sp.28", "util", 150),
    SpaceDef(29, "prop", "mono.sp.29", "yellow", 280, 150, (24, 120, 360, 850, 1025, 1200)),
    SpaceDef(30, "goto_jail", "mono.sp.30"),
    SpaceDef(31, "prop", "mono.sp.31", "green", 300, 200, (26, 130, 390, 900, 1100, 1275)),
    SpaceDef(32, "prop", "mono.sp.32", "green", 300, 200, (26, 130, 390, 900, 1100, 1275)),
    SpaceDef(33, "cc", "mono.sp.33"),
    SpaceDef(34, "prop", "mono.sp.34", "green", 320, 200, (28, 150, 450, 1000, 1200, 1400)),
    SpaceDef(35, "rr", "mono.sp.35", "rr", 200),
    SpaceDef(36, "chance", "mono.sp.36"),
    SpaceDef(37, "prop", "mono.sp.37", "darkblue", 350, 200, (35, 175, 500, 1100, 1300, 1500)),
    SpaceDef(38, "tax", "mono.sp.38", tax=100),
    SpaceDef(39, "prop", "mono.sp.39", "darkblue", 400, 200, (50, 200, 600, 1400, 1700, 2000)),
)

COLOR_GROUPS: dict[str, tuple[int, ...]] = {}
for _sp in BOARD_SPACES:
    if _sp.kind == "prop":
        COLOR_GROUPS.setdefault(_sp.group, ())
        COLOR_GROUPS[_sp.group] = COLOR_GROUPS[_sp.group] + (_sp.index,)

RAILROAD_SPACES: tuple[int, ...] = (5, 15, 25, 35)
UTILITY_SPACES: tuple[int, ...] = (12, 28)
PURCHASABLE_KINDS = ("prop", "rr", "util")

# 16 Chance & 16 Community Chest card specifications
CHANCE_CARDS: tuple[dict[str, Any], ...] = (
    {"id": 0, "effect": "move", "target": 0, "go_bonus": True},
    {"id": 1, "effect": "move", "target": 24, "go_bonus": True},
    {"id": 2, "effect": "move", "target": 11, "go_bonus": True},
    {"id": 3, "effect": "nearest_util"},
    {"id": 4, "effect": "nearest_rr"},
    {"id": 5, "effect": "bank_add", "amount": 50},
    {"id": 6, "effect": "jail_free"},
    {"id": 7, "effect": "back", "steps": 3},
    {"id": 8, "effect": "goto_jail"},
    {"id": 9, "effect": "repairs", "house": 25, "hotel": 100},
    {"id": 10, "effect": "bank_pay", "amount": 15},
    {"id": 11, "effect": "move", "target": 5, "go_bonus": True},
    {"id": 12, "effect": "move", "target": 39, "go_bonus": True},
    {"id": 13, "effect": "pay_each", "amount": 50},
    {"id": 14, "effect": "bank_add", "amount": 150},
    {"id": 15, "effect": "nearest_rr"},
)

CHEST_CARDS: tuple[dict[str, Any], ...] = (
    {"id": 0, "effect": "move", "target": 0, "go_bonus": True},
    {"id": 1, "effect": "bank_add", "amount": 200},
    {"id": 2, "effect": "bank_pay", "amount": 50},
    {"id": 3, "effect": "bank_add", "amount": 50},
    {"id": 4, "effect": "jail_free"},
    {"id": 5, "effect": "goto_jail"},
    {"id": 6, "effect": "collect_each", "amount": 50},
    {"id": 7, "effect": "bank_add", "amount": 100},
    {"id": 8, "effect": "bank_add", "amount": 20},
    {"id": 9, "effect": "collect_each", "amount": 10},
    {"id": 10, "effect": "bank_add", "amount": 100},
    {"id": 11, "effect": "bank_pay", "amount": 100},
    {"id": 12, "effect": "bank_pay", "amount": 50},
    {"id": 13, "effect": "bank_add", "amount": 25},
    {"id": 14, "effect": "repairs", "house": 40, "hotel": 115},
    {"id": 15, "effect": "bank_add", "amount": 10},
)


def _build_space_rects() -> dict[int, pygame.Rect]:
    """Compute exact 40-space perimeter rectangles inside (8, 41, 309, 309)."""
    bx, by = 8, 41
    c_sz = 42
    s_sz = 25
    b_end = bx + c_sz + 9 * s_sz + c_sz  # 317
    y_end = by + c_sz + 9 * s_sz + c_sz  # 350
    rects: dict[int, pygame.Rect] = {}
    # Bottom row: 0 (BR) -> 10 (BL)
    rects[0] = pygame.Rect(b_end - c_sz, y_end - c_sz, c_sz, c_sz)
    for k in range(1, 10):
        rects[k] = pygame.Rect(b_end - c_sz - k * s_sz, y_end - c_sz, s_sz, c_sz)
    rects[10] = pygame.Rect(bx, y_end - c_sz, c_sz, c_sz)
    # Left col: 11 -> 19 -> 20 (TL)
    for k in range(1, 10):
        rects[10 + k] = pygame.Rect(bx, y_end - c_sz - k * s_sz, c_sz, s_sz)
    rects[20] = pygame.Rect(bx, by, c_sz, c_sz)
    # Top row: 21 -> 29 -> 30 (TR)
    for k in range(1, 10):
        rects[20 + k] = pygame.Rect(bx + c_sz + (k - 1) * s_sz, by, s_sz, c_sz)
    rects[30] = pygame.Rect(b_end - c_sz, by, c_sz, c_sz)
    # Right col: 31 -> 39
    for k in range(1, 10):
        rects[30 + k] = pygame.Rect(b_end - c_sz, by + c_sz + (k - 1) * s_sz, c_sz, s_sz)
    return rects


SPACE_RECTS: dict[int, pygame.Rect] = _build_space_rects()


class MonopolyGame(BaseGame):
    """Fast-paced official Monopoly with 40 spaces, Auctions, Even Building, Trading & Smart Bot."""

    MAX_FAST_ROUNDS = 40
    START_CASH = 1500
    INIT_BANK_HOUSES = 32
    INIT_BANK_HOTELS = 12

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.shake = ScreenShake()

        raw_seats = session.seat_count if session is not None else 3
        self.num_players: int = max(2, min(4, int(raw_seats)))
        self.fast_rounds: bool = bool(session.options.get("fast_rounds", False)) if session is not None else False

        # Core authoritative state
        self.positions: list[int] = []
        self.cash: list[int] = []
        self.in_jail: list[bool] = []
        self.jail_turns: list[int] = []
        self.jail_cards: list[int] = []
        self.bankrupt: list[bool] = []

        self.owners: dict[int, int | None] = {}
        self.houses: dict[int, int] = {}
        self.mortgaged: dict[int, bool] = {}

        self.bank_houses: int = self.INIT_BANK_HOUSES
        self.bank_hotels: int = self.INIT_BANK_HOTELS

        self.chance_deck: list[int] = []
        self.chest_deck: list[int] = []

        self.turn: int = 0
        self.round_num: int = 1
        self.doubles_count: int = 0
        self.last_dice: tuple[int, int] = (1, 1)
        self.phase: str = "await_roll"  # await_roll | buy_or_auction | auction | await_end | debt_resolve | trade_offer | game_over
        self.pending_space: int | None = None
        self.winner: int | None = None

        # Auction substate
        self.auction_space: int | None = None
        self.auction_bid: int = 0
        self.auction_leader: int | None = None
        self.auction_active: list[bool] = []
        self.auction_turn: int = 0
        self.auction_after_phase: str = "await_end"

        # Debt substate
        self.debt_player: int | None = None
        self.debt_amount: int = 0
        self.debt_creditor: int | None = None
        self.debt_resume_phase: str = "await_end"
        self.debt_pending_dice: int = 0  # non-zero when jailed player forced $50 on 3rd turn

        # Trade substate
        self.trade_offer: dict[str, Any] | None = None
        self.trade_prev_phase: str = "await_end"

        # UI state
        self.selected_space: int = 0
        self.status_key: str = "mono.msg_start"
        self.status_args: dict[str, Any] = {}
        self.dice_anim_timer: float = 0.0
        self._trade_mode: bool = False
        self._trade_target: int = 1
        self._trade_offer_cash: int = 0
        self._trade_req_cash: int = 0
        self._trade_offer_props: set[int] = set()
        self._trade_req_props: set[int] = set()

        self._init_buttons()
        self.reset()

    def _init_buttons(self) -> None:
        bx, by = 330, 300
        self.btn_roll = PixelButton((bx, by, 96, 22), "", lambda: self._act({"type": "roll"}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_end = PixelButton((bx + 100, by, 96, 22), "", lambda: self._act({"type": "end_turn"}), hover_border=ELECTRIC_CYAN, font_size="xs")
        self.btn_trade_open = PixelButton((bx + 200, by, 96, 22), "", self._open_trade_ui, hover_border=COIN_GOLD, font_size="xs")

        self.btn_buy = PixelButton((bx, by, 144, 22), "", lambda: self._act({"type": "buy"}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_decline = PixelButton((bx + 150, by, 146, 22), "", lambda: self._act({"type": "decline_buy"}), hover_border=NEON_ORANGE, font_size="xs")

        self.btn_bid10 = PixelButton((bx, by, 96, 22), "+$10", lambda: self._act({"type": "bid", "amount": self.auction_bid + 10}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_bid50 = PixelButton((bx + 100, by, 96, 22), "+$50", lambda: self._act({"type": "bid", "amount": self.auction_bid + 50}), hover_border=COIN_GOLD, font_size="xs")
        self.btn_auc_pass = PixelButton((bx + 200, by, 96, 22), "", lambda: self._act({"type": "auction_pass"}), hover_border=DANGER_RED, font_size="xs")

        self.btn_pay_jail = PixelButton((bx, by + 26, 96, 22), "", lambda: self._act({"type": "pay_jail"}), hover_border=COIN_GOLD, font_size="xs")
        self.btn_card_jail = PixelButton((bx + 100, by + 26, 96, 22), "", lambda: self._act({"type": "use_jail_card"}), hover_border=LASER_GREEN, font_size="xs")

        # Selected property management row
        self.btn_build = PixelButton((bx, by + 26, 72, 22), "", lambda: self._act({"type": "build_house", "space": self.selected_space}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_sell_h = PixelButton((bx + 75, by + 26, 72, 22), "", lambda: self._act({"type": "sell_house", "space": self.selected_space}), hover_border=NEON_ORANGE, font_size="xs")
        self.btn_mort = PixelButton((bx + 150, by + 26, 72, 22), "", lambda: self._act({"type": "mortgage", "space": self.selected_space}), hover_border=COIN_GOLD, font_size="xs")
        self.btn_unmort = PixelButton((bx + 225, by + 26, 71, 22), "", lambda: self._act({"type": "unmortgage", "space": self.selected_space}), hover_border=ELECTRIC_CYAN, font_size="xs")

        # Debt buttons
        self.btn_pay_debt = PixelButton((bx, by, 144, 22), "", lambda: self._act({"type": "pay_debt"}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_bankrupt = PixelButton((bx + 150, by, 146, 22), "", lambda: self._act({"type": "declare_bankrupt"}), hover_border=DANGER_RED, font_size="xs")

        # Trade response buttons
        self.btn_trade_acc = PixelButton((bx, by, 144, 22), "", lambda: self._act({"type": "accept_trade"}), hover_border=LASER_GREEN, font_size="xs")
        self.btn_trade_dec = PixelButton((bx + 150, by, 146, 22), "", lambda: self._act({"type": "decline_trade"}), hover_border=DANGER_RED, font_size="xs")

        # Trade builder buttons
        self.btn_tb_target = PixelButton((336, 178, 118, 20), "", self._cycle_trade_target, font_size="xs")
        self.btn_tb_oc_m = PixelButton((336, 204, 42, 20), "-$50", lambda: self._adj_trade_cash(True, -50), font_size="xs")
        self.btn_tb_oc_p = PixelButton((418, 204, 42, 20), "+$50", lambda: self._adj_trade_cash(True, 50), font_size="xs")
        self.btn_tb_rc_m = PixelButton((476, 204, 42, 20), "-$50", lambda: self._adj_trade_cash(False, -50), font_size="xs")
        self.btn_tb_rc_p = PixelButton((558, 204, 42, 20), "+$50", lambda: self._adj_trade_cash(False, 50), font_size="xs")
        self.btn_tb_send = PixelButton((330, 326, 144, 22), "", self._send_trade_offer, hover_border=LASER_GREEN, font_size="xs")
        self.btn_tb_cancel = PixelButton((480, 326, 146, 22), "", self._close_trade_ui, hover_border=ARCADE_MAGENTA, font_size="xs")

    def _act(self, action: dict[str, Any]) -> None:
        ok = self.submit_action(action)
        if not ok:
            self.play_sfx("error")

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        self.positions = [0] * self.num_players
        self.cash = [self.START_CASH] * self.num_players
        self.in_jail = [False] * self.num_players
        self.jail_turns = [0] * self.num_players
        self.jail_cards = [0] * self.num_players
        self.bankrupt = [False] * self.num_players

        self.owners = {sp.index: None for sp in BOARD_SPACES if sp.kind in PURCHASABLE_KINDS}
        self.houses = {sp.index: 0 for sp in BOARD_SPACES if sp.kind == "prop"}
        self.mortgaged = {sp.index: False for sp in BOARD_SPACES if sp.kind in PURCHASABLE_KINDS}

        self.bank_houses = self.INIT_BANK_HOUSES
        self.bank_hotels = self.INIT_BANK_HOTELS

        self.chance_deck = list(range(len(CHANCE_CARDS)))
        self.chest_deck = list(range(len(CHEST_CARDS)))
        self._rng.shuffle(self.chance_deck)
        self._rng.shuffle(self.chest_deck)

        self.turn = 0
        self.round_num = 1
        self.doubles_count = 0
        self.last_dice = (1, 1)
        self.phase = "await_roll"
        self.pending_space = None
        self.winner = None

        self.auction_space = None
        self.auction_bid = 0
        self.auction_leader = None
        self.auction_active = [True] * self.num_players
        self.auction_turn = 0
        self.auction_after_phase = "await_end"

        self.debt_player = None
        self.debt_amount = 0
        self.debt_creditor = None
        self.debt_resume_phase = "await_end"
        self.debt_pending_dice = 0

        self.trade_offer = None
        self.trade_prev_phase = "await_end"

        self.selected_space = 0
        self.status_key = "mono.msg_start"
        self.status_args = {}
        self.dice_anim_timer = 0.0
        self._trade_mode = False
        self._trade_offer_props.clear()
        self._trade_req_props.clear()

    def _active_players(self) -> list[int]:
        return [p for p in range(self.num_players) if not self.bankrupt[p]]

    def owns_full_group(self, player_id: int, group: str) -> bool:
        members = COLOR_GROUPS.get(group, ())
        return bool(members) and all(self.owners.get(idx) == player_id for idx in members)

    def count_owned_rr(self, player_id: int) -> int:
        return sum(1 for idx in RAILROAD_SPACES if self.owners.get(idx) == player_id)

    def count_owned_util(self, player_id: int) -> int:
        return sum(1 for idx in UTILITY_SPACES if self.owners.get(idx) == player_id)

    def net_worth(self, player_id: int) -> int:
        if self.bankrupt[player_id]:
            return 0
        total = self.cash[player_id]
        for idx, owner in self.owners.items():
            if owner != player_id:
                continue
            sp = BOARD_SPACES[idx]
            if self.mortgaged.get(idx, False):
                total += sp.price // 2
            else:
                total += sp.price
            if sp.kind == "prop":
                total += self.houses.get(idx, 0) * sp.house_cost
        return total

    def can_build_house(self, player_id: int, space_idx: int) -> bool:
        if space_idx not in self.houses:
            return False
        sp = BOARD_SPACES[space_idx]
        if self.owners.get(space_idx) != player_id:
            return False
        if not self.owns_full_group(player_id, sp.group):
            return False
        members = COLOR_GROUPS[sp.group]
        if any(self.mortgaged.get(m, False) for m in members):
            return False
        cur_h = self.houses[space_idx]
        if cur_h >= 5:
            return False
        if cur_h != min(self.houses[m] for m in members):
            return False
        if cur_h < 4 and self.bank_houses < 1:
            return False
        if cur_h == 4 and self.bank_hotels < 1:
            return False
        return self.cash[player_id] >= sp.house_cost

    def can_sell_house(self, player_id: int, space_idx: int) -> bool:
        if space_idx not in self.houses:
            return False
        sp = BOARD_SPACES[space_idx]
        if self.owners.get(space_idx) != player_id:
            return False
        cur_h = self.houses[space_idx]
        if cur_h <= 0:
            return False
        members = COLOR_GROUPS[sp.group]
        return cur_h == max(self.houses[m] for m in members)

    def can_mortgage(self, player_id: int, space_idx: int) -> bool:
        if space_idx not in self.owners:
            return False
        if self.owners.get(space_idx) != player_id or self.mortgaged.get(space_idx, False):
            return False
        sp = BOARD_SPACES[space_idx]
        if sp.kind == "prop":
            members = COLOR_GROUPS[sp.group]
            if any(self.houses.get(m, 0) > 0 for m in members):
                return False
        return True

    def can_unmortgage(self, player_id: int, space_idx: int) -> bool:
        if space_idx not in self.owners:
            return False
        if self.owners.get(space_idx) != player_id or not self.mortgaged.get(space_idx, False):
            return False
        cost = self.unmortgage_cost(space_idx)
        return self.cash[player_id] >= cost

    @staticmethod
    def unmortgage_cost(space_idx: int) -> int:
        return int(round(BOARD_SPACES[space_idx].price * 0.55))

    def calculate_rent(self, space_idx: int, dice_total: int, rr_mult: int = 1, util_mult_override: int | None = None) -> int:
        owner = self.owners.get(space_idx)
        if owner is None or self.mortgaged.get(space_idx, False):
            return 0
        sp = BOARD_SPACES[space_idx]
        if sp.kind == "prop":
            h = self.houses.get(space_idx, 0)
            if h == 0:
                base = sp.rents[0]
                return base * 2 if self.owns_full_group(owner, sp.group) else base
            return sp.rents[h]
        if sp.kind == "rr":
            n = self.count_owned_rr(owner)
            return (25 * (2 ** max(0, n - 1))) * rr_mult
        if sp.kind == "util":
            if util_mult_override is not None:
                return util_mult_override * dice_total
            n = self.count_owned_util(owner)
            return (10 if n >= 2 else 4) * dice_total
        return 0

    def _set_status(self, key: str, **kwargs: Any) -> None:
        self.status_key = key
        self.status_args = kwargs

    def _check_victory(self) -> bool:
        active = self._active_players()
        if len(active) <= 1:
            self.winner = active[0] if active else 0
            self.phase = "game_over"
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            return True
        if self.fast_rounds and self.round_num > self.MAX_FAST_ROUNDS:
            self.winner = max(active, key=lambda pid: self.net_worth(pid))
            self.phase = "game_over"
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
            return True
        return False

    def _advance_turn(self) -> None:
        if self._check_victory():
            return
        prev = self.turn
        nxt = (self.turn + 1) % self.num_players
        while self.bankrupt[nxt]:
            nxt = (nxt + 1) % self.num_players
        if nxt <= prev:
            self.round_num += 1
        self.turn = nxt
        self.doubles_count = 0
        self.phase = "await_roll"
        self._check_victory()

    def _send_to_jail(self, player_id: int) -> None:
        self.positions[player_id] = 10
        self.in_jail[player_id] = True
        self.jail_turns[player_id] = 0
        self.doubles_count = 0
        self.selected_space = 10
        self.phase = "await_end"
        self._set_status("mono.msg_jailed", name=self._pname(player_id))
        self.play_sfx("wall")

    def _charge_player(self, player_id: int, amount: int, creditor: int | None, resume_phase: str) -> bool:
        if amount <= 0:
            return True
        if self.cash[player_id] >= amount:
            self.cash[player_id] -= amount
            if creditor is not None:
                self.cash[creditor] += amount
            return True
        self.debt_player = player_id
        self.debt_amount = amount
        self.debt_creditor = creditor
        self.debt_resume_phase = resume_phase
        self.phase = "debt_resolve"
        self._set_status("mono.msg_debt", name=self._pname(player_id), amt=amount)
        self.play_sfx("error")
        return False

    def _move_and_land(self, player_id: int, steps: int, allow_extra_roll: bool) -> None:
        old_pos = self.positions[player_id]
        new_pos = (old_pos + steps) % 40
        if new_pos < old_pos:
            self.cash[player_id] += 200
        self.positions[player_id] = new_pos
        self.selected_space = new_pos
        self._resolve_landing(player_id, steps, allow_extra_roll)

    def _resolve_landing(self, player_id: int, dice_total: int, allow_extra_roll: bool, rr_mult: int = 1, util_mult: int | None = None) -> None:
        pos = self.positions[player_id]
        sp = BOARD_SPACES[pos]
        next_phase = "await_roll" if (allow_extra_roll and self.doubles_count > 0 and not self.in_jail[player_id]) else "await_end"

        if sp.kind in PURCHASABLE_KINDS:
            owner = self.owners[pos]
            if owner is None:
                self.phase = "buy_or_auction"
                self.pending_space = pos
                self.auction_after_phase = next_phase
                self._set_status("mono.msg_land_unowned", name=self._pname(player_id), price=sp.price)
                return
            if owner != player_id:
                rent = self.calculate_rent(pos, dice_total, rr_mult=rr_mult, util_mult_override=util_mult)
                if rent > 0:
                    self._set_status("mono.msg_rent", payer=self._pname(player_id), owner=self._pname(owner), amt=rent)
                    self.play_sfx("chip")
                    if not self._charge_player(player_id, rent, owner, next_phase):
                        return
                else:
                    self._set_status("mono.msg_mortgaged_free")
            else:
                self._set_status("mono.msg_own_space", name=self._pname(player_id))
            self.phase = next_phase
            return

        if sp.kind == "tax":
            self._set_status("mono.msg_tax", name=self._pname(player_id), amt=sp.tax)
            self.play_sfx("chip")
            if not self._charge_player(player_id, sp.tax, None, next_phase):
                return
            self.phase = next_phase
            return

        if sp.kind == "goto_jail":
            self._send_to_jail(player_id)
            return

        if sp.kind in ("chance", "cc"):
            self._draw_and_apply_card(player_id, is_chance=(sp.kind == "chance"), dice_total=dice_total, allow_extra_roll=allow_extra_roll, next_phase=next_phase)
            return

        # GO / Visiting Jail / Free Parking (no jackpot)
        self._set_status("mono.msg_land_safe", name=self._pname(player_id))
        self.phase = next_phase

    def _draw_and_apply_card(
        self,
        player_id: int,
        is_chance: bool,
        dice_total: int,
        allow_extra_roll: bool,
        next_phase: str,
    ) -> None:
        deck = self.chance_deck if is_chance else self.chest_deck
        cards = CHANCE_CARDS if is_chance else CHEST_CARDS
        if not deck:
            deck.extend(range(len(cards)))
            self._rng.shuffle(deck)
        cid = deck.pop(0)
        card = cards[cid]
        if card["effect"] != "jail_free":
            deck.append(cid)

        eff = card["effect"]
        key_prefix = "mono.ch." if is_chance else "mono.cc."
        self._set_status(f"{key_prefix}{cid}")
        self.play_sfx("flip")

        if eff == "move":
            target = int(card["target"])
            if card.get("go_bonus", False) and target < self.positions[player_id]:
                self.cash[player_id] += 200
            self.positions[player_id] = target
            self.selected_space = target
            self._resolve_landing(player_id, dice_total, allow_extra_roll)
            return
        if eff == "nearest_rr":
            pos = self.positions[player_id]
            nxt_rr = next((r for r in RAILROAD_SPACES if r > pos), RAILROAD_SPACES[0])
            if nxt_rr < pos:
                self.cash[player_id] += 200
            self.positions[player_id] = nxt_rr
            self.selected_space = nxt_rr
            self._resolve_landing(player_id, dice_total, allow_extra_roll, rr_mult=2)
            return
        if eff == "nearest_util":
            pos = self.positions[player_id]
            nxt_u = next((u for u in UTILITY_SPACES if u > pos), UTILITY_SPACES[0])
            if nxt_u < pos:
                self.cash[player_id] += 200
            self.positions[player_id] = nxt_u
            self.selected_space = nxt_u
            self._resolve_landing(player_id, dice_total, allow_extra_roll, util_mult=10)
            return
        if eff == "back":
            new_pos = (self.positions[player_id] - int(card["steps"])) % 40
            self.positions[player_id] = new_pos
            self.selected_space = new_pos
            self._resolve_landing(player_id, dice_total, allow_extra_roll)
            return
        if eff == "goto_jail":
            self._send_to_jail(player_id)
            return
        if eff == "jail_free":
            self.jail_cards[player_id] += 1
            self.phase = next_phase
            return
        if eff == "bank_add":
            self.cash[player_id] += int(card["amount"])
            self.phase = next_phase
            return
        if eff == "bank_pay":
            if not self._charge_player(player_id, int(card["amount"]), None, next_phase):
                return
            self.phase = next_phase
            return
        if eff == "repairs":
            h_cnt = sum(self.houses[idx] for idx, o in self.owners.items() if o == player_id and idx in self.houses and self.houses[idx] <= 4)
            ht_cnt = sum(1 for idx, o in self.owners.items() if o == player_id and idx in self.houses and self.houses[idx] == 5)
            cost = h_cnt * int(card["house"]) + ht_cnt * int(card["hotel"])
            if not self._charge_player(player_id, cost, None, next_phase):
                return
            self.phase = next_phase
            return
        if eff == "pay_each":
            amt = int(card["amount"])
            others = [p for p in self._active_players() if p != player_id]
            total = amt * len(others)
            if self.cash[player_id] >= total:
                self.cash[player_id] -= total
                for o in others:
                    self.cash[o] += amt
                self.phase = next_phase
            else:
                # Simplify multi-creditor shortfall into bank charge after distributing available, or resolve via bank
                if not self._charge_player(player_id, total, None, next_phase):
                    return
            return
        if eff == "collect_each":
            amt = int(card["amount"])
            for o in self._active_players():
                if o == player_id:
                    continue
                paid = min(self.cash[o], amt)
                self.cash[o] -= paid
                self.cash[player_id] += paid
            self.phase = next_phase

    def _start_auction(self, space_idx: int) -> None:
        self.phase = "auction"
        self.auction_space = space_idx
        self.auction_bid = 0
        self.auction_leader = None
        self.auction_active = [not self.bankrupt[p] for p in range(self.num_players)]
        self.auction_turn = self.turn
        if not self.auction_active[self.auction_turn]:
            self.auction_turn = self._next_auction_bidder(self.auction_turn)
        self._set_status("mono.msg_auction_start", space=space_idx)

    def _next_auction_bidder(self, cur: int) -> int:
        for step in range(1, self.num_players + 1):
            cand = (cur + step) % self.num_players
            if self.auction_active[cand]:
                return cand
        return cur

    def _finish_auction_if_done(self) -> None:
        active_bidders = [p for p in range(self.num_players) if self.auction_active[p]]
        if not active_bidders:
            self.auction_space = None
            self.phase = self.auction_after_phase
            self._set_status("mono.msg_auction_none")
            return
        if len(active_bidders) == 1 and self.auction_leader == active_bidders[0]:
            winner = active_bidders[0]
            sp_idx = self.auction_space
            if sp_idx is not None and self.cash[winner] >= self.auction_bid:
                self.cash[winner] -= self.auction_bid
                self.owners[sp_idx] = winner
                self._set_status("mono.msg_auction_won", name=self._pname(winner), amt=self.auction_bid)
                self.play_sfx("coin")
            self.auction_space = None
            self.pending_space = None
            self.phase = self.auction_after_phase
            return
        self.auction_turn = self._next_auction_bidder(self.auction_turn)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.is_game_over():
            return False, "game_over"
        atype = action.get("type")

        # Auction turn routing
        if self.phase == "auction":
            if player_id != self.auction_turn:
                return False, "not_auction_turn"
            if atype == "bid":
                amt = int(action.get("amount", 0))
                min_bid = max(1, self.auction_bid + 1)
                if amt < min_bid or amt > self.cash[player_id]:
                    return False, "invalid_bid"
                self.auction_bid = amt
                self.auction_leader = player_id
                self.play_sfx("chip")
                self._set_status("mono.msg_bid", name=self._pname(player_id), amt=amt)
                self._finish_auction_if_done()
                return True, ""
            if atype == "auction_pass":
                self.auction_active[player_id] = False
                self.play_sfx("click")
                self._finish_auction_if_done()
                return True, ""
            return False, "invalid_auction_action"

        # Trade offer response routing
        if self.phase == "trade_offer":
            assert self.trade_offer is not None
            if player_id != self.trade_offer["to"]:
                return False, "not_trade_recipient"
            if atype == "accept_trade":
                tr = self.trade_offer
                p_from, p_to = int(tr["from"]), int(tr["to"])
                o_cash, r_cash = int(tr["offer_cash"]), int(tr["req_cash"])
                o_props = [int(x) for x in tr["offer_props"]]
                r_props = [int(x) for x in tr["req_props"]]
                if self.cash[p_from] < o_cash or self.cash[p_to] < r_cash:
                    return False, "insufficient_cash"
                self.cash[p_from] += r_cash - o_cash
                self.cash[p_to] += o_cash - r_cash
                for sp in o_props:
                    self.owners[sp] = p_to
                for sp in r_props:
                    self.owners[sp] = p_from
                self.trade_offer = None
                self.phase = self.trade_prev_phase
                self._set_status("mono.msg_trade_ok")
                self.play_sfx("coin")
                return True, ""
            if atype == "decline_trade":
                self.trade_offer = None
                self.phase = self.trade_prev_phase
                self._set_status("mono.msg_trade_no")
                self.play_sfx("miss")
                return True, ""
            return False, "invalid_trade_action"

        # Debt resolution routing
        if self.phase == "debt_resolve":
            if player_id != self.debt_player:
                return False, "not_debt_player"
            if atype == "sell_house":
                return self._do_sell_house(player_id, int(action.get("space", -1)))
            if atype == "mortgage":
                return self._do_mortgage(player_id, int(action.get("space", -1)))
            if atype == "pay_debt":
                if self.cash[player_id] < self.debt_amount:
                    return False, "insufficient_cash"
                self.cash[player_id] -= self.debt_amount
                if self.debt_creditor is not None:
                    self.cash[self.debt_creditor] += self.debt_amount
                pending_dice = self.debt_pending_dice
                self.debt_pending_dice = 0
                self.debt_player = None
                self.debt_amount = 0
                self.debt_creditor = None
                self.play_sfx("chip")
                if pending_dice > 0:
                    self._move_and_land(player_id, pending_dice, allow_extra_roll=False)
                else:
                    self.phase = self.debt_resume_phase
                return True, ""
            if atype == "declare_bankrupt":
                self._do_bankrupt(player_id)
                return True, ""
            return False, "must_resolve_debt"

        # Normal turn routing
        if player_id != self.turn:
            return False, "not_your_turn"

        # Building/Mortgage management allowed during await_roll & await_end
        if atype == "build_house" and self.phase in ("await_roll", "await_end"):
            return self._do_build_house(player_id, int(action.get("space", -1)))
        if atype == "sell_house" and self.phase in ("await_roll", "await_end"):
            return self._do_sell_house(player_id, int(action.get("space", -1)))
        if atype == "mortgage" and self.phase in ("await_roll", "await_end"):
            return self._do_mortgage(player_id, int(action.get("space", -1)))
        if atype == "unmortgage" and self.phase in ("await_roll", "await_end"):
            return self._do_unmortgage(player_id, int(action.get("space", -1)))

        if atype == "propose_trade" and self.phase in ("await_roll", "await_end"):
            return self._do_propose_trade(player_id, action)

        if self.phase == "await_roll":
            if atype == "pay_jail":
                if not self.in_jail[player_id]:
                    return False, "not_in_jail"
                if self.cash[player_id] < 50:
                    return False, "insufficient_cash"
                self.cash[player_id] -= 50
                self.in_jail[player_id] = False
                self.jail_turns[player_id] = 0
                self._set_status("mono.msg_jail_paid", name=self._pname(player_id))
                self.play_sfx("chip")
                return True, ""
            if atype == "use_jail_card":
                if not self.in_jail[player_id] or self.jail_cards[player_id] <= 0:
                    return False, "no_jail_card"
                self.jail_cards[player_id] -= 1
                self.in_jail[player_id] = False
                self.jail_turns[player_id] = 0
                self._set_status("mono.msg_jail_card", name=self._pname(player_id))
                self.play_sfx("flip")
                return True, ""
            if atype == "roll":
                d1 = self._rng.randint(1, 6)
                d2 = self._rng.randint(1, 6)
                self.last_dice = (d1, d2)
                self.dice_anim_timer = 0.25
                self.play_sfx("dice")
                total = d1 + d2
                is_double = d1 == d2

                if self.in_jail[player_id]:
                    self.jail_turns[player_id] += 1
                    if is_double:
                        self.in_jail[player_id] = False
                        self.jail_turns[player_id] = 0
                        self.doubles_count = 0
                        self._move_and_land(player_id, total, allow_extra_roll=False)
                        return True, ""
                    if self.jail_turns[player_id] >= 3:
                        self.in_jail[player_id] = False
                        self.jail_turns[player_id] = 0
                        if self.cash[player_id] >= 50:
                            self.cash[player_id] -= 50
                            self._move_and_land(player_id, total, allow_extra_roll=False)
                        else:
                            self.debt_pending_dice = total
                            self._charge_player(player_id, 50, None, "await_end")
                        return True, ""
                    self._set_status("mono.msg_stay_jail", name=self._pname(player_id))
                    self.phase = "await_end"
                    return True, ""

                if is_double:
                    self.doubles_count += 1
                    if self.doubles_count >= 3:
                        self._send_to_jail(player_id)
                        return True, ""
                else:
                    self.doubles_count = 0

                self._move_and_land(player_id, total, allow_extra_roll=is_double)
                return True, ""

        if self.phase == "buy_or_auction" and self.pending_space is not None:
            sp_idx = self.pending_space
            sp = BOARD_SPACES[sp_idx]
            if atype == "buy":
                if self.cash[player_id] < sp.price:
                    return False, "insufficient_cash"
                self.cash[player_id] -= sp.price
                self.owners[sp_idx] = player_id
                self.pending_space = None
                self.phase = self.auction_after_phase
                self._set_status("mono.msg_bought", name=self._pname(player_id), price=sp.price)
                self.play_sfx("coin")
                return True, ""
            if atype == "decline_buy":
                self.pending_space = None
                self._start_auction(sp_idx)
                return True, ""

        if self.phase == "await_end" and atype == "end_turn":
            self._advance_turn()
            self.play_sfx("click")
            return True, ""

        return False, "invalid_action"

    def _do_build_house(self, player_id: int, space_idx: int) -> tuple[bool, str]:
        if not self.can_build_house(player_id, space_idx):
            return False, "cannot_build"
        sp = BOARD_SPACES[space_idx]
        self.cash[player_id] -= sp.house_cost
        cur_h = self.houses[space_idx]
        if cur_h < 4:
            self.bank_houses -= 1
        else:
            self.bank_hotels -= 1
            self.bank_houses += 4
        self.houses[space_idx] = cur_h + 1
        self.play_sfx("place")
        return True, ""

    def _do_sell_house(self, player_id: int, space_idx: int) -> tuple[bool, str]:
        if not self.can_sell_house(player_id, space_idx):
            return False, "cannot_sell_house"
        sp = BOARD_SPACES[space_idx]
        cur_h = self.houses[space_idx]
        if cur_h == 5:
            self.bank_hotels += 1
            if self.bank_houses >= 4:
                self.bank_houses -= 4
                self.houses[space_idx] = 4
                self.cash[player_id] += sp.house_cost // 2
            else:
                new_h = max(0, self.bank_houses)
                sold_levels = 5 - new_h
                self.bank_houses -= new_h
                self.houses[space_idx] = new_h
                self.cash[player_id] += sold_levels * (sp.house_cost // 2)
        else:
            self.houses[space_idx] = cur_h - 1
            self.bank_houses += 1
            self.cash[player_id] += sp.house_cost // 2
        self.play_sfx("chip")
        return True, ""

    def _do_mortgage(self, player_id: int, space_idx: int) -> tuple[bool, str]:
        if not self.can_mortgage(player_id, space_idx):
            return False, "cannot_mortgage"
        self.mortgaged[space_idx] = True
        self.cash[player_id] += BOARD_SPACES[space_idx].price // 2
        self.play_sfx("chip")
        return True, ""

    def _do_unmortgage(self, player_id: int, space_idx: int) -> tuple[bool, str]:
        if not self.can_unmortgage(player_id, space_idx):
            return False, "cannot_unmortgage"
        self.cash[player_id] -= self.unmortgage_cost(space_idx)
        self.mortgaged[space_idx] = False
        self.play_sfx("coin")
        return True, ""

    def _do_propose_trade(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        to_pid = int(action.get("to", -1))
        if to_pid < 0 or to_pid >= self.num_players or to_pid == player_id or self.bankrupt[to_pid]:
            return False, "invalid_trade_target"
        o_cash = max(0, int(action.get("offer_cash", 0)))
        r_cash = max(0, int(action.get("req_cash", 0)))
        o_props = [int(x) for x in action.get("offer_props", [])]
        r_props = [int(x) for x in action.get("req_props", [])]

        if o_cash > self.cash[player_id] or r_cash > self.cash[to_pid]:
            return False, "insufficient_cash"
        for sp_idx in o_props:
            if self.owners.get(sp_idx) != player_id:
                return False, "not_owner"
            sp = BOARD_SPACES[sp_idx]
            if sp.kind == "prop" and any(self.houses.get(m, 0) > 0 for m in COLOR_GROUPS[sp.group]):
                return False, "group_has_houses"
        for sp_idx in r_props:
            if self.owners.get(sp_idx) != to_pid:
                return False, "not_owner"
            sp = BOARD_SPACES[sp_idx]
            if sp.kind == "prop" and any(self.houses.get(m, 0) > 0 for m in COLOR_GROUPS[sp.group]):
                return False, "group_has_houses"
        if o_cash == 0 and r_cash == 0 and not o_props and not r_props:
            return False, "empty_trade"

        self.trade_prev_phase = self.phase
        self.trade_offer = {
            "from": player_id,
            "to": to_pid,
            "offer_cash": o_cash,
            "req_cash": r_cash,
            "offer_props": o_props,
            "req_props": r_props,
        }
        self.phase = "trade_offer"
        self._trade_mode = False
        self._set_status("mono.msg_trade_sent", frm=self._pname(player_id), to=self._pname(to_pid))
        self.play_sfx("bell")
        return True, ""

    def _do_bankrupt(self, player_id: int) -> None:
        self.bankrupt[player_id] = True
        creditor = self.debt_creditor
        rem_cash = max(0, self.cash[player_id])
        self.cash[player_id] = 0
        self.jail_cards[player_id] = 0

        for idx, owner in list(self.owners.items()):
            if owner != player_id:
                continue
            if idx in self.houses and self.houses[idx] > 0:
                h = self.houses[idx]
                if h == 5:
                    self.bank_hotels += 1
                else:
                    self.bank_houses += h
                self.houses[idx] = 0
            if creditor is not None:
                self.owners[idx] = creditor
            else:
                self.owners[idx] = None
                self.mortgaged[idx] = False

        if creditor is not None:
            self.cash[creditor] += rem_cash

        self.debt_player = None
        self.debt_amount = 0
        self.debt_creditor = None
        self.debt_pending_dice = 0
        self._set_status("mono.msg_bankrupt", name=self._pname(player_id))
        self.shake.trigger(5, 0.25)
        self.play_sfx("sunk")
        self._advance_turn()

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        return {
            "num_players": self.num_players,
            "fast_rounds": self.fast_rounds,
            "positions": list(self.positions),
            "cash": list(self.cash),
            "in_jail": list(self.in_jail),
            "jail_turns": list(self.jail_turns),
            "jail_cards": list(self.jail_cards),
            "bankrupt": list(self.bankrupt),
            "owners": {str(k): v for k, v in self.owners.items()},
            "houses": {str(k): v for k, v in self.houses.items()},
            "mortgaged": {str(k): v for k, v in self.mortgaged.items()},
            "bank_houses": self.bank_houses,
            "bank_hotels": self.bank_hotels,
            "turn": self.turn,
            "round_num": self.round_num,
            "doubles_count": self.doubles_count,
            "last_dice": list(self.last_dice),
            "phase": self.phase,
            "pending_space": self.pending_space,
            "winner": self.winner,
            "auction_space": self.auction_space,
            "auction_bid": self.auction_bid,
            "auction_leader": self.auction_leader,
            "auction_active": list(self.auction_active),
            "auction_turn": self.auction_turn,
            "auction_after_phase": self.auction_after_phase,
            "debt_player": self.debt_player,
            "debt_amount": self.debt_amount,
            "debt_creditor": self.debt_creditor,
            "debt_resume_phase": self.debt_resume_phase,
            "trade_offer": self.trade_offer,
            "trade_prev_phase": self.trade_prev_phase,
            "status_key": self.status_key,
            "status_args": dict(self.status_args),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.num_players = int(state.get("num_players", self.num_players))
        self.fast_rounds = bool(state.get("fast_rounds", self.fast_rounds))
        self.positions = [int(x) for x in state.get("positions", self.positions)]
        self.cash = [int(x) for x in state.get("cash", self.cash)]
        self.in_jail = [bool(x) for x in state.get("in_jail", self.in_jail)]
        self.jail_turns = [int(x) for x in state.get("jail_turns", self.jail_turns)]
        self.jail_cards = [int(x) for x in state.get("jail_cards", self.jail_cards)]
        self.bankrupt = [bool(x) for x in state.get("bankrupt", self.bankrupt)]
        self.owners = {int(k): v for k, v in state.get("owners", {}).items()}
        self.houses = {int(k): int(v) for k, v in state.get("houses", {}).items()}
        self.mortgaged = {int(k): bool(v) for k, v in state.get("mortgaged", {}).items()}
        self.bank_houses = int(state.get("bank_houses", self.bank_houses))
        self.bank_hotels = int(state.get("bank_hotels", self.bank_hotels))
        self.turn = int(state.get("turn", 0))
        self.round_num = int(state.get("round_num", 1))
        self.doubles_count = int(state.get("doubles_count", 0))
        ld = state.get("last_dice", [1, 1])
        self.last_dice = (int(ld[0]), int(ld[1]))
        self.phase = str(state.get("phase", "await_roll"))
        self.pending_space = state.get("pending_space")
        self.winner = state.get("winner")
        self.auction_space = state.get("auction_space")
        self.auction_bid = int(state.get("auction_bid", 0))
        self.auction_leader = state.get("auction_leader")
        self.auction_active = [bool(x) for x in state.get("auction_active", [])]
        self.auction_turn = int(state.get("auction_turn", 0))
        self.auction_after_phase = str(state.get("auction_after_phase", "await_end"))
        self.debt_player = state.get("debt_player")
        self.debt_amount = int(state.get("debt_amount", 0))
        self.debt_creditor = state.get("debt_creditor")
        self.debt_resume_phase = str(state.get("debt_resume_phase", "await_end"))
        self.trade_offer = state.get("trade_offer")
        self.trade_prev_phase = str(state.get("trade_prev_phase", "await_end"))
        self.status_key = str(state.get("status_key", "mono.msg_start"))
        self.status_args = dict(state.get("status_args", {}))

    def get_bot_turn_player(self) -> int | None:
        if self.is_game_over():
            return None
        if self.phase == "auction":
            return self.auction_turn
        if self.phase == "trade_offer" and self.trade_offer is not None:
            return int(self.trade_offer["to"])
        if self.phase == "debt_resolve" and self.debt_player is not None:
            return int(self.debt_player)
        return self.turn

    def _bot_space_value(self, player_id: int, space_idx: int) -> float:
        sp = BOARD_SPACES[space_idx]
        val = float(sp.price)
        if sp.group in ("orange", "red"):
            val *= 1.35
        elif sp.group in ("lightblue", "pink", "yellow"):
            val *= 1.15
        if sp.kind == "prop":
            members = COLOR_GROUPS[sp.group]
            own_cnt = sum(1 for m in members if self.owners.get(m) == player_id)
            opp_cnt = sum(1 for m in members if self.owners.get(m) not in (None, player_id))
            if own_cnt == len(members) - 1:
                val *= 1.65  # Completes monopoly!
            elif opp_cnt == len(members) - 1:
                val *= 1.40  # Blocks opponent monopoly!
        return val

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.is_game_over():
            return None

        if self.phase == "auction" and player_id == self.auction_turn:
            sp_idx = self.auction_space
            if sp_idx is None:
                return {"type": "auction_pass"}
            base_val = self._bot_space_value(player_id, sp_idx)
            max_bid = int(base_val * (0.85 if difficulty == "easy" else 1.2))
            reserve = 200 if difficulty == "easy" else 100
            next_bid = self.auction_bid + 10
            if self.auction_leader != player_id and next_bid <= max_bid and self.cash[player_id] - next_bid >= reserve:
                return {"type": "bid", "amount": next_bid}
            return {"type": "auction_pass"}

        if self.phase == "trade_offer" and self.trade_offer is not None and player_id == self.trade_offer["to"]:
            tr = self.trade_offer
            gain = int(tr["offer_cash"]) - int(tr["req_cash"])
            for sp_idx in tr["offer_props"]:
                gain += int(self._bot_space_value(player_id, sp_idx))
            for sp_idx in tr["req_props"]:
                sp = BOARD_SPACES[sp_idx]
                pen = self._bot_space_value(player_id, sp_idx)
                if sp.kind == "prop" and self.owns_full_group(int(tr["from"]), sp.group):
                    pen *= 1.4
                gain -= int(pen)
            threshold = 0 if difficulty == "easy" else 40
            return {"type": "accept_trade" if gain >= threshold else "decline_trade"}

        if self.phase == "debt_resolve" and player_id == self.debt_player:
            if self.cash[player_id] >= self.debt_amount:
                return {"type": "pay_debt"}
            # Sell houses first (from highest)
            for idx in sorted(self.houses.keys(), key=lambda s: self.houses[s], reverse=True):
                if self.can_sell_house(player_id, idx):
                    return {"type": "sell_house", "space": idx}
            # Mortgage properties
            for idx in sorted(self.owners.keys(), key=lambda s: BOARD_SPACES[s].price):
                if self.can_mortgage(player_id, idx):
                    return {"type": "mortgage", "space": idx}
            return {"type": "declare_bankrupt"}

        if player_id != self.turn:
            return None

        if self.phase == "buy_or_auction" and self.pending_space is not None:
            sp = BOARD_SPACES[self.pending_space]
            if difficulty == "easy":
                should_buy = self.cash[player_id] >= sp.price + 180 and self._rng.random() < 0.72
            else:
                should_buy = self.cash[player_id] >= sp.price + 80
            return {"type": "buy" if should_buy else "decline_buy"}

        if self.phase == "await_roll":
            if self.in_jail[player_id]:
                if self.jail_cards[player_id] > 0:
                    return {"type": "use_jail_card"}
                total_opp_houses = sum(
                    self.houses[idx]
                    for idx, o in self.owners.items()
                    if o not in (None, player_id) and idx in self.houses
                )
                unowned_left = sum(1 for o in self.owners.values() if o is None)
                if difficulty == "hard":
                    # Early game: pay $50 to escape & buy properties; Late game with many houses: stay in jail!
                    if unowned_left >= 8 and total_opp_houses < 6 and self.cash[player_id] >= 250:
                        return {"type": "pay_jail"}
                elif self.cash[player_id] >= 350:
                    return {"type": "pay_jail"}
            return {"type": "roll"}

        if self.phase == "await_end":
            reserve = 350 if difficulty == "easy" else 180
            # Unmortgage if rich
            for idx in self.owners:
                if self.can_unmortgage(player_id, idx) and self.cash[player_id] - self.unmortgage_cost(idx) >= reserve:
                    return {"type": "unmortgage", "space": idx}
            # Build houses (Hard Bot prioritizes up to 3 houses per property for peak ROI + housing scarcity)
            target_cap = 2 if difficulty == "easy" else 3
            build_cands = [idx for idx in self.houses if self.can_build_house(player_id, idx)]
            if build_cands:
                # Prioritize <= 3 houses first, then push to 4/5 if very rich
                preferred = [idx for idx in build_cands if self.houses[idx] < target_cap]
                chosen = preferred or (build_cands if self.cash[player_id] >= 700 else [])
                if chosen:
                    chosen.sort(key=lambda idx: (0 if BOARD_SPACES[idx].group in ("orange", "red") else 1, -BOARD_SPACES[idx].price))
                    sp = BOARD_SPACES[chosen[0]]
                    if self.cash[player_id] - sp.house_cost >= reserve:
                        return {"type": "build_house", "space": chosen[0]}
            return {"type": "end_turn"}

        return None

    def is_game_over(self) -> bool:
        return self.winner is not None or self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.winner == 0:
            diff = self.session.difficulty.upper() if self.session is not None else "EASY"
            return (self.net_worth(0), f"WIN({diff})")
        return None

    def _pname(self, pid: int) -> str:
        if self.session is not None:
            for p in self.session.players:
                if p.get("player_id") == pid:
                    return str(p.get("name", f"P{pid + 1}"))[:8]
        return f"P{pid + 1}"

    def _open_trade_ui(self) -> None:
        if self.turn != self.local_player_id or self.phase not in ("await_roll", "await_end"):
            return
        others = [p for p in self._active_players() if p != self.local_player_id]
        if not others:
            return
        self._trade_mode = True
        self._trade_target = others[0]
        self._trade_offer_cash = 0
        self._trade_req_cash = 0
        self._trade_offer_props.clear()
        self._trade_req_props.clear()

    def _close_trade_ui(self) -> None:
        self._trade_mode = False

    def _cycle_trade_target(self) -> None:
        others = [p for p in self._active_players() if p != self.local_player_id]
        if not others:
            return
        idx = (others.index(self._trade_target) + 1) % len(others) if self._trade_target in others else 0
        self._trade_target = others[idx]
        self._trade_req_props.clear()

    def _adj_trade_cash(self, is_offer: bool, delta: int) -> None:
        if is_offer:
            self._trade_offer_cash = max(0, min(self.cash[self.local_player_id], self._trade_offer_cash + delta))
        else:
            self._trade_req_cash = max(0, min(self.cash[self._trade_target], self._trade_req_cash + delta))

    def _send_trade_offer(self) -> None:
        ok = self.submit_action(
            {
                "type": "propose_trade",
                "to": self._trade_target,
                "offer_cash": self._trade_offer_cash,
                "req_cash": self._trade_req_cash,
                "offer_props": sorted(self._trade_offer_props),
                "req_props": sorted(self._trade_req_props),
            }
        )
        if not ok:
            self.play_sfx("error")
        else:
            self._trade_mode = False

    def handle_escape(self) -> bool:
        if self._trade_mode:
            self._trade_mode = False
            return True
        return False

    def _active_buttons(self) -> list[PixelButton]:
        if self.is_game_over():
            return []
        if self._trade_mode:
            return [
                self.btn_tb_target,
                self.btn_tb_oc_m,
                self.btn_tb_oc_p,
                self.btn_tb_rc_m,
                self.btn_tb_rc_p,
                self.btn_tb_send,
                self.btn_tb_cancel,
            ]
        lp = self.local_player_id
        btns: list[PixelButton] = []
        if self.phase == "await_roll" and self.turn == lp:
            btns.extend([self.btn_roll, self.btn_trade_open])
            if self.in_jail[lp]:
                btns.extend([self.btn_pay_jail, self.btn_card_jail])
        elif self.phase == "buy_or_auction" and self.turn == lp:
            btns.extend([self.btn_buy, self.btn_decline])
        elif self.phase == "auction" and self.auction_turn == lp:
            btns.extend([self.btn_bid10, self.btn_bid50, self.btn_auc_pass])
        elif self.phase == "await_end" and self.turn == lp:
            btns.extend([self.btn_end, self.btn_trade_open, self.btn_build, self.btn_sell_h, self.btn_mort, self.btn_unmort])
        elif self.phase == "debt_resolve" and self.debt_player == lp:
            btns.extend([self.btn_pay_debt, self.btn_bankrupt, self.btn_sell_h, self.btn_mort])
        elif self.phase == "trade_offer" and self.trade_offer is not None and self.trade_offer["to"] == lp:
            btns.extend([self.btn_trade_acc, self.btn_trade_dec])
        return btns

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            return

        for btn in self._active_buttons():
            if btn.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, r in SPACE_RECTS.items():
                if r.collidepoint(event.pos):
                    if self._trade_mode:
                        owner = self.owners.get(idx)
                        sp = BOARD_SPACES[idx]
                        has_h = sp.kind == "prop" and any(self.houses.get(m, 0) > 0 for m in COLOR_GROUPS[sp.group])
                        if not has_h:
                            if owner == self.local_player_id:
                                if idx in self._trade_offer_props:
                                    self._trade_offer_props.remove(idx)
                                else:
                                    self._trade_offer_props.add(idx)
                            elif owner == self._trade_target:
                                if idx in self._trade_req_props:
                                    self._trade_req_props.remove(idx)
                                else:
                                    self._trade_req_props.add(idx)
                    self.selected_space = idx
                    self.play_sfx("click")
                    return

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.shake.update(dt)
        if self.dice_anim_timer > 0.0:
            self.dice_anim_timer = max(0.0, self.dice_anim_timer - dt)

    def _draw_die(self, surface: pygame.Surface, rect: pygame.Rect, value: int) -> None:
        draw_panel(surface, rect, fill=CRISP_WHITE, border=INK_BLACK, shadow=False)
        cx, cy = rect.center
        pips = {
            1: [(0, 0)],
            2: [(-4, -4), (4, 4)],
            3: [(-4, -4), (0, 0), (4, 4)],
            4: [(-4, -4), (4, -4), (-4, 4), (4, 4)],
            5: [(-4, -4), (4, -4), (0, 0), (-4, 4), (4, 4)],
            6: [(-4, -5), (4, -5), (-4, 0), (4, 0), (-4, 5), (4, 5)],
        }.get(value, [(0, 0)])
        for dx, dy in pips:
            pygame.draw.rect(surface, INK_BLACK, (cx + dx - 1, cy + dy - 1, 3, 3))

    def _draw_board(self, surface: pygame.Surface, ox: int, oy: int, t) -> None:
        outer = pygame.Rect(8 + ox, 41 + oy, 309, 309)
        pygame.draw.rect(surface, RETRO_FELT, outer)
        pygame.draw.rect(surface, CRT_SLATE, outer, 1)

        for idx, base_rect in SPACE_RECTS.items():
            r = base_rect.move(ox, oy)
            sp = BOARD_SPACES[idx]
            is_sel = idx == self.selected_space
            fill = CRT_SLATE if is_sel else DEEP_CABINET
            pygame.draw.rect(surface, fill, r)
            pygame.draw.rect(surface, COIN_GOLD if is_sel else CRT_SLATE, r, 1)

            # Group color bar
            if sp.group in GROUP_COLORS:
                col = GROUP_COLORS[sp.group]
                if 1 <= idx <= 9:
                    bar = pygame.Rect(r.left + 1, r.top + 1, r.w - 2, 6)
                elif 11 <= idx <= 19:
                    bar = pygame.Rect(r.right - 7, r.top + 1, 6, r.h - 2)
                elif 21 <= idx <= 29:
                    bar = pygame.Rect(r.left + 1, r.bottom - 7, r.w - 2, 6)
                elif 31 <= idx <= 39:
                    bar = pygame.Rect(r.left + 1, r.top + 1, 6, r.h - 2)
                else:
                    bar = None
                if bar is not None:
                    pygame.draw.rect(surface, col, bar)

            # Owner pip
            owner = self.owners.get(idx)
            if owner is not None:
                ocol = dim_color(PLAYER_COLORS[owner], 0.45) if self.mortgaged.get(idx, False) else PLAYER_COLORS[owner]
                pygame.draw.rect(surface, ocol, (r.left + 3, r.bottom - 7, 5, 5))
                if self.mortgaged.get(idx, False):
                    pygame.draw.line(surface, DANGER_RED, (r.left + 2, r.top + 2), (r.right - 3, r.bottom - 3), 1)

            # Houses / Hotel pips
            h = self.houses.get(idx, 0)
            if h == 5:
                pygame.draw.rect(surface, DANGER_RED, (r.centerx - 4, r.top + 8, 8, 5))
            elif h > 0:
                for hi in range(h):
                    pygame.draw.rect(surface, LASER_GREEN, (r.left + 3 + hi * 5, r.top + 8, 4, 4))

            # Corner labels
            if self.app is not None and sp.kind in ("go", "jail", "parking", "goto_jail", "chance", "cc", "tax"):
                tag = {
                    "go": "GO",
                    "jail": "JAIL",
                    "parking": "PARK",
                    "goto_jail": "TO J",
                    "chance": "?",
                    "cc": "$",
                    "tax": "TAX",
                }[sp.kind]
                self.app.fonts.draw_text(surface, tag, r.center, size="xs", color=COIN_GOLD if sp.kind == "go" else CRISP_WHITE, bold=True, align="center", shadow_color=None)

        # Draw player tokens
        offsets = [(-6, -6), (6, -6), (-6, 6), (6, 6)]
        for pid in range(self.num_players):
            if self.bankrupt[pid]:
                continue
            pos = self.positions[pid]
            cx, cy = SPACE_RECTS[pos].center
            dx, dy = offsets[pid % 4]
            tx, ty = cx + dx + ox, cy + dy + oy
            pygame.draw.circle(surface, INK_BLACK, (tx + 1, ty + 1), 4)
            pygame.draw.circle(surface, PLAYER_COLORS[pid], (tx, ty), 4)
            pygame.draw.circle(surface, CRISP_WHITE, (tx, ty), 4, 1)

        # Center Arcade hub inside board
        center_r = pygame.Rect(54 + ox, 87 + oy, 217, 217)
        draw_panel(surface, center_r, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        d1, d2 = self.last_dice
        if self.dice_anim_timer > 0.0:
            d1 = self._rng.randint(1, 6)
            d2 = self._rng.randint(1, 6)
        self._draw_die(surface, pygame.Rect(center_r.centerx - 26, center_r.top + 18, 22, 22), d1)
        self._draw_die(surface, pygame.Rect(center_r.centerx + 4, center_r.top + 18, 22, 22), d2)

        if self.app is not None:
            fonts = self.app.fonts
            fonts.draw_text(surface, f"XOCHI MONOPOLY", (center_r.centerx, center_r.top + 52), size="xs", color=COIN_GOLD, bold=True, align="center")
            rnd_txt = f"R{self.round_num}/40" if self.fast_rounds else f"R{self.round_num}"
            fonts.draw_text(surface, f"{rnd_txt}  H:{self.bank_houses}  HTL:{self.bank_hotels}", (center_r.centerx, center_r.top + 68), size="xs", color=ELECTRIC_CYAN, align="center")
            msg = t(self.status_key, **self.status_args)
            lines = fonts.wrap_text(msg, center_r.w - 18, size="xs")
            ly = center_r.top + 96
            for line in lines[:5]:
                fonts.draw_text(surface, line, (center_r.centerx, ly), size="xs", color=CRISP_WHITE, align="center")
                ly += 14

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        ox, oy = self.shake.get_offset()
        t = self.app.i18n.t if self.app is not None else (lambda k, **_: k)

        self._draw_board(surface, ox, oy, t)

        panel = pygame.Rect(324 + ox, 38 + oy, 308, 314)
        draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=LASER_GREEN)

        if self.app is not None:
            fonts = self.app.fonts
            # Player strip (2..4 players)
            py = panel.top + 6
            pw = (panel.w - 16 - (self.num_players - 1) * 4) // self.num_players
            for pid in range(self.num_players):
                pr = pygame.Rect(panel.left + 8 + pid * (pw + 4), py, pw, 36)
                is_cur = pid == self.turn and not self.is_game_over()
                bcol = DANGER_RED if self.bankrupt[pid] else (PLAYER_COLORS[pid] if is_cur else CRT_SLATE)
                draw_panel(surface, pr, fill=CRT_SLATE if is_cur else ARCADE_VOID, border=bcol, shadow=False)
                fonts.draw_text(surface, self._pname(pid)[:6], (pr.centerx, pr.top + 10), size="xs", color=PLAYER_COLORS[pid], bold=True, align="center")
                cash_txt = "OUT" if self.bankrupt[pid] else f"${self.cash[pid]}"
                fonts.draw_text(surface, cash_txt, (pr.centerx, pr.top + 24), size="xs", color=CRISP_WHITE if not self.bankrupt[pid] else DANGER_RED, align="center")

            # Middle card area
            card_r = pygame.Rect(panel.left + 8, panel.top + 48, panel.w - 16, 178)
            draw_panel(surface, card_r, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)

            if self.is_game_over() and self.winner is not None:
                fonts.draw_text(surface, t("mono.winner", name=self._pname(self.winner)), (card_r.centerx, card_r.top + 38), size="md", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, t("mono.net_worth_val", val=self.net_worth(self.winner)), (card_r.centerx, card_r.top + 68), size="sm", color=LASER_GREEN, align="center")
            elif self._trade_mode:
                fonts.draw_text(surface, t("mono.trade_builder"), (card_r.centerx, card_r.top + 14), size="sm", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, t("mono.trade_hint"), (card_r.centerx, card_r.top + 32), size="xs", color=ELECTRIC_CYAN, align="center")
                self.btn_tb_target.draw(surface, fonts, label_override=self._pname(self._trade_target))
                fonts.draw_text(surface, f"YOU: ${self._trade_offer_cash} ({len(self._trade_offer_props)}P)", (380, 232), size="xs", color=LASER_GREEN, align="center")
                fonts.draw_text(surface, f"{self._pname(self._trade_target)}: ${self._trade_req_cash} ({len(self._trade_req_props)}P)", (540, 232), size="xs", color=ARCADE_MAGENTA, align="center")
            elif self.phase == "auction" and self.auction_space is not None:
                sp = BOARD_SPACES[self.auction_space]
                fonts.draw_text(surface, t("mono.auction_title"), (card_r.centerx, card_r.top + 16), size="sm", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, t(sp.name_key), (card_r.centerx, card_r.top + 38), size="sm", color=CRISP_WHITE, bold=True, align="center")
                fonts.draw_text(surface, f"${self.auction_bid}", (card_r.centerx, card_r.top + 68), size="xl", color=LASER_GREEN, bold=True, align="center")
                ldr = self._pname(self.auction_leader) if self.auction_leader is not None else "---"
                fonts.draw_text(surface, t("mono.auction_turn", turn=self._pname(self.auction_turn), leader=ldr), (card_r.centerx, card_r.top + 104), size="xs", color=ELECTRIC_CYAN, align="center")
            elif self.phase == "trade_offer" and self.trade_offer is not None:
                tr = self.trade_offer
                fonts.draw_text(surface, t("mono.trade_offer_title", frm=self._pname(tr["from"])), (card_r.centerx, card_r.top + 18), size="sm", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, f"+${tr['offer_cash']} & {len(tr['offer_props'])} props", (card_r.centerx, card_r.top + 54), size="sm", color=LASER_GREEN, align="center")
                fonts.draw_text(surface, t("mono.trade_for"), (card_r.centerx, card_r.top + 80), size="xs", color=CRISP_WHITE, align="center")
                fonts.draw_text(surface, f"-${tr['req_cash']} & {len(tr['req_props'])} props", (card_r.centerx, card_r.top + 106), size="sm", color=ARCADE_MAGENTA, align="center")
            else:
                # Selected Space Deed Card
                sp_idx = self.pending_space if (self.phase == "buy_or_auction" and self.pending_space is not None) else self.selected_space
                sp = BOARD_SPACES[sp_idx]
                hdr_col = GROUP_COLORS.get(sp.group, CRT_SLATE)
                pygame.draw.rect(surface, hdr_col, (card_r.left + 6, card_r.top + 6, card_r.w - 12, 22))
                fonts.draw_text(surface, t(sp.name_key), (card_r.centerx, card_r.top + 17), size="sm", color=INK_BLACK if hdr_col in (COIN_GOLD, ELECTRIC_CYAN, LASER_GREEN, CRISP_WHITE) else CRISP_WHITE, bold=True, align="center", shadow_color=None)
                if sp.kind in PURCHASABLE_KINDS:
                    owner = self.owners.get(sp_idx)
                    own_txt = self._pname(owner) if owner is not None else t("mono.unowned")
                    fonts.draw_text(surface, f"${sp.price}  •  {own_txt}", (card_r.centerx, card_r.top + 40), size="xs", color=COIN_GOLD, align="center")
                    if sp.kind == "prop":
                        fonts.draw_text(surface, f"Rent: {sp.rents[0]} | 1H:{sp.rents[1]} 2H:{sp.rents[2]}", (card_r.centerx, card_r.top + 62), size="xs", color=CRISP_WHITE, align="center")
                        fonts.draw_text(surface, f"3H:{sp.rents[3]} 4H:{sp.rents[4]} HTL:{sp.rents[5]}", (card_r.centerx, card_r.top + 78), size="xs", color=LASER_GREEN, align="center")
                        fonts.draw_text(surface, f"House: ${sp.house_cost} • Mort: ${sp.price // 2}", (card_r.centerx, card_r.top + 98), size="xs", color=ELECTRIC_CYAN, align="center")
                    elif sp.kind == "rr":
                        fonts.draw_text(surface, "1: $25 | 2: $50 | 3: $100 | 4: $200", (card_r.centerx, card_r.top + 68), size="xs", color=CRISP_WHITE, align="center")
                    else:
                        fonts.draw_text(surface, "1 Util: 4x Dice | 2 Utils: 10x Dice", (card_r.centerx, card_r.top + 68), size="xs", color=CRISP_WHITE, align="center")
                else:
                    fonts.draw_text(surface, t("mono.click_space_hint"), (card_r.centerx, card_r.top + 72), size="xs", color=CRISP_WHITE, align="center")

            # Draw active contextual buttons with updated labels/enabled states
            self._sync_button_states(t)
            for btn in self._active_buttons():
                btn.draw(surface, fonts)

        self.particles.draw(surface)

    def _sync_button_states(self, t) -> None:
        lp = self.local_player_id
        self.btn_roll.label = t("mono.btn_roll")
        self.btn_end.label = t("mono.btn_end")
        self.btn_trade_open.label = t("mono.btn_trade")
        self.btn_buy.label = t("mono.btn_buy")
        self.btn_decline.label = t("mono.btn_auction")
        self.btn_auc_pass.label = t("mono.btn_pass")
        self.btn_pay_jail.label = "$50 JAIL"
        self.btn_card_jail.label = f"CARD({self.jail_cards[lp]})"
        self.btn_build.label = "+H"
        self.btn_sell_h.label = "-H"
        self.btn_mort.label = "MORT"
        self.btn_unmort.label = "REDEEM"
        self.btn_pay_debt.label = t("mono.btn_pay_debt")
        self.btn_bankrupt.label = t("mono.btn_bankrupt")
        self.btn_trade_acc.label = t("mono.btn_accept")
        self.btn_trade_dec.label = t("mono.btn_decline")
        self.btn_tb_send.label = t("mono.btn_send")
        self.btn_tb_cancel.label = t("mono.btn_cancel")

        if self.phase == "buy_or_auction" and self.pending_space is not None:
            self.btn_buy.enabled = self.cash[lp] >= BOARD_SPACES[self.pending_space].price
        self.btn_bid10.enabled = self.cash[lp] >= self.auction_bid + 10
        self.btn_bid50.enabled = self.cash[lp] >= self.auction_bid + 50
        self.btn_pay_jail.enabled = self.in_jail[lp] and self.cash[lp] >= 50
        self.btn_card_jail.enabled = self.in_jail[lp] and self.jail_cards[lp] > 0
        self.btn_build.enabled = self.can_build_house(lp, self.selected_space)
        self.btn_sell_h.enabled = self.can_sell_house(lp, self.selected_space)
        self.btn_mort.enabled = self.can_mortgage(lp, self.selected_space)
        self.btn_unmort.enabled = self.can_unmortgage(lp, self.selected_space)
        self.btn_pay_debt.enabled = self.debt_player == lp and self.cash[lp] >= self.debt_amount
