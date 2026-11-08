# Tiêu chuẩn xử lý input theo loại file (từ dễ đến khó)

Ngày: 2026-11-04. Bản nháp chờ duyệt.

**Nguồn:**
- Yêu cầu của anh Tuấn: `data input requirement.txt`, `task_require.txt`.
- Khảo sát code LocalAI: `~/LocalAI/embedding`, `chat`, `dispatcher`, `summary_engine`, `data_verification`.
- Các benchmark đọc tài liệu công khai năm 2025–2026: OmniDocBench, olmOCR-Bench, ParseBench, MDPBench, XFUND.
- Những gì dự án này đã làm và đã đo.

Các ngưỡng "đạt" dưới đây là **đề xuất**, sẽ chốt lại sau khi đo lần đầu.

---

## 1. Hai trục khó

Một file có thể dễ đọc nhưng khó hiểu, nên mỗi file được xét trên hai trục riêng:

- **Đọc**: lấy ra đủ chữ, số, bảng và vị trí, không mất, không sai.
- **Hiểu**: biết cái gì là gì, ví dụ bảng giá, mã hàng, số lượng hay quy tắc, và nó liên quan tới dữ liệu nào khác.

Ví dụ:
- Email `.txt` khách gửi: **đọc dễ** (bậc R1), nhưng **hiểu khó** (bậc U3), vì phải rút ra yêu cầu từ câu chữ tự do.
- File scan bảng giá in máy: **đọc khó** (bậc R5), nhưng nếu đọc đúng thì **hiểu dễ**, vì sau đó xử lý như Excel.

---

## 2. Tiêu chuẩn chung (mọi loại file đều phải đạt)

| # | Tiêu chuẩn | Cách kiểm |
|---|---|---|
| C1 | **Không mất thông tin mà không báo.** Mọi nội dung hoặc có trong kết quả, hoặc nằm trong danh sách "đã bỏ, vì sao" | So số ký tự và số ô đầu vào với đầu ra |
| C2 | **Giá trị nào cũng có nguồn.** Ghi file (md5), sheet và ô, hoặc trang và vị trí, hoặc dòng trong email; kèm bộ đọc và phiên bản model | Bấm vào giá trị trên màn hình thì mở đúng chỗ gốc |
| C3 | **Giữ cấu trúc:** bảng giữ hàng/cột (cả ô gộp), tiêu đề giữ cấp, giữ thứ tự đọc, giữ header/footer | So với cấu trúc gốc |
| C4 | **Giữ nguyên văn gốc.** Chỉ khóa để so khớp mới chuẩn hóa (NFKC, bỏ khoảng trắng). Tiền dùng Decimal, không dùng float | Lưu giá trị gốc cạnh giá trị đã chuẩn hóa |
| C5 | **Ghi rõ giá trị đến từ đâu:** `lớp chữ`, `OCR`, hay `AI suy ra`. Giá trị không chắc phải gắn cờ "cần xem" | Mỗi giá trị có trường `how` và `unsure` |
| C6 | **Bộ đọc làm trước, AI chỉ làm phần bộ đọc không làm được.** AI trả JSON theo schema, phải kèm câu hoặc ô gốc, và code kiểm câu/ô đó có thật | Ý nào không có câu gốc khớp thì bị loại |
| C7 | **Lỗi một phần không làm hỏng cả file.** Trang hoặc sheet lỗi được đánh dấu riêng. Cùng md5 thì không xử lý lại | Thử với file có một trang hỏng |
| C8 | **Từ chối phải có lý do:** quá dung lượng, có mật khẩu, ảnh quá mờ, mã hóa không chắc. Không đoán bừa | Mỗi lần từ chối có mã lý do |
| C9 | **Người dùng sửa được.** Chỗ đã sửa được nhớ theo md5 của file và tự áp dụng lần sau | Đưa lại cùng file, không phải sửa lại |

**LocalAI hiện vi phạm các tiêu chuẩn sau:**
- C1: OCR bỏ header/footer, embedding cắt chữ ở 16.384 ký tự mà không báo.
- C2: số trang luôn là `-1`.
- C3: bảng bị làm phẳng, mất cấp tiêu đề.
- C6: file có chữ sẵn vẫn bị OCR.
- C7: một trang OCR lỗi làm hỏng cả file.

---

## 3. Trục ĐỌC: các bậc từ dễ đến khó

