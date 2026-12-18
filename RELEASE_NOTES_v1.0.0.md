# XOCHIPILLI v1.0.0 — Release Notes

## GitHub Release Notes (Copy-Ready)

### Xochipilli v1.0.0 — 20 Retro Arcade Board & Tabletop Games

**Xochipilli** is a zero-external-asset PC desktop arcade cabinet built with **Python (`pygame-ce`)**, featuring **20 complete board, card, deduction, party, and 2D physics sports games** rendered on a crisp `640x360` pixel-art canvas with toggleable CRT scanlines, 34 procedural 8-bit chiptune sound effects, instant **Vietnamese / English** switching (`F4`), Offline Bot AI, and Authoritative Host–Client LAN / Direct IP multiplayer.

#### What's Included in v1.0.0
- **20 Playable Games Across 4 Arcade Shelves**:
  - **Shelf 1 (Strategy Classics)**: Tic-Tac-Toe, Cờ Gánh, Nine Men's Morris, Hnefatafl, Quoridor, Chinese Checkers, Go (Weiqi `9x9`/`13x13`/`19x19`), Shogi (`9x9`/`5x5` Minishogi)
  - **Shelf 2 (Cards & Mind Games)**: Memory 4x4, Blackjack, Texas Hold'em Poker, Hanafuda (Koi-Koi), Love Letter, Coup
  - **Shelf 3 (Party & Tactics)**: Battleship, Monopoly (Classic & Fast 40-Round), Spyfall / Undercover (3–8 players)
  - **Shelf 4 (Arcade Sports)**: 8-Ball Pool, Curling, Bowling Mini (1P Solo / 2–4P)
- **Standalone Windows Executable (`Xochipilli.exe`)**:
  - Double-click `Xochipilli.exe` directly — no Python installation required.
  - High scores and user settings persist automatically in `save_data/` (`settings.json`, `highscores.json`) next to the `.exe` (with `%APPDATA%\Xochipilli` fallback if read-only).
  - Safe `--noconsole` execution with automatic audio-less fallback and Windows Vietnamese font resolution (`Consolas` / `Segoe UI` / `Arial`).
- **LAN & Virtual LAN Multiplayer**:
  - Auto-discovery over UDP `5556` + authoritative TCP Host on port `5555` (auto-fallback if busy) with per-player anti-cheat state filtering (`get_state_for_player`).
  - Supports remote Internet play via **Radmin VPN** or **ZeroTier** using **Direct IP**.

#### Global Hotkeys
`F2` CRT Scanlines | `F3` Mute SFX | `F4` Switch VI/EN | `F11` / `Alt+Enter` Fullscreen | `ESC` Back / Cancel

---

## CV / Portfolio Project Description (Bilingual EN / VI)

### English (Copy-Ready for CV / Portfolio)
**Xochipilli — 20-in-1 Retro Arcade Tabletop Suite (Python, `pygame-ce`, TCP/UDP Networking)**
- Engineered a zero-asset desktop game engine featuring a crisp `640x360` integer nearest-neighbor renderer, toggleable CRT shader overlay, 34 mathematically synthesized 8-bit chiptune SFX, and instant Vietnamese/English (`i18n`) localization across 20 complete board, card, party, and physics sports games.
- Built 4 reusable domain engines (`GridBoardEngine`, `CardTableEngine`, `Physics2DEngine` at fixed `1/360s` substepped timestep, and `NetworkEngine`) supporting Minimax/Alpha-Beta/Monte-Carlo AI bots, multi-way poker side pots, and deterministic billiards/curling/bowling physics.
- Designed an authoritative Host–Client TCP protocol (`4-byte length-prefixed JSON`) with UDP `5556` LAN discovery and per-player anti-cheat state filtering (`get_state_for_player`) so hidden hands, ships, and party roles never leak to clients.
- Automated standalone Windows `.exe` packaging via PyInstaller with procedural multi-resolution `.ico` generation, persistent `save_data/` JSON storage, and a 40+ test `pytest` suite covering game rules, AI, physics determinism, and localhost multiplayer.

### Tiếng Việt (Copy-Ready cho CV / Portfolio)
**Xochipilli — Bộ 20 Game Board & Tabletop Phong Cách Retro Arcade (Python, `pygame-ce`, TCP/UDP)**
- Tự thiết kế kiến trúc game desktop không dùng file tài nguyên ngoài (zero-asset): render pixel art chuẩn `640x360` với phóng đại nguyên nearest-neighbor, bộ lọc CRT scanline, 34 hiệu ứng âm thanh chiptune 8-bit tổng hợp bằng toán học và chuyển đổi song ngữ Việt/Anh tức thì (`F4`) cho trọn bộ 20 game.
- Xây dựng 4 engine dùng lại (`GridBoardEngine`, `CardTableEngine`, `Physics2DEngine` fixed-timestep `1/360s`, và `NetworkEngine`) tích hợp AI (Minimax Alpha-Beta, Monte Carlo, Probability Heatmap), bộ đếm Side-Pot Poker và vật lý bi-a/curling/bowling ổn định.
- Triển khai giao thức mạng LAN/Direct IP mô hình Host–Client (TCP `length-prefixed JSON` + UDP `5556` tự tìm phòng) với cơ chế lọc trạng thái chống gian lận theo từng người chơi (`get_state_for_player`), giấu tuyệt đối bài ẩn, tàu và vai trò bí mật.
- Tự động hóa quy trình đóng gói `.exe` độc lập trên Windows (tự sinh icon `.ico` từ code, lưu High Score bền vững ngoài `_MEIPASS`, tạo Desktop shortcut) kèm bộ kiểm thử tự động `pytest` bao phủ luật chơi, AI, vật lý và đồng bộ mạng.
