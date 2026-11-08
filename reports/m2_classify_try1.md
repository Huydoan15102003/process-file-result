# M2: LLM phân loại khối và vai trò cột (lần 1)

> **Số dev, không phải kết quả kiểm thử.** Các lần sửa được làm và kiểm lại trên bộ kintai (`data/_usage.md`). Kết quả kiểm thử: chạy trên holdout theo `docs/quy_trinh_chong_overfit.md`.

- Ngày: 2026-11-03.
- Model: `RedHatAI/gemma-4-31B-it-FP8-dynamic` trên vLLM v0.32.0, 1 × RTX PRO 5000 48GB (Vast.ai). Context 32k, không bật thinking.
- Code: `store/classify.py`.
  - Lần 1: commit `84e1d2f`.
  - Sau khi sửa: commit `ccad03a`.
- Kết quả thô: `out/store/*.m2.txt`, `*.m2.json`.
- Kiểm server (`llm.check`, 1 lần gọi): trả đúng `total 41000`, có thinking, JSON sạch, tốc độ 28 token/giây.

## 1. Phát triển: `料金表_クロノ勤怠Cloud_2026年度.xlsx` (15 khối, 18 lần gọi, 46 giây)

**Đúng:**
- Luồng của 15/15 khối hợp lý: 6 bảng master, `取引条件` là rule, ghi chú ※ của option là rule, trang bìa là meta. Ô thuế suất được nhận là form.
- Bảng giảm giá `ライセンス#2`: parser không tìm được header. LLM chọn đúng dòng 3; vai trò range và percent đều đúng.
- key, name, price, unit đúng ở các bảng chính. Các dòng ※ trong bảng được đánh `note`.
- Cột `対象規模` bị gán range: code báo WARN, đúng chỗ.

**Sai mà không có cờ:**

| # | Chỗ | Lỗi | Nguyên nhân | Đã sửa |
|---|---|---|---|---|
| 1 | `初期費用` cột A, `旧価格表` cột A | LLM nói key (đúng). Code báo "key lặp" và gửi lại để sửa; LLM đổi thành `other` | Code chưa biết khoá ghép (mã + band) | Key lặp nhưng duy nhất khi ghép với cột khác thì chấp nhận, ghi `key_with` |
| 2 | `サポート` cột `料金` (`0` / `月額利用料の15%` / `要見積`) | LLM nói price (đúng). Code gửi lại vì ít số; LLM đổi thành `text` | Sai thiết kế: bắt LLM đổi câu trả lời khi dữ liệu lệch | Lệch thì **giữ vai trò**, đánh `uncertain` kèm lý do (MISMATCH), không gửi lại |
| 3 | `取引条件`, `改定履歴` | Mất dòng header | Prompt ghi "route khác thì để trống header" | Hỏi header cho mọi khối code cắt thành bảng |
| 4 | Ghi chú dưới bảng phí ban đầu | Xếp là `knowledge`, đúng ra là rule | LLM | Chưa sửa. M3 gom mọi ghi chú làm rule nên ảnh hưởng nhỏ |

Sửa #1–#3 đều là lỗi chung, không thuộc file nào. Đã kiểm offline bằng chính câu trả lời của lần 1, không gọi lại LLM.

## 2. Kiểm trên file chưa dùng: `ハードウェア価格表_2026下期.xlsx` (3 khối, 3 lần gọi, 10 giây)

- Bảng phần cứng: header dòng 3 đúng, 2 dòng trên thành caption. key, name, price, quantity (`在庫`) đúng.
- Bảng thuê nằm cạnh bảng phần cứng: key, price, period (`最低期間`) đúng.
- Dòng ẩn (hàng ngừng bán) và giá cũ bị gạch là `uncertain`. Ghi chú ※ được nhận là `note` hoặc `rule`.
- **Sai mà không có cờ: 0.**

## 3. Hạn chế ghi lại cho bước sau

- **Bảng có nhiều cột cùng vai trò `price`.** Bảng phần cứng có 5 cột: giá nhập, giá cũ, giá chuẩn, giá sàn, lãi gộp. Vai trò không cho biết cột nào là giá bán. Quy tắc nằm ở A14 ("販売価格は標準売価を使用する"). M3 phải gắn quy tắc vào bảng, và M4 phải chọn cột giá theo quy tắc.
- Mới kiểm 2 file của một bộ dữ liệu (kintai). Kiểm tái dùng sẽ làm ở M6, trên bộ `hr/`.
