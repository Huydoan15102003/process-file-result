# -*- coding: utf-8 -*-
"""Blind test dataset generator: fictional Japanese made-to-order parts company.

Writes data/raw/parts_ja/ (xlsx + emails) and data/_answer_key/parts_ja.md.
Run with: /home/valtec/Ai agent build/.venv/bin/python gen.py
"""
import math
import os
from datetime import date
from fractions import Fraction

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = "/home/valtec/Ai agent build"
OUT = os.path.join(ROOT, "data", "raw", "parts_ja")
KEY = os.path.join(ROOT, "data", "_answer_key", "parts_ja.md")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.dirname(KEY), exist_ok=True)

COMPANY = "霧島精密加工株式会社"

# ---------------------------------------------------------------- master data
BANDS = ["1-9", "10-99", "100-499", "500+"]
BAND_LIM = {"1-9": (1, 9), "10-99": (10, 99), "100-499": (100, 499), "500+": (500, 99999)}
MATS = ["SUS304", "SPCC", "A5052"]
FAMS = ["BR", "ST", "CV"]
FAM_NAME = {"BR": "ブラケット", "ST": "ステー", "CV": "カバー"}
TOOL = {"BR": 180000, "ST": 120000, "CV": 150000}
MILL_FEE = 3300
MIN_LOT = 25000
PLATE = {"SUS304": 90, "SPCC": 70, "A5052": 85}
PAINT = {"SPCC": 110, "A5052": 120, "SUS304": "別途見積"}
SURCH = {  # % values as typed in the sheet (4.5 = 4.5%)
    "2026-08": (3.2, 1.2, 2.4),
    "2026-09": (3.8, 1.5, 2.5),
    "2026-10": (4.5, 2.0, 3.0),
    "2026-11": (5.0, 2.5, 3.5),
}
SURCH_HIDDEN_2026_10 = (4.0, 1.8, 2.8)
EXPRESS = {"通常": 0, "特急": 15, "最短": 30}
SHIP_BANDS = [(5, 1500, "〜5kg"), (20, 2800, "5kg超〜20kg"), (50, 4500, "20kg超〜50kg")]
TAX_PCT = 10
MAT_IDX = {"SUS304": 0, "SPCC": 1, "A5052": 2}

# current standard unit prices (JPY/pc, excl. tax) : [1-9, 10-99, 100-499, 500+]
CUR = {
    ("BR", "SUS304"): [None, 1850, 1420, 1180],
    ("ST", "SUS304"): [2300, 1960, 1640, 1390],
    ("CV", "SUS304"): [2650, 2140, 1780, 1530],
    ("BR", "SPCC"): [1520, 1260, 980, 820],
    ("ST", "SPCC"): [1740, 1480, 1190, 1010],
    ("CV", "SPCC"): [None, 1350, 1090, 940],
    ("BR", "A5052"): [2080, 1720, 1380, 1150],
    ("ST", "A5052"): [2460, 2010, 1690, 1420],
    ("CV", "A5052"): [2190, 1790, 1470, 1260],
}
# superseded 2025 version (valid 2025-04-01 .. 2026-03-31)
OLD = {
    ("BR", "SUS304"): [None, 1780, 1360, 1250],
    ("ST", "SUS304"): [2250, 1900, 1560, 1450],
    ("CV", "SUS304"): [2600, 2080, 1720, 1600],
    ("BR", "SPCC"): [1480, 1220, 940, 900],
    ("ST", "SPCC"): [1690, 1430, 1140, 1100],
    ("CV", "SPCC"): [None, 1300, 1040, 980],
    ("BR", "A5052"): [2020, 1660, 1320, 1190],
    ("ST", "A5052"): [2400, 1950, 1620, 1360],
    ("CV", "A5052"): [2120, 1730, 1410, 1210],
}

# customer contract prices: (row, cust_code, cust_name, part_no, fam, mat, band, price, start, end)
CONTRACTS = [
    (6, "C-0420", "青嶺メカトロ株式会社", "TH-3310", "BR", "SUS304", "10-99", 1700, date(2026, 4, 1), date(2027, 3, 31)),
    (7, "C-0420", "青嶺メカトロ株式会社", "TH-3310", "BR", "SUS304", "100-499", 1300, date(2026, 10, 1), date(2027, 3, 31)),
    (8, "C-0420", "青嶺メカトロ株式会社", "TH-3310", "BR", "SUS304", "500+", 1120, date(2026, 4, 1), date(2027, 3, 31)),
    (9, "C-0420", "青嶺メカトロ株式会社", "TH-4410", "ST", "SPCC", "100-499", 1100, date(2026, 4, 1), date(2027, 3, 31)),
    (10, "C-0875", "東雲鋼材工業株式会社", "TH-3310", "BR", "SUS304", "100-499", 1100, date(2026, 4, 1), date(2027, 3, 31)),
    (13, "C-0420", "青嶺メカトロ株式会社", "TH-3310", "BR", "SUS304", "100-499", 1250, date(2025, 10, 1), date(2026, 6, 30)),
    (14, "C-0420", "青嶺メカトロ株式会社", "TH-3310", "BR", "SUS304", "1-9", 1600, date(2025, 4, 1), date(2026, 3, 31)),
]

# file / sheet names
F_PRICE = "標準単価表.xlsx"
F_FEE = "表面処理・付帯費用.xlsx"
F_SUR = "材料サーチャージ.xlsx"
F_CON = "得意先別契約単価.xlsx"
F_RULE = "見積・受注条件.xlsx"
F_PAST = "過去見積_2026.xlsx"
S_PRICE = "単価表_現行"
S_OLD = "単価表_旧2025"
S_FEE = "表面処理"
S_ATT = "付帯費用"
S_SUR = "月別サーチャージ"
S_HID = "_計算用(旧)"
S_CON = "契約単価"
S_CUST = "得意先一覧"
S_RULE = "条件"
S_PAST = "見積書_青嶺_2026-07"

ADDR = {}  # registry of cell addresses used by the answer key
TRAPS = []


def hdr(ws, cell, text):
    c = ws[cell]
    c.value = text
    c.font = Font(bold=True)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    c.fill = PatternFill("solid", fgColor="DDEBF7")


def widths(ws, d):
    for k, v in d.items():
        ws.column_dimensions[k].width = v


def band_of(q):
    for b in BANDS:
        lo, hi = BAND_LIM[b]
        if lo <= q <= hi:
            return b
    raise ValueError(q)


def pct_of(amount, pct):
    return math.floor(Fraction(str(pct)) * amount / 100)


def ship_fee(kg):
    for lim, fee, label in SHIP_BANDS:
        if kg <= lim:
            return fee, label
    return None, "50kg超（別途見積）"


def ship_key(kg):
    for lim, _, _ in SHIP_BANDS:
        if kg <= lim:
            return ("ship", lim)
    return ("ship", "over50")


def price_str(v):
    return "別途見積" if v is None else v


