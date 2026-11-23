"""Fake Excel set for plan day D3 (complex structure, objects, meaning carried by formatting): 13 workbooks in
data/excel_fake/d3_complex/, same layout as data/excel_fake/core/ (xlsx + json + README.md + index.json).

Builds on bench/make_excel_fake.py (not edited): the Book / Sheet recorder is extended so the expected .json also
records, exactly by construction:
  - per-cell style facts that carry meaning (fill colour, strikethrough, font colour, vertical text) and what they mean;
  - a value stored inside a merged range but not in its top-left cell (Excel does not show it);
  - charts (type, title, series ranges), a pivot table (made with LibreOffice UNO), outline grouping, print titles,
    header / footer, manual page breaks, freeze / split panes, conditional formats (and which cells they hit);
  - shapes other than text boxes (rectangle, arrow, connector, group), images floating / moving with cells / in a
    cell, threaded comments next to legacy notes, external and mailto links, furigana (phonetic runs).
Parts xlsxwriter cannot write (shapes, groups, threaded comments, furigana) are added by rewriting the xlsx XML;
the pivot table by LibreOffice through UNO (headless, own profile). Every result is opened by LibreOffice and
openpyxl in --check.

Five files (B5, C5, C6, C7, D5) follow the structure of real grid quotes (方眼紙): every value in a merged block,
records two rows tall, two to four tables sharing the same rows, group title rows cutting across them, an internal
cost table outside the print area, stacked tables on different column grids, nested vertical merges. Files of level
1–2 whose difficulty was not structure (links, charts, print titles, conditional formats) were dropped on
2026-11-19.

Industries are made up and differ from data/excel_fake/core/ (farming, hotel housekeeping, parts inspection, school
roster, veterinary clinic, factory equipment, produce shipping, outpatient booking, building cleaning, office
relocation, kitchen equipment lease, exhibition booth, care equipment rental). Dev data (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_d3 data/excel_fake/d3_complex [--check]
"""

from __future__ import annotations

import copy
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from decimal import ROUND_HALF_UP, Decimal
from itertools import zip_longest
from pathlib import Path
from xml.sax.saxutils import escape

import openpyxl
from lxml import etree
from PIL import Image, ImageDraw, ImageFont
from xlsxwriter.utility import xl_cell_to_rowcol, xl_col_to_name, xl_rowcol_to_cell

from bench import make_excel_fake as base
from bench.make_excel_fake import (BOLD, BOX, DATE, DEC1, FONT, HDR, INT, LEVELS, PCT, PCT1, ROUTES, WRAP, YEN, Book,
                                   Sheet, jval, kind, rdown, serial, show, shown_recalculated)

DEC2 = "0.00"
DEC3 = "0.000"
INTZ = '#,##0;-#,##0;""'  # zero shows blank: empty quote rows whose amount formula gives 0
YELLOW, PINK, GREY, RED = "#FFFF00", "#FFC7CE", "#D9D9D9", "#FF0000"
STYLE_KEYS = {"bg_color": "fill", "font_strikeout": "strike", "font_color": "font_color", "rotation": "rotation"}
NS = {"xdr": "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
      "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
      "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
      "tc": "http://schemas.microsoft.com/office/spreadsheetml/2018/threadedcomments"}
LO_PROGRAM = base.PKGS / "libreoffice/opt/libreoffice26.2/program"


def show3(v, nf) -> str:
    if nf == INTZ:
        return "" if v == 0 else show(v, INT)
    if nf in (DEC2, DEC3) and isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
        return f"{Decimal(str(v)).quantize(Decimal('0.01') if nf == DEC2 else Decimal('0.001'), ROUND_HALF_UP)}"
    return show(v, nf)


def col(c: str, k: int = 0) -> str:  # column letter shifted by k
    return xl_col_to_name(xl_cell_to_rowcol(c + "1")[1] + k)


def absref(sheet: str, rng: str) -> str:
    parts = []
    for p in rng.split(":"):
        r, c = xl_cell_to_rowcol(p)
        parts.append(f"${xl_col_to_name(c)}${r + 1}")
    return f"'{sheet}'!" + ":".join(parts)


def norm_ref(f: str) -> str:
    return f.replace("$", "").replace("'", "")


# ---- recorder ------------------------------------------------------------------------------------------------------

class Book3(Book):
    def __init__(self, out: Path, file: str, *, plan_days: list[str], **kw):
        super().__init__(out, file, **kw)
        self.meta["plan_days"] = PLAN_DAYS.get(file, plan_days)
        self.format_meanings: list[dict] = []
        self.pivot_specs: list[dict] = []
        self.threads: list[dict] = []
        self.ruby: list[tuple[str, list]] = []

    def sheet(self, name: str, hidden: bool = False) -> "Sheet3":
        s = Sheet3(self, name, hidden)
        self.sheets.append(s)
        return s

    def legend(self, style: dict, meaning: str, where: str | None, note: str = ""):
        """What a fill / font style means in this workbook; `where` is the legend cell in the sheet (None: no
        legend, the meaning is only a convention)."""
        self.format_meanings.append({"style": style, "meaning": meaning, "legend_cell": where, "note": note})

    def close(self) -> dict:
        self.wb.close()
        patch_xlsx(self)
        for spec in self.pivot_specs:
            add_pivot_with_libreoffice(self.path, spec)
        exp = {**self.meta, "named_ranges": [{"name": k, "refers_to": v} for k, v in self.names.items()],
               "format_meanings": self.format_meanings,
               "sheets": [s.expected() for s in self.sheets], "tables": self.tables,
               "regions": self.regions, "relations": self.relations}
        self.path.with_suffix(".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
        return exp


class Sheet3(Sheet):
    def __init__(self, book: Book3, name: str, hidden: bool):
        super().__init__(book, name, hidden)
        self.charts, self.outline_rows, self.outline_cols, self.cond_formats = [], [], [], []
        self.shapes, self.groups, self.threaded, self.pivots, self.cell_images = [], [], [], [], []
        self.panes = None
        self.page = {"print_title_rows": None, "header": None, "footer": None, "row_breaks_after": []}

    def _put(self, addr, value, nf, style, formula=None, cached=True, recalc=None):
        style = dict(style or {})
        meaning = style.pop("style_meaning", None)
        r, c = xl_cell_to_rowcol(addr)
        f = self.b.fmt(nf, **style)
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
               "value": jval(value) if cached else None, "display": show3(value, nf) if cached else ""}
        if isinstance(value, dt.date):
            rec["serial"] = serial(value)
        if nf is not None:
            rec["number_format"] = nf if isinstance(nf, str) else f"built-in {nf}"
        if formula is not None:
            rec["formula"] = formula
            rec["refs"] = self._refs(formula)
            if not cached:
                rec["value_if_recalculated"] = jval(recalc)
                rec["display_if_recalculated"] = show3(recalc, nf)
        st = {STYLE_KEYS[k]: style[k] for k in STYLE_KEYS if k in style}
        if "rotation" in st:
            st["rotation"] = "vertical (縦書き, textRotation=255)" if style["rotation"] == 270 else style["rotation"]
        if meaning:
            rec["style"] = st
            rec["style_meaning"] = meaning
        self.cells[(r, c)] = rec
        return rec

    def m(self, rng, value, nf=None, formula=None, meaning=None, cached=True, **style):
        """Merged range; the value (or formula) sits in its top-left cell (style_meaning is not a format key)."""
        clean = {k: v for k, v in style.items() if k != "style_meaning"}
        r1, c1 = xl_cell_to_rowcol(rng.split(":")[0])
        r2, c2 = xl_cell_to_rowcol(rng.split(":")[1])
        self.ws.merge_range(r1, c1, r2, c2, "", self.b.fmt(nf, **clean))
        self.merged.append(rng)
        top = rng.split(":")[0]
        if formula is not None:
            rec = self.f(top, formula, value, nf, meaning, cached, **style)
        elif value is not None:
            rec = self._put(top, value, nf, style)
        else:
            return None
        rec["merged"] = rng
        return rec

    def expect(self, addr, value, nf=None, **extra):
        """Record a cell that another program writes (pivot output): nothing is written here."""
        r, c = xl_cell_to_rowcol(addr)
        self.cells[(r, c)] = {"addr": addr, "type": kind(value), "value": jval(value), "display": show3(value, nf),
                              **({"number_format": nf} if nf else {}), **extra}

    # --- merged range with a value that is not in its top-left cell
    def covered(self, addr, value, merge: str, nf=None, note=""):
        """Write a value into a cell covered by merged range `merge` (call after m()). Excel shows only the
        top-left cell, so the expected display is ''; the stored value is kept in `stored_value`."""
        r, c = xl_cell_to_rowcol(addr)
        self.ws.write(r, c, value, self.b.fmt(nf))
        self.cells[(r, c)] = {"addr": addr, "type": kind(value), "value": None, "display": "",
                              "stored_value": jval(value), "stored_display": show3(value, nf),
                              "covered_by_merge": merge, "excel_shows": False, "note": note}

    # --- objects
    def chart(self, anchor, ctype, title, series, meaning, subtype=None, w=480, h=288):
        ch = self.b.wb.add_chart({"type": ctype, **({"subtype": subtype} if subtype else {})})
        rec = []
        for s in series:
            ch.add_series({"name": s["name"], "categories": "=" + absref(self.name, s["categories"]),
                           "values": "=" + absref(self.name, s["values"]),
                           **({"data_labels": {"percentage": True}} if ctype == "pie" else {})})
            rec.append({"name": s["name"], "categories": f"{self.name}!{s['categories']}",
                        "values": f"{self.name}!{s['values']}"})
        ch.set_title({"name": title, "name_font": {"name": "Noto Sans CJK JP"}})
        if ctype != "pie":
            ch.set_legend({"none": True})
        ch.set_size({"width": w, "height": h})
        self.ws.insert_chart(anchor, ch)
        xml_type = {"column": "barChart", "bar": "barChart", "pie": "pieChart", "line": "lineChart"}[ctype]
        self.charts.append({"anchor": anchor, "type": ctype, "xml_element": f"c:{xml_type}", "title": title,
                            "series": rec, "meaning": meaning})

    def image2(self, addr, path, content, mode, scale=1.0):
        """mode: 'move_and_size' (twoCellAnchor, follows the cells), 'move_no_size' (oneCell), 'floating'
        (absolute, does not follow the cells)."""
        pos = {"move_and_size": 1, "move_no_size": 2, "floating": 3}[mode]
        self.ws.insert_image(addr, str(path), {"x_scale": scale, "y_scale": scale, "object_position": pos})
        self.images.append({"anchor": addr, "content": content, "anchor_mode": mode})

    def cell_image(self, addr, path, content):
        """Excel 365 'Place in cell' picture (rich value): the cell itself holds the picture, stored as #VALUE!."""
        r, c = xl_cell_to_rowcol(addr)
        self.ws.embed_image(r, c, str(path))
        self.cell_images.append({"addr": addr, "content": content})
        self.cells[(r, c)] = {"addr": addr, "type": "image_in_cell", "value": None, "display": "",
                              "stored_value": "#VALUE!", "image_content": content}

    def shape(self, addr, kind_, text, w=110, h=44, fill="#EAF1FB", group=None, x_offset=0, y_offset=0):
        """kind_: rect / roundRect / rightArrow / connector. Written as a text box and turned into the shape in
        patch_xlsx (xlsxwriter only writes text boxes)."""
        sid = f"SHAPE{len(self.shapes) + 1}"
        marker = text if kind_ in ("rect", "roundRect") else f"§{sid}§"
        self.ws.insert_textbox(addr, marker, {"width": w, "height": h, "x_offset": x_offset, "y_offset": y_offset,
                                              "font": {"name": "Noto Sans CJK JP", "size": 10},
                                              "fill": {"color": fill}, "line": {"color": "#1F4E79"},
                                              "align": {"vertical": "middle", "horizontal": "center"}})
        self.shapes.append({"id": sid, "anchor": addr, "kind": kind_, "text": text if kind_ in ("rect", "roundRect") else "",
                            "marker": marker, "group": group})
        return sid

    def group(self, gid, members: list[str], meaning: str):
        self.groups.append({"id": gid, "members": members, "meaning": meaning})
        for sh in self.shapes:
            if sh["id"] in members:
                sh["group"] = gid

    def comment_threaded(self, addr, thread: list[tuple[str, str, str]]):
        """thread: [(author, ISO time, text)], first is the comment, the rest replies. Excel also writes a
        legacy note with a fixed English preamble so older readers see the text; done the same way here."""
        tid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"{self.b.path.name}/{self.name}/{addr}")).upper() + "}"
        legacy = ("[Threaded comment]\n\nYour version of Excel allows you to read this threaded comment; however, any "
                  "edits to it will get removed if the file is opened in a newer version of Excel. Learn more: "
                  "https://go.microsoft.com/fwlink/?linkid=870924\n\nComment:\n    " + thread[0][2] +
                  "".join(f"\nReply:\n    {t}" for _, _, t in thread[1:]))
        self.ws.write_comment(addr, legacy, {"author": f"tc={tid}", "x_scale": 2, "y_scale": 2})
        self.threaded.append({"addr": addr, "id": tid, "legacy_note_text": legacy,
                              "thread": [{"author": a, "time": t, "text": x, "reply": i > 0}
                                         for i, (a, t, x) in enumerate(thread)]})

    def furigana(self, addr, text, runs: list[tuple[int, int, str]], **style):
        """Name with phonetic runs (rPh): runs = [(start, end, reading)] over `text`."""
        rec = self._put(addr, text, None, style)
        rec["phonetic"] = [{"base": text[s:e], "reading": rd} for s, e, rd in runs]
        rec["phonetic_text"] = " ".join(rd for _, _, rd in runs)
        self.b.ruby.append((text, runs))

    # --- layout metadata
    def group_rows(self, first, last, level=1, collapsed=True, summary=None):
        for r in range(first, last + 1):
            self.ws.set_row(r - 1, None, None, {"level": level, "hidden": collapsed})
            if collapsed:
                self.hidden_rows.append(r)
        if collapsed and summary:
            self.ws.set_row(summary - 1, None, None, {"collapsed": True})
        self.outline_rows.append({"rows": f"{first}:{last}", "level": level, "collapsed": collapsed,
                                  "summary_row": summary})

    def group_cols(self, first, last, width, level=1, collapsed=True, summary=None, summary_width=10):
        self.ws.set_column(f"{first}:{last}", width, None, {"level": level, "hidden": collapsed})
        if collapsed:
            a, z = xl_cell_to_rowcol(first + "1")[1], xl_cell_to_rowcol(last + "1")[1]
            self.hidden_cols += [xl_col_to_name(k) for k in range(a, z + 1)]
        if collapsed and summary:
            self.ws.set_column(f"{summary}:{summary}", summary_width, None, {"collapsed": True})
        self.outline_cols.append({"cols": f"{first}:{last}", "level": level, "collapsed": collapsed,
                                  "summary_col": summary})

    def print_titles(self, first, last):
        self.ws.repeat_rows(first - 1, last - 1)
        self.page["print_title_rows"] = f"{first}:{last}"

    def header_footer(self, header, footer, header_text, footer_text):
        self.ws.set_header(header)
        self.ws.set_footer(footer)
        self.page["header"] = {"code": header, "text": header_text}
        self.page["footer"] = {"code": footer, "text": footer_text}

    def page_breaks(self, after_rows: list[int]):
        self.ws.set_h_pagebreaks(after_rows)
        self.page["row_breaks_after"] = after_rows

    def freeze(self, addr):
        self.ws.freeze_panes(addr)
        self.panes = {"type": "freeze", "top_left_cell": addr,
                      "meaning": "rows above / columns left of this cell stay on screen (display only)"}

    def split(self, rows: int, cols: int, row_h=15, col_w=8.43):
        """Split (not frozen) panes after `rows` rows and `cols` columns of default size."""
        self.ws.split_panes(rows * row_h, cols * col_w)
        self.panes = {"type": "split", "after_rows": rows, "after_cols": cols,
                      "meaning": "4 scrollable panes; display only"}

    def cond(self, rng, opts: dict, fmt: dict, meaning: str, hits: list[str]):
        self.ws.conditional_format(rng.split()[0], {**opts, "format": self.b.wb.add_format(fmt)})
        st = {STYLE_KEYS[k]: v for k, v in fmt.items() if k in STYLE_KEYS}
        self.cond_formats.append({"range": rng, "rule": {k: v for k, v in opts.items()}, "style": st,
                                  "meaning": meaning, "cells_matching": hits})

    def expected(self) -> dict:
        e = super().expected()
        e.update({"charts": self.charts, "pivots": self.pivots, "outline_rows": self.outline_rows,
                  "outline_cols": self.outline_cols, "page_setup": self.page, "panes": self.panes,
                  "conditional_formats": self.cond_formats, "cell_images": self.cell_images,
                  "shapes": [{k: v for k, v in s.items() if k != "marker"} for s in self.shapes],
                  "shape_groups": self.groups, "threaded_comments": self.threaded})
        return e


# ---- XML patches -------------------------------------------------------------------------------------------------

def rewrite_zip(path: Path, changes: dict[str, bytes]):
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        names = zin.namelist()
        for n in names:
            zout.writestr(zin.getinfo(n), changes.pop(n) if n in changes else zin.read(n))
        for n, data in changes.items():
            zout.writestr(n, data)
    tmp.replace(path)


def sheet_files(z: zipfile.ZipFile) -> dict[str, str]:
    """sheet name -> xl/worksheets/sheetN.xml"""
    wbx = etree.fromstring(z.read("xl/workbook.xml"))
    rels = etree.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    rid = {r.get("Id"): r.get("Target") for r in rels}
    return {s.get("name"): "xl/" + rid[s.get(f"{{{NS['r']}}}id")].lstrip("/").removeprefix("xl/")
            for s in wbx.iter(f"{{{NS['m']}}}sheet")}


def rels_of(part: str) -> str:
    d, f = part.rsplit("/", 1)
    return f"{d}/_rels/{f}.rels"


def patch_xlsx(b: Book3):
    with zipfile.ZipFile(b.path) as z:
        files = {n: z.read(n) for n in z.namelist()}
        sheet_of = sheet_files(z)
    changes: dict[str, bytes] = {}
    ctypes = files["[Content_Types].xml"].decode()

    def get(n):
        return changes.get(n, files.get(n))

    # furigana: phonetic runs in the shared strings, ph="1" on the cells so Excel shows them
    if b.ruby:
        sst = get("xl/sharedStrings.xml").decode()
        for text, runs in b.ruby:
            old = f"<si><t>{escape(text)}</t></si>"
            if old not in sst:
                raise ValueError(f"shared string not found for furigana: {text}")
            rph = "".join(f'<rPh sb="{s}" eb="{e}"><t>{escape(rd)}</t></rPh>' for s, e, rd in runs)
            sst = sst.replace(old, f'<si><t>{escape(text)}</t>{rph}<phoneticPr fontId="0" type="fullwidthKatakana"/></si>')
        changes["xl/sharedStrings.xml"] = sst.encode()
        for s in b.sheets:
            addrs = [c["addr"] for c in s.cells.values() if "phonetic" in c]
            if addrs:
                part = sheet_of[s.name]
                x = get(part).decode()
                for a in addrs:
                    x = x.replace(f'<c r="{a}" ', f'<c r="{a}" ph="1" ', 1)
                changes[part] = x.encode()

    # shapes (from text boxes) and groups
    for s in b.sheets:
        if not s.shapes:
            continue
        for n in [n for n in files if n.startswith("xl/drawings/drawing") and n.endswith(".xml")]:
            if s.shapes[0]["marker"].encode() in get(n):
                changes[n] = make_shapes(get(n), s)
                break
        else:
            raise ValueError("drawing with shapes not found")

    # threaded comments (+ persons) next to the legacy notes xlsxwriter wrote
    persons: dict[str, str] = {}
    k = 0
    for s in b.sheets:
        if not s.threaded:
            continue
        k += 1
        part = sheet_of[s.name]
        rels = get(rels_of(part)).decode()
        comments_part = "xl/" + re.search(r'Target="\.\./(comments\d+\.xml)"', rels).group(1)
        items = []
        for t in s.threaded:
            parent = None
            for i, m in enumerate(t["thread"]):
                pid = persons.setdefault(m["author"], "{" + str(uuid.uuid5(uuid.NAMESPACE_DNS, m["author"])).upper() + "}")
                cid = t["id"] if i == 0 else "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, t["id"] + str(i))).upper() + "}"
                items.append(f'<threadedComment ref="{t["addr"]}" dT="{m["time"]}" personId="{pid}" id="{cid}"'
                             + (f' parentId="{parent}"' if parent else "") + f"><text>{escape(m['text'])}</text></threadedComment>")
                parent = parent or cid
        tc_part = f"xl/threadedComments/threadedComment{k}.xml"
        changes[tc_part] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                            f'<ThreadedComments xmlns="{NS["tc"]}" xmlns:x="{NS["m"]}">' + "".join(items)
                            + "</ThreadedComments>").encode()
        rels = rels.replace("</Relationships>", f'<Relationship Id="rIdTc{k}" Type="http://schemas.microsoft.com/office/'
                            f'2017/10/relationships/threadedComment" Target="../threadedComments/threadedComment{k}.xml"/>'
                            "</Relationships>")
        changes[rels_of(part)] = rels.encode()
        cx = get(comments_part).decode()
        cx = cx.replace("<comments ", '<comments xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
                        'mc:Ignorable="xr" xmlns:xr="http://schemas.microsoft.com/office/spreadsheetml/2014/revision" ', 1)
        for t in s.threaded:
            cx = re.sub(rf'(<comment ref="{t["addr"]}" [^>]*?)>', rf'\1 xr:uid="{t["id"]}">', cx, count=1)
        changes[comments_part] = cx.encode()
        ctypes = ctypes.replace("</Types>", f'<Override PartName="/{tc_part}" '
                                'ContentType="application/vnd.ms-excel.threadedcomments+xml"/></Types>')
    if persons:
        changes["xl/persons/person.xml"] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                                            f'<personList xmlns="{NS["tc"]}" xmlns:x="{NS["m"]}">' + "".join(
                                                f'<person displayName="{escape(n)}" id="{i}" userId="{escape(n)}" providerId="None"/>'
                                                for n, i in persons.items()) + "</personList>").encode()
        wr = get("xl/_rels/workbook.xml.rels").decode()
        changes["xl/_rels/workbook.xml.rels"] = wr.replace(
            "</Relationships>", '<Relationship Id="rIdPerson1" Type="http://schemas.microsoft.com/office/2017/10/'
            'relationships/person" Target="persons/person.xml"/></Relationships>').encode()
        ctypes = ctypes.replace("</Types>", '<Override PartName="/xl/persons/person.xml" '
                                'ContentType="application/vnd.ms-excel.person+xml"/></Types>')
    if ctypes != files["[Content_Types].xml"].decode():
        changes["[Content_Types].xml"] = ctypes.encode()
    if changes:
        rewrite_zip(b.path, changes)


