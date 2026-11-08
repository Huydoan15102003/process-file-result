"""What the formulas of a business's files say, read by code (no LLM, nothing is computed again).

Calculations. A formula copied down a table column is how that column is calculated ("Sale price =
CEILING(Cost * (1 + Markup), 5) - 1"); a formula in a total, tax or form cell is how that one cell is.
Each reference is named by what it points at, never by its address alone:

    a cell of the same row                  -> the column header                    «Cost»
    a cell of another row of a table        -> the row's label (and column header)  «小計», «Basic / 月額»
    a range down one column of a table      -> the column header and its rows       «Amount» rows 14-33
    a cell outside any table (an input)     -> the label beside it and its value    «消費税率» = 0.1
    a workbook name (VAT)                   -> the name and its value               «VAT» = 0.2
    a whole table                           -> the table

Lookups. VLOOKUP, XLOOKUP, LOOKUP and INDEX(MATCH) say exactly which table and column a value is read
from, by which key and how (exact, or the band the key falls in). For a column that only reads a value
(the lookup is the formula, or a branch of IF / IFERROR), every row is checked against the table it reads:

    lookup_missing   the row's key is not in the table (the formula shows its "not found" answer)
    lookup_stale     the saved result is not what the table holds now (the file was not recalculated)
    formula_error    a formula whose saved result is an error (#N/A, #REF!, ...)

The parts of an expression are text (functions, operators, numbers as written) or a dict naming a
reference ({"name", "value"?, "sheet"?, "rows"?, "table"?, "headers"?: the table's header row}) or a lookup ({"lookup": {...}}); the page
says them in the reader's language.
"""

from __future__ import annotations

import datetime as dt
import re
from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from openpyxl.formula.tokenizer import Token, Tokenizer
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries

from ingest.excel import formula_shape

SINGLE_ROWS = {"subtotal", "total", "tax", "summary"}  # a formula on such a row is about that row, not the column
LABEL_REACH = 6  # columns to the left of an input cell searched for its label
OTHER_ROW = re.compile(r"R\[-?[1-9]\d*\]")  # a relative reference to another row, in a formula shape
ERRORS = ("#N/A", "#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#NUM!", "#NULL!", "#SPILL!", "#CALC!")


@dataclass
class Call:
    name: str  # upper case, without _xlfn.; "(" for a bracket
    args: list[list] = field(default_factory=lambda: [[]])  # each argument: Tokens and Calls


def tree(formula: str) -> list:
    """The formula as nested calls; [] when it cannot be read."""
    try:
        toks = Tokenizer(formula).items
    except Exception:
        return []
    stack = [Call("")]
    for t in toks:
        if t.subtype == Token.OPEN and t.type in (Token.FUNC, Token.PAREN):
            name = "(" if t.type == Token.PAREN else re.sub(r"^(_XLFN\.|_XLWS\.)+", "", t.value[:-1].upper())
            c = Call(name)
            stack[-1].args[-1].append(c)
            stack.append(c)
        elif t.subtype == Token.CLOSE and t.type in (Token.FUNC, Token.PAREN):
            if len(stack) > 1:
                stack.pop()
        elif t.type == Token.SEP and t.subtype == Token.ARG:
            stack[-1].args.append([])
        elif t.type != Token.WSPACE:
            stack[-1].args[-1].append(t)
    return stack[0].args[0]


class Book:
    """One file: its sheets as parsed (every cell) and as stored (tables with headers, rows with kinds)."""

    def __init__(self, wb, data: dict):
        self.file, self.wb, self.data = wb.source, wb, data
        self.cells = {s.name: s.cells for s in wb.sheets}
        self.blocks = {s["name"]: [(b, range_boundaries(b["range"])) for b in s["blocks"]] for s in data["sheets"]}
        self.names = {k.upper(): v for k, v in (wb.defined_names or {}).items()}
        self.by_id = {b["id"]: b for s in data["sheets"] for b in s["blocks"]}

    def header(self, b: dict, letter: str) -> str:
        """A column's header, or the one of the table part above when the table was split by section lines."""
        for x in (b, self.by_id.get(b.get("header_from"))):
            h = next((c.get("header") for c in (x or {}).get("columns", []) if c["letter"] == letter), "")
            if h:
                return " ".join(h.split())
        return letter

    def block_at(self, sheet: str, col: int, row: int) -> dict | None:
        return next((b for b, (c1, r1, c2, r2) in self.blocks.get(sheet, []) if c1 <= col <= c2 and r1 <= row <= r2), None)

    def block_over(self, sheet: str, col: int, r1: int, r2: int) -> dict | None:
        """The table holding column `col` that most of rows r1..r2 fall in."""
        best, most = None, 0
        for b, (c1, q1, c2, q2) in self.blocks.get(sheet, []):
            n = min(r2, q2) - max(r1, q1) + 1
            if c1 <= col <= c2 and n > most:
                best, most = b, n
        return best

    def value(self, sheet: str, col: int, row: int):
        c = self.cells.get(sheet, {}).get(f"{get_column_letter(col)}{row}")
        return None if c is None else c.value


