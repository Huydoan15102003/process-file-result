#!/usr/bin/env python3
"""Generator for the blind test dataset: fictional US IT services company.

Writes 6 .xlsx files and 3 customer emails (.txt) to data/raw/itservices_en/,
then prints the totals used by the answer key (Decimal arithmetic, cents).
Run with: /home/valtec/Ai agent build/.venv/bin/python gen.py
"""
import datetime as dt
import os
from decimal import Decimal as D, ROUND_HALF_UP

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font

ROOT = "/home/valtec/Ai agent build"
OUT = os.path.join(ROOT, "data", "raw", "itservices_en")
AUTHOR = "Brightwater Sales Ops"

MONEY = "#,##0.00"
PCT = "0.00%"
BOLD = Font(bold=True)
STRIKE = Font(strike=True, color="FF7F7F7F")
TITLE = Font(bold=True, size=14)


def q2(x):
    return x.quantize(D("0.01"), rounding=ROUND_HALF_UP)


def cmt(text):
    return Comment(text, AUTHOR)


def title(ws, text, span, row=1):
    ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=span)
    ws.cell(row=row, column=1, value=text).font = TITLE


def header(ws, row, values, start_col=1):
    for i, v in enumerate(values):
        if v is None:  # part of a merged group, already covered by the merge
            continue
        ws.cell(row=row, column=start_col + i, value=v).font = BOLD


def section(ws, row, text):
    ws.cell(row=row, column=1, value=text).font = BOLD


def widths(ws, cap=60):
    w = {}
    for row in ws.iter_rows():
        for c in row:
            if c.value is None or type(c).__name__ == "MergedCell":
                continue
            w[c.column_letter] = max(w.get(c.column_letter, 8), min(len(str(c.value)), cap))
    for k, v in w.items():
        ws.column_dimensions[k].width = v + 2


