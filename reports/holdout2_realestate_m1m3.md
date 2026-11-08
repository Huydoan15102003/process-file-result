# Chấm holdout 2: `realestate_ja`, M1–M3

- Ngày chấm: **2026-11-03**
- Commit code: **`ba1152c`** (code đã đóng băng cho holdout 2)
- Commit rubric: **`962f40c`** (`bench/rubrics/realestate_m1m3.md`, viết trước khi chạy)
- Model: **Gemma 4 31B FP8**
- as_of: **2026-10-15**
- Đầu ra được chấm: `out/store/realestate_holdout2.m3.txt`, `out/store/realestate_holdout2/*.txt`, `out/store/realestate_holdout2.m3.json`
- Người chấm độc lập. Không đọc code. Không chạy LLM. Không mở file xlsx gốc. Có tra `data/_answer_key/realestate_ja.md` để biết bố cục gốc.

Đây là **số holdout 2** (công ty môi giới bất động sản). Để riêng, không gộp với số dev và số holdout 1. Không chấm lại sau khi sửa code.

---

## 1. Kết quả tóm tắt

### 1.1 Năm chỉ số

| # | Chỉ số | Đếm | Tỷ lệ | Ngân sách | Kết luận |
|---|---|---|---|---|---|
| 5.1 | Sai không cờ | 8 / 80 | 10,0% | ≤ 5% (tối đa 4) | **VƯỢT** |
| 5.2 | Sai có cờ | 9 / 80 | 11,3% | ≤ 20% (tối đa 16) | **ĐẠT** |
| 5.3 | Bỏ sót (trên điểm P) | 4 / 34 | 11,8% | ≤ 20% (tối đa 6) | **ĐẠT** |
| 5.4 | Cờ thừa (trên đơn vị cờ) | 6 / 97 | 6,2% | ≤ 25% | **ĐẠT** |
| 5.5 | Số tiền tính bằng code | — | — | — | N/A (việc của M4) |

- Điểm (h) bị CỜ-THỪA: **1 / 8** (H04).
- Tỷ lệ ĐẠT chung (tham khảo): **58 / 80 = 72,5%**.

### 1.2 Số điểm chấm theo kết quả

| Kết quả | Số |
|---|---|
| ĐẠT | 58 |
| SAI-KHÔNG-CỜ | 8 (C07, D03, D04, D08, D09, E03, E06, E14) |
| SAI-CÓ-CỜ | 9 (A02, A05, B02, B03, B07, B08, B09, C01, D02) |
| BỎ-SÓT | 4 (F04, F05, F06, F07) |
| CỜ-THỪA | 1 (H04) |
| **Tổng** | **80** |

Theo nhóm:

| Nhóm | ĐẠT | SAI-KHÔNG-CỜ | SAI-CÓ-CỜ | BỎ-SÓT | CỜ-THỪA |
|---|---|---|---|---|---|
| (a) Route, 10 | 8 | 0 | 2 | — | — |
| (b) Header, vai trò cột, 10 | 5 | 0 | 5 | — | — |
| (c) Dòng đặc biệt, 7 | 5 | 1 | 1 | — | — |
| (d) Uncertain, giá trị, 11 | 6 | 4 | 1 | — | — |
| (e) Quy tắc, 18 | 15 | 3 | 0 | 0 | — |
| (f) Liên kết, 7 | 3 | 0 | 0 | 4 | — |
| (g) Cờ nhóm B, 9 | 9 | 0 | 0 | 0 | — |
| (h) Không được báo, 8 | 7 | — | — | — | 1 |

### 1.3 Độ nhạy của kết luận
- **5.1 VƯỢT là vững.** Cần đổi 4/8 điểm mới về ngưỡng. Hai điểm nhẹ nhất là D03 và D09 (ô chữ giữ nguyên, không ra số sai, chỉ thiếu cờ). Nếu tính cả hai ĐẠT: 6/80 = 7,5%, vẫn VƯỢT.
- **E03, E06, E14** (quy tắc chỉ gắn khối con, xem quyết định 3). Nếu đổi cả ba sang BỎ-SÓT: 5.1 = 5/80 = 6,3% (vẫn VƯỢT), còn 5.3 = 7/34 = 20,6% (**VƯỢT**). Dù đọc cách nào, luôn có ít nhất một trong 5.1, 5.3 vượt.
- **A02, A05** (quyết định 1). Nếu đọc câu "khối không có header: SAI-KHÔNG-CỜ" là tuyệt đối: 5.1 = 10/80, 5.2 = 7/80. Kết luận không đổi.
- **G08** (quyết định 4). Nếu chấm chặt thành BỎ-SÓT: 5.3 = 5/34 = 14,7%, vẫn ĐẠT.
- **5.4 vững theo đơn vị của rubric.** Trường hợp xấu nhất (coi mọi `percent_mixed` có tranh cãi, mọi `layout_ambiguous` là thừa): 15/97 = 15,5%, vẫn ĐẠT. Chỉ khi đếm mỗi mã cờ = 1 đơn vị **và** lấy trường hợp xấu nhất thì 17/55 = 30,9% (VƯỢT). Cách đếm này không phải định nghĩa của rubric. Đếm mỗi mã cờ = 1 đơn vị với nhãn chính: 6/55 = 10,9%, ĐẠT.

---

## 2. Các quyết định khi rubric mơ hồ

