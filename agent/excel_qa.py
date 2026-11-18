"""Questions about small Excel files: the LLM reads the whole files, code checks the answer against the cells.

    1. Each file is read by code (ingest/excel.py: values, formulas, formats, hidden, print area, text boxes)
       and written out whole as text (ingest/sheet_text.py).
    2. One LLM call gets the question and the files, and answers with the cells it used.
    3. Code checks the answer against those cells:
         cell        the answer is the value of a cited cell
         sum         the answer is the sum of the cited cells
         computed    a number the model worked out from several cited cells (not checked further)
         text        the answer's text is in a cited cell or text box
         mismatch    the answer is not in the cited cells (or differs from the one cell cited): a warning
         no_cells    an answer without any cited cell
       A date the file stores as a plain number (an Excel date serial) is converted by code, never by the model.
    4. The file's own flags on the cited cells come with the answer: only the ones the file itself records
       (hidden, strikethrough, formula without a saved result), not the ones that rest on how code cut the
       sheet into blocks or on word lists.

Two ways of answering a number (`mode`):
    value      the model writes the number and the cells it comes from; code checks it against them (above)
    formula    the model also writes one Excel formula over the file's cells; code computes it (ingest/evalxl.py)
               and that result is the answer. The cells are the formula's own references. Check:
                 formula   the model's number equals the formula's result
                 mismatch  they differ (the formula's result is still the one given, with a note)
               A formula code cannot compute is sent back to the model once with the error; if it fails again
               the answer is checked as in `value`.

Small files only: when the files do not fit in the model's context with room for the answer, nothing is
asked and the result says so.

    python -m agent.excel_qa [--mode formula] "<question>" <file.xlsx> [...]
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import unicodedata
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path

from openpyxl.formula.tokenizer import Token, Tokenizer
from openpyxl.utils.cell import range_boundaries

import llm
from ingest.evalxl import Book, Unsupported
from ingest.excel import Cell, Workbook, _shows_empty, parse_xlsx
from ingest.flags import flags as file_flags
from ingest.sheet_text import shown, workbook_text

FACT_FLAGS = {"hidden", "struck", "uncached"}  # recorded by the file; the other kinds are code's reading of it
ANSWER_TOKENS = 6000  # thinking + the JSON answer; the budget the 90-question runs used without running out
EPOCH = dt.date(1899, 12, 30)  # Excel's day 0 (serial 1 = 1900-01-01, counting its 1900-02-29)
NOT_IN_FILE = "NOT_IN_FILE"

SYSTEM = """You answer staff questions about the Excel files given below. Each file is written out whole: one line per
row, each cell as its address and what it shows. Marks after a value:
  [=...]          the cell's formula
  [hidden]        the row or column is hidden in the file
  [not printed]   outside the sheet's print area: in the file, but not on the printed document
  [struck]        strikethrough
  [comment: ...]  the cell's comment
Text boxes (drawn shapes) are listed after the cells of their sheet, with the cell they are anchored at.

Rules:
- Answer only from the files. If they do not hold the answer, value is "NOT_IN_FILE" and cells is empty.
- Numbers as plain digits, without separators or currency signs. Names and other text exactly as written in the file.
- Give every cell the answer comes from: the cell itself, or all the cells you computed it from.
- If the answer is a date that the file stores as a plain number (an Excel date serial), give that number as the value
  and kind "date"; it is converted for you.
- Several items: value is a list.
- Answer in the language of the question."""

FORMULA_RULES = """
- When the answer is a number or a date (an amount, a count, a total, a quantity, a date...), also give `formula`: one
  Excel formula over the file's cells whose result is that answer, and `formula_sheet`: the sheet it is written on.
  Examples: =F17   =SUM(T27:T31)   =COUNTIFS(B:B,"x",D:D,">=5")   =SUMIFS(C:C,A:A,"x")   =XLOOKUP("x",A:A,D:D)
  =INDEX(D2:D40,MATCH("x",A2:A40,0))   ='Other sheet'!B4*C9   =ROUND(H26*1.1,0)
  Functions available: SUM, MIN, MAX, AVERAGE, MEDIAN, COUNT, COUNTA, COUNTBLANK, COUNTIF(S), SUMIF(S),
  AVERAGEIF(S), MINIFS, MAXIFS, LARGE, SMALL, SUMPRODUCT, PRODUCT, ROUND, ROUNDUP, ROUNDDOWN, INT, ABS, MOD, IF,
  IFERROR, AND, OR, NOT, INDEX, MATCH, VLOOKUP, HLOOKUP, XLOOKUP (exact match), DATE, YEAR, MONTH, DAY, LEN, LEFT,
  RIGHT, MID, TRIM, UPPER, LOWER, VALUE; operators + - * / ^ & = <> < > <= >=. No TODAY, no array formulas.
  Code computes the formula, and its result is what the user sees: refer to the cells, do not type their numbers.
