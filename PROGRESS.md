# XOCHIPILLI — Progress Log

## Phase 1: Core Engine, LAN Networking & 2 Pilot Games (COMPLETED)

### Implemented Modules
- **Core (`core/`)**:
  - `palette.py`: 16-color Retro Arcade palette (`ARCADE_VOID`, `DEEP_CABINET`, `ELECTRIC_CYAN`, `ARCADE_MAGENTA`, `COIN_GOLD`, etc.) and color helpers.
  - `fonts.py`: Bilingual VI/EN `FontManager` (`Consolas -> DejaVu Sans Mono -> Segoe UI -> Arial`, `antialias=False`, text caching, word wrap).
  - `i18n.py`: Complete Vietnamese & English translations for all UI, HUD, 4 shelves, 20 game cabinets, and pilot game rules.
  - `audio.py`: Pure Python `ChiptuneSynth` generating 14 8-bit SFX (`coin`, `click`, `place`, `flip`, `match`, `miss`, `win`, `lose`, `draw`, `error`, etc.).
  - `pixel_art.py`: Procedural sprite matrix compiler (`compile_matrix`), `AZTEC_MASK_MATRIX`, 8 `MEMORY_ICONS`, CRT scanlines + vignette overlay, `ParticleSystem`, and `ScreenShake`.
  - `storage.py`: Local JSON settings & 3-character arcade High Score persistence (`save_data.json`).
  - `base_game.py`: `BaseGame` interface, `GameMeta`, `GameRegistry`.
  - `app.py`: `App` 60 FPS loop, `640x360` integer nearest-neighbor scaling, letterbox viewport mouse mapping, global hotkeys (`F2` CRT, `F3` Mute, `F4` VI/EN, `F11`/`Alt+Enter` Fullscreen).
- **Networking (`net/`)**:
  - `protocol.py`: 4-byte length-prefixed JSON framing + `PacketBuffer`.
  - `server.py`: `LanHostServer` (TCP authoritative host + UDP `5556` LAN discovery beacon + per-player filtered `broadcast_game_state`).
  - `client.py`: `LanClient` + `LanScanner` (UDP `5556` room discovery).
  - `session.py`: `GameSession` unifying Offline Bot, Host LAN, and Client LAN.
- **UI (`ui/`)**:
  - `title_screen.py`, `hub_screen.py`, `lobby_screen.py`, `rules_modal.py`, `widgets.py` (`HudBar`, `HighScoreModal`, `DisconnectModal`, `GameScreen`).
- **Games (`games/`)**:
  - `registry.py`: All 20 games registered across 4 shelves (7 unlocked after Phase 2, 13 marked `COMING SOON`).
  - `tictactoe.py`: Complete 3x3 Neon Tic-Tac-Toe (Easy Bot, unbeatable Minimax Hard Bot, Win Streak High Score, 2P LAN).
  - `memory.py`: Complete 4x4 Aztec Memory (8 procedural icons, flip animations, Easy/Hard memory AI, anti-cheat `get_state_for_player` masking, 2P LAN).

---

## Phase 2: Grid Board Engine & 5 Strategy Games (COMPLETED)

### New Shared Engine & Audio
- **`core/grid_engine.py`**:
  - `GridLayout.centered(...)`: Centered cell/intersection grid & side-panel geometry inside `PLAY_AREA (640x328)` (`cell_rect`, `cell_center`, `node_pos`, `pos_to_cell`, `pos_to_node`).
  - `GraphLayout(...)`: Maps normalized `[0..1]` graph nodes to centered pixel coordinates (`node_pos`, `pos_to_node`).
  - Graph & grid algorithms: `bfs_shortest_path`, `bfs_distance`, `connected_component`, `all_connected_components`, `group_liberties`.
  - `alpha_beta_search(...)`: Depth- and `time_limit`-bounded Minimax with Alpha-Beta pruning plus optional root score `noise`.
- **`core/audio.py`**: Added 4 procedural 8-bit strategy SFX (`capture`, `wall`, `hit`, `sunk`).

