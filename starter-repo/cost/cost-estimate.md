# Chi phí khi dùng thật — Nhóm D.O.C · Track B (Status: Still Alive)

> Điền ở guide bước 4.2, nộp ở CP4 14:30 Thứ Bảy 28/11. Chấm ở rubric R6.
> Số **không điền tay**: điền `cost/personas.yaml` → chạy `python run.py simulate --rate-from eval/run-2.csv` → chép nguyên bảng trong `cost/simulate-1-summary.md` vào Mục 2 dưới đây.
> Lúc build dùng gói miễn phí vẫn tính theo **giá gói trả phí** — đây là chi phí cho lúc đưa vào dùng thật.

## 1. Đầu vào *(đồng bộ từ `cost/personas.yaml`)*

- **Persona (`cost/personas.yaml` — 3 kiểu người dùng, `sessions: 50`, `seed: 42`):**
  1. `sv_tra_nhe` (**50%**): `8` phiên/người/tháng · `2` lượt/phiên — *Nguồn: Khảo sát nhóm D.O.C (`evidence/survey/results.csv`, `n=13`): 76.9% tự tra triệu chứng 1–2 lần/tháng + log 1–2 bữa ăn nhanh/tuần (tự ước tính tần suất log bữa).*
  2. `sv_deadline_caffeine` (**35%**): `20` phiên/người/tháng · `3` lượt/phiên — *Nguồn: Khảo sát nhóm D.O.C (`n=13`): 46.2% thức khuya/dùng caffeine 5–7 ngày/tuần và 61.5% thường xuyên lo âu khi tra mạng.*
  3. `nvvp_log_deu` (**15%**): `30` phiên/người/tháng · `4` lượt/phiên — *Nguồn: Khảo sát nhóm D.O.C (`n=13`): 15.4% (2/13) đang theo dõi calo đều đặn hằng ngày + dùng thêm nhánh Check Var khi mệt.*
- **Số người dùng thật 3 kịch bản *(tự ước tính)*:** thấp **500** *(1 khoa/CLB đại học)* · cơ sở **2.000** *(1 trường đại học quy mô vừa)* · cao **5.000** *(mở rộng đa trường)*.
- **Giá 2 mức model (USD / 1M token, tỷ giá quy đổi tham khảo `25.400 VNĐ/USD` · 28/11/2026 *(tự ước tính)*):**
  1. `cloudflare-llama-3.3-70b-fp8-fast`: `$0.293` vào / `$2.253` ra — Nguồn: https://developers.cloudflare.com/workers-ai/platform/pricing/ (xem 28/11/2026).
  2. `gemini-3.1-flash-lite`: `$0.25` vào / `$1.50` ra — Nguồn: https://ai.google.dev/gemini-api/docs/pricing (xem 28/11/2026).
- **Tỉ lệ đạt dùng để tính:** **22/23 (96%)** — lượt `run-2@20261128-132410` (`eval/run-2.csv`, truyền qua `--rate-from eval/run-2.csv`).
- **Đo token trên model:** `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, tính giá theo bảng giá trả phí của cả `cloudflare-llama-3.3-70b-fp8-fast` và `gemini-3.1-flash-lite` *(lưu ý: đo trên model `@cf/meta/llama-3.3-70b-instruct-fp8-fast`, quy đổi giá sang `gemini-3.1-flash-lite` — khác bộ tách token nên số token thực tế có thể lệch nhẹ)*.

## 2. Kết quả mô phỏng *(nguyên văn từ `cost/simulate-1-summary.md`)*

Lượt mô phỏng: `cost/simulate-1.csv` · run ID `simulate-1@20261128-132608` · `50` phiên (`47/50` phiên hợp lệ, `3/50` phiên lỗi `S046/S047/S050` do chạm trần 10k Neurons/ngày của gói miễn phí cuối lượt, không tính vào trung bình) · seed `42` · trace: `traces/simulate-1.jsonl`.

**Token & số lần gọi thực tế theo từng persona:**

| Persona | Số phiên mô phỏng | Lượt hỏi / phiên | Token vào / phiên | Token ra / phiên | Gọi model / phiên | Gọi công cụ / phiên |
|---|---:|---:|---:|---:|---:|---:|
| `sv_tra_nhe` | 21 | 2 | 950 | 213 | 1.0 | 8.7 |
| `sv_deadline_caffeine` | 15 | 3 | 1.334 | 276 | 1.4 | 13.1 |
| `nvvp_log_deu` | 11 | 4 | 1.256 | 295 | 1.6 | 17.8 |

**Bảng chi phí 3 kịch bản × 2 model (tỉ lệ đạt thật Lượt 2: `22/23 = 96%` · tỷ giá `25.400 VNĐ/USD`):**

| Model (giá $/1M token) | Chi phí / phiên | Chi phí / task thành công | Chi phí / câu hỏi đạt | / tháng — thấp (500 người) | / tháng — cơ sở (2.000 người) | / tháng — cao (5.000 người) | / người / tháng (cơ sở) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cloudflare-llama-3.3-70b-fp8-fast` (`0.293` / `2.253`) | `$0.00090` (≈ **23 ₫**) | `$0.00094` (≈ **24 ₫**) | `$0.00034` (≈ 9 ₫) | `$7.38` (≈ **187.429 ₫**) | `$29.52` (≈ **749.716 ₫**) | `$73.79` (≈ **1.874.290 ₫**) | `$0.0148` (≈ **375 ₫**) |
| `gemini-3.1-flash-lite` (`0.25` / `1.50`) | `$0.00066` (≈ **17 ₫**) | `$0.00069` (≈ **18 ₫**) | `$0.00025` (≈ 6 ₫) | `$5.43` (≈ **137.895 ₫**) | `$21.72` (≈ **551.580 ₫**) | `$54.29` (≈ **1.378.949 ₫**) | `$0.0109` (≈ **276 ₫**) |

