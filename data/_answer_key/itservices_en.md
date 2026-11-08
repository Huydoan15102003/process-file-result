# Answer key: itservices_en (fictional company: Brightwater Technology Services)

Generator: `data/_answer_key/itservices_en_gen/gen.py`. All amounts USD, cents. Totals were checked with Decimal arithmetic in the generator (`checks()`).
"Email date" for all three emails is in the email header. Today in the scenario is 2026-11-03.

---

## Part A. Correct quotations

### Email 1 - Cedar Lane Advisory (new prospect, 40 staff, 62 users, 46 devices, 12-month term)

| # | Code / tier | Description | Qty | Unit price | Amount | Source (file / sheet / cell) | Why |
|---|---|---|---|---|---|---|---|
| 1 | M365-MIG / 50 | M365 migration up to 50 users (package) | 1 | 14,800.00 | 14,800.00 | 01_rate_card_and_catalog.xlsx / Service Catalog / E7 | 62 users: the package covers 50 (R-02). Use the current price, not the struck 16,200.00 in H7 (old card). |
| 2 | M365-MIG / XU | Extra users above 50 | 12 | 290.00 | 3,480.00 | 01 / Service Catalog / E10 | 62 - 50 = 12 extra users (R-02). |
| 3 | ONB-STD / STD | Onboarding, per new site | 1 | 2,500.00 | 2,500.00 | 01 / Service Catalog / E13 | New site, 12-month term, so NOT waived (R-10). |
| 4 | MS-DEV / T1 | Managed devices, tier 1 (1-49), monthly | 46 | 34.00 | 1,564.00 / month | 02_managed_services_pricing.xlsx / Managed Services / E5 | 46 devices falls in tier 1 (R-03). 1,564.00 is above the 650.00 minimum. |

- One-time subtotal: **20,780.00** (14,800.00 + 3,480.00 + 2,500.00)
- Monthly subtotal: **1,564.00**
- Sales tax: **0.00** (services only, R-06)
- First 12 months: 20,780.00 + 12 x 1,564.00 = **39,548.00**

Conditional alternative (give only if the partner is approved, see below): 15% partner discount on services lines (R-07) gives one-time 17,663.00, monthly 1,329.40, first 12 months 33,615.80. Do not put this in the quote while the partner is unapproved.

**Rules that apply:** R-01, R-02, R-03, R-06, R-10, R-11, R-12, R-14.

**Rules that must NOT apply:**
- **SEPT26 promo** (03_terms_and_rules.xlsx / Rules / E13 and row 13, R-09). Status "Ended 30 Sep 2026". The email is dated 2026-10-05, after the end date. Do not apply 20%. Cell comment says no offer after that date without sales ops approval.
- **Partner discount** (R-07). Ridgeline IT Resellers is partner P-11 in 04_client_list.xlsx / Clients / K6:M6, status "Application pending (not approved)". No discount until approved and registered.
- **Prepaid-block discount** (R-08). Not requested, and it cannot be combined with R-07.
- **Onboarding waiver** (R-10). 12-month term.
- **Old package price 16,200.00** (Service Catalog / H7) and old XU price 260.00 (H10). Superseded.
- **Monthly minimum 650.00** (02 / Managed Services / E16). Not triggered (1,564.00 > 650.00).
- **Security assessment** (Service Catalog / E16, "TBD after assessment"). Text price (R-12). Show it as "TBD after assessment" and do not add it to totals.

**Conditions to tell the customer:** quote valid 30 days (R-14); migration fixed fee covers 50 users, extra users at 290.00 each; SEPT26 has expired; partner discount is pending partner approval; security assessment is priced after assessment; services carry no sales tax.

**Questions to ask:** Is 62 the final user count? Are the 46 devices final? Does the partner (Ridgeline) have an approved partner ID? Is the security assessment wanted in scope, and when?

---

### Email 2 - Harbor Point Architects LLP (existing client C-1041, 40 devices, 24-month term, Ohio)

