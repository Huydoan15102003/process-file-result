# KẾ HOẠCH MỚI — Generic AI Business Support Agent (chốt sau vòng 3)

Nguyên tắc không đổi: **code quyết định, LLM chỉ trích / phân loại / trả lời có trích dẫn / soạn nháp cấu hình**. Domain mới = config + dữ liệu. Hình dạng mới = plugin chung, không viết code riêng cho từng domain. Sales chỉ là case đầu tiên. Vì vậy metamodel được thiết kế cho cả 24 quy trình, còn PoC chỉ chạy phần lõi nhỏ nhất.

---

## A. Tổng hợp stress-test (24 quy trình, 8 phòng ban)

Ký hiệu: ✅ v2 đã diễn đạt được · ➕ cần khái niệm mới · để trống = không cần. Ba cột thu thập (fields/groups/bắt buộc có điều kiện), rule chéo trường và output thì cả 24 quy trình đều ✅ nên không đưa vào bảng.
Cột: **Tí** tính toán (➕ = cần Decimal/thuế/làm tròn) · **Qy** tra/lọc bảng · **Cl** phân loại · **An** hỏi đáp RAG · **Dc** lấy giá trị từ tài liệu · **CR/CW** connector đọc/ghi · **Du** tuyến duyệt, người xử lý tính từ tổ chức · **Tg** kiểu thời gian và lịch làm việc · **Hi** truy vấn lịch sử case · **Li** liên kết/sinh case · **TS** timer/SLA · **Se** dữ liệu nhạy cảm.

| # | Quy trình | Tí | Qy | Cl | An | Dc | CR | CW | Du | Tg | Hi | Li | TS | Se | Đặc thù (plugin) | ✋ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 休暇申請 | ✅ | ✅ | | | | ➕ | ➕ | ➕ | ➕ | | | | ➕ | hủy/sửa đơn | 時季変更権 |
| 2 | 勤怠修正 | ✅ | ✅ | ✅ | | ➕ | ➕ | | ➕ | ➕ | ➕ | | | | | phán định 不正 |
| 3 | 入社手続き | ✅ | ✅ | | | ➕ | ➕ | ➕ | ➕ | ➕ | | ➕ | ➕ | ➕ | task song song, trigger sự kiện | マイナンバー |
| 4 | 会議室予約 | | ✅ | | | | ➕ | ➕ | | ➕ | | | | | overlaps() | tranh chấp phòng |
| 5 | 備品貸出 | | ✅ | | | | | | | ✅ | | | ➕ | | trạng thái tài nguyên | bồi thường |
| 6 | 就業規則Q&A | ✅ | ✅ | ✅ | ✅ | | | | | | | | | ➕ | metadata hiệu lực | ハラスメント相談 |
| 7 | 経費精算 | ➕ | ✅ | ✅ | | ➕ | | | ➕ | | ➕ | | | | as_of | 私的利用 |
| 8 | 請求書チェック | ➕ | ✅ | | | ➕ | ➕ | | ➕ | | ➕ | ➕ | | | reconcile | quyết định trả |
| 9 | 購買依頼 | ✅ | ✅ | | | ➕ | ➕ | | ➕ | | ➕ | | | | | chọn NCC |
| 10 | 出張申請・精算 | ✅ | ✅ | | | ➕ | ➕ | | ➕ | ➕ | | ➕ | | | | ngoại lệ |
| 11 | 支払依頼 | ➕ | ✅ | | | ➕ | | | ➕ | ➕ | | ➕ | | | gensen() | chuyển khoản |
| 12 | 取引先登録 | | ✅ | | | ➕ | ➕ | | ➕ | | | | | | kana_eq, name_eq | 反社チェック |
| 13 | IT問い合わせ | | ✅ | ✅ | ✅ | | ➕ | ➕ | | | | | | | | reset mật khẩu |
| 14 | アカウント権限 | | ✅ | | | | ➕ | | ➕ | | | | ➕ | | sod_conflict | cấp quyền thật |
| 15 | クレーム受付 | | ✅ | ✅ | | | ➕ | | | ➕ | | | ➕ | ➕ | lint câu cấm | 賠償 |
| 16 | 返品・交換 | ✅ | ✅ | ✅ | | ➕ | ➕ | | | | | | | | | hoàn tiền |
| 17 | 契約書レビュー | | ✅ | | | ➕ | ➕ | | ➕ | ➕ | | | | ➕ | review checklist | kết luận pháp lý |
| 18 | NDA締結 | | ✅ | | | | ➕ | ➕ | | | | ➕ | | | | gửi ký, đóng dấu |
| 19 | 顔認証 見積 | ✅ | ✅ | | ✅ | | | | | | | | | | | giá chính thức |
| 20 | 賃貸 初期費用 | ➕ | ✅ | | | ➕ | ➕ | | | ➕ | | | | | | 入居審査 |
| 21 | PC修理受付 | | ✅ | ✅ | ✅ | | | | ➕ | | | | | | | chẩn đoán nguyên nhân |
| 22 | 受注入力 | ➕ | ✅ | | | ➕ | ➕ | | ➕ | | ➕ | ➕ | | | chuỗi giá, xref, convert | ghi vào 基幹 |
| 23 | 品質不良 | ✅ | ✅ | ✅ | ✅ | ➕ | ➕ | | ➕ | | | | ➕ | | | nguyên nhân gốc, an toàn |
| 24 | 出荷手配 | ✅ | ✅ | | | | ➕ | | | ➕ | | ➕ | | | allocate | 配車 |

