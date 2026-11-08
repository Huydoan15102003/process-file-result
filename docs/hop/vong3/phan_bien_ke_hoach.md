# Phản biện KẾ HOẠCH vòng 3

Kết luận ngắn: kế hoạch này là thiết kế tốt cho một nền tảng 3 tháng, nhưng là kế hoạch tồi cho 5 ngày. Phần "generic" vẫn còn lỗ ở đúng những chỗ mà demo sẽ chạm tới. Input Processing, ưu tiên mới nhất của đề, đang bị xếp làm việc phụ.

## 1. Có thật generic không? Hardcode ngầm

**Thử 出張申請 (roadmap P1) bằng v3:**
- Hai pha 事前 → đi → 精算. Mục B#11 nói tách thành hai process nối bằng `links`, nhưng `links` chỉ được khai báo và nằm ở P2. P1 vì thế phụ thuộc P2.
- Rule "事前承認 xong trước ngày đi" phải đọc trạng thái của case cha. Trong v3 không có biểu thức nào làm được việc này (`history` chỉ có `exists_case`).
- 精算 phải trừ 仮払 lấy từ case cha. Việc này cần `inherit`, cũng chỉ khai báo.
→ Gãy ở `links`, ở truy vấn trạng thái giữa các case và ở `inherit`.

**Thử 受注入力 (P2):**
- Case bắt đầu từ một file FAX/PDF, không phải từ chat. v3 không có `origin/trigger`, còn lifecycle luôn bắt đầu bằng `collecting` qua chat.
- Giá đi theo chuỗi hợp đồng → hạng khách → giá chuẩn, lúc fallback phải chuyển người duyệt và phải ghi lại bước nào trong chuỗi đã cho ra giá. `calc` chỉ có `lookup` và `tier`.
- Mỗi dòng cần trạng thái riêng (dòng 2 NG nhưng case vẫn chạy tiếp) và identity ghép. Ở PoC, identity chỉ là identity đơn.
→ Phải viết plugin `price_book`, nghĩa là đúng "code theo hình dạng" mà B tự nhận.

**Hardcode ngầm ngay trong PoC:**
- **Escalate/outcome không có trong metamodel.** T10 (パワハラ) và T12 (PC紛失) đòi `outcome=escalated`, nhưng 4 kind rule (require/constraint/confirm/advise) không có kind nào đặt được outcome. Nếu cứ chạy thì chắc chắn đó là `if` trong planner.
- **Luồng IT là "trả lời trước, hỏi đã giải quyết chưa, rồi mới tạo ticket".** Planner (C bước 6) có thứ tự cứng block → conflict → confirm → hỏi trường thiếu. Bước answer chỉ chạy khi `intent=question`, trong khi 「VPNに繋がらない」 không phải câu hỏi. v3 đã bỏ `steps`, nên T11 không thể chạy chỉ bằng config.
- **T9 「有給何日?」 do `tier` tính:** v3 không có cách ánh xạ một câu hỏi sang một phép calc (stress-test HR có đề xuất `calc_answers`, v3 làm rơi mất).
- **Thao tác trên case đã có** (hủy, sửa, hỏi tiến độ). HR ghi nhận 4/6 quy trình cần, vậy mà v3 xếp vào "plugin" của 休暇. Đây là việc chung của mọi case, không phải đặc thù.
- **Kiểm tra extract ở C bước 3** ("quote là chuỗi con, số nằm trong quote") làm hỏng đúng các câu bẫy của T3: 「大阪も同じ」 (giá trị suy ra, không có trong quote), 「二台」 (số kanji), 「来月中旬」 (giá trị tính ra).

## 2. Khối lượng

Ước lượng (person-day, PD) cho phương án 3 người:

| Hạng mục | PD |
|---|---|
| Pydantic 17 khái niệm + lint "chưa hỗ trợ" | 1,0 |
| Evaluator: ast whitelist, Decimal, hàm ngày, lan truyền `unknown` | 1,5 |
| 7 trạng thái giá trị + evidence + CaseStore/log | 1,0 |
| query + calc/lines + rules (each/at/fix) | 1,5 |
| Turn loop, 6 intent, planner, kiểm extract | 1,5 |
| LLM adapter 3 tầng + benchmark 2 model | 1,0 |
| Router + answer BM25 tiếng Nhật + kiểm trích dẫn | 1,25 |
| Lifecycle + tuyến duyệt + nút 承認 + resolver tổ chức | 1,0 |
| Connector fake, mock ghi idempotent, sensitivity | 0,75 |
| Render json + xlsx có công thức | 0,75 |
| Parser Excel → IR (merge/công thức/※/ẩn/gạch), map header | 2,0 |
| Màn Input (bảng + YAML → publish, version) | 1,0 |
| Soạn nháp rule + diễn giải AST + test biên | 1,0 |
| OCR/VLM | 0,5 |
| Chat UI + panel sửa trực tiếp + ⓘ nguồn | 1,5 |
| Fake data 3 domain + 3 phong bì + YAML + gold 14 kịch bản | 2,0 |
| Chạy test, báo cáo, 5 deliverable, slide, video | 2,5 |
| **Cộng** | **≈22** |
| Tích hợp/sửa lỗi +20% | **≈26** |

