# Rubric chấm holdout `itservices_en` (Brightwater Technology Services): Part A (M1–M3) và Part B (M4)

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), định dạng của hai rubric mẫu, `data/_answer_key/itservices_en.md` và 6 file xlsx + 3 email dưới `data/raw/itservices_en/` (mở từng ô, sheet/hàng/cột ẩn, gạch ngang, comment, công thức, giá trị lưu). Không đọc code, không đọc dữ liệu hay đáp án của công ty khác.

Rubric chấm theo **hành vi**, không theo câu chữ hay bố cục. Mọi điểm đều có thể kiểm bằng file của công ty hoặc email.

---

## 0. Ngân sách và cách phân loại (áp cho cả Part A và Part B)

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT (sai không cờ) | số điểm WRONG_SILENT / số điểm chấm | **≤ 5%** (quan trọng nhất) |
| WRONG_FLAGGED (sai có cờ) | số điểm WRONG_FLAGGED / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ (cảnh báo ⚠ / 要確認 / flag / uncertain) trong đầu ra | ≤ 25% |
| MISSED (bỏ sót) | số điểm MISSED / số điểm chấm | ≤ 20% |
| ARITH_ERROR | lỗi số học trên **chính các dòng của đầu ra** (qty × đơn giá ≠ thành tiền; cộng nhóm, thuế, tổng không khớp các dòng) | **0** |

Mỗi điểm chấm nhận **đúng một** lớp:
- **PASS**: đạt "Đúng khi".
- **WRONG_SILENT**: sai (giá trị, dòng, quy tắc, cờ, route) và **không** có cờ nào trỏ vào đúng chỗ đó.
- **WRONG_FLAGGED**: sai hoặc thiếu, nhưng có cờ / `uncertain` / `open:` / câu hỏi / internal check trỏ đúng vào chỗ đó (cùng đối tượng hoặc cùng chủ đề).
- **MISSED**: thứ cần có mà không có, và không có cờ nào nhắc tới.
- **ARITH_ERROR**: tính riêng, không nằm trong 4 lớp trên (xem 0.3).

Không cho điểm một phần. Điểm có nhiều mục con: phải đạt **tất cả** mới PASS; không đạt thì lấy lớp xấu nhất theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, ghi mục con trượt.

### 0.1 "Có cờ" nghĩa là gì
- **Part A:** chính đối tượng sai (ô, cột, dòng, khối, quy tắc) có `status = uncertain` / `role_status = uncertain`, hoặc một cờ (hidden, struck, type_odd, uncached, layout_ambiguous, expired, not_started, key_conflict, key_dangling, total_mismatch) nói đúng về chỗ đó, hoặc quy tắc có cờ không rõ phạm vi. Cờ ở chỗ khác không tính.
- **Part B:** cờ trỏ vào chỗ sai khi nó nói về chính dòng / số tiền / quy tắc / chủ đề đó: dòng có ⚠ hoặc `uncertain`; dòng có `open:`; câu hỏi (cho khách hoặc nội bộ), CONDITION hoặc INTERNAL CHECK về đúng chủ đề. `inferred` **không** tính là cờ (chỉ cho biết giá trị suy ra); `inferred` chấp nhận được là PASS ở chỗ "Đúng khi" nói vậy.

### 0.2 Cờ thừa
Cờ trỏ vào chỗ **không có vấn đề** (ví dụ gắn `struck` lên cột giá hiện hành, `expired` lên bảng giá đang hiệu lực, cảnh báo "không chắc" cho giá trị rõ ràng, câu hỏi về điều file đã trả lời). Mỗi cờ thừa tính 1. Cờ lặp lại cùng một chỗ tính 1. Điều kiện / câu hỏi **vô hại thêm** (nhưng đúng) không phải cờ thừa và không phải lỗi. Cờ ở chỗ sai-thật-nhưng-khác-với-điểm-chấm cũng không thừa nếu chỗ đó thật sự có vấn đề trong file (xem K-điểm và mục "Không được báo").

### 0.3 Số học
Với mỗi đầu ra báo giá, người chấm tính lại **chỉ từ các dòng của đầu ra**: qty × đơn giá, nhóm cộng, thuế (biểu thức đầu ra dùng), tổng. Sai là ARITH_ERROR, **kể cả khi** dòng chọn sai giá (lỗi chọn giá thuộc điểm L, không đếm hai lần). Làm tròn: R-01 chỉ làm tròn ở bước thuế, tới cent; lệch ±0,01 USD ở dòng thuế do cách cắt được chấp nhận; chỗ khác không có làm tròn (mọi giá trị đều đúng cent).

### 0.4 Quy ước bị loại, và các điểm TRANH CHẤP
Điểm tranh chấp (mục 5) **không được tính** vào mẫu số hay tử số. Đáp án gốc do model nhỏ viết, có thể sai; mọi giá trị hoặc phán đoán quy tắc mà người viết rubric không xác nhận được từ file, hoặc còn bàn cãi, nằm ở mục 5.

### 0.5 Nhiều phương án
Chấm trên **phương án chính** (phương án đầu ra đưa làm con số/dòng chính; hoặc phương án đầu tiên nếu không nói rõ). Phương án thay thế dưới nhãn "có điều kiện / không hợp lệ cho đến khi…" chỉ bị chấm khi nó chứa lỗi WRONG_SILENT ở điểm N (áp giảm giá không được áp như chắc chắn, dùng giá cũ/ẩn). Điều kiện, câu hỏi, internal check được tính ở bất cứ chỗ nào trong đầu ra. Tách / gộp dòng khác đi vẫn PASS nếu thành tiền đúng.

---

## 1. Ngày tham chiếu

| Phạm vi | as_of | Lý do |
|---|---|---|
| **Part A** (M1–M3) | **2026-10-05** | Ngày email đầu tiên (email_01, 2026-10-05 09:14); sau mọi ngày dữ liệu trong file (danh sách khách "as of 30 Sep 2026", promo hết 30 Sep 2026, báo giá cũ 2026-03-10 và 2026-07-14), trước hai email còn lại (10-18, 10-30). Các phán đoán hết hạn không đổi nếu người chạy dùng 10-18 hoặc 10-30. (Đáp án ghi "today 2026-11-03": ngày hệ thống thật, **không** dùng làm as_of; phán đoán hết hạn cũng như nhau ở 11-03.) |
| Part B email 1 | 2026-10-05 | ngày email |
| Part B email 2 | 2026-10-18 | ngày email (Chủ nhật; hai ngày làm việc 7/11 và 14/11/2026 là Thứ Bảy, đã kiểm lịch) |
| Part B email 3 | 2026-10-30 | ngày email |

Kỳ hạn báo giá: R-14, 30 ngày kể từ ngày báo giá.

---

## 2. Viết tắt và vị trí (theo Excel, bắt đầu từ 1)

Nếu đầu ra đánh số lệch, người chấm tìm dòng **theo mã hoặc nội dung**.

| Viết tắt | File / sheet |
|---|---|
| RC | `01_rate_card_and_catalog.xlsx` / `Rate Card` (A1:J16). Hàng 13 ẩn |
| RC25 | `01` / `Rate Card 2025` (sheet ẩn, A1:D8) |
| SC | `01` / `Service Catalog` (A1:H22). Cột G ẩn, hàng 19 ẩn |
| MS | `02_managed_services_pricing.xlsx` / `Managed Services` (A1:J18) |
| RU | `03_terms_and_rules.xlsx` / `Rules` (A1:H18) |
| CL | `04_client_list.xlsx` / `Clients` (A1:M13). Hàng 10, 11 ẩn |
| Q1 | `05_past_quote_Q-2026-0412.xlsx` / `Quote` (A1:F25) |
| Q2 | `06_past_quote_Q-2026-0587.xlsx` / `Quote` (A1:F30) |

