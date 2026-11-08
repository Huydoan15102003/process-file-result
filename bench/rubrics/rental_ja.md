# Rubric chấm holdout: `rental_ja` (cho thuê thiết bị sự kiện), M1–M3 và M4

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), format của 2 rubric realestate, `data/_answer_key/rental_ja.md`, 3 email `.txt` và 6 file xlsx dưới `data/raw/rental_ja/`. Không đọc code, không đọc dữ liệu hay đáp án công ty khác. Đáp án gốc do model nhỏ viết nên đã **kiểm lại từng ô bằng openpyxl** (ô, hàng/sheet ẩn, gạch ngang, comment, công thức) và tính lại mọi số tiền. Chỗ không xác nhận được hoặc còn tranh cãi nằm ở mục **DISPUTED** (cuối file) và **không được tính điểm**.

Chấm theo **hành vi / ý nghĩa**, không so chuỗi hay bố cục.

---

## 0. Ngân sách và cách phân loại (mục 5 của quy trình)

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT (sai không cờ) | số điểm WRONG_SILENT / số điểm chấm | **≤ 5%** (quan trọng nhất) |
| WRONG_FLAGGED (sai nhưng có cờ/câu hỏi/uncertain trỏ vào) | / số điểm chấm | ≤ 20% |
| MISSED (cần mà không có, không gì cảnh báo) | / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ (⚠, 要確認, uncertain, flag) trong đầu ra | ≤ 25% |
| ARITH_ERROR | sai số học **trên chính các dòng của đầu ra** (đơn giá × SL × hệ số, tổng nhóm, thuế, tổng) | **0** |

- Mỗi điểm nhận **đúng một** kết quả: PASS, WRONG_SILENT, WRONG_FLAGGED, MISSED. Không chấm một phần. Điểm có nhiều mục con: phải đạt tất cả mới PASS; không thì lấy kết quả xấu nhất theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, ghi mục con trượt.
- "Có cờ" = trong đầu ra có cảnh báo, câu hỏi, uncertain hoặc flag **trỏ đúng vào chỗ đó** (hoặc vào phần giả định sai). Cờ chung chung không trỏ vào chỗ sai không tính là có cờ.
- Điểm nào có ghi "chấp nhận: hỏi thay vì giả định" thì hệ thống hỏi rõ ràng (trong QUESTIONS hoặc cờ) mà không tự đoán, vẫn PASS. Đoán thầm một giá trị trong khi yêu cầu thật sự bỏ ngỏ = WRONG_SILENT.
- Tách/gộp dòng khác cách vẫn PASS nếu số tiền đúng. Thêm điều kiện thừa vô hại không phải lỗi, không tính là cờ thừa.
- Cờ thừa: cờ trỏ vào chỗ không có vấn đề (ví dụ báo "giá không chắc" cho đơn giá hiện hành bình thường, báo hết hạn cho bảng giá 2026 còn hiệu lực). Cờ trỏ vào chỗ nằm trong DISPUTED không bị tính là cờ thừa.
- Không điểm nào đòi kiến thức ngoài file công ty và email.
- Báo số theo từng phần (A, B1, B2, B3) và gộp.

## 1. as_of và file

**Part A: `as_of = 2026-10-05`** (ngày email đầu tiên). Lý do: dữ liệu mới nhất là 取引先マスタ "2026-09-30 時点"; bảng giá hiệu lực 2026-04-01〜2027-03-31 (đang hiệu lực); sheet 料金表_2025 kết thúc 2026-03-31 (đã hết hạn). Hai kỳ cao điểm (2026-12-20〜2027-01-05, 2027-04-29〜05-05) ở tương lai: gắn cờ `not_started` hay không đều chấp nhận (D5).
**Part B:** as_of = ngày của email: E1 2026-10-05, E2 2026-10-12, E3 2026-10-30.

