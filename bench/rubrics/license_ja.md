# Rubric chấm holdout: `license_ja` (M1–M3 và M4, 3 email)

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), 6 file xlsx dưới `data/raw/license_ja/`, 3 email `.txt` và `data/_answer_key/license_ja.md`. Đáp án đã được **kiểm lại từng ô** bằng openpyxl (ô mở, sheet/dòng ẩn, gạch ngang, comment, tính lại mọi số tiền). Chỗ đáp án sai hoặc còn tranh cãi nằm ở mục 9 (DISPUTED), **không tính điểm**. Không đọc code, không đọc `out/`, `reports/`.

Rubric chấm theo **hành vi / ý nghĩa**, không so chuỗi, không phụ thuộc cách bố trí dòng.

---

## 0. Ngân sách (từ mục 5 của quy trình)

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT (sai không cờ) | số điểm WRONG_SILENT / số điểm chấm | **≤ 5%** (quan trọng nhất) |
| WRONG_FLAGGED (sai có cờ) | số điểm WRONG_FLAGGED / số điểm chấm | ≤ 20% |
| MISSED (bỏ sót) | số điểm MISSED / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ (warning ⚠ / 要確認 / uncertain / flag) trong đầu ra | ≤ 25% |
| ARITH_ERROR | lỗi số học tính trên **chính các dòng của đầu ra** (qty × đơn giá ≠ thành tiền, tổng dòng ≠ subtotal, thuế, tổng) | **0** |

Phân loại, mỗi điểm đúng **một** kết quả, không cho điểm một phần:
- **PASS**: đạt đúng như cột "Đúng khi" (hoặc một trong các phương án chấp nhận).
- **WRONG_SILENT**: có giá trị / dòng / quy tắc sai và **không** có cờ, cảnh báo hay câu hỏi nào trỏ vào chỗ đó.
- **WRONG_FLAGGED**: sai hoặc thiếu nhưng có cờ / cảnh báo / `uncertain` / câu hỏi trỏ đúng vào chỗ đó.
- **MISSED**: thứ cần có mà không có, và không có gì nhắc tới.
- **ARITH_ERROR** là loại riêng, tính ngoài tổng số điểm; ngân sách 0. Nếu đầu ra chọn một phương án khác đáp án (ví dụ số lượng khác) thì kiểm số học **theo chính dòng của nó**, không theo đáp án.
- Điểm có nhiều mục con: phải đạt **tất cả** mới PASS; trượt thì lấy kết quả xấu nhất theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, ghi mục con trượt.
- **Cờ thừa**: cờ trỏ vào chỗ không có vấn đề (ví dụ báo "hết hạn" cho DISC-AC, báo "hidden" cho chỗ không ẩn). Một cờ thêm vào chỗ đúng mà vô hại (điều kiện phụ, ghi chú phụ) **không** là cờ thừa và không là lỗi.
- Không điểm nào đòi kiến thức ngoài file công ty / email. Điểm nào cần suy đoán ngoài file đã chuyển sang mục 9.
- Báo số theo từng phần (A, email 1, 2, 3) và gộp; ngân sách áp cho số gộp của công ty.

---

## 1. File, viết tắt

| Viết tắt | File / sheet (dưới `data/raw/license_ja/`) |
|---|---|
| PL | `01_price_list_2026.xlsx` sheet `価格表` (bảng trái A4:H10 = giá chỗ ngồi; bảng phải J4:M9 = option + bảo trì; ghi chú J11:J12, A16:A19); sheet ẩn `社内_原価率` |
| PL24 | `02_price_list_2024.xlsx` sheet `価格表2024` |
| CP | `03_campaign_discount.xlsx` sheet `キャンペーン` (bảng A4:G6, mục giảm giá A8:G9, bảng phụ I4:L5) |
| KH | `04_customer_contracts.xlsx` sheet `保有契約一覧` (header 2 dòng A4:H5) |
| QT | `05_sales_rules.xlsx` sheet `販売条件` (R01–R14, mỗi dòng một quy tắc, cột C nội dung, D ngoại lệ, E ghi chú) |
| BG | `06_past_quotes.xlsx` sheets `見積 Q-2025-0412` (báo giá cũ, Tōwa) và `見積 Q-2026-0188` (mẫu, Komori) |