def _q(tag):
    p, t = tag.split(":")
    return f"{{{NS[p]}}}{t}"


def make_shapes(xml: bytes, s: Sheet3) -> bytes:
    root = etree.fromstring(xml)
    by_marker = {}
    for anchor in root:
        texts = "".join(t.text or "" for t in anchor.iter(f"{{{NS['a']}}}t"))
        for sh in s.shapes:
            if sh["marker"] and sh["marker"] == texts.strip():
                by_marker[sh["id"]] = anchor
    if len(by_marker) != len(s.shapes):
        raise ValueError(f"shapes found {sorted(by_marker)}")
    for sh in s.shapes:
        anchor = by_marker[sh["id"]]
        sp = anchor.find(_q("xdr:sp"))
        nv = sp.find(_q("xdr:nvSpPr"))
        c_nv = nv.find(_q("xdr:cNvPr"))
        geom = sp.find(f"{_q('xdr:spPr')}/{_q('a:prstGeom')}")
        if sh["kind"] in ("rect", "roundRect", "rightArrow"):
            nv.find(_q("xdr:cNvSpPr")).attrib.pop("txBox", None)
            geom.set("prst", sh["kind"])
            c_nv.set("name", {"rect": "Rectangle", "roundRect": "Rounded Rectangle", "rightArrow": "Right Arrow"}[sh["kind"]]
                     + " " + c_nv.get("id"))
            if sh["kind"] == "rightArrow":
                sp.remove(sp.find(_q("xdr:txBody")))
        elif sh["kind"] == "connector":
            xfrm = copy.deepcopy(sp.find(f"{_q('xdr:spPr')}/{_q('a:xfrm')}"))
            ext = xfrm.find(_q("a:ext"))
            off = xfrm.find(_q("a:off"))
            off.set("y", str(int(off.get("y")) + int(ext.get("cy")) // 2))
            ext.set("cy", "0")
            cxn = etree.fromstring(
                f'<xdr:cxnSp xmlns:xdr="{NS["xdr"]}" xmlns:a="{NS["a"]}" macro=""><xdr:nvCxnSpPr>'
                f'<xdr:cNvPr id="{c_nv.get("id")}" name="Straight Arrow Connector {c_nv.get("id")}"/><xdr:cNvCxnSpPr/>'
                '</xdr:nvCxnSpPr><xdr:spPr><a:prstGeom prst="straightConnector1"><a:avLst/></a:prstGeom>'
                '<a:ln w="19050"><a:solidFill><a:srgbClr val="1F4E79"/></a:solidFill><a:tailEnd type="triangle"/></a:ln>'
                '</xdr:spPr></xdr:cxnSp>')
            cxn.find(_q("xdr:spPr")).insert(0, xfrm)
            anchor.replace(sp, cxn)
    for g in s.groups:
        members = [by_marker[i] for i in g["members"]]
        first = members[0]
        objs = [m.find(_q("xdr:sp")) if m.find(_q("xdr:sp")) is not None else m.find(_q("xdr:cxnSp")) for m in members]
        boxes = []
        for o in objs:
            xf = o.find(f"{_q('xdr:spPr')}/{_q('a:xfrm')}")
            x, y = int(xf.find(_q("a:off")).get("x")), int(xf.find(_q("a:off")).get("y"))
            boxes.append((x, y, x + int(xf.find(_q("a:ext")).get("cx")), y + int(xf.find(_q("a:ext")).get("cy"))))
        x0, y0 = min(b_[0] for b_ in boxes), min(b_[1] for b_ in boxes)
        x1, y1 = max(b_[2] for b_ in boxes), max(b_[3] for b_ in boxes)
        grp = etree.fromstring(
            f'<xdr:grpSp xmlns:xdr="{NS["xdr"]}" xmlns:a="{NS["a"]}"><xdr:nvGrpSpPr><xdr:cNvPr id="{900 + len(s.groups)}" '
            f'name="Group {g["id"]}"/><xdr:cNvGrpSpPr/></xdr:nvGrpSpPr><xdr:grpSpPr><a:xfrm><a:off x="{x0}" y="{y0}"/>'
            f'<a:ext cx="{x1 - x0}" cy="{y1 - y0}"/><a:chOff x="{x0}" y="{y0}"/><a:chExt cx="{x1 - x0}" cy="{y1 - y0}"/>'
            '</a:xfrm></xdr:grpSpPr></xdr:grpSp>')
        for o in objs:
            grp.append(o)
        first.insert(2, grp)  # after from / to
        # the group's anchor spans from the first member's top-left to the farthest bottom-right
        to = first.find(_q("xdr:to"))
        for m in members[1:]:
            mt = m.find(_q("xdr:to"))
            if (int(mt.find(_q("xdr:row")).text), int(mt.find(_q("xdr:col")).text)) > \
                    (int(to.find(_q("xdr:row")).text), int(to.find(_q("xdr:col")).text)):
                first.replace(to, copy.deepcopy(mt))
                to = first.find(_q("xdr:to"))
            root.remove(m)
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ---- pivot table through LibreOffice UNO ------------------------------------------------------------------------

UNO_PIVOT = r'''
import sys, time, json, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.sheet.DataPilotFieldOrientation import ROW, COLUMN, DATA
from com.sun.star.sheet.GeneralFunction import SUM
def pv(n, v):
    p = PropertyValue(); p.Name = n; p.Value = v; return p
src, dst, spec = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
local = uno.getComponentContext()
resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
for i in range(240):
    try:
        ctx = resolver.resolve("uno:pipe,name=" + spec["pipe"] + ";urp;StarOffice.ComponentContext"); break
    except Exception:
        time.sleep(0.5)
desk = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
doc = desk.loadComponentFromURL(uno.systemPathToFileUrl(src), "_blank", 0, (pv("Hidden", True),))
target = doc.Sheets.getByName(spec["sheet"])
desc = target.getDataPilotTables().createDataPilotDescriptor()
desc.setSourceRange(doc.Sheets.getByName(spec["source_sheet"]).getCellRangeByName(spec["source_range"]).getRangeAddress())
desc.ShowFilterButton = False
desc.GrandTotalName = spec["grand_total_name"]
fields = desc.getDataPilotFields()
fields.getByIndex(spec["row_field"]).Orientation = ROW
fields.getByIndex(spec["col_field"]).Orientation = COLUMN
d = fields.getByIndex(spec["data_field"]); d.Orientation = DATA; d.Function = SUM
target.getDataPilotTables().insertNewByName(spec["name"], target.getCellRangeByName(spec["anchor"]).getCellAddress(), desc)
doc.storeToURL(uno.systemPathToFileUrl(dst), (pv("FilterName", "Calc Office Open XML"),))
doc.close(True)
print("ok")
'''


def add_pivot_with_libreoffice(path: Path, spec: dict):
    """Open the xlsx in LibreOffice, insert a DataPilot (pivot) table, save as xlsx. The whole workbook is
    re-saved by LibreOffice, so the file is only used for content LibreOffice keeps (checked in --check)."""
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        src, dst = t / "in.xlsx", t / "out.xlsx"
        shutil.copy(path, src)
        (t / "pivot.py").write_text(UNO_PIVOT)
        pipe = f"d3pv{uuid.uuid4().hex[:8]}"
        env = {"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "HOME": str(t), "PATH": "/usr/bin:/bin"}
        office = subprocess.Popen([str(LO_PROGRAM.resolve() / "soffice"), "--headless", "--invisible", "--norestore",
                                   f"-env:UserInstallation=file://{t}/profile", f"--accept=pipe,name={pipe};urp;"],
                                  env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            r = subprocess.run([str(LO_PROGRAM.resolve() / "python"), str(t / "pivot.py"), str(src), str(dst),
                                json.dumps({**spec, "pipe": pipe})], env=env, capture_output=True, text=True, timeout=240)
            if r.returncode != 0 or not dst.exists():
                raise RuntimeError(f"LibreOffice pivot failed: {r.stdout} {r.stderr}")
        finally:
            office.terminate()
            try:
                office.wait(20)
            except subprocess.TimeoutExpired:
                office.kill()
        shutil.copy(dst, path)
    # LibreOffice writes the grand-total caption into the cells but not into the pivot definition, so a reader that
    # rebuilds the pivot (LibreOffice itself on load) falls back to "Total Result": add the standard attribute.
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n).decode() for n in z.namelist() if re.match(r"xl/pivotTables/pivotTable\d+\.xml$", n)}
    rewrite_zip(path, {n: x.replace("<pivotTableDefinition ", f'<pivotTableDefinition grandTotalCaption="'
                                    f'{escape(spec["grand_total_name"])}" ', 1).encode() for n, x in parts.items()})


# ---- images ------------------------------------------------------------------------------------------------------

def card_png(path: Path, title: str, lines: list[str], w=360, color="#2E75B6"):
    font, small = ImageFont.truetype(FONT, 20), ImageFont.truetype(FONT, 17)
    h = 50 + 30 * len(lines)
    im = Image.new("RGB", (w, h), "white")
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=color, width=3)
    d.text((12, 8), title, fill=color, font=font)
    for k, line in enumerate(lines):
        d.text((16, 44 + 30 * k), line, fill="black", font=small)
    im.save(path)


# D2 = basic values / types / sheets, D3 = complex structure (merges, multi-table, multi-level headers, objects),
# D4 = formulas, D5 = relationships (summary cells, keys between tables, derived tables)
PLAN_DAYS = {"A3_農薬散布作業基準.xlsx": ["D3"], "A4_ホテル客室清掃マニュアル.xlsx": ["D3"],
             "B3_部品寸法検査記録.xlsx": ["D3", "D4"], "B4_生徒名簿_部活動.xlsx": ["D3", "D5"],
             "B5_ビル清掃_年間作業計画表.xlsx": ["D3", "D4"],
             "C3_動物病院_診療明細書.xlsx": ["D3", "D4"], "C4_設備定期点検見積書.xlsx": ["D3", "D4", "D5"],
             "C5_オフィス移転_御見積書.xlsx": ["D3", "D4", "D5"], "C6_厨房機器リース_御見積書.xlsx": ["D3", "D4", "D5"],
             "C7_展示会ブース施工_御見積書.xlsx": ["D3", "D4", "D5"],
             "D3_農産物出荷実績_ピボット.xlsx": ["D3", "D4", "D5"], "D4_外来予約枠ルール.xlsx": ["D3"],
             "D5_福祉用具レンタル_料金表と規約.xlsx": ["D3", "D4"]}

TN = {}  # tool notes per file, filled in from observed tool behaviour (see the end of this module)


# ---- A: Knowledge / Text -----------------------------------------------------------------------------------------

def a3(out, img):
    f = "A3_農薬散布作業基準.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Knowledge/Text", level=3, title="農薬散布 作業基準",
              description="Tiêu chuẩn phun thuốc BVTV: cột 区分 là ô gộp dọc viết chữ dọc (縦書き); ô gộp không đều "
                          "(項目 gộp 2 dòng, 基準 gộp 3 cột hoặc 2 cột × 2 dòng, dòng 13–14 chia 2+1 cột); màu nền có chú "
                          "giải ở dòng 2 (vàng = sửa đổi năm 2025, xám = khuyến nghị, không bắt buộc); 1 dòng gạch ngang = "
                          "quy định đã bỏ (không có chú giải); 1 ghi chú (legacy note).",
              route="RAG (+ Rules)",
              features=["chữ dọc 縦書き", "ô gộp không đều / lồng nhau", "màu nền mang nghĩa + chú giải trong sheet",
                        "gạch ngang = dòng đã huỷ", "ghi chú (legacy note)"],
              tool_notes=TN.get(f, []))
    s = b.sheet("散布作業基準")
    s.widths({"A": 6, "B": 14, "C": 22, "D": 22, "E": 22, "F": 24})
    yellow = {"bg_color": YELLOW, "style_meaning": "2025年度改訂"}
    grey = {"bg_color": GREY, "style_meaning": "任意（推奨）"}
    strike = {"font_strikeout": True, "style_meaning": "廃止（取消線、凡例なし）"}
    b.legend({"fill": YELLOW}, "2025年度改訂", "散布作業基準!B2")
    b.legend({"fill": GREY}, "任意（推奨・必須ではない）", "散布作業基準!C2")
    b.legend({"strike": True}, "廃止された基準（参考として残っている）", None, "không có chú giải trong sheet; chỉ là quy ước")
    s.m("A1:F1", "農薬散布 作業基準（露地野菜）", **{"bold": True, "font_size": 14, "align": "center"})
    s.v("A2", "凡例")
    s.v("B2", "2025年度改訂", **{"bg_color": YELLOW, "border": 1, "style_meaning": "凡例: 黄色 = 2025年度改訂"})
    s.v("C2", "任意（推奨）", **{"bg_color": GREY, "border": 1, "style_meaning": "凡例: 灰色 = 任意（推奨）"})
    s.region("A2:C2", "legend", "Rules", "chú giải màu: vàng = sửa đổi 2025, xám = không bắt buộc")
    s.v("A4", "区分", **HDR), s.v("B4", "項目", **HDR), s.m("C4:E4", "基準", **HDR), s.v("F4", "備考", **HDR)
    vert = {"rotation": 270, "border": 1, "align": "center", "bold": True, "style_meaning": "縦書きの区分見出し"}
    s.m("A5:A9", "準備", **vert)
    s.m("A10:A14", "散布", **vert)
    s.m("A15:A17", "片付け", **vert)
    s.m("B5:B6", "保護具", **BOX)
    s.m("C5:E5", "防除用マスク・保護メガネ・不浸透性手袋を着用する。", **BOX)
    s.m("C6:E6", "長袖・長ズボンの作業着を着用し、肌の露出をなくす。", **BOX, **yellow)
    s.v("B7", "薬剤の確認", **BOX)
    s.m("C7:E7", "ラベルで適用作物・希釈倍数・使用回数を確認する。", **BOX)
    s.v("F7", "使用回数は防除記録簿で確認", **BOX)
    s.m("B8:B9", "調合", **BOX)
    s.m("C8:E9", "調合は屋外の風通しのよい場所で行い、計量カップは薬剤ごとに使い分ける。", **BOX, **WRAP)
    s.m("F8:F9", "子どもの手の届かない場所で行う", **BOX, **WRAP)
    s.v("B10", "天候", **BOX)
    s.m("C10:E10", "風速3m/s以上、または降雨が予想される場合は散布しない。", **BOX, **yellow)
    s.comment("C10", "2025年4月改訂。旧基準は風速5m/s以上で中止。")
    s.v("B11", "時間帯", **BOX, **strike)
    s.m("C11:E11", "散布は早朝5時以前に行う。", **BOX, **strike)
    s.v("B12", "時間帯", **BOX)
    s.m("C12:E12", "散布は気温の低い朝夕に行い、日中の高温時を避ける。", **BOX)
    s.m("B13:B14", "周辺への配慮", **BOX)
    s.m("C13:D13", "隣接する圃場・住宅", **BOX)
    s.v("E13", "前日までに散布日時を連絡する。", **BOX, **WRAP)
    s.m("C14:D14", "養蜂場（半径2km以内）", **BOX, **grey)
    s.v("E14", "2日前までに連絡する。", **BOX, **grey)
    s.v("B15", "器具洗浄", **BOX)
    s.m("C15:E15", "散布器具は当日中に洗浄し、洗浄水は散布した圃場内にまく。", **BOX)
    s.v("B16", "残液", **BOX)
    s.m("C16:E16", "希釈液は使い切る量だけ調合し、残った液は保管しない。", **BOX)
    s.v("B17", "記録", **BOX)
    s.m("C17:E17", "散布日・薬剤名・希釈倍数・散布量を防除記録簿に記入する。", **BOX, **yellow)
    s.v("F17", "記録は3年間保存", **BOX)
    s.table("T1", "A4:F17", 1, ["区分", "項目", "基準", "備考"], "散布作業基準", "RAG", 13,
            "A: 区分 gộp dọc chữ dọc → fill-down; B gộp 2 dòng ở 5–6, 8–9, 13–14; C:E gộp ngang (13–14 chỉ C:D, E riêng); "
            "dòng 11 gạch ngang = đã bỏ, không phải quy định hiện hành; màu vàng = sửa đổi 2025, xám = không bắt buộc")
    s.region("B11:E11", "cancelled_rule", "ignore", "gạch ngang: quy định đã bỏ (không có chú giải)")
    return b.close()


