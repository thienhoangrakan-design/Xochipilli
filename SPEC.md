# XOCHIPILLI — Master Design Specification (5 Phases)

**Xochipilli** is a PC desktop collection of **20 Retro Arcade (80s–90s Coin-Op) board & tabletop games** built in **Python (`pygame-ce`)**, featuring 100% procedural pixel art, 100% procedural 8-bit chiptune audio, bilingual Vietnamese/English (`i18n`) support, Offline Bot play, and Authoritative Host–Client LAN/Direct IP multiplayer.

---

## 1. Core Architectural Pillars (Non-Negotiable)

1. **100% Procedural Assets**:
   - **Zero external images, spritesheets, or audio files**.
   - Pixel sprites are compiled at startup from character matrices (`core/pixel_art.py:compile_matrix`) into `pygame.Surface` using nearest-neighbor scaling only.
   - Sound effects are mathematically synthesized at startup (`core/audio.py:ChiptuneSynth`) with pure Python `math` + `array` into `pygame.mixer.Sound`.
2. **Display & Retro CRT Rendering**:
   - Fixed virtual canvas: **`640x360`** (16:9).
   - Default window: **`1280x720`** (2x scale), resizable & fullscreen (`F11` / `Alt+Enter`).
   - **Strict Integer Nearest-Neighbor Scaling** (`pygame.transform.scale` only — **never** `smoothscale`), centered with black letterboxing on non-16:9 displays.
   - Toggleable **CRT Scanline + Vignette** overlay (`F2` or HUD `[CRT]` button).
3. **Retro Arcade 16-Color Palette (`core/palette.py`)**:
   - `ARCADE_VOID` `#0B0A1A` | `DEEP_CABINET` `#1B1938` | `CRT_SLATE` `#35345C` | `ELECTRIC_CYAN` `#00E5FF`
   - `ARCADE_MAGENTA` `#FF2E88` | `COIN_GOLD` `#FFD300` | `LASER_GREEN` `#2EE66B` | `DANGER_RED` `#FF3B30`
   - `NEON_ORANGE` `#FF7A00` | `NEON_PURPLE` `#9D4EDD` | `RETRO_FELT` `#134E3A` | `RETRO_ICE` `#2A5C82`
   - `RETRO_WOOD` `#7C4D3A` | `PARCHMENT` `#E8DEC8` | `CRISP_WHITE` `#F4F6FF` | `INK_BLACK` `#14121D`
4. **Instant Bilingual `i18n` (`vi` / `en`)**:
   - All UI text, cabinet descriptions, status banners, and quick-rules modals resolve dynamically through `core/i18n.py`.
   - Switching language (`F4` or HUD `[VI/EN]`) takes effect immediately without restart.
   - `core/fonts.py` prioritizes `Consolas -> DejaVu Sans Mono -> Segoe UI -> Arial` rendered with `antialias=False` for crisp Vietnamese diacritics on `640x360`.

---

## 2. Directory Layout

```text
xochipilli/
├── main.py                  # Entry point & --smoke-test runner
├── requirements.txt         # pygame-ce, pytest
├── SPEC.md                  # Master specification (this document)
├── PROGRESS.md              # Phase-by-phase progress & conventions
├── core/
│   ├── app.py               # Main loop, Scene Manager, 640x360 integer scaler, CRT overlay
│   ├── palette.py           # 16-color Retro Arcade palette & helpers
│   ├── pixel_art.py         # Sprite matrix compiler, textures, particles, screen shake
│   ├── audio.py             # Procedural 8-bit ChiptuneSynth
│   ├── fonts.py             # Crisp Vietnamese/English font manager
│   ├── i18n.py              # VI / EN dictionary
│   ├── storage.py           # Local JSON settings & 3-char High Score persistence
│   └── base_game.py         # BaseGame abstract interface + GameMeta + GameRegistry
├── net/
│   ├── protocol.py          # 4-byte length-prefixed JSON framing & PacketBuffer
│   ├── server.py            # Authoritative TCP Host server + UDP 5556 beacon
│   ├── client.py            # Non-blocking TCP Client + UDP LAN scanner
│   └── session.py           # GameSession (Offline / Host / Client unified coordinator)
├── ui/
│   ├── widgets.py           # PixelButton, TextInput, HudBar, HighScoreModal, DisconnectModal, GameScreen
│   ├── title_screen.py      # Aztec Neon Flower Mask + INSERT COIN screen
│   ├── hub_screen.py        # 4-Shelf scrollable cabinet hub (20 games)
│   ├── lobby_screen.py      # Offline Bot / Host LAN / Join LAN & Direct IP lobby
│   └── rules_modal.py       # Bilingual Quick Rules popup
├── games/
│   ├── registry.py          # Metadata & pixel icons for all 20 games
│   ├── tictactoe.py         # Pilot Game 1: Tic-Tac-Toe (Minimax + LAN)
│   └── memory.py            # Pilot Game 2: Memory 4x4 (Filtered state + LAN)
└── tests/
    ├── test_network.py      # Framing, localhost TCP Host-Client, anti-cheat filtering, disconnect
    └── test_pilot_games.py  # Logic, AI, registry, storage, procedural audio/art tests
```

