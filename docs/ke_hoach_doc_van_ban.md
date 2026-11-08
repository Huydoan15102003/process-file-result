# Kế hoạch cải thiện: đọc file văn bản (không phải Excel)

Ngày: 2026-10-29. Dựa trên việc đọc code LocalAI và `reports/localai_similar_check.md`. Excel nghiên cứu riêng sau.

## Vấn đề của LocalAI cần sửa

| # | Vấn đề | Sửa thế nào |
|---|---|---|
| 1 | Mọi file đều bị chụp thành ảnh rồi OCR, kể cả PDF có chữ, docx, txt | Đọc theo loại file. Chỉ file không có chữ mới đánh dấu `needs_ocr` |
| 2 | Không đọc được `.eml` | Dùng thư viện chuẩn `email` của Python (đọc được ISO-2022-JP, base64, tiêu đề mã hóa) |
| 3 | Email chỉ còn chữ thường | Người gửi, người nhận, ngày, tiêu đề, message-id, in-reply-to thành trường riêng. Tách phần thư cũ được trích lại và phần chữ ký |
| 4 | OCR bỏ header/footer | Không bỏ. Dòng lặp lại ở mọi trang được đánh dấu `page_furniture` và vẫn giữ, vì header thường chứa tên bản và ngày (ví dụ 就業規則) |
| 5 | Bảng bị làm phẳng thành chữ | Bảng giữ dạng hàng và cột |
| 6 | Nguồn gốc chỉ tới trang | PDF: trang + bbox của từng dòng. docx: số đoạn, số bảng/hàng/cột. Email: message-id + số dòng |
| 7 | Không có version; kiểm trùng sai với file scan | Đọc tên bản và ngày (第N版, vN.N, 制定/改定, H31/R8) từ tên file và phần đầu văn bản. Gom các file cùng "họ" để hỏi người dùng có phải bản mới không. Không so nội dung khi file không có chữ |

## Cách làm

Mọi loại file ra cùng một dạng `TextDoc` (`ingest/textdoc.py`):
- Gồm các khối: tiêu đề, đoạn, mục, bảng, trích dẫn, chữ ký, trường header, `page_furniture`.
- Mỗi khối có nguồn gốc riêng.
- Có hàm xuất markdown để đưa vào phần chia đoạn của LocalAI.

| Bước | File code | Thư viện (license) |
|---|---|---|
| 1 | `ingest/textdoc.py`: dạng chung + nhận dạng mục theo số (第N章, 第N条, 1., 1.1, （1）) | chuẩn |
| 2 | `ingest/email_reader.py`: `.eml` và email dán ra `.txt` (差出人/送信日時/宛先/件名, From/Sent/To/Subject) | `email` chuẩn |
| 3 | `ingest/docx_reader.py`: giữ thứ tự đoạn và bảng, kiểu Heading, header/footer | python-docx (MIT) |
| 4 | `ingest/pdf_reader.py`: dòng chữ + bbox, header/footer lặp, bảng | pdfplumber (MIT) |
| 5 | `ingest/version.py`: tên bản, ngày, họ văn bản; gom nhóm | chuẩn |

Quy tắc chung, không có luật riêng cho từng file. Không dùng LLM, không dùng GPU.

## Test

- Chạy **1 lần** trên toàn bộ file không phải Excel trong data/raw: 5 email, 3 docx, 3 PDF có chữ, 2 scan.
- Tôi tự đối chiếu kết quả với file gốc (không đọc `data/_answer_key/`).
- Kết quả ghi vào `reports/doc_van_ban_try1.md`.

**Đạt khi:**
- Email: đủ các trường header, tách đúng thư cũ được trích lại và chữ ký.
- docx: bảng nằm đúng vị trí trong văn bản, nhận đúng các mục.
- PDF: chữ khớp lớp chữ của file, nhận ra header/footer, mỗi dòng có bbox.
- 2 file scan được đánh dấu `needs_ocr` và **không** bị gom vào cùng nhóm với nhau.
- Hai bản 就業規則, hai bản 細則 và hai bản 価格表 được gom đúng nhóm, có ngày hoặc tên bản.
