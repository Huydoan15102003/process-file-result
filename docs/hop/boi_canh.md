# Bối cảnh chung cho cuộc họp

## Đề bài (đọc kỹ 3 file gốc)
- /home/valtec/Ai agent build/task_require.txt — đề bài Mini PoC (営業支援 見積依頼, ví dụ 顔認証, fake Product Master, rule R001–R006, Excel 概算見積, điều kiện export).
- /home/valtec/Ai agent build/data input requirement.txt — nghiên cứu Advanced Input Processing (Excel phức tạp, structured/semi-structured, ảnh, PDF scan; phân loại Knowledge / Business Data / User Input; master thành bảng, không nhét hết vào RAG; giữ nguồn gốc).
- /home/valtec/Ai agent build/sale support example.txt — 3 mảng sales thật của công ty: phần mềm 勤怠, bất động sản (mua/thuê/bán), PC cũ (bán/sửa). Mỗi mảng workflow và rule riêng.

## Hiểu chung đã thống nhất
- MỘT agent dùng cho MỌI domain/quy trình. Đổi nghiệp vụ = đổi dữ liệu/cấu hình, KHÔNG sửa code lõi.
- Agent: nhận yêu cầu tự nhiên → hỏi thông tin thiếu → kiểm tra master + rule → tính toán → tạo hồ sơ có cấu trúc (Draft / đã xác nhận) → chuyển người có thẩm quyền.
- Input Processing là cách tạo ra cấu hình đó từ tài liệu thật của công ty.
- Ràng buộc: PoC (~5 ngày làm việc), LLM chạy LOCAL (model open-weight cỡ 20–120B, ví dụ gpt-oss / gemma, qua API OpenAI-compatible; JSON output không phải lúc nào cũng chuẩn), Chat UI đơn giản, không hardcode câu hỏi/dữ liệu, quyết định cuối do người.

## Bài học từ AI-Callnext (hệ thống tổng đài AI của công ty, đã khảo sát)
- Tốt, nên học: quy trình là dữ liệu có version (draft → publish ghim hash); rule/code trước, LLM là dự phòng; LLM trả JSON schema cố định chỉ dùng id/key có sẵn + trích dẫn nguyên văn, code kiểm tra lại; giá do code tính; mỗi lần hỏi 1 câu, giữ phần đã hiểu, hỏi lại bằng lựa chọn; xác nhận gắn hash trạng thái; router chọn kịch bản bằng mô tả + ví dụ; RAG hybrid (dense + BM25 + rerank) và bắt trích dẫn [E1]; import CSV all-or-nothing báo lỗi từng dòng.
- Thiếu (lý do không dùng lại): slot phẳng kiểu chuỗi, không có nhóm lặp (vd danh sách 拠点), không có bắt buộc theo điều kiện, không có rule chéo trường, không tra master, không tính toán, không có trạng thái "chưa biết", đầu ra chỉ là key–chuỗi; order engine thì gắn chặt nhà hàng. Knowledge ingest chỉ nhận PDF/txt/md, Excel bị chặn (nếu bật thì in ra PDF rồi OCR → mất sheet/ô/công thức), không có bước tách thành bảng master, nguồn gốc chỉ tới trang.