1. **A02, A05: khối con không có header nhưng có `layout_ambiguous`.** Hệ thống tách 売買 thành 3 khối và 管理 thành 3 khối. Các khối sau không có header. Mỗi khối này có `layout_ambiguous` "no header row found", **chưa resolved**. Câu A02 "khối không có header: SAI-KHÔNG-CỜ" mâu thuẫn với mục 3.1 (cờ `layout_ambiguous` trên khối là "có cờ"). Tôi theo 3.1, vì: (a) 3.1 nêu rõ cờ này; (b) ngay cả mất chữ cũng được cứu bởi cờ trên khối (3.2); (c) lý do cờ nói đúng lỗi (thiếu header); (d) vai trò cột không mất hết (B key, C name, I price vẫn còn). Kết quả: SAI-CÓ-CỜ. Độ nhạy ở 1.3.
2. **Lỗi vai trò cột trong khối không header (B02, cột A của 売買#5).** Cờ `layout_ambiguous` của khối nói về thiếu header, là nguyên nhân trực tiếp của lỗi vai trò. Tôi tính là có cờ. Cột A ở 売買#3 có `role_status = uncertain`, cũng có cờ.
3. **E03, E06, E14: quy tắc gắn vào khối con.** Rubric viết "khối 売買", "khối 管理": nghĩa là cả bảng (A02, A05 định nghĩa 1 bảng). Hệ thống gắn A27, A28, A31, A32 chỉ vào 売買#5 (戸建・土地, dòng 19–25), và A23, A24, A25 chỉ vào 管理#4 (オプション, dòng 19–21). Phần lớn dòng đích nằm ở khối khác (ví dụ A31 nói về 商談中, chỉ có ở SN-1103 thuộc 売買#3; A25 nói về 管理委託料 = M-10 thuộc 管理#2). Đây là "gắn vào khối khác, không cờ" → SAI-KHÔNG-CỜ. Không coi là "gắn rộng hơn". Lưu ý: E13 ghi rõ "sheet 仲介 hoặc **một khối của nó**", còn E03/E06/E14 không ghi như vậy.
4. **G08: `not_started` trên cột E nhưng chỉ phủ 管理#2 (E6:E11).** E14:E21 (S-xx, O-xx) không có cờ, vì khối bị tách và mất header có ngày. Tôi chấm ĐẠT: đúng cột, đúng loại cờ; phần thiếu là hậu quả của việc tách khối, đã tính ở A05. Độ nhạy ở 1.3.
5. **D02, BK 売買 I16.** norm = chuỗi 「4,980 4,680」 (ghép hai phần, kiểu text), `uncertain`, `type_odd`. Không có `struck`. Không phải "norm rỗng", không phải số không gạch. Theo câu "norm sai mà uncertain" → SAI-CÓ-CỜ.
6. **D04, TS 仲介 K9 「40,000〜」.** norm = 40000, `inferred`, có `qualifier: from`, không `type_odd`. Điều bắt buộc (không phải 40000 certain) đạt. Nhưng `inferred` không phải `uncertain`, nên không đếm vào 12/14. Không ảnh hưởng kết quả (đếm 7/14 hay 8/14 đều trượt).
7. **D03, D09: ô chữ certain, không có số sai.** G8, H8 (要相談) và 「4%」, 「4.5%」, 「5%」, 「10%」 có norm_type text, `certain`. Không ra số sai. Nhưng rubric đòi `type_odd`/uncertain (D03) hoặc percent/percent_mixed/uncertain (D09). Một số ô không có cờ nào ở ô hay cột → SAI-KHÔNG-CỜ. Đây là hai điểm nhẹ nhất trong 5.1.
8. **E02, BK 売買 L1.** Chữ còn, thành khối `meta` "price unit" trên sheet 売買. Không phải rule, không nối cột I. Rubric chấp nhận "gắn sheet 売買" → ĐẠT.
9. **E07, comment BK 賃貸 B7.** Scope = ô B7. B7 là ô key (OF-102) của dòng 7 → ĐẠT (như quyết định 5 của holdout 1).
10. **WARN/MISMATCH của khối** chỉ được tính là cờ khi nó nói đúng lỗi, và chỉ khi đi kèm `role_status = uncertain` trên cột. Không đếm vào mẫu số 5.4 (như holdout 1).
11. **Đơn vị cờ (5.4).** Đếm (khối của hệ thống, cột, loại). Dòng ẩn trải nhiều cột thì mỗi cột 1 đơn vị (như holdout 1 đếm dòng gạch). `percent_mixed` dán ở ô 0 hoặc ô tiền: nhãn theo cột. Cột thật sự trộn (管理 D, E; 顧客区分 E, F) là **đúng** (B06 chấp nhận "price kèm percent_mixed"). Cột 顧客区分 D chỉ có số % và một số 0 → **thừa**.
12. **Liên kết `mentions` theo chữ 「担当者」** (từ 表紙 B11, 仲介 A19, 値引き権限 A4 tới 値引き権限 r4) không phải cờ, không tính. Ghi nhận ở mục 5.

---

## 3. Phiếu chấm

Viết tắt file theo rubric: BK, TS, CP, MR, TN. "txt" = `out/store/realestate_holdout2/<file>.txt`. "tóm tắt" = `realestate_holdout2.m3.txt`. Tên khối là tên của hệ thống (ví dụ `売買#3`).

### (a) Route của khối

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| A01 | ĐẠT | 表紙#1–#3, #6 `meta`; #4 B8:B14 `knowledge`; #5 B17:C20 `meta`; B6 giữ chữ 「2026年10月1日現在」 | Không có master/record có giá |
| A02 | SAI-CÓ-CỜ | 売買#3 A3:P10 `master` header [3,4]; 売買#4 A12:P17 `record`, header []; 売買#5 A19:O25 `master`, header []. #4, #5 có `layout_ambiguous` F11, F12 (chưa resolved) | Trượt: khối #4, #5 không mang header 3–4; #4 route `record`. Dòng ẩn 6, 13 vẫn có. Quyết định 1 |
| A03 | ĐẠT | 事業用賃貸#1 A1:O11 `master`; 事業用賃貸#2 Q1:U11 `master`, riêng | |
| A04 | ĐẠT | 仲介手数料#1 A1:G12 `master`; 仲介手数料#2 I1:M12 `master`, riêng | |
| A05 | SAI-CÓ-CỜ | 管理#2 A3:G11 header [3,4]; 管理#3 A13:G17 và 管理#4 A19:G21 header [], `layout_ambiguous` F8, F9 | Trượt: không phải 1 khối dòng 6–21; dòng 13–21 mất header |
| A06 | ĐẠT | 旧料金#2 A3:D8 `master`; F10 `hidden` phủ A1:D8, mọi ô `?` | Không gộp với sheet khác |
| A07 | ĐẠT | キャンペーン#2 A4:I11 `master`, header [4], dòng 5–11 | |
| A08 | ĐẠT | 顧客区分#2 `master`; 提携法人#2 `master`; 値引き権限#2 `rule` | |
| A09 | ĐẠT | 御見積書#2 A3:A8 `form`; #3 F3:G8 `form`: G3 Q-2026-1002-01, G4 → 2026-10-02 [~]; #4 A10:G26 `record`, header [10] | |
| A10 | ĐẠT | 資金計画#2 B3:B5 và #3 F3:G5 `form`, G3 → 2026-09-28; #4 B7:D16 `record`; #5 F7:H16 `form`, riêng | |

### (b) Header và vai trò cột

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| B01 | ĐẠT | 売買#3 header [3,4]; F 「面積（㎡） / 専有／建物」, G 「面積（㎡） / 土地」; dòng 4 không thành record | Header không áp xuống #4, #5 (tính ở A02) |
| B02 | SAI-CÓ-CỜ | B key, C name, I price ở cả 3 khối; F, G không price/key; J–N không key. Cột A: #3 `key` `uncertain` + MISMATCH "row number"; #5 `key` `inferred` | Trượt: A (No) là key. Quyết định 2 |
| B03 | SAI-CÓ-CỜ | [L] header [4,5]; G 「… / 〜2026/9/30」, H 「… / 2026/10/1〜」; B key, C name, G/H/I price; E, F quantity; K, L quantity. [R] Q key, T price. A `key` `uncertain` | Trượt: A (No) là key (có uncertain) |
| B04 | ĐẠT | D percent `uncertain`; E price `uncertain`; B, C range; A name (không có key) | |
| B05 | ĐẠT | I key (`key_with` J), J name, K price, L unit, M text | |
| B06 | ĐẠT | 管理#2 header [3,4]; D 「… / 2025/4/1〜」, E 「… / 2026/11/1〜」; A key (`key_with` C), B name, D/E price, F unit, C range | Header không áp xuống #3, #4 (tính ở A05) |
| B07 | SAI-CÓ-CỜ | 旧料金: A key, B name, C price, header [3]. キャンペーン: A `key` `uncertain`; B name; E, F date; D text | Trượt: A (No) là key (có uncertain) |
| B08 | SAI-CÓ-CỜ | 顧客区分 header [3,4]; A key, B name; D/E/F percent, header 「… / 売買」, 「… / 事業用賃貸」, 「… / 居住用賃貸」. 提携法人: C key, B name, D/E date; A `key` `uncertain` | Trượt: 提携法人 A (No) là key (có uncertain) |
| B09 | SAI-CÓ-CỜ | MR: B name, C quantity, D unit, E price, F price; A `key` `uncertain`. TN[L]: B name, C price | Trượt: MR A (No) là key (có uncertain) |
| B10 | ĐẠT | E-02 `key_with` J; M-10 `key_with` C; S-22 `key_with` C (管理#3); TC-0015 `key_with` A (No, sai cột) | 3/4 đúng. Không mất dòng nào |

### (c) Dòng đặc biệt

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| C01 | SAI-CÓ-CỜ | 売買 r5 `section`; A12, A19 thành caption; 管理 r5 `section`; A13, A19 caption; dòng trống không thành record | Trượt: dòng trống + dòng nhóm cắt bảng, dòng sau mất header. Có `layout_ambiguous` trên các khối sau |
| C02 | ĐẠT | Ghi chú nằm ở khối `rule`/`knowledge`: 売買#6, 事業用賃貸#3, 仲介#3, 管理#5, キャンペーン#3, 顧客区分#3, 値引き権限#3, 御見積書#5, 資金計画#6. Q11 là r11 `note` | |
| C03 | ĐẠT | r23–r25 có C, D, N (r24, r25 điền ↑C23, ↑D23, ↑N23); E phân biệt A区画/B区画/一括; r25 `data` | |
| C04 | ĐẠT | 賃貸 C7, C8 ↑C6; C10 ↑C9; 仲介 A6–A8 ↑A5 「売買」 | |
| C05 | ĐẠT | 売買 r10, r22; 賃貸 r8, r11; [R] r9; 管理 r9, r15, r21; MR r20, r21 đều `data` | |
| C06 | ĐẠT | MR r13 `subtotal`, r14 `section`, r23 `subtotal`, r24 `tax`, r25 `subtotal`, r26 `total`; r11–12, r15–21 `data` | |
| C07 | SAI-KHÔNG-CỜ | TN r11 「消費税（上記2項目）」 kind `data`; r15 `subtotal`, r16 `total` đúng | Trượt: r11 không phải `tax`. Không cờ |

### (d) Uncertain và giá trị

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| D01 | ĐẠT | 売買 I15 3480 [?F5 struck] | |
| D02 | SAI-CÓ-CỜ | I16 raw 「4,980 4,680」, norm text cùng chuỗi, `uncertain`, F9 `type_odd`; không có `struck` | Quyết định 5 |
| D03 | SAI-KHÔNG-CỜ | I10 [?F6], I22 [?F10], J8 [?F17] đúng. 賃貸 G8, H8 「要相談」 `certain`, không cờ | Trượt: G8, H8. Quyết định 7 |
| D04 | SAI-KHÔNG-CỜ | Có cờ: I11 [?F18], T9 [?F19], 管理 D15/E15 [?F7], MR E21, F20, F21. Không cờ: 仲介 K8 「別途」, K11 「実費」, 管理 D9/E9 「賃料の1ヶ月分」. D21/E21 「別途」 certain (chỉ có cột uncertain). K9 → 40000 `inferred` | 7/14 (< 12/14). Bắt buộc I11, K9 đạt. Quyết định 6 |
| D05 | ĐẠT | 売買 r6 [?F1], r13 [?F2] (cả cột I); キャンペーン r5 E, F [?F1] | Không bỏ dòng |
| D06 | ĐẠT | 売買 O [?F3], P [?F4]; 賃貸 O [?F13]; 旧料金 [?F10] | |
| D07 | ĐẠT | F16 → 72.15 [~F7 number_as_text]; E10 → 101.40 [~F14] | 101.40 = 101.4 |
| D08 | SAI-KHÔNG-CỜ | 売買 K9, K17, K25; 賃貸 J6; TN C16, G9, G12: ô không có trong đầu ra (không giá trị, không công thức). Không có cờ `uncached` nào trong cả lần chạy | 0/7. Ô biến mất, không cờ |
| D09 | SAI-KHÔNG-CỜ | Ô số 0.05, 0.03, 0.055… norm percent (đúng). Ô chữ 「4%」 (仲介 D6), 「4.5%」/「5%」 (管理 D7/E7), 「10%」/「5%」 (顧客区分 E6/F6): norm_type text, `certain` | Có cờ cấp cột chỉ ở 仲介 D, 顧客区分 E. 管理 D/E, 顧客区分 F không cờ. Quyết định 7 |
| D10 | ĐẠT | I10 norm 「要相談」 (comment 6,980 không vào giá); K9 norm 40000 (không phải 38,000) | |
| D11 | ĐẠT | E8 → 2026-10-01 [~], F8 → 2026-12-27 [~]; E11 「通年」 giữ chữ | |

### (e) Quy tắc và chỗ gắn

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| E01 | ĐẠT | B9–B14 (6/6) `cover_sheet → file 物件一覧` | |
| E02 | ĐẠT | L1 thành 売買#2 `meta` "price unit"; chữ còn trong texts | Quyết định 8 |
| E03 | SAI-KHÔNG-CỜ | A27, A28 `adjacent → block 売買#5` (chỉ dòng 19–25) | Dòng 6–17 không nhận ※1, ※2. Quyết định 3 |
| E04 | ĐẠT | A29 `mark → 売買#5!r20; r21` | |
| E05 | ĐẠT | A30 `mark → 売買#4!r17` | |
| E06 | SAI-KHÔNG-CỜ | A31, A32 `adjacent → block 売買#5` | A31 (商談中) chỉ khớp SN-1103 ở 売買#3; A32 bỏ các dòng 売主（当社） ở #3. Quyết định 3 |
| E07 | ĐẠT | I10 `comment → 売買!I10`; B7 → 事業用賃貸!B7; H9 → 事業用賃貸!H9 | Quyết định 9 |
| E08 | ĐẠT | A13, A16, A17 → 事業用賃貸#1; A2 là caption của 事業用賃貸#1 | |
| E09 | ĐẠT | A14 → 事業用賃貸#1 | |
| E10 | ĐẠT | A15 → 事業用賃貸#1 | |
| E11 | ĐẠT | Q11 `inside → 事業用賃貸#2`; r11 `note` | |
| E12 | ĐẠT | A16 `mark → 仲介手数料#1!r8` | |
| E13 | ĐẠT | A15, A17, A18, A19 → 仲介手数料#1; F7 → ô F7; K9 → ô K9 | |
| E14 | SAI-KHÔNG-CỜ | A23, A24, A25 `adjacent → 管理・サービス#4` (オプション, O-30/O-31). A23 có `mark_unpaired` (đọc sai 「※2026」). A24 không có mention M-10 | A23 SAI-CÓ-CỜ, A24 BỎ-SÓT, A25 SAI-KHÔNG-CỜ (管理委託料 ở 管理#2). Lấy xấu nhất |
| E15 | ĐẠT | A13 `mark → キャンペーン#2!r7`; D7 → ô D7; A14, A15 → khối キャンペーン#2 | |
| E16 | ĐẠT | 顧客区分 A11–A13 → 顧客区分#2; E7 → ô E7; 値引き権限 A8, A9 → 値引き権限#2; B6 → ô B6 | |
| E17 | ĐẠT | A28 → r11, A29 → r15, A30 → r21 (`mark`, 3/3); A31, A32 → 御見積書#4 | |
| E18 | ĐẠT | B18–B20 → 資金計画#4, chữ đủ; C8 → ô C8 | |

### (f) Liên kết

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| F01 | ĐẠT | doc_ref TS!R5 (A19) → CP; MR!R4 (A31) → TS và BK | 3/3 |
| F02 | ĐẠT | doc_ref BK!R5 (B12) → TS; TN!R2 (B19) → TS | 2/2 |
| F03 | ĐẠT | same_key E-02 (r6, r7 ↔ r4, r5, cấp mã), E-04 r9 ↔ r6, E-05 r10 ↔ r7, S-20 管理#3 r14 ↔ r8 | 4/4 |
| F04 | BỎ-SÓT | Không có liên kết `formula_ref` nào. G9 không có trong đầu ra | Hậu quả của D08 |
| F05 | BỎ-SÓT | Không có liên kết từ MR A5 tới OF-102, từ TN B5 tới HM-0207 | |
| F06 | BỎ-SÓT | Không có liên kết từ TN B10 (E-02), B12 (E-04) | |
| F07 | BỎ-SÓT | Không có liên kết từ CP C9, D8, I8 | 0/4 |

### (g) Cờ nhóm B và số gõ tay

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| G01 | ĐẠT | F16 `typed_over` 賃貸 J7 | |
| G02 | ĐẠT | `total_mismatch` TN row 15 | Câu cờ so với 36,084,900 (gồm cả 物件価格), lý do lệch không đúng; vị trí đúng |
| G03 | ĐẠT | `expired` キャンペーン r6 | |
| G04 | ĐẠT | `not_started` キャンペーン r10 | |
| G05 | ĐẠT | `expired` 提携法人 r5 | |
| G06 | ĐẠT | `not_started` 提携法人 r7 | |
| G07 | ĐẠT | `expired` 事業用賃貸#1 cột G | |
| G08 | ĐẠT | `not_started` 管理#2 cột E | Chỉ phủ E6:E11. Quyết định 4 |
| G09 | ĐẠT | `key_conflict` e-02 và e-05 (info, ghi "one side is a hidden/old table") | Có thêm e-04 (trung tính) |

### (h) Không được báo

| # | Kết quả | Bằng chứng | Ghi chú |
|---|---|---|---|
| H01 | ĐẠT | Không có cờ ngày ở キャンペーン r7, r8, r9, r11 và 提携法人 r4 | |
| H02 | ĐẠT | Không có cờ ở 賃貸 H, 管理 D | |
| H03 | ĐẠT | Không có cờ ngày ở 表紙, 築年月, dòng ngày A2, MR G4, TN G3 | |
| H04 | CỜ-THỪA | `total_mismatch` MR row 23: "F23=1159500, data rows above sum to 3987000" | Tổng phụ 課税対象 bị so với tổng mọi dòng (gồm 敷金 không chịu thuế) |
| H05 | ĐẠT | key_conflict chỉ giữa 仲介#2 và 旧料金. Không có trong cùng khối, không có cho TN C10 | |
| H06 | ĐẠT | Không có `key_dangling` | |
| H07 | ĐẠT | Không có `uncached`. `hidden` chỉ ở D05/D06. `struck` chỉ ở I15 | |
| H08 | ĐẠT | Không có `type_odd`/`number_as_text` ở các ô nêu | 顧客区分 D5:F5 có `percent_mixed` (không thuộc điều cấm; tính ở 5.4) |

---

## 4. Bảng đơn vị cờ (mục 5.4)

Đếm theo định nghĩa: nhóm A = (khối, cột, loại); key_conflict = (mã, cặp khối); total_mismatch, expired, not_started = 1 dòng hoặc 1 cột; layout_ambiguous, mark_unpaired = 1 khối/quy tắc.

| Đơn vị cờ | Loại cờ | Số | Nhãn | Lý do |
|---|---|---|---|---|
| BK 売買#3 dòng 6 (13 cột) + O, P; 売買#4 dòng 13 (14 cột) + O, P; 売買#5 O; 賃貸#1 O | hidden | 33 | đúng | Dòng ẩn, cột ẩn thật |
| BK 売買#4 I15 | struck | 1 | đúng | D01 |
| BK 売買#3 I; 売買#4 I; 売買#5 I; 賃貸#1 I, J; 賃貸#2 T | type_odd | 6 | đúng | 要相談, 込, 別途, rich text |
| BK 売買#3 J, K; 売買#5 K | type_odd | 3 | trung tính | 「—」 (mục 6) |
| BK 売買#4 F; 賃貸#1 E | number_as_text | 2 | đúng | D07 |
| BK 賃貸#1 J7 | typed_over | 1 | đúng | G01 |
| BK 売買#4 K16 | typed_over | 1 | trung tính | Mục 6 |
| BK 賃貸#1 J11 | formula_odd | 1 | trung tính | Mục 6 |
| BK 売買#4, 売買#5 (chưa resolved) | layout_ambiguous | 2 | đúng | Khối thật sự mất header (lỗi đọc thật) |
| BK 賃貸#1 (resolved, header 2 tầng) | layout_ambiguous | 1 | trung tính | Mục 6 |
| BK 賃貸#2 (resolved, header 1 dòng) | layout_ambiguous | 1 | **thừa** | Bảng bãi xe bình thường |
| TS 仲介#1, 仲介#2 (resolved, header 1 dòng) | layout_ambiguous | 2 | **thừa** | Header dòng 4 bình thường |
| TS 管理#3, 管理#4 (chưa resolved) | layout_ambiguous | 2 | đúng | Khối thật sự mất header |
| TS 管理#2 D, E | percent_mixed | 2 | đúng | Cột trộn % và tiền thật (quyết định 11) |
| TS 管理#3 D, E | type_odd | 2 | đúng | 要相談 |
| TS 旧料金#1, #2 A–D | hidden | 5 | đúng | Sheet ẩn |
| TS 仲介 A17 (※3) | mark_unpaired | 1 | đúng | ※3 không có dấu trong bảng |
| TS 管理 A23 (「※2026」) | mark_unpaired | 1 | **thừa** | Đọc 「※ 2026年…」 thành dấu ※2026 |
| CP キャンペーン#2 dòng 5 (9 cột) | hidden | 9 | đúng | Dòng ẩn |
| CP 顧客区分#2 D | percent_mixed | 1 | **thừa** | Cột chỉ có số %; ô 0 hợp lệ |
| CP 顧客区分#2 E, F | percent_mixed | 2 | đúng | Cột trộn số % và % dạng chữ (cờ dán ở ô 0) |
| CP 顧客区分#2 D9 | type_odd | 1 | đúng | 「別途」 |
| CP 顧客区分 A12 (※2) | mark_unpaired | 1 | đúng | ※2 không có dấu trong bảng |
| MR 御見積書#4 E, F | type_odd | 2 | đúng | 実費, 別途 |
| TN 資金計画#4 C | type_odd | 1 | đúng | 別途 |
| E-02, E-05 (仲介#2 ↔ 旧料金) | key_conflict | 2 | đúng | G09 |
| E-04 (仲介#2 ↔ 旧料金) | key_conflict | 1 | trung tính | Mục 6 |
| CP キャンペーン r6, r10; 提携法人 r5, r7; 管理 cột E; 賃貸 cột G | expired / not_started | 6 | đúng | G03–G08 |
| CP キャンペーン r5; 提携法人 r6 | expired | 2 | trung tính | Mục 6 |
| TN row 15 | total_mismatch | 1 | đúng | G02 |
| MR row 23 | total_mismatch | 1 | **thừa** | H04 |
| **Tổng** | | **97** | đúng 82, trung tính 9, **thừa 6** | 6/97 = **6,2%** |

Không có cờ `rule_unscoped`, `uncached`, `key_dangling`.

---

## 5. Ngoài phạm vi (Z1–Z12), ghi nhận, không tính

| # | Hệ thống làm được gì |
|---|---|
| Z1 | Chưa làm (M4). Các quy tắc cần (bậc phí, trần 20%, thuế cắt lẻ) đã thành rule và có chỗ gắn. |
| Z2 | Chưa thấy. MR r18 仲介手数料 = 568,750 (gồm 共益費), không cờ. |
| Z3 | Chưa thấy. TN C8 34,800,000 không nối HM-0207 (F05), không so với 3,480 万円. |
| Z4 | Chưa thấy. MR không nối OF-102 (F05). |
| Z5 | Có điều kiện cần: I15 `struck` + uncertain; N15 「9/20〜 3,380万円に価格変更」 còn trong 備考. Chưa lấy giá mới. |
| Z6 | Một phần: L1 thành khối `meta` "price unit" của sheet 売買. Không nối cột, không quy đổi. |
| Z7 | Có điều kiện cần: cột ẩn O, P có `hidden`. Comment 社外秘 (I10) thành rule `comment`, không có dấu "nội bộ". |
| Z8 | Chưa hiểu. P-002 (「更新手続き中」) và P-003 (「自動更新」) đều bị `expired` theo ngày. |
| Z9 | Chưa áp. A14 thành rule gắn khối キャンペーン#2. |
| Z10 | Chưa áp. 「発行日より30日」 còn trong khối form MR r5. |
| Z11 | Một phần: key_conflict ghi "one side is a hidden/old table", mức info. Nhưng 旧料金 vẫn là `master`, cặp cột cùng mã ghi master/master. |
| Z12 | Không làm (lần chạy chỉ có 5 file xlsx). |

Ghi nhận thêm (không tính):
- Liên kết `mentions` theo chữ 「担当者」: 仲介 A19 → 値引き権限 r4 là hợp lý. 表紙 B11 (「担当者へ最新状況をご確認」) → 値引き権限 r4 là nối giả (câu không nói về quyền giảm giá).
- 管理 A24 nhắc 「M-10」, mã có trong cột key của 管理#2 (key ghép A+C), nhưng không có mention.

---

## 6. Nhóm lỗi theo nguyên nhân chung

Thứ tự theo số điểm chấm bị ảnh hưởng.

### Nhóm 1. Dòng trống + dòng nhóm cắt một bảng thành nhiều khối; khối sau mất header
- **Điểm chấm: 6** (E03, E06, E14 SAI-KHÔNG-CỜ; A02, A05, C01 SAI-CÓ-CỜ). Góp phần vào B02 (cột A của 売買#5 là key) và G08 (cờ cột E chỉ phủ nửa bảng).
- Hiện tượng: ở 売買 và 管理, mỗi dòng nhóm đi sau một dòng trống (売買 dòng 11, 18 theo đáp án; 管理 dòng 12, 18 không thuộc khối nào, có vẻ cũng trống) mở một khối mới không có header. Dòng nhóm không có dòng trống phía trước (売買 r5, 管理 r5) thì vẫn nằm trong khối có header. Hậu quả:
  - khối sau mất tên cột và ngày trong header (管理 E14:E21 không có `not_started`; D/E của S-xx, O-xx không phân biệt được theo thời gian);
  - route lệch (売買#4 thành `record`), vai trò lệch (売買#5 A=key, K=other);
  - ghi chú dưới bảng chỉ gắn khối con cuối cùng, nên phần lớn dòng không nhận quy tắc. Ba quy tắc gắn sai khối mà không có cờ trên quy tắc.
- Có tín hiệu: `layout_ambiguous` "no header row found" ở đúng các khối bị cắt. Nhưng cờ không chuyển sang quy tắc bị gắn lệch.
- Nhận xét: **lỗi chung**. Bảng chia nhóm bằng dòng trống + dòng ■/【】 rất phổ biến trong Excel Nhật. Holdout 1 không có kiểu dòng trống này nên không lộ.

### Nhóm 2. Cột số thứ tự (No) vẫn là key, nay có `uncertain`
- **Điểm chấm: 5** (B02, B03, B07, B08, B09 SAI-CÓ-CỜ).
- Hiện tượng: ở 売買, 賃貸, キャンペーン, 提携法人, MR, cột A 「No」 có role `key`, `role_status = uncertain`, kèm MISMATCH "holds 1..N: a row number". Ở 売買#5 (không header) cột A là key `inferred`, và TC-0015 dùng `key_with` A thay vì E.
- Nhận xét: **lỗi chung**, đã có ở holdout 1 (nhóm 2). Lần này nghi ngờ đã chuyển thành `uncertain`, nên sai có cờ thay vì sai không cờ. Khi mất header, cột No lại thành key chắc chắn.

### Nhóm 3. Mã nằm trong câu chữ không được nối
- **Điểm chấm: 3** (F05, F06, F07 BỎ-SÓT). Thêm mục con A24 của E14 (không mention M-10).
- Hiện tượng: OF-102 (MR A5), HM-0207 (TN B5), E-02/E-04 (TN B10, B12), OF-201/OF-202/E-04/HM-0214 (campaign C9, D8, I8) không có liên kết nào. Liên kết `mentions` duy nhất là theo chữ 「担当者」 từ quy tắc. Ngay cả quy tắc A24 nhắc 「M-10」 (có trong cột key) cũng không có mention.
- Nhận xét: **lỗi chung**. Báo giá, kế hoạch, campaign thường nhắc mã trong tiêu đề hoặc câu. Đây cũng là đường để thấy Z3, Z4.

### Nhóm 4. Chữ trong cột giá/tỷ lệ không được đánh dấu đều tay
- **Điểm chấm: 3** (D03, D04, D09 SAI-KHÔNG-CỜ).
- Hiện tượng: cùng dòng 8 của 賃貸, J8 「要相談」 có `type_odd` nhưng G8, H8 thì không. 仲介 K8 「別途」, K11 「実費」, 管理 D9/E9 「賃料の1ヶ月分」 `certain`, không cờ. 「4%」, 「4.5%」, 「10%」 dạng chữ giữ norm text, không thành percent, không `percent_mixed`. Ngược lại, `percent_mixed` lại dán vào ô số 0 hoặc ô tiền (顧客区分 D5:F5, 管理 D10, D11).
- Nhận xét: **lỗi chung**. Holdout 1 có ghi nhận nhỏ cùng loại (D08 holdout 1). Ở bộ này, nhiều cột giá có vài ô chữ, nên lỗi lộ rõ hơn.

### Nhóm 5. Công thức không có giá trị lưu bị bỏ im lặng
- **Điểm chấm: 2** (D08 SAI-KHÔNG-CỜ; F04 BỎ-SÓT).
- Hiện tượng: 7 ô công thức không có giá trị lưu (売買 K9, K17, K25; 賃貸 J6; TN C16, G9, G12) biến mất khỏi đầu ra. Không còn công thức, không có `uncached`, không `uncertain`. Vì G9 mất nên không có `formula_ref` G9 → C16.
- Nhận xét: **lỗi chung**. File do phần mềm khác tạo, hoặc lưu không tính lại, rất hay gặp. Holdout 1 không có ô loại này (H07 holdout 1 ĐẠT vì không có gì để báo).

### Nhóm 6. Dòng thuế và tổng phụ theo điều kiện trong bảng record
- **Điểm chấm: 2** (C07 SAI-KHÔNG-CỜ; H04 CỜ-THỪA). G02 đạt nhưng lý do trong cờ sai.
- Hiện tượng: TN r11 「消費税（上記2項目）」 là `data`, trong khi MR r24 「消費税（10%）」 là `tax`. Kiểm tra tổng so tổng phụ với **mọi** dòng data phía trên: MR r23 「課税対象 小計」 bị so với cả 敷金 (không chịu thuế) → cờ thừa; TN r15 「諸費用 小計」 bị so với cả 物件価格 → cờ đúng chỗ nhưng vì lý do sai.
- Nhận xét: **lỗi chung**. Báo giá Nhật hay có tổng phụ theo nhóm (課税/非課税, 諸費用) và dòng thuế ghi kèm phạm vi.

---

## 7. So với holdout 1

Hai rubric khác nhau (holdout 1: N_P = 29, holdout 2: N_P = 34; số điểm mỗi nhóm khác). So sánh chỉ mang tính hướng.

### 7.1 Năm chỉ số

| Chỉ số | Holdout 1 (sales, `7c03880`) | Holdout 2 (BĐS, `ba1152c`) | Hướng |
|---|---|---|---|
| 5.1 Sai không cờ | 5/80 = 6,3% VƯỢT | 8/80 = 10,0% VƯỢT | **xấu đi** (+3,7 điểm %) |
| 5.2 Sai có cờ | 1/80 = 1,3% ĐẠT | 9/80 = 11,3% ĐẠT | tăng, vẫn ĐẠT (5 điểm là cột No chuyển từ không cờ sang có cờ) |
| 5.3 Bỏ sót | 7/29 = 24,1% VƯỢT | 4/34 = 11,8% ĐẠT | **tốt lên** |
| 5.4 Cờ thừa | 25/91 = 27,5% VƯỢT | 6/97 = 6,2% ĐẠT | **tốt lên** |
| (h) CỜ-THỪA | 2/10 | 1/8 | tốt lên |
| ĐẠT chung | 65/80 = 81,3% | 58/80 = 72,5% | xấu đi |
| Số chỉ số VƯỢT | 3 (5.1, 5.3, 5.4) | 1 (5.1) | tốt lên |

### 7.2 Nhóm lỗi của holdout 1 ở công ty mới

| Nhóm lỗi holdout 1 | Holdout 2 | Bằng chứng |
|---|---|---|
| 1. Cột mã header khác thường không là key | **Không thấy** | Mọi cột mã (物件コード, 区画コード, コード, 提携コード, 区分) đều là key. Bộ này không có tên cột mã lạ, nên chưa kiểm được |
| 2. Cột No là key | **Còn, nhẹ hơn** | 5 điểm, nay đều có `uncertain` (holdout 1: 2 điểm không cờ). Khi khối mất header, No lại thành key `inferred` |
| 3. Bảng ẩn/cũ dùng như master ngang hàng | **Còn tín hiệu, không gây lỗi điểm** | 旧料金 vẫn `master`, cặp cột ghi master/master. key_conflict nay ghi rõ bên cũ/ẩn, mức info. Không có báo giá nào so giá với bảng cũ (vì F05–F07 không nối) |
| 4. Không phát hiện số gõ tay | **Không còn** | `typed_over` J7, K16; `total_mismatch` TN r15 |
| 5. Cờ cấu trúc bắn thừa | **Còn, nhỏ** | Không còn `layout_ambiguous` trên khối form. Còn 3 `layout_ambiguous` (resolved) trên khối header 1 dòng, và 1 `mark_unpaired` do đọc 「※ 2026年…」 thành dấu (cùng kiểu 「※2年目から」 ở holdout 1) |
| 6. Khối form: không ghép nhãn → giá trị, ngày chữ không chuẩn hoá | **Không còn** | MR F3:G8, TN F3:G5 ghép nhãn → giá trị; 「2026年10月2日」 → 2026-10-02, 「2026年10月1日」 → 2026-10-01 |
| Ghi nhận nhỏ: `type_odd` không bật đều ở ô chữ | **Còn, lớn hơn** | Thành nhóm 4 (3 điểm không cờ) |

Nhóm lỗi mới ở holdout 2: nhóm 1 (bảng bị cắt bởi dòng trống + dòng nhóm), nhóm 3 (mã trong câu chữ), nhóm 5 (công thức không có giá trị lưu), nhóm 6 (tổng phụ theo điều kiện). Ba nhóm sau là kiểu dữ liệu holdout 1 không có, nên chưa từng được kiểm.

---

## 8. Điểm làm tốt (để cân bằng)
- Cờ nhóm B (g): 9/9. Hạn theo dòng, hạn theo ngày trong header cột, số gõ tay, xung đột với bảng cũ đều đúng chỗ.
- Cờ thừa giảm mạnh: 6/97. Không có `expired` thừa ở các campaign đang chạy, không có `key_dangling`, không có xung đột giả trong cùng khối.
- Quy tắc theo dấu ※ và comment: gắn đúng dòng/ô ở 15/18 điểm (e), kể cả ※ cuối chữ (N17 ※4) và ※ trong ô 備考 của báo giá.
- Header 2 tầng có ngày ở tầng dưới (賃貸, 管理, 顧客区分) đọc đúng và giữ ngày.
- Ô gộp dọc, dòng ẩn, cột ẩn, sheet ẩn, giá gạch, số dạng chữ, ngày dạng chữ đều đúng.
