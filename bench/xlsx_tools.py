"""Run the off-the-shelf Excel readers on .xlsx files and keep what each one writes, untouched, for the
/days screen (D2, D3): out/ui/xlsx_tools/<file stem>/<tool>.<ext> plus meta.json (versions, time, errors, counts).

Tools (none of them is ours; no LLM):
    sheet           xlsx2html: the sheet drawn as an HTML table (merges, colours), to look at the file itself
    openpyxl        a plain dump of every cell: cached value, formula, number format; merged ranges, print area
    pandas_openpyxl pandas.read_excel(header=None, engine="openpyxl"): each sheet as the DataFrame pandas gives
    pandas_calamine pandas.read_excel(header=None, engine="calamine"): the same through python-calamine
    calamine        python-calamine: each sheet's rows (to_python, empty area kept), merged ranges, visibility
    exstruct_light  ExStruct, mode light: cells by row, text boxes, print areas, table candidates
    exstruct_lo     ExStruct, mode libreoffice: the same plus merged ranges (needs LibreOffice)
    docling         docling, default options: Markdown and HTML
    docling_tuned   docling, gap_tolerance=1 and singletons as text: Markdown and HTML
    unstructured    unstructured partition_xlsx(find_subtable=True): Table / Title / Text elements
    markitdown      markitdown: Markdown
    crosscheck      is what ExStruct wrote right? Every cell of exstruct_lo.json against python-calamine (an
                    independent Rust parser), against LibreOffice's own CSV export of the values as shown, and,
                    when a folder of PDFs printed from the same quotes is given (--pdfs, default
                    ~/Downloads/estimate10_src), against the text layer of the PDF that shares the most numbers
                    with the sheet. A difference is reported, never fixed. Runs after exstruct_lo.

The third-party packages are not in .venv: each tool runs in its own process with its own folder on the path
(out/xlsx_tools_pkgs/<name>, installed with pip install --target), so their pins do not clash with ours.
LibreOffice is the official build unpacked (not installed) under out/xlsx_tools_pkgs/libreoffice.

    .venv/bin/python -m bench.xlsx_tools [files or folders ...] [--only tool,tool] [--pdfs folder]
    (default folder: ~/Downloads/estimate10_xlsx)
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "ui" / "xlsx_tools"
PKGS = ROOT / "out" / "xlsx_tools_pkgs"
DEFAULT_IN = Path.home() / "Downloads" / "estimate10_xlsx"

# tool -> (package folder put on the path, files it writes)
TOOLS = {
    "sheet": ("unstructured", ["sheet.html"]),  # xlsx2html was installed in the same folder
    "openpyxl": (None, ["openpyxl.json"]),
    "pandas_openpyxl": (None, ["pandas_openpyxl.json"]),
    "pandas_calamine": ("calamine", ["pandas_calamine.json"]),
    "calamine": ("calamine", ["calamine.json"]),
    "calamine_default": ("calamine", ["calamine_default.json"]),  # to_python() as called by default: empty top / left area dropped
    "exstruct_light": ("exstruct", ["exstruct_light.json"]),
    "exstruct_lo": ("exstruct", ["exstruct_lo.json"]),
    "docling": ("docling", ["docling.md", "docling.html"]),
    "docling_tuned": ("docling", ["docling_tuned.md", "docling_tuned.html"]),
    "unstructured": ("unstructured", ["unstructured.json"]),
    "markitdown": ("markitdown", ["markitdown.md"]),
    "crosscheck": ("calamine", ["crosscheck.json"]),
}
VERSIONS = {"sheet": "xlsx2html", "openpyxl": "openpyxl", "pandas_openpyxl": "pandas", "pandas_calamine": "pandas",
            "calamine": "python-calamine", "calamine_default": "python-calamine", "exstruct_light": "exstruct", "exstruct_lo": "exstruct",
            "docling": "docling", "docling_tuned": "docling", "unstructured": "unstructured", "markitdown": "markitdown",
            "crosscheck": "python-calamine"}
DEFAULT_PDFS = Path.home() / "Downloads" / "estimate10_src"
# Excel date serials for 2000-01-01 .. 2099-12-31, the same range as ingest's: a number cell in this range is also
# looked for in the PDF as the date it would be (a Japanese built-in date format can reach readers as "General")
SERIAL_MIN, SERIAL_MAX = 36526, 73050


PDFS: Path | None = DEFAULT_PDFS if DEFAULT_PDFS.is_dir() else None


def soffice() -> Path | None:
    found = sorted(PKGS.glob("libreoffice/opt/*/program/soffice"))
    return found[-1] if found else None


# ---- worker side: runs inside the tool's own process -------------------------------------------------------

def last_row(path: str) -> int:
    import openpyxl
    ws = openpyxl.load_workbook(path, data_only=True).worksheets[0]
    return max((c.row for row in ws.iter_rows() for c in row if c.value is not None), default=1)


def work(tool: str, src: str, out: Path) -> dict:
    """Write the tool's output files into `out`; return counts for meta.json."""
    if tool == "sheet":
        from xlsx2html import xlsx2html
        xlsx2html(src, str(out / "sheet.html"))
        # the drawing has every row of the used range; rows under the last filled one are cut so the page stays light
        html = (out / "sheet.html").read_text(encoding="utf-8")
        keep = last_row(src) + 2
        parts = re.split(r"(?=<tr[ >])", html)
        if len(parts) - 1 > keep:
            tail = parts[-1]
            html = "".join(parts[:keep + 1]) + (tail[tail.find("</table>"):] if "</table>" in tail else "</table>")
            (out / "sheet.html").write_text(html, encoding="utf-8")
            return {"rows_kept": keep, "rows_total": len(parts) - 1}
        return {}
    if tool == "openpyxl":
        import openpyxl
        wf, wv = openpyxl.load_workbook(src), openpyxl.load_workbook(src, data_only=True)
        sheets = []
        for ws in wf.worksheets:
            vs = wv[ws.title]
            cells = []
            for row in vs.iter_rows():
                for c in row:
                    fv = ws[c.coordinate].value
                    if c.value is None and fv is None:
                        continue
                    d = {"cell": c.coordinate, "value": c.value.isoformat() if hasattr(c.value, "isoformat") else c.value}
                    if isinstance(fv, str) and fv.startswith("="):
                        d["formula"] = fv
                    if c.number_format != "General":
                        d["format"] = c.number_format
                    cells.append(d)
            sheets.append({"sheet": ws.title, "state": ws.sheet_state, "print_area": ws.print_area,
                           "merged": [str(m) for m in ws.merged_cells.ranges], "cells": cells})
        (out / "openpyxl.json").write_text(json.dumps({"sheets": sheets}, ensure_ascii=False, default=str), encoding="utf-8")
        return {"cells": sum(len(s["cells"]) for s in sheets),
                "formulas": sum(1 for s in sheets for c in s["cells"] if "formula" in c),
                "merged": sum(len(s["merged"]) for s in sheets)}
    if tool in ("pandas_openpyxl", "pandas_calamine"):
        import pandas as pd
        dfs = pd.read_excel(src, sheet_name=None, header=None, engine=tool.split("_")[1])
        sheets = [{"sheet": name, "shape": list(df.shape), "dtypes": [str(t) for t in df.dtypes],
                   "rows": [[_plain(v) for v in row] for row in df.itertuples(index=False)]} for name, df in dfs.items()]
        (out / f"{tool}.json").write_text(json.dumps({"sheets": sheets}, ensure_ascii=False, default=str), encoding="utf-8")
        vals = [v for sh in sheets for row in sh["rows"] for v in row if v is not None]
        return {"sheets": len(sheets), "shape": [sh["shape"] for sh in sheets], "cells": len(vals),
                "numbers": sum(1 for v in vals if isinstance(v, (int, float))), "dates": sum(1 for v in vals if isinstance(v, str) and v.startswith("date:"))}
    if tool == "calamine":
        from python_calamine import CalamineWorkbook
        from openpyxl.utils import get_column_letter
        wb = CalamineWorkbook.from_path(src)
        meta = {m.name: str(m.visible) for m in wb.sheets_metadata}
        sheets = []
        for name in wb.sheet_names:
            sh = wb.get_sheet_by_name(name)
            a1 = lambda rc: f"{get_column_letter(rc[1] + 1)}{rc[0] + 1}"
            merged = [f"{a1(m[0])}:{a1(m[1])}" for m in (sh.merged_cell_ranges or [])]
            sheets.append({"sheet": name, "visible": meta.get(name), "merged": merged,
                           "rows": [[_plain(v) for v in row] for row in sh.to_python(skip_empty_area=False)]})
        (out / "calamine.json").write_text(json.dumps({"sheets": sheets}, ensure_ascii=False, default=str), encoding="utf-8")
        vals = [v for sh in sheets for row in sh["rows"] for v in row if v is not None]
        return {"sheets": len(sheets), "cells": len(vals), "merged": sum(len(sh["merged"]) for sh in sheets),
                "dates": sum(1 for v in vals if isinstance(v, str) and v.startswith("date:"))}
    if tool == "calamine_default":
        from python_calamine import CalamineWorkbook
        wb = CalamineWorkbook.from_path(src)
        # start: (row, col) of the first cell calamine keeps, 0-based; rows[0][0] is that cell, not A1
        sheets = [{"sheet": name, "start": list(sh.start), "rows": [[_plain(v) for v in row] for row in sh.to_python()]}
                  for name in wb.sheet_names for sh in [wb.get_sheet_by_name(name)]]
        (out / "calamine_default.json").write_text(json.dumps({"sheets": sheets}, ensure_ascii=False, default=str), encoding="utf-8")
        vals = [v for sh in sheets for row in sh["rows"] for v in row if v is not None]
        return {"sheets": len(sheets), "cells": len(vals), "shifted": [sh["sheet"] for sh in sheets if any(sh["start"])]}
    if tool in ("exstruct_light", "exstruct_lo"):
        # the engine rather than the CLI, to also ask for formulas_map (the CLI turns it on only in verbose mode,
        # which needs Excel on Windows)
        from exstruct import export
        from exstruct.engine import ExStructEngine, StructOptions
        mode = "light" if tool == "exstruct_light" else "libreoffice"
        wb = ExStructEngine(options=StructOptions(mode=mode, include_formulas_map=True, alpha_col=True)).extract(src, mode=mode)
        export(wb, out / f"{tool}.json", pretty=True)
        sheets = json.loads((out / f"{tool}.json").read_text(encoding="utf-8"))["sheets"].values()
        return {"cells": sum(len(r["c"]) for sh in sheets for r in sh["rows"]),
                "table_candidates": [t for sh in sheets for t in sh.get("table_candidates", [])],
                "shapes": sum(len(sh.get("shapes", [])) for sh in sheets),
                "merged": sum(len(sh.get("merged_ranges", [])) for sh in sheets),
                "formulas": sum(len(cells) for sh in sheets for cells in (sh.get("formulas_map") or {}).values())}
    if tool in ("docling", "docling_tuned"):
        from docling.datamodel.backend_options import MsExcelBackendOptions
        from docling.datamodel.base_models import InputFormat
        from docling.document_converter import DocumentConverter, ExcelFormatOption
        opts = MsExcelBackendOptions() if tool == "docling" else MsExcelBackendOptions(gap_tolerance=1, treat_singleton_as_text=True)
        doc = DocumentConverter(format_options={InputFormat.XLSX: ExcelFormatOption(backend_options=opts)}).convert(src).document
        (out / f"{tool}.md").write_text(doc.export_to_markdown(), encoding="utf-8")
        (out / f"{tool}.html").write_text(doc.export_to_html(), encoding="utf-8")
        return {"tables": len(doc.tables), "shapes": [[t.data.num_rows, t.data.num_cols] for t in doc.tables], "texts": len(doc.texts)}
    if tool == "unstructured":
        from unstructured.partition.xlsx import partition_xlsx
        els = partition_xlsx(filename=src, find_subtable=True, include_header=False)
        rows = [{"type": e.category, "text": e.text, "html": e.metadata.text_as_html} for e in els]
        (out / "unstructured.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        return dict(Counter(r["type"] for r in rows))
    if tool == "markitdown":
        from markitdown import MarkItDown
        md = MarkItDown().convert(src).text_content
        (out / "markitdown.md").write_text(md, encoding="utf-8")
        return {"tables": len(re.findall(r"^\|(\s*:?-{3,}:?\s*\|)+\s*$", md, flags=re.M))}
    if tool == "crosscheck":
        return crosscheck(src, out)
    raise ValueError(tool)


def _plain(v):
    """A cell as JSON: numbers and text as they are, a date or time as 'date:<ISO>' so it stays apart from text,
    empty (None, '', NaN) as null."""
    if v is None or v == "" or (isinstance(v, float) and v != v):
        return None
    if hasattr(v, "isoformat"):
        return "date:" + v.isoformat()
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            return _plain(v.item())
        except Exception:
            return str(v)
    if isinstance(v, (int, float, str, bool)):
        return v
    return str(v)


# ---- crosscheck ---------------------------------------------------------------------------------------------

def _dec(v):
    from decimal import Decimal, InvalidOperation
    if v is None or isinstance(v, bool):
        return None
    try:
        return Decimal(re.sub(r"[,¥￥\\\s]", "", str(v)))
    except InvalidOperation:
        return None


def _norm(s) -> str:
    import unicodedata
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s)))