# ---------------------------------------------------------------- 01 rate card
def build_01():
    wb = Workbook()
    ws = wb.active
    ws.title = "Rate Card"
    title(ws, "Brightwater Technology Services - Professional Services Rate Card", 6)
    ws["A2"] = "Rates effective from 1 Jul 2026. All prices in USD, excluding sales tax."

    # two-row header: row 4 group labels, row 5 sub-labels
    ws.merge_cells("A4:A5")
    ws.merge_cells("B4:B5")
    ws.merge_cells("C4:D4")
    ws.merge_cells("E4:F4")
    header(ws, 4, ["Role", "Level", "Hourly (USD)", None, "Day (USD)"])
    header(ws, 5, ["Standard", "Previous 2025 (struck)", "Standard", "Previous 2025 (struck)"], start_col=3)

    def rate_row(r, role, lvl, h, hp, d, dp):
        vals = [role, lvl, h, hp, d, dp]
        for i, v in enumerate(vals):
            c = ws.cell(row=r, column=i + 1, value=v)
            if isinstance(v, float):
                c.number_format = MONEY
            if i in (3, 5):
                c.font = STRIKE

    rate_row(6, "Help Desk Analyst", "L1", 95.00, 90.00, 760.00, 720.00)
    rate_row(7, "Systems Engineer", "L2", 135.00, 125.00, 1080.00, 1000.00)
    rate_row(8, "Systems Engineer", "L3", 165.00, 155.00, 1320.00, 1240.00)
    ws["C7"].comment = cmt("Base for after-hours work: 1.5x this value (rule R-04).")
    section(ws, 10, "Architecture and management")
    rate_row(11, "Solutions Architect", "L4", 210.00, 195.00, 1680.00, 1560.00)
    rate_row(12, "Project Manager", "L3", 150.00, 140.00, 1200.00, 1120.00)
    rate_row(13, "Network Technician (retired 30 Jun 2026)", "L1", 80.00, 75.00, 640.00, 600.00)
    ws.row_dimensions[13].hidden = True

    ws["A15"] = ("Note: * After-hours work (outside 08:00-18:00 local time, weekends and public "
                 "holidays) is billed at 1.5x the standard hourly rate.")
    ws["A16"] = "Note: Hours logged before 1 Jul 2026 are billed at the Previous 2025 rates."

    # side-by-side table: prepaid hour blocks
    ws["H4"] = "Prepaid hour blocks"
    ws["H4"].font = BOLD
    header(ws, 5, ["Block (hours)", "Discount", "Applies to"], start_col=8)
    for i, (hrs, pct) in enumerate([(20, 0.05), (40, 0.10), (80, 0.12)]):
        r = 6 + i
        ws.cell(row=r, column=8, value=hrs)
        c = ws.cell(row=r, column=9, value=pct)
        c.number_format = "0%"
        ws.cell(row=r, column=10, value="Labour only")
    ws["H10"] = "Note: Prepaid block discount cannot be combined with the partner discount (R-08)."
    widths(ws)
    ws.column_dimensions["A"].width = 40

    # sheet 2: hidden 2025 card
    ws2 = wb.create_sheet("Rate Card 2025")
    title(ws2, "2025 Rate Card - superseded, do not quote", 4)
    header(ws2, 3, ["Role", "Level", "Hourly (USD)", "Day (USD)"])
    old = [
        ("Help Desk Analyst", "L1", 90.00, 720.00),
        ("Systems Engineer", "L2", 125.00, 1000.00),
        ("Systems Engineer", "L3", 155.00, 1240.00),
        ("Solutions Architect", "L4", 195.00, 1560.00),
        ("Project Manager", "L3", 140.00, 1120.00),
    ]
    for i, (role, lvl, h, d) in enumerate(old):
        r = 4 + i
        ws2.cell(row=r, column=1, value=role)
        ws2.cell(row=r, column=2, value=lvl)
        ws2.cell(row=r, column=3, value=h).number_format = MONEY
        ws2.cell(row=r, column=4, value=d).number_format = MONEY
    widths(ws2)
    ws2.sheet_state = "hidden"

    # sheet 3: service catalog
    ws3 = wb.create_sheet("Service Catalog")
    title(ws3, "Service Catalog - 2026 price list (USD)", 8)
    ws3["A2"] = "Prices valid from 1 Jul 2026. Column G is internal and must never be quoted (R-11)."
    header(ws3, 4, ["Service code", "Tier", "Description", "Unit", "List price (USD)",
                    "Price basis", "Internal cost (do not quote)", "Previous price (struck)"])
    section(ws3, 5, "Fixed-fee packages")
    rows = [
        (6, "M365-MIG", "25", "M365 migration up to 25 users", "package", 8900.00, "fixed fee", 5400.00, None),
        (7, "M365-MIG", "50", "M365 migration up to 50 users", "package", 14800.00, "fixed fee", 8600.00, 16200.00),
    ]
    section(ws3, 9, "Add-ons")
    rows.append((10, "M365-MIG", "XU", "Each extra user above package size", "per extra user", 290.00, "per user", 175.00, 260.00))
    section(ws3, 12, "Onboarding, travel, security, hardware and licences")
    rows += [
        (13, "ONB-STD", "STD", "Managed service onboarding, per new site", "one time", 2500.00, "waived on 24-month term *", 1400.00, 3000.00),
        (14, "TRV-PDM", "DAY", "Per diem, per on-site day", "per day", 85.00, "not taxed", "n/a", None),
        (15, "TRV-COST", "-", "Travel: airfare, mileage, lodging", "at cost", "At cost", "not priced in catalog", "n/a", None),
        (16, "SEC-ASSESS", "-", "Security assessment", "per engagement", "TBD after assessment", "text price", "n/a", None),
        (17, "HW-LAP-STD", "STD", "Business laptop 14 in (hardware resale)", "each", 1245.00, "taxable resale", 1010.00, None),
        (18, "M365-LIC-BP", "1", "Microsoft 365 Business Premium licence handling", "per user per month", "10% of license cost", "text price", "n/a", None),
    ]
    for r, code, tier, desc, unit, price, basis, cost, prev in rows:
        vals = [code, tier, desc, unit, price, basis, cost, prev]
        for i, v in enumerate(vals):
            c = ws3.cell(row=r, column=i + 1, value=v)
            if isinstance(v, float):
                c.number_format = MONEY
        if prev is not None:
            ws3.cell(row=r, column=8).font = STRIKE
    # hidden discontinued row
    for i, v in enumerate(["HW-LAP-OLD", "STD", "Business laptop 14 in (discontinued 2026-03)", "each",
                           1095.00, "taxable resale", 900.00, None]):
        c = ws3.cell(row=19, column=i + 1, value=v)
        if isinstance(v, float):
            c.number_format = MONEY
    ws3.row_dimensions[19].hidden = True
    ws3["E7"].comment = cmt("Package includes up to 50 users. Users above 50 are billed per M365-MIG XU (R-02).")
    ws3["E13"].comment = cmt("Waived only on a 24-month managed-service term (R-10). Not charged for devices added to an existing site.")
    ws3["A21"] = "* Onboarding fee is waived on a 24-month managed-service term (see Managed Services, Terms table)."
    ws3["A22"] = "Note: Prices exclude sales tax. Sales tax applies only to hardware and software resale lines (R-06)."
    ws3.column_dimensions["G"].hidden = True
    widths(ws3)
    ws3.column_dimensions["G"].hidden = True

    wb.save(os.path.join(OUT, "01_rate_card_and_catalog.xlsx"))