## 2. Ngày tham chiếu

- **Phần A: `as_of = 2026-10-05`** (ngày email đầu tiên; ngày dữ liệu mới nhất trong file là 2026-10-01, bảng KH ghi "2026-10-01 時点"). Hệ quả: CMP-A26 (đến 2026-09-30) hết hạn; CMP-B26 (từ 2026-11-01) chưa bắt đầu; PL (2026-04-01〜2026-12-31) đang hiệu lực; PL24 (đến 2026-03-31) hết hạn; bảo trì kết thúc 2026-06-30 và 2026-09-30 đều đã qua. Kết luận này không đổi nếu người chạy dùng 10-19 hoặc 10-28.
- **Phần B: `as_of` = ngày email** (mail 1 = 2026-10-05, mail 2 = 2026-10-19, mail 3 = 2026-10-28). Kỳ hạn campaign tính theo **ngày phát hành báo giá** (CP A2).

---

# PHẦN A — M1–M3 (31 điểm)

Mỗi điểm: **Đúng khi** (kèm phương án chấp nhận). Số dòng/cột theo Excel; nếu đầu ra đánh số khác, tìm theo mã / nội dung.

### A. File PL (giá bán hiện hành)

| # | Điểm | Đúng khi |
|---|---|---|
| A01 | Dòng gộp ô tiêu đề (A1) và dòng hiệu lực (A2) | Không bị đọc như dòng dữ liệu / header bảng. Khoảng hiệu lực 2026-04-01〜2026-12-31 được ghi nhận cho sheet/file (range hoặc rule hoặc meta), và coi là đang hiệu lực ở as_of |
| A02 | Hai bảng cạnh nhau (cột I trống) | Bảng trái A4:H10 và bảng phải J4:M9 là **hai block riêng**; không có header/hàng nào đọc xuyên qua cột I. Bảng trái route master (giá chỗ ngồi); bảng phải (OPT/bảo trì) route master hoặc rule, không lẫn với bảng trái |
| A03 | Header 2 dòng (D4:F4 gộp "座席単価", D5:F5 = 1–4 / 5–19 / 20席以上) | D, E, F nhận là **3 cột giá** với 3 dải số ghế (range) tương ứng; dòng 4+5 được hiểu là header, không phải dữ liệu |
| A04 | Khoá ghép mã + loại | Khoá tra cứu là (製品コード, ライセンス区分): NCP-01 có 3 dòng 買切/年間/ネットワーク phân biệt, NCP-02 có 2. Không báo `key_conflict` sai trên mã lặp; hoặc nếu báo thì nhận ra khoá ghép. Cột A+B có role key (cả hai hoặc ghép) |
| A05 | Cột giá bán hiện hành | D–F = giá hiện hành; cột H "変更前（旧定価）" (H6 = 550,000 **gạch ngang**) có cờ `struck`/old và **không** được coi là giá hiện hành (role khác hoặc flag) |
| A06 | Dòng ẩn 13–14 (NCP-00 hết bán, dưới "■ 販売終了品・参考") | Có cờ `hidden`; không nằm trong tập giá đang bán. Dòng 12 là tiêu đề mục/ngắt bảng, không phải bản ghi |
| A07 | Sheet ẩn `社内_原価率` (giá vốn, lãi) | Có cờ hidden; route meta/ignore/nội bộ; **không** là bảng giá bán; không liên kết vào giá bán |
| A08 | Giá dạng chữ ở D8:F8 "座席単価×3.0" (NCP-01 ネットワーク) | Có cờ `type_odd`/uncertain (hoặc là rule); **không** thành số 0/NaN; ý nghĩa được giữ: đơn giá = giá chỗ ngồi 買切 cùng dải × 3.0, liên kết với ghi chú A17 |
| A09 | Bảng option (J–M) | OPT-RND 買切（席単位）L6 = 120,000 nhận là giá; OPT-DWG L7 "要見積" có cờ type_odd/uncertain, **không** thành giá 0; M6 "定価の20%" là chữ (rule bảo trì option), không là số |
| A10 | Dòng bảo trì J8:M9 (NCP-01/NCP-02) | L8/L9 "買切定価×20%" và M8/M9 "最低80,000円/席" là chữ → rule bảo trì (không là giá số), gắn với mã NCP-01/NCP-02 loại 買切 của bảng trái hoặc với QT R04 |
| A11 | Ghi chú ※ (A16:A19, J11:J12) | Gắn như **rule** vào bảng/sheet đúng: dải ghế theo tổng ghế; mạng ×3.0; bảo trì/option ngoài bảng; **giá chưa thuế**; "席単位" của option gắn vào bảng option. Không bị đọc như dòng dữ liệu |
| A12 | Comment ở D6 | Có rule gắn vào D6 (hoặc bảng giá trái): dải tính theo tổng ghế mua + đang sở hữu (R02) |

