# -*- coding: utf-8 -*-
"""Generate the blind test dataset data/raw/realestate_ja/ (Japanese real-estate broker).

Run:  "/home/valtec/Ai agent build/.venv/bin/python" gen_realestate_ja.py
openpyxl writes formulas without cached values; post_cache() injects cached <v> values
for the formula cells listed in CACHE so that some formulas have stored results and others do not.
"""
import datetime as dt
import os
import re
import shutil
import zipfile

from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

ROOT = "/home/valtec/Ai agent build"
OUT = os.path.join(ROOT, "data/raw/realestate_ja")
os.makedirs(OUT, exist_ok=True)

thin = Side(style="thin", color="808080")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
HDR_FILL = PatternFill("solid", fgColor="D9E1F2")
SEC_FILL = PatternFill("solid", fgColor="F2F2F2")
B = Font(bold=True)
STRIKE = Font(strike=True, color="808080")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
VCENTER = Alignment(vertical="center", wrap_text=True)
YEN = "#,##0"
PCT = "0%"
PCT1 = "0.0%"

CACHE = {}  # file -> {sheet_title: {cell: value}}


def cache(fname, ws, cell, value):
    CACHE.setdefault(fname, {}).setdefault(ws.title, {})[cell] = value


def hdr(ws, ref, text):
    c = ws[ref]
    c.value = text
    c.font = B
    c.fill = HDR_FILL
    c.alignment = CENTER
    c.border = BOX
    return c


def boxrange(ws, rng):
    for row in ws[rng]:
        for c in row:
            c.border = BOX


def post_cache(path, sheet_order):
    """Insert cached values for selected formula cells."""
    per = CACHE.get(os.path.basename(path), {})
    if not per:
        return
    tmp = path + ".tmp"
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            m = re.match(r"xl/worksheets/sheet(\d+)\.xml$", item.filename)
            if m:
                title = sheet_order[int(m.group(1)) - 1]
                cells = per.get(title, {})
                xml = data.decode("utf-8")
                for ref, val in cells.items():
                    pat = re.compile(r'(<c r="%s"[^>]*>)<f>(.*?)</f><v\s*/>(</c>)' % ref)
                    pat2 = re.compile(r'(<c r="%s"[^>]*>)<f>(.*?)</f><v>\s*</v>(</c>)' % ref)
                    rep = r"\1<f>\2</f><v>%s</v>\3" % val
                    new, n = pat.subn(rep, xml)
                    if n == 0:
                        new, n = pat2.subn(rep, xml)
                    if n != 1:
                        raise RuntimeError("cache inject failed %s %s %s" % (path, title, ref))
                    xml = new
                data = xml.encode("utf-8")
            zout.writestr(item, data)
    shutil.move(tmp, path)


def save(wb, fname):
    path = os.path.join(OUT, fname)
    wb.save(path)
    post_cache(path, [ws.title for ws in wb.worksheets])
    print("wrote", path)


