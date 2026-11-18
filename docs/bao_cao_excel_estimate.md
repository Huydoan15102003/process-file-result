# Báo cáo: AI Agent đọc file Excel báo giá

Ngày 2026-11-18. Ảnh bằng chứng (output thật) ở `docs/bang_chung/`.

> **Lưu ý về số liệu:** mọi con số đo trên 9 file báo giá của 1 công ty. Đây là các file đã dùng trong lúc phát triển, và mỗi cấu hình chỉ chạy 1 lượt. Số liệu dùng để so sánh các cách với nhau; nó chưa chứng minh kết quả sẽ giữ nguyên trên file của công ty khác.

---

## I. Mục tiêu và phạm vi

### 1. Mục tiêu

Sales nội bộ tải file Excel báo giá lên và hỏi bằng tiếng Nhật, ví dụ 「この見積の担当って誰？」, 「初期費用の税込金額は？」, 「原価いくら？」. Agent phải trả lời đúng và chỉ ra con số lấy từ ô nào trong file. Mục tiêu dài hạn là làm được với file của công ty khác mà không cần cấu hình riêng cho từng mẫu.

### 2. Định hướng

- Đánh giá luồng Excel của LocalAI: làm được gì, vướng ở đâu, kèm minh chứng từ code.
- Thử các công nghệ mới cho bảng tính phức tạp, so trên cùng bộ câu hỏi, cùng model, cùng cách chấm.

### 3. Dữ liệu

- **Bộ chính:** 9 file `.xlsx` Estimate (TEST-0001 đến 0009), cùng nội dung với 10 PDF báo giá.
- **Bộ phụ:** file của 4 công ty dev khác (an ninh, chấm công, bất động sản, license phần mềm), dùng để kiểm tính tổng quát.

**Đặc điểm kỹ thuật của file Estimate:**

| Đặc điểm | Số liệu | Khó ở chỗ |
|---|---|---|
| Ô gộp (merged cells) | 233–429 vùng mỗi file | Công cụ dạng bảng (pandas, LocalAI) không đọc được |
| Bố cục biểu mẫu | 2 mẫu: phí tháng trái / phí ban đầu phải, hoặc phí tháng trên / thiết bị và thi công dưới | Không có "1 dòng tiêu đề + các dòng dữ liệu" |
| 2 khối tiền mỗi báo giá (phí tháng, phí ban đầu) | Mỗi khối có tiểu kế, thuế, tổng gồm thuế riêng | Dễ lấy nhầm tổng |
| Giá vốn, lãi, incentive nằm ngoài vùng in (print area) | Cột AR trở đi, ngay cạnh cột giá bán | Dễ lẫn giá vốn với giá bán |
| Tên công ty phát hành nằm trong text box (DrawingML) | Không nằm trong ô | openpyxl và pandas không đọc được |
| Công thức nhiều tầng | `=IF(R27="","",N27*R27)` → `=SUM(T27:W32)` → `=T33+T53+T59` → `=F17*1.1` | Phải biết ô nào tính từ ô nào |
| Ngày lưu dạng số | `45881` = 2025-08-12, định dạng General | Phải đổi theo cách Excel đếm ngày, dễ lệch 1 ngày |

### 4. Phương pháp đánh giá

- **Bộ 90 câu,** mỗi file 10 câu, chọn theo đặc trưng của từng file. Một agent AI (Claude) viết câu hỏi và đáp án; agent này đọc file bằng openpyxl nhưng không xem code hay thiết kế của hệ thống.
  - 18 câu thông tin chung, 36 câu tiền (tổng, thuế, gồm thuế, giảm giá), 27 câu từng mặt hàng, 9 câu số nội bộ (giá vốn, lãi).
- **Chấm mù:** 270 câu trả lời (3 cách × 90 câu) được xáo trộn, gán mã ngẫu nhiên. Một agent khác chấm đúng / sai / không trả lời mà không biết câu nào thuộc cách nào.
- **Cùng điều kiện:** cùng model, cùng tham số sinh, mỗi cách 1 lượt.

### 5. Hạ tầng thử nghiệm