| Bậc | Loại file (theo nhóm của anh Tuấn) | Ví dụ | Ai làm | Tiêu chuẩn đạt (đề xuất) | LocalAI | Dự án này |
|---|---|---|---|---|---|---|
| **R1** | Dữ liệu có cấu trúc: CSV, JSON, Excel dạng một bảng, dữ liệu từ DB | Danh mục sản phẩm xuất CSV | Bộ đọc | 100% ô đúng. Mã hóa đúng, thử theo thứ tự `utf-8-sig` → `cp932` → bộ dò. Kiểm theo schema, lỗi chỉ ra dòng/ô | ✅ CSV/Excel qua `data_verification`. Đoán mã hóa khá tốt | ⬜ Chưa có CSV/JSON. Excel ✅ |
| **R2** | File có sẵn chữ: txt, md, eml, docx, pptx, html | Email yêu cầu, tài liệu hướng dẫn cấu hình | Bộ đọc | 0 ký tự mất. Bảng đúng 100% hàng/cột. Email đủ 100% trường header, tách được thư cũ và chữ ký | ❌ txt/docx/pptx bị chuyển thành ảnh rồi OCR. Không đọc được eml và html | ✅ txt, eml, docx (0 ký tự mất, 11/11 bảng). ⬜ pptx, html |
| **R3** | Excel phức tạp: nhiều sheet, nhiều bảng trong một sheet, ô gộp, công thức, quan hệ giữa các sheet | Bảng giá nhiều sheet, báo giá cũ | Bộ đọc + AI phân loại | Tìm đúng vùng bảng ≥ 95%. Đúng vai trò cột ≥ 95%. Đọc được 100% công thức. Quan hệ giữa các bảng ≥ 90%. Chỉ dữ liệu holdout mới tính | ❌ Không có phần này cho RAG | ✅ Đã làm: M1–M3 và đọc công thức. Đã chạy holdout cho sales, realestate và license (`reports/holdout*.md`) |
| **R4** | PDF có chữ (xuất từ phần mềm) | Báo giá hoặc catalog xuất PDF | Bộ đọc. AI chỉ dùng khi lớp chữ hỏng | So với lớp chữ: lệch ≤ 0,5% ký tự. Bảng có kẻ: TEDS ≥ 0,95. Bảng không kẻ: TEDS ≥ 0,90. Phát hiện 100% lớp chữ hỏng (`(cid:…)`, chữ rác) | ⚠️ Vẫn OCR như ảnh | ✅ Đọc lớp chữ, trang và vị trí; bảng có kẻ. ⚠️ Chưa làm bảng không kẻ, chưa kiểm lớp chữ hỏng |
| **R5** | PDF scan / FAX in máy, rõ nét | FAX đơn đặt hàng, bảng giá scan | OCR + model nhìn ảnh | Lệch ≤ 2% ký tự in. TEDS ≥ 0,85. **Mọi số trong cột tiền hoặc số lượng: đúng, hoặc bị gắn cờ sau khi kiểm chéo phép tính.** Ảnh dưới ngưỡng thì từ chối | ✅ HunyuanOCR, bảng dạng HTML (sau đó bị làm phẳng). Chỉ giữ trang đầu của file TIFF nhiều trang | ❌ Mới đánh dấu "cần OCR" |
| **R6** | Ảnh chụp hoặc screenshot: nghiêng, mờ, có ghi chú vẽ đè, chữ tay, chữ dọc | Ảnh chụp báo giá bằng điện thoại | Model nhìn ảnh | Không đưa thẳng vào tính toán. **Mọi giá trị đều "cần xác nhận"**, kèm mảnh ảnh gốc. Đo: tỉ lệ tìm đủ các trường chính | ⚠️ Cùng OCR, ảnh chuyển đen trắng (mất màu dấu và ghi chú), không kiểm | ❌ |
| **R7** | Ảnh không phải văn bản: ảnh thiết bị, bản vẽ, sơ đồ kết nối | Ảnh nhãn thiết bị, sơ đồ mạng | Model nhìn ảnh | Chỉ trích thông tin **kiểm lại được** (mã model trên nhãn, số cổng, tên thiết bị trên sơ đồ), kèm vị trí trên ảnh. Phần mô tả chỉ để tìm kiếm (RAG) | ❌ Có code mô tả ảnh nhưng không dùng tới | ❌ |

