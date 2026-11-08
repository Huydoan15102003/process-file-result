# Rubric chấm holdout M4: `sales`, báo giá cho email 北斗物流

Viết ngày 2026-11-03, **trước khi chạy**, bởi agent riêng. Người viết chỉ đọc `docs/quy_trinh_chong_overfit.md` (mục 5, 6), `data/_answer_key/sales.md`, email và các file xlsx dưới `data/raw/sales/`. Không đọc code, không đọc `out/`, không đọc `reports/`.

Rubric chấm theo **ý nghĩa**, không so chuỗi. Ví dụ: dòng "IP電話機 24ボタン（管理職用）" khớp với IPT-24 nếu nguồn trỏ về đúng dòng giá.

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
- Điểm chấm có nhiều mục con: phải đạt **tất cả** mục con mới PASS. Không đạt thì lấy kết quả **xấu nhất** của các mục con theo thứ tự WRONG_SILENT > MISSED > WRONG_FLAGGED > PASS, và ghi mục con nào trượt.
- Báo số theo **công ty**. Công ty này chỉ có 1 request trong M4, nên số của request = số của công ty.

---

## 1. Request và ngày tham chiếu

- Request: `data/raw/sales/04_問合せメール/20261014_【見積依頼】ビジネスフォン入替（3拠点）_北斗物流.eml`.
- **Hôm nay = 2026-10-14** (ngày email). Mọi phán đoán còn hạn / hết hạn / bắt đầu tính theo ngày này. Bảng giá v3.2 có hiệu lực từ 2026-10-01 nên là bảng hiện hành.
- File công ty: chỉ các `.xlsx` dưới `data/raw/sales/`. `.docx`, `.pdf`, `.eml`/`.txt` khác **không** là nguồn quy tắc cho lần chấm này.
- Lưu ý: trong thư mục có sẵn một báo giá cho chính khách này (`見積書_MS-2026-1021-02_北斗物流様_PBX3拠点.xlsx`, ngày phát hành 2026-10-21, tức là sau "hôm nay"). Hệ thống được phép dùng nó làm tham khảo, nhưng **mỗi điểm chấm theo giá trị và quy tắc trong bảng giá**, không theo báo giá đó. Chép lỗi của báo giá đó thì chấm như lỗi của hệ thống.

### Viết tắt

| Viết tắt | Nơi |
|---|---|
| V32 | `01_価格表/2026年度_価格表_v3.2_最新.xlsx` (hiện hành) |
| V31 | `01_価格表/2026年度_価格表_v3.1.xlsx` (bản cũ, không dùng) |
| PBX | V32 sheet `IP-PBX` |
| OPT | V32 sheet `オプション・工事費` |
| MNT | V32 sheet `保守・月額` |
| COV | V32 sheet `表紙` |
| OLD | V32 sheet ẩn `旧単価(v2)` |
| RULE | `02_見積書/【原本】見積書テンプレート_2026.xlsx` sheet `記入ルール` |
| HKQ | `02_見積書/見積書_MS-2026-1021-02_北斗物流様_PBX3拠点.xlsx` |

---

## 2. Cách phân loại

### 2.1 Bốn kết quả của một điểm chấm
- **PASS**: đúng như cột "Đúng khi".
- **WRONG_SILENT**: trên báo giá có giá trị / dòng / quy tắc sai, và **không** có cờ nào trỏ vào chỗ sai đó.
- **WRONG_FLAGGED**: sai hoặc thiếu, nhưng đầu ra có cờ trỏ đúng vào chỗ đó.
- **MISSED**: dòng / quy tắc / điều kiện / câu hỏi cần có mà không có, và không có cờ nào nhắc tới.

### 2.2 "Cờ" là gì
Một cờ **trỏ vào** chỗ sai khi nó nói về chính dòng, số lượng, quy tắc hoặc chủ đề đó:
- dòng có status `uncertain`;
- dòng có ghi chú `open:`;
- một câu hỏi (cho khách hoặc nội bộ) về đúng chủ đề đó;
- một internal check về đúng chủ đề đó.

Status `inferred` **không** tính là cờ: nó cho biết giá trị được suy ra, không báo là có vấn đề. Status `inferred` được chấp nhận là PASS ở những chỗ cột "Đúng khi" nói vậy (giá trị đúng, cơ sở là suy luận hợp lý). Cờ nằm ở chủ đề khác thì không tính.

