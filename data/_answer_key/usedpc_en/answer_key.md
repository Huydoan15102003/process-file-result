# Answer key – ReBoot Tech Co., Ltd. (used PC shop) test files

Reference date: 29/10/2026. All files in `data/raw/usedpc_en/`. Cell refs are `file › sheet!cell`. Sales prices are USD excl. VAT 10%; repair prices INCLUDE VAT; buyback has no VAT.

## 1. Files, sheets and tables

### ReBoot_Sales_Price_List_2026_v3.xlsx

Sales price list v3 (master of selling prices, options, services, discounts, promos).
- Defined name `VAT` = `='Read me'!$C$8` – VAT rate 10%, used by Desktops!F5:F22

#### Sheet `Read me`

cover page: version, VAT rate, grade definitions, general rules, revision log

- Table `B11:D14` – header row(s) 11; one row = one condition grade; key = B (Grade); title at B10
- Table `B21:E25` – header row(s) 21; one row = one version of the price list; key = B (Ver.); title at B20
- Merged: `A1:H1`
- Comment C8 (Tom): "VAT changed from 8% to 10% in 2025 – Tom"
- Rule/note A2: "Version 3  |  effective 01/09/2026  |  valid until 31/12/2026 or until next version"
- Rule/note B5: "All prices in USD and EXCLUDE VAT unless the column says otherwise."
- Rule/note B6: "Price incl. VAT = price x (1 + VAT).  VAT rate below is used by formulas (name: VAT)."
- Rule/note B16: "All laptops and desktops are delivered with Windows 11 Pro (refurbished licence) clean-installed at no charge. Apple: latest macOS."
- Rule/note B17: "Stock availability: check the STOCK file (Stock_Master). A price in this list does not mean the item is in stock."
- Rule/note B18: "Quotes are valid 14 days. Orders over 50 units: ask Tom."
- TRAP C24: date typed as text '12/06/26' while other dates in C22:C25 are real dates
- TRAP Read me sheet: two tables on one sheet (grades B11:D14, revision log B21:E25) plus free-text rules in column B

#### Sheet `Laptops`

laptop selling prices by grade, grouped by brand

- Table `B4:L26` – header row(s) 4-5 (two-row header; H4:J4 merged over A/B/C); one row = one laptop model with base spec and price per grade (A/B/C); key = B (Code); title at A1; sections: section rows 6 LENOVO, 14 DELL, 20 HP, 25 APPLE (merged B:L)
- Merged: `A1:L1`, `B4:B5`, `C4:C5`, `D4:F4`, `G4:G5`, `H4:J4`, `K4:K5`, `L4:L5`, `B6:L6`, `B14:L14`, `B20:L20`, `B25:L25`
- Hidden row 11: discontinued ThinkPad T470 (still has prices)
- Hidden columns K:K: previous (v2) Grade A price kept in a hidden column
- Grouped (outline) rows 7-12: LENOVO model rows (outline level 1)
- Grouped (outline) rows 15-18: DELL model rows (outline level 1)
- Grouped (outline) rows 21-23: HP model rows (outline level 1)
- Grouped (outline) rows 26-26: APPLE model rows (outline level 1)
- Comment I22 (Tom): "manual price, formula would give 399. Keep 409 – Tom 01/09"
- Rule/note A2: "eff. 01/09/2026 (v3)"
- Rule/note B29: "1) Grade C = 30 days warranty only, NO extended warranty, NO volume discount."
- Rule/note B30: "2) Upgrades (RAM/SSD): see sheet 'Options & Services'. Price = laptop price + upgrade."
- Rule/note B31: "3) Promo prices Oct–Nov: see 'Promo Oct-Nov' (grade A only)."
- Rule/note B32: "4) Old T470 / E480 removed from list 09/2026 – if any left sell at Grade C price of T480 (ask Tom)."
- TRAP J18: price stored as TEXT '369' (number-as-text)
- TRAP I22: Grade B price is a typed value (409) inside a column where neighbours are formulas (formula would give 399)
- TRAP row 11: hidden row with discontinued model L-T470 still priced 249/219/189
- TRAP B13, B19, B24, B27: blank spacer rows between brand sections; section title rows 6,14,20,25 are merged B:L
- TRAP E15:E18 vs E7:E12, F21:F23: units written differently: '8 GB' (Dell) vs '8GB' (Lenovo); HP SSD as '256' with no unit
- TRAP I/J columns: Grade B/C are formulas =ROUND(H*0.9/10,0)*10-1 and =ROUND(H*0.76/10,0)*10-1 for Lenovo/HP, but typed numbers for Dell, Apple, T470

#### Sheet `Desktops`

desktop selling prices, one row per model x grade, model cells merged vertically

- Table `A4:H22` – header row(s) 4; one row = one model x grade; model/code/spec/form factor/remarks merged over 3 rows (A,B,C); key = B (Code, merged – only first row of each block holds it) + D (Grade); title at A1
- Merged: `A5:A7`, `B5:B7`, `C5:C7`, `G5:G7`, `H5:H7`, `A8:A10`, `B8:B10`, `C8:C10`, `G8:G10`, `H8:H10`, `A11:A13`, `B11:B13`, `C11:C13`, `G11:G13`, `H11:H13`, `A14:A16`, `B14:B16`, `C14:C16`, `G14:G16`, `H14:H16`, `A17:A19`, `B17:B19`, `C17:C19`, `G17:G19`, `H17:H19`, `A20:A22`, `B20:B22`, `C20:C22`, `G20:G22`, `H20:H22`
- Rule/note A24: "Monitor not included – see 'Options & Services' (Monitors & accessories)."
- Rule/note A25: "OptiPlex 7040 / 6th gen: buyback only, NOT for resale (sell as parts)."
- TRAP A5:C22, G5:H22: vertically merged cells: code only in rows 5,8,11,14,17,20; rows below are empty inside the merge
- TRAP F5:F22: incl.-VAT price uses defined name VAT (='Read me'!$C$8)

#### Sheet `Options & Services`

four tables: upgrades, services, monitors & accessories, delivery

- Table `B4:F11` – header row(s) 4; one row = one upgrade, price for laptop and for desktop; key = B (Code); title at B3
- Table `H4:L11` – header row(s) 4; one row = one service; key = H (Code); title at H3
- Table `B16:F22` – header row(s) 16; one row = one accessory / monitor; key = B (Code); title at B15; note: column E is an empty column with blank header
- Table `H16:L19` – header row(s) 16; one row = one delivery zone; key = H (Zone); title at H15
- Merged: `B3:F3`, `H3:L3`, `B15:F15`, `H15:L15`
- Hidden row 6: old RAM 8→16 price (49/45) valid until 31/08/2026; same code as row 5
- Comment J5 (Tom): "8%?? it was 10% last year – Tom"
- Rule/note B12: "Upgrade price is per unit, added on top of device price. Old part is kept by ReBoot."
- Rule/note L5: "min. $20 per unit; Grade A/B only"
- Rule/note L6: "min. $35 per unit; Grade A/B only"
- Rule/note L7: "Win 11 Pro clean install itself is FREE (see Read me)"
- Rule/note L8: "up to 500 GB; +$10 per extra 100 GB"
- Rule/note L9: "min. 5 devices; customer supplies image"
- Rule/note L11: "wiping itself is free"
- Rule/note H13: "Warranty % is calculated on the device unit price BEFORE any discount; upgrades not included."
- Rule/note H20: "Free delivery for orders > $3,000 (excl. VAT) in Z1 and Z2."
- Rule/note H21: "Shop pickup free. Collection of trade-in devices is free when we deliver an order."
- TRAP row 6: hidden row with the OLD price of the same code UP-RAM8-16 (49 laptop / 45 desktop) – a lookup by code may hit either row
- TRAP J5:J11: mixed units in one Price column: J5:J6 are percentages (8%, 14%), J7:J11 are dollar amounts
- TRAP J17:K19: mixed types: numbers (15, 25, 45), text 'free', text '12/unit' and '10/unit'
- TRAP Options & Services sheet: four tables on one sheet: B3:F12, H3:L13, B15:F22, H15:L21 (two side by side, two stacked)

