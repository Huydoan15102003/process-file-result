"""Derived file formats of the fake Excel set (data/excel_fake), for the D2 / D3 extraction plan.

The 16 main workbooks are written by bench/make_excel_fake.py (xlsxwriter, .xlsx). Real files also come as
.xls (BIFF8), .xlsm (with VBA), .xlsb and .xlsx saved by an office suite. This script makes those variants from the main files, copies each source's
expected JSON and adjusts it to what the variant really keeps: every adjustment is re-read from the written
file (LibreOffice display after recalculation, xlrd / openpyxl / XML for structure), not assumed.

Each <file>.json adds: source_file, format, plan_days, format_notes (what the format loses or changes),
tool_notes (behaviour of openpyxl / pandas / python-calamine / xlrd OBSERVED on that file when this script ran).

Out of scope for the 10-day plan, so not made: password-protected files (no password is ever guessed or used), CSV, .ods.

LibreOffice converts the files here; it is NOT real Excel: an .xls or .xlsx saved by Excel can differ
(styles, shared formulas, calcChain, cached values). .xlsb cannot be written by anything available here.

Data made by the development agent: the whole set is dev (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_formats [data/excel_fake/formats] [--check]
"""

from __future__ import annotations

import copy
import csv
import datetime as dt
import html
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
from decimal import Decimal
from pathlib import Path

import openpyxl
from xlsxwriter.utility import xl_cell_to_rowcol, xl_col_to_name, xl_rowcol_to_cell

from bench.make_excel_fake import ERRORS, PKGS, lo_58, soffice

SRC = Path("data/excel_fake/core")
FMT_PKGS = PKGS / "formats"  # xlrd 2.0.2 (BSD), olefile 0.47 (BSD); pip --target, --no-deps
for p in (PKGS / "calamine", FMT_PKGS):
    if p.exists() and str(p.resolve()) not in sys.path:
        sys.path.insert(0, str(p.resolve()))


# ---- LibreOffice ---------------------------------------------------------------------------------------------------

