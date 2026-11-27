"""ExStruct on the 13 D3 workbooks (appendix 12 of reports/d3_complex_rubric.md)."""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
import openpyxl
from openpyxl.utils import range_boundaries
from bench.eval_d3_complex import norm, scope
from bench.eval_d3_pipeline import clean, side_by_side

UI = Path("out/ui/xlsx_tools"); res = {}
sh_hit = sh_n = mg_ex = mg_op = cm_n = cm_hit = 0; tab = {"cạnh nhau ngang": [0, 0], "còn lại": [0, 0]}
for x in scope():
    ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
    lo = json.loads((UI / x.stem / "exstruct_lo.json").read_text(encoding="utf-8"))["sheets"]
    li = json.loads((UI / x.stem / "exstruct_light.json").read_text(encoding="utf-8"))["sheets"]
    shapes = norm("".join((s.get("text") or "") for v in li.values() for s in v.get("shapes", [])))
    exp = [t["text"] for s in ans["sheets"] for t in s["shapes"] + s["textboxes"] if t.get("text")]
    ok = sum(norm(t) in shapes for t in exp); sh_n += len(exp); sh_hit += ok
    wb = openpyxl.load_workbook(x)
    op = sum(len(ws.merged_cells.ranges) for ws in wb.worksheets); ex = sum(len(v.get("merged_ranges", [])) for v in lo.values())
    mg_op += op; mg_ex += ex
    cmt = [c.comment.text for ws in wb.worksheets for r in ws.iter_rows() for c in r if c.comment]
    cm_n += len(cmt)
    blocks = [(name, r) for name, v in li.items() for r in v.get("table_candidates", [])]
    fl = []
    for t in ans["tables"]:
        others = [range_boundaries(o["range"]) for o in ans["tables"] if o is not t and o["sheet"] == t["sheet"]]
        g = "cạnh nhau ngang" if side_by_side(t, ans["tables"]) else "còn lại"
        c = clean(t, others, blocks); tab[g][1] += 1; tab[g][0] += c
    res[x.stem] = {"shapes": [ok, len(exp)], "merged": [ex, op], "comments": len(cmt), "candidates": [r for _, r in blocks]}
    print(x.stem, res[x.stem])
print("hình/text box", sh_hit, "/", sh_n, "| vùng gộp", mg_ex, "/", mg_op, "| comment trong file", cm_n, "| bảng", tab, sum(a for a, b in tab.values()), "/", sum(b for a, b in tab.values()))
Path("out/d3_exstruct").mkdir(exist_ok=True)
Path("out/d3_exstruct/result.json").write_text(json.dumps({"files": res, "tables": tab}, ensure_ascii=False, indent=1), encoding="utf-8")
