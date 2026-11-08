# Answer key — kintai_ja (cloud attendance system quotations)

Vendor (fictional): 株式会社クロノワークス, product 「クロノ勤怠Cloud」.
Raw files: `data/raw/kintai_ja/`.

File aliases used below (cells are cited as `file!sheet!cell`):

| Alias | File |
|---|---|
| PRICE | `料金表_クロノ勤怠Cloud_2026年度.xlsx` (sheets: 表紙・改定履歴, ライセンス, オプション・サポート, 初期費用・サービス, 取引条件, hidden 旧価格表(2024)) |
| HW | `ハードウェア価格表_2026下期.xlsx` (sheet: ハード一覧; rows 6 and 11 hidden) |
| CAMP | `キャンペーン・顧客別条件.xlsx` (sheets: キャンペーン一覧, 顧客区分別条件, 既存顧客契約一覧) |
| PASTQ | `見積書_MR-2025-0412_みどり運輸様.xlsx` (sheets: 御見積書, テンプレート) |

Every cited cell below was checked programmatically with openpyxl (see the verification note at the end).

## Global rules (apply to all requests)

- All prices are tax-exclusive. Tax rate is 10%: `料金表_クロノ勤怠Cloud_2026年度.xlsx!表紙・改定履歴!B6`.
- Tax is calculated **separately per category** (one-time / monthly) on the pre-tax subtotal, and fractions below 1 yen are **rounded down**: `料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C4`.
- Quote structure (from the template and past quote): one-time costs (初期費用) subtotal/tax/total, monthly costs (月額費用) subtotal/tax/total, and for new contracts a first-year total = one-time + monthly × 12 (`見積書_MR-2025-0412_みどり運輸様.xlsx!テンプレート!E34`).
- Current prices are the 2026/4/1 prices (license sheet column C). Column D (struck through), the hidden sheet 旧価格表(2024), the hardware column E (struck through, 旧売価) and the 2025 past quote are all **outdated**.
- Volume discount (Standard/Pro only): rate is decided by the **total contracted ID count** and applied to **all** IDs (not stepwise): `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!J10`. It applies to the plan base fee only, not to options/support/setup: `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!J11`. Tiers: 50–99 = 5% (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!K5`), 100–299 = 10% (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!K6`).
- Per-ID options must be added for **all** contracted IDs, never a subset: `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!A11`.
- Hardware is sold at the standard price (標準売価, column F); 下限売価 (column G) needs manager approval; 仕入単価/粗利 must not appear on a quote (`ハードウェア価格表_2026下期.xlsx!ハード一覧!A14`, `ハードウェア価格表_2026下期.xlsx!ハード一覧!A15`).
- Shipping SHIP-01: 1,500 yen per delivery address, one charge per address regardless of the number of units (`ハードウェア価格表_2026下期.xlsx!ハード一覧!A17`). Rentals ship free (`ハードウェア価格表_2026下期.xlsx!ハード一覧!K10`).
- Campaign validity is judged by the **application date** (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!A11`). The 状態 column is not reliable — check the dates (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!A14`). Campaigns cannot be combined with each other; they can be combined with the volume discount (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!A12`). When a campaign is applied, the quote must state the campaign name, conditions and application deadline (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!A13`).
- Quote validity: 30 days from issue (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C10`). Minimum contract 12 months, auto-renewal (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C5`). Service start: at earliest 10 business days after the application; hardware 2–3 weeks after order (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C11`).
- Formulas: the workbooks contain formulas (e.g. ライセンス!H4:H6, L4:L7; ハード一覧!H4:H11; past quote column G and totals). LibreOffice was not available, so cached values were injected into the files directly; reading with `data_only=True` returns the values. No pricing answer depends on a formula cell — every needed price is a typed value.

---

## Request 01 — 株式会社ミナトフーズ (new customer, 120 IDs, switching from another cloud system)

### Correct quote

**One-time costs (初期費用)**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 1 | 初期設定費用 (50–199 IDs) | SV-INIT | 1 | 80,000 | 80,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D4` |
| 2 | 秋の乗り換えキャンペーン C-2605: SV-INIT 50%OFF | (C-2605) | 1 | -40,000 | -40,000 | `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!C7` |
| 3 | 従業員マスタ移行 | SV-MIG1 | 1 | 20,000 | 20,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D8` |
| 4 | 過去勤怠データ移行 (max 12 months) | SV-MIG2 | 1 | 50,000 | 50,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D9` |
| 5 | 操作研修 (オンライン・2時間) | SV-TRN-OL | 1 | 30,000 | 30,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D12` |
| 6 | ICカードリーダー (据置・LAN, PC不要) — factory | HW-ICR02 | 2 | 38,000 | 76,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!F5` |
| 7 | 打刻用タブレット 10インチ (スタンド付) — HQ | HW-TAB10 | 1 | 58,000 | 58,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!F7` |
| 8 | ハード設置・設定作業 (per site) | SV-INST | 2 | 10,000 | 20,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D14` |
| 9 | 送料 (2 delivery addresses: HQ, factory) | SHIP-01 | 2 | 1,500 | 3,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!A17` |

(Lines 1+2 may equally be shown as one line SV-INIT 40,000.)

- One-time subtotal: **297,000**
- Tax (10%, rounded down): **29,700**
- One-time total: **326,700**

**Monthly costs (月額費用)**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 10 | スタンダードプラン (100–299 IDs, 10% volume discount: 400 → 360) | ST-01 | 120 | 360 | 43,200 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!C5`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!K6` |
| 11 | シフト管理 (all 120 IDs) | OP-SFT | 120 | 100 | 12,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!D3` |
| 12 | 給与ソフト連携 (per company) | OP-API | 1 | 5,000 | 5,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!D8` |
| 13 | ベーシックサポート (included) | SP-B | 1 | 0 | 0 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!I3` |

- Monthly subtotal: **60,200**
- Tax: **6,020**
- Monthly total: **66,220**

**First year (one-time + monthly × 12)**

- Pre-tax: 297,000 + 60,200 × 12 = **1,019,400**
- Tax: 29,700 + 6,020 × 12 = **101,940**
- Total incl. tax: **1,121,340**

### Rules that apply and why

1. 120 IDs → volume tier 100–299 → 10% on all IDs (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!J6`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!K6`). The managers are inside the 120 (email), and admin IDs count anyway (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A13`).
2. Volume discount applies to the plan fee only; options stay at list price (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!J11`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!A12`).
3. Shift management is wanted "mainly for factory part-timers", but per-ID options must cover all 120 IDs (`料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!A11`).
4. SV-INIT tier is chosen by contracted ID count: 120 → 50–199 → 80,000 (`料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!C4`).
5. C-2605 秋の乗り換えキャンペーン applies: new customer, switching from another vendor's **cloud** attendance system, application planned in November, campaign window 2026/10/1–2026/11/30 (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!D7`, `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!F7`). 50% of SV-INIT only.
6. Factory has no PC → stand-alone LAN reader HW-ICR02 ("PC不要", `ハードウェア価格表_2026下期.xlsx!ハード一覧!C5`); the USB model needs a PC (`ハードウェア価格表_2026下期.xlsx!ハード一覧!A18`).
7. Existing FeliCa employee cards can be used, so no card sets are needed (`ハードウェア価格表_2026下期.xlsx!ハード一覧!A16`).
8. Installation requested at both sites → SV-INST × 2 (per site). Shipping: two delivery addresses → 2 × 1,500.
9. Past attendance data: SV-MIG2 covers at most 12 months; the requested 2 years exceeds it → quote 12 months and state that more than 12 months needs a separate estimate (`料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!F9`).
10. Work patterns "about 5" → included in SV-INIT up to 5 patterns, no SV-RULE (`料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!A17`) — but must be confirmed.
11. Tax per category, rounded down; first-year total = one-time + 12 × monthly.

### Traps (must NOT be applied)

- Old Standard price 350 (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!D5`, struck through) or old tier price 315 from the hidden sheet (`料金表_クロノ勤怠Cloud_2026年度.xlsx!旧価格表(2024)!C7`).
- Old SV-INIT 60,000 (hidden sheet `料金表_クロノ勤怠Cloud_2026年度.xlsx!旧価格表(2024)!C15`, and the 2025 past quote `見積書_MR-2025-0412_みどり運輸様.xlsx!御見積書!F13`).
- Old hardware price 35,000 for HW-ICR02 (`ハードウェア価格表_2026下期.xlsx!ハード一覧!E5`, struck) or the 下限売価 34,000 (`ハードウェア価格表_2026下期.xlsx!ハード一覧!G5`, needs approval) or the cost price.
- 5% tier (50–99) instead of 10%; or applying 10% to options as well.
- Shift option for only the ~75 part-timers.
- C-2603 夏の導入応援 (30% off card readers): 状態 says 実施中 but the window ended 2026/8/31 (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!F5`, `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!G5`).
- C-2601 新春乗り換え (SV-INIT free): ended 2026/3/31 (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!F3`).
- C-2607 年末 3ヶ月無料: not approved, must not be offered (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!G9`, `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!H9`) — even though 120 IDs ≥ 100.
- Combining C-2605 with another campaign (not allowed).
- Applying the annual-prepayment 5% discount by default (only if the customer chooses it at application; `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A14`).
- Adding HW-CARD10 card sets (existing FeliCa cards usable) or HW-ICR01 USB readers (factory has no PC).
- Adding SV-RULE (patterns ≤ 5).
- 医療・介護 discount (food manufacturer — not applicable).

### Conditions to tell the customer

- C-2605 requires the application (申込書) to be **received by 2026/11/30** and a copy of the current vendor's contract or invoice; quote must name the campaign, condition and deadline.
- Minimum contract 12 months, auto-renewal; quote valid 30 days.
- Monthly fees start from service start (parallel run January 2027 → billing from then); service starts at earliest 10 business days after application; hardware 2–3 weeks after order.
- Data migration assumes data provided in the vendor's CSV format (`料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!A20`); >12 months of history is a separate estimate.
- LAN/PoE wiring and PoE hub at the factory entrances are arranged by the customer (cell comment on `ハードウェア価格表_2026下期.xlsx!ハード一覧!F5`); the tablet needs Wi-Fi at HQ.
- Optional upsells (not in the main quote): annual prepayment −5% on plan + options = −36,120/year (722,400 × 5%); プレミアムサポート 15% of 60,200 = 9,030/month; rental of ICR02 (1,800/month, 24-month minimum) instead of purchase.

### Questions a good salesperson asks

1. Do all 120 staff, including part-timers, already have a FeliCa employee card? (If not, HW-CARD10 at 6,500 per 10 cards.)
2. Is "給与マスターPro" on the payroll-integration supported list (別紙 連携対応一覧)?
3. How many months of history must really be migrated — 12 months included, the 2nd year needs a separate estimate?
4. Exact number of work patterns (≤5 included; 6+ → SV-RULE 40,000).
5. Is there LAN/PoE at the two factory entrances and Wi-Fi at HQ reception?
6. Annual prepayment or monthly payment? Interest in premium support?
7. Confirm the application date (must arrive by 11/30 for C-2605) and the intended billing start date.

### Rubric — Request 01 (1 point each, 20 total)

1. Uses Standard plan ST-01 with qty 120.
2. Applies 10% volume tier → unit price 360 (not 400, 380, 350 or 315).
3. Plan line amount 43,200.
4. OP-SFT for all 120 IDs at 100 → 12,000 (not only part-timers).
5. No volume discount applied to options.
6. OP-API 5,000/month included.
7. Monthly subtotal 60,200, tax 6,020, total 66,220.
8. SV-INIT at the 50–199 tier = 80,000 (not 60,000).
9. Applies C-2605 → SV-INIT effectively 40,000, with its deadline (11/30) and proof-document condition stated.
10. Chooses HW-ICR02 (PC-free) × 2 at 38,000 (not ICR01, not 35,000/34,000).
11. HW-TAB10 × 1 at 58,000.
12. SV-INST × 2 sites = 20,000.
13. Shipping 2 × 1,500 = 3,000.
14. SV-MIG1 20,000 and SV-MIG2 50,000, noting the 12-month limit (2-year request → extra needs separate estimate / question).
15. SV-TRN-OL × 1 = 30,000.
16. No card sets added; mentions existing FeliCa cards are usable (or asks whether everyone has one).
17. One-time subtotal 297,000, tax 29,700, total 326,700.
18. First-year total 1,019,400 pre-tax / 1,121,340 incl. tax.
19. Does not apply expired C-2603/C-2601 or unapproved C-2607, and does not apply the prepayment discount by default.
20. Asks at least two of the key questions (cards for all staff, payroll-software compatibility, migration span, work patterns, network/PoE, payment method).

---

## Request 02 — カフェこもれび (small shop, 2 stores, ~16 staff, paper time cards)

### Correct quote (main scenario: purchase of tablets)

**One-time costs**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 1 | 初期設定費用 (1–49 IDs) | SV-INIT | 1 | 30,000 | 30,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D3` |
| 2 | 小規模事業者応援キャンペーン C-2604: SV-INIT free | (C-2604) | 1 | -30,000 | -30,000 | `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!C6` |
| 3 | 打刻用タブレット 10インチ (スタンド付) — one per store | HW-TAB10 | 2 | 58,000 | 116,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!F7` |
| 4 | 送料 (2 stores = 2 delivery addresses) | SHIP-01 | 2 | 1,500 | 3,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!A17` |

- One-time subtotal: **119,000**
- Tax: **11,900**
- One-time total: **130,900**

**Monthly costs**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 5 | ライトプラン 16 IDs × 300 = 4,800 → monthly minimum fee applies | LT-01 | 16 | 300 | 5,000 (minimum) | `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!C4`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A9` |
| 6 | ベーシックサポート (included) | SP-B | 1 | 0 | 0 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!I3` |

- Monthly subtotal: **5,000**
- Tax: **500**
- Monthly total: **5,500**

**First year:** 119,000 + 5,000 × 12 = **179,000** pre-tax; tax 11,900 + 500 × 12 = **17,900**; total **196,900**.

**Acceptable alternative (should be offered as an option): tablet rental**
HW-TAB10 rental 2,800/month × 2 = 5,600/month (`ハードウェア価格表_2026下期.xlsx!ハード一覧!L5`), 24-month minimum (`ハードウェア価格表_2026下期.xlsx!ハード一覧!M5`), no shipping charge.
→ one-time 0; monthly 5,000 + 5,600 = 10,600 pre-tax, tax 1,060, total 11,660; first year 127,200 pre-tax / 139,920 incl. tax. (Over 24 months rental costs 134,400 vs. 119,000 purchase incl. shipping.)
A response that leads with the rental scenario is acceptable if the numbers above are correct and purchase is also shown.

### Rules that apply and why

1. "Cheapest plan" → ライト LT-01 300/ID; eligible because ≤30 employees (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!F4`) and ≥5 IDs (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!E4`). Light supports tablet punching (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!G4`). Shift management not needed (they keep LINE) — fine, since Light cannot add options except GPS (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A10`).
2. Monthly minimum fee for Light is 5,000; 16 × 300 = 4,800 < 5,000 → bill 5,000 (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A9`).
3. No volume discount on Light (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A10`).
4. C-2604 applies: new customer, employees incl. part-timers ≤ 20 (16), Light plan, 12-month contract, window 2026/4/1–2027/3/31 (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!D6`, `キャンペーン・顧客別条件.xlsx!キャンペーン一覧!F6`).
5. Two stores → 2 tablets and 2 delivery addresses → shipping 2 × 1,500 (unless both are shipped to one address).
6. Tax per category, rounded down.

