# D2: đo openpyxl, pandas, python-calamine trên Excel cơ bản

Chạy 2026-11-20 theo tiêu chí viết trước: `reports/d2_excel_readers_rubric.md`. Script: `bench/eval_excel_basic.py`;
kết quả chi tiết: `out/d2_excel_readers/result.json`. Phiên bản: openpyxl 3.1.5, pandas 3.1.1, python-calamine 0.9.1.

> **Số dev.** Dữ liệu là bộ giả do agent phát triển tạo (`data/excel_fake/`), đáp án ghi cùng lúc với file và đã kiểm
> bằng LibreOffice. Số dưới đây cho biết các bộ đọc làm được gì trên loại file này, không phải số báo cho PM. Bộ đọc
> là chương trình tất định nên chạy 1 lần. Holdout chưa dùng.

**Ba chỗ sửa code sau lần chạy đầu** (để code đúng với tiêu chí đã viết, không đổi tiêu chí): ô đáp án kiểu `date` có
giờ (do `NOW()`) được so theo phần ngày; `.xls` tách khỏi các bảng tính năng / nhóm / ẩn / hiển thị (tiêu chí ghi
".xls đo riêng"); mã `address_shift` gán cho cả ô bị lệch địa chỉ có giá trị đúng khi dịch lại.

## Phạm vi

- **Chính (theo plan):** 14 file dev mức 1–2, nhóm Knowledge/Text hoặc Structured, không ô gộp: 12 `.xlsx`
  (2.928 ô so sánh) và 2 `.xls` (1.685 ô). **Một file chiếm nhiều ô:** `F1_店舗別日次売上_300列` có
  1.851 / 2.928 ô `.xlsx`, nên tỷ lệ theo ô nghiêng về file này; số ô sai ghi kèm để không bị che.
- **Mở rộng (ngoài plan):** 44 file `.xlsx` dev còn lại (5.577 ô), kể cả file có ô gộp.
- Không tính vào mẫu: ở phạm vi chính 10 ô (7 ô rỗng có định dạng, 3 ô chữ rỗng do công thức); ở phạm vi mở rộng 30 ô
  (21 ô rỗng, 5 chữ rỗng, 1 công thức không lưu kết quả, 2 ô bị che dưới ô gộp, 1 ảnh trong ô). File 50.000 dòng: chỉ đo
  thời gian.

## 1. Giá trị và kiểu đúng (phạm vi chính, `.xlsx`, 2.928 ô)

| Bộ đọc | Đúng | Sai | Nguyên nhân của số sai |
|---|---|---|---|
| openpyxl | 2.916 | 12 | 12 ngày định dạng dựng sẵn mã 58 ra số seri |
| pandas + openpyxl | 2.916 | 12 | như openpyxl |
| pandas + calamine | **2.928** | 0 | |
| python-calamine (`skip_empty_area=False`) | **2.928** | 0 | |
| python-calamine (`to_python()` mặc định) | 2.846 | 82 | bảng không bắt đầu ở A1: dòng / cột trống ở đầu bị bỏ nên mọi địa chỉ lệch (82 ô ở 1 file, giá trị đúng nhưng sai chỗ; thêm 10 ô thừa) |

### Theo tính năng (số ô đúng / số ô; chỉ ghi chỗ có sai)

| Tính năng | n | openpyxl, pandas+openpyxl | pandas+calamine, calamine | calamine mặc định |
|---|---|---|---|---|
| date_wareki | 24 | **12** | 24 | 24 |
| bool | 36 | 36 | 36 | 29 |
| number_large (≥ 1e15) | 7 | 7 | 7 | **0** |
| scientific | 7 | 7 | 7 | **0** |
| percent | 39 | 39 | 39 | 32 |
| text_numeric | 18 | 18 | 18 | 10 |
| text_plain | 537 | 537 | 537 | 519 |
| text_edge_space (khoảng trắng đầu / cuối) | 6 | 6 | 6 | 3 |
| text_special (toàn góc, bán góc, ㈱ …) | 16 | 16 | 16 | 13 |
| number_thousands | 1.705 | 1.705 | 1.705 | 1.689 |
| Các tính năng còn lại (date 358, time 10, text_leading_zero 14, zero_padded_number 14, number_plain 121, number_decimal 13, text_multiline 3) | | đúng hết | đúng hết | đúng hết (trừ number_plain 115/121) |