def _as_date(v):
    """The date a value stands for: a datetime / ISO string, or a whole number in the serial range."""
    if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v):
        return dt.date.fromisoformat(v[:10])
    if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer() and SERIAL_MIN <= v <= SERIAL_MAX:
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(v))
    return None


def _date_shown(d: dt.date, shown: str) -> bool:
    """Does a text show this date? Numbers year, month, day in it, or the English month name LibreOffice may use."""
    nums = [int(n) for n in re.findall(r"\d+", shown)]
    month_name = d.strftime("%B") in shown or d.strftime("%b") in shown
    return d.year in nums and d.day in nums and (d.month in nums or month_name)


def _same(e, other) -> bool:
    """ExStruct's value against another reader's value or shown text."""
    if other is None:
        return False
    de = _as_date(e) if not isinstance(e, (int, float)) or isinstance(e, bool) else None
    if de:
        do = _as_date(other)
        return do == de if do else _date_shown(de, str(other))
    if isinstance(e, (int, float)) and not isinstance(e, bool):
        if isinstance(other, (dt.date, dt.datetime)):
            return False  # a date shown as a plain number by ExStruct
        o = _dec(other)
        if o is None:
            return False
        places = len(str(other).split(".")[1]) if "." in str(other) else 0  # round to what the other one shows
        return _dec(e).quantize(_dec(1).scaleb(-places)) == o.quantize(_dec(1).scaleb(-places))
    return _norm(e) == _norm(other)


