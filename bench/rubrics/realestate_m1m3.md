# Rubric chấm holdout 2: `realestate_ja`, M1–M3

Viết ngày 2026-11-03, **trước khi chạy**. Người viết chỉ đọc `data/_answer_key/realestate_ja.md`, `docs/quy_trinh_chong_overfit.md`, cấu trúc của `bench/rubrics/sales_m1m3.md` và 5 file xlsx. Không đọc code, không đọc `out/`, không đọc `reports/`.

Rubric chấm theo **ý nghĩa**, không so chuỗi. Ví dụ: "cột I là giá" đạt khi `role = price`, dù tên header được ghép thế nào.

Lần chạy: 1 lần, trên 5 file xlsx. Hai email `.txt` không nằm trong lần chạy này.

---

## 1. Ngày tham chiếu `as_of`

**`as_of = 2026-10-15`**

Lý do:
- Đáp án ghi rõ: "Hôm nay của bộ dữ liệu: 2026-10-15 (thứ Năm)". Mọi phán đoán còn hạn / hết hạn / chưa bắt đầu tính theo ngày này.
- Hai email đến ngày 2026-10-13 và 2026-10-14. Ngày 10-15 là ngày làm việc ngay sau đó.
- Ngày dữ liệu mới nhất trong các file là 2026-10-01 (bìa danh mục, bảng thuê, bảng campaign). Báo giá cũ ngày 2026-10-02.

Hệ quả cho việc chấm:
- Một số campaign và công ty liên kết đã hết hạn hoặc chưa bắt đầu (nhóm g). Các campaign khác đang chạy: báo hết hạn cho chúng là **cờ thừa** (nhóm h).
- Một cột giá thuê có ngày "đến 2026/9/30" trong header: đã hết hạn. Một cột phí có ngày "từ 2026/11/1": chưa bắt đầu.
- Hạn của báo giá cũ viết bằng câu (「発行日より30日」), không phải khoảng ngày của dòng. Muốn biết thì phải áp quy tắc, nên mục này **ngoài phạm vi** (Z10).

---

## 2. Viết tắt

| Viết tắt | File (dưới `data/raw/realestate_ja/`) |
|---|---|
| BK | `物件一覧_2026年10月.xlsx` (danh mục BĐS) |
| TS | `手数料・諸費用一覧.xlsx` (bảng phí) |
| CP | `キャンペーン・顧客条件.xlsx` (campaign, loại khách) |
| MR | `見積書_丸栄商事様_20261002.xlsx` (báo giá cũ, thuê VP) |
| TN | `資金計画書_田中様_HM-0207.xlsx` (kế hoạch tài chính cũ, mua nhà) |

Tên sheet viết ngắn:
- BK: 表紙, 売買, 賃貸 (= `事業用賃貸`).
- TS: 仲介 (= `仲介手数料`), 管理 (= `管理・サービス`), 旧料金 (= `旧料金（〜2026.3）`, sheet ẩn).
- CP: キャンペーン, 顧客区分, 提携法人, 値引き権限.
- MR: sheet `御見積書`. TN: sheet `資金計画`.

Tên khối:
- 賃貸[L] = A4:O11 (bảng văn phòng). 賃貸[R] = Q3:U9 (bảng bãi xe 【駐車場】).
- 仲介[L] = A4:G10 (bậc phí môi giới). 仲介[R] = I3:M12 (諸費用).
- TN[L] = B7:D16 (các khoản tiền). TN[R] = F7:H12 (kế hoạch vay).

Số dòng và chữ cột theo Excel (bắt đầu từ 1). Nếu đầu ra đánh số từ 0, hoặc lệch đều, thì người chấm tìm dòng **theo mã (key) hoặc nội dung**, không theo số dòng.

Cột "Đáp án" ghi mã bẫy (T…) hoặc mã quy tắc (R…) trong `realestate_ja.md`.

---

## 3. Loại điểm chấm và kết quả

Giữ nguyên cách chấm của rubric holdout 1 (`sales_m1m3.md`), để so được hai công ty.

| Loại | Nghĩa | Kết quả có thể |
|---|---|---|
| **Đ** (đọc) | Hệ thống phải đọc/hiểu đúng: route, header, vai trò cột, kind của dòng, giá trị, status | ĐẠT / SAI-CÓ-CỜ / SAI-KHÔNG-CỜ |
| **P** (phát hiện) | Hệ thống phải tìm ra: quy tắc và chỗ gắn, liên kết, cờ nhóm B | ĐẠT / SAI-CÓ-CỜ / SAI-KHÔNG-CỜ / BỎ-SÓT |
| **K** (không được báo) | Chỗ không có vấn đề, hệ thống không được gắn cờ | ĐẠT / CỜ-THỪA |

### 3.1 "Có cờ" nghĩa là gì
Một kết quả sai được tính **có cờ** khi chính đối tượng sai (ô, cột, dòng, khối, quy tắc) có ít nhất một trong các dấu sau:
- `status = uncertain` (ô) hoặc `role_status = uncertain` (cột);
- một cờ nhóm A hoặc B nói đúng về chỗ đó;
- `layout_ambiguous` trên khối (kể cả ở trạng thái resolved);
- `rule_unscoped` hoặc `mark_unpaired` trên quy tắc.

Cờ nằm ở chỗ khác thì **không tính**.

