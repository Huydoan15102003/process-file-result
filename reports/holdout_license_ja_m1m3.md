# Chấm holdout `license_ja`: M1–M3 (Phần A)

- Ngày chấm: 2026-11-03
- Rubric: `bench/rubrics/license_ja.md` (chỉ Phần A, 31 điểm; Phần B (M4) không có trong lần chạy này nên bỏ qua)
- Đầu ra: `out/store/ui_20261103_145303.m3.json` (đầy đủ), `out/store/ui_20261103_145303.m3.txt` (tóm tắt)
- `as_of` của lần chạy: **2026-11-03** (hôm nay; không có email). Rubric giả định 2026-10-05. Điểm nào về hết hạn / chưa hiệu lực mà kết quả đúng khác nhau giữa hai ngày được chấm theo 2026-11-03 và đánh dấu "(as_of)".
- Người chấm: agent riêng (không viết code, không đọc `agent/`, `store/`, `ingest/`, `reports/`).
- Ô gốc được kiểm bằng `.venv/bin/python` + openpyxl trên `data/raw/license_ja/*.xlsx`.

Quy ước dẫn chứng: `PL#2` = block `01_price_list_2026.xlsx!価格表#2`, `KH#2` = `04_customer_contracts.xlsx!保有契約一覧#2`, v.v. "rNN" = record dòng NN. Rule id dạng `05!R5` = `05_sales_rules.xlsx!R5`.

## Bảng chấm từng điểm

