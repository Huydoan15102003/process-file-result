"""D3: how much do openpyxl, pandas and python-calamine actually extract from Excel files? Scored as written in
reports/d3_excel_readers_rubric.md (written before the first run).

Truth comes from sources that share no code with the three readers: the file's own XML (formulas, merges, hidden
rows and columns, print area, text boxes, error cells), LibreOffice's export of every cell as shown (Japanese locale),
and the text layer of the PDF printed from the same quote, which confirms the printed cells.

    .venv/bin/python -m bench.eval_xlsx_readers [folder of xlsx] [--pdfs folder]
    (defaults: ~/Downloads/estimate10_xlsx, ~/Downloads/estimate10_src; both are dev sets)
Writes out/d3_excel_readers/result.json and prints the summary tables.
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
import zipfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

import openpyxl
import pandas as pd
import pdfplumber

from ingest.excel import _sheet_parts, _text_boxes

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "d3_excel_readers"
PKGS = ROOT / "out" / "xlsx_tools_pkgs"
sys.path.append(str(PKGS / "calamine"))  # python-calamine lives outside .venv (pip install --target), after it on the path
from python_calamine import CalamineWorkbook  # noqa: E402

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
READERS = ["openpyxl", "pandas+openpyxl", "pandas+calamine", "python-calamine"]
ERAS = {"令和": 2018, "平成": 1988, "昭和": 1925}  # era year 1 = these + 1


# ---- reference ------------------------------------------------------------------------------------------------

def soffice() -> str | None:
    found = os.environ.get("SOFFICE") or shutil.which("soffice") or shutil.which("libreoffice")
    unpacked = sorted(PKGS.glob("libreoffice/opt/*/program/soffice"))
    return found or (str(unpacked[-1]) if unpacked else None)


def shown_cells(xlsx: Path, tmp: Path) -> dict[str, dict[tuple[int, int], str]]:
    """LibreOffice: every sheet's cells as shown, Japanese locale (sheet -> (row, col) -> text)."""
    env = {**os.environ, "LANG": "ja_JP.UTF-8", "LC_ALL": "ja_JP.UTF-8"}
    subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to",
                    "csv:Text - txt - csv (StarCalc):44,34,76,1,,1041,false,true,true,false,false,-1",
                    "--outdir", str(tmp), str(xlsx)], env=env, capture_output=True, timeout=300, check=True)
    out = {}
    for f in tmp.glob(f"{xlsx.stem}-*.csv"):
        with f.open(encoding="utf-8") as fh:
            out[f.stem[len(xlsx.stem) + 1:]] = {(r, c): v for r, row in enumerate(csv.reader(fh), 1)
                                                 for c, v in enumerate(row, 1) if v.strip()}
    return out


def xml_truth(xlsx: Path) -> dict:
    """What the file holds besides values, read from its XML."""
    out = {}
    with zipfile.ZipFile(xlsx) as z:
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        states = {s.get("name"): s.get("state", "visible") for s in wb.iter(f"{{{NS['m']}}}sheet")}
        prints = {}
        names = [s.get("name") for s in wb.iter(f"{{{NS['m']}}}sheet")]
        for d in wb.iter(f"{{{NS['m']}}}definedName"):
            if d.get("name") == "_xlnm.Print_Area" and d.get("localSheetId") is not None:
                prints[names[int(d.get("localSheetId"))]] = d.text
        for sheet, part in _sheet_parts(z).items():
            x = ET.fromstring(z.read(part))
            cells = list(x.iter(f"{{{NS['m']}}}c"))
            hidden_cols = 0
            for col in x.iter(f"{{{NS['m']}}}col"):
                if col.get("hidden") in ("1", "true"):
                    hidden_cols += int(col.get("max")) - int(col.get("min")) + 1
            out[sheet] = {
                "state": states.get(sheet, "visible"),
                "formulas": sum(1 for c in cells if c.find("m:f", NS) is not None),
                "merged": len(list(x.iter(f"{{{NS['m']}}}mergeCell"))),
                "hidden_rows": sum(1 for r in x.iter(f"{{{NS['m']}}}row") if r.get("hidden") in ("1", "true")),
                "hidden_cols": hidden_cols,
                "print_area": prints.get(sheet),
                "errors": sum(1 for c in cells if c.get("t") == "e"),
                "formats": sum(1 for c in cells if c.get("s") not in (None, "0")),
            }
    for sheet, boxes in _text_boxes(xlsx).items():
        out.setdefault(sheet, {})["text_boxes"] = len(boxes)
    return out


