"""Local JSON persistence for user settings and 3-character arcade High Scores."""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

_LOGGER = logging.getLogger("xochipilli")


def get_fallback_save_dir() -> Path:
    """Return user-writable fallback directory under %APPDATA%\\Xochipilli."""
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / "Xochipilli"


def resolve_primary_save_dir() -> Path:
    """Return persistent save_data directory next to .exe when frozen, or project root in dev."""
    if getattr(sys, "frozen", False):
        return Path(os.path.join(os.path.dirname(sys.executable), "save_data"))
    return Path(__file__).resolve().parent.parent / "save_data"


def resolve_save_dir() -> Path:
    """Resolve and ensure a writable save directory, falling back to %APPDATA%\\Xochipilli."""
    primary = resolve_primary_save_dir()
    try:
        primary.mkdir(parents=True, exist_ok=True)
        return primary
    except OSError as exc:
        _LOGGER.warning("Cannot create primary save_dir %s (%s); falling back to APPDATA", primary, exc)
        fallback = get_fallback_save_dir()
        try:
            fallback.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        return fallback


DEFAULT_SETTINGS: dict[str, Any] = {
    "lang": "vi",
    "crt": True,
    "muted": False,
    "player_name": "PLAYER",
    "last_ip": "127.0.0.1",
    "last_port": 5555,
}


def sanitize_initials(initials: str) -> str:
    """Sanitize arcade high-score initials to 3 uppercase alphanumeric characters."""
    cleaned = "".join(ch for ch in initials.upper() if ch.isalnum())[:3]
    return (cleaned + "AAA")[:3]


class StorageManager:
    """Loads and saves settings and per-game top high scores to local JSON."""

    def __init__(self, filepath: Path | str | None = None) -> None:
        self._allow_fallback = filepath is None
        if filepath is not None and Path(filepath).suffix.lower() == ".json":
            self._dir_mode = False
            self.filepath = Path(filepath)
            self.save_dir = self.filepath.parent
            self.settings_path = self.filepath
            self.highscores_path = self.filepath
        else:
            self._dir_mode = True
            self.save_dir = resolve_save_dir() if filepath is None else Path(filepath)
            self.settings_path = self.save_dir / "settings.json"
            self.highscores_path = self.save_dir / "highscores.json"
            self.filepath = self.settings_path

        self.data: dict[str, Any] = {
            "settings": dict(DEFAULT_SETTINGS),
            "high_scores": {},
        }
        self.load()

    def _merge_raw(self, raw: Any) -> None:
        if not isinstance(raw, dict):
            return
        if isinstance(raw.get("settings"), dict):
            settings = dict(DEFAULT_SETTINGS)
            settings.update(raw["settings"])
            self.data["settings"] = settings
        if isinstance(raw.get("high_scores"), dict):
            self.data["high_scores"] = raw["high_scores"]

    def load(self) -> None:
        if not self._dir_mode:
            if not self.filepath.exists():
                return
            try:
                raw = json.loads(self.filepath.read_text(encoding="utf-8"))
                self._merge_raw(raw)
            except Exception:
                pass
            return

        has_settings = self.settings_path.exists()
        has_scores = self.highscores_path.exists()

        if has_settings:
            try:
                raw_settings = json.loads(self.settings_path.read_text(encoding="utf-8"))
                if isinstance(raw_settings, dict):
                    settings = dict(DEFAULT_SETTINGS)
                    if isinstance(raw_settings.get("settings"), dict):
                        settings.update(raw_settings["settings"])
                    else:
                        settings.update(raw_settings)
                    self.data["settings"] = settings
            except Exception:
                pass

        if has_scores:
            try:
                raw_scores = json.loads(self.highscores_path.read_text(encoding="utf-8"))
                if isinstance(raw_scores, dict):
                    if isinstance(raw_scores.get("high_scores"), dict):
                        self.data["high_scores"] = raw_scores["high_scores"]
                    else:
                        self.data["high_scores"] = raw_scores
            except Exception:
                pass

        if not has_settings and not has_scores:
            if not getattr(sys, "frozen", False):
                legacy_path = Path(__file__).resolve().parent.parent / "save_data.json"
                if legacy_path.exists():
                    try:
                        raw = json.loads(legacy_path.read_text(encoding="utf-8"))
                        self._merge_raw(raw)
                    except Exception:
                        pass
            self.save()

    def _write_dir_files(self) -> None:
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path.write_text(
            json.dumps(self.data["settings"], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        self.highscores_path.write_text(
            json.dumps(self.data["high_scores"], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def save(self) -> None:
        if not self._dir_mode:
            try:
                self.filepath.parent.mkdir(parents=True, exist_ok=True)
                self.filepath.write_text(
                    json.dumps(self.data, indent=2, ensure_ascii=False),
                    encoding="utf-8",
                )
            except Exception as exc:
                _LOGGER.warning("Failed to save %s: %s", self.filepath, exc)
            return

        try:
            self._write_dir_files()
        except OSError as exc:
            _LOGGER.warning("Failed to write save_data in %s: %s", self.save_dir, exc)
            if not self._allow_fallback:
                return
            fallback = get_fallback_save_dir()
            if fallback == self.save_dir:
                return
            self.save_dir = fallback
            self.settings_path = self.save_dir / "settings.json"
            self.highscores_path = self.save_dir / "highscores.json"
            self.filepath = self.settings_path
            try:
                self._write_dir_files()
            except OSError as exc2:
                _LOGGER.warning("Failed fallback save in %s: %s", self.save_dir, exc2)

    def get_setting(self, key: str, default: Any = None) -> Any:
        return self.data["settings"].get(key, default)

    def set_setting(self, key: str, value: Any, auto_save: bool = True) -> None:
        self.data["settings"][key] = value
        if auto_save:
            self.save()

    def get_high_scores(self, game_id: str, limit: int = 5) -> list[dict[str, Any]]:
        entries = list(self.data["high_scores"].get(game_id, []))
        entries.sort(key=lambda item: item.get("score", 0), reverse=True)
        return entries[:limit]

    def is_high_score(self, game_id: str, score: int, limit: int = 5) -> bool:
        if score <= 0:
            return False
        entries = self.get_high_scores(game_id, limit=limit)
        if len(entries) < limit:
            return True
        return score > entries[-1].get("score", 0)

    def add_high_score(
        self,
        game_id: str,
        initials: str,
        score: int,
        meta: str = "",
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        entries = list(self.data["high_scores"].get(game_id, []))
        entries.append(
            {
                "initials": sanitize_initials(initials),
                "score": int(score),
                "meta": str(meta),
            }
        )
        entries.sort(key=lambda item: item.get("score", 0), reverse=True)
        trimmed = entries[:limit]
        self.data["high_scores"][game_id] = trimmed
        self.save()
        return trimmed

    def get_best_score(self, game_id: str) -> dict[str, Any] | None:
        entries = self.get_high_scores(game_id, limit=1)
        return entries[0] if entries else None

    def get_total_records_count(self) -> int:
        return sum(len(v) for v in self.data["high_scores"].values() if isinstance(v, list))

    def get_games_with_records_count(self) -> int:
        return sum(1 for v in self.data["high_scores"].values() if isinstance(v, list) and len(v) > 0)
