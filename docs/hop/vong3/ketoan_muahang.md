# Vòng 3 — Stress-test mô hình 4 lớp: 経理 & 購買

Vai: chuyên gia 経理/購買 doanh nghiệp Nhật + kiến trúc sư kiểm thử. Ký hiệu: ✅ config hiện có đủ · ➕ cần capability/connector/hàm mới (generic) · ✋ không nên tự động hóa.
Quy ước YAML: giữ schema vòng 2 (`fields/groups/rules/outputs`, 6 rule kind), thêm phần đề xuất có chú thích `# ➕`. Ngày tham chiếu: 2026-10-28 (đã sang giai đoạn 経過措置 50%, 2026/10–2029/9).

---

## 1. 経費精算 (có 領収書 chụp ảnh)

**Thực tế.** Người nộp → 上長 duyệt → 経理 kiểm → 支払 (gộp kỳ lương/tháng). Vào: ảnh 領収書/レシート, mục đích, người tham dự (交際費). Ra: phiếu 精算 + 仕訳 (科目, 税区分 10%/8%軽減/対象外). Hay sai: nhập tay lệch ảnh, chọn sai 科目/税区分, 登録番号 thiếu/sai → chỉ khấu trừ 50%, 二重申請, 会議費 vs 交際費 (ngưỡng 1万円/人), quá hạn nộp.

```yaml
meta: {id: keihi_seisan, handoff: 経理課}
stages:
  - {id: draft,   actor: requester}
  - {id: approve, actor: approval_route}            # ➕ chuỗi duyệt
  - {id: check,   actor: "role:経理"}
documents:                                          # ➕ tài liệu là nguồn giá trị
  receipt: {kinds: [image, pdf], schema: invoice_jp_v1, per_item: true}
masters: [kamoku(alias), invoice_registry(as_of)]   # registry ➕ connector nta_invoice
groups:
  items:
    identity: [date, payee, amount]
    fields:
      date:   {type: date,   from: doc.receipt.date}
      payee:  {type: string, from: doc.receipt.issuer}
      reg_no: {type: string, from: doc.receipt.reg_no, allow_unknown: true}
      lines:  {type: list,   from: doc.receipt.tax_breakdown}   # [{rate, amount_incl, tax}]
      amount: {type: money,  computed: "sum(l.amount_incl for l in lines)"}
      kamoku: {type: enum, source: classify, master: kamoku}
      attendees: {type: int, required: "kamoku in ['交際費','会議費']"}
rules:
  - {kind: constraint, id: E1, expr: "days_between(item.date, today()) <= policy.submit_days", severity: warn}
  - {kind: require, id: E2, when: "item.amount >= 30000 or not item.public_transport", expr: "item.doc is not None"}
  - {kind: constraint, id: E3, expr: "item.reg_no is None or lookup('invoice_registry', item.reg_no, 'valid', as_of=item.date)", severity: warn}  # ➕ as_of
  - {kind: constraint, id: E4, expr: "all(l.tax == tax_of(l.amount_incl, l.rate, basis='incl', rounding='floor') for l in item.lines)", severity: warn}  # ➕ tax_of
  - {kind: advise, id: E5, when: "item.kamoku=='会議費' and item.amount/item.attendees > 10000", msg: "Vượt 1万円/人 → 交際費"}
  - {kind: constraint, id: E6, expr: "not exists_case(payee=item.payee, date=item.date, amount=item.amount)", severity: block}  # ➕ history
approval_route: "tier('keihi_authority', total)"   # ➕
outputs: [seisan_sheet, journal_csv]               # journal_csv ➕ output kind
```

**Đánh dấu.** fields/groups/require/advise ✅ · đọc ảnh → giá trị (`from: doc.*`) ➕ · tra 登録番号 theo ngày ➕ (connector `nta_invoice`, PoC dùng snapshot CSV 全件データ của 国税庁) · `tax_of` + làm tròn ➕ · trùng lặp qua lịch sử ➕ · phán đoán 私的利用 / tính hợp lý của 交際費 ✋.

