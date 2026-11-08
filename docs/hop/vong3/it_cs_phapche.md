# Vòng 3 — Stress-test mô hình 4 lớp: 情報システム / カスタマーサポート / 法務

Ký hiệu: ✅ config hiện có · ➕ cần mới · ✋ không tự động hóa. YAML là phác thảo (6 rule kind + biểu thức Python con).

---

## 1. IT問い合わせ (helpdesk)

**Thực tế:** nhân viên hỏi bộ phận 情シス (VPN không vào được, máy in, Teams, quên mật khẩu). Dữ liệu vào: triệu chứng, số tài sản PC, OS, mức ảnh hưởng. Kết quả: hoặc trả lời xong, hoặc tạo ticket (Backlog/Jira/ServiceNow). Hay sai ở mấy chỗ: ticket thiếu thông tin môi trường, sai category, sự cố bảo mật (mất PC, phishing) nằm chung hàng chờ.

```yaml
process: it_inquiry
outcomes: [answered, ticket, escalated_now]          # ➕ khái niệm mới
steps:
  - answer: {kb: it_faq, min_score: 0.55, ask_resolved: true}
  - classify: {field: category, enum_from: master.it_category}   # network/account/device/sw/security
fields:
  symptom: {type: text, required: true}
  asset_no: {type: ref, master: live.asset_db, required: "category in ['device','network']"}
  impact: {type: enum, values: [自分のみ, 部署, 全社]}
  occurred_at: {type: datetime}
rules:
  - gate: "category == 'security' or kw_any(symptom, ['紛失','盗難','ウイルス','フィッシング'])"
    then: {outcome: escalated_now, notify: csirt, message_tpl: sec_first_aid}
  - advise: "impact == '全社'"   # kiểm tra 障害情報 trước khi tạo ticket
connectors:
  asset_db: {kind: sql, mode: read}
  ticket: {kind: rest, mode: write, map: {title: symptom, cat: category, prio: priority}}  # ➕
outputs: [ticket_payload, qa_log]
```

- ✅ thu thập trường, phân loại trong enum, RAG có trích dẫn, gate bảo mật.
- ➕ `outcomes` (kết thúc bằng câu trả lời), câu hỏi "đã giải quyết chưa?" có điều kiện rẽ nhánh, connector `ticket` loại ghi, hàm `kw_any`.
- ✋ reset mật khẩu/mở khóa (cần xác minh danh tính); sự cố bảo mật chỉ hướng dẫn sơ cứu (ngắt mạng) rồi chuyển người.

**Hội thoại mẫu**
1. U: VPNに繋がらない。エラー809。
2. A: FAQ [E1]「エラー809: 自宅ルーターのVPNパススルー設定…」の手順をお試しください。解決しましたか？ [はい][いいえ]
3. U: いいえ
4. A: チケットを作成します。資産番号（PC裏のラベル）を教えてください。影響範囲は [自分のみ][部署][全社]
5. U: PC-2231、自分のみ → A: 「network / 中」でチケット下書き作成（症状・試した手順[E1]付き）。送信しますか？

---

## 2. アカウント・権限申請

**Thực tế:** người yêu cầu (thường là cấp trên làm thay cho nhân viên mới), cấp trên duyệt, system owner duyệt, 情シス thực hiện. Dữ liệu vào: đối tượng, hệ thống, role, thời hạn, lý do. Kết quả: phiếu đã duyệt và việc cấp quyền. Hay sai: role quá rộng ("giống anh A"), quyền tạm không thu hồi, vi phạm 職務分掌 (vừa lập vừa duyệt thanh toán), quyền đặc quyền thiếu bước duyệt.

```yaml
process: access_request
fields:
  target_user: {type: ref, master: live.directory}
  items: {type: repeat, identity: [system, role], fields:
      {system: {ref: master.system_catalog}, role: {ref: "master.roles[system]"}}}
  end_date: {type: date, required: "any(i.role.privileged or i.system.temp_only for i in items)"}
  reason: {type: text, required: true}
rules:
  - constraint: "end_date is None or days_between(today(), end_date) <= 180"
  - gate: "sod_conflict(target_user, items)"           # ➕ cần dữ liệu quyền hiện có
  - advise: "len(items) > 5"                          # nghi copy "giống anh A"
approval:                                             # ➕ người duyệt tính bằng biểu thức
  - {step: 上長, who: "directory.manager_of(target_user)"}
  - {step: システムオーナー, who: "[i.system.owner for i in items]", mode: parallel}
  - {step: セキュリティ委員会, when: "any(i.role.privileged for i in items)"}
  - {step: 情シス実施, who: group.it_ops, kind: task}
timers: [{at: "end_date - 7d", action: remind_revoke}]  # ➕
```

