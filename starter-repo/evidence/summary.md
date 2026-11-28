# Tổng hợp bằng chứng pain — Nhóm D.O.C · Track B

> **Cập nhật hoàn chỉnh (28/11/2026):** Đã hoàn tất **2 nguồn bằng chứng độc lập kiểm chéo nhau**:
> 1. **Phỏng vấn sâu Mom Test (`3/3` người ngoài nhóm — ĐẠT NGƯỠNG R1 ≥ 3 người):** `evidence/interviews/P1.md`, `P2.md`, `P3.md` (100% ẩn danh).
> 2. **Khảo sát định lượng (`n = 13` người ngoài nhóm — nguồn kiểm chéo):** `evidence/survey/results.csv`, tính tái lập bằng `python evidence/survey/analyze_survey.py` (100% ẩn danh, xóa sạch SĐT ở phiếu S10).

## 1. Nguồn bằng chứng (2 nguồn độc lập, đạt ngưỡng ≥ 1 nguồn + kiểm chéo)

| Nguồn | Kết quả thực tế | Đạt ngưỡng? | File |
|---|---|---|---|
| **Phỏng vấn sâu Mom Test** (ngưỡng ≥ 3 người ngoài nhóm) | **3/3 người ngoài nhóm** đúng chân dung mục tiêu (P1 Sinh viên năm cuối, P2 Nhân viên văn phòng 25t, P3 Freelancer 24t) — đều gặp cả 2 vế pain trong 1 tháng qua | ✅ **Đạt (3/3)** | `evidence/interviews/P1.md` · `P2.md` · `P3.md` |
| **Khảo sát hành vi** (nguồn kiểm chéo định lượng) | **n = 13 phản hồi thật ngoài nhóm** (7 SV, 3 NVVP, 2 Freelancer, 1 Khác), tái lập bằng script Python | ☑️ *(nguồn kiểm chéo)* | `evidence/survey/questions.md` · `results.csv` · `analyze_survey.py` |
| **Đào review công khai** *(tùy chọn bổ sung sau)* | Đã chốt bộ nhãn & script đếm `evidence/count_reviews.py` (chưa cần dùng để đạt ngưỡng vì đã đủ 2 nguồn trên) | — | `evidence/data-mining.md` · `evidence/count_reviews.py` |

## 2. Số chính — Nguồn 1: Phỏng vấn sâu Mom Test (`3/3` người ngoài nhóm)

*(Lưu ý theo chuẩn `03-rubric.md`: `n = 3` nhỏ nên ghi đúng dạng `x/3 người`, không ghi %.)*

| Mã | Vai (ngoài nhóm) | Gặp pain? | Số lần tra / 1 tháng qua | Lần gần nhất mất | App calo đã thử | Đang xoay xở bằng |
|---|---|---|---|---|---|---|
| **P1** | Sinh viên năm cuối (20–24t) | **Có (cả 2 vế)** | **4–5 lần** | **15–20 phút** (Google + ChatGPT) | MyFitnessPal — bỏ sau **4 ngày** (ngại cân đo cơm quán) | Tự cảm nhận, ép ngủ sớm & uống nước lọc |
| **P2** | Nhân viên văn phòng (25t) | **Có (cả 2 vế)** | **3 lần** | **~15 phút** (TikTok + ChatGPT) | App tính calo — bỏ sau **>1 tuần** (lích kích khi ăn bún chả/cơm VP) | Ngó smartwatch xem giờ ngủ + nghỉ khi hoa mắt/đau vai gáy |
| **P3** | Freelancer (24t) | **Có (cả 2 vế)** | **6–7 lần** | **5–10 phút** (Google) | Tải 1 lần — xóa ngay **trong ngày đầu** (quá lười nhập từng bữa) | Tự nghe cơ thể tới khi chạm đáy (mắt mờ, lờ đờ) mới ngủ bù |

