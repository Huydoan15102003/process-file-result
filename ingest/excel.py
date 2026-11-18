"""Excel (.xlsx) → IR.

The parser knows nothing about any business domain. It keeps what a person sees in the
workbook (values, formulas, merges, strikethrough, colours, comments, hidden rows, notes)
and cuts each sheet into blocks so an admin or the LLM can say which block is a master
table, a rule note or just a title. Every value is addressed as `file!sheet!A1`.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import unicodedata
import zipfile
from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from xml.etree import ElementTree as ET

import openpyxl
from openpyxl.cell.cell import MergedCell
from openpyxl.utils import get_column_letter

NOTE_START = re.compile(r"^\s*(※|＊|\*|注[\s:：）)]|注記|備考[:：])")
NOTE_MARK = re.compile(r"※\s*([0-9０-９]+|[①-⑳])")
# Matched after NFKC and with all spaces removed, so 「小　計」 and 「合 計」 count too. Only words
# any business uses; a domain's own total labels (a quote's 御見積金額 ...) come from its config
# (config/<domain>/layout.json, catalog.total_labels) through parse_xlsx(total_labels=...).
BASE_TOTAL_WORDS = ["小計", "合計", "総計", "計", "総額", "合計金額", "税込合計", "total", "subtotal", "grandtotal"]


def total_words(extra: list[str] | tuple[str, ...] = ()) -> re.Pattern:
    words = BASE_TOTAL_WORDS + [re.sub(r"\s+", "", unicodedata.normalize("NFKC", w)) for w in extra]
    return re.compile(r"^(" + "|".join(map(re.escape, words)) + r")([(].*[)])?$", re.I)


TOTAL_WORDS = total_words()
MARK_ONLY = re.compile(r"^\s*※\s*([0-9０-９]+|[①-⑳])\s*$")
NUMBER_TEXT = re.compile(r"^[¥￥]?\s*-?[0-9,]+(\.[0-9]+)?\s*(円)?\s*(～|~|〜)?$")


@dataclass
class Cell:
    addr: str
    row: int
    col: int
    value: object = None
    formula: str | None = None
    uncached: bool = False
    number_format: str | None = None
    bold: bool = False
    strike: bool = False
    font_color: str | None = None
    fill_color: str | None = None
    comment: str | None = None
    merge_range: str | None = None
    row_hidden: bool = False
    col_hidden: bool = False
    number_hint: str | None = None  # number found inside a text cell, as a Decimal string
    note_marks: list[str] = field(default_factory=list)
    computed: bool = False  # uncached formula whose value code computed (ingest/evalxl.py); still flagged uncached


@dataclass
class Row:
    row: int
    kind: str  # data | section | total | summary | note | blank
    # summary: a labelled line under a total (値引, 消費税, 特価, ...)
    cells: dict[str, str]  # column letter -> cell address
    merged_from: dict[str, str] = field(default_factory=dict)  # column letter -> anchor of a vertical merge above


@dataclass
class Block:
    id: str
    range: str
    kind: str  # table | title | text | note
    captions: list[str] = field(default_factory=list)  # addresses of title lines above the header
    header_rows: list[int] = field(default_factory=list)
    columns: dict[str, str] = field(default_factory=dict)  # column letter -> header path
    rows: list[Row] = field(default_factory=list)


@dataclass
class Note:
    addr: str
    text: str
    mark: str | None
    referenced_by: list[str] = field(default_factory=list)


@dataclass
class Sheet:
    name: str
    index: int
    state: str
    used_range: str | None
    merged: list[str]
    cells: dict[str, Cell]
    blocks: list[Block]
    notes: list[Note]
    print_area: str | None = None
    text_boxes: list[dict] = field(default_factory=list)  # {"anchor": "A1" or None, "text": ...}: shapes drawn on the sheet


@dataclass
class Workbook:
    source: str
    kind: str
    sheets: list[Sheet]
    # Workbook names such as VAT -> 'Read me'!$C$8; formulas use them instead of addresses.
    defined_names: dict[str, str] = field(default_factory=dict)

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=1, default=_json_default)


REF = re.compile(r"(\$?[A-Z]{1,3})(\$?)([0-9]+)(?![0-9(])")


def formula_shape(formula: str, row: int) -> str:
    """The formula with relative row numbers as offsets, so a formula copied down gives one shape."""
    return REF.sub(lambda m: m.group(0) if m.group(2) else f"{m.group(1)}R[{int(m.group(3)) - row}]", formula)


def _json_default(obj):
    if isinstance(obj, (dt.datetime, dt.date, dt.time)):
        return obj.isoformat()
    if isinstance(obj, Decimal):
        return str(obj)
    return str(obj)


def _color(c) -> str | None:
    if c is None:
        return None
    if c.type == "rgb" and isinstance(c.rgb, str) and c.rgb not in ("00000000", "FF000000"):
        return c.rgb
    if c.type == "theme":
        return f"theme:{c.theme}"
    if c.type == "indexed" and c.indexed not in (64, None):
        return f"indexed:{c.indexed}"
    return None


def _number_hint(text: str) -> str | None:
    t = unicodedata.normalize("NFKC", text).strip()
    if not NUMBER_TEXT.match(t):
        return None
    digits = re.sub(r"[¥,円～~〜\s]", "", t)
    try:
        return str(Decimal(digits))
    except InvalidOperation:
        return None


def _cached_formulas(path: Path) -> dict[str, set[str]]:
    """Formula cells that carry a cached result, even an empty one (`<v></v>`).

    openpyxl reads both a missing result and an empty-string result as None; only the
    raw XML tells them apart.
    """
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    out: dict[str, set[str]] = {}
    with zipfile.ZipFile(path) as z:
        rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        target = {r.get("Id"): r.get("Target") for r in rels}
        book = ET.fromstring(z.read("xl/workbook.xml"))
        for sh in book.iterfind("m:sheets/m:sheet", ns):
            t = target.get(sh.get(rel_ns), "")
            name = t.lstrip("/") if t.startswith("/") else f"xl/{t}"
            if name not in z.namelist():
                continue
            root = ET.fromstring(z.read(name))
            # Excel writes an empty-string result as <v></v> with t="str"; a program that never computed the
            # formula (openpyxl) writes <v></v> without a type: that is no result
            out[sh.get("name")] = {
                c.get("r") for c in root.iter(f"{{{ns['m']}}}c")
                if c.find("m:f", ns) is not None and c.find("m:v", ns) is not None
                and (c.find("m:v", ns).text or c.get("t") in ("str", "s", "inlineStr"))
            }
    return out


def _sheet_parts(z: zipfile.ZipFile) -> dict[str, str]:
    """Sheet name -> its XML part, from the workbook's own relationships (not from sheet order)."""
    rel_ns = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    rels = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
    target = {r.get("Id"): r.get("Target") for r in rels}
    book = ET.fromstring(z.read("xl/workbook.xml"))
    out = {}
    for sh in book.iterfind("m:sheets/m:sheet", {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}):
        t = target.get(sh.get(rel_ns), "")
        out[sh.get("name")] = t.lstrip("/") if t.startswith("/") else f"xl/{t}"
    return out