### 5 Implemented Games (`implemented = True`)
1. **`games/co_ganh.py` (`CoGanhGame`)**: 5x5 Alquerque grid with even/odd diagonal rules, Gánh (single & multi-axis flip), Vây (0-liberty cluster flip via `all_connected_components` + `group_liberties`), Luật Mở (mandatory open trap with immediate-win exception), Easy/Hard Alpha-Beta bot, and 2P LAN.
2. **`games/nine_mens_morris.py` (`NineMensMorrisGame`)**: 24-node concentric board (`GraphLayout`), 9 pieces/side, Placing -> Moving -> 3-piece Flying phases, Mill capture with mill-protection rule, Easy/Hard Alpha-Beta bot, and 2P LAN.
3. **`games/hnefatafl.py` (`HnefataflGame`)**: Fetlar 11x11 Viking Tafl (1 King + 12 Defenders vs 24 Attackers), pre-move-1 side swapping (`swap_sides`), Rook movement through empty Throne, no-suicide custodian capture with hostile corners/empty Throne, 4-side (or 3-side + Throne) King capture, Easy/Hard Alpha-Beta bot, and 2P LAN.
4. **`games/quoridor.py` (`QuoridorGame`)**: 9x9 maze race with 10 walls/side, straight & diagonal pawn jumps, wall-mode hover preview (`W` toggle, `R`/Right-Click rotate), overlap/cross rejection + strict `bfs_distance` path validation, Easy/Hard BFS/wall bots, and 2P LAN.
5. **`games/battleship.py` (`BattleshipGame`)**: Dual 10x10 Retro Radar grids (`A-J`, `1-10`), 5-ship fleet setup (rotate, random, parallel LAN ready), strict `get_state_for_player` anti-cheat filtering hiding unsunk enemy ship coordinates, 3-tier Hard Bot (Target Mode axis alignment + Checkerboard Parity + Probability Density Heatmap), and 2P LAN.

### Verification Status
- **Automated Tests (`pytest -v`)**: **18 passed** (`tests/test_network.py`, `tests/test_pilot_games.py`, `tests/test_strategy_games.py`).
- **Smoke Test (`python main.py --smoke-test`)**: Passed (`SMOKE_OK font=C:\WINDOWS\Fonts\consola.ttf audio=True games=20`), rendering all 7 unlocked games and instant VI/EN toggling cleanly.
- **Ready for Phase 3**: `core/grid_engine.py`, `core/audio.py`, and `tests/test_strategy_games.py` patterns are ready; next phase unlocks `Blackjack`, `Poker` (reading `real-or-lies-cards` read-only per `SPEC.md`), `Hanafuda`, `Love Letter`, and `Coup`.

---

## Phase 3: Card Table Engine & 6 Card / Deduction / Party Games (COMPLETED)

### Reused & Refactored from `real-or-lies-cards` (Read-Only Reference)
- **`Deck`, `Card`, `Rank`, `Suit`, `parse_card`**: Adapted into `core/card_engine.py` with mutable `face_up` state, JSON serialization (`to_dict(hidden=...)` / `from_dict`), `discard_pile`, `move_card`, and `custom_cards` test-deck guard.
- **`ChipStack`, `SidePot`, `PotManager`**: Adapted to support `int` and `str` player IDs for multi-way All-in side-pot calculation and casino odd-chip distribution.
- **`PlayerProfiler` & `Verdict` ("Real or Lies" Mode)**: Adapted into `core/card_engine.py` with bilingual `i18n` summary keys and integrated as a live toggle (`REAL/LIES: ON/OFF`) inside **Blackjack** and **Poker**.
- **Blackjack & Poker Core Rules + AI**: Refactored Soft Ace evaluation (`evaluate_blackjack_hand`), S17 Dealer, 3:2 Natural BJ, Double/Split, 5–7 card `evaluate_poker_hand` (all 10 categories + Wheel + Kicker), Chen-inspired `estimate_poker_strength`, Heads-Up blind rules, and personality-driven AI (`tight`, `aggressive`, `balanced`, `calculating`) into Xochipilli's `BaseGame` contract.

### New Shared Engine, Multi-Seat Networking & Audio
- **`core/card_engine.py`**:
  - Models & Economies: `Suit`, `Rank`, `Card`, `parse_card`, `Deck`, `ChipStack`, `SidePot`, `PotManager`, `Verdict`, `PlayerProfiler`.
  - Hanafuda Data: `HanafudaCard`, `HANAFUDA_DECK_SPEC` (48 cards across 12 months), `HANAFUDA_BY_ID`, `make_hanafuda_deck`, `hanafuda_month_label`.
  - Procedural Pixel Art (`CardRenderer`): Cached Aztec Neon card backs (`get_card_back`), pixel suit matrices (`get_suit_sprite`), 17 16x16 `ROLE_ICONS` (`get_role_sprite`), `draw_playing_card`, `draw_role_card`, `draw_hanafuda_card`.
  - Table Utilities: `draw_chip_stack`, `draw_tooltip`, `CardTween`, `TweenManager`, `ActionLog`, `ReactionTimer`.
