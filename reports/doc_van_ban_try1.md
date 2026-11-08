# Đọc file văn bản (không phải Excel), lần 1

- Plan: `docs/ke_hoach_doc_van_ban.md`.
- Code:
  - `ingest/textdoc.py`, `ingest/email_reader.py`, `ingest/docx_reader.py`, `ingest/pdf_reader.py`, `ingest/version.py`
  - Runner: `bench/read_text_docs.py`
- Kết quả: `out/textdoc/` (JSON + md cho mỗi file, `_version_hints.json`).
- Thư viện mới cài vào `.venv`: pdfplumber 0.11.10 (MIT), python-docx 1.2.0 (MIT). Không dùng LLM, không dùng GPU.
- Cách chạy:
  1. Chạy 1 lần trên toàn bộ file không phải Excel trong data/raw.
  2. Sửa 3 lỗi tìm thấy.
  3. Kiểm lại chỉ trên các file bị ảnh hưởng (就業規則 2026, 細則 2025, 通知).
- Đối chiếu: so chữ đọc ra với lớp chữ gốc (`pdftotext`, XML của docx). Không đọc `data/_answer_key/`.

## Kết quả

| Tiêu chí | Kết quả |
|---|---|
| Không mất chữ: PDF (3 file) | 0 ký tự mất. Có 119 ký tự lặp lại cạnh 1 bảng bị nhận thiếu cột (bảng đã được đánh dấu `partial_table`) |
| Không mất chữ: docx (3 file) | 0 ký tự mất, 0 thừa |
| Bảng giữ hàng/cột, đúng vị trí | docx: 11/11 bảng. PDF: 9 bảng ở 別表 và 改定履歴, 1 bảng thiếu cột đã có cờ |
| Mục (第N章, 第N条, 1., 5.1) | Nhận theo số mục và theo kiểu Heading. Mục lục tách riêng thành `toc` |
| Header/footer PDF | 22 dòng mỗi file, được giữ lại. Header chứa 「就業規則（2026年4月1日改定）」 |
| Email `.eml` (4 file) | Đủ message-id, in-reply-to, from/to/cc, ngày có múi giờ, tiêu đề (cả thư không có tiêu đề) |
| Email `.txt` (1 file) | Đọc được header kiểu Outlook tiếng Nhật; ngày không có múi giờ nên giữ nguyên giờ ghi trong thư |
| Tách thư cũ được trích lại | 大和精工: tách đúng, đọc được From/Sent/To/Subject của thư cũ |
| Tách chữ ký | 4/5 thư (gồm 「iPhoneから送信」). Thư 大和精工 chỉ ký 「山口」, không có đường kẻ nên không tách |
| Scan/FAX | 2/2 được đánh dấu `needs_ocr` |
| Gom version | Đúng 3 nhóm: 就業規則 H31→2026, 細則 第1版→第3版, 価格表 v3.1→v3.2. **Hai file scan không bị gom chung** (LocalAI cho 100) |

## Lỗi tìm thấy khi chạy và đã sửa

| Lỗi | Sửa |
|---|---|
| Bảng PDF nhận thiếu cột đầu và cột cuối, nên dòng chữ ở đó bị coi là đã nằm trong bảng và mất 32 ký tự | Chỉ coi một dòng là thuộc bảng khi cả dòng nằm trong khung bảng. Dòng chìa ra ngoài thì giữ lại thành chữ và đánh dấu bảng là `partial_table` |
| Các khoản 「一 正社員 … 二 契約社員 …」 bị dính thành một đoạn | Thêm số kiểu kanji vào dấu hiệu bắt đầu khoản |
| 細則 2025 ra 第2版 (lấy số bản đầu tiên trong dòng lịch sử) | Lấy số bản lớn nhất |
| Số văn bản 「人総発第2026-07号」 bị đọc thành ngày 2026-07 | Bỏ qua chuỗi đứng sau 「第」 hoặc trước 「号」 |

## Còn lại (chưa sửa)

- Tiêu đề chữ giãn 「就 業 規 則」 vẫn có khoảng trắng.
- Số báo giá 「MS-2026-0915-01」 bị đọc thành ngày 2026-09. Không ảnh hưởng nhóm, nhưng là gợi ý sai.
- Chữ ký không có đường kẻ thì không tách.
- Scan/FAX: chưa có OCR (để bước sau, cần GPU).
- Chưa đẩy vào phần chia đoạn của LocalAI. Mới có markdown và JSON theo hợp đồng.
