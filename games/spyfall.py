"""Spyfall / Undercover — 3-8P social deduction (LAN Party Chat + Offline Pass-and-Play)."""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass
from typing import Any

import pygame

from core.app import VIRTUAL_H, VIRTUAL_W
from core.base_game import BaseGame
from core.card_engine import ActionLog, CardRenderer
from core.palette import (
    ARCADE_MAGENTA,
    ARCADE_VOID,
    COIN_GOLD,
    CRISP_WHITE,
    CRT_SLATE,
    DANGER_RED,
    DEEP_CABINET,
    ELECTRIC_CYAN,
    LASER_GREEN,
    NEON_ORANGE,
    NEON_PURPLE,
    dim_color,
)
from core.pixel_art import ParticleSystem, draw_panel, make_arcade_grid_bg
from ui.widgets import PixelButton, TextInput

# 20 Bilingual Spyfall Locations, each with 6 bilingual roles
SPYFALL_LOCATIONS: tuple[dict[str, Any], ...] = (
    {"vi": "Trạm vũ trụ", "en": "Space Station", "roles_vi": ["Chỉ huy", "Phi công", "Kỹ sư", "Bác sĩ", "Nhà khoa học", "Du khách"], "roles_en": ["Commander", "Pilot", "Engineer", "Doctor", "Scientist", "Tourist"]},
    {"vi": "Tàu ngầm", "en": "Submarine", "roles_vi": ["Thuyền trưởng", "Hoa tiêu", "Kỹ thuật Sonar", "Đầu bếp", "Thủy thủ", "Kỹ sư"], "roles_en": ["Captain", "Navigator", "Sonar Tech", "Cook", "Sailor", "Engineer"]},
    {"vi": "Rạp xiếc", "en": "Circus Tent", "roles_vi": ["Chú hề", "Nghệ sĩ đu dây", "Huấn luyện sư tử", "Ảo thuật gia", "Bán vé", "Khán giả"], "roles_en": ["Clown", "Acrobat", "Lion Tamer", "Magician", "Ticket Seller", "Spectator"]},
    {"vi": "Ngân hàng", "en": "Bank", "roles_vi": ["Giám đốc", "Giao dịch viên", "Bảo vệ", "Khách hàng", "Kiểm toán", "Kẻ trộm"], "roles_en": ["Manager", "Teller", "Security Guard", "Customer", "Auditor", "Robber"]},
    {"vi": "Bãi biển", "en": "Beach", "roles_vi": ["Cứu hộ", "Người lướt sóng", "Bán kem", "Nhiếp ảnh gia", "Du khách", "Nhân viên dù"], "roles_en": ["Lifeguard", "Surfer", "Ice Cream Vendor", "Photographer", "Tourist", "Attendant"]},
    {"vi": "Bệnh viện", "en": "Hospital", "roles_vi": ["Bác sĩ phẫu thuật", "Y tá", "Bệnh nhân", "Dược sĩ", "Thực tập sinh", "Bảo vệ"], "roles_en": ["Surgeon", "Nurse", "Patient", "Pharmacist", "Intern", "Security"]},
    {"vi": "Khách sạn", "en": "Hotel", "roles_vi": ["Lễ tân", "Khuân vác", "Quản lý", "Phục vụ phòng", "Khách VIP", "Đầu bếp"], "roles_en": ["Receptionist", "Bellhop", "Manager", "Housekeeper", "VIP Guest", "Chef"]},
    {"vi": "Máy bay", "en": "Airplane", "roles_vi": ["Cơ trưởng", "Tiếp viên", "Hành khách", "Kỹ sư bay", "Cảnh sát ngầm", "Cơ phó"], "roles_en": ["Captain", "Flight Attendant", "Passenger", "Flight Engineer", "Air Marshal", "Co-Pilot"]},
    {"vi": "Trường học", "en": "School", "roles_vi": ["Hiệu trưởng", "Giáo viên", "Học sinh", "Bảo vệ", "Lao công", "Thủ thư"], "roles_en": ["Principal", "Teacher", "Student", "Guard", "Janitor", "Librarian"]},
    {"vi": "Đồn cảnh sát", "en": "Police Station", "roles_vi": ["Thanh tra", "Cảnh sát trưởng", "Nghi phạm", "Luật sư", "Pháp y", "Thư ký"], "roles_en": ["Detective", "Chief", "Suspect", "Lawyer", "Forensic", "Clerk"]},
    {"vi": "Nhà hàng 5 sao", "en": "5-Star Restaurant", "roles_vi": ["Bếp trưởng", "Phục vụ bàn", "Chuyên gia rượu", "Thực khách", "Phê bình ẩm thực", "Thu ngân"], "roles_en": ["Head Chef", "Waiter", "Sommelier", "Diner", "Food Critic", "Host"]},
    {"vi": "Tàu cướp biển", "en": "Pirate Ship", "roles_vi": ["Thuyền trưởng", "Hoa tiêu", "Pháo thủ", "Tù binh", "Đầu bếp", "Chú vẹt"], "roles_en": ["Captain", "Navigator", "Cannoneer", "Prisoner", "Cook", "Lookout"]},
    {"vi": "Xưởng phim", "en": "Movie Studio", "roles_vi": ["Đạo diễn", "Diễn viên chính", "Quay phim", "Hóa trang", "Diễn viên đóng thế", "Biên kịch"], "roles_en": ["Director", "Lead Actor", "Cameraman", "Makeup Artist", "Stunt Double", "Writer"]},
    {"vi": "Siêu thị", "en": "Supermarket", "roles_vi": ["Thu ngân", "Nhân viên kho", "Khách hàng", "Bảo vệ", "Bán thịt", "Quản lý"], "roles_en": ["Cashier", "Stocker", "Shopper", "Guard", "Butcher", "Manager"]},
    {"vi": "Rạp chiếu phim", "en": "Cinema", "roles_vi": ["Bán bắp rang", "Soát vé", "Kỹ thuật máy chiếu", "Khán giả", "Quản lý", "Lao công"], "roles_en": ["Popcorn Seller", "Usher", "Projectionist", "Moviegoer", "Manager", "Cleaner"]},
    {"vi": "Viện bảo tàng", "en": "Museum", "roles_vi": ["Hướng dẫn viên", "Nhà khảo cổ", "Bảo vệ", "Du khách", "Họa sĩ", "Giám tuyển"], "roles_en": ["Tour Guide", "Archaeologist", "Guard", "Visitor", "Artist", "Curator"]},
    {"vi": "Sân vận động", "en": "Stadium", "roles_vi": ["Cầu thủ", "Trọng tài", "Huấn luyện viên", "Bình luận viên", "Cổ động viên", "Bác sĩ sân"], "roles_en": ["Player", "Referee", "Coach", "Commentator", "Fan", "Medic"]},
    {"vi": "Công viên giải trí", "en": "Theme Park", "roles_vi": ["Vận hành tàu lượn", "Người mặc thú bông", "Bán vé", "Du khách", "Nhiếp ảnh gia", "Bảo vệ"], "roles_en": ["Ride Operator", "Mascot", "Ticket Seller", "Visitor", "Photographer", "Security"]},
    {"vi": "Căn cứ quân sự", "en": "Military Base", "roles_vi": ["Đại tá", "Lính gác", "Phi công", "Bác sĩ quân y", "Kỹ sư radar", "Tân binh"], "roles_en": ["Colonel", "Sentry", "Pilot", "Medic", "Radar Tech", "Recruit"]},
    {"vi": "Quán Cà phê Arcade", "en": "Arcade Cafe", "roles_vi": ["Pha chế", "Kỹ thuật máy game", "Game thủ", "Thu ngân", "Streamer", "Quản lý"], "roles_en": ["Barista", "Cabinet Tech", "Gamer", "Cashier", "Streamer", "Manager"]},
)

