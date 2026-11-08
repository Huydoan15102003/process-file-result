# Bước 3b, lần thử 1: LLM đề xuất cấu trúc sheet

- File: `見積書_MS-2026-0915-01_大和精工様_顔認証.xlsx`, sheet `見積書` (方眼紙, 184 ô gộp). Đây là chỗ luật đọc yếu nhất.
- Input: chỉ các ô có giá trị kèm địa chỉ, 2.774 ký tự (2.121 token).
- gpt-oss-20b, reasoning low, structured_outputs. Chạy 1 lần: 15,7 giây, 1.057 token ra, finish `stop`.
- Code: `ingest/structure.py`, `llm/__init__.py`. Kết quả thô: `out/structure/`.

## LLM làm đúng (chỗ luật đọc sai)

| Việc | Luật đọc (bước 3) | LLM |
|---|---|---|
| Header bảng hàng ở hàng 19 | Không nhận (F1) | Đúng, đủ 7 cột: No, 品番, 品名・仕様, 数量, 単位, 単価, 金額 |
| 件名 / 納入場所 / 納期 / 支払条件 / 有効期限 | Đọc như bảng (F6) | Đúng dạng nhãn → giá trị: B10→G10 ... B14→G14 |
| 御見積金額 | Dòng total | Nhãn → giá trị B17→I17 |
| 【工事費】 hàng 27 | section | section_heading |
| 小計 / 出精値引 | total / summary | total / adjustment |

## LLM làm sai, code bắt được

| Lỗi | Code báo |
|---|---|
| Vùng bảng B19:AJ33 không gồm dòng tổng 40–44 nhưng vẫn liệt kê chúng | ERROR special row 40–44 outside the region |
| Bỏ sót 見積番号 và các ô tổng | WARN 12 ô không thuộc vùng nào |
| Hai vùng đè nhau (B5:Q6 và B6:AJ6) | WARN overlaps |

## LLM làm sai, code chưa bắt được

- Ghép nhãn bên trái với khối địa chỉ công ty bên phải (B10→X10, B13→AG13 「印」).
- 課税対象額 và 消費税 bị gọi là total. Có thể chấp nhận, nhưng khác đáp án dự kiến.
- `what_it_is` phần lớn để trống.

## Kết luận

- Hướng này đúng: các lỗi bố cục mà luật không xử lý được (F1, F6) thì LLM làm đúng, không cần thêm code riêng cho file.
- LLM vẫn sai. Phần lớn lỗi code tự phát hiện được, nên có thể gửi lại cho LLM sửa một lần trước khi đưa admin.
- 15,7 giây cho một sheet là chấp nhận được, vì việc này chạy lúc admin upload, không chạy trong lúc chat.
