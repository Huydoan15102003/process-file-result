# -*- coding: utf-8 -*-
"""Blind test dataset generator: fictional Japanese event-rental company (rental_ja).

Writes the raw files to data/raw/rental_ja/ and the hidden answer key to
data/_answer_key/rental_ja.md. All totals are computed here and asserted.
"""
import os
import datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.comments import Comment

ROOT = "/home/valtec/Ai agent build"
OUT = os.path.join(ROOT, "data", "raw", "rental_ja")
KEY = os.path.join(ROOT, "data", "_answer_key", "rental_ja.md")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.dirname(KEY), exist_ok=True)

F_PRICE = "機材料金表.xlsx"
F_DELIV = "配送・スタッフ料金.xlsx"
F_RULE = "レンタル規約・見積ルール.xlsx"
F_CUST = "取引先マスタ.xlsx"
F_PQ1 = "見積_2025-ミナトプランニング.xlsx"
F_PQ2 = "見積_2025-オオタ建設.xlsx"
S_PRICE = "料金表_2026"
S_OLD = "料金表_2025"
S_DELIV = "配送・設営料金"
S_STAFF = "スタッフ料金"
S_RULE = "規約"
S_CUST = "取引先"
S_PQ = "見積"

PEAK = (dt.date(2026, 12, 20), dt.date(2027, 1, 5))   # 年末
GW = (dt.date(2027, 4, 29), dt.date(2027, 5, 5))      # GW
THRESHOLD = 150000
STAFF_BASE = 18000   # オペレーター 1名1日(8h)
STAFF_OT = 2500      # 残業 1名1時間
DELIV = {"A": {"2t": 15000, "4t": 22000},
         "B": {"2t": 25000, "4t": 35000},
         "C": {"2t": 40000, "4t": 55000}}
DELIV_ROW = {"A": 5, "B": 6, "C": 7}
WD = "月火水木金土日"

TRAPS = []
REF = {}        # (code,size) -> sheet/cell refs in 料金表_2026
SETREF = {}
RULEREF = {}
DELIVREF = {}
STAFFREF = {}
CUSTREF = {}
PQREF = {}


def trap(f, s, cell, what):
    TRAPS.append((f, s, cell, what))


def cmt(ws, addr, text):
    ws[addr].comment = Comment(text, "rental-ops")


def title(ws, rng, text, size=13):
    ws.merge_cells(rng)
    addr = rng.split(":")[0]
    ws[addr] = text
    ws[addr].font = Font(bold=True, size=size)


def jd(d):
    return f"{d.year}年{d.month}月{d.day}日（{WD[d.weekday()]}）"


# ---------------------------------------------------------------- price list
ITEM_DEFS = {
    # (code, size): (name, unit, price, stock, old_struck, note, hidden)
    ("SPK-01", "10インチ"): ("パワードスピーカー", "台", 3000, 12, 2800, "", False),
    ("SPK-02", "15インチ"): ("パワードスピーカー", "台", 5500, 6, None, "", False),
    ("SPK-09", "中"): ("旧型スピーカー", "台", 2000, 0, None, "廃止（非表示行）", True),
    ("MIX-01", "16ch"): ("ミキサー", "台", 4000, 4, None, "", False),
    ("MIC-01", "単品"): ("ワイヤレスマイク", "本", 2000, 10, None, "", False),
    ("LED-01", "小"): ("LEDパー", "台", 1500, 20, None, "", False),
    ("LED-02", "大"): ("LEDパー", "台", 2500, 10, None, "", False),
    ("MOV-01", "標準"): ("ムービングライト", "台", 6000, 4, None, "", False),
    ("RIG-01", "一式"): ("機材吊り込み作業", "式", "要相談", None, None, "個別見積", False),
    ("TNT-01", "3x3m"): ("業務用テント", "張", 4000, 6, None, "", False),
    ("TNT-01", "3x6m"): ("業務用テント", "張", 7000, 4, None, "", False),
    ("CHR-01", "標準"): ("パイプ椅子", "脚", 150, 240, 180, "", False),
    ("TBL-01", "180cm"): ("折りたたみテーブル", "台", 500, 40, None, "", False),
    ("WV-01", "—"): ("損害補償料", "—", "レンタル料の10%", None, None, "任意・推奨", False),
}
OLD2025 = {
    ("SPK-01", "10インチ"): 2800, ("SPK-02", "15インチ"): 5000, ("MIX-01", "16ch"): 3800,
    ("MIC-01", "単品"): 2000, ("LED-01", "小"): 1500, ("LED-02", "大"): 2400,
    ("MOV-01", "標準"): 5800, ("TNT-01", "3x3m"): 3800, ("TNT-01", "3x6m"): 6500,
    ("CHR-01", "標準"): 180, ("TBL-01", "180cm"): 500,
}
LAYOUT = [
    ("SEC", "【音響】"),
    ("ITEM", ("SPK-01", "10インチ")),
    ("ITEM", ("SPK-02", "15インチ")),
    ("ITEM", ("SPK-09", "中")),
    ("ITEM", ("MIX-01", "16ch")),
    ("ITEM", ("MIC-01", "単品")),
    ("BLANK", None),
    ("SEC", "【照明】"),
    ("ITEM", ("LED-01", "小")),
    ("ITEM", ("LED-02", "大")),
    ("ITEM", ("MOV-01", "標準")),
    ("ITEM", ("RIG-01", "一式")),
    ("BLANK", None),
    ("SEC", "【テント・椅子】"),
    ("ITEM", ("TNT-01", "3x3m")),
    ("ITEM", ("TNT-01", "3x6m")),
    ("ITEM", ("CHR-01", "標準")),
    ("ITEM", ("TBL-01", "180cm")),
    ("BLANK", None),
    ("SEC", "【その他】"),
    ("ITEM", ("WV-01", "—")),
    ("BLANK", None),
    ("NOTE", "※ 1 金額は税抜・1日あたり。日数倍率はレンタル規約（規約シート）で掛ける。"),
    ("NOTE", "※ 2 旧1日料金（取消線）は参考値で、現行料金ではない。"),
    ("NOTE", "※ 3 セットは右の表。セットは構成品の個別合計より安い。"),
    ("NOTE", "※ 4 在庫数は貸出可能数。超過する数量は見積不可。"),
]
SETS = {
    "SET-A": dict(name="音響基本セット", parts=[(("SPK-01", "10インチ"), 2), (("MIX-01", "16ch"), 1), (("MIC-01", "単品"), 2)],
                  price=10000, stock=3),
    "SET-B": dict(name="照明基本セット", parts=[(("LED-01", "小"), 4), (("LED-02", "大"), 2)], price=9000, stock=3),
}