def _record(b: dict, row: int) -> dict | None:
    return next((r for r in b["records"] if r["row"] == row), None)


def _row_label(rec: dict, besides: str = "") -> str:
    """The first text of a row: what the row is (小計, 消費税, a product name)."""
    for k in sorted(rec["values"], key=lambda k: (len(k), k)):
        v = rec["values"][k]
        if k != besides and v["norm_type"] == "text" and str(v["raw"] or "").strip():
            return " ".join(str(v["raw"]).split())
    return ""


def _shown(v) -> str | None:
    if v is None or v == "":
        return None
    if isinstance(v, dt.datetime) and v.time() == dt.time():
        v = v.date()
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def _place(book: Book, ref: str, sheet: str):
    """A reference as (sheet, c1, r1, c2, r2, name or None); None when it is not a cell, range or known name."""
    name = None
    if ref.upper() in book.names or f"{sheet}!{ref}".upper() in book.names:
        name = ref
        ref = book.names.get(f"{sheet}!{ref}".upper()) or book.names[ref.upper()]
    if "!" in ref:
        sheet, ref = ref.rsplit("!", 1)
        sheet = sheet.strip("'").replace("''", "'")
        if sheet.startswith("["):
            return None  # another workbook
    try:
        c1, r1, c2, r2 = range_boundaries(ref.replace("$", ""))
    except (ValueError, TypeError):
        return None
    if None in (c1, r1, c2, r2):
        return None  # a whole column or row (A:A)
    return sheet, c1, r1, c2, r2, name


