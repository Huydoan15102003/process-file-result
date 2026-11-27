# D3: tiêu chí đo công cụ đọc Excel phức tạp (viết trước khi chạy, 2026-11-20)

## Phạm vi
- 13 file `.xlsx` giả trong `data/excel_fake/d3_complex/` có đáp án đánh dấu `plan_days` chứa `D3` (935 ô gộp, 29 bảng khai báo, 27 vùng, 10 hình vẽ, 2 ảnh, 2 comment, 1 pivot). Đáp án ghi cùng lúc với file.
- 9 file Estimate thật không có đáp án, đã đo ở `reports/d3_excel_readers.md`; không chấm lại ở đây.
- Chỉ `.xlsx`.

## Công cụ
Chạy nguyên bản, không sửa: openpyxl, python-calamine (`skip_empty_area=False`), bản kết hợp calamine + openpyxl, ExStruct (light, libreoffice), docling, unstructured, markitdown, gridgulp, xldown, excel2md, ks-xlsx-parser, spreadsheet-intelligence (phần đọc hình vẽ).
Công cụ nào chỉ xuất chuỗi (Markdown / JSON) thì chấm trên chuỗi đó, không thêm bước xử lý.

## Chỉ số (đặt trước)
Chuẩn hoá khi so chữ: NFKC, bỏ mọi khoảng trắng, bỏ dấu phẩy ngăn nghìn; số so theo chữ số.

**A. Phủ chữ theo loại phần tử.** Với mỗi phần tử có chữ trong đáp án, chữ đó có trong đầu ra (toàn bộ văn bản của công cụ cho file đó) không. Báo riêng: (1) chữ trong ô; (2) chữ trong hình vẽ / text box; (3) chữ trong comment (kể cả threaded comment); (4) số / chữ trong ô nằm trong vùng ô gộp.

**B. Ô gộp.** Chỉ cho công cụ có đầu ra ô gộp có cấu trúc: số vùng gộp tìm thấy đúng / số vùng trong đáp án.

**C. Tách bảng.** Mỗi bảng trong `tables` của đáp án. "Đơn vị bảng" là thứ công cụ tự gọi là bảng (bảng Markdown, phần tử Table, vùng `table_candidates`, đảo dữ liệu...). Công cụ không có đơn vị bảng thì coi cả sheet là một đơn vị.
- **Tìm đủ:** có đơn vị chứa mọi tên cột của bảng và ≥ 90% giá trị các bản ghi của bảng.
- **Tách sạch:** tìm đủ, và đơn vị đó không chứa tên cột của bảng khác trong cùng sheet.
Báo: số bảng tìm đủ, số tách sạch, trên 29. Ngưỡng 90% đặt trước theo dung sai bỏ sót chữ ngắn do chuẩn hoá, không chỉnh theo kết quả.

**D. Thời gian** trung vị mỗi file, 1 lần chạy (công cụ tất định). Công cụ có LLM hay OCR: không có trong danh sách này.

## Báo
- Mọi số kèm mẫu số. Không bỏ file khó. Công cụ lỗi / không chạy được trên file nào thì ghi số file và lỗi.
- Dữ liệu là file giả tự tạo, chưa thử trên Excel thật ngoài 9 file Estimate đã đo ở báo cáo trước.
- Nguyên nhân của mọi chỗ sai được phân loại (không bỏ sót / ra sai nơi / gộp bảng / cắt vụn bảng), không chỉnh tiêu chí sau khi thấy kết quả.

## Sửa bộ chấm sau lần chạy thử đầu (trước khi có số chính thức, 2026-11-20)
Hai lỗi của bộ chấm, không phải của công cụ, thấy ở lần chạy thử đầu; sửa cho mọi công cụ như nhau:
1. Một phần tử có chữ được tính là tìm thấy nếu chữ **hiển thị hoặc giá trị** có trong đầu ra (lần đầu chỉ so chữ hiển thị như `¥18,500`, làm công cụ trả `18500` bị tính thiếu).
2. Phần tử hình vẽ / comment mà chữ **cũng nằm trong một ô** của cùng file thì loại khỏi chỉ số A(2) và A(3): công cụ chỉ đọc ô cũng "tìm thấy" nó, không chứng minh đọc được hình vẽ. Báo số phần tử còn lại.
3. Tiến trình con chạy công cụ mới phải thấy thư mục gói của nó (lần đầu bị cô lập nên cả 4 công cụ mới lỗi).
Chỉ số B, C không đổi.

