# D6: tiêu chí chấm trích xuất PDF có lớp chữ (2026-11-30)

Tiêu chí được viết vào `bench/eval_d6_tools.py` trước lần chấm đầu tiên. Các lần sửa thang chấm sau đó là sửa lỗi của bộ chấm (mục "Sửa thang chấm"), mỗi lần sửa áp dụng cho mọi công cụ và chấm lại toàn bộ; không đổi ngưỡng nào sau khi xem kết quả.

## Phạm vi
- Bộ `data/excel_fake/pdf/` (PDF xuất bằng LibreOffice từ các workbook giả, `index.json` → `triplets[].native_pdf`): 56 PDF. Dev: do agent phát triển tạo, đáp án không giấu (`data/_usage.md`).
- Loại 19 PDF có sheet rộng hơn khổ giấy (người dùng quyết định 2026-11-30): một dòng Excel bị in sang hai trang, các cột bên phải sang trang sau, nên trang mất cột khoá của dòng. Phát hiện bằng đáp án: hai ô cùng một dòng Excel nằm trên hai trang khác nhau (`cut_by_columns`). Còn 37 PDF, 103 trang, 4723 ô in ra, 109 bảng.
- Mỗi công cụ chạy một lần (công cụ tất định), mỗi file một tiến trình, giới hạn 8 GB và 600 giây.

## Đáp án
`<file>.pdf.json` → `present[]`: mỗi ô Excel có in ra (`sheet`, `addr`, `text`, `type`, `table_id`, `pages`). Chữ của ô lấy từ chính LibreOffice (xuất CSV "như hiển thị" cùng cấu hình), nên khớp chữ in trong PDF.
- Ô in thành `###` (cột hẹp, Excel cũng vậy): bỏ ra ngoài, PDF không có giá trị của ô.
- Ô bị cắt chữ: chấm theo phần chữ in ra (`visible_text`).
- Chữ so sau NFKC, bỏ mọi khoảng trắng.
- `pages`: các trang có chuỗi chữ của ô. Chữ và số tính là tìm thấy nếu có ở bất kỳ trang nào trong đó; toạ độ và bảng chỉ dùng các ô có đúng một trang.

## Chỉ số
1. **Chữ**: mọi ô kiểu chữ: chữ có trong đầu ra của công cụ trên trang đó (chữ, hộp chữ, ô bảng).
2. **Số**: mọi ô số có ít nhất 3 chữ số (số 1–2 chữ số có ở hầu hết mọi trang, tìm thấy không nói lên gì): đúng nguyên chuỗi, kể cả dấu phẩy, dấu âm, ký hiệu tiền, đứng riêng (không có chữ số, dấu phẩy, dấu chấm ngay trước hay sau).
3. **Toạ độ**: với công cụ trả hộp (hộp chữ, và ô bảng có hộp mà chưa có hộp chữ cùng chữ nằm trong), một ô có chữ duy nhất trên trang và khớp đúng một hộp là **định vị được**. Hai ô định vị được cùng dòng Excel: hai hộp phải chồng nhau theo chiều dọc và đúng thứ tự trái → phải theo cột. Hai ô cùng cột Excel: đúng thứ tự trên → dưới theo dòng. Công cụ có trả hộp thì mọi trang đều tính, kể cả trang không có hộp nào; mẫu số chung cho mọi công cụ.
4. **Bảng** (công cụ trả bảng; bảng của đáp án có ít nhất 4 ô): ô bảng có chữ duy nhất trong các ô bảng của trang (đáp án) và khớp đúng một ô công cụ trả trên trang là **khớp**.
   - Tách: ô khớp nằm ở từ 2 bảng của công cụ trở lên, mỗi bảng ít nhất 2 ô.
   - Gộp: một bảng của công cụ chứa từ 3 ô khớp trở lên của mỗi trong 2 bảng đáp án trở lên.
   - Hàng / cột: hai ô khớp cùng dòng Excel nằm cùng hàng trong cùng một bảng công cụ; hai ô cùng cột Excel nằm cùng cột.
5. **Thời gian**: thời gian chạy bên trong tiến trình, trung bình mỗi file.

## Đối soát với ô Excel (`bench/eval_d6_excel_map.py`, phương án kết hợp)
- Sheet của trang đúng: là sheet của đa số ô đáp án trên trang.
- Ô bảng có chữ được gán ô Excel; gán đúng: đáp án có ô cùng chữ trên trang đó tại đúng địa chỉ (chữ in ở nhiều ô thì đúng ở bất kỳ ô nào).
- Cờ "không ô Excel nào hiện chữ này": đúng khi chữ của ô không phải chữ của ô đáp án nào trên trang.

