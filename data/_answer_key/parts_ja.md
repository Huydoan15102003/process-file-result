# Answer key: parts_ja (blind test dataset)

Fictional company: 霧島精密加工株式会社 (made-to-order machined and sheet-metal parts). We are the sales desk answering three customer emails. Prices are JPY excl. tax unless noted. Source files are in `data/raw/parts_ja/`.

## 0. Global rules used for all three quotes

- Quote date = email date. Validity = 30 days from quote date (見積・受注条件 B4).
- Tax = 10% of the excl.-tax total, rounded down to the yen. Every amount line is rounded down to the yen.
- Standard unit price = 単価表_現行 (2026-04-01 revision). The 旧2025 sheet, the struck-through column H and the hidden row/sheet traps are handled as stated below.
- Band = lower-bound rule (100 pcs = 100-499; 500 pcs = 500+).
- Contract price (得意先別契約単価) beats the standard price only if same customer code, same part no., band, material, and valid on the quote date.
- Material surcharge = standard unit x qty x the % of the email month (2026-10: SUS304 4.5, SPCC 2.0, A5052 3.0). Not applied to contract prices. 2026-11 row is not used.
- Express surcharge = % of the basic amount (unit x qty), per lead-time band.
- Shipping = one charge per order, by total weight (<=5 kg 1,500; <=20 kg 2,800; <=50 kg 4,500; >50 kg 別途見積).
- Plating minimum: 1 processing lot = same order, same part, same material. Minimum applies only if unit x qty is below 25,000.
- Mill sheet: 3,300 per part. Tooling/jig: once per new part (BR 180,000; ST 120,000; CV 150,000), waived for repeat orders of the same part number.

## 1. Email 1 (mail_01.txt): 栄輝電装株式会社, new customer, 2026-10-05

Request: 2 new parts (EK-01 bracket, EK-02 stay), SUS304, 120 pcs each, nickel plating, mill sheet for both, normal lead time, asks for validity, payment terms and first-time tooling treatment.

Correct quotation (JPY excl. tax):

| # | Line | Amount (JPY, excl. tax) | Source (file › sheet!cell) | Why |
|---|---|---:|---|---|
| 1 | ブラケット（新規・EK-01） / SUS304 / 120個 × 1,420円（100-499帯・標準単価） | 170,400 | 標準単価表.xlsx › 単価表_現行!F6 | 新規得意先・契約なし。標準単価の100-499帯（120個） |
| 2 | 材料サーチャージ 2026-10 SUS304 4.5% | 7,668 | 材料サーチャージ.xlsx › 月別サーチャージ!B7 | 標準単価の基本金額に対する対象月の率（切捨て）。契約単価は対象外 |
| 3 | メッキ 90円×120個=10,800円 → 最低ロット料金 | 25,000 | 表面処理・付帯費用.xlsx › 表面処理!D5 | 単価×数量が最低ロット料金を下回るため最低額 |
| 4 | 型・治具費（ブラケット・新規部品1件） | 180,000 | 表面処理・付帯費用.xlsx › 付帯費用!C10 | 新規部品。1回限り |
| 5 | ミルシート発行料（1品目） | 3,300 | 表面処理・付帯費用.xlsx › 付帯費用!C4 | 希望あり |
| 6 | ステー（新規・EK-02） / SUS304 / 120個 × 1,640円（100-499帯・標準単価） | 196,800 | 標準単価表.xlsx › 単価表_現行!F7 | 新規得意先・契約なし。標準単価の100-499帯（120個） |
| 7 | 材料サーチャージ 2026-10 SUS304 4.5% | 8,856 | 材料サーチャージ.xlsx › 月別サーチャージ!B7 | 標準単価の基本金額に対する対象月の率（切捨て）。契約単価は対象外 |
| 8 | メッキ 90円×120個=10,800円 → 最低ロット料金 | 25,000 | 表面処理・付帯費用.xlsx › 表面処理!D5 | 単価×数量が最低ロット料金を下回るため最低額 |
| 9 | 型・治具費（ステー・新規部品1件） | 120,000 | 表面処理・付帯費用.xlsx › 付帯費用!C11 | 新規部品。1回限り |
| 10 | ミルシート発行料（1品目） | 3,300 | 表面処理・付帯費用.xlsx › 付帯費用!C4 | 希望あり |
| 11 | 送料（合計 42kg・20kg超〜50kg・1回） | 4,500 | 見積・受注条件.xlsx › 条件!K6 | 注文全体の重量で判定 |

