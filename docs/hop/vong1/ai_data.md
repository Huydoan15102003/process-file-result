# Vòng 1 — AI/Data Engineering: Advanced Input Processing (local)

Nguyên tắc: **code đọc và giữ cấu trúc, LLM chỉ gán nghĩa.** LLM không bao giờ chép lại giá trị ô. Nó chỉ trả về ánh xạ, nhãn, rule (JSON theo schema cố định, có trích dẫn). Sau đó code áp vào toàn bộ dữ liệu. Mọi giá trị đều có `src`.

## 1. Pipeline tổng thể

| Bước | Làm gì | Code / LLM |
|---|---|---|
| 1. Nhận dạng | magic bytes + đuôi file; PDF: đếm ký tự text layer mỗi trang → born-digital hay scan | Code |
| 2. Trích xuất → **Document IR** | Khối `Table` / `Text` / `Image` / `Note`. Mỗi khối có `src = {file_sha256, sheet!A1:F9 \| page+bbox, engine, confidence}` | Parser, OCR |
| 3. Phân loại khối | knowledge / master / price / rule / user_input / noise. Heuristic trước (có cột mã + cột số → master), sau đó LLM với enum cố định | Heuristic + LLM |
| 4. Ánh xạ schema | LLM ghép header vào trường chuẩn trong **schema registry** (product, price, location…, khai báo trong cấu hình theo domain). Không khớp → đề xuất entity mới để người duyệt | LLM đề xuất, code áp |
| 5. Chuẩn hóa | NFKC (全角→半角), parse ¥/円/カンマ, 和暦→ISO, あり/なし→bool, tách đơn vị (台, 拠点/月) | Code |
| 6. Lưu | master/giá → **bảng SQLite staging** · văn bản → chunk + vector + BM25 (dùng lại LocalAI), metadata trỏ tới master_ref · rule → **JSON Logic** · ghi chú ※ → gắn vào dòng/bảng, đồng thời sinh rule ứng viên | Code |
| 7. Duyệt | Màn hình so sánh: giá trị ↔ ô/vùng gốc (ảnh crop). Duyệt xong thì publish thành version có hash (theo mô hình AI-Callnext) | Người |

LLM local trả JSON không ổn định, nên dùng **decode có ràng buộc** (vLLM `guided_json` / llama.cpp GBNF / Ollama `format`), validate bằng pydantic, sai thì retry 1 lần kèm thông báo lỗi.

## 2. Excel phức tạp

- **Đọc:** openpyxl mở 2 lần. Lần `data_only=False` lấy công thức, lần `data_only=True` lấy giá trị cache. Nếu cache rỗng (file do code sinh) thì recalc bằng LibreOffice headless. Ngoài ra lấy: `merged_cells`, `cell.comment`, `number_format`, hàng/cột ẩn, **data validation** (dropdown → enum, ví dụ danh sách プラン), defined names, `ws.tables`. File `.xls` thì convert qua LibreOffice.
- **Ô merge:** lan giá trị xuống các ô con và đánh cờ `merged_from=A3`. Không xóa thông tin merge.
- **Nhiều bảng/sheet:** dựng lưới ô có dữ liệu, tìm thành phần liên thông (cho phép gián đoạn 1 ô), rồi cắt theo hàng/cột trống và theo đổi kiểu viền/nền. Một ô merge ngang phía trên bảng là tiêu đề bảng. Hàng chứa 合計/小計 là dòng tổng, không phải sản phẩm.
- **Header nhiều tầng:** chấm điểm từng hàng (tỉ lệ chuỗi, bold/fill, merge ngang, các hàng bên dưới có kiểu dữ liệu đồng nhất). Các hàng header liên tiếp được làm phẳng thành path, ví dụ `初期費用/単価`.
- **Ghi chú:** dòng dưới bảng bắt đầu bằng `※ * 注` thành khối Note gắn vào bảng. Marker `※1` trong ô được nối với chú thích `※1`. Ô kiểu "※2台まで" giữ nguyên văn và đưa sang bước trích rule (mục 6).
- **Quan hệ giữa sheet:** tách token công thức (openpyxl Tokenizer) để lấy tham chiếu `'商品マスタ'!B:D`, VLOOKUP/XLOOKUP/INDEX-MATCH → cạnh cột→cột. Thêm **inclusion dependency** theo giá trị: nếu tập giá trị cột X ⊆ tập giá trị cột khóa Y thì X là FK ứng viên. Công thức lặp chuẩn hóa về R1C1 (`=RC[-2]*RC[-1]`), giúp hiểu "金額 = 数量×単価" để sinh rule tính.
- **Biểu diễn cho LLM ("table card"):** tiêu đề, header path, profile từng cột (kiểu, distinct, unique?, 5 mẫu), 5–10 dòng đầu dạng **HTML có rowspan/colspan + `data-ref="B5"`** (markdown làm mất merge), notes, mẫu công thức. Không gửi cả sheet.

