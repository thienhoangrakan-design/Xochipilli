"""Release automation for Xochipilli: procedural .ico generation, PyInstaller .exe build, and Desktop shortcut."""

from __future__ import annotations

import argparse
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.palette import ARCADE_VOID, CHAR_PALETTE, COIN_GOLD, DEEP_CABINET, ELECTRIC_CYAN
from core.pixel_art import AZTEC_MASK_MATRIX

DEFAULT_DIST_DIR = Path(r"D:\Xochipilli")
ICON_SIZES: tuple[int, ...] = (32, 64, 256)


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    body = chunk_type + data
    crc = zlib.crc32(body) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + body + struct.pack(">I", crc)


def encode_png_rgba(width: int, height: int, rgba: bytes) -> bytes:
    """Encode raw top-down RGBA bytes into a valid PNG byte stream using stdlib only."""
    expected = width * height * 4
    if len(rgba) != expected:
        raise ValueError(f"Expected {expected} RGBA bytes, got {len(rgba)}")

    stride = width * 4
    scanlines = bytearray()
    for y in range(height):
        scanlines.append(0)  # Filter type 0 (None)
        row_start = y * stride
        scanlines.extend(rgba[row_start : row_start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(scanlines), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _build_base_32_badge() -> list[list[tuple[int, int, int, int]]]:
    """Build a 32x32 RGBA pixel badge framing the 24x24 Aztec Neon Flower Mask."""
    size = 32
    pixels: list[list[tuple[int, int, int, int]]] = [
        [(0, 0, 0, 0) for _ in range(size)] for _ in range(size)
    ]

    for y in range(size):
        for x in range(size):
            # 2px beveled transparent corners for clean desktop badge silhouette
            corner_dist = min(x, size - 1 - x) + min(y, size - 1 - y)
            if corner_dist < 2:
                continue

            is_outer_edge = (
                x in (0, size - 1)
                or y in (0, size - 1)
                or corner_dist == 2
            )
            is_inner_bevel = x in (1, size - 2) or y in (1, size - 2)
            if is_outer_edge:
                pixels[y][x] = (*COIN_GOLD, 255)
            elif is_inner_bevel:
                is_corner_accent = (x < 5 or x >= size - 5) and (y < 5 or y >= size - 5)
                color = ELECTRIC_CYAN if is_corner_accent else DEEP_CABINET
                pixels[y][x] = (*color, 255)
            else:
                pixels[y][x] = (*ARCADE_VOID, 255)

    offset_x = 4
    offset_y = 4
    for my, row in enumerate(AZTEC_MASK_MATRIX):
        for mx, ch in enumerate(row):
            if ch in (".", " "):
                continue
            rgb = CHAR_PALETTE.get(ch)
            if rgb is not None:
                pixels[offset_y + my][offset_x + mx] = (*rgb, 255)

    return pixels


def render_aztec_icon_rgba(size: int) -> bytes:
    """Render the 32x32 Aztec Mask badge scaled by exact nearest-neighbor to `size`."""
    if size < 32 or size % 32 != 0:
        raise ValueError(f"Icon size must be a multiple of 32, got {size}")
    base = _build_base_32_badge()
    scale = size // 32
    out = bytearray(size * size * 4)
    idx = 0
    for y in range(size):
        src_row = base[y // scale]
        for x in range(size):
            r, g, b, a = src_row[x // scale]
            out[idx] = r
            out[idx + 1] = g
            out[idx + 2] = b
            out[idx + 3] = a
            idx += 4
    return bytes(out)


def build_ico_from_pngs(images: list[tuple[int, int, bytes]], out_path: Path) -> Path:
    """Pack PNG images into a Windows multi-resolution .ico file using struct."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    header = struct.pack("<HHH", 0, 1, len(images))
    dir_size = 6 + 16 * len(images)
    offset = dir_size
    entries = bytearray()
    payload = bytearray()

    for w, h, png_bytes in images:
        bw = 0 if w >= 256 else w
        bh = 0 if h >= 256 else h
        entries.extend(
            struct.pack(
                "<BBBBHHII",
                bw,
                bh,
                0,
                0,
                1,
                32,
                len(png_bytes),
                offset,
            )
        )
        payload.extend(png_bytes)
        offset += len(png_bytes)

    out_path.write_bytes(header + bytes(entries) + bytes(payload))
    return out_path


def generate_xochipilli_ico(out_path: Path) -> Path:
    """Generate build_assets/xochipilli.ico from procedural Aztec Mask pixel art."""
    png_entries: list[tuple[int, int, bytes]] = []
    for sz in ICON_SIZES:
        rgba = render_aztec_icon_rgba(sz)
        png_bytes = encode_png_rgba(sz, sz, rgba)
        png_entries.append((sz, sz, png_bytes))
    return build_ico_from_pngs(png_entries, out_path)


def ensure_pyinstaller() -> None:
    """Ensure PyInstaller is available in the active Python environment without editing requirements.txt."""
    probe = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--version"],
        capture_output=True,
        text=True,
    )
    if probe.returncode == 0:
        print(f"[build_release] PyInstaller {probe.stdout.strip()} detected.")
        return
    print("[build_release] Installing PyInstaller...")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "pyinstaller"],
        check=True,
    )


def build_executable(repo_root: Path, ico_path: Path, dist_dir: Path) -> Path:
    """Build standalone Xochipilli.exe into dist_dir and clean temporary PyInstaller build artifacts."""
    dist_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--noconsole",
        "--clean",
        "--name",
        "Xochipilli",
        "--icon",
        str(ico_path),
        "--distpath",
        str(dist_dir),
        "--hidden-import",
        "games.registry",
        str(repo_root / "main.py"),
    ]
    print(f"[build_release] Running: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=str(repo_root), check=True)

    exe_path = dist_dir / "Xochipilli.exe"
    if not exe_path.is_file():
        raise FileNotFoundError(f"Expected built executable not found at {exe_path}")

    # Clean only temporary PyInstaller artifacts (build/ and Xochipilli.spec)
    temp_build = repo_root / "build"
    temp_spec = repo_root / "Xochipilli.spec"
    if temp_build.is_dir():
        shutil.rmtree(temp_build, ignore_errors=True)
    if temp_spec.is_file():
        temp_spec.unlink(missing_ok=True)

    return exe_path


def create_desktop_shortcut(exe_path: Path) -> Path:
    """Create Xochipilli.lnk on the real Windows Desktop (supports OneDrive Desktop redirection)."""
    exe_str = str(exe_path).replace("'", "''")
    work_str = str(exe_path.parent).replace("'", "''")
    desc = "Xochipilli - 20 Retro Arcade Board Games"
    ps_script = (
        "$desktop = [Environment]::GetFolderPath('Desktop'); "
        "if (-not $desktop) { $desktop = Join-Path $env:USERPROFILE 'Desktop' }; "
        "$lnk = Join-Path $desktop 'Xochipilli.lnk'; "
        "$ws = New-Object -ComObject WScript.Shell; "
        "$sc = $ws.CreateShortcut($lnk); "
        f"$sc.TargetPath = '{exe_str}'; "
        f"$sc.WorkingDirectory = '{work_str}'; "
        f"$sc.IconLocation = '{exe_str},0'; "
        f"$sc.Description = '{desc}'; "
        "$sc.Save(); "
        "Write-Output $lnk"
    )
    res = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_script],
        capture_output=True,
        text=True,
        check=True,
    )
    shortcut_path = Path(res.stdout.strip().splitlines()[-1])
    print(f"[build_release] Desktop shortcut created: {shortcut_path}")
    return shortcut_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Xochipilli.exe and Windows Desktop shortcut.")
    parser.add_argument(
        "--dist-dir",
        type=Path,
        default=DEFAULT_DIST_DIR,
        help=r"Target output directory for Xochipilli.exe (default: D:\Xochipilli).",
    )
    parser.add_argument(
        "--icon-only",
        action="store_true",
        help="Only generate build_assets/xochipilli.ico and exit.",
    )
    parser.add_argument(
        "--skip-shortcut",
        action="store_true",
        help="Build Xochipilli.exe without creating the Desktop shortcut.",
    )
    args = parser.parse_args(argv)

    ico_path = ROOT_DIR / "build_assets" / "xochipilli.ico"
    generate_xochipilli_ico(ico_path)
    print(f"[build_release] Generated icon: {ico_path}")
    if args.icon_only:
        return 0

    ensure_pyinstaller()
    exe_path = build_executable(ROOT_DIR, ico_path, args.dist_dir)
    size_mb = exe_path.stat().st_size / (1024 * 1024)
    print(f"[build_release] Built executable: {exe_path} ({size_mb:.2f} MB)")

    if not args.skip_shortcut:
        create_desktop_shortcut(exe_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
