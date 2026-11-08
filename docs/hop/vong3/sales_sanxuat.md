# Vòng 3 — Stress-test mô hình 4 lớp: 営業 / 製造 / 物流

✅ config hiện có · ➕ cần capability/connector mới · ✋ không tự động hóa. `# ➕` trong YAML = cú pháp chưa có ở v2.

---

## 1. 顔認証 見積依頼 (đề bài)

**Thực tế:** 営業 nhận yêu cầu, gửi 見積依頼書 cho 営業支援センター, nơi chốt giá. Dữ liệu vào: khách, plan, danh sách 拠点, số máy, LAN/PoE, lắp đặt. Kết quả: 見積依頼書 + 概算見積. Sai thường gặp: nhầm tổng số máy với số máy từng 拠点, vượt hạn mức plan, PoE "chưa biết" mà vẫn gửi đi.

```yaml
process: face_estimate
stages: [{id: draft, actor: sales}, {id: review, actor: sales_support_center}]
fields:
  customer: {type: text, required: true}
  sales_rep: {source: user.name}
  quote_due: {type: date, required: true}
  install_date: {type: date, required: true}
  plan: {type: ref, from: plan_master}
  sites:
    type: group
    identity: name
    fields:
      name: text
      address: {type: text, required: true}
      terminals: int
      lan: {type: bool, required: true}                          # R002
      poe: {type: bool, required: true}
      power_alt: {type: text, required: "poe == False"}          # R003
      install: bool
sources: {plan_master: excel, product_master: excel}
rules:
  - {id: R001, kind: constraint, each: sites, expr: "terminals <= lookup('plan_master', plan, 'max_per_site')"}
  - {kind: charge, item: FACE-001, qty: "sum(s.terminals for s in sites)"}
  - {id: R004, kind: charge, item: SETUP-001, qty: "len(sites)"}
  - {id: R005, kind: charge, item: INSTALL-001, qty: "sum(s.terminals for s in sites if s.install)"}
  - {kind: charge, item: PLAN-A, qty: "len(sites)", period: monthly}
  - {id: R006, kind: gate, to: confirmed, expr: "all_required_known()"}
outputs: [{render: excel, template: 概算見積内訳.xlsx}, {handoff: review}]
```

**Đánh giá:** ✅ toàn bộ. Giới hạn "2 máy/拠点" phải là cột của plan_master, không viết số 2 vào rule. ✋ Giá chính thức do 営業支援センター chốt.

> 営業: ABC社、顔認証Aプランで2拠点。東京本社3台、大阪支社1台。
> AI: 東京本社3台はAプランの上限(2台/拠点, R001)を超えています。[2台に変更][拠点を分ける][営業支援に相談]
> 営業: 2台に。大阪のPoEはまだ不明。
> AI: 東京2台・大阪1台で記録しました。大阪のPoEは「要確認」です。給電方法が決まっていないので「確認済み」にはできませんが、Draftとして回付はできます。残り：設置先住所(2拠点)、導入希望日。

---

## 2. 賃貸 初期費用概算 (đề bài)

**Thực tế:** Nhân viên quầy 仲介 làm việc với khách. Điều kiện thuê do 管理会社/オーナー đặt, 保証会社 thẩm định. Dữ liệu vào: マイソク (PDF/ảnh), ngày vào ở, thú cưng, 保証会社. Kết quả: 初期費用概算書. Sai thường gặp: 日割り sai, nhầm ngân sách có/không 管理費, quên 敷金 cộng thêm khi nuôi thú, áp thuế cho 家賃 nhà ở, マイソク cũ (phòng đã cho thuê).

