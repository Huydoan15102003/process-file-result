# D3: tiêu chí chấm bộ đọc Excel (viết trước khi chạy, 2026-11-18)

Mục tiêu: đo **mức độ extraction thực tế** của openpyxl, pandas, python-calamine, không chỉ "mở được file".
Tiêu chí, nguồn đúng và cách tính dưới đây được chốt **trước khi** chạy đánh giá. Không sửa sau khi đã xem kết quả;
nếu phải sửa thì ghi rõ lý do ở báo cáo.

## Dữ liệu

- 9 file `~/Downloads/estimate10_xlsx/Estimate_01..09.xlsx`. **Đây là bộ dev** (đã soi trong các phiên trước):
  số đo chỉ là số dev, không phải số báo cho PM.
- Bản PDF in từ cùng báo giá: `~/Downloads/estimate10_src/*.pdf` (tên file PDF không khớp số thứ tự xlsx; ghép
  mỗi xlsx với PDF có nhiều số khác 0 trùng nhất).
- Bộ holdout (file của công ty / ngành khác, chưa mở) **chưa có**; khi có thì chạy lại một lần với code đã khoá.

## Bộ đọc được chấm (cấu hình chốt trước)

| Tên | Cách gọi |
|---|---|
| openpyxl | `load_workbook(data_only=True)` lấy giá trị; `load_workbook()` lấy công thức; ô gộp, vùng in, ẩn từ API của nó |
| pandas + openpyxl | `pd.read_excel(f, sheet_name=None, header=None, engine="openpyxl")` |
| pandas + calamine | `pd.read_excel(f, sheet_name=None, header=None, engine="calamine")` |
| python-calamine | `CalamineWorkbook.from_path(f)`, `to_python(skip_empty_area=False)`, `merged_cell_ranges`, `sheets_metadata` |

`header=None` để pandas không lấy dòng 1 làm tên cột (cấu hình công bằng nhất cho sheet không phải bảng dữ liệu).

## Nguồn đúng (không dùng chung code với 3 bộ đọc)

1. **XML của file** (zip + ElementTree, tự đọc): số ô có công thức (`<f>`), ô gộp (`<mergeCell>`), dòng/cột ẩn,
   vùng in (`_xlnm.Print_Area`), text box (`txBody` trong drawing), ô lỗi (`t="e"`), số sheet và trạng thái ẩn.
2. **LibreOffice** mở file, xuất từng ô **như hiển thị** (CSV, tiếng Nhật): chữ, số, ngày đúng như người xem thấy.
3. **Lớp chữ PDF** của bản in: xác nhận lại giá trị LibreOffice cho các ô nằm trong vùng in.

Ô tham chiếu = ô LibreOffice hiển thị không rỗng. Ô in ra (trong vùng in) mà giá trị LibreOffice có trong PDF thì
ghi là "đã xác nhận bằng PDF"; báo riêng tỷ lệ này. Ô LibreOffice và PDF không khớp được liệt kê để người xem.

## Tiêu chí 1: độ chính xác giá trị (từng ô, đúng địa chỉ)

So giá trị bộ đọc trả về **tại đúng địa chỉ ô** với giá trị hiển thị của LibreOffice:

- **Số** (chữ hiển thị đọc được thành số sau khi bỏ ¥ ￥ \ dấu phẩy, khoảng trắng; % chia 100): đúng nếu bộ đọc trả về
  một số bằng nó sau khi làm tròn tới số chữ số thập phân đang hiển thị.
- **Ngày** (chữ hiển thị khớp một trong các mẫu: `YYYY年M月D日`, niên hiệu `令和/平成N年M月D日`, `YYYY/M/D`,
  `YYYY-M-D`, `M/D/YYYY`, có thể kèm thứ): đúng nếu bộ đọc trả về kiểu ngày cùng năm–tháng–ngày. Trả về số seri
  đúng ngày nhưng mất kiểu ngày tính là **sai kiểu**, đếm riêng.
- **Chữ**: đúng nếu bằng nhau sau chuẩn hoá NFKC và gộp khoảng trắng.
- Không có giá trị tại địa chỉ đó: **thiếu**.

Báo: tỷ lệ đúng theo từng loại (số / ngày / chữ), số ô thiếu, số ô sai, cho tất cả ô và cho riêng ô đã xác nhận
bằng PDF. Nếu bộ đọc cắt mất dòng/cột trống ở đầu (địa chỉ lệch), báo cả điểm theo địa chỉ gốc lẫn điểm sau khi dời
cho khớp nhất, và ghi là "không giữ địa chỉ gốc".

## Tiêu chí 2: dùng thẳng để hiển thị

Tỷ lệ ô mà `str(giá trị bộ đọc)` **giống hệt** chữ hiển thị (ví dụ `29800` so với `¥29,800`). Đo bộ đọc có cho ra
"cái người xem thấy" hay chỉ giá trị gốc.

## Tiêu chí 3: lấy đủ thông tin ngoài giá trị (so với XML)

Mỗi mục: có / không, và nếu có thì số lấy được so với số trong XML: công thức, ô gộp, dòng ẩn, cột ẩn, vùng in,
định dạng số, text box, ô lỗi (biểu diễn ra sao), sheet ẩn. File `.xls` cũ: thử trên một bản Estimate_05 do
LibreOffice lưu lại thành `.xls` (chỉ kiểm mở được và giá trị khớp; bộ này không có `.xls` thật).

## Tiêu chí 4: cấu trúc bảng

Có / không có chức năng tách bảng trong sheet. Không chấm điểm (đã biết là không có; ghi nhận).

## Tiêu chí 5: tốc độ, giấy phép

Thời gian đọc một file (trung vị của 3 lần, cả 9 file), giấy phép của gói.

## Không làm

Không chọn bên "đúng hơn" bằng luật riêng khi các nguồn lệch nhau; liệt kê để người xem. Không bỏ file khó khỏi bộ.