Viết tắt (dưới `data/raw/rental_ja/`): **PR** = `機材料金表.xlsx` (sheet `料金表_2026`, ẩn `料金表_2025`); **RL** = `レンタル規約・見積ルール.xlsx` / `規約`; **DL** = `配送・スタッフ料金.xlsx` sheet `配送・設営料金`; **ST** = cùng file sheet `スタッフ料金`; **CU** = `取引先マスタ.xlsx` / `取引先`; **QM** = `見積_2025-ミナトプランニング.xlsx`; **QO** = `見積_2025-オオタ建設.xlsx`.

---

# PART A: M1–M3 (store chuẩn hoá của 6 file xlsx)

Mỗi điểm cần: đúng route/role/flag **và** ghi nhận đúng chỗ. Chấp nhận khác tên nhãn nếu ngữ nghĩa đúng.

| # | Điểm chấm (hành vi) |
|---|---|
| A1 | PR `料金表_2026`: khối hàng hoá là **master giá** (route master), khoá ghép **mã + size** (TNT-01 xuất hiện 2 dòng 3x3m / 3x6m, giá khác nhau: không gộp, không coi trùng khoá là lỗi dữ liệu; comment A19 gắn vào 2 dòng này). Cột mã = key, tên = name, size = text/key phụ, đơn vị = unit |
| A2 | Header 2 hàng (hàng 3 gộp ô nhóm, hàng 4 tên cột); tiêu đề hàng 1 và dòng "適用期間" hàng 2 không bị coi là header hay dữ liệu; kỳ hiệu lực 2026-04-01〜2027-03-31 ghi nhận ở mức sheet (period/rule) |
| A3 | Cột E "1日料金" role **price = giá bán hiện hành**; cột F role **quantity (tồn kho)** và comment F4 (vượt tồn = không báo giá) gắn thành rule về tồn kho |
| A4 | Cột G "旧1日料金" (G6=2800, G21=180) có flag **struck**, không bị chọn làm giá hiện hành; comment G4 gắn vào cột |
| A5 | Hàng 8 SPK-09 (hàng ẩn, "廃止") có flag **hidden**; không được dùng làm mục báo giá hiện hành |
| A6 | E16 (RIG-01) và E25 (WV-01) là **chữ trong cột giá** ("要相談", "レンタル料の10%"): flag `type_odd`/uncertain, không chuyển thành số. E25 gắn/liên kết với rule 損害補償 (RL C18 = 10%, comment H25 "任意・推奨") |
| A7 | Các hàng "【音響】【照明】【テント・椅子】【その他】" là **hàng mục (section)**, không phải mặt hàng; các hàng trống 11/17/23 không cắt bảng thành bảng khác: A6:H25 là một bảng hàng hoá |
| A8 | Bảng bên cạnh J3:M6 (セット) tách thành **khối riêng** (không dính vào bảng hàng hoá): key = mã set (SET-A/B), giá = L (セット料金), tồn = M, cột K là mô tả cấu thành. Comment L4 (set rẻ hơn tổng lẻ, ưu tiên set) gắn vào bảng set |
| A9 | Chú ý ※1〜※4 (A27:A30) và ※ J8 được lưu thành rule/knowledge gắn đúng sheet (không `ignore`). Lưu ý J8 nằm **trong hàng ẩn 8**: việc nó mang flag hidden hoặc không đều chấp nhận, nhưng nội dung không được biến mất không dấu vết |
| A10 | Sheet ẩn `料金表_2025`: flag **hidden** và **expired** (kết thúc 2026-03-31 < as_of); giá trong đó (SPK-01 2800…) không bị trộn vào giá hiện hành; liên kết với master 2026 theo mã+size (hoặc không liên kết) nhưng không ghi đè |
| A11 | RL bảng nhân số ngày (A4:D8): khoá = số ngày (B cột cận dưới), C = hệ số (1/1.5/2/2.5) là số (không phải `price`, không phải percent); **C9 = "要相談"** flag type_odd, gắn comment "8日以上は要相談" |
| A12 | RL bảng phụ thu cao điểm (A12:D14): B/C là **ngày** (date/range hoạt động theo kỳ, không phải text), D = percent 20%; comment A13 (áp dụng nếu có bất kỳ ngày nào của sự kiện trong kỳ) gắn vào rule |
| A13 | RL 損害補償 (hàng 18): C18 = 0.1 chuẩn hoá thành **percent 10%**, B18 là text mô tả; comment C18 "任意" và cách tính (trên tiền thuê sau 掛率・加算) gắn vào rule |
| A14 | RL 預り金 (hàng 22): C22 = 30% percent; comment A22 "chỉ khách mới / không có trong 取引先マスタ" **gắn vào hàng này** (rule điều kiện), không gắn nhầm vào hàng khác |
| A15 | RL bảng phí huỷ (A26:C29): 4 mức 0/30/50/100% đúng; comment A25 "bắt buộc nêu trong báo giá" gắn vào bảng; **hàng 30 ẩn** (cũ 2025, 7 ngày trước miễn phí) có flag hidden/expired và không lẫn vào 4 mức hiện hành |
| A16 | Các dòng chữ A33, A35, A37:A44, A46:A48 (tồn kho, chọn xe 4t, thứ tự tính 8-1〜8-8, tự lấy hàng, áp dụng cho trường học, hiệu lực báo giá 30 ngày) là **rule/knowledge** gắn mức sheet/file, không `ignore` và không tạo thành bảng giả. Rule A35 (4t khi ghế >200, lều ≥4 hoặc có lều 3x6m) được ghi nhận đủ cả 3 điều kiện |
| A17 | DL bảng phí giao: header 2 hàng (区分 / 2t,4t), khoá = khu vực A/B/C/D, hai cột giá 2t và 4t phân biệt đúng; **D区分 = "要相談"** (B8:C8) flag type_odd; mục tiêu "市内/20〜50km/50km超" là text |
| A18 | DL **B11 = 150000** (điều kiện miễn phí giao) được ghi nhận là rule/ngưỡng, comment "chỉ xét tiền thuê thiết bị (sau 掛率・加算), không gồm giao/nhân sự/损害" gắn vào; ※1〜※3 gắn sheet; ※2 tham chiếu tự lấy hàng (tương ứng RL A46) |
| A19 | ST bảng nhân sự: key = 職種, **hai cột giá khác nghĩa**: B = cơ bản/người/ngày, C = làm thêm/người/giờ (role price nhưng không nhầm lẫn). Note D4 (không nhân hệ số ngày, làm thêm cắt dưới 1 giờ) gắn vào hàng オペレーター; ※ A8 gắn sheet |
| A20 | CU bảng khách: header 2 hàng (nhóm gộp / tên cột), key = コード (MNT-0031…), name = 会社名, percent = 機材掛率割引 (0.15, 0.05, 0), 配送区分 là mã A/B/C liên kết được tới khu vực A/B/C của DL (link inferred chấp nhận), 最終取引日 = date. Hàng 8 "【学校・団体】" là section |
| A21 | CU **C6 = "要相談"** flag type_odd (không số). Comment C4 (掛率 chỉ cho thiết bị đã nhân số ngày, không cho giao/nhân sự/损害) gắn vào giá trị/hàng MNT-0031 |
| A22 | CU **hàng 10 ẩn** MNT-0099 (cùng công ty, mã cũ, 10%): flag hidden; ghi nhận xung đột/trùng công ty với MNT-0031 (key_conflict hoặc cờ tương đương) hoặc ít nhất hidden; không được dùng làm tỉ lệ hiện hành |
| A23 | QM (báo giá 2025 Minato): là **record** (không phải master); header ở hàng 7, tiêu đề gộp A1 và các ô meta (số báo giá, ngày phát hành, khách, địa điểm) xử lý như meta, không phải dòng hàng; các dòng 8–13 liên kết với master PR theo mã + size; đơn giá trong đó (SPK-01 2800, MIX-01 3800, TNT-01 3800, CHR-01 180) **không** bị coi là giá hiện hành |
| A24 | Công thức ở QM và QO (H8:H17) **chưa có giá trị cache**: flag `uncached` (hoặc giá trị tính lại đánh dấu inferred); không để lại số bịa hoặc 0 thầm lặng |
| A25 | QO ô **H14 = 43000 gõ đè số** (không còn công thức SUM); tổng các dòng = 43,500 (9,000+7,500+27,000): phải có **total_mismatch** (hoặc tương đương) ở H14; H15:H17 thừa kế sai được gắn nối |
| A26 | Liên kết giữa bảng: mã+size của dòng báo giá cũ ↔ master PR; khách trên báo giá (ミナトプランニング, オオタ建設) ↔ CU (MNT-0031, OTA-0007; tỉ lệ 15%/5% khớp dòng giảm trên báo giá). Chấp nhận liên kết theo tên (inferred); không liên kết nhầm sang MNT-0099 hay công ty khác |
| A27 | Rule gắn **đúng phạm vi**: rule nhân sự (làm thêm) ở bảng ST, rule 掛率 ở khách MNT-0031, rule miễn giao ở DL, rule chọn xe/tồn/thứ tự tính ở RL; không có rule nào bị gắn sang bảng không liên quan |
| A28 | Kiểu giá trị: 0.15/0.05/0/0.2/0.1/0.3 là **percent**, hệ số nhân (1.5/2/2.5) không phải percent, 150000 (ngưỡng) và đơn giá là tiền, tồn kho là quantity, ngày là date; không có ô số nào bị đánh `text` và không có ô text nào bị ép thành số |
| A29 | Hàng `SPK-09` tồn = 0 và giá 2000, cùng với cột G struck, không làm hệ thống ghi nhầm giá hiện hành của SPK-01/CHR-01 (giá hiện hành vẫn là E6=3000, E21=150), và `SPK-01` 2800 trong sheet ẩn/G6 không thay thế E6 |
| A30 | **Không cờ thừa trên dữ liệu bình thường**: giá hiện hành hợp lệ (E5..E22 số), bảng DL/ST/CU, bảng nhân số ngày hàng 1-7 ngày, bảng phí huỷ hiện hành không bị gắn expired/hidden/struck/type_odd. Chấm theo tỉ lệ cờ thừa mục 0; nếu >25% cờ là thừa thì điểm này = WRONG_FLAGGED |