```yaml
process: rent_initial_cost
stages: [{id: draft, actor: counter_staff}, {id: check, actor: store_manager}]
fields:
  property: {type: ref, from: properties, match: [name, room, address]}
  move_in: {type: date, required: true}
  pets: {type: enum, values: [none, small_dog, cat, other]}
  guarantor: {type: enum, from: "property.guarantor_options"}
sources:
  properties: {kind: table, from: maisoku_import, cols: [rent, mgmt_fee, deposit_m, key_m, pet_ok, pet_deposit_add_m, key_change, fire_ins]}
  guarantors: {kind: table, cols: [rate, base]}               # base: 賃料 | 総賃料
  vacancy: {kind: connector, freshness: live}                 # ➕
rules:
  - {kind: constraint, expr: "pets == 'none' or prop.pet_ok", msg: ペット不可}
  - {kind: advise, expr: "prop.rent + prop.mgmt_fee <= budget", msg: 予算超過(管理費込)}
  - {kind: charge, item: 敷金, amount: "prop.rent * (prop.deposit_m + (prop.pet_deposit_add_m if pets != 'none' else 0))", tax: exempt}   # ➕ tax class
  - {kind: charge, item: 礼金, amount: "prop.rent * prop.key_m", tax: exempt}
  - {kind: charge, item: 日割り家賃, amount: "floor((prop.rent + prop.mgmt_fee) * days_left_in_month(move_in) / days_in_month(move_in))"}   # ➕ hàm
  - {kind: charge, item: 仲介手数料, amount: "prop.rent * 1.0", tax: 10%}
  - {kind: charge, item: 保証料, amount: "base_amount(guarantor) * lookup('guarantors', guarantor, 'rate')"}
  - {kind: gate, to: confirmed, expr: "vacancy.status == 'available'"}
outputs: [{render: pdf, template: 初期費用概算書}, {handoff: check}]
```

**Đánh giá:** ✅ phần lớn charge/constraint. ➕ `days_in_month`, `days_left_in_month`, `floor`; thuế/làm tròn theo dòng; connector phòng trống; nhập マイソク thành bảng (Input Processing). ✋ 入居審査, đàm phán 礼金, nhận định "dễ qua thẩm định".

> 営業: 〇〇レジデンス203、11/15入居、小型犬1匹。保証会社はA社。
> AI: 概算：敷金230,000(ペット+1ヶ月含む) / 礼金115,000 / 日割り64,000(11/15–30, 16日) / 仲介手数料126,500(税込) / 保証料60,000(総賃料50%)、小計¥595,500。火災保険・鍵交換は物件データにないため「要確認」です。
> 営業: 空室は大丈夫?
> AI: 空室情報は10/27時点のマスタ値で、リアルタイムではありません。「空室要確認」を付けてDraftで保存しました。

---

## 3. 中古PC 修理受付 (đề bài)

**Thực tế:** Quầy tiếp nhận → kỹ thuật viên chẩn đoán → báo giá → khách đồng ý → sửa → bàn giao. Dữ liệu vào: hãng, model, serial, triệu chứng, va đập/vào nước, dữ liệu cần giữ. Sai thường gặp: quên xin đồng ý về mất dữ liệu, xác định bảo hành sai, khách cắm điện máy vừa vào nước.

```yaml
process: pc_repair_intake
stages:
  - {id: intake, actor: reception}
  - {id: diagnose, actor: technician}
  - {id: quote, actor: technician}
  - {id: customer_ok, actor: reception}
fields:
  maker: {type: ref, from: makers}
  model: text
  serial: text
  symptom: {type: enum, values: [no_power, no_boot, screen, battery, keyboard, other], by: classify}
  power_led: {type: enum, values: [on, blink, none], required: "symptom == 'no_power'"}
  liquid_or_drop: {type: bool, required: true}
  data_backup: {type: enum, values: [不要, 自分で済, 当社依頼]}
sources: {sales_history: {kind: table, key: serial}, warranty_terms: knowledge, fee_master: excel}
rules:
  - {kind: calculate, set: warranty, expr: "'外' if liquid_or_drop else ('内' if lookup('sales_history', serial, 'warranty_end') >= today() else '外')"}
  - {kind: advise, when: "liquid_or_drop", msg: 通電しないでください}
  - {kind: confirm, id: data_consent, msg: 修理でデータが消える可能性への同意}
  - {kind: gate, to: diagnose, expr: "all_required_known() and data_consent"}
outputs: [{render: pdf, template: 修理受付票}, {handoff: diagnose}]
```

**Đánh giá:** ✅ collect, required có điều kiện, classify, answer trích dẫn, handoff. ➕ form stage cho actor không chat (kỹ thuật viên nhập chẩn đoán); connector báo khách khi đổi stage. ✋ Kết luận nguyên nhân, giá sửa trước chẩn đoán, cam kết cứu dữ liệu.

