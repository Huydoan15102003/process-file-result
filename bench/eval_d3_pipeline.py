"""D3: bộ ghép calamine + openpyxl (lớp thô), ks-xlsx-parser (khối), XML hình vẽ + OCR ảnh nhúng (ngoài ô). Phụ lục 8 của reports/d3_complex_rubric.md."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, ".")
import openpyxl
from openpyxl.utils import range_boundaries
from bench import xlsx_drawing_text
from bench.eval_d3_complex import KS, elements, norm, run_child, scope, sheet_texts_calamine

UI = Path("out/ui/xlsx_tools"); OUT = Path("out/d3_pipeline"); OUT.mkdir(exist_ok=True)
area = lambda b: max(0, b[2] - b[0] + 1) * max(0, b[3] - b[1] + 1)
inter = lambda a, b: area((max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])))


def clean(table, others, blocks):
    tb = range_boundaries(table["range"])
    for sh, r in blocks:
        if sh != table["sheet"]: continue
        p = range_boundaries(r)
        if inter(p, tb) / area(tb) >= 0.9 and (area(p) - inter(p, tb)) / area(p) <= 0.25 \
                and all(inter(p, o) / area(o) <= 0.1 for o in others):
            return True
    return False


def side_by_side(t, ts):
    a = range_boundaries(t["range"])
    for o in ts:
        if o is t or o["sheet"] != t["sheet"]: continue
        b = range_boundaries(o["range"])
        if not (a[3] < b[1] or b[3] < a[1]) and (a[2] < b[0] or b[2] < a[0]): return True
    return False


def main():
    cov = defaultdict(lambda: [0, 0]); un = ov = 0; tab = defaultdict(lambda: [0, 0]); fails = []
    for x in scope():
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        wb = openpyxl.load_workbook(x)  # comments, not values
        text = "".join(sheet_texts_calamine(x).values()) + "".join(c.comment.text for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.comment)
        text += "".join(xlsx_drawing_text.read(str(x))["shapes"])
        ocr = (UI / x.stem / "ocr_render.md").read_text(encoding="utf-8")
        text += ocr.split("## Ảnh nhúng", 1)[1] if "## Ảnh nhúng" in ocr else ""
        T = norm(text)
        for kind, _, ts in elements(ans):
            cov[kind][1] += 1; cov[kind][0] += any(norm(t) in T for t in ts)
        for s in ans["sheets"]:
            for im in s["images"] + s["cell_images"]:
                t = im.get("content") or ""
                if t: cov["image"][1] += 1; cov["image"][0] += norm(t) in T or norm(t.split(":", 1)[-1].split("：", 1)[-1]) in T
        ks = json.loads(run_child("ks_xlsx_parser", KS, str(x)))
        blocks = [(c["sheet"], c["range"]) for c in ks if c["range"]]
        wbv = openpyxl.load_workbook(x, data_only=True)
        for ws in wbv.worksheets:
            bb = [range_boundaries(r) for sh, r in blocks if sh == ws.title]
            for row in ws.iter_rows():
                for c in row:
                    if c.value in (None, ""): continue
                    k = sum(b[0] <= c.column <= b[2] and b[1] <= c.row <= b[3] for b in bb)
                    un += k == 0; ov += k > 1
        for t in ans["tables"]:
            others = [range_boundaries(o["range"]) for o in ans["tables"] if o is not t and o["sheet"] == t["sheet"]]
            ok = clean(t, others, blocks); g = "cạnh nhau ngang" if side_by_side(t, ans["tables"]) else "còn lại"
            tab[g][1] += 1; tab[g][0] += ok
            if not ok:
                near = [r for sh, r in blocks if sh == t["sheet"] and inter(range_boundaries(r), range_boundaries(t["range"]))]
                fails.append((x.stem[:12], t["id"], t["range"], g, near))
    print("đủ nội dung:", {k: f"{a}/{b}" for k, (a, b) in cov.items()})
    print("ô ngoài mọi khối:", un, "| ô trong hơn một khối:", ov)
    print("tách bảng sạch:", {k: f"{a}/{b}" for k, (a, b) in tab.items()}, "| tổng", sum(a for a, b in tab.values()), "/", sum(b for a, b in tab.values()))
    for f in fails: print("  không sạch:", f)
    (OUT / "result.json").write_text(json.dumps({"coverage": cov, "uncovered": un, "overlap": ov, "tables": tab, "fails": fails}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