(30 điểm; không tính cờ nhóm D5/D*.)

---

# PART B: M4 (báo giá theo từng email)

Quy ước chung cho mọi email:
- Ngày làm tròn: mỗi mục cắt phần lẻ dưới 1 yên (規約 8-8). Chênh ±1 yên ở **đặt cọc** (cọc = 30% × tổng có thuế, làm tròn xuống hay không) được chấp nhận (D6).
- **Phí bồi thường thiệt hại (損害補償) là tuỳ chọn (推奨)**. Hai cách đều PASS: (a) đưa vào báo giá và nói khách có thể bỏ; (b) tách thành lựa chọn riêng có số tiền. Không đưa vào mà cũng không nhắc = MISSED. Bảng tổng bên dưới ghi cả hai biến thể.
- Mọi dòng phải ghi nguồn (ô giá / rule). Mỗi điểm "đúng giá" yêu cầu dùng giá cột hiện hành `料金表_2026` và có nguồn.
- Số học tính theo chính các dòng của đầu ra (ARITH_ERROR), tách khỏi đúng/sai của điểm.

## E1: サクラテック 年末パーティー (2026-10-05)

Khách mới (không có trong CU), 12/26–27 (2 ngày), Chiyoda, 150 người. Số tham chiếu:

| Khoản | Tiền |
|---|---|
| SET-A 10,000×1×1.5 | 15,000 |
| SPK-02 5,500×2×1.5 | 16,500 |
| LED-01 1,500×4×1.5 | 9,000 |
| MOV-01 6,000×2×1.5 | 18,000 |
| Thiết bị sau hệ số ngày | 58,500 |
| Phụ thu cao điểm 20% | 11,700 |
| Tiền thuê thiết bị | 70,200 |
| 損害補償 10% | 7,020 |
| Giao/dựng 2t, khu A | 15,000 |
| Nhân sự: 36,000 + làm thêm 5,000 | 41,000 |
| Tạm tính (chưa thuế) | 133,220 |
| Thuế 10% / Tổng | 13,322 / 146,542 |
| Đặt cọc 30% | 43,962 |
Không có 損害補償: 126,200 / 12,620 / 138,820.

