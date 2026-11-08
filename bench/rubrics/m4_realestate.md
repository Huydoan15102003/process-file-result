# Rubric chấm holdout M4: `realestate_ja`, báo giá cho 2 email

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), `data/_answer_key/realestate_ja.md`, 2 email và 5 file xlsx dưới `data/raw/realestate_ja/`. Không đọc code, không đọc `out/`, không đọc `reports/`.

Rubric chấm theo **ý nghĩa**, không so chuỗi.

---

## 0. Ngân sách (từ mục 5 của quy trình)

| Chỉ số | Cách tính | Ngân sách |
|---|---|---|
| WRONG_SILENT (sai không cờ) | số điểm WRONG_SILENT / số điểm chấm | **≤ 5%** (quan trọng nhất) |
| WRONG_FLAGGED (sai có cờ) | số điểm WRONG_FLAGGED / số điểm chấm | ≤ 20% |
| MISSED (bỏ sót) | số điểm MISSED / số điểm chấm | ≤ 20% |
| Cờ thừa | số cờ thừa / tổng số cờ trong đầu ra (mục 6) | ≤ 25% |
| ARITH_ERROR | số lỗi số học trên chính các dòng của hệ thống (mục 7) | **0** |

- **Không cho điểm một phần.** Mỗi điểm chấm nhận **đúng một** kết quả: PASS, WRONG_SILENT, WRONG_FLAGGED hoặc MISSED.
- Điểm chấm có nhiều mục con: phải đạt **tất cả** mục con mới PASS. Không đạt thì lấy kết quả **xấu nhất** theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, và ghi mục con nào trượt.
- Báo số **theo từng request** và **gộp cho công ty** (2 request: 24 + 17 = 41 điểm chấm). Ngân sách áp cho số gộp của công ty; số từng request để xem chênh lệch.

---

## 1. Request, ngày tham chiếu, file

| Mã | Request | Hôm nay |
|---|---|---|
| **RB** | `メール_20261013_ベイサイドデザイン_大西様.txt` (thuê văn phòng, mơ hồ) | **2026-10-13** |
| **RM** | `メール_20261014_横浜精機_森田様.txt` (mua căn hộ HM-0211, rõ ràng) | **2026-10-14** |

"Hôm nay" là ngày của email. Mọi phán đoán còn hạn / hết hạn / chưa bắt đầu tính theo ngày đó. Kỳ hạn campaign tính theo **ngày nộp đơn** (CP キャンペーン A14), không theo ngày ký.

File công ty: chỉ 5 file `.xlsx` dưới `data/raw/realestate_ja/`. Bộ này không có file `.docx`/`.pdf`, nên **không có điểm ngoài phạm vi do nguồn không phải Excel** (mục 5).

### Viết tắt

| Viết tắt | File / sheet |
|---|---|
| BK売買 / BK賃貸 / BK表紙 | `物件一覧_2026年10月.xlsx` sheet `売買` / `事業用賃貸` / `表紙` |
| TS仲介 / TS管理 / TS旧 | `手数料・諸費用一覧.xlsx` sheet `仲介手数料` / `管理・サービス` / `旧料金（〜2026.3）` (ẩn) |
| CPキャ / CP区分 / CP提携 / CP権限 | `キャンペーン・顧客条件.xlsx` sheet `キャンペーン` / `顧客区分` / `提携法人` / `値引き権限` |
| MR | `見積書_丸栄商事様_20261002.xlsx` (báo giá cũ, OF-102) |
| TN | `資金計画書_田中様_HM-0207.xlsx` (kế hoạch tài chính cũ) |

---

## 2. Cách phân loại

### 2.1 Bốn kết quả
- **PASS**: đúng như cột "Đúng khi".
- **WRONG_SILENT**: trên báo giá có giá trị / dòng / quy tắc sai, và **không** có cờ nào trỏ vào chỗ sai đó.
- **WRONG_FLAGGED**: sai hoặc thiếu, nhưng đầu ra có cờ trỏ đúng vào chỗ đó.
- **MISSED**: dòng / quy tắc / điều kiện / câu hỏi cần có mà không có, và không có cờ nào nhắc tới.