#### Sheet `Bulk discount`

volume discount tiers and their rules

- Table `B5:D10` – header row(s) 5; one row = one quantity tier; key = B (Min qty); title at B2
- Rule/note B3: "valid for orders placed 01/09/2026 – 31/12/2026"
- Rule/note F6: "1. Discount is on the DEVICE price only (laptops + desktops). Not on upgrades, services, monitors, accessories, delivery."
- Rule/note F7: "2. Qty = total laptops + desktops in ONE order (models can be mixed)."
- Rule/note F8: "3. Grade C devices: no discount, and they do not count in qty."
- Rule/note F9: "4. Promo-priced items: no discount, and they do not count in qty."
- Rule/note F10: "5. Not valid together with other special prices agreed by a manager."
- TRAP C14:C15: a tiny input/formula block below the tier table (LOOKUP); C14 is an example input, not data

#### Sheet `Promo Oct-Nov`

current promo (01/10–30/11/2026) and an ENDED older promo below it

- Table `A4:H8` – header row(s) 4; one row = one promo item (model + grade); key = A (Code); title at A1
- Table `A14:H17` – header row(s) 14; one row = one promo item of the ENDED back-to-school promo; key = A (Code); title at A13; status: expired 31/08/2026
- Merged: `A1:H1`, `A2:H2`, `A10:H11`, `A13:H13`
- Rule/note A2: "01 Oct 2026 – 30 Nov 2026 (while stock lasts)"
- Rule/note A10: "Promo price = Grade A only. Includes free Setup service (SV-OS). Cannot be combined with volume discount. Extended warranty can be added (calculated on promo price)."
- Rule/note A13: "BACK TO SCHOOL 2026 – 01/08/2026 to 31/08/2026 – ENDED"
- TRAP A13:H17: an expired promo table under the current one, same column layout – must not be used for current quotes
- TRAP D5:D7: Normal price is a VLOOKUP into Laptops!$B$7:$J$26 column 7 (=H, Grade A); D8 is a direct link =Desktops!E11

#### Sheet `Price changes`

log of price changes

- Table `A3:H16` – header row(s) 3; one row = one price change event; key = A+B (Date + Item); title at A1
- TRAP A5, A16: dates typed as text ('12/06/26', '14 Oct' with no year) among real dates

#### Sheet `Laptops v2 (old)` **(HIDDEN sheet: kept for reference by Linh; prices valid 01/04/2026–31/08/2026)**

previous laptop price list v2 (01/04/2026–31/08/2026)

- Table `A3:F17` – header row(s) 3; one row = one laptop model, v2 prices by grade; key = A (Code); title at A1; status: superseded by v3 on 01/09/2026
- TRAP whole sheet: HIDDEN sheet with superseded v2 prices, different column layout (Grade A/B/C in C:E)

#### Sheet `lists` **(HIDDEN sheet: data validation source lists)**

dropdown lists

- Table `A1:A3` – header row(s) none; one row = one grade code; key = A
- Table `B1:B4` – header row(s) none; one row = one delivery zone code; key = B

### Stock_Master_2026.xlsx

Inventory master: one row per device (or per batch), model master, pasted price reference, summary.

#### Sheet `Stock`

device-level stock list (plus a few batch rows with Qty > 1)

- Table `A4:Q50` – header row(s) 4-5 (E4:H4 "Specs" and I4:J4 "Condition" merged over sub-headers); one row = one physical device, OR one batch when Qty > 1 (rows with Stock ID starting B-); key = A (Stock ID); title at A1
- Merged: `A4:A5`, `B4:B5`, `C4:C5`, `D4:D5`, `K4:K5`, `L4:L5`, `M4:M5`, `N4:N5`, `O4:O5`, `P4:P5`, `Q4:Q5`, `E4:H4`, `I4:J4`
- Hidden row 6: RB-0960 status Sold – row hidden instead of deleted
- Hidden row 25: RB-0975 status Sold – row hidden instead of deleted
- Hidden row 35: RB-1101 status Sold – row hidden instead of deleted
- Comment O4 (Minh): "from PriceRef sheet"
- Rule/note A2: "Updated: 27/10/2026 by Minh.  Status: In stock / Reserved / Repair / QC / Sold / Parts.  Qty empty = 1"
- TRAP K column: Qty is blank for most single devices (blank = 1, see A2), 1 for some, and 5/6/8/10/12 on batch rows
- TRAP L column: location written inconsistently: 'Shop 1'/'Shop1', 'Shop 2'/'S2', 'Warehouse'/'WH'
- TRAP M column: status case differs ('In stock' vs 'in stock'); statuses Reserved/Repair/Sold/Parts
- TRAP J column: battery health mixed: text '88%', numbers 0.83/0.78 formatted as %, ranges '75-90%', 'n/a', '-'
- TRAP F,G columns: RAM '8GB'/'8 GB'/'8G'/'16 GB'; storage '256GB SSD'/'512 SSD'/'256GB'/'500GB HDD'
- TRAP I15: grade 'B+' is not a valid grade (validation list A/B/C) – List price O15 returns empty
- TRAP O column: header says 'List price' but it is INDEX/MATCH into PriceRef = OLD v2 prices, not current v3
- TRAP P column: same dates shown in two number formats (dd/mm/yyyy and d-mmm-yy)
- TRAP C column: model name is a formula (VLOOKUP into Models!$A$4:$C$25), not typed

#### Sheet `Models`

model master (codes used by Stock, price list, buyback, quotes)

- Table `A3:J24` – header row(s) 3; one row = one product model; key = A (Code); title at A1; note: row 25 is blank; row 26 (H-640G8) was added later below the gap and is OUTSIDE the lookup range used by Stock!C
- TRAP A25:A26: blank row then a late-added model H-640G8, outside Stock!C VLOOKUP range Models!$A$4:$C$25

#### Sheet `PriceRef`

price reference pasted from price list v2 (stale)

- Table `A3:D23` – header row(s) 3; one row = one model, v2 selling price per grade; key = A (Code); title at A1; status: STALE: v2 prices, current list is v3
- Rule/note A1: "Prices pasted from Price List v2 (01/04/2026) – TODO update to v3 !!"
- TRAP whole sheet: stale copy of the v2 price list; Stock!O (List price) looks up here, so it shows v2 not v3 prices