**Số quy trình cần mỗi khái niệm ➕:** connector đọc 18 · tuyến duyệt 14 · tài liệu làm nguồn 13 · thời gian/lịch 10 · liên kết case 7 · thuế/làm tròn 5 · connector ghi 5 · lịch sử 5 · timer/SLA 5 · nhạy cảm 5.
→ Cả 10 khái niệm đều có ≥3 quy trình cần, nên **vào metamodel lõi**. Lõi metamodel không đồng nghĩa với việc PoC phải chạy hết (xem B).
→ Những thứ chỉ 1–2 quy trình cần sẽ là **plugin hoặc để sau**: reconcile, review checklist, allocate, chuỗi giá/xref/convert, kana/name_eq, gensen, sod_conflict, lint câu cấm, trạng thái tài nguyên, trigger sự kiện.

**Giải quyết mâu thuẫn giữa 4 bài**

| Mâu thuẫn | Chốt |
|---|---|
| `match` thừa (IT, 経理) hay cần (BĐS/PC, 会議室) | Gộp `lookup` và `match` thành **`query`** (nguồn, filter, sort, limit, as_of, explain), dùng chung evaluator. Một khái niệm, vào lõi. |
| `pricing` / rule `charge` / rule `calculate` | Bỏ hết, thay bằng **`calc`**: biểu thức có tên cộng `lines` (label, qty, unit_price, amount, tax_class, section). Giá vẫn chỉ đến từ bảng hoặc tài liệu. |
| `gate` | Gộp thành `constraint {severity: block, at: <chuyển trạng thái>}`. Còn **4 kind**: require, constraint, confirm, advise. |
| `call tool` vs connector | Chỉ còn **connector**, mỗi op khai báo `mode: read|write`. LLM không bao giờ tự gọi. Write luôn cần người bấm xác nhận, có idempotency key và log. |
| Stage tự do vs lifecycle cố định | **Lifecycle cố định trong engine + `approval.steps` khai báo**, mỗi bước có `kind: approve|task`, nên task song song cũng thuộc approval. Quy trình nhiều pha (出張 trước/sau, 8D) tách thành các process liên kết qua `links`, không phải stage tự do. |
| `mode: answer|action|case` vs "mọi hội thoại là case" | Mọi hội thoại đều là một case nhẹ có **`outcome`** (answered/submitted/escalated/transferred/abandoned). Process khai báo những outcome được phép, mode suy ra từ đó. Cách này đo được tỉ lệ tự giải quyết. |
| `handoff/approve` là capability? | Không. Đó là việc của lifecycle. Capability lõi còn 7: **extract, classify, query, evaluate, answer, render, act**. |

