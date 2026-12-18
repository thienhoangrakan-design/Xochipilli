"""LAN Client TCP connector and UDP Broadcast room scanner."""

from __future__ import annotations

import json
import queue
import socket
import threading
import time
from typing import Any

from net.protocol import (
    DEFAULT_TCP_PORT,
    DISCOVERY_MAGIC,
    DISCOVERY_UDP_PORT,
    MsgType,
    ProtocolError,
    recv_packet,
    send_packet,
)


class LanClient:
    """Non-blocking TCP client delivering received packets into a thread-safe queue."""

    def __init__(self) -> None:
        self.sock: socket.socket | None = None
        self.connected = False
        self.running = False
        self.player_id: int | None = None
        self.incoming_queue: queue.Queue[dict[str, Any]] = queue.Queue()
        self._send_lock = threading.Lock()
        self._recv_thread: threading.Thread | None = None

    def connect(
        self,
        host_ip: str,
        port: int = DEFAULT_TCP_PORT,
        player_name: str = "GUEST",
        game_id: str = "",
        timeout: float = 5.0,
    ) -> tuple[bool, str]:
        self.disconnect()
        sock: socket.socket | None = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            sock.connect((host_ip.strip(), int(port)))
            sock.settimeout(0.5)
            send_packet(
                sock,
                MsgType.HELLO,
                {"player_name": player_name[:16], "game_id": game_id},
            )
        except OSError as exc:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass
            return False, str(exc)

        self.sock = sock
        self.connected = True
        self.running = True
        self._recv_thread = threading.Thread(
            target=self._recv_loop,
            name="xochipilli-client-recv",
            daemon=True,
        )
        self._recv_thread.start()
        return True, ""

    def _recv_loop(self) -> None:
        reason = "closed"
        while self.running and self.sock is not None:
            try:
                pkt = recv_packet(self.sock)
                if pkt is None:
                    reason = "host_closed"
                    break
                if pkt.get("type") == MsgType.WELCOME:
                    pid = pkt.get("payload", {}).get("player_id")
                    if isinstance(pid, int):
                        self.player_id = pid
                self.incoming_queue.put(pkt)
                if pkt.get("type") == MsgType.DISCONNECT:
                    reason = str(pkt.get("payload", {}).get("reason", "host_closed"))
                    break
            except socket.timeout:
                continue
            except (OSError, ConnectionError, ProtocolError) as exc:
                reason = str(exc)
                break

        was_running = self.running
        self.connected = False
        self.running = False
        if was_running:
            self.incoming_queue.put({"type": "_DISCONNECTED", "payload": {"reason": reason}})

    def send(self, msg_type: str, payload: dict[str, Any] | None = None) -> bool:
        if not self.connected or self.sock is None:
            return False
        try:
            with self._send_lock:
                send_packet(self.sock, msg_type, payload)
            return True
        except OSError as exc:
            self.connected = False
            self.running = False
            self.incoming_queue.put({"type": "_DISCONNECTED", "payload": {"reason": str(exc)}})
            return False

    def disconnect(self) -> None:
        was_connected = self.connected
        self.running = False
        self.connected = False
        sock = self.sock
        self.sock = None
        if sock is not None:
            if was_connected:
                try:
                    with self._send_lock:
                        send_packet(sock, MsgType.DISCONNECT, {"reason": "client_left"})
                except OSError:
                    pass
            try:
                sock.close()
            except OSError:
                pass
        if (
            self._recv_thread is not None
            and self._recv_thread.is_alive()
            and threading.current_thread() is not self._recv_thread
        ):
            self._recv_thread.join(timeout=1.0)
        self._recv_thread = None


class LanScanner:
    """Listens for UDP LAN room discovery beacons on port 5556."""

    def __init__(self, discovery_port: int = DISCOVERY_UDP_PORT) -> None:
        self.discovery_port = int(discovery_port)
        self.running = False
        self._sock: socket.socket | None = None
        self._thread: threading.Thread | None = None
        self._rooms: dict[tuple[str, int], dict[str, Any]] = {}
        self._lock = threading.Lock()

    def start(self) -> bool:
        if self.running:
            return True
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("", self.discovery_port))
            sock.settimeout(0.4)
            self._sock = sock
        except OSError:
            return False

        self.running = True
        self._thread = threading.Thread(
            target=self._listen_loop,
            name="xochipilli-udp-scanner",
            daemon=True,
        )
        self._thread.start()
        return True

    def _listen_loop(self) -> None:
        while self.running and self._sock is not None:
            try:
                data, addr = self._sock.recvfrom(2048)
            except socket.timeout:
                continue
            except OSError:
                break

            try:
                info = json.loads(data.decode("utf-8"))
            except Exception:
                continue
            if not isinstance(info, dict) or info.get("magic") != DISCOVERY_MAGIC:
                continue

            ip = addr[0]
            port = int(info.get("port", DEFAULT_TCP_PORT))
            room = {
                "room_name": str(info.get("room_name", "ARCADE"))[:24],
                "game_id": str(info.get("game_id", "")),
                "host_name": str(info.get("host_name", "HOST"))[:16],
                "ip": ip,
                "port": port,
                "players": int(info.get("players", 1)),
                "max_players": int(info.get("max_players", 2)),
                "in_game": bool(info.get("in_game", False)),
                "last_seen": time.monotonic(),
            }
            with self._lock:
                self._rooms[(ip, port)] = room

    def get_rooms(self, game_id: str | None = None, max_age: float = 4.0) -> list[dict[str, Any]]:
        now = time.monotonic()
        with self._lock:
            stale = [k for k, v in self._rooms.items() if now - v["last_seen"] > max_age]
            for k in stale:
                del self._rooms[k]
            rooms = [
                dict(v)
                for v in self._rooms.values()
                if game_id is None or v.get("game_id") == game_id
            ]
        rooms.sort(key=lambda r: (r["in_game"], r["room_name"]))
        return rooms

    def clear(self) -> None:
        with self._lock:
            self._rooms.clear()

    def stop(self) -> None:
        self.running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._thread = None
