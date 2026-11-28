# Khai báo dùng AI — Nhóm D.O.C · Track B

README của nhóm có mục "Dùng AI vào việc gì" (2–3 dòng, bắt buộc). Chi tiết theo từng hạng mục dưới đây.

> Luật của đề: dùng AI để làm bài thoải mái, nhưng **ai không giải thích được phần có tên mình thì phần đó nhận 0 điểm**.

| Việc | Công cụ AI | AI làm gì | Người kiểm/sửa gì | Ai phụ trách |
|---|---|---|---|---|
| Code bản chạy thử & Web Game 2D | Coding Agent (Antigravity / Gemini) | Dựng lõi Workflow cố định (`agent.py`, `tools.py`, `ai.py` nối Cloudflare Workers AI), web server 0-dependency (`web_server.py`), giao diện `/` (người dùng) & `/debug` (demo), Text-to-Voice (`tts.py` dùng `edge-tts`) | Kiểm tra từng `@tool`, chạy toàn bộ 23 câu eval trên Cloudflare AI thật, kiểm chứng tách `/` & `/debug` và kiểm duyệt giao diện trực tiếp trên trình duyệt | Lý Thanh Lâm, Nguyễn Thanh Tùng |
| Tài nguyên hình ảnh 2D & Bộ ảnh món ăn | Image Generator + Script `data/fetch_food_images.py` | Tạo 6 minh họa Bé Capy chibi cel-shaded và ghép thành 6 ảnh động Animated WebP (`capy_*.webp`); chạy pipeline 3 tầng tải ảnh CC từ Wikipedia/Wikimedia/Openverse cho 143 món Tier 1 + 15 nhóm Tier 2 | Kiểm duyệt trực quan toàn bộ contact sheet 3 vòng để loại bỏ 100% ảnh lệch ngữ nghĩa và ghi đầy đủ giấy phép CC vào `DATA_CARD.md` | Lý Thanh Lâm, Trần Quang Nam |
| Prompt / thiết kế lời gọi mô hình | Coding Agent (Antigravity / Gemini) | Nháp `SYSTEM_TRIAGE`, `SYSTEM_FOOD_FALLBACK` và ràng buộc chống bịa Combat Log | Rà soát an toàn y khoa Track B, đối chiếu chuẩn HAX G10 và kiểm thử tấn công | Lý Thanh Lâm |
| Đào data (viết script đếm, gợi ý nhãn) | Coding Agent (Antigravity / Gemini) | Viết script tái lập `evidence/count_reviews.py` và gợi ý 5 nhãn phân loại review | Nhóm tự thu thập & gắn nhãn thủ công ≥30 review thật (chưa dùng số giả) | Trần Quang Nam, Phạm Trung Kiên |
| Rà câu hỏi phỏng vấn / khảo sát | Coding Agent (Antigravity / Gemini) | Rà câu hỏi Mom Test tránh câu dẫn dắt và loại bỏ câu hỏi thu dữ liệu bệnh án thật | Nhóm trực tiếp phỏng vấn P1–P4 và gửi khảo sát cho ≥20 người ngoài nhóm | Cả nhóm |
| Viết câu thử (benchmark) | Coding Agent (Antigravity / Gemini) | Gợi ý lưới 4 chiều và nháp 15 câu thử đầu tiên (`tu_viet`) cho CP2 phủ đủ 4 lớp chỗ khó + 2 câu tấn công | Nhóm rà soát `pass_criterion` từng câu; bổ sung ≥9 câu từ nguồn thật (`nguoi_dung`, `data_that`) trước CP3 | Trần Quang Nam, Lý Thanh Lâm |
| Sinh data `synthetic` (nếu có) | Coding Agent (Antigravity / Gemini) | Tạo `data/sample_combat_logs.json` (`seed: 42`, 2 hồ sơ nhân vật giả lập) | Kiểm tay 100% (2/2 hồ sơ), xác nhận không chứa dữ liệu sức khỏe người thật | Trần Quang Nam |
| Tối ưu giao diện Mobile & Audit UI | Cursor AI Agent | Hỗ trợ dựng breakpoint responsive (`<=920px`, `<=640px`, `<=380px`), thanh Sticky Mini-HUD Bé Capy và đồng bộ bóng chỉ số | Tự kiểm trên viewport mobile (`390×844`), sửa đường bay `launchStatOrbs` về Mini-HUD và kiểm chứng nút Gọi 115 full-width | Phạm Trung Kiên |
| Chấm cột `pass` bằng LLM (nếu có) | Không dùng (chấm bằng code + người) | — | **Lý Thanh Lâm** và **Nguyễn Thanh Tùng** chấm độc lập 5 output đầu (`B01`–`B05`, `eval/run-1.csv`), khớp **5/5 (≥4/5)** | Lý Thanh Lâm, Nguyễn Thanh Tùng |
| Slide, văn bản | Coding Agent (Antigravity / Gemini) | Hỗ trợ chuẩn hóa khung `spec.md`, `canvas.md`, `DATA_CARD.md`, `eval/README.md` | Toàn đội rà soát từng số liệu, chốt chuẩn "đạt" tại CP2 và giải thích được mọi mục | Cả nhóm |

**Cam kết không dùng AI để:** tạo người được phỏng vấn, trích dẫn, câu trả lời khảo sát; bịa review công khai; hoặc sửa kết quả các lượt đã chạy (`eval/run-*.csv`, `cost/simulate-*.csv`, `traces/`).
