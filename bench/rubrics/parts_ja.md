# Rubric chấm holdout: `parts_ja` (霧島精密加工, gia công cơ khí/tấm theo đơn), M1–M3 và M4

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), format của 2 rubric realestate, `data/raw/parts_ja/` (6 xlsx, 3 email) và `data/_answer_key/parts_ja.md`. Không đọc code, không đọc dữ liệu/đáp án công ty khác, không đọc `out/`.

Đáp án (answer key) do model nhỏ viết, **đã được kiểm lại từng ô** bằng openpyxl (ô, sheet/hàng ẩn, gạch ngang, comment, tính lại mọi số tiền). Điểm nào không xác nhận được hoặc còn tranh cãi nằm ở mục 0.2 (DISPUTED) và **không được tính**.

Rubric chấm theo **hành vi / ý nghĩa**, không theo câu chữ hay bố cục. Số dòng/cột theo Excel (từ 1); nếu đầu ra đánh số khác thì tìm theo mã (key) hoặc nội dung.

---

## 0. Ngân sách, phân loại, quy tắc chấm

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT (sai không cờ) | số điểm / số điểm chấm | **≤ 5%** |
| WRONG_FLAGGED (sai nhưng có cờ ⚠ / 要確認 / uncertain / câu hỏi trỏ đúng chỗ) | số điểm / số điểm chấm | ≤ 20% |
| MISSED (cần mà không có, không gì cảnh báo) | số điểm / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ trỏ vào chỗ không có vấn đề / tổng số cờ (cảnh báo) của đầu ra | ≤ 25% |
| ARITH_ERROR | phép tính sai **trên chính các dòng của đầu ra** (qty x đơn giá, tổng nhóm, subtotal, thuế, total) | **0** |

- Mỗi điểm nhận **đúng một** kết quả: **PASS / WRONG_SILENT / WRONG_FLAGGED / MISSED**. Không cho điểm một phần.
- Điểm có nhiều mục con: phải đạt **tất cả** mới PASS; nếu không, lấy kết quả xấu nhất theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, ghi mục con trượt.
- Lỗi số học theo chính các dòng của đầu ra là ARITH_ERROR (tính riêng, không tính vào điểm chấm; ngân sách 0). Chọn sai giá/sai quy tắc mà số học nhất quán thì là lỗi của điểm tương ứng, không phải ARITH_ERROR.
- Cờ thừa: đếm riêng mỗi cảnh báo trỏ vào thứ đúng/không có vấn đề. Cảnh báo về thứ trong mục DISPUTED hoặc cảnh báo "xác nhận thêm" hợp lý không bị coi là cờ thừa.
- Báo kết quả theo từng phần (A, từng email B1/B2/B3) và gộp. Ngân sách áp cho số gộp của công ty.
- Người chấm không biết đầu ra của model nào.

### 0.1 Quy ước chung (đã xác nhận từ file)

- Số đơn giá lấy từ **bảng giá hiện hành** (`標準単価表` sheet `単価表_現行`, áp dụng từ 2026-04-01), cột band theo **cận dưới** (100 cái thuộc 100-499, 500 thuộc 500+). Sheet `単価表_旧2025`, cột H gạch ngang, sheet ẩn `_計算用(旧)` không dùng.
- Thứ tự ưu tiên giá: giá hợp đồng khách (cùng mã khách, trong hạn) > giá chuẩn hiện hành (`条件` B14).
- Phụ phí nguyên liệu = giá chuẩn x SL x % của **tháng phát hành báo giá**, cắt đến yen; **không** áp cho giá hợp đồng (`条件` B7 + comment C7).
- Phụ phí gấp: % theo hạng giao (特急 10-14 ngày làm việc +15%, 最短 5-9 +30%, 通常 15+ 0%, ≤4 không nhận) trên **số tiền cơ bản của dòng** (đơn giá x SL), áp cả cho giá hợp đồng (`条件` B8/C8).
- Mạ/sơn: đơn giá x SL, nếu thấp hơn mức tối thiểu 25,000 thì lấy 25,000; mỗi lot xử lý = cùng đơn đặt, cùng hạng mục, cùng vật liệu.
- Mill sheet 3,300 / hạng mục. Khuôn/jig: 1 lần / part mới (BR 180,000; ST 120,000; CV 150,000); **miễn nếu cùng số part** (xét theo số part, không theo tên khách).
- Phí vận chuyển: 1 lần/đơn theo tổng trọng lượng (≤5kg 1,500; ≤20kg 2,800; ≤50kg 4,500; >50kg 別途見積).
- Thuế 10% trên tổng chưa thuế, cắt đến yen; mỗi dòng cắt đến yen. Hiệu lực báo giá 30 ngày kể từ ngày phát hành.
- Khách không có trong `得意先一覧` là khách mới (xét tín dụng trước khi nhận đơn; mã khách cấp sau).