def _resolve(base: str, target: str) -> str:
    """A relationship target relative to the part that holds the relationship."""
    if target.startswith("/"):
        return target.lstrip("/")
    parts = base.split("/")[:-1]
    for p in target.split("/"):
        if p == "..":
            parts.pop()
        elif p and p != ".":
            parts.append(p)
    return "/".join(parts)


def _text_boxes(path: Path) -> dict[str, list[dict]]:
    """Sheet name -> text of the shapes drawn on it (text boxes, callouts, grouped shapes), with the anchor cell.
    openpyxl does not read them; a name or a note can live only there."""
    xdr = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
    a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    out: dict[str, list[dict]] = {}
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for sheet, part in _sheet_parts(z).items():
            rels = "/".join(part.split("/")[:-1]) + "/_rels/" + part.split("/")[-1] + ".rels"
            if rels not in names:
                continue
            for rel in ET.fromstring(z.read(rels)):
                if not rel.get("Type", "").endswith("/drawing"):
                    continue
                drawing = _resolve(part, rel.get("Target"))
                if drawing not in names:
                    continue
                for anchor in ET.fromstring(z.read(drawing)):
                    frm = anchor.find(f"{xdr}from")
                    cell = None
                    if frm is not None:
                        cell = f"{get_column_letter(int(frm.find(f'{xdr}col').text) + 1)}{int(frm.find(f'{xdr}row').text) + 1}"
                    for sp in anchor.iter(f"{xdr}sp"):
                        paras = ["".join(t.text or "" for t in p.iter(f"{a}t")) for p in sp.iter(f"{a}p")]
                        text = "\n".join(p for p in paras if p.strip())
                        if text.strip():
                            out.setdefault(sheet, []).append({"anchor": cell, "text": text})
    return out


