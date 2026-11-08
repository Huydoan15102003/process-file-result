# Vòng 2 — Phản biện (devil's advocate)

Tóm lại: vòng 1 mô tả rất kỹ **một form 見積 có rule**, rồi gọi đó là generic. Khối lượng việc được đề xuất gấp khoảng 4 lần sức của 5 ngày. Dưới đây là những chỗ sẽ gãy.

## 1. "Generic giả": schema chỉ hợp với 見積

**Đã hardcode ngầm:**
- **Pricing = đơn giá master × qty** (Dev `lines: {item, qty}`, BA K7). Mảng 賃貸 thì 敷金 = n×家賃, nhưng 家賃 nằm ở *dòng căn hộ* chứ không ở bảng sản phẩm. 仲介手数料 = min(家賃×1.1, trần), 保証会社 = 50% có mức tối thiểu. License 勤怠 tính theo bậc. Ngoài ra chưa có thuế và làm tròn. → Mỗi dòng cần `amount: <biểu thức>`, không phải `item×qty`.
- **Hai ngôn ngữ rule:** Dev dùng Python con (ast), AI/Data sinh JSON Logic. Input sinh ra thứ mà Engine không đọc được. Phải chọn một.
- **5 kind** (constraint/require/confirm/advise/gate) không có `filter/match`. Vậy là 2/3 mảng kinh doanh (BĐS mua, PC bán) không phục vụ được. PM cắt matching nhưng demo WOW 2 lại là 「1LDK、12万円、ペット可」→ 初期費用概算書. Chưa chọn căn thì lấy 家賃 đâu ra mà tính? Thực chất WOW 2 cần matching.
- **Nhóm lặp chỉ một cấp.** Trường hợp 拠点 × sản phẩm (田中: "thêm 名古屋 và camera 4台") không biểu diễn được, vì `category` chỉ là một enum.
- **Vòng đời một phát:** draft → confirmed → handed_off. Sửa PC lại là quy trình nhiều bước có nhiều actor.

**Thử ném 5 quy trình không có trong ví dụ:**

| Quy trình | Gãy ở đâu |
|---|---|
| 休暇申請 | Số ngày phép còn lại là dữ liệu **theo người dùng, thay đổi liên tục**, không phải master tĩnh. Cần lịch 営業日 và cần kiểm tra trùng với đơn khác (truy vấn CaseStore). Người duyệt lấy theo sơ đồ tổ chức. |
| 経費精算 | Số tiền đến từ **biên lai (OCR)** chứ không từ master, nên "giá chỉ từ master" không áp được. Rule kiểu 交際費 ≤5,000円/人 cần số người tham dự trên từng dòng. Thuế 8%/10% tách riêng. Trường kiểu `file` chỉ BA có, Dev không có. |
| 購買依頼 | Ngưỡng duyệt theo số tiền, quy định 3社見積 khi >50万 nên cần đính kèm. Vendor là master mở. |
| IT問い合わせ | Đây không phải điền form. 70% kết thúc bằng việc **trả lời từ KB**, không tạo hồ sơ nào. Planner "hỏi thiếu → xác nhận → export" sẽ ép mọi lượt thành form. |
| 会議室予約 | Phải tra **phòng trống realtime** và ghi đặt phòng. Không đề xuất nào có khái niệm tool/action. |

Nhìn chung, thiết kế đang giả định "một người điền một tài liệu, đối chiếu master tĩnh, tính tiền bằng đơn giá × số lượng". Còn thiếu 4 primitive: **biểu thức amount, truy vấn dữ liệu động/tool, outcome "chỉ trả lời", người duyệt khai báo bằng dữ liệu**.

## 2. Over-engineering: ước lượng thật

| Hạng mục vòng 1 | Ước lượng thật (person-day) |
|---|---|
| Dev: loader + lint + evaluator ast + logic 3 trị + events fold + planner + pricing + resolver (jaconv, rapidfuzz) + adapter + API + UI + Excel có công thức + record/replay (tự nhận "2 ngày") | 7–9 |
| AI/Data: tách bảng theo thành phần liên thông, header nhiều tầng, R1C1, inclusion dependency, recalc bằng LibreOffice, CSV/JSON/DB, 3 OCR engine + VLM đối chiếu, trích rule + test biên, 8 file fake có gold, TEDS/IoU | 15–20 |
| UI/UX: viewer ô/bbox, hàng đợi "Cần xem", sửa inline, diff, sandbox chat có cột "vì sao", lưu ca test | 6–8 |
| PM: 3 WOW + bảng chỉ số; BA: 6 trạng thái, 9 AC | 3–4 |
| **Tổng** | **~31–41**, trong khi sức thật là 3 người × 5 ngày = 15, trừ thiết kế và demo còn **khoảng 9–10** |

