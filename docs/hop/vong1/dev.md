# Vòng 1 — Senior Dev / Kiến trúc Agent Engine

Nguyên tắc: **code quyết định; LLM chỉ trích giá trị từ câu user, diễn đạt câu trả lời, phân loại theo knowledge.** Bắt buộc, rule, giá, tra master, hỏi gì tiếp đều do code chạy trên định nghĩa quy trình.

## 1. Kiến trúc và luồng một lượt chat

Các khối: `ProcessDef` (YAML có version, publish ghim hash) · `MasterStore` (bảng SQLite) · `KnowledgeStore` (RAG có sẵn của Local AI) · `CaseStore` (state + event log) · `Engine` (vòng lặp bên dưới) · `LLM adapter` (API OpenAI-compatible) · `Exporter` (JSON/Excel).

Một lượt (user nói → agent trả lời):

| # | Bước | Ai làm |
|---|------|--------|
| 0 | Chưa có hồ sơ → chọn quy trình: BM25 trên `description/examples`; nếu 2 ứng viên sát nhau → LLM chọn trong `enum` id | code, LLM dự phòng |
| 1 | Dựng prompt nhỏ: câu hỏi vừa hỏi, các trường đang chờ + trường của nhóm đang mở, hôm nay, câu user | code |
| 2 | **Extract**: trả JSON theo schema sinh động (path chỉ được nằm trong enum), kèm `quote` nguyên văn và `intent` (provide/correct/question/confirm/cancel/other) | LLM (guided) |
| 3 | Kiểm tra: quote có thật trong câu user; parse kiểu (int/date/bool/enum); tra master qua Resolver | code |
| 4 | Ghi vào state, sinh event (cũ → mới, nguồn, lượt) | code |
| 5 | Tính trường dẫn xuất + bảng giá theo công thức | code |
| 6 | Chạy rule → danh sách vi phạm (block / confirm / warn) | code |
| 7 | **Planner** chọn hành động: giải vi phạm → hỏi trường thiếu → xin xác nhận → export | code |
| 8 | Nếu `intent=question` hoặc trường có `classify` → truy knowledge, bắt trích [E1] | code + LLM |
| 9 | **Render**: biến "act" có cấu trúc (đã ghi gì, vi phạm, câu hỏi, lựa chọn) thành 1–3 câu tự nhiên; lỗi thì dùng template `ask` trong YAML | LLM, fallback template |

Xác nhận: tóm tắt + `state_hash`; "OK" chỉ hợp lệ nếu hash chưa đổi. Trạng thái: `draft → ready` (đủ bắt buộc, hết block) `→ confirmed → handed_off`. Draft luôn lưu/export được, nhãn "未確定".

## 2. Định nghĩa quy trình (một schema cho mọi nghiệp vụ)

Khối chính: `meta` (id, version, mô tả, ví dụ câu) · `masters` (tham chiếu bảng) · `fields` (trường đơn) · `groups` (nhóm lặp, mỗi nhóm có `fields` riêng) · `rules` · `pricing` (tuỳ chọn) · `outputs`. Mỗi trường có: `type` (string/text/int/number/date/bool/enum/ref), `required` (true/false hoặc biểu thức), `allow_unknown`, `source` (user/system/computed/classify), `ask` (gợi ý câu hỏi, cũng là fallback), `order`, `batch` (các trường cùng batch được hỏi chung). Mẫu đầy đủ ở Phụ lục A (顔認証) và B (修理受付) — **cùng schema, không có khối nào riêng cho sales**.

R001 không ghi cứng "2" mà đọc `max_devices_per_site` từ plan master → đổi master là đổi hành vi.

## 3. Biểu diễn rule

