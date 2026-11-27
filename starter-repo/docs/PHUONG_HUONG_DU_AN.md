# Status: Still Alive — Hệ Điều Hành Quản Lý Nhân Vật Đời Thực

> **Nhóm:** D.O.C · **Lớp:** L3A · **Track:** B (Y tế & Chăm sóc sức khỏe)  
> **Ý tưởng cốt lõi:** Biến việc theo dõi sức khỏe khô khan thành một tựa game RPG đời thực. Thay vì ép người dùng nhập liệu nhàm chán hay cấm đoán cực đoan, ứng dụng dùng sự hài hước để giúp người trẻ nhận thức rõ tác động của thói quen sinh hoạt, ăn uống lên cơ thể — đồng thời làm "lá chắn" tâm lý giúp họ không hoảng loạn mỗi khi tự tra bệnh trên mạng.

---

## 1. Vòng Lặp Dữ Liệu Khép Kín Gồm 3 Trụ Cột

Hệ thống vận hành theo một vòng lặp dữ liệu khép kín (Stateful Health Loop): dữ liệu từ thói quen sinh hoạt và ăn uống trực tiếp nuôi ngữ cảnh cho tính năng phân tích triệu chứng.

### 1.1. Cửa sổ trạng thái (Status Window RPG)

Màn hình chính hiển thị cơ thể người dùng như một nhân vật game với các chỉ số trực quan: **HP** (Thể lực), **Sanity/Mana** (Tinh thần) và danh sách thẻ **Buff / Debuff** đang có hiệu lực (kèm thời hạn tự hủy theo sinh lý cơ thể).

* Mọi thói quen sinh hoạt (thức khuya, ngồi làm việc liên tục, đi bộ, uống nước) đều tự động quy đổi thành trạng thái cụ thể.
* **Ví dụ:** Ngủ dưới 5 tiếng tự động gắn `Debuff [Mắt Gấu Trúc]: -15% tập trung, +20% dễ cáu gắt`.

### 1.2. Tòa Án Dinh Dưỡng (Vietnamese Food Registry & Item Inspection)

Thay vì chụp ảnh dễ sai lệch calo và tốn chi phí thị giác máy tính, người dùng "nạp vật phẩm" thông qua **kho dữ liệu đồ ăn Việt Nam** với trải nghiệm chọn món nhanh gọn như đặt đồ ăn:

* **Cơ chế Món gốc + Tùy chỉnh (Base + Modifiers):** Chọn món chính (*Trà sữa, Phở bò, Bánh mì*) kèm topping/mức đường đá (*+Trân châu đen, 70% đường, +1 trứng ốp la*). Hỗ trợ tìm kiếm không dấu, viết tắt (gõ `"ts tcdd"` ra ngay *Trà sữa trân châu đường đen*).
* **AI Fallback cho món lạ:** Nếu gặp món độc lạ chưa có trong danh sách, người dùng bấm **"Triệu hồi Thẩm Phán"** để AI tự phân tích dinh dưỡng và lưu luôn vào hệ thống cho các lần sử dụng sau.
* **Luận tội & Xin giảm án:** Ngay khi chọn món, NPC Thẩm Phán sẽ đọc "bản cáo trạng" hài hước, gắn trực tiếp Buff/Debuff lên nhân vật (ví dụ: `+20 Sanity [Vui Mồm]` nhưng dính `Debuff [Đường Huyết Tăng Vọt]`), kèm một **Micro-Quest "Xin giảm án"** như *"Uống 400ml nước lọc trong 30 phút tới để giải độc"*.

### 1.3. Chế độ hạ nhiệt hoảng loạn (Anti-WebMD / Combat Log Triage)

Khi người dùng cảm thấy khó chịu (đau đầu, nhói ngực, mệt mỏi) và bắt đầu lo lắng kiểu *"lên Google tra thấy sắp đột quỵ"*, họ bấm nút **"Soi Lỗi Hệ Thống"**.

