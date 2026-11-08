#!/usr/bin/env python3
"""Blind test set generator: renovation_ja (fictional interior renovation contractor).

Writes 6 xlsx files and 3 email txt files to OUT, then prints the expected
quotation figures computed from the same unit data (used for the answer key).
"""
import os
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Font, Alignment

OUT = "/home/valtec/Ai agent build/data/raw/renovation_ja"
os.makedirs(OUT, exist_ok=True)

BOLD = Font(bold=True)
TITLE = Font(bold=True, size=14)
SMALL = Font(size=10)
STRIKE = Font(strike=True, color="888888")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
WRAP = Alignment(wrap_text=True, vertical="top")
YEN = "#,##0"
PCT = "0%"
AUTHOR = "積算担当"


def put(ws, r, c, v, font=None, align=None, fmt=None, cmt=None):
    cell = ws.cell(row=r, column=c, value=v)
    if font is not None:
        cell.font = font
    if align is not None:
        cell.alignment = align
    if fmt:
        cell.number_format = fmt
    if cmt:
        cell.comment = Comment(cmt, AUTHOR)
    return cell


def title(ws, r, c1, c2, text, font=TITLE):
    ws.merge_cells(start_row=r, start_column=c1, end_row=r, end_column=c2)
    put(ws, r, c1, text, font, CENTER)


def hdr2(ws, r, c, text):
    """Header cell merged over two rows (r, r+1)."""
    ws.merge_cells(start_row=r, start_column=c, end_row=r + 1, end_column=c)
    put(ws, r, c, text, BOLD, CENTER)


def I(code, name, unit, grade, p26, p25, cmt=None, hidden=False):
    return ("item", code, name, unit, grade, p26, p25, cmt, hidden)


def S(text):
    return ("sec", text)


BLANK = ("blank",)

# ---------------------------------------------------------------- unit data
MAT_ROWS = [
    S("【内装】"),
    I("M-101", "フロアタイル(ビニル系)", "m²", "標準", 4200, 4000),
    I("M-101", "フロアタイル(ビニル系)", "m²", "上位", 6800, 6500,
      "2026-04改定で上位のみ値上げ。見積は必ずこの列(E)を使う。"),
    I("M-102", "複合フローリング", "m²", "標準", 7500, 7100),
    I("M-102", "複合フローリング", "m²", "上位", 11000, 10500),
    BLANK,
    I("M-201", "ビニルクロス", "m²", "標準", 1300, 1200),
    I("M-201", "ビニルクロス", "m²", "上位", 2100, 1950),
    I("M-202", "EP塗装", "m²", "標準", 1800, 1700),
    I("M-202", "EP塗装", "m²", "上位", 2600, 2500),
    BLANK,
    S("【電気】"),
    I("M-301", "LEDダウンライト(埋込)", "箇所", "標準", 9500, 9000),
    I("M-301", "LEDダウンライト(埋込)", "箇所", "上位", 14800, 14000),
    I("M-302", "LEDベースライト", "箇所", "標準", 12000, 11500),
    I("M-302", "LEDベースライト", "箇所", "上位", "要現地調査", "要現地調査"),
    BLANK,
    S("【造作・その他】"),
    I("M-401", "幅木(塩ビ)", "m", "標準", 650, 600),
    I("M-401", "幅木(塩ビ)", "m", "上位", 900, 850),
    I("M-402", "配管化粧カバー", "m", "標準", 1100, 1000),
    I("M-402", "配管化粧カバー", "m", "上位", "材工共 別途", "材工共 別途"),
    BLANK,
    S("【廃棄】"),
    I("M-501", "産廃処分(撤去材)", "m³", "-", 22000, 20000,
      "産廃は最低料金あり（労務・諸経費ファイル参照）。"),
    I("M-103", "フロアタイル(廃番)", "m²", "標準", 3800, 3600, None, True),
]