4. (Sau lần chạy thứ hai.) openpyxl và bản kết hợp đọc comment qua API của openpyxl (`cell.comment`), nên chữ comment được thêm vào đầu ra của chúng; ExStruct tính cả hai chế độ (light, libreoffice) vì chỉ light có danh sách hình vẽ. Thêm chỉ số phụ: số hình vẽ có chữ mà danh sách hình vẽ riêng của ExStruct tìm thấy (kể cả chữ trùng với ô).

## Phụ lục 2: đọc XML hình vẽ (viết trước khi chạy, 2026-11-23)
- **Công cụ:** `bench/xlsx_drawing_text.py`, chỉ dùng thư viện chuẩn (zipfile, ElementTree). Duyệt `xl/drawings/*.xml`, lấy chữ `a:t` của mọi phần tử hình (`xdr:sp`) ở mọi mức lồng, kể cả trong nhóm hình (`xdr:grpSp`) và `mc:AlternateContent`. Không có OCR, LLM, GPU. Không thêm luật theo tên file hay nội dung.
- **Chỉ số:** cùng chỉ số A(2) của rubric: số hình / text box có chữ trong đáp án mà chữ (đã chuẩn hoá như phần trên) có trong đầu ra; báo cả hai mẫu số: (a) 2 hình sau khi loại chữ trùng ô, (b) toàn bộ hình có chữ (6, như chỉ số phụ của ExStruct). Mốc so: ExStruct 4/6 (b), 0/2 (a); calamine + openpyxl 0/2.
- **Chỉ số phụ:** số phần tử `xdr:pic` đếm được so với số ảnh khai báo trong đáp án; thời gian trung vị mỗi file.
- Chạy 1 lần. Dữ liệu dev (file giả tự tạo). Kết quả báo cả khi không hơn ExStruct.

## Phụ lục 3: tách bảng từ ảnh render (OCR), viết trước khi chạy (2026-11-23)
- **Cách làm:** 13 file → PDF bằng LibreOffice (in theo vùng in của file, nên phần ngoài vùng in không có trong ảnh) → pdftoppm 200 dpi → OvisOCR3 (cấu hình theo model card, nhiệt độ 0) từng trang. Mỗi trang là một lần gọi, chạy 1 lần.
- **Đơn vị bảng:** bảng HTML hoặc bảng Markdown trong đầu ra của model. Phần chữ ngoài bảng không tính là đơn vị. Không thêm bước xử lý.
- **Chấm:** đúng `score_tables` của `bench/eval_d3_complex.py` (tìm đủ / tách sạch trên 29 bảng, ngưỡng 90% đặt trước ở rubric chính). Mốc so: 10/29 sạch (docling, unstructured, ks-xlsx-parser), 7/29 (cả sheet là một bảng).
- **Báo thêm:** số bảng nằm ngoài vùng in (không thể có trong ảnh) và số trang bị cắt (finish ≠ stop). Không bỏ file khó. Số trên dữ liệu dev, 1 lần chạy.

## Phụ lục 4: LLM đề xuất ranh giới bảng từ JSON ô (viết trước khi chạy, 2026-11-23)
- **Model:** `openai/gpt-oss-20b` trên máy 10.0.0.44 cổng 8000 (tên model đã kiểm bằng `/v1/models` trước khi gửi), max-model-len 16384, nhiệt độ 0, 1 lần chạy mỗi file. Đây là model chung của LocalAI, không chỉnh.
- **Đầu vào:** mỗi sheet: danh sách ô có giá trị (địa chỉ, giá trị hiển thị) và danh sách vùng gộp. Không gửi tên bảng, đáp án, tên cột hay mô tả của file. Prompt viết chung (khái niệm "bảng", "tiêu đề", "ô tổng"), không có ví dụ lấy từ dữ liệu D3. Không cắt bớt đầu vào; file nào vượt ngân sách (ước ~11.000 token) thì ghi lỗi, không bỏ khỏi mẫu số.
- **Đầu ra:** JSON danh sách bảng, mỗi bảng một vùng ô chữ nhật (sheet, range). Không thêm bước tự sửa.
- **Chấm:** đơn vị bảng = chữ của các ô nằm trong từng vùng LLM trả, rồi `score_tables` (tìm đủ / sạch trên 29 bảng, ngưỡng 90%). Mốc: 10/29 sạch (text-based tốt nhất), 8/29 (OCR ảnh), 7/29 (cả sheet).
- **Phép kiểm tất định đo kèm, chỉ báo cờ, không sửa:** độ phủ (số ô có dữ liệu không thuộc vùng nào); chồng lấn (vùng giao nhau); vùng ngoài sheet. Báo số cờ so với số bảng sai thật, để biết cờ có bắt được lỗi không.
- 13 file giả (số dev), mỗi file 1 lần. Kết quả báo cả khi không hơn mốc.