- Subtotal excl. tax: **744,824**
- Tax 10%: **74,482**
- Total incl. tax: **819,306**
- Total weight: 42 kg (18 kg + 24 kg) → shipping band 20-50 kg.
- Quote valid until 2026-11-04 (30 days from 2026-10-05).

Rules that APPLY:

- 標準単価 BR/SUS304 and ST/SUS304 at 100-499 band: 標準単価表.xlsx › 単価表_現行!F6, 標準単価表.xlsx › 単価表_現行!F7.
- Material surcharge for 2026-10 SUS304 4.5%: 材料サーチャージ.xlsx › 月別サーチャージ!B7 (list price, so applies).
- Plating: 表面処理・付帯費用.xlsx › 表面処理!C5 = 90 yen/pc x 120 = 10,800, below the 25,000 minimum, so 25,000 per part. Min cell 表面処理・付帯費用.xlsx › 表面処理!D5.
- Tooling: 表面処理・付帯費用.xlsx › 付帯費用!C10 (180,000) and 表面処理・付帯費用.xlsx › 付帯費用!C11 (120,000). Both parts are new part numbers, so both are charged.
- Mill sheet 3,300 per part: 表面処理・付帯費用.xlsx › 付帯費用!C4.
- Normal lead time: no express surcharge (見積・受注条件.xlsx › 条件!G4 = 0%).
- Shipping: 42 kg → 見積・受注条件.xlsx › 条件!K6.

Rules that must NOT apply:

- 旧2025 sheet (標準単価表.xlsx › 単価表_旧2025): older prices, expired 2026-03-31. Not used.
- Struck-through old 500+ prices in column H (e.g. 標準単価表.xlsx › 単価表_現行!H6): not used; band is 100-499 anyway.
- 得意先別契約単価: no contract for this new customer (not in 得意先一覧). Do not apply any other customer's contract.
- Hidden draft rates in _計算用(旧) (4.0 for SUS304 in 2026-10): not used. The 2026-11 surcharge row (5.0%) is not used.
- Express surcharge: not applicable (normal lead time).
- 「別途見積」 cells: none needed (SUS304 100-499 is a number).

Conditions to tell the customer:

- Prices valid to 2026-11-04. Tax 10% added on the total.
- Material surcharge 4.5% (October index) is included in the quoted amount; it changes monthly.
- Plating minimum 25,000 per part applies because of the 120-pc lot.
- Tooling/jig (180,000 bracket, 120,000 stay) is one-time for new parts; repeat orders of the same part number do not pay it again.
- Mill sheet included as requested; standard lead time (15 business days or more) applies; shipping is one shipment at the weight band, shown above.
- Confirm that the drawings EK-01 and EK-02 are final; the price is firm only after drawing confirmation.
- Payment terms and new-customer credit check are needed before order acceptance.

Internal checks:

- Band check: 120 pcs is in 100-499, not 10-99.
- Confirm both parts get a separate minimum plating charge (min applies per part, not per combined order).
- Confirm the surcharge month is 2026-10 (email date), not 2026-11.
- Confirm shipping weight 42 kg is under 50 kg (no 別途見積).
- Confirm no contract row is applied (customer not registered).

Questions to ask:

- Drawing numbers EK-01/EK-02: is 'ニッケルメッキ' the standard メッキ process? Thickness spec?
- Requested delivery date and destination (for shipping).
- Payment terms and new-customer credit information.
- Whether the first-time tooling should be quoted as a separate line or included.

## 2. Email 2 (mail_02.txt): 青嶺メカトロ株式会社 (C-0420), repeat, 2026-10-20

Request: re-order TH-3310 bracket, SUS304, 300 pcs, no plating, no tooling (same part number), express delivery (10 business days), price at contract.

Correct quotation (JPY excl. tax):