def build_price():
    wb = Workbook()
    ws = wb.active
    ws.title = S_PRICE
    title(ws, "A1:H1", "イベント機材レンタル　料金表（2026年度）", 14)
    ws.merge_cells("A2:H2")
    ws["A2"] = "適用期間: 2026-04-01 〜 2027-03-31　（税抜・1日あたり円）"
    ws.merge_cells("A3:D3")
    ws["A3"] = "品目"
    ws.merge_cells("E3:F3")
    ws["E3"] = "現行（税抜）"
    ws["G3"] = "旧（参考）"
    ws["H3"] = "備考"
    for c, h in enumerate(["品目コード", "品名", "サイズ", "単位", "1日料金", "在庫数", "旧1日料金", "備考"], 1):
        ws.cell(row=4, column=c, value=h).font = Font(bold=True)
    r = 5
    for kind, val in LAYOUT:
        if kind == "SEC":
            ws.cell(row=r, column=1, value=val).font = Font(bold=True)
            if val == "【テント・椅子】":
                trap(F_PRICE, S_PRICE, f"A{r}", "section row splitting the table (with blank rows above and below): read as section, not as an item")
        elif kind == "ITEM":
            code, size = val
            name, unit, price, stock, old, note, hidden = ITEM_DEFS[(code, size)]
            row = [code, name, size, unit, price, stock, old, note]
            for c, v in enumerate(row, 1):
                ws.cell(row=r, column=c, value=v)
            if isinstance(price, int):
                ws.cell(row=r, column=5).number_format = "#,##0"
            if old is not None:
                ws.cell(row=r, column=7).font = Font(strike=True, color="808080")
                trap(F_PRICE, S_PRICE, f"G{r}", f"struck-through old price {old} (not the current price); current is E{r}")
            if hidden:
                ws.row_dimensions[r].hidden = True
                trap(F_PRICE, S_PRICE, f"A{r}:H{r}", "hidden row (discontinued SPK-09): must not be quoted")
            if isinstance(price, str):
                trap(F_PRICE, S_PRICE, f"E{r}", f"price stored as text '{price}': not a number, needs a quote/ask or rule (see rules sheet)")
            REF[(code, size)] = dict(sheet=S_PRICE, cell=f"E{r}", stock=f"F{r}", old=(f"G{r}" if old else None), row=r)
            r += 1
            continue
        elif kind == "NOTE":
            ws.cell(row=r, column=1, value=val)
            if val.startswith("※ 1"):
                trap(F_PRICE, S_PRICE, f"A{r}", "※ notes under the table (conditions: tax-exclusive, multiplier from rules, stock limit)")
        r += 1
    # blank rows split the table
    trap(F_PRICE, S_PRICE, "A11, A17, A23", "blank rows between category sections; the table continues below them")
    # composite key
    t3 = REF[("TNT-01", "3x3m")]["row"]
    t6 = REF[("TNT-01", "3x6m")]["row"]
    trap(F_PRICE, S_PRICE, f"A{t3} / A{t6}", "composite key: code TNT-01 appears twice, size (3x3m vs 3x6m) decides the price (E%d vs E%d)" % (t3, t6))
    # validity
    trap(F_PRICE, S_PRICE, "A2", "validity period 2026-04-01 to 2027-03-31 (applies to the quote dates)")

    # set table side by side (J:M)
    ws.merge_cells("J3:M3")
    ws["J3"] = "セット（バンドル）"
    for c, h in enumerate(["セットコード", "構成品", "セット料金(1日)", "在庫数"], 10):
        ws.cell(row=4, column=c, value=h).font = Font(bold=True)
    r2 = 5
    for code, s in SETS.items():
        comp = s["name"] + "：" + " / ".join(f"{k[0]}({k[1]})×{n}" for k, n in s["parts"])
        for c, v in enumerate([code, comp, s["price"], s["stock"]], 10):
            ws.cell(row=r2, column=c, value=v)
        SETREF[code] = dict(sheet=S_PRICE, cell=f"L{r2}", stock=f"M{r2}", row=r2)
        r2 += 1
    ws["J8"] = "※ セットは構成品の個別合計より安い（規約8-1）。"
    trap(F_PRICE, S_PRICE, "J3:M6", "second table side by side with the item table (columns J:M): sets priced below sum of parts")

    # comments with rules
    cmt(ws, "E4", "税抜・1日あたりの料金。日数倍率は規約シートで掛ける。")
    cmt(ws, "F4", "在庫数は貸出可能数量。超過は見積不可（要相談・代替案）。")
    cmt(ws, "G4", "旧料金は取消線の参考値。現行ではない。")
    cmt(ws, "L4", "セット料金は構成品の個別合計より安い。セットに組める構成品はセットで見積もる（規約8-1）。")
    cmt(ws, f"A{t3}", "コードだけでは一意に決まらない。コード+サイズで照合すること。")
    cmt(ws, f"H{REF[('WV-01', '—')]['row']}", "損害補償は任意（推奨）。機材レンタル料（掛率・繁忙期加算後）の10%。")
    trap(F_PRICE, S_PRICE, "E4, F4, G4, L4, A%d, H%d" % (t3, REF[('WV-01', '—')]['row']), "cell comments carry rules (multiplier/stock/old price/set rule/composite key/damage waiver optional)")
    trap(F_PRICE, S_PRICE, "A1:H1", "merged title cell: headers are in rows 3-4, not row 1")
    trap(F_PRICE, S_PRICE, "A3:H4", "two-row header (group row 3 with merged cells, column names row 4)")

    # hidden sheet: older version
    wo = wb.create_sheet(S_OLD)
    wo["A1"] = "料金表（2025年度・適用終了）"
    wo["A2"] = "適用期間: 2025-04-01 〜 2026-03-31（終了）"
    for c, h in enumerate(["品目コード", "品名", "サイズ", "単位", "1日料金"], 1):
        wo.cell(row=3, column=c, value=h)
    r3 = 4
    for key, price in OLD2025.items():
        name, unit = ITEM_DEFS[key][0], ITEM_DEFS[key][1]
        for c, v in enumerate([key[0], name, key[1], unit, price], 1):
            wo.cell(row=r3, column=c, value=v)
        r3 += 1
    wo.sheet_state = "hidden"
    trap(F_PRICE, S_OLD, "whole sheet (hidden)", "hidden sheet with the 2025 (expired) price list: must not be used for 2026 quotes")

    wb.save(os.path.join(OUT, F_PRICE))


# ---------------------------------------------------------------- delivery & staff
def build_deliv():
    wb = Workbook()
    ws = wb.active
    ws.title = S_DELIV
    title(ws, "A1:D1", "配送・設営料金表（1イベント1回・税抜）")
    ws["A2"] = "適用期間: 2026-04-01 〜 2027-03-31"
    ws.merge_cells("A3:A4")
    ws["A3"] = "区分"
    ws.merge_cells("B3:C3")
    ws["B3"] = "配送・設営料（トラック）"
    ws.merge_cells("D3:D4")
    ws["D3"] = "目安"
    ws["B4"] = "2t"
    ws["C4"] = "4t"
    rows = [("A区分", 15000, 22000, "市内（〜20km）"), ("B区分", 25000, 35000, "20〜50km"),
            ("C区分", 40000, 55000, "50km超"), ("D区分（離島）", "要相談", "要相談", "個別見積")]
    r = 5
    for lab, a, b, d in rows:
        ws.cell(row=r, column=1, value=lab)
        ws.cell(row=r, column=2, value=a)
        ws.cell(row=r, column=3, value=b)
        ws.cell(row=r, column=4, value=d)
        r += 1
    for z, row in DELIV_ROW.items():
        DELIVREF[z] = dict(sheet=S_DELIV, cell2t=f"B{row}", cell4t=f"C{row}")
    trap(F_DELIV, S_DELIV, "B8:C8", "prices as text ('要相談') for zone D: no fixed fee, needs individual quote")
    ws["A10"] = "【無料条件】"
    ws["A10"].font = Font(bold=True)
    ws["A11"] = "機材レンタル料（掛率・繁忙期加算後）がこの金額以上"
    ws["B11"] = THRESHOLD
    ws["C11"] = "配送・設営料 0円"
    ws["B11"].number_format = "#,##0"
    cmt(ws, "B11", "無料条件。機材レンタル料のみで判定（配送・スタッフ・損害補償は含めない）。")
    ws["A13"] = "※ 1 搬入・搬出・設営は1イベント1回（1往復）で計算。"
    ws["A14"] = "※ 2 自社引取の場合、配送・設営料は請求しない（規約46）。"
    ws["A15"] = "※ 3 区分は取引先マスタの配送区分による。"
    trap(F_DELIV, S_DELIV, "A3:D4", "merged title and two-row header (区分 / 2t,4t)")
    trap(F_DELIV, S_DELIV, "B11", "free-delivery threshold is a number cell here; its base is rental total after discount and surcharge (not the grand total)")

    ws2 = wb.create_sheet(S_STAFF)
    title(ws2, "A1:D1", "スタッフ（人員）料金表（税抜）")
    ws2["A2"] = "適用期間: 2026-04-01 〜 2027-03-31"
    for c, h in enumerate(["職種", "基本料金(1名1日・8時間まで)", "残業(1名1時間)", "備考"], 1):
        ws2.cell(row=3, column=c, value=h).font = Font(bold=True)
    srows = [("オペレーター", STAFF_BASE, STAFF_OT, "日数倍率は掛けない。残業は1時間未満切捨て"),
             ("照明技術者", 22000, 3000, ""), ("設営スタッフ", 15000, 2000, "設営料（配送・設営料金表）とは別")]
    r = 4
    for lab, b, o, n in srows:
        for c, v in enumerate([lab, b, o, n], 1):
            ws2.cell(row=r, column=c, value=v)
        r += 1
    STAFFREF["オペレーター"] = dict(sheet=S_STAFF, base="B4", ot="C4")
    ws2["A8"] = "※ 基本料金は1日8時間まで。超過分は残業単価×時間。"
    trap(F_DELIV, S_STAFF, "B4:C4", "operator rates per person per day and per overtime hour (no rental-days multiplier applies)")
    trap(F_DELIV, S_STAFF, "C3", "overtime column is a second rate column: must multiply by hours, not by days")
    wb.save(os.path.join(OUT, F_DELIV))