# ---------------------------------------------------------------- file 1: 標準単価表
def build_prices():
    wb = Workbook()
    ws = wb.active
    ws.title = S_PRICE
    ws.merge_cells("A1:H1")
    ws["A1"] = f"標準単価表　{COMPANY}　適用開始 2026-04-01　（単位：円/個・税抜）"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "適用開始日: 2026-04-01（次回改定まで有効）。H列は改定前の旧単価（取消線）で使用不可。"
    for rng, txt in [("A3:A4", "品目区分"), ("B3:B4", "品名"), ("C3:C4", "材料"),
                     ("D3:G3", "数量帯別 単価（円/個）"), ("H3:H4", "改定前 500+単価（取消）")]:
        ws.merge_cells(rng)
        hdr(ws, rng.split(":")[0], txt)
    for col, b in zip("DEFG", BANDS):
        hdr(ws, f"{col}4", b)

    for mat, sec_row in [("SUS304", 5), ("SPCC", 11), ("A5052", 16)]:
        ws.merge_cells(f"A{sec_row}:H{sec_row}")
        ws[f"A{sec_row}"] = f"【{mat}】"
        ws[f"A{sec_row}"].font = Font(bold=True)
        for i, fam in enumerate(FAMS):
            r = sec_row + 1 + i
            ws.cell(r, 1, fam)
            ws.cell(r, 2, FAM_NAME[fam])
            ws.cell(r, 3, mat)
            for j, b in enumerate(BANDS):
                ws.cell(r, 4 + j, price_str(CUR[(fam, mat)][j]))
                ADDR[("price", fam, mat, b)] = f"{F_PRICE} › {S_PRICE}!{get_column_letter(4 + j)}{r}"
            c = ws.cell(r, 8, OLD[(fam, mat)][3])
            c.font = Font(strike=True, color="888888")
            ADDR[("old500", fam, mat)] = f"{F_PRICE} › {S_PRICE}!H{r}"
    # hidden row: CV / A5052
    hidden_row = 16 + 1 + FAMS.index("CV")
    ws.row_dimensions[hidden_row].hidden = True
    ws["E7"].comment = Comment("数量帯は下限値で判定（10個=10-99帯、100個=100-499帯）。", "価格管理")
    ws["D14"].comment = Comment("1-9個は個別見積。旧版(2025)の数値は使わないこと。", "価格管理")
    ws["A21"] = "※ 1-9個の「別途見積」は個別見積。数量帯は下限値で判定。"
    ws["A22"] = "※ 材料サーチャージ・表面処理・型治具費・特急割増は別表を参照。得意先契約単価があれば優先。"
    ws.merge_cells("A21:H21")
    ws.merge_cells("A22:H22")
    ws["J2"] = "数量帯定義（参照）"
    hdr(ws, "J3", "帯")
    hdr(ws, "K3", "下限(個)")
    hdr(ws, "L3", "上限(個)")
    for k, b in enumerate(BANDS):
        ws.cell(4 + k, 10, b)
        ws.cell(4 + k, 11, BAND_LIM[b][0])
        ws.cell(4 + k, 12, BAND_LIM[b][1])
    widths(ws, {"A": 10, "B": 14, "C": 10, "D": 11, "E": 11, "F": 11, "G": 11, "H": 18,
                "I": 3, "J": 10, "K": 11, "L": 11})
    ws.row_dimensions[hidden_row].hidden = True

    # older version sheet
    ws2 = wb.create_sheet(S_OLD)
    ws2.merge_cells("A1:G1")
    ws2["A1"] = "標準単価表（旧版）※失効"
    ws2["A1"].font = Font(bold=True, size=13)
    ws2["A2"] = "有効期間: 2025-04-01 〜 2026-03-31"
    for col, t in zip("ABCDEFG", ["品目区分", "品名", "材料", "1-9", "10-99", "100-499", "500+"]):
        hdr(ws2, f"{col}3", t)
    r = 4
    for mat in MATS:
        for fam in FAMS:
            ws2.cell(r, 1, fam)
            ws2.cell(r, 2, FAM_NAME[fam])
            ws2.cell(r, 3, mat)
            for j in range(4):
                ws2.cell(r, 4 + j, price_str(OLD[(fam, mat)][j]))
            r += 1
    widths(ws2, {"A": 10, "B": 14, "C": 10, "D": 11, "E": 11, "F": 11, "G": 11})
    wb.save(os.path.join(OUT, F_PRICE))

    TRAPS.extend([
        (F_PRICE, S_PRICE, "A1:H1 (merged)", "Merged title row. Not a header; the table starts at row 3."),
        (F_PRICE, S_PRICE, "A3:H4 (2-row header)", "Band labels are in row 4 under group D3:G3. Prices are D:G, not the group label."),
        (F_PRICE, S_PRICE, "J2:L7 (side table)", "Band definition table next to the main table. Band is decided by lower bound (100 pcs is 100-499)."),
        (F_PRICE, S_PRICE, "rows 5, 11, 16 (【SUS304】【SPCC】【A5052】) and blank rows 9-10, 15, 20", "Section rows and blank rows split one table. Material is carried by the section and also by column C; a reader must not treat section rows as data."),
        (F_PRICE, S_PRICE, "D6 and D14 ('別途見積')", "Text, not a price. Must not be used as a number; the item needs an individual quote."),
        (F_PRICE, S_PRICE, "A21:A22 (※ notes under table)", "Notes give band rule and point to separate tables (surcharge, plating, tooling, express, contract prices)."),
        (F_PRICE, S_PRICE, "E7 and D14 (cell comments)", "Comments carry rules: lower-bound band judgment; 2025 values must not be used."),
        (F_PRICE, S_PRICE, "H6:H19 (strike-through, column H)", "Old prices struck through. Never use them."),
        (F_PRICE, S_PRICE, f"row {hidden_row} (hidden: CV / A5052)", "Hidden row holds valid prices needed by email 3. A reader must not skip hidden rows."),
        (F_PRICE, S_OLD, "whole sheet", "Older 2025 version, valid to 2026-03-31. Values differ from current. Must not be used for Oct 2026 quotes."),
    ])


