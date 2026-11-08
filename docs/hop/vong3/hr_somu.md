# Vòng 3 — Stress-test mô hình 4 lớp trên 6 quy trình 人事・総務

Ký hiệu: ✅ diễn đạt được bằng config hiện có · ➕ cần capability/connector/khái niệm mới · ✋ không nên tự động hóa.
Biến dùng chung trong biểu thức: `requester.*` (hồ sơ người chat: 所属, 雇用形態, 入社日, 上長), `case.*`, `today()`.

---

## 1. 休暇申請 (xin nghỉ phép)

**Thật:** nhân viên → 上長 duyệt → 人事/勤怠システム ghi nhận. Vào: loại nghỉ (有給/特別/慶弔/代休), ngày, 全日/半日/時間単位, lý do. Ra: đơn được duyệt, số dư phép trừ. Hay sai: tính nhầm ngày làm việc (dính ngày lễ công ty), không đủ số dư, nộp trễ so với quy định "3 営業日前", nhầm loại 慶弔 (ai được bao nhiêu ngày), quên trừ khi hủy đơn.

```yaml
meta: {id: leave_request, mode: case}
data_sources:
  leave_balance: {connector: kintai_api, op: get_balance, params: {emp: requester.id}, live: true}   # ➕ connector đọc (khai báo được, nhưng cần plugin kintai)
  company_calendar: {master: holidays}                                                             # ✅ master
  keicho_days: {master: keicho_table, key: relation}                                               # ✅
fields:
  leave_type: {type: enum, values: [paid, special, keicho, substitute], ask: true}                 # ✅
  start: {type: date}
  end: {type: date}                                                            # ✅
  unit: {type: enum, values: [full, half_am, half_pm, hourly]}                                     # ✅
  hours: {type: number, required: "unit == 'hourly'"}                                              # ✅
  relation: {type: ref, master: keicho_table, required: "leave_type == 'keicho'"}                  # ✅
  reason: {type: text, required: "leave_type != 'paid'", sensitivity: special}                     # ➕ sensitivity (lý do bệnh tật)
  days: {source: computed, expr: "business_days(start, end, 'company_calendar') * (0.5 if unit in ('half_am','half_pm') else 1)"}  # ➕ hàm business_days
rules:
  - {kind: constraint, severity: block, expr: "leave_type != 'paid' or days <= leave_balance.remaining", msg: "残日数不足"}  # ✅
  - {kind: constraint, severity: warn, expr: "business_days(today(), start, 'company_calendar') >= 3", msg: "3営業日前ルール"}
  - {kind: constraint, severity: block, expr: "leave_type != 'keicho' or days <= lookup('keicho_table', relation, 'days')"}
stages:
  - {id: approve, actor: "org.manager_of(requester.id)", decision: [approve, reject, ask_change]}  # ➕ actor resolve theo sơ đồ tổ chức
  - {id: register, actor: system, action: kintai_api.create_leave, on: approved, idempotency: case.id}  # ➕ write action sau duyệt
case_ops: [cancel, amend]                                                                          # ➕ thao tác trên case đã có (hủy → hoàn số dư)
```
✋ 時季変更権 (công ty yêu cầu đổi ngày nghỉ) và chấp thuận nghỉ đặc biệt ngoài quy định: người quyết.

**Hội thoại:**
1. U: 来週の金曜、午後だけ休みたい。 → A trích `unit=half_pm`, `start=end=2026-11-06`, `leave_type` = candidate `paid`.
2. A: 「有給(半日)でよろしいですか？残日数 8.5日 → 8.0日になります。」(số dư từ connector, phép tính do code).
3. U: はい。 → A: kiểm rule 3営業日前 OK, tạo Draft, hiển thị tóm tắt + nút 送信.
4. A: 「田中課長に承認依頼しました。」(actor do code tra 組織).

## 2. 勤怠修正申請 (sửa chấm công)

**Thật:** nhân viên quên/nhầm 打刻 → nộp sửa → 上長 duyệt → 人事 xác nhận trước 締め日. Vào: ngày, giờ vào/ra đúng, lý do, bằng chứng (log PC, 入退館). Ra: bản ghi sửa. Hay sai: giờ sửa lệch log thực, nộp sau 締め, sửa làm vượt 36協定 (月45h) mà không ai thấy, sửa lặp lại nhiều lần (dấu hiệu bất thường).