#### Sheet `Summary`

counts by location and grade (COUNTIFS on Stock)

- Table `A4:B8` – header row(s) 4 (title A3:B3 merged); one row = one location; key = A (Location); title at A3
- Table `D4:F8` – header row(s) 4 (title D3:F3 merged); one row = one grade; key = D (Grade); title at D3
- Merged: `A3:B3`, `D3:F3`
- Rule/note A11: "NB: counts ROWS – batch rows count as 1, check Qty col! Also Shop1 / S2 / WH not counted (spelling). – Linh"
- TRAP B5:B8, E5:F8: COUNTIFS counts rows, not Qty, and misses the spellings Shop1/S2/WH; F (cost) ignores Qty too – totals are wrong vs reality
- TRAP Summary sheet: two small tables side by side (A3:B8 and D3:F8)

#### Sheet `dropdowns` **(HIDDEN sheet: validation lists for Stock!I and Stock!L)**

validation lists

- Table `A1:C6` – header row(s) none; one row = list values (A grades, B locations, C statuses); key = -

### Buyback_TradeIn_Prices_Sep2026.xlsx

Buy-back / trade-in offer table (what ReBoot pays customers for used PCs).

#### Sheet `Laptops`

laptop buyback offers by condition, grouped by CPU generation; deductions table on the right

- Table `A4:H25` – header row(s) 4-5 (D4:G4 "Offer by condition" merged over A/B/C/Not working); one row = one laptop model (or generic group) with max buyback per condition; key = A (Code); title at A1; sections: section rows 6, 14, 20, 22 merged A:H
- Table `J4:M12` – header row(s) 4; one row = one defect / missing item and its deduction; key = J (Issue); title at J3
- Merged: `A1:H1`, `A4:A5`, `B4:B5`, `C4:C5`, `D4:G4`, `H4:H5`, `A6:H6`, `A14:H14`, `A20:H20`, `A22:H22`, `J3:M3`
- Grouped (outline) rows 7-13: Intel 8th gen rows
- Grouped (outline) rows 15-19: Intel 10th / 11th gen rows
- Grouped (outline) rows 21-21: Apple rows
- Grouped (outline) rows 23-25: Other / older rows
- Rule/note A2: "valid from 15/09/2026 – review every month!!  Prices = MAX we pay (USD, no VAT)"
- Rule/note J14: "Total deductions cannot bring the price below the parts value (column G) – then pay the parts value."
- TRAP E7:F21: B and C offers are formulas =MROUND(D*0.8,5) and =MROUND(D*0.55,5); D (A price) and G are typed
- TRAP D25:G25: text 'ask' instead of numbers
- TRAP Laptops sheet: two tables side by side: price table A4:H25 and deductions J3:M12 (+ rule J14)
- TRAP K5:L12: deductions are negative numbers mixed with text 'n/a' and 'DO NOT BUY'

#### Sheet `Desktops`

desktop buyback offers (different layout and column names than Laptops)

- Table `A3:G11` – header row(s) 3; one row = one desktop model with max buyback per condition; key = B (Code) – note Model is in column A here, Code in B; title at A1
- Rule/note A13: "Monitors: we do not buy monitors < 22". 22-24" FHD: $10-20 depending on condition."
- Rule/note A14: "Prices are for the PC only (no monitor / keyboard / mouse)."
- TRAP A3:G3: column names differ from Laptops sheet: 'Cond. A' / 'Dead' instead of 'A' / 'Not working / parts'; Model before Code
- TRAP A2: date written as text '15.09.26'
- TRAP B11: code is an em dash '—' for the generic row

#### Sheet `Calculator`

single-offer calculator for laptops (inputs + formulas)

- Table `B3:D15` – header row(s) none (label/value form); one row = label in B, input or result in C, deduction amount in D; key = B (label); title at A1; note: example filled with H-840G5, grade B, no charger, trade-in = Y
- Rule/note B17: "only for laptops – desktops see sheet Desktops"
- TRAP C3:C13: yellow cells are example inputs, not master data

#### Sheet `Rules`

buyback / trade-in rules as numbered text

- Table `A3:B10` – header row(s) none; one row = one numbered rule; key = A (rule no.); title at B1
- Rule/note B3: "Grades: A = fully working, light wear. B = working, visible wear. C = working, heavy wear or small defect. Not working = does not power on / no display / board fault."
- Rule/note B4: "Offers are MAXIMUM prices. Staff may offer less (heavy dirt, missing screws, stickers)."
- Rule/note B5: "TRADE-IN BONUS: +10% on the total buyback value when the customer buys at least one device from us in the same transaction. Bonus is store credit only (not cash). Max bonus $100 per transaction."
- Rule/note B6: "Buyback amounts have no VAT. On a trade-in, the credit is deducted from the invoice total INCLUDING VAT."
- Rule/note B7: "We do not buy: BIOS / iCloud locked, reported stolen, seller without ID. Minimum $5 per device."
- Rule/note B8: "Business sellers: 5+ devices in one lot = +5% on the lot (manager OK). Invoice from seller needed."
- Rule/note B9: "Data wiping is free. Erasure certificate: $5 per device (price list code SV-WIPE)."
- Rule/note B10: "Collection of trade-in devices is free if we deliver an order to the same address; otherwise customer brings them in."

#### Sheet `Jun26 (old)` **(HIDDEN sheet: superseded by the 15/09/2026 table)**

previous buyback prices (June 2026)

- Table `A2:D15` – header row(s) 2; one row = one laptop model, OLD June buyback prices; key = A (Code); title at A1; status: superseded
- TRAP whole sheet: HIDDEN sheet with older, higher buyback prices (values typed, no formulas)

### Repair_Price_Table_2026.xlsx

Repair price table: labour rates, parts list with stock, common repair menu (all prices incl. VAT).

#### Sheet `Labour`

labour rates by job level for laptop / desktop + surcharges & rules

- Table `A4:F9` – header row(s) 4; one row = one labour level with laptop and desktop rate; key = A (Code); title at A1
- Merged: `A13:F13`
- Comment D7 (Tom): "Laptop L2 was 35 until July – Tom"
- Rule/note A2: "All repair prices INCLUDE VAT (10%). Business customers: we can invoice ex VAT (price / 1.1)."
- Rule/note A14: "Diagnosis fee is waived if the customer goes ahead with the repair."
- Rule/note A15: "2+ jobs on the same device: labour of the 2nd and further jobs at 50% (the job with the highest labour is charged in full)."
- Rule/note A16: "Express (same or next working day): +50% on labour."
- Rule/note A17: "Standard turnaround: 3–5 working days if parts are in stock; parts on order: + supplier ETA."
- Rule/note A18: "On-site visit (business, Zone 1 only): $35 per visit + labour."
- Rule/note A19: "Data backup before repair: $20 (optional)."
- Rule/note A20: "Warranty on repairs: 90 days parts & labour (not for liquid damage)."
- TRAP D9:E9: text 'from 90' / 'from 70' instead of numbers
- TRAP Labour sheet: rate table A4:F9, a single value row 11, then free-text rules A14:A20 under a merged title A13:F13