**Đo thế nào:**
- So ký tự: tính tỉ lệ lệch ký tự (CER) sau khi chuẩn hóa NFKC và bỏ khoảng trắng. Tiếng Nhật không đo theo từ.
- Bảng: TEDS, so cây HTML của bảng.
- Mức tốt nhất công khai hiện nay để tham khảo:
  - OmniDocBench v1.6 (nhiều loại tài liệu): lệch chữ khoảng 2,4%, TEDS khoảng 0,97.
  - Ảnh chụp lại bằng máy (Real5): điểm tổng giảm khoảng 3 điểm.
  - Bản scan cũ: olmOCR-2 chỉ đạt 48,3% (olmOCR-Bench).

---

## 4. Trục HIỂU: các bậc từ dễ đến khó

| Bậc | Việc | Ví dụ | Ai làm | Tiêu chuẩn đạt (đề xuất) |
|---|---|---|---|---|
| **U1** | Xác định bảng hoặc tài liệu là loại gì, cột nào là gì | Bảng giá hay báo giá; cột mã, tên, giá | AI phân loại + code kiểm kiểu dữ liệu | Đúng ≥ 95%. Câu trả lời được lưu lại, cùng file không hỏi lại |
| **U2** | Rút quy tắc và điều kiện có sẵn | Công thức (giá loại B = giá loại A × 0,9), thuế, làm tròn; câu 「価格表と異なる場合は価格表を優先」 | Công thức: bộ đọc. Câu chữ: AI + trích câu gốc | Công thức đọc được 100%. Quy tắc dạng câu: đúng ≥ 90%, 100% có câu gốc tồn tại |
| **U3** | Trích yêu cầu từ văn bản tự do | Email: khách hàng, mã hàng, số lượng, địa điểm, ngày cần, số báo giá cũ, thay đổi được xin | AI trả JSON theo schema + code kiểm câu gốc | Tính F1 theo từng trường, với các trường chính ≥ 0,90. **0 trường không có câu gốc.** Trường thiếu ghi "thiếu", không tự điền |
| **U4** | Nối thông tin giữa nhiều file | Mã trong email nối tới bảng giá; số báo giá nối tới file báo giá; thư trả lời nối tới thư gốc; FAX nối tới báo giá; bản cũ nối tới bản mới | Code (khóa, công thức, message-id); AI chỉ gợi ý | Nối đúng ≥ 95%. Liên kết chỉ là gợi ý thì người dùng phải xác nhận |
| **U5** | Hiểu ngầm hoặc mơ hồ | 「前回と同じ」, khách nói tên thường gọi thay vì mã, điều kiện phụ thuộc ngày | AI + hỏi lại người dùng | Không tự quyết. Đưa ra lựa chọn và nói rõ vì sao |

---

## 5. Theo mục đích: mỗi loại dữ liệu lưu ở đâu

Không phải dữ liệu nào cũng đưa vào RAG.

| Mục đích | Ví dụ | Lưu ở đâu | Tiêu chuẩn riêng |
|---|---|---|---|
| **Business Data** | Product Master, Price List, Configuration, Business Rules | **Bảng master** trong DB, có khóa, phiên bản, ngày hiệu lực và nguồn từng ô | Có bản mới thì đóng hiệu lực bản cũ, không ghi đè. Tra giá theo ngày ra đúng bản đang hiệu lực. Quy tắc tính lưu thành rule chạy được, không để dạng chữ |
| **Knowledge** | Hướng dẫn cấu hình, manual, quy định | **RAG**: chia đoạn theo mục, kèm đường dẫn mục, trang, phiên bản. Phần là quy tắc hoặc bảng thông số thì tách sang master hoặc rule | Mỗi câu trả lời trích được đoạn và trang. Chỉ dùng bản đang hiệu lực |
| **User Input** | Chat, email, file khách gửi (báo giá cũ, FAX, ảnh) | **Hồ sơ yêu cầu**: từng trường + câu gốc + trạng thái (đủ / thiếu / cần xác nhận) | Áp dụng U3 và U4. Danh sách trường còn thiếu dùng để agent hỏi lại |

---

## 6. Phần nào dùng AI, phần nào dùng code

| Dùng code (bộ đọc, DB, logic) | Dùng AI |
|---|---|
| Đọc chữ, bảng, ô, công thức, header email, lớp chữ PDF | Phân loại bảng và tài liệu, vai trò cột (U1) |
| Quan hệ qua công thức, khóa và message-id; phiên bản theo tên và ngày | Rút quy tắc dạng câu (U2), trích yêu cầu (U3) |
| Kiểm tổng, thuế, đơn giá × số lượng, ngày hiệu lực | OCR và dựng bảng từ ảnh (R5–R7) |
| Kiểm câu gốc AI trích có thật trong văn bản | Gợi ý liên kết khi không có khóa chung (U4) |
| Lưu phiên bản, tra giá theo ngày | Nhận ra ý ngầm hoặc mơ hồ để hỏi lại (U5) |

