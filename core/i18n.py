"""Bilingual (Vietnamese / English) localization dictionary for Xochipilli."""

from __future__ import annotations

from typing import Any


TRANSLATIONS: dict[str, dict[str, str]] = {
    "vi": {
        "app.title": "XOCHIPILLI",
        "app.subtitle": "BỘ SƯU TẬP 20 BOARD GAME RETRO ARCADE",
        "title.insert_coin": "NHÉT XU / BẤM PHÍM BẤT KỲ",
        "title.press_hint": "ENTER • SPACE • CLICK CHUỘT",
        "title.footer": "ĐỒ HỌA PIXEL 640x360 • ÂM THANH 8-BIT • LAN/IP",
        "hud.hub": "HUB",
        "hud.restart": "CHƠI LẠI",
        "hud.rules": "LUẬT (?)",
        "hud.crt_on": "CRT:BẬT",
        "hud.crt_off": "CRT:TẮT",
        "hud.sfx_on": "ÂM:BẬT",
        "hud.sfx_off": "ÂM:TẮT",
        "hud.lang": "VI",
        "hud.mode_offline": "BOT:{diff}",
        "hud.mode_host": "HOST LAN",
        "hud.mode_client": "CLIENT LAN",
        "hub.header_title": "SẢNH ARCADE XOCHIPILLI",
        "hub.unlocked": "ĐÃ MỞ: {done}/{total}",
        "hub.hall_of_fame": "BẢNG VÀNG",
        "hub.filter_all": "TẤT CẢ (20)",
        "hub.shelf_1": "KỆ 1 — CHIẾN THUẬT",
        "hub.shelf_2": "KỆ 2 — BÀI & ĐẤU TRÍ",
        "hub.shelf_3": "KỆ 3 — TIỆC & CHIẾN TRẬN",
        "hub.shelf_4": "KỆ 4 — THỂ THAO VẬT LÝ",
        "hub.shelf_short_1": "1. CHIẾN THUẬT",
        "hub.shelf_short_2": "2. BÀI & TRÍ",
        "hub.shelf_short_3": "3. TIỆC",
        "hub.shelf_short_4": "4. THỂ THAO",
        "hub.play": "CHƠI NGAY",
        "hub.coming_soon": "SẮP RA MẮT",
        "hub.coming_soon_toast": "Trò chơi này sẽ mở ở các đợt tiếp theo!",
        "hub.players": "{min}-{max} người",
        "hub.players_fixed": "{min} người",
        "hub.best_score": "KỶ LỤC: {val}",
        "hub.no_score": "CHƯA CÓ KỶ LỤC",
        "hub.select_hint": "Chọn tủ máy để mở Lobby • Cuộn chuột để xem 4 kệ",
        "lobby.back": "< HUB",
        "lobby.tab_offline": "OFFLINE vs BOT",
        "lobby.tab_host": "TẠO PHÒNG LAN",
        "lobby.tab_join": "VÀO PHÒNG LAN/IP",
        "lobby.bot_diff": "ĐỘ KHÓ MÁY (BOT):",
        "lobby.easy": "BOT DỄ",
        "lobby.hard": "BOT KHÓ",
        "lobby.start_game": "BẮT ĐẦU CHƠI",
        "lobby.high_scores": "BẢNG KỶ LỤC (TOP 5)",
        "lobby.no_records": "Chưa có kỷ lục nào. Hãy chiến thắng!",
        "lobby.room_name": "TÊN PHÒNG:",
        "lobby.player_name": "TÊN BẠN:",
        "lobby.port": "CỔNG TCP:",
        "lobby.ip": "ĐỊA CHỈ IP:",
        "lobby.start_host": "MỞ PHÒNG LAN",
        "lobby.stop_host": "ĐÓNG PHÒNG",
        "lobby.start_match": "BẮT ĐẦU TRẬN",
        "lobby.waiting_guest": "Đang chờ người chơi 2 kết nối...",
        "lobby.guest_joined": "Đã kết nối: {name}",
        "lobby.lan_ip_info": "IP MẠNG LAN: {ip}:{port}  (Cùng máy: 127.0.0.1)",
        "lobby.scan_rooms": "PHÒNG LAN TÌM THẤY (UDP 5556):",
        "lobby.refresh": "LÀM MỚI",
        "lobby.no_rooms": "Chưa thấy phòng LAN nào. Có thể nhập IP trực tiếp bên dưới.",
        "lobby.connect": "KẾT NỐI",
        "lobby.disconnect": "NGẮT KẾT NỐI",
        "lobby.connecting": "Đang kết nối tới {ip}:{port}...",
        "lobby.connected_wait": "Đã vào phòng! Đang chờ Host bắt đầu...",
        "lobby.invalid_port": "Cổng mạng không hợp lệ (1-65535).",
        "lobby.invalid_ip": "Vui lòng nhập địa chỉ IP hợp lệ.",
        "lobby.connect_fail": "Kết nối thất bại: {err}",
        "lobby.host_fail": "Không thể mở cổng {port}: {err}",
        "lobby.room_players": "{cur}/{max} người",
        "lobby.seats_label": "SỐ GHẾ TRONG BÀN:",
        "lobby.seats_short": "GHẾ:",
        "lobby.fill_bots_on": "ĐIỀN BOT: BẬT",
        "lobby.fill_bots_off": "ĐIỀN BOT: TẮT",
        "lobby.party_mode": "CHẾ ĐỘ TRUYỀN MÁY (OFFLINE)",
        "lobby.pass_and_play_desc": "Mỗi người lần lượt xem bí mật rồi chuyền máy thảo luận.",
        "lobby.go_board_n": "BÀN CỜ: {n}x{n}",
        "lobby.shogi_9x9": "CHẾ ĐỘ: 9x9 CHUẨN",
        "lobby.shogi_5x5": "CHẾ ĐỘ: 5x5 MINISHOGI",
        "lobby.mono_classic": "LUẬT: CỔ ĐIỂN",
        "lobby.mono_fast": "LUẬT: NHANH 40 VÒNG",
        "hof.title": "BẢNG VÀNG 20 GAME",
        "hof.summary": "{games}/20 game có kỷ lục • {total} thành tích",
        "hof.no_entry": "CHƯA CÓ KỶ LỤC",
        "hof.footer_hint": "Phím mũi tên chọn • ENTER mở game • ESC quay về Sảnh",
        "rules.title": "HƯỚNG DẪN LUẬT NHANH",
        "rules.close": "ĐÓNG (ESC)",
        "hs.title": "KỶ LỤC MỚI!",
        "hs.subtitle": "Nhập 3 ký tự tên bạn (A-Z / 0-9)",
        "hs.score_label": "ĐIỂM / CHUỖI:",
        "hs.save": "LƯU KỶ LỤC",
        "hs.skip": "BỎ QUA",
        "net.disconnected_title": "MẤT KẾT NỐI MẠNG",
        "net.disconnected_body": "Phiên chơi LAN đã kết thúc: {reason}",
        "net.back_lobby": "VỀ LOBBY",
        "common.you": "BẠN",
        "common.p1": "P1",
        "common.p2": "P2",
        "common.bot": "BOT",
        "common.draw": "HÒA!",
        "common.win": "CHIẾN THẮNG!",
        "common.lose": "THẤT BẠI!",
        "common.p1_win": "P1 THẮNG!",
        "common.p2_win": "P2 THẮNG!",
        "common.your_turn": "LƯỢT CỦA BẠN",
        "common.wait_turn": "ĐANG CHỜ ĐỐI THỦ...",
        "common.bot_thinking": "BOT ĐANG NGHĨ...",
        "common.play_again": "CHƠI VÁN MỚI",
        "common.save_record": "LƯU KỶ LỤC",
        "common.score": "ĐIỂM",
        # --- 20 Games Metadata ---
        "game.tictactoe.name": "Tic-Tac-Toe",
        "game.tictactoe.desc": "Cờ Ca-rô 3x3 kinh điển. Đấu trí Minimax bất bại hoặc đấu LAN.",
        "game.tictactoe.rules": (
            "MỤC TIÊU:\n"
            "Xếp đủ 3 quân giống nhau theo hàng ngang, dọc hoặc đường chéo.\n\n"
            "CÁCH CHƠI:\n"
            "- P1 cầm quân X (Xanh Cyan), P2/Bot cầm quân O (Hồng Magenta).\n"
            "- Lần lượt nhấp vào 1 ô trống trên bàn 3x3.\n"
            "- Khi chơi với Bot, chuỗi thắng liên tiếp của bạn được ghi vào Bảng Kỷ Lục."
        ),
        "game.co_ganh.name": "Cờ Gánh",
        "game.co_ganh.desc": "Cờ dân gian Việt Nam: gánh kẹp và vây chuyển đổi quân đối thủ.",
        "game.co_ganh.rules": (
            "MỤC TIÊU:\n"
            "Chuyển toàn bộ 16 quân sang màu của bạn hoặc khiến địch hết nước đi.\n\n"
            "LUẬT CHƠI:\n"
            "- Đi 1 quân sang đỉnh trống kề theo đường nối (đỉnh chẵn có 8 hướng).\n"
            "- GÁNH: Dừng giữa 2 quân địch đối xứng -> cả 2 đổi màu thành quân bạn.\n"
            "- VÂY: Cụm quân địch hết khí (0 đỉnh trống kề) -> đổi màu cả cụm.\n"
            "- LUẬT MỞ: Mở khe giữa 2 quân mình không ăn sẽ buộc địch bước vào gánh!"
        ),
        "game.nine_mens_morris.name": "Cờ Chín Viên",
        "game.nine_mens_morris.desc": "Nine Men's Morris: tạo bộ 3 thẳng hàng để loại bỏ quân địch.",
        "game.nine_mens_morris.rules": (
            "MỤC TIÊU:\n"
            "Hạ đối thủ xuống dưới 3 quân hoặc chặn hết mọi nước đi.\n\n"
            "3 GIAI ĐOẠN:\n"
            "- ĐẶT QUÂN: Lần lượt đặt hết 9 quân vào 24 giao điểm.\n"
            "- DI CHUYỂN: Trượt quân sang ô trống kề đường nối.\n"
            "- BAY: Khi còn đúng 3 quân, được nhảy tới bất kỳ ô trống nào!\n"
            "- CỐI XAY: Xếp 3 quân thẳng hàng để xóa 1 quân địch (ưu tiên ngoài bộ 3)."
        ),
        "game.hnefatafl.name": "Hnefatafl",
        "game.hnefatafl.desc": "Cờ Viking bất đối xứng: hộ tống Vua thoát ra 4 góc bàn cờ.",
        "game.hnefatafl.rules": (
            "MỤC TIÊU:\n"
            "Phòng thủ đưa Vua chạm 1 trong 4 góc; Tấn công vây bắt Vua!\n\n"
            "LUẬT CHƠI:\n"
            "- Mọi quân đi thẳng ngang/dọc như Xe; chỉ Vua được dừng ở Ngai vàng & 4 góc.\n"
            "- KẸP ĂN: Kẹp quân thường của địch giữa 2 quân mình (hoặc góc/Ngai trống).\n"
            "- Không tự sát khi đi chen vào giữa 2 quân địch.\n"
            "- BẮT VUA: Cần vây kín Vua đủ 4 phía (hoặc 3 phía + Ngai vàng)."
        ),
        "game.quoridor.name": "Quoridor",
        "game.quoridor.desc": "Đua vượt mê cung bằng cách di chuyển quân hoặc dựng tường chặn.",
        "game.quoridor.rules": (
            "MỤC TIÊU:\n"
            "Đưa quân của bạn chạm hàng đối diện trước đối thủ (mỗi bên có 10 tường).\n\n"
            "CÁCH CHƠI:\n"
            "- ĐI QUÂN: Tiến 1 ô ngang/dọc, hoặc nhảy thẳng qua đầu đối thủ kề mặt.\n"
            "- Nếu sau lưng đối thủ có tường/mép bàn -> được nhảy chéo trái hoặc phải.\n"
            "- ĐẶT TƯỜNG (W / R xoay): Dựng tường dài 2 ô để kéo dài đường địch.\n"
            "- Cấm đặt tường chồng, cắt chữ thập hoặc bít kín hết đường tới đích!"
        ),
        "game.chinese_checkers.name": "Cờ Nhảy Sao",
        "game.chinese_checkers.desc": "Chinese Checkers: nhảy dây chuyền qua quân trên bàn sao 6 cánh.",
        "game.chinese_checkers.rules": (
            "MỤC TIÊU:\n"
            "Đưa đủ 10 quân sang tam giác đích đối diện trên bàn sao 121 lỗ.\n\n"
            "CÁCH CHƠI:\n"
            "- Hỗ trợ 2, 3, 4 hoặc 6 người chơi (Bot hoặc LAN).\n"
            "- Mỗi lượt chọn 1: trượt 1 ô kề HOẶC nhảy qua quân khác vào ô đối xứng.\n"
            "- ĐƯỢC NHẢY CHUỖI liên tiếp không giới hạn qua nhiều quân trong 1 lượt!\n"
            "- Không được ghép bước trượt 1 ô với bước nhảy."
        ),
        "game.go.name": "Cờ Vây (Go)",
        "game.go.desc": "Vây đất, tính khí và bắt tù binh trên bàn lưới chiến thuật.",
        "game.go.rules": (
            "MỤC TIÊU:\n"
            "Chiếm nhiều lãnh thổ + quân sống hơn đối thủ (Luật Trung Quốc, Komi 6.5/7.5).\n\n"
            "LUẬT CƠ BẢN:\n"
            "- Đen đi trước. Cụm quân hết Khí (0 giao điểm trống kề) sẽ bị bắt ngay.\n"
            "- CẤM TỰ SÁT (trừ khi nước đi đó ăn được quân địch để mở khí).\n"
            "- LUẬT CƯỚP (KO): Cấm đánh lặp lại nguyên trạng bàn cờ ngay trước đó.\n"
            "- Hai bên Pass liên tiếp -> chọn quân chết và bấm Chốt Điểm."
        ),
        "game.shogi.name": "Shogi",
        "game.shogi.desc": "Cờ tướng Nhật Bản: phong cấp quân và thả lại quân đã bắt.",
        "game.shogi.rules": (
            "MỤC TIÊU:\n"
            "Chiếu hết (Checkmate) Vua của đối thủ trên bàn 9x9 hoặc 5x5 Minishogi.\n\n"
            "LUẬT ĐẶC BIỆT:\n"
            "- PHONG CẤP: Đi vào/trong/ra vùng địch (3 hàng cuối) được nâng cấp quân.\n"
            "- THẢ QUÂN (KOMADAI): Quân ăn được chuyển thành quân dự bị để thả lại!\n"
            "- 3 CẤM THẢ TỐT/QUÂN: Cấm Nhị Bộ (2 Tốt thường cùng cột), cấm thả ô chết,\n"
            "  và cấm thả Tốt gây Chiếu hết ngay (Uchifuzume)."
        ),
        "game.memory.name": "Lật Thẻ Memory",
        "game.memory.desc": "Ghi nhớ vị trí 8 cặp biểu tượng Aztec để ghi điểm cao hơn.",
        "game.memory.rules": (
            "MỤC TIÊU:\n"
            "Tìm được nhiều cặp biểu tượng giống nhau hơn đối thủ trên lưới 4x4 (8 cặp).\n\n"
            "CÁCH CHƠI:\n"
            "- Mỗi lượt, lật tối đa 2 lá bài úp.\n"
            "- Nếu 2 lá giống nhau: Bạn ghi +1 điểm và ĐƯỢC ĐI TIẾP!\n"
            "- Nếu khác nhau: Cả hai lá sẽ úp lại sau 0.85 giây và đổi lượt.\n"
            "- Qua LAN, bài úp được máy Host bảo mật chống gian lận."
        ),
        "game.blackjack.name": "Blackjack",
        "game.blackjack.desc": "Rút bài chạm mốc 21 điểm, thách đấu nhà cái kiểu Arcade.",
        "game.blackjack.rules": (
            "MỤC TIÊU:\n"
            "Đạt tổng điểm gần 21 hơn Nhà cái mà không bị Quắc (> 21).\n\n"
            "LUẬT CHƠI:\n"
            "- J/Q/K = 10; Át (A) = 11 hoặc 1 (hiển thị vd 7/17).\n"
            "- Blackjack tự nhiên (2 lá = 21) trả 3:2. Nhà cái rút < 17, dừng >= 17.\n"
            "- Gấp đôi (Double): nhân đôi cược ở 2 lá đầu, rút đúng 1 lá.\n"
            "- Tách bài (Split): tách 2 lá đồng giá trị thành 2 tụ riêng."
        ),
        "game.poker.name": "Poker",
        "game.poker.desc": "Texas Hold'em đấu trí tố, theo, úp bài với bộ bài ẩn.",
        "game.poker.rules": (
            "MỤC TIÊU:\n"
            "Thắng Pot bằng bộ 5 lá mạnh nhất hoặc khiến mọi đối thủ úp bài.\n\n"
            "4 VÒNG CƯỢC:\n"
            "- Mỗi người nhận 2 lá tẩy; 5 lá chung mở dần qua Flop, Turn, River.\n"
            "- Chọn Úp (Fold), Xem (Check), Theo (Call), Tố (Raise) hoặc All-in.\n"
            "- Hỗ trợ Pot phụ (Side Pot) & chế độ tâm lý Real or Lies!"
        ),
        "game.hanafuda.name": "Hanafuda (Koi-Koi)",
        "game.hanafuda.desc": "Bài hoa Nhật Bản ghép bộ Yaku và cân nhắc hô Koi-Koi.",
        "game.hanafuda.rules": (
            "MỤC TIÊU:\n"
            "Ăn lá bài hoa cùng tháng (1-12) để ghép thành các bộ Yaku ghi điểm.\n\n"
            "CÁCH CHƠI:\n"
            "- Mỗi lượt đánh 1 lá trên tay xuống bàn (khớp tháng để ăn), rồi lật 1 lá nọc.\n"
            "- Tạo được Yaku mới -> chọn SHOBU (chốt điểm) hoặc KOI-KOI (đi tiếp x2).\n"
            "- Viền Vàng=Bright, Xanh=Animal, Hồng=Ribbon, Nâu=Chaff. Rê chuột xem tên!"
        ),
        "game.love_letter.name": "Love Letter",
        "game.love_letter.desc": "Suy luận bài ẩn với 16 lá nhân vật hoàng gia tốc độ cao.",
        "game.love_letter.rules": (
            "MỤC TIÊU:\n"
            "Là người sống sót cuối cùng hoặc cầm lá điểm cao nhất khi hết nọc.\n\n"
            "LUẬT ĐẶC BIỆT:\n"
            "- Đầu ván bỏ úp 1 lá (chơi 2 người mở thêm 3 lá ra bàn).\n"
            "- Cầm Nữ bá tước (7) + Vua (6) hoặc Hoàng tử (5) -> BẮT BUỘC đánh 7.\n"
            "- Thị nữ (4) miễn nhiễm 1 vòng; bỏ Công chúa (8) = thua ngay!"
        ),
        "game.coup.name": "Coup",
        "game.coup.desc": "Nói dối, lật tẩy và giữ mạng trong đấu trường chính trị.",
        "game.coup.rules": (
            "MỤC TIÊU:\n"
            "Loại bỏ hết 2 lá Influence của đối thủ để trở thành người cuối cùng.\n\n"
            "LUẬT CHƠI:\n"
            "- Bạn được phép nói dối sở hữu vai trò để dùng kỹ năng mạnh.\n"
            "- Đối thủ có 6 giây để Bỏ qua, Bắt nói dối (Challenge) hoặc Chặn (Block).\n"
            "- Bắt đúng: kẻ nói dối mất 1 lá. Bắt sai: người bắt mất 1 lá!"
        ),
        "game.battleship.name": "Battleship",
        "game.battleship.desc": "Dàn trận hạm đội bí mật và dò tọa độ đánh chìm tàu địch.",
        "game.battleship.rules": (
            "MỤC TIÊU:\n"
            "Đánh chìm toàn bộ 5 chiến hạm của đối thủ trên lưới radar 10x10.\n\n"
            "2 GIAI ĐOẠN:\n"
            "- XẾP TÀU: Đặt 5 tàu (5,4,3,3,2 ô) lên lưới trái. Phím R/chuột phải để xoay.\n"
            "- GIAO CHIẾN: Bấm ô trên radar phải để khai hỏa; trúng báo Đỏ, trượt báo Trắng.\n"
            "- Qua LAN, máy Host giấu kín tọa độ tàu chưa chìm chống nhìn trộm!"
        ),
        "game.monopoly.name": "Monopoly",
        "game.monopoly.desc": "Tung xúc xắc mua đất, xây nhà và thâu tóm bàn cờ tỷ phú.",
        "game.monopoly.rules": (
            "MỤC TIÊU:\n"
            "Làm đối thủ phá sản hoặc giàu nhất sau 40 vòng (Chế độ Nhanh).\n\n"
            "LUẬT CHUẨN ARCADE:\n"
            "- Từ chối mua đất trống -> ĐẤU GIÁ NGAY cho cả bàn (+$10 / +$50 / Bỏ).\n"
            "- Sở hữu đủ bộ màu để xây Nhà ĐỀU NHAU (quỹ 32 Nhà, 12 Khách sạn).\n"
            "- Thế chấp nhận 50% (không thu tiền thuê), chuộc trả 55%. Có Giao dịch!\n"
            "- 3 lần đôi liên tiếp -> Vào Tù. Bãi đậu xe không có thưởng jackpot."
        ),
        "game.spyfall.name": "Spyfall / Undercover",
        "game.spyfall.desc": "Tìm gián điệp ẩn mình qua câu hỏi chéo và từ khóa bí mật.",
        "game.spyfall.rules": (
            "MỤC TIÊU:\n"
            "Dân thường tìm ra Gián điệp / Kẻ nằm vùng; Gián điệp cố ẩn mình!\n\n"
            "2 BIẾN THỂ:\n"
            "- SPYFALL: 1 Gián điệp không biết địa điểm; có quyền đoán địa điểm để thắng.\n"
            "- UNDERCOVER: Dân giữ Từ A, Kẻ nằm vùng giữ Từ B gần giống.\n"
            "- Hỗ trợ LAN Chat 3-8 người & Truyền máy (Pass-and-Play) trên 1 PC."
        ),
        "game.pool.name": "Bida (8-Ball Pool)",
        "game.pool.desc": "Bida 8 bóng vật lý 2D góc nhìn từ trên xuống với lực đánh mượt.",
        "game.pool.rules": (
            "MỤC TIÊU:\n"
            "Dọn hết 7 bi nhóm mình (Trơn 1-7 hoặc Sọc 9-15) rồi đánh Bi 8 vào lỗ!\n\n"
            "LUẬT CHƠI:\n"
            "- Sau cú phá bi, bi hợp lệ đầu tiên rơi lỗ sẽ chia nhóm Trơn/Sọc.\n"
            "- Lỗi (rơi bi cái, đánh trượt, chạm sai bi) -> đối thủ đặt Bi cái tự do.\n"
            "- Rơi Bi 8 quá sớm hoặc kèm Bi cái = THUA NGAY! Nút 1/2/3 chỉnh độ xoáy."
        ),
        "game.curling.name": "Curling",
        "game.curling.desc": "Đẩy đá trên mặt băng ma sát thấp vào tâm bia để tính điểm.",
        "game.curling.rules": (
            "MỤC TIÊU:\n"
            "Đẩy đá gần tâm vàng (Button) hơn đối thủ qua 3 hiệp (mỗi bên 4 đá).\n\n"
            "CÁCH CHƠI:\n"
            "- Chỉnh hướng, độ xoáy (Q/E) và kéo/giữ chuột trái canh lực để đẩy.\n"
            "- Bấm SPACE/click liên tục khi đá trượt để QUÉT BĂNG giúp đi xa & thẳng!\n"
            "- Đá chưa qua vạch Hog hoặc ra biên bị loại. Đội thua lượt ăn nhận Búa."
        ),
        "game.bowling.name": "Bowling Mini",
        "game.bowling.desc": "Canh góc, độ xoáy và lực ném hạ gục toàn bộ 10 chai gỗ.",
        "game.bowling.rules": (
            "MỤC TIÊU:\n"
            "Hạ gục 10 ki qua 10 Frame (tối đa 300 điểm) hoặc chế độ 5 Frame nhanh.\n\n"
            "3 NHỊP NÉM:\n"
            "- 1. Chỉnh vị trí đứng • 2. Căn hướng & xoáy (Q/E) • 3. Canh thanh lực.\n"
            "- Strike (X): đổ 10 ki lượt 1 (+2 lượt sau). Spare (/): dọn sạch 2 lượt (+1).\n"
            "- Chơi Solo (1 ghế) để lập Kỷ lục cá nhân hoặc đấu Bot / LAN!"
        ),
        "ttt.streak": "CHUỖI THẮNG: {n}",
        "ttt.best": "TỐT NHẤT: {n}",
        "ttt.score_line": "X: {x}   HÒA: {d}   O: {o}",
        "mem.pairs_left": "CẶP CÒN LẠI: {n}",
        "mem.score_p1": "P1 (XANH): {n}",
        "mem.score_p2": "{label}: {n}",
        "mem.matched_banner": "TRÚNG CẶP! ĐI TIẾP",
        "mem.missed_banner": "TRẬT RỒI...",
        "cg.open_trap_active": "BẪY MỞ tại ({r},{c})! Bắt buộc bước vào Gánh!",
        "cg.hint_select": "Chọn quân của bạn để xem nước đi hợp lệ.",
        "cg.hint_move": "Bấm vào điểm xanh lá để di chuyển quân.",
        "nmm.remove_now": "CHỌN XÓA 1 QUÂN ĐỊCH!",
        "nmm.phase_placing": "ĐẶT QUÂN",
        "nmm.phase_moving": "DI CHUYỂN",
        "nmm.phase_flying": "BAY TỰ DO",
        "nmm.board_count": "Trên bàn: {n}",
        "nmm.hint_remove": "Bạn vừa tạo Cối Xay! Bấm quân địch nhấp nháy để xóa.",
        "nmm.hint_place": "Bấm giao điểm trống bất kỳ để đặt quân.",
        "nmm.hint_fly": "Còn 3 quân: có thể BAY tới bất kỳ ô trống nào!",
        "nmm.hint_move": "Chọn quân của bạn rồi trượt sang ô kề trống.",
        "hn.attackers": "TẤN CÔNG",
        "hn.defenders": "PHÒNG THỦ",
        "hn.swap_side": "ĐỔI PHE (TRƯỚC NƯỚC 1)",
        "hn.hint_att": "Tấn công: vây Vua đủ 4 phía (hoặc 3 + Ngai).",
        "hn.hint_def": "Phòng thủ: mở đường cho Vua chạm 1 trong 4 góc!",
        "qdr.goal_top": "Đích: Hàng trên",
        "qdr.goal_bot": "Đích: Hàng dưới",
        "qdr.walls_n": "Tường: {n}",
        "qdr.mode_move": "ĐI QUÂN",
        "qdr.mode_wall": "TƯỜNG (W)",
        "qdr.orient_h": "TƯỜNG NGANG (R)",
        "qdr.orient_v": "TƯỜNG DỌC (R)",
        "qdr.hint_move": "Bấm ô xanh để đi hoặc nhảy qua đối thủ.",
        "qdr.hint_wall": "Rê chuột vào rãnh tường • Phím R / chuột phải để xoay.",
        "bs.my_fleet": "HẠM ĐỘI CỦA BẠN",
        "bs.radar": "RADAR ĐỊCH",
        "bs.setup_title": "DÀN TRẬN HẠM ĐỘI",
        "bs.ready_wait": "ĐÃ SẴN SÀNG! CHỜ ĐỊCH...",
        "bs.ship_carrier": "Hàng không",
        "bs.ship_battleship": "Thiết giáp",
        "bs.ship_cruiser": "Tuần dương",
        "bs.ship_submarine": "Tàu ngầm",
        "bs.ship_destroyer": "Khu trục",
        "bs.rotate_h": "NGANG (R)",
        "bs.rotate_v": "DỌC (R)",
        "bs.random": "NGẪU NHIÊN",
        "bs.ready": "SẴN SÀNG!",
        "bs.evt_sunk": "{who} ĐÁNH CHÌM {ship}!",
        "bs.evt_hit": "{who} BẮN TRÚNG tại {coord}!",
        "bs.evt_miss": "{who} bắn trượt tại {coord}.",
        "bs.fire_prompt": "Chọn tọa độ trên Radar phải để bắn!",
        "bs.shots_stat": "Phát bắn — Bạn: {me} • Địch: {opp}",
        "bs.alive_stat": "Tàu bạn còn: {n}/5",
        "bs.enemy_alive_stat": "Tàu địch còn: {n}/5",
        # --- Phase 3: Card Engine & 6 Games ---
        "card.log": "NHẬT KÝ",
        "rol.verdict_neutral": "BÌNH THƯỜNG",
        "rol.verdict_suspicious": "NGHI NGỜ",
        "rol.verdict_lies": "BLUFF (LIES)",
        "rol.verdict_real": "BÀI THẬT (REAL)",
        "rol.sum_neutral": "Nhịp chơi ổn định.",
        "rol.sum_suspicious": "Nhịp cược lạ, đang dò xét.",
        "rol.sum_lies": "Cược vọt hoặc do dự — nghi Bluff!",
        "rol.sum_real": "Ra tay dứt khoát — bài mạnh!",
        "rol.sum_fold": "Úp bài an toàn.",
        "bj.chips_score": "CHIP",
        "bj.rol_on": "REAL/LIES: BẬT",
        "bj.rol_off": "REAL/LIES: TẮT",
        "bj.round_shoe": "Ván {r} • Nọc: {cards}",
        "bj.peak": "ĐỈNH: {val}",
        "bj.dealer": "NHÀ CÁI",
        "bj.hit": "RÚT (HIT)",
        "bj.stand": "DỪNG (STAND)",
        "bj.double": "GẤP ĐÔI",
        "bj.split": "TÁCH BÀI",
        "bj.next_round": "VÁN TIẾP",
        "bj.cash_out": "CHỐT ĐIỂM",
        "bj.dealer_turn": "NHÀ CÁI ĐANG RÚT BÀI...",
        "bj.wait_host_next": "Đang chờ Host bắt đầu ván mới...",
        "bj.log_welcome": "Đặt cược chip để chia bài!",
        "bj.log_reshuffle": "Xào lại hộp bài 6 bộ!",
        "bj.log_dealer_bj": "Nhà cái có Blackjack!",
        "bj.log_dealer_hit": "Nhà cái rút {card} ({val})",
        "bj.log_settled": "Chốt ván (Nhà cái: {val})",
        "bj.log_place_bets": "Mời đặt cược ván mới!",
        "pk.hand_blinds": "Ván {n} • Blind {sb}/{bb}",
        "pk.log_hand": "Ván #{n} bắt đầu!",
        "pk.fold": "ÚP",
        "pk.check": "XEM",
        "pk.call_n": "THEO ${n}",
        "pk.raise": "TỐ",
        "pk.next_hand": "VÁN MỚI",
        "pk.cat_0": "Mậu thầu",
        "pk.cat_1": "Một đôi",
        "pk.cat_2": "Hai đôi",
        "pk.cat_3": "Sám cô",
        "pk.cat_4": "Sảnh",
        "pk.cat_5": "Thùng",
        "pk.cat_6": "Cù lũ",
        "pk.cat_7": "Tứ quý",
        "pk.cat_8": "Thùng phá sảnh",
        "pk.cat_9": "Sảnh chúa!",
        "hf.round_score": "Ván {r}/{max_r}  •  Bạn: {me}  |  Địch: {opp}",
        "hf.deck": "Nọc",
        "hf.yaku_box": "BỘ YAKU",
        "hf.cap_you": "BÀI BẠN ĂN",
        "hf.cap_opp": "BÀI ĐỊCH ĂN",
        "hf.shobu": "SHOBU (CHỐT)",
        "hf.koi": "KOI-KOI (TIẾP)",
        "hf.next_round": "VÁN TIẾP THEO",
        "hf.pick_hand": "Chọn 1 lá trên tay để đánh (lá xanh = khớp bàn).",
        "hf.pick_match": "Khớp 2 lá trên bàn! Bấm chọn 1 lá viền Vàng.",
        "hf.log_round": "Ván hoa {cur}/{total}",
        "hf.cat_bright": "Bright / Ánh sáng",
        "hf.cat_animal": "Animal / Linh vật",
        "hf.cat_ribbon": "Ribbon / Dải lụa",
        "hf.cat_chaff": "Chaff / Thường",
        "hf.yk_goko": "Ngũ Quang",
        "hf.yk_shiko": "Tứ Quang",
        "hf.yk_ame_shiko": "Mưa Tứ Quang",
        "hf.yk_sanko": "Tam Quang",
        "hf.yk_inoshikacho": "Heo-Hươu-Bướm",
        "hf.yk_akatan": "Dải thơ đỏ",
        "hf.yk_aotan": "Dải xanh",
        "hf.yk_tsukimi_zake": "Ngắm trăng",
        "hf.yk_hanami_zake": "Ngắm hoa",
        "hf.yk_tane": "Thú (Tane)",
        "hf.yk_tanzaku": "Lụa (Tanzaku)",
        "hf.yk_kasu": "Thường (Kasu)",
        "ll.role_1": "Lính gác",
        "ll.role_2": "Tu sĩ",
        "ll.role_3": "Nam tước",
        "ll.role_4": "Thị nữ",
        "ll.role_5": "Hoàng tử",
        "ll.role_6": "Đức vua",
        "ll.role_7": "Nữ bá tước",
        "ll.role_8": "Công chúa",
        "ll.desc_1": "Đoán lá bài (2-8) của 1 đối thủ; đúng = loại!",
        "ll.desc_2": "Xem bí mật lá bài trên tay 1 đối thủ.",
        "ll.desc_3": "Đọ điểm với 1 đối thủ; điểm nhỏ hơn bị loại.",
        "ll.desc_4": "Miễn nhiễm mọi tác động tới lượt sau.",
        "ll.desc_5": "Buộc 1 người (hoặc mình) bỏ bài và rút lá mới.",
        "ll.desc_6": "Đổi lá bài trên tay với 1 đối thủ.",
        "ll.desc_7": "Phải đánh nếu cầm kèm Vua (6) hoặc Hoàng tử (5).",
        "ll.desc_8": "Bỏ lá này = BỊ LOẠI NGAY LẬP TỨC!",
        "ll.shield": "BẢO VỆ",
        "ll.deck": "Nọc",
        "ll.removed_2p": "3 lá bỏ (2P)",
        "ll.discarded": "Đã bỏ",
        "ll.pick_target": "Bấm vào 1 đối thủ phía trên để chọn mục tiêu!",
        "ll.pick_guess": "Đoán lá của {name} (2-8):",
        "ll.target_self": "CHỌN CHÍNH MÌNH",
        "ll.peek_info": "TU SĨ SOI: {name} cầm [{card}]",
        "ll.hint_main": "Rê chuột vào lá bài để xem kỹ năng.",
        "ll.your_turn_hint": "Lượt của bạn! Bấm vào 1 trong 2 lá bài của bạn để đánh.",
        "ll.log_round": "Bắt đầu ván {n}",
        "coup.role_duke": "Công tước",
        "coup.role_assassin": "Sát thủ",
        "coup.role_captain": "Thuyền trưởng",
        "coup.role_ambassador": "Đại sứ",
        "coup.role_contessa": "Bá tước phu nhân",
        "coup.act_income": "Thu nhập +1",
        "coup.act_foreign_aid": "Viện trợ +2",
        "coup.act_coup": "Coup (-7)",
        "coup.act_tax": "Thuế +3",
        "coup.act_assassinate": "Ám sát -3",
        "coup.act_steal": "Cướp +2",
        "coup.act_exchange": "Đổi bài",
        "coup.pass": "BỎ QUA",
        "coup.challenge": "BẮT NÓI DỐI!",
        "coup.block": "CHẶN",
        "coup.must_coup": "Từ 10 xu trở lên BẮT BUỘC phải Coup!",
        "coup.pick_target": "Bấm vào 1 đối thủ để {act}",
        "coup.pick_loss": "BẠN MẤT INFLUENCE! Bấm chọn 1 lá bài úp của bạn để lật bỏ.",
        "coup.pick_exchange": "ĐỔI BÀI: Bấm chọn {n} lá muốn giữ lại.",
        "coup.react_action": "{who} tuyên bố: {act}!",
        "coup.react_block": "{who} CHẶN bằng {role}!",
        "coup.deck_count": "Nọc triều đình: {n} lá",
        "coup.turn_who": "Lượt: {name}",
        "coup.log_start": "Đấu trường Coup bắt đầu!",
        "coup.log_blocked": "Hành động đã bị chặn!",
        "spy.setup_title": "THIẾT LẬP VÁN CHƠI ({n} NGƯỜI)",
        "spy.choose_variant": "CHỌN BIẾN THỂ:",
        "spy.mr_white_on": "MR. WHITE: BẬT (4+P)",
        "spy.mr_white_off": "MR. WHITE: TẮT",
        "spy.mode_lan": "LAN PARTY: Mỗi máy xem thẻ riêng + Chat trong game",
        "spy.mode_pass": "OFFLINE TRUYỀN MÁY: Lần lượt xem thẻ bí mật",
        "spy.start_round": "BẮT ĐẦU VÁN!",
        "spy.pass_title": "ĐƯA MÁY CHO: {name}",
        "spy.pass_warn": "Đảm bảo không ai khác đang nhìn màn hình!",
        "spy.btn_show_secret": "BẤM ĐỂ XEM BÍ MẬT",
        "spy.btn_hide_next": "ẨN THẺ & CHUYỂN NGƯỜI TIẾP",
        "spy.role_spy": "GIÁN ĐIỆP (SPY)",
        "spy.spy_hint": "Lắng nghe câu hỏi để đoán địa điểm!",
        "spy.role_mr_white": "MR. WHITE",
        "spy.mr_white_hint": "Bạn không có từ khóa — hãy suy đoán!",
        "spy.uc_word_hint": "Từ khóa bí mật của bạn",
        "spy.hidden_label": "[ĐANG ẨN THẺ]",
        "spy.btn_hide": "ẨN THẺ",
        "spy.btn_show": "HIỆN THẺ",
        "spy.btn_locations": "20 ĐỊA ĐIỂM",
        "spy.btn_guess_loc": "ĐOÁN ĐỊA ĐIỂM",
        "spy.locations_title": "DANH SÁCH 20 ĐỊA ĐIỂM",
        "spy.guess_title": "GIÁN ĐIỆP ĐOÁN ĐỊA ĐIỂM!",
        "spy.vote_title": "BỎ PHIẾU CHỌN NGHI PHẠM!",
        "spy.call_vote": "GỌI BỎ PHIẾU",
        "spy.send": "GỬI",
        "spy.alive": "Còn sống",
        "spy.new_round": "VÁN MỚI",
        "spy.pass_discuss_tag": "THẢO LUẬN NGOÀI ĐỜI",
        "spy.win_civilians": "PHE DÂN THƯỜNG THẮNG!",
        "spy.win_spy": "GIÁN ĐIỆP CHIẾN THẮNG!",
        "spy.win_undercover": "KẺ NẰM VÙNG THẮNG!",
        "spy.res_spy_caught": "Bắt trúng Gián điệp {name}!",
        "spy.res_spy_escaped": "Bắt nhầm {accused}! Gián điệp thật là {spy}!",
        "spy.res_guess_ok": "Gián điệp đoán ĐÚNG địa điểm: {loc}!",
        "spy.res_guess_fail": "Gián điệp đoán SAI! Địa điểm là: {loc}.",
        "spy.res_uc_caught": "Đã loại hết kẻ nằm vùng ({name})!",
        "spy.res_uc_win": "Kẻ nằm vùng ({name}) đã sống sót tới cuối!",
        "spy.log_started": "Ván mới bắt đầu! Hãy hỏi & đưa gợi ý.",
        "spy.log_vote_called": "Đã mở bỏ phiếu!",
        "spy.log_vote_tie": "Phiếu hòa! Tiếp tục thảo luận.",
        "spy.log_eliminated": "{name} đã bị loại!",
        "lobby.solo_tag": "1 SOLO",
        "lobby.frames_10": "SỐ FRAME: 10 (CHUẨN)",
        "lobby.frames_5": "SỐ FRAME: 5 (NHANH)",
        "curl.end_label": "HIỆP {cur}/{tot}",
        "curl.curl_up": "XOÁY LÊN(Q)",
        "curl.curl_none": "THẲNG",
        "curl.curl_dn": "XOÁY XUỐNG(E)",
        "curl.sweep_now": "BẤM SPACE / CLICK ĐỂ QUÉT BĂNG!",
        "curl.hog_foul": "CHƯA QUA VẠCH HOG!",
        "curl.out_bounds": "ĐÁ RA NGOÀI BIÊN!",
        "curl.blank_end": "HIỆP HÒA 0-0 (GIỮ BÚA)",
        "curl.end_pts": "{player} GHI +{pts} ĐIỂM!",
        "curl.next_end": "HIỆP TIẾP >",
        "curl.hint_aim": "Kéo/giữ chuột trái đẩy • Q/E xoáy",
        "curl.hint_sweep": "Bấm SPACE liên tục để quét băng!",
        "bowl.frame_status": "{p} • F{cur}/{tot}",
        "bowl.step_pos": "1. CHỌN VỊ TRÍ",
        "bowl.step_aim": "2. CĂN HƯỚNG & XOÁY (Q/E)",
        "bowl.step_pwr": "3. CANH LỰC NÉM!",
        "bowl.hook_up": "LỆNH LÊN",
        "bowl.hook_mid": "THẲNG",
        "bowl.hook_dn": "LỆNH XUỐNG",
        "bowl.strike": "STRIKE!",
        "bowl.spare": "SPARE!",
        "bowl.gutter": "GUTTER!",
        "bowl.final_score": "TỔNG ĐIỂM: {score}",
        "pool.open": "BÀN MỞ",
        "pool.solids": "BI TRƠN",
        "pool.stripes": "BI SỌC",
        "pool.break_now": "CÚ PHÁ BI!",
        "pool.ball_in_hand": "ĐẶT BI CÁI TỰ DO!",
        "pool.shoot_8": "ĐÁNH BI SỐ 8!",
        "pool.keep_turn": "TRÚNG LỖ! ĐÁNH TIẾP",
        "pool.foul_scratch": "LỖI: RƠI BI CÁI!",
        "pool.foul_no_hit": "LỖI: KHÔNG CHẠM BI!",
        "pool.foul_wrong_ball": "LỖI: CHẠM SAI BI!",
        "pool.lose_early_8": "THUA: RƠI BI 8 SỚM!",
        "pool.lose_foul_8": "THUA: LỖI KHI ĐÁNH BI 8!",
        "pool.lose_wrong_pocket": "THUA: BI 8 SAI LỖ CHỈ ĐỊNH!",
        "pool.win_8": "BI 8 VÀO LỖ! THẮNG!",
        "pool.spin_draw": "TRÔ (1)",
        "pool.spin_center": "TÂM (2)",
        "pool.spin_follow": "CULE (3)",
        "pool.hint_aim": "Kéo/giữ chuột trái đánh",
        "pool.hint_8": "Click lỗ chỉ định rồi đánh",
        # --- Chinese Checkers ---
        "cc.winner": "{name} CHIẾN THẮNG!",
        "cc.turn_player": "LƯỢT: {name}",
        "cc.moves_n": "SỐ NƯỚC ĐI: {n}",
        "cc.hint_hop": "Bấm điểm xanh lá để di chuyển hoặc nhảy chuỗi!",
        "cc.hint_select": "Chọn quân của bạn (hướng tới góc đối diện).",
        # --- Go (Weiqi) ---
        "go.ko_alert": "VI PHẠM LUẬT CƯỚP (KO)!",
        "go.suicide_alert": "CẤM TỰ SÁT (0 KHÍ)!",
        "go.winner_black": "ĐEN THẮNG!",
        "go.winner_white": "TRẮNG THẮNG!",
        "go.scoring_phase": "XÁC NHẬN QUÂN CHẾT & TÍNH ĐIỂM",
        "go.black": "ĐEN (P1)",
        "go.white": "TRẮNG (P2)",
        "go.captures_n": "Tù binh: {n}",
        "go.area_score": "ĐIỂM TRUNG QUỐC (AREA)",
        "go.dead_hint": "Click cụm quân chết rồi Chốt Điểm",
        "go.hint_play": "Đặt quân vào giao điểm trống. 2 lần Pass để tính điểm.",
        "go.msg_pass": "Vừa bỏ lượt (Pass).",
        "go.msg_scoring": "2 bên Pass! Hãy đánh dấu quân chết.",
        "go.btn_pass": "BỎ LƯỢT",
        "go.btn_resign": "ĐẦU HÀNG",
        "go.btn_confirm": "CHỐT ĐIỂM",
        "go.btn_resume": "ĐÁNH TIẾP",
        # --- Shogi ---
        "shogi.win_sente": "TIÊN THỦ (P1) THẮNG!",
        "shogi.win_gote": "HẬU THỦ (P2) THẮNG!",
        "shogi.draw_sennichite": "HÒA LẶP THẾ (SENNICHITE)!",
        "shogi.check_alert": "CHIẾU TƯỚNG! (CHECK)",
        "shogi.gote_hand": "KHAY ĐỊCH (HẬU THỦ)",
        "shogi.sente_hand": "KHAY BẠN (TIÊN THỦ - BẤM THẢ)",
        "shogi.promo_ask": "PHONG CẤP QUÂN NÀY?",
        "shogi.promote_yes": "PHONG CẤP (+)",
        "shogi.promote_no": "GIỮ NGUYÊN",
        "shogi.moves_n": "NƯỚC: {n}",
        "shogi.move_guide": "HƯỚNG ĐI QUÂN",
        "shogi.hover_piece": "Rê/chọn quân để xem hướng đi",
        "shogi.p_K": "Vua (V)",
        "shogi.p_R": "Xe (X)",
        "shogi.p_R_p": "Long Vương (+X)",
        "shogi.p_B": "Tượng (T)",
        "shogi.p_B_p": "Long Mã (+T)",
        "shogi.p_G": "Kim Tướng (K)",
        "shogi.p_S": "Ngân Tướng (B)",
        "shogi.p_S_p": "Ngân Phong (+B)",
        "shogi.p_N": "Mã (M)",
        "shogi.p_N_p": "Mã Phong (+M)",
        "shogi.p_L": "Hương Xa (H)",
        "shogi.p_L_p": "Hương Phong (+H)",
        "shogi.p_P": "Tốt (P)",
        "shogi.p_P_p": "Tốt Phong (+P)",
        # --- Monopoly ---
        "mono.net_worth_score": "TÀI SẢN RÒNG ($)",
        "mono.winner": "{name} THỐNG LĨNH TỶ PHÚ!",
        "mono.net_worth_val": "Tổng tài sản: ${val}",
        "mono.trade_builder": "ĐỀ XUẤT GIAO DỊCH",
        "mono.trade_hint": "Click ô đất trên bàn để chọn đổi!",
        "mono.auction_title": "PHIÊN ĐẤU GIÁ NGÂN HÀNG",
        "mono.auction_turn": "Lượt trả: {turn} • Cao nhất: {leader}",
        "mono.trade_offer_title": "GIAO DỊCH TỪ {frm}",
        "mono.trade_for": "ĐỔI LẤY",
        "mono.unowned": "Vô chủ",
        "mono.click_space_hint": "Bấm ô đất bất kỳ để xem/xây/thế chấp",
        "mono.btn_roll": "TUNG XÚC XẮC",
        "mono.btn_end": "HẾT LƯỢT",
        "mono.btn_trade": "GIAO DỊCH",
        "mono.btn_buy": "MUA ĐẤT",
        "mono.btn_auction": "ĐẤU GIÁ",
        "mono.btn_pass": "BỎ LƯỢT",
        "mono.btn_pay_debt": "TRẢ NỢ",
        "mono.btn_bankrupt": "PHÁ SẢN",
        "mono.btn_accept": "ĐỒNG Ý",
        "mono.btn_decline": "TỪ CHỐI",
        "mono.btn_send": "GỬI ĐỀ NGHỊ",
        "mono.btn_cancel": "HỦY",
        "mono.msg_start": "Chào mừng tới Thành Phố Neon! Tung xúc xắc!",
        "mono.msg_jailed": "{name} bị đưa vào Tù!",
        "mono.msg_debt": "{name} thiếu ${amt}! Bán nhà/thế chấp để trả.",
        "mono.msg_land_unowned": "{name} dừng ô trống (${price}). Mua hay Đấu giá?",
        "mono.msg_rent": "{payer} trả ${amt} tiền thuê cho {owner}.",
        "mono.msg_mortgaged_free": "Đất đang thế chấp — miễn tiền thuê!",
        "mono.msg_own_space": "{name} ghé thăm đất của mình.",
        "mono.msg_tax": "{name} nộp thuế ${amt}.",
        "mono.msg_land_safe": "{name} nghỉ chân an toàn.",
        "mono.msg_auction_start": "Mở đấu giá ô #{space}!",
        "mono.msg_auction_none": "Không ai trả giá — đất vẫn vô chủ.",
        "mono.msg_auction_won": "{name} thắng đấu giá với ${amt}!",
        "mono.msg_bid": "{name} trả giá ${amt}!",
        "mono.msg_trade_ok": "Giao dịch thành công!",
        "mono.msg_trade_no": "Giao dịch bị từ chối.",
        "mono.msg_jail_paid": "{name} trả $50 ra Tù.",
        "mono.msg_jail_card": "{name} dùng thẻ Thoát Tù!",
        "mono.msg_stay_jail": "{name} chưa tung đôi — ở lại Tù.",
        "mono.msg_bought": "{name} mua đất giá ${price}!",
        "mono.msg_trade_sent": "{frm} gửi giao dịch tới {to}.",
        "mono.msg_bankrupt": "{name} tuyên bố PHÁ SẢN!",
        "mono.sp.0": "XUẤT PHÁT (GO +$200)",
        "mono.sp.1": "Hẻm Pixel",
        "mono.sp.2": "Khí Vận",
        "mono.sp.3": "Ngõ 8-Bit",
        "mono.sp.4": "Thuế Thu Nhập ($200)",
        "mono.sp.5": "Ga Chiptune",
        "mono.sp.6": "Phố Cyan",
        "mono.sp.7": "Cơ Hội",
        "mono.sp.8": "Hồ Đèn Neon",
        "mono.sp.9": "Quảng Trường CRT",
        "mono.sp.10": "Nhà Tù / Thăm Tù",
        "mono.sp.11": "Đường Magenta",
        "mono.sp.12": "Trạm Điện Arcade",
        "mono.sp.13": "Rạp Bóng Đêm",
        "mono.sp.14": "Đại Lộ Synth",
        "mono.sp.15": "Ga Laser",
        "mono.sp.16": "Khu Cam Retro",
        "mono.sp.17": "Khí Vận",
        "mono.sp.18": "Chợ Đêm Aztec",
        "mono.sp.19": "Phố Máy Thùng",
        "mono.sp.20": "Bãi Đậu Xe",
        "mono.sp.21": "Khu Đỏ Cyber",
        "mono.sp.22": "Cơ Hội",
        "mono.sp.23": "Cảng Hỏa Tiễn",
        "mono.sp.24": "Đồi Đèn Đỏ",
        "mono.sp.25": "Ga Tốc Hành",
        "mono.sp.26": "Phố Vàng Ròng",
        "mono.sp.27": "Tháp Đồng Xu",
        "mono.sp.28": "Nhà Máy Nước",
        "mono.sp.29": "Sảnh Đỉnh Cao",
        "mono.sp.30": "Vào Tù!",
        "mono.sp.31": "Công Viên Xanh",
        "mono.sp.32": "Vườn Ngọc Bích",
        "mono.sp.33": "Khí Vận",
        "mono.sp.34": "Đại Lộ Hoàng Gia",
        "mono.sp.35": "Ga Thiên Hà",
        "mono.sp.36": "Cơ Hội",
        "mono.sp.37": "Biệt Phủ Tím",
        "mono.sp.38": "Thuế Xa Xỉ ($100)",
        "mono.sp.39": "Thánh Địa Xochipilli",
        "mono.ch.0": "Cơ hội: Tiến về GO (+$200)!",
        "mono.ch.1": "Cơ hội: Tiến tới Đồi Đèn Đỏ!",
        "mono.ch.2": "Cơ hội: Tiến tới Đường Magenta!",
        "mono.ch.3": "Cơ hội: Tới Tiện ích gần nhất (10x)!",
        "mono.ch.4": "Cơ hội: Tới Nhà ga gần nhất (2x)!",
        "mono.ch.5": "Cơ hội: Ngân hàng thưởng cổ tức $50!",
        "mono.ch.6": "Cơ hội: Nhận thẻ Thoát Tù miễn phí!",
        "mono.ch.7": "Cơ hội: Lùi lại 3 bước!",
        "mono.ch.8": "Cơ hội: Vào Tù ngay lập tức!",
        "mono.ch.9": "Cơ hội: Sửa nhà ($25/Nhà, $100/KS)!",
        "mono.ch.10": "Cơ hội: Nộp phạt tốc độ $15!",
        "mono.ch.11": "Cơ hội: Tới Ga Chiptune!",
        "mono.ch.12": "Cơ hội: Tới Thánh Địa Xochipilli!",
        "mono.ch.13": "Cơ hội: Trả mỗi người $50!",
        "mono.ch.14": "Cơ hội: Trúng thưởng đáo hạn $150!",
        "mono.ch.15": "Cơ hội: Tới Nhà ga gần nhất (2x)!",
        "mono.cc.0": "Khí vận: Tiến về GO (+$200)!",
        "mono.cc.1": "Khí vận: Lỗi ngân hàng, nhận $200!",
        "mono.cc.2": "Khí vận: Phí bác sĩ $50!",
        "mono.cc.3": "Khí vận: Bán cổ phiếu thu $50!",
        "mono.cc.4": "Khí vận: Nhận thẻ Thoát Tù miễn phí!",
        "mono.cc.5": "Khí vận: Vào Tù ngay lập tức!",
        "mono.cc.6": "Khí vận: Đêm gala, thu mỗi người $50!",
        "mono.cc.7": "Khí vận: Quỹ nghỉ lễ đáo hạn $100!",
        "mono.cc.8": "Khí vận: Hoàn thuế thu nhập $20!",
        "mono.cc.9": "Khí vận: Sinh nhật! Thu mỗi người $10!",
        "mono.cc.10": "Khí vận: Bảo hiểm đáo hạn $100!",
        "mono.cc.11": "Khí vận: Viện phí $100!",
        "mono.cc.12": "Khí vận: Học phí $50!",
        "mono.cc.13": "Khí vận: Phí tư vấn nhận $25!",
        "mono.cc.14": "Khí vận: Sửa đường ($40/Nhà, $115/KS)!",
        "mono.cc.15": "Khí vận: Giải nhì thi sắc đẹp $10!",
    },
    "en": {
        "app.title": "XOCHIPILLI",
        "app.subtitle": "20 RETRO ARCADE BOARD & TABLETOP GAMES",
        "title.insert_coin": "INSERT COIN / PRESS ANY KEY",
        "title.press_hint": "ENTER • SPACE • CLICK MOUSE",
        "title.footer": "640x360 PIXEL ART • 8-BIT SYNTH • LAN/IP READY",
        "hud.hub": "HUB",
        "hud.restart": "RESTART",
        "hud.rules": "RULES (?)",
        "hud.crt_on": "CRT:ON",
        "hud.crt_off": "CRT:OFF",
        "hud.sfx_on": "SFX:ON",
        "hud.sfx_off": "SFX:OFF",
        "hud.lang": "EN",
        "hud.mode_offline": "BOT:{diff}",
        "hud.mode_host": "HOST LAN",
        "hud.mode_client": "CLIENT LAN",
        "hub.header_title": "XOCHIPILLI ARCADE HALL",
        "hub.unlocked": "UNLOCKED: {done}/{total}",
        "hub.hall_of_fame": "HALL OF FAME",
        "hub.filter_all": "ALL (20)",
        "hub.shelf_1": "SHELF 1 — STRATEGY",
        "hub.shelf_2": "SHELF 2 — CARDS & MIND",
        "hub.shelf_3": "SHELF 3 — PARTY & TACTICS",
        "hub.shelf_4": "SHELF 4 — ARCADE SPORTS",
        "hub.shelf_short_1": "1. STRATEGY",
        "hub.shelf_short_2": "2. CARDS",
        "hub.shelf_short_3": "3. PARTY",
        "hub.shelf_short_4": "4. SPORTS",
        "hub.play": "PLAY",
        "hub.coming_soon": "COMING SOON",
        "hub.coming_soon_toast": "This cabinet unlocks in an upcoming phase!",
        "hub.players": "{min}-{max} players",
        "hub.players_fixed": "{min} players",
        "hub.best_score": "HIGH SCORE: {val}",
        "hub.no_score": "NO RECORD YET",
        "hub.select_hint": "Pick a cabinet to open Lobby • Scroll to browse 4 shelves",
        "lobby.back": "< HUB",
        "lobby.tab_offline": "OFFLINE vs BOT",
        "lobby.tab_host": "HOST LAN",
        "lobby.tab_join": "JOIN LAN / IP",
        "lobby.bot_diff": "BOT DIFFICULTY:",
        "lobby.easy": "EASY BOT",
        "lobby.hard": "HARD BOT",
        "lobby.start_game": "START GAME",
        "lobby.high_scores": "HIGH SCORES (TOP 5)",
        "lobby.no_records": "No high scores yet. Play to set a record!",
        "lobby.room_name": "ROOM NAME:",
        "lobby.player_name": "YOUR NAME:",
        "lobby.port": "TCP PORT:",
        "lobby.ip": "HOST IP:",
        "lobby.start_host": "START HOSTING",
        "lobby.stop_host": "STOP HOSTING",
        "lobby.start_match": "START MATCH",
        "lobby.waiting_guest": "Waiting for Player 2 to connect...",
        "lobby.guest_joined": "Connected: {name}",
        "lobby.lan_ip_info": "LAN IP: {ip}:{port}  (Same PC: 127.0.0.1)",
        "lobby.scan_rooms": "LAN ROOMS FOUND (UDP 5556):",
        "lobby.refresh": "REFRESH",
        "lobby.no_rooms": "No LAN rooms discovered yet. Enter IP manually below.",
        "lobby.connect": "CONNECT",
        "lobby.disconnect": "DISCONNECT",
        "lobby.connecting": "Connecting to {ip}:{port}...",
        "lobby.connected_wait": "Connected! Waiting for Host to start...",
        "lobby.invalid_port": "Invalid port number (1-65535).",
        "lobby.invalid_ip": "Please enter a valid IP address.",
        "lobby.connect_fail": "Connection failed: {err}",
        "lobby.host_fail": "Cannot bind port {port}: {err}",
        "lobby.room_players": "{cur}/{max} players",
        "lobby.seats_label": "TABLE SEATS:",
        "lobby.seats_short": "SEATS:",
        "lobby.fill_bots_on": "FILL BOTS: ON",
        "lobby.fill_bots_off": "FILL BOTS: OFF",
        "lobby.party_mode": "PASS-AND-PLAY MODE (OFFLINE)",
        "lobby.pass_and_play_desc": "Each player peeks privately, then passes the PC.",
        "lobby.go_board_n": "BOARD: {n}x{n}",
        "lobby.shogi_9x9": "MODE: 9x9 STANDARD",
        "lobby.shogi_5x5": "MODE: 5x5 MINISHOGI",
        "lobby.mono_classic": "RULES: CLASSIC",
        "lobby.mono_fast": "RULES: FAST 40 ROUNDS",
        "hof.title": "HALL OF FAME (20 GAMES)",
        "hof.summary": "{games}/20 games recorded • {total} entries",
        "hof.no_entry": "NO RECORD YET",
        "hof.footer_hint": "Arrow keys select • ENTER open Lobby • ESC back to Hub",
        "rules.title": "QUICK RULES",
        "rules.close": "CLOSE (ESC)",
        "hs.title": "NEW HIGH SCORE!",
        "hs.subtitle": "Enter 3-char arcade initials (A-Z / 0-9)",
        "hs.score_label": "SCORE / STREAK:",
        "hs.save": "SAVE RECORD",
        "hs.skip": "SKIP",
        "net.disconnected_title": "CONNECTION LOST",
        "net.disconnected_body": "LAN session ended: {reason}",
        "net.back_lobby": "BACK TO LOBBY",
        "common.you": "YOU",
        "common.p1": "P1",
        "common.p2": "P2",
        "common.bot": "BOT",
        "common.draw": "DRAW!",
        "common.win": "YOU WIN!",
        "common.lose": "YOU LOSE!",
        "common.p1_win": "P1 WINS!",
        "common.p2_win": "P2 WINS!",
        "common.your_turn": "YOUR TURN",
        "common.wait_turn": "WAITING FOR OPPONENT...",
        "common.bot_thinking": "BOT THINKING...",
        "common.play_again": "PLAY AGAIN",
        "common.save_record": "SAVE RECORD",
        "common.score": "SCORE",
        # --- 20 Games Metadata ---
        "game.tictactoe.name": "Tic-Tac-Toe",
        "game.tictactoe.desc": "Classic 3x3 grid duel. Unbeatable Minimax AI or 2P LAN.",
        "game.tictactoe.rules": (
            "OBJECTIVE:\n"
            "Align 3 matching marks horizontally, vertically, or diagonally.\n\n"
            "HOW TO PLAY:\n"
            "- P1 plays X (Electric Cyan), P2/Bot plays O (Arcade Magenta).\n"
            "- Click any empty cell on the 3x3 board on your turn.\n"
            "- Against Bot, your consecutive Win Streak qualifies for the High Score table."
        ),
        "game.co_ganh.name": "Co Ganh",
        "game.co_ganh.desc": "Vietnamese strategy board: flank and surround enemy stones to flip them.",
        "game.co_ganh.rules": (
            "OBJECTIVE:\n"
            "Convert all 16 stones to your color or leave your rival with no legal move.\n\n"
            "RULES:\n"
            "- Slide 1 stone to an empty neighbor (even nodes have 8 directions).\n"
            "- GANH: Land between 2 enemy stones on a line -> both flip to your color.\n"
            "- VAY: Enemy clusters with 0 empty adjacent liberties flip entirely.\n"
            "- OPEN TRAP: Leaving an open gap between 2 stones forces rival to enter!"
        ),
        "game.nine_mens_morris.name": "Nine Men's Morris",
        "game.nine_mens_morris.desc": "Form 3-in-a-row mills to capture your opponent's pieces.",
        "game.nine_mens_morris.rules": (
            "OBJECTIVE:\n"
            "Reduce your opponent below 3 stones or block all their legal moves.\n\n"
            "3 PHASES:\n"
            "- PLACING: Alternate placing all 9 stones onto the 24 intersections.\n"
            "- MOVING: Slide 1 stone along a line to an empty adjacent intersection.\n"
            "- FLYING: With 3 stones left, you may jump to ANY empty node!\n"
            "- MILL: Align 3 stones to remove 1 enemy (non-mill pieces first)."
        ),
        "game.hnefatafl.name": "Hnefatafl",
        "game.hnefatafl.desc": "Asymmetric Viking tafl: escort the King safely to any corner.",
        "game.hnefatafl.rules": (
            "OBJECTIVE:\n"
            "Defenders escort the King to any corner; Attackers capture the King!\n\n"
            "RULES:\n"
            "- All pieces move orthogonally like a Rook; only King stops on Throne/corners.\n"
            "- CUSTODIAN: Sandwich an enemy soldier between 2 allies (or corner/empty Throne).\n"
            "- Moving between 2 enemies is NEVER suicide.\n"
            "- KING CAPTURE: Surround King on all 4 sides (or 3 sides + Throne)."
        ),
        "game.quoridor.name": "Quoridor",
        "game.quoridor.desc": "Race across the board while placing walls to block your rival.",
        "game.quoridor.rules": (
            "OBJECTIVE:\n"
            "Reach the opposite baseline first! Each player starts with 10 walls.\n\n"
            "HOW TO PLAY:\n"
            "- MOVE: Step 1 cell orthogonally, or jump straight over an adjacent rival.\n"
            "- If a wall or edge blocks behind the rival, jump diagonally left/right.\n"
            "- WALL (W / R rotate): Place 2-cell walls to lengthen rival's path.\n"
            "- Never overlap, cross (+), or completely seal off either player's goal!"
        ),
        "game.chinese_checkers.name": "Chinese Checkers",
        "game.chinese_checkers.desc": "Chain long multi-hops across the 6-pointed star board.",
        "game.chinese_checkers.rules": (
            "OBJECTIVE:\n"
            "Move all 10 marbles into the opposite star triangle (121 holes total).\n\n"
            "HOW TO PLAY:\n"
            "- Supports 2, 3, 4, or 6 players (Offline Bots or LAN).\n"
            "- Each turn: slide 1 adjacent hole OR hop over a neighbor into empty space.\n"
            "- CHAIN HOPS: Unlimited consecutive jumps across marbles in one turn!\n"
            "- You cannot combine a 1-step slide with a jump."
        ),
        "game.go.name": "Go (Weiqi)",
        "game.go.desc": "Surround territory, manage liberties, and capture enemy groups.",
        "game.go.rules": (
            "OBJECTIVE:\n"
            "Control more live stones + territory than rival (Chinese Area, Komi 6.5/7.5).\n\n"
            "KEY RULES:\n"
            "- Black moves first. Enemy clusters reduced to 0 liberties are captured.\n"
            "- NO SUICIDE unless the move captures enemy stones to gain liberties.\n"
            "- KO RULE: Cannot recreate the exact board position from the prior turn.\n"
            "- Two consecutive Passes -> mark dead stones and Confirm Score."
        ),
        "game.shogi.name": "Shogi",
        "game.shogi.desc": "Japanese chess featuring piece promotion and captured drops.",
        "game.shogi.rules": (
            "OBJECTIVE:\n"
            "Checkmate the enemy King on 9x9 Standard or 5x5 Minishogi.\n\n"
            "KEY RULES:\n"
            "- PROMOTION: Moving in/out/within enemy camp (top 3 ranks) promotes pieces.\n"
            "- KOMADAI DROPS: Captured pieces join your hand and can drop onto empty cells!\n"
            "- 3 DROP BANS: No Nifu (2 unpromoted Pawns on same file), no dead-end drops,\n"
            "  and no Uchifuzume (Pawn drop causing immediate Checkmate)."
        ),
        "game.memory.name": "Memory",
        "game.memory.desc": "Flip 4x4 Aztec icon cards and outscore your rival in pairs.",
        "game.memory.rules": (
            "OBJECTIVE:\n"
            "Collect more matching pairs than your opponent on the 4x4 grid (8 pairs).\n\n"
            "HOW TO PLAY:\n"
            "- Flip 2 face-down cards on your turn.\n"
            "- Match: You gain +1 point and KEEP YOUR TURN!\n"
            "- Mismatch: Cards flip back face-down after 0.85s and turn passes.\n"
            "- Over LAN, hidden cards are filtered by the Host to prevent peeking."
        ),
        "game.blackjack.name": "Blackjack",
        "game.blackjack.desc": "Hit or stand to beat the dealer near 21 in crisp arcade style.",
        "game.blackjack.rules": (
            "OBJECTIVE:\n"
            "Reach a hand total closer to 21 than the Dealer without busting (> 21).\n\n"
            "RULES:\n"
            "- J/Q/K = 10; Ace = 11 or 1 (shown as e.g. 7/17).\n"
            "- Natural Blackjack (2 cards = 21) pays 3:2. Dealer hits < 17, stands >= 17.\n"
            "- Double Down: double wager on first 2 cards, draw 1 card and stand.\n"
            "- Split: split 2 equal-value cards into two independent hands."
        ),
        "game.poker.name": "Poker",
        "game.poker.desc": "Texas Hold'em bluffing, betting, and hidden hole cards.",
        "game.poker.rules": (
            "OBJECTIVE:\n"
            "Win the Pot with the best 5-card hand or by forcing all rivals to fold.\n\n"
            "4 STREETS:\n"
            "- Receive 2 hole cards; 5 community cards open across Flop, Turn, River.\n"
            "- Actions: Fold, Check, Call, Raise, or All-in.\n"
            "- Full Side-Pot resolution & optional Real or Lies behavioral mode!"
        ),
        "game.hanafuda.name": "Hanafuda (Koi-Koi)",
        "game.hanafuda.desc": "Japanese flower cards: assemble Yaku sets and risk calling Koi-Koi.",
        "game.hanafuda.rules": (
            "OBJECTIVE:\n"
            "Match flower cards by month (1-12) to capture sets and score Yaku.\n\n"
            "HOW TO PLAY:\n"
            "- Play 1 hand card to match a field card, then flip 1 draw-pile card.\n"
            "- Form a new Yaku -> choose SHOBU (cash points) or KOI-KOI (risk for x2).\n"
            "- Gold=Bright, Cyan=Animal, Pink=Ribbon, Wood=Chaff. Hover for card info!"
        ),
        "game.love_letter.name": "Love Letter",
        "game.love_letter.desc": "Fast-paced 16-card deduction with hidden royal roles.",
        "game.love_letter.rules": (
            "OBJECTIVE:\n"
            "Be the last player standing or hold the highest card when deck empties.\n\n"
            "KEY RULES:\n"
            "- 1 card burned face-down each round (2P also reveals 3 extra cards).\n"
            "- Holding Countess (7) with King (6) or Prince (5) FORCES playing 7.\n"
            "- Handmaid (4) shields you 1 turn; discarding Princess (8) loses at once!"
        ),
        "game.coup.name": "Coup",
        "game.coup.desc": "Bluff influence, challenge rivals, and survive the court.",
        "game.coup.rules": (
            "OBJECTIVE:\n"
            "Eliminate every rival's 2 Influence cards to be the sole survivor.\n\n"
            "HOW TO PLAY:\n"
            "- You may claim ANY role to execute strong actions—even by bluffing!\n"
            "- Rivals get 6s to Pass, Challenge a lie, or Block with a counter-role.\n"
            "- Caught lying: lose 1 Influence. False challenge: challenger loses 1!"
        ),
        "game.battleship.name": "Battleship",
        "game.battleship.desc": "Deploy a secret fleet and call coordinates to sink enemy ships.",
        "game.battleship.rules": (
            "OBJECTIVE:\n"
            "Sink all 5 enemy warships hidden on the 10x10 retro radar grid.\n\n"
            "2 PHASES:\n"
            "- SETUP: Place 5 ships (5,4,3,3,2) on the left grid. Press R / right-click to rotate.\n"
            "- COMBAT: Click cells on the right radar to fire; Red = Hit, White = Miss.\n"
            "- Over LAN, Host strictly hides unsunk enemy ship coordinates!"
        ),
        "game.monopoly.name": "Monopoly",
        "game.monopoly.desc": "Roll dice, buy properties, build houses, and bankrupt rivals.",
        "game.monopoly.rules": (
            "OBJECTIVE:\n"
            "Bankrupt all rivals or hold top Net Worth after 40 rounds (Fast Mode).\n\n"
            "FAST OFFICIAL RULES:\n"
            "- Declining an unowned space triggers an instant AUCTION (+$10 / +$50 / Pass).\n"
            "- Build EVENLY across full color sets (32 Houses, 12 Hotels bank pool).\n"
            "- Mortgage for 50% (no rent), redeem for 55%. Player Trading supported!\n"
            "- 3 consecutive doubles -> Jail. Free Parking has no jackpot."
        ),
        "game.spyfall.name": "Spyfall / Undercover",
        "game.spyfall.desc": "Expose the hidden spy through sharp questions and secret words.",
        "game.spyfall.rules": (
            "OBJECTIVE:\n"
            "Civilians expose the hidden Spy / Undercover; the Spy blends in!\n\n"
            "2 VARIANTS:\n"
            "- SPYFALL: 1 Spy doesn't know the location and can guess it to win.\n"
            "- UNDERCOVER: Civilians get Word A, Undercover gets similar Word B.\n"
            "- Supports 3-8P LAN Party Chat & Offline Pass-and-Play on one PC."
        ),
        "game.pool.name": "8-Ball Pool",
        "game.pool.desc": "Top-down 2D physics billiards with crisp bank shots and spin.",
        "game.pool.rules": (
            "OBJECTIVE:\n"
            "Pocket all 7 balls of your group (Solids 1-7 or Stripes 9-15), then the 8-Ball!\n\n"
            "RULES:\n"
            "- After the break, the first legal non-8 ball pocketed assigns groups.\n"
            "- Fouls (scratch, no contact, wrong first ball) grant opponent Ball-in-Hand.\n"
            "- Early 8-Ball or 8-Ball + scratch loses! Keys 1/2/3 adjust cue spin."
        ),
        "game.curling.name": "Curling",
        "game.curling.desc": "Slide stones across low-friction ice into the scoring house.",
        "game.curling.rules": (
            "OBJECTIVE:\n"
            "Score more points over 3 ends (4 stones each) by resting closest to Button.\n\n"
            "HOW TO PLAY:\n"
            "- Aim, toggle curl (Q/E), then pull back or hold LMB to set power & release.\n"
            "- Tap SPACE/click rapidly while sliding to SWEEP ice for extra glide!\n"
            "- Stones short of Hog Line or out of bounds are removed. Loser gets Hammer."
        ),
        "game.bowling.name": "Bowling Mini",
        "game.bowling.desc": "Aim, curve, and launch the ball to sweep all 10 pins.",
        "game.bowling.rules": (
            "OBJECTIVE:\n"
            "Knock down 10 pins across 10 Frames (max 300) or quick 5-Frame mode.\n\n"
            "3-BEAT CONTROLS:\n"
            "- 1. Pick lane position • 2. Aim & set hook (Q/E) • 3. Lock power bar.\n"
            "- Strike (X): all 10 on roll 1 (+2 rolls). Spare (/): clear in 2 (+1 roll).\n"
            "- Play Solo (1 seat) for High Scores or compete vs Bots & LAN!"
        ),
        "ttt.streak": "WIN STREAK: {n}",
        "ttt.best": "BEST STREAK: {n}",
        "ttt.score_line": "X: {x}   DRAW: {d}   O: {o}",
        "mem.pairs_left": "PAIRS LEFT: {n}",
        "mem.score_p1": "P1 (CYAN): {n}",
        "mem.score_p2": "{label}: {n}",
        "mem.matched_banner": "MATCH! GO AGAIN",
        "mem.missed_banner": "NO MATCH...",
        "cg.open_trap_active": "OPEN TRAP at ({r},{c})! Must enter to Ganh!",
        "cg.hint_select": "Select one of your stones to view legal moves.",
        "cg.hint_move": "Click a green node to move your stone.",
        "nmm.remove_now": "REMOVE 1 ENEMY STONE!",
        "nmm.phase_placing": "PLACING",
        "nmm.phase_moving": "MOVING",
        "nmm.phase_flying": "FLYING",
        "nmm.board_count": "On board: {n}",
        "nmm.hint_remove": "Mill formed! Click a flashing enemy stone to remove.",
        "nmm.hint_place": "Click any empty intersection to place a stone.",
        "nmm.hint_fly": "3 stones left: FLY to any empty node!",
        "nmm.hint_move": "Select your stone and slide to an adjacent empty node.",
        "hn.attackers": "ATTACKERS",
        "hn.defenders": "DEFENDERS",
        "hn.swap_side": "SWAP SIDE (BEFORE MOVE 1)",
        "hn.hint_att": "Attackers: surround King on all 4 sides (or 3 + Throne).",
        "hn.hint_def": "Defenders: guide the King to any corner square!",
        "qdr.goal_top": "Goal: Top row",
        "qdr.goal_bot": "Goal: Bottom row",
        "qdr.walls_n": "Walls: {n}",
        "qdr.mode_move": "MOVE",
        "qdr.mode_wall": "WALL (W)",
        "qdr.orient_h": "HORIZ WALL (R)",
        "qdr.orient_v": "VERT WALL (R)",
        "qdr.hint_move": "Click a green cell to move or jump over your rival.",
        "qdr.hint_wall": "Hover wall grooves • Press R / Right-Click to rotate.",
        "bs.my_fleet": "MY FLEET",
        "bs.radar": "ENEMY RADAR",
        "bs.setup_title": "DEPLOY YOUR FLEET",
        "bs.ready_wait": "READY! WAITING FOR RIVAL...",
        "bs.ship_carrier": "Carrier",
        "bs.ship_battleship": "Battleship",
        "bs.ship_cruiser": "Cruiser",
        "bs.ship_submarine": "Submarine",
        "bs.ship_destroyer": "Destroyer",
        "bs.rotate_h": "HORIZ (R)",
        "bs.rotate_v": "VERT (R)",
        "bs.random": "RANDOM",
        "bs.ready": "READY!",
        "bs.evt_sunk": "{who} SUNK {ship}!",
        "bs.evt_hit": "{who} HIT at {coord}!",
        "bs.evt_miss": "{who} missed at {coord}.",
        "bs.fire_prompt": "Click a cell on the right Radar to fire!",
        "bs.shots_stat": "Shots — You: {me} • Rival: {opp}",
        "bs.alive_stat": "Your ships left: {n}/5",
        "bs.enemy_alive_stat": "Enemy ships left: {n}/5",
        # --- Phase 3: Card Engine & 6 Games ---
        "card.log": "ACTION LOG",
        "rol.verdict_neutral": "NEUTRAL",
        "rol.verdict_suspicious": "SUSPICIOUS",
        "rol.verdict_lies": "BLUFF (LIES)",
        "rol.verdict_real": "REAL HAND",
        "rol.sum_neutral": "Steady betting rhythm.",
        "rol.sum_suspicious": "Unusual wager pattern.",
        "rol.sum_lies": "Bet spike or hesitation — bluff risk!",
        "rol.sum_real": "Fast confident bet — strong hand!",
        "rol.sum_fold": "Safe fold.",
        "bj.chips_score": "CHIPS",
        "bj.rol_on": "REAL/LIES: ON",
        "bj.rol_off": "REAL/LIES: OFF",
        "bj.round_shoe": "Rnd {r} • Shoe: {cards}",
        "bj.peak": "PEAK: {val}",
        "bj.dealer": "DEALER",
        "bj.hit": "HIT",
        "bj.stand": "STAND",
        "bj.double": "DOUBLE",
        "bj.split": "SPLIT",
        "bj.next_round": "NEXT ROUND",
        "bj.cash_out": "CASH OUT",
        "bj.dealer_turn": "DEALER DRAWING...",
        "bj.wait_host_next": "Waiting for Host to start next round...",
        "bj.log_welcome": "Place chips to deal!",
        "bj.log_reshuffle": "6-deck shoe reshuffled!",
        "bj.log_dealer_bj": "Dealer has Blackjack!",
        "bj.log_dealer_hit": "Dealer hits {card} ({val})",
        "bj.log_settled": "Settled (Dealer: {val})",
        "bj.log_place_bets": "Place your bets!",
        "pk.hand_blinds": "Hand {n} • Blinds {sb}/{bb}",
        "pk.log_hand": "Hand #{n} dealt!",
        "pk.fold": "FOLD",
        "pk.check": "CHECK",
        "pk.call_n": "CALL ${n}",
        "pk.raise": "RAISE",
        "pk.next_hand": "NEXT HAND",
        "pk.cat_0": "High Card",
        "pk.cat_1": "One Pair",
        "pk.cat_2": "Two Pair",
        "pk.cat_3": "Three of a Kind",
        "pk.cat_4": "Straight",
        "pk.cat_5": "Flush",
        "pk.cat_6": "Full House",
        "pk.cat_7": "Four of a Kind",
        "pk.cat_8": "Straight Flush",
        "pk.cat_9": "Royal Flush!",
        "hf.round_score": "Round {r}/{max_r}  •  You: {me}  |  Rival: {opp}",
        "hf.deck": "Deck",
        "hf.yaku_box": "YAKU SETS",
        "hf.cap_you": "YOUR CAPTURED",
        "hf.cap_opp": "RIVAL CAPTURED",
        "hf.shobu": "SHOBU (STOP)",
        "hf.koi": "KOI-KOI (GO)",
        "hf.next_round": "NEXT ROUND",
        "hf.pick_hand": "Click a hand card to play (green = matches field).",
        "hf.pick_match": "2 field matches! Click a gold-bordered card.",
        "hf.log_round": "Flower round {cur}/{total}",
        "hf.cat_bright": "Bright",
        "hf.cat_animal": "Animal",
        "hf.cat_ribbon": "Ribbon",
        "hf.cat_chaff": "Chaff",
        "hf.yk_goko": "5 Brights",
        "hf.yk_shiko": "4 Brights",
        "hf.yk_ame_shiko": "Rain 4-Bright",
        "hf.yk_sanko": "3 Brights",
        "hf.yk_inoshikacho": "Boar-Deer-Bfly",
        "hf.yk_akatan": "Red Poetry",
        "hf.yk_aotan": "Blue Ribbons",
        "hf.yk_tsukimi_zake": "Moon Sake",
        "hf.yk_hanami_zake": "Sakura Sake",
        "hf.yk_tane": "Animals",
        "hf.yk_tanzaku": "Ribbons",
        "hf.yk_kasu": "Chaff",
        "ll.role_1": "Guard",
        "ll.role_2": "Priest",
        "ll.role_3": "Baron",
        "ll.role_4": "Handmaid",
        "ll.role_5": "Prince",
        "ll.role_6": "King",
        "ll.role_7": "Countess",
        "ll.role_8": "Princess",
        "ll.desc_1": "Guess a rival's card (2-8); correct = out!",
        "ll.desc_2": "Privately peek at 1 rival's hand card.",
        "ll.desc_3": "Compare hands; lower value is eliminated.",
        "ll.desc_4": "Protected from all effects until next turn.",
        "ll.desc_5": "Force a player (or self) to discard & redraw.",
        "ll.desc_6": "Swap your hand card with a rival.",
        "ll.desc_7": "Must be played if holding King (6) or Prince (5).",
        "ll.desc_8": "Discarding Princess eliminates you instantly!",
        "ll.shield": "SHIELD",
        "ll.deck": "Deck",
        "ll.removed_2p": "3 face-up (2P)",
        "ll.discarded": "Discards",
        "ll.pick_target": "Click a rival pod above to choose your target!",
        "ll.pick_guess": "Guess {name}'s card (2-8):",
        "ll.target_self": "TARGET SELF",
        "ll.peek_info": "PRIEST PEEK: {name} holds [{card}]",
        "ll.hint_main": "Hover cards for role abilities.",
        "ll.your_turn_hint": "Your turn! Click either card in your hand to play.",
        "ll.log_round": "Round {n} started",
        "coup.role_duke": "Duke",
        "coup.role_assassin": "Assassin",
        "coup.role_captain": "Captain",
        "coup.role_ambassador": "Ambassador",
        "coup.role_contessa": "Contessa",
        "coup.act_income": "Income +1",
        "coup.act_foreign_aid": "Aid +2",
        "coup.act_coup": "Coup -7",
        "coup.act_tax": "Tax +3",
        "coup.act_assassinate": "Kill -3",
        "coup.act_steal": "Steal +2",
        "coup.act_exchange": "Exchange",
        "coup.pass": "PASS",
        "coup.challenge": "CHALLENGE!",
        "coup.block": "BLOCK",
        "coup.must_coup": "10+ coins: MUST launch a Coup!",
        "coup.pick_target": "Click a rival above to {act}",
        "coup.pick_loss": "LOSE INFLUENCE! Click 1 face-down card to reveal.",
        "coup.pick_exchange": "EXCHANGE: Click {n} card(s) to keep.",
        "coup.react_action": "{who} declares: {act}!",
        "coup.react_block": "{who} BLOCKS with {role}!",
        "coup.deck_count": "Court deck: {n} cards",
        "coup.turn_who": "Turn: {name}",
        "coup.log_start": "Coup arena started!",
        "coup.log_blocked": "Action was blocked!",
        "spy.setup_title": "PARTY SETUP ({n} PLAYERS)",
        "spy.choose_variant": "SELECT VARIANT:",
        "spy.mr_white_on": "MR. WHITE: ON (4+P)",
        "spy.mr_white_off": "MR. WHITE: OFF",
        "spy.mode_lan": "LAN PARTY: Secret cards per device + Live Chat",
        "spy.mode_pass": "PASS-AND-PLAY: Take turns viewing secret cards",
        "spy.start_round": "START ROUND!",
        "spy.pass_title": "PASS DEVICE TO: {name}",
        "spy.pass_warn": "Make sure nobody else is peeking!",
        "spy.btn_show_secret": "CLICK TO REVEAL SECRET",
        "spy.btn_hide_next": "HIDE & PASS TO NEXT",
        "spy.role_spy": "SPY",
        "spy.spy_hint": "Listen closely and deduce the location!",
        "spy.role_mr_white": "MR. WHITE",
        "spy.mr_white_hint": "No secret word — blend in!",
        "spy.uc_word_hint": "Your secret word",
        "spy.hidden_label": "[CARD HIDDEN]",
        "spy.btn_hide": "HIDE CARD",
        "spy.btn_show": "SHOW CARD",
        "spy.btn_locations": "20 LOCATIONS",
        "spy.btn_guess_loc": "GUESS LOCATION",
        "spy.locations_title": "20 SPYFALL LOCATIONS",
        "spy.guess_title": "SPY: GUESS THE LOCATION!",
        "spy.vote_title": "VOTE OUT THE SUSPECT!",
        "spy.call_vote": "CALL VOTE",
        "spy.send": "SEND",
        "spy.alive": "Alive",
        "spy.new_round": "NEW ROUND",
        "spy.pass_discuss_tag": "LIVE DISCUSSION",
        "spy.win_civilians": "CIVILIANS WIN!",
        "spy.win_spy": "SPY WINS!",
        "spy.win_undercover": "UNDERCOVER WINS!",
        "spy.res_spy_caught": "Caught the Spy: {name}!",
        "spy.res_spy_escaped": "Wrongly accused {accused}! Spy was {spy}!",
        "spy.res_guess_ok": "Spy guessed the location: {loc}!",
        "spy.res_guess_fail": "Spy guessed wrong! Location was: {loc}.",
        "spy.res_uc_caught": "All impostors eliminated ({name})!",
        "spy.res_uc_win": "Undercover ({name}) survived to the end!",
        "spy.log_started": "Round started! Ask questions & give clues.",
        "spy.log_vote_called": "Vote has been called!",
        "spy.log_vote_tie": "Vote tied! Keep discussing.",
        "spy.log_eliminated": "{name} was eliminated!",
        "lobby.solo_tag": "1 SOLO",
        "lobby.frames_10": "FRAMES: 10 (STANDARD)",
        "lobby.frames_5": "FRAMES: 5 (QUICK)",
        "curl.end_label": "END {cur}/{tot}",
        "curl.curl_up": "CURL UP(Q)",
        "curl.curl_none": "STRAIGHT",
        "curl.curl_dn": "CURL DN(E)",
        "curl.sweep_now": "TAP SPACE / CLICK TO SWEEP!",
        "curl.hog_foul": "HOG LINE VIOLATION!",
        "curl.out_bounds": "OUT OF BOUNDS!",
        "curl.blank_end": "BLANK END 0-0 (KEEP HAMMER)",
        "curl.end_pts": "{player} SCORES +{pts}!",
        "curl.next_end": "NEXT END >",
        "curl.hint_aim": "Drag/hold LMB to throw • Q/E curl",
        "curl.hint_sweep": "Tap SPACE rapidly to sweep ice!",
        "bowl.frame_status": "{p} • F{cur}/{tot}",
        "bowl.step_pos": "1. PICK POSITION",
        "bowl.step_aim": "2. AIM & HOOK (Q/E)",
        "bowl.step_pwr": "3. LOCK POWER!",
        "bowl.hook_up": "HOOK UP",
        "bowl.hook_mid": "STRAIGHT",
        "bowl.hook_dn": "HOOK DN",
        "bowl.strike": "STRIKE!",
        "bowl.spare": "SPARE!",
        "bowl.gutter": "GUTTER!",
        "bowl.final_score": "FINAL SCORE: {score}",
        "pool.open": "OPEN TABLE",
        "pool.solids": "SOLIDS",
        "pool.stripes": "STRIPES",
        "pool.break_now": "BREAK SHOT!",
        "pool.ball_in_hand": "PLACE CUE BALL!",
        "pool.shoot_8": "SHOOT THE 8-BALL!",
        "pool.keep_turn": "POCKETED! SHOOT AGAIN",
        "pool.foul_scratch": "FOUL: CUE SCRATCH!",
        "pool.foul_no_hit": "FOUL: NO CONTACT!",
        "pool.foul_wrong_ball": "FOUL: WRONG BALL!",
        "pool.lose_early_8": "LOSS: EARLY 8-BALL!",
        "pool.lose_foul_8": "LOSS: FOUL ON 8-BALL!",
        "pool.lose_wrong_pocket": "LOSS: WRONG POCKET!",
        "pool.win_8": "8-BALL POCKETED! WIN!",
        "pool.spin_draw": "DRAW (1)",
        "pool.spin_center": "CENTER (2)",
        "pool.spin_follow": "FOLLOW (3)",
        "pool.hint_aim": "Drag/hold LMB to shoot",
        "pool.hint_8": "Click pocket to call, then shoot",
        # --- Chinese Checkers ---
        "cc.winner": "{name} WINS THE STAR!",
        "cc.turn_player": "TURN: {name}",
        "cc.moves_n": "MOVES: {n}",
        "cc.hint_hop": "Click a green hole to slide or chain-hop!",
        "cc.hint_select": "Select your marble (aim for opposite corner).",
        # --- Go (Weiqi) ---
        "go.ko_alert": "KO VIOLATION! (REPETITION)",
        "go.suicide_alert": "NO SUICIDE (0 LIBERTIES)!",
        "go.winner_black": "BLACK WINS!",
        "go.winner_white": "WHITE WINS!",
        "go.scoring_phase": "MARK DEAD STONES & SCORE",
        "go.black": "BLACK (P1)",
        "go.white": "WHITE (P2)",
        "go.captures_n": "Captures: {n}",
        "go.area_score": "CHINESE AREA SCORE",
        "go.dead_hint": "Click dead stones, then Confirm",
        "go.hint_play": "Place on empty intersection. 2 Passes to score.",
        "go.msg_pass": "Player passed.",
        "go.msg_scoring": "2 Passes! Mark dead stones now.",
        "go.btn_pass": "PASS",
        "go.btn_resign": "RESIGN",
        "go.btn_confirm": "CONFIRM",
        "go.btn_resume": "RESUME",
        # --- Shogi ---
        "shogi.win_sente": "SENTE (P1) WINS!",
        "shogi.win_gote": "GOTE (P2) WINS!",
        "shogi.draw_sennichite": "SENNICHITE DRAW!",
        "shogi.check_alert": "CHECK! KING IN DANGER!",
        "shogi.gote_hand": "GOTE KOMADAI (ENEMY)",
        "shogi.sente_hand": "SENTE KOMADAI (CLICK TO DROP)",
        "shogi.promo_ask": "PROMOTE THIS PIECE?",
        "shogi.promote_yes": "PROMOTE (+)",
        "shogi.promote_no": "KEEP",
        "shogi.moves_n": "MOVES: {n}",
        "shogi.move_guide": "PIECE MOVES",
        "shogi.hover_piece": "Hover/select piece for move map",
        "shogi.p_K": "King (K)",
        "shogi.p_R": "Rook (R)",
        "shogi.p_R_p": "Dragon (+R)",
        "shogi.p_B": "Bishop (B)",
        "shogi.p_B_p": "Horse (+B)",
        "shogi.p_G": "Gold (G)",
        "shogi.p_S": "Silver (S)",
        "shogi.p_S_p": "Prom. Silver (+S)",
        "shogi.p_N": "Knight (N)",
        "shogi.p_N_p": "Prom. Knight (+N)",
        "shogi.p_L": "Lance (L)",
        "shogi.p_L_p": "Prom. Lance (+L)",
        "shogi.p_P": "Pawn (P)",
        "shogi.p_P_p": "Tokin (+P)",
        # --- Monopoly ---
        "mono.net_worth_score": "NET WORTH ($)",
        "mono.winner": "{name} MONOPOLIZES ALL!",
        "mono.net_worth_val": "Net Worth: ${val}",
        "mono.trade_builder": "TRADE BUILDER",
        "mono.trade_hint": "Click board spaces to toggle properties!",
        "mono.auction_title": "BANK AUCTION",
        "mono.auction_turn": "Bid: {turn} • High: {leader}",
        "mono.trade_offer_title": "TRADE FROM {frm}",
        "mono.trade_for": "IN EXCHANGE FOR",
        "mono.unowned": "Unowned",
        "mono.click_space_hint": "Click any space to inspect / build",
        "mono.btn_roll": "ROLL DICE",
        "mono.btn_end": "END TURN",
        "mono.btn_trade": "TRADE",
        "mono.btn_buy": "BUY",
        "mono.btn_auction": "AUCTION",
        "mono.btn_pass": "PASS",
        "mono.btn_pay_debt": "PAY DEBT",
        "mono.btn_bankrupt": "BANKRUPT",
        "mono.btn_accept": "ACCEPT",
        "mono.btn_decline": "DECLINE",
        "mono.btn_send": "SEND OFFER",
        "mono.btn_cancel": "CANCEL",
        "mono.msg_start": "Welcome to Neon City! Roll the dice!",
        "mono.msg_jailed": "{name} sent to Jail!",
        "mono.msg_debt": "{name} owes ${amt}! Sell/mortgage to pay.",
        "mono.msg_land_unowned": "{name} landed on unowned (${price}).",
        "mono.msg_rent": "{payer} paid ${amt} rent to {owner}.",
        "mono.msg_mortgaged_free": "Property mortgaged — $0 rent!",
        "mono.msg_own_space": "{name} visits own property.",
        "mono.msg_tax": "{name} paid ${amt} tax.",
        "mono.msg_land_safe": "{name} is resting safely.",
        "mono.msg_auction_start": "Auction started for space #{space}!",
        "mono.msg_auction_none": "No bids — property stays unowned.",
        "mono.msg_auction_won": "{name} won auction for ${amt}!",
        "mono.msg_bid": "{name} bids ${amt}!",
        "mono.msg_trade_ok": "Trade accepted!",
        "mono.msg_trade_no": "Trade declined.",
        "mono.msg_jail_paid": "{name} paid $50 bail.",
        "mono.msg_jail_card": "{name} used Get Out of Jail Free!",
        "mono.msg_stay_jail": "{name} missed doubles — stays in Jail.",
        "mono.msg_bought": "{name} bought space for ${price}!",
        "mono.msg_trade_sent": "{frm} sent trade offer to {to}.",
        "mono.msg_bankrupt": "{name} declared BANKRUPTCY!",
        "mono.sp.0": "GO (+$200)",
        "mono.sp.1": "Pixel Alley",
        "mono.sp.2": "Community Chest",
        "mono.sp.3": "8-Bit Lane",
        "mono.sp.4": "Income Tax ($200)",
        "mono.sp.5": "Chiptune Station",
        "mono.sp.6": "Cyan Avenue",
        "mono.sp.7": "Chance",
        "mono.sp.8": "Neon Lagoon",
        "mono.sp.9": "CRT Plaza",
        "mono.sp.10": "Jail / Visiting",
        "mono.sp.11": "Magenta Way",
        "mono.sp.12": "Arcade Power Co.",
        "mono.sp.13": "Shadow Theater",
        "mono.sp.14": "Synth Boulevard",
        "mono.sp.15": "Laser Railroad",
        "mono.sp.16": "Retro Orange Ave",
        "mono.sp.17": "Community Chest",
        "mono.sp.18": "Aztec Night Market",
        "mono.sp.19": "Cabinet Row",
        "mono.sp.20": "Free Parking",
        "mono.sp.21": "Cyber Red District",
        "mono.sp.22": "Chance",
        "mono.sp.23": "Rocket Harbor",
        "mono.sp.24": "Crimson Heights",
        "mono.sp.25": "Turbo Express",
        "mono.sp.26": "Gold Rush Ave",
        "mono.sp.27": "Coin Tower",
        "mono.sp.28": "Water Works",
        "mono.sp.29": "Apex Gardens",
        "mono.sp.30": "Go To Jail!",
        "mono.sp.31": "Emerald Park",
        "mono.sp.32": "Jade Terrace",
        "mono.sp.33": "Community Chest",
        "mono.sp.34": "Royal Boulevard",
        "mono.sp.35": "Galaxy Terminal",
        "mono.sp.36": "Chance",
        "mono.sp.37": "Violet Manor",
        "mono.sp.38": "Luxury Tax ($100)",
        "mono.sp.39": "Xochipilli Citadel",
        "mono.ch.0": "Chance: Advance to GO (+$200)!",
        "mono.ch.1": "Chance: Advance to Crimson Heights!",
        "mono.ch.2": "Chance: Advance to Magenta Way!",
        "mono.ch.3": "Chance: Nearest Utility (10x dice)!",
        "mono.ch.4": "Chance: Nearest Railroad (2x rent)!",
        "mono.ch.5": "Chance: Bank dividend +$50!",
        "mono.ch.6": "Chance: Get Out of Jail Free card!",
        "mono.ch.7": "Chance: Go Back 3 Spaces!",
        "mono.ch.8": "Chance: Go directly to Jail!",
        "mono.ch.9": "Chance: Repairs ($25/H, $100/HTL)!",
        "mono.ch.10": "Chance: Speeding fine $15!",
        "mono.ch.11": "Chance: Take a trip to Chiptune Stn!",
        "mono.ch.12": "Chance: Advance to Xochipilli Citadel!",
        "mono.ch.13": "Chance: Pay each player $50!",
        "mono.ch.14": "Chance: Building loan matures +$150!",
        "mono.ch.15": "Chance: Nearest Railroad (2x rent)!",
        "mono.cc.0": "Chest: Advance to GO (+$200)!",
        "mono.cc.1": "Chest: Bank error in your favor +$200!",
        "mono.cc.2": "Chest: Doctor's fee $50!",
        "mono.cc.3": "Chest: Stock sale +$50!",
        "mono.cc.4": "Chest: Get Out of Jail Free card!",
        "mono.cc.5": "Chest: Go directly to Jail!",
        "mono.cc.6": "Chest: Gala night! Collect $50 each!",
        "mono.cc.7": "Chest: Holiday fund matures +$100!",
        "mono.cc.8": "Chest: Income tax refund +$20!",
        "mono.cc.9": "Chest: Birthday! Collect $10 each!",
        "mono.cc.10": "Chest: Life insurance matures +$100!",
        "mono.cc.11": "Chest: Hospital fees $100!",
        "mono.cc.12": "Chest: School fees $50!",
        "mono.cc.13": "Chest: Consultancy fee +$25!",
        "mono.cc.14": "Chest: Street repairs ($40/H, $115/HTL)!",
        "mono.cc.15": "Chest: Beauty contest 2nd prize +$10!",
    },
}


class I18N:
    """Runtime bilingual text resolver supporting instant VI <-> EN switching."""

    SUPPORTED_LANGS: tuple[str, ...] = ("vi", "en")

    def __init__(self, lang: str = "vi") -> None:
        self.lang = lang if lang in self.SUPPORTED_LANGS else "vi"

    def set_lang(self, lang: str) -> None:
        if lang in self.SUPPORTED_LANGS:
            self.lang = lang

    def toggle_lang(self) -> str:
        self.lang = "en" if self.lang == "vi" else "vi"
        return self.lang

    def t(self, key: str, **kwargs: Any) -> str:
        table = TRANSLATIONS.get(self.lang, TRANSLATIONS["en"])
        template = table.get(key) or TRANSLATIONS["en"].get(key) or key
        if kwargs:
            try:
                return template.format(**kwargs)
            except Exception:
                return template
        return template
