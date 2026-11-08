# Bước 4: Chấm parser Excel (`ingest/excel.py`) trên bộ usedpc_en

Phạm vi: chỉ lớp 1 (parser, không LLM). 8 file xlsx trong `data/raw/usedpc_en/`, 34 sheet, 44 bảng trong answer key.
Dữ liệu chấm: `out/ir_usedpc_en/*.ir.json` (nguồn chính), `.md` chỉ để xem rendering. Đối chiếu từng ô với openpyxl. Không sửa code, không sửa dữ liệu.
Quan hệ giữa các file và câu trả lời cho yêu cầu khách: **N/A** (không phải việc của parser, không chấm).

## Điểm tổng

| # | Hạng mục | Kết quả |
|---|---|---|
| 0 | Độ trung thực ô (giá trị, công thức, giá trị cache, ẩn dòng/cột, comment, merge, trạng thái sheet) | **5250/5250 ô** khớp, 0 lệch. Merge 138/138. Trạng thái sheet 34/34 (7 sheet ẩn). Comment 6/6 (mất tên tác giả, F9) |
| 1 | Bảng: đúng vùng / đúng header / đúng loại dòng | Vùng **39/44**. Header **37/44** (header 2 dòng gộp: 2/3). Dòng section **13/17**, dòng subtotal/total **14/23**, dòng ghi chú trong bảng **0/7**, dòng trống đúng hết |
| 2 | Nhiều bảng trên một sheet (cạnh nhau, chồng nhau) | Tách đúng **7/8** sheet (sai: `lists`). Tách thừa 2 bảng đơn (Laptops bảng giá thành 4 khối, Calculator thành 2) |
| 3 | Ô gộp dọc (nhãn model gộp qua nhiều dòng grade) | **12/12** dòng con ở Desktops có `merged_from` trỏ về ô gốc (A, B, C, G; H khi ô gốc có chữ). F5 đã sửa |
| 4 | Cũ / hiện tại: sheet ẩn, dòng ẩn, cột ẩn, dòng trùng mã bị ẩn | Sheet ẩn **7/7**, dòng ẩn **5/5** (gồm dòng trùng mã Options 6), cột ẩn **3/3**. Bảng khuyến mãi đã hết hạn giữ caption "ENDED". Nhóm outline không được ghi (N7) |
| 5 | Giá trị lộn xộn | Giữ nguyên gốc **100%** (`'369'`, `free`, `12/unit`, `8G`, `88%`, `from 90`, ngày dạng chữ). Có hint **4/42** trường hợp hợp lý (chỉ số thuần) |
| 6 | Công thức | Giữ **968/968**. Tham chiếu chéo sheet thấy được trong 292 ô. Defined name **0/1** (`VAT` mất). Ô gõ đè lên cột công thức phát hiện được 3/3 (I22, G18, F20: `formula=null` giữa các ô có công thức). Cache `""`: **257/257** đúng, 0 ô `uncached`. F3 đã sửa |
| 7 | Quy tắc viết bằng chữ | 85 quy tắc: giữ toàn văn + địa chỉ **85/85**. Được nhận là Note **0/85**. Nằm đúng trong bảng của nó (caption, ô trong dòng, bảng quy tắc) **36/85**; nằm trong bảng nhưng sai loại dòng 7; khối riêng, không liên kết bảng 42 |

So với bước 3: F1 không xuất hiện (header báo giá dòng 13 đều tìm được), F3 và F5 đã sửa, F7 không áp dụng (không có 方眼紙).

## Lỗi theo nhóm chung (xếp theo mức ảnh hưởng)

Loại: **(a)** mất giá trị hoặc sai mà không báo; **(b)** chỉ sai cấu trúc / cờ, giá trị vẫn còn trong ô.

