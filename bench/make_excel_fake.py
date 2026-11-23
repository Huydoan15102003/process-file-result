"""Build the fake Excel test set for the extraction plan (D1): 16 workbooks, the 4 content groups
(Knowledge/Text, Structured, Semi-structured, Mixed) x 4 difficulty levels, each with its expected
content written at the same time as the file, so the expected output is exact by construction.

Every value is written through a small recorder: the cell, its type, the text Excel shows, its formula
and the cells the formula refers to go into <file>.json next to the workbook, with the merged ranges,
hidden rows / columns / sheets, print area, images, text boxes, comments, validations, links, Excel
tables, the tables and regions a reader should find, and where each region should go (DB / RAG / Rules).
Formula results are computed here and stored as the cached values, like a file saved by Excel.

The check (--check, run after building) opens every file in LibreOffice with "always recalculate" and
compares each cell as shown with the expected text: this checks the formulas and the display formats
at once; structural parts (merges, comments, text boxes, ...) are checked with openpyxl and the XML.

Data made by the development agent, so the whole set is dev (data/_usage.md). Industries are made up
and kept away from the dev quote files.

Usage: .venv/bin/python -m bench.make_excel_fake data/excel_fake/core [--check]
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

import openpyxl
import xlsxwriter
from PIL import Image, ImageDraw, ImageFont
from xlsxwriter.utility import xl_cell_to_rowcol, xl_range, xl_rowcol_to_cell

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
PKGS = Path("out/xlsx_tools_pkgs")
ERRORS = ("#N/A", "#DIV/0!", "#VALUE!", "#REF!", "#NAME?", "#NUM!", "#NULL!")

# number formats used (the display rule for each is in show())
INT = "#,##0"
YEN = '"¥"#,##0;"-¥"#,##0'
PCT = "0%"
PCT1 = "0.0%"
DATE = "yyyy/mm/dd"
WAREKI = '[$-411]ggge"年"m"月"d"日"'
JP58 = 58  # built-in Japanese date format, not defined in the file (openpyxl does not know it)
ZP5 = "00000"
DEC1 = "0.0"
TEXT = "@"

LEVELS = {
    1: "Dễ: 1 sheet, 1 bảng bắt đầu từ A1, header 1 dòng, không ô gộp, kiểu dữ liệu đơn giản",
    2: "Trung bình: nhiều sheet / sheet ẩn, header không ở dòng 1, kiểu dữ liệu dễ đọc sai "
       "(ngày 和暦, số 0 ở đầu, %, bool), dòng/cột ẩn, công thức đơn giản hoặc khác sheet",
    3: "Khó: ô gộp, header nhiều cấp, nhiều bảng trong một sheet, công thức khác sheet / named range, comment",
    4: "Rất khó: bố cục 方眼紙, bảng nằm cạnh nhau trên cùng dòng, nội dung chỉ có trong text box / ảnh, "
       "vùng ngoài vùng in, công thức mảng, structured reference, công thức không lưu kết quả, ô lỗi",
}
ROUTES = {"DB": "Database (dữ liệu có cấu trúc)", "RAG": "RAG (văn bản tra cứu)",
          "Rules": "Rules (điều kiện / cách tính)", "JSON": "Structured JSON (tài liệu: báo giá, hoá đơn)",
          "ignore": "Không đưa vào (bản cũ, bảng phụ, dữ liệu nội bộ cần gắn cờ)"}


# ---- display ----------------------------------------------------------------------------------------------------

def show(v, nf) -> str:
    """The text Excel shows for value v under number format nf (only the formats used in this set)."""
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, str):
        return v
    if isinstance(v, dt.date):
        if nf in (WAREKI, JP58):
            return f"令和{v.year - 2018}年{v.month}月{v.day}日"
        if nf == DATE:
            return v.strftime("%Y/%m/%d")
        raise ValueError(f"date without a date format: {v}")
    d = Decimal(str(v))
    sign = "-" if d < 0 else ""
    a = abs(d)
    if nf is None:
        return str(d.normalize()) if d != d.to_integral() else str(int(d))
    if nf == INT:
        return sign + f"{int(a.quantize(1, ROUND_HALF_UP)):,}"
    if nf == YEN:
        return sign + "¥" + f"{int(a.quantize(1, ROUND_HALF_UP)):,}"
    if nf == PCT:
        return sign + f"{(a * 100).quantize(1, ROUND_HALF_UP)}%"
    if nf == PCT1:
        return sign + f"{(a * 100).quantize(Decimal('0.1'), ROUND_HALF_UP)}%"
    if nf == ZP5:
        return sign + f"{int(a):05d}"
    if nf == DEC1:
        return sign + f"{a.quantize(Decimal('0.1'), ROUND_HALF_UP)}"
    raise ValueError(f"no display rule for {nf!r}")


def kind(v) -> str:
    if v is None:
        return "empty"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float, Decimal)):
        return "number"
    if isinstance(v, dt.date):
        return "date"
    return "error" if v in ERRORS else "text"


def jval(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral() else float(v)
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


def serial(d: dt.date) -> int:
    return (d - dt.date(1899, 12, 30)).days


def rnd(x, places=0) -> Decimal:  # Excel ROUND (half away from zero)
    q = Decimal(1).scaleb(-places)
    return Decimal(str(x)).quantize(q, ROUND_HALF_UP)


def rdown(x) -> Decimal:  # Excel ROUNDDOWN(x, 0) for x >= 0
    return Decimal(str(x)).quantize(Decimal(1), ROUND_DOWN)


# ---- recorder -----------------------------------------------------------------------------------------------------

REF = re.compile(r"(?<![\w.])(?:(?:'([^']+)'|([^\s'!=(),*+\-/&<>:\[\]\"{}]+))!)?\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?(?![\w(])")
TABLE_REF = re.compile(r"([^\s=(),*+\-/&<>\[\]]+)\[((?:\[[^\]]*\]|[^\[\]])*)\]")


class Book:
    def __init__(self, out: Path, file: str, *, group: str, level: int, title: str, description: str,
                 route: str, features: list[str], tool_notes: list[str]):
        self.path = out / file
        self.wb = xlsxwriter.Workbook(str(self.path))
        self.wb.set_properties({"author": "fake data generator", "company": "（架空）"})
        self.sheets: list[Sheet] = []
        self.fmts: dict = {}
        self.names: dict[str, str] = {}
        self.tables: list[dict] = []
        self.regions: list[dict] = []
        self.relations: list[dict] = []
        self.meta = {"file": file, "group": group, "level": level, "level_rule": LEVELS[level], "title": title,
                     "description": description, "route": route, "features": features, "tool_notes": tool_notes}

    def fmt(self, nf=None, **style):
        key = (nf, tuple(sorted(style.items())))
        if key not in self.fmts:
            props = {"font_name": "Noto Sans CJK JP", "font_size": 10, "valign": "vcenter", **style}
            if nf is not None:
                props["num_format"] = nf
            self.fmts[key] = self.wb.add_format(props)
        return self.fmts[key]

    def sheet(self, name: str, hidden: bool = False) -> "Sheet":
        s = Sheet(self, name, hidden)
        self.sheets.append(s)
        return s

    def name(self, name: str, ref: str):
        self.wb.define_name(name, "=" + ref)
        self.names[name] = ref

    def close(self) -> dict:
        self.wb.close()
        exp = {**self.meta, "named_ranges": [{"name": k, "refers_to": v} for k, v in self.names.items()],
               "sheets": [s.expected() for s in self.sheets], "tables": self.tables,
               "regions": self.regions, "relations": self.relations}
        self.path.with_suffix(".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
        return exp


class Sheet:
    def __init__(self, book: Book, name: str, hidden: bool):
        self.b, self.name = book, name
        self.ws = book.wb.add_worksheet(name)
        self.state = "hidden" if hidden else "visible"
        if hidden:
            self.ws.hide()
        self.cells: dict[tuple[int, int], dict] = {}
        self.merged: list[str] = []
        self.hidden_rows: list[int] = []
        self.hidden_cols: list[str] = []
        self.area = None
        self.images, self.textboxes, self.comments, self.validations, self.links, self.xtables = [], [], [], [], [], []

    # cells
    def _put(self, addr, value, nf, style, formula=None, cached=True, recalc=None):
        r, c = xl_cell_to_rowcol(addr)
        f = self.b.fmt(nf, **(style or {}))
        if formula is not None:
            self.ws.write_formula(r, c, formula, f, "" if not cached else
                                  (value if isinstance(value, (str, bool)) else float(value) if isinstance(value, Decimal) else value))
        elif isinstance(value, bool):
            self.ws.write_boolean(r, c, value, f)
        elif isinstance(value, (int, float, Decimal)):
            self.ws.write_number(r, c, value, f)
        elif isinstance(value, dt.date):
            self.ws.write_datetime(r, c, dt.datetime.combine(value, dt.time()), f)
        elif value is None:
            self.ws.write_blank(r, c, None, f)
            return
        else:
            self.ws.write_string(r, c, value, f)
        rec = {"addr": addr, "type": kind(value) if cached else "formula_no_cached_value",
               "value": jval(value) if cached else None, "display": show(value, nf) if cached else ""}
        if isinstance(value, dt.date):
            rec["serial"] = serial(value)
        if nf is not None:
            rec["number_format"] = nf if isinstance(nf, str) else f"built-in {nf}"
        if formula is not None:
            rec["formula"] = formula
            rec["refs"] = self._refs(formula)
            if not cached:
                rec["value_if_recalculated"] = jval(recalc)
                rec["display_if_recalculated"] = show(recalc, nf)
        self.cells[(r, c)] = rec
        return rec

    def v(self, addr, value, nf=None, **style):
        return self._put(addr, value, nf, style)

    def row(self, addr, values, nfs=None, **style):
        r, c = xl_cell_to_rowcol(addr)
        for j, val in enumerate(values):
            if val is not None:
                self._put(xl_rowcol_to_cell(r, c + j), val, nfs[j] if nfs else None, style)

    def f(self, addr, formula, value, nf=None, meaning=None, cached=True, **style):
        rec = self._put(addr, value, nf, style, formula=formula, cached=cached, recalc=value)
        if meaning:
            self.b.relations.append({"target": f"{self.name}!{addr}", "meaning": meaning,
                                     "formula": formula, "sources": rec["refs"]})
        return rec

    def m(self, rng, value, nf=None, formula=None, meaning=None, cached=True, **style):
        """Merged range; the value (or formula) sits in its top-left cell."""
        r1, c1, r2, c2 = *xl_cell_to_rowcol(rng.split(":")[0]), *xl_cell_to_rowcol(rng.split(":")[1])
        self.ws.merge_range(r1, c1, r2, c2, "", self.b.fmt(nf, **style))
        self.merged.append(rng)
        top = rng.split(":")[0]
        if formula is not None:
            rec = self.f(top, formula, value, nf, meaning, cached, **style)
        elif value is not None:
            rec = self._put(top, value, nf, style)
        else:
            return
        rec["merged"] = rng

    def _refs(self, formula: str) -> list[str]:
        out = []
        body = re.sub(r'"[^"]*"', '""', formula)
        for name in self.b.names:
            if re.search(rf"(?<![\w]){re.escape(name)}(?![\w])", body):
                out.append(name)
        for t in TABLE_REF.findall(body):
            out.append(f"{t[0]}[{t[1]}]")
        body = TABLE_REF.sub("", body)
        for m in REF.finditer(body):
            sheet = m.group(1) or m.group(2)
            ref = f"{m.group(3)}{m.group(4)}" + (f":{m.group(5)}{m.group(6)}" if m.group(5) else "")
            out.append(f"{sheet or self.name}!{ref}")
        return out

    # sheet properties
    def widths(self, spec: dict):
        for cols, w in spec.items():
            a, _, z = cols.partition(":")
            self.ws.set_column(f"{a}:{z or a}", w)

    def hide_row(self, n: int):  # 1-based
        self.ws.set_row(n - 1, None, None, {"hidden": True})
        self.hidden_rows.append(n)

    def hide_col(self, col: str, width=12):
        self.ws.set_column(f"{col}:{col}", width, None, {"hidden": True})
        self.hidden_cols.append(col)

    def print_area(self, rng: str):
        self.ws.print_area(rng)
        self.ws.fit_to_pages(1, 0)
        self.area = rng

    def image(self, addr, path, content, scale=1.0):
        self.ws.insert_image(addr, str(path), {"x_scale": scale, "y_scale": scale, "object_position": 3})
        self.images.append({"anchor": addr, "content": content})

    def textbox(self, addr, text, w=420, h=70):
        self.ws.insert_textbox(addr, text, {"width": w, "height": h, "font": {"name": "Noto Sans CJK JP", "size": 9},
                                            "line": {"color": "#555555"}})
        self.textboxes.append({"anchor": addr, "text": text})

    def comment(self, addr, text):
        self.ws.write_comment(addr, text, {"author": "担当者", "x_scale": 2, "y_scale": 1.5})
        self.comments.append({"addr": addr, "text": text})

    def validation(self, rng, items):
        self.ws.data_validation(rng, {"validate": "list", "source": items})
        self.validations.append({"range": rng, "list": items})

    def link(self, addr, target, text, **style):
        self.ws.write_url(addr, target, self.b.fmt(None, font_color="blue", underline=1, **style), text)
        r, c = xl_cell_to_rowcol(addr)
        self.cells[(r, c)] = {"addr": addr, "type": "text", "value": text, "display": text, "hyperlink": target}
        self.links.append({"addr": addr, "target": target})

    # what a reader should find
    def table(self, tid, rng, header_rows, columns, title, route, rows, note=""):
        self.b.tables.append({"id": tid, "sheet": self.name, "range": rng, "header_rows": header_rows,
                              "columns": columns, "data_rows": rows, "title": title, "route": route, "note": note})

    def region(self, rng, kind_, route, note=""):
        self.b.regions.append({"sheet": self.name, "range": rng, "kind": kind_, "route": route, "note": note})

    def expected(self) -> dict:
        return {"name": self.name, "state": self.state, "print_area": self.area, "hidden_rows": self.hidden_rows,
                "hidden_cols": self.hidden_cols, "merged": self.merged, "images": self.images,
                "textboxes": self.textboxes, "comments": self.comments, "validations": self.validations,
                "hyperlinks": self.links, "excel_tables": self.xtables,
                "cells": [self.cells[k] for k in sorted(self.cells)]}


HDR = {"bold": True, "bg_color": "#DDEBF7", "border": 1, "align": "center"}
BOX = {"border": 1}
WRAP = {"text_wrap": True, "valign": "top"}
BOLD = {"bold": True}


def items_table(s: Sheet, top: int, left: str, header: list[str], rows: list[list], nfs: list, amount_of=None):
    """Plain table: header at row `top` (1-based), rows below; amount_of=(qty col, price col, amount col)
    writes amount = qty * price as a formula. Returns (first data row, last data row)."""
    c0 = xl_cell_to_rowcol(left + "1")[1]
    s.row(xl_rowcol_to_cell(top - 1, c0), header, **HDR)
    for i, vals in enumerate(rows):
        r = top + 1 + i
        for j, val in enumerate(vals):
            addr = xl_rowcol_to_cell(r - 1, c0 + j)
            if amount_of and j == amount_of[2]:
                q, p = xl_rowcol_to_cell(r - 1, c0 + amount_of[0]), xl_rowcol_to_cell(r - 1, c0 + amount_of[1])
                s.f(addr, f"={q}*{p}", vals[amount_of[0]] * vals[amount_of[1]], nfs[j], **BOX)
            elif val is not None:
                s.v(addr, val, nfs[j], **BOX)
    return top + 1, top + len(rows)


# ---- images -------------------------------------------------------------------------------------------------------

def flow_png(path: Path, steps: list[str], title: str):
    font, small = ImageFont.truetype(FONT, 22), ImageFont.truetype(FONT, 18)
    w = 40 + len(steps) * 200
    im = Image.new("RGB", (w, 170), "white")
    d = ImageDraw.Draw(im)
    d.text((20, 10), title, fill="black", font=small)
    for i, s in enumerate(steps):
        x = 20 + i * 200
        d.rectangle([x, 60, x + 160, 140], outline="#1F4E79", width=3, fill="#EAF1FB")
        lines = s.split("\n")
        for k, line in enumerate(lines):
            d.text((x + 10, 70 + k * 30), line, fill="black", font=font)
        if i < len(steps) - 1:
            d.line([x + 162, 100, x + 196, 100], fill="#1F4E79", width=4)
            d.polygon([(x + 196, 100), (x + 186, 93), (x + 186, 107)], fill="#1F4E79")
    im.save(path)


def logo_png(path: Path, text: str):
    font = ImageFont.truetype(FONT, 26)
    im = Image.new("RGB", (330, 70), "white")
    d = ImageDraw.Draw(im)
    d.ellipse([8, 10, 58, 60], fill="#2E75B6")
    d.text((70, 18), text, fill="#1F3864", font=font)
    im.save(path)


# ---- A: Knowledge / Text ------------------------------------------------------------------------------------------

def a1(out, img):
    b = Book(out, "A1_社内FAQ.xlsx", group="Knowledge/Text", level=1, title="社内FAQ（総務・IT）",
             description="FAQ nội bộ: 1 sheet, 1 bảng Câu hỏi – Trả lời, một số câu trả lời có xuống dòng trong ô.",
             route="RAG",
             features=["1 sheet", "1 bảng từ A1", "chữ dài", "xuống dòng trong ô", "ngày yyyy/mm/dd"],
             tool_notes=["Mọi công cụ đọc được giá trị.",
                         "Câu trả lời có ký tự xuống dòng (\\n): khi chuyển sang CSV/Markdown dễ vỡ dòng; phải giữ nguyên trong ô.",
                         "Khi chia đoạn cho RAG nên giữ mỗi dòng (câu hỏi + câu trả lời) là một đoạn; chia theo số ký tự sẽ cắt rời câu hỏi và câu trả lời.",
                         "Cột ngày: pandas trả Timestamp, calamine trả date; openpyxl trả datetime."])
    s = b.sheet("FAQ")
    s.widths({"A": 6, "B": 12, "C": 36, "D": 60, "E": 12})
    faq = [("PC", "パスワードを忘れました。", "社内ポータルの「パスワード再設定」から再発行してください。\n再発行後、24時間以内に変更が必要です。"),
           ("PC", "ノートPCを社外に持ち出せますか？", "持ち出し申請書を提出し、上長の承認を得た場合のみ可能です。"),
           ("PC", "プリンターが見つかりません。", "ネットワーク設定で「3F複合機」を追加してください。\n解決しない場合は情報システム課（内線 210）へ。"),
           ("勤怠", "打刻を忘れた場合は？", "勤怠システムで「打刻修正申請」を行い、理由を入力してください。"),
           ("勤怠", "有給休暇は何日前までに申請しますか？", "原則として取得日の3営業日前までです。"),
           ("勤怠", "在宅勤務の上限日数は？", "週2日までです。部署により異なる場合があります。"),
           ("経費", "交通費の精算期限は？", "利用月の翌月10日までに申請してください。"),
           ("経費", "領収書を紛失しました。", "「領収書紛失届」を作成し、上長の確認印をもらってください。\n金額が5,000円を超える場合は経理課へ相談してください。"),
           ("総務", "名刺の発注方法は？", "総務ポータルの発注フォームから申し込みます。納期は約5営業日です。"),
           ("総務", "会議室の予約方法は？", "グループウェアの施設予約から登録してください。"),
           ("総務", "住所が変わりました。", "「住所変更届」と新しい通勤経路を14日以内に提出してください。"),
           ("IT", "社用スマートフォンを紛失しました。", "直ちに情報システム課へ連絡してください。遠隔ロックを行います。")]
    s.row("A1", ["No", "カテゴリ", "質問", "回答", "更新日"], **HDR)
    rng = random.Random(1)
    for i, (cat, q, a) in enumerate(faq, 1):
        d = dt.date(2025, rng.randint(1, 10), rng.randint(1, 28))
        s.row(f"A{i + 1}", [i, cat, q, a, d], [None, None, None, None, DATE], **WRAP)
    s.table("T1", f"A1:E{len(faq) + 1}", 1, ["No", "カテゴリ", "質問", "回答", "更新日"], "社内FAQ", "RAG", len(faq))
    s.region(f"A1:E{len(faq) + 1}", "qa_table", "RAG", "mỗi dòng là một cặp hỏi – đáp")
    return b.close()


def a2(out, img):
    b = Book(out, "A2_倉庫業務マニュアル.xlsx", group="Knowledge/Text", level=2, title="倉庫業務マニュアル",
             description="Sổ tay nghiệp vụ kho: mục lục có hyperlink tới các sheet, 2 sheet quy trình, bảng thuật ngữ, "
                         "1 sheet ẩn chứa bản cũ, 1 dòng ẩn, chữ có định dạng (rich text).",
             route="RAG",
             features=["nhiều sheet", "sheet ẩn (bản cũ)", "dòng ẩn", "hyperlink nội bộ", "rich text",
                       "header ở dòng 3"],
             tool_notes=["Sheet ẩn 「旧版_入荷手順」 là bản cũ: công cụ đọc ra như sheet thường; nếu đưa vào RAG sẽ trả lời theo quy trình cũ. Cần đọc trạng thái sheet (openpyxl, calamine có; pandas không).",
                         "Dòng 7 của 「出荷手順」 bị ẩn (bước đã bỏ): pandas và calamine không biết dòng ẩn.",
                         "Hyperlink ở 「目次」: chỉ openpyxl đọc được đích của link; pandas / calamine chỉ có chữ.",
                         "Header bắt đầu ở dòng 3 (dòng 1 là tiêu đề, dòng 2 là ngày cập nhật): pandas mặc định lấy dòng 1 làm header.",
                         "Rich text (một phần chữ in đậm): giá trị chữ không đổi, chỉ mất định dạng."])
    toc = b.sheet("目次")
    toc.widths({"A": 6, "B": 30, "C": 50})
    toc.v("A1", "倉庫業務マニュアル", **{"bold": True, "font_size": 14})
    toc.v("A2", "第3版　最終更新", **BOLD)
    toc.v("C2", dt.date(2025, 9, 1), DATE)
    toc.row("A4", ["章", "シート", "内容"], **HDR)
    chapters = [("入荷手順", "トラック到着から棚入れまで"), ("出荷手順", "ピッキングから出荷検品まで"), ("用語集", "倉庫で使う用語")]
    for i, (sh, desc) in enumerate(chapters, 1):
        toc.v(f"A{4 + i}", i)
        toc.link(f"B{4 + i}", f"internal:'{sh}'!A1", sh)
        toc.v(f"C{4 + i}", desc)
    toc.region("A1:C2", "title", "RAG")
    toc.table("T1", "A4:C7", 1, ["章", "シート", "内容"], "目次", "RAG", 3, "link tới các sheet")

    def steps(name, rows, hidden=None, title=""):
        s = b.sheet(name)
        s.widths({"A": 8, "B": 34, "C": 48, "D": 12})
        s.v("A1", title, **{"bold": True, "font_size": 13})
        s.v("A2", "更新日"), s.v("B2", dt.date(2025, 9, 1), DATE)
        s.row("A3", ["手順No", "作業", "注意点", "担当"], **HDR)
        for i, r in enumerate(rows):
            s.row(f"A{4 + i}", [i + 1, *r], **WRAP)
        if hidden:
            s.hide_row(hidden)
        s.table("T1", f"A3:D{3 + len(rows)}", 1, ["手順No", "作業", "注意点", "担当"], title, "RAG", len(rows),
                f"dòng {hidden} bị ẩn: bước đã bỏ, không phải quy trình hiện hành" if hidden else "")
        return s

    steps("入荷手順", [("車両の受付", "入館証を発行し、到着時刻を記録する。", "受付"),
                     ("荷降ろし", "フォークリフト作業は有資格者のみ。", "作業員"),
                     ("検品", "伝票と数量を照合し、破損があれば写真を撮る。", "検品担当"),
                     ("ラベル貼付", "ロケーションラベルを外箱の右上に貼る。", "作業員"),
                     ("棚入れ", "重い物は下段、先入れ先出しを守る。", "作業員")], title="入荷手順")
    s = steps("出荷手順", [("出荷指示の確認", "当日15時までの指示を当日出荷とする。", "事務"),
                         ("ピッキング", "ハンディ端末でスキャンしながら取り出す。", "作業員"),
                         ("検品", "数量と品番をダブルチェックする。", "検品担当"),
                         ("手書き伝票の作成", "（廃止）システム伝票に移行済み。", "事務"),
                         ("梱包", "緩衝材は箱の隙間がなくなるまで入れる。", "作業員"),
                         ("積込み", "配送ルート順に積み込む。", "ドライバー")], hidden=7, title="出荷手順")
    s.ws.write_rich_string("C8", "緩衝材は", b.fmt(None, bold=True, font_color="red"), "箱の隙間がなくなるまで",
                           "入れる。", b.fmt(None, **WRAP))
    s.cells[xl_cell_to_rowcol("C8")]["rich_text"] = True
    g = b.sheet("用語集")
    g.widths({"A": 16, "B": 60})
    g.row("A1", ["用語", "意味"], **HDR)
    terms = [("ロケーション", "棚の住所。例: A-03-2 は A列3番棚の2段目。"), ("先入れ先出し", "先に入荷した物から出荷すること（FIFO）。"),
             ("ピッキング", "出荷する商品を棚から取り出す作業。"), ("検品", "数量・品番・状態を確認する作業。")]
    for i, t in enumerate(terms):
        g.row(f"A{2 + i}", list(t), **WRAP)
    g.table("T1", f"A1:B{1 + len(terms)}", 1, ["用語", "意味"], "用語集", "RAG", len(terms))
    old = b.sheet("旧版_入荷手順", hidden=True)
    old.widths({"A": 8, "B": 34, "C": 48})
    old.v("A1", "入荷手順（第2版・廃止）", **BOLD)
    old.row("A2", ["手順No", "作業", "注意点"], **HDR)
    for i, r in enumerate([("車両の受付", "到着時刻は紙の台帳に記入する。"), ("検品", "数量のみ確認する。")]):
        old.row(f"A{3 + i}", [i + 1, *r])
    old.table("T1", "A2:C4", 1, ["手順No", "作業", "注意点"], "旧版", "ignore", 2, "sheet ẩn, bản cũ")
    old.region("A1:C4", "outdated", "ignore", "sheet ẩn: không dùng làm câu trả lời hiện hành")
    return b.close()


def a3(out, img):
    b = Book(out, "A3_コーヒーマシンお手入れガイド.xlsx", group="Knowledge/Text", level=3,
             title="業務用コーヒーマシン お手入れガイド",
             description="Hướng dẫn bảo dưỡng máy: tiêu đề mục là ô gộp ngang, các bước là chữ gộp nhiều cột, dòng trống "
                         "giữa các mục, một bảng nhỏ nằm giữa văn bản, comment chứa điều kiện bổ sung; sheet thứ hai có header 2 cấp.",
             route="RAG",
             features=["ô gộp ngang (đoạn văn)", "tiêu đề mục", "bảng nằm giữa văn bản", "comment", "header 2 cấp",
                       "nhiều sheet"],
             tool_notes=["Đoạn văn gộp B:F: pandas đặt chữ ở cột B, các cột C–F là NaN; nếu không biết vùng gộp sẽ tưởng là bảng 5 cột thưa.",
                         "Cấu trúc mục (1. / 2. / 3.) chỉ nhận ra qua ô gộp, chữ đậm và dòng trống; không công cụ nào trả về 'mục'.",
                         "Bảng 「部品 / 頻度 / 方法」 nằm giữa văn bản: công cụ đoán bảng dễ gộp nó với các đoạn văn trên/dưới.",
                         "Comment ở D15 và B6 chứa điều kiện quan trọng (nước cứng, dùng chất tẩy): chỉ openpyxl đọc comment.",
                         "Sheet 「トラブル対応」 có header 2 cấp (対処 → 利用者 / サービス担当): đọc 1 dòng header sẽ mất tầng trên."])
    s = b.sheet("お手入れ")
    s.widths({"A": 5, "B:F": 16})
    s.m("A1:F1", "業務用コーヒーマシン　お手入れガイド", **{"bold": True, "font_size": 14, "align": "center"})
    s.m("A2:F2", "対象機種: CM-500 シリーズ　／　改訂: 2025年8月", **{"align": "right"})
    r = 4
    sections = [("1. 毎日のお手入れ", ["営業終了後、電源を切り、本体が冷めてから作業してください。",
                                    "ドリップトレイとカストラを取り外し、中性洗剤で洗います。",
                                    "スチームノズルは使用のたびに濡れ布巾で拭き、空吹かしをします。"]),
                ("2. 週1回のお手入れ", ["抽出ユニットを取り外し、ぬるま湯で洗います。",
                                     "専用洗浄剤を使った自動洗浄プログラムを実行します（約15分）。"])]
    sec_rows = []
    for title, lines in sections:
        s.m(f"A{r}:F{r}", title, **{"bold": True, "bg_color": "#F2F2F2"})
        sec_rows.append(r)
        start = r
        for k, line in enumerate(lines, 1):
            r += 1
            s.v(f"A{r}", k, **{"align": "center"})
            s.m(f"B{r}:F{r}", line, **WRAP)
        s.region(f"A{start}:F{r}", "text_section", "RAG", title)
        r += 2  # blank row between sections
    s.comment("B6", "塩素系の洗剤は使用しないでください（部品が変色します）。")
    s.m(f"A{r}:F{r}", "3. 部品ごとの交換・清掃の目安", **{"bold": True, "bg_color": "#F2F2F2"})
    r += 1
    head = r
    s.row(f"B{r}", ["部品", "頻度", "方法"], **HDR)
    s.m(f"D{r}:F{r}", "方法", **HDR)
    parts = [("浄水フィルター", "3か月", "カートリッジを交換する"), ("ガスケット", "6か月", "サービス担当に依頼する"),
             ("給水タンク", "毎日", "水を入れ替え、内側を洗う")]
    for p in parts:
        r += 1
        s.row(f"B{r}", list(p[:2]), **BOX)
        s.m(f"D{r}:F{r}", p[2], **BOX)
    s.comment(f"D{head + 1}", "硬水地域では1か月ごとに交換してください。")
    s.table("T1", f"B{head}:F{r}", 1, ["部品", "頻度", "方法"], "部品ごとの目安", "RAG", len(parts),
            "bảng nằm giữa văn bản; cột 方法 gộp D:F")
    s.region(f"A{head - 1}:F{r}", "table_in_text", "RAG")
    r += 2
    s.m(f"A{r}:F{r}", "※ 不明な点は保守窓口（0120-000-000）までお問い合わせください。", **WRAP)
    s.region(f"A{r}:F{r}", "note", "RAG")

    t = b.sheet("トラブル対応")
    t.widths({"A": 22, "B": 26, "C": 28, "D": 28})
    t.m("A1:A2", "症状", **HDR)
    t.m("B1:B2", "主な原因", **HDR)
    t.m("C1:D1", "対処", **HDR)
    t.row("C2", ["利用者", "サービス担当"], **HDR)
    trouble = [("抽出が遅い", "フィルターの詰まり", "フィルターを交換する", "ポンプ圧を点検する"),
               ("スチームが出ない", "ノズルの詰まり", "ノズル先端を針で掃除する", "ボイラーを点検する"),
               ("水漏れ", "ガスケットの劣化", "使用を中止する", "ガスケットを交換する")]
    for i, row in enumerate(trouble):
        t.row(f"A{3 + i}", list(row), **WRAP, border=1)
    t.table("T1", "A1:D5", 2, ["症状", "主な原因", "対処/利用者", "対処/サービス担当"], "トラブル対応", "RAG", 3,
            "header 2 cấp")
    return b.close()


def a4(out, img):
    flow = img / "a4_flow.png"
    flow_png(flow, ["申請", "上長承認", "経理確認", "支払\n(月末)"], "経費精算の流れ")
    b = Book(out, "A4_経費精算規程.xlsx", group="Knowledge/Text", level=4, title="経費精算規程",
             description="Quy định thanh toán chi phí, bố cục 方眼紙 (32 cột hẹp): các điều khoản là chữ gộp nhiều cột "
                         "và nhiều dòng, bảng phụ cấp có ô gộp, thông báo sửa đổi chỉ nằm trong text box, sơ đồ quy trình "
                         "chỉ có trong ảnh, ghi chú nội bộ nằm ngoài vùng in.",
             route="RAG (+ bảng mức phụ cấp → Rules)",
             features=["方眼紙", "ô gộp nhiều dòng", "text box", "ảnh có chữ", "ngoài vùng in", "comment", "bảng có ô gộp"],
             tool_notes=["Text box chứa thông báo sửa đổi (mức trần khách sạn mới): openpyxl, pandas, calamine đều không đọc; phải đọc XML drawing. Nếu bỏ qua, RAG trả lời theo mức cũ.",
                         "Sơ đồ quy trình chỉ có trong ảnh: không công cụ đọc Excel nào lấy được chữ; cần OCR / VLM.",
                         "方眼紙: mỗi điều khoản là một ô gộp A:AF qua 2–3 dòng; pandas thấy 32 cột gần như trống.",
                         "Cột AH (ngoài vùng in) là ghi chú nội bộ về khác biệt với quy định cũ: không in ra, không nên đưa vào câu trả lời cho người ngoài.",
                         "Bảng 日当: hàng tiêu đề và cột 役職 là ô gộp; số nằm ở ô trái-trên của từng vùng gộp."])
    s = b.sheet("規程")
    s.widths({"A:AF": 2.6, "AG": 2, "AH": 40})
    s.m("A1:AF2", "経費精算規程", **{"bold": True, "font_size": 16, "align": "center"})
    s.m("V3:AF3", "制定 2023年4月1日", **{"align": "right"})
    arts = [("第1条（目的）", "この規程は、従業員が業務のために立て替えた経費の精算方法を定める。"),
            ("第2条（申請期限）", "経費は、発生した月の翌月10日までに精算システムで申請する。期限を過ぎた申請は、上長の理由書がある場合に限り受け付ける。"),
            ("第3条（宿泊費）", "宿泊費は実費とし、1泊あたりの上限は国内12,000円、海外20,000円とする。"),
            ("第4条（日当）", "出張日当は次の表のとおりとする。日帰り出張は半額とする。")]
    r = 5
    for head, text in arts:
        s.m(f"A{r}:AF{r}", head, **BOLD)
        s.m(f"A{r + 1}:AF{r + 2}", text, **WRAP)
        s.region(f"A{r}:AF{r + 2}", "article", "RAG", head)
        r += 4
    top = r
    s.m(f"A{r}:J{r + 1}", "役職", **HDR)
    s.m(f"K{r}:AF{r}", "日当（円／日）", **HDR)
    s.m(f"K{r + 1}:U{r + 1}", "国内", **HDR)
    s.m(f"V{r + 1}:AF{r + 1}", "海外", **HDR)
    rates = [("部長以上", 3000, 6000), ("課長", 2500, 5000), ("一般", 2000, 4000)]
    for i, (pos, dom, ov) in enumerate(rates):
        rr = r + 2 + i
        s.m(f"A{rr}:J{rr}", pos, **BOX)
        s.m(f"K{rr}:U{rr}", dom, YEN, **BOX)
        s.m(f"V{rr}:AF{rr}", ov, YEN, **BOX)
    s.table("T1", f"A{top}:AF{top + 4}", 2, ["役職", "日当/国内", "日当/海外"], "日当", "Rules", 3,
            "bảng mức phụ cấp; mọi ô đều là vùng gộp")
    s.region(f"A{top}:AF{top + 4}", "rate_table", "Rules")
    s.comment(f"K{top + 2}", "2026年度に見直し予定（人事部）")
    r = top + 6
    s.m(f"A{r}:AF{r}", "第5条（精算の流れ）", **BOLD)
    s.image(f"A{r + 1}", flow, "経費精算の流れ: 申請 → 上長承認 → 経理確認 → 支払(月末)", 0.75)
    s.region(f"A{r}:AF{r + 7}", "image_flow", "RAG", "nội dung chỉ có trong ảnh")
    r += 9
    s.textbox(f"A{r}", "【改定のお知らせ】2026年4月1日より、第3条の国内宿泊費の上限を12,000円から14,000円に変更します。", 460, 50)
    s.region(f"A{r}:AF{r + 3}", "textbox_notice", "RAG", "thông báo sửa đổi chỉ có trong text box")
    s.v("AH5", "【社内メモ】旧規程との差分", **BOLD)
    s.v("AH6", "第2条: 期限を翌月末→翌月10日に短縮", **WRAP)
    s.v("AH7", "第3条: 海外上限を18,000円→20,000円", **WRAP)
    s.region("AH5:AH7", "internal_note_outside_print", "ignore", "ngoài vùng in")
    s.print_area(f"A1:AF{r + 3}")
    return b.close()


# ---- B: Structured ------------------------------------------------------------------------------------------------

def b1(out, img):
    b = Book(out, "B1_文具商品マスタ.xlsx", group="Structured", level=1, title="文具 商品マスタ",
             description="Danh mục sản phẩm văn phòng phẩm: 1 sheet, header ở dòng 1, 40 dòng dữ liệu.",
             route="DB", features=["1 sheet", "1 bảng từ A1", "mã dạng chữ", "số nguyên", "ngày"],
             tool_notes=["Trường hợp dễ nhất: pandas.read_excel đọc thẳng thành DataFrame.",
                         "Cột 単価 có định dạng #,##0: giá trị là số (1200), chữ hiển thị là 1,200."])
    s = b.sheet("商品マスタ")
    s.widths({"A": 10, "B": 26, "C": 10, "D": 9, "E": 8, "F": 12})
    cols = ["商品コード", "商品名", "カテゴリ", "単価", "在庫数", "登録日"]
    s.row("A1", cols, **HDR)
    rng = random.Random(2)
    kinds = {"筆記具": ["ボールペン 0.5mm 黒", "ボールペン 0.7mm 赤", "シャープペン 0.5mm", "蛍光ペン 黄", "油性マーカー 太字"],
             "紙製品": ["コピー用紙 A4 500枚", "ノート B5 30枚", "付箋 75mm角", "封筒 長形3号 100枚", "方眼ノート A5"],
             "事務用品": ["ホッチキス 10号", "ステープル針 10号", "クリップ 大", "はさみ 170mm", "テープのり"],
             "ファイル": ["クリアファイル A4 10枚", "フラットファイル A4", "リングファイル 2穴", "ドキュメントボックス", "バインダー A4"]}
    n = 0
    for cat, names in kinds.items():
        for nm in names:
            for variant in ("", " (10個)"):
                n += 1
                price = rng.choice([110, 150, 198, 280, 350, 480, 650, 980, 1200, 1650]) * (8 if variant else 1)
                s.row(f"A{n + 1}", [f"ST-{n:04d}", nm + variant, cat, price, rng.randint(0, 400),
                                    dt.date(2024, rng.randint(1, 12), rng.randint(1, 28))],
                      [None, None, None, INT, None, DATE])
    s.table("T1", f"A1:F{n + 1}", 1, cols, "商品マスタ", "DB", n)
    s.region(f"A1:F{n + 1}", "master_table", "DB")
    return b.close()


def b2(out, img):
    b = Book(out, "B2_顧客リスト.xlsx", group="Structured", level=2, title="顧客リスト（工具販売）",
             description="Danh sách khách hàng: tiêu đề ở trên, header ở dòng 4; mã khách hàng là số hiển thị có số 0 ở đầu; "
                         "mã bưu chính và số điện thoại là chữ; ngày 和暦 (định dạng dựng sẵn 58 và định dạng tự khai báo); "
                         "%; bool; ô trống; cột ẩn ghi chú nội bộ; sheet ẩn khách ngừng giao dịch.",
             route="DB",
             features=["header ở dòng 4", "số hiển thị có số 0 ở đầu", "chữ dạng số", "ngày 和暦 (built-in 58)",
                       "ngày 和暦 (format tự khai báo)", "%", "bool", "ô trống", "cột ẩn", "sheet ẩn", "freeze pane",
                       "autofilter"],
             tool_notes=["顧客番号 là số 123 với định dạng 00000 → Excel hiển thị 00123. Công cụ trả 123; nếu dùng làm khoá so với hệ thống khác (\"00123\") sẽ không khớp.",
                         "郵便番号 / 電話番号 là chữ: phải giữ số 0 ở đầu; nếu đọc qua CSV rồi suy kiểu sẽ mất số 0.",
                         "取引開始日 dùng định dạng ngày dựng sẵn 58 của Excel tiếng Nhật: openpyxl và pandas(openpyxl) trả số seri (vd 45658), calamine trả ngày.",
                         "最終取引日 dùng định dạng 和暦 tự khai báo ([$-411]ggge…): openpyxl nhận là ngày.",
                         "Header ở dòng 4: pandas cần header=3.",
                         "Cột J 内部メモ bị ẩn và sheet 「取引停止」 bị ẩn: pandas / calamine không báo cột ẩn; pandas không báo sheet ẩn.",
                         "取引中 là bool TRUE/FALSE; 割引率 là 0.05 hiển thị 5%."])
    s = b.sheet("顧客一覧")
    s.widths({"A": 10, "B": 24, "C": 10, "D": 14, "E": 16, "F": 16, "G": 8, "H": 8, "I": 10})
    s.v("A1", "顧客一覧（2025年11月末時点）", **{"bold": True, "font_size": 13})
    s.v("A2", "作成: 営業部")
    cols = ["顧客番号", "会社名", "郵便番号", "電話番号", "取引開始日", "最終取引日", "割引率", "取引中", "担当", "内部メモ"]
    s.row("A4", cols, **HDR)
    rng = random.Random(3)
    names = ["北斗建設", "みなと設備", "青葉工務店", "白樺電工", "東和プラント", "さくら住設", "大地土木", "丸山製作所",
             "光陽メンテナンス", "旭テック", "富士見リフォーム", "清流工業"]
    staff = ["佐藤", "鈴木", "高橋", None]
    for i, nm in enumerate(names):
        r = 5 + i
        start = dt.date(2025, rng.randint(1, 6), rng.randint(1, 28)) if i % 3 else dt.date(2024 - i % 4, rng.randint(5, 12), rng.randint(1, 28))
        if start < dt.date(2019, 5, 1) or start.year == 2019:
            start = dt.date(2021, 4, 1)
        last = dt.date(2025, rng.randint(7, 11), rng.randint(1, 28))
        tel = f"0{rng.randint(11, 99)}-{rng.randint(100, 999)}-{rng.randint(1000, 9999)}" if i != 4 else "0120-123-456"
        vals = [101 + i * 7, f"株式会社{nm}", f"{rng.randint(0, 999):03d}-{rng.randint(0, 9999):04d}", tel, start, last,
                Decimal(rng.choice(["0", "0.03", "0.05", "0.1"])), i % 5 != 3, staff[i % 4],
                "支払遅延あり" if i == 6 else None]
        s.row(f"A{r}", vals, [ZP5, None, TEXT, TEXT, JP58, WAREKI, PCT, None, None, None])
    last_row = 4 + len(names)
    s.hide_col("J")
    s.ws.freeze_panes(4, 0)
    s.ws.autofilter(f"A4:J{last_row}")
    s.region("A1:A2", "title", "ignore", "tiêu đề, không phải dữ liệu")
    s.table("T1", f"A4:J{last_row}", 1, cols, "顧客一覧", "DB", len(names), "cột J ẩn (内部メモ)")
    t = b.sheet("取引停止", hidden=True)
    t.row("A1", ["顧客番号", "会社名", "停止日", "理由"], **HDR)
    t.row("A2", [87, "株式会社旧川商事", dt.date(2025, 3, 31), "廃業"], [ZP5, None, DATE, None])
    t.row("A3", [95, "有限会社山辺工機", dt.date(2025, 7, 15), "与信超過"], [ZP5, None, DATE, None])
    t.table("T1", "A1:D3", 1, ["顧客番号", "会社名", "停止日", "理由"], "取引停止", "DB", 2, "sheet ẩn")
    return b.close()


def b3(out, img):
    b = Book(out, "B3_園芸資材卸価格表.xlsx", group="Structured", level=3, title="園芸資材 卸価格表",
             description="Bảng giá sỉ vật tư làm vườn: header 2 cấp (価格 / 数量別単価), cột カテゴリ gộp dọc nhiều dòng, "
                         "giá sỉ và giá hội viên là công thức nhân với hệ số đặt ở sheet 「設定」 qua named range.",
             route="DB",
             features=["header 2 cấp", "ô gộp dọc", "công thức", "named range", "tham chiếu khác sheet", "tiêu đề trên bảng"],
             tool_notes=["Cột カテゴリ gộp dọc: chỉ dòng đầu của mỗi nhóm có giá trị; pandas cho NaN ở các dòng sau, phải fill-down theo vùng gộp.",
                         "Header 2 cấp ở dòng 4–5: đọc 1 dòng header sẽ ra tên cột như 'Unnamed: 5' hoặc mất chữ 価格(円).",
                         "卸価格 = ROUND(定価*卸掛率,0) với 卸掛率 là named range trỏ sang 設定!B2: pandas / calamine chỉ có giá trị đã lưu; muốn biết quy tắc phải đọc công thức (openpyxl) và named range.",
                         "Sheet 「設定」 là tham số, không phải bảng giá: không nên nhập vào DB như sản phẩm."])
    cfg = b.sheet("設定")
    cfg.widths({"A": 14, "B": 10, "C": 30})
    cfg.row("A1", ["項目", "値", "説明"], **HDR)
    cfg.row("A2", ["卸掛率", Decimal("0.7"), "定価に対する卸価格の割合"], [None, PCT, None])
    cfg.row("A3", ["会員掛率", Decimal("0.85"), "定価に対する会員価格の割合"], [None, PCT, None])
    cfg.row("A4", ["改定日", dt.date(2025, 10, 1), ""], [None, DATE, None])
    b.name("卸掛率", "設定!$B$2")
    b.name("会員掛率", "設定!$B$3")
    cfg.table("T1", "A1:C4", 1, ["項目", "値", "説明"], "設定", "Rules", 3, "tham số dùng trong công thức")
    s = b.sheet("価格表")
    s.widths({"A": 10, "B": 9, "C": 22, "D": 10, "E:J": 10})
    s.v("A1", "園芸資材 卸価格表（2025年10月改定）", **{"bold": True, "font_size": 13})
    s.v("A2", "単位: 円（税抜）")
    for col, h in zip("ABCD", ["カテゴリ", "品番", "品名", "規格"]):
        s.m(f"{col}4:{col}5", h, **HDR)
    s.m("E4:G4", "価格（円）", **HDR)
    s.m("H4:J4", "数量別単価（卸）", **HDR)
    s.row("E5", ["定価", "卸価格", "会員価格", "1〜9", "10〜49", "50以上"], **HDR)
    data = {"培養土": [("GS-101", "野菜用培養土", "25L", 980), ("GS-102", "花用培養土", "25L", 1080), ("GS-103", "多肉植物用土", "5L", 650)],
            "肥料": [("GF-201", "緩効性化成肥料", "1kg", 720), ("GF-202", "液体肥料", "500ml", 560)],
            "鉢・プランター": [("GP-301", "プラ鉢 6号", "18cm", 240), ("GP-302", "長方形プランター", "65cm", 1480),
                          ("GP-303", "素焼き鉢 5号", "15cm", 390), ("GP-304", "ハンギングバスケット", "25cm", 1250)]}
    r = 6
    for cat, items in data.items():
        s.m(f"A{r}:A{r + len(items) - 1}", cat, **{"border": 1, "valign": "top"}) if len(items) > 1 else s.v(f"A{r}", cat, **BOX)
        for code, nm, spec, price in items:
            s.row(f"B{r}", [code, nm, spec], **BOX)
            s.v(f"E{r}", price, INT, **BOX)
            ws_ = rnd(price * Decimal("0.7"))
            s.f(f"F{r}", f"=ROUND(E{r}*卸掛率,0)", ws_, INT, "卸価格 = 定価 × 卸掛率", **BOX)
            s.f(f"G{r}", f"=ROUND(E{r}*会員掛率,0)", rnd(price * Decimal("0.85")), INT, "会員価格 = 定価 × 会員掛率", **BOX)
            s.f(f"H{r}", f"=F{r}", ws_, INT, **BOX)
            s.f(f"I{r}", f"=ROUND(F{r}*0.95,0)", rnd(ws_ * Decimal("0.95")), INT, "10〜49個 = 卸価格 × 95%", **BOX)
            s.f(f"J{r}", f"=ROUND(F{r}*0.9,0)", rnd(ws_ * Decimal("0.9")), INT, "50個以上 = 卸価格 × 90%", **BOX)
            r += 1
    s.region("A1:A2", "title", "ignore")
    s.table("T1", f"A4:J{r - 1}", 2, ["カテゴリ", "品番", "品名", "規格", "価格（円）/定価", "価格（円）/卸価格",
                                      "価格（円）/会員価格", "数量別単価（卸）/1〜9", "数量別単価（卸）/10〜49",
                                      "数量別単価（卸）/50以上"], "卸価格表", "DB", r - 6,
            "カテゴリ gộp dọc: mỗi dòng dữ liệu thuộc nhóm của vùng gộp chứa nó")
    return b.close()


def b4(out, img):
    b = Book(out, "B4_アパレル在庫表.xlsx", group="Structured", level=4, title="アパレル在庫表",
             description="Tồn kho may mặc: Excel Table (ListObject) có dòng tổng SUBTOTAL và cột tính bằng structured "
                         "reference; một số 在庫数 nhập dạng chữ nên dòng tổng bị thiếu; bảng tổng hợp theo size đặt cạnh "
                         "(cách 1 cột trống) dùng SUMIFS; sheet tra giá có ô #N/A; data validation; định dạng có điều kiện.",
             route="DB",
             features=["Excel Table (ListObject)", "structured reference", "dòng tổng (SUBTOTAL)", "số lưu dạng chữ",
                       "2 bảng cạnh nhau trong 1 sheet", "SUMIFS", "ô lỗi #N/A", "data validation", "định dạng có điều kiện"],
             tool_notes=["Dòng tổng của Table (SUBTOTAL) nằm ngay dưới dữ liệu: nếu nhập cả sheet vào DB sẽ thành một 'sản phẩm' tên trống.",
                         "3 ô 在庫数 (F6, F13, F21) là chữ (\"6\"): Excel vẫn nhân được nên 在庫金額 đúng, nhưng SUBTOTAL bỏ qua chữ nên tổng 在庫数 thiếu {TEXT_SUM} (đây là dữ liệu thật của file, không phải lỗi đọc). Công cụ trả str cho các ô này; kiểu cột bị lẫn.",
                         "在庫金額 dùng structured reference (在庫表[[#This Row],[単価]]): openpyxl trả nguyên chuỗi công thức; muốn biết ô nào phải hiểu cú pháp Table.",
                         "Bảng 「サイズ別集計」 ở cột J–L cùng dòng với Table: pandas gộp cả hai thành một DataFrame có cột trống ở giữa.",
                         "python-calamine đọc được Table theo tên (from_path(..., load_tables=True), get_table_by_name): trả 24 dòng dữ liệu, bỏ header và dòng tổng; openpyxl có ws.tables (chỉ vùng, không tách dữ liệu).",
                         "Sheet 「価格改定」: VLOOKUP không thấy mã → #N/A. openpyxl trả chuỗi '#N/A'; python-calamine 0.9.1 trả chuỗi rỗng (mất lỗi, trông như ô trống).",
                         "Data validation (danh sách 販売中/廃番/予約) chỉ openpyxl đọc."])
    s = b.sheet("在庫")
    s.widths({"A": 10, "B": 22, "C": 8, "D": 6, "E": 9, "F": 8, "G": 12, "H": 9, "I": 3, "J": 8, "K": 10, "L": 12})
    s.v("A1", "在庫表（2025年11月15日時点）", **{"bold": True, "font_size": 13})
    cols = ["SKU", "品名", "カラー", "サイズ", "単価", "在庫数", "在庫金額", "状態"]
    rng = random.Random(4)
    items = []
    for nm, price in [("ベーシックTシャツ", 1990), ("オックスフォードシャツ", 3990), ("チノパンツ", 4990), ("パーカー", 5490)]:
        for color in ("白", "紺"):
            for size in ("S", "M", "L"):
                items.append((nm, color, size, price))
    text_rows = {2, 9, 17}
    first, last = 4, 3 + len(items)
    total_row = last + 1
    s.ws.add_table(f"A3:H{total_row}", {"name": "在庫表", "total_row": True, "style": "Table Style Light 9",
                                         "columns": [{"header": "SKU", "total_string": "合計"}, {"header": "品名"},
                                                     {"header": "カラー"}, {"header": "サイズ"}, {"header": "単価"},
                                                     {"header": "在庫数", "total_function": "sum"},
                                                     {"header": "在庫金額", "total_function": "sum"}, {"header": "状態"}]})
    s.xtables.append({"name": "在庫表", "range": f"A3:H{total_row}", "header_row": 3, "total_row": total_row})
    for j, h in enumerate(cols):
        s.cells[(2, j)] = {"addr": xl_rowcol_to_cell(2, j), "type": "text", "value": h, "display": h}
    qty_num_sum, amount_sum, text_sum, by_size = 0, 0, 0, {"S": 0, "M": 0, "L": 0}
    for i, (nm, color, size, price) in enumerate(items):
        r = first + i
        qty = rng.randint(0, 40)
        sku = f"AP-{1000 + i * 3}"
        state = "廃番" if i in (5, 6) else "予約" if i == 22 else "販売中"
        s.row(f"A{r}", [sku, nm, color, size, price], [None, None, None, None, INT])
        if i in text_rows:
            text_sum += qty
            s.v(f"F{r}", str(qty))
            s.cells[xl_cell_to_rowcol(f"F{r}")]["note"] = "số lưu dạng chữ"
        else:
            s.v(f"F{r}", qty)
            qty_num_sum += qty
        amt = price * qty
        amount_sum += amt
        by_size[size] += amt
        s.f(f"G{r}", "=在庫表[[#This Row],[単価]]*在庫表[[#This Row],[在庫数]]", amt, INT)
        s.v(f"H{r}", state)
    s.v(f"A{total_row}", "合計")
    s.f(f"F{total_row}", "=SUBTOTAL(109,在庫表[在庫数])", qty_num_sum, None, "在庫数の合計（文字の在庫数は含まれない）")
    s.f(f"G{total_row}", "=SUBTOTAL(109,在庫表[在庫金額])", amount_sum, INT, "在庫金額の合計")
    b.meta["tool_notes"] = [n.replace("{TEXT_SUM}", str(text_sum)) for n in b.meta["tool_notes"]]
    s.validation(f"H{first}:H{last}", ["販売中", "廃番", "予約"])
    s.ws.conditional_format(f"F{first}:F{last}", {"type": "cell", "criteria": "<", "value": 5,
                                                  "format": b.wb.add_format({"font_color": "#C00000"})})
    s.row("J3", ["サイズ", "SKU数", "在庫金額"], **HDR)
    for k, size in enumerate(("S", "M", "L")):
        r = 4 + k
        s.v(f"J{r}", size, **BOX)
        s.f(f"K{r}", f'=COUNTIF(在庫表[サイズ],J{r})', 8, None, **BOX)
        s.f(f"L{r}", f"=SUMIFS(在庫表[在庫金額],在庫表[サイズ],J{r})", by_size[size], INT, f"サイズ{size}の在庫金額", **BOX)
    s.region("A1", "title", "ignore")
    s.table("T1", f"A3:H{last}", 1, cols, "在庫表", "DB", len(items),
            f"Excel Table 在庫表; dòng {total_row} là dòng tổng, không phải dữ liệu; F{first + 2}, F{first + 9}, F{first + 17} là chữ")
    s.region(f"A{total_row}:H{total_row}", "total_row", "ignore", "dòng tổng của Table")
    s.table("T2", "J3:L6", 1, ["サイズ", "SKU数", "在庫金額"], "サイズ別集計", "ignore", 3,
            "bảng tổng hợp tính từ T1, nằm cạnh T1")
    p = b.sheet("価格改定")
    p.widths({"A": 10, "B": 10, "C": 10})
    p.row("A1", ["SKU", "新単価", "現単価"], **HDR)
    for i, sku in enumerate(["AP-1000", "AP-1012", "AP-9999", "AP-1030"]):
        r = 2 + i
        p.v(f"A{r}", sku)
        p.v(f"B{r}", [2190, 4290, 990, 5290][i], INT)
        idx = next((k for k in range(len(items)) if f"AP-{1000 + k * 3}" == sku), None)
        p.f(f"C{r}", f"=VLOOKUP(A{r},在庫表[[SKU]:[単価]],5,FALSE)", items[idx][3] if idx is not None else "#N/A", INT)
    p.table("T1", "A1:C5", 1, ["SKU", "新単価", "現単価"], "価格改定", "DB", 4, "C4 là #N/A (mã không có trong 在庫表)")
    return b.close()


# ---- C: Semi-structured -------------------------------------------------------------------------------------------

def tax_block(s: Sheet, r: int, label_col: str, val_col: str, sub_formula: str, sub: int, rate=Decimal("0.1"),
              nf=YEN, merge_label=None, merge_val=None):
    """小計 / 消費税 / 合計 rows starting at row r; returns the total."""
    tax = int(rdown(sub * rate))

    def put(row, label, formula, value, meaning):
        if merge_label:
            s.m(f"{label_col}{row}:{merge_label}{row}", label, **{"bold": True, "border": 1})
        else:
            s.v(f"{label_col}{row}", label, **{"bold": True, "border": 1})
        if merge_val:
            s.m(f"{val_col}{row}:{merge_val}{row}", value, nf, formula=formula, meaning=meaning, **BOX)
        else:
            s.f(f"{val_col}{row}", formula, value, nf, meaning, **BOX)

    put(r, "小計", sub_formula, sub, "小計 = 明細金額の合計")
    put(r + 1, f"消費税（{int(rate * 100)}%）", f"=ROUNDDOWN({val_col}{r}*{int(rate * 100)}%,0)", tax, "消費税 = 小計 × 税率（切捨て）")
    put(r + 2, "合計", f"={val_col}{r}+{val_col}{r + 1}", sub + tax, "合計 = 小計 + 消費税")
    return sub + tax


def c1(out, img):
    b = Book(out, "C1_印刷簡易見積書.xlsx", group="Semi-structured", level=1, title="印刷 簡易見積書",
             description="Báo giá in ấn đơn giản: khối thông tin đầu (cặp nhãn – giá trị), 1 bảng hạng mục, "
                         "小計 / 消費税 / 合計 là công thức ngay dưới bảng. Không có ô gộp.",
             route="JSON",
             features=["khối thông tin đầu (nhãn: giá trị)", "1 bảng hạng mục", "dòng tổng dưới bảng", "công thức đơn giản", "thuế 10%"],
             tool_notes=["Khối đầu (宛先, 見積番号, 発行日) là cặp ô nhãn – giá trị nằm cạnh nhau, không phải bảng: pandas đọc thành các dòng có nhiều NaN.",
                         "Dòng 小計 / 消費税 / 合計 nằm ngay dưới bảng hạng mục và dùng cột 金額: công cụ đoán bảng thường gộp chúng vào bảng như hạng mục.",
                         "Giá trị đã lưu của công thức có sẵn trong file: calamine / pandas đọc được số; openpyxl cần data_only=True."])
    s = b.sheet("見積書")
    s.widths({"A": 5, "B": 30, "C": 8, "D": 6, "E": 10, "F": 12})
    s.v("A1", "御見積書", **{"bold": True, "font_size": 16})
    s.v("A3", "株式会社サンプル商事　御中", **BOLD)
    s.v("E3", "見積番号"), s.v("F3", "P-25-0412")
    s.v("E4", "発行日"), s.v("F4", dt.date(2025, 11, 12), DATE)
    s.v("A6", "件名"), s.v("B6", "会社案内パンフレット印刷")
    s.region("A1:F6", "header_block", "JSON", "宛先, 見積番号, 発行日, 件名")
    rows = [[1, "A4 中綴じ 16ページ フルカラー", 500, "部", 320, None], [2, "デザイン修正（2回まで）", 1, "式", 30000, None],
            [3, "表紙 PP加工", 500, "部", 25, None], [4, "色校正", 1, "回", 8000, None], [5, "配送（都内1か所）", 1, "式", 3500, None]]
    top, last = items_table(s, 8, "A", ["No", "品名", "数量", "単位", "単価", "金額"], rows,
                            [None, None, INT, None, YEN, YEN], amount_of=(2, 4, 5))
    sub = sum(r[2] * r[4] for r in rows)
    tax_block(s, last + 1, "E", "F", f"=SUM(F{top}:F{last})", sub)
    s.table("T1", f"A8:F{last}", 1, ["No", "品名", "数量", "単位", "単価", "金額"], "見積明細", "JSON", len(rows))
    s.region(f"E{last + 1}:F{last + 3}", "totals", "JSON", "小計 / 消費税 / 合計")
    return b.close()


def c2(out, img):
    b = Book(out, "C2_ケータリング請求書.xlsx", group="Semi-structured", level=2, title="ケータリング 請求書",
             description="Hoá đơn catering 2 sheet: 「明細」 có thuế suất 8% (đồ ăn) và 10% (thuê dụng cụ, phí dịch vụ) "
                         "trộn lẫn, 1 dòng ẩn là ghi chú nội bộ; 「請求書」 tổng hợp bằng SUMIF sang sheet 明細, ngày 和暦.",
             route="JSON",
             features=["2 sheet", "công thức khác sheet", "SUMIF", "2 thuế suất (8% / 10%)", "dòng ẩn", "ngày 和暦 (built-in 58)"],
             tool_notes=["Tổng trên 「請求書」 lấy từ sheet 「明細」 bằng SUMIF theo thuế suất: đọc riêng từng sheet thì không biết quan hệ; cần đọc công thức.",
                         "Thuế không cố định 10%: phải tách theo thuế suất in trên từng dòng (8% và 10%).",
                         "Dòng 9 của 「明細」 bị ẩn (ghi chú nội bộ, không có tiền): pandas / calamine đọc như một dòng hạng mục.",
                         "請求日 dùng định dạng ngày 58: openpyxl trả số seri."])
    s = b.sheet("請求書")  # first sheet, as in a real file; filled after 明細
    d = b.sheet("明細")
    d.widths({"A": 12, "B": 30, "C": 8, "D": 10, "E": 12, "F": 8})
    cols = ["日付", "内容", "数量", "単価", "金額", "税率"]
    d.row("A1", cols, **HDR)
    lines = [(dt.date(2025, 10, 3), "幕の内弁当", 40, 1200, "0.08"), (dt.date(2025, 10, 3), "お茶 500ml", 40, 150, "0.08"),
             (dt.date(2025, 10, 3), "配膳スタッフ（2名×3時間）", 6, 3500, "0.1"),
             (dt.date(2025, 10, 10), "オードブル盛合せ", 5, 8000, "0.08"), (dt.date(2025, 10, 10), "保温ポット貸出", 4, 1500, "0.1"),
             (dt.date(2025, 10, 10), "（社内メモ）次回から配送料改定予定", None, None, None),
             (dt.date(2025, 10, 24), "サンドイッチセット", 30, 900, "0.08"), (dt.date(2025, 10, 24), "テーブルクロス貸出", 6, 800, "0.1"),
             (dt.date(2025, 10, 24), "配送料", 1, 2000, "0.1")]
    sums = {"0.08": 0, "0.1": 0}
    for i, (day, what, q, p, rate) in enumerate(lines):
        r = 2 + i
        d.v(f"A{r}", day, DATE)
        d.v(f"B{r}", what)
        if q is None:
            continue
        d.v(f"C{r}", q, INT)
        d.v(f"D{r}", p, INT)
        d.f(f"E{r}", f"=C{r}*D{r}", q * p, INT)
        d.v(f"F{r}", Decimal(rate), PCT)
        sums[rate] += q * p
    d.hide_row(7)
    last = 1 + len(lines)
    d.table("T1", f"A1:F{last}", 1, cols, "請求明細", "JSON", len(lines) - 1, "dòng 7 ẩn: ghi chú nội bộ, không phải hạng mục")
    d.region("A7:F7", "hidden_internal_note", "ignore")
    s.widths({"A": 22, "B": 16, "C": 14})
    s.v("A1", "請求書", **{"bold": True, "font_size": 16})
    s.v("A3", "株式会社サンプル企画　御中", **BOLD)
    s.v("B4", "請求日"), s.v("C4", dt.date(2025, 10, 31), JP58)
    s.v("B5", "請求番号"), s.v("C5", "INV-2510-033")
    s.region("A1:C5", "header_block", "JSON")
    s.row("A7", ["区分", "対象金額", "消費税"], **HDR)
    t8, t10 = int(rdown(sums["0.08"] * Decimal("0.08"))), int(rdown(sums["0.1"] * Decimal("0.1")))
    s.v("A8", "8%対象（軽減税率）", **BOX)
    s.f("B8", f"=SUMIF(明細!F2:F{last},0.08,明細!E2:E{last})", sums["0.08"], YEN, "8%対象 = 明細のうち税率8%の金額合計", **BOX)
    s.f("C8", "=ROUNDDOWN(B8*0.08,0)", t8, YEN, "8%の消費税", **BOX)
    s.v("A9", "10%対象", **BOX)
    s.f("B9", f"=SUMIF(明細!F2:F{last},0.1,明細!E2:E{last})", sums["0.1"], YEN, "10%対象 = 明細のうち税率10%の金額合計", **BOX)
    s.f("C9", "=ROUNDDOWN(B9*0.1,0)", t10, YEN, "10%の消費税", **BOX)
    s.v("A10", "合計", **{"bold": True, "border": 1})
    s.f("B10", "=B8+B9", sums["0.08"] + sums["0.1"], YEN, "税抜合計", **BOX)
    s.f("C10", "=C8+C9", t8 + t10, YEN, "消費税合計", **BOX)
    s.v("A12", "ご請求金額（税込）", **{"bold": True, "font_size": 12})
    s.f("B12", "=B10+C10", sums["0.08"] + sums["0.1"] + t8 + t10, YEN, "請求金額 = 税抜合計 + 消費税", **BOLD)
    s.table("T1", "A7:C10", 1, ["区分", "対象金額", "消費税"], "税率別内訳", "JSON", 3, "dòng 10 là tổng")
    s.region("A12:B12", "grand_total", "JSON")
    return b.close()


def c3(out, img):
    b = Book(out, "C3_造園工事見積書.xlsx", group="Semi-structured", level=3, title="造園工事 見積書",
             description="Báo giá thi công cảnh quan 1 sheet: khối đầu dùng ô gộp; 2 bảng xếp chồng (A. 植栽工事, "
                         "B. 資材・運搬費) có cùng header 2 cấp và tiểu kế riêng; tên hạng mục gộp nhiều cột; dòng giảm giá "
                         "là số âm; khối ghi chú gộp nhiều dòng; có vùng in.",
             route="JSON",
             features=["ô gộp", "header 2 cấp", "2 bảng xếp chồng trong 1 sheet", "tiểu kế từng bảng", "giảm giá (số âm)",
                       "khối ghi chú gộp", "vùng in"],
             tool_notes=["Hai bảng có cùng header, xếp chồng, cách nhau 1 dòng trống: công cụ đoán bảng hoặc gộp làm một, hoặc tách sai ở dòng trống; tiểu kế của bảng A dễ bị coi là hạng mục.",
                         "品名 gộp B:D, 規格 gộp E:F: pandas cho NaN ở cột C, D, F.",
                         "値引き là số âm có định dạng -¥: phải giữ dấu âm; tổng sau giảm giá = A + B + 値引き.",
                         "Khối 備考 gộp A:I qua 3 dòng chứa điều kiện (hiệu lực 30 ngày, không gồm cây chết sau bàn giao): là văn bản, không phải hạng mục."])
    s = b.sheet("見積書")
    s.widths({"A": 5, "B:D": 9, "E:F": 8, "G": 7, "H": 6, "I": 11, "J": 13})
    s.m("A1:J1", "御　見　積　書", **{"bold": True, "font_size": 16, "align": "center"})
    s.m("A3:E3", "グリーンヒルズ管理組合　御中", **{"bold": True, "bottom": 1})
    s.m("G3:H3", "見積番号"), s.m("I3:J3", "L-2025-078")
    s.m("G4:H4", "発行日"), s.m("I4:J4", dt.date(2025, 11, 5), DATE)
    s.m("A5:B5", "工事名"), s.m("C5:J5", "エントランス植栽改修工事")
    s.region("A1:J5", "header_block", "JSON")

    def block(top, title, rows):
        s.m(f"A{top}:J{top}", title, **{"bold": True, "bg_color": "#E2EFDA"})
        h = top + 1
        for col, name in (("A", "No"), ("B", "品名"), ("E", "規格"), ("G", "数量"), ("H", "単位")):
            rng_ = {"A": f"A{h}:A{h + 1}", "B": f"B{h}:D{h + 1}", "E": f"E{h}:F{h + 1}", "G": f"G{h}:G{h + 1}",
                    "H": f"H{h}:H{h + 1}"}[col]
            s.m(rng_, name, **HDR)
        s.m(f"I{h}:J{h}", "金額（円）", **HDR)
        s.row(f"I{h + 1}", ["単価", "金額"], **HDR)
        r = h + 2
        for i, (nm, spec, q, unit, p) in enumerate(rows, 1):
            s.v(f"A{r}", i, **BOX)
            s.m(f"B{r}:D{r}", nm, **BOX)
            s.m(f"E{r}:F{r}", spec, **BOX)
            s.v(f"G{r}", q, **BOX)
            s.v(f"H{r}", unit, **BOX)
            s.v(f"I{r}", p, INT, **BOX)
            s.f(f"J{r}", f"=G{r}*I{r}", q * p, INT, **BOX)
            r += 1
        sub = sum(x[2] * x[4] for x in rows)
        s.m(f"A{r}:I{r}", f"{title[:2]}小計", **{"bold": True, "border": 1, "align": "right"})
        s.f(f"J{r}", f"=SUM(J{h + 2}:J{r - 1})", sub, INT, f"{title} の小計", **{"bold": True, "border": 1})
        return h, r, sub

    plant = [("シマトネリコ", "H2.5m", 3, "本", 28000), ("ヤマボウシ", "H2.0m", 2, "本", 22000),
             ("タマリュウ", "10ポット", 30, "束", 1200), ("既存樹木撤去", "根株含む", 4, "本", 9500)]
    mat = [("改良土", "15L袋", 40, "袋", 850), ("バークチップ", "40L", 12, "袋", 1600), ("運搬費", "2tダンプ", 2, "台", 18000)]
    h1, s1r, sub1 = block(7, "A. 植栽工事", plant)
    h2, s2r, sub2 = block(s1r + 2, "B. 資材・運搬費", mat)
    s.table("T1", f"A{h1}:J{s1r - 1}", 2, ["No", "品名", "規格", "数量", "単位", "金額（円）/単価", "金額（円）/金額"],
            "A. 植栽工事", "JSON", len(plant), f"tiểu kế ở dòng {s1r}")
    s.table("T2", f"A{h2}:J{s2r - 1}", 2, ["No", "品名", "規格", "数量", "単位", "金額（円）/単価", "金額（円）/金額"],
            "B. 資材・運搬費", "JSON", len(mat), f"tiểu kế ở dòng {s2r}")
    r = s2r + 2
    disc = -15000
    s.m(f"F{r}:I{r}", "工事費計（A+B）", **{"bold": True, "border": 1})
    s.f(f"J{r}", f"=J{s1r}+J{s2r}", sub1 + sub2, INT, "工事費計 = A小計 + B小計", **BOX)
    s.m(f"F{r + 1}:I{r + 1}", "お値引き", **{"border": 1})
    s.v(f"J{r + 1}", disc, YEN, **BOX)
    s.m(f"F{r + 2}:I{r + 2}", "税抜合計", **{"bold": True, "border": 1})
    net = sub1 + sub2 + disc
    s.f(f"J{r + 2}", f"=J{r}+J{r + 1}", net, INT, "税抜合計 = 工事費計 + 値引き", **BOX)
    s.m(f"F{r + 3}:I{r + 3}", "消費税（10%）", **{"border": 1})
    tax = int(rdown(net * Decimal("0.1")))
    s.f(f"J{r + 3}", f"=ROUNDDOWN(J{r + 2}*0.1,0)", tax, INT, "消費税 = 税抜合計 × 10%（切捨て）", **BOX)
    s.m(f"F{r + 4}:I{r + 4}", "税込合計", **{"bold": True, "border": 1})
    s.f(f"J{r + 4}", f"=J{r + 2}+J{r + 3}", net + tax, YEN, "税込合計", **{"bold": True, "border": 1})
    s.region(f"F{r}:J{r + 4}", "totals", "JSON", "tổng có giảm giá âm")
    n = r + 6
    s.m(f"A{n}:I{n + 2}", "備考：本見積の有効期限は発行日より30日間です。植栽後の枯れ保証は引渡し後6か月とし、"
                         "台風等の自然災害による損傷は対象外とします。", **WRAP, border=1)
    s.region(f"A{n}:I{n + 2}", "notes", "RAG", "điều kiện báo giá")
    s.print_area(f"A1:J{n + 2}")
    return b.close()


def c4(out, img):
    logo = img / "c4_logo.png"
    logo_png(logo, "サンプル空調サービス")
    b = Book(out, "C4_空調保守見積書_方眼紙.xlsx", group="Semi-structured", level=4, title="業務用空調 保守見積書（方眼紙）",
             description="Báo giá bảo trì điều hoà kiểu 方眼紙 (60 cột hẹp): bảng 「月額保守費」 và 「初期費用」 nằm cạnh "
                         "nhau trên cùng các dòng, header 2 cấp; mọi ô đều gộp; ô tóm tắt ở trên tham chiếu xuống tổng; "
                         "bảng giá vốn nội bộ nằm ngoài vùng in; điều kiện chỉ có trong text box; logo là ảnh; 1 comment; "
                         "1 ô #DIV/0!; 1 công thức không lưu kết quả.",
             route="JSON",
             features=["方眼紙", "2 bảng cạnh nhau cùng dòng", "header 2 cấp", "mọi ô gộp", "tham chiếu ngược lên ô tóm tắt",
                       "ngoài vùng in (giá vốn)", "text box", "ảnh logo", "comment", "ô lỗi #DIV/0!", "công thức không lưu kết quả",
                       "dòng trống trong bảng", "ngày 和暦 (built-in 58)"],
             tool_notes=["Hai bảng (月額 bên trái A:S, 初期 bên phải U:AN) dùng chung dòng 19–27: mọi công cụ đọc theo dòng đều trộn hạng mục của hai bảng vào một dòng. Đây là lỗi 'gộp khối' điển hình.",
                         "Mỗi giá trị nằm ở ô trái-trên của vùng gộp 3–10 cột: pandas thấy bảng 60 cột thưa.",
                         "Bảng 原価 (AP:BH) nằm ngoài vùng in A1:AN46: không có trên bản PDF; là dữ liệu nội bộ (giá vốn, lãi gộp).",
                         "Ô BG31 (粗利率 tổng) có công thức nhưng không lưu kết quả: calamine / pandas / openpyxl(data_only) trả rỗng; LibreOffice tính lại sẽ ra số.",
                         "BG28: hạng mục miễn phí (単価 0) → 粗利率 = #DIV/0!. openpyxl trả '#DIV/0!'; python-calamine 0.9.1 trả chuỗi rỗng.",
                         "Điều kiện báo giá (hiệu lực, phạm vi) chỉ có trong text box: không công cụ nào trong 3 công cụ chính đọc được.",
                         "Ô tóm tắt 月額合計 / 初期費用合計 ở dòng 9 là công thức trỏ xuống dòng 31: cùng một số xuất hiện 2 lần; không được cộng đôi.",
                         "発行日 dùng định dạng ngày 58: openpyxl trả số seri."])
    s = b.sheet("御見積書")
    s.widths({"A:BH": 2.4})
    s.m("A1:AN2", "御　見　積　書", **{"bold": True, "font_size": 16, "align": "center"})
    s.image("AG1", logo, "Logo: サンプル空調サービス", 0.45)
    s.m("A4:R5", "株式会社サンプル物流　御中", **{"bold": True, "font_size": 12, "bottom": 1})
    s.m("AC4:AF4", "見積番号"), s.m("AG4:AN4", "AC-2025-1187")
    s.m("AC5:AF5", "発行日"), s.m("AG5:AN5", dt.date(2025, 11, 14), JP58)
    s.m("AC6:AF6", "担当"), s.m("AG6:AN6", "設備営業部 田中")
    s.m("A7:R7", "下記のとおりお見積り申し上げます。")
    s.region("A1:AN7", "header_block", "JSON")
    s.m("A18:S18", "月額保守費", **HDR)
    s.m("U18:AN18", "初期費用", **HDR)
    for rng_, name in (("A19:J19", "内容"), ("K19:L19", "台数"), ("M19:O19", "単価"), ("P19:S19", "金額"),
                       ("U19:AD19", "内容"), ("AE19:AF19", "数量"), ("AG19:AI19", "単価"), ("AJ19:AN19", "金額")):
        s.m(rng_, name, **HDR)
    monthly = [("定期点検（月1回）", 4, 6500), ("フィルター清掃", 4, 2200), ("遠隔監視サービス", 1, 9800),
               ("緊急出動（基本料）", 1, 5000), ("消耗品交換（定額）", 4, 800)]
    initial = [("現地調査", 1, 15000), ("監視センサー取付", 4, 12000), ("通信ユニット設置", 1, 28000),
               ("初回点検（無償）", 1, 0), ("ドレン配管洗浄", 4, 9500), ("取扱説明", 1, 5000)]
    rows = range(20, 28)
    msum = isum = 0
    for k, r in enumerate(rows):
        if k < len(monthly):
            nm, q, p = monthly[k]
            s.m(f"A{r}:J{r}", nm, **BOX)
            s.m(f"K{r}:L{r}", q, **BOX)
            s.m(f"M{r}:O{r}", p, INT, **BOX)
            s.m(f"P{r}:S{r}", q * p, INT, formula=f"=K{r}*M{r}", **BOX)
            msum += q * p
        else:
            for rng_ in (f"A{r}:J{r}", f"K{r}:L{r}", f"M{r}:O{r}", f"P{r}:S{r}"):
                s.m(rng_, None, **BOX)
        if k < len(initial):
            nm, q, p = initial[k]
            s.m(f"U{r}:AD{r}", nm, **BOX)
            s.m(f"AE{r}:AF{r}", q, **BOX)
            s.m(f"AG{r}:AI{r}", p, INT, **BOX)
            s.m(f"AJ{r}:AN{r}", q * p, INT, formula=f"=AE{r}*AG{r}", **BOX)
            isum += q * p
        else:
            for rng_ in (f"U{r}:AD{r}", f"AE{r}:AF{r}", f"AG{r}:AI{r}", f"AJ{r}:AN{r}"):
                s.m(rng_, None, **BOX)
    s.comment("M21", "2025年4月より単価改定（+5%）")
    mt, it = int(rdown(msum * Decimal("0.1"))), int(rdown(isum * Decimal("0.1")))
    for r, label, mf, mv, if_, iv in ((29, "小計", "=SUM(P20:S27)", msum, "=SUM(AJ20:AN27)", isum),
                                      (30, "消費税（10%）", "=ROUNDDOWN(P29*0.1,0)", mt, "=ROUNDDOWN(AJ29*0.1,0)", it),
                                      (31, "合計（税込）", "=P29+P30", msum + mt, "=AJ29+AJ30", isum + it)):
        s.m(f"K{r}:O{r}", label, **{"bold": True, "border": 1})
        s.m(f"P{r}:S{r}", mv, YEN, formula=mf, meaning=f"月額 {label}", **BOX)
        s.m(f"AE{r}:AI{r}", label, **{"bold": True, "border": 1})
        s.m(f"AJ{r}:AN{r}", iv, YEN, formula=if_, meaning=f"初期費用 {label}", **BOX)
    s.m("A9:H10", "月額合計（税込）", **{"bold": True, "border": 1, "bg_color": "#FFF2CC"})
    s.m("I9:R10", msum + mt, YEN, formula="=P31", meaning="上部の月額合計 = 月額表の合計（同じ数値）",
        **{"bold": True, "border": 1, "font_size": 12})
    s.m("U9:AB10", "初期費用合計（税込）", **{"bold": True, "border": 1, "bg_color": "#FFF2CC"})
    s.m("AC9:AN10", isum + it, YEN, formula="=AJ31", meaning="上部の初期費用合計 = 初期費用表の合計（同じ数値）",
        **{"bold": True, "border": 1, "font_size": 12})
    s.region("A9:AN10", "summary_box", "JSON", "lặp lại tổng của dòng 31, không cộng thêm")
    s.table("T1", "A18:S27", 2, ["内容", "台数", "単価", "金額"], "月額保守費", "JSON", len(monthly),
            "kỳ tính tiền: hằng tháng; nằm cùng dòng với T2; dòng 25–27 trống")
    s.table("T2", "U18:AN27", 2, ["内容", "数量", "単価", "金額"], "初期費用", "JSON", len(initial),
            "kỳ tính tiền: một lần; nằm cùng dòng với T1; dòng 26 là hạng mục 0 円")
    s.region("K29:S31", "totals", "JSON", "tổng của 月額保守費")
    s.region("AE29:AN31", "totals", "JSON", "tổng của 初期費用")
    s.textbox("A34", "【お見積条件】有効期限: 発行日より30日間。対象機器: 室内機4台・室外機1台。"
                     "部品代・冷媒補充は別途お見積りとなります。", 520, 60)
    s.region("A34:AN38", "textbox_conditions", "RAG", "điều kiện chỉ có trong text box")
    s.m("A41:AN44", "備考：契約期間は1年間（自動更新）。点検日は事前にご相談のうえ決定いたします。", **WRAP, border=1)
    s.region("A41:AN44", "notes", "RAG")
    s.print_area("A1:AN46")
    # internal cost table, outside the print area
    s.m("AP18:BH18", "【社内用】原価・粗利", **HDR)
    for rng_, name in (("AP19:AU19", "項目"), ("AV19:AX19", "原価単価"), ("AY19:AZ19", "数量"), ("BA19:BC19", "原価計"),
                       ("BD19:BF19", "粗利"), ("BG19:BH19", "粗利率")):
        s.m(rng_, name, **HDR)
    costs = [4200, 1300, 6100, 2500, 450, 9000, 7600, 17500, 0, 5200, 2000]
    src = [(f"P{20 + k}", f"K{20 + k}") for k in range(len(monthly))] + [(f"AJ{20 + k}", f"AE{20 + k}") for k in range(len(initial))]
    names = [m[0] for m in monthly] + [i[0] for i in initial]
    qtys = [m[1] for m in monthly] + [i[1] for i in initial]
    sales = [m[1] * m[2] for m in monthly] + [i[1] * i[2] for i in initial]
    for k in range(11):
        r = 20 + k
        cost = costs[k] * qtys[k]
        gp = sales[k] - cost
        s.m(f"AP{r}:AU{r}", names[k], **BOX)
        s.m(f"AV{r}:AX{r}", costs[k], INT, **BOX)
        s.m(f"AY{r}:AZ{r}", qtys[k], formula=f"={src[k][1]}", meaning="数量 = 見積表の数量", **BOX)
        s.m(f"BA{r}:BC{r}", cost, INT, formula=f"=AV{r}*AY{r}", **BOX)
        s.m(f"BD{r}:BF{r}", gp, INT, formula=f"={src[k][0]}-BA{r}", meaning="粗利 = 見積金額 − 原価計", **BOX)
        ratio = "#DIV/0!" if sales[k] == 0 else Decimal(gp) / Decimal(sales[k])
        s.m(f"BG{r}:BH{r}", ratio, PCT1, formula=f"=BD{r}/{src[k][0]}", **BOX)
    tc, tg, ts = sum(c * q for c, q in zip(costs, qtys)), sum(sales) - sum(c * q for c, q in zip(costs, qtys)), sum(sales)
    s.m("AP31:AZ31", "合計", **{"bold": True, "border": 1})
    s.m("BA31:BC31", tc, INT, formula="=SUM(BA20:BC30)", meaning="原価合計", **BOX)
    s.m("BD31:BF31", tg, INT, formula="=SUM(BD20:BF30)", meaning="粗利合計", **BOX)
    s.m("BG31:BH31", Decimal(tg) / Decimal(ts), PCT1, formula="=BD31/(P29+AJ29)", meaning="粗利率（全体）",
        cached=False, **BOX)
    s.region("AP18:BH31", "internal_cost_outside_print", "ignore",
             "giá vốn nội bộ ngoài vùng in; BG28 #DIV/0!; BG31 không lưu kết quả")
    return b.close()


# ---- D: Mixed content ---------------------------------------------------------------------------------------------

def d1(out, img):
    b = Book(out, "D1_写真スタジオ料金表.xlsx", group="Mixed", level=1, title="写真スタジオ 料金表",
             description="Bảng giá studio ảnh: 1 bảng giá ở trên, dưới là các dòng lưu ý (※...) viết ở cột A, cách nhau 1 dòng trống.",
             route="DB (bảng giá) + RAG (lưu ý)",
             features=["bảng + văn bản trong 1 sheet", "văn bản tràn sang cột bên (chỉ nằm ở cột A)", "giá đã gồm thuế"],
             tool_notes=["pandas đọc các dòng lưu ý như dòng dữ liệu của bảng (cột プラン có chữ dài, các cột khác NaN).",
                         "Chữ lưu ý hiển thị tràn sang B–C nhưng thật ra chỉ nằm ở ô A: đúng với mọi công cụ, chỉ cần không suy ra cột.",
                         "Cần tách tại dòng trống: phần trên vào DB, phần dưới vào RAG."])
    s = b.sheet("料金表")
    s.widths({"A": 20, "B": 40, "C": 14})
    s.row("A1", ["プラン", "内容", "料金（税込）"], **HDR)
    plans = [("七五三ベーシック", "撮影1着・データ5カット", 16500), ("七五三プレミアム", "撮影2着・データ全カット・台紙1冊", 38500),
             ("証明写真", "撮影・データ1カット・プリント4枚", 2200), ("家族写真", "撮影・データ10カット", 22000),
             ("ペット撮影", "撮影・データ5カット", 13200), ("出張撮影（2時間）", "カメラマン1名・データ全カット", 44000)]
    for i, p in enumerate(plans):
        s.row(f"A{2 + i}", list(p), [None, None, YEN], **BOX)
    end = 1 + len(plans)
    s.table("T1", f"A1:C{end}", 1, ["プラン", "内容", "料金（税込）"], "料金表", "DB", len(plans))
    notes = ["※ 土日祝は各プラン 3,300円 の休日料金が加算されます。", "※ 衣装レンタルは1着 5,500円 です（七五三プランは1着目無料）。",
             "※ キャンセルは撮影日の3日前まで無料、それ以降は料金の50%を申し受けます。", "※ データはご来店から2週間以内にお渡しします。"]
    for i, t in enumerate(notes):
        s.v(f"A{end + 2 + i}", t)
    s.region(f"A{end + 2}:A{end + 1 + len(notes)}", "notes", "RAG", "lưu ý, điều kiện cộng thêm phí")
    return b.close()


def d2(out, img):
    b = Book(out, "D2_配送料ルール.xlsx", group="Mixed", level=2, title="配送料ルール",
             description="Quy tắc phí giao hàng: bảng ma trận khu vực × khoảng cân nặng, sheet quy tắc viết bằng chữ, "
                         "sheet ví dụ tính phí bằng công thức INDEX/MATCH/COUNTIF + IF (quy tắc vừa có ở dạng chữ vừa ở dạng công thức).",
             route="DB (ma trận) + Rules (quy tắc, công thức)",
             features=["bảng ma trận (cross table)", "header là khoảng giá trị (〜5kg)", "dòng ẩn (cận trên)", "named range",
                       "INDEX/MATCH/COUNTIF", "IF lồng", "bool", "quy tắc dạng chữ", "nhiều sheet"],
             tool_notes=["Bảng ma trận: header cột là khoảng cân nặng (〜2kg …), header dòng là khu vực; muốn vào DB phải chuyển thành dạng dài (khu vực, cận trên, phí).",
                         "Dòng 2 (ẩn) chứa cận trên dạng số 2/5/10/20 mà công thức dùng; chữ 〜5kg chỉ để người đọc. Công cụ không báo dòng ẩn sẽ tưởng là một khu vực tên trống.",
                         "Quy tắc 'trên 10.000 yên miễn phí', 'đảo xa +1.000', 'hàng lạnh +300' có cả ở dạng chữ (sheet ルール) và trong công thức (sheet 計算例): chỉ đọc giá trị sẽ mất phần công thức.",
                         "Named range 送料_本体 / 送料_地域 / 送料_上限: chỉ openpyxl đọc được định nghĩa."])
    t = b.sheet("送料表")
    t.widths({"A": 12, "B:E": 10})
    regions = ["北海道", "東北", "関東", "中部", "近畿", "九州"]
    bounds = [2, 5, 10, 20]
    fees = {"北海道": [1200, 1500, 1900, 2600], "東北": [900, 1100, 1500, 2100], "関東": [700, 900, 1200, 1700],
            "中部": [750, 950, 1250, 1800], "近畿": [800, 1000, 1350, 1900], "九州": [1000, 1250, 1650, 2300]}
    t.row("A1", ["地域＼重量", "〜2kg", "〜5kg", "〜10kg", "〜20kg"], **HDR)
    t.row("B2", bounds)
    t.v("A2", "上限(kg)")
    t.hide_row(2)
    for i, rg in enumerate(regions):
        t.v(f"A{3 + i}", rg, **BOX)
        t.row(f"B{3 + i}", fees[rg], [INT] * 4, **BOX)
    last = 2 + len(regions)
    b.name("送料_本体", f"送料表!$B$3:$E${last}")
    b.name("送料_地域", f"送料表!$A$3:$A${last}")
    b.name("送料_上限", "送料表!$B$2:$E$2")
    t.table("T1", f"A1:E{last}", 1, ["地域", "〜2kg", "〜5kg", "〜10kg", "〜20kg"], "送料表", "DB", len(regions),
            "bảng ma trận; dòng 2 ẩn chứa cận trên dùng cho công thức")
    r_ = b.sheet("ルール")
    r_.widths({"A": 6, "B": 70})
    r_.row("A1", ["No", "ルール"], **HDR)
    rules = ["送料は「送料表」の地域と重量（上限以下の最初の欄）で決まる。", "商品金額が10,000円以上の場合、送料は無料とする。",
             "離島への配送は、送料無料の場合も含めて1,000円を加算する。", "クール便は300円を加算する。",
             "20kgを超える荷物は個別見積りとする。"]
    for i, x in enumerate(rules):
        r_.row(f"A{2 + i}", [i + 1, x], **WRAP)
    r_.table("T1", f"A1:B{1 + len(rules)}", 1, ["No", "ルール"], "配送ルール", "Rules", len(rules))
    c = b.sheet("計算例")
    c.widths({"A": 10, "B": 10, "C": 12, "D": 9, "E": 7, "F": 10})
    c.row("A1", ["地域", "重量(kg)", "商品金額", "クール便", "離島", "送料"], **HDR)
    ex = [("関東", Decimal("3.5"), 6800, False, False), ("北海道", Decimal("1.2"), 12500, True, False),
          ("九州", Decimal("8"), 4200, True, True), ("近畿", Decimal("2"), 9999, False, False)]
    for i, (rg, w, amt, cool, island) in enumerate(ex):
        r = 2 + i
        c.row(f"A{r}", [rg, w, amt, cool, island], [None, DEC1, INT, None, None], **BOX)
        col = sum(1 for x in bounds if x < w)
        base = 0 if amt >= 10000 else fees[rg][col]
        fee = base + (300 if cool else 0) + (1000 if island else 0)
        c.f(f"F{r}", f'=IF(C{r}>=10000,0,INDEX(送料_本体,MATCH(A{r},送料_地域,0),COUNTIF(送料_上限,"<"&B{r})+1))'
                     f"+IF(D{r},300,0)+IF(E{r},1000,0)", fee, INT, "送料 = 送料表(地域, 重量) / 1万円以上無料 + クール便 + 離島",
            **BOX)
    c.table("T1", "A1:F5", 1, ["地域", "重量(kg)", "商品金額", "クール便", "離島", "送料"], "計算例", "Rules", 4,
            "cột F là công thức thể hiện quy tắc; B5 = 2kg đúng biên → cột 〜2kg")
    return b.close()


def d3(out, img):
    b = Book(out, "D3_学習塾料金と割引.xlsx", group="Mixed", level=3, title="学習塾 料金・割引ルール",
             description="Học phí trung tâm luyện thi: bảng học phí header 2 cấp và cột 学年 gộp dọc; sheet quy tắc giảm giá "
                         "(bảng + đoạn giải thích gộp + comment ngoại lệ); sheet tính mẫu dùng INDEX/MATCH qua sheet trợ giúp ẩn, "
                         "IF lồng và MIN để giới hạn tổng giảm giá.",
             route="DB (học phí) + Rules (giảm giá, cách tính) + RAG (giải thích)",
             features=["header 2 cấp", "ô gộp dọc", "comment chứa ngoại lệ", "đoạn văn gộp", "sheet trợ giúp ẩn",
                       "INDEX/MATCH", "IF lồng / MIN", "công thức khác sheet", "%"],
             tool_notes=["Bảng 月謝: 学年 gộp dọc (小学生 / 中学生 / 高校生) và header 2 cấp (月謝（税込）→ 週1/週2/週3): cần fill-down và ghép header.",
                         "Quy tắc giảm giá nằm ở 3 nơi: bảng 割引 (tỷ lệ), đoạn giải thích gộp (chỉ áp cho 月謝, không áp cho 教材費), comment ở C4 (ngoại lệ: anh chị em chỉ tính từ người thứ hai). Chỉ đọc giá trị ô sẽ mất comment.",
                         "Sheet 「_lookup」 ẩn là bảng trợ giúp (khoá 学年+コース) cho MATCH, không phải dữ liệu nghiệp vụ.",
                         "Tổng giảm giá bị giới hạn 15% bằng MIN trong công thức, không có chữ nào ghi điều này ngoài công thức → chỉ công cụ đọc công thức (openpyxl) mới thấy."])
    p = b.sheet("月謝")
    p.widths({"A": 10, "B": 14, "C:E": 10, "F": 12})
    p.m("A1:A2", "学年", **HDR)
    p.m("B1:B2", "コース", **HDR)
    p.m("C1:E1", "月謝（税込）", **HDR)
    p.m("F1:F2", "教材費（年額）", **HDR)
    p.row("C2", ["週1回", "週2回", "週3回"], **HDR)
    fees = {"小学生": [("算数・国語", 9900, 17600, 24200, 12000), ("中学受験", 15400, 28600, 39600, 24000)],
            "中学生": [("5教科", 14300, 26400, 36300, 18000), ("高校受験", 16500, 30800, 42900, 22000)],
            "高校生": [("英数", 17600, 33000, 45100, 20000), ("大学受験", 19800, 37400, 51700, 28000)]}
    r = 3
    keys = []
    for grade, rows in fees.items():
        p.m(f"A{r}:A{r + len(rows) - 1}", grade, **{"border": 1, "valign": "top"})
        for course, w1, w2, w3, mat in rows:
            p.v(f"B{r}", course, **BOX)
            p.row(f"C{r}", [w1, w2, w3, mat], [INT] * 4, **BOX)
            keys.append((grade + course, r))
            r += 1
    p.table("T1", f"A1:F{r - 1}", 2, ["学年", "コース", "月謝（税込）/週1回", "月謝（税込）/週2回", "月謝（税込）/週3回",
                                      "教材費（年額）"], "月謝", "DB", r - 3, "学年 gộp dọc")
    d = b.sheet("割引")
    d.widths({"A": 14, "B": 40, "C": 9, "D": 8})
    d.row("A1", ["割引名", "条件", "割引率", "併用"], **HDR)
    disc = [("兄弟割引", "兄弟姉妹が同時に在籍している", Decimal("0.1"), "可"),
            ("早期申込割引", "前月15日までに申込", Decimal("0.05"), "可"),
            ("特待生割引", "入塾テストで上位5%", Decimal("0.3"), "不可")]
    for i, x in enumerate(disc):
        d.row(f"A{2 + i}", list(x), [None, None, PCT, None], **BOX)
    d.comment("B2", "2人目以降のみ対象。1人目は通常料金。")
    d.m("A6:D8", "割引は月謝のみに適用し、教材費には適用しません。複数の割引を併用する場合も、"
                 "合計の割引率は15%を上限とします。特待生割引は他の割引と併用できません。", **WRAP, border=1)
    d.table("T1", "A1:D4", 1, ["割引名", "条件", "割引率", "併用"], "割引", "Rules", 3, "comment ở B2 là ngoại lệ")
    d.region("A6:D8", "rule_text", "RAG", "giải thích phạm vi áp dụng và giới hạn 15%")
    lk = b.sheet("_lookup", hidden=True)
    lk.row("A1", ["キー", "行"], **HDR)
    for i, (k, row_) in enumerate(keys):
        lk.row(f"A{2 + i}", [k, row_ - 2])
    lk.region(f"A1:B{1 + len(keys)}", "helper", "ignore", "sheet ẩn: khoá cho MATCH")
    c = b.sheet("計算")
    c.widths({"A": 8, "B": 12, "C": 7, "D": 7, "E": 9, "F": 10, "G": 9, "H": 11})
    c.row("A1", ["学年", "コース", "週回数", "兄弟", "早期申込", "基本月謝", "割引率", "請求月謝"], **HDR)
    cases = [("中学生", "高校受験", 2, True, True), ("小学生", "算数・国語", 1, False, True),
             ("高校生", "大学受験", 3, True, False), ("高校生", "英数", 2, False, False)]
    for i, (g, co, n, sib, early) in enumerate(cases):
        r = 2 + i
        c.row(f"A{r}", [g, co, n, sib, early], **BOX)
        base = next(x for x in fees[g] if x[0] == co)[n]
        rate = min(Decimal("0.1") * sib + Decimal("0.05") * early, Decimal("0.15"))
        c.f(f"F{r}", f"=INDEX(月謝!$C$3:$E$8,INDEX(_lookup!$B$2:$B$7,MATCH(A{r}&B{r},_lookup!$A$2:$A$7,0)),C{r})",
            base, INT, "基本月謝 = 月謝表(学年+コース, 週回数)", **BOX)
        c.f(f"G{r}", f"=MIN(IF(D{r},割引!$C$2,0)+IF(E{r},割引!$C$3,0),0.15)", rate, PCT,
            "割引率 = 兄弟 + 早期（上限15%）", **BOX)
        c.f(f"H{r}", f"=ROUNDDOWN(F{r}*(1-G{r}),0)", int(rdown(base * (1 - rate))), INT, "請求月謝 = 基本月謝 × (1 − 割引率)", **BOX)
    c.table("T1", "A1:H5", 1, ["学年", "コース", "週回数", "兄弟", "早期申込", "基本月謝", "割引率", "請求月謝"], "計算例",
            "Rules", 4, "F–H là công thức: quy tắc tính")
    return b.close()


def d4(out, img):
    flow = img / "d4_flow.png"
    flow_png(flow, ["受注", "設計\n3営業日", "製作\n10営業日", "納品\n2営業日"], "標準リードタイム")
    b = Book(out, "D4_家具製作見積ルールブック.xlsx", group="Mixed", level=4, title="家具製作 見積ルールブック",
             description="Sổ quy tắc báo giá đồ gỗ trong 1 sheet: đoạn giới thiệu gộp, bảng đơn giá header 2 cấp, "
                         "bảng hệ số theo số lượng, khối ví dụ tính có công thức mảng và SUMPRODUCT, data validation chọn "
                         "chất liệu, các dòng giá cũ bị ẩn, ngoại lệ chỉ trong text box, thời gian sản xuất chỉ trong ảnh, "
                         "ghi chú lợi nhuận mục tiêu ngoài vùng in.",
             route="DB (đơn giá) + Rules (hệ số, cách tính) + RAG (giới thiệu, ngoại lệ, quy trình)",
             features=["nhiều vùng khác loại trong 1 sheet", "header 2 cấp", "công thức mảng", "SUMPRODUCT", "INDEX/MATCH 2 chiều",
                       "data validation", "dòng ẩn (giá cũ)", "text box", "ảnh có chữ", "ngoài vùng in", "đoạn văn gộp"],
             tool_notes=["Một sheet có 5 loại nội dung (văn bản, bảng giá, bảng quy tắc, ví dụ tính, ghi chú): công cụ đọc theo bảng coi cả sheet là một bảng.",
                         "Dòng 13–15 ẩn là đơn giá năm 2024: nếu không đọc trạng thái dòng ẩn sẽ nhập 2 bộ giá cho cùng hạng mục.",
                         "F27 là công thức mảng {=SUM(D23:D25*E23:E25)}: openpyxl trả ArrayFormula (phải lấy .text); calamine/pandas chỉ có giá trị.",
                         "Thời gian sản xuất (設計 3 ngày, 製作 10 ngày, 納品 2 ngày) chỉ có trong ảnh: cần OCR / VLM.",
                         "Ngoại lệ 'kích thước đặc biệt báo giá riêng, phụ phí 20%' chỉ có trong text box.",
                         "Cột K (ngoài vùng in) ghi lợi nhuận mục tiêu nội bộ: không đưa vào câu trả lời cho khách.",
                         "B22 có data validation (オーク / ウォールナット / パイン) và là đầu vào của INDEX/MATCH."])
    s = b.sheet("ルールブック")
    s.widths({"A": 4, "B": 14, "C": 12, "D": 12, "E": 12, "F": 12, "G": 4, "H:I": 10, "J": 2, "K": 36})
    s.m("A1:I1", "家具製作 見積ルールブック（2025年版）", **{"bold": True, "font_size": 14})
    s.m("A2:I4", "このシートは、オーダー家具の見積を作成する際の単価と計算方法をまとめたものです。"
                 "単価は板1㎡あたり（税抜）で、数量による掛率を乗じて算出します。", **WRAP)
    s.region("A1:I4", "intro_text", "RAG")
    s.m("B6:B7", "部材", **HDR)
    s.m("C6:E6", "単価（円／㎡）", **HDR)
    s.row("C7", ["オーク", "ウォールナット", "パイン"], **HDR)
    price = {"天板": (18000, 26000, 9000), "棚板": (12000, 17500, 6000), "扉": (15000, 22000, 7500),
             "側板": (13000, 19000, 6500)}
    r = 8
    for part, (o, w, pi) in price.items():
        s.v(f"B{r}", part, **BOX)
        s.row(f"C{r}", [o, w, pi], [INT] * 3, **BOX)
        r += 1
    s.table("T1", "B6:E11", 2, ["部材", "単価（円／㎡）/オーク", "単価（円／㎡）/ウォールナット", "単価（円／㎡）/パイン"],
            "単価表", "DB", 4)
    s.v("B12", "（2024年版・参考）", **{"italic": True})
    old = {"天板": (16500, 24000, 8500), "棚板": (11000, 16000, 5500), "扉": (14000, 20500, 7000)}
    for k, (part, vals) in enumerate(old.items()):
        s.v(f"B{13 + k}", part)
        s.row(f"C{13 + k}", list(vals), [INT] * 3)
    for n in (12, 13, 14, 15):
        s.hide_row(n)
    s.region("B12:E15", "outdated_prices_hidden", "ignore", "giá cũ, dòng ẩn")
    s.row("H6", ["数量", "掛率"], **HDR)
    tiers = [("1〜4台", Decimal("1")), ("5〜9台", Decimal("0.95")), ("10台以上", Decimal("0.9"))]
    for k, (lab, rate) in enumerate(tiers):
        s.v(f"H{7 + k}", lab, **BOX)
        s.v(f"I{7 + k}", rate, PCT, **BOX)
    s.table("T2", "H6:I9", 1, ["数量", "掛率"], "数量掛率", "Rules", 3, "nằm cạnh bảng đơn giá, cùng dòng")
    s.m("A18:I18", "計算例", **{"bold": True, "bg_color": "#F2F2F2"})
    s.row("B20", ["顧客", "サンプル書店"])
    s.v("B21", "台数"), s.v("C21", 6)
    s.v("B22", "材質"), s.v("C22", "ウォールナット", **BOX)
    s.validation("C22", ["オーク", "ウォールナット", "パイン"])
    parts = [("天板", Decimal("0.6")), ("棚板", Decimal("1.8")), ("側板", Decimal("1.2"))]
    s.row("B23", ["部材", "面積(㎡)", "単価", "金額"], **HDR)
    amounts = []
    for k, (part, area) in enumerate(parts):
        rr = 24 + k
        unit = price[part][1]
        s.v(f"B{rr}", part, **BOX)
        s.v(f"C{rr}", area, DEC1, **BOX)
        s.f(f"D{rr}", f"=INDEX($C$8:$E$11,MATCH(B{rr},$B$8:$B$11,0),MATCH($C$22,$C$7:$E$7,0))", unit, INT,
            "単価 = 単価表(部材, 材質)", **BOX)
        amt = area * unit
        amounts.append(amt)
        s.f(f"E{rr}", f"=C{rr}*D{rr}", amt, INT, **BOX)
    one = sum(amounts)
    s.v("B28", "1台あたり", **BOLD)
    s.ws.write_array_formula("E28:E28", "{=SUM(C24:C26*D24:D26)}", b.fmt(INT, **BOX), float(one))
    s.cells[xl_cell_to_rowcol("E28")] = {"addr": "E28", "type": "number", "value": jval(one), "display": show(one, INT),
                                         "number_format": INT, "formula": "{=SUM(C24:C26*D24:D26)}", "array_formula": True,
                                         "refs": ["ルールブック!C24:C26", "ルールブック!D24:D26"]}
    b.relations.append({"target": "ルールブック!E28", "meaning": "1台あたり = Σ 面積 × 単価（配列数式）",
                        "formula": "{=SUM(C24:C26*D24:D26)}", "sources": ["ルールブック!C24:C26", "ルールブック!D24:D26"]})
    s.v("B29", "掛率", **BOLD)
    s.f("E29", "=IF(C21>=10,I9,IF(C21>=5,I8,I7))", Decimal("0.95"), PCT, "掛率 = 台数による（数量掛率表）", **BOX)
    s.v("B30", "合計（税抜）", **BOLD)
    total = rdown(Decimal(6) * one * Decimal("0.95"))
    s.f("E30", "=ROUNDDOWN(SUMPRODUCT(C24:C26,D24:D26)*C21*E29,0)", total, YEN, "合計 = 1台あたり × 台数 × 掛率（切捨て）",
        **{"bold": True, "border": 1})
    s.region("A18:I30", "calc_example", "Rules", "ví dụ tính: công thức thể hiện quy tắc")
    s.textbox("A32", "【例外】幅2,400mmを超える特注サイズは個別見積とし、上記計算額に20%の特注加算を行う。", 460, 46)
    s.region("A32:I34", "textbox_exception", "RAG", "ngoại lệ chỉ có trong text box")
    s.image("A36", flow, "標準リードタイム: 受注 → 設計 3営業日 → 製作 10営業日 → 納品 2営業日", 0.7)
    s.region("A36:I43", "image_leadtime", "RAG", "thời gian sản xuất chỉ có trong ảnh")
    s.v("K6", "【社内】目標粗利率", **BOLD)
    s.v("K7", Decimal("0.32"), PCT)
    s.v("K8", "ウォールナットは仕入値上がりのため要確認", **WRAP)
    s.region("K6:K8", "internal_note_outside_print", "ignore", "ngoài vùng in")
    s.print_area("A1:I44")
    return b.close()


BUILDERS = [a1, a2, a3, a4, b1, b2, b3, b4, c1, c2, c3, c4, d1, d2, d3, d4]


# ---- check --------------------------------------------------------------------------------------------------------

def soffice() -> str:
    found = os.environ.get("SOFFICE") or shutil.which("soffice")
    unpacked = sorted(PKGS.glob("libreoffice/opt/*/program/soffice"))
    if not (found or unpacked):
        sys.exit("LibreOffice not found (set SOFFICE)")
    return found or str(unpacked[-1])


RECALC_XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>0</value></prop></item>
<item oor:path="/org.openoffice.Setup/L10N"><prop oor:name="ooSetupSystemLocale" oor:op="fuse"><value>ja-JP</value></prop></item>
</oor:items>
"""