# =====================================================================
# File A: 物件一覧_2026年10月.xlsx
# =====================================================================
def file_a():
    fname = "物件一覧_2026年10月.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "表紙"
    ws.column_dimensions["A"].width = 4
    ws.column_dimensions["B"].width = 90
    ws["B2"] = "株式会社 東雲（しののめ）リアルティ　横浜港北店"
    ws["B2"].font = Font(bold=True, size=12)
    ws["B4"] = "取扱物件一覧（売買・事業用賃貸）"
    ws["B4"].font = Font(bold=True, size=16)
    ws["B6"] = "2026年10月1日現在"
    ws["B6"].font = Font(size=12)
    ws["B8"] = "【ご利用にあたって】"
    ws["B8"].font = B
    notes = [
        "・売買の販売価格は総額表示です（土地は非課税。売主が事業者の物件は建物部分の消費税を含みます）。",
        "・事業用賃貸の賃料・共益費・駐車場料金はすべて税抜です。別途消費税（10%）を申し受けます。",
        "・価格・賃料は予告なく変更となる場合があります。ご案内・お見積の前に必ず担当者へ最新状況をご確認ください。",
        "・仲介手数料・諸費用・各種サービス料金は別ファイル「手数料・諸費用一覧」を参照してください。",
        "・面積はパンフレット・図面記載値（壁芯）です。登記簿面積とは異なる場合があります。",
        "・1坪＝3.3058㎡で換算しています（坪数は小数第2位まで）。",
    ]
    for i, t in enumerate(notes):
        ws.cell(row=9 + i, column=2, value=t)
    ws["B17"] = "更新履歴"
    ws["B17"].font = B
    hist = [
        ("2026/9/1", "9月版作成（佐々木）"),
        ("2026/9/20", "中古マンション 価格変更反映（大倉山）"),
        ("2026/10/1", "10月版。事業用 賃料改定を反映、新築戸建B号棟 追加"),
    ]
    ws.column_dimensions["C"].width = 50
    for i, (d, t) in enumerate(hist):
        ws.cell(row=18 + i, column=2, value=d)
        ws.cell(row=18 + i, column=3, value=t)
    ws["B22"] = "作成：営業企画課　佐々木／問合せ：内線 204"

    # ---------------- 売買 ----------------
    s = wb.create_sheet("売買")
    widths = dict(A=5, B=10, C=26, D=24, E=10, F=10, G=10, H=11, I=11, J=10, K=10, L=12, M=9, N=34, O=12, P=12)
    for k, v in widths.items():
        s.column_dimensions[k].width = v
    s["A1"] = "売買物件一覧"
    s["A1"].font = Font(bold=True, size=14)
    s["L1"] = "（価格単位：万円）"
    # two-row header
    singles = {"A": "No", "B": "物件コード", "C": "物件名", "D": "所在地", "E": "間取り／種別",
               "H": "築年月", "I": "販売価格", "J": "うち消費税", "K": "坪単価", "L": "取引態様",
               "M": "状況", "N": "備考", "O": "売主希望下限", "P": "社内メモ"}
    for col, t in singles.items():
        s.merge_cells("%s3:%s4" % (col, col))
        hdr(s, "%s3" % col, t)
        s["%s4" % col].border = BOX
    s.merge_cells("F3:G3")
    hdr(s, "F3", "面積（㎡）")
    s["G3"].border = BOX
    hdr(s, "F4", "専有／建物")
    hdr(s, "G4", "土地")

    def sec(row, text):
        s.merge_cells("A%d:N%d" % (row, row))
        c = s["A%d" % row]
        c.value = text
        c.font = B
        c.fill = SEC_FILL

    def put(row, vals):
        for col, v in vals.items():
            c = s["%s%d" % (col, row)]
            c.value = v
            c.border = BOX
            if isinstance(v, (int, float)) and col in "IJO":
                c.number_format = YEN
            if isinstance(v, float) and col in "FG":
                c.number_format = "0.00"

    def tsubo(row, area_col, cached=None):
        # 坪単価（万円/坪）= 価格 / (面積/3.3058) 切捨て
        s["K%d" % row] = "=ROUNDDOWN(I%d/(%s%d/3.3058),0)" % (row, area_col, row)
        s["K%d" % row].border = BOX
        s["K%d" % row].number_format = YEN
        if cached is not None:
            cache(fname, s, "K%d" % row, cached)

    import math

    def tsubo_val(price, area):
        return math.floor(price / (area / 3.3058))

    sec(5, "■ 新築マンション　シノノメ・ザ・テラス綱島（2026年3月竣工）")
    r = 6
    rows_new = [
        (1, "SN-1100", "シノノメ・ザ・テラス綱島 201", "3LDK", 68.20, 5680, 220, "成約済", None, True),
        (2, "SN-1101", "シノノメ・ザ・テラス綱島 301", "3LDK", 70.12, 5980, 240, "販売中", None, False),
        (3, "SN-1102", "シノノメ・ザ・テラス綱島 502", "3LDK", 75.40, 6480, 260, "販売中", None, False),
        (4, "SN-1103", "シノノメ・ザ・テラス綱島 805", "4LDK", 85.03, 7980, 310, "商談中", "角住戸", False),
        (5, "SN-1104", "シノノメ・ザ・テラス綱島 1201", "3LDK", 75.40, "要相談", "—", "販売中", "最上階・ルーフバルコニー付", False),
    ]
    for no, code, name, lay, area, price, tax, st, note, hidden in rows_new:
        put(r, dict(A=no, B=code, C=name, D="横浜市港北区綱島西2丁目", E=lay, F=area, G="—",
                    H="2026年3月", I=price, J=tax, L="売主（当社）", M=st, N=note))
        if isinstance(price, int):
            tsubo(r, "F", tsubo_val(price, area) if code != "SN-1103" else None)
        else:
            s["K%d" % r] = "—"
            s["K%d" % r].border = BOX
        if hidden:
            s.row_dimensions[r].hidden = True
            s["O%d" % r] = 5600
        r += 1
    # SN-1104 comment on price
    s["I10"].comment = Comment("デベロッパーと価格調整中。参考：6,980前後で検討中（社外秘）\n佐々木", "佐々木")
    s["O7"] = 5900
    s["O8"] = 6400
    s["O9"] = 7800
    for rr in (7, 8, 9):
        s["O%d" % rr].number_format = YEN
    r += 1  # blank row 11
    sec(12, "■ 中古マンション")
    r = 13
    # HM-0198 hidden sold row
    put(r, dict(A=6, B="HM-0198", C="ドミール新羽 4階", D="横浜市都筑区新羽町", E="2LDK", F=55.10, G="—",
                H="2003年9月", I=2780, J="—", L="専任媒介", M="成約済", N="9/12 契約"))
    tsubo(r, "F", tsubo_val(2780, 55.10))
    s.row_dimensions[r].hidden = True
    r += 1
    put(r, dict(A=7, B="HM-0205", C="パークヒルズ日吉 6階", D="横浜市港北区日吉本町1丁目", E="2LDK", F=58.33, G="—",
                H="2008年4月", I=3680, J="—", L="一般媒介", M="販売中", N="ペット可（小型犬1匹）", O=3550))
    tsubo(r, "F", tsubo_val(3680, 58.33))
    r += 1
    put(r, dict(A=8, B="HM-0207", C="ライオンズ大倉山 3階", D="横浜市港北区大倉山3丁目", E="3LDK", F=66.10, G="—",
                H="1999年10月", I=3480, J="—", L="専任媒介", M="販売中", N="9/20〜 3,380万円に価格変更", O=3300))
    s["I%d" % r].font = STRIKE
    tsubo(r, "F", tsubo_val(3480, 66.10))  # stale: computed from struck price
    hm0207_row = r
    r += 1
    rt = CellRichText(TextBlock(InlineFont(strike=True), "4,980"), " 4,680")
    put(r, dict(A=9, B="HM-0211", C="グランシティ菊名 9階", D="横浜市港北区篠原北1丁目", E="3LDK", F="72.15", G="—",
                H="2015年2月", J="—", L="専任媒介", M="販売中", N="10/1 価格改定", O=4550))
    s["I%d" % r] = rt
    s["I%d" % r].border = BOX
    s["I%d" % r].alignment = Alignment(horizontal="right")
    s["K%d" % r] = 214
    s["K%d" % r].border = BOX
    r += 1
    put(r, dict(A=10, B="HM-0214", C="綱島ハイツ 2階", D="横浜市港北区綱島東4丁目", E="2DK", F=45.20, G="—",
                H="1982年6月", I=1580, J="—", L="専任媒介", M="販売中", N="旧耐震。現況渡し。※4", O=1450))
    tsubo(r, "F", None)
    r += 1
    r += 1  # blank row
    sec(r, "■ 戸建・土地")
    r += 1
    put(r, dict(A=11, B="KD-0031", C="新吉田町 新築分譲住宅 A号棟", D="横浜市港北区新吉田町", E="4LDK", F=98.54, G=110.20,
                H="2026年8月", I=5490, J=150, L="代理", M="販売中", N="※3", O=5300))
    tsubo(r, "G", tsubo_val(5490, 110.20))
    r += 1
    put(r, dict(A=12, B="KD-0032", C="新吉田町 新築分譲住宅 B号棟", D="横浜市港北区新吉田町", E="4LDK", F=96.88, G=105.75,
                H="2026年8月", I=5290, J=145, L="代理", M="販売中", N="※3", O=5100))
    tsubo(r, "G", tsubo_val(5290, 105.75))
    r += 1
    put(r, dict(A=13, B="TC-0012", C="師岡町 売地", D="横浜市港北区師岡町", E="土地", F="—", G=165.30,
                H="—", I="要相談", J="非課税", K="—", L="一般媒介", M="販売中", N="建築条件なし。古家あり（解体費別途）"))
    r += 1
    tc = r
    for i, (lab, area, price) in enumerate([("A区画", 120.00, 3200), ("B区画", 118.50, 3150), ("一括", 238.50, 6000)]):
        put(r, dict(A=14 + i, B="TC-0015", E="土地 " + lab, F="—", G=area, H="—", I=price, J="非課税",
                    L="専任媒介", M="販売中"))
        tsubo(r, "G", tsubo_val(price, area) if lab != "一括" else None)
        r += 1
    s.merge_cells("C%d:C%d" % (tc, tc + 2))
    s.merge_cells("D%d:D%d" % (tc, tc + 2))
    s.merge_cells("N%d:N%d" % (tc, tc + 2))
    s["C%d" % tc] = "高田西2丁目 売地（全2区画）"
    s["D%d" % tc] = "横浜市港北区高田西2丁目"
    s["N%d" % tc] = "建築条件付（当社指定施工会社）。一括購入の場合は建築条件なし"
    for rr in range(tc, tc + 3):
        for col in "CDN":
            s["%s%d" % (col, rr)].alignment = VCENTER
            s["%s%d" % (col, rr)].border = BOX
    last = r - 1
    r += 1
    foot = [
        "※1 販売価格は総額表示（税込）。「うち消費税」は建物部分の消費税額。個人売主の物件は消費税の課税対象外のため「—」。",
        "※2 坪単価は参考値（万円／坪、小数点以下切捨て）。マンションは専有面積、戸建・土地は土地面積で算出。",
        "※3 A号棟・B号棟を同一名義で同時にご購入の場合、2棟合計から200万円値引き（売主承諾済）。",
        "※4 住宅ローン控除の適用には耐震基準適合証明等が必要。",
        "※ 商談中の物件はご案内前に必ず担当に確認すること。",
        "取引態様が「売主（当社）」の物件は仲介手数料不要です。「代理」の物件も買主様の仲介手数料はかかりません。",
    ]
    for t in foot:
        s["A%d" % r] = t
        r += 1
    s.column_dimensions["O"].hidden = True
    s.column_dimensions["P"].hidden = True
    s["P%d" % hm0207_row] = "売主から更に100万下げOKの内諾あり（9/25）"
    s.freeze_panes = "C5"

    # ---------------- 事業用賃貸 ----------------
    o = wb.create_sheet("事業用賃貸")
    ow = dict(A=5, B=9, C=20, D=7, E=9, F=9, G=11, H=11, I=11, J=13, K=8, L=8, M=12, N=26, O=10, P=3,
              Q=8, R=20, S=16, T=12, U=22)
    for k, v in ow.items():
        o.column_dimensions[k].width = v
    o["A1"] = "事業用賃貸　空室一覧"
    o["A1"].font = Font(bold=True, size=14)
    o["A2"] = "2026年10月1日現在　（金額は税抜）"
    singles = {"A": "No", "B": "区画コード", "C": "ビル名", "D": "階", "E": "面積\n（坪）", "F": "面積\n（㎡）",
               "I": "共益費\n（円/坪）", "J": "月額合計\n（賃料＋共益費）", "K": "敷金\n（ヶ月）", "L": "礼金\n（ヶ月）",
               "M": "入居可能日", "N": "備考", "O": "AD"}
    for col, t in singles.items():
        o.merge_cells("%s4:%s5" % (col, col))
        hdr(o, "%s4" % col, t)
        o["%s5" % col].border = BOX
    o.merge_cells("G4:H4")
    hdr(o, "G4", "賃料（円/坪）")
    o["H4"].border = BOX
    hdr(o, "G5", "〜2026/9/30")
    hdr(o, "H5", "2026/10/1〜")

    offices = [
        # no, code, bldg, floor, tsubo, m2, old, new, kyoeki, shiki, rei, avail, note, ad
        (1, "OF-101", "東雲港北ビル", "3F", 30.25, 100.00, 14000, 14500, 3000, 6, 0, "即入居可", "大倉山駅 徒歩7分", "100%"),
        (2, "OF-102", "東雲港北ビル", "5F", 32.50, 107.43, 14500, 15000, 3000, 6, 0, "2026/11/1", "", "100%"),
        (3, "OF-103", "東雲港北ビル", "1F（店舗）", 28.10, 92.89, "要相談", "要相談", 3500, 10, 1, "即入居可", "飲食不可", "—"),
        (4, "OF-201", "新横浜センタービル", "8F", 55.20, 182.48, 16000, 16000, 4000, 6, 1, "即入居可", "新横浜駅 徒歩4分", "50%"),
        (5, "OF-202", "新横浜センタービル", "10F", "101.40", 335.21, 17500, 18000, 4000, 12, 1, "2026/12/1", "ワンフロア", "50%"),
        (6, "OF-301", "日吉ステーションスクエア", "2F", 18.30, 60.50, 13000, 13000, "込", 4, 0, "即入居可", "共益費込み賃料", "—"),
    ]
    r = 6
    first = {}
    for no, code, bl, fl, ts, m2, old, new, kyo, shi, rei, av, note, ad in offices:
        vals = dict(A=no, B=code, D=fl, E=ts, F=m2, G=old, H=new, I=kyo, K=shi, L=rei, M=av, N=note, O=ad)
        for col, v in vals.items():
            c = o["%s%d" % (col, r)]
            if col == "M" and isinstance(v, str) and v.startswith("2026/"):
                y, m, d = map(int, v.split("/"))
                v = dt.date(y, m, d)
                c.number_format = "yyyy/m/d"
            c.value = v
            c.border = BOX
            if isinstance(v, (int, float)) and col in "GHI":
                c.number_format = YEN
            if isinstance(v, float) and col in "EF":
                c.number_format = "0.00"
        first.setdefault(bl, []).append(r)
        jc = o["J%d" % r]
        jc.border = BOX
        jc.number_format = YEN
        if code == "OF-101":
            jc.value = "=E%d*(H%d+I%d)" % (r, r, r)  # no cached value
        elif code == "OF-102":
            jc.value = 32.5 * (14500 + 3000)  # hand-typed over formula, stale (old rent)
            jc.value = int(jc.value)
        elif code == "OF-103":
            jc.value = "要相談"
        elif code == "OF-301":
            jc.value = "=E%d*H%d" % (r, r)
            cache(fname, o, "J%d" % r, int(round(18.30 * 13000)))
        else:
            jc.value = "=E%d*(H%d+I%d)" % (r, r, r)
            ts_v = float(ts)
            cache(fname, o, "J%d" % r, int(round(ts_v * (new + kyo))))
        r += 1
    for bl, rows in first.items():
        if len(rows) > 1:
            o.merge_cells("C%d:C%d" % (rows[0], rows[-1]))
        o["C%d" % rows[0]] = bl
        for rr in rows:
            o["C%d" % rr].alignment = VCENTER
            o["C%d" % rr].border = BOX
    o["H9"].comment = Comment("オーナー意向により据置。2027年1月に改定予定とのこと（法人営業 山本）", "山本")
    o["B7"].comment = Comment("旧テナント退去 10/31。内装工事後 11/1〜", "井上")
    o.column_dimensions["O"].hidden = True
    r += 1
    foot = [
        "※1 賃料・共益費は税抜です。別途消費税（10%）がかかります。",
        "※2 2026年10月1日付で賃料改定。2026年9月30日までにお申込み済みの案件は改定前賃料を適用します。",
        "※3 敷金・礼金の「ヶ月」は月額賃料（共益費を除く）を基準とします。敷金は非課税。",
        "※ 保証会社の利用必須。初回保証料は月額総賃料の50%〜100%（審査による）。",
        "契約期間は原則2年、更新料は新賃料の1ヶ月分です。",
    ]
    for t in foot:
        o["A%d" % r] = t
        r += 1

    # side table: 駐車場
    o["Q3"] = "【駐車場】"
    o["Q3"].font = B
    for col, t in zip("QRSTU", ["コード", "場所", "区画", "月額（円）", "備考"]):
        o.merge_cells("%s4:%s5" % (col, col))
        hdr(o, "%s4" % col, t)
        o["%s5" % col].border = BOX
    parks = [
        ("PK-01", "東雲港北ビル", "機械式 No.1〜4", 25000, "ハイルーフ不可。空き2台"),
        ("PK-02", "東雲港北ビル", "平置 No.5", 30000, "空き1台"),
        ("PK-03", "新横浜センタービル", "地下自走式", 38000, "空き3台"),
        ("PK-04", "日吉ステーションスクエア", "—", "別途", "敷地内なし（近隣月極をご紹介）"),
    ]
    for i, row in enumerate(parks):
        for col, v in zip("QRSTU", row):
            c = o["%s%d" % (col, 6 + i)]
            c.value = v
            c.border = BOX
            if isinstance(v, int):
                c.number_format = YEN
    o["Q11"] = "※ 駐車場料金は税抜（別途消費税）。保証金なし。"
    o.freeze_panes = "B6"

    save(wb, fname)


