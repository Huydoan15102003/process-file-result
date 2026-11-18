"""A workbook as plain text for an LLM to read whole: every non-empty cell with its address, row by row.

Nothing is cut or summarised (the files this is for are small); only formulas that show nothing are left out. What a cell shows is what the reader sees:
dates as ISO dates, numbers rounded as their number format rounds them, the formula kept beside the value.
What the file says about a cell that its value does not is marked:

    [=...]      the cell's formula (its value is the saved result, or one computed by code: [=... computed])
    [hidden]    the row or the column is hidden
    [not printed]  outside the sheet's print area (a print area is set and the cell is not in it)
    [struck]    strikethrough
    [comment: ...]

Text boxes and other drawn shapes are listed after the cells, with the cell they are anchored at.

    python -m ingest.sheet_text <file.xlsx>   -> prints the text
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from decimal import ROUND_HALF_UP, Decimal

from openpyxl.utils.cell import range_boundaries

from ingest.excel import Cell, Sheet, Workbook, _shows_empty, parse_xlsx


def _decimals(fmt: str | None) -> int | None:
    """Decimal places the number format shows, from its first section; None when it shows the number as is."""
    if not fmt:
        return None
    sec = re.sub(r'"[^"]*"|\[[^\]]*\]|\\.', "", fmt).split(";")[0]
    if not re.search(r"[0#]", sec):
        return None
    m = re.search(r"[0#]\.([0#]+)", sec)
    return len(m.group(1)) if m else 0


def shown(c: Cell) -> str:
    """What the cell shows."""
    v = c.value
    if isinstance(v, dt.datetime):
        return v.date().isoformat() if v.time() == dt.time(0) else v.isoformat(sep=" ")
    if isinstance(v, (dt.date, dt.time)):
        return v.isoformat()
    if isinstance(v, bool) or v is None:
        return "" if v is None else str(v).upper()
    if isinstance(v, (int, float, Decimal)):
        d = Decimal(str(v)) if isinstance(v, int) else v if isinstance(v, Decimal) else Decimal(format(v, ".15g"))
        n = _decimals(c.number_format)
        pct = c.number_format and "%" in re.sub(r'"[^"]*"', "", c.number_format.split(";")[0])
        if pct:
            d = d * 100
        if n is not None:
            d = d.quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP)
        s = format(d, "f") if n is not None else format(d.normalize(), "f")
        return s + ("%" if pct else "")
    return " ".join(str(v).split("\n")).strip()


def _in_print(sh: Sheet, c: Cell) -> bool:
    if not sh.print_area:
        return True
    for part in sh.print_area.split(","):
        try:
            c1, r1, c2, r2 = range_boundaries(part.strip())
        except ValueError:
            return True
        if None in (c1, r1, c2, r2) or (c1 <= c.col <= c2 and r1 <= c.row <= r2):
            return True
    return False


def cell_text(sh: Sheet, c: Cell) -> str:
    marks = []
    if c.formula:
        marks.append(f"[{c.formula}{' computed' if c.computed else ''}]")
    if c.row_hidden or c.col_hidden:
        marks.append("[hidden]")
    if not _in_print(sh, c):
        marks.append("[not printed]")
    if c.strike:
        marks.append("[struck]")
    if c.comment:
        marks.append(f"[comment: {' '.join(c.comment.split())}]")
    val = "" if _shows_empty(c) else shown(c)
    if c.uncached and not c.computed:
        val = "(no saved value)"
    return " ".join([c.addr, val, *marks]).rstrip()


def sheet_text(sh: Sheet) -> str:
    head = f'=== sheet "{sh.name}"' + ("" if sh.state == "visible" else f" ({sh.state})")
    head += f", print area {sh.print_area}" if sh.print_area else ""
    out = [head + " ==="]
    rows: dict[int, list[Cell]] = {}
    for c in sh.cells.values():
        # a formula that shows nothing (a template line left blank) is left out: the reader sees nothing there
        if c.comment or not _shows_empty(c) or (c.uncached and not c.computed):
            rows.setdefault(c.row, []).append(c)
    for r in sorted(rows):
        out.append(" | ".join(cell_text(sh, c) for c in sorted(rows[r], key=lambda c: c.col)))
    for b in sh.text_boxes:
        out.append(f"text box at {b['anchor'] or '?'}: {' / '.join(b['text'].splitlines())}")
    return "\n".join(out)


def workbook_text(wb: Workbook) -> str:
    return "\n\n".join([f"##### file {wb.source}"] + [sheet_text(s) for s in wb.sheets])


if __name__ == "__main__":
    print(workbook_text(parse_xlsx(sys.argv[1])))