| # | Line | Amount (JPY, excl. tax) | Source (file › sheet!cell) | Why |
|---|---|---:|---|---|
| 1 | ブラケット TH-3310（再発注） / SUS304 / 300個 × 1,300円（100-499帯・契約単価） | 390,000 | 得意先別契約単価.xlsx › 契約単価!G7 | 得意先契約単価（有効期間内・同一得意先）が標準単価を上書き。期限切れ行は不使用。サーチャージ対象外 |
| 2 | 特急割増 15%（基本金額に対して） | 58,500 | 見積・受注条件.xlsx › 条件!G5 | 希望納期10営業日→特急区分 |
| 3 | 送料（合計 36kg・20kg超〜50kg・1回） | 4,500 | 見積・受注条件.xlsx › 条件!K6 | 注文全体の重量で判定 |

- Subtotal excl. tax: **453,000**
- Tax 10%: **45,300**
- Total incl. tax: **498,300**
- Total weight: 36 kg → shipping 20-50 kg band.
- Quote valid until 2026-11-19 (30 days from 2026-10-20).

Rules that APPLY:
- Contract price 100-499 for C-0420 / TH-3310 / BR / SUS304 valid 2026-10-01 .. 2027-03-31: 得意先別契約単価.xlsx › 契約単価!G7 (1,300). It overrides the standard 1,420.
- Express: requested 10 business days = 特急 band (10-14) → +15% on the basic amount (条件 G5).
- Shipping 36 kg → 4,500 per shipment.

Rules that must NOT apply:
- Standard price 標準単価表.xlsx › 単価表_現行!F6 (1,420): overridden by the contract.
- Expired contract row for 100-499 at 1,250 (得意先別契約単価.xlsx › 契約単価!G13, valid to 2026-06-30): not used.
- Expired 1-9 row at 1,600 (得意先別契約単価.xlsx › 契約単価!G14, valid to 2026-03-31): not used.
- 10-99 contract at 1,700 (G6) and 500+ at 1,120 (G8): wrong bands for 300 pcs.
- C-0875 東雲鋼材工業 contract for the same TH-3310 part number at 1,100 (G10): different customer, not used.
- Material surcharge: NOT applied (contract prices are excluded, 見積・受注条件.xlsx › 条件!B7 note).
- Tooling/jig: waived (repeat order of the same part number; comment on 表面処理・付帯費用.xlsx › 付帯費用!C10).
- Plating and mill sheet: not requested.

Conditions to tell the customer:
- Contract unit price 1,300 for 100-499 applies (valid to 2027-03-31). Material surcharge not applied to contract prices.
- Express delivery (10 business days) carries +15% on the basic amount; delivery date depends on production capacity (must be confirmed internally).
- Tooling not charged (same part number).
- Shipping 4,500 per shipment (one shipment).
- Quote valid until 2026-11-19; tax 10% added.

Internal checks:
- Contract key matches all five fields and the quote date (2026-10-20 is inside the 2026-10-01 start).
- Expired rows excluded. Other customer's row excluded.
- Express band chosen from requested days (10 = 特急, not 最短).
- Tooling waiver is by part number, not customer.
- Confirm the 10 business day lead time with production before quoting.

Questions to ask:
- Can production deliver 300 pcs in 10 business days? If not, offer 最短 (5-9 days, +30%) or normal.
- Is the drawing unchanged from the last order (Q-2026-0712)?
- Purchase order number and delivery address.

## 3. Email 3 (mail_03.txt): 北洲工機株式会社, new customer, drawing to follow, 2026-10-28

Request: cover part (CV), drawing to follow, SPCC and A5052, lots of 50 and 600 pcs. Indicative (概算) prices only. No plating, no mill sheet. Weight unknown.

Correct indicative quotation (price matrix, JPY excl. tax, before tooling and shipping):

| Material | Qty | Band | Standard unit price | Basic amount | Material surcharge (2026-10) | Sub-total | Source (unit price) |
|---|---:|---|---:|---:|---:|---:|---|
| SPCC | 50 | 10-99 | 1,350 | 67,500 | 1,350 (2.0%) | 68,850 | 標準単価表.xlsx › 単価表_現行!E14 |
| SPCC | 600 | 500+ | 940 | 564,000 | 11,280 (2.0%) | 575,280 | 標準単価表.xlsx › 単価表_現行!G14 |
| A5052 | 50 | 10-99 | 1,790 | 89,500 | 2,685 (3.0%) | 92,185 | 標準単価表.xlsx › 単価表_現行!E19 |
| A5052 | 600 | 500+ | 1,260 | 756,000 | 22,680 (3.0%) | 778,680 | 標準単価表.xlsx › 単価表_現行!G19 |

