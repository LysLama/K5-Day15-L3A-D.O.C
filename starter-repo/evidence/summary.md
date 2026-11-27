# Tổng hợp bằng chứng pain — Nhóm D.O.C · Track B

> Điền ở guide bước 1.2. **Cập nhật 19:00 Thứ Sáu 27/11/2026 (CP2):** Đã có kết quả khảo sát đợt 1 (`n = 13` người ngoài nhóm, lưu ẩn danh 100% tại `evidence/survey/results.csv`, chạy tái lập bằng `python evidence/survey/analyze_survey.py`). Đang tiếp tục mở form thêm **≥7 phản hồi** để chạm ngưỡng `n ≥ 20`, song song phỏng vấn sâu `P1–P4` (từ 5 người đã đồng ý phỏng vấn trong khảo sát) và đào ≥30 review công khai trước **CP3 10:00 Thứ Bảy 28/11**.

## 1. Nguồn bằng chứng (mục tiêu ≥2 nguồn đạt ngưỡng để kiểm chéo)

| Nguồn | Tiến độ hiện tại (27/11) | Đạt ngưỡng? | File |
|---|---|---|---|
| **Khảo sát** (ngưỡng ≥20 người ngoài nhóm) | **Đợt 1: `n = 13` phản hồi thật** (7 SV, 3 NVVP, 2 Freelancer, 1 Khác); cần thêm ≥7 phiếu trước CP3 | ☐ *(13/20)* | `evidence/survey/questions.md` · `results.csv` · `analyze_survey.py` |
| **Phỏng vấn sâu Mom Test** (ngưỡng ≥3 người ngoài nhóm) | Đã có **5/13 người khảo sát sẵn lòng phỏng vấn 10 phút**; tiến hành phỏng vấn `P1–P4` tối 27/11 – sáng 28/11 | ☐ *(chốt CP3)* | `evidence/interviews/TEMPLATE.md` → `P1.md`–`P4.md` |
| **Đào review công khai** (ngưỡng N ≥ 30 review app calo) | Đã chốt 5 nhãn định nghĩa & script `evidence/count_reviews.py`, đang gắn nhãn | ☐ *(chốt CP3)* | `evidence/data-mining.md` · `evidence/count_reviews.py` |

## 2. Số chính — Khảo sát đợt 1 (`n = 13`, tính bằng `python evidence/survey/analyze_survey.py`)

- **Đối tượng khảo sát:** 7/13 (53.8%) sinh viên năm 3–cuối/mới tốt nghiệp · 3/13 (23.1%) nhân viên văn phòng · 2/13 (15.4%) freelancer · 1/13 (7.7%) khác.
- **Nhịp sống thức khuya / dùng caffeine:** **9/13 (69.2%)** thức khuya sau 12h đêm hoặc dùng caffeine (cà phê, trà đậm, trà sữa) từ **≥3 ngày/tuần**, trong đó **6/13 (46.2%)** gần như mỗi ngày (5–7 ngày/tuần).
- **Vế 1 — Theo dõi ăn uống / app tính calo:**
  - Trong nhóm đã từng dùng app calo: **4/6 (66.7%) đã bỏ cuộc** (chỉ 2/13 = 15.4% đang dùng đều đặn; 7/13 = 53.8% ngại nên chưa từng dùng).
  - Rào cản lớn nhất (chọn nhiều): **6/13 (46.2%)** nhập liệu mất thời gian/rườm rà · **5/13 (38.5%)** rất khó tìm món ăn Việt Nam hoặc không biết chính xác calo (+1 người tự viết thêm về việc phải tự cân đo gram từng nguyên liệu món Việt cầu kỳ) · **4/13 (30.8%)** khô khan/nhàm chán · **4/13 (30.8%)** quên ghi vài bữa rồi bỏ luôn · **2/13 (15.4%)** áp lực vì con số/cảnh báo cực đoan.
- **Vế 2 — Tự tra cứu triệu chứng trên mạng (*Anti-WebMD*):**
  - Phản ứng đầu tiên khi cơ thể khó chịu bất chợt: **7/13 (53.8%)** tự tra Google / MXH / ChatGPT · **5/13 (38.5%)** kệ đi nằm nghỉ xem có tự hết không · chỉ **1/13 (7.7%)** đi khám.
  - Tần suất tự tra trong 1 tháng qua: **12/13 (92.3%)** có tự tra ít nhất 1 lần (10/13 = 76.9% tra 1–2 lần; 2/13 = 15.4% tra 3–5 lần; chỉ 1/13 = 7.7% chưa từng tra).
  - Kết quả / cảm giác nhận được (chọn nhiều): **13/13 (100%)** gặp lo âu hoặc bối rối thiếu bối cảnh — cụ thể **8/13 (61.5%)** càng đọc càng lo âu/hoảng loạn vì toàn ra bệnh nguy hiểm (ung thư, đột quỵ, bệnh tim…) · **7/13 (53.8%)** bối rối không biết triệu chứng có phải do thiếu ngủ hoặc uống nhiều cà phê hay không · **3/13 (23.1%)** thấy thông tin chung chung khó áp dụng.
  - Thời gian mất cho lần tra cứu & lo lắng gần nhất: 8/13 (61.5%) dưới 10 phút · 4/13 (30.8%) 10–30 phút · 1/13 (7.7%) 30 phút – 1 tiếng *(trung bình ước tính có trọng số ≈ 14 phút/lần)*.

### Bảng phỏng vấn sâu *(cập nhật sau khi hoàn thành `P1–P4` tối 27/11 – sáng 28/11)*