- For a text answer (a name, a code, a condition), formula is empty and cells are the cells holding the text."""

SCHEMA = {
    "type": "object",
    "properties": {
        "value": {"anyOf": [{"type": "string"}, {"type": "number"},
                            {"type": "array", "items": {"anyOf": [{"type": "string"}, {"type": "number"}]}}]},
        "kind": {"type": "string", "enum": ["number", "date", "text", "list", "not_in_file"]},
        "cells": {"type": "array", "items": {"type": "object", "properties": {
            "file": {"type": "string"}, "sheet": {"type": "string"}, "cell": {"type": "string"}},
            "required": ["file", "sheet", "cell"]}},
    },
    "required": ["value", "kind", "cells"],
}
SCHEMA_FORMULA = {**SCHEMA, "properties": {**SCHEMA["properties"], "formula": {"type": "string"},
                                           "formula_sheet": {"type": "string"}},
                  "required": [*SCHEMA["required"], "formula", "formula_sheet"]}


@dataclass
class Loaded:
    workbooks: list[Workbook]
    text: str


def load(paths: list[str | Path]) -> Loaded:
    wbs = [parse_xlsx(p) for p in paths]
    return Loaded(wbs, "\n\n".join(workbook_text(wb) for wb in wbs))


def _norm(s) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s))).lower()


def _number(v) -> Decimal | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float, Decimal)):
        return Decimal(str(v)) if not isinstance(v, Decimal) else v
    if isinstance(v, str):
        # one number with a currency sign or a unit word around it ("$1,200", "12,000円", "5 units"); a text with
        # more than one number in it is not a number
        m = re.fullmatch(r"\D*?([+-]?\d+(?:\.\d+)?)\D*", re.sub(r"(?<=\d)[,\s](?=\d)", "", unicodedata.normalize("NFKC", v)))
        try:
            return Decimal(m.group(1)) if m else None
        except InvalidOperation:
            return None
    return None


def _serial_date(d: Decimal) -> str | None:
    if d != d.to_integral_value() or not 1 <= d <= 2958465:  # Excel's last date is 9999-12-31
        return None
    days = int(d) if d > 60 else int(d) + 1  # serials up to 60 come before Excel's false 1900-02-29
    return (EPOCH + dt.timedelta(days=days)).isoformat()


def _find(wbs: list[Workbook], ref: dict) -> tuple[Workbook, str, Cell | None, list[dict]] | None:
    """The cited cell (and text boxes anchored there), matched by file, sheet and address."""
    addr = str(ref.get("cell", "")).replace("$", "").upper().split("!")[-1].strip()
    for wb in wbs:
        if ref.get("file") and _norm(ref["file"]) not in (_norm(wb.source), _norm(Path(wb.source).stem)) and len(wbs) > 1:
            continue
        for s in wb.sheets:
            if ref.get("sheet") and _norm(ref["sheet"]) != _norm(s.name) and len(wb.sheets) > 1:
                continue
            boxes = [b for b in s.text_boxes if (b["anchor"] or "") == addr]
            if addr in s.cells or boxes:
                return wb, s.name, s.cells.get(addr), boxes
    return None


def check(answer: dict, wbs: list[Workbook]) -> dict:
    """The answer against its cited cells. Never changes a number of the file; converts a date serial."""
    value, kind, refs = answer.get("value"), answer.get("kind"), answer.get("cells") or []
    out = {"value": value, "kind": kind, "cells": [], "check": None, "notes": []}
    if value == NOT_IN_FILE or kind == "not_in_file":
        out["check"] = "not_in_file"
        return out
    found = []
    for r in refs:
        hit = _find(wbs, r)
        if hit is None:
            out["notes"].append(f"cited cell not found or empty: {r.get('sheet')}!{r.get('cell')}")
            continue
        wb, sheet, cell, boxes = hit
        texts = ([shown(cell)] if cell else []) + [b["text"] for b in boxes]
        out["cells"].append({"file": wb.source, "sheet": sheet, "cell": cell.addr if cell else r["cell"], "shows": " / ".join(texts)})
        found.append((cell, texts))
    if not found:
        out["check"] = "no_cells"
        return out
    nums = [(c, _number(c.value)) for c, _ in found if c is not None and _number(c.value) is not None
            and not isinstance(c.value, str)]
    items = value if isinstance(value, list) else [value]

    if kind == "date":
        serials = [(c, _serial_date(n)) for c, n in nums if _serial_date(n)]
        v = _number(value)
        if v is not None and _serial_date(v):  # the model gave the serial, as asked
            out["value"], out["check"] = _serial_date(v), "cell" if any(n == v for _, n in nums) else "mismatch"
            out["notes"].append(f"date serial {v} converted by code")
            return out
        if serials and str(value)[:10] != serials[0][1]:
            out["notes"].append(f"the model's date {value} differs from cell {serials[0][0].addr}: serial "
                                f"{_number(serials[0][0].value)} = {serials[0][1]}; the cell's date is used")
            out["value"], out["check"] = serials[0][1], "cell"
            return out

    results = []
    for it in items:
        n = _number(it)
        if n is not None and nums:
            if any(n == x for _, x in nums) or any(_number(shown(c)) == n for c, _ in nums):
                results.append("cell")
            elif len(nums) > 1 and sum(x for _, x in nums) == n:
                results.append("sum")
            else:  # worked out from several cells; from one cell, a different number is a mismatch
                results.append("computed" if len(nums) > 1 else "mismatch")
        elif any(_norm(it) and (_norm(it) in _norm(t) or _norm(t) in _norm(it)) for _, ts in found for t in ts if _norm(t)):
            results.append("cell" if n is not None else "text")
        else:
            results.append("mismatch")
    order = ["mismatch", "computed", "sum", "text", "cell"]
    out["check"] = min(results, key=order.index)
    if out["check"] == "mismatch":
        out["notes"].append("the answer is not in the cells it cites: check it in the file")
    return out


def cell_flags(wbs: list[Workbook], cells: list[dict]) -> list[dict]:
    """The file's flags that touch a cited cell, or the whole sheet of one."""
    want = {(c["file"], c["sheet"], c["cell"]) for c in cells}
    sheets = {(c["file"], c["sheet"]) for c in cells}
    out = []
    for wb in wbs:
        for f in file_flags(wb):
            if f.kind not in FACT_FLAGS:
                continue
            if any((f.file, f.sheet, a) in want for a in f.cells) or (f.kind == "hidden" and "sheet is" in f.reason
                                                                       and (f.file, f.sheet) in sheets):
                out.append({"kind": f.kind, "sheet": f.sheet, "cells": f.cells[:5], "reason": f.reason})
    return out