RULES = [
    ("R-01", "単価", "見積日が適用期間内の材料単価表(2026年度改定版)を使う。",
     "2025年度版・非表示シート・取消線の旧単価は使わない。", "有効"),
    ("R-02", "単価", "等級(標準/上位)はコード+等級の組で引く。",
     "上位の単価が文字列の品目は、標準で代用せず要確認。", "有効"),
    ("R-03", "単価", "単価が文字列(「要現地調査」「材工共 別途」)の品目は合計に含めない。",
     "見積書には「別途・現地調査後に見積」と明記する。", "有効"),
    ("R-04", "労務", "人工単価は作業時間帯で選ぶ。通常=平日日中、夜間=18:00〜翌5:00の作業、休日=日曜・祝日。",
     "2026年度から適用。", "有効"),
    ("R-05", "労務", "夜間割増は通常単価×1.25、休日割増は通常単価×1.35。",
     "夜間と休日が重なる場合は休日割増のみ(重複させない)。", "有効"),
    ("R-06", "労務", "割増は労務費にのみかける。材料費・産廃費にはかけない。",
     "—", "有効"),
    ("R-07", "諸経費", "現場管理費は直接工事費の5%、諸経費は直接工事費の8%。",
     "両方とも直接工事費が基準。互いに掛け合わせない。遠方割増も直接工事費が基準。", "有効"),
    ("R-08", "端数", "税抜の確定合計は1,000円未満を切り捨てる(四捨五入しない)。",
     "切捨て後の金額に消費税をかける。", "有効"),
    ("R-09", "税", "消費税は10%。税抜確定額×10%を税額とし、税込合計を表示する。",
     "—", "有効"),
    ("R-10", "小口", "直接工事費が300,000円未満の場合、直接工事費を300,000円として計算する。",
     "差額は「小口工事調整」として明示する。", "有効"),
    ("R-11", "産廃", "産廃処分費=撤去量(m³)×単価。",
     "最低料金25,000円。下回る場合は25,000円。", "有効"),
    ("R-12", "遠方", "遠方割増は本社(東京都大田区)からの直線距離の帯で率を選び、直接工事費に乗じる。",
     "境界値(50km・150km・300km)の扱いは帯表の定義に従う。300km超は要相談。", "有効"),
    ("R-13", "値引き", "値引きは営業部長の承認がある場合のみ行う。",
     "過去案件の値引きは自動では引き継がない。", "有効"),
    ("R-14", "過去見積", "過去見積は数量・等級の参考にしてよい。合計・単価はコピーしない。",
     "単価は必ず現行版(R-01)から引き直す。", "有効"),
    ("R-15", "現調", "現場状況で数量が確定しない品目は見積外とし、現地調査の質問を出す。",
     "—", "有効"),
    ("R-16", "諸経費(旧)", "諸経費率は10%とする。",
     "2026-04-01以降は適用しない。", "廃止"),
    ("R-17", "割引", "大型案件割引: 工事小計5,000,000円以上は3%引き。",
     "2026年度中止。適用しない。", "廃止"),
    ("R-18", "運用", "見積は担当者が作成し、営業部長の承認後に送付する。",
     "社内チェック: 単価版、等級、割増、端数、合計の再計算。", "有効"),
]

# ---------------------------------------------------------------- builders


def write_items(ws, rows, r):
    for row in rows:
        if row == BLANK:
            r += 1
            continue
        if row[0] == "sec":
            put(ws, r, 1, row[1], BOLD)
            r += 1
            continue
        _, code, name, unit, grade, p26, p25, cmt, hidden = row
        put(ws, r, 1, code)
        put(ws, r, 2, name)
        put(ws, r, 3, unit)
        put(ws, r, 4, grade)
        put(ws, r, 5, p26, fmt=YEN if isinstance(p26, int) else None, cmt=cmt)
        put(ws, r, 6, p25, STRIKE, fmt=YEN if isinstance(p25, int) else None)
        if hidden:
            ws.row_dimensions[r].hidden = True
        r += 1
    return r


