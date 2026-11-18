# Vấn đề của các công cụ extract Excel đã thử

Ngày 2026-11-18. Thử trên 9 file báo giá Excel (Estimate_01–09, bộ dev, một mẫu của một công ty). Đầu ra từng công
cụ xem được ở màn hình `/xlsx-tools` (`.venv/bin/python -m ui.server`); số đo độ chính xác ở `reports/d3_excel_readers.md`.

## Ý chính

**Các công cụ extract Excel thông thường không phân biệt được các bảng trong một sheet, vì với chúng cả sheet là
một bảng lớn.**

Excel chỉ lưu **ô** (địa chỉ, giá trị, ô gộp, đường kẻ), không lưu "đây là bảng". Ở báo giá, các ô được dùng như giấy
kẻ để dàn trang: phần đầu, bảng phí tháng, bảng thiết bị, bảng công trình, ô tổng, ghi chú, tất cả nằm trên **cùng
một lưới**, chỉ cách nhau bằng khoảng trống và đường kẻ. Người nhìn thấy nhiều bảng; công cụ chỉ thấy một lưới.

Ví dụ, dòng 29 của Estimate_05, đúng như các công cụ đọc ra, chứa tiêu đề của **4 bảng khác nhau** trên cùng một dòng:

```
A:メーカー D:品名 N:単価 R:数量 T:金額 | Y:内容 AG:単価 AK:数量 AM:金額 | AS:機器 AW:機器原価 BA:数量 BD:原価小計 | BI:工事費 BM:工事原価 BQ:数量 BT:原価小計
└──────── bảng thiết bị ────────┘   └────── bảng công trình ──────┘   └──── giá vốn thiết bị (không in) ────┘   └──── giá vốn công trình (không in) ────┘
```

Không có gì trong file nói rằng ở cột Y bắt đầu một bảng khác. Mỗi ô nhìn thấy (ví dụ "品名") lại là nhiều ô lưới gộp
lại (D29:M29 = 10 cột). Mỗi sheet có 233–429 vùng ô gộp.

## Hai nhóm công cụ, cùng một kết quả

| Nhóm | Công cụ | Làm gì với bảng | Kết quả |
|---|---|---|---|
| **Chỉ đọc ô** | openpyxl, pandas, python-calamine | không tìm bảng; trả cả sheet là một lưới (pandas: một DataFrame) | một "bảng" 63–72 cột, 68–93 dòng mỗi sheet |
| **Đoán bảng bằng hình dạng** | ExStruct, docling, unstructured, markitdown | tìm vùng ô liền nhau, dòng/cột trống, đường kẻ | đoán sai: gộp bảng, cắt vụn bảng, hoặc coi cả sheet là một bảng |

Nhóm thứ hai sai vì báo giá dùng hình dạng để trình bày, không để biểu thị bảng: các bảng nằm sát nhau và chung đường
kẻ (nên bị gộp), giữa các dòng hàng có dòng trống (nên bị cắt), một ô chữ trải qua nhiều cột lưới (nên bị lặp).

## Từng công cụ

### openpyxl (MIT)
- **Ra gì:** từng ô với giá trị đã lưu, công thức, định dạng số; danh sách ô gộp; vùng in.
- **Vấn đề:** không có khái niệm bảng, chỉ là danh sách ô. Ngày dùng định dạng ngày dựng sẵn của Excel tiếng Nhật
  (`令和7年11月12日`) ra số seri `45973` (5/9 ô ngày). Không đọc text box (36 cái trong 9 file). Không mở được `.xls`.
- **Tốt:** mọi số và chữ đúng; đủ 943 công thức, 2.768 ô gộp, vùng in.

### pandas `read_excel` (BSD-3)
- **Ra gì:** mỗi sheet một DataFrame (`header=None`), 63–72 cột × 68–93 dòng.
- **Vấn đề:** **cả sheet là một bảng**. Ô trống và phần trong ô gộp thành NaN; với cấu hình mặc định (`header=0`) dòng
  đầu bị lấy làm tên cột, ra `Unnamed: 0, 1, 2…`. Mất công thức, ô gộp, định dạng, vùng in. Giá trị giống engine bên
  dưới (engine openpyxl thì ngày tiếng Nhật thành số seri).
- **Tốt:** đọc nhanh; engine calamine đọc được `.xls`.

### python-calamine (MIT)
- **Ra gì:** giá trị từng ô theo dòng, ô gộp, sheet ẩn/hiện.
- **Vấn đề:** **cả sheet là một lưới**, không tìm bảng (chỉ đọc được "Table" đã định nghĩa sẵn trong Excel, 9 file
  không có). Không có công thức, định dạng, vùng in.