## Phép kiểm tính tiền (`bench/eval_d6_checks.py`)
`ingest/page_checks.py` (row_math, total_sum, two_amounts) trên bảng của phương án kết hợp. Đếm bảng và dòng được kiểm, và từng chỗ không khớp; mỗi chỗ được xem tay và xếp vào: lỗi cấu trúc khi đọc, lỗi thật của tài liệu, hoặc phép kiểm hiểu sai bảng.

## Bảng có cấu trúc (`bench/eval_d6_store.py`)
Đầu ra của `ingest/pdf_store.py` so với `store/load` chạy trên file .xlsx gốc (cùng bước dựng bảng của `ingest/excel.py`), qua địa chỉ Excel mà `ingest/pdf_excel.py` gán cho từng ô PDF. Chỉ tính ô PDF có địa chỉ Excel và là giá trị của một dòng bảng trong đầu ra Excel.
- Đúng cột: tên cột (NFKC, bỏ khoảng trắng) giống tên cột bên Excel; mẫu số là các giá trị mà cột bên Excel có tên.
- Loại dòng: data / total / section / note / summary giống bên Excel.
- Số: giá trị chuẩn hoá bằng nhau theo Decimal; khi PDF in ít chữ số hơn giá trị lưu (3333,33… in 3,333; 84,32…% in 84,3%), giá trị Excel làm tròn (ROUND_HALF_UP) đến số chữ số in ra phải bằng giá trị PDF. Quy tắc này đặt sau lần chấm đầu (lần đầu so bằng nhau tuyệt đối: 1545/1648), vì PDF không chứa phần chữ số không in ra; áp dụng cho mọi giá trị.
- Ô tiêu đề: ô là ô tiêu đề cột bên Excel và cũng là ô tiêu đề bên PDF.
- Giá trị sai cột được tách theo: bảng có dấu tên cột không chắc (`header_status`), khung hai cột không tiêu đề (nhãn – giá trị), còn lại.

## Cấu hình Camelot và so sánh Camelot với pdfplumber (`bench/compare_d6_table_readers.py`)
- Camelot trong phương án (`ingest/pdf_pages.camelot_tables`, công cụ `camelot` của `bench/run_d6_tools.py`): flavor auto chọn theo trang; trang Camelot chọn lattice được đọc lại với lattice + `split_text=True`. Điều kiện là lựa chọn của chính Camelot, không có ngưỡng mới. Cấu hình này chọn sau khi đo trên chính 37 PDF này (Camelot auto mặc định, nay là tham chiếu `camelot_auto`; auto + split_text ở mọi trang, `camelot_auto_split`), nên cần đo lại trên bộ chưa mở.
- So sánh theo loại trang (lattice / network theo lựa chọn của Camelot auto): ô bảng khớp, hàng, cột, tách, gộp của `bench.eval_d6_tools`; ô có chữ không phải chữ của ô đáp án nào trên trang (dính / cắt vỡ / khác); so cặp ô Camelot – pdfplumber theo tâm ô ở trang lattice.

## Cờ (`bench/eval_d6_flags.py`)
Ô Camelot đọc sai (chữ không phải chữ của ô đáp án nào trên trang) theo loại bảng, và cờ nào bắt được (hai nguồn, not_in_excel); mỗi cờ hai nguồn: bên nào đúng.

## Cờ hai nguồn (`cell_diffs` của `ingest/pdf_pages.py`)
Ô Camelot đọc sai: chữ khác rỗng mà không phải chữ của ô đáp án nào trên trang. Cờ đúng khi chữ của Camelot sai và chữ của pdfplumber là chữ của một ô đáp án.

## Sửa thang chấm
1. Số: lần chấm đầu bỏ khoảng trắng của cả trang trước khi tìm số, nên hai số cạnh nhau dính thành một ("3 1,200" → "31,200"). Sửa: giữ khoảng trắng của trang.
2. Trang: lần chấm đầu chỉ tìm ô ở trang đầu trong `pages`, trong khi `pages` là mọi trang có chuỗi chữ đó. Sửa: chữ và số tìm ở mọi trang của ô; toạ độ và bảng chỉ dùng ô có một trang.
3. Toạ độ: lần chấm đầu chỉ dùng hộp chữ, nên công cụ chỉ trả toạ độ ô bảng (Camelot, phương án kết hợp) không được tính. Sửa: tính cả ô bảng có hộp (mục 3). Áp dụng cho mọi công cụ.
4. Toạ độ: trang không có hộp nào từng bị bỏ khỏi mẫu số, nên mẫu số khác nhau giữa các công cụ. Sửa: mẫu số chung.
5. Bỏ chỉ số "bảng tìm thấy" (90% ô khớp nằm trong một bảng): một bảng chỉ khớp 1 ô cũng tính là tìm thấy, nên mọi công cụ đều 98–102/104, không phân biệt được. Dùng "ô bảng khớp", "tách", "gộp" thay thế.
