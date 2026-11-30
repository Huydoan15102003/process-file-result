# D5: tiêu chí chấm đồ thị quan hệ (viết trước khi chạy, 2026-11-27)

## Phạm vi
- Chỉ Excel (người dùng chốt 2026-11-27). Không làm bản PDF / scan.
- Chỉ 14 file của Ngày 4, `data/excel_fake/d4_formula/` (người dùng chốt 2026-11-27: các bộ khác đơn giản hơn, không đo). 14 file có 368 ô công thức, gồm tham chiếu sheet khác, tên định nghĩa (cả tên cấp sheet), INDIRECT / OFFSET, tham chiếu 3-D, liên kết ngoài, mảng động, LET / LAMBDA, công thức dùng chung, tham chiếu vòng và quan hệ không qua công thức.

## Đáp án
Đáp án được suy ra tất định từ `<file>.json` (ghi cùng lúc với file) bằng `bench/d5_expected.py`, không sửa tay:
- `sheets[].cells[]` có `formula` và `refs` cho mọi ô công thức: 368 ô công thức, 667 tham chiếu (kiểm bằng openpyxl: cả 368 ô công thức của file đều có trong đáp án). Ô INDIRECT / OFFSET có thêm `resolved_refs` (ô thật được đọc khi tính).
- `named_ranges`, `names`: tên định nghĩa và vùng nó trỏ tới.
- `tables`, `regions`: các khối của sheet (bảng và vùng không phải bảng: tiêu đề, ô tổng, ghi chú...).
- `relations[]`: quan hệ có ý nghĩa; `relation_without_formula` là quan hệ chỉ có qua nhãn hoặc số dán (không có công thức); `kind: reference_copy` là ô chỉ chép lại một ô khác.

Trước khi chấm, đáp án `refs` được so với một bộ tách công thức độc lập (openpyxl `Tokenizer`). Chỗ lệch được xem từng ô; nếu đáp án sai thì sửa trong bước suy ra và ghi vào mục "Sửa đáp án" dưới đây, không sửa sau khi thấy kết quả công cụ.

## Chuẩn hoá tham chiếu
- Bỏ `$`, bỏ dấu nháy quanh tên sheet; tên sheet so sau NFKC.
- Tham chiếu một ô là `Sheet!A1`; vùng là `Sheet!A1:B5` (góc trên trái, góc dưới phải).
- Tên định nghĩa: đúng nếu công cụ trả tên đó **hoặc** vùng tên đó trỏ tới (tên cấp sheet lấy theo sheet của ô công thức trước, rồi mới đến tên cấp workbook).
- Tham chiếu 3-D `'S1:S3'!A1`: tách thành một tham chiếu cho mỗi sheet trong khoảng, theo thứ tự sheet của file.
- Tham chiếu bảng `Bảng[Cột]`: đúng nếu công cụ trả nguyên chữ đó **hoặc** vùng dữ liệu của cột đó.
- Liên kết sang file khác `'[n]Sheet'!A1`: một nút ngoài, khoá là (tên file đích, sheet, ô). Không cần mở file đích.

## Chỉ số (đặt trước)
Mỗi cấp báo **Đúng / Thiếu / Thừa** (số cạnh), theo từng file và tổng 14 file, kèm mẫu số.

**A. Ô → Ô.** Cạnh = (ô công thức, tham chiếu nguồn đã chuẩn hoá). So theo tập cạnh của từng ô đích.
- A1: tham chiếu tĩnh (`refs`).
- A2: ô đích thật của INDIRECT / OFFSET (`resolved_refs`), báo riêng. Công cụ chỉ trả tham chiếu tĩnh thì A2 là Thiếu.
- Ô đáp án là công thức mà công cụ không trả: mọi cạnh của ô đó là Thiếu.
- So theo ô bị phủ, không theo cách viết: một tham chiếu của đáp án là **Đúng** khi mọi ô của một phương án nằm trong hợp các vùng công cụ trả cho cùng ô đích (công cụ gộp `A1`, `A2` thành `A1:A2` vẫn đúng); một tham chiếu của công cụ là **Thừa** khi có ô nằm ngoài hợp mọi phương án của đáp án cho ô đích đó. Vùng cả cột / cả dòng được cắt theo phần sheet có dữ liệu. Tên trỏ tới hằng số chỉ đúng khi công cụ trả chính tên đó.
- Công cụ trả ô đích không có trong đáp án (không phải ô công thức): mọi tham chiếu của nó là Thừa.