- Chữ có số 0 ở đầu (`text_leading_zero`, 14 ô) giữ nguyên ở mọi bộ đọc. Số hiển thị `00101` (zero_padded_number, 14 ô)
  luôn ra `101`; giá trị đúng, phần "00" chỉ có ở chuỗi định dạng số (xem mục 4).
- Theo nhóm: Knowledge/Text 307 ô, đúng hết ở mọi bộ đọc; mọi chỗ sai nằm ở Structured (file `B2_顧客リスト` với
  openpyxl, file `B2_試薬マスタ` với calamine mặc định).

## 2. Phạm vi mở rộng (5.577 ô, 44 file)

| Bộ đọc | Đúng | Sai | Nguyên nhân |
|---|---|---|---|
| openpyxl | 5.575 | 2 | 2 ngày mã 58 ra số seri |
| pandas + openpyxl | 5.573 | 4 | 2 ngày mã 58; **2 ô lỗi (`#N/A`, `#DIV/0!`) thành rỗng** |
| pandas + calamine | 5.575 | 2 | 2 ô lỗi thành rỗng |
| python-calamine (cả 2 cách gọi) | 5.575 | 2 | 2 ô lỗi thành rỗng |

Ô lỗi: chỉ openpyxl trả đúng chuỗi lỗi và phân biệt được với chữ (`data_type == "e"`). pandas dùng engine openpyxl đổi
ô lỗi sang NaN; calamine trả rỗng. Giờ, thời lượng, ngày giờ, bool, tiền tệ, % ở các file mở rộng đều đúng ở cả 4 cách đọc
(`time` 130, `duration` 134, `datetime` 81 ô).

## 3. Sheet, dòng, cột ẩn (phạm vi chính, `.xlsx`)

| Bộ đọc | Trạng thái sheet (3 sheet ẩn) | Dòng ẩn (1 sheet) | Cột ẩn (1 sheet) |
|---|---|---|---|
| openpyxl | 3 / 3 | 1 / 1 | 1 / 1 |
| python-calamine | 3 / 3 | không hỗ trợ | không hỗ trợ |
| pandas (cả 2 engine) | không hỗ trợ | không hỗ trợ | không hỗ trợ |

- Mọi bộ đọc **trả giá trị của sheet / dòng / cột ẩn** như ô thường: 42 ô trong sheet ẩn, 4 ô trong dòng ẩn, 2 ô trong cột ẩn
  đều đọc đúng. Chỉ openpyxl (cả 3 loại) và calamine (sheet) cho cờ ẩn; pandas không cho cờ nào.
- Không có bộ đọc nào báo nhầm sheet / dòng / cột hiện thành ẩn. Mẫu nhỏ: 3 sheet, 1 sheet, 1 sheet có ẩn.

## 4. Định dạng số và chữ hiển thị

- **Chuỗi định dạng số:** chỉ openpyxl có; đúng ở mọi ô trừ mã 58 (`built-in 58`): 12 / 24 ô `date_wareki` (mục
  1) và 2 / 16 ở phạm vi mở rộng. openpyxl trả `General` cho mã 58. pandas và calamine không cho định dạng.
- **`str(giá trị)` giống chữ hiển thị:** openpyxl, pandas+openpyxl, pandas+calamine **828 / 2.928 (28%)**,
  python-calamine 610 / 2.928 (số nguyên trả thành `1990.0`). Không bộ nào cho chữ hiển thị (`¥1,990`, `令和7年…`, `00101`):
  muốn có thì phải áp chuỗi định dạng của openpyxl hoặc nhờ LibreOffice.

