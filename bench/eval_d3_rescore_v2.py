"""Chấm lại các công cụ tách bảng bằng thang v2 (phụ lục 7 của reports/d3_complex_rubric.md). Dựng lại đơn vị không dùng model; ghi out/d3_rescore/result.json."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "out/ocr_cand")
import openpyxl
from openpyxl.utils import range_boundaries
from bench.eval_d3_complex import TOOLS, adapt, html_tables, md_blocks, norm, scope, score_tables, score_tables_v2
from bench.eval_d3_more_tools import units_for

OUT = Path("out/d3_rescore"); OUT.mkdir(exist_ok=True)
PAGES = Path("out/d3_ocr/pages"); LLM = Path("out/d3_llm")


def llm_units(x):
    raw = (LLM / f"{x.stem}.raw.txt").read_text(encoding="utf-8")
    wb = openpyxl.load_workbook(x, data_only=True); u = []
    for t in json.loads(re.search(r"\{.*\}", raw, re.S).group(0))["tables"]:
        c1, r1, c2, r2 = range_boundaries(t["range"])
        u.append(norm("".join(str(c.value) for row in wb[t["sheet"]].iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2) for c in row if c.value not in (None, ""))))
    return u


def ocr_units(x):
    return [u for p in sorted(PAGES.glob(f"{x.stem}_p*.md")) for u in html_tables(p.read_text(encoding="utf-8")) + md_blocks(p.read_text(encoding="utf-8"))]


def getter(tool):
    if tool in ("sheetwise", "eparse", "docling_pdf"): return lambda x: units_for(tool, x)
    if tool == "LLM gpt-oss-20b (vùng)": return llm_units
    if tool == "OvisOCR3 trên PDF": return ocr_units
    return lambda x: adapt(tool, x)["units"]


res = {}
for tool in [t for t in TOOLS if t not in ("openpyxl", "python-calamine", "calamine + openpyxl")] + ["whole sheet (calamine+openpyxl)", "sheetwise", "eparse", "docling_pdf", "LLM gpt-oss-20b (vùng)", "OvisOCR3 trên PDF"]:
    g = getter("calamine + openpyxl" if tool.startswith("whole") else tool)
    r = {"n": 0, "v1": [0, 0], "v2": [0, 0], "errors": []}
    for x in scope():
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        r["n"] += len(ans["tables"])
        try:
            u = g(x)
        except Exception as e:
            r["errors"].append(f"{x.stem}: {type(e).__name__}: {str(e)[:100]}"); continue
        a, b = score_tables(ans, u), score_tables_v2(ans, u, x)
        r["v1"][0] += a["found"]; r["v1"][1] += a["clean"]; r["v2"][0] += b["found"]; r["v2"][1] += b["clean"]
    res[tool] = r
    print(tool, "n", r["n"], "v1 found/clean", r["v1"], "v2 found/clean", r["v2"], "errors", len(r["errors"]), flush=True)
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