def _pdf_text(path: Path) -> tuple[str, set[str]]:
    import unicodedata
    import pdfplumber
    with pdfplumber.open(path) as d:
        raw = unicodedata.normalize("NFKC", "\n".join(p.extract_text() or "" for p in d.pages))
    return _norm(raw), set(re.findall(r"\d+", raw.replace(",", "")))  # numbers split on spaces before joining


def crosscheck(src: str, out: Path) -> dict:
    import csv
    import tempfile
    from openpyxl.utils import column_index_from_string, get_column_letter
    from python_calamine import CalamineWorkbook
    ex_path = out / "exstruct_lo.json"
    if not ex_path.exists():
        raise RuntimeError("exstruct_lo.json is missing: run exstruct_lo first")
    sheet = list(json.loads(ex_path.read_text(encoding="utf-8"))["sheets"].values())[0]
    ex = {(r["r"], column_index_from_string(c)): v for r in sheet["rows"] for c, v in r["c"].items()}
    pa = (sheet.get("print_areas") or [None])[0]

    cal = {}
    rows = CalamineWorkbook.from_path(src).get_sheet_by_index(0).to_python(skip_empty_area=False)
    for ri, row in enumerate(rows, 1):
        for ci, v in enumerate(row, 1):
            if v not in ("", None):
                cal[(ri, ci)] = v.isoformat() if isinstance(v, (dt.date, dt.datetime)) else v

    lo = {}
    so = os.environ.get("XLSX_SOFFICE")
    if so:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run([so, "--headless", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to",
                            "csv:Text - txt - csv (StarCalc):44,34,76,1,,0,false,true,true", "--outdir", tmp, src],
                           capture_output=True, timeout=300, check=True)
            with open(Path(tmp) / (Path(src).stem + ".csv"), encoding="utf-8") as f:
                for ri, row in enumerate(csv.reader(f), 1):
                    for ci, v in enumerate(row, 1):
                        if v.strip():
                            lo[(ri, ci)] = v

    pdf = None
    pdfs = Path(os.environ.get("XLSX_PDFS", ""))
    if os.environ.get("XLSX_PDFS") and pdfs.is_dir():
        want = {str(int(_dec(v))) for v in ex.values() if isinstance(v, (int, float)) and not isinstance(v, bool) and _dec(v)}
        best = None
        for p in sorted(pdfs.glob("*.pdf")):
            text, nums = _pdf_text(p)
            if best is None or len(want & nums) > best[0]:
                best = (len(want & nums), p, text, nums)
        if best and best[0]:
            pdf = {"name": best[1].name, "shared_numbers": best[0], "of": len(want)}
            ptext, pnums = best[2], best[3]

    cells, tally = [], Counter()
    for k in sorted(set(ex) | set(cal) | set(lo)):
        a = get_column_letter(k[1]) + str(k[0])
        e = ex.get(k)
        row = {"cell": a, "exstruct": e, "calamine": cal.get(k), "libreoffice": lo.get(k)}
        if e is None:
            row["status"] = "only_others"
        else:
            row["calamine_ok"] = _same(e, cal.get(k))
            row["libreoffice_ok"] = _same(e, lo.get(k)) if lo else None
            printed = pa is None or (pa["r1"] <= k[0] <= pa["r2"] and pa["c1"] <= k[1] - 1 <= pa["c2"])
            if not pdf:
                row["pdf"] = "no_pdf"
            elif not printed:
                row["pdf"] = "not_printed"
            elif isinstance(e, (int, float)) and not isinstance(e, bool) and _dec(e) == 0:
                row["pdf"] = "zero"
            else:
                d = _as_date(e)
                if d and any(s in ptext for s in (d.isoformat(), f"{d.year}年{d.month:02}月{d.day:02}日", f"{d.year}年{d.month}月{d.day}日",
                                                  f"{d.year}/{d.month}/{d.day}", f"{d.year}-{d.month}-{d.day}")):
                    row["pdf"] = "found"
                elif isinstance(e, (int, float)) and not isinstance(e, bool):
                    shown = str(lo.get(k) or e).replace(",", "")
                    row["pdf"] = "found" if re.sub(r"\D", "", shown.split(".")[0]) in pnums else "missing"
                else:  # a wrapped cell comes out with other columns' words between its lines: each line on its own
                    parts = [_norm(x) for x in str(e).split("\n") if _norm(x)]
                    row["pdf"] = "found" if all(x in ptext for x in parts) else "missing"
            ok = row["calamine_ok"] and row["libreoffice_ok"] is not False and row["pdf"] != "missing"
            row["status"] = "ok" if ok else "differs"
        tally[row["status"]] += 1
        for key in ("calamine_ok", "libreoffice_ok"):
            if row.get(key) is False:
                tally[key.replace("_ok", "_differs")] += 1
        if row.get("pdf"):
            tally["pdf_" + row["pdf"]] += 1
        cells.append(row)
    (out / "crosscheck.json").write_text(json.dumps({"pdf": pdf, "libreoffice": bool(lo), "print_area": pa, "cells": cells},
                                                   ensure_ascii=False, default=str), encoding="utf-8")
    return {**dict(tally), "pdf": pdf["name"] if pdf else None}


