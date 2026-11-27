"""D4: run each formula tool on every workbook of data/excel_fake/d4_formula and keep what it returns.

    .venv/bin/python -m bench.run_d4_tools [tool ...]      -> out/d4_probe/<tool>/<file>.json

Tools (each as it comes, no fixing of its output):
    openpyxl      formula text of every formula cell (data_only=False) and its saved value (data_only=True), plus
                  defined names, external link targets, sheet states and the workbook's calculation settings
    calamine      saved value of every cell (python-calamine, skip_empty_area=False)
    lo_recalc     LibreOffice headless with OOXMLRecalcMode=0 (always recalculate on load), saved to xlsx and read
                  back with calamine
    xlcalculator  xlcalculator 0.5.0 (MIT): evaluate every formula cell
    formulas      formulas 1.3.4 (EUPL 1.1+): calculate the whole workbook
    exstruct      ExStruct, mode light, with formulas_map

Each workbook runs in its own process with a 6 GB memory cap and 120 s limit, so one workbook that runs out of
memory (xlcalculator on B4) does not stop the others; its error is written in place of the output.
xlcalculator and formulas are installed with pip --target under out/xlsx_tools_pkgs/d4/ (xlcalculator --no-deps:
its pinned numpy does not build on Python 3.14; it runs with the venv's numpy, pandas and openpyxl).
"""

import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKGS = ROOT / "out" / "xlsx_tools_pkgs"
sys.path[:0] = [str(PKGS / "d4" / "xlcalculator"), str(PKGS / "d4" / "xlcalculator_deps"), str(PKGS / "d4" / "formulas"),
                str(PKGS / "calamine"), str(PKGS / "exstruct")]
import openpyxl  # noqa: E402

SRC = ROOT / "data" / "excel_fake" / "d4_formula"
OUT = ROOT / "out" / "d4_probe"
XCU = ('<?xml version="1.0" encoding="UTF-8"?><oor:items xmlns:oor="http://openoffice.org/2001/registry" '
       'xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
       '<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse">'
       '<value>0</value></prop></item></oor:items>')


def soffice() -> str:
    unpacked = sorted(PKGS.glob("libreoffice/opt/*/program/soffice"))
    found = os.environ.get("SOFFICE") or shutil.which("soffice") or (str(unpacked[-1]) if unpacked else None)
    if not found:
        sys.exit("LibreOffice not found (set SOFFICE)")
    return found


def jv(v):
    return v if isinstance(v, (int, float, str, bool)) or v is None else str(v)


def t_openpyxl(p: Path) -> dict:
    wf, wv = openpyxl.load_workbook(p), openpyxl.load_workbook(p, data_only=True)
    out = {}
    for ws in wf.worksheets:
        for row in ws.iter_rows():
            for c in row:
                v = c.value
                if type(v).__name__ == "ArrayFormula":
                    f = f"{{ARRAY {v.ref}}} {v.text}"
                elif isinstance(v, str) and v.startswith("="):
                    f = v
                else:
                    continue
                out[f"{ws.title}!{c.coordinate}"] = {"formula": f, "cached": jv(wv[ws.title][c.coordinate].value)}
    meta = {"defined_names": {k: d.attr_text for k, d in wf.defined_names.items()},
            "external_links": [link.file_link.Target for link in wf._external_links],
            "sheet_state": {ws.title: ws.sheet_state for ws in wf.worksheets},
            "calc": {"calcMode": wf.calculation.calcMode, "fullCalcOnLoad": wf.calculation.fullCalcOnLoad,
                     "iterate": wf.calculation.iterate}}
    return {"cells": out, "meta": meta}


def t_calamine(p: Path) -> dict:
    from python_calamine import CalamineWorkbook
    wb, out = CalamineWorkbook.from_path(str(p)), {}
    for s in wb.sheet_names:
        for r, row in enumerate(wb.get_sheet_by_name(s).to_python(skip_empty_area=False)):
            for c, v in enumerate(row):
                if v != "":
                    out[f"{s}!{openpyxl.utils.get_column_letter(c + 1)}{r + 1}"] = jv(v)
    return out