def norm(s) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s)))


def shown_number(s: str) -> Decimal | None:
    t = unicodedata.normalize("NFKC", s).strip().replace(",", "").replace(" ", "")
    t = re.sub(r"^[¥\\$]", "", t)
    neg = False
    if t[:1] in ("-", "△", "▲"):
        neg, t = True, t[1:].lstrip("¥\\$")
    if t.startswith("(") and t.endswith(")"):
        neg, t = True, t[1:-1]
    pct = t.endswith("%")
    t = t.rstrip("%")
    if not re.fullmatch(r"\d+(\.\d+)?", t):
        return None
    d = Decimal(t) / (100 if pct else 1)
    return -d if neg else d


def shown_date(s: str) -> dt.date | None:
    t = re.sub(r"[（(][^）)]*[）)]$", "", unicodedata.normalize("NFKC", s).strip()).strip()
    for era, base in ERAS.items():
        m = re.fullmatch(rf"{era}(\d+)年(\d+)月(\d+)日", t)
        if m:
            return dt.date(base + int(m[1]), int(m[2]), int(m[3]))
    for pat, order in ((r"(\d{4})年(\d{1,2})月(\d{1,2})日", "ymd"), (r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", "ymd"),
                       (r"(\d{1,2})/(\d{1,2})/(\d{4})", "mdy")):
        m = re.fullmatch(pat, t)
        if m:
            y, mo, d = (m[1], m[2], m[3]) if order == "ymd" else (m[3], m[1], m[2])
            try:
                return dt.date(int(y), int(mo), int(d))
            except ValueError:
                return None
    return None


def places(s: str) -> int:
    t = unicodedata.normalize("NFKC", s).rstrip("% ")
    return len(t.split(".")[1]) if "." in t and re.search(r"\.\d+$", t) else 0


def pdf_for(sheet_numbers: set[str], pdfs: Path | None):
    if not pdfs or not pdfs.is_dir():
        return None
    best = None
    for p in sorted(pdfs.glob("*.pdf")):
        with pdfplumber.open(p) as d:
            raw = unicodedata.normalize("NFKC", "\n".join(pg.extract_text() or "" for pg in d.pages))
        nums = set(re.findall(r"\d+", raw.replace(",", "")))
        if best is None or len(sheet_numbers & nums) > best[0]:
            best = (len(sheet_numbers & nums), p.name, norm(raw), nums)
    return best if best and best[0] else None


def in_pdf(shown: str, pdf) -> bool:
    _, _, text, nums = pdf
    d = shown_date(shown)
    if d:
        return any(v in text for v in (d.isoformat(), f"{d.year}年{d.month:02}月{d.day:02}日", f"{d.year}年{d.month}月{d.day}日",
                                       f"{d.year}/{d.month}/{d.day}", f"{d.year}-{d.month}-{d.day}", norm(shown)))
    n = shown_number(shown)
    if n is not None:
        return str(int(abs(n))) in nums if n == n.to_integral() else norm(shown) in text
    return all(norm(part) in text for part in shown.split("\n") if norm(part))


# ---- readers ----------------------------------------------------------------------------------------------------

def py(v):
    """numpy / pandas scalars to plain Python; NaN to None."""
    if v is None:
        return None
    if isinstance(v, float) and v != v:
        return None
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            return v.item()
        except Exception:
            return v
    return v


def read(reader: str, xlsx: Path) -> dict[str, dict[tuple[int, int], object]]:
    if reader == "openpyxl":
        wb = openpyxl.load_workbook(xlsx, data_only=True)
        return {ws.title: {(c.row, c.column): c.value for row in ws.iter_rows() for c in row if c.value is not None}
                for ws in wb.worksheets}
    if reader.startswith("pandas"):
        dfs = pd.read_excel(xlsx, sheet_name=None, header=None, engine=reader.split("+")[1])
        return {name: {(i + 1, j + 1): py(v) for i, row in enumerate(df.itertuples(index=False)) for j, v in enumerate(row)
                       if py(v) is not None and py(v) != ""} for name, df in dfs.items()}
    if reader == "python-calamine":
        wb = CalamineWorkbook.from_path(str(xlsx))
        out = {}
        for name in wb.sheet_names:
            rows = wb.get_sheet_by_name(name).to_python(skip_empty_area=False)
            out[name] = {(i + 1, j + 1): v for i, row in enumerate(rows) for j, v in enumerate(row) if v not in ("", None)}
        return out
    raise ValueError(reader)


def extras(reader: str, xlsx: Path) -> dict[str, dict]:
    """What each reader gives besides values, per sheet (None = no such feature)."""
    out = {}
    if reader == "openpyxl":
        wf = openpyxl.load_workbook(xlsx)
        for ws in wf.worksheets:
            out[ws.title] = {
                "state": ws.sheet_state,
                "formulas": sum(1 for row in ws.iter_rows() for c in row
                                if (isinstance(c.value, str) and c.value.startswith("=")) or type(c.value).__name__ in ("ArrayFormula", "DataTableFormula")),
                "merged": len(ws.merged_cells.ranges),
                "hidden_rows": sum(1 for d in ws.row_dimensions.values() if d.hidden),
                "hidden_cols": sum((d.max - d.min + 1) if d.min and d.max else 1 for d in ws.column_dimensions.values() if d.hidden),
                "print_area": ws.print_area,
                "formats": sum(1 for row in ws.iter_rows() for c in row if c.has_style and c.number_format != "General"),
                "text_boxes": None,
            }
    elif reader == "python-calamine":
        wb = CalamineWorkbook.from_path(str(xlsx))
        meta = {m.name: str(m.visible) for m in wb.sheets_metadata}
        for name in wb.sheet_names:
            sh = wb.get_sheet_by_name(name)
            out[name] = {"state": meta.get(name), "formulas": None, "merged": len(sh.merged_cell_ranges or []),
                         "hidden_rows": None, "hidden_cols": None, "print_area": None, "formats": None, "text_boxes": None}
    else:  # pandas: values only
        for name in pd.ExcelFile(xlsx, engine=reader.split("+")[1]).sheet_names:
            out[name] = {k: None for k in ("state", "formulas", "merged", "hidden_rows", "hidden_cols", "print_area", "formats", "text_boxes")}
    return out


# ---- scoring ----------------------------------------------------------------------------------------------------

def kind_of(shown: str) -> str:
    if shown.strip().startswith("#") and shown.strip().endswith(("!", "?", "A")):
        return "error"
    if shown_date(shown):
        return "date"
    if shown_number(shown) is not None:
        return "number"
    return "text"


def judge(shown: str, v) -> str:
    """ok | missing | wrong_type (a date given as its serial number) | wrong"""
    if v is None:
        return "missing"
    k = kind_of(shown)
    if k == "date":
        d = shown_date(shown)
        if isinstance(v, (dt.datetime, dt.date)):
            return "ok" if (v.date() if isinstance(v, dt.datetime) else v) == d else "wrong"
        if isinstance(v, (int, float)) and not isinstance(v, bool) and float(v).is_integer():
            return "wrong_type" if dt.date(1899, 12, 30) + dt.timedelta(days=int(v)) == d else "wrong"
        return "wrong"
    if k == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float, Decimal)):
            return "wrong"
        q = Decimal(1).scaleb(-places(shown))
        try:
            return "ok" if Decimal(str(v)).quantize(q) == shown_number(shown).quantize(q) else "wrong"
        except InvalidOperation:
            return "wrong"
    if k == "error":
        return "ok" if norm(v) == norm(shown) else "wrong"
    return "ok" if norm(v) == norm(shown) else "wrong"