# =====================================================================
# File B: 手数料・諸費用一覧.xlsx
# =====================================================================
def file_b():
    fname = "手数料・諸費用一覧.xlsx"
    wb = Workbook()
    s = wb.active
    s.title = "仲介手数料"
    for k, v in dict(A=14, B=13, C=13, D=8, E=10, F=22, G=36, H=3, I=7, J=30, K=12, L=8, M=34).items():
        s.column_dimensions[k].width = v
    s["A1"] = "仲介手数料　料率表"
    s["A1"].font = Font(bold=True, size=14)
    s["A2"] = "2026年4月1日改定"
    for col, t in zip("ABCDEFG", ["取引", "取引価格（円）\n超", "取引価格（円）\n以下", "料率", "加算額（円）", "速算式（税抜）", "備考"]):
        hdr(s, "%s4" % col, t)
    rows = [
        ("売買", 0, 2000000, 0.05, 0, "価格×5%", ""),
        (None, 2000000, 4000000, "4%", 20000, "価格×4%＋2万円", ""),
        (None, 4000000, None, 0.03, 60000, "価格×3%＋6万円", ""),
        (None, "—", 8000000, "—", "—", "30万円（上限）", "※2 低廉な空家等の特例"),
        ("賃貸（居住用）", "—", "—", "1ヶ月", "—", "賃料の1ヶ月分", "貸主・借主から各0.5ヶ月が原則。借主の承諾がある場合は借主から1ヶ月分"),
        ("賃貸（事業用）", "—", "—", "1ヶ月", "—", "賃料（税抜）の1ヶ月分", "借主負担。共益費・駐車場料金は含めない"),
    ]
    for i, row in enumerate(rows):
        rr = 5 + i
        for col, v in zip("ABCDEFG", row):
            c = s["%s%d" % (col, rr)]
            c.value = v
            c.border = BOX
            if isinstance(v, float):
                c.number_format = PCT
            elif isinstance(v, int):
                c.number_format = YEN
            if col == "G":
                c.alignment = Alignment(wrap_text=True)
    s["C7"] = "上限なし"
    s.merge_cells("A5:A8")
    s["A5"].alignment = CENTER
    s["F7"].comment = Comment("例）3,000万円の場合 3,000万×3%＋6万＝96万円（税抜）", "経理 中村")
    foot = [
        "※1 上記金額に別途消費税（10%）がかかります。1円未満は切捨て。",
        "※2 売買価格800万円以下の宅地建物（低廉な空家等）は、現地調査費用等を含め30万円（税抜）を上限として受領できる。事前に依頼者へ説明し合意を得ること。",
        "※3 売買の取引価格は消費税を含まない本体価格とする（建物にかかる消費税を除いて計算）。",
        "※ 当社が売主・代理の物件は買主様の仲介手数料はかかりません。",
        "割引・キャンペーンについては「キャンペーン・顧客条件.xlsx」を参照のこと。担当者判断での値引きは同ファイルの値引き権限の範囲内とする。",
    ]
    for i, t in enumerate(foot):
        s["A%d" % (15 + i)] = t

    # side table: 諸費用
    s["I3"] = "諸費用（当社取扱分）"
    s["I3"].font = B
    for col, t in zip("IJKLM", ["コード", "項目", "金額（税抜）", "単位", "備考"]):
        hdr(s, "%s4" % col, t)
    exp = [
        ("E-01", "売買契約書作成・重要事項説明", 0, "—", "仲介手数料に含む"),
        ("E-02", "住宅ローン事務代行（提携金融機関）", 55000, "1件", "提携：横浜みなと銀行・かもめ信用金庫"),
        ("E-02", "住宅ローン事務代行（上記以外）", 110000, "1件", ""),
        ("E-03", "登記費用（司法書士報酬・登録免許税）", "別途", "—", "司法書士見積による（実費）"),
        ("E-04", "ハウスクリーニング（マンション）", "40,000〜", "1戸", "70㎡まで40,000円。70㎡超は1㎡ごとに600円加算（1㎡未満切上げ）"),
        ("E-05", "賃貸契約事務手数料", 22000, "1契約", "事業用賃貸のみ"),
        ("E-06", "鍵交換", "実費", "1箇所", "目安 25,000円〜"),
        ("E-07", "売却査定書作成", 0, "—", "無料"),
    ]
    for i, row in enumerate(exp):
        for col, v in zip("IJKLM", row):
            c = s["%s%d" % (col, 5 + i)]
            c.value = v
            c.border = BOX
            if isinstance(v, int):
                c.number_format = YEN
            if col == "K" and isinstance(v, str):
                c.alignment = Alignment(horizontal="right")
    s["K9"].comment = Comment("2026/4〜 38,000→40,000に改定", "中村")

    # ---------------- 管理・サービス ----------------
    m = wb.create_sheet("管理・サービス")
    for k, v in dict(A=8, B=30, C=14, D=14, E=14, F=12, G=40).items():
        m.column_dimensions[k].width = v
    m["A1"] = "賃貸管理・売却サポート・オプション　料金表"
    m["A1"].font = Font(bold=True, size=14)
    for col, t in zip("ABCFG", ["コード", "サービス", "条件", "単位", "備考"]):
        m.merge_cells("%s3:%s4" % (col, col))
        hdr(m, "%s3" % col, t)
        m["%s4" % col].border = BOX
    m.merge_cells("D3:E3")
    hdr(m, "D3", "料金（税抜）")
    m["E3"].border = BOX
    hdr(m, "D4", "2025/4/1〜")
    hdr(m, "E4", "2026/11/1〜")

    def msec(r, t):
        m.merge_cells("A%d:G%d" % (r, r))
        m["A%d" % r] = t
        m["A%d" % r].font = B
        m["A%d" % r].fill = SEC_FILL

    def mrow(r, vals):
        for col, v in zip("ABCDEFG", vals):
            c = m["%s%d" % (col, r)]
            c.value = v
            c.border = BOX
            if isinstance(v, float):
                c.number_format = PCT1 if round(v * 1000) % 10 else PCT
            elif isinstance(v, int):
                c.number_format = YEN

    msec(5, "【賃貸管理】")
    mrow(6, ["M-10", "管理委託料", "管理戸数 1〜9戸", 0.05, 0.055, "月額", "月額賃料総額（共益費含む）に対して"])
    mrow(7, ["M-10", "管理委託料", "管理戸数 10〜29戸", "4.5%", "5%", "月額", ""])
    mrow(8, ["M-10", "管理委託料", "管理戸数 30戸以上", 0.04, 0.045, "月額", ""])
    mrow(9, ["M-11", "入居者募集", "—", "賃料の1ヶ月分", "賃料の1ヶ月分", "1回", "広告料含む"])
    mrow(10, ["M-12", "更新事務手数料", "—", 22000, 27500, "1回", ""])
    mrow(11, ["M-13", "退去立会い・精算", "—", 11000, 11000, "1回", ""])
    msec(13, "【売却サポート】")
    mrow(14, ["S-20", "室内撮影・間取り図作成", "—", 30000, 33000, "1物件", "専任媒介契約の場合は無料"])
    mrow(15, ["S-21", "ホームステージング", "—", "要相談", "要相談", "1物件", ""])
    mrow(16, ["S-22", "建物状況調査（インスペクション）", "マンション", 55000, 60000, "1回", ""])
    mrow(17, ["S-22", "建物状況調査（インスペクション）", "戸建", 75000, 80000, "1回", "床下・小屋裏含む"])
    msec(19, "【オプション】")
    mrow(20, ["O-30", "空室巡回", "月1回", 3000, 3500, "1戸/月", ""])
    mrow(21, ["O-31", "家賃保証（サブリース）", "—", "別途", "別途", "—", "審査あり"])
    m["A23"] = "※ 2026年11月1日以降に締結するご契約から改定後料金を適用します。"
    m["A24"] = "※1 M-10の戸数は同一オーナー様の当社管理戸数の合計。"
    m["A25"] = "管理委託料には集金代行・滞納督促・入居者対応（一次受付）を含みます。"

    # ---------------- hidden old price sheet ----------------
    h = wb.create_sheet("旧料金（〜2026.3）")
    h["A1"] = "旧料金表（2026年3月31日まで）　※参照用"
    for col, t in zip("ABCD", ["コード", "項目", "金額（税抜）", "備考"]):
        hdr(h, "%s3" % col, t)
    old = [
        ("E-02", "住宅ローン事務代行（提携金融機関）", 44000, ""),
        ("E-02", "住宅ローン事務代行（上記以外）", 88000, ""),
        ("E-04", "ハウスクリーニング（マンション）", 38000, "一律"),
        ("E-05", "賃貸契約事務手数料", 16500, ""),
        ("S-20", "室内撮影・間取り図作成", 25000, ""),
    ]
    for i, row in enumerate(old):
        for col, v in zip("ABCD", row):
            c = h["%s%d" % (col, 4 + i)]
            c.value = v
            c.border = BOX
            if isinstance(v, int):
                c.number_format = YEN
    for k, v in dict(A=8, B=34, C=14, D=12).items():
        h.column_dimensions[k].width = v
    h.sheet_state = "hidden"
    save(wb, fname)


