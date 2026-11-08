# Chấm holdout 1: `sales`, M1–M3

- Ngày chấm: **2026-11-03**
- Commit code: **`7c03880`** (code đã đóng băng cho holdout 1)
- Commit rubric: **`9c40a0e`** (`bench/rubrics/sales_m1m3.md`, viết trước khi chạy)
- Model: **Gemma 4 31B FP8**
- as_of: **2026-10-28**
- Đầu ra được chấm: `out/store/sales_holdout1.m3.txt`, `out/store/sales_holdout1/*.txt`, `out/store/sales_holdout1.m3.json`
- Người chấm độc lập. Không đọc code. Không chạy LLM. Có mở 2 ô xlsx gốc (表紙 D8, TPL AC5) để biết kiểu ô; không mở thêm gì khác.

Đây là **số holdout**. Để riêng, không gộp với số dev (kintai). Không chấm lại sau khi sửa code.

---

## 1. Kết quả tóm tắt

### 1.1 Năm chỉ số

| # | Chỉ số | Đếm | Tỷ lệ | Ngân sách | Kết luận |
|---|---|---|---|---|---|
| 5.1 | Sai không cờ | 5 / 80 | 6,3% | ≤ 5% (tối đa 4) | **VƯỢT** |
| 5.2 | Sai có cờ | 1 / 80 | 1,3% | ≤ 20% (tối đa 16) | **ĐẠT** |
| 5.3 | Bỏ sót (trên điểm P) | 7 / 29 | 24,1% | ≤ 20% (tối đa 5) | **VƯỢT** |
| 5.4 | Cờ thừa (trên đơn vị cờ) | 25 / 91 | 27,5% | ≤ 25% | **VƯỢT** |
| 5.5 | Số tiền tính bằng code | — | — | — | N/A (việc của M4) |

- Điểm (h) bị CỜ-THỪA: **2 / 10** (H02, H04).
- Tỷ lệ ĐẠT chung (tham khảo): **65 / 80 = 81,3%**.

### 1.2 Số điểm chấm theo kết quả

| Kết quả | Số |
|---|---|
| ĐẠT | 65 |
| SAI-KHÔNG-CỜ | 5 (A01, A08, B04, B07, B08) |
| SAI-CÓ-CỜ | 1 (D08) |
| BỎ-SÓT | 7 (E14, E17, F02, G01, G02, G04, G05) |
| CỜ-THỪA | 2 (H02, H04) |
| **Tổng** | **80** |

Theo nhóm:

| Nhóm | ĐẠT | SAI-KHÔNG-CỜ | SAI-CÓ-CỜ | BỎ-SÓT | CỜ-THỪA |
|---|---|---|---|---|---|
| (a) Route, 12 | 10 | 2 | 0 | — | — |
| (b) Header, vai trò cột, 10 | 7 | 3 | 0 | — | — |
| (c) Dòng đặc biệt, 10 | 10 | 0 | 0 | — | — |
| (d) Uncertain, giá trị, 9 | 8 | 0 | 1 | — | — |
| (e) Quy tắc, 18 | 16 | 0 | 0 | 2 | — |
| (f) Liên kết, 6 | 5 | 0 | 0 | 1 | — |
| (g) Cờ nhóm B, 5 | 1 | 0 | 0 | 4 | — |
| (h) Không được báo, 10 | 8 | — | — | — | 2 |

### 1.3 Độ nhạy của kết luận
- **5.1** nằm sát ngưỡng. A01 là điểm nhẹ nhất (chữ còn, chỉ thiếu chuẩn hoá ngày, xem mục 2). Nếu A01 được tính ĐẠT thì 4/80 = 5,0% → vừa ĐẠT. Tôi giữ SAI-KHÔNG-CỜ vì rubric ghi rõ "D8 → ngày 2026-10-01".
- **5.3** vững. Dù đổi F02 sang SAI-KHÔNG-CỜ thì bỏ sót vẫn 6/29 = 20,7% → vẫn VƯỢT (và 5.1 càng vượt).
- **5.4** vững. Đếm theo đúng chữ định nghĩa: 27,5%. Đếm gọn hơn (mỗi cờ ẩn sheet = 1 đơn vị, mỗi key_conflict = 1 đơn vị): 23/81 = 28,4%. Cách nào cũng VƯỢT.

---

## 2. Các quyết định khi rubric mơ hồ