| Mã | Vai | Gặp pain? | Số lần / 1 tháng qua | Lần gần nhất mất | Đang xoay xở bằng |
|---|---|---|---|---|---|
| P1 | Sinh viên năm cuối (từ nhóm khảo sát đồng ý phỏng vấn) | *(chờ phỏng vấn)* | | | |
| P2 | Nhân viên văn phòng trẻ (từ nhóm khảo sát) | *(chờ phỏng vấn)* | | | |
| P3 | Freelancer trẻ (từ nhóm khảo sát) | *(chờ phỏng vấn)* | | | |
| P4 | Sinh viên đi thực tập (ngoài nhóm) | *(chờ phỏng vấn)* | | | |

## 3. ≥5 trích dẫn nguyên văn (đã có đồng ý trích dẫn ẩn danh ở Câu 11, bỏ toàn bộ thông tin cá nhân)

1. *"Tra trên mạng toàn bảo sắp bị bệnh nặng, hỏi ai cũng chung chung, không ai chỉ ra được do lối sống của mình"* — Phiếu khảo sát `S12` (Sinh viên, thức khuya/caffeine 5–7 ngày/tuần)
2. *"Món ăn phải tự cân đo gram từng nguyên liệu một rất mất thời gian với những món Việt Nam cầu kì"* — Phiếu khảo sát `S10` (Freelancer, tra triệu chứng 3–5 lần/tháng)
3. *"đau bụng rất nhiều lần nhưng khi tìm hiểu thì sợ bị bệnh thật"* — Phiếu khảo sát `S02` (Sinh viên, mất 30 phút – 1 tiếng lo lắng lần tra gần nhất)
4. *"bị đau tay rồi lên mảng người ta bảo là ung thư phải cắt tay"* — Phiếu khảo sát `S11` (Freelancer, thức khuya/caffeine 5–7 ngày/tuần)
5. *"Tra trên mạng toàn bảo sắp bị bệnh nặng, hỏi ai cũng chung chung"* — Phiếu khảo sát `S04` (Sinh viên, đã từng dùng app calo rồi bỏ)
6. *"kết quả lúc nào cũng là ung thư"* — Phiếu khảo sát `S07` (Sinh viên, thức khuya/caffeine 5–7 ngày/tuần)
7. *"Thông tin trên web chung chung, không biết có đúng với trường hợp của mình hay không"* — Phiếu khảo sát `S13` (Sinh viên, đã bỏ app calo, tra triệu chứng 3–5 lần/tháng)
8. *"Mình chỉ khó chịu khi ăn xong, mình nôn ọe quá nhiều"* — Phiếu khảo sát `S05` (Sinh viên, mất 10–30 phút tra cứu)

*(Ghi chú đạo đức dữ liệu: `S01` chưa tích chọn đồng ý trích dẫn ở Câu 11 nên không trích dẫn nguyên văn; số điện thoại ở phiếu `S10` đã bị xóa hoàn toàn khỏi `results.csv`.)*

## 4. Các nguồn có khớp nhau không *(cập nhật đầy đủ tại CP3)*

- Khảo sát đợt 1 (`n = 13`) ủng hộ rất mạnh cả hai vế của giả thuyết trong `evidence/hypothesis.md`: **66.7% (4/6)** từng thử app calo đã bỏ (vượt ngưỡng giả thuyết 60%), **61.5% (8/13)** lo âu/hoảng loạn khi tra mạng (vượt ngưỡng giả thuyết 50%) và **53.8% (7/13)** bối rối không biết triệu chứng có liên quan thiếu ngủ/cà phê hay không.
- Đang tiếp tục mở khảo sát lên `n ≥ 20` và đối chiếu chéo với phỏng vấn sâu `P1–P4` + đào ≥30 review công khai trước CP3.

## 5. Kết luận tạm thời tại CP2

Giả thuyết ở `evidence/hypothesis.md`: **được ủng hộ mạnh trên đợt 1 (`n = 13`)**, đặc biệt nổi rõ hai nhu cầu trực tiếp: (1) không phải cân đo gram thủ công món Việt (trực tiếp củng cố kho 670 mục đa vùng miền) và (2) kết nối triệu chứng với lối sống/giấc ngủ/caffeine thực tế thay vì trả lời chung chung dọa ung thư. **Cần hoàn thành thêm ≥7 phiếu khảo sát + 3–4 buổi phỏng vấn để đạt ngưỡng chấm điểm tối đa R1 trước CP3.**

## 6. Lịch hẹn phỏng vấn & thu thập tiếp (CP2 → CP3)

| Việc / Vai (ngoài nhóm) | Phụ trách | Thời gian | Đã xong? |
|---|---|---|---|
| Thu thêm ≥7 phiếu khảo sát (đạt `n ≥ 20` tổng) | Cả nhóm (4 người) | 19:00 27/11 → 09:00 28/11 | ☐ *(13/20)* |
| P1 · Sinh viên năm cuối (từ 5 người đồng ý trong form) | Lý Thanh Lâm + Phạm Trung Kiên | 20:00 Thứ Sáu 27/11 | ☐ |
| P2 · Nhân viên văn phòng trẻ (từ form) | Nguyễn Thanh Tùng | 20:30 Thứ Sáu 27/11 | ☐ |
| P3 · Freelancer trẻ (`S10`/`S11` đồng ý phỏng vấn) | Trần Quang Nam | 21:00 Thứ Sáu 27/11 | ☐ |
| P4 · Sinh viên thực tập (ngoài nhóm) | Lý Thanh Lâm | 08:30 Thứ Bảy 28/11 | ☐ |
| Đào & gắn nhãn ≥30 review Google Play/App Store | Trần Quang Nam + Phạm Trung Kiên | 20:00–22:00 Thứ Sáu 27/11 | ☐ |
