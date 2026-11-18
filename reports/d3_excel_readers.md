# D3: đánh giá extraction của openpyxl, pandas, python-calamine

Chạy 2026-11-18 theo tiêu chí viết trước: `reports/d3_excel_readers_rubric.md`. Script: `bench/eval_xlsx_readers.py`,
kết quả chi tiết từng ô: `out/d3_excel_readers/result.json`. Code trên commit `4986616` cộng các thay đổi chưa commit
của ngày 2026-11-18.

> **Số dev.** 9 file Estimate (một mẫu báo giá của một công ty) đã được soi ở các phiên trước. Số dưới đây cho biết
> bộ đọc làm được gì trên loại file này, không phải số báo cho PM. Cần chạy lại một lần trên bộ holdout của công ty /
> ngành khác (chưa có). Các bộ đọc là chương trình tất định, nên chạy 1 lần không có vấn đề dao động.

Phiên bản: openpyxl 3.1.5 (MIT), pandas 3.1.1 (BSD-3), python-calamine 0.9.1 (MIT). Nguồn đúng: XML của file,
LibreOffice 26.2.7 xuất giá trị như hiển thị (tiếng Nhật), lớp chữ của 9 bản PDF in từ cùng báo giá.

## 1. Độ chính xác giá trị (2.117 ô có chữ, đúng địa chỉ)

10 ô được tách riêng vì **chính file và LibreOffice không khớp**, không tính cho bộ đọc nào:
9 ô công thức mà file lưu kết quả rỗng (LibreOffice tự tính lại ra 0), 1 ô nằm bên trong vùng gộp mà Excel không
hiển thị. Còn lại 2.107 ô:

| Bộ đọc | Số (1.216) | Ngày (9) | Chữ (881) | Ô lỗi `#VALUE!` (1) | Thiếu | Ô in ra, đã xác nhận bằng PDF |
|---|---|---|---|---|---|---|
| openpyxl | 1.216 | **4** (5 ra số seri) | 881 | 1 | 0 | 1.456 / 1.461 |
| pandas + openpyxl | 1.216 | **4** (5 ra số seri) | 881 | 1 | 0 | 1.456 / 1.461 |
| pandas + calamine | 1.216 | 9 | 881 | 1 | 0 | 1.461 / 1.461 |
| python-calamine | 1.216 | 9 | 881 | 1 | 0 | 1.461 / 1.461 |

- Mọi số và chữ đều đúng, đúng địa chỉ ô, với cả 4 cách đọc.
- **Lỗi duy nhất:** 5 ô ngày dùng định dạng ngày dựng sẵn của Excel tiếng Nhật (mã 58, hiển thị `令和7年11月12日`).
  openpyxl không biết mã này nên trả số seri (`45973`); pandas dùng engine openpyxl cũng vậy. calamine nhận đúng là ngày.
- Không bộ nào cắt mất dòng/cột trống ở đầu (`header=None`, `skip_empty_area=False`): địa chỉ giữ nguyên.

## 2. Dùng thẳng để hiển thị

Tỷ lệ ô mà `str(giá trị)` giống hệt chữ người xem thấy: openpyxl 1.327, pandas 1.331, python-calamine 882 trên 2.117.
**Không bộ nào cho ra giá trị như hiển thị**: `29800` thay vì `¥29,800`, ngày là kiểu date chứ không phải `令和7年…`.
Muốn có chữ như hiển thị phải tự áp định dạng số (openpyxl có chuỗi định dạng của ô), hoặc nhờ LibreOffice.

## 3. Thông tin ngoài giá trị (so với XML của 9 file)

| | XML | openpyxl | pandas (cả 2 engine) | python-calamine |
|---|---|---|---|---|
| Công thức | 943 ô | 943 | không | không |
| Ô gộp | 2.768 | 2.768 | không | 2.768 |
| Vùng in | 8 file có | 8 | không | không |
| Định dạng số của ô | có | có | không | không |
| Trạng thái sheet (ẩn/hiện) | 9 | 9 | không | 9 |
| Text box | 36 | **không** | không | không |
| Dòng / cột ẩn | 0 / 0 | có API | không | không |
| File `.xls` cũ (bản LibreOffice lưu lại từ Estimate_05) | | **không mở** | engine openpyxl: không; engine calamine: 234/234 ô khớp | 234/234 ô khớp |

- Dòng/cột ẩn, nhiều sheet, sheet ẩn: bộ 9 file không có nên **chưa kiểm được** độ chính xác, chỉ ghi có API hay không.
- Text box (36 cái, có ghi chú, bảng giá phụ) không bộ nào đọc; phải đọc XML drawing (ExStruct hoặc code đọc XML).

## 4. Cấu trúc bảng

Không bộ nào có chức năng tách bảng trong sheet. pandas trả cả sheet là một DataFrame. python-calamine chỉ đọc được
"Table" đã định nghĩa sẵn trong Excel (9 file không có). Cùng kết luận với các công cụ khác đã thử (ExStruct, docling,
unstructured, markitdown).

## 5. Tốc độ (trung vị mỗi file, 3 lần đo)

python-calamine 0,002 s · pandas + calamine 0,006 s · pandas + openpyxl 0,033 s · openpyxl 0,19 s (đọc 2 lần: giá trị
và công thức). Cả bốn đều đủ nhanh cho file cỡ này.

## Kết luận (trên bộ dev)

- **Giá trị:** cả 3 công cụ đọc đúng mọi số và chữ. Chỉ calamine đọc đúng ngày định dạng tiếng Nhật.
- **Nhiều thông tin nhất:** openpyxl (công thức, ô gộp, vùng in, định dạng số); thiếu text box, đọc ngày mã 58 sai.
- **Nhanh và đọc ngày đúng, đọc được `.xls`:** python-calamine; thiếu công thức, vùng in, định dạng.
- **pandas:** chỉ là lớp bọc. Kết quả giá trị giống engine bên dưới, và mất hết thông tin ngoài giá trị. Không thêm
  được gì cho loại file này.
- Kết hợp hợp lý: **calamine cho giá trị** (đúng cả ngày, đọc được `.xls`) + **openpyxl cho công thức, ô gộp, vùng in,
  định dạng** + đọc XML cho text box. Không công cụ nào cho ra giá trị như hiển thị hay cấu trúc bảng.
- Chưa biết: file không có công thức, file nhiều sheet, dòng/cột ẩn, `.xls` thật, file của công ty khác. Cần bộ holdout.
