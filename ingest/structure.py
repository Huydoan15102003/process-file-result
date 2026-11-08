"""Step 3b: the LLM proposes how a sheet is laid out, code checks the proposal against the cells.

The parser (ingest/excel.py) keeps every value; it does not have to understand the layout.
Here the LLM reads a sparse view of the sheet (only non-empty cells, with addresses) and
proposes regions: tables with header and column names, label/value forms, titles, notes.
Code then checks what can be checked: addresses exist, nothing was left out, and totals
add up. The admin confirms or corrects the result; the correction is remembered (later step).
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import column_index_from_string, range_boundaries

from ingest.excel import Cell, Sheet, _shows_empty, parse_xlsx
from llm import chat_json

MAX_ROWS = 60  # rows sent per sheet; longer sheets send the head and the tail

SCHEMA = {
    "type": "object",
    "properties": {
        "regions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "range": {"type": "string"},
                    "kind": {"type": "string", "enum": ["table", "label_value_pairs", "title", "free_text", "footnotes"]},
                    "what_it_is": {"type": "string"},
                    "about_range": {"type": "string"},
                    "header_rows": {"type": "array", "items": {"type": "integer"}},
                    "columns": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"col": {"type": "string"}, "name": {"type": "string"}},
                            "required": ["col", "name"],
                            "additionalProperties": False,
                        },
                    },
                    "special_rows": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "row": {"type": "integer"},
                                "kind": {
                                    "type": "string",
                                    "enum": ["section_heading", "subtotal_or_total", "adjustment_or_tax_below_total", "footnote"],
                                },
                            },
                            "required": ["row", "kind"],
                            "additionalProperties": False,
                        },
                    },
                    "pairs": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {"label_cell": {"type": "string"}, "value_cell": {"type": "string"}},
                            "required": ["label_cell", "value_cell"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["range", "kind", "what_it_is", "about_range", "header_rows", "columns", "special_rows", "pairs"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["regions"],
    "additionalProperties": False,
}

SYSTEM = """You read one spreadsheet sheet and describe its layout. You get only the non-empty cells, one line per row, as ADDRESS=value.
A merged cell is written as its range (J20:U20=...). Text is in quotes, numbers are bare, ƒ marks a formula result, ~~ marks strikethrough, [b] bold, [color] coloured font, [hidden] a hidden row or column.

Cut the sheet into regions. Each region has a range (like B19:AJ44) and a kind:
- table: a header row (or 2-3 header rows) and data rows under it. Give header_rows, and columns: for every column that holds data, its letter and its name taken from the header. Data rows are not listed. List only special_rows: section_heading (a line that names the group below), subtotal_or_total, adjustment_or_tax_below_total (discount, tax, special price under a total), footnote.
- label_value_pairs: a form where a label sits beside or above its value ("Date:" → a date). Give pairs with label_cell and value_cell as single addresses.
- title, free_text, footnotes: give only range and what_it_is.
about_range: for footnotes and free_text that state a rule or condition (validity, exclusions, minimums), the range of the table the rule applies to; otherwise "".
Use empty arrays for the fields a kind does not use. Every non-empty cell should fall in some region. Regions must not overlap.
what_it_is: a few words in the sheet's language saying what the region is. Never invent addresses: use only addresses that appear in the input."""


def _show(c: Cell) -> str:
    v = c.value
    if isinstance(v, (dt.datetime, dt.date)):
        s = v.date().isoformat() if isinstance(v, dt.datetime) else v.isoformat()
    elif isinstance(v, str):
        s = json.dumps(v if len(v) <= 60 else v[:60] + "…", ensure_ascii=False)
    else:
        s = str(v)
    if c.uncached:
        s = "?"
    flags = ""
    if c.formula and not c.uncached:
        flags += "ƒ"
    if c.strike:
        flags += "~~"
    if c.bold:
        flags += "[b]"
    if c.font_color and c.font_color.startswith("FF") and c.font_color not in ("FF000000",):
        flags += "[color]"
    if c.row_hidden or c.col_hidden:
        flags += "[hidden]"
    return s + flags


def sheet_view(sheet: Sheet, max_rows: int = MAX_ROWS) -> str:
    rows: dict[int, list[Cell]] = {}
    for c in sheet.cells.values():
        if c.value is None and not c.uncached or _shows_empty(c):
            continue
        rows.setdefault(c.row, []).append(c)
    nums = sorted(rows)
    if len(nums) > max_rows:
        head, tail = nums[: max_rows - 15], nums[-15:]
        nums = head + [None] + tail
    lines = [f"Sheet {sheet.name!r}, used range {sheet.used_range}"]
    for r in nums:
        if r is None:
            lines.append(f"... {len(rows) - max_rows + 1} rows not shown, they look like the rows around them ...")
            continue
        parts = []
        for c in sorted(rows[r], key=lambda c: c.col):
            parts.append(f"{c.merge_range or c.addr}={_show(c)}")
        lines.append(f"r{r}: " + " | ".join(parts))
    return "\n".join(lines)


def propose(sheet: Sheet) -> tuple[dict | None, dict]:
    return chat_json(SYSTEM, sheet_view(sheet), SCHEMA, max_tokens=6000)


ADDR = re.compile(r"^([A-Z]{1,3})([0-9]+)$")