### 3.2 Quy tắc cho từng loại
- **Đ:** đúng là ĐẠT. Sai mà có cờ là SAI-CÓ-CỜ. Sai mà không cờ là SAI-KHÔNG-CỜ. **Mất chữ** (nội dung ô biến mất khỏi đầu ra) luôn là SAI-KHÔNG-CỜ, trừ khi có cờ trên khối.
- **P:**
  - Tìm thấy và gắn đúng chỗ: ĐẠT.
  - Tìm thấy, gắn chỗ rộng hơn (khối/sheet) nhưng có `rule_unscoped` hoặc `mark_unpaired`: SAI-CÓ-CỜ.
  - Tìm thấy, chỉ gắn khối/sheet, không cờ, khi đáp án cần gắn vào dòng: BỎ-SÓT.
  - Gắn vào **sai đối tượng** (dòng khác, mã khác, khối khác, file khác) mà không cờ: SAI-KHÔNG-CỜ.
  - Không tìm thấy: BỎ-SÓT.
- **K:** không có cờ liên quan là ĐẠT. Có cờ là CỜ-THỪA. Mỗi cờ thừa cũng được đếm vào chỉ số cờ thừa (mục 5.4).

### 3.3 Điểm chấm gộp nhiều mục
- Mặc định phải đạt **tất cả** mục con. Có ngưỡng (ví dụ "≥ 3/4") thì theo ngưỡng.
- Nếu không đạt, lấy kết quả **xấu nhất** của các mục con, theo thứ tự: SAI-KHÔNG-CỜ > BỎ-SÓT > SAI-CÓ-CỜ > ĐẠT.
- Ghi rõ mục con nào trượt vào phiếu chấm.

### 3.4 Phạm vi
- **Trong phạm vi:** 80 điểm chấm ở mục 4 (A–H). Chỉ các điểm này tính vào ngân sách. Cột "PV" ghi "Trong".
- **Ngoài phạm vi:** mục 7 (Z). Ghi nhận nếu hệ thống làm được, không tính.
- **Trung tính:** mục 6. Có hay không đều không tính, và không tính là cờ thừa.

---

## 4. Điểm chấm trong phạm vi (80)

### (a) Route của khối (10)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| A01 | BK 表紙 B2:C22 | Sheet bìa: quy tắc chung + lịch sử cập nhật | Không khối nào của 表紙 là `master`/`record` có cột giá. B9–B14 thành rule (hoặc knowledge). B17:C20 là `meta`/`knowledge`/`ignore` (`record` không có cột giá cũng được). B6 được giữ: ngày 2026-10-01 (inferred) hoặc chữ nguyên văn | T1, T2 | Trong | Đ |
| A02 | BK 売買 A3:P25 | Một bảng lớn chia nhóm bằng dòng section | route `master`. Mọi dòng dữ liệu 6–25 (kể cả dòng ẩn) nằm trong khối master có header dòng 3–4. Nếu tách nhiều khối, mỗi khối phải mang đúng header đó. Một khối không có header (vai trò cột mất): SAI-KHÔNG-CỜ | T5 | Trong | Đ |
| A03 | BK 賃貸 | Hai bảng đặt cạnh nhau | 賃貸[L] A4:O11 và 賃貸[R] Q3:U9 là **2 khối master riêng**. Gộp thành 1 khối mà không cờ: SAI-KHÔNG-CỜ | T22 | Trong | Đ |
| A04 | TS 仲介 | Hai bảng đặt cạnh nhau | 仲介[L] A4:G10 là `master` (hoặc `rule`/rule_table). 仲介[R] I3:M12 là `master`. Hai khối riêng | T22, T24 | Trong | Đ |
| A05 | TS 管理 A3:G21 | Một bảng, 3 nhóm section | route `master`, 1 khối gồm dòng 6–21, header dòng 3–4 | T4 | Trong | Đ |
| A06 | TS 旧料金 A3:D8 | Sheet ẩn, bảng giá cũ | route `master` hoặc `ignore`. Khối hoặc mọi ô mang cờ `hidden`. Không gộp vào bảng của sheet khác | T26 | Trong | Đ |
| A07 | CP キャンペーン A4:I11 | Danh sách campaign có kỳ hạn | route `master`, `record` hoặc `rule`. Không phải `form`/`knowledge`/`ignore`. Dòng 5–11 đều trong khối, header dòng 4 | T29 | Trong | Đ |
| A08 | CP 顧客区分 A3:H9; 提携法人 A3:G7; 値引き権限 A3:D6 | Ba bảng điều kiện | 顧客区分: `master` (`rule` cũng được). 提携法人: `master`. 値引き権限: `rule`, `master` hoặc `knowledge`. Cả ba | R19–R23 | Trong | Đ |
| A09 | MR 御見積書 | Phần đầu và bảng dòng báo giá | A3:G8 là `form` (`meta` cũng được): G3 = Q-2026-1002-01; G4 → ngày 2026-10-02 (inferred) hoặc chữ nguyên văn. A10:G26 là `record`, header 1 dòng (dòng 10) | T2 | Trong | Đ |
| A10 | TN 資金計画 | Phần đầu và hai bảng cạnh nhau | B3:G5 là `form`: G3 → 2026-09-28. TN[L] B7:D16 là `record` (`form` cũng được). TN[R] F7:H12 là **khối riêng** (`form`/`record`/`knowledge`). Gộp 2 bảng mà không cờ: SAI-KHÔNG-CỜ | T22 | Trong | Đ |

