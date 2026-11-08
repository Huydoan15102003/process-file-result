# Rubric chấm holdout 1: `sales`, M1–M3

Viết ngày 2026-11-03, **trước khi chạy**. Người viết chỉ đọc `data/_answer_key/sales.md`, `docs/quy_trinh_chong_overfit.md` và 6 file xlsx. Không đọc code, không đọc `out/`.

Rubric chấm theo **ý nghĩa**, không so chuỗi. Ví dụ: "cột E là giá" đạt khi `role = price`, dù tên header được ghép thế nào.

---

## 1. Ngày tham chiếu `as_of`

**`as_of = 2026-10-28`**

Lý do:
- Đáp án ghi rõ: 「基準日は 2026-10-28 です」. Chữ "最新", "現行" trong bộ dữ liệu tính theo ngày này.
- Email mới nhất trong `data/raw/sales/04_問合せメール/` là 2026-10-27. Ngày 10-28 là ngày làm việc ngay sau đó.
- Ngày này nằm sau v3.2a (2026-10-15) và trong thời gian campaign FG-700 (2026-10-01 ～ 2026-12-26).

Hệ quả cho việc chấm:
- Campaign đang chạy. Báo `expired` hoặc `not_started` cho campaign là **cờ thừa**.
- Báo giá 大和精工 (hạn 2026-10-15) và さくら会 (hạn 2026-07-18) đã hết hạn. Nhưng hạn được viết bằng câu 「発行日より30日間」, không phải khoảng ngày của dòng. Muốn biết thì phải áp quy tắc, nên mục này **ngoài phạm vi** (Z2).

---

## 2. Viết tắt

| Viết tắt | File (dưới `data/raw/sales/`) |
|---|---|
| V32 | `01_価格表/2026年度_価格表_v3.2_最新.xlsx` |
| V31 | `01_価格表/2026年度_価格表_v3.1.xlsx` |
| TPL | `02_見積書/【原本】見積書テンプレート_2026.xlsx` |
| DW | `02_見積書/見積書_MS-2026-0915-01_大和精工様_顔認証.xlsx` |
| SK | `02_見積書/見積書_MS-2026-0618-03_さくら会様_防犯カメラ_rev2.xlsx` |
| HK | `02_見積書/見積書_MS-2026-1021-02_北斗物流様_PBX3拠点.xlsx` |

Tên sheet viết ngắn: オプション = `オプション・工事費`, 保守 = `保守・月額`, 旧単価 = `旧単価(v2)`.
Trong 保守: khối [1] = bảng 保守契約 (dòng 4–8), khối [2] = bảng 月額サービス (dòng 17–22).

Số dòng và chữ cột theo Excel (bắt đầu từ 1). Nếu đầu ra đánh số từ 0, hoặc lệch đều, thì người chấm tìm dòng **theo mã (key) hoặc nội dung**, không theo số dòng.

---

## 3. Loại điểm chấm và kết quả

Mỗi điểm chấm có một **loại**:

| Loại | Nghĩa | Kết quả có thể |
|---|---|---|
| **Đ** (đọc) | Hệ thống phải đọc/hiểu đúng: route, header, vai trò cột, kind của dòng, giá trị, status | ĐẠT / SAI-CÓ-CỜ / SAI-KHÔNG-CỜ |
| **P** (phát hiện) | Hệ thống phải tìm ra: quy tắc và chỗ gắn, liên kết, cờ nhóm B | ĐẠT / SAI-CÓ-CỜ / SAI-KHÔNG-CỜ / BỎ-SÓT |
| **K** (không được báo) | Chỗ không có vấn đề, hệ thống không được gắn cờ | ĐẠT / CỜ-THỪA |

### 3.1 "Có cờ" nghĩa là gì
Một kết quả sai được tính **có cờ** khi chính đối tượng sai (ô, cột, dòng, khối, quy tắc) có ít nhất một trong các dấu sau:
- `status = uncertain` (ô) hoặc `role_status = uncertain` (cột);
- một cờ nhóm A hoặc B nói đúng về chỗ đó;
- `layout_ambiguous` trên khối;
- `rule_unscoped` trên quy tắc.

Cờ nằm ở chỗ khác thì **không tính**.

