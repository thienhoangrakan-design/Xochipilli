"""Main Application loop, Scene Manager, 640x360 nearest-neighbor scaling & CRT overlay."""

from __future__ import annotations

import pygame

from core.audio import ChiptuneSynth
from core.base_game import GameRegistry
from core.fonts import FontManager
from core.i18n import I18N
from core.pixel_art import AZTEC_MASK_MATRIX, compile_matrix, make_crt_overlay
from core.storage import StorageManager

VIRTUAL_W = 640
VIRTUAL_H = 360
DEFAULT_WIN_W = 1280
DEFAULT_WIN_H = 720
FPS = 60


class BaseScene:
    """Abstract UI/Game scene managed by App."""

    def __init__(self, app: App) -> None:
        self.app = app

    def on_enter(self) -> None:
        pass

    def on_exit(self) -> None:
        pass

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        pass


class App:
    """Core Xochipilli application with strict integer nearest-neighbor scaling."""

    def __init__(self, storage_path: str | None = None) -> None:
        pygame.init()
        self.storage = StorageManager(storage_path)
        self.i18n = I18N(lang=self.storage.get_setting("lang", "vi"))
        self.fonts = FontManager()
        self.audio = ChiptuneSynth(muted=bool(self.storage.get_setting("muted", False)))
        self.crt_enabled: bool = bool(self.storage.get_setting("crt", True))

        self.fullscreen: bool = False
        self.windowed_size: tuple[int, int] = (DEFAULT_WIN_W, DEFAULT_WIN_H)
        self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        pygame.display.set_caption("XOCHIPILLI — Retro Arcade Tabletop")
        try:
            pygame.display.set_icon(compile_matrix(AZTEC_MASK_MATRIX, scale=2))
        except Exception:
            pass

        self.virtual_surface = pygame.Surface((VIRTUAL_W, VIRTUAL_H))
        self.crt_overlay = make_crt_overlay(VIRTUAL_W, VIRTUAL_H)

        from games.registry import build_game_registry

        self.registry: GameRegistry = build_game_registry()
        self.scene: BaseScene | None = None
        self.clock = pygame.time.Clock()
        self.running = False
        self._trans_timer: float = 0.0
        self._trans_duration: float = 0.18
        self._trans_snapshot: pygame.Surface | None = None

        # Cached display transform metrics (x_offset, y_offset, scaled_w, scaled_h)
        self._viewport: tuple[int, int, int, int] = (0, 0, DEFAULT_WIN_W, DEFAULT_WIN_H)
        self._update_viewport()

    def _update_viewport(self) -> None:
        win_w, win_h = self.screen.get_size()
        scale_int = min(win_w // VIRTUAL_W, win_h // VIRTUAL_H)
        if scale_int >= 1:
            dst_w = VIRTUAL_W * scale_int
            dst_h = VIRTUAL_H * scale_int
        else:
            # Window smaller than 640x360: preserve 16:9 aspect ratio with nearest-neighbor
            ratio = min(win_w / VIRTUAL_W, win_h / VIRTUAL_H)
            dst_w = max(1, int(VIRTUAL_W * ratio))
            dst_h = max(1, int(VIRTUAL_H * ratio))
        ox = (win_w - dst_w) // 2
        oy = (win_h - dst_h) // 2
        self._viewport = (ox, oy, dst_w, dst_h)

    def window_to_virtual(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Convert window mouse coordinates into clamped 640x360 virtual coordinates."""
        ox, oy, dst_w, dst_h = self._viewport
        vx = int((pos[0] - ox) * VIRTUAL_W / max(1, dst_w))
        vy = int((pos[1] - oy) * VIRTUAL_H / max(1, dst_h))
        vx = max(0, min(VIRTUAL_W - 1, vx))
        vy = max(0, min(VIRTUAL_H - 1, vy))
        return (vx, vy)

    def is_in_viewport(self, pos: tuple[int, int]) -> bool:
        ox, oy, dst_w, dst_h = self._viewport
        return ox <= pos[0] < ox + dst_w and oy <= pos[1] < oy + dst_h

    def _translate_event(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type in (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            data = dict(event.dict)
            data["pos"] = self.window_to_virtual(event.pos)
            data["in_viewport"] = self.is_in_viewport(event.pos)
            return pygame.event.Event(event.type, data)
        return event

    def change_scene(self, new_scene: BaseScene, transition: bool = True) -> None:
        if self.scene is not None:
            if transition:
                self._trans_snapshot = self.virtual_surface.copy()
                self._trans_timer = self._trans_duration
            self.scene.on_exit()
        self.scene = new_scene
        self.scene.on_enter()

    def toggle_crt(self) -> bool:
        self.crt_enabled = not self.crt_enabled
        self.storage.set_setting("crt", self.crt_enabled)
        self.audio.play("click")
        return self.crt_enabled

    def toggle_mute(self) -> bool:
        muted = self.audio.toggle_mute()
        self.storage.set_setting("muted", muted)
        if not muted:
            self.audio.play("click")
        return muted

    def toggle_lang(self) -> str:
        lang = self.i18n.toggle_lang()
        self.storage.set_setting("lang", lang)
        self.audio.play("click")
        return lang

    def toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.windowed_size = self.screen.get_size()
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(self.windowed_size, pygame.RESIZABLE)
        self._update_viewport()

    def render_frame(self) -> None:
        """Draw the active scene onto virtual_surface and scale cleanly to screen."""
        if self.scene is not None:
            self.scene.draw(self.virtual_surface)
        if self._trans_timer > 0.0 and self._trans_snapshot is not None:
            frac = max(0.0, min(1.0, self._trans_timer / self._trans_duration))
            band_h = 12
            slice_h = max(1, int(round(band_h * frac)))
            for by in range(0, VIRTUAL_H, band_h):
                src_rect = pygame.Rect(0, by, VIRTUAL_W, min(slice_h, VIRTUAL_H - by))
                self.virtual_surface.blit(self._trans_snapshot, (0, by), src_rect)
        if self.crt_enabled:
            self.virtual_surface.blit(self.crt_overlay, (0, 0))

        self.screen.fill((0, 0, 0))
        ox, oy, dst_w, dst_h = self._viewport
        # Strict Nearest-Neighbor scaling (never smoothscale)
        scaled = pygame.transform.scale(self.virtual_surface, (dst_w, dst_h))
        self.screen.blit(scaled, (ox, oy))
        pygame.display.flip()

    def run(self, max_frames: int | None = None) -> None:
        self.running = True
        frames = 0
        try:
            while self.running:
                dt = min(0.05, self.clock.tick(FPS) / 1000.0)
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        self.running = False
                        break
                    if event.type == pygame.VIDEORESIZE and not self.fullscreen:
                        w = max(320, event.w)
                        h = max(180, event.h)
                        self.windowed_size = (w, h)
                        self.screen = pygame.display.set_mode((w, h), pygame.RESIZABLE)
                        self._update_viewport()
                        continue
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_F11 or (
                            event.key == pygame.K_RETURN and (event.mod & pygame.KMOD_ALT)
                        ):
                            self.toggle_fullscreen()
                            continue
                        if event.key == pygame.K_F2:
                            self.toggle_crt()
                            continue
                        if event.key == pygame.K_F3:
                            self.toggle_mute()
                            continue
                        if event.key == pygame.K_F4:
                            self.toggle_lang()
                            continue

                    if self.scene is not None:
                        self.scene.handle_event(self._translate_event(event))

                if not self.running:
                    break

                if self.scene is not None:
                    self.scene.update(dt)
                if self._trans_timer > 0.0:
                    self._trans_timer = max(0.0, self._trans_timer - dt)
                    if self._trans_timer == 0.0:
                        self._trans_snapshot = None

                self.render_frame()
                frames += 1
                if max_frames is not None and frames >= max_frames:
                    self.running = False
        finally:
            if self.scene is not None:
                self.scene.on_exit()
            pygame.quit()