def a4(out, img):
    f = "A4_ホテル客室清掃マニュアル.xlsx"
    logo = img / "a4_logo.png"
    base.logo_png(logo, "サンプルホテル")
    towel = img / "a4_towel.png"
    card_png(towel, "浴室のタオル配置", ["バスタオル 2枚（棚の上段）", "フェイスタオル 2枚（洗面台横）", "バスマット 1枚（浴室出口）"])
    bed = img / "a4_bed.png"
    card_png(bed, "ベッド見本", ["枕 2・デュベ 1", "ベッドスロー 1（足元）"], w=240, color="#7F6000")
    b = Book3(out, f, plan_days=["D3"], group="Knowledge/Text", level=4, title="ホテル客室清掃マニュアル",
              description="Sổ tay dọn phòng khách sạn: luồng công việc chỉ có trong shape (4 hình chữ nhật có chữ, 3 "
                          "mũi tên connector, 1 mũi tên khối), 1 nhóm shape (2 hình chứa điều kiện bắt đầu); bảng bước có "
                          "các bước con được nhóm dòng (outline) và thu gọn; 1 ô gộp chứa giá trị ở ô không phải trái-trên "
                          "(tiêu chuẩn cũ bị che); logo là ảnh trôi (không theo ô), ảnh bố trí khăn gắn theo ô, ảnh "
                          "mẫu giường đặt trong ô (Place in cell).",
              route="RAG",
              features=["shape hình chữ nhật có chữ", "mũi tên connector", "mũi tên khối", "nhóm shape",
                        "nhóm dòng (outline) thu gọn", "giá trị trong ô gộp không ở ô trái-trên", "ảnh trôi",
                        "ảnh gắn theo ô", "ảnh trong ô (Place in cell)", "nội dung chỉ có trong shape / ảnh"],
              tool_notes=TN.get(f, []))
    s = b.sheet("客室清掃")
    s.widths({"A": 4, "B": 14, "C": 30, "D": 14, "E": 14, "F": 10, "G": 26})
    s.m("A1:G1", "客室清掃マニュアル（スタンダードルーム）", **{"bold": True, "font_size": 14})
    s.image2("F1", logo, "ロゴ: サンプルホテル", "floating", 0.4)
    s.v("A2", "作業の流れ", **BOLD)
    r1 = s.shape("B3", "rect", "入室・換気", w=95, h=40)
    c1 = s.shape("C3", "connector", "", w=40, h=40, x_offset=5)
    r2 = s.shape("C3", "rect", "ベッドメイク", w=110, h=40, x_offset=50)
    c2 = s.shape("C3", "connector", "", w=45, h=40, x_offset=165)
    r3 = s.shape("D3", "rect", "浴室清掃", w=90, h=40, x_offset=5)
    c3 = s.shape("E3", "connector", "", w=30, h=40, x_offset=0)
    r4 = s.shape("E3", "rect", "最終点検", w=90, h=40, x_offset=35)
    ar = s.shape("F3", "rightArrow", "", w=50, h=30, x_offset=60, y_offset=5, fill="#C9DAF8")
    g1 = s.shape("B5", "rect", "開始: チェックアウト後30分以内", w=230, h=34, fill="#FFF2CC")
    g2 = s.shape("D5", "roundRect", "連泊の客室はベッドメイクのみ", w=230, h=34, fill="#FFF2CC")
    s.group("G1", [g1, g2], "điều kiện bắt đầu dọn phòng (2 shape được nhóm)")
    s.region("B3:G6", "flow_shapes", "RAG",
             "thứ tự: 入室・換気 → ベッドメイク → 浴室清掃 → 最終点検 → (mũi tên khối: sang phòng tiếp theo); "
             "nhóm shape: bắt đầu trong 30 phút sau check-out; phòng ở tiếp chỉ làm giường. Chỉ có trong shape.")
    hdr = ["手順", "作業", "基準", "目安(分)", "見本"]
    s.v("B8", "手順", **HDR), s.v("C8", "作業", **HDR), s.m("D8:E8", "基準", **HDR), s.v("F8", "目安(分)", **HDR)
    s.v("G8", "見本", **HDR)
    s.ws.outline_settings(True, False, True, False)  # summary rows above their detail rows
    plan = [(9, "1", "入室・換気", "窓を開け5分換気する", 5, ["・ノック2回と声かけで在室を確認", "・忘れ物は遺失物台帳に記録"]),
            (12, "2", "ベッドメイク", "シーツは毎回交換する", 15, ["・シーツは角を三角に折り込む", "・枕カバーの口は窓と反対側", "・デュベのしわを伸ばす"]),
            (16, "3", "浴室清掃", "髪の毛・水滴を残さない", 12, ["・鏡は乾いたクロスで仕上げる", "・排水口の髪の毛を除去"]),
            (19, "4", "アメニティ補充", "客室タイプ別の数量表どおり", 5, []),
            (20, "5", "最終点検", "照明・空調・テレビの動作確認", 3, [])]
    for r, no, work, std, mins, subs in plan:
        s.v(f"B{r}", no, **BOX)
        s.v(f"C{r}", work, **BOX)
        s.m(f"D{r}:E{r}", std, **BOX)
        s.v(f"F{r}", mins, **BOX)
        for k, sub in enumerate(subs):
            s.v(f"C{r + 1 + k}", sub)
        if subs:
            s.group_rows(r + 1, r + len(subs), collapsed=True, summary=r)
    s.outline_rows = [{**o, "summary_position": "above"} for o in s.outline_rows]
    s.covered("E12", "連泊時は3日ごとに交換（旧基準）", "D12:E12",
              note="ô bị che trong vùng gộp D12:E12: tiêu chuẩn cũ; Excel không hiển thị")
    s.f("F21", "=SUM(F9:F20)", 40, None, "合計目安時間 = 各手順の目安の合計", **{"bold": True, "border": 1})
    s.v("C21", "合計", **{"bold": True})
    s.cell_image("G12", bed, "ベッド見本: 枕2・デュベ1・ベッドスロー1（足元）")
    s.image2("G16", towel, "浴室のタオル配置: バスタオル2枚（棚の上段）・フェイスタオル2枚（洗面台横）・バスマット1枚（浴室出口）",
             "move_and_size", 0.55)
    s.table("T1", "B8:G21", 1, hdr, "清掃手順", "RAG", 5,
            "dòng 10–11, 13–15, 17–18 là bước con (outline level 1, đang thu gọn = ẩn); E12 có giá trị bị che; "
            "G12 là ảnh trong ô; dòng 21 là tổng")
    s.region("G16:G21", "image_towels", "RAG", "ảnh gắn theo ô (move and size): bố trí khăn chỉ có trong ảnh")
    s.region("F1:G1", "logo_floating", "ignore", "logo, ảnh trôi")
    return b.close()


# ---- B: Structured -----------------------------------------------------------------------------------------------

def b3(out, img):
    f = "B3_部品寸法検査記録.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Structured", level=3, title="部品寸法検査記録",
              description="Hồ sơ kiểm tra kích thước linh kiện: header 3 cấp (寸法検査 → 外径 / 全長 → 測定1 / 測定2 / "
                          "平均; 外観検査 → 目視 → キズ / バリ), ロットNo / 検査日 / 検査者 gộp dọc 3 dòng; màu nền mang "
                          "nghĩa có chú giải ở dòng 2 (vàng = cần đo lại, hồng = ngoài dung sai); cột 平均 là công thức "
                          "AVERAGE; cố định khung tại C7.",
              route="DB",
              features=["header 3 cấp", "màu nền mang nghĩa + chú giải trong sheet", "freeze panes", "AVERAGE",
                        "số thập phân 0.000 / 0.00", "ô gộp dọc trong header"],
              tool_notes=TN.get(f, []))
    s = b.sheet("寸法検査")
    s.widths({"A": 11, "B": 11, "C:H": 9, "I:J": 6, "K": 9})
    s.m("A1:K1", "部品寸法検査記録（シャフト SF-20）", **{"bold": True, "font_size": 14})
    yellow = {"bg_color": YELLOW, "style_meaning": "要再測定"}
    pink = {"bg_color": PINK, "style_meaning": "規格外"}
    b.legend({"fill": YELLOW}, "要再測定", "寸法検査!B2")
    b.legend({"fill": PINK}, "規格外（不合格）", "寸法検査!C2")
    s.v("A2", "凡例:")
    s.v("B2", "要再測定", **{"bg_color": YELLOW, "border": 1, "style_meaning": "凡例: 黄色 = 要再測定"})
    s.v("C2", "規格外", **{"bg_color": PINK, "border": 1, "style_meaning": "凡例: 桃色 = 規格外"})
    s.m("D2:K2", "単位: mm。平均は自動計算。", **{"align": "right"})
    s.region("A2:C2", "legend", "DB", "chú giải màu: vàng = cần đo lại, hồng = ngoài dung sai")
    s.m("A4:A6", "ロットNo", **HDR), s.m("B4:B6", "検査日", **HDR), s.m("K4:K6", "検査者", **HDR)
    s.m("C4:H4", "寸法検査", **HDR), s.m("I4:J4", "外観検査", **HDR)
    s.m("C5:E5", "外径 φ20.000±0.050", **HDR), s.m("F5:H5", "全長 50.00±0.10", **HDR), s.m("I5:J5", "目視", **HDR)
    s.row("C6", ["測定1", "測定2", "平均", "測定1", "測定2", "平均", "キズ", "バリ"], **HDR)
    D = Decimal
    lots = [("L25-1101", dt.date(2025, 11, 4), "19.998", "20.002", "50.02", "49.98", "無", "無", "小林", None),
            ("L25-1102", dt.date(2025, 11, 4), "20.010", "20.014", "50.04", "50.06", "無", "無", "小林", None),
            ("L25-1103", dt.date(2025, 11, 5), "20.046", "20.050", "50.01", "49.99", "無", "無", "大野", ("C", "y")),
            ("L25-1104", dt.date(2025, 11, 5), "19.990", "19.994", "50.12", "50.10", "無", "有", "大野", ("H", "p")),
            ("L25-1105", dt.date(2025, 11, 6), "20.004", "20.000", "49.96", "49.94", "無", "無", "小林", None),
            ("L25-1106", dt.date(2025, 11, 6), "19.944", "19.948", "50.00", "50.02", "有", "無", "高田", ("E", "p")),
            ("L25-1107", dt.date(2025, 11, 7), "20.020", "20.024", "50.08", "50.06", "無", "無", "高田", ("G", "y")),
            ("L25-1108", dt.date(2025, 11, 7), "20.002", "19.998", "50.00", "50.00", "無", "無", "小林", None),
            ("L25-1109", dt.date(2025, 11, 10), "19.980", "19.984", "49.92", "49.90", "無", "無", "大野", ("F", "y")),
            ("L25-1110", dt.date(2025, 11, 10), "20.012", "20.016", "50.04", "50.02", "無", "無", "高田", None)]
    for i, (lot, d, o1, o2, l1, l2, kz, br, who, mark) in enumerate(lots):
        r = 7 + i
        o1, o2, l1, l2 = D(o1), D(o2), D(l1), D(l2)
        oa, la = (o1 + o2) / 2, (l1 + l2) / 2
        assert oa == oa.quantize(D("0.001")) and la == la.quantize(D("0.01")), "no rounding ties in the averages"
        hit = {}
        if mark:
            hit[mark[0]] = yellow if mark[1] == "y" else pink
        if abs(oa - 20) > D("0.05"):
            hit["E"] = pink
        if abs(la - 50) > D("0.1"):
            hit["H"] = pink
        s.v(f"A{r}", lot, **BOX)
        s.v(f"B{r}", d, DATE, **BOX)
        s.v(f"C{r}", o1, DEC3, **BOX, **hit.get("C", {}))
        s.v(f"D{r}", o2, DEC3, **BOX, **hit.get("D", {}))
        s.f(f"E{r}", f"=AVERAGE(C{r}:D{r})", oa, DEC3, **BOX, **hit.get("E", {}))
        s.v(f"F{r}", l1, DEC2, **BOX, **hit.get("F", {}))
        s.v(f"G{r}", l2, DEC2, **BOX, **hit.get("G", {}))
        s.f(f"H{r}", f"=AVERAGE(F{r}:G{r})", la, DEC2, **BOX, **hit.get("H", {}))
        s.row(f"I{r}", [kz, br, who], **BOX)
    last = 6 + len(lots)
    s.freeze("C7")
    s.table("T1", f"A4:K{last}", 3,
            ["ロットNo", "検査日", "寸法検査/外径 φ20.000±0.050/測定1", "寸法検査/外径 φ20.000±0.050/測定2",
             "寸法検査/外径 φ20.000±0.050/平均", "寸法検査/全長 50.00±0.10/測定1", "寸法検査/全長 50.00±0.10/測定2",
             "寸法検査/全長 50.00±0.10/平均", "外観検査/目視/キズ", "外観検査/目視/バリ", "検査者"],
            "寸法検査記録", "DB", len(lots),
            "header 3 cấp (dòng 4–6); A/B/K gộp dọc 3 dòng; màu nền ô = 要再測定 / 規格外 (chỉ có trong định dạng)")
    return b.close()


def b4(out, img):
    f = "B4_生徒名簿_部活動.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Structured", level=4, title="2年1組 名簿・部活動一覧",
              description="Danh sách học sinh và bảng câu lạc bộ đặt sát nhau trên cùng các dòng, KHÔNG có cột trống ở "
                          "giữa (A:E và F:H); họ tên có furigana (phonetic run) ở cả hai bảng; 2 học sinh bị gạch ngang "
                          "= đã chuyển trường (không có chú giải); số điện thoại là chữ.",
              route="DB",
              features=["2 bảng sát nhau không có cột trống", "furigana (phonetic)", "gạch ngang = dòng đã huỷ",
                        "số điện thoại dạng chữ", "tiêu đề gộp trên cả hai bảng"],
              tool_notes=TN.get(f, []))
    s = b.sheet("名簿")
    s.widths({"A": 6, "B": 16, "C": 6, "D": 12, "E": 16, "F": 12, "G": 16, "H": 14})
    s.m("A1:H1", "2025年度 2年1組 名簿・部活動一覧", **{"bold": True, "font_size": 14})
    s.row("A3", ["番号", "氏名", "性別", "部活動", "保護者連絡先"], **HDR)
    s.row("F3", ["部活動名", "顧問", "活動日"], **HDR)
    students = [("青木 葵", [(0, 2, "アオキ"), (3, 4, "アオイ")], "女", "吹奏楽部"),
                ("石井 陽斗", [(0, 2, "イシイ"), (3, 5, "ハルト")], "男", "サッカー部"),
                ("上野 真央", [(0, 2, "ウエノ"), (3, 5, "マオ")], "女", "美術部"),
                ("岡本 蒼", [(0, 2, "オカモト"), (3, 4, "ソウ")], "男", "バスケットボール部"),
                ("片山 結菜", [(0, 2, "カタヤマ"), (3, 5, "ユイナ")], "女", "吹奏楽部"),
                ("菊地 湊", [(0, 2, "キクチ"), (3, 4, "ミナト")], "男", "科学部"),
                ("熊谷 杏", [(0, 2, "クマガイ"), (3, 4, "アン")], "女", "バスケットボール部"),
                ("小松 律", [(0, 2, "コマツ"), (3, 4, "リツ")], "男", "サッカー部"),
                ("酒井 心春", [(0, 2, "サカイ"), (3, 5, "コハル")], "女", "美術部"),
                ("篠原 大和", [(0, 2, "シノハラ"), (3, 5, "ヤマト")], "男", "陸上部"),
                ("須田 凛", [(0, 2, "スダ"), (3, 4, "リン")], "女", "陸上部"),
                ("瀬川 悠真", [(0, 2, "セガワ"), (3, 5, "ユウマ")], "男", "科学部")]
    moved = {4, 9}  # 1-based student numbers that moved to another school (struck through)
    strike = {"font_strikeout": True, "style_meaning": "転出（在籍していない、凡例なし）"}
    b.legend({"strike": True}, "転出した生徒（在籍していない）", None, "không có chú giải trong sheet; chỉ là quy ước")
    for i, (nm, runs, sex, club) in enumerate(students, 1):
        r = 3 + i
        st = {**BOX, **(strike if i in moved else {})}
        s.v(f"A{r}", i, **st)
        s.furigana(f"B{r}", nm, runs, **st)
        s.v(f"C{r}", sex, **st)
        s.v(f"D{r}", club, **st)
        s.v(f"E{r}", f"090-0000-{1000 + 37 * i:04d}", **st)
    last = 3 + len(students)
    clubs = [("吹奏楽部", "中川 智子", [(0, 2, "ナカガワ"), (3, 5, "トモコ")], "月・水・金"),
             ("サッカー部", "原田 健", [(0, 2, "ハラダ"), (3, 4, "ケン")], "火・木・土"),
             ("美術部", "藤井 彩", [(0, 2, "フジイ"), (3, 4, "アヤ")], "水"),
             ("バスケットボール部", "本田 誠", [(0, 2, "ホンダ"), (3, 4, "マコト")], "月・木"),
             ("科学部", "松尾 直樹", [(0, 2, "マツオ"), (3, 5, "ナオキ")], "金"),
             ("陸上部", "村上 亮", [(0, 2, "ムラカミ"), (3, 4, "リョウ")], "火・木")]
    for i, (cl, t, runs, days) in enumerate(clubs):
        r = 4 + i
        s.v(f"F{r}", cl, **BOX)
        s.furigana(f"G{r}", t, runs, **BOX)
        s.v(f"H{r}", days, **BOX)
    s.table("T1", f"A3:E{last}", 1, ["番号", "氏名", "性別", "部活動", "保護者連絡先"], "名簿", "DB", len(students),
            "sát cạnh T2 (không có cột trống giữa E và F); dòng 7 và 12 gạch ngang = chuyển trường; B có furigana")
    s.table("T2", f"F3:H{3 + len(clubs)}", 1, ["部活動名", "顧問", "活動日"], "部活動一覧", "DB", len(clubs),
            "nằm sát T1 trên dòng 3–9; G có furigana")
    b.relations.append({"target": f"名簿!D4:D{last}", "meaning": "部活動 → 部活動一覧.部活動名 (khoá ngoại bằng chữ)",
                        "formula": None, "sources": [f"名簿!F4:F{3 + len(clubs)}"]})
    return b.close()


# ---- C: Semi-structured ------------------------------------------------------------------------------------------

def c3(out, img):
    f = "C3_動物病院_診療明細書.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Semi-structured", level=3, title="動物病院 診療明細書",
              description="Hoá đơn khám thú y: khối đầu gộp ô; bảng mục có 区分 gộp dọc và cột 金額 gộp E:F ở mỗi dòng; "
                          "ô 合計 gộp E20:F20 có công thức ở E20 nhưng ô bị che F20 còn giữ một số tổng cũ (Excel không hiển "
                          "thị); chữ đỏ = lưu ý cho chủ nuôi (không có chú giải).",
              route="JSON",
              features=["giá trị trong ô gộp không ở ô trái-trên", "ô gộp lồng / không đều", "chữ đỏ = cần chú ý",
                        "khối đầu gộp ô", "công thức tổng / thuế"],
              tool_notes=TN.get(f, []))
    s = b.sheet("診療明細")
    s.widths({"A": 8, "B": 28, "C": 7, "D": 10, "E": 10, "F": 10})
    s.m("A1:F1", "診療明細書", **{"bold": True, "font_size": 15, "align": "center"})
    for r, k, v, nf in ((3, "飼い主様", "森田 様", None), (4, "患者", "モカ（犬・7歳）", None), (5, "診療日", dt.date(2025, 11, 12), DATE)):
        s.m(f"A{r}:B{r}", k, **{"bold": True, "border": 1})
        s.m(f"C{r}:F{r}", v, nf, **{"border": 1, "align": "left"})
    s.region("A1:F5", "header_block", "JSON")
    s.v("A7", "区分", **HDR), s.v("B7", "項目", **HDR), s.v("C7", "数量", **HDR), s.v("D7", "単価", **HDR)
    s.m("E7:F7", "金額", **HDR)
    groups = [("診察", [("再診料", 1, 1500), ("時間外加算", 1, 1000)]),
              ("検査", [("血液検査（一般）", 1, 6000), ("血液検査（生化学10項目）", 1, 8500), ("レントゲン", 2, 3500)]),
              ("処置", [("皮下点滴", 1, 2500), ("注射（抗生剤）", 1, 1800)]),
              ("薬剤", [("内服薬（7日分）", 7, 280), ("外用薬", 1, 1200)])]
    r = 8
    total = 0
    for cat, rows in groups:
        if len(rows) > 1:
            s.m(f"A{r}:A{r + len(rows) - 1}", cat, **{"border": 1, "valign": "top"})
        else:
            s.v(f"A{r}", cat, **BOX)
        for nm, q, p in rows:
            s.v(f"B{r}", nm, **BOX)
            s.v(f"C{r}", q, **BOX)
            s.v(f"D{r}", p, INT, **BOX)
            s.m(f"E{r}:F{r}", q * p, INT, formula=f"=C{r}*D{r}", **BOX)
            total += q * p
            r += 1
    last = r - 1  # 16
    tax = int(rdown(Decimal(total) * Decimal("0.1")))
    s.m("A18:D18", "小計", **{"bold": True, "border": 1, "align": "right"})
    s.m("E18:F18", total, INT, formula=f"=SUM(E8:E{last})", meaning="小計 = 金額の合計", **BOX)
    s.m("A19:D19", "消費税（10%）", **{"bold": True, "border": 1, "align": "right"})
    s.m("E19:F19", tax, INT, formula="=ROUNDDOWN(E18*0.1,0)", meaning="消費税 = 小計 × 10%（切捨て）", **BOX)
    s.m("A20:D20", "合計（税込）", **{"bold": True, "border": 1, "align": "right"})
    s.m("E20:F20", total + tax, YEN, formula="=E18+E19", meaning="合計 = 小計 + 消費税", **{"bold": True, "border": 1})
    stale = 31570
    s.covered("F20", stale, "E20:F20", YEN,
              note="số tổng cũ (trước khi thêm dòng) nằm ở ô bị che F20; Excel chỉ hiển thị E20; không phải tổng thật")
    s.region("A18:F20", "totals", "JSON", "E20 là tổng thật; F20 bị che giữ số cũ 31,570 → không được dùng")
    red = {"font_color": RED, "style_meaning": "飼い主への注意事項（赤字、凡例なし）"}
    b.legend({"font_color": RED}, "飼い主への注意事項", None, "không có chú giải trong sheet; chỉ là quy ước")
    s.m("A22:F23", "次回来院: 11月19日（抜糸・再検査）。当日は朝食を抜いてお越しください。", **{**WRAP, "border": 1})
    s.m("A24:F24", "※ 内服薬は必ず食後に与えてください。嘔吐が続く場合はすぐにご連絡ください。", **red)
    s.m("A25:F25", "※ 混合ワクチンの接種期限: 2026年1月15日", **{**red, "bold": True})
    s.region("A22:F25", "notes", "RAG", "dòng 24–25 chữ đỏ = lưu ý quan trọng")
    s.table("T1", f"A7:F{last}", 1, ["区分", "項目", "数量", "単価", "金額"], "診療明細", "JSON", last - 7,
            "区分 gộp dọc → fill-down; 金額 gộp E:F mỗi dòng")
    return b.close()


