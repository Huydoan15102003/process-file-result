"""Fake Excel files for D2 that carry the traps basic readers fall into: 10 small workbooks in data/excel_fake/d2_traps/.

Why: the first D2 measurement (reports/d2_excel_readers.md) found almost no difference between readers because the
dev set had few traps. These files add the cases that set had none of (written before the second measurement):
- text that pandas turns into NaN (NA, N/A, None, null, ...), literal "#N/A" text next to a real error cell;
- numbers beyond 15 digits, text IDs of 18-20 digits, tiny / huge floats;
- columns that mix numbers, numbers stored as text and words;
- a table that starts at E10 with a blank row and a blank column inside, a lone cell far away, a long used range;
- a workbook in the 1904 date system, and dates at the 1900 boundary and the 平成 / 令和 change;
- text oddities (edge spaces, full-width space, newline, 3,000 characters, emoji, a character outside the BMP,
  decomposed kana, "=..." as text, rich text);
- every error type (as cached values and as formulas);
- numbers whose shown text differs from the stored value, durations over 24 hours;
- several hidden rows (also by filter), hidden columns, a hidden and a very hidden sheet.

Same recorder as bench/make_excel_fake_d2.py (imported, not changed): the answer file records every cell as it is
written. Dev data (data/_usage.md); contexts and numbers are made up.

Usage: .venv/bin/python -m bench.make_excel_fake_d2_traps [data/excel_fake/d2_traps] [--check]
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import warnings
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_cell_to_rowcol, xl_rowcol_to_cell

from bench import make_excel_fake_d2 as d2
from bench.make_excel_fake import BOLD, BOX, ERRORS, HDR, INT, LEVELS, PCT1, ROUTES
from bench.make_excel_fake_d2 import DEC2, DTM, DUR, SCI, TRI, WAREKI, Book2, Sheet2, check_d2

OUT = Path("data/excel_fake/d2_traps")
DATE = "yyyy/mm/dd"
D = dt.date


def book(out, file, *, group, level, title, description, route, features, notes=()):
    return Book2(out, file, group=group, level=level, title=title, description=description, route=route,
                 plan_days=["D2"], features=features, tool_notes=list(notes))


def table(s: Sheet2, tid, rng, cols, title, route, n, note=""):
    s.table(tid, rng, 1, cols, title, route, n, note)


# ---- B1: text that pandas reads as NaN -------------------------------------------------------------------------------

def b1(out):
    b = book(out, "B1_商品区分コード表_NA値.xlsx", group="Structured", level=2, title="商品区分コード表",
             description="Bảng mã phân loại hàng hoá (giả) có nhiều giá trị là CHỮ trùng với danh sách giá trị thiếu của pandas: "
                         "NA (mã khu vực Bắc Mỹ), N/A, n/a, None, NULL, null, nan, và chữ '#N/A' gõ tay (KHÔNG phải ô lỗi); "
                         "đối chứng: 'なし', '-', 'NAN-01'. Một ô lỗi thật nằm ở cột công thức.",
             route="DB",
             features=["chữ NA / N/A / n/a / None / NULL / null / nan", "chữ '#N/A' gõ tay vs ô lỗi thật", "ô trống thật",
                       "bảng từ A1"])
    s = b.sheet("区分")
    s.widths({"A": 8, "B": 12, "C": 22, "D": 14, "E": 14})
    hdr = ["No", "区分コード", "区分名", "備考", "確認"]
    s.row("A1", hdr, **HDR)
    rows = [("NA", "北米向け", "地域コード（North America）"), ("N/A", "対象外", "対象外の意味"),
            ("n/a", "対象外（小文字）", None), ("None", "区分なし（英語）", None), ("NULL", "未設定（DB由来）", None),
            ("null", "未設定（小文字）", None), ("nan", "数値でない（出力由来）", None), ("#N/A", "手入力の文字", "エラー値ではなく文字"),
            ("なし", "区分なし（日本語）", "対照"), ("-", "ハイフン", "対照"), ("NAN-01", "NANで始まるコード", "対照"),
            ("NaN", "NaN（大文字小文字混在）", None)]
    for i, (code, name, note) in enumerate(rows, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        rec = s.v(f"B{r}", code, **BOX)
        if code == "#N/A":
            rec["type"] = "text"  # a typed string, not an error cell (the recorder labels any string equal to an error name)
            rec["means"] = "chữ gõ tay '#N/A', ô kiểu chuỗi"
        s.v(f"C{r}", name, **BOX)
        if note:
            s.v(f"D{r}", note, **BOX)
        else:
            s.blank(f"D{r}", **BOX)
        s.f(f"E{r}", f'=IF(B{r}="","","確認済")', "確認済", **BOX)
    last = len(rows) + 1
    s.v(f"A{last + 2}", "エラー値の対照:", **BOLD)
    s.f(f"B{last + 2}", "=NA()", "#N/A", **BOX)
    s.v(f"C{last + 2}", "← 関数 NA() の結果（本物のエラー値）")
    table(s, "T1", f"A1:E{last}", hdr, "区分コード表", "DB", len(rows),
          "B2:B8, B13 là chữ trùng danh sách NA mặc định của pandas; B9 là chữ '#N/A' (kiểu chuỗi); ô lỗi thật ở B15")
    return b.close()


# ---- B2: big numbers and long IDs ------------------------------------------------------------------------------------

def b2(out):
    b = book(out, "B2_ロット管理_大きな数値.xlsx", group="Structured", level=2, title="ロット管理台帳（桁数が大きい値）",
             description="Sổ quản lý lô (giả): số nguyên từ 15 chữ số trở lên (đủ chính xác và đã mất chính xác), mã 18–20 chữ số "
                         "dạng CHỮ, số thực rất nhỏ / rất lớn, 0.1+0.2 và -0 hiển thị.",
             route="DB",
             features=["số 15 chữ số", "số 16–18 chữ số biểu diễn chính xác (2.0251101e16, 1e17)", "số 17 chữ số gõ vào mất 2 chữ số cuối", "mã 18–20 chữ số dạng chữ",
                       "số thực rất nhỏ / rất lớn", "0.1+0.2"])
    s = b.sheet("台帳")
    s.widths({"A": 6, "B": 24, "C": 24, "D": 22, "E": 16})
    hdr = ["No", "ロットID（文字）", "通し番号（数値）", "測定値", "備考"]
    s.row("A1", hdr, **HDR)
    rows = [("100000000000000001", 123456789012345, 0.000000123, SCI, "15桁（Excelが保持できる上限）"),
            ("20251101000000000001", 1000000000000000, 0.1 + 0.2, None, "16桁の数値（10^15）、測定値は 0.1+0.2"),
            ("99999999999999999999", 20251101000000000, 1e+22, SCI, "17桁の数値（正確に表せる）"),
            ("000000000000000007", 100000000000000000, 1e-10, SCI, "18桁の数値（10^17、2^53を超える）"),
            ("123456789012345678", 12345678901234500, -0.5, SCI, "17桁の入力: Excelは上位15桁だけ保持（末尾2桁は0）")]
    for i, (lot, num, meas, mnf, note) in enumerate(rows, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", lot, **BOX)
        s.v(f"C{r}", num, d2.NUM0, means="số lưu là số thực gần nhất của giá trị gõ vào", **BOX)
        s.v(f"D{r}", meas, mnf, **BOX)
        s.v(f"E{r}", note, **BOX)
    table(s, "T1", f"A1:E{len(rows) + 1}", hdr, "ロット管理台帳", "DB", len(rows),
          "B là chữ (giữ số 0 đầu và 18–20 chữ số); C là số (các giá trị đều biểu diễn chính xác; quá 15 chữ số Excel hiện số 0 ở các chữ số sau); D dạng khoa học trừ D3 (0.1+0.2, hiện 0.3)")
    return b.close()


# ---- B3: mixed columns ------------------------------------------------------------------------------------------------

def b3(out):
    b = book(out, "B3_月次集計_数値と文字の混在列.xlsx", group="Structured", level=2, title="月次集計（入力ゆれのある列）",
             description="Bảng tổng hợp tháng (giả) có cột trộn: số thật, số gõ dạng chữ ('1200', '1,200', '００１'), chữ ('要確認', "
                         "'TRUE', 'はい'), bool thật, ô trống; cột ngày có ngày thật, ngày dạng chữ và ô trống; cột toàn số nguyên có ô trống.",
             route="DB",
             features=["cột trộn số / chữ", "số gõ dạng chữ", "chữ toàn góc số", "bool thật vs chữ 'TRUE'", "cột ngày trộn chữ",
                       "cột số nguyên có ô trống"])
    s = b.sheet("集計")
    s.widths({"A": 8, "B": 14, "C": 14, "D": 16, "E": 12})
    hdr = ["拠点", "数量", "確認フラグ", "受付日", "件数"]
    s.row("A1", hdr, **HDR)
    qty = [120, "要確認", 80, "1200", "1,200", 95, "００１", None, 60, 75]
    flag = [True, "TRUE", False, "はい", True, None, "FALSE", True, "いいえ", False]
    dates = [D(2025, 4, 1), "2025/04/02", D(2025, 4, 3), "令和7年4月4日", None, D(2025, 4, 6), "未定", D(2025, 4, 8), D(2025, 4, 9), "4/10"]
    cnt = [3, 5, None, 7, 2, 9, None, 4, 6, 1]
    for i in range(10):
        r = i + 2
        s.v(f"A{r}", f"拠点{i + 1:02d}", **BOX)
        for col, v, nf in (("B", qty[i], INT if isinstance(qty[i], int) else None), ("C", flag[i], None),
                           ("D", dates[i], DATE if isinstance(dates[i], D) else None), ("E", cnt[i], None)):
            if v is None:
                s.blank(f"{col}{r}", means="ô trống thật", **BOX)
            else:
                s.v(f"{col}{r}", v, nf, **BOX)
    table(s, "T1", "A1:E11", hdr, "月次集計", "DB", 10,
          "B trộn số / chữ ('1200' và '1,200' là CHỮ, '００１' là chữ toàn góc); C trộn bool thật và chữ; "
          "D trộn ngày thật và chữ; E toàn số nguyên có 2 ô trống (pandas đổi cột thành số thực)")
    return b.close()


# ---- B4: table that does not start at A1 ------------------------------------------------------------------------------

def b4(out):
    b = book(out, "B4_拠点別売上_ずれた表.xlsx", group="Structured", level=2, title="拠点別売上（表がA1にない）",
             description="Bảng doanh thu (giả) bắt đầu ở E10 (9 dòng và 4 cột trống phía trên / bên trái), có 1 dòng trống và 1 cột "
                         "trống nằm GIỮA bảng, ghi chú một ô ở A1, một ô lẻ ở Z60, và vùng định dạng kéo dài tới dòng 80.",
             route="DB",
             features=["bảng bắt đầu ở E10", "dòng trống giữa bảng", "cột trống giữa bảng", "ô lẻ ở xa bảng", "vùng định dạng dài (used range)"])
    s = b.sheet("売上")
    s.widths({"E": 10, "F": 12, "G": 12, "H": 3, "I": 12, "J": 12})
    s.v("A1", "※ 2025年度上期（単位：千円）")
    hdr = ["拠点", "4月", "5月", None, "6月", "7月"]
    for j, h in enumerate(hdr):
        if h:
            s.v(xl_rowcol_to_cell(9, 4 + j), h, **HDR)
    data = [("札幌", 120, 135, 128, 140), ("仙台", 98, 102, 110, 99), None, ("東京", 310, 295, 330, 342), ("名古屋", 150, 160, 155, 162),
            ("大阪", 220, 231, 240, 236)]
    r = 11
    for row in data:
        if row is None:
            r += 1
            continue
        for j, v in zip((0, 1, 2, 4, 5), row):
            s.v(xl_rowcol_to_cell(r - 1, 4 + j), v, INT if j else None, **BOX)
        r += 1
    s.v("Z60", "末尾メモ", means="ô lẻ ở xa bảng")
    for rr in range(60, 81):  # formatted but empty cells widen the used range
        s.blank(f"E{rr}", bg_color="#F2F2F2")
    table(s, "T1", "E10:J16", ["拠点", "4月", "5月", "6月", "7月"], "拠点別売上", "DB", 5,
          "bảng E10:J16, dòng 13 trống và cột H trống nằm giữa bảng; cột H là ranh giới nhóm 4–5月 / 6–7月")
    return b.close()


# ---- B5: 1904 date system ------------------------------------------------------------------------------------------

class Book1904(Book2):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.wb.close()  # the base class opened a 1900-system workbook; replace it
        self.wb = xlsxwriter.Workbook(str(self.path), {"date_1904": True})
        self.wb.set_properties({"author": "fake data generator", "company": "（架空）"})


def b5(out):
    b = Book1904(out, "B5_日付システム1904.xlsx", group="Structured", level=2, title="受注一覧（1904年方式のブック）",
                 description="Sổ đơn hàng (giả) lưu theo hệ ngày 1904 (workbookPr date1904=1, kiểu cũ của Excel for Mac): số seri của "
                             "cùng một ngày lớn hơn bản 1900 là 1462. Bộ đọc không đọc cờ date1904 sẽ lệch 4 năm 1 ngày.",
                 route="DB", plan_days=["D2"],
                 features=["hệ ngày 1904", "ngày", "ngày giờ", "giờ"], tool_notes=[])
    s = b.sheet("受注")
    s.widths({"A": 8, "B": 14, "C": 20, "D": 10})
    hdr = ["No", "受注日", "出荷予定日時", "締切時刻"]
    s.row("A1", hdr, **HDR)
    rows = [(D(1904, 1, 1), dt.datetime(1904, 1, 2, 9, 30), dt.time(17, 0)), (D(1999, 12, 31), dt.datetime(2000, 1, 1, 0, 0), dt.time(0, 0)),
            (D(2025, 4, 1), dt.datetime(2025, 4, 3, 13, 0), dt.time(12, 0)), (D(2025, 11, 12), dt.datetime(2025, 11, 14, 8, 45), dt.time(18, 30)),
            (D(2026, 3, 31), dt.datetime(2026, 4, 1, 10, 15), dt.time(9, 0))]
    for i, (d, t, c) in enumerate(rows, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", d, DATE, **BOX)
        s.v(f"C{r}", t, DTM, **BOX)
        s.v(f"D{r}", c, d2.TIME0, **BOX)
    table(s, "T1", f"A1:D{len(rows) + 1}", hdr, "受注一覧", "DB", len(rows), "workbook dùng hệ ngày 1904: serial = serial 1900 - 1462")
    exp = b.close()
    path = out / "B5_日付システム1904.json"
    for sh in exp["sheets"]:
        for c in sh["cells"]:
            if c["type"] in ("date", "datetime"):
                c["serial"] = c["serial"] - 1462
    exp["date_system"] = 1904
    path.write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
    return exp


# ---- B6: old dates and era boundaries -------------------------------------------------------------------------------

def b6(out):
    b = book(out, "B6_古い日付と年号境界.xlsx", group="Structured", level=2, title="記念日・改元日一覧",
             description="Danh sách ngày kỷ niệm (giả): ngày quanh biên 1900 (28/2/1900 serial 59, 1/3/1900 serial 61; serial 60 là ngày "
                         "29/2/1900 không có thật), ngày thập niên 50, ngày trước và sau khi đổi niên hiệu 平成 → 令和 và 昭和 → 平成, "
                         "ngày sinh nhật dạng chữ trước 1900.",
             route="DB",
             features=["ngày sát biên 1900", "ngày trước 1989", "ngày sát đổi niên hiệu", "ngày trước 1900 gõ dạng chữ"])
    s = b.sheet("日付")
    s.widths({"A": 6, "B": 14, "C": 18, "D": 28})
    hdr = ["No", "日付", "和暦", "メモ"]
    s.row("A1", hdr, **HDR)
    rows = [(D(1900, 2, 28), None, "serial 59 (1900-02-28)"), (D(1900, 3, 1), None, "serial 61: serial 60 là ngày không có thật"),
            (D(1950, 5, 5), None, "ngày thập niên 50"), (D(1989, 1, 7), None, "昭和64年最終日（和暦は未対応で空白）"),
            (D(1989, 1, 8), WAREKI, "平成元日"), (D(2019, 4, 30), WAREKI, "平成31年最終日"),
            (D(2019, 5, 1), WAREKI, "令和元日（和暦書式は 令和1年）"), (D(2025, 11, 12), WAREKI, "令和7年")]
    for i, (d, wf, memo) in enumerate(rows, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", d, DATE, **BOX)
        if wf:
            s.v(f"C{r}", d, wf, **BOX)
        else:
            s.blank(f"C{r}", **BOX)
        s.v(f"D{r}", memo, **BOX)
    r = len(rows) + 3
    s.v(f"A{r}", "文字の日付:", **BOLD)
    for k, (t, m) in enumerate([("1899-12-31", "gõ dạng chữ: Excel không có ngày trước 1900"), ("1850/03/15", "chữ: ngày trước 1900"),
                                ("00:00:00", "chữ trông như giờ")]):
        s.v(f"B{r + 1 + k}", t, means=m, **BOX)
    table(s, "T1", f"A1:D{len(rows) + 1}", hdr, "記念日・改元日一覧", "DB", len(rows),
          "B1:B2 là biên 1900; C để trống ở các ngày trước 1989-01-08 (không có năm hiệu trong bộ quy tắc hiển thị của bộ sinh)")
    return b.close()


# ---- A1: text oddities ------------------------------------------------------------------------------------------------

def a1(out):
    b = book(out, "A1_特殊文字と空白_備忘録.xlsx", group="Knowledge/Text", level=2, title="入力ルール備忘録（文字の癖）",
             description="Ghi nhớ nhập liệu (giả) có các chữ khó: khoảng trắng đầu / cuối, khoảng trắng toàn góc, tab, xuống dòng "
                         "(LF), chữ 3.000 ký tự, emoji, chữ ngoài BMP (𠮷野家), kana tổ hợp (か + dấu ゛), chữ bắt đầu bằng '=' (là chữ, "
                         "không phải công thức), chuỗi trông như số khoa học / hex, ô rich text, chuỗi rỗng và ô trống.",
             route="RAG",
             features=["khoảng trắng đầu / cuối", "khoảng trắng toàn góc", "tab", "xuống dòng", "chữ dài 3000 ký tự", "emoji",
                       "chữ ngoài BMP", "kana tổ hợp NFD", "chữ bắt đầu bằng =", "chữ trông như số", "rich text", "chuỗi rỗng"])
    s = b.sheet("備忘録")
    s.widths({"A": 4, "B": 34, "C": 70})
    s.row("A1", ["No", "内容", "説明"], **HDR)
    long_text = "".join(f"【入力ルール{i:03d}】日付は西暦で入力し、金額は半角数字で入力してください。" for i in range(1, 61))[:3000]
    items = [("　全角スペースで始まる文", "先頭が全角スペース"), ("末尾に半角スペース ", "末尾が半角スペース"), ("  先頭と末尾に空白  ", "前後に半角スペース2つ"),
             ("列A\t列B", "タブ文字を含む"), ("1行目\n2行目\n3行目", "改行（LF）を含む"), (long_text, "3,000文字の長文"),
             ("会議は中止😀です", "絵文字（BMP外）"), ("𠮷野家 の牛丼", "BMP外の漢字（U+20BB7）"), ("がんばん", "か + 結合用濁点（NFD形式）"),
             ("が", "が（NFC形式の1文字）"), ("=SUM(1,2)", "等号で始まる文字（数式ではない）"), ("1E3", "指数表記に見える文字"),
             ("0x1F", "16進数に見える文字"), ("TRUE", "真偽値に見える文字"), ("2025-11-12", "ISO形式の日付に見える文字"),
             ("'引用符で始まる", "アポストロフィで始まる文字")]
    for i, (t, memo) in enumerate(items, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", t, **{**BOX, "text_wrap": True, "valign": "top"})
        s.v(f"C{r}", memo, **BOX)
    r = len(items) + 2
    s.v(f"A{r}", len(items) + 1, **BOX)
    s.ws.write_rich_string(f"B{r}", b.fmt(None, bold=True, font_color="#C00000"), "重要：", b.fmt(None), "期日までに提出", b.fmt(None, **BOX))
    s.cells[xl_cell_to_rowcol(f"B{r}")] = {"addr": f"B{r}", "type": "text", "value": "重要：期日までに提出", "display": "重要：期日までに提出",
                                           "means": "rich text (2 đoạn, chữ đầu đậm đỏ); giá trị = chữ nối liền"}
    s.v(f"C{r}", "リッチテキスト（書式の異なる2区間）", **BOX)
    s.v(f"A{r + 1}", len(items) + 2, **BOX)
    s.v(f"B{r + 1}", "", means="chuỗi rỗng (không phải ô trống)", **BOX)
    s.v(f"C{r + 1}", "空文字列のセル", **BOX)
    s.v(f"A{r + 2}", len(items) + 3, **BOX)
    s.blank(f"B{r + 2}", means="ô trống thật", **BOX)
    s.v(f"C{r + 2}", "空セル", **BOX)
    table(s, "T1", f"A1:C{r + 2}", ["No", "内容", "説明"], "入力ルール備忘録", "RAG", len(items) + 3,
          "B6: 2 khoảng trắng đầu/cuối; B7 xuống dòng; B8 dài 3.000 ký tự; B10 emoji; B11 U+20BB7; B12 NFD (か + U+3099) khác B13 (が); B14 là chữ '=SUM(1,2)'")
    return b.close()


# ---- B7: every error type ---------------------------------------------------------------------------------------------

def b7(out):
    b = book(out, "B7_エラー値一覧.xlsx", group="Structured", level=2, title="エラー値の一覧",
             description="Bảng kiểm tra lỗi công thức (giả): đủ 7 loại lỗi (#DIV/0!, #VALUE!, #REF!, #NAME?, #NUM!, #N/A, #NULL!) "
                         "dưới dạng công thức có giá trị lưu là lỗi, kèm công thức bọc IFERROR và ô chữ bình thường.",
             route="DB",
             features=["7 loại ô lỗi", "IFERROR che lỗi", "ô lỗi trong cột số"])
    s = b.sheet("エラー")
    s.widths({"A": 6, "B": 14, "C": 34, "D": 16})
    hdr = ["No", "結果", "式", "IFERRORで補正"]
    s.row("A1", hdr, **HDR)
    cases = [("=1/0", "#DIV/0!"), ('="a"+1', "#VALUE!"), ("=#REF!", "#REF!"), ("=存在しない関数(1)", "#NAME?"),
             ("=SQRT(-1)", "#NUM!"), ("=NA()", "#N/A"), ("=SUM(F1:F2 G1:G2)", "#NULL!")]
    for i, (f, err) in enumerate(cases, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.f(f"B{r}", f, err, **BOX)
        rec = s.v(f"C{r}", f.lstrip("="), **BOX)
        if rec["value"] in ERRORS:
            rec["type"] = "text"  # the formula text '#REF!' is a string, not an error cell
        s.f(f"D{r}", f"=IFERROR(B{r},0)", 0, **BOX)
    table(s, "T1", f"A1:D{len(cases) + 1}", hdr, "エラー値の一覧", "DB", len(cases),
          "B2:B8 là 7 ô lỗi (kiểu error); D2:D8 là 0 (IFERROR)")
    return b.close()


# ---- B8: shown text differs from value --------------------------------------------------------------------------------

def b8(out):
    b = book(out, "B8_表示と値が違う数値.xlsx", group="Structured", level=2, title="実績集計（表示と実値の差）",
             description="Bảng kết quả (giả) mà chữ hiển thị khác giá trị lưu: làm tròn (#,##0 / 0.00 / 0.0%), số thực 0.1+0.2, "
                         "khoa học 0.00E+00, số âm ▲, số âm trong ngoặc, thời lượng quá 24 giờ ([h]:mm) và giờ.",
             route="DB",
             features=["hiển thị làm tròn", "0.1+0.2", "số âm ▲", "thời lượng > 24 giờ", "khoa học", "%"])
    s = b.sheet("実績")
    s.widths({"A": 6, "B": 14, "C": 12, "D": 12, "E": 14, "F": 12, "G": 12})
    hdr = ["No", "実績（円）", "達成率", "誤差", "増減", "作業時間", "電力量"]
    s.row("A1", hdr, **HDR)
    rows = [(1234.5678, 0.123456, 2.6749, -1500, 30.25 / 24, 0.00012345), (999.6, 0.9951, 0.1 + 0.2, 2300, 100 / 24, 12345.678),
            (0.4999, 0.0006, 1.0051, -80, 27.5 / 24, 0.5), (1e6 / 3, 1.0, 1 / 3, 0, 8.5 / 24, 6.02e23)]
    for i, (a, bb, c, d, e, f) in enumerate(rows, 1):
        r = i + 1
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", a, INT, **BOX)
        s.v(f"C{r}", bb, PCT1, **BOX)
        s.v(f"D{r}", c, DEC2, **BOX)
        s.v(f"E{r}", d, TRI, **BOX)
        s.v(f"F{r}", dt.timedelta(seconds=round(e * 86400)), DUR, **BOX)
        s.v(f"G{r}", f, SCI, **BOX)
    table(s, "T1", f"A1:G{len(rows) + 1}", hdr, "実績集計", "DB", len(rows),
          "B hiển thị làm tròn số nguyên (giá trị lưu có phần thập phân); F là thời lượng (có > 24 giờ); G dạng khoa học")
    return b.close()


# ---- A2: hidden rows / columns / sheets ------------------------------------------------------------------------------

def a2(out):
    b = book(out, "A2_改訂履歴_隠し行と隠し列.xlsx", group="Knowledge/Text", level=2, title="規程の改訂履歴（非表示の行・列・シート）",
             description="Lịch sử sửa quy định (giả): 4 dòng ẩn (3 dòng liền nhau và 1 dòng riêng), 3 dòng bị ẩn bởi bộ lọc tự động, 3 cột ẩn "
                         "không liền nhau (nội bộ), 1 sheet ẩn (bản cũ) và 1 sheet very hidden (ghi chú nội bộ) đều có dữ liệu.",
             route="RAG",
             features=["dòng ẩn liền nhau và rời", "dòng ẩn do bộ lọc", "cột ẩn", "sheet ẩn có dữ liệu", "sheet very hidden"])
    s = b.sheet("改訂履歴")
    s.widths({"A": 6, "B": 12, "C": 40, "D": 12, "E": 12, "F": 12, "G": 14, "H": 12})
    s.v("A1", "規程改訂履歴（社内用）", **BOLD)
    hdr = ["版", "改訂日", "改訂内容", "起案者", "承認者", "内部メモ", "公開区分", "旧版番号"]
    s.row("A3", hdr, **HDR)
    rows = [(i, D(2023, 1 + i % 12, 5 + i % 20), f"第{i}条の文言を修正（{'運用' if i % 2 else '表記'}統一）", f"担当{i}", f"部長{i % 3 + 1}",
             f"メモ{i}", "公開" if i not in (5, 6, 7, 11, 14, 15, 16) else "非公開", f"V{i:02d}") for i in range(1, 17)]
    for i, (v, d, txt, a, p, memo, pub, old) in enumerate(rows):
        r = i + 4
        s.row(f"A{r}", [v], **BOX)
        s.v(f"B{r}", d, DATE, **BOX)
        s.row(f"C{r}", [txt, a, p, memo, pub, old], **BOX)
    last = len(rows) + 3
    s.ws.autofilter(f"A3:H{last}")
    for r in (6, 7, 8, 12):  # hidden by hand: rows 6-8 (a run) and row 12
        s.hide_row(r)
    for r in (15, 16, 17):  # hidden by the filter (公開区分 = 公開)
        s.hide_row(r)
    for col in ("D", "F", "H"):
        s.hide_col(col)
    old = b.sheet("旧版", hidden=True)
    old.row("A1", ["旧版", "内容"], **HDR)
    old.row("A2", ["V00", "改訂前の規程（廃止）"], **BOX)
    old.row("A3", ["V00-2", "旧様式の注意書き"], **BOX)
    memo = b.sheet("内部メモ", very_hidden=True)
    memo.row("A1", ["メモ", "内容"], **HDR)
    memo.row("A2", ["1", "外部には出さない"], **BOX)
    table(s, "T1", f"A3:H{last}", hdr, "改訂履歴", "RAG", len(rows),
          "ẩn tay: dòng 6–8 và 12; ẩn do bộ lọc: dòng 15–17; cột ẩn D, F, H; sheet 旧版 ẩn, 内部メモ very hidden")
    return b.close()


BUILDERS = [b1, b2, b3, b4, b5, b6, a1, b7, b8, a2]


# ---- differences between LibreOffice and Excel that are accepted (exact lines only) --------------------------------

def accepted_lines(exp: dict) -> dict[str, str]:
    """problem line -> reason. LibreOffice dates serial numbers below 61 one day earlier than Excel (it has no
    29 February 1900); it cannot parse the formula =#REF! (shows #NAME?) and shows Err:502 for SQRT(-1) where
    Excel shows #NUM!. Excel's own text is what the answer file records."""
    ok = {}
    for sh in exp["sheets"]:
        for c in sh["cells"]:
            line = f"{exp['file']} {sh['name']}!{c['addr']}: expected {c['display']!r}, LibreOffice shows "
            if c["type"] == "date" and c.get("serial") is not None and c["serial"] < 61 and exp.get("date_system") != 1904:
                shown = (dt.date.fromisoformat(c["value"][:10]) - dt.timedelta(days=1)).strftime("%Y/%m/%d")
                ok[line + repr(shown)] = "LibreOffice: serial < 61 is one day earlier than Excel"
            if c.get("formula") == "=#REF!":
                ok[line + "'#NAME?'"] = "LibreOffice cannot parse the formula =#REF!"
            if c.get("formula") == "=SQRT(-1)":
                ok[line + "'Err:502'"] = "LibreOffice shows its own error code for SQRT(-1)"
    return ok