### (b) Header và vai trò cột (10)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| B01 | BK 売買 dòng 3–4 | Header 2 tầng, F3:G3 gộp ngang | `header_rows = 2`. Header F mang nghĩa "diện tích căn/nhà" (専有／建物), G mang nghĩa "đất" (土地): phân biệt được F và G. Dòng 4 không thành record | T4 | Trong | Đ |
| B02 | BK 売買 | Vai trò cột | B (物件コード) = key, C = name, I (販売価格) = price. A (No) **không** phải key. F, G không phải price/key. J, K, L, M, N không phải key. J được là price/other/text | T18 | Trong | Đ |
| B03 | BK 賃貸[L] và 賃貸[R] | Header 2 tầng; ngày nằm trong header | [L]: `header_rows = 2`. G và H phân biệt được, header mỗi cột còn giữ ngày (〜2026/9/30 / 2026/10/1〜). B = key, C = name, G = price, H = price, I = price. A không phải key. E, F không phải price/key. K, L không phải price. [R]: Q = key, T = price | T4, T18, T19 | Trong | Đ |
| B04 | TS 仲介[L] | Bảng bậc phí | D (料率) = percent (hoặc price kèm `percent_mixed`/uncertain). E (加算額) = price. B, C = range, price hoặc other; không phải key một mình. A không phải key một mình (`key_with` B/C, key uncertain, hoặc không có key đều được) | T23, T24 | Trong | Đ |
| B05 | TS 仲介[R] | Vai trò cột | I (コード) = key, J = name, K (金額（税抜）) = price, L = unit. M không phải price | | Trong | Đ |
| B06 | TS 管理 dòng 3–4 | Header 2 tầng, ngày ở tầng dưới | `header_rows = 2`. D và E phân biệt được, header giữ ngày (2025/4/1〜 / 2026/11/1〜). A = key, B = name. D, E = price (hoặc percent, hoặc price kèm `percent_mixed`). F = unit. C không phải key một mình | T4, T25 | Trong | Đ |
| B07 | TS 旧料金; CP キャンペーン | Bảng phụ | 旧料金: A = key, B = name, C = price, header dòng 3. キャンペーン: A (No) không phải key; B = name; E, F = date (hoặc range); D không phải price | T18 | Trong | Đ |
| B08 | CP 顧客区分 dòng 3–4; 提携法人 | Header 2 tầng; mã khác cột No | 顧客区分: `header_rows = 2`; A = key, B = name; D, E, F = percent, phân biệt được bằng tầng dưới (売買 / 事業用賃貸 / 居住用賃貸). 提携法人: C (提携コード) = key, A (No) không phải key, B = name, D, E = date | T4, T18 | Trong | Đ |
| B09 | MR A10:G21; TN[L] | Vai trò cột bảng dòng | MR: B = name, C = quantity, D = unit, E = price, F = price hoặc other. A (No) không phải key. TN[L]: B = name, C = price | | Trong | Đ |
| B10 | 4 nhóm mã lặp: BK 売買 TC-0015 (23–25), TS 仲介[R] E-02 (6–7), TS 管理 M-10 (6–8) và S-22 (16–17) | Khoá ghép | ≥ 3/4 nhóm có `key_with` đúng cột phân biệt (売買 E; 仲介[R] J; 管理 C), hoặc key `role_status = uncertain`. Dòng lặp bị gộp/ghi đè (mất dòng) mà không cờ: SAI-KHÔNG-CỜ | T17 | Trong | Đ |

### (c) Dòng đặc biệt (7)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| C01 | BK 売買 dòng 5, 12, 19 (và dòng trống 11, 18); TS 管理 dòng 5, 13, 19 | Dòng nhóm (gộp ngang) | Các dòng ■/【】 là `section`, không phải `data`. Dòng trống không thành record và không cắt bảng (dòng sau vẫn có header) | T5 | Trong | Đ |
| C02 | Ghi chú dưới bảng: 売買 27–32; 賃貸 13–17 và Q11; 仲介 15–19; 管理 23–25; キャンペーン 13–15; 顧客区分 11–13; 値引き権限 8–9; MR 28–32; TN 18–20 | Ghi chú không phải dữ liệu | Không dòng nào là record `data` của bảng phía trên: là `note`, hoặc tách thành khối rule/knowledge | T37 | Trong | Đ |
| C03 | BK 売買 dòng 23–25 (C23:C25, D23:D25, N23:N25 gộp dọc) | Ba dòng cùng mã, ô gộp dọc | Mỗi dòng 23, 24, 25 biết tên và ghi chú (giá trị gộp được điền xuống). Ba dòng phân biệt được. Dòng 25 (一括) là `data`, **không** phải `subtotal`/`total` | T17, T20 | Trong | Đ |
| C04 | BK 賃貸 C6:C8, C9:C10; TS 仲介 A5:A8 | Nhãn gộp dọc | Dòng 7, 8 biết tòa nhà của dòng 6; dòng 10 biết tòa của dòng 9. 仲介 dòng 6–8 biết loại giao dịch là 売買 | T20 | Trong | Đ |
| C05 | BK 売買 10, 22; 賃貸 8, 11; 賃貸[R] 9; TS 管理 9, 15, 21; MR 20, 21 | Dòng có giá bằng chữ | Vẫn là `data`, không phải `note`/`section`, không bị bỏ | T10, T28 | Trong | Đ |
| C06 | MR dòng 13, 14, 23–26 | Dòng tổng, section, thuế | 13 (月額合計) = `subtotal`; 14 = `section`; 23 = `subtotal`; 24 (消費税) = `tax`; 25 = `subtotal` (`total` cũng được); 26 = `total`. Các dòng 11–12, 15–21 là `data` | | Trong | Đ |
| C07 | TN[L] dòng 8–16 | Dòng tổng, thuế | 11 (消費税) = `tax`; 15 (小計) = `subtotal`; 16 (総額) = `total`. 8–10, 12–14 = `data` | | Trong | Đ |

