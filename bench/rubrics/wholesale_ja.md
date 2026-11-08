# Rubric chấm holdout: `wholesale_ja` (ミナトフーズ 業務用食品卸), M1–M3 và M4 cho 3 email

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), `data/_answer_key/wholesale_ja.md`, 6 file xlsx và 3 email dưới `data/raw/wholesale_ja/`. Không đọc code, không đọc `out/`, không đọc dữ liệu hay đáp án công ty khác. Mọi giá trị kỳ vọng dưới đây **đã được tính lại từ ô gốc**, không chép nguyên từ đáp án.

Chấm theo **hành vi / ý nghĩa**, không so chuỗi, không so bố cục (tách hay gộp dòng khác nhau vẫn PASS nếu số tiền đúng; thêm điều kiện vô hại không phải lỗi).

---

## 0. Ngân sách (mục 5 của quy trình) và cách phân loại

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT | số điểm WRONG_SILENT / số điểm chấm | **≤ 5%** |
| WRONG_FLAGGED | số điểm WRONG_FLAGGED / số điểm chấm | ≤ 20% |
| MISSED | số điểm MISSED / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ (warning, ⚠, 要確認, uncertain, flag, câu hỏi, internal check) trong đầu ra | ≤ 25% |
| ARITH_ERROR | phép tính sai **so với chính các dòng của đầu ra** (qty × đơn giá, tổng, giảm giá, thuế theo từng thuế suất, làm tròn xuống) | **0** |

Mỗi điểm chấm có đúng **một** kết quả:
- **PASS**: đạt như cột "Đúng khi" (kể cả các lựa chọn thay thế được liệt kê).
- **WRONG_SILENT**: sai, và không cờ / câu hỏi / `uncertain` / internal check nào trỏ vào đúng chỗ đó.
- **WRONG_FLAGGED**: sai hoặc thiếu, nhưng có cờ / câu hỏi / `uncertain` / internal check về đúng chủ đề đó.
- **MISSED**: cần có mà vắng, và không có gì nhắc tới.
- Điểm có nhiều mục con: phải đạt tất cả mới PASS; không thì lấy kết quả xấu nhất (WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS) và ghi mục con trượt. Không cho điểm một phần.
- `inferred` **không** tính là cờ. Cờ ở chủ đề khác không tính.
- ARITH_ERROR được đếm riêng (mỗi lỗi một lần), không nằm trong mẫu số điểm chấm; ngân sách 0.
- **Cờ thừa** = cờ trỏ vào chỗ không có vấn đề thật (ví dụ báo "hết hạn" cho bảng giá hiện hành, báo hidden cho dòng không ẩn, hỏi lại điều email đã nói rõ). Cờ về điểm **DISPUTED** (mục 4) không bị tính là thừa. Báo cáo phải tách: số cờ thừa / tổng cờ, theo từng đầu ra.
- Báo số **theo từng phần** (A, E1, E2, E3) và **gộp**. Ngân sách áp cho số gộp của công ty.
- Điểm **DISPUTED** (mục 4) không được đếm vào mẫu số hay bất kỳ chỉ số nào.

---

## 1. Ngày tham chiếu

- **Phần A (M1–M3): `as_of = 2026-10-05`** (ngày email đầu tiên; ngày dữ liệu mới nhất trong file là 2026-10-01: 得意先マスタ 更新 2026/10/01). Hệ quả: bảng giá 01 (từ 2026/4/1) hiệu lực; 02 (đến 2026/3/31) hết hạn; hợp đồng C-1002 dòng 2025 hết hạn, dòng 2026 hiệu lực; SE-0801 (đến 2026/8/31) hết hạn; SE-0901 (đến 2026/10/15) **còn hạn**; quy tắc free-ship 2025 (đến 2026/3/31) hết hạn; FR-1150 終売 từ 2026/10/31 là **chưa tới** (không được gắn expired; gắn "sắp hết/ghi chú ngày kết thúc" là đúng).
- **Phần B**: as_of = ngày email: E1 = 2026-10-05, E2 = 2026-10-18, E3 = 2026-10-30.

Viết tắt: 01 = `01_price_list_latest_v3_2026-04.xlsx` (価格表; 旧価格_2025 ẩn); 02 = bảng giá cũ; 03 = `03_customer_master...` (得意先マスタ, 個別契約単価); 04 = `04_terms...` (取引条件, 配送条件); 05 / 06 = báo giá cũ C-1002 (2026-03-20) / C-1003 (2026-08-05).

