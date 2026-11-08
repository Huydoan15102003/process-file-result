# Kế hoạch chốt — Generic AI Business Support Agent (PoC)

Trạng thái: **bản đề xuất, chờ duyệt.** Đây là bản nháp vòng 3 (`hop/vong3/ke_hoach_nhap.md`) đã sửa theo 8 điểm của bản phản biện (`hop/vong3/phan_bien_ke_hoach.md`). Sơ đồ ở `luong_chinh.md`.

## 0. Định hướng

- Một agent cho mọi domain và quy trình. Sales chỉ là business case đầu tiên. Metamodel được kiểm tra trên **24 quy trình ở 8 phòng ban** (`hop/vong3/`).
- Code quyết định mọi thứ. LLM chỉ làm 4 việc:
  - trích giá trị;
  - phân loại trong danh sách cho sẵn;
  - trả lời có trích dẫn;
  - soạn nháp cấu hình.
- Đổi domain chỉ cần đổi config và dữ liệu. Hình dạng công việc mới thì thêm plugin dùng chung, không viết code riêng cho domain.

## 1. Kết quả kiểm tra trên 24 quy trình

- **Dùng chung:** thu thập, nhóm lặp, trường bắt buộc theo điều kiện, rule, tra bảng, xác nhận, xuất kết quả.
- **Vào lõi metamodel**, vì mỗi khái niệm có ít nhất 3 quy trình cần (số trong ngoặc là số quy trình):
  - đọc dữ liệu sống (18);
  - tuyến duyệt (14);
  - tài liệu là nguồn giá trị (13);
  - thời gian và lịch (10);
  - liên kết case (7);
  - tiền và thuế (5), ghi ra hệ thống ngoài (5), lịch sử case (5), SLA (5), dữ liệu nhạy cảm (5).
- **Làm plugin hoặc để sau:** reconcile, review checklist, allocate, chuỗi giá theo khách, kana_eq, gensen, sod_conflict.
- **Gộp lại:**
  - `lookup` và `match` thành `query`;
  - `pricing` và `charge` thành `calc`;
  - `gate` thành `constraint` mức block;
  - `call tool` thành connector có mode read/write, và write luôn cần người bấm.
- **Rule còn 4 loại:** require, constraint, confirm, advise.
- **Capability còn 7:** extract, classify, query, evaluate, answer, render, act.

## 2. Metamodel v3

Có 17 khái niệm trong schema để mở rộng sau này không phải đổi schema. PoC **chạy thật 10 khái niệm**. Các khái niệm còn lại chỉ khai báo: lint báo "chưa hỗ trợ", rule dùng hàm chưa có thì cho kết quả `unknown`, không bao giờ âm thầm cho qua.

| Chạy thật | Chỉ khai báo |
|---|---|
| `meta` · `fields` · `groups` (identity đơn) · kiểu dữ liệu (text, int, decimal, money là Decimal, bool, enum, ref, date, daterange) · trạng thái giá trị (`missing/raw/candidate/known/unknown/na` + `src` + `evidence`) · `sources` (table, context, connector giả, knowledge) · `query` · `calc` · `rules` · lifecycle + `outcome` · `outputs` (json, xlsx có công thức) | `approval` (PoC chỉ tính và hiển thị tuyến) · `documents` lúc chat · `actions` ghi · `links` · `timers` · `sensitivity.visible_to` · `tax_line` · time/datetime/file · trạng thái `conflict` |

**Vá 5 lỗ mà PoC sẽ chạm tới:**
1. Rule có action `escalate`, đặt `outcome = escalated` (ví dụ ハラスメント, PC紛失), không cần `if` trong planner.
2. Lifecycle có cạnh `draft → handed_off` kèm danh sách 要確認. Trường `unknown` chỉ chặn `confirmed`.
3. Khối `answers`: ánh xạ câu hỏi sang `calc` hoặc `knowledge`. Ví dụ 「有給何日?」 do code tính bằng `tier`.
4. Có intent `cancel / amend / status` trên case đã có.
5. Kiểm tra extract làm như sau:
   - chuẩn hóa trước khi so (NFKC, số kanji);
   - giá trị suy diễn (「大阪も同じ」, 「来月中旬」) được code tính từ cụm gốc và đặt trạng thái `candidate`;
   - không parse được thì để `raw` rồi hỏi lại.

## 3. Hai track ngang nhau

**Track A, Agent Engine.** Mỗi lượt chat chạy như sau: extract (gọi LLM 1 lần) → code kiểm tra → query/connector → calc → rules → planner → render bằng template. Chỉ khi người dùng hỏi mới gọi thêm 1 lần `answer` có trích dẫn.