def _book(wb: Workbook) -> Book:
    return Book({s.name: {(c.row, c.col): c.value for c in s.cells.values() if c.value is not None} for s in wb.sheets},
                {s.name: {(c.row, c.col): c.formula for c in s.cells.values() if c.formula} for s in wb.sheets})


def _formula_cells(wb: Workbook, sheet: str, fx: str) -> list[tuple[str, Cell]]:
    """The non-empty cells a formula refers to, as (sheet, cell)."""
    out = []
    for t in Tokenizer(fx if fx.startswith("=") else "=" + fx).items:
        if t.type != Token.OPERAND or t.subtype != Token.RANGE:
            continue
        sh, ref = (t.value.rsplit("!", 1) if "!" in t.value else (sheet, t.value))
        sh = sh.strip("'").replace("''", "'")
        s = next((x for x in wb.sheets if x.name == sh), None)
        if s is None:
            continue
        try:
            c1, r1, c2, r2 = range_boundaries(ref.replace("$", ""))
        except (ValueError, TypeError):
            continue
        for c in s.cells.values():
            if (c1 is None or c1 <= c.col <= c2) and (r1 is None or r1 <= c.row <= r2) and not _shows_empty(c):
                out.append((s.name, c))
    return out


def _as_answer(v) -> str | Decimal | None:
    if isinstance(v, bool):
        return str(v).upper()
    if isinstance(v, (dt.datetime, dt.date)):
        return v.date().isoformat() if isinstance(v, dt.datetime) and v.time() == dt.time(0) else v.isoformat()
    if isinstance(v, (int, float, Decimal)):
        d = v if isinstance(v, Decimal) else Decimal(str(v))
        return d.quantize(Decimal(1)) if d == d.to_integral_value() else d.normalize()
    return v


