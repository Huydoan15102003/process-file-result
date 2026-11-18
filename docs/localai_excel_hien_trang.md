# LocalAI xử lý Excel thế nào (đọc code, 2026-11-16)

Đọc code trong `~/LocalAI`, không chạy hệ thống, không sửa code. Mọi đường dẫn dưới đây tính từ `~/LocalAI/`.

## 1. Tóm tắt

| Đường vào | Định dạng nhận | Cách đọc | Kết quả |
|---|---|---|---|
| **Dataset** (trang Structured Data) | `.csv`, `.xlsx` | openpyxl đọc ô → Postgres, mỗi file một bảng | Hỏi đáp bằng PandasAI (LLM viết code pandas) |
| **RAG** (trang Data Management) | `.ods`; **không nhận `.xlsx`, `.xls`, `.csv`** | LibreOffice → PDF → ảnh → OCR | Chunk theo trang |
| **Chat đính kèm** | `.ods`; không nhận `.xlsx` | LibreOffice → PDF → ảnh → OCR | Chèn toàn bộ text vào prompt |

- Người dùng tự chọn trang tải lên, hệ thống không tự định tuyến.
- Không có đường nào đọc trực tiếp ô Excel cho RAG hay chat.
- Đoạn bỏ qua cổng kiểm định dạng để chạy OCR `.xlsx` trong `out/localai_test` (2026-11-04) là do bộ đo gọi thẳng `Reader.read_file`. Giao diện thật chặn `.xlsx`: `frontend/config/constants.ts:1`, `dispatcher/helper/file_validate.py:216-260`.

## 2. Đường dataset: từ file đến Postgres

**Cổng kiểm** (`dispatcher/helper/file_validate.py:519-561`):
- Chỉ đúng 1 sheet, tính cả sheet ẩn: `FILE_EXCEL_SINGLE_SHEET`.
- Không có ô gộp nào: `FILE_EXCEL_NO_MERGED_CELLS`.
- Tiêu đề luôn là dòng 1. Ô tiêu đề trống thì báo lỗi `FILE_SCHEMA_COLUMN_EMPTY`; ô `None` hoặc ô số thì gây crash, thành `FILE_CORRUPTED`.
- Có giới hạn số dòng (`max_dataset_row`, mặc định 500.000) và giới hạn dung lượng.
- Không kiểm: tiêu đề trùng, công thức, dòng hoặc cột ẩn.
- **Dữ liệu dev: 0/38 file qua cổng.** Gồm 29 file của 5 công ty dev và 9 file báo giá thật. Mọi file đều có dòng 1 không phải tiêu đề, và phần lớn có ô gộp hoặc nhiều sheet. Cách kiểm: viết lại đúng các điều kiện trên bằng openpyxl.

**Đọc ô:**
- `load_workbook(data_only=True)`, chỉ đọc sheet active.
- Công thức không có giá trị lưu thì thành NULL.
- Bỏ qua `number_format`: phần trăm vẫn là 0.1, ngày kiểu Nhật ra số serial (xem `out/xlsx_est/tools`).
- Tên cột được chuẩn hoá: `camel_to_snake`, dấu cách, `-`, `/`, `・` thành `_`, viết thường (`file_validate.py:46-70`).
- Hai cột trùng tên thì cột sau đè cột trước (`upload_result_helper.py:49-56`).

**Kiểu dữ liệu:**
- Người dùng chọn kiểu trên giao diện; mặc định mọi cột là `string` (`CreateDatasetWizard.tsx:257`).
- **Mọi chuỗi bị chuyển sang chữ thường** (`dispatcher/helper/normalize_data.py:33, 40`).
- `integer = int(float(x))`, tức là cắt bỏ phần thập phân.
- Ép kiểu lỗi thì thành NULL, không báo.
- Ngày Excel luôn thành TIMESTAMP.

**Lưu:**
- Bảng `"<org>"."<dataset_id>"`, nạp bằng COPY.
- Materialized view giới hạn `max_dataset_row`.
- Tải thêm file vào dataset cũ: append, hoặc upsert theo khoá.
- **Không lưu file gốc** (ORM có nhưng bị comment, `orm/__init__.py:24`).
- Không có quan hệ hay khoá ngoại giữa các dataset. `topic_ids` chỉ dùng để nhóm.