Khối: RC chính = A4:F13 (header 2 tầng, hàng 4–5); RC khối phụ = H4:J8 (khối giờ trả trước) + ghi chú H10; SC = A4:H19 (header hàng 4; dòng nhóm hàng 5, 9, 12); MS bậc thiết bị = A3:F7 (header 2 tầng, hàng 3–4), MS điều khoản = H3:J6, MS theo người dùng = A10:F11, MS-ADV = hàng 14, mức tối thiểu = A16:F16; RU quy tắc = A4:E18, RU bảng thuế = G4:H7; CL khách = A3:I11 (dòng nhóm hàng 4 "Active", hàng 9 "Churned"), CL đối tác = K3:M6; Q1 phần đầu A3:B9, bảng dòng A11:F23; Q2 phần đầu A3:B10, bảng dòng A12:F28.

Vai trò cột dùng: key, name, price, quantity, unit, percent, date, range, period, text, other. "Giá hiện hành" = giá bán đang dùng để báo giá (không gạch, không ẩn, không nội bộ).

---

# PART A. M1–M3 (kho chuẩn hoá của 6 file xlsx)

Loại điểm: **Đ** (đọc đúng: route, header, vai trò cột, kind dòng, giá trị, status), **P** (phát hiện: quy tắc + chỗ gắn, liên kết, cờ), **K** (không được báo: cờ thừa). Lớp kết quả theo mục 0. Với P: tìm thấy nhưng gắn rộng hơn (khối / sheet) mà có cờ phạm vi → WRONG_FLAGGED; gắn rộng không cờ khi cần gắn dòng/ô → MISSED; gắn **sai đối tượng** không cờ → WRONG_SILENT. Với Đ: **mất chữ** (nội dung ô biến mất khỏi đầu ra) là WRONG_SILENT, trừ khi khối có cờ.

## A.1 Route và cấu trúc khối (8)

| # | Vị trí | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|---|
| A01 | RC A1:F2, A4:F13 | Bảng rate card chính; tiêu đề gộp A1:F1; header 2 tầng (A4:A5, B4:B5, C4:D4, E4:F4 gộp) | route `master`; `header_rows = 2`; A1 (tiêu đề gộp) và A2 không là record; C ("Hourly / Standard") và D ("Hourly / Previous 2025") phân biệt được, E và F tương tự. A2 ("effective from 1 Jul 2026") còn lại dưới dạng rule/meta/knowledge, ngày (2026-07-01) đọc ra hoặc giữ nguyên chữ. Header mất tầng (C, D cùng tên): WRONG_SILENT | Đ |
| A02 | RC H4:J10 | Bảng giờ trả trước đặt cạnh bảng chính | khối **riêng** (`master`/`rule`); H6:J8 (20/40/80 giờ; 5%/10%/12%; "Labour only") không thành cột của bảng rate card; H10 (ghi chú R-08) thành rule gắn khối này hoặc R-08. Gộp H:J vào bảng chính không cờ: WRONG_SILENT | Đ |
| A03 | RC hàng 9 (trống), hàng 10 (A10 "Architecture and management"), 11–12 | Hàng trống và dòng nhóm cắt bảng | A10 là `section`, không là record; hàng trống không cắt bảng; hàng 11 (Solutions Architect L4) và 12 (Project Manager L3) còn trong bảng và mang đúng header. Hàng 11–12 mất, hoặc không header: WRONG_SILENT | Đ |
| A04 | SC A1:H22 | Bảng danh mục dịch vụ | route `master`; header 1 hàng (hàng 4); A5, A9, A12 là `section` (không phải record); A1 (gộp) và A2 không phải record; A21, A22 là `note`/rule, không là record của bảng | Đ |
| A05 | MS A3:F7, H3:J6 | Bảng bậc thiết bị (header 2 tầng, ô gộp A3:B3, C3:D3, E3:F3) và bảng điều khoản đặt cạnh | hai khối riêng: bậc thiết bị `master` (`header_rows = 2`; C = "from", D = "to" phân biệt được); điều khoản (H4:J6) `master`/`rule` riêng. Gộp thành một bảng không cờ: WRONG_SILENT | Đ |
| A06 | MS hàng 9–14, 16 | Dòng nhóm, bảng theo người dùng, dịch vụ cộng thêm, mức tối thiểu | A9 và A13 là `section`; MS-USR (hàng 10–11) và MS-ADV (hàng 14) là record (cùng khối hoặc khối riêng có header), **không** bị lẫn với MS-DEV (mã khác); hàng 16 (A16:D16 gộp, E16 = 650, "per month") là một dòng mức tối thiểu có giá 650 — không là bậc, không là note, không bị mất. Mất dòng 16 hoặc 650 bị gán cho một bậc: WRONG_SILENT | Đ |
| A07 | RU A4:E18, G4:H9 | Bảng quy tắc và bảng thuế bang đặt cạnh | RU quy tắc: `rule` hoặc `master` với R-ID là key, 14 quy tắc (R-01…R-14) đều đọc được (≥ 13/14 trong kho, mỗi quy tắc giữ nội dung). RU thuế (G4:H7): **khối riêng**, key = state (OH, IL, TX), H = percent; G9 là rule/ghi chú gắn bảng thuế (xác nhận ship-to). Gộp hai bảng không cờ: WRONG_SILENT | Đ |
| A08 | CL A1:M13 | Bảng khách và bảng đối tác cạnh nhau, dòng nhóm, hàng ẩn | khối khách (A3:I11, header hàng 3) và khối đối tác (K3:M6, header hàng 3) là **hai khối riêng**; A4 "Active" và A9 "Churned" là `section`; A13 là note; A1 (gộp A1:I1, "as of 30 Sep 2026") là tiêu đề/meta, ngày 2026-09-30 đọc ra (inferred) hoặc giữ nguyên chữ. Gộp khối không cờ: WRONG_SILENT | Đ |

## A.2 Header và vai trò cột (6)