> U: (gửi ảnh) vé xe buýt sân bay + ăn tối với khách hôm qua
> A: Đọc được 2 dòng: バス ¥3,450 (10%, không 登録番号), 飲食 ¥28,600 (10%, 登録番号 T1234…, hợp lệ). Bữa tối có mấy người tham dự, tên công ty khách?
> U: 3 người, bên ABC商事
> A: ¥9,533/người ≤1万円 → đề xuất 会議費. Xe buýt là 公共交通機関 <3万円 → miễn 適格請求書, chỉ ghi sổ (taxi thì không được miễn). Tổng ¥32,050, người duyệt: 課長. Gửi?

## 2. 請求書チェック (đối chiếu 発注書・納品書/検収)

**Thực tế.** 経理 nhận 請求書 (PDF/giấy) → đối chiếu 3 chiều với 発注 và 検収 → lệch thì hỏi người phụ trách mua → OK mới sang 支払. Hay sai: giao từng phần (1 PO ↔ nhiều 請求書), đơn giá đổi, tính thuế từng dòng thay vì theo từng thuế suất, 振込先 đổi (lừa đảo), 請求書 trùng.

```yaml
meta: {id: seikyu_check, handoff: 経理課}
stages:
  - {id: intake,  actor: "role:経理"}
  - {id: resolve, actor: po.owner, when: "reconcile.diffs"}
  - {id: done,    actor: "role:経理"}
documents: {invoice: {schema: invoice_jp_v1, required: true}}
connectors:                                         # ➕ SQL khai báo schema
  po_lines: {kind: sql, query: po_lines_by_no, params: [po_no]}
  gr_lines: {kind: sql, query: receipt_lines_by_po, params: [po_no]}
fields:
  vendor:    {type: ref, master: vendors, from: doc.invoice.issuer, resolve_by: [reg_no, alias]}
  po_no:     {type: string, from: doc.invoice.po_ref, allow_unknown: true}
  inv_lines: {type: list, from: doc.invoice.lines}
reconcile:                                          # ➕ capability mới (≠ match)
  left: inv_lines
  right: [po_lines, gr_lines]
  key: [item_code, alias(description)]
  compare: {qty: "<= remaining", unit_price: exact, amount: {tol_abs: 1}}
rules:
  - {kind: constraint, id: I1, expr: "doc.invoice.reg_no == vendor.reg_no", severity: block}
  - {kind: constraint, id: I2, expr: "doc.invoice.bank == vendor.bank", severity: block, msg: "振込先 khác master → xác minh bằng điện thoại"}
  - {kind: constraint, id: I3, expr: "tax_by_rate(inv_lines, rounding=vendor.rounding) == doc.invoice.tax_by_rate", severity: warn}
  - {kind: constraint, id: I4, expr: "not exists_case(vendor=vendor.id, invoice_no=doc.invoice.number)", severity: block}
outputs: [diff_report, {spawn: shiharai_irai}]      # ➕ case sinh case
```

**Đánh dấu.** rule chéo trường ✅ · connector PO/検収 ➕ · `reconcile` nhiều-nhiều có dung sai ➕ · `tax_by_rate` (1 lần làm tròn/thuế suất/hóa đơn — quy định インボイス) ➕ · xử lý 振込先 khác, quyết định trả khi lệch ✋.

> U: (upload 請求書 của 山田工業)
> A: PO-2026-0412: 3/4 dòng khớp. Dòng "ボルト M8" hóa đơn 1,200 cái, 検収 mới 1,000. Thuế 10% khớp khi làm tròn theo thuế suất. Gửi câu hỏi cho 佐藤 (người đặt hàng)?
> U: Có
> A: Đã chuyển, trạng thái 差異確認中. Phần khớp có thể tạo 支払依頼 trước — tạo không?

## 3. 購買依頼 (ngưỡng duyệt, 相見積 3社)

**Thực tế.** Người cần → 部門長 → (vượt mức: 本部長/役員 theo 職務権限規程) → 購買部 đặt hàng. Vào: 品目, số lượng, đơn giá, 見積書, ngân sách. Hay sai: chia nhỏ để né ngưỡng (分割発注), thiếu 相見積 không ghi lý do 随意契約, nhầm 資産/費用 (10万/20万/30万), vượt ngân sách.