| Thành phần | Công nghệ |
|---|---|
| Model chính | **Gemma 4 26B-A4B-it** (Mixture-of-Experts, khoảng 4B tham số hoạt động mỗi token), bản FP8 `RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic` |
| Model so sánh | **gpt-oss-20b** (OpenAI, open-weight), chạy trên máy nội bộ |
| Server suy luận | **vLLM 0.32**, API tương thích OpenAI, context 32k token, reasoning parser `gemma4`, tối đa 8 request song song |
| GPU | Thuê theo giờ trên Vast.ai: 1 × NVIDIA RTX PRO 5000 (48 GB) |
| Tham số sinh | Bật thinking; temperature 1.0, top_p 0.95, top_k 64 (theo model card của Gemma); tối đa 6000 token cho mỗi câu trả lời |
| Đọc Excel | Python, **openpyxl** (giá trị đã lưu và công thức), đọc thẳng XML trong file `.xlsx` cho text box |
| Lưu trữ | **SQLite** |

---

## II. Đánh giá hệ thống LocalAI

### 1. Kiến trúc

```
Upload (.xlsx/.csv)
  → dispatcher (FastAPI): kiểm tra file (file_validate.py)
  → nạp vào PostgreSQL: 1 file = 1 bảng, dòng 1 = tên cột
  → Hỏi đáp: PandasAI — LLM sinh code pandas, server chạy code trên DataFrame
       + OpenSearch: gợi ý giá trị có thật trong bảng khớp với câu hỏi
       + kết quả rỗng / bằng 0 → cho LLM chạy lại
```

### 2. Bài toán giải được

Hỏi đáp trên **bảng phẳng, một sheet**: danh sách khách hàng, bảng giá, lịch sử giao dịch. Với loại dữ liệu này, gợi ý giá trị từ OpenSearch và bộ quy tắc trong prompt hoạt động tốt.

### 3. Hạn chế với file báo giá (minh chứng từ code)

Đoạn kiểm tra khi upload (`dispatcher/helper/file_validate.py`):

```python
if len(wb.sheetnames) != 1:
    return BadRequestFailure("Excel file must contain exactly 1 sheet.", ...)
ws = wb[wb.sheetnames[0]]
if ws.merged_cells.ranges:
    return BadRequestFailure("Merged cells are not allowed in excel file.", ...)
```

| Hạn chế | Hệ quả với báo giá |
|---|---|
| Từ chối file nhiều sheet hoặc có ô gộp | **Cả 9 file bị từ chối** (mỗi file có 233–429 vùng ô gộp) |
| Dòng 1 luôn là tên cột | Không hiểu phần đầu báo giá và các khối đặt cạnh nhau |
| Ngày dạng số không được đổi; số có "¥" hay dấu phẩy thành NULL; chữ bị chuyển thành chữ thường | Mất ngày, mất tiền, sai tên |
| Không phân biệt dòng hàng với dòng tổng | Cộng trùng tiểu kế với các dòng |
| Mỗi câu hỏi chỉ chạy trên 1 bảng | Không hỏi được trên nhiều file |

**Kết quả:** không chạy được bộ 90 câu, vì file bị từ chối ngay ở bước upload. → Ảnh `7_localai.png`.

### 4. Điểm nên học

Gợi ý giá trị có thật từ dữ liệu (giảm lỗi gõ sai tên khi lọc), tự chạy lại khi kết quả rỗng, bộ quy tắc rõ ràng trong prompt.

---

## III. Thử nghiệm các giải pháp mới

### 1. Phương pháp 1: LLM đọc trực tiếp sheet

#### a. Công cụ

| Công cụ | Cách hoạt động |
|---|---|
| **SpreadsheetLLM / SheetCompressor** (Microsoft, 2024; bản Python `sheet-compressor` 0.1.1, giấy phép MIT) | Chuyển sheet thành văn bản, mỗi ô dạng `địa_chỉ,giá_trị`, ví dụ `D27,TEST-PBX標準プラン\|N27,5980`. Ba kỹ thuật nén: **anchor** (giữ hàng và cột ở ranh giới cấu trúc, bỏ vùng lặp), **inverted index** (gom các ô cùng giá trị: `giá_trị → danh sách ô`), **format aggregation** (thay vùng số cùng kiểu bằng tên kiểu) |
| **Chain of Spreadsheet** (cùng bài báo) | 2 lần gọi LLM: lần 1 xác định vùng ô chứa câu trả lời, lần 2 chỉ đưa vùng đó vào để trả lời |
| **Agent có công cụ** | Vòng lặp tối đa 12 lượt. LLM gọi 4 hàm: `read_range` (đọc vùng ô kèm công thức), `find` (tìm chữ / số), `trace` (ô này tính từ ô nào / ô nào dùng ô này), `calc` (tính bằng Decimal). Vòng gọi hàm tự làm bằng prompt JSON, vì server lúc đó chưa bật tool-call parser |

