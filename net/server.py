"""Authoritative LAN Host TCP Server and UDP Broadcast Beacon."""

from __future__ import annotations

import json
import logging
import queue
import socket
import sys
import threading
import time
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from net.protocol import (
    DEFAULT_TCP_PORT,
    DISCOVERY_MAGIC,
    DISCOVERY_UDP_PORT,
    MsgType,
    send_packet,
)

if TYPE_CHECKING:
    from core.base_game import BaseGame


def get_local_ip() -> str:
    """Best-effort detection of the machine's LAN IPv4 address."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            if ip:
                return ip
    except OSError:
        pass
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except OSError:
        pass
    return "127.0.0.1"


@dataclass
class _ClientConn:
    player_id: int
    sock: socket.socket
    addr: tuple[str, int]
    send_lock: threading.Lock
    name: str = "GUEST"


class LanHostServer:
    """TCP authoritative host server with optional UDP LAN discovery broadcasting."""

    def __init__(
        self,
        room_name: str,
        game_id: str,
        host_name: str = "HOST",
        port: int = DEFAULT_TCP_PORT,
        max_players: int = 2,
        enable_discovery: bool = True,
        discovery_port: int = DISCOVERY_UDP_PORT,
    ) -> None:
        self.room_name = room_name
        self.game_id = game_id
        self.host_name = host_name
        self.port = int(port)
        self.actual_port = self.port
        self.max_players = max(2, int(max_players))
        self.enable_discovery = enable_discovery
        self.discovery_port = int(discovery_port)

        self.in_game = False
        self.running = False
        self.incoming_queue: queue.Queue[tuple[int, dict[str, Any]]] = queue.Queue()

        self._server_sock: socket.socket | None = None
        self._clients: dict[int, _ClientConn] = {}
        self._clients_lock = threading.Lock()
        self._accept_thread: threading.Thread | None = None
        self._beacon_thread: threading.Thread | None = None
        self._next_pid = 1

    def start(self, allow_port_fallback: bool = False) -> tuple[bool, str]:
        if self.running:
            return True, ""
        if not allow_port_fallback or self.port == 0:
            candidates = [self.port]
        else:
            max_port = min(65535, self.port + 10)
            candidates = list(range(self.port, max_port + 1))

        last_err = "bind_failed"
        bound_srv: socket.socket | None = None
        for cand in candidates:
            srv: socket.socket | None = None
            try:
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                if sys.platform == "win32" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                    srv.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                else:
                    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("0.0.0.0", cand))
                srv.listen(8)
                srv.settimeout(0.4)
                bound_srv = srv
                self.actual_port = srv.getsockname()[1]
                break
            except OSError as exc:
                last_err = str(exc)
                if srv is not None:
                    try:
                        srv.close()
                    except OSError:
                        pass

        if bound_srv is None:
            return False, last_err

        self._server_sock = bound_srv
        self.running = True
        self._accept_thread = threading.Thread(
            target=self._accept_loop,
            name="xochipilli-host-accept",
            daemon=True,
        )
        self._accept_thread.start()

        if self.enable_discovery:
            try:
                self._beacon_thread = threading.Thread(
                    target=self._beacon_loop,
                    name="xochipilli-host-beacon",
                    daemon=True,
                )
                self._beacon_thread.start()
            except Exception as exc:
                logging.getLogger("xochipilli").warning("UDP beacon start skipped: %s", exc)
        return True, ""

    def _next_available_pid(self) -> int | None:
        for pid in range(1, self.max_players):
            if pid not in self._clients:
                return pid
        return None

    def _accept_loop(self) -> None:
        while self.running and self._server_sock is not None:
            try:
                client_sock, addr = self._server_sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break

            with self._clients_lock:
                if self.in_game:
                    try:
                        send_packet(client_sock, MsgType.ERROR, {"code": "in_game", "message": "Match already started"})
                    except OSError:
                        pass
                    try:
                        client_sock.close()
                    except OSError:
                        pass
                    continue
                pid = self._next_available_pid()
                if pid is None:
                    try:
                        send_packet(client_sock, MsgType.ERROR, {"code": "room_full", "message": "Room is full"})
                    except OSError:
                        pass
                    try:
                        client_sock.close()
                    except OSError:
                        pass
                    continue

                client_sock.settimeout(0.5)
                conn = _ClientConn(
                    player_id=pid,
                    sock=client_sock,
                    addr=addr,
                    send_lock=threading.Lock(),
                    name=f"P{pid + 1}",
                )
                self._clients[pid] = conn

            t = threading.Thread(
                target=self._client_recv_loop,
                args=(conn,),
                name=f"xochipilli-host-recv-{pid}",
                daemon=True,
            )
            t.start()

    def _client_recv_loop(self, conn: _ClientConn) -> None:
        from net.protocol import ProtocolError, recv_packet

        reason = "closed"
        while self.running:
            try:
                pkt = recv_packet(conn.sock)
                if pkt is None:
                    reason = "peer_closed"
                    break
                if pkt.get("type") == MsgType.HELLO:
                    name = str(pkt.get("payload", {}).get("player_name", "")).strip()
                    if name:
                        conn.name = name[:16]
                elif pkt.get("type") == MsgType.DISCONNECT:
                    reason = "client_disconnect"
                    break
                self.incoming_queue.put((conn.player_id, pkt))
            except socket.timeout:
                continue
            except (OSError, ConnectionError, ProtocolError) as exc:
                reason = str(exc)
                break

        self._remove_client(conn.player_id, reason)

    def _remove_client(self, player_id: int, reason: str) -> None:
        with self._clients_lock:
            conn = self._clients.pop(player_id, None)
        if conn is not None:
            try:
                conn.sock.close()
            except OSError:
                pass
            self.incoming_queue.put(
                (
                    player_id,
                    {
                        "type": "_CLIENT_DISCONNECTED",
                        "payload": {"player_id": player_id, "reason": reason},
                    },
                )
            )

    def _beacon_loop(self) -> None:
        try:
            udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except Exception:
            return

        try:
            while self.running:
                payload = {
                    "magic": DISCOVERY_MAGIC,
                    "room_name": self.room_name,
                    "game_id": self.game_id,
                    "host_name": self.host_name,
                    "port": self.actual_port,
                    "players": 1 + self.connected_count(),
                    "max_players": self.max_players,
                    "in_game": self.in_game,
                }
                raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                try:
                    udp.sendto(raw, ("255.255.255.255", self.discovery_port))
                except OSError:
                    pass
                for _ in range(10):
                    if not self.running:
                        break
                    time.sleep(0.1)
        finally:
            try:
                udp.close()
            except OSError:
                pass

    def connected_count(self) -> int:
        with self._clients_lock:
            return len(self._clients)

    def get_players_roster(self) -> list[dict[str, Any]]:
        roster = [{"player_id": 0, "name": self.host_name, "is_host": True}]
        with self._clients_lock:
            for pid in sorted(self._clients):
                c = self._clients[pid]
                roster.append({"player_id": pid, "name": c.name, "is_host": False})
        return roster

    def send_to_player(self, player_id: int, msg_type: str, payload: dict[str, Any] | None = None) -> bool:
        with self._clients_lock:
            conn = self._clients.get(player_id)
        if conn is None:
            return False
        try:
            with conn.send_lock:
                send_packet(conn.sock, msg_type, payload)
            return True
        except OSError as exc:
            self._remove_client(player_id, str(exc))
            return False

    def broadcast(self, msg_type: str, payload: dict[str, Any] | None = None) -> None:
        with self._clients_lock:
            pids = list(self._clients.keys())
        for pid in pids:
            self.send_to_player(pid, msg_type, payload)

    def broadcast_game_state(self, game: BaseGame) -> None:
        """Send each connected client its own filtered state view (anti-cheat)."""
        with self._clients_lock:
            pids = list(self._clients.keys())
        for pid in pids:
            filtered_state = game.get_state_for_player(pid)
            self.send_to_player(pid, MsgType.STATE_UPDATE, {"state": filtered_state})

    def stop(self) -> None:
        if not self.running and self._server_sock is None:
            return
        self.running = False
        with self._clients_lock:
            conns = list(self._clients.values())
            self._clients.clear()
        for conn in conns:
            try:
                with conn.send_lock:
                    send_packet(conn.sock, MsgType.DISCONNECT, {"reason": "host_closed"})
            except OSError:
                pass
            try:
                conn.sock.close()
            except OSError:
                pass

        if self._server_sock is not None:
            try:
                self._server_sock.close()
            except OSError:
                pass
            self._server_sock = None

        if self._accept_thread is not None and self._accept_thread.is_alive():
            self._accept_thread.join(timeout=1.0)
        if self._beacon_thread is not None and self._beacon_thread.is_alive():
            self._beacon_thread.join(timeout=1.0)