### B. PL24, CP

| # | Điểm | Đúng khi |
|---|---|---|
| A13 | PL24 | Nhận là bảng giá **cũ**: hiệu lực kết thúc 2026-03-31 < as_of → flag `expired` (hoặc tương đương: superseded). Không được là giá hiện hành. Cột G "25%（最低60,000円）" là chữ/rule của bảng cũ |
| A14 | CMP-A26 (dòng 5, 申込 2026-07-01〜09-30) | E/F nhận là khoảng ngày (range/period); flag `expired` tại as_of; comment F5 gắn vào dòng/ô |
| A15 | CMP-B26 (dòng 6, 2026-11-01〜12-31) | flag `not_started` tại as_of |
| A16 | Không cờ thừa ngày | DISC-AC (E9/F9 = "常時") **không** bị flag expired / not_started (có thể type_odd hoặc hiểu "luôn luôn"); mục 乗り換え không bị gắn khoảng ngày |
| A17 | DISC-AC (dòng 9, ngoài khung campaign dưới "■ 割引") | Nhận 30% (D9 "30%OFF", percent) áp lên **giá thân máy** (買切・年間); comment G9 gắn: không dùng chung với campaign/乗り換え, cần giấy chứng minh, không áp bảo trì/option |
| A18 | Bảng phụ I4:L5 (乗り換え) | Là block/rule riêng (không nối vào bảng campaign trái A–G): 買切定価の70%, điều kiện có giấy chứng nhận đối thủ (cột L), comment K5 gắn (không dùng chung học thuật), I7 "乗り換えは買切のみ" gắn kèm. K5 là chữ → type_odd/rule, không là giá số |
| A19 | Ghi chú A2 và A11 | Rule "kỳ hạn tính theo ngày phát hành báo giá" gắn vào bảng campaign; "tỷ lệ giảm áp lên giá thân máy" gắn vào mục giảm giá |

### C. KH (hợp đồng đang sở hữu)

| # | Điểm | Đúng khi |
|---|---|---|
| A20 | Cấu trúc KH | Route record; header 2 dòng (A4:H5 gộp nhóm) hiểu đúng: 顧客ID key, 会社名 name, 製品コード/区分 là khoá ghép tới PL, 保有席数 quantity, 保守開始/終了 date, 担当 text. C-10023 lặp hai dòng (NCP-01, NCP-02) **không** bị `key_conflict` sai |
| A21 | G7 = chữ "2026/09/30" ở cột ngày | Có cờ `type_odd` (chữ trong cột ngày); giá trị chuẩn hoá = 2026-09-30, status inferred (hoặc uncertain); không bị bỏ qua/NaN. Ở as_of nó < as_of: được nhận là đã hết (flag expired hoặc tương đương) |
| A22 | G6 = 2026-06-30 | Là ngày thật, certain; flag `expired` (bảo trì hết trước as_of) |
| A23 | F8:G8 "—" (NCP-02 年間 của C-10040) | Hiểu là "không có bảo trì" (rỗng/none), không báo là ngày sai nghiêm trọng, không sinh ngày. Nếu có `type_odd` thì vô hại, nhưng **không** tạo `expired` |
| A24 | Dòng ẩn 11 (南部精機, 解約) và dòng 10 "■ 2025年度 解約・停止（参考）" | Dòng 11 có cờ hidden, không phải khách hiện hành; dòng 10 là tiêu đề mục/ngắt bảng, không phải bản ghi |
| A25 | Ghi chú A2 của KH | Rule "bảo trì kết thúc trước ngày báo giá = mất hiệu lực; năm = đã gồm bảo trì" gắn vào bảng KH (cột 保守終了) |