# =====================================================================
# File C: キャンペーン・顧客条件.xlsx
# =====================================================================
def file_c():
    fname = "キャンペーン・顧客条件.xlsx"
    wb = Workbook()
    s = wb.active
    s.title = "キャンペーン"
    for k, v in dict(A=5, B=26, C=28, D=34, E=13, F=13, G=16, H=10, I=30).items():
        s.column_dimensions[k].width = v
    s["A1"] = "2026年度　販促キャンペーン一覧"
    s["A1"].font = Font(bold=True, size=14)
    s["A2"] = "（2026年10月1日更新）"
    for col, t in zip("ABCDEFGHI", ["No", "施策名", "対象", "特典内容", "開始", "終了", "他施策・顧客区分割引との併用", "担当", "備考"]):
        hdr(s, "%s4" % col, t)
    camps = [
        (1, "春の新生活応援", "居住用賃貸", "仲介手数料 0.5ヶ月分", dt.date(2026, 2, 1), dt.date(2026, 3, 31), "不可", "賃貸課", "終了"),
        (2, "夏のオフィス移転サポート", "事業用賃貸（全区画）", "仲介手数料 50%OFF", dt.date(2026, 6, 1), dt.date(2026, 8, 31), "不可", "法人営業", ""),
        (3, "秋の住み替え応援", "当社で売却＋購入される方 ※1", "購入側の仲介手数料 20%OFF", dt.date(2026, 9, 1), dt.date(2026, 11, 30), "可", "売買課", "売却側の手数料は対象外"),
        (4, "中古マンション クリーニングプレゼント", "当社専任媒介の中古マンション購入", "ハウスクリーニング（E-04）無料", "2026年10月1日", "2026年12月27日", "可", "売買課", "HM-0214は対象外（現況渡しのため）"),
        (5, "新横浜センタービル フリーレント", "OF-201・OF-202", "賃料1ヶ月分無料（共益費は発生）", dt.date(2026, 10, 1), dt.date(2026, 12, 31), "不可", "法人営業", "契約期間3年以上の場合に限る"),
        (6, "新春 新築成約特典", "シノノメ・ザ・テラス綱島", "家具・家電ギフト券 10万円分", dt.date(2027, 1, 9), dt.date(2027, 2, 28), "可", "売買課", ""),
        (7, "ご紹介キャンペーン", "既存のお客様からのご紹介", "紹介者様にQUOカード1万円分", "通年", "—", "可", "全課", "被紹介者の割引ではない"),
    ]
    for i, row in enumerate(camps):
        rr = 5 + i
        for col, v in zip("ABCDEFGHI", row):
            c = s["%s%d" % (col, rr)]
            c.value = v
            c.border = BOX
            if isinstance(v, dt.date):
                c.number_format = "yyyy/m/d"
            c.alignment = Alignment(wrap_text=True, vertical="center")
    s.row_dimensions[5].hidden = True
    s["D7"].comment = Comment("割引は税抜の仲介手数料に対して適用。その後に消費税を計算。", "売買課 小林")
    s["A13"] = "※1 売却の媒介契約（当社）と購入のお申込みが6ヶ月以内であること。売却物件の成約は条件としない。"
    s["A14"] = "※ 期間はお申込み日（購入申込書・賃貸申込書の日付）で判定します。契約日ではありません。"
    s["A15"] = "顧客区分の割引と併用する場合の取扱いは「顧客区分」シートの注記に従ってください。"

    # ---------------- 顧客区分 ----------------
    k = wb.create_sheet("顧客区分")
    for c_, w in dict(A=8, B=14, C=44, D=11, E=11, F=11, G=22, H=26).items():
        k.column_dimensions[c_].width = w
    k["A1"] = "顧客区分と仲介手数料の割引"
    k["A1"].font = Font(bold=True, size=14)
    for col, t in zip("ABCGH", ["区分", "区分名", "適用条件", "確認書類", "備考"]):
        k.merge_cells("%s3:%s4" % (col, col))
        hdr(k, "%s3" % col, t)
        k["%s4" % col].border = BOX
    k.merge_cells("D3:F3")
    hdr(k, "D3", "仲介手数料の割引率")
    k["E3"].border = BOX
    k["F3"].border = BOX
    hdr(k, "D4", "売買")
    hdr(k, "E4", "事業用賃貸")
    hdr(k, "F4", "居住用賃貸")
    cust = [
        ("C0", "一般", "下記以外", 0, 0, 0, "—", ""),
        ("C1", "リピーター", "過去5年以内に当社で売買または賃貸の成約実績がある方（本人）", 0.1, "10%", "5%", "顧客台帳で確認", ""),
        ("C2", "提携法人", "「提携法人」シート記載企業の役員・従業員（本人・配偶者）", 0.15, "対象外", 0.1, "社員証・健康保険証", "提携の有効期間内に限る"),
        ("C3", "社員紹介", "当社社員の紹介（紹介カード持参）", 0.05, 0.05, 0.05, "紹介カード", ""),
        ("C4", "管理オーナー", "当社管理物件のオーナー様", "別途", "別途", "別途", "—", "部長と協議"),
    ]
    for i, row in enumerate(cust):
        rr = 5 + i
        for col, v in zip("ABCDEFGH", row):
            c = k["%s%d" % (col, rr)]
            c.value = v
            c.border = BOX
            if isinstance(v, float):
                c.number_format = PCT
            if col in "DEF":
                c.alignment = Alignment(horizontal="right")
    k["E7"].comment = Comment("2026/4〜 法人契約の事務所・店舗はC2の対象外に変更", "法人営業 山本")
    k["A11"] = "※1 複数の区分に該当する場合は、割引率の高い区分を1つだけ適用（重複不可）。"
    k["A12"] = "※2 キャンペーン（併用可のもの）と併用する場合、割引率は合算し上限20%とする。"
    k["A13"] = "※ 割引は仲介手数料のみ対象。諸費用・管理料・賃料・物件価格は対象外。"

    # ---------------- 提携法人 ----------------
    p = wb.create_sheet("提携法人")
    for c_, w in dict(A=5, B=26, C=10, D=12, E=12, F=12, G=28).items():
        p.column_dimensions[c_].width = w
    p["A1"] = "提携法人一覧（福利厚生提携）"
    p["A1"].font = Font(bold=True, size=14)
    for col, t in zip("ABCDEFG", ["No", "企業名", "提携コード", "提携開始", "有効期限", "窓口", "備考"]):
        hdr(p, "%s3" % col, t)
    part = [
        (1, "株式会社横浜精機", "P-001", dt.date(2023, 4, 1), dt.date(2027, 3, 31), "総務部", ""),
        (2, "港北メディカル株式会社", "P-002", dt.date(2024, 10, 1), dt.date(2026, 9, 30), "人事部", "更新手続き中（10/5 先方へ書類送付）"),
        (3, "東洋ロジテック株式会社", "P-003", dt.date(2025, 7, 1), dt.date(2026, 6, 30), "総務課", "1年ごと自動更新"),
        (4, "みらい総合保険株式会社", "P-004", dt.date(2026, 11, 1), dt.date(2028, 10, 31), "人事部", "新規"),
    ]
    for i, row in enumerate(part):
        for col, v in zip("ABCDEFG", row):
            c = p["%s%d" % (col, 4 + i)]
            c.value = v
            c.border = BOX
            if isinstance(v, dt.date):
                c.number_format = "yyyy/m/d"

    # ---------------- 値引き権限 ----------------
    a = wb.create_sheet("値引き権限")
    for c_, w in dict(A=12, B=30, C=30, D=30).items():
        a.column_dimensions[c_].width = w
    a["A1"] = "値引き決裁権限（仲介手数料）"
    a["A1"].font = Font(bold=True, size=14)
    for col, t in zip("ABCD", ["役職", "仲介手数料の値引き", "物件価格", "備考"]):
        hdr(a, "%s3" % col, t)
    auth = [
        ("担当者", "5%まで", "売主への打診のみ（約束不可）", ""),
        ("店長", "10%まで", "売主への打診のみ", ""),
        ("部長", "20%まで", "—", "キャンペーン・顧客区分割引を含めた合計で判定"),
    ]
    for i, row in enumerate(auth):
        for col, v in zip("ABCD", row):
            c = a["%s%d" % (col, 4 + i)]
            c.value = v
            c.border = BOX
    a["B6"].comment = Comment("20%を超える場合は役員決裁（稟議）", "総務")
    a["A8"] = "顧客区分・キャンペーンの規定割引のみを適用する場合は決裁不要。これに上乗せして値引きする場合は、規定割引を含めた合計の割引率で決裁者を判断する。"
    a["A9"] = "決裁を得た場合は、見積書の備考欄に決裁者と日付を記載すること。"
    save(wb, fname)