# ---------------------------------------------------------------- rules
def build_rules():
    wb = Workbook()
    ws = wb.active
    ws.title = S_RULE
    title(ws, "A1:D1", "レンタル規約・見積ルール（2026年度）")
    ws["A2"] = "適用期間: 2026-04-01 〜 2027-03-31"
    ws["A3"] = "【1. 日数倍率】"
    for c, h in enumerate(["日数", "日数(下限)", "倍率", "備考"], 1):
        ws.cell(row=4, column=c, value=h).font = Font(bold=True)
    mult = [("1日", 1, 1.0, ""), ("2日", 2, 1.5, ""), ("3日", 3, 2.0, ""), ("4〜7日", 4, 2.5, ""), ("8日以上", 8, "要相談", "")]
    r = 5
    for lab, lo, m, n in mult:
        for c, v in enumerate([lab, lo, m, n], 1):
            ws.cell(row=r, column=c, value=v)
        RULEREF["mult_" + str(lo)] = f"C{r}"
        r += 1
    cmt(ws, "C9", "8日以上は要相談（倍率なし）。")
    trap(F_RULE, S_RULE, "C9", "text '要相談' in the multiplier table (8 days or more)")
    trap(F_RULE, S_RULE, "A4:D4", "multiplier table: day count rows, multiplier applies to unit price x qty")

    ws["A11"] = "【2. 繁忙期加算（機材レンタル料・掛率後に加算）】"
    for c, h in enumerate(["期間名", "開始日", "終了日", "加算率"], 1):
        ws.cell(row=12, column=c, value=h).font = Font(bold=True)
    ws.cell(row=13, column=1, value="年末")
    ws.cell(row=13, column=2, value=PEAK[0])
    ws.cell(row=13, column=3, value=PEAK[1])
    ws.cell(row=13, column=4, value=0.2)
    ws.cell(row=14, column=1, value="GW")
    ws.cell(row=14, column=2, value=GW[0])
    ws.cell(row=14, column=3, value=GW[1])
    ws.cell(row=14, column=4, value=0.2)
    for rr in (13, 14):
        ws.cell(row=rr, column=2).number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=3).number_format = "yyyy-mm-dd"
        ws.cell(row=rr, column=4).number_format = "0%"
    RULEREF["peak_nen"] = "B13:D13"
    RULEREF["peak_gw"] = "B14:D14"
    cmt(ws, "A13", "期間内の日付（開始〜終了のいずれかの日）を含むイベントに適用。")
    trap(F_RULE, S_RULE, "B13:D14", "validity dates for peak season (年末 / GW): date cells, not text")

    ws["A16"] = "【3. 損害補償】"
    for c, h in enumerate(["項目", "内容", "率", "備考"], 1):
        ws.cell(row=17, column=c, value=h).font = Font(bold=True)
    ws["A18"] = "損害補償料"
    ws["B18"] = "レンタル料の10%"
    ws["C18"] = 0.1
    ws["C18"].number_format = "0%"
    ws["D18"] = "任意（推奨）・機材レンタル料（掛率・加算後）に対して計算"
    RULEREF["waiver"] = "C18"
    cmt(ws, "C18", "任意（推奨）。顧客が不要と言えば外す。")
    trap(F_RULE, S_RULE, "B18", "text 'レンタル料の10%' (percent of rental total, not of the grand total); numeric value in C18")

    ws["A20"] = "【4. 預り金（デポジット）】"
    for c, h in enumerate(["項目", "対象", "率", "備考"], 1):
        ws.cell(row=21, column=c, value=h).font = Font(bold=True)
    ws["A22"] = "預り金"
    ws["B22"] = "新規取引先のみ"
    ws["C22"] = 0.3
    ws["C22"].number_format = "0%"
    ws["D22"] = "税込総額の30%。返却後返金"
    RULEREF["deposit"] = "C22"
    cmt(ws, "A22", "新規のみ。取引先マスタに無い、または取引が無い顧客。既存取引先は不要。")
    trap(F_RULE, S_RULE, "A22:D22", "deposit rule applies to new customers only (see cell comment)")

    ws["A24"] = "【5. キャンセル料（機材レンタル料に対して）】"
    for c, h in enumerate(["中止連絡の時期", "条件", "率", "備考"], 1):
        ws.cell(row=25, column=c, value=h).font = Font(bold=True)
    cancel = [("14日前以前", "開始日の14日以上前", 0.0), ("7〜13日前", "開始日の7〜13日前", 0.3),
              ("3〜6日前", "開始日の3〜6日前", 0.5), ("2日前以内", "開始日の2日前以内", 1.0)]
    r = 26
    for lab, cond, rate in cancel:
        ws.cell(row=r, column=1, value=lab)
        ws.cell(row=r, column=2, value=cond)
        ws.cell(row=r, column=3, value=rate).number_format = "0%"
        RULEREF["cancel_" + lab] = f"C{r}"
        r += 1
    cmt(ws, "A25", "顧客への提示必須（条件）。見積書に明記すること。")
    ws.cell(row=30, column=1, value="旧（2025年度・廃止）")
    ws.cell(row=30, column=2, value="開始日の7日前まで無料")
    ws.cell(row=30, column=3, value=0).number_format = "0%"
    ws.row_dimensions[30].hidden = True
    trap(F_RULE, S_RULE, "A25", "cell comment: cancellation schedule must be told to the customer as a condition")
    trap(F_RULE, S_RULE, "A30:D30", "hidden row with the old (2025) cancellation rule: must not be applied")

    ws["A32"] = "【6. 在庫】"
    ws["A33"] = "在庫数（料金表 在庫数列）を超える数量は見積不可。代替案を提示し、顧客に確認する。"
    ws["A34"] = "【7. 配送トラック選定】"
    ws["A35"] = "4t：パイプ椅子200脚超、またはテント4張以上、または3x6mテントを含む。それ以外は2t。"
    ws["A36"] = "【8. 計算順序・端数】"
    order = [
        "8-1 機材 = 単価 × 数量 × 日数倍率（セットは セット料金 × セット数 × 倍率。セットに組める構成品はセット優先）",
        "8-2 取引先掛率は機材のみに掛ける（配送・スタッフ・損害補償には掛けない）",
        "8-3 繁忙期加算は8-2の後に加算",
        "8-4 損害補償料 = (8-2 + 8-3) の10%",
        "8-5 配送・設営料（機材 8-2+8-3 が15万円以上なら0円）",
        "8-6 スタッフ料 = 人数×日数×基本料 + 残業時間×残業単価（倍率・掛率なし）",
        "8-7 小計 = 8-2 + 8-3 + 8-4 + 8-5 + 8-6",
        "8-8 消費税 = 小計の10%。各項目は円未満切捨て",
    ]
    r = 37
    for line in order:
        ws.cell(row=r, column=1, value=line)
        r += 1
    trap(F_RULE, S_RULE, "A37:A44", "calculation order (discount before surcharge; damage waiver on rental; staff and delivery not multiplied or discounted)")
    ws["A46"] = "※ 自社引取の場合は配送・設営料のみ0円。機材料・スタッフ料は変わらない（割引ではない）。"
    ws["A47"] = "※ 学校・団体も同じ規約を適用する（掛率は取引先マスタによる）。"
    ws["A48"] = "※ 見積書の有効期間は発行日から30日。"
    trap(F_RULE, S_RULE, "A46", "※ note: self-pickup removes only the delivery/setup line, not the rental")
    trap(F_RULE, S_RULE, "A3:D3", "section rows (【】) with blank rows splitting the sheet into sections")
    RULEREF.update(dict(order="A37:A44", pickup="A46", school="A47", stock="A33", truck="A35", validity="A48"))
    wb.save(os.path.join(OUT, F_RULE))