## 3. Đường dataset: hỏi đáp

- **Mỗi câu hỏi chỉ một dataset** (`dataset_id: str`, `uc_chat_receive_json_response.py:102`). Prompt bắt dùng `dfs[0]` (`rag_sql/pandasai_handler.py:1492`). **Không join được giữa các file.**
- Dữ liệu đi từ view Postgres ra CSV snapshot rồi vào DataFrame. Khi đọc lại từ CSV thì mất kiểu: ngày thành chuỗi, và LLM phải tự gọi `pd.to_datetime` / `pd.to_numeric`.
- **LLM thấy:**
  - vài dòng mẫu (PandasAI 2.2.0 bản copy vào repo);
  - mô tả cột người dùng nhập;
  - mô tả dataset;
  - tối đa 5 gợi ý giá trị từ OpenSearch.
- **LLM viết code pandas, không viết SQL.** Code chạy bằng `exec` trong subprocess, timeout 150 giây, tối đa 3 lần sửa lỗi.
- Model: `gpt-oss-20b`, temperature 0 (`.env:175`). Kết quả bị cắt ở 1.000 dòng và 5.000 token (`.env:220-221`).
- OpenSearch: index giá trị theo cột bằng embedding `all-MiniLM-L6-v2`. **Model này chỉ cho tiếng Anh, tiếng Nhật sẽ khớp kém.** Tìm kiếm theo dòng đã bị tắt (`row_top_k = 0`).
- `summary_engine`: cùng kiểu PandasAI. Sandbox chặt hơn (seccomp). Kết quả lưu thành "insight" trong Milvus.
- `/sql/auto-generation`: dùng để sinh câu join khi đồng bộ database bên ngoài, không dùng cho chat.
- `data_verification`: kiểm chất lượng dữ liệu (regex, LLM sinh luật kiểm). Không tham gia hỏi đáp.

## 4. Đường RAG và chat (`.ods`)

- `soffice --convert-to pdf`, không có tuỳ chọn: xuất mọi sheet, theo vùng in và ngắt trang có sẵn trong file, bảng rộng bị cắt sang trang khác.
- Ảnh 300 dpi, chuyển sang xám, OCR bằng HunyuanOCR (hoặc Ovis nếu đặt `OCR_ENGINE`).
- **Mất:**
  - tên sheet, địa chỉ ô, công thức, kiểu dữ liệu;
  - comment, dòng hoặc sheet ẩn;
  - tiêu đề cột ở các trang sau;
  - 5 dòng giống nhau liên tiếp gộp còn 1 (`remove_repeated_blocks`);
  - trang bị cắt ở 4.096 token.
- Chunk chỉ giữ số trang. Chunk trên 20 KB bị cắt theo câu, có thể cắt giữa bảng.
- Chat: toàn bộ text đưa vào system prompt, không giới hạn độ dài.

## 5. Ý nghĩa cho nghiên cứu

1. **Ngay cả Excel "dễ" (một bảng mỗi sheet) cũng không vào được LocalAI** nếu người dùng không tự dọn file trước: xoá dòng tiêu đề phía trên, bỏ ô gộp, tách sheet.
2. Khi vào được, dữ liệu vẫn bị biến đổi: chữ thường, mất định dạng hiển thị, kiểu `string` mặc định, mất địa chỉ ô.
3. Các điểm mạnh nên giữ:
   - lưu vào database;
   - LLM sinh code để tính toán thay vì tự đọc số;
   - mô tả cột có business key, metric, dimension;
   - sandbox seccomp của `summary_engine`.
4. Bước đầu của nghiên cứu nên là phần LocalAI đang thiếu: **tự đưa một sheet Excel thật về bảng sạch**. Bảng sạch nghĩa là tìm đúng vùng bảng và dòng tiêu đề, xử lý ô gộp, đọc theo định dạng hiển thị, giữ địa chỉ ô. Sau đó mới đến nhiều bảng, nhiều sheet, nhiều file.