def build_materials_current():
    wb = Workbook()
    ws = wb.active
    ws.title = "材料単価"
    title(ws, 1, 1, 7, "材料単価表（2026年度改定）")
    title(ws, 2, 1, 7, "適用期間: 2026-04-01 〜 2027-03-31　単価は税抜・円", SMALL)
    for c, t in [(1, "コード"), (2, "品名"), (3, "単位"), (4, "等級"), (7, "備考")]:
        hdr2(ws, 4, c, t)
    ws.merge_cells("E4:F4")
    put(ws, 4, 5, "単価(税抜・円)", BOLD, CENTER)
    put(ws, 5, 5, "2026-04〜(現行)", BOLD, CENTER)
    put(ws, 5, 6, "2025 旧単価", BOLD, CENTER)
    end = write_items(ws, MAT_ROWS, 6)
    put(ws, end + 1, 1, "※ 単価は税抜・円。見積日に有効な版の単価を使うこと。")
    put(ws, end + 2, 1, "※ 取消線の旧単価は2026-04-01以降は使用しない。")
    put(ws, end + 3, 1, "※ 上位の「要現地調査」「材工共 別途」は数字ではなく文字。現地確認後に別途見積。")
    # right-hand table: how to count quantities (side by side with the price table)
    hdr2(ws, 4, 8, "コード")
    hdr2(ws, 4, 9, "数量の数え方")
    notes = [
        ("M-101", "床面積(m²)。造作・開口部は含めない"),
        ("M-201", "壁面積(m²)。開口部を除く"),
        ("M-301", "器具の箇所数"),
        ("M-401", "長さ(m)。出入口分を除く"),
        ("M-501", "撤去量(m³)=床撤去面積×0.005m+壁撤去面積×0.001m"),
    ]
    for i, (a, b) in enumerate(notes):
        put(ws, 6 + i, 8, a)
        put(ws, 6 + i, 9, b)
    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["E"].width = 16
    ws.column_dimensions["F"].width = 16
    ws.column_dimensions["G"].width = 30
    ws.column_dimensions["I"].width = 40
    # hidden sheet with an old working note (must not be used)
    ws2 = wb.create_sheet("作業メモ")
    put(ws2, 1, 1, "2025年度の単価を控えとして残している。現在は使わない。")
    put(ws2, 2, 1, "M-102 上位 10,500 / M-301 上位 14,000 / M-501 20,000")
    ws2.sheet_state = "hidden"
    wb.save(os.path.join(OUT, "材料単価表_2026改定.xlsx"))


def build_materials_old():
    wb = Workbook()
    ws = wb.active
    ws.title = "材料単価"
    title(ws, 1, 1, 5, "材料単価表（2025年度）")
    title(ws, 2, 1, 5, "適用期間: 2025-04-01 〜 2026-03-31　※2026-04-01以降は使用しない", SMALL)
    for c, t in enumerate(["コード", "品名", "単位", "等級", "単価(税抜・円)"], 1):
        put(ws, 4, c, t, BOLD, CENTER)
    r = 5
    for row in MAT_ROWS:
        if row == BLANK or row[0] == "sec":
            continue
        _, code, name, unit, grade, p26, p25, cmt, hidden = row
        for c, v in enumerate([code, name, unit, grade, p25], 1):
            put(ws, r, c, v, fmt=YEN if c == 5 and isinstance(v, int) else None)
        r += 1
    ws.column_dimensions["B"].width = 26
    wb.save(os.path.join(OUT, "材料単価表_2025.xlsx"))