class Reader:
    """Names the references of one formula cell, from where it sits."""

    def __init__(self, book: Book, sheet: str, row: int, block: dict | None, letter: str):
        self.book, self.sheet, self.row, self.block, self.letter = book, sheet, row, block, letter

    def ref(self, text: str) -> dict | str:
        p = _place(self.book, text, self.sheet)
        if p is None:
            return text
        sheet, c1, r1, c2, r2, name = p
        out: dict = {"sheet": sheet} if sheet != self.sheet else {}
        b = self.book.block_over(sheet, c1, r1, r2)
        if name:
            out |= {"name": name}
            if (c1, r1) == (c2, r2):
                out["value"] = _shown(self.book.value(sheet, c1, r1))
            return out
        if (c1, r1) != (c2, r2):  # a range
            if b is not None and c1 == c2:
                return out | {"name": self.book.header(b, get_column_letter(c1)), "rows": [r1, r2], "table": f"{self.book.file}!{b['id']}"}
            if b is not None:
                heads = {a for c in b["columns"] for a in c.get("header_cells", [])}
                on_header = r1 == r2 and all(f"{get_column_letter(k)}{r1}" in heads for k in range(c1, c2 + 1))
                return out | {"name": b.get("what_it_is") or b["id"], "table": f"{self.book.file}!{b['id']}"} | ({"headers": True} if on_header else {})
            return out | {"name": text.split("!")[-1].replace("$", "")}
        letter = get_column_letter(c1)
        b = self.book.block_at(sheet, c1, r1)
        rec = _record(b, r1) if b is not None else None
        if b is not None and b is self.block and r1 == self.row:
            return out | {"name": self.book.header(b, letter)}
        if rec is not None:
            label, head = _row_label(rec, letter), self.book.header(b, letter)
            same_col = b is self.block and letter == self.letter
            name = label if label and (same_col or head == letter) else f"{label} / {head}" if label else head
            return out | {"name": name, "value": _shown(self.book.value(sheet, c1, r1)), "cell": f"{letter}{r1}"}
        return out | {"name": self._label(sheet, c1, r1) or f"{letter}{r1}", "value": _shown(self.book.value(sheet, c1, r1)),
                      "cell": f"{letter}{r1}"}

    def _label(self, sheet: str, col: int, row: int) -> str:
        """The text beside an input cell: to its left on the row, else right above it."""
        for c in range(col - 1, max(col - LABEL_REACH, 0), -1):
            v = self.book.value(sheet, c, row)
            if isinstance(v, str) and v.strip():
                    return " ".join(v.split())
        v = self.book.value(sheet, col, row - 1)
        return " ".join(v.split()) if isinstance(v, str) else ""

    def parts(self, nodes: list) -> list:
        out: list = []
        for n in nodes:
            if isinstance(n, Call):
                look = self.lookup(n)
                if look is not None:
                    out.append({"lookup": {k: v for k, v in look.items() if not k.startswith("_")}})
                    continue
                out.append(f"{n.name}(" if n.name != "(" else "(")
                for i, a in enumerate(n.args):
                    out += ([", "] if i else []) + self.parts(a)
                out.append(")")
            elif n.type == Token.OPERAND and n.subtype == Token.RANGE:
                out.append(self.ref(n.value))
            else:
                out.append(n.value)
        merged: list = []
        for p in out:
            if isinstance(p, str) and merged and isinstance(merged[-1], str):
                merged[-1] += p
            else:
                merged.append(p)
        return merged

    def lookup(self, c: Call) -> dict | None:
        """VLOOKUP / XLOOKUP / LOOKUP / INDEX(MATCH): where the value comes from. `_key`: the key's nodes;
        `_at`: (sheet, key column, value column or None, first row, last row)."""
        a = c.args
        box = lambda arg: _place(self.book, arg[0].value, self.sheet) if len(arg) == 1 and not isinstance(arg[0], Call) \
            and arg[0].subtype == Token.RANGE else None
        num = lambda arg: int(Decimal(arg[0].value)) if len(arg) == 1 and not isinstance(arg[0], Call) and arg[0].subtype == Token.NUMBER else None
        false = lambda arg: len(arg) == 1 and not isinstance(arg[0], Call) and arg[0].value.upper() in ("FALSE", "0")
        key, choose, match = None, None, "exact"
        if c.name == "VLOOKUP" and len(a) >= 3 and (t := box(a[1])):
            key, kcol, vcol = a[0], t[1], (t[1] + num(a[2]) - 1 if num(a[2]) else None)
            choose = None if vcol else a[2]
            match = "exact" if len(a) >= 4 and false(a[3]) else "band"
        elif c.name == "XLOOKUP" and len(a) >= 3 and (t := box(a[1])) and (v := box(a[2])):
            key, kcol, vcol = a[0], t[1], (v[1] if v[1] == v[3] else None)
            mode = num(a[4]) if len(a) >= 5 else 0
            if mode not in (0, -1):
                return None
            match = "exact" if mode == 0 else "band"
        elif c.name == "LOOKUP" and len(a) == 3 and (t := box(a[1])) and (v := box(a[2])):
            key, kcol, vcol, match = a[0], t[1], (v[1] if v[1] == v[3] else None), "band"
        elif c.name == "INDEX" and len(a) >= 2 and (arr := box(a[0])) and len(a[1]) == 1 and isinstance(a[1][0], Call) \
                and a[1][0].name == "MATCH" and len(a[1][0].args) >= 2 and (t := box(a[1][0].args[1])):
            m = a[1][0].args
            mode = num(m[2]) if len(m) >= 3 else 1
            if mode not in (0, 1):
                return None
            key, kcol, match = m[0], t[1], "exact" if mode == 0 else "band"
            n = num(a[2]) if len(a) >= 3 else 1
            vcol = arr[1] if arr[1] == arr[3] else arr[1] + n - 1 if n else None
            choose = None if vcol else a[2]
        else:
            return None
        sheet, r1, r2 = t[0], t[2], t[4]
        b = self.book.block_over(sheet, kcol, r1, r2)
        out = {"to": f"{self.book.file}!{b['id']}" if b else f"{self.book.file}!{sheet}", "sheet": sheet,
               "table": (b.get("what_it_is") or b["id"]) if b else sheet,
               "key": self.book.header(b, get_column_letter(kcol)) if b else get_column_letter(kcol),
               "value": (self.book.header(b, get_column_letter(vcol)) if b else get_column_letter(vcol)) if vcol else None,
               "key_letter": get_column_letter(kcol), "value_letter": get_column_letter(vcol) if vcol else None,
               "by": self.parts(key), "match": match, "_key": key, "_at": (sheet, kcol, vcol, r1, r2)}
        if choose is not None:
            out["choose"] = self.parts(choose)
        return out


