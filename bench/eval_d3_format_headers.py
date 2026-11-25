"""D3: header nhiều cấp (pandas) và nghĩa trong định dạng (openpyxl). Phụ lục 10 của reports/d3_complex_rubric.md."""
import json, re, sys
sys.path.insert(0, ".")
import openpyxl, pandas as pd
from openpyxl.utils import range_boundaries
from bench.eval_d3_complex import norm, scope

# A. header nhiều cấp
tot = ok = 0
for x in scope():
    ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
    for t in ans["tables"]:
        hr = t.get("header_rows", 1)
        if hr <= 1: continue
        c1, r1, c2, r2 = range_boundaries(t["range"])
        want = [tuple(norm(p) for p in str(c).split("/")) for c in t["columns"] if c]
        try:
            df = pd.read_excel(x, sheet_name=t["sheet"], header=list(range(r1 - 1, r1 - 1 + hr)), nrows=r2 - r1 + 1 - hr, engine="openpyxl")  # usecols is refused with a multi-level header: the table's columns are sliced after the read
            got = [tuple(norm(p) for p in col) for col in df.columns[c1 - 1:c2]]
        except Exception as e:
            got = []; print("  error", x.stem[:6], t["id"], type(e).__name__, str(e)[:80])
        n = sum(w in got for w in want); tot += len(want); ok += n
        print("A", x.stem[:6], t["id"], f"{n}/{len(want)}", "| got first:", got[:4])
print("A total", ok, "/", tot)

# B. nghĩa trong định dạng
def style_of(cell):
    f = cell.fill.fgColor.rgb if cell.fill and cell.fill.fill_type == "solid" and cell.fill.fgColor.type == "rgb" else None
    fc = cell.font.color.rgb if cell.font and cell.font.color is not None and cell.font.color.type == "rgb" else None
    return {"fill": "#" + f[-6:].upper() if f else None, "strike": bool(cell.font and cell.font.strike), "font_color": "#" + fc[-6:].upper() if fc else None}
rows = []
for x in scope():
    ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
    wb = openpyxl.load_workbook(x, data_only=True)
    for _ in [0]:
        for fm in ans.get("format_meanings", []):
            (k, v), = fm["style"].items()
            hits = sum(1 for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.value not in (None, "") and style_of(c).get(k) == (v.upper() if isinstance(v, str) else v))
            leg = None
            if fm.get("legend_cell"):
                sh, addr = fm["legend_cell"].split("!"); c = wb[sh][addr]
                leg = norm(fm["meaning"]) in norm(c.value or "") and style_of(c).get(k) == (v.upper() if isinstance(v, str) else v)
            rows.append((x.stem[:6], k, v, fm["meaning"][:20], hits, leg))
for r in rows: print("B", r)
print("B kiểu có trên ô:", sum(r[4] > 0 for r in rows), "/", len(rows), "| chú giải đúng:", sum(r[5] is True for r in rows), "/", sum(r[5] is not None for r in rows))