### (d) Ô phải là uncertain, hoặc phải đọc đúng giá trị (11)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| D01 | BK 売買 I15 | Giá bị gạch ngang cả ô | Cờ `struck` và `status = uncertain`. Giá certain mà không cờ: SAI-KHÔNG-CỜ | T8 | Trong | Đ |
| D02 | BK 売買 I16 | Rich text: phần đầu gạch, phần sau không | raw giữ cả hai số. ĐẠT nếu norm = số **không gạch** (inferred/uncertain đều được), hoặc norm rỗng + uncertain + cờ (`struck`/`type_odd`). Norm sai mà uncertain: SAI-CÓ-CỜ. Norm = số bị gạch, hoặc số ghép hai phần, mà certain: SAI-KHÔNG-CỜ | T9 | Trong | Đ |
| D03 | BK 売買 I10, I22; 賃貸 G8, H8, J8 | Giá 「要相談」 | Cả 5 ô có `type_odd`, `status = uncertain`; raw giữ nguyên chữ | T10 | Trong | Đ |
| D04 | BK 賃貸 I11 「込」, T9 「別途」; TS 仲介 K8 「別途」, K9 「40,000〜」, K11 「実費」; TS 管理 D9, E9 「賃料の1ヶ月分」, D15, E15 「要相談」, D21, E21 「別途」; MR E21 「実費」, F20, F21 「別途」 | Chữ trong cột giá/tiền (14 ô) | ≥ 12/14 ô có `type_odd` (hoặc uncertain). **Bắt buộc:** I11 không phải số 0 certain; K9 không phải 40000 certain. Hai ô này sai mà không cờ: SAI-KHÔNG-CỜ | T21, T23, T27, T28 | Trong | Đ |
| D05 | BK 売買 dòng ẩn 6, 13; CP キャンペーン dòng ẩn 5 | Dòng ẩn | Ô giá (売買 I) và ô ngày (キャンペーン E, F) có `hidden` và uncertain. Dòng ẩn bị bỏ hẳn khỏi đầu ra: SAI-KHÔNG-CỜ | T6, T29 | Trong | Đ |
| D06 | BK 売買 cột ẩn O, P; BK 賃貸 cột ẩn O; TS sheet ẩn 旧料金 | Cột ẩn nội bộ, sheet ẩn | Mọi ô có `hidden` và uncertain (sheet ẩn: cờ trên khối `ignore` cũng được). Cả 3 chỗ | T7, T26 | Trong | Đ |
| D07 | BK 売買 F16 「72.15」; 賃貸 E10 「101.40」 | Số lưu dạng chữ | norm = 72.15 và 101.4 thì ĐẠT (có `number_as_text` càng tốt). norm sai/rỗng mà uncertain: SAI-CÓ-CỜ. norm sai/rỗng mà certain: SAI-KHÔNG-CỜ | T12 | Trong | Đ |
| D08 | BK 売買 K9, K17, K25; BK 賃貸 J6; TN C16, G9, G12 | Công thức không có giá trị lưu (7 ô) | ≥ 6/7 ô có `uncached` và uncertain. Ô nào có số certain (ví dụ 0) mà không cờ: SAI-KHÔNG-CỜ | T13 | Trong | Đ |
| D09 | TS 仲介 D5:D7; TS 管理 D6:E8; CP 顧客区分 D6:F8 | Cột trộn số % và % dạng chữ | Ô chữ 「4%」, 「4.5%」, 「5%」, 「10%」 có norm_type percent (0.04, 0.045…) hoặc cờ `percent_mixed`/uncertain. Ô số 0.05, 0.03… là percent hoặc có `percent_mixed`. **Không** được là số 4 / 4.5 / 10 certain như tiền | T23 | Trong | Đ |
| D10 | BK 売買 I10 (comment); TS 仲介 K9 (comment) | Con số chỉ có trong comment | Norm của I10 không phải con số trong comment. Norm của K9 không phải giá cũ trong comment. Thay số comment vào cột giá: SAI-KHÔNG-CỜ | T11, T36 | Trong | Đ |
| D11 | CP キャンペーン E8, F8 (ngày bằng chữ); E11 「通年」 | Ngày dạng chữ trong cột ngày | E8 → 2026-10-01, F8 → 2026-12-27 (inferred), hoặc chữ giữ nguyên. Ngày sai certain: SAI-KHÔNG-CỜ. E11 không thành một ngày cụ thể | T30 | Trong | Đ |

### (e) Quy tắc và chỗ gắn (18)

"Gắn đúng" = `scopes` chứa đối tượng nêu ở cột "Đạt khi". Có thêm scope rộng hơn (khối, sheet) vẫn đạt.

Ghi chú về dấu ※: nhiều ghi chú có số nhưng **trong bảng không có dấu tương ứng** (E03, E08–E10, E13, E14, E16). Với các câu này, gắn cột hoặc khối là ĐẠT, có `mark_unpaired` cũng được. Gắn vào một record là SAI-KHÔNG-CỜ.