**Đề xuất cắt:**
- Bỏ events-fold: lưu state cộng log append là đủ.
- Bỏ record/replay framework: một dict cache là đủ.
- Bỏ resolver nhiều tầng: NFKC + alias + rapidfuzz.
- Excel: **admin tự chọn vùng bảng** thay cho tự dò bảng. Chỉ làm merge, công thức/cache và ※. Bỏ R1C1, FK suy luận, CSV/JSON/DB (ghi vào đề xuất là "tầm thường, làm sau").
- OCR/ảnh: chạy 1 engine trên 1 trang, viết báo cáo, không đưa vào luồng.
- UI: nguồn hiện dạng text `価格表.xlsx!価格!C5`, không highlight lưới. Màn admin chỉ cần bảng sửa được cộng ô YAML.
- WOW 2 thêm domain có bấm giờ: quay trước, không chạy live.

## 3. LLM local: hỏng kiểu gì

- **JSON:** constrained decoding sửa được cú pháp, không sửa được ngữ nghĩa. Cần thử ngay ngày 1 xem gpt-oss (harmony) cộng guided JSON trên đúng server đang dùng có ổn không.
- **Mâu thuẫn trong thiết kế Dev:** enum `path` chỉ chứa "trường đang chờ", nhưng lại hứa "extract nhận mọi trường". Câu "thêm 名古屋" cần *tạo item mới*, mà path đó không nằm trong enum nên **mất dữ liệu đúng tình huống khó nhất**. Ngoài ra thiếu intent `remove` ("大阪はなしで").
- **Kiểm tra quote là chuỗi con** làm hỏng giá trị suy ra:
  - 「大阪も同じで」 và 「両拠点ともLANあり」 (một quote cho nhiều item).
  - 「各拠点2台」 và 「1台ずつ」 (phân phối cho nhiều item).
  - 「二台」 cần chuyển số kanji, 「2〜3台」 là khoảng, 「十数台」 là ước lượng.
  - Ngày như 来月中旬, 年内.
  - → Cần trạng thái **`raw`**: giữ nguyên văn, chưa parse được thì hỏi lại. Không ép thành số.
- **Fallback regex quét alias** dễ khớp nhầm, ví dụ 「A」 trong 「Aビル」 bị hiểu thành Aプラン.
- **Khớp item theo tên:** 「本社」, 「東京」 và 「東京本社」 là cùng một nơi. Cần alias cho item.
- **Render tự do bằng LLM** sẽ bịa số ("月額12,000円です") hoặc làm rơi lựa chọn. Số, mã rule và lựa chọn phải lấy từ template. Kính ngữ dài dòng làm chậm cả đọc lẫn sinh token.
- **Độ trễ:** router + extract (+retry) + RAG + render là 3–5 lần gọi. Model reasoning cỡ 120B mất khoảng 4–8 giây mỗi lần, cộng lại 15–30 giây/lượt, vượt xa mục tiêu p50 <10 giây.
- **Context nhỏ** thì ổn định, nhưng mất các tham chiếu kiểu 「さっきの」, 「それ」. Nên kèm 2 lượt gần nhất.
- **Chịu được:** code chọn câu hỏi, schema sinh theo từng lượt, giá do code tính, có trạng thái unknown.
- **Không chịu được:** render tự do, LLM viết biểu thức rule tham chiếu field id, nhiều lần gọi mỗi lượt.

## 4. Input: chỗ "demo đẹp, thật thì hỏng"

- **Vòng tròn:** người viết parser cũng là người tạo Excel fake, nên parser chắc chắn qua. Excel thật có những thứ như:
  - màu đỏ nghĩa là "ngừng bán", giá bị gạch ngang;
  - ô giá ghi 「別途」, 「要相談」, 「オープン価格」;
  - nhiều cột theo hạng khách hoặc ngày hiệu lực, sheet ẩn chứa giá cũ;
  - mã gõ nhầm 「FACE-OO1」;
  - **ảnh chụp bảng dán thẳng vào Excel**.