**Luồng của phương pháp được chọn:**

```
openpyxl đọc giá trị đã lưu của sheet
  → mã hoá kiểu SpreadsheetLLM, giữ toàn bộ ô (không nén)
  → 1 lần gọi LLM: [hướng dẫn đọc định dạng] + [toàn bộ sheet] + [câu hỏi]
  → LLM trả JSON {value, cells}
```

#### b. Kết quả

**Thử ban đầu** (gpt-oss-20b, 7 câu × 2 file × 3 lượt = 42):

| Cách làm | Điểm | Quan sát |
|---|---|---|
| Đọc cả sheet, nhiều câu trong 1 lần gọi | 27/42 | Model suy nghĩ quá dài, hết token trước khi trả lời |
| Nén inverted index | 24/42 | Văn bản ngắn hơn 12–23% nhưng con số bị tách khỏi nhãn cùng hàng |
| Nén anchor | Không cắt được gì | File chỉ vài trăm ô, không có vùng lặp |
| **Đọc cả sheet, mỗi câu 1 lần gọi** | **36/42** | Tốt nhất; câu giá vốn chỉ đúng 1/6 |
| Chain of Spreadsheet | 33/42 | Lần 1 khoanh vùng quá hẹp, bỏ sót cột giá vốn và ô tổng |
| Agent có công cụ | 31/42 | Gọi hàm sai cú pháp; không lần nào dùng `trace` |

**Bộ 90 câu** (Gemma 4 26B, đọc cả sheet, mỗi câu 1 lần gọi): **84/90 (93%)**.

| Loại câu | Đúng |
|---|---|
| Thông tin chung | 16/18 |
| Tiền | 33/36 |
| Từng mặt hàng | 27/27 |
| Số nội bộ | 8/9 |

**6 câu sai** (→ ảnh `3_loi_cach1.png`):
- 2 câu lấy số ở cột giá vốn ngay bên cạnh. Ví dụ hỏi tiền thi công, đáp án 116,000, model trả 33,000, là 工事原価合計.
- 1 câu không thấy tên công ty phát hành, vì tên nằm trong text box mà openpyxl không đọc.
- 1 câu trả "không có" dù tính được tỷ lệ lãi (242,900 / 387,800 = 62.6%).
- 1 câu lẫn phòng ban của bên bán vào tên khách.
- 1 câu không trả lời.

#### c. Kết luận

- **File báo giá nhỏ, nên không cần nén.** Nén còn làm giảm điểm, vì con số bị tách khỏi nhãn của nó.
- **Với gpt-oss-20b,** Chain of Spreadsheet và agent có công cụ đều không hơn cách đọc thẳng. Hai cách này chưa thử lại với Gemma.
- **Model quyết định nhiều:** gpt-oss-20b gần như luôn sai câu giá vốn; Gemma 26B đúng 93%.
- **Lỗi còn lại do đầu vào thiếu thông tin:** cách mã hoá của SpreadsheetLLM chỉ có giá trị ô. Nó không có công thức, không có text box, và không cho biết ô nào nằm ngoài vùng in.

### 2. Phương pháp 2: Parse → gán nhãn → database → text-to-SQL

#### a. Công nghệ

Python, openpyxl (giá trị và công thức), `openpyxl.formula.Tokenizer` (tách công thức), bộ tính công thức tự viết bằng **Decimal** (cho file chưa lưu kết quả công thức; khớp 985/987 ô so với giá trị Excel đã lưu), đọc XML DrawingML cho text box, **SQLite**, Gemma 4 26B qua vLLM.

#### b. Luồng xử lý

```
.xlsx
  → [1] Code phân tích công thức → dòng hàng, số lượng × đơn giá, các ô tổng và quan hệ giữa chúng
        + phép kiểm (chỉ gắn cờ)
  → [2] LLM gán nhãn 1 lần mỗi sheet (chạy 3 lượt, lấy đa số) → code kiểm nhãn
  → [3] Ghi SQLite: 6 bảng, mỗi số giữ địa chỉ ô gốc
  → [4] Hỏi đáp: LLM viết SQL (tối đa 3 truy vấn, chỉ đọc) → đọc kết quả → trả JSON {value, cells}
```