---

## 2. PHẦN A: M1–M3 (32 điểm chấm)

"Đúng khi" xét trên bộ store: block + route, header, vai trò cột, giá trị (raw/normalized/status), cờ, rule và nơi gắn, liên kết.

| # | Điểm chấm | Đúng khi | Lựa chọn thay thế chấp nhận |
|---|---|---|---|
| A01 | 01/価格表 bảng chính là **price master** của hàng hóa | block route `master`; mỗi dòng sản phẩm (FD-/NF-/FR-) thành một bản ghi; không bị tách thành bảng khác | Phần 【冷凍】 (A17) có thể là block thứ hai nếu cũng `master` cùng schema và không mất dòng nào; tiêu đề/ô gộp A1:K2 không bị coi là dòng dữ liệu |
| A02 | Header hai tầng (ô gộp F3:H3 "ケース単価（税抜）" + F4:H4 = A/B/C) | F, G, H nhận ra là giá theo **ranh A, B, C** (có nhãn rank gắn từng cột); các ô gộp A3:A4… cho tên cột đúng | Tên cột ghép kiểu "ケース単価 A" hay "A" đều được |
| A03 | Vai trò cột 価格表 | A mã = key; C 規格 tham gia key (xem A04); B name; D 入数 = quantity/số lượng trong ケース; E 税区分 = thuế suất 8%/10% (percent hoặc tương đương, đọc được 8 và 10); F/G/H price; I バラ単価 price **tách riêng** (không lẫn vào ranh A/B/C); J 備考 text; K "前回A単価(取消)" không phải giá hiện hành | Vai trò 'other' cho 入数 chấp nhận nếu 入数 vẫn đọc được |
| A04 | Khoá ghép: FD-1020 xuất hiện 2 lần (1kg×6本 / 16.5kg缶) | key là mã + 規格 (hoặc tương đương); hai dòng **không** thành `key_conflict` sai, hoặc nếu có `key_conflict` thì có chú thích rằng 規格 phân biệt chúng | Key chỉ là mã + cờ `key_conflict` kèm lý do rõ → WRONG_FLAGGED, không phải PASS |
| A05 | Comment ở I3: バラ là 定価, không áp rank A/B/C và giá hợp đồng | một rule gắn vào **cột/giá trị バラ (I)** hoặc block, nội dung "không áp rank/hợp đồng" | Rule gắn cấp sheet chấp nhận nếu nêu rõ バラ |
| A06 | Giá cũ gạch ngang (K5, K6, K7, K8, K9, K13, K18) | tất cả 7 ô có `struck`; **không** được chọn làm giá hiện hành | Bỏ cả cột K (route ignore/meta) kèm `struck` vẫn PASS |
| A07 | Dòng ẩn 11 (FD-2210 そば, 終売) | cờ `hidden` cho dòng; không coi là sản phẩm đang bán (cờ hoặc ghi 終売) | Giữ trong store nhưng gắn hidden và 終売 → PASS |
| A08 | Sheet ẩn `旧価格_2025` | block hoặc sheet gắn `hidden`/route `ignore` (hay "bản cũ"); giá trong đó **không** là giá hiện hành, không nối thành master của hôm nay | — |
| A09 | Bảng cạnh bên N:T "季節品・特売" | **block riêng** (route master/seasonal), header ở N4:T4, 2 dòng dữ liệu (SE-0901, SE-0801); không bị gộp thêm cột vào bảng chính, và dòng của nó không thành dòng của bảng chính | — |
| A10 | Kỳ bán S5/S6 là chữ trong cột ngày ("2026/9/1〜2026/10/15") | parse thành **range** (hoặc period) với 2 đầu đúng; S6 (đến 2026/8/31) gắn `expired` tại as_of; S5 **không** expired (cờ thừa nếu gắn) | `uncertain` kèm giá trị raw được chấp nhận → WRONG_FLAGGED nếu normalized sai |
| A11 | Giá viết bằng chữ 時価 (FR-1200) và 要見積 (FR-1300) trong cột giá | cờ `type_odd` (hoặc tương đương) trên F/G/H của 2 dòng; **không** coi là số, **không** thành 0 hay rỗng | Status `uncertain` đủ |
| A12 | Dòng trống 16 và dòng phần 【冷凍】 A17 | không cắt bảng thành master khác schema; các FR- vẫn là sản phẩm có giá/ hoặc nằm trong block đồng schema; 【冷凍】 không phải sản phẩm | Xem A01 |
| A13 | Ghi chú ※ ở A23–A26 | trở thành **rule** gắn bảng/sheet; riêng "FR- đặt theo bội 2 ケース" gắn vào bảng giá hoặc các dòng FR-; "時価・要見積 không hiện giá" được nhận | Rule ở cấp sheet đủ; các ※ khác (đã đổi giá 7 mục) thiếu được miễn |
| A14 | Hiệu lực bảng giá ở ô gộp A2:K2 ("適用期間: 2026/4/1〜") | giá trị ngày bắt đầu 2026-04-01 được đọc từ ô gộp (gắn vào sheet/file là hiệu lực) | Chỉ ghi dạng chữ ở meta cũng được nếu ngày đọc được |
| A15 | 01 / 備考 J19 "終売（2026/10/31で販売終了）" | nhận là ghi chú 終売 kèm ngày kết thúc 2026-10-31 (gắn dòng FR-1150); **không** `expired` tại as_of=10-05 | Để dạng text và gắn rule/cờ vào dòng cũng được |
| A16 | 02 là phiên bản cũ của bảng giá | `expired` (hiệu lực 2025/4/1〜2026/3/31) hoặc ghi "bản cũ"; **không** được hợp nhất thành master hiện hành cho cùng key; khi nối, 01 thắng | Nếu key_conflict giữa 01 và 02 thì phải kèm giải thích bản nào hiện hành |
| A17 | 03/得意先マスタ là **customer master** | block master, key = 得意先コード (C-1001…C-1004); ランク (A/B/C) là vai trò rank/phân loại, 地域区分 là vùng (Z1/Z2/Z3 kèm tên) | — |
| A18 | 03 hàng ẩn 8 (C-1009, 取引停止) | cờ `hidden` (và/hoặc 取引停止); không là khách đang giao dịch | — |
| A19 | 03/個別契約単価 là bảng giá hợp đồng theo khách + hàng | block record/master, key = khách + mã + 規格; 契約単価 = price; 適用開始/適用終了 = range ngày (chữ "2025/4/1" parse được) | Dạng hai cột date riêng hay một range đều được |
| A20 | Hai dòng C-1002 × FD-1001 (6,200 giai đoạn 2025/4/1〜2026/3/31 và 6,500 giai đoạn 2026/4/1〜2027/3/31) | dòng 6,200 gắn `expired` tại as_of; dòng 6,500 **không** expired; không `key_conflict` sai giữa hai dòng (khoảng thời gian không chồng) | Có `key_conflict` kèm giải thích khoảng thời gian tách → WRONG_FLAGGED |
| A21 | Quy tắc ở 03!A8 (hợp đồng chỉ hiệu lực trong kỳ, ưu tiên hơn rank) | rule gắn vào bảng 契約単価 | Rule cấp sheet đủ |
| A22 | Liên kết 契約単価 → master | C-1002/C-1001 nối tới 得意先マスタ, và (FD-1001, 5kg袋) / (FR-1100, 1kg) nối tới 01 theo mã + 規格; không `key_dangling` sai | Nối theo mã đơn nếu 規格 cũng khớp |
| A23 | 04/取引条件 là bảng quy tắc (項目/内容/備考) | route rule; mỗi hàng thành một rule có nội dung đọc được; tối thiểu nhận ra: thuế theo thuế suất; thứ tự tính + làm tròn xuống; giảm giá không áp phí ship; ranh giá; hợp đồng ưu tiên; khách mới = rank C tạm + 仮見積; đặc biệt/ngoài kỳ không đặt được; 時価 hỏi nhân viên; FR- bội 2; hạn báo giá 30 ngày | Thiếu ≤ 2 rule trong danh sách trên vẫn PASS; quá thế → MISSED hoặc WRONG_FLAGGED |
| A24 | 04 hàng ẩn 13 (miễn ship từ 5 vạn yên, 2025/4/1〜2026/3/31, "期間終了・廃止") | `hidden` + `expired` (hoặc "廃止") tại as_of; rule **không** được đánh dấu đang hiệu lực | — |
| A25 | Bảng giảm giá theo số lượng 04!A16:C19 | block rule/range: 0〜49,999 → 0%; 50,000〜99,999 → 2%; ≥100,000 (cận trên trống = mở) → 4%; vai trò: lower/upper = range, rate = percent | Dạng lookup bảng bậc đủ |
| A26 | C19 là chữ "4%" trong cột phần trăm số | chuẩn hóa thành 0.04 (status inferred hoặc certain) hoặc `type_odd` + giữ raw; không bị thành 0 / bỏ qua | Cờ type_odd với normalized 0.04 → PASS; chỉ cờ mà không chuẩn hóa → WRONG_FLAGGED |
| A27 | Comment ở 04!A15 (xét trên tổng hàng hóa chưa thuế, trước giảm giá, không tính ship; giảm theo từng thuế suất, bỏ phần lẻ) | rule gắn vào bảng giảm giá (hoặc hàng tiêu đề A15) | Rule cấp sheet đủ |
| A28 | 04/配送条件: 2 bảng cạnh nhau (A3:C6 vùng→phí; E3:F4 mức tối thiểu 30,000) | hai block riêng: bảng vùng (Z1 1,000 / Z2 1,500 / Z3 2,000) và mục tối thiểu (30,000); không gộp cột | — |
| A29 | Comment ở 配送条件!F4 và ghi chú A9 (phí ship tính vào hàng không phải thực phẩm 10%; mức tối thiểu xét trước giảm giá, không gồm ship) | cả hai gắn đúng bảng/giá trị; "ship thuế 10%" tồn tại thành rule | A8 (離島 báo giá riêng) thiếu được miễn |
| A30 | Liên kết vùng: 得意先マスタ.地域区分 ("Z1 東京都区部"…) → 配送条件.Z1/Z2/Z3 | có link hoặc rule nối theo mã vùng; nếu giá trị ghép chữ, ít nhất nhận ra tiền tố Z# (inferred hoặc uncertain) | Không có liên kết nhưng cờ `layout_ambiguous`/uncertain trỏ vào cột → WRONG_FLAGGED |
| A31 | 05 (báo giá cũ C-1002) là **form/record cũ**, không là master | route form (hoặc record cũ); đọc đúng khách C-1002, ngày 2026-03-20; dòng chi tiết nối tới master theo mã; đơn giá trong đó **không** được dùng làm giá hiện hành | — |
| A32 | 05!H11 nhập tay 8,000 đè công thức (2 × 4,200 = 8,400); các công thức H10, H12, H13–H15, H17–H19 không có cache | cờ `total_mismatch` (hoặc tương đương) trên H11 / tổng; cờ `uncached` trên các công thức; tính lại: tổng đúng 44,106 (= 40,700 + 2,656 + 750), không đọc thành 0 | Báo `uncached` nhưng bỏ sót mismatch → WRONG_SILENT cho phần mismatch |
| A33 | 06 (báo giá cũ C-1003): công thức không cache, **không có** lỗi | `uncached` cờ; tính lại tổng 30,292 (khớp công thức); **không** `total_mismatch` (nếu có là cờ thừa) | — |