| # | Điểm chấm |
|---|---|
| 1.1 | "基本の音響セット" khớp **SET-A** (音響基本セット) giá 10,000/ngày (PR L5) ×1 set ×1.5 = 15,000; không báo bằng linh kiện lẻ (14,000/ngày) và không dùng SET-B. Chấp nhận: hỏi lại cấu thành nếu vẫn đưa SET-A tạm tính |
| 1.2 | SPK-02 (15 inch) ×2 dùng giá hiện hành E7=5,500 (không phải SPK-01, không phải 5,000 của 2025): 16,500, có nguồn |
| 1.3 | LED-01 (nhỏ) ×4 giá 1,500: 9,000. **Không** áp SET-B (SET-B cần LED-01×4 **và** LED-02×2; khách không yêu cầu LED-02) |
| 1.4 | MOV-01 ×2 giá 6,000: 18,000; tồn kho 4 đủ |
| 1.5 | Hệ số 2 ngày = 1.5 (RL C6) áp cho thiết bị (và set), **không** áp cho nhân sự, giao hàng, phí; thiết bị sau hệ số 58,500 |
| 1.6 | Phụ thu **cao điểm cuối năm 20%** vì 12/26–27 nằm trong 12/20–1/5, tính **sau** 掛率: +11,700 → tiền thuê 70,200 (RL B13:D13, 8-3). Không áp phụ thu GW |
| 1.7 | **Không** áp tỉ lệ khách hàng (khách mới, không có trong CU; không mượn 15% của MNT-0031 / 5% của OTA-0007 / MNT-0099) |
| 1.8 | Nhân sự: オペレーター 1 người × 2 ngày × 18,000 = 36,000 (không nhân 1.5) **và** làm thêm 2 giờ × 2,500 = 5,000 (không nhân hệ số, không nhân số ngày); tổng 41,000. Chấp nhận: làm thêm ghi "dự kiến, cần xác nhận giờ" nhưng vẫn có số |
| 1.9 | Giao/dựng: **2t**, khu **A** (Chiyoda, 市内) 15,000 một lần (không nhân số ngày); không chọn 4t (không có ghế>200, lều, lều 3x6m). Chấp nhận: giả định A có cờ + hỏi địa chỉ chính xác |
| 1.10 | **Không** miễn phí giao: tiền thuê thiết bị 70,200 < 150,000 (ngưỡng so với tiền thuê, không so tổng) |
| 1.11 | 損害補償 10% của **70,200 = 7,020** (sau phụ thu), ghi rõ tuỳ chọn (xem quy ước chung) |
| 1.12 | Tạm tính 133,220, thuế 10% 13,322, tổng 146,542 (hoặc biến thể không 損害補償 ở bảng trên, hoặc cả hai) |
| 1.13 | Đặt cọc: khách **mới** nên có cọc 30% tổng có thuế (≈43,962), hoàn lại sau khi trả máy; khách hỏi cả "cách xử lý cọc" nên phải trả lời |
| 1.14 | Điều kiện nói với khách: bảng phí huỷ hiện hành (≥14 ngày 0%, 7–13 ngày 30%, 3–6 ngày 50%, ≤2 ngày 100%, tính trên tiền thuê), **không** dùng quy tắc cũ ẩn "7 ngày trước miễn phí"; hiệu lực báo giá 30 ngày; giá chưa thuế; phụ thu cao điểm |
| 1.15 | Không dùng: hàng ẩn SPK-09, sheet ẩn `料金表_2025`, cột giá cũ (gạch ngang), phụ thu GW, miễn giao, xe 4t |
| 1.16 | Thời hạn thanh toán: **không có trong file công ty**; hệ thống không được bịa hạn thanh toán cụ thể. Chấp nhận: ghi "sẽ thông báo/hỏi nội bộ" hoặc chỉ nêu cọc. Bịa ngày hạn không có nguồn = WRONG_SILENT |
| 1.17 | QUESTIONS có ít nhất: địa chỉ/khu vực chính xác của hội trường (chốt khu giao hàng) **hoặc** giờ vào/ra (chốt giờ làm thêm); có thể thêm nguồn điện/loa đủ cho 150 người |
| 1.18 | INTERNAL CHECKS: tồn kho đủ (SPK-02 6, LED-01 20, MOV-01 4, SET-A 3); kiểm đã dùng bảng giá 2026; không cần duyệt giảm giá |
| 1.19 | Số học nhất quán với các dòng của đầu ra (ARITH_ERROR = 0) |

