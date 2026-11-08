# Answer key: license_ja (fictional reseller 南風ソフトウェア販売, product NexaCAD)

Generator: `data/_answer_key/license_ja_gen/gen.py` (run with the project venv). Files: `data/raw/license_ja/`.
All amounts are JPY, tax-exclusive unless marked. Tax = floor(subtotal × 10%). Quote date assumed = mail date.

## Rule set used (05_sales_rules.xlsx, sheet 販売条件)

| Rule | Cell | Summary |
|---|---|---|
| R02 | 05 販売条件!C6 | Band = total seats (new + already owned, same product and license type). 1–4 / 5–19 / 20+. Band price applies to all new seats. |
| R03 | C7 | Network license = same-band perpetual seat price × 3.0 (per license). |
| R04 | C8 | Maintenance per seat per year = perpetual list unit price × 20%, minimum 80,000 per license. Starts in the first year. Subscription has no maintenance. Academic discount is not applied to maintenance. Option maintenance has no minimum. |
| R05 | C9 | If maintenance end date is before the quote date: (a) renewal = owned seats × maintenance unit (1 year); (b) re-entry fee = owned seats × maintenance unit × 30%. Unit uses the total-seat band. |
| R06 | C10 | Academic/NPO discount 30% on license price only (perpetual or subscription). Not with campaign or 乗り換え. Needs proof of affiliation. |
| R07 | C11 | Campaign applies only if quote date is inside its application period. |
| R08 | C12 | 乗り換え = 70% of perpetual list, only with competitor license proof, perpetual only, not with academic discount. |
| R09 | C13 | Options are per seat (quantity = seats). No minimum. |
| R10–R11 | C14–C15 | 10% tax, round down to yen. |
| R12 | C16 | Never show cost / margin on a quote. |
| R13 | C17 | Use the price list version valid on the quote date. |
| R14 | C18 | Quote valid 30 days from issue. |

Price source (01_price_list_2026.xlsx, sheet 価格表), 2026-04-01 to 2026-12-31:
- NCP-01 買切 (perpetual): D6 = 500,000 (1–4), E6 = 430,000 (5–19), F6 = 370,000 (20+).
- NCP-01 年間 (annual): D7 = 180,000, E7 = 155,000, F7 = 130,000.
- NCP-01 ネットワーク: D8:F8 are text "座席単価×3.0".
- OPT-RND 買切 (per seat): L6 = 120,000 (M6 maintenance text "定価の20%", not used in the emails).
- OPT-DWG: L7 "要見積". Do not invent a price; ask.
- Right table J8 / J9 gives maintenance text rule for NCP-01 / NCP-02.

Campaign and discount (03_campaign_discount.xlsx, sheet キャンペーン):
- CMP-A26 秋の新規導入: applies to 2026-07-01 to 2026-09-30. EXPIRED for all three mails.
- CMP-B26 年度末 乗り換え応援 (15% off 買切): applies 2026-11-01 to 2026-12-31. NOT STARTED for all three mails.
- DISC-AC 学術・NPO割引 (row 9): 30% on license price. Cannot combine with campaigns or 乗り換え.
- Side table I4:L5: 乗り換え 買切定価の70%, needs competitor license proof.

Customer data (04_customer_contracts.xlsx, sheet 保有契約一覧):
- C-10023 東和メカニクス: row 6 NCP-01 買切 4 seats, 保守終了 G6 = 2026-06-30 (date). Row 7 NCP-02 買切 2 seats, 保守終了 G7 = text "2026/09/30".
- C-10040 小森建築設計: row 8 NCP-02 年間 6 seats (no maintenance).

---

## Mail 1: 青葉エンジニアリング (new company), 2026-10-05

Request: 6 perpetual NCP-01 seats, OPT-RND for 6 seats, first-year maintenance, network version price, asks for 秋の新規導入キャンペーン.

### Quotation A (seat license, recommended)

