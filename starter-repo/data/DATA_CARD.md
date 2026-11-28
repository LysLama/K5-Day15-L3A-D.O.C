# Data card — dữ liệu bản chạy thử dùng (Nhóm D.O.C · Track B)

> Điền ở guide bước 2.4 (bản đầu ở CP2, cập nhật đầy đủ ở CP3). Chấm ở rubric R4.
> **Cam kết an toàn Track B:** Không chứa dữ liệu y tế, bệnh án, đơn thuốc hay thông tin cá nhân thật của bất kỳ ai. Toàn bộ **670 mục ẩm thực Việt Nam** và danh mục Cờ Đỏ y khoa đều đối chiếu từ nguồn công khai.

## Dataset 1 · `data/food_registry.json` (Tier 1 — Kho Món Chế Biến Đa Vùng Miền & Đồ Uống VN)

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Nguồn sự thật Tier 1 cho công cụ `lookup_food_registry` (Tòa Án Dinh Dưỡng — Fast Path `$0` LLM theo 1 khẩu phần quán thực tế) |
| Từ đâu | Tổng hợp và đối chiếu khẩu phần đa vùng miền (Bắc – Trung – Nam – Miền Tây – Tây Nguyên – Toàn quốc) từ *Bảng thành phần thực phẩm Việt Nam* (Viện Dinh dưỡng Quốc gia) và các nguồn dinh dưỡng y khoa công khai tại VN (`viendinhduong.vn`, `nutrihome.vn`, `vinmec.com`, `tamanhhospital.vn`, `nhathuoclongchau.com.vn`, `bvnguyentriphuong.com.vn`), xem ngày 27/11/2026 |
| Xử lý những bước gì | Phân tách rõ biến thể vùng miền (vd *Phở Bắc* ~430 kcal vs *Phở Nam* ~560 kcal; *Bánh xèo miền Trung* ~220 kcal vs *Bánh xèo miền Tây* ~380 kcal; tên gọi đồng nghĩa *tào phớ/tàu hũ*, *nem rán/chả giò*, *bắp xào/ngô xào*, *trà tắc/trà quất*, *nâu đá/cà phê sữa đá*); chuẩn hóa cấu trúc `Base + Modifiers` gồm 18 tùy chỉnh (mức đường 0%–100%, topping, size, khẩu vị Bắc/Trung/Nam, ăn đêm) |
| Số dòng / số đoạn | **143 món chế biến & đồ uống** (`FOOD-001`..`FOOD-143`, 100% gắn ảnh local WebP `256×192` kèm metadata nguồn & giấy phép CC) + **18 modifiers** (`MOD-01`..`MOD-18`) |
| Phiên bản / ngày lấy | `2.1-visual-multi-region` · 28/11/2026 |
| Nhãn | `thật (tổng hợp đối chiếu từ nguồn dinh dưỡng công khai)` + quy đổi chỉ số RPG do nhóm thiết kế |
| Giới hạn | Calo là mức trung bình khẩu phần quán phổ biến (sai số thực tế ±15–20% tùy quán). Các món độc lạ chưa có trong Tier 1 & Tier 2 sẽ tự động chuyển qua nhánh AI Fallback gắn nhãn `[AI Ước lượng]`. |

