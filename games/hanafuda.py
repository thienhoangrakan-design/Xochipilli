"""Hanafuda (Koi-Koi) — 48 Japanese flower cards, 12 Yaku sets, Koi-Koi multiplier & 2P LAN."""

from __future__ import annotations

import random
from collections import Counter
from typing import Any, Sequence

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import (
    HANAFUDA_BY_ID,
    ActionLog,
    CardRenderer,
    draw_tooltip,
    hanafuda_month_label,
    make_hanafuda_deck,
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
    RETRO_FELT,
    dim_color,
)
from core.pixel_art import ParticleSystem, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton


def evaluate_yaku(card_ids: Sequence[int]) -> list[tuple[str, int]]:
    """Evaluate all achieved Koi-Koi Yaku sets from a player's captured card IDs."""
    cards = [HANAFUDA_BY_ID[cid] for cid in card_ids if cid in HANAFUDA_BY_ID]
    subtypes = {c.subtype for c in cards}
    cats = Counter(c.category for c in cards)
    subs = Counter(c.subtype for c in cards)

    yakus: list[tuple[str, int]] = []

    # Bright Yaku (mutually exclusive highest)
    brights = [c for c in cards if c.category == "bright"]
    has_rain = "rain_man" in subtypes
    nb = len(brights)
    if nb == 5:
        yakus.append(("goko", 10))
    elif nb == 4:
        yakus.append(("ame_shiko", 7) if has_rain else ("shiko", 8))
    elif nb == 3 and not has_rain:
        yakus.append(("sanko", 5))

    # Special combo Yakus
    if {"boar", "deer", "butterfly"}.issubset(subtypes):
        yakus.append(("inoshikacho", 5))
    if subs["poetry_red"] >= 3:
        yakus.append(("akatan", 5))
    if subs["blue_ribbon"] >= 3:
        yakus.append(("aotan", 5))
    if "moon" in subtypes and "sake_cup" in subtypes:
        yakus.append(("tsukimi_zake", 5))
    if "curtain" in subtypes and "sake_cup" in subtypes:
        yakus.append(("hanami_zake", 5))

    # Count Yakus
    if cats["animal"] >= 5:
        yakus.append(("tane", 1 + (cats["animal"] - 5)))
    if cats["ribbon"] >= 5:
        yakus.append(("tanzaku", 1 + (cats["ribbon"] - 5)))
    if cats["chaff"] >= 10:
        yakus.append(("kasu", 1 + (cats["chaff"] - 10)))

    return yakus


def _yaku_progress_hints(card_ids: Sequence[int]) -> list[tuple[str, int, int]]:
    """Return notable near-complete Yakus [(key, cur, target)] for beginner guidance."""
    cards = [HANAFUDA_BY_ID[cid] for cid in card_ids if cid in HANAFUDA_BY_ID]
    subs = Counter(c.subtype for c in cards)
    cats = Counter(c.category for c in cards)
    hints: list[tuple[str, int, int]] = []

    ino = sum(1 for k in ("boar", "deer", "butterfly") if subs[k] > 0)
    if 1 <= ino < 3:
        hints.append(("inoshikacho", ino, 3))
    if 1 <= subs["poetry_red"] < 3:
        hints.append(("akatan", subs["poetry_red"], 3))
    if 1 <= subs["blue_ribbon"] < 3:
        hints.append(("aotan", subs["blue_ribbon"], 3))
    if 1 <= cats["bright"] < 3:
        hints.append(("sanko", cats["bright"], 3))
    if 2 <= cats["animal"] < 5:
        hints.append(("tane", cats["animal"], 5))
    if 2 <= cats["ribbon"] < 5:
        hints.append(("tanzaku", cats["ribbon"], 5))
    if 5 <= cats["chaff"] < 10:
        hints.append(("kasu", cats["chaff"], 10))
    return hints[:3]


