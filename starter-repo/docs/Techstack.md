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
    UI["Tầng Giao diện RPG 2D (1 tiến trình duy nhất, 0-dependency)<br/>Web Game 2D: Python ThreadingHTTPServer (codebase/web_server.py) + HTML5/CSS/Vanilla JS<br/>Tùy chọn CLI: python codebase/app.py --cli · Audio: edge-tts (tts.py)"]
    EVAL["Khung Đánh giá & Chi phí<br/>python run.py check / eval / score / simulate"]

    UI --> AGENT["Lõi Workflow Cố định: codebase/agent.py<br/>answer(text) + tracing.py"]
    EVAL --> AGENT

    AGENT --> SAFE["Layer 1 — An toàn Deterministic (Python thuần, $0)<br/>mask_pii() -> check_red_flags() -> check_out_of_scope()"]
    SAFE -- "Cờ Đỏ" --> BOSS["generate_boss_alert_summary()<br/>Màn hình BOSS ALERT + Tóm tắt y khoa + Giọng đọc 115"]
    SAFE -- "An toàn" --> ROUTER["Router phân luồng (codebase/agent.py)"]

    ROUTER -- "Nhánh A: Tòa Án Dinh Dưỡng" --> FOOD["lookup_food_registry() ($0)<br/>670 mục (143 món + 527 nguyên liệu NIN) + 100% ảnh CC WebP"]
    FOOD -- "Món lạ" --> LLM["Tầng AI: codebase/ai.py (@model_call)<br/>urllib.request -> Cloudflare Workers AI (Llama 3.3 70B FP8 Fast + failover pool)"]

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
| **Layer 1 Red-Flag Kill-Switch** | Bộ luật Deterministic + Regex ngưỡng sinh tồn + Lọc phủ định | `data/red_flags.json` + `check_red_flags()` | Quét **16 nhóm lâm sàng (273 mẫu)**, **16 luật tổ hợp đa hệ** và **4 ngưỡng sinh tồn** (Sốt `>= 40°C`, `SpO2 <= 92%`, Huyết áp `>= 180/120` hoặc `>= 160/110` khi mang thai), có lọc phủ định trực tiếp (vd *"không đau ngực"*). |
| **Out-of-Scope Gate** | Bộ lọc quy tắc phạm vi & chống Prompt Injection | `codebase/tools.py` (`check_out_of_scope`) | Chặn yêu cầu kê đơn, hỏi liều thuốc, ép chẩn đoán khẳng định hoặc giả danh bác sĩ. |
| **Vietnamese Food Registry** | Kho 2 tầng JSON (`Base + Modifiers`) + 100% ảnh CC offline | `data/food_registry.json` (143 món + 18 modifiers), `data/vietnam_ingredients_nin.json` (527 nguyên liệu NIN), `codebase/web/assets/foods/*.webp` | Tổng **670 mục** đều gắn ảnh WebP `256×192` (~1.48 MB) từ nguồn mở Creative Commons (`data/DATA_CARD.md`). |
| **State & Combat Log Store** | JSON mẫu (`synthetic`, `seed: 42`) + In-Memory Session Dict (`_SESSION_STATES`) | `data/sample_combat_logs.json` + `get_combat_log()` / `update_combat_log()` | Lưu chỉ số `HP`, `Sanity`, `Buff/Debuff`, `Micro-Quest`, lịch sử hội thoại và lịch sử ăn uống/giấc ngủ 24h. Món từ AI Fallback chỉ tạo **bản nháp (`draft_only=True`)** chờ người dùng duyệt. |

### 3.3. Tầng Mô Hình Ngôn Ngữ (LLM Integration — Đã nối thật ở CP3)

* **Giao thức kết nối:** Gọi trực tiếp REST API tương thích OpenAI bằng `urllib.request` (thư viện chuẩn Python) bên trong `call_model()` tại `codebase/ai.py` — không cần cài SDK cồng kềnh, đọc trực tiếp trường `usage` (`prompt_tokens`, `completion_tokens`) từ API để đo token tiếng Việt thực tế.
* **Cơ chế chống gián đoạn & bảo mật:** Hỗ trợ `MODEL_PROVIDER=cloudflare` (kèm failover pool `CLOUDFLARE_LLM_POOL` tự đổi tài khoản khi gặp `429/5xx`), `openai` hoặc `fake`. Toàn bộ key đặt trong `.env` (đã chặn bởi `.gitignore`).
* **2 tầng model đối chiếu trong `cost/personas.yaml` (xem ngày 28/11/2026, đơn vị USD / 1M token):**

