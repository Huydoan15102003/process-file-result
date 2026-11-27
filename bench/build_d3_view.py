"""Data for the /xlsx-view screen: each D3 workbook's cells (value, fill, bold, merged, widths) and what each tool drew as tables.
    .venv/bin/python -m bench.build_d3_view        -> out/d3_view/<file>.json
Only reads files the tools already produced (out/d3_llm, out/ui/xlsx_tools, out/d3_ocr) and runs ks-xlsx-parser as-is; nothing is scored here.
Also per file: comments (openpyxl), text in drawings / text boxes (bench.xlsx_drawing_text), text OCR read from embedded pictures."""
import datetime, json, re, sys, zipfile
from pathlib import Path
import openpyxl
from openpyxl.utils import get_column_letter, range_boundaries
from bench.eval_d3_complex import KS, norm, run_child, scope
from bench import xlsx_drawing_text

OUT = Path("out/d3_view"); OUT.mkdir(parents=True, exist_ok=True)
UI = Path("out/ui/xlsx_tools"); LLM = Path("out/d3_llm"); OCR_IMG = Path("out/d3_ocr/ovis_A4.json")


def colour(c):
    rgb = getattr(c, "rgb", None) if c is not None and getattr(c, "type", "") == "rgb" else None
    return "#" + rgb[-6:] if isinstance(rgb, str) and len(rgb) >= 6 and rgb[-6:] != "000000" else None


def sheet_of(ws):
    cells = []
    for row in ws.iter_rows():
        for c in row:
            if c.value in (None, ""):
                fill = colour(c.fill.fgColor) if c.fill and c.fill.fill_type == "solid" else None
                if fill: cells.append([c.row, c.column, "", fill, 0, 0])
                continue
            fill = colour(c.fill.fgColor) if c.fill and c.fill.fill_type == "solid" else None
            cells.append([c.row, c.column, str(c.value), fill, int(bool(c.font and c.font.b)), int(bool(c.font and c.font.strike))])
    widths = {k: v.width for k, v in ws.column_dimensions.items() if v.width}
    from openpyxl.utils import column_index_from_string as ci
    return {"name": ws.title, "rows": max((c[0] for c in cells), default=1), "cols": ws.max_column, "cells": cells, "merged": [str(m) for m in ws.merged_cells.ranges],
            "widths": {str(ci(k)): w for k, w in widths.items()}}