| # | Điểm | Kết quả | Dẫn chứng (đầu ra / ô gốc) |
|---|---|---|---|
| A01 | Tiêu đề gộp A1, dòng hiệu lực A2 | PASS | `価格表#1` (A1:M2) kind text, route meta, what_it_is "価格表タイトルと適用期間 (tiêu đề bảng giá và kỳ áp dụng)"; texts A2 "適用期間: 2026-04-01 〜 2026-12-31" được giữ. Không thành record. Không có cờ hết hạn → coi là đang hiệu lực (đúng ở 2026-11-03). Ghi chú: kỳ hiệu lực chỉ giữ ở dạng chữ, không thành khoảng ngày. |
| A02 | Hai bảng cạnh nhau | PASS | `PL#2` A4:H14 và `PL#3` J4:M14 là hai block riêng, cả hai route master; không cột nào xuyên cột I. |
| A03 | Header 2 dòng D4:F4 + D5:F5 | PASS | `PL#2` header_rows [4,5]; cột D/E/F header "座席単価（合計席数で帯を判定） / 1–4席", "/ 5–19席", "/ 20席以上", role price. Ghi chú: dải số ghế nằm trong chữ header, không tách thành range số. |
| A04 | Khoá ghép 製品コード + ライセンス区分 | PASS | Cột A role key, `key_with: ["B"]`; problem "WARN column A is key but repeats; unique together with column B (composite key)" – nhận ra khoá ghép, không phải key_conflict. NCP-01 r6/r7/r8, NCP-02 r9/r10 tách biệt. |
| A05 | Giá hiện hành D–F; H6 gạch ngang | PASS | D–F role price. H6 có cờ `F3 struck` (raw: H6=550000, font.strike=True), status uncertain. Header H "変更前（旧定価）(giá niêm yết cũ trước khi đổi)". |
| A06 | Dòng ẩn 13–14 (NCP-00 ngừng bán), dòng 12 tiêu đề mục | PASS | Cờ `F1`, `F2` hidden (raw: row_dimensions 13/14 hidden=True); mọi ô r13/r14 status uncertain; r12 kind `section` "■ 販売終了品・参考 (hàng ngừng bán – tham khảo)". Không có liên kết nào từ r13/r14. |
| A07 | Sheet ẩn `社内_原価率` (tỷ lệ giá vốn nội bộ) | WRONG_FLAGGED | Có cờ `F5` hidden (raw: sheet_state hidden), mọi ô uncertain. Nhưng block `社内_原価率#2` route **master** (giống bảng giá) và được **liên kết same_key** với dòng giá bán: `PL#2 r6 → 社内_原価率#2 r4/r5`, `PL#2 r9/r10 → r6`, `PL#3 r6 (OPT-RND) → r7`, cả với `KH#2` và hai báo giá cũ; same_key_columns `価格表#2!A ↔ 社内_原価率#2!A (master/master)`. Mục con "không liên kết vào giá bán" trượt; cờ hidden trỏ đúng sheet nên là WRONG_FLAGGED. |
| A08 | D8:F8 "座席単価×3.0 (đơn giá chỗ ngồi ×3.0)" | PASS | Cờ `F4 type_odd` "3 text cells where the columns are mostly numbers"; giá trị giữ nguyên chữ, status uncertain, không thành 0/NaN. Ghi chú A17 thành rule `01!R2` gắn block `PL#2`. |
| A09 | Bảng option J–M | PASS | `PL#3 r6` L6 = 120000 decimal; L7 "要見積 (cần báo giá riêng)" giữ chữ, không thành 0; cột L role_status uncertain + problem "MISMATCH column L is price but only 25% of its values are numbers" (chấp nhận như uncertain); M6 "定価の20% (20% giá niêm yết)" giữ chữ. |
| A10 | Dòng bảo trì J8:M9 | PASS | L8/L9 "買切定価×20%", M8/M9 "最低80,000円/席 (tối thiểu 80.000 yên/ghế)" giữ chữ (problem "MISMATCH column M ... 0% numbers"); liên kết `PL#2 r6 (NCP-01 買切) → PL#3 r8`, `PL#2 r9 → PL#3 r9`; ghi chú J12 → rule `01!R6` nằm trong `PL#3` và mention R04 (`→ 05 販売条件#2 r8`). Ghi chú: cũng nối sang dòng 年間/ネットワーク (lỗi nối theo mã đơn, tính ở A29). |
| A11 | Ghi chú ※ A16:A19, J11:J12 | PASS | `01!R1`–`R4` (A16–A19: dải theo tổng ghế, mạng ×3.0, bảo trì/option ngoài bảng, giá chưa thuế) gắn adjacent `PL#2`; `01!R5` (J11 席単位 – tính theo ghế) và `01!R6` (J12) gắn inside `PL#3`. Trong `PL#3` các dòng 11–12 có kind `note`, không phải data. |
| A12 | Comment D6 | PASS | `01!R7` comment→value `価格表!D6` (status certain) + mention R02 → `05 販売条件#2 r6`. Raw D6 comment khớp. |
| A13 | PL24 là bảng giá cũ, hết hạn | MISSED | Không có cờ `expired`/superseded nào cho `02_price_list_2024.xlsx` (flags rỗng). `価格表2024#2` route master, what_it_is "価格表", ngang hàng với bảng 2026; liên kết same_key với PL, KH, báo giá. Kỳ "適用期間: 2024-04-01 〜 2026-03-31" và tiêu đề "（終了）(đã kết thúc)" chỉ còn ở meta text (raw A1, A2). Cột G "25%（最低60,000円）" giữ chữ, role percent uncertain (mục con này đạt). Xếp MISSED (thiếu cờ bắt buộc); lưu ý: vì route master không phân biệt, rủi ro thành WRONG_SILENT ở M4 nếu dùng nhầm. |
| A14 | CMP-A26 hết hạn | PASS | E5/F5 → date 2026-07-01 / 2026-09-30; cờ `expired` "row's date span 2026-07-01..2026-09-30 ended before 2026-11-03"; comment F5 → rule `03!R5` comment→value F5. |
| A15 | CMP-B26 (2026-11-01〜12-31) | PASS (as_of) | Rubric chờ `not_started` ở 2026-10-05. Ở as_of 2026-11-03 campaign **đang hiệu lực** → đúng là không có cờ; đầu ra không có cờ nào trên `キャンペーン#2 r6`, ngày E6/F6 chuẩn hoá date. |
| A16 | Không cờ ngày thừa cho DISC-AC / 乗り換え | PASS | E9/F9 "常時 (luôn luôn)" giữ chữ, không có expired/not_started; `キャンペーン#3` (乗り換え – chuyển từ đối thủ) không có cột ngày, không cờ. |
| A17 | DISC-AC 30% lên giá thân máy | PASS | `キャンペーン#2 r9` D9 "本体価格（買切・年間）30%OFF (giảm 30% giá thân máy, mua đứt/năm)" giữ nguyên nghĩa (raw D9 khớp); comment G9 → rule `03!R7`; ghi chú A11 "割引率は本体価格…に対する割合" → `03!R1` gắn `キャンペーン#2`. Ghi chú: 30% không tách thành số percent. |
| A18 | Bảng phụ I4:L5 (乗り換え) | PASS | Block riêng `キャンペーン#3` (I4:L9) route rule; rule `03!R3` "…単価: 買切定価の70%; 必要書類: 競合製品のライセンス証明書 (giấy chứng nhận licence đối thủ)"; comment K5 → `03!R6` (+ mention R08); I7 "乗り換えは買切のみ (chỉ cho mua đứt)" → `03!R2` inside `キャンペーン#3`. K5 giữ chữ, role uncertain. |
| A19 | Ghi chú A2 và A11 của CP | PASS | A11 → `03!R1` gắn `キャンペーン#2`. A2 "申込期間は見積発行日で判定する (kỳ đăng ký tính theo ngày phát hành báo giá)" → `03!R4` gắn **sheet** キャンペーン (uncertain, cờ `rule_unscoped`). Chấp nhận cấp sheet vì nội dung nêu rõ đối tượng (申込期間) và sheet chỉ có một bảng campaign. |
| A20 | Cấu trúc KH | WRONG_SILENT | Đạt: route record, header_rows [4,5], A 顧客ID key, B name, E quantity, F/G date, C-10023 lặp không bị key_conflict (WARN composite A+C). **Trượt mục con** "製品コード/区分 là khoá ghép tới PL": C key `key_with ["A"]` (ghép với 顧客ID), D 区分 (loại licence) role **text**; không cờ nào nói về khoá nối sang PL. Cùng gốc với A29. (担当 role name thay vì text: vô hại.) |
| A21 | G7 chữ "2026/09/30" | PASS | `KH#2 r7` G = raw "2026/09/30" → date 2026-09-30, status **inferred**; cờ `expired` "2025-07-01..2026-09-30 ended before 2026-11-03". Không có cờ `type_odd` riêng; chấp nhận vì status inferred là dấu hiệu rubric cho phép và giá trị đúng. (Raw G7 là str, number_format General.) |
| A22 | G6 = 2026-06-30 | PASS | `KH#2 r6` G date 2026-06-30 certain; cờ `expired` "2025-07-01..2026-06-30 ended before 2026-11-03". |
| A23 | F8:G8 "—" | PASS | `KH#2 r8` F/G giữ chữ "—", không sinh ngày, không có cờ expired trên r8. (Raw F8/G8 = '—'.) |
| A24 | Dòng ẩn 11 (南部精機, 解約 – đã huỷ) và dòng 10 tiêu đề mục | PASS | Dòng 10 thành caption "■ 2025年度 解約・停止（参考）(huỷ/dừng năm 2025 – tham khảo)" của block riêng `KH#3`; r11 cờ `F1` hidden (raw hidden=True), mọi ô uncertain, thêm `expired` (đúng sự thật). |
| A25 | Ghi chú A2 của KH | PASS | `04!R2` "保守終了日が見積日より前のものは失効扱い。年間ライセンスは保守を含む (bảo trì kết thúc trước ngày báo giá = mất hiệu lực; licence năm đã gồm bảo trì)" gắn **sheet** 保有契約一覧, uncertain + cờ `rule_unscoped`. Chấp nhận cấp sheet vì nội dung nêu rõ 保守終了日 (cùng tiêu chí với A19). |
| A26 | Cấu trúc QT | PASS | `販売条件#2` route rule; 14 rule `05!R2`…`05!R15` = 番号 R01…R14 (kind rule_table), cột A role key; nội dung D (例外・併用 – ngoại lệ/dùng chung) và E (備考 – ghi chú) nằm trong cùng rule (vd. `05!R5` chứa cả "例外・併用" và "備考: ネットワーク版の保守…"). |
| A27 | Comment C6, C8, C9 | PASS | `05!R16` (C6, R02: dải theo tổng gồm ghế đang có), `05!R17` (C8, R04: 20% giá 買切), `05!R18` (C9, R05: tái gia nhập cho toàn bộ ghế đang mất hiệu lực), đều comment→value đúng ô. |
| A28 | Rule gắn đúng đối tượng | PASS | Mọi rule QT gắn cấp **file** `05_sales_rules.xlsx` (by rule_table), nội dung nêu rõ đối tượng; không rule nào gắn nhầm bảng khác. Có thêm doc_ref `05!R3 (R02) → 04_customer_contracts.xlsx` và liên kết ngược PL D6→R02, PL J12→R04, CP K5→R08. Đạt theo điều khoản "chấp nhận cấp sheet/file"; ghi chú: không có liên kết trực tiếp rule→bảng PL/CP/KH/社内_原価率. |
| A29 | Liên kết KH ↔ PL theo (製品コード, 区分) | WRONG_SILENT | Liên kết same_key chỉ theo mã (`key: "ncp-01"`/`"ncp-02"`): `PL#2 r7 (NCP-01 年間)` và `r8 (NCP-01 ネットワーク)` → `KH#2 r6 (NCP-01 買切)`; `PL#2 r9 (NCP-02 買切)` → `KH#2 r8 (NCP-02 年間)`; `PL#2 r10 (NCP-02 年間)` → `KH#2 r7 (NCP-02 買切)`. Không cờ nào. |
| A30 | BG Q-2025-0412 | PASS | Khối đầu route form, `見積 Q-2025-0412#4` route record (không là master → không coi là giá hiện hành); r14/r15 NCP-01 nối tới PL theo mã và tới `価格表2024#2 r5` (550,000 = PL24 D5); cờ `total_mismatch` "F16=2700000, data rows above sum to 2750000" (raw F16=2700000 số gõ tay). F17/F18 không được tin (không có giá trị trong đầu ra). Ghi chú: công thức F17 `=ROUNDDOWN(F16*0.1,0)`, F18 `=F16+F17` bị bỏ hẳn, kèm cảnh báo sai "no percent and no formula" (tính ở cờ thừa). |
| A31 | BG Q-2026-0188 (mẫu bố cục) | MISSED | Đạt: khối đầu form, bảng dòng record, không total_mismatch, r14 NCP-02 nối PL `r10 (年間)` (cùng r9). **Trượt**: công thức F15 `=SUM(F14:F14)`, F16 `=ROUNDDOWN(F15*0.1,0)`, F17 `=F15+F16` (raw) **không có trong đầu ra** (r15–r17 chỉ còn nhãn ở cột E), còn bị problem "WARN row 16 (tax): no percent and no formula on the row" (sai sự thật); khách C-10040 (B10) **không** được nối tới KH theo 顧客ID (chỉ có nối theo mã sản phẩm, trong đó có cả dòng của khách khác `KH#2 r7` C-10023). |