> 受付: ノートPCの電源が入らないそうです。Let's Note CF-SV8。
> AI: 電源ボタンを押したときのランプはどうですか？[点灯][点滅][反応なし] 落下・水濡れはありましたか？
> 受付: 反応なし。先週コーヒーをこぼした。
> AI: お客様には通電しないようお伝えください。液体浸入は保証対象外です(保証規定 第5条[E1])。残り：データのバックアップ要否と、データ消失への同意。

---

## 4. 受注入力

**Thực tế:** Đơn đến qua FAX/email/PDF. 受注担当 (営業事務) đối chiếu 得意先マスタ, mã hàng, 契約単価, tồn kho, 与信, nhập 基幹システム, gửi 注文請書. Sai thường gặp: mã hàng của khách hoặc mã 廃番; đặt theo giá cũ sau 単価改定; nhầm ケース/バラ; FAX gửi hai lần thành 重複受注; sai 納品先; tồn kho trên giấy lệch kho thật.

```yaml
process: order_entry
origin: document                                   # ➕ case bắt đầu từ file
inputs: [email, pdf, {fax_image: {ocr: true}}]     # ➕ OCR
stages:
  - {id: verify, actor: order_clerk}
  - {id: price_exception, actor: "customer.sales_rep", when: "any(l.price_status != 'match' for l in lines)"}
  - {id: credit_hold, actor: credit_mgr, when: "order_total + ar.balance > customer.credit_limit"}
fields:
  customer: {type: ref, from: customers, match: [name, fax_no, email_domain]}
  po_no: {type: text, required: true}
  ship_to: {type: ref, from: "customer.ship_tos"}  # ➕ bảng con theo khách
  requested_date: {type: date, required: true}
  lines:
    type: group
    identity: line_no
    fields:
      cust_code: text
      item: {type: ref, from: items, via: "xref(customer, cust_code)"}    # ➕ 得意先品番対照表
      qty: number
      uom: {type: enum, values: [個, ケース]}
      po_price: money
      unit_price: {resolve: price_book}                                  # ➕ xem (b)
      available: {source: stock, args: [item, default_wh, requested_date]}
sources:
  customers: excel            # 締め日, 与信限度, 分納可否, 担当営業
  items: excel                # 入数, 廃番, 後継品, 標準単価
  contract_prices: {kind: table, key: [customer, item], effective: [valid_from, valid_to], tier: min_qty}
  stock: {kind: connector, op: available_qty, freshness: live}           # ➕
  ar: {kind: connector, op: balance, freshness: live}                    # ➕
rules:
  - {kind: constraint, each: lines, expr: "not lookup('items', item, 'discontinued')", msg: "廃番→後継品 {successor}"}
  - {kind: calculate, each: lines, set: base_qty, expr: "convert(qty, uom, '個', item)"}   # ➕
  - {kind: confirm, each: lines, expr: "po_price == unit_price", msg: 注文単価と契約単価の差異}
  - {kind: advise, each: lines, expr: "available >= base_qty", msg: 在庫不足→分納か納期回答}
  - {kind: gate, expr: "not exists('case_history', customer=customer, po_no=po_no)", msg: 重複受注の疑い}   # ➕
outputs:
  - {render: csv, template: 基幹受注取込.csv}      # người import; không tự ghi vào ERP
  - {render: email_draft, template: 注文請書}
  - {link: shipment_arrangement}                   # ➕ sinh case con
```

**Đánh giá:** ✅ required, confirm/gate, stage có điều kiện, actor lấy từ dữ liệu. ➕ OCR FAX; trích bảng nhiều dòng; đối chiếu mã hàng; `price_book`; connector tồn kho/công nợ; `exists()`; `convert()`; liên kết case 出荷. ✋ Ghi vào 基幹, 在庫引当; nhận giá khác hợp đồng (営業 quyết); gỡ 与信 hold.

> AI: 〇〇商事様の注文書(FAX, PO-7781, 3行)を読み取りました。①行2 AB-100は廃番で、後継品はAB-110です。②行3の単価¥1,200は契約単価¥1,150(10/1改定)と異なります。③行1は50ケースの注文に対し、在庫は40ケース(本社倉庫、10/28 14:00時点)です。
> 担当: ①は後継品で。②は旧単価で出したみたい。
> AI: ①AB-110に置き換えました(元の記載も残しています)。②契約単価で登録し、単価の差異は担当営業の佐藤さんに確認を回します。お客様への訂正連絡は営業の判断なので、自動では送りません。③は「40ケース先行＋10ケース分納」と「11/5入荷後に一括」のどちらにしますか？ 得意先マスタでは分納可です。
> 担当: 分納で。
> AI: 受注Draftを作成しました。要確認は単価差異(営業承認待ち)です。承認が済んだら、基幹取込CSVと注文請書の下書きを出し、出荷手配2件を起票します。