def _compute_uncached(wb: "Workbook", wb_f, wb_v) -> None:
    """Values for formulas without a saved result (files written by a program and never opened in Excel),
    computed by code in Decimal. A formula the evaluator does not support keeps no value."""
    from ingest.evalxl import Book

    if not any(c.uncached for s in wb.sheets for c in s.cells.values()):
        return
    grid = lambda ws: {(c.row, c.column): c.value for row in ws.iter_rows() for c in row if c.value is not None}
    book = Book({ws.title: grid(ws) for ws in wb_v.worksheets}, {ws.title: grid(ws) for ws in wb_f.worksheets})
    for s in wb.sheets:
        for c in s.cells.values():
            if c.uncached:
                v = book.value(s.name, (c.row, c.col))
                if v is not None:
                    c.value, c.computed = v, True


def _is_empty(v) -> bool:
    return v is None or (isinstance(v, str) and not v.strip())


def _parse_sheet(ws_f, ws_v, index: int, cached: set[str], totals: re.Pattern = TOTAL_WORDS) -> Sheet:
    hidden_cols: set[int] = set()
    for dim in ws_f.column_dimensions.values():
        if dim.hidden and dim.min:
            hidden_cols.update(range(dim.min, (dim.max or dim.min) + 1))
    hidden_rows = {r for r, dim in ws_f.row_dimensions.items() if dim.hidden}

    anchor_of: dict[str, str] = {}
    span_of: dict[str, str] = {}
    for mr in ws_f.merged_cells.ranges:
        span_of[mr.start_cell.coordinate] = mr.coord
        for r in range(mr.min_row, mr.max_row + 1):
            for c in range(mr.min_col, mr.max_col + 1):
                anchor_of[f"{get_column_letter(c)}{r}"] = mr.start_cell.coordinate

    cells: dict[str, Cell] = {}
    for row in ws_f.iter_rows():
        for cf in row:
            if isinstance(cf, MergedCell):
                continue
            raw = cf.value
            comment = cf.comment.text.strip() if cf.comment else None
            if _is_empty(raw) and not comment:
                continue
            addr = cf.coordinate
            formula = raw if isinstance(raw, str) and raw.startswith("=") else None
            if formula is None and type(raw).__name__ == "ArrayFormula":
                formula = raw.text
            value = ws_v[addr].value if formula else raw
            if formula and value is None and addr in cached:
                value = ""  # the formula ran and returned an empty string
            cell = Cell(
                addr=addr,
                row=cf.row,
                col=cf.column,
                value=value,
                formula=formula,
                uncached=bool(formula) and value is None,
                number_format=cf.number_format if cf.number_format != "General" else None,
                bold=bool(cf.font and cf.font.b),
                strike=bool(cf.font and cf.font.strike),
                font_color=_color(cf.font.color) if cf.font else None,
                fill_color=_color(cf.fill.fgColor) if cf.fill and cf.fill.fill_type == "solid" else None,
                comment=comment,
                merge_range=span_of.get(addr),
                row_hidden=cf.row in hidden_rows,
                col_hidden=cf.column in hidden_cols,
            )
            if isinstance(value, str):
                cell.number_hint = _number_hint(value)
                cell.note_marks = sorted(set(NOTE_MARK.findall(unicodedata.normalize("NFKC", value))))
            cells[addr] = cell

    blocks = _blocks(cells, anchor_of, ws_f.title, span_of, totals)
    notes = _notes(cells)
    used = None
    if cells:
        rows = [c.row for c in cells.values()]
        cols = [c.col for c in cells.values()]
        used = f"{get_column_letter(min(cols))}{min(rows)}:{get_column_letter(max(cols))}{max(rows)}"
    return Sheet(
        name=ws_f.title,
        index=index,
        state=ws_f.sheet_state,
        used_range=used,
        merged=sorted(span_of.values()),
        cells=cells,
        blocks=blocks,
        notes=notes,
        print_area=str(ws_f.print_area).replace("$", "").replace(f"'{ws_f.title}'!", "").replace(f"{ws_f.title}!", "")
        if ws_f.print_area else None,
    )