- **Tốt:** mọi giá trị đúng, kể cả ngày tiếng Nhật; nhanh nhất (0,002 giây/file); đọc được `.xls`.

### ExStruct (BSD-3)
- **Ra gì:** JSON gom ô theo dòng, ô gộp (chế độ libreoffice), công thức (bật qua API), text box, vùng in, và
  `table_candidates` (vùng nó đoán là bảng).
- **Vấn đề:** đoán bảng bằng đường kẻ và vùng ô liền nhau. Trên **cả 9 file chỉ ra đúng 1 vùng** (`F11:G14` hoặc
  `F12:G15`): cột dấu `:` và giá trị của phần 件名, không phải bảng nào. ExStruct tự ghi đây chỉ là gợi ý; nó được làm
  để LLM đọc JSON rồi tự hiểu bảng.
- **Tốt:** đầy đủ nhất trong một file, có cả text box; giá trị khớp calamine, LibreOffice và bản PDF.

### docling (MIT), cấu hình mặc định
- **Ra gì:** bảng Markdown và HTML.
- **Vấn đề:** **mỗi cột lưới thành một cột bảng**: bảng rộng 42 cột ở cả 9 file; ô gộp bị chép lại ở mọi cột nó trải
  qua ("品名" 10 lần, "29800" 4 lần); bảng thiết bị và bảng công trình nằm cạnh nhau bị gộp làm một; 14–24 "bảng"
  mỗi file, phần lớn là mảnh vụn.
- **Tốt:** HTML giữ được colspan.

### docling, cấu hình `gap_tolerance=1` (theo bài so sánh trên zenn)
- **Vấn đề:** cho phép khoảng trống 1 ô thì **gộp còn mạnh hơn**: 3–7 bảng mỗi file, bảng lớn nhất tới 78 dòng × 66
  cột, gần bằng cả sheet. Tức là quay về đúng "cả sheet là một bảng".

### unstructured `partition_xlsx(find_subtable=True)` (Apache-2.0)
- **Ra gì:** các phần tử Table / Title / Text, chữ nối thành chuỗi.
- **Vấn đề:** cắt bảng ở dòng trống, mà giữa các dòng hàng có dòng trống, nên **gần như mỗi dòng hàng thành một
  "bảng"**: 22–33 "Table" mỗi file. Số của bảng bán và bảng giá vốn bị trộn trong cùng một chuỗi. Số nguyên có lúc
  thành `12.0`.

### markitdown (MIT)
- **Ra gì:** Markdown, đọc bằng pandas bên trong.
- **Vấn đề:** **mỗi sheet in thành đúng 1 bảng**, cột tên `Unnamed: n`, ô trống thành `NaN`. Khó đọc nhất.

### xlsx2html (MIT)
- Vẽ lại sheet thành HTML (giữ ô gộp, màu) để nhìn. Không tìm bảng; chỉ dùng để xem file gốc.

## Tổng hợp

| Công cụ | Đọc đúng giá trị | Thông tin ngoài giá trị | Tách bảng trong sheet |
|---|---|---|---|
| openpyxl | có (trừ ngày tiếng Nhật) | công thức, ô gộp, vùng in, định dạng | không làm: một lưới |
| pandas | như engine bên dưới | không | không làm: một DataFrame |
| python-calamine | có, cả ngày | ô gộp | không làm: một lưới |
| ExStruct | có (trừ ngày tiếng Nhật) | công thức, ô gộp, text box, vùng in | đoán sai (1 vùng không phải bảng) |
| docling | có | colspan (HTML) | đoán sai (bảng 42 cột, gộp bảng) |
| unstructured | có (12 → 12.0) | không | đoán sai (mỗi dòng một bảng) |
| markitdown | có | không | không làm: một bảng NaN |

## Kết luận

- **Đọc dữ liệu: các công cụ làm tốt.** Mọi số và chữ đúng, đúng địa chỉ ô, khớp với bản in (chi tiết:
  `reports/d3_excel_readers.md`).
- **Tách bảng: không công cụ nào làm được.** Nhóm chỉ đọc ô coi cả sheet là một bảng; nhóm đoán bảng dựa vào hình dạng,
  mà ở báo giá Excel hình dạng chỉ để trình bày, nên đoán sai. Đây là giới hạn chính, không phải do chọn sai công cụ.
- Giới hạn của lần thử: 9 file cùng một mẫu, một công ty. Chưa thử file không kẻ khung, file nhiều sheet, file của
  công ty khác.