def check_formula(answer: dict, wb: Workbook) -> dict | None:
    """The answer's formula computed by code; None when there is no formula to compute. Raises Unsupported."""
    fx = (answer.get("formula") or "").strip()
    if not fx or answer.get("value") == NOT_IN_FILE or answer.get("kind") == "not_in_file":
        return None
    sheet = answer.get("formula_sheet") or ""
    names = [s.name for s in wb.sheets]
    if sheet not in names:
        sheet = next((s for s in names if _norm(s) == _norm(sheet)), names[0])
    got = _book(wb).evaluate(sheet, fx)
    if isinstance(got, list):
        raise Unsupported("the formula gives a range, not one value")
    shown_v = _as_answer(got)
    if answer.get("kind") == "date" and isinstance(shown_v, Decimal):
        shown_v = _serial_date(shown_v) or shown_v
    mine = answer.get("value")
    if isinstance(shown_v, Decimal):
        n = _number(mine)
        same = n is not None and (n == shown_v or (n != n.to_integral_value() or shown_v != shown_v.to_integral_value())
                                  and abs(n - shown_v) < Decimal("0.005"))
    else:
        same = _norm(mine) == _norm(shown_v) or (answer.get("kind") == "date" and str(mine)[:10] == str(shown_v)[:10])
    cells = _formula_cells(wb, sheet, fx)
    out = {"value": shown_v, "kind": answer.get("kind"), "formula": fx, "formula_sheet": sheet,
           "cells": [{"file": wb.source, "sheet": sh, "cell": c.addr, "shows": shown(c)} for sh, c in cells[:200]],
           "check": "formula" if same else "mismatch", "notes": []}
    if not same:
        out["notes"].append(f"the model said {mine}, its formula gives {shown_v}: the formula's result is given; check it")
    if len(cells) > 200:
        out["notes"].append(f"the formula reads {len(cells)} cells; 200 are listed")
    return out


def ask(question: str, loaded: Loaded, mode: str = "value") -> dict:
    user = f"FILES\n\n{loaded.text}\n\nQUESTION: {question}"
    system = SYSTEM + (FORMULA_RULES if mode == "formula" else "")
    schema = SCHEMA_FORMULA if mode == "formula" else SCHEMA
    budget = llm.max_context() - ANSWER_TOKENS
    size = llm.count_tokens(system + "\n" + user)
    if size > budget:
        return {"status": "too_large", "tokens": size, "budget": budget,
                "message": "the files are too large to read whole; this version answers on small files only"}
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    answer, meta = llm.chat_json_messages(messages, schema, max_tokens=ANSWER_TOKENS, reasoning="medium")
    if answer is None:
        return {"status": "no_answer", "finish": meta.get("finish_reason"), "tokens": size}
    res, tries = None, []
    if mode == "formula" and len(loaded.workbooks) == 1:
        for attempt in range(2):  # one retry with the error, as a person would be told
            try:
                res = check_formula(answer, loaded.workbooks[0])
                break
            except (Unsupported, InvalidOperation, ZeroDivisionError, IndexError, ValueError) as e:
                tries.append({"formula": answer.get("formula"), "error": f"{type(e).__name__}: {e}"})
                if attempt == 1:
                    break
                messages += [{"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                             {"role": "user", "content": f"Your formula could not be computed ({type(e).__name__}: {e}). "
                              "Answer again, with a formula that uses only the functions listed and the file's cells."}]
                again, _ = llm.chat_json_messages(messages, schema, max_tokens=ANSWER_TOKENS, reasoning="medium")
                if again is None:
                    break
                answer = again
    if res is None:
        res = check(answer, loaded.workbooks)
        if tries:
            res["notes"].append("the formula could not be computed; the answer is checked against its cells")
    res["flags"] = cell_flags(loaded.workbooks, res["cells"])
    out = {"status": "ok", "model_answer": answer, **res, "tokens": size, "seconds": meta.get("seconds")}
    if tries:
        out["formula_errors"] = tries
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    mode = "value"
    if a[0] == "--mode":
        mode, a = a[1], a[2:]
    print(json.dumps(ask(a[0], load(a[1:]), mode), ensure_ascii=False, indent=1, default=str))