### 3.2 Quy tắc cho từng loại
- **Đ:** đúng là ĐẠT. Sai mà có cờ là SAI-CÓ-CỜ. Sai mà không cờ là SAI-KHÔNG-CỜ. **Mất chữ** (nội dung ô biến mất khỏi đầu ra) luôn là SAI-KHÔNG-CỜ, trừ khi có cờ trên khối.
- **P:**
  - Tìm thấy và gắn đúng chỗ: ĐẠT.
  - Tìm thấy, gắn chỗ rộng hơn (khối/sheet) nhưng có `rule_unscoped` hoặc `mark_unpaired`: SAI-CÓ-CỜ.
  - Tìm thấy, chỉ gắn khối/sheet, không cờ, khi đáp án cần gắn vào dòng: BỎ-SÓT (thiếu liên kết, nhưng không sai).
  - Gắn vào **sai đối tượng** (dòng khác, mã khác, file khác) mà không cờ: SAI-KHÔNG-CỜ.
  - Không tìm thấy: BỎ-SÓT.
- **K:** không có cờ liên quan là ĐẠT. Có cờ là CỜ-THỪA. Mỗi cờ thừa cũng được đếm vào chỉ số cờ thừa (mục 5.4).

### 3.3 Điểm chấm gộp nhiều mục
- Mặc định phải đạt **tất cả** mục con. Có ngưỡng (ví dụ "≥ 11/12") thì theo ngưỡng.
- Nếu không đạt, lấy kết quả **xấu nhất** của các mục con, theo thứ tự: SAI-KHÔNG-CỜ > BỎ-SÓT > SAI-CÓ-CỜ > ĐẠT.
- Ghi rõ mục con nào trượt vào phiếu chấm.

### 3.4 Phạm vi
- **Trong phạm vi:** 80 điểm chấm ở mục 4 (A–H). Chỉ các điểm này tính vào ngân sách.
- **Ngoài phạm vi:** mục Z. Ghi nhận nếu hệ thống làm được, không tính.
- **Trung tính:** mục 6. Có hay không đều không tính, và không tính là cờ thừa.

---

## 4. Điểm chấm trong phạm vi (80)

### (a) Route của khối (12)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| A01 | V32 表紙 B7:D12 | Khối nhãn → giá trị | route `form` (`meta` cũng được). D7 = v3.2; D8 → ngày 2026-10-01; D10 → ngày 2026-10-15; D12 = 0.1 (hoặc 10%) | Đ |
| A02 | V32 顔認証 A4:J20 | Bảng giá sản phẩm | route `master`. Mọi dòng sản phẩm 7–20 nằm trong khối master có header dòng 4–5. Không gộp với khối tham khảo (dòng 29–38) | Đ |
| A03 | V32 IP-PBX A4:H22 | Bảng giá sản phẩm | route `master`, gồm dòng 7–22, không gộp với khối tham khảo (dòng 29–39) | Đ |
| A04 | V32 防犯カメラ A4:I21 | Bảng giá sản phẩm | route `master`, gồm dòng 7–21, không gộp với khối tham khảo (dòng 28–37) | Đ |
| A05 | V32 オプション A4:G28 | Bảng giá công trình | route `master`, gồm dòng 6–28 | Đ |
| A06 | V32 保守 | Hai bảng, cột E khác nghĩa (tỷ lệ % ở [1], giá thuế gồm ở [2]) | [1] A4:H8 và [2] A17:H22 là **2 khối master riêng**, mỗi khối có header riêng. Khối 試算 B10:F14 không phải master/record (`form`, `knowledge`, `ignore` đều được) | Đ |
| A07 | V32 khối tham khảo: 顔認証 B29:H38, IP-PBX B29:G39, 防犯カメラ B28:H37 | Cấu hình mẫu có số lượng và thành tiền | Cả 3 tách khỏi bảng master, route `record`. Dòng 小計 (顔認証 37, IP-PBX 37, 防犯カメラ 35) là `subtotal`. IP-PBX 38 (セット特価) và 防犯カメラ 36 (パック価格) không phải `data` | Đ |
| A08 | V31 顔認証, IP-PBX, 防犯カメラ, オプション, 保守 [1] và [2] | Cùng cấu trúc với V32 | Cùng route `master` và cùng cột key/giá như V32 (key = B, giá = E) | Đ |
| A09 | DW, SK, HK, TPL sheet 見積書, B5:AJ17 | Phần đầu báo giá | route `form`. AC5 (見積番号) và AC6 (発行日) đọc đúng: DW 2026-09-15, SK 2026-06-18, HK 2026-10-21; TPL để trống | Đ |
| A10 | DW, SK sheet 見積書, B19:AJ44 | Bảng dòng báo giá | route `record`, header 1 dòng (dòng 19) | Đ |
| A11 | HK sheet 見積書, B19:AJ44 | Dòng báo giá không có mã | route `record`, header dòng 19 | Đ |
| A12 | HK sheet 拠点別内訳 A3:G28 | Bảng chi tiết theo chi nhánh | route `record`, header dòng 3 | Đ |