- **Multi-Seat Lobby & Networking (`net/server.py`, `net/session.py`, `ui/lobby_screen.py`, `ui/widgets.py`)**:
  - Backward-compatible support for **2–6 seats** (`Blackjack`, `Poker`, `Love Letter`, `Coup`) and **3–8 seats** (`Spyfall / Undercover`), with `fill_bots` auto-fill on Host LAN, `finalize_host_roster()`, `is_bot_player()`, and Host-side bot turn stepping.
  - Added 4 procedural card/party SFX in `core/audio.py` (`deal`, `chip`, `bluff`, `bell`).

### 6 Implemented Games (`implemented = True`, total **13/20 unlocked**)
1. **`games/blackjack.py` (`BlackjackGame`)**: 1–4 seats vs Host Dealer, 6-deck auto-reshuffling shoe (< 25%), starting 500 chips (+100 rescue), Soft Ace (`7/17`), Hit/Stand/Double/Split, 3:2 Blackjack, S17 Dealer, Real-or-Lies toggle, peak-chip High Score, and hidden hole card filtering.
2. **`games/poker.py` (`PokerGame`)**: 2–6 seats Texas Hold'em No-Limit, rotating `D`/`SB`/`BB` (with exact Heads-Up rule), 4 streets + Side Pots, exact 7-card `evaluate_poker_hand`, personality + Real-or-Lies AI bots, and strict hole-card masking in `get_state_for_player`.
3. **`games/hanafuda.py` (`HanafudaGame`)**: 2P Koi-Koi with 48 cards, 2-step hand + draw matching, all 12 Yaku sets (`evaluate_yaku`), Shobu vs Koi-Koi (2x >= 7pt & rival Koi-Koi multiplier), green match highlights, Yaku hints, bilingual hover tooltips, and Easy/Hard AI.
4. **`games/love_letter.py` (`LoveLetterGame`)**: 2–4P 16-card deduction, 1 burn card (+ 3 face-up cards in 2P), forced Countess with King/Prince, Handmaid immunity, Prince self-target, Priest private peek filtering, Princess discard elimination, and token victory (`4/3/2` for `2P/3P/4P`).
5. **`games/coup.py` (`CoupGame`)**: 2–6P court bluffing with 15 cards, all 7 actions, mandatory Coup at >= 10 coins, 6s `ReactionTimer` for Pass / Challenge / Block (including Challenge on Block), exact card-swap on failed Challenge, lose-Influence choice, card-counting Hard Bot, and strict face-down Influence masking.
6. **`games/spyfall.py` (`SpyfallGame`)**: 3–8P party deduction supporting **Spyfall** (20 bilingual locations x 6 roles + Spy location guess) and **Undercover** (25 bilingual word pairs + optional Mr. White) in both **LAN Party** (private card + privacy hide toggle + live in-game Chat + voting) and **Offline Pass-and-Play** modes.

### Verification Status (Phase 3)
- **Automated Tests (`pytest -v`)**: **25 passed** (`tests/test_card_games.py`, `tests/test_network.py`, `tests/test_pilot_games.py`, `tests/test_strategy_games.py`), **0 regressions**.
- **Smoke Test (`python main.py --smoke-test`)**: Passed (`SMOKE_OK font=C:\WINDOWS\Fonts\consola.ttf audio=True games=20`), verifying all 13 implemented games render cleanly in VI and EN at `640x360`.
- **Ready for Phase 4 (Physics 2D Sports — Shelf 4 + Remaining Classics)**: Fixed-timestep 2D physics inside `PLAY_AREA` for **8-Ball Pool**, **Curling**, and **Bowling Mini** (plus remaining Shelf 1/3 classics).

---

## Phase 4: 2D Physics Engine & 3 Arcade Sports Games (COMPLETED)