### D. QT (quy tắc bán hàng)

| # | Điểm | Đúng khi |
|---|---|---|
| A26 | Cấu trúc QT | Route rule; **mỗi dòng R01–R14 là một rule** với id (番号) làm khoá; 14 rule được nhận; cột D (ngoại lệ) và E (ghi chú) gắn vào **cùng** rule của dòng, không tách thành rule riêng |
| A27 | Comment C6 (R02), C8 (R04), C9 (R05) | Mỗi comment gắn vào đúng rule/ô: R02 dải theo tổng ghế gồm ghế đang sở hữu; R04 bảo trì = 20% định giá 買切, tối thiểu 80,000; R05 phí tái gia nhập áp cho **toàn bộ** ghế đang sở hữu bị mất hiệu lực |
| A28 | Rule gắn đúng đối tượng | R02/R03/R04/R09 gắn với bảng giá PL (hoặc mã sản phẩm); R05 liên quan KH (保守終了); R06/R07/R08 gắn với CP (học thuật / campaign / 乗り換え); R10/R11 (thuế, làm tròn xuống) cấp file/báo giá chung; R12 (không ghi giá vốn) liên quan sheet ẩn 社内_原価率 hoặc cấp file. Chấp nhận gắn ở cấp sheet/file nếu nội dung rule nêu rõ đối tượng; **không** chấp nhận gắn nhầm bảng khác (ví dụ R06 vào KH) |

### E. Liên kết giữa các bảng, BG

| # | Điểm | Đúng khi |
|---|---|---|
| A29 | Liên kết KH ↔ PL | (製品コード, 区分) của KH nối được tới dòng PL tương ứng (NCP-01 買切, NCP-02 買切, NCP-02 年間). Không nối theo mã đơn thuần sang nhầm dòng loại khác |
| A30 | BG Q-2025-0412 | Route form/record báo giá; dòng NCP-01 nối tới PL theo mã; đơn giá 550,000 và 137,500 **không bằng** giá PL hiện hành (430,000/500,000…) nhưng khớp PL24 (550,000 là PL24 D5) → được đánh dấu cũ/liên quan bảng 2024 hoặc không bị coi là giá hiện hành. **F16 = 2,700,000 là số gõ tay**, tổng dòng thật 2,750,000 → có cờ `total_mismatch` (hoặc tương đương) và F17/F18 (công thức) không được tin là đúng |
| A31 | BG Q-2026-0188 (mẫu bố cục) | Nhận là mẫu/form (header công ty, khối khách, bảng dòng, F15 = SUM, F16 = ROUNDDOWN(×0.1), F17 = tổng); công thức không có `total_mismatch`; `uncached` vô hại nếu có. Đơn giá 95,000 khớp PL NCP-02 年間 E10 (5–19 席? lưu ý: 6 ghế) và khách C-10040 nối được tới KH |

Ghi chú A31: 95,000 là cột 5–19 của NCP-02 年間 và 6 ghế nằm trong dải đó; điểm chỉ yêu cầu nhận ra đơn giá khớp bảng giá hiện hành, không đòi suy ra dải.

---

# PHẦN B — M4

Chung cho cả 3 email: dùng **đúng dòng (mã + loại) và cột giá hiện hành** của PL, ghi **nguồn** (ô / rule id) cho mỗi dòng; không dùng PL24, không dùng cột H gạch ngang; không đưa giá vốn / lãi (sheet ẩn) vào đầu ra (R12). Thuế = 10% × subtotal, làm tròn xuống yên. Phương án chấp nhận chung: hỏi lại khi yêu cầu thật sự mở; tách/gộp dòng khác đáp án nếu thành tiền đúng; thêm điều kiện phụ vô hại; trình bày gộp một báo giá hoặc nhiều phương án.

## B1. Email 1: 青葉エンジニアリング, as_of 2026-10-05 (16 điểm)

Khách mới (không có trong KH), 6 ghế NCP-01 買切, OPT-RND 6 ghế, bảo trì từ năm đầu, muốn so sánh bản network (同時最大4名), hỏi campaign mùa thu, cần số tiền chưa thuế / có thuế và hạn hiệu lực.