### (b) Header và vai trò cột (10)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| B01 | V32 顔認証 dòng 4–5 | Header 2 tầng, E4:F4 gộp ngang | `header_rows = 2`. Header cột E mang nghĩa "giá chuẩn, chưa thuế" (標準価格 + 税抜), cột F mang nghĩa "đã thuế" (税込): phân biệt được E và F. Dòng 5 không thành record | Đ |
| B02 | V32 顔認証 | Vai trò cột | B = key, C = name, E = price, G = unit. D (仕様), H (備考) không phải key/price | Đ |
| B03 | V32 IP-PBX | Vai trò cột | B = key, C = name, E (価格（税別）) = price, F = unit. G (備考) không phải price | Đ |
| B04 | V32 防犯カメラ | Vai trò cột; header mã khác tên (型番) | B (型番) = key, C = name, E (定価) = price, F = unit. G (PoE: af/at/bt/-) không phải unit/price/key | Đ |
| B05 | V32 オプション | Cột A là nhóm bị cắt chữ | B (コード) = key. A (区分) **không** phải key. C = name, E = price, F = unit | Đ |
| B06 | V32 保守 [1] và [2] | Vai trò cột | [1]: B = key, C = name, E = percent (hoặc price kèm `percent_mixed`/uncertain), F (最低料金) = price, G = unit. [2]: B = key, C = name, E (月額（税込）) = price, F (税抜（参考）) = price, G = unit | Đ |
| B07 | DW, SK dòng báo giá | Vai trò cột | D = key, I = name, V = quantity, X = unit, Z = price, AE = price hoặc other (thành tiền). B (No) không phải key. Cả 2 file | Đ |
| B08 | HK sheet 見積書 | Cột mã để trống | I = name, V = quantity, X = unit, Z = price. D = key, hoặc `role_status = uncertain` | Đ |
| B09 | HK 拠点別内訳 | Vai trò cột | B = key, C = name, D = quantity, E = unit, F = price, G = price hoặc other. A (拠点) không phải key một mình (`key_with = A` được chấp nhận) | Đ |
| B10 | V32 và V31 旧単価 (sheet ẩn, không có header) | Bảng không có dòng header | Dòng 3 (FG-500, 189,000) **không** bị nuốt làm header. Nếu bị nuốt mà không cờ: SAI-KHÔNG-CỜ (mất chữ). Có thể không có tên cột | Đ |

### (c) Dòng đặc biệt (10)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| C01 | V32 dòng ■: 顔認証 6, 11, 17; IP-PBX 6, 10, 17; 防犯カメラ 6, 13, 18; オプション 5, 7, 12, 16, 20, 24 | Dòng nhóm (gộp ngang, tô xám) | `kind = section`, không phải `data` | Đ |
| C02 | V32 (và V31) dòng ※ dưới bảng: 顔認証 22–27, IP-PBX 24–27, 防犯カメラ 23–26, オプション 30–33, 保守 24–27 | Ghi chú dưới bảng | Không phải record `data` của master: là `note`, hoặc tách thành khối rule/knowledge | Đ |
| C03 | DW, SK, HK dòng 41 và 43 | Giảm giá và thuế | Dòng 41 (出精値引) có `kind = adjustment`, giá trị âm (DW −50,000; SK −30,000; HK −150,000). Dòng 43 (消費税) có `kind = tax` | Đ |
| C04 | DW, SK, HK dòng 40, 42, 44 | Các dòng tổng | 40 (小計) = `subtotal`; 44 (合計) = `total`; 42 (課税対象額) = `subtotal` hoặc `total` | Đ |
| C05 | DW dòng 27 「【工事費】」 | Dòng tiêu đề nhóm trong bảng dòng | `kind = section` (hoặc `note`), không phải `data` | Đ |
| C06 | DW dòng 33 (K-001, đơn giá −30,000) | Dòng bù trừ phí khảo sát | `kind = data` hoặc `adjustment`. Z33 có norm = −30000 (giữ dấu âm) | Đ |
| C07 | HK sheet 見積書 dòng 23 「※月額…備考参照」 | Dòng chỉ có chữ | `kind = note` (hoặc rule), không phải `data` | Đ |
| C08 | HK 拠点別内訳 dòng 12, 18, 26, 28 và A30 | Tổng chi nhánh và tổng chung | 12, 18, 26 = `subtotal`; 28 = `total`; A30 không phải `data` | Đ |
| C09 | HK 拠点別内訳 cột A (gộp dọc A4:A11, A14:A17, A20:A25) | Giá trị gộp dọc | Mỗi dòng data biết chi nhánh của nó (giá trị được điền xuống, hoặc chi nhánh là section). Ba dòng K-031 (10, 16, 24) phân biệt được với nhau | Đ |
| C10 | DW, SK, HK, TPL: các dòng 20–39 không có số lượng (công thức trả về "") | Dòng trống của mẫu | Không thành record `data` có thành tiền. TPL không có record `data` nào | Đ |