- ✅ nhóm lặp (system × role), master hệ thống/role, bắt buộc theo điều kiện, rule chéo trường.
- ➕ connector đọc directory/AD và quyền hiện có, approver tính bằng biểu thức + duyệt song song, `timers`.
- ✋ cấp quyền thật trên AD/SaaS: PoC chỉ tạo phiếu, không nối API ghi.

**Hội thoại mẫu**
1. U: 来月入社の佐藤さんにSalesforceと勤怠の権限をお願いします
2. A: Salesforceのロールは [営業一般][営業マネージャー][管理者]。勤怠は [一般] で確定しました。
3. U: 管理者で
4. A: 「管理者」は特権ロールのため利用終了日が必須で、セキュリティ委員会承認が追加されます。終了日は？
5. U: 3ヶ月 → A: 終了日=2027-01-31。承認ルート: 田中部長 → SFオーナー/勤怠オーナー（並行）→ 委員会 → 情シス。提出しますか？

---

## 3. 顧客クレーム受付

**Thực tế:** CS operator nhận qua điện thoại/mail/form rồi nhập 受付票. Dữ liệu vào: khách, sản phẩm/đơn hàng, nội dung, mức cảm xúc, yêu cầu của khách (đổi hàng, bồi thường, xin lỗi). Kết quả: phiếu đã phân loại, chuyển đúng bộ phận (品質/物流/営業/法務), SLA trả lời lần đầu. Hay sai: đánh giá thấp mức nghiêm trọng (an toàn, rò rỉ cá nhân, "弁護士"/"消費者センター"/SNS), trả lời có câu nhận trách nhiệm, quá SLA vì không ai cầm phiếu.

```yaml
process: complaint_intake
actor_mode: operator            # người chat là CS nhân viên, KHÔNG phải khách
fields:
  order_no: {type: ref, master: live.order_db, required: false}
  category: {classify: master.complaint_category}
  severity: {classify: [S1_安全・法令, S2_重大, S3_通常, S4_要望], quote: true}
  emotion:  {classify: [平静, 不満, 強い怒り], quote: true, advisory_only: true}
  customer_demand: {type: enum, values: [説明, 交換, 返金, 賠償, 謝罪]}
rules:
  - gate: "severity == 'S1_安全・法令' or kw_any(text, ['怪我','発火','弁護士','個人情報','SNS'])"
    then: {route: [品質保証, 法務], notify_now: true}
  - confirm: "customer_demand == '賠償'"   # chỉ ghi nhận, không hứa
route: "lookup('complaint_routing', category, severity).dept"
sla:                                       # ➕
  first_response: {target: "add_business_hours(received_at, 4 if severity<='S2' else 24)",
                   calendar: master.jp_holidays, on_breach: escalate_to_manager}
outputs: [ticket_payload, reply_draft]     # reply_draft qua lint cụm từ cấm ➕
```

- ✅ phân loại trong enum kèm trích dẫn, bảng routing là master, gate.
- ➕ SLA + lịch ngày làm việc, lint cụm từ cấm cho văn bản soạn sẵn (「弊社の過失」「必ず補償」), `actor_mode`.
- ✋ chat trực tiếp với khách đang giận, quyết định bồi thường, xin lỗi chính thức S1/S2. Emotion chỉ tham khảo, không dùng để routing.

**Hội thoại mẫu (operator)**
1. U: 電話受付。注文A-5521の電気ケトル、使用中に底から煙。お客様かなりお怒り、返金と説明を要求。
2. A: S1_安全・法令（根拠:「底から煙」）。品質保証+法務へ即時通知します。製品は保管されていますか？ [はい][いいえ][未確認]
3. U: 保管済み、回収希望
4. A: 初回連絡期限: 本日16:40（4営業時間）。注意: 原因・責任に言及しない回答テンプレートを添付。登録しますか？

---

## 4. 返品・交換受付

