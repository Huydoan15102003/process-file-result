# D2: tiêu chí chấm bộ đọc Excel cơ bản (viết trước khi chạy, 2026-11-20)

Mục tiêu: đo openpyxl, pandas, python-calamine đọc **giá trị, kiểu dữ liệu, địa chỉ ô, sheet / dòng / cột ẩn** của
file Excel mức 1–2 chính xác đến đâu, và **vì sao** sai. Tiêu chí dưới đây chốt trước khi chạy; không sửa sau khi
xem kết quả. Nếu phải sửa thì ghi lý do ở báo cáo.

## Dữ liệu

- **Bộ dev** do agent phát triển tạo (`data/excel_fake/`). Số đo là số dev, không phải số báo cho PM. Bộ holdout
  (`data/holdout_excel/`) không dùng ở đây.
- **Phạm vi chính (theo plan D2):** file dev `.xlsx` có mức 1–2, nhóm Knowledge/Text hoặc Structured, không có ô gộp.
- **Phạm vi mở rộng (ngoài plan, tách riêng):** mọi file dev `.xlsx` còn lại, trừ bản `lo-roundtrip` (trùng nội dung)
  và file 50.000 dòng.
- **File 50.000 dòng** (`d2_basic/B1_太陽光発電量ログ`): chỉ đo thời gian đọc và số dòng đọc được; đáp án của nó chỉ
  ghi các dòng mẫu.
- **`.xls`** của file mức 1–2 (Structured, không ô gộp): đo riêng ở bảng "định dạng file".

## Bộ đọc (cấu hình chốt trước)

| Tên | Cách gọi |
|---|---|
| openpyxl | `load_workbook(f, data_only=True)`: giá trị đã lưu; `cell.data_type` để biết ô lỗi; `number_format`; `sheet_state`; `row_dimensions[].hidden`; `column_dimensions[].hidden` (có min / max) |
| pandas + openpyxl | `pd.read_excel(f, sheet_name=None, header=None, engine="openpyxl")` |
| pandas + calamine | `pd.read_excel(f, sheet_name=None, header=None, engine="calamine")` |
| python-calamine | `CalamineWorkbook.from_path(f)`, `to_python(skip_empty_area=False)`, `sheets_metadata[].visible` |
| python-calamine (mặc định) | như trên nhưng `to_python()` giữ tham số mặc định; địa chỉ gán theo vị trí trong kết quả (dòng 1 = hàng 1) |

`header=None` để pandas không lấy dòng 1 làm tên cột. Địa chỉ ô của pandas và calamine = vị trí (dòng, cột) trong
kết quả, bắt đầu từ 1. Không tham số nào khác được chỉnh (pandas giữ `keep_default_na=True`, `dtype` mặc định).

## Nguồn đúng

File đáp án `<file>.json` cạnh mỗi workbook (ghi cùng lúc với file, đã kiểm bằng LibreOffice tính lại). Ô được so là ô
**không rỗng** trong đáp án, trừ các ô sau (tách riêng, không tính cho bộ đọc nào):
- ô `empty`, và ô chữ có giá trị rỗng `''` (công thức trả chuỗi rỗng): coi như rỗng; bộ đọc trả `None`, `''` hay NaN đều được;
- ô nằm dưới vùng gộp (`covered_by_merge`), ô ảnh trong ô, ô công thức không lưu kết quả.

## Kiểu của giá trị bộ đọc trả về

`bool` (kiểm trước `number`) → bool; `int` / `float` → number; `str` → text, trừ openpyxl với `data_type == "e"` → error;
`datetime` có giờ 00:00:00 → date, còn lại → datetime; `date` → date; `time` → time; `timedelta` → duration;
`None` / `''` / NaN → rỗng.

## Tiêu chí 1: giá trị đúng (từng ô, đúng địa chỉ)