```yaml
meta: {id: kobai_irai, handoff: 購買部}
stages:
  - {id: draft,   actor: requester}
  - {id: approve, actor: approval_route}
  - {id: order,   actor: "role:購買"}
masters: [items(alias), authority(tier), asset_threshold(tier), policy]
connectors: {budget: {kind: sql, query: budget_remaining, params: [dept, kamoku]}}   # ➕
fields:
  dept:   {source: user_context}
  total:  {type: money, computed: "sum(i.qty * i.unit_price for i in items)"}
  quotes: {type: list, from: "doc.quote[*].total", required: "total >= policy.aimitsu_min"}
  sole_reason: {type: text, required: "total >= policy.aimitsu_min and len(quotes) < 3"}
groups: {items: {identity: [name], fields: {name: {type: ref, master: items}, qty: {type: int}, unit_price: {type: money}}}}
rules:
  - {kind: require, id: P1, when: "total >= policy.aimitsu_min", expr: "len(quotes) >= 3 or sole_reason"}
  - {kind: constraint, id: P2, expr: "total <= budget.remaining", severity: warn}
  - {kind: advise, id: P3, expr: "tier('asset_threshold', max(i.unit_price for i in items))", msg: "Phân loại: {value}"}
  - {kind: advise, id: P4, when: "sum_cases(vendor=vendor, dept=dept, days=30) + total >= policy.aimitsu_min", msg: "Nghi 分割発注"}  # ➕ history
approval_route: "tier('authority', total)"
outputs: [kobai_sheet, quote_compare]
```

**Đánh dấu.** gần như toàn ✅ (cùng hình dạng với 見積依頼) · `approval_route` ➕ · ngân sách sống ➕ · cộng dồn lịch sử ➕ · chọn nhà cung cấp, chấp nhận lý do 随意契約 ✋.

> U: Mua 12 màn hình 27 inch cho phòng thiết kế, khoảng 45,000/cái
> A: Tổng ¥540,000 ≥ ¥500,000 → cần 相見積 3社 hoặc lý do 随意契約. Đã có 見積書 nào chưa?
> U: Có 2 cái (upload). Bên thứ 3 là đại lý độc quyền nên không có
> A: Đọc được: A社 ¥540,000, B社 ¥561,000. Ghi lý do "代理店限定" vào 随意契約? Đơn giá <10万 → 費用. Duyệt: 部長.

## 4. 出張申請・精算

**Thực tế.** 事前申請 (mục đích, nơi, ngày, phương tiện, 仮払) → 上長 → đi → 精算 (vé, khách sạn, 日当) → 経理. 日当/hạn mức khách sạn/ghế グリーン theo 役職 × vùng × khoảng cách (旅費規程). Hay sai: quên 事前申請, khách sạn vượt trần, tính 日当 sai ngày, không trừ 仮払金, 日当 bị gán thuế (đúng là 不課税).

```yaml
meta: {id: shucchou, handoff: 経理課}
stages:
  - {id: pre,     actor: requester}
  - {id: pre_ok,  actor: user.manager}
  - {id: trip,    actor: none, until: "today() > return_date"}   # ➕ chờ theo thời gian
  - {id: settle,  actor: requester}
  - {id: check,   actor: "role:経理"}
masters: [ryohi_kitei(grade×zone), area(alias)]
connectors: {route: {kind: api, op: "fare(from,to,date)"}}         # ➕ 経路検索
fields:
  grade:  {source: user_context}
  dest:   {type: ref, master: area}
  depart: {type: date}
  return_date: {type: date}
  seat:   {type: enum, values: [普通, グリーン]}
  hotel_actual: {type: money, from: doc.hotel_receipt.total, stage: settle}
  advance: {type: money, default: 0}
calc:
  nittou: "lookup('ryohi_kitei', grade, 'nittou') * (days_between(depart, return_date) + 1) if route.km >= 100 else 0"
  settle_amount: "fare_actual + hotel_actual + nittou - advance"
rules:
  - {kind: gate, id: T1, expr: "stage_done('pre_ok', before=depart)"}            # ➕ điều kiện theo stage
  - {kind: constraint, id: T2, expr: "seat=='普通' or lookup('ryohi_kitei', grade, 'green_ok')", severity: block}
  - {kind: constraint, id: T3, expr: "hotel_actual / nights <= lookup('ryohi_kitei', (grade, dest.zone), 'hotel_cap')", severity: warn}
outputs: [shucchou_meisai, journal_csv]
```

