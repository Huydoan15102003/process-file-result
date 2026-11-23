# Bộ Excel giả: các định dạng file (D2 / D3)

Sinh bằng `bench/make_excel_fake_formats.py` từ 16 file chính ở `data/excel_fake/core/` (`bench/make_excel_fake.py`). **Dev**: do agent phát triển tạo, dữ liệu bịa. Mỗi file có đáp án `<tên file đầy đủ>.json` (vd `B2_顧客リスト.xls.json`): là bản sao đáp án của file nguồn, đã chỉnh theo những gì định dạng này thật sự giữ (đọc lại file để xác nhận, không suy đoán), cộng thêm `source_file`, `format`, `plan_days`, `format_notes`, `tool_notes` (hành vi QUAN SÁT ĐƯỢC của openpyxl, pandas, python-calamine, xlrd trên chính file đó) và `source_tool_notes` (ghi chú của file nguồn).

Lưu ý: file .xls / .xlsx 'lưu lại' do **LibreOffice** ghi, không phải Excel thật.

Không làm (ngoài kế hoạch 10 ngày): file có mật khẩu, CSV, .ods.

Chạy: `.venv/bin/python -m bench.make_excel_fake_formats data/excel_fake/formats --check`

## Danh sách file

| File | Định dạng | Nguồn | Ngày | Mất / đổi so với nguồn (đã kiểm) |
|---|---|---|---|---|
| `A3_コーヒーマシンお手入れガイド.xls` | xls (BIFF8, Excel 97–2003) | A3_コーヒーマシンお手入れガイド.xlsx | D2, D3 | Giữ được (đọc lại xác nhận): 18 vùng gộp, 2 comment. |
| `B2_顧客リスト.xls` | xls (BIFF8, Excel 97–2003) | B2_顧客リスト.xlsx | D2, D3 | định dạng ngày dựng sẵn 58 thành định dạng tự khai báo [$-1030411]ggge\年mm\月dd\日: 12 ô (vd ['顧客一覧!E5', '顧客一覧!E6', '顧客一覧!E7', '顧客一覧!E8']). giá trị bool lưu thành công thức =TRUE(): 10 ô (vd ['顧客一覧!H5', '顧客一覧!H6', '顧客一覧!H7', '顧客一覧!H9']). giá trị bool lưu thành công thức =FALSE(): 2 ô (vd ['顧客一覧!H8', '顧客一覧!H13']). |
| `B4_アパレル在庫表.xls` | xls (BIFF8, Excel 97–2003) | B4_アパレル在庫表.xlsx | D2, D3 | công thức bị thay bằng hằng lỗi #N/A (giá trị đã lưu vẫn còn): 35 ô (vd ['在庫!G4', '在庫!K4', '在庫!L4', '在庫!G5']). 1 công thức được ghi lại khác chữ so với gốc (xem `formula_in_file`), vd 価格改定!C4: =VLOOKUP(A4,在庫表[[SKU]:[単価]],5,FALSE) → =NA(). 「在庫」: mất Excel Table ['在庫表'] (vùng dữ liệu còn, không còn tên bảng / dòng tổng kiểu Table / structured reference). |
| `C4_空調保守見積書_方眼紙.xls` | xls (BIFF8, Excel 97–2003) | C4_空調保守見積書_方眼紙.xlsx | D2, D3 | định dạng ngày dựng sẵn 58 thành định dạng tự khai báo [$-1030411]ggge\年mm\月dd\日: 1 ô (vd ['御見積書!AG5']). công thức không có giá trị lưu → LibreOffice tính và lưu giá trị khi ghi file: 1 ô (vd ['御見積書!BG31']). Tên do bộ ghi file tự thêm: ['Print_Area', '_xlnm.Print_Area']. |
| `D3_学習塾料金と割引.xls` | xls (BIFF8, Excel 97–2003) | D3_学習塾料金と割引.xlsx | D2, D3 | giá trị bool lưu thành công thức =TRUE(): 4 ô (vd ['計算!D2', '計算!E2', '計算!E3', '計算!D4']). giá trị bool lưu thành công thức =FALSE(): 4 ô (vd ['計算!D3', '計算!E4', '計算!D5', '計算!E5']). Giữ được (đọc lại xác nhận): 8 vùng gộp, 1 comment, 1 sheet ẩn, 20 ô công thức. |
| `D4_家具製作見積ルールブック.xls` | xls (BIFF8, Excel 97–2003) | D4_家具製作見積ルールブック.xlsx | D2, D3 | Tên do bộ ghi file tự thêm: ['Print_Area', '_xlnm.Print_Area']. Giữ được (đọc lại xác nhận): 5 vùng gộp, 1 text box, 1 ảnh, 1 data validation, 4 dòng ẩn, 9 ô công thức. |
| `F1_店舗別日次売上_300列.xlsx` | xlsx (xlsxwriter) | — | D2 | File nguồn mới (không có trong 16 file chính), chỉ để làm bản .xls vượt giới hạn BIFF8. |
| `F1_店舗別日次売上_300列.xls` | xls (BIFF8, Excel 97–2003) | F1_店舗別日次売上_300列.xlsx | D2, D3 | Công thức 合計 =SUM(C3:KP3) … bị LibreOffice ghi vào .xls với chỉ số cột cắt còn 8 bit (cột 302 'KP' → 46 'AT'): đọc lại thành =SUM(C3:AT3). Giá trị đã lưu vẫn là tổng 300 ngày, tính lại chỉ ra tổng 44 ngày, không có báo lỗi. =SUM(B2:B70000) thành =SUM(#REF!). Đây là hành vi của bộ ghi LibreOffice; Excel lưu .xls sẽ cảnh báo mất dữ liệu. Mất 296 ô nằm ngoài giới hạn 65536 dòng × 256 cột (vd ['日次売上!IW2', '日次売上!IX2', '日次 |
| `D2_配送料ルール.xlsm` | xlsm (xlsx + VBA) | D2_配送料ルール.xlsx | D2, D3 | Cùng nội dung ô với file gốc (dựng lại bằng chính hàm builder và xlsxwriter), thêm xl/vbaProject.bin. vbaProject.bin do LibreOffice ghi (chế độ tương thích VBA, xuất module Basic thành VBA), sau đó gắn vào file bằng xlsxwriter add_vba_project; KHÔNG phải Excel ghi. Chưa mở được bằng Excel thật để kiểm macro chạy. Module: ThisWorkbook, Sheet1–Sheet3 (module tài liệu, rỗng) và Module1 (hàm ShippingFee, Sub ShowRuleVers |
| `B4_アパレル在庫表_lo-roundtrip.xlsx` | xlsx (LibreOffice lưu lại) | B4_アパレル在庫表.xlsx | D2, D3 | Mở file gốc (xlsxwriter) bằng LibreOffice rồi lưu lại thành .xlsx ('Calc MS Excel 2007 XML'), không tính lại. Gần với 'file do một bộ office ghi', nhưng KHÔNG giống Excel thật (Excel ghi styles, calcChain, công thức dùng chung theo cách riêng). application: xlsxwriter 'Microsoft Excel' → LibreOffice 'LibreOffice/26.2.7.3$Linux_X86_64 LibreOffice_project/08dfbf04dcac895fc3a8d30dbf5a00de1b9dda5e'. cellXfs: xlsxwriter 7 |
| `C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx` | xlsx (LibreOffice lưu lại) | C4_空調保守見積書_方眼紙.xlsx | D2, D3 | Mở file gốc (xlsxwriter) bằng LibreOffice rồi lưu lại thành .xlsx ('Calc MS Excel 2007 XML'), không tính lại. Gần với 'file do một bộ office ghi', nhưng KHÔNG giống Excel thật (Excel ghi styles, calcChain, công thức dùng chung theo cách riêng). application: xlsxwriter 'Microsoft Excel' → LibreOffice 'LibreOffice/26.2.7.3$Linux_X86_64 LibreOffice_project/08dfbf04dcac895fc3a8d30dbf5a00de1b9dda5e'. fullCalcOnLoad: xlsxw |

## Định dạng chưa làm được

- **xlsb (Excel Binary Workbook)**: Không có công cụ nào ở đây GHI được .xlsb: LibreOffice 26.2 chỉ có bộ lọc nhập 'Calc MS Excel 2007 Binary' (--convert-to xlsb báo 'no export filter'; chỉ định thẳng bộ lọc thì lỗi lưu 0x81a); openpyxl, xlsxwriter không hỗ trợ; pyxlsb / python-calamine chỉ đọc. Cần: Excel thật (Windows / Mac: Lưu thành 'Excel Binary Workbook') để lưu vài file chính thành .xlsb, rồi đo python-calamine (đọc được xlsb) và pandas engine='calamine' / 'pyxlsb'. Thư viện thương mại (Aspose.Cells) cũng ghi được nhưng không dùng ở đây.
- **xls / xlsx do Excel thật ghi**: Mọi file ở đây do xlsxwriter hoặc LibreOffice ghi. Excel ghi khác: calcChain, công thức dùng chung, styles, định dạng 58 giữ nguyên số dựng sẵn, bool là kiểu riêng trong .xls. Cần: Mở các file chính bằng Excel, lưu lại (.xlsx, .xls, .xlsm) để có bản 'Excel ghi' thật.

## Chi tiết từng file

### A3_コーヒーマシンお手入れガイド.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- Giữ được (đọc lại xác nhận): 18 vùng gộp, 2 comment.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['お手入れ', 'トラブル対応'].
- xlrd 2.0.2: mở được; sheet ['お手入れ', 'トラブル対応'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(19, 4), (5, 4)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 2 sheet (kích thước [(19, 4), (5, 4)]); không báo sheet ẩn.

### B2_顧客リスト.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- định dạng ngày dựng sẵn 58 thành định dạng tự khai báo [$-1030411]ggge\年mm\月dd\日: 12 ô (vd ['顧客一覧!E5', '顧客一覧!E6', '顧客一覧!E7', '顧客一覧!E8']).
- giá trị bool lưu thành công thức =TRUE(): 10 ô (vd ['顧客一覧!H5', '顧客一覧!H6', '顧客一覧!H7', '顧客一覧!H9']).
- giá trị bool lưu thành công thức =FALSE(): 2 ô (vd ['顧客一覧!H8', '顧客一覧!H13']).
- Tên do bộ ghi file tự thêm: ['_FilterDatabase'].
- Giữ được (đọc lại xác nhận): 1 sheet ẩn, 1 cột ẩn, 12 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['顧客一覧', '取引停止(ẩn)'].
- xlrd 2.0.2: mở được; sheet ['顧客一覧', '取引停止'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(16, 10), (3, 4)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 2 sheet (kích thước [(16, 10), (3, 4)]); không báo sheet ẩn.
- Ô 顧客一覧!A5 (zero-padded): calamine 101; xlrd 101.0.
- Ô 顧客一覧!E5 (date [$-1030411]ggge\年mm\月dd\日): calamine datetime.date(2024, 8, 19); xlrd 45523.0.
- Ô 顧客一覧!F5 (date [$-411]ggge"年"m"月"d"日"): calamine datetime.date(2025, 11, 5); xlrd 45966.0.
- Ô 顧客一覧!H5 (bool): calamine True; xlrd 1.
- Ô 顧客一覧!E6 (đổi: định dạng ngày dựng sẵn 58 thành định dạng tự): calamine datetime.date(2025, 5, 1); xlrd 45778.0.
- Ô 顧客一覧!H6 (đổi: giá trị bool lưu thành công thức =TRUE()): calamine True; xlrd 1.
- Ô 顧客一覧!H8 (đổi: giá trị bool lưu thành công thức =FALSE()): calamine False; xlrd 0.

### B4_アパレル在庫表.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- công thức bị thay bằng hằng lỗi #N/A (giá trị đã lưu vẫn còn): 35 ô (vd ['在庫!G4', '在庫!K4', '在庫!L4', '在庫!G5']).
- 1 công thức được ghi lại khác chữ so với gốc (xem `formula_in_file`), vd 価格改定!C4: =VLOOKUP(A4,在庫表[[SKU]:[単価]],5,FALSE) → =NA().
- 「在庫」: mất Excel Table ['在庫表'] (vùng dữ liệu còn, không còn tên bảng / dòng tổng kiểu Table / structured reference).
- Tên do bộ ghi file tự thêm: ['_xlfn.SUMIFS'].
- Giữ được (đọc lại xác nhận): 1 data validation, 36 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['在庫', '価格改定'].
- xlrd 2.0.2: mở được; sheet ['在庫', '価格改定'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(28, 12), (5, 3)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 2 sheet (kích thước [(28, 12), (5, 3)]); không báo sheet ẩn.
- Ô 在庫!G4 (đổi: công thức bị thay bằng hằng lỗi #N/A): calamine 29850.0; xlrd 29850.0.
- Ô 価格改定!C4 (error): calamine ''; xlrd 42 (mã lỗi BIFF = #N/A).

### C4_空調保守見積書_方眼紙.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- định dạng ngày dựng sẵn 58 thành định dạng tự khai báo [$-1030411]ggge\年mm\月dd\日: 1 ô (vd ['御見積書!AG5']).
- công thức không có giá trị lưu → LibreOffice tính và lưu giá trị khi ghi file: 1 ô (vd ['御見積書!BG31']).
- Tên do bộ ghi file tự thêm: ['Print_Area', '_xlnm.Print_Area'].
- Giữ được (đọc lại xác nhận): 177 vùng gộp, 1 comment, 1 text box, 1 ảnh, 66 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['御見積書'].
- xlrd 2.0.2: mở được; sheet ['御見積書'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 1 sheet (kích thước [(41, 59)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 1 sheet (kích thước [(41, 59)]); không báo sheet ẩn.
- Ô 御見積書!AG5 (date [$-1030411]ggge\年mm\月dd\日): calamine datetime.date(2025, 11, 14); xlrd 45975.0.
- Ô 御見積書!BG28 (error): calamine ''; xlrd 7 (mã lỗi BIFF = #DIV/0!).
- Ô 御見積書!BG31 (đổi: công thức không có giá trị lưu → LibreOffice ): calamine 0.3998929336188437; xlrd 0.3998929336188437.

### D3_学習塾料金と割引.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- giá trị bool lưu thành công thức =TRUE(): 4 ô (vd ['計算!D2', '計算!E2', '計算!E3', '計算!D4']).
- giá trị bool lưu thành công thức =FALSE(): 4 ô (vd ['計算!D3', '計算!E4', '計算!D5', '計算!E5']).
- Giữ được (đọc lại xác nhận): 8 vùng gộp, 1 comment, 1 sheet ẩn, 20 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['月謝', '割引', '_lookup(ẩn)', '計算'].
- xlrd 2.0.2: mở được; sheet ['月謝', '割引', '_lookup', '計算'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 4 sheet (kích thước [(8, 6), (6, 4), (7, 2), (5, 8)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 4 sheet (kích thước [(8, 6), (6, 4), (7, 2), (5, 8)]); không báo sheet ẩn.
- Ô 計算!D2 (bool): calamine True; xlrd 1.
- Ô 計算!E2 (đổi: giá trị bool lưu thành công thức =TRUE()): calamine True; xlrd 1.
- Ô 計算!D3 (đổi: giá trị bool lưu thành công thức =FALSE()): calamine False; xlrd 0.

### D4_家具製作見積ルールブック.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- Tên do bộ ghi file tự thêm: ['Print_Area', '_xlnm.Print_Area'].
- Giữ được (đọc lại xác nhận): 5 vùng gộp, 1 text box, 1 ảnh, 1 data validation, 4 dòng ẩn, 9 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['ルールブック'].
- xlrd 2.0.2: mở được; sheet ['ルールブック'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 1 sheet (kích thước [(30, 11)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 1 sheet (kích thước [(30, 11)]); không báo sheet ẩn.

### F1_店舗別日次売上_300列.xlsx (xlsx (xlsxwriter))

Định dạng làm mất / đổi:

- File nguồn mới (không có trong 16 file chính), chỉ để làm bản .xls vượt giới hạn BIFF8.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: mở được; sheet ['日次売上', '大量行'].
- python-calamine 0.9.1: mở được; sheet ['日次売上', '大量行'].
- xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- pandas 3.1.1 engine=openpyxl: đọc được 2 sheet (kích thước [(7, 302), (70000, 5)]); không báo sheet ẩn.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(7, 302), (70000, 5)]); không báo sheet ẩn.
- pandas engine=xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- Ô 日次売上!C2 (date yyyy/mm/dd): openpyxl datetime.datetime(2025, 1, 1, 0, 0); calamine datetime.date(2025, 1, 1).

### F1_店舗別日次売上_300列.xls (xls (BIFF8, Excel 97–2003))

Định dạng làm mất / đổi:

- BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.
- File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).
- Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.
- Công thức 合計 =SUM(C3:KP3) … bị LibreOffice ghi vào .xls với chỉ số cột cắt còn 8 bit (cột 302 'KP' → 46 'AT'): đọc lại thành =SUM(C3:AT3). Giá trị đã lưu vẫn là tổng 300 ngày, tính lại chỉ ra tổng 44 ngày, không có báo lỗi. =SUM(B2:B70000) thành =SUM(#REF!). Đây là hành vi của bộ ghi LibreOffice; Excel lưu .xls sẽ cảnh báo mất dữ liệu.
- Mất 296 ô nằm ngoài giới hạn 65536 dòng × 256 cột (vd ['日次売上!IW2', '日次売上!IX2', '日次売上!IY2']).
- 5 công thức được ghi lại khác chữ so với gốc (xem `formula_in_file`), vd 日次売上!B3: =SUM(C3:KP3) → =SUM(C3:AT3); 日次売上!B4: =SUM(C4:KP4) → =SUM(C4:AT4); 日次売上!B5: =SUM(C5:KP5) → =SUM(C5:AT5).
- Giữ được (đọc lại xác nhận): 260 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: lỗi InvalidFileException: openpyxl does not support the old .xls file format, please use xlrd to read this file, or convert it to the mo.
- python-calamine 0.9.1: mở được; sheet ['日次売上', '大量行'].
- xlrd 2.0.2: mở được; sheet ['日次売上', '大量行'].
- pandas engine=openpyxl: lỗi BadZipFile: File is not a zip file.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(7, 256), (65536, 5)]); không báo sheet ẩn.
- pandas engine=xlrd: pandas 3.1.1 cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).
- pandas 3.1.1 engine=xlrd: đọc được 2 sheet (kích thước [(7, 256), (65536, 5)]); không báo sheet ẩn.
- Ô 日次売上!C2 (date yyyy/mm/dd): calamine datetime.date(2025, 1, 1); xlrd 45658.0.

### D2_配送料ルール.xlsm (xlsm (xlsx + VBA))

Định dạng làm mất / đổi:

- Cùng nội dung ô với file gốc (dựng lại bằng chính hàm builder và xlsxwriter), thêm xl/vbaProject.bin.
- vbaProject.bin do LibreOffice ghi (chế độ tương thích VBA, xuất module Basic thành VBA), sau đó gắn vào file bằng xlsxwriter add_vba_project; KHÔNG phải Excel ghi. Chưa mở được bằng Excel thật để kiểm macro chạy.
- Module: ThisWorkbook, Sheet1–Sheet3 (module tài liệu, rỗng) và Module1 (hàm ShippingFee, Sub ShowRuleVersion). Mã nguồn đọc lại từ file (giải nén MS-OVBA) nằm ở `vba_modules`.
- Macro chứa một quy tắc không có ở chỗ nào khác (giao cuối tuần +500 yên): công cụ chỉ đọc ô sẽ không thấy.
- Hạn chế của bộ ghi LibreOffice đã thấy: ghi code page 0 trong dir stream (Excel thường ghi 932 / 1252); chữ không phải ASCII trong mã nguồn bị hỏng (chỉ giữ byte thấp), nên mã nguồn ở đây chỉ dùng ASCII; dòng 'Option VBASupport 1' bị bỏ; module tài liệu ThisWorkbook dùng VB_Base của worksheet (0{00020820-…}).
- Không ô nào gọi ShippingFee: giá trị và công thức của ô không đổi so với file gốc.
- workbook.xml có codeName="ThisWorkbook" (xlsxwriter đặt khi gắn VBA).

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: mở được; sheet ['送料表', 'ルール', '計算例'].
- python-calamine 0.9.1: mở được; sheet ['送料表', 'ルール', '計算例'].
- xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- pandas 3.1.1 engine=openpyxl: đọc được 3 sheet (kích thước [(8, 5), (6, 2), (5, 6)]); không báo sheet ẩn.
- pandas 3.1.1 engine=calamine: đọc được 3 sheet (kích thước [(8, 5), (6, 2), (5, 6)]); không báo sheet ẩn.
- pandas engine=xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- Ô 計算例!D2 (bool): openpyxl False; calamine False.
- openpyxl keep_vba=True: giữ phần VBA để ghi lại (True), nhưng không đọc / giải mã mã nguồn macro; keep_vba=False sẽ bỏ macro khi lưu.
- pandas / python-calamine: chỉ đọc ô, không có API đọc macro. Muốn lấy mã nguồn cần đọc xl/vbaProject.bin (OLE + nén MS-OVBA), vd oletools/olevba hoặc hàm vba_modules() trong script này.

### B4_アパレル在庫表_lo-roundtrip.xlsx (xlsx (LibreOffice lưu lại))

Định dạng làm mất / đổi:

- Mở file gốc (xlsxwriter) bằng LibreOffice rồi lưu lại thành .xlsx ('Calc MS Excel 2007 XML'), không tính lại. Gần với 'file do một bộ office ghi', nhưng KHÔNG giống Excel thật (Excel ghi styles, calcChain, công thức dùng chung theo cách riêng).
- application: xlsxwriter 'Microsoft Excel' → LibreOffice 'LibreOffice/26.2.7.3$Linux_X86_64 LibreOffice_project/08dfbf04dcac895fc3a8d30dbf5a00de1b9dda5e'.
- cellXfs: xlsxwriter 7 → LibreOffice 9.
- fullCalcOnLoad: xlsxwriter True → LibreOffice False.
- Không đổi: calcChain=False, shared_formulas=0, array_formulas=0, inline_strings=0, table_parts=['xl/tables/table1.xml'], drawing_parts=[].
- Phần trong gói: thêm ['docProps/custom.xml']; bỏ [].
- Định dạng số tự khai báo: ['164: #,##0'] → ['164: General', '165: #,##0'].
- 4 công thức được ghi lại khác chữ so với gốc (xem `formula_in_file`), vd 価格改定!C2: =VLOOKUP(A2,在庫表[[SKU]:[単価]],5,FALSE) → =VLOOKUP(A2,在庫表[[SKU]:[単価]],5,FALSE()); 価格改定!C3: =VLOOKUP(A3,在庫表[[SKU]:[単価]],5,FALSE) → =VLOOKUP(A3,在庫表[[SKU]:[単価]],5,FALSE()); 価格改定!C4: =VLOOKUP(A4,在庫表[[SKU]:[単価]],5,FALSE) → =VLOOKUP(A4,在庫表[[SKU]:[単価]],5,FALSE()).
- Giữ được (đọc lại xác nhận): 1 data validation, 1 Excel Table, 36 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: mở được; sheet ['在庫', '価格改定'].
- python-calamine 0.9.1: mở được; sheet ['在庫', '価格改定'].
- xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- pandas 3.1.1 engine=openpyxl: đọc được 2 sheet (kích thước [(28, 12), (5, 3)]); không báo sheet ẩn.
- pandas 3.1.1 engine=calamine: đọc được 2 sheet (kích thước [(28, 12), (5, 3)]); không báo sheet ẩn.
- pandas engine=xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- Ô 価格改定!C4 (error): openpyxl '#N/A'; calamine ''.

### C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx (xlsx (LibreOffice lưu lại))

Định dạng làm mất / đổi:

- Mở file gốc (xlsxwriter) bằng LibreOffice rồi lưu lại thành .xlsx ('Calc MS Excel 2007 XML'), không tính lại. Gần với 'file do một bộ office ghi', nhưng KHÔNG giống Excel thật (Excel ghi styles, calcChain, công thức dùng chung theo cách riêng).
- application: xlsxwriter 'Microsoft Excel' → LibreOffice 'LibreOffice/26.2.7.3$Linux_X86_64 LibreOffice_project/08dfbf04dcac895fc3a8d30dbf5a00de1b9dda5e'.
- fullCalcOnLoad: xlsxwriter True → LibreOffice False.
- Không đổi: calcChain=False, shared_formulas=0, array_formulas=0, inline_strings=0, table_parts=[], drawing_parts=['xl/drawings/drawing1.xml'].
- Phần trong gói: thêm ['docProps/custom.xml']; bỏ [].
- Định dạng số tự khai báo: ['164: "¥"#,##0;"-¥"#,##0', '165: #,##0', '166: 0.0%'] → ['164: General', '165: [$-1030411]ggge\\年mm\\月dd\\日', '166: \\¥#,##0;"-¥"#,##0', '167: #,##0', '168: 0.0%'].
- định dạng ngày dựng sẵn 58 thành định dạng tự khai báo [$-1030411]ggge\年mm\月dd\日: 1 ô (vd ['御見積書!AG5']).
- công thức không có giá trị lưu → LibreOffice tính và lưu giá trị khi ghi file: 1 ô (vd ['御見積書!BG31']).
- Giữ được (đọc lại xác nhận): 177 vùng gộp, 1 comment, 1 text box, 1 ảnh, 66 ô công thức.

Công cụ (quan sát khi sinh file):

- openpyxl 3.1.5: mở được; sheet ['御見積書'].
- python-calamine 0.9.1: mở được; sheet ['御見積書'].
- xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- pandas 3.1.1 engine=openpyxl: đọc được 1 sheet (kích thước [(41, 59)]); không báo sheet ẩn.
- pandas 3.1.1 engine=calamine: đọc được 1 sheet (kích thước [(41, 59)]); không báo sheet ẩn.
- pandas engine=xlrd: lỗi XLRDError: Excel xlsx file; not supported.
- Ô 御見積書!AG5 (date [$-1030411]ggge\年mm\月dd\日): openpyxl datetime.datetime(2025, 11, 14, 0, 0); calamine datetime.date(2025, 11, 14).
- Ô 御見積書!BG28 (error): openpyxl '#DIV/0!'; calamine ''.
- Ô 御見積書!BG31 (đổi: công thức không có giá trị lưu → LibreOffice ): openpyxl 0.399892933618844; calamine 0.399892933618844.

## Trường thêm trong file đáp án

- Mọi file: `source_file`, `format`, `plan_days`, `format_notes`, `tool_notes`, `source_tool_notes`.
- Ô (`sheets[].cells[]`): `format_change` (định dạng đã đổi gì ở ô này), `formula_in_file` (công thức như đọc lại từ file khi khác gốc), `value_if_recalculated` / `display_if_recalculated` (kết quả khi tính lại nếu khác giá trị đã lưu), `display_libreoffice` (LibreOffice hiện khác Excel), `read_back` (giá trị đọc lại khác).
- `.xlsm`: `vba_modules[]` (tên, loại, mã nguồn đọc lại từ vbaProject.bin).
- `.xlsx` LibreOffice lưu lại: `xml_profile` (so sánh gói XML với bản xlsxwriter).
- `names_added_by_writer`: tên do bộ ghi tự thêm (Print_Area, _FilterDatabase, _xlfn.*).
