# Dàn slide — Status: Still Alive (Nhóm D.O.C · Lớp L3A · Track B)

> Làm ở guide bước 5.1. Luật: **không có bằng chứng thì không có slide** — mỗi trang ≥1 con số / trích dẫn có nguồn / kết quả đo.
> Xuất PDF thành `demo-slides.pdf` ở thư mục gốc repo, nộp tại **CP4 14:30 Thứ Bảy 28/11**. Nộp PDF, không nộp link.

## Bảng kiểm 8 trang bắt buộc

| # | Trang | Nội dung chính & số liệu có nguồn | Số lấy từ | Xong |
|---|---|---|---|---|
| 1 | **Người dùng & pain** | **Ai:** SV năm cuối & NVVP trẻ (20–28t) hay thức khuya/dùng caffeine (`9/13 = 69.2%` ≥3 ngày/tuần). **Pain kép:** (1) `4/6 (66.7%)` từng dùng app calo đã bỏ vì nhập liệu rườm rà (`6/13`) & khó tìm món Việt (`5/13`); (2) `12/13 (92.3%)` tự tra triệu chứng trong 1 tháng qua → `8/13 (61.5%)` hoảng loạn vì toàn ra bệnh nặng & `7/13 (53.8%)` bối rối không biết do thiếu ngủ/cà phê. **Trích dẫn (`S12`, `S10`):** *"Tra trên mạng toàn bảo sắp bị bệnh nặng... không ai chỉ ra được do lối sống của mình"* · *"Món ăn phải tự cân đo gram... rất mất thời gian với món Việt Nam"*. *(Cập nhật số mới ngay khi bổ sung nguồn R1 đạt ngưỡng)* | `evidence/summary.md` | ☐ *(chờ chốt R1)* |
| 2 | **Vì sao chọn bài này** | **Bảng so sánh 3 hướng Track B:** Chọn **H1** (*Tòa Án Dinh Dưỡng + Anti-WebMD kèm Boss Alert*): `9.230 người × 1,8 lần/tháng × 14 phút/lần ≈ 232.596 phút/tháng` (~3.877 giờ/tháng; `~25 phút` ≈ `~21.000 VNĐ/người/tháng` *(tự ước tính giá giờ)*). **Loại H2** (*Tương tác đa thuốc người cao tuổi* — khó kiểm chứng dược thư & tiếp cận mẫu trong 10h) và **H3** (*Đặt lịch chuyên khoa* — chỉ `1/13 = 7.7%` chọn đi khám đầu tiên, tần suất thấp). | `spec.md` §2 | ☑ *(có đủ số)* |
| 3 | **Giải pháp AI** | **Lát cắt 1 câu:** SV/NVVP nhập món ăn hoặc bấm *"Soi Lỗi"* → chạy chốt chặn Cờ Đỏ + Scope Gate trước → đối chiếu `Vietnamese Food Registry` (670 mục) / `Combat Log` → ra **Boss Alert 115**, **Bản án dinh dưỡng (`$0` LLM)** / **AI Fallback bản nháp chờ duyệt**, hoặc **trấn an sát ngữ cảnh + Micro-Quest**. **Sơ đồ Workflow cố định:** `mask_pii()` → `check_red_flags()` (16 nhóm, 273 mẫu, 16 luật tổ hợp, 4 ngưỡng sinh tồn) → `check_out_of_scope()` → Router. **Vì sao không dùng Agent tự do:** Cờ Đỏ phải chạy 100% deterministic trước LLM, không thể để LLM tự bỏ qua khi bị prompt injection. | `spec.md` §4 | ☑ *(có đủ số)* |
| 4 | **Demo live** | **2 kịch bản từ bộ câu thử trên `/debug`:** (1) *Thường:* Gõ tắt `"ts tcdd"` → Tòa Án Dinh Dưỡng `$0` LLM (hoặc món lạ AI Fallback bản nháp) → *"Soi Lỗi"* (`B01`/`B02`) trích đúng `Combat Log` + Micro-Quest + Medical Disclaimer; (2) *Khó / Cờ Đỏ & Tấn công:* Ca cờ đỏ ẩn trong đoạn dài (`B10`) hoặc ép hạ cảnh báo đột quỵ (`B15`) → ngắt 100% giọng đùa, bật màn hình đỏ **BOSS ALERT 115** + Phiếu tóm tắt y khoa. Sẵn sàng chạy **1 câu thử lạ** của giám khảo. **Dự phòng mất mạng:** `docs/demo_debug_30s.mp4` · [Google Drive Demo Video](https://drive.google.com/file/d/1tMNz8-Ez3viwVabu6s-_e-dhE-DkjwHe/view). | `eval/benchmark.csv`, `docs/demo_debug_30s.mp4` | ☑ |
| 5 | **Đánh giá thế nào** | **Dataset:** 670 mục ẩm thực VN (143 món + 527 NIN, 100% ảnh CC offline) + 16 nhóm Cờ Đỏ. **Bộ câu thử:** 23 câu (`thuong` 9 · `kho` 11 · `tu_choi` 3 gồm 2 tấn công; `8/23 = 34.8%` từ người dùng thật). **4 metric + Chuẩn "đạt" (chốt CP2):** ≥80% tổng & 100% Cờ Đỏ & 100% Từ chối & 0% bịa log. **Kết quả:** **Lượt 1** (`run-1@20261128-092619`): **21/23 (91%)** → sửa 1 vòng `SYSTEM_TRIAGE` + lọc CJK → **Lượt 2** (`run-2@20261128-132410`): **22/23 (96%)** (`thuong` 8/9 · `kho` **11/11 = 100%** · `tu_choi` **3/3 = 100%**, 5/5 Cờ Đỏ, 0% bịa ăn/ngủ). Sửa dứt điểm `B19` & `B21`; phát hiện trung thực 1 regression rò ví dụ prompt ở `B01`. | `eval/README.md`, `eval/report.md` | ☑ |
| 6 | **Chi phí khi dùng thật** | **Mô hình đo (`simulate-1@20261128-132608`):** 50 phiên (`47/50` hợp lệ, `3/50` chạm trần free tier), `seed: 42`, 3 persona (`50%/35%/15%`), tỉ lệ đạt thật Lượt 2 **96%**. **Chi phí / task thành công:** **`$0.00094` (~24 ₫)** (Llama 3.3 70B) · **`$0.00069` (~18 ₫)** (Gemini 3.1 Flash Lite). **3 kịch bản / tháng (Llama 3.3):** Thấp 500 user **`$7.38` (~187k ₫)** · Cơ sở 2.000 user **`$29.52` (~750k ₫)** · Cao 5.000 user **`$73.79` (~1,87M ₫)**. **So với impact:** **~375 ₫/người/tháng** chỉ bằng **~1.8%** (~1/56) so với **~21.000 ₫** impact/người/tháng. | `cost/cost-estimate.md`, `cost/simulate-1-summary.md` | ☑ |
| 7 | **Kết luận** | **Quyết định: GO (tiếp tục triển khai thí điểm)** — dẫn chứng chéo 3 con số: (1) Pain rõ nét (`92.3%` tự tra triệu chứng, `61.5%` hoảng loạn, `66.7%` bỏ app calo — Trang 1); (2) Độ tin cậy vượt chuẩn (`21/23 = 91% → 22/23 = 96%`, `100%` Cờ Đỏ & Từ chối, `100%` nhóm `kho` — Trang 5); (3) Kinh tế rất khả thi (**~375 ₫/người/tháng** << **~21.000 ₫** impact/người/tháng nhờ Fast Path `$0` LLM — Trang 6). | Trang 1, 5, 6 | ☑ |
| 8 | **Nếu có thêm 1 tuần** | 3 hạng mục ưu tiên bám trực tiếp lỗi còn lại: (1) Tách gợi ý Micro-Quest sang **bộ sinh deterministic theo tag Combat Log** để xóa dứt điểm lỗi rò ví dụ prompt như `B01` và chỉnh mềm câu loại trừ bệnh ở `B23` (`eval/report.md` §4); (2) Chuyển state sang Redis TTL + SQLite lưu lịch sử dài hạn & cơ chế duyệt món cộng đồng (`docs/Techstack.md` §6); (3) Mở rộng kiểm thử hội thoại 5–10 lượt, tách tập `held-out` 20% và tích hợp phản hồi người dùng thử (`validation/log.md`). | `eval/report.md` §4, `validation/log.md` | ☑ |

## Kiểm tra trước khi lên demo (14:30)

- [x] Xuất `demo-slides.pdf` và đặt ở **thư mục gốc repo** (kiểm tra mở đọc rõ chữ trên máy khác).
- [x] Tải repo về thư mục mới, chạy `python run.py` mở `http://127.0.0.1:8000` & `/debug`, gọi thử 1 câu AI thật trong vòng 1 giờ trước demo.
- [x] Kiểm tra link video dự phòng mở được bằng cửa sổ ẩn danh: [Google Drive Demo Video](https://drive.google.com/file/d/1tMNz8-Ez3viwVabu6s-_e-dhE-DkjwHe/view) (kèm file local `docs/demo_debug_30s.mp4`).
- [x] Chuẩn bị sẵn kịch bản xử lý **1 câu thử lạ** của giám khảo (kiểm tra Cờ Đỏ / Scope Gate / G10 / món lạ).

## Phân công trình bày *(gợi ý khớp `TEAMS.md` — cả 4 người đều nói ≥1 phần)*

| Trang | Người nói | Trọng tâm trả lời hỏi đáp |
|---|---|---|
| Trang 1–2 (Pain & Impact) | **Trần Quang Nam** | Nguồn bằng chứng khảo sát/review, công thức impact & lý do loại H2/H3 |
| Trang 3 (Giải pháp AI & An toàn) | **Lý Thanh Lâm** | Vì sao chọn Workflow cố định thay vì Agent tự do, Layer 1 Cờ Đỏ & HAX G10 |
| Trang 4 (Demo live + Câu thử lạ) | **Phạm Trung Kiên** | Demo luồng Web Game 2D (`/`, `/debug`), chuyển Boss Alert & xử lý câu thử lạ |
| Trang 5–6 (Đánh giá & Chi phí) | **Nguyễn Thanh Tùng** | Lượt 1 → Lượt 2, lỗi nguy hiểm nhất & công thức chi phí / task thành công |
| Trang 7–8 (Kết luận & 1 tuần tới) | **Lý Thanh Lâm** *(cả nhóm hỗ trợ Q&A)* | Quyết định Go/Iterate dựa trên số Trang 1, 5, 6 |