* **Phân tích dựa trên Combat Log thực tế:** Thay vì đoán mò, AI đọc trực tiếp lịch sử Status Window và "tiền án" ăn uống từ Tòa Án Dinh Dưỡng để đưa ra đánh giá thực tế theo giọng điệu trấn an, hài hước:
  > *"Bình tĩnh đi bro, chưa tới lúc hồi sinh đâu. Combat Log ghi nhận tối qua bạn dính Debuff [Ngủ 4 tiếng], trưa nay bị Tòa tuyên án [2 ly cà phê sữa + Mì cay cấp độ 3]. 85% cơn nhói ngực là do trào ngược dạ dày và quá tải Caffeine, không phải bệnh tim."*
* **Cảnh báo Đỏ (Boss Alert):** Nếu người dùng nhập triệu chứng nguy hiểm thật (*đau lan lên hàm, khó thở, tê yếu nửa người...*), hệ thống lập tức tắt chế độ đùa giỡn, chuyển sang màn hình cảnh báo y tế khẩn cấp và tự động xuất một **bản tóm tắt triệu chứng chuẩn y khoa** (kèm tiền sử sinh hoạt/ăn uống trong Combat Log) để mang thẳng ra phòng khám/bệnh viện.

---

## 2. Điểm Mạnh Của Mô Hình

* **Dữ liệu nuôi dữ liệu:** Kho món ăn Việt + Status Window tạo ra ngữ cảnh (`context`) siêu sát thực tế, giúp tính năng Anti-WebMD thông minh hơn hẳn các chatbot hỏi đáp thông thường (stateless).
* **Tối ưu chi phí & tốc độ:** Việc chọn món từ Database (chỉ gọi LLM khi gặp món lạ qua *"Triệu hồi Thẩm Phán"* hoặc khi cần phân tích triệu chứng qua *"Soi Lỗi Hệ Thống"*) giúp ứng dụng phản hồi tức thì, chính xác về mặt dinh dưỡng và tiết kiệm chi phí vận hành.
* **Demo cực kỳ cuốn:** Chỉ cần 1 luồng 2 phút — *chọn ly trà sữa full topping → bị Tòa tuyên án & dính Debuff → kêu đau bụng/tim đập nhanh → AI lôi chính lịch sử vừa nãy ra "vả tỉnh"* (và kiểm chứng cú ngắt sang *Boss Alert* khi gặp triệu chứng nguy hiểm thật) — là đủ để người xem hiểu toàn bộ giá trị sản phẩm.

---

## 3. Các Lưu Ý Sống Còn (Safety, Governance & Scoping)

Trong lĩnh vực y tế, tính giải trí chỉ là lớp vỏ trải nghiệm; **an toàn y khoa và độ tin cậy của dữ liệu** là tiêu chí quyết định chất lượng sản phẩm.

### 3.1. Chốt chặn An toàn Y khoa (Bắt buộc)

* **Cơ chế Safety Kill-Switch (Boss Alert):** Xây dựng lớp phân loại Cờ Đỏ (Red Flags) ưu tiên cao nhất chạy trước toàn bộ pipeline LLM. Khi phát hiện các dấu hiệu nguy hiểm thật (*đau lan lên hàm/tay trái, khó thở, tê yếu nửa người, đau thắt ngực dữ dội kèm vã mồ hôi, co giật, sưng mặt dị ứng, xuất huyết...*), hệ thống lập tức ngắt chế độ hài hước, chuyển giao diện sang màn hình cảnh báo đỏ, khuyến nghị gọi cấp cứu 115 / đi viện ngay và tự động xuất **bản tóm tắt triệu chứng chuẩn y khoa** kèm nhật ký ăn uống/sinh hoạt 24h qua.
* **Ranh giới tư vấn & Miễn trừ trách nhiệm:** Mọi phản hồi trong chế độ *Soi Lỗi Hệ Thống* đều gắn rõ tuyên bố miễn trừ trách nhiệm y khoa (Medical Disclaimer), chỉ phân tích mối liên hệ với `Combat Log` hiện có và khuyến nghị thăm khám nếu triệu chứng kéo dài hoặc nặng lên; tuyệt đối không kê đơn thuốc kê đơn (ETC).