So giá trị bộ đọc trả về tại đúng địa chỉ của ô đáp án, theo kiểu của đáp án:
- **number:** bộ đọc trả number, `math.isclose(rel_tol=1e-12, abs_tol=1e-12)`.
- **text:** bộ đọc trả text, giống hệt từng ký tự (không strip, không đổi toàn góc / bán góc).
- **date / datetime:** bộ đọc trả date / datetime đúng ngày (datetime: đúng đến giây). Trả số seri là sai.
- **time:** đúng giờ phút giây. **duration:** `timedelta` đúng tổng số giây.
- **bool:** bộ đọc trả bool đúng; 1 / 0 là sai.
- **error:** chuỗi lỗi (`#N/A`…) giống hệt; rỗng là sai.

## Tiêu chí 2: kiểu đúng

Kiểu bộ đọc trả (xem trên) bằng kiểu đáp án. Ô lỗi chỉ đúng kiểu khi bộ đọc phân biệt được với chữ.

## Tiêu chí 3: địa chỉ và số ô

- **Có mặt:** ô đáp án mà bộ đọc trả giá trị không rỗng tại đúng địa chỉ / số ô đáp án.
- **Thừa:** ô bộ đọc trả không rỗng tại nơi đáp án không có ô không rỗng.

## Tiêu chí 4: sheet, dòng, cột ẩn

- **Trạng thái sheet:** bộ đọc báo đúng `visible` / `hidden` / `veryHidden` (không có chức năng = "không hỗ trợ").
- **Dòng ẩn / cột ẩn:** tập dòng (cột) bộ đọc báo ẩn bằng đúng tập trong đáp án.
- Ghi riêng việc bộ đọc có **trả giá trị của sheet / dòng ẩn** không và có **gắn cờ** không.

## Tiêu chí 5: định dạng số và chữ hiển thị

- **Chuỗi định dạng số:** bộ đọc cho chuỗi định dạng của ô; so với `number_format` của đáp án (đáp án `built-in N`
  coi là đúng nếu bộ đọc trả đúng chuỗi dựng sẵn của N).
- **Chữ hiển thị:** tỷ lệ ô mà `str(giá trị)` giống hệt `display` của đáp án.

## Tiêu chí 6: thời gian

Trung vị của 3 lần đọc toàn bộ giá trị mỗi file (giây). File 50.000 dòng tách riêng.

## Tính năng (nhóm ô để báo kết quả)

Mỗi ô đáp án được xếp vào **một** tính năng, theo thứ tự ưu tiên (khớp đầu tiên):

1. `error` (kiểu error) · 2. `bool` · 3. `date_wareki` (định dạng chứa `ggge` hoặc `built-in 58`) ·
4. `datetime` · 5. `date` · 6. `time` · 7. `duration` · 8. `percent` (định dạng có `%`) · 9. `currency` (¥ $ €) ·
10. `scientific` (`E+`) · 11. `zero_padded_number` (số, chữ hiển thị chỉ gồm chữ số và bắt đầu bằng 0) ·
12. `number_decimal` (định dạng `0.0…`) · 13. `number_thousands` (định dạng chứa `#,##0`) ·
14. `number_large` (|giá trị| ≥ 1e15) · 15. `number_plain` · 16. `text_leading_zero` (chữ khớp `^0\d[\d-]*$`) ·
17. `text_numeric` (chữ khớp `^[\d-]+$`) · 18. `text_na_like` (chữ nằm trong danh sách NA mặc định của pandas) ·
19. `text_special` (có chữ số / chữ Latin toàn góc, katakana bán góc, ㈱ ㈲ ① 〒) · 20. `text_multiline` ·
21. `text_plain`.

## Phân loại nguyên nhân (mọi ô sai và mọi mục không hỗ trợ phải có một nguyên nhân)