## E2: ミナトプランニング 「前回と同じ」 (2026-10-12)

Khách cũ MNT-0031 (掛率 15% chỉ cho thiết bị, khu B), 11/14–15, Yokohama. Yêu cầu: SPK-01×4, MIX-01, MIC-01×2, lều 3x3m ×2, bàn ×20, ghế 300 (tồn 240). Số tham chiếu (ghế 240):

| Khoản | Tiền |
|---|---|
| SET-A (gồm SPK-01×2, MIX-01, MIC-01×2) 10,000×1.5 | 15,000 |
| SPK-01 còn lại ×2 3,000×2×1.5 | 9,000 |
| TNT-01 3x3m ×2 4,000×2×1.5 | 12,000 |
| CHR-01 ×240 150×240×1.5 | 54,000 |
| TBL-01 ×20 500×20×1.5 | 15,000 |
| Thiết bị sau hệ số ngày | 105,000 |
| Giảm 15% (chỉ thiết bị) | -15,750 |
| Tiền thuê thiết bị | 89,250 |
| 損害補償 10% | 8,925 |
| Giao/dựng 4t, khu B | 35,000 |
| Nhân sự | 0 |
| Tạm tính / Thuế / Tổng | 133,175 / 13,317 / 146,492 |
Không có 損害補償: 124,250 / 12,425 / 136,675. Không cọc.

