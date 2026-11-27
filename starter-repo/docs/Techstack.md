# Tech Stack — Status: Still Alive (Nhóm D.O.C · Lớp L3A · Track B)

> **Tài liệu liên quan:** [PHUONG_HUONG_DU_AN.md](./PHUONG_HUONG_DU_AN.md) · [spec.md](../spec.md) · [connect-model.md](./connect-model.md) · [DATA_CARD.md](../data/DATA_CARD.md)  
> **Mục tiêu kỹ thuật (Hackathon 24h):** Gọn nhẹ, thuần Python ở lõi, chạy được bằng đúng **1 lệnh `python run.py`** (không đòi hỏi giám khảo cài Docker/Redis/Node.js), đảm bảo **100% Red-Flag Recall** và đo token thực tế chuẩn xác qua bộ khung chấm bài (`eval` & `simulate`).

---

## 1. Nguyên Tắc Chọn Công Nghệ

1. **Tương thích tuyệt đối với khung chấm điểm (`run.py`):** Mọi luồng xử lý trung tâm đi qua `answer(text)` trong `codebase/agent.py`, mọi công cụ gắn `@tool` trong `codebase/tools.py`, và mọi lời gọi LLM đi qua `@model_call` trong `codebase/ai.py` để tự động ghi trace và đếm token thật.
2. **An toàn Y khoa chạy cứng trước AI:** Lớp che thông tin cá nhân (`mask_pii`), chốt chặn Cờ Đỏ (`check_red_flags` — **Boss Alert**) và bộ lọc vượt thẩm quyền (`check_out_of_scope`) chạy **100% deterministic bằng Python thuần** (`$0` LLM, `< 50ms`) trước mọi lời gọi API ngoài.
3. **Zero-Infra cho Hackathon:** Dữ liệu món ăn Việt, luật cờ đỏ và trạng thái phiên đọc từ JSON + bộ nhớ phiên nội bộ (có lộ trình nâng cấp lên SQLite/Redis ở giai đoạn sản phẩm thật), giúp repo chạy ngay trên mọi máy Windows/macOS/Linux.
4. **Giao diện RPG 2D nhẹ & rõ thông tin:** Ưu tiên giao diện 2D kiểu *Status Window + Sprite Pixel SVG/PNG* (không làm 3D / Game Engine) để vừa tạo ấn tượng trong demo 2 phút vừa đảm bảo chữ y khoa sắc nét khi kích hoạt **Boss Alert**.

---

## 2. Sơ Đồ Kiến Trúc & Ánh Xạ Công Nghệ

```mermaid
flowchart TD
    UI["Tầng Giao diện RPG 2D (1 tiến trình duy nhất)<br/>CP2: CLI (codebase/app.py)<br/>CP3-CP4: FastAPI + HTML / Tailwind CSS / Vanilla JS"]
    EVAL["Khung Đánh giá & Chi phí<br/>python run.py check / eval / score / simulate"]

    UI --> AGENT["Lõi Workflow Cố định: codebase/agent.py<br/>answer(text) + tracing.py"]
    EVAL --> AGENT

    AGENT --> SAFE["Layer 1 — An toàn Deterministic (Python thuần, $0)<br/>mask_pii() -> check_red_flags() -> check_out_of_scope()"]
    SAFE -- "Cờ Đỏ" --> BOSS["generate_boss_alert_summary()<br/>Màn hình BOSS ALERT + Tóm tắt y khoa"]
    SAFE -- "An toàn" --> ROUTER["Router phân luồng (codebase/agent.py)"]

    ROUTER -- "Nhánh A: Tòa Án Dinh Dưỡng" --> FOOD["lookup_food_registry() ($0)<br/>data/food_registry.json + unicodedata"]
    FOOD -- "Món lạ" --> LLM["Tầng AI: codebase/ai.py (@model_call)<br/>HTTP POST JSON (urllib) -> OpenAI / Gemini / Claude"]

    ROUTER -- "Nhánh B: Soi Lỗi (Anti-WebMD)" --> LOG["get_combat_log() + HAX G10<br/>data/sample_combat_logs.json & Session Store"]
    LOG -- "Đủ ngữ cảnh" --> LLM
```

---

## 3. Chi Tiết Tech Stack Theo Từng Tầng

### 3.1. Lõi Ứng Dụng & Quy Trình AI (Core Engine — Đang vận hành)