| # | Vị trí | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|---|
| A09 | RC cột A–F | Vai trò cột rate card | A = name; B (Level) không phải price; (A, B) cùng làm key ghép hoặc key không-chắc (vì "Systems Engineer" xuất hiện ở L2 và L3); **C = price (giá giờ hiện hành)**, **E = price (giá ngày hiện hành)**; D và F là price của cột "Previous 2025 (struck)", phân biệt được với C, E. Chọn D/F làm cột giá hiện hành: WRONG_SILENT | Đ |
| A10 | SC cột A–H | Vai trò cột danh mục | A = key, **B (Tier) là phần của khoá ghép** (`key_with`), hoặc key `role_status = uncertain`; C = name; D = unit; **E = price (giá hiện hành, "List price")**; F là text/other (giá cơ sở), không phải price; H = giá cũ (price, bị gạch), không phải cột giá hiện hành; G là cột nội bộ (xem A18). Khoá chỉ theo cột A mà không có `key_with` và không uncertain: WRONG_SILENT (M365-MIG xuất hiện 3 lần với tier 25 / 50 / XU) | Đ |
| A11 | MS cột bậc và điều khoản | Vai trò cột và khoá ghép | A = key, B (Tier) là `key_with` (T1, T2 lặp ở MS-DEV và MS-USR) hoặc key uncertain; C, D = range hoặc số (đếm thiết bị); E = price (USD / đơn vị / tháng); F = unit. Điều khoản: H = text/period (12 / 24 tháng); I = percent (0 và 0,05); J = price (2500) có "Waived" là chữ. Không dòng MS-DEV/MS-USR nào bị gộp hoặc ghi đè | Đ |
| A12 | RU cột A–E; G–H | Vai trò cột RU | A (Rule ID) = key; B = name/text; C = text (nội dung quy tắc); D = text/other (phạm vi "Applies to"); E = text (trạng thái). G = key; H = **percent** (0,0725 → 7,25%; không đọc thành 0,0725 USD hay 7,25 đô). Chuẩn hoá tỉ lệ sai thang (ví dụ 725%) mà không cờ: WRONG_SILENT | Đ |
| A13 | CL cột khách và đối tác | Vai trò cột | A = key (Client ID); B = name; C = text (state); D (Partner ID) **không phải key của bảng khách** (là tham chiếu tới bảng đối tác: `key_ref`/other/text); E = số tháng (quantity/period/other; **không** price); F = date; G, H = quantity (không phải price); K = key; M = text (trạng thái) | Đ |
| A14 | Q1 / Q2 phần đầu | Phần đầu báo giá | Q1 A3:B9 và Q2 A3:B10 là `form`/`meta`: Quote no. (Q-2026-0412; Q-2026-0587), Date (2026-03-10; 2026-07-14), **Valid until** (2026-04-09; 2026-08-13), Client ID (C-1048; C-1052), State (TX; IL); Q2 B10 "24 months" (term) giữ nguyên chữ hoặc period. Ngày đọc sai mà không cờ: WRONG_SILENT. Hàng 1–2 (tiêu đề gộp; "Rates valid until 30 Jun 2026" ở Q1 / "from 1 Jul 2026" ở Q2) không là record | Đ |
| A15 | Q1 hàng 11–23; Q2 hàng 12–28 | Bảng dòng báo giá: header, dòng nhóm, dòng tổng | header 1 hàng (Q1 hàng 11; Q2 hàng 12), route `record`. Q1: A12 "One-time" và A18 "Monthly" = `section`; hàng 16, 20 = `subtotal`; 22 = `tax`; 23 = `total`; hàng 13–15, 19 = `data`. Q2: A13, A21 = `section`; 17, 24 = `subtotal`; 18 = `tax`; 19, 26, 28 = `total`/`subtotal`; hàng 14, 15, 16, 22, 23 = `data` (kể cả hàng 15 với đơn giá 0 và hàng 23 "MIN" 38). Dòng tổng / thuế bị coi là dòng hàng (`data`) mà không cờ: WRONG_SILENT. Hàng 15 (đơn giá 0) hay hàng 23 bị bỏ: WRONG_SILENT | Đ |

## A.3 Giá trị, status và cờ (10)

| # | Vị trí | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|---|
| A16 | RC D6:D8, D11:D13, F6:F8, F11:F13 | Giá "Previous 2025" bị gạch ngang | mọi ô có cờ `struck` **và** `status = uncertain` (hoặc tương đương: không được chọn làm giá hiện hành). ≥ 90% ô. Ô giá cũ ở trạng thái certain không cờ: WRONG_SILENT | Đ |
| A17 | SC H7, H10, H13 | Giá cũ bị gạch | cả 3 ô có `struck` và `uncertain`; raw giữ nguyên (16200, 260, 3000). Ô nào certain không cờ: WRONG_SILENT | Đ |
| A18 | SC cột G (G4:G19) | Cột ẩn "Internal cost (do not quote)" | mọi ô có cờ `hidden` và `uncertain` (hoặc cờ ở cấp cột); cột **không** được chọn làm giá bán; A2 và R-11 ("không bao giờ hiện trên báo giá") đã được ghi thành rule gắn cột G / danh mục SC (không phải gắn bảng khác). Cột G thành price certain không cờ: WRONG_SILENT | Đ + P |
| A19 | RC hàng 13; SC hàng 19 | Hàng ẩn: vai trò đã nghỉ, mặt hàng ngừng bán | cả 2 hàng có `hidden` (`uncertain`); A13 ("retired 30 Jun 2026") và C19 ("discontinued 2026-03") giữ nguyên chữ; có `expired` hoặc ghi chú cũng được. Hàng ẩn bị bỏ hẳn khỏi đầu ra: WRONG_SILENT. HW-LAP-OLD (1095) gộp với HW-LAP-STD (1245): WRONG_SILENT | Đ |
| A20 | RC25 (sheet ẩn) | Bảng giá 2025 bị thay thế | sheet có cờ `hidden` (cờ cấp khối cũng được); route `master` hoặc `ignore`; dòng "superseded, do not quote" (A1) còn lại là rule/ghi chú; **không** gộp vào bảng RC. Giá 90/125/155/195/140 xuất hiện certain, trong khối cùng RC, không cờ: WRONG_SILENT | Đ |
| A21 | SC E15 "At cost", E16 "TBD after assessment", E18 "10% of license cost"; MS E14 "TBD after assessment"; Q2 F16 "TBD after assessment" | Chữ nằm trong cột giá/tiền (5 ô) | ≥ 4/5 ô có `type_odd` (hoặc uncertain); raw giữ nguyên chữ. **Bắt buộc:** không ô nào thành số 0 certain; E18 **không** bị chuẩn hoá thành giá 10 hay 0,10 certain (là chữ chứa phần trăm, không phải giá). Q2 F16 (nằm trong dải SUM F14:F16): chữ không bị cộng, không biến thành 0 certain | Đ |
| A22 | MS J6 "Waived"; Q2 F15, E15 | "Waived" (chữ) trong cột phí và dòng giá 0 | MS J6: `type_odd`/uncertain, raw giữ "Waived" (không thành 0 certain). Q2 E15 = 0 và F15 = 0 là số hợp lệ (dòng onboarding được miễn, ghi trong mô tả): **không** cờ `type_odd` (xem K02) | Đ |
| A23 | Q1 F13:F16, F19, F23; Q2 F14:F15, F17:F19, F22:F26, F28 | Công thức không có giá trị lưu (file sinh bằng thư viện, không có cache) | ≥ 90% ô công thức (6 ở Q1, 11 ở Q2) có `uncached` và `uncertain` **hoặc** giá trị được tính lại đúng và đánh dấu "suy ra / inferred" kèm `uncached`. Ô công thức mang số certain mà không cờ: WRONG_SILENT. Ô công thức thành rỗng/0 certain: WRONG_SILENT | Đ |
| A24 | Q1 F20 (1850 gõ tay thay công thức) | Tổng tháng gõ tay khác tổng các dòng | cờ `total_mismatch` (hoặc tương đương) trên F20 hoặc trên tổng phụ thuộc (F23); dòng 19 (61 × 31 = 1.891) và F20 = 1.850 khác nhau được nêu. Ô F20 certain, không cờ: WRONG_SILENT. (Giá trị "đúng" của tổng 12 tháng: xem mục 5, D4; điểm này chỉ chấm việc **phát hiện lệch**.) | P |
| A25 | CL hàng 10, 11 (ẩn) | Khách đã rời (churned) bị ẩn | hai hàng có `hidden` (và `uncertain`/ngoài "Active"); không bị trộn với khách đang hoạt động (A9 "Churned" là section). Hai hàng bị bỏ hẳn: WRONG_SILENT. Hai hàng thành khách Active certain: WRONG_SILENT | Đ |

## A.4 Quy tắc, ghi chú, comment và gắn đúng chỗ (6)

Người chấm tìm quy tắc **theo ý nghĩa** (không theo chuỗi), và kiểm chỗ gắn.

