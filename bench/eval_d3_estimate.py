"""Công cụ Excel trên 9 file Estimate (phụ lục 11 của reports/d3_complex_rubric.md). Không OCR, không LLM.
    .venv/bin/python -m bench.eval_d3_estimate     -> out/d3_estimate/result.json"""
import datetime, json, re, sys, time
from pathlib import Path
import openpyxl
from openpyxl.utils import range_boundaries, get_column_letter
from python_calamine import CalamineWorkbook
import pandas as pd
sys.path.insert(0, ".")
from bench.eval_d3_complex import KS, run_child, norm
from bench import xlsx_drawing_text

SRC = Path.home() / "Downloads" / "estimate10_xlsx"
UI = Path("out/ui/xlsx_tools"); OUT = Path("out/d3_estimate"); OUT.mkdir(parents=True, exist_ok=True)
REF = re.compile(r"\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?")


def refs_of(formula: str) -> list[tuple[int, int]]:
    f = re.sub(r"'[^']*'![^,;)\s]*|[A-Za-z_0-9]+![^,;)\s]*", "", formula)  # other-sheet refs are skipped
    out = []
    for m in REF.finditer(f):
        a = range_boundaries(f"{m[1]}{m[2]}:{m[3] or m[1]}{m[4] or m[2]}")
        if (a[2] - a[0] + 1) * (a[3] - a[1] + 1) > 5000: continue
        out += [(r, c) for r in range(a[1], a[3] + 1) for c in range(a[0], a[2] + 1)]
    return out


def val(v):
    if isinstance(v, datetime.datetime): v = v.date()
    return int(v) if isinstance(v, float) and v.is_integer() else v


def inside(rc, box):
    return box[1] <= rc[0] <= box[3] and box[0] <= rc[1] <= box[2]


def block_metrics(boxes, texts, formulas):
    """boxes: [(c1,r1,c2,r2)], texts: {(r,c): str}, formulas: {(r,c): [refs]}"""
    outside = sum(not any(inside(rc, b) for b in boxes) for rc in texts)
    multi = sum(sum(inside(rc, b) for b in boxes) >= 2 for rc in texts)
    big = max((sum(inside(rc, b) for rc in texts) for b in boxes), default=0)
    in_one = closed = 0
    for rc, rs in formulas.items():
        own = [b for b in boxes if inside(rc, b)]
        if len(own) != 1: continue
        in_one += 1
        closed += all(inside(x, own[0]) for x in rs if x in texts)
    return {"blocks": len(boxes), "outside": outside, "in_two": multi, "biggest_share": round(big / max(len(texts), 1), 3),
            "formulas_in_a_block": in_one, "formulas_closed": closed}


res = {}
for n in range(1, 10):
    stem = f"Estimate_{n:02d}"; x = SRC / f"{stem}.xlsx"
    wb = openpyxl.load_workbook(x); ws = wb.worksheets[0]
    wv = openpyxl.load_workbook(x, data_only=True).worksheets[0]
    t0 = time.perf_counter(); ow = {(c.row, c.column): c.value for r in wv.iter_rows() for c in r if c.value not in (None, "")}; t_op = time.perf_counter() - t0
    t0 = time.perf_counter(); cal = CalamineWorkbook.from_path(str(x)).get_sheet_by_index(0).to_python(skip_empty_area=False); t_cal = time.perf_counter() - t0
    cw = {(r + 1, c + 1): v for r, row in enumerate(cal) for c, v in enumerate(row) if v not in (None, "")}
    t0 = time.perf_counter(); df = pd.read_excel(x, header=None, engine="calamine"); t_pd = time.perf_counter() - t0
    pw = {(r + 1, c + 1): v for r, row in enumerate(df.values.tolist()) for c, v in enumerate(row) if v == v and v not in (None, "")}
    texts = {k: norm(str(val(v))) for k, v in cw.items()}
    diff = sum(norm(str(val(ow.get(k)))) != norm(str(val(v))) for k, v in cw.items()) + sum(k not in cw for k in ow)
    formulas = {(c.row, c.column): refs_of(c.value) for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")}
    comments = sum(1 for r in ws.iter_rows() for c in r if c.comment)
    dr = xlsx_drawing_text.read(str(x))
    cell_text = norm("".join(str(v) for v in cw.values()))
    shape_not_in_cell = sum(norm(t) not in cell_text for t in dr["shapes"])
    ex = json.loads((UI / stem / "exstruct_light.json").read_text(encoding="utf-8"))["sheets"]; exs = list(ex.values())[0]
    t0 = time.perf_counter(); ks = json.loads(run_child("ks_xlsx_parser", KS, str(x))); t_ks = time.perf_counter() - t0
    meta = json.loads((UI / stem / "meta.json").read_text(encoding="utf-8"))["tools"]
    whole = [(1, 1, max(c for _, c in texts), max(r for r, _ in texts))]
    ksb = [range_boundaries(c["range"]) for c in ks if c["range"]]
    exb = [range_boundaries(r) for r in exs["table_candidates"]]
    dtext = (UI / stem / "docling.md").read_text(encoding="utf-8")
    uel = json.loads((UI / stem / "unstructured.json").read_text(encoding="utf-8"))
    ut = norm("".join(e["text"] for e in uel)); mt = norm((UI / stem / "markitdown.md").read_text(encoding="utf-8")); dt = norm(dtext)
    kst = norm("".join(c["text"] or "" for c in ks)); ext = norm("".join(sh.get("text") or "" for sh in exs["shapes"]))
    shp = lambda T: sum(norm(t) in T for t in dr["shapes"])
    cov = lambda T: sum(v in T for v in texts.values())
    res[stem] = {
        "cells": {"calamine": len(cw), "openpyxl": len(ow), "pandas": len(pw), "differ": diff, "merged_openpyxl": len(ws.merged_cells.ranges),
                  "comments_openpyxl": comments, "formulas": len(formulas)},
        "drawing": {"xml_blocks": len(dr["shapes"]), "pictures": dr["pictures"], "not_in_any_cell": shape_not_in_cell,
                    "exstruct": len(exs["shapes"]), "calamine_openpyxl_pandas": 0,
                    "in_output": {"ks": shp(kst), "docling": shp(dt), "unstructured": shp(ut), "markitdown": shp(mt), "exstruct": shp(ext)}},
        "blocks": {"whole_sheet": block_metrics(whole, texts, formulas), "ks": block_metrics(ksb, texts, formulas), "exstruct": block_metrics(exb, texts, formulas)},
        "text_tools": {"docling_tables": len(re.findall(r"<table>", (UI / stem / "docling.html").read_text(encoding="utf-8"))), "docling_cov": cov(dt),
                       "unstructured_elements": len(uel), "unstructured_cov": cov(ut), "markitdown_cov": cov(mt), "cells": len(texts)},
        "seconds": {"openpyxl": round(t_op, 3), "calamine": round(t_cal, 3), "pandas": round(t_pd, 3), "ks": round(t_ks, 2),
                    **{k: meta[k]["seconds"] for k in ("exstruct_light", "unstructured", "markitdown", "docling") if k in meta}},
    }
    print(stem, json.dumps({k: res[stem][k] for k in ("cells", "drawing")}, ensure_ascii=False))
(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
