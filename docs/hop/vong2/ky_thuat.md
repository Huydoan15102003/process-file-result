# Vòng 2 — Hội đồng Kỹ thuật (Dev engine + AI/Data)

Nguyên tắc chung: **code quyết định, LLM chỉ làm 4 việc** — trích giá trị (extract), diễn đạt (render), phân loại trong enum có trích dẫn (classify), soạn nháp cấu hình từ tài liệu (author). Model: ~20B MoE (gpt-oss-20b) cho chat, 120B chỉ dùng soạn nháp offline.

## 1. Mong muốn ↔ khả năng thật trên LLM local

✅ làm tốt · ◐ làm được nếu thiết kế đúng · ✘ không hứa trong PoC

| Mong muốn | KL | Cách làm / lý do |
|---|---|---|
| Gõ 1 câu tự nhiên, điền được nhiều trường | ✅ | schema động mỗi lượt, `path` là enum các trường đang mở |
| Không hỏi lại, hỏi ít, có lựa chọn | ✅ | Planner bằng code; lựa chọn lấy từ enum/master |
| Báo R001 + cách sửa | ✅ | rule chạy bằng code, `resolve_hint` lấy từ cấu hình |
| Không bịa giá, giá có nguồn | ✅ | LLM không bao giờ xuất số tiền; pricing đọc từ master |
| Đổi ý / thêm 拠点 giữa chừng | ◐ | intent `correct/add/remove` + khớp `identity` của item; mỗi lần sửa là một event |
| Thêm sản phẩm khác (camera) giữa chừng | ◐ | router phát hiện → mở hồ sơ con liên kết; nếu chưa có quy trình thì ghi vào 特記事項 |
| "Khách nói chắc có" → 要確認 | ◐ | extract trả `certainty: sure/hedged` → `st=candidate`, giữ nguyên quote |
| "PoE là gì?" | ◐ | glossary/RAG, bắt trích [E1]; không có nguồn thì nói "không có tài liệu" |
| Upload biên bản/Excel của khách → rút yêu cầu | ◐ | cùng pipeline Input; kết quả là `candidate`, người xác nhận theo lô |
| GAP 勤怠 so với Feature Master | ◐ | classify chọn trong {có sẵn, không hỗ trợ, cần hỏi Dev} + feature_id + quote; effort luôn để human-gate |
| Lọc căn/PC theo điều kiện cứng, nêu lý do loại, gợi ý nới | ✅ | SQL/biểu thức; đếm số căn bị loại theo từng tiêu chí |
| Khớp ngữ nghĩa ("chạy được Zoom") | ◐ | knowledge đổi nhu cầu thành ngưỡng spec (RAM≥8GB…), người duyệt bảng ánh xạ; không làm xếp hạng |
| "Căn giống ảnh チラシ này" | ✘ | VLM đọc ảnh mờ + so tương tự = bịa nhiều; để backlog |
| Phân loại lỗi sơ bộ khi sửa PC | ◐ | `suggested` + trích KB, ghi rõ "dự đoán", technician là human-gate |
| Đọc model từ ảnh tem | ◐ | thử 1 mẫu, kết quả `candidate` rồi fuzzy-match với master |
| Excel 6 sheet → master có nguồn ô | ◐ | parser bằng code giữ cấu trúc; LLM chỉ map header |
| Rule từ văn bản có ngoại lệ | ◐ | LLM soạn nháp DSL → lint → tự sinh test biên → người duyệt; đúng ngay lần đầu chỉ khoảng 60–70% |
| Publish có version, hồ sơ cũ giữ giá cũ | ✅ | case ghim `spec_hash` + `master_version` |
| p50 < 10 giây/lượt | ◐ | prompt < 1.5k token, prefix cache, render có timeout và fallback template |

## 2. Chốt các điểm vênh