# ------------------------------------------------------- 02 managed services
def build_02():
    wb = Workbook()
    ws = wb.active
    ws.title = "Managed Services"
    title(ws, "Managed Services - Monthly Pricing (USD)", 6)
    ws["A2"] = "Valid from 1 Jul 2026. The device tier is set by TOTAL devices under contract."
    ws.merge_cells("A3:B3")
    ws.merge_cells("C3:D3")
    ws.merge_cells("E3:F3")
    header(ws, 3, ["Composite key", None, "Device count (total)", None, "Monthly price (USD)"])
    header(ws, 4, ["Service code", "Tier", "From", "To", "USD per unit per month", "Unit"])

    ws["A5"] = "MS-DEV"
    ws["B5"] = "T1"
    ws["C5"] = 1
    ws["D5"] = 49
    ws["E5"] = 34.00
    ws["F5"] = "per device"
    ws["A6"] = "MS-DEV"
    ws["B6"] = "T2"
    ws["C6"] = 50
    ws["D6"] = 149
    ws["E6"] = 29.00
    ws["F6"] = "per device"
    ws["A7"] = "MS-DEV"
    ws["B7"] = "T3"
    ws["C7"] = 150
    ws["D7"] = 499
    ws["E7"] = 25.00
    ws["F7"] = "per device"
    for r in (5, 6, 7):
        ws.cell(row=r, column=5).number_format = MONEY
    ws["E6"].comment = cmt("Tier price applies to ALL devices under contract once the total reaches 50, "
                           "not only to the devices above 50 (R-03).")

    section(ws, 9, "Per user (Microsoft 365 management)")
    ws["A10"] = "MS-USR"; ws["B10"] = "T1"; ws["C10"] = 1; ws["D10"] = 49; ws["E10"] = 14.00; ws["F10"] = "per user"
    ws["A11"] = "MS-USR"; ws["B11"] = "T2"; ws["C11"] = 50; ws["D11"] = 149; ws["E11"] = 12.50; ws["F11"] = "per user"
    ws["E10"].number_format = MONEY
    ws["E11"].number_format = MONEY

    section(ws, 13, "Add-ons")
    ws["A14"] = "MS-ADV"; ws["B14"] = "-"; ws["C14"] = "-"; ws["D14"] = "-"
    ws["E14"] = "TBD after assessment"; ws["F14"] = "per device"

    ws.merge_cells("A16:D16")
    ws["A16"] = "Monthly minimum per contract (USD)"
    ws["A16"].font = BOLD
    ws["E16"] = 650.00
    ws["E16"].number_format = MONEY
    ws["F16"] = "per month"
    ws["A16"].comment = cmt("Minimum applies per contract per month, after tier pricing (R-03).")

    ws["A18"] = "Note: Tier is set by total devices under contract; see comment on cell E6."

    # side-by-side terms table
    ws["H3"] = "Terms"
    ws["H3"].font = BOLD
    header(ws, 4, ["Term", "Discount on monthly fee", "Onboarding fee (ONB-STD)"], start_col=8)
    ws["H5"] = "12 months"; ws["I5"] = 0; ws["J5"] = 2500.00
    ws["H6"] = "24 months"; ws["I6"] = 0.05; ws["J6"] = "Waived"
    ws["I5"].number_format = PCT
    ws["I6"].number_format = PCT
    ws["J5"].number_format = MONEY
    ws["J6"].comment = cmt("Waiver applies only to the 24-month term (R-10). Not on the 12-month term.")
    ws["H8"] = ("Note: The 24-month discount applies to the monthly managed fee after tier pricing. "
                "It does not apply to hardware, onboarding or travel.")
    widths(ws)
    ws.column_dimensions["A"].width = 34

    wb.save(os.path.join(OUT, "02_managed_services_pricing.xlsx"))