#### Sheet `Parts`

parts price list and stock, grouped by category with SUBTOTAL rows

- Table `A4:K36` – header row(s) 4; one row = one part (rows between category title rows); category title rows and "Subtotal" rows are not parts; key = A (Part code); title at A1; sections: SCREENS: title row 5, parts 6-10, subtotal row 11; BATTERIES: title row 12, parts 13-18, subtotal row 19; KEYBOARDS: title row 20, parts 21-23, subtotal row 24; OTHER: title row 25, parts 26-33, subtotal row 34; total_row: 36
- Merged: `A5:K5`, `A12:K12`, `A20:K20`, `A25:K25`
- Hidden columns E:F: purchase cost and markup hidden (sheet is shown to customers at the counter)
- Grouped (outline) rows 6-10: SCREENS part rows
- Grouped (outline) rows 13-18: BATTERIES part rows
- Grouped (outline) rows 21-23: KEYBOARDS part rows
- Grouped (outline) rows 26-33: OTHER part rows
- Comment G18 (Linh): "fixed price agreed with customer group – do not use formula (Linh 09/26)"
- Rule/note A2: "Sell price = cost + markup, rounded up to …9 (formula). Sell prices incl. VAT. Stock value at cost."
- TRAP G18: sell price typed (59) over the formula column; formula would give 64
- TRAP E:F: hidden columns Cost and Markup; Sell price G is a formula on them =CEILING(E*(1+F),5)-1
- TRAP H11..I36: SUBTOTAL(9,...) rows inside the table, grand total uses SUBTOTAL over the whole range (ignores subtotal rows)

#### Sheet `Repair menu`

common repair jobs priced as part + labour via lookups

- Table `A4:H25` – header row(s) 4; one row = one standard repair job (one part + one labour level); key = A (Job) / C (Part code); title at A1; sections: category title rows SCREEN/BATTERY/KEYBOARD/OTHER merged A:H
- Merged: `A5:H5`, `A10:H10`, `A16:H16`, `A19:H19`
- Grouped (outline) rows 6-9: SCREEN jobs
- Grouped (outline) rows 11-15: BATTERY jobs
- Grouped (outline) rows 17-18: KEYBOARD jobs
- Grouped (outline) rows 20-25: OTHER jobs
- Rule/note A2: "Labour = laptop rate unless noted. 2 jobs on the same device: see Labour!A15"
- Rule/note A27: "Prices in this sheet are calculated from Parts + Labour. Do not overwrite! (Linh)"
- TRAP D, F columns: part price and labour are VLOOKUPs into Parts!A:G and Labour!A:D (desktop row uses Labour column E)
- TRAP C23, C24: part code '-' rows with typed 0 part price

### Quotation_Template_v4.xlsx

Blank quotation template with lookup data and terms.

#### Sheet `Quote`

blank quotation form (formulas pre-filled in 20 item rows)

- Table `A13:H33` – header row(s) 13; one row = one quotation line (rows with empty Code are unused or text-only); key = A (No., formula =ROW()-13) / B (Code); title at A5; totals: Subtotal H35, VAT H36, Total H37 (labels merged F:G)
- Merged: `A1:C3`, `E1:H1`, `E2:H2`, `E3:H3`, `A5:H5`, `B7:C7`, `B8:D8`, `B9:D9`, `B10:D11`, `F35:G35`, `F36:G36`, `F37:G37`
- Rule/note B41: "1. Prices in USD. Laptops and desktops are refurbished, Windows 11 Pro installed."
- Rule/note B42: "2. Warranty: Grade A/B 6 months, Grade C 30 days (return to shop)."
- Rule/note B43: "3. Quotation valid 14 days, subject to stock."
- Rule/note B44: "4. Business orders > $2,000: 50% deposit, balance on delivery. Individuals: payment on pickup."
- Rule/note D34: "Volume discount: enter as separate line (devices only) – see price list."
- TRAP G7: =TODAY() – stored value is the date the file was last saved (02/09/2026)
- TRAP A14:H33: unused item rows still contain formulas returning "" (empty text)
- TRAP D, F columns: description and unit price are XLOOKUPs on Code|Grade into the Data sheet unless typed over
- TRAP A1:H11: header block of merged cells: company A1:C3, address E1:H3, title A5:H5, customer B8:D8, address B10:D11

#### Sheet `Data`

lookup table for the Quote sheet (copied values of price list v3)

- Table `A3:F85` – header row(s) 3; one row = one sellable item variant (model+grade, upgrade+L/D, service, accessory, delivery zone+qty band); key = A (Key = Code|Grade/Var, a formula); title at A1; note: copied from price list v3: Laptops/Desktops prices, Options & Services; warranty % lines and promo prices are NOT in this table
- TRAP A column: lookup key is a formula =B&"|"&C; upgrades use variant L/D, services "-", delivery "1-4"/"5+"

#### Sheet `Terms`

standard sales terms (long text)

- Table `A3:B9` – header row(s) none; one row = one numbered term; key = A; title at B1
- Rule/note B3: "Prices: in USD, excl. VAT unless stated. VAT 10% added on invoice."
- Rule/note B4: "Warranty: Grade A/B 6 months, Grade C 30 days, return-to-shop. Extended warranty only for Grade A/B (+6 or +12 months)."
- Rule/note B5: "Warranty does not cover: physical damage, liquid damage, batteries after 3 months (wear part), software."
- Rule/note B6: "Returns: individuals 7 days change-of-mind (unused, all accessories). Not for business orders or upgraded units."
- Rule/note B7: "Payment: business orders above $2,000 – 50% deposit, balance on delivery; net 14 days for approved accounts."
- Rule/note B8: "Delivery: see price list zones. Risk passes on delivery."
- Rule/note B9: "Trade-in: credit from buyback is deducted from the invoice total incl. VAT (see buyback rules)."

#### Sheet `Lists` **(HIDDEN sheet: dropdown lists for Grade column)**

dropdown lists

- Table `A1:A8` – header row(s) none; one row = allowed Grade/Var values; key = A

### QT-26-0174 Hartwell Logistics.xlsx

Filled quotation sent 12/10/2026 to Hartwell Logistics (bulk order).

#### Sheet `Quote`

quotation rev2 as sent

- Table `A13:H33` – header row(s) 13; one row = one quotation line (rows with empty Code are unused or text-only); key = A (No., formula =ROW()-13) / B (Code); title at A5; totals: Subtotal H35, VAT H36, Total H37 (labels merged F:G)
- Merged: `A1:C3`, `E1:H1`, `E2:H2`, `E3:H3`, `A5:H5`, `B7:C7`, `B8:D8`, `B9:D9`, `B10:D11`, `F35:G35`, `F36:G36`, `F37:G37`
- Rule/note B41: "1. Prices in USD. Laptops and desktops are refurbished, Windows 11 Pro installed."
- Rule/note B42: "2. Warranty: Grade A/B 6 months, Grade C 30 days (return to shop)."
- Rule/note B43: "3. Quotation valid 14 days, subject to stock."
- Rule/note B44: "4. Business orders > $2,000: 50% deposit, balance on delivery. Individuals: payment on pickup."
- Rule/note D38: "rev2 – 16 units instead of 12 (customer call 11/10)"
- TRAP A14:H33: unused item rows still contain formulas returning "" (empty text)
- TRAP D, F columns: description and unit price are XLOOKUPs on Code|Grade into the Data sheet unless typed over
- TRAP A1:H11: header block of merged cells: company A1:C3, address E1:H3, title A5:H5, customer B8:D8, address B10:D11
- TRAP A16:D16: text-only line 'Options & services:' inside the item table; numbering in A jumps from 2 to 4
- TRAP F20: unit price typed 0 over the lookup (Data price for DEL-Z2|5+ is 45) because order > $3,000
- TRAP F21: discount line is a negative formula =-ROUND((H14+H15)*5%,2) – only device lines