def _xcu(recalc: bool) -> str:
    mode = 0 if recalc else 1  # 0 = always recalculate on load, 1 = never (keep the cached values)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>{mode}</value></prop></item>
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="ODFRecalcMode" oor:op="fuse"><value>{mode}</value></prop></item>
<item oor:path="/org.openoffice.Setup/L10N"><prop oor:name="ooSetupSystemLocale" oor:op="fuse"><value>ja-JP</value></prop></item>
</oor:items>
"""


def _profile(tmp: Path, recalc: bool) -> Path:
    prof = tmp / ("prof_recalc" if recalc else "prof_keep")
    (prof / "user").mkdir(parents=True, exist_ok=True)
    (prof / "user" / "registrymodifications.xcu").write_text(_xcu(recalc))
    return prof


LO_ENV = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}  # ja_JP is not installed here


def lo_convert(src: Path, target: str, tmp: Path, *, recalc: bool = False, ext: str | None = None) -> Path:
    """Convert src with LibreOffice (--convert-to target) through an ASCII temp path; returns the new file.
    recalc=False keeps the cached formula results of the source (like opening without recalculating)."""
    work = tmp / f"conv_{len(list(tmp.glob('conv_*')))}"
    work.mkdir()
    book = work / ("book" + src.suffix)
    shutil.copy(src, book)
    r = subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{_profile(tmp, recalc)}",
                        "--convert-to", target, "--outdir", str(work / "out"), str(book)],
                       env=LO_ENV, capture_output=True, text=True, timeout=300)
    made = list((work / "out").glob("*")) if (work / "out").exists() else []
    if not made:
        raise RuntimeError(f"LibreOffice could not convert {src.name} to {target}: {r.stdout} {r.stderr}".strip())
    return made[0]


CSV_SHOWN = "csv:Text - txt - csv (StarCalc):44,34,76,1,,1041,false,true,true,false,false,-1"


def shown(path: Path, tmp: Path, *, recalc: bool = True) -> dict[str, dict[str, str]]:
    """Every sheet as LibreOffice (Japanese locale) shows it, one CSV per sheet; {sheet: {addr: text}}."""
    out_csv = lo_convert(path, CSV_SHOWN, tmp, recalc=recalc).parent
    res = {}
    for f in out_csv.glob("book-*.csv"):
        with f.open(encoding="utf-8", newline="") as fh:
            res[f.stem[len("book-"):]] = {xl_rowcol_to_cell(r, c): v for r, row in enumerate(csv.reader(fh))
                                         for c, v in enumerate(row) if v != ""}
    if not res:  # a single-sheet document is written without the sheet suffix
        for f in out_csv.glob("book.csv"):
            with f.open(encoding="utf-8", newline="") as fh:
                res[""] = {xl_rowcol_to_cell(r, c): v for r, row in enumerate(csv.reader(fh))
                           for c, v in enumerate(row) if v != ""}
    return res


# ---- VBA project (MS-OVBA) ------------------------------------------------------------------------------------------

def ovba_decompress(data: bytes) -> bytes:
    """MS-OVBA 2.4.1 decompression of a CompressedContainer."""
    if not data or data[0] != 1:
        raise ValueError("not an MS-OVBA compressed container")
    out, i = bytearray(), 1
    while i < len(data):
        header = struct.unpack_from("<H", data, i)[0]
        size, compressed = (header & 0x0FFF) + 3, header & 0x8000
        chunk, i = data[i + 2:i + size], i + size
        start = len(out)
        if not compressed:
            out += chunk[:4096]
            continue
        j = 0
        while j < len(chunk):
            flags, j = chunk[j], j + 1
            for bit in range(8):
                if j >= len(chunk):
                    break
                if not flags & (1 << bit):
                    out.append(chunk[j])
                    j += 1
                    continue
                token = struct.unpack_from("<H", chunk, j)[0]
                j += 2
                pos = len(out) - start
                bits = max((pos - 1).bit_length(), 4)
                length_mask = 0xFFFF >> bits
                offset = (token >> (16 - bits)) + 1
                length = (token & length_mask) + 3
                for _ in range(length):
                    out.append(out[-offset])
    return bytes(out)


def vba_modules(vba_bin: bytes) -> list[dict]:
    """Module names, types and source text of a vbaProject.bin (dir stream parsed per MS-OVBA 2.3.4.2)."""
    import olefile
    ole = olefile.OleFileIO(io.BytesIO(vba_bin))
    d = ovba_decompress(ole.openstream("VBA/dir").read())
    i, mods, cur, codepage = 0, [], None, 1252
    while i + 6 <= len(d):
        rid, size = struct.unpack_from("<HI", d, i)
        if rid == 0x0009:  # PROJECTVERSION: size field is 4 but the record holds 6 bytes
            size = 6
        body, i = d[i + 6:i + 6 + size], i + 6 + size
        if rid == 0x0003:
            codepage = struct.unpack_from("<H", body)[0] or 1252  # LibreOffice writes 0
        elif rid == 0x0019:
            cur = {"name": body.decode(f"cp{codepage}", "replace")}
            mods.append(cur)
        elif rid == 0x001A and cur is not None:
            cur["stream"] = body.decode(f"cp{codepage}", "replace")
        elif rid == 0x0031 and cur is not None:
            cur["offset"] = struct.unpack_from("<I", body)[0]
        elif rid in (0x0021, 0x0022) and cur is not None:
            cur["type"] = "standard" if rid == 0x0021 else "document/class"
    for m in mods:
        raw = ole.openstream("VBA/" + m.get("stream", m["name"])).read()
        m["source"] = ovba_decompress(raw[m.get("offset", 0):]).decode(f"cp{codepage}", "replace").replace("\r\n", "\n")
        m.pop("offset", None)
    return mods


# ---- reading what a file really keeps -------------------------------------------------------------------------------

def load_src(name: str) -> dict:
    return json.loads((SRC / f"{name}.json").read_text(encoding="utf-8"))


def jv(v):
    if isinstance(v, (dt.datetime, dt.date)):
        return (v.date() if isinstance(v, dt.datetime) and v.time() == dt.time() else v).isoformat()
    if isinstance(v, float) and v.is_integer():
        return int(v)
    return v


def xls_tokens(path: Path) -> dict[tuple[int, str], str]:
    """Formula token bytes (rgce, hex) of every FORMULA record of a BIFF8 file, shared formulas resolved:
    {(sheet index, addr): rgce}. Lets us see what a converter really wrote (xlrd does not decode formulas)."""
    import olefile
    data = olefile.OleFileIO(str(path)).openstream("Workbook").read()
    i, sheet, cells, shared = 0, -1, {}, {}
    while i < len(data):
        rt, ln = struct.unpack_from("<HH", data, i)
        body, i = data[i + 4:i + 4 + ln], i + 4 + ln
        if rt == 0x0809 and struct.unpack_from("<H", body, 2)[0] == 0x10:
            sheet += 1
        elif rt == 0x0006:
            r, c = struct.unpack_from("<HH", body)
            cce = struct.unpack_from("<H", body, 20)[0]
            cells[(sheet, r, c)] = body[22:22 + cce]
        elif rt == 0x04BC:
            r1, r2, c1, c2 = struct.unpack_from("<HHBB", body)
            cce = struct.unpack_from("<H", body, 8)[0]
            shared[(sheet, r1, c1)] = (r2, c2, body[10:10 + cce])
    out = {}
    for (s, r, c), rgce in cells.items():
        if rgce[:1] == b"\x01":  # tExp: points at the shared formula's first cell
            r0, c0 = struct.unpack_from("<HH", rgce, 1)
            rgce = shared.get((s, r0, c0), (0, 0, rgce))[2]
        out[(s, xl_rowcol_to_cell(r, c))] = rgce.hex()
    return out


XLS_ERR = {0x00: "#NULL!", 0x07: "#DIV/0!", 0x0F: "#VALUE!", 0x17: "#REF!", 0x1D: "#NAME?", 0x24: "#NUM!", 0x2A: "#N/A"}


def read_xls(path: Path) -> dict:
    """{sheet: {state, merged, hidden_rows, hidden_cols, comments, hyperlinks, cells: {addr: (type, value, nf)}}}"""
    import xlrd
    bk = xlrd.open_workbook(str(path), formatting_info=True)
    res = {"_names": sorted(n.name for n in bk.name_obj_list), "_sheets": [s.name for s in bk.sheets()]}
    for s in bk.sheets():
        cells = {}
        for r in range(s.nrows):
            for c in range(s.ncols):
                cl = s.cell(r, c)
                nf = bk.format_map[bk.xf_list[cl.xf_index].format_key].format_str
                if cl.ctype in (0, 6):
                    continue
                t = {1: "text", 2: "number", 3: "date", 4: "bool", 5: "error"}[cl.ctype]
                v = cl.value
                if t == "date":
                    v = xlrd.xldate.xldate_as_datetime(v, bk.datemode).date().isoformat()
                elif t == "bool":
                    v = bool(v)
                elif t == "error":
                    v = XLS_ERR.get(v, f"#ERR{v}")
                elif t == "number":
                    v = jv(v)
                cells[xl_rowcol_to_cell(r, c)] = (t, v, nf)
        res[s.name] = {
            "state": {0: "visible", 1: "hidden", 2: "veryHidden"}[s.visibility],
            "merged": sorted(f"{xl_rowcol_to_cell(r1, c1)}:{xl_rowcol_to_cell(r2 - 1, c2 - 1)}" for r1, r2, c1, c2 in s.merged_cells),
            "hidden_rows": sorted(r + 1 for r, i in s.rowinfo_map.items() if i.hidden),
            "hidden_cols": sorted(xl_col_to_name(c) for c, i in s.colinfo_map.items() if i.hidden),
            "comments": {xl_rowcol_to_cell(*k): n.text for k, n in s.cell_note_map.items()},
            "hyperlinks": [xl_rowcol_to_cell(h.frowx, h.fcolx) for h in s.hyperlink_list],
            "cells": cells}
    return res


def ooxml_struct(xlsx: Path) -> dict:
    """Structure of an .xlsx/.xlsm as openpyxl and the drawing XML show it."""
    wb = openpyxl.load_workbook(xlsx)
    wbv = openpyxl.load_workbook(xlsx, data_only=True)
    with zipfile.ZipFile(xlsx) as z:
        names = z.namelist()
        drawing = " ".join(z.read(n).decode("utf-8") for n in names if re.match(r"xl/drawings/drawing\d+\.xml$", n))
    res = {"_names": sorted(wb.defined_names), "_sheets": wb.sheetnames,
           "_textbox_text": "".join(re.findall(r"<a:t>([^<]*)</a:t>", drawing)),
           "_images": sum(1 for n in names if n.startswith("xl/media/")), "_parts": names}
    for ws in wb.worksheets:
        wv = wbv[ws.title]
        cells = {}
        for row in ws.iter_rows():
            for c in row:
                f = c.value
                if f is None:
                    continue
                if type(f).__name__ == "ArrayFormula":
                    f = "{" + f.text + "}"
                v = wv[c.coordinate].value
                k = ("bool" if isinstance(v, bool) else "date" if isinstance(v, (dt.date, dt.datetime))
                     else "number" if isinstance(v, (int, float)) else "empty" if v is None
                     else "error" if v in ERRORS else "text")
                cells[c.coordinate] = (f if isinstance(f, str) and f.startswith(("=", "{=")) else None, jv(v),
                                       c.number_format, k)
        res[ws.title] = {
            "state": ws.sheet_state, "merged": sorted(str(m) for m in ws.merged_cells.ranges),
            "hidden_rows": sorted(r for r, d in ws.row_dimensions.items() if d.hidden),
            "hidden_cols": sorted(k for k, d in ws.column_dimensions.items() if d.hidden),
            "comments": {c.coordinate: c.comment.text for row in ws.iter_rows() for c in row if c.comment},
            "validations": [(str(d.sqref), d.formula1) for d in ws.data_validations.dataValidation],
            "tables": sorted(ws.tables), "conditional_formats": len(ws.conditional_formatting),
            "print_area": ws.print_area, "autofilter": ws.auto_filter.ref, "cells": cells}
    return res


def lo_struct(path: Path, tmp: Path) -> dict:
    """What LibreOffice reads from a non-OOXML file (xls, ods), seen through a LibreOffice save as .xlsx
    (cached values kept). Only used for parts the direct readers cannot see: text boxes, images,
    validations, Excel tables, formulas."""
    return ooxml_struct(lo_convert(path, "xlsx:Calc MS Excel 2007 XML", tmp, recalc=False))


# ---- observed tool behaviour ------------------------------------------------------------------------------------------

def _short(v, n=60) -> str:
    s = repr(v)
    return s if len(s) <= n else s[:n] + "…"


def _err(e: Exception) -> str:
    return f"lỗi {type(e).__name__}: {str(e).splitlines()[0][:110] if str(e) else ''}".rstrip(": ")


def probe_cells(exp: dict, limit: int = 7) -> list[tuple[str, str, str]]:
    """Cells worth showing per tool: the first of each kind (bool, each date format, error, leading-zero number,
    formula without cached value, formula changed by the format)."""
    seen, out = set(), []
    for sh in exp.get("sheets", []):
        for c in sh["cells"]:
            keys = []
            if c["type"] in ("bool", "error", "formula_no_cached_value"):
                keys.append(c["type"])
            if c["type"] == "date":
                keys.append("date " + c.get("number_format", ""))
            if c.get("number_format") == "00000":
                keys.append("zero-padded")
            if c.get("format_change"):
                keys.append("đổi: " + c["format_change"].split(" (")[0][:45])
            for k in keys:
                if k not in seen and (sh["name"], c["addr"]) not in {(o[0], o[1]) for o in out}:
                    seen.add(k)
                    out.append((sh["name"], c["addr"], k))
    return out[:limit]


def probe(path: Path, exp: dict) -> list[str]:
    """Run openpyxl, pandas (engines openpyxl / calamine / xlrd) and python-calamine on the file and write down
    what each does (opens or which error, sheets, hidden-sheet flag, values of a few telling cells)."""
    import pandas as pd
    import python_calamine
    import xlrd
    notes, cells = [], probe_cells(exp)
    vals: dict[str, dict] = {}
    try:
        wb = openpyxl.load_workbook(path, data_only=True)
        st = [ws.title + ("(ẩn)" if ws.sheet_state != "visible" else "") for ws in wb.worksheets]
        notes.append(f"openpyxl {openpyxl.__version__}: mở được; sheet {st}.")
        vals["openpyxl"] = {(s, a): wb[s][a].value for s, a, _ in cells if s in wb.sheetnames}
    except Exception as e:
        notes.append(f"openpyxl {openpyxl.__version__}: {_err(e)}.")
    try:
        cw = python_calamine.CalamineWorkbook.from_path(str(path))
        st = [m.name + ("(ẩn)" if str(m.visible).lower().endswith("hidden") else "") for m in cw.sheets_metadata]
        notes.append(f"python-calamine {python_calamine.__version__ if hasattr(python_calamine, '__version__') else '0.9.1'}: "
                     f"mở được; sheet {st}.")
        vals["calamine"] = {}
        for s, a, _ in cells:
            if s in cw.sheet_names:
                rows = cw.get_sheet_by_name(s).to_python(skip_empty_area=False)
                r, c = xl_cell_to_rowcol(a)
                vals["calamine"][(s, a)] = rows[r][c] if r < len(rows) and c < len(rows[r]) else None
    except Exception as e:
        notes.append(f"python-calamine: {_err(e)}.")
    try:
        bk = xlrd.open_workbook(str(path))
        notes.append(f"xlrd {xlrd.__VERSION__}: mở được; sheet {bk.sheet_names()}.")
        vals["xlrd"] = {}
        for s, a, _ in cells:
            if s in bk.sheet_names():
                sh = bk.sheet_by_name(s)
                r, c = xl_cell_to_rowcol(a)
                vals["xlrd"][(s, a)] = sh.cell_value(r, c) if r < sh.nrows and c < sh.ncols else None
    except Exception as e:
        notes.append(f"xlrd: {_err(e)}.")
    for eng in ("openpyxl", "calamine", "xlrd"):
        try:
            import warnings
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                dfs = pd.read_excel(path, sheet_name=None, header=None, engine=eng)
            dep = [x for x in w if "deprecated" in str(x.message)]
            if dep:
                notes.append(f"pandas engine={eng}: pandas {pd.__version__} cảnh báo engine này đã lỗi thời (sẽ bị bỏ, khuyên dùng calamine).")
            notes.append(f"pandas {pd.__version__} engine={eng}: đọc được {len(dfs)} sheet "
                         f"(kích thước {[df.shape for df in dfs.values()][:4]}); không báo sheet ẩn.")
        except Exception as e:
            notes.append(f"pandas engine={eng}: {_err(e)}.")
    for s, a, k in cells:
        got = "; ".join(f"{t} {_short(v[(s, a)])}" + (f" (mã lỗi BIFF = {XLS_ERR[v[(s, a)]]})" if t == "xlrd" and k == "error"
                                                       and v[(s, a)] in XLS_ERR else "")
                        for t, v in vals.items() if (s, a) in v)
        if got:
            notes.append(f"Ô {s}!{a} ({k}): {got}.")
    return notes


# ---- derived expected JSON --------------------------------------------------------------------------------------------

def finish(exp: dict, path: Path, *, fmt: str, source_file: str | None, plan_days: list[str], format_notes: list[str],
           probe_it: bool = True, extra: dict | None = None) -> dict:
    exp = {**exp, "file": path.name, "source_file": source_file, "format": fmt, "plan_days": plan_days,
           "format_notes": format_notes, **(extra or {})}
    exp["source_tool_notes"] = exp.pop("tool_notes", [])
    exp["tool_notes"] = probe(path, exp) if probe_it else []
    path.with_name(path.name + ".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
    return exp


def _norm_f(f: str | None) -> str:
    return re.sub(r"\s+", "", (f or "").replace("$", "")).upper()


def recalc_changed(cells: list[dict]) -> None:
    """Value after recalculation where the format rewrote a formula: only SUM(range) and #REF! are evaluated here
    (from the expected values of the cells that are left, repeated so totals of totals follow); anything else is
    left for the check to flag."""
    from bench.make_excel_fake import show
    pos = {c["addr"]: xl_cell_to_rowcol(c["addr"]) for c in cells}

    def eff(c):
        return c.get("value_if_recalculated", c["value"])
    for c in cells:
        if "#REF!" in c.get("formula_in_file", ""):
            c.update(value_if_recalculated="#REF!", display_if_recalculated="#REF!")
    for _ in range(5):
        moved = False
        for c in cells:
            f = c.get("formula_in_file") or c.get("formula") or ""
            m = re.fullmatch(r"=SUM\(\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)\)", f)
            if not m or c["type"] != "number":
                continue
            r1, c1 = xl_cell_to_rowcol(m[1] + m[2])
            r2, c2 = xl_cell_to_rowcol(m[3] + m[4])
            tot = sum(Decimal(str(eff(v))) for v in cells if isinstance(eff(v), (int, float))
                      and v["type"] == "number" and r1 <= pos[v["addr"]][0] <= r2 and c1 <= pos[v["addr"]][1] <= c2)
            if tot != Decimal(str(eff(c))):
                val = int(tot) if tot == tot.to_integral() else float(tot)
                c.update(value_if_recalculated=val, display_if_recalculated=show(tot, c.get("number_format")))
                moved = True
        if not moved:
            break


def adjust_cells(exp: dict, read: dict, tokens: dict | None, lo: dict, *, max_rows: int, max_cols: int,
                 notes: list[str]) -> None:
    """Change exp (a copy of the source's expected JSON) to what the derived file really holds, comparing cell by
    cell with what a direct reader (`read`) and LibreOffice (`lo`, formulas / drawings) see. Every change is
    written into the cell (`format_change`) and summarised in notes."""
    lost_cells, changed, f_changed = [], {}, []
    for si, sh in enumerate(exp["sheets"]):
        x, L = read.get(sh["name"]), lo.get(sh["name"])
        if x is None:
            notes.append(f"Sheet 「{sh['name']}」 không còn trong file.")
            continue
        cells = []
        for c in sh["cells"]:
            r, col = xl_cell_to_rowcol(c["addr"])
            if r >= max_rows or col >= max_cols:
                lost_cells.append(f"{sh['name']}!{c['addr']}")
                continue
            c2, ch = dict(c), []
            got = x["cells"].get(c["addr"])
            gtype, gval, gnf = got if got else ("empty", None, None)
            rgce = (tokens or {}).get((si, c["addr"]))
            lf = (L or {}).get("cells", {}).get(c["addr"], (None, None, None))[0]
            if c["type"] == "bool" and "formula" not in c and lf in ("=TRUE()", "=FALSE()"):
                c2.update(formula=lf, refs=[], display_libreoffice="1" if c["value"] else "0")
                ch.append(f"giá trị bool lưu thành công thức {lf}")
            if "formula" in c and c["type"] != "error" and (rgce == "1c2a" or _norm_f(lf) in ("=NA()", "=#N/A")) \
                    and "NA()" not in c["formula"]:
                c2.update(formula="=#N/A", refs=[], value_if_recalculated="#N/A", display_if_recalculated="#N/A")
                ch.append("công thức bị thay bằng hằng lỗi #N/A (giá trị đã lưu vẫn còn)")
            elif "formula" in c and lf and _norm_f(lf) != _norm_f(c["formula"]) and "formula" in c2 \
                    and c2["formula"] == c["formula"]:
                f_changed.append((sh["name"], c["addr"], c["formula"], lf))
                c2["formula_in_file"] = lf
            if c["type"] == "formula_no_cached_value" and gtype == "number":
                c2.update(type="number", value=gval, display=c["display_if_recalculated"])
                ch.append("công thức không có giá trị lưu → LibreOffice tính và lưu giá trị khi ghi file")
            if c.get("number_format") == "built-in 58" and gnf and gnf != "built-in 58":
                c2.update(number_format=gnf, display=lo_58(c["value"]))
                ch.append(f"định dạng ngày dựng sẵn 58 thành định dạng tự khai báo {gnf}")
            want_t = c2["type"] if c2["type"] != "formula_no_cached_value" else "empty"
            want_v = c2["value"]
            if (gtype, gval) != (want_t, want_v) and not (gtype == "number" and want_t == "number"
                                                          and abs(float(gval) - float(want_v)) < 1e-9):
                c2["read_back"] = {"type": gtype, "value": gval}
                ch.append(f"đọc lại được {gtype} {gval!r} thay vì {want_t} {want_v!r}")
            if ch:
                c2["format_change"] = "; ".join(ch)
                for k in ch:
                    changed.setdefault(re.sub(r" \S+$", "", k) if k.startswith("đọc lại") else k, []).append(
                        f"{sh['name']}!{c['addr']}")
            cells.append(c2)
        recalc_changed(cells)
        extra = sorted(set(x["cells"]) - {c["addr"] for c in sh["cells"]})
        if extra:
            notes.append(f"Ô có giá trị mới (không có trong file gốc) ở 「{sh['name']}」: {extra[:8]}.")
        sh["cells"] = cells
    if lost_cells:
        notes.append(f"Mất {len(lost_cells)} ô nằm ngoài giới hạn {max_rows} dòng × {max_cols} cột "
                     f"(vd {lost_cells[:3]}).")
    for k, addrs in changed.items():
        notes.append(f"{k}: {len(addrs)} ô (vd {addrs[:4]}).")
    if f_changed:
        notes.append(f"{len(f_changed)} công thức được ghi lại khác chữ so với gốc (xem `formula_in_file`), vd "
                     + "; ".join(f"{s}!{a}: {f0} → {f1}" for s, a, f0, f1 in f_changed[:3]) + ".")


def kept_note(exp: dict) -> str:
    """What the derived file still has, after adjust_structure() removed what could not be read back."""
    sh = exp["sheets"]
    parts = [(sum(len(s["merged"]) for s in sh), "vùng gộp"), (sum(len(s["comments"]) for s in sh), "comment"),
             (sum(len(s["textboxes"]) for s in sh), "text box"), (sum(len(s["images"]) for s in sh), "ảnh"),
             (sum(len(s["validations"]) for s in sh), "data validation"),
             (sum(1 for s in sh if s["state"] != "visible"), "sheet ẩn"),
             (sum(len(s["hidden_rows"]) for s in sh), "dòng ẩn"), (sum(len(s["hidden_cols"]) for s in sh), "cột ẩn"),
             (sum(len(s["hyperlinks"]) for s in sh), "hyperlink"), (sum(len(s["excel_tables"]) for s in sh), "Excel Table"),
             (len(exp["named_ranges"]), "named range"),
             (sum(1 for s in sh for c in s["cells"] if "formula" in c), "ô công thức")]
    have = [f"{n} {k}" for n, k in parts if n]
    return "Giữ được (đọc lại xác nhận): " + (", ".join(have) if have else "chỉ có giá trị ô") + "."


def adjust_structure(exp: dict, read: dict, lo: dict, notes: list[str], *, max_rows: int, max_cols: int) -> None:
    """Sheet-level parts: state, merges, hidden rows / columns, comments, links (direct reader `read`), and
    validations, Excel tables, text boxes, images, names (LibreOffice `lo`)."""
    def inside(rng: str) -> bool:
        r, c = xl_cell_to_rowcol(rng.split(":")[-1])
        return r < max_rows and c < max_cols
    for sh in exp["sheets"]:
        x, L = read.get(sh["name"], {}), lo.get(sh["name"], {})
        n = sh["name"]
        if x.get("state", sh["state"]) != sh["state"]:
            notes.append(f"「{n}」: trạng thái sheet {sh['state']} → {x['state']}.")
            sh["state"] = x["state"]
        want = sorted(m for m in sh["merged"] if inside(m))
        if "merged" in x and sorted(x["merged"]) != want:
            notes.append(f"「{n}」: vùng gộp khác: mất {sorted(set(want) - set(x['merged']))[:5]}, "
                         f"thêm {sorted(set(x['merged']) - set(want))[:5]}.")
            want = sorted(x["merged"])
        if len(want) != len(sh["merged"]):
            notes.append(f"「{n}」: mất {len(sh['merged']) - len(want)} vùng gộp ngoài giới hạn.")
        sh["merged"] = want
        for key in ("hidden_rows", "hidden_cols"):
            if key in x and sorted(x[key]) != sorted(sh[key]):
                notes.append(f"「{n}」: {key} {sh[key]} → {x[key]}.")
                sh[key] = x[key]
        if "comments" in x:
            got = x["comments"]
            for cm in sh["comments"]:
                if cm["addr"] not in got:
                    notes.append(f"「{n}」: mất comment ở {cm['addr']}.")
                elif got[cm["addr"]].strip() != cm["text"].strip():
                    notes.append(f"「{n}」: comment {cm['addr']} đọc lại thành {got[cm['addr']]!r}.")
                    cm["text_in_file"] = got[cm["addr"]]
            sh["comments"] = [cm for cm in sh["comments"] if cm["addr"] in got]
        if "hyperlinks" in x and len(x["hyperlinks"]) != len(sh["hyperlinks"]):
            notes.append(f"「{n}」: hyperlink {len(sh['hyperlinks'])} → {len(x['hyperlinks'])}.")
            sh["hyperlinks"] = [h for h in sh["hyperlinks"] if h["addr"] in x["hyperlinks"]]
        if L:
            if len(L["validations"]) != len(sh["validations"]):
                notes.append(f"「{n}」: data validation {len(sh['validations'])} → {len(L['validations'])}.")
                sh["validations"] = sh["validations"][:len(L["validations"])]
            if sh["excel_tables"] and not L["tables"]:
                notes.append(f"「{n}」: mất Excel Table {[t['name'] for t in sh['excel_tables']]} (vùng dữ liệu còn, "
                             "không còn tên bảng / dòng tổng kiểu Table / structured reference).")
                sh["excel_tables"] = []
            kept = [tb for tb in sh["textboxes"] if tb["text"][:20] in lo.get("_textbox_text", "")]
            if len(kept) != len(sh["textboxes"]):
                notes.append(f"「{n}」: mất {len(sh['textboxes']) - len(kept)} text box.")
                sh["textboxes"] = kept
    n_img = sum(len(s["images"]) for s in exp["sheets"])
    if lo and lo.get("_images", n_img) != n_img:
        notes.append(f"Ảnh: {n_img} → {lo['_images']}.")
        if lo["_images"] == 0:
            for s in exp["sheets"]:
                s["images"] = []
    names = read.get("_names") or lo.get("_names") or []
    src_names = [n["name"] for n in exp["named_ranges"]]
    missing = [n for n in src_names if n not in names]
    if missing:
        notes.append(f"Mất named range {missing}.")
        exp["named_ranges"] = [n for n in exp["named_ranges"] if n["name"] not in missing]
    added = sorted(set(names) - set(src_names))
    if added:
        notes.append(f"Tên do bộ ghi file tự thêm: {added}.")
        exp["names_added_by_writer"] = added


# ---- producers ----------------------------------------------------------------------------------------------------------

XLS_FILTER = "xls:MS Excel 97"
XLS_COMMON = [
    "BIFF8 (Excel 97–2003): tối đa 65.536 dòng × 256 cột (IV), 32.767 ký tự / ô; không có Excel Table (ListObject) và "
    "structured reference; hàm mới từ Excel 2007 (SUMIFS, IFERROR…) được lưu dưới tên add-in _xlfn.*.",
    "File do LibreOffice ghi (lưu thành 'MS Excel 97', không tính lại công thức trước khi ghi), KHÔNG phải Excel thật: "
    "Excel ghi .xls có thể khác (định dạng số, công thức dùng chung, giá trị lưu).",
    "Mọi giá trị và chữ hiển thị đã kiểm lại bằng cách đọc file .xls (xlrd, bản ghi BIFF) và LibreOffice tính lại.",
]


def make_xls(name: str, out: Path, tmp: Path, *, src_dir: Path = SRC, extra_notes: list[str] | None = None) -> dict:
    src = src_dir / f"{name}.xlsx"
    xls = out / f"{name}.xls"
    shutil.copy(lo_convert(src, XLS_FILTER, tmp, recalc=False), xls)
    js = src_dir / f"{name}.json"
    exp = copy.deepcopy(json.loads((js if js.exists() else src_dir / f"{name}.xlsx.json").read_text(encoding="utf-8")))
    for k in ("source_file", "format", "plan_days", "format_notes", "tool_notes"):
        exp.pop(k, None) if k != "tool_notes" else None
    read, lo = read_xls(xls), lo_struct(xls, tmp)
    notes = list(XLS_COMMON) + (extra_notes or [])
    adjust_cells(exp, read, xls_tokens(xls), lo, max_rows=65536, max_cols=256, notes=notes)
    adjust_structure(exp, read, lo, notes, max_rows=65536, max_cols=256)
    notes.append(kept_note(exp))
    return finish(exp, xls, fmt="xls (BIFF8, Excel 97–2003)", source_file=src.name, plan_days=["D2", "D3"],
                  format_notes=notes)


def make_wide_source(out: Path) -> dict:
    """A source that does not fit BIFF8: 300 day columns (past IV) and rows past 65,536 (sparse)."""
    import random
    from bench import make_excel_fake as mef
    b = mef.Book(out, "F1_店舗別日次売上_300列.xlsx", group="Structured", level=2, title="店舗別 日次売上（300日）",
                 description="Doanh thu ngày theo cửa hàng: 300 cột ngày (vượt cột IV của .xls), tổng dòng là công thức SUM "
                             "qua cả 300 cột; sheet thứ hai có dữ liệu thưa ở quanh dòng 65.536 và một ô tổng SUM tới dòng 70.000. "
                             "Dùng làm nguồn cho bản .xls để thấy phần bị cắt.",
                 route="DB",
                 features=["300 cột (> 256)", "dòng > 65.536", "SUM qua toàn bộ cột / dòng", "ngày làm header"],
                 tool_notes=["Bảng rất rộng: header là ngày (định dạng yyyy/mm/dd) ở dòng 2, mỗi cửa hàng một dòng; muốn vào DB phải chuyển thành dạng dài (cửa hàng, ngày, doanh thu).",
                             "Cột B 合計 = SUM(C:KP) của cùng dòng; dòng 7 là tổng theo ngày: không nhập như một cửa hàng.",
                             "Sheet 「大量行」 có dữ liệu ở dòng 65.530–65.545 và dòng 70.000: công cụ đọc theo khối liền có thể bỏ qua."])
    s = b.sheet("日次売上")
    s.v("A1", "店舗別 日次売上（2025年）", **mef.BOLD)
    days = [dt.date(2025, 1, 1) + dt.timedelta(days=i) for i in range(300)]
    s.row("A2", ["店舗", "合計"], **mef.HDR)
    for j, d in enumerate(days):
        s.v(xl_rowcol_to_cell(1, 2 + j), d, mef.DATE, **mef.HDR)
    last_col = xl_col_to_name(2 + len(days) - 1)
    rng = random.Random(11)
    shops = ["駅前店", "港北店", "山手店", "川沿店"]
    totals = [0] * len(days)
    for i, shop in enumerate(shops):
        r = 3 + i
        s.v(f"A{r}", shop)
        vals = [rng.randint(80, 400) * 100 for _ in days]
        for j, v in enumerate(vals):
            s.v(xl_rowcol_to_cell(r - 1, 2 + j), v, mef.INT)
            totals[j] += v
        s.f(f"B{r}", f"=SUM(C{r}:{last_col}{r})", sum(vals), mef.INT, f"{shop} 合計 = tổng 300 ngày")
    tr = 3 + len(shops)
    s.v(f"A{tr}", "日計")
    for j, v in enumerate(totals):
        col = xl_col_to_name(2 + j)
        s.f(f"{col}{tr}", f"=SUM({col}3:{col}{tr - 1})", v, mef.INT)
    s.f(f"B{tr}", f"=SUM(B3:B{tr - 1})", sum(totals), mef.INT, "tổng tất cả cửa hàng")
    s.table("T1", f"A2:{last_col}{tr - 1}", 1, ["店舗", "合計"] + [d.isoformat() for d in days], "日次売上", "DB",
            len(shops), f"dòng {tr} 日計 là tổng, không phải cửa hàng")
    s.region(f"A{tr}:{last_col}{tr}", "totals", "ignore", "tổng theo ngày (công thức)")
    t = b.sheet("大量行")
    t.row("A1", ["伝票番号", "金額"], **mef.HDR)
    rows = list(range(65530, 65546)) + [70000]
    amount = 0
    for r in rows:
        v = (r % 97) * 10 + 1000
        t.row(f"A{r}", [f"D{r:06d}", v], [None, mef.INT])
        amount += v
    t.v("D1", "合計")
    t.f("E1", "=SUM(B2:B70000)", amount, mef.INT, "tổng cột 金額 tới dòng 70.000")
    t.table("T1", "A1:B70000", 1, ["伝票番号", "金額"], "大量行", "DB", len(rows), "dữ liệu thưa: dòng 65.530–65.545 và 70.000")
    exp = b.close()
    js = out / "F1_店舗別日次売上_300列.json"
    exp = {**exp, "source_file": None, "format": "xlsx (xlsxwriter)", "plan_days": ["D2"],
           "format_notes": ["File nguồn mới (không có trong 16 file chính), chỉ để làm bản .xls vượt giới hạn BIFF8."]}
    exp["source_tool_notes"] = exp.pop("tool_notes")
    exp["tool_notes"] = probe(out / "F1_店舗別日次売上_300列.xlsx", exp)
    js.unlink()
    (out / "F1_店舗別日次売上_300列.xlsx.json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
    return exp


# ---- check ------------------------------------------------------------------------------------------------------------

def check_cells(path: Path, exp: dict, tmp: Path) -> tuple[list[str], int, dict]:
    """Every expected cell against LibreOffice's display after recalculation. Returns (problems, cells compared,
    counts of known LibreOffice-only differences)."""
    got_all = shown(path, tmp, recalc=True)
    problems, n, known = [], 0, {}
    single = len(exp["sheets"]) == 1 and "" in got_all
    for sh in exp["sheets"]:
        got = got_all.get("" if single else sh["name"], {})
        want = {}
        for c in sh["cells"]:
            want[c["addr"]] = c
        for addr, c in want.items():
            n += 1
            text = c.get("display_if_recalculated", c["display"])
            g = got.get(addr, "")
            if g == text:
                continue
            if c.get("number_format") == "built-in 58" and g == lo_58(c["value"]):
                known["built-in 58: LibreOffice thêm số 0 ở tháng / ngày"] = known.get("built-in 58: LibreOffice thêm số 0 ở tháng / ngày", 0) + 1
                continue
            if c.get("display_libreoffice") == g:
                known["bool lưu thành công thức: LibreOffice hiện 1/0"] = known.get("bool lưu thành công thức: LibreOffice hiện 1/0", 0) + 1
                continue
            problems.append(f"{path.name} {sh['name']}!{addr}: expected {text!r}, LibreOffice shows {g!r}")
        for addr in sorted(set(got) - set(want)):
            problems.append(f"{path.name} {sh['name']}!{addr}: not in expected, LibreOffice shows {got[addr]!r}")
    return problems, n, known


def check_structure(path: Path, exp: dict, tmp: Path) -> list[str]:
    """Structure re-read from the file against the expected JSON."""
    problems = []
    ext = path.suffix.lower()
    if ext == ".xls":
        read, lo = read_xls(path), lo_struct(path, tmp)
    elif ext in (".xlsx", ".xlsm"):
        read = lo = ooxml_struct(path)
    elif ext == ".ods":
        read = lo = lo_struct(path, tmp)
    else:
        return problems
    for sh in exp["sheets"]:
        x, L = read.get(sh["name"]), lo.get(sh["name"])
        if x is None:
            problems.append(f"{path.name}: sheet {sh['name']} missing")
            continue
        if x["state"] != sh["state"]:
            problems.append(f"{path.name} {sh['name']}: state {x['state']} != {sh['state']}")
        if sorted(x["merged"]) != sorted(sh["merged"]):
            problems.append(f"{path.name} {sh['name']}: merged ranges differ")
        if sorted(x["hidden_rows"]) != sorted(sh["hidden_rows"]):
            problems.append(f"{path.name} {sh['name']}: hidden rows {x['hidden_rows']} != {sh['hidden_rows']}")
        if sorted(x["hidden_cols"]) != sorted(sh["hidden_cols"]):
            problems.append(f"{path.name} {sh['name']}: hidden cols {x['hidden_cols']} != {sh['hidden_cols']}")
        if sorted(x["comments"]) != sorted(c["addr"] for c in sh["comments"]):
            problems.append(f"{path.name} {sh['name']}: comments {sorted(x['comments'])}")
        if len(L["validations"]) != len(sh["validations"]):
            problems.append(f"{path.name} {sh['name']}: validations {L['validations']}")
        if sorted(L["tables"]) != sorted(t["name"] for t in sh["excel_tables"]):
            problems.append(f"{path.name} {sh['name']}: Excel tables {L['tables']}")
        for tb in sh["textboxes"]:
            if tb["text"][:20] not in lo["_textbox_text"]:
                problems.append(f"{path.name} {sh['name']}: text box text not found")
    n_img = sum(len(s["images"]) for s in exp["sheets"])
    if lo["_images"] != n_img:
        problems.append(f"{path.name}: {lo['_images']} images, expected {n_img}")
    return problems


# ---- .xlsm with a VBA project ------------------------------------------------------------------------------------

UNO_VBA = r'''
import json, subprocess, sys, time, uno
from com.sun.star.beans import PropertyValue
from com.sun.star.script import ModuleInfo
def pv(n, v):
    p = PropertyValue(); p.Name = n; p.Value = v; return p
src, dst, prof, soffice, mods_json, pipe = sys.argv[1:7]
proc = subprocess.Popen([soffice, "--headless", "--invisible", "--norestore", "-env:UserInstallation=file://" + prof,
                         "--accept=pipe,name=%s;urp;" % pipe])
local = uno.getComponentContext()
resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
ctx = None
for _ in range(120):
    try:
        ctx = resolver.resolve("uno:pipe,name=%s;urp;StarOffice.ComponentContext" % pipe); break
    except Exception:
        time.sleep(0.5)
desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(src), "_blank", 0, (pv("Hidden", True),))
libs = doc.BasicLibraries
libs.VBACompatibilityMode = True
libs.ProjectName = "Standard"   # LibreOffice exports the library whose name is the VBA project name
lib = libs.getByName("Standard")
for m in json.load(open(mods_json, encoding="utf-8")):
    lib.insertByName(m["name"], m["source"])
    mi = ModuleInfo()
    mi.ModuleType = uno.getConstantByName("com.sun.star.script.ModuleType." + m["kind"])
    lib.insertModuleInfo(m["name"], mi)
doc.storeToURL(uno.systemPathToFileUrl(dst), (pv("FilterName", "Calc MS Excel 2007 VBA XML"),))
doc.close(True)
try:
    desktop.terminate()
except Exception:
    pass
proc.wait(timeout=60)
'''

VBA_MODULE1 = """Option Explicit