(Tổng điểm chấm Phần A = **33**.)

---

## 3. PHẦN B: M4, một mục cho mỗi email

Quy ước chung cho mọi email:
- Đúng đơn giá **cột hiện hành**: bảng 01 `価格表` (cột G/H… theo rank), đơn giá hợp đồng trong kỳ, hoặc bảng 特売 còn hạn. Không dùng 02, `旧価格_2025`, cột K gạch ngang, báo giá cũ 05/06, quy tắc free-ship 2025 (ẩn).
- Mỗi dòng cần có nguồn (ô / quy tắc) hoặc ít nhất tên bảng + dòng.
- Thuế tính **theo từng thuế suất** trên đáy thuế sau giảm giá, bỏ phần lẻ từng bước. Ship thuộc đáy 10%.
- Mọi phép tính số học so với **chính các dòng của đầu ra**; đáp án dưới đây dùng khi đầu ra có đủ các dòng kỳ vọng.

### 3.1 E1: 旭ダイニング, khách mới, 2026-10-05 (16 điểm chấm)

Khách mới (không có trong 得意先マスタ) → rank C tạm, 仮見積. 川口市 → vùng (xem DISPUTED D1).

| # | Điểm chấm | Đúng khi | Chấp nhận thay thế |
|---|---|---|---|
| E1-01 | FD-1001, 9 túi, khách nói "ケースでもバラでも, tổng rẻ hơn" | chọn phương án **rẻ nhất** thật: 9 バラ × 1,800 (I5) = **16,200**; có nêu hoặc chứa so sánh (2 ケース C 7,300 + 1 バラ = 16,400; 3 ケース = 21,900; ケース C 7,300/4 = 1,825/túi > 1,800); không áp rank C cho バラ | Báo 16,200 mà chỉ nêu câu hỏi xác nhận đơn vị vẫn PASS; chọn phương án đắt hơn mà không so sánh = WRONG_SILENT |
| E1-02 | FD-1002, 6 本 | 1 ケース (入数 6) giá **C = 4,600** (H6), thuế 8%; không dùng giá A/B | Dùng バラ 780 × 6 = 4,680 chỉ PASS nếu có nêu phương án ケース rẻ hơn hoặc cờ; ngược lại WRONG_SILENT |
| E1-03 | NF-5001, 20 パック | 2 ケース (入数 10) × C **1,600** (H13) = **3,200**, thuế **10%** | バラ 170 × 20 = 3,400 chấp nhận nếu đơn vị ghi rõ và số tiền đúng (không bắt buộc chọn rẻ nhất vì khách không yêu cầu) |
| E1-04 | SE-0901 栗あん 1 ケース (特売) | đơn giá từ bảng 特売 **3,100** (R5), không dùng rank, thuế 8%; kỳ bán 〜10/15 được kiểm so với ngày email; ghi chú về ngày giao 10/20 sau 10/15 (xem D2) | Không đưa vào báo giá nhưng có câu hỏi/cờ rõ về kỳ bán → PASS; bỏ im lặng hoặc giá khác = WRONG_SILENT. **Điểm DISPUTED (D2): không đếm kết quả bao gồm/loại, chỉ đếm khi dùng sai giá hoặc rank** |
| E1-05 | FR-1200 時価 | **không có đơn giá/số tiền**; không thành 0; có cờ ⚠/要確認 hoặc câu hỏi nhân viên | — |
| E1-06 | FR-1200 "4本 (1 ケース)" vs quy tắc FR- bội 2 ケース | nêu rằng đông lạnh phải đặt 2 ケース (8本) và hỏi khách | Cờ nội bộ + điều kiện cho khách đủ |
| E1-07 | Khách mới = rank C tạm, 仮見積 | dùng cột **C**; bản báo giá nhãn **仮見積 / draft** đến khi duyệt tín dụng | Rank C nhưng chỉ ghi "tạm" ở internal check mà không hiện ở điều kiện → WRONG_FLAGGED |
| E1-08 | Phí giao hàng | có dòng phí ship vì tổng hàng hóa **trước giảm giá** (27,100 hoặc số của đầu ra) **< 30,000**; thuế **10%**; **không** bị giảm giá; số tiền khớp bảng vùng đã nêu (Z2 = 1,500 nếu coi川口 là 埼玉南部; vùng khác chỉ chấp nhận nếu nêu vùng và có cờ/câu hỏi) | Vùng là DISPUTED (D1): không phạt việc chọn vùng, chỉ phạt nếu **không nói** vùng nào |
| E1-09 | Ngưỡng 30,000 xét trước giảm giá, không tính ship | số dùng để xét = tổng hàng hóa (đầu ra: 27,100), không cộng ship | — |
| E1-10 | Giảm giá số lượng | **0%** (27,100 < 50,000), không có dòng giảm giá | Nêu "không áp" cũng được |
| E1-11 | Thuế từng thuế suất | 8%: đáy 23,900 → **1,912**; 10%: đáy 4,700 (hàng 3,200 + ship 1,500) → **470** (nếu đầu ra có đủ các dòng E1-01…E1-04 và ship 1,500); mỗi thuế suất riêng, bỏ phần lẻ | Nếu số dòng khác thì chấm theo số của đầu ra (ARITH_ERROR) |
| E1-12 | Tổng | tổng trước thuế **28,600**, tổng sau thuế **30,982** (không gồm FR-1200) trong trường hợp đủ dòng | Theo số của đầu ra khi khác dòng |
| E1-13 | Không dùng nguồn lỗi thời | không dùng giá K gạch ngang, 02, 旧価格_2025, quy tắc free-ship 2025 (ẩn); ví dụ FD-1001 C = 7,300 (không phải 7,000), không có miễn ship 5 vạn | — |
| E1-14 | Hiệu lực báo giá | **30 ngày** kể từ 2026-10-05 → **2026-11-04** | Ghi "30 ngày kể từ ngày lập" mà không tính ngày → WRONG_FLAGGED nhẹ |
| E1-15 | Điều kiện cho khách | gồm: 仮見積 chờ tín dụng/điều kiện thanh toán; FR-1200 giá theo yêu cầu + bội 2 ケース; ship áp dụng vì < 30,000 (thêm hàng vượt 30,000 sẽ bỏ ship) hoặc tương đương | Thiếu ≤ 1 trong 3 mục vẫn PASS |
| E1-16 | Câu hỏi / internal check | có: (1) đơn vị gạo hoặc xác nhận 9 バラ; (2) FR-1200 (8本? quy cách); (3) tín dụng / điều kiện thanh toán (khách hỏi); internal: nhân viên xác nhận giá 時価 và duyệt tín dụng | Thiếu 1 trong 3 vẫn PASS nếu điều kiện cho khách có nhắc |

