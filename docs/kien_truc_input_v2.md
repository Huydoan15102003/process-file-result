# Kiến trúc xử lý input v2 (bản nháp, chờ duyệt)

Ngày: 2026-10-29. Bản này thay phần kiến trúc của bước B. Sau bước C sẽ gộp vào `nghien_cuu_input_v2.md`.

## 1. Ý chính

- LocalAI đã làm tốt khoảng một nửa bài toán: RAG tài liệu, master dạng bảng, kiểm dữ liệu, từ đồng nghĩa, xác nhận kết quả.
- Dự án này **chỉ làm phần LocalAI chưa có**: đọc input phức tạp (Excel nhiều sheet, ô gộp, công thức, scan/FAX, email, ảnh), giữ nguồn gốc tới từng ô hoặc vùng, version, rule.
- Phần tốt của LocalAI được **mang sang dưới dạng module nhỏ**, viết lại cho sạch và bám đúng nguyên tắc của dự án (giữ nguồn gốc, không lowercase, dùng Decimal).
- Đầu ra là một **gói dữ liệu (ingest package)** theo hợp đồng cố định, để sau này cắm vào dispatcher của LocalAI mà không phải sửa lõi.

## 2. Luồng tổng

```
File vào
 │
 ▼
[0] Tiếp nhận ─────────── code      (từ LocalAI: kiểm loại file, md5 chống trùng, giới hạn, đoán mã hóa)
 │
 ▼
[1] Đọc trung thực ────── parser    (không AI; giữ mọi giá trị + địa chỉ nguồn)
 │                                    Excel: ingest/excel.py (đã có) · CSV · docx · email · PDF chữ · scan/FAX (OCR có bbox)
 ▼
[2] Hiểu cấu trúc ─────── LLM đề xuất → code kiểm   (ingest/structure.py đã có)
 │                                    vùng bảng / form / ghi chú; vai trò file: kiến thức / master / hồ sơ / rule / mẫu
 ▼
[3] Ghép vào trường ───── LLM đề xuất → code kiểm   (từ LocalAI: danh mục trường, bảng từ đồng nghĩa)
 │                                    cột → trường chuẩn; tên gọi → mã chuẩn; câu điều kiện → rule atom
 ▼
[4] Kiểm dữ liệu ──────── code      (từ LocalAI: kiểm theo loại cố định, LLM chỉ đề xuất trong khuôn)
 │                                    lỗi từng dòng kèm địa chỉ ô + gợi ý sửa
 ▼
[5] Admin duyệt ───────── người     (từ LocalAI: chỉ xác nhận đúng bản đang xem, bản cũ bị từ chối)
 │                                    sửa của admin được ghi nhớ theo "dấu vân tay" bố cục → lần sau tự áp
 ▼
[6] Lưu ───────────────── DB
     ├─ master / hồ sơ → bảng PostgreSQL (version + ngày hiệu lực + nguồn)   (từ LocalAI: bảng tạm + upsert)
     ├─ rule           → bảng rule (JSON, chạy bằng engine rule)
     └─ kiến thức      → RAG của LocalAI (dùng nguyên, dự án này không làm)
 │
 ▼
[7] Dùng
     ├─ Search      : RAG LocalAI (văn bản) + tìm trong bảng (mã, tên, alias)
     ├─ Validation  : rule chạy bằng code
     ├─ Calculation : LLM → JSON bộ lọc → code chạy SQL chỉ đọc → code tính (không PandasAI)
     └─ Hỏi lại     : thiếu trường bắt buộc → LLM soạn câu hỏi (mẫu từ LocalAI)
```

## 3. Mỗi khối: AI hay code

| Khối | Ai làm | Ghi chú |
|---|---|---|
| 0 Tiếp nhận | Code | Lấy từ LocalAI |
| 1 Đọc | Parser / OCR | OCR là model nhưng chỉ đọc chữ và vị trí, không quyết định gì |
| 2 Hiểu cấu trúc | LLM đề xuất, code kiểm, admin chốt | Code kiểm: địa chỉ có thật, không sót ô, tổng cộng khớp |
| 3 Ghép trường | LLM đề xuất, code kiểm, admin chốt | Đề xuất phải trỏ về ô gốc. Câu điều kiện → rule atom; code đổi 以上 → `>=`, 未満 → `<` |
| 4 Kiểm | Code | LLM chỉ chọn loại kiểm từ danh sách cố định, không viết code |
| 5 Duyệt | Người | Chỉ số chính: số lần admin phải sửa |
| 6 Lưu | DB | Mỗi giá trị kèm nguồn (`file!sheet!ô`, trang + bbox, message-id email) |
| 7 Tính | Code | Không lấy số từ RAG để tính |

## 4. Lấy gì từ LocalAI, sửa gì

