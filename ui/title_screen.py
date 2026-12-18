"""Title Screen featuring the procedural Aztec Neon Flower Mask & INSERT COIN."""

from __future__ import annotations

import math
import random

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W, BaseScene
from core.palette import (
    ARCADE_MAGENTA,
    ARCADE_VOID,
    COIN_GOLD,
    CRISP_WHITE,
    CRT_SLATE,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    INK_BLACK,
    LASER_GREEN,
    NEON_PURPLE,
    dim_color,
)
from core.pixel_art import AZTEC_MASK_MATRIX, ParticleSystem, compile_matrix, draw_panel
from ui.widgets import PixelButton


class TitleScreen(BaseScene):
    """Retro Coin-Op Attract Screen transitioning into the 20-game Hub."""

    def __init__(self, app) -> None:
        super().__init__(app)
        self.time = 0.0
        self.transitioning = False
        self.transition_timer = 0.0
        self.mask_sprite = compile_matrix(AZTEC_MASK_MATRIX, scale=4)  # 96x96 crisp pixel art
        self.particles = ParticleSystem()

        rng = random.Random(1985)
        self.stars = [
            [rng.randint(0, VIRTUAL_W - 1), rng.randint(0, 210), rng.choice([12.0, 22.0, 36.0]), rng.choice([CRISP_WHITE, ELECTRIC_CYAN, NEON_PURPLE])]
            for _ in range(42)
        ]

        self.btn_crt = PixelButton((462, 8, 56, 20), "", app.toggle_crt, font_size="xs")
        self.btn_sfx = PixelButton((522, 8, 56, 20), "", app.toggle_mute, font_size="xs")
        self.btn_lang = PixelButton((582, 8, 48, 20), "", app.toggle_lang, hover_border=COIN_GOLD, font_size="xs")

    def _trigger_coin(self) -> None:
        if self.transitioning:
            return
        self.transitioning = True
        self.transition_timer = 0.36
        self.app.audio.play("coin")
        self.particles.emit_burst(
            VIRTUAL_W // 2,
            262,
            colors=[COIN_GOLD, ELECTRIC_CYAN, ARCADE_MAGENTA, LASER_GREEN],
            count=36,
            speed=135.0,
            life=0.6,
            size=3,
        )

    def handle_event(self, event: pygame.event.Event) -> None:
        for btn in (self.btn_crt, self.btn_sfx, self.btn_lang):
            if btn.handle_event(event, audio=self.app.audio):
                return

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.app.running = False
                return
            self._trigger_coin()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._trigger_coin()

    def update(self, dt: float) -> None:
        self.time += dt
        self.particles.update(dt)
        for star in self.stars:
            star[0] = (star[0] - star[2] * dt) % VIRTUAL_W

        if self.transitioning:
            self.transition_timer -= dt
            if self.transition_timer <= 0:
                from ui.hub_screen import HubScreen

                self.app.change_scene(HubScreen(self.app))

    def _draw_perspective_grid(self, surface: pygame.Surface) -> None:
        horizon_y = 225
        pygame.draw.rect(surface, DEEP_CABINET, (0, horizon_y, VIRTUAL_W, VIRTUAL_H - horizon_y))
        pygame.draw.line(surface, ARCADE_MAGENTA, (0, horizon_y), (VIRTUAL_W, horizon_y), 1)
        # Perspective radial lines
        cx = VIRTUAL_W // 2
        for i in range(-10, 11):
            bx = cx + i * 54
            tx = cx + i * 16
            pygame.draw.line(surface, CRT_SLATE, (tx, horizon_y), (bx, VIRTUAL_H), 1)
        # Scrolling horizontal grid bars
        scroll = (self.time * 0.9) % 1.0
        for row in range(8):
            t = (row + scroll) / 8.0
            y = int(horizon_y + (t * t) * (VIRTUAL_H - horizon_y))
            pygame.draw.line(surface, CRT_SLATE, (0, y), (VIRTUAL_W, y), 1)

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(ARCADE_VOID)
        for sx, sy, _, col in self.stars:
            surface.set_at((int(sx), int(sy)), col)
        self._draw_perspective_grid(surface)

        t = self.app.i18n.t
        # Top-right quick settings
        self.btn_crt.active = self.app.crt_enabled
        self.btn_crt.draw(surface, self.app.fonts, label_override=t("hud.crt_on") if self.app.crt_enabled else t("hud.crt_off"))
        self.btn_sfx.active = not self.app.audio.muted
        self.btn_sfx.draw(surface, self.app.fonts, label_override=t("hud.sfx_off") if self.app.audio.muted else t("hud.sfx_on"))
        self.btn_lang.draw(surface, self.app.fonts, label_override=t("hud.lang"))

        # Aztec Neon Flower Mask with gentle bob & glow ring
        bob_y = int(math.sin(self.time * 2.6) * 4)
        mask_rect = self.mask_sprite.get_rect(center=(VIRTUAL_W // 2, 102 + bob_y))
        glow_box = mask_rect.inflate(16, 16)
        pulse_col = ELECTRIC_CYAN if int(self.time * 4) % 2 == 0 else ARCADE_MAGENTA
        pygame.draw.rect(surface, dim_color(pulse_col, 0.35), glow_box, 2)
        surface.blit(self.mask_sprite, mask_rect)

        # Neon Pixel Title
        self.app.fonts.draw_text(
            surface,
            "XOCHIPILLI",
            (VIRTUAL_W // 2 + 2, 174 + 2),
            size="xxl",
            color=ARCADE_MAGENTA,
            bold=True,
            align="center",
            shadow_color=INK_BLACK,
        )
        self.app.fonts.draw_text(
            surface,
            "XOCHIPILLI",
            (VIRTUAL_W // 2, 174),
            size="xxl",
            color=COIN_GOLD,
            bold=True,
            align="center",
            shadow_color=None,
        )
        self.app.fonts.draw_text(
            surface,
            t("app.subtitle"),
            (VIRTUAL_W // 2, 200),
            size="sm",
            color=ELECTRIC_CYAN,
            bold=True,
            align="center",
        )

        # Blinking INSERT COIN banner
        blink_on = self.transitioning or (int(self.time * 2.8) % 2 == 0)
        coin_box = pygame.Rect(164, 244, 312, 34)
        draw_panel(
            surface,
            coin_box,
            fill=DEEP_CABINET,
            border=COIN_GOLD if blink_on else CRT_SLATE,
            accent=LASER_GREEN if self.transitioning else None,
        )
        if blink_on:
            self.app.fonts.draw_text(
                surface,
                t("title.insert_coin"),
                (VIRTUAL_W // 2, 256),
                size="md",
                color=COIN_GOLD,
                bold=True,
                align="center",
            )
        self.app.fonts.draw_text(
            surface,
            t("title.press_hint"),
            (VIRTUAL_W // 2, 270),
            size="xs",
            color=CRISP_WHITE,
            align="center",
        )

        self.app.fonts.draw_text(
            surface,
            t("title.footer"),
            (VIRTUAL_W // 2, 340),
            size="xs",
            color=dim_color(CRISP_WHITE, 0.7),
            align="center",
        )
        self.particles.draw(surface)