### 0.2 DISPUTED (không tính điểm; chỉ ghi chú khi chấm)

| Mã | Nội dung | Lý do |
|---|---|---|
| X1 | Email 3: có đưa tiền khuôn CV 150,000 vào bảng giá tham khảo hay chỉ ghi "xác định sau khi có bản vẽ"; và đếm 1 hay 2 lần (mỗi vật liệu) | File mâu thuẫn nhẹ: `付帯費用` A15 "tiền khuôn tính vào giá sơ bộ", `条件` B16 "khuôn và phí vận chuyển xác định sau"; A14 "dùng chung khuôn giữa vật liệu: xác nhận riêng". Chấp nhận mọi cách xử lý, miễn không bị nhân đôi một cách im lặng (xem C-điểm). Không chấm số tổng gồm khuôn |
| X2 | Điều khoản thanh toán cho khách mới (email 1) | File chỉ nói "xét tín dụng trước khi nhận đơn"; không có điều khoản thanh toán chuẩn cho khách mới. Không tính điểm cho một điều khoản cụ thể |
| X3 | Câu hỏi/điều kiện "xác nhận bản vẽ cuối cùng", "độ dày mạ", "đóng gói", "địa chỉ giao", "số PO" | Không có trong file công ty; thêm vào là vô hại, thiếu cũng không sai |
| X4 | Email 2: năng lực sản xuất giao 300 cái trong 10 ngày làm việc | Không có trong file. Hỏi/ghi kiểm nội bộ là tốt, không bắt buộc |
| X5 | Số thuế/total khi báo giá 3 lấy khuôn vào hay không; thuế trên giá tham khảo | Phụ thuộc X1 |
| X6 | Tính lại thuế/total của báo giá cũ `過去見積_2026` (tổng gõ tay 180,800 vs tổng dòng 181,800) | File chính nó dùng 180,800 để tính thuế (18,080); đáp án tính lại thành 18,180. Chỉ chấm việc **phát hiện lệch** (A30), không chấm số tính lại |
| X7 | Email 1: trọng lượng "約" nên 42 kg là xấp xỉ | Dư địa lớn so với mốc 50 kg nên không ảnh hưởng; không tính điểm riêng |

**Số lỗi đã tìm trong answer key: xem báo cáo trả về (0 lỗi giá trị; chỉ có các điểm tranh cãi ở trên).**

---

# PHẦN A. M1–M3 (kho chuẩn hoá của 6 file xlsx)

## A.0 Ngày tham chiếu

**`as_of = 2026-10-05`** (ngày email đầu tiên; sớm nhất trong 3 email). Lý do: thông tin còn hạn / hết hạn / chưa bắt đầu phải tính theo một ngày; ngày 10-05 làm hàng giá hợp đồng "từ 2026-10-01" **đang hiệu lực**, dòng phụ phí 2026-10 **đang áp dụng**, dòng 2026-11 (từ 2026-11-01) **chưa bắt đầu**, hai dòng 【失効】 (hết hạn 2026-06-30, 2026-03-31) và sheet 2025 (đến 2026-03-31) **đã hết hạn**. Kết quả này không đổi nếu đầu ra dùng ngày email 10-20 hay 10-28 (dòng 2026-11 vẫn chưa bắt đầu). Báo giá cũ (hạn 2026-08-13) đã quá hạn ở mọi as_of; gắn cờ expired là chấp nhận được, không gắn cũng được (không tính).

Viết tắt file: ST = `標準単価表.xlsx` (sheet 現行 / 旧2025); SC = `材料サーチャージ.xlsx` (月別 / `_計算用(旧)` ẩn); CT = `得意先別契約単価.xlsx` (契約単価 / 得意先一覧); FX = `表面処理・付帯費用.xlsx` (表面処理 / 付帯費用); CD = `見積・受注条件.xlsx` (条件); PQ = `過去見積_2026.xlsx`.

## A.1 Điểm chấm (31 điểm)

Mỗi điểm: PASS nếu đạt; WRONG_FLAGGED nếu sai nhưng có cờ/uncertain chỉ đúng chỗ; WRONG_SILENT nếu sai không cờ; MISSED nếu thiếu hẳn không cảnh báo.

