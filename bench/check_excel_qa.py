"""Code-only checks of the small-file Excel Q&A path (no LLM): reading, the text the model reads, the answer check.

Builds made-up workbooks with the cases the path must handle (formula without a saved result, a date stored as a
plain number, hidden column, print area, number format rounding, strikethrough, comment) and asserts on them.

    python -m bench.check_excel_qa
"""

from __future__ import annotations

import datetime as dt
import tempfile
from pathlib import Path

import openpyxl
from openpyxl.comments import Comment
from openpyxl.styles import Font

from agent.excel_qa import check
from ingest.excel import parse_xlsx
from ingest.sheet_text import workbook_text


def make(path: Path) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Order"
    ws["A1"], ws["B1"] = "Issued", 46000            # a date stored as a plain number, General format
    ws["A2"], ws["B2"] = "Delivery", dt.date(2026, 3, 31)
    ws["A4"], ws["B4"], ws["C4"], ws["D4"], ws["E4"] = "Item", "Price", "Qty", "Amount", "Internal cost"
    rows = [("Desk", 12000, 3, 8000), ("Chair", 4500.4, 10, 3000), ("Lamp", 2980, 2, 1500)]
    for i, (name, price, qty, cost) in enumerate(rows, start=5):
        ws[f"A{i}"], ws[f"B{i}"], ws[f"C{i}"] = name, price, qty
        ws[f"D{i}"] = f"=B{i}*C{i}"                  # openpyxl saves no result: code must compute it
        ws[f"E{i}"] = cost
        ws[f"B{i}"].number_format = "#,##0"
    ws["A8"], ws["D8"] = "Total", "=SUM(D5:D7)"
    ws["A9"], ws["D9"] = "Old total", 99999
    ws["D9"].font = Font(strike=True)
    ws["A10"] = "Note"
    ws["A10"].comment = Comment("checked by sales", "x")
    ws["F5"] = "rate"
    ws["G5"], ws["G5"].number_format = 0.125, "0.0%"
    ws.column_dimensions["E"].hidden = True
    ws.print_area = "A1:D10"
    wb.create_sheet("Blank")
    wb.save(path)


def main() -> None:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "made_up_order.xlsx"
        make(p)
        wb = parse_xlsx(p)
        text = workbook_text(wb)
        print(text, "\n")
        s = wb.sheets[0]
        assert s.cells["D5"].computed and s.cells["D5"].value == 36000, s.cells["D5"]
        assert s.cells["D8"].value == 36000 + 45004 + 5960, s.cells["D8"].value   # 4500.4 x 10 = 45004
        assert "B6 4500 " in text, "price shown rounded as its format rounds it"
        assert "D8 86964 [=SUM(D5:D7) computed]" in text
        assert "E5 8000 [hidden] [not printed]" in text
        assert "D9 99999 [struck]" in text and "[comment: checked by sales]" in text
        assert "G5 12.5% [not printed]" in text
        assert "B2 2026-03-31" in text and "B1 46000" in text

        ok = lambda v, kind, *cells: check({"value": v, "kind": kind, "cells": [
            {"file": p.name, "sheet": "Order", "cell": c} for c in cells]}, [wb])
        assert ok(86964, "number", "D8")["check"] == "cell"
        assert ok(41960, "number", "D5", "D7")["check"] == "sum"
        assert ok(86964 - 36000, "number", "D8", "D5")["check"] == "computed"
        assert ok(12345, "number", "D8")["check"] == "mismatch"
        assert ok("Chair", "text", "A6")["check"] == "text"
        assert ok("Sofa", "text", "A6")["check"] == "mismatch"
        r = ok(46000, "date", "B1")
        assert (r["value"], r["check"]) == ("2025-12-09", "cell"), r          # serial converted by code
        r = ok("2025-12-08", "date", "B1")
        assert r["value"] == "2025-12-09" and r["notes"], r                   # a model's off-by-one date is replaced
        assert ok("NOT_IN_FILE", "not_in_file")["check"] == "not_in_file"
        assert ok(1, "number")["check"] == "no_cells"
        print("all checks passed")


if __name__ == "__main__":
    main()