def _only_reads(nodes: list) -> Call | None:
    """The lookup when the formula gives back what the lookup reads (alone, or as a branch of IF / IFERROR)."""
    if len(nodes) != 1 or not isinstance(nodes[0], Call):
        return None
    c = nodes[0]
    if c.name in ("VLOOKUP", "XLOOKUP", "LOOKUP", "INDEX"):
        return c
    if c.name in ("IF", "IFERROR", "IFNA"):
        found = [x for a in (c.args[1:] if c.name == "IF" else c.args[:1]) if (x := _only_reads(a))]
        return found[0] if len(found) == 1 else None
    return None


def _key_of(book: Book, sheet: str, nodes: list) -> str | None:
    """The key a row looks up: cells joined with & and quoted texts; None for anything else, and for a row
    whose cells are all empty (an unused line of a form)."""
    out, filled = "", False
    for n in nodes:
        if isinstance(n, Call):
            return None
        if n.subtype == Token.RANGE:
            p = _place(book, n.value, sheet)
            if p is None or (p[1], p[2]) != (p[3], p[4]):
                return None
            v = _shown(book.value(p[0], p[1], p[2]))
            out += v or ""
            filled = filled or v is not None
        elif n.subtype == Token.TEXT:
            out += n.value[1:-1].replace('""', '"')
        elif n.subtype == Token.NUMBER:
            out += n.value
        elif n.value != "&":
            return None
    return out if filled else None


def _num(v) -> Decimal | None:
    try:
        return Decimal(str(v)) if v is not None and not isinstance(v, bool) and str(v).strip() else None
    except InvalidOperation:
        return None


def _same(a, b) -> bool:
    x, y = _num(a), _num(b)
    if x is not None and y is not None:
        return abs(x - y) < Decimal("0.000001")
    return _shown(a) == _shown(b)


def check_row(book: Book, look: dict, key: str, saved) -> tuple[str | None, object]:
    """(missing | stale | None, the table's value): the row's key against the table it reads."""
    tsheet, kcol, vcol, r1, r2 = look["_at"]
    hit = None
    if look["match"] == "exact":
        hit = next((r for r in range(r1, r2 + 1) if (_shown(book.value(tsheet, kcol, r)) or "").casefold() == key.casefold()), None)
    else:
        k = _num(key)
        if k is None:
            return None, None
        for r in range(r1, r2 + 1):
            x = _num(book.value(tsheet, kcol, r))
            if x is not None and x <= k:
                hit = r
    if hit is None:
        return "missing", None
    now = book.value(tsheet, vcol, hit) if vcol else None
    return ("stale" if vcol and saved is not None and not _same(saved, now) else None), now


def read(workbooks: list, datas: list[dict]) -> tuple[list[dict], list[dict]]:
    """(calcs, flags) for the files: one calc per formula column of a table, one per other formula cell."""
    calcs, flags = [], []
    for wb, d in zip(workbooks, datas):
        book = Book(wb, d)
        for s in wb.sheets:
            groups: dict[tuple, list] = {}  # one per formula column of a table, one per other formula cell
            for c in sorted((c for c in s.cells.values() if c.formula), key=lambda c: (c.col, c.row)):
                b = book.block_at(s.name, c.col, c.row)
                rec = _record(b, c.row) if b is not None else None
                letter = get_column_letter(c.col)
                if isinstance(c.value, str) and c.value.strip().upper() in ERRORS:
                    flags.append({"kind": "formula_error", "level": "warn", "target": f"{wb.source}!{b['id'] if b else s.name}",
                                  "cells": [c.addr], "reason": f"{c.addr} shows {c.value.strip()} ({c.formula})"})
                single = b is None or (rec is not None and rec["kind"] in SINGLE_ROWS)
                key = (b["id"] if b else None, letter, c.addr if single else formula_shape(c.formula, c.row))
                groups.setdefault(key, []).append((c, b, rec))
            for k in [k for k in groups if len(groups[k]) > 1 and OTHER_ROW.search(k[2])]:
                # =E8 in one row and =E12 four rows lower share a shape by chance: each reads its own row elsewhere
                for x in groups.pop(k):
                    groups[(k[0], k[1], x[0].addr)] = [x]
            here: dict[tuple, dict] = {}
            for k, cells in groups.items():
                c = _calc(book, s.name, k[1], cells, flags)
                same = (c["block"], c["letter"], text(c["expr"]))
                if same in here and "row" not in c and "checked" not in c and "row" not in here[same] and "checked" not in here[same]:
                    here[same]["cells"] += c["cells"]  # =F11 written as two shapes (E15 and E16 both read F11)
                else:
                    here[same if same not in here else (*same, c["cell"])] = c
            calcs += here.values()
    return calcs, flags


