"""Entry point for Xochipilli — 20 Retro Arcade Board & Tabletop Games."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.app import App
from core.storage import resolve_save_dir
from net.session import GameSession
from ui.highscore_screen import HallOfFameScreen
from ui.hub_screen import HubScreen
from ui.lobby_screen import LobbyScreen
from ui.title_screen import TitleScreen
from ui.widgets import GameScreen


def _configure_noconsole_io_and_logging() -> logging.Logger:
    """Ensure stdout/stderr are safe under --noconsole and attach file logging."""
    had_stderr = sys.stderr is not None
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    logger = logging.getLogger("xochipilli")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
        try:
            log_path = resolve_save_dir() / "xochipilli.log"
            fh = logging.FileHandler(log_path, mode="a", encoding="utf-8")
            fh.setFormatter(fmt)
            logger.addHandler(fh)
        except OSError:
            pass
        if had_stderr:
            sh = logging.StreamHandler()
            sh.setFormatter(fmt)
            logger.addHandler(sh)
    return logger


def run_smoke_test() -> int:
    """Render and step every Phase 1-5 screen & all 20 games to verify startup health."""
    logger = logging.getLogger("xochipilli")
    app = App()
    try:
        app.change_scene(TitleScreen(app))
        app.render_frame()
        app.scene.update(0.05)

        app.change_scene(HubScreen(app))
        app.render_frame()
        app.scene.update(0.05)

        app.change_scene(HallOfFameScreen(app))
        app.render_frame()
        app.scene.update(0.05)

        for meta in app.registry.all_games():
            assert meta.implemented and meta.game_cls is not None
            lobby = LobbyScreen(app, meta)
            app.change_scene(lobby)
            app.render_frame()
            lobby.update(0.05)

            session = GameSession.offline(meta.id, difficulty="hard")
            game = meta.game_cls(app, session, meta)
            app.change_scene(GameScreen(app, meta, session, game))
            app.render_frame()
            app.scene.update(0.05)

            # Verify instant VI <-> EN switch renders cleanly without error
            app.toggle_lang()
            app.render_frame()
            app.toggle_lang()
            app.render_frame()

        summary = (
            f"SMOKE_OK font={app.fonts.font_path} "
            f"audio={app.audio.available} "
            f"games={len(app.registry.all_games())}"
        )
        logger.info(summary)
        try:
            if sys.stdout is not None and not getattr(sys.stdout, "closed", False):
                print(summary)
        except OSError:
            pass
        return 0
    finally:
        if app.scene is not None:
            app.scene.on_exit()
        import pygame

        pygame.quit()


def main(argv: list[str] | None = None) -> int:
    logger = _configure_noconsole_io_and_logging()
    parser = argparse.ArgumentParser(description="Xochipilli Retro Arcade")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run non-interactive startup & screen render verification and exit.",
    )
    args = parser.parse_args(argv)
    try:
        if args.smoke_test:
            return run_smoke_test()

        app = App()
        app.change_scene(TitleScreen(app))
        app.run()
        return 0
    except Exception:
        logger.exception("Unhandled fatal error in Xochipilli")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