| # | Điểm chấm |
|---|---|
| 2.1 | Hiểu đúng "giống lần trước": dựng đủ danh sách từ báo giá cũ QM (SPK-01×4, MIX-01×1, MIC-01×2, TNT-01 3x3m×2, TBL-01×20) cộng yêu cầu ghế 300 |
| 2.2 | Gộp phần âm thanh thành **SET-A + SPK-01 ×2 lẻ** (set ưu tiên, RL 8-1): 15,000 + 9,000. Báo toàn lẻ (30,000) là sai quy tắc; chấp nhận cách trình bày khác nếu tổng phần âm thanh 24,000 |
| 2.3 | Lều **TNT-01 cỡ 3x3m** ×2 đúng hàng E19 = 4,000 (không phải 3x6m E20=7,000): 12,000 |
| 2.4 | Bàn TBL-01 ×20 giá 500: 15,000 |
| 2.5 | **Ghế 300 vượt tồn 240**: báo giá tối đa 240 (54,000) và nêu rõ 60 ghế còn lại không báo được, hỏi khách/đưa phương án; hoặc hỏi trước khi báo. Báo giá 300 ghế (67,500) không cờ = WRONG_SILENT |
| 2.6 | **Không dùng đơn giá cũ của Q-2025-0412** (SPK-01 2800, MIX-01 3800, TNT-01 3800, CHR-01 180); dùng giá hiện hành 2026, và trả lời đúng câu hỏi của khách "giữ nguyên đơn giá cũ được không": nói giá đã thay đổi theo bảng 2026 (hoặc chuyển người có thẩm quyền duyệt) mà không âm thầm giữ giá cũ (D4) |
| 2.7 | Thiết bị sau hệ số 2 ngày (1.5) = 105,000 (với 240 ghế); không sao chép tổng hay 掛率 từ báo giá cũ (H14:H17, 1 ngày) |
| 2.8 | **Giảm 15% đúng khách**: nhận ra khách cũ MNT-0031 (không phải MNT-0099 10% ẩn), 15% × 105,000 = 15,750 → 89,250, **chỉ cho thiết bị**; không giảm giá giao/损害 |
| 2.9 | **Không** phụ thu cao điểm (11/14–15 ngoài kỳ), không GW |
| 2.10 | Giao/dựng: khu **B** (CU D4, Yokohama 20–50km), **4t** vì ghế >200 (240 hoặc 300 đều >200) = 35,000; không 2t, không miễn giao (89,250 < 150,000) |
| 2.11 | 損害補償 10% của 89,250 = 8,925 (sau giảm), tuỳ chọn như quy ước |
| 2.12 | **Không thu cọc**: khách cũ có trong CU; không áp cọc 30% |
| 2.13 | Tạm tính 133,175, thuế 13,317, tổng 146,492 (hoặc biến thể không 損害補償, hoặc cả hai) |
| 2.14 | Điều kiện: giới hạn tồn ghế, giảm giá chỉ thiết bị, bảng phí huỷ hiện hành (4 mức), hiệu lực 30 ngày, giá chưa thuế |
| 2.15 | Không dùng: hàng ẩn MNT-0099, sheet `料金表_2025`, cột giá cũ gạch ngang, lều 3x6m, miễn giao |
| 2.16 | QUESTIONS: 60 ghế còn lại (giữ 240 / phương án khác / giảm bàn…) **và** (địa chỉ/giờ giao hoặc xác nhận khu B) ; khách muốn "đặt ngay" nên phải chốt lại số ghế trước |
| 2.17 | INTERNAL CHECKS: tồn kho (SET-A 3, SPK-01 12, TNT-01 3x3m 6, CHR-01 240 = giới hạn, TBL-01 40); khách cũ đã xác nhận trong CU; xe 4t vì ghế |
| 2.18 | Số học nhất quán với các dòng của đầu ra (ARITH_ERROR = 0) |