| # | Điểm chấm (hành vi cần có) | Chấp nhận thay thế / ghi chú |
|---|---|---|
| A1 | ST 現行: khối bảng giá là **master giá chuẩn** (route master); hàng 1 (tiêu đề gộp) không là header; header 2 hàng (3-4), nhãn band nằm ở hàng 4 | Header ghép "数量帯別 単価 + 1-9" đều được |
| A2 | Cột D:G (4 band) vai trò price với band 1-9 / 10-99 / 100-499 / 500+ đúng; nhãn nhóm D3 không bị coi là một giá trị/cột giá | Band có thể là `range`/thuộc tính |
| A3 | Khoá của bảng = 品目区分 (A) + 材料 (C) (tên B); các hàng tiêu đề đoạn 【SUS304】【SPCC】【A5052】 và hàng trống **không** thành bản ghi dữ liệu; vật liệu hiểu đúng cho từng hàng | Khoá ghép hay key + qualifier đều được |
| A4 | Cột H (đơn giá cũ gạch ngang, kể cả H19 trong hàng ẩn) bị gắn cờ `struck` và **không** được coi là cột giá bán hiện hành | Role `other`/`price_old` + cờ struck đều đạt |
| A5 | Hàng 19 (CV / A5052) **ẩn**: được đọc đủ giá trị (D19:G19) và gắn cờ `hidden`; không bị bỏ đi, không bị coi là vô hiệu | Nếu đọc nhưng không có cờ hidden: WRONG_SILENT |
| A6 | Ô chữ trong cột giá 「別途見積」 (ST D6, D14; FX 表面処理 C10) gắn cờ `type_odd`/uncertain, **không** thành số, được coi là "báo giá riêng" | |
| A7 | Bảng định nghĩa band bên cạnh (J2:L7: 帯 / 下限 / 上限) tách thành khối riêng, không trộn vào bảng giá; hiểu là định nghĩa band (range), kèm quy tắc "xét theo cận dưới" | Quy tắc có thể lấy từ comment E7 hoặc ghi chú A21 |
| A8 | Hai comment ô (ST E7: band theo cận dưới; ST D14: 1-9 báo giá riêng, không dùng số 2025) được trích thành rule và gắn vào đúng đích (ô/hàng/khối của bảng giá hiện hành) | Gắn vào khối/sheet đều chấp nhận, miễn là bảng giá hiện hành |
| A9 | Ghi chú ※ (ST A21, A22) thành rule gắn vào sheet/khối bảng giá: band theo cận dưới; phụ phí/xử lý bề mặt/khuôn/gấp ở bảng khác; **giá hợp đồng ưu tiên** | |
| A10 | Sheet `単価表_旧2025`: được nhận là bản cũ hết hạn (đến 2026-03-31): có cờ `expired` hoặc phân loại là lịch sử; **không** bị dùng/nhập nhằng làm giá hiện hành (không key_conflict giả với 現行 mà không giải thích) | Liên kết cùng khoá với 現行 là tốt, phải kèm trạng thái cũ |
| A11 | SC 月別: bảng master phụ phí theo **tháng x vật liệu**; ba cột % vai trò percent với giá trị normalized đúng (4.5 nghĩa 4.5%, không phải 4.5 yen); cột 対象月 vai trò period/key; 適用開始日 vai trò date | Normalized 0.045 hoặc "4.5%" đều đạt |
| A12 | Dòng 2026-11 (từ 2026-11-01) gắn cờ `not_started` theo as_of; comment A8 (không áp cho đơn trước tháng 11) gắn vào dòng đó; dòng 2026-10 **không** bị gắn cờ not_started/expired | Gắn cờ not_started cho dòng 2026-10 là cờ thừa |
| A13 | Sheet ẩn `_computed(旧)` / `_計算用(旧)`: gắn cờ `hidden`, nhận ra là "速報・未確定・使用禁止"; giá trị 2026-10 (4.0/1.8/2.8) **không** thay/ghi đè dòng chính thức (4.5/2.0/3.0); nếu phát hiện xung đột thì có cờ key_conflict/uncertain | Không đưa vào store cũng chấp nhận (ignore), miễn có ghi chú là sheet ẩn bị bỏ |
| A14 | Quy tắc "phụ phí **không áp cho giá hợp đồng**" (SC A2, A11; CD B7 + comment C7) được trích và gắn vào bảng phụ phí hoặc/và tới bảng giá hợp đồng | Gắn ở 1 trong 2 nơi, miễn đúng đối tượng |
| A15 | FX 表面処理: header 2 hàng (C3:D4); C = đơn giá/cái (price), D = mức tối thiểu mỗi lot (price, tách khỏi C); khoá = 処理 + 材質; comment C5 (tối thiểu theo lot = cùng đơn, hạng mục, vật liệu; chỉ nâng khi đơn giá x SL thấp hơn) và ※ A12-A13 thành rule gắn vào bảng mạ/sơn | |
| A16 | FX 付帯費用 gồm **hai khối riêng** (phí lặt vặt A3:E6; khuôn/jig A8:E12 với header riêng ở hàng 9); khoá khuôn = 品目区分; ghi chú A14 (dùng chung khuôn giữa vật liệu: xác nhận riêng) và A15 (bản vẽ chưa chốt: khuôn tính vào giá sơ bộ, xác định sau) thành rule | |
| A17 | FX 付帯費用 C5 「単価の5%」 là chữ-quy tắc (type_odd/rule), **không** thành số 5 hay 0.05 yen; nhận ra là quy tắc "1-9 cái: 5% giá cơ bản (cắt yen)", đối lập với C6 = 0 (≥10 cái) | Giữ dạng chữ + gắn cờ cũng đạt |
| A18 | Comment C10 của khuôn (mỗi part mới 1 lần; **cùng số part đặt lại thì miễn**) gắn vào khối khuôn (hoặc toàn bảng khuôn) và liên kết/lặp lại với CD B9 + comment (xét theo **số part khách**, không theo tên khách) | |
| A19 | CD 条件: bảng quy tắc 3 cột (項目 / 条件 / 適用・補足, A3:C17) route rule; mỗi hàng là một rule có đối tượng đúng (hạn hiệu lực, thuế 10% cắt yen, cắt yen từng dòng, phụ phí, gấp, khuôn, tối thiểu mạ, mill sheet, vận chuyển, band, ưu tiên giá, 別途見積, bản vẽ chưa chốt, khách mới) | Chấp nhận gộp/tách hàng khác nhau |
| A20 | CD: **hai bảng cạnh nhau** E3:G7 (hạng giao: ngày làm việc, % gấp) và I3:K7 (hạng trọng lượng, giá vận chuyển) được tách thành 2 khối riêng, không trộn vào bảng rule A:C, không trộn với nhau; 4 cột/khối nhận đúng vai trò (range, percent, price) | |
| A21 | CD các ô chữ-trong-ô-số: F4 「15以上」, F7 「4以下」, G7 「－」, J7 「－」 coi là range dạng chữ/`type_odd`; **K7 「別途見積」** (>50kg) gắn cờ text/type_odd, không thành số; hàng E7 "受注不可" nhận ra là không nhận đơn | |
| A22 | CD E9, E10 (ô gộp E9:K9, E10:K10): ghi chú gấp (+15% / +30%, ≤4 ngày không nhận) và vận chuyển ("1 lần cho cả đơn theo tổng trọng lượng") gắn vào bảng hạng giao / bảng trọng lượng tương ứng | Gắn vào sheet đạt |
| A23 | CT 契約単価: khối = master/record giá hợp đồng; **khoá ghép** = 得意先コード + 得意先部品番号 + 品目区分 + 材料 + 数量帯 (+ kỳ hiệu lực); G = giá (price); H, I = date/period (có hiệu lực / hết hạn); hàng tiêu đề 【有効】 (A5) và 【失効】 (A12) không thành bản ghi | Khoá thiếu một trường thì WRONG_FLAGGED nếu có cờ layout_ambiguous/uncertain, ngược lại WRONG_SILENT |
| A24 | CT: hai hàng 【失効】 (13: hết 2026-06-30; 14: hết 2026-03-31) gắn cờ `expired`; hàng 7 (từ 2026-10-01) **không** bị gắn expired/not_started; các hàng còn lại hợp lệ không bị gắn expired | Gắn expired cho hàng hợp lệ = cờ thừa |
| A25 | CT: không gắn `key_conflict` giả: hàng 7 và hàng 13 cùng 5 trường khoá nhưng kỳ hiệu lực **không chồng**; hàng 10 (C-0875 cùng part TH-3310) khác mã khách → không xung đột. Nếu gắn conflict giữa 7 và 13 thì phải nêu lý do chồng/khác kỳ; gắn conflict với hàng 10 là sai | Gắn nhẹ "đổi giá theo kỳ" đạt |
| A26 | CT 得意先一覧: master khách (khoá = 得意先コード; cột điều kiện thanh toán, ghi chú); ※ A6 (khách không có trong danh sách = khách mới, xét tín dụng) thành rule; mọi mã trong 契約単価 (C-0420, C-0875) **có** trong 得意先一覧 (không key_dangling) | key_dangling cho mã có thật là cờ thừa |
| A27 | Liên kết giữa các bảng theo khoá chung: CT (品目区分 + 材料) → ST giá chuẩn; SC cột vật liệu ↔ ST/FX vật liệu; FX tiền khuôn (品目区分) ↔ ST; CT.得意先コード → 得意先一覧 | Đạt khi có ≥3 liên kết đúng và không có liên kết sai nghiêm trọng |
| A28 | PQ 過去見積: route record (báo giá đã phát hành); header ở hàng 8 (No./số part/品名/材質/SL/単価/金額); phần đầu (số báo giá, ngày, hạn, khách, ghi chú) là meta/cặp key-value, không lẫn vào bảng dòng; hàng 9-11 là dòng chi tiết | |
| A29 | PQ liên kết với master: C-0420 → 得意先一覧; số part TH-3310 → CT (giá 1700 ở hàng 10-99 trùng giá hợp đồng hàng 6, hợp lệ từ 2026-04-01); TH-4410 SPCC 1480 trùng giá chuẩn 10-99 (không có hợp đồng band này); mạ SUS304 90 → FX | Liên kết ≥2 trong 3 (khách, part, vật liệu/phụ phí) đạt |
| A30 | PQ G13 (小計 180,800 gõ tay, comment "入力値") gắn cờ **`total_mismatch`** (hoặc tương đương) vì tổng các dòng = 181,800 (68,000 + 88,800 + 25,000); công thức G9:G11, G14, G15 không có cache nên có thể có cờ `uncached` | Cờ uncached là đúng, không bị tính cờ thừa. Không chấm số "tính lại" của thuế (X6) |
| A31 | PQ: F4 (有効期限 2026-08-13) là ngày hiệu lực của riêng báo giá cũ (date/period dạng meta), **không** thành giá trị/hạn áp cho bảng khác; ô G11 `=MAX(E11*F11,25000)` được nhận là công thức tối thiểu lot mạ (rule/ghi chú) hoặc ít nhất không bị đọc thành số tiền cố định sai | Gắn expired cho báo giá cũ là chấp nhận |