' Shipping fee (fake data). Same rules as sheet 2 (rules text) and the formulas of sheet 3,
' plus one rule that exists ONLY in this macro: weekend delivery adds 500 yen.
Public Function ShippingFee(region As String, weightKg As Double, amount As Long, _
                            cool As Boolean, island As Boolean, weekend As Boolean) As Variant
    Dim bounds As Variant, col As Long, i As Long, r As Variant, base As Long
    If weightKg > 20 Then
        ShippingFee = "QUOTE"          ' over 20 kg: individual quote
        Exit Function
    End If
    bounds = Array(2, 5, 10, 20)
    col = 0
    For i = 0 To 3
        If weightKg > bounds(i) Then col = i + 1
    Next i
    r = Application.Match(region, Worksheets(1).Range("A3:A8"), 0)
    If IsError(r) Then
        ShippingFee = CVErr(xlErrNA)
        Exit Function
    End If
    If amount >= 10000 Then
        base = 0                       ' 10,000 yen or more: free
    Else
        base = Worksheets(1).Cells(2 + r, 2 + col).Value
    End If
    ShippingFee = base + IIf(cool, 300, 0) + IIf(island, 1000, 0) + IIf(weekend, 500, 0)
End Function

Public Sub ShowRuleVersion()
    MsgBox "Shipping rules v2 (effective 2025-04-01)"