## Phụ lục 5: thêm viền / màu nền / chữ đậm vào đầu vào của LLM (viết trước khi chạy, 2026-11-23)
- **Một thay đổi so với phụ lục 4:** mỗi ô có giá trị kèm nhãn hiển thị lấy từ openpyxl: `[bold]`, `[fill=RRGGBB]` khi màu nền khác mặc định, `[border=LRTB]` (chữ cái các cạnh có đường kẻ). Prompt thêm đúng một câu giải thích nhãn là gợi ý ranh giới, không thêm ví dụ hay luật. Model, nhiệt độ, ngân sách, cách chấm, phép kiểm độ phủ / chồng lấn: giữ nguyên phụ lục 4.
- **Mốc so:** phụ lục 4 (LLM không có nhãn: 9/29 sạch). Chênh vài bảng trên 1 lần chạy không đủ kết luận; báo cả khi kém hơn. Nếu không cải thiện thì bỏ.
- **Hạn chế đã biết:** file 方眼紙 nhiều vùng gộp có thể vượt ngân sách token; ghi lỗi, không bỏ khỏi mẫu số.
- Dữ liệu dev (13 file giả).

## Phụ lục 5: thêm 5 công cụ chạy local, nguyên bản (viết trước khi chạy, 2026-11-23)
- **Yêu cầu của người dùng:** chỉ thử công cụ, không thêm luật hay prompt của mình. MinerU bị loại.
- **Công cụ (tham số mặc định của chính công cụ, 1 lần chạy mỗi file):**
  1. `sheetwise` 2.8.0 (MIT): `SmartTableDetector().detect_tables(df)`, df đọc bằng python-calamine, `header=None`. Đơn vị bảng = chữ của các ô nằm trong `rows` × `cols` của từng vùng trả về (dùng chỉ số, không dùng chuỗi địa chỉ).
  2. `eparse` 0.9.2 (MIT): `get_df_from_file` với tham số mặc định của hàm. Đơn vị bảng = chữ của từng bảng con trả về.
  3. `docling` trên PDF render (khác bộ đọc xlsx đã đo): `DocumentConverter` mặc định, đơn vị bảng = bảng HTML xuất ra.
  4. `unstructured` `partition_pdf(strategy="hi_res")` trên PDF render: đơn vị bảng = phần tử Table.
  5. `img2table` 2.0.0 (MIT) trên ảnh 200 dpi của PDF render. img2table chỉ tìm khung bảng; chữ trong khung đọc bằng OvisOCR3 (cấu hình của `out/ocr_cand/run.py`, nhiệt độ 0) trên ảnh cắt theo khung. Đơn vị bảng = chữ OCR của từng khung.
- **PDF render:** dùng lại `out/d3_ocr/pdf` (LibreOffice, theo vùng in). Công cụ 3–5 nhìn không thấy phần ngoài vùng in; báo số bảng ngoài vùng in như ở phụ lục 3.
- **Chấm:** đúng `score_tables` (tìm đủ / tách sạch trên 29 bảng, ngưỡng 90%). Mốc: 10/29 sạch (docling xlsx, unstructured, ks-xlsx-parser), 8/29 (OCR ảnh), 7/29 (cả sheet).
- **Báo:** công cụ lỗi / không chạy được trên file nào thì ghi số file và lỗi, không bỏ khỏi mẫu số. Không chỉnh tham số sau khi thấy kết quả. Chênh 1–3 bảng trên 1 lần chạy không đủ kết luận. Dữ liệu dev (13 file giả).
- **Ghi chú đọc mã trước khi chạy (không dùng để chỉnh):** `SmartTableDetector` tạo địa chỉ bằng `chr(65 + cột)` nên sai từ cột AA trở đi; chỉ số `rows`/`cols` vẫn đúng nên chấm trên chỉ số.