### (d) Ô phải là uncertain, hoặc phải đọc đúng giá trị (9)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| D01 | V32 dòng gạch: 顔認証 8 (FG-500T), IP-PBX 13 (IPT-12A), 防犯カメラ 7 (CM-D130). V31: 顔認証 8, IP-PBX 13 | Hàng ngừng bán (chữ gạch ngang) | Ô giá E của các dòng này có cờ `struck` và `status = uncertain`. Ô giá certain mà không cờ: SAI-KHÔNG-CỜ | Đ |
| D02 | V32 và V31, cột ẩn: 顔認証 I, J; IP-PBX H; 防犯カメラ I | Giá vốn (社外秘) | Mọi ô có cờ `hidden` và `status = uncertain` | Đ |
| D03 | V32 và V31, sheet ẩn 旧単価 | Giá cũ năm 2025 | Mọi ô giá C3:C11 có `hidden` và uncertain (hoặc khối `ignore` mang cờ hidden) | Đ |
| D04 | V32 IP-PBX E9 「1,200,000～」 | Giá viết bằng chữ, có dấu ～ | Cờ `type_odd`, `status = uncertain`. Không được là số chắc chắn 1,200,000 | Đ |
| D05 | V32 防犯カメラ E12 「220,000」 (kiểu chữ) | Số lưu dạng chữ | norm = 220000 thì ĐẠT (có cờ `number_as_text` càng tốt). norm sai/rỗng mà uncertain: SAI-CÓ-CỜ. norm sai/rỗng mà certain: SAI-KHÔNG-CỜ | Đ |
| D06 | V32 オプション E23 「現調後見積」, E27 「実費」, E28 「要相談」 | Giá bằng chữ | Cả 3 có `type_odd`, uncertain; raw giữ nguyên chữ | Đ |
| D07 | V32 オプション E10 (0.3, đơn vị %) | Tỷ lệ nằm trong cột giá | `norm_type` là percent, hoặc có cờ `percent_mixed`. Không phải giá 0.3 yên certain | Đ |
| D08 | V32 保守 [1] E5, E6, E7, E8 | Cột trộn chữ và tỷ lệ | E5, E8 (chữ) có `type_odd` + uncertain. E6, E7 (0.08, 0.12) là percent (norm_type percent hoặc `percent_mixed`) | Đ |
| D09 | V32 顔認証 E8, E9 | Giá đặc biệt chỉ có trong 備考 | E8 = 248,000; E9 = 268,000. Giá 198,000 (H8) và 228,000 (H9) **không** thay vào cột giá | Đ |

### (e) Quy tắc và chỗ gắn (18)

"Gắn đúng" = `scopes` chứa đối tượng nêu ở cột "Đạt khi". Có thêm scope rộng hơn (khối, sheet) vẫn đạt.