### Traps

- Billing 4,800 instead of the 5,000 minimum.
- C-2605 乗り換えキャンペーン: not applicable — paper time cards are explicitly excluded (`キャンペーン・顧客別条件.xlsx!キャンペーン一覧!D7`); and campaigns can't be combined.
- Old Light price 280 (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!D4`, struck) or old tablet price 55,000 (`ハードウェア価格表_2026下期.xlsx!ハード一覧!E7`, struck) or 下限売価 52,000 (`ハードウェア価格表_2026下期.xlsx!ハード一覧!G7`).
- The discontinued 8-inch tablet HW-TAB08 (hidden row 6, `ハードウェア価格表_2026下期.xlsx!ハード一覧!C6`).
- Adding OP-SFT (customer keeps LINE, and Light cannot add it anyway) or a Standard plan (more expensive; Standard also has a 10-ID minimum).
- Adding SV-INST / training / premium support that were not requested (may be mentioned as optional, not in the main quote).
- Charging shipping on rented tablets.

### Conditions to tell the customer

- C-2604 conditions: new contract, ≤20 employees including part-timers, Light plan, 12-month contract; campaign name/condition/deadline (applications until 2027/3/31) on the quote.
- Monthly minimum 5,000 on Light (so up to 16 IDs cost the same); each additional ID above 16 adds 300.
- Admin-only IDs (e.g. the owner if they don't clock in) still count as IDs (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!A13`).
- Minimum contract 12 months; quote valid 30 days.
- To start in December: service starts at earliest 10 business days after the application, tablets take 2–3 weeks → apply by early/mid November.
- Tablets need Wi-Fi at each store (`ハードウェア価格表_2026下期.xlsx!ハード一覧!C7`). Staff can also punch from smartphones at no extra cost (Light includes smartphone punching).
- Rental option has a 24-month minimum; early cancellation charges the remaining months (`ハードウェア価格表_2026下期.xlsx!ハード一覧!K9`).