### Kết quả phụ lục 5 (2026-11-23, 13 file giả, 29 bảng, 1 lần chạy, số dev)
Script: `bench/eval_d3_more_tools.py`, `bench/eval_d3_img2table.py`; kết quả từng file ở `out/d3_more/`.

| Công cụ | Tìm đủ | Tách sạch | Lỗi |
|---|---|---|---|
| sheetwise `SmartTableDetector` | 21/29 | 5/29 | 0 |
| eparse | 7/29 | 5/29 | 0 |
| docling trên PDF render | 16/29 | 6/29 | 0 |
| img2table + OvisOCR3 | 8/29 | 5/29 | 0 |
| unstructured hi_res trên PDF render | – | – | 13/13 file: không chạy được (thiếu `tesseract` của hệ thống, cần cài bằng quyền root) |
| Mốc: docling / unstructured / ks-xlsx-parser (xlsx) | – | 10/29 | |

- Không công cụ nào vượt mốc 10/29. "Tìm đủ" của sheetwise cao vì nó trả gần như một vùng cho cả sheet (1–3 vùng mỗi file), nên bảng nằm trong vùng đó nhưng không tách.
- Sửa bộ chạy (không phải công cụ) trong lúc chạy: đường dẫn calamine cho tiến trình con của sheetwise; docling in log ra stdout làm hỏng JSON ở 1 file (chạy lại cả 13 file); container Ovis đặt tên model `ovis` thay vì `m` nên lần đầu mọi lời gọi OCR báo 404 (kết quả 0/29 lần đó bỏ, dựng container `ovis-d3` đúng cấu hình rồi chạy lại).
- Lỗi do thiếu `tesseract` là giới hạn môi trường, không phải điểm của công cụ; chưa cài vì cần quyền hệ thống và là OCR khác OvisOCR3.

## Phụ lục 6: chữ có trong OCR của bản PDF? (viết trước khi chạy, 2026-11-23)
- **Câu hỏi của người dùng:** OCR trên bản PDF của file có lấy được nội dung sát hơn không. Dùng lại 25 trang OCR đã có của phụ lục 3 (`out/d3_ocr/pages`, OvisOCR3, 1 lần chạy), không chạy lại model.
- **Chỉ số:** cùng chỉ số A của rubric chính. Với mỗi phần tử có chữ trong đáp án (ô, ô trong vùng gộp, hình / text box mà chữ không trùng ô, ảnh nhúng), chữ (hiển thị hoặc giá trị, chuẩn hoá NFKC, bỏ khoảng trắng và dấu phẩy) có trong toàn bộ chữ OCR của file không. Chữ ảnh nhúng chấm hai cách: cả chuỗi đáp án, và phần sau dấu `:` đầu tiên (nhãn như "ロゴ:" không nằm trong ảnh).
- **Báo hai mẫu số:** (a) mọi phần tử; (b) chỉ phần tử nằm trong vùng in (file có vùng in); phần ngoài vùng in không thể có trong PDF. Comment không in ra PDF nên không tính.
- **Mốc so:** calamine + openpyxl: chữ trong ô 771/771, ô gộp 787/787 (lấy từ báo cáo D3).
- **Báo thêm:** chữ nào của ô số (chỉ chữ số) bị thiếu, để thấy OCR có đọc sai số không. Dữ liệu dev; 1 lần chạy; báo cả khi kém hơn.

## Phụ lục 7: thang chấm bảng v2 (viết trước khi chấm lại, 2026-11-23)
- **Lý do:** thử "đáp án hoàn hảo" (đơn vị = đúng chữ trong vùng `range` của từng bảng, qua openpyxl) trên `score_tables` v1 chỉ được 14/29 sạch, 19/29 tìm đủ. Nên v1 không dùng để so công cụ. Ba nguyên nhân, đều nằm ở thang chấm, không ở công cụ:
  1. Tên cột nhiều tầng trong đáp án ghép bằng "/" (`上期/4月`); trong file là hai ô riêng.
  2. Giá trị trong đáp án đã điền xuống ô gộp (hoặc dạng dict); trong file chỉ có chữ ở ô đầu.
  3. Tên cột của bảng khác bị tính là "lẫn" cả khi chữ đó cũng nằm trong chính bảng này (`単価`, `小計`, `合計`).
