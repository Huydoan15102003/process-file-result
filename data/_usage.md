# Sổ theo dõi dữ liệu: dev / holdout (docs/quy_trinh_chong_overfit.md)

| Bộ | Vai | Đã dùng cho | Commit khi đo | Ghi chú |
|---|---|---|---|---|
| `kintai_ja` (công ty 1: SaaS chấm công; 4 xlsx, 3 request) | dev | M1, M2, M3 (2026-11-03); request_03 ở 5b/5c | – | Mọi số trên bộ này là số dev |
| `sales` (công ty 2: thiết bị an ninh / tổng đài; 6 xlsx, email) | **burned** (holdout 1 đã chạy) | parser (bước 3); M1–M3 holdout 1 (2026-11-03) | code `7c03880`, rubric `9c40a0e` | Xlsx giờ là dev. Email 北斗物流 vẫn mù cho M4 |
| `realestate_ja` (công ty 4: môi giới bất động sản; 5 xlsx, 2 email; agent mù tạo 2026-11-03) | **burned** (holdout 2 đã chạy) | M1–M3 holdout 2 (2026-11-03) | code `ba1152c`, rubric `962f40c` | Xlsx giờ là dev. 2 email vẫn mù cho M4 |
| `hr` (5 xlsx, không phải sale) | holdout 2 (tái dùng sang domain khác) | parser (out/ir) | – | |
| `usedpc_en` (công ty 3: PC cũ; 8 xlsx) | **burned** (người dùng chạy qua giao diện 2026-11-03: M1–M3 và M4 cho request_01, request_02) | parser, 5, 5b; M1–M3; dev cho quan hệ giữa các bảng (2026-11-03) | – | Tiếng Anh. Từ giờ là dữ liệu dev |
| `wholesale_ja` (công ty 5: bán buôn thực phẩm; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | holdout | – | – | Chưa ai trong nhóm phát triển mở |
| `license_ja` (công ty 6: bán license phần mềm; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | **burned cho M1–M3** (người dùng chạy qua giao diện 2026-11-03, as_of 2026-11-03) | M1–M3 (run `ui_20261103_145303`) | code `d3985ab`, rubric `df44dec` | Xlsx giờ là dev sau khi chấm. **3 email đã chạy M4** (holdout, code `0455bb2`, runs `ui_20261103_150847`, `_2`, `_3`) |
| `renovation_ja` (công ty 7: thi công nội thất; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | holdout | – | – | Chưa mở. Công thức trong báo giá cũ không có giá trị lưu (giới hạn của openpyxl) |
| `rental_ja` (công ty 8: cho thuê thiết bị sự kiện; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | holdout | – | – | Chưa mở |
| `itservices_en` (công ty 9: dịch vụ IT, tiếng Anh, USD; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | holdout | – | – | Chưa mở |
| `parts_ja` (công ty 10: gia công kim loại theo đơn; 6 xlsx, 3 email; Haiku mù tạo 2026-11-03) | holdout | – | – | Chưa mở |
| `input_ladder` (bộ test input theo bậc R1–R7, U3–U4; sinh bằng `bench/make_input_ladder.py` 2026-11-04) | dev | đo giới hạn LocalAI và bộ đọc của mình | – | Chỉ tạo từ dữ liệu dev (sales, hr, kintai_ja, usedpc_en). Đáp án ở `data/input_ladder/expected/`; mọi số đo trên bộ này là số dev |
| Bộ PDF test 23 file (`~/Downloads/data_test_doc_file/02_PDF`, gồm `data/input_ladder/pdf_hard`) | dev | So LocalAI OCR + LLM với Qwen VLM (2026-11-05); kết quả `out/vlm_test`, `out/localai_test` | – | Đã soi từng file và từng lỗi; số trên bộ này là số dev |
| `estimate10` (10 PDF báo giá viễn thông thật, file của anh Tuấn, xuất từ Excel; `~/Downloads/estimate10_src`) | dev | So Qwen đọc ảnh, OCR + LLM, lớp chữ + LLM (2026-11-05); kết quả `out/est10` | – | Dữ liệu thật. Đã soi lỗi (gộp / trộn phí tháng và phí ban đầu); số trên bộ này là số dev |

Bộ do Haiku tạo: agent chỉ được đọc file nó tạo, không nhìn code hay dữ liệu khác. Mọi file openpyxl ghi đều không lưu kết quả công thức (Excel thật thì có).