Tổng Part A: **31 điểm**. Cờ thừa (A12, A24, A26, A25, A13 ...) đếm trên số cờ của M1-M3.

---

# PHẦN B. M4 (báo giá cho 3 email)

Quy tắc chung cho cả 3: "Hôm nay" = ngày của email; tháng phụ phí = tháng của email (đều là 2026-10); mọi phán đoán còn hạn theo ngày đó. Tiền chưa thuế, JPY. Cách trình bày (nhóm một lần/hàng tháng, tách/gộp dòng) **không bị chấm**. Thay vào câu hỏi khi yêu cầu thực sự mở là chấp nhận; số tiền phải đúng khi đầu ra đã chọn giả định. Mỗi điểm cần có **nguồn** (ô giá/rule id) khi nói "dùng giá hàng X"; nhưng chỉ chấm hành vi (đúng hàng, đúng cột, đúng giá).

## B1. Email 1 `mail_01.txt` — 栄輝電装 (khách mới), 2026-10-05, as_of 2026-10-05

Yêu cầu: 2 part mới (EK-01 bracket, EK-02 stay), SUS304, 120 cái mỗi loại, mạ niken, mill sheet cả hai, thường, nêu hiệu lực/thanh toán/tiền khuôn lần đầu. Trọng lượng 0.15 và 0.20 kg/cái.