**B. Bảng → Bảng.** Đơn vị = mỗi bảng trong `tables` và mỗi vùng trong `regions` (khoá: sheet + vùng); ô không thuộc đơn vị nào thuộc đơn vị "phần còn lại của sheet". Một cạnh ô→ô nối hai đơn vị khác nhau sinh ra cạnh bảng→bảng (có hướng, nguồn → đích, bỏ trùng).
- B1 (chỉ số chính): chiếu cạnh ô→ô của công cụ lên đơn vị của đáp án. Đo việc tìm quan hệ, tách khỏi việc tìm ranh giới bảng (đã đo ở D3).
- B2 (đầu-cuối): chiếu lên khối của chính công cụ (ks-xlsx-parser với phương án kết hợp). Một khối khớp một đơn vị đáp án khi hơn một nửa số ô có giá trị của khối nằm trong đơn vị đó (đa số, không phải ngưỡng chỉnh theo dữ liệu). Khối không khớp đơn vị nào: cạnh của nó tính Thừa.
- Mỗi cạnh bảng→bảng ghi loại theo hàm của công thức: tra cứu (VLOOKUP, HLOOKUP, XLOOKUP, LOOKUP, INDEX, MATCH), tổng hợp có điều kiện (SUMIF(S), COUNTIF(S), AVERAGEIF(S), SUMPRODUCT, FILTER, UNIQUE, SORT), cộng dồn (SUM, SUBTOTAL, AGGREGATE), tham chiếu trực tiếp (còn lại). Loại chỉ báo, không chấm.

**C. Sheet → Sheet.** Cạnh = (sheet nguồn, sheet đích) khi có ít nhất một cạnh ô→ô nối hai sheet khác nhau; file ngoài là một nút. Đúng / Thiếu / Thừa trên tập cạnh.

**D. Cây Tổng → Tiểu kế → Dòng.**
- Cạnh cộng dồn (cha ← con): ô công thức có dạng cộng thuần
  - `SUM(...)`, `SUBTOTAL(9|109, ...)`, `AGGREGATE(9, ...)`, hoặc
  - biểu thức chỉ gồm tham chiếu nối bằng `+` (cho phép dấu ngoặc),
  - con = mọi ô có giá trị số trong các vùng được cộng (ô trống, ô chữ không tính).
- Ô chỉ chép lại một ô khác (`=X`) không phải một tầng: nó là bí danh của X, không sinh cạnh cộng dồn.
- Vai trò: **Tổng** = ô cộng dồn không là con của ô cộng dồn nào; **Tiểu kế** = ô cộng dồn là con của một ô cộng dồn khác; **Dòng** = con không phải ô cộng dồn.
- D1: Đúng / Thiếu / Thừa trên tập cạnh (cha, con).
- D2: Đúng trên vai trò của từng ô có trong cây đáp án.
- Định nghĩa dựa vào dạng công thức, không vào nhãn chữ (小計, 合計...), để dùng được cho ngành khác.

**E. Quan hệ không qua công thức** (`relation_without_formula`, 18 ở d4_formula). Không chấm vào A–D. Báo riêng: số quan hệ được gắn cờ cho người kiểm / 18, và số cờ thừa. Phép kiểm chỉ gắn cờ, không tự sửa số, không chọn bên đúng.

**F. Phép kiểm cây** (gắn cờ, đo riêng):
- tổng con ≠ cha khi so giá trị đã lưu, tính bằng `Decimal`; dung sai = nửa đơn vị của số chữ số thập phân hiển thị theo định dạng số của ô cha (người đọc thấy số đã làm tròn; không phụ thuộc dữ liệu đang đo);
- một ô bị cộng hai lần vào cùng một cha (trực tiếp hoặc qua tiểu kế);
- ô số trong cùng cột của một bảng, nằm giữa các dòng được cộng nhưng không được cộng vào cha nào.
Báo số cờ, ô trúng đáp án (`holds: false`, `difference`), cờ thừa kèm địa chỉ.