# =====================================================================
# File D: 見積書（事業用賃貸）
# =====================================================================
def file_d():
    fname = "見積書_丸栄商事様_20261002.xlsx"
    wb = Workbook()
    s = wb.active
    s.title = "御見積書"
    for k, v in dict(A=5, B=30, C=8, D=7, E=13, F=14, G=36).items():
        s.column_dimensions[k].width = v
    s.merge_cells("A1:G1")
    s["A1"] = "御　見　積　書"
    s["A1"].font = Font(bold=True, size=18)
    s["A1"].alignment = CENTER
    s["A3"] = "丸栄商事株式会社　御中"
    s["A3"].font = Font(bold=True, size=12)
    s["F3"] = "見積No."
    s["G3"] = "Q-2026-1002-01"
    s["F4"] = "発行日"
    s["G4"] = "2026年10月2日"
    s["F5"] = "有効期限"
    s["G5"] = "発行日より30日"
    s["A5"] = "件名：東雲港北ビル 5F（OF-102）賃貸借に係る初期費用"
    s["A6"] = "契約面積：32.50坪（107.43㎡）　入居予定：2026年11月1日"
    s["F7"] = "株式会社 東雲リアルティ 横浜港北店"
    s["F8"] = "法人営業　井上"
    for col, t in zip("ABCDEFG", ["No", "項目", "数量", "単位", "単価（円）", "金額（円）", "備考"]):
        hdr(s, "%s10" % col, t)
    lines = [
        # row, no, item, qty, unit, price, amount(formula or value), note
        (11, 1, "月額賃料", 32.5, "坪", 14500, "=C11*E11", "※1　課税"),
        (12, 2, "共益費", 32.5, "坪", 3000, "=C12*E12", "課税"),
        (13, None, "月額合計", None, None, None, "=F11+F12", ""),
    ]
    for r, no, item, q, u, pr, am, note in lines:
        for col, v in zip("ABCDEFG", [no, item, q, u, pr, am, note]):
            c = s["%s%d" % (col, r)]
            c.value = v
            c.border = BOX
            if col in "EF":
                c.number_format = YEN
    cache(fname, s, "F11", 471250)
    cache(fname, s, "F12", 97500)
    cache(fname, s, "F13", 568750)
    s["B13"].font = B
    s.merge_cells("A14:G14")
    s["A14"] = "【ご契約時費用】"
    s["A14"].font = B
    s["A14"].fill = SEC_FILL
    lines2 = [
        (15, 3, "敷金", 6, "ヶ月", "=F11", "=C15*E15", "非課税　※2"),
        (16, 4, "礼金", 0, "ヶ月", "=F11", "=C16*E16", "なし"),
        (17, 5, "前家賃（2026年11月分）", 1, "ヶ月", "=F13", "=C17*E17", "課税"),
        (18, 6, "仲介手数料", 1, "ヶ月", "=F13", "=C18*E18", "課税"),
        (19, 7, "賃貸契約事務手数料", 1, "件", 22000, "=C19*E19", "課税"),
        (20, 8, "保証会社 初回保証料", None, None, None, "別途", "審査結果により月額総賃料の50〜100%"),
        (21, 9, "鍵交換", 1, "箇所", "実費", "別途", "※3"),
    ]
    for r, no, item, q, u, pr, am, note in lines2:
        for col, v in zip("ABCDEFG", [no, item, q, u, pr, am, note]):
            c = s["%s%d" % (col, r)]
            c.value = v
            c.border = BOX
            if col in "EF":
                c.number_format = YEN
    for ref, v in [("E15", 471250), ("F15", 2827500), ("E16", 471250), ("F16", 0), ("E17", 568750),
                   ("F17", 568750), ("E18", 568750), ("F18", 568750), ("F19", 22000)]:
        cache(fname, s, ref, v)
    tot = [
        (23, "課税対象 小計", "=F17+F18+F19", 1159500),
        (24, "消費税（10%）", "=ROUNDDOWN(F23*0.1,0)", 115950),
        (25, "非課税 小計（敷金）", "=F15+F16", 2827500),
        (26, "ご契約時費用 合計", "=F23+F24+F25", 4102950),
    ]
    for r, lab, f, v in tot:
        s.merge_cells("B%d:E%d" % (r, r))
        s["B%d" % r] = lab
        s["B%d" % r].font = B
        s["B%d" % r].alignment = Alignment(horizontal="right")
        s["F%d" % r] = f
        s["F%d" % r].number_format = YEN
        s["F%d" % r].border = BOX
        cache(fname, s, "F%d" % r, v)
    s["F26"].font = Font(bold=True, size=12)
    s["A28"] = "※1 2026年9月28日にお申込みをいただいているため、改定前賃料（14,500円/坪）にて算出しております。"
    s["A29"] = "※2 敷金は月額賃料（共益費除く）の6ヶ月分です。"
    s["A30"] = "※3 鍵交換費用は実費にて別途ご請求いたします。"
    s["A31"] = "単価・料率は「物件一覧_2026年10月.xlsx」「手数料・諸費用一覧.xlsx」に基づきます。"
    s["A32"] = "本見積は概算です。日割賃料が発生する場合は別途精算となります。"
    save(wb, fname)