def c4(out, img):
    f = "C4_設備定期点検見積書.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Semi-structured", level=4, title="工場設備 定期点検 御見積書",
              description="Báo giá kiểm tra định kỳ thiết bị nhà máy: bảng 作業費 (B:F) và 部品費 (G:J) nằm sát nhau trên "
                          "cùng các dòng, KHÔNG có cột trống; cột A là nhãn gộp dọc viết chữ dọc; tên hạng mục 天井クレーン "
                          "gộp 2 dòng có 2 dòng tiền; 金額 作業費 = 人数 × 時間 × 単価; tổng 2 bảng cộng lên ô 御見積金額 ở "
                          "trên; print titles dòng 8–9, ngắt trang thủ công sau dòng 20, header/footer, vùng in.",
              route="JSON",
              features=["2 bảng sát nhau không có cột trống", "chữ dọc 縦書き", "ô gộp không đều",
                        "print titles", "ngắt trang thủ công", "header / footer trang in", "vùng in",
                        "tham chiếu ngược lên ô tóm tắt"],
              tool_notes=TN.get(f, []))
    s = b.sheet("御見積書")
    s.widths({"A": 4, "B": 24, "C:D": 6, "E": 9, "F": 11, "G": 20, "H": 6, "I": 9, "J": 11})
    s.m("A1:J1", "設備定期点検 御見積書", **{"bold": True, "font_size": 15, "align": "center"})
    s.m("A3:E3", "サンプル精機株式会社　御中", **{"bold": True, "font_size": 12, "bottom": 1})
    s.v("G3", "見積番号"), s.m("H3:J3", "MT-2025-0412")
    s.v("G4", "発行日"), s.m("H4:J4", dt.date(2025, 11, 17), DATE, **{"align": "left"})
    s.v("G5", "有効期限"), s.m("H5:J5", "発行日より30日")
    s.m("B8:F8", "作業費", **HDR)
    s.m("G8:J8", "部品費", **HDR)
    s.row("B9", ["作業内容", "人数", "時間", "単価", "金額"], **HDR)
    s.row("G9", ["部品名", "数量", "単価", "金額"], **HDR)
    s.m("A8:A20", "定期点検（年次）", **{"rotation": 270, "border": 1, "align": "center", "bold": True,
                                       "style_meaning": "縦書きのラベル（両表にかかる区分）"})
    work = [(10, "コンプレッサー分解点検", 2, 6, 6500), (11, "冷却塔清掃", 2, 4, 6000), (12, "ボイラー燃焼調整", 1, 3, 8000),
            (13, None, 2, 4, 6500), (14, None, 2, 3, 6500), (15, "制御盤絶縁測定", 1, 2, 7000), (16, "試運転・報告書作成", 1, 4, 5500)]
    s.m("B13:B14", "天井クレーン点検（走行・巻上）", **{**BOX, **WRAP})
    wsum = 0
    for r, nm, n, h, p in work:
        if nm:
            s.v(f"B{r}", nm, **BOX)
        s.v(f"C{r}", n, **BOX), s.v(f"D{r}", h, **BOX), s.v(f"E{r}", p, INT, **BOX)
        s.f(f"F{r}", f"=C{r}*D{r}*E{r}", n * h * p, INT, **BOX)
        wsum += n * h * p
    parts = [(10, "エアフィルター", 4, 3200), (11, "ドレンバルブ", 2, 8500), (12, "パッキン類一式", 1, 12000),
             (13, "ワイヤーロープ給油剤", 2, 2400), (14, "制御用リレー", 3, 4600)]
    psum = 0
    for r, nm, q, p in parts:
        s.v(f"G{r}", nm, **BOX), s.v(f"H{r}", q, **BOX), s.v(f"I{r}", p, INT, **BOX)
        s.f(f"J{r}", f"=H{r}*I{r}", q * p, INT, **BOX)
        psum += q * p
    wt, pt = int(rdown(Decimal(wsum) * Decimal("0.1"))), int(rdown(Decimal(psum) * Decimal("0.1")))
    for r, lab, fw, vw, fp, vp in ((18, "小計", "=SUM(F10:F17)", wsum, "=SUM(J10:J17)", psum),
                                   (19, "消費税（10%）", "=ROUNDDOWN(F18*0.1,0)", wt, "=ROUNDDOWN(J18*0.1,0)", pt),
                                   (20, "合計（税込）", "=F18+F19", wsum + wt, "=J18+J19", psum + pt)):
        s.m(f"B{r}:E{r}", lab, **{"bold": True, "border": 1, "align": "right"})
        s.f(f"F{r}", fw, vw, YEN if r == 20 else INT, f"作業費 {lab}", **BOX)
        s.m(f"G{r}:I{r}", lab, **{"bold": True, "border": 1, "align": "right"})
        s.f(f"J{r}", fp, vp, YEN if r == 20 else INT, f"部品費 {lab}", **BOX)
    s.m("B6:D6", "御見積金額（税込）", **{"bold": True, "border": 1, "bg_color": "#FFF2CC"})
    s.m("E6:F6", wsum + wt + psum + pt, YEN, formula="=F20+J20", meaning="御見積金額 = 作業費合計 + 部品費合計",
        **{"bold": True, "border": 1, "font_size": 12})
    s.region("B6:F6", "summary_box", "JSON", "= F20 + J20, không cộng thêm")
    s.m("B23:J27", "【作業条件】\n1. 作業は工場の計画停止日（土曜）に実施します。\n2. 部品の追加交換が必要な場合は事前にご相談します。"
                   "\n3. 高所作業車が必要な場合は別途お見積りします。", **{**WRAP, "border": 1})
    s.region("B23:J27", "conditions", "RAG", "điều kiện; nằm ở trang 2 do ngắt trang sau dòng 20")
    s.table("T1", "B8:F20", 2, ["作業内容", "人数", "時間", "単価", "金額"], "作業費", "JSON", 7,
            "sát cạnh T2 (F|G không có cột trống); B13:B14 gộp: 1 hạng mục 2 dòng tiền; dòng 18–20 là tổng")
    s.table("T2", "G8:J20", 2, ["部品名", "数量", "単価", "金額"], "部品費", "JSON", 5,
            "sát cạnh T1; dòng 15–17 trống; dòng 18–20 là tổng")
    s.print_titles(8, 9)
    s.page_breaks([20])
    s.header_footer("&R見積番号 MT-2025-0412", "&C&P / &N", "phải: 見積番号 MT-2025-0412", "giữa: trang / tổng số trang")
    s.print_area("A1:J28")
    return b.close()


# ---- D: Mixed ----------------------------------------------------------------------------------------------------

def d3(out, img):
    f = "D3_農産物出荷実績_ピボット.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Mixed", level=3, title="農産物 出荷実績（ピボット・月別集計）",
              description="Kết quả xuất hàng nông sản: sheet 「出荷明細」 là bảng dữ liệu gốc; sheet 「月別集計」 dùng "
                          "SUMIFS theo tháng × mặt hàng với dòng tổng tháng SUBTOTAL, các dòng chi tiết được nhóm (outline) "
                          "và tháng 4, 5 đang thu gọn; sheet 「ピボット」 có pivot table thật (tạo bằng LibreOffice UNO) "
                          "mặt hàng × tháng, tổng số lượng; 1 dòng văn bản ghi chú.",
              route="DB (明細) + ignore (集計, pivot: số dẫn xuất)",
              features=["pivot table", "nhóm dòng (outline) thu gọn", "SUBTOTAL", "SUMIFS khác sheet", "ghi chú văn bản"],
              tool_notes=TN.get(f, []))
    s = b.sheet("出荷明細")
    s.widths({"A": 12, "B": 6, "C": 10, "D": 14, "E": 10, "F": 12})
    hdr = ["出荷日", "月", "品目", "出荷先", "数量(kg)", "金額"]
    s.row("A1", hdr, **HDR)
    unit = {"キュウリ": 320, "トマト": 450, "ナス": 380}
    recs = [(dt.date(2025, 4, 8), "トマト", "市場A", 120), (dt.date(2025, 4, 15), "キュウリ", "市場A", 80),
            (dt.date(2025, 4, 22), "ナス", "直売所", 40), (dt.date(2025, 4, 25), "トマト", "スーパーB", 60),
            (dt.date(2025, 5, 7), "トマト", "市場A", 150), (dt.date(2025, 5, 12), "キュウリ", "スーパーB", 90),
            (dt.date(2025, 5, 20), "ナス", "市場A", 70), (dt.date(2025, 5, 28), "キュウリ", "直売所", 30),
            (dt.date(2025, 6, 3), "トマト", "市場A", 180), (dt.date(2025, 6, 10), "ナス", "スーパーB", 90),
            (dt.date(2025, 6, 17), "キュウリ", "市場A", 110), (dt.date(2025, 6, 24), "トマト", "直売所", 50),
            (dt.date(2025, 6, 27), "ナス", "直売所", 25)]
    for i, (d, it, to, q) in enumerate(recs):
        r = 2 + i
        s.row(f"A{r}", [d, f"{d.month}月", it, to, q, q * unit[it]], [DATE, None, None, None, INT, INT], **BOX)
    last = 1 + len(recs)
    s.table("T1", f"A1:F{last}", 1, hdr, "出荷明細", "DB", len(recs), "dữ liệu gốc; nguồn của pivot")
    items = ["キュウリ", "トマト", "ナス"]
    months = ["4月", "5月", "6月"]
    m = b.sheet("月別集計")
    m.widths({"A": 10, "B": 10, "C": 10, "D": 12})
    m.row("A1", ["月", "品目", "数量(kg)", "金額"], **HDR)
    r = 2
    sub_rows = []
    for mo in months:
        first = r
        for it in items:
            q = sum(x[3] for x in recs if f"{x[0].month}月" == mo and x[1] == it)
            m.v(f"A{r}", mo), m.v(f"B{r}", it)
            m.f(f"C{r}", f'=SUMIFS(出荷明細!$E$2:$E${last},出荷明細!$B$2:$B${last},A{r},出荷明細!$C$2:$C${last},B{r})', q, INT,
                "数量 = 出荷明細から 月 × 品目 で合計")
            m.f(f"D{r}", f'=SUMIFS(出荷明細!$F$2:$F${last},出荷明細!$B$2:$B${last},A{r},出荷明細!$C$2:$C${last},B{r})',
                q * unit[it], INT, "金額 = 出荷明細から 月 × 品目 で合計")
            r += 1
        qs = sum(x[3] for x in recs if f"{x[0].month}月" == mo)
        ms = sum(x[3] * unit[x[1]] for x in recs if f"{x[0].month}月" == mo)
        m.v(f"A{r}", f"{mo} 計", **BOLD)
        m.f(f"C{r}", f"=SUBTOTAL(9,C{first}:C{r - 1})", qs, INT, f"{mo} の数量計", **BOLD)
        m.f(f"D{r}", f"=SUBTOTAL(9,D{first}:D{r - 1})", ms, INT, f"{mo} の金額計", **BOLD)
        m.group_rows(first, r - 1, collapsed=(mo != "6月"), summary=r if mo != "6月" else None)
        sub_rows.append(r)
        r += 1
    tq = sum(x[3] for x in recs)
    tm = sum(x[3] * unit[x[1]] for x in recs)
    m.v(f"A{r}", "総計", **BOLD)
    m.f(f"C{r}", f"=SUBTOTAL(9,C2:C{r - 1})", tq, INT, "総計（SUBTOTAL は内側の SUBTOTAL を二重計上しない）", **BOLD)
    m.f(f"D{r}", f"=SUBTOTAL(9,D2:D{r - 1})", tm, INT, "総計", **BOLD)
    m.outline_rows = [{**o, "summary_position": "below"} for o in m.outline_rows]
    m.table("T1", f"A1:D{r}", 1, ["月", "品目", "数量(kg)", "金額"], "月別集計", "ignore", r - 1,
            f"số dẫn xuất từ 出荷明細; dòng {', '.join(map(str, sub_rows))} là tổng tháng, dòng {r} là tổng; "
            "chi tiết tháng 4, 5 thu gọn (ẩn)")
    p = b.sheet("ピボット")
    p.widths({"A": 16, "B:E": 10})
    p.v("A1", "※ 出荷明細から作成したピボットテーブル（データ更新時は手動で更新すること）")
    p.region("A1", "note", "RAG", "ghi chú: pivot phải làm mới bằng tay")
    # LibreOffice DataPilot layout (no filter button, anchor A3): data caption + column field on the first row,
    # row field + column items + grand total on the second, one row per item, grand total row last.
    p.expect("A3", "Sum - 数量(kg)"), p.expect("B3", "月")
    p.expect("A4", "品目")
    for j, mo in enumerate(months):
        p.expect(f"{'BCD'[j]}4", mo)
    p.expect("E4", "総計")
    for i, it in enumerate(items):
        p.expect(f"A{5 + i}", it)
        for j, mo in enumerate(months):
            p.expect(f"{'BCD'[j]}{5 + i}", sum(x[3] for x in recs if x[1] == it and f"{x[0].month}月" == mo), INT)
        p.expect(f"E{5 + i}", sum(x[3] for x in recs if x[1] == it), INT)
    p.expect("A8", "総計")
    for j, mo in enumerate(months):
        p.expect(f"{'BCD'[j]}8", sum(x[3] for x in recs if f"{x[0].month}月" == mo), INT)
    p.expect("E8", tq, INT)
    p.pivots.append({"name": "出荷量ピボット", "location": "A3:E8", "source": f"出荷明細!A1:F{last}", "rows": ["品目"],
                     "cols": ["月"], "data": [{"field": "数量(kg)", "function": "sum", "caption": "Sum - 数量(kg)"}],
                     "grand_total_caption": "総計", "made_with": "LibreOffice 26.2 UNO (DataPilot), saved as xlsx",
                     "note": "caption 'Sum - …' là của LibreOffice (Excel tiếng Nhật sẽ ghi '合計 / …')"})
    b.pivot_specs.append({"sheet": "ピボット", "anchor": "A3", "name": "出荷量ピボット", "source_sheet": "出荷明細",
                          "source_range": f"A1:F{last}", "row_field": 2, "col_field": 1, "data_field": 4,
                          "grand_total_name": "総計"})
    p.table("T1", "A3:E8", 2, ["品目", "4月", "5月", "6月", "総計"], "出荷量ピボット", "ignore", 3,
            "pivot table: số dẫn xuất; dòng 8 / cột E là tổng")
    return b.close()


def d4(out, img):
    f = "D4_外来予約枠ルール.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Mixed", level=4, title="外来予約枠 管理表と運用ルール",
              description="Bảng khung đặt lịch khám ngoại trú: header 3 cấp (曜日 → 午前/午後 → 枠/予約), 診療科 và 備考 "
                          "gộp dọc 3 dòng; định dạng có điều kiện mang nghĩa (nền hồng = đã kín chỗ, ngừng nhận; nền xám = "
                          "nghỉ khám khi 枠 = 0) với chú giải bằng chữ; 1 threaded comment có trả lời (H9) cạnh 1 ghi chú "
                          "kiểu cũ (A10); sheet 「運用ルール」 là quy tắc bằng chữ.",
              route="DB (khung, số đặt) + Rules (quy tắc)",
              features=["header 3 cấp", "định dạng có điều kiện đổi nghĩa", "threaded comment (có trả lời)",
                        "legacy note", "chú giải nghĩa định dạng bằng chữ", "ô gộp dọc trong header"],
              tool_notes=TN.get(f, []))
    s = b.sheet("予約枠")
    s.widths({"A": 12, "B:I": 7, "J": 28})
    s.m("A1:J1", "外来予約枠 管理表（11月第3週）", **{"bold": True, "font_size": 14})
    s.m("A2:J2", "凡例: 予約欄が桃色 = 満枠（新規予約の受付停止）／ 灰色 = 休診（枠 0）", **{"font_size": 9})
    s.region("A2:J2", "legend_text", "Rules", "chú giải cho định dạng có điều kiện")
    s.m("A4:A6", "診療科", **HDR), s.m("J4:J6", "備考", **HDR)
    s.m("B4:E4", "月曜", **HDR), s.m("F4:I4", "火曜", **HDR)
    for c0 in "BDFH":
        s.m(f"{c0}5:{col(c0, 1)}5", "午前" if c0 in "BF" else "午後", **HDR)
        s.v(f"{c0}6", "枠", **HDR), s.v(f"{col(c0, 1)}6", "予約", **HDR)
    deps = [("内科", [30, 30, 20, 12, 30, 27, 20, 20], ""),
            ("外科", [15, 9, 0, 0, 15, 15, 10, 6], "月曜午後は手術日"),
            ("整形外科", [20, 20, 15, 11, 20, 18, 10, 10], ""),
            ("小児科", [16, 16, 12, 8, 16, 10, 0, 0], ""),
            ("皮膚科", [12, 5, 12, 12, 0, 0, 12, 9], "火曜午前は休診")]
    hits_full, hits_off = [], []
    for i, (dep, vals, note) in enumerate(deps):
        r = 7 + i
        s.v(f"A{r}", dep, **BOX)
        for k, v in enumerate(vals):
            c = xl_col_to_name(1 + k)
            s.v(f"{c}{r}", v, **BOX)
            if k % 2 == 1 and vals[k - 1] > 0 and v >= vals[k - 1]:
                hits_full.append(f"{c}{r}")
            if k % 2 == 0 and v == 0:
                hits_off += [f"{c}{r}", f"{xl_col_to_name(2 + k)}{r}"]
        if note:
            s.v(f"J{r}", note, **BOX)
    s.cond("C7:C11 E7:E11 G7:G11 I7:I11", {"type": "formula", "criteria": "=AND(B7>0,C7>=B7)", "multi_range": "C7:C11 E7:E11 G7:G11 I7:I11"},
           {"bg_color": PINK}, "満枠（予約 ≥ 枠）→ 新規予約の受付停止", hits_full)
    s.cond("B7:I11", {"type": "formula", "criteria": "=INDEX($B7:$I7,1,(COLUMN(B7)-COLUMN($B7))-MOD(COLUMN(B7)-COLUMN($B7),2)+1)=0"},
           {"bg_color": GREY}, "休診（その時間帯の枠が 0）", sorted(hits_off))
    s.comment_threaded("H9", [("整形外科 中村", "2025-11-10T09:12:00.00", "12月から火曜午後の枠を15に増やす予定です。"),
                              ("医事課 佐々木", "2025-11-10T13:40:00.00", "承知しました。予約システムの設定変更は12/1に行います。")])
    s.comment("A10", "予防接種の枠（各回4件）を含む。")
    cols = ["診療科"] + [f"{d}/{t}/{k}" for d in ("月曜", "火曜") for t in ("午前", "午後") for k in ("枠", "予約")] + ["備考"]
    s.table("T1", "A4:J11", 3, cols, "外来予約枠", "DB", len(deps),
            "header 3 cấp; nền hồng / xám đến từ định dạng có điều kiện (không lưu trong ô); H9 có threaded comment "
            "(kế hoạch tăng khung), A10 có note")
    r_ = b.sheet("運用ルール")
    r_.widths({"A": 6, "B": 80})
    r_.row("A1", ["No", "ルール"], **HDR)
    rules = ["予約数が枠に達した時間帯は、新規予約を受け付けない（当日の急患は別枠で対応）。",
             "枠が 0 の時間帯は休診とし、予約システムでも選択できないようにする。",
             "枠の変更は前月20日までに医事課へ申請する。",
             "小児科の枠には予防接種の枠を含む。"]
    for i, x in enumerate(rules):
        r_.row(f"A{2 + i}", [i + 1, x], **WRAP)
    r_.table("T1", f"A1:B{1 + len(rules)}", 1, ["No", "ルール"], "運用ルール", "Rules", len(rules))
    return b.close()