**Thực tế:** khách/nhân viên bán hàng yêu cầu đổi trả. Dữ liệu vào: số đơn, sản phẩm, lý do, tình trạng (đã mở/chưa mở), ảnh. Kết quả: số RMA, tiền hoàn, ai chịu phí ship, hướng dẫn gửi trả. Hay sai: quá hạn vẫn nhận, nhầm 初期不良 với お客様都合 nên sai phí, nhận cả hàng đặt riêng.

```yaml
process: return_exchange
fields:
  order: {type: ref, master: live.order_db, required: true}
  lines: {type: repeat, identity: [sku], fields: {sku: {ref: "order.lines"}, qty: int, opened: bool}}
  reason: {classify: [初期不良, 誤配送, お客様都合]}
  photo: {type: file, extract: [damage_visible], required: "reason == '初期不良'"}
  wish: {type: enum, values: [返品, 交換]}
rules:
  - constraint: "days_between(order.delivered_at, today()) <= (30 if reason!='お客様都合' else 8)"
  - constraint: "not any(l.sku.custom_made for l in lines)"
  - constraint: "reason != 'お客様都合' or not any(l.opened for l in lines)"
  - charge: {name: 返送料, amount: "0 if reason!='お客様都合' else tier('shipping', order.pref)"}
calc:
  refund: "sum(l.qty * l.sku.unit_price for l in lines) - charges.返送料"
outputs: [rma_record, customer_guide_doc]
```

- ✅ gần như toàn bộ, cùng hình dạng với 見積 (tra master, rule, tính tiền).
- ➕ connector đọc đơn hàng (SQL/API chung), extract từ ảnh (`candidate`).
- ✋ hoàn tiền thật; ngoại lệ ("VIP quá hạn vẫn nhận") → constraint vi phạm chuyển người duyệt.

**Hội thoại mẫu**
1. U: 注文B-1180のマウス、届いたら左クリックが効かない。交換したい
2. A: 注文確認: 2026-10-20配達、M-200×1。理由は「初期不良」と判断しました（根拠:「左クリックが効かない」）。写真はありますか？
3. U: （写真アップロード）
4. A: 期限内（8日目）・送料弊社負担。RMA下書き R-xxxx（交換）。確定しますか？

---

## 5. 契約書レビュー依頼

**Thực tế:** phòng kinh doanh/mua hàng gửi hợp đồng (Word/PDF, 10–40 trang) cho 法務. Dữ liệu vào: đối tác, loại hợp đồng, vị trí của mình (bên giao việc/bên nhận việc), số tiền, mẫu của bên nào, hạn mong muốn. 法務 rà theo checklist (giới hạn bồi thường, luật áp dụng/tòa án, chuyển giao lại, sở hữu trí tuệ, thời hạn bảo mật, tự động gia hạn, điều khoản 反社, thời hạn thanh toán). Kết quả: phiếu yêu cầu đầy đủ, kèm bảng "điểm cần chú ý" sơ bộ. Hay sai: thiếu bối cảnh giao dịch, gửi sát hạn, gửi nhầm bản cũ.

```yaml
process: contract_review_request
fields:
  contract_file: {type: file, required: true}
  counterparty: {type: ref, master: live.vendor_db}
  contract_type: {type: enum, values_from: master.contract_types}
  our_position: {type: enum, values: [委託者, 受託者, 売主, 買主]}
  amount: {type: money}
  template_owner: {type: enum, values: [自社, 相手方]}
  due_date: {type: date}
review:                                  # ➕ capability mới: checklist trên tài liệu dài
  doc: contract_file
  segment: article                       # tách theo 第N条 bằng code
  checklist: "master.clause_checklist[contract_type]"   # Excel của 法務
  per_item: {retrieve_top_k: 3, verdict: [記載あり_基準内, 記載あり_要確認, 記載なし], quote: required}
  baseline_diff: "template_owner == '自社'"            # ➕ so với mẫu của công ty
rules:
  - advise: "days_between(today(), due_date) < 5"      # 法務 SLA 5営業日
  - require: "due_date is not None and (days_between(today(), due_date) >= 5 or urgent_reason)"
  - gate: "amount >= 10_000_000 or contract_type == '業務提携'"
    then: {add_reviewer: 法務部長}
visibility: [requester, group.legal]     # ➕ phân quyền xem theo case
outputs: [request_record, findings_table]
```