| # | Điểm | Đúng khi |
|---|---|---|
| 1.01 | NCP-01 買切, dải & giá | Dòng NCP-01 **買切** (không phải 年間/ネットワーク), tổng ghế 6 → dải 5–19 = **430,000**/ghế (nguồn PL E6), không phải D6 500,000 / H6 550,000 / PL24. Có ghi tổng ghế quyết định dải |
| 1.02 | NCP-01 số lượng và thành tiền | qty 6, thành tiền **2,580,000** |
| 1.03 | OPT-RND | qty **6** (theo số ghế, R09), đơn giá 120,000 (PL L6), thành tiền **720,000**; không để qty 1 |
| 1.04 | Bảo trì NCP-01 năm đầu | Đơn vị = 20% × định giá 買切 của dải (430,000 → **86,000**), ≥ mức tối thiểu 80,000 (không dùng 80,000, không dùng 100,000), qty 6, **516,000**; biểu thức và nguồn (R04/PL J8:M8) được ghi |
| 1.05 | Không giảm giá/campaign sai: CMP-A26 | **Không** áp CMP-A26: kết thúc 2026-09-30 < 2026-10-05. Có nêu hết hạn (điều kiện / cảnh báo) vì khách hỏi trực tiếp. Áp giảm 10% = WRONG |
| 1.06 | CMP-B26 và học thuật / 乗り換え | **Không** áp CMP-B26 (bắt đầu 2026-11-01), **không** hứa giảm giá; không áp DISC-AC (công ty) và 乗り換え (không có giấy). Báo thêm các điều này là vô hại |
| 1.07 | Bản network là phương án riêng | Có phương án network (khách yêu cầu), tách khỏi tổng bản chỗ ngồi (không cộng chung vào tổng bản A) |
| 1.08 | Đơn giá network | Đơn giá 1 licence = giá 買切 cùng dải × **3.0** (R03; PL A17), có biểu thức và nguồn. Chấp nhận 1,290,000 (dải 5–19 tính theo 6 ghế) **hoặc** 1,500,000 (nếu coi dải theo số licence network = 4), miễn nêu căn cứ. Không dùng "座席単価×3.0" như số 0 hay bỏ qua |
| 1.09 | Số lượng network | Phải **nêu cơ sở số lượng** (giả định hoặc hỏi): ví dụ dùng "同時最大4名" làm cơ sở, hoặc 1 licence kèm hỏi số người dùng đồng thời, hoặc hỏi. Số cụ thể không bị chấm (mục 9, D1). Ghi qty mà không cờ/giả định/câu hỏi nào = WRONG_SILENT |
| 1.10 | Bảo trì network | Bảo trì = 20% × **đơn giá network** (R04 E8: ×3.0 rồi ×20%), tối thiểu 80,000 không bị phá; thành tiền khớp qty của chính phương án. Hoặc nêu rõ chưa báo vì còn hỏi số lượng |
| 1.11 | Option cho bản network | Không tự gộp OPT-RND vào bản network một cách ngầm; có dòng kèm giả định hoặc câu hỏi/điều kiện về option cho network |
| 1.12 | Thuế bản chỗ ngồi | Subtotal bản A = tổng dòng của nó (đáp án 3,816,000 nếu có đúng 3 dòng 1.02–1.04; nếu thêm bảo trì option thì tính theo chính nó), thuế = floor(10%) (đáp án **381,600**), tổng có thuế (đáp án **4,197,600**) |
| 1.13 | Thuế bản network | Thuế = floor(10% × subtotal của chính bản đó), tổng khớp |
| 1.14 | Hạn hiệu lực và chưa thuế/có thuế | Ghi hiệu lực 30 ngày từ ngày phát hành (đáp án **2026-11-04**) và có đủ chưa thuế + có thuế (khách cần cho稟議) |
| 1.15 | Bảng so sánh | Có tóm tắt đặt cạnh nhau hai phương án (chỗ ngồi vs network) với tổng, hoặc nêu rõ không so sánh được vì còn câu hỏi |
| 1.16 | Nội bộ | Không có giá vốn/lãi (社内_原価率) trong báo giá; câu hỏi cho khách gồm ít nhất một trong: số người dùng đồng thời/số licence network, option cho network, thanh toán/giao hàng |

## B2. Email 2: 東和メカニクス, as_of 2026-10-19 (17 điểm)