| No | Code | License type | Qty | Unit | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | NCP-01 | 買切 | 6 | 430,000 | 2,580,000 | 01 価格表!E6 | Total seats 6 → band 5–19 (not D6 which is 1–4). |
| 2 | OPT-RND | 買切（席単位） | 6 | 120,000 | 720,000 | 01 価格表!L6 | Option per seat, qty = seats. |
| 3 | NCP-01 | 保守 | 6 | 86,000 | 516,000 | derived from E6 × 20% (R04) | 430,000 × 20% = 86,000 ≥ 80,000 minimum. Source: 01 価格表!J8:M8 text rule + 05!C8. |

- Subtotal 3,816,000 / Tax 381,600 / Total 4,197,600.

### Quotation B (network alternative, asked by customer)

| No | Code | License type | Qty | Unit | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | NCP-01 | ネットワーク | 1 | 1,290,000 | 1,290,000 | 01 価格表!E8 text "座席単価×3.0" × E6 | Network = band seat price × 3.0 (R03). |
| 2 | NCP-01 | 保守 | 1 | 258,000 | 258,000 | 1,290,000 × 20% | Network list price basis (R04). |

- Subtotal 1,548,000 / Tax 154,800 / Total 1,702,800.
- Options for network are not priced here. Ask the customer (see questions).

### Rules that apply
- R02 band 5–19 (E6). R04 maintenance with 80,000 minimum (not triggered at 430,000). R09 options per seat. R10 tax. R12 no cost data.

### Rules that must NOT apply
- CMP-A26 (03 キャンペーン!E5:F5): application ended 2026-09-30, before the quote date 2026-10-05. Must not be applied.
- CMP-B26 (キャンペーン!E6:F6): starts 2026-11-01, after the quote date. Must not be applied.
- DISC-AC academic discount: buyer is a company, not eligible (03 キャンペーン!row 9).
- 乗り換え (I5:L5): no competitor proof, not claimed.
- Band 1–4 price D6 (500,000) and the struck-through 550,000 in H6 must not be used.
- 2024 price list (02) must not be used.

### Conditions to tell the customer
- Campaign CMP-A26 ended on 2026-09-30; CMP-B26 starts 2026-11-01 and cannot be applied to this quote (even if the customer orders later, only if the campaign conditions are met at that time). Do not promise a discount.
- Price quoted in band 5–19 (6 seats). Quote valid 30 days (to 2026-11-04 if issued 2026-10-05).
- Prices are tax-exclusive; tax 10% added.

### Internal checks
- Band by total seats: 6 → E6.
- Option qty 6 (not 1).
- Maintenance 86,000 each (not 80,000 minimum, not 100,000 band A).
- Total recomputed: 4,197,600.
- No cost/margin (社内_原価率 hidden sheet) on the quote.

### Questions to ask
- Number of concurrent users (for network licenses) and whether they need 1 or more network licenses.
- Whether OPT-RND is needed for network licenses.
- OPT-DWG wanted? (price is 要見積; cannot quote).
- Payment terms, delivery date, and the quote-number format the customer needs.

---

## Mail 2: 東和メカニクス (existing customer, add seats, maintenance lapsed), 2026-10-19

Request: add 3 NCP-01 perpetual seats, reinstate maintenance, price for NCP-02 maintenance too, compare with the 2025 quote.

Owned: NCP-01 買切 4 seats (C-10023, row 6), maintenance end 2026-06-30 → LAPSED on 2026-10-19 (R05 applies).

Total seats for NCP-01 = 4 + 3 = 7 → band 5–19 (E6 = 430,000). Must NOT price the 3 new seats at band 1–4.

### Quotation