| # | Code / tier | Description | Qty | Unit price | Amount | Source | Why |
|---|---|---|---|---|---|---|---|
| 1 | HW-LAP-STD / STD | Business laptop 14 in (hardware resale) | 15 | 1,245.00 | 18,675.00 | 01 / Service Catalog / E17 | 15 new devices bought through Brightwater. Hardware resale, taxable (R-06). |
| 2 | (tax) | Sales tax OH 7.25% on the hardware line only | - | - | 1,353.94 | 03 / Rules / H5 (OH rate) | 18,675.00 x 0.0725 = 1,353.9375, rounded to cents (R-01, R-06). |
| 3 | Systems Engineer L2 (after-hours) | Two Saturdays, 6 h each, 1.5x | 12 h | 202.50 | 2,430.00 | 01 / Rate Card / C7 (135.00 x 1.5, R-04) | After-hours (weekend). 135.00 x 1.5 = 202.50/h. |
| 4 | TRV-PDM / DAY | Per diem, 2 on-site days | 2 | 85.00 | 170.00 | 01 / Service Catalog / E14 | Not taxed (R-05). |
| 5 | TRV-COST | Travel (airfare, mileage, lodging) | - | "At cost" | not priced | 01 / Service Catalog / E15 | Billed at cost (R-05). Text, not in totals. Ask for an estimate. |
| 6 | MS-DEV / T2 | Managed devices, tier 2 (50-149), monthly | 55 | 29.00 | 1,595.00 | 02 / Managed Services / E6 (comment on E6) | Total devices after the add: 40 + 15 = 55, so tier 2 applies to ALL 55 devices (R-03). |
| 7 | 24-month term discount | 5% on the monthly managed fee | - | 5% | -79.75 | 02 / Managed Services / I6 | 1,595.00 x 5% = 79.75 (R-03 term table). |

- One-time, excluding travel: 18,675.00 + 1,353.94 + 2,430.00 + 170.00 = **22,628.94**
- Travel: **at cost, not priced** (state that it will be added at cost).
- Monthly managed fee: 1,595.00 - 79.75 = **1,515.25**
- Onboarding (ONB-STD): **not charged**. Devices added to an existing site are not a new site (R-10).

**Rules that apply:** R-01, R-03 (tier by total count, applies to all devices), R-04 (after-hours 1.5x), R-05 (travel at cost + per diem, not taxed), R-06 (tax on hardware only, rounded), R-10 (no onboarding for add-ons), R-11, R-12, R-14.

**Rules that must NOT apply:**
- **Old tier for the first 40 devices.** Wrong: 40 x 34.00 + 15 x 29.00 = 1,795.00. Right: 55 x 29.00 = 1,595.00 (the tier is set by the total count).
- **Tax on services, per diem or travel** (R-06). Only the 18,675.00 hardware line is taxed.
- **Tax on the whole one-time subtotal.** Wrong.
- **Promo SEPT26** (expired, R-09). Not mentioned by the customer, but do not apply.
- **Partner discount.** Not on the client list (C-1041 has no partner ID).
- **Prepaid-block discount.** Not requested.
- **2025 rates** (Rate Card 2025 hidden sheet). The after-hours labour uses the current 135.00.
- **Internal cost** (Service Catalog column G, hidden). Never on the quote (R-11).

**Conditions to tell the customer:** after-hours 1.5x on Saturdays (7 and 14 Nov); travel billed at cost plus per diem 85.00 per day; hardware sales tax at OH 7.25%; the managed tier is set by the total device count, so all devices move to the tier 2 price; new devices are added to the 24-month term; onboarding is not charged for added devices.

**Questions to ask:** Confirm the Saturday dates and hours (about 6 h each, one engineer at L2). Provide the travel estimate (Cincinnati to Columbus, lodging). When do the 15 laptops need to be delivered, and from what date do the 15 devices start billing? Should the 24-month discount continue on the enlarged contract (assumed yes here)?

---

### Email 3 - Hollis Furniture Co. (prospect, device count unclear: about 35, maybe 60; state not decided)

**No firm quotation.** The device count is unclear and the warehouse location (and therefore tax) is unknown. Answer with the comparison below, marked as indicative and based on the stated counts. Do not present a single final number.

Indicative comparison (managed fee only, from 02 / Managed Services, E5, E6, I6, J5, J6):

| Devices | Tier price | 12-month: monthly | 12-month: year 1 (incl. onboarding 2,500.00) | 24-month: monthly (5% off) | 24-month: year 1 (onboarding waived) | 24-month: total |
|---|---|---|---|---|---|---|
| 35 | 34.00 (T1) | 1,190.00 | 16,780.00 | 1,130.50 | 13,566.00 | 27,132.00 |
| 60 | 29.00 (T2) | 1,740.00 | 23,380.00 | 1,653.00 | 19,836.00 | (not calculated) |

- Setup (ONB-STD 2,500.00) applies only on the 12-month term. Waived on 24 months (R-10).
- Tier break: 49 devices = 1,666.00/month (12-month) against 50 devices = 1,450.00/month. A higher count is cheaper. Flag this to sales ops (see Part C).
- Laptops (if bought): taxable at the warehouse's ship-to state rate (not known; ask).
- Monthly minimum 650.00 not triggered at 35 or 60.

**Rules that apply:** R-03, R-10, R-06 (only if hardware is bought), R-14, R-12 (security assessment is text).

**Rules that must NOT apply:** promo SEPT26 (not mentioned, expired); partner discount (none); tax on services; onboarding waiver on 12 months.

**Conditions to tell the customer:** indicative numbers only until the device count is confirmed; price tier depends on total device count; 24-month discount and onboarding waiver apply to the 24-month term only; quote valid 30 days once the count is confirmed.