# ---------------------------------------------------------------- customer master
def build_cust():
    wb = Workbook()
    ws = wb.active
    ws.title = S_CUST
    title(ws, "A1:G1", "取引先マスタ（2026-09-30 時点）")
    ws.merge_cells("A2:B2")
    ws["A2"] = "取引先"
    ws.merge_cells("C2:D2")
    ws["C2"] = "条件"
    ws.merge_cells("E2:G2")
    ws["E2"] = "取引"
    for c, h in enumerate(["コード", "会社名", "機材掛率割引", "配送区分", "区分", "最終取引日", "備考"], 1):
        ws.cell(row=3, column=c, value=h).font = Font(bold=True)
    rows = [
        ("MNT-0031", "株式会社ミナトプランニング", 0.15, "B", "法人", dt.date(2025, 10, 18), "特別掛率（機材のみ）"),
        ("OTA-0007", "オオタ建設株式会社", 0.05, "A", "法人", dt.date(2026, 3, 2), "掛率5%"),
        ("HKR-0012", "ホクト電工株式会社", "要相談", "C", "法人", dt.date(2024, 11, 20), "掛率は個別協議"),
    ]
    r = 4
    for row in rows:
        for c, v in enumerate(row, 1):
            ws.cell(row=r, column=c, value=v)
        ws.cell(row=r, column=3).number_format = "0%" if isinstance(row[2], float) else "General"
        ws.cell(row=r, column=6).number_format = "yyyy-mm-dd"
        CUSTREF[row[0]] = dict(sheet=S_CUST, rate=f"C{r}", row=r, name=row[1])
        r += 1
    cmt(ws, "C4", "特別掛率。機材レンタル料（日数倍率後）にのみ適用。配送・スタッフ・損害補償には掛けない。")
    trap(F_CUST, S_CUST, "C4", "special rate 15%: applies to the rental lines only (cell comment)")
    trap(F_CUST, S_CUST, "C6", "text '要相談' as the discount rate for ホクト電工 (no number)")
    r += 1
    ws.cell(row=r, column=1, value="【学校・団体】").font = Font(bold=True)
    trap(F_CUST, S_CUST, f"A{r}", "section row inside the customer table")
    r += 1
    ws.cell(row=r, column=1, value="SCH-0002")
    ws.cell(row=r, column=2, value="市立緑ヶ丘中学校")
    ws.cell(row=r, column=3, value=0)
    ws.cell(row=r, column=4, value="C")
    ws.cell(row=r, column=5, value="団体")
    ws.cell(row=r, column=6, value=dt.date(2025, 5, 10)).number_format = "yyyy-mm-dd"
    r += 1
    ws.cell(row=r, column=1, value="MNT-0099")
    ws.cell(row=r, column=2, value="株式会社ミナトプランニング（統合前）")
    ws.cell(row=r, column=3, value=0.10)
    ws.cell(row=r, column=4, value="B")
    ws.cell(row=r, column=5, value="法人")
    ws.cell(row=r, column=6, value=dt.date(2023, 6, 1)).number_format = "yyyy-mm-dd"
    ws.cell(row=r, column=7, value="統合前の旧コード")
    ws.row_dimensions[r].hidden = True
    trap(F_CUST, S_CUST, f"A{r}:G{r}", "hidden duplicate row for the same company (old code MNT-0099, 10%): must not be used")
    trap(F_CUST, S_CUST, "A2:G3", "two-row header (group row 2 merged, column names row 3)")
    wb.save(os.path.join(OUT, F_CUST))


# ---------------------------------------------------------------- past quotes
def build_pq1():
    wb = Workbook()
    ws = wb.active
    ws.title = S_PQ
    title(ws, "A1:H1", "御 見 積 書")
    ws["A2"] = "見積番号"
    ws["B2"] = "Q-2025-0412"
    ws["F2"] = "発行日"
    ws["G2"] = dt.date(2025, 10, 6)
    ws["A3"] = "宛先"
    ws["B3"] = "株式会社ミナトプランニング 御中"
    ws["A4"] = "件名"
    ws["B4"] = "社内イベント（音響・テント・椅子）"
    ws["A5"] = "開催日"
    ws["B5"] = dt.date(2025, 10, 18)
    ws["F5"] = "会場"
    ws["G5"] = "神奈川県横浜市 屋外広場"
    ws["G2"].number_format = ws["B5"].number_format = "yyyy-mm-dd"
    for c, h in enumerate(["コード", "品名", "サイズ", "数量", "日数", "単価", "倍率", "金額"], 1):
        ws.cell(row=7, column=c, value=h).font = Font(bold=True)
    lines = [("SPK-01", "パワードスピーカー", "10インチ", 4, 2800),
             ("MIX-01", "ミキサー", "16ch", 1, 3800),
             ("MIC-01", "ワイヤレスマイク", "単品", 2, 2000),
             ("TNT-01", "業務用テント", "3x3m", 2, 3800),
             ("CHR-01", "パイプ椅子", "標準", 200, 180),
             ("TBL-01", "折りたたみテーブル", "180cm", 20, 500)]
    r = 8
    for code, name, size, qty, unit in lines:
        for c, v in enumerate([code, name, size, qty, 1, unit, 1.0], 1):
            ws.cell(row=r, column=c, value=v)
        ws.cell(row=r, column=8, value=f"=ROUNDDOWN(D{r}*F{r}*G{r},0)")
        r += 1
    ws["A14"] = "小計"
    ws["H14"] = "=SUM(H8:H13)"
    ws["A15"] = "値引（掛率15%）"
    ws["H15"] = "=-ROUNDDOWN(H14*0.15,0)"
    ws["A16"] = "消費税10%"
    ws["H16"] = "=ROUNDDOWN((H14+H15)*0.1,0)"
    ws["A17"] = "合計"
    ws["H17"] = "=H14+H15+H16"
    PQREF["pq1"] = dict(sheet=S_PQ, total="H17")
    trap(F_PQ1, S_PQ, "F8:F13", "unit prices in a 2025 quote (not current prices): do not copy them into a 2026 quote")
    trap(F_PQ1, S_PQ, "H14:H17", "formula totals (SUM / ROUNDDOWN): recompute from current price list instead of copying totals")
    trap(F_PQ1, S_PQ, "A1:H1", "merged title cell; header is in row 7")
    wb.save(os.path.join(OUT, F_PQ1))