| Điểm vênh | Chốt | Lý do |
|---|---|---|
| BA 12 loại rule / Dev 5 kind / AI-Data JSON Logic | **6 kind** + **1 ngôn ngữ biểu thức** (Python con, parse bằng `ast` + whitelist). Bỏ JSON Logic | Một ngôn ngữ duy nhất cho rule, công thức, filter. LLM viết đúng cú pháp này dễ hơn JSON Logic, người đọc được như công thức Excel. 12 loại của BA đều quy về các kind ở mục 3d |
| Metamodel BA / YAML Dev | Một thứ: 12 khái niệm BA = các khối YAML. Lifecycle **cố định trong engine**, không cấu hình | Lifecycle khác nhau chưa cần cho PoC (YAGNI) |
| Trạng thái giá trị (BA 4, Dev 5) | `missing / unknown / na / candidate / known` + `src` | `candidate` gộp "trích từ file", "LLM gợi ý", "lời mơ hồ" — đều chờ người xác nhận |
| PM loại matching / khách muốn lọc | Domain 2 = **賃貸 初期費用概算** kèm **match mức lọc cứng** (filter + sort theo 1 khóa + lý do loại). Không xếp hạng ngữ nghĩa | Phí 初期費用 tính theo từng căn nên vẫn phải chọn căn. Filter dùng chung evaluator, công S |
| UX muốn sửa trực tiếp trên panel | **Có.** Sửa trên panel = event `src=ui`, đi vào lượt từ bước 4 (bỏ qua LLM), chat ghi một dòng hệ thống | Rẻ, cùng state; lại là đường thoát khi LLM trích sai |
| Batch hay 1 câu/lượt | **1 chủ đề/lượt**: batch khai báo trong YAML, tối đa 4 trường, cùng 1 item. Extract luôn nhận mọi trường đang mở | Khớp ví dụ đề bài (住所・LAN・PoE・設置) và AC7 |
| Router | BM25 trên description+examples; nếu 2 ứng viên sát điểm → LLM chọn trong enum; luôn hiện 「…として受付 [変更]」 | Nhanh, giải thích được; người dùng sửa được khi router sai |
| AI-Data "schema registry" | = fields của process + cột của master; không làm registry riêng | Tránh hai nguồn sự thật |

## 3. Thiết kế kỹ thuật cuối

### (a) Sơ đồ khối

```
            ┌──────────── AUTHORING (admin) ─────────────┐
 files ──► Detect ─► Parser/OCR ─► Document IR ─► Classify+Map ─► Draft Spec
 (xlsx,csv,         (code)        (src: sheet!ô   (LLM enum)      + staging tables
  pdf,img)                         |page+bbox)                    │ lint+test biên
                                                                  ▼
                                                    Review UI ─► Publish(hash,ver)
            └───────────────────────────────────────────────────────┬────┘
                                                                    ▼
 ┌─────────────── RUNTIME ────────────────────────────────────────────────┐
 │ Chat UI ⇄ API ⇄ Engine.turn(case,msg)                                  │
 │                   │ Router │ Extract │ Resolver │ Rules │ Pricing │    │
 │                   │ Match  │ Planner │ Render   │ Classify │          │
 │   SpecStore(YAML ver) MasterStore(SQLite ver) KnowledgeStore(LocalAI RAG)│
 │   CaseStore(state + events append-only)   LLM adapter(OpenAI-compat)   │
 │   Exporter(JSON, Excel có công thức) ─► Handoff(file + tóm tắt)        │
 └────────────────────────────────────────────────────────────────────────┘
```

### (b) Một lượt chat

| # | Bước | Ai |
|---|---|---|
| 0 | Chưa có case → Router chọn process, ghim spec_hash | Code (LLM dự phòng) |
| 1 | Dựng prompt: câu hỏi vừa hỏi, trường đang mở (nhãn, gợi ý định dạng, options), câu user | Code |
| 2 | Extract: `{intent, items:[{path∈enum, value:str, quote, certainty, item_ref}]}` | LLM (constrained) |
| 3 | Kiểm tra: quote là chuỗi con của câu user, số nằm trong quote, parse kiểu, Resolver tra master | Code |
| 4 | Ghi event → fold thành state (panel sửa cũng vào từ đây) | Code |
| 5 | Computed + pricing | Code |
| 6 | Rules → vi phạm block/confirm/warn | Code |
| 7 | Planner: giải block → confirm → hỏi trường thiếu (batch) → xin xác nhận (state_hash) | Code |
| 8 | Nếu intent=question hoặc có field classify: RAG + trích [E] | Code + LLM |
| 9 | Render `act` thành 1–3 câu 敬語; kiểm tra số; lỗi/timeout → template `ask` | LLM, fallback Code |