def best_offset(ref: dict, got: dict) -> tuple[int, int]:
    """The shift that makes the most cells agree (only used when a reader drops leading empty rows or columns)."""
    best = (0, 0, -1)
    for dr in range(0, 6):
        for dc in range(0, 6):
            n = sum(1 for (r, c), s in ref.items() if judge(s, got.get((r - dr, c - dc))) == "ok")
            if n > best[2]:
                best = (dr, dc, n)
    return best[0], best[1]


def main(args: list[str]) -> None:
    pdfs = Path(args[args.index("--pdfs") + 1]).expanduser() if "--pdfs" in args else Path.home() / "Downloads" / "estimate10_src"
    args = [a for i, a in enumerate(args) if a != "--pdfs" and (i == 0 or args[i - 1] != "--pdfs")]
    folder = Path(args[0]).expanduser() if args else Path.home() / "Downloads" / "estimate10_xlsx"
    files = sorted(p for p in folder.glob("*.xlsx") if not p.name.startswith("~$"))
    OUT.mkdir(parents=True, exist_ok=True)
    result = {"files": [], "readers": READERS, "set": str(folder), "note": "dev set" if "estimate10" in str(folder) else ""}
    for xlsx in files:
        with tempfile.TemporaryDirectory() as tmp:
            shown = shown_cells(xlsx, Path(tmp))
        truth = xml_truth(xlsx)
        f = {"file": xlsx.name, "sheets": {}}
        reads = {}
        for r in READERS:
            times = []
            for _ in range(3):
                t0 = time.perf_counter()
                got = read(r, xlsx)
                times.append(time.perf_counter() - t0)
            reads[r] = got
            f.setdefault("seconds", {})[r] = round(statistics.median(times), 3)
        for sheet, ref in shown.items():
            nums = {str(int(abs(n))) for s in ref.values() if (n := shown_number(s)) is not None and n != 0}
            pdf = pdf_for(nums, pdfs)
            confl = conflict(xlsx, sheet, list(ref))
            confirmed = {k for k, s in ref.items() if pdf and in_pdf(s, pdf)} - set(confl)
            sh = {"cells": len(ref), "kinds": dict(Counter(kind_of(s) for s in ref.values())), "pdf": pdf[1] if pdf else None,
                  "pdf_confirmed": len(confirmed), "xml": truth.get(sheet, {}), "readers": {},
                  "conflicts": [[f"{openpyxl.utils.get_column_letter(k[1])}{k[0]}", ref[k], why] for k, why in sorted(confl.items())]}
            ref_all = ref
            ref = {k: s for k, s in ref.items() if k not in confl}
            for r in READERS:
                got = reads[r].get(sheet, {})
                dr, dc = best_offset(ref, got)
                res = {"offset": [dr, dc]}
                for scope, keys in (("all", ref.keys()), ("pdf", confirmed)):
                    tally = Counter()
                    for k in keys:
                        tally[(kind_of(ref[k]), judge(ref[k], got.get(k)))] += 1
                    res[scope] = {f"{a}:{b}": n for (a, b), n in tally.items()}
                if (dr, dc) != (0, 0):
                    tally = Counter((kind_of(s), judge(s, got.get((k[0] - dr, k[1] - dc)))) for k, s in ref.items())
                    res["all_shifted"] = {f"{a}:{b}": n for (a, b), n in tally.items()}
                res["display_same"] = sum(1 for k, s in ref.items() if got.get(k) is not None and str(got[k]) == s)
                res["conflict_values"] = {f"{openpyxl.utils.get_column_letter(k[1])}{k[0]}": str(got.get(k)) for k in confl}
                res["wrong"] = [[f"{openpyxl.utils.get_column_letter(k[1])}{k[0]}", ref[k], str(got.get(k))]
                                for k in sorted(ref) if judge(ref[k], got.get(k)) in ("wrong", "wrong_type", "missing")][:30]
                res["extras"] = extras(r, xlsx).get(sheet, {})
                sh["readers"][r] = res
            # every reference cell with what each reader gave and the verdict, for the /xlsx-tools screen
            show = lambda v: v.isoformat() if isinstance(v, (dt.datetime, dt.date)) else v
            sh["cell_rows"] = [{"cell": f"{openpyxl.utils.get_column_letter(k[1])}{k[0]}", "kind": kind_of(s), "shown": s,
                                "pdf": k in confirmed, "conflict": confl.get(k),
                                "readers": {r: [show(reads[r].get(sheet, {}).get(k)),
                                                "conflict" if k in confl else judge(s, reads[r].get(sheet, {}).get(k))] for r in READERS}}
                               for k, s in sorted(ref_all.items())]
            f["sheets"][sheet] = sh
        result["files"].append(f)
        print(xlsx.name, "done")
    result["xls"] = xls_check(files[min(4, len(files) - 1)]) if files else None
    (OUT / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    summary(result)


def same_value(a, b) -> bool:
    """Equal as values: numbers by value (29800 == 29800.0), dates by day, text after NFKC and spaces."""
    if a is None or b is None:
        return a is b
    if isinstance(a, (dt.datetime, dt.date)) or isinstance(b, (dt.datetime, dt.date)):
        day = lambda x: x.date() if isinstance(x, dt.datetime) else x
        return day(a) == day(b)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return Decimal(str(a)) == Decimal(str(b))
    return norm(a) == norm(b)


def conflict(xlsx: Path, sheet: str, cells: list[tuple[int, int]]) -> dict[tuple[int, int], str]:
    """Reference cells where the file itself disagrees with what LibreOffice shows, read from the XML: a formula
    whose stored result is empty (LibreOffice recalculates it), or a value inside a merged range that is not the
    range's first cell (Excel shows only the first cell). Listed apart; counted for no reader."""
    from openpyxl.utils import get_column_letter
    with zipfile.ZipFile(xlsx) as z:
        x = ET.fromstring(z.read(_sheet_parts(z)[sheet]))
    merged = []
    for m in x.iter(f"{{{NS['m']}}}mergeCell"):
        c1, r1, c2, r2 = openpyxl.utils.range_boundaries(m.get("ref"))
        merged.append((r1, c1, r2, c2))
    by_ref = {c.get("r"): c for c in x.iter(f"{{{NS['m']}}}c")}
    out = {}
    for r, c in cells:
        el = by_ref.get(f"{get_column_letter(c)}{r}")
        if el is not None and el.find("m:f", NS) is not None and not (el.findtext("m:v", "", NS) or "").strip():
            out[(r, c)] = "formula with an empty stored result (LibreOffice recalculates it)"
        elif any(r1 <= r <= r2 and c1 <= c <= c2 and (r, c) != (r1, c1) for r1, c1, r2, c2 in merged):
            out[(r, c)] = "value inside a merged range, not its first cell (Excel does not show it)"
    return out


def xls_check(xlsx: Path) -> dict:
    """The set has no real .xls: LibreOffice saves one sheet as .xls; each reader opens it or not, same values or not."""
    out = {"source": xlsx.name}
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{tmp}/profile", "--convert-to", "xls",
                        "--outdir", tmp, str(xlsx)], capture_output=True, timeout=300, check=True)
        xls = Path(tmp) / f"{xlsx.stem}.xls"
        base = read("python-calamine", xlsx)
        for r in READERS:
            try:
                got = read(r, xls) if r != "openpyxl" else openpyxl.load_workbook(xls)
                if r == "openpyxl":
                    out[r] = "opens"
                    continue
                a, b = list(base.values())[0], list(got.values())[0]
                same = sum(1 for k, v in a.items() if same_value(v, b.get(k)))
                out[r] = f"opens; {same}/{len(a)} cells same as the .xlsx"
            except Exception as e:
                out[r] = f"fails: {type(e).__name__}: {str(e)[:120]}"
    return out