def t_lo_recalc(p: Path) -> dict:
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        shutil.copy(p, t / "book.xlsx")  # LibreOffice does not open paths with spaces / Japanese here
        prof = t / "profile"
        (prof / "user").mkdir(parents=True)
        (prof / "user" / "registrymodifications.xcu").write_text(XCU)
        (t / "o").mkdir()
        r = subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{prof}", "--convert-to", "xlsx",
                            "--outdir", str(t / "o"), str(t / "book.xlsx")], capture_output=True, timeout=300, text=True)
        if not (t / "o" / "book.xlsx").exists():
            return {"ERROR": r.stderr[-300:]}
        return t_calamine(t / "o" / "book.xlsx")


def t_xlcalculator(p: Path) -> dict:
    from xlcalculator import Evaluator, ModelCompiler
    m = ModelCompiler().read_and_parse_archive(str(p))
    ev, out = Evaluator(m), {}
    for addr, cell in m.cells.items():
        if cell.formula and cell.formula.formula:
            try:
                v = ev.evaluate(addr)
            except Exception as e:  # noqa: BLE001 - the tool's own error is the result
                v = f"!{type(e).__name__}: {str(e)[:80]}"
            out[addr.replace("'", "")] = jv(v)
    return out


def t_formulas(p: Path) -> dict:
    import formulas
    sol, out = formulas.ExcelModel().loads(str(p)).finish().calculate(), {}
    for k, v in sol.items():
        try:
            val = v.value.tolist() if hasattr(v, "value") else str(v)
        except Exception:  # noqa: BLE001
            val = str(v)
        out[str(k)] = val if not isinstance(val, list) or len(str(val)) < 200 else str(val)[:200]
    return out


def t_exstruct(p: Path) -> dict:
    from exstruct import export
    from exstruct.engine import ExStructEngine, StructOptions
    wb = ExStructEngine(options=StructOptions(mode="light", include_formulas_map=True, alpha_col=True)).extract(p, mode="light")
    with tempfile.TemporaryDirectory() as t:
        export(wb, Path(t) / "x.json", pretty=True)
        return json.loads((Path(t) / "x.json").read_text(encoding="utf-8"))


TOOLS = {"openpyxl": t_openpyxl, "calamine": t_calamine, "lo_recalc": t_lo_recalc, "xlcalculator": t_xlcalculator,
         "formulas": t_formulas, "exstruct": t_exstruct}


def one(tool: str, path: Path) -> None:
    """Child process: one tool on one workbook."""
    resource.setrlimit(resource.RLIMIT_AS, (6 << 30, 6 << 30))
    t0 = time.time()
    try:
        res = TOOLS[tool](path)
    except Exception as e:  # noqa: BLE001
        res = {"ERROR": f"{type(e).__name__}: {str(e)[:300]}"}
    if isinstance(res, dict):
        res["_seconds"] = round(time.time() - t0, 3)
    (OUT / tool / f"{path.stem}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def main() -> None:
    if len(sys.argv) == 4 and sys.argv[1] == "--one":
        return one(sys.argv[2], Path(sys.argv[3]))
    for tool in sys.argv[1:] or list(TOOLS):
        (OUT / tool).mkdir(parents=True, exist_ok=True)
        for p in sorted(SRC.glob("*.xlsx")):
            target = OUT / tool / f"{p.stem}.json"
            target.unlink(missing_ok=True)
            try:
                subprocess.run([sys.executable, "-m", "bench.run_d4_tools", "--one", tool, str(p)], cwd=ROOT, timeout=120,
                               capture_output=True)
            except subprocess.TimeoutExpired:
                target.write_text(json.dumps({"ERROR": "quá 120 giây"}, ensure_ascii=False), encoding="utf-8")
            if not target.exists():
                target.write_text(json.dumps({"ERROR": "tiến trình bị dừng (hết bộ nhớ)"}, ensure_ascii=False), encoding="utf-8")
            res = json.loads(target.read_text(encoding="utf-8"))
            print(f"{tool:13s} {p.name[:30]:32s} {res.get('_seconds', '')}s {res.get('ERROR', '')[:90]}", flush=True)


if __name__ == "__main__":
    main()