## 5. Định dạng file `.xls` (2 file, 1.685 ô)

| Bộ đọc | Kết quả |
|---|---|
| openpyxl, pandas + openpyxl | **không mở được** (InvalidFileException / BadZipFile) |
| pandas + calamine, python-calamine | 1.685 / 1.685 đúng |

## 6. Thời gian

| Bộ đọc | Trung vị mỗi file chính (ms) | 50.000 dòng × 12 cột (s) | Số dòng đọc được |
|---|---|---|---|
| openpyxl | 2,35 | 2,66 | 50.001 |
| pandas + openpyxl | 4,37 | 2,03 | 50.001 |
| pandas + calamine | 1,16 | 0,71 | 50.001 |
| python-calamine | 0,18 | 0,49 | 50.001 |

## 7. Nguyên nhân của mọi trường hợp sai (phạm vi chính + mở rộng)

Không còn ô nào ở mã `unclassified`.

| Nguyên nhân | Loại | Bộ đọc | Số ô | Ví dụ |
|---|---|---|---|---|
| `date_as_serial` | công cụ đọc sai | openpyxl, pandas+openpyxl | 12 + 2 | `core/B2_顧客リスト` E5: đáp án 2024-08-19, bộ đọc `45523` (định dạng ngày dựng sẵn mã 58 của Excel tiếng Nhật, openpyxl không biết mã này) |
| `error_lost` | công cụ đọc sai | pandas+openpyxl (đổi ô lỗi thành NaN), 2 cách của calamine (trả rỗng) | 2 mỗi bộ | `core/B4_アパレル在庫表` 価格改定!C4: đáp án `#N/A`, bộ đọc rỗng |
| `address_shift` | công cụ đọc sai khi dùng tham số mặc định | calamine `to_python()` mặc định | 82 (+10 ô thừa) | `d2_basic/B2_試薬マスタ`: bảng bắt đầu ở B1, mặc định bỏ cột A và dòng trống đầu |
| Cờ dòng / cột ẩn | công cụ không hỗ trợ | calamine, pandas | | |
| Trạng thái sheet ẩn | công cụ không hỗ trợ | pandas | | |
| Chuỗi định dạng số, chữ hiển thị | công cụ không hỗ trợ | calamine, pandas (openpyxl có chuỗi nhưng không áp) | | |
| Mở `.xls` | công cụ không hỗ trợ | openpyxl, pandas+openpyxl | 1.685 ô | |

Không ô nào thuộc loại "dữ liệu nguồn" ngoài các ô đã loại khỏi mẫu số (xem Phạm vi).

## 8. Điều lần đo thứ nhất chưa kiểm được

Hầu hết ô đều đúng ở cả bốn bộ đọc, nên bộ dev lúc đó chưa phân biệt được nhiều. Các bẫy sau có thật nhưng bộ dev khi
ấy không có ô nào: chữ trùng danh sách NA của pandas, cột lẫn số và chữ, hệ ngày 1904, ngày sát biên 1900, chữ có ký tự
khó, đủ các loại ô lỗi, dòng ẩn do bộ lọc. Mẫu ẩn cũng rất nhỏ (3 sheet, 1 file có dòng ẩn, 1 file có cột ẩn). Lần đo
thứ hai (dưới đây) thêm 10 file bẫy để kiểm các điểm này.

## 9. Lần đo thứ hai: bộ bẫy (`data/excel_fake/d2_traps/`, 10 file, 506 ô)

Tiêu chí thêm được viết trước khi đo (phụ lục của `reports/d2_excel_readers_rubric.md`). Bộ này do agent phát triển tạo sau lần
đo thứ nhất để thêm bẫy; số vẫn là số dev. Chạy lại cả ba phạm vi: số của phạm vi chính và mở rộng **không đổi** so với
lần đầu.

