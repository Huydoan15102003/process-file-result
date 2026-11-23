# Bộ Excel giả D2: các bẫy của bộ đọc cơ bản (d2_traps)

Sinh bằng `bench/make_excel_fake_d2_traps.py` (dùng lại bộ ghi của `bench/make_excel_fake_d2.py`). **Dev**, do agent phát triển tạo, chữ và số bịa. Viết sau lần đo D2 thứ nhất (`reports/d2_excel_readers.md`) vì bộ dev lúc đó gần như không có bẫy; tiêu chí đo thêm được ghi trong `reports/d2_excel_readers_rubric.md` (phụ lục) trước khi đo lần hai. Đáp án và cách kiểm giống `data/excel_fake/d2_basic/README.md`.

## Danh sách file

| File | Nhóm | Mức | Sheet | Ô | Nội dung |
|---|---|---|---|---|---|
| `B1_商品区分コード表_NA値.xlsx` | Structured | 2 | 1 | 68 | Bảng mã phân loại hàng hoá (giả) có nhiều giá trị là CHỮ trùng với danh sách giá trị thiếu của pandas: NA (mã khu vực Bắc Mỹ), N/A, n/a, None, NULL, null, nan, và chữ '#N/A' gõ tay (KHÔNG phải ô lỗi); đối chứng: 'なし', '-', 'NAN-01'. Một ô lỗi thật nằm ở cột công thức. |
| `B2_ロット管理_大きな数値.xlsx` | Structured | 2 | 1 | 30 | Sổ quản lý lô (giả): số nguyên từ 15 chữ số trở lên (đủ chính xác và đã mất chính xác), mã 18–20 chữ số dạng CHỮ, số thực rất nhỏ / rất lớn, 0.1+0.2 và -0 hiển thị. |
| `B3_月次集計_数値と文字の混在列.xlsx` | Structured | 2 | 1 | 55 | Bảng tổng hợp tháng (giả) có cột trộn: số thật, số gõ dạng chữ ('1200', '1,200', '００１'), chữ ('要確認', 'TRUE', 'はい'), bool thật, ô trống; cột ngày có ngày thật, ngày dạng chữ và ô trống; cột toàn số nguyên có ô trống. |
| `B4_拠点別売上_ずれた表.xlsx` | Structured | 2 | 1 | 53 | Bảng doanh thu (giả) bắt đầu ở E10 (9 dòng và 4 cột trống phía trên / bên trái), có 1 dòng trống và 1 cột trống nằm GIỮA bảng, ghi chú một ô ở A1, một ô lẻ ở Z60, và vùng định dạng kéo dài tới dòng 80. |
| `B5_日付システム1904.xlsx` | Structured | 2 | 1 | 24 | Sổ đơn hàng (giả) lưu theo hệ ngày 1904 (workbookPr date1904=1, kiểu cũ của Excel for Mac): số seri của cùng một ngày lớn hơn bản 1900 là 1462. Bộ đọc không đọc cờ date1904 sẽ lệch 4 năm 1 ngày. |
| `B6_古い日付と年号境界.xlsx` | Structured | 2 | 1 | 40 | Danh sách ngày kỷ niệm (giả): ngày quanh biên 1900 (28/2/1900 serial 59, 1/3/1900 serial 61; serial 60 là ngày 29/2/1900 không có thật), ngày thập niên 50, ngày trước và sau khi đổi niên hiệu 平成 → 令和 và 昭和 → 平成, ngày sinh nhật dạng chữ trước 1900. |
| `A1_特殊文字と空白_備忘録.xlsx` | Knowledge/Text | 2 | 1 | 60 | Ghi nhớ nhập liệu (giả) có các chữ khó: khoảng trắng đầu / cuối, khoảng trắng toàn góc, tab, xuống dòng (LF), chữ 3.000 ký tự, emoji, chữ ngoài BMP (𠮷野家), kana tổ hợp (か + dấu ゛), chữ bắt đầu bằng '=' (là chữ, không phải công thức), chuỗi trông như số khoa học / hex, ô rich text, chuỗi rỗng và ô trống. |
| `B7_エラー値一覧.xlsx` | Structured | 2 | 1 | 32 | Bảng kiểm tra lỗi công thức (giả): đủ 7 loại lỗi (#DIV/0!, #VALUE!, #REF!, #NAME?, #NUM!, #N/A, #NULL!) dưới dạng công thức có giá trị lưu là lỗi, kèm công thức bọc IFERROR và ô chữ bình thường. |
| `B8_表示と値が違う数値.xlsx` | Structured | 2 | 1 | 35 | Bảng kết quả (giả) mà chữ hiển thị khác giá trị lưu: làm tròn (#,##0 / 0.00 / 0.0%), số thực 0.1+0.2, khoa học 0.00E+00, số âm ▲, số âm trong ngoặc, thời lượng quá 24 giờ ([h]:mm) và giờ. |
| `A2_改訂履歴_隠し行と隠し列.xlsx` | Knowledge/Text | 2 | 3 | 147 | Lịch sử sửa quy định (giả): 4 dòng ẩn (3 dòng liền nhau và 1 dòng riêng), 3 dòng bị ẩn bởi bộ lọc tự động, 3 cột ẩn không liền nhau (nội bộ), 1 sheet ẩn (bản cũ) và 1 sheet very hidden (ghi chú nội bộ) đều có dữ liệu. |

File `B5_日付システム1904.xlsx`: `serial` trong đáp án là số Excel thật sự lưu trong file (hệ 1904, bằng số 1900 trừ 1462).
File `B1_商品区分コード表_NA値.xlsx`: ô B9 là chuỗi `#N/A` gõ tay (`type: text`), khác ô lỗi thật B15.