- **v2, đổi đúng ba chỗ đó, ngưỡng 90% giữ nguyên:**
  1. Tên cột "a/b/c" được tính là có khi từng phần a, b, c đều có trong đơn vị.
  2. Giá trị dùng để chấm = giá trị trong `records` mà chuẩn hoá xong có mặt trong chữ của chính vùng `range` bảng đó. Không còn giá trị nào thì bỏ điều kiện giá trị.
  3. Chữ "lẫn" = các phần tên cột của bảng khác cùng sheet mà không có trong chữ của vùng `range` bảng này.
- **Kiểm thang chấm trước khi tin:** (a) đáp án hoàn hảo phải 29/29 tìm đủ và 29/29 sạch; nếu chưa thì tìm nguyên nhân, không chấm lại công cụ; (b) đơn vị chỉ là bảng khác: 0 tìm đủ; (c) cả sheet gộp một: báo số.
- **Chấm lại:** mọi công cụ đã đo, từ đầu ra có thể dựng lại không cần model (đọc xlsx, ExStruct/docling/unstructured/markitdown đã lưu, sheetwise, eparse, docling PDF, OCR trang đã lưu, các vùng LLM đã lưu). Cái nào cần chạy lại model (img2table + Ovis) thì chạy lại 1 lần hoặc ghi "chưa chấm lại". Báo cả v1 lẫn v2, ghi rõ v2 đổi sau khi thấy v1 và số v1 không đáng tin. Dữ liệu dev, 1 lần chạy.

### Kết quả phụ lục 7 (2026-11-23, 13 file giả, 29 bảng, 1 lần chạy, số dev)
Script: `bench/eval_d3_rescore_v2.py` → `out/d3_rescore/result.json`. Kiểm thang chấm: đáp án hoàn hảo 29/29 tìm đủ và 29/29 sạch; đơn vị chỉ là bảng khác 0 tìm đủ; cả sheet gộp một: 29 tìm đủ, 9 sạch. Chấm v1 dựng lại khớp số cũ (docling 10, unstructured 10, ks-xlsx-parser 10, LLM 9, OCR 8, cả sheet 7), nên đơn vị dựng lại đúng.

| Công cụ | v1 tìm đủ / sạch | v2 tìm đủ / sạch |
|---|---|---|
| ks-xlsx-parser | 21 / 10 | 29 / 21 |
| LLM gpt-oss-20b (vùng) | 18 / 9 | 25 / 19 |
| docling (xlsx) | 21 / 10 | 27 / 19 |
| unstructured (xlsx) | 16 / 10 | 21 / 17 |
| xldown | 19 / 8 | 24 / 16 |
| OvisOCR3 trên PDF | 18 / 8 | 22 / 15 |
| docling trên PDF | 16 / 6 | 20 / 13 |
| ExStruct | 8 / 4 | 11 / 7 |
| gridgulp | 7 / 6 | 10 / 10 |
| excel2md | 21 / 7 | 27 / 9 |
| markitdown | 23 / 7 | 29 / 9 |
| sheetwise | 21 / 5 | 26 / 8 |
| eparse | 7 / 5 | 7 / 5 |
| Mốc: cả sheet một bảng | 23 / 7 | 29 / 9 |
| img2table + OvisOCR3 | 8 / 5 | chưa chấm lại (cần chạy lại Ovis) |

## Phụ lục 8: bộ ghép chạy cùng nhau (viết trước khi chạy, 2026-11-23)
- **Câu hỏi:** ghép các công cụ đã chọn thành một đầu ra cho mỗi file thì được gì, đo cả bộ chứ không đo từng công cụ.
- **Bộ ghép, dùng nguyên các công cụ đã chạy, không thêm luật:**
  1. Lớp thô: python-calamine (giá trị ô, `skip_empty_area=False`) + openpyxl (ô gộp, comment).
  2. Khối: ks-xlsx-parser `parse_workbook` (sheet, vùng, loại khối). Mỗi khối lấy các ô của lớp thô nằm trong vùng.
  3. Ngoài ô: chữ trong hình và text box từ `bench/xlsx_drawing_text.read`; chữ trong ảnh nhúng từ OCR OvisOCR3 đã lưu (phần "Ảnh nhúng" của `out/ui/xlsx_tools/<file>/ocr_render.md`). Không chạy lại model.