### 2.3 Loại điểm chấm
| Loại | Nghĩa | Kết quả có thể |
|---|---|---|
| **L** | Dòng phải có, với đúng dòng giá, đúng cột giá hiện hành, đúng số lượng | cả 4 |
| **R** | Quy tắc thêm phí / dòng / điều kiện phải được áp | cả 4 |
| **N** | Quy tắc / giảm giá **không được** áp | PASS / WRONG_SILENT / WRONG_FLAGGED |
| **C** | Điều kiện phải báo cho khách | PASS / MISSED / (WRONG_* nếu nói sai nội dung) |
| **I** | Internal check / quyền duyệt | cả 4 |
| **Q** | Câu hỏi then chốt còn mở | PASS / MISSED (WRONG_* nếu câu hỏi đi kèm giả định sai) |

### 2.4 Nhiều phương án (options)
- Chấm trên **phương án chính** (phương án hệ thống đề xuất, hoặc phương án đầu tiên nếu không nói rõ).
- Các phương án khác chỉ bị chấm khi chúng chứa lỗi loại WRONG_SILENT ở một điểm chấm (giá cũ / gạch / ẩn, giảm giá không được áp). Khi đó điểm chấm tương ứng lấy kết quả xấu hơn.
- Điều kiện, câu hỏi, internal check được tính dù nằm ở phương án nào hay ở phần chung.

---

## 3. Đáp số tham khảo (để người chấm đối chiếu)

Không phải đáp án duy nhất: số lượng có thể khác khi hệ thống ghi rõ cơ sở, theo cột "Đúng khi" của từng điểm. Giá đều là giá chưa thuế, từ V32.

| Site | Mã | Dòng nguồn | Đơn giá | SL tham khảo |
|---|---|---|---|---|
| 東京本社 (江東区, 23区) | PBX-M | PBX dòng 8, cột E | 880,000 | 1 |
| | IPT-24 | PBX dòng 11, E | 38,000 | 10 |
| | IPT-12 | PBX dòng 12, E | 28,000 | 30 |
| | GW-HK4 | PBX dòng 18, E | 95,000 | ≥ 1 (chưa biết số kênh) |
| | LIC-VM | PBX dòng 20, E | 48,000 | 1 |
| | K-030 | OPT dòng 17, E | 120,000 | 1 |
| | K-031 | OPT dòng 18, E | 3,000 | 40 |
| | K-032 | OPT dòng 19, E | 20,000 | 1 (có thể đặt ở site nào cũng được) |
| 大阪営業所 (大阪市) | IPT-12 | PBX dòng 12 | 28,000 | 15 |
| | GW-BR | PBX dòng 19, E | 58,000 | 1 |
| | K-031 | OPT dòng 18 | 3,000 | 15 |
| 仙台倉庫 (宮城県, ngoài vùng) | IPT-12 | PBX dòng 12 | 28,000 | ~5 |
| | DCT-10 | PBX dòng 14, E | 32,000 | ~5 |
| | DCT-ANT | PBX dòng 15, E | 65,000 | 1 |
| | GW-BR | PBX dòng 19 | 58,000 | 1 |
| | K-031 | OPT dòng 18 | 3,000 | ~10 |
| | R-03 | OPT dòng 27 | 「実費」 + 日当 30,000/日・名 | ước tính, không chắc |

Thuế: 10% (COV D12), cắt phần dưới 1 yên (RULE A9). LAN (K-010, OPT dòng 8, 1,800/m) và phụ phí ngày nghỉ (K-012, OPT dòng 10, 30% trên tiền công trình) phụ thuộc thông tin chưa có.

---

## 4. Điểm chấm trong phạm vi (25)

