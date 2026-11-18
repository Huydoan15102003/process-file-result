# Kế hoạch làm và đo: hỏi đáp trên file Excel nhỏ

Ngày 2026-11-18. Viết **trước khi chạy**; luật giữ / bỏ ở mục 4 không đổi sau khi thấy kết quả.

## 1. Câu hỏi cần trả lời

1. Model trả **công thức Excel do code tính** có ít "sai không cờ" hơn model **tự trả số** (cách hiện tại) không?
2. Cờ "2 lượt chạy lệch nhau" bắt được bao nhiêu câu sai, bao nhiêu cờ thừa?
3. Model vừa GPU 10–12 GB còn làm được bao nhiêu so với Gemma 26B?
4. Cấu hình chốt có giữ được kết quả trên **công ty chưa thấy** không?

## 2. Dữ liệu

| Bộ | Vai | Nội dung |
|---|---|---|
| `est30` | dev | 30 câu bốc ngẫu nhiên từ 90 câu Estimate, hạt giống ghi trong file danh sách. Bốc theo `qid`, không đọc đáp án |
| `other30` | dev | 30 câu đã có, 23 file của 5 bộ dev (bảng giá, master, tồn kho, hợp đồng, quy định, báo giá) |
| `hold30` | holdout | 30 câu do agent mù viết trên **2 bộ holdout** (người dùng chọn), viết và cất trước khi chạy |

- Hệ thống chỉ đọc `question_ja` và file. Mỗi câu chỉ định sẵn file; chọn file / sheet chưa đo ở đợt này.
- Đặc tả câu hỏi cho `hold30` (viết trước): khoảng 1/3 tra một ô, 1/3 cần lọc hoặc tổng hợp trên bảng, phần còn lại là ô gạch ngang / ẩn / ngoài vùng in, chữ trong ghi chú, và câu không có trong file.
- Hạn chế: các bộ holdout do AI tạo bằng openpyxl, không lưu kết quả công thức, khác file thật.

## 3. Các bước

Mỗi bước chỉ đổi một thứ. Mỗi cấu hình chạy 1 lượt. Cùng model, cùng câu hỏi, trừ bước 4.

| Bước | Cấu hình | Việc phải làm trước |
|---|---|---|
| 0 | Không gọi LLM | Bốc `est30`; viết luật "có cờ" (mục 5) và rubric chấm; agent chấm riêng |
| 1 | **B0**: `agent/excel_qa.py` hiện tại, Gemma 4 26B | Tạo máy Vast, kiểm tên model trên server |
| 2 | **B1**: B0, nhưng câu trả lời số là công thức do code tính | Thêm hàm cho `ingest/evalxl.py` (COUNTIF(S), SUMIF(S), AVERAGE(IFS), MINIFS/MAXIFS, IF/AND/OR, VLOOKUP/XLOOKUP/INDEX/MATCH, hàm ngày). Unit test trên workbook tự tạo. Câu trả lời chữ vẫn dẫn ô như B0. Sai cú pháp thì thử lại 1 lần, kèm lỗi |
| 3 | **B2**: cấu hình tốt hơn của B0/B1, chạy lượt 2; hai lượt ra số khác nhau thì gắn cờ | Không cần code mới ngoài phần so 2 lượt. Cũng cho biết bao nhiêu câu đổi kết quả giữa 2 lượt |
| 4 | Cấu hình chốt, đổi sang **model ≤ 12 GB** | Người dùng duyệt danh sách model |
| 5 | **Holdout**: cấu hình chốt (và B0 làm mốc), mỗi cấu hình 1 lần trên `hold30` | Khoá code bằng commit, ghi hash vào `data/_usage.md` |

## 4. Luật giữ / bỏ (đặt trước)

- **B1 giữ** khi trên cả `est30` và `other30`: số câu sai không cờ không tăng, và số câu đúng không giảm quá 2 câu. Không đạt thì bỏ, quay về B0.
- **Cờ 2 lượt giữ** khi cờ thừa ≤ 25% số cờ (ngân sách ở `quy_trinh_chong_overfit.md` §5).
- **Holdout đạt** khi sai không cờ ≤ 5% số câu (cùng ngân sách). Không đạt thì báo đúng như vậy.
- Chênh vài câu trên 30 câu, 1 lượt, không đủ để nói cấu hình nào hơn. Báo số kèm câu này.
- Bước 3–4 không thêm phần sửa nào chỉ vì một câu dev sai. Lỗi ở dev thì ghi vào danh sách chờ, theo CLAUDE.md §2.

## 5. Chấm

- **"Có cờ" do code quyết định** (chốt 2026-11-18, trước B0). Một câu trả lời **có cờ** khi có ít nhất một điều sau:
  - `check` là `mismatch`, `no_cells` hoặc `computed`;
  - `flags` khác rỗng (chỉ cờ file tự ghi: ẩn, gạch ngang, công thức không có kết quả lưu);
  - `notes` có dòng "cited cell not found";
  - từ B2: số của 2 lượt khác nhau.
- **Không trả lời** = `status` khác `ok`, hoặc hệ thống trả `NOT_IN_FILE`. Nếu đáp án là "không có trong file" thì `NOT_IN_FILE` được chấm là đúng.
- Bảng kết quả mỗi câu: đúng / sai có cờ / **sai không cờ** / không trả lời. Cờ thừa = câu đúng nhưng có cờ.
- Người chấm không quyết định phần cờ.
- **Agent chấm riêng** chỉ quyết định đúng / sai theo đáp án. Không biết câu trả lời của cấu hình nào (xáo trộn, đánh mã).
- **Báo theo từng bộ và từng công ty:** đúng, sai có cờ, sai không cờ, không trả lời, cờ thừa. Báo cả số tốt lên lẫn xấu đi.

## 6. Ghi chú

- Đường dẫn liên kết ngoài và defined name trong Estimate kiểu A còn tên khách thật. `sheet_text` không xuất hai phần này; kiểm lại trước khi gửi văn bản lên Vast.
- Đợt này chưa đo: file lớn, câu hỏi trên nhiều file, chọn file / sheet, SQL trên bảng bản ghi.