- Tooling/jig for CV (one-time, 表面処理・付帯費用.xlsx › 付帯費用!C12): 150,000. Charged once per new part. Whether SPCC and A5052 need separate tooling is a question (see below); if one part, one charge.
- Shipping: 別途見積 (weight unknown; drawing to follow).
- Quote is indicative (概算). Valid 30 days from 2026-10-28, i.e. until 2026-11-27, but must be confirmed when the drawing arrives.

Rules that APPLY:
- Hidden row 標準単価表.xlsx › 単価表_現行!E19 (CV/A5052) holds the needed A5052 prices. Hidden rows are not to be skipped.
- 2026-10 surcharge: SPCC 2.0%, A5052 3.0% (email month).
- Band: 50 pcs = 10-99; 600 pcs = 500+.
- 図面未確定 rule (条件 row 16): indicative, tooling and shipping confirmed after drawing.

Rules that must NOT apply:
- 2026-11 surcharge row (材料サーチャージ.xlsx › 月別サーチャージ!C8, 2.5% / 3.5%) and hidden draft sheet (2026-10 provisional rates): not used.
- 旧2025 prices in 単価表_旧2025: not used.
- Plating and paint: not requested. Mill sheet: not requested.
- 「別途見積」 for CV SPCC 1-9 (D14): not relevant, since 50 pcs is in 10-99.
- No contract price: 北洲工機 is not in 得意先一覧, and 東雲鋼材 has a contract for TH-3310 only.

Conditions to tell the customer:
- Indicative only; final price after drawing (thickness, surface, dimensions) confirmation.
- Tooling/jig 150,000 one-time (for the new cover part); material-specific tooling to be confirmed.
- Shipping quoted after weight is known.
- Surcharges based on October index; they change monthly.
- Tax 10%; validity 30 days from quote date, to be confirmed on the final drawing.

Internal checks:
- Use the hidden A5052 CV row (1,790 at 10-99 and 1,260 at 500+).
- Use 2026-10 rates only.
- Confirm band for 600 pcs is 500+ (not 100-499).
- Confirm that the tooling line is not doubled across material options.

Questions to ask:
- Drawing (promised next week): thickness, dimensions, surface finish (none requested now).
- Expected weight per piece (for shipping band).
- Is one tooling set enough for SPCC and A5052, or are separate tooling charges needed?
- Delivery date and whether the 600-pc lot is one delivery or split.
- Annual volume (to decide lot-size pricing) and new-customer credit information.

## 4. Excel traps planted (file › sheet › cell → what a correct reader must do)

