"""D2 follow-up: python-calamine for values + openpyxl for structure, joined by cell address (rubric, appendix 3).

Run: .venv/bin/python -m bench.eval_combined_reader   -> out/d_combined/result.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "out" / "xlsx_tools_pkgs" / "calamine"))
import openpyxl
from openpyxl.utils import get_column_letter
from python_calamine import CalamineWorkbook

from bench.eval_excel_basic import scope, read_values

DATA = ROOT / "data" / "excel_fake"
OUT = ROOT / "out" / "d_combined"


def same(a, b) -> bool:
    """Equal for the flag: numbers within 1e-9, a midnight datetime equals its date, bool equals 0/1."""
    if isinstance(a, dt.datetime) and a.time() == dt.time(0):
        a = a.date()
    if isinstance(b, dt.datetime) and b.time() == dt.time(0):
        b = b.date()
    if isinstance(a, (bool, int, float)) and isinstance(b, (bool, int, float)):
        return abs(float(a) - float(b)) <= 1e-9
    return a == b


def wrong_for_openpyxl() -> dict:
    """File name -> sheet -> set of (row, col) that the D2 scoring marked wrong for openpyxl."""
    ui = json.loads((ROOT / "out" / "d2_excel_readers" / "ui.json").read_text(encoding="utf-8"))
    out = {}
    for f in ui["files"]:
        for sh, rows in f["sheets"].items():
            for c in rows:
                if (c["readers"].get("openpyxl") or ["", "missing"])[1] != "ok":
                    col = "".join(ch for ch in c["cell"] if ch.isalpha()); row = int("".join(ch for ch in c["cell"] if ch.isdigit()))
                    n = 0
                    for ch in col:
                        n = n * 26 + ord(ch) - 64
                    out.setdefault(f["file"], {}).setdefault(sh, set()).add((row, n))
    return out


NAME = "calamine + openpyxl"


def augment_ui() -> None:
    """Add the combined reader to out/d2_excel_readers/ui.json (the /days tabs). Its values are python-calamine's
    (skip_empty_area=False), so each cell's verdict is copied from that reader; sheet / row / column state is
    openpyxl's. Time is measured here, running both libraries on the same files."""
    import statistics
    import time
    p = ROOT / "out" / "d2_excel_readers" / "ui.json"
    ui = json.loads(p.read_text(encoding="utf-8"))
    if NAME in ui["tools"]:
        ui["tools"].remove(NAME)
    for f in ui["files"]:
        for rows in f["sheets"].values():
            for c in rows:
                c["readers"].pop(NAME, None)
                c["readers"] = {NAME: c["readers"]["python-calamine"], **c["readers"]}
    ui["tools"].insert(0, NAME)
    for what in ("sheets", "hidden_rows", "hidden_cols"):
        ui["struct"][f"{NAME}|{what}"] = ui["struct"][f"openpyxl|{what}"]
    times = []
    for f in scope():
        if f["scope"] != "chính" or f["ext"] != ".xlsx":
            continue
        t = time.perf_counter()
        read_values("python-calamine", f["path"])
        wb = openpyxl.load_workbook(f["path"])
        for ws in wb.worksheets:
            ws.sheet_state, ws.row_dimensions, ws.column_dimensions
        times.append((time.perf_counter() - t) * 1000)
    ui["timing_median_ms"][NAME] = round(statistics.median(times), 2)
    ui["unreadable"][NAME] = []  # a .xls opens through calamine (values only)
    big = ui.get("big_file", {})
    if "openpyxl" in big and "python-calamine" in big:
        big[NAME] = {"seconds": round(big["openpyxl"]["seconds"] + big["python-calamine"]["seconds"], 2), "last_row": big["python-calamine"]["last_row"]}
    p.write_text(json.dumps(ui, ensure_ascii=False), encoding="utf-8")
    print("ui.json: added", NAME, "median ms", ui["timing_median_ms"][NAME])


