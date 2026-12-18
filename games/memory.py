"""Memory / Concentration (4x4) with procedural icons, flip anims, AI & LAN anti-cheat."""

from __future__ import annotations

import math
import random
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
    LASER_GREEN,
    NEON_ORANGE,
    PARCHMENT,
    dim_color,
)
from core.pixel_art import (
    MEMORY_CARD_BACK_MATRIX,
    MEMORY_ICONS,
    ParticleSystem,
    compile_matrix,
    draw_panel,
    make_arcade_grid_bg,
)
from ui.widgets import PixelButton


ICON_NAMES: tuple[str, ...] = (
    "crown",
    "dice",
    "heart",
    "bolt",
    "sword",
    "shield",
    "gem",
    "star",
)


class MemoryGame(BaseGame):
    """4x4 Aztec Memory card game with authoritative Host state filtering."""

    GRID_X = 48
    GRID_Y = 50
    CARD_W = 64
    CARD_H = 66
    GAP_X = 10
    GAP_Y = 8
    RESOLVE_DELAY = 0.85

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()

        self._card_back = compile_matrix(MEMORY_CARD_BACK_MATRIX, scale=3) if app is not None else None
        self._icon_sprites: dict[str, pygame.Surface] = (
            {name: compile_matrix(MEMORY_ICONS[name], scale=3) for name in ICON_NAMES}
            if app is not None
            else {}
        )

        # Authoritative secret deck (16 entries). On LAN client, stays [None]*16.
        self._deck: list[str | None] = [None] * 16
        # Public visible card faces (None when face-down, icon name when revealed/matched)
        self.visible_cards: list[str | None] = [None] * 16
        self.matched: list[bool] = [False] * 16
        self.revealed: list[int] = []
        self.turn: int = 0
        self.scores: list[int] = [0, 0]
        self.phase: str = "picking"  # "picking" | "resolving" | "game_over"
        self.resolve_timer: float = 0.0
        self.last_result: str | None = None  # "match" | "miss" | None
        self.winner: int | None = None
        self.is_draw: bool = False

        # Bot short-term memory: card index -> icon name
        self.bot_memory: dict[int, str] = {}
        self._flip_progress: list[float] = [0.0] * 16  # 0=face down, 1=face up
        self._hover_idx: int | None = None
        self._banner_timer: float = 0.0

        self.btn_again = PixelButton(
            (384, 286, 224, 30),
            "PLAY AGAIN",
            self._on_play_again,
            border=LASER_GREEN,
            hover_border=COIN_GOLD,
            font_size="sm",
        )
        self.reset()

    def reset(self, seed: int | None = None) -> None:
        if seed is not None:
            self._rng.seed(seed)
        if self.is_authoritative:
            deck = list(ICON_NAMES) * 2
            self._rng.shuffle(deck)
            self._deck = deck
        else:
            self._deck = [None] * 16

        self.visible_cards = [None] * 16
        self.matched = [False] * 16
        self.revealed = []
        self.turn = 0
        self.scores = [0, 0]
        self.phase = "picking"
        self.resolve_timer = 0.0
        self.last_result = None
        self.winner = None
        self.is_draw = False
        self.bot_memory.clear()
        self._flip_progress = [0.0] * 16
        self._banner_timer = 0.0
        self.particles.clear()

    def _on_play_again(self) -> None:
        if self.session is not None:
            self.session.request_restart()
        else:
            self.reset()

    def is_game_over(self) -> bool:
        return self.phase == "game_over"

    def get_winner(self) -> int | None:
        return self.winner

    def get_bot_turn_player(self) -> int | None:
        if self.phase == "picking" and self.turn == 1:
            return 1
        return None

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        if self.is_game_over() and self.winner == 0:
            diff = self.session.difficulty.upper() if self.session else "BOT"
            return (self.scores[0], f"PAIRS({diff})")
        return None

    def _card_rect(self, idx: int) -> pygame.Rect:
        r, c = divmod(idx, 4)
        x = self.GRID_X + c * (self.CARD_W + self.GAP_X)
        y = self.GRID_Y + r * (self.CARD_H + self.GAP_Y)
        return pygame.Rect(x, y, self.CARD_W, self.CARD_H)

    def _record_bot_observation(self, idx: int, icon: str | None) -> None:
        if icon is None:
            return
        diff = self.session.difficulty if self.session else "easy"
        prob = 0.20 if diff == "easy" else 0.85
        if self._rng.random() <= prob:
            self.bot_memory[idx] = icon
            if diff == "easy" and len(self.bot_memory) > 3:
                oldest = next(iter(self.bot_memory))
                del self.bot_memory[oldest]

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if self.phase != "picking":
            return False, "not_picking"
        if player_id != self.turn:
            return False, "not_your_turn"
        if action.get("type") != "flip":
            return False, "invalid_action"

        idx = action.get("index")
        if not isinstance(idx, int) or not (0 <= idx < 16):
            return False, "invalid_index"
        if self.matched[idx] or idx in self.revealed:
            return False, "already_open"

        self.revealed.append(idx)
        icon = self._deck[idx]
        self.visible_cards[idx] = icon
        self._record_bot_observation(idx, icon)
        self.play_sfx("flip")

        if len(self.revealed) == 2:
            a, b = self.revealed
            if self._deck[a] == self._deck[b]:
                self.matched[a] = True
                self.matched[b] = True
                self.revealed = []
                self.scores[player_id] += 1
                self.last_result = "match"
                self._banner_timer = 1.0
                self.bot_memory.pop(a, None)
                self.bot_memory.pop(b, None)
                self._emit_match_fx(a, b, player_id)

                if all(self.matched):
                    self.phase = "game_over"
                    if self.scores[0] > self.scores[1]:
                        self.winner = 0
                    elif self.scores[1] > self.scores[0]:
                        self.winner = 1
                    else:
                        self.winner = None
                        self.is_draw = True
                    self._emit_gameover_fx()
            else:
                self.phase = "resolving"
                self.resolve_timer = self.RESOLVE_DELAY
                self.last_result = "miss"
                self._banner_timer = 0.85
                self.play_sfx("miss")

        return True, ""

    def resolve_pending(self) -> bool:
        """Close mismatched revealed cards and pass turn; returns True if resolved."""
        if self.phase != "resolving":
            return False
        for idx in self.revealed:
            if not self.matched[idx]:
                self.visible_cards[idx] = None
        self.revealed = []
        self.turn = 1 - self.turn
        self.phase = "picking"
        self.resolve_timer = 0.0
        self._dirty_sync = True
        return True

    def _emit_match_fx(self, a: int, b: int, player_id: int) -> None:
        col = ELECTRIC_CYAN if player_id == 0 else ARCADE_MAGENTA
        for idx in (a, b):
            cx, cy = self._card_rect(idx).center
            self.particles.emit_burst(cx, cy, colors=[col, COIN_GOLD, LASER_GREEN], count=14, speed=75.0)
        self.play_sfx("match")

    def _emit_gameover_fx(self) -> None:
        if self.is_draw:
            self.play_sfx("draw")
        elif self.session is not None and self.session.mode == "client":
            self.play_sfx("win" if self.winner == self.local_player_id else "lose")
        else:
            self.play_sfx("win" if self.winner == 0 else "lose")

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        """Filter out all hidden card identities to prevent client peeking."""
        filtered_cards = [
            self._deck[i] if (self.matched[i] or i in self.revealed) else None
            for i in range(16)
        ]
        return {
            "cards": filtered_cards,
            "matched": list(self.matched),
            "revealed": list(self.revealed),
            "turn": self.turn,
            "scores": list(self.scores),
            "phase": self.phase,
            "last_result": self.last_result,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "your_id": player_id,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        old_matched = list(self.matched)
        old_revealed = list(self.revealed)
        old_over = self.is_game_over()

        self.visible_cards = list(state.get("cards", [None] * 16))
        self.matched = list(state.get("matched", [False] * 16))
        self.revealed = list(state.get("revealed", []))
        self.turn = int(state.get("turn", 0))
        self.scores = list(state.get("scores", [0, 0]))
        self.phase = str(state.get("phase", "picking"))
        self.last_result = state.get("last_result")
        self.winner = state.get("winner")
        self.is_draw = bool(state.get("is_draw", False))

        newly_matched = [i for i in range(16) if self.matched[i] and not old_matched[i]]
        if newly_matched:
            self._banner_timer = 1.0
            for idx in newly_matched:
                cx, cy = self._card_rect(idx).center
                self.particles.emit_burst(cx, cy, colors=[COIN_GOLD, LASER_GREEN, ELECTRIC_CYAN], count=12, speed=70.0)
            self.play_sfx("match")
        elif len(self.revealed) > len(old_revealed):
            self.play_sfx("flip")
            if len(self.revealed) == 2 and self.phase == "resolving":
                self._banner_timer = 0.85
                self.play_sfx("miss")

        if not old_over and self.is_game_over():
            self._emit_gameover_fx()

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        if self.phase != "picking" or self.turn != player_id:
            return None

        candidates = [i for i in range(16) if not self.matched[i] and i not in self.revealed]
        if not candidates:
            return None

        # Clean stale entries from bot memory
        for k in list(self.bot_memory):
            if self.matched[k]:
                del self.bot_memory[k]

        if len(self.revealed) == 1:
            first_idx = self.revealed[0]
            target_icon = self.visible_cards[first_idx]
            for idx in candidates:
                if self.bot_memory.get(idx) == target_icon:
                    return {"type": "flip", "index": idx}
        else:
            # First flip: check if bot knows any matching pair
            seen_by_icon: dict[str, int] = {}
            for idx, icon in self.bot_memory.items():
                if idx in candidates:
                    if icon in seen_by_icon:
                        return {"type": "flip", "index": seen_by_icon[icon]}
                    seen_by_icon[icon] = idx

        # Prefer unknown cards over already-memorized singletons on Hard
        if difficulty == "hard":
            unknown = [i for i in candidates if i not in self.bot_memory]
            if unknown:
                return {"type": "flip", "index": self._rng.choice(unknown)}
        return {"type": "flip", "index": self._rng.choice(candidates)}

    def _pos_to_card(self, pos: tuple[int, int]) -> int | None:
        for i in range(16):
            if self._card_rect(i).collidepoint(pos):
                return i
        return None

    def handle_event(self, event: pygame.event.Event) -> None:
        if self.is_game_over():
            if self.btn_again.handle_event(event, audio=self.app.audio if self.app else None):
                return

        if event.type == pygame.MOUSEMOTION:
            self._hover_idx = self._pos_to_card(event.pos)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            idx = self._pos_to_card(event.pos)
            if idx is None:
                return
            if self.phase != "picking" or self.turn != self.local_player_id:
                self.play_sfx("error")
                return
            if self.matched[idx] or idx in self.revealed:
                self.play_sfx("error")
                return
            self.submit_action({"type": "flip", "index": idx})

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        if self._banner_timer > 0:
            self._banner_timer = max(0.0, self._banner_timer - dt)

        if self.is_authoritative and self.phase == "resolving":
            self.resolve_timer -= dt
            if self.resolve_timer <= 0:
                self.resolve_pending()

        for i in range(16):
            target = 1.0 if (self.matched[i] or i in self.revealed) else 0.0
            if self._flip_progress[i] < target:
                self._flip_progress[i] = min(1.0, self._flip_progress[i] + dt * 7.5)
            elif self._flip_progress[i] > target:
                self._flip_progress[i] = max(0.0, self._flip_progress[i] - dt * 7.5)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        # Board frame
        grid_frame = pygame.Rect(
            self.GRID_X - 10,
            self.GRID_Y - 10,
            4 * self.CARD_W + 3 * self.GAP_X + 20,
            4 * self.CARD_H + 3 * self.GAP_Y + 20,
        )
        draw_panel(surface, grid_frame, fill=DEEP_CABINET, border=ELECTRIC_CYAN, accent=COIN_GOLD)

        # 4x4 Cards with cosine horizontal flip animation
        for idx in range(16):
            rect = self._card_rect(idx)
            prog = self._flip_progress[idx]
            angle = prog * math.pi
            scale_x = abs(math.cos(angle))
            draw_w = max(4, int(rect.w * scale_x))
            card_rect = pygame.Rect(0, 0, draw_w, rect.h)
            card_rect.center = rect.center

            face_up = prog >= 0.5
            is_hover = (
                self._hover_idx == idx
                and not self.matched[idx]
                and idx not in self.revealed
                and self.phase == "picking"
                and self.turn == self.local_player_id
            )

            if face_up:
                icon_name = self.visible_cards[idx]
                if self.matched[idx]:
                    fill = DEEP_CABINET
                    border = LASER_GREEN
                elif self.phase == "resolving" and idx in self.revealed:
                    fill = PARCHMENT
                    border = DANGER_RED
                else:
                    fill = PARCHMENT
                    border = COIN_GOLD
                pygame.draw.rect(surface, fill, card_rect)
                pygame.draw.rect(surface, border, card_rect, 2)
                if icon_name and icon_name in self._icon_sprites and draw_w >= 14:
                    sprite = self._icon_sprites[icon_name]
                    if draw_w < rect.w:
                        sprite = pygame.transform.scale(sprite, (max(4, draw_w - 10), 48))
                    s_rect = sprite.get_rect(center=card_rect.center)
                    surface.blit(sprite, s_rect)
            else:
                border = ELECTRIC_CYAN if is_hover else CRT_SLATE
                pygame.draw.rect(surface, DEEP_CABINET, card_rect)
                pygame.draw.rect(surface, border, card_rect, 2 if is_hover else 1)
                if self._card_back is not None and draw_w >= 14:
                    back = self._card_back
                    if draw_w < rect.w:
                        back = pygame.transform.scale(back, (max(4, draw_w - 10), 48))
                    b_rect = back.get_rect(center=card_rect.center)
                    surface.blit(back, b_rect)

        # Right HUD Info Panel
        if self.app is not None:
            t = self.app.i18n.t
            panel = pygame.Rect(370, 50, 252, 280)
            draw_panel(surface, panel, fill=DEEP_CABINET, border=CRT_SLATE, accent=COIN_GOLD)

            if self.is_game_over():
                if self.is_draw:
                    status = t("common.draw")
                    col = COIN_GOLD
                elif self.session is not None and self.session.mode in ("offline", "host", "client"):
                    status = t("common.win") if self.winner == self.local_player_id else t("common.lose")
                    col = LASER_GREEN if self.winner == self.local_player_id else DANGER_RED
                else:
                    status = t("common.p1_win") if self.winner == 0 else t("common.p2_win")
                    col = LASER_GREEN
            elif self.turn == self.local_player_id:
                status = t("common.your_turn")
                col = ELECTRIC_CYAN
            elif self.session is not None and self.session.mode == "offline":
                status = t("common.bot_thinking")
                col = ARCADE_MAGENTA
            else:
                status = t("common.wait_turn")
                col = ARCADE_MAGENTA

            self.app.fonts.draw_text(surface, status, (panel.centerx, panel.top + 28), size="lg", color=col, bold=True, align="center")

            p1_box = pygame.Rect(panel.left + 16, panel.top + 60, panel.w - 32, 36)
            p2_box = pygame.Rect(panel.left + 16, panel.top + 104, panel.w - 32, 36)
            draw_panel(surface, p1_box, fill=ARCADE_VOID, border=ELECTRIC_CYAN if self.turn == 0 and not self.is_game_over() else CRT_SLATE, shadow=False)
            draw_panel(surface, p2_box, fill=ARCADE_VOID, border=ARCADE_MAGENTA if self.turn == 1 and not self.is_game_over() else CRT_SLATE, shadow=False)

            p1_lbl = t("common.you") if self.local_player_id == 0 else t("common.p1")
            opp = self.session.opponent_name() if self.session else t("common.p2")
            p2_lbl = t("common.you") if self.local_player_id == 1 else opp

            self.app.fonts.draw_text(surface, t("mem.score_p1", n="").rstrip(": "), (p1_box.left + 10, p1_box.centery), size="sm", color=ELECTRIC_CYAN, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, f"{p1_lbl}: {self.scores[0]}", (p1_box.right - 10, p1_box.centery), size="sm", color=COIN_GOLD, bold=True, align="midright")

            self.app.fonts.draw_text(surface, p2_lbl, (p2_box.left + 10, p2_box.centery), size="sm", color=ARCADE_MAGENTA, bold=True, align="midleft")
            self.app.fonts.draw_text(surface, str(self.scores[1]), (p2_box.right - 10, p2_box.centery), size="md", color=COIN_GOLD, bold=True, align="midright")

            pairs_left = (16 - sum(1 for m in self.matched if m)) // 2
            self.app.fonts.draw_text(
                surface,
                t("mem.pairs_left", n=pairs_left),
                (panel.centerx, panel.top + 168),
                size="sm",
                color=CRISP_WHITE,
                bold=True,
                align="center",
            )

            if self._banner_timer > 0 and self.last_result and not self.is_game_over():
                b_txt = t("mem.matched_banner") if self.last_result == "match" else t("mem.missed_banner")
                b_col = LASER_GREEN if self.last_result == "match" else NEON_ORANGE
                self.app.fonts.draw_text(surface, b_txt, (panel.centerx, panel.top + 202), size="sm", color=b_col, bold=True, align="center")

            if self.is_game_over():
                self.btn_again.draw(surface, self.app.fonts, label_override=t("common.play_again"))

        self.particles.draw(surface)