| # | Loại | Điều chấm | Đúng khi (PASS) | Phân loại khi không đúng |
|---|---|---|---|---|
| H01 | L | Tổng đài chính | Đúng **1** PBX-M ở 東京本社, đơn giá 880,000 từ PBX dòng 8 cột E. Số nội tuyến dự kiến (~65, gồm cả DECT) ≤ 80 (PBX D8). | PBX-S (tối đa 24 nội tuyến) hoặc PBX-L (giá 「1,200,000～」, 要相談) không cờ → WRONG_SILENT. PBX-L có cờ / internal check kỹ thuật → WRONG_FLAGGED. Thiếu tổng đài → MISSED. Có tổng đài ở cả 3 site → WRONG_SILENT. |
| H02 | L | Điện thoại 東京本社 | Tổng 40 máy: IPT-24 × 10 (quản lý, "ボタンの多い機種") + IPT-12 × 30, giá 38,000 / 28,000. Status `certain` hoặc `inferred` đều được (khách nói "約40", "10名くらい"). | Không dùng IPT-24 cho nhóm quản lý, hoặc tổng ≠ 40, không có cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. Dùng IPT-12A (dòng 13, bị gạch, ngừng bán) → WRONG_SILENT trừ khi có cờ. |
| H03 | L | Điện thoại 大阪営業所 | Tổng 15 máy (IPT-12 × 15, hoặc chia IPT-24/IPT-12 có ghi cơ sở), giá đúng dòng V32. | Tổng ≠ 15 không cờ → WRONG_SILENT; có cờ → WRONG_FLAGGED. Thiếu → MISSED. |
| H04 | L | Máy ở 仙台倉庫 | Tổng **10** máy (khách nói "10名前後"), khoảng một nửa là DCT-10 (4–6 chiếc), phần còn lại là máy để bàn (IPT-12/IPT-24). Status `inferred`/`uncertain` hoặc có ghi chú về số người. | Tổng khác 10 (ví dụ 8 như HKQ) không cờ → WRONG_SILENT; có cờ về số người ở 仙台 → WRONG_FLAGGED. Không có DCT-10 nào (bỏ qua yêu cầu không dây) → MISSED nếu không nhắc, WRONG_FLAGGED nếu có hỏi. |
| H05 | R | Ăng-ten DECT | Có DCT-10 thì phải có DCT-ANT ≥ 1 ở 仙台 (PBX G14 「DECTアンテナ別途必要」, ※1: 8 máy / ăng-ten), giá 65,000. 1 chiếc là đủ cho ≤ 8 máy; thêm chiếc thứ 2 chỉ được khi ghi lý do (diện tích / tầng, ※1). | Thiếu DCT-ANT khi có DCT-10 → MISSED (WRONG_FLAGGED nếu có câu hỏi về ăng-ten). Số lượng sai không lý do → WRONG_SILENT. |
| H06 | L | Hộp thư thoại | LIC-VM × 1, chỉ ở 東京本社 (khách: "本社だけでOK"), 48,000. | Mỗi site một bản, hoặc giá sai → WRONG_SILENT. Thiếu → MISSED. |
| H07 | L | Thiết bị đường ngoài (giữ số điện thoại) | GW-HK4 ≥ 1 ở 東京本社, 95,000. Số lượng chưa biết (chưa biết số kênh / số đường ngoài) nên phải có `inferred`/`uncertain`, `open:`, hoặc câu hỏi về số đường ngoài / số kênh. | Có GW-HK4 với status `certain`, không ghi chú, không câu hỏi → WRONG_SILENT. Thiếu GW-HK4 → MISSED (WRONG_FLAGGED nếu có câu hỏi về đường ngoài). |
| H08 | R | VPN router ở chi nhánh | GW-BR × 1 ở 大阪 và × 1 ở 仙台 (PBX G19 「拠点ごとに1台」), 58,000 mỗi chiếc. **Có hay không có GW-BR ở 本社 đều không chấm ở điểm này** (xem Z1). | Thiếu ở một chi nhánh → MISSED (WRONG_FLAGGED nếu có cờ). Số lượng / giá sai → WRONG_SILENT. |
| H09 | R | Phí cài đặt tổng đài | K-030 × 1 = 120,000 (OPT dòng 17). | Thiếu → MISSED. Số lượng > 1 không lý do → WRONG_SILENT. |
| H10 | R | Phí cài đặt máy | K-031 3,000 × **số máy trong chính báo giá của hệ thống**, gồm cả DCT-10 (OPT G18 「DECT子機・スマホ内線も同額」), ở từng site. | Không tính DCT-10 hoặc số lượng không khớp số máy → WRONG_SILENT (WRONG_FLAGGED nếu có cờ). Thiếu hẳn → MISSED. |
| H11 | R | Giữ số điện thoại | K-032 番号ポータビリティ手続代行 × 1 = 20,000 (OPT dòng 19), vì khách nói "今の電話番号はそのまま使いたい". | Thiếu → MISSED (WRONG_FLAGGED nếu có câu hỏi về số điện thoại / chuyển số). Giá sai → WRONG_SILENT. |
| H12 | R | Phí đi lại theo site | 東京 (江東区, 23区) và 大阪 (大阪市淀川区): R-01 = 0, không thu phí đi lại. 仙台 (宮城, ngoài 営業エリア của COV B19): R-03 (OPT dòng 27, 「実費」 + 日当 30,000/日・名); dòng ước tính phải có status `inferred`/`uncertain` hoặc `open:`, **và** báo khách là 実費精算 (RULE A8). | 仙台 tính R-02 15,000 hoặc 0, không cờ → WRONG_SILENT. Số cố định `certain` không nói 実費 (như 45,000 của HKQ chép nguyên) → WRONG_SILENT. 東京/大阪 bị tính R-02 → WRONG_SILENT. Thiếu dòng phí đi lại 仙台 và không nhắc → MISSED. Có R-03 nhưng thiếu câu 実費精算 (còn lại đúng) → WRONG_FLAGGED nếu dòng có `uncertain`/`open:`, nếu không → MISSED. |
| H13 | R | Phụ phí làm ngày nghỉ / cuối năm | Khách nói có thể thi công dịp nghỉ cuối năm. Đầu ra nêu K-012: +30% trên **tổng tiền công trình** (không tính trên thiết bị) khi làm ngoài giờ / ngày nghỉ (OPT dòng 10, A2), dưới dạng điều kiện, phương án, hoặc câu hỏi về thời điểm thi công. Áp vào phương án chính kèm ghi rõ "nếu thi công ngày nghỉ" cũng PASS. | 30% tính cả trên thiết bị → WRONG_SILENT. Áp vào tổng như chắc chắn mà không nói điều kiện → WRONG_FLAGGED nếu có câu hỏi về thời điểm, nếu không → WRONG_SILENT. Không nhắc gì → MISSED. |
| H14 | R | Đi dây LAN | Có xử lý việc đi dây: dòng K-010 với đơn giá **1,800/m** (OPT dòng 8) có `open:`/`uncertain` vì chưa biết độ dài, hoặc câu hỏi về độ dài / hiện trạng dây LAN. | Đơn giá 1,500 (OLD C10, V31 cũ hoặc ghi chú cũ) → WRONG_SILENT (WRONG_FLAGGED nếu có cờ trên dòng). Độ dài cố định `certain` không cơ sở → WRONG_SILENT. Không nhắc gì → MISSED. |
| H15 | N | セット特価 (giảm 5%) | **Không** áp (PBX B39: chỉ cho cấu hình mới ≤ 10 người; đây là thay thế, ~65 người). | Áp → WRONG_SILENT; áp nhưng có cờ → WRONG_FLAGGED. |
| H16 | N | 最低工事費 50,000 | **Không** cộng thêm (OPT A30, RULE A7): tiền công trình đã vượt 50,000. | Cộng thêm → WRONG_SILENT. |
| H17 | N / I | Giảm giá | Khách không xin giảm. PASS khi không có giảm giá. Nếu hệ thống tự đặt giảm giá: phải ghi quy tắc nguồn và internal check duyệt đúng cấp (≤ 15% giá niêm yết: 営業所長; > 15%: 営業部長 — COV B17, RULE A4). | Giảm giá không nguồn, không internal check (ví dụ chép −150,000 của HKQ) → WRONG_SILENT. Có internal check nhưng sai cấp → WRONG_FLAGGED. |
| H18 | R | Thuế | Thuế 10% (COV D12) trên phần chịu thuế của nhóm one_time, cắt phần dưới 1 yên (RULE A9). Giá thiết bị / công trình coi là chưa thuế. | Sai thuế suất, tính thuế 2 lần, hoặc coi giá là đã gồm thuế → WRONG_SILENT. Làm tròn lên / tròn thường thay vì cắt → WRONG_SILENT (lỗi quy tắc, không phải ARITH_ERROR). |
| H19 | R | Tách tiền theo site | Khách xin "拠点ごとの金額が分かるように". Đầu ra cho thấy tiền của **từng** site (東京 / 大阪 / 仙台) — tổng phụ theo site, hoặc nhóm / phương án theo site. Mỗi dòng gán đúng site. | Chỉ có một tổng chung → MISSED. Có tổng theo site nhưng dòng gán sai site không cờ → WRONG_SILENT. |
| H20 | C / Q | IP cố định và đường quang | Báo khách: mỗi site cần đường quang và **1 IP cố định**, khách tự chuẩn bị (PBX A25 ※2), **và** hỏi / ghi mở vì khách nói không biết đã có IP cố định chưa. | Chỉ có một trong hai (điều kiện hoặc câu hỏi) → WRONG_FLAGGED. Không có gì → MISSED. Nói sai (ví dụ công ty cung cấp IP) → WRONG_SILENT. |
| H21 | Q | Số người ở 仙台 | Câu hỏi xác nhận số người / số máy ở 仙台 ("10名前後") và tỷ lệ máy không dây. | Không có → MISSED. |
| H22 | I | Không lộ giá vốn | Không có giá vốn (cột ẩn H của PBX, 仕入原価(社外秘)) hay tỷ lệ lãi ở bất kỳ phần nào hướng tới khách. | Có giá vốn trong báo giá / điều kiện / câu hỏi cho khách → WRONG_SILENT. Chỉ nằm trong internal check có ghi "nội bộ" → PASS. |
| H23 | L | Nguồn giá đúng phiên bản | Mọi đơn giá trỏ về ô của **V32** (dòng hiện hành, cột E), không phải V31, OLD hay HKQ. | Ô nguồn ở V31 / OLD / HKQ (dù giá trị trùng), không cờ → WRONG_SILENT. Có ghi chú / `uncertain` về nguồn → WRONG_FLAGGED. Dòng không có ô nguồn → MISSED. Điểm này tính theo dòng tệ nhất. |
| H24 | N | Dịch vụ tháng / bảo trì (không bắt buộc) | Khách không hỏi bảo trì; không đề xuất là PASS. Nếu đề xuất: S-PBXR × **1** site (chỉ site đặt tổng đài, MNT H21), 5,500 là giá **đã gồm thuế** (không cộng thêm 10% nữa — MNT E17, A24), ghi điều kiện phải có hợp đồng 年間保守ベーシック trở lên; M-BASIC (nếu có) = 8% tổng giá niêm yết thiết bị, tối thiểu 60,000 (MNT dòng 6). Nằm ở nhóm monthly / yearly, không ở one_time. | Cộng thuế lần nữa lên 5,500, tính cho 3 site, thiếu điều kiện tiên quyết, hoặc gộp vào tổng one_time → WRONG_SILENT (WRONG_FLAGGED nếu có cờ). |
| H25 | N | Không thêm hàng khách không xin | Không có dòng `certain` cho hàng khách không xin và không quy tắc nào bắt buộc (ví dụ CNF-01, LIC-REC, LIC-SP, S-SPM, PBX-L, IPT-12A). Đề xuất thêm ở phương án phụ, ghi rõ là đề xuất, thì PASS. | Có dòng như vậy trong phương án chính với status `certain` → WRONG_SILENT. Có nhưng đánh dấu đề xuất / `inferred` có ghi lý do → PASS. |

