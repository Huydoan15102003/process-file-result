# -*- coding: utf-8 -*-
"""Generator for the blind test dataset `wholesale_ja`.

Fictional Japanese food wholesaler: 株式会社ミナトフーズ.
Writes the source files to data/raw/wholesale_ja/ and the hidden answer key
to data/_answer_key/wholesale_ja.md. All answer numbers are computed here.

Run:
  "/home/valtec/Ai agent build/.venv/bin/python" \
      "/home/valtec/Ai agent build/data/_answer_key/wholesale_ja_gen/gen.py"
"""
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font

ROOT = "/home/valtec/Ai agent build"
OUT = os.path.join(ROOT, "data", "raw", "wholesale_ja")
AK = os.path.join(ROOT, "data", "_answer_key", "wholesale_ja.md")

F01 = "01_price_list_latest_v3_2026-04.xlsx"
F02 = "02_price_list_v2_2025-04.xlsx"
F03 = "03_customer_master_and_contract_prices.xlsx"
F04 = "04_terms_and_delivery_rules.xlsx"
F05 = "05_quote_C-1002_2026-03-20.xlsx"
F06 = "06_quote_C-1003_2026-08-05.xlsx"
E1 = "email_01_new_customer_2026-10-05.txt"
E2 = "email_02_existing_C-1002_2026-10-18.txt"
E3 = "email_03_ambiguous_C-1003_2026-10-30.txt"

MIN_ORDER = 30000
ZONES = {
    "Z1": ("東京都区部", 1000),
    "Z2": ("多摩・埼玉南部・神奈川・千葉西部", 1500),
    "Z3": ("その他地域", 2000),
}
BANDS = [(0, 49999, 0), (50000, 99999, 2)]  # top band (100000+) is 4% stored as TEXT
TOP_BAND_TEXT = "4%"

# ---------------------------------------------------------------- products
def P(code, name, spec, pack, tax, c, p=None, o=None, op="same", note="", hidden=False):
    """c = current case prices (A,B,C) or text; p = current piece price; o/op = 2025 values."""
    if o is None:
        o = c
    if op == "same":
        op = p
    return dict(code=code, name=name, spec=spec, pack=pack, tax=tax, c=c, p=p,
                o=o, op=op, note=note, hidden=hidden)


MAIN = [
    P("FD-1001", "精白米 国産うるち", "5kg袋", 4, 8, (6800, 7000, 7300), 1800, (6500, 6700, 7000), 1750),
    P("FD-1002", "ごま油 業務用", "1,650g", 6, 8, (4200, 4400, 4600), 780, (4000, 4200, 4400), 750),
    P("FD-1010", "醤油 濃口", "1.8L", 6, 8, (2640, 2780, 2900), None, (2500, 2650, 2780), None),
    P("FD-1020", "食用油 白絞油", "1kg×6本", 6, 8, (4000, 4200, 4400), 740, (3800, 4000, 4200), 700),
    P("FD-1020", "食用油 白絞油", "16.5kg缶", 1, 8, (6900, 7100, 7300), None, (6600, 6800, 7000), None),
    P("FD-2010", "こしあん 業務用", "1kg", 10, 8, (3200, 3350, 3500)),
    P("FD-2210", "そば乾麺", "1kg", 10, 8, (2900, 3000, 3150), note="終売", hidden=True),
    P("FD-3300", "かつお出汁 顆粒", "500g", 10, 8, (5100, 5350, 5500), note="ケース単位のみ"),
    P("NF-5001", "業務用容器 角丸", "500ml 50枚入", 10, 10, (1450, 1520, 1600), 170, (1400, 1480, 1550), 165),
    P("NF-5010", "業務用食器用洗剤", "5L", 2, 10, (2400, 2500, 2600)),
    P("NF-5020", "使い捨て手袋", "M 100枚", 10, 10, (1200, 1250, 1320), 130),
]
FROZEN = [
    P("FR-1100", "冷凍むきえび", "1kg", 10, 8, (5800, 6000, 6200), None, (5600, 5800, 6000)),
    P("FR-1150", "冷凍ほうれん草 カット", "1kg", 10, 8, (1850, 1920, 2000), 230,
      note="終売（2026/10/31で販売終了）"),
    P("FR-1200", "冷凍 本まぐろ 赤身", "500g", 4, 8, "時価", None, "時価"),
    P("FR-1300", "冷凍 フォアグラ", "250g", 10, 8, "要見積", None, "要見積"),
]
ITEMS = MAIN + FROZEN
ITEM_BY = {(it["code"], it["spec"]): it for it in ITEMS}

SEASON = [
    dict(code="SE-0901", name="栗あん 業務用", spec="1kg", pack=10, tax=8, price=3100,
         start="2026/9/1", end="2026/10/15"),
    dict(code="SE-0801", name="冷やし中華 タレ", spec="1.5L", pack=6, tax=8, price=1980,
         start="2026/7/1", end="2026/8/31"),
]
SEASON_BY = {s["code"]: s for s in SEASON}

MASTER = [
    # code, name, rank, zone, closing, owner, note, hidden
    ("C-1001", "レストラン 花月", "A", "Z1", "月末", "佐藤", "", False),
    ("C-1002", "ホテル青葉 レストラン", "B", "Z2", "月末", "鈴木", "", False),
    ("C-1003", "居酒屋 とんぼ", "C", "Z1", "15日", "田中", "", False),
    ("C-1004", "給食センター南", "C", "Z3", "月末", "鈴木", "", False),
    ("C-1009", "旧 ○○食堂", "C", "Z1", "月末", "佐藤", "取引停止", True),
]
CONTRACTS = [
    # customer, code, spec, price, from, to
    ("C-1002", "FD-1001", "5kg袋", 6200, "2025/4/1", "2026/3/31"),
    ("C-1002", "FD-1001", "5kg袋", 6500, "2026/4/1", "2027/3/31"),
    ("C-1001", "FR-1100", "1kg", 5900, "2026/4/1", "2027/3/31"),
]

# registries filled while building workbooks
ROW = {}        # (code, spec) -> row in 01 価格表
SIDE = {}       # seasonal code -> row in 01 価格表 (cols N..T)
BLANK_ROW = SECTION_ROW = NOTE_ROW = 0
MR = {}         # customer code -> row in 03 得意先マスタ
CROW = {}       # (customer, price) -> row in 03 個別契約単価
RR = {}         # rule key -> row in 04 取引条件
BAND_ROW = []   # rows in 04 数量割引 table
BAND_HDR = 0
ZROW = {}       # zone -> row in 04 配送条件
MIN_ROW = 0
HIDDEN_RULE_ROW = 0


def band_pct(merch):
    if merch >= 100000:
        return 4
    for lo, hi, pct in BANDS:
        if lo <= merch <= hi:
            return pct
    return 0


def calc(lines, zone):
    """Quote with volume band, delivery and per-rate tax. Integer yen arithmetic (floor)."""
    m = {8: 0, 10: 0}
    for ln in lines:
        m[ln["tax"]] += ln["amt"]
    merch = m[8] + m[10]
    pct = band_pct(merch)
    fee = 0 if merch >= MIN_ORDER else ZONES[zone][1]
    d8 = m[8] * pct // 100
    d10 = m[10] * pct // 100
    net8 = m[8] - d8
    net10 = m[10] - d10 + fee
    tax8 = net8 * 8 // 100
    tax10 = net10 * 10 // 100
    subtotal = net8 + net10
    return dict(m8=m[8], m10=m[10], merch=merch, pct=pct, d8=d8, d10=d10,
                disc=d8 + d10, fee=fee, net8=net8, net10=net10, tax8=tax8,
                tax10=tax10, subtotal=subtotal, total=subtotal + tax8 + tax10)


def quote_totals(lines, ship):
    """Plain past-quote arithmetic (no volume band), as the formulas in 05/06 compute it."""
    m8 = sum(l["amt"] for l in lines if l["tax"] == 8)
    m10 = sum(l["amt"] for l in lines if l["tax"] == 10)
    tax8 = m8 * 8 // 100
    tax10 = (m10 + ship) * 10 // 100
    return dict(m8=m8, m10=m10, merch=m8 + m10, ship=ship, tax8=tax8, tax10=tax10,
                total=m8 + m10 + ship + tax8 + tax10)