def _occupied(cells: dict[str, Cell], anchor_of: dict[str, str]) -> set[tuple[int, int]]:
    occ = {(c.row, c.col) for c in cells.values()}
    for addr, anchor in anchor_of.items():
        if anchor in cells:
            col = openpyxl.utils.cell.column_index_from_string(re.match(r"[A-Z]+", addr).group())
            occ.add((int(re.search(r"\d+", addr).group()), col))
    return occ


def _blocks(cells: dict[str, Cell], anchor_of: dict[str, str], sheet: str, span_of: dict[str, str],
            totals: re.Pattern = TOTAL_WORDS) -> list[Block]:
    """Cut the sheet into rectangles separated by fully blank rows, then by fully blank columns.

    A rectangle that starts with numbers right under a table, within its columns, is the
    same table continued after a blank line (the next group, or a grand total), so it is
    joined to that table and keeps its header.
    """
    occ = _occupied(cells, anchor_of)
    if not occ:
        return []
    by_row: dict[int, set[int]] = {}
    for r, c in occ:
        by_row.setdefault(r, set()).add(c)

    bands: list[list[int]] = []
    for r in sorted(by_row):
        if bands and r == bands[-1][-1] + 1:
            bands[-1].append(r)
        else:
            bands.append([r])

    rects: list[tuple[int, int, int, int]] = []
    for band in bands:
        cols = sorted({c for r in band for c in by_row[r]})
        group = [cols[0]]
        for c in cols[1:]:
            if c == group[-1] + 1:
                group.append(c)
            else:
                rects.append((band[0], group[0], band[-1], group[-1]))
                group = [c]
        rects.append((band[0], group[0], band[-1], group[-1]))

    def inside_of(r1, c1, r2, c2):
        return [cells[a] for a in cells if r1 <= cells[a].row <= r2 and c1 <= cells[a].col <= c2]

    joined: list[tuple[int, int, int, int]] = []
    for r1, c1, r2, c2 in sorted(rects):
        top = [c for c in inside_of(r1, c1, r1, c2) if not _shows_empty(c)]
        for i in range(len(joined) - 1, -1, -1):
            p1, pc1, p2, pc2 = joined[i]
            if (
                0 < r1 - p2 <= 3
                and pc1 <= c1 and c2 <= pc2
                and any(_is_numeric(c) for c in top)
                and _block_kind(inside_of(*joined[i]), p1, p2, pc1, pc2) == "table"
            ):
                joined[i] = (p1, pc1, r2, pc2)
                break
        else:
            joined.append((r1, c1, r2, c2))

    blocks = []
    for i, (r1, c1, r2, c2) in enumerate(sorted(joined)):
        inside = inside_of(r1, c1, r2, c2)
        rng = f"{get_column_letter(c1)}{r1}:{get_column_letter(c2)}{r2}"
        block = Block(id=f"{sheet}#{i + 1}", range=rng, kind=_block_kind(inside, r1, r2, c1, c2))
        if block.kind == "table":
            _shape_table(block, inside, anchor_of, span_of, cells, r1, r2, c1, c2, totals)
        blocks.append(block)
    return blocks