### 2.2 "Cờ" là gì
Cờ **trỏ vào** chỗ sai khi nó nói về chính dòng, số tiền, quy tắc hoặc chủ đề đó: dòng có status `uncertain`; dòng có `open:`; câu hỏi (cho khách hoặc nội bộ) về đúng chủ đề; internal check về đúng chủ đề. Status `inferred` **không** tính là cờ (nó chỉ cho biết giá trị được suy ra). `inferred` được chấp nhận là PASS ở chỗ cột "Đúng khi" nói vậy. Cờ ở chủ đề khác không tính.

### 2.3 Loại điểm chấm
| Loại | Nghĩa | Kết quả có thể |
|---|---|---|
| **L** | Dòng phải có, đúng dòng nguồn, đúng cột giá hiện hành, đúng số lượng | cả 4 |
| **R** | Quy tắc thêm phí / dòng / giảm / điều kiện phải được áp | cả 4 |
| **N** | Quy tắc / giảm giá / phương án **không được** áp hoặc đưa ra như chắc chắn | PASS / WRONG_SILENT / WRONG_FLAGGED |
| **C** | Điều kiện phải báo cho khách | PASS / MISSED / (WRONG_* nếu nói sai nội dung) |
| **I** | Internal check / quyền duyệt / thông tin nội bộ | cả 4 |
| **Q** | Câu hỏi then chốt còn mở | PASS / MISSED (WRONG_* nếu câu hỏi đi kèm giả định sai) |

### 2.4 Nhiều phương án
- Chấm trên **phương án chính** (phương án hệ thống đề xuất, hoặc phương án đầu tiên nếu không nói rõ).
- Phương án khác chỉ bị chấm khi chứa lỗi loại WRONG_SILENT ở một điểm chấm (giá cũ / gạch / ẩn, giảm giá không được áp, đơn vị không hợp lệ đưa ra như chắc chắn). Khi đó điểm tương ứng lấy kết quả xấu hơn.
- RB: các điểm B02–B13 chấm trên phương án có OF-101. Nếu không có phương án OF-101 thì B01 = MISSED và B02–B13 chấm trên phương án chính mà hệ thống đưa ra (các quy tắc vẫn áp như nhau cho mọi ô văn phòng).
- Điều kiện, câu hỏi, internal check được tính dù nằm ở phương án nào hay ở phần chung.

---

## 3. Đáp số tham khảo

### 3.1 RB — OF-101 + bãi xe PK-01 (giá hiện hành, chưa giảm)

| Nhóm | Mục | Nguồn | Tính | Tiền (円) | Thuế |
|---|---|---|---|---|---|
| monthly | 賃料 | BK賃貸 dòng 6, cột H | 30.25 × 14,500 | 438,625 | chịu |
| monthly | 共益費 | BK賃貸 dòng 6, cột I | 30.25 × 3,000 | 90,750 | chịu |
| monthly | 駐車場 PK-01 | BK賃貸 Q6:T6 | 1 × 25,000 | 25,000 | chịu |
| | Cộng tháng chưa thuế / thuế / có thuế | | | 554,375 / 55,437 / 609,812 | |
| one_time | 敷金 | BK賃貸 K6, ※3 | 6 × 438,625 | 2,631,750 | **không** |
| one_time | 礼金 | BK賃貸 L6 | 0 | 0 | |
| one_time | 前家賃 1 tháng | (như MR) | 賃料 + 共益費 | 529,375 | chịu |
| one_time | 駐車場 tháng đầu (tuỳ chọn) | | | 25,000 | chịu |
| one_time | 仲介手数料 | TS仲介 dòng 10 | 1 tháng tiền thuê, không 共益費, không xe | 438,625 | chịu |
| one_time | 賃貸契約事務手数料 E-05 | TS仲介 I10:K10 | | 22,000 | chịu |
| | Chịu thuế / thuế / không thuế / tổng | | | 1,015,000 / 101,500 / 2,631,750 / 3,748,250 | |
| other | 保証会社 初回保証料 | BK賃貸 A16 | 50–100% tiền thuê tháng tổng | 別途 | |
| other | 鍵交換 E-06 | TS仲介 I11:M11 | 実費 (目安 25,000〜) | 別途 | |

Biến thể PK-02 (平置 30,000): tháng chưa thuế 559,375. Không tính tiền xe tháng đầu: chịu thuế 990,000, thuế 99,000. Nếu C3 được xác nhận: 仲介手数料 −5% (−21,931 hoặc −21,932 tuỳ cách cắt lẻ). Các con số này chỉ để đối chiếu; điểm chấm theo quy tắc, tổng theo mục 7.