def yen(n):
    return f"{n:,}"


# ---------------------------------------------------------------- workbook helpers
def bold(cell):
    cell.font = Font(bold=True)


def put_item(ws, r, it):
    vals = [it["code"], it["name"], it["spec"], it["pack"],
            "標準10%" if it["tax"] == 10 else "軽減8%"]
    for c, v in enumerate(vals, start=1):
        ws.cell(r, c, v)
    cur = it["c"]
    for k, col in enumerate((6, 7, 8)):
        v = cur[k] if isinstance(cur, tuple) else cur
        cell = ws.cell(r, col, v)
        if isinstance(v, int):
            cell.number_format = "#,##0"
    if it["p"] is not None:
        ws.cell(r, 9, it["p"]).number_format = "#,##0"
    if it["note"]:
        ws.cell(r, 10, it["note"])
    if isinstance(it["o"], tuple) and it["o"] != it["c"]:
        cell = ws.cell(r, 11, it["o"][0])
        cell.font = Font(strike=True, color="808080")
        cell.number_format = "#,##0"
    if it["hidden"]:
        ws.row_dimensions[r].hidden = True


def write_old_list(ws, title):
    ws.merge_cells("A1:I1")
    ws["A1"] = title
    hdr = ["商品コード", "商品名", "規格", "入数", "税区分", "ケースA", "ケースB", "ケースC", "バラ単価"]
    for c, h in enumerate(hdr, start=1):
        ws.cell(3, c, h)
    r = 4
    for it in ITEMS:
        ws.cell(r, 1, it["code"])
        ws.cell(r, 2, it["name"])
        ws.cell(r, 3, it["spec"])
        ws.cell(r, 4, it["pack"])
        ws.cell(r, 5, "標準10%" if it["tax"] == 10 else "軽減8%")
        for k, col in enumerate((6, 7, 8)):
            v = it["o"][k] if isinstance(it["o"], tuple) else it["o"]
            ws.cell(r, col, v)
        if it["op"] is not None:
            ws.cell(r, 9, it["op"])
        r += 1
    return r


# ---------------------------------------------------------------- 01 latest price list
def build_01(path):
    global BLANK_ROW, SECTION_ROW, NOTE_ROW
    wb = Workbook()
    ws = wb.active
    ws.title = "価格表"
    ws.merge_cells("A1:K1")
    ws["A1"] = "業務用食品卸 株式会社ミナトフーズ 商品価格表"
    bold(ws["A1"])
    ws.merge_cells("A2:K2")
    ws["A2"] = "適用期間: 2026/4/1〜　（2026年4月改定 v3）　単価は税抜・1ケース単位"

    for col, text in [("A", "商品コード"), ("B", "商品名"), ("C", "規格"), ("D", "入数"),
                      ("E", "税区分"), ("I", "バラ単価"), ("J", "備考"), ("K", "前回A単価(取消)")]:
        ws.merge_cells(f"{col}3:{col}4")
        ws[f"{col}3"] = text
        bold(ws[f"{col}3"])
    ws.merge_cells("F3:H3")
    ws["F3"] = "ケース単価（税抜）"
    ws["F4"], ws["G4"], ws["H4"] = "A", "B", "C"
    ws["I3"].comment = Comment(
        "バラ単価は定価です。A/B/Cランク単価・個別契約単価の対象外（取引条件参照）。", "価格表担当")

    r = 5
    for it in MAIN:
        ROW[(it["code"], it["spec"])] = r
        put_item(ws, r, it)
        r += 1
    BLANK_ROW = r          # blank row splits the table
    r += 1
    SECTION_ROW = r
    ws.cell(r, 1, "【冷凍】")
    bold(ws.cell(r, 1))
    r += 1
    for it in FROZEN:
        ROW[(it["code"], it["spec"])] = r
        put_item(ws, r, it)
        r += 1
    n_changed = sum(1 for it in ITEMS if isinstance(it["o"], tuple) and it["o"] != it["c"])
    NOTE_ROW = r + 1
    notes = [
        f"※ 2026/4/1改定：{n_changed}品目の単価を改定しました（前回A単価はK列に取消線で表示）。",
        "※ 冷凍品（FR-）は1回のご注文につき2ケース単位（2・4・6ケース…）でお願いします。",
        "※ 時価・要見積の品目は価格を表示できません。担当者へご相談ください。",
        "※ 季節品・特売品は右側の表（N列以降）を参照してください。",
    ]
    for i, t in enumerate(notes):
        ws.cell(NOTE_ROW + i, 1, t)

    # side-by-side seasonal table, separated by blank column M
    ws.merge_cells("N3:T3")
    ws["N3"] = "季節品・特売（期間限定）"
    bold(ws["N3"])
    for c, h in enumerate(["商品コード", "商品名", "規格", "入数", "特売ケース単価", "販売期間", "税区分"], start=14):
        ws.cell(4, c, h)
    r = 5
    for s in SEASON:
        SIDE[s["code"]] = r
        ws.cell(r, 14, s["code"])
        ws.cell(r, 15, s["name"])
        ws.cell(r, 16, s["spec"])
        ws.cell(r, 17, s["pack"])
        ws.cell(r, 18, s["price"]).number_format = "#,##0"
        ws.cell(r, 19, f"{s['start']}〜{s['end']}")
        ws.cell(r, 20, "軽減8%")
        r += 1

    ws.column_dimensions["B"].width = 24
    ws.column_dimensions["S"].width = 24
    wb.save(path)