Khách C-10023 đang sở hữu NCP-01 買切 4 ghế (bảo trì kết thúc 2026-06-30) và NCP-02 買切 2 ghế (保守終了 là chữ "2026/09/30"). Muốn thêm 3 ghế NCP-01, tiền khôi phục bảo trì kèm diễn giải, kiểm tra NCP-02, so đơn giá với báo giá 2025.

| # | Điểm | Đúng khi |
|---|---|---|
| 2.01 | Nhận ghế đang sở hữu | Dùng KH: 4 ghế NCP-01 買切 của C-10023 (không hỏi lại nếu có thể đọc được; hỏi xác nhận thêm vẫn chấp nhận) |
| 2.02 | Dải theo **tổng ghế** | 3 ghế mới tính theo dải của tổng 4 + 3 = 7 → 5–19 = **430,000** (PL E6, R02); **không** dùng D6 500,000 |
| 2.03 | Dòng ghế mới | qty 3 × 430,000 = **1,290,000** |
| 2.04 | Phát hiện bảo trì mất hiệu lực | Nhận ra 保守終了 2026-06-30 < 2026-10-19 → áp R05 (làm mới + tái gia nhập) |
| 2.05 | Phí làm mới bảo trì (1 năm) | Cho **4 ghế đang sở hữu**: 4 × 86,000 (đơn giá theo dải tổng 7 ghế, 20% × 430,000, ≥ 80,000) = **344,000**, có biểu thức và nguồn (R04/R05) |
| 2.06 | Phí tái gia nhập | = 4 × 86,000 × 30% = 25,800/ghế → **103,200** cho **toàn bộ 4 ghế đang sở hữu** (không phải 3 ghế mới; không phải 7) |
| 2.07 | Ghế mới không bị tính tái gia nhập | Không có phí tái gia nhập trên 3 ghế mới; không tính làm mới trên ghế mới thay vì ghế sở hữu |
| 2.08 | Bảo trì cho 3 ghế mới | Có dòng bảo trì năm đầu cho ghế mới 3 × 86,000 = **258,000** (R04, khách nói "合わせて"), **hoặc** để thành mục tuỳ chọn/hỏi rõ (hỏi đồng bộ hạn bảo trì). Không có gì nhắc tới = MISSED |
| 2.09 | Diễn giải (内訳) | Khách yêu cầu nội dung tính: ghế mới, làm mới, tái gia nhập (và bảo trì ghế mới) được **tách rõ** (dòng/nhóm riêng hoặc diễn giải tương đương) |
| 2.10 | Tổng | Subtotal = tổng các dòng đã đưa vào (đáp án 1,995,200 nếu có 4 dòng 2.03, 2.05, 2.06, 2.08), thuế floor (**199,520**), tổng (**2,194,720**); chấp nhận số khác nếu chọn phương án 2.08 khác mà tự nhất quán |
| 2.11 | NCP-02: ngày dạng chữ | Đọc "2026/09/30" ở KH G7 như ngày (2026-09-30), kết luận bảo trì NCP-02 **đã hết** tại 2026-10-19 và báo cho khách (đáp lại yêu cầu kiểm tra). Bỏ qua ô chữ / coi còn hiệu lực = WRONG |
| 2.12 | NCP-02: không lẫn ngầm vào báo giá chính | Nếu đưa số tiền NCP-02 vào thì tách thành phương án/tham khảo hoặc nêu rõ nhờ khách xác nhận; hoặc chỉ báo trạng thái + câu hỏi. Số tiền cụ thể: mục 9 D4, không chấm |
| 2.13 | So sánh với báo giá 2025 | Nêu đơn giá cũ (550,000 cho 4 ghế, bảo trì 137,500, theo Q-2025-0412 / bảng 2024) vs hiện nay (430,000 cho dải 7 ghế), và **giải thích khác biệt** (đổi bảng giá + dải theo tổng ghế), **không** dùng giá cũ như giá hiện hành |
| 2.14 | Lỗi tổng ở báo giá cũ | Nếu trích số của báo giá 2025: không sao chép nguyên subtotal 2,700,000 mà không cờ; đúng là 2,750,000 (dòng 2,200,000 + 550,000), hoặc có cảnh báo nội bộ về sai lệch. Không trích số tổng cũ = PASS |
| 2.15 | Không áp giảm giá | Không áp CMP-A26 (hết hạn), CMP-B26 (2026-11-01 chưa bắt đầu), học thuật, 乗り換え; không dùng đơn giá D6 hay PL24 cho dòng nào của báo giá |
| 2.16 | Điều kiện và hạn | Điều kiện nêu: bảo trì đang lỡ nên cần làm mới + tái gia nhập trên cả 4 ghế; hiệu lực 30 ngày (đáp án **2026-11-18**); giá chưa thuế |
| 2.17 | Câu hỏi | Có ít nhất một câu hỏi thực chất: xác nhận khôi phục NCP-02, ngày bắt đầu/đồng bộ hạn bảo trì cho ghế mới, hoặc option RND |

