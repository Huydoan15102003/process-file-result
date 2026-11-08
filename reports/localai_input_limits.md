# Giới hạn đọc input của LocalAI, đo trên bộ test (2026-11-04)

## Cách chạy

- Chạy đúng code đọc file của LocalAI (`~/LocalAI`, chỉ đọc, không sửa) trong container `aab-localai-harness`. Container này dựng giống Dockerfile của LocalAI: python 3.12, LibreOffice, poppler-utils, fonts-noto-cjk.
- Model OCR là HunyuanOCR chạy bằng vLLM 0.32 trên RTX 4060 Ti, cấu hình như LocalAI (`--max-model-len 6144 --max-num-seqs 1`). Riêng `--enforce-eager` phải thêm vào, vì không có nó thì bản vLLM 0.32 không chụp được CUDA graph.
- Không ghi gì vào DB hay Milvus. Các thành phần cần LLM (mục lục, tóm tắt, RAG) chưa chạy, vì máy Vast chạy Gemma không kết nối được.

**Script và kết quả:**
- Chạy thử: `bench/localai_probe.py`. Chấm điểm: `bench/score_localai.py`. Kết quả ở `out/localai_test/` (`probe.json`, `score.json`, chữ đọc ra trong `upload/` và `chat/`).
- Bộ test Word: `bench/make_docx_cases.py` → `data/input_ladder/docx/`. Chấm điểm: `bench/score_docx.py`.

**Thang mức đạt** (chi tiết ở `docs/tieu_chuan_input.md`):
- 0: không nhận.
- 1: nhận nhưng không tin được.
- 2: đọc đủ chữ.
- 3: giữ được cấu trúc.
- 4: trích được dữ liệu nghiệp vụ.
- 5: tự kiểm và báo chỗ nghi ngờ.

## Kết quả theo bậc

| Bậc | File | Upload tài liệu | Đính kèm chat | Mức |
|---|---|---|---|---|
| R1 | CSV, JSON, SQLite | Từ chối ("File content type does not support") | Không hỗ trợ | 0 |
| R2 | Email dạng .txt | **Từ chối**: libmagic nhận ra là `message/rfc822`, không khớp `text/plain` | Đọc được, lệch 3% | 0 / 2 |
| R2 | Email .txt mã Shift-JIS | Từ chối | Ra chữ rác (giải mã UTF-8 kiểu `errors="replace"`) | 1 |
| R2 | .eml, .html | Từ chối / Reader báo "Unsupported" | Không hỗ trợ | 0 |
| R2 | docx thật (hướng dẫn) | 49/50 đoạn đúng, 99% ô bảng. Chữ 「顔認証」 bị OCR thành 「**颜**認証」 (chữ Trung giản thể) | Như cột bên | 2 |
| R2 | pptx | Mất ghi chú người thuyết trình | Như cột bên | 2 |
| R3 | xlsx | Upload từ chối. Reader cắt thành 22 trang ảnh (bảng giá) | Không hỗ trợ | 0 |
| R4 | PDF dùng font không nhúng (quy định 12 trang) | **Trang trắng, OCR bịa nội dung** | Như cột bên | **1** |
| R4 | PDF báo giá không kẻ bảng | 93% ô, tiền 100%, dòng bảng 100% | 96% ô, **dòng bảng 0%** | 2–3 |
| R4 | PDF bảng giá có kẻ | 94% ô, dòng bảng 89% | Như cột bên | 2 |
| R4 | PDF 2 cột | Lệch 0,4% | Lệch 0,5% | 2 |
| R5 | Scan báo giá | 96% ô, tiền 100%, dòng bảng 0% | Như cột bên | 2 |
| R5 | TIFF FAX 2 trang | **Chỉ đọc trang 1**: trang 2 còn 34% ô | Đọc đủ 2 trang (97%) | 1 / 2 |
| R5 | FAX thật (やまびこ建設) | – | Đọc được cả ghi chú viết tay 「※HDDは2台で！」. Mất ô tổng 928,000. 「CM-B400」 ra 「CMB400」 | 2 |
| R6 | Ảnh chụp điện thoại | – | 76% ô, **tiền chỉ đúng 57%** | 1 |
| R6 | Screenshot có ghi chú đỏ vẽ đè; trang xoay 90° | – | Dòng bảng 100%. Lẫn tiêu đề trang web vào nội dung | 3 |
| R6 | Ảnh quá nhỏ (rộng 600 px) | – | Vẫn đọc, không cảnh báo | 2 (không có mức 5) |
| R7 | Nhãn thiết bị | – | 100% | 2 |
| R7 | Sơ đồ, mặt bằng | – | Đọc được chữ, gán sai quan hệ. Mất ghi chú 「天井高 2.7m」 | 1–2 |