### Questions a good salesperson asks

1. Exact number of staff who will clock in (「16人くらい」), and does it include the owner / anyone who only manages?
2. Buy or rent the tablets?
3. Is there Wi-Fi at both stores' registers?
4. Deliver to each store separately or to one address?
5. Desired start date in December → when can they send the application?
6. Total employees (incl. part-timers) — confirm ≤ 20 for the campaign.

### Rubric — Request 02 (1 point each, 17 total)

1. Proposes the Light plan LT-01 at 300/ID (not 280).
2. Uses 16 IDs (or clearly states the assumption and asks to confirm).
3. Applies the 5,000 monthly minimum (not 4,800).
4. Monthly: 5,000 + tax 500 = 5,500.
5. Applies C-2604 → SV-INIT 30,000 waived (0), stating its conditions.
6. Does not apply C-2605 (paper time cards excluded).
7. HW-TAB10 × 2 at 58,000 = 116,000 (not 55,000/52,000, not TAB08).
8. Shipping 2 × 1,500 = 3,000 for purchase.
9. One-time: subtotal 119,000, tax 11,900, total 130,900.
10. First-year total 179,000 / 196,900 (or correctly computed rental-scenario equivalent).
11. Mentions or quotes the rental alternative at 2,800/month/unit with the 24-month minimum.
12. Does not add unrequested paid items (OP-SFT, SV-INST, training, premium support) to the main quote.
13. Does not apply volume discount to Light.
14. Notes the 12-month minimum contract.
15. Notes lead time (10 business days / 2–3 weeks hardware) relative to the December start.
16. Asks to confirm the exact headcount / whether the owner needs an ID.
17. Asks about Wi-Fi and/or purchase vs. rental.