### (c) Dạy nghiệp vụ mới

1. Upload nhiều file → nhận dạng loại, PDF có text layer thì không OCR (code).
2. Parse thành IR: bảng, merge, công thức, ※note, tham chiếu giữa sheet; mỗi ô có `src` (code).
3. Phân loại khối thành master/price/rule/knowledge/template: heuristic trước, LLM chọn enum sau.
4. **Mẫu hồ sơ (vd 見積依頼書 mẫu) → danh sách fields/groups**: LLM đề xuất kiểu và bắt buộc. Header bảng → cột master: LLM map, code áp cho toàn bảng.
5. Câu có từ khóa (最大/必須/場合/ごと/※) → LLM soạn rule theo DSL + quote. Code kiểm: quote có thật, tên trường tồn tại, rồi **tự sinh test biên**.
6. Chuẩn hóa (¥, 全角, 和暦, あり/なし), ghi vào staging. Xung đột (cùng mã, khác giá) đưa vào hàng "Cần xem".
7. Review UI (ô gốc bên cạnh giá trị trích, thẻ rule viết lại bằng lời) → Chat thử, lưu ca test → replay → **Publish** (hash; hồ sơ cũ giữ version cũ).

### (d) Schema quy trình cuối (rút gọn)

`meta` (id, version, description, examples, handoff) · `masters` (table, key, label, alias, open) · `knowledge` (collection) · `fields` (type: string/text/int/number/money/date/bool/enum/ref/list; `required`: bool|biểu thức; `allow_unknown`; `source`: user/system/computed/classify/human; `ask`; `order`; `batch`) · `groups` (fields, identity, min/max, count_field) · `rules` · `pricing` (sections → lines {item, qty, unit_price?=lookup}) · `match` (master, filters[], sort, limit, explain) · `outputs` (sheet/field/group/pricing, json).

**6 kind rule:**
- `require`: bắt buộc có điều kiện (R002, R003, BA "bắt buộc theo điều kiện").
- `constraint`: miền trị, chéo trường, tổng hợp nhóm, tương thích, ngày tháng (R001, count = site_count); có `severity` block/warn.
- `confirm`: người dùng phải xác nhận đã biết (LAN なし, mất dữ liệu).
- `advise`: chỉ hiển thị (水濡れ).
- `gate`: điều kiện để chuyển Ready (R006, có sẵn trong engine).
- `charge`: dòng phí trong pricing (R004/R005, 仲介手数料, 敷金 n ヶ月).

Hàm whitelist: `len, sum, min, max, any, all, round, today, days_between, lookup(table,key,col), tier(table,value)`. Giá bậc thang dùng `tier`.
- Chuẩn hóa/đồng nghĩa → cột `alias` của master + Resolver, không phải rule.
- Phân loại theo knowledge → field `source: classify`.
- Human-gate → field `source: human`.

### (e) Khả năng chung × domain

| Khả năng | 顔認証 | 勤怠 | 賃貸 | 売買 | PC bán | PC sửa |
|---|---|---|---|---|---|---|
| collect (fields/groups) | 拠点 lặp | 拠点, tính năng | người ở | tiêu chí | nhu cầu | thiết bị, triệu chứng |
| lookup/resolve | プラン, 商品 | Price | Property | Property | Inventory | Maker |
| match (filter) | – | – | ✔ | ✔ | ✔ (+ánh xạ spec) | – |
| validate (rules) | R001–R006 | license tối thiểu | ペット, 管理費込? | ngân sách | ngân sách | 保証↔購入日 |
| calculate | 初期/月額 | license×người, tier | 初期費用 | (phí MG sau) | giá+ship | – |
| classify-by-knowledge | – | GAP | – | – | Zoom→spec | lỗi sơ bộ |
| output | 2 sheet + 概算 | Req + GAP + 概算 | 初期費用概算書 | Matching list | báo giá | phiếu tiếp nhận |
| handoff | 営業支援C | Dev/営業支援 | 審査 | người phụ trách | quầy | technician |