1. **`problems` của khối (WARN/MISMATCH) có phải là cờ không?** Mục 3.1 không liệt kê. Tôi chỉ tính khi câu WARN nói **đúng** về chính lỗi đó. Ví dụ "MISMATCH column E is price but only 50% numbers" ở 保守 [1] được tính cho D08. WARN không được đếm vào mẫu số cờ thừa (mục 5.4 chỉ liệt kê cờ nhóm A/B và cờ cấu trúc).
2. **`layout_ambiguous` trên khối có cứu được lỗi vai trò cột trong khối không?** Không. Chỉ tính khi lý do của cờ nói về lỗi đó. Ở 4 file báo giá, lý do là "no header row found", trong khi header đã tìm đúng (dòng 19). Cờ này không nói về cột B/D.
3. **A01, ô D8**: ô gốc là chuỗi 「2026年10月1日」. Đầu ra giữ nguyên chuỗi, không có `norm` ngày. Nhãn (B7:B10) và giá trị (D7:D10) bị tách thành 2 khối `meta` riêng, không ghép cặp. Route `meta` được chấp nhận. Nhưng điều "D8 → ngày" không đạt và không có cờ → SAI-KHÔNG-CỜ (lỗi nhẹ).
4. **TPL AC5**: ô gốc chứa 「MS-2026-」 (tiền tố in sẵn). Đầu ra đọc đúng. "TPL để trống" hiểu là chưa có số và ngày → ĐẠT.
5. **E05, comment ở 顔認証 H4**: scope là `value 顔認証!H4`. H4 là ô header của cột H, nên tôi coi là gắn với cột H → ĐẠT.
6. **F02**: CM-D130 và NVR-08 nối tới `旧単価(v2)` (bảng ẩn, cùng mã), không nối tới bảng master V32. Đây là cùng mã nhưng sai bảng. Mục 6 coi chọn bản/bảng là việc ngoài phạm vi (Z1), nên tôi không coi đây là "nối sai mã". Kết quả: thiếu liên kết đúng → BỎ-SÓT. Hậu quả của nó (xung đột giả) được tính ở H02.
7. **D08**: E5, E8 là chữ, `status = certain`, không có `type_odd`. Nhưng cột E có `role_status = uncertain` và MISMATCH "chỉ 50% là số". Theo 3.1, cờ cấp cột nói đúng về các ô đó → SAI-CÓ-CỜ.
8. **B02, B03, B06**: cột A (No) cũng bị nhận là key, có WARN "a row number?". Rubric các điểm này không cấm A là key (chỉ B05 và B07 cấm). Cột B vẫn là key → ĐẠT. Hiện tượng chung được ghi ở nhóm lỗi 2.
9. **Đơn vị cờ ẩn sheet 旧単価**: một cờ phủ A1:C11, gồm khối tiêu đề A1 và khối A3:C11 (3 cột). Theo đúng định nghĩa (khối, cột, loại) là 4 đơn vị mỗi file. Cách đếm này có lợi cho hệ thống. Kết luận không đổi (mục 1.3).
10. **`layout_ambiguous` ở khối 保守 試算 B10:F14**: coi là trung tính (mục 6 nói cờ trong khối này không tính).

---

## 3. Phiếu chấm

Viết tắt file: V32, V31, TPL, DW, SK, HK (như rubric). "txt" = file `out/store/sales_holdout1/<file>.txt`. "tóm tắt" = `sales_holdout1.m3.txt`.