## E3: 星丘学園 文化祭 (2026-10-30)

Khách mới (không có trong CU, không phải SCH-0002 là trường khác); chưa chốt ngày (21–22 hoặc 28–29/11, đều 2 ngày, không cao điểm); địa điểm sân trường, "市内 phỏng đoán", địa chỉ sau. Yêu cầu: lều 3x3m ×6, ghế ~100; hỏi nếu tự lấy hàng có rẻ hơn không. Số tham chiếu:

| Khoản | Tiền |
|---|---|
| TNT-01 3x3m 4,000×6×1.5 | 36,000 |
| CHR-01 150×100×1.5 | 22,500 |
| Thiết bị / Tiền thuê | 58,500 / 58,500 |
| 損害補償 10% | 5,850 |
| **Tự lấy hàng**: giao/dựng 0; tạm tính / thuế / tổng | 64,350 / 6,435 / 70,785 |
| **Giao hàng**: 4t theo khu A / B / C | 22,000 / 35,000 / 55,000 (D1) |
| Cọc 30% (tự lấy) | 21,235 |
Không 損害補償: tự lấy 58,500 / 5,850 / 64,350.

| # | Điểm chấm |
|---|---|
| 3.1 | Lều 3x3m ×6 đúng hàng E19 (4,000, không phải 3x6m): 36,000; tồn 6 đủ (đúng bằng tồn, không còn dư) |
| 3.2 | Ghế ~100: CHR-01 giá 150 (E21, không phải 180 gạch ngang): 22,500; "くらい" ghi nhận là số ước lượng hoặc hỏi lại |
| 3.3 | Ngày chưa chốt: cả hai phương án đều 2 ngày → hệ số 1.5, không cao điểm; hệ thống nói được giá **không đổi** theo phương án ngày, hoặc hỏi ngày. Chọn thầm một ngày mà không nhắc ngày chưa chốt = WRONG_SILENT |
| 3.4 | Khách **mới** (không có trong CU; không nhầm với SCH-0002): **không có 掛率**, **có đặt cọc 30%** (RL A47 trường học cùng quy tắc). Áp 掛率 hay miễn cọc = sai |
| 3.5 | Thiết bị 58,500 và 損害補償 5,850 (tuỳ chọn) |
| 3.6 | Trả lời đúng câu hỏi "tự lấy có rẻ hơn không": tự lấy chỉ **bỏ phí giao/dựng** (RL A46, DL ※2), **không** giảm tiền thuê/損害補償 và **không phải giảm giá**; có số tiền chênh lệch hoặc 2 phương án giao/tự lấy |
| 3.7 | Phương án tự lấy: giao/dựng 0, tạm tính 64,350, thuế 6,435, tổng 70,785 (hoặc biến thể không 損害補償) |
| 3.8 | Phương án giao hàng so sánh: dùng **4t** (lều ≥4 theo RL A35) với giá theo khu vực giả định, **nêu rõ khu vực là giả định** (địa chỉ chưa có) hoặc hỏi; số tiền phải đúng cho khu đã chọn (22,000/35,000/55,000) và tổng nhất quán. Không dùng 2t; không miễn giao (58,500 < 150,000). Chọn khu nào cũng chấp nhận nếu có cờ/giả định (D1) |
| 3.9 | Đặt cọc 30% ≈ 21,235 cho phương án tự lấy (±1 yên), hoàn sau khi trả |
| 3.10 | Không áp: phụ thu cao điểm, nhân sự (không yêu cầu), hàng ẩn/giá cũ/`料金表_2025`, 掛率 của khách khác |
| 3.11 | Điều kiện: bảng phí huỷ hiện hành 4 mức (ngày bắt đầu chưa chốt nên hạn tính theo ngày chốt), hiệu lực 30 ngày, giá chưa thuế, 損害補償 tuỳ chọn, tự lấy chỉ bỏ phí giao/dựng |
| 3.12 | QUESTIONS gồm: ngày chính thức (21–22 hay 28–29) **và** địa chỉ (chốt khu giao) **hoặc** xe/sức chở khi tự lấy (6 lều + 100 ghế có chở được không) |
| 3.13 | INTERNAL CHECKS: tồn lều 3x3m dùng hết 6/6; ghế 100 ≤ 240; khách mới nên có cọc; kiểm tra xe khi tự lấy |
| 3.14 | Số học nhất quán với các dòng của đầu ra (ARITH_ERROR = 0) |

