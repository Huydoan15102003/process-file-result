"""D4: the D3 method (ks-xlsx-parser blocks + python-calamine values + openpyxl formulas, joined by cell address) on the
14 D4 formula workbooks. Same blocks, same join and same "clean table" rule as bench.eval_d3_pipeline; scored against
the answer next to each workbook.

    .venv/bin/python -m bench.eval_d4_d3method      -> out/d4_d3method/<file>.json (blocks with their cells), result.json

Measured:
    tables      each answer table: is there a block that holds it cleanly (the D3 rule), split by tables placed side
                by side and the rest
    cells       cells with a value outside every block / in more than one block
    formulas    formula cells inside a block, with their formula text (openpyxl) and saved value (calamine);
                formulas that refer to a cell outside their own block (another sheet, another block, a name)
    stale       formula cells whose saved value is old: the method keeps the saved value, it does not recalculate
    ks alone    what ks-xlsx-parser itself writes for a formula cell (its text has no formula)
"""

import json
import re
from collections import defaultdict
from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter, range_boundaries
from bench.eval_d3_complex import KS, CalamineWorkbook, run_child  # eval_d3_complex puts python-calamine on the path
from bench.eval_d3_pipeline import clean, side_by_side

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "excel_fake" / "d4_formula"
OUT = ROOT / "out" / "d4_d3method"
REF = re.compile(r"(?:(?:'([^']+)'|([^\W\d][\w.]*))!)?\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?")