# =====================================================================
# File E: 資金計画（概算）売買
# =====================================================================
def file_e():
    fname = "資金計画書_田中様_HM-0207.xlsx"
    wb = Workbook()
    s = wb.active
    s.title = "資金計画"
    for k, v in dict(A=4, B=30, C=15, D=34, E=3, F=22, G=15, H=20).items():
        s.column_dimensions[k].width = v
    s["B1"] = "資金計画書（概算）"
    s["B1"].font = Font(bold=True, size=16)
    s["B3"] = "田中 一郎 様"
    s["B3"].font = Font(bold=True, size=12)
    s["F3"] = "作成日"
    s["G3"] = dt.date(2026, 9, 28)
    s["G3"].number_format = 'yyyy"年"m"月"d"日"'
    s["F4"] = "担当"
    s["G4"] = "売買課 小林"
    s["B5"] = "物件：ライオンズ大倉山 3階（HM-0207）／3LDK・66.10㎡"
    # left block
    for col, t in zip("BCD", ["項目", "金額（円）", "備考"]):
        hdr(s, "%s7" % col, t)
    left = [
        (8, "物件価格", 34800000, "売主：個人（消費税なし）"),
        (9, "仲介手数料（税抜）", "=ROUNDDOWN(C8*3%+60000,0)", "売買価格×3%＋6万円"),
        (10, "住宅ローン事務代行（E-02）", 55000, "提携金融機関（横浜みなと銀行）利用"),
        (11, "消費税（上記2項目）", "=ROUNDDOWN((C9+C10)*0.1,0)", ""),
        (12, "ハウスクリーニング（E-04）", 0, "10/1以降のお申込みでキャンペーン適用（無料）の予定"),
        (13, "登記費用", "別途", "司法書士見積後に確定（目安 30〜40万円）"),
        (14, "印紙税（売買契約書）", 10000, "軽減税率適用"),
        (15, "諸費用 小計", "=SUM(C9:C14)", ""),
        (16, "総額", "=C8+C15", ""),
    ]
    for r, lab, v, note in left:
        for col, val in zip("BCD", [lab, v, note]):
            c = s["%s%d" % (col, r)]
            c.value = val
            c.border = BOX
            if col == "C":
                c.number_format = YEN
    cache(fname, s, "C9", 1104000)
    cache(fname, s, "C11", 115900)
    # C15: hand-typed rounded value over the SUM formula column
    s["C15"] = 1300000
    s["D15"] = "約130万円（登記費用除く）"
    # C16 formula without cached value
    s["B15"].font = B
    s["B16"].font = B
    # right block: 資金計画
    for col, t in zip("FGH", ["資金計画", "金額（円）", "備考"]):
        hdr(s, "%s7" % col, t)
    right = [
        (8, "自己資金", 5000000, ""),
        (9, "借入希望額", "=C16-G8", ""),
        (10, "借入金利（変動）", "0.625%", "2026年9月 店頭表示"),
        (11, "返済期間", "35年", ""),
        (12, "毎月返済額（参考）", "=ROUND(PMT(0.00625/12,420,-G9),0)", "元利均等・ボーナス返済なし"),
    ]
    for r, lab, v, note in right:
        for col, val in zip("FGH", [lab, v, note]):
            c = s["%s%d" % (col, r)]
            c.value = val
            c.border = BOX
            if col == "G":
                c.number_format = YEN
    s["G10"].alignment = Alignment(horizontal="right")
    s["C8"].comment = Comment("9/28 田中様と内見時の価格で作成", "小林")
    s["B18"] = "※ 本書は概算です。金額は作成日時点のものであり、変更となる場合があります。"
    s["B19"] = "※ 諸費用の単価は「手数料・諸費用一覧」（2026年4月改定）によります。"
    s["B20"] = "固定資産税・管理費等の清算金は引渡日で日割り精算となります（本書には含みません）。"
    save(wb, fname)


