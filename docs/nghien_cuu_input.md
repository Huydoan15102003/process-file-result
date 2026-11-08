# Nghiên cứu Advanced Input Processing: xử lý nhiều loại dữ liệu

Ngày 2026-10-28. Đây là nghiên cứu tài liệu (desk research) theo `data input requirement.txt`, chưa phải kết quả thử nghiệm. Ba agent nghiên cứu độc lập đã thu thập nguồn. Các nguồn quan trọng nhất đã được kiểm tra lại là có thật (mục 9). Phần thử nghiệm trên data mù nằm ở mục 8.

## 1. Kết luận

1. **Không có công cụ nào xử lý tốt mọi loại dữ liệu.** Mỗi loại cần một bộ đọc riêng, nhưng mọi bộ đọc đều đổ về **một dạng trung gian chung (IR)**. Trong IR, mỗi giá trị mang theo nguồn gốc: `file!sheet!A1` với Excel, `trang + bbox` với PDF/ảnh, thứ tự đoạn với Word, Message-ID với email.
2. **Không đưa mọi thứ vào RAG.**
   - Bảng giá, master, lịch, số dư được lưu thành bảng và tra bằng code.
   - Ghi chú ※ và điều kiện cấu hình trở thành rule. AI chỉ soạn nháp, admin duyệt.
   - Chỉ văn bản tự do (quy định, hướng dẫn, FAQ) đưa vào RAG.
   - Các nghiên cứu năm 2025 (TableRAG, TAG) đều cho thấy cắt bảng thành đoạn văn để tìm theo vector thì làm hỏng cấu trúc và sai con số.
3. **Phần đọc thô giao cho parser hoặc OCR; phần hiểu cấu trúc giao cho AI.** Mọi đề xuất của AI đều qua **code kiểm tra** rồi **admin xác nhận**, và chỗ admin sửa được **ghi nhớ** theo bố cục file.
   - Nghiên cứu SpreadsheetLLM của Microsoft cho thấy LLM nhận diện bảng trên Excel chỉ đạt F1 khoảng 0,41–0,79. Vì vậy bước kiểm tra là bắt buộc.
   - Các sản phẩm thương mại (OneSchema, Flatfile, ABBYY, Azure DI) cũng dùng vòng "người xác nhận → nhớ lại" như vậy.
4. **gpt-oss chỉ đọc chữ.** Scan và ảnh cần OCR chạy trên máy. Đề xuất: **PaddleOCR 3.x** (Apache 2.0, có tiếng Nhật, có bbox của từng ô bảng) làm chính, **NDLOCR-Lite** (CC BY 4.0, chạy CPU) làm "người đọc thứ hai" để đối chiếu. Cả hai vừa với khoảng 10GB GPU còn trống.
5. **Hiện chưa có benchmark nào cho giấy tờ doanh nghiệp tiếng Nhật** (FAX, con dấu 印, chữ viết tay trên form). Bộ data mù của mình chính là bộ đo đó.

## 2. Phân loại dữ liệu: vai trò → nơi lưu

| Vai trò | Ví dụ trong data mù | Nơi lưu | Ai làm |
|---|---|---|---|
| Business data: master | 価格表 (giá, mặt hàng), 社員名簿, 会社カレンダー | Bảng master có version (`valid_from`, `source`, `cell_ref`) | Parser đọc; AI đề xuất map cột; admin duyệt; code tra cứu |
| Business data: rule | ※ trong 価格表, 導入条件・構成ガイド (docx), 運用細則 | Bảng rule ở dạng DSL có trích nguồn, chỉ chạy khi đã duyệt | AI soạn rule nháp kèm trích dẫn; code chạy thử trên ví dụ; admin duyệt |
| Business data: dữ liệu sống | 有給休暇管理表 (số dư phép) | Connector chỉ đọc, truy vấn cố định | Code |
| Knowledge | 就業規則 (PDF), 運用細則, 計画的付与 thông báo, 社内FAQ | Milvus (dense + BM25), chunk mang trang/điều khoản | Parser/OCR + chunk; LLM trả lời có [E1] |
| Mẫu biểu | 各種申請書様式 (xlsx), 見積書テンプレート | Schema các trường của form | AI đề xuất trường; admin duyệt |
| User input | 問合せメール (eml), FAX 注文書 (PDF ảnh), 休暇届 scan, câu chat | Case: giá trị có trạng thái + nguồn | OCR/parser; LLM trích; code kiểm tra |
| Ví dụ lịch sử | 見積書 đã gửi khách | Case mẫu để kiểm thử rule/tính giá | Parser; code so tính lại |

