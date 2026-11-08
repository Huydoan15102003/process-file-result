# Thống kê các lỗi nhỏ đã gặp (đến 2026-10-29)

## A. Trong code LocalAI (đọc code, một phần đã chạy thử)

| # | Lỗi | Chỗ | Đã kiểm bằng chạy? |
|---|---|---|---|
| A1 | Mọi file (PDF có chữ, docx, txt) đều bị chụp thành ảnh rồi OCR | `embedding/ai/parsers.py:243-273` | Đọc code |
| A2 | Prompt OCR bảo bỏ header/footer, mà header là nơi ghi tên bản và ngày | `utils_HunyanOCR.py:351-360` | Đọc code |
| A3 | Bảng OCR (HTML) bị làm phẳng thành chữ | `utils_HunyanOCR.py:232-258` | Đọc code |
| A4 | Nguồn gốc chỉ tới trang, không có bbox | `controllers.py:417-439` | Đọc code |
| A5 | Không nhận `.eml` | `parsers.py:22-23`, `file_validate.py` | Đọc code |
| A6 | Kiểm trùng: 2 file không có chữ (scan) bị báo giống 100% | `embedding/main.py:230-256` | **Đã chạy**: 休暇届 vs FAX = 100 |
| A7 | Kiểm trùng dùng TF-IDF `stop_words="english"`, không hợp tiếng Nhật | `embedding/main.py:237` | Đã chạy |
| A8 | Kiểm trùng không nhận ra bản viết lại (細則 H31 vs 2025 = 12,4) | như trên | **Đã chạy** |
| A9 | Khi kiểm trùng, bảng docx bị dồn xuống cuối, mất vị trí | `embedding/main.py:126-145` | Đọc code |
| A10 | Lỗi đọc PDF từng trang bị nuốt (`except: pass`), lỗi file trả về chuỗi rỗng | `embedding/main.py:108-115, 212-219` | Đọc code |
| A11 | Đổi chữ thường ngay trên giá trị lưu | `normalize_data.py:33,40` | Đọc code |
| A12 | Lỗi parse biến thành NULL mà không báo | `normalize_data.py:131-134` | Đọc code |
| A13 | CSV: đoán mã hóa trước, rồi mới thử `cp932` với `errors="replace"` → sai thì ra ký tự lỗi mà không báo | `uc_preview_data.py`, `file_validate.py:484-489` | Đọc code |
| A14 | Excel: chỉ 1 sheet, cấm ô gộp, header phải ở dòng 1, mất công thức; preview đọc `wb.active` | `file_validate.py:519-531` | Đọc code (Excel để sau) |
| A15 | Kiểm dữ liệu: dùng float, `except: pass`, regex sai thì bỏ qua, lỗi theo số dòng chứ không theo ô | `rule_verifier.py` | Đọc code |
| A16 | Re-embed xóa bản cũ, không có version | dispatcher | Đọc code |
| A17 | PandasAI: license Enterprise ở `ee/`, chạy code sinh ra bằng `exec`, mỗi câu hỏi chỉ 1 dataset | `rag_sql/pandasai*` | Đọc code + LICENSE |

## B. Trong code của mình

| # | Lỗi | Trạng thái |
|---|---|---|
| B1 | G2: hỏi LLM tìm alias trên cả workbook → 8.000 token, JSON bị cắt, alias sai | Bỏ cách này; alias chỉ hỏi khi một chữ không khớp với master (`reports/g2_alias_try1.md`) |
| B2 | `disable_any_whitespace` không chặn được hết khoảng trắng trong lần gọi dài | **Chưa kiểm** nguyên nhân |
| B3 | Ví dụ G7 dùng mã FACE-001 (của task_require), không có trong bảng giá thật | Đã sửa thành FG-700 |
| B4 | Bảng PDF thiếu cột làm mất 32 ký tự | Đã sửa (`reports/doc_van_ban_try1.md`) |
| B5 | Các khoản 一/二/三 dính thành một đoạn | Đã sửa |
| B6 | Lấy nhầm số bản 第2版 thay vì 第3版 | Đã sửa |
| B7 | Số văn bản 第2026-07号 bị đọc thành ngày | Đã sửa |
| B8 | Số báo giá MS-2026-0915 bị đọc thành ngày | Chưa sửa (nhỏ) |
| B9 | Tiêu đề chữ giãn 「就 業 規 則」 | Chưa sửa |
| B10 | Chữ ký không có đường kẻ thì không tách | Chưa sửa |
| B11 | Parser Excel: 9 nhóm lỗi F1–F9 (`reports/step3_excel_parser_eval.md`) | Để lại, Excel nghiên cứu riêng |

## C. Môi trường và công cụ

| # | Lỗi | Xử lý |
|---|---|---|
| C1 | 3 subagent dừng giữa chừng vì hết hạn mức tuần (429) | Chạy tiếp sau khi có hạn mức |
| C2 | WebFetch không dùng được sau khi khởi động lại | Dùng agent `web-fetch` thay thế |
| C3 | `pip install` scikit-learn + grep trên cả repo LocalAI quá 2 phút | Chạy nền |
| C4 | LocalAI không chạy trên máy này; model weights nằm trên Google Drive | Chỉ đánh giá được bằng đọc code và chạy lại từng hàm riêng lẻ |
| C5 | Metadata file không dùng được: docx đều ghi tạo năm 2013 bởi python-docx, PDF ghi Title `(anonymous)` | Không dựa vào metadata để biết version |