**Đánh dấu.** tra 旅費規程 bằng `lookup` khóa ghép ✅ · 1 case 2 pha (申請 → 精算) ➕ stage có điều kiện thời gian · giá vé sống ➕ (PoC: bảng tĩnh) · ngoại lệ (trễ chuyến do bão, đổi lịch) ✋.

> U: Tuần sau đi Osaka 2 ngày 1 đêm gặp khách
> A: 新幹線 普通車 ¥14,720×2, khách sạn trần ¥11,000 (主任, 大都市), 日当 ¥2,000×2. Dự toán ¥44,440. Cần 仮払 không?
> U: Không. Muốn đi グリーン
> A: 主任 không được グリーン (旅費規程 第8条) — chênh lệch tự trả. Giữ 普通車 và gửi 課長?

## 5. 支払依頼

**Thực tế.** Trả tiền không qua PO (会費, phí luật sư, 前払, hoàn 立替) → duyệt → 出納 đưa vào đợt trả (月末締め翌月末払い). Hay sai: trả cho 取引先 chưa đăng ký, quên 源泉徴収 khi trả 報酬 cho cá nhân (10.21%, phần vượt 100万 là 20.42%), ngày trả rơi vào ngày nghỉ ngân hàng, nhầm bên chịu phí chuyển khoản.

```yaml
meta: {id: shiharai_irai, handoff: 経理・出納}
stages: [{id: draft, actor: requester}, {id: approve, actor: approval_route}, {id: schedule, actor: "role:出納"}]
fields:
  payee:  {type: ref, master: vendors, open: false, on_missing: {spawn: torihikisaki_touroku}}   # ➕
  basis:  {type: enum, values: [請求書, 定期契約, 前払, 立替返金]}
  amount: {type: money, from: doc.invoice.total}
  withholding: {type: money, computed: "gensen(amount_ex_tax) if payee.kind=='個人' and kamoku in policy.gensen_kamoku else 0"}  # ➕
  due_date: {type: date, computed: "pay_date(payee.terms, invoice_date, holiday='前営業日')"}       # ➕ lịch ngân hàng
rules:
  - {kind: require, id: S1, when: "basis=='請求書'", expr: "doc.invoice is not None"}
  - {kind: constraint, id: S2, expr: "payee.status == 'active'", severity: block}
  - {kind: confirm, id: S3, when: "basis=='前払'", msg: "前払: đã có hợp đồng và chấp nhận rủi ro?"}
outputs: [payment_sheet, zengin_preview]            # chỉ preview, không gửi ngân hàng ✋
```

**Đánh dấu.** enum/require/confirm ✅ · `gensen`, `pay_date` (lịch ngày nghỉ) ➕ · sinh case 取引先登録 ➕ · thực hiện chuyển khoản/FB ✋.

> U: Trả phí thiết kế logo cho anh 田中 (freelance) ¥110,000
> A: 田中 chưa có trong 取引先 → mở 取引先登録 trước? Phí thiết kế cho cá nhân → 源泉 10.21% = ¥10,210 (trên tiền chưa thuế ¥100,000 nếu hóa đơn tách thuế). Thực trả ¥99,790, ngày 11/30 (thứ Hai, ngày làm việc).

## 6. 取引先登録

**Thực tế.** Người đề xuất → 購買 xem → 法務/総務 反社チェック → 経理 nhập master. Vào: 登記簿, 口座確認書 (通帳 copy), 登録番号. Hay sai: trùng tên ((株)/株式会社, kana), 登録番号 của 法人 ≠ T+法人番号, đã bị hủy đăng ký, tên chủ tài khoản kana không khớp.