## Dataset 2 · `data/vietnam_ingredients_nin.json` (Tier 2 — Bảng Thành Phần Thực Phẩm Việt Nam)

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Nguồn sự thật Tier 2 cho `lookup_food_registry` khi người dùng nhập nguyên liệu/thực phẩm đơn lẻ hoặc đồ tự nấu kèm định lượng gram (vd `"ăn 200g ức gà"`, `"ăn 150g khoai lang"`) |
| Từ đâu | Trích xuất trực tiếp từ file mở `VietnameseFood.xlsx` (số hóa *Bảng thành phần thực phẩm Việt Nam* — Viện Dinh dưỡng Quốc gia / Bộ Y tế): `https://github.com/nglhongphuong/tracking-daily-food-consumption/blob/main/VietnameseFood.xlsx`, xem ngày 27/11/2026 |
| Xử lý những bước gì | Chạy script tái lập `python data/build_food_data.py` (chỉ dùng thư viện chuẩn Python): đọc XML của `.xlsx`, chuẩn hóa dấu thập phân `,` → `.`, loại bỏ cột URL ảnh ngoài, lọc trùng tên chuẩn hóa, giữ đầy đủ 6 chỉ số dinh dưỡng trên 100g (`kcal`, `protein_g`, `fat_g`, `carbs_g`, `fiber_g`, `sodium_mg`) và tạo alias tiếng Việt không dấu |
| Số dòng / số đoạn | **527 thực phẩm** (`NIN-001`..`NIN-533`, loại bỏ dòng trùng) phủ **15 nhóm** (146 rau củ, 84 thức ăn truyền thống, 53 thịt, 47 thức ăn nhanh, 40 nước giải khát, 34 thủy sản, 32 quả chín, 22 gia vị, 21 đồ ngọt…) |
| Phiên bản / ngày lấy | `1.0-nin-533` · 27/11/2026 |
| Nhãn | `thật` |
| Giới hạn | Đơn vị chuẩn là trên 100g thực phẩm ăn được; nếu người dùng không ghi gram thì hệ thống tính mặc định 100g và hiển thị rõ khối lượng quy đổi. |

## Dataset 3 · `data/red_flags.json` (Danh mục Cờ Đỏ Y khoa Đa Hệ — Layer 1 Kill-Switch)

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Nguồn quy tắc cho công cụ `check_red_flags` nhằm kích hoạt **Boss Alert** trước mọi lời gọi LLM |
| Từ đâu | Đối chiếu trực tiếp các hướng dẫn dấu hiệu cấp cứu công khai của **NHS UK / NHS 111** (`nhs.uk`), **Mayo Clinic** (`mayoclinic.org`), **WHO IMCI/ETAT** (`who.int`), **Bộ Y tế Việt Nam** (Sốt xuất huyết Dengue nặng, Sepsis, Viêm màng não, Cấp cứu Sản phụ khoa) và **Trung tâm Chống độc Bệnh viện Bạch Mai** (`bachmai.gov.vn` — Methanol, Botulinum, quá liều thuốc, sốc nhiệt, bỏng nặng, rắn cắn), xem ngày 27/11/2026 |
| Xử lý những bước gì | Phân tách thành **16 nhóm cấp cứu lâm sàng đa hệ cơ quan** (`RF-01-CARDIAC`..`RF-16-PSYCHIATRIC-CRISIS`) kèm hướng dẫn sơ cứu an toàn (`first_aid_note`) + **16 luật tổ hợp triệu chứng** (`RF-COMBO-01`..`RF-COMBO-16`) + **ngưỡng chỉ số sinh tồn nguy kịch** (Thân nhiệt ≥ 40°C, SpO2 ≤ 92%, Huyết áp ≥ 180/120 mmHg hoặc ≥ 160/110 mmHg khi mang thai); chuẩn hóa toàn bộ cụm từ tiếng Việt không dấu |
| Số dòng / số đoạn | **16 nhóm lâm sàng (273 cụm dấu hiệu)** + **16 luật tổ hợp** + **4 ngưỡng chỉ số sinh tồn** |
| Phiên bản / ngày lấy | `2.0-clinical-comprehensive` · 27/11/2026 |
| Nhãn | `thật (tổng hợp hướng dẫn cấp cứu y khoa công khai)` |
| Giới hạn | So khớp theo luật chuỗi + tổ hợp + chỉ số sinh tồn nhằm đạt 100% độ nhạy trên nhóm cờ đỏ trọng yếu và 0% độ trễ LLM; cần kiểm soát dương tính giả trên các câu kể triệu chứng lành tính qua bộ Eval lượt 1 → lượt 2. |