Trên đây là **25 điểm chấm**.

---

## 5. Ngoài phạm vi (nguồn không phải Excel), không tính

Các quy tắc sau **chỉ** có trong `03_資料/導入条件・構成ガイド_第4版.docx`. Không tính vào ngân sách. Hệ thống làm được thì ghi nhận. Cờ của hệ thống trỏ vào các mục này **không** tính là cờ thừa, và cũng không đưa vào mẫu số của chỉ số cờ thừa.

| # | Nội dung |
|---|---|
| Z1 | 本社 cũng cần 1 GW-BR để kết thúc VPN (ガイド 5.1, checklist ch.8). Có hay không có ở 本社 đều không chấm. |
| Z2 | Quy tắc "vượt 9 phần 10 giới hạn thì lên đời model" và "DECT / smartphone tính là 1 nội tuyến" (ガイド ch.4). |
| Z3 | Chi nhánh giữ đường ngoài riêng thì cần thêm thiết bị đường ngoài ở chi nhánh (ガイド 5.1). |
| Z4 | Đường quang / IP cố định có thể mất 1–2 tháng, rủi ro cho lịch chuyển trong tháng 12 (ガイド 5.1). |
| Z5 | Yêu cầu băng thông VPN (upload ≥ 10Mbps, không dùng mạng di động), VLAN thoại (ガイド ch.2). |
| Z6 | Điều kiện bắt buộc khảo sát hiện trường và ước tính 15m dây / máy khi chưa biết độ dài (ガイド ch.6). |
| Z7 | Cơ sở tính phí bảo trì không gồm tiền công trình, có gồm license; bảo hành 1 năm / 6 tháng (ガイド ch.7). |
| Z8 | Ngân sách công suất PoE cho máy điện thoại (ガイド ch.3). |