# 25 Bilingual Undercover Word Pairs (Civilian Word A, Undercover Word B)
UNDERCOVER_PAIRS: tuple[tuple[str, str, str, str], ...] = (
    ("Cà phê", "Trà sữa", "Coffee", "Milk Tea"),
    ("Mèo", "Hổ", "Cat", "Tiger"),
    ("Bóng đá", "Bóng rổ", "Soccer", "Basketball"),
    ("Pizza", "Burger", "Pizza", "Burger"),
    ("Đàn Guitar", "Đàn Piano", "Guitar", "Piano"),
    ("Mặt trời", "Mặt trăng", "Sun", "Moon"),
    ("Xe máy", "Xe đạp", "Motorbike", "Bicycle"),
    ("Máy bay", "Trực thăng", "Airplane", "Helicopter"),
    ("Biển", "Hồ bơi", "Ocean", "Swimming Pool"),
    ("Mùa hè", "Mùa xuân", "Summer", "Spring"),
    ("Phở", "Bún bò", "Pho", "Beef Noodle"),
    ("Cam", "Quýt", "Orange", "Tangerine"),
    ("Táo", "Lê", "Apple", "Pear"),
    ("Kính râm", "Kính cận", "Sunglasses", "Glasses"),
    ("Đồng hồ đeo tay", "Đồng hồ báo thức", "Wristwatch", "Alarm Clock"),
    ("Bút bi", "Bút chì", "Ballpoint Pen", "Pencil"),
    ("Sách giấy", "Truyện tranh", "Novel", "Comic Book"),
    ("Rạp phim", "Nhà hát", "Cinema", "Theater"),
    ("Bác sĩ", "Y tá", "Doctor", "Nurse"),
    ("Cảnh sát", "Lính cứu hỏa", "Police", "Firefighter"),
    ("Sư tử", "Báo gấm", "Lion", "Leopard"),
    ("Gấu trúc", "Gấu Bắc Cực", "Panda", "Polar Bear"),
    ("Kem", "Sữa chua", "Ice Cream", "Yogurt"),
    ("Cầu lông", "Quần vợt", "Badminton", "Tennis"),
    ("Laptop", "Máy tính bảng", "Laptop", "Tablet"),
)


@dataclass
class PartyPlayer:
    player_id: int
    name: str
    alive: bool = True