# ---- index / README --------------------------------------------------------------------------------------------------

def write_index(out: Path, exps: list[dict]):
    rows = [{"file": e["file"], "group": e["group"], "level": e["level"], "title": e["title"], "route": e["route"],
             "plan_days": e["plan_days"], "sheets": len(e["sheets"]), "cells": sum(len(s["cells"]) for s in e["sheets"]),
             "formulas": sum(1 for s in e["sheets"] for c in s["cells"] if "formula" in c), "tables": len(e["tables"]),
             "features": e["features"]} for e in exps]
    (out / "index.json").write_text(json.dumps({"levels": LEVELS, "routes": ROUTES, "files": rows}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    L = ["# Bộ Excel giả D2: các bẫy của bộ đọc cơ bản (d2_traps)", "",
         "Sinh bằng `bench/make_excel_fake_d2_traps.py` (dùng lại bộ ghi của `bench/make_excel_fake_d2.py`). **Dev**, do agent phát triển "
         "tạo, chữ và số bịa. Viết sau lần đo D2 thứ nhất (`reports/d2_excel_readers.md`) vì bộ dev lúc đó gần như không có bẫy; "
         "tiêu chí đo thêm được ghi trong `reports/d2_excel_readers_rubric.md` (phụ lục) trước khi đo lần hai. Đáp án và cách kiểm "
         "giống `data/excel_fake/d2_basic/README.md`.", "",
         "## Danh sách file", "", "| File | Nhóm | Mức | Sheet | Ô | Nội dung |", "|---|---|---|---|---|---|"]
    for e, r in zip(exps, rows):
        L.append(f"| `{e['file']}` | {e['group']} | {e['level']} | {r['sheets']} | {r['cells']} | {e['description']} |")
    L += ["", "File `B5_日付システム1904.xlsx`: `serial` trong đáp án là số Excel thật sự lưu trong file (hệ 1904, bằng số 1900 trừ 1462).",
          "File `B1_商品区分コード表_NA値.xlsx`: ô B9 là chuỗi `#N/A` gõ tay (`type: text`), khác ô lỗi thật B15.", ""]
    (out / "README.md").write_text("\n".join(L), encoding="utf-8")


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else OUT
    out.mkdir(parents=True, exist_ok=True)
    warnings.simplefilter("ignore")
    exps = [build(out) for build in BUILDERS]
    write_index(out, exps)
    print(f"{len(exps)} files -> {out}")
    if "--check" in args:
        problems = check_d2(out)
        known = {}
        for js in sorted(out.glob("*.json")):
            if js.name != "index.json":
                known.update(accepted_lines(json.loads(js.read_text(encoding="utf-8"))))
        for pr in problems:
            if pr in known:
                print("accepted:", pr, "->", known[pr])
        problems = [pr for pr in problems if pr not in known]
        print("\n".join(problems) or "check: every cell as shown by LibreOffice (recalculated) matches; structure matches")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