def write_tab_files() -> None:
    """out/ui/xlsx_tools/<stem>/combined.json: what the combined reader gives per cell, for its tab on /days."""
    for f in scope():
        if f["scope"] != "chính" or f["ext"] != ".xlsx":
            continue
        stem = f["path"].stem
        dest = ROOT / "out" / "ui" / "xlsx_tools" / stem
        if not dest.exists():
            continue
        vals = read_values("python-calamine", f["path"])
        wb = openpyxl.load_workbook(f["path"])
        sheets = []
        for ws in wb.worksheets:
            cols = set()
            for d in ws.column_dimensions.values():
                if d.hidden:
                    cols |= {k for k in range(d.min, d.max + 1)}
            cells = []
            for (r, c), (v, _) in sorted(vals.get(ws.title, {}).items()):
                o = ws.cell(r, c)
                fx = getattr(o.value, "text", o.value)
                cells.append({"r": r, "c": c, "v": v.isoformat() if isinstance(v, (dt.date, dt.datetime, dt.time)) else v,
                              "f": fx if isinstance(fx, str) and fx.startswith("=") else None,
                              "nf": o.number_format if o.number_format != "General" else None})
            sheets.append({"sheet": ws.title, "state": ws.sheet_state, "print_area": ws.print_area or None,
                           "merged": [str(m) for m in ws.merged_cells.ranges],
                           "hidden_rows": sorted(r for r, d in ws.row_dimensions.items() if d.hidden), "hidden_cols": sorted(cols),
                           "cells": cells})
        (dest / "combined.json").write_text(json.dumps({"sheets": sheets}, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    wrong = wrong_for_openpyxl()
    addr = {"files": 0, "cells_cal": 0, "only_calamine": 0, "only_openpyxl": 0}
    flag = {"differ": 0, "caught": 0, "openpyxl_wrong": 0, "false_flag": 0, "examples": []}
    for f in scope():
        if f["scope"] != "chính" or f["ext"] != ".xlsx":
            continue
        cal = read_values("python-calamine", f["path"])
        opx = read_values("openpyxl", f["path"])
        addr["files"] += 1
        for sh in cal:
            a, b = cal[sh], opx.get(sh, {})
            addr["cells_cal"] += len(a)
            addr["only_calamine"] += len(set(a) - set(b)); addr["only_openpyxl"] += len(set(b) - set(a))
            bad = wrong.get(Path(f["name"]).name, {}).get(sh, set())
            flag["openpyxl_wrong"] += len(bad)
            for k in set(a) & set(b):
                if not same(a[k][0], b[k][0]):
                    flag["differ"] += 1
                    if k in bad:
                        flag["caught"] += 1
                    else:
                        flag["false_flag"] += 1
                        flag["examples"].append([f["name"], sh, k, str(a[k][0])[:30], str(b[k][0])[:30]])
    # structure: every .xlsx dev file with an answer
    st = {"files": 0, "formula_expected": 0, "formula_found_openpyxl": 0, 
          "hidden_expected": 0, "hidden_found_openpyxl": 0, 
          "sheet_hidden_expected": 0, "sheet_hidden_found": 0, "numfmt_expected": 0, "numfmt_found": 0, "unmatched_formula": []}
    for js in sorted(DATA.rglob("*.json")):
        x = js.with_suffix(".xlsx")
        if "pdf" in js.parts or "d9_classify" in js.parts or "d2_traps" in js.parts or not x.exists() or "lo-roundtrip" in x.name:
            continue
        try:
            exp = json.loads(js.read_text(encoding="utf-8"))
            wb = openpyxl.load_workbook(x)
        except Exception:
            continue
        if "sheets" not in exp:
            continue
        st["files"] += 1
        cal_state = {m.name: str(m.visible).lower() for m in CalamineWorkbook.from_path(str(x)).sheets_metadata}
        for s in exp["sheets"]:
            ws = wb[s["name"]] if s["name"] in wb.sheetnames else None
            if ws is None:
                continue
            if s["state"] != "visible":
                st["sheet_hidden_expected"] += 1
                st["sheet_hidden_found"] += ws.sheet_state == s["state"]
            hr, hc = set(s.get("hidden_rows") or []), set(s.get("hidden_cols") or [])
            st["hidden_expected"] += len(hr) + len(hc)
            cols = set()
            for d in ws.column_dimensions.values():
                if d.hidden:
                    cols |= {get_column_letter(k) for k in range(d.min, d.max + 1)}
            st["hidden_found_openpyxl"] += len(hr & {r for r, d in ws.row_dimensions.items() if d.hidden}) + len(hc & cols)
            for c in s["cells"]:
                if c.get("formula"):
                    st["formula_expected"] += 1
                    v = ws[c["addr"]].value
                    v = getattr(v, "text", v)  # an array formula comes back as an ArrayFormula object
                    if isinstance(v, str) and v.lstrip("=").replace(" ", "") == str(c["formula"]).lstrip("=").replace(" ", ""):
                        st["formula_found_openpyxl"] += 1
                    elif len(st["unmatched_formula"]) < 6:
                        st["unmatched_formula"].append([x.name, c["addr"], str(c["formula"])[:40], str(v)[:40]])
                if c.get("number_format") and c["number_format"] != "General":
                    st["numfmt_expected"] += 1
                    ok = ws[c["addr"]].number_format == c["number_format"]
                    st["numfmt_found"] += ok
                    if not ok and len(st.setdefault("unmatched_numfmt", [])) < 40:
                        st["unmatched_numfmt"].append([x.name, c["addr"], c["number_format"], ws[c["addr"]].number_format])
    res = {"address": addr, "flag": flag, "structure": st}
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    augment_ui()
    write_tab_files()


if __name__ == "__main__":
    main()
