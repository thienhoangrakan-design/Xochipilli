"""Unified GameSession coordinator for Offline Bot, Host LAN, and Client LAN."""

from __future__ import annotations

import queue
from typing import TYPE_CHECKING, Any

from net.client import LanClient
from net.protocol import MsgType
from net.server import LanHostServer

if TYPE_CHECKING:
    from core.base_game import BaseGame


class GameSession:
    """Bridges BaseGame actions & state sync across Offline, Host, and Client modes."""

    def __init__(
        self,
        mode: str,
        game_id: str,
        difficulty: str = "easy",
        local_name: str = "PLAYER",
        server: LanHostServer | None = None,
        client: LanClient | None = None,
        seat_count: int = 2,
        fill_bots: bool = True,
        pass_and_play: bool = False,
        options: dict[str, Any] | None = None,
    ) -> None:
        assert mode in ("offline", "host", "client")
        self.mode = mode
        self.game_id = game_id
        self.difficulty = difficulty
        self.local_name = local_name
        self.server = server
        self.client = client
        self.seat_count = max(1, int(seat_count))
        self.fill_bots = bool(fill_bots)
        self.pass_and_play = bool(pass_and_play)
        self.options: dict[str, Any] = dict(options or {})

        self.local_player_id: int = 0 if mode in ("offline", "host") else 1
        self.game: BaseGame | None = None
        self.players: list[dict[str, Any]] = []
        self.game_started = mode == "offline"
        self.disconnected = False
        self.disconnect_reason = ""
        self.last_error = ""
        self.initial_remote_state: dict[str, Any] | None = None

        if mode == "offline":
            self.players = [
                {"player_id": 0, "name": local_name, "is_host": True, "is_bot": False}
            ]
            for i in range(1, self.seat_count):
                if self.pass_and_play:
                    self.players.append(
                        {"player_id": i, "name": f"P{i + 1}", "is_host": False, "is_bot": False}
                    )
                else:
                    bot_name = f"BOT ({difficulty.upper()})" if self.seat_count == 2 else f"BOT {i}"
                    self.players.append(
                        {"player_id": i, "name": bot_name, "is_host": False, "is_bot": True}
                    )
        elif mode == "host" and server is not None:
            self.players = [
                {**p, "is_bot": False} for p in server.get_players_roster()
            ]

    @classmethod
    def offline(
        cls,
        game_id: str,
        difficulty: str = "easy",
        player_name: str = "PLAYER",
        seat_count: int = 2,
        pass_and_play: bool = False,
        options: dict[str, Any] | None = None,
    ) -> GameSession:
        return cls(
            mode="offline",
            game_id=game_id,
            difficulty=difficulty,
            local_name=player_name,
            seat_count=seat_count,
            pass_and_play=pass_and_play,
            options=options,
        )

    @classmethod
    def host(
        cls,
        game_id: str,
        server: LanHostServer,
        player_name: str = "HOST",
        seat_count: int = 2,
        fill_bots: bool = True,
        difficulty: str = "easy",
        options: dict[str, Any] | None = None,
    ) -> GameSession:
        return cls(
            mode="host",
            game_id=game_id,
            difficulty=difficulty,
            local_name=player_name,
            server=server,
            seat_count=seat_count,
            fill_bots=fill_bots,
            options=options,
        )

    @classmethod
    def join(
        cls,
        game_id: str,
        client: LanClient,
        player_name: str = "GUEST",
        options: dict[str, Any] | None = None,
    ) -> GameSession:
        return cls(mode="client", game_id=game_id, local_name=player_name, client=client, options=options)

    def is_bot_player(self, player_id: int) -> bool:
        if self.mode == "offline":
            return (not self.pass_and_play) and player_id != 0
        if self.mode == "host":
            return any(p.get("player_id") == player_id and bool(p.get("is_bot")) for p in self.players)
        return False

    def finalize_host_roster(self) -> list[dict[str, Any]]:
        if self.mode != "host" or self.server is None:
            return self.players
        roster = [{**p, "is_bot": False} for p in self.server.get_players_roster()]
        if self.fill_bots and len(roster) < self.seat_count:
            used_pids = {int(p["player_id"]) for p in roster}
            bot_idx = 1
            next_pid = 1
            while len(roster) < self.seat_count:
                while next_pid in used_pids:
                    next_pid += 1
                used_pids.add(next_pid)
                roster.append(
                    {
                        "player_id": next_pid,
                        "name": f"BOT {bot_idx}",
                        "is_host": False,
                        "is_bot": True,
                    }
                )
                bot_idx += 1
        self.players = roster
        return self.players

    def attach_game(self, game: BaseGame) -> None:
        self.game = game
        if self.mode == "client" and self.initial_remote_state is not None:
            game.apply_remote_state(self.initial_remote_state)
            self.initial_remote_state = None

    def start_lan_match(self, game: BaseGame) -> None:
        """Called by Host when transitioning from Lobby into the active match."""
        self.attach_game(game)
        self.game_started = True
        if self.mode == "host" and self.server is not None:
            self.server.in_game = True
            for p in self.server.get_players_roster():
                pid = p["player_id"]
                if pid == 0:
                    continue
                self.server.send_to_player(
                    pid,
                    MsgType.START_GAME,
                    {
                        "game_id": self.game_id,
                        "players": self.players,
                        "state": game.get_state_for_player(pid),
                    },
                )

    def submit_action(self, action: dict[str, Any]) -> bool:
        """Submit a player action according to the active session mode."""
        if self.mode == "offline":
            if self.game is None:
                return False
            ok, _ = self.game.apply_action(0, action)
            return ok

        if self.mode == "host":
            if self.game is None:
                return False
            ok, _ = self.game.apply_action(0, action)
            if ok:
                self.sync_all_clients()
            return ok

        if self.mode == "client" and self.client is not None:
            return self.client.send(MsgType.ACTION, {"action": action})
        return False

    def sync_all_clients(self) -> None:
        if self.mode == "host" and self.server is not None and self.game is not None:
            self.server.broadcast_game_state(self.game)

    def request_restart(self) -> None:
        if self.mode == "offline":
            if self.game is not None:
                self.game.reset()
        elif self.mode == "host":
            if self.game is not None:
                self.game.reset()
                self.sync_all_clients()
        elif self.mode == "client" and self.client is not None:
            self.client.send(MsgType.RESTART, {})

    def poll(self) -> None:
        """Process incoming network messages on the main thread."""
        if self.mode == "host" and self.server is not None:
            self._poll_host()
        elif self.mode == "client" and self.client is not None:
            self._poll_client()

    def _poll_host(self) -> None:
        assert self.server is not None
        while True:
            try:
                pid, pkt = self.server.incoming_queue.get_nowait()
            except queue.Empty:
                break

            mtype = pkt.get("type")
            payload = pkt.get("payload", {})

            if mtype == MsgType.HELLO:
                self.players = self.server.get_players_roster()
                self.server.send_to_player(
                    pid,
                    MsgType.WELCOME,
                    {"player_id": pid, "game_id": self.game_id, "players": self.players},
                )
                self.server.broadcast(MsgType.LOBBY_UPDATE, {"players": self.players})
                if self.game_started and self.game is not None:
                    self.server.send_to_player(
                        pid,
                        MsgType.START_GAME,
                        {"game_id": self.game_id, "state": self.game.get_state_for_player(pid)},
                    )

            elif mtype == MsgType.ACTION and self.game is not None:
                action = payload.get("action")
                if not isinstance(action, dict):
                    self.server.send_to_player(
                        pid, MsgType.ACTION_REJECTED, {"reason": "invalid_action"}
                    )
                    continue
                ok, reason = self.game.apply_action(pid, action)
                if ok:
                    self.sync_all_clients()
                else:
                    self.server.send_to_player(pid, MsgType.ACTION_REJECTED, {"reason": reason})

            elif mtype == MsgType.RESTART and self.game is not None:
                self.game.reset()
                self.sync_all_clients()

            elif mtype == "_CLIENT_DISCONNECTED":
                self.players = self.server.get_players_roster()
                self.server.broadcast(MsgType.LOBBY_UPDATE, {"players": self.players})
                if self.game_started:
                    self.disconnected = True
                    self.disconnect_reason = str(payload.get("reason", "peer_closed"))

    def _poll_client(self) -> None:
        assert self.client is not None
        while True:
            try:
                pkt = self.client.incoming_queue.get_nowait()
            except queue.Empty:
                break

            mtype = pkt.get("type")
            payload = pkt.get("payload", {})

            if mtype == MsgType.WELCOME:
                pid = payload.get("player_id")
                if isinstance(pid, int):
                    self.local_player_id = pid
                if isinstance(payload.get("players"), list):
                    self.players = payload["players"]

            elif mtype == MsgType.LOBBY_UPDATE:
                if isinstance(payload.get("players"), list):
                    self.players = payload["players"]

            elif mtype == MsgType.START_GAME:
                self.game_started = True
                if isinstance(payload.get("players"), list):
                    self.players = payload["players"]
                state = payload.get("state")
                if isinstance(state, dict):
                    if self.game is not None:
                        self.game.apply_remote_state(state)
                    else:
                        self.initial_remote_state = state

            elif mtype == MsgType.STATE_UPDATE:
                state = payload.get("state")
                if isinstance(state, dict) and self.game is not None:
                    self.game.apply_remote_state(state)

            elif mtype == MsgType.ACTION_REJECTED:
                self.last_error = str(payload.get("reason", "rejected"))

            elif mtype == MsgType.ERROR:
                self.last_error = str(payload.get("message", payload.get("code", "error")))

            elif mtype in (MsgType.DISCONNECT, "_DISCONNECTED"):
                self.disconnected = True
                self.disconnect_reason = str(payload.get("reason", "disconnected"))

    def opponent_name(self) -> str:
        for p in self.players:
            if p.get("player_id") != self.local_player_id:
                return str(p.get("name", "P2"))
        return "BOT" if self.mode == "offline" else "P2"

    def close(self) -> None:
        if self.server is not None:
            self.server.stop()
            self.server = None
        if self.client is not None:
            self.client.disconnect()
            self.client = None