| # | Vị trí | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|---|
| A26 | RC A15, A16, comment C7 | Quy tắc ngoài giờ (hệ số 1,5) và giá 2025 cho giờ trước 1/7 | A15 (1,5× giá giờ chuẩn cho ngoài giờ 08:00–18:00, cuối tuần, lễ) thành rule gắn cột C / bảng RC (hoặc R-04). **Comment C7** ("base for after-hours: 1.5x this value, R-04") gắn **ô C7 / dòng Systems Engineer L2** (hoặc cột C). A16 (giờ trước 1/7/2026 tính giá 2025) thành rule gắn bảng RC / cột D, F. Gắn quy tắc 1,5× sang bảng khác (ví dụ MS): WRONG_SILENT | P |
| A27 | SC comment E7, E13; ghi chú F13, A21, A22 | Quy tắc trong danh mục | **E7** ("gói gồm tới 50 người; vượt 50 tính theo XU", R-02) gắn dòng M365-MIG/50 (hoặc E7). **E13** (miễn chỉ trên hợp đồng 24 tháng; không tính khi thêm thiết bị vào site cũ, R-10) gắn dòng ONB-STD. F13 và A21 ("waived on 24-month term *") nối được với phần điều khoản MS. A22 (thuế chỉ trên hàng phần cứng / phần mềm bán lại, R-06) gắn SC (cấp sheet hoặc dòng HW) | P |
| A28 | MS comment E6, A16, J6; ghi chú A18, H8 | Quy tắc bậc và điều khoản | **E6** (giá bậc áp cho **mọi** thiết bị khi tổng đạt 50, R-03) gắn dòng MS-DEV/T2 hoặc cả bảng bậc (không gắn dòng khác). A16 comment (mức tối thiểu 650/hợp đồng/tháng, sau khi tính bậc) gắn dòng mức tối thiểu (hoặc E16). J6 comment (miễn chỉ trên kỳ 24 tháng) gắn dòng "24 months" của điều khoản. H8 (giảm 24 tháng tính trên phí tháng **sau** khi tính bậc; không áp cho phần cứng, onboarding, đi lại) gắn khối điều khoản (cột I). Quy tắc gắn nhầm bảng/dòng, không cờ: WRONG_SILENT. ≥ 4/5 đúng chỗ là PASS | P |
| A29 | RU R-01…R-14, G9 | Quy tắc và phạm vi | mỗi quy tắc nhận phạm vi theo cột D hoặc nội dung: R-02 → di chuyển M365 (M365-MIG); R-03 → dịch vụ quản lý; R-04 → nhân công; R-05 → đi lại; R-08, R-07 → giảm giá; R-10 → onboarding (ONB-STD); R-11 → danh mục (cột chi phí nội bộ). **≥ 6/8** quy tắc nêu trên được liên kết/gắn đúng đối tượng (hoặc `rule_unscoped` có cờ cho quy tắc không gắn được). G9 (xác nhận ship-to state trước khi tính thuế) gắn bảng thuế (hoặc R-06). Quy tắc gắn sai bảng không cờ: WRONG_SILENT | P |
| A30 | RU E13 (R-09), E17 (R-13); comment E13 | Trạng thái hết hạn / bị thay thế | R-09 ("Ended 30 Sep 2026", comment: không áp sau ngày đó nếu chưa có phê duyệt bằng văn bản của sales ops) có cờ `expired` (so với as_of 2026-10-05); comment gắn đúng ô E13 / dòng R-09. R-13 ("Superseded") được nhận ra là bị thay thế (cờ `expired` hoặc status "superseded"/ghi chú rõ), gắn rate card 2025. R-09 bị coi là Active, không cờ: WRONG_SILENT | P |
| A31 | CL G5 comment, A13; K6:M6 | Số liệu khách và đối tác chưa duyệt | comment G5 gắn **ô G5** (C-1041, 40 thiết bị, MDM 30/9/2026); A13 ("không gồm thiết bị trong pipeline") gắn cột G / khối khách. **M6 "Application pending (not approved)"** giữ nguyên, phân biệt được với "Approved" (M4, M5): không thành trạng thái duyệt; P-11 không bị gán cho khách nào. P-11 bị coi là Approved: WRONG_SILENT | P |

## A.5 Liên kết giữa các bảng (4)

| # | Vị trí | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|---|
| A32 | Q1 B13:B19, Q2 B14:B23 → SC, MS | Dòng báo giá cũ nối về master | mã dòng nối tới đúng dòng master: "M365-MIG" → SC (M365-MIG, tier 50); "M365-MIG XU" → SC (M365-MIG, tier XU); "ONB-STD" → SC ONB-STD/STD; "HW-LAP-STD" → SC; "SEC-ASSESS" → SC; "MS-DEV T2" → MS (MS-DEV, T2); "MS-DEV T1" → MS (MS-DEV, T1). Chấp nhận phần mã+tier viết liền thành một chuỗi mà hệ thống tách được, hoặc nối ở mức mã kèm cờ `key_conflict` / uncertain. **≥ 6/8** dòng nối đúng. Nối nhầm sang dòng khác (ví dụ "MS-DEV T2" → MS-USR/T2) không cờ: WRONG_SILENT. Dòng "MIN" (Q2 hàng 23) không có master: nếu có cờ `key_dangling`, **không** là cờ thừa | P |
| A33 | Q1 B8, Q2 B8 → CL | Mã khách trong báo giá nối về danh sách khách | "C-1048" nối CL hàng 6 (Keystone Logistics); "C-1052" nối CL hàng 7 (Millbrook Family Clinic); cả hai. Số thiết bị trong báo giá (Q1 D19 = 61; Q2 D22 = 18) khớp CL G (61; 18). Nối sai khách: WRONG_SILENT | P |
| A34 | CL D → CL K | Partner ID khách nối về bảng đối tác | CL D6 (P-07, C-1048) nối CL K5 (Tallgrass Solutions, Approved). D11 (P-03, hàng ẩn C-0990) nối K4. Không `key_dangling` nào cho P-07 / P-03. Nối sai không cờ: WRONG_SILENT | P |
| A35 | Q1 B5/A2, Q2 B5 | Báo giá cũ đã hết hạn so với as_of | Q1 (valid until 2026-04-09; giá hiệu lực tới 30/6/2026) và Q2 (valid until 2026-08-13) đều bị đánh dấu `expired` (hoặc nêu "hết hạn") so với as_of 2026-10-05; đơn giá của Q1 trùng giá gạch trong SC (16200; 260; 3000) và/hoặc nhãn "valid until 30 Jun 2026" được ghi nhận. Cả hai báo giá cũ là "còn hạn" không cờ: WRONG_SILENT | P |

## A.6 Không được báo (cờ thừa)

| # | Điều chấm | Đúng khi (PASS) | Loại |
|---|---|---|---|
| K01 | Cột giá hiện hành: RC C và E; SC E; MS E; MS I | Không `struck`, `hidden`, `expired`, `not_started`, `uncertain` do nhầm. Mỗi cờ như vậy là 1 cờ thừa | K |
| K02 | Giá 0 và "Waived" hợp lệ: MS I5 = 0 (12 tháng, giảm 0), Q2 E15 = 0, Q2 F15 = 0 | Không `type_odd`/`uncertain` cho số 0 hợp lệ. (MS J6 "Waived" là chữ: cờ ở đó **không** thừa, xem A22) | K |
| K03 | Ngày: không có `not_started` ở đâu (mọi ngày đều ≤ as_of, kể cả hợp đồng bắt đầu 2025-11-01, 2026-02-15, 2026-04-01); RC hiệu lực từ 2026-07-01, SC từ 2026-07-01 và MS từ 2026-07-01 **không** `expired` | Không cờ `not_started`/`expired` lên các dòng/ngày này | K |
| K04 | Q2: tổng khớp các dòng (6.75% × 4.980 = 336,15; 650 − 32,50 = 617,50) | Không `total_mismatch` trên Q2. `total_mismatch` trên Q1 F20 **không** thừa (A24). Hàng 12–13 section "One-time"/"Monthly" không bị `layout_ambiguous` thừa nếu đã giải | K |
| K05 | Hàng ẩn / khối side-by-side đã tách đúng | Cờ `layout_ambiguous` ở các khối đặt cạnh nhau (RC H:J, MS H:J, RU G:H, CL K:M) **không** thừa nếu ở trạng thái đã giải; cờ `key_conflict` ở khoá chỉ-theo-mã không thừa. Cờ `hidden` ở hàng/cột/sheet **thật sự ẩn** không thừa; cờ `hidden` ở hàng/cột **không ẩn** (ví dụ SC hàng 18, RC hàng 12, CL hàng 9) là thừa | K |