# ---------------------------------------------------------------- file 2: 表面処理・付帯費用
def build_fees():
    wb = Workbook()
    ws = wb.active
    ws.title = S_FEE
    ws.merge_cells("A1:E1")
    ws["A1"] = "表面処理 追加単価　適用開始 2026-04-01　（円・税抜）"
    ws["A1"].font = Font(bold=True, size=13)
    ws.merge_cells("A3:A4")
    hdr(ws, "A3", "処理")
    ws.merge_cells("B3:B4")
    hdr(ws, "B3", "材質")
    ws.merge_cells("C3:D3")
    hdr(ws, "C3", "処理単価・最低ロット料金")
    hdr(ws, "C4", "1個あたり（円）")
    hdr(ws, "D4", "1処理ロットの最低料金（円）")
    ws.merge_cells("E3:E4")
    hdr(ws, "E3", "備考")
    rows = [
        ("メッキ", "SUS304", PLATE["SUS304"], MIN_LOT, "ニッケルめっき"),
        ("メッキ", "SPCC", PLATE["SPCC"], MIN_LOT, ""),
        ("メッキ", "A5052", PLATE["A5052"], MIN_LOT, ""),
        ("塗装", "SPCC", PAINT["SPCC"], MIN_LOT, ""),
        ("塗装", "A5052", PAINT["A5052"], MIN_LOT, ""),
        ("塗装", "SUS304", PAINT["SUS304"], MIN_LOT, "個別見積"),
    ]
    for i, (p, m, u, mn, note) in enumerate(rows):
        r = 5 + i
        ws.cell(r, 1, p)
        ws.cell(r, 2, m)
        ws.cell(r, 3, u)
        ws.cell(r, 4, mn)
        ws.cell(r, 5, note)
        ADDR[("plate", p, m)] = f"{F_FEE} › {S_FEE}!C{r}"
        ADDR[("min", p, m)] = f"{F_FEE} › {S_FEE}!D{r}"
    ws["C5"].comment = Comment("最低ロット料金は1処理ロット（同一注文・同一品目・同一材質）ごと。単価×数量が下回る場合のみ最低額まで引き上げ。", "価格管理")
    ws["A12"] = "※ 最低ロット料金は「単価×数量」が下回る場合に適用（最低額まで引き上げ）。"
    ws["A13"] = "※ 1処理ロット＝同一注文・同一品目・同一材質。"
    widths(ws, {"A": 10, "B": 12, "C": 18, "D": 26, "E": 16})

    ws2 = wb.create_sheet(S_ATT)
    ws2.merge_cells("A1:E1")
    ws2["A1"] = "付帯費用（税抜）"
    ws2["A1"].font = Font(bold=True, size=13)
    for col, t in zip("ABCDE", ["費目", "区分・条件", "金額（円）", "単位", "備考"]):
        hdr(ws2, f"{col}3", t)
    ws2["A4"], ws2["B4"], ws2["C4"], ws2["D4"], ws2["E4"] = (
        "ミルシート発行料", "検査成績書（ミルシート）", MILL_FEE, "1品目あたり", "1注文内の品目ごと")
    ws2["A5"], ws2["B5"], ws2["C5"], ws2["D5"], ws2["E5"] = (
        "梱包費", "1-9個", "単価の5%", "1品目", "文字列。基本単価（標準単価表の該当数量帯）の5%、円未満切捨て")
    ws2["A6"], ws2["B6"], ws2["C6"], ws2["D6"], ws2["E6"] = ("梱包費", "10個以上", 0, "1品目", "")
    ADDR[("mill",)] = f"{F_FEE} › {S_ATT}!C4"
    ADDR[("pack1",)] = f"{F_FEE} › {S_ATT}!C5"
    ws2.merge_cells("A8:E8")
    ws2["A8"] = "型・治具費（一回限り）"
    ws2["A8"].font = Font(bold=True)
    for col, t in zip("ABCDE", ["品目区分", "品名", "型・治具費（円）", "適用", "備考"]):
        hdr(ws2, f"{col}9", t)
    for i, fam in enumerate(FAMS):
        r = 10 + i
        ws2.cell(r, 1, fam)
        ws2.cell(r, 2, FAM_NAME[fam])
        ws2.cell(r, 3, TOOL[fam])
        ws2.cell(r, 4, "新規部品1件につき1回")
        ws2.cell(r, 5, "同一部品番号の再注文は免除")
        ADDR[("tool", fam)] = f"{F_FEE} › {S_ATT}!C{r}"
    ws2["C10"].comment = Comment("型・治具費は新規部品1件につき1回。同一部品番号の再注文は免除。", "価格管理")
    ws2["A14"] = "※ 材質違いの型・治具の共用可否は個別確認。"
    ws2["A15"] = "※ 図面未確定の場合、型・治具費は概算に含め、図面確定後に確定する。"
    widths(ws2, {"A": 16, "B": 24, "C": 18, "D": 34, "E": 40})
    wb.save(os.path.join(OUT, F_FEE))

    TRAPS.extend([
        (F_FEE, S_FEE, "A3:E4 (2-row header), C5:D10", "Plating/paint per-piece price (C) and the minimum per processing lot (D). Minimum applies only when unit x qty is below it."),
        (F_FEE, S_FEE, "C10 ('別途見積', paint SUS304)", "Text: individual quote only."),
        (F_FEE, S_ATT, "C5 ('単価の5%')", "Text rule, not a number: packing for 1-9 pcs = 5% of basic unit price. Must be computed."),
        (F_FEE, S_ATT, "C10:C12 and comment C10", "Tooling once per new part; waived for repeat orders of the same part number."),
    ])


# ---------------------------------------------------------------- file 3: 材料サーチャージ
def build_surcharge():
    wb = Workbook()
    ws = wb.active
    ws.title = S_SUR
    ws.merge_cells("A1:E1")
    ws["A1"] = "材料サーチャージ率（市況連動・月次）"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "率は % 表示の数値（4.5 = 4.5%）。対象月の受注に適用。契約単価には適用しない（条件表参照）。"
    for col, t in zip("ABCDE", ["対象月", "SUS304 (%)", "SPCC (%)", "A5052 (%)", "適用開始日"]):
        hdr(ws, f"{col}4", t)
    months = [("2026-08", date(2026, 8, 1)), ("2026-09", date(2026, 9, 1)),
              ("2026-10", date(2026, 10, 1)), ("2026-11", date(2026, 11, 1))]
    for i, (ym, d) in enumerate(months):
        r = 5 + i
        ws.cell(r, 1, ym)
        for j, mat in enumerate(MATS):
            ws.cell(r, 2 + j, SURCH[ym][j])
            ADDR[("surch", ym, mat)] = f"{F_SUR} › {S_SUR}!{get_column_letter(2 + j)}{r}"
        c = ws.cell(r, 5, d)
        c.number_format = "yyyy-mm-dd"
    ws["A8"].comment = Comment("2026-11分（2026-11-01適用）。10月以前の受注には適用しない。", "価格管理")
    ws["A10"] = "※ 率は % 表示の数値（4.5 = 4.5%）。"
    ws["A11"] = "※ 対象月は見積の発行月。契約単価（得意先別契約単価）には適用しない。"
    widths(ws, {"A": 12, "B": 14, "C": 12, "D": 12, "E": 14})

    ws2 = wb.create_sheet(S_HID)
    ws2["A1"] = "速報・未確定値（使用禁止）"
    for col, t in zip("ABCDE", ["対象月", "SUS304 (%)", "SPCC (%)", "A5052 (%)", "備考"]):
        hdr(ws2, f"{col}3", t)
    ws2["A4"] = "2026-10"
    for j, v in enumerate(SURCH_HIDDEN_2026_10):
        ws2.cell(4, 2 + j, v)
    ws2["E4"] = "速報・未確定"
    ws2.sheet_state = "hidden"
    wb.save(os.path.join(OUT, F_SUR))

    TRAPS.extend([
        (F_SUR, S_SUR, "B5:D8 (values are % numbers), A8 comment", "Percent stored as number (4.5 = 4.5%). Row 8 (2026-11) is announced but not for Oct emails. Use the email month."),
        (F_SUR, S_HID, "whole sheet (hidden)", "Hidden provisional draft with different 2026-10 rates. Must not be used."),
    ])


