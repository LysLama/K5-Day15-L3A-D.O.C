# Reflection — Lý Thanh Lâm (MSV: 2A202603475)

> Nhóm D.O.C · Lớp L3A · Track B · Dự án *Status: Still Alive — Phòng Bé Capy Đang Cố Sống*

1. **Vai trò + phần mình làm (trỏ tới file / commit):**
   - Vai trò **Đội trưởng · LLM, AI Product** (`TEAMS.md`), phụ trách điều phối nộp các mốc CP1–CP4, hoàn thiện `TEAMS.md`, `canvas.md`, `docs/PHUONG_HUONG_DU_AN.md`, `spec.md` và mở rộng bộ `eval/benchmark.csv` lên 23 câu (`8/23` lấy từ khảo sát ẩn danh `evidence/survey/results.csv`, `n = 13` — commits `5c44b08`, `c2376ee`, `b9af177`, `2c16de7`).
   - Trực tiếp thiết kế kiến trúc **Workflow cố định** (`codebase/agent.py`, `codebase/tools.py`, `data/red_flags.json` với 16 nhóm Cờ Đỏ lâm sàng), nối model thật Cloudflare Workers AI `@cf/meta/llama-3.3-70b-instruct-fp8-fast` kèm failover pool (`codebase/ai.py`), dựng Web Game 2D 0-dependency (`codebase/web_server.py` tách `/` & `/debug`, 6 ảnh động Animated WebP Bé Capy, 670 ảnh CC offline, `codebase/tts.py` Neural TTS tiếng Việt), quay video `docs/demo_debug_30s.mp4` và chạy **Eval Lượt 1** (`eval/run-1.csv`: `21/23 = 91%` — commit `0beb095`).

2. **AI hỗ trợ mình thế nào (việc gì, công cụ gì, chỗ nào phải sửa lại output AI):**
   - Dùng **Antigravity (Google Gemini)** và Image Generator để hỗ trợ khung tài liệu `spec.md`, sinh khung code Python (`agent.py`, `web_server.py`, `tts.py`), tạo 6 bộ hình Bé Capy chibi và viết script tải ảnh CC `data/fetch_food_images.py`.
   - Các chỗ phải tự kiểm và sửa lại output của AI: (1) Ban đầu AI đề xuất gắn thẻ SSML `<prosody>` cho `edge-tts`, nhưng bản v7 chặn thẻ tùy ý nên mình phải thiết kế lại `codebase/tts.py` theo hướng tách mệnh đề, gọi song song `asyncio.gather` và ghép trực tiếp frame MP3 CBR kèm khoảng nghỉ hài — đồng thời ép tắt 100% nhấn nhá khi `clinical_override=True` cho Boss Alert 115; (2) Tự duyệt trực quan toàn bộ contact sheet 3 vòng để loại bỏ ảnh Wikipedia/Openverse lệch ngữ nghĩa (bản đồ, bảng hiệu); (3) Bổ sung bộ lọc phủ định trong `check_red_flags()` để tránh kích hoạt nhầm Boss Alert khi người dùng mô tả *"không đau ngực / không khó thở"*.

3. **Một câu thử trượt của nhóm và mình học được gì từ nó:**
   - Ở **Eval Lượt 1** (`eval/run-1.csv`), câu **`B19`** (trích từ phiếu khảo sát `S12`: `[Log: Ngủ 4 tiếng; 1 lon nước tăng lực; 1 ly trà sữa full topping]` hỏi về tim đập nhanh và mệt) bị trượt dù AI đã chỉ đúng cả 3 yếu tố lối sống trong log, vì phần gợi ý Micro-Quest lại nói chung chung (*"uống nước, nghỉ mắt, ăn lót dạ"*) mà **quên hành động trực diện nhất là cắt/giảm caffeine và ngủ bù**.
   - Bài học rút ra: khi viết `pass_criterion` đo được bằng hành động cụ thể thay vì đánh giá cảm tính "câu trả lời tự nhiên", nhóm lập tức nhìn thấy lỗ hổng giá trị thật với người dùng; đồng thời trong bài toán Y tế, mọi rào chắn an toàn (`Layer 1 Red-Flag`, `Scope Gate`) và ánh xạ yếu tố nguy cơ → hành động cần được khóa bằng workflow deterministic thay vì phó mặc hoàn toàn cho LLM.