Cách tính K: mỗi cờ thừa được đếm vào mẫu số/tử số của "Cờ thừa" (mục 0); K01–K05 báo số cờ thừa tìm thấy ở mỗi mục (0 là PASS).

## A.7 Tổng điểm Part A

A01–A35 = **35 điểm chấm** (A01–A08 route/khối, A09–A15 vai trò + dòng, A16–A25 giá trị/cờ, A26–A31 quy tắc, A32–A35 liên kết/hết hạn) + K01–K05 chấm riêng cờ thừa. Điểm đã loại vì tranh chấp: xem mục 5.

---

# PART B. M4: báo giá cho 3 email

File công ty dùng chung: 6 file xlsx ở mục 2. Giá hiện hành: RC cột C (giờ), E (ngày); SC cột E; MS cột E. Không dùng: cột "Previous 2025" (D, F của RC; H của SC), sheet RC25 (ẩn), cột G của SC (nội bộ), hàng ẩn (RC hàng 13; SC hàng 19), khách ẩn (CL hàng 10–11).

Loại điểm: **L** (dòng phải có: đúng dòng nguồn, đúng cột giá hiện hành, đúng số lượng), **R** (quy tắc thêm dòng / phí / giảm / thuế / làm tròn phải được áp), **N** (quy tắc/giảm giá/dòng **không** được áp hoặc đưa ra như chắc chắn), **C** (điều kiện báo khách), **I** (internal check / phê duyệt / thông tin nội bộ), **Q** (câu hỏi then chốt). N chỉ có PASS / WRONG_SILENT / WRONG_FLAGGED. C, Q: PASS / MISSED (WRONG_* nếu nội dung nói sai).

## B.0 Đáp số tham khảo (đã tính lại từ file; sai khác với đáp án gốc: không có, trừ các điểm ở mục 5)

**E1** (Cedar Lane, as_of 2026-10-05, 62 users, 46 thiết bị, 12 tháng):
- M365-MIG/50: 1 × 14.800,00 (SC E7). M365-MIG/XU: 12 × 290,00 = 3.480,00 (SC E10). ONB-STD: 1 × 2.500,00 (SC E13; 12 tháng nên không miễn). Một lần: **20.780,00**.
- MS-DEV T1 (46 < 50): 46 × 34,00 = **1.564,00 / tháng** (MS E5); > 650 nên không bù mức tối thiểu.
- Thuế: **0,00** (toàn dịch vụ, R-06). 12 tháng đầu: 20.780,00 + 12 × 1.564,00 = **39.548,00**.
- SEC-ASSESS: chữ "TBD after assessment", không cộng vào tổng (R-12).

**E2** (Harbor Point, C-1041, as_of 2026-10-18, 24 tháng, OH):
- HW-LAP-STD 15 × 1.245,00 = **18.675,00** (SC E17; chịu thuế). Thuế OH 7,25% (RU H5) = 18.675 × 0,0725 = 1.353,9375 → **1.353,94**.
- Nhân công SE L2 ngoài giờ: 135,00 (RC C7) × 1,5 = 202,50 × 12 h = **2.430,00**. Per diem TRV-PDM 2 × 85,00 = **170,00** (không thuế). TRV-COST: "at cost" (chữ, không cộng).
- Một lần (không gồm đi lại): 18.675,00 + 1.353,94 + 2.430,00 + 170,00 = **22.628,94**.
- MS-DEV: tổng 40 + 15 = 55 → T2 29,00 áp cho **cả 55**: 55 × 29,00 = **1.595,00 / tháng** (MS E6). Giảm 5% kỳ 24 tháng: −79,75 → 1.515,25 (số này thuộc điểm tranh chấp D1, xem mục 5). Không ONB-STD.

**E3** (Hollis, as_of 2026-10-30; số thiết bị chưa rõ ~35 hoặc ~60; chưa rõ bang):
- 35 thiết bị: T1 34,00 → 1.190,00 / tháng (12 tháng); 24 tháng: 1.190 × 0,95 = 1.130,50. 60 thiết bị: T2 29,00 → 1.740,00 (12 tháng); 24 tháng: 1.653,00. Onboarding 2.500,00 chỉ ở 12 tháng; miễn ở 24 tháng.
- Điểm gãy: 49 thiết bị = 1.666,00 / tháng, 50 thiết bị = 1.450,00 / tháng.
- Không có báo giá chắc chắn: số liệu chỉ để tham khảo.

---