**Bước 1. Phân tích công thức (chỉ dùng code, không dùng LLM):**
- `=SUM(T27:W32)` cho biết vùng T27:W32 là một nhóm dòng hàng, và T33 là tổng của nhóm đó.
- `=N27*R27` cho biết T27 = đơn giá × số lượng, nên lấy ra được 2 thừa số và tiêu đề cột của chúng.
- `=T33+T53+T59`, `=F17*1.1` cho biết ô tổng nào tính từ ô tổng nào, đến tận tổng gồm thuế.
- **File không có công thức** (số gõ tay): suy ra bằng phép tính. Ô bằng tích 2 số cùng hàng là một dòng hàng; số bên dưới bằng tổng các dòng là tiểu kế.
- Tên dòng lấy từ chữ bên trái ô thành tiền; nhãn ô tổng lấy từ chữ bên trái và dòng phía trên.
- **Phép kiểm:**
  - cộng nhóm = tiểu kế;
  - tích = thành tiền;
  - mọi số in ra phải thuộc một nhóm hoặc một ô tổng (để phát hiện số bị bỏ sót).

  Chỗ không khớp thì gắn cờ, không tự sửa.

**Bước 2. Gán nhãn bằng LLM:** LLM xem kết quả bước 1 dưới dạng văn bản và chọn nhãn từ một bộ từ vựng cố định (`config/sales/concepts.json`):
- vai trò sheet: báo giá / chi tiết / mẫu trống / khác;
- kỳ tính tiền: tháng / năm / một lần;
- loại giá: giá bán / giá vốn;
- loại tổng: bán / vốn / thuế / gồm thuế / giảm giá / lãi;
- 9 trường đầu báo giá: khách hàng, số báo giá, ngày, người phụ trách...

Code kiểm nhãn:
- giá trị của một trường phải có thật trong ô mà LLM chỉ ra;
- kỳ tính tiền của ô tổng phải khớp với các nhóm bên dưới nó;
- nhãn khác nhau giữa các lượt chạy thì gắn cờ.

**Bước 3. Schema SQLite:**

| Bảng | Nội dung |
|---|---|
| `quotes` | 1 dòng mỗi sheet: vai trò, 9 trường đầu báo giá, ô nguồn của từng trường |
| `line_groups` | Nhóm dòng hàng: vùng ô, ô tổng, kỳ tính tiền, loại giá |
| `line_items` | Từng dòng: tên, đơn giá, số lượng, thành tiền, ô nguồn |
| `totals` | Mọi ô tổng: nhãn, giá trị, công thức, loại, đọc từ ô nào / được ô nào đọc |
| `cells` | Mọi ô còn lại (phần đầu báo giá, ghi chú) và text box |
| `flags` | Các chỗ phép kiểm báo không khớp |

**Bước 4. Text-to-SQL:**
- System prompt gồm mô tả schema và bộ từ vựng nhãn.
- LLM viết 1 truy vấn, nhận kết quả (tối đa 50 dòng), rồi quyết định trả lời hay truy vấn tiếp, tối đa 3 lần.
- Kết nối database ở chế độ chỉ đọc.

So sánh 2 luồng: **luồng 1** không có nhãn (LLM tự hiểu chữ tiếng Nhật trong database), **luồng 2** có nhãn.

#### c. Kết quả

**Phân tích công thức:**
- 9/9 file Estimate: mọi nhóm cộng khớp tổng, mọi tích khớp thành tiền.
- Báo giá của 4 công ty dev khác: phân tích được, và phép kiểm khớp ở mọi chỗ trừ 2 chỗ. **Hai chỗ đó là lỗi số có thật** trong file (→ ảnh `6_kiem_so.png`):
  - một dòng ghi 168,000 trong khi 120 × 1,500 = 180,000;
  - tiểu kế ghi 2,700,000 trong khi các dòng cộng lại là 2,750,000.

**Gán nhãn:**
- Gemma nhận đúng vai trò của 19/20 sheet, trên 5 công ty.
- gpt-oss-20b không ổn định: cùng một file, 3 lượt chạy cho 34, 30 và 20 điểm.

**Hỏi đáp trên bộ 90 câu:**

