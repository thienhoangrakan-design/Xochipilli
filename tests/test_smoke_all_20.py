"""Full-portfolio smoke tests across all 20 Xochipilli games, i18n parity, JSON state & Arcade UI."""

from __future__ import annotations

import json
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.app import App
from core.fonts import FontManager
from core.i18n import I18N, TRANSLATIONS
from games.registry import build_game_registry
from net.session import GameSession
from ui.highscore_screen import HallOfFameScreen
from ui.hub_screen import HubScreen
from ui.lobby_screen import LobbyScreen
from ui.title_screen import TitleScreen
from ui.widgets import GameScreen, HighScoreModal


def test_all_20_games_unlocked_json_state_and_headless_render():
    reg = build_game_registry()
    all_games = reg.all_games()
    assert len(all_games) == 20
    assert reg.implemented_count() == 20

    # 100% VI/EN key parity & no empty translations
    vi_keys = set(TRANSLATIONS["vi"].keys())
    en_keys = set(TRANSLATIONS["en"].keys())
    assert vi_keys == en_keys, f"Mismatch: {vi_keys ^ en_keys}"
    for lang in ("vi", "en"):
        for k, v in TRANSLATIONS[lang].items():
            assert isinstance(v, str) and v.strip() != "", f"Empty i18n value for {lang}.{k}"

    pygame.init()
    try:
        app = App()
        fonts = FontManager()
        i18n_vi = I18N("vi")
        i18n_en = I18N("en")
        surf = pygame.Surface((640, 360))

        for meta in all_games:
            assert meta.implemented is True
            assert meta.game_cls is not None

            for lang_mgr in (i18n_vi, i18n_en):
                assert lang_mgr.t(meta.name_key) != meta.name_key
                assert lang_mgr.t(meta.desc_key) != meta.desc_key
                rules = lang_mgr.t(meta.rules_key)
                assert rules != meta.rules_key and rules != lang_mgr.t(meta.desc_key)
                wrapped = fonts.wrap_text(rules, 424, size="sm")
                assert len(wrapped) <= 12, f"{meta.id} ({lang_mgr.lang}) rules wrapped to {len(wrapped)} lines"

            seats = max(meta.min_players, min(meta.max_players, 3 if meta.id == "spyfall" else meta.min_players))
            sess = GameSession.offline(meta.id, seat_count=seats)
            game = meta.game_cls(app, sess, meta)
            game.reset(seed=42)

            # Strict JSON-serializability check of get_state_for_player
            snap = game.get_state_for_player(0)
            encoded = json.dumps(snap)
            assert isinstance(encoded, str) and len(encoded) > 2

            # Render Lobby & Game in both VI and EN
            app.i18n.set_lang("vi")
            lobby = LobbyScreen(app, meta)
            lobby.update(0.05)
            lobby.draw(surf)

            gs = GameScreen(app, meta, sess, game)
            gs.update(0.05)
            gs.draw(surf)

            app.i18n.set_lang("en")
            lobby.draw(surf)
            gs.draw(surf)

        # Verify Title, Hub, Hall of Fame, HighScoreModal, and Pixel Transition
        app.change_scene(TitleScreen(app))
        app.render_frame()
        app.change_scene(HubScreen(app))
        app.render_frame()
        app.change_scene(HallOfFameScreen(app))
        app.render_frame()

        hs = HighScoreModal(app, "tictactoe", 10, "WIN(HARD)", on_done=lambda: None)
        hs.update(0.05)
        hs.draw(surf)
    finally:
        pygame.quit()
