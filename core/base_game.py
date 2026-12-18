"""BaseGame contract and GameRegistry for all 20 Xochipilli games."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import pygame

from core.palette import ELECTRIC_CYAN, RGB

if TYPE_CHECKING:
    from core.app import App
    from net.session import GameSession


@dataclass
class GameMeta:
    """Metadata describing one arcade cabinet in the 20-game Hub."""

    id: str
    shelf: int  # 1..4
    name_key: str
    desc_key: str
    rules_key: str
    icon_matrix: list[str]
    min_players: int = 2
    max_players: int = 2
    implemented: bool = False
    game_cls: type[BaseGame] | None = None
    accent_color: RGB = ELECTRIC_CYAN
    score_label_key: str = "common.score"


class GameRegistry:
    """Central registry storing metadata for all 20 tabletop games."""

    def __init__(self) -> None:
        self._games: dict[str, GameMeta] = {}
        self._order: list[str] = []

    def register(self, meta: GameMeta) -> None:
        if meta.id not in self._games:
            self._order.append(meta.id)
        self._games[meta.id] = meta

    def get(self, game_id: str) -> GameMeta | None:
        return self._games.get(game_id)

    def all_games(self) -> list[GameMeta]:
        return [self._games[gid] for gid in self._order]

    def get_by_shelf(self, shelf: int | None = None) -> list[GameMeta]:
        if shelf is None:
            return self.all_games()
        return [self._games[gid] for gid in self._order if self._games[gid].shelf == shelf]

    def implemented_count(self) -> int:
        return sum(1 for g in self._games.values() if g.implemented)


class BaseGame(ABC):
    """Authoritative game interface shared across Offline Bot and LAN/IP modes."""

    PLAY_AREA = pygame.Rect(0, 32, 640, 328)

    def __init__(
        self,
        app: App | None,
        session: GameSession | None,
        meta: GameMeta | None = None,
    ) -> None:
        self.app = app
        self.session = session
        self.meta = meta
        self._dirty_sync = False

    @property
    def local_player_id(self) -> int:
        if self.session is not None:
            return self.session.local_player_id
        return 0

    @property
    def is_authoritative(self) -> bool:
        if self.session is None:
            return True
        return self.session.mode in ("offline", "host")

    def play_sfx(self, name: str) -> None:
        if self.app is not None:
            self.app.audio.play(name)

    def play_impact_sfx(self, kind: str, impact_speed: float, max_speed: float = 400.0) -> None:
        if self.app is not None:
            self.app.audio.play_impact(kind, impact_speed, max_speed=max_speed)

    def handle_escape(self) -> bool:
        """Return True if the game consumed ESC (e.g. to cancel an active aim charge)."""
        return False

    def t(self, key: str, **kwargs: Any) -> str:
        if self.app is not None:
            return self.app.i18n.t(key, **kwargs)
        return key

    def submit_action(self, action: dict[str, Any]) -> bool:
        """Route a local player action through GameSession (or directly if standalone)."""
        if self.session is not None:
            return self.session.submit_action(action)
        ok, _ = self.apply_action(self.local_player_id, action)
        return ok

    def consume_dirty_sync(self) -> bool:
        """Used by GameScreen so Host broadcasts async timer transitions to Clients."""
        if self._dirty_sync:
            self._dirty_sync = False
            return True
        return False

    @abstractmethod
    def reset(self, seed: int | None = None) -> None:
        """Reset game state for a new match."""

    @abstractmethod
    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        """Validate and apply an action on the authoritative host/offline state."""

    @abstractmethod
    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        """Return a JSON-serializable state snapshot filtered for player_id."""

    @abstractmethod
    def apply_remote_state(self, state: dict[str, Any]) -> None:
        """Apply an authoritative state snapshot received on a LAN client."""

    @abstractmethod
    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        """Return an AI action for player_id in offline mode."""

    @abstractmethod
    def is_game_over(self) -> bool:
        """Return True if the current match has ended."""

    @abstractmethod
    def get_winner(self) -> int | None:
        """Return winning player_id (0 or 1), or None on draw / ongoing match."""

    def get_bot_turn_player(self) -> int | None:
        """Return player_id if it is currently the bot's turn and ready to move."""
        return None

    def get_high_score_candidate(self) -> tuple[int, str] | None:
        """Return (score, meta_tag) if the current offline outcome may qualify for High Score."""
        return None

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Handle pygame input events in virtual 640x360 coordinates."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Update timers, animations, and particle effects."""

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        """Render the game onto the 640x360 virtual surface."""