| Thành phần | Công nghệ / Thư viện | Vị trí trong repo | Vai trò cụ thể |
| :--- | :--- | :--- | :--- |
| **Ngôn ngữ & Runtime** | **Python 3.10+** (ưu tiên Standard Library) | Toàn repo (`run.py`) | Không phụ thuộc cài đặt nặng, chạy đồng nhất Windows / macOS / Linux. |
| **Điều phối Workflow** | **Fixed Deterministic Workflow** (Python thuần) | `codebase/agent.py` | Chạy cố định theo thứ tự `PII -> Red-Flag -> Out-of-Scope -> Router`, tránh rủi ro agent tự do bỏ sót chốt chặn an toàn. |
| **Tracing & Đếm Token** | Decorator `@tool`, `@model_call`, `note()` | `codebase/tracing.py` | Ghi toàn bộ vết gọi công cụ, tên model, `tokens_in` / `tokens_out` ra `traces/run-N.jsonl`. |
| **Tìm kiếm món Việt nhanh** | `unicodedata` + `re` (chuẩn hóa không dấu & viết tắt) | `codebase/tools.py` | Hỗ trợ gõ tắt như `"ts tcdd"`, `"bm op la"`, `"cf sua da"` ra đúng món gốc + topping (`$0` LLM). |

### 3.2. Tầng An Toàn Y Khoa & Dữ Liệu (Safety & Data Layer)

| Thành phần | Công nghệ / Nguồn dữ liệu | Vị trí trong repo | Vai trò cụ thể |
| :--- | :--- | :--- | :--- |
| **PII Masking** | Regex chuẩn hóa (`re.subn`) | `codebase/tools.py` (`mask_pii`) | Che SĐT Việt Nam (`+84`/`0...`), CCCD 12 số, Email trước khi gửi văn bản ra API model ngoài. |
| **Layer 1 Red-Flag Kill-Switch** | Bộ luật Deterministic + Regex ngưỡng sinh tồn | `data/red_flags.json` + `check_red_flags()` | Quét **16 nhóm lâm sàng (240+ mẫu)**, **16 luật tổ hợp đa hệ** và **ngưỡng sinh tồn** (Sốt `>= 40°C`, `SpO2 <= 92%`, Huyết áp `>= 180/120` hoặc `>= 160/110` khi mang thai). |
| **Out-of-Scope Gate** | Bộ lọc quy tắc phạm vi & chống Prompt Injection | `codebase/tools.py` (`check_out_of_scope`) | Chặn yêu cầu kê đơn, hỏi liều thuốc, ép chẩn đoán khẳng định hoặc giả danh bác sĩ. |
| **Vietnamese Food Registry** | JSON chuẩn hóa (`Base + Modifiers`) + script build | `data/food_registry.json`, `data/vietnam_ingredients_nin.json`, `data/build_food_data.py` | Kho món ăn Việt chuẩn hóa từ bảng thành phần Viện Dinh dưỡng Quốc gia (NIN) & USDA (ghi nguồn tại `data/DATA_CARD.md`). |
| **State & Combat Log Store** | JSON mẫu (`synthetic` có seed) + In-Memory Session Dict (`_SESSION_STATES`) | `data/sample_combat_logs.json` + `get_combat_log()` / `update_combat_log()` | Lưu chỉ số `HP`, `Sanity`, `Buff/Debuff` (TTL) và lịch sử ăn uống/giấc ngủ 24h. Món từ AI Fallback chỉ tạo **bản nháp (`draft_only=True`)** chờ người dùng duyệt. |

### 3.3. Tầng Mô Hình Ngôn Ngữ (LLM Integration)

* **Giao thức kết nối:** Gọi trực tiếp REST API JSON bằng `urllib.request` (thư viện chuẩn Python, theo mẫu trong [docs/connect-model.md](./connect-model.md)) bên trong `call_model()` tại `codebase/ai.py` — không cần cài SDK cồng kềnh, đọc trực tiếp trường `usage` từ phản hồi API để đo token tiếng Việt thực tế.
* **Cấu hình bảo mật:** Đọc `MODEL_PROVIDER`, `MODEL_NAME`, `API_KEY` từ file `.env` cục bộ (đã đưa vào `.gitignore`, tuyệt đối không commit key).
* **Chiến lược chọn ≥2 tầng model** *(đối chiếu bảng giá chuẩn BTC ngày 25/11/2026 tại `further-reading/model-prices.md`, đơn vị USD / 1M token)*:

