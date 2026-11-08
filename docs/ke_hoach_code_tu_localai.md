# Kế hoạch code: mang phần tốt của LocalAI sang (chờ duyệt)

Ngày: 2026-10-29. Kiến trúc ở `kien_truc_input_v2.md`.

## Nguyên tắc

- **Viết lại, không copy nguyên file.** Code LocalAI dính FastAPI, ORM, multi-tenant và pandas. Chỉ lấy thiết kế và logic, viết gọn theo kiểu code đang có (`ingest/`, `llm/`: dataclass, thư viện chuẩn, ít phụ thuộc). Đầu mỗi file ghi rõ lấy ý từ file nào của LocalAI.
- Mỗi giá trị luôn đi kèm nguồn. Dùng Decimal, không dùng float. Không lowercase.
- Danh mục trường, alias và rule là **file cấu hình theo nghiệp vụ** (`config/<domain>/`), không viết cứng trong code.
- Mỗi giai đoạn chỉ test 1 trường hợp, chạy 1 lần, báo trước khi chạy. Cài thư viện vào `.venv`. Không commit git.
- Không sửa theo từng file (không có luật riêng cho một file cụ thể).

## Thư mục

```
intake/      tiếp nhận: md5, loại file, giới hạn, mã hóa                    (mới)
ingest/      đọc + hiểu cấu trúc                                              (đã có: excel.py, structure.py)
catalog/     danh mục trường + alias                                          (mới)
checks/      kiểm dữ liệu                                                     (mới)
store/       PostgreSQL: master có version + nguồn                            (mới)
review/      mã kết quả, xác nhận, ghi nhớ sửa của admin                      (mới)
config/sales/, config/hr/   file cấu hình nghiệp vụ                           (mới)
```

## Các giai đoạn

### G1. Tiếp nhận (`intake/`) — khoảng 0,5 ngày

| Việc | Lấy ý từ LocalAI |
|---|---|
| `md5`, chống nạp trùng | `uc_upload_multi_system_document.py:268-382` |
| Nhận diện loại file theo nội dung (xlsx, csv, docx, pdf, eml, ảnh), giới hạn kích thước và số trang | `file_validate.py:216-260` |
| Đọc CSV: `cp932` strict → `utf-8` → charset-normalizer, ghi lại mã hóa đã dùng | `file_validate.py:484-489` (đảo thứ tự: cp932 strict trước) |

- Thư viện: `charset-normalizer` (MIT).
- **Test:** 1 file CSV cp932. Hiện data/raw chưa có CSV, nên chờ dữ liệu mù hoặc tạo 1 file nhỏ trong scratchpad.
- **Xong khi:** đọc ra đúng chữ, báo đúng `cp932`.

### G2. Danh mục trường + alias (`catalog/`) — khoảng 1 ngày

| Việc | Lấy ý từ LocalAI |
|---|---|
| `FieldDef`: tên, kiểu, mô tả, khóa, business key, bắt buộc, không trùng, min/max, giá trị cho phép, ví dụ, **đơn vị**, **có hiệu lực theo ngày** | `orm/schema_definition.py` |
| `config/sales/fields.json`: 製品マスタ (mã, tên, đơn giá, đơn vị, trạng thái), trường 見積依頼 (Sheet 1 + Sheet 2 của task_require) | Theo task_require |
| `Alias`: từ chuẩn, tên gọi khác, nguồn, trạng thái `pending/approved`, người tạo. Lưu ở `config/<domain>/aliases.json` | `orm/vocabulary_entry.py` |
| Khóa so khớp: NFKC + bỏ khoảng trắng. Giữ nguyên văn gốc | Sửa lỗi lowercase của `normalize_data.py:33,40` |
| LLM gợi ý alias từ IR (trả JSON, trích ô gốc), lưu với trạng thái `pending` | `embedding/ai/llm.py:123-198` |

- **Test:** 1 lần gọi LLM gợi ý alias trên IR của `2026年度_価格表_v3.2_最新`.
- **Xong khi:** mọi gợi ý trỏ về ô có thật; đếm số đúng/sai bằng tay.

### G3. Ghép cột vào trường (`ingest/mapping.py`) — khoảng 1 ngày

Đây là phần mới, nối G2 với output của `ingest/structure.py`.

- LLM nhận: vùng bảng đã duyệt + danh mục trường → trả về `cột → trường`, kèm ô header làm bằng chứng.
- Code kiểm: trường có trong danh mục; kiểu giá trị trong cột khớp kiểu trường; trường bắt buộc có đủ.
- **Test:** 1 lần trên bảng giá v3.2.
- **Xong khi:** ra được các dòng `{mã, tên, đơn giá}` kèm `file!sheet!ô` cho từng giá trị.

### G4. Kiểm dữ liệu (`checks/`) — khoảng 1 ngày