---

## 5. 品質不良報告

**Thực tế:** Người phát hiện (công nhân, 受入検査, 営業 nhận khiếu nại) → QA cách ly, 選別 (D3) → 製造課長 làm なぜなぜ (D4) → 是正処置 (D5–D7) → QA xác nhận hiệu quả sau ~3 tháng → đóng. Dữ liệu vào: mã hàng, ロット, công đoạn, loại lỗi, số lỗi/số kiểm, ảnh, liên quan an toàn, lô đã xuất cho ai. Sai thường gặp: sai số lô, không truy vết lô đã xuất, なぜなぜ dừng ở "作業者の不注意", quá hạn 8D.

```yaml
process: quality_nonconformance
stages:
  - {id: report, actor: finder}
  - {id: containment, actor: qa, due: "reported_at + hours(24)"}          # ➕ due/timer
  - {id: rca, actor: mfg_manager, due: "reported_at + days(7)"}
  - {id: corrective, actor: mfg_manager, due: "reported_at + days(30)"}
  - {id: effect_check, actor: qa, due: "corrective.done_at + days(90)"}
  - {id: close, actor: qa_manager}
fields:
  item: {type: ref, from: items}
  lot_no: {type: text, pattern: "^L\\d{6}-\\d{2}$", extract_from: photos}  # ➕ OCR 現品票
  found_at: {type: enum, values: [受入, 工程内, 出荷検査, 客先]}
  defect_type: {type: enum, values: [寸法, 外観, 機能, 異物, 表示], by: classify}
  qty_ng: int
  qty_checked: int
  safety_related: {type: bool, required: true, on_unknown: assume_worst}  # ➕
  photos: {type: attachment, min: 1}                                      # ➕
  why_chain: {type: group, stage: rca, fields: {why: text, evidence: text}}
sources:
  severity_matrix: {kind: table}               # từ 品質規程
  lot_trace: {kind: connector, op: shipments_of_lot, freshness: live}    # ➕
  qms_manual: knowledge
rules:
  - {kind: calculate, set: severity, expr: "'A' if safety_related or found_at == '客先' else tier('severity_matrix', defect_type, qty_ng / qty_checked)"}
  - {kind: calculate, set: outflow, expr: "lookup('lot_trace', lot_no)"}
  - {kind: gate, to: rca, expr: "containment.isolated_qty is not None"}
  - {kind: constraint, stage: rca, expr: "len(why_chain) >= 3"}
  - {kind: advise, stage: rca, classify: "why_chain[-1].why -> [人, 設備, 方法, 材料, 仕組み]", when: "result == '人'", msg: 人で止めず仕組みまで}
outputs: [{render: excel, template: 8Dレポート}, {notify: qa_manager, when: "severity == 'A'"}]   # ➕ notify
```

**Đánh giá:** ✅ collect, classify, mức độ bằng tier, gate theo stage, render 8D. ➕ trường đính kèm; OCR số lô; connector truy vết lô; stage `due`/timer/nhắc; notify; `on_unknown` theo trường; case sống nhiều tuần, nhiều actor. ✋ Kết luận lỗi từ ảnh, xác định liên quan an toàn, nguyên nhân gốc, dừng xuất/thu hồi, báo cáo cho khách.

> 作業者: 第2ラインでブラケットの穴位置ずれ。写真あり。
> AI: 写真2枚を添付しました。現品票からロットL261027-03と読み取りました。合っていますか？[正しい][修正] 検査数と不良数も教えてください。
> 作業者: 正しい。200個中12個。
> AI: 不良率6%で、寸法不良・工程内なので、規程上は重大度Bです(品質規程4.2[E1])。安全関連部品かどうかは私には判断できません。安全関連部品ですか？
> 作業者: わからない。
> AI: 未確定のため、規程に従って暫定で重大度Aとし、品証の山本さんに通知しました。同じロットの出荷実績はありません(10/28 15:00時点)。隔離数の入力期限は10/29 15:00です。

---