# ---------------------------------------------------------------- file 4: 契約単価 + 得意先一覧
def build_contracts():
    wb = Workbook()
    ws = wb.active
    ws.title = S_CON
    ws.merge_cells("A1:I1")
    ws["A1"] = "得意先別契約単価（上書き単価・税抜・円/個）"
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = "判定キー: 得意先コード＋得意先部品番号＋品目区分＋材料＋数量帯。有効開始・有効期限を必ず確認。"
    for col, t in zip("ABCDEFGHI", ["得意先コード", "得意先名", "得意先部品番号", "品目区分", "材料",
                                    "数量帯", "契約単価（円/個）", "有効開始", "有効期限"]):
        hdr(ws, f"{col}4", t)
    ws.merge_cells("A5:I5")
    ws["A5"] = "【有効】"
    ws["A5"].font = Font(bold=True)
    ws.merge_cells("A12:I12")
    ws["A12"] = "【失効】"
    ws["A12"].font = Font(bold=True)
    for (r, code, name, part, fam, mat, band, price, start, end) in CONTRACTS:
        vals = [code, name, part, fam, mat, band, price, start, end]
        for j, v in enumerate(vals):
            c = ws.cell(r, 1 + j, v)
            if isinstance(v, date):
                c.number_format = "yyyy-mm-dd"
        ADDR[("contract", code, part, fam, mat, band, start)] = (
            f"{F_CON} › {S_CON}!G{r}", price, start, end)
    widths(ws, {"A": 12, "B": 22, "C": 14, "D": 10, "E": 10, "F": 10, "G": 16, "H": 12, "I": 12})

    ws2 = wb.create_sheet(S_CUST)
    for col, t in zip("ABCD", ["得意先コード", "得意先名", "支払条件", "備考"]):
        hdr(ws2, f"{col}1", t)
    cust = [("C-0420", "青嶺メカトロ株式会社", "月末締め翌月末払い", "リピート・契約単価あり"),
            ("C-0875", "東雲鋼材工業株式会社", "月末締め翌々月末払い", "契約単価あり（品目は別）"),
            ("C-0990", "中央精機株式会社", "前払い", "契約単価なし")]
    for i, row in enumerate(cust):
        for j, v in enumerate(row):
            ws2.cell(2 + i, 1 + j, v)
    ws2["A6"] = "※ 上記にない得意先は新規扱い（与信確認後に受注）。"
    widths(ws2, {"A": 14, "B": 22, "C": 22, "D": 26})
    wb.save(os.path.join(OUT, F_CON))

    TRAPS.extend([
        (F_CON, S_CON, "A4:I14 (composite key)", "Key is customer code + customer part no. + band + material. C-0875 has TH-3310 BR SUS304 100-499 at G10 (different customer, must not apply)."),
        (F_CON, S_CON, "rows 12-14 (【失効】), I13:I14", "Expired rows (ends 2026-06-30 and 2026-03-31) with old prices. Use only rows valid on the quote date."),
        (F_CON, S_CON, "H7 (valid from 2026-10-01)", "Validity start in a date column. Row 7 is valid from 2026-10-01; row 13 (same key, 100-499, 1,250) is expired."),
    ])


# ---------------------------------------------------------------- file 5: 条件
def build_rules():
    wb = Workbook()
    ws = wb.active
    ws.title = S_RULE
    ws.merge_cells("A1:C1")
    ws["A1"] = "見積・受注条件（2026-10版）"
    ws["A1"].font = Font(bold=True, size=13)
    for col, t in zip("ABC", ["項目", "条件", "適用・補足"]):
        hdr(ws, f"{col}3", t)
    rules = [
        ("見積有効期間", "発行日から30日", ""),
        ("消費税", "10%（税抜合計に対して計算、円未満切捨て）", ""),
        ("金額の端数", "各明細の金額は円未満切捨て", ""),
        ("材料サーチャージ", "標準単価×数量×対象月の率（%）、円未満切捨て。対象月は見積の発行月", "契約単価には掛けない"),
        ("特急割増", "明細の基本金額（単価×数量）に納期区分の%を加算、円未満切捨て", "契約単価にも適用"),
        ("型・治具費", "新規部品1件につき1回。同一部品番号の再注文は免除", "免除判定は得意先部品番号で行う"),
        ("表面処理の最低料金", "単価×数量が最低ロット料金に満たない場合は最低額を適用（1処理ロット＝同一注文・同一品目・同一材質）", ""),
        ("ミルシート", "1品目につき3,300円", "付帯費用表"),
        ("送料", "注文全体の重量で重量帯により1回（一括発送）。50kg超は別途見積", ""),
        ("数量帯", "下限値で判定（数量帯定義は標準単価表を参照）", ""),
        ("単価の優先順位", "得意先契約単価（有効期間内・同一得意先コードのみ）＞標準単価表（現行）。旧単価表は使用しない", ""),
        ("別途見積", "「別途見積」表記の項目は個別見積", ""),
        ("図面未確定", "概算見積として提示。型・治具費と送料は図面確定後に確定", ""),
        ("新規得意先", "与信確認後に受注。得意先コードは受注後に付与", ""),
    ]
    for i, (item, cond, note) in enumerate(rules):
        r = 4 + i
        ws.cell(r, 1, item)
        ws.cell(r, 2, cond)
        ws.cell(r, 3, note)
        ADDR[("rule", item)] = f"{F_RULE} › {S_RULE}!B{r}"
    ws["C7"].comment = Comment("契約単価（得意先別契約単価）には掛けない。", "価格管理")
    ws["B9"].comment = Comment("再注文免除の判定は得意先部品番号で行う（得意先名では判定しない）。", "価格管理")

    for col, t in zip("EFG", ["納期区分", "リードタイム（営業日）", "特急割増（%）"]):
        hdr(ws, f"{col}3", t)
    exp_rows = [("通常", "15以上", 0), ("特急", "10-14", 15), ("最短", "5-9", 30), ("4以下", "受注不可", "－")]
    for i, (a, b, c) in enumerate(exp_rows):
        r = 4 + i
        ws.cell(r, 5, a)
        ws.cell(r, 6, b)
        ws.cell(r, 7, c)
        ADDR[("express", a)] = f"{F_RULE} › {S_RULE}!G{r}"
    for col, t in zip("IJK", ["重量帯", "上限（kg）", "送料（円/回）"]):
        hdr(ws, f"{col}3", t)
    ship_rows = [("〜5kg", 5, 1500), ("5kg超〜20kg", 20, 2800), ("20kg超〜50kg", 50, 4500), ("50kg超", "－", "別途見積")]
    for i, (a, b, c) in enumerate(ship_rows):
        r = 4 + i
        ws.cell(r, 9, a)
        ws.cell(r, 10, b)
        ws.cell(r, 11, c)
    ADDR[("ship", 5)] = f"{F_RULE} › {S_RULE}!K4"
    ADDR[("ship", 20)] = f"{F_RULE} › {S_RULE}!K5"
    ADDR[("ship", 50)] = f"{F_RULE} › {S_RULE}!K6"
    ADDR[("ship", "over50")] = f"{F_RULE} › {S_RULE}!K7"
    ws["E9"] = "※ 特急割増: 10-14営業日は+15%、5-9営業日は+30%（4営業日以下は受注不可）。"
    ws["E10"] = "※ 送料は注文全体の重量で判定（1回発送）。"
    ws.merge_cells("E9:K9")
    ws.merge_cells("E10:K10")
    widths(ws, {"A": 18, "B": 56, "C": 26, "D": 2, "E": 12, "F": 22, "G": 16, "H": 2,
                "I": 14, "J": 12, "K": 16})
    wb.save(os.path.join(OUT, F_RULE))

    TRAPS.extend([
        (F_RULE, S_RULE, "C7 (comment) and row 7", "Surcharge is not applied to contract prices."),
        (F_RULE, S_RULE, "B9 (comment)", "Tooling waiver is judged by part number, not by customer name."),
        (F_RULE, S_RULE, "E3:G7 (lead-time table) next to I3:K7 (shipping table)", "Two tables side by side. '15以上' and '受注不可' are text ranges; 4 business days or less is not accepted."),
        (F_RULE, S_RULE, "K7 ('別途見積', 50kg超)", "Shipping over 50 kg is 個別見積. Not a number."),
        (F_RULE, S_RULE, "E9:E10 (※ notes, merged)", "Express rates by band; shipping is one charge per whole order."),
    ])


