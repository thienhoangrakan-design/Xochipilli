# Recording `docs/demo.gif` (15-Second Portfolio Showcase)

Use **ScreenToGif** (free, open-source for Windows) to capture a crisp 15-second arcade showcase at `docs/demo.gif` so `README.md` displays an animated preview on GitHub.

## Recommended Settings
- **Window size**: Run `Xochipilli.exe` (or `python main.py`) at the default **`1280x720`** (or resize to **`640x360`** for ultra-compact file size).
- **Capture Region**: Snap the **ScreenToGif Recorder** tightly to the inner game window.
- **Frame Rate**: **15 FPS** (`15` fps gives smooth 60->15 pixel motion while keeping GIF size under `5 MB`).
- **Duration**: ~**15 seconds** total.

## 4-Scene Storyboard (15s)
1. **0s–3s (Title Screen)**: Aztec Neon Mask + blinking `PRESS ENTER / INSERT COIN` -> press `ENTER`.
2. **3s–6s (4-Shelf Hub)**: Scroll quickly through the 4 Arcade Shelves & press `F4` once to showcase live `VI <-> EN` switching.
3. **6s–12s (Live Gameplay)**: Launch **8-Ball Pool** or **Cờ Gánh** or **Poker** for 2–3 quick moves/shots with neon particle bursts.
4. **12s–15s (Hall of Fame)**: Press `ESC` -> open **Hall of Fame** (`H`) to finish on the arcade leaderboard.

## Save Location
Export via **Save as -> Gif -> Encoder: ScreenToGif (or FFmpeg)** directly to:
```text
docs/demo.gif
```