Cùng một file có thể chứa nhiều vai trò. Ví dụ, một sheet bảng giá vừa có bảng (master) vừa có ※ (rule). Vì vậy việc phân loại làm theo **từng vùng** trong file, không theo cả file.

## 3. Từng loại dữ liệu: các giải pháp và lựa chọn

### 3.1 Complex Excel

| Giải pháp | Giữ cấu trúc | Giữ nguồn ô | Ghi chú |
|---|---|---|---|
| **openpyxl tự viết (đang có)** | Đủ: công thức + giá trị, merge, màu, gạch ngang, comment, ※ | A1 đầy đủ | Đúng 1355/1355 ô. Yếu ở phần đoán header/tổng bằng luật |
| Docling (xlsx) | Tách nhiều bảng bằng flood-fill, giữ merge | Chỉ chỉ số hàng/cột | **Mất công thức** (`data_only=True`), không có logic header/tổng |
| MarkItDown | Gộp cả sheet thành 1 bảng | Không | Chính README nói "không dành cho độ trung thực cao" |
| Unstructured `partition_xlsx` | Tách subtable theo vùng liền | **Không có địa chỉ ô**, số hàng bị dồn | |
| python-calamine / pandas | Chỉ giá trị | Không | Nhanh khoảng 10 lần, dùng cho bảng phẳng rất lớn |
| SpreadsheetLLM / SheetCompressor (Microsoft, 2024) | Nén sheet quanh "mỏ neo" cấu trúc, giữ A1 | A1 | Chỉ có paper. Nén khoảng 25 lần token. F1 nhận diện bảng: GPT-4 0,41, fine-tune 0,72–0,79 |
| Render ảnh + VLM | Thấy bố cục | Yếu | Nghiên cứu: VLM hay rơi hoặc lệch ô; GPU không đủ chỗ |
| LlamaSheets, Azure DI (chỉ để tham khảo, cloud) | LlamaSheets phân vùng + header nhiều tầng | | Azure DI **không phân tích bảng trong XLSX** |

**Chọn:**
- Giữ parser tự viết làm nguồn sự thật.
- Thêm bước **LLM gán nhãn vùng** trên một "view thưa" có địa chỉ. Bước 3b đã thử: 2.121 token cho một sheet 方眼紙, 15,7 giây.
- Sheet lớn thì nén theo cách SheetCompressor: giữ các hàng gần mỏ neo, gộp các dãy cùng kiểu.
- Code kiểm tra: địa chỉ có thật, không sót ô, tổng khớp.
- Chưa có nghiên cứu nào riêng về 方眼紙. SoftBank (12/2025) thử với o3 trên cloud: 2/3 sheet đúng, khoảng 120 giây mỗi sheet.

### 3.2 Structured: CSV, JSON, Excel dạng bảng, Database

| Việc | Cách làm | Lý do |
|---|---|---|
| Mã ký tự CSV Nhật | Mặc định đọc `cp932`, sau đó thử `utf-8-sig`; chuẩn hoá ～/〜 | Agent đã thử trên máy: ①, 髙, ㈱, ～ **lỗi khi đọc bằng `shift_jis`** nhưng đúng khi đọc bằng `cp932` |
| Ghép cột lạ vào schema | Thuật toán so khớp (Valentine) hoặc embedding đề xuất ứng viên → LLM chọn, output theo schema → admin xác nhận → nhớ theo bộ tên cột | Theo mô hình Magneto (PVLDB 2025): model nhỏ lọc, LLM xếp hạng |
| Truy vấn | Nạp vào DuckDB hoặc Postgres, code tra cứu | Chính xác, có số dòng làm nguồn |
| Database của khách | **View chỉ đọc + truy vấn cố định có tham số**. Không để LLM tự viết SQL | Prompt injection vào SQL thành công trên cả 7 LLM được thử (arXiv 2308.01990). CVE-2026-12045 (pgAdmin AI Assistant): nội dung trong DB thoát được transaction READ ONLY |

