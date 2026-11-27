"""ks-xlsx-parser alone vs the combined reader (appendix 13 of reports/d3_complex_rubric.md)."""
import json, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, ".")
import openpyxl
from bench import xlsx_drawing_text
from bench.eval_d3_complex import KS, elements, norm, run_child, scope, sheet_texts_calamine

UI = Path("out/ui/xlsx_tools"); OUT = Path("out/d3_combo"); OUT.mkdir(exist_ok=True)
cov = {"ks": defaultdict(lambda: [0, 0]), "combo": defaultdict(lambda: [0, 0])}; per = {}
for x in scope():
    ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
    ks = json.loads(run_child("ks_xlsx_parser", KS, str(x)))
    T_ks = norm("".join(c["text"] or "" for c in ks))
    wb = openpyxl.load_workbook(x)
    text = "".join(sheet_texts_calamine(x).values()) + "".join(c.comment.text for ws in wb.worksheets for r in ws.iter_rows() for c in r if c.comment)
    text += "".join(xlsx_drawing_text.read(str(x))["shapes"])
    ocr = (UI / x.stem / "ocr_render.md").read_text(encoding="utf-8")
    text += ocr.split("## Ảnh nhúng", 1)[1] if "## Ảnh nhúng" in ocr else ""
    T_co = norm(text); row = defaultdict(lambda: [0, 0, 0])
    items = [(k, ts) for k, _, ts in elements(ans)]
    for s in ans["sheets"]:
        for im in s["images"] + s["cell_images"]:
            t = im.get("content") or ""
            if t: items.append(("image", [t, t.split(":", 1)[-1].split("：", 1)[-1]]))
    for kind, ts in items:
        for name, T in (("ks", T_ks), ("combo", T_co)):
            cov[name][kind][1] += 1; hit = any(norm(t) in T for t in ts); cov[name][kind][0] += hit
        row[kind][0] += any(norm(t) in T_ks for t in ts); row[kind][1] += any(norm(t) in T_co for t in ts); row[kind][2] += 1
    per[x.stem] = {k: v for k, v in row.items() if v[0] != v[1]}
tot = lambda n: {k: f"{a}/{b}" for k, (a, b) in cov[n].items()}
print("ks một mình:", tot("ks")); print("bản ghép:", tot("combo"))
for k, v in per.items():
    if v: print(" ", k, v)
# Estimate (no answer): cells present in ks text, drawing text blocks present
est = {"cells": [0, 0], "shapes_ks": [0, 0], "shapes_combo": [0, 0]}
from python_calamine import CalamineWorkbook
for n in range(1, 10):
    x = Path.home() / "Downloads" / "estimate10_xlsx" / f"Estimate_{n:02d}.xlsx"
    ks = json.loads(run_child("ks_xlsx_parser", KS, str(x))); T = norm("".join(c["text"] or "" for c in ks))
    cal = CalamineWorkbook.from_path(str(x)).get_sheet_by_index(0).to_python(skip_empty_area=False)
    vals = [norm(str(int(v) if isinstance(v, float) and v.is_integer() else v)) for row in cal for v in row if v not in (None, "")]
    est["cells"][1] += len(vals); est["cells"][0] += sum(v in T for v in vals)
    sh = xlsx_drawing_text.read(str(x))["shapes"]
    est["shapes_ks"][1] += len(sh); est["shapes_ks"][0] += sum(norm(t) in T for t in sh)
    est["shapes_combo"][1] += len(sh); est["shapes_combo"][0] += len(sh)
print("Estimate:", est)
(OUT / "result.json").write_text(json.dumps({"ks": tot("ks"), "combo": tot("combo"), "per_file": per, "estimate": est}, ensure_ascii=False, indent=1), encoding="utf-8")