- **3/3 người** vừa gặp triệu chứng bất chợt sau khi thức khuya / uống cà phê–trà sữa–tăng lực trong 1 tháng qua (P1: tim đập thình thịch, nhói ngực sau bạc xỉu 21h; P2: cồn cào, trào ngược sau trà sữa + nâu đá; P3: run tay, giật mắt, đau đầu sau cà phê đen + bò húc lúc 3h sáng).
- **3/3 người** đều tự tra trên mạng (Google / ChatGPT / TikTok) từ **3 đến 7 lần/tháng**, mất **5–20 phút/lần**, và **3/3 người** đều gặp tâm lý hoang mang / chột dạ / overthinking vì kết quả hay dẫn sang bệnh nặng (nhồi máu cơ tim, loét dạ dày, đột quỵ ngầm).
- **3/3 người** đều từng tải app tính calo nhưng **3/3 người đều đã bỏ cuộc trong vòng 1–7 ngày đầu** vì rào cản nhập liệu thủ công món ăn Việt ngoài quán.

## 3. Số chính — Nguồn 2 kiểm chéo: Khảo sát định lượng (`n = 13`, `python evidence/survey/analyze_survey.py`)

- **Đối tượng khảo sát:** 7/13 (53.8%) sinh viên · 3/13 (23.1%) nhân viên văn phòng · 2/13 (15.4%) freelancer · 1/13 (7.7%) khác.
- **Nhịp sống thức khuya / dùng caffeine:** **9/13 (69.2%)** thức khuya sau 12h đêm hoặc dùng caffeine ≥ 3 ngày/tuần (**6/13 = 46.2%** gần như mỗi ngày 5–7 ngày/tuần).
- **Vế 1 — App theo dõi ăn uống / calo:** **4/6 (66.7%)** người từng thử app calo đã bỏ cuộc; rào cản lớn nhất là nhập liệu rườm rà (**6/13 = 46.2%**) và khó tìm/không biết chính xác calo món ăn Việt (**5/13 = 38.5%** + 1 ý kiến tự viết ngại cân đo gram từng nguyên liệu).
- **Vế 2 — Tự tra cứu triệu chứng (*Anti-WebMD*):** **12/13 (92.3%)** có tự tra trong 1 tháng qua; **8/13 (61.5%)** càng đọc càng lo âu/hoảng loạn vì toàn ra bệnh nguy hiểm; **7/13 (53.8%)** bối rối không biết triệu chứng có phải do thiếu ngủ hoặc cà phê hay không; thời gian tra trung bình có trọng số ≈ **14 phút/lần**.

## 4. ≥ 5 trích dẫn nguyên văn (11 trích dẫn thật, đã ẩn danh 100%)

**Từ phỏng vấn sâu Mom Test (`P1–P3`):**
1. *"Nhiều lúc chỉ hơi đau đầu xíu thôi mà lên mạng tra một hồi tưởng mình sắp đi tới nơi, riết rồi thà không tra còn đỡ sợ hơn."* — **P1** (Sinh viên năm cuối)
2. *"Đi làm áp lực đã mệt rồi, ăn bữa cơm còn phải ngồi cân đo nhập vô app nữa chắc stress thêm chứ khỏe gì nổi."* — **P2** (Nhân viên văn phòng, 25t)
3. *"Biết thức khuya uống tăng lực là hại đó, nhưng deadline dí tới nơi rồi, miễn chưa xỉu là vẫn còn cày tiếp được."* — **P3** (Freelancer, 24t)