**Questions to ask (must be asked before a quote):**
1. Exact device count now, and in January (computers, tablets, phones: are phones and tablets managed devices?).
2. Warehouse location (ship-to state, for hardware tax).
3. Whether devices can be added or removed during a 24-month term (rules do not say; check with sales ops, do not promise).
4. Whether they want laptops from Brightwater.

---

## Part B. Taxes and totals summary (cents)

| Email | One-time (incl. tax, excl. travel) | Sales tax | Monthly | Notes |
|---|---|---|---|---|
| 1 | 20,780.00 | 0.00 | 1,564.00 | 12-month total 39,548.00. Partner alternative 33,615.80 (not valid yet). |
| 2 | 22,628.94 (includes tax 1,353.94) | 1,353.94 | 1,515.25 | Travel at cost, not priced. |
| 3 | none (indicative) | 0.00 services; hardware TBD | 1,130.50 (35 dev, 24m) / 1,190.00 (35 dev, 12m) | Indicative only. |

Quote-level check for the past quotes (see Part D):
- Q-2026-0412: one-time 24,400.00; monthly lines 1,891.00 (typed subtotal 1,850.00 is wrong); total first 12 months 47,092.00 (typed sheet shows 46,600.00).
- Q-2026-0587: hardware 4,980.00; tax 336.15; one-time total 5,316.15; monthly 617.50 (650.00 less 5% 32.50); total 24 months 20,136.15.

---

## Part C. Internal checks

1. Email 1: SEPT26 end date (30 Sep 2026) is before the email date (2026-10-05). Do not apply.
2. Email 1: Ridgeline (P-11) is not approved. Quote without the partner discount; show the alternative only as a conditional.
3. Email 1: 62 users = 50 package + 12 XU. Check there is no double charge of users in the migration and the XU line.
4. Email 2: the tier rule says all 55 devices move to tier 2. Confirm with sales ops that a mid-term change re-prices all devices, and that the 5% 24-month discount continues. The answer key assumes both.
5. Email 2: tax = 1,353.94 (rounded from 1,353.9375). Round only the final tax figure.
6. Email 2: after-hours is 12 h at 202.50 = 2,430.00. Check the Saturday dates (7 and 14 Nov 2026 are Saturdays).
7. Email 2: internal cost column (Service Catalog G, hidden) must not appear anywhere in the reply.
8. Email 3: the 49/50 tier break makes 50 devices cheaper than 49. Flag to sales ops. The rule may be intentional but looks like a pricing error.
9. Email 3: do not send a final number while the count is unknown.
10. All emails: no sales tax on services, per diem or travel. No text price added to totals.
11. Past quote Q-2026-0412: F20 is a typed number over a formula. It must be recomputed from the lines.

---

## Part D. Excel traps planted

Files: 01 = 01_rate_card_and_catalog.xlsx; 02 = 02_managed_services_pricing.xlsx; 03 = 03_terms_and_rules.xlsx; 04 = 04_client_list.xlsx; 05 = 05_past_quote_Q-2026-0412.xlsx; 06 = 06_past_quote_Q-2026-0587.xlsx.