def version(dist: str) -> str:
    from importlib.metadata import version as v
    try:
        return v(dist)
    except Exception:
        return "?"


# ---- driver side ------------------------------------------------------------------------------------------

def run_one(tool: str, src: Path, out: Path) -> dict:
    folder, _ = TOOLS[tool]
    env = dict(os.environ)
    if folder:
        env["PYTHONPATH"] = str(PKGS / folder)
    if tool == "exstruct_lo":
        so = soffice()
        if not so:
            return {"error": f"LibreOffice not found under {PKGS / 'libreoffice'}"}
        env["EXSTRUCT_LIBREOFFICE_PATH"] = str(so)
        env["EXSTRUCT_LIBREOFFICE_PROFILE_ROOT"] = str(PKGS / "libreoffice_profile")
    if tool == "crosscheck":
        env["PYTHONPATH"] = os.pathsep.join([str(PKGS / folder), str(ROOT / ".venv")])  # calamine; pdfplumber from .venv
        if soffice():
            env["XLSX_SOFFICE"] = str(soffice())
        if PDFS:
            env["XLSX_PDFS"] = str(PDFS)
    t0 = time.time()
    p = subprocess.run([sys.executable, "-m", "bench.xlsx_tools", "--worker", tool, str(src), str(out)],
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=900)
    res = {"seconds": round(time.time() - t0, 1)}
    try:
        res.update(json.loads(p.stdout.strip().splitlines()[-1]))
    except Exception:
        res["error"] = (p.stderr or p.stdout or f"exit {p.returncode}")[-2000:]
    return res