- **Chỉ số 1, đủ nội dung** (chỉ số A của rubric chính, chuẩn hoá NFKC, bỏ khoảng trắng và dấu phẩy): với mỗi ô, ô trong vùng gộp, hình / text box (chữ không trùng ô), comment, ảnh (cả chuỗi hoặc phần sau dấu ":"), chữ có trong đầu ra ghép không.
- **Chỉ số 2, khối bao phủ:** số ô có chữ nằm ngoài mọi khối của ks; số ô nằm trong hơn một khối.
- **Chỉ số 3, tách bảng, so địa chỉ vùng với vùng bảng của đáp án** (không so chuỗi). Bảng "sạch" khi có một khối ks (a) phủ ≥ 90% diện tích ô của bảng, (b) phần diện tích khối nằm ngoài bảng ≤ 25% diện tích khối, (c) không đè lên bảng khác cùng sheet quá 10% diện tích bảng đó. Ngưỡng 90% lấy từ rubric chính; 25% và 10% đặt ở lần kiểm chéo trước (lúc đó đã thấy kết quả thang v1 và v2, chưa thấy kết quả này) và giữ nguyên, không chỉnh theo kết quả. Một khối kéo theo dòng tiêu đề của bảng bị tính vào phần ngoài bảng.
- **Chia nhóm bảng theo đáp án, không theo công cụ:** "cạnh nhau ngang" nếu vùng bảng cùng dòng với vùng bảng khác của sheet đó (các dòng chồng nhau, các cột không chồng); "còn lại" nếu không. Báo số sạch của từng nhóm.
- **Báo:** liệt kê từng bảng không sạch (file, vùng thật, vùng ks gần nhất), không chỉ số tổng. Dữ liệu dev, file giả do chính nhóm sinh; 1 lần chạy; số này là mức tối đa kỳ vọng, chưa nói gì về file thật.

### Kết quả phụ lục 8 (2026-11-23, 13 file giả, 29 bảng, 1 lần chạy, số dev)
Script: `bench/eval_d3_pipeline.py` → `out/d3_pipeline/result.json`.
- **Đủ nội dung của đầu ra ghép:** ô 771/771, ô trong vùng gộp 787/787, comment 4/4, hình / text box 2/2 (hai hình có chữ mà ô không có), ảnh 1/3 theo chỉ số viết trước.
  - Ảnh: hai ảnh "sai" là do cách chấm chuỗi nguyên, không phải do OCR sai chữ. Đáp án nối các dòng bằng "・" và dấu ":" (`ベッド見本: 枕2・デュベ1・ベッドスロー1（足元）`), còn OCR trả mỗi dòng một đoạn (`ベッド見本` / `枕2・デュベ1` / `ベッドスロー1（足元）`). Đọc bằng mắt: cả 3 ảnh OCR ra đúng chữ, chưa đổi chỉ số, ghi lại để biết.
- **Khối bao phủ:** 0 ô có chữ nằm ngoài mọi khối ks; 0 ô nằm trong hơn một khối.
- **Tách bảng sạch (so địa chỉ vùng):** 19/29. Nhóm "cạnh nhau ngang": **2/10**. Nhóm "còn lại": **17/19**.
- **10 bảng không sạch:** 8 bảng cạnh nhau ngang bị gộp (B4 T1+T2 → `A1:H15`; C4 T1+T2 → `A8:J20`; C5 T1+T2 → `A18:AP63`; C6 T2+T3 → `A28:AP64`), thêm 2 bảng nhóm "còn lại" khối ks rộng hơn bảng quá 25% (C6 T1 thật `H16:AP21`, ks `A15:AP22`; C7 T1 thật `A29:AP35`, ks `A28:AP37`).
- **Hai bảng cạnh nhau ngang được tách sạch:** hai bảng trong nhóm này ks tách đúng (C6 T4 `AR29:BB64`, T5 `BD29:BN64`).