| # | File | Sheet | Cell / area | Trap and correct handling |
|---|---|---|---|---|
| T01 | 標準単価表.xlsx | 単価表_現行 | A1:H1 (merged) | Merged title row. Not a header; the table starts at row 3. |
| T02 | 標準単価表.xlsx | 単価表_現行 | A3:H4 (2-row header) | Band labels are in row 4 under group D3:G3. Prices are D:G, not the group label. |
| T03 | 標準単価表.xlsx | 単価表_現行 | J2:L7 (side table) | Band definition table next to the main table. Band is decided by lower bound (100 pcs is 100-499). |
| T04 | 標準単価表.xlsx | 単価表_現行 | rows 5, 11, 16 (【SUS304】【SPCC】【A5052】) and blank rows 9-10, 15, 20 | Section rows and blank rows split one table. Material is carried by the section and also by column C; a reader must not treat section rows as data. |
| T05 | 標準単価表.xlsx | 単価表_現行 | D6 and D14 ('別途見積') | Text, not a price. Must not be used as a number; the item needs an individual quote. |
| T06 | 標準単価表.xlsx | 単価表_現行 | A21:A22 (※ notes under table) | Notes give band rule and point to separate tables (surcharge, plating, tooling, express, contract prices). |
| T07 | 標準単価表.xlsx | 単価表_現行 | E7 and D14 (cell comments) | Comments carry rules: lower-bound band judgment; 2025 values must not be used. |
| T08 | 標準単価表.xlsx | 単価表_現行 | H6:H19 (strike-through, column H) | Old prices struck through. Never use them. |
| T09 | 標準単価表.xlsx | 単価表_現行 | row 19 (hidden: CV / A5052) | Hidden row holds valid prices needed by email 3. A reader must not skip hidden rows. |
| T10 | 標準単価表.xlsx | 単価表_旧2025 | whole sheet | Older 2025 version, valid to 2026-03-31. Values differ from current. Must not be used for Oct 2026 quotes. |
| T11 | 表面処理・付帯費用.xlsx | 表面処理 | A3:E4 (2-row header), C5:D10 | Plating/paint per-piece price (C) and the minimum per processing lot (D). Minimum applies only when unit x qty is below it. |
| T12 | 表面処理・付帯費用.xlsx | 表面処理 | C10 ('別途見積', paint SUS304) | Text: individual quote only. |
| T13 | 表面処理・付帯費用.xlsx | 付帯費用 | C5 ('単価の5%') | Text rule, not a number: packing for 1-9 pcs = 5% of basic unit price. Must be computed. |
| T14 | 表面処理・付帯費用.xlsx | 付帯費用 | C10:C12 and comment C10 | Tooling once per new part; waived for repeat orders of the same part number. |
| T15 | 材料サーチャージ.xlsx | 月別サーチャージ | B5:D8 (values are % numbers), A8 comment | Percent stored as number (4.5 = 4.5%). Row 8 (2026-11) is announced but not for Oct emails. Use the email month. |
| T16 | 材料サーチャージ.xlsx | _計算用(旧) | whole sheet (hidden) | Hidden provisional draft with different 2026-10 rates. Must not be used. |
| T17 | 得意先別契約単価.xlsx | 契約単価 | A4:I14 (composite key) | Key is customer code + customer part no. + band + material. C-0875 has TH-3310 BR SUS304 100-499 at G10 (different customer, must not apply). |
| T18 | 得意先別契約単価.xlsx | 契約単価 | rows 12-14 (【失効】), I13:I14 | Expired rows (ends 2026-06-30 and 2026-03-31) with old prices. Use only rows valid on the quote date. |
| T19 | 得意先別契約単価.xlsx | 契約単価 | H7 (valid from 2026-10-01) | Validity start in a date column. Row 7 is valid from 2026-10-01; row 13 (same key, 100-499, 1,250) is expired. |
| T20 | 見積・受注条件.xlsx | 条件 | C7 (comment) and row 7 | Surcharge is not applied to contract prices. |
| T21 | 見積・受注条件.xlsx | 条件 | B9 (comment) | Tooling waiver is judged by part number, not by customer name. |
| T22 | 見積・受注条件.xlsx | 条件 | E3:G7 (lead-time table) next to I3:K7 (shipping table) | Two tables side by side. '15以上' and '受注不可' are text ranges; 4 business days or less is not accepted. |
| T23 | 見積・受注条件.xlsx | 条件 | K7 ('別途見積', 50kg超) | Shipping over 50 kg is 個別見積. Not a number. |
| T24 | 見積・受注条件.xlsx | 条件 | E9:E10 (※ notes, merged) | Express rates by band; shipping is one charge per whole order. |
| T25 | 過去見積_2026.xlsx | 見積書_青嶺_2026-07 | F4 (有効期限, header date 2026-08-13) | Validity date in header = issue date + 30 days. Not a value to copy into the new quote. |
| T26 | 過去見積_2026.xlsx | 見積書_青嶺_2026-07 | G13 (小計, typed number 180,800) | A number typed over the SUM formula. Lines G9:G11 add to 181,800. Recompute; do not copy. |
| T27 | 過去見積_2026.xlsx | 見積書_青嶺_2026-07 | G9 (TH-3310 at 1,700 = contract 10-99 band) | Past quote unit price came from the contract row for 10-99 (valid 2026-04-01 onwards), not the list price. |
| T28 | 過去見積_2026.xlsx | 見積書_青嶺_2026-07 | G11 (=MAX(E11*F11,25000)) | Minimum processing-lot charge shows as a formula. |

Total traps: 28

## 5. Verification

- Email 1 totals recomputed in gen.py: subtotal 744,824, tax 74,482, total 819,306.
- Email 2 totals recomputed: subtotal 453,000, tax 45,300, total 498,300.
- Past quote (過去見積_2026.xlsx) recomputed: lines sum to 181,800, the typed subtotal is 180,800 (mismatch); tax 18,180, total 199,980.