def _num(c: Cell | None):
    if c is None or isinstance(c.value, bool) or not isinstance(c.value, (int, float, Decimal)):
        return None
    return Decimal(str(c.value))


def check(sheet: Sheet, proposal: dict) -> list[str]:
    """What code can verify. Each line starts with OK, WARN or ERROR."""
    out: list[str] = []
    anchor = {}  # every address inside a merge -> its anchor
    for rng in sheet.merged:
        c1, r1, c2, r2 = range_boundaries(rng)
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                anchor[f"{get_column_letter(c)}{r}"] = rng.split(":")[0]

    def cell(addr: str) -> Cell | None:
        addr = addr.split(":")[0]
        return sheet.cells.get(anchor.get(addr, addr))

    covered: set[str] = set()
    boxes = []
    for i, reg in enumerate(proposal.get("regions", []), 1):
        name = f"region {i} {reg['range']} ({reg['kind']})"
        try:
            c1, r1, c2, r2 = range_boundaries(reg["range"])
        except (ValueError, TypeError):
            out.append(f"ERROR {name}: range is not an address")
            continue
        for j, (b1, s1, b2, s2, other) in enumerate(boxes):
            if c1 <= b2 and b1 <= c2 and r1 <= s2 and s1 <= r2:
                out.append(f"WARN {name}: overlaps {other}")
        boxes.append((c1, r1, c2, r2, name))
        inside = [c for c in sheet.cells.values() if r1 <= c.row <= r2 and c1 <= c.col <= c2]
        covered.update(c.addr for c in inside)

        if reg["kind"] == "table":
            for hr in reg["header_rows"]:
                if not (r1 <= hr <= r2) or not any(c.row == hr and isinstance(c.value, str) for c in inside):
                    out.append(f"ERROR {name}: header row {hr} has no text inside the region")
            for col in reg["columns"]:
                letter = col["col"].upper()
                if not re.fullmatch(r"[A-Z]{1,3}", letter) or not (c1 <= column_index_from_string(letter) <= c2):
                    out.append(f"ERROR {name}: column {col['col']} is outside the region")
                    continue
                heads = [_text(cell(f"{letter}{hr}")) for hr in reg["header_rows"]]
                if col["name"] and not any(h and (col["name"] in h or h in col["name"]) for h in heads):
                    out.append(f"WARN {name}: column {letter} named {col['name']!r}, header cells say {heads}")
            special = {s["row"]: s["kind"] for s in reg["special_rows"]}
            for row in special:
                if not (r1 <= row <= r2):
                    out.append(f"ERROR {name}: special row {row} is outside the region")
            out += _check_totals(name, reg, inside, special, r1, r2)
        elif reg["kind"] == "label_value_pairs":
            for p in reg["pairs"]:
                for key in ("label_cell", "value_cell"):
                    a = p[key]
                    if not ADDR.match(a.split(":")[0]) or cell(a) is None:
                        out.append(f"ERROR {name}: {key} {a} is empty or not an address")

    missed = [c.addr for c in sheet.cells.values() if c.addr not in covered and not _shows_empty(c) and c.value is not None]
    if missed:
        out.append(f"WARN {len(missed)} non-empty cells are in no region: {', '.join(missed[:12])}")
    else:
        out.append("OK every non-empty cell is in a region")
    return out


def _text(c: Cell | None) -> str:
    return "" if c is None or c.value is None else str(c.value).strip()


def _check_totals(name, reg, inside, special, r1, r2) -> list[str]:
    """A subtotal/total should equal the sum of the data rows above it, column by column."""
    out = []
    by_row: dict[int, list[Cell]] = {}
    for c in inside:
        by_row.setdefault(c.row, []).append(c)
    start = max(reg["header_rows"], default=r1 - 1) + 1
    for row in range(start, r2 + 1):
        if special.get(row) != "subtotal_or_total":
            continue
        for tc in by_row.get(row, []):
            total = _num(tc)
            if total is None:
                continue
            parts = [
                _num(c)
                for r in range(start, row)
                if r not in special
                for c in by_row.get(r, [])
                if c.col == tc.col and _num(c) is not None
            ]
            if not parts:
                continue
            s = sum(parts)
            verdict = "OK" if abs(s - total) < Decimal("0.5") else "WARN"
            out.append(f"{verdict} {name}: total {tc.addr}={total}, sum of {len(parts)} rows above = {s}")
        if any(_num(c) is not None for c in by_row.get(row, [])):
            start = row + 1
    return out


if __name__ == "__main__":
    src = Path(sys.argv[1])
    wb = parse_xlsx(src)
    sheet = next(s for s in wb.sheets if len(sys.argv) < 3 or s.name == sys.argv[2])
    view = sheet_view(sheet)
    print(f"view: {len(view)} chars")
    proposal, meta = propose(sheet)
    print("meta:", json.dumps(meta, ensure_ascii=False))
    if proposal is None:
        sys.exit(1)
    print(json.dumps(proposal, ensure_ascii=False, indent=1))
    print("\n".join(check(sheet, proposal)))
    out = Path("out/structure")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{src.stem}__{sheet.name}.json").write_text(
        json.dumps({"view": view, "meta": meta, "proposal": proposal, "checks": check(sheet, proposal)}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
