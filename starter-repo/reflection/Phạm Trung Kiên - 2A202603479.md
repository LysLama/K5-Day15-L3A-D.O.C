# Reflection — Phạm Trung Kiên (MSV: 2A202603479)

> Nhóm D.O.C · Track B · Dự án *Status: Still Alive — Phòng Bé Capy Đang Cố Sống*

1. **Vai trò + phần mình làm (trỏ tới file / commit):**
   - Phụ trách **audit giao diện & kiểm thử tìm lỗi trang web** (kiểm tra hiển thị trên màn hình nhỏ, tràn khung, tương tác nút/tab, trải nghiệm thực tế của cả bản người dùng `/` và bản `/debug`).
   - Đề xuất và triển khai **tối ưu responsive toàn diện cho mobile** trên `starter-repo/codebase/web/index.html`, `starter-repo/codebase/web/styles.css` và `starter-repo/codebase/web/app.js`: bổ sung thanh Sticky Mini-HUD Bé Capy (hiển thị nhanh mood, HP%, Stamina% và nhảy nhanh xuống Phòng Bé Capy), chuyển các dãy chip/danh mục sang cuộn ngang 1 dòng giúp tiết kiệm ~300px chiều dọc, cố định lưới Thực đơn 2 cột, đặt `font-size: 16px` tránh iOS tự zoom khi nhập liệu, tối ưu khung chat theo `dvh` và làm nút Gọi 115 trong `BOSS ALERT` bung rộng 100% dễ bấm khẩn cấp.

2. **AI hỗ trợ mình thế nào (việc gì, công cụ gì, chỗ nào phải sửa lại output AI):**
   - Dùng **Cursor AI Agent** để đọc nhanh toàn bộ cấu trúc frontend (`index.html`, `styles.css`, `app.js`), giả lập viewport mobile (`390×844`) trong trình duyệt để đo trực tiếp chiều cao header, chiều cao nhóm chip và kiểm tra tràn ngang (`scrollWidth === innerWidth`).
   - AI giúp sinh nhanh các breakpoint CSS (`<= 920px`, `<= 640px`, `<= 380px`) và đồng bộ Mini-HUD trong `app.js`, tuy nhiên mình vẫn phải trực tiếp kiểm tra lại các chi tiết trải nghiệm thực tế như bố cục mobile khi chưa thấy Phòng Bé Capy ngay đầu trang, hiệu ứng bóng chỉ số bay (`launchStatOrbs`) bị bay ra ngoài màn hình điện thoại (nên chỉnh để bay thẳng vào Mini-HUD khi phòng Capy nằm dưới), và ép reload bỏ cache CSS để xác nhận giao diện thật.

3. **Một câu thử trượt của nhóm và mình học được gì từ nó:**
   - Trong `eval/report.md` (Lượt 2, `eval/run-2.csv`), nhóm có 1 câu trượt regression ở **`B01`** (`[Log: Ngủ 4 tiếng; 2 ly cà phê sữa đá; Mì cay cấp độ 3]` hỏi về nhói ngực nhẹ & tim đập nhanh): sau khi sửa `SYSTEM_TRIAGE` thêm nhiều ví dụ điều kiện `if-then`, model Llama 3.3 bị **rò ví dụ từ prompt** (gợi ý *"nghỉ tay và giãn cơ khi làm việc trên máy tính"* dù log không có) và viết câu tự mâu thuẫn ngữ nghĩa (*"không phải do thiếu ngủ hay cà phê... vì log có cả 2 yếu tố này"*).
   - Bài học rút ra: khi sửa lỗi trên AI (cả ở tầng prompt lẫn tầng UI), không nên nhồi quá nhiều quy tắc/ví dụ cứng dễ gây tác dụng phụ (regression) lên các ca đang đạt; thay vào đó cần tách phần logic xác định bằng code deterministic và luôn audit lại toàn bộ bộ test/giao diện sau mỗi lần chỉnh sửa.