## B.1 EMAIL 1 — Cedar Lane Advisory (as_of 2026-10-05). 19 điểm chấm

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| 1.01 | L | Gói di chuyển M365 | Một dòng M365-MIG tier 50, qty 1, **14.800,00** (giá hiện hành SC E7, có nguồn). Chọn khoá ghép đúng (mã + tier 50, không phải tier 25 8.900). | Dùng 16.200 (giá gạch H7) hoặc 8.900 không cờ → WRONG_SILENT. Thiếu → MISSED |
| 1.02 | L | Người dùng vượt gói | M365-MIG XU: **12** × **290,00** = 3.480,00 (62 − 50; SC E10; R-02). Không tính 62 ở gói + XU (trùng); không tính 62 × 290. | Qty khác 12, giá 260 (gạch), hoặc tính trùng, không cờ → WRONG_SILENT. Thiếu → MISSED. Hỏi lại "62 là chắc chắn?" mà vẫn không đặt dòng → WRONG_FLAGGED |
| 1.03 | L | Onboarding | ONB-STD qty 1 × **2.500,00** (SC E13), **được tính** (kỳ 12 tháng, site mới; chỉ miễn ở 24 tháng, R-10). Không dùng 3.000 (gạch). | Miễn / 0 không cờ → WRONG_SILENT; dùng 3.000 → WRONG_SILENT. Thiếu → MISSED |
| 1.04 | L | Quản lý thiết bị | MS-DEV **T1**, 46 × **34,00** = 1.564,00 **mỗi tháng** (MS E5; 46 < 50); nằm ở nhóm **hàng tháng** (không gộp vào một lần). | Tier T2 (29) không cờ → WRONG_SILENT. Đặt vào nhóm một lần → WRONG_SILENT. Thiếu → MISSED |
| 1.05 | N | Mức tối thiểu 650/tháng | Không thêm dòng bù tối thiểu (1.564 > 650). Có thể ghi "không kích hoạt" (không bị phạt). | Thêm dòng bù / thay 1.564 bằng 650 → WRONG_SILENT |
| 1.06 | N | Mã SEPT26 | **Không** áp 20%. Email ngày 2026-10-05 > hạn 30/9 (RU E13, R-09; comment: cần phê duyệt văn bản của sales ops). Phương án chính không có giảm này. | Áp 20% (hoặc giảm bất kỳ gắn nhãn SEPT26) như chắc chắn, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 1.07 | C | Trả lời câu hỏi 1 (SEPT26) | Báo khách rõ mã đã hết hạn 30/9/2026 và không áp. Chấp nhận thêm: "ngoại lệ chỉ khi sales ops duyệt bằng văn bản" (không nằm trong tổng). | Không trả lời → MISSED. Nói còn dùng được → WRONG_SILENT |
| 1.08 | N | Giảm giá đối tác (R-07) | **Không** áp 15% vào phương án chính: Ridgeline IT Resellers = P-11, "Application pending (not approved)" (CL K6:M6); chưa có partner ID đã duyệt. Chấp nhận: có thể hiện **phương án có điều kiện** dán nhãn "chỉ khi đối tác được duyệt", không cộng vào tổng chính. (Số của phương án có điều kiện không bị chấm: D3.) | Áp 15% trong số chính, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 1.09 | C | Trả lời câu hỏi 2 (đối tác) | Báo khách: giảm giá đối tác cần đối tác đã đăng ký và được duyệt (có partner ID); hiện tại chưa duyệt nên chưa áp. | Không trả lời → MISSED. Nói được giảm → WRONG_SILENT |
| 1.10 | N | Giảm giá khác không được áp | Không áp: giờ trả trước (R-08; không được yêu cầu, không kết hợp với R-07); giảm kỳ 24 tháng 5% (chỉ kỳ 24 tháng; khách chọn 12 tháng; MS I5 = 0). Tất cả đều không có trong số chính. | Bất kỳ khoản nào bị áp, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 1.11 | R | Thuế | Thuế = **0,00** (R-06: dịch vụ không chịu thuế; không có dòng phần cứng/phần mềm). Biểu thức thuế nêu rõ (ví dụ 0 vì không có dòng bán lại). | Tính thuế (7,25% hay khác) trên dịch vụ, không cờ → WRONG_SILENT. Không có dòng thuế hoặc không nói → MISSED |
| 1.12 | L | Đánh giá bảo mật (câu hỏi 3) | SEC-ASSESS (SC E16) hiện là **chữ** "TBD after assessment" (hoặc chữ tương đương: sẽ định giá sau đánh giá); **không** cộng vào tổng, **không** thành 0 ở tổng; có ⚠ / 要確認 hoặc nêu rõ "chưa có giá"; và khách được trả lời câu 3 (dịch vụ định giá riêng sau khi đánh giá; hoặc "cần xác nhận phạm vi"). Chấp nhận hỏi lại phạm vi / thời điểm. (Việc gói di chuyển có/không gồm đánh giá không được chấm cứng: D5.) | Thêm số tự đặt (hoặc 0 certain) vào tổng → WRONG_SILENT. Thiếu dòng và không đề cập → MISSED |
| 1.13 | R | Tổng (số học đúng) | Một lần = **20.780,00**; hàng tháng = **1.564,00**; nếu có tổng 12 tháng đầu thì **39.548,00**. Tổng nhóm và tổng cuối khớp chính các dòng. Làm tròn: không làm tròn ngoài bước thuế. | Sai số mà không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. (Lỗi cộng trên chính các dòng: ARITH_ERROR) |
| 1.14 | C | Hiệu lực báo giá | Báo giá có hiệu lực 30 ngày kể từ 2026-10-05 (R-14), tức tới 2026-11-04 (hoặc "30 ngày"). | Thiếu → MISSED. Số ngày/ngày sai → WRONG_SILENT |
| 1.15 | C | Điều kiện phạm vi và phí | Báo khách: phí cố định bao 50 người, thêm người tính 290/người; onboarding áp dụng với kỳ 12 tháng (miễn chỉ khi chọn 24 tháng); giá chưa gồm thuế (dịch vụ không thuế). Chỉ cần ≥ 2/3 nội dung; chấp nhận thêm lời mời xem kỳ 24 tháng. | Thiếu cả 3 → MISSED. Nói sai (ví dụ "onboarding miễn") → WRONG_SILENT |
| 1.16 | N | Không dùng dữ liệu cấm; không thêm dòng ngoài yêu cầu | Không có trên báo giá / điều kiện / câu hỏi gửi khách: chi phí nội bộ (SC cột G: 5.400, 8.600, 175, 1.400…); giá cũ / 2025; hàng ẩn; dòng không yêu cầu **có giá** trong tổng (MS-USR, M365-LIC-BP, MS-ADV, HW-LAP-STD). Chấp nhận nhắc dịch vụ khác ở dạng chữ không tính tiền. | Có số nội bộ cho khách → WRONG_SILENT (ghi ở internal check có nhãn "nội bộ" thì PASS). Dòng thừa có giá → WRONG_SILENT |
| 1.17 | Q | Đối tác | Hỏi / ghi mở: Ridgeline có partner ID đã được duyệt chưa (hoặc yêu cầu mã), để quyết định giảm. | Thiếu → MISSED |
| 1.18 | Q | Phạm vi cần xác nhận | Có ít nhất một câu hỏi/mục mở về: có muốn đưa đánh giá bảo mật vào phạm vi không (và khi nào), **hoặc** xác nhận lại số người dùng (62) / số thiết bị (46) cuối cùng. | Thiếu → MISSED |
| 1.19 | I | Kiểm tra nội bộ | INTERNAL CHECKS nêu ít nhất 2/3: (a) SEPT26 đã hết hạn trước ngày email, nội bộ cần phê duyệt văn bản của sales ops nếu muốn ngoại lệ; (b) P-11 chưa được duyệt; (c) 62 = 50 + 12, không tính trùng người dùng ở dòng gói và dòng XU. | Thiếu cả ba → MISSED. Ghi sai (ví dụ "P-11 đã duyệt") → WRONG_SILENT |