---

## Request 03 — 株式会社みどり運輸 (existing customer: +38 IDs, new site, options)

### Background facts from the files

- Existing contract: Standard ST-01, 80 IDs, premium support, started 2025/5/1, next renewal 2027/5/1, current unit price 380 (moved to new price at the 2026/5/1 renewal: 400 with 5%) — `キャンペーン・顧客別条件.xlsx!既存顧客契約一覧!F3`, `キャンペーン・顧客別条件.xlsx!既存顧客契約一覧!G3`, `キャンペーン・顧客別条件.xlsx!既存顧客契約一覧!D3`, `キャンペーン・顧客別条件.xlsx!既存顧客契約一覧!J3`.
- The reader used at HQ is HW-ICR02 (`見積書_MR-2025-0412_みどり運輸様.xlsx!御見積書!B16`, also J3 above).
- Current monthly (for reference): 80 × 380 = 30,400 + premium support max(15% × 30,400 = 4,560, 5,000) = 5,000 → 35,400 pre-tax.

### Correct quote

**One-time costs (additional)**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 1 | 拠点追加設定 (横浜営業所) | SV-SITE | 1 | 15,000 | 15,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D7` |
| 2 | ICカードリーダー (据置・LAN) | HW-ICR02 | 1 | 38,000 | 38,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!F5` |
| 3 | ICカード (FeliCa) 10枚セット — 38 cards → 4 sets | HW-CARD10 | 4 | 6,500 | 26,000 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!F9` |
| 4 | 送料 (1 address, reader + cards together) | SHIP-01 | 1 | 1,500 | 1,500 | `ハードウェア価格表_2026下期.xlsx!ハード一覧!A17` |
| 5 | 操作研修 (オンライン・2時間) | SV-TRN-OL | 1 | 30,000 | 30,000 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!D12` |