**Kiểm trùng file** (`/check-files`):

| Cặp file | Điểm | Vì sao sai |
|---|---|---|
| Hai file scan khác nhau | **100** | Không có chữ, hai chuỗi rỗng coi là giống nhau |
| Hai file Excel bất kỳ | **100** | `extract_text` không đọc xlsx, ra 0 ký tự |
| Cùng một báo giá: bản PDF và bản scan | 0 | Bản scan ra 0 ký tự |
| Cùng một email: UTF-8 và Shift-JIS | 25,6 | Bản Shift-JIS giải mã sai |

## Word: 13 tính năng (`data/input_ladder/docx`)

| File | Bộ đọc của mình (cũ) | Bộ đọc của mình (mới) | LocalAI (đính kèm chat) |
|---|---|---|---|
| d02 đánh số tự động | Mất số 1. 2. | ✅ | ✅ |
| d03 ô gộp, bảng lồng trong ô | Mất bảng lồng | ✅ | ✅ |
| d04 header trang đầu / header section 2 | Mất 「社外秘」 | ✅ | Mất header section 2 |
| d05 chú thích cuối trang, chú thích cuối tài liệu, comment | Mất cả 3 | ✅ | **Mất comment** |
| d06 sửa có theo dõi (track changes) | Mất cả phần xóa lẫn phần chèn | ✅ (phần xóa tách riêng) | **Giá cũ 268,000 lẫn vào như chữ thường** |
| d07 text box | Mất | ✅ | ✅ |
| d08 ô điền (form), checkbox, dropdown | Mất cả | ✅ | **Mất ☒/☐** (không biết ô nào được chọn) |
| d09 chữ ẩn, chữ gạch ngang | Lẫn vào như chữ thường | ✅ (tách riêng) | Giá gạch ngang lẫn vào; chữ ẩn mất |
| d10 field ngày, ký hiệu ✓ | Mất | ✅ (giữ giá trị đã lưu) | **Ngày bị đổi thành ngày hôm nay** (LibreOffice tính lại field DATE); mất ✓ |
| d11 chữ thay thế của ảnh | Mất | ✅ | Mất |
| d12 furigana, công thức toán | Mất cả | ✅ | Mất công thức |
| d13 tài liệu 120 trang | ✅ | ✅ | **Từ chối** (giới hạn 50 trang) |

**Kiểm "không mất chữ":** đếm mọi đoạn chữ trong XML của file Word, gồm thân văn bản, header, footer, chú thích, comment, text box và công thức.
- Bộ đọc mới: 1.990/1.990 đoạn trên 13 file test, và 0 đoạn bị bỏ sót trên 3 file Word thật.
- So với bộ đọc cũ, kết quả trên 3 file Word thật giống hệt từng khối chữ.

## Sự cố trong lúc đo

`bench/read_text_docs.py` chạy trên toàn bộ `data/raw`, nên đã đọc cả file txt của 5 công ty holdout. Đầu ra ghi vào `out/textdoc`; không ai xem nội dung, chỉ in ra tên 2 file xlsx.
- Đã xóa 30 file đầu ra và 45 dòng gợi ý phiên bản của các file holdout.
- Script giờ tự bỏ qua các bộ dữ liệu ghi `holdout` trong `data/_usage.md`.

## 6 PDF báo giá thật xuất từ Excel (zip ngày 2026-11-04)

Cách chấm: so với chính lớp chữ của PDF (`pdftotext`), vì lớp chữ là thứ PDF thật sự ghi. Script: `bench/compare_pdf_layer.py`. Kết quả ở `out/localai_test/est/`.