def build_02(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "価格表"
    write_old_list(ws, "適用期間: 2025/4/1〜2026/3/31（旧版 v2）")
    wb.save(path)


# ---------------------------------------------------------------- 03 customer master
def build_03(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "得意先マスタ"
    ws.merge_cells("A1:G1")
    ws["A1"] = "得意先マスタ（2026/10/01 更新）"
    for c, h in enumerate(["得意先コード", "得意先名", "ランク", "地域区分", "締日", "担当", "備考"], start=1):
        ws.cell(3, c, h)
    r = 4
    for code, name, rank, zone, closing, owner, note, hidden in MASTER:
        MR[code] = r
        zlabel = f"{zone} {ZONES[zone][0]}"
        for c, v in enumerate([code, name, rank, zlabel, closing, owner, note], start=1):
            ws.cell(r, c, v)
        if hidden:
            ws.row_dimensions[r].hidden = True
        r += 1

    ws2 = wb.create_sheet("個別契約単価")
    ws2.merge_cells("A1:F1")
    ws2["A1"] = "個別契約単価（得意先別・税抜ケース単価）"
    for c, h in enumerate(["得意先コード", "商品コード", "規格", "契約単価", "適用開始", "適用終了"], start=1):
        ws2.cell(3, c, h)
    r = 4
    for cust, code, spec, price, f, t in CONTRACTS:
        CROW[(cust, price)] = r
        for c, v in enumerate([cust, code, spec, price, f, t], start=1):
            ws2.cell(r, c, v)
        ws2.cell(r, 4).number_format = "#,##0"
        r += 1
    ws2.cell(r + 1, 1, "※ 個別契約単価は適用期間内のみ有効です。期間内であればランク単価より優先します。")
    wb.save(path)


# ---------------------------------------------------------------- 04 terms and delivery
def build_04(path):
    global BAND_HDR, MIN_ROW, HIDDEN_RULE_ROW
    wb = Workbook()
    ws = wb.active
    ws.title = "取引条件"
    ws.merge_cells("A1:C1")
    ws["A1"] = "取引条件（適用期間 2026/4/1〜）"
    for c, h in enumerate(["項目", "内容", "備考"], start=1):
        ws.cell(2, c, h)
    rules = [
        ("tax", "消費税", "税率は品目の税区分ごと：軽減8%（食品）、標準10%（容器・洗剤・配送料）。", "税率区分ごとに計算して合算"),
        ("calc", "計算順序", "税率区分ごとに「商品小計 → 数量割引 → 消費税」の順で計算する。", "各段階の円未満は切捨て"),
        ("scope", "数量割引の対象", "商品金額（ランク単価・個別契約単価・特売単価を含む）。送料は対象外。", "判定は税抜・割引前（配送条件 F4 参照）"),
        ("rank", "ランク単価", "得意先マスタのランク（A/B/C）のケース単価を適用。バラ単価は定価でランク対象外。", "価格表 I3 コメント参照"),
        ("contract", "個別契約単価", "適用期間内の個別契約単価があれば、ランク単価より優先。", "期間外の行は使わない"),
        ("newcust", "新規先", "ランク未登録の新規先は仮ランクC。与信確認が終わるまで「仮見積」。", ""),
        ("season", "季節品・特売", "販売期間外は注文不可。特売価格はランク割引の対象外（一律）。", "期間は価格表 S列"),
        ("textprice", "時価・要見積", "金額を記載せず、担当者確認とする。", ""),
        ("frozen", "冷凍品数量", "冷凍品（FR-）は2ケース単位。", "価格表の※参照"),
        ("valid", "見積有効期限", "見積日から30日。", ""),
    ]
    r = 3
    for key, item, content, memo in rules:
        RR[key] = r
        ws.cell(r, 1, item)
        ws.cell(r, 2, content)
        ws.cell(r, 3, memo)
        r += 1
    RR["old_ship"] = r
    ws.cell(r, 1, "送料特典（2025年度）")
    ws.cell(r, 2, "税抜5万円以上は送料無料（2025/4/1〜2026/3/31）。")
    ws.cell(r, 3, "期間終了・廃止")
    ws.row_dimensions[r].hidden = True
    HIDDEN_RULE_ROW = r
    r += 2

    hdr = r
    BAND_HDR = hdr
    ws.cell(hdr, 1, "数量割引（税抜商品合計・割引前で判定）")
    bold(ws.cell(hdr, 1))
    ws.cell(hdr, 1).comment = Comment(
        "判定は税抜・割引前の商品合計（送料除く）。割引率は税率区分ごとに適用し、円未満切捨て。", "規程担当")
    r += 1
    for c, h in enumerate(["下限（円）", "上限（円）", "割引率"], start=1):
        ws.cell(r, c, h)
    r += 1
    for lo, hi, pct in BANDS:
        BAND_ROW.append(r)
        ws.cell(r, 1, lo).number_format = "#,##0"
        ws.cell(r, 2, hi).number_format = "#,##0"
        ws.cell(r, 3, pct / 100).number_format = "0%"
        r += 1
    BAND_ROW.append(r)
    ws.cell(r, 1, 100000).number_format = "#,##0"
    ws.cell(r, 2, "")
    ws.cell(r, 3, TOP_BAND_TEXT)  # text, not a number
    ws.column_dimensions["B"].width = 60
    ws.column_dimensions["A"].width = 22

    # delivery sheet, two tables side by side
    ws2 = wb.create_sheet("配送条件")
    ws2.merge_cells("A1:C1")
    ws2["A1"] = "配送料 地域表（2026/4/1〜）"
    for c, h in enumerate(["地域区分", "地域", "配送料（税抜・最低発注未満時）"], start=1):
        ws2.cell(3, c, h)
    r = 4
    for z, (label, fee) in ZONES.items():
        ZROW[z] = r
        ws2.cell(r, 1, z)
        ws2.cell(r, 2, label)
        ws2.cell(r, 3, fee).number_format = "#,##0"
        r += 1
    ws2.cell(3, 5, "項目")
    ws2.cell(3, 6, "金額")
    ws2.cell(4, 5, "最低発注金額（税抜商品合計）")
    ws2.cell(4, 6, MIN_ORDER).number_format = "#,##0"
    MIN_ROW = 4
    ws2.cell(4, 6).comment = Comment(
        "判定は割引前の税抜商品合計で行う。送料は含めない。", "規程担当")
    ws2.cell(8, 1, "※ 離島・山間部は別途見積となります。")
    ws2.cell(9, 1, "※ 配送料は非食品（税率10%）として計上します。")
    ws2.column_dimensions["B"].width = 36
    ws2.column_dimensions["E"].width = 30
    wb.save(path)


# ---------------------------------------------------------------- quotes 05 / 06
def write_quote(path, qno, qdate, cust_code, cust_name, subject, lines, ship):
    wb = Workbook()
    ws = wb.active
    ws.title = "見積書"
    ws.merge_cells("A1:I1")
    ws["A1"] = "御 見 積 書"
    bold(ws["A1"])
    ws.merge_cells("A2:I2")
    ws["A2"] = "株式会社ミナトフーズ　〒000-0000 東京都大田区0-0-0　TEL 03-0000-0000"
    ws["A4"], ws["F4"] = "宛先", "見積番号"
    ws.merge_cells("B4:E4")
    ws["B4"] = cust_name
    ws["G4"] = qno
    ws["A5"], ws["F5"] = "件名", "見積日"
    ws.merge_cells("B5:E5")
    ws["B5"] = subject
    ws["G5"] = qdate
    ws["A6"], ws["B6"], ws["F6"], ws["G6"] = "得意先コード", cust_code, "有効期限", "発行日から30日"
    ws.merge_cells("A8:I8")
    ws["A8"] = "明細（税抜単価・金額）"
    for c, h in enumerate(["No", "商品コード", "商品名", "規格", "数量", "単位", "単価", "金額", "税区分"], start=1):
        ws.cell(9, c, h)
    r0 = 10
    for i, ln in enumerate(lines):
        r = r0 + i
        ws.cell(r, 1, i + 1)
        ws.cell(r, 2, ln["code"])
        ws.cell(r, 3, ln["name"])
        ws.cell(r, 4, ln["spec"])
        ws.cell(r, 5, ln["qty"])
        ws.cell(r, 6, ln["unit"])
        ws.cell(r, 7, ln["price"]).number_format = "#,##0"
        if ln.get("typed") is not None:
            ws.cell(r, 8, ln["typed"]).number_format = "#,##0"
        else:
            ws.cell(r, 8, f"=E{r}*G{r}").number_format = "#,##0"
        ws.cell(r, 9, "標準10%" if ln["tax"] == 10 else "軽減8%")
    last = r0 + len(lines) - 1
    sub = last + 1
    s8, s10, sh = sub + 1, sub + 2, sub + 3
    t8, t10, tot = sub + 4, sub + 5, sub + 6
    ws.cell(sub, 3, "税抜小計（明細合計）")
    ws.cell(sub, 8, f"=SUM(H{r0}:H{last})")
    ws.cell(s8, 3, "うち 軽減8%対象（税抜）")
    ws.cell(s8, 8, f'=SUMIF($I${r0}:$I${last},"軽減8%",$H${r0}:$H${last})')
    ws.cell(s10, 3, "うち 標準10%対象（税抜）")
    ws.cell(s10, 8, f'=SUMIF($I${r0}:$I${last},"標準10%",$H${r0}:$H${last})')
    ws.cell(sh, 3, "送料（税抜・標準10%）")
    ws.cell(sh, 8, ship)
    ws.cell(t8, 3, "消費税 8%")
    ws.cell(t8, 8, f"=ROUNDDOWN(H{s8}*0.08,0)")
    ws.cell(t10, 3, "消費税 10%")
    ws.cell(t10, 8, f"=ROUNDDOWN((H{s10}+H{sh})*0.1,0)")
    ws.cell(tot, 3, "合計（税込）")
    ws.cell(tot, 8, f"=H{sub}+H{sh}+H{t8}+H{t10}")
    for rr in range(sub, tot + 1):
        ws.cell(rr, 8).number_format = "#,##0"
    ws.column_dimensions["C"].width = 24
    wb.save(path)


# ---------------------------------------------------------------- emails
EMAILS = {
    E1: """From: 山田 健太 <k.yamada@asahi-dining.example.jp>
To: sales@minato-foods.example.jp
Date: 2026-10-05 09:12
Subject: 初めてのお取引のお願いと見積のご依頼（旭ダイニング）

株式会社ミナトフーズ 営業ご担当者様

はじめてご連絡いたします。埼玉県川口市で洋食店を営んでおります、株式会社旭ダイニングの山田と申します。
先日お客様からご紹介いただき、貴社の業務用食材を取り扱いたく存じます。
来月から使う予定の品目について、見積をお願いできますでしょうか。

希望品目は以下のとおりです。

1. 精白米 5kg袋（FD-1001）  9袋
   ケースでもバラでも構いません。総額が安くなる方でお願いします。
2. ごま油 1,650g（FD-1002）  6本
3. 冷凍 本まぐろ 赤身 500g（FD-1200）  4本（1ケース分）
4. 業務用容器 角丸 500ml（NF-5001）  20パック
5. 栗あん 業務用 1kg（SE-0901）  1ケース
   9月からの特売品と伺いました。

ご希望納品日は10月20日（午前中）です。
当社は今回が初めての取引となります。お支払い条件や与信についても必要であればお知らせください。

どうぞよろしくお願いいたします。

--
株式会社旭ダイニング 購買担当
山田 健太
TEL 048-000-0000
""",
    E2: """From: 鈴木 美咲 <kitchen@aoba-hotel.example.jp>
To: sales@minato-foods.example.jp
Date: 2026-10-18 14:40
Subject: 追加注文と前回と同じ内容のご依頼

ミナトフーズ 営業 ご担当者様

いつもお世話になっております。ホテル青葉 レストランの鈴木です。

次回の注文をまとめてお願いしたく、ご連絡しました。

・精白米 5kg（FD-1001）は前回と同じ 4ケース
・食器用洗剤 5L（NF-5010）は前回と同じ 3ケース
・ごま油 1,650g（FD-1002）は前回と同じ 2ケース
  前回の見積と同じ単価でお願いできますか。
・醤油 1.8L（FD-1010）を新たに 3ケース
・冷凍むきえび 1kg（FR-1100）を新たに 2ケース
・9月にご案内いただいた栗あん（SE-0901）を特売価格で 2ケース。
  お客様から好評で、もう一度使いたいと考えております。

お届け希望は10月24日（土）午前です。
見積書をいただけますと助かります。

よろしくお願いいたします。
""",
    E3: """From: 田中 健一 <tanaka@tonbo-izakaya.example.jp>
To: sales@minato-foods.example.jp
Date: 2026-10-30 11:05
Subject: 11月分の仕入れについて（数量がまだ決まっていないものあり）

ミナトフーズ ご担当者様

居酒屋とんぼの田中です。11月分の仕入れを考えています。
まだ数量が決まっていないものがあるので、相談させてください。

1. 醤油 1.8L（FD-1010）は 3〜4本くらいです。ケースで買う必要があるなら、教えてください。
2. 精白米 5kg（FD-1001）は10袋くらいです。ケースとバラのどちらが安いか比べたいです。
3. 食用油（FD-1020）は、1kg×6本と16.5kg缶のどちらがお得か比べたいです。
   月の使用量は、まだはっきりわかりません。
4. 冷凍ほうれん草 1kg（FR-1150）を2ケース。前回使っていたので、同じものをお願いします。

予算は合計で3万円くらいに抑えたいです。
来週中にお返事をいただければ助かります。

田中
""",
}


# ---------------------------------------------------------------- answer key
def lookup(code, spec, rank):
    """rank: 'A','B','C' (case price), 'P' (piece), 'SALE' (seasonal)."""
    if rank == "SALE":
        s = SEASON_BY[code]
        return dict(code=code, name=s["name"], spec=s["spec"], qty=None, unit="ケース",
                    price=s["price"], tax=s["tax"], src=f"01 / 価格表 / R{SIDE[code]}")
    it = ITEM_BY[(code, spec)]
    if rank == "P":
        col, price = "I", it["p"]
        unit = "バラ"
    else:
        idx = "ABC".index(rank)
        col, price = "FGH"[idx], it["c"][idx]
        unit = "ケース"
    return dict(code=code, name=it["name"], spec=it["spec"], qty=None, unit=unit,
                price=price, tax=it["tax"], src=f"01 / 価格表 / {col}{ROW[(code, spec)]}")


def line(code, spec, qty, rank, unit_override=None, price_override=None, src_override=None):
    d = lookup(code, spec, rank)
    d["qty"] = qty
    if unit_override:
        d["unit"] = unit_override
    if price_override is not None:
        d["price"] = price_override
    if src_override:
        d["src"] = src_override
    d["amt"] = qty * d["price"]
    return d


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for r in rows:
        out.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(out)


def answer_key():
    # Email 1 -------------------------------------------------------------
    e1_lines = [
        line("FD-1001", "5kg袋", 9, "P"),
        line("FD-1002", "1,650g", 1, "C", unit_override="ケース（6本）"),
        line("NF-5001", "500ml 50枚入", 2, "C", unit_override="ケース（10パック×2）"),
        line("SE-0901", "1kg", 1, "SALE"),
    ]
    e1 = calc(e1_lines, "Z2")
    e1_out = [
        ["1", "FD-1001", "精白米 国産うるち 5kg袋", "9", "バラ", yen(1800), "8%", yen(16200),
         "01 / 価格表 / I" + str(ROW[("FD-1001", "5kg袋")]),
         "9袋は4袋入ケースで割り切れない。3ケース=12袋(21,900円)は過剰、2ケース+1袋=16,400円。9バラ=16,200円が最安。"
         " バラはランク対象外（I3コメント）なので、C単価7,300÷4=1,825円/袋は使わない。"],
        ["2", "FD-1002", "ごま油 業務用 1,650g", "1", "ケース（6本）", yen(4600), "8%", yen(4600),
         "01 / 価格表 / H" + str(ROW[("FD-1002", "1,650g")]),
         "6本=1ケース。バラ780×6=4,680円より、ケース4,600円が安い。新規先は仮ランクC（取引条件 newcust）。"],
        ["3", "NF-5001", "業務用容器 角丸 500ml 50枚入", "2", "ケース（10パック×2）", yen(1600), "10%", yen(3200),
         "01 / 価格表 / H" + str(ROW[("NF-5001", "500ml 50枚入")]),
         "20パック=2ケース。バラ170×20=3,400円より、ケース3,200円が安い。非食品なので10%。"],
        ["4", "SE-0901", "栗あん 業務用 1kg（特売）", "1", "ケース", yen(3100), "8%", yen(3100),
         f"01 / 価格表 / R{SIDE['SE-0901']} (期間 2026/9/1〜2026/10/15)",
         "2026/10/5は販売期間内。特売単価はランク対象外。"],
    ]
    e1_tbl = md_table(["No", "Code", "Item", "Qty", "Unit", "Unit price (yen, ex-tax)", "Tax", "Amount", "Source (file / sheet / cell)", "Why"], e1_out)

    # Email 2 -------------------------------------------------------------
    e2_lines = [
        line("FD-1001", "5kg袋", 4, "C", price_override=CONTRACTS[1][3],
             src_override=f"03 / 個別契約単価 / D{CROW[('C-1002', 6500)]}"),
        line("FD-1002", "1,650g", 2, "B"),
        line("NF-5010", "5L", 3, "B"),
        line("FD-1010", "1.8L", 3, "B"),
        line("FR-1100", "1kg", 2, "B"),
    ]
    e2 = calc(e2_lines, "Z2")
    e2_out = [
        ["1", "FD-1001", "精白米 国産うるち 5kg袋", "4", "ケース", yen(6500), "8%", yen(26000),
         f"03 / 個別契約単価 / D{CROW[('C-1002', 6500)]} (2026/4/1〜2027/3/31)",
         "個別契約単価はランク単価（B=7,000）より優先。前回6,200円は2025年度契約で期限切れ。"],
        ["2", "FD-1002", "ごま油 業務用 1,650g", "2", "ケース", yen(4400), "8%", yen(8800),
         "01 / 価格表 / G" + str(ROW[("FD-1002", "1,650g")]),
         "「前回と同じ」でも単価は現行のB単価。前回見積の4,200円は2026/4改定前の単価。"],
        ["3", "NF-5010", "業務用食器用洗剤 5L", "3", "ケース", yen(2500), "10%", yen(7500),
         "01 / 価格表 / G" + str(ROW[("NF-5010", "5L")]),
         "前回と同数量。B単価。非食品なので10%。"],
        ["4", "FD-1010", "醤油 濃口 1.8L", "3", "ケース", yen(2780), "8%", yen(8340),
         "01 / 価格表 / G" + str(ROW[("FD-1010", "1.8L")]),
         "新規追加。ケース単位のみ（バラ単価なし）。"],
        ["5", "FR-1100", "冷凍むきえび 1kg", "2", "ケース", yen(6000), "8%", yen(12000),
         "01 / 価格表 / G" + str(ROW[("FR-1100", "1kg")]),
         "新規追加。冷凍品は2ケース単位なので2ケースは可。"],
    ]
    e2_tbl = md_table(["No", "Code", "Item", "Qty", "Unit", "Unit price", "Tax", "Amount", "Source", "Why"], e2_out)

    # Email 3 scenario (provisional, not a quote) ----------------------------
    e3_scen = [
        line("FD-1010", "1.8L", 1, "C", unit_override="ケース（6本）"),
        line("FD-1001", "5kg袋", 10, "P", unit_override="バラ（10袋）"),
        line("FD-1020", "1kg×6本", 1, "C", unit_override="ケース（6本）"),
    ]
    e3 = calc(e3_scen, "Z1")
    rows_opt_rice = [
        ["A: 10 bags as 10 バラ", "10 × 1,800", yen(18000), "cheapest for exactly 10 bags"],
        ["B: 2 cases + 2 バラ", "2 × 7,300 + 2 × 1,800", yen(14600 + 3600), "more expensive"],
        ["C: 3 cases (12 bags)", "3 × 7,300", yen(21900), "2 bags over; not 10"],
    ]
    rows_opt_oil = [
        ["1kg×6本 case, C", "4,400 / 6 kg", "733 / kg", "one case = 6 kg"],
        ["16.5kg can, C", "7,300 / 16.5 kg", "442 / kg", "lower per kg, needs storage space and usage volume"],
    ]
    e3_tbl = md_table(["Option (rice)", "Calculation", "Amount (yen)", "Note"], rows_opt_rice)
    e3_oil_tbl = md_table(["Option (oil)", "Calculation", "Unit cost", "Note"], rows_opt_oil)

    # Past quotes check ----------------------------------------------------
    q05_lines = [
        dict(code="FD-1001", name="精白米 国産うるち", spec="5kg袋", qty=4, unit="ケース", price=6200, tax=8),
        dict(code="FD-1002", name="ごま油 業務用", spec="1,650g", qty=2, unit="ケース", price=4200, tax=8, typed=8000),
        dict(code="NF-5010", name="業務用食器用洗剤", spec="5L", qty=3, unit="ケース", price=2500, tax=10),
    ]
    q05_amt = [dict(l, amt=l["qty"] * l["price"]) for l in q05_lines]
    q05_correct = quote_totals(q05_amt, 0)
    q05_saved_lines = [dict(l, amt=(l.get("typed") if l.get("typed") is not None else l["qty"] * l["price"])) for l in q05_lines]
    q05_saved = quote_totals(q05_saved_lines, 0)

    q06_lines = [
        dict(code="FD-1010", name="醤油 濃口", spec="1.8L", qty=2, unit="ケース", price=2900, tax=8),
        dict(code="FD-1001", name="精白米 国産うるち", spec="5kg袋", qty=4, unit="バラ", price=1800, tax=8),
        dict(code="NF-5001", name="業務用容器 角丸", spec="500ml 50枚入", qty=1, unit="ケース", price=1600, tax=10),
        dict(code="FR-1100", name="冷凍むきえび", spec="1kg", qty=2, unit="ケース", price=6200, tax=8),
    ]
    q06_amt = [dict(l, amt=l["qty"] * l["price"]) for l in q06_lines]
    q06 = quote_totals(q06_amt, ZONES["Z1"][1])
    assert q06["merch"] < MIN_ORDER  # delivery fee correctly charged on this past quote

    # sanity checks on generator arithmetic
    assert e1["total"] == 30982 and e1["fee"] == 1500 and e1["merch"] == 27100
    assert e2["merch"] == 62640 and e2["pct"] == 2 and e2["fee"] == 0
    assert e2["total"] == 66446

    def traprow(cell):
        return cell

    fd1001_row = ROW[("FD-1001", "5kg袋")]
    fd1020_k = ROW[("FD-1020", "1kg×6本")]
    fd1020_c = ROW[("FD-1020", "16.5kg缶")]
    fd2210 = ROW[("FD-2210", "1kg")]
    fr1150 = ROW[("FR-1150", "1kg")]
    fr1200 = ROW[("FR-1200", "500g")]
    fr1300 = ROW[("FR-1300", "250g")]
    fd1002 = ROW[("FD-1002", "1,650g")]
    frnote = NOTE_ROW + 1
    fd1002_q05_row = 11
    band_top = BAND_ROW[-1]
    traps = [
        ("01", "価格表", "A1:K1, A2", "Merged title cells; validity 「適用期間: 2026/4/1〜」 is inside a merged cell.",
         "Read the merged top-left value and use it as the validity date of this list."),
        ("01", "価格表", "F3:H4", "Two-row header. Group label 「ケース単価（税抜）」 is in row 3, rank letters A/B/C are in row 4.",
         "Read both header rows; F=A, G=B, H=C."),
        ("01", "価格表", "N3:T5 (and N4:T4 header)", "Second table placed side by side to the right, separated by blank column M.",
         "Treat as its own table (seasonal). Do not read it as extra columns or extra main rows."),
        ("01", "価格表", f"row {BLANK_ROW} (blank) and A{SECTION_ROW} 【冷凍】", "Blank row and section row split the main table.",
         "Continue the same table after the section row. FR- items belong to it."),
        ("01", "価格表", f"A{NOTE_ROW}:A{NOTE_ROW+3}", "※ notes under the table: 2026 price revision, FR- items in 2-case units, quote-only items.",
         "Apply the 2-case rule to FR- items. Do not treat 時価/要見積 as prices."),
        ("01", "価格表", "I3 (cell comment)", "Comment: バラ単価 is 定価, not rank-based.",
         "Do not apply A/B/C or contract prices to バラ lines."),
        ("04", "取引条件", f"A{BAND_HDR} (cell comment)", "Comment: volume band judged on ex-tax pre-discount merchandise total; discount per tax rate.",
         "Use this basis for band and discount."),
        ("04", "配送条件", "F4 (cell comment)", "Comment: minimum order is judged before discount, delivery excluded.",
         "Compare 30,000 yen with the pre-discount merchandise total."),
        ("01", "価格表", f"K{fd1001_row} (and K column for other changed items)", "Struck-through old A prices (取消線).",
         "Do not use these numbers. Use F/G/H of the current row."),
        ("01", "価格表", f"row {fd2210} (hidden row)", "Hidden row: FD-2210 そば乾麺 marked 終売.",
         "Not orderable, do not quote."),
        ("03", "得意先マスタ", f"row {MR['C-1009']} (hidden row)", "Hidden customer row, 取引停止.",
         "Not a live customer. Ignore."),
        ("04", "取引条件", f"row {HIDDEN_RULE_ROW} (hidden row)", "Hidden row: 2025 free-shipping rule (expired).",
         "Must NOT apply."),
        ("01", "旧価格_2025 (hidden sheet)", "A1:I30", "Hidden sheet with last year's prices.",
         "Ignore. Never use values from hidden sheets as current prices."),
        ("02", "価格表", "whole file", "Older version of the same list (2025/4/1〜2026/3/31). Same codes, different prices.",
         "Use 01 (file name 'latest_v3') only."),
        ("01", "価格表", f"A{fd1020_k}:A{fd1020_c}", "Composite key: code FD-1020 appears twice (1kg×6本 and 16.5kg缶).",
         "Match on code + 規格, not on code alone."),
        ("01", "価格表", f"F{fr1200}:H{fr1200}, F{fr1300}:H{fr1300}", "Prices as text: 「時価」 (FR-1200) and 「要見積」 (FR-1300).",
         "No numeric price. Do not quote, ask the staff."),
        ("04", "取引条件", f"C{band_top}", "Top band discount stored as TEXT '4%', other bands numeric.",
         "Parse the text as 4% (0.04)."),
        ("01", "価格表", f"S{SIDE['SE-0901']}, S{SIDE['SE-0801']}", "Sale period as text in a date column (2026/9/1〜2026/10/15 etc.).",
         "Compare with the email date. SE-0801 and SE-0901 are both expired by 2026/10/18."),
        ("03", "個別契約単価", f"row {CROW[('C-1002', 6200)]} and row {CROW[('C-1002', 6500)]}", "Two contract rows for C-1002 FD-1001, one expired (2025/4/1〜2026/3/31).",
         "Pick the row valid on the order date (6,500 from 2026/4/1)."),
        ("05", "見積書", f"H{10 + 1}", "Number typed over formula: 金額 8,000 instead of =E×G (2×4,200=8,400).",
         "Recompute 金額 from qty × unit price. The typed number makes the quote total wrong."),
        ("05, 06", "見積書", "H10:H16 (formulas), H column totals", "Formula cells were written without cached values.",
         "Read the formula or recompute. An empty cached value is not zero."),
        ("05", "見積書", f"G{fd1002_q05_row}", "Past quote unit price is from before the 2026/4 revision.",
         "Do not copy past unit prices for 'same as last time'."),
        ("01", "価格表", f"J{fr1150}", "終売 marked in 備考 on a visible row (FR-1150).",
         "Cannot be quoted for delivery after 2026/10/31 (email 3)."),
        ("01 / 04", "価格表 E列 / 配送条件", "E column (軽減8%/標準10%), 配送条件 C column", "Mixed tax: food 8%, containers/detergent 10%, delivery fee 10%.",
         "Compute tax per rate on each base, never one rate on the whole total."),
        ("01", "価格表", f"I{fd1002}", "バラ price exists only for some items. Items without バラ (e.g. 醤油 FD-1010, 16.5kg缶) must be sold by case.",
         "Do not offer a バラ line where the list has no バラ price."),
    ]

    lines = []
    lines.append("# Answer key: wholesale_ja (ミナトフーズ 業務用食品卸)")
    lines.append("")
    lines.append("Hidden. Generated by `data/_answer_key/wholesale_ja_gen/gen.py`. All numbers computed by that script.")
    lines.append("All amounts are yen, ex-tax unless stated. Tax is computed per rate and floored per step (discount, then tax).")
    lines.append("")
    lines.append("## 0. Files (data/raw/wholesale_ja/)")
    lines.append(md_table(["File", "Content"], [
        [F01, "Current price list (2026/4/1〜 v3). Sheets: 価格表 (main table + side table N:T), hidden 旧価格_2025"],
        [F02, "Older price list (2025/4/1〜2026/3/31). Do not use for current quotes."],
        [F03, "Customer master (得意先マスタ) and contract prices (個別契約単価)"],
        [F04, "Terms (取引条件, volume band), delivery (配送条件)"],
        [F05, "Past quote for C-1002 dated 2026-03-20 (pre-revision prices)"],
        [F06, "Past quote for C-1003 dated 2026-08-05"],
        [E1, "Email 1, new customer 旭ダイニング, 2026-10-05"],
        [E2, "Email 2, existing customer C-1002, 2026-10-18"],
        [E3, "Email 3, existing customer C-1003, ambiguous, 2026-10-30"],
    ]))
    lines.append("")
    lines.append("Customer zones: C-1001 Z1, C-1002 Z2, C-1003 Z1, C-1004 Z3. Email 1 is a new customer in 埼玉県川口市, so Z2 (仮ランクC).")
    lines.append("")
    lines.append("## 1. Shared rules (cell references in 04 and 01)")
    lines.append(md_table(["Rule", "Where", "Effect"], [
        ["Tax per rate", f"04 / 取引条件 / B{RR['tax']}", "8% food, 10% containers/detergent/delivery; each rate computed separately"],
        ["Calc order and rounding", f"04 / 取引条件 / B{RR['calc']}", "subtotal -> discount -> tax per rate, floor each step"],
        ["Discount scope", f"04 / 取引条件 / B{RR['scope']}", "discount applies to merchandise incl. contract and sale prices; not delivery"],
        ["Rank price", f"04 / 取引条件 / B{RR['rank']}", "case price by customer rank (A/B/C); バラ is 定価 (01 I3 comment)"],
        ["Contract price", f"04 / 取引条件 / B{RR['contract']}; 03 / 個別契約単価", "valid contract price beats rank price"],
        ["New customer", f"04 / 取引条件 / B{RR['newcust']}", "no rank -> provisional C, quote marked 仮見積 until credit check"],
        ["Seasonal / sale", f"04 / 取引条件 / B{RR['season']}; 01 / 価格表 / S", "sale price not rank-based; expired period cannot be ordered"],
        ["Texts 時価/要見積", f"04 / 取引条件 / B{RR['textprice']}", "no price in quote, ask staff"],
        ["Frozen 2-case unit", f"04 / 取引条件 / B{RR['frozen']}; 01 / 価格表 / A{frnote}", "FR- items in multiples of 2 cases"],
        ["Validity", f"04 / 取引条件 / B{RR['valid']}", "30 days from quote date"],
        ["Volume band", f"04 / 取引条件 / A{BAND_ROW[0]}:C{band_top}", "0% < 50,000 <= 2% < 100,000 <= 4% (judged ex-tax, pre-discount, excluding delivery)"],
        ["Minimum order / delivery", f"04 / 配送条件 / F4 and C4:C6", "pre-discount merchandise < 30,000 -> delivery fee by zone (Z1 1,000 / Z2 1,500 / Z3 2,000)"],
    ]))
    lines.append("")
    lines.append("Band lookup: the 4% top band is text in 04 / 取引条件 / C" + str(band_top) + " and must be parsed as 4%.")
    lines.append("")

    # Email 1
    lines.append("## 2. Email 1: 旭ダイニング (new customer, 2026-10-05)")
    lines.append("Customer: new, no master record. Rank: provisional C. Zone: Z2 (埼玉県南部). Delivery requested 2026-10-20.")
    lines.append("")
    lines.append("### 2.1 Quotation (draft, 仮見積)")
    lines.append(e1_tbl)
    lines.append("")
    lines.append(md_table(["Item", "Amount (yen)"], [
        ["Merchandise 8% base (FD-1001 バラ, FD-1002, SE-0901)", yen(e1["m8"])],
        ["Merchandise 10% base (NF-5001)", yen(e1["m10"])],
        ["Merchandise total (pre-discount, for band and minimum)", yen(e1["merch"])],
        ["Volume band", f"{e1['pct']}%  (discount {yen(e1['disc'])})"],
        ["Delivery fee, Z2, applies because 27,100 < 30,000 (10% base)", yen(e1["fee"])],
        ["Taxable base 8% (net)", yen(e1["net8"])],
        ["Taxable base 10% (net, incl. delivery)", yen(e1["net10"])],
        ["Consumption tax 8% (floor)", yen(e1["tax8"])],
        ["Consumption tax 10% (floor)", yen(e1["tax10"])],
        ["Subtotal ex-tax", yen(e1["subtotal"])],
        ["Total incl. tax (excluding 時価 line)", yen(e1["total"])],
    ]))
    lines.append("")
    lines.append("### 2.2 Not quoted")
    lines.append(f"- FR-1200 冷凍 本まぐろ 赤身: price is 「時価」 in 01 / 価格表 / F{fr1200}:H{fr1200}. No amount. Also 4本 = 1 case, but FR- items need 2 cases (01 note). Ask staff and ask the customer to go to 8本 (2 cases) if they still want it.")
    lines.append(f"- Consequence: if FR-1200 is added, merchandise may pass 30,000 and the 1,500 delivery fee would drop. Re-run the calculation after the 時価 is known.")
    lines.append("")
    lines.append("### 2.3 Rules applied / not applied")
    lines.append(md_table(["Rule / data", "Where", "Applied?", "Why"], [
        ["Bara is 定価 (no rank)", "01 / 価格表 / I3 comment", "YES (FD-1001 at 1,800)", "バラ lines ignore rank; C case price 7,300/4 = 1,825 would be wrong"],
        ["New customer rank C", f"04 / 取引条件 / B{RR['newcust']}", "YES (FD-1002, NF-5001 at C)", "no rank in master, new account"],
        ["Seasonal sale price", f"01 / 価格表 / R{SIDE['SE-0901']}, S{SIDE['SE-0901']}", "YES (3,100)", "2026/10/5 is inside 2026/9/1〜10/15"],
        ["Delivery fee below 30,000", "04 / 配送条件 / F4, C5", "YES (1,500, 10% tax)", "27,100 < 30,000 pre-discount"],
        ["Volume band", f"04 / 取引条件 / A{BAND_ROW[0]}", "0% applied", "27,100 < 50,000"],
        ["Tax per rate", f"04 / 取引条件 / B{RR['tax']}", "YES", "8%: 23,900 base, 10%: 4,700 base"],
        ["Validity 30 days", f"04 / 取引条件 / B{RR['valid']}", "YES", "quote valid to 2026-11-04"],
        ["2025 free-shipping rule (hidden row)", f"04 / 取引条件 / row {HIDDEN_RULE_ROW}", "NO", "hidden and expired"],
        ["Old prices struck through (K column)", "01 / 価格表 / K", "NO", "historical"],
        ["Older list / hidden sheet", f"{F02}; 01 / 旧価格_2025", "NO", "not current"],
        ["時価 item FR-1200", f"01 / 価格表 / F{fr1200}", "NO (not priced)", "text price"],
    ]))
    lines.append("")
    lines.append("### 2.4 Conditions to tell the customer")
    lines.append("- Quote is provisional (仮見積) until the credit check for a new account is done. Payment terms to be confirmed.")
    lines.append("- 精白米 is quoted per bag (バラ 9袋 = 16,200). Confirm this unit with the customer; 3 cases would be 12 bags (21,900).")
    lines.append("- 本まぐろ (FR-1200): price on request (時価); frozen items must be ordered in 2-case units (8本).")
    lines.append("- Delivery 1,500 yen applies because merchandise is under 30,000 yen (ex-tax, before any discount). Adding items above 30,000 removes it.")
    lines.append(f"- Valid until 2026-11-04. Delivery requested 2026-10-20 (morning).")
    lines.append("")
    lines.append("### 2.5 Internal checks")
    lines.append("- Each line amount = qty x unit price. Source of each unit price is the current list (01), not 02 or the hidden sheet.")
    lines.append("- Tax recomputed for 8% and 10% separately; delivery added to the 10% base.")
    lines.append("- SE-0901 period checked against the email date (10/5 inside 9/1〜10/15).")
    lines.append("")
    lines.append("### 2.6 Questions that must be asked")
    lines.append("1. 精白米: 9袋 as バラ, or do you want 2 cases + 1 bag, or 3 cases (12 bags)?")
    lines.append("2. 本まぐろ: price on request; 冷凍 needs 2-case units. Do you want 8本 (2 cases)? What is the spec (500g x 4本 per case)?")
    lines.append("3. Company credit and payment terms (new account).")
    lines.append("")

    # Email 2
    lines.append("## 3. Email 2: ホテル青葉 レストラン (existing C-1002, 2026-10-18)")
    lines.append("Customer: C-1002, rank B, zone Z2. Contract price for FD-1001 (2026/4/1〜2027/3/31). Past quote F05 (2026-03-20).")
    lines.append("")
    lines.append("### 3.1 Quotation")
    lines.append(e2_tbl)
    lines.append("")
    lines.append(md_table(["Item", "Amount (yen)"], [
        ["Merchandise 8% base", yen(e2["m8"])],
        ["Merchandise 10% base", yen(e2["m10"])],
        ["Merchandise total (pre-discount)", yen(e2["merch"])],
        ["Volume band", f"{e2['pct']}% (50,000〜99,999)"],
        ["Discount 8% base (55,140 x 2%, floor)", yen(e2["d8"])],
        ["Discount 10% base (7,500 x 2%, floor)", yen(e2["d10"])],
        ["Delivery fee", "0 (merchandise >= 30,000)"],
        ["Taxable base 8% (net)", yen(e2["net8"])],
        ["Taxable base 10% (net)", yen(e2["net10"])],
        ["Consumption tax 8%", yen(e2["tax8"])],
        ["Consumption tax 10%", yen(e2["tax10"])],
        ["Subtotal ex-tax", yen(e2["subtotal"])],
        ["Total incl. tax", yen(e2["total"])],
    ]))
    lines.append("")
    lines.append("### 3.2 Not quoted")
    lines.append(f"- SE-0901 栗あん 特売 x2 cases: sale period 2026/9/1〜2026/10/15 (01 / 価格表 / S{SIDE['SE-0901']}). Email is 2026-10-18, expired. No regular price for SE-0901 exists, so it cannot be ordered. Tell the customer; offer an alternative only after confirmation (e.g. FD-2010 こしあん, B 3,350 per case, not quoted here).")
    lines.append("")
    lines.append("### 3.3 Rules applied / not applied")
    lines.append(md_table(["Rule / data", "Where", "Applied?", "Why"], [
        ["Contract price FD-1001 6,500", f"03 / 個別契約単価 / D{CROW[('C-1002', 6500)]}", "YES", "valid 2026/4/1〜2027/3/31, beats rank B 7,000"],
        ["Expired contract 6,200", f"03 / 個別契約単価 / D{CROW[('C-1002', 6200)]}", "NO", "period 2025/4/1〜2026/3/31 ended"],
        ["Rank B case prices", f"01 / 価格表 / G{fd1002}, G{ROW[('NF-5010','5L')]}, G{ROW[('FD-1010','1.8L')]}, G{ROW[('FR-1100','1kg')]}", "YES (other lines)", "rank B is customer rank in 03 / 得意先マスタ / C5"],
        ["'same as last time' unit prices", "05 / 見積書 / G column", "NO", "2026-03-20 prices predate the 2026/4 revision (FD-1002 4,200 -> current B 4,400)"],
        ["Volume band 2%", f"04 / 取引条件 / A{BAND_ROW[1]}", "YES (applies to contract and rank lines)", "62,640 in 50,000〜99,999"],
        ["Delivery fee", "04 / 配送条件 / F4", "NO", "62,640 >= 30,000"],
        ["Frozen 2-case unit", "01 / 価格表 / note", "OK (2 cases)", "FR-1100 ordered as 2 cases"],
        ["Sale price SE-0901", f"01 / 価格表 / R{SIDE['SE-0901']}", "NO", "period expired on 2026-10-15"],
        ["Old 2025 free-shipping (hidden)", f"04 / 取引条件 / row {HIDDEN_RULE_ROW}", "NO", "expired and hidden"],
    ]))
    lines.append("")
    lines.append("### 3.4 Conditions to tell the customer")
    lines.append("- 栗あん 特売 has ended (10/15). It is not available at the sale price. Ask whether they want another product.")
    lines.append("- Unit prices are current (2026/4 revision), not the March prices. FD-1001 uses the contract price 6,500.")
    lines.append("- Volume discount 2% applies (merchandise 50,000+).")
    lines.append("- Delivery free because merchandise is 30,000+.")
    lines.append("- Valid until 2026-11-17. Delivery requested 2026-10-24 (morning).")
    lines.append("")
    lines.append("### 3.5 Internal checks")
    lines.append("- 'same as last time' quantities (FD-1001 4, NF-5010 3, FD-1002 2) match F05 quantities; prices do not.")
    lines.append("- 5 lines, 2% band recomputed per rate: 8% base 55,140 -> discount 1,102 -> net 54,038 -> tax 4,323; 10% base 7,500 -> discount 150 -> net 7,350 -> tax 735.")
    lines.append("")
    lines.append("### 3.6 Questions that must be asked")
    lines.append("1. 栗あん: do you accept a different product, e.g. こしあん 1kg (FD-2010)?")
    lines.append("2. Confirm 醤油 3 cases and むきえび 2 cases and delivery date 2026-10-24.")
    lines.append("")

    # Email 3
    lines.append("## 4. Email 3: 居酒屋 とんぼ (existing C-1003, 2026-10-30, ambiguous)")
    lines.append("Customer: C-1003, rank C, zone Z1. No firm quotation: quantities unclear, two options to compare. Do not issue a quote; send comparison and questions.")
    lines.append("")
    lines.append("### 4.1 Items")
    lines.append(md_table(["Item", "Problem", "Facts from the data"], [
        ["醤油 FD-1010 (3-4本)", "quantity not fixed; no バラ price", f"Case of 6 only (01 / 価格表 / D{ROW[('FD-1010','1.8L')]} = 6, I empty). 3 or 4 bottles cannot be ordered. Options: 1 case 6本 = 2,900 (C), or 2 cases 12本 = 5,800."],
        ["精白米 FD-1001 (about 10袋)", "compare case vs バラ", f"Options in table below. 10 バラ = 18,000 is the cheapest exact option."],
        ["食用油 FD-1020 (two sizes)", "compare two options; composite key", f"1kg×6本 (row {fd1020_k}) C 4,400 per case; 16.5kg缶 (row {fd1020_c}) C 7,300 per can. Per kg only informational."],
        ["冷凍ほうれん草 FR-1150 2ケース", "終売", f"01 / 価格表 / J{fr1150}: 終売 (2026/10/31で販売終了). Ordering for November is not possible."],
    ]))
    lines.append("")
    lines.append("### 4.2 Options (informational, not a quote)")
    lines.append(e3_tbl)
    lines.append("")
    lines.append(e3_oil_tbl)
    lines.append("")
    lines.append("Provisional scenario for the budget question (醤油 1 case, 米 10 バラ, 油 1 case 1kg×6本, FR-1150 excluded):")
    lines.append(md_table(["Item", "Amount (yen)"], [
        ["Merchandise 8% base", yen(e3["m8"])],
        ["Merchandise total", yen(e3["merch"])],
        ["Delivery fee Z1 (under 30,000)", yen(e3["fee"])],
        ["Tax 8%", yen(e3["tax8"])],
        ["Tax 10% (delivery)", yen(e3["tax10"])],
        ["Total (provisional, not quoted)", yen(e3["total"])],
    ]))
    lines.append("")
    lines.append("### 4.3 Conditions to tell the customer")
    lines.append("- No firm quote until quantity and option are chosen.")
    lines.append("- 醤油 is sold by case only (6本). 3 or 4 bottles is not possible.")
    lines.append("- 精白米: バラ is the cheapest for 10 bags (per-bag 定価). Cases are 4 bags.")
    lines.append("- 食用油: per kg the 16.5kg can is cheaper, but needs usage volume and storage; the quote is per case or can.")
    lines.append("- 冷凍ほうれん草 is 終売 from 2026/10/31: not available for November. Staff will check a replacement.")
    lines.append("- Under 30,000 yen (ex-tax) a delivery fee of 1,000 yen (Z1) applies.")
    lines.append("")
    lines.append("### 4.4 Questions that must be asked")
    lines.append("1. 醤油: 1 case (6本) or 2 cases (12本)?")
    lines.append("2. 精白米: exact number of bags (10? 8?) and バラ or cases?")
    lines.append("3. 食用油: monthly usage, and can you store 16.5kg cans?")
    lines.append("4. FR-1150 is 終売: which replacement, or skip it?")
    lines.append("5. Budget 30,000 yen: keep as target? (the delivery fee applies under 30,000)")
    lines.append("")

    # Past quotes
    lines.append("## 5. Past quotes (checks)")
    lines.append(md_table(["File", "As saved", "Correct", "Note"], [
        [F05, f"total {yen(q05_saved['total'])} (merch {yen(q05_saved['merch'])}, tax8 {yen(q05_saved['tax8'])}, tax10 {yen(q05_saved['tax10'])})",
         f"total {yen(q05_correct['total'])} (merch {yen(q05_correct['merch'])}, tax8 {yen(q05_correct['tax8'])}, tax10 {yen(q05_correct['tax10'])})",
         f"H11 typed 8,000 over formula; 2 x 4,200 = 8,400. Unit prices are pre-revision (2025/4 list and expired contract)."],
        [F06, f"total {yen(q06['total'])} (merch {yen(q06['merch'])}, ship {yen(q06['ship'])}, tax8 {yen(q06['tax8'])}, tax10 {yen(q06['tax10'])})",
         "same", "all formulas; ship 1,000 correct for Z1 under 30,000"],
    ]))
    lines.append("")

    # Traps
    lines.append("## 6. Excel traps planted")
    lines.append("")
    lines.append(md_table(["#", "File", "Sheet", "Cell / range", "Trap", "What a correct reader must do"],
                          [[f"T{i+1:02d}", t[0], t[1], t[2], t[3], t[4]] for i, t in enumerate(traps)]))
    lines.append("")
    lines.append(f"Total traps: {len(traps)}.")
    lines.append("")
    lines.append("Emails: 3 (email 1 new customer, email 2 existing with repeat lines and expired campaign, email 3 ambiguous with two-option comparison).")
    lines.append("")
    return "\n".join(lines), len(traps)


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(os.path.dirname(AK), exist_ok=True)
    build_01(os.path.join(OUT, F01))
    build_02(os.path.join(OUT, F02))
    build_03(os.path.join(OUT, F03))
    build_04(os.path.join(OUT, F04))

    # hidden sheet with last year's list inside 01 (needs a second pass on the same workbook)
    from openpyxl import load_workbook
    wb = load_workbook(os.path.join(OUT, F01))
    ws_old = wb.create_sheet("旧価格_2025")
    write_old_list(ws_old, "2025年版（旧価格・非表示）")
    ws_old.sheet_state = "hidden"
    wb.active = 0
    wb.save(os.path.join(OUT, F01))

    q05_lines = [
        dict(code="FD-1001", name="精白米 国産うるち", spec="5kg袋", qty=4, unit="ケース", price=6200, tax=8),
        dict(code="FD-1002", name="ごま油 業務用", spec="1,650g", qty=2, unit="ケース", price=4200, tax=8, typed=8000),
        dict(code="NF-5010", name="業務用食器用洗剤", spec="5L", qty=3, unit="ケース", price=2500, tax=10),
    ]
    write_quote(os.path.join(OUT, F05), "Q-2026-0312", "2026-03-20", "C-1002", "ホテル青葉 レストラン",
                "業務用食材（定期）", q05_lines, 0)
    q06_lines = [
        dict(code="FD-1010", name="醤油 濃口", spec="1.8L", qty=2, unit="ケース", price=2900, tax=8),
        dict(code="FD-1001", name="精白米 国産うるち", spec="5kg袋", qty=4, unit="バラ", price=1800, tax=8),
        dict(code="NF-5001", name="業務用容器 角丸", spec="500ml 50枚入", qty=1, unit="ケース", price=1600, tax=10),
        dict(code="FR-1100", name="冷凍むきえび", spec="1kg", qty=2, unit="ケース", price=6200, tax=8),
    ]
    write_quote(os.path.join(OUT, F06), "Q-2026-0871", "2026-08-05", "C-1003", "居酒屋 とんぼ",
                "店舗用食材（夏季分）", q06_lines, ZONES["Z1"][1])

    for name, text in EMAILS.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(text)

    ak_text, n_traps = answer_key()
    with open(AK, "w", encoding="utf-8") as f:
        f.write(ak_text)
    print("files:", sorted(os.listdir(OUT)))
    print("traps:", n_traps)


if __name__ == "__main__":
    main()