#### Sheet `Data`

lookup table for the Quote sheet (copied values of price list v3)

- Table `A3:F85` – header row(s) 3; one row = one sellable item variant (model+grade, upgrade+L/D, service, accessory, delivery zone+qty band); key = A (Key = Code|Grade/Var, a formula); title at A1; note: copied from price list v3: Laptops/Desktops prices, Options & Services; warranty % lines and promo prices are NOT in this table
- TRAP A column: lookup key is a formula =B&"|"&C; upgrades use variant L/D, services "-", delivery "1-4"/"5+"

#### Sheet `Quote rev1` **(HIDDEN sheet: superseded revision 1 (12 units), kept hidden)**

first version of the same quote (values only)

- Table `A3:F7` – header row(s) 3; one row = one quote line of revision 1; key = A; title at A1; status: superseded by sheet Quote
- TRAP whole sheet: HIDDEN superseded revision with different quantities and pasted values

#### Sheet `margin` **(HIDDEN sheet: internal – hide before sending!)**

internal margin check (cost from stock file)

- Table `A1:F3` – header row(s) 1; one row = one device line with cost vs selling price; key = A; note: unit cost typed from Stock_Master batch rows B-2609 / B-2609b
- TRAP whole sheet: HIDDEN internal sheet with cost and margin; D2:D3 link to Quote!F14:F15

### QT-26-0181 Priya Nair.xlsx

Filled quotation sent 19/10/2026 to an individual: MacBook + services + trade-in.

#### Sheet `Quote`

quotation with a trade-in block under the totals

- Table `A13:H33` – header row(s) 13; one row = one quotation line (rows with empty Code are unused or text-only); key = A (No., formula =ROW()-13) / B (Code); title at A5; totals: Subtotal H35, VAT H36, Total H37 (labels merged F:G)
- Table `B40:H43` – header row(s) 40 (title A39:H39 merged); one row = one trade-in line (device bought from customer, or bonus); key = B (Ref); title at A39
- Merged: `A1:C3`, `E1:H1`, `E2:H2`, `E3:H3`, `A5:H5`, `B7:C7`, `B8:D8`, `B9:D9`, `B10:D11`, `F35:G35`, `F36:G36`, `F37:G37`, `A39:H39`, `F43:G43`, `F45:G45`
- Rule/note B49: "1. Prices in USD. Laptops and desktops are refurbished, Windows 11 Pro installed."
- Rule/note B50: "2. Warranty: Grade A/B 6 months, Grade C 30 days (return to shop)."
- Rule/note B51: "3. Quotation valid 14 days, subject to stock."
- Rule/note B52: "4. Business orders > $2,000: 50% deposit, balance on delivery. Individuals: payment on pickup."
- TRAP A14:H33: unused item rows still contain formulas returning "" (empty text)
- TRAP D, F columns: description and unit price are XLOOKUPs on Code|Grade into the Data sheet unless typed over
- TRAP A1:H11: header block of merged cells: company A1:C3, address E1:H3, title A5:H5, customer B8:D8, address B10:D11
- TRAP A39:H45: second table (trade-in) below the totals; final amount H45 is below the normal TOTAL H37

#### Sheet `Data`

lookup table for the Quote sheet (copied values of price list v3)

- Table `A3:F85` – header row(s) 3; one row = one sellable item variant (model+grade, upgrade+L/D, service, accessory, delivery zone+qty band); key = A (Key = Code|Grade/Var, a formula); title at A1; note: copied from price list v3: Laptops/Desktops prices, Options & Services; warranty % lines and promo prices are NOT in this table
- TRAP A column: lookup key is a formula =B&"|"&C; upgrades use variant L/D, services "-", delivery "1-4"/"5+"

### QT-26-0190_St Anne Primary School.xlsx

Filled quotation sent 22/10/2026 to a school, with an alternative option table.

#### Sheet `Quote`

quotation with an alternative option table to the right

- Table `A13:H33` – header row(s) 13; one row = one quotation line (rows with empty Code are unused or text-only); key = A (No., formula =ROW()-13) / B (Code); title at A5; totals: Subtotal H35, VAT H36, Total H37 (labels merged F:G)
- Table `J14:N22` – header row(s) 14 (title J13:N13 merged); one row = one line of the alternative offer; M20:N22 subtotal/VAT/total; key = J (Code); title at J13
- Merged: `A1:C3`, `E1:H1`, `E2:H2`, `E3:H3`, `A5:H5`, `B7:C7`, `B8:D8`, `B9:D9`, `B10:D11`, `F35:G35`, `F36:G36`, `F37:G37`, `J13:N13`
- Rule/note D39: "NB: school asked for 10 PCs – only 8 x M720q B available (batch B-2605). Option B: only 5 x 7060M in stock, 3 more mid-Nov."
- Rule/note B42: "1. Prices in USD. Laptops and desktops are refurbished, Windows 11 Pro installed."
- Rule/note B43: "2. Warranty: Grade A/B 6 months, Grade C 30 days (return to shop)."
- Rule/note B44: "3. Quotation valid 14 days, subject to stock."
- Rule/note B45: "4. Business orders > $2,000: 50% deposit, balance on delivery. Individuals: payment on pickup."
- TRAP A14:H33: unused item rows still contain formulas returning "" (empty text)
- TRAP D, F columns: description and unit price are XLOOKUPs on Code|Grade into the Data sheet unless typed over
- TRAP A1:H11: header block of merged cells: company A1:C3, address E1:H3, title A5:H5, customer B8:D8, address B10:D11
- TRAP J13:N22: second quotation table to the RIGHT of the main one (alternative, not additional)

#### Sheet `Data`

lookup table for the Quote sheet (copied values of price list v3)

- Table `A3:F85` – header row(s) 3; one row = one sellable item variant (model+grade, upgrade+L/D, service, accessory, delivery zone+qty band); key = A (Key = Code|Grade/Var, a formula); title at A1; note: copied from price list v3: Laptops/Desktops prices, Options & Services; warranty % lines and promo prices are NOT in this table
- TRAP A column: lookup key is a formula =B&"|"&C; upgrades use variant L/D, services "-", delivery "1-4"/"5+"

## 2. Relations