---

## 3. `BaseGame` & Authoritative Network Protocol

### 3.1 `BaseGame` Contract (`core/base_game.py`)
Every game subclasses `BaseGame`, renders inside `PLAY_AREA = Rect(0, 32, 640, 328)` below the shared 32px `HudBar`, and implements:
- `reset(seed=None)`
- `apply_action(player_id, action) -> (ok: bool, reason: str)`
- `get_state_for_player(player_id) -> dict` *(MUST strip/mask opponent hidden information)*
- `apply_remote_state(state: dict)`
- `get_bot_action(player_id, difficulty) -> dict | None`
- `is_game_over() -> bool`, `get_winner() -> int | None`
- `get_bot_turn_player() -> int | None`
- `get_high_score_candidate() -> tuple[int, str] | None`
- `handle_event(event)`, `update(dt)`, `draw(surface)`

When an authoritative game updates asynchronously on a timer (e.g., `MemoryGame.resolve_pending()`), it sets `self._dirty_sync = True` so `GameScreen` calls `session.sync_all_clients()`.

### 3.2 LAN / Direct IP Protocol (`net/`)
- **Transport**: TCP (`default 5555`), framed as `[4-byte big-endian uint32 length][UTF-8 JSON]`.
- **LAN Discovery**: UDP broadcast on port `5556` (`XOCHIPILLI_LAN_V1`) every 1.0s with room metadata (`room_name`, `game_id`, `host_name`, `port`, `players`, `max_players`, `in_game`).
- **Message Types**: `HELLO`, `WELCOME`, `LOBBY_UPDATE`, `START_GAME`, `ACTION`, `STATE_UPDATE`, `ACTION_REJECTED`, `RESTART`, `PING`, `PONG`, `ERROR`, `DISCONNECT`.
- **Anti-Cheat State Filtering**: Host runs all authoritative logic and sends each connected client `game.get_state_for_player(player_id)` separately via `LanHostServer.broadcast_game_state(game)`.

---

## 4. 5-Phase Roadmap (20 Games Across 4 Shelves)

- **Phase 1 (Done)**: Core Engine, LAN/IP Networking, 4-Shelf Hub (20 cabinets registered), `Tic-Tac-Toe` (Shelf 1), `Memory` (Shelf 2), Documentation & Test Suite.
- **Phase 2 — Strategy Classics (Shelf 1)**: `Cờ Gánh`, `Nine Men's Morris`, `Hnefatafl`, `Quoridor`, `Chinese Checkers`, `Go (Weiqi)`, `Shogi`.
- **Phase 3 — Cards & Mind Games (Shelf 2)**: `Blackjack`, `Poker`, `Hanafuda (Koi-Koi)`, `Love Letter`, `Coup`.
  - **SPECIAL NOTE FOR PHASE 3 (`Blackjack` & `Poker`)**: When implementing **Blackjack** and **Poker** in Phase 3, **read (read-only — never modify the original files)** the user's legacy project at `C:\Users\ASUS\.gemini\antigravity\scratch\real-or-lies-cards` to reuse/adapt suitable card, deck, hand-evaluation, and game logic into Xochipilli's `BaseGame` contract, `get_state_for_player()` anti-cheat state filtering, and 16-color Retro Arcade visual style.
- **Phase 4 — Party & Tactics (Shelf 3)**: `Battleship`, `Monopoly`, `Spyfall / Undercover` (extending `LanHostServer` & `LobbyScreen` cleanly for 3–8 player rooms and hidden roles).
- **Phase 5 — Arcade Physics Sports (Shelf 4)**: `8-Ball Pool`, `Curling`, `Bowling Mini` (2D fixed-timestep physics inside `PLAY_AREA`, deterministic Host-authoritative state sync, final polish).
