# Đào data — cách đếm và kết quả (Track B · Review công khai)

> Điền ở guide bước 1.2. Track B không có data BTC cấp; nhóm thu thập review công khai trên Google Play / App Store và đối chiếu với phỏng vấn/khảo sát người dùng thật.
> **Trạng thái CP2 (27/11/2026):** Đã chốt thiết kế mẫu, bộ nhãn định nghĩa rõ và script đếm tái lập (`evidence/count_reviews.py`). Đang tiến hành thu thập & gắn nhãn đủ N ≥ 30 review trước CP3 (10:00 Thứ Bảy 28/11). **Không bịa đặt dòng review nào.**

## 1. Cách đếm — viết TRƯỚC khi chạy

- **Data dùng:** Review công khai tiếng Việt trên Google Play / App Store của 3 ứng dụng theo dõi ăn uống/calo phổ biến tại Việt Nam:
  1. `MyFitnessPal` (Google Play / App Store VN)
  2. `YAZIO Fasting & Food Tracker` (Google Play / App Store VN)
  3. `Eatsy` (Google Play / App Store VN)
  - Thời gian lấy mẫu: review mới nhất tính ngược từ ngày **27/11/2026** (mọi mức sao, không lọc trước chỉ 1 sao để tránh thiên lệch cực đoan; ghi rõ mức sao từng dòng).
- **Đếm gì:** Tỷ lệ review đề cập từng nhóm vấn đề theo bộ nhãn cố định (một review có thể gắn ≥1 nhãn):
  - `NHAP_LIEU_PHIEN`: Phàn nàn phải nhập thủ công nhiều bước, tốn thời gian, khó ước lượng khẩu phần hoặc hay quên nhập.
  - `THIEU_MON_VIET`: Phàn nàn thiếu dữ liệu món ăn Việt Nam, sai lệch calo giữa các kết quả do người dùng tự nhập, hoặc không quét được mã vạch hàng Việt.
  - `PAYWALL_CHAN`: Phàn nàn tính năng cốt lõi (quét mã vạch, theo dõi dinh dưỡng cơ bản) bị khóa trả phí khiến người dùng bỏ app.
  - `LOI_KY_THUAT`: Lỗi crash, lag, mất dữ liệu, đăng nhập.
  - `KHEN_KHAC`: Khen ngợi hoặc góp ý không thuộc 4 nhóm trên.
- **Mẫu số là gì:** `N` = tổng số review tiếng Việt hợp lệ (có nội dung chữ, không chỉ 1 từ như "ok"/"tốt") đã đọc và lưu vào `evidence/reviews_labeled.csv` (mục tiêu `N ≥ 30`, mỗi app lấy liên tiếp 10–15 review mới nhất).
- **Quy tắc ẩn danh:** Không lưu tên tài khoản người viết review; chỉ trích tối đa 2 câu mỗi review, kèm link nguồn app, mức sao và ngày xem.
- **Script đếm tái lập:** `evidence/count_reviews.py` (đọc `evidence/reviews_labeled.csv`, in bảng `x/N` và `%` cho từng nhãn để bất kỳ ai cũng chạy lại ra đúng số).

## 2. Đọc trước, đếm sau (Khảo sát bối cảnh sơ bộ CP2 — 27/11/2026)

Trước khi gắn nhãn bảng `reviews_labeled.csv`, nhóm đã rà soát các bài tổng hợp trải nghiệm người dùng Việt với MyFitnessPal / Yazio và cảnh báo y khoa về hội chứng tự tra bệnh trên mạng (*cyberchondria*) để xác định bộ nhãn trên:
- **Ghi nhận bối cảnh về app tính calo:** Người dùng Việt thường hứng thú 3–7 ngày đầu rồi bỏ vì nhập liệu món hàng quán/món Việt thủ công quá rườm rà, cùng một món (vd *Phở gà*) trả về dải calo chênh lệch lớn do dữ liệu tự nhập, và tính năng quét mã vạch ít dùng được với đồ ăn chợ/quán (tham khảo: [wheytot.com](https://wheytot.com), [coolmate.me](https://coolmate.me), xem 27/11/2026).
- **Ghi nhận bối cảnh về tự tra bệnh (*cyberchondria*):** Chuyên gia y tế tại Việt Nam ghi nhận người trẻ và dân văn phòng hay tra Google/TikTok khi gặp triệu chứng nhẹ (đau đầu, tức ngực, mất ngủ) → kết quả dễ hướng sang bệnh hiểm nghèo (đột quỵ, ung thư), tạo vòng lặp lo âu (tham khảo: VTV, Sức khỏe & Đời sống, Tuổi Trẻ, xem 27/11/2026).

*(Lưu ý: Các bài báo/tổng hợp trên chỉ dùng làm bối cảnh đặt bộ nhãn và thiết kế câu hỏi, KHÔNG tính thay cho bảng đếm `x/N` từ review gốc hay phỏng vấn/khảo sát người dùng thật.)*

## 3. Kết quả *(Đang thu thập — chốt trước CP3 10:00 Thứ Bảy 28/11)*

Chạy `python evidence/count_reviews.py` sau khi hoàn thành `evidence/reviews_labeled.csv`:

| Nhãn vấn đề | x / N | % | Ghi chú |
|---|---:|---:|---|
| `NHAP_LIEU_PHIEN` | *(đang thu thập)* | — | Mục tiêu N ≥ 30 |
| `THIEU_MON_VIET` | *(đang thu thập)* | — | Mục tiêu N ≥ 30 |
| `PAYWALL_CHAN` | *(đang thu thập)* | — | Mục tiêu N ≥ 30 |
| `LOI_KY_THUAT` | *(đang thu thập)* | — | — |
| `KHEN_KHAC` | *(đang thu thập)* | — | — |

## 4. ≥5 ví dụ cụ thể *(Cập nhật trước CP3 sau khi trích từ review thật, tối đa 2 câu/review, đã bỏ tên)*

1. *(Chờ trích từ `evidence/reviews_labeled.csv`)*
2. *(Chờ trích từ `evidence/reviews_labeled.csv`)*
3. *(Chờ trích từ `evidence/reviews_labeled.csv`)*
4. *(Chờ trích từ `evidence/reviews_labeled.csv`)*
5. *(Chờ trích từ `evidence/reviews_labeled.csv`)*

## 5. Giới hạn của data

- Review trên kho ứng dụng có xu hướng nghiêng về người dùng đang bức xúc và chủ yếu phản ánh **vế 1** (bỏ cuộc khi theo dõi ăn uống/calo), ít phản ánh **vế 2** (tâm lý hoảng loạn khi tự tra triệu chứng trên Google).
- → Nhóm kiểm chéo trực tiếp cả hai vế bằng **phỏng vấn sâu ≥3 người ngoài nhóm** (`evidence/interviews/P1.md`–`P4.md`) và **khảo sát ≥20 người ngoài nhóm** (`evidence/survey/`).