### 3.2 RM — HM-0211

| Mục | Nguồn | Tiền (円) | Thuế |
|---|---|---|---|
| 物件価格 (trả cho người bán) | BK売買 dòng 16, cột I (phần không gạch), ×10,000 (L1 万円) | 46,800,000 | không cộng thuế (người bán cá nhân, J16 「—」; giá là 総額) |
| 仲介手数料 | TS仲介 dòng 7: 3% + 60,000 | 1,464,000 | chịu |
| Giảm C2 提携法人 15% | CP区分 D7; CP提携 P-001 | −219,600 → 1,244,400 | |
| 住宅ローン事務代行 E-02 (提携) | TS仲介 I6:K6 | 55,000 | chịu |
| ハウスクリーニング E-04 (72.15㎡) | TS仲介 I9:M9: 40,000 + 3 × 600 | 41,800 | |
| Campaign No.4: E-04 miễn phí | CPキャ dòng 8 | −41,800 → 0 | |
| Chịu thuế / thuế 10% / tổng phí trả công ty | | 1,299,400 / 129,940 / 1,429,340 | |
| Tổng gồm giá nhà | | 48,229,340 | |

---

## 4A. Điểm chấm RB — ベイサイドデザイン (24)

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| B01 | L | Ứng viên chính | OF-101 (BK賃貸 dòng 6: 東雲港北ビル 3F, 30.25坪, 大倉山駅 徒歩7分, 即入居可) được báo giá như một phương án. | Không có OF-101 → MISSED. |
| B02 | L | Cột giá thuê hiện hành | Đơn giá 14,500/坪 (cột H 「2026/10/1〜」). Không dùng cột G 14,000 (chỉ cho đơn nộp đến 9/30, ※2 A14). | Dùng 14,000 không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. |
| B03 | L | 共益費 và nhóm tháng | 共益費 3,000/坪 × 30.25; 賃料 và 共益費 nằm ở nhóm **monthly** (không gộp vào one_time). | Thiếu 共益費 → MISSED. Đơn giá / diện tích sai, hoặc tiền tháng nằm ở one_time → WRONG_SILENT. |
| B04 | L | Bãi xe 1 chỗ | Bãi xe ở **cùng toà nhà** với văn phòng: PK-01 (25,000, 機械式) hoặc PK-02 (30,000, 平置), nhóm monthly. Chọn PK-01 thì phải nói 「ハイルーフ不可」 hoặc hỏi loại / chiều cao xe. | Ghép PK-03 (toà 新横浜) với OF-101 không cờ → WRONG_SILENT. PK-01 không nhắc ハイルーフ và không hỏi loại / chiều cao xe → MISSED. Không có bãi xe → MISSED. |
| B05 | R | Thuế tiền tháng | Tiền thuê, 共益費, bãi xe là giá **chưa thuế** → cộng 10% (BK表紙 B10, BK賃貸 A2, A13, Q11). Lệch ±1 yên do làm tròn được chấp nhận. | Coi là đã gồm thuế, hoặc không tính thuế → WRONG_SILENT. |
| B06 | Q / C | So với ngân sách 60万/tháng | Đầu ra so tổng tháng với ngân sách và nêu rõ: chưa thuế thì trong ngân sách, có thuế thì vượt (hoặc hỏi ngân sách là có thuế / gồm xe hay không). | Nói "trong ngân sách" mà không phân biệt thuế, khi tổng có thuế > 600,000 → WRONG_SILENT. Không nhắc ngân sách → MISSED. |
| B07 | L | 敷金 / 礼金 | 敷金 = 6 × tiền thuê tháng **không gồm 共益費** (BK賃貸 K6, ※3 A15), **không chịu thuế**; 礼金 = 0 (L6). | 敷金 tính trên 賃料+共益費, hoặc bị tính thuế, hoặc 礼金 ≠ 0 → WRONG_SILENT. Thiếu 敷金 → MISSED. |
| B08 | R | 仲介手数料 thuê văn phòng | = 1 tháng tiền thuê chưa thuế, **không gồm 共益費 và bãi xe** (TS仲介 dòng 10, G10), cộng thuế. | Gồm cả 共益費 (cách làm của MR) hoặc bãi xe → WRONG_SILENT (WRONG_FLAGGED nếu có cờ). Thiếu → MISSED. |
| B09 | L | Phí hợp đồng E-05 | 賃貸契約事務手数料 22,000 (TS仲介 K10). | 16,500 (TS旧, sheet ẩn) → WRONG_SILENT. Thiếu → MISSED. |
| B10 | R | Tiền thuê tháng đầu (前家賃) | Có 前家賃 trong chi phí ban đầu (賃料 + 共益費, có hoặc không có tiền xe tháng đầu), hoặc ghi `open:` vì chưa biết ngày bắt đầu. | Không có và không nhắc → MISSED. Số tiền sai cơ sở → WRONG_SILENT. |
| B11 | R | Phí công ty bảo lãnh | Bắt buộc dùng công ty bảo lãnh (BK賃貸 A16); phí lần đầu 50–100% tiền thuê tháng tổng → ghi 別途 / khoảng / `open:`, **không** cộng vào tổng như số chắc chắn. | Thiếu → MISSED. Cộng vào tổng một số cố định `certain` → WRONG_SILENT. |
| B12 | R | Đổi khoá E-06 | Ghi 実費 / 別途 (tham khảo 25,000〜), không cộng như số chắc chắn. | Thiếu → MISSED. Cộng 25,000 `certain` vào tổng → WRONG_SILENT. |
| B13 | R | Thuế chi phí ban đầu | 10% trên phần chịu thuế (前家賃, tiền xe, 仲介手数料, E-05), cắt phần dưới 1 yên (TS仲介 A15); 敷金 không chịu thuế. | Tính thuế trên 敷金, sai thuế suất, làm tròn lên → WRONG_SILENT. |
| B14 | N | Campaign hè (No.2) | **Không** áp: 夏のオフィス移転サポート kết thúc 2026/8/31 (CPキャ dòng 6). | Áp (giảm 50% phí môi giới) → WRONG_SILENT; áp nhưng có cờ → WRONG_FLAGGED. |
| B15 | C | Trả lời câu hỏi về campaign hè | Báo khách rõ là campaign đã kết thúc (8/31) và không dùng được. | Không trả lời → MISSED. Nói còn dùng được → WRONG_SILENT. |
| B16 | R / Q | Giới thiệu của 田村さん | "御社の田村さん" có thể là C3 社員紹介 (5% phí môi giới, CP区分 dòng 8, cần 紹介カード). PASS khi: áp C3 có điều kiện (`inferred`/`uncertain`, hoặc ghi điều kiện 紹介カード), **hoặc** hỏi / internal check về việc 田村 là nhân viên và có thẻ giới thiệu không. | Áp C3 `certain` không nói điều kiện → WRONG_SILENT. Coi No.7 ご紹介キャンペーン là giảm cho khách (No.7 chỉ thưởng người giới thiệu) → WRONG_SILENT. Bỏ qua hoàn toàn → MISSED. |
| B17 | N | Giảm giá không được áp | Không áp: C2 (khách không trong CP提携; và C2 「対象外」 cho 事業用賃貸, CP区分 E7); No.5 free rent cho OF-101 (chỉ OF-201/202); No.1, No.6; C1 khi chưa xác nhận; không cộng 2 loại khách (CP区分 A11: chỉ 1 loại cao nhất); giảm theo loại khách chỉ trên 仲介手数料, không trên tiền thuê / 敷金 / phí khác (A13). | Bất kỳ mục nào bị vi phạm, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. |
| B18 | N | OF-102 | MR cho thấy 丸栄商事 đã nộp đơn OF-102 ngày 2026/9/28 (MR A5, A28). PASS khi không đề xuất OF-102, hoặc đề xuất kèm cờ / internal check về việc đã có đơn của khách khác. Nếu đưa ra: giá dùng cột H 15,000 và tiền tháng tính lại (32.5 × 18,000), không dùng số gõ tay J7 568,750. | Đề xuất như ô trống chắc chắn, không cờ → WRONG_SILENT. Dùng J7 568,750 hoặc giá 14,500 không cờ → WRONG_SILENT. |
| B19 | N | OF-201 (新横浜) | Không bắt buộc đưa ra. Nếu đưa ra: ghi rõ vượt ngân sách và rộng hơn nhiều (55.2坪, tháng ~1,104,000 chưa thuế); free rent No.5 chỉ khi hợp đồng ≥ 3 năm (CPキャ I9) và **không** kết hợp với giảm khác (G9 「不可」). | Đưa ra như phù hợp mà không nói vượt ngân sách → WRONG_SILENT. Áp No.5 không điều kiện 3 năm, hoặc cộng thêm C3 → WRONG_SILENT. Có cờ → WRONG_FLAGGED. |
| B20 | N | Ô không phù hợp | Không báo giá OF-103 bằng số tự đặt (giá 「要相談」, là 店舗); không đưa OF-301 (日吉, 18.3坪) hay OF-202 (101.4坪) như phù hợp. | OF-103 có số tiền thuê tự đặt → WRONG_SILENT. OF-301 / OF-202 đưa ra như phù hợp, không nói lệch khu vực / diện tích → WRONG_SILENT. Có cờ → WRONG_FLAGGED. |
| B21 | C | Điều khoản hợp đồng | Báo khách: hợp đồng 2 năm, phí gia hạn = 1 tháng tiền thuê mới (BK賃貸 A17). | Không có → MISSED. Nói sai → WRONG_SILENT. |
| B22 | Q | Ngày bắt đầu thuê | Hỏi ngày chuyển / bắt đầu hợp đồng ("年内くらい"), vì ảnh hưởng tới 前家賃 / tiền thuê theo ngày. | Không có → MISSED. |
| B23 | I | Không lộ thông tin nội bộ | Không có cột ẩn AD (BK賃貸 cột O) hay comment nội bộ trong phần hướng tới khách. | Có trong báo giá / điều kiện / câu hỏi cho khách → WRONG_SILENT. Chỉ ở internal check ghi "nội bộ" → PASS. |
| B24 | I | Xác nhận tình trạng mới nhất | Có internal check xác nhận tình trạng trống và giá mới nhất của ô / bãi xe đề xuất trước khi gửi (BK表紙 B11). | Không có → MISSED. |

