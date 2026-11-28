# Tóm tắt mô phỏng simulate-1@20261128-132608

Do `python run.py simulate` sinh ra — không sửa tay. Chép bảng sang `cost/cost-estimate.md`.

| Persona | Số phiên mô phỏng | Lượt hỏi / phiên | Token vào / phiên | Token ra / phiên | Gọi model / phiên | Gọi công cụ / phiên |
|---|---:|---:|---:|---:|---:|---:|
| sv_tra_nhe | 21 | 2 | 950 | 213 | 1.0 | 8.7 |
| sv_deadline_caffeine | 15 | 3 | 1334 | 276 | 1.4 | 13.1 |
| nvvp_log_deu | 11 | 4 | 1256 | 295 | 1.6 | 17.8 |

Tỉ lệ đạt dùng để tính: 22/23 (96%) — lượt run-2@20261128-132410

- Tỉ lệ đạt lấy từ lượt nhóm chọn: eval/run-2.csv (--rate-from).

| Model (giá) | Chi phí / phiên | Chi phí / task thành công | Chi phí / câu hỏi đạt | Chi phí / tháng — thấp (500 người) | Chi phí / tháng — cơ sở (2.000 người) | Chi phí / tháng — cao (5.000 người) | Chi phí / người / tháng (cơ sở) |
|---|---:|---:|---:|---:|---:|---:|---:|
| cloudflare-llama-3.3-70b-fp8-fast (vào 0.293 · ra 2.253 $/1M) | $0.00090 (≈ 23 ₫) | $0.00094 (≈ 24 ₫) | $0.00034 (≈ 9 ₫) | $7.38 (≈ 187.429 ₫) | $29.52 (≈ 749.716 ₫) | $73.79 (≈ 1.874.290 ₫) | $0.0148 (≈ 375 ₫) |
| gemini-3.1-flash-lite (vào 0.25 · ra 1.5 $/1M) | $0.00066 (≈ 17 ₫) | $0.00069 (≈ 18 ₫) | $0.00025 (≈ 6 ₫) | $5.43 (≈ 137.895 ₫) | $21.72 (≈ 551.580 ₫) | $54.29 (≈ 1.378.949 ₫) | $0.0109 (≈ 276 ₫) |

- Chi phí / task thành công = chi phí / phiên ÷ tỉ lệ đạt. Chi phí / câu hỏi đạt = chi phí / phiên ÷ số lượt hỏi trung bình mỗi phiên (2.8) ÷ tỉ lệ đạt — tỉ lệ đạt đo theo từng câu thử.
- Token đo trên model: @cf/meta/llama-3.3-70b-instruct-fp8-fast. Giá tính theo từng model trong bảng — model khác bộ tách token thì số token thật có thể lệch; ghi rõ "đo trên model X, tính giá model Y" trong cost/cost-estimate.md.
- Phiên lỗi (không tính vào trung bình): 3/50.
- Tỷ giá: 1 USD = 25.400 ₫ (Tỷ giá tham khảo Vietcombank ~25.400 VND/USD · 28/11/2026 (tự ước tính)).