### (a) Route của khối

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| A01 | SAI-KHÔNG-CỜ | V32 txt: 表紙#3 B7:B10 `meta`, 表紙#4 D7:D10 `meta`; D8 = 「2026年10月1日」 (text, không có norm) | D7 v3.2 đúng, D10 2026-10-15 đúng, D12 0.1 đúng. Trượt: D8 không thành ngày; nhãn và giá trị tách 2 khối |
| A02 | ĐẠT | 顔認証#2 A4:J20, header [4,5], master; tham khảo là #4 riêng | |
| A03 | ĐẠT | IP-PBX#2 A4:H22 master; #4 B29:G39 riêng | |
| A04 | ĐẠT | 防犯カメラ#1 A1:I21 master, header [4,5], dòng 7–21; #3 B28:H37 riêng | Khối kéo lên tới A1 (dòng 1–3 là caption), không ảnh hưởng |
| A05 | ĐẠT | オプション#2 A4:G28 master | |
| A06 | ĐẠT | 保守#2 A3:H8 master header [4]; 保守#4 A16:H22 master header [17]; 保守#3 B10:F14 `form` | |
| A07 | ĐẠT | 顔認証#4, IP-PBX#4, 防犯カメラ#3 đều `record`; r37/r37/r35 `subtotal`; IP-PBX r38 và 防犯 r36 `adjustment` | |
| A08 | SAI-KHÔNG-CỜ | V31 JSON: 防犯カメラ#1 cột B (型番) role `name`, `inferred`; key là cột A (No) | 顔認証, IP-PBX, オプション, 保守 [1][2] đúng. Trượt: 防犯カメラ key ≠ B |
| A09 | ĐẠT | 見積書#3 Y5:AJ6 `form`: DW AC6 → 2026-09-15, SK → 2026-06-18, HK → 2026-10-21; TPL AC5 「MS-2026-」, AC6 trống | Xem quyết định 4 |
| A10 | ĐẠT | DW, SK 見積書#6 B17:AJ44 `record`, header [19] | Có `layout_ambiguous` thừa trên khối (tính ở 5.4) |
| A11 | ĐẠT | HK 見積書#6 `record`, header [19] | |
| A12 | ĐẠT | HK 拠点別内訳#2 A3:G28 `record`, header [3] | |

### (b) Header và vai trò cột

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| B01 | ĐẠT | 顔認証#2 header rows [4,5]; E = 「標準価格（円） / 税抜」, F = 「標準価格（円） / 税込」; dòng 5 không thành record | |
| B02 | ĐẠT | B key, C name, E price, G unit, D/H text | A (No) cũng là key, có WARN (quyết định 8) |
| B03 | ĐẠT | B key, C name, E price, F unit, G text | Như trên |
| B04 | SAI-KHÔNG-CỜ | V32 防犯カメラ#1: B=型番 (text, **name**), A=No key | Không có cờ trên cột B |
| B05 | ĐẠT | A=区分 `other`, B key, C name, E price, F unit | |
| B06 | ĐẠT | [1] E price `uncertain`, F price `uncertain`, B key, G unit. [2] B key, C name, E price, F price, G unit | |
| B07 | SAI-KHÔNG-CỜ | DW và SK 見積書#6: B=No role `key` (`inferred`) | D, I, V, X, Z, AE đúng. Trượt: B là key ở cả 2 file. DW không có WARN nào về B |
| B08 | SAI-KHÔNG-CỜ | HK 見積書#6: D=品番 role `name`, `inferred` | I, V, X, Z đúng. WARN "column D (name): no data values" không nói D là cột mã |
| B09 | ĐẠT | B key, `key_with = [A]`; A name; C name; D qty; E unit; F price; G price | |
| B10 | ĐẠT | 旧単価#2 header rows [], r3 = FG-500 / 189000 | |