def summary(res: dict) -> None:
    agg = {r: Counter() for r in READERS}
    aggp = {r: Counter() for r in READERS}
    disp = Counter()
    cells = 0
    for f in res["files"]:
        for sh in f["sheets"].values():
            cells += sh["cells"]
            for r in READERS:
                agg[r].update(sh["readers"][r]["all"])
                aggp[r].update(sh["readers"][r]["pdf"])
                disp[r] += sh["readers"][r]["display_same"]
    conf = [c for f in res["files"] for sh in f["sheets"].values() for c in sh["conflicts"]]
    print(f"\nreference cells {cells} ({res.get('note')}); set apart, file and LibreOffice disagree: {len(conf)}")
    for c in Counter(x[2] for x in conf).items():
        print("   ", c)
    for r in READERS:
        line = []
        for k in ("number", "date", "text", "error"):
            tot = sum(v for kk, v in agg[r].items() if kk.startswith(k + ":"))
            if tot:
                line.append(f"{k} {agg[r][k + ':ok']}/{tot}" + (f" (serial {agg[r][k + ':wrong_type']})" if agg[r][k + ":wrong_type"] else ""))
        miss = sum(v for kk, v in agg[r].items() if kk.endswith(":missing"))
        okp = sum(v for kk, v in aggp[r].items() if kk.endswith(":ok"))
        totp = sum(aggp[r].values())
        print(f"{r:17} " + " | ".join(line) + f" | missing {miss} | PDF-confirmed ok {okp}/{totp} | str()==shown {disp[r]}/{cells}")
    print("xls:", res.get("xls"))


if __name__ == "__main__":
    main(sys.argv[1:])