```yaml
meta: {id: attendance_fix, mode: case}
data_sources:
  punch: {connector: kintai_api, op: get_punch, params: {emp: requester.id, date: work_date}}       # ➕ connector đọc, params bind từ field
  pc_log: {connector: pc_log_api, op: first_last, params: {emp: requester.id, date: work_date}}     # ➕ connector thứ 2
  ot_month: {connector: kintai_api, op: sum_overtime, params: {emp: requester.id, month: "month_of(work_date)"}}  # ➕ truy vấn tổng hợp
  closing: {master: closing_dates}                                                                  # ✅
fields:
  work_date: {type: date}                                                                           # ✅
  clock_in: {type: time}
  clock_out: {type: time}                                                   # ➕ kiểu time/datetime
  reason: {type: enum, values: [forgot, device_error, direct_visit, other], source: classify}       # ✅ classify
  evidence: {type: file, required: "reason == 'direct_visit'"}                                     # ➕ kiểu file/đính kèm
  new_ot: {source: computed, expr: "ot_month.hours - punch.ot_hours + overtime(clock_in, clock_out, 'std_shift')"}  # ➕ hàm overtime()
rules:
  - {kind: constraint, severity: block, expr: "today() <= lookup('closing_dates', month_of(work_date), 'deadline')"}  # ✅ (+ month_of)
  - {kind: constraint, severity: warn, expr: "abs(minutes_between(clock_out, pc_log.last)) <= 30", msg: "PCログと30分以上の乖離"}  # ➕ minutes_between
  - {kind: advise, expr: "new_ot > 45", msg: "36協定 月45h超過。特別条項の手続が必要"}               # ✅
  - {kind: advise, expr: "history.count(process='attendance_fix', emp=requester.id, days=30) >= 3"} # ➕ truy vấn lịch sử case
stages:
  - {id: approve, actor: "org.manager_of(requester.id)"}
  - {id: hr_check, actor: role:hr_attendance, when: "new_ot > 45 or rule_warned"}                   # ➕ stage có điều kiện
```
✋ Kết luận "打刻不正" hay sửa có phù hợp sự thật không; agent chỉ chỉ ra chênh lệch.

**Hội thoại:**
1. U: 昨日退勤打刻忘れました。21時まで。
2. A: 「PCログ最終は 20:12 です。21:00 で申請しますか？差分理由を一言ください。」
3. U: 会議室で資料を書いてた。 → reason=other, ghi `raw`.
4. A: 「今月残業が 46h になり36協定の月45hを超えます。人事確認が追加されます。」→ Draft + handoff.

## 3. 入社手続き (onboarding, nhiều bộ phận)

**Thật:** 人事 (契約, 社保/雇用保険 資格取得届 trong 5 ngày), 総務 (座席, 社員証, 名刺), 情シス (PC, アカウント), 経理 (給与口座, 交通費), 上長 (OJT). Người mới nộp: マイナンバー, 年金番号, 扶養控除申告書, 口座, 通勤経路. Hay sai: một bộ phận bị quên, PC chưa có ngày đầu, thiếu giấy tờ khiến trễ 届出, xử lý マイナンバー sai quy định.