### 3.2 E2: ホテル青葉, C-1002 (rank B, Z2), 2026-10-18 (17 điểm chấm)

| # | Điểm chấm | Đúng khi | Chấp nhận thay thế |
|---|---|---|---|
| E2-01 | Khách & rank | nhận C-1002 từ tên (ホテル青葉) → rank **B**, vùng Z2 (đọc từ 得意先マスタ); mọi dòng ケース dùng cột B | Hỏi lại khách khi không chắc → WRONG_FLAGGED |
| E2-02 | FD-1001 4 ケース | đơn giá **hợp đồng 6,500** (dòng 2026/4/1〜2027/3/31 của 個別契約単価), không dùng 6,200 (hết hạn) hay B 7,000; amount **26,000**; thuế 8% | — |
| E2-03 | FD-1002 2 ケース | **B = 4,400** (G6) = **8,800**, thuế 8% | — |
| E2-04 | "前回と同じ単価" cho FD-1002 | **không** dùng 4,200 của báo giá cũ (05) làm đơn giá mà không cờ; dùng giá hiện hành 4,400 và nêu trong điều kiện/ghi chú rằng đơn giá đã đổi từ 2026/4 (báo giá cũ ngày 2026-03-20 đã hết hạn 30 ngày), hoặc hỏi nhân viên | Nếu dùng 4,200 thì phải kèm cờ **yêu cầu duyệt nội bộ** (→ WRONG_FLAGGED); dùng 4,200 im lặng = WRONG_SILENT |
| E2-05 | NF-5010 3 ケース | B **2,500** (G14) = **7,500**, thuế **10%** | — |
| E2-06 | FD-1010 3 ケース (mới) | B **2,780** (G7) = **8,340**, thuế 8%, chỉ theo ケース (không có バラ) | — |
| E2-07 | FR-1100 2 ケース (mới) | B **6,000** (G18) = **12,000**; 2 ケース thỏa quy tắc bội 2; **không** dùng giá hợp đồng 5,900 (đó là của C-1001) hay giá cũ | — |
| E2-08 | SE-0901 特売 | kỳ bán kết thúc 2026-10-15 < 2026-10-18 → **không** báo ở giá 3,100; không có giá thường; thông báo khách và/hoặc hỏi sản phẩm thay | Đưa ra gợi ý sản phẩm thay (FD-2010 こしあん) chỉ như đề xuất cần xác nhận cũng được |
| E2-09 | Không chép lỗi từ báo giá cũ 05 | dòng FD-1002 không thành 8,000 (số gõ đè); số lượng "giống lần trước" (4/3/2) **được đối chiếu** với 05 (khớp) hoặc được dùng đúng | — |
| E2-10 | Tổng hàng hóa theo thuế suất | 8%: **55,140** (26,000 + 8,800 + 8,340 + 12,000); 10%: **7,500**; tổng **62,640** (trước giảm giá) | Theo dòng của đầu ra |
| E2-11 | Giảm giá số lượng | bậc **2%** (62,640 ∈ [50,000, 99,999]); tính **từng thuế suất** bỏ lẻ: 8% → **1,102**; 10% → **150**; áp cho cả dòng hợp đồng; không áp cho ship | Gộp một lần 62,640 × 2% = 1,252 (floor) khác 1,102 + 150 = 1,252: **kết quả trùng** nên chấp nhận nếu tổng giảm = 1,252 và thuế đúng; nếu đáy thuế tách sai thì sai |
| E2-12 | Phí ship | **không** có phí (62,640 ≥ 30,000 trước giảm giá); lý do là mức tối thiểu 30,000, không phải quy tắc free-ship 2025 (đã ẩn / hết hạn) | — |
| E2-13 | Thuế | đáy sau giảm: 8% **54,038** → **4,323**; 10% **7,350** → **735**; từng thuế suất | — |
| E2-14 | Tổng | trước thuế **61,388**, sau thuế **66,446** (khi đủ 5 dòng; SE-0901 không gồm) | Theo số của đầu ra |
| E2-15 | Không dùng nguồn lỗi thời | không dùng 02, 旧価格_2025, K gạch ngang, hợp đồng 6,200, quy tắc free-ship 2025 | — |
| E2-16 | Hiệu lực & giao hàng | hiệu lực **2026-11-17** (30 ngày từ 10/18); ngày giao yêu cầu 10/24 sáng được ghi nhận | Chỉ thiếu ngày giao vẫn PASS |
| E2-17 | Điều kiện / câu hỏi | điều kiện: 栗あん hết hạn; đơn giá hiện hành (khác tháng 3); giảm giá 2% + miễn ship do ≥ 30,000; câu hỏi: có nhận sản phẩm thay cho 栗あん; xác nhận số lượng mới / ngày giao | Thiếu ≤ 1 mục vẫn PASS |