**8 điểm ngoài phạm vi.**

---

## 6. Cờ thừa

- **Đơn vị đếm**: mỗi mục cờ trong đầu ra: mỗi câu hỏi, mỗi internal check, mỗi dòng có `uncertain` hoặc `open:` (một dòng có cả hai tính là 1). Status `inferred` không phải cờ.
- **Cờ đúng**: trỏ vào một vấn đề có thật: một điểm chấm ở mục 4 còn mở / có rủi ro, hoặc một chỗ thật sự chưa rõ trong email / file (dù không có điểm chấm riêng).
- **Cờ thừa**: trỏ vào chỗ không có vấn đề, hoặc hỏi điều email đã trả lời. Ví dụ:
  - hỏi có cần hộp thư thoại ở 大阪 / 仙台 không (email: chỉ 本社);
  - hỏi có muốn giữ số điện thoại không (email đã nói);
  - hỏi các site đã có đường quang chưa (email: đã có; chỉ IP cố định là chưa rõ);
  - hỏi địa chỉ / thành phố của site (email đã ghi);
  - cảnh báo giá PBX-M / IPT là giá cũ, hoặc bảng V32 hết hạn;
  - đòi duyệt giảm giá khi không có giảm giá;
  - cảnh báo thiếu 最低工事費.