- ✅ thu thập trường, rule hạn chót, người duyệt bổ sung theo số tiền.
- ➕ `review` (checklist chạy trên tài liệu dài, có trích dẫn kèm số điều), diff với mẫu, `visibility`, ngày làm việc.
- ✋ kết luận "hợp đồng OK" và soạn câu sửa điều khoản (rủi ro 弁護士法72条): agent chỉ báo "có/không có/cần xem", 法務 quyết định.

**Hội thoại mẫu**
1. U: （ファイル）ABC社との業務委託契約、来週水曜までに見てほしい
2. A: 当社は [委託者][受託者] どちらですか？ ひな形は相手方のものですね？
3. U: 委託者、相手方ひな形。月額80万×12
4. A: 金額960万円。チェック12項目中: 記載なし2（反社条項・再委託）、要確認3（第14条 損害賠償 上限なし[引用]…）。期限まで4営業日のため「至急理由」を入力してください。
5. U: 11/10着手のため → A: 法務へ依頼下書き作成（所見表は「AI予備抽出・未確認」表記）。

---

## 6. NDA締結依頼

**Thực tế:** kinh doanh cần ký NDA trước buổi họp. Dữ liệu vào: tên pháp nhân đối tác, địa chỉ, người đại diện, mục đích, một chiều/hai chiều, thời hạn, mẫu của bên nào. Kết quả: NDA từ mẫu công ty rồi gửi ký điện tử. Nếu dùng mẫu của đối tác thì chuyển sang luồng 契約書レビュー. Hay sai: sai tên pháp nhân/đại diện, chưa check 反社, chọn một chiều khi thực tế hai bên cùng trao đổi.

```yaml
process: nda_request
fields:
  counterparty: {type: ref, master: live.vendor_db, create_if_missing: candidate}
  rep_name: {type: text, required: true}
  purpose: {type: text, required: true}
  direction: {type: enum, values: [片務_開示, 片務_受領, 双務]}
  term_years: {type: int, default: 3}
  template_owner: {type: enum, values: [自社, 相手方]}
rules:
  - advise: "direction != '双務' and kw_any(purpose, ['共同','相互','提携'])"
  - constraint: "1 <= term_years <= 5"
  - gate: "not counterparty.antisocial_checked_within(365)"
    then: {task: 反社チェック, actor: group.legal}
transitions:                                       # ➕
  - when: "template_owner == '相手方'"
    to: contract_review_request
    map: {counterparty: counterparty, contract_type: "'NDA'", contract_file: ask}
generate: {template: docs/nda_{direction}.docx, when: "template_owner == '自社'"}  # ✅ generate document
connectors:
  esign: {kind: rest, mode: write, confirm: human}   # ➕ クラウドサイン等
```

- ✅ thu thập, rule, sinh tài liệu từ mẫu.
- ➕ `transitions` sang quy trình khác có ánh xạ trường, connector ký điện tử, cổng "tác vụ người làm" (反社チェック).
- ✋ gửi ký điện tử và phê duyệt con dấu: chỉ thực hiện khi người bấm.

**Hội thoại mẫu**
1. U: 来週XYZ社と打合せ。NDA結びたい
2. A: XYZ社はマスタに2件あります: [XYZ株式会社(東京)][XYZ Japan合同会社]
3. U: 東京の方。相互に技術情報を出し合う
4. A: 双務・3年・自社ひな形で作成します。代表者名は？ 反社チェックが期限切れのため、法務にタスクを起票します。
5. U: 相手方のひな形が来てる → A: 契約書レビュー依頼に切り替えます（相手方・種別を引き継ぎ）。ファイルを添付してください。

---

## Tổng hợp

### (a) Thiếu / thừa