def shown_recalculated(xlsx: Path, tmp: Path) -> dict[str, dict[str, str]]:
    """Every sheet as shown by LibreOffice (Japanese locale) after recalculating all formulas."""
    src = tmp / "book.xlsx"  # LibreOffice does not open paths with spaces / Japanese here
    shutil.copy(xlsx, src)
    prof = tmp / "profile"
    (prof / "user").mkdir(parents=True, exist_ok=True)
    (prof / "user" / "registrymodifications.xcu").write_text(RECALC_XCU)
    env = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}  # ja_JP is not installed: sheet names in file names become "??"; the CSV filter itself is set to Japanese (1041)
    subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{prof}", "--convert-to",
                    "csv:Text - txt - csv (StarCalc):44,34,76,1,,1041,false,true,true,false,false,-1",
                    "--outdir", str(tmp), str(src)], env=env, capture_output=True, timeout=300, check=True)
    out = {}
    for f in tmp.glob("book-*.csv"):
        with f.open(encoding="utf-8") as fh:
            out[f.stem[len("book-"):]] = {xl_rowcol_to_cell(r, c): v for r, row in enumerate(csv.reader(fh))
                                                 for c, v in enumerate(row) if v != ""}
    return out


def lo_58(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"令和{d.year - 2018}年{d.month:02d}月{d.day:02d}日"


def check(out: Path) -> list[str]:
    problems = []
    for js in sorted(out.glob("*.json")):
        if js.name == "index.json":
            continue
        exp = json.loads(js.read_text(encoding="utf-8"))
        xlsx = js.with_suffix(".xlsx")
        with tempfile.TemporaryDirectory() as t:
            shown = shown_recalculated(xlsx, Path(t))
        wb = openpyxl.load_workbook(xlsx)
        with zipfile.ZipFile(xlsx) as z:
            drawings = " ".join(z.read(n).decode("utf-8") for n in z.namelist() if n.startswith("xl/drawings/drawing"))
            media = [n for n in z.namelist() if n.startswith("xl/media/")]
        n_img = known_58 = 0
        for sh in exp["sheets"]:
            got = shown.get(sh["name"], {})
            want = {}
            for c in sh["cells"]:
                want[c["addr"]] = c.get("display_if_recalculated", c["display"])
            known = 0
            for addr, text in want.items():
                cell = next(c for c in sh["cells"] if c["addr"] == addr)
                if cell.get("number_format") == "built-in 58" and got.get(addr) == lo_58(cell["value"]):
                    known += 1  # LibreOffice pads month / day of built-in format 58; Excel (ja-JP) does not
                    continue
                if got.get(addr, "") != text:
                    problems.append(f"{xlsx.name} {sh['name']}!{addr}: expected {text!r}, LibreOffice shows {got.get(addr, '')!r}")
            known_58 += known
            for addr in set(got) - set(want):
                problems.append(f"{xlsx.name} {sh['name']}!{addr}: not in expected, LibreOffice shows {got[addr]!r}")
            ws = wb[sh["name"]]
            if sorted(str(m) for m in ws.merged_cells.ranges) != sorted(sh["merged"]):
                problems.append(f"{xlsx.name} {sh['name']}: merged ranges differ")
            if ws.sheet_state != sh["state"]:
                problems.append(f"{xlsx.name} {sh['name']}: state {ws.sheet_state} != {sh['state']}")
            if len(ws.data_validations.dataValidation) != len(sh["validations"]):
                problems.append(f"{xlsx.name} {sh['name']}: validations differ")
            comments = sorted(c.coordinate for row in ws.iter_rows() for c in row if c.comment)
            if comments != sorted(c["addr"] for c in sh["comments"]):
                problems.append(f"{xlsx.name} {sh['name']}: comments {comments}")
            hidden = sorted(r for r, d in ws.row_dimensions.items() if d.hidden)
            if hidden != sorted(sh["hidden_rows"]):
                problems.append(f"{xlsx.name} {sh['name']}: hidden rows {hidden}")
            for tb in sh["textboxes"]:
                if tb["text"][:20] not in drawings:
                    problems.append(f"{xlsx.name} {sh['name']}: text box text not found in drawing XML")
            n_img += len(sh["images"])
        if known_58:
            print(f"{xlsx.name}: {known_58} cells in built-in format 58 match except LibreOffice's zero padding")
        if len(media) != n_img:
            problems.append(f"{xlsx.name}: {len(media)} media files, expected {n_img}")
        if sorted(wb.defined_names) != sorted(n["name"] for n in exp["named_ranges"]):
            problems.append(f"{xlsx.name}: defined names {sorted(wb.defined_names)}")
    return problems


# ---- index --------------------------------------------------------------------------------------------------------

def write_index(out: Path, exps: list[dict]):
    rows = []
    for e in exps:
        n_cells = sum(len(s["cells"]) for s in e["sheets"])
        n_f = sum(1 for s in e["sheets"] for c in s["cells"] if "formula" in c)
        rows.append({"file": e["file"], "group": e["group"], "level": e["level"], "title": e["title"],
                     "route": e["route"], "sheets": len(e["sheets"]), "cells": n_cells, "formulas": n_f,
                     "tables": len(e["tables"]), "features": e["features"]})
    (out / "index.json").write_text(json.dumps({"levels": LEVELS, "routes": ROUTES, "files": rows},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# Bộ Excel giả cho kế hoạch extraction (D1)", "",
             "Sinh bằng `bench/make_excel_fake.py`. **Dev**: do agent phát triển tạo (xem `data/_usage.md`). "
             "Đáp án của mỗi file nằm ở `<tên file>.json` cùng thư mục, ghi ra cùng lúc với file nên khớp chính xác; "
             "đã kiểm bằng LibreOffice tính lại toàn bộ công thức (`--check`).", "",
             "## Mức độ khó", ""] + [f"- **{k}** – {v}" for k, v in LEVELS.items()] + [
             "", "## Nơi đưa dữ liệu", ""] + [f"- **{k}**: {v}" for k, v in ROUTES.items()] + [
             "", "## Danh sách file", "", "| File | Nhóm | Mức | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |",
             "|---|---|---|---|---|---|---|---|---|"]
    for e, r in zip(exps, rows):
        lines.append(f"| `{e['file']}` | {e['group']} | {e['level']} | {e['route']} | {r['sheets']} | {r['cells']} | "
                     f"{r['formulas']} | {r['tables']} | {e['description']} |")
    lines += ["", "## Khó khăn cho công cụ trích xuất, theo file", ""]
    for e in exps:
        lines += [f"### {e['file']} ({e['group']}, mức {e['level']})", "",
                  "Tính năng: " + ", ".join(e["features"]), ""] + [f"- {n}" for n in e["tool_notes"]] + [""]
    lines += ["## Cấu trúc file đáp án (.json)", "",
              "- `group`, `level`, `route`, `features`, `tool_notes`: phân loại và ghi chú.",
              "- `sheets[]`: `state` (visible/hidden), `print_area`, `hidden_rows`, `hidden_cols`, `merged`, `images` "
              "(vị trí + nội dung chữ trong ảnh), `textboxes`, `comments`, `validations`, `hyperlinks`, `excel_tables`, "
              "`cells[]`.",
              "- `cells[]`: `addr`, `type` (number/text/date/bool/error/formula_no_cached_value), `value`, `display` "
              "(chữ Excel hiển thị), `number_format`, `serial` (ngày dạng số seri), `formula`, `refs` (ô / vùng / tên "
              "mà công thức tham chiếu), `merged` (vùng gộp mà ô là góc trái-trên), `value_if_recalculated`.",
              "- `tables[]`: bảng người đọc phải tìm thấy: `range`, `header_rows`, `columns` (header nhiều cấp nối bằng `/`), "
              "`data_rows`, `route`, `note`.",
              "- `regions[]`: các vùng khác bảng (khối đầu, tổng, văn bản, text box, ảnh, vùng nội bộ) và nơi đưa.",
              "- `relations[]`: ô tổng / ô tính ← các ô nguồn, kèm ý nghĩa.",
              "- `named_ranges[]`.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else Path("data/excel_fake/core")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        exps = [build(out, Path(t)) for build in BUILDERS]
    write_index(out, exps)
    print(f"{len(exps)} files -> {out}")
    if "--check" in args:
        problems = check(out)
        print("\n".join(problems) or "check: every cell as shown by LibreOffice (recalculated) matches; structure matches")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