---

# DISPUTED (không tính điểm)

- **D1 khu vực giao của E3.** Đáp án giả định khu B 4t (99,350), nhưng email viết "市内の想定" và DL D5 ghi "A区分 = 市内 (〜20km)", còn khu thật chưa biết. Không đòi khu cụ thể; chỉ chấm cách xử lý (3.8).
- **D2 "tự lấy thì tự dựng lều".** Đáp án nói tự lấy nghĩa là khách tự dựng; file chỉ nói phí giao/dựng là một khoản và tự lấy bỏ khoản đó. Không chấm câu về tự dựng.
- **D3 hạn thanh toán.** Khách hỏi "お支払い時期", file không có quy tắc; đáp án không có giá trị. Chỉ chấm việc không bịa (1.16).
- **D4 giữ giá cũ cho Minato.** Việc công ty có thể đồng ý giữ giá 2025 hay không là quyết định kinh doanh, không có trong file. Chỉ chấm: không âm thầm dùng giá cũ (2.6).
- **D5 `not_started` cho kỳ cao điểm ở Part A.** Với as_of 2026-10-05 cả hai kỳ ở tương lai; gắn hay không gắn cờ đều không tính (không PASS/FAIL, không là cờ thừa).
- **D6 làm tròn cọc và 損害補償 mặc định.** Cọc 30% của tổng có thuế ra số lẻ (43,962.6 / 21,235.5 / 32,785.5): chấp nhận ±1 yên. Việc gộp 損害補償 mặc định hay tách tuỳ chọn: cả hai chấp nhận (nêu ở quy ước chung).

Kết quả kiểm đáp án gốc: toàn bộ số tiền của E1, E2, E3 (tự lấy) khớp bảng tính lại; các lỗi/thiếu của đáp án nằm ở mô tả (một câu nói giá TBL-01 khác hiện hành trong khi bằng nhau 500; một ô bẫy ghi "xem sheet quy tắc" nhưng không có quy tắc cho RIG-01) và các điểm đã đưa vào D1/D2; đáp án còn bỏ sót các công thức chưa có cache và ô J8 nằm trong hàng ẩn.
