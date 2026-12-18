"""Unit tests for Tic-Tac-Toe, Memory, Registry, Storage, and Procedural Engine."""

from __future__ import annotations

import os
import random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.audio import ChiptuneSynth
from core.i18n import I18N
from core.palette import HEX_PALETTE, PALETTE_COLORS
from core.pixel_art import AZTEC_MASK_MATRIX, MEMORY_ICONS, compile_matrix
from core.storage import StorageManager
from games.memory import MemoryGame
from games.registry import build_game_registry
from games.tictactoe import TicTacToeGame


def test_tictactoe_rules_win_draw_and_streak():
    game = TicTacToeGame(None, None, None)

    # Reject out of turn or invalid cell
    ok, reason = game.apply_action(1, {"type": "place", "cell": 0})
    assert not ok and reason == "not_your_turn"

    ok, reason = game.apply_action(0, {"type": "place", "cell": 99})
    assert not ok and reason == "invalid_cell"

    # P0 wins diagonal [0, 4, 8]
    for pid, cell in [(0, 0), (1, 1), (0, 4), (1, 2), (0, 8)]:
        ok, err = game.apply_action(pid, {"type": "place", "cell": cell})
        assert ok, err

    assert game.is_game_over()
    assert game.get_winner() == 0
    assert game.win_line == [0, 4, 8]
    assert game.win_streak == 1
    assert game.best_streak == 1

    # Cannot play on finished board
    ok, reason = game.apply_action(1, {"type": "place", "cell": 3})
    assert not ok and reason == "game_over"

    # Draw game
    game.reset()
    draw_seq = [(0, 0), (1, 1), (0, 2), (1, 4), (0, 7), (1, 3), (0, 5), (1, 8), (0, 6)]
    for pid, cell in draw_seq:
        ok, err = game.apply_action(pid, {"type": "place", "cell": cell})
        assert ok, err
    assert game.is_game_over()
    assert game.is_draw
    assert game.get_winner() is None


def test_tictactoe_hard_bot_minimax_is_unbeatable():
    rng = random.Random(12345)

    # Test Hard Bot as O (player 1) and as X (player 0) against random opponent
    for bot_pid in (0, 1):
        for _ in range(30):
            game = TicTacToeGame(None, None, None)
            while not game.is_game_over():
                if game.turn == bot_pid:
                    action = game.get_bot_action(bot_pid, difficulty="hard")
                    assert action is not None
                    ok, _ = game.apply_action(bot_pid, action)
                    assert ok
                else:
                    empty = [i for i, v in enumerate(game.board) if v is None]
                    ok, _ = game.apply_action(1 - bot_pid, {"type": "place", "cell": rng.choice(empty)})
                    assert ok
            assert game.get_winner() != (1 - bot_pid), "Hard Minimax bot must never lose!"


def test_tictactoe_easy_bot_makes_valid_moves():
    game = TicTacToeGame(None, None, None)
    game.apply_action(0, {"type": "place", "cell": 4})
    action = game.get_bot_action(1, difficulty="easy")
    assert action is not None
    ok, _ = game.apply_action(1, action)
    assert ok


def test_memory_match_mismatch_anti_cheat_and_ai():
    game = MemoryGame(None, None, None)
    game.reset(seed=2026)

    # 8 pairs -> 16 cards
    assert len(game._deck) == 16
    assert len(set(game._deck)) == 8

    # Anti-cheat view initially hides everything
    view = game.get_state_for_player(1)
    assert all(c is None for c in view["cards"])

    # Find a matching pair and a mismatching pair from authoritative _deck
    first_icon = game._deck[0]
    match_idx = next(i for i in range(1, 16) if game._deck[i] == first_icon)
    mismatch_idx = next(i for i in range(1, 16) if game._deck[i] != first_icon)

    # Test mismatch -> enters resolving, flips back, switches turn
    assert game.apply_action(0, {"type": "flip", "index": 0})[0]
    assert game.apply_action(0, {"type": "flip", "index": mismatch_idx})[0]
    assert game.phase == "resolving"
    assert game.turn == 0
    # Client view only exposes the 2 currently revealed cards
    view_res = game.get_state_for_player(1)
    assert view_res["cards"][0] == game._deck[0]
    assert view_res["cards"][mismatch_idx] == game._deck[mismatch_idx]
    assert sum(1 for c in view_res["cards"] if c is not None) == 2

    # Resolving hides them again and passes turn to player 1
    assert game.resolve_pending()
    assert game.phase == "picking"
    assert game.turn == 1
    assert all(c is None for c in game.get_state_for_player(1)["cards"])

    # Test match -> P1 scores +1 and keeps turn
    assert game.apply_action(1, {"type": "flip", "index": 0})[0]
    assert game.apply_action(1, {"type": "flip", "index": match_idx})[0]
    assert game.matched[0] and game.matched[match_idx]
    assert game.scores[1] == 1
    assert game.turn == 1  # keeps turn on match

    # Hard bot should find a known pair if seeded into memory
    rem_a = next(i for i in range(16) if not game.matched[i])
    rem_b = next(i for i in range(16) if i != rem_a and not game.matched[i] and game._deck[i] == game._deck[rem_a])
    game.bot_memory[rem_a] = game._deck[rem_a]
    game.bot_memory[rem_b] = game._deck[rem_b]
    act1 = game.get_bot_action(1, difficulty="hard")
    assert act1 is not None and act1["index"] in (rem_a, rem_b)


def test_registry_20_games_palette_i18n_storage_and_procedural():
    # 16 palette colors defined
    assert len(HEX_PALETTE) == 16
    assert len(PALETTE_COLORS) == 16

    # 20 games across 4 shelves, at least 2 implemented since Phase 1
    reg = build_game_registry()
    all_games = reg.all_games()
    assert len(all_games) == 20
    assert reg.implemented_count() >= 2
    assert len(reg.get_by_shelf(1)) == 8
    assert len(reg.get_by_shelf(2)) == 6
    assert len(reg.get_by_shelf(3)) == 3
    assert len(reg.get_by_shelf(4)) == 3

    # Every game has both VI and EN translations and valid 16x16 icon matrix
    i18n_vi = I18N("vi")
    i18n_en = I18N("en")
    for meta in all_games:
        assert i18n_vi.t(meta.name_key) != meta.name_key
        assert i18n_en.t(meta.name_key) != meta.name_key
        assert i18n_vi.t(meta.desc_key) != meta.desc_key
        assert i18n_en.t(meta.desc_key) != meta.desc_key
        assert len(meta.icon_matrix) == 16
        assert all(len(row) == 16 for row in meta.icon_matrix)

    # Procedural surfaces & synth under dummy SDL
    pygame.init()
    try:
        mask = compile_matrix(AZTEC_MASK_MATRIX, scale=2)
        assert mask.get_size() == (48, 48)
        assert len(MEMORY_ICONS) == 8
        synth = ChiptuneSynth(muted=False)
        synth.play("coin")
    finally:
        pygame.quit()


def test_storage_high_scores_and_settings(tmp_path):
    save_file = tmp_path / "save_data.json"
    st = StorageManager(save_file)
    st.set_setting("lang", "en")
    st.add_high_score("tictactoe", "abcxyz", 5, meta="WIN(HARD)")
    st.add_high_score("tictactoe", "p1", 2, meta="WIN(EASY)")

    st2 = StorageManager(save_file)
    assert st2.get_setting("lang") == "en"
    scores = st2.get_high_scores("tictactoe")
    assert len(scores) == 2
    assert scores[0]["initials"] == "ABC"
    assert scores[0]["score"] == 5
    assert scores[1]["initials"] == "P1A"