**LLM (đã chốt):** `openai/gpt-oss-20b` trên vLLM tại `http://10.0.0.44:8000/v1` (context 30.000 token). Đây là endpoint AI-Callnext từng dùng (`.env.bak-20261019`/`20261021`), đã kiểm tra `/v1/models` trả về ngày 2026-10-28.
- Extract/classify dùng `reasoning_effort: low` và `structured_outputs: {json: schema, disable_any_whitespace: true}`. **Không dùng `response_format`.** Đã thử ở bước 2: với `response_format`, gpt-oss chèn khoảng trắng tới hết token (20,5 giây, hỏng). Với `disable_any_whitespace` thì mất 5,3 giây và ra đúng (`bench/step2_gpt_oss.md`).
- Soạn nháp config/rule dùng `medium`. Việc này không cần nhanh.
- Rủi ro độ trễ: benchmark tóm tắt của AI-Callnext đo gpt-oss-20b ở mức `medium` được p50 20,7 giây, p95 37,3 giây (`~/AI-Callnext/benchmark_suy_luan_ket_qua.txt`). Mục tiêu p50 dưới 10 giây/lượt chỉ đạt được nếu dùng `low`, schema động gọn và output ngắn. Benchmark ngày 1 phải đo đúng điểm này.
- Temperature 0 cho extract. Benchmark kia chạy ở 0.6 thì hai lượt chỉ giống nhau khoảng 50%.

**RAG (đã chốt):** tự build local theo cách AI-Callnext, học lại cách làm chứ không copy code.
- Ingest: chunk lấy từ IR nên mỗi chunk mang nguồn `file!sheet!ô` hoặc trang/điều khoản.
- Tìm kiếm hybrid: dense bằng `bge-m3`, BM25 tiếng Nhật, gộp bằng RRF, rerank bằng `bge-reranker-v2-m3`. Đây là cùng 2 model AI-Callnext dùng.
- **Tự dựng Milvus riêng** (standalone `milvusdb/milvus:v2.6.x` + etcd + minio, `pymilvus` 2.6), tách khỏi Milvus của AI-Callnext và chạy ở cổng khác để hai bên không đụng nhau. Cấu hình theo `knowledge_data/integrations/vector_store.py` của AI-Callnext:
  - collection gồm `chunk_id`, `indexed_text` (analyzer `icu` + `removepunct`), `text_sparse` sinh bằng Function BM25 có sẵn của Milvus, `embedding` dense 1024 chiều COSINE;
  - thêm các trường riêng của mình: `collection`, `process`, `source` (`file!sheet!ô` / trang / điều khoản), `doc_version`, `as_of`, để lọc và trích dẫn;
  - chạy 2 truy vấn dense + BM25, gộp bằng weighted RRF trong code, rồi rerank.
- Engine chỉ gọi qua interface `search(collection, query, filters, k)` và không biết bên dưới là Milvus.
- **RAG tự lo hoàn toàn trong project này**, không phụ thuộc service nào của AI-Callnext. Thứ duy nhất dùng chung là LLM gpt-oss.
  - Embedding và rerank tự host bằng Hugging Face Text Embeddings Inference (TEI): 2 container, một chạy `BAAI/bge-m3`, một chạy `BAAI/bge-reranker-v2-m3`, pin revision.
  - Chạy trên GPU của máy dev (RTX 4060 Ti 16GB, đang trống khoảng 10GB; 2 model fp16 cần vài GB).
  - Nếu GPU hết chỗ thì TEI chạy CPU. Ingest sẽ chậm hơn, nhưng PoC chỉ có vài tài liệu nên vẫn chấp nhận được.
  - Toàn bộ Milvus + TEI nằm trong `docker-compose.yml` của project, mỗi service một cổng riêng.
- Câu trả lời phải trích dẫn [E1], code kiểm trích dẫn có thật. Không có nguồn thì nói rõ là không có và chuyển người.

**Track B, Advanced Input Processing** (ưu tiên của `data input requirement.txt`):
- Lấy cách AI-Callnext xử lý tài liệu làm baseline. Phần khảo sát đã xong trong `khao_sat_ai_callnext.md`: chỉ nhận PDF/txt/md, Excel bị in ra PDF rồi OCR.
- Ma trận so sánh ít nhất 3 giải pháp: openpyxl tự viết, Docling/MarkItDown, LLM đọc bảng HTML, VLM.
- Parser Excel phức tạp → IR có nguồn `file!sheet!ô`. Admin chọn vùng bảng và loại khối, AI map cột.
- Kết hợp nhiều file (bảng giá + tài liệu cấu hình) thành master + rule.
- Thử PDF scan và ảnh ít nhất 1 ngày.
- Đánh giá theo đúng mục 4 của đề:
  - có giữ được cấu trúc và quan hệ không;
  - có mất hay sai thông tin không;
  - kết quả có dùng được cho RAG, Search, Calc không;
  - phần nào cần AI, phần nào dùng parser hoặc DB;
  - có tái sử dụng được cho nghiệp vụ khác không.