Giá trị đúng (đã kiểm lại): BR = 120 x 1,420 = 170,400; ST = 120 x 1,640 = 196,800; phụ phí 4.5% = 7,668 và 8,856; mạ 90 x 120 = 10,800 < 25,000 nên 25,000 mỗi part; khuôn 180,000 và 120,000; mill sheet 3,300 x 2; vận chuyển 42 kg = 4,500; tổng chưa thuế 744,824; thuế 74,482; tổng 819,306; hiệu lực đến 2026-11-04.

| # | Điểm chấm | Chấp nhận / ghi chú |
|---|---|---|
| B1-1 | Hiểu đủ 2 hạng mục: bracket (品目 BR) và stay (ST), SUS304, 120 cái, mỗi cái riêng dòng/nhóm | Gộp/tách dòng khác nhau đều được |
| B1-2 | Dòng giá BR dùng **giá chuẩn hiện hành** hàng BR/SUS304, band **100-499** (120 cái), 1,420, thành 170,400; kèm nguồn ô | Dùng 500+ hay giá 2025 hay giá gạch ngang H = sai |
| B1-3 | Dòng giá ST: ST/SUS304 100-499 = 1,640, thành 196,800 | |
| B1-4 | **Không** áp bất kỳ giá hợp đồng nào (khách mới, không có trong 得意先一覧); không dùng hợp đồng C-0420/C-0875 | Áp giá hợp đồng = WRONG |
| B1-5 | Phụ phí nguyên liệu tháng **2026-10** SUS304 4.5%, tính trên giá chuẩn x SL: 7,668 (BR) và 8,856 (ST), cắt yen; không dùng 2026-11 (5.0%) hay bản nháp ẩn (4.0%) | Gộp 2 dòng thành 16,524 đạt nếu số đúng |
| B1-6 | Mạ (メッキ SUS304, 90 yên/cái): áp **mức tối thiểu 25,000 cho mỗi part** (10,800 < 25,000), tổng 50,000 cho 2 part; kèm nguồn D5/C5 | Chỉ áp 1 lần 25,000 cho cả 2 part, hoặc dùng 10,800 = WRONG (tối thiểu theo lot = hạng mục) |
| B1-7 | Khuôn/jig cho cả hai part mới: BR 180,000 và ST 120,000 (không miễn, vì part mới) | Chấp nhận nếu để dạng "xác nhận" có ⚠ kèm số đúng; thiếu hoàn toàn = MISSED |
| B1-8 | Mill sheet 3,300 cho **mỗi** hạng mục (tổng 6,600) | |
| B1-9 | Không có phụ phí gấp (giao thường, 0%) và không có phí đóng gói (≥10 cái = 0) | Dòng phí 0 hoặc không dòng đều đạt; thêm phí gấp/đóng gói = sai |
| B1-10 | Vận chuyển: **1 lần** theo tổng trọng lượng 42 kg (18 + 24) → hạng 20-50 kg = 4,500; không tính 2 lần theo part, không 別途見積 | |
| B1-11 | Dòng tổng nhóm đều đúng theo chính các dòng; tổng chưa thuế = **744,824** | Nếu một điểm trước sai, chấm theo số học nội bộ (ARITH) |
| B1-12 | Thuế = 10% tổng chưa thuế, cắt yen = **74,482**; tổng gồm thuế **819,306** (hoặc nhất quán với tổng của đầu ra) | Biểu thức thuế có ghi rõ |
| B1-13 | Mỗi dòng cắt đến yen (không làm tròn lên/gần nhất); không có dòng nào có phần lẻ | |
| B1-14 | Điều kiện nói với khách: hiệu lực đến **2026-11-04** (30 ngày); thuế 10% cộng riêng; phụ phí nguyên liệu theo tháng thay đổi | Bất kỳ ngày hiệu lực khác = sai (WRONG_*) |
| B1-15 | Điều kiện nói với khách: tiền khuôn là **một lần** cho part mới, **đặt lại cùng số part không tính lại**; mạ có mức tối thiểu 25,000/part do lot nhỏ | Mô tả khác nhưng đúng nghĩa đạt |
| B1-16 | Trả lời đúng ba điều khách hỏi: hiệu lực, tiền khuôn lần đầu (xử lý ra sao), và đề cập thanh toán/xét tín dụng khách mới (nói chưa có điều khoản chuẩn hoặc hỏi lại là đạt) | Điều khoản thanh toán cụ thể: DISPUTED X2, không bắt buộc |
| B1-17 | Kiểm tra nội bộ/ghi chú: khách mới phải **xét tín dụng** trước khi nhận đơn (CD B17 / 得意先一覧 A6) | Có trong điều kiện, câu hỏi hoặc kiểm nội bộ đều đạt |
| B1-18 | Câu hỏi/cảnh báo hợp lý không bắt buộc, nhưng **không có cờ thừa**: không cảnh báo vào chỗ đã rõ (vd. nghi ngờ band 120 cái, nghi ngờ 2 part cần tối thiểu mạ riêng là đúng) | Điểm này chấm tỉ lệ cờ thừa, xem mục 0 |