class HanafudaGame(BaseGame):
    """2-Player Hanafuda (Koi-Koi) with 48 procedural cards, Yaku hints & Smart AI."""

    DEFAULT_ROUNDS = 3

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=4)

        self.max_rounds: int = self.DEFAULT_ROUNDS
        self.round_num: int = 1
        self.dealer: int = 0
        self.turn: int = 0
        self.scores: list[int] = [0, 0]
        self.phase: str = "play_hand"  # "play_hand" | "choose_field_hand" | "choose_field_draw" | "koi_decision" | "round_over" | "match_over"
        self.winner: int | None = None

        self.hands: list[list[int]] = [[], []]
        self.field: list[int] = []
        self.draw_pile: list[int] = []
        self.captured: list[list[int]] = [[], []]
        self.koi_called: list[bool] = [False, False]
        self.last_yaku_total: list[int] = [0, 0]

        self.pending_card: int | None = None
        self.pending_matches: list[int] = []
        self.round_summary: str = ""

        # Hover & hit rects
        self._hand_rects: list[tuple[int, pygame.Rect]] = []
        self._field_rects: list[tuple[int, pygame.Rect]] = []
        self._hover_card_id: int | None = None
        self._hover_pos: tuple[int, int] = (0, 0)
        self._client_view: dict[str, Any] | None = None

        self.btn_shobu = PixelButton((170, 326, 144, 26), "", lambda: self.submit_action({"type": "koi_choice", "choice": "shobu"}), border=COIN_GOLD, font_size="sm")
        self.btn_koi = PixelButton((326, 326, 144, 26), "", lambda: self.submit_action({"type": "koi_choice", "choice": "koi"}), border=ARCADE_MAGENTA, font_size="sm")
        self.btn_next_round = PixelButton((235, 326, 170, 26), "", lambda: self.submit_action({"type": "next_round"}), border=LASER_GREEN, font_size="sm")
        self.btn_play_again = PixelButton((235, 326, 170, 26), "", self._on_play_again, border=LASER_GREEN, font_size="sm")

        self.reset()

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.round_num = 1
        self.dealer = 0
        self.scores = [0, 0]
        self.winner = None
        self._client_view = None
        self.log.clear()
        self._deal_round(seed=seed)

    def _has_four_of_month(self, cards: Sequence[int]) -> bool:
        counts = Counter(HANAFUDA_BY_ID[cid].month for cid in cards)
        return any(v >= 4 for v in counts.values())

    def _deal_round(self, seed: int | None = None) -> None:
        attempt = 0
        while True:
            s = (seed + attempt) if seed is not None else self._rng.randint(0, 10**9)
            deck = make_hanafuda_deck(seed=s)
            h0 = deck[:8]
            h1 = deck[8:16]
            fld = deck[16:24]
            if not (self._has_four_of_month(fld) or self._has_four_of_month(h0) or self._has_four_of_month(h1)):
                break
            attempt += 1
            if attempt > 20:
                break

        self.hands = [sorted(h0), sorted(h1)]
        self.field = fld
        self.draw_pile = deck[24:]
        self.captured = [[], []]
        self.koi_called = [False, False]
        self.last_yaku_total = [0, 0]
        self.pending_card = None
        self.pending_matches = []
        self.round_summary = ""
        self.turn = self.dealer
        self.phase = "play_hand"
        self.log.push(self.t("hf.log_round", cur=self.round_num, total=self.max_rounds))

    def _field_matches(self, card_id: int) -> list[int]:
        m = HANAFUDA_BY_ID[card_id].month
        return [fid for fid in self.field if HANAFUDA_BY_ID[fid].month == m]

    def _resolve_card_on_field(self, pid: int, card_id: int, step: str) -> bool:
        """Apply card against field; return True if resolved immediately, False if choice needed."""
        matches = self._field_matches(card_id)
        if len(matches) == 0:
            self.field.append(card_id)
            return True
        if len(matches) == 1:
            self.field.remove(matches[0])
            self.captured[pid].extend([card_id, matches[0]])
            self.play_sfx("capture")
            return True
        if len(matches) >= 3:
            for fid in matches:
                self.field.remove(fid)
            self.captured[pid].extend([card_id] + matches)
            self.play_sfx("capture")
            return True

        # Exactly 2 matches -> player chooses which one to capture
        self.pending_card = card_id
        self.pending_matches = matches
        self.phase = "choose_field_hand" if step == "hand" else "choose_field_draw"
        return False

    def _do_draw_step(self, pid: int) -> None:
        if not self.draw_pile:
            self._after_draw_step(pid)
            return
        drawn = self.draw_pile.pop()
        self.play_sfx("deal")
        if self._resolve_card_on_field(pid, drawn, step="draw"):
            self._after_draw_step(pid)

    def _after_draw_step(self, pid: int) -> None:
        yakus = evaluate_yaku(self.captured[pid])
        total = sum(pts for _, pts in yakus)
        if total > self.last_yaku_total[pid]:
            if len(self.hands[pid]) == 0:
                self._score_shobu(pid, yakus)
                return
            self.last_yaku_total[pid] = total
            self.phase = "koi_decision"
            self.play_sfx("bell")
            self.log.push(f"P{pid + 1}: YAKU ({total} pt)!")
            return

        if not self.hands[0] and not self.hands[1]:
            self._end_round_draw()
            return

        self.turn = 1 - pid
        self.phase = "play_hand"

    def _score_shobu(self, pid: int, yakus: list[tuple[str, int]]) -> None:
        base = sum(pts for _, pts in yakus)
        mult = 1
        if base >= 7:
            mult *= 2
        if self.koi_called[1 - pid]:
            mult *= 2
        pts = base * mult
        self.scores[pid] += pts
        self.dealer = pid
        self.round_summary = f"P{pid + 1} +{pts}"
        self.log.push(f"P{pid + 1} SHOBU +{pts}!")
        self.play_sfx("win" if pid == self.local_player_id else "lose")
        self.particles.emit_burst(320, 180, [COIN_GOLD, ARCADE_MAGENTA])
        self._finish_round_transition()

    def _end_round_draw(self) -> None:
        self.round_summary = self.t("common.draw")
        self.log.push(self.t("common.draw"))
        self.play_sfx("draw")
        self._finish_round_transition()

    def _finish_round_transition(self) -> None:
        if self.round_num >= self.max_rounds:
            self.phase = "match_over"
            if self.scores[0] > self.scores[1]:
                self.winner = 0
            elif self.scores[1] > self.scores[0]:
                self.winner = 1
            else:
                self.winner = None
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
            self._deal_round()
            self.play_sfx("deal")
            return True, ""

        if self.phase in ("round_over", "match_over"):
            return False, "round_over"
        if player_id != self.turn:
            return False, "not_your_turn"

        if atype == "play_card":
            if self.phase != "play_hand":
                return False, "wrong_phase"
            try:
                cid = int(action.get("card_id", -1))
            except (TypeError, ValueError):
                return False, "invalid_card"
            if cid not in self.hands[player_id]:
                return False, "card_not_in_hand"
            self.hands[player_id].remove(cid)
            self.play_sfx("place")
            if self._resolve_card_on_field(player_id, cid, step="hand"):
                self._do_draw_step(player_id)
            return True, ""

        if atype == "choose_field":
            if self.phase not in ("choose_field_hand", "choose_field_draw"):
                return False, "wrong_phase"
            try:
                fid = int(action.get("field_card_id", -1))
            except (TypeError, ValueError):
                return False, "invalid_card"
            if fid not in self.pending_matches or self.pending_card is None:
                return False, "invalid_match"
            self.field.remove(fid)
            self.captured[player_id].extend([self.pending_card, fid])
            was_hand = self.phase == "choose_field_hand"
            self.pending_card = None
            self.pending_matches = []
            self.play_sfx("capture")
            if was_hand:
                self._do_draw_step(player_id)
            else:
                self._after_draw_step(player_id)
            return True, ""

        if atype == "koi_choice":
            if self.phase != "koi_decision":
                return False, "wrong_phase"
            choice = action.get("choice")
            if choice == "shobu":
                yakus = evaluate_yaku(self.captured[player_id])
                self._score_shobu(player_id, yakus)
                return True, ""
            if choice == "koi":
                self.koi_called[player_id] = True
                self.log.push(f"P{player_id + 1}: KOI-KOI!")
                self.play_sfx("bluff")
                if not self.hands[0] and not self.hands[1]:
                    self._end_round_draw()
                else:
                    self.turn = 1 - player_id
                    self.phase = "play_hand"
                return True, ""
            return False, "invalid_choice"

        return False, "unknown_action"

    def get_bot_turn_player(self) -> int | None:
        if self.phase in ("play_hand", "choose_field_hand", "choose_field_draw", "koi_decision"):
            return self.turn
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if player_id != self.turn:
            return None
        cat_val = {"bright": 20, "animal": 10, "ribbon": 6, "chaff": 2}

        if self.phase in ("choose_field_hand", "choose_field_draw"):
            if not self.pending_matches:
                return None
            best = max(self.pending_matches, key=lambda fid: cat_val[HANAFUDA_BY_ID[fid].category])
            return {"type": "choose_field", "field_card_id": best}

        if self.phase == "koi_decision":
            if difficulty == "easy":
                return {"type": "koi_choice", "choice": "shobu"}
            opp_near = _yaku_progress_hints(self.captured[1 - player_id])
            cur_pts = sum(p for _, p in evaluate_yaku(self.captured[player_id]))
            risky = any(cur >= tgt - 1 for _, cur, tgt in opp_near)
            if len(self.hands[player_id]) >= 3 and cur_pts < 7 and not risky and not self.koi_called[player_id]:
                return {"type": "koi_choice", "choice": "koi"}
            return {"type": "koi_choice", "choice": "shobu"}

        if self.phase == "play_hand":
            hand = self.hands[player_id]
            if not hand:
                return None
            if difficulty == "easy":
                best_cid = max(hand, key=lambda cid: (len(self._field_matches(cid)) > 0, cat_val[HANAFUDA_BY_ID[cid].category]))
                return {"type": "play_card", "card_id": best_cid}

            # Hard bot: simulate immediate Yaku gain + captured value + avoid dropping high-value cards
            best_score = -999
            best_cid = hand[0]
            for cid in hand:
                matches = self._field_matches(cid)
                sc = 0
                if matches:
                    gain = matches if len(matches) >= 3 else [max(matches, key=lambda fid: cat_val[HANAFUDA_BY_ID[fid].category])]
                    sim_cap = self.captured[player_id] + [cid] + gain
                    sc += 50 * (sum(p for _, p in evaluate_yaku(sim_cap)) - self.last_yaku_total[player_id])
                    sc += sum(cat_val[HANAFUDA_BY_ID[x].category] for x in ([cid] + gain))
                    # Bonus for blocking opponent near-complete yakus
                    if any(HANAFUDA_BY_ID[x].category == "bright" for x in gain):
                        sc += 12
                else:
                    sc -= cat_val[HANAFUDA_BY_ID[cid].category]
                if sc > best_score:
                    best_score = sc
                    best_cid = cid
            return {"type": "play_card", "card_id": best_cid}

        return None

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        hands_view = []
        for pid in (0, 1):
            if pid == player_id or self.phase in ("round_over", "match_over"):
                hands_view.append(list(self.hands[pid]))
            else:
                hands_view.append([None for _ in self.hands[pid]])

        return {
            "round_num": self.round_num,
            "max_rounds": self.max_rounds,
            "dealer": self.dealer,
            "turn": self.turn,
            "scores": list(self.scores),
            "phase": self.phase,
            "winner": self.winner,
            "hands": hands_view,
            "field": list(self.field),
            "draw_pile_count": len(self.draw_pile),
            "captured": [list(self.captured[0]), list(self.captured[1])],
            "koi_called": list(self.koi_called),
            "last_yaku_total": list(self.last_yaku_total),
            "pending_card": self.pending_card,
            "pending_matches": list(self.pending_matches),
            "round_summary": self.round_summary,
            "log": self.log.export(),
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self._client_view = state
        self.round_num = int(state.get("round_num", 1))
        self.max_rounds = int(state.get("max_rounds", self.DEFAULT_ROUNDS))
        self.dealer = int(state.get("dealer", 0))
        self.turn = int(state.get("turn", 0))
        self.scores = [int(x) for x in state.get("scores", [0, 0])]
        self.phase = str(state.get("phase", "play_hand"))
        self.winner = state.get("winner")
        self.hands = [list(h) for h in state.get("hands", [[], []])]
        self.field = [int(x) for x in state.get("field", [])]
        self.captured = [list(c) for c in state.get("captured", [[], []])]
        self.koi_called = [bool(x) for x in state.get("koi_called", [False, False])]
        self.last_yaku_total = [int(x) for x in state.get("last_yaku_total", [0, 0])]
        self.pending_card = state.get("pending_card")
        self.pending_matches = [int(x) for x in state.get("pending_matches", [])]
        self.round_summary = str(state.get("round_summary", ""))
        self.log.load(state.get("log", []))

    def is_game_over(self) -> bool:
        return self.phase == "match_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.phase == "match_over" and self.scores[0] > self.scores[1]:
            return (self.scores[0], f"{self.scores[0]}-{self.scores[1]}")
        return None

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if event.type == pygame.MOUSEMOTION:
            self._hover_pos = event.pos
            self._hover_card_id = None
            for cid, r in self._hand_rects + self._field_rects:
                if cid is not None and r.collidepoint(event.pos):
                    self._hover_card_id = cid
                    break

        my_id = self.local_player_id
        if self.phase == "koi_decision" and self.turn == my_id:
            if self.btn_shobu.handle_event(event, audio=audio):
                return
            if self.btn_koi.handle_event(event, audio=audio):
                return
        elif self.phase == "round_over" and self.is_authoritative:
            if self.btn_next_round.handle_event(event, audio=audio):
                return
        elif self.phase == "match_over" and self.is_authoritative:
            if self.btn_play_again.handle_event(event, audio=audio):
                return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.turn == my_id:
            if self.phase == "play_hand":
                for cid, r in self._hand_rects:
                    if cid is not None and r.collidepoint(event.pos):
                        self.submit_action({"type": "play_card", "card_id": cid})
                        return
            elif self.phase in ("choose_field_hand", "choose_field_draw"):
                for fid, r in self._field_rects:
                    if fid in self.pending_matches and r.collidepoint(event.pos):
                        self.submit_action({"type": "choose_field", "field_card_id": fid})
                        return

    def update(self, dt: float) -> None:
        self.particles.update(dt)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None
        lang = self.app.i18n.lang if self.app else "vi"
        my_id = self.local_player_id
        opp_id = 1 - my_id

        table = pygame.Rect(8, 36, 624, 280)
        draw_panel(surface, table, fill=RETRO_FELT, border=COIN_GOLD, accent=ARCADE_MAGENTA, shadow=False)

        # Top opponent bar
        if fonts is not None:
            fonts.draw_text(
                surface,
                self.t("hf.round_score", r=self.round_num, max_r=self.max_rounds, me=self.scores[my_id], opp=self.scores[opp_id]),
                (16, 42),
                size="xs",
                color=COIN_GOLD,
                bold=True,
            )
            if self.koi_called[my_id] or self.koi_called[opp_id]:
                fonts.draw_text(surface, "KOI-KOI x2!", (260, 42), size="xs", color=ARCADE_MAGENTA, bold=True)

        for idx, cid in enumerate(self.hands[opp_id][:8]):
            CardRenderer.draw_hanafuda_card(surface, pygame.Rect(390 + idx * 24, 40, 20, 30), cid, fonts=fonts, face_up=(cid is not None))

        # Left column: Draw pile + Yaku tracker
        draw_cnt = self._client_view.get("draw_pile_count", len(self.draw_pile)) if self._client_view else len(self.draw_pile)
        if draw_cnt > 0:
            CardRenderer.draw_hanafuda_card(surface, pygame.Rect(20, 86, 36, 52), None, fonts=fonts, face_up=False)
        if fonts is not None:
            fonts.draw_text(surface, f"{self.t('hf.deck')}: {draw_cnt}", (16, 144), size="xs", color=CRISP_WHITE)

        yaku_box = pygame.Rect(14, 162, 118, 86)
        draw_panel(surface, yaku_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        if fonts is not None:
            fonts.draw_text(surface, self.t("hf.yaku_box"), (yaku_box.left + 5, yaku_box.top + 4), size="xs", color=COIN_GOLD, bold=True)
            my_yakus = evaluate_yaku(self.captured[my_id])
            yy = yaku_box.top + 17
            for yk, pts in my_yakus[:3]:
                fonts.draw_text(surface, f"{self.t('hf.yk_' + yk)} ({pts})", (yaku_box.left + 5, yy), size="xs", color=LASER_GREEN, bold=True)
                yy += 12
            if len(my_yakus) < 3:
                for hk, cur, tgt in _yaku_progress_hints(self.captured[my_id])[: 3 - len(my_yakus)]:
                    fonts.draw_text(surface, f"{self.t('hf.yk_' + hk)} {cur}/{tgt}", (yaku_box.left + 5, yy), size="xs", color=dim_color(ELECTRIC_CYAN, 0.85))
                    yy += 12

        # Center Field cards (up to 12)
        hovered_month = HANAFUDA_BY_ID[self._hover_card_id].month if (self._hover_card_id in HANAFUDA_BY_ID and any(self._hover_card_id == c for c in self.hands[my_id])) else None
        self._field_rects.clear()
        for idx, fid in enumerate(self.field[:12]):
            col = idx % 6
            row = idx // 6
            fx = 142 + col * 48
            fy = 84 + row * 64
            fr = pygame.Rect(fx, fy, 40, 56)
            self._field_rects.append((fid, fr))
            hi = None
            if self.phase in ("choose_field_hand", "choose_field_draw") and fid in self.pending_matches:
                hi = COIN_GOLD
            elif hovered_month is not None and HANAFUDA_BY_ID[fid].month == hovered_month:
                hi = LASER_GREEN
            CardRenderer.draw_hanafuda_card(surface, fr, fid, fonts=fonts, face_up=True, highlight=hi)

        # Pending card indicator if choosing between 2 field matches
        if self.phase in ("choose_field_hand", "choose_field_draw") and self.pending_card is not None:
            CardRenderer.draw_hanafuda_card(surface, pygame.Rect(68, 86, 36, 52), self.pending_card, fonts=fonts, face_up=True, highlight=COIN_GOLD)

        # Right column: Captured summary + Action Log
        cap_box = pygame.Rect(442, 78, 182, 76)
        draw_panel(surface, cap_box, fill=DEEP_CABINET, border=CRT_SLATE, shadow=False)
        if fonts is not None:
            my_c = Counter(HANAFUDA_BY_ID[x].category for x in self.captured[my_id])
            op_c = Counter(HANAFUDA_BY_ID[x].category for x in self.captured[opp_id])
            fonts.draw_text(surface, self.t("hf.cap_you"), (cap_box.left + 6, cap_box.top + 5), size="xs", color=ELECTRIC_CYAN, bold=True)
            fonts.draw_text(surface, f"B:{my_c['bright']} A:{my_c['animal']} R:{my_c['ribbon']} C:{my_c['chaff']}", (cap_box.left + 6, cap_box.top + 18), size="xs", color=CRISP_WHITE)
            fonts.draw_text(surface, self.t("hf.cap_opp"), (cap_box.left + 6, cap_box.top + 38), size="xs", color=ARCADE_MAGENTA, bold=True)
            fonts.draw_text(surface, f"B:{op_c['bright']} A:{op_c['animal']} R:{op_c['ribbon']} C:{op_c['chaff']}", (cap_box.left + 6, cap_box.top + 51), size="xs", color=CRISP_WHITE)

        self.log.draw(surface, pygame.Rect(442, 160, 182, 66), fonts, title=self.t("card.log"))

        # Local player's hand at bottom (up to 8 cards)
        self._hand_rects.clear()
        my_hand = self.hands[my_id]
        n_h = len(my_hand)
        start_hx = (VIRTUAL_W - (n_h * 46 - 6)) // 2 if n_h > 0 else 320
        for idx, cid in enumerate(my_hand):
            hr = pygame.Rect(start_hx + idx * 46, 248, 40, 58)
            self._hand_rects.append((cid, hr))
            can_match = cid is not None and len(self._field_matches(cid)) > 0
            is_hov = cid is not None and cid == self._hover_card_id
            CardRenderer.draw_hanafuda_card(
                surface,
                hr,
                cid,
                fonts=fonts,
                face_up=(cid is not None),
                highlight=LASER_GREEN if (can_match and self.turn == my_id and self.phase == "play_hand") else None,
                selected=is_hov,
            )

        # Hover tooltip for beginner readability
        if fonts is not None and self._hover_card_id in HANAFUDA_BY_ID:
            hc = HANAFUDA_BY_ID[self._hover_card_id]
            title = hanafuda_month_label(hc.month, lang)
            cat_lbl = self.t(f"hf.cat_{hc.category}")
            cname = hc.name_vi if lang == "vi" else hc.name_en
            draw_tooltip(surface, self._hover_pos, title, f"{cname} ({cat_lbl})", fonts, accent=COIN_GOLD)

        # Bottom control strip
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))
        if fonts is not None:
            if self.phase == "koi_decision" and self.turn == my_id:
                self.btn_shobu.draw(surface, fonts, label_override=self.t("hf.shobu"))
                self.btn_koi.draw(surface, fonts, label_override=self.t("hf.koi"))
            elif self.phase == "round_over":
                if self.is_authoritative:
                    self.btn_next_round.draw(surface, fonts, label_override=self.t("hf.next_round"))
                else:
                    fonts.draw_text(surface, self.round_summary or self.t("bj.wait_host_next"), (320, 340), size="sm", color=COIN_GOLD, align="center")
            elif self.phase == "match_over":
                if self.is_authoritative:
                    self.btn_play_again.draw(surface, fonts, label_override=self.t("common.play_again"))
            elif self.turn != my_id:
                fonts.draw_text(surface, self.t("common.wait_turn"), (320, 340), size="sm", color=ELECTRIC_CYAN, align="center")
            elif self.phase in ("choose_field_hand", "choose_field_draw"):
                fonts.draw_text(surface, self.t("hf.pick_match"), (320, 340), size="sm", color=COIN_GOLD, bold=True, align="center")
            else:
                fonts.draw_text(surface, self.t("hf.pick_hand"), (320, 340), size="sm", color=LASER_GREEN, align="center")

        self.particles.draw(surface)