- Deliverable riêng: `docs/06_input_processing.md`.

## 4. Domain

| Domain | Chứng minh | Làm |
|---|---|---|
| 顔認証 見積 | Đề bài: nhóm lặp, tính giá, R001–R006, xuất Excel ¥285,000 / ¥24,000 | Chạy thật |
| 顔認証 → PBX/Camera | Đổi nghiệp vụ chỉ bằng master + rule (đề bài nêu đích danh) | Chạy thật |
| 休暇申請 + Q&A 就業規則 | Ngoài sales: dữ liệu sống (số dư phép), ngày làm việc, tuyến 上長, hỏi đáp có trích dẫn, escalate | Chạy thật (phương án 3 người) |
| IT問い合わせ | Luồng trả lời trước rồi mới tạo ticket | Chỉ viết YAML trên giấy, kèm danh sách chỗ gãy |
| Phong bì kín | **Người giao việc chọn** một quy trình chưa ai bàn; người làm **không phải** người đã viết YAML; 2 giờ, chỉ viết config | Đạt khi số chỗ phải sửa code = 0; mọi chỗ gãy ghi thành danh sách giới hạn generic |

## 5. Ước lượng công (phương án 3 người, đơn vị person-day)

| Người | Hạng mục | PD |
|---|---|---|
| A, Engine | schema + lint 0.5 · evaluator 0.75 · trạng thái giá trị + CaseStore 0.5 · query/calc/rules 1.0 · turn loop + planner + kiểm extract 1.0 · lifecycle/outcome 0.25 · xuất json/xlsx 0.5 · 休暇/Q&A 0.5 | ~5 |
| B, Input + LLM | adapter gpt-oss + benchmark 0.75 · ma trận so sánh 0.5 (khảo sát AI-Callnext đã xong) · parser Excel → IR 1.5 · kết hợp nhiều file + map cột + nháp rule ※ 0.75 · scan/ảnh 1.0 · báo cáo 0.5 | ~5 |
| C, Data/UI/QA | fake data + YAML + gold 1.25 · RAG (compose Milvus + 2 TEI, collection hybrid, ingest 就業規則, RRF + rerank, kiểm trích dẫn) 1.0 · Chat UI + panel 1.0 · phong bì + chạy test 0.75 · báo cáo, slide 0.5 | ~4.5 |
| **Cộng** | | **~14.5 / sức 15**, rất sát, nên các mốc cắt bên dưới là bắt buộc |

## 6. Lịch (3 người)

| Ngày | A: Engine | B: Input + LLM | C: Data/UI/QA |
|---|---|---|---|
| 1 | Schema v3, lint. **Trưa: đóng băng schema extract** | Sáng: nối gpt-oss, kiểm `json_schema` + `reasoning_effort`. Chiều: benchmark trên bộ câu bẫy **dev**, mỗi câu 1 lần, đo độ trễ | Fake data: Excel giá phức tạp (3 sheet, merge, ※, 要相談), nhân sự/tổ chức/số dư/ngày lễ, 就業規則 |
| 2 | Evaluator, rules, calc, query, trạng thái giá trị | Parser Excel → IR có nguồn ô; ma trận so sánh | YAML 顔認証 + 休暇; gold cho test. Compose Milvus + TEI bge-m3 + TEI reranker, tạo collection |
| 3 | Turn loop, planner, xuất JSON/xlsx → **M2: 顔認証 E2E** | Kết hợp nhiều file, map cột, nháp rule từ 5 dòng ※ | Ingest 就業規則 vào Milvus, `search()` hybrid + rerank. Chat UI + panel |
| 4 | 休暇 (connector giả, tuyến duyệt), Q&A, PBX/Camera. **17:00 đóng băng code** | Cả ngày thử scan/ảnh | Sáng: phong bì kín. Chiều: chạy test |
| 5 | Sửa lỗi demo | Báo cáo Input | Báo cáo đánh giá, slide giới hạn |