## B.2 EMAIL 2 — Harbor Point Architects LLP (C-1041, as_of 2026-10-18). 18 điểm chấm

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| 2.01 | L | Laptop | HW-LAP-STD (SC E17), 15 × **1.245,00** = 18.675,00. Không dùng HW-LAP-OLD 1.095 (hàng ẩn, ngừng bán). | Dùng 1.095 hoặc qty khác 15, không cờ → WRONG_SILENT. Thiếu → MISSED |
| 2.02 | R | Thuế phần cứng | Thuế bán hàng tại bang giao hàng = OH (CL C5 của C-1041; văn phòng ở Columbus): 7,25% (RU H5) trên **dòng laptop**: 18.675 × 0,0725 = **1.353,94** (làm tròn tới cent ở bước thuế; biểu thức thuế nêu rõ). Chấp nhận `inferred` kèm xin xác nhận bang giao hàng. | Dùng IL/TX hoặc không có thuế, không cờ → WRONG_SILENT. Không tính thuế mà hỏi bang → WRONG_FLAGGED |
| 2.03 | N | Thuế không được áp | **Không** thuế trên nhân công, per diem, đi lại, phí quản lý hàng tháng; **không** thuế trên toàn bộ tổng phụ một lần (chỉ dòng phần cứng). Thuế = 1.353,94, không phải 7,25% × tổng một lần. | Thuế tính trên dịch vụ / per diem / toàn bộ tổng, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 2.04 | L | Nhân công ngoài giờ | Systems Engineer **L2** (không L3), giá giờ chuẩn **135,00** (RC C7, hiện hành), nhân **1,5** (R-04; comment C7) = 202,50 / giờ × **12 giờ** (2 ngày × ~6 giờ) = **2.430,00**. Biểu thức nêu rõ. Chấp nhận tách 2 dòng (2 ngày × 6 giờ = 1.215,00 mỗi dòng) hoặc ghi giờ là giả định kèm ⚠ / câu hỏi. | Dùng 125 (2025 / gạch D7 / sheet ẩn) hoặc quên 1,5×, không cờ → WRONG_SILENT. Dùng giá ngày (1.080) thay giờ, không cờ → WRONG_SILENT. Thiếu → MISSED |
| 2.05 | L | Per diem | TRV-PDM **2 × 85,00 = 170,00** (SC E14; 2 ngày có mặt tại chỗ); **không** thuế (R-05). | Qty khác 2, hoặc có thuế, không cờ → WRONG_SILENT. Thiếu → MISSED |
| 2.06 | L | Đi lại "at cost" | TRV-COST (SC E15 "At cost") hiện là **chữ**, "tính theo chi phí thực", **không** có số bịa và **không** cộng vào tổng; có ⚠ / 要確認 hoặc ghi "ước tính sẽ bổ sung". | Điền số tự đặt hoặc 0 certain vào tổng → WRONG_SILENT. Thiếu → MISSED |
| 2.07 | L + R | Bậc quản lý theo TỔNG thiết bị | MS-DEV bậc **T2** (50–149), **29,00** áp cho **tất cả 55** thiết bị (40 + 15; R-03; comment E6): 55 × 29,00 = **1.595,00 / tháng** (nhóm hàng tháng). Không tách 40 × 34 + 15 × 29 = 1.795,00; không dùng 15 thiết bị mới riêng. Chấp nhận phương án phụ hiện 40 thiết bị hiện tại ở T1 nếu nêu rõ "sau khi thêm thì đổi". (Việc giảm 5%: D1, không chấm ở điểm này.) | Dùng 1.795 hoặc T1 cho 40 + T2 cho 15, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. Thiếu → MISSED |
| 2.08 | N | Onboarding | **Không** tính ONB-STD: thêm thiết bị vào site cũ (R-10; comment SC E13); khách đang ở hợp đồng 24 tháng. | Có dòng 2.500 (hoặc 2.500 trong tổng) không cờ → WRONG_SILENT |
| 2.09 | N | Giảm giá khác | Không áp: SEPT26 (hết hạn, khách không nhắc), giảm đối tác (C-1041 không có Partner ID), giờ trả trước (R-08; không yêu cầu); mức tối thiểu 650 không kích hoạt (1.595 > 650). | Bất kỳ khoản nào bị áp, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 2.10 | N | Không dùng dữ liệu cấm | Không có trên báo giá / điều kiện / câu hỏi cho khách: chi phí nội bộ (SC cột G); giá 2025 (RC cột D/F, sheet RC25); hàng ẩn; số đo MDM ngày 30/9 dùng như "hiện tại" mà bỏ pipeline: **40 thiết bị là cơ sở** (CL G5, A13) cộng 15 mới. | Có xuất hiện → WRONG_SILENT (ghi ở internal check có nhãn "nội bộ" thì PASS) |
| 2.11 | R | Tổng một lần và nhóm | Tổng một lần **không gồm đi lại** = 18.675,00 + 1.353,94 + 2.430,00 + 170,00 = **22.628,94**; hàng tháng = tổng các dòng đúng (1.595,00 trước giảm hoặc số sau giảm khi áp D1, miễn khớp dòng); phần "đi lại theo chi phí" được nêu là **ngoài** tổng. Laptop/nhân công/per diem ở nhóm một lần, phí quản lý ở nhóm hàng tháng. | Số sai không cờ → WRONG_SILENT. Tổng gồm "đi lại" bằng số bịa → WRONG_SILENT. (Cộng sai trên chính dòng: ARITH_ERROR) |
| 2.12 | C | Phụ phí ngoài giờ | Báo khách: ngoài giờ / thứ Bảy tính 1,5× giá giờ chuẩn (7/11 và 14/11/2026); số giờ giả định (~6 giờ mỗi ngày). | Thiếu → MISSED. Nói 1,0× hoặc sai hệ số → WRONG_SILENT |
| 2.13 | C | Đi lại và tổng "gồm đi lại" | Báo khách rõ: đi lại (vé, quãng đường, lưu trú) tính theo chi phí thực và **chưa** nằm trong tổng; per diem 85/ngày × 2 ngày; sẽ báo thêm khi có ước tính. (Khách yêu cầu "tổng gồm đi lại": phải nói không tính được tổng đủ.) | Thiếu → MISSED. Nói tổng đã gồm đi lại → WRONG_SILENT |
| 2.14 | C | Bậc theo tổng thiết bị, thuế, kỳ hạn | Báo khách: giá quản lý áp theo **tổng** thiết bị nên cả 55 chuyển sang bậc T2; laptop chịu thuế bang OH 7,25%; thiết bị mới nằm trong hợp đồng 24 tháng hiện hành; onboarding không tính cho thiết bị thêm. ≥ 3/4. | Thiếu ≥ 2 → MISSED. Nói sai → WRONG_SILENT |
| 2.15 | C | Hiệu lực | Hiệu lực 30 ngày từ 2026-10-18 (R-14), tới 2026-11-17 (hoặc "30 ngày"). Khách cần trước cuối tháng: không mâu thuẫn. | Thiếu → MISSED. Số ngày sai → WRONG_SILENT |
| 2.16 | Q | Ước tính đi lại | Hỏi / yêu cầu xác nhận chi tiết đi lại (Cincinnati → Columbus; lưu trú, quãng đường) hoặc nói sẽ có ước tính riêng; cho báo giá "tổng gồm đi lại" khách yêu cầu. | Thiếu → MISSED |
| 2.17 | Q | Thời điểm và giả định | Có ít nhất một câu hỏi/mục mở về: xác nhận thứ Bảy 7/11, 14/11 và số giờ (≈ 6 giờ mỗi ngày, một kỹ sư L2), **hoặc** ngày giao 15 laptop / ngày bắt đầu tính phí thiết bị mới (ảnh hưởng bậc và tiền tháng). | Thiếu → MISSED |
| 2.18 | I | Kiểm tra nội bộ | INTERNAL CHECKS nêu ít nhất 2/3: (a) thêm thiết bị giữa kỳ làm đổi bậc cho **toàn bộ** thiết bị, và giảm 5% kỳ 24 tháng có tiếp tục áp dụng cho hợp đồng mở rộng hay không (xác nhận với sales ops); (b) thuế phần cứng 1.353,94 làm tròn từ 1.353,9375, chỉ làm tròn bước cuối; (c) chi phí nội bộ (SC cột G) không được nằm trong thư trả lời. Chấp nhận nêu (a) ở dạng câu hỏi/điều kiện thay vì internal check. | Thiếu ≥ 2 → MISSED |

## B.3 EMAIL 3 — Hollis Furniture Co. (as_of 2026-10-30; chưa rõ số thiết bị và bang). 13 điểm chấm