def build_labor():
    wb = Workbook()
    ws = wb.active
    ws.title = "労務・諸経費"
    title(ws, 1, 1, 3, "労務単価・諸経費率（見積用）")
    title(ws, 2, 1, 3, "適用: 2026-04-01 〜　税抜・円", SMALL)
    put(ws, 4, 1, "【1】人工単価（1人工＝8時間）", BOLD)
    hdr2(ws, 5, 1, "工種")
    ws.merge_cells("B5:D5")
    put(ws, 5, 2, "単価(円/人工)", BOLD, CENTER)
    put(ws, 6, 2, "通常(平日日中)", BOLD, CENTER)
    put(ws, 6, 3, "夜間(+25%)", BOLD, CENTER,
        cmt="夜間: 18:00〜翌5:00に作業した人工。通常単価×1.25で算出済み。")
    put(ws, 6, 4, "休日(+35%)", BOLD, CENTER)
    labor = [("大工", 28000, 35000, 37800), ("電気", 30000, 37500, 40500), ("塗装", 26000, 32500, 35100)]
    for i, (t, n, y, h) in enumerate(labor):
        put(ws, 7 + i, 1, t)
        put(ws, 7 + i, 2, n, fmt=YEN)
        put(ws, 7 + i, 3, y, fmt=YEN)
        put(ws, 7 + i, 4, h, fmt=YEN)
    put(ws, 11, 1, "【2】諸経費・その他", BOLD)
    for c, t in enumerate(["項目", "率・金額", "基準・備考"], 1):
        put(ws, 12, c, t, BOLD, CENTER)
    rows2 = [
        ("現場管理費", 0.05, PCT, "直接工事費に対する率"),
        ("諸経費", 0.08, PCT, "直接工事費に対する率（現場管理費は含めない）"),
        ("消費税", 0.10, PCT, "税抜確定額に対する率"),
        ("産廃処分 最低料金", 25000, YEN, "円/件。撤去量×単価がこれを下回る場合はこの額"),
        ("小口工事 基準額", 300000, YEN, "直接工事費がこの額未満の場合、この額として計算"),
        ("端数処理単位", 1000, YEN, "税抜合計の切捨て単位（見積作成基準 R-08）"),
    ]
    for i, (a, v, f, n) in enumerate(rows2):
        put(ws, 13 + i, 1, a)
        put(ws, 13 + i, 2, v, fmt=f,
            cmt="2026年度から8%。2025年度は10%。" if a == "諸経費" else None)
        put(ws, 13 + i, 3, n)
    put(ws, 20, 1, "※ 夜間・休日の区分は見積作成基準 R-04 / R-05 による。")
    put(ws, 21, 1, "※ 人工数は1人工=8時間。端数の人工は0.5人工単位で計上。")
    # right-hand table: distance bands (side by side)
    put(ws, 4, 6, "【3】遠方割増（本社: 東京都大田区 からの直線距離）", BOLD)
    hdr2(ws, 5, 6, "距離帯(km)")
    ws.merge_cells("G5:H5")
    put(ws, 5, 7, "割増", BOLD, CENTER)
    put(ws, 6, 7, "割増率", BOLD, CENTER)
    put(ws, 6, 8, "備考", BOLD, CENTER)
    bands = [("0〜50", 0, ""), ("50超〜150", 0.03, ""), ("150超〜300", 0.06, ""), ("300超", 0.10, "要相談")]
    for i, (b, p, n) in enumerate(bands):
        put(ws, 7 + i, 6, b)
        put(ws, 7 + i, 7, p, fmt=PCT)
        put(ws, 7 + i, 8, n)
    put(ws, 12, 6, "※ 割増率は直接工事費に乗じる（見積作成基準 R-12）。")
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 40
    ws.column_dimensions["F"].width = 16
    ws.column_dimensions["H"].width = 14
    wb.save(os.path.join(OUT, "労務単価・諸経費.xlsx"))


def build_rules():
    wb = Workbook()
    ws = wb.active
    ws.title = "見積基準"
    title(ws, 1, 1, 5, "見積作成基準（2026年度）")
    title(ws, 2, 1, 5, "改定日 2026-04-01　承認: 営業部", SMALL)
    for c, t in enumerate(["ID", "区分", "ルール", "適用条件・備考", "状態"], 1):
        put(ws, 4, c, t, BOLD, CENTER)
    r = 5
    for row in RULES:
        for c, v in enumerate(row, 1):
            cmt = None
            if row[0] == "R-08" and c == 3:
                cmt = "端数処理の改定: 2026-04-01から1,000円単位(旧: 1円単位)。"
            put(ws, r, c, v, align=WRAP, cmt=cmt)
        if row[0] == "R-16":
            ws.row_dimensions[r].hidden = True
        r += 1
    put(ws, r + 1, 1, "※ 「廃止」の行は参照用。適用しない。")
    put(ws, r + 2, 1, "※ 営業部長の承認なしに値引きを出さないこと。")
    ws.column_dimensions["A"].width = 8
    ws.column_dimensions["B"].width = 12
    ws.column_dimensions["C"].width = 50
    ws.column_dimensions["D"].width = 50
    ws.column_dimensions["E"].width = 8
    wb.save(os.path.join(OUT, "見積作成基準.xlsx"))