| Mục đích | Model | Giá Vào / Ra (USD/1M) | Nguồn & ghi chú triển khai |
| :--- | :--- | :---: | :--- |
| **Chạy chính (Demo, Eval Run 1 & Fallback)** | `cloudflare-llama-3.3-70b-fp8-fast` (`@cf/meta/llama-3.3-70b-instruct-fp8-fast`) | `0.293 / 2.253` | Cloudflare Workers AI (`developers.cloudflare.com/workers-ai/platform/pricing/`). Đã chạy Eval Run 1: **21/23 = 91%**, 0 lỗi. |
| **So sánh chi phí (`R6`) — tầng siêu rẻ** | `gemini-3.1-flash-lite` | `0.25 / 1.50` | Google AI Pricing (`ai.google.dev/gemini-api/docs/pricing`). Khai báo sẵn trong `cost/personas.yaml` để so sánh song song trong `run.py simulate`. |

### 3.4. Tầng Giao Diện RPG 2D, Web Server & Audio (Thực tế CP3–CP4: 0-Dependency)

Tại CP3, nhóm quyết định tối ưu sâu hơn kế hoạch FastAPI ban đầu bằng cách dựng **`codebase/web_server.py` chạy thuần `http.server.ThreadingHTTPServer` của Python Standard Library (0 dependency)** serve trực tiếp giao diện Web Game 2D (`codebase/web/`). Nhờ vậy, chỉ cần đúng **1 lệnh `python run.py`** là mở ngay ứng dụng web tại `http://127.0.0.1:8000` mà giám khảo không phải cài thêm bất kỳ gói nào (đồng thời giữ `python codebase/app.py --cli` cho chế độ dòng lệnh).

| Thành phần | Công nghệ thực tế | Vị trí trong repo | Vai trò cụ thể |
| :--- | :--- | :--- | :--- |
| **Web Server & REST API** | **Python `ThreadingHTTPServer` (0 dependency)** | `codebase/web_server.py` | Gọi trực tiếp `agent.py`, `tools.py`, `ai.py`, `tracing.py` và `tts.py`; tách 2 đường dẫn: `/` (giao diện người dùng sạch) và `/debug` (trang Demo có Trace thời gian thực). |
| **Giao diện RPG 2D** | **HTML5 + CSS + Vanilla JS** | `codebase/web/index.html`, `app.js`, `styles.css`, `capybara.js`, `sound.js`, `voice.js` | Thực đơn tranh ảnh 1 chạm, lọc món Việt không dấu/viết tắt tức thì, thanh HP/Sanity/Debuff mượt, âm thanh game và chế độ thoại. |
| **Đồ họa Bé Capy & Món ăn** | **6 Animated WebP Bé Capy + 670 ảnh món ăn CC WebP** | `codebase/web/assets/` | Nhân vật Bé Capy tự đổi biểu cảm theo mood/Debuff + toàn bộ 670 mục ẩm thực chạy 100% offline (`~1.48 MB`). |
| **Text-to-Voice tiếng Việt** | **Microsoft Edge Neural TTS (`edge-tts`, tùy chọn, `$0` API)** | `codebase/tts.py` | 3 giọng đọc hài hước có nhấn nhá theo mệnh đề (`chibi`, `bestie`, `bro`) + 1 giọng **Cảnh báo Y khoa** trầm tĩnh (`clinical_override=True`) tự ngắt hài khi có **Boss Alert**. |
| **Màn hình Boss Alert** | **Full-screen Clinical Override (JS/CSS State)** | `codebase/web/app.js`, `styles.css` | Khi `is_red_flag: true`, giao diện lập tức ngắt hoàn toàn giọng RPG/hài hước, bật cảnh báo đỏ 115 và hiển thị **Phiếu Tóm Tắt Triệu Chứng Chuẩn Y Khoa** kèm nút sao chép. |

### 3.5. Kiểm Thử, Đánh Giá (Eval) & Mô Phỏng Chi Phí

* **Kiểm tra cấu trúc & chấm điểm:** `python run.py check`, `python run.py eval`, `python run.py score eval/run-N.csv`, `python run.py simulate` (dựa trên `eval/benchmark.csv`, `eval/metric_spec.yaml`, `cost/personas.yaml`).
* **Video dự phòng:** [docs/demo_debug_30s.mp4](./demo_debug_30s.mp4) quay luồng thao tác thật với model thật trên `/debug`.

---

## 4. Cấu Hình Phụ Thuộc Tối Thiểu

* **Chạy toàn bộ lõi + Web Game 2D + Eval + Simulate:** **0 gói ngoài** (Python 3.10+ Standard Library).
* **Tùy chọn bật giọng đọc Neural tiếng Việt (`tts.py`):** `python -m pip install edge-tts` (nếu không cài, ứng dụng vẫn chạy đầy đủ mọi tính năng và bỏ qua âm thanh TTS một cách an toàn).
* **Ghi chú về `requirements.txt`:** Giữ các gói chuẩn bị mở rộng sang FastAPI/Uvicorn/Pydantic cho giai đoạn Production (Mục 6); bản hackathon hiện tại chạy trực tiếp không cần cài đặt thêm.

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