**G. Thời gian** trung bình mỗi file, 1 lần chạy.

## Công cụ
Chạy nguyên bản, 1 lần, tham số mặc định; ghi phiên bản. Thử trước công cụ có sẵn, sau đó mới đến phần tự viết:
- `_ranges` của `ingest/formula_layers.py` (D4);
- formulas (đồ thị phụ thuộc của `ExcelModel`);
- xlcalculator (model đọc từ file);
- LibreOffice headless qua UNO `XFormulaQuery.queryPrecedents`;
- openpyxl `Tokenizer` (chỉ tách công thức; dùng làm mốc so đáp án).
Không dùng pycel, koala2, HyperFormula (GPL).

## Báo
- Mọi số kèm mẫu số. Không bỏ file khó. Công cụ lỗi trên file nào thì ghi số file và lỗi; cạnh của file lỗi là Thiếu.
- Mỗi chỗ Thiếu / Thừa được phân loại nguyên nhân (tên định nghĩa, 3-D, bảng có cấu trúc, INDIRECT/OFFSET, liên kết ngoài, mảng động, công thức dùng chung, khác) và không chỉnh tiêu chí sau khi thấy kết quả.

## Đáp án sau khi suy ra (`out/d5_expected/summary.json`)
| Cấp | Số |
|---|---|
| Ô → Ô: tham chiếu tĩnh | 667 (368 ô đích) |
| Ô → Ô: ô đích thật của INDIRECT / OFFSET | 10 |
| Bảng → Bảng | 67 |
| Sheet → Sheet | 32 |
| Cây: cạnh cha ← con | 275 (Tổng 48, Tiểu kế 27, Dòng 161) |
| Quan hệ không qua công thức | 18 |

Dòng tổng nằm ngay dưới một bảng mà đáp án không khai báo vùng riêng thì thuộc "phần còn lại của sheet"; cạnh bảng → phần còn lại vẫn là một cạnh. Điều này áp dụng như nhau cho mọi công cụ vì B1 chiếu lên đơn vị của đáp án.

## Kiểm đáp án (trước khi chạy công cụ, 2026-11-27)
`bench.d5_expected --audit` so `refs` của đáp án với openpyxl `Tokenizer` trên cùng công thức: lệch 6 ô / 368, đều do Tokenizer:
- 3 ô dùng tên cấp sheet (`9月` có tên `電力単価` riêng): đáp án ghi `9月!電力単価`, được hiểu là tên của sheet đó.
- 3 ô LET / LAMBDA: Tokenizer coi tên tham số (`_xlpm.x`) là tham chiếu.
Không sửa đáp án.

## Sửa thang chấm sau lần chấm đầu (2026-11-27)
Lần chấm đầu cho thấy hai lỗi của bộ chấm, không phải của công cụ; sửa như nhau cho mọi công cụ rồi chấm lại:
1. Code suy ra đáp án coi tham chiếu 3-D là *một* tham chiếu có nhiều phương án (tìm một sheet là đủ), trái với tiêu chí đã viết ("một tham chiếu cho mỗi sheet"). Đã sửa theo tiêu chí: số tham chiếu ô → ô của đáp án từ 667 thành 713, bảng → bảng 67 → 74, sheet → sheet 32 → 36. Lỗi lộ ra vì công cụ tìm đủ các sheet lại bị tính cạnh sheet → sheet thừa.
2. formulas liệt kê cả tên định nghĩa như một nút (`!基本保険料`); nút không phải ô thì không tính là ô công thức của công cụ.

## Đã chạy (2026-11-27)
A1, A2, B1, C cho 5 công cụ có sẵn và phương án đề xuất (`ingest/relations.py`, có và không có `--resolve`); D1, D2 cho phương án đề xuất. Kết quả: `out/d5_eval/`, mốc `bench/baselines/d5_relations.json`.
Lưu ý khi đọc số: `refs` của đáp án do code sinh file tách từ chính công thức nó viết, và cây đáp án dùng cùng định nghĩa dạng công thức với phương án đề xuất. Vì vậy A1 và D đo việc đọc đúng file (công thức, tên, 3-D, liên kết ngoài, giá trị số), không đo một phán đoán độc lập về ý nghĩa. 14 file này đã được xem khi viết code.
Chưa chạy: B2 (khối của ks-xlsx-parser), E (quan hệ không qua công thức), F (phép kiểm cây).