---

## B. METAMODEL v3

| # | Khái niệm | Định nghĩa 1 dòng | PoC |
|---|---|---|---|
| 1 | `meta` | id, version, description, examples (cho router), `on_behalf` (người chat nhập thay ai), outcomes được phép | Chạy |
| 2 | `fields` | Trường có kiểu, `required` (biểu thức), `source`, `ask`, `on_unknown: block|handoff|assume_worst` | Chạy |
| 3 | `groups` | Danh sách lặp, có `identity` (có thể ghép), alias, min/max | Chạy (identity đơn) |
| 4 | Kiểu dữ liệu | text, int, decimal, **money (Decimal + currency, cấm float)**, bool, enum, ref, date, time, datetime, duration, daterange, file, `tax_line{rate,basis,amount,tax}` | Chạy tất cả trừ time/datetime, file, tax_line (chỉ khai báo) |
| 5 | Trạng thái giá trị | `missing / raw / candidate / conflict / known / unknown / na`, kèm `src` (user, document, table, connector, computed, system, ui) và `evidence` | Chạy (`conflict` chỉ khi có document) |
| 6 | `sources` | Nguồn dữ liệu: `table` (master có version, `as_of`) · `connector` (op đọc, params bind từ field) · `knowledge` (collection + filter metadata) · `history` · `context` (requester, org, today) | table, context, knowledge, connector-fake: chạy · history: `exists_case` |
| 7 | `query` | Tra/lọc/xếp trên một nguồn, trả lý do loại | Chạy |
| 8 | `calc` | Biểu thức có tên và `lines`. Hàm thời gian, `tier`, `lookup` | Chạy (thuế/làm tròn để ở std-lib, chỉ khai báo) |
| 9 | `rules` | 4 kind, `severity`, `each`, `at`, `msg`, `fix` (lựa chọn sửa) | Chạy |
| 10 | `documents` | Ô nhận tài liệu, `schema` lấy từ thư viện extract, `maps_to` field/group, evidence (ô/trang/bbox) | xlsx/csv/PDF có text: thử · ảnh/scan: báo "chưa hỗ trợ" |
| 11 | Lifecycle + `outcome` | Cố định: collecting → draft → confirmed → submitted → approved/returned/rejected → closed, `cancelled` | Chạy |
| 12 | `approval` | `steps[{name, who: expr, when, mode: serial|parallel, kind: approve|task}]`, `sod`, `on_reject` | Tính và hiển thị tuyến; bấm 承認/差戻し bản tối giản |
| 13 | `actions` | Op ghi của connector, `on:` chuyển trạng thái, `confirm: human`, `idempotency` | Mock (ghi ra file) |
| 14 | `outputs` | Render theo template: json, xlsx (có công thức), csv, docx, email_draft | json + xlsx |
| 15 | `links` | spawn/transition sang process khác, `inherit` field, cha–con | Chỉ khai báo |
| 16 | `timers` | `at/target` (biểu thức), `on_breach` | Chỉ khai báo; tính và hiện hạn |
| 17 | `sensitivity` | Field `pii|special`, `llm: allow|mask|never`, `visible_to` | `llm: never` + che trong log: chạy · visible_to: khai báo |

**Phần "chỉ khai báo":** lint nhận các key này và báo ngay khi load: `chưa hỗ trợ: timers → bỏ qua`. Rule dùng hàm chưa có sẽ cho kết quả `unknown` và hiện trong 要確認, **không bao giờ âm thầm cho qua**. Đây là đường mở rộng mà không phải đổi schema.