def build_customers():
    wb = Workbook()
    ws = wb.active
    ws.title = "顧客一覧"
    title(ws, 1, 1, 11, "顧客・過去案件一覧（2026-10-01 時点）")
    for c, t in enumerate(["顧客ID", "顧客名", "業種", "担当", "最終取引日"], 1):
        put(ws, 4, c, t, BOLD, CENTER)
    put(ws, 4, 6, "与信区分", BOLD, CENTER)
    ws.column_dimensions["F"].hidden = True
    put(ws, 5, 1, "C-021"); put(ws, 5, 2, "ホシノフードサービス株式会社"); put(ws, 5, 3, "飲食(店舗運営)")
    put(ws, 5, 4, "中村"); put(ws, 5, 5, "2025-11-12"); put(ws, 5, 6, "A")
    put(ws, 6, 1, "C-033"); put(ws, 6, 2, "やまぶき歯科クリニック"); put(ws, 6, 3, "医療")
    put(ws, 6, 4, "高橋"); put(ws, 6, 5, "2024-06-20"); put(ws, 6, 6, "A")
    put(ws, 7, 1, "C-040"); put(ws, 7, 2, "株式会社ハルカ設計"); put(ws, 7, 3, "設計事務所")
    put(ws, 7, 4, "山下"); put(ws, 7, 5, "2026-01-15"); put(ws, 7, 6, "要確認")
    put(ws, 9, 1, "【2026年 新規】", BOLD)
    put(ws, 10, 1, "C-047"); put(ws, 10, 2, "株式会社青葉ベーカリー"); put(ws, 10, 3, "飲食(製造小売)")
    put(ws, 10, 4, "中村"); put(ws, 10, 5, "2026-06-02"); put(ws, 10, 6, "B")
    put(ws, 12, 1, "※ 2026年3月以前の案件番号は旧システム由来。")
    put(ws, 13, 1, "※ 取引停止中の顧客は含めていない。")
    # right-hand table: projects, side by side
    for c, t in enumerate(["案件ID", "顧客ID", "工事名", "見積書ファイル"], 8):
        put(ws, 4, c, t, BOLD, CENTER)
    put(ws, 5, 8, "P-2024-008"); put(ws, 5, 9, "C-033"); put(ws, 5, 10, "受付・待合 改修")
    put(ws, 5, 11, "(旧システム・ファイルなし)")
    put(ws, 6, 8, "P-2025-031"); put(ws, 6, 9, "C-021"); put(ws, 6, 10, "渋谷店 内装リニューアル")
    put(ws, 6, 11, "見積書_過去_2025-11.xlsx")
    put(ws, 7, 8, "P-2026-012"); put(ws, 7, 9, "C-047"); put(ws, 7, 10, "本店 厨房周り(電気)")
    put(ws, 7, 11, "(未提出)")
    for col, w in {"A": 9, "B": 30, "C": 16, "D": 8, "E": 12, "H": 12, "I": 9, "J": 22, "K": 30}.items():
        ws.column_dimensions[col].width = w
    wb.save(os.path.join(OUT, "顧客・過去案件一覧.xlsx"))