## Thêm bộ `d5_tables` (2026-11-27, theo yêu cầu người dùng: dữ liệu cần ks-xlsx-parser)
- 5 file `data/excel_fake/d5_tables/` (`bench/make_excel_fake_d5.py`): 2–3 bảng trên một sheet đọc số của nhau, để chỉ số B2 (bảng → bảng trên khối ks tự tách) phụ thuộc việc tách bảng. Tạo sau khi đã thấy kết quả trên bộ D4, nên đây là dữ liệu dev.
- Mọi chỉ số chấm trên 19 file (14 + 5), báo theo từng bộ. Tiêu chí A–D không đổi.
- Đáp án thêm: 179 tham chiếu ô → ô (80 ô công thức), 8 cạnh bảng → bảng, 1 cạnh sheet → sheet, 58 cạnh cây.
- B2 cài đặt: `ingest/relations.py --blocks` (khối ks như D3/D4); `bench/eval_d5_relations.py` ghép khối với bảng / vùng của đáp án theo đa số ô có giá trị.
- Khi đọc B2: ở bộ D4, đáp án khai báo bảng không gồm dòng tổng ngay dưới ("dòng 8 là tổng"), còn ks gộp dòng tổng vào bảng. Theo tiêu chí đã đặt, cạnh "bảng → phần còn lại → bảng khác" của đáp án vì thế không khớp cạnh "bảng → bảng khác" của ks; các chỗ thiếu / thừa này được tách riêng khi báo nguyên nhân, không đổi tiêu chí.

## Thêm ks-xlsx-parser (đồ thị có sẵn); thử rút gọn rồi quay lại (2026-11-27)
- Công cụ so sánh mới `ks_deps`: `dependency_graph` mà ks-xlsx-parser 0.2.1 dựng khi đọc file, chỉ đổi định dạng đầu ra. A1 705/892 +153, A2 2/10, B1 49/82 +22, C 12/37 +4, không có cây. Lỗi chính: biểu thức của ks chỉ nhận tên sheet không có dấu nháy gồm chữ Latin / số / `_`, nên `社員マスタ!A2:D9` mất tên sheet và bị gán sang sheet đang đứng; tên định nghĩa tiếng Nhật không được nhận.
- `ingest/relations.py` bỏ phần LibreOffice tính INDIRECT / OFFSET (ô phụ ROW / COLUMN / ROWS / COLUMNS / SHEET); ô INDIRECT / OFFSET chỉ được gắn cờ. Số trong ô đọc bằng openpyxl (`data_only`) thay python-calamine. Phương án còn openpyxl + ks-xlsx-parser.
- Chấm lại 19 file: A1 892/892, A2 4/10, B1 78/82, B2 52/82 +6, C 34/37, D1 333/333, D2 305/305, 0,273 s/file. Bằng đúng lần chạy không `--resolve` trước đó; bản có LibreOffice (A2 10/10, B1 82/82, C 37/37) bị bỏ. Mốc `bench/baselines/d5_relations.json` cập nhật (bỏ `proposed_resolve`, thêm `ks_deps`).
- Quay lại bản đầy đủ (người dùng: phương án D5 phải giữ được các ngày trước). D4 (`ingest/formula_layers.py`, kèm khối ks của D3) đã cần cả openpyxl, python-calamine, LibreOffice và ks-xlsx-parser, nên bỏ hai công cụ ở D5 không bớt công cụ nào của cả hệ thống. Thêm `workbook_all` / `--all` trong `ingest/relations.py`: ks chạy một lần, cho khối D3, ba lớp và cờ D4 (`formula_layers.analyse` không đổi, đặt vào các khối đó) và đồ thị D5 (`--resolve`).
- Kiểm: trên 42 file (d4_formula, d5_tables, d2_traps, d3_complex) đầu ra của `--all` trùng từng ô với khi chạy D4 (`--blocks`) và D5 (`--resolve --blocks`) riêng, trừ 1 ô dùng NOW() (giá trị lúc tính). `bench.eval_d4_flags --check` và `bench.eval_d5_relations --check`: không đổi so với mốc. Mốc D5 giữ `proposed`, `proposed_resolve`, thêm `ks_deps`.
- D4 dùng cách đọc tham chiếu của D5 (người dùng đồng ý, 2026-11-27): `formula_layers.analyse` lấy `reads` từ `ingest.relations` (Tokenizer của openpyxl), bỏ `_ranges` (giữ lại chỉ để đo dòng "Cách D4"). Trên 37 file của `bench.eval_d4_flags` (715 ô công thức): cờ không đổi ở ô nào, `--check` như mốc; `reads` đổi ở 14 ô, đều là chỗ cách cũ sai: 11 ô đọc file khác (trước bị bỏ), 3 ô dùng tên đặt riêng cho sheet 9月 (trước lấy tên của cả file, 設定!B2 thay vì 設定!B3). `out/d4_view` dựng lại: 3 file đổi đúng các ô đó. D5 `--check` như mốc.
- Báo cáo D5 và trang `/days` chỉ so các phương án kết hợp (người dùng, 2026-11-27: các ngày trước đã cho thấy không công cụ nào chạy một mình đáp ứng toàn bộ): phương án đề xuất, bỏ bước LibreOffice, dùng cách dò ô cũ của D4. Kết quả của các công cụ chạy một mình vẫn nằm trong `out/d5_eval/` và mốc, không đưa vào báo cáo.