def inputs(args: list[str]) -> list[Path]:
    out = []
    for a in args or [str(DEFAULT_IN)]:
        p = Path(a).expanduser()
        out += sorted(x for x in p.glob("*.xlsx") if not x.name.startswith("~$")) if p.is_dir() else [p]
    return out


def main(argv: list[str]) -> None:
    if argv[:1] == ["--worker"]:
        tool, src, out = argv[1], argv[2], Path(argv[3])
        counts = work(tool, src, out)
        print(json.dumps({"counts": counts, "version": version(VERSIONS[tool])}, ensure_ascii=False))
        return
    global PDFS
    if "--pdfs" in argv:
        i = argv.index("--pdfs")
        PDFS = Path(argv[i + 1]).expanduser()
        argv = argv[:i] + argv[i + 2:]
    only = None
    if "--only" in argv:
        i = argv.index("--only")
        only = set(argv[i + 1].split(","))
        argv = argv[:i] + argv[i + 2:]
    for src in inputs(argv):
        out = OUT / src.stem
        out.mkdir(parents=True, exist_ok=True)
        mp = out / "meta.json"
        meta = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {"file": src.name, "tools": {}}
        meta["source"] = str(src)
        for tool in TOOLS:
            if only and tool not in only:
                continue
            res = run_one(tool, src, out)
            res["ran"] = dt.datetime.now().isoformat(timespec="seconds")
            meta["tools"][tool] = res
            print(f"{src.name:28} {tool:15} {'ERROR' if 'error' in res else 'ok':5} {res['seconds']:>6}s")
        mp.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