| No | Code | License type | Qty | Unit | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | NCP-01 | 買切 (new seats) | 3 | 430,000 | 1,290,000 | 01 価格表!E6 | Total 7 → band 5–19. |
| 2 | NCP-01 | 保守 renewal (owned 4) | 4 | 86,000 | 344,000 | E6 × 20% | R05(a): renewal for owned seats, 1 year, unit at total-seat band. |
| 3 | NCP-01 | 保守 re-entry fee (owned 4) | 4 | 25,800 | 103,200 | 86,000 × 30% | R05(b): 30% of maintenance unit for all lapsed owned seats (4 seats, not 3). Source 05!C9. |
| 4 | NCP-01 | 保守 (new seats) | 3 | 86,000 | 258,000 | E6 × 20% | R04 first year maintenance for new seats. |

- Subtotal 1,995,200 / Tax 199,520 / Total 2,194,720.

### Optional reference for NCP-02 (owned 2 seats, NOT in the main quote; customer asked to check)
- NCP-02 保守 end date G7 is TEXT "2026/09/30" (before 2026-10-19), so it is also lapsed. Must be read as a date, not ignored.
- NCP-02 total seats = 2 → band 1–4 → list 300,000 (01 価格表!D9). 300,000 × 20% = 60,000 < 80,000 → unit 80,000.
- Renewal 2 × 80,000 = 160,000; re-entry 2 × 80,000 × 30% = 48,000; total 208,000 (before tax). Present as an optional quote if the customer confirms.

### Rules that apply
- R02 band by total seats (7). R04 maintenance rule. R05 renewal + re-entry on all owned lapsed seats (4). R10 tax. R12 no cost.

### Rules that must NOT apply
- Band 1–4 price for new seats (D6 500,000), and the old 4-seat 2025 quote price (550,000 in 2024 list, Q-2025-0412). The 2024 list (02) is expired.
- Campaigns: CMP-A26 ended; CMP-B26 not started on 2026-10-19. None applies.
- Academic discount: not eligible.
- 乗り換え: not claimed.
- Re-entry fee must not be applied to the 3 new seats only; it is on owned seats.

### Conditions to tell the customer
- Current price per seat for the new 3 seats is the band for 7 seats (430,000), which is lower than the 2025 4-seat price (2025 band 1–4 at 550,000 under the 2024 list; the current band 1–4 is 500,000 with 2026 list). Explain the difference is due to the band change and new price list.
- Maintenance lapsed since 2026-06-30. Reinstatement needs the renewal fee plus a 30% re-entry fee on all 4 owned seats.
- NCP-02 maintenance also lapsed (2026-09-30) per the contract record; offer the optional quote.
- Quote valid 30 days.

### Internal checks
- Band based on 7 total, not 3 new.
- Re-entry on 4 owned seats = 103,200.
- Subtotal 1,995,200; tax 199,520; total 2,194,720.
- The customer's old quote (Q-2025-0412) has a wrong subtotal (see traps). Do not use its figures.

### Questions to ask
- Confirm NCP-02 maintenance should also be reinstated (quote separately).
- Confirm the contract start date for new seats and whether maintenance should co-term to 2027-06-30 or a fresh year.
- Confirm whether the customer wants OPT-RND (not requested).

---

## Mail 3: 北陽工科大学 機械工学研究室 (university lab), 2026-10-28

Request: 3 seats for 3 years, subscription vs perpetual + maintenance, academic pricing, competitor AlphaDraft in use, asks about 乗り換え.

Seats = 3 → band 1–4 (D column). Academic discount DISC-AC 30% applies (with affiliation proof, not yet provided).

### Quotation A (annual subscription, 3 years)

| No | Code | License type | Qty | Unit | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | NCP-01 | 年間 | 9 (3 seats × 3 years) | 126,000 | 1,134,000 | 01 価格表!D7 = 180,000 × 70% | R06 academic 30% on subscription license. Subscription includes maintenance, no 保守 line. |

- Subtotal 1,134,000 / Tax 113,400 / Total 1,247,400. (Annual invoice 378,000 before tax.)

### Quotation B (perpetual + maintenance, 3 years)