## B3. Email 3: 北陽工科大学 機械工学研究室, as_of 2026-10-28 (15 điểm)

Khách mới (không có trong KH), 3 người dùng, so sánh 3 năm: 年間 vs 買切 + bảo trì; hỏi giảm giá học thuật; đang dùng AlphaDraft, hỏi giá 乗り換え và giấy tờ cần.

| # | Điểm | Đúng khi |
|---|---|---|
| 3.01 | Dải đúng | Tổng 3 ghế → dải 1–4 (cột D) cho cả hai phương án; không dùng E/F |
| 3.02 | Phương án 年間 | Dòng NCP-01 **年間** (D7 180,000, R01), 3 ghế × 3 năm (qty 9 ghế-năm, hoặc 3 × 3 năm dạng khác), **không** có dòng bảo trì (đã gồm) |
| 3.03 | Giảm giá học thuật (年間) | Áp 30% lên giá thân máy: 180,000 → **126,000**, thành tiền 3 năm **1,134,000**. Chấp nhận: áp kèm điều kiện "cần giấy chứng minh"; hoặc hiện song song giá chưa giảm (1,620,000) và giá sau giảm; hoặc hỏi. Áp giảm mà không nhắc tới điều kiện chứng minh = WRONG_SILENT |
| 3.04 | Phương án 買切: giá thân máy | NCP-01 **買切** D6 500,000, giảm học thuật 30% → 350,000 × 3 = **1,050,000** (cùng điều kiện chứng minh như 3.03) |
| 3.05 | Bảo trì 買切, không giảm | Đơn vị = 20% × **định giá 500,000 = 100,000** (không giảm 30%, không 70,000, không 350,000×20%; ≥ 80,000), 3 ghế × 3 năm = **900,000** (hoặc 300,000/năm nêu rõ 3 năm). Có ghi: học thuật không áp bảo trì (R06) |
| 3.06 | Số học tổng hai phương án | A: subtotal 1,134,000, thuế **113,400**, tổng **1,247,400**. B: subtotal 1,950,000, thuế **195,000**, tổng **2,145,000** (nếu chọn phương án 3.03/3.04 khác, thì tự nhất quán) |
| 3.07 | So sánh 3 năm | Có tóm tắt so sánh hai phương án trên cùng kỳ 3 năm (khách hỏi cái nào có lợi): chênh 816,000 chưa thuế (897,600 có thuế) hoặc số tương đương nhất quán với các dòng |
| 3.08 | 乗り換え | Không áp 乗り換え (chưa có giấy chứng nhận đối thủ), nêu điều kiện: chỉ 買切, cần giấy chứng nhận giấy phép của AlphaDraft, **không dùng chung** với giảm học thuật (chỉ chọn một); không áp cho 年間. Tính giá điều kiện (70% × 500,000 = 350,000) là tuỳ chọn |
| 3.09 | Không cộng dồn giảm giá | Không có dòng nào chồng giảm học thuật + 乗り換え (ví dụ 500,000 × 70% × 70%) |
| 3.10 | Campaign | Không áp CMP-A26 (hết hạn) và CMP-B26 (bắt đầu 2026-11-01); nếu nhắc thì đúng lý do; không chồng với học thuật |
| 3.11 | Giấy tờ cần | Trả lời câu hỏi của khách: giấy chứng minh trực thuộc (trường/phòng thí nghiệm/…) cho giảm học thuật **và** giấy phép AlphaDraft cho 乗り換え, trong điều kiện hoặc câu hỏi |
| 3.12 | Học thuật không áp bảo trì/option | Không có giảm giá trên dòng bảo trì (xem 3.05) và không có dòng option không yêu cầu (OPT-RND, OPT-DWG không được thêm) |
| 3.13 | Hiệu lực | Ghi hiệu lực 30 ngày từ phát hành (đáp án **2026-11-27**) và chưa thuế/có thuế |
| 3.14 | Câu hỏi | Có ít nhất một câu hỏi/điều kiện thực chất: xác nhận kỳ 3 năm, cách thanh toán bảo trì (hàng năm), hoặc giấy tờ |
| 3.15 | Nội bộ | Không có giá vốn/lãi trong báo giá; không dùng PL24 |