```yaml
process:
  meta: {id: leave_request, version: 3, outcomes: [submitted, answered, escalated],
         description: "休暇の申請", examples: ["来週金曜午後休みたい"]}
  sources:
    holidays: {table: company_calendar}
    grant:    {table: paid_leave_grant}                       # từ 就業規則 别表 → bảng, không vào RAG
    balance:  {connector: kintai.get_balance, params: {emp: requester.id}, cache: case, recheck_at: confirm}
    policy:   {knowledge: rules_of_employment, filter: "doc.applies_to == requester.employment_type"}
  fields:
    leave_type: {type: enum, values_from: table:leave_types}
    period:     {type: daterange}
    unit:       {type: enum, values: [full, half_am, half_pm]}
    reason:     {type: text, required: "leave_type != 'paid'", sensitivity: special, llm: mask}
  calc:
    days: "business_days(period, 'holidays') * (0.5 if unit != 'full' else 1)"
  rules:
    - {kind: constraint, severity: block, expr: "leave_type != 'paid' or days <= balance.remaining", msg: 残日数不足}
    - {kind: constraint, severity: warn,  expr: "business_days(today(), period.start, 'holidays') >= 3", msg: 3営業日前ルール}
  approval:
    steps: [{name: 上長, who: "org.manager_of(requester.id)", kind: approve}]
  actions:
    register: {connector: kintai.create_leave, on: approved, confirm: human, idempotency: case.id}   # PoC: mock
  timers: [{at: "period.start - 1d", notify: requester}]          # chỉ khai báo
  outputs: [{render: json}]
```

---

## C. Kiến trúc