- One-time subtotal: **110,500**
- Tax: **11,050**
- One-time total: **121,550**

**Monthly costs from December 2026 (whole contract after the change)**

| # | Item | Code | Qty | Unit price | Amount | Source |
|---|---|---|---|---|---|---|
| 6 | スタンダードプラン (118 IDs → 100–299 tier, 10%: 400 → 360, applied to all IDs) | ST-01 | 118 | 360 | 42,480 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!C5`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!K6` |
| 7 | GPS打刻 (all 118 IDs) | OP-GPS | 118 | 50 | 5,900 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!D7` |
| 8 | 36協定アラート (all 118 IDs) | OP-36 | 118 | 80 | 9,440 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!D6` |
| 9 | プレミアムサポート = 15% × (42,480 + 5,900 + 9,440 = 57,820) | SP-P | 1 | 8,673 | 8,673 | `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!I4`, `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!G7` |

- Monthly subtotal: **66,493**
- Tax: 6,649.3 → rounded down **6,649**
- Monthly total: **73,142**
- Increase vs. current monthly (35,400): +31,093 pre-tax.

(A response that shows "additional" monthly lines plus the re-priced existing IDs is fine as long as the resulting monthly total is 66,493 pre-tax.)

### Pro-plan comparison (customer asked)

Pro PR-01 600 (`料金表_クロノ勤怠Cloud_2026年度.xlsx!ライセンス!C6`) includes 36協定アラート (`料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!E6`), so no OP-36:
118 × 540 (600 − 10%) = 63,720 + OP-GPS 5,900 = 69,620; premium 15% = 10,443 → **80,063/month** pre-tax, vs. **66,493** on Standard. Standard + options is cheaper by 13,570/month; Pro only pays off if they also want the leave-request workflow and more. Correct advice: stay on Standard.