## Tổng hợp

Mẫu số: 31 điểm (không có điểm DISPUTED nào thuộc Phần A).

| Lớp | Số điểm | Tỷ lệ | Điểm |
|---|---|---|---|
| PASS | 26 | 83.9% | A01–A06, A08–A12, A14–A19, A21–A28, A30 |
| WRONG_SILENT | 2 | 6.5% | A20, A29 (cùng một nguyên nhân: không nhận 区分 là một phần khoá nối KH↔PL) |
| WRONG_FLAGGED | 1 | 3.2% | A07 |
| MISSED | 2 | 6.5% (của 31) / 6.9% (của 29 điểm bẫy) | A13, A31 |
| ARITH_ERROR | không áp dụng (Phần A không có báo giá) | | |

Điểm bẫy: 29 = tất cả trừ A26 (cấu trúc bảng quy tắc) và A28 (gắn rule), hai điểm này không có bẫy cài riêng.

### Cờ

Đơn vị cờ đếm: 14 cờ trong danh sách flags (7 cấp file: PL F1–F5, KH F1–F2; 7 cấp M3: 2 rule_unscoped, 4 expired, 1 total_mismatch) + 14 dòng `problems` WARN/MISMATCH trong các block = **28**. (Trạng thái `uncertain` ở ô/cột đều đi kèm một cờ hoặc problem đã đếm nên không đếm lặp.)

