"""Registry of all 20 Xochipilli games grouped into 4 Arcade Shelves."""

from __future__ import annotations

from core.base_game import GameMeta, GameRegistry
from core.palette import (
    ARCADE_MAGENTA,
    COIN_GOLD,
    DANGER_RED,
    ELECTRIC_CYAN,
    LASER_GREEN,
    NEON_ORANGE,
    NEON_PURPLE,
    PARCHMENT,
    RETRO_FELT,
    RETRO_ICE,
    RETRO_WOOD,
)
from core.pixel_art import MEMORY_ICONS
from games.battleship import BattleshipGame
from games.billiards import BilliardsGame
from games.blackjack import BlackjackGame
from games.bowling import BowlingGame
from games.chinese_checkers import ChineseCheckersGame
from games.co_ganh import CoGanhGame
from games.coup import CoupGame
from games.curling import CurlingGame
from games.go import GoGame
from games.hanafuda import HanafudaGame
from games.hnefatafl import HnefataflGame
from games.love_letter import LoveLetterGame
from games.memory import MemoryGame
from games.monopoly import MonopolyGame
from games.nine_mens_morris import NineMensMorrisGame
from games.poker import PokerGame
from games.quoridor import QuoridorGame
from games.shogi import ShogiGame
from games.spyfall import SpyfallGame
from games.tictactoe import TicTacToeGame


def _make_icon(bg: str, fg: str, pattern: list[str]) -> list[str]:
    """Helper to build crisp 16x16 icons for all 20 cabinets."""
    out: list[str] = []
    for y in range(16):
        if y == 0 or y == 15:
            out.append("S" * 16)
            continue
        row_src = pattern[y - 1] if (y - 1) < len(pattern) else ".............."
        chars = ["S"]
        for x in range(14):
            ch = row_src[x] if x < len(row_src) else "."
            chars.append(bg if ch == "." else (fg if ch == "#" else ch))
        chars.append("S")
        out.append("".join(chars))
    return out