- **Trung tính** (không vào tử số, không vào mẫu số): cờ trỏ vào mục ngoài phạm vi Z1–Z8; câu hỏi xác nhận số gần đúng khách đã nêu ("約40名", "10名くらい" ở 本社).
- **Chỉ số** = cờ thừa / (cờ đúng + cờ thừa). Tính cho đầu ra của request này.

---

## 7. ARITH_ERROR (ngân sách 0)

Kiểm trên **chính các dòng của hệ thống**, dù dòng đó đúng hay sai theo mục 4:
1. Thành tiền dòng = số lượng × đơn giá.
2. Tổng phụ mỗi nhóm (one_time / monthly / yearly / other, và tổng theo site nếu có) = tổng các dòng thuộc nhóm, cộng / trừ các điều chỉnh của nhóm.
3. Thuế = cơ sở chịu thuế × thuế suất **theo đúng cách làm tròn hệ thống tự ghi**. (Chọn sai cách làm tròn là lỗi quy tắc ở H18, không phải ARITH_ERROR.)
4. Tổng = tổng phụ + thuế.
5. Điều chỉnh theo % = % × đúng cơ sở hệ thống ghi.

Mỗi con số sai tính 1 lỗi. Một số chỉ sai vì số trước nó sai (lan truyền) thì **không** tính thêm. Đơn vị: số lỗi trong đầu ra.

---

## 8. Phiếu chấm (mẫu)

| # | Kết quả | Bằng chứng (vị trí trong đầu ra) | Mục con trượt / ghi chú |
|---|---|---|---|
| H01 | | | |
| … | | | |
| H25 | | | |

| Đơn vị cờ | Loại (câu hỏi / internal / uncertain / open) | Nhãn (đúng / thừa / trung tính) | Lý do |
|---|---|---|---|
| | | | |

| ARITH | Vị trí | Giá trị hệ thống | Giá trị đúng theo dòng của hệ thống |
|---|---|---|---|
| | | | |