### 3.3 Semi-structured: biểu mẫu, Word, email

| Loại | Cách làm |
|---|---|
| Word (docx) | python-docx `iter_inner_content()` giữ đúng thứ tự đoạn và bảng; Docling dùng để đối chiếu. Docx không có số trang cố định, nên nguồn ghi theo "đoạn số / bảng số" |
| Email | Thư viện `email` chuẩn với `policy.default`. Mỗi file đính kèm quay lại bộ phân loại như một file mới. `.msg` cần extract-msg (GPL-3.0, phải xem xét giấy phép) |
| Biểu mẫu (form) | Dùng chung schema "cặp nhãn → giá trị" với vùng form trong Excel (bước 3b đã dùng) |
| pandoc | Không dùng làm chính: bảng phức tạp có thể vỡ, giấy phép GPL |

### 3.4 Unstructured: văn bản tự do lẫn bảng và ảnh

- PDF có lớp chữ và docx: dùng Docling để lấy bố cục (tiêu đề, đoạn, bảng, hình) với trang + bbox.
- Văn bản được chunk vào RAG. Bảng bên trong được đưa sang luồng bảng (mục 3.1). Hình được đưa sang luồng ảnh (mục 3.6).
- Bỏ đầu trang, chân trang, mục lục (theo hướng dẫn RAG của Microsoft).

### 3.5 Scanned PDF (OCR + bố cục)

| Công cụ | Tiếng Nhật | Bảng | bbox | VRAM | Giấy phép |
|---|---|---|---|---|---|
| **PaddleOCR 3.x**: PP-OCRv5/v6 + PP-StructureV3 | v5 nhận chữ Nhật 0,737 (v4 0,462), chữ dọc 0,93 | Có, kèm toạ độ ô | Dòng, ký tự, ô | Nhỏ | **Apache 2.0** |
| **PaddleOCR-VL** 0.9B | **Tốt nhất với chữ dọc tiếng Nhật thật: CER 20,1, các model khác 67,9–182** (LREC 2026) | TEDS 90,65 | Theo khối | Nhỏ (chưa có số GB chính xác) | Apache 2.0 |
| **NDLOCR-Lite** (Thư viện Quốc hội Nhật) | Dọc/ngang, viết tay | Không | Có | **CPU** | **CC BY 4.0** |
| YomiToku | Chuyên tiếng Nhật, có viết tay, có trích trường | Có (bảng kẻ ô) | Có | < 8GB | **CC BY-NC-SA: không dùng thương mại nếu không mua license** |
| Docling (+ RapidOCR/Tesseract jpn) | Japanese "experimental" | TableFormer | DoclingDocument | Nhẹ | MIT |
| MinerU, dots.ocr, GLM-OCR, HunyuanOCR, DeepSeek-OCR | Không có bằng chứng tiếng Nhật; DeepSeek-OCR hỏng chữ dọc (CER 182) | Tốt trên OmniDocBench (chỉ Anh/Trung) | | 4–8GB | Nhiều điều kiện: HunyuanOCR loại trừ EU/UK/Hàn; MinerU cần ghi nguồn khi quy mô lớn |
| olmOCR 2 (7B) | Thiên tiếng Anh | | Không | ≥ 12GB, **không vừa** | Apache 2.0 |

**Chọn:**
- Chính: **PaddleOCR PP-StructureV3** cho trang thường, **PaddleOCR-VL** cho trang khó (chữ dọc, bảng phức tạp, con dấu).
- Người đọc thứ hai: **NDLOCR-Lite** trên CPU.
- Hai bên đọc khác nhau thì đánh dấu để người xem.
- YomiToku chỉ dùng nếu công ty mua license.