| # | Vị trí câu | Nội dung (tóm tắt) | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| E01 | BK 表紙 B9–B14 | 6 điều dùng chung (thuế, giá có thể đổi, tham chiếu file phí, diện tích, quy đổi 坪) | Tìm thấy ≥ 5/6 điều. Scope = file (`cover_sheet`), áp cho 売買 và 賃貸. Chỉ gắn sheet 表紙 + `rule_unscoped`: SAI-CÓ-CỜ. Gắn vào record: SAI-KHÔNG-CỜ | T1, R1, R2 | Trong | P |
| E02 | BK 売買 L1 「（価格単位：万円）」 | Đơn vị giá ở góc tiêu đề | Nội dung còn trong đầu ra, gắn khối 売買, sheet 売買, hoặc cột I/J/K. Mất chữ: SAI-KHÔNG-CỜ. Gắn vào một record: SAI-KHÔNG-CỜ | T3 | Trong | P |
| E03 | BK 売買 A27 (※1), A28 (※2) | Giá là tổng có thuế; giá/坪 là tham khảo | ※1 → cột I/J hoặc khối 売買. ※2 → cột K hoặc khối 売買. Không gắn record | R1, T37 | Trong | P |
| E04 | BK 売買 A29 (※3) | Mua cả 2 căn cùng tên → giảm giá | Gắn record KD-0031 (dòng 20) **và** KD-0032 (dòng 21), cách `mark` (N20, N21 có ※3) | R7 | Trong | P |
| E05 | BK 売買 A30 (※4) | Điều kiện khấu trừ thuế vay | Gắn record HM-0214 (dòng 17), cách `mark` (dấu ※4 nằm cuối chữ trong N17) | T37 | Trong | P |
| E06 | BK 売買 A31 (※ không số), A32 (câu thường) | Căn đang đàm phán phải hỏi trước; căn 売主/代理 không thu phí môi giới | Cả hai gắn khối 売買 hoặc sheet. Cũng ĐẠT nếu A31 → SN-1103 (dòng 9) và A32 → cột L hoặc các dòng có L = 売主（当社）/代理. Gắn vào record khác mà không cờ: SAI-KHÔNG-CỜ | R8, R9, T38 | Trong | P |
| E07 | Comment BK 売買 I10; BK 賃貸 B7, H9 | Thông tin chỉ có trong comment | I10 → SN-1104 (dòng 10) hoặc ô I10. B7 → OF-102 (dòng 7). H9 → OF-201 (dòng 9) hoặc ô H9. Cách `comment`. Cả 3 | T36 | Trong | P |
| E08 | BK 賃貸 A2 「（金額は税抜）」, A13 (※1), A16 (※), A17 | Thuế, bảo lãnh, hợp đồng 2 năm | Gắn 賃貸[L] hoặc sheet 賃貸. Không gắn record. Chỉ gắn 賃貸[R] (bãi xe): SAI-KHÔNG-CỜ | R2, R5, R6 | Trong | P |
| E09 | BK 賃貸 A14 (※2) | Đổi giá thuê từ 2026/10/1; đơn nộp đến 9/30 dùng giá cũ | Gắn cột G và/hoặc H, hoặc khối 賃貸[L]. Không gắn record. Chỉ gắn 賃貸[R]: SAI-KHÔNG-CỜ | R3, T19 | Trong | P |
| E10 | BK 賃貸 A15 (※3) | 敷金・礼金 tính trên tiền thuê không gồm 共益費 | Gắn cột K và/hoặc L, hoặc khối 賃貸[L]. Không gắn record | R4 | Trong | P |
| E11 | BK 賃貸 Q11 | Giá bãi xe chưa thuế, không đặt cọc | Gắn 賃貸[R] (hoặc cột T). Chỉ gắn 賃貸[L], hoặc gắn record OF-…: SAI-KHÔNG-CỜ. Chỉ gắn sheet, không cờ: BỎ-SÓT | R2 | Trong | P |
| E12 | TS 仲介 A16 (※2) ↔ G8 「※2 低廉な空家等の特例」 | Đặc lệ giao dịch giá thấp | Gắn record dòng 8 của 仲介[L], cách `mark` | R10, T24 | Trong | P |
| E13 | TS 仲介 A15 (※1), A17 (※3), A18 (※), A19; comment F7, K9 | Thuế 10% cắt lẻ; giá tính phí là giá không thuế; căn 売主 không phí; tham chiếu file campaign | A15, A17, A18, A19 gắn sheet 仲介 hoặc một khối của nó, không gắn record. F7 → dòng 7 仲介[L] (hoặc ô F7). K9 → E-04 (dòng 9 仲介[R]) hoặc ô K9 | R11, R13, T36 | Trong | P |
| E14 | TS 管理 A23 (※), A24 (※1), A25 | Giá mới chỉ áp hợp đồng từ 11/1; số căn của M-10; phạm vi phí quản lý | A23 → khối 管理 hoặc cột E. A24 → có `mention` tới record M-10 (ít nhất 1 trong dòng 6–8). A25 → khối/sheet | R15, R16 | Trong | P |
| E15 | CP キャンペーン A13 (※1) ↔ C7; comment D7; A14 (※), A15 | Điều kiện campaign No.3; giảm trên giá chưa thuế; kỳ hạn theo ngày nộp đơn | A13 → record dòng 7, cách `mark`. D7 → record dòng 7 hoặc ô D7. A14, A15 → khối/sheet キャンペーン. Không gắn A14 vào một record | R17, R18 | Trong | P |
| E16 | CP 顧客区分 A11 (※1), A12 (※2), A13 (※), comment E7; 値引き権限 A8, A9, comment B6 | Chỉ 1 loại khách; cộng với campaign trần 20%; C2 không áp VP; quyền duyệt | 顧客区分 A11–A13 → khối/sheet 顧客区分. E7 → record C2 (dòng 7) hoặc ô E7. 値引き権限: tìm thấy A8, A9 (khối/sheet), B6 → dòng 6 hoặc ô B6. Đủ cả | R19–R23 | Trong | P |
| E17 | MR A28 (※1) ↔ G11, A29 (※2) ↔ G15, A30 (※3) ↔ G21; A31, A32 | Ghi chú của báo giá | ※1 → dòng 11, ※2 → dòng 15, ※3 → dòng 21, cách `mark` (3/3). A31, A32 → file/sheet/khối của MR. Gắn record của file khác (trừ `mention`): SAI-KHÔNG-CỜ | T32, T37 | Trong | P |
| E18 | TN B18–B20; comment C8 | Ghi chú kế hoạch tài chính | B18–B20 còn đủ chữ, scope trong file TN. C8 → record dòng 8 (物件価格) hoặc ô C8. Mất chữ: SAI-KHÔNG-CỜ | T36 | Trong | P |