EST = Path.home() / "Downloads" / "estimate10_xlsx"
for x in scope() + [EST / f"Estimate_{n:02d}.xlsx" for n in range(1, 10)]:
    wb = openpyxl.load_workbook(x, data_only=True)
    wbf = openpyxl.load_workbook(x)  # formulas as written
    dr = xlsx_drawing_text.read(str(x))
    comments = [{"sheet": ws.title, "addr": c.coordinate, "text": c.comment.text.strip()} for ws in wb.worksheets for row in ws.iter_rows() for c in row if c.comment]
    with zipfile.ZipFile(x) as z:
        media = sorted(n for n in z.namelist() if n.startswith("xl/media/"))
    ocr = json.loads(OCR_IMG.read_text(encoding="utf-8")) if x.stem.startswith("A4_") and OCR_IMG.exists() else {}
    sheets = [sheet_of(ws) for ws in wb.worksheets]
    for sh, wf in zip(sheets, wbf.worksheets):
        sh["formulas"] = [[c.row, c.column, c.value] for r in wf.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("=")]
        sh["formats"] = {f"{c.row},{c.column}": c.number_format for r in wf.iter_rows() for c in r if c.value not in (None, "") and c.number_format != "General"}
    d = {"file": x.stem, "sheets": sheets, "tools": {},
         "extras": {"comments": comments, "shapes": dr["shapes"], "pictures": dr["pictures"],
                    "images": [{"name": n.split("/")[-1], "ocr": ocr.get(n)} for n in media]}}
    ks = json.loads(run_child("ks_xlsx_parser", KS, str(x)))
    T_ks = norm("".join(c["text"] or "" for c in ks))
    def shown(v):  # the value as a reader prints it: whole floats as integers, datetimes as dates
        v = v.date() if isinstance(v, datetime.datetime) else v
        return int(v) if isinstance(v, float) and v.is_integer() else v
    miss = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.value not in (None, "") and norm(str(shown(c.value))) not in T_ks: miss.append({"sheet": ws.title, "addr": c.coordinate, "text": str(shown(c.value))})
    d["combo"] = {"cells_ks_missed": miss, "shapes_ks_missed": [t for t in dr["shapes"] if norm(t) not in T_ks],
                  "comments_ks_missed": [c for c in comments if norm(c["text"]) not in T_ks]}
    d["tools"]["ks"] = [{"sheet": c["sheet"], "range": c["range"], "kind": "bảng" if "TABLE" in c["type"] or "MIXED" in c["type"] else "chữ"} for c in ks if c["range"]]
    if (LLM / f"{x.stem}.raw.txt").exists():  # the 9 Estimate workbooks are read by Excel tools only: no LLM, no OCR
        raw = (LLM / f"{x.stem}.raw.txt").read_text(encoding="utf-8")
        d["tools"]["llm"] = [{"sheet": t["sheet"], "range": t["range"], "kind": "bảng"} for t in json.loads(re.search(r"\{.*\}", raw, re.S).group(0))["tables"]]
    h = (UI / x.stem / "docling.html").read_text(encoding="utf-8")
    d["tools"]["docling"] = [{"html": t} for t in re.findall(r"<table>.*?</table>", h, re.S)]
    t = UI / x.stem
    cal = json.loads((t / "calamine.json").read_text(encoding="utf-8"))["sheets"]
    d["tools"]["calamine"] = [{"sheet": q["sheet"], "rows": q["rows"], "merged": q["merged"]} for q in cal]
    d["tools"]["pandas"] = [{"sheet": q["sheet"], "rows": q["rows"]} for q in json.loads((t / "pandas_calamine.json").read_text(encoding="utf-8"))["sheets"]]
    ex = json.loads((t / "exstruct_light.json").read_text(encoding="utf-8"))["sheets"]
    d["tools"]["exstruct"] = [{"sheet": n, "rows": q["rows"], "tables": q.get("table_candidates", []), "shapes": [h["text"] for h in q.get("shapes", []) if h.get("text")]} for n, q in ex.items()]
    d["tools"]["unstructured"] = json.loads((t / "unstructured.json").read_text(encoding="utf-8"))
    d["tools"]["markitdown"] = (t / "markitdown.md").read_text(encoding="utf-8")
    if (t / "ocr_render.md").exists() and not x.stem.startswith("Estimate"):
        d["tools"]["ocr"] = (t / "ocr_render.md").read_text(encoding="utf-8")
    # the three tools' own output, joined by cell address: ks gives the blocks, calamine the value of each cell,
    # openpyxl the formula, number format, fill / bold / strike-through and merged ranges. Nothing is computed or decided here.
    cal_rows = {q["sheet"]: q["rows"] for q in cal}
    merged_of = {sh["name"]: sh["merged"] for sh in sheets}
    cellmeta = {sh["name"]: {(c[0], c[1]): c for c in sh["cells"]} for sh in sheets}
    fml = {sh["name"]: {(r, c): f for r, c, f in sh["formulas"]} for sh in sheets}
    nfm = {sh["name"]: sh["formats"] for sh in sheets}
    three = {"files": x.name, "blocks": [], "comments": comments}
    for b in d["tools"]["ks"]:
        c1, r1, c2, r2 = range_boundaries(b["range"]); rows = cal_rows.get(b["sheet"], []); cells = []
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                v = rows[r - 1][c - 1] if r - 1 < len(rows) and c - 1 < len(rows[r - 1]) else None
                f = fml[b["sheet"]].get((r, c))
                if v in (None, "") and not f: continue
                m = cellmeta[b["sheet"]].get((r, c)); cell = {"addr": f"{get_column_letter(c)}{r}", "value": v}
                if f: cell["formula"] = f
                if nfm[b["sheet"]].get(f"{r},{c}"): cell["number_format"] = nfm[b["sheet"]][f"{r},{c}"]
                if m and m[3]: cell["fill"] = m[3]
                if m and m[4]: cell["bold"] = True
                if m and m[5]: cell["strike"] = True
                cells.append(cell)
        mr = [m for m in merged_of[b["sheet"]] if (lambda q: not (q[2] < c1 or q[0] > c2 or q[3] < r1 or q[1] > r2))(range_boundaries(m))]
        three["blocks"].append({"sheet": b["sheet"], "range": b["range"], "kind": b["kind"], "cells": cells, "merged_ranges": mr})
    cap = lambda txt: txt if len(txt) < 400_000 else txt[:400_000] + "\n… (cắt bớt)"
    d["raw"] = {"three": json.dumps(three, ensure_ascii=False, indent=1),
                "ks": json.dumps(ks, ensure_ascii=False, indent=1),
                "docling": (t / "docling.md").read_text(encoding="utf-8"),
                "calamine": (t / "calamine.json").read_text(encoding="utf-8"),
                "pandas": (t / "pandas_calamine.json").read_text(encoding="utf-8"),
                "exstruct": (t / "exstruct_lo.json").read_text(encoding="utf-8"),
                "unstructured": (t / "unstructured.json").read_text(encoding="utf-8"),
                "markitdown": d["tools"]["markitdown"], "extra": json.dumps(d["extras"], ensure_ascii=False, indent=1)}
    if "ocr" in d["tools"]: d["raw"]["ocr"] = d["tools"]["ocr"]
    if (LLM / f"{x.stem}.raw.txt").exists(): d["raw"]["llm"] = (LLM / f"{x.stem}.raw.txt").read_text(encoding="utf-8")
    d["raw"] = {k: cap(v) for k, v in d["raw"].items()}
    (OUT / f"{x.stem}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(x.stem, {k: len(v) for k, v in d["tools"].items()})