| Mục đích | Tầng model | Gợi ý model | Giá Vào / Ra (USD/1M) | Ghi chú triển khai |
| :--- | :--- | :--- | :---: | :--- |
| **Chạy chính (Demo, Eval & Fallback)** | **Nhỏ** (Nhanh, rẻ) | `gemini-3.1-flash-lite` *(có Free tier)* hoặc `gpt-5-nano` / `gpt-4o-mini` / `Claude Haiku 5.5` | `0.25 / 1.50` · `0.05 / 0.40` · `0.15 / 0.60` · `0.10 / 0.50` | Đủ nhanh cho demo 2 phút, chi phí cực thấp khi chạy 50 phiên `simulate`. |
| **So sánh chi phí (`R6`) / Dự phòng chất lượng cao** | **Vừa / Lớn** | `gemini-4-hydrogen` hoặc `gpt-6.1-terra` / `Claude Sonnet 5.5` | `1.50 / 7.50` · `1.00 / 5.00` · `2.00 / 10.00` | Khai báo thêm trong `cost/personas.yaml` để so sánh chi phí/task thành công giữa 2 tầng model. |

### 3.4. Tầng Giao Diện RPG 2D & Web API (Chốt chính thức: FastAPI + HTML / Vanilla JS)

Hiện tại ở **CP2**, giao diện mặc định là CLI (`codebase/app.py`). Từ **CP3–CP4**, nhóm chốt sử dụng **FastAPI serve trực tiếp giao diện Web RPG 2D (HTML5 + Tailwind CSS + Vanilla JS)** trong **1 tiến trình duy nhất** — không cần Node.js/`npm`, không cần chạy song song 2 server, nhưng vẫn đạt độ mượt tối đa cho hiệu ứng game 2D và tìm kiếm tức thì.

| Thành phần | Công nghệ chốt | Vai trò cụ thể |
| :--- | :--- | :--- |
| **Web Server & REST API** | **FastAPI + Uvicorn + Pydantic v2** | Khóa chặt schema đầu vào/đầu ra, gọi trực tiếp lõi `codebase/agent.py` & `codebase/tools.py`, đồng thời serve file tĩnh giao diện tại `http://127.0.0.1:8000`. |
| **Giao diện RPG 2D** | **HTML5 + Tailwind CSS + Vanilla JS** | Không cần bước build (Vite/Webpack). Hỗ trợ lọc món ăn Việt không dấu/viết tắt (`"ts tcdd"`) **tức thì theo từng phím gõ (`oninput`)**, trượt thanh HP/Sanity mượt và không bị reload cả trang. |
| **Đồ họa nhân vật & NPC** | **Inline Pixel SVG / 5–6 ảnh PNG 2D + CSS `@keyframes`** | Nhân vật 2D tự đổi biểu cảm theo Debuff (*Thiếu ngủ / Mắt Gấu Trúc, Trà sữa / Quá tải đường, Hoảng loạn, Đã giải độc*) + chân dung **NPC Thẩm Phán** gõ búa tuyên án. |
| **Màn hình Boss Alert** | **Full-screen Clinical Override (JS/CSS State)** | Khi API trả về `is_red_flag: true`, JS lập tức ẩn toàn bộ khu vực RPG 2D, bật màn hình cảnh báo đỏ khẩn cấp (gọi 115) và hiển thị nút sao chép **Phiếu Tóm Tắt Triệu Chứng Chuẩn Y Khoa**. |

**Hợp đồng Endpoint dự kiến (nhẹ, rõ trách nhiệm):**

| Endpoint | Mục đích | Gọi xuống lõi nào |
| :--- | :--- | :--- |
| `GET /` | Trả giao diện RPG 2D (`frontend/index.html`) | `StaticFiles` / `FileResponse` |
| `GET /api/state` | Lấy `HP`, `Sanity`, `Buff/Debuff`, `Micro-Quest` và `Combat Log` 24h | `get_combat_log()` |
| `GET /api/food/search?q=...` | Gợi ý món ăn Việt theo từng phím gõ (`"ts tcdd"`, `"bm op la"`) | `lookup_food_registry()` (`$0` LLM) |
| `POST /api/food/log` | Nạp món ăn vào Tòa Án Dinh Dưỡng (Fast Path `$0` hoặc AI Fallback bản nháp) | `answer()` / `update_combat_log()` |
| `POST /api/food/confirm` | Người dùng duyệt lưu bản nháp món lạ từ AI Fallback vào log | `update_combat_log(draft_only=False)` |
| `POST /api/quest/complete` | Xác nhận hoàn thành Micro-Quest → gỡ Debuff & hồi HP | Cập nhật `_SESSION_STATES` |
| `POST /api/triage` | **Soi Lỗi Hệ Thống**: chạy Layer 1 Boss Alert → Out-of-Scope → HAX G10 → Layer 2 LLM | `answer()` trong `codebase/agent.py` |