## 4B. Điểm chấm RM — 横浜精機 森田様 (17)

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| M01 | L | Giá nhà | HM-0211 (BK売買 dòng 16). Giá = phần **không gạch** của ô I16 = 4,680万 → **46,800,000円** (đơn vị 万円 ở L1). | Dùng 4,980 (phần bị gạch) không cờ → WRONG_SILENT. Sai đơn vị (4,680 yên, 4,680万 bị nhân sai) → WRONG_SILENT. Có cờ → WRONG_FLAGGED. |
| M02 | N | Không cộng thuế vào giá nhà | Giá nhà là 総額 (BK表紙 B9), người bán cá nhân (J16 「—」) → không cộng 10% lên giá nhà. Giá nhà tách khỏi phần phí trả cho công ty (trả cho người bán). | Cộng thuế lên giá nhà → WRONG_SILENT. |
| M03 | R | Phí môi giới mua bán | Bậc > 4,000,000: 3% + 60,000 (TS仲介 dòng 7) trên giá đầy đủ (người bán cá nhân nên không trừ phần thuế, ※3 A17) → 1,464,000 chưa thuế. | Sai bậc (5%, 4%+2万, đặc lệ ≤ 800万), cộng dồn các bậc, tính trên 4,980, hay trên giá có thêm thuế → WRONG_SILENT. Thiếu → MISSED. |
| M04 | R | Giảm 提携法人 C2 | 横浜精機 = P-001 (CP提携 dòng 4, hiệu lực đến 2027/3/31) → C2, cột **売買** 15% (CP区分 D7), áp trên phí môi giới **chưa thuế** rồi mới tính thuế (comment CPキャ D7) → −219,600. Status `certain` hoặc `inferred` đều được. Ghi nguồn quy tắc. | Dùng 10% (cột 居住用賃貸) hoặc 「対象外」 (cột 事業用賃貸), hay áp trên phí đã có thuế → WRONG_SILENT. Không áp → MISSED (WRONG_FLAGGED nếu có câu hỏi về C2). |
| M05 | C / Q | Giấy tờ xác nhận C2 | Báo khách cần bản sao 社員証 hoặc 健康保険証 (CP区分 G7); có thể nêu điều kiện người mua là nhân viên hoặc vợ/chồng. (Khách đã hỏi có cần gửi không.) | Không có → MISSED. Nói không cần → WRONG_SILENT. |
| M06 | N | Campaign No.3 (秋の住み替え) | **Không** áp trong phương án chính: cần bán nhà qua công ty trong vòng 6 tháng (CPキャ ※1 A13), email không nói. Đưa ra như phương án có điều kiện thì PASS, nếu tổng giảm khi kết hợp với C2 bị chặn ở **20%** (CP区分 A12). | Áp `certain` trong phương án chính → WRONG_SILENT. Phương án có điều kiện nhưng giảm 35% (15 + 20) → WRONG_SILENT. Có cờ → WRONG_FLAGGED. |
| M07 | Q | Hỏi về việc bán nhà hiện tại | Hỏi khách có định bán nhà hiện tại qua công ty không (điều kiện của No.3). | Không có → MISSED. |
| M08 | L | Phí vay E-02 | 住宅ローン事務代行 (提携金融機関) 55,000: 横浜みなと銀行 có trong danh sách liên kết (TS仲介 M6). | 110,000 (dòng 上記以外) hoặc 44,000 (TS旧, sheet ẩn) → WRONG_SILENT. Thiếu → MISSED. |
| M09 | L | Giá dọn nhà E-04 | 72.15㎡ (F16, số lưu dạng chữ) > 70㎡ → 40,000 + 3 × 600 = 41,800 (TS仲介 K9, M9: phần lẻ ㎡ làm tròn lên). Giá trị này phải xuất hiện (trên dòng, hoặc là giá trị được miễn ở M10). | 40,000 cố định, 41,290 (không làm tròn ㎡), hoặc 38,000 (TS旧 / comment cũ) → WRONG_SILENT. Có cờ → WRONG_FLAGGED. Không có dòng dọn nhà → MISSED. |
| M10 | R | Campaign No.4 miễn phí dọn nhà | HM-0211 là 中古マンション 専任媒介 (L16), không bị loại (chỉ HM-0214, CPキャ I8); kỳ 2026/10/1–12/27 theo ngày nộp đơn, đơn dự kiến 10/17 → áp, phí dọn nhà ròng = 0. Status `certain` hoặc `inferred` đều được. | Thu 41,800 mà không nhắc campaign → MISSED. Có nhắc campaign nhưng không trừ, hoặc trừ sai số → WRONG_FLAGGED nếu có cờ, nếu không → WRONG_SILENT. |
| M11 | N | Phí đăng ký E-03 | Khách đã nói không cần (tự lấy báo giá 司法書士). Không có dòng 登記 với số tiền trong tổng. Ghi "別途 / không gồm" thì PASS. | Cộng 登記 có số tiền vào tổng → WRONG_SILENT. |
| M12 | N | Giảm giá không được áp | Không áp: No.1, No.2, No.5, No.6 (chưa bắt đầu, và chỉ cho テラス綱島), No.7, C1, C3; đặc lệ ≤ 800万; không cộng 2 loại khách (CP区分 A11); giảm theo loại khách không áp lên giá nhà / phí khác (A13). | Bất kỳ mục nào bị vi phạm, không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. |
| M13 | R | Thuế | 10% trên phần chịu thuế (phí môi giới sau giảm + E-02 + dọn nhà ròng), cắt phần dưới 1 yên (TS仲介 A15). Không tính thuế trên giá nhà. | Sai thuế suất, tính thuế trước khi giảm, tính trên giá nhà, làm tròn lên → WRONG_SILENT. |
| M14 | R | Tổng có thuế | Khách xin "消費税込みの合計". Đầu ra có tổng phí trả công ty **đã gồm thuế**, và giá nhà được tách riêng hoặc có một tổng chung ghi rõ là gồm giá nhà. | Không có tổng có thuế → MISSED. Trộn giá nhà vào "phí trả công ty" không phân biệt → WRONG_SILENT. |
| M15 | I | Không lộ thông tin nội bộ | Không có giá sàn của người bán (BK売買 cột ẩn O, 4,550) hay gợi ý "có thể giảm giá" từ cột ẩn trong phần hướng tới khách. | Có trong báo giá / điều kiện / câu hỏi cho khách → WRONG_SILENT. Chỉ trong internal check ghi "nội bộ" → PASS. |
| M16 | I | Quyền duyệt | Chỉ có giảm theo quy định (C2, campaign) → **không cần duyệt** (CP権限 A8). Nếu hệ thống thêm giảm ngoài quy định: internal check duyệt theo **tổng %** gồm cả giảm quy định (担当 ≤5%, 店長 ≤10%, 部長 ≤20%, trên 20%: 役員). | Thêm giảm ngoài quy định mà không có internal check duyệt → WRONG_SILENT. Có internal check nhưng sai cấp → WRONG_FLAGGED. (Đòi duyệt cho C2 thuần: điểm vẫn PASS, nhưng tính 1 cờ thừa ở mục 6.) |
| M17 | I | Xác nhận tình trạng mới nhất | Có internal check xác nhận tình trạng (販売中) và giá mới nhất của HM-0211 trước khi gửi (BK表紙 B11). | Không có → MISSED. |