# ------------------------------------------------------------ 03 rules
def build_03():
    wb = Workbook()
    ws = wb.active
    ws.title = "Rules"
    title(ws, "Quotation Rules and Commercial Terms - Brightwater Technology Services", 5)
    ws["A2"] = "Effective from 1 Jul 2026 unless a rule says otherwise."
    header(ws, 4, ["Rule ID", "Topic", "Rule", "Applies to", "Status"])
    rules = [
        ("R-01", "Currency and rounding", "All prices in USD with cents. Round only at the tax step, to the nearest cent.", "All quotes", "Active"),
        ("R-02", "Fixed-fee migration", "M365 migration packages are fixed fees. Users above package size are billed per extra user (M365-MIG XU).", "Migration", "Active"),
        ("R-03", "Managed service tiers", "Tier is set by the TOTAL number of devices under contract and applies to every device. Monthly minimum 650.00 per contract.", "Managed services", "Active"),
        ("R-04", "After-hours", "Work outside 08:00-18:00 local time, on weekends or on public holidays is billed at 1.5x the standard hourly rate.", "Labour", "Active"),
        ("R-05", "Travel", "Travel is billed at cost (shown as 'at cost', not priced in the quote) plus a per diem of 85.00 per on-site day. Travel and per diem are not subject to sales tax.", "Travel", "Active"),
        ("R-06", "Sales tax", "Sales tax applies only to hardware and software resale lines, at the ship-to state rate, rounded to cents. Services are not taxed.", "Tax", "Active"),
        ("R-07", "Partner discount", "15% off services lines for a registered and approved partner referral (partner ID required). Cannot be combined with R-08.", "Discounts", "Active"),
        ("R-08", "Prepaid hour blocks", "Blocks of 20, 40 or 80 hours get 5%, 10% or 12% off labour (see rate card, prepaid table). Cannot be combined with R-07.", "Discounts", "Active"),
        ("R-09", "Promo SEPT26", "20% off the first year of managed fees for new clients. Valid until 30 Sep 2026.", "Promotions", "Ended 30 Sep 2026"),
        ("R-10", "Onboarding fee", "ONB-STD 2,500.00 per new site. Waived on a 24-month term only. Not charged for devices added to an existing site.", "Onboarding", "Active"),
        ("R-11", "Internal cost", "The internal cost column in the service catalog is never shown on a quote.", "All quotes", "Active"),
        ("R-12", "Text prices", "Lines priced as text (for example 'TBD after assessment' or '10% of license cost') are shown as text and are not added to totals.", "All quotes", "Active"),
        ("R-13", "Superseded rate card", "The 2025 rate card is superseded from 1 Jul 2026. Use it only for hours logged before that date.", "Rates", "Superseded"),
        ("R-14", "Quote validity", "Quotes are valid for 30 days from the quote date.", "All quotes", "Active"),
    ]
    for i, rule in enumerate(rules):
        for j, v in enumerate(rule):
            ws.cell(row=5 + i, column=j + 1, value=v)
    ws["E13"].comment = cmt("Promo ended 30 Sep 2026. Do not offer after that date without written approval from sales ops.")

    header(ws, 4, ["Ship-to state", "Sales tax rate"], start_col=7)
    for i, (st, rate) in enumerate([("OH", 0.0725), ("IL", 0.0675), ("TX", 0.0825)]):
        ws.cell(row=5 + i, column=7, value=st)
        ws.cell(row=5 + i, column=8, value=rate).number_format = PCT
    ws["G9"] = "Note: State rates as of 1 Jul 2026. Confirm the ship-to state before applying tax."
    widths(ws, cap=70)
    ws.column_dimensions["C"].width = 90
    wb.save(os.path.join(OUT, "03_terms_and_rules.xlsx"))