## 3. CSV / JSON / DB

- **CSV:** đoán encoding bằng charset-normalizer (cp932/Shift_JIS rất hay gặp), delimiter bằng `csv.Sniffer`, suy kiểu bằng pandas + bộ parse riêng (¥, 和暦, あり/なし).
- **Khóa:** cột unique + không null + tên có dạng コード/ID/No.
- **JSON:** dùng genson để suy schema. Object lồng thì làm phẳng theo JSONPath, mảng tách thành bảng con kèm khóa cha.
- **DB:** đọc PK/FK trực tiếp bằng SQLAlchemy `inspect`, không cần LLM. LLM chỉ viết mô tả nghĩa của bảng/cột.

## 4. Semi-structured & PDF scan

Tiền xử lý: render 300dpi, deskew/xoay (doc-orientation, UVDoc của PaddleOCR). PDF born-digital thì dùng text layer (PyMuPDF/pdfplumber), **không OCR**.

| Lựa chọn | Mạnh | Yếu |
|---|---|---|
| PaddleOCR 3 / PP-StructureV3 | Tiếng Nhật tốt; layout + bảng → HTML; có bbox; Apache-2 | Bảng không viền, ô merge dễ sai |
| Docling | IR đẹp, provenance trang+bbox, TableFormer; MIT | OCR tiếng Nhật yếu (phụ thuộc engine) |
| Surya/Marker | Layout, đọc thứ tự tốt | Giấy phép model hạn chế dùng thương mại |
| Qwen2.5-VL / Qwen3-VL | Đọc bảng/biểu mẫu/checkbox ra HTML/JSON; có grounding bbox | **Bịa số, bỏ sót dòng**; chậm |
| HunyuanOCR (đang dùng) | Nhẹ, end-to-end parse + spotting | Cần đo trên bảng tiếng Nhật của mình |

Đề xuất: HunyuanOCR hoặc PP-StructureV3 làm engine chính (text + bbox + cấu trúc bảng). VLM chạy trên **crop từng bảng** làm đường thứ hai. **So khớp các ô số giữa 2 engine**, ô lệch thì đánh dấu để người duyệt. Biểu mẫu: VLM trích key–value theo schema, đi kèm bbox.

## 5. Ảnh thiết bị / sơ đồ

**Làm được:**
- Phân loại ảnh (thiết bị, nhãn máy, sơ đồ, mặt bằng).
- Đọc tem/nameplate → model → fuzzy-match với master.
- Đếm vật thể rõ ràng, số lượng ít.
- Chuyển sơ đồ đơn giản thành danh sách node/edge (Switch PoE → 3 端末).

**Giới hạn:**
- Đo kích thước trên bản vẽ, CAD dày đặc, chữ nhỏ, đếm nhiều vật thể, topology phức tạp: độ tin thấp.

Kết quả từ ảnh luôn ở trạng thái `candidate` và **không bao giờ là nguồn của giá hay số lượng** nếu người chưa xác nhận.

## 6. Trích RULE

1. **Lọc câu bằng code:** câu có từ khóa 最大/まで/以上/以下/必須/不可/場合/あたり/ごと/※.
2. **LLM đề xuất** theo DSL cố định. Chỉ được dùng field id có trong registry:
```json
{"kind":"constraint","scope":"each:拠点","when":{"==":[{"var":"plan"},"A"]},
 "assert":{"<=":[{"var":"拠点.端末台数"},2]},"severity":"error",
 "source":{"file":"構成ガイド.pdf","loc":"p2 bbox[..]","quote":"Aプランは1拠点あたり最大2台"}}
```
   Rule tính phí (R004/R005) dùng loại `charge`: `{"item":"SETUP-001","qty":"count(拠点)"}`.