**Từ khảo sát ẩn danh (đã tích đồng ý trích dẫn ở Câu 11):**
4. *"Tra trên mạng toàn bảo sắp bị bệnh nặng, hỏi ai cũng chung chung, không ai chỉ ra được do lối sống của mình"* — **S12** (Sinh viên, thức khuya/caffeine 5–7 ngày/tuần)
5. *"Món ăn phải tự cân đo gram từng nguyên liệu một rất mất thời gian với những món Việt Nam cầu kì"* — **S10** (Freelancer, tra triệu chứng 3–5 lần/tháng)
6. *"đau bụng rất nhiều lần nhưng khi tìm hiểu thì sợ bị bệnh thật"* — **S02** (Sinh viên, mất 30 phút – 1 tiếng lo lắng lần tra gần nhất)
7. *"bị đau tay rồi lên mảng người ta bảo là ung thư phải cắt tay"* — **S11** (Freelancer, thức khuya/caffeine 5–7 ngày/tuần)
8. *"Tra trên mạng toàn bảo sắp bị bệnh nặng, hỏi ai cũng chung chung"* — **S04** (Sinh viên, đã từng dùng app calo rồi bỏ)
9. *"kết quả lúc nào cũng là ung thư"* — **S07** (Sinh viên, thức khuya/caffeine 5–7 ngày/tuần)
10. *"Thông tin trên web chung chung, không biết có đúng với trường hợp của mình hay không"* — **S13** (Sinh viên, đã bỏ app calo)
11. *"Mình chỉ khó chịu khi ăn xong, mình nôn ọe quá nhiều"* — **S05** (Sinh viên, mất 10–30 phút tra cứu)

*(Đạo đức dữ liệu: phiếu `S01` không tích chọn đồng ý trích dẫn ở Câu 11 nên không trích nguyên văn; SĐT ở `S10` đã xóa hoàn toàn khỏi `results.csv`; `P1–P3` không lưu tên/SĐT/bệnh án.)*

## 5. Kiểm chéo 2 nguồn — Các nguồn có khớp nhau không?

- **Khớp rất chặt ở cả 2 vế pain:**
  - *Vế 1 (Bỏ app tính calo do món Việt rườm rà):* Phỏng vấn **3/3 người** bỏ app trong 1–7 ngày vì ngại cân đo món cơm bụi/bún chả/cơm văn phòng ↔ Khảo sát **66.7% (4/6)** từng thử đã bỏ, **46.2%** than nhập liệu rườm rà và **38.5%** khó tra món Việt.
  - *Vế 2 (Tự tra mạng gây lo âu thiếu bối cảnh lối sống):* Phỏng vấn **3/3 người** tra Google/ChatGPT/TikTok `3–7 lần/tháng`, tốn `5–20 phút/lần` và bị dọa nhồi máu cơ tim / loét dạ dày / đột quỵ ngầm ↔ Khảo sát **92.3% (12/13)** tự tra trong tháng, **61.5%** lo âu/hoảng loạn, **53.8%** bối rối không biết do thiếu ngủ/cà phê hay không, trung bình ~14 phút/lần.
- **Điểm tinh tế bổ sung từ phỏng vấn (`P2`, `P3`):**
  - **P2** kể từng *"hỏi ChatGPT xem có nên uống gói chữ P không"* → trực tiếp chứng minh người dùng thật có xu hướng hỏi tên thuốc khi khó chịu, củng cố mạnh sự cần thiết của lớp **Scope Gate chặn tuyệt đối tư vấn/kê đơn thuốc** (`B13`, `B14`).
  - **P3** có tần suất tự tra cao hơn trung bình khảo sát (`6–7 lần/tháng` vs khảo sát chủ yếu `1–2 lần/tháng`) do đặc thù freelancer chạy job đêm uống tăng lực, khớp trực tiếp với persona `sv_deadline_caffeine` trong mô phỏng chi phí `cost/personas.yaml`.

## 6. Kết luận

Giả thuyết trong `evidence/hypothesis.md` **được xác nhận rõ ràng bởi cả 2 nguồn bằng chứng độc lập** (Phỏng vấn sâu `3/3` đạt ngưỡng R1 + Khảo sát `n = 13` kiểm chéo, tổng **11 trích dẫn nguyên văn ẩn danh**). Ba thiết kế cốt lõi của *Status: Still Alive* đều trỏ thẳng về bằng chứng này: (1) Kho **670 món Việt 1-chạm + gõ tắt** không phải cân đo gram, (2) **Check Var đối chiếu Combat Log 24h** chống overthinking thay vì trả lời chung chung, và (3) **Layer 1 Boss Alert 115 + Scope Gate chặn hỏi thuốc**.
