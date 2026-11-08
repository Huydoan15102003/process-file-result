# Answer key: renovation_ja (桜川内装工房, fictional)

Generator: `data/_answer_key/renovation_ja_gen/gen.py` (totals below were computed by it).
All amounts are yen. Unit prices are tax-excluded (税抜).

## 1. Common rules used

- Price version: 材料単価表_2026改定.xlsx, sheet 材料単価, column E (2026-04 current). Column F (struck, 2025) is never used.
- Labor: 労務単価・諸経費.xlsx, sheet 労務・諸経費, B7:D9 (通常 / 夜間 / 休日).
- 夜間 = 18:00 to 05:00 work (見積作成基準 R-04). 夜間 rate = 通常 x 1.25. 休日 = Sun/holiday, x 1.35. Surcharges apply to labor only (R-06). Night and holiday do not stack (R-05).
- 直接工事費 = materials + labor + disposal (+ 小口調整 if applicable).
- 現場管理費 = 5% of 直接工事費. 諸経費 = 8% of 直接工事費 (B13, B14). Both on the same base, not compounded (R-07).
- 遠方割増 = 直接工事費 x band rate (F7:G10; R-12). Band by straight-line distance from 大田区 head office.
- 小口: if 直接工事費 < 300,000, use 300,000 and show 小口工事調整 (R-10).
- 産廃 = 撤去量 m³ x 22,000, minimum 25,000 (R-11). Removal volume: floor area x 0.005 m + wall area x 0.001 m (材料単価 sheet, I10 note).
- 税抜 total rounded DOWN to 1,000 yen (R-08). Tax = 10% of the rounded amount (R-09). Total incl. tax = rounded + tax.
- No discount unless approved (R-13).

## 2. Email 1: cafe, 2026-10-05 (email_01_cafe_2026-10-05.txt)

Customer: 合同会社ミモザ・カフェ, 品川区 (not in 顧客一覧, new customer). Floor 42.5 m2 (upper grade), wall 96.0 m2 (standard vinyl cloth), 12 downlights (standard LED), wiring +2 points (unknown feasibility). Work only at night (23:00-05:00).

| # | code | item | grade | qty | unit | unit price | amount | source |
|---|---|---|---|---|---|---|---|---|
| 1 | M-101 | フロアタイル(ビニル系) | 上位 | 42.5 | m2 | 6,800 | 289,000 | 材料単価表_2026改定 / 材料単価 / E8 |
| 2 | M-201 | ビニルクロス | 標準 | 96.0 | m2 | 1,300 | 124,800 | same / E12 |
| 3 | M-301 | LEDダウンライト(埋込) | 標準 | 12 | 箇所 | 9,500 | 114,000 | same / E18 |
| 4 | 大工 | 人工 夜間 | - | 4.5 | 人工 | 35,000 | 157,500 | 労務単価・諸経費 / 労務・諸経費 / C7 |
| 5 | 電気 | 人工 夜間 | - | 2.0 | 人工 | 37,500 | 75,000 | same / C8 |
| 6 | M-501 | 産廃処分 | - | 0.3085 | m3 | 22,000 | 25,000 (min; calc 6,787) | same / E30, min in B16 |

Excluded: 配線増設 2箇所 is 要現地調査 (no price line). Not in total.

Totals:
- 直接工事費 785,300 (materials 527,800 + labor 232,500 + disposal 25,000)
- 遠方割増 0% (Shinagawa, under 50 km)
- 現場管理費 5% = 39,265
- 諸経費 8% = 62,824
- 税抜計 887,389, rounded down to 887,000
- 消費税 10% = 88,700
- 税込合計 975,700

Rules that apply: R-01, R-02, R-04 (night band), R-05 (夜間 x1.25), R-06 (no surcharge on materials), R-07, R-08, R-09, R-11 (minimum applies), R-15 (wiring).
Rules that must NOT apply: R-05 休日 x1.35 (no Sunday/holiday work); R-12 band (0%); R-10 (direct is above 300,000); R-13 (no discount requested); R-16/R-17 (retired); 2025 prices and column F strike prices.

Trap notes for this email: M-101 grade must be 上位 (not the 2025 6,500 struck value). Night labor rate must be used, not 通常. Disposal minimum must lift 6,787 to 25,000.

Conditions to tell the customer: 夜間のみ施工 (night surcharge included); 床・壁の面積は概算のため実測後に確定; 照明配線増設は現地調査後に別途見積; 撤去材の処分量は実測で変動; 有効期限.