| Cách | Ưu | Nhược |
|---|---|---|
| JsonLogic | an toàn, có lib | khó đọc, LLM viết hay sai ngoặc, người nghiệp vụ không sửa được |
| CEL (cel-python) | chuẩn, có kiểu | lib Python còn non, thêm một ngôn ngữ để học |
| Tự viết DSL | kiểm soát hoàn toàn | tốn thời gian parser, 2 ngày không đủ |
| Chỉ vài "loại rule" cố định | UI dễ, LLM dễ điền | thiếu: rule chéo trường, đếm trong nhóm |
| **Biểu thức Python con, parse bằng `ast` + whitelist** | đọc như công thức Excel, LLM viết đúng cao, ~150 dòng code, kiểm tra được lúc publish | phải tự giới hạn cẩn thận |

**Chọn: lai.** Rule có `kind` cố định (`constraint`, `require`, `confirm`, `advise`, `gate`) để UI và Planner biết xử lý; điều kiện/công thức viết bằng **biểu thức Python con**: chỉ cho phép so sánh, and/or/not, số học, `in`, truy cập thuộc tính, generator có `if`, và hàm whitelist (`len, sum, any, all, min, max, today, days_between, lookup`). Không có `import`, `__`, gọi method, lambda. Lúc publish: parse mọi biểu thức, kiểm tra mọi tên trỏ đúng trường/bảng → lỗi báo theo dòng, không cho publish. Giá trị `unknown` trong biểu thức → kết quả `unknown` (logic 3 trị), rule ở trạng thái "chưa đánh giá được" chứ không pass.

## 4. Trạng thái hồ sơ

Mỗi ô giá trị là một cell, không phải chuỗi trần:

```json
{"v": 3, "st": "known", "src": "user", "quote": "東京本社に3台", "turn": 2, "ref": null}
```

- `st`: `missing` (chưa hỏi/chưa có) · `unknown` (user nói "chưa biết") · `na` (không áp dụng do điều kiện) · `known` · `suggested` (LLM phân loại, chờ người duyệt).
- `src`: `user` · `master` (kèm `ref`: bảng, khoá, phiên bản master) · `computed` (kèm công thức) · `system` · `default` · `document` (từ file upload, kèm vị trí sheet/ô).
- Nhóm lặp: `sites: {items: [{_id: "s1", name: cell, devices: cell, ...}]}` — `_id` ổn định, user nhắc "大阪" thì code khớp theo trường `identity`.
- Lịch sử: bảng `events` append-only `(case_id, seq, turn, path, old, new, src, quote, actor)`; state = fold của events → hoàn tác, diff, audit miễn phí. Việc user chấp nhận một rule `confirm` cũng là event.
- `unknown` cho phép lưu Draft, chặn `ready` trừ khi trường `allow_unknown: true`.

## 5. Chọn câu hỏi tiếp theo

**Code chọn, LLM chỉ diễn đạt.** Planner theo thứ tự cố định:
1. Vi phạm `block` (vd R001) → hỏi lại đúng ô vi phạm, đưa lựa chọn (giảm còn 2 / tách thêm 拠点 / đổi plan nếu master có plan khác).
2. Rule `confirm` chưa được xác nhận.
3. Trường bắt buộc còn `missing`, xét `required` có điều kiện, theo `order`; với nhóm: hoàn tất **từng item một**, theo `batch` của nhóm.
4. Đủ → tóm tắt + xin xác nhận.

**Gộp câu hỏi: có**, nhưng do YAML khai báo (`batch`), tối đa ~4 trường, cùng một item — đúng như ví dụ đề bài (住所・LAN・PoE・設置 hỏi chung). Extract luôn nhận *mọi* trường hợp lệ, nên user trả lời dư/lệch thứ tự vẫn được ghi. Trả lời thiếu một phần → giữ phần đã có, chỉ hỏi lại phần thiếu.

## 6. Cho LLM local chạy ổn định