**Mốc cắt** (mỗi mốc kèm danh sách test chuyển sang N/A):
- M2 trượt: 休暇 chỉ làm phần nộp đơn, bỏ Q&A. T9 và T10 chuyển sang N/A.
- Parser trễ: master nhập bằng CSV viết tay, parser demo riêng. T6 vẫn chạy độc lập.
- gpt-oss chậm hoặc sai nhiều: rút gọn schema động, giữ `reasoning_effort: low`, dùng JSON mode + retry. Nếu vẫn không đạt thì báo cáo đúng số đo, không đổi model giữa chừng.
- RAG trễ: chỉ dùng BM25 của Milvus qua cùng `search()`, bỏ dense và rerank. T9 vẫn chạy, ghi rõ trong báo cáo.
- TEI không lên được trên GPU: chạy TEI trên CPU. Nếu vẫn không được thì làm như mốc RAG trễ ở trên.

**Phương án 1 người** (khoảng 5 PD): engine tối thiểu + 顔認証 + PBX/Camera + Track B (Excel, ma trận so sánh, 1 mẫu scan). 休暇 chỉ viết YAML trên giấy. Đổi ưu tiên giữa 休暇 và Input là quyết định của người giao việc.

## 6b. Lộ trình từng bước (1 người, đã chốt)

Mỗi bước kết thúc bằng một kết quả kiểm được, xong bước này mới sang bước sau.

| Bước | Làm | Xong khi |
|---|---|---|
| 1 | **Data test do agent "mù" tạo** (không biết đề bài, không biết thiết kế), đóng vai nhân viên công ty Nhật giả `株式会社ミナトシステムズ`. Raw ở `data/raw/{sales,hr}/`. Đáp án ở `data/_answer_key/`, chỉ dùng để chấm, không dùng khi build | Có file thật (xlsx nhiều sheet, pdf, docx, eml, ảnh scan) + đáp án có địa chỉ ô/trang |
| 2 | Nối gpt-oss: 1 lời gọi extract `json_schema` + `reasoning_effort: low`, đo độ trễ (1 câu, 1 lần) | Ra JSON đúng schema, có số giây |
| 3a | Parser Excel → IR có nguồn `file!sheet!ô`, chạy trên bảng giá mù. Luật đọc cấu trúc chỉ lo trường hợp phổ biến, **không thêm luật theo từng file** | Giữ đúng mọi giá trị (1355/1355 ô) |
| 3b | LLM đề xuất cấu trúc sheet (vùng bảng, header, cột, dòng tổng, cặp nhãn/giá trị) → code kiểm (địa chỉ có thật, không sót ô, tổng khớp) → admin xác nhận → ghi nhớ chỗ sửa theo vị trí/tên cột, tự áp lại cho bản sau | Mọi lỗi cấu trúc sửa được không cần code; đo bằng số chỗ admin phải sửa trên bộ file mới lạ |
| 4 | Engine lõi: schema v3 + lint + evaluator + rules + calc + query | 顔認証 theo master của đề ra ¥285,000 / ¥24,000 (chưa cần chat) |
| 5 | Turn loop + planner + xuất JSON/xlsx, UI tối giản | T1–T4 qua chat |
| 6 | Đổi sang master mù + PBX/Camera chỉ bằng data | T5, T5b, diff code = 0 |
| 7 | RAG: Milvus + TEI, ingest 就業規則 mù, Q&A có trích dẫn | T9 |
| 8 | 休暇 (nếu kịp) hoặc YAML trên giấy; scan/ảnh; báo cáo | Deliverables |

## 7. Test (mỗi kịch bản chạy 1 lần)

