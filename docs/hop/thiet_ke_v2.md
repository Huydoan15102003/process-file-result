# Thiết kế v2 — điểm xuất phát cho vòng lập kế hoạch lại

Người dùng nhắc: 3 mảng sales trong đề bài CHỈ LÀ business case đầu tiên. Sau này agent phải đáp ứng rất nhiều domain khác (HR, kế toán, IT, mua hàng, pháp chế, CS, sản xuất, tổng vụ...). Thiết kế vòng 1–2 vẫn xoay quanh "form 見積" → phải làm lại cho tổng quát.

## 9 hình dạng công việc (phân loại theo hình dạng, không theo ngành)
1. Thu thập → nộp (申請・依頼)
2. Tính toán / dự toán
3. Tìm & lọc phù hợp
4. Chẩn đoán / phân loại / chuyển đúng người
5. Hỏi đáp theo quy định, không tạo hồ sơ
6. Kiểm tra tài liệu nộp vào (hóa đơn, hợp đồng, 請求書...)
7. Tạo tài liệu
8. Tra dữ liệu sống / thực hiện hành động (phép còn lại, phòng trống, tồn kho, đặt lịch)
9. Quy trình nhiều bước, nhiều người (duyệt theo hạn mức, nhiều khâu, theo dõi)

## Mô hình 4 lớp (đề xuất, chưa kiểm chứng)
1. Case: hồ sơ có cấu trúc, vòng đời nhiều stage, mỗi stage có actor; người duyệt + điều kiện duyệt khai báo bằng dữ liệu.
2. Capabilities (bộ cố định trong engine): collect, lookup, match, calculate, check rule, classify, answer (RAG trích dẫn), extract-from-document, generate document, call tool (connector), handoff/approve.
3. Data sources: master tĩnh (từ Excel), dữ liệu sống qua connector (SQL/API khai báo schema, code gọi, không để LLM tự gọi), dữ liệu người dùng hiện tại (phòng ban, cấp bậc), knowledge, lịch sử case.
4. Process config (YAML) ghép 3 lớp trên. Domain mới = config. Hình dạng mới / hệ thống mới = capability/connector mới (plugin chung), không phải code riêng domain.

## Đã chốt từ vòng 2 (giữ lại)
- Code quyết định; LLM chỉ: trích giá trị (JSON ép schema, kèm câu gốc), phân loại trong enum, trả lời có trích dẫn, soạn nháp cấu hình. Happy path 1 lần gọi LLM/lượt; câu trả lời dựng từ template.
- Trạng thái giá trị: missing / unknown / raw / candidate / known + nguồn (user/master/computed/document/system). Unknown chỉ chặn "Đã xác nhận", vẫn handoff được kèm 要確認.
- Một ngôn ngữ biểu thức duy nhất (Python con, parse ast + whitelist) cho required, rule, qty, amount, filter. Hàm: len,sum,min,max,any,all,round,today,days_between,lookup,tier.
- Rule kinds: require, constraint, confirm, advise, gate, charge.
- Extract intents: add / correct / remove / question; item lặp có identity + alias.
- Input Processing do admin dẫn dắt: parser tất định giữ sheet/ô/merge/công thức/※; admin chọn vùng bảng + loại; LLM map cột + soạn nháp rule; diễn giải rule do code sinh từ AST; người duyệt; publish có version.
- Phép thử "phong bì kín": người không viết engine rút thăm 1 quy trình chưa bàn, 2 giờ chỉ viết config; mọi chỗ phải sửa code = danh sách giới hạn generic thật.
- Stack: Python + FastAPI + Pydantic, SQLite, openpyxl, 1 trang HTML; LLM local qua API OpenAI-compatible (vLLM guided JSON); không LangGraph.
- Cảnh báo phản biện: khối lượng vòng 1 ~31–41 person-day, sức thật ~10. Phải cắt mạnh.

## Biên bản chi tiết vòng 1–2 (đọc nếu cần)
docs/hop/vong1/*.md, vong2/*.md

## Giả định (người dùng chưa trả lời)
- Người chat: nhân viên nội bộ. Model local: chưa rõ (giả định gpt-oss-20b cho chat, 120b cho soạn nháp offline). Nhân lực: giả định 1–3 người. "Local AI" (sản phẩm RAG có sẵn của công ty): chưa rõ có phải AI-Callnext không.