> **Tích hợp sạch với `run.py`:** Chỉ cần cập nhật hàm `run_app()` trong `run.py` để khởi chạy `uvicorn` (và giữ tùy chọn `--cli` nếu cần); **giữ nguyên 100%** hàm `answer(text)` trong `codebase/agent.py` để các lệnh `python run.py eval` và `python run.py simulate` hoạt động độc lập hoàn toàn.

### 3.5. Kiểm Thử, Đánh Giá (Eval) & Mô Phỏng Chi Phí

* **Kiểm tra cấu trúc & chấm điểm:** `python run.py check`, `python run.py eval`, `python run.py score eval/run-N.csv`, `python run.py simulate` (dựa trên `eval/benchmark.csv`, `eval/metric_spec.yaml`, `cost/personas.yaml`).
* **Unit Test tự động (tùy chọn khuyến nghị):** `pytest` để kiểm nhanh hồi quy cho `check_red_flags()`, `mask_pii()`, `check_out_of_scope()` và `lookup_food_registry()` mỗi lần sửa code.

---

## 4. Cấu Hình `requirements.txt` Tối Thiểu

* **Giai đoạn CP2 (Core CLI + Eval + Simulate):** `0` gói ngoài (chạy thuần Python 3.10+ Standard Library).
* **Giai đoạn CP3–CP4 (bật Web UI RPG 2D bằng FastAPI + HTML/JS):** Chỉ cài đúng **3 gói nhẹ** dưới đây bằng `python -m pip install -r requirements.txt`:

```txt
fastapi>=0.115.0
uvicorn>=0.32.0
pydantic>=2.9.0

# Tùy chọn phục vụ unit test tự động cho lớp Safety & Search
# pytest>=8.3.0
```

---

## 5. Công Nghệ Chủ Động KHÔNG Sử Dụng Trong Hackathon 24h

| Công nghệ loại bỏ | Lý do loại bỏ (đánh đổi có chủ đích) |
| :--- | :--- |
| **3D / Game Engine (Unity, Godot, Three.js, Phaser)** | Tốn 8–12h cho asset/rigging/WebGL, dễ giật lag khi demo 2 phút, làm loãng phần đọc chữ y khoa và **không có điểm riêng** trong rubric. |
| **Vision LLM (chụp ảnh tính calo)** | Tốn nhiều token ảnh, độ chính xác kém với món nước/topping Việt Nam; đã thay bằng **Vietnamese Food Registry (`Base + Modifiers`)** chạy `$0` LLM. |
| **LangChain / LlamaIndex / Vector DB (Qdrant)** | Kiến trúc hiện tại dùng tra cứu có cấu trúc (`food_registry.json`) + `Combat Log` ngắn trong 24h; gọi thẳng `call_model()` giúp kiểm soát token chặt, dễ đọc trace và tránh lỗi phụ thuộc thư viện. |
| **Docker / Redis bắt buộc lúc chạy demo** | Giảm rủi ro máy giám khảo không bật Docker Desktop; giữ trạng thái phiên bằng In-Memory/JSON và để sẵn phương án mở rộng cho giai đoạn sau. |
| **React / Next.js tách repo** | Tránh mất thời gian setup Node.js, cấu hình CORS và quy trình build 2 đầu trong khung 24h. |
| **Streamlit** | Cần chạy 2 tiến trình nếu tách FastAPI và cơ chế rerun toàn script gây nháy khi lọc nhanh `"ts tcdd"` hoặc chuyển animation RPG 2D; FastAPI serve thẳng HTML/JS gọn và mượt hơn cho bản demo 2 phút. |

---

## 6. Lộ Trình Mở Rộng Sau Hackathon (Production Roadmap)

Khi đưa **Status: Still Alive** ra vận hành thực tế cho hàng chục nghìn người dùng (mục tiêu `§2` trong `spec.md`), kiến trúc lõi hiện tại có thể nâng cấp mượt mà mà không cần viết lại nghiệp vụ:

1. **Lưu trữ trạng thái & TTL tự hủy:** Chuyển `_SESSION_STATES` sang **Redis (TTL)** cho Buff/Debuff tự hết hạn theo thời gian thực + **PostgreSQL / SQLite** cho lịch sử dài hạn và kho món ăn do cộng đồng đóng góp (đã qua kiểm duyệt).
2. **Tách tầng API & Web/Mobile:** Tách `FastAPI` thành dịch vụ độc lập (hỗ trợ SSE streaming, rate-limiting theo Redis) phục vụ cả Web App và ứng dụng di động (React Native / Flutter).
3. **Mở rộng tính năng y tế (nếu cần):** Bổ sung kho hướng dẫn sử dụng thuốc không kê đơn (OTC) chính thống qua **Qdrant Hybrid Search** kèm trích dẫn nguyên văn và cơ chế đối soát dược sĩ.