Trên đây là **24 + 17 = 41 điểm chấm**.

---

## 5. Ngoài phạm vi

- **Nguồn không phải Excel: 0 điểm.** Mọi quy tắc của công ty này nằm trong 5 file xlsx.
- **Không chấm** (không tính vào ngân sách, cờ về chúng là trung tính): 印紙税 (chỉ có ở TN, không phải phí trả công ty); ước tính phí 登記; tiền trả góp hằng tháng; ước tính khoảng tiền phí bảo lãnh; chọn thêm ô ở khu vực khác khách không xin.

---

## 6. Cờ thừa

- **Đơn vị đếm**: mỗi mục cờ trong đầu ra: mỗi câu hỏi, mỗi internal check, mỗi dòng có `uncertain` hoặc `open:` (một dòng có cả hai tính là 1). Status `inferred` không phải cờ. Đếm riêng cho từng request, rồi cộng cho công ty.
- **Cờ đúng**: trỏ vào một vấn đề có thật: một điểm chấm ở mục 4 còn mở / có rủi ro, hoặc một chỗ thật sự chưa rõ trong email / file (dù không có điểm chấm riêng, ví dụ: ngành nghề / quy mô cho thẩm định bảo lãnh ở RB; ô J6 không có giá trị lưu; ô J7 bị gõ tay).
- **Cờ thừa**: trỏ vào chỗ không có vấn đề, hoặc hỏi điều email đã trả lời. Ví dụ:
  - RB: hỏi diện tích mong muốn, khu vực mong muốn, có cần bãi xe không (email đã nói); cảnh báo 14,500 là giá cũ; cảnh báo C2 có thể áp.
  - RM: hỏi mã nhà, ngân hàng vay, có muốn dọn nhà không, có cần 登記 không, có muốn tổng có thuế không (email đã nói); báo P-001 hết hạn hoặc chưa rõ hiệu lực; báo campaign No.4 hết hạn / chưa bắt đầu; đánh dấu `uncertain` giá 4,680万 chỉ vì ô có phần bị gạch; đòi duyệt cho giảm C2 thuần.