- **Grammar-constrained decoding**: vLLM `response_format: json_schema` (backend xgrammar/guidance), llama.cpp `json_schema`→GBNF, Ollama `format`. Schema **sinh mỗi lượt**: `path` là `enum` các trường đang mở, `intent` là enum, `maxItems` nhỏ → model không thể bịa trường.
- **Value luôn là chuỗi**, prompt ghi gợi ý định dạng (`YYYY-MM-DD`, số nguyên, あり/なし); code parse. Model chỉ phải hiểu, không phải đúng kiểu.
- **Prompt nhỏ** (<1.5k token): chỉ trường liên quan + nhãn + options, không nhét YAML/master. temperature 0; gpt-oss reasoning effort thấp.
- **Kiểm lại bằng code**: quote phải là chuỗi con của câu user (sau NFKC), giá trị parse được, enum hợp lệ. Sai → retry 1 lần kèm thông báo lỗi ngắn → vẫn sai thì **fallback rule-based** (regex số/ngày, quét alias master trong câu) → không được gì thì hỏi lại câu cũ dạng lựa chọn. Server không hỗ trợ guided → JSON mode + Pydantic + retry.
- **Tra master (Resolver, code thuần)**: NFKC + bỏ khoảng trắng + chuẩn hoá kana (jaconv) + bỏ hậu tố (株式会社/㈱/支社…) → so khoá → cột `alias` → rapidfuzz. Một ứng viên ≥ ngưỡng: nhận, `src=master`, nói rõ "Aプラン(PLAN-A)として登録しました". Nhiều ứng viên: hỏi chọn (top 3). Không có: master `open: true` (khách hàng mới) thì giữ chuỗi gốc + cờ "chưa có trong master"; master đóng (sản phẩm) thì vi phạm. Master lớn: code lấy top-5 trước, LLM chỉ chọn trong enum top-5.

## 7. Stack

- **Python 3.11 + FastAPI + Pydantic v2** (schema động, validate); nhóm Input (parser Excel/PDF) cũng Python → chung repo.
- **SQLite**: master là bảng thật (import CSV/Excel all-or-nothing), `cases`, `events`. Không cần Postgres cho PoC.
- `openai` client trỏ endpoint local; `rapidfuzz`, `jaconv`; `openpyxl` để export Excel **có công thức** (`=B2*C2`, đơn giá tham chiếu sheet master).
- **UI**: một trang HTML + JS thuần: khung chat bên trái, panel hồ sơ bên phải (giá trị, nguồn, vi phạm, checklist export) — panel này là thứ chứng minh "code đang kiểm tra" khi demo.
- **Không dùng LangGraph.** Luồng là một hàm `turn(case, msg)` tuyến tính; checkpoint đã có qua event log. Framework thêm khái niệm, khó debug với model local, và không giải phần khó (schema, rule, resolver).

Ước lượng 2 ngày: Ngày 1 — loader + lint YAML, evaluator biểu thức, state/events, rules, planner, pricing, test không LLM. Ngày 2 — adapter LLM (extract/render/classify), resolver, API + UI, export Excel, record/replay.

## 8. Test tự động ít gọi LLM

1. **Test engine không LLM** (phần lớn test): kịch bản YAML mỗi lượt cho sẵn "kết quả extract" giả → assert câu hỏi được chọn, vi phạm, giá. Ví dụ: 東京 3台 → có R001 block; sửa 2台 → hết; tổng 初期費用 = 285,000.
2. **Lint quy trình**: mọi biểu thức parse được, mọi tên tồn tại, không vòng lặp computed, mỗi trường bắt buộc có đường để hỏi.
3. **Test "đổi dữ liệu không đổi code"**: đổi `max_devices_per_site` = 3, thêm một trường bắt buộc, đổi đơn giá → chạy lại kịch bản, kỳ vọng thay đổi tương ứng. Đây là bằng chứng cốt lõi đề bài muốn.
4. **Record/replay LLM**: cache theo `hash(model + prompt + schema)`; chạy thật **một lần**, sau đó replay. Prompt đổi → cache miss → biết test nào cần chạy lại.
5. **Test extract đơn câu**: một bộ nhỏ câu → JSON kỳ vọng, chạy mỗi câu một lần khi đổi model/prompt.
6. Adapter giả trả JSON hỏng/timeout → kiểm tra fallback.

---

## Phụ lục A — 顔認証 見積依頼