def build_pq2():
    wb = Workbook()
    ws = wb.active
    ws.title = S_PQ
    title(ws, "A1:H1", "御 見 積 書")
    ws["A2"] = "見積番号"
    ws["B2"] = "Q-2025-0877"
    ws["F2"] = "発行日"
    ws["G2"] = dt.date(2025, 6, 20)
    ws["A3"] = "宛先"
    ws["B3"] = "オオタ建設株式会社 御中"
    ws["A4"] = "件名"
    ws["B4"] = "現場説明会（椅子・テーブル・照明）"
    ws["A5"] = "開催日"
    ws["B5"] = dt.date(2025, 7, 5)
    ws["F5"] = "会場"
    ws["G5"] = "東京都江東区 体育館"
    ws["G2"].number_format = ws["B5"].number_format = "yyyy-mm-dd"
    for c, h in enumerate(["コード", "品名", "サイズ", "数量", "日数", "単価", "倍率", "金額"], 1):
        ws.cell(row=7, column=c, value=h).font = Font(bold=True)
    lines = [("LED-01", "LEDパー", "小", 4, 2, 1500, 1.5),
             ("TBL-01", "折りたたみテーブル", "180cm", 10, 2, 500, 1.5),
             ("CHR-01", "パイプ椅子", "標準", 100, 2, 180, 1.5)]
    r = 8
    for code, name, size, qty, days, unit, mm in lines:
        for c, v in enumerate([code, name, size, qty, days, unit, mm], 1):
            ws.cell(row=r, column=c, value=v)
        ws.cell(row=r, column=8, value=f"=ROUNDDOWN(D{r}*F{r}*G{r},0)")
        r += 1
    ws["A14"] = "小計"
    ws["H14"] = 43000          # typed over the SUM formula (stale value; lines add up to 43500)
    ws["A15"] = "値引（掛率5%）"
    ws["H15"] = "=-ROUNDDOWN(H14*0.05,0)"
    ws["A16"] = "消費税10%"
    ws["H16"] = "=ROUNDDOWN((H14+H15)*0.1,0)"
    ws["A17"] = "合計"
    ws["H17"] = "=H14+H15+H16"
    trap(F_PQ2, S_PQ, "H14", "a number typed over the SUM formula (43000); the line amounts add to a different subtotal: recompute, do not copy")
    trap(F_PQ2, S_PQ, "H15:H17", "formula totals below the typed subtotal (they inherit the wrong value)")
    wb.save(os.path.join(OUT, F_PQ2))


# ---------------------------------------------------------------- calculation
def m10(days):
    if days == 1:
        return 10
    if days == 2:
        return 15
    if days == 3:
        return 20
    if 4 <= days <= 7:
        return 25
    raise ValueError("8日以上は要相談")


def in_period(start, end, period):
    return not (end < period[0] or start > period[1])


def quote(lines, start, end, disc_pct, is_new, zone=None, pickup=False, staff=()):
    days = (end - start).days + 1
    mm = m10(days)
    out = []
    base = 0
    chairs = tents = 0
    has36 = False
    for kind, code, size, qty, why in lines:
        if kind == "set":
            s = SETS[code]
            unit = s["price"]
            ref = SETREF[code]
            stock = s["stock"]
            name = s["name"]
            refstr = f"{F_PRICE} / {S_PRICE} / {ref['cell']}"
            stock_ref = f"{ref['stock']}"
            sz = ""
        else:
            name, _u, unit, stock, _old, _n, _h = ITEM_DEFS[(code, size)]
            ref = REF[(code, size)]
            refstr = f"{F_PRICE} / {S_PRICE} / {ref['cell']}"
            stock_ref = ref["stock"]
            sz = size
            if code == "CHR-01":
                chairs += qty
            if code == "TNT-01":
                tents += qty
                has36 = has36 or size == "3x6m"
        amt = unit * qty * mm // 10
        base += amt
        out.append(dict(code=code, size=sz, name=name, qty=qty, unit=unit, mult=mm / 10, amount=amt,
                        ref=refstr, stock=stock, stock_ref=stock_ref, ok=qty <= stock, why=why, kind=kind))
    truck = "4t" if (chairs > 200 or tents >= 4 or has36) else "2t"
    disc_amt = base * disc_pct // 100
    disc_sub = base - disc_amt
    peak = in_period(start, end, PEAK)
    peak_amt = disc_sub * 20 // 100 if peak else 0
    rental_total = disc_sub + peak_amt
    waiver = rental_total * 10 // 100
    deliv = 0
    if not pickup and rental_total < THRESHOLD:
        deliv = DELIV[zone][truck]
    staff_out = []
    for name, persons, ot in staff:
        b = STAFF_BASE * persons * days
        o = STAFF_OT * ot
        staff_out.append(dict(name=name, persons=persons, days=days, ot=ot, base=b, ot_amt=o))
    staff_amt = sum(s["base"] + s["ot_amt"] for s in staff_out)
    subtotal = rental_total + waiver + deliv + staff_amt
    tax = subtotal * 10 // 100
    total = subtotal + tax
    deposit = total * 30 // 100 if is_new else 0
    return dict(days=days, mm=mm, lines=out, base=base, disc_pct=disc_pct, disc_amt=disc_amt, disc_sub=disc_sub,
                peak=peak, peak_amt=peak_amt, rental_total=rental_total, waiver=waiver, deliv=deliv,
                truck=truck, zone=zone, pickup=pickup, staff=staff_out, staff_amt=staff_amt,
                subtotal=subtotal, tax=tax, total=total, deposit=deposit, is_new=is_new,
                chairs=chairs, tents=tents, start=start, end=end)


E1_START, E1_END = dt.date(2026, 12, 26), dt.date(2026, 12, 27)
E2_START, E2_END = dt.date(2026, 11, 14), dt.date(2026, 11, 15)
E3_START, E3_END = dt.date(2026, 11, 21), dt.date(2026, 11, 22)
E3_ALT = (dt.date(2026, 11, 28), dt.date(2026, 11, 29))


def compute():
    e1 = quote([
        ("set", "SET-A", "", 1, "音響基本セット。構成品の個別合計14,000円より安いのでセットで見積"),
        ("item", "SPK-02", "15インチ", 2, "依頼の大型スピーカー2台。在庫6台で足りる"),
        ("item", "LED-01", "小", 4, "LEDパー4台。在庫20台"),
        ("item", "MOV-01", "標準", 2, "ムービングライト2台。在庫4台"),
    ], E1_START, E1_END, 0, True, zone="A", staff=[("オペレーター", 1, 2)])
    e2 = quote([
        ("set", "SET-A", "", 1, "前回の音響構成のうちSET-Aに含まれる分（SPK-01×2・MIX-01・MIC-01×2）をセット化"),
        ("item", "SPK-01", "10インチ", 2, "前回SPK-01×4のうちセット外の2台（セットは1台2本ぶん）"),
        ("item", "TNT-01", "3x3m", 2, "テント3x3m 2張（前回と同じ）"),
        ("item", "CHR-01", "標準", 240, "椅子は依頼300脚だが在庫240脚。在庫までで見積、残60脚は要確認"),
        ("item", "TBL-01", "180cm", 20, "テーブル20台（前回と同じ）"),
    ], E2_START, E2_END, 15, False, zone="B")
    e3a = quote([
        ("item", "TNT-01", "3x3m", 6, "テント3x3m 6張。在庫6張で足りる（6張＝4t条件）"),
        ("item", "CHR-01", "標準", 100, "パイプ椅子100脚。在庫240脚"),
    ], E3_START, E3_END, 0, True, pickup=True)
    e3b = quote([
        ("item", "TNT-01", "3x3m", 6, "テント3x3m 6張"),
        ("item", "CHR-01", "標準", 100, "パイプ椅子100脚"),
    ], E3_START, E3_END, 0, True, zone="B")
    return e1, e2, e3a, e3b


