"""Network protocol, localhost Host-Client sync, anti-cheat filtering & disconnect tests."""

from __future__ import annotations

import struct
import time

import pytest

from games.memory import MemoryGame
from games.tictactoe import TicTacToeGame
from net.client import LanClient
from net.protocol import (
    MAX_PACKET_SIZE,
    MsgType,
    PacketBuffer,
    ProtocolError,
    encode_message,
)
from net.server import LanHostServer
from net.session import GameSession


def _wait_until(predicate, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(0.01)
    return False


def test_packet_buffer_framing_split_and_coalesced():
    msg1 = encode_message(MsgType.HELLO, {"player_name": "Tuấn Anh", "game_id": "tictactoe"})
    msg2 = encode_message(MsgType.ACTION, {"action": {"type": "place", "cell": 4}})
    combined = msg1 + msg2

    buf = PacketBuffer()
    # Feed byte-by-byte / small chunks to test partial header & body assembly
    parsed = []
    for i in range(0, len(combined), 5):
        parsed.extend(buf.feed(combined[i : i + 5]))

    assert len(parsed) == 2
    assert parsed[0]["type"] == MsgType.HELLO
    assert parsed[0]["payload"]["player_name"] == "Tuấn Anh"
    assert parsed[1]["type"] == MsgType.ACTION
    assert parsed[1]["payload"]["action"]["cell"] == 4


def test_protocol_rejects_oversized_or_zero_frames():
    buf = PacketBuffer()
    with pytest.raises(ProtocolError):
        buf.feed(struct.pack("!I", 0))

    buf2 = PacketBuffer()
    with pytest.raises(ProtocolError):
        buf2.feed(struct.pack("!I", MAX_PACKET_SIZE + 1))


def test_localhost_tictactoe_host_client_gameplay_and_turn_validation():
    server = LanHostServer(
        room_name="TEST-TTT",
        game_id="tictactoe",
        host_name="HOST_P1",
        port=0,
        enable_discovery=False,
    )
    ok, err = server.start()
    assert ok, f"Server failed to bind: {err}"

    client = LanClient()
    host_session = GameSession.host("tictactoe", server, player_name="HOST_P1")
    client_session = GameSession.join("tictactoe", client, player_name="GUEST_P2")

    try:
        cok, cerr = client.connect("127.0.0.1", port=server.actual_port, player_name="GUEST_P2", game_id="tictactoe")
        assert cok, f"Client connect failed: {cerr}"

        assert _wait_until(lambda: (host_session.poll() or True) and server.connected_count() == 1 and len(host_session.players) == 2)
        assert _wait_until(lambda: (client_session.poll() or True) and client_session.local_player_id == 1)

        host_game = TicTacToeGame(None, host_session, None)
        client_game = TicTacToeGame(None, client_session, None)
        host_session.start_lan_match(host_game)
        client_session.attach_game(client_game)

        assert _wait_until(lambda: (client_session.poll() or True) and client_session.game_started)

        # Client tries to move out of turn (it's P0's turn) -> rejected
        client_session.submit_action({"type": "place", "cell": 0})
        assert _wait_until(lambda: (host_session.poll() or True) and (client_session.poll() or True) and client_session.last_error == "not_your_turn")
        assert host_game.board[0] is None

        # Play a clean sequence where Host (X) wins top row: X0, O3, X1, O4, X2
        moves = [
            (host_session, 0),
            (client_session, 3),
            (host_session, 1),
            (client_session, 4),
            (host_session, 2),
        ]
        for sess, cell in moves:
            assert sess.submit_action({"type": "place", "cell": cell})
            assert _wait_until(
                lambda c=cell: (host_session.poll() or True)
                and (client_session.poll() or True)
                and client_game.board[c] is not None
            )

        assert host_game.is_game_over() and host_game.get_winner() == 0
        assert client_game.is_game_over() and client_game.get_winner() == 0
        assert client_game.win_line == [0, 1, 2]
    finally:
        client_session.close()
        host_session.close()


def test_localhost_memory_state_filtering_hides_facedown_cards():
    server = LanHostServer(
        room_name="TEST-MEM",
        game_id="memory",
        host_name="HOST",
        port=0,
        enable_discovery=False,
    )
    ok, _ = server.start()
    assert ok

    client = LanClient()
    host_session = GameSession.host("memory", server, player_name="HOST")
    client_session = GameSession.join("memory", client, player_name="GUEST")

    try:
        cok, _ = client.connect("127.0.0.1", port=server.actual_port, player_name="GUEST", game_id="memory")
        assert cok
        assert _wait_until(lambda: (host_session.poll() or True) and (client_session.poll() or True) and len(host_session.players) == 2 and client_session.local_player_id == 1)

        host_game = MemoryGame(None, host_session, None)
        host_game.reset(seed=77)
        client_game = MemoryGame(None, client_session, None)
        host_session.start_lan_match(host_game)
        client_session.attach_game(client_game)

        assert _wait_until(lambda: (client_session.poll() or True) and client_session.game_started)

        # Initially all 16 cards sent to client MUST be None (anti-cheat)
        assert all(c is None for c in client_game.visible_cards)
        assert all(c is None for c in client_game._deck)

        # Host flips card 5 -> only index 5 becomes visible to client
        assert host_session.submit_action({"type": "flip", "index": 5})
        assert _wait_until(lambda: (client_session.poll() or True) and client_game.visible_cards[5] is not None)
        for i in range(16):
            if i == 5:
                assert client_game.visible_cards[i] == host_game._deck[5]
            else:
                assert client_game.visible_cards[i] is None
    finally:
        client_session.close()
        host_session.close()


def test_clean_disconnect_handling():
    server = LanHostServer(
        room_name="TEST-DISC",
        game_id="tictactoe",
        port=0,
        enable_discovery=False,
    )
    ok, _ = server.start()
    assert ok
    client = LanClient()
    host_session = GameSession.host("tictactoe", server)
    client_session = GameSession.join("tictactoe", client)

    try:
        cok, _ = client.connect("127.0.0.1", port=server.actual_port, player_name="P2")
        assert cok
        assert _wait_until(lambda: (host_session.poll() or True) and (client_session.poll() or True) and len(host_session.players) == 2)

        host_game = TicTacToeGame(None, host_session, None)
        host_session.start_lan_match(host_game)
        assert _wait_until(lambda: (client_session.poll() or True) and client_session.game_started)

        # Host shuts down mid-game -> Client sees clean disconnect without crash
        host_session.close()
        assert _wait_until(lambda: (client_session.poll() or True) and client_session.disconnected)
    finally:
        client_session.close()
        host_session.close()