class SpyfallGame(BaseGame):
    """Spyfall & Undercover Party Game for 3-8 players (LAN Party + Offline Pass-and-Play)."""

    def __init__(self, app, session, meta=None) -> None:
        super().__init__(app, session, meta)
        self._rng = random.Random()
        self.bg_surf = make_arcade_grid_bg(VIRTUAL_W, VIRTUAL_H) if app is not None else None
        self.particles = ParticleSystem()
        self.log = ActionLog(max_lines=6)

        self.players: list[PartyPlayer] = []
        self.variant: str = "spyfall"  # "spyfall" | "undercover"
        self.mr_white_enabled: bool = False
        self.timer_total: float = 300.0
        self.timer_remaining: float = 300.0

        self.phase: str = "setup"
        # "setup" | "pass_shield" | "pass_reveal" | "discuss" | "voting" | "round_over"
        self.winner_team: str | None = None  # "civilians" | "spy" | "undercover"
        self.winner: int | None = None

        # Authoritative secrets (filtered strictly in get_state_for_player)
        self._spy_id: int | None = None
        self._location_idx: int = 0
        self._role_indices: dict[int, int] = {}

        self._pair_idx: int = 0
        self._undercover_id: int | None = None
        self._mr_white_id: int | None = None

        # Pass-and-Play / Privacy & Voting
        self.pass_index: int = 0
        self.card_hidden_local: bool = False
        self.show_locations_ref: bool = False
        self.guess_mode: bool = False
        self.votes: dict[int, int] = {}  # voter_pid -> target_pid
        self.chat_log: list[str] = []
        self.round_result_detail: str = ""

        # Client filtered view caches
        self._client_my_role: str = ""
        self._client_my_loc: int | None = None
        self._client_my_role_idx: int = 0
        self._client_my_word: str = ""
        self._client_is_mr_white: bool = False

        # UI controls
        self.btn_var_spy = PixelButton((110, 108, 195, 28), "", lambda: self._set_variant("spyfall"), border=ELECTRIC_CYAN, font_size="sm")
        self.btn_var_uc = PixelButton((335, 108, 195, 28), "", lambda: self._set_variant("undercover"), border=NEON_ORANGE, font_size="sm")
        self.btn_mr_white = PixelButton((110, 152, 195, 26), "", self._toggle_mr_white, border=CRISP_WHITE, font_size="xs")
        self.btn_time_3 = PixelButton((335, 152, 60, 26), "3m", lambda: self._set_timer(180), font_size="xs")
        self.btn_time_5 = PixelButton((402, 152, 60, 26), "5m", lambda: self._set_timer(300), font_size="xs")
        self.btn_time_8 = PixelButton((469, 152, 60, 26), "8m", lambda: self._set_timer(480), font_size="xs")
        self.btn_start_round = PixelButton((200, 238, 240, 34), "", self._on_start_round, border=LASER_GREEN, hover_border=COIN_GOLD, font_size="md")

        # Pass-and-play buttons
        self.btn_pass_show = PixelButton((190, 200, 260, 34), "", self._on_pass_show, border=COIN_GOLD, font_size="sm")
        self.btn_pass_next = PixelButton((190, 266, 260, 30), "", self._on_pass_next, border=LASER_GREEN, font_size="sm")

        # Discuss / Vote / Spy Guess controls
        self.btn_toggle_hide = PixelButton((16, 224, 156, 22), "", self._toggle_local_hide, border=CRT_SLATE, font_size="xs")
        self.btn_locations = PixelButton((16, 252, 156, 22), "", self._toggle_locations_ref, border=ELECTRIC_CYAN, font_size="xs")
        self.btn_guess_loc = PixelButton((16, 280, 156, 24), "", self._toggle_guess_mode, border=DANGER_RED, font_size="xs")
        self.btn_call_vote = PixelButton((462, 326, 162, 26), "", self._on_call_vote, border=COIN_GOLD, font_size="xs")

        self.in_chat = TextInput((186, 326, 206, 26), placeholder="...", max_len=36, font_size="xs")
        self.btn_send_chat = PixelButton((396, 326, 58, 26), "", self._on_send_chat, border=ELECTRIC_CYAN, font_size="xs")

        self.btn_new_round = PixelButton((220, 326, 200, 26), "", lambda: self.submit_action({"type": "reset_setup"}), border=LASER_GREEN, font_size="sm")

        self._vote_rects: list[tuple[int, pygame.Rect]] = []
        self._loc_rects: list[tuple[int, pygame.Rect]] = []
        self.reset()

    @property
    def is_lan(self) -> bool:
        return self.session is not None and self.session.mode in ("host", "client")

    def _build_players(self) -> list[PartyPlayer]:
        if self.session is not None and self.session.players:
            out = [
                PartyPlayer(player_id=int(p["player_id"]), name=str(p.get("name", f"P{int(p['player_id']) + 1}"))[:11])
                for p in self.session.players[:8]
            ]
            if len(out) >= 3:
                return out
        return [PartyPlayer(i, f"P{i + 1}") for i in range(4)]

    def reset(self, seed: int | None = None) -> None:
        self._rng = random.Random(seed)
        self.players = self._build_players()
        self.phase = "setup"
        self.winner_team = None
        self.winner = None
        self._spy_id = None
        self._undercover_id = None
        self._mr_white_id = None
        self._role_indices.clear()
        self.votes.clear()
        self.chat_log.clear()
        self.pass_index = 0
        self.card_hidden_local = False
        self.show_locations_ref = False
        self.guess_mode = False
        self.timer_remaining = self.timer_total
        self.round_result_detail = ""
        self.log.clear()

    def _start_round(self, variant: str, mr_white: bool, duration: float, seed: int | None = None) -> None:
        rng = random.Random(seed) if seed is not None else self._rng
        self.variant = variant if variant in ("spyfall", "undercover") else "spyfall"
        self.mr_white_enabled = bool(mr_white) and len(self.players) >= 4
        self.timer_total = float(duration)
        self.timer_remaining = self.timer_total
        self.winner_team = None
        self.winner = None
        self.votes.clear()
        self.chat_log.clear()
        self.pass_index = 0
        self.card_hidden_local = False
        self.show_locations_ref = False
        self.guess_mode = False
        self.round_result_detail = ""
        for p in self.players:
            p.alive = True

        pids = [p.player_id for p in self.players]
        if self.variant == "spyfall":
            self._spy_id = rng.choice(pids)
            self._location_idx = rng.randrange(len(SPYFALL_LOCATIONS))
            self._role_indices = {}
            role_pool = list(range(6))
            rng.shuffle(role_pool)
            ri = 0
            for pid in pids:
                if pid != self._spy_id:
                    self._role_indices[pid] = role_pool[ri % len(role_pool)]
                    ri += 1
        else:
            self._pair_idx = rng.randrange(len(UNDERCOVER_PAIRS))
            shuffled = list(pids)
            rng.shuffle(shuffled)
            self._undercover_id = shuffled[0]
            self._mr_white_id = shuffled[1] if self.mr_white_enabled else None

        self.phase = "discuss" if self.is_lan else "pass_shield"
        self.log.clear()
        self.log.push(self.t("spy.log_started"))

    def _finish_round(self, team: str, detail: str) -> None:
        self.winner_team = team
        self.round_result_detail = detail
        self.phase = "round_over"
        self.guess_mode = False
        self.show_locations_ref = False
        if team == "civilians":
            # Assign winner to first civilian so BaseGame.get_winner() is informative
            civ = next((p.player_id for p in self.players if p.player_id not in (self._spy_id, self._undercover_id, self._mr_white_id)), 0)
            self.winner = civ
        else:
            self.winner = self._spy_id if self.variant == "spyfall" else self._undercover_id
        self.log.push(detail)
        self.play_sfx("win")
        self.particles.emit_burst(320, 170, [COIN_GOLD, ELECTRIC_CYAN])

    def _resolve_vote_target(self, target_pid: int) -> None:
        if not (0 <= target_pid < len(self.players)):
            return
        tgt = self.players[target_pid]
        tgt.alive = False

        if self.variant == "spyfall":
            if target_pid == self._spy_id:
                self._finish_round("civilians", self.t("spy.res_spy_caught", name=tgt.name))
            else:
                spy_name = self.players[self._spy_id].name if self._spy_id is not None else "?"
                self._finish_round("spy", self.t("spy.res_spy_escaped", accused=tgt.name, spy=spy_name))
            return

        # Undercover elimination & check win condition
        alive = [p for p in self.players if p.alive]
        impostors_alive = [p for p in alive if p.player_id in (self._undercover_id, self._mr_white_id)]
        civs_alive = [p for p in alive if p.player_id not in (self._undercover_id, self._mr_white_id)]

        if not impostors_alive:
            self._finish_round("civilians", self.t("spy.res_uc_caught", name=tgt.name))
        elif len(civs_alive) <= len(impostors_alive):
            uc_name = self.players[self._undercover_id].name if self._undercover_id is not None else "?"
            self._finish_round("undercover", self.t("spy.res_uc_win", name=uc_name))
        else:
            self.votes.clear()
            self.phase = "discuss"
            self.log.push(self.t("spy.log_eliminated", name=tgt.name))
            self.play_sfx("hit")

    def apply_action(self, player_id: int, action: dict[str, Any]) -> tuple[bool, str]:
        if not isinstance(action, dict):
            return False, "invalid_action"
        atype = action.get("type")

        if atype == "reset_setup":
            if self.is_authoritative:
                self.reset()
                return True, ""
            return False, "only_host"

        if atype == "start_round":
            if self.phase != "setup":
                return False, "wrong_phase"
            if self.is_lan and player_id != 0:
                return False, "only_host"
            var = str(action.get("variant", self.variant))
            mrw = bool(action.get("mr_white", self.mr_white_enabled))
            dur = float(action.get("duration", self.timer_total))
            seed = action.get("seed")
            self._start_round(var, mrw, dur, seed=seed)
            self.play_sfx("deal")
            return True, ""

        if atype == "pass_reveal":
            if self.phase != "pass_shield":
                return False, "wrong_phase"
            self.phase = "pass_reveal"
            self.play_sfx("flip")
            return True, ""

        if atype == "pass_next":
            if self.phase != "pass_reveal":
                return False, "wrong_phase"
            self.pass_index += 1
            if self.pass_index >= len(self.players):
                self.phase = "discuss"
                self.play_sfx("bell")
            else:
                self.phase = "pass_shield"
                self.play_sfx("click")
            return True, ""

        if atype == "chat":
            if self.phase not in ("discuss", "voting"):
                return False, "wrong_phase"
            txt = str(action.get("text", "")).strip()
            if not txt:
                return False, "empty_chat"
            sender = self.players[player_id].name if 0 <= player_id < len(self.players) else f"P{player_id + 1}"
            line = f"{sender}: {txt[:36]}"
            self.chat_log.append(line)
            if len(self.chat_log) > 12:
                self.chat_log = self.chat_log[-12:]
            self.log.push(line)
            self.play_sfx("click")
            return True, ""

        if atype == "call_vote":
            if self.phase != "discuss":
                return False, "wrong_phase"
            self.votes.clear()
            self.phase = "voting"
            self.guess_mode = False
            self.play_sfx("bell")
            self.log.push(self.t("spy.log_vote_called"))
            return True, ""

        if atype == "guess_location":
            if self.variant != "spyfall" or self.phase not in ("discuss", "voting"):
                return False, "cannot_guess"
            if player_id != self._spy_id:
                return False, "only_spy_can_guess"
            try:
                loc_idx = int(action.get("location_idx", -1))
            except (TypeError, ValueError):
                return False, "invalid_location"
            if not (0 <= loc_idx < len(SPYFALL_LOCATIONS)):
                return False, "invalid_location"
            lang = self.app.i18n.lang if self.app else "vi"
            loc_name = SPYFALL_LOCATIONS[self._location_idx][lang]
            if loc_idx == self._location_idx:
                self._finish_round("spy", self.t("spy.res_guess_ok", loc=loc_name))
            else:
                self._finish_round("civilians", self.t("spy.res_guess_fail", loc=loc_name))
            return True, ""

        if atype == "vote":
            if self.phase != "voting":
                return False, "wrong_phase"
            try:
                tgt = int(action.get("target", -1))
            except (TypeError, ValueError):
                return False, "invalid_target"
            if not (0 <= tgt < len(self.players)) or not self.players[tgt].alive:
                return False, "invalid_target"

            if not self.is_lan:
                # Offline pass-and-play: single group vote picks the eliminated player directly
                self._resolve_vote_target(tgt)
                return True, ""

            if not self.players[player_id].alive:
                return False, "dead_cannot_vote"
            self.votes[player_id] = tgt
            self.play_sfx("click")
            alive_ids = [p.player_id for p in self.players if p.alive]
            if all(pid in self.votes for pid in alive_ids):
                counts = Counter(self.votes.values())
                top_pid, top_votes = counts.most_common(1)[0]
                tied = [pid for pid, cnt in counts.items() if cnt == top_votes]
                if len(tied) > 1:
                    self.votes.clear()
                    self.phase = "discuss"
                    self.log.push(self.t("spy.log_vote_tie"))
                else:
                    self._resolve_vote_target(top_pid)
            return True, ""

        return False, "unknown_action"

    def get_bot_turn_player(self) -> int | None:
        return None

    def get_bot_action(self, player_id: int, difficulty: str = "easy") -> dict[str, Any] | None:
        return None

    def _current_word_for(self, pid: int, lang: str) -> tuple[str, bool]:
        pair = UNDERCOVER_PAIRS[self._pair_idx]
        word_a = pair[0] if lang == "vi" else pair[2]
        word_b = pair[1] if lang == "vi" else pair[3]
        if pid == self._mr_white_id:
            return "", True
        if pid == self._undercover_id:
            return word_b, False
        return word_a, False

    def get_state_for_player(self, player_id: int) -> dict[str, Any]:
        lang = self.app.i18n.lang if self.app else "vi"
        reveal_all = self.phase == "round_over"

        my_role = ""
        my_location: int | None = None
        my_role_idx = 0
        my_word = ""
        is_mr_white = False

        if self.phase != "setup":
            if self.variant == "spyfall":
                if player_id == self._spy_id:
                    my_role = "spy"
                    my_location = None
                else:
                    my_role = "civilian"
                    my_location = self._location_idx
                    my_role_idx = self._role_indices.get(player_id, 0)
            else:
                my_word, is_mr_white = self._current_word_for(player_id, lang)
                my_role = "mr_white" if is_mr_white else "civilian"

        return {
            "phase": self.phase,
            "variant": self.variant,
            "mr_white_enabled": self.mr_white_enabled,
            "timer_total": self.timer_total,
            "timer_remaining": self.timer_remaining,
            "players": [{"player_id": p.player_id, "name": p.name, "alive": p.alive} for p in self.players],
            "my_role": my_role,
            "my_location": my_location,
            "my_role_idx": my_role_idx,
            "my_word": my_word,
            "is_mr_white": is_mr_white,
            "votes_cast": list(self.votes.keys()),
            "chat_log": list(self.chat_log),
            "winner_team": self.winner_team,
            "winner": self.winner,
            "round_result_detail": self.round_result_detail,
            # Secrets ONLY exposed once round_over!
            "spy_id": self._spy_id if reveal_all else None,
            "location_idx": self._location_idx if reveal_all else None,
            "undercover_id": self._undercover_id if reveal_all else None,
            "mr_white_id": self._mr_white_id if reveal_all else None,
            "pair_idx": self._pair_idx if reveal_all else None,
        }

    def apply_remote_state(self, state: dict[str, Any]) -> None:
        self.phase = str(state.get("phase", "setup"))
        self.variant = str(state.get("variant", "spyfall"))
        self.mr_white_enabled = bool(state.get("mr_white_enabled", False))
        self.timer_total = float(state.get("timer_total", 300.0))
        self.timer_remaining = float(state.get("timer_remaining", 300.0))
        self.winner_team = state.get("winner_team")
        self.winner = state.get("winner")
        self.round_result_detail = str(state.get("round_result_detail", ""))
        self.chat_log = list(state.get("chat_log", []))
        self.log.load(self.chat_log)

        self._client_my_role = str(state.get("my_role", ""))
        self._client_my_loc = state.get("my_location")
        self._client_my_role_idx = int(state.get("my_role_idx", 0))
        self._client_my_word = str(state.get("my_word", ""))
        self._client_is_mr_white = bool(state.get("is_mr_white", False))

        self._spy_id = state.get("spy_id")
        if state.get("location_idx") is not None:
            self._location_idx = int(state["location_idx"])
        self._undercover_id = state.get("undercover_id")
        self._mr_white_id = state.get("mr_white_id")
        if state.get("pair_idx") is not None:
            self._pair_idx = int(state["pair_idx"])

        rebuilt = []
        for pd in state.get("players", []):
            rebuilt.append(PartyPlayer(player_id=int(pd["player_id"]), name=str(pd["name"]), alive=bool(pd.get("alive", True))))
        if rebuilt:
            self.players = rebuilt

    def is_game_over(self) -> bool:
        return self.phase == "round_over"

    def get_winner(self) -> int | None:
        return self.winner

    def _set_variant(self, v: str) -> None:
        self.variant = v

    def _toggle_mr_white(self) -> None:
        if len(self.players) >= 4:
            self.mr_white_enabled = not self.mr_white_enabled

    def _set_timer(self, sec: float) -> None:
        self.timer_total = sec
        self.timer_remaining = sec

    def _on_start_round(self) -> None:
        self.submit_action({"type": "start_round", "variant": self.variant, "mr_white": self.mr_white_enabled, "duration": self.timer_total})

    def _on_pass_show(self) -> None:
        self.submit_action({"type": "pass_reveal"})

    def _on_pass_next(self) -> None:
        self.submit_action({"type": "pass_next"})

    def _toggle_local_hide(self) -> None:
        self.card_hidden_local = not self.card_hidden_local

    def _toggle_locations_ref(self) -> None:
        self.show_locations_ref = not self.show_locations_ref
        if self.show_locations_ref:
            self.guess_mode = False

    def _toggle_guess_mode(self) -> None:
        self.guess_mode = not self.guess_mode
        if self.guess_mode:
            self.show_locations_ref = False

    def _on_call_vote(self) -> None:
        self.submit_action({"type": "call_vote"})

    def _on_send_chat(self) -> None:
        txt = self.in_chat.text.strip()
        if txt and self.submit_action({"type": "chat", "text": txt}):
            self.in_chat.text = ""

    def handle_event(self, event: pygame.event.Event) -> None:
        audio = self.app.audio if self.app else None
        if self.phase == "setup":
            if not self.is_lan or self.local_player_id == 0:
                for btn in (self.btn_var_spy, self.btn_var_uc, self.btn_mr_white, self.btn_time_3, self.btn_time_5, self.btn_time_8, self.btn_start_round):
                    if btn.handle_event(event, audio=audio):
                        return
            return

        if self.phase == "pass_shield":
            self.btn_pass_show.handle_event(event, audio=audio)
            return

        if self.phase == "pass_reveal":
            self.btn_pass_next.handle_event(event, audio=audio)
            return

        if self.phase == "round_over":
            if self.is_authoritative:
                self.btn_new_round.handle_event(event, audio=audio)
            return

        # Discuss or Voting
        if self.phase == "discuss":
            if self.is_lan:
                self.in_chat.handle_event(event)
                if self.btn_send_chat.handle_event(event, audio=audio):
                    return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN and self.in_chat.text.strip():
                    self._on_send_chat()
                    return
                if self.btn_toggle_hide.handle_event(event, audio=audio):
                    return

            if self.variant == "spyfall":
                if self.btn_locations.handle_event(event, audio=audio):
                    return
                is_spy = (not self.is_lan) or (self._spy_id == self.local_player_id or self._client_my_role == "spy")
                if is_spy and self.btn_guess_loc.handle_event(event, audio=audio):
                    return
            if self.btn_call_vote.handle_event(event, audio=audio):
                return

        if self.guess_mode and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for loc_i, r in self._loc_rects:
                if r.collidepoint(event.pos):
                    self.submit_action({"type": "guess_location", "location_idx": loc_i})
                    return

        if self.phase == "voting" and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for pid, r in self._vote_rects:
                if r.collidepoint(event.pos):
                    self.submit_action({"type": "vote", "target": pid})
                    return

    def update(self, dt: float) -> None:
        self.particles.update(dt)
        self.in_chat.update(dt)
        if self.is_authoritative and self.phase == "discuss":
            self.timer_remaining = max(0.0, self.timer_remaining - dt)
            if self.timer_remaining <= 0.0:
                self.phase = "voting"
                self.play_sfx("bell")
                self._dirty_sync = True

    def _get_secret_card_info(self, pid: int, lang: str) -> tuple[str, str, str, RGB]:
        """Return (role_icon, title, subtitle, accent) for player pid."""
        if self.is_lan and not self.is_authoritative:
            if self.variant == "spyfall":
                if self._client_my_role == "spy":
                    return ("spy", self.t("spy.role_spy"), self.t("spy.spy_hint"), DANGER_RED)
                loc = SPYFALL_LOCATIONS[self._client_my_loc or 0]
                roles = loc["roles_vi"] if lang == "vi" else loc["roles_en"]
                rname = roles[self._client_my_role_idx % len(roles)]
                return ("civilian", loc[lang], rname, ELECTRIC_CYAN)
            if self._client_is_mr_white:
                return ("mr_white", self.t("spy.role_mr_white"), self.t("spy.mr_white_hint"), CRISP_WHITE)
            return ("civilian", self._client_my_word, self.t("spy.uc_word_hint"), COIN_GOLD)

        if self.variant == "spyfall":
            if pid == self._spy_id:
                return ("spy", self.t("spy.role_spy"), self.t("spy.spy_hint"), DANGER_RED)
            loc = SPYFALL_LOCATIONS[self._location_idx]
            roles = loc["roles_vi"] if lang == "vi" else loc["roles_en"]
            rname = roles[self._role_indices.get(pid, 0) % len(roles)]
            return ("civilian", loc[lang], rname, ELECTRIC_CYAN)

        word, is_mw = self._current_word_for(pid, lang)
        if is_mw:
            return ("mr_white", self.t("spy.role_mr_white"), self.t("spy.mr_white_hint"), CRISP_WHITE)
        return ("civilian", word, self.t("spy.uc_word_hint"), COIN_GOLD)

    def draw(self, surface: pygame.Surface) -> None:
        if self.bg_surf is not None:
            surface.blit(self.bg_surf, (0, 0))
        else:
            surface.fill(ARCADE_VOID)

        fonts = self.app.fonts if self.app else None
        lang = self.app.i18n.lang if self.app else "vi"
        panel = pygame.Rect(8, 36, 624, 280)
        draw_panel(surface, panel, fill=DEEP_CABINET, border=NEON_PURPLE, accent=ELECTRIC_CYAN, shadow=False)

        if self.phase == "setup":
            if fonts is not None:
                fonts.draw_text(surface, self.t("spy.setup_title", n=len(self.players)), (320, 62), size="lg", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, self.t("spy.choose_variant"), (320, 90), size="xs", color=ELECTRIC_CYAN, align="center")
                self.btn_var_spy.active = self.variant == "spyfall"
                self.btn_var_uc.active = self.variant == "undercover"
                self.btn_var_spy.draw(surface, fonts, label_override="SPYFALL (20 LOC)")
                self.btn_var_uc.draw(surface, fonts, label_override="UNDERCOVER (25 WORDS)")

                self.btn_mr_white.enabled = self.variant == "undercover" and len(self.players) >= 4
                self.btn_mr_white.active = self.mr_white_enabled
                mw_lbl = self.t("spy.mr_white_on") if self.mr_white_enabled else self.t("spy.mr_white_off")
                self.btn_mr_white.draw(surface, fonts, label_override=mw_lbl)

                self.btn_time_3.active = self.timer_total == 180
                self.btn_time_5.active = self.timer_total == 300
                self.btn_time_8.active = self.timer_total == 480
                for tb in (self.btn_time_3, self.btn_time_5, self.btn_time_8):
                    tb.draw(surface, fonts)

                mode_lbl = self.t("spy.mode_lan") if self.is_lan else self.t("spy.mode_pass")
                fonts.draw_text(surface, mode_lbl, (320, 206), size="sm", color=LASER_GREEN, align="center")
                if not self.is_lan or self.local_player_id == 0:
                    self.btn_start_round.draw(surface, fonts, label_override=self.t("spy.start_round"))
                else:
                    fonts.draw_text(surface, self.t("lobby.connected_wait"), (320, 250), size="sm", color=COIN_GOLD, align="center")
            return

        if self.phase == "pass_shield":
            p = self.players[self.pass_index % len(self.players)]
            if fonts is not None:
                fonts.draw_text(surface, self.t("spy.pass_title", name=p.name), (320, 118), size="lg", color=COIN_GOLD, bold=True, align="center")
                fonts.draw_text(surface, self.t("spy.pass_warn"), (320, 152), size="sm", color=CRISP_WHITE, align="center")
                self.btn_pass_show.draw(surface, fonts, label_override=self.t("spy.btn_show_secret"))
            return

        if self.phase == "pass_reveal":
            p = self.players[self.pass_index % len(self.players)]
            icon, title, sub, acc = self._get_secret_card_info(p.player_id, lang)
            CardRenderer.draw_role_card(surface, pygame.Rect(274, 72, 92, 108), icon, title=p.name, accent=acc, fonts=fonts, face_up=True)
            if fonts is not None:
                fonts.draw_text(surface, title, (320, 198), size="lg", color=acc, bold=True, align="center")
                fonts.draw_text(surface, sub, (320, 224), size="sm", color=CRISP_WHITE, align="center")
                self.btn_pass_next.draw(surface, fonts, label_override=self.t("spy.btn_hide_next"))
            return

        # Discuss / Voting / Round Over
        # Left column: Secret Card & Timer
        left_box = pygame.Rect(14, 44, 162, 266)
        draw_panel(surface, left_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        mins, secs = divmod(int(self.timer_remaining), 60)
        if fonts is not None:
            t_col = DANGER_RED if self.timer_remaining < 30 else COIN_GOLD
            fonts.draw_text(surface, f"{mins:02d}:{secs:02d}", (left_box.centerx, left_box.top + 14), size="lg", color=t_col, bold=True, align="center")

        if self.is_lan:
            icon, title, sub, acc = self._get_secret_card_info(self.local_player_id, lang)
            show_face = (not self.card_hidden_local) or (self.phase == "round_over")
            CardRenderer.draw_role_card(surface, pygame.Rect(55, 78, 80, 96), icon, accent=acc, fonts=fonts, face_up=show_face)
            if fonts is not None:
                if show_face:
                    fonts.draw_text(surface, title[:18], (left_box.centerx, 184), size="xs", color=acc, bold=True, align="center")
                    fonts.draw_text(surface, sub[:20], (left_box.centerx, 198), size="xs", color=CRISP_WHITE, align="center")
                else:
                    fonts.draw_text(surface, self.t("spy.hidden_label"), (left_box.centerx, 188), size="xs", color=CRT_SLATE, align="center")
                if self.phase == "discuss":
                    self.btn_toggle_hide.draw(surface, fonts, label_override=self.t("spy.btn_show" if self.card_hidden_local else "spy.btn_hide"))
        else:
            if fonts is not None:
                fonts.draw_text(surface, self.t("spy.pass_discuss_tag"), (left_box.centerx, 118), size="xs", color=LASER_GREEN, bold=True, align="center")

        if self.variant == "spyfall" and self.phase == "discuss":
            if fonts is not None:
                self.btn_locations.draw(surface, fonts, label_override=self.t("spy.btn_locations"))
                is_spy = (not self.is_lan) or (self._spy_id == self.local_player_id or self._client_my_role == "spy")
                if is_spy:
                    self.btn_guess_loc.draw(surface, fonts, label_override=self.t("spy.btn_guess_loc"))

        # Right / Center area: Locations grid, Voting grid, Round Over reveal, or Chat log
        main_box = pygame.Rect(184, 44, 438, 266)
        draw_panel(surface, main_box, fill=ARCADE_VOID, border=CRT_SLATE, shadow=False)
        self._loc_rects.clear()
        self._vote_rects.clear()

        if (self.show_locations_ref or self.guess_mode) and self.phase == "discuss":
            if fonts is not None:
                hdr = self.t("spy.guess_title") if self.guess_mode else self.t("spy.locations_title")
                fonts.draw_text(surface, hdr, (main_box.centerx, main_box.top + 12), size="sm", color=DANGER_RED if self.guess_mode else ELECTRIC_CYAN, bold=True, align="center")
            for idx, loc in enumerate(SPYFALL_LOCATIONS):
                col = idx % 4
                row = idx // 4
                lr = pygame.Rect(main_box.left + 8 + col * 106, main_box.top + 28 + row * 45, 102, 40)
                self._loc_rects.append((idx, lr))
                draw_panel(surface, lr, fill=DEEP_CABINET, border=DANGER_RED if self.guess_mode else CRT_SLATE, shadow=False)
                if fonts is not None:
                    lines = fonts.wrap_text(loc[lang], lr.w - 8, size="xs")
                    ly = lr.top + 8
                    for ln in lines[:2]:
                        fonts.draw_text(surface, ln, (lr.centerx, ly), size="xs", color=CRISP_WHITE, align="center")
                        ly += 12

        elif self.phase == "voting":
            if fonts is not None:
                fonts.draw_text(surface, self.t("spy.vote_title"), (main_box.centerx, main_box.top + 16), size="md", color=COIN_GOLD, bold=True, align="center")
            for i, p in enumerate(self.players):
                col = i % 2
                row = i // 2
                vr = pygame.Rect(main_box.left + 16 + col * 206, main_box.top + 42 + row * 48, 196, 40)
                if p.alive:
                    self._vote_rects.append((p.player_id, vr))
                draw_panel(surface, vr, fill=DEEP_CABINET if p.alive else dim_color(ARCADE_VOID, 0.7), border=ELECTRIC_CYAN if p.alive else DANGER_RED, shadow=False)
                if fonts is not None:
                    lbl = p.name + (" (OUT)" if not p.alive else "")
                    fonts.draw_text(surface, lbl, vr.center, size="sm", color=CRISP_WHITE if p.alive else DANGER_RED, bold=True, align="center")

        elif self.phase == "round_over":
            if fonts is not None:
                win_lbl = self.t("spy.win_" + str(self.winner_team or "civilians"))
                fonts.draw_text(surface, win_lbl, (main_box.centerx, main_box.top + 36), size="lg", color=COIN_GOLD, bold=True, align="center")
                lines = fonts.wrap_text(self.round_result_detail, main_box.w - 32, size="sm")
                ly = main_box.top + 74
                for ln in lines[:3]:
                    fonts.draw_text(surface, ln, (main_box.centerx, ly), size="sm", color=LASER_GREEN, align="center")
                    ly += 18
                if self.variant == "spyfall":
                    spy_n = self.players[self._spy_id].name if self._spy_id is not None else "?"
                    loc_n = SPYFALL_LOCATIONS[self._location_idx][lang]
                    fonts.draw_text(surface, f"SPY: {spy_n}  •  {loc_n}", (main_box.centerx, main_box.top + 148), size="sm", color=ELECTRIC_CYAN, bold=True, align="center")
                else:
                    pair = UNDERCOVER_PAIRS[self._pair_idx]
                    wa = pair[0] if lang == "vi" else pair[2]
                    wb = pair[1] if lang == "vi" else pair[3]
                    uc_n = self.players[self._undercover_id].name if self._undercover_id is not None else "?"
                    fonts.draw_text(surface, f"A: {wa}  |  B ({uc_n}): {wb}", (main_box.centerx, main_box.top + 148), size="sm", color=NEON_ORANGE, bold=True, align="center")

        else:
            # Discuss chat & roster
            if fonts is not None:
                roster_txt = ", ".join(p.name for p in self.players if p.alive)
                fonts.draw_text(surface, f"{self.t('spy.alive')}: {roster_txt}"[:56], (main_box.left + 10, main_box.top + 8), size="xs", color=ELECTRIC_CYAN, bold=True)
                cy = main_box.top + 30
                for msg in self.chat_log[-10:]:
                    fonts.draw_text(surface, msg, (main_box.left + 10, cy), size="xs", color=CRISP_WHITE)
                    cy += 18

        # Bottom control strip
        pygame.draw.rect(surface, ARCADE_VOID, (0, 320, VIRTUAL_W, 40))
        pygame.draw.line(surface, CRT_SLATE, (0, 320), (VIRTUAL_W, 320))
        if fonts is not None:
            if self.phase == "discuss":
                if self.is_lan:
                    self.in_chat.draw(surface, fonts)
                    self.btn_send_chat.draw(surface, fonts, label_override=self.t("spy.send"))
                self.btn_call_vote.draw(surface, fonts, label_override=self.t("spy.call_vote"))
            elif self.phase == "round_over" and self.is_authoritative:
                self.btn_new_round.draw(surface, fonts, label_override=self.t("spy.new_round"))

        self.particles.draw(surface)