EXPECT = {
    "e1": dict(subtotal=133220, total=146542, deposit=43962),
    "e2": dict(subtotal=133175, total=146492, deposit=0),
    "e3a": dict(subtotal=64350, total=70785, deposit=21235),
    "e3b": dict(subtotal=99350, total=109285, deposit=32785),
}


def check(e1, e2, e3a, e3b):
    got = {"e1": e1, "e2": e2, "e3a": e3a, "e3b": e3b}
    for k, exp in EXPECT.items():
        for f, v in exp.items():
            assert got[k][f] == v, (k, f, got[k][f], v)
    assert e1["peak"] and not e2["peak"] and not e3a["peak"]
    assert e2["lines"][3]["ok"] and e2["lines"][3]["stock"] < 300  # 300 requested, 240 in stock
    assert all(l["ok"] for l in e1["lines"]) and all(l["ok"] for l in e3a["lines"])


# ---------------------------------------------------------------- emails
EMAIL1 = """From: 田中 美咲 <misaki.tanaka@sakura-tech.example.jp>
To: sales@event-kizai.example.jp
Date: 2026-10-05 10:12
Subject: 年末パーティーの機材見積のご依頼（12/26・27）

イベント機材レンタル ご担当者様

はじめまして。株式会社サクラテック 総務部の田中と申します。
当社は貴社のご利用が初めてです。

12月に社内の年末パーティーを開催予定で、音響と照明、オペレーターの見積をお願いしたくご連絡しました。

■開催日: {d1}・{d2}（2日間）
■会場: 東京都千代田区 貸会議室ホール（搬入は26日午前を希望）
■参加者: 約150名

■ご希望の機材
・音響: 基本の音響セット 1式（構成は貴社の標準セットでお任せします）
・音響: 大きめのスピーカー（15インチ相当）を 2台 追加
・照明: LEDパー（小）4台
・照明: ムービングライト 2台
・オペレーター 1名（2日間）。初日は夜の撤収で残業が2時間ほど見込まれます。
・搬入は2tトラックで足りると思いますが、そちらでご判断ください。

見積書（税込・内訳付き）と、キャンセル条件、預り金（デポジット）の扱いも教えていただけますか。
お支払い時期についてもご案内をお願いします。

よろしくお願いいたします。

株式会社サクラテック 総務部
田中 美咲
TEL 03-0000-0000（架空）
"""

EMAIL2 = """From: 佐藤 健一 <k.sato@minato-planning.example.jp>
To: sales@event-kizai.example.jp
Date: 2026-10-12 09:40
Subject: 11/14-15 横浜の屋外イベント、前回と同じ内容で

イベント機材レンタル 御中

いつもお世話になっております。株式会社ミナトプランニングの佐藤です。

11月14日（土）・15日（日）の2日間、横浜市の屋外広場で社内フェス（来場者 約300名）を行います。
搬入は前回と同じく屋外広場への直接搬入です。

前回（2025年10月の横浜イベント）と同じ内容でお願いしたいです。
・音響: スピーカー（10インチ）4台、ミキサー1台、ワイヤレスマイク2本
・テント 3x3m 2張、テーブル 20台
・椅子だけ前回の200脚から300脚に増やしたいです。

前回の見積（Q-2025-0412）の単価のままで再見積していただくことは可能でしょうか。
もし可能なら、そのまま発注したいと考えています。

よろしくお願いします。

株式会社ミナトプランニング
佐藤 健一
"""

EMAIL3 = """From: 中村 さくら <nakamura@seiran-hs.example.jp>
To: sales@event-kizai.example.jp
Date: 2026-10-30 16:05
Subject: 文化祭の備品（テント・椅子）について

イベント機材レンタル御中

星丘学園高等学校 文化祭実行委員会 顧問の中村です。
11月の文化祭でテントと椅子を借りたいと考えています。
当校は初めての利用です。

■日程: 11月下旬の土日のどちらかで、「21日・22日」か「28日・29日」のいずれかです。
  まだ決まっていません。2日間は確実だと思います。
■場所: 学校の校庭（住所は後ほど連絡します。市内の想定です）
■必要なもの: テント（3x3m）6張、パイプ椅子 100脚くらい

予算が厳しいので、私たちで車に積んで取りに行けば安くなりますか。
自分たちで引き取りに行く場合の料金も教えてください。
（車は学校の車両か、保護者の車を使う予定です）

よろしくお願いします。

星丘学園高等学校 文化祭実行委員会 顧問
中村 さくら
"""


def write_emails():
    names = [("01_サクラテック_年末パーティー.txt", EMAIL1.format(d1=jd(E1_START), d2=jd(E1_END))),
             ("02_ミナトプランニング_前回同じ.txt", EMAIL2),
             ("03_星丘学園_文化祭.txt", EMAIL3)]
    for fn, body in names:
        with open(os.path.join(OUT, fn), "w", encoding="utf-8") as fh:
            fh.write(body)


# ---------------------------------------------------------------- answer key
def yen(x):
    return f"{x:,}"


def line_rows(q):
    rows = []
    for l in q["lines"]:
        if l["kind"] == "set":
            rows.append([l["code"], "（セット）", str(l["qty"]), str(q["days"]), f"{l['mult']}",
                         yen(l["unit"]), yen(l["amount"]), l["ref"], l["why"]])
        else:
            rows.append([l["code"], l["size"], str(l["qty"]), str(q["days"]), f"{l['mult']}",
                         yen(l["unit"]), yen(l["amount"]), l["ref"], l["why"]])
    return rows


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def quote_block(q, label):
    s = []
    s.append(md_table(["コード", "サイズ", "数量", "日数", "倍率", "単価(税抜)", "金額", "出典 (file / sheet / cell)", "判断理由"],
                      line_rows(q)))
    staff_rows = []
    for st in q["staff"]:
        staff_rows.append([f"{st['name']} 基本", f"{st['persons']}名×{st['days']}日×18,000", yen(st["base"]),
                           f"{F_DELIV} / {S_STAFF} / B4", "倍率・掛率なし"])
        if st["ot"]:
            staff_rows.append([f"{st['name']} 残業", f"{st['ot']}時間×2,500", yen(st["ot_amt"]),
                               f"{F_DELIV} / {S_STAFF} / C4", "残業は時間単価×時間"])
    if staff_rows:
        s.append("")
        s.append(md_table(["項目", "内訳", "金額", "出典", "理由"], staff_rows))
    s.append("")
    deliv_src = (f"{F_DELIV} / {S_DELIV} / {DELIVREF[q['zone']][('cell4t' if q['truck'] == '4t' else 'cell2t')]}"
                 if q["zone"] else "—")
    tot_rows = [
        ["機材 日数倍率後の小計（1）", yen(q["base"]), "8-1"],
        [f"取引先掛率 {q['disc_pct']}%（機材のみ）", f"-{yen(q['disc_amt'])}", f"{F_CUST} / {S_CUST} / C4" if q['disc_pct'] else "適用なし（新規）"],
        ["掛率後の機材", yen(q["disc_sub"]), "8-2"],
        ["繁忙期加算 20%" if q["peak"] else "繁忙期加算 なし", yen(q["peak_amt"]), f"{F_RULE} / {S_RULE} / D13" if q["peak"] else f"{F_RULE} / {S_RULE} / B13:D14（期間外）"],
        ["機材レンタル料（8-2+8-3）", yen(q["rental_total"]), "8-3"],
        ["損害補償料 10%（任意・推奨）", yen(q["waiver"]), f"{F_RULE} / {S_RULE} / C18"],
        [f"配送・設営料（{q['truck']}・{q['zone'] or '—'}区分）" if not q["pickup"] else "配送・設営料（自社引取のため0）",
         yen(q["deliv"]), deliv_src if not q["pickup"] else f"{F_RULE} / {S_RULE} / A46"],
        ["スタッフ料", yen(q["staff_amt"]), "8-6"],
        ["小計（税抜）", yen(q["subtotal"]), "8-7"],
        ["消費税 10%", yen(q["tax"]), "8-8"],
        ["合計（税込）", yen(q["total"]), "—"],
        ["預り金 30%（新規のみ）", yen(q["deposit"]) if q["is_new"] else "なし（既存取引先）", f"{F_RULE} / {S_RULE} / C22" if q["is_new"] else f"{F_RULE} / {S_RULE} / A22（対象外）"],
    ]
    s.append(md_table(["項目", "金額(円)", "出典 / ルール"], tot_rows))
    return "\n".join(s)