def _calc(book: Book, sheet: str, letter: str, cells: list, flags: list[dict]) -> dict:
    c, b, rec = cells[0]
    rd = Reader(book, sheet, c.row, b, letter)
    nodes = tree(c.formula)
    out = {"file": book.file, "sheet": sheet, "block": b["id"] if b else None, "letter": letter,
           "header": book.header(b, letter) if b else "", "cell": c.addr, "cells": len(cells), "formula": c.formula,
           "expr": rd.parts(nodes)}
    if len(cells) == 1 and rec is not None:
        out["row"] = rec["row"]
        out["label"] = _row_label(rec, letter)
    elif len(cells) == 1 and b is None:
        out["label"] = rd._label(sheet, c.col, c.row)
    if b is not None and len(cells) > 1:
        rows = [r for r in b["records"] if r["kind"] not in SINGLE_ROWS and letter in r["values"]]
        out["of"] = len(rows)
    look = _only_reads(nodes)
    if look is None or b is None or len(cells) < 2:
        return out
    seen: dict[str, list] = {"missing": [], "stale": []}
    checked = 0
    for x, _, _ in cells:
        r = Reader(book, sheet, x.row, b, letter)
        lk = r.lookup(_only_reads(tree(x.formula)))
        key = _key_of(book, sheet, lk["_key"]) if lk else None
        if not key:
            continue  # an empty line of a form
        checked += 1
        res, now = check_row(book, lk, key, x.value)
        if res:
            seen[res].append({"cell": x.addr, "key": key, "saved": _shown(x.value), "table": _shown(now)})
    out["checked"] = checked
    target = f"{book.file}!{b['id']}!{letter}"
    head = book.header(b, letter)
    for kind, rows in seen.items():
        if not rows:
            continue
        out[kind] = rows
        lk = next(p["lookup"] for p in out["expr"] if isinstance(p, dict) and "lookup" in p)
        what = {"missing": f"key not in {lk['table']} ({', '.join(sorted({r['key'] for r in rows})[:5])})",
                "stale": "saved result differs from " + lk["table"] + " now: " + ", ".join(f"{r['cell']} {r['saved']} vs {r['table']}" for r in rows[:5])}[kind]
        flags.append({"kind": f"lookup_{kind}", "level": "warn", "target": target, "cells": [r["cell"] for r in rows],
                      "reason": f"«{head}» reads {lk['table']}: {len(rows)} of {checked} rows, {what}", "rows": rows})
    return out


def text(parts: list) -> str:
    """An expression as one line, for the text report."""
    out = []
    for p in parts:
        if isinstance(p, str):
            out.append(p)
        elif "lookup" in p:
            lk = p["lookup"]
            out.append(f"[{lk['table']}: {lk['value'] or '(' + text(lk.get('choose', [])) + ')'}"
                       f" where {lk['key']} {'=' if lk['match'] == 'exact' else '≤'} {text(lk['by'])}]")
        else:
            name = (f"{p['sheet']}: " if p.get("sheet") else "") + f"«{p['name']}»"
            if p.get("rows"):
                name += f" rows {p['rows'][0]}-{p['rows'][1]}"
            if p.get("value") is not None:
                name += f"(={p['value']})"
            out.append(name)
    return "".join(out)


def rows_read(formula: str, col: int) -> set[int]:
    """Rows of column `col` on its own sheet that a formula reads (a total's SUM range, F17+F18+F19)."""
    out: set[int] = set()
    for n in _tokens(tree(formula)):
        if n.subtype == Token.RANGE and "!" not in n.value:
            try:
                c1, r1, c2, r2 = range_boundaries(n.value.replace("$", ""))
            except (ValueError, TypeError):
                continue
            if None not in (c1, r1, c2, r2) and c1 <= col <= c2:
                out |= set(range(r1, r2 + 1))
    return out


def _tokens(nodes: list):
    for n in nodes:
        if isinstance(n, Call):
            for a in n.args:
                yield from _tokens(a)
        else:
            yield n