def refs_leave_block(formula: str, sheet: str, box: tuple, names: set[str]) -> list[str]:
    """References of a formula that point outside its block: another sheet, an external book, a defined name,
    or a cell of the same sheet outside the block's range."""
    f = re.sub(r'"[^"]*"', '""', formula.replace("_xlfn.", "").replace("_xlws.", "").replace("_xlpm.", ""))
    out = []
    if re.search(r"\[\d+\]", f):
        out.append("liên kết ngoài")
    out += [f"tên {n}" for n in names if re.search(rf"(?<![\w.]){re.escape(n)}(?![\w(])", f)]
    for m in REF.finditer(f):
        sh = m.group(1) or m.group(2)
        if sh and sh != sheet:
            out.append(f"sheet {sh}")
            continue
        c1, r1 = openpyxl.utils.column_index_from_string(m.group(3)), int(m.group(4))
        c2 = openpyxl.utils.column_index_from_string(m.group(5)) if m.group(5) else c1
        r2 = int(m.group(6)) if m.group(6) else r1
        if c1 < box[0] or r1 < box[1] or c2 > box[2] or r2 > box[3]:
            out.append(f"ô ngoài khối {m.group(0)}")
    if re.search(r"\b(INDIRECT|OFFSET)\(", f):
        out.append("INDIRECT / OFFSET (đích chỉ biết khi tính)")
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    tab = defaultdict(lambda: [0, 0])
    tot = defaultdict(int)
    fails, per_file = [], []
    for x in sorted(SRC.glob("*.xlsx")):
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        ks = json.loads(run_child("ks_xlsx_parser", KS, str(x)))
        blocks = [{"sheet": c["sheet"], "range": c["range"], "kind": "bảng" if "TABLE" in c["type"] or "MIXED" in c["type"] else "chữ",
                   "text": c["text"]} for c in ks if c["range"]]
        wf, wv = openpyxl.load_workbook(x), openpyxl.load_workbook(x, data_only=True)
        names = set(wf.defined_names.keys())
        cal = CalamineWorkbook.from_path(str(x))
        rows = {s: cal.get_sheet_by_name(s).to_python(skip_empty_area=False) for s in cal.sheet_names}
        stale = {(s["name"], c["addr"]) for s in ans["sheets"] for c in s["cells"] if c.get("stale")}
        f = {"file": x.name, "tables": [], "outside": 0, "overlap": 0, "formulas": 0, "formulas_in_block": 0,
             "formulas_leaving": 0, "stale": len(stale), "stale_flagged": 0, "examples": []}
        for ws in wv.worksheets:
            bb = [range_boundaries(b["range"]) for b in blocks if b["sheet"] == ws.title]
            for row in ws.iter_rows():
                for c in row:
                    if c.value in (None, ""):
                        continue
                    k = sum(b[0] <= c.column <= b[2] and b[1] <= c.row <= b[3] for b in bb)
                    f["outside"] += k == 0
                    f["overlap"] += k > 1
        # the join of D3: each ks block with every cell in it, value (calamine) + formula (openpyxl)
        joined = []
        for b in blocks:
            c1, r1, c2, r2 = range_boundaries(b["range"])
            ws, rr, cells = wf[b["sheet"]], rows.get(b["sheet"], []), []
            for r in range(r1, r2 + 1):
                for c in range(c1, c2 + 1):
                    v = rr[r - 1][c - 1] if r - 1 < len(rr) and c - 1 < len(rr[r - 1]) else None
                    raw = ws.cell(r, c).value
                    fx = raw.text if type(raw).__name__ == "ArrayFormula" else raw if isinstance(raw, str) and raw.startswith("=") else None
                    if v in (None, "") and not fx:
                        continue
                    cell = {"addr": f"{get_column_letter(c)}{r}", "value": v if not hasattr(v, "isoformat") else v.isoformat()}
                    if fx:
                        cell["formula"] = fx
                        leave = refs_leave_block(fx, b["sheet"], (c1, r1, c2, r2), names)
                        if leave:
                            cell["refs_outside_block"] = leave
                    cells.append(cell)
            joined.append({"sheet": b["sheet"], "range": b["range"], "kind": b["kind"], "cells": cells})
        seen = set()
        for b in joined:
            for c in b["cells"]:
                if "formula" in c and (b["sheet"], c["addr"]) not in seen:
                    seen.add((b["sheet"], c["addr"]))
                    f["formulas_in_block"] += 1
                    f["formulas_leaving"] += "refs_outside_block" in c
                    if "refs_outside_block" in c and len(f["examples"]) < 3:
                        f["examples"].append(f"{b['sheet']}!{c['addr']} {c['formula'][:50]} → {', '.join(c['refs_outside_block'])}")
        f["formulas"] = sum(1 for s in ans["sheets"] for c in s["cells"] if "formula" in c)
        for t in ans["tables"]:
            others = [range_boundaries(o["range"]) for o in ans["tables"] if o is not t and o["sheet"] == t["sheet"]]
            ok = clean(t, others, [(b["sheet"], b["range"]) for b in blocks])
            g = "cạnh nhau ngang" if side_by_side(t, ans["tables"]) else "còn lại"
            tab[g][1] += 1
            tab[g][0] += ok
            near = [b["range"] for b in blocks if b["sheet"] == t["sheet"] and not (lambda p, q: p[2] < q[0] or q[2] < p[0] or p[3] < q[1] or q[3] < p[1])(range_boundaries(b["range"]), range_boundaries(t["range"]))]
            f["tables"].append({"sheet": t["sheet"], "range": t["range"], "title": t.get("title", ""), "clean": ok, "group": g, "ks_blocks": near})
            if not ok:
                fails.append((x.stem[:14], t["sheet"], t["range"], g, near))
        ks_formula_text = [b["text"] for b in blocks if "[=]" in (b["text"] or "")]
        f["ks_formula_marker_example"] = (ks_formula_text[0][:200] if ks_formula_text else "")
        for k in ("outside", "overlap", "formulas", "formulas_in_block", "formulas_leaving", "stale"):
            tot[k] += f[k]
        per_file.append(f)
        (OUT / f"{x.stem}.json").write_text(json.dumps({"file": x.name, "ks": blocks, "joined": joined,
                                                        "cal_rows": [{"sheet": s, "rows": [[None if v == "" else (v.isoformat() if hasattr(v, "isoformat") else v) for v in r] for r in rr]} for s, rr in rows.items()],
                                                        "result": f}, ensure_ascii=False, default=str), encoding="utf-8")
    res = {"tables": tab, "totals": tot, "files": per_file, "fails": fails}
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("bảng sạch:", {k: f"{a}/{b}" for k, (a, b) in tab.items()})
    print("ô ngoài mọi khối:", tot["outside"], "| ô trong hơn một khối:", tot["overlap"])
    print(f"công thức nằm trong khối: {tot['formulas_in_block']}/{tot['formulas']}; trỏ ra ngoài khối: {tot['formulas_leaving']}")
    print("số cũ: phương án giữ số đã lưu, phát hiện 0/" + str(tot["stale"]))
    for f in per_file:
        print(f"  {f['file'][:26]:28s} bảng sạch {sum(t['clean'] for t in f['tables'])}/{len(f['tables'])}  ngoài khối {f['outside']}  "
              f"công thức trong khối {f['formulas_in_block']}/{f['formulas']}, trỏ ra ngoài {f['formulas_leaving']}")
    for x in fails:
        print("  không sạch:", x)


if __name__ == "__main__":
    main()