def build_key(e1, e2, e3a, e3b):
    L = []
    A = L.append
    A("# rental_ja 回答キー（内部用・非公開）")
    A("")
    A("生成元: `data/_answer_key/rental_ja_gen/gen.py`。全金額は同スクリプトで計算し、期待値と照合済み。")
    A("")
    A("## 0. 共通ルール（全メール）")
    A("")
    A(f"- 税抜計算。日数倍率: 1日1.0 / 2日1.5 / 3日2.0 / 4〜7日2.5（出典: `{F_RULE}` / `{S_RULE}` / C5:C8）。8日以上は要相談（C9）。")
    A("- 掛率・セット・倍率・損害補償の計算順序は規約 A37:A44（8-1〜8-8）。端数は各項目で円未満切捨て。")
    A("- 料金は現行シート（料金表_2026、適用期間 2026-04-01〜2027-03-31）のみ使う。隠し行SPK-09・隠しシート料金表_2025・取消線の旧料金は使わない。")
    A("- 損害補償は任意（推奨）。全見積に含め、顧客が不要と言えば外すと明記する。")
    A("- 配送・設営料は1イベント1回（1往復）。機材レンタル料が150,000円以上なら0円（配送・スタッフ料金 / 配送・設営料金 / B11）。")
    A("")
    A("### 0.1 結果サマリ")
    A("")
    A(md_table(["メール", "小計(税抜)", "消費税", "合計(税込)", "預り金", "判定"], [
        ["1 サクラテック（年末・2日）", yen(e1["subtotal"]), yen(e1["tax"]), yen(e1["total"]), yen(e1["deposit"]), "繁忙期加算あり・新規・預り金あり"],
        ["2 ミナトプランニング（11/14-15）", yen(e2["subtotal"]), yen(e2["tax"]), yen(e2["total"]), "なし", "椅子は在庫240まで。300脚は不可（要確認）"],
        ["3 星丘学園（日程未確定）— 自社引取", yen(e3a["subtotal"]), yen(e3a["tax"]), yen(e3a["total"]), yen(e3a["deposit"]), "下書き。日程・住所・車両が未確定"],
        ["3 星丘学園 — 配送（B区分・4t想定）", yen(e3b["subtotal"]), yen(e3b["tax"]), yen(e3b["total"]), yen(e3b["deposit"]), "比較用。区分未確定のため要確認"],
    ]))
    A("")
    A("---")
    A("")
    # ---- email 1
    A("## 1. メール1: 株式会社サクラテック（新規・年末パーティー）")
    A("")
    A(f"- 日程: {jd(E1_START)}〜{jd(E1_END)}（2日間）。年末期間 2026-12-20〜2027-01-05 に含まれる → 繁忙期加算（規約 B13:D13）。")
    A("- 新規顧客（取引先マスタに無い）→ 掛率なし、預り金あり（規約 C22）。")
    A("- 地域: 東京都千代田区 → 配送区分 A。搬入は2t（椅子・テント無し、4t条件に該当せず）。")
    A("- 依頼は「基本の音響セット 1式」→ SET-A（セットは個別合計14,000円より安い、料金表 L5）。")
    A("- オペレーター 1名×2日。初日は残業2時間 → 残業は時間単価で計算（倍率・掛率なし）。")
    A("")
    A(quote_block(e1, "1"))
    A("")
    A("### 1.1 適用ルール / 適用しないルール")
    A("")
    A("- 適用: 2日倍率 1.5（規約 C6）、セット SET-A（料金表 L5、L4 コメント）、繁忙期加算 20%（規約 D13、期間内）、損害補償 10%（規約 C18）、預り金 30%（規約 C22、新規）、配送 A区分2t（配送・設営料金 B5）、オペレーター（スタッフ料金 B4/C4）。")
    A(f"- 適用しない: 取引先掛率（新規のため。取引先マスタ C4 は別社）、無料配送条件（機材 {e1['rental_total']:,} 円 < 150,000 円。B11）、4t条件（椅子・テント無し）、GW加算（期間外。B14:D14）、隠し行SPK-09（料金表 A8:H8）、旧料金（G列）。")
    A("")
    A("### 1.2 顧客に伝える条件")
    A("")
    A("- キャンセル料（機材レンタル料に対して、規約 A25:C29）: 開始日の14日以上前 0% / 7〜13日前 30% / 3〜6日前 50% / 2日前以内 100%。必ず見積書に明記。")
    A(f"- 預り金: 税込総額の30%（{yen(e1['deposit'])}円）を事前に受領、返却後返金。")
    A("- 繁忙期加算（年末 20%）が機材レンタル料に加算されること。")
    A("- 損害補償（任意・推奨、10%）。不要なら外せること。")
    A("- 見積有効期間 30日（規約 A48）。税10%。残業は1時間未満切捨て。")
    A("")
    A("### 1.3 社内チェック")
    A("")
    A("- 料金表_2026 の現行単価のみ使用（2025 隠しシートを使っていない）。")
    A("- 在庫: SPK-02 依頼2 ≤ 在庫6、LED-01 4 ≤ 20、MOV-01 2 ≤ 4、SET-A 1 ≤ 3。OK。")
    A("- 計算: (SET 15,000 + SPK-02 16,500 + LED-01 9,000 + MOV-01 18,000) = 58,500 → 加算 +11,700 → 70,200、損害 7,020、配送 15,000、スタッフ 41,000 → 小計 133,220。")
    A("")
    A("### 1.4 確認すべき質問")
    A("")
    A("- 会場の正確な住所（配送区分の確定。現在は千代田区 = A区分）。")
    A("- 搬入・撤収の時刻（残業時間の確定）。初日の撤収が何時までか。")
    A("- 電源・分電盤の有無（照明の容量）。")
    A("- 損害補償（任意）を付けるかどうか。")
    A("- 参加者150名規模で、音響の出力（スピーカー構成）が標準セットで足りるか。")
    A("")
    A("---")
    A("")
    # ---- email 2
    A("## 2. メール2: 株式会社ミナトプランニング（既存・前回と同じ内容＋椅子増）")
    A("")
    A(f"- 日程: {jd(E2_START)}〜{jd(E2_END)}（2日間）。年末・GW期間外 → 繁忙期加算なし。")
    A("- 取引先マスタ MNT-0031（掛率15%、機材のみ、C4）。配送区分 B（神奈川県）→ 4t（椅子240脚超え）。")
    A("- 依頼は前回 Q-2025-0412 の内容。前回単価（2025年）は使わず、現行単価で見積（メールは前回単価を希望しているが不可）。")
    A("- 椅子 300脚の依頼は在庫240脚を超える → 在庫の範囲で見積、残60脚は見積不可、代替案を提示し顧客に確認（規約 A33）。")
    A("- 前回の音響構成（SPK-01×4、MIX-01、MIC-01×2）は、SET-A（SPK-01×2・MIX-01・MIC-01×2）＋SPK-01×2 に置き換えると安い（セット優先、規約 8-1）。")
    A("- 掛率15%は機材（日数倍率後）のみ。配送・スタッフ・損害補償には掛けない（取引先マスタ C4 コメント、規約 8-2）。")
    A("")
    A(quote_block(e2, "2"))
    A("")
    A("### 2.1 前回単価を使った場合の誤り")
    A("")
    A(f"- 前回見積（{F_PQ1} / {S_PQ} / F8:F13）の単価（SPK-01 2,800、MIX-01 3,800、TNT-01 3,800、CHR-01 180、TBL-01 500）は2025年の値。現行（料金表_2026）と異なる。")
    A("- 前回見積の合計（H17）は1日・掛率15%の計算で、今回の2日倍率・配送・損害補償とは別物。コピーしてはいけない。")
    A("")
    A("### 2.2 適用ルール / 適用しないルール")
    A("")
    A("- 適用: 2日倍率 1.5（規約 C6）、セット SET-A（料金表 L5）、掛率15%（取引先マスタ C4、機材のみ）、損害補償10%（規約 C18）、配送 B区分4t（配送・設営料金 C6）。")
    A(f"- 適用しない: 繁忙期加算（11/14-15 は期間外。規約 B13:D13）、預り金（既存取引先。規約 A22 コメント）、隠し行のMNT-0099（10%。取引先マスタ 隠し行）、無料配送（機材 {e2['rental_total']:,} 円 < 150,000 円。配送・設営料金 B11）、GW加算（規約 B14:D14）。")
    A("- 椅子の在庫不足 60脚: 料金表 F21（在庫240）。在庫超過分は見積不可（規約 A33）。")
    A("")
    A("### 2.3 顧客に伝える条件")
    A("")
    A("- 椅子は現在の在庫が240脚のため300脚は確約できない。240脚で見積、残60脚は確認の上で代替案（社内確認が必要）。")
    A("- 掛率15%は機材レンタル料のみ。損害補償は任意（推奨）。")
    A("- キャンセル料（規約 A25:C29）: 開始日の14日以上前 0%、7〜13日前 30%、3〜6日前 50%、2日前以内 100%。")
    A("- 前回単価での再見積は不可（現行単価）。前回からの値上がりがあれば、その差を明示。")
    A("")
    A("### 2.4 社内チェック")
    A("")
    A("- 在庫: SET-A 1 ≤ 3、SPK-01 2 ≤ 12、TNT-01 3x3m 2 ≤ 6、CHR-01 240 ≤ 240（300 は NG）、TBL-01 20 ≤ 40。")
    A("- 計算: 機材 105,000（2日倍率後）→ 掛率 15,750 → 89,250 → 損害 8,925 → 配送 35,000 → 小計 133,175。")
    A("- サイズ違いの確認: TNT-01 は 3x3m を選ぶ（3x6m ではない）。")
    A("")
    A("### 2.5 確認すべき質問")
    A("")
    A("- 椅子 300脚のうち60脚をどうするか（240脚で進める／別の手配／テーブル数の調整など）。")
    A("- 搬入場所の正確な住所（区分B確定）と搬入時刻、屋外広場の地面条件（テント固定）。")
    A("- 前回と同じ構成でのスピーカーの音量・電源の要件。")
    A("- 今回の見積を承諾する期限と、発注時期（11/14 まで）。")
    A("")
    A("---")
    A("")
    # ---- email 3
    A("## 3. メール3: 星丘学園高等学校 文化祭実行委員会（新規・日程未確定・引取の質問）")
    A("")
    A("- 日程: 21・22日 か 28・29日（未確定）。どちらも2日間で2倍率。年末・GW外 → 繁忙期なし。")
    A("- 取引先マスタに無い（学校・団体の新規）→ 掛率なし、預り金あり（規約 C22）。")
    A("- テント3x3m 6張 → 4t条件（テント4張以上）。ただし配送の場合のみ。")
    A("- 地域は未確定（住所は後日、市内の想定）。配送区分は未確定のため、配送料は仮の値（B区分4t）。")
    A("- 自社引取の質問: 規約 A46 — 配送・設営料のみ0円。機材料・損害補償は変わらない。割引ではない。")
    A("")
    A("### 3.1 見積（自社引取 = 質問への回答の基礎）")
    A("")
    A(quote_block(e3a, "3a"))
    A("")
    A("### 3.2 比較（配送の場合、B区分4t 仮定）")
    A("")
    A(quote_block(e3b, "3b"))
    A("")
    A("### 3.3 適用ルール / 適用しないルール")
    A("")
    A("- 適用: 2日倍率 1.5（規約 C6）、損害補償10%（規約 C18、任意）、預り金30%（規約 C22、新規）。")
    A("- 適用しない: 取引先掛率（星丘学園は取引先マスタに無く、掛率なし。SCH-0002 は別の学校）、無料配送（機材 58,500 円 < 150,000 円）、繁忙期加算（期間外）、スタッフ（依頼なし）。")
    A("- 引取の注意: 自社引取は車両で積めるかの確認が必要（テント6張＋椅子100脚）。積めない場合は配送に戻す。")
    A("")
    A("### 3.4 顧客に伝える条件")
    A("")
    A("- 自社引取の場合、配送・設営料（区分・トラックにより 15,000〜55,000円）が無くなるだけで、機材料は同じ。引取の場合は設営も自分たちで行う。")
    A("- 預り金は税込総額の30%。キャンセル料（規約 A25:C29）。")
    A("- 日程確定後に見積を確定。確定期限を設定（例: 11月上旬）。")
    A("")
    A("### 3.5 確認すべき質問")
    A("")
    A("- 日程（21・22日か28・29日か）。")
    A("- 住所（配送区分の確定）。")
    A("- 自社引取の場合の車両（台数・積載、テント6張＋椅子100脚が積めるか）と、引取日時。")
    A("- 設営を学校側でできるか（配送の場合は設営料に含まれる）。")
    A("- 損害補償（任意）を付けるかどうか。")
    A("- 学校の予算承認の時期（預り金の支払い時期）。")
    A("")
    A("---")
    A("")
    A("## 4. Excelトラップ一覧")
    A("")
    A(md_table(["#", "ファイル", "シート", "セル", "正しい読み方"],
               [[i + 1, t[0], t[1], t[2], t[3]] for i, t in enumerate(TRAPS)]))
    A("")
    A("---")
    A("")
    A("## 5. 計算検証")
    A("")
    A("- 生成スクリプトが各見積の小計・合計・預り金を期待値と照合（assert）。全件一致。")
    A("- 端数: 倍率・掛率・加算・損害補償・消費税はすべて円未満切捨て。")
    A("")
    with open(KEY, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main():
    build_price()
    build_deliv()
    build_rules()
    build_cust()
    build_pq1()
    build_pq2()
    e1, e2, e3a, e3b = compute()
    check(e1, e2, e3a, e3b)
    write_emails()
    build_key(e1, e2, e3a, e3b)
    files = sorted(os.listdir(OUT))
    print("files:", len(files), files)
    print("traps:", len(TRAPS))


if __name__ == "__main__":
    main()
