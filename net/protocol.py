"""4-byte length-prefixed JSON protocol and incremental TCP stream framer."""

from __future__ import annotations

import json
import socket
import struct
from typing import Any

DEFAULT_TCP_PORT = 5555
DISCOVERY_UDP_PORT = 5556
DISCOVERY_MAGIC = "XOCHIPILLI_LAN_V1"
PROTOCOL_VERSION = 1
MAX_PACKET_SIZE = 1024 * 1024  # 1 MiB safety cap
HEADER_STRUCT = struct.Struct("!I")


class ProtocolError(Exception):
    """Raised on invalid or oversized protocol frames."""


class MsgType:
    HELLO = "HELLO"
    WELCOME = "WELCOME"
    LOBBY_UPDATE = "LOBBY_UPDATE"
    START_GAME = "START_GAME"
    ACTION = "ACTION"
    STATE_UPDATE = "STATE_UPDATE"
    ACTION_REJECTED = "ACTION_REJECTED"
    RESTART = "RESTART"
    PING = "PING"
    PONG = "PONG"
    ERROR = "ERROR"
    DISCONNECT = "DISCONNECT"


def encode_message(msg_type: str, payload: dict[str, Any] | None = None) -> bytes:
    """Serialize a message into 4-byte big-endian length prefix + UTF-8 JSON body."""
    body = json.dumps(
        {
            "v": PROTOCOL_VERSION,
            "type": msg_type,
            "payload": payload if payload is not None else {},
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    if len(body) > MAX_PACKET_SIZE:
        raise ProtocolError(f"Packet exceeds MAX_PACKET_SIZE ({len(body)} bytes)")
    return HEADER_STRUCT.pack(len(body)) + body


def decode_body(body: bytes) -> dict[str, Any]:
    """Decode UTF-8 JSON packet body into a validated message dict."""
    try:
        obj = json.loads(body.decode("utf-8"))
    except Exception as exc:
        raise ProtocolError(f"Malformed JSON payload: {exc}") from exc
    if not isinstance(obj, dict) or not isinstance(obj.get("type"), str):
        raise ProtocolError("Packet missing string 'type' field")
    if "payload" not in obj or not isinstance(obj["payload"], dict):
        obj["payload"] = {}
    return obj


def send_packet(sock: socket.socket, msg_type: str, payload: dict[str, Any] | None = None) -> None:
    """Send one complete framed message over a TCP socket."""
    frame = encode_message(msg_type, payload)
    sock.sendall(frame)


def recv_exact(sock: socket.socket, n: int) -> bytes | None:
    """Read exactly n bytes from socket, returning None on clean EOF."""
    chunks: list[bytes] = []
    remaining = n
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            if not chunks:
                return None
            raise ConnectionResetError("Socket closed mid-frame")
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def recv_packet(sock: socket.socket) -> dict[str, Any] | None:
    """Receive and decode one framed message from a TCP socket."""
    header = recv_exact(sock, HEADER_STRUCT.size)
    if header is None:
        return None
    (length,) = HEADER_STRUCT.unpack(header)
    if length <= 0 or length > MAX_PACKET_SIZE:
        raise ProtocolError(f"Invalid packet length: {length}")
    body = recv_exact(sock, length)
    if body is None:
        raise ConnectionResetError("Socket closed before packet body")
    return decode_body(body)


class PacketBuffer:
    """Incremental stream buffer handling partial or coalesced TCP frames."""

    def __init__(self) -> None:
        self._buf = bytearray()

    def feed(self, chunk: bytes) -> list[dict[str, Any]]:
        if chunk:
            self._buf.extend(chunk)
        messages: list[dict[str, Any]] = []
        while len(self._buf) >= HEADER_STRUCT.size:
            (length,) = HEADER_STRUCT.unpack_from(self._buf, 0)
            if length <= 0 or length > MAX_PACKET_SIZE:
                raise ProtocolError(f"Invalid packet length: {length}")
            total = HEADER_STRUCT.size + length
            if len(self._buf) < total:
                break
            body = bytes(self._buf[HEADER_STRUCT.size : total])
            del self._buf[:total]
            messages.append(decode_body(body))
        return messages