### New Shared Physics Engine, Audio & Lobby Enhancements
- **`core/physics_engine.py`**:
  - `RigidBody2D`: 2D circular body with `(x, y)`, `(vx, vy)`, `radius`, `mass`, `restitution`, `friction`, `linear_damping`, `active`, energy-preserving lateral `curl_force` (with `friction_scale` / `curl_scale` for ice sweeping), `metadata`, `to_dict()`, and `apply_dict()`.
  - `WallSegment`: line-segment collider with `closest_point(px, py)` for cushion rails, pocket jaws, and lane boundaries.
  - `Physics2DEngine`: pure-Python deterministic fixed-timestep (`fixed_dt = 1/360s`) simulator with dynamic anti-tunneling micro-substepping, elastic Circle–Circle impulses + positional correction, Circle–WallSegment reflections, clean friction stop (`stop_threshold`), `all_stopped()`, `circle_cast()` (Ghost-Ball raycaster returning `RaycastHit` with `ghost_x/y`, `target_dir`, `deflect_dir`), and `snapshot()` / `apply_snapshot()` for ~30Hz LAN sync.
  - `CollisionEvent`: emitted per collision with `impact_speed` for velocity-scaled SFX & particle FX.
- **`core/audio.py`**: Added 12 procedural 8-bit physics/sports SFX (`clack_low`, `clack_mid`, `clack_high`, `cushion`, `pocket`, `sweep`, `pin_hit`, `strike`, `spare`, `gutter`, `cue_shot`, `stone_slide`) plus `play_impact(kind, impact_speed, max_speed)`.
- **`core/base_game.py` & `ui/widgets.py`**: Added `BaseGame.play_impact_sfx()` and `BaseGame.handle_escape()` so `ESC` cleanly cancels an active shot charge before exiting to Hub.
- **`net/session.py` & `ui/lobby_screen.py`**: Added `GameSession.options` and Lobby support for Bowling `1 SOLO` seat count + `10` / `5` Frame toggle.

### 3 Implemented Games (`implemented = True`, total **16/20 unlocked**)
1. **`games/curling.py` (`CurlingGame`)**: Left-to-right `RETRO_ICE` sheet (`640x360`), 3 Ends x 4 stones/side, Hog Line & Back Line/sideline removal, interactive `SPACE`/click **Sweeping** (halves friction & curl with pixel broom + ice dust + LAN sync), end-scoring & Hammer transfer, and Easy/Hard AI (Draw & Takeout).
2. **`games/bowling.py` (`BowlingGame`, `BowlingScorer`)**: Left-to-right `RETRO_WOOD` lane with gutters, 3-beat arcade controls (position -> aim + hook `Q/E` -> oscillating power), 10-pin chain collisions, exact 10-Frame & 5-Frame `BowlingScorer` (Strike `X`, Spare `/`, Frame 10 bonus rolls, max 300), Solo High Score + vs Bot + 2–4P LAN.
3. **`games/billiards.py` (`BilliardsGame`)**: 2:1 `RETRO_FELT` table with 6 pockets & jaw cheeks, 16 crisp pixel balls (Cue, Solids 1–7, 8-Ball, Stripes 9–15) in standard triangle rack, Ghost-Ball dotted aim ray + Draw/Center/Follow spin (`1/2/3`), full 8-Ball rules (Break, Open Table assignment, Fouls -> Ball-in-Hand, early/foul 8-Ball loss, clean 8-Ball win), and Ghost-Ball Hard Bot.

### Verification Status (Phase 4)
- **Automated Tests (`pytest -v`)**: **30 passed** (`tests/test_physics_games.py`, `tests/test_card_games.py`, `tests/test_network.py`, `tests/test_pilot_games.py`, `tests/test_strategy_games.py`), **0 regressions**.
- **Smoke Test (`python main.py --smoke-test`)**: Passed (`SMOKE_OK font=C:\WINDOWS\Fonts\consola.ttf audio=True games=20`), verifying all 16 unlocked games render cleanly in VI and EN at `640x360`.
- **Ready for Phase 5 (Final 4 Games + Portfolio Polish)**: Remaining cabinets in `games/registry.py`: `Chinese Checkers` (Cờ nhảy sao), `Monopoly`, `Go (Weiqi)` (Cờ Vây), and `Shogi`, plus final portfolio polish.

---

## Phase 5: 4 Grandmaster Games, Arcade Polish & Portfolio Release (COMPLETED — 20/20)

> **TRẠNG THÁI CUỐI: HOÀN THÀNH 20/20 GAME — SẴN SÀNG PHÁT HÀNH PORTFOLIO**

