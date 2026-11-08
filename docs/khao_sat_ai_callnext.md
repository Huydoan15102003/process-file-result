# Khảo sát AI-Callnext: cách làm "general" có dùng được cho project này không

AI-Callnext (`~/AI-Callnext`) là hệ thống AI trả lời điện thoại cho doanh nghiệp Nhật. Repo có khoảng 5.300 file và hơn 30 service. Bản khảo sát này được làm ngày 2026-10-28, chỉ đọc, không chạy.

**Kết luận:** cách làm general đúng hướng, nhưng mô hình dữ liệu quá nông cho project này. **Nên học lại nguyên tắc, không dùng lại code.**

## Cách AI-Callnext làm general

- **Engine cố định, kịch bản là dữ liệu.**
  - Scenario là các step lưu JSONB (`auth/migrations/versions/0001_baseline.sql`).
  - Step `AI_RECEPTION` thu thập slot có kiểu, có đánh dấu bắt buộc, câu hỏi và kiểm tra (`auth/presentation/schemas/scenario/scenario_step.py:346-392`).
  - Tổ chức mới chỉ cần copy template rồi sửa trên console.
- **Rule chạy trước, LLM là dự phòng.** Giá trị LLM trả về được code parse và kiểm lại (`realtime_template/services/reception.py:610-739`).
- **Order:**
  - LLM chỉ được trả về id có trong danh sách ứng viên, kèm trích dẫn đúng câu gốc;
  - code kiểm tra lại và tính giá (`realtime_order/services/order_resolver.py`, `auth/domain/order/cart.py`, `pricing.py`);
  - xác nhận gắn hash của giỏ hàng (`auth/domain/order/dialogue.py:1662-1689`).
- **Router** chọn scenario bằng mô tả kèm ví dụ đúng và ví dụ sai (`ai_runtime_contracts/realtime_router.py:40-100`).
- **RAG:**
  - tìm hybrid dense + BM25 + RRF + rerank (`knowledge_data/integrations/vector_store.py:893-925`);
  - câu trả lời phải trích dẫn [E1], câu không trích dẫn bị loại (`realtime_rag/services/agent.py:211-235`).

## Đối chiếu với bài toán 顔認証

| Cần | AI-Callnext |
|---|---|
| Danh sách 拠点, mỗi địa điểm có số máy, LAN, PoE | ❌ slot là danh sách phẳng, giá trị dạng chuỗi (`reception.py:427`) |
| Bắt buộc theo điều kiện (R003) | ❌ chỉ có `required` cố định |
| Rule chéo trường / tra master (R001) | ❌ chỉ kiểm tra min/max, regex, độ dài (`slots.py:1863-1915`) |
| Tính 概算 | ⚠️ có trong order, nhưng gắn chặt nhà hàng (FOOD/DRINK, 飲み放題; `realtime_order.py:115-172`) |
| Trả lời "chưa biết" | ❌ bị coi là câu trả lời không rõ và tính một lần hỏi lại (`confirmation.py:1133`) |
| Đầu ra có cấu trúc | ❌ chỉ lưu cặp key–chuỗi (`call_flow_data`) |
| Rẽ nhánh | ❌ các bước chạy tuần tự |

## Input / Knowledge

- Thực tế chỉ nhận PDF, txt, md (`knowledge_data/integrations/extract_worker.py:148-154`). Excel bị chặn. Nếu bật nhánh dự phòng thì Excel bị in ra PDF rồi OCR, nên mất sheet, ô và công thức.
- OCR dùng HunyuanOCR trên vLLM, xử lý từng trang, không có layout hay bbox.
- Mọi tài liệu đều đưa vào RAG. Không có bước tách thành bảng master. Nguồn gốc dữ liệu chỉ tới mức trang, và số trang bị lệch sau trang trống.
- Dữ liệu có cấu trúc chỉ có các import CSV/JSON cố định (menu, Q&A, từ điển cách đọc), all-or-nothing, báo lỗi theo dòng.

## Nên học / không dùng

- **Nên học:**
  - quy trình là dữ liệu có version; bản nháp khi publish được ghim bằng hash;
  - LLM trả về theo schema cố định, chỉ dùng id/key có sẵn kèm trích dẫn, code kiểm lại; model lỗi thì lùi về kết quả rule;
  - tính toán và kiểm tra bằng code;
  - mỗi lần hỏi 1 câu, giữ phần đã hiểu, hỏi lại bằng lựa chọn;
  - xác nhận gắn hash trạng thái; chỉ huỷ khi người dùng nói "có" rõ ràng;
  - router dùng mô tả + ví dụ;
  - RAG bắt buộc trích dẫn;
  - import all-or-nothing.
- **Không dùng lại:** phần giọng nói (STT, TTS, VAD, SIP), regex tiếng Nhật đọc số đếm, các enum của nhà hàng.
- **Phải tự xây:**
  - trường lồng nhau và nhóm lặp;
  - trường bắt buộc theo điều kiện, trạng thái "chưa biết";
  - ngôn ngữ rule;
  - master dùng chung cho mọi domain, có `query`;
  - `calc`;
  - mẫu đầu ra;
  - toàn bộ Advanced Input Processing.