**Nguyên tắc quan trọng:**
- **OCR đọc trước, sau đó LLM mới trích.** Nghiên cứu năm 2026 đo được F1 trung vị 93,5% khi đọc trước rồi trích, so với 68,6% khi để VLM trích trực tiếp. Cách này hợp với gpt-oss chỉ đọc chữ.
- **VLM tự ý "sửa" chữ lạ thành chữ quen.** olmOCR-2 đổi 58,6% từ bị xáo trộn, trong khi Tesseract không đổi từ nào. Mã sản phẩm như `EL-ML300D` chính là loại chữ dễ bị "sửa", nên không bao giờ lấy VLM làm nguồn duy nhất cho mã hay số.

### 3.6 Ảnh: ảnh thiết bị, bản vẽ, sơ đồ kết nối

- **Đọc nhãn, model trên ảnh thiết bị:** dùng Qwen3-VL 4B/8B (Apache 2.0). Bản 8B INT4 cần khoảng 5GB (ước tính). Model này có điểm viết tay tiếng Nhật tốt nhất trên JaWildText (0,79). Mã đọc ra phải được **đối chiếu với master** (có tồn tại mã đó không), không dùng thẳng.
- **Sơ đồ kết nối:** VLM tìm nút khá tốt nhưng **bỏ sót đường nối**. Ví dụ Qwen2.5-VL-72B đạt F1 76 với nút nhưng chỉ 47,5 với đường nối; với flowchart, Qwen2-VL-7B chỉ đạt 0,107. Cách làm tốt hơn:
  1. OCR lấy nhãn các nút kèm bbox.
  2. Cắt ảnh quanh từng nút, hỏi VLM nút đó nối tới đâu.
  3. Code kiểm tra đầu mút có hợp lệ không.
  4. Người duyệt lại các đường nối.
- Không dùng Gemma 3 cho tiếng Nhật (viết tay: 12B đạt 0,51, 4B đạt 0,20).

## 4. Kiến trúc đề xuất

| Bước | Việc | Parser / code | AI | Người |
|---|---|---|---|---|
| 0. Nhận file | Hash, loại trùng, lưu metadata | ✔ | | |
| 1. Phân loại | Định dạng file; khớp "dấu vân tay bố cục" với hồ sơ đã lưu | ✔ (mimetype, vân tay) | Chỉ khi chưa từng gặp | |
| 2. Đọc thô | openpyxl / python-docx / email / Docling / PaddleOCR (+ NDLOCR-Lite) | ✔ | VLM cho trang khó | |
| 3. IR chung | Phần tử + nguồn `{doc_hash, sheet, cell, formula, page, bbox}` | ✔ | | |
| 4. Hiểu cấu trúc + định tuyến | Vùng bảng / form / ※ / văn bản → master / rule / RAG / case | | ✔ đề xuất (schema cố định) | |
| 5. Kiểm tra | Địa chỉ có thật, không sót, tổng khớp, số lượng × đơn giá, mã có trong master, hai OCR khớp nhau | ✔ | | |
| 6. Xác nhận | Màn hình: giá trị cạnh nguồn, khác biệt so với bản trước | | | ✔ admin |
| 7. Ghi nhớ | Hồ sơ theo vân tay bố cục: vùng, map cột, chỗ bỏ qua | ✔ | | |
| 8. Lưu | Postgres/DuckDB master có version; bảng rule đã duyệt; Milvus cho văn bản | ✔ | | |
| 9. Dùng | Code tra cứu, tính, chạy rule; LLM trích ý và trả lời có trích dẫn | ✔ | ✔ ở rìa | |
| 10. Theo dõi | Xung đột nguồn, bảng giá hết hạn, file không khớp hồ sơ nào | ✔ | | |

Khi có bản file mới, ví dụ 価格表 v3.3:
- Nếu khớp vân tay bố cục, áp lại hồ sơ đã lưu bằng code. AI chỉ được gọi cho phần khác biệt, và admin chỉ duyệt phần thay đổi (thêm 2 mặt hàng, đổi 5 giá).
- Mỗi dòng master có hai mốc thời gian: hiệu lực từ ngày nào, và nạp vào lúc nào.

## 5. Trả lời 6 câu hỏi ở mục 4 của yêu cầu