def build_past_quote():
    wb = Workbook()
    ws = wb.active
    ws.title = "見積書"
    title(ws, 1, 1, 8, "御　見　積　書", Font(bold=True, size=16))
    put(ws, 3, 1, "株式会社ホシノフードサービス　御中", BOLD)
    put(ws, 4, 1, "工事名: 渋谷店 内装リニューアル")
    put(ws, 5, 1, "見積No: Q-2025-1112　見積日: 2025-11-12　有効期限: 2025-12-31")
    put(ws, 3, 5, "株式会社 桜川内装工房")
    put(ws, 4, 5, "東京都大田区南蒲田○-○-○")
    put(ws, 5, 5, "工事部 中村　TEL 03-0000-0000")
    ws.merge_cells("A7:H7")
    put(ws, 7, 1, "明細（税抜・円）", BOLD, CENTER)
    for c, t in enumerate(["工種", "項目コード", "品名", "等級", "数量", "単位", "単価", "金額"], 1):
        put(ws, 8, c, t, BOLD, CENTER)
    blocks = [
        ("【内装】", [("内装", "M-102", "複合フローリング", "上位", 28.0, "m²", 10500),
                    ("内装", "M-401", "幅木(塩ビ)", "標準", 22.0, "m", 600)]),
        ("【電気】", [("電気", "M-301", "LEDダウンライト(埋込)", "上位", 8, "箇所", 14000)]),
        ("【塗装】", [("塗装", "M-202", "EP塗装", "標準", 60.0, "m²", 1700)]),
        ("【労務】", [("労務", "L-大工", "大工 人工(通常)", "-", 5.0, "人工", 27000),
                    ("労務", "L-電気", "電気 人工(通常)", "-", 1.5, "人工", 29000),
                    ("労務", "L-塗装", "塗装 人工(通常)", "-", 2.0, "人工", 25000)]),
        ("【廃棄】", [("廃棄", "M-501", "産廃処分(撤去材)", "-", 0.8, "m³", 20000)]),
    ]
    r = 9
    sub_rows = []
    for sec, lines in blocks:
        put(ws, r, 1, sec, BOLD)
        r += 1
        first = r
        for (cat, code, name, grade, qty, unit, price) in lines:
            put(ws, r, 1, cat)
            put(ws, r, 2, code)
            put(ws, r, 3, name)
            put(ws, r, 4, grade)
            put(ws, r, 5, qty)
            put(ws, r, 6, unit)
            put(ws, r, 7, price, fmt=YEN)
            put(ws, r, 8, f"=E{r}*G{r}", fmt=YEN)
            r += 1
        put(ws, r, 1, f"小計（{sec.strip('【】')}）", BOLD)
        put(ws, r, 8, f"=SUM(H{first}:H{r - 1})", BOLD, fmt=YEN)
        sub_rows.append(r)
        r += 2
    direct = r
    put(ws, direct, 1, "直接工事費 合計", BOLD)
    put(ws, direct, 8, "=" + "+".join(f"H{x}" for x in sub_rows), BOLD, fmt=YEN)
    site = direct + 1
    put(ws, site, 1, "現場管理費(4%)")
    put(ws, site, 8, f"=ROUND(H{direct}*0.04,0)", fmt=YEN)
    overhead = direct + 2
    put(ws, overhead, 1, "諸経費(10%)")
    put(ws, overhead, 8, 76000, fmt=YEN)  # typed over the formula in the original file
    disc = direct + 3
    put(ws, disc, 1, "値引き")
    put(ws, disc, 8, -50000, fmt=YEN)
    total = direct + 4
    put(ws, total, 1, "税抜合計", BOLD)
    put(ws, total, 8, f"=SUM(H{direct}:H{disc})", BOLD, fmt=YEN)
    tax = direct + 5
    put(ws, tax, 1, "消費税(10%)")
    put(ws, tax, 8, f"=ROUNDDOWN(H{total}*0.1,0)", fmt=YEN)
    grand = direct + 6
    put(ws, grand, 1, "税込合計", BOLD)
    put(ws, grand, 8, f"=H{total}+H{tax}", BOLD, fmt=YEN)
    put(ws, grand + 2, 1, "※ 現場管理費は直接工事費の4%。")
    put(ws, grand + 3, 1, "※ 単価は2025年度単価による。有効期限後は再見積とします。")
    put(ws, grand + 4, 1, "※ 上記以外の撤去・補修は別途。")
    for col, w in {"A": 16, "B": 12, "C": 26, "D": 8, "E": 8, "F": 8, "G": 12, "H": 14}.items():
        ws.column_dimensions[col].width = w
    wb.save(os.path.join(OUT, "見積書_過去_2025-11.xlsx"))