def _text(cell: Cell | None) -> str:
    if cell is None or cell.value is None:
        return ""
    return str(cell.value).strip()


def _block_kind(inside: list[Cell], r1: int, r2: int, c1: int, c2: int) -> str:
    texts = [_text(c) for c in inside if _text(c)]
    if texts and all(NOTE_START.match(t) for t in texts):
        return "note"
    if r1 == r2 or len(inside) == 1:
        return "title" if len(texts) <= 2 else "text"
    if c1 == c2 or len({c.col for c in inside}) == 1:
        return "text"
    return "table"


def _is_numeric(c: Cell) -> bool:
    """A number, or a formula whose result we do not have (most such formulas compute amounts)."""
    return isinstance(c.value, (int, float, Decimal)) and not isinstance(c.value, bool) or c.uncached


def _shows_empty(c: Cell) -> bool:
    """A formula that returned "" looks like an empty cell to the reader."""
    return c.formula is not None and c.value == "" and not c.comment


def _squash(t: str) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", t))


def _style_key(rc: list[Cell]) -> tuple[bool, bool]:
    return (any(c.bold for c in rc), any(c.fill_color for c in rc))


def _single_line(rc: list[Cell], c1: int, width: int) -> bool:
    """One text cell at the left edge or spanning the block: a caption or a section line, not a header."""
    if len(rc) != 1 or _is_numeric(rc[0]):
        return False
    c = rc[0]
    return c.col == c1 or bool(c.merge_range) or width <= 2


def _shape_table(block, inside, anchor_of, span_of, cells, r1, r2, c1, c2, totals=TOTAL_WORDS):
    rows: dict[int, list[Cell]] = {}  # what the reader sees; empty formula results left out
    refs_of: dict[int, dict[str, str]] = {}
    for c in inside:
        refs_of.setdefault(c.row, {})[get_column_letter(c.col)] = c.addr
        if not _shows_empty(c):
            rows.setdefault(c.row, []).append(c)
    width = c2 - c1 + 1

    # Captions: single-line rows on top of the block (sheet titles, "参考：..." labels).
    r = r1
    while r < r2 and _single_line(rows.get(r, []), c1, width):
        block.captions.append(rows[r][0].addr)
        r += 1

    # Header: rows with no numbers or dates, ending at a section line or when the style
    # turns into the style of the body rows. At most 3 rows.
    def plain(rc):
        return rc and not any(_is_numeric(c) or isinstance(c.value, (dt.date, dt.datetime)) for c in rc)

    header_rows = []
    while r <= r2 and len(header_rows) < 3:
        rc = rows.get(r, [])
        if not plain(rc) or _single_line(rc, c1, width):
            break
        if header_rows and _style_key(rc) != _style_key(rows[header_rows[0]]) and not any(
            cells[a].merge_range for a in (x.addr for x in rows[header_rows[0]])
        ):
            break
        header_rows.append(r)
        r += 1
    if header_rows and header_rows[-1] == r2:
        header_rows = header_rows[:1]
    block.header_rows = header_rows

    for c in range(c1, c2 + 1):
        letter = get_column_letter(c)
        parts = []
        for hr in header_rows:
            addr = anchor_of.get(f"{letter}{hr}", f"{letter}{hr}")
            t = _text(cells.get(addr))
            if t and (not parts or parts[-1] != t):
                parts.append(t)
        if parts:
            block.columns[letter] = " / ".join(parts)

    # Vertical merges: the rows under the anchor point back to it (拠点 written once for many lines).
    vertical: dict[tuple[int, int], str] = {}
    for anchor, rng in span_of.items():
        mc1, mr1, mc2, mr2 = openpyxl.utils.cell.range_boundaries(rng)
        if mr2 > mr1 and anchor in cells:
            for rr in range(mr1 + 1, mr2 + 1):
                vertical[(rr, mc1)] = anchor

    caption_rows = {cells[a].row for a in block.captions}
    after_total = False
    for r in range(r1, r2 + 1):
        if r in header_rows or r in caption_rows:
            continue
        rc = rows.get(r, [])
        texts = [_text(c) for c in rc if _text(c)]
        # A total line starts with its label; 「計」 after a name is a code in a grid, not a total.
        labels = [_text(c) for c in sorted(rc, key=lambda c: c.col) if isinstance(c.value, str) and _text(c)]
        amount = any(_is_numeric(cells[a]) or cells[a].formula for a in refs_of.get(r, {}).values())
        if not rc:
            kind = "blank"
        elif texts and all(NOTE_START.match(t) for t in texts) and not any(_is_numeric(c) for c in rc):
            kind = "note"
        elif labels and totals.match(_squash(labels[0])) and amount:
            kind = "total"
        elif after_total and len(labels) == 1:
            kind = "summary"
        elif _single_line(rc, c1, width):
            kind = "section"
        else:
            kind = "data"
        after_total = after_total or kind == "total"
        if kind == "data":
            after_total = False
        merged_from = {get_column_letter(c): vertical[(r, c)] for c in range(c1, c2 + 1) if (r, c) in vertical}
        block.rows.append(Row(row=r, kind=kind, cells=refs_of.get(r, {}), merged_from=merged_from))