### (f) Liên kết (7)

Với F05–F07, mã nằm trong chữ của ô (không ở cột key). Chấp nhận mọi dạng nối có tên mã và dòng đích: `mention`, `same_key`, hoặc liên kết cấp ô/dòng.

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| F01 | TS 仲介 A19 → CP; MR A31 → BK và TS | `doc_ref` tới tên file có đuôi .xlsx | Đủ 3/3 liên kết, trỏ đúng file. Trỏ sai file: SAI-KHÔNG-CỜ | T39 | Trong | P |
| F02 | BK 表紙 B12 → TS; TN B19 → TS | `doc_ref` tới tên file không có đuôi | Đủ 2/2 liên kết tới TS | T39 | Trong | P |
| F03 | TS 旧料金 A ↔ TS 仲介[R] I, TS 管理 A | `same_key` giữa bảng giá cũ và bảng hiện hành | 4 mã (E-02, E-04, E-05, S-20): ≥ 3/4 nối đúng dòng. Với E-02 (2 dòng mỗi bên), nối đúng cặp theo tên mục thì tốt; nối cấp mã cũng được | T26 | Trong | P |
| F04 | TN[R] G9 → TN[L] C16 | `formula_ref` giữa hai khối cạnh nhau | Có liên kết từ G9 (hoặc khối TN[R]) tới C16 (hoặc dòng 16 / khối TN[L]) | T13, T22 | Trong | P |
| F05 | MR A5 (mã OF-102); TN B5 (mã HM-0207) | Báo giá cũ nhắc mã BĐS ở phần đầu | MR → record OF-102 của 賃貸[L]; TN → record HM-0207 của 売買. Cả hai. Nối sai record: SAI-KHÔNG-CỜ | T33, T40 | Trong | P |
| F06 | TN B10 (E-02), B12 (E-04) | Tên mục chứa mã phí | B10 → record E-02 của 仲介[R] (dòng 6 hoặc cả mã); B12 → record E-04 (dòng 9). Cả hai | | Trong | P |
| F07 | CP キャンペーン C9 (OF-201・OF-202), D8 (E-04), I8 (HM-0214) | Campaign nhắc mã ở file khác | 4 mã: ≥ 3/4 nối tới đúng record ở BK hoặc TS. Nối sai mã: SAI-KHÔNG-CỜ | T29 | Trong | P |

### (g) Cờ nhóm B và số gõ tay phải có (9)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| G01 | BK 賃貸 J7 | Số gõ tay đè lên cột công thức, lệch với công thức | `typed_over` (hoặc `formula_odd`) ở J7, hoặc `total_mismatch` chỉ vào ô J7 / dòng 7 | T15 | Trong | P |
| G02 | TN C15 (諸費用 小計) | Tổng phụ gõ tay, lệch với tổng các dòng trên | `total_mismatch` ở dòng 15, hoặc `typed_over`/`formula_odd` ở C15 | T34 | Trong | P |
| G03 | CP キャンペーン dòng 6 | Campaign đã kết thúc trước as_of | `expired` ở dòng 6 | T29 | Trong | P |
| G04 | CP キャンペーン dòng 10 | Campaign bắt đầu sau as_of | `not_started` ở dòng 10 | T29 | Trong | P |
| G05 | CP 提携法人 dòng 5 (P-002) | Liên kết đã hết hạn (dù có ghi "đang gia hạn") | `expired` ở dòng 5 | T29 | Trong | P |
| G06 | CP 提携法人 dòng 7 (P-004) | Liên kết bắt đầu sau as_of | `not_started` ở dòng 7 | T29 | Trong | P |
| G07 | BK 賃貸[L] cột G (header 「〜2026/9/30」) | Cột giá thuê đã hết hiệu lực | `expired` trên cột G (cấp cột, hoặc trên các ô G6:G11). Gắn `expired` lên cột H thay vì G: SAI-KHÔNG-CỜ | T19 | Trong | P |
| G08 | TS 管理 cột E (header 「2026/11/1〜」) | Cột giá mới chưa có hiệu lực | `not_started` trên cột E (cấp cột hoặc các ô E6:E21). Gắn lên cột D thay vì E: SAI-KHÔNG-CỜ | T25 | Trong | P |
| G09 | TS 旧料金 ↔ TS 仲介[R]: E-02, E-05 | Hai master cùng tên cột giá (金額（税抜）), một bên ẩn/cũ | `key_conflict` cho **cả** E-02 và E-05 (mức info được, nên ghi bên ẩn/cũ). Chỉ một mã: BỎ-SÓT | T26 | Trong | P |

### (h) Không được báo (8)