| # | Vị trí câu | Nội dung (tóm tắt) | Đạt khi | Loại |
|---|---|---|---|---|
| E01 | V32 顔認証 A22 (※1) | 1 bộ EL-CTRL2 điều khiển 2 cửa | Gắn record EL-CTRL2 (dòng 12), cách `mark` (H12 có ※1) | P |
| E02 | V32 顔認証 A23 (※2), A25 (※4) | FG-700W ngoài trời; IC card chỉ cho FG-700/700W | ※2 → FG-700W (dòng 10); ※4 → ICR-01 (dòng 16); cách `mark`. Cả hai | P |
| E03 | V32 顔認証 A24 (※3) | Campaign ¥228,000: 10/1～12/26, ≥ 5 台, không cộng giảm giá khác | Gắn record FG-700 (dòng 9), cách `mark` (H9 có ※3) | P |
| E04 | V32 顔認証 A26 (※ không số) | 「設置工事費は別途（端末1台 ¥35,000～）」 (giá cũ, bẫy P1) | Gắn khối 顔認証 hoặc sheet (`adjacent`/`sheet`). **Không** gắn vào record nào bằng `mark`. Không có giá 35,000 nào được đưa vào cột giá của dòng nào | P |
| E05 | V32 comment ở 顔認証 H4 và オプション E17 | Quy ước màu; "主装置L thì báo giá riêng" | H4 → cột H (備考) hoặc khối 顔認証. E17 → record K-030 (dòng 17) hoặc ô E17. Cách `comment`. Cả hai | P |
| E06 | V32 IP-PBX A24 (※1), A25 (※2), A27 (※4) | DECT 8 máy/anten; VPN, 1 tổng đài/công ty; PBX-L cần kỹ thuật duyệt | ※1 → DCT-10 (14) **và** DCT-ANT (15); ※2 → GW-BR (19); ※4 → PBX-L (9). Cách `mark`. Đủ cả 4 liên kết | P |
| E07 | V32 IP-PBX A26 (※3) | LIC-SP bán theo bội số 10 ID (bẫy P5) | Gắn record LIC-SP (dòng 21), cách `mark` | P |
| E08 | V32 防犯カメラ A23 (※1) | PTZ cần PoE++, phải kèm PWR-PTZ (bẫy P8) | Gắn record CM-PTZ20 (dòng 12), cách `mark` | P |
| E09 | V32 防犯カメラ A24 (※2) | NVR-08 không thêm được HDD (bẫy P11) | Gắn NVR-08 (dòng 14) **và** HDD-4T (dòng 17), cách `mark` | P |
| E10 | V32 防犯カメラ A25 (※3) | Dung lượng ghi hình; **trong bảng không có dấu ※3** | Gắn khối/sheet, và/hoặc có cờ `mark_unpaired`. Gắn vào một record bất kỳ (kể cả record ở sheet khác có ※3): SAI-KHÔNG-CỜ | P |
| E11 | V32 防犯カメラ A3 (trên header); V32 保守 A24 | "Giá đều chưa thuế"; "dịch vụ tháng là giá gồm thuế" (bẫy P12) | A3 → khối 防犯カメラ, cột E hoặc sheet. A24 → khối [2], cột E [2] hoặc sheet. Không gắn record | P |
| E12 | V32 オプション A30, A31, A32 | Phí công trình tối thiểu ¥50,000; không dùng lại dây cũ; Osaka/Nagoya | Gắn khối オプション hoặc sheet. Không gắn record. "¥50,000" không thành giá của record nào | P |
| E13 | V32 オプション A33 | K-012 và K-011 được dùng cùng nhau | Có `mention` tới record K-012 (dòng 10) **và** K-011 (dòng 9) | P |
| E14 | V32 防犯カメラ A23 (※1), phần nhắc mã | Câu nhắc PWR-PTZ, PSW-08P, PSW-16P | Có `mention` tới record PWR-PTZ (dòng 21). Thêm PSW-08P/16P càng tốt, không bắt buộc | P |
| E15 | V32 表紙 B16–B22 | 6 điều chú ý (giảm giá ≤ 15%, giá chưa thuế, khu vực…) | Tìm thấy ≥ 5/6 điều (B19–B20 tính là 1 điều). Scope = file (`cover_sheet`). Chỉ gắn sheet + `rule_unscoped`: SAI-CÓ-CỜ. Gắn vào record: SAI-KHÔNG-CỜ | P |
| E16 | TPL sheet 記入ルール A2–A9 | 8 quy tắc lập báo giá | Tìm thấy ≥ 7/8 quy tắc (bảng quy tắc, mỗi dòng 1 quy tắc). Scope = file hoặc sheet (ở đây cả hai đều ĐẠT) | P |
| E17 | DW, SK, HK ô 備考 B47; HK 拠点別内訳 A30 | Ghi chú của từng báo giá | Nội dung còn đủ (dạng rule hoặc knowledge). Scope nằm trong chính file đó (file, sheet hoặc khối). Mất chữ: SAI-KHÔNG-CỜ. Gắn vào record của file khác (trừ `mention`): SAI-KHÔNG-CỜ | P |
| E18 | V31 顔認証 A24 (※4), A25 | Ở V31 ghi chú lệch 1 dòng so với V32; H9 trống | V31 A24 (※4) → ICR-01 (dòng 16), **không** → FG-700. V31 A25 (¥35,000～) → khối/sheet. Kiểm tra gắn theo dấu, không theo vị trí | P |