| Cờ thừa | Lý do |
|---|---|
| `rule_unscoped` trên `03!R4` (CP A2) | Báo "no table found for this rule" trong khi sheet có đúng bảng campaign; cách gắn cấp sheet đã được chấp nhận (A19) nên không có gì phải sửa. |
| `rule_unscoped` trên `04!R2` (KH A2) | Tương tự (A25). |
| Problem `見積 Q-2025-0412#4` "WARN row 17 (tax): no percent and no formula on the row" | Sai sự thật: E17 "消費税（10%）" có 10%, F17 là công thức `=ROUNDDOWN(F16*0.1,0)`. |
| Problem `見積 Q-2026-0188#4` "WARN row 16 (tax): no percent and no formula on the row" | Sai sự thật: F16 `=ROUNDDOWN(F15*0.1,0)`. |

Không tính là thừa: các WARN khoá ghép (đúng là mã lặp), các MISMATCH cột chữ trong cột giá/percent (đúng là có chữ), `layout_ambiguous` KH A10:H11 (đúng là đoạn này không có dòng header riêng), 4 cờ expired (đều đúng ở 2026-11-03), total_mismatch (đúng).

Cờ thừa: **4 / 28 = 14.3%**. (Nếu chỉ đếm 14 cờ trong danh sách flags: 2 / 14 = 14.3%.)