- **Công cụ không hỗ trợ:** bộ đọc không có chức năng đó (vd calamine không cho dòng ẩn, pandas không cho định dạng số).
- **Công cụ đọc sai:** có chức năng nhưng trả sai. Mã nhỏ, gán tự động theo (kiểu đáp án, kết quả bộ đọc):
  `date_as_serial` (đáp án date / datetime, bộ đọc trả số) · `text_to_number` (đáp án text, bộ đọc trả số) ·
  `number_to_text` · `bool_as_number` · `error_lost` (đáp án error, bộ đọc trả rỗng) · `error_as_text` (đúng giá trị,
  sai kiểu) · `pandas_default_na` (đáp án text thuộc danh sách NA của pandas, bộ đọc trả rỗng) · `value_missing_other` ·
  `number_mismatch` · `time_or_duration_other` · `address_shift` (mặc định của calamine: ô có mặt nhưng lệch địa chỉ).
- **Dữ liệu nguồn:** đáp án đúng nhưng không bộ đọc nào đạt được (đã loại khỏi mẫu số ở trên).
- **Chưa rõ:** mọi ô không vào được mã nào ở trên. Phải điều tra từng loại cho đến khi không còn.

## Cách báo

- Bảng: bộ đọc × tính năng; bộ đọc × nhóm nội dung (Knowledge/Text, Structured); bộ đọc × định dạng file (.xlsx, .xls).
- Mỗi con số kèm mẫu số. Phạm vi chính và mở rộng báo riêng.
- Báo cả chỗ tốt và chỗ xấu; không bỏ file khó. Bộ đọc là chương trình tất định nên chạy 1 lần.

---

# Phụ lục (2026-11-20, viết trước lần đo thứ hai trên bộ bẫy)

Lần đo thứ nhất (`reports/d2_excel_readers.md`) cho thấy gần như mọi bộ đọc đúng hết vì bộ dev có ít bẫy. Phụ lục này
thêm dữ liệu và cách chấm cho lần đo thứ hai. **Tiêu chí 1–6 ở trên không đổi**; số của phạm vi chính và mở rộng chạy lại
phải giữ nguyên.

## Dữ liệu thêm

- **Phạm vi bẫy:** 10 file `data/excel_fake/d2_traps/*.xlsx` (nhóm Knowledge/Text hoặc Structured, mức 2, không ô gộp),
  sinh bằng `bench/make_excel_fake_d2_traps.py` sau lần đo thứ nhất. Báo **riêng**, không trộn với phạm vi chính.
  File dev do agent phát triển tạo, nội dung bịa; không có holdout.
- Các bẫy: chữ trùng danh sách NA của pandas; chữ `#N/A` gõ tay cạnh ô lỗi thật; số quá 15 chữ số và mã dạng chữ 18–20 chữ
  số; cột trộn số / chữ / bool / ngày; bảng bắt đầu ở E10 có dòng và cột trống giữa bảng, ô lẻ ở xa, vùng định dạng dài;
  workbook hệ ngày 1904; ngày sát biên 1900 và sát đổi niên hiệu; chữ có khoảng trắng đầu / cuối, toàn góc, tab, xuống dòng,
  3.000 ký tự, emoji, ký tự ngoài BMP, kana tổ hợp, chữ bắt đầu bằng `=`, rich text; đủ 7 loại ô lỗi; số hiển thị khác giá
  trị lưu, thời lượng quá 24 giờ; dòng ẩn (tay và do bộ lọc), cột ẩn, sheet ẩn và very hidden.
- Khác biệt LibreOffice / Excel đã chấp nhận khi kiểm đáp án (đúng từng dòng, in ra khi sinh file): ngày có serial < 61;
  công thức `=#REF!`; `SQRT(-1)`. Đáp án ghi chữ Excel hiện.

## Tính năng thêm (xếp theo thứ tự ưu tiên, chèn vào danh sách trên)

