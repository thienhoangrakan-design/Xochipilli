# XOCHIPILLI — 20 Retro Arcade Board & Tabletop Games

> **A zero-asset Python (`pygame-ce`) desktop arcade cabinet inspired by Xochipilli (Aztec deity of games & flowers) and 1980s–1990s Coin-Op pixel aesthetics.**
>
> *Bộ sưu tập 20 trò chơi Board Game & Tabletop phong cách máy thùng Retro Arcade 640x360, đồ họa pixel & âm thanh chiptune 8-bit 100% tạo bằng mã (không file tài nguyên ngoài), song ngữ Việt/Anh và hỗ trợ chơi mạng LAN/IP.*

![Xochipilli Demo](docs/demo.gif)

> *Portfolio Showcase GIF placeholder: record a 15-second capture to `docs/demo.gif` following [docs/RECORDING_GIF.md](docs/RECORDING_GIF.md).*

---

## Key Technical Highlights (Portfolio Overview)

- **100% Procedural Pixel Art & 8-bit Chiptune Synthesis (Zero External Assets)**
  - Every cabinet icon, Aztec Neon Mask, card back, playing card suit, Kanji bitmap, and particle burst is compiled from pure-Python character matrices (`core/pixel_art.py`) with strict nearest-neighbor scaling (`pygame.transform.scale` only — never `smoothscale`).
  - All 34 retro sound effects (`core/audio.py:ChiptuneSynth`) are mathematically synthesized at startup using `math` + `array` square/triangle/sawtooth/noise waveforms and velocity-scaled physics impacts.
- **Crisp `640x360` Virtual Canvas + Toggleable CRT Scanlines**
  - Strict integer scaling inside any window size (`1280x720` default, resizable & `F11` fullscreen) with centered letterboxing, viewport-accurate mouse coordinate mapping, and `0.18s` pixel-band scene transitions (`core/app.py`).
- **Authoritative Host–Client LAN / Direct IP Multiplayer (`net/`)**
  - Custom length-prefixed JSON over TCP (`port 5555`) + UDP LAN auto-discovery beacon (`port 5556`) supporting **2–8 players** and automatic Bot seat-filling.
  - **Anti-Cheat State Filtering**: Host executes all authoritative game rules and dispatches per-player sanitized snapshots via `BaseGame.get_state_for_player(player_id)` so hidden hands, ships, face-down cards, and Spyfall roles are never sent to opponent clients.
- **4 Reusable Game Engines**
  1. `GridBoardEngine` (`core/grid_engine.py`): Centered grid/graph layouts, BFS shortest paths, connected components & liberty counting, and time-bounded Alpha-Beta Minimax.
  2. `CardTableEngine` (`core/card_engine.py`): Deck/Shoe models, Multi-way Side-Pot manager, Poker 7-card hand evaluator, Soft-Ace Blackjack evaluator, 48-card Hanafuda deck, procedural card renderer, and "Real or Lies" behavioral profiler.
  3. `Physics2DEngine` (`core/physics_engine.py`): Deterministic `1/360s` fixed-timestep 2D rigid-body circles & wall-segment collisions, anti-tunneling micro-substepping, energy-preserving ice curl, Ghost-Ball raycaster, and ~30Hz LAN state snapshots.
  4. `NetworkEngine` (`net/`): Non-blocking TCP framing, UDP discovery, and unified `GameSession` across Offline Bot, Host LAN, and Client LAN.
- **Instant Bilingual Localization (`VI` / `EN`) & Arcade Cabinet Polish**
  - Toggle Vietnamese ↔ English live (`F4` or HUD `[VI/EN]`) across all 20 games, quick-rules modals, Monopoly's 40 spaces & 32 cards, and the unified **Hall of Fame** (`ui/highscore_screen.py`) with classic 3-character arcade initials entry (`HighScoreModal`).

---

## Complete 20-Game Catalog (4 Arcade Shelves)

### Shelf 1 — Strategy Classics (8 Games)
| # | Game | Modes & Players | Key Mechanics & AI |
|---|------|-----------------|--------------------|
| 1 | **Tic-Tac-Toe** | 2P Offline / LAN | Classic 3x3, Win Streak High Score, unbeatable Minimax Hard Bot |
| 2 | **Cờ Gánh** | 2P Offline / LAN | 5x5 Alquerque grid, multi-axis Gánh, 0-liberty Vây, Luật Mở, Alpha-Beta AI |
| 3 | **Nine Men's Morris** | 2P Offline / LAN | 24-node concentric board, Placing / Moving / 3-piece Flying, Mill capture |
| 4 | **Hnefatafl** | 2P Offline / LAN | Fetlar 11x11 Viking Tafl, swap sides, custodian capture, 4-side King capture |
| 5 | **Quoridor** | 2P Offline / LAN | 9x9 maze race, 10 walls/side, diagonal pawn jumps, strict BFS path validation |
| 6 | **Chinese Checkers** | 2/3/4/6P Offline / LAN | 121-hole axial star, unlimited BFS chain hopping, anti-camp win, straggler AI |
| 7 | **Go (Weiqi)** | 2P (`9x9`, `13x13`, `19x19`) | Liberties & captures, No Suicide, Ko rule, Chinese Area Scoring + Komi, MC Hard Bot |
| 8 | **Shogi** | 2P (`9x9`, `5x5` Minishogi) | Promotion, Komadai drops, Nifu/Dead-Drop/Uchifuzume bans, Kanji toggle, Alpha-Beta AI |