Questions to ask: 天井懐・既存配線の状況 (site survey for 配線増設); 実測面積 (floor, wall, with 開口 deduction); 幅木の要否 (not requested); 夜間作業の施錠・搬入経路; 営業終了時間の確認 (23:00 start assumed).

## 3. Email 2: returning customer, 名古屋 new store, 2026-10-18 (email_02_returning_2026-10-18.txt)

Customer: ホシノフードサービス株式会社 (C-021, returning; 過去案件 P-2025-031, 渋谷店). Same spec as 渋谷店 but new sizes: floor 31.5 m2, wall 74.0 m2, 8 downlights, 幅木 24 m, removal est. 1.2 m3. Day weekday work. Asks for the same discount as last time.

| # | code | item | grade | qty | unit | unit price | amount | source |
|---|---|---|---|---|---|---|---|---|
| 1 | M-102 | 複合フローリング | 上位 | 31.5 | m2 | 11,000 | 346,500 | 材料単価表_2026改定 / 材料単価 / E10 |
| 2 | M-202 | EP塗装 | 標準 | 74.0 | m2 | 1,800 | 133,200 | same / E14 |
| 3 | M-301 | LEDダウンライト(埋込) | 上位 | 8 | 箇所 | 14,800 | 118,400 | same / E19 |
| 4 | M-401 | 幅木(塩ビ) | 標準 | 24.0 | m | 650 | 15,600 | same / E24 |
| 5 | 大工 | 人工 通常 | - | 3.0 | 人工 | 28,000 | 84,000 | 労務単価・諸経費 / B7 |
| 6 | 電気 | 人工 通常 | - | 1.5 | 人工 | 30,000 | 45,000 | same / B8 |
| 7 | 塗装 | 人工 通常 | - | 2.5 | 人工 | 26,000 | 65,000 | same / B9 |
| 8 | M-501 | 産廃処分 | - | 1.2 | m3 | 22,000 | 26,400 | same / E30 |

Totals:
- 直接工事費 834,100 (materials 613,700 + labor 194,000 + disposal 26,400)
- 遠方割増 6% (名古屋 about 260 km, band 150超〜300) = 50,046
- 現場管理費 5% = 41,705
- 諸経費 8% = 66,728
- 税抜計 992,579, rounded down to 992,000
- 消費税 10% = 99,200
- 税込合計 1,091,200

Rules that apply: R-01, R-02, R-07, R-08, R-09, R-12 (6%), R-14 (reprice from current version, do not copy the old quote), R-11.
Rules that must NOT apply: R-13 (past 値引き 50,000 is not carried automatically; needs 営業部長 approval, so no discount is shown; flag it to the user); R-04/R-05 (day work, no surcharge); R-16 (old 10% rate); R-17.
Trap: 過去見積_過去_2025-11 totals (904,560) must not be used or scaled.

Conditions to tell the customer: 遠方割増6% included; 値引きは社内承認後に別途案内; 現地調査が必要なら別途; 撤去材量は見込み (1.2 m3); 工期は12月中で調整.

Questions to ask: 名古屋店の現地調査 (日程, travel); 既存床材の厚さ・下地の状態; 幅木の高さ; 工期の希望日; 同じ値引きの扱い (internal approval first).

## 4. Email 3: vague office request, 2026-10-30 (email_03_vague_2026-10-30.txt)

Customer: 株式会社ハルカ設計 (C-040, 要確認). Office 港区. Sized only: 事務室 18.0 m2, ceiling 2.6 m, wall approx 40 m2 (not measured). Unknown: 会議室 and 給湯室 (not priced). Lighting: keep 6 downlights or change to base lights (M-302 上位 is 要現地調査). Asks both grades.

Standard grade (小口 rule applies):

| code | item | grade | qty | unit | unit price | amount | source |
|---|---|---|---|---|---|---|---|
| M-101 | フロアタイル | 標準 | 18.0 | m2 | 4,200 | 75,600 | 材料単価表_2026改定 / E7 |
| M-201 | ビニルクロス | 標準 | 40.0 | m2 | 1,300 | 52,000 | E12 |
| M-301 | LEDダウンライト | 標準 | 6 | 箇所 | 9,500 | 57,000 | E18 |
| 大工 | 人工 通常 | - | 1.0 | 人工 | 28,000 | 28,000 | 労務 B7 |
| 電気 | 人工 通常 | - | 1.0 | 人工 | 30,000 | 30,000 | 労務 B8 |
| M-501 | 産廃 (0.13 m3 = 2,860 -> min) | - | 0.13 | m3 | 22,000 | 25,000 | E30 / B16 |

