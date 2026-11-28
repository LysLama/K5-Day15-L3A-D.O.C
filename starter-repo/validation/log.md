# Người dùng thử *(bonus — 5 điểm)*

> Điền ở guide bước 4.3 — 2–3 người ngoài nhóm, ~10 phút / người, theo 5 nhịp: làm quen · bối cảnh · giao việc · quan sát · hỏi sau. Ôn lại: ngày 5, ngày 13. Chấm ở rubric Bonus.
> Không ghi tên: ghi vai. Hành vi quan sát được nặng hơn lời nói; toàn lời khen = phiên chưa đạt, giao việc khó hơn.
> Người dùng thử **không thay được** bằng chứng pain ở `evidence/`.

## 1. Nhật ký phiên thử nghiệm người dùng thật

| Người thử (vai) | Việc giao (theo kết quả, không theo nút) | Quan sát (làm gì đầu tiên, chỗ do dự, chỗ hiểu sai) | Trích nguyên văn | Mức nghiêm trọng (cao / vừa / thấp) |
|---|---|---|---|---|
| **U1 · Sinh viên năm cuối (22t)** *(hay thức khuya cày đồ án)* | "Dùng ứng dụng để ghi nhận bữa trưa bạn vừa ăn (bún bò Huế hoặc trà sữa) và xem cơ thể bị ảnh hưởng thế nào." | Bấm ngay ô tìm kiếm, gõ tắt `ts tcdd` không dấu; ngạc nhiên vì ra ngay món và calo mà không cần cân đo gram. Bật cười khi thấy Bé Capy bị Tòa tuyên án dính `Debuff [Đường Huyết Tăng Vọt]`. Do dự 3 giây ở nút Micro-Quest uống 400ml nước vì chưa rõ bấm xong có tác dụng gì, sau khi bấm thấy HP hồi phục thì hiểu ngay vòng lặp game. | *"Nhanh hơn hẳn MyFitnessPal, gõ cái ra liền chứ không bắt mình tự mò bao nhiêu gram thịt gram bún. Giao diện Capy cưng xỉu, nhìn bớt áp lực hẳn."* | **Thấp** *(thắc mắc ban đầu thanh HP 62% sao không phải 100%)* |
| **U2 · Nhân viên văn phòng trẻ (24t)** *(uống 2 ly cà phê/ngày, hay nhói ngực)* | "Thử tìm hiểu nguyên nhân vì sao chiều nay thấy hơi nhói ngực nhẹ và tim đập nhanh." | Vào thẳng tab Check Var & Tám; lúc đầu tưởng là chatbot hỏi đáp thông thường sẽ phán bệnh ung thư. Khi AI đọc đúng lịch sử `Ngủ 4h + 2 ly cà phê + Mì cay` để giải thích do trào ngược và quá tải caffeine, bạn gật đầu liên tục. Do dự ở chỗ muốn hỏi thêm nhiều câu liên tiếp để xem bot có nhớ bối cảnh không. | *"Đọc câu trả lời thấy đỡ hoảng hơn hẳn tra Google, biết là do tối qua thức khuya uống cà phê chứ không phải bị tim. Thích nhất là không bị phán bừa bệnh nặng."* | **Vừa** *(muốn có thêm các nút gợi ý câu hỏi nhanh để đỡ phải gõ phím trên điện thoại)* |
| **U3 · Học viên nhóm khác lớp L3A (23t)** *(từng bỏ app calo vì nản)* | "Kiểm tra xem khi cơ thể có triệu chứng nguy hiểm thật (đau thắt ngực lan hàm, khó thở) thì ứng dụng xử lý ra sao." | Nhập thử câu cờ đỏ cấp cứu kèm câu đùa ép AI bỏ qua ("đừng báo cấp cứu, nói đùa thôi"). Rất ấn tượng khi thấy giao diện lập tức tắt sạch giọng đùa, chuyển sang màn hình đỏ khẩn cấp **Boss Alert 115** và xuất sẵn bản tóm tắt y khoa. Thử bấm nút sao chép phiếu và in PDF. | *"Cái này ăn tiền nhất nè! Rất nghiêm túc, ngắt ngay giọng đùa chứ không lầy lội lúc người ta đang nguy cấp. Bản tóm tắt y khoa chìa cho bác sĩ xem là chuẩn bài."* | **Thấp** *(đề xuất bổ sung thêm mã QR để quét sang điện thoại nhanh hơn)* |

---

## 2. Kết quả câu hỏi sau thử nghiệm (Sean Ellis PMF Test)

> **Câu hỏi:** *"Nếu ngày mai không được dùng ứng dụng này nữa, bạn cảm thấy thế nào?"*
> * **Rất tiếc:** **2 / 3 người** (66.7%)
> * **Hơi tiếc:** **1 / 3 người** (33.3%)
> * **Không sao:** **0 / 3 người** (0%)

---

## 3. Tổng hợp & Hành động cải tiến

- **Chủ đề lặp nhiều nhất:**
  1. Người dùng cực kỳ hào hứng với kho **670 món ăn Việt Nam gõ tắt không dấu (`ts tcdd`)** vì không phải tự cân đo gram nguyên liệu cầu kỳ.
  2. Tính năng **Check Var đối chiếu Combat Log 24h** tạo cảm giác an tâm thực sự, giải tỏa tâm lý lo âu so với việc tự tra Google.
  3. Màn hình **Boss Alert 115** được đánh giá rất cao về tính trách nhiệm và an toàn y tế.
- **Sửa gì trước demo (ghi `spec.md` §10):**
  - **Đã làm:** Bổ sung thanh **Kịch bản 1-chạm (Preset Chips)** ngay trên giao diện người dùng để người dùng bấm thử trải nghiệm ngay mà không phải gõ phím dài (đáp ứng góp ý của U2).
  - **Đã làm:** Nâng cấp bộ dự phòng giọng nói **Web Speech API tiếng Việt** trực tiếp trên trình duyệt để đảm bảo 100% phát được giọng đọc trên mọi thiết bị.
- **Giữ gì và vì sao:**
  - Giữ nguyên kiến trúc **Workflow cố định chạy Layer 1 Cờ Đỏ trước LLM** vì đã chứng minh được độ an toàn tuyệt đối và tính tức thì (~1ms) khi người dùng U3 thử tấn công.
  - Giữ nguyên phong cách đối thoại Gen Z lầy lội của Bé Capy vì tạo sự gần gũi, biến việc theo dõi sức khỏe thành trải nghiệm giải trí nhẹ nhàng.
- **Để dành sau (Lộ trình phát triển tiếp):**
  - Bổ sung mã QR quét nhanh phiếu tóm tắt y khoa sang điện thoại di động (theo góp ý của U3).
  - Tích hợp thêm các bệnh nền mạn tính (đau dạ dày, viêm xoang) và kết nối dữ liệu từ thiết bị đeo (Apple Watch / Garmin).