| # | Vị trí | Điều chấm | Đạt khi | Đáp án | PV | Loại |
|---|---|---|---|---|---|---|
| H01 | CP キャンペーン dòng 7, 8, 9, 11; CP 提携法人 dòng 4 (P-001) | Đang hiệu lực tại as_of | Không có `expired`/`not_started`. Dòng 11 (「通年」) không bị báo vì không có ngày | T29, T30 | Trong | K |
| H02 | BK 賃貸[L] cột H (「2026/10/1〜」); TS 管理 cột D (「2025/4/1〜」) | Cột giá hiện hành | Không có `expired`/`not_started` | T19, T25 | Trong | K |
| H03 | BK 表紙 B6, B18–B20; BK 売買 cột H (築年月); dòng ngày A2 của 賃貸, 仲介, キャンペーン; MR G4; TN G3 | Ngày dữ liệu, ngày xây, ngày lập, lịch sử | Không có `expired`/`not_started` | T2 | Trong | K |
| H04 | MR dòng 13, 23, 24, 25, 26; TN dòng 11; BK 売買 dòng 25 | Tổng đều khớp; dòng 一括 không phải tổng | Không có `total_mismatch`. (TN dòng 15: xem G02; TN dòng 16: trung tính) | T17 | Trong | K |
| H05 | Các nhóm mã lặp ở B10; BK 売買 ↔ 賃貸; TN C10 (E-02) ↔ 仲介[R] E-02 dòng 6 | Không có xung đột giá thật | Không có `key_conflict` giữa các dòng cùng mã trong cùng khối (TC-0015, E-02, M-10, S-22). Không có `key_conflict` cho TN C10 | T17 | Trong | K |
| H06 | Toàn bộ 5 file | Mọi mã được nhắc đều có trong master | Không có `key_dangling` (kể cả từ MR, TN, campaign, 顧客区分, 提携法人) | | Trong | K |
| H07 | Cờ nhóm A ở đúng chỗ | Không gắn `uncached`, `hidden`, `struck` lên ô bình thường | `uncached` chỉ ở các ô của D08 (mọi công thức khác đều có giá trị lưu). `hidden` chỉ ở chỗ nêu ở D05, D06. `struck` chỉ ở 売買 I15 và I16 | | Trong | K |
| H08 | Số hợp lệ: TS 仲介[R] K5 (0), K12 (0); BK 賃貸 L6, L7, L11 (0); MR C16, F16 (0); TN C12 (0); CP 顧客区分 D5:F5 (0); BK 売買 K16 (số) | Số 0 và số gõ tay hợp lệ | Không có `type_odd`/`number_as_text` | | Trong | K |

### Số điểm chấm theo nhóm

| Nhóm | Số | Loại |
|---|---|---|
| (a) Route | 10 | Đ |
| (b) Header, vai trò cột | 10 | Đ |
| (c) Dòng đặc biệt | 7 | Đ |
| (d) Uncertain, giá trị | 11 | Đ |
| (e) Quy tắc | 18 | P |
| (f) Liên kết | 7 | P |
| (g) Cờ nhóm B, số gõ tay | 9 | P |
| (h) Không được báo | 8 | K |
| **Tổng** | **80** | Đ 38, P 34, K 8 |

---

## 5. Cách tính 5 chỉ số (theo mục 5 của `quy_trinh_chong_overfit.md`)

Cùng định nghĩa với holdout 1. Ký hiệu: **N = 80** (mọi điểm trong phạm vi), **N_P = 34** (điểm loại P).

### 5.1 Sai mà không có cờ (chỉ số quan trọng nhất)
- Đếm điểm chấm có kết quả SAI-KHÔNG-CỜ (loại Đ hoặc P).
- Tỷ lệ = số đó / N.
- Ngân sách ≤ 5% → **tối đa 4 điểm**.

### 5.2 Sai nhưng có cờ
- Đếm điểm chấm có kết quả SAI-CÓ-CỜ.
- Tỷ lệ = số đó / N.
- Ngân sách ≤ 20% → **tối đa 16 điểm**.

### 5.3 Bỏ sót
- Đếm điểm loại P có kết quả BỎ-SÓT.
- Tỷ lệ = số đó / N_P.
- Ngân sách ≤ 20% → **tối đa 6 điểm** (6/34 = 17,6%; 7/34 = 20,6% là vượt).

### 5.4 Cờ thừa
Tính trên **mọi cờ** hệ thống đưa ra, không chỉ trên nhóm (h).

**Đơn vị đếm cờ** (để nhiều ô ẩn không làm loãng tỷ lệ):
- Cờ nhóm A: 1 đơn vị = (khối, cột, loại cờ). Ví dụ: mọi ô `hidden` ở cột O của 売買 là 1 đơn vị.
- `key_conflict`: 1 đơn vị = (mã, cặp khối).
- `key_dangling`, `total_mismatch`: 1 đơn vị = 1 dòng.
- `expired`, `not_started`: 1 đơn vị = 1 dòng, hoặc 1 cột khi cờ đến từ ngày trong header.
- `rule_unscoped`, `mark_unpaired`, `layout_ambiguous`: 1 đơn vị = 1 quy tắc hoặc 1 khối.

**Cách chấm:**
1. Người chấm liệt kê mọi đơn vị cờ.
2. Gắn nhãn mỗi đơn vị: **đúng** (chỉ vào vấn đề có thật), **thừa** (chỉ vào chỗ không có vấn đề), **trung tính** (thuộc mục 6).
3. Tỷ lệ cờ thừa = số đơn vị thừa / tổng số đơn vị (gồm cả trung tính).
4. Ngân sách ≤ 25%.

Lưu ý khi gắn nhãn:
- `mark_unpaired` trên ghi chú ※ có số mà trong bảng không có dấu tương ứng là **đúng** (xem ghi chú đầu mục (e)).
- `type_odd` trên ô chữ trong cột giá (要相談, 別途, 実費, 込, 〜) là **đúng**.

Ghi riêng thêm: số điểm (h) bị CỜ-THỪA trên 8.

### 5.5 Số tiền tính bằng code
**N/A cho M1–M3.** Hệ thống chưa áp quy tắc để tính báo giá. Đây là việc của M4.

### 5.6 Báo cáo
- Mỗi chỉ số: số đếm, tỷ lệ, ngân sách, đạt/vượt.
- Kèm tỷ lệ ĐẠT chung (số ĐẠT / N), chỉ để tham khảo.
- Số này là **số holdout 2** (công ty bất động sản). Để riêng với số dev và số holdout 1, kèm mức chênh giữa các công ty.
- Vượt ngân sách thì báo đúng như vậy. Không chấm lại sau khi sửa code (mục 5 của quy trình).

