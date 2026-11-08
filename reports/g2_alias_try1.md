# G2, lần thử 1: LLM gợi ý alias trên cả workbook

- File: `2026年度_価格表_v3.2_最新.xlsx`, cả 9 sheet (gồm sheet ẩn `旧単価(v2)`).
- Input: 15.150 ký tự, 10.106 token. gpt-oss-20b, reasoning low, structured_outputs. Chạy 1 lần.
- Code: `catalog/suggest.py`. Phần không gọi LLM (`catalog/__init__.py`, `catalog/aliases.py`, `config/sales/fields.json`) đã kiểm offline và chạy đúng.

## Kết quả: không đạt

| Hiện tượng | Chi tiết |
|---|---|
| Hết token, JSON bị cắt | 8.000 token ra, 118 giây, `finish_reason=length`. Không có kết quả dùng được |
| Có khoảng trắng và xuống dòng trong JSON dù đã bật `disable_any_whitespace` | Lỗi chèn khoảng trắng mà bước 2 đã gặp có vẻ quay lại một phần. Chưa rõ nguyên nhân, chưa kiểm |
| Liệt kê mọi sản phẩm | LLM lấy 品名 làm alias của 品番 cho từng dòng. Việc này không cần LLM: cột 品名 đã là trường `name` |
| Sai luật đã ghi trong prompt | FG-500T là alias của FG-500, FG-700W là alias của FG-700: đây là sản phẩm khác |
| Trích sai ô | Tên sản phẩm nằm ở cột C nhưng trích ô cột B. Code kiểm sẽ loại các dòng này |

Trong 2.000 ký tự đầu (7 cặp), không có cặp nào đúng.

## Bài học

1. **Câu hỏi quá mở.** "Tìm mọi alias trong cả workbook" khiến LLM liệt kê tất cả. Nên hỏi hẹp: chỉ hỏi khi có một chữ không khớp được với master.
2. Phần lớn alias không nằm trong bảng giá mà nằm trong email và báo giá, nơi người ta viết tên tắt.
3. Phần code kiểm (trích dẫn phải có trong ô) là đúng hướng: nó loại được các trích dẫn sai ô.

## Đề xuất sửa (chờ duyệt)

- Bỏ việc quét alias trên cả workbook.
- Sinh alias ở G3: khi ghép dữ liệu (báo giá, email) vào master, chữ nào không khớp mã hoặc tên trong master thì mới hỏi LLM: "chữ này là sản phẩm nào trong danh sách sau?" Mỗi lần chỉ gửi 1 chữ + ngữ cảnh + danh sách ứng viên. Kết quả lưu `pending`.
- Kiểm riêng lỗi khoảng trắng của structured_outputs bằng 1 lần gọi nhỏ, trước khi gọi LLM lần tiếp theo.