| Khái niệm | Đánh giá | Gặp ở |
|---|---|---|
| Kết thúc bằng câu trả lời (không ra hồ sơ) | **Thiếu** | 1 |
| Approver tính từ dữ liệu tổ chức, duyệt song song/có điều kiện | **Thiếu một phần**: "người duyệt khai báo bằng dữ liệu" chưa đủ | 2, 5 |
| Timer/SLA, lịch ngày làm việc | **Thiếu** | 2, 3, 5 |
| Review tài liệu dài theo checklist | **Thiếu**: extract-from-document hiện chỉ rút trường, không chạy được N điểm kiểm tra | 5 |
| Chuyển/sinh quy trình khác, ánh xạ trường | **Thiếu** (vòng 2 chỉ nói "hồ sơ con") | 1→2, 6→5 |
| Phân quyền xem case (`visibility`) | **Thiếu**: hợp đồng, khiếu nại có thông tin cá nhân | 3, 5 |
| Tác vụ giao cho người (反社チェック, 情シス実施) khác với "duyệt" | **Thiếu** | 2, 6 |
| `actor_mode` (người chat là ai: chính người có nhu cầu hay operator nhập thay) | **Thiếu** | 3 |
| Lint cụm từ cấm cho văn bản sinh ra | **Thiếu** (nhỏ) | 3 |
| `match` (tìm & lọc) | **Thừa** với 6 quy trình này | — |
| `call tool` và `lookup` live | **Trùng**: gộp thành connector có `mode: read/write`; write luôn qua người bấm | 1, 4, 6 |
| Stage tự do cho mỗi Case | **Thừa**: lifecycle cố định + danh sách bước duyệt là đủ | tất cả |

### (b) Đề xuất sửa metamodel

1. **`outcomes` + case nhẹ.** Mọi hội thoại đều tạo 1 case với `outcome ∈ {answered, submitted, escalated, transferred, abandoned}`. Bước `answer` trả về `{found, score, cites}` để rule dùng được, kèm nút "解決しましたか" sinh event. Như vậy không cần khái niệm riêng "hội thoại không có hồ sơ", và đo được tỉ lệ tự giải quyết.
2. **Capability `review` (checklist × tài liệu).** Code tách tài liệu theo đơn vị (条/heading/trang, giữ vị trí). Checklist là một master Excel (id, quan điểm, tiêu chuẩn của công ty, áp dụng cho vị trí nào, mức quan trọng). Với mỗi mục: BM25 trong tài liệu lấy top-k đoạn, LLM 20B phân loại trong enum kèm trích dẫn, code kiểm tra trích dẫn có thật trong tài liệu. Kết quả: nhóm lặp `findings[]` luôn `candidate`, không có kết luận tổng "OK", kèm báo cáo độ phủ (mục nào không tìm thấy đoạn).
3. **`timers`/`sla` khai báo được.** Gồm `start` (event), `target` (biểu thức), `pause_when`, `on_breach`. Thêm hàm `add_business_days/hours` đọc master ngày nghỉ. Trong PoC chỉ tính và hiển thị hạn; scheduler chạy nền là phần runtime mới duy nhất và để sau PoC.
4. **`transitions`.** Gồm `when`, `to`, `map` (ánh xạ trường, giá trị còn thiếu thì đánh dấu `ask`), quan hệ cha–con giữa các case. Router giữa hội thoại phải đề xuất chuyển và người dùng xác nhận.
5. **`approval` là danh sách bước.** Mỗi bước có `who` (biểu thức trên directory/master), `mode: serial|parallel`, `when`, `kind: approve|task`. Directory (cấp trên, nhóm) là data source chuẩn của lớp "người dùng hiện tại".
6. **Thuộc tính chung cho case:** `visibility`, `actor_mode`; ngoài ra `outputs.*.lint` cho văn bản.

### (c) Domain chứng minh cho PoC: **IT問い合わせ**, phương án dự phòng là NDA

- **Khác hình dạng so với 見積:** gồm answer → classify → collect → ticket. Nếu engine chạy được cả 見積 lẫn helpdesk chỉ bằng config thì luận điểm "một agent cho mọi domain" đứng vững. Còn 返品 thì quá giống 見積 nên không chứng minh được gì thêm.
- **Chỉ buộc làm 1 thay đổi metamodel** (`outcomes`). Thay đổi này là bắt buộc dù sao: domain nào cũng có câu hỏi kết thúc bằng câu trả lời. Phần RAG trích dẫn tái dùng được bài học từ AI-Callnext.
- **Dữ liệu dễ lấy, rủi ro thấp:** FAQ 情シス có sẵn, người dùng là nhân viên nội bộ (khớp giả định), ticket có thể xuất ra JSON/CSV mà không cần connector thật.
- **Không chọn クレーム** (cảm xúc, khách ngoài, SLA chạy nền) hay **契約書レビュー** (tài liệu dài, 20B dễ bịa, rủi ro 弁護士法): demo hấp dẫn nhưng khó xong trong 5 ngày.
- **Nếu còn sức:** làm thêm NDA để chứng minh `generate` + `transitions` (NDA → 契約書レビュー mới chỉ tạo phiếu, chưa chạy `review`).