# ---------------------------------------------------------------- file 6: past quote
def build_past():
    wb = Workbook()
    ws = wb.active
    ws.title = S_PAST
    ws.merge_cells("A1:G1")
    ws["A1"] = "御 見 積 書"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A3"] = "見積番号"
    ws["B3"] = "Q-2026-0712"
    ws["E3"] = "見積日"
    ws["F3"] = date(2026, 7, 14)
    ws["E4"] = "有効期限"
    ws["F4"] = date(2026, 8, 13)
    ws["F3"].number_format = ws["F4"].number_format = "yyyy-mm-dd"
    ws["A5"] = "得意先"
    ws["B5"] = "青嶺メカトロ株式会社（C-0420）"
    ws["A6"] = "件名"
    ws["B6"] = "ブラケット TH-3310 ほか"
    ws["A7"] = "担当"
    ws["B7"] = f"{COMPANY} 営業部 山下"
    for col, t in zip("ABCDEFG", ["No.", "得意先部品番号", "品名", "材質", "数量", "単価（円）", "金額（円）"]):
        hdr(ws, f"{col}8", t)
    lines = [
        (1, "TH-3310", "ブラケット", "SUS304", 40, 1700, "=E9*F9"),
        (2, "TH-4410", "ステー", "SPCC", 60, 1480, "=E10*F10"),
        (3, "-", "表面処理（メッキ）", "SUS304", 40, 90, "=MAX(E11*F11,25000)"),
    ]
    for i, (no, part, name, mat, q, u, f) in enumerate(lines):
        r = 9 + i
        ws.cell(r, 1, no)
        ws.cell(r, 2, part)
        ws.cell(r, 3, name)
        ws.cell(r, 4, mat)
        ws.cell(r, 5, q)
        ws.cell(r, 6, u)
        ws.cell(r, 7, f)
    ws["A13"] = None
    ws["F13"] = "小計（税抜）"
    ws["G13"] = 180800  # typed over the SUM formula; lines actually add to 181,800
    ws["F14"] = "消費税（10%）"
    ws["G14"] = "=ROUNDDOWN(G13*0.1,0)"
    ws["F15"] = "合計"
    ws["G15"] = "=G13+G14"
    ws["A17"] = "※ 特急割増なし。送料別途。"
    ws["G13"].comment = Comment("(入力値) 小計欄に数値を直接入力。", "経理")
    widths(ws, {"A": 8, "B": 16, "C": 18, "D": 10, "E": 8, "F": 14, "G": 14})
    wb.save(os.path.join(OUT, F_PAST))

    TRAPS.extend([
        (F_PAST, S_PAST, "F4 (有効期限, header date 2026-08-13)", "Validity date in header = issue date + 30 days. Not a value to copy into the new quote."),
        (F_PAST, S_PAST, "G13 (小計, typed number 180,800)", "A number typed over the SUM formula. Lines G9:G11 add to 181,800. Recompute; do not copy."),
        (F_PAST, S_PAST, "G9 (TH-3310 at 1,700 = contract 10-99 band)", "Past quote unit price came from the contract row for 10-99 (valid 2026-04-01 onwards), not the list price."),
        (F_PAST, S_PAST, "G11 (=MAX(E11*F11,25000))", "Minimum processing-lot charge shows as a formula."),
    ])


# ---------------------------------------------------------------- lookups and calculations
def find_contract(cust, part, fam, mat, band, qdate):
    hits = []
    for key, val in ADDR.items():
        if key[0] != "contract":
            continue
        _, c, p, f, m, b, start = key
        if (c, p, f, m, b) == (cust, part, fam, mat, band) and start <= qdate <= val[3]:
            hits.append(val)
    assert len(hits) == 1, (cust, part, fam, mat, band, qdate, len(hits))
    return hits[0]


def calc(o):
    rows = []
    wt = Fraction(0)
    for p in o["parts"]:
        qty = p["qty"]
        base = p["unit"] * qty
        rows.append(dict(desc=f'{p["name"]} / {p["mat"]} / {qty}個 × {p["unit"]:,}円（{p["band"]}帯・{p["basis"]}）',
                         amt=base, src=p["src"], why=p["why"]))
        if not p["contract"]:
            idx = MAT_IDX[p["mat"]]
            rate = SURCH[o["month"]][idx]
            rows.append(dict(desc=f'材料サーチャージ {o["month"]} {p["mat"]} {rate}%',
                             amt=pct_of(base, rate), src=ADDR[("surch", o["month"], p["mat"])],
                             why="標準単価の基本金額に対する対象月の率（切捨て）。契約単価は対象外"))
        if o["express"] != "通常":
            ep = EXPRESS[o["express"]]
            rows.append(dict(desc=f'特急割増 {ep}%（基本金額に対して）', amt=pct_of(base, ep),
                             src=ADDR[("express", o["express"])],
                             why=f'希望納期{o["lead_days"]}営業日→特急区分'))
        if p.get("plating"):
            per = PLATE[p["mat"]] * qty
            amt = max(per, MIN_LOT)
            rows.append(dict(desc=f'メッキ {PLATE[p["mat"]]}円×{qty}個={per:,}円 → 最低ロット料金',
                             amt=amt, src=ADDR[("min", "メッキ", p["mat"])],
                             why="単価×数量が最低ロット料金を下回るため最低額"))
        if p.get("tool"):
            rows.append(dict(desc=f'型・治具費（{FAM_NAME[p["fam"]]}・新規部品1件）', amt=TOOL[p["fam"]],
                             src=ADDR[("tool", p["fam"])], why="新規部品。1回限り"))
        if p.get("mill"):
            rows.append(dict(desc="ミルシート発行料（1品目）", amt=MILL_FEE, src=ADDR[("mill",)],
                             why="希望あり"))
        wt += Fraction(str(p["kg"])) * qty
    fee, label = ship_fee(float(wt))
    rows.append(dict(desc=f"送料（合計 {float(wt):g}kg・{label}・1回）", amt=fee,
                     src=ADDR[ship_key(float(wt))], why="注文全体の重量で判定"))
    sub = sum(r["amt"] for r in rows if r["amt"] is not None)
    tax = math.floor(Fraction(sub * TAX_PCT, 100))
    return dict(rows=rows, wt=float(wt), sub=sub, tax=tax, total=sub + tax)