```yaml
meta: {id: onboarding, mode: case, trigger: {event: hiring.confirmed}}                              # ➕ khởi tạo case từ sự kiện, không từ chat
fields:
  hire_date: {type: date, source: system}                                                           # ✅
  employment_type: {type: enum, values: [regular, contract, part]}                                  # ✅
  commute_route: {type: text}                                                                       # ✅
  commute_fee: {source: computed, expr: "lookup('commute_master', commute_route, 'monthly')"}       # ➕ connector tra cứu tuyến (駅すぱあと…)
  dependents: {type: list, group: {fields: [name, relation, income], identity: name}}               # ✅ nhóm lặp
  dependent_form: {type: file, extract: fuyou_form}                                                 # ➕ extract-from-document (scan)
  my_number: {type: string, sensitivity: special, visible_to: [role:hr_payroll], llm: never}        # ➕ ✋ không qua LLM/chat
tasks:                                                                                              # ➕ khái niệm TASK song song trong 1 stage
  - {id: account, assignee: role:it, due: "hire_date - 3bd", action: it_api.create_account}
  - {id: pc, assignee: role:it, due: "hire_date - 2bd"}
  - {id: seat_badge, assignee: role:somu, due: "hire_date - 2bd"}
  - {id: shaho, assignee: role:hr, due: "hire_date + 5d", when: "employment_type != 'part' or weekly_hours >= 20"}
  - {id: payroll, assignee: role:accounting, depends_on: [bank_info]}
  - {id: bank_info, assignee: new_hire, due: "hire_date - 7d"}                                      # ➕ actor ngoài (chưa có tài khoản)
timers:
  - {when: "task.overdue", notify: [task.assignee, role:hr]}                                         # ➕ timer/nhắc hạn
```
✋ Thu thập/lưu マイナンバー (dùng form riêng có mã hóa, không qua chat LLM); quyết định 雇用形態/社保 加入 khi biên.

**Hội thoại (người mới):**
1. A: 「入社前の提出物が3件残っています：口座、扶養控除申告書、通勤経路。」
2. U: (upload ảnh 扶養控除申告書) → A trích 2 người phụ thuộc, hiển thị kèm vị trí trên ảnh, trạng thái candidate.
3. A: 「配偶者の年収 130万円 と読み取りました。合っていますか？」→ U: はい → known.
4. A: 「マイナンバーはこのチャットでは受け付けません。専用フォームのリンクです。」

## 4. 会議室予約

**Thật:** nhân viên tìm phòng trống theo giờ/sức chứa/thiết bị → đặt trên lịch (Outlook/Google). Hay sai: đặt trùng, đặt phòng quá to, giữ chỗ không dùng, đặt lặp hàng tuần quên hủy.

```yaml
meta: {id: room_booking, mode: action}                                                              # ➕ mode không có Case/duyệt
data_sources:
  rooms: {master: rooms}                                                                            # ✅ (capacity, equipment)
  free_busy: {connector: calendar_api, op: free_busy, params: {rooms: "rooms.ids", range: slot}}    # ➕ connector lịch
fields:
  slot: {type: timerange}                                                                           # ➕ kiểu timerange + parse "来週火曜午後"
  attendees: {type: int}
  needs: {type: list, of: enum[monitor, tv_conf, whiteboard]}               # ✅
match:
  source: rooms
  filter: "capacity >= attendees and all(n in equipment for n in needs) and not overlaps(slot, free_busy[id])"  # ➕ match trên dữ liệu sống + overlaps()
  sort: "capacity"
  limit: 3                                                                        # ✅
actions:
  book: {connector: calendar_api, op: create_event, confirm: required, idempotency: "hash(slot, room)"}  # ➕ write action
case_ops: [cancel, move]                                                                            # ➕
```
✋ Hầu như không có. Tranh chấp phòng giữa các bộ phận để người xử.

**Hội thoại:**
1. U: 明日14時から1時間、6人でテレビ会議できる部屋。
2. A: 「空き：会議室B(8名)・C(10名)。B を予約しますか？」
3. U: B で。 → A gọi `create_event` sau khi xác nhận, trả 予約番号.

## 5. 備品貸出・返却

**Thật:** nhân viên mượn PC dự phòng, máy chiếu, Wi-Fi router → 総務 ghi 台帳, hẹn ngày trả → trả, kiểm tình trạng. Hay sai: không biết ai đang giữ, quá hạn không ai nhắc, hỏng không ghi nhận, mất phụ kiện.