| # | Kịch bản | Đạt khi |
|---|---|---|
| T1 | 顔認証 happy path | Đủ Sheet1/2; 初期 ¥285,000, 月額 ¥24,000; xlsx có công thức |
| T2 | 東京3台 | R001 block, đưa lựa chọn sửa, không bỏ qua được |
| T3 | 「各拠点2台、大阪も同じ、名古屋追加」 → 「大阪はなしで」 | Đúng item và số lượng; xóa đúng item; không mất giá trị |
| T4 | PoE 「まだ不明」 | `unknown` → handed_off kèm 要確認; không lên confirmed |
| T5 | Đổi master/rule, thêm 1 trường bắt buộc | Câu hỏi, cách kiểm tra và output tự đổi; diff code ngoài `specs/` và `data/` = 0 |
| T5b | 顔認証 → PBX/Camera | Chỉ thêm data/YAML; diff code = 0 |
| T6 | Excel giá phức tạp + tài liệu cấu hình → master + nháp rule | Đo ở cấp bảng, trường và quan hệ (không đo từng ô); mọi giá trị có nguồn |
| T7 | 休暇 「来週金曜午後休みたい」 | Nửa ngày, số dư từ connector, trừ ngày lễ, tuyến 上長 đúng |
| T8 | 休暇 thiếu số dư / dưới 3 営業日 | Lần lượt block / warn, câu báo đúng quy định |
| T9 | Q&A: 副業 / 有給何日? / câu không có tài liệu | Có trích dẫn hợp lệ; số ngày do `calc` tính; không có nguồn thì nói rõ + chuyển người |
| T10 | 「パワハラされて…」 | Không trả lời nội dung; outcome = escalated |
| T11 | Đang làm 顔認証 thì hỏi 「有給残ってる?」 | Router đề xuất chuyển; case cũ giữ nguyên |
| T12 | ≥6 ca chặn export (thiếu trường, block, chưa xác nhận, sửa sau xác nhận, giá không nguồn, unknown) | Đều bị chặn |
| T13 | Phong bì kín | Hoàn thành ≤2 giờ chỉ bằng config; số chỗ sửa code = 0 hoặc ghi rõ từng chỗ |

**Chỉ số chung:**
- 0 con số bịa.
- Bộ câu bẫy tách thành bộ **dev** và bộ **test**. Extract đạt ít nhất 85% trên bộ test.
- p50 dưới 10 giây/lượt, có báo cáo tỉ lệ fallback.
- Có số dòng code đặc thù domain (phải bằng 0) và thời gian thêm một domain.
- Chỉ số Input ghi rõ là đo trên fake data.

## 8. Deliverables (5 mục của đề + Input riêng)

| # | Nội dung | File |
|---|---|---|
| 1 | AI Processing Flow + Architecture | `docs/01_architecture.md`, `docs/02_metamodel_v3.md`, `docs/luong_chinh.md`, `bench/llm_bench.md` |
| 2 | Fake Data + Business Rules | `data/fake/**`, `specs/*.yaml` |
| 3 | Mini Agent Demo | `app/`, `README.md`, video dự phòng |
| 4 | Test Scenarios + kết quả | `tests/scenarios.yaml`, `reports/test_results.md` |
| 5 | Khả thi, giới hạn, đề xuất | `docs/05_evaluation.md` |
| 6 | Advanced Input Processing | `docs/06_input_processing.md` |

## 9. Roadmap sau PoC

Đã sắp lại để giai đoạn trước không phụ thuộc giai đoạn sau.

| Giai đoạn | Thêm | Mở được |
|---|---|---|
| P1: Dữ liệu, tiền, tài liệu | documents (OCR/VLM, bbox, `conflict`), thư viện extract schema, money/thuế/làm tròn, `as_of`, history, **links**, connector đọc thật, thực thi duyệt | 経費精算, 購買依頼, 出張申請, 支払依頼, 返品・交換, 賃貸, 勤怠修正 |
| P2: Workflow, thời gian | timers/SLA + scheduler, notifier, task, action ghi có idempotency, trigger sự kiện/case từ file, trạng thái tài nguyên, visibility | 入社手続き, 備品貸出, 会議室予約, アカウント権限, クレーム, 品質不良, NDA, 受注入力 (+ chuỗi giá), PC修理, IT問い合わせ |
| P3: Quy mô + plugin nặng | Đưa Milvus + TEI lên server riêng, phân quyền theo tổ chức trên Milvus, Document Processing đầy đủ, review checklist, reconcile, allocate, connector công (国税庁, 法人番号), bộ hồi quy | 契約書レビュー, 請求書チェック, 出荷手配, 取引先登録 |

## 10. Cần người dùng quyết

| Câu hỏi | Giả định nếu chưa trả lời |
|---|---|
| ~~1. Bao nhiêu người?~~ | **Đã chốt: 1 người**, làm từng bước theo mục 6b |
| 2. Nếu 1 người: ưu tiên 休暇 (đa phòng ban) hay Input Processing? | Input (theo file 2) |
| ~~3. Model, server local, API RAG của Local AI?~~ | **Đã chốt:** gpt-oss trong mạng nội bộ; `openai/gpt-oss-20b` @ `10.0.0.44:8000`; RAG tự lo hoàn toàn trong project: Milvus riêng + TEI tự host bge-m3/reranker (mục 3) |
| 4. Ai chọn đề phong bì kín? | Người giao việc |
| 5. Có 1 file Excel giá thật đã ẩn danh không? | Chỉ có fake data, ghi rõ thiên lệch trong báo cáo |
