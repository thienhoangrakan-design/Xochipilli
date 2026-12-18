"""Release compatibility tests for frozen storage, fonts, audio fallback, LAN port handling, and ICO builder."""

from __future__ import annotations

import os
import struct
import sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from core.audio import ChiptuneSynth
from core.fonts import FontManager
from core.storage import StorageManager, resolve_primary_save_dir
from net.server import LanHostServer
from tools.build_release import generate_xochipilli_ico


def test_frozen_storage_uses_exe_save_data_and_never_meipass(monkeypatch, tmp_path):
    fake_exe_dir = tmp_path / "app_dir"
    fake_meipass = tmp_path / "_MEI9999"
    fake_exe_dir.mkdir()
    fake_meipass.mkdir()

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(fake_exe_dir / "Xochipilli.exe"))
    monkeypatch.setattr(sys, "_MEIPASS", str(fake_meipass), raising=False)

    primary = resolve_primary_save_dir()
    assert primary == fake_exe_dir / "save_data"
    assert str(fake_meipass) not in str(primary)

    st = StorageManager()
    assert st.save_dir == fake_exe_dir / "save_data"
    assert st.settings_path.is_file()
    assert st.highscores_path.is_file()

    st.set_setting("lang", "en")
    st.add_high_score("tictactoe", "vn1", 9, meta="WIN")

    st2 = StorageManager()
    assert st2.get_setting("lang") == "en"
    assert st2.get_high_scores("tictactoe")[0]["score"] == 9


def test_storage_falls_back_to_appdata_when_primary_unwritable(monkeypatch, tmp_path):
    appdata_dir = tmp_path / "appdata"
    monkeypatch.setenv("APPDATA", str(appdata_dir))

    unwritable_primary = tmp_path / "locked_dir" / "save_data"
    monkeypatch.setattr("core.storage.resolve_save_dir", lambda: unwritable_primary)

    original_write = StorageManager._write_dir_files

    def _fail_locked_write(self):
        if self.save_dir == unwritable_primary:
            raise PermissionError("read-only location")
        return original_write(self)

    monkeypatch.setattr(StorageManager, "_write_dir_files", _fail_locked_write)

    st = StorageManager()
    assert st.save_dir == appdata_dir / "Xochipilli"
    assert st.settings_path.is_file()
    assert st.highscores_path.is_file()


def test_font_manager_resolves_font_and_renders_vietnamese():
    pygame.init()
    try:
        fm = FontManager()
        assert fm.font_path is not None
        surf = fm.render("Cờ Gánh — Tiếng Việt 100%", size="md")
        assert surf.get_width() > 20 and surf.get_height() > 6
    finally:
        pygame.quit()


def test_audio_synth_survives_mixer_failure(monkeypatch):
    def _boom(*args, **kwargs):
        raise pygame.error("No audio device")

    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", _boom)

    synth = ChiptuneSynth(muted=False)
    assert synth.available is False
    synth.play("coin")
    synth.play_impact("clack", 120.0)


def test_server_busy_port_and_fallback():
    s1 = LanHostServer("R1", "tictactoe", port=0, enable_discovery=False)
    ok1, err1 = s1.start()
    assert ok1, err1
    busy_port = s1.actual_port

    try:
        s2 = LanHostServer("R2", "tictactoe", port=busy_port, enable_discovery=False)
        ok2, err2 = s2.start(allow_port_fallback=False)
        assert not ok2 and err2

        s3 = LanHostServer("R3", "tictactoe", port=busy_port, enable_discovery=False)
        ok3, err3 = s3.start(allow_port_fallback=True)
        assert ok3, err3
        assert s3.actual_port != busy_port
        s3.stop()
    finally:
        s1.stop()


def test_procedural_ico_generation(tmp_path):
    ico_path = tmp_path / "xochipilli.ico"
    out = generate_xochipilli_ico(ico_path)
    assert out == ico_path
    data = ico_path.read_bytes()

    reserved, ico_type, count = struct.unpack_from("<HHH", data, 0)
    assert reserved == 0
    assert ico_type == 1
    assert count == 3

    sizes = []
    for idx in range(count):
        w, h, _cc, _res, planes, bpp, size_bytes, offset = struct.unpack_from(
            "<BBBBHHII", data, 6 + idx * 16
        )
        sizes.append((256 if w == 0 else w, 256 if h == 0 else h))
        assert planes == 1 and bpp == 32
        assert data[offset : offset + 8] == b"\x89PNG\r\n\x1a\n"
        assert size_bytes > 50

    assert sizes == [(32, 32), (64, 64), (256, 256)]
