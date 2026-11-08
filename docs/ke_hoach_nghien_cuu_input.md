# Kế hoạch nghiên cứu Input (Advanced Input Processing)

Bắt đầu ngày 2026-10-29. Tài liệu này dùng để làm tiếp trong session mới. Đề bài nằm ở `data input requirement.txt`, nghiên cứu tài liệu nằm ở `docs/nghien_cuu_input.md`.

## 1. Mục tiêu

Nghiên cứu và thử cách để AI đọc, hiểu, chuẩn hoá nhiều loại dữ liệu cho cả RAG và xử lý nghiệp vụ (Search, Validation, Calculation), và luôn giữ nguồn gốc của từng giá trị. Đầu ra cuối là `docs/06_input_processing.md`: so sánh giải pháp, kết quả đo trên data mù, kiến trúc đề xuất, và câu trả lời cho 6 câu hỏi ở mục 4 của đề.

## 2. Đã có (tính đến 2026-10-28)

| Hạng mục | File | Trạng thái |
|---|---|---|
| Data mù sales (13 file) + HR (11 file) | `data/raw/{sales,hr}/` | Xong. Đáp án ở `data/_answer_key/`, **chỉ dùng để chấm** |
| Parser Excel → IR có địa chỉ ô | `ingest/excel.py`, `ingest/render.py`; output `out/ir/` | Xong. Giữ đúng 1355/1355 ô. Đã sửa F2–F5. **Không thêm luật theo từng file nữa** |
| Báo cáo chấm parser, lần 1 | `reports/step3_excel_parser_eval.md` | Chấm trước khi sửa F2–F5 |
| LLM client dùng chung | `llm/__init__.py` (`chat_json`) | Xong |
| LLM đề xuất cấu trúc sheet + code kiểm tra | `ingest/structure.py`; output `out/structure/` | Đã thử 1 lần trên 見積書 大和 (`reports/step3b_llm_structure_try1.md`) |
| Nghiên cứu tài liệu (Excel, structured, semi-structured, scan, ảnh, kiến trúc) | `docs/nghien_cuu_input.md` | Xong |
| Khảo sát cách Local AI / AI-Callnext xử lý tài liệu | `docs/khao_sat_ai_callnext.md` | Xong |

## 3. Các ca nghiên cứu

Mỗi ca kết thúc bằng một báo cáo ngắn `reports/input_<mã ca>_*.md`, sau đó **dừng lại chờ người dùng feedback**.

| Mã | Loại | Input (data mù) | Làm gì | Đo | Xong khi |
|---|---|---|---|---|---|
| **I1** | Excel phức tạp: hiểu cấu trúc | 11 file xlsx (sales + HR) | `ingest/structure.py`: thêm vòng "code thấy lỗi → gửi lại LLM sửa 1 lần". Sheet quá dài thì nén như SheetCompressor (giữ hàng quanh mỏ neo). Chạy mỗi sheet 1 lần | Số chỗ admin còn phải sửa / file; số lỗi code tự bắt; giây / sheet | Một agent độc lập chấm xong |
| **I2** | Excel + docx → master + rule | 価格表 v3.2 + 導入条件・構成ガイド_第4版.docx | Map vùng bảng đã xác nhận vào schema master. ※ và các điều kiện "nếu… thì…" thành rule nháp kèm trích nguồn (ô / đoạn). Code kiểm: mã có trong master, chạy thử rule | Mặt hàng và giá đúng; rule đúng; mọi giá trị có nguồn | Chấm xong |
| **I3** | Phiên bản mới của file | 価格表 v3.1 → v3.2 | Lưu "hồ sơ bố cục" (vân tay: tên sheet, header, bộ cột) + chỗ admin sửa. Bản mới khớp thì tự áp lại, báo khác biệt (thêm, xoá, đổi giá). Không khớp thì hỏi admin | Khác biệt đúng; số chỗ phải sửa lại = 0 | Chấm xong |
| **I4** | PDF scan (FAX) | `05_受注書類/FAX注文書_やまびこ建設_20261024.pdf` | So sánh PaddleOCR PP-StructureV3, PaddleOCR-VL, NDLOCR-Lite (YomiToku chỉ để tham khảo vì giấy phép). OCR đọc trước, rồi gpt-oss trích đơn hàng. Đối chiếu hai bộ đọc; kiểm tra số lượng × đơn giá; mã phải có trong master | Mã, số lượng, giá đúng; chỗ lệch được đánh dấu; VRAM, giây / trang | Chấm xong |
| **I5** | PDF scan viết tay | `hr/スキャン_20260916_大阪営業所_休暇届.pdf` | Như I4. Thêm Qwen3-VL (4B/8B) trên vùng cắt cho chữ viết tay | Trường đúng; chỗ lệch được đánh dấu | Chấm xong |
| **I6** | Email | `04_問合せメール/` (4 eml + 1 txt) | Thư viện `email` (`policy.default`) → gpt-oss trích yêu cầu báo giá; file đính kèm quay lại bộ phân loại | Yêu cầu đúng; đính kèm được định tuyến | Chấm xong |
| **I7** | Knowledge cho RAG | 就業規則 mới/cũ (PDF), 運用細則 mới/cũ (docx), 計画的付与 (PDF), 社内FAQ (xlsx) | Docling / python-docx → chunk có trang hoặc điều khoản → (Milvus ở bước 7 của lộ trình chính) | Chunk đúng điều khoản; phân biệt bản cũ/mới; FAQ thành cặp hỏi–đáp | Chấm xong |
| **I8** | CSV, ảnh thiết bị, sơ đồ kết nối | **Chưa có data**: nhờ agent mù tạo (CSV cp932, ảnh nhãn thiết bị, sơ đồ mạng) | CSV: DuckDB + map cột. Ảnh: OCR + Qwen3-VL, mã phải đối chiếu master. Sơ đồ: OCR nút → hỏi VLM từng nút → người duyệt đường nối | Như trên | Chấm xong |
| **I9** | Dữ liệu trong hệ thống của khách | Nghiên cứu tài liệu | Connector chỉ đọc (DB view, REST API, file export), đồng bộ master hay hỏi trực tiếp, xác thực / phân quyền, có cần MCP không, hãng nào đã có MCP server | | Có báo cáo có nguồn |
| **I10** | Tổng hợp | Kết quả I1–I9 | Viết `docs/06_input_processing.md` | | Người dùng duyệt |