# Observed with openpyxl 3.1.5 (normal, data_only, read_only), pandas 3.1.1 (engine openpyxl / calamine) and
# python-calamine 0.9.1 on the built files (scratch script, 2026-11-19).
TN.update({
    "A3_農薬散布作業基準.xlsx": [
        "python-calamine trả 21 vùng gộp (merged_cell_ranges) nhưng giá trị chỉ ở ô trái-trên; pandas không có thông tin gộp: A6–A9, A11–A14, A16–A17 (区分) trống → phải fill-down theo vùng gộp.",
        "Chữ dọc 縦書き: openpyxl alignment.textRotation = 255; giá trị chữ giống nhau ở mọi công cụ (chỉ là hiển thị).",
        "Màu nền vàng / xám chỉ openpyxl thấy (fill.fgColor.rgb = 'FFFFFF00' / 'FFD9D9D9'). Gạch ngang dòng 11 chỉ openpyxl thấy (font.strike = True): pandas / calamine đọc 「散布は早朝5時以前に行う。」 như quy định hiện hành, mâu thuẫn với dòng 12 cùng mục 時間帯.",
        "Ghi chú C10 (tiêu chuẩn cũ 5m/s) chỉ openpyxl đọc được (author 担当者)."],
    "A4_ホテル客室清掃マニュアル.xlsx": [
        "Luồng công việc chỉ nằm trong shape (4 hình chữ nhật, 3 connector mũi tên, 1 mũi tên khối, 1 nhóm 2 shape): openpyxl, pandas, python-calamine đều không đọc shape. openpyxl load rồi save xoá toàn bộ shape và nhóm (đã thử). Chỉ đọc được từ XML drawing hoặc ảnh render.",
        "Ô bị che E12 (tiêu chuẩn cũ): openpyxl chế độ thường trả None (MergedCell), nhưng openpyxl read_only, pandas (cả 2 engine) và python-calamine đều trả 「連泊時は3日ごとに交換（旧基準）」 như một ô bình thường cạnh D12 → lẫn tiêu chuẩn cũ với mới. LibreOffice cũng hiện và xuất giá trị này.",
        "Ảnh trong ô G12 (Place in cell): openpyxl trả '#VALUE!', python-calamine trả '', pandas trả NaN; ảnh không có trong ws._images; LibreOffice 26.2 hiện '#VALUE!'. openpyxl save xoá phần richData (mất ảnh).",
        "Ảnh logo (trôi) và ảnh bố trí khăn (gắn theo ô): openpyxl ws._images thấy cả 2, đều là TwoCellAnchor, phân biệt bằng editAs = 'absolute' / None; pandas / calamine không thấy ảnh. Bố trí khăn chỉ có trong ảnh → cần OCR / VLM.",
        "Dòng con 10–11, 13–15, 17–18 đang thu gọn: openpyxl thấy hidden + outlineLevel = 1; pandas / calamine trả như dòng thường (chỉ cột C có chữ) → phải gắn vào bước cha ở dòng trên (tổng ở trên, outline summary above)."],
    "B3_部品寸法検査記録.xlsx": [
        "Header 3 cấp dòng 4–6: '寸法検査' chỉ ở C4, '外径 …' chỉ ở C5 (D4:H4, D5:E5 trống ở pandas / calamine); calamine trả 10 vùng gộp. Phải fill ngang theo vùng gộp rồi ghép 3 dòng.",
        "Màu nền chỉ openpyxl thấy (fill.fgColor.rgb 'FFFFFF00' / 'FFFFC7CE'). Ô vàng C9, G13, F15 (cần đo lại) không suy ra được từ số; ô hồng E12, H10 trùng với giá trị ngoài dung sai.",
        "Freeze C7: chỉ openpyxl (ws.freeze_panes = 'C7').",
        "AVERAGE: cả 4 cách đọc trả giá trị đã lưu (float); định dạng 0.000 / 0.00 chỉ có ở openpyxl (number_format)."],
    "B4_生徒名簿_部活動.xlsx": [
        "Furigana: openpyxl, pandas (2 engine) và python-calamine đều chỉ trả chữ gốc (「青木 葵」), mất cách đọc; cách đọc chỉ có trong <rPh> của sharedStrings.xml. openpyxl load / save xoá furigana (đã thử).",
        "Hai bảng sát nhau (A:E và F:H, không có cột trống): mọi công cụ trả 1 lưới 8 cột; dòng 4–9 chứa cả học sinh lẫn câu lạc bộ, dòng 10–15 cột F:H trống.",
        "Gạch ngang dòng 7, 12 (chuyển trường) chỉ openpyxl thấy (font.strike = True): công cụ khác đếm 12 học sinh thay vì 10.",
        "Số điện thoại lưu dạng chữ: giữ nguyên ở mọi công cụ."],
    "C3_動物病院_診療明細書.xlsx": [
        "Ô bị che F20 chứa tổng cũ 31,570: openpyxl chế độ thường trả None, nhưng openpyxl read_only, pandas (2 engine) và python-calamine trả 31570 ngay cạnh tổng thật E20 (¥34,606) → dòng 合計 có 2 số. LibreOffice cũng hiển thị ¥31,570 ở F20 (Excel không).",
        "Chữ đỏ dòng 24–25 chỉ openpyxl thấy (font.color.rgb = 'FFFF0000').",
        "区分 gộp dọc (A8:A9, A10:A12, …): pandas trống ở các dòng dưới → fill-down; calamine trả 30 vùng gộp (kể cả E:F mỗi dòng)."],
    "C4_設備定期点検見積書.xlsx": [
        "Hai bảng B:F (作業費) và G:J (部品費) sát nhau trên dòng 8–20: mọi công cụ đọc theo dòng trộn hạng mục 作業 và 部品 vào cùng một dòng, không có cột trống để tách; chỉ header gộp B8:F8 / G8:J8 cho biết ranh giới.",
        "Nhãn chữ dọc A8:A20 (textRotation = 255 ở openpyxl): pandas đặt chữ ở A8, các dòng dưới trống. B13:B14 gộp: dòng 14 không có tên hạng mục ở pandas / calamine.",
        "Print titles '$8:$9', ngắt trang sau dòng 20, header phải 「見積番号 MT-2025-0412」, footer '&P / &N': chỉ openpyxl.",
        "E6 (御見積金額) = F20 + J20: cùng số tiền xuất hiện ở tóm tắt và ở 2 dòng tổng; không được cộng đôi."],
    "D3_農産物出荷実績_ピボット.xlsx": [
        "Pivot (do LibreOffice tạo): openpyxl đọc định nghĩa (ws._pivots: tên, location A3:E8) và giữ pivot khi save; giá trị pivot là ô thường đã lưu → pandas / calamine đọc như một bảng, không biết là số dẫn xuất.",
        "Caption 'Sum - 数量(kg)' là của LibreOffice. LibreOffice mở lại file sẽ dựng lại pivot và đổi '総計' thành 'Total Result' (bỏ qua grandTotalCaption); Excel hiển thị giá trị đã lưu.",
        "Outline: openpyxl thấy dòng ẩn [2, 3, 4, 6, 7, 8] (tháng 4, 5 thu gọn); pandas / calamine trả đủ dòng chi tiết + dòng tổng tháng + 総計 → cộng cả cột 数量 sẽ ra gấp 3 lần.",
        "File được LibreOffice lưu lại (để thêm pivot); cả 4 cách đọc vẫn trả đúng giá trị đã lưu của SUMIFS / SUBTOTAL."],
    "D4_外来予約枠ルール.xlsx": [
        "Threaded comment H9: openpyxl chỉ thấy legacy note với đoạn mở đầu tiếng Anh '[Threaded comment] Your version of Excel…' và author 'tc={GUID}'; tên người viết / trả lời chỉ có trong xl/threadedComments và xl/persons. pandas / calamine không đọc comment. openpyxl save xoá threaded comment (đã thử).",
        "Định dạng có điều kiện (満枠 / 休診): openpyxl trả 2 quy tắc ('AND(B7>0,C7>=B7)' và công thức INDEX/MOD), không trả ô nào thoả; nghĩa chỉ có khi tự đánh giá quy tắc. Chú giải A2 là chữ.",
        "Header 3 cấp dòng 4–6: '月曜' chỉ ở B4, '午前' chỉ ở B5; pandas / calamine trống ở các ô còn lại của vùng gộp → fill ngang 2 cấp.",
        "Legacy note A10 đọc được bằng openpyxl (author 担当者)."],
    "B5_ビル清掃_年間作業計画表.xlsx": [
        "大分類 (A6:A9, A10:A15) và 中分類 (B6:B7, B8:B9, B10:B12, B13:B14) gộp dọc lồng nhau: pandas / calamine chỉ có chữ ở dòng đầu, các dòng dưới trống → fill-down 2 cấp; nhóm 衛生管理 / 害虫 chỉ 1 dòng nên không gộp.",
        "Header 2 tầng: '上期' chỉ ở E4, '下期' chỉ ở K4, tháng ở dòng 5; pandas header=0 lấy dòng tiêu đề A1.",
        "2 bảng xếp chồng (T1 A4:Q16, T2 A19:Q23) trên cùng lưới cột: mọi công cụ trả 1 lưới 17 cột; fill-down ngây thơ cột A qua dòng trống 17–18 sẽ gán nhầm 大分類 cho tiêu đề bảng 2.",
        "○ / ◎ là chữ, giữ nguyên ở mọi công cụ; nghĩa của ◎ (立会い) chỉ có trong chú giải A2."],
    "C5_オフィス移転_御見積書.xlsx": [
        "196 vùng gộp: python-calamine trả đủ 196 (merged_cell_ranges), giá trị chỉ ở ô trái-trên; openpyxl chế độ thường trả None cho ô bị che; pandas không có thông tin gộp.",
        "2 bảng dùng chung dòng: pandas / calamine trả 1 lưới 40 cột, mỗi dòng chứa cả hạng mục 什器 lẫn 作業 (vd dòng 21: 'デスク…' | 336000 | '旧什器 搬出・梱包' | 98000). Cột ranh giới X không có giá trị, nhưng 20 cột khác (B, D, E, I…) cũng không có giá trị vì bị che bởi vùng gộp → tách theo 'cột trống' không được.",
        "Bản ghi cao 2 dòng: dòng thứ 2 của mỗi bản ghi trống ở mọi công cụ → đếm theo dòng sẽ ra gấp đôi bản ghi, một nửa trống.",
        "Dòng tên nhóm (A：本社 5F 執務室 …) chỉ có chữ ở cột A, dùng chung cho cả 2 bảng.",
        "19 ô 金額 của dòng trống lưu 0 (định dạng '#,##0;-#,##0;\"\"' nên Excel hiện trống): pandas / calamine / openpyxl data_only trả 0 → thành bản ghi ma (dòng 29: 0 | 0).",
        "pandas (cả 2 engine): cột AI có ngày 作成日 (AI4) nên cả cột thành datetime64, 70 ô trống thành NaT.",
        "Vùng in A1:AP72 chỉ openpyxl thấy (ws.print_area); calamine / pandas cắt còn 40 cột (AO:AP chỉ có ô bị che)."],
    "C6_厨房機器リース_御見積書.xlsx": [
        "306 vùng gộp; calamine trả đủ, giá trị chỉ ở ô trái-trên; bản ghi cao 2 dòng (dòng thứ 2 trống ở mọi công cụ).",
        "Bảng giá vốn ngoài vùng in (AR:BN) được pandas / calamine / openpyxl đọc như cột thường, cùng dòng với hạng mục báo giá (vd dòng 31: … | 980000 | … | 690000 | 1 | 690000 | 52000 …) → số nội bộ lẫn vào báo giá; chỉ openpyxl print_area ('A1:AP73') cho biết ranh giới.",
        "Nhãn '月額\\nリース料' chỉ ở A16 (vùng gộp A16:G21 bao cả header và dòng tổng): pandas / calamine trống ở A17:A21.",
        "43 ô công thức lưu 0 nhưng Excel hiện trống (dòng 20 của bảng tháng, các dòng trống của 4 bảng): mọi công cụ trả 0.",
        "4 bảng cùng dòng (機器 A:W, 工事 Y:AP, 機器原価 AR:BB, 工事原価 BD:BN): bảng giá vốn không có cột tên hàng, chỉ nối với hạng mục qua dòng; 数量 ở đó là công thức (=R31, =AK31)."],
    "C7_展示会ブース施工_御見積書.xlsx": [
        "5 bảng xếp chồng, mỗi bảng chia cột khác nhau: cột 金額 là Q (費用総括), AA (造作), V / AF / AK (電気), AB (人件費), W (運搬) → pandas header theo 1 dòng cho cả sheet vô nghĩa; mọi công cụ trả 1 lưới 37 cột.",
        "Header 2 tầng của bảng 電気・照明: dòng dưới có 2 lần '単価' và 2 lần '金額'; '本体' / '設置' chỉ ở ô đầu của vùng gộp → phải ghép tên cột theo vùng gộp.",
        "工程 gộp dọc 3 / 1 / 2 dòng: pandas / calamine chỉ có chữ ở dòng đầu → fill-down theo vùng gộp (không theo ô trống, vì cột 備考 cũng có ô trống thật).",
        "費用総括 ở trên tham chiếu xuống ô 小計 của 4 bảng: mọi công cụ trả giá trị đã lưu; cùng số tiền xuất hiện 2 lần (dòng tổng của bảng và dòng 総括), không được cộng đôi.",
        "pandas (cả 2 engine): cột AI có ngày 作成日 nên thành datetime64, 65 ô trống thành NaT."],
    "D5_福祉用具レンタル_料金表と規約.xlsx": [
        "品目 gộp dọc qua 2–6 dòng (車いす A8:F13 …), mỗi bản ghi cao 2 dòng: pandas / calamine có chữ 品目 ở dòng đầu, dòng thứ 2 của mỗi bản ghi trống hoàn toàn.",
        "Header 2 tầng: '利用者負担額（月額）' chỉ ở X6, '1割 / 2割 / 3割' ở dòng 7; các cột khác gộp dọc 2 dòng.",
        "Điều khoản: số điều (A:C) và nội dung (D:AP) gộp 3 dòng → mọi công cụ trả 1 dòng 2 ô + 2 dòng trống; nội dung là 1 chuỗi dài nằm ở cột D.",
        "'要介護2以上' (điều kiện thuê) nằm trong cột 備考 cỡ chữ 8: đọc được như chữ thường, công cụ không biết đó là quy tắc.",
        "解約手数料 là chữ ('半月分', '無料', '請求停止'): giữ nguyên ở mọi công cụ."],
})


# ---- 方眼紙 quotes and dense merged layouts ---------------------------------------------------------------------
# Structure of real quotes made on a square grid (every value sits in a merged block, records two rows tall, two
# tables sharing the same rows, a group title row cutting across both, an internal cost table outside the print
# area); industries and numbers are made up.

GRID = 2.3  # column width of a 方眼紙 sheet
L4 = [("品名", "A", "L", "text"), ("単価", "M", "P", "price"), ("数量", "Q", "R", "qty"), ("金額", "S", "W", "amount")]
L5 = [("メーカー", "A", "C", "text"), ("品名", "D", "M", "text"), ("単価", "N", "Q", "price"), ("数量", "R", "S", "qty"),
      ("金額", "T", "W", "amount")]
R4 = [("作業内容", "Y", "AF", "text"), ("単価", "AG", "AJ", "price"), ("数量", "AK", "AL", "qty"), ("金額", "AM", "AP", "amount")]


def quote_head(s: Sheet3, no: str, date: dt.date, customer: str, info: list, right: list) -> int:
    """Title, number, date, customer and the label : value rows of a grid quote; returns the next free row."""
    s.m("AE1:AI1", "見積番号：", **{"align": "right"})
    s.m("AJ1:AP1", no)
    s.m("A2:AP3", "御　見　積　書", **{"bold": True, "font_size": 18, "align": "center", "bottom": 6})
    s.m("AD4:AH4", "作 成 日 ：", **{"align": "right"})
    s.m("AI4:AP4", date, DATE, **{"align": "left"})
    s.m("A5:R6", customer, **{"bold": True, "font_size": 13, "bottom": 1})
    s.m("S5:V6", "御中", **{"font_size": 13, "bottom": 1})
    s.v("A7", "下記の通りお見積り申し上げます。何卒ご用命賜りますようお願い申し上げます。")
    r = 9
    for left, rt in zip_longest(info, right):
        if left:
            s.m(f"A{r}:E{r}", left[0])
            s.v(f"F{r}", "：")
            s.m(f"G{r}:X{r}", left[1])
        if rt:
            s.m(f"AA{r}:AC{r}", rt[0])
            s.m(f"AD{r}:AP{r}", rt[1])
        r += 1
    s.region(f"A1:AP{r - 1}", "header_block", "JSON", "nhãn : giá trị trong các khối gộp; dấu '：' ở ô riêng (cột F)")
    return r


def amount_strip(s: Sheet3, r: int, grand: str, total: int, label="御見積金額"):
    """Label / amount pairs side by side on one line (御見積金額 | 消費税 | 税込金額), each a 2-row merged block."""
    tax = int(rdown(Decimal(total) * Decimal("0.1")))
    s.m(f"A{r}:G{r + 1}", label, **{**BOX, "bold": True, "bg_color": "#FFF2CC", "align": "center"})
    s.m(f"H{r}:N{r + 1}", total, INT, formula=f"={grand}", meaning=f"{label}（税抜）= 下の合計欄", **BOX)
    s.m(f"O{r}:U{r + 1}", "消費税（10%）", **{**BOX, "align": "center"})
    s.m(f"V{r}:AB{r + 1}", tax, INT, formula=f"=ROUNDDOWN(H{r}*0.1,0)", meaning="消費税 = 御見積金額 × 10%（切捨て）", **BOX)
    s.m(f"AC{r}:AI{r + 1}", "税込金額", **{**BOX, "align": "center"})
    s.m(f"AJ{r}:AP{r + 1}", total + tax, YEN, formula=f"=H{r}+V{r}", meaning="税込金額 = 御見積金額 + 消費税",
        **{**BOX, "bold": True})
    s.region(f"A{r}:AP{r + 1}", "summary_strip", "JSON",
             f"3 cặp nhãn | số trên cùng một dòng (không phải bảng); H{r} lấy lại ô 合計 bên dưới, không cộng thêm")


def side_by_side(s: Sheet3, top: int, lcols: list, rcols: list, groups: list, extra=1):
    """Two quote tables on the same rows: header at `top`, then per group a title row across both tables and records
    two rows tall. A record row tuple is (texts..., price, qty). `extra` empty records per group keep their merged
    cells and amount formulas (0, shown blank). Returns (next row, layout [(row, left record, right record)],
    records per side, totals per side)."""
    for h, a, z, _ in lcols + rcols:
        s.m(f"{a}{top}:{z}{top}", h, **HDR)
    r, layout = top + 1, []
    recs, tot = {"L": [], "R": []}, {"L": 0, "R": 0}
    for title, lrows, rrows in groups:
        s.m(f"A{r}:AP{r}", title, **{"bold": True, "bg_color": "#F2F2F2", "border": 1})
        r += 1
        for k in range(max(len(lrows), len(rrows)) + extra):
            got = {}
            for side, cols, rows in (("L", lcols, lrows), ("R", rcols, rrows)):
                row = rows[k] if k < len(rows) else None
                got[side] = row
                texts = [c for c in cols if c[3] == "text"]
                price = qty = None
                if row:
                    price, qty = row[len(texts)], row[len(texts) + 1]
                pc = next(a for _, a, _, kd in cols if kd == "price")
                qc = next(a for _, a, _, kd in cols if kd == "qty")
                rec = {"group": title, "rows": f"{r}:{r + 1}"}
                for h, a, z, kd in cols:
                    rng = f"{a}{r}:{z}{r + 1}"
                    if kd == "text":
                        val = row[texts.index((h, a, z, kd))] if row else None
                        s.m(rng, val, **{**BOX, **WRAP})
                    elif kd == "price":
                        val = price
                        s.m(rng, val, INT, **BOX)
                    elif kd == "qty":
                        val = qty
                        s.m(rng, val, **{**BOX, "align": "center"})
                    else:
                        val = price * qty if row else 0
                        s.m(rng, val, INTZ, formula=f"={pc}{r}*{qc}{r}", **BOX)
                    rec[h] = val
                if row:
                    recs[side].append(rec)
                    tot[side] += rec[cols[-1][0]]
            layout.append((r, got["L"], got["R"]))
            r += 2
    return r, layout, recs, tot