Phần lớn khối lượng nằm ở cột code: chạy nhanh, không tốn tiền GPU, kết quả lặp lại được, và dùng lại được cho nghiệp vụ khác.

---

## 7. Cách test để không tự đánh lừa

1. **Dev và holdout tách riêng** theo `docs/quy_trinh_chong_overfit.md`. Chỉ số trên holdout mới được ghi là kết quả.
2. **Tự sinh đáp án cho R4–R6:**
   - Lấy các file Excel dev, xuất ra PDF bằng LibreOffice.
   - Từ PDF tạo ảnh, rồi làm mờ, xoay nghiêng, giả FAX.
   - Đọc lại và so với ô gốc. Như vậy chấm được tự động, không phải dò tay.
3. **U3:** dùng email do agent mù tạo, kèm đáp án viết sẵn. Ví dụ là các email của những công ty holdout.
4. **Mỗi bậc có một bộ file mẫu cố định.** Khi sửa code, chạy lại để biết có làm hỏng bậc khác không.

---

## 8. Công cụ được dùng (license)

Chỉ dùng license thoải mái (MIT, Apache, BSD, MPL); không dùng GPL, AGPL, hay license cấm thương mại. License đã kiểm ngày 2026-11-04.

| Được dùng | Tránh hoặc cần pháp chế xem |
|---|---|
| pdfplumber, python-docx, Camelot (MIT) | PyMuPDF (AGPL) |
| charset-normalizer, jsonschema (MIT) | MinerU: có điều kiện thương mại; một số bản model là AGPL |
| Docling, Granite-Docling (MIT/Apache; tiếng Nhật mới thử nghiệm) | HunyuanOCR, model LocalAI đang dùng: Tencent Community License, loại trừ EU/UK/Hàn, cấm dùng output để train |
| PaddleOCR, PP-StructureV3, **PaddleOCR-VL** (Apache, có tiếng Nhật) | Model Marker/Surya: OpenRAIL, chỉ miễn phí dưới 5 triệu USD doanh thu |
| Tesseract (Apache, có `jpn`, `jpn_vert`) | YomiToku: CC BY-NC-SA, cấm thương mại |
| Qwen3-VL, Gemma 4 (Apache), GLM-OCR (MIT) | Nanonets-OCR2, dots.ocr: có điều khoản thêm |

---

## 9. Đề xuất phạm vi

| Bậc | Làm gì | Lý do |
|---|---|---|
| R1, R2 | **Làm cho đủ:** thêm CSV, JSON, pptx, html | Dễ. Gần như chỉ dùng bộ đọc |
| R3 | **Đã có.** Giữ nguyên, chỉ sửa khi holdout chỉ ra lỗi | |
| U1–U4 trên R1–R3 | **Làm tiếp ngay, nhất là U3** (hiểu email và yêu cầu) | Đây là chỗ tạo giá trị cho bài Sales Estimate. Dữ liệu hiện có chủ yếu ở đây: 37/39 file không phải Excel trong `data/raw` là file có sẵn chữ, chỉ 2 file là scan |
| R4 | Làm bảng không kẻ và kiểm lớp chữ hỏng khi có PDF báo giá thật | Độ khó trung bình |
| R5 | **Không tự xây.** Gọi dịch vụ OCR LocalAI đang có, hoặc PaddleOCR-VL nếu cần license sạch. Lấy kết quả về rồi áp C5 và kiểm chéo phép tính | Khó, LocalAI đã có sẵn |
| R6, R7 | Chưa làm. Chỉ ghi nhận và từ chối có lý do | Rất khó. Các benchmark đều giảm mạnh với ảnh chụp và chữ không phải Latin |

## 10. Cần quyết

1. Đồng ý các ngưỡng "đạt" ở mục 3 và 4 làm mức khởi điểm không?
2. Đồng ý phạm vi ở mục 9 không: R1–R4 và U1–U4 làm trước, R5 dùng lại LocalAI, R6–R7 để sau?
3. Cho phép sinh bộ test PDF và ảnh từ Excel dev (mục 7.2) không?