## 6. 出荷手配

**Thực tế:** 出荷担当 nhận 受注 → chọn kho → tính ngày xuất (ngày giao − lead time, trừ ngày nghỉ) → chọn hãng vận chuyển theo vùng/trọng lượng → 出荷指示書, 送り状 → kho pick → trả lời 納期 phần thiếu. Sai thường gặp: quên ngày lễ/ngày nghỉ của kho, quá giờ chốt, xuất từ hai kho làm tăng phí mà không ai biết, chia đơn cho khách không nhận 分納.

```yaml
process: shipment_arrangement
origin: {linked_from: order_entry}                 # ➕
stages: [{id: plan, actor: shipping_clerk}, {id: pick, actor: warehouse}]
fields:
  delivery_date: {inherit: order.requested_date}
  time_window: {type: enum, values: [指定なし, 午前, 14-16, 16-18]}
  backorder_policy: {type: enum, values: [分納, 一括], default: "customer.partial_ok"}
  allocations:                                     # ➕ dòng dẫn xuất: line × kho
    type: group
    derived: "allocate(order.lines, stock_by_wh, policy='wh_priority')"
    identity: [line_no, warehouse]
    fields: {qty: number, carrier: ref, ship_date: date}
sources:
  stock_by_wh: {kind: connector, freshness: live}
  lead_time: {kind: table, key: [warehouse, pref, carrier]}
  carrier_rates: {kind: table, key: [carrier, zone], tier: weight}
  calendar: {kind: table, key: [warehouse, date]}
rules:
  - {kind: calculate, each: allocations, set: ship_date, expr: "sub_business_days(delivery_date, lookup('lead_time', warehouse, ship_to.pref, carrier), cal=warehouse)"}   # ➕
  - {kind: constraint, each: allocations, expr: "ship_date > today() or now() < lookup('warehouses', warehouse, 'cutoff')", msg: 当日締め超過}
  - {kind: advise, expr: "len(set(a.warehouse for a in allocations)) > 1", msg: 複数倉庫出荷で送料増}
  - {kind: calculate, set: freight, expr: "sum(tier('carrier_rates', a.carrier, ship_to.zone, a.weight) for a in allocations)"}
  - {kind: confirm, when: "backorder_qty > 0", msg: 残数の納期回答}
outputs: [{render: pdf, template: 出荷指示書}, {render: csv, template: 送り状.csv}, {render: email_draft, template: 納期回答}]
```

**Đánh giá:** ✅ lookup, tier, confirm. ➕ ngày làm việc theo lịch kho, `now()`; nhóm dòng dẫn xuất (`allocate` là plugin chung); kế thừa từ case cha; tồn kho sống từng kho. ✋ 配車 tối ưu; xác nhận xuất thật; chọn khách ưu tiên khi thiếu hàng.

> 担当: PO-7781の出荷手配を。
> AI: 受注ORD-0456から3行を引き継ぎました。納品希望は11/4(水)、大阪市です。11/3が祝日なので、本社倉庫から路線便(1営業日)だと出荷日は11/2(月)です。時間指定はありますか？
> 担当: 午前指定。
> AI: 午前指定は大阪市内なら可能です(運賃表 +¥330)。残りの10ケースは11/5に入荷するので、11/6(金)出荷、11/9(月)着になります(土日を除く)。
> 担当: それでOK。
> AI: 分納2回分の出荷指示Draftと、納期回答メールの下書きを作成しました。在庫引当の確定とメール送信は担当者が行ってください。

---

## Kết luận

### (a) Còn THIẾU / đang THỪA