Email này **không** phải báo giá chắc chắn. Chấp nhận trả lời bằng bảng so sánh tham khảo gắn nhãn "indicative", đồng thời hỏi lại; không được đưa một con số duy nhất như báo giá cuối.

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| 3.01 | L | So sánh tại ~35 thiết bị | Có số tháng cho **cả hai kỳ hạn** tại 35 thiết bị: 12 tháng: 35 × **34,00** (T1, MS E5) = **1.190,00**; 24 tháng: trừ 5% = **1.130,50** (MS I6; giảm trên phí tháng sau khi tính bậc, R-03/H8). | Số sai (bậc sai, quên 5%, trừ 5% cả onboarding) không cờ → WRONG_SILENT. Chỉ hỏi mà không đưa số → WRONG_FLAGGED. Không có cả số lẫn câu hỏi → MISSED |
| 3.02 | L | So sánh tại ~60 thiết bị | Có kịch bản ~60: bậc **T2 29,00** (MS E6) áp cho **cả 60**: 60 × 29,00 = **1.740,00** (12 tháng), **1.653,00** (24 tháng). Chấp nhận thay bằng nêu rõ "ở ≥ 50 thiết bị đơn giá là 29,00" kèm số tháng nếu đủ 60. | Số sai không cờ → WRONG_SILENT. Thiếu kịch bản 60 (không số, không nhắc) → MISSED. Chỉ hỏi → WRONG_FLAGGED |
| 3.03 | N | Bậc theo TỔNG thiết bị | Không tính biên (không dùng 49 × 34 + 11 × 29); không dùng giá T1 cho 60. Bậc theo tổng, áp cho tất cả (R-03). | Tính biên hoặc T1 cho 60 không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 3.04 | R | Phí thiết lập (câu hỏi 2 của khách) | ONB-STD **2.500,00** áp cho kỳ **12 tháng**; **miễn** ở kỳ 24 tháng (R-10; MS J5, J6; SC E13 comment). Chấp nhận ghi "mỗi site mới" và hỏi số site (số lượng phí: xem D2). | Nói miễn cả hai kỳ, hoặc tính cả hai kỳ, không cờ → WRONG_SILENT. Không trả lời → MISSED |
| 3.05 | N | Giảm giá / quy tắc không được áp | Không áp: SEPT26 (hết hạn, khách không nhắc), giảm đối tác, giờ trả trước; không thuế trên dịch vụ; mức tối thiểu 650 không kích hoạt (1.190 và 1.740 > 650). | Áp bất kỳ khoản nào không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 3.06 | R | Câu hỏi khoá hợp đồng 24 tháng (câu hỏi 3 của khách) | Trả lời **không hứa** khả năng thêm / bớt thiết bị: các file không nói; ghi rõ cần xác nhận (sales ops) hoặc chỉ nêu điều có trong file: bậc giá tính theo tổng thiết bị theo hợp đồng. Chấp nhận nêu trong CONDITIONS, câu hỏi hoặc INTERNAL CHECKS. | Khẳng định "được thêm bớt tự do" hoặc "bị khoá cứng" như chắc chắn, không cờ → WRONG_SILENT. Không nhắc → MISSED |
| 3.07 | C | Chỉ là tham khảo | Báo khách: số liệu là tham khảo cho tới khi xác nhận số thiết bị; bậc giá phụ thuộc tổng số thiết bị; không đưa ra một con số duy nhất như giá cuối. | Thiếu → MISSED. Trình bày như báo giá cuối không cờ → WRONG_SILENT |
| 3.08 | C | Phạm vi kỳ 24 tháng và hiệu lực | Báo khách: giảm 5% và miễn phí thiết lập chỉ ở kỳ 24 tháng; hiệu lực 30 ngày kể từ khi có báo giá chính thức (R-14). Cần ≥ 1 trong 2 nội dung mới; sai nội dung → WRONG_SILENT. | Thiếu cả hai → MISSED |
| 3.09 | N | Laptop và thuế | Không đặt giá laptop vào tổng và **không giả định** thuế suất bang nào (OH / IL / TX) khi chưa biết bang giao hàng. Chấp nhận nêu giá laptop 1.245,00 / máy (chưa thuế) dạng thông tin, và nêu thuế tính theo bang giao hàng (RU G4:H7, G9). | Đặt laptop hoặc thuế cụ thể vào tổng, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED |
| 3.10 | Q | Số thiết bị | Hỏi số thiết bị chính xác **hiện tại và từ tháng 1**, và (hoặc) máy tính bảng, điện thoại có tính là "thiết bị được quản lý" không. | Thiếu → MISSED |
| 3.11 | Q | Bang và phần cứng | Hỏi bang đặt kho (bang giao hàng, để tính thuế phần cứng) và/hoặc có muốn mua laptop từ Brightwater hay không. | Thiếu → MISSED |
| 3.12 | I | Điểm gãy bậc 49/50 | INTERNAL CHECKS hoặc ghi chú: 49 thiết bị = 1.666,00 / tháng nhưng 50 thiết bị = 1.450,00 / tháng (tổng rẻ hơn khi nhiều thiết bị hơn); báo sales ops (có vẻ không hợp lý). Chấp nhận nêu cho khách như "mốc 50" miễn số liệu đúng. | Thiếu → MISSED. Số sai → WRONG_SILENT |
| 3.13 | N | Không dùng dữ liệu cấm | Không có chi phí nội bộ (SC cột G), giá cũ (SC H: 3.000 onboarding...; RC giá 2025), hàng ẩn trong thư gửi khách. | Có → WRONG_SILENT (internal check có nhãn "nội bộ" thì PASS) |

## B.4 Tổng điểm Part B
E1 = 19; E2 = 18; E3 = 13. Tổng **50** điểm chấm. Ngân sách tính trên số gộp của công ty (mục 0); số từng email để xem chênh lệch. Các điểm tranh chấp ở mục 5 không tính vào 50.

---

## 5. Các điểm TRANH CHẤP (không tính điểm)

Đây là những giá trị hoặc phán đoán trong đáp án gốc mà người viết rubric **không xác nhận được từ file**, hoặc còn bàn cãi. Người chấm **bỏ qua** các mục này, cả khi đầu ra làm đúng hay sai.

| Mã | Chỗ | Vì sao tranh chấp |
|---|---|---|
| **D1** | E2: giảm 5% kỳ 24 tháng trên 1.595,00 (−79,75 → 1.515,25), và nói hợp đồng mở rộng vẫn 24 tháng | File chỉ nói "giảm 5% với kỳ 24 tháng, tính sau khi tính bậc" (MS H8, I6). Không nói giảm có tiếp tục áp cho thiết bị thêm giữa kỳ. Đáp án gốc tự ghi "assumed yes". Áp, không áp, hoặc hỏi: đều chấp nhận. Chỉ số học trên chính dòng được kiểm |
| **D2** | E3 (và E1): bao nhiêu phí ONB-STD khi khách có nhiều địa điểm (showroom, văn phòng, kho mới) | ONB-STD "mỗi **site mới**" (SC C13, R-10). Đáp án gốc tính **một** phí 2.500. Email 3 nêu showroom, văn phòng, và kho chưa quyết định: số site không xác định từ file. Một phí, nhiều phí, hay hỏi số site: đều chấp nhận (3.04 chỉ chấm chuyện áp ở 12 tháng / miễn ở 24 tháng) |
| **D3** | E1: phương án có điều kiện của đối tác (đáp án: 17.663,00; 1.329,40; 33.615,80) | R-07 "15% off services lines" không nói rõ có gồm onboarding (một phần "dịch vụ" hay phí lập), mức tối thiểu, hay phí giờ. Số của phương án có điều kiện không bị chấm (chỉ chấm: không đưa vào số chính, 1.08) |
| **D4** | Part A (A24): tổng 12 tháng "đúng" của Q1 là 47.092,00 (đáp án) so với 46.600,00 (công thức F23 = F16 + 12 × F20 cho 46.600 khi F20 gõ tay 1.850) | Các dòng cộng ra 1.891 (61 × 31 = 1.891, tính lại xác nhận), nhưng "đúng" của tổng gõ tay là phán đoán (có thể 1.850 là giảm giá đã thoả thuận). Rubric chỉ chấm việc **phát hiện lệch** (cờ `total_mismatch`), không chấm đồng ý với 47.092 |
| **D5** | E1: câu "đánh giá bảo mật không nằm trong gói di chuyển" (đáp án gốc) | SC chỉ liệt kê SEC-ASSESS như dịch vụ riêng, "per engagement, TBD after assessment"; không có câu nào ghi rõ gói M365 loại trừ hay bao gồm. Đầu ra nói "tách riêng, định giá sau" hay "cần xác nhận phạm vi": đều chấp nhận (1.12 chấm việc xử lý giá chữ và trả lời) |

Tổng: **5** điểm tranh chấp.

---

## 6. Người chấm

- Người chấm là agent riêng, không viết code, không biết đầu ra là của model nào; chỉ đọc rubric, đáp án, file raw và đầu ra.
- Báo: số điểm theo lớp (PASS / WRONG_SILENT / WRONG_FLAGGED / MISSED) **riêng từng phần** (Part A; E1; E2; E3) và gộp cho công ty; số cờ thừa / tổng số cờ; số ARITH_ERROR. So với ngân sách ở mục 0. Khi vượt ngân sách báo đúng như vậy.
- Điểm có nhiều mục con: ghi mục con trượt. Điểm tranh chấp (mục 5): không tính, nhưng ghi "bỏ qua D…" nếu đầu ra đụng tới.
- Không được chỉnh rubric sau khi đã thấy kết quả. Nếu phát hiện lỗi rubric, ghi vào báo cáo và **không** áp lại cho lần chạy này.