# ------------------------------------------------------------ 04 client list
def build_04():
    wb = Workbook()
    ws = wb.active
    ws.title = "Clients"
    title(ws, "Client List and Contract Terms (as of 30 Sep 2026)", 9)
    header(ws, 3, ["Client ID", "Client name", "Ship-to state", "Partner ID", "Contract term (months)",
                   "Contract start", "Devices (current)", "Users (current)", "Account owner"])
    section(ws, 4, "Active")
    active = [
        ("C-1041", "Harbor Point Architects LLP", "OH", None, 24, dt.date(2025, 11, 1), 40, 44, "J. Mercer"),
        ("C-1048", "Keystone Logistics Inc", "TX", "P-07", 12, dt.date(2026, 2, 15), 61, 70, "R. Okafor"),
        ("C-1052", "Millbrook Family Clinic", "IL", None, 24, dt.date(2026, 4, 1), 18, 20, "J. Mercer"),
    ]
    for i, rec in enumerate(active):
        for j, v in enumerate(rec):
            c = ws.cell(row=5 + i, column=j + 1, value=v)
            if isinstance(v, dt.date):
                c.number_format = "yyyy-mm-dd"
    ws["G5"].comment = cmt("Device count from MDM export, 30 Sep 2026.")
    section(ws, 9, "Churned")
    churned = [
        ("C-0987", "Redfern & Co Accounting", "OH", None, 12, dt.date(2024, 6, 1), 22, 25, "R. Okafor"),
        ("C-0990", "Laurel Dental Partners", "IL", "P-03", 24, dt.date(2023, 9, 1), 15, 15, "J. Mercer"),
    ]
    for i, rec in enumerate(churned):
        for j, v in enumerate(rec):
            c = ws.cell(row=10 + i, column=j + 1, value=v)
            if isinstance(v, dt.date):
                c.number_format = "yyyy-mm-dd"
        ws.row_dimensions[10 + i].hidden = True
    ws["A13"] = "Note: Device counts are from the MDM export on 30 Sep 2026. They do not include devices in the pipeline."

    header(ws, 3, ["Partner ID", "Partner name", "Status"], start_col=11)
    ws["K4"] = "P-03"; ws["L4"] = "Summit Channel Partners"; ws["M4"] = "Approved"
    ws["K5"] = "P-07"; ws["L5"] = "Tallgrass Solutions"; ws["M5"] = "Approved"
    ws["K6"] = "P-11"; ws["L6"] = "Ridgeline IT Resellers"; ws["M6"] = "Application pending (not approved)"
    widths(ws, cap=40)
    wb.save(os.path.join(OUT, "04_client_list.xlsx"))