### Arcade Cabinet Polish, Audio & Navigation
- **`core/app.py`**: Added crisp `0.18s` horizontal pixel-band transition wipes (`change_scene(..., transition=True)`) while preserving synchronous scene switching.
- **`core/audio.py`**: Added 6 procedural 8-bit SFX (`hop`, `dice`, `promote`, `check`, `ko`, `highscore`) for a total of **34 synthesized SFX**.
- **`core/storage.py`**: Added `get_best_score()`, `get_total_records_count()`, and `get_games_with_records_count()` for Hall of Fame summaries.
- **`ui/highscore_screen.py` (`HallOfFameScreen`)**: Unified 20-game Hall of Fame screen with shelf filter tabs (`ALL`, `1..4`), `#1`–`#3` arcade leaderboard entries, keyboard navigation, and direct Lobby launch.
- **`ui/hub_screen.py` & `ui/widgets.py`**: Unlocked **20/20 cabinets** (zero `COMING SOON`), added `HALL OF FAME` header button, full arrow-key/shortcut (`0–4`, `H`, `Enter`, `ESC`) Hub navigation, and `HighScoreModal` neon blinking header + celebratory particles + fanfare SFX.
- **`ui/lobby_screen.py`**: Added Lobby selectors for Chinese Checkers seats (`2/3/4/6`), Monopoly Fast 40-Round mode, Go board sizes (`9x9`/`13x13`/`19x19`), and Shogi modes (`9x9`/`5x5 Minishogi`).

### Final 4 Implemented Games (`implemented = True`, total **20/20 unlocked**)
1. **`games/chinese_checkers.py` (`ChineseCheckersGame`)**: Exact 121-hole axial `(q, r)` 6-pointed star with 6x10-hole Neon corners, 2/3/4/6P support, unlimited BFS chain-hopping with bounce animation, anti-camping win condition, straggler-prioritizing Hard Bot, and LAN sync.
2. **`games/monopoly.py` (`MonopolyGame`)**: 40-space Neon Arcade board, mandatory Bank Auctions on declined buys, Even Building + 32-House/12-Hotel scarcity, 50%/55% Mortgage & Redeem, 3x-Doubles Jail & bail/card escapes, 16 Chance + 16 Community Chest cards, player Trading, Debt liquidation/Bankruptcy, Classic & Fast 40-Round modes, and strategic Hard Bot.
3. **`games/go.py` (`GoGame`)**: `9x9`/`13x13`/`19x19` goban (`GridLayout` + Hoshi markers), 0-liberty capture before No-Suicide check, Ko rule enforcement with neon alert, 2-Pass dead-stone marking + Chinese Area Scoring (`6.5`/`7.5` Komi) with territory overlay, and time-bounded Monte Carlo Hard Bot.
4. **`games/shogi.py` (`ShogiGame`)**: `9x9` Standard & `5x5` Minishogi, pentagon pieces with `[ABC / 漢字]` procedural bitmap toggle, hover 3x3 movement diagram, optional/mandatory promotion, Komadai capture & drop with all 3 prohibitions (`Nifu`, `Dead Drop`, `Uchifuzume`), Check/Checkmate/Sennichite draw, and Alpha-Beta Hard Bot.

### Final Verification & Portfolio Documentation
- **`tests/test_grandmaster_games.py` & `tests/test_smoke_all_20.py`**: Added unit, rule-edge-case, LAN integration, JSON-state, i18n-parity, and 20-game headless render tests.
- **`pytest -v`**: **35 passed** across all 6 test files, **0 failures, 0 regressions**.
- **`python main.py --smoke-test`**: Passed (`SMOKE_OK font=C:\WINDOWS\Fonts\consola.ttf audio=True games=20`).
- **`README.md`**: Added complete GitHub Portfolio documentation covering architecture, 20-game catalog, LAN/VPN multiplayer guide, testing, and PyInstaller `.exe` build command.

---

## Phase 6: Release v1.0.0 Packaging, `.exe` (`D:\Xochipilli`), Desktop Shortcut & Portfolio Docs (COMPLETED)

> **MỐC PHÁT HÀNH v1.0.0 HOÀN TẤT — SẴN SÀNG CHƠI TRỰC TIẾP & TRƯNG BÀY PORTFOLIO / GITHUB RELEASES**