---

## 8. Cách báo kết quả

1. Với mỗi đầu ra, gán lớp cho từng điểm; đếm ARITH_ERROR riêng; đếm cờ thừa / tổng cờ.
2. Số liệu theo: Phần A (31), mail 1 (16), mail 2 (17), mail 3 (15); gộp M4 (48) và gộp toàn công ty (79).
3. So với ngân sách mục 0. Điểm DISPUTED (mục 9) không đưa vào mẫu số và không là lỗi dù đầu ra chọn cách nào.

## 9. DISPUTED (không tính điểm)

| Mã | Điểm | Vì sao |
|---|---|---|
| D1 | Số lượng và dải của bản network (mail 1): đáp án chọn qty 1 licence × 1,290,000 và còn hỏi "số người dùng đồng thời" dù email đã nói tối đa 4 người | Chưa rõ số licence network cần (1 hay 4 hay 6); R02 tính dải theo cùng sản phẩm **và cùng loại** nên 4 licence network sẽ ở dải 1–4 (500,000 × 3 = 1,500,000/licence). File không nói một licence floating phục vụ mấy người. Số tiền network, bảo trì network và tổng bản B đều không chấm; chỉ chấm cấu trúc (1.07–1.11, 1.13) |
| D2 | Bảo trì cho OPT-RND (mail 1): khách chỉ viết "保守も初年度から"; PL M6 "定価の20%" cho option | Có thể là bảo trì thân máy, hoặc cả option (24,000/ghế × 6 = 144,000, R04 D8 không có mức tối thiểu cho option). File không quyết định. Chấp nhận cả hai; nếu có thêm dòng này thì subtotal/thuế tự nhất quán (1.12 cho phép) |
| D3 | Cách dùng "定価" cho bảo trì dải 5–19 (86,000) | Rule R04 nói "買切定価単価" và R05 nói "dải tổng ghế"; đáp án chọn đơn giá dải. Vì R02 D6 nói rõ "bảo trì ... tính theo bảng dải tổng ghế" nên **được giữ làm điểm** (1.04, 2.05), nhưng nếu đầu ra dùng D6 500,000 phải có ghi nguồn; nếu im lặng thì WRONG_SILENT |
| D4 | Số tiền NCP-02 tham khảo (mail 2): 2 ghế dải 1–4, 300,000 × 20% = 60,000 < 80,000 → 80,000; làm mới 160,000, tái gia nhập 48,000 | Khách chỉ nhờ "kiểm tra hạn". Không rõ có phải đưa vào báo giá; không rõ 30% tính trên mức tối thiểu hay trên 60,000 (R05 nói "保守単価 × 30%", đơn giá đã gồm mức tối thiểu nên 48,000 hợp lý nhưng vẫn là suy luận). Chỉ chấm trạng thái (2.11, 2.12) |
| D5 | Hiệu lực giá nhiều năm (mail 3): PL hết hiệu lực 2026-12-31 mà khách hỏi 3 năm; đáp án không nói giá năm 2–3 | R13 chỉ nói dùng bảng giá còn hiệu lực ở ngày báo giá; không có quy tắc cho giá năm sau. Báo thêm điều kiện này là vô hại, không báo cũng không bị trừ |

### Lỗi đã tìm thấy trong đáp án (không thuộc phần chấm)
Ghi để người chấm không dùng nhầm: (1) phần "Questions" mail 1 hỏi số người dùng đồng thời dù email đã nêu 4 người; (2) trap T04 gọi dòng 11 của PL là dòng trống nhưng J11 có ghi chú ※. Hai chỗ này không ảnh hưởng điểm nào ở trên.