- `date_old`: kiểu date / datetime có ngày trước 1900-03-01 (chèn **trước** `date_wareki`).
- `duration_long`: thời lượng từ 24 giờ trở lên (chèn trước `duration`).
- Trong nhóm chữ, thứ tự mới: `text_leading_zero`, `text_numeric`, `text_na_like`, `text_formula_like` (bắt đầu bằng `=`),
  `text_long` (> 255 ký tự), `text_edge_space` (có khoảng trắng đầu / cuối kể cả toàn góc), `text_unicode_special` (ký tự ngoài
  BMP hoặc ký tự kết hợp), `text_special`, `text_multiline`, `text_plain`.

## Báo thêm

- Bảng theo từng file ở phạm vi bẫy (số ô đúng / số ô, theo bộ đọc).
- Mục 3 (ẩn) báo lại với phạm vi bẫy: sheet ẩn và very hidden, dòng ẩn, cột ẩn: bộ đọc báo đúng tập đáp án hay không.
- Nguyên nhân sai: dùng các mã cũ; mã mới (nếu có) ghi kèm định nghĩa khi gặp. Mọi ô sai vẫn phải có nguyên nhân.

## Mã nguyên nhân thêm và sửa code trong lúc đo bẫy (2026-11-20)

- `date_serial_zero_as_time`: đáp án là ngày, ô có serial 0 (ngày 1904-01-01 trong workbook hệ 1904), bộ đọc trả giờ 00:00.
  Công cụ đọc sai.
- Sửa code cho đúng tiêu chí (kiểu "datetime có giờ 00:00:00 → date" đã ghi ở trên): đáp án datetime lúc 00:00:00 mà bộ đọc
  trả `date` thì giá trị đúng (python-calamine trả `date` cho ô ngày-giờ lúc nửa đêm). Trước sửa code đếm là sai.

## Phụ lục 3: bản kết hợp calamine + openpyxl (viết trước khi chạy, 2026-11-20)

Bản kết hợp: giá trị lấy từ python-calamine (`skip_empty_area=False`); công thức, định dạng số, ô ẩn, vùng in lấy từ openpyxl, ghép theo địa chỉ ô. File `.xls` chỉ có phần giá trị.
Vì giá trị lấy nguyên từ calamine nên độ đúng giá trị của bản kết hợp bằng calamine theo định nghĩa; không tính là kết quả mới. Đo ba thứ:
1. **Ghép địa chỉ:** với mỗi file `.xlsx` ở phạm vi chính, tập địa chỉ ô có giá trị của openpyxl phải bằng của calamine. Báo số ô lệch.
2. **Cờ lệch giá trị:** ô được gắn cờ khi hai bên có giá trị khác nhau (so số trong sai số 1e-9; ngày lúc 0 giờ bằng ngày; True/False bằng 1/0 không tính là khác). Không sửa số. So với bộ ô openpyxl bị chấm sai ở D2: báo số bắt được, số cờ thừa. Quy tắc cờ đặt trước, không chỉnh theo kết quả.
3. **Phần thêm của openpyxl** trên mọi file `.xlsx` dev có đáp án: công thức tìm thấy / có trong đáp án (so chuỗi công thức), dòng / cột ẩn tìm thấy / có trong đáp án, sheet ẩn. Calamine một mình đạt bao nhiêu thì ghi làm mốc.

## Phụ lục: openpyxl + ks-xlsx-parser không có calamine (viết trước khi chạy)

12 file `.xlsx` chính của Day 2, mỗi công cụ chạy 1 lần. (1) Giá trị: lấy từ openpyxl (đã đo ở mục 1, không chạy lại): đúng/sai trên 2.928 ô. (2) Khối của ks: với mỗi bảng trong đáp án có `range`, bảng "sạch" khi có một khối ks phủ ≥ 90% bảng, thừa ≤ 25% diện tích khối, và trùng ≤ 10% với bảng khác (cùng phép như phụ lục 8 của `reports/d3_complex_rubric.md`). (3) Công cụ ks không được dùng để thay giá trị ô, vì đã đo ở bước trước. Báo số khối ks trên từng file.