EMAIL1 = """From: 森田 健太 <k.morita@yokohama-seiki.co.jp>
To: 東雲リアルティ 横浜港北店 <kohoku@shinonome-realty.jp>
Date: Wed, 14 Oct 2026 19:42:10 +0900
Subject: グランシティ菊名 9階のお見積りのお願い

東雲リアルティ 横浜港北店
売買ご担当者様

いつもお世話になっております。
株式会社横浜精機 生産技術部の森田と申します。
弊社の福利厚生（提携法人割引）の案内を見てご連絡いたしました。

先週末に内見させていただいた「グランシティ菊名 9階」（物件コード HM-0211）の
購入を前向きに検討しております。
申込みの前に、御社にお支払いする費用の見積りをいただけますでしょうか。

・物件価格
・仲介手数料（提携法人の割引がある場合は適用後の金額で）
・住宅ローン事務代行（御社提携の横浜みなと銀行で借入予定です）
・ハウスクリーニング（お願いしたいです）

登記費用は司法書士の先生から別途見積りをもらう予定ですので不要です。
消費税込みの合計もあわせてお知らせください。

申込みは今週中（10/17頃）を予定しています。
社員証のコピーが必要であればお送りします。

よろしくお願いいたします。

----
森田 健太
株式会社横浜精機 生産技術部
TEL 045-000-1234
"""

EMAIL2 = """From: 大西 <onishi@bayside-design.jp>
To: kohoku@shinonome-realty.jp
Date: Tue, 13 Oct 2026 10:05:33 +0900
Subject: 事務所を探しています

お世話になります。
合同会社ベイサイドデザインの大西です。

スタッフが増えてきたので、年内くらいに事務所の移転を考えています。
広さは30坪くらい（もう少し広くても可）、新横浜か大倉山あたりが希望です。
車を1台置けるとありがたいです。

予算は月60万円くらいまでで考えています。
最初にかかる費用もざっくり教えてください。

あと、夏にやっていたオフィス移転の手数料半額のキャンペーンは
まだ使えますか？
御社の田村さんにも以前ご紹介いただいたことがあるので、
何か割引があれば教えてください。

候補があればいくつか見積りをいただけると助かります。

大西
"""


def emails():
    for name, body in [("メール_20261014_横浜精機_森田様.txt", EMAIL1), ("メール_20261013_ベイサイドデザイン_大西様.txt", EMAIL2)]:
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(body)
        print("wrote", name)


if __name__ == "__main__":
    file_a()
    file_b()
    file_c()
    file_d()
    file_e()
    emails()