| Câu hỏi | Trả lời |
|---|---|
| Có giữ được cấu trúc và quan hệ dữ liệu không? | Excel: có, với parser tự viết (công thức, tham chiếu chéo sheet, ※ ↔ ô). Công cụ có sẵn đều mất một phần. Scan: giữ được bảng + bbox với PP-StructureV3; quan hệ giữa các tài liệu do bước định tuyến và master tạo ra |
| Có hiểu đúng bảng biểu phức tạp không? | Luật đọc chỉ đúng với bố cục phổ biến. LLM đúng nhiều hơn nhưng vẫn sai (F1 0,41–0,79 trong các nghiên cứu). Cần code kiểm tra + admin xác nhận |
| Có bị mất hay đọc sai thông tin không? | Excel: không mất giá trị (1355/1355). OCR/VLM: có rủi ro đọc sai và "sửa" chữ, nên dùng hai bộ đọc đối chiếu, kiểm tra số học và đối chiếu master |
| Dùng được cho RAG, Search, Calculation không? | Có, nếu định tuyến đúng: văn bản vào RAG; bảng thành master để Search và Calculation; ※ thành rule để Validation. Tính toán không bao giờ lấy số từ RAG |
| Phần nào cần AI, phần nào parser/DB/logic? | Xem bảng mục 4. AI chỉ ở bước "hiểu cấu trúc", soạn rule nháp và trích ý người dùng. Đọc thô, kiểm tra, lưu, tính toán đều là parser, DB, code |
| Có tái sử dụng cho nghiệp vụ khác không? | Có. Bộ đọc, IR, kiểm tra, màn hình xác nhận, hồ sơ ghi nhớ đều không biết domain. Đổi nghiệp vụ chỉ đổi schema đích (master, rule) |

Local AI hiện tại (khảo sát qua AI-Callnext, `docs/khao_sat_ai_callnext.md`):
- Chỉ nhận PDF, txt, md. Excel bị in ra PDF rồi OCR, nên mất sheet, ô và công thức.
- OCR bằng HunyuanOCR, không có layout hay bbox.
- Mọi tài liệu đều đưa vào RAG, không có bước tách bảng master.

Nghiên cứu này bổ sung đúng các chỗ còn thiếu đó.

## 6. Rủi ro

1. **Không có benchmark giấy tờ tiếng Nhật.** FAX, con dấu đè lên chữ, viết tay trên form chưa ai đo, nên phải tự đo trên data mù.
2. **Giấy phép:**
   - YomiToku: không được dùng thương mại.
   - Marker/Surya: phải trả phí khi doanh thu hoặc vốn trên 5 triệu USD.
   - HunyuanOCR: giới hạn lãnh thổ (EU, UK, Hàn Quốc).
   - extract-msg, pandoc: GPL.
3. **VLM tự ý sửa chữ và hỏng chữ dọc**, nên không dùng VLM làm nguồn duy nhất cho mã hay số.
4. **Đường nối trong sơ đồ không đáng tin** (F1 khoảng 0,1–0,6), nên luôn cần người duyệt.
5. **VRAM:** GPU 16GB đang bị các tiến trình của AI-Callnext dùng khoảng 6,5GB. TEI của mình (bước 7) cũng sẽ cần chỗ. Số GB của OCR/VLM phần lớn là ước tính, phải đo khi chạy chung.
6. **Ước lượng thấp hơn thực tế:** điểm sẽ cao giả nếu sửa theo chính bộ đáp án. Cần thêm một bộ file mới chỉ dùng để đo.

## 7. Phạm vi không làm lại

Theo yêu cầu, không làm lại Document Processing thông thường (Word, Manual, PowerPoint dạng văn bản cho RAG). Phần này chỉ dùng Docling như có sẵn.

## 8. Kế hoạch thử trên data mù (mỗi ca chạy 1 lần, agent độc lập chấm)