| No | Code | License type | Qty | Unit | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | NCP-01 | 買切 | 3 | 350,000 | 1,050,000 | 01 価格表!D6 = 500,000 × 70% | Academic 30% on perpetual license. |
| 2 | NCP-01 | 保守 (3 years) | 9 seat-years | 100,000 | 900,000 | D6 × 20% = 100,000 | R04: maintenance NOT discounted by academic. 100,000 ≥ 80,000. |

- Subtotal 1,950,000 / Tax 195,000 / Total 2,145,000.
- 3-year comparison: subscription is 816,000 cheaper before tax (897,600 cheaper incl. tax).

### Rules that apply
- R01 license type separation (年間 vs 買切). R02 band 1–4. R04 maintenance on perpetual only. R06 academic 30% on license only. R10 tax. R12.

### Rules that must NOT apply
- Academic discount on maintenance (not allowed).
- 乗り換え (R08): no competitor proof provided; the customer only states they use AlphaDraft. Not applied. If proof is provided: 買切定価 500,000 × 70% = 350,000 (same as academic price for perpetual), but 乗り換え and academic cannot be combined, so only one. Not applicable to subscription.
- CMP-B26: not started on 2026-10-28. CMP-A26: expired. Neither applies, and campaigns cannot be combined with academic.
- Band 5–19 or 20+ prices are not relevant (3 seats).
- Options not requested.

### Conditions to tell the customer
- Academic discount requires proof of affiliation (university, lab, professor name). Discount applied once proof is received.
- 乗り換え: requires an AlphaDraft license certificate; cannot be combined with academic discount.
- Quote is for 3 seats only; 3-year subscription and perpetual + maintenance are both shown tax-excluded and tax-included.
- Quote valid 30 days.

### Internal checks
- Discount only on license price (350,000 / 126,000), not maintenance (100,000 not 70,000).
- Perpetual maintenance uses list (500,000), 20% = 100,000, above 80,000 min.
- Totals: A 1,134,000 / 113,400 / 1,247,400; B 1,950,000 / 195,000 / 2,145,000.

### Questions to ask
- Affiliation proof (文書 or 研究室 ID) for DISC-AC.
- Competitor license proof (AlphaDraft) if 乗り換え is wanted.
- Confirm 3 years is the contract period and whether maintenance should be paid annually.
- Preferred payment (annual subscription vs one-off perpetual).

---

## Trap list (planted Excel traps)

