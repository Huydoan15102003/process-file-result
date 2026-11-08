# PM — Vòng 1: Mục tiêu, phạm vi, demo, kế hoạch

## 1. Mục tiêu thật của PoC
Cấp trên không mua một con chatbot báo giá 顔認証. Ở buổi demo ngày 5, họ cần thấy đủ bằng chứng để trả lời 3 câu hỏi đầu tư:
1. **Có tái sử dụng được không?** Đổi bảng giá, thêm trường bắt buộc, thêm rule hay thêm hẳn một nghiệp vụ mới thì chỉ đổi dữ liệu, `git diff` trên code lõi = 0.
2. **LLM local có đủ tin cậy không?** Không bịa giá, không bỏ qua vi phạm, và biết dừng ở Draft khi còn thiếu thông tin.
3. **Chi phí đưa vào một quy trình mới là bao nhiêu?** Từ Excel/PDF thật của công ty tới agent chạy được mất bao nhiêu giờ và cần người sửa bao nhiêu chỗ.

Một chatbot báo giá chỉ trả lời được "AI hỏi được". PoC phải trả lời được "**đổi dữ liệu thì hành vi đổi theo, và có đo được**".

## 2. Phạm vi
**MUST**
- *Agent:* engine đọc **spec quy trình** gồm trường (có nhóm lặp như 拠点, bắt buộc theo điều kiện, trạng thái "chưa biết"), master dạng bảng, rule (theo trường, chéo trường, tổng hợp), công thức tính. Mỗi lượt hỏi 1 câu. Rule và giá do code tính, LLM chỉ trích xuất slot theo JSON schema và diễn đạt câu hỏi. Trạng thái Draft/確認済み. Đầu ra là JSON và Excel 2 sheet + 概算見積 (dùng công thức).
- **2 domain có hình dạng khác nhau**: 顔認証 (nhóm lặp + đơn giá) và 賃貸 初期費用概算 (tra Property Master + phí tính theo tháng + rule thú cưng). Nếu chỉ có 1 domain thì không chứng minh được tính generic.
- *Input:* Excel phức tạp (nhiều sheet, merge cell, nhiều bảng trong 1 sheet, công thức) được parser code (openpyxl) chuyển thành **bảng master có nguồn gốc `file!sheet!ô`**. LLM chỉ map cột → trường và **soạn nháp rule** từ văn bản. Có **màn duyệt**: người sửa/duyệt rồi mới publish thành version mới.

**SHOULD**
- 1 PDF scan hoặc ảnh (bảng phí) chạy OCR → bảng, đi qua cùng màn duyệt.
- Domain thứ 3 là tiếp nhận sửa PC (không tính giá, chỉ để chứng minh spec chạy được cả form không có pricing).
- Trả lời câu hỏi kiến thức bằng RAG đơn giản, có trích dẫn.

**WON'T** (cắt vì không giúp trả lời 3 câu hỏi đầu tư)
- Đăng nhập/phân quyền, đa người dùng, tích hợp hệ thống thật.
- Workflow nhiều bước (lead → hợp đồng), routing phê duyệt.
- Tìm kiếm/gợi ý bất động sản hay PC (matching, ranking).
- UI quản lý version đẹp, fine-tune, hiểu bản vẽ hoặc sơ đồ kết nối.
- Làm lại Document RAG mà LocalAI đã có.

## 3. Kịch bản demo (khoảng 15 phút)
1. **顔認証 happy path có lỗi cố ý.** Sales nhập câu mẫu. Agent hỏi số máy từng 拠点, user trả lời "東京3台". Agent chặn theo **R001** và đưa lựa chọn (giảm số máy hoặc tách 拠点). Phiên ở trạng thái Draft cho tới khi user xác nhận, rồi xuất Excel đúng ¥285,000 / ¥24,000. Click vào từng con số thì thấy dòng master và ô nguồn tương ứng.
2. **WOW 1: upload bảng giá v2.** File Excel nhiều sheet có thêm PLAN-B (tối đa 4 máy/拠点) và trường bắt buộc mới 電源工事. Màn duyệt hiển thị bảng trích xuất kèm diff so với v1. Bấm Publish rồi mở **phiên mới, không restart, không sửa code**: agent tự hỏi thêm về 電源工事, và "東京3台" với B プラン giờ hợp lệ.
3. **WOW 2: thêm domain mới trước mắt người xem.** Upload danh sách căn hộ (Excel) và quy định phí (PDF scan). AI soạn nháp spec, người sửa 1 rule rồi publish. Chat 「1LDK、12万円、ペット可」: agent hỏi phí quản lý, ngày vào ở, số người, rồi ra 初期費用概算書. Đồng hồ bấm giờ đặt trên màn hình.
4. **Kết:** bảng chỉ số (mục 5) và `git diff core/` rỗng.