Sức thật: khoảng 10–11 PD (chính mục I của kế hoạch cũng ghi ~10). **Vượt khoảng 2,5 lần.** Phương án 1 người cần khoảng 18 PD trên 3,5 ngày dev, **vượt 5 lần**. Các mốc cắt mới chỉ gỡ được khoảng 3 PD.

**Cắt mà vẫn giữ thông điệp generic:**
- **Chạy thật 10 khái niệm:** meta, fields, groups, kiểu dữ liệu (bỏ time/file/tax_line), trạng thái giá trị (bỏ `conflict`), sources (table, context, connector-fake), query, calc, rules, lifecycle+outcome, outputs. Bảy khái niệm còn lại chỉ lint "chưa hỗ trợ". Như vậy đã là bằng chứng cho "mở rộng không phải đổi schema".
- **Domain:** 顔認証 + 休暇/Q&A. IT chuyển thành YAML trên giấy kèm danh sách chỗ gãy, không code.
- **Phép thử generic rẻ nhất, đề bài nêu đích danh:** đổi 顔認証 → PBX hoặc Camera chỉ bằng master + rule (xem mục 4).
- **Bỏ:** nút duyệt, mock ghi, màn publish có version, soạn nháp rule bằng LLM (chỉ thử trên 5 dòng ※), ⓘ nguồn trên UI (giữ trong JSON).

## 3. Mâu thuẫn nội bộ

1. **Roadmap H không khớp với chính bảng A.** P1 có 出張 (cần Li), 支払依頼 (cần Li) và アカウント権限 (cần TS), trong khi `links` và `timers` nằm ở P2.
2. **D tuyên bố "phủ 9/9 hình dạng".** Thực tế hình dạng 6 dựa vào upload 拠点一覧, mà E xếp vào "chỉ thử"; hình dạng 9 chỉ hiển thị tuyến duyệt; hình dạng 8 phần hành động chỉ là mock. Nếu M2 trượt thì bỏ IT, mất luôn hình dạng 4. Phương án 1 người tối đa phủ 6–7/9.
3. **Mốc cắt mâu thuẫn với test.** Cắt trưa N4 bỏ mock ghi, nhưng T11 vẫn đòi "ghi mock 1 lần". Bỏ IT khi M2 trượt, nhưng T11 và T12 vẫn nằm trong 14 kịch bản.
4. **Lifecycle không có cạnh handoff từ draft,** trong khi T4 đòi "Draft + handoff, không lên confirmed".
5. **`conflict` ghi "Chạy" nhưng chỉ phát sinh khi có document,** mà document lúc chat chỉ ở mức "thử".
6. **Benchmark N1 đo prompt extract trước khi schema đóng băng (M1, trưa N2).** Kết quả benchmark sẽ hết hiệu lực khi schema đổi.
7. **Ngưỡng ≥85% vừa dùng để chọn model (N1) vừa là tiêu chí thành công,** trên cùng bộ câu bẫy dùng để tinh chỉnh prompt.

## 4. Bám đề bài

- **5 deliverable:** đã ánh xạ đủ. Chat UI, JSON, xlsx có công thức, model local đều có.
- **Input bị lép vế rõ.** File "data input requirement" ghi "*trước mắt ưu tiên* Advanced Input Processing", kèm yêu cầu khảo sát Local AI đang xử lý thế nào và so sánh các giải pháp. Kế hoạch dành khoảng 3,5/26 PD, B chỉ làm Input bán thời gian, OCR được 2 giờ, phương án 1 người đẩy OCR xuống "chỉ đề xuất". Các mục còn trống:
  - Không có ma trận so sánh (openpyxl tự viết, Docling, MarkItDown, LLM trên HTML-table, VLM).
  - Không khảo sát Local AI.
  - Không thử Structured từ DB/JSON, không thử biểu mẫu Semi-structured.
  - Không thử "kết hợp nhiều file" (bảng giá + tài liệu cấu hình), dù đó là ví dụ chính của đề.
  - Không có bộ tiêu chí theo đúng mục 4 của đề (giữ cấu trúc/quan hệ, mất hay sai thông tin, có dùng được cho RAG/Search/Calc, phần nào cần AI và phần nào dùng parser).
  - Input không có deliverable riêng, bị gộp vào #5.