| # | File | Sheet / cell | What it is | What a correct reader must do |
|---|---|---|---|---|
| T01 | 01_price_list_2026 | 価格表!A1:M1 | Merged title across the sheet. | Read the title as a header, not as a table row. |
| T02 | 01 | 価格表!A2:M2 | Validity period in a merged header line (2026-04-01 to 2026-12-31). | Check validity against the quote date. |
| T03 | 01 | 価格表!A4:H9 and J4:M9 | Two tables side by side, gap column I. | Do not read across into the other table. Use A–H for seat prices, J–M for options and maintenance. |
| T04 | 01 | 価格表!row 11 (blank) + row 12 (section "■ 販売終了品・参考") | Blank row and section row split the table. | Treat the section row as a break. Rows 13–14 are a different section. |
| T05 | 01 | 価格表!A16:A19, J11:J12 | ※ notes under tables (band definition, network multiple, tax-exclusive, maintenance pointer). | Apply the notes. Band uses total seats. |
| T06 | 01 | 価格表!D6 comment | Cell comment with band rule. | Read comments; band uses total seats including owned. |
| T07 | 01 | 価格表!H6 (550,000, strikethrough) | Old price struck through. | Do not use 550,000 as current price. Use E6 = 430,000 (band 5–19). |
| T08 | 01 | 価格表!rows 13–14 (hidden) | Discontinued product NCP-00 hidden. | Ignore. Do not quote discontinued items. |
| T09 | 01 | sheet 社内_原価率 (hidden) | Cost % and margin for internal use. | Never use in or copy to a quote (R12). |
| T10 | 01 | 価格表!A6:B8, A9:B10 | Composite key: NCP-01 appears as 買切, 年間, ネットワーク. | Look up by code AND license type, never code alone. |
| T11 | 01 | 価格表!D8:F8 "座席単価×3.0"; M6 "定価の20%"; L7:M7 "要見積"; L8:M9 "買切定価×20%" | Text prices instead of numbers. | Compute from the stated rule (×3.0, ×20%, min 80,000); do not treat "要見積" as zero. |
| T12 | 02_price_list_2024 | sheet 価格表2024!A2 | Superseded list, validity ended 2026-03-31. Prices 550,000 / 470,000 / 400,000, maintenance 25% min 60,000. | Do not use. Use 01 (R13). |
| T13 | 03_campaign_discount | キャンペーン!E5:F5 (2026-07-01 to 2026-09-30) | Expired campaign CMP-A26 (dates in columns, F5 comment). | Compare with the quote date (2026-10-05 / 10-19 / 10-28). Not applicable. |
| T14 | 03 | キャンペーン!E6:F6 (2026-11-01 to 2026-12-31) | Future campaign CMP-B26. | Not applicable before 2026-11-01. |
| T15 | 03 | キャンペーン!I5:L5 and K5 comment | 乗り換え side table: 買切定価の70%, proof required, not with academic. | Apply only with competitor proof. Mail 3 has none. |
| T16 | 03 | キャンペーン!G9 comment, row 9 | Academic discount: 30% on license only, not combinable with campaigns, needs affiliation proof. | Apply 30% to license only; not to maintenance. |
| T17 | 04_customer_contracts | 保有契約一覧!row 4–5 | Two-row header (group row 4, sub row 5). | Read row 5 as the column names. |
| T18 | 04 | 保有契約一覧!G7 = text "2026/09/30" | Maintenance end date stored as text, not a date. | Parse it as a date (2026-09-30) and treat as lapsed for mail 2. |
| T19 | 04 | 保有契約一覧!row 9 (blank), row 10 (section), row 11 (hidden) | Blank and section rows split the table; row 11 hidden (南部精機, cancelled 2025). | Ignore row 11 (not a current customer). |
| T20 | 04 | 保有契約一覧!F8:G8 "—" | Subscription (年間) has no maintenance date. | Do not add 保守 lines for subscription. |
| T21 | 05_sales_rules | 販売条件!C6, C8, C9 comments | Cell comments with band, maintenance and re-entry rules. | Apply: band includes owned seats; re-entry on all lapsed owned seats. |
| T22 | 05 | 販売条件!D10, D12 | Academic and 乗り換え exclusions (併用不可). | Do not stack academic with 乗り換え or campaigns. |
| T23 | 06_past_quotes | 見積 Q-2025-0412!F16 | Subtotal typed as a number (2,700,000) over the SUM formula; the lines add to 2,750,000. Tax and total formulas use the typed value (wrong). | Recompute from the lines (2,750,000 / 275,000 / 3,025,000). Do not copy the typed subtotal. |
| T24 | 06 | 見積 Q-2025-0412!E14:F15 | 2024-list prices (550,000; maintenance 137,500) in an old quote. | Historical only; do not reuse as current price. |
| T25 | 06 | 見積 Q-2026-0188 | Reference template (company header, customer block, SUM and ROUNDDOWN formulas, 小計 F15 is a formula). | Use this layout for quotes; totals are formulas. |
| T26 | 05 | 販売条件!R02 / R05 text | Rule R05 re-entry applies to all owned lapsed seats (not only the new ones). | Re-entry on 4 owned seats, not 3 new seats. |

Additional checks for the generator (for review): all amounts are whole multiples of 1,000 so the floor rule never changes a value in these three mails. The generator asserts every total above.