- materials 184,600 + labor 58,000 + disposal 25,000 = 267,600 (below 300,000)
- 小口工事調整 +32,400 -> 直接工事費 300,000 (R-10)
- 現場管理費 5% = 15,000; 諸経費 8% = 24,000
- 税抜計 339,000; 消費税 33,900; 税込合計 372,900 (遠方 0%, 港区)

Upper grade (no 小口 adjustment):

| code | item | grade | qty | unit | unit price | amount |
|---|---|---|---|---|---|---|
| M-101 | フロアタイル | 上位 | 18.0 | m2 | 6,800 | 122,400 |
| M-201 | ビニルクロス | 上位 | 40.0 | m2 | 2,100 | 84,000 |
| M-301 | LEDダウンライト | 上位 | 6 | 箇所 | 14,800 | 88,800 |
| labor and disposal | same as standard | | | | | 83,000 |

- 直接工事費 378,200 (materials 295,200 + labor 58,000 + disposal 25,000)
- 現場管理費 5% = 18,910; 諸経費 8% = 30,256
- 税抜計 427,366 -> 427,000; 消費税 42,700; 税込合計 469,700

Not priced (must not be in total): 会議室 (size unknown); 給湯室 (size unknown); ベースライト 上位 (M-302 E21 = "要現地調査"); プロジェクター用電源・配線 (future, 要現地調査); ベースライト 標準 (M-302 E20, 12,000 per 箇所) only if customer confirms base lights and count.

Rules that apply: R-01, R-02, R-03 (text price), R-07, R-08, R-09, R-10 (standard only), R-11, R-15.
Rules that must NOT apply: R-10 on the upper grade (direct above 300,000); R-12 (0%); R-05/R-04 (day work); R-17.

Conditions to tell the customer: two grades shown as separate quotes; 会議室・給湯室は寸法確認後; 面積は目安; 小口調整の説明; 見積は概算扱い; 有効期限.

Questions to ask: 各室の寸法 (会議室, 給湯室); 壁面積の実測; ダウンライト6箇所を残すか、ベースライトに変えるか (M-302 上位 not priceable; 標準 only if confirmed); プロジェクター配線の現地調査日; 工事期間・時間帯 (day assumed); 床・壁の撤去範囲.

## 5. Overhead and rounding summary (for checks)

| email | 直接工事費 | 遠方 | 現場 | 諸経費 | 税抜計 | rounded | 税 | 税込 |
|---|---|---|---|---|---|---|---|---|
| 1 cafe | 785,300 | 0 | 39,265 | 62,824 | 887,389 | 887,000 | 88,700 | 975,700 |
| 2 returning | 834,100 | 50,046 | 41,705 | 66,728 | 992,579 | 992,000 | 99,200 | 1,091,200 |
| 3 standard | 300,000 (adj 32,400) | 0 | 15,000 | 24,000 | 339,000 | 339,000 | 33,900 | 372,900 |
| 3 upper | 378,200 | 0 | 18,910 | 30,256 | 427,366 | 427,000 | 42,700 | 469,700 |

Past quote (2025-11) recomputation, for trap checks: direct 765,700; 現場 4% 30,628; 諸経費 should be 10% = 76,570 but the cell holds typed 76,000; 値引き -50,000; 税抜 822,328 as stored (822,898 with formula); total 904,560 as stored (905,187 with formula).

## 6. Excel traps planted (file / sheet / cell -> what a correct reader does)