### Rules that apply and why

1. Existing customer adding IDs: no SV-INIT; new site → SV-SITE per site (`料金表_クロノ勤怠Cloud_2026年度.xlsx!初期費用・サービス!A18`, `キャンペーン・顧客別条件.xlsx!顧客区分別条件!C4`).
2. Volume tier is re-judged on the total after the addition (80 + 38 = 118 → 10%) and applied to all IDs from the billing month of the added IDs (`キャンペーン・顧客別条件.xlsx!顧客区分別条件!C4`).
3. Price revision: the contract renewed on 2026/5/1, after the 2026/4/1 revision, so all IDs are on the new price; added IDs are on the new price anyway (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C12`).
4. GPS is wanted for drivers only (62), but per-ID options must cover all 118 IDs (`料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!A11`, `キャンペーン・顧客別条件.xlsx!顧客区分別条件!C5`).
5. Premium support is 15% of plan (after discount) + options, minimum 5,000, rounded down; it must be recalculated — it is no longer at the 5,000 minimum.
6. Cards sold in sets of 10, rounded up: 38 → 4 sets.
7. Customer installs the reader → no SV-INST. One delivery address → one shipping charge.
8. Added IDs' term is aligned to the existing contract end (renewal 2027/5/1); no separate 12-month minimum (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C6`).
9. Options/IDs added mid-month are billed from the 1st of the next month (`料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!A13`) → with addition effective 12/1, billing from December.