```yaml
meta: {id: torihikisaki_touroku, handoff: 経理課(マスタ)}
stages:
  - {id: draft,  actor: requester}
  - {id: review, actor: "role:購買"}
  - {id: hansha, actor: "role:法務"}              # ✋ con người
  - {id: register, actor: "role:経理"}
documents:
  touki:     {schema: corp_registry, required: "kind=='法人'"}
  bank_doc:  {schema: bank_account, required: true}
connectors:
  nta_invoice:  {kind: api, op: "lookup(reg_no)"}   # ➕ 国税庁 Web-API / 全件CSV
  houjin:       {kind: api, op: "lookup(corp_no)"}  # ➕ 法人番号 API
fields:
  kind:    {type: enum, values: [法人, 個人事業主]}
  name:    {type: string, from: doc.touki.name}
  corp_no: {type: string, from: doc.touki.corp_no, required: "kind=='法人'"}
  reg_no:  {type: string, allow_unknown: true}
  bank:    {type: object, from: doc.bank_doc}
rules:
  - {kind: constraint, id: V1, expr: "reg_no is None or re_match('^T[0-9]{13}$', reg_no)", severity: block}  # ➕ re_match
  - {kind: constraint, id: V2, when: "kind=='法人' and reg_no", expr: "reg_no[1:] == corp_no", severity: block}
  - {kind: constraint, id: V3, when: "reg_no", expr: "nta_invoice.active and name_eq(nta_invoice.name, name)", severity: block}  # ➕ name_eq
  - {kind: constraint, id: V4, expr: "kana_eq(bank.holder_kana, name)", severity: warn}
  - {kind: advise, id: V5, expr: "similar('vendors', name, corp_no)", msg: "Có thể trùng: {matches}"}
  - {kind: advise, id: V6, when: "reg_no is None", msg: "免税事業者 → 仕入税額控除 50% (経過措置), xem lại điều kiện giá"}
outputs: [vendor_master_row, review_sheet]
```

**Đánh dấu.** require/advise ✅ · trích 登記簿/通帳 ➕ (document source) · 2 connector công ➕ · `name_eq/kana_eq/similar` ➕ · 反社チェック, 与信 ✋.

> U: Đăng ký nhà cung cấp mới: 株式会社ミドリ印刷, T5010401234567
> A: 国税庁: tên "株式会社みどり印刷", đăng ký 2023-10-01, còn hiệu lực. Khớp tên (chuẩn hóa かな). Master đã có "(株)緑印刷" khác 法人番号 → không trùng. Upload 口座確認書?
> U: (upload)
> A: Tên chủ tài khoản カ)ミドリインサツ khớp. Chuyển 購買 → 反社チェック (người làm).

---

## Kết luận

### (a) Thiếu / thừa

**Thiếu (đều generic, xuất hiện ≥2 quy trình):**
1. **Tài liệu là nguồn giá trị** (6/6 dùng): hiện chỉ có `extract-from-document` như một capability, chưa có thực thể `document` gắn vào case, chưa có trỏ `from: doc.x` và bằng chứng (trang, ô, bbox).
2. **Tiền/thuế/làm tròn** (5/6): `money` đang là số trơn.
3. **Chuỗi duyệt** (5/6): mới có "actor mỗi stage".
4. **Truy vấn lịch sử case** (`exists_case`, `sum_cases`): 二重申請, 請求書 trùng, 分割発注.
5. **`reconcile`**: đối chiếu list↔list nhiều-nhiều có dung sai; khác `match` (lọc master).
6. **Master có hiệu lực theo ngày** (`as_of`): 登録番号, 旅費規程 sửa đổi, thuế suất, 経過措置.
7. **Case sinh case / liên kết** (請求書→支払依頼, 支払依頼→取引先登録).
8. Hàm: `re_match`, `name_eq/kana_eq` (chuẩn hóa 全角/半角, (株), kana), lịch ngày nghỉ.
9. Output `journal_csv` (仕訳 theo mapping cột cho 勘定奉行/freee…) — chỉ là template CSV, không phải code mới.