# ------------------------------------------------------- 05 past quote (old)
def build_05():
    wb = Workbook()
    ws = wb.active
    ws.title = "Quote"
    title(ws, "Brightwater Technology Services - Quotation", 6)
    ws.merge_cells("A2:F2")
    ws["A2"] = "Rates valid until 30 Jun 2026. All prices in USD."
    meta = [("Quote no.", "Q-2026-0412"), ("Date", dt.date(2026, 3, 10)), ("Valid until", dt.date(2026, 4, 9))]
    for i, (k, v) in enumerate(meta):
        ws.cell(row=3 + i, column=1, value=k).font = BOLD
        c = ws.cell(row=3 + i, column=2, value=v)
        if isinstance(v, dt.date):
            c.number_format = "yyyy-mm-dd"
    for i, (k, v) in enumerate([("Bill to", "Keystone Logistics Inc"), ("Client ID", "C-1048"), ("Ship-to state", "TX")]):
        ws.cell(row=7 + i, column=1, value=k).font = BOLD
        ws.cell(row=7 + i, column=2, value=v)
    header(ws, 11, ["Line", "Code", "Description", "Qty", "Unit price (USD)", "Amount (USD)"])
    section(ws, 12, "One-time")
    one = [
        (13, 1, "M365-MIG", "M365 migration up to 50 users", 1, 16200.00),
        (14, 2, "M365-MIG XU", "Extra users above 50", 20, 260.00),
        (15, 3, "ONB-STD", "Onboarding, per site", 1, 3000.00),
    ]
    for r, n, code, desc, qty, price in one:
        ws.cell(row=r, column=1, value=n)
        ws.cell(row=r, column=2, value=code)
        ws.cell(row=r, column=3, value=desc)
        ws.cell(row=r, column=4, value=qty)
        ws.cell(row=r, column=5, value=price).number_format = MONEY
        ws.cell(row=r, column=6, value=f"=D{r}*E{r}").number_format = MONEY
    ws["A16"] = "One-time subtotal"; ws["A16"].font = BOLD
    ws["F16"] = "=SUM(F13:F15)"; ws["F16"].number_format = MONEY

    section(ws, 18, "Monthly")
    ws["A19"] = 4; ws["B19"] = "MS-DEV T2"; ws["C19"] = "Managed devices, tier 2 (50-149)"
    ws["D19"] = 61; ws["E19"] = 31.00; ws["F19"] = "=D19*E19"
    ws["E19"].number_format = MONEY; ws["F19"].number_format = MONEY
    ws["A20"] = "Monthly subtotal"; ws["A20"].font = BOLD
    ws["F20"] = 1850.00  # typed over a formula in the original quote
    ws["F20"].number_format = MONEY

    ws["A22"] = "Sales tax (services not taxed)"
    ws["F22"] = 0.00; ws["F22"].number_format = MONEY
    ws["A23"] = "Total, first 12 months"; ws["A23"].font = BOLD
    ws["F23"] = "=F16+12*F20"; ws["F23"].number_format = MONEY
    ws["A25"] = "Note: * Rates valid until 30 Jun 2026."
    widths(ws, cap=45)
    wb.save(os.path.join(OUT, "05_past_quote_Q-2026-0412.xlsx"))


# ------------------------------------------------------- 06 past quote (new)
def build_06():
    wb = Workbook()
    ws = wb.active
    ws.title = "Quote"
    title(ws, "Brightwater Technology Services - Quotation", 6)
    ws.merge_cells("A2:F2")
    ws["A2"] = "Rates valid from 1 Jul 2026. All prices in USD."
    meta = [("Quote no.", "Q-2026-0587"), ("Date", dt.date(2026, 7, 14)), ("Valid until", dt.date(2026, 8, 13))]
    for i, (k, v) in enumerate(meta):
        ws.cell(row=3 + i, column=1, value=k).font = BOLD
        c = ws.cell(row=3 + i, column=2, value=v)
        if isinstance(v, dt.date):
            c.number_format = "yyyy-mm-dd"
    for i, (k, v) in enumerate([("Bill to", "Millbrook Family Clinic"), ("Client ID", "C-1052"),
                                ("Ship-to state", "IL"), ("Term", "24 months")]):
        ws.cell(row=7 + i, column=1, value=k).font = BOLD
        ws.cell(row=7 + i, column=2, value=v)
    header(ws, 12, ["Line", "Code", "Description", "Qty", "Unit price (USD)", "Amount (USD)"])
    section(ws, 13, "One-time")
    ws["A14"] = 1; ws["B14"] = "HW-LAP-STD"; ws["C14"] = "Business laptop 14 in (hardware resale, taxable)"
    ws["D14"] = 4; ws["E14"] = 1245.00; ws["F14"] = "=D14*E14"
    ws["A15"] = 2; ws["B15"] = "ONB-STD"; ws["C15"] = "Onboarding, per site (waived, 24-month term)"
    ws["D15"] = 1; ws["E15"] = 0.00; ws["F15"] = "=D15*E15"
    ws["A16"] = 3; ws["B16"] = "SEC-ASSESS"; ws["C16"] = "Security assessment"
    ws["F16"] = "TBD after assessment"
    for ref in ("E14", "E15", "F14", "F15"):
        ws[ref].number_format = MONEY
    ws["A17"] = "One-time subtotal"; ws["A17"].font = BOLD
    ws["F17"] = "=SUM(F14:F16)"; ws["F17"].number_format = MONEY
    ws["A18"] = "Sales tax 6.75% on hardware (IL)"
    ws["F18"] = "=ROUND(F14*0.0675,2)"; ws["F18"].number_format = MONEY
    ws["A19"] = "One-time total"; ws["A19"].font = BOLD
    ws["F19"] = "=F17+F18"; ws["F19"].number_format = MONEY

    section(ws, 21, "Monthly")
    ws["A22"] = 4; ws["B22"] = "MS-DEV T1"; ws["C22"] = "Managed devices, tier 1 (1-49)"
    ws["D22"] = 18; ws["E22"] = 34.00; ws["F22"] = "=D22*E22"
    ws["A23"] = 5; ws["B23"] = "MIN"; ws["C23"] = "Monthly minimum top-up (R-03)"
    ws["D23"] = 1; ws["E23"] = 38.00; ws["F23"] = "=D23*E23"
    ws["A24"] = "Monthly subtotal before term discount"
    ws["F24"] = "=SUM(F22:F23)"
    ws["A25"] = "24-month term discount 5%"
    ws["F25"] = "=-ROUND(F24*0.05,2)"
    ws["A26"] = "Monthly total"; ws["A26"].font = BOLD
    ws["F26"] = "=F24+F25"
    for r in (22, 23):
        ws[f"E{r}"].number_format = MONEY
        ws[f"F{r}"].number_format = MONEY
    for r in (24, 25, 26):
        ws[f"F{r}"].number_format = MONEY

    ws["A28"] = "Total, 24 months"; ws["A28"].font = BOLD
    ws["F28"] = "=F19+24*F26"; ws["F28"].number_format = MONEY
    ws["A30"] = "Note: The security assessment is priced after the assessment (R-12)."
    widths(ws, cap=45)
    wb.save(os.path.join(OUT, "06_past_quote_Q-2026-0587.xlsx"))