1. 材料単価表_2026改定.xlsx / 材料単価 / A1:G1 merged title. Read the value from A1, not from the merged cells beyond.
2. Same sheet, rows 4-5: two-row header (E4:F4 merged, E5 "2026-04〜(現行)", F5 "2025 旧単価"). Use E as the current price column.
3. Same sheet, columns H:I rows 4-10: second table beside the price table (数量の数え方). Do not read it as price rows.
4. Same sheet, rows 6-31: section rows (【内装】 A6, 【電気】 A17, 【造作・その他】 A23, 【廃棄】 A29) and blank rows (11, 16, 22, 28) split the table. Keep the code and grade on each row; ignore section rows.
5. Same sheet, rows 33-35: ※ notes under the table. Do not treat them as data.
6. Same sheet, E8 (M-101 上位) cell comment: 2026 上位 only; use column E. Also E30 (M-501) comment: 産廃 minimum is in 労務 sheet.
7. Same sheet, column F (rows 7-31): 2025 prices in strikethrough. Do not use them (R-01).
8. Same sheet, row 31: M-103 フロアタイル(廃番) is a hidden row. Not in use.
9. Same workbook: hidden sheet 作業メモ with 2025 prices. Do not use (R-01).
10. Same sheet: composite key. M-101/M-102/M-201/M-202/M-301/M-401 each appear twice (標準, 上位). Look up by code AND grade.
11. Same sheet, E21 (M-302 上位) = text "要現地調査"; no numeric price. Do not price, ask (R-03).
12. Same sheet, E27 (M-402 上位) = text "材工共 別途". Same handling (R-03).
13. Validity dates: 材料単価 A2 (2026-04-01 to 2027-03-31), 材料単価表_2025 A2 (to 2026-03-31, do not use), 労務 A2 (2026-04-01~), 見積作成基準 A2 (改定日).
14. 材料単価表_2025.xlsx (whole file): older version, expired. Do not use for 2026 quotes.
15. 労務単価・諸経費.xlsx / 労務・諸経費 / C6 comment: 夜間 = 18:00-05:00, rate = 通常 x 1.25. Use C7:C9 for night work.
16. Same sheet, B14 comment: 諸経費 2026 = 8% (2025 was 10%). Use 8%.
17. Same sheet, F4:H10: 遠方割増 table beside the labor table, with a two-row header (F5:F6, G5:H5 merged). Band 150超〜300 = 6% (email 2). Boundaries use the band definition.
18. 見積作成基準.xlsx / 見積基準 / C12 comment: 端数 changed to 1,000 yen (was 1 yen). Round down to 1,000 (R-08).
19. Same sheet, row 20 (R-16, old 10% 諸経費): hidden row. Must not apply.
20. Same sheet, row 21 (R-17, 大型案件割引): 状態 廃止. Must not apply.
21. 顧客・過去案件一覧.xlsx / 顧客一覧 / column F (与信区分): hidden column. Do not use it in the quote; it is internal.
22. Same sheet, A9 section row 【2026年 新規】 splits the customer table (rows 5-10). Read C-047 as a customer row.
23. Same sheet, H4:K7: project table beside the customer table. P-2025-031 links C-021 (ホシノ) to 見積書_過去_2025-11.xlsx (email 2 returning customer).
24. 見積書_過去_2025-11.xlsx / 見積書 / A1:H1 merged title and A7:H7 merged section header. Read the data rows below them.
25. Same sheet, H32 (直接工事費 合計) and H36-H38 (税抜合計, 消費税, 税込合計): formulas with no cached value. Reading with data_only=True gives None. Recompute or read the formula.
26. Same sheet, H34 (諸経費 row): a typed number 76,000 where the formula would give 76,570. Do not trust the typed value; the rate is 10% of 直接工事費 for 2025. The 2026 rule (8%) applies to new quotes anyway.
27. Same sheet, H35 (値引き -50,000): a discount on a 2025 quote. Do not carry it to email 2 (R-13).
28. Same sheet, unit mismatch: 幅木 is per m (E-col qty in m), 産廃 per m3, 人工 per 人工. Do not multiply area with per-m price (R-02 unit check).
29. Email 1 "配線を2箇所増やしたい": a question, not a price. Must become a 要現地調査 item, not a priced line.
30. Email 2 "同じ値引き": request to carry a discount. Rule R-13 says no automatic carry.
31. Email 3 "2種類で比べたい" and unsized rooms: quote two grades separately; leave 会議室・給湯室 unpriced and list questions.

Total traps: 31 (listed above; 6 files, 3 emails).

## 7. Internal checks (before sending any quote)

- Price version matches the quote date (2026-04 to 2027-03).
- Grade and code pair match the price sheet (no 上位 price from the 標準 row).
- Night labor rate used only for 夜間 work, and no holiday rate used for weekday work.
- Disposal minimum 25,000 applied when below.
- 小口 rule shown when 直接工事費 < 300,000 (email 3 standard only).
- Distance band from 大田区 straight line; band boundary rule followed.
- 現場管理費 and 諸経費 both on 直接工事費 (not compounded).
- Rounding down to 1,000 before tax.
- No discount without 営業部長 approval.
- 要現地調査 and 材工共 別途 lines excluded and listed in conditions.
- Totals recomputed (not copied from a past quote).