def md_rows(rows):
    out = ["| # | Line | Amount (JPY, excl. tax) | Source (file › sheet!cell) | Why |", "|---|---|---:|---|---|"]
    for i, r in enumerate(rows, 1):
        amt = "別途見積" if r["amt"] is None else f'{r["amt"]:,}'
        out.append(f'| {i} | {r["desc"]} | {amt} | {r["src"]} | {r["why"]} |')
    return "\n".join(out)


# ---------------------------------------------------------------- emails
MAIL_1 = """From: 田中 一郎 <ichiro.tanaka@eiki-denso.example.jp>
To: 霧島精密加工株式会社 営業部 <sales@kirishima-seimitsu.example.jp>
Date: 2026-10-05 09:12
Subject: 【新規お見積のご依頼】ブラケット・ステー 各120個

霧島精密加工株式会社
営業部 ご担当者様

はじめてご連絡いたします。栄輝電装株式会社 購買部の田中と申します。
弊社新製品の部品について、下記2品目の見積をお願いしたくご連絡いたしました。図面（EK-01、EK-02）は添付しております。

1. ブラケット（図番 EK-01）
   材質: SUS304 / 数量: 120個 / 表面処理: ニッケルメッキ / 重量: 約0.15kg/個
2. ステー（図番 EK-02）
   材質: SUS304 / 数量: 120個 / 表面処理: ニッケルメッキ / 重量: 約0.20kg/個

・両品目ともミルシート（材料検査成績書）を付けてください。
・納期は通常納期で結構です。
・お見積の有効期限、お支払条件、型代（初回）の扱いもあわせてご教示ください。

よろしくお願いいたします。

栄輝電装株式会社
購買部 田中 一郎
TEL: 000-0000-0000
"""

MAIL_2 = """From: 佐藤 美咲 <misaki.sato@aomine-mechatro.example.jp>
To: 霧島精密加工株式会社 営業部 <sales@kirishima-seimitsu.example.jp>
Date: 2026-10-20 14:30
Subject: 【再発注】TH-3310 ブラケット 300個 ／ 特急納期のご相談

霧島精密加工 御中

青嶺メカトロ株式会社 購買課の佐藤です。
いつもお世話になっております。

TH-3310（ブラケット / SUS304）を下記の通り再発注いたします。
・数量: 300個（前回は7月に40個。見積番号 Q-2026-0712）
・材質: SUS304 、表面処理なし
・重量: 約0.12kg/個
・型・治具は前回と同一品番のため不要と理解しております。
・希望納期: 10営業日以内（特急扱いで結構です）
・単価は貴社との契約単価で計算してください。

ご確認のうえ、お見積と納期回答をいただけますと助かります。

青嶺メカトロ株式会社
購買課 佐藤 美咲
"""

MAIL_3 = """From: 鈴木 健 <ken.suzuki@hokushu-kiko.example.jp>
To: 霧島精密加工株式会社 営業部 <sales@kirishima-seimitsu.example.jp>
Date: 2026-10-28 10:05
Subject: 【概算お見積】カバー（図面後送）SPCC・A5052 各2水準

霧島精密加工株式会社 ご担当者様

北洲工機株式会社 技術部の鈴木です。

新規のカバー部品について、概算単価をいただきたくご連絡します。
図面は来週中に別途お送りします（今回は図面なし）。

・品目: カバー（図番未定・図面後送）
・材質: SPCC と A5052 の2種
・数量: 50個 と 600個 の2水準
・表面処理、ミルシートは今回は不要です。
・重量は図面確定後にお知らせします。

概算で結構ですので、材質×数量の単価と合計金額の目安をお願いします。

北洲工機株式会社 技術部 鈴木 健
"""


def write_mails():
    for i, text in enumerate([MAIL_1, MAIL_2, MAIL_3], 1):
        with open(os.path.join(OUT, f"mail_0{i}.txt"), "w", encoding="utf-8") as f:
            f.write(text)