Thứ tự đề xuất: I1 → I3 → I2 (Excel, ưu tiên của đề) → I4 → I5 (scan) → I6 → I7 → I8 → I9 → I10. Người dùng có thể đổi thứ tự.

## 4. Cách làm (bắt buộc)

- **Từng bước.** Làm một ca, báo kết quả bằng tiếng Việt đơn giản, chờ feedback rồi mới sang ca sau.
- **Mỗi ca chạy 1 lần.** Thử LLM bằng 1 câu / 1 file, chạy 1 lần. Không chạy cả bộ test hay chạy lại nhiều lần.
- **Data mù.**
  - Không đọc `data/_answer_key/` khi build.
  - Chấm bằng một agent độc lập: chỉ đưa cho nó đáp án + output, nó viết báo cáo vào `reports/`.
  - Data mới thì nhờ agent không biết gì về dự án tạo ra (công ty giả 株式会社ミナトシステムズ), đáp án để riêng.
- **Không vá theo từng file.**
  - Parser và OCR chỉ làm phần đọc thô.
  - Phần hiểu cấu trúc theo vòng: LLM đề xuất → code kiểm tra → admin xác nhận → ghi nhớ.
  - Thước đo là số chỗ admin phải sửa, không phải máy tự đúng 100%.
- **Code quyết định.** LLM chỉ trích ý, phân loại, trả lời có trích dẫn, soạn nháp. Không bao giờ lấy số từ RAG để tính.
- **LLM:**
  - `openai/gpt-oss-20b` tại `http://10.0.0.44:8000/v1`, context 30.000 token, **chỉ đọc chữ** (không xem được ảnh).
  - Dùng `structured_outputs: {json, disable_any_whitespace: true}`, **không dùng `response_format`**.
  - `reasoning_effort: low`, temperature 0.
  - Tên enum phải tự giải thích nghĩa.
  - Đọc chữ từ trích dẫn gốc, vì model hay đổi tiếng Nhật sang romaji.
- **Môi trường:**
  - Python trong `.venv` (`.venv/bin/python -m pip install ...`).
  - GPU RTX 4060 Ti 16GB, AI-Callnext đang dùng khoảng 6,5GB.
  - Có Internet. Cài model OCR/VLM nào thì ghi rõ VRAM đo được.
- **Phạm vi:**
  - Không dùng `~/business-agent-demo` và `~/poc-business-agent`.
  - AI-Callnext chỉ để tham khảo cách làm, không gọi service của nó, không copy code.
- **Không commit git** nếu người dùng không yêu cầu.
- **Khi viết report cho người dùng:** chỉ ghi những gì đã chốt với người dùng. Daily report chỉ ghi kết quả tốt.

## 5. Câu hỏi còn mở (người dùng chốt)

| Câu hỏi | Giả định nếu chưa trả lời |
|---|---|
| Chọn bộ OCR nào làm chính? | Chưa chốt. I4/I5 so sánh rồi người dùng chọn |
| Có mua license YomiToku không? | Không, chỉ dùng tham khảo |
| Tạo thêm data mù (CSV, ảnh thiết bị, sơ đồ) cho I8? | Hỏi trước khi tạo |
| Có làm I9 (connector / MCP) không? | Có, nhưng làm sau Excel và scan |
| Có Excel thật đã ẩn danh không? | Chỉ dùng fake data, ghi rõ thiên lệch trong báo cáo |