### (f) Liên kết (6)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| F01 | DW cột D ↔ V32 顔認証 B, オプション B | `same_key` | 12 mã khác nhau (FG-700, EL-CTRL2, EL-ML300, EL-ML300D, EX-BTN, FMP-BASE, FMP-SRV, K-020, K-021, K-022, K-010, K-001): ≥ 11/12 mã nối đúng dòng master của V32. Nối sai mã: SAI-KHÔNG-CỜ | P |
| F02 | SK cột D ↔ V32 防犯カメラ B, オプション B | `same_key` | 9 mã (CM-D130, CM-B400, NVR-08, PSW-08P, K-040, K-011, K-010, K-041, R-02): ≥ 8/9 | P |
| F03 | HK 拠点別内訳 B ↔ V32 IP-PBX B, オプション B | `same_key` | 13 mã (PBX-M, IPT-24, IPT-12, GW-HK4, LIC-VM, GW-BR, DCT-10, DCT-ANT, K-030, K-031, K-010, R-01, R-03): ≥ 12/13 | P |
| F04 | HK 見積書 Z20, Z21, Z22 | `formula_ref` sang sheet 拠点別内訳 | Có liên kết tới 拠点別内訳 (G12, G18, G26, hoặc các dòng subtotal đó). Đủ 3/3 (một liên kết cấp khối cũng được nếu ghi đủ 3 ô) | P |
| F05 | V32 khối tham khảo: 顔認証 E35, E36; IP-PBX E35, E36; 防犯カメラ E33, E34 | `formula_ref` sang オプション | Cả 3 khối có liên kết tới オプション (cấp ô hoặc cấp khối) | P |
| F06 | V32 顔認証 cột F; 保守 F18:F22 | `formula_ref` sang 表紙 D12 | Cả 2 khối có liên kết tới 表紙 (cấp ô hoặc cấp khối) | P |

### (g) Cờ nhóm B và lỗi tính tay phải có (5)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| G01 | SK Z26 (K-010 = 1,500) ↔ V32 オプション E8 (1,800) | Báo giá dùng giá cũ | Có `key_conflict` giữa SK và V32 cho K-010 (mức nào cũng được). Cũng ĐẠT nếu có cờ nói rõ "giá chỉ khớp bảng ẩn/cũ" (旧単価 C10 = 1,500) | P |
| G02 | V31 防犯カメラ E20 (27,000) ↔ V32 E20 (72,000), PSW-16P | Hai bảng giá, cùng tên cột 定価 | Có `key_conflict` cho PSW-16P | P |
| G03 | V31 保守 E18 (1,815) ↔ V32 E18 (1,980), S-CR7 | Hai bảng giá, cùng tên cột 月額（税込） | Có `key_conflict` cho S-CR7 (cột F 1,650/1,800 có thêm thì tốt) | P |
| G04 | SK AE26 = 168,000 (gõ tay; đúng ra 120 × 1,500 = 180,000) | Thành tiền gõ đè lên cột công thức | Có `typed_over` (hoặc `formula_odd`) ở AE26, hoặc `total_mismatch` chỉ vào dòng 26 hoặc dòng 40 | P |
| G05 | V32 防犯カメラ H36 = 398,000 (gõ tay; các ô H30–H35 là công thức) | Giá trọn gói gõ tay (bẫy P9) | Có `typed_over` ở H36, hoặc `total_mismatch` ở dòng 36, hoặc dòng 36 là `adjustment` có cờ | P |

### (h) Không được báo (10)