def c5(out, img):
    f = "C5_オフィス移転_御見積書.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Semi-structured", level=4, title="オフィス移転 御見積書（方眼紙）",
              description="Báo giá chuyển văn phòng làm trên 方眼紙 (42 cột rộng 2.3 trong vùng in): mọi giá trị nằm trong "
                          "khối gộp; bảng 什器・備品 (A:W) và bảng 作業・運搬 (Y:AP) dùng chung dòng, mỗi bản ghi cao 2 dòng; "
                          "dòng tên nhóm (A：本社 5F …) gộp A:AP cắt ngang cả 2 bảng; số bản ghi 2 bên khác nhau nên có dòng "
                          "chỉ một bên có dữ liệu; dòng trống vẫn có công thức 金額 (=0, hiện trống); tiểu kế 2 bên, ô 合計, "
                          "dải 御見積金額 | 消費税 | 税込金額 ở trên lấy lại ô 合計.",
              route="JSON",
              features=["方眼紙 (cột rộng 2.3)", "≈200 vùng gộp", "2 bảng cạnh nhau dùng chung dòng", "bản ghi cao 2 dòng",
                        "dòng tên nhóm cắt ngang 2 bảng", "dòng trống có công thức (0 hiện trống)",
                        "nhãn : giá trị trong khối gộp", "dải tổng ngang (key-value)", "tham chiếu ngược lên ô tóm tắt",
                        "vùng in"],
              tool_notes=TN.get(f, []))
    s = b.sheet("御見積書")
    s.widths({"A:AP": GRID})
    quote_head(s, "OF-2026-0142", dt.date(2026, 2, 9), "株式会社サンプル物産",
               [("件名", "本社移転に伴う什器入替・移設作業"), ("作業場所", "貴社本社（5F・3F）および倉庫"),
                ("作業予定日", "2026年3月14日〜15日（土日）"), ("有効期限", "お見積後1ヶ月")],
               [None, ("所属", "法人営業部"), ("担当", "佐藤")])
    s.v("A14", "◎御見積金額", **BOLD)
    s.v("A18", "◎什器・備品　内訳", **BOLD)
    s.v("Y18", "◎作業・運搬　内訳", **BOLD)
    groups = [("A：本社 5F 執務室",
               [("デスク W1200×D700（白）", 28000, 12), ("オフィスチェア（肘付）", 19800, 12), ("書庫 3段（鍵付）", 36500, 4)],
               [("旧什器 搬出・梱包", 3500, 28), ("新什器 組立・設置", 2800, 28), ("配線整理（OAフロア）", 45000, 1)]),
              ("B：本社 3F 会議室",
               [("会議テーブル W2400", 98000, 2), ("スタッキングチェア", 8900, 16)],
               [("会議室 レイアウト変更", 30000, 1), ("プロジェクター移設", 15000, 1), ("養生（廊下・EV）", 25000, 1)]),
              ("C：倉庫（江東区）",
               [("スチールラック 5段", 22000, 6)],
               [("書類箱 運搬（2tトラック）", 38000, 2), ("不用品 廃棄処分", 52000, 1)]),
              ("D：本社 5F 応接室",
               [("応接ソファ 3人掛", 128000, 1), ("応接テーブル", 54000, 1), ("サイドボード", 72000, 1)],
               [("応接家具 搬入・設置", 18000, 3), ("絵画・装飾品 移設", 12000, 4)])]
    sub, layout, recs, tot = side_by_side(s, 19, L4, R4, groups, extra=2)
    first, last = 20, sub - 1
    s.m(f"A{sub}:R{sub + 1}", "什器・備品　小計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"S{sub}:W{sub + 1}", tot["L"], INT, formula=f"=SUM(S{first}:W{last})", meaning="什器・備品 小計 = 金額の合計", **BOX)
    s.m(f"Y{sub}:AL{sub + 1}", "作業・運搬　小計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AM{sub}:AP{sub + 1}", tot["R"], INT, formula=f"=SUM(AM{first}:AP{last})", meaning="作業・運搬 小計 = 金額の合計",
        **BOX)
    g = sub + 3
    s.m(f"A{g}:AC{g + 1}", "什器・備品＋作業・運搬", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AD{g}:AI{g + 1}", "合計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AJ{g}:AP{g + 1}", tot["L"] + tot["R"], INT, formula=f"=S{sub}+AM{sub}",
        meaning="合計 = 什器・備品 小計 + 作業・運搬 小計", **{**BOX, "bold": True})
    s.v(f"AN{g + 2}", "（税抜）")
    amount_strip(s, 15, f"AJ{g}", tot["L"] + tot["R"])
    rm = g + 4
    s.v(f"A{rm}", "備考：")
    notes = ["・作業は土日の2日間で実施します。エレベーターの使用許可は貴社にてご手配ください。",
             "・旧什器の買取をご希望の場合は別途査定いたします。", "・駐車場代は実費にてご請求いたします。"]
    for k, t in enumerate(notes):
        s.v(f"C{rm + k}", t)
    s.region(f"A{rm}:AP{rm + len(notes) - 1}", "notes", "RAG", "chữ tràn từ cột C, không gộp")
    s.region(f"A{sub}:AP{g + 2}", "totals", "JSON", f"S{sub} / AM{sub} tiểu kế 2 bảng; AJ{g} = tổng; dải ở dòng 15 lấy lại AJ{g}")
    s.table("T1", f"A19:W{sub + 1}", 1, [c[0] for c in L4], "什器・備品 内訳", "JSON", len(recs["L"]),
            "cùng dòng với T2 (cột X trống rộng 2.3 là ranh giới); bản ghi cao 2 dòng; dòng tên nhóm gộp A:AP dùng chung "
            "với T2; dòng trống có công thức 金額 = 0 (hiện trống) không phải bản ghi; dòng tiểu kế ở cuối")
    b.tables[-1]["records"] = recs["L"]
    s.table("T2", f"Y19:AP{sub + 1}", 1, [c[0] for c in R4], "作業・運搬 内訳", "JSON", len(recs["R"]),
            "cùng dòng với T1; tên nhóm nằm ở cột A (trong vùng gộp A:AP), không nằm trong cột của T2")
    b.tables[-1]["records"] = recs["R"]
    s.print_area(f"A1:AP{rm + len(notes)}")
    return b.close()


def c6(out, img):
    f = "C6_厨房機器リース_御見積書.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Semi-structured", level=4, title="厨房機器 リース・設置 御見積書（方眼紙）",
              description="Báo giá thiết bị bếp trên 方眼紙: bảng phí tháng có nhãn gộp dọc A:G bao cả header, các dòng và "
                          "dòng tổng; dải 御見積金額 | 消費税 | 税込金額 cho phí ban đầu; bảng 機器 (A:W, 5 cột) và 工事 (Y:AP) "
                          "dùng chung dòng, bản ghi cao 2 dòng, dòng tên nhóm cắt ngang; NGOÀI vùng in (AR:BN) có thêm 2 bảng "
                          "giá vốn nội bộ cùng dòng, lấy 数量 từ bảng trong vùng in, và ô 粗利. PDF không có phần này.",
              route="JSON (báo giá) + ignore (giá vốn ngoài vùng in)",
              features=["方眼紙 (cột rộng 2.3)", "≈290 vùng gộp", "4 bảng dùng chung dòng (2 trong, 2 ngoài vùng in)",
                        "nhãn gộp dọc bao cả bảng", "bản ghi cao 2 dòng", "dòng tên nhóm cắt ngang", "vùng ngoài vùng in",
                        "dòng trống có công thức (0 hiện trống)", "dải tổng ngang (key-value)", "2 kỳ tính tiền (月額 / 初期)",
                        "tham chiếu chéo giữa bảng cùng dòng"],
              tool_notes=TN.get(f, []))
    s = b.sheet("御見積書")
    s.widths({"A:BN": GRID})
    quote_head(s, "KR-2026-0388", dt.date(2026, 1, 26), "株式会社サンプルダイニング",
               [("件名", "厨房機器入替および月額リースの件"), ("納品場所", "貴社 新店舗（1F厨房・2F宴会場）"),
                ("支払条件", "初期費用：納品月末締め翌月末払い／月額：口座振替"), ("有効期限", "お見積後30日")],
               [None, ("所属", "フードサービス営業課"), ("担当", "高橋")])
    s.v("A15", "◎月額リース料　内訳・合計", **BOLD)
    s.m("A16:G21", "月額\nリース料", **{**BOX, **WRAP, "bold": True, "align": "center", "valign": "vcenter"})
    for h, a, z in (("リース品目", "H", "AA"), ("月額単価", "AB", "AF"), ("数量", "AG", "AH"), ("小計", "AI", "AP")):
        s.m(f"{a}16:{z}16", h, **HDR)
    monthly = [("業務用食器洗浄機（ドアタイプ）", 18500, 1), ("全自動製氷機 95kg", 6800, 2), ("保守サポート（月額）", 4500, 1), None]
    mtot, mrecs = 0, []
    for k, it in enumerate(monthly):
        r = 17 + k
        s.m(f"H{r}:AA{r}", it[0] if it else None, **BOX)
        s.m(f"AB{r}:AF{r}", it[1] if it else None, INT, **BOX)
        s.m(f"AG{r}:AH{r}", it[2] if it else None, **{**BOX, "align": "center"})
        val = it[1] * it[2] if it else 0
        s.m(f"AI{r}:AP{r}", val, INTZ, formula=f"=AB{r}*AG{r}", **BOX)
        if it:
            mrecs.append({"rows": f"{r}", "リース品目": it[0], "月額単価": it[1], "数量": it[2], "小計": val})
        mtot += val
    s.m("H21:AH21", "月額合計", **{**BOX, "bold": True, "align": "center"})
    s.m("AI21:AP21", mtot, INT, formula="=SUM(AI17:AP20)", meaning="月額合計 = 月額リース料の小計の合計", **{**BOX, "bold": True})
    s.v("AN22", "（税抜）")
    s.v("A24", "◎初期費用　合計", **BOLD)
    s.v("A28", "◎機器代金　内訳", **BOLD)
    s.v("Y28", "◎工事・設定代金　内訳", **BOLD)
    groups = [("A：1F 厨房",
               [("サンプル工業", "スチームコンベクションオーブン 6段", 980000, 1), ("サンプル冷機", "業務用冷凍冷蔵庫 4ドア", 420000, 1),
                ("サンプル工業", "ガステーブル 3口", 168000, 2)],
               [("ガス配管工事", 85000, 1), ("給排水工事", 120000, 1), ("搬入・据付", 12000, 4), ("試運転・取扱説明", 25000, 1)]),
              ("B：2F 宴会場パントリー",
               [("サンプル冷機", "コールドテーブル W1500", 198000, 1), ("サンプル工業", "業務用電気ケトル", 32000, 3)],
               [("電源増設工事（200V）", 68000, 1), ("搬入・据付", 12000, 4)]),
              ("C：1F 洗い場",
               [("サンプル工業", "シンク 2槽 W1200", 88000, 2), ("サンプル工業", "作業台 W1800", 46000, 2)],
               [("給排水接続", 18000, 2), ("グリストラップ清掃・点検", 35000, 1), ("既存シンク撤去", 15000, 2)])]
    cost = {"スチームコンベクションオーブン 6段": 690000, "業務用冷凍冷蔵庫 4ドア": 298000, "ガステーブル 3口": 112000,
            "コールドテーブル W1500": 139000, "業務用電気ケトル": 21500, "シンク 2槽 W1200": 61000, "作業台 W1800": 30500}
    wcost = {"ガス配管工事": 52000, "給排水工事": 78000, "搬入・据付": 6000, "試運転・取扱説明": 10000, "電源増設工事（200V）": 41000,
             "給排水接続": 9000, "グリストラップ清掃・点検": 20000, "既存シンク撤去": 7000}
    for h, a, z in (("機器原価", "AR", "AU"), ("数量", "AV", "AX"), ("原価小計", "AY", "BB"),
                    ("工事原価", "BD", "BG"), ("数量", "BH", "BJ"), ("工事小計", "BK", "BN")):
        s.m(f"{a}29:{z}29", h, **HDR)
    sub, layout, recs, tot = side_by_side(s, 29, L5, R4, groups, extra=2)
    ctot = {"L": 0, "R": 0}
    crecs = {"L": [], "R": []}
    for r, lrow, rrow in layout:
        for side, row, cmap, (ca, cz), (qa, qz), (sa, sz), src in (
                ("L", lrow, cost, ("AR", "AU"), ("AV", "AX"), ("AY", "BB"), "R"),
                ("R", rrow, wcost, ("BD", "BG"), ("BH", "BJ"), ("BK", "BN"), "AK")):
            c = cmap[row[-3]] if row else None
            q = row[-1] if row else 0
            s.m(f"{ca}{r}:{cz}{r + 1}", c, INT, **BOX)
            s.m(f"{qa}{r}:{qz}{r + 1}", q, INTZ, formula=f"={src}{r}", **BOX)
            s.m(f"{sa}{r}:{sz}{r + 1}", (c or 0) * q, INTZ, formula=f"={ca}{r}*{qa}{r}", **BOX)
            if row:
                crecs[side].append({"rows": f"{r}:{r + 1}", "item": row[-3], ("機器原価" if side == "L" else "工事原価"): c,
                                    "数量": q, ("原価小計" if side == "L" else "工事小計"): c * q})
                ctot[side] += c * q
    first, last = 30, sub - 1
    s.m(f"A{sub}:S{sub + 1}", "機器代金　小計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"T{sub}:W{sub + 1}", tot["L"], INT, formula=f"=SUM(T{first}:W{last})", meaning="機器代金 小計 = 金額の合計", **BOX)
    s.m(f"Y{sub}:AL{sub + 1}", "工事・設定代金　小計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AM{sub}:AP{sub + 1}", tot["R"], INT, formula=f"=SUM(AM{first}:AP{last})", meaning="工事・設定代金 小計 = 金額の合計",
        **BOX)
    s.m(f"AR{sub}:AX{sub + 1}", "原価計", **{**BOX, "align": "center"})
    s.m(f"AY{sub}:BB{sub + 1}", ctot["L"], INT, formula=f"=SUM(AY{first}:BB{last})", meaning="機器原価の合計（社内）", **BOX)
    s.m(f"BD{sub}:BJ{sub + 1}", "工事原価計", **{**BOX, "align": "center"})
    s.m(f"BK{sub}:BN{sub + 1}", ctot["R"], INT, formula=f"=SUM(BK{first}:BN{last})", meaning="工事原価の合計（社内）", **BOX)
    g = sub + 3
    total = tot["L"] + tot["R"]
    s.m(f"A{g}:AC{g + 1}", "機器代金＋工事・設定代金", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AD{g}:AI{g + 1}", "合計", **{**BOX, "bold": True, "align": "center"})
    s.m(f"AJ{g}:AP{g + 1}", total, INT, formula=f"=T{sub}+AM{sub}", meaning="初期費用 合計 = 機器代金 小計 + 工事・設定代金 小計",
        **{**BOX, "bold": True})
    s.m(f"AR{g}:AX{g + 1}", "原価合計", **{**BOX, "align": "center"})
    s.m(f"AY{g}:BB{g + 1}", ctot["L"] + ctot["R"], INT, formula=f"=AY{sub}+BK{sub}", meaning="原価合計（社内）", **BOX)
    s.m(f"BD{g}:BJ{g + 1}", "粗利", **{**BOX, "align": "center"})
    s.m(f"BK{g}:BN{g + 1}", total - ctot["L"] - ctot["R"], INT, formula=f"=AJ{g}-AY{g}", meaning="粗利 = 合計 − 原価合計（社内）",
        **BOX)
    s.v(f"AN{g + 2}", "（税抜）")
    amount_strip(s, 25, f"AJ{g}", total)
    rm = g + 4
    s.v(f"A{rm}", "備考：")
    notes = ["・リース期間は60ヶ月です。中途解約の場合は残リース料をご請求いたします。",
             "・既存機器の撤去・処分は含まれておりません。", "・ガス・電気の供給能力はご契約前に現地調査で確認いたします。"]
    for k, t in enumerate(notes):
        s.v(f"C{rm + k}", t)
    s.region(f"A{rm}:AP{rm + len(notes) - 1}", "notes", "RAG", "chữ tràn từ cột C, không gộp")
    s.region(f"AR29:BN{g + 1}", "out_of_print_area", "ignore",
             "giá vốn và 粗利 nội bộ, ngoài vùng in A:AP: không in, PDF không có; không được đưa cho khách")
    s.table("T1", "H16:AP21", 1, ["リース品目", "月額単価", "数量", "小計"], "月額リース料", "JSON", len(mrecs),
            "nhãn gộp dọc A16:G21 bao cả header và dòng 月額合計; dòng 20 trống có công thức (0 hiện trống); kỳ tính tiền: tháng")
    b.tables[-1]["records"] = mrecs
    s.table("T2", f"A29:W{sub + 1}", 1, [c[0] for c in L5], "機器代金 内訳", "JSON", len(recs["L"]),
            "cùng dòng với T3, T4, T5; bản ghi cao 2 dòng; tên nhóm gộp A:AP; kỳ tính tiền: một lần (初期)")
    b.tables[-1]["records"] = recs["L"]
    s.table("T3", f"Y29:AP{sub + 1}", 1, [c[0] for c in R4], "工事・設定代金 内訳", "JSON", len(recs["R"]),
            "cùng dòng với T2; kỳ tính tiền: một lần (初期)")
    b.tables[-1]["records"] = recs["R"]
    s.table("T4", f"AR29:BB{sub + 1}", 1, ["機器原価", "数量", "原価小計"], "機器原価（社内・印刷範囲外）", "ignore",
            len(crecs["L"]), "ngoài vùng in; 数量 = công thức lấy cột R của T2 cùng dòng; không có cột tên hàng (tên chỉ ở T2)")
    b.tables[-1]["records"] = crecs["L"]
    s.table("T5", f"BD29:BN{sub + 1}", 1, ["工事原価", "数量", "工事小計"], "工事原価（社内・印刷範囲外）", "ignore",
            len(crecs["R"]), "ngoài vùng in; 数量 = công thức lấy cột AK của T3 cùng dòng")
    b.tables[-1]["records"] = crecs["R"]
    s.print_area(f"A1:AP{rm + len(notes)}")
    return b.close()


def c7(out, img):
    f = "C7_展示会ブース施工_御見積書.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Semi-structured", level=4, title="展示会ブース施工 御見積書（方眼紙）",
              description="Báo giá thi công gian hàng triển lãm trên 方眼紙: bảng 費用総括 ở trên lấy tiểu kế của 4 bảng bên "
                          "dưới; 4 bảng xếp chồng, MỖI BẢNG CHIA CỘT KHÁC NHAU (ranh giới cột không thẳng hàng giữa các bảng); "
                          "bảng 2 có header 2 tầng (本体 / 設置 gộp ngang trên 単価・数量・金額); bảng 3 có cột 工程 gộp dọc "
                          "không đều (3 / 1 / 2 dòng); thanh tiêu đề và ghi chú gộp A:AP chen giữa các bảng; 出精値引 âm.",
              route="JSON",
              features=["方眼紙 (cột rộng 2.3)", "≈200 vùng gộp", "5 bảng trong 1 sheet", "lưới cột khác nhau giữa các bảng",
                        "header 2 tầng gộp ngang", "ô gộp dọc không đều", "ghi chú gộp chen giữa bảng",
                        "bảng tổng hợp tham chiếu xuống tiểu kế", "số âm (値引)", "vùng in"],
              tool_notes=TN.get(f, []))
    s = b.sheet("御見積書")
    s.widths({"A:AP": GRID})
    r0 = quote_head(s, "EX-2026-0057", dt.date(2026, 3, 2), "サンプル化学株式会社",
                    [("件名", "2026 国際化学技術展 出展ブース施工"), ("会場", "サンプル国際展示場 東3ホール 小間番号 C-12"),
                     ("会期", "2026年5月20日〜22日（搬入 5/19、撤去 5/22 夜）"), ("有効期限", "お見積後1ヶ月")],
                    [None, ("所属", "イベント事業部"), ("担当", "伊藤")]) + 1
    s.v(f"A{r0}", "◎費用総括", **BOLD)
    hs = r0 + 1  # summary header; 10 rows below
    t1 = hs + 13
    cells = {}

    def bar(r, text):
        s.m(f"A{r}:AP{r}", text, **{"bold": True, "bg_color": "#DDEBF7", "border": 1})

    # 1. 造作・装飾
    bar(t1, "1. 造作・装飾")
    c1 = [("品目", "A", "P"), ("数量", "Q", "S"), ("単位", "T", "U"), ("単価", "V", "Z"), ("金額", "AA", "AF"), ("備考", "AG", "AP")]
    for h, a, z in c1:
        s.m(f"{a}{t1 + 1}:{z}{t1 + 1}", h, **HDR)
    rows1 = [("システムパネル（W1000×H2700）", 18, "枚", 9500, ""), ("受付カウンター（ロゴ入り）", 1, "台", 85000, "ロゴ：支給データ"),
             ("床 パンチカーペット", 36, "㎡", 1800, "色：グレー"), ("壁面グラフィック出力", 12, "㎡", 6500, ""),
             ("展示台（白・W900）", 4, "台", 14000, "")]
    r, s1, rec1 = t1 + 2, 0, []
    for nm, q, u, p, note in rows1:
        s.m(f"A{r}:P{r}", nm, **BOX), s.m(f"Q{r}:S{r}", q, **{**BOX, "align": "center"}), s.m(f"T{r}:U{r}", u, **BOX)
        s.m(f"V{r}:Z{r}", p, INT, **BOX), s.m(f"AA{r}:AF{r}", q * p, INT, formula=f"=Q{r}*V{r}", **BOX)
        s.m(f"AG{r}:AP{r}", note or None, **BOX)
        rec1.append({"rows": f"{r}", "品目": nm, "数量": q, "単位": u, "単価": p, "金額": q * p, "備考": note})
        s1 += q * p
        r += 1
    s.m(f"A{r}:Z{r}", "小計", **{**BOX, "bold": True, "align": "right"})
    s.m(f"AA{r}:AF{r}", s1, INT, formula=f"=SUM(AA{t1 + 2}:AF{r - 1})", meaning="造作・装飾 小計", **BOX)
    s.m(f"AG{r}:AP{r}", None, **BOX)
    cells["1. 造作・装飾"] = (f"AA{r}", s1)
    s.table("T1", f"A{t1 + 1}:AP{r}", 1, [h for h, _, _ in c1], "1. 造作・装飾", "JSON", len(rec1),
            f"thanh tiêu đề A{t1}:AP{t1} ở trên; lưới cột riêng (品目 A:P, 金額 AA:AF)")
    b.tables[-1]["records"] = rec1
    s.m(f"A{r + 1}:AP{r + 2}", "※ 造作物は会期終了後に撤去・廃棄します。再利用をご希望の場合は保管費（月額）が別途かかります。",
        **{**WRAP, "border": 1, "font_size": 9})
    s.region(f"A{r + 1}:AP{r + 2}", "note_between_tables", "RAG", "ghi chú gộp nằm giữa bảng 1 và bảng 2")
    # 2. 電気・照明 (two header rows)
    t2 = r + 4
    bar(t2, "2. 電気・照明")
    h1, h2 = t2 + 1, t2 + 2
    s.m(f"A{h1}:L{h2}", "品目", **HDR)
    s.m(f"M{h1}:Z{h1}", "本体", **HDR)
    s.m(f"AA{h1}:AJ{h1}", "設置", **HDR)
    s.m(f"AK{h1}:AP{h2}", "合計", **HDR)
    for h, a, z in (("単価", "M", "Q"), ("数量", "R", "U"), ("金額", "V", "Z"), ("単価", "AA", "AE"), ("金額", "AF", "AJ")):
        s.m(f"{a}{h2}:{z}{h2}", h, **HDR)
    rows2 = [("LEDスポットライト 20W", 4800, 12, 1500), ("アームライト", 3200, 6, 1500), ("コンセント増設（1kW）", 12000, 3, 4000),
             ("幹線工事（3kW）", 38000, 1, 15000)]
    r, s2, rec2 = h2 + 1, 0, []
    for nm, p, q, ip in rows2:
        s.m(f"A{r}:L{r}", nm, **BOX), s.m(f"M{r}:Q{r}", p, INT, **BOX), s.m(f"R{r}:U{r}", q, **{**BOX, "align": "center"})
        s.m(f"V{r}:Z{r}", p * q, INT, formula=f"=M{r}*R{r}", **BOX)
        s.m(f"AA{r}:AE{r}", ip, INT, **BOX), s.m(f"AF{r}:AJ{r}", ip * q, INT, formula=f"=AA{r}*R{r}", **BOX)
        s.m(f"AK{r}:AP{r}", p * q + ip * q, INT, formula=f"=V{r}+AF{r}", **BOX)
        rec2.append({"rows": f"{r}", "品目": nm, "本体/単価": p, "本体/数量": q, "本体/金額": p * q, "設置/単価": ip,
                     "設置/金額": ip * q, "合計": p * q + ip * q})
        s2 += p * q + ip * q
        r += 1
    s.m(f"A{r}:AJ{r}", "小計", **{**BOX, "bold": True, "align": "right"})
    s.m(f"AK{r}:AP{r}", s2, INT, formula=f"=SUM(AK{h2 + 1}:AP{r - 1})", meaning="電気・照明 小計", **BOX)
    cells["2. 電気・照明"] = (f"AK{r}", s2)
    s.table("T2", f"A{h1}:AP{r}", 2, ["品目", "本体/単価", "本体/数量", "本体/金額", "設置/単価", "設置/金額", "合計"],
            "2. 電気・照明", "JSON", len(rec2),
            "header 2 tầng: 本体 M:Z và 設置 AA:AJ gộp ngang, 品目 và 合計 gộp dọc 2 dòng; 設置/金額 = 設置単価 × 本体数量")
    b.tables[-1]["records"] = rec2
    # 3. 人件費 (工程 merged down, uneven)
    t3 = r + 2
    bar(t3, "3. 人件費")
    c3_ = [("工程", "A", "F"), ("職種", "G", "P"), ("人数", "Q", "S"), ("日数", "T", "V"), ("単価", "W", "AA"), ("金額", "AB", "AG"),
           ("備考", "AH", "AP")]
    for h, a, z in c3_:
        s.m(f"{a}{t3 + 1}:{z}{t3 + 1}", h, **HDR)
    steps = [("施工", [("大工", 3, 2, 32000, ""), ("電気工", 1, 1, 35000, ""), ("グラフィック施工", 2, 1, 28000, "")]),
             ("会期中", [("現場管理", 1, 3, 30000, "常駐")]),
             ("撤去", [("大工", 3, 1, 32000, "夜間作業"), ("産廃処理", 1, 1, 45000, "2t車")])]
    r, s3, rec3 = t3 + 2, 0, []
    for step, rows in steps:
        s.m(f"A{r}:F{r + len(rows) - 1}", step, **{**BOX, "align": "center"})
        for job, n, d, p, note in rows:
            s.m(f"G{r}:P{r}", job, **BOX), s.m(f"Q{r}:S{r}", n, **{**BOX, "align": "center"})
            s.m(f"T{r}:V{r}", d, **{**BOX, "align": "center"}), s.m(f"W{r}:AA{r}", p, INT, **BOX)
            s.m(f"AB{r}:AG{r}", n * d * p, INT, formula=f"=Q{r}*T{r}*W{r}", **BOX)
            s.m(f"AH{r}:AP{r}", note or None, **BOX)
            rec3.append({"rows": f"{r}", "工程": step, "職種": job, "人数": n, "日数": d, "単価": p, "金額": n * d * p, "備考": note})
            s3 += n * d * p
            r += 1
    s.m(f"A{r}:AA{r}", "小計", **{**BOX, "bold": True, "align": "right"})
    s.m(f"AB{r}:AG{r}", s3, INT, formula=f"=SUM(AB{t3 + 2}:AG{r - 1})", meaning="人件費 小計", **BOX)
    s.m(f"AH{r}:AP{r}", None, **BOX)
    cells["3. 人件費"] = (f"AB{r}", s3)
    s.table("T3", f"A{t3 + 1}:AP{r}", 1, [h for h, _, _ in c3_], "3. 人件費", "JSON", len(rec3),
            "工程 gộp dọc 3 / 1 / 2 dòng (1 dòng: chỉ gộp ngang A:F) → fill-down theo vùng gộp; 金額 = 人数 × 日数 × 単価")
    b.tables[-1]["records"] = rec3
    # 4. 運搬・その他
    t4 = r + 2
    bar(t4, "4. 運搬・その他")
    c4_ = [("項目", "A", "V"), ("金額", "W", "AF"), ("備考", "AG", "AP")]
    for h, a, z in c4_:
        s.m(f"{a}{t4 + 1}:{z}{t4 + 1}", h, **HDR)
    rows4 = [("資材運搬（4t車 往復）", 68000, "搬入・搬出 各1回"), ("会場 電気使用料（主催者請求）", 24000, "実費精算"),
             ("デザイン・図面作成", 120000, "")]
    r, s4, rec4 = t4 + 2, 0, []
    for nm, p, note in rows4:
        s.m(f"A{r}:V{r}", nm, **BOX), s.m(f"W{r}:AF{r}", p, INT, **BOX), s.m(f"AG{r}:AP{r}", note or None, **BOX)
        rec4.append({"rows": f"{r}", "項目": nm, "金額": p, "備考": note})
        s4 += p
        r += 1
    s.m(f"A{r}:V{r}", "小計", **{**BOX, "bold": True, "align": "right"})
    s.m(f"W{r}:AF{r}", s4, INT, formula=f"=SUM(W{t4 + 2}:AF{r - 1})", meaning="運搬・その他 小計", **BOX)
    s.m(f"AG{r}:AP{r}", None, **BOX)
    cells["4. 運搬・その他"] = (f"W{r}", s4)
    s.table("T4", f"A{t4 + 1}:AP{r}", 1, [h for h, _, _ in c4_], "4. 運搬・その他", "JSON", len(rec4), "金額 gõ tay, không có công thức")
    b.tables[-1]["records"] = rec4
    end = r
    # summary at the top (refers down to the four subtotals)
    for h, a, z in (("区分", "A", "P"), ("金額", "Q", "Y"), ("備考", "Z", "AP")):
        s.m(f"{a}{hs}:{z}{hs}", h, **HDR)
    sub = sum(v for _, v in cells.values())
    exp_ = int(rdown(Decimal(sub) * Decimal("0.1")))
    disc = -50000
    net = sub + exp_ + disc
    tax = int(rdown(Decimal(net) * Decimal("0.1")))
    rr = hs + 1
    lines = [(k, f"={a}", v, None, f"費用総括 {k} = 表{k[0]}の小計") for k, (a, v) in cells.items()]
    lines += [("小計", f"=SUM(Q{rr}:Y{rr + 3})", sub, None, "費用総括 小計 = 1〜4 の合計"),
              ("諸経費（小計の10%）", f"=ROUNDDOWN(Q{rr + 4}*0.1,0)", exp_, "現場管理・保険", "諸経費 = 小計 × 10%（切捨て）"),
              ("出精値引", None, disc, "", None),
              ("合計（税抜）", f"=Q{rr + 4}+Q{rr + 5}+Q{rr + 6}", net, None, "合計（税抜）= 小計 + 諸経費 + 出精値引"),
              ("消費税（10%）", f"=ROUNDDOWN(Q{rr + 7}*0.1,0)", tax, None, "消費税 = 合計（税抜）× 10%（切捨て）"),
              ("総額（税込）", f"=Q{rr + 7}+Q{rr + 8}", net + tax, None, "総額 = 合計（税抜）+ 消費税")]
    srecs = []
    for k, (lab, fml, val, note, meaning) in enumerate(lines):
        r = rr + k
        bold = lab in ("小計", "合計（税抜）", "総額（税込）")
        s.m(f"A{r}:P{r}", lab, **{**BOX, **({"bold": True} if bold else {})})
        nf = YEN if lab == "総額（税込）" else INT
        if fml:
            s.m(f"Q{r}:Y{r}", val, nf, formula=fml, meaning=meaning, **BOX)
        else:
            s.m(f"Q{r}:Y{r}", val, nf, **BOX)
        s.m(f"Z{r}:AP{r}", note or None, **BOX)
        srecs.append({"rows": f"{r}", "区分": lab, "金額": val, "備考": note or ""})
    s.table("T0", f"A{hs}:AP{rr + len(lines) - 1}", 1, ["区分", "金額", "備考"], "費用総括", "JSON", len(lines),
            "4 dòng đầu = ô 小計 của T1–T4 bên dưới (tham chiếu xuống); 出精値引 gõ tay, âm")
    b.tables[-1]["records"] = srecs
    rm = end + 2
    s.v(f"A{rm}", "備考：")
    notes = ["・小間位置・形状の変更により金額が変わる場合があります。", "・主催者規定の申請書類は弊社にて代行いたします。"]
    for k, t in enumerate(notes):
        s.v(f"C{rm + k}", t)
    s.region(f"A{rm}:AP{rm + len(notes) - 1}", "notes", "RAG", "chữ tràn từ cột C, không gộp")
    s.print_area(f"A1:AP{rm + len(notes)}")
    return b.close()


def b5(out, img):
    f = "B5_ビル清掃_年間作業計画表.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Structured", level=3, title="ビル清掃 年間作業計画表",
              description="Kế hoạch vệ sinh toà nhà cả năm: header 2 tầng (上期 / 下期 gộp ngang trên 6 tháng; 大分類, 中分類, "
                          "作業内容, 頻度, 年間回数 gộp dọc 2 dòng); 大分類 gộp dọc lồng ngoài 中分類 gộp dọc, số dòng không "
                          "đều, có nhóm chỉ 1 dòng (không gộp); ○ / ◎ là dữ liệu, chú giải ở dòng 2; bảng thứ 2 (giờ công theo "
                          "tháng) xếp ngay dưới, dùng chung cột tháng nhưng header 1 tầng.",
              route="DB",
              features=["header 2 tầng", "ô gộp dọc lồng nhau (大分類 ⊃ 中分類)", "số dòng gộp không đều", "ký hiệu ○ / ◎ có chú giải",
                        "2 bảng xếp chồng dùng chung cột", "COUNTA / SUM"],
              tool_notes=TN.get(f, []))
    s = b.sheet("年間計画")
    s.widths({"A:B": 9, "C": 22, "D": 8, "E:P": 4.5, "Q": 8})
    s.m("A1:Q1", "2026年度　ビル清掃 年間作業計画表（サンプルビル）", **{"bold": True, "font_size": 14, "align": "center"})
    s.m("A2:Q2", "凡例：○＝実施　◎＝実施（管理会社立会い）", **{"font_size": 9})
    s.region("A2:Q2", "legend", "RAG", "nghĩa của ○ / ◎")
    for h, rng in (("大分類", "A4:A5"), ("中分類", "B4:B5"), ("作業内容", "C4:C5"), ("頻度", "D4:D5"), ("年間回数", "Q4:Q5")):
        s.m(rng, h, **{**HDR, **WRAP, "valign": "vcenter"})
    s.m("E4:J4", "上期", **HDR)
    s.m("K4:P4", "下期", **HDR)
    months = [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3]
    mcol = {m: xl_col_to_name(4 + k) for k, m in enumerate(months)}
    for m in months:
        s.v(f"{mcol[m]}5", f"{m}月", **HDR)
    plan = [("定期清掃", [("床", [("床面洗浄・ワックス", "隔月", {4: "○", 6: "○", 8: "○", 10: "○", 12: "○", 2: "○"}),
                                   ("カーペット洗浄", "年2回", {5: "○", 11: "○"})]),
                          ("窓", [("外窓ガラス清掃", "年4回", {4: "○", 7: "○", 10: "◎", 1: "○"}),
                                  ("ブラインド清掃", "年1回", {12: "○"})])]),
            ("設備清掃", [("空調", [("空調フィルター清掃", "四半期", {6: "○", 9: "○", 12: "○", 3: "○"}),
                                    ("ドレンパン清掃", "年2回", {6: "○", 12: "○"}),
                                    ("吹出口清掃", "年1回", {9: "○"})]),
                          ("給排水", [("貯水槽清掃", "年1回", {8: "◎"}), ("排水管高圧洗浄", "年1回", {2: "◎"})])]),
            ("衛生管理", [("害虫", [("害虫防除", "毎月", {m: "○" for m in months})])])]
    r, recs = 6, []
    for big, mids in plan:
        n_big = sum(len(t) for _, t in mids)
        if n_big > 1:
            s.m(f"A{r}:A{r + n_big - 1}", big, **{**BOX, "align": "center"})
        else:
            s.v(f"A{r}", big, **{**BOX, "align": "center"})
        for mid, tasks in mids:
            if len(tasks) > 1:
                s.m(f"B{r}:B{r + len(tasks) - 1}", mid, **{**BOX, "align": "center"})
            else:
                s.v(f"B{r}", mid, **{**BOX, "align": "center"})
            for task, freq, marks in tasks:
                s.v(f"C{r}", task, **BOX)
                s.v(f"D{r}", freq, **{**BOX, "align": "center"})
                for m in months:
                    if m in marks:
                        s.v(f"{mcol[m]}{r}", marks[m], **{**BOX, "align": "center"})
                    else:
                        s.v(f"{mcol[m]}{r}", None, **BOX)
                s.f(f"Q{r}", f"=COUNTA(E{r}:P{r})", len(marks), **{**BOX, "align": "center"})
                recs.append({"row": r, "大分類": big, "中分類": mid, "作業内容": task, "頻度": freq,
                             "実施月": {f"{m}月": marks[m] for m in months if m in marks}, "年間回数": len(marks)})
                r += 1
    last1 = r - 1
    s.table("T1", f"A4:Q{last1}", 2, ["大分類", "中分類", "作業内容", "頻度"] + [f"{'上期' if k < 6 else '下期'}/{m}月"
                                                                         for k, m in enumerate(months)] + ["年間回数"],
            "年間作業計画", "DB", len(recs),
            "大分類 gộp dọc 4 / 6 / 1 dòng, 中分類 gộp dọc bên trong (1 dòng thì không gộp) → fill-down 2 cấp; header 2 tầng "
            "上期/下期 × tháng; ô trống = không làm; ◎ khác ○ (chú giải A2)")
    b.tables[-1]["records"] = recs
    t2 = last1 + 3
    s.m(f"A{t2 - 1}:Q{t2 - 1}", "月別 作業時間（h）", **{"bold": True})
    s.m(f"A{t2}:C{t2}", "大分類", **HDR)
    s.v(f"D{t2}", "単位", **HDR)
    for m in months:
        s.v(f"{mcol[m]}{t2}", f"{m}月", **HDR)
    s.v(f"Q{t2}", "合計", **HDR)
    hours = {"定期清掃": [16, 6, 12, 8, 12, 0, 20, 6, 18, 8, 12, 0], "設備清掃": [0, 0, 10, 0, 14, 12, 0, 0, 16, 0, 9, 6],
             "衛生管理": [2] * 12}
    r, recs2 = t2 + 1, []
    for big, hs in hours.items():
        s.m(f"A{r}:C{r}", big, **BOX)
        s.v(f"D{r}", "h", **{**BOX, "align": "center"})
        for m, h in zip(months, hs):
            s.v(f"{mcol[m]}{r}", h, **BOX)
        s.f(f"Q{r}", f"=SUM(E{r}:P{r})", sum(hs), **BOX)
        recs2.append({"row": r, "大分類": big, "合計": sum(hs)})
        r += 1
    s.m(f"A{r}:D{r}", "合計", **{**BOX, "bold": True, "align": "center"})
    for k, m in enumerate(months):
        c = mcol[m]
        s.f(f"{c}{r}", f"=SUM({c}{t2 + 1}:{c}{r - 1})", sum(v[k] for v in hours.values()), meaning=f"{m}月 作業時間の合計",
            **{**BOX, "bold": True})
    s.f(f"Q{r}", f"=SUM(Q{t2 + 1}:Q{r - 1})", sum(sum(v) for v in hours.values()), meaning="年間 作業時間の合計",
        **{**BOX, "bold": True})
    s.table("T2", f"A{t2}:Q{r}", 1, ["大分類", "単位"] + [f"{m}月" for m in months] + ["合計"], "月別 作業時間", "DB", len(recs2),
            f"xếp ngay dưới T1 (cách 1 dòng tiêu đề), dùng chung cột tháng E:P nhưng header 1 tầng; dòng {r} là tổng")
    b.tables[-1]["records"] = recs2
    s.print_area(f"A1:Q{r}")
    return b.close()