## Đổi sang bộ `day5` (2026-11-27, người dùng: 2 bộ trước quá phức tạp, không trình bày được)
- Bộ mới `data/excel_fake/day5/` (`bench/make_excel_fake_day5.py`): 9 file (8 tài liệu + file bảng giá chung S4s), 1–4 sheet, bảng ≤ 10 dòng, số tròn, chỉ hàm phổ biến (SUM, VLOOKUP, SUMIF, ROUND, INDIRECT). Kế hoạch do 2 agent (chuyên gia Excel, PM) lập; mỗi file minh hoạ 1–2 ý. Dòng tổng là vùng riêng, không thuộc bảng (như bộ D4). Tạo sau khi đã thấy kết quả 2 bộ trước: dev.
- Tiêu chí A–D không đổi. `SETS = ["day5"]` ở `bench/d5_expected.py`, `bench/eval_d5_relations.py`; `SRCS` ở `bench/run_d5_tools.py`. Kết quả 2 bộ trước lưu ngoài repo (scratchpad của phiên).
- Đáp án suy ra: 107 ô công thức, 196 tham chiếu, 1 ô đích INDIRECT, 28 bảng → bảng, 9 sheet → sheet (gồm 1 file ngoài), cây 101 cạnh, vai trò 108 ô. Kiểm đáp án với Tokenizer: lệch 1 ô (S6 特約店!D8, tên cấp sheet; Tokenizer giữ tên).
- Chạy 1 lần, 3 phương án (đề xuất; bỏ LibreOffice; cách dò ô cũ D4):
  - đề xuất: A1 196/196, A2 1/1, B1 28/28, B2 11/28 +5, C 9/9, D1 101/101, D2 108/108, 0,40 s/file;
  - bỏ LibreOffice: A2 0/1, B1 27/28, B2 11/28 +4, còn lại như trên, 0,28 s/file;
  - cách dò ô cũ D4: A1 191/196 +1 (thiếu 4 ô file khác, 1 tên cấp sheet), A2 0/1, B1 26/28, C 8/9.
- B2: ks-xlsx-parser gộp dòng tổng vào bảng ngay trên (S1, S5, S6, S7, S8) và gộp 3 khối sát nhau của S2 (bảng giá, bảng chi tiết, dòng tổng) thành A1:E13. Mốc `bench/baselines/d5_relations.json` ghi lại cho 3 phương án.
- Câu mô tả của mỗi ô công thức trong bộ `day5` (`relations[].meaning` của `<file>.json`) viết lại bằng tiếng Việt để trang `/days` ghi "ô này để làm gì" (người dùng, 2026-11-27). Chỉ đổi câu mô tả; công thức, giá trị, `refs`, bảng / vùng không đổi; `--check` của bộ sinh và `bench.eval_d5_relations --check` như mốc. Câu mô tả là ghi chú của bộ dữ liệu, không phải đầu ra của phương án, và không dùng khi chấm.