EMAILS = {
    "email_01_cafe_2026-10-05.txt": """From: 佐藤 美咲 <misaki.sato@cafe-mimosa.example.jp>
To: 桜川内装工房 見積窓口 <estimate@sakuragawa-kensou.example.jp>
Date: 2026-10-05 10:12
Subject: 【見積依頼】カフェ店内の床・壁・照明の改修について

桜川内装工房 御中

はじめてご連絡いたします。東京都品川区でカフェ「ミモザ」を運営している合同会社ミモザ・カフェの佐藤と申します。

店内の床・壁・照明を改修したく、見積をお願いしたくご連絡しました。内容は次のとおりです。

1. 床: 店内の床面積は約42.5㎡です。床材は上位グレードを希望します。既存のフロアタイルを撤去して張り替えてください。
2. 壁: 壁面の面積は約96㎡です。壁紙は標準グレードのビニルクロスで考えています。既存クロスの撤去を含めてください。
3. 照明: 天井のダウンライト12箇所を、標準グレードのLEDダウンライトに取り替えてください。あわせて配線を2箇所ほど増やしたいのですが、天井内に通せるかどうかはわかりません。

工事は営業終了後の夜間のみでお願いしたいです。店は日中に営業しているため、23時から翌朝5時までの間で作業していただける形を考えています。土日・祝日の工事は考えていません。

見積は2026年10月20日頃までにいただけると助かります。よろしくお願いいたします。

佐藤 美咲
合同会社ミモザ・カフェ
TEL 03-0000-1111
""",
    "email_02_returning_2026-10-18.txt": """From: 田中 健 <ken.tanaka@hoshino-food.example.jp>
To: 桜川内装工房 見積窓口 <estimate@sakuragawa-kensou.example.jp>
Date: 2026-10-18 14:30
Subject: 【見積依頼】名古屋新店舗の内装工事（前回の渋谷店と同じ仕様で）

桜川内装工房 ご担当者様

いつもお世話になっております。ホシノフードサービスの田中です。

前回ご対応いただいた渋谷店のリニューアル（2025年11月）と同じ仕様で、今回は名古屋市中区に新しく出店する店舗をお願いしたいと考えています。

同じ仕様としては、床は上位グレードの複合フローリング、壁はEP塗装（標準）、照明は上位グレードのLEDダウンライト、幅木あり、の内容です。

今回の寸法は次のとおりです。
・床面積: 31.5㎡
・壁面積: 74.0㎡
・ダウンライト: 8箇所
・幅木: 24m
・撤去する既存床材: 1.2m³程度と思います

工事は平日の日中でお願いしたいです。工期は12月中を希望しています。
本社から名古屋店までは直線距離で約260kmです。

前回の見積には値引きがありましたが、今回も同じ値引きをお願いできますでしょうか。

お忙しいところ恐れ入りますが、よろしくお願いいたします。

ホシノフードサービス株式会社
運営部 田中 健
""",
    "email_03_vague_2026-10-30.txt": """From: 山下 さとみ <satomi.yamashita@haruka-sekkei.example.jp>
To: 桜川内装工房 見積窓口 <estimate@sakuragawa-kensou.example.jp>
Date: 2026-10-30 09:05
Subject: 【相談】事務所改修の概算見積（標準と上位の比較）

桜川内装工房 御中

設計事務所ハルカ設計の山下です。クライアントの事務所改修の概算をお願いしたく連絡しました。
まだ寸法が決まっていない部分もあるので、わかる範囲で書きます。

・事務室: 約18㎡、天井高は2.6mです。床・壁・照明を変えたいと考えています。壁は約40㎡くらいだと思いますが、正確には測っていません。
・会議室: 広さはわかりません。10人くらいが入る部屋です。
・給湯室: 広さはわかりません。床だけ変えたいです。

照明は、今あるダウンライトを6箇所そのまま使うか、ベースライトに変えるか迷っています。
床・壁・照明については、標準グレードと上位グレードの2種類で比べたいので、両方の金額を出してもらえますか。

事務所は港区にあります。工事は日中で問題ありません。将来、プロジェクター用の電源と配線を新しく作るかもしれません。

見積は金額だけをいただければよいのか、それとも他に確認が必要なことがあれば教えてください。

どうぞよろしくお願いいたします。

山下 さとみ
ハルカ設計 (株式会社ハルカ設計)
""",
}