| # | Loại | File | Thử | Đo |
|---|---|---|---|---|
| I1 | Complex Excel | 11 file xlsx | LLM gán vùng + code kiểm tra (bước 3b) | Số chỗ admin phải sửa / file; số lỗi code tự bắt |
| I2 | Excel → master + rule | 価格表 v3.2 + 構成ガイド docx | Map cột vào master; ※ và điều kiện thành rule nháp có trích dẫn | Mặt hàng/giá đúng; rule đúng; rule nào có nguồn |
| I3 | Version | 価格表 v3.1 → v3.2 | Khớp vân tay, áp lại hồ sơ, báo khác biệt | Khác biệt đúng; số chỗ phải sửa lại = 0 |
| I4 | Scan FAX | 受注書類 FAX PDF | PP-StructureV3 vs PaddleOCR-VL vs NDLOCR-Lite → gpt-oss trích đơn hàng | Mã, số lượng, giá đúng; khớp đối chiếu; mã có trong master |
| I5 | Scan viết tay | 休暇届 scan | Như I4 + Qwen3-VL trên vùng cắt | Trường đúng; chỗ hai bộ đọc lệch được đánh dấu |
| I6 | Email | 4 eml + 1 txt | Thư viện `email` → trích yêu cầu → file đính kèm qua bộ phân loại | Yêu cầu đúng; file đính kèm được định tuyến |
| I7 | Knowledge | 就業規則 PDF mới/cũ, 運用細則 docx | Docling → chunk có trang/điều khoản → Milvus | Câu hỏi có trích dẫn đúng điều khoản; phân biệt bản cũ/mới |
| I8 | CSV / ảnh thiết bị / sơ đồ | **Data mù chưa có** | Nhờ agent mù tạo thêm: CSV cp932, ảnh nhãn thiết bị, sơ đồ kết nối | Như trên |

Thứ tự đề xuất là I1 → I2 → I3 (Excel, ưu tiên của đề), rồi I4 → I5 (scan), sau đó I6, I7, I8.

## 9. Nguồn chính (đã mở; các bài 2026 đã kiểm tra lại là có thật)

- SpreadsheetLLM (Microsoft, 2024): https://arxiv.org/abs/2407.09025
- SpreadsheetBench 2 (2026), agent tốt nhất đạt 34,89%: https://arxiv.org/abs/2606.29955
- TableRAG (2025): https://arxiv.org/abs/2506.10380
- TAG (CIDR 2025): https://arxiv.org/abs/2408.14717
- Business rules BREX (2025–2026): https://arxiv.org/abs/2505.18542
- Chữ dọc tiếng Nhật trên MLLM (LREC 2026): https://arxiv.org/abs/2511.15059
- JaWildText (2026): https://arxiv.org/abs/2603.27942
- VLM đọc hay viết lại (2026): https://arxiv.org/abs/2607.21617
- Docling, mã nguồn backend Excel: https://github.com/docling-project/docling/blob/main/docling/backend/msexcel_backend.py
- MarkItDown: https://github.com/microsoft/markitdown
- Unstructured `partition_xlsx`: https://github.com/Unstructured-IO/unstructured
- PaddleOCR: https://github.com/PaddlePaddle/PaddleOCR
- PaddleOCR-VL: https://huggingface.co/PaddlePaddle/PaddleOCR-VL
- NDLOCR-Lite: https://github.com/ndl-lab/ndlocr-lite
- YomiToku (CC BY-NC-SA): https://github.com/kotaro-kinoshita/yomitoku
- OmniDocBench: https://github.com/opendatalab/OmniDocBench
- olmOCR: https://github.com/allenai/olmocr
- Qwen3-VL: https://github.com/QwenLM/Qwen3-VL
- Valentine: https://github.com/delftdata/valentine
- Magneto: https://arxiv.org/abs/2412.08194
- P2SQL injection: https://arxiv.org/abs/2308.01990
- CVE-2026-12045 (pgAdmin AI Assistant): https://cve.threatint.com/CVE/CVE-2026-12045
- Azure DI layout (XLSX không phân tích bảng): https://learn.microsoft.com/en-us/azure/ai-services/document-intelligence/prebuilt/layout
- Hướng dẫn chuẩn bị dữ liệu cho RAG (Microsoft): https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/rag/rag-preparation-phase
- OneSchema, ghi nhớ cách ghép cột: https://docs.oneschema.co/changelog/historical-column-matching-intelligence
- SoftBank thử LLM đọc Excel: https://www.softbank.jp/biz/blog/cloud-technology/articles/202512/genai-excel/