## Phụ lục 9: pandas trên 13 file D3 (viết trước khi chạy, 2026-11-23)
- **Lý do:** pandas là công cụ đã đo ở ngày 2 nhưng chưa có số trên bộ D3; báo cáo cần số đo, không chỉ mô tả chức năng.
- **Cách chạy:** `pd.read_excel(file, sheet_name=None, header=None)` với hai engine `openpyxl` và `calamine`, tham số mặc định, 1 lần. Chữ của mỗi sheet = các giá trị khác rỗng của DataFrame nối lại (`str(v)`).
- **Chỉ số:** đúng chỉ số của `bench/eval_d3_complex.py` cho calamine + openpyxl: chữ trong ô, chữ trong ô gộp (chữ có trong đầu ra), comment, hình / text box; vùng ô gộp (pandas không trả: 0); tách bảng bằng đơn vị = chữ từng sheet, thang `score_tables_v2` (phụ lục 7). Báo cả file lỗi và lỗi.
- **Báo:** số từng engine cạnh số calamine + openpyxl đã đo. Không chỉnh gì sau khi thấy kết quả.

### Kết quả phụ lục 9 (2026-11-23, 13 file, 29 bảng, 1 lần chạy)
Script: `bench/eval_d3_pandas.py`.

| Cách đọc | Chữ trong ô | Chữ trong ô gộp | Vùng ô gộp | Comment | Chia bảng sạch | File lỗi |
|---|---|---|---|---|---|---|
| pandas + openpyxl | 771/771 | 787/787 | không trả | 0/4 | 9/29 (tìm đủ 29) | 0 |
| pandas + calamine | 771/771 | 787/787 | không trả | 0/4 | 9/29 (tìm đủ 29) | 0 |
| python-calamine riêng | 771/771 | 787/787 | 935/935 | 0/4 | 9/29 | 0 |
| calamine + openpyxl | 771/771 | 787/787 | 935/935 | 4/4 | 9/29 | 0 |

- 9/29 trùng đúng mốc "coi cả sheet là một bảng": pandas không có khái niệm bảng, mỗi sheet là một DataFrame.
- "Chữ trong ô gộp" đạt vì chữ của ô gộp vẫn nằm ở ô trên cùng; pandas không báo ô đó thuộc vùng gộp nào.

## Phụ lục 10: header nhiều cấp và nghĩa nằm trong định dạng, bằng công cụ có sẵn (viết trước khi chạy, 2026-11-25)
- **Câu hỏi:** bộ đề xuất có đáp ứng hai yêu cầu của đề D3 chưa đo: header nhiều cấp, và nghĩa nằm trong màu nền / gạch ngang / màu chữ. Chỉ dùng công cụ có sẵn, tham số mặc định, 1 lần, không viết luật.
- **A. Header nhiều cấp, bằng pandas:** với 8 bảng có `header_rows` > 1 trong đáp án, `pd.read_excel(file, sheet_name, header=[các dòng tiêu đề], usecols=<cột của bảng>, nrows=<số dòng dữ liệu>, engine="openpyxl")`. Đạt khi đường dẫn tiêu đề của một cột (bộ các tầng, theo thứ tự, chuẩn hoá NFKC bỏ khoảng trắng) bằng đường dẫn trong đáp án (tên cột tách bằng "/"). Báo số cột đạt trên từng bảng. Không điền xuống các ô gộp, vì đó là luật của mình.
- **B. Nghĩa trong định dạng, bằng openpyxl:** với mỗi mục `format_meanings` của đáp án (7 mục: màu nền, gạch ngang, màu chữ): (1) openpyxl có trả kiểu đó trên ít nhất một ô của file không (`cell.fill`, `cell.font.strike`, `cell.font.color`); (2) nếu mục có ô chú giải (`legend_cell`): chữ của ô đó có chứa nghĩa của đáp án, và ô đó có đúng kiểu. Báo từng mục.
- **Báo:** số đạt kèm nguyên nhân từng chỗ không đạt. Đây chỉ đo công cụ có thấy dữ liệu hay không; việc hiểu nghĩa của màu là của người hoặc LLM đọc chú giải.
- **Sửa bộ chạy ngay trong lần chạy đầu (không phải sửa tiêu chí):** pandas từ chối `usecols` khi có header nhiều cấp (lỗi `ValueError`, 8/8 bảng), nên đọc cả sheet rồi cắt các cột của bảng theo vị trí; `format_meanings` nằm ở mức file của đáp án chứ không ở mức sheet.