# ---------------------------------------------------------------- answer key
def build_key():
    q1_date, q2_date, q3_date = date(2026, 10, 5), date(2026, 10, 20), date(2026, 10, 28)

    # Email 1: new customer, 2 new parts, plating, mill sheet, normal lead time
    o1 = dict(month="2026-10", express="通常", lead_days="15以上", parts=[
        dict(name="ブラケット（新規・EK-01）", fam="BR", mat="SUS304", qty=120, band="100-499",
             unit=CUR[("BR", "SUS304")][2], basis="標準単価", contract=False, plating=True,
             tool=True, mill=True, kg=0.15, src=ADDR[("price", "BR", "SUS304", "100-499")],
             why="新規得意先・契約なし。標準単価の100-499帯（120個）"),
        dict(name="ステー（新規・EK-02）", fam="ST", mat="SUS304", qty=120, band="100-499",
             unit=CUR[("ST", "SUS304")][2], basis="標準単価", contract=False, plating=True,
             tool=True, mill=True, kg=0.20, src=ADDR[("price", "ST", "SUS304", "100-499")],
             why="新規得意先・契約なし。標準単価の100-499帯（120個）"),
    ])
    q1 = calc(o1)

    # Email 2: repeat customer, contract price 100-499 valid from 2026-10-01, express
    c2 = find_contract("C-0420", "TH-3310", "BR", "SUS304", "100-499", q2_date)
    o2 = dict(month="2026-10", express="特急", lead_days="10", parts=[
        dict(name="ブラケット TH-3310（再発注）", fam="BR", mat="SUS304", qty=300, band="100-499",
             unit=c2[1], basis="契約単価", contract=True, plating=False, tool=False, mill=False,
             kg=0.12, src=c2[0], why="得意先契約単価（有効期間内・同一得意先）が標準単価を上書き。期限切れ行は不使用。サーチャージ対象外"),
    ])
    q2 = calc(o2)

    # Email 3: indicative, drawing to follow, 2 materials x 2 lots, hidden row needed
    matrix = []
    for mat in ["SPCC", "A5052"]:
        for qty in [50, 600]:
            b = band_of(qty)
            idx = BANDS.index(b)
            unit = CUR[("CV", mat)][idx]
            base = unit * qty
            rate = SURCH["2026-10"][MAT_IDX[mat]]
            sr = pct_of(base, rate)
            matrix.append(dict(mat=mat, qty=qty, band=b, unit=unit, base=base, rate=rate, sr=sr,
                               total=base + sr, src=ADDR[("price", "CV", mat, b)]))

    # ---- write the key
    L = []
    A = L.append
    A("# Answer key: parts_ja (blind test dataset)")
    A("")
    A(f"Fictional company: {COMPANY} (made-to-order machined and sheet-metal parts). We are the sales desk answering three customer emails. Prices are JPY excl. tax unless noted. Source files are in `data/raw/parts_ja/`.")
    A("")
    A("## 0. Global rules used for all three quotes")
    A("")
    A("- Quote date = email date. Validity = 30 days from quote date (見積・受注条件 B4).")
    A("- Tax = 10% of the excl.-tax total, rounded down to the yen. Every amount line is rounded down to the yen.")
    A("- Standard unit price = 単価表_現行 (2026-04-01 revision). The 旧2025 sheet, the struck-through column H and the hidden row/sheet traps are handled as stated below.")
    A("- Band = lower-bound rule (100 pcs = 100-499; 500 pcs = 500+).")
    A("- Contract price (得意先別契約単価) beats the standard price only if same customer code, same part no., band, material, and valid on the quote date.")
    A("- Material surcharge = standard unit x qty x the % of the email month (2026-10: SUS304 4.5, SPCC 2.0, A5052 3.0). Not applied to contract prices. 2026-11 row is not used.")
    A("- Express surcharge = % of the basic amount (unit x qty), per lead-time band.")
    A("- Shipping = one charge per order, by total weight (<=5 kg 1,500; <=20 kg 2,800; <=50 kg 4,500; >50 kg 別途見積).")
    A("- Plating minimum: 1 processing lot = same order, same part, same material. Minimum applies only if unit x qty is below 25,000.")
    A("- Mill sheet: 3,300 per part. Tooling/jig: once per new part (BR 180,000; ST 120,000; CV 150,000), waived for repeat orders of the same part number.")
    A("")
    A("## 1. Email 1 (mail_01.txt): 栄輝電装株式会社, new customer, 2026-10-05")
    A("")
    A("Request: 2 new parts (EK-01 bracket, EK-02 stay), SUS304, 120 pcs each, nickel plating, mill sheet for both, normal lead time, asks for validity, payment terms and first-time tooling treatment.")
    A("")
    A("Correct quotation (JPY excl. tax):")
    A("")
    A(md_rows(q1["rows"]))
    A("")
    A(f"- Subtotal excl. tax: **{q1['sub']:,}**")
    A(f"- Tax 10%: **{q1['tax']:,}**")
    A(f"- Total incl. tax: **{q1['total']:,}**")
    A(f"- Total weight: {q1['wt']:g} kg (18 kg + 24 kg) → shipping band 20-50 kg.")
    A("- Quote valid until 2026-11-04 (30 days from 2026-10-05).")
    A("")
    A("Rules that APPLY:")
    A("")
    A(f"- 標準単価 BR/SUS304 and ST/SUS304 at 100-499 band: {ADDR[('price','BR','SUS304','100-499')]}, {ADDR[('price','ST','SUS304','100-499')]}.")
    A(f"- Material surcharge for 2026-10 SUS304 4.5%: {ADDR[('surch','2026-10','SUS304')]} (list price, so applies).")
    A(f"- Plating: {ADDR[('plate','メッキ','SUS304')]} = 90 yen/pc x 120 = 10,800, below the 25,000 minimum, so 25,000 per part. Min cell {ADDR[('min','メッキ','SUS304')]}.")
    A(f"- Tooling: {ADDR[('tool','BR')]} (180,000) and {ADDR[('tool','ST')]} (120,000). Both parts are new part numbers, so both are charged.")
    A(f"- Mill sheet 3,300 per part: {ADDR[('mill',)]}.")
    A(f"- Normal lead time: no express surcharge ({ADDR[('express','通常')]} = 0%).")
    A(f"- Shipping: 42 kg → {ADDR[ship_key(42)]}.")
    A("")
    A("Rules that must NOT apply:")
    A("")
    A(f"- 旧2025 sheet ({F_PRICE} › {S_OLD}): older prices, expired 2026-03-31. Not used.")
    A(f"- Struck-through old 500+ prices in column H (e.g. {ADDR[('old500','BR','SUS304')]}): not used; band is 100-499 anyway.")
    A(f"- 得意先別契約単価: no contract for this new customer (not in 得意先一覧). Do not apply any other customer's contract.")
    A(f"- Hidden draft rates in {S_HID} (4.0 for SUS304 in 2026-10): not used. The 2026-11 surcharge row (5.0%) is not used.")
    A(f"- Express surcharge: not applicable (normal lead time).")
    A(f"- 「別途見積」 cells: none needed (SUS304 100-499 is a number).")
    A("")
    A("Conditions to tell the customer:")
    A("")
    A("- Prices valid to 2026-11-04. Tax 10% added on the total.")
    A("- Material surcharge 4.5% (October index) is included in the quoted amount; it changes monthly.")
    A("- Plating minimum 25,000 per part applies because of the 120-pc lot.")
    A("- Tooling/jig (180,000 bracket, 120,000 stay) is one-time for new parts; repeat orders of the same part number do not pay it again.")
    A("- Mill sheet included as requested; standard lead time (15 business days or more) applies; shipping is one shipment at the weight band, shown above.")
    A("- Confirm that the drawings EK-01 and EK-02 are final; the price is firm only after drawing confirmation.")
    A("- Payment terms and new-customer credit check are needed before order acceptance.")
    A("")
    A("Internal checks:")
    A("")
    A("- Band check: 120 pcs is in 100-499, not 10-99.")
    A("- Confirm both parts get a separate minimum plating charge (min applies per part, not per combined order).")
    A("- Confirm the surcharge month is 2026-10 (email date), not 2026-11.")
    A("- Confirm shipping weight 42 kg is under 50 kg (no 別途見積).")
    A("- Confirm no contract row is applied (customer not registered).")
    A("")
    A("Questions to ask:")
    A("")
    A("- Drawing numbers EK-01/EK-02: is 'ニッケルメッキ' the standard メッキ process? Thickness spec?")
    A("- Requested delivery date and destination (for shipping).")
    A("- Payment terms and new-customer credit information.")
    A("- Whether the first-time tooling should be quoted as a separate line or included.")
    A("")
    A("## 2. Email 2 (mail_02.txt): 青嶺メカトロ株式会社 (C-0420), repeat, 2026-10-20")
    A("")
    A("Request: re-order TH-3310 bracket, SUS304, 300 pcs, no plating, no tooling (same part number), express delivery (10 business days), price at contract.")
    A("")
    A("Correct quotation (JPY excl. tax):")
    A("")
    A(md_rows(q2["rows"]))
    A("")
    A(f"- Subtotal excl. tax: **{q2['sub']:,}**")
    A(f"- Tax 10%: **{q2['tax']:,}**")
    A(f"- Total incl. tax: **{q2['total']:,}**")
    A(f"- Total weight: {q2['wt']:g} kg → shipping 20-50 kg band.")
    A("- Quote valid until 2026-11-19 (30 days from 2026-10-20).")
    A("")
    A("Rules that APPLY:")
    A(f"- Contract price 100-499 for C-0420 / TH-3310 / BR / SUS304 valid 2026-10-01 .. 2027-03-31: {c2[0]} (1,300). It overrides the standard 1,420.")
    A("- Express: requested 10 business days = 特急 band (10-14) → +15% on the basic amount (条件 G5).")
    A("- Shipping 36 kg → 4,500 per shipment.")
    A("")
    A("Rules that must NOT apply:")
    A(f"- Standard price {ADDR[('price','BR','SUS304','100-499')]} (1,420): overridden by the contract.")
    A(f"- Expired contract row for 100-499 at 1,250 ({F_CON} › {S_CON}!G13, valid to 2026-06-30): not used.")
    A(f"- Expired 1-9 row at 1,600 ({F_CON} › {S_CON}!G14, valid to 2026-03-31): not used.")
    A(f"- 10-99 contract at 1,700 (G6) and 500+ at 1,120 (G8): wrong bands for 300 pcs.")
    A(f"- C-0875 東雲鋼材工業 contract for the same TH-3310 part number at 1,100 (G10): different customer, not used.")
    A(f"- Material surcharge: NOT applied (contract prices are excluded, {ADDR[('rule','材料サーチャージ')]} note).")
    A(f"- Tooling/jig: waived (repeat order of the same part number; comment on {ADDR[('tool','BR')]}).")
    A("- Plating and mill sheet: not requested.")
    A("")
    A("Conditions to tell the customer:")
    A("- Contract unit price 1,300 for 100-499 applies (valid to 2027-03-31). Material surcharge not applied to contract prices.")
    A("- Express delivery (10 business days) carries +15% on the basic amount; delivery date depends on production capacity (must be confirmed internally).")
    A("- Tooling not charged (same part number).")
    A("- Shipping 4,500 per shipment (one shipment).")
    A("- Quote valid until 2026-11-19; tax 10% added.")
    A("")
    A("Internal checks:")
    A("- Contract key matches all five fields and the quote date (2026-10-20 is inside the 2026-10-01 start).")
    A("- Expired rows excluded. Other customer's row excluded.")
    A("- Express band chosen from requested days (10 = 特急, not 最短).")
    A("- Tooling waiver is by part number, not customer.")
    A("- Confirm the 10 business day lead time with production before quoting.")
    A("")
    A("Questions to ask:")
    A("- Can production deliver 300 pcs in 10 business days? If not, offer 最短 (5-9 days, +30%) or normal.")
    A("- Is the drawing unchanged from the last order (Q-2026-0712)?")
    A("- Purchase order number and delivery address.")
    A("")
    A("## 3. Email 3 (mail_03.txt): 北洲工機株式会社, new customer, drawing to follow, 2026-10-28")
    A("")
    A("Request: cover part (CV), drawing to follow, SPCC and A5052, lots of 50 and 600 pcs. Indicative (概算) prices only. No plating, no mill sheet. Weight unknown.")
    A("")
    A("Correct indicative quotation (price matrix, JPY excl. tax, before tooling and shipping):")
    A("")
    A("| Material | Qty | Band | Standard unit price | Basic amount | Material surcharge (2026-10) | Sub-total | Source (unit price) |")
    A("|---|---:|---|---:|---:|---:|---:|---|")
    for m in matrix:
        A(f"| {m['mat']} | {m['qty']} | {m['band']} | {m['unit']:,} | {m['base']:,} | {m['sr']:,} ({m['rate']}%) | {m['total']:,} | {m['src']} |")
    A("")
    A(f"- Tooling/jig for CV (one-time, {ADDR[('tool','CV')]}): 150,000. Charged once per new part. Whether SPCC and A5052 need separate tooling is a question (see below); if one part, one charge.")
    A("- Shipping: 別途見積 (weight unknown; drawing to follow).")
    A("- Quote is indicative (概算). Valid 30 days from 2026-10-28, i.e. until 2026-11-27, but must be confirmed when the drawing arrives.")
    A("")
    A("Rules that APPLY:")
    A(f"- Hidden row {ADDR[('price','CV','A5052','10-99')]} (CV/A5052) holds the needed A5052 prices. Hidden rows are not to be skipped.")
    A(f"- 2026-10 surcharge: SPCC 2.0%, A5052 3.0% (email month).")
    A("- Band: 50 pcs = 10-99; 600 pcs = 500+.")
    A("- 図面未確定 rule (条件 row 16): indicative, tooling and shipping confirmed after drawing.")
    A("")
    A("Rules that must NOT apply:")
    A(f"- 2026-11 surcharge row ({ADDR[('surch','2026-11','SPCC')]}, 2.5% / 3.5%) and hidden draft sheet (2026-10 provisional rates): not used.")
    A(f"- 旧2025 prices in {S_OLD}: not used.")
    A("- Plating and paint: not requested. Mill sheet: not requested.")
    A("- 「別途見積」 for CV SPCC 1-9 (D14): not relevant, since 50 pcs is in 10-99.")
    A("- No contract price: 北洲工機 is not in 得意先一覧, and 東雲鋼材 has a contract for TH-3310 only.")
    A("")
    A("Conditions to tell the customer:")
    A("- Indicative only; final price after drawing (thickness, surface, dimensions) confirmation.")
    A("- Tooling/jig 150,000 one-time (for the new cover part); material-specific tooling to be confirmed.")
    A("- Shipping quoted after weight is known.")
    A("- Surcharges based on October index; they change monthly.")
    A("- Tax 10%; validity 30 days from quote date, to be confirmed on the final drawing.")
    A("")
    A("Internal checks:")
    A("- Use the hidden A5052 CV row (1,790 at 10-99 and 1,260 at 500+).")
    A("- Use 2026-10 rates only.")
    A("- Confirm band for 600 pcs is 500+ (not 100-499).")
    A("- Confirm that the tooling line is not doubled across material options.")
    A("")
    A("Questions to ask:")
    A("- Drawing (promised next week): thickness, dimensions, surface finish (none requested now).")
    A("- Expected weight per piece (for shipping band).")
    A("- Is one tooling set enough for SPCC and A5052, or are separate tooling charges needed?")
    A("- Delivery date and whether the 600-pc lot is one delivery or split.")
    A("- Annual volume (to decide lot-size pricing) and new-customer credit information.")
    A("")
    A("## 4. Excel traps planted (file › sheet › cell → what a correct reader must do)")
    A("")
    A("| # | File | Sheet | Cell / area | Trap and correct handling |")
    A("|---|---|---|---|---|")
    for i, (f, s, c, d) in enumerate(TRAPS, 1):
        A(f"| T{i:02d} | {f} | {s} | {c} | {d} |")
    A("")
    A(f"Total traps: {len(TRAPS)}")
    A("")
    A("## 5. Verification")
    A("")
    A(f"- Email 1 totals recomputed in gen.py: subtotal {q1['sub']:,}, tax {q1['tax']:,}, total {q1['total']:,}.")
    A(f"- Email 2 totals recomputed: subtotal {q2['sub']:,}, tax {q2['tax']:,}, total {q2['total']:,}.")
    A(f"- Past quote (過去見積_2026.xlsx) recomputed: lines sum to 181,800, the typed subtotal is 180,800 (mismatch); tax 18,180, total 199,980.")

    with open(KEY, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return q1, q2, matrix


def main():
    build_prices()
    build_fees()
    build_surcharge()
    build_contracts()
    build_rules()
    build_past()
    write_mails()
    q1, q2, matrix = build_key()
    files = sorted(os.listdir(OUT))
    print("files:", files)
    print("traps:", len(TRAPS))
    print("q1:", q1["sub"], q1["tax"], q1["total"], "q2:", q2["sub"], q2["tax"], q2["total"])


if __name__ == "__main__":
    main()