Chi phí / task thành công = chi phí trung bình mỗi phiên ÷ tỉ lệ đạt Lượt 2 (`0.9565`) — **không coi như đạt 100%**.

## 3. So với impact

- **Impact / người / tháng (`spec.md` §2):** `~25 phút/người/tháng` *(1,8 lần/tháng × 14 phút/lần từ khảo sát `n=13`)* ≈ **~21.000 VNĐ/người/tháng** *(quy đổi giá trị thời gian cơ hội ~50.000 VNĐ/giờ — tự ước tính, chưa tính lợi ích giảm lo âu và tránh chậm cấp cứu)*.
- **Chi phí / người / tháng (cơ sở, model `cloudflare-llama-3.3-70b-fp8-fast`):** **`$0.0148` (≈ 375 VNĐ/người/tháng)** *(và chỉ **`$0.0109` ≈ 276 VNĐ/người/tháng** trên `gemini-3.1-flash-lite`)*.
- **Kết luận một dòng — đáng làm không:** **RẤT ĐÁNG LÀM** — chi phí AI cơ sở chỉ **~375 VNĐ/người/tháng**, bằng **~1.8%** (~1/56) giá trị thời gian tiết kiệm (~21.000 VNĐ/người/tháng), và ngay ở quy mô 5.000 người dùng tổng tiền model cũng chỉ ~1,87 triệu VNĐ/tháng nhờ kiến trúc Fast Path `$0` LLM.

## 4. *(Muốn sâu hơn, không bắt buộc)*

- **Đòn bẩy tiết kiệm đã kiểm chứng từ trace thật:** Trung bình chỉ gọi LLM `1.0–1.6` lần trên `2–4` lượt hỏi mỗi phiên (và `0.4` lần/câu trong Eval) vì Fast Path `Vietnamese Food Registry` (670 mục), Layer 1 `check_red_flags()` và `check_out_of_scope()` chạy **`$0` LLM**.
- **Độ nhạy chi phí theo cần gạt tối ưu:** (1) Đổi từ Llama 3.3 70B sang `gemini-3.1-flash-lite` giảm thêm **26.4%** tiền model (`749.716 ₫ → 551.580 ₫/tháng` ở quy mô 2.000 người); (2) Rút gọn `SYSTEM_TRIAGE` ~200 token giúp giảm tiếp ~15–18% input token.
- **Chi phí ngoài model (ước tính khi triển khai thật):** Hosting container nhỏ + Redis TTL + domain (~`350.000–650.000 ₫/tháng`); 670 ảnh món ăn chỉ `~1.48 MB` nên chi phí lưu trữ/CDN gần như bằng 0. Tổng chi phí vận hành (AI + hạ tầng) cho 2.000 người chỉ ~`1,1–1,4 triệu ₫/tháng` (~`550–700 ₫/người/tháng`), vẫn cực kỳ kinh tế ở mọi quy mô ≥200 người dùng.
