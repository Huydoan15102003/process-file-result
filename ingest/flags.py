"""Flags on what may be wrong or out of date in a workbook, found from the file alone (step 1).

Group A of docs/mo_hinh_du_lieu.md: every flag comes from a fact the file records (hidden,
strikethrough, a formula without a saved result) or from comparing a cell with the other cells
of its own table column. No word lists and no meaning of headers: a column is "mostly numbers"
or "mostly the same formula", never "a price column". A flag is a question for the admin, not a
fix: code does not change or drop the value.

    python -m ingest.flags <out.json> <file.xlsx> [...]
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path

from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries

from ingest.excel import REF, Block, Cell, Sheet, Workbook, _shows_empty, formula_shape, parse_xlsx

MIN_PEERS = 3  # a column needs at least this many cells of one kind before one cell can be "odd" against them
PLAIN_NUMBER = re.compile(r"[+-]?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?")


@dataclass
class Flag:
    kind: str
    file: str
    sheet: str
    cells: list[str]
    reason: str
    block: str | None = None
    detail: dict = field(default_factory=dict)


def flags(wb: Workbook) -> list[Flag]:
    out: list[Flag] = []
    for s in wb.sheets:
        out += _sheet_facts(wb.source, s)
        for b in s.blocks:
            if b.kind == "table":
                out += _columns(wb.source, s, b)
        out += _layout(wb.source, s)
    out += _marks(wb)
    return out


def _filled(c: Cell | None) -> bool:
    return c is not None and (c.formula is not None or not _shows_empty(c))


def _number(c: Cell) -> bool:
    return isinstance(c.value, (int, float, Decimal)) and not isinstance(c.value, bool)


def _own_column(c: Cell) -> bool:
    """A formula that only reads its own column (a total, tax or running sum under the items)."""
    cols = {m.group(1).lstrip("$") for m in REF.finditer(c.formula or "")}
    return cols == {c.addr.rstrip("0123456789")}


def _sheet_facts(file: str, s: Sheet) -> list[Flag]:
    """What the file itself says: hidden sheet / rows / columns, strikethrough, no saved result."""
    out = []
    filled = [c for c in s.cells.values() if _filled(c)]
    if s.state != "visible" and filled:
        out.append(Flag("hidden", file, s.name, [s.used_range or ""], f"sheet is {s.state}"))
    rows: dict[int, list[str]] = {}
    cols: dict[int, list[str]] = {}
    for c in filled:
        if c.row_hidden:
            rows.setdefault(c.row, []).append(c.addr)
        if c.col_hidden:
            cols.setdefault(c.col, []).append(c.addr)
    out += [Flag("hidden", file, s.name, a, f"row {r} is hidden") for r, a in sorted(rows.items())]
    out += [Flag("hidden", file, s.name, a, f"column {get_column_letter(k)} is hidden") for k, a in sorted(cols.items())]
    for c in sorted(filled, key=lambda c: (c.row, c.col)):
        if c.strike:
            out.append(Flag("struck", file, s.name, [c.addr], "strikethrough"))
        if c.uncached:
            out.append(Flag("uncached", file, s.name, [c.addr], "formula has no saved result", detail={"formula": c.formula}))
    return out


def _columns(file: str, s: Sheet, b: Block) -> list[Flag]:
    """Each cell against the other data cells of its column in the same table."""
    out = []
    odd_text: dict[int, list[Cell]] = {}  # row -> text cells in columns that are mostly numbers
    data_rows = [r for r in b.rows if r.kind == "data"]
    for letter in sorted({k for r in data_rows for k in r.cells}, key=lambda k: (len(k), k)):
        cells = [s.cells.get(r.cells[letter]) for r in data_rows if letter in r.cells]
        cells = [c for c in cells if _filled(c) and not c.merge_range]
        if not cells:
            continue

        def flag(kind, c, reason, **detail):
            out.append(Flag(kind, file, s.name, [c.addr], reason, b.id, detail))

        formulas = [c for c in cells if c.formula]
        shapes = Counter(formula_shape(c.formula, c.row) for c in formulas)
        if formulas and shapes.most_common(1)[0][1] >= MIN_PEERS:
            usual = shapes.most_common(1)[0][0]
            for c in formulas:
                if shapes[formula_shape(c.formula, c.row)] == 1 and not _own_column(c):
                    flag("formula_odd", c, f"formula differs from the {shapes[usual]} others in column {letter}",
                         formula=c.formula, usual=usual)
            typed = [c for c in cells if not c.formula and _number(c)]
            if typed and len(formulas) >= MIN_PEERS and 3 * len(typed) <= len(formulas):
                for c in typed:
                    flag("typed_over", c, f"typed number among {len(formulas)} formulas in column {letter}", value=str(c.value))

        numbers = [c for c in cells if _number(c)]
        texts = [c for c in cells if isinstance(c.value, str) and c.value.strip()]
        if len(numbers) >= MIN_PEERS and texts and 3 * len(texts) <= len(numbers):
            for c in texts:
                if PLAIN_NUMBER.fullmatch(unicodedata.normalize("NFKC", c.value).strip()):
                    flag("number_as_text", c, f"number stored as text in column {letter}", value=c.value)
                else:
                    odd_text.setdefault(c.row, []).append(c)

        pct = [c for c in numbers if "%" in (c.number_format or "")]
        plain = [c for c in numbers if "%" not in (c.number_format or "")]
        if pct and plain:
            fewer = pct if len(pct) < len(plain) else plain
            for c in fewer:
                flag("percent_mixed", c, f"column {letter} has {len(pct)} cells in % format and {len(plain)} not",
                     value=str(c.value), format=c.number_format)
    for row, cs in sorted(odd_text.items()):
        what = "text" if len(cs) == 1 else f"{len(cs)} text cells"
        out.append(Flag("type_odd", file, s.name, [c.addr for c in cs], f"row {row}: {what} where the columns are mostly numbers",
                        b.id, {"value": " | ".join(str(c.value) for c in cs)}))
    return out


def _label_value(s: Sheet, b: Block) -> bool:
    """Two columns, the first all text: label / value pairs (a form), which have no header row."""
    c1, r1, c2, r2 = range_boundaries(b.range)
    labels = [c for c in s.cells.values() if c.col == c1 and r1 <= c.row <= r2 and _filled(c)]
    return c2 - c1 == 1 and bool(labels) and all(isinstance(c.value, str) for c in labels)


def _layout(file: str, s: Sheet) -> list[Flag]:
    """Tables without a header row, and tables that touch each other with no blank line or column between."""
    out = []
    tables = [b for b in s.blocks if b.kind == "table"]
    for b in tables:
        if not b.header_rows and not _label_value(s, b):
            out.append(Flag("layout_ambiguous", file, s.name, [b.range], "no header row found", b.id))
    boxes = [(b, range_boundaries(b.range)) for b in s.blocks]
    for i, (b1, (c1, r1, c2, r2)) in enumerate(boxes):
        for b2, (d1, q1, d2, q2) in boxes[i + 1:]:
            side = (c2 + 1 == d1 or d2 + 1 == c1) and r1 <= q2 and q1 <= r2
            stacked = (r2 + 1 == q1 or q2 + 1 == r1) and c1 <= d2 and d1 <= c2
            if (side or stacked) and "table" in (b1.kind, b2.kind):
                out.append(Flag("layout_ambiguous", file, s.name, [b1.range, b2.range],
                                "two blocks touch with no blank row or column between", b1.id,
                                {"other_block": b2.id}))
    return out


def _marks(wb: Workbook) -> list[Flag]:
    """A note mark with no cell pointing at it, or a cell pointing at a mark no note in the file has.
    A note may sit on another sheet than the cell that points at it. Marks are the parser's
    (※1, ※①): other mark styles are not seen yet."""
    out = []
    notes = {n.mark: (s.name, n) for s in wb.sheets for n in s.notes if n.mark and n.mark != "comment"}
    pointed = {m for s in wb.sheets for c in s.cells.values() for m in c.note_marks
               if not (m in notes and notes[m][1].addr == c.addr and notes[m][0] == s.name)}
    for mark, (sheet, n) in notes.items():
        if mark not in pointed:
            out.append(Flag("mark_unpaired", wb.source, sheet, [n.addr], f"note ※{mark} is not referenced by any cell"))
    for s in wb.sheets:
        for c in sorted(s.cells.values(), key=lambda c: (c.row, c.col)):
            for m in c.note_marks:
                if m not in notes:
                    out.append(Flag("mark_unpaired", wb.source, s.name, [c.addr], f"cell refers to ※{m}, no such note in the file"))
    return out


def main(out: Path, files: list[Path]) -> None:
    found = [f for path in files for f in flags(parse_xlsx(path))]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps([asdict(f) for f in found], ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"{len(found)} flags -> {out}")
    for kind, n in Counter(f.kind for f in found).most_common():
        print(f"  {kind:18} {n}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), [Path(a) for a in sys.argv[2:]])