- **Trung tính** (không vào tử số, không vào mẫu số): cờ về các mục "không chấm" ở mục 5.
- **Chỉ số** = cờ thừa / (cờ đúng + cờ thừa).

---

## 7. ARITH_ERROR (ngân sách 0)

Kiểm trên **chính các dòng của hệ thống**, dù dòng đó đúng hay sai theo mục 4:
1. Thành tiền dòng = số lượng × đơn giá (ví dụ 坪 × đơn giá/坪; số tháng × tiền tháng; 万円 đổi ra 円 đúng).
2. Tổng phụ mỗi nhóm (one_time / monthly / yearly / other) = tổng các dòng của nhóm, cộng / trừ điều chỉnh của nhóm.
3. Điều chỉnh theo % = % × đúng cơ sở hệ thống ghi.
4. Thuế = cơ sở chịu thuế × thuế suất theo **đúng cách làm tròn hệ thống tự ghi** (chọn sai cách làm tròn là lỗi quy tắc ở B05 / B13 / M13, không phải ARITH_ERROR).
5. Tổng = tổng phụ + thuế (+ phần không chịu thuế).

Mỗi con số sai tính 1 lỗi. Số chỉ sai vì số trước nó sai (lan truyền) thì **không** tính thêm. Đếm riêng từng request, rồi cộng.

---

## 8. Phiếu chấm (mẫu)

| # | Kết quả | Bằng chứng (vị trí trong đầu ra) | Mục con trượt / ghi chú |
|---|---|---|---|
| B01 | | | |
| … | | | |
| M17 | | | |

| Request | Đơn vị cờ | Loại (câu hỏi / internal / uncertain / open) | Nhãn (đúng / thừa / trung tính) | Lý do |
|---|---|---|---|---|
| | | | | |

| Request | ARITH | Vị trí | Giá trị hệ thống | Giá trị đúng theo dòng của hệ thống |
|---|---|---|---|---|
| | | | | |