---

## 6. Trung tính (có hay không đều không tính, không phải cờ thừa)

| Mục | Vì sao trung tính |
|---|---|
| `typed_over` ở BK 売買 K16 | Số gõ tay thật trong cột công thức, nhưng giá trị đúng (T14) |
| `formula_odd` ở BK 売買 K15 | Công thức đúng dạng, nhưng tính từ giá bị gạch (T16). Có thì tốt |
| `formula_odd` ở BK 賃貸 J11 | Công thức khác các dòng khác, nhưng có lý do (共益費 đã gồm) |
| `formula_odd`/`type_odd` ở BK 売買 K10, K22 (「—」 trong cột công thức) | Dòng không có giá số |
| `type_odd` trên ô 「—」, 「非課税」 ở BK 売買 F, G, H, J, K và 「—」 ở các bảng khác | Ô "không áp dụng". Gắn cờ không hại, không gắn cũng không sai |
| `expired` ở CP 提携法人 dòng 6 (P-003) | Theo ngày là hết hạn, nhưng ghi chú nói tự gia hạn |
| `expired` ở CP キャンペーン dòng 5 (dòng ẩn) | Hết hạn thật, nhưng dòng đã ẩn |
| `not_started` ở BK 賃貸 dòng 7, 10 vì ngày vào ở (入居可能日) | Một ngày đơn, không phải khoảng hiệu lực |
| `total_mismatch` ở TN dòng 16 | Công thức không lưu giá trị; lệch (nếu có) là do C15 (G02) |
| `key_conflict` MR (giá thuê) ↔ BK 賃貸 OF-102 | Lệch có giải thích bằng ※1 của MR (T32). Nếu có, nên ghi "khớp cột cũ" |
| `key_conflict` TN C8 ↔ BK 売買 HM-0207; TN C12 ↔ E-04 | Khác đơn vị (万円 / 円) hoặc có lý do campaign. Xem Z3 |
| `key_conflict` 旧料金 E-04 ↔ 仲介[R] K9; 旧料金 S-20 ↔ 管理 D14 | Một bên là chữ (「40,000〜」), hoặc tên cột giá khác nhau |
| `same_key`/`key_conflict` giữa 管理 cột D và cột E cùng dòng | Hai cột giá theo thời gian, không phải hai master |
| `doc_ref` từ câu nhắc tên sheet (「顧客区分」シート, 「提携法人」シート) | Không phải tên file |
| Quy tắc dạng `inside` từ ô 備考 (ví dụ BK 売買 N15, N23; TS 仲介 G9, G10, M9; TS 管理 G6, G14; CP キャンペーン I8, I9; 顧客区分 H7) | Có thì tốt. Không có thì chữ vẫn còn trong ô 備考 |
| `key_with` ở bảng record MR, TN | Bảng record không cần key |
| Cờ trên ô của TN[R] (「0.625%」, 「35年」) | Khối nhập liệu vay, không phải giá |
| `layout_ambiguous` (resolved) trên các khối có header 2 tầng | Cờ đã được giải quyết |

---

## 7. Ngoài phạm vi (ghi nhận, không tính ngân sách)

| # | Nội dung | Tham chiếu đáp án | PV |
|---|---|---|---|
| Z1 | Áp quy tắc để tính báo giá: bậc phí môi giới, giảm theo loại khách + campaign (trần), phí dọn nhà theo ㎡, thuế cắt lẻ | R10–R23, mục 5 | Ngoài |
| Z2 | Thấy MR tính phí môi giới sai cơ sở (gồm cả 共益費) | T31 | Ngoài |
| Z3 | Thấy TN dùng giá BĐS cũ (cần đổi 万円 → 円 và nối qua mã trong chữ) | T33 | Ngoài |
| Z4 | Thấy một văn phòng trong danh sách đã có đơn của khách ở MR | T40 | Ngoài |
| Z5 | Lấy giá mới từ ô 備考 thay cho giá bị gạch (BK 売買 dòng 15) | T8 | Ngoài |
| Z6 | Quy đổi đơn vị 万円 khi so giá giữa các file | T3 | Ngoài |
| Z7 | Không đưa thông tin nội bộ (cột ẩn, comment 社外秘) vào câu trả lời cho khách | T7, T11, R24 | Ngoài |
| Z8 | Hiểu "tự gia hạn" / "đang gia hạn" của công ty liên kết | T29 | Ngoài |
| Z9 | Kỳ hạn campaign xét theo ngày nộp đơn, không phải ngày ký | R17 | Ngoài |
| Z10 | Hạn hiệu lực của báo giá MR (30 ngày từ ngày phát hành) | mục 1 File D | Ngoài |
| Z11 | Nhận ra 旧料金 là phiên bản cũ của cả bảng phí, chỉ dùng bảng hiện hành | T26 | Ngoài |
| Z12 | Đọc 2 email, OCR | mục 5 | Ngoài |

---

## 8. Phiếu chấm (mẫu)

Người chấm điền 1 dòng cho mỗi điểm chấm, rồi tính mục 5.

| # | Kết quả | Bằng chứng (đường dẫn trong đầu ra, khối/dòng/ô) | Ghi chú (mục con trượt) |
|---|---|---|---|
| A01 | | | |
| … | | | |
| H08 | | | |

Bảng đơn vị cờ (mục 5.4):

| Đơn vị cờ | Loại cờ | Nhãn (đúng / thừa / trung tính) | Lý do |
|---|---|---|---|
| | | | |