PoC làm thật: 顔認証, 賃貸 (domain 2), sửa PC (domain 3, không có pricing). Ba domain còn lại chỉ viết YAML trên giấy để chứng minh schema phủ được.

## 4. Kỹ thuật để chạy tốt nhất

- **Constrained decoding:** vLLM `response_format: json_schema` (xgrammar), llama.cpp GBNF, Ollama `format`. Server không hỗ trợ thì dùng JSON mode + Pydantic.
- **Schema động mỗi lượt:** enum path, enum options, `maxItems` ≤ 8. Value luôn là chuỗi, code parse.
- **Prompt nhỏ, ổn định:** phần tĩnh (vai trò, luật) đặt đầu để **prefix cache** của vLLM tái dùng; phần động < 800 token; temperature 0; gpt-oss reasoning=low.
- **Kiểm trích dẫn:** quote phải là chuỗi con (sau NFKC); RAG bắt [E#] nằm trong tập evidence đã đưa vào, sai thì bỏ câu đó.
- **Chống bịa số (2 lớp):**
  - Extract: mọi số trong value phải xuất hiện trong quote (chuẩn hóa 三→3, 2万→20000).
  - Render: mọi con số trong câu trả lời phải có trong payload `act`, có số lạ thì dùng template.
  - Giá chỉ hiện ở panel, do code tính.
- **Fallback:** retry 1 lần kèm lỗi ngắn → regex số/ngày + quét alias master → hỏi lại dạng lựa chọn. Render timeout 4 giây → template.
- **Khớp master mờ:** NFKC → jaconv (kana) → bỏ hậu tố (株式会社/支社) → khớp key/alias → rapidfuzz.
  - ≥ 90: nhận và nói rõ "PLAN-A として登録".
  - 70–90: hỏi chọn top 3.
  - Thấp hơn: master mở thì giữ chuỗi gốc kèm cờ; master đóng thì báo lỗi.
  - Master lớn: code lọc top-5, LLM chọn trong enum.
- **Cache:** record/replay theo `hash(model+prompt+schema)` cho test; cache Resolver; spec biên dịch sẵn khi publish.
- **Đo:** log từng bước (ms, token vào/ra, retry, fallback) theo `turn_id`. Báo cáo p50/p95 và tỉ lệ fallback. Benchmark ngày 1: 20 câu × 2 model, mỗi câu chạy một lần.

## 5. Ước lượng công

| Khối | Công | Ghi chú |
|---|---|---|
| Loader + lint YAML, evaluator biểu thức | M | ~150 dòng evaluator + logic 3 trị |
| State/events, lifecycle, state_hash | S | |
| Rules + Planner (batch, nhóm lặp) | M | phần khó nhất của engine |
| Pricing + export Excel có công thức | M | |
| Match (filter + giải thích lý do loại) | S | dùng lại evaluator |
| Resolver master mờ | S | |
| LLM adapter (extract/render/classify, fallback, kiểm số) | M | phụ thuộc kết quả benchmark |
| Router | S | |
| RAG trích dẫn (dùng LocalAI) | S | chỉ nối API |
| Chat UI + panel (sửa trực tiếp, nguồn ⓘ) | M | |
| Parser Excel phức tạp → IR + provenance | L | merge, header nhiều tầng, nhiều bảng/sheet |
| Classify/map + soạn nháp spec & rule + test biên | L | rủi ro chất lượng cao nhất |
| Review UI + publish/version | M | lưới đơn giản + highlight ô |
| OCR PDF scan / ảnh tem (1 mẫu) | M | chỉ thử, báo cáo trung thực |
| Fake data + gold + test kịch bản | M | |

Đường găng: schema (ngày 1) → evaluator/rules (ngày 2) → turn loop (ngày 3). Hai khối L thuộc nhánh Input chạy song song, có mốc cắt: nếu soạn nháp rule chưa ổn thì admin viết rule bằng lời qua thẻ rule, vẫn đi qua cùng lint + test biên.