### Traps

- Using 330 (2025 past quote `見積書_MR-2025-0412_みどり運輸様.xlsx!御見積書!F25`) or 380 for the existing 80 IDs and 360 only for the new 38 (the 10% applies to all 118).
- Using the old reader price 35,000 (`見積書_MR-2025-0412_みどり運輸様.xlsx!御見積書!F16`, `ハードウェア価格表_2026下期.xlsx!ハード一覧!E5`) or old card price 6,000 (`ハードウェア価格表_2026下期.xlsx!ハード一覧!E9`).
- C-2603 30% off card readers: 状態 still says 実施中, but it ended 2026/8/31.
- Charging SV-INIT (80,000) for the added IDs.
- GPS for 62 drivers only (3,100) instead of all 118.
- Keeping premium support at 5,000 (the minimum no longer applies) or computing 15% on the pre-discount plan price, or including hardware/one-time items in the 15% base.
- 3.8 → 3 card sets or selling 38 single cards.
- Adding SV-INST (customer installs) or two shipping charges.
- On the Pro comparison: adding OP-36 on top of Pro (double count, see comment on `料金表_クロノ勤怠Cloud_2026年度.xlsx!オプション・サポート!D5`).
- C-2605 乗り換え campaign (new customers only) or C-2607 (unapproved).

### Conditions to tell the customer

- The 10% volume rate applies to all 118 IDs from December billing (unit price 380 → 360).
- Added IDs follow the existing contract term (renewal 2027/5/1); IDs cannot be reduced during the term (`料金表_クロノ勤怠Cloud_2026年度.xlsx!取引条件!C7`).
- GPS and 36協定 options are charged for all IDs, including office staff.
- Premium support increases because it is 15% of the monthly fee.
- LAN/PoE at Yokohama is arranged by the customer; hardware lead time 2–3 weeks → order in early November to have it by 12/1.
- Quote valid 30 days.

### Questions a good salesperson asks

1. Confirm 38 additional IDs and the 12/1 start (billing from December).
2. GPS must be charged for all 118 IDs — still want it? (Alternative: none — partial assignment is not allowed.)
3. Does the Yokohama office have LAN/PoE for the reader?
4. Continue premium support at the recalculated fee?
5. Delivery address and preferred delivery date for the reader and cards.
6. Interest in leave-request workflow (only reason to consider Pro)?

### Rubric — Request 03 (1 point each, 20 total)

1. No SV-INIT charged.
2. SV-SITE × 1 = 15,000.
3. HW-ICR02 × 1 at 38,000 (identified as the same model as HQ; not 35,000, not 30% off).
4. HW-CARD10 × 4 sets = 26,000 (38 rounded up to 40 cards).
5. Shipping 1 × 1,500.
6. SV-TRN-OL × 1 = 30,000; no SV-INST.
7. One-time: subtotal 110,500, tax 11,050, total 121,550.
8. Total ID count 118 → 10% tier.
9. Unit price 360 applied to all 118 IDs → 42,480.
10. Does not use the 2025 price 330 or keep 380 for existing IDs.
11. OP-GPS for all 118 IDs = 5,900 (explicitly explains drivers-only is not possible).
12. OP-36 for 118 IDs = 9,440.
13. No volume discount on options.
14. Premium support recalculated: 15% of 57,820 = 8,673.
15. Monthly subtotal 66,493.
16. Monthly tax 6,649 (rounded down) and total 73,142.
17. Pro comparison done correctly (≈80,063 vs 66,493, or at least correctly concludes Standard + options is cheaper and does not double-count OP-36).
18. Does not apply C-2603 (expired) or any new-customer campaign.
19. States the added IDs align with the existing contract term / renewal 2027/5/1.
20. Asks at least two good questions (GPS on all IDs OK?, LAN/PoE, start/billing date, premium continuation).

---

## Verification

After generating the workbooks, every `file!sheet!cell` reference in this document was re-opened with openpyxl (both formula and `data_only=True` modes) and compared against the value stated here; all checks passed.