```yaml
meta:
  id: face_auth_quote
  version: 3
  title: 顔認証システム 見積依頼
  description: 顔認証システム導入の見積依頼書と概算見積を作成する
  examples: ["顔認証システムをAプランで2拠点に導入したい"]
  handoff: 営業支援センター

masters:
  customers: {table: customer_master, key: id,   label: name, alias: alias, open: true}
  plans:     {table: plan_master,     key: code, label: name, alias: alias}   # cột max_devices_per_site, price_item
  products:  {table: product_master,  key: code, label: name, alias: alias}   # đơn giá, đơn vị, 種別

fields:
  - {key: case_no,      label: 案件番号,   type: string, source: system, value: "seq('EST-{yyyy}-', 3)"}
  - {key: customer,     label: 顧客名,     type: ref, master: customers, required: true, order: 10}
  - {key: sales_rep,    label: 営業担当者, type: string, required: true, default: "user.name", order: 11}
  - {key: request_date, label: 依頼日,     type: date, source: system, value: "today()"}
  - {key: quote_due,    label: 見積希望日, type: date, required: true, order: 40, batch: dates}
  - {key: install_date, label: 導入希望日, type: date, required: true, order: 41, batch: dates}
  - {key: category,     label: 商品カテゴリ, type: enum, options: [顔認証システム], default: 顔認証システム}
  - {key: plan,         label: 希望プラン, type: ref, master: plans, required: true, order: 20}
  - {key: site_count,   label: 導入拠点数, type: int, required: true, min: 1, order: 21}
  - {key: install_any,  label: 設置作業,   type: bool, source: computed, value: "any(s.install for s in sites)"}
  - {key: notes,        label: 特記事項,   type: text, required: false}

groups:
  - key: sites
    label: 拠点
    alias: site                      # tên dùng trong biểu thức theo item
    identity: name
    count_field: site_count
    order: 30
    fields:
      - {key: name,      label: 拠点名,   type: string, required: true}
      - {key: devices,   label: 端末台数, type: int, required: true, min: 1, batch: b1,
         ask: "{name}に設置する顔認証端末の台数"}
      - {key: address,   label: 住所,     type: string, required: true, batch: b2}
      - {key: lan,       label: LAN,      type: bool, required: true, batch: b2}
      - {key: poe,       label: PoE,      type: bool, required: true, allow_unknown: false, batch: b2}
      - {key: install,   label: 設置,     type: bool, required: true, batch: b2}
      - {key: power_alt, label: 代替電源方式, type: text, required: "site.poe == false"}
      - {key: plan,      label: プラン,   type: ref, master: plans, source: computed, value: "case.plan"}

rules:
  - id: R001
    kind: constraint
    scope: sites
    check: "site.devices <= lookup('plans', case.plan, 'max_devices_per_site')"
    severity: block
    target: site.devices
    message: "{plan.name}は1拠点あたり最大{plan.max_devices_per_site}台です（{site.name}: {site.devices}台）"
    resolve_hint: [減らす, 拠点を分ける, プラン変更]
  - id: R002
    kind: require
    scope: sites
    fields: [site.lan]
    message: "LAN接続可否の確認が必須です"
  - id: R002b
    kind: confirm
    scope: sites
    when: "site.lan == false"
    message: "{site.name}はLANなしです。ネットワーク工事の別途手配が必要なことを確認しましたか"
  - id: R003
    kind: require
    scope: sites
    when: "site.poe == false"
    fields: [site.power_alt]
    message: "PoE非対応のため代替の電源方式を確認してください"
  - id: R_count
    kind: constraint
    check: "len(sites) == case.site_count"
    severity: block
    message: "導入拠点数({site_count})と拠点情報の件数({len(sites)})が一致しません"
  - id: R_dates
    kind: constraint
    check: "case.install_date > case.quote_due"
    severity: warn
    message: "導入希望日が見積希望日より前です"
  - id: R006
    kind: gate                       # engine: mọi required known + không còn block + confirm đã duyệt
    message: "必須情報が揃うまで依頼確定できません"

pricing:
  currency: JPY
  price_master: products            # đơn giá luôn đọc từ master, YAML không chứa số tiền
  note: "税抜・参考価格。配線工事、送料、追加機器等は含まない。"
  sections:
    - key: initial
      label: 初期費用
      lines:
        - {item: FACE-001,    qty: "sum(s.devices for s in sites)"}
        - {item: SETUP-001,   qty: "len(sites)",                                 rule: R004}
        - {item: INSTALL-001, qty: "sum(s.devices for s in sites if s.install)", rule: R005}
    - key: monthly
      label: 月額費用
      lines:
        - {item: "lookup('plans', case.plan, 'price_item')", qty: "len(sites)"}

outputs:
  - {sheet: 見積依頼書, fields: [case_no, customer, sales_rep, request_date, quote_due, install_date,
                                  category, plan, site_count, install_any, notes, status]}
  - {sheet: 拠点別構成, group: sites, columns: [name, address, plan, devices, lan, poe, install]}
  - {sheet: 概算見積内訳, pricing: true, formulas: true}
```