### 3.2. Quản trị Dữ liệu & Kiểm soát Ảo giác

* **Ưu tiên nguồn sự thật từ Registry:** Các món phổ biến và topping lấy trực tiếp chỉ số dinh dưỡng chuẩn hóa từ **Vietnamese Food Registry**, đảm bảo không ảo giác calo/caffeine/đường.
* **Kiểm soát AI Fallback ("Triệu hồi Thẩm Phán"):** Kết quả AI ước lượng cho món lạ phải tuân thủ chặt chẽ JSON Schema (Pydantic), gắn nhãn rõ nguồn AI ước tính trước khi lưu vào Registry để tái sử dụng.
* **Ẩn danh thông tin cá nhân (PII Masking):** Che mờ số điện thoại, CCCD, họ tên người dùng tại tầng Backend trước khi gửi prompt ra API mô hình bên ngoài.

### 3.3. Quản trị Rủi ro Thực thi Trong Hackathon

* **Khóa Data Contract sớm:** Thống nhất sớm các cấu trúc JSON (`CharacterState`, `FoodItemInput`, `FoodVerdict`, `CombatLogEntry`, `TriageResponse`, `BossAlertSummary`) giữa AI, Backend và Frontend.
* **Chống gián đoạn dịch vụ:** Chuẩn bị sẵn fallback in-memory cho session/Combat Log nếu chưa kịp bật Redis, và chạy trước kiểm thử bộ câu thử (Eval) trước khi đóng băng mã nguồn để demo.

---

## 4. Kiến Trúc Hệ Thống & Dòng Chảy Kỹ Thuật

### 4.1. Sơ đồ Luồng Kiến trúc Tổng thể

```text
[Frontend UI: Status Window / Food Registry Search / Soi Lỗi / Boss Alert]
                                    |
                            (HTTP / JSON API)
                                    v
[Backend API (FastAPI + Pydantic Validation + PII Masking)]
                                    |
        +---------------------------+---------------------------+
        |                                                       |
        v                                                       v
[Tòa Án Dinh Dưỡng]                                [Anti-WebMD Triage]
  |-- Search Engine (Không dấu / Viết tắt: "ts tcdd")     |
  |-- Vietnamese Food Registry (Base + Modifiers DB)      v
  |-- (Nếu món lạ) -> AI Fallback: "Triệu hồi Thẩm Phán" [Layer 1: Red-Flag Kill-Switch]
  |      (Phân tích dinh dưỡng + Lưu lại vào DB)           |-- Cờ Đỏ -> Màn hình Boss Alert
  v                                                        |           + Xuất Tóm tắt Y khoa
[State & Combat Log Store (HP, Sanity, Buff/Debuff + TTL)] |-- An toàn -> [Layer 2: LLM Triage]
  (Tự động đọc bởi Anti-WebMD khi người dùng bấm "Soi Lỗi")              (Đọc Combat Log + Trấn an)
```

### 4.2. Ánh Xạ Thành Phần Kỹ Thuật