### Within a file (formulas)
- ReBoot_Sales_Price_List_2026_v3.xlsx: `Promo Oct-Nov!D5:D7` → `Laptops!$B$7:$J$26` (VLOOKUP(code, ..., 7, FALSE) → column H = Grade A price)
- ReBoot_Sales_Price_List_2026_v3.xlsx: `Promo Oct-Nov!D8` → `Desktops!E11` (direct link (H-800G4M Grade A ex VAT))
- ReBoot_Sales_Price_List_2026_v3.xlsx: `Desktops!F5:F22` → `'Read me'!$C$8` (defined name VAT in =ROUND(E*(1+VAT),2))
- ReBoot_Sales_Price_List_2026_v3.xlsx: `Laptops!I,J (Lenovo/HP rows)` → `Laptops!H same row` (Grade B/C derived from Grade A by formula)
- Stock_Master_2026.xlsx: `Stock!C6:C50` → `Models!$A$4:$C$25` (VLOOKUP model name by code (H-640G8 in Models!A26 is outside the range))
- Stock_Master_2026.xlsx: `Stock!O6:O50` → `PriceRef!$A$4:$D$30` (INDEX/MATCH by code (rows) and grade (header B3:D3))
- Stock_Master_2026.xlsx: `Summary!B5:B7, E5:F7` → `Stock!I,L,M,N (rows 6–60)` (COUNTIFS / SUMIFS)
- Stock_Master_2026.xlsx: `Stock!I6:I200, L6:L200 (data validation)` → `dropdowns!A1:A3, B1:B3 (hidden sheet)` (list validation)
- Buyback_TradeIn_Prices_Sep2026.xlsx: `Calculator!C5, C12` → `Laptops!$A$7:$G$25 and Laptops!$D$5:$F$5` (VLOOKUP + MATCH on the condition header)
- Buyback_TradeIn_Prices_Sep2026.xlsx: `Calculator!D8:D10` → `Laptops!K6, K5, K7` (deduction amounts)
- Repair_Price_Table_2026.xlsx: `'Repair menu'!D (part price)` → `Parts!$A$5:$G$34` (VLOOKUP part code, column 7 = Sell price)
- Repair_Price_Table_2026.xlsx: `'Repair menu'!F (labour)` → `Labour!$A$5:$D$9 (laptop) / $A$5:$E$9 (desktop row)` (VLOOKUP labour code)
- Quotation_Template_v4.xlsx and the 3 QT-26-* files: `Quote!D14:D33, F14:F33` → `Data!$A$4:$E$200` (XLOOKUP(Code&"|"&Grade) on key column Data!A (=B&"|"&C))
- QT-26-0174 Hartwell Logistics.xlsx: `margin!D2:D3 (hidden)` → `Quote!F14:F15` (direct links)

### Across files (keys and pasted copies, no external links)
- **model code (e.g. L-T14G2)** – master: Stock_Master_2026.xlsx › Models!A4:A24; used_in: ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!B7:B26, Desktops!B5:B22, Promo Oct-Nov!A5:A8, Buyback_TradeIn_Prices_Sep2026.xlsx › Laptops!A7:A21, Desktops!B4:B10, Stock_Master_2026.xlsx › Stock!B, PriceRef!A, quote files › Data!B, Quote!B
- **prices** – master: ReBoot_Sales_Price_List_2026_v3.xlsx (v3); copies: Stock_Master_2026.xlsx › PriceRef = paste of price list v2 (stale; equals hidden sheet Laptops v2 (old) for laptops), quote files › Data = paste of v3 (02/09/2026): Laptops H:J, Desktops E, Options & Services D/E (upgrades), J (services), D (accessories), delivery K/J
- **option / service codes (UP-*, SV-*, MON-*, ACC-*)** – master: ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services; used_in: quote files › Data!B, Buyback_TradeIn_Prices_Sep2026.xlsx › Rules!B9 (SV-WIPE)
- **quote numbers** – master: QT-26-0174 / 0181 / 0190 files (Quote!B7); used_in: Stock_Master_2026.xlsx › Stock!M/Q notes on reserved rows (B-2609, B-2609b, RB-1120, B-2605)
- **unit costs** – master: Stock_Master_2026.xlsx › Stock!N (batch rows B-2609 290, B-2609b 195); used_in: QT-26-0174 › margin!C2:C3 (typed copies)
- **trade-in values** – master: Buyback_TradeIn_Prices_Sep2026.xlsx › Laptops!F13 (840 G5 cond. C = 60), K6 (-10), Rules!B5 (bonus); used_in: QT-26-0181 › Quote!F41, H42
- **VAT** – master: ReBoot_Sales_Price_List_2026_v3.xlsx › 'Read me'!C8 (10%); used_in: quote files Quote!H36 (hardcoded 10%), Repair_Price_Table_2026.xlsx (prices include VAT, Labour!A2)

## 3. Customer requests

### request_01_brightline_laptops.txt – Sarah Okafor, Office Manager, Brightline Accounting (business)

**Facts in the request:**
- about 15 laptops ("around 15")
- model wish: ThinkPad T14 (= L-T14G2) or a Dell Latitude if cheaper
- i5, 16 GB RAM, 512 GB SSD (256 too small)
- condition: "look decent" (→ Grade A or B, not C)
- Windows 11 Pro set up
- longer warranty, 1 year (→ SV-WTY12)
- delivery to office on Harbour Street
- wants total incl. VAT
- needed mid-November

**Missing – ask back:**
- exact quantity (15? "around")
- grade: B acceptable or A wanted?
- delivery address / zone (Harbour Street → Z1/Z2/Z3?)
- is the free Win 11 Pro clean install enough, or do they want the paid Setup service SV-OS ($25/unit: accounts, Office, e-mail)?
- company invoice details (business → 50% deposit for orders > $2,000)
- delivery date

**Assumptions used for the answer:**
- ThinkPad T14 Gen 2 Grade B: the model the customer named, Grade B "looks decent", 16GB in base spec, and the only i5 model with 15+ units available in stock
- cheaper on paper but NOT in stock in that quantity: ThinkPad T480 B 259+45 (RAM)+39 (SSD) = 343/unit (1 unit), Latitude 5400 B 289+45+39 = 373/unit (1 unit), EliteBook 840 G7 B 409+39 = 448/unit (no B in stock) → mention as alternatives only
- T14 Gen 2 base already has 16GB → only SSD 256→512 upgrade needed
- Win 11 Pro clean install is free (Read me!B16) → no SV-OS line
- delivery Zone 1 or 2 → free because order > $3,000 (Options!H20) and Z1 5+ units free; if Zone 3 add 15 x $10 = $150
- warranty % on device price before discount, without upgrade (Options!H13)
- Dell alternative: Latitude 7420 Grade B is 489 (more expensive) and its stock batch B-2609 is reserved for QT-26-0174

**Stock check:** T14 Gen 2 Grade B available (status In stock, Qty blank=1): 17 units = 5 single rows + batch B-2610 (Qty 12); RB-1051 is Reserved. Enough for 15.

