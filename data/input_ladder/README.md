# Bộ test input theo bậc khó (R1–R7, U3–U4)

Bộ này dùng để đo xem một hệ thống, của mình hay của LocalAI, đọc và hiểu được tới bậc nào. Tiêu chuẩn chấm ở `docs/tieu_chuan_input.md`.

- **Cách tạo:** `.venv/bin/python -m bench.make_input_ladder data/input_ladder`. Chạy lại ra đúng bộ như cũ (seed cố định).
- **Nguồn:** chỉ dùng dữ liệu dev (sales, hr, kintai_ja, usedpc_en). Không có file nào từ holdout, không dùng `data/_answer_key/`.
- **Dữ liệu là giả**, phục vụ PoC.
- **Từng file:** `manifest.json` ghi file thuộc bậc nào, mục đích gì, được tạo ra sao, cần kiểm điều gì, và đáp án nằm ở đâu.

## Đáp án lấy từ đâu

| Loại file | Đáp án |
|---|---|
| PDF, scan, ảnh tạo ra từ Excel | Mọi ô có chữ: sheet, địa chỉ ô, chữ hiển thị (`expected/*.cells.json`). Lấy từ giá trị đã lưu trong Excel nên chính xác |
| File gốc copy sang (txt, eml, docx, PDF có chữ) | Chữ lấy từ chính lớp chữ của file (`*.ref.txt`, `r2_05_guide.json`): pdftotext, XML docx, thân email đã giải mã |
| CSV, JSON | Các dòng dữ liệu (`r1_*.json`) |
| Ảnh sơ đồ, nhãn thiết bị, mặt bằng | Các giá trị viết tay khi tạo ảnh (`r7_*.json`) |
| Hiểu yêu cầu (U3) | `u3_requests.json`: mỗi trường kèm câu gốc có trong file. Trường không có trong thư thì phải trả về "thiếu" |
| Nối giữa các file (U4) | `u4_links.json` |

## Danh sách theo bậc

| Bậc | File | Mục đích kiểm |
|---|---|---|
| **R1** CSV, JSON, DB | `r1_01` CSV UTF-8 có BOM · `r1_02` CSV cp932 có ①㈱髙ｶﾞ · `r1_03` CSV khó: dấu phẩy và xuống dòng trong ô, số 0 đầu, ¥ và ～ trong giá, dòng trống, mã trùng, giá trống · `r1_04` JSON lồng nhau · `r1_05` JSON bị cắt (phải từ chối) · `r1_06` SQLite: sản phẩm + giá theo ngày hiệu lực | Đoán mã hóa, giữ kiểu dữ liệu, báo lỗi theo dòng/ô, tra giá theo ngày |
| **R2** File có sẵn chữ | `r2_01` email dạng txt · `r2_02` cùng email, mã Shift-JIS + CRLF · `r2_03` eml trả lời có trích thư cũ · `r2_04` eml ISO-2022-JP · `r2_05` docx hướng dẫn (11 bảng) · `r2_06` pptx (bảng + ghi chú người thuyết trình) · `r2_07` html có menu/script/footer · `r2_08` md · `r2_09` email tiếng Anh viết tự do | 0 ký tự mất, bảng giữ hàng/cột, header email thành trường |
| **R3** Excel phức tạp | `r3_01`/`r3_02` bảng giá v3.2/v3.1 (7 sheet, 2 bản) · `r3_03` báo giá (184 ô gộp, công thức, tổng/giảm/thuế) · `r3_04` báo giá tiếng Anh + sheet giá chép + bản cũ · `r3_05` danh mục tồn kho, giá tra từ sheet khác, có 1 mã thiếu bị IFERROR giấu | Bảng, vai trò cột, công thức, quan hệ |
| **R4** PDF có chữ | `r4_01` quy định: mục lục, header/footer, bảng có kẻ · `r4_02` báo giá không kẻ bảng, có dấu 印 đỏ · `r4_03` bảng giá có kẻ, header 2 tầng, dòng nhóm ■ · `r4_04` trang 2 cột | So với lớp chữ, bảng không kẻ, thứ tự đọc |
| **R5** Scan / FAX | `r5_01` FAX đơn hàng (gốc, chưa có đáp án) · `r5_02` scan đơn nghỉ phép (không được coi là trùng với r5_01) · `r5_03` báo giá scan 300 dpi, nghiêng 0,7° · `r5_04` **TIFF FAX 2 trang**: trang 1 báo giá, trang 2 bảng giá · `r5_05` báo giá tiếng Anh scan 200 dpi | OCR, đọc đủ mọi trang, kiểm chéo phép tính |
| **R6** Ảnh chụp / screenshot | `r6_01` ảnh điện thoại: phối cảnh, ánh sáng lệch, mờ, JPEG · `r6_02` screenshot trình duyệt có ghi chú đỏ vẽ đè · `r6_03` trang xoay 90° · `r6_04` ảnh quá nhỏ (phải từ chối hoặc gắn cờ) | Bỏ phần thừa, giữ dấu 印, mọi giá trị "cần xác nhận" |
| **R7** Ảnh không phải văn bản | `r7_01` sơ đồ kết nối 2 địa điểm · `r7_02` ảnh nhãn thiết bị · `r7_03` mặt bằng có 3 cửa (2 cửa một cánh, 1 cửa hai cánh) và 2 camera | Trích mã thiết bị, số lượng, loại cửa |

**U3** (hiểu yêu cầu) dùng `r2_01`, `r2_03`, `r2_04`, `r2_09`. **U4** (nối giữa các file) xem `expected/u4_links.json`.

## Cách chấm (theo `docs/tieu_chuan_input.md`)

- **Chữ:** CER (tỉ lệ lệch ký tự) sau khi chuẩn hóa NFKC và bỏ khoảng trắng, so với `*.ref.txt`.
- **Ô:** mỗi ô trong `*.cells.json` phải có mặt đúng một lần, đúng hàng/cột. Ô tiền và số lượng phải đúng tuyệt đối, hoặc bị gắn cờ.
- **Trường (U3):** precision, recall và F1 theo từng trường. Câu gốc phải có thật trong file. Trường thiếu phải là "thiếu", không được tự điền.

## Bộ này chưa có

- Chữ viết tay.
- Chữ dọc tiếng Nhật.
- PDF có lớp chữ hỏng (`(cid:…)`).
- Ảnh chụp thiết bị thật.
- File Office cũ (.doc, .ppt, .xls) và email Outlook .msg.
- File có mật khẩu.

Khi cần thì bổ sung bằng cách sửa `bench/make_input_ladder.py`, không sửa tay từng file.