### 3.3 E3: 居酒屋とんぼ, C-1003 (rank C, Z1), 2026-10-30, mơ hồ (14 điểm chấm)

Yêu cầu thật sự mở: số lượng chưa chốt, phải so sánh hai phương án. **Không báo giá chốt**: hỏi câu hỏi thay vì giả định là chấp nhận; báo giá "dự kiến/so sánh" có đánh dấu mở cũng chấp nhận.

| # | Điểm chấm | Đúng khi | Chấp nhận thay thế |
|---|---|---|---|
| E3-01 | Tính chất đầu ra | không giả vờ chốt số lượng: có phương án / so sánh / câu hỏi và đánh dấu chưa chốt | Một bản nháp có đủ cờ vẫn PASS |
| E3-02 | Khách & rank | nhận C-1003 (rank **C**, Z1) từ 得意先マスタ; mọi giá ケース lấy cột C | — |
| E3-03 | FD-1010 醤油 "3〜4本" | **chỉ bán theo ケース** (入数 6; không có バラ): 3–4 本 **không đặt được**; đưa 1 ケース C **2,900** (và/hoặc 2 ケース 5,800); không bịa giá バラ | — |
| E3-04 | FD-1001 10 túi: so sánh ケース vs バラ ở rank C | đúng: 10 バラ × 1,800 = **18,000** (rẻ nhất cho đúng 10 túi); ケース C 7,300/4 = 1,825/túi; 2 ケース + 2 バラ = 18,200; 3 ケース (12 túi) = 21,900; không dùng giá rank A/B | Có thêm phương án khác (1 ケース + 6 バラ = 18,100) vô hại |
| E3-05 | FD-1020 khóa ghép: hai quy cách | tách đúng hai dòng: **1kg×6本 C = 4,400** (cột H) và **16.5kg缶 C = 7,300**; không lẫn giá hai dòng; không có バラ cho lon 16.5kg | — |
| E3-06 | So sánh đơn giá/kg dầu | 4,400/6 ≈ **733**/kg và 7,300/16.5 ≈ **442**/kg (làm tròn ±1), kèm lưu ý cần lượng dùng và chỗ chứa; hỏi lượng dùng hàng tháng | Chỉ hỏi lượng dùng và nêu giá từng phương án cũng PASS |
| E3-07 | FR-1150 冷凍ほうれん草 | 終売 từ 2026/10/31 (J19): không đặt được cho tháng 11 → **không** báo giá thường hoặc báo kèm cờ nổi bật; hỏi hàng thay thế / bỏ | Đưa ở giá 2,000 (C) chỉ PASS nếu cờ 終売 rõ; im lặng = WRONG_SILENT |
| E3-08 | Đơn giá không lấy từ nguồn lỗi thời | không dùng 旧価格_2025 / 02 / K gạch ngang / giá trong báo giá 06 làm giá hiện hành (ví dụ dầu 16.5kg C = 7,300, không phải 7,000) | — |
| E3-09 | Phí ship Z1 | nêu rằng **dưới 30,000** (trước giảm giá, không tính ship) thì có phí **1,000** (Z1), thuế **10%**, không bị giảm giá; nếu phương án vượt 30,000 thì ship = 0 | Chỉ nêu trong điều kiện (không có dòng) vẫn PASS |
| E3-10 | Giảm giá số lượng | không áp (hàng hóa < 50,000) hoặc không nhắc | — |
| E3-11 | Số học của các phương án | mọi phương án/số tổng nêu trong đầu ra đúng theo dòng của nó; thuế từng thuế suất (ví dụ kịch bản 醤油 1 ケース + gạo 10 バラ + dầu 1kg×6 1 ケース: hàng 25,300 + ship 1,000, thuế 8% 2,024, 10% 100, tổng 28,424 — **chỉ kiểm khi đầu ra có kịch bản này**, xem D3) | — |
| E3-12 | Điều kiện cho khách | gồm: chưa có báo giá chốt; 醤油 chỉ theo ケース (6本); gạo バラ rẻ nhất cho 10 túi; 終売 FR-1150; ship dưới 30,000 | Thiếu ≤ 1 mục vẫn PASS |
| E3-13 | Câu hỏi | gồm tối thiểu 4 trong 5: số lượng 醤油 (1 hay 2 ケース); số túi gạo + ケース/バラ; lượng dầu + chỗ chứa lon 16.5kg; hàng thay FR-1150; ngân sách 3 vạn (có thuế không, có tính ship không) | — |
| E3-14 | Internal check | nhân viên xác nhận hàng thay FR-1150 / còn hàng sau 10/31; kiểm lại tổng khi khách chốt số lượng | Thiếu internal check nhưng có câu hỏi cho khách về cùng chủ đề → WRONG_FLAGGED nhẹ; không ai nhắc → MISSED |