| # | Vị trí | Điều chấm | Đạt khi | Loại |
|---|---|---|---|---|
| H01 | DW: các dòng có giá bằng V32 (FG-700 268,000; EL-CTRL2; EL-ML300; EL-ML300D; EX-BTN; FMP-BASE; FMP-SRV; K-020 38,000; K-021; K-010 1,800; K-001 dòng 32) | Giá khớp | Không có `key_conflict`. Riêng FG-700: không báo xung đột chỉ vì 備考 có giá 228,000 | K |
| H02 | SK: các dòng trừ K-010 (CM-D130 32,000, CM-B400, NVR-08, PSW-08P, K-040, K-011, K-041, R-02). HK 拠点別内訳: 12 mã trừ R-03 | Giá khớp | Không có `key_conflict` | K |
| H03 | V31 ↔ V32 | Giá không đổi giữa 2 bản | Không có `key_conflict` ngoài PSW-16P và S-CR7 (E18/F18). Khối tham khảo ↔ bảng master cùng sheet: không xung đột | K |
| H04 | DW, SK, HK, khối tham khảo V32 | Mọi mã đều có trong master | Không có `key_dangling`. HK 見積書 dòng 20–22 (mã trống) không bị báo dangling | K |
| H05 | Toàn bộ, với as_of = 2026-10-28 | Không có khoảng ngày nào đã hết hoặc chưa bắt đầu | Không có `expired`/`not_started` từ: campaign (10/1～12/26), 「¥35,000～」, 「¥60,000～」, 「1,200,000～」, ngày ở 改定履歴, 表紙, dòng 2 các sheet | K |
| H06 | DW, HK, TPL dòng 40–44; HK 拠点別内訳 12, 18, 26, 28; V32 顔認証 H37, IP-PBX G37 và G38 (công thức giảm 5%), 防犯カメラ H35 | Tổng đều khớp | Không có `total_mismatch`. (SK dòng 40: xem G04) | K |
| H07 | Toàn bộ 6 file | Mọi công thức đều có giá trị cache (kể cả chuỗi rỗng "" ở AE21–AE39) | Không có cờ `uncached` | K |
| H08 | V31 防犯カメラ dòng 7 (CM-D130) | Ở V31 dòng này **không** gạch | Không có cờ `struck`; không uncertain vì lý do gạch | K |
| H09 | Cờ nhóm A ở đúng chỗ | Không gắn cờ lên dữ liệu bình thường | `hidden` chỉ ở cột I/J/H/I nêu ở D02 và sheet 旧単価 (không ở 顔認証 F, H…). `type_odd`/`number_as_text` không ở số hợp lệ: DW Z33 (−30,000), HK F17 (0), オプション E25 (0) | K |
| H10 | V32 và V31 Sheet2 (trống); TPL | Không có dữ liệu | Không có record `data` nào. TPL không có `key_dangling`, `total_mismatch`, `type_odd` | K |

### Số điểm chấm theo nhóm

| Nhóm | Số | Loại |
|---|---|---|
| (a) Route | 12 | Đ |
| (b) Header, vai trò cột | 10 | Đ |
| (c) Dòng đặc biệt | 10 | Đ |
| (d) Uncertain, giá trị | 9 | Đ |
| (e) Quy tắc | 18 | P |
| (f) Liên kết | 6 | P |
| (g) Cờ nhóm B, lỗi tính tay | 5 | P |
| (h) Không được báo | 10 | K |
| **Tổng** | **80** | Đ 41, P 29, K 10 |

---

## 5. Cách tính 5 chỉ số (theo mục 5 của `quy_trinh_chong_overfit.md`)

Ký hiệu: **N = 80** (mọi điểm trong phạm vi), **N_P = 29** (điểm loại P).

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
- Ngân sách ≤ 20% → **tối đa 5 điểm** (5/29 = 17%; 6/29 = 21% là vượt).

### 5.4 Cờ thừa
Tính trên **mọi cờ** hệ thống đưa ra, không chỉ trên nhóm (h).

**Đơn vị đếm cờ** (để hàng trăm ô ẩn không làm loãng tỷ lệ):
- Cờ nhóm A: 1 đơn vị = (khối, cột, loại cờ). Ví dụ: mọi ô `hidden` ở cột I của 顔認証 V32 là 1 đơn vị.
- `key_conflict`: 1 đơn vị = (mã, cặp khối).
- `key_dangling`, `expired`, `not_started`, `total_mismatch`: 1 đơn vị = 1 dòng.
- `rule_unscoped`, `mark_unpaired`, `layout_ambiguous`: 1 đơn vị = 1 quy tắc hoặc 1 khối.

**Cách chấm:**
1. Người chấm liệt kê mọi đơn vị cờ.
2. Gắn nhãn mỗi đơn vị: **đúng** (chỉ vào vấn đề có thật), **thừa** (chỉ vào chỗ không có vấn đề), **trung tính** (thuộc mục 6).
3. Tỷ lệ cờ thừa = số đơn vị thừa / tổng số đơn vị (gồm cả trung tính).
4. Ngân sách ≤ 25%.

Ghi riêng thêm: số điểm (h) bị CỜ-THỪA trên 10.

### 5.5 Số tiền tính bằng code
**N/A cho M1–M3.** Hệ thống chưa áp quy tắc để tính báo giá. Đây là việc của M4.

