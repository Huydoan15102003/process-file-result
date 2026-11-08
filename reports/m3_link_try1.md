# M3: gắn quy tắc, ghép giữa các file, cờ nhóm B (lần 1)

> **Số dev, không phải kết quả kiểm thử.** 6 lần sửa đều do nhìn kết quả kintai và được kiểm lại trên chính bộ kintai. Hai cách sửa mới thấy ở 1 bộ, chờ xác nhận ở holdout: `ADJACENT_ROWS = 3`, và "sheet chỉ có meta thì áp cho file".

- Ngày: 2026-11-03.
- Bộ dữ liệu: `data/raw/kintai_ja`, 4 file xlsx, `as_of` = 2026-10-28 (ngày email request_03).
- Code: `store/link.py`, chỉ dùng code.
- M2 (Gemma 4 31B) chạy 1 lần cho mỗi file, đáp án lưu cache trong `out/store/llm_cache`. Các lần chạy lại M3 không gọi LLM.
- Kết quả thô: `out/store/kintai_ja.m3.json` và `.m3.txt`.

## Kết quả cuối

| Hạng mục | Kết quả |
|---|---|
| Câu quy tắc gom được | 74. Gồm ghi chú ※, ghi chú trong bảng, comment, dòng của bảng quy tắc, câu chữ dưới báo giá |
| Quy tắc có chỗ gắn | **74/74** |
| Cách gắn | rule_table 21 (theo file), adjacent 20 (bảng ngay trên), inside 15 (trong bảng), comment 12 (đúng ô), cover_sheet 6 (theo file) |
| Gắn sai (kiểm bằng mắt) | 0 sau khi sửa. Ở lần chạy đầu, 3 ghi chú trang bìa bị gắn vào bảng lịch sử sửa đổi |
| Mã được nhắc trong câu | 23 liên kết; ví dụ ※ nhắc `HW-ICR01`/`HW-ICR02`, campaign nhắc `SV-INIT` |
| Nhắc tới file khác | 3 (`料金表` nhắc `ハードウェア価格表` và `キャンペーン・顧客別条件`) |
| Ghép mã giữa các bảng | 12 cặp cột. Báo giá cũ みどり運輸 nối được với bảng giá hiện tại và bảng giá cũ 2024 |
| `expired` / `not_started` | Campaign C-2601/2602/2603 hết hạn; C-2607 chưa bắt đầu; cột giá cũ `〜2026/3/31` (license) và `〜2026/6` (phần cứng) hết hạn; 2 hợp đồng đã qua ngày gia hạn. **Không có cờ thừa** |
| `key_conflict` | 3, mức `info`: giá option tăng so với bảng giá cũ 2024 (sheet ẩn) |

## Lỗi ở lần chạy đầu và cách sửa (đều là lỗi chung)

| Lỗi | Sửa |
|---|---|
| Ghi chú A15–A18 nằm dưới bảng nhưng chỉ dòng đầu được gắn | Đo khoảng cách từ đầu khối ghi chú |
| Bảng bán và bảng thuê cùng mã nhưng giá khác nghĩa, bị báo xung đột | Hai bảng master chỉ so cột giá cùng tên |
| Cột "No" (1, 2, 3…) của bảng quy tắc bị ghép với cột "No" của báo giá | Cột key chỉ có số thứ tự thì không ghép |
| Một mã có nhiều dòng (band) sinh 9 cờ | Mỗi mã chỉ 1 cờ cho mỗi cặp bảng |
| Báo giá cũ bị báo xung đột với bảng thuê, trong khi giá có trong bảng bán | Record chỉ bị báo khi không master nào có giá trùng |
| Ghi chú trang bìa gắn vào bảng lịch sử sửa đổi | Không gắn theo vị trí vào bảng meta; sheet chỉ có meta thì áp cho file |

## Hạn chế

- **Chưa dùng tầng gắn bằng LLM** (T2.4). Ở bộ này các tầng code đã đủ; cần đo lại ở bộ khác.
- **Quy tắc nhắc tên cột** (ví dụ "仕入単価・粗利の列は見積書に記載しないこと") mới gắn được vào cả bảng, chưa gắn vào đúng cột.
- **Báo giá cũ được "giải thích" bằng giá trong bảng cũ 2024**, nên không có cờ. Đúng với báo giá cũ, nhưng khi lập báo giá mới, M4 phải chặn việc dùng giá của bảng cũ hoặc cột đã hết hạn.
- **Cờ hết hạn của hợp đồng** chỉ cho biết ngày gia hạn đã qua (dữ liệu cần cập nhật), không có nghĩa hợp đồng đã chấm dứt.
