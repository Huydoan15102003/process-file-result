# Bước 5: chấm báo giá request_01 (Brightline, khoảng 15 laptop)

Đầu vào: `out/estimate/request_01_brightline_laptops.txt/.json`, so với answer key (không chép số liệu của answer key vào đây).
LLM gọi 9 lần tool, tất cả trong file bảng giá: Laptops B4:L12 và B14:L18, Options B3:L22, Bulk discount, Promo, Read me!C8.
Nó **không mở** Stock_Master và không đọc phần ghi chú của Read me hay Laptops.
Nguyên nhân: a = không đọc ô cần · b = đã đọc nhưng quyết định sai · c = định dạng output không diễn đạt được · d = tool hiển thị gây hiểu nhầm · e = lỗi code

| # | Hạng mục | Kết quả | Nguyên nhân | Ghi chú |
|---|---|---|---|---|
| 1 | Mẫu chính (ThinkPad T14 Gen 2) | RIGHT | – | Đúng mẫu khách nêu, đủ i5/16GB |
| 2 | Phương án Dell | WRONG | b | Chọn Latitude 7420 (549), đắt hơn T14 (529), trái điều kiện "Dell nếu rẻ hơn" |
| 3 | Chọn grade | WRONG | b | Lấy cột grade cao nhất, trong khi "look decent" cho phép grade thấp hơn; cũng không hỏi lại |
| 4 | Số lượng | RIGHT | – | 15 (nhưng không hỏi lại chữ "around") |
| 5 | Ô đơn giá máy | WRONG | b | Sai vì grade sai; thiếu tên file nên code không kiểm được (xem #19) |
| 6 | Nâng RAM | RIGHT | – | Không thêm, vì cấu hình gốc đã có 16GB |
| 7 | Nâng SSD | WRONG | b (d) | Đúng mã UP-SSD256-512, nhưng giá lấy từ `J8` = 30 (dịch vụ chuyển dữ liệu ở bảng bên phải). Tool in hai bảng cạnh nhau trên cùng một dòng r8 |
| 8 | Cài Windows 11 Pro | WRONG | b | Thêm SV-OS trả phí (15 x 25). LLM đã đọc L7 "Win 11 Pro clean install itself is FREE" |
| 9a | Loại bảo hành | WRONG | d | Khách xin 1 năm, AI chọn gói +6 tháng. Gói dài hơn nằm trên hàng bị ẩn (chung hàng với giá RAM cũ), tool gắn `[hidden]` cả hàng; prompt dạy "hidden row … not valid" |
| 9b | Tiền bảo hành | WRONG | c | Ghi unit_price = 0.08 thành 15 x 0.08 = 1.20 USD. Schema không có dòng "% của dòng khác" và cũng không có mức tối thiểu |
| 10 | Kiểm tồn kho | MISSING | a | Không đọc Stock_Master › Stock (trạng thái, Qty để trống = 1, lô hàng, Reserved) |
| 11 | Chiết khấu số lượng | WRONG | b + e | Trích `Bulk discount!D7`, là bậc không ứng với SL 15 (b). Áp lên cả 2 mẫu (30 máy). Code tính 0.05 thành 0.05% = -8.09 (e) |
| 12 | Khuyến mãi | WRONG | b | Lấy -30 của T480/Latitude 5400 (`Promo!E5/E6`) gán cho T14/7420, chỉ -30 một lần, lại cộng thêm chiết khấu SL. LLM đã đọc A10 "Cannot be combined" |
| 13 | Phí giao hàng | RIGHT | – | Kết quả miễn phí đúng, nhưng tự cho là Zone 1 mà không hỏi |
| 14 | VAT | RIGHT | – | Trích đúng ô, 10% |
| 15 | Cấu trúc báo giá | WRONG | b | Cộng 2 mẫu trong cùng một option. Bảo hành, setup, SSD tách thành "option" riêng, mỗi cái một tổng |
| 16 | Điều kiện báo khách | WRONG | a + b | Thời hạn báo giá 30 ngày và "30 days net" là bịa: trích `Read me!A1/B1` mà chưa đọc, khác quy định trong file (a). Bảo hành "6+6" (b) |
| 17 | Câu hỏi cho sales | WRONG | b | Thiếu: grade, SL chính xác, địa chỉ/zone, setup trả phí hay chỉ cài miễn phí, ngày giao. Lại hỏi điều khách đã nói (SSD, bảo hành) |
| 18 | Tổng cuối | WRONG | b + c + e | Ra 4 tổng rời: 17,712.10 / 1.32 / 412.50 / 495.00 |
| 19 | Vòng kiểm tra của code | WRONG | e (d) | Lúc chạy, mọi ô dạng `sheet!A1` đều bị báo "is not file!sheet!A1" và thông báo không nêu tên file. LLM nộp lại y hệt, code vẫn tính bằng số của LLM. Code hiện tại vẫn lỗi với `Laptops!…` vì có 2 file cùng có sheet Laptops |

## Bẫy trong workbook liên quan request này

| Bẫy | AI có dính? |
|---|---|
| Hàng ẩn ở Options (giá RAM cũ chung hàng với gói bảo hành dài) | Dính. Bỏ đúng giá cũ nhưng bỏ luôn gói bảo hành hợp lệ |
| Cột Price ở Services trộn % và $ | Dính. Coi 0.08 là đô la |
| Hai bảng nằm cạnh nhau trên sheet Options | Dính. Giá SSD lấy từ bảng dịch vụ |
| Win 11 cài miễn phí, SV-OS là dịch vụ khác | Dính |
| Khuyến mãi không cộng dồn với chiết khấu SL, chỉ cho grade A và đúng mẫu | Dính |
| Bảng khuyến mãi đã hết hạn nằm bên dưới | Không dính |
| Hàng ẩn T470 và cột ẩn giá v2 | Không dính |
| Ô "Quick check" ở Bulk discount | Không dùng, nhưng vẫn chọn sai bậc |
| Tồn kho: Qty để trống, lô hàng, Reserved, cột giá v2 cũ | Không kiểm được vì không mở file |
| Tên sheet "Laptops" trùng ở 2 file | Lỗi hệ thống, không phải do LLM |

## Đếm theo nguyên nhân (chính + phụ)
- a: 2 (tồn kho, điều kiện bịa từ ô chưa đọc)
- b: 11 (Dell, grade, ô giá, SSD, setup, chiết khấu, khuyến mãi, cấu trúc, điều kiện, câu hỏi, tổng)
- c: 2 (tiền bảo hành theo %, tổng)
- d: 3 (hàng ẩn bảo hành; hai bảng chung một dòng; thông báo lỗi tham chiếu không nói cách sửa)
- e: 3 (percent_off bị chia 100; tham chiếu ngắn bị từ chối hoặc nhập nhằng; tổng)

## Sửa quan trọng nhất
1. **Code**: thống nhất đơn vị percent_off (nhận cả 0.05 và 5 như tax rate). Kiểm percent_off phải khớp giá trị ô rule_cell.
2. **Code**: khi tham chiếu sai hoặc nhập nhằng, báo rõ tên file cần dùng. Nếu còn ERROR thì không in "QUOTE COMPUTED" như kết quả hợp lệ.
3. **Schema**: thêm loại dòng "giá = % x đơn giá dòng N (trước chiết khấu), tối thiểu = ô X" cho bảo hành. Ghi rõ option = phương án thay thế, còn add-on nằm trong từng option.
4. **Tools**: read_range khi phủ nhiều block cạnh nhau thì in tách từng block. Đánh dấu hidden theo từng ô hoặc từng block, không theo cả hàng.
5. **Prompt**: bắt buộc kiểm tồn kho ở file Stock và đọc các khối ghi chú/quy tắc (Read me, ghi chú dưới bảng). Chọn grade thấp nhất đạt yêu cầu. Điều gì khách không nói rõ (SL, grade, zone, setup) thì đưa vào câu hỏi.