### Kết quả (ô đúng / 506)

| Bộ đọc | Đúng | Sai | Nguyên nhân của số sai |
|---|---|---|---|
| openpyxl | **505** | 1 | 1 ô ngày có serial 0 ra giờ 00:00 |
| python-calamine (cả 2 cách gọi) | 497 | 9 | 8 ô lỗi mất; 1 ô serial 0 |
| pandas + openpyxl | 488 | 18 | 9 chữ trùng danh sách NA thành NaN; 8 ô lỗi mất; 1 ô serial 0 |
| pandas + calamine | 488 | 18 | như pandas + openpyxl |

### Bẫy nào làm bộ đọc sai, bẫy nào không

| Bẫy | openpyxl | calamine | pandas (2 engine) |
|---|---|---|---|
| Chữ `NA`, `N/A`, `n/a`, `None`, `NULL`, `null`, `nan`, `NaN`, `#N/A` gõ tay (9 ô) | 9 / 9 | 9 / 9 | **0 / 9** (thành NaN) |
| Ô lỗi, đủ 7 loại (8 ô) | 8 / 8 | **0 / 8** (trả rỗng) | **0 / 8** (thành NaN) |
| Ngày serial 0 trong workbook hệ 1904 (ngày 1904-01-01) | sai | sai | sai (cả 4 trả giờ 00:00) |
| Hệ ngày 1904 (23 ô ngày giờ còn lại) | đúng | đúng | đúng |
| Ngày 28/2/1900 và 1/3/1900 (sát biên 1900) | đúng | đúng | đúng |
| Chữ có khoảng trắng đầu / cuối, toàn góc, tab, xuống dòng, 3.000 ký tự, emoji, ký tự ngoài BMP, kana tổ hợp, chữ `=SUM(1,2)`, rich text | đúng | đúng | đúng |
| Số quá 15 chữ số, mã 18–20 chữ số dạng chữ, số thực rất nhỏ / lớn, `0.1+0.2` | đúng | đúng | đúng |
| Cột trộn số / chữ / bool / ngày / ô trống (50 ô) | đúng | đúng | đúng |
| Bảng bắt đầu ở E10, dòng và cột trống giữa bảng, ô lẻ ở xa | đúng | đúng | đúng |
| Số hiển thị khác giá trị lưu (làm tròn), thời lượng quá 24 giờ | đúng | đúng | đúng |

- Cả 4 cách đọc **đều đọc cờ hệ ngày 1904** và đổi ngày đúng. Chỉ ô serial 0 là sai: trong hệ 1904 serial 0 là ngày
  1904-01-01, bộ đọc coi 0 là giờ 00:00.
- **Cột trộn:** pandas giữ kiểu từng ô khi cột là `object` (số 120 vẫn là số, `'1200'` vẫn là chữ). Riêng cột toàn số
  nguyên có ô trống thì pandas đổi cả cột thành số thực (`3` thành `3.0`, ô trống thành NaN); giá trị vẫn bằng nhau nên
  không tính là sai, nhưng kiểu không còn là số nguyên.
- **Bảng bắt đầu ở E10:** cả 5 cách đọc, kể cả `to_python()` mặc định của calamine, đúng địa chỉ. Bẫy này không làm
  lộ lỗi mặc định của calamine vì ô ghi chú ở A1 neo vùng đọc ở A1 (khác file `B2_試薬マスタ` ở lần đo đầu, bảng bắt đầu ở B1).

### Sheet, dòng, cột ẩn (file `A2_改訂履歴_隠し行と隠し列`: 7 dòng ẩn gồm 3 dòng do bộ lọc, 3 cột ẩn, 1 sheet ẩn, 1 sheet very hidden)