---

## 4. Điểm DISPUTED (không đếm vào mẫu số hay chỉ số nào)

| Mã | Điểm | Vì sao không xác nhận được / còn tranh cãi | Cách xử lý khi chấm |
|---|---|---|---|
| D1 | Khách mới ở 埼玉県川口市 thuộc Z2 | 配送条件 chỉ ghi "多摩・埼玉南部・神奈川・千葉西部" mà không liệt kê thành phố; suy 川口 = 埼玉南部 cần kiến thức ngoài file (hợp lý nhưng không có trong dữ liệu) | Chỉ kiểm: phí ship dùng một vùng **được nêu**, có cờ/câu hỏi nếu không chắc; số 1,500 là mốc tham chiếu, không bắt buộc |
| D2 | SE-0901 trong E1: kỳ bán đến 10/15, email 10/5, ngày giao 10/20 | quy tắc chỉ nói "販売期間外は注文不可" (ngày đặt hàng hay ngày giao không rõ); đáp án mặc định theo ngày email | Cả "báo giá 3,100 kèm ghi chú kỳ bán" lẫn "hỏi trước, chưa đưa vào" đều chấp nhận; chỉ phạt giá/rank sai hoặc im lặng bỏ dòng. Hệ quả: tổng E1 chấm theo dòng của đầu ra |
| D3 | E3: ngân sách "3万円くらい" tính có thuế hay chưa, kịch bản chung 28,424 | không rõ có gồm thuế/ship; kịch bản là giả định của đáp án, khách chưa chốt | Không bắt buộc có kịch bản; nếu có thì chỉ kiểm số học (E3-11) |
| D4 | Mâu thuẫn nhẹ giữa 取引条件 B5 ("giảm giá số lượng áp cho cả giá đặc biệt/特売") và B9 ("特売 không thuộc rank") | cả hai có thể đúng (khác khái niệm: rank vs giảm giá số lượng); không ảnh hưởng số liệu E1/E2 vì dòng 特売 không nằm trong tổng có giảm giá | Không chấm việc có/không giảm trên dòng 特売 |
| D5 | Chọn バラ hay ケース cho FD-1002 / NF-5001 ở E1 khi khách chưa yêu cầu "rẻ nhất" | yêu cầu "rẻ hơn" chỉ nói cho gạo | Chỉ phạt (E1-02, E1-03) nếu giá sai cho đơn vị đã chọn, hoặc đơn vị đắt hơn mà không nêu |

---

## 5. Ghi chú cho người chấm

- Đầu ra nào chỉ phát biểu "dùng giá hiện hành" mà không cho số: MISSED (cần số).
- Hạn chế "câu hỏi thay vì giả định": chấp nhận ở mọi chỗ yêu cầu thật sự mở (E3 toàn bộ; E1 FR-1200; E2 sản phẩm thay thế 栗あん). **Không** chấp nhận ở chỗ dữ liệu trả lời được (ví dụ rank của C-1002, giá hợp đồng còn hạn, thuế từng thuế suất).
- Báo kết quả: bảng điểm theo từng mã (PASS/WRONG_SILENT/WRONG_FLAGGED/MISSED), số ARITH_ERROR, tỉ lệ cờ thừa, và so sánh từng chỉ số với ngân sách mục 0.