**Thừa / nên gộp:** `pricing` + rule `charge` là khái niệm sales; tổng quát thành `calc` (biểu thức có tên) + `lines` — 6 quy trình đều không cần `pricing`. `match` (lọc + xếp hạng master) không quy trình nào dùng → giữ nhưng không ưu tiên. `source: classify` chỉ cần cho 勘定科目.

### (b) Đề xuất sửa metamodel

**1. Document như nguồn hạng nhất.**
```yaml
documents:
  <name>: {kinds: [image, pdf, excel], schema: <extract_schema>, required: <expr>, per_item: bool, max: n}
fields.<f>.from: "doc.<name>.<path>"     # hoặc doc.<name>[*].<path>
```
- Giá trị lấy từ tài liệu có `source: document` + `evidence {doc_id, page, bbox|cell, raw_text, confidence}`; confidence thấp → `candidate`, người xác nhận → `known`.
- Người nói khác tài liệu → trạng thái mới **`conflict`** (hiển thị cả hai, chặn "Đã xác nhận" như `unknown`). Đây là chỗ sai sót số 1 của 経費精算.
- `per_item: true`: mỗi tài liệu sinh 1 item của group, identity = (date, payee, amount).
- Extract schema là tài sản dùng lại giữa quy trình (`invoice_jp_v1` dùng cho 1, 2, 5) → thư viện schema, không phải config từng quy trình.

**2. Tiền, thuế, làm tròn.**
- `money` = Decimal + `currency` (mặc định JPY, 0 số lẻ). Cấm float trong evaluator.
- Kiểu `tax_line {rate: enum(10, 8軽減, 0, 非課税, 不課税, 対象外), basis: incl|excl, amount, tax}`.
- Hàm `tax_of(amount, rate, basis, rounding)` và `tax_by_rate(lines, rounding)` — làm tròn **1 lần cho mỗi thuế suất trên mỗi hóa đơn** (yêu cầu インボイス), `rounding ∈ floor|round|ceil` lấy từ config công ty hoặc master vendor. Thêm `gensen(amount)`.
- Ngưỡng là `policy.*` (bảng tham số từ 規程 qua Input Processing), không viết số cứng trong rule.

**3. Duyệt nhiều cấp — khai báo, không xây workflow engine.**
```yaml
approval:
  route: "tier('authority', total)"     # → [課長] | [課長, 部長] | [部長, 本部長, 経理]
  resolve: org_connector                # 上長/部門長 từ dữ liệu user
  sod: "approver != requester"
  on_reject: {back_to: draft, keep_values: true}
```
PoC chỉ **tính và hiển thị tuyến duyệt** + handoff; thực thi duyệt/代理承認 để hệ ワークフロー có sẵn (✋ không làm lại).

**4. `as_of` cho mọi `lookup/tier`** (mặc định = ngày giao dịch, không phải hôm nay).
**5. `history` là data source thứ 5** với 2 hàm `exists_case`, `sum_cases(filter, days)`.
**6. `reconcile`** là capability thứ 12; `spawn` là output kind.

### (c) Domain chứng minh cho PoC: **経費精算** (thu hẹp)

Lý do:
- Ai cũng dùng, tần suất cao → giá trị demo dễ thấy; khác hẳn sales nên chứng minh được tính tổng quát.
- Ép đúng 3 lỗ hổng lớn nhất (document làm nguồn + `conflict`, thuế/làm tròn, tuyến duyệt theo số tiền) mà không cần hệ thống ngoài: 登録番号 dùng snapshot CSV, chuỗi duyệt chỉ hiển thị.
- Gắn trực tiếp với brief Advanced Input Processing (ảnh, PDF scan).

Phạm vi cắt: 1 case nhiều 領収書, rule E2–E5, `journal_csv`; bỏ E6, bỏ connector thật.
Rủi ro: gpt-oss không đọc ảnh → cần VLM local (gemma 3 / Qwen-VL) hoặc OCR + LLM text; dự phòng: PDF có text layer.

**購買依頼** dùng làm bài "phong bì kín": cùng hình dạng 見積依頼 nên phải chạy chỉ bằng config — nếu phải sửa code thì metamodel còn hổng. **請求書チェック** hay nhất về chuyên môn nhưng cần `reconcile` + connector PO → để sau PoC.