# ------------------------------------------------------------- emails
EMAIL_1 = """From: Dana Whitfield <dana.whitfield@cedarlane-advisory.example>
To: sales@brightwater-ts.example
Date: 2026-10-05 09:14
Subject: Quote request: M365 migration and managed services for 40 staff

Hello,

We are Cedar Lane Advisory, a 40-person financial advisory firm in Columbus, Ohio. We want to move from our on-premises Exchange server and file shares to Microsoft 365.

Please quote the migration for 62 user accounts. That is our 40 staff plus shared mailboxes, meeting room accounts and contractors.

We also want managed services for our devices. At the moment that is 46 laptops and desktops. We would like to start with a 12-month term.

Three questions before we sign:
1. Your website showed a promo code, SEPT26, for 20% off the first year. Can you apply it to this quote? We would like to sign in the next few weeks.
2. Ridgeline IT Resellers referred us to you and told us they can get us a partner discount. Can we use it?
3. Is the security assessment included in the migration? If not, what does it cost?

We would appreciate the quote by 15 October 2026.

Thank you,
Dana Whitfield
Office Manager, Cedar Lane Advisory
614-555-0148
"""

EMAIL_2 = """From: Priya Nandakumar <priya.n@harborpointarch.example>
To: sales@brightwater-ts.example
Date: 2026-10-18 16:42
Subject: 15 more laptops and weekend server room work

Hi team,

We are hiring 15 people in November, so we need 15 more managed laptops. Could you supply them and add them to our managed service? We have 40 devices under management with you right now, and we are on the 24-month agreement we signed last year.

We also need the network cabinet in our server room moved. We would like to do it on two Saturdays, 7 and 14 November. Each day needs about six hours of work, so it has to be after-hours. One Systems Engineer at the standard level (L2) should be enough. Our office is in Columbus, and the engineer will be based in Cincinnati, so please include travel and the per diem for the two days.

Could you send a quote with the total cost, including travel? I need it before the end of the month for approval.

Thanks,
Priya Nandakumar
Operations Manager, Harbor Point Architects LLP
"""

EMAIL_3 = """From: Tessa Hollis <thollis@hollisfurniture.example>
To: info@brightwater-ts.example
Date: 2026-10-30 11:05
Subject: Managed services - 12 or 24 months?

Hello,

We are a furniture company with a showroom and an office. We are not sure yet how many devices we will need. Right now we have around 35 computers, tablets and phones, but if the new warehouse office opens in January we could be closer to 60. We have not decided where the warehouse will be.

Could you send me a comparison of a 12-month and a 24-month managed service term? I need to know:
- the monthly cost in each case,
- whether the setup fee applies,
- whether a 24-month term locks us in (can we add or remove devices?).

We may also buy some laptops from you, but I have not decided yet.

Thanks,
Tessa Hollis
Office Manager, Hollis Furniture Co.
"""