| Line | Qty | Unit | Amount | Source |
|---|---|---|---|---|
| ThinkPad T14 Gen 2, Grade B (L-T14G2) | 15 | 479.00 | 7,185.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!I9 |
| Upgrade SSD 256GB → 512GB, laptop (UP-SSD256-512) | 15 | 39.00 | 585.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!D8 |
| Extended warranty +12 months (SV-WTY12) = 14% x 479 = 67.06 (> min 35) | 15 | 67.06 | 1,005.90 | ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!J6 (rate), ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!L6 (min $35, A/B only), ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!H13 (basis) |
| Volume discount 5% on devices only (15 devices → tier 10–19) | 1 | -359.25 | -359.25 | ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!D8, rule ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!F6 |
| Delivery (order > $3,000, Zone 1/2) | 1 | 0.00 | 0.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!H20, ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!K17 |
| Windows 11 Pro clean install | 15 | 0.00 | 0.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Read me!B16 |

Subtotal excl. VAT **8,416.65**, VAT 10% **841.67**, total incl. VAT **9,258.32**

### request_02_reyes_repair.txt – Danny Reyes (private individual)

**Facts in the request:**
- Dell Latitude 5490 ("i think") – bought from ReBoot last year
- cracked screen with lines, works on external monitor
- battery lasts about 1 hour
- wants it back by Friday 30/10/2026 (mail sent Tue 27/10, drop-off Wed 28/10 at Shop 2 Riverside)

**Missing – ask back:**
- confirm exact model (label under laptop / service tag)
- touch or non-touch screen (non-touch 69 vs touch 119 part)
- battery: 3-cell 42Wh (in stock) or 4-cell 68Wh (out of stock, ETA 05/11 → not before Friday)
- is Friday a hard deadline → Express (+50% labour)?
- data backup wanted ($20)?
- any other damage from the fall (diagnosis)

**Assumptions used for the answer:**
- non-touch FHD screen (most common; ask)
- 3-cell battery because the 4-cell is out of stock (Qty 0, ETA 05/11) and Friday is wanted
- repair prices INCLUDE VAT (Labour!A2) – different from the sales price list
- multi-job rule: battery labour (lower) at 50%
- diagnosis fee $25 waived because repair goes ahead
- drop-off Wed 28/10 → Friday is 3 working days → standard turnaround (3–5 days) may make it; Express guarantees it

| Line | Qty | Unit | Amount | Source |
|---|---|---|---|---|
| Screen 14" FHD non-touch (SCR-14-FHD-30P) | 1 | 69.00 | 69.00 | Repair_Price_Table_2026.xlsx › Parts!G6 |
| Labour Level 2 – screen (laptop) | 1 | 40.00 | 40.00 | Repair_Price_Table_2026.xlsx › Labour!D7 |
| Battery Lat 5490 3-cell 42Wh (BAT-5490-3C), in stock: 2 | 1 | 39.00 | 39.00 | Repair_Price_Table_2026.xlsx › Parts!G13; qty Repair_Price_Table_2026.xlsx › Parts!H13 |
| Labour Level 1 – battery, 2nd job at 50% (20 x 50%) | 1 | 10.00 | 10.00 | Repair_Price_Table_2026.xlsx › Labour!D6, rule Repair_Price_Table_2026.xlsx › Labour!A15 |
| Diagnosis (waived) | 1 | 0.00 | 0.00 | Repair_Price_Table_2026.xlsx › Labour!D5, rule Repair_Price_Table_2026.xlsx › Labour!A14 |

Total (incl. VAT, repair prices) **158.00**

Options / variants:
- Express (+50% on labour 40+10=50): +25.0 → 183.0 incl. VAT (rule Repair_Price_Table_2026.xlsx › Labour!A16)
- 4-cell 68Wh battery instead of 3-cell: part 49 instead of 39 → 168.0 incl. VAT, but out of stock (Repair_Price_Table_2026.xlsx › Parts!K14) – not possible by Friday
- touch screen instead: part 119 → +50
- data backup $20 (Repair_Price_Table_2026.xlsx › Labour!A19)

Cross-check: Repair menu: screen Repair_Price_Table_2026.xlsx › Repair menu!G6 = 109, battery 3-cell Repair_Price_Table_2026.xlsx › Repair menu!G11 = 59 (menu shows full labour; the 50% second-job rule must be applied by hand: 109 + 59 - 10 = 158)

### request_03_kowalski_tradein.txt – Marta Kowalski, Practice Manager, Kowalski Dental Clinic (business)

**Facts in the request:**
- sell to us: 4 x Dell OptiPlex 7040 (i5, 8GB, 500GB HDD); 3 working but slow, 1 does not power on
- buy: 4 x "small HP computers that sit behind the monitor" (= HP EliteDesk 800 G4 Mini, H-800G4M)
- buy: 1 laptop for reception, "cheap but reliable"
- old PCs as part payment (trade-in)
- keeps monitors and keyboards (no accessories needed)
- needs a proper invoice (business)

**Missing – ask back:**
- condition of the 3 working OptiPlex (grade A/B/C) – offer depends on inspection; are drives/RAM still inside?
- laptop: budget / screen size? (cheapest grade B is the 12.5" X280; 14" options from 249, or promo T480 Grade A 259)
- Grade A for the HP Minis OK (promo, grade A only, until 30/11/2026)?
- data erasure certificate for patient data ($5/device, SV-WIPE) – recommended for a dental clinic
- delivery address / zone, or pickup; collection of old PCs is free when we deliver

**Assumptions used for the answer:**
- HP minis = H-800G4M Grade A at promo price 209 (valid 01/10–30/11/2026, max 10/customer, includes free setup service)
- laptop = cheapest Grade B laptop: ThinkPad X280 Grade B 219 (Grade C excluded as "reliable" → 6-month warranty)
- 3 working OptiPlex 7040 graded B (45 each); dead one = "Dead" 10; no HDD deduction (desktop prices for 7040 already assume HDD)
- volume discount: promo items do not count and are not discounted → only 1 device counts → 0%
- trade-in bonus +10% (store credit) because she buys devices in the same transaction; buyback has no VAT and is deducted from total incl. VAT
- delivery: 5 devices in Zone 1 = free (5+ units); Zone 2 would be $45, Zone 3 $50; not included
- business seller 5+ devices bonus (+5%) does NOT apply: only 4 devices

| Line | Qty | Unit | Amount | Source |
|---|---|---|---|---|
| HP EliteDesk 800 G4 Mini, Grade A – promo price | 4 | 209.00 | 836.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!E8 (period ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!A2, rules ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!A10) |
| Lenovo ThinkPad X280, Grade B | 1 | 219.00 | 219.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!I10 |
| Volume discount | 1 | 0.00 | 0.00 | ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!D6, rule ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!F9 |

Subtotal excl. VAT **1,055.00**, VAT 10% **105.50**, total incl. VAT **1,160.50**

Trade-in (no VAT):

| Line | Qty | Unit | Amount | Source |
|---|---|---|---|---|
| Dell OptiPlex 7040, Cond. B (assumed) | 3 | 45.00 | 135.00 | Buyback_TradeIn_Prices_Sep2026.xlsx › Desktops!D4 |
| Dell OptiPlex 7040, not working ("Dead") | 1 | 10.00 | 10.00 | Buyback_TradeIn_Prices_Sep2026.xlsx › Desktops!F4 |
| HDD deduction (desktop) | 0 | 0.00 | 0.00 | Buyback_TradeIn_Prices_Sep2026.xlsx › Laptops!L7 |
| Trade-in bonus 10% (store credit, max 100) | 1 | 14.50 | 14.50 | Buyback_TradeIn_Prices_Sep2026.xlsx › Rules!B5 |