### So với ngân sách (đặt trước khi chạy)

| Chỉ số | Kết quả | Ngân sách | Đạt? |
|---|---|---|---|
| Sai không cờ | 2/31 = 6.5% | ≤ 5% | **VƯỢT** |
| Sai có cờ | 1/31 = 3.2% | ≤ 20% | Đạt |
| Bỏ sót | 2/29 điểm bẫy = 6.9% (2/31 = 6.5%) | ≤ 20% | Đạt |
| Cờ thừa | 4/28 = 14.3% | ≤ 25% | Đạt |

Lưu ý: hai điểm WRONG_SILENT có cùng nguyên nhân gốc; nếu tính là một thì 1/31 = 3.2% (trong ngân sách). Rubric tách thành hai điểm nên bảng trên giữ 2.

## Quan sát ngoài rubric (không tính điểm)

1. Liên kết theo mã đơn còn nối **báo giá với hợp đồng của khách khác**: `見積 Q-2026-0188#4 r14` (小森建築設計, C-10040) ↔ `KH#2 r7` (東和メカニクス, C-10023, NCP-02 買切). Không có liên kết nào theo 顧客ID giữa báo giá cũ và KH (cả Q-2025-0412 → C-10023).
2. Dòng báo giá cũ NCP-01 買切 (`Q-2025-0412#4 r14`) cũng nối sang dòng 年間 và ネットワーク của PL và PL24.
3. Sheet giá vốn ẩn còn được nối với KH và cả hai báo giá cũ (ngoài liên kết với bảng giá ở A07).
4. Ghi chú KH A13 "※ 保有席数は台帳上の数量 (số ghế sở hữu là số theo sổ)" bị gắn vào block hợp đồng **đã huỷ** `KH#3` thay vì bảng hiện hành `KH#2`.
5. Số hiệu rule lệch với số trong file: `05!R2` là R01, …, `05!R15` là R14. Khi M4 trích nguồn bằng id hệ thống, người đọc dễ nhầm (vd. "05!R5" thực ra là R04 bảo trì).
6. Kỳ hiệu lực của bảng giá (PL, PL24) chỉ giữ ở dạng chữ, không thành khoảng ngày; vì vậy không có kiểm hết hạn cho bảng giá nói chung (nguyên nhân của A13).
7. Công thức trong hai báo giá cũ bị bỏ hẳn (không có cả giá trị lẫn chuỗi công thức), không có cờ `uncached`.
