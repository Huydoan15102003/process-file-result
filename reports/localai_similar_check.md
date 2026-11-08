# Kiểm hàm "file giống nhau" của LocalAI trên data của mình

- Hàm: `~/LocalAI/embedding/main.py:74-256` (`extract_text`, `normalize`, `cosine_score`, `levenshtein_score`, `overall_score`). Chép nguyên logic, chỉ lấy nhánh .pdf và .docx.
- Script: `scratchpad/localai_similar.py`. Chạy 1 lần, không dùng GPU, không gọi LLM.
- Ngưỡng do nơi gọi truyền vào; trong repo không tìm thấy giá trị mặc định.

| Cặp | Mong đợi | Số ký tự A / B | Điểm tổng |
|---|---|---|---|
| 就業規則 H31 vs 2026 | 2 bản của 1 quy định | 9.494 / 11.310 | **84,5** |
| 休暇取得運用細則 H31 vs 2025 | 2 bản của 1 quy định | 486 / 3.109 | **12,4** |
| 就業規則 2026 vs 通知 | khác nhau | 11.310 / 785 | 5,4 |
| 細則 2025 vs 導入条件ガイド | khác nhau | 3.109 / 3.693 | 8,8 |
| Scan 休暇届 vs FAX注文書 | khác nhau | 0 / 0 | **100** |

## Nhận xét

1. **Hai file scan khác nhau bị coi là giống 100%.** Scan không có lớp chữ, nên cả hai ra chuỗi rỗng, và code trả 100 khi cả hai rỗng (`cosine_score`, `fuzz.ratio`). Mọi file scan/FAX sẽ bị báo trùng với nhau.
2. **Bản 細則 mới không nhận ra là bản mới của bản cũ** (12,4). Bản H31 chỉ có 466 ký tự, bản 2025 viết lại dài hơn nhiều. Python-docx đã đọc đủ chữ (so với XML: 466 và 2.978 ký tự), nên lỗi không nằm ở bước đọc. So nội dung không đủ để nhận ra version; cần dựa vào tên, tiêu đề hoặc người dùng khai báo.
3. 就業規則 nhận ra được (84,5), vì hai bản phần lớn giống nhau.
4. Các cặp khác nhau cho điểm thấp, đúng như mong đợi.
5. TF-IDF dùng `stop_words="english"` và tách từ theo khoảng trắng. Với tiếng Nhật, mỗi "token" là cả một cụm chữ dài, nên điểm chủ yếu dựa vào phần Levenshtein.

## Kết luận

Ý tưởng "cảnh báo khi upload file giống file cũ" thì đáng giữ. Cách làm thì phải sửa:
- File không có chữ thì không so.
- Nhận ra version bằng tên và tiêu đề, cộng với người dùng xác nhận "đây là bản mới của file X", rồi đóng hiệu lực bản cũ.