### Shelf 2 — Cards & Mind Games (6 Games)
| # | Game | Modes & Players | Key Mechanics & AI |
|---|------|-----------------|--------------------|
| 9 | **Memory 4x4** | 2P Offline / LAN | 8 procedural Aztec pairs, flip animations, Host-filtered hidden cards |
| 10 | **Blackjack** | 1–4P vs Dealer | 6-deck shoe, Soft Ace, Double/Split, 3:2 Natural BJ, Real-or-Lies toggle |
| 11 | **Poker (Texas Hold'em)** | 2–6P Offline / LAN | Rotating Blinds, Side Pots, 7-card evaluator, Real-or-Lies personality AI |
| 12 | **Hanafuda (Koi-Koi)** | 2P Offline / LAN | 48 flower cards, 12 Yaku sets, Shobu vs Koi-Koi multiplier, hover tooltips |
| 13 | **Love Letter** | 2–4P Offline / LAN | 16-card royal deduction, Countess rule, Priest private peek filtering |
| 14 | **Coup** | 2–6P Offline / LAN | Bluffing, 6s Reaction Timer, Challenge/Block/Swap, card-counting Hard Bot |

### Shelf 3 — Party & Tactics (3 Games)
| # | Game | Modes & Players | Key Mechanics & AI |
|---|------|-----------------|--------------------|
| 15 | **Battleship** | 2P Offline / LAN | Dual 10x10 radar grids, parallel LAN setup, parity + heatmap Hard Bot |
| 16 | **Monopoly** | 2–4P (Classic / 40-Round) | 40 spaces, mandatory Auctions, 32H/12HTL scarcity, Mortgage, Trade, Jail & smart Bot |
| 17 | **Spyfall / Undercover** | 3–8P LAN / Pass-and-Play | 20 locations & 25 word pairs, live LAN chat, Spy location guess & voting |

### Shelf 4 — Arcade Sports (3 Games)
| # | Game | Modes & Players | Key Mechanics & AI |
|---|------|-----------------|--------------------|
| 18 | **8-Ball Pool** | 2P Offline / LAN | 2:1 felt table, 6 pockets, Ghost-Ball dotted aim, Draw/Follow spin, full 8-Ball rules |
| 19 | **Curling** | 2P Offline / LAN | 3 Ends x 4 stones, Hog/Back lines, interactive Spacebar sweeping, Hammer transfer |
| 20 | **Bowling Mini** | 1P Solo / 2–4P Bot & LAN | 10-Frame & 5-Frame scorer (max 300), 3-beat position/aim/power + hook control |

---

## Quick Start

### 1. Installation
Only two dependencies are required (`pygame-ce` and `pytest`):
```bash
pip install -r requirements.txt
```

### 2. Run Xochipilli
```bash
python main.py
```

### Global Arcade Hotkeys
- `F2` — Toggle CRT Scanlines + Vignette
- `F3` — Toggle 8-bit Chiptune Audio Mute
- `F4` — Instant Language Switch (`VI` ↔ `EN`)
- `F11` / `Alt+Enter` — Toggle Fullscreen
- `ESC` — Cancel active action / Return to Hub

---

## Multiplayer Guide (LAN / Localhost / VPN)

### Test Two Windows on One PC (`127.0.0.1`)
1. Launch Window 1 (`python main.py`), press `ENTER`, choose any game, select **HOST LAN**, and click **START HOSTING** (default TCP `5555`).
2. Launch Window 2 (`python main.py`), open the **same game**, select **JOIN LAN / IP**, click the auto-discovered room (or enter `127.0.0.1` + port `5555`), and click **CONNECT**.
3. On Window 1, click **START MATCH**.

### Chơi LAN từ xa qua Internet (Radmin VPN / ZeroTier + Direct IP)
Muốn chơi cùng bạn bè khác mạng Wi-Fi mà không cần mở port Router (Port Forwarding):
1. Cả Host và Guest cài đặt và vào chung một mạng ảo trên **Radmin VPN** hoặc **ZeroTier**.
2. **Host**: Mở game -> chọn tab **TẠO PHÒNG LAN / HOST LAN** -> bấm **MỞ PHÒNG LAN / START HOSTING** (cổng mặc định `5555`). Gửi địa chỉ **Virtual IPv4** (ví dụ `26.x.x.x` trên Radmin VPN hoặc `10.x.x.x` trên ZeroTier) cho bạn bè.
3. **Guest**: Chọn đúng trò chơi -> tab **VÀO PHÒNG LAN/IP / JOIN LAN / IP** -> nhập **IP ảo của Host** và cổng `5555` vào ô Direct IP -> bấm **KẾT NỐI / CONNECT**.
4. Nếu Windows Defender Firewall hiện hộp thoại hỏi quyền truy cập mạng khi bấm Host lần đầu, chọn **Allow access** (Private/Public networks).

---

## Running Automated Tests & Smoke Check

```bash
# Run full automated test suite (Logic, AI, Physics, Network Anti-Cheat, 20-Game Smoke)
pytest -v

# Run headless startup & bilingual render verification across all 20 games
python main.py --smoke-test
```

### Build lại `.exe` & Tạo Shortcut (1 Lệnh Duy Nhất)
```bash
python tools/build_release.py
```
Script sẽ tự động:
1. Sinh file icon đa kích cỡ `build_assets/xochipilli.ico` (`32x32`, `64x64`, `256x256`) từ pixel art mặt nạ Aztec trong `core/pixel_art.py`.
2. Đóng gói bản chạy độc lập `--onefile --noconsole` tại `D:\Xochipilli\Xochipilli.exe` (tự lưu cấu hình & điểm cao vào `D:\Xochipilli\save_data\`).
3. Dọn sạch thư mục build tạm (`build/`, `Xochipilli.spec`) và tự động tạo shortcut **`Xochipilli.lnk`** trên Desktop Windows.