| Việc | Lấy ý từ LocalAI |
|---|---|
| Loại kiểm cố định: `not_null`, `in_range`, `isin`, `str_length`, `is_number`, `is_date`, `unique`, `not_contains` | `rule_generator.py:1-12`, `rule_verifier.py` |
| Chạy kiểm theo `FieldDef`, lỗi ghi theo địa chỉ ô (không theo số dòng), có mức độ và gợi ý | `rule_verifier.py`, `corrector.py` |
| LLM đề xuất thêm loại kiểm từ thống kê cột, chỉ chọn trong danh sách, kết quả để `pending` | `rule_generator.py` (prompt tiếng Nhật, dùng `llm.chat_json`) |

- Sửa so với bản gốc: Decimal; không `except: pass`; regex chỉ dùng cho "không được chứa".
- **Test:** chạy kiểm trên các dòng ra từ G3 (không gọi LLM). Gọi LLM đề xuất 1 lần.
- **Xong khi:** các dòng ngừng bán / giá thiếu được báo đúng ô.

### G5. Lưu có version (`store/`) — khoảng 1,5 ngày

| Việc | Lấy ý từ LocalAI |
|---|---|
| PostgreSQL 18 chạy bằng container riêng của dự án (không đụng `warehouse_pg`, `auth_dispatcher`, AI-Callnext) | Cùng phiên bản với LocalAI |
| Bảng: `dataset_version` (tên, version, valid_from, valid_to, md5 nguồn), `record` (cột chính có kiểu + `attrs JSONB` + `source JSONB`) | Mỗi dataset một bảng như `uc_create_dataset_csv.py`, nhưng gom về schema chung |
| Nạp: bảng tạm → kiểm → upsert theo business key. Bản mới **đóng hiệu lực bản cũ** chứ không ghi đè | `uc_upload_to_exist_csv_dataset.py:631-695` |
| Hàm tra cứu: `get(dataset, key, on_date)` → giá trị + nguồn | Mới |

- Thư viện: `psycopg[binary]` (LGPL, chỉ import nên dùng được; ghi vào danh sách cho pháp chế).
- **Test:** nạp v3.1 rồi v3.2, tra FACE-001 ở 2 ngày khác nhau.
- **Xong khi:** mỗi ngày ra đúng giá theo bản đang hiệu lực, kèm ô nguồn.

### G6. Duyệt và ghi nhớ (`review/`) — khoảng 1 ngày

| Việc | Lấy ý từ LocalAI |
|---|---|
| `result_id = sha256(đề xuất, md5 nguồn, cấu hình)` | `summary_engine/result_contract.py:49` |
| Xác nhận phải gửi đúng `result_id` đang xem; bản cũ hoặc lỗi bị từ chối; xác nhận lặp không tạo bản mới | `IMPLEMENTATION_NOTES.md:7,25` |
| Snapshot đầu vào không đổi được | `artifact_store.py` |
| Ghi nhớ: lưu sửa của admin theo `layout_fingerprint` (hash của các ô nhãn và vị trí). File cùng bố cục lần sau tự áp, chỉ hỏi phần khác | Mới (giống ý "recipe + fingerprint" của summary_engine) |
| Đếm số lần admin sửa (chỉ số chính) | Mới |

- Giao diện: chưa làm. Dùng CLI hoặc file JSON để duyệt.
- **Test:** duyệt 1 báo giá, sửa 2 chỗ, rồi đưa báo giá thứ 2 cùng mẫu vào.
- **Xong khi:** báo giá thứ 2 không phải sửa lại 2 chỗ đó.

### G7. Chạy thông 1 luồng — khoảng 0,5 ngày

`bảng giá v3.2 (xlsx)` → G1 → đọc → cấu trúc → G3 → G4 → G6 → G5 → tra `FG-700` → ra `¥268,000` + `2026年度_価格表_v3.2_最新.xlsx!顔認証!E9`.

Đây là thứ có thể **demo cho PM**.

## Không làm trong kế hoạch này

- Rule R001–R006 và tính 見積: làm sau, dùng GoRules ZEN. LocalAI không có phần này.
- Hỏi lại khi thiếu thông tin (mẫu `pandasai_handler.py:1733`): làm khi có agent chat.
- OCR scan/FAX, email, docx: làm sau G7, theo kết quả bước B.
- Cắm vào dispatcher LocalAI: chỉ giữ đúng hợp đồng ingest package, chưa tích hợp.

## Tổng

Khoảng **6–7 ngày** cho G1–G7.

## Cần anh/chị quyết

1. Duyệt thứ tự G1 → G7? Có thể bắt đầu từ G2, vì G1 chưa có CSV để test.
2. Cho chạy container PostgreSQL 18 riêng ở G5 (cổng khác, tên `aab-postgres`)?