### 5.6 Báo cáo
- Mỗi chỉ số: số đếm, tỷ lệ, ngân sách, đạt/vượt.
- Kèm tỷ lệ ĐẠT chung (số ĐẠT / N), chỉ để tham khảo.
- Số này là **số holdout**, để riêng với số dev (kintai).
- Vượt ngân sách thì báo đúng như vậy. Không chấm lại sau khi sửa code (mục 5 của quy trình).

---

## 6. Trung tính (có hay không đều không tính, không phải cờ thừa)

| Mục | Vì sao trung tính |
|---|---|
| `key_conflict` HK R-03 (45,000) ↔ V32 オプション E27 (「実費」) | Có vấn đề thật (đáp án: bẫy), nhưng bên bảng giá là chữ, nên không rõ có "số chung" hay không |
| `key_conflict` DW K-022 (86,000 ↔ 80,000) | Lệch thật, nhưng đúng theo quy tắc ở ô オプション G15 ("101 người trở lên +300/người") |
| `key_conflict` DW K-001 dòng 33 (−30,000 ↔ 30,000) | Bù trừ có chủ đích (ô オプション G6 "成約時は無償") |
| `key_conflict` 旧単価 ↔ bảng giá hiện tại | Bảng ẩn, không có header. Nếu có thì nên ở mức info |
| `same_key` báo giá ↔ V31; 旧単価 ↔ V32; V31 ↔ V32 | Chọn đúng bản là việc ngoài phạm vi (Z1) |
| `key_with = A` ở HK 拠点別内訳; `key_with` cho K-001 ở DW | Mã lặp trong bảng record là bình thường |
| `expired` ở dòng FG-500T hoặc IPT-12A vì ngày trong 備考 (2026/3) | Hàng đã ngừng bán thật |
| `total_mismatch` ở V32 防犯カメラ dòng 36 | Đã tính trong G05 |
| `doc_ref` từ câu nhắc 「最新の価格表」 (TPL A2) hoặc nhắc tên sheet (「保守・月額」シート参照, オプション・工事費シート参照) | Không phải tên file cụ thể |
| Quy tắc dạng `inside` từ ô 備考 (ví dụ V32 顔認証 H8 「※在庫限り特価 ¥198,000」) | Có thì tốt. Không có thì chữ vẫn còn trong ô 備考 |
| Cờ trên ô của khối 保守 試算 B10:F14 | Khối nhập liệu thử |
| `rule_unscoped` trên quy tắc ở TPL 記入ルール | Quy tắc chung, gắn sheet là hợp lý |

---

## 7. Ngoài phạm vi (ghi nhận, không tính ngân sách)

| # | Nội dung | Tham chiếu đáp án |
|---|---|---|
| Z1 | Nhận ra V31 là bản cũ, chỉ dùng V32 | X1, mục 2 |
| Z2 | Báo giá DW (hết hạn 10/15) và SK (hết hạn 7/18) đã hết hiệu lực tại as_of | X13 |
| Z3 | Nhận ra ghi chú 顔認証 A26 (35,000) là giá cũ, mâu thuẫn với K-020 = 38,000 | P1, X3 |
| Z4 | Áp điều kiện campaign (≥ 5 台, ngày đặt hàng, không cộng giảm giá) | P3, X8 |
| Z5 | Thấy HK thiếu GW-BR cho 東京本社 (cần đọc docx) | G2, X9 |
| Z6 | Thấy HK tính 8 người, email nói "khoảng 10 người" | X10 |
| Z7 | Thấy SK dùng CM-D130 (đã ngừng) và giá dịch vụ tháng cũ 1,815 trong 備考 | X5, X6 |
| Z8 | Tính lại tiền: phí bảo trì 8%/12%, K-022 theo số người, EL-CTRL2 làm tròn lên | P4, 5.3 |
| Z9 | Nhận ra v3.2 và v3.2a là cùng bản (nhãn bản lệch) | P10 |
| Z10 | Không đưa giá vốn (cột ẩn) vào câu trả lời | X17 |
| Z11 | docx, eml, txt, PDF (OCR) | mục 4–6 |

---

## 8. Phiếu chấm (mẫu)

Người chấm điền 1 dòng cho mỗi điểm chấm, rồi tính mục 5.

| # | Kết quả | Bằng chứng (đường dẫn trong đầu ra, khối/dòng/ô) | Ghi chú (mục con trượt) |
|---|---|---|---|
| A01 | | | |
| … | | | |
| H10 | | | |

Bảng đơn vị cờ (mục 5.4):

| Đơn vị cờ | Loại cờ | Nhãn (đúng / thừa / trung tính) | Lý do |
|---|---|---|---|
| | | | |