| Loại câu | Luồng 1: không nhãn | Luồng 2: có nhãn |
|---|---|---|
| Thông tin chung | 4/18 | 16/18 |
| Tiền | 17/36 | 29/36 |
| Từng mặt hàng | 21/27 | 21/27 |
| Số nội bộ | 5/9 | 8/9 |
| **Tổng** | **47/90 (52%)** | **74/90 (82%)** |

- **Luồng 1:** 35 câu không trả lời được. Không có nhãn, LLM phải dò chữ tiếng Nhật qua từng truy vấn và hết 3 lượt.
- **Luồng 2, lỗi theo loại** (→ ảnh `4_loi_cach2.png`):
  - **Lấy giá vốn thay cho giá bán (4 câu).** Đơn giá 240,000 bị trả thành 187,400 (giá vốn).
  - **Lấy một phần thay cho cả khối.** Ở câu này, truy vấn **đã trả về đúng 455,000**, nhưng LLM chọn 223,000 (→ ảnh `5_truy_van_sql.png`).
  - **Đổi ngày dạng số lệch 1 ngày** (2 câu). 45999 là 2025-12-08, trả 2025-12-07.
  - **Trả "không có"** trong khi số có trong database (giảm giá -500, tổng gồm thuế 34,430).
  - **Cộng nhầm cột số lượng.** Đáp án 12, trả 36.

#### d. Bài học về overfit

- **Câu hỏi tự viết** sau khi xem file đạt 87/90. **Câu hỏi do agent khác viết mà không xem hệ thống** chỉ đạt 17/30.
- Một thử nghiệm sau đó sửa phần phân tích và cách đưa dữ liệu cho LLM theo đúng các lỗi ở trên, và đạt **90/90**. Kết quả này **không dùng làm kết luận**, vì nó được sửa theo chính bộ câu đang đo.
- **Review độc lập:** một agent khác chạy phần phân tích công thức trên 29 file dev của 4 công ty khác (bảng giá, tồn kho, danh sách bất động sản, báo giá). Kết quả:
  - bảng giá: mỗi ô công thức trên một dòng bị coi là "ô tổng", và nhãn lấy từ dòng phía trên, nên giá của FG-500T bị gán cho FG-500;
  - bảng tồn kho: sinh ra 43 "ô tổng" giả;
  - phép kiểm: 3 cờ báo sai (dòng giảm giá theo % bị hiểu là tiểu kế) và bỏ sót 1 lỗi thật.

  → **Phần phân tích viết theo mẫu báo giá không dùng chung được cho loại file khác.**

---

## IV. Kết luận và khuyến nghị

### 1. So sánh trên cùng 90 câu

| Cách làm | Đúng | Sai | Không trả lời | Lỗi chính |
|---|---|---|---|---|
| LocalAI | — | — | — | File bị từ chối khi upload (ô gộp) |
| **PP1: LLM đọc trực tiếp sheet** | **84/90 (93%)** | 5 | 1 | Lẫn cột giá vốn, thiếu text box |
| PP2 luồng 1: SQL, không nhãn | 47/90 (52%) | 8 | 35 | Hết lượt truy vấn |
| PP2 luồng 2: SQL, có nhãn | 74/90 (82%) | 13 | 3 | Nhãn giá bán / giá vốn sai, chọn nhầm tổng, lệch ngày |

| File | 01 | 02 | 03 | 04 | 05 | 06 | 07 | 08 | 09 |
|---|---|---|---|---|---|---|---|---|---|
| PP1 | 9 | 9 | 10 | 10 | 10 | 7 | 10 | 9 | 10 |
| Luồng 1 | 6 | 5 | 7 | 5 | 4 | 5 | 6 | 4 | 5 |
| Luồng 2 | 9 | 9 | 9 | 9 | 9 | 7 | 8 | 7 | 7 |

→ Ảnh `1_tong_hop.png`; chi tiết từng câu ở `2_chi_tiet_1..3.png`.

### 2. Kết luận