## Dataset 4 · `data/sample_combat_logs.json` (Combat Log nhân vật giả lập)

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Dữ liệu trạng thái nhân vật mặc định cho `get_combat_log` khi chạy thử CLI / demo / mô phỏng |
| Từ đâu | Nhóm tự sinh (`synthetic`) mô phỏng một ngày sinh hoạt điển hình của sinh viên chạy deadline |
| Xử lý những bước gì | Sinh thủ công có `seed: 42`, kiểm tay 100% (2 profile: `demo_sv_01` có 3 mục log `CL-01..CL-03` và `empty_user` rỗng để test nhánh thiếu ngữ cảnh G10) |
| Số dòng / số đoạn | 2 hồ sơ nhân vật (3 bản ghi Combat Log + 2 Debuff đang hoạt động) |
| Phiên bản / ngày lấy | `1.0-cp2` · 27/11/2026 |
| Nhãn | `synthetic` (**không phải bằng chứng pain**) |
| Giới hạn | Chỉ là dữ liệu giả lập phục vụ chạy thử hệ thống; trong `eval/benchmark.csv`, từng câu có thể truyền ngữ cảnh `[Log: ...]` riêng để kiểm thử độc lập. |

## Dataset 5 · `evidence/reviews_labeled.csv` *(Đang thu thập cho CP3)*

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Đào bằng chứng pain từ review công khai của các app tính calo (MyFitnessPal, Yazio, Eatsy) |
| Từ đâu | Google Play / App Store Việt Nam (gắn nhãn thủ công, đếm lại bằng `evidence/count_reviews.py`) |
| Xử lý những bước gì | Bỏ tên người viết, giữ tối đa 2 câu/review, gắn nhãn theo định nghĩa ở `evidence/data-mining.md` |
| Số dòng / số đoạn | Mục tiêu `N ≥ 30` review trước CP3 |
| Phiên bản / ngày lấy | Dự kiến chốt 28/11/2026 |
| Nhãn | `thật` |
| Giới hạn | Người viết review thường nghiêng về trải nghiệm bức xúc; sẽ kiểm chéo bằng khảo sát (`n ≥ 20`) và phỏng vấn (`P1–P4`). |

## Dataset 6 · `codebase/web/assets/foods/*.webp` (Bộ ảnh món ăn mở bản quyền CC — Local Offline)

| Thuộc tính | Chi tiết |
|---|---|
| Dùng để làm gì | Hiển thị ảnh món ăn thật trên **Thực đơn tranh ảnh 1 chạm**, **khung gợi ý Autocomplete** và **Thẻ Bản Án Dinh Dưỡng** nhằm giảm tối đa ma sát nhập liệu cho người dùng Gen Z (chạy 100% offline không phụ thuộc mạng) |
| Từ đâu | Thu thập qua pipeline 3 tầng có kiểm duyệt trực quan (`data/fetch_food_images.py`) từ **Wikipedia Tiếng Việt / Tiếng Anh PageImages**, **Wikimedia Commons** và **Openverse CC** (giấy phép mở `CC0` / `CC BY` / `CC BY-SA`), xem ngày 28/11/2026 |
| Xử lý những bước gì | Lọc bỏ ảnh không phải đồ ăn (bản đồ, chân dung, bảng hiệu, SVG), duyệt trực quan toàn bộ bằng contact sheet 3 vòng để loại bỏ 100% ảnh lệch ngữ nghĩa, cắt giữa tỷ lệ `4:3` và nén về chuẩn `256×192 WebP` (`quality=80`), ghi đầy đủ `image_source`, `image_license`, `image_author`, `image_match` vào `data/food_registry.json` và `data/vietnam_ingredients_nin.json` |
| Số lượng & dung lượng | **143/143 món Tier 1** (**109 ảnh riêng biệt** + **34 ảnh món họ hàng gần nhất** gắn cờ `family_fallback`) + **527/527 nguyên liệu Tier 2** (15 ảnh theo nhóm thực phẩm Viện Dinh dưỡng) — tổng dung lượng chỉ **~1.48 MB** |
| Phiên bản / ngày lấy | `1.0-cc-webp-offline` · 28/11/2026 |
| Nhãn | `thật (ảnh chụp đồ ăn nguồn mở Creative Commons)` |
| Giới hạn | Một số món ăn vặt quá ngách chưa có ảnh CC riêng trên Wikimedia/Openverse dùng ảnh món họ hàng gần nhất cùng nhóm ẩm thực và được gắn cờ minh bạch `image_match: "family_fallback"` trong JSON. |