- **Đề bài nêu rõ phép thử "顔認証 → PBX/Camera không sửa code lõi".** Kế hoạch không có kịch bản này, chỉ có T5 sửa master.

## 5. Tiêu chí thành công

- **"Export bị chặn 100%"** chỉ dựa trên n=2 (T2, T4). Con số 100% có được gần như mặc nhiên, không phải bằng chứng.
- **T6 "≥95% ô đúng":** parser tất định đọc ô gần như luôn đúng 100%. Cái khó là nhận ra vùng bảng, header, liên kết ※ với rule và quan hệ giữa các sheet. Phải đo ở cấp bảng, trường và quan hệ.
- **T5 `git diff core/` = 0 có thể lách:** hàm mới cứ đưa vào fn-lib hoặc plugin là xong. Phải đo diff của toàn bộ code ngoài `specs/` và `data/`.
- **T14 không có điều kiện đạt rõ** ("chỉ bằng config" nhưng lại "liệt kê chỗ sửa code"). Phong bì cũng không kín:
  - Cả 3 phong bì đều do chính nhóm chọn, và đều là hình dạng gần 見積. Stress-test 経理 chọn 購買依頼 chính vì nó "cùng hình dạng"; stress-test IT/CS nhận xét 返品 là "quá giống 見積".
  - Người làm là C, người vừa viết YAML cho 3 domain nên đã hiểu engine.
- **Tiêu chí ≥85% trên 20 câu, mỗi câu chạy 1 lần:** chấp nhận được nếu bộ test tách khỏi bộ dev và báo cáo kèm khoảng tin cậy.
- **Thiếu chỉ số generic thật:** số dòng code đặc thù domain, thời gian thêm một domain, số khái niệm "chưa hỗ trợ" gặp phải.

## 6. Danh sách sửa bắt buộc (xếp theo mức quan trọng)

1. **Cắt phạm vi chạy** (B cột PoC, D, E, bảng "Làm thật"). Chạy 10 khái niệm, 2 domain (顔認証 + 休暇/Q&A), IT làm trên giấy. Thêm bảng ước lượng PD cho từng hạng mục, có tổng so với sức thật, cho cả phương án 3 người và 1 người.
2. **Nâng Input thành track chính** (E cột B từ N1, F thêm `docs/06_input_processing.md`, G thêm T-Input).
   - Khảo sát Local AI.
   - Ma trận so sánh ≥3 giải pháp.
   - Thử nhiều file kết hợp.
   - Ít nhất 1 ngày cho scan/ảnh.
   - Tiêu chí theo mục 4 của đề.
   - Phương án 1 người cũng không được bỏ OCR.
3. **Vá lỗ metamodel mà PoC sẽ chạm** (B#9, B#11, C bước 6–7):
   - Thêm action `set_outcome/escalate` cho rule.
   - Thêm cạnh draft → handoff trong lifecycle.
   - Thêm ánh xạ câu hỏi → calc.
   - Thêm intent `cancel/amend/status` trên case đã có.
   - Còn nếu giữ IT thì phải có `steps` (answer-first). Không thì bỏ IT.
4. **Sửa kiểm tra extract ở C bước 3.** Chuẩn hóa trước khi so (số kanji, NFKC). Cho phép giá trị kiểu `derived` (tham chiếu「同じ」, ngày tương đối) có quote là cụm gốc, code tính ra giá trị và đặt trạng thái `candidate`.
5. **Thêm T5b "顔認証 → PBX/Camera chỉ bằng data"** (G, D). Phong bì phải do người giao việc chọn từ những quy trình chưa bàn, và người làm không phải C. T14 cần điều kiện đạt định lượng: số chỗ sửa code = 0 trong ≤2 giờ.
6. **Sửa tiêu chí** (G, chỉ số tổng):
   - Tách bộ câu bẫy dev và test.
   - T6 đo ở cấp bảng/quan hệ.
   - T5 đo diff toàn repo ngoài `specs/` và `data/`.
   - Thêm ít nhất 6 ca chặn export.
   - Thay "9/9" bằng bảng phủ thực tế theo từng phương án.
7. **Sửa roadmap H.** Chuyển 出張, 支払依頼, アカウント権限 sang P2, hoặc đưa `links` và `timers` lên P1. Cập nhật lại tổng 4 + 8 + 8 + 4.
8. **Đồng bộ lịch và mốc cắt với test** (E, G):
   - Đóng băng schema extract vào cuối N1, trước khi benchmark.
   - Mỗi mốc cắt kèm danh sách test bị hủy hoặc đổi sang N/A (T11, T12).
   - Ghi chú `conflict` = chỉ khai báo.