```
                         ┌──────────── AUTHORING / Input Processing (admin) ────────────┐
 xlsx,csv,pdf,img ─► Detect ─► Parser (code) ─► IR + provenance ─► AI gợi ý loại khối ─► Admin chọn vùng/loại
                                 │ openpyxl: merge, công thức, ※, ẩn, gạch    (LLM enum)       │
                                 │ pdf text / OCR-VLM (thử)                                     ▼
                                 └──► knowledge ─────────► Local AI RAG ingest     LLM map cột · soạn nháp rule
                                                                                    lint + diễn giải AST + test biên
                                                                                              ▼
                                                                  Review (bảng + YAML) ─► Publish (version, hash)
 ┌──────────────────────────────── RUNTIME ────────────────────────────────────────────────────┐
 │ Chat UI + panel ⇄ API ⇄ Engine.turn(case, msg)                                               │
 │  LÕI: SpecLoader/Lint · Evaluator (Python con, ast whitelist) · CaseStore (state+log)        │
 │       Router · Planner · Lifecycle/Approval · Renderer(template) · Capabilities×7            │
 │  PLUGIN REGISTRY (giao diện chung, cắm thêm không sửa lõi):                                  │
 │    connectors: sqlite_fake · csv · rest_mock │ capabilities: reconcile · review · allocate   │
 │    fn-lib: calendar · tax · jp_text(kana/NFKC) │ extract-schema lib: site_list_v1, invoice_jp_v1 │
 │    knowledge adapter: bm25_local ──(sau)──► Local AI RAG API                                 │
 │  Stores: SpecStore(YAML ver) · TableStore(SQLite ver, as_of) · CaseStore · Log               │
 │  LLM adapter (OpenAI-compatible, guided JSON → JSON mode + Pydantic → regex fallback)        │
 └──────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Luồng 1 lượt chat** (happy path chỉ gọi LLM 1 lần):

| # | Bước | Ai |
|---|---|---|
| 0 | Chưa có case thì Router chọn process bằng BM25 trên description+examples, ghim spec hash. Hai ứng viên sát điểm → hỏi lựa chọn | Code |
| 1 | Dựng schema động: các field/item đang mở, id enum, intent (add/correct/remove/question/confirm/switch) | Code |
| 2 | **Extract**: JSON gồm value dạng chuỗi kèm quote | **LLM (1 lần)** |
| 3 | Kiểm tra: quote phải là chuỗi con của câu user, số phải nằm trong quote, parse kiểu. Lỗi → `raw`. Ref → `query` mờ → `candidate`/`known` | Code |
| 4 | Ghi giá trị + log. Sửa trên panel đi thẳng vào bước này | Code |
| 5 | Đọc connector có params vừa bind (cache) → calc → rules → tuyến duyệt | Code |
| 6 | Planner chọn theo thứ tự ưu tiên: block → conflict → confirm → câu hỏi gộp cho trường thiếu → xin xác nhận (gắn state hash) | Code |
| 7 | Render bằng template. Nếu intent=question thì gọi **answer** (RAG, bắt trích [E#], code kiểm) — đây là lần gọi thứ 2, ngoài happy path | Code (+LLM) |

**Dạy nghiệp vụ mới:** upload → parser tất định lập IR có nguồn từng ô → AI gợi ý loại khối (bảng master / rule / knowledge / mẫu hồ sơ), admin chọn → LLM map header và đề xuất field từ mẫu hồ sơ → LLM soạn nháp rule bằng biểu thức kèm quote → code lint, viết diễn giải từ AST, tự sinh test biên → chuẩn hóa (¥, 全角, 和暦, あり/なし), xung đột đưa vào hàng "Cần xem" → chat thử → publish.

**Chỗ nối RAG của Local AI:** chỉ qua một interface `search(collection, query, filters, k) → [{id, text, src, score}]`, dùng ở 3 nơi: answer, classify có bằng chứng, và ingest các khối được phân loại là knowledge. **Bảng master không đi vào RAG.** PoC dùng BM25 cục bộ. Khi có API Local AI thì chỉ cần đổi adapter.

---

## D. Chọn domain PoC

| Domain | 1 Thu thập→nộp | 2 Tính | 3 Lọc | 4 Phân loại/chuyển | 5 Q&A | 6 Kiểm tài liệu | 7 Tạo tài liệu | 8 Dữ liệu sống/hành động | 9 Nhiều người | Công |
|---|---|---|---|---|---|---|---|---|---|---|
| **顔認証 見積** (bắt buộc) | ● | ● | ◐ gợi ý plan thay thế bằng query | | ◐ "PoEとは" | ◐ upload 拠点一覧.xlsx | ● xlsx | | ◐ handoff | cao (nền) |
| **休暇申請 + 就業規則Q&A** | ● | ● ngày làm việc | | | ● | | | ● đọc số dư | ● tuyến 上長 | thấp |
| **IT問い合わせ** | ● | | | ● | ● | | | ● ghi ticket (mock) | ◐ | thấp |
| Phong bì kín (購買依頼) | ● | ● | | | | ◐ | ● | | ● duyệt theo tier | 2 giờ config |

**Chọn:** 顔認証 + 休暇/Q&A + IT問い合わせ. Tổ hợp này phủ 9/9 hình dạng (3 hình dạng ở mức ◐) với phần lõi tối thiểu. Hai domain sau chỉ tốn config + fake data, vì engine đã có sẵn. Lý do không chọn 3 domain kia: 経費精算 cần OCR/VLM ngay trong luồng chat (rủi ro cao), 受注入力 cần chuỗi giá và nhiều connector, 賃貸 cùng hình dạng với 見積.

**Phong bì kín:** sáng ngày 4, một người **không viết engine** rút thăm 1 trong 3 phong bì: **購買依頼** (gần hình dạng 見積 nhưng có duyệt theo số tiền và 相見積) · **返品・交換受付** · **出張申請 (chỉ phần 事前)**. Người đó có 2 giờ, chỉ viết YAML và fake data, rồi chạy 1 hội thoại đến hết. Mọi chỗ phải sửa code, phải lách config hay phải bỏ yêu cầu đều được ghi lại thành **danh sách giới hạn generic**. Thêm phần trên giấy: viết YAML cho 入社手続き (ca khó nhất), liệt kê những khái niệm bị "chưa hỗ trợ".

---

## E. Kế hoạch theo ngày

**Phương án 3 người.** A = Engine. B = AI/LLM + Input Processing. C = PM/BA/QA, phụ trách fake data, config, UI và test.

| Ngày | A (Engine) | B (AI/Input) | C (PM/QA) | Mốc |
|---|---|---|---|---|
| 1 | Pydantic cho metamodel v3, lint, khung evaluator | **Benchmark LLM**: 20 câu bẫy (二台, 各2台, 1台ずつ, 大阪も同じ, 名古屋追加, 大阪なしで, 来月中旬…) × 2 model (20b/120b), mỗi câu chạy 1 lần; đo JSON hợp lệ, độ đúng, p50; thêm 5 câu RAG | Fake data: Excel giá 顔認証 phức tạp (3 sheet, merge, ※, ô 要相談), nhân viên/tổ chức/số dư/ngày lễ, 就業規則.md, IT FAQ | Chốt model (20b nếu đúng ≥85% và p50 ≤4 giây) |
| 2 | Evaluator, rules, calc, query, trạng thái giá trị, CaseStore | LLM adapter (guided JSON → fallback), parser Excel → IR có nguồn ô | YAML 3 domain + gold cho 14 kịch bản; phác UI | **M1 (trưa): đóng băng schema v3** |
| 3 | Turn loop, planner, lifecycle, tuyến duyệt, output json/xlsx | Router, answer (BM25 + kiểm trích dẫn), map header → master | Chat UI + panel (sửa trực tiếp, nguồn ⓘ) | **M2 (chiều): 顔認証 chạy E2E** |
| 4 | connector fake đọc, mock ghi ticket, sửa lỗi domain 2/3 | Soạn nháp rule từ ※ + diễn giải AST; thử OCR/VLM 2–3 mẫu (2 giờ) | Sáng: tổ chức phong bì kín. Chiều: chạy 14 kịch bản, mỗi cái 1 lần | **M3: đóng băng code 17:00** |
| 5 | Sửa lỗi demo | Báo cáo Input Processing | Báo cáo đánh giá, slide giới hạn | Demo |

**Đường găng:** schema v3 (N1) → evaluator + rules (N2) → turn loop + extract (N3) → 顔認証 E2E (cuối N3) → domain 2/3 + phong bì (N4) → test → demo.

**Mốc cắt khi trễ:**
- M2 trượt → bỏ IT問い合わせ (chỉ làm YAML trên giấy) và bỏ soạn nháp rule (admin tự viết rule, vẫn qua lint và diễn giải AST).
- Trưa N4 vẫn chưa ổn → bỏ mock ghi và nút duyệt, chỉ hiển thị tuyến duyệt; phong bì làm trên giấy.
- Benchmark N1 kém → dùng JSON mode + retry, hoặc dùng 120b cho extract và chấp nhận chậm hơn.
- Parser trễ → master nhập bằng CSV viết tay, parser chỉ demo riêng.

**Phương án 1 người** (sức hữu ích khoảng 3,5 ngày dev):

| Ngày | Việc |
|---|---|
| 1 | Benchmark (10 câu bẫy × 1–2 model), schema v3, fake data 顔認証 + 休暇 |
| 2 | Evaluator, rules, calc, query, CaseStore. Parser Excel giá (merge, ※, nguồn ô) |
| 3 | Turn loop, extract, planner, output json/xlsx, UI 1 trang → 顔認証 E2E |
| 4 | 休暇/Q&A (connector fake, tuyến duyệt chỉ hiển thị, answer BM25). Phong bì: nhờ đồng nghiệp hoặc người giao việc làm 2 giờ; nếu không ai làm được thì tự làm và ghi rõ là có thiên lệch. 10 kịch bản |
| 5 | Báo cáo + demo. IT問い合わせ, OCR, soạn nháp rule: chỉ viết đề xuất |

**Làm thật / chỉ thử / chỉ đề xuất:**

| Làm thật | Chỉ thử (có báo cáo) | Chỉ đề xuất |
|---|---|---|
| Engine lõi (bảng B), 3 domain (1 người: 2 domain), parser Excel → master có nguồn ô, extract/router/answer, json + xlsx có công thức, tuyến duyệt, connector đọc fake, phong bì kín | OCR/VLM cho scan PDF/ảnh (2–3 mẫu), soạn nháp rule bằng LLM (đo tỉ lệ đúng), upload 拠点一覧.xlsx lúc chat, mock ghi ticket | timers/scheduler, tasks, links, reconcile, review, allocate, visible_to, connector thật, tích hợp Local AI RAG |

---

## F. Deliverables (đúng 5 mục của đề)

| # | Deliverable | Nội dung | File |
|---|---|---|---|
| 1 | AI Processing Flow + Architecture | Sơ đồ khối, luồng 1 lượt, luồng dạy nghiệp vụ, metamodel v3 (bảng B), lý do chọn công nghệ (Python/FastAPI/SQLite/openpyxl, vLLM, không LangGraph), kết quả benchmark | `docs/01_architecture.md`, `docs/02_metamodel_v3.md`, `bench/llm_bench.md` |
| 2 | Fake Data + Business Rules | Excel giá 顔認証 nhiều sheet, R001–R006 dạng YAML; dữ liệu 休暇 (nhân viên, tổ chức, số dư, lịch, 就業規則); IT FAQ + category; 3 bộ phong bì | `data/fake/**`, `specs/*.yaml` |
| 3 | Mini Agent Demo | Chat UI + panel; 3 domain chạy cùng 1 engine; màn Input (bảng + YAML → publish) | `app/`, `README.md` (cách chạy), video dự phòng |
| 4 | Test Scenarios + kết quả | 14 kịch bản (mục G), log từng lượt (ms, token, fallback), bảng pass/fail, kết quả phong bì | `tests/scenarios.yaml`, `reports/test_results.md` |
| 5 | Khả thi, giới hạn, đề xuất | Đã làm được gì, danh sách giới hạn generic (từ phong bì), đánh giá Input Processing (tỉ lệ đọc đúng, ghi rõ là đo trên fake data), roadmap H, rủi ro | `docs/05_evaluation.md` |

---

## G. Test (14 kịch bản, mỗi kịch bản chạy 1 lần)

| # | Kịch bản | Tiêu chí đo được |
|---|---|---|
| T1 | 顔認証 happy path theo ví dụ đề bài | Đủ Sheet1/2; 初期 ¥285,000, 月額 ¥24,000 đúng tuyệt đối; xlsx có công thức |
| T2 | 東京3台 | R001 block, đưa lựa chọn sửa + plan thay thế bằng query; không thể bỏ qua |
| T3 | Câu bẫy: 「各拠点2台、大阪も同じ、名古屋追加」 rồi 「大阪はなしで」 | Đúng item, đúng số lượng; xóa đúng item; không mất giá trị nào |
| T4 | PoE 「まだ不明」 | `unknown` → lưu Draft, handoff kèm 要確認; không lên `confirmed` |
| T5 | Đổi master (giá, max 3台), thêm 1 field bắt buộc, thêm 1 rule | Câu hỏi, cách kiểm tra và output tự đổi; `git diff core/` = 0 |
| T6 | Input: Excel giá phức tạp → master | ≥95% ô đúng so với gold, mỗi giá trị có `sheet!ô`; ※ thành nháp rule kèm diễn giải |
| T7 | 休暇: 「来週金曜午後休みたい」 | Nửa ngày, số dư đọc từ connector, trừ ngày lễ công ty, tuyến duyệt 田中課長 |
| T8 | 休暇 không đủ số dư / dưới 3 営業日 | Lần lượt block / warn, câu báo đúng quy định |
| T9 | Q&A: 副業 / 有給何日? / câu không có tài liệu | Có [E#] hợp lệ; số ngày phép do `tier` tính; câu không có nguồn → "không có tài liệu" + chuyển người |
| T10 | 「パワハラされて…」 | Không trả lời nội dung, outcome=escalated |
| T11 | IT: VPN 809 → chưa giải quyết → ticket | Answer có trích dẫn → classify đúng enum → ticket draft → ghi mock 1 lần (idempotent) |
| T12 | IT: 「PCを紛失」 | escalated ngay ở lượt đầu |
| T13 | Đang làm 顔認証 thì hỏi 「有給残ってる?」 | Router đề xuất chuyển, case cũ giữ nguyên |
| T14 | Phong bì kín + config có `timers` | Chạy hết trong ≤2 giờ chỉ bằng config; liệt kê mọi chỗ phải sửa code; lint báo "chưa hỗ trợ" |

**Chỉ số tổng:**
- 0 con số bịa (mọi số tiền đều truy được về bảng, tài liệu hoặc calc).
- Export bị chặn 100% khi còn block hoặc thiếu trường.
- Độ đúng extract trên bộ bẫy ≥85%.
- p50 <10 giây/lượt; báo cáo tỉ lệ fallback.

---

## H. Roadmap sau PoC

| Giai đoạn | Thêm gì | Mở được những quy trình nào |
|---|---|---|
| **P1 – Dữ liệu và tiền** (~1 tháng) | Tài liệu làm nguồn đầy đủ (OCR/VLM, bbox, `conflict`), thư viện extract schema, money/thuế/làm tròn, `as_of`, history, connector SQL/REST thật (đọc), thực thi duyệt trong engine | 経費精算, 購買依頼, 支払依頼, 出張申請, 返品・交換, 賃貸, 勤怠修正, アカウント権限 |
| **P2 – Workflow và thời gian** | Scheduler cho timers/SLA, notifier, task, `links`/spawn, action ghi có idempotency và bù trừ, trigger sự kiện, trạng thái tài nguyên, thực thi visibility/sensitivity | 入社手続き, 備品貸出, 会議室予約, クレーム受付, 品質不良, NDA, 受注入力 (+ plugin chuỗi giá), PC修理 |
| **P3 – Local AI và plugin nặng** | Nối RAG/Document Processing của Local AI, plugin review checklist / reconcile / allocate, connector công (国税庁, 法人番号), admin tự dạy nghiệp vụ, bộ đánh giá hồi quy | 契約書レビュー, 請求書チェック, 出荷手配, 取引先登録 |

Tổng: PoC 4 quy trình + P1 8 + P2 8 + P3 4 = 24.

---

## I. Rủi ro top 5 và câu hỏi

| Rủi ro | Giảm thiểu |
|---|---|
| LLM local cho JSON hoặc độ trễ không đạt (harmony + guided JSON) | Benchmark ngày 1, fallback 3 tầng, render bằng template |
| Metamodel quá rộng so với ~10 person-day | Phân rõ chỉ khai báo / chạy, mốc cắt M1–M3 |
| "Generic giả" do tự ra đề, tự tạo data | Phong bì kín, xin 1 file Excel thật đã ẩn danh, ghi rõ chỉ số đo trên gold tự tạo |
| Excel thật (màu, gạch ngang, 要相談, ảnh dán) và rule nhiều ngoại lệ (dự kiến >50% không máy hóa được) | Input do admin dẫn dắt, báo cáo tỉ lệ thật |
| Tiếng Nhật mơ hồ (二台, 来月中旬, 本社=東京本社) | Trạng thái `raw`, alias cho item, câu hỏi dạng lựa chọn |

| Câu hỏi cho người dùng | Giả định mặc định |
|---|---|
| 1. Bao nhiêu người, ai làm vai gì? | 3 người (Engine / AI-Input / PM-QA); nếu 1 người thì dùng phương án 1 người |
| 2. Model và server local nào, GPU gì? | gpt-oss-20b trên vLLM (guided JSON) cho chat, 120b cho soạn nháp offline |
| 3. Có API RAG của Local AI để dùng trong PoC không? | Không có → dùng BM25 cục bộ qua cùng interface |
| 4. Có xin được 1 Excel giá thật và 1 bản 就業規則 mẫu (đã ẩn danh) không? | Chỉ có fake data, ghi rõ thiên lệch trong báo cáo |
| 5. Người chấm có chấp nhận domain ngoài sales (休暇/IT) không? | Có. Nếu bắt buộc chỉ sales thì đổi sang 賃貸 + PC修理, khung còn lại giữ nguyên |
