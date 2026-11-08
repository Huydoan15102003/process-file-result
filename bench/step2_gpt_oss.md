# Bước 2: một lời gọi extract tới gpt-oss (2026-10-28)

Script: `bench/step2_extract.py`. Endpoint `http://10.0.0.44:8000/v1`, model `openai/gpt-oss-20b`, vLLM 0.13.0.

Câu thử: 「東京と大阪に2台ずつ、名古屋は1台でお願いします。PoEのスイッチがあるかはまだ分かりません。」

## Kết quả

| Lần | Cách ép JSON | Giây | Token ra | Kết quả |
|---|---|---|---|---|
| 1 | `response_format: json_schema` | 20,5 | 1.500 (bị cắt) | Hỏng: model chèn khoảng trắng tới hết `max_tokens`; `state` bị gán `unknown` cho mọi giá trị |
| 2 | `structured_outputs: {json, disable_any_whitespace: true}` | **5,3** | 382 | Đạt: JSON hợp lệ, 7/7 item đúng, `2台ずつ` tách đúng cho 2 拠点, PoE = `user_does_not_know`, mọi `quote` đều có trong câu gốc |

Cả hai lần đều dùng `reasoning_effort: low`, temperature 0. Mỗi cấu hình chạy 1 lần, chưa phải benchmark.

## Bài học (đưa vào adapter)

1. **Dùng `structured_outputs` + `disable_any_whitespace: true`**, không dùng `response_format`. Nếu không, gpt-oss chèn khoảng trắng tới hết `max_tokens`, giống lỗi Nemotron mà AI-Callnext ghi trong `llm_model_quirks.py`.
2. **Tên enum phải tự nói nghĩa.** `known/unknown` bị hiểu sai. `said/user_does_not_know` thì đúng.
3. **Đặt `quote` trước `value`.** Model trích câu gốc trước rồi mới điền giá trị.
4. **Model tự Latin hoá giá trị chữ** (`東京` → `tokyo`). Code phải lấy giá trị chữ từ `quote` hoặc khớp với master (拠点), không tin `value`. Số thì parse từ `quote` (`2台` → 2) rồi so với `value`.
5. Độ trễ 5,3 giây cho 1 lượt, trong mục tiêu p50 < 10 giây. Server dùng chung với AI-Callnext nên số này có thể dao động.