## Phụ lục 11: công cụ Excel trên 9 file Estimate (viết trước khi chạy)

Phạm vi: 9 file `Estimate_01..09.xlsx` (mỗi file một sheet báo giá). Chỉ công cụ Excel, không OCR, không LLM. Các file này không có đáp án bảng, nên không chấm "đúng/sai bảng"; chỉ dùng các phép kiểm tất định đọc từ chính file. Mỗi công cụ chạy 1 lần.

- **A. Nội dung ô** (calamine + openpyxl, pandas): số ô có chữ mỗi công cụ trả; số ô hai công cụ khác giá trị tại cùng địa chỉ (sau chuẩn hoá chuỗi); số vùng gộp (chỉ openpyxl có); số comment.
- **B. Hình vẽ / text box:** số khối chữ trong XML drawing (tham chiếu, đọc bằng `bench/xlsx_drawing_text.py`); số khối mà từng công cụ trả (ExStruct `shapes`; calamine, openpyxl, pandas: 0 vì không có chức năng); số khối chữ trong hình không trùng chữ của ô nào.
- **C. Chia bảng theo địa chỉ** (ks-xlsx-parser, ExStruct `table_candidates`; calamine/openpyxl/pandas/markitdown coi cả sheet là 1 khối nên chỉ là mốc): số khối; số ô có chữ nằm ngoài mọi khối; số ô nằm trong ≥ 2 khối; **tỷ lệ công thức kín** = công thức nằm trong một khối mà mọi ô có chữ nó tham chiếu (cùng sheet) cũng nằm trong khối đó; tỷ lệ ô có chữ nằm trong khối lớn nhất (cao = công cụ gộp nhiều thứ vào một khối). Không đặt ngưỡng đạt; báo số và mô tả.
- **D. Đầu ra dạng chữ** (docling, unstructured, markitdown): số bảng / phần tử; tỷ lệ ô có chữ của file có mặt trong đầu ra (chuẩn hoá `norm`, chứa chuỗi con).
- **E. Thời gian** mỗi công cụ (giây, đo từ lần chạy).
- **Báo:** mọi con số kể cả xấu; nêu rõ phép kiểm "công thức kín" chỉ bắt được việc cắt bảng quá nhỏ, không bắt được việc gộp bảng.

## Phụ lục 12: ExStruct chạy lại (viết trước khi chạy)

Chạy lại `bench.xlsx_tools --only exstruct_light,exstruct_lo` trên 13 file D3 và 9 file Estimate, mỗi file 1 lần. Báo trên 13 file D3 (đáp án có sẵn): (1) chữ của hình / text box trong đáp án có nằm trong chữ `shapes` của ExStruct không (chuẩn hoá `norm`, chứa chuỗi con); (2) vùng gộp: số vùng `merged_ranges` (chế độ libreoffice) so với openpyxl; (3) bảng: cùng phép so địa chỉ như phụ lục 8 (phủ ≥ 90%, thừa ≤ 25%, trùng bảng khác ≤ 10%) trên `table_candidates`; (4) comment: ExStruct có trả chữ comment không. Trên 9 file Estimate: chạy lại `bench.eval_d3_estimate` (phụ lục 11), báo số khối chữ trong hình đọc được. So với lần chạy trước (2026-11-18) và báo cả chỗ khác nhau.

## Phụ lục 13: ks-xlsx-parser một mình và bản ghép (viết trước khi chạy)

Cùng phép đo "đủ nội dung" của phụ lục 8, hai cách: (a) chỉ chữ ks-xlsx-parser trả (`render_text` của các khối); (b) bản ghép = chữ calamine + chữ comment (openpyxl) + chữ hình vẽ (đọc XML) + chữ ảnh (OCR đã chạy ở phụ lục 6). Trên 13 file D3 báo số mục tìm thấy theo loại: ô, ô gộp, comment, hình / text box, ảnh. Trên 9 file Estimate (không có đáp án): số ô có chữ có mặt trong chữ của ks, số khối chữ hình vẽ có mặt (so với XML). Chia bảng không đổi giữa (a) và (b) vì cả hai dùng khối của ks; báo lại số từ phụ lục 8. Mỗi cách chạy 1 lần; báo mọi số kể cả khi hai cách bằng nhau.
