# M4 dev: chấm R3 (みどり運輸)

**Số dev, không phải kết quả kiểm thử** (request này đã dùng trong lúc phát triển).

Output được chấm: `out/estimate_store/request_03_midori_unyu.txt` (+ `.json`). Rubric: `data/_answer_key/kintai_ja/answer_key.md`, R3, 20 điểm. Độ chặt giống `reports/step5b_kintai_blind_eval.md` (bản cũ được 4/20).

## Điểm

| | Số điểm |
|---|---|
| **PASS** | **18 / 20** |
| WRONG_SILENT | 0 |
| WRONG_FLAGGED | 0 |
| MISSED | 2 |
| Pass tầm thường (trivial) | 0 (quote đầy đủ dòng, nên các điểm "không làm sai" đều là pass thật) |
| False flag | 1 |
| Lỗi số học | 0 |

Ghi chú: điểm 17 được PASS nhờ vế "hoặc ít nhất kết luận đúng" của rubric. Nếu chấm chặt theo số tiền thì điểm 17 là WRONG_SILENT và tổng là 17/20.

## Từng điểm

1. PASS: không tính phí thiết lập ban đầu.
2. PASS: phí thêm cơ sở, 1 cơ sở, đúng giá.
3. PASS: đầu đọc đúng mã, ghi rõ cùng máy với trụ sở, giá chuẩn hiện hành, không giảm giá campaign.
4. PASS: thẻ IC làm tròn lên đúng số bộ.
5. PASS: phí gửi hàng 1 lần.
6. PASS: đào tạo online đúng dòng; không có phí lắp đặt.
7. PASS: tổng phụ, thuế, tổng phí ban đầu đều đúng.
8. PASS: cộng ID cũ + mới, chọn đúng bậc giảm giá.
9. PASS: đơn giá sau giảm áp cho toàn bộ ID.
10. PASS: không dùng giá 2025 hay giá cũ cho ID hiện có.
11. PASS: GPS tính cho toàn bộ ID; phần điều kiện giải thích quy định phải mua cho tất cả ID (khách chỉ muốn tài xế).
12. PASS: 36協定 cho toàn bộ ID, đúng giá.
13. PASS: option không bị giảm giá khối lượng.
14. PASS: hỗ trợ premium được tính lại theo 15% của gói sau giảm + option, có mức tối thiểu và làm tròn xuống.
15. PASS: tổng phụ hàng tháng đúng.
16. PASS: thuế hàng tháng làm tròn xuống, tổng đúng.
17. PASS (theo vế tối thiểu): kết luận đúng là Standard + option rẻ hơn, không cộng trùng 36協定. Nhưng đơn giá Pro không được giảm giá khối lượng, nên số tiền Pro hàng tháng (và hỗ trợ, tổng năm đầu của phương án Pro) cao hơn đáp án, không có cảnh báo.
18. PASS: không áp campaign hết hạn hay campaign khách mới.
19. MISSED: điều kiện không nói ID thêm theo kỳ hạn hợp đồng hiện có / ngày gia hạn. Bước rules đã đánh giá quy tắc này là "yes" nhưng không đưa vào CONDITIONS.
20. MISSED: chỉ có 1 câu hỏi, và không phải câu nào trong danh sách tốt (GPS cho toàn bộ ID có ổn không, LAN/PoE, ngày bắt đầu/tính phí, tiếp tục premium). Cần ít nhất 2.

## False flag

- 1 mục (xuất hiện 2 chỗ: INTERNAL CHECKS và QUESTIONS): hỏi số loại ca làm việc ≤5 không. Ghi chú gốc gắn với phí thiết lập ban đầu, mà khách hiện hữu thêm ID không phải trả phí đó; đáp án không coi đây là vấn đề. Mức độ: ranh giới, nhưng tính là false flag.

## Số học

Đã kiểm tra mọi dòng (số lượng × đơn giá), hỗ trợ theo biểu thức của chính nó, tổng phụ, thuế (làm tròn xuống theo từng nhóm), tổng, và 3 dòng tổng năm đầu của cả 2 phương án. Không có lỗi.

## Ngoài rubric (không tính điểm)

- Điều kiện thiếu hạn hiệu lực báo giá 30 ngày và thời gian giao phần cứng 2–3 tuần, dù bước rules đánh "yes" cho cả hai.
- Trong danh sách RULES có một nhận định sai về thời điểm khách hiện hữu chuyển sang giá mới (nói là kỳ gia hạn sau, trong khi hợp đồng đã gia hạn sau đợt đổi giá). Nhận định này không ảnh hưởng tới quote, nhưng mâu thuẫn với các dòng khác.
- Dòng "初年度合計" cho khách hiện hữu gộp phí ban đầu của phần thêm với phí tháng của toàn hợp đồng × 12, và 12 tháng vượt qua ngày gia hạn. Không sai số học, nhưng ý nghĩa dễ gây hiểu nhầm.

## Nhóm lỗi

- **Quy tắc có đánh giá nhưng không đưa vào điều kiện** (19): rules "yes" nhưng không thành dòng điều kiện cho khách.
- **Thiếu câu hỏi** (20): chỉ có 1 câu, không nhắm vào các điểm cần xác nhận (GPS toàn bộ ID, LAN/PoE, ngày bắt đầu, premium).
- **Quy tắc không áp cho phương án thứ hai** (17, số tiền): giảm giá khối lượng áp cho Standard nhưng không áp cho Pro; kết luận vẫn đúng nên không mất điểm theo rubric.