def d5(out, img):
    f = "D5_福祉用具レンタル_料金表と規約.xlsx"
    b = Book3(out, f, plan_days=["D3"], group="Mixed", level=4, title="福祉用具レンタル 料金表・ご利用規約（方眼紙）",
              description="Bảng giá cho thuê dụng cụ hỗ trợ + quy định, trên 方眼紙: bảng giá header 2 tầng (利用者負担額 gộp "
                          "ngang trên 1割 / 2割 / 3割), mỗi bản ghi cao 2 dòng, 品目 gộp dọc qua 1–3 bản ghi; điều khoản (第1条…) "
                          "là khối chữ gộp nhiều dòng; bảng điều kiện huỷ có 区分 gộp dọc; điều kiện thuê (要介護2以上) nằm "
                          "trong cột 備考 của bảng giá.",
              route="DB (料金表) + RAG (規約) + Rules (解約条件)",
              features=["方眼紙 (cột rộng 2.3)", "≈110 vùng gộp", "header 2 tầng", "品目 gộp dọc qua nhiều bản ghi",
                        "bản ghi cao 2 dòng", "khối văn bản gộp nhiều dòng", "bảng điều kiện có ô gộp dọc",
                        "quy tắc nằm trong cột 備考"],
              tool_notes=TN.get(f, []))
    s = b.sheet("料金表・規約")
    s.widths({"A:AP": GRID})
    s.m("A1:AP2", "福祉用具レンタル　料金表・ご利用規約", **{"bold": True, "font_size": 16, "align": "center"})
    s.m("A3:AP3", "サンプル福祉サービス株式会社　2026年4月改定", **{"align": "right"})
    s.region("A1:AP3", "header_block", "RAG")
    s.v("A5", "◎月額レンタル料金表（税込）", **BOLD)
    h1, h2 = 6, 7
    for h, a, z in (("品目", "A", "F"), ("型番", "G", "K"), ("仕様", "L", "R"), ("月額レンタル料", "S", "W"), ("備考", "AM", "AP")):
        s.m(f"{a}{h1}:{z}{h2}", h, **{**HDR, **WRAP})
    s.m(f"X{h1}:AL{h1}", "利用者負担額（月額）", **HDR)
    for h, a, z in (("1割", "X", "AB"), ("2割", "AC", "AG"), ("3割", "AH", "AL")):
        s.m(f"{a}{h2}:{z}{h2}", h, **HDR)
    items = [("車いす", [("WC-S01", "自走式・標準", 6000, "要介護2以上"), ("WC-L02", "自走式・軽量", 7000, "要介護2以上"),
                         ("WC-A03", "介助式", 5000, "要介護2以上")]),
             ("特殊寝台", [("BD-2M", "2モーター", 9000, "要介護2以上"), ("BD-3M", "3モーター", 11000, "要介護2以上")]),
             ("床ずれ防止用具", [("MT-AIR", "エアマット", 6500, "要介護2以上"), ("MT-URE", "ウレタンマット", 4000, "要介護2以上")]),
             ("歩行器", [("WK-01", "固定型", 2000, None)]),
             ("手すり", [("HR-01", "据置型", 2500, None), ("HR-02", "突っ張り型", 3000, "設置工事不要")])]
    r, recs = h2 + 1, []
    for item, specs in items:
        s.m(f"A{r}:F{r + 2 * len(specs) - 1}", item, **{**BOX, "align": "center"})
        for code, spec, price, note in specs:
            s.m(f"G{r}:K{r + 1}", code, **BOX), s.m(f"L{r}:R{r + 1}", spec, **BOX)
            s.m(f"S{r}:W{r + 1}", price, INT, **BOX)
            shares = {}
            for k, (lab, a, z) in enumerate((("1割", "X", "AB"), ("2割", "AC", "AG"), ("3割", "AH", "AL")), 1):
                v = price * k // 10
                s.m(f"{a}{r}:{z}{r + 1}", v, INT, formula=f"=S{r}*{k / 10}", **BOX)
                shares[f"利用者負担額（月額）/{lab}"] = v
            s.m(f"AM{r}:AP{r + 1}", note, **{**BOX, **WRAP, "font_size": 8})
            recs.append({"rows": f"{r}:{r + 1}", "品目": item, "型番": code, "仕様": spec, "月額レンタル料": price, **shares,
                         "備考": note or ""})
            r += 2
    last = r - 1
    s.table("T1", f"A{h1}:AP{last}", 2, ["品目", "型番", "仕様", "月額レンタル料", "利用者負担額（月額）/1割",
                                          "利用者負担額（月額）/2割", "利用者負担額（月額）/3割", "備考"],
            "月額レンタル料金表", "DB", len(recs),
            "品目 gộp dọc qua 3 / 2 / 2 / 1 / 2 bản ghi (mỗi bản ghi cao 2 dòng) → fill-down; header 2 tầng; "
            "備考 '要介護2以上' là điều kiện thuê (Rules), không phải chú thích")
    b.tables[-1]["records"] = recs
    r = last + 2
    s.v(f"A{r}", "◎ご利用規約", **BOLD)
    arts = [("第1条", "（契約期間）契約期間は1ヶ月単位とし、利用者から解約の申し出がない限り自動更新とします。"),
            ("第2条", "（料金）月額レンタル料は日割り計算を行いません。ただし月途中の解約は下表の解約条件によります。"),
            ("第3条", "（保守）通常使用による故障の修理・交換は無償とします。利用者の故意・過失による破損は実費をご負担いただきます。"),
            ("第4条", "（介護保険）介護保険の適用を受ける場合、利用者負担額は負担割合証に記載の割合によります。")]
    r += 1
    start = r
    for no, text in arts:
        s.m(f"A{r}:C{r + 2}", no, **{**BOX, "align": "center", "bold": True})
        s.m(f"D{r}:AP{r + 2}", text, **{**BOX, **WRAP})
        r += 3
    s.region(f"A{start}:AP{r - 1}", "articles", "RAG", "mỗi điều khoản: số điều A:C và nội dung D:AP gộp 3 dòng")
    r += 1
    s.v(f"A{r}", "◎解約条件", **BOLD)
    t2 = r + 1
    for h, a, z in (("区分", "A", "H"), ("条件", "I", "Z"), ("解約手数料", "AA", "AH"), ("備考", "AI", "AP")):
        s.m(f"{a}{t2}:{z}{t2}", h, **HDR)
    conds = [("月途中の解約", [("15日以前に解約", "半月分", None), ("16日以降に解約", "1ヶ月分", None)]),
             ("機種変更", [("同一品目内", "無料", "月1回まで"), ("品目をまたぐ変更", "新規契約扱い", None)]),
             ("長期入院", [("連続30日以上", "請求停止", "入院証明書が必要")])]
    r, recs2 = t2 + 1, []
    for cat, rows in conds:
        s.m(f"A{r}:H{r + 2 * len(rows) - 1}", cat, **{**BOX, "align": "center"})
        for cond, fee, note in rows:
            s.m(f"I{r}:Z{r + 1}", cond, **BOX), s.m(f"AA{r}:AH{r + 1}", fee, **{**BOX, "align": "center"})
            s.m(f"AI{r}:AP{r + 1}", note, **BOX)
            recs2.append({"rows": f"{r}:{r + 1}", "区分": cat, "条件": cond, "解約手数料": fee, "備考": note or ""})
            r += 2
    s.table("T2", f"A{t2}:AP{r - 1}", 1, ["区分", "条件", "解約手数料", "備考"], "解約条件", "Rules", len(recs2),
            "区分 gộp dọc qua 2 / 2 / 1 bản ghi (mỗi bản ghi cao 2 dòng); 解約手数料 là chữ (半月分, 無料…), không phải số")
    b.tables[-1]["records"] = recs2
    s.print_area(f"A1:AP{r - 1}")
    return b.close()


