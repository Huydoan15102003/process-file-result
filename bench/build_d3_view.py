"""Data for the /xlsx-view screen: each D3 workbook's cells (value, fill, bold, merged, widths) and what each tool drew as tables.
    .venv/bin/python -m bench.build_d3_view        -> out/d3_view/<file>.json
Only reads files the tools already produced (out/d3_llm, out/ui/xlsx_tools) and runs ks-xlsx-parser as-is; nothing is scored here."""
import json, re, sys
from pathlib import Path
import openpyxl
from bench.eval_d3_complex import KS, run_child, scope

OUT = Path("out/d3_view"); OUT.mkdir(parents=True, exist_ok=True)
UI = Path("out/ui/xlsx_tools"); LLM = Path("out/d3_llm")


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
    return {"name": ws.title, "rows": ws.max_row, "cols": ws.max_column, "cells": cells, "merged": [str(m) for m in ws.merged_cells.ranges],
            "widths": {str(ci(k)): w for k, w in widths.items()}}


for x in scope():
    wb = openpyxl.load_workbook(x, data_only=True)
    d = {"file": x.stem, "sheets": [sheet_of(ws) for ws in wb.worksheets], "tools": {}}
    ks = json.loads(run_child("ks_xlsx_parser", KS, str(x)))
    d["tools"]["ks"] = [{"sheet": c["sheet"], "range": c["range"], "kind": "bảng" if "TABLE" in c["type"] or "MIXED" in c["type"] else "chữ"} for c in ks if c["range"]]
    raw = (LLM / f"{x.stem}.raw.txt").read_text(encoding="utf-8")
    d["tools"]["llm"] = [{"sheet": t["sheet"], "range": t["range"], "kind": "bảng"} for t in json.loads(re.search(r"\{.*\}", raw, re.S).group(0))["tables"]]
    h = (UI / x.stem / "docling.html").read_text(encoding="utf-8")
    d["tools"]["docling"] = [{"html": t} for t in re.findall(r"<table>.*?</table>", h, re.S)]
    (OUT / f"{x.stem}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print(x.stem, {k: len(v) for k, v in d["tools"].items()})