- **Phân loại master / rule / knowledge là taxonomy mờ.** Một bảng giá có dòng ※ thuộc cả ba loại. AI chỉ nên gợi ý, admin chọn.
- **Trích rule:** quote đúng nguyên văn nhưng logic có thể ngược (まで vs 未満, 以上 vs 超). Test biên do *chính LLM đó* sinh ra chỉ chứng minh rule nhất quán với chính nó, không chứng minh rule đúng. Câu diễn giải ngược cho admin đọc phải **do code sinh từ AST**, không để LLM viết. Rule thật đầy 「原則」, 「目安」, 「ただし」, nên dự kiến hơn 50% không máy hoá được. Hãy báo đúng con số đó.
- **Con gà – quả trứng:** rule tham chiếu field id, mà field lại được suy ra từ chính tài liệu đó. LLM cũng sẽ biến *thuộc tính master* (間取り, 築年数) thành *trường hỏi user*.
- **Chỉ số đo trên gold tự tạo** là con số lạc quan, phải ghi rõ trong báo cáo.

## 5. Chỗ khiến sales bỏ không dùng

- **1 câu hỏi/lượt (AC7) × 15 giây × 8 lượt** là khoảng 2–3 phút ngồi chờ, lâu hơn tự điền template Excel. Nên cho dán cả email của khách, agent trích hết một lần rồi đưa **một checklist các chỗ còn thiếu** để trả lời gộp.
- **PoE `allow_unknown: false` chặn ready.** Khách chưa biết thì sales không gửi được. Thực tế phải gửi kèm danh sách 要確認, và 営業支援センター cũng muốn đúng điều đó. Chỉ chặn `confirmed`, không chặn handoff có cờ.
- **Badge 「R001」** vô nghĩa với sales. Hiện câu lỗi và cách sửa, mã rule để trong tooltip.
- **Hỏi 住所 từng 拠点** ngay ở bước 概算 là thừa. Nên để sau, tuỳ chọn.
- **Panel 11 trường cộng 6 trường/拠点** nhìn y như cái form họ đang ghét.

## 6. Kết luận: 7 khuyến nghị bắt buộc

1. **Một ngôn ngữ biểu thức duy nhất** (Python con) cho `required`, rule, `qty` **và `amount`**, kèm `lookup` trên mọi bảng, kể cả bảng căn hộ. Bỏ JSON Logic.
2. **Khai báo 4 primitive còn thiếu** trong spec: amount expr, `query`/tool dữ liệu động, outcome "answer-only", approver. PoC chỉ cần làm `query` dạng lọc số trên bảng. Phần còn lại ghi rõ "chưa hỗ trợ" thay vì giả vờ generic.
3. **Mỗi lượt 1 lần gọi LLM ở happy path.** Câu hỏi render bằng template, router chỉ chạy ở lượt 0. Benchmark ngày 1 với khoảng 20 câu bẫy: 二台, 各2台, 1台ずつ, 大阪も同じ, 来月中旬, 名古屋追加, 大阪削除.
4. **Thêm trạng thái `raw` và handoff kèm 要確認.** Unknown chỉ chặn 確認済み.
5. **Input do admin dẫn dắt:** người chọn vùng bảng và loại, parser tất định, LLM chỉ map header và soạn nháp rule, diễn giải rule do code sinh. **Xin ngay 1 file Excel thật (ẩn danh)** của công ty.
6. **Cắt về khoảng 10 person-day** theo mục 2. OCR/ảnh chỉ còn là báo cáo thử nghiệm.
7. **Domain thứ 2 không được do người thiết kế schema chọn**, và phải khác hình dạng (không có pricing master).

**Phép thử generic ("phong bì kín"):** sáng ngày 4, một người **không tham gia viết engine** rút thăm một quy trình chưa ai bàn tới (経費精算 / 休暇申請 / 購買依頼). Trong 2 giờ, người đó chỉ được viết config cộng fake data, rồi chạy 1 hội thoại đến hết. Mọi chỗ phải sửa code, phải "lách" config, hoặc phải bỏ yêu cầu đều được ghi lại. Danh sách này chính là **giới hạn generic thật**, và là slide trung thực nhất của buổi demo. Kết quả `git diff core/ = 0` mà không có phép thử này thì chưa chứng minh được gì.
