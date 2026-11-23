"""Thêm công cụ chạy local nguyên bản cho D3 (phụ lục 5 của reports/d3_complex_rubric.md).
Dùng: .venv/bin/python bench/eval_d3_more_tools.py <sheetwise|eparse|docling_pdf|unstructured_pdf|img2table>"""
import json, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, ".")
from bench.eval_d3_complex import PKGS, norm, scope, score_tables, html_tables, run_child, sheet_texts_calamine
from python_calamine import CalamineWorkbook
import openpyxl

PDF = Path("out/d3_ocr/pdf"); OUT = Path("out/d3_more"); OUT.mkdir(exist_ok=True)

SHEETWISE = """
import sys, json, pandas as pd
sys.path.append(sys.argv[2])
from python_calamine import CalamineWorkbook
from sheetwise.smart_tables import SmartTableDetector
wb = CalamineWorkbook.from_path(sys.argv[1]); out = []
for n in wb.sheet_names:
    rows = wb.get_sheet_by_name(n).to_python(skip_empty_area=False)
    df = pd.DataFrame(rows).replace('', None)
    for t in SmartTableDetector().detect_tables(df):
        out.append({'sheet': n, 'r1': t.rows[0], 'r2': t.rows[-1], 'c1': t.cols[0], 'c2': t.cols[-1]})
print(json.dumps(out))
"""
EPARSE = """
import sys, json
from eparse.core import get_df_from_file
out = []
for df, rc, name, sheet in get_df_from_file(sys.argv[1]):
    out.append({'sheet': sheet, 'rc': rc, 'text': ''.join(str(v) for v in df.fillna('').astype(str).values.ravel()) + ''.join(map(str, df.columns))})
print(json.dumps(out, ensure_ascii=False))
"""
DOCLING = """
import sys, json
from docling.document_converter import DocumentConverter
d = DocumentConverter().convert(sys.argv[1]).document
print(json.dumps([t.export_to_html(d) for t in d.tables], ensure_ascii=False))
"""
UNSTRUCTURED = """
import sys, json
from unstructured.partition.pdf import partition_pdf
print(json.dumps([e.text for e in partition_pdf(sys.argv[1], strategy='hi_res') if e.category == 'Table'], ensure_ascii=False))
"""


def units_for(tool, x):
    pdf = PDF / (x.stem + ".pdf")
    if tool == "sheetwise":
        wb = openpyxl.load_workbook(x, data_only=True); u = []
        for t in json.loads(run_child("sheetwise", SHEETWISE, str(x), str(PKGS / "calamine"))):
            ws = wb[t["sheet"]]
            u.append(norm("".join(str(c.value) for row in ws.iter_rows(min_row=t["r1"] + 1, max_row=t["r2"] + 1, min_col=t["c1"] + 1, max_col=t["c2"] + 1) for c in row if c.value not in (None, ""))))
        return u
    if tool == "eparse":
        return [norm(t["text"]) for t in json.loads(run_child("eparse", EPARSE, str(x)))]
    if tool == "docling_pdf":
        return [u for h in json.loads(run_child("docling", DOCLING, str(pdf)).strip().splitlines()[-1]) for u in html_tables(h)]
    if tool == "unstructured_pdf":
        return [norm(t) for t in json.loads(run_child("unstructured_pdf", UNSTRUCTURED, str(pdf)).strip().splitlines()[-1])]
    raise ValueError(tool)


def main(tool):
    res, tot = {}, [0, 0, 0]
    for x in scope():
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8")); r = {"n": len(ans["tables"]), "found": 0, "clean": 0, "error": None}
        try:
            t0 = time.time(); u = units_for(tool, x); r["seconds"] = round(time.time() - t0, 1)
            r.update(score_tables(ans, u)); r["units"] = len(u)
        except Exception as e:
            r["error"] = f"{type(e).__name__}: {e}"[:300]
        res[x.stem] = r; tot = [tot[0] + r["n"], tot[1] + r["found"], tot[2] + r["clean"]]
        print(tool, x.stem, "n", r["n"], "found", r["found"], "clean", r["clean"], "units", r.get("units"), r["error"] or "", flush=True)
    print("TOTAL", tool, "tables", tot[0], "found", tot[1], "clean", tot[2], "errors", sum(bool(r["error"]) for r in res.values()))
    (OUT / f"{tool}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
