"""Love Letter — 16-card royal deduction with 2-4 seats, LAN anti-cheat & smart bots."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import ActionLog, CardRenderer, draw_tooltip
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

LOVE_LETTER_COUNTS: dict[int, int] = {
    1: 5,  # Guard
    2: 2,  # Priest
    3: 2,  # Baron
    4: 2,  # Handmaid
    5: 2,  # Prince
    6: 1,  # King
    7: 1,  # Countess
    8: 1,  # Princess
}

LOVE_LETTER_ROLES: dict[int, tuple[str, RGB]] = {
    1: ("guard", ELECTRIC_CYAN),
    2: ("priest", NEON_PURPLE),
    3: ("baron", COIN_GOLD),
    4: ("handmaid", LASER_GREEN),
    5: ("prince", NEON_ORANGE),
    6: ("king", DANGER_RED),
    7: ("countess", ARCADE_MAGENTA),
    8: ("princess", ARCADE_MAGENTA),
}


def make_love_letter_deck(seed: int | None = None) -> list[int]:
    """Build and shuffle the exact 16-card Love Letter deck."""
    deck = [val for val, cnt in LOVE_LETTER_COUNTS.items() for _ in range(cnt)]
    random.Random(seed).shuffle(deck)
    return deck


def target_tokens_for_players(num_players: int) -> int:
    return {2: 4, 3: 3, 4: 2}.get(num_players, 2)


@dataclass
class LLPlayer:
    player_id: int
    name: str
    is_bot: bool
    hand: list[int] = field(default_factory=list)
    discards: list[int] = field(default_factory=list)
    alive: bool = True
    protected: bool = False
    tokens: int = 0


class LoveLetterGame(BaseGame):
    """Love Letter (2-4 players) with strict Countess/Handmaid/2P rules & LAN privacy."""

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=5)

        self.players: list[LLPlayer] = []
        self.deck: list[int] = []
        self._burn_card: int | None = None
        self.removed_face_up: list[int] = []
        self.round_num: int = 1
        self.turn: int = 0
        self.phase: str = "playing"  # "playing" | "round_over" | "match_over"
        self.target_tokens: int = 2
        self.winner: int | None = None
        self.round_winners: list[int] = []
        self._priest_peek: dict[int, dict[str, int]] = {}

        # Local UI selection state for targeting & Guard guess
        self.selected_card_idx: int | None = None
        self.selected_target: int | None = None
        self._hand_rects: list[tuple[int, pygame.Rect]] = []
        self._target_rects: list[tuple[int, pygame.Rect]] = []
        self._guess_btns: list[tuple[int, PixelButton]] = []
        for idx, g_val in enumerate(range(2, 9)):
            bx = 166 + idx * 38
            self._guess_btns.append(
                (g_val, PixelButton((bx, 186, 34, 24), str(g_val), lambda v=g_val: self._on_pick_guess(v), border=COIN_GOLD, font_size="sm"))
            )
        self.btn_self_target = PixelButton((240, 186, 160, 24), "", lambda: self._on_pick_target(self.local_player_id), border=NEON_ORANGE, font_size="xs")
        self.btn_next_round = PixelButton((235, 326, 170, 26), "", lambda: self.submit_action({"type": "next_round"}), border=LASER_GREEN, font_size="sm")
        self.btn_play_again = PixelButton((235, 326, 170, 26), "", self._on_play_again, border=LASER_GREEN, font_size="sm")

        self._hover_role: int | None = None
        self._hover_pos: tuple[int, int] = (0, 0)
        self._client_view: dict[str, Any] | None = None

        self.reset()

    def _build_players(self) -> list[LLPlayer]:
        if self.session is not None and self.session.players:
            out = []
            for p in self.session.players[:4]:
                pid = int(p["player_id"])
                out.append(LLPlayer(player_id=pid, name=str(p.get("name", f"P{pid + 1}"))[:11], is_bot=self.session.is_bot_player(pid)))
            if len(out) >= 2:
                return out
        return [
            LLPlayer(0, "YOU", False),
            LLPlayer(1, "BOT 1", True),
            LLPlayer(2, "BOT 2", True),
            LLPlayer(3, "BOT 3", True),
        ]

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.players = self._build_players()
        self.target_tokens = target_tokens_for_players(len(self.players))
        self.round_num = 1
        self.turn = 0
        self.winner = None
        self.round_winners = []
        self._client_view = None
        self.log.clear()
        self._start_round(starting_pid=0, seed=seed)

    def _start_round(self, starting_pid: int = 0, seed: int | None = None) -> None:
        s = seed if seed is not None else self._rng.randint(0, 10**9)
        self.deck = make_love_letter_deck(seed=s)
        self._burn_card = self.deck.pop()
        self.removed_face_up = []
        if len(self.players) == 2:
            self.removed_face_up = [self.deck.pop() for _ in range(3)]

        for p in self.players:
            p.hand = [self.deck.pop()]
            p.discards = []
            p.alive = True
            p.protected = False

        self._priest_peek.clear()
        self.round_winners = []
        self.selected_card_idx = None
        self.selected_target = None
        self.phase = "playing"
        self.turn = starting_pid % len(self.players)
        self._begin_turn_draw()
        self.log.push(self.t("ll.log_round", n=self.round_num))

    def _begin_turn_draw(self) -> None:
        actor = self.players[self.turn]
        actor.protected = False
        if self.deck:
            actor.hand.append(self.deck.pop())

    def _alive_players(self) -> list[LLPlayer]:
        return [p for p in self.players if p.alive]

    def _valid_targets_for(self, actor_id: int, card_val: int) -> list[int]:
        if card_val in (4, 7, 8):
            return []
        others = [p.player_id for p in self.players if p.alive and p.player_id != actor_id and not p.protected]
        if card_val == 5:  # Prince can always target self; forced self if all others protected
            return others + [actor_id]
        return others

    def _eliminate(self, pid: int, reason_key: str = "") -> None:
        p = self.players[pid]
        if not p.alive:
            return
        p.alive = False
        p.protected = False
        while p.hand:
            p.discards.append(p.hand.pop())
        self.log.push(f"{p.name}: OUT!" + (f" ({reason_key})" if reason_key else ""))
        self.play_sfx("hit")

    def _next_alive_from(self, pid: int) -> int:
        n = len(self.players)
        for off in range(1, n + 1):
            cand = (pid + off) % n
            if self.players[cand].alive:
                return cand
        return pid

    def _check_round_end(self) -> bool:
        alive = self._alive_players()
        if len(alive) == 1:
            self._award_round_winners([alive[0].player_id])
            return True
        if not self.deck:
            best_hand = max(p.hand[0] for p in alive if p.hand)
            top = [p for p in alive if p.hand and p.hand[0] == best_hand]
            if len(top) > 1:
                best_disc = max(sum(p.discards) for p in top)
                top = [p for p in top if sum(p.discards) == best_disc]
            self._award_round_winners([p.player_id for p in top])
            return True
        return False

    def _award_round_winners(self, winner_pids: list[int]) -> None:
        self.round_winners = list(winner_pids)
        for pid in winner_pids:
            self.players[pid].tokens += 1
            self.log.push(f"{self.players[pid].name} +1 TOKEN!")
        self.play_sfx("win" if self.local_player_id in winner_pids else "lose")
        self.particles.emit_burst(320, 170, [COIN_GOLD, ARCADE_MAGENTA])

        champs = [p.player_id for p in self.players if p.tokens >= self.target_tokens]
        if champs:
            self.phase = "match_over"
            self.winner = champs[0]
        else:
            self.phase = "round_over"

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if not isinstance(action, dict):
            return False, "invalid_action"
        atype = action.get("type")

        if atype == "next_round":
            if self.phase != "round_over":
                return False, "not_round_over"
            self.round_num += 1
            starter = self.round_winners[0] if self.round_winners else 0
            self._start_round(starting_pid=starter)
            self.play_sfx("deal")
            return True, ""

        if self.phase != "playing":
            return False, "round_over"
        if player_id != self.turn:
            return False, "not_your_turn"
        if atype != "play":
            return False, "unknown_action"

        actor = self.players[player_id]
        try:
            card_val = int(action.get("card", 0))
        except (TypeError, ValueError):
            return False, "invalid_card"
        if card_val not in actor.hand:
            return False, "card_not_in_hand"

        # Mandatory Countess rule: must play 7 if holding 5 or 6
        if 7 in actor.hand and (5 in actor.hand or 6 in actor.hand) and card_val != 7:
            return False, "must_play_countess"

        target = action.get("target")
        if target is not None:
            try:
                target = int(target)
            except (TypeError, ValueError):
                return False, "invalid_target"

        valid_targets = self._valid_targets_for(player_id, card_val)
        if card_val in (1, 2, 3, 6):
            if not valid_targets:
                target = None  # All opponents protected -> discard without effect
            else:
                if target not in valid_targets:
                    return False, "invalid_target"
        elif card_val == 5:
            if target not in valid_targets:
                return False, "invalid_target"
        else:
            target = None

        guess: int | None = None
        if card_val == 1 and target is not None:
            try:
                guess = int(action.get("guess", 0))
            except (TypeError, ValueError):
                return False, "invalid_guess"
            if guess < 2 or guess > 8:
                return False, "invalid_guess"

        # Execute discard of played card
        actor.hand.remove(card_val)
        actor.discards.append(card_val)
        self._priest_peek.pop(player_id, None)
        self.play_sfx("place")

        role_lbl = self.t(f"ll.role_{card_val}")
        if card_val == 8:  # Princess discarded -> immediate elimination
            self.log.push(f"{actor.name}: {role_lbl}!")
            self._eliminate(player_id, "Princess")
        elif card_val == 7:  # Countess
            self.log.push(f"{actor.name}: {role_lbl}")
        elif card_val == 4:  # Handmaid
            actor.protected = True
            self.log.push(f"{actor.name}: {role_lbl}")
        elif card_val == 1:  # Guard
            if target is None:
                self.log.push(f"{actor.name}: {role_lbl} (x)")
            else:
                t_pl = self.players[target]
                self.log.push(f"{actor.name}: {role_lbl}->{t_pl.name} [{guess}]")
                if t_pl.hand and t_pl.hand[0] == guess:
                    self._eliminate(target, "Guard")
        elif card_val == 2:  # Priest
            if target is None:
                self.log.push(f"{actor.name}: {role_lbl} (x)")
            else:
                t_pl = self.players[target]
                if t_pl.hand:
                    self._priest_peek[player_id] = {"target": target, "card": t_pl.hand[0]}
                self.log.push(f"{actor.name}: {role_lbl}->{t_pl.name}")
        elif card_val == 3:  # Baron
            if target is None:
                self.log.push(f"{actor.name}: {role_lbl} (x)")
            else:
                t_pl = self.players[target]
                my_v = actor.hand[0] if actor.hand else 0
                th_v = t_pl.hand[0] if t_pl.hand else 0
                self.log.push(f"{actor.name}: {role_lbl}->{t_pl.name}")
                if my_v > th_v:
                    self._eliminate(target, "Baron")
                elif th_v > my_v:
                    self._eliminate(player_id, "Baron")
        elif card_val == 5:  # Prince
            assert target is not None
            t_pl = self.players[target]
            self.log.push(f"{actor.name}: {role_lbl}->{t_pl.name}")
            if t_pl.hand:
                dropped = t_pl.hand.pop()
                t_pl.discards.append(dropped)
                if dropped == 8:
                    self._eliminate(target, "Princess")
                elif t_pl.alive:
                    if self.deck:
                        t_pl.hand.append(self.deck.pop())
                    elif self._burn_card is not None:
                        t_pl.hand.append(self._burn_card)
                        self._burn_card = None
        elif card_val == 6:  # King
            if target is None:
                self.log.push(f"{actor.name}: {role_lbl} (x)")
            else:
                t_pl = self.players[target]
                actor.hand, t_pl.hand = t_pl.hand, actor.hand
                self.log.push(f"{actor.name}: {role_lbl}<->{t_pl.name}")

        self.selected_card_idx = None
        self.selected_target = None

        if not self._check_round_end():
            self.turn = self._next_alive_from(player_id)
            self._begin_turn_draw()

        return True, ""

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "playing":
            return self.turn
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase != "playing" or player_id != self.turn:
            return None
        actor = self.players[player_id]
        if not actor.hand:
            return None

        # Forced Countess check
        if 7 in actor.hand and (5 in actor.hand or 6 in actor.hand):
            return {"type": "play", "card": 7}

        playable = [c for c in actor.hand if c != 8]
        card = min(playable) if playable else actor.hand[0]
        if difficulty == "hard" and len(playable) == 2:
            # Prefer Handmaid(4) or Guard(1) over sacrificing high cards
            if 4 in playable:
                card = 4
            elif 1 in playable:
                card = 1

        targets = self._valid_targets_for(player_id, card)
        target = None
        if card in (1, 2, 3, 6) and targets:
            target = self._rng.choice(targets)
        elif card == 5:
            others = [t for t in targets if t != player_id]
            target = self._rng.choice(others) if others else player_id

        action: dict[str, Any] = {"type": "play", "card": card}
        if target is not None:
            action["target"] = target
        if card == 1 and target is not None:
            # Hard bot checks Priest peek or remaining unseen card counts
            peek = self._priest_peek.get(player_id)
            if difficulty == "hard" and peek and peek["target"] == target and peek["card"] != 1:
                action["guess"] = peek["card"]
            else:
                seen = list(self.removed_face_up) + [c for p in self.players for c in p.discards] + actor.hand
                counts_left = {v: LOVE_LETTER_COUNTS[v] - seen.count(v) for v in range(2, 9)}
                best_guess = max(range(2, 9), key=lambda v: (counts_left[v], v))
                action["guess"] = best_guess if counts_left[best_guess] > 0 else self._rng.randint(2, 8)
        return action

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        reveal_all = self.phase in ("round_over", "match_over")
        p_out = []
        for p in self.players:
            can_see = (p.player_id == player_id) or reveal_all
            hand_view = list(p.hand) if can_see else ([None] * len(p.hand))
            p_out.append(
                {
                    "player_id": p.player_id,
                    "name": p.name,
                    "is_bot": p.is_bot,
                    "hand": hand_view,
                    "discards": list(p.discards),
                    "alive": p.alive,
                    "protected": p.protected,
                    "tokens": p.tokens,
                }
            )
        return {
            "phase": self.phase,
            "round_num": self.round_num,
            "turn": self.turn,
            "target_tokens": self.target_tokens,
            "winner": self.winner,
            "round_winners": list(self.round_winners),
            "deck_count": len(self.deck),
            "removed_face_up": list(self.removed_face_up),
            "players": p_out,
            "my_peek": self._priest_peek.get(player_id),
            "log": self.log.export(),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self._client_view = state
        self.phase = str(state.get("phase", "playing"))
        self.round_num = int(state.get("round_num", 1))
        self.turn = int(state.get("turn", 0))
        self.target_tokens = int(state.get("target_tokens", 2))
        self.winner = state.get("winner")
        self.round_winners = [int(x) for x in state.get("round_winners", [])]
        self.removed_face_up = [int(x) for x in state.get("removed_face_up", [])]
        self.log.load(state.get("log", []))
        peek = state.get("my_peek")
        self._priest_peek = {self.local_player_id: peek} if isinstance(peek, dict) else {}

        rebuilt: list[LLPlayer] = []
        for pd in state.get("players", []):
            rebuilt.append(
                LLPlayer(
                    player_id=int(pd["player_id"]),
                    name=str(pd["name"]),
                    is_bot=bool(pd.get("is_bot", False)),
                    hand=list(pd.get("hand", [])),
                    discards=[int(x) for x in pd.get("discards", [])],
                    alive=bool(pd.get("alive", True)),
                    protected=bool(pd.get("protected", False)),
                    tokens=int(pd.get("tokens", 0)),
                )
            )
        if rebuilt:
            self.players = rebuilt

    def is_game_over(self) -> bool:
        return self.phase == "match_over"

    def get_winner(self) -> int | None:
        return self.winner

    def _on_pick_target(self, target_pid: int) -> None:
        if self.selected_card_idx is None:
            return
        me = self.players[self.local_player_id]
        if not (0 <= self.selected_card_idx < len(me.hand)):
            return
        card_val = me.hand[self.selected_card_idx]
        if card_val == 1:
            self.selected_target = target_pid
            return
        self.submit_action({"type": "play", "card": card_val, "target": target_pid})
        self.selected_card_idx = None
        self.selected_target = None

    def _on_pick_guess(self, guess: int) -> None:
        if self.selected_card_idx is None or self.selected_target is None:
            return
        me = self.players[self.local_player_id]
        if not (0 <= self.selected_card_idx < len(me.hand)):
            return
        card_val = me.hand[self.selected_card_idx]
        self.submit_action({"type": "play", "card": card_val, "target": self.selected_target, "guess": guess})
        self.selected_card_idx = None
        self.selected_target = None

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
            for val, r in self._hand_rects:
                if val is not None and r.collidepoint(event.pos):
                    self._hover_role = val
                    break

        if self.phase == "round_over" and self.is_authoritative:
            self.btn_next_round.handle_event(event, audio=audio)
            return
        if self.phase == "match_over" and self.is_authoritative:
            self.btn_play_again.handle_event(event, audio=audio)
            return

        if self.phase != "playing" or self.turn != self.local_player_id:
            return

        me = self.players[self.local_player_id]
        # Guard guess buttons
        if self.selected_card_idx is not None and self.selected_target is not None:
            for _, btn in self._guess_btns:
                if btn.handle_event(event, audio=audio):
                    return

        # Prince self-target button
        if self.selected_card_idx is not None and 0 <= self.selected_card_idx < len(me.hand):
            if me.hand[self.selected_card_idx] == 5 and self.selected_target is None:
                if self.btn_self_target.handle_event(event, audio=audio):
                    return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            # Click own hand card
            for idx, (val, r) in enumerate(self._hand_rects):
                if val is not None and r.collidepoint(event.pos):
                    if 7 in me.hand and (5 in me.hand or 6 in me.hand) and val != 7:
                        self.play_sfx("error")
                        return
                    if val == 8:
                        self.play_sfx("error")
                        return
                    valid_t = self._valid_targets_for(self.local_player_id, val)
                    if val in (4, 7) or not valid_t:
                        self.submit_action({"type": "play", "card": val})
                        self.selected_card_idx = None
                        self.selected_target = None
                    elif val == 5 and valid_t == [self.local_player_id]:
                        self.submit_action({"type": "play", "card": val, "target": self.local_player_id})
                        self.selected_card_idx = None
                        self.selected_target = None
                    else:
                        self.selected_card_idx = idx
                        self.selected_target = None
                        self.play_sfx("click")
                    return

            # Click opponent pod as target
            if self.selected_card_idx is not None and 0 <= self.selected_card_idx < len(me.hand):
                card_val = me.hand[self.selected_card_idx]
                valid_t = self._valid_targets_for(self.local_player_id, card_val)
                for pid, r in self._target_rects:
                    if pid in valid_t and r.collidepoint(event.pos):
                        self._on_pick_target(pid)
                        return

    def update(self, dt: float) -> None:
        self.particles.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None
        my_id = self.local_player_id
        table = pygame.Rect(8, 36, 624, 280)
        draw_panel(surface, table, fill=RETRO_FELT, border=NEON_PURPLE, accent=COIN_GOLD, shadow=False)

        # Opponents row across top (1..3 opponents)
        opps = [p for p in self.players if p.player_id != my_id]
        n_opp = max(1, len(opps))
        pod_w = min(194, (608 - (n_opp - 1) * 8) // n_opp)
        start_ox = (VIRTUAL_W - (n_opp * pod_w + (n_opp - 1) * 8)) // 2
        self._target_rects.clear()

        sel_card = None
        me = self.players[my_id]
        if self.selected_card_idx is not None and 0 <= self.selected_card_idx < len(me.hand):
            sel_card = me.hand[self.selected_card_idx]
        valid_targets = self._valid_targets_for(my_id, sel_card) if sel_card is not None else []

        for i, op in enumerate(opps):
            ox = start_ox + i * (pod_w + 8)
            pod = pygame.Rect(ox, 42, pod_w, 72)
            self._target_rects.append((op.player_id, pod))
            is_turn = self.phase == "playing" and self.turn == op.player_id
            is_targetable = op.player_id in valid_targets and self.selected_target is None
            border = LASER_GREEN if is_targetable else (COIN_GOLD if is_turn else (DANGER_RED if not op.alive else CRT_SLATE))
            draw_panel(surface, pod, fill=DEEP_CABINET, border=border, shadow=False)

            if fonts is not None:
                fonts.draw_text(surface, op.name, (pod.left + 6, pod.top + 5), size="xs", color=CRISP_WHITE if op.alive else DANGER_RED, bold=True)
                stars = "★" * op.tokens + "·" * max(0, self.target_tokens - op.tokens)
                fonts.draw_text(surface, stars, (pod.right - 6, pod.top + 5), size="xs", color=COIN_GOLD, align="topright")
                if not op.alive:
                    fonts.draw_text(surface, "OUT", (pod.left + 6, pod.top + 20), size="xs", color=DANGER_RED, bold=True)
                elif op.protected:
                    fonts.draw_text(surface, self.t("ll.shield"), (pod.left + 6, pod.top + 20), size="xs", color=LASER_GREEN, bold=True)
                disc_str = " ".join(str(x) for x in op.discards[-5:])
                fonts.draw_text(surface, f"D:[{disc_str}]", (pod.left + 6, pod.bottom - 14), size="xs", color=dim_color(CRISP_WHITE, 0.75))

            for hi, hv in enumerate(op.hand[:2]):
                role_id = LOVE_LETTER_ROLES[hv][0] if hv in LOVE_LETTER_ROLES else None
                accent = LOVE_LETTER_ROLES[hv][1] if hv in LOVE_LETTER_ROLES else CRT_SLATE
                CardRenderer.draw_role_card(
                    surface,
                    pygame.Rect(pod.right - 34 - hi * 24, pod.top + 20, 26, 36),
                    role_id,
                    badge_text=str(hv) if hv else "",
                    accent=accent,
                    fonts=fonts,
                    face_up=(hv is not None),
                )

        # Middle row: Deck / 2P Removed / Center Selection / Log
        deck_cnt = self._client_view.get("deck_count", len(self.deck)) if self._client_view else len(self.deck)
        CardRenderer.draw_role_card(surface, pygame.Rect(18, 126, 36, 50), None, fonts=fonts, face_up=False)
        if fonts is not None:
            fonts.draw_text(surface, f"{self.t('ll.deck')}: {deck_cnt}", (16, 180), size="xs", color=CRISP_WHITE)
            fonts.draw_text(surface, f"R{self.round_num} • T{self.target_tokens}", (16, 194), size="xs", color=COIN_GOLD)

        if self.removed_face_up:
            if fonts is not None:
                fonts.draw_text(surface, self.t("ll.removed_2p"), (64, 124), size="xs", color=dim_color(CRISP_WHITE, 0.7))
            for ri, rv in enumerate(self.removed_face_up[:3]):
                role_id, accent = LOVE_LETTER_ROLES[rv]
                CardRenderer.draw_role_card(
                    surface,
                    pygame.Rect(64 + ri * 28, 138, 26, 38),
                    role_id,
                    badge_text=str(rv),
                    accent=accent,
                    fonts=fonts,
                    face_up=True,
                )

        # Center box: Target/Guess prompt or Priest peek
        mid_box = pygame.Rect(156, 122, 282, 96)
        draw_panel(surface, mid_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        if fonts is not None:
            peek = self._priest_peek.get(my_id)
            if self.selected_card_idx is not None and self.selected_target is not None and sel_card == 1:
                t_name = self.players[self.selected_target].name
                fonts.draw_text(surface, self.t("ll.pick_guess", name=t_name), (mid_box.centerx, mid_box.top + 18), size="sm", color=COIN_GOLD, bold=True, align="center")
                for _, btn in self._guess_btns:
                    btn.draw(surface, fonts)
            elif self.selected_card_idx is not None and sel_card is not None:
                fonts.draw_text(surface, self.t("ll.pick_target"), (mid_box.centerx, mid_box.top + 22), size="sm", color=LASER_GREEN, bold=True, align="center")
                if sel_card == 5:
                    self.btn_self_target.draw(surface, fonts, label_override=self.t("ll.target_self"))
            elif peek is not None:
                t_name = self.players[int(peek["target"])].name
                pv = int(peek["card"])
                fonts.draw_text(surface, self.t("ll.peek_info", name=t_name, card=f"{pv} {self.t('ll.role_' + str(pv))}"), (mid_box.centerx, mid_box.centery), size="xs", color=NEON_PURPLE, bold=True, align="center")
            else:
                fonts.draw_text(surface, self.t("ll.hint_main"), (mid_box.centerx, mid_box.centery), size="xs", color=dim_color(CRISP_WHITE, 0.8), align="center")

        self.log.draw(surface, pygame.Rect(444, 122, 180, 96), fonts, title=self.t("card.log"))

        # Local player pod at bottom
        my_pod = pygame.Rect(140, 224, 360, 88)
        my_turn = self.phase == "playing" and self.turn == my_id
        draw_panel(surface, my_pod, fill=DEEP_CABINET, border=COIN_GOLD if my_turn else ELECTRIC_CYAN, accent=COIN_GOLD if my_turn else None, shadow=False)
        if fonts is not None:
            stars = "★" * me.tokens + "·" * max(0, self.target_tokens - me.tokens)
            fonts.draw_text(surface, f"{me.name}  {stars}", (my_pod.left + 10, my_pod.top + 8), size="sm", color=ELECTRIC_CYAN, bold=True)
            if not me.alive:
                fonts.draw_text(surface, "OUT", (my_pod.left + 10, my_pod.top + 28), size="sm", color=DANGER_RED, bold=True)
            elif me.protected:
                fonts.draw_text(surface, self.t("ll.shield"), (my_pod.left + 10, my_pod.top + 28), size="xs", color=LASER_GREEN, bold=True)
            disc_str = " ".join(str(x) for x in me.discards)
            fonts.draw_text(surface, f"{self.t('ll.discarded')}: [{disc_str}]", (my_pod.left + 10, my_pod.bottom - 16), size="xs", color=CRISP_WHITE)

        self._hand_rects.clear()
        for idx, cv in enumerate(me.hand[:2]):
            hr = pygame.Rect(my_pod.right - 134 + idx * 64, my_pod.top + 8, 56, 74)
            self._hand_rects.append((cv, hr))
            if cv in LOVE_LETTER_ROLES:
                role_id, accent = LOVE_LETTER_ROLES[cv]
                CardRenderer.draw_role_card(
                    surface,
                    hr,
                    role_id,
                    title=self.t(f"ll.role_{cv}")[:8],
                    badge_text=str(cv),
                    accent=accent,
                    fonts=fonts,
                    face_up=True,
                    selected=(idx == self.selected_card_idx),
                    hovered=(cv == self._hover_role),
                )

        if fonts is not None and self._hover_role in LOVE_LETTER_ROLES:
            draw_tooltip(surface, self._hover_pos, f"{self._hover_role} • {self.t('ll.role_' + str(self._hover_role))}", self.t(f"ll.desc_{self._hover_role}"), fonts, accent=LOVE_LETTER_ROLES[self._hover_role][1])

        # Bottom control bar
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))
        if fonts is not None:
            if self.phase == "round_over":
                if self.is_authoritative:
                    self.btn_next_round.draw(surface, fonts, label_override=self.t("hf.next_round"))
                else:
                    fonts.draw_text(surface, self.t("bj.wait_host_next"), (320, 340), size="sm", color=COIN_GOLD, align="center")
            elif self.phase == "match_over":
                if self.is_authoritative:
                    self.btn_play_again.draw(surface, fonts, label_override=self.t("common.play_again"))
            elif my_turn:
                fonts.draw_text(surface, self.t("ll.your_turn_hint"), (320, 340), size="sm", color=LASER_GREEN, bold=True, align="center")
            else:
                fonts.draw_text(surface, self.t("common.wait_turn"), (320, 340), size="sm", color=ELECTRIC_CYAN, align="center")

        self.particles.draw(surface)