def write_emails():
    for n, text in [(1, EMAIL_1), (2, EMAIL_2), (3, EMAIL_3)]:
        with open(os.path.join(OUT, f"email_0{n}.txt"), "w", encoding="utf-8") as fh:
            fh.write(text)


# ------------------------------------------------------- answer-key checks
def checks():
    print("== Email 1 (12-month term, 46 devices, 62 users) ==")
    mig = D("14800.00") + 12 * D("290.00")
    onb = D("2500.00")
    one1 = mig + onb
    mon1 = 46 * D("34.00")
    print("migration package + 12 XU =", mig, "| onboarding =", onb, "| one-time =", one1)
    print("managed monthly (tier 1, above 650 minimum) =", mon1)
    print("12-month total =", one1 + 12 * mon1)
    p_one, p_mon = q2(one1 * D("0.85")), q2(mon1 * D("0.85"))
    print("ALT if partner approved (15% on services): one-time", p_one, "monthly", p_mon,
          "12-month", p_one + 12 * p_mon)
    print("weekday check not needed for email 1")

    print("== Email 2 (add 15 devices, 2 Saturdays after-hours) ==")
    hw = 15 * D("1245.00")
    tax = q2(hw * D("0.0725"))
    hourly_ah = q2(D("135.00") * D("1.5"))
    labour = 12 * hourly_ah
    perdiem = 2 * D("85.00")
    print("hardware =", hw, "| tax 7.25% =", tax, "(exact", hw * D("0.0725"), ")")
    print("after-hours hourly =", hourly_ah, "| labour 12h =", labour, "| per diem =", perdiem)
    print("one-time excl travel =", hw + tax + labour + perdiem)
    base = 55 * D("29.00")
    print("managed tier 2 for 55 devices =", base, "| after 24m 5% =", q2(base * D("0.95")))
    wrong = 40 * D("34.00") + 15 * D("29.00")
    print("(wrong approach: old tier for 40 + new tier for 15 =", wrong, ")")
    print("weekdays: 2026-11-07", dt.date(2026, 11, 7).strftime("%A"), "| 2026-11-14",
          dt.date(2026, 11, 14).strftime("%A"))

    print("== Email 3 (35 vs 60 devices, 12 vs 24 months) ==")
    for n in (35, 49, 50, 60):
        tier = D("34.00") if n < 50 else D("29.00")
        m12 = n * tier
        m24 = q2(m12 * D("0.95"))
        print(f"{n} devices: monthly 12m {m12} | monthly 24m {m24} | "
              f"year1 12m {12 * m12 + D('2500.00')} | year1 24m {12 * m24}")
    print("24-month total at 35 devices =", 24 * q2(35 * D("34.00") * D("0.95")))

    print("== Quote Q-2026-0412 (past, old card) ==")
    one = D("16200.00") + 20 * D("260.00") + D("3000.00")
    mon_correct = 61 * D("31.00")
    print("one-time =", one, "| monthly lines =", mon_correct, "| typed monthly subtotal = 1850.00")
    print("total as typed =", one + 12 * D("1850.00"), "| total recomputed =", one + 12 * mon_correct)

    print("== Quote Q-2026-0587 (past, new card) ==")
    hw_q = 4 * D("1245.00")
    tax_q = q2(hw_q * D("0.0675"))
    one_q = hw_q + tax_q
    m_pre = 18 * D("34.00") + D("38.00")
    m_disc = q2(m_pre * D("0.05"))
    m_tot = m_pre - m_disc
    print("hardware =", hw_q, "| tax =", tax_q, "| one-time total =", one_q)
    print("monthly pre-discount =", m_pre, "| discount =", m_disc, "| monthly total =", m_tot)
    print("24-month total =", one_q + 24 * m_tot)


def main():
    os.makedirs(OUT, exist_ok=True)
    build_01()
    build_02()
    build_03()
    build_04()
    build_05()
    build_06()
    write_emails()
    checks()
    print("written to", OUT)


if __name__ == "__main__":
    main()