**Thiếu** (theo số quy trình cần đến):
1. **Giá theo khách/hợp đồng** (4, 2): `lookup` chỉ trả một giá trị; giá thật cần chuỗi ưu tiên (hợp đồng → hạng khách × hệ số → giá chuẩn), hiệu lực theo ngày, bậc số lượng, xử lý khi giá trên đơn lệch giá tính.
2. **Dòng × chiều** (4, 6): nhóm lặp mới có một identity. Ở đây cần identity ghép (dòng × kho, dòng × 納品先), nhóm do engine sinh ra (`derived`), và trạng thái riêng cho từng dòng (dòng 2 NG trong khi case vẫn tiến).
3. **Dữ liệu sống** (2, 4, 5, 6): giá trị ghi `as_of`, đọc lại ở gate xác nhận; tách đọc/ghi (引当, ghi ERP là ✋ hoặc qua stage người duyệt).
4. **Case bắt đầu từ tài liệu** (4, 5): AI điền sẵn từ FAX, hội thoại chỉ xoay quanh *chỗ lệch*, không thu thập từ đầu.
5. **Thời gian**: ngày làm việc theo lịch, `now()`/giờ chốt, `days_in_month`, stage có `due` và timer (5, 6, 2).
6. **Liên kết case** (4→6, 3 nhiều stage, 5 dài vài tuần), cộng `exists()` trên lịch sử để chặn trùng.
7. Kiểu trường **attachment**, `convert()` đơn vị, loại thuế/làm tròn theo dòng, `on_unknown` theo trường (an toàn → `assume_worst`).

**Thừa / trùng:**
- `lookup` và `match` gộp thành một **query** (filter + score + chọn). `classify` giữ riêng vì đó là việc của LLM.
- `call tool` trùng với connector ở lớp 3. Chỉ nên giữ **act** cho hành động ghi, và act luôn cần người xác nhận.
- `handoff/approve` là việc của lớp Case (stage), không phải capability.
- Kết quả: bộ capability còn 7 thứ: extract, classify, query, evaluate (calculate + rule, chung một ngôn ngữ biểu thức), answer, render, act.

### (b) Đề xuất sửa metamodel

```yaml
# 1. Bảng có chiều thời gian + bậc; resolver là khái niệm hạng nhất
tables:
  contract_prices: {key: [customer, item], effective: [valid_from, valid_to], tier: min_qty}
resolvers:
  price_book:
    chain:
      - "contract_prices(customer, item, at=order_date, qty=base_qty)"
      - "list_price(item) * rank_rate(customer.rank)"
      - "list_price(item)"
    on_fallback: {after: 1, require_stage: price_exception}   # không có giá hợp đồng → người duyệt
    compare_with: po_price                                    # lệch → confirm, không tự sửa
    record: [source_row, chain_step]                          # giữ nguồn gốc giá

# 2. Nhóm lặp: identity ghép, dòng dẫn xuất, trạng thái từng dòng
group:
  identity: [line_no, warehouse]
  derived: "allocate(...)"          # chỉ plugin generic sinh dòng
  line_status: [ok, warn, blocked]

# 3. Nguồn sống
sources:
  stock: {kind: connector, mode: read, freshness: live, ttl: 15m, recheck_at: [confirm]}
  reserve: {kind: connector, mode: write, requires: human_confirm}   # ✋ mặc định tắt trong PoC

# 4. Case
case:
  origin: [chat, document, linked]
  links: {parent: order_entry, inherit: [customer, lines]}
  stage: {due: expr, on_overdue: notify}
field_policy: {on_unknown: block | handoff | assume_worst}
```

Hàm cần thêm: `add/sub_business_days(cal)`, `now`, `days_in_month`, `floor/round(mode)`, `convert`, `exists`, `xref`.

### (c) Domain chứng minh cho PoC

**顔認証 vẫn là domain số 1**, vì đề bài bắt buộc. **Domain thứ hai nên là 受注入力**, làm bản rút gọn: PDF có text thay cho FAX OCR, 3 khách, 10 mã hàng, một bảng 契約単価 có hiệu lực theo ngày, tồn kho là CSV đọc qua connector giả có `as_of`. Lý do:
- Đụng 5/9 hình dạng: kiểm tra tài liệu (6), tính giá (2), dữ liệu sống (8), hỏi phần thiếu (1), nhiều người (9).
- Buộc giải ba điểm yếu nhất của metamodel (giá theo khách, nhiều dòng, dữ liệu sống), điều 顔認証 và 賃貸 không chạm tới.
- Lõi tất định, ít ✋, giá trị dễ thấy.

Các quy trình còn lại không hợp làm domain chứng minh:
- **品質不良**: giá trị cốt lõi (nguyên nhân gốc, mức an toàn) là ✋, cần ảnh và vòng đời nhiều tuần.
- **出荷手配**: phụ thuộc 受注 và cần thuật toán phân bổ.
- **賃貸**: cùng hình dạng với 見積. Rẻ, nên dùng cho phép thử "phong bì kín".
- **修理受付**: chủ yếu là classify + handoff, ít thử thách metamodel.