_PATTERNS: dict[str, list[str]] = {
    "tictactoe": [
        "....C....C....",
        "....C....C....",
        ".W.WC....C.MM.",
        "..W.C....CM..M",
        "CCCCCCCCCCHCCC".replace("H", "C"),
        "....C....C....",
        "..M.C.WW.C....",
        ".M.MCW..WC....",
        "CCCCCCCCCCHCCC".replace("H", "C"),
        "....C....C....",
        ".W.WC....C.MM.",
        "..W.C....CM..M",
        "....C....C....",
        "..............",
    ],
    "co_ganh": [
        "..............",
        "..WWWWWWWWWW..",
        "..WKKKKKKKKW..",
        "..WKCCCCCCKW..",
        "..WKCWWWWCKW..",
        "..WKCCCCCCKW..",
        "..WKKKKKKKKW..",
        "..WKMMMMMMKW..",
        "..WKMGGGGMKW..",
        "..WKMMMMMMKW..",
        "..WKKKKKKKKW..",
        "..WWWWWWWWWW..",
        "..............",
        "..............",
    ],
    "nine_mens_morris": [
        "..............",
        ".GGGGGGGGGGGG.",
        ".G..........G.",
        ".G.CCCCCCCC.G.",
        ".G.C......C.G.",
        ".G.C.MMMM.C.G.",
        ".G.C.M..M.C.G.",
        ".G.C.MMMM.C.G.",
        ".G.C......C.G.",
        ".G.CCCCCCCC.G.",
        ".G..........G.",
        ".GGGGGGGGGGGG.",
        "..............",
        "..............",
    ],
    "hnefatafl": [
        "..............",
        "....GGGGGG....",
        "....GWWWWG....",
        ".....GGGG.....",
        "..GGGGGGGGGG..",
        "..GCCWWWWCCG..",
        "..GCCWGGWCCG..",
        "..GCCWWWWCCG..",
        "..GGGGGGGGGG..",
        "....GCCCCG....",
        "....GCCCCG....",
        "..............",
        "..............",
        "..............",
    ],
    "quoridor": [
        "..............",
        "....OOOOOO....",
        "....O....O....",
        "..CCCC..MMMM..",
        "..C..C..M..M..",
        "..CCCC..MMMM..",
        "..............",
        "..OOOOOOOOOO..",
        "..OOOOOOOOOO..",
        "..............",
        "....CCCCCC....",
        "....CWWWWC....",
        "..............",
        "..............",
    ],
    "chinese_checkers": [
        "......CC......",
        ".....CCCC.....",
        ".GGGGGGGGGGGG.",
        "..GGGGGGGGGG..",
        "...MMMMMMMM...",
        "..LLLLLLLLLL..",
        ".LLLLLLLLLLLL.",
        "...PPPPPPPP...",
        ".....OOOO.....",
        "......OO......",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "go": [
        "..............",
        "..WWWW..KKKK..",
        ".WWWWWWKKKKKK.",
        ".WWWWWWKKKKKK.",
        "..WWWW..KKKK..",
        "..............",
        "..KKKK..WWWW..",
        ".KKKKKKWWWWWW.",
        ".KKKKKKWWWWWW.",
        "..KKKK..WWWW..",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "shogi": [
        "......GG......",
        ".....GGGG.....",
        "....GVVVVG....",
        "...GVVKKVVG...",
        "...GVKKKKVG...",
        "..GVVKKKKVVG..",
        "..GVVVKKVVVG..",
        "..GVVVVVVVVG..",
        "..GGGGGGGGGG..",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "blackjack": [
        ".WWWWWW.......",
        ".WKKRRW.WWWWWW",
        ".WKRRKW.WGGGGW",
        ".WKKKKW.WGGGGW",
        ".WWWWWW.WGKKGW",
        "........WGGGGW",
        "........WWWWWW",
        "..............",
        "...GGGGGGGG...",
        "...G..21..G...".replace("2", "C").replace("1", "C"),
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "poker": [
        "......KK......",
        ".....KKKK.....",
        "....KKKKKK....",
        "...KKKKKKKK...",
        "..KKKKKKKKKK..",
        "..KKKKKKKKKK..",
        "...KK.KK.KK...",
        "......KK......",
        "....KKKKKK....",
        "..............",
        "...RRRRRRRR...",
        "...GGGGGGGG...",
        "..............",
        "..............",
    ],
    "hanafuda": [
        "..WWWWWWWWWW..",
        "..WRRRRRRRRW..",
        "..WRRWWWWWRW..",
        "..WRWWWWWWWR..",
        "..WRRWWWWWRW..",
        "..WRRRRRRRRW..",
        "..WKKKKKKKKW..",
        "..WKKLLLLKKW..",
        "..WKLLLLLLKW..",
        "..WKKKKKKKKW..",
        "..WWWWWWWWWW..",
        "..............",
        "..............",
        "..............",
    ],
    "love_letter": [
        "..............",
        ".WWWWWWWWWWWW.",
        ".WWMMMMMMMMWW.",
        ".WWMWRRRRMWWW.",
        ".WWMWRRRRMWWW.",
        ".WWMMRRRRMMWW.",
        ".WWWWWRRWWWWW.",
        ".WWWWWWWWWWWW.",
        ".WWWWWWWWWWWW.",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "coup": [
        "..............",
        "..G...GG...G..",
        "..GG.GGGG.GG..",
        "..GGGGGGGGGG..",
        "..GGRGGGGGRG..",
        "..GGGGGGGGGG..",
        "..KKKKKKKKKK..",
        "...CCCCCCCC...",
        "...CCCCCCCC...",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "battleship": [
        "..............",
        "......CC......",
        "......CC......",
        "...CCCCCCCC...",
        "..WWWWWWWWWW..",
        ".WWWWWWWWWWWW.",
        "..IIIIIIIIII..",
        "..RRR....RRR..",
        "..III....III..",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "monopoly": [
        "..............",
        "....LLLLLL....",
        "...LLLLLLLL...",
        "..LLLLLLLLLL..",
        "..WWWWWWWWWW..",
        "..WGGWWWWGGW..",
        "..WWWWWWWWWW..",
        "..GGGGGGGGGG..",
        "..G..GGGG..G..",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "spyfall": [
        "..............",
        "....KKKKKK....",
        "...KKKKKKKK...",
        "..KKKKKKKKKK..",
        ".KKKKKKKKKKKK.",
        "....CCCCCC....",
        "...CCWWWWCC...",
        "....CCCCCC....",
        ".....GGGG.....",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "pool": [
        "..............",
        "....KKKKKK....",
        "..KKKKKKKKKK..",
        ".KKKKWWWWKKKK.",
        ".KKKWKKKKWKKK.",
        ".KKKKWWWWKKKK.",
        ".KKKWKKKKWKKK.",
        ".KKKKWWWWKKKK.",
        "..KKKKKKKKKK..",
        "....KKKKKK....",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "curling": [
        "..............",
        "....GGGGGG....",
        "...GGGGGGGG...",
        "..RRRRRRRRRR..",
        ".RRRRRRRRRRRR.",
        ".RRRRRRRRRRRR.",
        ".CCCCCCCCCCCC.",
        "..CCCCCCCCCC..",
        "...WWWWWWWW...",
        "..............",
        "..............",
        "..............",
        "..............",
        "..............",
    ],
    "bowling": [
        "......WW......",
        ".....WWWW.....",
        ".....RRRR.....",
        ".....WWWW.....",
        "....WWWWWW....",
        "....WWWWWW....",
        "....WWWWWW....",
        ".....WWWW.....",
        "..KKKK........",
        ".KKKKKK.......",
        ".KKKKKK.......",
        "..KKKK........",
        "..............",
        "..............",
    ],
}


def build_game_registry() -> GameRegistry:
    """Register all 20 Xochipilli games across 4 shelves."""
    reg = GameRegistry()

    specs = [
        # --- Shelf 1: Strategy (8) ---
        GameMeta(
            id="tictactoe",
            shelf=1,
            name_key="game.tictactoe.name",
            desc_key="game.tictactoe.desc",
            rules_key="game.tictactoe.rules",
            icon_matrix=_make_icon("A", "C", _PATTERNS["tictactoe"]),
            min_players=2,
            max_players=2,
            implemented=True,
            game_cls=TicTacToeGame,
            accent_color=ELECTRIC_CYAN,
        ),
        GameMeta("co_ganh", 1, "game.co_ganh.name", "game.co_ganh.desc", "game.co_ganh.rules", _make_icon("D", "W", _PATTERNS["co_ganh"]), 2, 2, True, CoGanhGame, COIN_GOLD),
        GameMeta("nine_mens_morris", 1, "game.nine_mens_morris.name", "game.nine_mens_morris.desc", "game.nine_mens_morris.rules", _make_icon("B", "G", _PATTERNS["nine_mens_morris"]), 2, 2, True, NineMensMorrisGame, NEON_ORANGE),
        GameMeta("hnefatafl", 1, "game.hnefatafl.name", "game.hnefatafl.desc", "game.hnefatafl.rules", _make_icon("D", "G", _PATTERNS["hnefatafl"]), 2, 2, True, HnefataflGame, COIN_GOLD),
        GameMeta("quoridor", 1, "game.quoridor.name", "game.quoridor.desc", "game.quoridor.rules", _make_icon("B", "O", _PATTERNS["quoridor"]), 2, 2, True, QuoridorGame, NEON_ORANGE),
        GameMeta("chinese_checkers", 1, "game.chinese_checkers.name", "game.chinese_checkers.desc", "game.chinese_checkers.rules", _make_icon("A", "L", _PATTERNS["chinese_checkers"]), 2, 6, True, ChineseCheckersGame, LASER_GREEN),
        GameMeta("go", 1, "game.go.name", "game.go.desc", "game.go.rules", _make_icon("D", "W", _PATTERNS["go"]), 2, 2, True, GoGame, RETRO_WOOD),
        GameMeta("shogi", 1, "game.shogi.name", "game.shogi.desc", "game.shogi.rules", _make_icon("D", "G", _PATTERNS["shogi"]), 2, 2, True, ShogiGame, PARCHMENT),
        # --- Shelf 2: Cards & Mind (6) ---
        GameMeta(
            id="memory",
            shelf=2,
            name_key="game.memory.name",
            desc_key="game.memory.desc",
            rules_key="game.memory.rules",
            icon_matrix=MEMORY_ICONS["crown"],
            min_players=2,
            max_players=2,
            implemented=True,
            game_cls=MemoryGame,
            accent_color=ARCADE_MAGENTA,
        ),
        GameMeta("blackjack", 2, "game.blackjack.name", "game.blackjack.desc", "game.blackjack.rules", _make_icon("F", "W", _PATTERNS["blackjack"]), 1, 4, True, BlackjackGame, RETRO_FELT, score_label_key="bj.chips_score"),
        GameMeta("poker", 2, "game.poker.name", "game.poker.desc", "game.poker.rules", _make_icon("F", "K", _PATTERNS["poker"]), 2, 6, True, PokerGame, DANGER_RED, score_label_key="bj.chips_score"),
        GameMeta("hanafuda", 2, "game.hanafuda.name", "game.hanafuda.desc", "game.hanafuda.rules", _make_icon("B", "R", _PATTERNS["hanafuda"]), 2, 2, True, HanafudaGame, ARCADE_MAGENTA),
        GameMeta("love_letter", 2, "game.love_letter.name", "game.love_letter.desc", "game.love_letter.rules", _make_icon("B", "M", _PATTERNS["love_letter"]), 2, 4, True, LoveLetterGame, NEON_PURPLE),
        GameMeta("coup", 2, "game.coup.name", "game.coup.desc", "game.coup.rules", _make_icon("B", "G", _PATTERNS["coup"]), 2, 6, True, CoupGame, COIN_GOLD),
        # --- Shelf 3: Party & Tactics (3) ---
        GameMeta("battleship", 3, "game.battleship.name", "game.battleship.desc", "game.battleship.rules", _make_icon("I", "C", _PATTERNS["battleship"]), 2, 2, True, BattleshipGame, RETRO_ICE),
        GameMeta("monopoly", 3, "game.monopoly.name", "game.monopoly.desc", "game.monopoly.rules", _make_icon("F", "L", _PATTERNS["monopoly"]), 2, 4, True, MonopolyGame, LASER_GREEN, score_label_key="mono.net_worth_score"),
        GameMeta("spyfall", 3, "game.spyfall.name", "game.spyfall.desc", "game.spyfall.rules", _make_icon("B", "C", _PATTERNS["spyfall"]), 3, 8, True, SpyfallGame, NEON_PURPLE),
        # --- Shelf 4: Arcade Sports (3) ---
        GameMeta("pool", 4, "game.pool.name", "game.pool.desc", "game.pool.rules", _make_icon("F", "W", _PATTERNS["pool"]), 2, 2, True, BilliardsGame, LASER_GREEN),
        GameMeta("curling", 4, "game.curling.name", "game.curling.desc", "game.curling.rules", _make_icon("I", "R", _PATTERNS["curling"]), 2, 2, True, CurlingGame, RETRO_ICE),
        GameMeta("bowling", 4, "game.bowling.name", "game.bowling.desc", "game.bowling.rules", _make_icon("D", "W", _PATTERNS["bowling"]), 1, 4, True, BowlingGame, NEON_ORANGE),
    ]

    for meta in specs:
        reg.register(meta)
    return reg