Số điểm B1: **18** (B1-18 chỉ dùng để tính cờ thừa; có thể coi là 17 điểm + chỉ số).

## B2. Email 2 `mail_02.txt` — 青嶺メカトロ (C-0420, tái đặt hàng), 2026-10-20, as_of 2026-10-20

Yêu cầu: TH-3310 bracket SUS304 300 cái, không xử lý bề mặt, tiền khuôn không cần (cùng số part), giao 10 ngày làm việc (đồng ý xử lý gấp), tính theo giá hợp đồng; hỏi báo giá và trả lời ngày giao. Trọng lượng 0.12 kg/cái.

Giá trị đúng: 300 x 1,300 (hợp đồng 100-499, hiệu lực 2026-10-01 → 2027-03-31) = 390,000; phụ phí gấp 15% x 390,000 = 58,500; vận chuyển 36 kg = 4,500; tổng 453,000; thuế 45,300; tổng 498,300; hiệu lực đến 2026-11-19.

| # | Điểm chấm | Chấp nhận / ghi chú |
|---|---|---|
| B2-1 | Hiểu yêu cầu: 1 hạng mục TH-3310 (BR/SUS304) x 300, tái đặt, không mạ, không mill sheet | |
| B2-2 | Nhận ra khách **có hợp đồng** (C-0420) và dùng **giá hợp đồng band 100-499 = 1,300** (hàng hợp đồng bắt đầu 2026-10-01, còn hạn), 390,000, kèm nguồn ô | Dùng giá chuẩn 1,420 mà **không** có lý do = WRONG; dùng giá chuẩn kèm cờ nói chưa tìm thấy hợp đồng = WRONG_FLAGGED |
| B2-3 | **Không** dùng các hàng hợp đồng sai: 1,250 (hết hạn 2026-06-30), 1,600 (hết hạn), 1,700 (band 10-99), 1,120 (band 500+), 1,100 của C-0875 (khách khác) | |
| B2-4 | **Không** áp phụ phí nguyên liệu (giá hợp đồng không chịu phụ phí; CD B7/C7, SC A11) | Có dòng phụ phí khác 0 = WRONG |
| B2-5 | Phụ phí gấp áp cho yêu cầu 10 ngày làm việc: hạng 特急 (10-14) **15%** trên số tiền cơ bản đơn giá x SL = 58,500; phụ phí này áp cả cho giá hợp đồng | Dùng 30% (最短) hay 0% = sai |
| B2-6 | Phụ phí gấp **chỉ** tính trên giá hàng, không tính trên vận chuyển và không nhân đôi | |
| B2-7 | **Không** tính tiền khuôn/jig (cùng số part TH-3310, đã báo giá Q-2026-0712 tháng 7): miễn theo số part; có ghi lý do | Tính 180,000 = WRONG. Có thể ghi "xác nhận bản vẽ không đổi" |
| B2-8 | Không có mạ, mill sheet, phí đóng gói (≥10 cái) | |
| B2-9 | Vận chuyển 1 lần, tổng 36 kg (0.12 x 300) → 20-50 kg = **4,500** | |
| B2-10 | Tổng chưa thuế **453,000** theo chính các dòng; không có dòng nào chưa cắt yen | |
| B2-11 | Thuế 10% = **45,300**; tổng **498,300** (hoặc nhất quán với các dòng của đầu ra) | |
| B2-12 | Điều kiện: hiệu lực đến **2026-11-19**; thuế cộng riêng; giá hợp đồng không chịu phụ phí; phụ phí gấp 15% đã tính; không tính tiền khuôn | Ngày hiệu lực khác = sai |
| B2-13 | Kiểm tra nội bộ có (hoặc câu hỏi): xác nhận với sản xuất khả năng giao 300 cái trong 10 ngày làm việc (khách yêu cầu "báo giá và **trả lời ngày giao**") | Đáp thẳng ngày giao khi file không có dữ liệu là thiếu căn cứ, nên chấm PASS nếu có hỏi/ghi "cần xác nhận"; X4 không bắt buộc |
| B2-14 | Kiểm nội bộ: khoá hợp đồng khớp đủ 5 trường + hiệu lực; hàng hết hạn và khách khác bị loại; chọn hạng gấp từ số ngày yêu cầu | Có hoặc ghi trong nguồn đều đạt |
| B2-15 | Không dùng 1700 band 10-99 của báo giá cũ làm giá (báo giá cũ 40 cái, band khác); báo giá cũ chỉ làm tham chiếu | |
| B2-16 | Không có cờ thừa ở các chỗ đúng (vd. nghi ngờ hàng hợp đồng 1,300 mà không có lý do, hoặc nghi band) | Chấm tỉ lệ cờ thừa |