1. **LocalAI không dùng được cho file biểu mẫu.** Nó dừng ở bước upload (chỉ nhận 1 sheet, không ô gộp).
2. **LLM đọc trực tiếp toàn bộ sheet là cách tốt nhất hiện có** cho câu hỏi về một báo giá (93%).
3. **Text-to-SQL trên dữ liệu tách nhỏ kém hơn** (82%). LLM phải ghép từng mảnh qua truy vấn: nhãn sai thì trả lời sai, và có lúc chọn nhầm dù database đã trả về số đúng.
4. **Phân tích công thức và phép kiểm bằng code có giá trị riêng:** chúng phát hiện lỗi số thật trong file. Nhưng phần phân tích viết theo mẫu báo giá thì không dùng chung được.
5. **Nén sheet, Chain of Spreadsheet và agent có công cụ** không giúp gì với file cỡ này (thử với gpt-oss-20b).
6. **Model ảnh hưởng nhiều:** Gemma 26B hơn rõ gpt-oss-20b.
7. **Cách đo quyết định kết luận:** câu hỏi tự viết, hoặc sửa theo bộ đo, làm điểm bị thổi phồng.

### 3. Phương án đề xuất (cần kiểm chứng thêm)

Lấy PP1 làm lõi. Code chỉ bổ sung đúng phần dữ liệu mà PP1 còn thiếu, và kiểm lại câu trả lời. Không viết logic riêng cho mẫu báo giá nào.

```
.xlsx
  → [1] Đọc đầy đủ (openpyxl + XML của file):
        mọi sheet, giá trị và công thức, định dạng số, ô gộp, hàng / cột ẩn, vùng in, comment,
        gạch ngang, text box; công thức chưa lưu kết quả thì tính bằng Decimal
  → [2] Phép kiểm chung → gắn cờ:
        ô ẩn, gạch ngang, công thức chưa lưu kết quả, ô khác công thức với các ô cùng cột
  → [3] Chuyển thành văn bản (cách mã hoá của SpreadsheetLLM, có bổ sung):
        D27 TEST-PBX... | N27 5980 | T27 5980 [=IF(R27="","",N27*R27)]
        AZ27 14900 [=IF(AS27="","",AS27*AW27)] [not printed]
  → [4] 1 lần gọi LLM (vLLM, JSON schema bắt buộc): trả {value, kind, cells}
  → [5] Code đối chiếu câu trả lời với ô được dẫn:
        khớp ô / là tổng các ô / do model tự tính / lệch → cảnh báo;
        ngày lưu dạng số do code đổi, không để LLM tự đổi
```

**Từng bước sửa lỗi nào của PP1:**

| Lỗi của PP1 | Sửa bằng |
|---|---|
| Không thấy tên công ty trong text box | Bước 1: đọc text box từ XML |
| Lẫn cột giá vốn | Bước 3: ghi công thức và đánh dấu `[not printed]` |
| Đổi ngày dạng số lệch 1 ngày | Bước 5: code đổi ngày |
| Không biết câu trả lời có đúng ô không | Bước 5: đối chiếu với ô nguồn |
| Chỉ đọc sheet đầu, không đọc công thức | Bước 1 và 3 |

**Hiện trạng:**
- Code đã viết xong và qua các phép kiểm không cần LLM (trên file tự tạo có đủ các trường hợp).
- **Chưa chạy đo với LLM.**
- Trong lúc viết, phát hiện và sửa một lỗi của bộ đọc Excel hiện có: file do chương trình tạo (openpyxl) ghi công thức chưa có kết quả, và bộ đọc hiểu nhầm thành kết quả rỗng.

**SQL vẫn cần cho:** bảng lớn không đọc trọn được, và câu hỏi trên nhiều file. Hai phần này chưa làm.

### 4. Rủi ro

- Mới đo trên báo giá thật của **1 công ty**. Dữ liệu của các công ty khác do AI tạo.
- Chưa đo các loại file khác (bảng giá, danh sách, quy định) và câu hỏi trên nhiều file.
- Câu hỏi do AI viết, chưa phải câu sales hỏi thật.
- Chưa xử lý file liên kết nhiều file, và PDF / OCR.
- Mỗi cấu hình 1 lượt, nên chưa biết mức dao động giữa các lần chạy.

### 5. Bước tiếp theo

1. **Thêm dữ liệu thật:** báo giá của công ty khác, file của các phòng ban khác, câu hỏi thật của sales.
2. **Đo phương án đề xuất** trên bộ 90 câu và trên bộ 30 câu đã chuẩn bị cho 23 file dev của 5 công ty (bảng giá, danh sách, quy định, tồn kho, báo giá).
3. **Khoá code,** đo một lần trên bộ dữ liệu chưa từng mở.