BUILDERS = [a3, a4, b3, b4, b5, c3, c4, c5, c6, c7, d3, d4, d5]


# ---- check ---------------------------------------------------------------------------------------------------------

def in_range(addr: str, rng: str) -> bool:
    r, c = xl_cell_to_rowcol(addr)
    (r1, c1), (r2, c2) = (xl_cell_to_rowcol(x) for x in rng.split(":"))
    return r1 <= r <= r2 and c1 <= c <= c2


def chart_facts(z: zipfile.ZipFile) -> list[tuple]:
    out = []
    for n in sorted(x for x in z.namelist() if re.match(r"xl/charts/chart\d+\.xml$", x)):
        x = etree.fromstring(z.read(n))
        plot = x.find(".//c:plotArea", NS)
        types = [etree.QName(e).localname for e in plot if etree.QName(e).localname.endswith("Chart")]
        title = "".join(x.find(".//c:title", NS).itertext()) if x.find(".//c:title", NS) is not None else ""
        sers = tuple((norm_ref(s.findtext("c:cat//c:f", "", NS)), norm_ref(s.findtext("c:val//c:f", "", NS)))
                     for s in plot.iter(f"{{{NS['c']}}}ser"))
        out.append((tuple(types), title, sers))
    return sorted(out)


def check(out: Path) -> tuple[list[str], list[str]]:
    """Every cell as LibreOffice shows it after recalculating (Japanese locale) against `display`, then the
    structure with openpyxl and the XML. Returns (problems, accepted differences)."""
    problems, accepted = [], []
    for js in sorted(out.glob("*.json")):
        if js.name == "index.json":
            continue
        exp = json.loads(js.read_text(encoding="utf-8"))
        xlsx = js.with_suffix(".xlsx")
        name = xlsx.name

        def bad(msg):
            problems.append(f"{name} {msg}")

        with tempfile.TemporaryDirectory() as t:
            shown = shown_recalculated(xlsx, Path(t))
        wb = openpyxl.load_workbook(xlsx)
        z = zipfile.ZipFile(xlsx)
        names = z.namelist()
        drawings = {n: z.read(n) for n in names if re.match(r"xl/drawings/drawing\d+\.xml$", n)}
        media = [n for n in names if n.startswith("xl/media/")]
        sst = z.read("xl/sharedStrings.xml").decode() if "xl/sharedStrings.xml" in names else ""
        threaded_xml = " ".join(z.read(n).decode() for n in names if n.startswith("xl/threadedComments/"))
        sheet_xml = {sn: z.read(p).decode() for sn, p in sheet_files(z).items()}
        n_img = 0
        exp_charts = []
        for sh in exp["sheets"]:
            sn = sh["name"]
            got = shown.get(sn, {})
            ws = wb[sn]
            want = {c["addr"]: c for c in sh["cells"]}
            for addr, cell in want.items():
                text = cell.get("display_if_recalculated", cell["display"])
                g = got.get(addr, "")
                if g == text:
                    continue
                # LibreOffice keeps and shows a value stored in a covered cell of a merged range; Excel does not
                if cell.get("covered_by_merge") and g == cell["stored_display"]:
                    accepted.append(f"{name} {sn}!{addr}: covered by merge {cell['covered_by_merge']}; Excel shows '', "
                                    f"LibreOffice shows the stored {g!r}")
                    continue
                # LibreOffice 26.2 does not read Excel 'Place in cell' pictures: it shows the stored #VALUE!
                if cell["type"] == "image_in_cell" and g == "#VALUE!":
                    accepted.append(f"{name} {sn}!{addr}: picture in cell; Excel shows the picture, LibreOffice '#VALUE!'")
                    continue
                # LibreOffice rebuilds pivot output on load and ignores grandTotalCaption: its own caption replaces
                # the cached "総計" in the file (Excel shows the cached cells unless the pivot is refreshed)
                if g == "Total Result" and any(text == p["grand_total_caption"] and in_range(addr, p["location"])
                                               for p in sh["pivots"]):
                    accepted.append(f"{name} {sn}!{addr}: pivot grand total caption; file / Excel {text!r}, "
                                    f"LibreOffice rebuilds it as {g!r}")
                    continue
                bad(f"{sn}!{addr}: expected {text!r}, LibreOffice shows {g!r}")
            for addr in set(got) - set(want):
                bad(f"{sn}!{addr}: not in expected, LibreOffice shows {got[addr]!r}")
            # structure (openpyxl)
            if sorted(str(m) for m in ws.merged_cells.ranges) != sorted(sh["merged"]):
                bad(f"{sn}: merged ranges differ")
            if ws.sheet_state != sh["state"]:
                bad(f"{sn}: state {ws.sheet_state}")
            if len(ws.data_validations.dataValidation) != len(sh["validations"]):
                bad(f"{sn}: validations differ")
            notes = sorted(c.coordinate for row in ws.iter_rows() for c in row if c.comment)
            if notes != sorted([c["addr"] for c in sh["comments"]] + [t["addr"] for t in sh["threaded_comments"]]):
                bad(f"{sn}: comments {notes}")
            hidden = sorted(r for r, d in ws.row_dimensions.items() if d.hidden)
            if hidden != sorted(sh["hidden_rows"]):
                bad(f"{sn}: hidden rows {hidden}")
            hcols = sorted(xl_col_to_name(k - 1) for d in ws.column_dimensions.values() if d.hidden
                           for k in range(d.min, d.max + 1))
            if hcols != sorted(sh["hidden_cols"]):
                bad(f"{sn}: hidden cols {hcols}")
            for o in sh["outline_rows"]:
                a_, z_ = map(int, o["rows"].split(":"))
                if any(ws.row_dimensions[r].outlineLevel != o["level"] for r in range(a_, z_ + 1)):
                    bad(f"{sn}: outline level of rows {o['rows']}")
            for o in sh["outline_cols"]:
                lv = {xl_col_to_name(k - 1): d.outlineLevel for d in ws.column_dimensions.values() for k in range(d.min, d.max + 1)}
                a_, z_ = (xl_cell_to_rowcol(x + "1")[1] for x in o["cols"].split(":"))
                if any(lv.get(xl_col_to_name(k)) != o["level"] for k in range(a_, z_ + 1)):
                    bad(f"{sn}: outline level of cols {o['cols']}")
            pg = sh["page_setup"]
            if (ws.print_title_rows or None) != (f"${pg['print_title_rows'].replace(':', ':$')}" if pg["print_title_rows"] else None):
                bad(f"{sn}: print title rows {ws.print_title_rows}")
            for k in ("header", "footer"):
                if pg[k] and escape(pg[k]["code"]) not in sheet_xml[sn]:
                    bad(f"{sn}: {k} code not in sheet XML")
            if sorted(b_.id for b_ in ws.row_breaks.brk) != sorted(pg["row_breaks_after"]):
                bad(f"{sn}: row breaks {[b_.id for b_ in ws.row_breaks.brk]}")
            pane = ws.sheet_view.pane
            if sh["panes"] is None:
                if pane is not None:
                    bad(f"{sn}: unexpected pane")
            elif sh["panes"]["type"] == "freeze":
                if ws.freeze_panes != sh["panes"]["top_left_cell"]:
                    bad(f"{sn}: freeze {ws.freeze_panes}")
            elif pane is None or pane.state == "frozen" or not (pane.xSplit and pane.ySplit):
                bad(f"{sn}: split pane missing")
            cf = sorted(str(r.sqref) for r in ws.conditional_formatting)
            if cf != sorted(c["range"] for c in sh["conditional_formats"]):
                bad(f"{sn}: conditional formats {cf}")
            for cell in sh["cells"]:
                st = cell.get("style")
                if cell.get("hyperlink"):
                    h = ws[cell["addr"]].hyperlink
                    if h is None or (h.target or "") != cell["hyperlink"].removeprefix("internal:"):
                        bad(f"{sn}!{cell['addr']}: hyperlink {h.target if h else None}")
                if "phonetic" in cell:
                    if ws[cell["addr"]].value != cell["value"]:
                        bad(f"{sn}!{cell['addr']}: openpyxl value with furigana {ws[cell['addr']].value!r}")
                    for ph in cell["phonetic"]:
                        if f"<t>{ph['reading']}</t></rPh>" not in sst:
                            bad(f"{sn}!{cell['addr']}: phonetic run {ph['reading']} missing")
                if not st:
                    continue
                c = ws[cell["addr"]]
                if "fill" in st and (c.fill.fgColor.rgb or "")[-6:].upper() != st["fill"][1:].upper():
                    bad(f"{sn}!{cell['addr']}: fill {c.fill.fgColor.rgb}")
                if "strike" in st and not c.font.strike:
                    bad(f"{sn}!{cell['addr']}: not struck through")
                if "font_color" in st and (c.font.color.rgb or "")[-6:].upper() != st["font_color"][1:].upper():
                    bad(f"{sn}!{cell['addr']}: font colour {c.font.color.rgb}")
                if "rotation" in st and c.alignment.textRotation != 255:
                    bad(f"{sn}!{cell['addr']}: textRotation {c.alignment.textRotation}")
            for ci in sh["cell_images"]:
                if ws[ci["addr"]].value != "#VALUE!" or not any(n.startswith("xl/richData/") for n in names):
                    bad(f"{sn}!{ci['addr']}: picture in cell not stored as rich value")
            for t in sh["threaded_comments"]:
                for m in t["thread"]:
                    if escape(m["text"]) not in threaded_xml:
                        bad(f"{sn}!{t['addr']}: threaded comment text missing")
                if ws[t["addr"]].comment is None or "[Threaded comment]" not in ws[t["addr"]].comment.text:
                    bad(f"{sn}!{t['addr']}: legacy fallback of the threaded comment missing")
            if sh["shapes"]:
                x = etree.fromstring(next(iter(v for v in drawings.values() if b"cxnSp" in v or b"grpSp" in v)))
                kinds = sorted(g.get("prst") for sp in x.iter(f"{{{NS['xdr']}}}sp")
                               for g in sp.iter(f"{{{NS['a']}}}prstGeom"))
                want_k = sorted(s_["kind"] for s_ in sh["shapes"] if s_["kind"] != "connector")
                if kinds != want_k:
                    bad(f"{sn}: shapes {kinds} != {want_k}")
                cx = [c for c in x.iter(f"{{{NS['xdr']}}}cxnSp") if c.find(".//a:tailEnd", NS) is not None]
                if len(cx) != sum(s_["kind"] == "connector" for s_ in sh["shapes"]):
                    bad(f"{sn}: {len(cx)} arrow connectors")
                if any(sp.find(".//xdr:cNvSpPr", NS).get("txBox") for sp in x.iter(f"{{{NS['xdr']}}}sp")):
                    bad(f"{sn}: a shape is still a text box")
                grps = list(x.iter(f"{{{NS['xdr']}}}grpSp"))
                if [len(g.findall("xdr:sp", NS)) for g in grps] != [len(g["members"]) for g in sh["shape_groups"]]:
                    bad(f"{sn}: shape groups differ")
                for s_ in sh["shapes"]:
                    if s_["text"] and s_["text"] not in "".join(x.itertext()):
                        bad(f"{sn}: shape text {s_['text']} missing")
            for im in sh["images"]:
                mode = {"move_and_size": None, "move_no_size": "oneCell", "floating": "absolute"}[im["anchor_mode"]]
                r0, c0 = xl_cell_to_rowcol(im["anchor"])
                found = False
                for v in drawings.values():
                    for anc in etree.fromstring(v).iter(f"{{{NS['xdr']}}}twoCellAnchor"):
                        fr = anc.find("xdr:from", NS)
                        if anc.find("xdr:pic", NS) is not None and int(fr.findtext("xdr:row", namespaces=NS)) == r0 \
                                and int(fr.findtext("xdr:col", namespaces=NS)) == c0 and anc.get("editAs") == mode:
                            found = True
                if not found:
                    bad(f"{sn}: image at {im['anchor']} ({im['anchor_mode']}) not found")
            pv_ = [(p.name, p.location.ref) for p in ws._pivots]
            if pv_ != [(p["name"], p["location"]) for p in sh["pivots"]]:
                bad(f"{sn}: pivots {pv_}")
            n_img += len(sh["images"]) + len(sh["cell_images"])
            exp_charts += [((c["xml_element"][2:],), c["title"],
                            tuple((norm_ref(s_["categories"]), norm_ref(s_["values"])) for s_ in c["series"]))
                           for c in sh["charts"]]
            if len(ws._charts) != len(sh["charts"]):
                bad(f"{sn}: openpyxl sees {len(ws._charts)} charts")
        if chart_facts(z) != sorted(exp_charts):
            bad(f"charts {chart_facts(z)} != {sorted(exp_charts)}")
        if len(media) != n_img:
            bad(f"{len(media)} media files, expected {n_img}")
        if sorted(wb.defined_names) != sorted(n["name"] for n in exp["named_ranges"]):
            bad(f"defined names {sorted(wb.defined_names)}")
    return problems, accepted


# ---- index / README --------------------------------------------------------------------------------------------

def write_index(out: Path, exps: list[dict]):
    rows = []
    for e in exps:
        rows.append({"file": e["file"], "group": e["group"], "level": e["level"], "title": e["title"],
                     "route": e["route"], "plan_days": e["plan_days"], "sheets": len(e["sheets"]),
                     "cells": sum(len(s["cells"]) for s in e["sheets"]),
                     "formulas": sum(1 for s in e["sheets"] for c in s["cells"] if "formula" in c),
                     "tables": len(e["tables"]), "features": e["features"]})
    (out / "index.json").write_text(json.dumps({"levels": LEVELS, "routes": ROUTES, "files": rows},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    lines = ["# Bộ Excel giả D3: cấu trúc phức tạp, đối tượng, nghĩa nằm trong định dạng", "",
             "Sinh bằng `bench/make_excel_fake_d3.py` (dựa trên recorder của `bench/make_excel_fake.py`). **Dev**: do "
             "agent phát triển tạo (xem `data/_usage.md`). Đáp án của mỗi file ở `<tên file>.json`, ghi cùng lúc với "
             "file. Phần xlsxwriter không viết được (shape, nhóm shape, threaded comment, furigana) được thêm bằng sửa "
             "XML; pivot table do LibreOffice tạo qua UNO. Kiểm bằng `--check`: LibreOffice tính lại mọi công thức và so "
             "từng ô hiển thị; cấu trúc so bằng openpyxl và XML.", "",
             "Ngày kế hoạch (`plan_days`): D2 = giá trị / kiểu / sheet cơ bản, D3 = cấu trúc phức tạp (ô gộp, nhiều "
             "bảng, header nhiều cấp, đối tượng), D4 = công thức, D5 = quan hệ.", "",
             "## Mức độ khó", ""] + [f"- **{k}** – {v}" for k, v in LEVELS.items()] + [
             "", "## Nơi đưa dữ liệu", ""] + [f"- **{k}**: {v}" for k, v in ROUTES.items()] + [
             "", "## Danh sách file", "",
             "| File | Nhóm | Mức | Ngày | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for e, r in zip(exps, rows):
        lines.append(f"| `{e['file']}` | {e['group']} | {e['level']} | {', '.join(e['plan_days'])} | {e['route']} | "
                     f"{r['sheets']} | {r['cells']} | {r['formulas']} | {r['tables']} | {e['description']} |")
    lines += ["", "## Khó khăn cho công cụ trích xuất, theo file (đã chạy thử openpyxl 3.1.5, pandas 3.1.1 với engine "
              "openpyxl và calamine, python-calamine 0.9.1)", ""]
    for e in exps:
        lines += [f"### {e['file']} ({e['group']}, mức {e['level']}, {', '.join(e['plan_days'])})", "",
                  "Tính năng: " + ", ".join(e["features"]), ""] + [f"- {n}" for n in e["tool_notes"]] + [""]
    lines += ["## Cấu trúc file đáp án (.json)", "",
              "Như `data/excel_fake/core/README.md`, thêm:", "",
              "- `plan_days`; `format_meanings[]`: kiểu định dạng (fill / strike / font_color) → nghĩa, ô chú giải trong "
              "sheet (`legend_cell`, null = không có chú giải).",
              "- `cells[]`: `style` + `style_meaning` (chỉ các ô mà định dạng mang nghĩa: `fill`, `strike`, "
              "`font_color`, `rotation`); ô bị che trong vùng gộp: `display` = '' (Excel không hiện), `stored_value`, "
              "`stored_display`, `covered_by_merge`; ảnh trong ô: `type` = `image_in_cell`, `stored_value` = '#VALUE!', "
              "`image_content`; furigana: `phonetic[]` (base, reading), `phonetic_text`; `hyperlink` (URL / mailto).",
              "- `sheets[]`: `charts[]` (type, xml_element, title, series với categories / values), `pivots[]`, "
              "`outline_rows[]` / `outline_cols[]` (vùng, level, collapsed, dòng/cột tổng), `page_setup` "
              "(print_title_rows, header, footer, row_breaks_after), `panes` (freeze / split), `conditional_formats[]` "
              "(range, rule, style, meaning, `cells_matching` = ô mà điều kiện đúng), `images[].anchor_mode` "
              "(floating / move_and_size / move_no_size), `cell_images[]`, `shapes[]` (rect / roundRect / rightArrow / "
              "connector, chữ), `shape_groups[]`, `threaded_comments[]` (thread: author, time, text, reply; "
              "`legacy_note_text` = chữ mà công cụ cũ đọc được).",
              "- `tables[]` có thể có `orientation` (bảng xoay) và `records`.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else Path("data/excel_fake/d3_complex")
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as t:
        exps = [build(out, Path(t)) for build in BUILDERS]
    write_index(out, exps)
    print(f"{len(exps)} files -> {out}")
    if "--check" in args:
        problems, accepted = check(out)
        for a in accepted:
            print("accepted:", a)
        print("\n".join(problems) or "check: every cell as shown by LibreOffice (recalculated) matches; structure matches")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