## 4. Kế hoạch 5 ngày (giả định 3 người: A engine, B input, C data/test/UI)
| Ngày | A — Engine | B — Input | C — Data/Test |
|---|---|---|---|
| 1 | **Chốt schema spec** (trường, nhóm lặp, điều kiện, rule, calc, output) | Benchmark LLM local: JSON hợp lệ, tiếng Nhật, độ trễ | Fake data 顔認証 + 賃貸, Excel v1/v2 “xấu” có đáp án chuẩn |
| 2 | Rule engine + calc (code thuần, unit test) | Parser Excel → bảng + provenance; LLM map cột | Viết kịch bản test và câu mẫu (30 câu) |
| 3 | Vòng hội thoại: trích xuất → kiểm tra → câu hỏi tiếp theo; Draft/確認済み; JSON | Màn duyệt → publish version (hash) | Chat UI tối giản, trace nguồn |
| 4 | Export Excel; 賃貸 **chỉ bằng config** | (SHOULD) OCR PDF scan | Chạy test 1 lượt, **15:00 freeze**, tổng duyệt, quay video dự phòng |
| 5 | Đo chỉ số, slide, demo, viết đề xuất | | |

**Đường găng:** schema spec chốt cuối ngày 1 → rule/calc ngày 2 → vòng hội thoại ngày 3 → ghép với output của Input sáng ngày 4. Nếu schema trễ thì cả 3 người đều trễ theo. Benchmark LLM **phải xong ngày 1**, vì kết quả có thể buộc phải đổi model hoặc đổi chiến lược ép JSON.

## 5. Chỉ số thành công
| Chỉ số | Cách đo | Mục tiêu |
|---|---|---|
| Thời gian thêm domain mới | Bấm giờ (WOW 2) + `git diff core/` | < 2 giờ, diff = 0 |
| Phát hiện vi phạm rule | 10 ca vi phạm cài sẵn trên 2 domain | 10/10, chặn nhầm 0 |
| Độ chính xác giá | So với đáp án tính tay | 100% (sai 1 lần coi như fail) |
| Trích xuất slot từ chat | 30 câu mẫu, chấm theo từng trường | ≥ 90%; JSON hỏng sau retry < 5% |
| Số lượt hỏi đến khi đủ | Kịch bản chuẩn 顔認証 | ≤ 8 lượt, không hỏi lại trường đã có |
| Trích xuất Excel | So từng ô với đáp án của file fake | ≥ 95% giá trị, 100% có nguồn; đếm số chỗ người phải sửa |
| Độ trễ | p50 mỗi lượt trên model local | < 10 giây |

Mỗi kịch bản chạy 1 lượt, temperature 0, ghi log lại để làm bằng chứng.

## 6. Rủi ro lớn nhất và cách giảm
- **LLM local trả JSON hỏng hoặc bịa mã sản phẩm.** Dùng constrained decoding (json_schema/grammar), enum lấy từ master, retry 1 lần; nếu vẫn hỏng thì chuyển sang câu hỏi dạng lựa chọn. LLM không bao giờ xuất giá.
- **Model 120B quá chậm.** Dùng model nhỏ (~20B) cho hội thoại. Model lớn chỉ dùng cho việc soạn nháp spec, vốn chạy offline và chậm cũng chấp nhận được.
- **Schema "generic" phình to.** Chỉ đưa vào schema những gì 2 domain MUST thực sự cần (YAGNI). Ý tưởng nào không phục vụ 2 domain đó thì ghi vào backlog.
- **Excel quá lạ khiến parser sai.** Màn duyệt của người là lưới an toàn. Báo cáo trung thực tỉ lệ phải sửa tay, không giấu.
- **Demo live hỏng.** Dữ liệu và seed cố định, có video dự phòng, đã tổng duyệt chiều ngày 4.

## 7. Để vào "Đề xuất phát triển tiếp"
- Matching/gợi ý từ Inventory hoặc Property Master (mảng PC cũ, mua bất động sản).
- Workflow nhiều bước và routing phê duyệt, giữ nguyên tắc người ra quyết định cuối.
- RAG hybrid (dense + BM25 + rerank) cho knowledge, nhập chung vào pipeline LocalAI hiện có.
- Đọc bản vẽ/sơ đồ, connector DB/CSV định kỳ, UI quản lý version và diff.
- Phân quyền, audit log, đa tenant.
- Bộ đánh giá tự động chạy mỗi khi publish config.