def _notes(cells: dict[str, Cell]) -> list[Note]:
    notes = []
    for c in cells.values():
        t = _text(c)
        if t and NOTE_START.match(t) and not MARK_ONLY.match(t):
            m = NOTE_MARK.match(unicodedata.normalize("NFKC", t))
            notes.append(Note(addr=c.addr, text=t, mark=m.group(1) if m else None))
        if c.comment:
            notes.append(Note(addr=c.addr, text=c.comment, mark="comment", referenced_by=[c.addr]))
    by_mark = {n.mark: n for n in notes if n.mark and n.mark != "comment"}
    for c in cells.values():
        for mark in c.note_marks:
            n = by_mark.get(mark)
            if n and n.addr != c.addr:
                n.referenced_by.append(c.addr)
    return notes


def parse_xlsx(path: str | Path, total_labels: list[str] | tuple[str, ...] = ()) -> Workbook:
    path = Path(path)
    wb_f = openpyxl.load_workbook(path, data_only=False)
    wb_v = openpyxl.load_workbook(path, data_only=True)
    cached = _cached_formulas(path)
    totals = total_words(total_labels)
    sheets = [_parse_sheet(ws, wb_v[ws.title], i, cached.get(ws.title, set()), totals) for i, ws in enumerate(wb_f.worksheets)]
    names = {n: d.attr_text for n, d in wb_f.defined_names.items()}
    for ws in wb_f.worksheets:
        names.update({f"{ws.title}!{n}": d.attr_text for n, d in ws.defined_names.items()})
    boxes = _text_boxes(path)
    for sh in sheets:
        sh.text_boxes = boxes.get(sh.name, [])
    wb = Workbook(source=path.name, kind="xlsx", sheets=sheets, defined_names=names)
    _compute_uncached(wb, wb_f, wb_v)
    return wb


if __name__ == "__main__":
    from ingest.render import render_markdown

    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    wb = parse_xlsx(src)
    (out / f"{src.stem}.ir.json").write_text(wb.to_json(), encoding="utf-8")
    (out / f"{src.stem}.md").write_text(render_markdown(wb), encoding="utf-8")
    print(out / f"{src.stem}.md")