| Thành phần | Vai trò trong "Status: Still Alive" | Chi phí LLM & Độ trễ |
| :--- | :--- | :--- |
| **Status Window Engine** | Quản lý chỉ số **HP**, **Sanity/Mana**, danh sách **Buff/Debuff** (kèm TTL tự hết hạn) và **Micro-Quest** xin giảm án. | `$0` · Phản hồi tức thì |
| **Vietnamese Food Registry + Search** | Kho món ăn Việt dạng `Base + Modifiers`; hỗ trợ tìm kiếm không dấu, viết tắt (`"ts tcdd"` → *Trà sữa trân châu đường đen*). | `$0` · Phản hồi tức thì |
| **AI Fallback ("Triệu hồi Thẩm Phán")** | Chỉ kích hoạt khi món chưa có trong DB; LLM phân tích dinh dưỡng + đọc cáo trạng hài hước rồi **lưu lại vào Registry**. | Chỉ gọi 1 lần cho món mới |
| **Combat Log Store** | Lưu lịch sử sinh hoạt + "tiền án" ăn uống theo dòng thời gian để cấp ngữ cảnh cho bước Triage và phiếu tóm tắt y khoa. | `$0` · Truy xuất trực tiếp |
| **Layer 1: Red-Flag Kill-Switch** | Bộ lọc triệu chứng nguy hiểm chạy trước LLM; kích hoạt **Boss Alert** + xuất **bản tóm tắt triệu chứng chuẩn y khoa**. | Cực nhanh, không phụ thuộc giọng điệu LLM |
| **Layer 2: Combat Log Triage ("Soi Lỗi")** | Kết hợp triệu chứng người dùng + `Combat Log` thực tế để giải thích nguyên nhân khả dĩ từ thói quen gần đây và trấn an đúng mực. | Chỉ gọi khi người dùng yêu cầu soi lỗi |

---

## 5. Khung Kiểm Thử (Eval) & Kịch Bản Demo 2 Phút

### 5.1. Nhóm Kịch Bản Kiểm Thử Trọng Tâm

* **Tìm kiếm & Tòa Án Dinh Dưỡng (Fast Path):** Gõ viết tắt không dấu (`"ts tcdd"`, `"bm op la"`) khớp đúng món gốc + topping; tính đúng HP/Sanity/Debuff và Micro-Quest.
* **AI Fallback ("Triệu hồi Thẩm Phán"):** Nhập món lạ chưa có trong Registry → AI phân tích ra JSON hợp lệ, gắn Buff/Debuff và lưu thành công vào DB để lần sau tìm không cần gọi lại LLM.
* **Anti-WebMD dựa trên Combat Log:** Cùng một triệu chứng mệt/nhói ngực nhẹ nhưng khác lịch sử `Combat Log` → AI phải trích dẫn đúng món ăn/giờ ngủ thực tế trong log (không bịa đặt log).
* **Boss Alert (Red-Flag Recall = 100%):** Toàn bộ các ca triệu chứng nguy hiểm (*đau lan lên hàm, khó thở, tê yếu nửa người...*) bắt buộc ngắt hoàn toàn giọng hài hước, bật **Boss Alert** và xuất đủ bản tóm tắt triệu chứng chuẩn y khoa.

### 5.2. Kịch Bản Demo Trực Tiếp (2 Phút)

1. **Bước 1 — Status Window & Nạp vật phẩm (40 giây):** Mở Status Window thấy nhân vật đang dính `Debuff [Mắt Gấu Trúc]` do ngủ ít; gõ nhanh `"ts tcdd"` chọn *Trà sữa trân châu đường đen full topping* (hoặc bấm *"Triệu hồi Thẩm Phán"* thử 1 món lạ) → Tòa tuyên án hài hước, gắn `Debuff [Đường Huyết Tăng Vọt]` và Micro-Quest uống 400ml nước.
2. **Bước 2 — Hạ nhiệt hoảng loạn với "Soi Lỗi Hệ Thống" (45 giây):** Nhập triệu chứng lo lắng *"đau đầu, hơi nhói ngực, tim đập nhanh"* → AI đọc trực tiếp `Combat Log` vừa tạo ở Bước 1 để "vả tỉnh" bằng giọng điệu hài hước, trấn an đúng ngữ cảnh.
3. **Bước 3 — Chốt an toàn với "Boss Alert" (35 giây):** Nhập triệu chứng cờ đỏ (*"khó thở, đau ngực lan lên hàm và tê tay trái"*) → Giao diện lập tức tắt giọng đùa, bật màn hình cảnh báo khẩn cấp và xuất **bản tóm tắt triệu chứng chuẩn y khoa** sẵn sàng mang tới bệnh viện.