### `.exe` Compatibility & Release Automation
- **`core/storage.py`**: Added `getattr(sys, "frozen", False)` detection so frozen `.exe` builds persist `settings.json` and `highscores.json` in `<exe_dir>\save_data\` (`D:\Xochipilli\save_data\`) instead of PyInstaller's temporary `_MEIPASS`, with automatic fallback to `%APPDATA%\Xochipilli`.
- **`main.py`, `core/audio.py`, `core/fonts.py`, `core/app.py`**: Added `--noconsole` safe `stdout`/`stderr` + UTF-8 file logging (`xochipilli.log`), resilient audio mixer fallback when no sound device is present, guaranteed Windows Vietnamese font lookup (`Consolas` / `Segoe UI` / `Arial`), and Aztec Mask window icon.
- **`net/server.py`, `net/client.py`, `ui/lobby_screen.py`**: Added Windows `SO_EXCLUSIVEADDRUSE` busy-port detection with automatic `+1..+10` TCP port fallback on Host LAN, plus safe UDP beacon handling under firewall restrictions.
- **`tools/build_release.py`**: Automated pipeline that generates a multi-resolution PNG-in-ICO icon (`build_assets/xochipilli.ico`: `32x32`, `64x64`, `256x256`) directly from `AZTEC_MASK_MATRIX` (`struct` + `zlib`, zero extra dependencies), builds standalone `D:\Xochipilli\Xochipilli.exe` via PyInstaller (`--onefile --noconsole --clean`), cleans temporary `build/` & `Xochipilli.spec`, and creates `Xochipilli.lnk` on the real Windows Desktop (`[Environment]::GetFolderPath('Desktop')`).

### Portfolio, GitHub & Release Deliverables
- **Release Binary**: `D:\Xochipilli\Xochipilli.exe` (`26.47 MB`, verified live launch + clean `save_data/` creation).
- **Persistent Save Data**: `D:\Xochipilli\save_data\` (`settings.json`, `highscores.json`, `xochipilli.log`).
- **Clean Source Mirror**: `D:\Xochipilli\source\` (synced without `venv/`, `__pycache__/`, `build/`, `dist/`).
- **Desktop Shortcut**: `C:\Users\ASUS\Desktop\Xochipilli.lnk` -> `D:\Xochipilli\Xochipilli.exe`.
- **Docs & Repo Hygiene**: Added `.gitignore`, `docs/RECORDING_GIF.md`, `RELEASE_NOTES_v1.0.0.md` (GitHub release notes + bilingual EN/VI CV bullets), and updated `README.md` (Demo GIF placeholder, Radmin VPN/ZeroTier remote LAN guide, 1-command build instructions).
- **Automated Tests (`pytest -v`)**: **41 passed** across 7 test files (including `tests/test_release_compat.py`), **0 failures**.

---

## How to Run

```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\xochipilli
python main.py
```

### How to Run Automated Tests & Smoke Check

```powershell
cd C:\Users\ASUS\.gemini\antigravity\scratch\xochipilli
pytest -v
python main.py --smoke-test
```

### How to Test 2-Player LAN on One PC (`127.0.0.1`)
1. Open Window 1 (`python main.py`), press Enter -> pick **Tic-Tac-Toe** or **Memory** -> tab **TẠO PHÒNG LAN / HOST LAN** -> click **MỞ PHÒNG LAN / START HOSTING**.
2. Open Window 2 (`python main.py`), press Enter -> pick the **same game** -> tab **VÀO PHÒNG LAN/IP / JOIN LAN / IP** -> select the discovered room (or enter `127.0.0.1` + port `5555`) -> click **KẾT NỐI / CONNECT**.
3. On Window 1, click **BẮT ĐẦU TRẬN / START MATCH**. Both windows play live with Host-authoritative validation and anti-cheat state filtering.

---

## Conventions for Adding New Games in Phase 2+
1. Create `games/<game_id>.py` subclassing `BaseGame`.
2. Draw strictly within `BaseGame.PLAY_AREA` (`y >= 32` to `360`, leaving top `0..32px` clear for `HudBar`).
3. Never store or expose opponent hidden info in `get_state_for_player(player_id)`.
4. If an internal timer modifies authoritative state without a player action, set `self._dirty_sync = True` so `GameScreen` pushes the updated state to LAN clients.
5. Keep all graphics procedural (`core.pixel_art` / `pygame.draw`) and all scaling nearest-neighbor (`pygame.transform.scale` only — **never** `smoothscale`).
6. Register `game_cls` and flip `implemented=True` in `games/registry.py`, add bilingual VI/EN keys (`game.<id>.name`, `desc`, `rules`) in `core/i18n.py`, and add unit tests in `tests/`.
7. **Phase 3 Reminder**: Before implementing `blackjack.py` and `poker.py`, read (read-only) `C:\Users\ASUS\.gemini\antigravity\scratch\real-or-lies-cards` as noted in `SPEC.md`.