| File | LocalAI (OCR): số đúng / dòng giữ | Bộ đọc của mình: số đúng / dòng giữ | Ghi chú |
|---|---|---|---|
| Basic (= 52.pdf) | 38/38 · 9/10 | **27/38 · 5/10** | LocalAI bịa 「オーナー様」. Bộ của mình mất ô ở bảng tô màu |
| construction_estimate_discount_available | 36/36 · 6/8 | 36/36 · 8/8 | Giảm giá ghi ở cột 備考 (「値引き5万円」) |
| construction_estimate_with_cost_calculation | **41/42** · 11/11 | 42/42 · 11/11 | LocalAI **mất 見積金額 ¥4,235,000** |
| estimate-of-construction | 75/76 · 15/16 | 76/76 · 16/16 | Ô 摘要 bị cắt khi in: lớp chữ còn đủ 「搬入経路・床面養生」, OCR chỉ thấy 「搬入経路・床面養」 |
| estimate_details_of_statutory_welfare_expenses | 42/42 · 13/13 | 42/42 · 12/13 | Ô gộp ¥73,075 |
| estimate_template1_1 | 47/48 · **6/14** | 48/48 · 14/14 | Bảng chỉ có gạch ngang: OCR tách mỗi ô ra một dòng |

**LLM (Gemma 4 31B) trích chi tiết trên chữ LocalAI OCR ra, theo đúng cách chat của LocalAI:**
- Cả 6 file: các dòng chi tiết đúng, số lượng × đơn giá = thành tiền, tổng, giảm giá và thuế đúng. Không có số nào ngoài file.
- Với file phí phúc lợi, LLM hiểu được ô gộp và trả về dòng 「法定福利費 73,075」.
- Với file bị OCR mất 見積金額, LLM tự cộng ra 4,235,000. Kết quả đúng, nhưng là con số **suy ra, không có nguồn**.
- Mới chạy 1 lần cho mỗi file, chưa kiểm độ ổn định giữa các lần chạy.

## 12 PDF khó (`data/input_ladder/pdf_hard`, tạo bằng `bench/make_hard_pdfs.py`)

Đáp án là lớp chữ của 6 PDF gốc, trừ h09 và h12 có đáp án viết tay. Chấm bằng `bench/score_hard_pdfs.py --llm`, kết quả ở `out/localai_test/hard/score.json`.

| File | LocalAI OCR: số / dòng | Bộ đọc của mình | LocalAI + LLM (Gemma) |
|---|---|---|---|
| h01 scan nghiêng 1,2° | 75/76 · 15/16 | cần OCR | ✅ 8 dòng, tổng đúng |
| h02 FAX đen trắng | **27/36** · 5/8 | cần OCR | Tổng 4,730,000 đúng, **mất tạm tính và thuế** |
| h03 ảnh chụp đưa vào PDF | 42/42 · 13/13 | cần OCR | ✅ (hiểu cả ô gộp 73,075) |
| h04 scan 100 dpi | 42/42 · 11/11 | cần OCR | ✅ |
| h05 trang xoay 90° | **36/48** · 5/14 | 48/48 · **4/14** (thứ tự dòng loạn) | ✅ 8 dòng, tổng đúng |
| h06 3 trang (chữ / scan / chữ) | 115/120 · 28/32 | 88/120 (trang scan không đọc) | **0 dòng**: 3 báo giá trong 1 file, LLM không tách được |
| h07 lớp chữ sai | **76/76** (ảnh đúng) | **lấy số sai** 1,806,950 / 1,987,645 / 258,600 | ✅ tổng đúng 1,769,845 |
| h08 watermark + con dấu | **58/76** · 10/16; con dấu 「承認」 lẫn vào | 76/76; chữ watermark lẫn vào | ✅ |
| h09 chữ dọc, số viết bằng kanji | 0/6 số (là số kanji) | 0/6 | ✅ chuyển được 金百六十万八千九百五十円 thành 1608950 |
| h10 có mật khẩu | Upload báo **"Corrupted document file."** (sai lý do); chat lỗi | lỗi `PdfminerException` không kèm thông báo | – |
| h11 font không nhúng (12 trang) | **4/600 · bịa nội dung** | **591/600 · 123/123** | – |
| h12 FAX thật, có chữ viết tay | 15/16 (**mất tổng 928,000**) | cần OCR | 5 dòng, cộng ra 928,000 |