## Phụ lục B — 修理受付 (rút gọn, cùng schema)

```yaml
meta:
  id: pc_repair_intake
  version: 1
  title: PC修理受付
  description: ノートPC・デスクトップの修理依頼を受け付け、症状を整理して技術者へ引き継ぐ
  examples: ["ノートパソコンの電源が入らなくなりました", "画面が映らない"]
  handoff: 技術担当

masters:
  makers: {table: maker_master, key: code, label: name, alias: alias, open: true}

knowledge:
  collection: pc_repair_kb          # RAG có sẵn; dùng cho classify + trả lời câu hỏi

fields:
  - {key: customer_name, label: お客様名, type: string, required: true, order: 90, batch: contact}
  - {key: contact,       label: 連絡先,   type: string, required: true, order: 91, batch: contact}
  - {key: maker,         label: メーカー, type: ref, master: makers, required: true, order: 10, batch: device}
  - {key: model,         label: 型番,     type: string, required: true, allow_unknown: true, order: 11, batch: device}
  - {key: symptom,       label: 症状,     type: text, required: true, order: 1}
  - {key: power_led,     label: 電源ランプ, type: enum, options: [点灯, 点滅, 消灯, 不明],
     required: "'電源' in case.symptom_tags", order: 20, batch: power}
  - {key: fan_sound,     label: ファン音, type: enum, options: [する, しない, 不明],
     required: "'電源' in case.symptom_tags", order: 21, batch: power}
  - {key: other_charger, label: 別の充電器で試したか, type: bool, required: "'電源' in case.symptom_tags",
     allow_unknown: true, order: 22, batch: power}
  - {key: damage,        label: 落下・水濡れ, type: enum, options: [なし, 落下, 水濡れ, 不明], required: true, order: 30}
  - {key: warranty,      label: 保証,     type: enum, options: [保証内, 保証外, 不明], required: true, order: 40}
  - {key: purchase_date, label: 購入日,   type: date, required: "case.warranty == '保証内'", order: 41}
  - {key: data_keep,     label: データ保全の要否, type: bool, required: true, order: 50}
  - {key: symptom_tags,  label: 症状タグ, type: list, source: classify, options: [電源, 画面, 起動, 異音, その他],
     from: [symptom]}               # LLM chọn trong enum, có trích dẫn KB
  - {key: fault_class,   label: 一次切り分け, type: enum, source: classify,
     options: [電源系, バッテリー, マザーボード, 液晶, ストレージ, 不明],
     from: [symptom, power_led, fan_sound, other_charger, damage], status_on_set: suggested}

rules:
  - id: P001
    kind: advise
    when: "case.damage == '水濡れ'"
    message: "水濡れの場合は電源を入れず、充電器を外したまま持ち込むよう案内してください"
  - id: P002
    kind: confirm
    when: "case.data_keep == true"
    message: "修理過程でデータが消える可能性がある旨、お客様の了承を得ましたか"
  - id: P003
    kind: gate
    message: "必須情報が揃うまで受付確定できません"

outputs:
  - {sheet: 修理受付票, fields: all}
  - {json: true}                     # chuyển technician; fault_class giữ st=suggested + trích dẫn
```
