"""Coup — 15-card court bluffing, challenges, blocks, Reaction Timer & 2-6P LAN."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import ActionLog, CardRenderer, ReactionTimer, draw_chip_stack, draw_tooltip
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
    NEON_PURPLE,
    RETRO_FELT,
    RGB,
    dim_color,
)
from core.pixel_art import ParticleSystem, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton

COUP_ROLES: tuple[str, ...] = ("duke", "assassin", "captain", "ambassador", "contessa")

ROLE_COLORS: dict[str, RGB] = {
    "duke": NEON_PURPLE,
    "assassin": DANGER_RED,
    "captain": ELECTRIC_CYAN,
    "ambassador": LASER_GREEN,
    "contessa": ARCADE_MAGENTA,
}

ACTION_CLAIMED_ROLE: dict[str, str | None] = {
    "income": None,
    "foreign_aid": None,
    "coup": None,
    "tax": "duke",
    "assassinate": "assassin",
    "steal": "captain",
    "exchange": "ambassador",
}

ACTION_BLOCK_ROLES: dict[str, tuple[str, ...]] = {
    "foreign_aid": ("duke",),
    "assassinate": ("contessa",),
    "steal": ("captain", "ambassador"),
}


def make_coup_deck(seed: int | None = None) -> list[str]:
    deck = [role for role in COUP_ROLES for _ in range(3)]
    random.Random(seed).shuffle(deck)
    return deck


@dataclass
class CoupPlayer:
    player_id: int
    name: str
    is_bot: bool
    coins: int = 2
    influences: list[dict[str, Any]] = field(default_factory=list)

    @property
    def alive_indices(self) -> list[int]:
        return [i for i, inf in enumerate(self.influences) if not inf.get("revealed", False)]

    @property
    def alive(self) -> bool:
        return len(self.alive_indices) > 0

    def has_role(self, role: str) -> bool:
        return any((not inf.get("revealed", False)) and inf.get("role") == role for inf in self.influences)


class CoupGame(BaseGame):
    """Coup (2-6 players) with all 7 actions, Challenge/Block reactions & bluffing bots."""

    REACTION_DURATION = 6.0

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=4)
        self.reaction_timer = ReactionTimer(self.REACTION_DURATION)

        self.players: list[CoupPlayer] = []
        self.deck: list[str] = []
        self.turn: int = 0
        self.phase: str = "action_select"
        # "action_select" | "reaction_action" | "reaction_block" | "lose_influence" | "exchange_choose" | "game_over"
        self.winner: int | None = None

        # Pending action / reaction state
        self.pending_action: dict[str, Any] | None = None
        self.pending_responders: list[int] = []
        self.blocker_id: int | None = None
        self.block_role: str | None = None
        self.losing_player: int | None = None
        self.after_loss_step: dict[str, Any] | None = None
        self.exchange_pool: list[str] = []
        self.exchange_selected: list[int] = []

        # UI state
        self.pending_target_action: str | None = None
        self._pod_rects: list[tuple[int, pygame.Rect]] = []
        self._my_inf_rects: list[tuple[int, pygame.Rect]] = []
        self._exch_rects: list[tuple[int, pygame.Rect]] = []
        self._hover_role: str | None = None
        self._hover_pos: tuple[int, int] = (0, 0)
        self._client_view: dict[str, Any] | None = None

        # 7 Action buttons (bottom strip)
        act_specs = [
            ("income", 12, 74, CRISP_WHITE),
            ("foreign_aid", 90, 96, ELECTRIC_CYAN),
            ("coup", 190, 68, DANGER_RED),
            ("tax", 262, 84, NEON_PURPLE),
            ("assassinate", 350, 96, DANGER_RED),
            ("steal", 450, 82, ELECTRIC_CYAN),
            ("exchange", 536, 92, LASER_GREEN),
        ]
        self.action_buttons: list[tuple[str, PixelButton]] = [
            (act, PixelButton((bx, 326, bw, 26), "", lambda a=act: self._on_action_btn(a), border=col, font_size="xs"))
            for act, bx, bw, col in act_specs
        ]

        # Reaction buttons
        self.btn_pass = PixelButton((96, 326, 120, 26), "", lambda: self.submit_action({"type": "react", "choice": "pass"}), border=LASER_GREEN, font_size="xs")
        self.btn_challenge = PixelButton((224, 326, 130, 26), "", lambda: self.submit_action({"type": "react", "choice": "challenge"}), border=DANGER_RED, font_size="xs")
        self.btn_block_a = PixelButton((362, 326, 130, 26), "", lambda: self._on_block_idx(0), border=COIN_GOLD, font_size="xs")
        self.btn_block_b = PixelButton((498, 326, 130, 26), "", lambda: self._on_block_idx(1), border=COIN_GOLD, font_size="xs")
        self.btn_play_again = PixelButton((235, 326, 170, 26), "", self._on_play_again, border=LASER_GREEN, font_size="sm")

        self.reset()

    def _build_players(self) -> list[CoupPlayer]:
        if self.session is not None and self.session.players:
            out = []
            for p in self.session.players[:6]:
                pid = int(p["player_id"])
                out.append(CoupPlayer(player_id=pid, name=str(p.get("name", f"P{pid + 1}"))[:11], is_bot=self.session.is_bot_player(pid)))
            if len(out) >= 2:
                return out
        return [
            CoupPlayer(0, "YOU", False),
            CoupPlayer(1, "BOT 1", True),
            CoupPlayer(2, "BOT 2", True),
            CoupPlayer(3, "BOT 3", True),
        ]

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.players = self._build_players()
        self.deck = make_coup_deck(seed=seed)
        for p in self.players:
            p.coins = 2
            p.influences = [
                {"role": self.deck.pop(), "revealed": False},
                {"role": self.deck.pop(), "revealed": False},
            ]
        self.turn = 0
        self.phase = "action_select"
        self.winner = None
        self.pending_action = None
        self.pending_responders = []
        self.blocker_id = None
        self.block_role = None
        self.losing_player = None
        self.after_loss_step = None
        self.exchange_pool = []
        self.exchange_selected = []
        self.pending_target_action = None
        self.reaction_timer.stop()
        self._client_view = None
        self.log.clear()
        self.log.push(self.t("coup.log_start"))

    def _alive_players(self) -> list[CoupPlayer]:
        return [p for p in self.players if p.alive]

    def _next_alive(self, pid: int) -> int:
        n = len(self.players)
        for off in range(1, n + 1):
            c = (pid + off) % n
            if self.players[c].alive:
                return c
        return pid

    def _advance_turn(self) -> None:
        alive = self._alive_players()
        if len(alive) <= 1:
            self.phase = "game_over"
            self.winner = alive[0].player_id if alive else None
            self.reaction_timer.stop()
            if self.winner is not None:
                self.log.push(f"{self.players[self.winner].name} WINS!")
                self.play_sfx("win" if self.winner == self.local_player_id else "lose")
                self.particles.emit_burst(320, 170, [COIN_GOLD, ARCADE_MAGENTA])
            return
        self.pending_action = None
        self.pending_responders = []
        self.blocker_id = None
        self.block_role = None
        self.losing_player = None
        self.after_loss_step = None
        self.pending_target_action = None
        self.reaction_timer.stop()
        self.turn = self._next_alive(self.turn)
        self.phase = "action_select"

    def _replace_proven_card(self, pid: int, role: str) -> None:
        p = self.players[pid]
        for inf in p.influences:
            if not inf["revealed"] and inf["role"] == role:
                self.deck.append(role)
                self._rng.shuffle(self.deck)
                inf["role"] = self.deck.pop()
                return

    def _trigger_lose_influence(self, pid: int, continuation: dict[str, Any]) -> None:
        p = self.players[pid]
        alive_idx = p.alive_indices
        if not alive_idx:
            self._run_continuation(continuation)
            return
        if len(alive_idx) == 1:
            idx = alive_idx[0]
            p.influences[idx]["revealed"] = True
            self.log.push(f"{p.name}: -{self.t('coup.role_' + p.influences[idx]['role'])}")
            self.play_sfx("hit")
            self._run_continuation(continuation)
            return
        self.losing_player = pid
        self.after_loss_step = continuation
        self.reaction_timer.stop()
        self.phase = "lose_influence"

    def _run_continuation(self, cont: dict[str, Any] | None) -> None:
        alive = self._alive_players()
        if len(alive) <= 1:
            self._advance_turn()
            return
        kind = cont.get("kind") if cont else "next_turn"
        if kind == "exec_action":
            self._execute_pending_action()
        else:
            self._advance_turn()

    def _execute_pending_action(self) -> None:
        act = self.pending_action
        if not act:
            self._advance_turn()
            return
        actor = self.players[act["actor"]]
        if not actor.alive:
            self._advance_turn()
            return
        atype = act["type"]
        target_id = act.get("target")

        if atype == "income":
            actor.coins += 1
            self.log.push(f"{actor.name}: +1 (Income)")
            self.play_sfx("chip")
            self._advance_turn()
        elif atype == "foreign_aid":
            actor.coins += 2
            self.log.push(f"{actor.name}: +2 (Aid)")
            self.play_sfx("chip")
            self._advance_turn()
        elif atype == "tax":
            actor.coins += 3
            self.log.push(f"{actor.name}: +3 (Tax)")
            self.play_sfx("chip")
            self._advance_turn()
        elif atype == "steal" and target_id is not None:
            tgt = self.players[target_id]
            stolen = min(2, tgt.coins)
            tgt.coins -= stolen
            actor.coins += stolen
            self.log.push(f"{actor.name}: -{stolen} <- {tgt.name}")
            self.play_sfx("chip")
            self._advance_turn()
        elif atype == "assassinate" and target_id is not None:
            tgt = self.players[target_id]
            if tgt.alive:
                self._trigger_lose_influence(target_id, {"kind": "next_turn"})
            else:
                self._advance_turn()
        elif atype == "coup" and target_id is not None:
            tgt = self.players[target_id]
            if tgt.alive:
                self._trigger_lose_influence(target_id, {"kind": "next_turn"})
            else:
                self._advance_turn()
        elif atype == "exchange":
            keep_roles = [inf["role"] for inf in actor.influences if not inf["revealed"]]
            drawn = [self.deck.pop(), self.deck.pop()]
            self.exchange_pool = keep_roles + drawn
            self.exchange_selected = []
            self.phase = "exchange_choose"
            self.reaction_timer.stop()
        else:
            self._advance_turn()

    def _allowed_block_roles_for(self, pid: int) -> tuple[str, ...]:
        if not self.pending_action or self.phase != "reaction_action":
            return ()
        atype = self.pending_action["type"]
        if pid == self.pending_action["actor"]:
            return ()
        if atype == "foreign_aid":
            return ACTION_BLOCK_ROLES["foreign_aid"]
        if atype in ("assassinate", "steal") and pid == self.pending_action.get("target"):
            return ACTION_BLOCK_ROLES[atype]
        return ()

    def _resolve_challenge(self, challenger_id: int, defender_id: int, claimed_role: str, on_proven: dict[str, Any], on_caught: dict[str, Any]) -> None:
        defender = self.players[defender_id]
        if defender.has_role(claimed_role):
            self.log.push(f"{defender.name} PROVES {self.t('coup.role_' + claimed_role)}!")
            self._replace_proven_card(defender_id, claimed_role)
            self.play_sfx("bell")
            self._trigger_lose_influence(challenger_id, on_proven)
        else:
            self.log.push(f"{challenger_id + 1}: CAUGHT {defender.name}!")
            self.play_sfx("bluff")
            self._trigger_lose_influence(defender_id, on_caught)

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if not isinstance(action, dict):
            return False, "invalid_action"
        atype = action.get("type")

        if self.phase == "game_over":
            return False, "game_over"

        if self.phase == "action_select":
            if player_id != self.turn:
                return False, "not_your_turn"
            actor = self.players[player_id]
            if actor.coins >= 10 and atype != "coup":
                return False, "must_coup"

            if atype not in ACTION_CLAIMED_ROLE:
                return False, "unknown_action"

            target = action.get("target")
            if atype in ("coup", "assassinate", "steal"):
                try:
                    target = int(target)
                except (TypeError, ValueError):
                    return False, "invalid_target"
                if target == player_id or not (0 <= target < len(self.players)) or not self.players[target].alive:
                    return False, "invalid_target"
            else:
                target = None

            if atype == "coup":
                if actor.coins < 7:
                    return False, "not_enough_coins"
                actor.coins -= 7
                self.pending_action = {"type": "coup", "actor": player_id, "target": target}
                self.log.push(f"{actor.name}: COUP -> {self.players[target].name}")
                self._execute_pending_action()
                return True, ""

            if atype == "assassinate":
                if actor.coins < 3:
                    return False, "not_enough_coins"
                actor.coins -= 3

            if atype == "income":
                self.pending_action = {"type": "income", "actor": player_id}
                self._execute_pending_action()
                return True, ""

            # Actions entering reaction window
            self.pending_action = {"type": atype, "actor": player_id, "target": target}
            self.pending_responders = [p.player_id for p in self.players if p.alive and p.player_id != player_id]
            self.phase = "reaction_action"
            self.reaction_timer.start(self.REACTION_DURATION)
            tgt_txt = f"->{self.players[target].name}" if target is not None else ""
            self.log.push(f"{actor.name}: {self.t('coup.act_' + atype)}{tgt_txt}")
            self.play_sfx("click")
            return True, ""

        if self.phase == "reaction_action":
            if atype != "react":
                return False, "wrong_phase"
            if player_id not in self.pending_responders:
                return False, "not_responder"
            choice = action.get("choice")
            assert self.pending_action is not None

            if choice == "pass":
                self.pending_responders.remove(player_id)
                if not self.pending_responders:
                    self._execute_pending_action()
                return True, ""

            if choice == "challenge":
                claimed = ACTION_CLAIMED_ROLE.get(self.pending_action["type"])
                if claimed is None:
                    return False, "cannot_challenge"
                self._resolve_challenge(
                    challenger_id=player_id,
                    defender_id=self.pending_action["actor"],
                    claimed_role=claimed,
                    on_proven={"kind": "exec_action"},
                    on_caught={"kind": "next_turn"},
                )
                return True, ""

            if choice == "block":
                allowed_blocks = self._allowed_block_roles_for(player_id)
                if not allowed_blocks:
                    return False, "cannot_block"
                b_role = str(action.get("role", allowed_blocks[0]))
                if b_role not in allowed_blocks:
                    return False, "invalid_block_role"
                self.blocker_id = player_id
                self.block_role = b_role
                self.pending_responders = [p.player_id for p in self.players if p.alive and p.player_id != player_id]
                self.phase = "reaction_block"
                self.reaction_timer.start(self.REACTION_DURATION)
                self.log.push(f"{self.players[player_id].name}: BLOCK ({self.t('coup.role_' + b_role)})")
                self.play_sfx("bell")
                return True, ""

            return False, "invalid_react"

        if self.phase == "reaction_block":
            if atype != "react":
                return False, "wrong_phase"
            if player_id not in self.pending_responders:
                return False, "not_responder"
            choice = action.get("choice")
            if choice == "pass":
                self.pending_responders.remove(player_id)
                if not self.pending_responders:
                    self.log.push(self.t("coup.log_blocked"))
                    self._advance_turn()
                return True, ""
            if choice == "challenge":
                assert self.blocker_id is not None and self.block_role is not None
                self._resolve_challenge(
                    challenger_id=player_id,
                    defender_id=self.blocker_id,
                    claimed_role=self.block_role,
                    on_proven={"kind": "next_turn"},
                    on_caught={"kind": "exec_action"},
                )
                return True, ""
            return False, "invalid_react"

        if self.phase == "lose_influence":
            if player_id != self.losing_player or atype != "choose_loss":
                return False, "wrong_phase"
            try:
                cidx = int(action.get("card_index", -1))
            except (TypeError, ValueError):
                return False, "invalid_card_index"
            p = self.players[player_id]
            if cidx not in p.alive_indices:
                return False, "invalid_card_index"
            p.influences[cidx]["revealed"] = True
            self.log.push(f"{p.name}: -{self.t('coup.role_' + p.influences[cidx]['role'])}")
            self.play_sfx("hit")
            cont = self.after_loss_step
            self.losing_player = None
            self.after_loss_step = None
            self._run_continuation(cont)
            return True, ""

        if self.phase == "exchange_choose":
            if player_id != self.turn or atype != "exchange_keep":
                return False, "wrong_phase"
            p = self.players[player_id]
            need = len(p.alive_indices)
            indices = action.get("indices", [])
            if not isinstance(indices, list) or len(indices) != need or len(set(indices)) != need:
                return False, "invalid_exchange"
            if any((not isinstance(i, int)) or i < 0 or i >= len(self.exchange_pool) for i in indices):
                return False, "invalid_exchange"
            kept_roles = [self.exchange_pool[i] for i in indices]
            returned = [r for idx, r in enumerate(self.exchange_pool) if idx not in indices]
            self.deck.extend(returned)
            self._rng.shuffle(self.deck)
            ki = 0
            for inf in p.influences:
                if not inf["revealed"]:
                    inf["role"] = kept_roles[ki]
                    ki += 1
            self.exchange_pool = []
            self.exchange_selected = []
            self.log.push(f"{p.name}: EXCHANGE")
            self._advance_turn()
            return True, ""

        return False, "wrong_phase"

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "action_select":
            return self.turn
        if self.phase in ("reaction_action", "reaction_block") and self.pending_responders:
            return self.pending_responders[0]
        if self.phase == "lose_influence":
            return self.losing_player
        if self.phase == "exchange_choose":
            return self.turn
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        p = self.players[player_id]
        if self.phase == "lose_influence" and player_id == self.losing_player:
            return {"type": "choose_loss", "card_index": p.alive_indices[0]}

        if self.phase == "exchange_choose" and player_id == self.turn:
            need = len(p.alive_indices)
            rank_prio = {"duke": 5, "contessa": 4, "captain": 3, "assassin": 2, "ambassador": 1}
            ordered = sorted(range(len(self.exchange_pool)), key=lambda i: rank_prio.get(self.exchange_pool[i], 0), reverse=True)
            return {"type": "exchange_keep", "indices": ordered[:need]}

        if self.phase == "reaction_action" and player_id in self.pending_responders:
            assert self.pending_action is not None
            atype = self.pending_action["type"]
            claimed = ACTION_CLAIMED_ROLE.get(atype)
            # Count visible + own roles to catch impossible claims
            if claimed and difficulty == "hard":
                seen = sum(1 for pl in self.players for inf in pl.influences if inf["revealed"] and inf["role"] == claimed)
                seen += sum(1 for inf in p.influences if (not inf["revealed"]) and inf["role"] == claimed)
                if seen >= 3:
                    return {"type": "react", "choice": "challenge"}

            blocks = self._allowed_block_roles_for(player_id)
            if blocks:
                if any(p.has_role(b) for b in blocks):
                    chosen = next(b for b in blocks if p.has_role(b))
                    return {"type": "react", "choice": "block", "role": chosen}
                if atype == "assassinate" and len(p.alive_indices) == 1 and self._rng.random() < 0.55:
                    return {"type": "react", "choice": "block", "role": "contessa"}

            if claimed and self._rng.random() < (0.12 if difficulty == "easy" else 0.18):
                return {"type": "react", "choice": "challenge"}
            return {"type": "react", "choice": "pass"}

        if self.phase == "reaction_block" and player_id in self.pending_responders:
            if self.block_role and difficulty == "hard":
                seen = sum(1 for pl in self.players for inf in pl.influences if inf["revealed"] and inf["role"] == self.block_role)
                seen += sum(1 for inf in p.influences if (not inf["revealed"]) and inf["role"] == self.block_role)
                if seen >= 3:
                    return {"type": "react", "choice": "challenge"}
            if self.pending_action and self.pending_action["actor"] == player_id and self._rng.random() < 0.22:
                return {"type": "react", "choice": "challenge"}
            return {"type": "react", "choice": "pass"}

        if self.phase == "action_select" and player_id == self.turn:
            others = [pl for pl in self.players if pl.alive and pl.player_id != player_id]
            target = max(others, key=lambda pl: (len(pl.alive_indices), pl.coins)).player_id
            if p.coins >= 10 or (p.coins >= 7 and (difficulty == "hard" or self._rng.random() < 0.7)):
                return {"type": "coup", "target": target}
            if p.has_role("assassin") and p.coins >= 3 and self._rng.random() < 0.6:
                return {"type": "assassinate", "target": target}
            if p.has_role("duke") or (difficulty == "hard" and self._rng.random() < 0.25):
                return {"type": "tax"}
            if p.has_role("captain"):
                rich = [pl for pl in others if pl.coins >= 2]
                if rich:
                    return {"type": "steal", "target": rich[0].player_id}
            if p.has_role("ambassador") and self._rng.random() < 0.35:
                return {"type": "exchange"}
            return {"type": "foreign_aid" if self._rng.random() < 0.45 else "income"}

        return None

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        reveal_all = self.phase == "game_over"
        p_out = []
        for p in self.players:
            infs = []
            for inf in p.influences:
                if p.player_id == player_id or inf["revealed"] or reveal_all:
                    infs.append({"role": inf["role"], "revealed": inf["revealed"]})
                else:
                    infs.append({"role": None, "revealed": False, "hidden": True})
            p_out.append(
                {
                    "player_id": p.player_id,
                    "name": p.name,
                    "is_bot": p.is_bot,
                    "coins": p.coins,
                    "influences": infs,
                }
            )
        return {
            "phase": self.phase,
            "turn": self.turn,
            "winner": self.winner,
            "players": p_out,
            "pending_action": dict(self.pending_action) if self.pending_action else None,
            "pending_responders": list(self.pending_responders),
            "blocker_id": self.blocker_id,
            "block_role": self.block_role,
            "losing_player": self.losing_player,
            "exchange_pool": list(self.exchange_pool) if (self.phase == "exchange_choose" and player_id == self.turn) else [],
            "reaction_remaining": self.reaction_timer.remaining if self.reaction_timer.active else 0.0,
            "deck_count": len(self.deck),
            "log": self.log.export(),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self._client_view = state
        self.phase = str(state.get("phase", "action_select"))
        self.turn = int(state.get("turn", 0))
        self.winner = state.get("winner")
        self.pending_action = state.get("pending_action")
        self.pending_responders = [int(x) for x in state.get("pending_responders", [])]
        self.blocker_id = state.get("blocker_id")
        self.block_role = state.get("block_role")
        self.losing_player = state.get("losing_player")
        self.exchange_pool = list(state.get("exchange_pool", []))
        self.log.load(state.get("log", []))
        rem = float(state.get("reaction_remaining", 0.0))
        if rem > 0 and self.phase in ("reaction_action", "reaction_block"):
            self.reaction_timer.active = True
            self.reaction_timer.remaining = rem
        else:
            self.reaction_timer.stop()

        rebuilt: list[CoupPlayer] = []
        for pd in state.get("players", []):
            rebuilt.append(
                CoupPlayer(
                    player_id=int(pd["player_id"]),
                    name=str(pd["name"]),
                    is_bot=bool(pd.get("is_bot", False)),
                    coins=int(pd.get("coins", 0)),
                    influences=list(pd.get("influences", [])),
                )
            )
        if rebuilt:
            self.players = rebuilt

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def _on_action_btn(self, act: str) -> None:
        if act in ("coup", "assassinate", "steal"):
            self.pending_target_action = act
            self.play_sfx("click")
        else:
            self.pending_target_action = None
            self.submit_action({"type": act})

    def _on_block_idx(self, idx: int) -> None:
        roles = self._allowed_block_roles_for(self.local_player_id)
        if idx < len(roles):
            self.submit_action({"type": "react", "choice": "block", "role": roles[idx]})

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if event.type == pygame.MOUSEMOTION:
            self._hover_pos = event.pos
            self._hover_role = None

        if self.phase == "game_over" and self.is_authoritative:
            self.btn_play_again.handle_event(event, audio=audio)
            return

        my_id = self.local_player_id
        if self.phase == "action_select" and self.turn == my_id:
            for _, btn in self.action_buttons:
                if btn.handle_event(event, audio=audio):
                    return
            if self.pending_target_action and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for pid, r in self._pod_rects:
                    if pid != my_id and self.players[pid].alive and r.collidepoint(event.pos):
                        self.submit_action({"type": self.pending_target_action, "target": pid})
                        self.pending_target_action = None
                        return

        elif self.phase in ("reaction_action", "reaction_block") and my_id in self.pending_responders:
            for btn in (self.btn_pass, self.btn_challenge, self.btn_block_a, self.btn_block_b):
                if btn.handle_event(event, audio=audio):
                    return

        elif self.phase == "lose_influence" and self.losing_player == my_id:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                for cidx, r in self._my_inf_rects:
                    if r.collidepoint(event.pos):
                        self.submit_action({"type": "choose_loss", "card_index": cidx})
                        return

        elif self.phase == "exchange_choose" and self.turn == my_id:
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                need = len(self.players[my_id].alive_indices)
                for idx, r in self._exch_rects:
                    if r.collidepoint(event.pos):
                        if idx in self.exchange_selected:
                            self.exchange_selected.remove(idx)
                        else:
                            self.exchange_selected.append(idx)
                        if len(self.exchange_selected) >= need:
                            self.submit_action({"type": "exchange_keep", "indices": self.exchange_selected[:need]})
                            self.exchange_selected = []
                        return

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        if self.is_authoritative and self.phase in ("reaction_action", "reaction_block"):
            if self.reaction_timer.update(dt):
                # Timeout -> remaining responders auto-pass
                self.pending_responders.clear()
                if self.phase == "reaction_action":
                    self._execute_pending_action()
                else:
                    self.log.push(self.t("coup.log_blocked"))
                    self._advance_turn()
                self._dirty_sync = True

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None
        my_id = self.local_player_id
        table = pygame.Rect(8, 36, 624, 280)
        draw_panel(surface, table, fill=RETRO_FELT, border=COIN_GOLD, accent=DANGER_RED, shadow=False)

        # Opponents row across top
        opps = [p for p in self.players if p.player_id != my_id]
        n_op = max(1, len(opps))
        pod_w = min(148, (608 - (n_op - 1) * 6) // n_op)
        start_x = (VIRTUAL_W - (n_op * pod_w + (n_op - 1) * 6)) // 2
        self._pod_rects.clear()

        for i, op in enumerate(opps):
            px = start_x + i * (pod_w + 6)
            pod = pygame.Rect(px, 42, pod_w, 82)
            self._pod_rects.append((op.player_id, pod))
            is_turn = self.turn == op.player_id and self.phase == "action_select"
            can_tgt = self.pending_target_action is not None and op.alive
            border = LASER_GREEN if can_tgt else (COIN_GOLD if is_turn else (DANGER_RED if not op.alive else CRT_SLATE))
            draw_panel(surface, pod, fill=DEEP_CABINET, border=border, shadow=False)
            if fonts is not None:
                fonts.draw_text(surface, op.name[:10], (pod.left + 5, pod.top + 4), size="xs", color=CRISP_WHITE if op.alive else DANGER_RED, bold=True)
                draw_chip_stack(surface, pod.left + 12, pod.top + 26, op.coins, fonts=fonts)
            for ci, inf in enumerate(op.influences[:2]):
                role = inf.get("role")
                rev = bool(inf.get("revealed"))
                CardRenderer.draw_role_card(
                    surface,
                    pygame.Rect(pod.right - 60 + ci * 28, pod.top + 22, 26, 54),
                    role,
                    title=(self.t("coup.role_" + role)[:5] if role else ""),
                    accent=ROLE_COLORS.get(role or "", CRT_SLATE),
                    fonts=fonts,
                    face_up=(role is not None),
                    eliminated=rev,
                )

        # Center status / reaction / exchange / ActionLog
        center_box = pygame.Rect(14, 130, 412, 92)
        draw_panel(surface, center_box, fill=ARCADE_VOID, border=ELECTRIC_CYAN, shadow=False)
        self._exch_rects.clear()
        if self.phase == "exchange_choose" and self.turn == my_id and self.exchange_pool:
            if fonts is not None:
                fonts.draw_text(surface, self.t("coup.pick_exchange", n=len(self.players[my_id].alive_indices)), (center_box.centerx, center_box.top + 8), size="xs", color=LASER_GREEN, bold=True, align="center")
            for ei, role in enumerate(self.exchange_pool):
                er = pygame.Rect(center_box.left + 44 + ei * 84, center_box.top + 24, 62, 62)
                self._exch_rects.append((ei, er))
                CardRenderer.draw_role_card(
                    surface,
                    er,
                    role,
                    title=self.t("coup.role_" + role)[:9],
                    accent=ROLE_COLORS.get(role, COIN_GOLD),
                    fonts=fonts,
                    face_up=True,
                    selected=(ei in self.exchange_selected),
                )
        elif self.phase in ("reaction_action", "reaction_block"):
            if fonts is not None:
                msg = self.t("coup.react_block", who=self.players[self.blocker_id].name, role=self.t("coup.role_" + str(self.block_role))) if (self.phase == "reaction_block" and self.blocker_id is not None) else self.t("coup.react_action", who=self.players[self.pending_action["actor"]].name, act=self.t("coup.act_" + self.pending_action["type"]))
                fonts.draw_text(surface, msg, (center_box.centerx, center_box.top + 24), size="sm", color=COIN_GOLD, bold=True, align="center")
                self.reaction_timer.draw(surface, pygame.Rect(center_box.left + 32, center_box.top + 52, center_box.w - 64, 18), label=f"{self.reaction_timer.remaining:.1f}s", fonts=fonts)
        elif self.phase == "lose_influence" and self.losing_player == my_id:
            if fonts is not None:
                fonts.draw_text(surface, self.t("coup.pick_loss"), (center_box.centerx, center_box.centery), size="sm", color=DANGER_RED, bold=True, align="center")
        elif self.pending_target_action is not None:
            if fonts is not None:
                fonts.draw_text(surface, self.t("coup.pick_target", act=self.t("coup.act_" + self.pending_target_action)), (center_box.centerx, center_box.centery), size="sm", color=LASER_GREEN, bold=True, align="center")
        else:
            if fonts is not None:
                fonts.draw_text(surface, self.t("coup.deck_count", n=self._client_view.get("deck_count", len(self.deck)) if self._client_view else len(self.deck)), (center_box.centerx, center_box.top + 22), size="xs", color=CRISP_WHITE, align="center")
                fonts.draw_text(surface, self.t("coup.turn_who", name=self.players[self.turn].name), (center_box.centerx, center_box.top + 46), size="sm", color=COIN_GOLD, bold=True, align="center")

        self.log.draw(surface, pygame.Rect(434, 130, 190, 92), fonts, title=self.t("card.log"))

        # Local player pod at bottom
        me = self.players[my_id]
        my_pod = pygame.Rect(140, 228, 360, 84)
        my_turn = self.phase == "action_select" and self.turn == my_id
        draw_panel(surface, my_pod, fill=DEEP_CABINET, border=COIN_GOLD if my_turn else ELECTRIC_CYAN, accent=COIN_GOLD if my_turn else None, shadow=False)
        if fonts is not None:
            fonts.draw_text(surface, me.name, (my_pod.left + 10, my_pod.top + 8), size="sm", color=ELECTRIC_CYAN, bold=True)
            draw_chip_stack(surface, my_pod.left + 18, my_pod.top + 38, me.coins, fonts=fonts)
            if me.coins >= 10 and my_turn:
                fonts.draw_text(surface, self.t("coup.must_coup"), (my_pod.left + 10, my_pod.bottom - 18), size="xs", color=DANGER_RED, bold=True)

        self._my_inf_rects.clear()
        for ci, inf in enumerate(me.influences[:2]):
            ir = pygame.Rect(my_pod.right - 146 + ci * 68, my_pod.top + 6, 60, 72)
            if not inf.get("revealed"):
                self._my_inf_rects.append((ci, ir))
            role = inf.get("role")
            CardRenderer.draw_role_card(
                surface,
                ir,
                role,
                title=self.t("coup.role_" + role)[:9] if role else "",
                accent=ROLE_COLORS.get(role or "", COIN_GOLD),
                fonts=fonts,
                face_up=(role is not None),
                eliminated=bool(inf.get("revealed")),
                hovered=(self.phase == "lose_influence" and self.losing_player == my_id and not inf.get("revealed")),
            )

        # Bottom action strip
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))
        if fonts is not None:
            if self.phase == "game_over":
                if self.is_authoritative:
                    self.btn_play_again.draw(surface, fonts, label_override=self.t("common.play_again"))
            elif self.phase == "action_select" and my_turn:
                must_coup = me.coins >= 10
                for act, btn in self.action_buttons:
                    if must_coup:
                        btn.enabled = act == "coup"
                    elif act == "coup":
                        btn.enabled = me.coins >= 7
                    elif act == "assassinate":
                        btn.enabled = me.coins >= 3
                    else:
                        btn.enabled = True
                    btn.active = self.pending_target_action == act
                    btn.draw(surface, fonts, label_override=self.t(f"coup.act_{act}"))
            elif self.phase in ("reaction_action", "reaction_block") and my_id in self.pending_responders:
                self.btn_pass.draw(surface, fonts, label_override=self.t("coup.pass"))
                can_chal = self.phase == "reaction_block" or (self.pending_action and ACTION_CLAIMED_ROLE.get(self.pending_action["type"]) is not None)
                self.btn_challenge.enabled = bool(can_chal)
                self.btn_challenge.draw(surface, fonts, label_override=self.t("coup.challenge"))
                blocks = self._allowed_block_roles_for(my_id)
                if len(blocks) >= 1:
                    self.btn_block_a.enabled = True
                    self.btn_block_a.draw(surface, fonts, label_override=f"{self.t('coup.block')} ({self.t('coup.role_' + blocks[0])[:4]})")
                if len(blocks) >= 2:
                    self.btn_block_b.enabled = True
                    self.btn_block_b.draw(surface, fonts, label_override=f"{self.t('coup.block')} ({self.t('coup.role_' + blocks[1])[:4]})")
            else:
                fonts.draw_text(surface, self.t("common.wait_turn"), (320, 340), size="sm", color=ELECTRIC_CYAN, align="center")

        self.particles.draw(surface)
