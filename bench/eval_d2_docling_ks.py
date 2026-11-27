"""Day 2 files read by docling and ks-xlsx-parser (appendix of reports/d2_excel_readers_rubric.md).
    .venv/bin/python -m bench.eval_d2_docling_ks     -> out/d2_docling_ks/result.json
Text check: the text Excel shows for a cell must appear in the tool's output (no address, so position is not checked).
Blocks: ks blocks against the answer's tables, same rule as bench.eval_d3_pipeline.clean."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, ".")
from openpyxl.utils import range_boundaries
from bench.eval_d3_complex import KS, norm, run_child
from bench.eval_d3_pipeline import clean

DOC = """
import sys
from docling.datamodel.backend_options import MsExcelBackendOptions
from docling.datamodel.base_models import InputFormat
from docling.document_converter import DocumentConverter, ExcelFormatOption
c = DocumentConverter(format_options={InputFormat.XLSX: ExcelFormatOption(backend_options=MsExcelBackendOptions())})
print(c.convert(sys.argv[1]).document.export_to_markdown())
"""
r = json.load(open("out/d2_excel_readers/result.json")); res = {}; tab = [0, 0]
for k, v in r["scopes"].items():
    if v != "chính" or not k.endswith(".xlsx"): continue
    x = Path("data/excel_fake") / k; jp = x.with_suffix(".json") if x.with_suffix(".json").exists() else Path(str(x) + ".json")
    a = json.load(open(jp)); cs = [c["display"] for s in a["sheets"] for c in s["cells"] if c.get("display") not in (None, "")]
    t0 = time.time(); D = norm(run_child("docling", DOC, str(x))); td = time.time() - t0
    t0 = time.time(); ks = json.loads(run_child("ks_xlsx_parser", KS, str(x))); tk = time.time() - t0
    K = norm("".join(c["text"] or "" for c in ks)); blocks = [(c["sheet"], c["range"]) for c in ks if c["range"]]
    ts = a.get("tables", []); ok = 0
    for t in ts:
        others = [range_boundaries(o["range"]) for o in ts if o is not t and o["sheet"] == t["sheet"]]
        ok += clean(t, others, blocks)
    tab[0] += ok; tab[1] += len(ts)
    res[x.stem] = {"cells": len(cs), "docling": sum(norm(str(c)) in D for c in cs), "ks": sum(norm(str(c)) in K for c in cs),
                   "docling_missing": [c for c in cs if norm(str(c)) not in D][:8], "ks_missing": [c for c in cs if norm(str(c)) not in K][:8], "ks_blocks": len(blocks), "tables": len(ts), "tables_clean": ok, "seconds": {"docling": round(td, 1), "ks": round(tk, 1)}}
    print(x.stem, res[x.stem], flush=True)
tot = {t: sum(v[t] for v in res.values()) for t in ("cells", "docling", "ks")}
print("TOTAL", tot, "tables clean", tab)
Path("out/d2_docling_ks").mkdir(exist_ok=True)
Path("out/d2_docling_ks/result.json").write_text(json.dumps({"files": res, "total": tot, "tables": tab}, ensure_ascii=False, indent=1), encoding="utf-8")