| Module LocalAI | Lấy gì | Phải sửa |
|---|---|---|
| `dispatcher/.../orm/schema_definition.py` | Cách mô tả trường: kiểu, mô tả, khóa, business key, bắt buộc, không trùng, min/max, giá trị cho phép, ví dụ | Thêm: đơn vị, nguồn bắt buộc, ngày hiệu lực. Lưu dạng file cấu hình theo nghiệp vụ, để đổi master không phải sửa code (yêu cầu của task_require) |
| `dispatcher/.../orm/vocabulary_entry.py` + `embedding/ai/llm.py` | Từ chuẩn + tên gọi khác + nguồn + trạng thái chờ duyệt; LLM gợi ý từ | So khớp bằng khóa NFKC, **không lowercase**. Giữ nguyên văn gốc |
| `data_verification/services/rule_verifier.py`, `rule_generator.py` | Danh sách loại kiểm cố định; LLM đề xuất loại kiểm, không eval | Viết lại: dùng Decimal thay float, bỏ `except: pass`, lỗi trỏ về địa chỉ ô thay vì số dòng |
| `dispatcher/helper/file_validate.py` (phần CSV, md5, giới hạn) | Đoán mã hóa, chống trùng | Đọc `cp932` kiểu strict trước, rồi mới đoán. **Không** lấy phần Excel (chỉ 1 sheet, cấm ô gộp) |
| `uc_upload_to_exist_csv_dataset.py` | Bảng tạm + `ON CONFLICT` upsert | Thêm version và ngày hiệu lực: bản cũ không bị ghi đè mà bị đóng hiệu lực |
| `summary_engine/result_contract.py` + `IMPLEMENTATION_NOTES.md` | Mã kết quả = hash(công thức, dữ liệu vào); chỉ xác nhận đúng mã đang xem; xác nhận lặp không nhân đôi; snapshot không đổi | Áp cho: duyệt cấu trúc file, duyệt 見積 |
| `rag_sql_plus/pandasai_handler.py:1733` | Mẫu hỏi lại khi thiếu thông tin, kèm câu gợi ý | Hỏi theo trường bắt buộc trong danh mục trường |
| RAG (embedding, Milvus, rerank) | Dùng nguyên cho kiến thức | Không mang sang. Chỉ xuất văn bản + nguồn theo hợp đồng |

**Không lấy:** PandasAI (license Enterprise, chạy code sinh ra bằng exec), phần đọc Excel, lowercase khi chuẩn hóa, OCR làm phẳng bảng và mất bbox, re-embed xóa bản cũ.

## 5. Hợp đồng đầu ra (ingest package)

Mỗi file sau khi duyệt sinh ra một gói JSON:

```json
{
  "source": {"file": "...", "md5": "...", "kind": "xlsx", "received_at": "..."},
  "layout_fingerprint": "sha256...",
  "role": "master | record | rule | knowledge | form",
  "dataset": {"name": "product_price", "version": "v3.2", "valid_from": "2026-04-01"},
  "rows": [{"fields": {"code": "FACE-001", "unit_price": "60000"},
            "source": {"code": {"kind": "xlsx_cell", "ref": "価格表!B5", "quote": "FACE-001"}}}],
  "rules": [{"id": "R001", "logic": {...}, "source": {...}}],
  "knowledge": [{"text": "...", "source": {"kind": "docx_span", "...": "..."}}],
  "checks": [{"level": "error", "ref": "...", "reason": "...", "suggestion": "..."}],
  "review": {"result_id": "...", "confirmed_by": "...", "corrections": 2}
}
```

Phần `knowledge` có thể đẩy thẳng vào RAG của LocalAI. Phần `rows` khớp với cách LocalAI lưu dataset.

## 6. Trả lời nhanh 6 câu ở mục 4 của đề (theo kiến trúc này)

| Câu | Trả lời |
|---|---|
| Giữ cấu trúc và quan hệ? | Có. Lớp 1 giữ từng ô, ô gộp, công thức; quan hệ do lớp 2–3 đề xuất và admin chốt |
| Hiểu bảng phức tạp? | Code cắt vùng, LLM gán nhãn, code kiểm tổng. Thử trên báo giá 方眼紙: LLM sửa được lỗi header và form mà luật đọc sai (`reports/step3b_llm_structure_try1.md`) |
| Mất hoặc đọc sai? | Lớp 1 không mất (1355/1355 ô khớp, `reports/step3_excel_parser_eval.md`). Sai ở lớp 2–3 được code bắt một phần, phần còn lại admin sửa |
| Dùng cho RAG / Search / Tính? | Có, tách 3 đường: kiến thức → RAG, master → bảng, điều kiện → rule |
| Phần nào cần AI? | Chỉ lớp 2–3 (đề xuất) và hỏi lại. Còn lại là parser, DB, code |
| Dùng lại cho nghiệp vụ khác? | Có. Đổi nghiệp vụ chỉ đổi file cấu hình danh mục trường, alias và rule; đã tính cả HR |