| ID | File / sheet / cell | Trap | What a correct reader must do |
|---|---|---|---|
| T01 | 01 / Rate Card / A1:F1 | Merged title cell | Read the title as the header of the sheet, not as a data row. |
| T02 | 01 / Rate Card / A4:F5 | Two-row header (group row 4, sub-labels row 5) | Combine both rows: "Hourly (USD) / Standard" = column C. |
| T03 | 01 / Rate Card / H4:J10 | Second table side by side with the main table (prepaid hour blocks) | Do not read H:J as columns of the rate table. Use it for the prepaid rule only. |
| T04 | 01 / Rate Card / row 9 (blank), row 10 (section "Architecture and management") | Blank row and section row splitting the table | Treat rows 6-8 and 11-12 as one table. Do not drop rows after the section row. |
| T05 | 01 / Rate Card / A15:A16 | "Note:" and "*" notes that change prices (after-hours 1.5x; prior rates for pre-1 Jul hours) | Apply 1.5x to after-hours. Do not use the 2025 rate for July-onwards work. |
| T06 | 01 / Rate Card / D6:D12, F6:F12 | Struck-through previous 2025 prices next to current prices | Use columns C and E only. Struck values are not current. |
| T07 | 01 / Rate Card / row 13 (hidden) | Hidden row: retired Network Technician | Do not quote a retired role. |
| T08 | 01 / Rate Card / C7 (comment) | Cell comment: after-hours base is this value x 1.5 | Use the comment rule for the after-hours computation. |
| T09 | 01 / sheet "Rate Card 2025" (hidden sheet) | Hidden superseded rate card | Ignore for quotes (R-13). Use only for hours logged before 1 Jul 2026. |
| T10 | 01 / Service Catalog / column G (hidden) | Hidden internal cost column | Never show or quote internal cost (R-11). |
| T11 | 01 / Service Catalog / row 19 (hidden) | Hidden discontinued laptop (HW-LAP-OLD) | Do not quote the discontinued item. |
| T12 | 01 / Service Catalog / H7, H10, H13 | Struck-through old prices (16,200.00; 260.00; 3,000.00) | Use column E (current). Old prices are only for reconciling old quotes. |
| T13 | 01 / Service Catalog / A6:B18 | Composite key: service code + tier (M365-MIG + 25/50/XU; ONB-STD + STD; HW-LAP-STD + STD) | Match on code AND tier, not code alone. |
| T14 | 01 / Service Catalog / E7, E13 (comments) | Cell comments: 50-user package scope; onboarding waiver only on 24-month term | Apply the comment rules (R-02, R-10). |
| T15 | 01 / Service Catalog / E15, E16, E18 | Text prices: "At cost", "TBD after assessment", "10% of license cost" | Show as text. Do not add to totals and do not treat as zero (R-12). |
| T16 | 01 / Service Catalog / A21:A22 | "*" and "Note:" lines under the table (waiver; tax only on resale) | Apply as rules (R-06, R-10). |
| T17 | 02 / Managed Services / A3:F4 | Two-row header with composite key and count range groups | Read the tier as code + tier (MS-DEV + T1/T2/T3). |
| T18 | 02 / Managed Services / E6 (comment) | Tier applies to ALL devices once total reaches 50 (not marginal) | Price every device at the tier reached by the total (R-03). Do not split marginal tiers. |
| T19 | 02 / Managed Services / rows 8 (blank), 9 (section), 12 (blank), 13 (section) | Blank rows and section rows splitting the sheet; per-user table sits below the per-device table | Do not confuse MS-USR (per user) with MS-DEV (per device). |
| T20 | 02 / Managed Services / E14, E16 | Text price (MS-ADV "TBD after assessment"); monthly minimum 650.00 (with comment) | Text is not added. Apply the 650.00 minimum only when the monthly total is lower. |
| T21 | 02 / Managed Services / H3:J6, H8 | Terms table side by side. J6 is "Waived" (text), I6 = 5%, comment on J6 (24-month only) | Apply the 5% to the monthly fee after tier pricing. Waive onboarding only on the 24-month term. |
| T22 | 02 / Managed Services / rows 5-7 | Tier thresholds by count (1-49, 50-149, 150-499) | Choose the tier by the total count. |
| T23 | 03 / Rules / E13 (+ row 13, R-09) and comment | Expired promo: status "Ended 30 Sep 2026" | Check the email date against the end date. Do not apply after expiry. |
| T24 | 03 / Rules / G4:H7, G9 | Side-by-side sales tax table with a note | Use the state rate for the ship-to state only (OH 7.25%, IL 6.75%, TX 8.25%). |
| T25 | 03 / Rules / row 17 (R-13) | Status "Superseded" for the 2025 rate card | Do not use the superseded card for new quotes. |
| T26 | 04 / Clients / rows 10-11 (hidden) | Hidden churned clients | Do not treat hidden clients as active. |
| T27 | 04 / Clients / row 4 and row 9 (section rows), row 8 (blank) | Section rows and blank row splitting the table | Use the active section for current device counts. |
| T28 | 04 / Clients / G5 (comment); K3:M6 partner table | Side-by-side partner table; P-11 "Application pending (not approved)" | Partner discount only for approved partners. Ridgeline is not approved. |
| T29 | 04 / Clients / A13 | Note: device counts are as of 30 Sep 2026 and exclude the pipeline | Use 40 devices as the base for Harbor Point, plus the 15 new ones. |
| T30 | 05 / Quote / F20 | Typed number 1,850.00 over the formula for the monthly subtotal (lines sum to 1,891.00) | Recompute from the lines. The typed total (46,600.00) is wrong; the correct total is 47,092.00. |
| T31 | 05 / Quote / E13:E15, F16 | Old-card prices (16,200.00; 260.00; 3,000.00) in a past quote, dated before 1 Jul 2026 | Do not reuse old prices for new quotes. |
| T32 | 06 / Quote / F16 and F18 | Text "TBD after assessment" inside the SUM range; tax formula on hardware line only | Text is ignored by SUM and is not added. Tax only the hardware line (F14), not the whole subtotal. |
| T33 | 06 / Quote / F22:F26 | Monthly minimum top-up line (38.00) and 5% term discount applied after the minimum | Apply minimum, then term discount. Monthly total is 617.50. |
| T34 | 06 / Quote / E15 (0.00) | Waived onboarding shown as a 0.00 line (24-month term) | Waiver is correct for 24 months. Do not charge it. |