| Bộ đọc | Trạng thái 2 sheet ẩn | Tập dòng ẩn đúng | Tập cột ẩn đúng |
|---|---|---|---|
| openpyxl | 2 / 2 (`hidden`, `veryHidden`) | đúng (7 dòng, kể cả dòng ẩn do bộ lọc) | đúng (3 cột) |
| python-calamine | 2 / 2 | không hỗ trợ | không hỗ trợ |
| pandas | không hỗ trợ | không hỗ trợ | không hỗ trợ |

Mọi bộ đọc trả giá trị của dòng, cột, sheet ẩn như ô thường (cả 147 ô của file này đều đúng ở cả 4 cách đọc).

### Nguyên nhân của mọi ô sai trong bộ bẫy

| Nguyên nhân | Loại | Bộ đọc | Số ô |
|---|---|---|---|
| `pandas_default_na` (chữ thuộc danh sách NA mặc định của pandas bị đổi thành NaN) | công cụ đọc sai (cấu hình mặc định) | 2 cách pandas | 9 mỗi cách |
| `error_lost` (ô lỗi mất) | công cụ đọc sai | calamine (trả rỗng), 2 cách pandas (NaN) | 8 mỗi bộ đọc |
| `date_serial_zero_as_time` (serial 0 là ngày 1904-01-01 nhưng bộ đọc trả giờ 00:00) | công cụ đọc sai | cả 5 cách đọc | 1 mỗi bộ đọc |

Không còn ô nào "chưa rõ nguyên nhân".

### Hai chỗ sửa trong lúc đo bẫy (ghi trong phụ lục tiêu chí)

- Đáp án `datetime` lúc 00:00:00 mà python-calamine trả `date` được tính là **đúng** (tiêu chí vốn coi datetime nửa đêm là
  date); trước khi sửa code đếm là sai.
- Mã nguyên nhân thêm `date_serial_zero_as_time`.

### Khác biệt LibreOffice / Excel đã chấp nhận khi kiểm đáp án bộ bẫy

3 dòng, in ra khi sinh file: ngày serial 59 (28/2/1900) LibreOffice hiện lùi một ngày so với Excel; công thức `=#REF!`
LibreOffice hiện `#NAME?`; `SQRT(-1)` LibreOffice hiện `Err:502`. Đáp án ghi chữ Excel hiện.

## 10. Kết luận sau hai lần đo (số dev)

- **Giá trị cơ bản:** cả 4 cách đọc đúng ở phần lớn bẫy: số lớn, ký tự khó, cột trộn, bảng lệch, hệ ngày 1904, ngày sát
  biên 1900. số ô sai trên phạm vi chính (2.928 ô) và bẫy (506 ô): python-calamine (`skip_empty_area=False`) 0 và 9,
  openpyxl 12 và 1, pandas 12 và 18 (engine openpyxl), 0 và 18 (engine calamine). Nguyên nhân ở điểm dưới.
- **Ba điểm có thể làm mất hoặc đổi dữ liệu:**
  1. **pandas** đổi chữ trùng danh sách NA thành NaN (9/9 ô) và đổi ô lỗi thành NaN. Không nên dùng làm lớp đọc thô với cấu hình mặc định.
  2. **calamine** trả rỗng cho ô lỗi (8/8) và cho ngày serial 0.
  3. **openpyxl** không biết định dạng ngày mã 58 (令和…) nên trả số seri (14 ô trên phạm vi chính và mở rộng).
- **Tổ hợp phù hợp theo dữ liệu hiện có:** python-calamine (`skip_empty_area=False`) cho giá trị và ngày, bổ sung openpyxl cho ô
  lỗi, cờ ẩn của dòng / cột / sheet, chuỗi định dạng số. Cả hai đều không cho chữ hiển thị.
- **Còn lại:** mẫu ẩn nhỏ (bộ bẫy có thêm 1 file dòng / cột ẩn, nên tổng là 2 file có dòng ẩn); bộ bẫy do agent tạo nên bẫy
  nào agent không nghĩ tới thì không có trong bộ. Cần chạy lại một lần trên holdout (file của công ty khác) với code đã khoá.