End Sub
"""


def lo_python() -> str:
    return str(Path(soffice()).parent / "python")


def make_vba_bin(src: Path, modules: list[dict], tmp: Path) -> bytes:
    """vbaProject.bin written by LibreOffice (VBA export of a Basic library in VBA compatibility mode)."""
    work = tmp / "vba"
    work.mkdir(exist_ok=True)
    shutil.copy(src, work / "book.xlsx")
    (work / "uno_vba.py").write_text(UNO_VBA, encoding="utf-8")
    (work / "mods.json").write_text(json.dumps(modules, ensure_ascii=False), encoding="utf-8")
    prof = _profile(tmp, False)
    r = subprocess.run([lo_python(), str(work / "uno_vba.py"), str(work / "book.xlsx"), str(work / "book.xlsm"),
                        str(prof), soffice(), str(work / "mods.json"), f"fakevba{os.getpid()}"],
                       env=LO_ENV, capture_output=True, text=True, timeout=300)
    if not (work / "book.xlsm").exists():
        raise RuntimeError(f"LibreOffice VBA export failed: {r.stdout} {r.stderr}")
    with zipfile.ZipFile(work / "book.xlsm") as z:
        return z.read("xl/vbaProject.bin")


def make_xlsm(name: str, out: Path, tmp: Path) -> dict:
    """The main file rebuilt by its own builder (same xlsxwriter cells), saved as .xlsm with a VBA project."""
    from bench import make_excel_fake as mef
    sheets = [s["name"] for s in load_src(name)["sheets"]]
    modules = ([{"name": "ThisWorkbook", "kind": "DOCUMENT", "source": ""}]
               + [{"name": f"Sheet{i + 1}", "kind": "DOCUMENT", "source": ""} for i in range(len(sheets))]
               + [{"name": "Module1", "kind": "NORMAL", "source": VBA_MODULE1}])
    vba = make_vba_bin(SRC / f"{name}.xlsx", modules, tmp)
    (tmp / "vbaProject.bin").write_bytes(vba)
    build = next(b for b in mef.BUILDERS if name.lower().startswith(b.__name__))
    orig_close = mef.Book.close
    target = out / f"{name}.xlsm"

    def close(self):
        self.wb.filename = str(target)
        self.wb.add_vba_project(str(tmp / "vbaProject.bin"))
        self.path = tmp / "unused.xlsx"  # the builder's JSON goes to tmp; ours is written below
        return orig_close(self)
    mef.Book.close = close
    try:
        bdir = tmp / "build"
        bdir.mkdir(exist_ok=True)
        build(bdir, tmp)
    finally:
        mef.Book.close = orig_close
    exp = copy.deepcopy(load_src(name))
    with zipfile.ZipFile(target) as z:
        mods = vba_modules(z.read("xl/vbaProject.bin"))
        wbxml = z.read("xl/workbook.xml").decode("utf-8")
    exp["vba_modules"] = [{"name": m["name"], "type": m["type"], "source": m["source"]} for m in mods]
    exp["regions"] = exp["regions"] + [{"sheet": None, "range": "VBA Module1.ShippingFee", "kind": "vba_macro",
                                        "route": "Rules",
                                        "note": "quy tắc 'giao cuối tuần +500 yên' CHỈ có trong macro; các quy tắc khác trùng với sheet ルール / 計算例"}]
    notes = [
        "Cùng nội dung ô với file gốc (dựng lại bằng chính hàm builder và xlsxwriter), thêm xl/vbaProject.bin.",
        "vbaProject.bin do LibreOffice ghi (chế độ tương thích VBA, xuất module Basic thành VBA), sau đó gắn vào file bằng "
        "xlsxwriter add_vba_project; KHÔNG phải Excel ghi. Chưa mở được bằng Excel thật để kiểm macro chạy.",
        "Module: ThisWorkbook, Sheet1–Sheet3 (module tài liệu, rỗng) và Module1 (hàm ShippingFee, Sub ShowRuleVersion). "
        "Mã nguồn đọc lại từ file (giải nén MS-OVBA) nằm ở `vba_modules`.",
        "Macro chứa một quy tắc không có ở chỗ nào khác (giao cuối tuần +500 yên): công cụ chỉ đọc ô sẽ không thấy.",
        "Hạn chế của bộ ghi LibreOffice đã thấy: ghi code page 0 trong dir stream (Excel thường ghi 932 / 1252); chữ không phải "
        "ASCII trong mã nguồn bị hỏng (chỉ giữ byte thấp), nên mã nguồn ở đây chỉ dùng ASCII; dòng 'Option VBASupport 1' bị bỏ; "
        "module tài liệu ThisWorkbook dùng VB_Base của worksheet (0{00020820-…}).",
        "Không ô nào gọi ShippingFee: giá trị và công thức của ô không đổi so với file gốc.",
    ]
    if 'codeName="ThisWorkbook"' in wbxml:
        notes.append("workbook.xml có codeName=\"ThisWorkbook\" (xlsxwriter đặt khi gắn VBA).")
    exp = finish(exp, target, fmt="xlsm (xlsx + VBA)", source_file=f"{name}.xlsx", plan_days=["D2", "D3"],
                 format_notes=notes)
    wb = openpyxl.load_workbook(target, keep_vba=True)
    va = wb.vba_archive.namelist() if wb.vba_archive else []
    if wb.vba_archive:
        wb.vba_archive.close()
    exp["tool_notes"].append(f"openpyxl keep_vba=True: giữ phần VBA để ghi lại ({'xl/vbaProject.bin' in va}), "
                             "nhưng không đọc / giải mã mã nguồn macro; keep_vba=False sẽ bỏ macro khi lưu.")
    exp["tool_notes"].append("pandas / python-calamine: chỉ đọc ô, không có API đọc macro. Muốn lấy mã nguồn cần đọc "
                             "xl/vbaProject.bin (OLE + nén MS-OVBA), vd oletools/olevba hoặc hàm vba_modules() trong script này.")
    target.with_name(target.name + ".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
    return exp


def as_read(st: dict) -> dict:
    """ooxml_struct() result in the shape of read_xls(): cells {addr: (type, value, number format)}."""
    res = {k: v for k, v in st.items() if k.startswith("_")}
    for name in st["_sheets"]:
        sh = dict(st[name])
        sh["cells"] = {a: (k, v, nf) for a, (f, v, nf, k) in st[name]["cells"].items() if k != "empty"}
        sh["hyperlinks"] = None
        res[name] = {k: v for k, v in sh.items() if v is not None}
    return res


def xml_profile(path: Path) -> dict:
    """Package-level facts that differ between writers."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        def rd(n):
            return z.read(n).decode("utf-8") if n in names else ""
        sheets = " ".join(rd(n) for n in names if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
        styles, sst, app = rd("xl/styles.xml"), rd("xl/sharedStrings.xml"), rd("docProps/app.xml")
        cellxfs = re.search(r'<cellXfs count="(\d+)"', styles)
        numfmts = re.findall(r'<numFmt numFmtId="(\d+)" formatCode="([^"]*)"', styles)
        return {
            "parts": sorted(names),
            "application": (re.search(r"<Application>([^<]*)</Application>", app) or [None, None])[1],
            "cellXfs": int(cellxfs[1]) if cellxfs else None,
            "custom_number_formats": [f"{i}: {html.unescape(c)}" for i, c in numfmts],
            "shared_strings": len(re.findall(r"<si>", sst)),
            "inline_strings": sheets.count('t="inlineStr"'),
            "calcChain": "xl/calcChain.xml" in names,
            "formulas": len(re.findall(r"<f[ >]", sheets)),
            "shared_formulas": len(re.findall(r'<f[^>]*t="shared"', sheets)),
            "array_formulas": len(re.findall(r'<f[^>]*t="array"', sheets)),
            "formulas_with_cached_value": len(re.findall(r"</f><v>", sheets)),
            "table_parts": [n for n in names if n.startswith("xl/tables/")],
            "fullCalcOnLoad": 'fullCalcOnLoad="1"' in rd("xl/workbook.xml"),
            "drawing_parts": [n for n in names if n.startswith("xl/drawings/") and n.endswith(".xml")],
        }


def make_lo_roundtrip(name: str, out: Path, tmp: Path) -> dict:
    """The main file opened and saved again as .xlsx by LibreOffice: a file 'written by an office suite'."""
    src = SRC / f"{name}.xlsx"
    target = out / f"{name}_lo-roundtrip.xlsx"
    shutil.copy(lo_convert(src, "xlsx:Calc MS Excel 2007 XML", tmp, recalc=False), target)
    st = ooxml_struct(target)
    exp = copy.deepcopy(load_src(name))
    a, b = xml_profile(src), xml_profile(target)
    notes = ["Mở file gốc (xlsxwriter) bằng LibreOffice rồi lưu lại thành .xlsx ('Calc MS Excel 2007 XML'), không tính lại. "
             "Gần với 'file do một bộ office ghi', nhưng KHÔNG giống Excel thật (Excel ghi styles, calcChain, công thức dùng chung theo cách riêng)."]
    for k in ("application", "cellXfs", "shared_strings", "inline_strings", "calcChain", "formulas", "shared_formulas",
              "array_formulas", "formulas_with_cached_value", "table_parts", "fullCalcOnLoad"):
        if a[k] != b[k]:
            notes.append(f"{k}: xlsxwriter {a[k]!r} → LibreOffice {b[k]!r}.")
    same = [f"{k}={a[k]!r}" for k in ("calcChain", "shared_formulas", "array_formulas", "inline_strings", "table_parts",
                                      "drawing_parts") if a[k] == b[k]]
    notes.append("Không đổi: " + ", ".join(same) + ".")
    added = sorted(set(b["parts"]) - set(a["parts"]))
    gone = sorted(set(a["parts"]) - set(b["parts"]))
    if added or gone:
        notes.append(f"Phần trong gói: thêm {added}; bỏ {gone}.")
    if a["custom_number_formats"] != b["custom_number_formats"]:
        notes.append(f"Định dạng số tự khai báo: {a['custom_number_formats']} → {b['custom_number_formats']}.")
    adjust_cells(exp, as_read(st), None, st, max_rows=1048576, max_cols=16384, notes=notes)
    adjust_structure(exp, as_read(st), st, notes, max_rows=1048576, max_cols=16384)
    notes.append(kept_note(exp))
    return finish(exp, target, fmt="xlsx (LibreOffice lưu lại)", source_file=src.name, plan_days=["D2", "D3"],
                  format_notes=notes, extra={"xml_profile": {"source_xlsxwriter": {k: v for k, v in a.items() if k != "parts"},
                                                             "libreoffice": {k: v for k, v in b.items() if k != "parts"}}})


# ---- not producible here ------------------------------------------------------------------------------------------

NOT_PRODUCED = [
    {"format": "xlsb (Excel Binary Workbook)",
     "reason": "Không có công cụ nào ở đây GHI được .xlsb: LibreOffice 26.2 chỉ có bộ lọc nhập 'Calc MS Excel 2007 Binary' "
               "(--convert-to xlsb báo 'no export filter'; chỉ định thẳng bộ lọc thì lỗi lưu 0x81a); openpyxl, xlsxwriter "
               "không hỗ trợ; pyxlsb / python-calamine chỉ đọc.",
     "needed": "Excel thật (Windows / Mac: Lưu thành 'Excel Binary Workbook') để lưu vài file chính thành .xlsb, rồi đo "
               "python-calamine (đọc được xlsb) và pandas engine='calamine' / 'pyxlsb'. Thư viện thương mại (Aspose.Cells) "
               "cũng ghi được nhưng không dùng ở đây."},
    {"format": "xls / xlsx do Excel thật ghi",
     "reason": "Mọi file ở đây do xlsxwriter hoặc LibreOffice ghi. Excel ghi khác: calcChain, công thức dùng chung, styles, "
               "định dạng 58 giữ nguyên số dựng sẵn, bool là kiểu riêng trong .xls.",
     "needed": "Mở các file chính bằng Excel, lưu lại (.xlsx, .xls, .xlsm) để có bản 'Excel ghi' thật."},
]


# ---- index, README, check, main -------------------------------------------------------------------------------------

XLS_FILES = ["A3_コーヒーマシンお手入れガイド", "B2_顧客リスト", "B4_アパレル在庫表", "C4_空調保守見積書_方眼紙",
             "D3_学習塾料金と割引", "D4_家具製作見積ルールブック"]
F1_NOTE = ("Công thức 合計 =SUM(C3:KP3) … bị LibreOffice ghi vào .xls với chỉ số cột cắt còn 8 bit (cột 302 'KP' → 46 'AT'): "
           "đọc lại thành =SUM(C3:AT3). Giá trị đã lưu vẫn là tổng 300 ngày, tính lại chỉ ra tổng 44 ngày, không có báo lỗi. "
           "=SUM(B2:B70000) thành =SUM(#REF!). Đây là hành vi của bộ ghi LibreOffice; Excel lưu .xls sẽ cảnh báo mất dữ liệu.")


def build_all(out: Path) -> list[dict]:
    exps = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for n in XLS_FILES:
            exps.append(make_xls(n, out, tmp))
        exps.append(make_wide_source(out))
        exps.append(make_xls("F1_店舗別日次売上_300列", out, tmp, src_dir=out, extra_notes=[F1_NOTE]))
        exps.append(make_xlsm("D2_配送料ルール", out, tmp))
        exps.append(make_lo_roundtrip("B4_アパレル在庫表", out, tmp))
        exps.append(make_lo_roundtrip("C4_空調保守見積書_方眼紙", out, tmp))
    return exps


def write_index(out: Path, exps: list[dict]) -> None:
    rows = [{"file": e["file"], "format": e["format"], "source_file": e["source_file"], "plan_days": e["plan_days"],
             "group": e.get("group"), "level": e.get("level"), "format_notes": e["format_notes"]} for e in exps]
    (out / "index.json").write_text(json.dumps({"files": rows, "not_produced": NOT_PRODUCED}, ensure_ascii=False,
                                               indent=1), encoding="utf-8")
    lines = ["# Bộ Excel giả: các định dạng file (D2 / D3)", "",
             "Sinh bằng `bench/make_excel_fake_formats.py` từ 16 file chính ở `data/excel_fake/core/` (`bench/make_excel_fake.py`). "
             "**Dev**: do agent phát triển tạo, dữ liệu bịa. Mỗi file có đáp án `<tên file đầy đủ>.json` "
             "(vd `B2_顧客リスト.xls.json`): là bản sao đáp án của file nguồn, đã chỉnh theo những gì định dạng này thật sự giữ "
             "(đọc lại file để xác nhận, không suy đoán), cộng thêm `source_file`, `format`, `plan_days`, `format_notes`, "
             "`tool_notes` (hành vi QUAN SÁT ĐƯỢC của openpyxl, pandas, python-calamine, xlrd trên chính file đó) và "
             "`source_tool_notes` (ghi chú của file nguồn).", "",
             "Lưu ý: file .xls / .xlsx 'lưu lại' do **LibreOffice** ghi, không phải Excel thật.", "",
             "Không làm (ngoài kế hoạch 10 ngày): file có mật khẩu, CSV, .ods.", "",
             "Chạy: `.venv/bin/python -m bench.make_excel_fake_formats data/excel_fake/formats --check`", "",
             "## Danh sách file", "", "| File | Định dạng | Nguồn | Ngày | Mất / đổi so với nguồn (đã kiểm) |",
             "|---|---|---|---|---|"]
    for e in exps:
        key = [n for n in e["format_notes"] if not n.startswith(("BIFF8 (Excel", "File do LibreOffice ghi", "Mọi giá trị và chữ"))]
        lines.append(f"| `{e['file']}` | {e['format']} | {e['source_file'] or '—'} | {', '.join(e['plan_days'])} | "
                     f"{' '.join(key[:3]).replace('|', '/')[:420]} |")
    lines += ["", "## Định dạng chưa làm được", ""]
    for g in NOT_PRODUCED:
        lines += [f"- **{g['format']}**: {g['reason']} Cần: {g['needed']}"]
    lines += ["", "## Chi tiết từng file", ""]
    for e in exps:
        lines += [f"### {e['file']} ({e['format']})", "", "Định dạng làm mất / đổi:", ""] + \
                 [f"- {n}" for n in e["format_notes"]] + ["", "Công cụ (quan sát khi sinh file):", ""] + \
                 [f"- {n}" for n in e["tool_notes"]] + [""]
    lines += ["## Trường thêm trong file đáp án", "",
              "- Mọi file: `source_file`, `format`, `plan_days`, `format_notes`, `tool_notes`, `source_tool_notes`.",
              "- Ô (`sheets[].cells[]`): `format_change` (định dạng đã đổi gì ở ô này), `formula_in_file` (công thức như đọc lại "
              "từ file khi khác gốc), `value_if_recalculated` / `display_if_recalculated` (kết quả khi tính lại nếu khác giá trị "
              "đã lưu), `display_libreoffice` (LibreOffice hiện khác Excel), `read_back` (giá trị đọc lại khác).",
              "- `.xlsm`: `vba_modules[]` (tên, loại, mã nguồn đọc lại từ vbaProject.bin).",
              "- `.xlsx` LibreOffice lưu lại: `xml_profile` (so sánh gói XML với bản xlsxwriter).",
              "- `names_added_by_writer`: tên do bộ ghi tự thêm (Print_Area, _FilterDatabase, _xlfn.*).", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8")


def check(out: Path) -> list[str]:
    problems = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        for js in sorted(out.glob("*.json")):
            if js.name == "index.json":
                continue
            exp = json.loads(js.read_text(encoding="utf-8"))
            f = js.with_name(js.name[:-len(".json")])
            if not f.exists():
                problems.append(f"{f.name}: file missing")
                continue
            p, n, known = check_cells(f, exp, tmp)
            p += check_structure(f, exp, tmp)
            if "vba_modules" in exp:
                with zipfile.ZipFile(f) as z:
                    got = [{"name": m["name"], "type": m["type"], "source": m["source"]}
                           for m in vba_modules(z.read("xl/vbaProject.bin"))]
                if got != exp["vba_modules"]:
                    p.append(f"{f.name}: VBA modules differ")
            print(f"{f.name}: {n} cells compared with LibreOffice (recalculated), {len(p)} problems"
                  + (f"; known LibreOffice-only differences {known}" if known else ""))
            problems += p
    return problems


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else SRC.parent / "formats"
    out.mkdir(parents=True, exist_ok=True)
    if "--check-only" not in args:
        exps = build_all(out)
        write_index(out, exps)
        print(f"{len(exps)} files -> {out}")
    if "--check" in args or "--check-only" in args:
        problems = check(out)
        print("\n".join(problems) or "check: every file re-read; cells as shown by LibreOffice (recalculated) and structure match")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