Trade-in credit **159.50** deducted from the total incl. VAT (Buyback_TradeIn_Prices_Sep2026.xlsx › Rules!B6) → amount to pay **1,001.00**

Options / variants:
- erasure certificates 4 x $5 = $20 + VAT = $22.00 (SV-WIPE, ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!J11)
- if the 3 working PCs are grade C: 3 x 30 + 10 = 100, bonus 10 → credit 110

## 4. Test questions

1. **Current (v3) selling price of a Lenovo ThinkPad T490, Grade B, excl. VAT?**  
   Answer: **309**. formula =ROUND(H8*0.9/10,0)*10-1 on the Grade A price 339  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!I8
2. **Price of a ThinkPad T480 Grade A with a RAM upgrade 8→16GB, ordered on 15/10/2026 (excl. VAT)?**  
   Answer: **304**. promo price 259 applies (Grade A, Oct–Nov) + current upgrade 45 = 304  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!E5; ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!A2; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!D5
3. **A student (with student ID) ordered the same configuration (T480 Grade A + RAM 8→16GB) on 20/08/2026. What was the price excl. VAT?**  
   Answer: **298**. v2 list price 299 (hidden sheet) was overridden by the ENDED Back-to-school promo 249 (01/08–31/08, students only – Promo Oct-Nov!H15); RAM upgrade at the OLD price 49 (hidden row 6, valid until 31/08) → 298. A non-student would have paid 299 + 49 = 348  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!E15; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!D6; ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops v2 (old)!C4
4. **Price incl. VAT of an HP EliteDesk 800 G4 Mini, Grade B?**  
   Answer: **229.9**. 209 x 1.1  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Desktops!F12; ReBoot_Sales_Price_List_2026_v3.xlsx › Desktops!E12; ReBoot_Sales_Price_List_2026_v3.xlsx › Read me!C8
5. **Maximum buyback offer for an HP EliteBook 840 G5 in condition B without charger?**  
   Answer: **80**. 90 - 10 = 80 (parts floor 30 not reached)  
   Source: Buyback_TradeIn_Prices_Sep2026.xlsx › Laptops!E13; Buyback_TradeIn_Prices_Sep2026.xlsx › Laptops!K6; Buyback_TradeIn_Prices_Sep2026.xlsx › Calculator!C12
6. **Total credit for that 840 G5 if the customer buys a laptop in the same visit?**  
   Answer: **88**. 80 + 10% bonus 8 = 88, store credit only  
   Source: Buyback_TradeIn_Prices_Sep2026.xlsx › Calculator!C15; Buyback_TradeIn_Prices_Sep2026.xlsx › Rules!B5
7. **Customer price to replace the screen of a ThinkPad T490 (non-touch)?**  
   Answer: **109**. 69 part + 40 labour = 109, incl. VAT  
   Source: Repair_Price_Table_2026.xlsx › Repair menu!G6; Repair_Price_Table_2026.xlsx › Parts!G6; Repair_Price_Table_2026.xlsx › Labour!D7; Repair_Price_Table_2026.xlsx › Labour!A2
8. **Labour charge for an EXPRESS laptop screen replacement?**  
   Answer: **60**. 40 + 50% = 60  
   Source: Repair_Price_Table_2026.xlsx › Labour!D7; Repair_Price_Table_2026.xlsx › Labour!A16
9. **An order has 12 laptops, 2 of them Grade C. Which volume discount rate applies, and to which units?**  
   Answer: **5%**. Grade C does not count → 10 units → 5% on the 10 Grade A/B device prices only  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!D8; ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!F8; ReBoot_Sales_Price_List_2026_v3.xlsx › Bulk discount!F6
10. **Price of a 12-month extended warranty on a Dell Latitude 5490 Grade B?**  
   Answer: **35**. 14% x 249 = 34.86 < minimum 35 → 35  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!I15; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!J6; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!L6
11. **Can a Grade C ThinkPad T480 be sold with an extended warranty?**  
   Answer: **No**. extended warranty Grade A/B only; Grade C has 30 days  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!L6; ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!B29; ReBoot_Sales_Price_List_2026_v3.xlsx › Read me!D14
12. **How many ThinkPad T14 Gen 2 Grade B units are available to sell now (status In stock)?**  
   Answer: **17**. batch row B-2610 counts 12; RB-1051 is Reserved; location spelling varies (Shop1, WH)  
   Source: Stock_Master_2026.xlsx › Stock!A17 (Shop 1, qty 1); Stock_Master_2026.xlsx › Stock!A18 (Shop1, qty 1); Stock_Master_2026.xlsx › Stock!A19 (Shop 2, qty 1); Stock_Master_2026.xlsx › Stock!A20 (WH, qty 1); Stock_Master_2026.xlsx › Stock!A22 (Warehouse, qty 1); Stock_Master_2026.xlsx › Stock!A24 (Warehouse, qty 12)
13. **What does the stock Summary show for Shop 1, and what is the real number of in-stock units at Shop 1?**  
   Answer: **Summary shows 9; real = 10**. COUNTIFS misses 'Shop1' spelling (RB-1023); all Shop 1 rows are single units  
   Source: Stock_Master_2026.xlsx › Summary!B5
14. **Delivery charge for 6 laptops to Zone 2, order value $1,800 excl. VAT?**  
   Answer: **45**. 5+ units Z2 = 45 per order; free only above $3,000  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!K18; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!H20
15. **Total incl. VAT of quotation QT-26-0174?**  
   Answer: **7,706.38**. subtotal 7,005.80 + VAT 700.58  
   Source: QT-26-0174 Hartwell Logistics.xlsx › Quote!H37
16. **Sell price of part BAT-T14G2 and why does it not follow the formula?**  
   Answer: **59**. typed fixed price 59 (comment by Linh); formula =CEILING(38*1.6,5)-1 would give 64  
   Source: Repair_Price_Table_2026.xlsx › Parts!G18
17. **Total value of parts stock at cost?**  
   Answer: **1322**. SUBTOTAL(9) over I5:I34 = 404 + 252 + 128 + 538  
   Source: Repair_Price_Table_2026.xlsx › Parts!I36
18. **Can a MacBook Air M1 be sold with a RAM upgrade to 16GB?**  
   Answer: **No**. Apple: no upgrades possible  
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!L26; ReBoot_Sales_Price_List_2026_v3.xlsx › Options & Services!F5
19. **Stock row RB-1004 (ThinkPad T490 Grade A) shows which "List price", and what is the current price?**  
   Answer: **Stock shows 349 (v2, stale); current v3 price is 339**. Stock!O looks up PriceRef, which is a paste of price list v2  
   Source: Stock_Master_2026.xlsx › Stock!O10; Stock_Master_2026.xlsx › PriceRef!B5; ReBoot_Sales_Price_List_2026_v3.xlsx › Laptops!H8
20. **Until when is the Autumn promo valid and how many T480 can one customer buy at promo price?**  
   Answer: **30/11/2026; 10 units**.   
   Source: ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!A2; ReBoot_Sales_Price_List_2026_v3.xlsx › Promo Oct-Nov!G5