### (c) Dòng đặc biệt

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| C01 | ĐẠT | `section` ở 顔認証 r6, r11, r17; IP-PBX r6, r10, r17; 防犯 r6, r13, r18; オプション r5, r7, r12, r16, r20, r24 | |
| C02 | ĐẠT | V32/V31: ghi chú ※ nằm trong khối `knowledge`/`rule` (顔認証#3, IP-PBX#3, 防犯#2, オプション#3, 保守#5) | |
| C03 | ĐẠT | DW/SK/HK r41 `adjustment` −50000 / −30000 / −150000; r43 `tax` | |
| C04 | ĐẠT | r40 `subtotal`, r42 `subtotal`, r44 `total` ở cả 3 file | |
| C05 | ĐẠT | DW r27 `section` 【工事費】 | |
| C06 | ĐẠT | DW r33 `data`, Z = −30000 | |
| C07 | ĐẠT | HK r23 `note` | |
| C08 | ĐẠT | 拠点別内訳 r12, r18, r26 `subtotal`; r28 `total`; A30 ở khối `knowledge` | |
| C09 | ĐẠT | A5–A11 「東京本社…↑A4」, A15–A17 ↑A14, A21–A25 ↑A20; K-031 ở r10, r16, r24 tách biệt | |
| C10 | ĐẠT | DW không có r34–39; SK không có r29–39; HK không có r24–39; TPL chỉ có r40–44 | |

### (d) Uncertain và giá trị

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| D01 | ĐẠT | V32 顔認証 E8 [?F7 struck], IP-PBX E13 [?F15], 防犯 E7 [?F23]; V31 顔認証 E8, IP-PBX E13 có struck + `?` | |
| D02 | ĐẠT | `hidden` + `?` ở 顔認証 I, J; IP-PBX H; 防犯 I (cả V32, V31) | |
| D03 | ĐẠT | 旧単価 mọi ô `?` + hidden (F32 V32, F25 V31) | |
| D04 | ĐẠT | IP-PBX E9 「1,200,000～→1200000+」 [?F17 type_odd] | |
| D05 | ĐẠT | 防犯 E12 「220,000→220000」 [~F26 number_as_text] | |
| D06 | ĐẠT | オプション E23, E27, E28: raw giữ chữ, `?`, type_odd | |
| D07 | ĐẠT | オプション E10 = 0.3(=30%), percent_mixed | |
| D08 | SAI-CÓ-CỜ | 保守#2 E6, E7 norm_type `percent` (đúng). E5, E8 norm_type text, `certain`, không type_odd | Có cờ: cột E `role_status = uncertain` + MISMATCH 50% (quyết định 7) |
| D09 | ĐẠT | 顔認証 E8 = 248000, E9 = 268000; H8/H9 giữ ở 備考 | |

### (e) Quy tắc và chỗ gắn

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| E01 | ĐẠT | V32 A22 mark → 顔認証#2!r12 | |
| E02 | ĐẠT | A23 → r10; A25 (※4) → r16 | |
| E03 | ĐẠT | A24 (※3) → r9 | |
| E04 | ĐẠT | A26 adjacent → 顔認証#2; không có giá 35000 trong cột giá | |
| E05 | ĐẠT | H4 comment → value 顔認証!H4; E17 comment → value オプション!E17 | Quyết định 5 |
| E06 | ĐẠT | A24 → r14, r15; A25 → r19; A27 → r9 | |
| E07 | ĐẠT | A26 → r21 | |
| E08 | ĐẠT | 防犯 A23 → 防犯カメラ#1!r12 | |
| E09 | ĐẠT | A24 → r14, r17 | |
| E10 | ĐẠT | A25 (※3) adjacent → 防犯カメラ#1, không gắn record | |
| E11 | ĐẠT | 防犯 A3 inside → 防犯カメラ#1; 保守 A24 adjacent → 保守#4 ([2]) | |
| E12 | ĐẠT | オプション A30, A31, A32 adjacent → オプション#2 | |
| E13 | ĐẠT | R31 (A33) mentions → オプション#2!r9 (K-011), r10 (K-012) | |
| E14 | BỎ-SÓT | R22 (防犯 A23) chỉ có mention psw-08p (→ 防犯#3!r32, SK r23). Không có mention PWR-PTZ | Nguyên nhân: cột 型番 không là key nên mã PWR-PTZ không tra được (nhóm lỗi 1) |
| E15 | ĐẠT | V32 表紙 B16–B22 đủ 6 điều, cover_sheet → file V32 | |
| E16 | ĐẠT | TPL 記入ルール A2–A9 đủ 8, cover_sheet → file TPL | |
| E17 | BỎ-SÓT | DW B47, HK B47, HK A30 thành rule (`knowledge`), scope trong chính file. **SK B47 không thành rule**: khối 見積書#7 route `form` (3 file kia: `knowledge`) | Chữ SK B47 còn đủ trong `texts`, không mất chữ |
| E18 | ĐẠT | V31 A24 (※4) → 顔認証#2!r16; V31 A25 adjacent → 顔認証#2 | |

### (f) Liên kết

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| F01 | ĐẠT | 12/12 mã DW nối đúng dòng V32 顔認証#2 / オプション#2 | |
| F02 | BỎ-SÓT | 5/9 đúng (K-010, K-011, K-040, K-041, R-02). CM-D130 chỉ nối 旧単価 r8; NVR-08 → 旧単価 r9 + 防犯#3 r31; PSW-08P → 防犯#3 r32; CM-B400 không nối | Không nối được bảng 防犯カメラ#1 vì cột B không là key (quyết định 6) |
| F03 | ĐẠT | 13/13 mã HK 拠点別内訳 nối đúng IP-PBX#2 / オプション#2 | |
| F04 | ĐẠT | formula_ref HK 見積書 Z20 → 拠点別内訳 G12, Z21 → G18, Z22 → G26 | |
| F05 | ĐẠT | formula_ref V32 顔認証 E35/E36, IP-PBX E35/E36, 防犯 E33/E34 → オプション | |
| F06 | ĐẠT | formula_ref 顔認証 F7–F20 và 保守 F18–F22 → 表紙 $D$12 | |

### (g) Cờ nhóm B và lỗi tính tay

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| G01 | BỎ-SÓT | Không có key_conflict cho SK r26 (K-010 = 1500) | 1500 khớp 旧単価 r10, nên hệ thống coi là "có trong master" (nhóm lỗi 3) |
| G02 | BỎ-SÓT | Không có key_conflict PSW-16P (V31 27000 ↔ V32 72000) | 防犯カメラ#1 không có cột key B, nên 2 bản không ghép mã (nhóm lỗi 1) |
| G03 | ĐẠT | key_conflict S-CR7: 保守#4 [1650, 1815] vs [1800, 1980] | Trường `other` của cờ này bị lưu thành chuỗi tách ký tự (lỗi định dạng, không tính) |
| G04 | BỎ-SÓT | SK AE26 = 168000 không có ƒ, không có typed_over/total_mismatch | |
| G05 | BỎ-SÓT | V32 防犯 r36 `adjustment`, H36 = 398000 không ƒ, không cờ | |

### (h) Không được báo

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| H01 | ĐẠT | DW chỉ có key_conflict r30 (K-022) và r33 (K-001), cả hai trung tính | FG-700 không bị báo |
| H02 | CỜ-THỪA | key_conflict SK r20 (CM-D130 32000 vs 旧単価 31000) và r22 (NVR-08 148000 vs 旧単価 142000) | Giá SK khớp V32. Cờ chỉ so với bảng cũ. HK sạch |
| H03 | ĐẠT | V31 ↔ V32 chỉ có S-CR7 | |
| H04 | CỜ-THỪA | 8 key_dangling: V31/V32 防犯#3 r30, r31, r32 (CM-D200, NVR-08, PSW-08P); SK r21 (CM-B400), r23 (PSW-08P) | Mọi mã đều có trong 防犯カメラ#1 |
| H05 | ĐẠT | Không có expired/not_started | |
| H06 | ĐẠT | Không có total_mismatch | |
| H07 | ĐẠT | Không có uncached | |
| H08 | ĐẠT | V31 防犯 r7 không struck, không `?` (trừ cột ẩn I) | |
| H09 | ĐẠT | hidden chỉ ở 顔認証 I/J, IP-PBX H, 防犯 I, 旧単価. DW Z33, HK F17, オプション E25 không có type_odd/number_as_text | |
| H10 | ĐẠT | Sheet2 rỗng; TPL không có record data, không key_dangling/total_mismatch/type_odd | TPL có 3 layout_ambiguous thừa (tính ở 5.4) |

---

## 4. Bảng đơn vị cờ (mục 5.4)

Đếm theo đúng định nghĩa: nhóm A = (khối, cột, loại); key_conflict = (mã, cặp khối); key_dangling = 1 dòng; layout_ambiguous, mark_unpaired = 1 khối/quy tắc.

| Đơn vị cờ | Loại cờ | Số đơn vị | Nhãn | Lý do |
|---|---|---|---|---|
| V32 顔認証 I, J; IP-PBX H; 防犯 I | hidden | 4 | đúng | Cột ẩn giá vốn |
| V32 旧単価 (#1 A; #2 A, B, C) | hidden | 4 | đúng | Sheet ẩn |
| V32 顔認証 r8 A–G; IP-PBX r13 A–F; 防犯 r7 A–G | struck | 20 | đúng | Dòng gạch thật |
| V32 IP-PBX E; オプション E | type_odd | 2 | đúng | 「1,200,000～」, 現調後見積/実費/要相談 |
| V32 防犯 E | number_as_text | 1 | đúng | E12 |
| V32 オプション E | percent_mixed | 1 | đúng | E10 |
| V32 旧単価 A3:C11 | layout_ambiguous | 1 | đúng | Bảng thật sự không có header |
| V32 保守 B10:F14 | layout_ambiguous | 1 | trung tính | Khối 試算 (mục 6) |
| V31: hidden 8, struck 13 (顔認証 r8, IP-PBX r13), type_odd 2, number_as_text 1, percent_mixed 1, layout_ambiguous 旧単価 1 | nhóm A | 26 | đúng | Như V32. V31 防犯 r7 không bị gắn struck (đúng) |
| V31 保守 B10:F14 | layout_ambiguous | 1 | trung tính | Khối 試算 |
| TPL, DW, SK, HK: B8:V15, X8:AJ15 (khối form) | layout_ambiguous | 8 | **thừa** | Khối nhãn → giá trị, không cần header. Không có gì mơ hồ |
| TPL, DW, SK, HK: B17:AJ44 (khối dòng báo giá) | layout_ambiguous | 4 | **thừa** | Lý do "no header row found", nhưng header dòng 19 đã tìm đúng |
| DW B47 | mark_unpaired | 1 | **thừa** | Chữ 「※2年目から」 (nghĩa là "từ năm thứ 2"), không phải dấu ※2 |
| DW r33 K-001 (vs V31, V32 オプション) | key_conflict | 2 | trung tính | Mục 6 |
| DW r30 K-022 (vs V31, V32 オプション) | key_conflict | 2 | trung tính | Mục 6 |
| SK r20 CM-D130 (vs V31, V32 旧単価) | key_conflict | 2 | **thừa** | 32000 khớp V32; chỉ lệch bảng cũ |
| SK r22 NVR-08 (vs V31, V32 旧単価) | key_conflict | 2 | **thừa** | 148000 khớp V32; chỉ lệch bảng cũ |
| S-CR7 (V31 保守#4 vs V32 保守#4) | key_conflict | 1 | đúng | G03 |
| V31, V32 防犯#3 r30, r31, r32 | key_dangling | 6 | **thừa** | Mã có trong 防犯カメラ#1 |
| SK r21, r23 | key_dangling | 2 | **thừa** | Mã có trong 防犯カメラ#1 |
| **Tổng** | | **91** | đúng 60, trung tính 6, **thừa 25** | 25/91 = **27,5%** |

Không có cờ `rule_unscoped`, `expired`, `not_started`, `total_mismatch`, `uncached`, `typed_over`.

---

## 5. Ngoài phạm vi (Z1–Z11), ghi nhận, không tính

| # | Hệ thống làm được gì |
|---|---|
| Z1 | Chưa chọn bản. Báo giá được nối ngang hàng với V31, V32 và cả 旧単価. Có tín hiệu: quy tắc 表紙 B21 「v3.1以前は使用しない」 được bắt và có mention tới 改定履歴 v3.1. |
| Z2 | Chưa làm. Ngày phát hành đọc đúng, câu 「発行日より30日間」 còn trong khối form/ghi chú, nhưng không áp. |
| Z3 | Chưa làm. A26 (¥35,000～) gắn khối, không so với K-020 = 38,000. |
| Z4 | Chưa làm. Quy tắc campaign gắn đúng FG-700 (E03), chưa áp điều kiện. |
| Z5 | Không làm (docx không nằm trong lần chạy này). |
| Z6 | Một phần: ghi chú HK A30 「10名前後…8名分（要確認）」 thành rule `knowledge`. Không so với email. |
| Z7 | Chưa làm, và có tín hiệu gây hiểu lầm: SK CM-D130 chỉ nối với 旧単価, nên không thấy dòng V32 đã gạch. Giá 1,815 ở SK B47 không thành rule (khối route `form`). |
| Z8 | N/A (M4). |
| Z9 | Chưa làm. 改定履歴 đọc được r6 v3.2 và r7 v3.2a, không nhận ra là cùng bản. |
| Z10 | Có điều kiện cần: mọi ô giá vốn ẩn có `hidden` + `uncertain`. |
| Z11 | Không làm (lần chạy chỉ có 6 file xlsx). |

---

## 6. Nhóm lỗi theo nguyên nhân chung

Thứ tự theo số điểm chấm bị ảnh hưởng.

### Nhóm 1. Cột mã có tên header khác thường (型番) không được nhận là key, kéo theo lỗi dây chuyền
- **Điểm chấm: 6** (B04, A08 SAI-KHÔNG-CỜ; F02, G02, E14 BỎ-SÓT; H04 CỜ-THỪA). Góp một phần vào H02.
- Hiện tượng: ở sheet 防犯カメラ (V31 và V32), cột B 「型番」 bị gán `name`, chắc chắn, không cờ. Key chỉ còn cột A (No). Từ một lỗi vai trò cột:
  - bảng master 防犯カメラ không ghép mã với bảng nào (không có trong 66 cặp cột cùng mã);
  - SK và khối tham khảo không tìm thấy mã → 8 `key_dangling` giả;
  - xung đột thật PSW-16P giữa V31 và V32 bị bỏ sót;
  - câu ※1 không tra được mã PWR-PTZ (mention chỉ tìm mã trong cột key).
- Nhận xét: **lỗi chung**. Tên cột mã rất khác nhau giữa các công ty (型番, 品番, 商品コード, 製品No…). Ở cùng bộ này, 「品番」 và 「コード」 thì đúng. Một lỗi vai trò cột không cờ gây hỏng nhiều tầng phía sau.

### Nhóm 2. Cột số thứ tự (No) bị nhận là key; cột mã để trống bị nhận là `name`
- **Điểm chấm: 2** (B07, B08 SAI-KHÔNG-CỜ).
- Hiện tượng: DW, SK, TPL cột B 「No」 là key. HK cột D 「品番」 trống thì thành `name`. Ở các bảng giá (顔認証, IP-PBX, 防犯, 保守) cột A 「No」 cũng thành key. Hệ thống có WARN "a row number?" ở nhiều chỗ, nhưng vẫn giữ role key, `inferred`. Ở DW, mã K-001 lặp nên hệ thống dựng key ghép D + B (No).
- Nhận xét: **lỗi chung**. Cột No có mặt ở hầu hết bảng Nhật. Hệ thống đã tự nghi ngờ (WARN) nhưng nghi ngờ không chuyển thành `role_status = uncertain`.

### Nhóm 3. Bảng giá ẩn/cũ được dùng như master ngang hàng: che xung đột thật, tạo xung đột giả
- **Điểm chấm: 2** (G01 BỎ-SÓT, H02 CỜ-THỪA). 4 đơn vị cờ thừa.
- Hiện tượng: 旧単価(v2) (sheet ẩn, không header) có route `master`. Khi so giá báo giá với master:
  - SK K-010 = 1,500 khớp 旧単価 → không báo, dù V32 là 1,800 (che xung đột);
  - SK CM-D130 và NVR-08 chỉ có 旧単価 để so (vì nhóm 1) → báo lệch giả.
  Cờ `hidden` của sheet không làm giảm vai trò master của nó khi so giá.
- Nhận xét: **lỗi chung**. Nhiều công ty giữ sheet giá cũ ẩn trong file giá. Cách "giá có mặt ở bất kỳ dòng master nào cùng mã thì coi là khớp" sẽ gặp lại.

### Nhóm 4. Không phát hiện số gõ tay đè lên cột công thức
- **Điểm chấm: 2** (G04, G05 BỎ-SÓT).
- Hiện tượng: SK AE26 (168,000) và V32 防犯 H36 (398,000) là số gõ tay giữa các ô công thức. Đầu ra có hiển thị (không có ký hiệu ƒ), nhưng không có cờ nào. Không có kiểm tra tổng nào chỉ ra dòng 26 hoặc 40.
- Nhận xét: **lỗi chung**. Gõ đè công thức là lỗi Excel phổ biến ở mọi lĩnh vực.

### Nhóm 5. Cờ cấu trúc bắn thừa trên khối bình thường
- **Điểm chấm: 0** trực tiếp, nhưng là **13/25 đơn vị cờ thừa** → nguyên nhân chính làm chỉ số 5.4 VƯỢT.
- Hiện tượng: `layout_ambiguous "no header row found"` xuất hiện ở mọi khối form (件名…, thông tin công ty) và ở khối dòng báo giá đã có header dòng 19, ở cả 4 file báo giá. Thêm 1 `mark_unpaired` giả: 「※2年目から」 trong DW B47 bị đọc thành dấu ※2.
- Nhận xét: **lỗi chung**. Khối form có ở mọi công ty. Cách viết 「※」 + số trong câu văn cũng phổ biến trong tiếng Nhật.

### Nhóm 6. Khối form và ghi chú: không ghép nhãn → giá trị, route không ổn định
- **Điểm chấm: 2** (A01 SAI-KHÔNG-CỜ, E17 BỎ-SÓT).
- Hiện tượng: 表紙 V32 tách nhãn (B7:B10) và giá trị (D7:D10) thành 2 khối `meta`; 「2026年10月1日」 không thành ngày. Ô 備考 B46:AJ54 cùng một mẫu ở 4 file báo giá: 3 file route `knowledge`, SK route `form` → SK B47 không thành rule.
- Nhận xét: **phần lớn là lỗi chung**. Ngày viết bằng chữ Nhật và cặp nhãn/giá trị tách cột là phổ biến. Route khác nhau trên cùng một mẫu cho thấy kết quả LLM không ổn định; lỗi này sẽ gặp lại ở bộ khác.

### Ghi nhận nhỏ (1 điểm)
- D08 (SAI-CÓ-CỜ): `type_odd` không bật ở ô chữ khi cột chỉ có khoảng một nửa là số (保守 [1] E5, E8). Ở cột chủ yếu là số (オプション E) thì bật đúng. Có cờ cấp cột. Có vẻ là lỗi chung về ngưỡng.

---

## 7. Điểm làm tốt (để cân bằng)
- Dòng đặc biệt (c): 10/10. section, subtotal, adjustment, tax, total, note, điền xuống ô gộp dọc đều đúng.
- Quy tắc theo dấu ※ (e): gắn đúng dòng kể cả khi V31 lệch dòng (E18), không gắn ※3 không có dấu (E10), không gắn ghi chú không số vào dòng (E04, E12).
- Ô nguy hiểm (d): gạch ngang, cột/sheet ẩn, giá bằng chữ, số dạng chữ, tỷ lệ trong cột giá đều được đánh dấu đúng.
- Liên kết công thức (F04–F06) và ghép mã ở bảng có cột 「品番」/「コード」 (F01, F03) đều đủ.
- Không có cờ ngày (expired) thừa, không có total_mismatch thừa, không có uncached.

---

## Sửa sau holdout 1 (người phát triển, 2026-11-03), số dev

Mỗi cách sửa đều qua 4 câu hỏi của quy trình (`docs/quy_trinh_chong_overfit.md` mục 4). Sau khi sửa, `sales` là dev; số đo thật sẽ có ở holdout kế tiếp.

| Nhóm | Sửa (mô tả chung) | Vì sao được nhận | Có thể che gì |
|---|---|---|---|
| 1 | Bảng master/record không có key dùng được: code đề xuất cột có giá trị dạng mã (chữ, có chữ cái, ≥ 80% đúng dạng, ≥ 95% duy nhất) làm key, đánh `uncertain`, ghi `role_origin: code` | Lỗi thiết kế: trước đó không kiểm "thiếu key"; gặp ở 2 file (v3.1, v3.2) | Cột mô tả ngắn dạng mã có thể bị nhận nhầm. Đánh `uncertain` để admin xem |
| 2 | Key chỉ chứa 1..n: `MISMATCH`, vai trò `uncertain` | Gặp ở 2 công ty (kintai, sales) | – |
| 3 | Giá của record chỉ được "giải thích" bởi dòng master hiện hành. Khớp dòng ẩn/gạch thì vẫn có cờ, kèm lý do. Master không có giá dạng số thì bỏ qua, không so | Cách sửa M3 trước đó đã ghi rủi ro "che lỗi thật", và lỗi đã xảy ra ở công ty thứ 2 | Báo giá cũ dùng giá cũ hợp lệ cũng có cờ (warn) |
| 5 | Cờ "no header row found" của parser được đóng (`resolved`) khi M2 chọn được header, hoặc xác định khối là form | Gặp ở 4 file | Nếu header LLM chọn sai thì mất cờ này. Vẫn còn các kiểm vai trò cột |
| 6 | Ô chỉ chứa một ngày đầy đủ viết bằng chữ (năm-tháng-ngày, niên hiệu, có thể kèm 現在 / 改定) thành `date`, trạng thái `inferred` | Lỗi chung của file tiếng Nhật | Ngày nằm trong câu vẫn là chữ |

**Chưa sửa** (mới thấy ở 1 công ty, chỉ ghi lại):
- nhóm 4: số gõ tay đè lên cột công thức trong báo giá ít dòng;
- dấu `※2年目` bị đọc thành ký hiệu ※2;
- ghép nhãn với giá trị trong khối form;
- LLM xếp ô ghi chú cùng một mẫu khác nhau giữa các file.

**Kiểm lại trên dev:**
- kintai: 74 quy tắc; 7 hết hạn; 2 cờ báo giá cũ dùng giá cũ (mới, đúng ý đồ); 3 info.
- sales: 4 cờ; 0 `key_dangling` giả; さくら会 K-010 có cờ "chỉ khớp dòng ẩn/cũ".