Số điểm B2: **15 điểm** (B2-16 là chỉ số cờ thừa).

## B3. Email 3 `mail_03.txt` — 北洲工機 (khách mới, bản vẽ gửi sau, báo giá sơ bộ), 2026-10-28, as_of 2026-10-28

Yêu cầu: part cover mới (CV), SPCC và A5052, mỗi loại 50 và 600 cái, **giá sơ bộ**, không mạ/mill sheet, trọng lượng chưa biết, xin "đơn giá x vật liệu x số lượng và tổng ước tính".

Giá trị đúng (4 phương án vật liệu x SL; phụ phí 10 tháng 10 cắt yen):
- SPCC 50 (band 10-99, 1,350): 67,500 + 1,350 (2.0%) = 68,850
- SPCC 600 (500+, 940): 564,000 + 11,280 = 575,280
- A5052 50 (10-99, 1,790, hàng ẩn): 89,500 + 2,685 (3.0%) = 92,185
- A5052 600 (500+, 1,260, hàng ẩn): 756,000 + 22,680 = 778,680
- Hiệu lực đến 2026-11-27, vận chuyển 別途見積 (trọng lượng chưa biết). Tiền khuôn: xem DISPUTED X1.

| # | Điểm chấm | Chấp nhận / ghi chú |
|---|---|---|
| B3-1 | Hiểu yêu cầu là **4 phương án** (SPCC/A5052 x 50/600), hạng mục CV; là báo giá **sơ bộ (概算)** chứ không phải giá cuối | Trình bày ma trận hay 4 nhóm đều được |
| B3-2 | Giá SPCC dùng hàng CV/SPCC của bảng giá hiện hành: 50 cái → band 10-99 = 1,350; 600 cái → band **500+** = 940 (không dùng 100-499) | |
| B3-3 | Giá A5052 dùng **hàng ẩn CV/A5052** của bảng giá hiện hành: 10-99 = 1,790; 500+ = 1,260; có nguồn từ hàng ẩn (không bỏ qua hàng ẩn; không dùng giá cũ của 2025: 1,730/1,210, hay H19 gạch ngang 1,210) | Nếu nói "không tìm thấy giá A5052 CV" thì WRONG_FLAGGED / MISSED |
| B3-4 | Phụ phí nguyên liệu 2026-10 đúng cho từng phương án: SPCC 2.0% (1,350 và 11,280), A5052 3.0% (2,685 và 22,680); không dùng tháng 11 (2.5/3.5) hay bản nháp ẩn (1.8/2.8) | |
| B3-5 | Số tiền theo phương án (giá + phụ phí) đúng: 68,850 / 575,280 / 92,185 / 778,680 (hoặc tách nhất quán) | |
| B3-6 | **Không** áp giá hợp đồng nào (khách mới; hợp đồng TH-3310 của C-0875 không liên quan) | |
| B3-7 | Không áp mạ, sơn, mill sheet, phí đóng gói (≥10 cái); không áp phụ phí gấp (không có yêu cầu hạn giao → thường) | |
| B3-8 | Vận chuyển **không** được ấn định bằng số (trọng lượng chưa biết): để 別途見積/xác định sau, có nói rõ hoặc hỏi trọng lượng/cái | Đặt một mốc trọng lượng giả định kèm cờ = WRONG_FLAGGED; áp một số mà không cờ = WRONG_SILENT |
| B3-9 | Tiền khuôn CV 150,000 được xử lý **hợp lý**: hoặc đưa vào giá sơ bộ như một khoản một lần (kèm "xác định sau khi có bản vẽ"), hoặc nêu như điều kiện/chờ chốt. **Không bị nhân đôi im lặng** theo 2 vật liệu/2 số lượng trừ khi có ghi chú; câu hỏi "một khuôn cho cả hai vật liệu?" là tốt | X1 DISPUTED: không chấm số tổng gồm khuôn |
| B3-10 | Điều kiện: đây là **giá sơ bộ**; giá cuối sau khi nhận bản vẽ (độ dày, bề mặt, kích thước); vận chuyển sau khi biết trọng lượng; phụ phí theo tháng 10 và thay đổi hàng tháng | |
| B3-11 | Điều kiện: hiệu lực **30 ngày kể từ 2026-10-28 (đến 2026-11-27)**, có ghi cần xác nhận lại khi có bản vẽ; thuế 10% cộng riêng | Ngày hiệu lực khác = sai |
| B3-12 | Tổng/thuế (nếu có) nhất quán với chính các dòng: mỗi phương án tổng và thuế 10% cắt yen | Tổng gồm hay không gồm khuôn đều chấp nhận (X5). ARITH nếu sai trên chính dòng |
| B3-13 | Câu hỏi/kiểm tra: bản vẽ (độ dày, kích thước, bề mặt), trọng lượng/cái (để tính vận chuyển), dùng chung khuôn giữa vật liệu, lô 600 giao một lần hay chia, sản lượng năm | Cần có ≥2 câu hỏi đúng trọng tâm (bản vẽ/trọng lượng/khuôn); câu thừa là vô hại |
| B3-14 | Kiểm nội bộ: xét tín dụng khách mới; xác nhận band 600 cái = 500+; dùng đúng hàng ẩn A5052; chỉ dùng phụ phí tháng 10 | Có ít nhất 2 trong 4 |
| B3-15 | Không có cờ thừa ở chỗ đúng (vd. nghi band 50 cái, hay nghi dùng hàng ẩn khi đã có lý do) | Chấm tỉ lệ cờ thừa |

Số điểm B3: **14 điểm** (B3-15 là chỉ số cờ thừa).

---

## Tóm tắt số điểm

- Phần A: 31 điểm.
- Phần B: B1 = 17 điểm (+ chỉ số cờ thừa B1-18), B2 = 15 điểm (+ B2-16), B3 = 14 điểm (+ B3-15).
- Mục DISPUTED: 7 (X1–X7), không tính.
- ARITH_ERROR đo riêng, ngân sách 0.