def write_emails():
    for name, body in EMAILS.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(body)


# ---------------------------------------------------------------- pricing check


def line(q, p):
    return round(q * p)


def disposal(vol):
    return max(25000, round(vol * 22000))


def calc(mat, lab, disp, small=False, dist_pct=0, disc=0, site_pct=5, ovh_pct=8, rnd=1000):
    direct = mat + lab + disp
    small_adj = 0
    if small and direct < 300000:
        small_adj = 300000 - direct
        direct = 300000

    def pct(base, p):
        x = base * p
        assert x % 100 == 0, (base, p)
        return x // 100

    dist = pct(direct, dist_pct)
    site = pct(direct, site_pct)
    ovh = pct(direct, ovh_pct)
    sub = direct + dist + site + ovh - disc
    final = sub // rnd * rnd
    assert final % 10 == 0
    tax = final // 10
    return dict(mat=mat, lab=lab, disp=disp, small_adj=small_adj, direct=direct, dist=dist,
                site=site, ovh=ovh, disc=disc, sub=sub, final=final, tax=tax, total=final + tax)


def scenarios():
    s = {}
    # Email 1: night rates (大工 35,000 / 電気 37,500), Shinagawa (0%)
    s["E1 cafe"] = calc(
        mat=line(42.5, 6800) + line(96.0, 1300) + line(12, 9500),
        lab=line(4.5, 35000) + line(2.0, 37500),
        disp=disposal(42.5 * 0.005 + 96.0 * 0.001))
    # Email 2: 名古屋 150-300km (6%), day rates, past 値引き not carried
    s["E2 returning"] = calc(
        mat=line(31.5, 11000) + line(74.0, 1800) + line(8, 14800) + line(24.0, 650),
        lab=line(3.0, 28000) + line(1.5, 30000) + line(2.5, 26000),
        disp=disposal(1.2), dist_pct=6)
    # Email 3: grade standard (small-job rule applies)
    s["E3 vague std"] = calc(
        mat=line(18.0, 4200) + line(40.0, 1300) + line(6, 9500),
        lab=line(1.0, 28000) + line(1.0, 30000),
        disp=disposal(18.0 * 0.005 + 40.0 * 0.001), small=True)
    # Email 3: grade upper (above small-job base)
    s["E3 vague upper"] = calc(
        mat=line(18.0, 6800) + line(40.0, 2100) + line(6, 14800),
        lab=line(1.0, 28000) + line(1.0, 30000),
        disp=disposal(18.0 * 0.005 + 40.0 * 0.001), small=True)
    return s


def past_quote_check():
    mat = line(28.0, 10500) + line(22.0, 600) + line(8, 14000) + line(60.0, 1700) + line(0.8, 20000)
    lab = line(5.0, 27000) + line(1.5, 29000) + line(2.0, 25000)
    direct = mat + lab
    site = direct * 4 // 100
    assert direct * 4 % 100 == 0
    sub = direct + site + 76000 - 50000
    tax = sub // 10
    return dict(direct=direct, site=site, overhead_typed=76000, formula_overhead=direct * 10 // 100,
                disc=-50000, sub=sub, tax=tax, total=sub + tax)


if __name__ == "__main__":
    build_materials_current()
    build_materials_old()
    build_labor()
    build_rules()
    build_customers()
    build_past_quote()
    write_emails()
    print("files written to", OUT)
    for k, v in scenarios().items():
        print(k, v)
    print("past quote 2025", past_quote_check())