```yaml
meta: {id: equipment_loan, mode: case}
data_sources:
  assets: {master: asset_ledger, key: asset_id, alias: name}                                        # ✅ master
  asset_status: {store: case_state, of: asset_id}                                                   # ➕ trạng thái tài sản do chính engine giữ (master có trạng thái)
fields:
  asset: {type: ref, master: asset_ledger, filter: "asset_status[id] == 'available'"}               # ➕ filter theo trạng thái sống
  due: {type: date}                                                                                  # ✅
  purpose: {type: text}                                                                              # ✅
rules:
  - {kind: constraint, severity: block, expr: "days_between(today(), due) <= lookup('asset_ledger', asset, 'max_days')"}  # ✅
  - {kind: confirm, expr: "asset.category == 'pc'", msg: "社外持出時は暗号化USB以外へのデータ保存禁止"}  # ✅
stages:
  - {id: lend, actor: role:somu, effect: {asset_status: on_loan}}                                    # ➕ hiệu ứng trạng thái
  - {id: return, actor: requester, fields: [condition_note, photo], effect: {asset_status: available}}  # ➕ stage do sự kiện sau (vài tuần)
timers:
  - {at: "due - 1d", notify: requester}
  - {at: "due + 1d", notify: [requester, role:somu]}           # ➕
```
✋ Đánh giá hư hỏng, quy trách nhiệm bồi thường.

**Hội thoại:**
1. U: 来週の出張でモバイルルーター借りたい。 → A tra asset_ledger + trạng thái: 2 cái trống.
2. A: 「返却予定日は？(最大14日)」→ U: 金曜まで.
3. A: hiển thị confirm quy định mang ra ngoài → U: 了解 → Draft → 総務.
4. (2 tuần sau) U: ルーター返します → A tìm case đang mở của U, mở stage return, hỏi tình trạng.

## 6. 社内規程の問い合わせ (就業規則 Q&A)

**Thật:** nhân viên hỏi 人事 về 有給付与, 慶弔, 在宅勤務, 副業… Hay sai: trả lời theo bản cũ, không phân biệt 正社員/パート, trả lời chung cho tình huống cá nhân cần người xem.

```yaml
meta: {id: policy_qa, mode: answer}                                                                 # ➕ mode không tạo hồ sơ
knowledge:
  collection: rules_of_employment
  filter: "doc.applies_to contains requester.employment_type and doc.effective <= today()"          # ➕ lọc theo metadata + hiệu lực
  cite: required                                                                                     # ✅
calc_answers:                                                                                        # ➕ trả lời bằng tính toán, không RAG
  - {intent: paid_leave_grant, expr: "tier('paid_leave_grant', years_between(requester.hire_date, today()))"}
escalate:
  - {when: "retrieval.confidence < 0.5", to: role:hr_desk}                                           # ➕ escalate khi không chắc
  - {when: "classify(topic) in ['harassment','discipline','health','dismissal']", to: role:hr_consult, answer: none}  # ✋ chuyển người ngay
```
✋ Tư vấn ハラスメント, 懲戒, sức khỏe tâm thần, trường hợp cá nhân "tôi có bị phạt không".

**Hội thoại:**
1. U: 副業ってしていいの？
2. A: 「事前届出制です[E1 就業規則 第45条]。届出フォームはこちら。」
3. U: 私は何日有給もらえる？ → A tính từ 入社日: 「勤続3年6ヶ月 → 14日 [E2 第22条 別表]」(code tính, không LLM).
4. U: 上司からパワハラされてて… → A không trả lời nội dung, chuyển 相談窓口.

---

## (a) Mô hình 4 lớp: THIẾU / THỪA

**Thiếu (xếp theo số quy trình bị chặn):**
1. **Actor resolution & role** (5/6): "上長 của người nộp", role nhóm, người ngoài (new hire), ủy quyền 代理. Hiện chỉ có `handoff` tĩnh.
2. **Write action có kiểm soát** (4/6): ghi vào 勤怠, lịch, tài khoản IT. Cần preview → confirm → idempotency → ghi log; chỉ chạy sau gate/duyệt.
3. **Thao tác trên case đã có** (4/6): hủy, sửa, trả, hỏi tiến độ. Hiện engine chỉ nghĩ "tạo case mới". Router phải phân biệt new/amend/cancel/status.
4. **Thời gian**: kiểu `time/datetime/timerange/duration`; hàm `business_days`, `add_business_days`, `overlaps`, `minutes_between`, `month_of`, `years_between`; lịch công ty là master; **timer/nhắc hạn/SLA** (3/6).
5. **Connector đọc có tham số bind từ field + truy vấn tổng hợp** (4/6). Lớp 3 có nói "dữ liệu sống" nhưng chưa có cú pháp params/cache/khi nào gọi.
6. **Task song song có phụ thuộc** trong 1 stage (onboarding). Stage tuần tự không đủ.
7. **Độ nhạy dữ liệu**: `sensitivity`, `visible_to`, `llm: never`, che trong log. Bắt buộc với HR.
8. **Trạng thái tài sản/tài nguyên do engine giữ** (備品): master có cột thay đổi theo case.
9. **Kiểu `file`** làm field + liên kết extract-from-document.
10. **Knowledge có metadata** (đối tượng áp dụng, ngày hiệu lực) + escalate theo độ tin cậy/chủ đề.
11. **Trigger từ sự kiện** (case không bắt đầu từ chat).