| ID | Nhóm lỗi (chung) | Nơi xảy ra | Loại | Cũ/mới |
|---|---|---|---|---|
| N1 | **Hai bảng cạnh nhau cao khác nhau → khối lấy chiều cao của cả dải dòng.** Khối bắt đầu bằng dòng trống (trong cột của nó) nên vòng dò header dừng ngay → mất header, dòng header thành `data` | Buyback `Laptops` A1:H25 (header 2 dòng 4–5 bị mất, `columns` rỗng) và J1:M25 (header J4 thành data). Cũng làm khối kéo dài thừa: St Anne J13:N33, Options H15:L22 | b | mới |
| F4 | **Bảng bị dòng trống cắt; nhóm sau bắt đầu bằng dòng section (không phải số) nên không được nối lại → mất header** | Bảng giá `Laptops`: B14:L18, B20:L23, B25:L26 không có header; dòng section 14/20/25 thành caption | b | giống F4 |
| N2 | **Chỉ nhận ghi chú theo dấu tiếng Nhật (※, 注, 備考).** Quy tắc tiếng Anh ("1)", "NB:", câu thường) không bao giờ thành Note, không liên kết bảng. Dòng quy tắc trong bảng bị gán `section`/`data`/`summary`; dòng chỉ có chữ không nằm ở cột đầu bị gán `data` | Trong bảng: Options B12, H13, H20, H21 (section), Buyback J14 (section), Quote D34 (data), Hartwell D38 (summary), Hartwell D16 `Options & services:` (data, đúng là section). Ngoài bảng, không liên kết: Laptops B29:B32, Labour A14:A20, Bulk F6:F10, Desktops A24:A25, điều khoản báo giá B41:B44 (thành "bảng" giả, 4 file), Read me A4:B6 (thành "bảng") | b | mới |
| N3 | **Defined name không có trong IR** (Workbook chỉ có source, kind, sheets). Công thức dùng tên nhưng không biết tên trỏ đi đâu | `VAT` = `'Read me'!$C$8`, dùng trong Desktops F5:F22 (18 ô) | a | mới |
| F2 | **Nhãn tổng không khớp đúng danh sách từ khóa → không phải `total`** | Parts B11/B19/B24/B34 `Subtotal screens…` → data. Quote F37 `TOTAL incl. VAT` → summary (4 file). Priya F45 `AMOUNT TO PAY` → data | b | giống F2 |
| N4 | **Danh sách giá trị không có header (toàn chữ) → 3 dòng đầu bị lấy làm header**; các danh sách nằm sát cột nhau bị gộp; danh sách 1 cột thành `text` | Price list `lists` A1:B4 (header = `A / B / C`, 2 danh sách gộp). Stock `dropdowns` A1:C6. Template `Lists` A1:A8 (text) | b | mới |
| F6 | **Form nhãn–giá trị bị đọc thành bảng, giá trị thành tên cột** | Calculator B3:C5 (header `H-840G5 / B`), B7:D15. Quote A7:D11 (header = số báo giá, tên khách; 3 file), F7:G11. Bulk discount B13:C15 | b | giống F6 |
| N5 | **`number_hint` chỉ nhận số thuần (mẫu ¥/円)**, không nhận %, "N/đơn vị", "from N" | Stock J (31 ô `88%`…), Options J19/K19 `12/unit`, `10/unit`, Labour D9/E9 `from 90`/`from 70` | b | mới |
| N6 | **Khối chồng lên nhau**: khi nối phần dưới vào bảng, các mảnh khác cùng dòng vẫn thành khối riêng nằm trong vùng bảng → một ô thuộc 2 khối | Labour A11 (trong A4:F11; dòng 11 "hourly rate" bị nối vào bảng), Parts B36 (trong A4:K36), Hartwell D35:D38 (trong A13:H38) | b | mới |
| F8 | **File md không hiện màu, fill, định dạng số** (JSON có) | Ô nhập màu vàng FFF2CC Calculator C3:C13. Options J5:J6 hiện `0.08`/`0.14` (định dạng `0%`) cạnh số tiền trong cùng cột | b | giống F8 |
| N7 | Lỗi nhỏ: nhóm outline (16 nhóm dòng) và data validation (Stock I/L → `dropdowns`) không có trong IR; `Row` không có cờ ẩn (chỉ ô có) | Laptops, Buyback Laptops, Parts, Repair menu; Stock | b | mới |
| F9 | Lỗi nhỏ: mất tên tác giả comment; ngày dạng chữ không có hint | 6 comment (Tom, Linh, Minh). Read me C24, Price changes A5/A16, Buyback Desktops A2 | b | giống F9 |

## Kết luận

1. Giữ dữ liệu gần như hoàn hảo: 5250/5250 ô, 968 công thức, mọi cờ ẩn đều đúng; lỗi loại (a) duy nhất là mất defined name (N3).
2. Lỗi cấu trúc nặng nhất là mất header khi bảng cạnh nhau cao khác nhau (N1) hoặc bị dòng trống + section cắt (F4); nhãn tổng (F2) và form (F6) vẫn như bước 3.
3. Quy tắc viết bằng chữ tiếng Anh không được nhận là ghi chú và không liên kết bảng (N2: 0/85), nên lớp sau phải tự tìm quy tắc.