3. **Code kiểm tra:**
   - `quote` phải xuất hiện nguyên văn trong nguồn (sau NFKC).
   - field/op nằm trong whitelist, kiểu dữ liệu khớp.
   - Tự sinh **test biên** (2 台 → OK, 3 台 → vi phạm).
4. **Người duyệt:** xem câu gốc + rule diễn giải ngược sang tiếng Nhật + kết quả test biên rồi duyệt/sửa. Câu không map được thì giữ lại ở knowledge (RAG) và gắn cờ "rule chưa máy hóa". Ngoại lệ (「ただしBプランは4台」) phải tách thành rule riêng.

## 7. Đánh giá

**Fake data, mỗi file kèm gold JSON (ô, quan hệ, rule, src):**
- **F1 `価格表_2026.xlsx`:**
  - Các sheet 商品マスタ / 価格表 / オプション / 計算例.
  - Header 2 tầng 初期費用|月額費用 × 単価|単位; カテゴリ merge dọc.
  - 2 bảng trong một sheet; dòng 合計; ghi chú chân bảng ※1 "※2台まで".
  - VLOOKUP sang 商品マスタ; một công thức không có cache.
  - Cột 原価 bị ẩn; ¥ định dạng số lẫn "60,000円" dạng text, số 全角.
  - Dropdown プラン.
- **F2 `構成ガイド.pdf`** (born-digital): câu rule + ngoại lệ, bảng lồng trong text.
- **F3 bản scan của F2:** nghiêng 2–3°, một trang xoay 90°, 200dpi, dấu 印 đè lên bảng, bảng không viền.
- **F4 `見積依頼_FAX.pdf`:** biểu mẫu key–value, checkbox ☑, có chữ viết tay.
- **F5 `products.csv`:** cp932, ngày 令和; **một mã trùng nhưng giá lệch với F1** (xung đột giữa các nguồn).
- **F6 `options.json`** (lồng), **F7 `crm.sqlite`** (khách hàng/拠点, có FK).
- **F8:** ảnh tem thiết bị, sơ đồ PoE.

**Chỉ số:**
- Phát hiện bảng: IoU vùng ô.
- Header mapping: accuracy.
- **Độ đúng ô:** exact match sau chuẩn hóa; OCR đo bằng CER + **TEDS** cho cấu trúc bảng.
- **Quan hệ:** P/R của cạnh FK/công thức.
- **Mất thông tin:** recall "fact nguyên tử" (gồm chú thích, đơn vị, cột ẩn).
- **Tỉ lệ giá trị không có `src`:** phải bằng 0.
- Rule: P/R + tỉ lệ pass test biên + tỉ lệ quote nguyên văn.
- Công sức duyệt: số mục phải sửa / tổng số.
- **Kiểm tra cuối:** agent tính ra ¥285,000 / ¥24,000 từ master đã ingest.

So gold bằng script tất định. LLM chỉ chạy 1 lần mỗi file.

## 8. Phạm vi PoC 5 ngày (~2 ngày cho ingest)

**Làm thật:**
- Parser Excel: merge, công thức + cache, tách bảng, header nhiều tầng, ※, tham chiếu sheet.
- CSV có encoding/khóa.
- LLM: phân loại, ánh xạ schema, trích rule (JSON Logic + kiểm quote).
- Staging SQLite + màn duyệt đơn giản; lưu provenance.
- Eval trên F1, F2, F5.

**Chỉ thử 1 mẫu:**
- 1 trang F3: HunyuanOCR vs PP-StructureV3 vs Qwen-VL.
- 1 ảnh tem F8.
- 1 form F4.

**Chỉ đề xuất:**
- Topology sơ đồ/bản vẽ, chữ viết tay.
- Connector DB thật.
- Re-ingest có diff theo version.
- Voting nhiều engine.
- Học từ các sửa đổi của người duyệt.