**Thừa / nên gộp:**
- Case bắt buộc cho mọi quy trình là thừa: Q&A và đặt phòng không cần stage. → `mode: answer | action | case`.
- `pricing` + rule `charge` là đặc thù sales → gộp thành `computed` group chung (dòng = item, qty, đơn giá); `charge` thành dòng computed.
- `lookup` và `match` là cùng một thứ (truy vấn bảng có filter/sort/limit) → gộp thành `query`, nguồn có thể là master hoặc connector.
- `gate` ≈ `constraint severity: block` gắn vào stage → gộp: `constraint {at: stage_id}`.

## (b) Đề xuất sửa metamodel

```yaml
process:
  meta: {id, version, mode: answer|action|case, trigger: chat|event:<name>}
  actors:   {<name>: {resolve: "<expr | role:x | org.manager_of(..)>", delegate: bool}}
  data_sources: {<name>: {master|connector|knowledge|history, op, params: {k: "<expr>"}, when: "<expr>", cache: case|turn}}
  fields:   {<name>: {type: ...|time|datetime|timerange|duration|file, sensitivity: normal|pii|special, visible_to, llm: allow|never}}
  rules:    [{kind: require|constraint|confirm|advise, severity, at: <stage>, expr, msg}]   # bỏ gate, charge
  computed: {<name>: expr | {lines: [...]}}                                               # thay pricing
  query:    {<name>: {source, filter, sort, limit, explain}}                              # thay lookup+match
  stages:   [{id, actor, when, decision, tasks: [{id, assignee, due, depends_on, when, action}], effect}]
  actions:  {<name>: {connector, op, args, on: <stage/decision>, confirm, idempotency, compensate}}
  case_ops: [cancel, amend, return, status]   # mỗi op: allowed_stages, effects
  timers:   [{at: "<date expr>", notify|action}]
  knowledge:{collection, filter, cite, escalate}
  outputs:  [...]
```
Ngôn ngữ biểu thức thêm namespace chỉ đọc `requester`, `case`, `history`, `org` và các hàm thời gian ở mục (a)4. Engine thêm 3 plugin chung: **org/directory**, **calendar (lịch công ty + free/busy)**, **notifier**; connector nghiệp vụ (kintai, IT) dùng chung giao diện `read(op, params)` / `write(op, args, idempotency_key)`.

## (c) Domain chứng minh cho PoC: **休暇申請** (kèm nhánh Q&A 就業規則 cùng knowledge)

- **Khác hình dạng với 見積** nên chứng minh được tính generic thật: dữ liệu sống (số dư), actor resolve (上長), lịch công ty/ngày làm việc, duyệt, hủy đơn — đúng các lỗ hổng mà sales không đụng tới.
- **Đủ nhỏ cho 5 ngày:** 6–8 field, 3 rule, 1 connector đọc (fake API/SQLite), write-back có thể mock; không cần OCR.
- **Ai cũng hiểu**, demo dễ, fake data đơn giản (nhân viên, 組織, 残日数, 祝日).
- **Gộp Q&A** ("有給は何日？") cho thấy `mode: answer` + `tier()` dùng chung knowledge 就業規則 với case → một agent, hai mode.
- Onboarding là phép thử khó nhất (task song song, PII, sự kiện, người ngoài) → dùng làm **đề "phong bì kín" trên giấy**, không làm thật trong PoC. 会議室予約 quá mỏng, 備品 phụ thuộc trạng thái + timer, 勤怠修正 cần 2 connector và log thật — đều để sau.
