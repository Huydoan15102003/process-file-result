"""M2: the LLM says what each block is and what each column holds; code checks every answer.

The parser's blocks stay the unit of work: the LLM never draws a range (step 4b: 1/9 table ranges
right when it did). One call per block. It sees the block's cells and code's facts about each
column, and answers only with values code gives it as enums:

    route        master | record | form | rule | knowledge | meta | ignore
    header_rows  row numbers among the block's first rows that hold text
    columns      letter -> role (key, name, price, quantity, unit, percent, date, range, period, text, other)
    special_rows row -> section | subtotal | total | tax | adjustment | note (rows not listed are data)

Code then rebuilds the block from the IR with that header (header text is read from the cells,
the LLM does not name columns) and checks each role against the values: a price column should hold
numbers, a key should be unique (alone or together with another column), a total should add up.
When the values do not fit the role (MISMATCH), the role is kept and marked `uncertain` with the
reason: the file may write a price as text ("15% of ...", "on request"), and asking the LLM to
change its answer only turns a right meaning into a wrong label (first run: key -> other, price ->
text). ERRORs about the answer itself go back to the LLM once. Everything the LLM decided is `inferred`.

LLM answers are cached by their input (out/store/llm_cache), so the same block is never asked twice.

    python -m store.classify <file.xlsx> [--domain sales] [--think]  ->  out/store/<stem>.m2.json + .txt
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from decimal import Decimal
from pathlib import Path

from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries

import llm
from catalog import total_labels
from ingest.excel import Block, Sheet, Workbook, _shows_empty, parse_xlsx
from ingest.structure import _show
from store.load import build, flag_index, make_value, render, summary

ROUTES = ["master", "record", "form", "rule", "knowledge", "meta", "ignore"]
ROLES = ["key", "name", "price", "quantity", "unit", "percent", "date", "range", "period", "text", "other"]
ROW_KINDS = ["section", "subtotal", "total", "tax", "adjustment", "note"]
HEADER_SCAN = 6  # header candidates: the block's first rows holding text
HEAD, TAIL = 25, 5  # rows shown of a long block
NUMERIC = {"decimal", "percent"}
# A code names one row: letters and digits (or a dash) without spaces, short. Script shapes, not words.
CODE_SHAPE = re.compile(r"^(?=.*[0-9A-Za-z])[0-9A-Za-z][0-9A-Za-z\-_/.]{1,23}$")
RANGE_MARK = re.compile(r"[0-9０-９]\s*[〜~～\-–]|[〜~～]\s*[0-9０-９]")
CACHE = Path("out/store/llm_cache")

SYSTEM = """You look at one block of a spreadsheet (a rectangle of cells cut by code) and say what it is.
You get its non-empty cells, one line per row, as ADDRESS=value. A merged cell is written as its range. Text is in quotes,
numbers are bare, ƒ marks a formula result, ~~ strikethrough, [b] bold, [hidden] a hidden row or column. Code adds facts
about each column (how many numbers, texts, dates, % formats).

route: what the block is for.
- master: a table to look things up in (items, plans, prices, codes, rates, bands) that other data refers to.
- record: a table of transactions or cases (lines of a past quote, contracts, orders, requests).
- form: labels with their values beside or below them (date: ..., customer: ...).
- rule: each row or sentence states a condition, term or policy.
- knowledge: text to read that explains something.
- meta: titles, cover, revision history, document information.
- ignore: helper lists (dropdown choices), empty templates.

If code cut the block as a table (rows and columns), also give, whatever the route:
- header_rows: the row(s) holding the column names. The code's guess is given and may be wrong: a group title or a
  caption above the header is not a header row.
- columns: for each column that holds data, its role: key (a code or ID naming one row), name (the name of the thing),
  price (money: a unit price or a fee), quantity (a count of units), unit (a unit word), percent (a rate), date,
  range (a band such as 10-49), period (how often it is charged or happens), text (a description), other.
  Judge by the header and the values together.
- special_rows: only rows that are not plain data: section (a line naming the group below), subtotal, total, tax,
  adjustment (a discount or surcharge line under a total), note (a sentence inside the table). Do not list header rows.
For a block that is not a table give empty header_rows, columns and special_rows.
what_it_is: a few words in the sheet's language. Use only values from the enums."""


def _anchors(s: Sheet) -> dict[str, str]:
    out = {}
    for rng in s.merged:
        c1, r1, c2, r2 = range_boundaries(rng)
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                out[f"{get_column_letter(c)}{r}"] = rng.split(":")[0]
    return out


def _inside(s: Sheet, rng: str) -> list:
    c1, r1, c2, r2 = range_boundaries(rng)
    return sorted((c for c in s.cells.values() if r1 <= c.row <= r2 and c1 <= c.col <= c2
                   and ((c.value is not None and not _shows_empty(c)) or c.uncached or c.comment)),
                  key=lambda c: (c.row, c.col))


def card(s: Sheet, b: Block, by_cell) -> tuple[str, dict]:
    """What the LLM sees of one block, and the enums its answer must use."""
    cells = _inside(s, b.range)
    rows: dict[int, list] = {}
    for c in cells:
        rows.setdefault(c.row, []).append(c)
    nums = sorted(rows)
    shown = nums if len(nums) <= HEAD + TAIL else nums[:HEAD] + [None] + nums[-TAIL:]
    lines = [f"Block {b.id!r} on sheet {s.name!r} ({s.state}), range {b.range}. "
             f"Code's guess: {b.kind}, header rows {b.header_rows}."]
    for r in shown:
        if r is None:
            lines.append(f"... {len(nums) - HEAD - TAIL} rows not shown, like the rows around them ...")
            continue
        lines.append(f"r{r}: " + " | ".join(f"{c.merge_range or c.addr}={_show(c)}" for c in rows[r]))
    letters = sorted({c.addr.rstrip("0123456789") for c in cells}, key=lambda k: (len(k), k))
    if b.kind == "table":
        lines.append("Column facts (all rows of the block):")
        for letter in letters:
            col = [c for c in cells if c.addr.rstrip("0123456789") == letter]
            kinds = Counter(make_value(s, c.addr, [])["norm_type"] for c in col)
            lines.append(f"  {letter}: " + ", ".join(f"{n} {k}" for k, n in kinds.most_common()))
    header_cands = [r for r in nums[:HEADER_SCAN] if any(isinstance(c.value, str) for c in rows[r])]
    enums = {"rows": nums if len(nums) <= HEAD + TAIL else nums[:HEAD] + nums[-TAIL:],
             "header": header_cands, "letters": letters}
    return "\n".join(lines), enums


def schema(enums: dict, table: bool) -> dict:
    def arr(items: dict, ok: bool) -> dict:
        return {"type": "array", "items": items} if ok else {"type": "array", "maxItems": 0}

    return {
        "type": "object",
        "properties": {
            "route": {"type": "string", "enum": ROUTES},
            "what_it_is": {"type": "string"},
            "header_rows": arr({"type": "integer", "enum": enums["header"]}, table and bool(enums["header"])),
            "columns": arr({"type": "object", "properties": {"col": {"type": "string", "enum": enums["letters"]},
                                                              "role": {"type": "string", "enum": ROLES}},
                            "required": ["col", "role"], "additionalProperties": False}, table and bool(enums["letters"])),
            "special_rows": arr({"type": "object", "properties": {"row": {"type": "integer", "enum": enums["rows"]},
                                                                   "kind": {"type": "string", "enum": ROW_KINDS}},
                                 "required": ["row", "kind"], "additionalProperties": False}, table and bool(enums["rows"])),
        },
        "required": ["route", "what_it_is", "header_rows", "columns", "special_rows"],
        "additionalProperties": False,
    }


def ask(system: str, user: str, sch: dict, reasoning: str) -> tuple[dict | None, dict]:
    """One LLM call, cached by everything that goes into it."""
    key = hashlib.sha1(json.dumps([llm.MODEL, reasoning, system, user, sch], ensure_ascii=False).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        return d["answer"], {**d["meta"], "cached": True}
    answer, meta = llm.chat_json(system, user, sch, max_tokens=16000 if reasoning != "low" else 3000, reasoning=reasoning)
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = {k: v for k, v in meta.items() if k != "reasoning"} | {"reasoning_chars": len(meta.get("reasoning") or "")}
    if answer is not None:  # a failed call is asked again next run, not replayed
        f.write_text(json.dumps({"model": llm.MODEL, "answer": answer, "meta": meta}, ensure_ascii=False, indent=1), encoding="utf-8")
    return answer, meta


def rebuild(s: Sheet, b: Block, header_rows: list[int], special: dict[int, str], by_cell) -> tuple[list, list, list]:
    """Captions, columns and records of a table block, from the IR, with the header the LLM chose."""
    cells = _inside(s, b.range)
    anchor = _anchors(s)
    rows: dict[int, list] = {}
    for c in cells:
        rows.setdefault(c.row, []).append(c)
    parser_rows = {r.row: r for r in b.rows}
    top = min(header_rows) if header_rows else None
    captions, records = [], []
    for r in sorted(rows):
        if r in header_rows:
            continue
        if top is not None and r < top:
            captions += [{"cell": c.addr, "text": c.value} for c in rows[r]]
            continue
        if top is None and any(c.addr in b.captions for c in rows[r]):
            captions += [{"cell": c.addr, "text": c.value} for c in rows[r]]
            continue
        vals = {c.addr.rstrip("0123456789"): make_value(s, c.addr, by_cell.get((s.name, c.addr), [])) for c in rows[r]}
        pr = parser_rows.get(r)
        for letter, anc in (pr.merged_from.items() if pr else []):
            if letter not in vals:
                vals[letter] = make_value(s, anc, by_cell.get((s.name, anc), []), at=f"{letter}{r}")
        records.append({"row": r, "kind": special.get(r, "data"), "parser_kind": pr.kind if pr else "header/caption",
                        "hidden": any(c.row_hidden for c in rows[r]), "struck": all(c.strike for c in rows[r]),
                        "values": dict(sorted(vals.items(), key=lambda kv: (len(kv[0]), kv[0])))})
    c1, _, c2, _ = range_boundaries(b.range)
    columns = []
    for col in range(c1, c2 + 1):
        letter = get_column_letter(col)
        parts, hcells = [], []
        for hr in header_rows:
            a = anchor.get(f"{letter}{hr}", f"{letter}{hr}")
            c = s.cells.get(a)
            if c is not None and c.value is not None and str(c.value).strip():
                hcells.append(a)
                if not parts or parts[-1] != str(c.value).strip():
                    parts.append(str(c.value).strip())
        used = [r["values"][letter] for r in records if r["kind"] == "data" and letter in r["values"]]
        if not parts and not used:
            continue
        types = Counter(v["norm_type"] for v in used if v["norm_type"] not in ("empty", "unknown"))
        columns.append({"letter": letter, "header": " / ".join(parts) or None, "header_cells": hcells,
                        "value_type": types.most_common(1)[0][0] if types else None, "value_types": dict(types)})
    return captions, columns, records


def check_roles(columns: list, records: list, roles: dict[str, str]) -> dict[str, list[str]]:
    """Problems per column letter. MISMATCH: the values do not fit the role (kept, uncertain); WARN: worth
    a look. A key that repeats but is unique together with another column is a composite key: the
    column gets `key_with`."""
    out: dict[str, list[str]] = {}
    data = [r for r in records if r["kind"] == "data"]
    for col in columns:
        letter, role = col["letter"], roles.get(col["letter"])
        if role is None:
            continue
        vals = [r["values"][letter] for r in data if letter in r["values"] and r["values"][letter]["norm_type"] != "empty"]
        if not vals:
            out.setdefault(letter, []).append(f"WARN column {letter} ({role}): no data values")
            continue
        share = lambda pred: sum(1 for v in vals if pred(v)) / len(vals)
        p = []
        if role in ("price", "quantity") and share(lambda v: v["norm_type"] in NUMERIC) < 0.6:
            p.append(f"MISMATCH column {letter} is {role} but only {share(lambda v: v['norm_type'] in NUMERIC):.0%} of its values are numbers")
        if role == "percent":
            nums = [v for v in vals if v["norm_type"] in NUMERIC]
            if not nums or share(lambda v: v["norm_type"] == "percent" or (v["norm_type"] == "decimal" and Decimal(v["norm"]) <= 1)) < 0.6:
                p.append(f"MISMATCH column {letter} is percent but its values are not rates (no % format, values above 1)")
        if role == "date" and share(lambda v: v["norm_type"] == "date") < 0.6:
            p.append(f"MISMATCH column {letter} is date but only {share(lambda v: v['norm_type'] == 'date'):.0%} of its values are dates")
        if role == "key":
            keys = [str(v["norm"]) for v in vals]
            if len(set(keys)) < 0.95 * len(keys):
                rows_k = [r for r in data if letter in r["values"] and r["values"][letter]["norm_type"] != "empty"]
                partner = next((c["letter"] for c in columns if c["letter"] != letter and len(
                    {(str(r["values"][letter]["norm"]), str(r["values"].get(c["letter"], {}).get("norm"))) for r in rows_k})
                    == len(rows_k)), None)
                if partner:
                    col["key_with"] = [partner]
                    p.append(f"WARN column {letter} is key but repeats; unique together with column {partner} (composite key)")
                else:
                    p.append(f"MISMATCH column {letter} is key but its values repeat ({len(keys) - len(set(keys))} repeats)")
            if all(v["norm_type"] == "decimal" for v in vals) and [Decimal(k) for k in keys] == [Decimal(i) for i in range(1, len(keys) + 1)]:
                p.append(f"MISMATCH column {letter} is key but holds 1..{len(keys)}: a row number")
        if role == "range" and share(lambda v: bool(RANGE_MARK.search(str(v["raw"]))) or v.get("qualifier")) < 0.6:
            p.append(f"WARN column {letter} is range but most values do not look like a band")
        if p:
            out[letter] = p
    return out


def _code_column(columns: list, records: list) -> dict | None:
    """The column that looks most like a key: almost all data values code-shaped and unique."""
    data = [r for r in records if r["kind"] == "data"]
    best = None
    for col in columns:
        cells = [r["values"][col["letter"]] for r in data
                 if col["letter"] in r["values"] and r["values"][col["letter"]]["norm_type"] not in ("empty", "unknown")]
        vals = [str(v["norm"]) for v in cells]
        # Text codes with a letter: numbers, dates and amounts are values, not names of rows.
        if len(vals) < 2 or sum(1 for v in cells if v["norm_type"] == "text") < 0.8 * len(cells):
            continue
        shaped = sum(1 for v in vals if CODE_SHAPE.match(v) and re.search(r"[A-Za-z]", v)) / len(vals)
        if shaped >= 0.8 and len(set(vals)) >= 0.95 * len(vals) and (best is None or len(vals) > best[1]):
            best = (col, len(vals))
    return best[0] if best else None


def check_rows(columns: list, records: list) -> list[str]:
    """A total or subtotal should equal the data and adjustment (discount) rows above it (since the previous total), per number column."""
    out = []
    start = 0
    for i, r in enumerate(records):
        if r["kind"] not in ("subtotal", "total"):
            continue
        for col in columns:
            v = r["values"].get(col["letter"])
            if not v or v["norm_type"] != "decimal":
                continue
            parts = [Decimal(x["values"][col["letter"]]["norm"]) for x in records[start:i]
                     if x["kind"] in ("data", "adjustment") and col["letter"] in x["values"] and x["values"][col["letter"]]["norm_type"] == "decimal"]
            if parts and sum(parts) != Decimal(v["norm"]):
                out.append(f"WARN row {r['row']} ({r['kind']}): {v['cell']}={v['norm']}, data rows above sum to {sum(parts)}")
        start = i + 1
    for r in records:
        if r["kind"] == "tax" and not any(v["norm_type"] == "percent" or v.get("formula") for v in r["values"].values()):
            out.append(f"WARN row {r['row']} (tax): no percent and no formula on the row")
    return out


def classify_block(s: Sheet, b: Block, by_cell, reasoning: str) -> dict:
    """The LLM's answer for one block, checked; one fix round when code finds ERRORs."""
    table = b.kind == "table"
    view, enums = card(s, b, by_cell)
    sch = schema(enums, table)
    answer, meta = ask(SYSTEM, view, sch, reasoning)
    calls = [{"meta": meta}]
    if answer is None:
        return {"answer": None, "calls": calls, "problems": ["ERROR the LLM gave no usable answer"]}
    result = _apply(s, b, answer, by_cell, table)
    errors = [p for p in result["problems"] if p.startswith("ERROR")]
    if errors:
        fix = (f"{view}\n\nYour previous answer:\n{json.dumps(answer, ensure_ascii=False)}\n\n"
               "Problems found by code; fix them and answer again in full:\n" + "\n".join(errors))
        again, meta2 = ask(SYSTEM, fix, sch, reasoning)
        calls.append({"meta": meta2, "fix_for": errors})
        if again is not None:
            answer, result = again, _apply(s, b, again, by_cell, table)
    return {"answer": answer, "calls": calls, **result}


def _apply(s: Sheet, b: Block, answer: dict, by_cell, table: bool) -> dict:
    problems = []
    if not table:
        if answer["route"] in ("master", "record"):
            problems.append(f"WARN code cut this block as {b.kind}, not a table, but the route is {answer['route']}")
        return {"problems": problems}
    special = {x["row"]: x["kind"] for x in answer["special_rows"]}
    header = sorted(set(answer["header_rows"]) - set(special))
    if set(answer["header_rows"]) & set(special):
        problems.append(f"WARN rows {sorted(set(answer['header_rows']) & set(special))} are both header and special")
    captions, columns, records = rebuild(s, b, header, special, by_cell)
    roles = {x["col"]: x["role"] for x in answer["columns"]}
    by_col = check_roles(columns, records, roles)
    for col in columns:
        if col["letter"] in roles:
            col["role"] = roles[col["letter"]]
            col["role_status"] = "uncertain" if any(p.startswith(("ERROR", "MISMATCH")) for p in by_col.get(col["letter"], [])) else "inferred"
    problems += [p for ps in by_col.values() for p in ps]
    if answer["route"] in ("master", "record") and not any(
            c.get("role") == "key" and c.get("role_status") != "uncertain" for c in columns):
        cand = _code_column(columns, records)
        if cand is not None:
            cand["llm_role"], cand["role"], cand["role_status"], cand["role_origin"] = cand.get("role"), "key", "uncertain", "code"
            problems.append(f"WARN no usable key column from the LLM; code takes column {cand['letter']} (unique codes) as key, to confirm")
    if answer["route"] in ("master", "record") and not any(r in ("key", "name", "range") for r in roles.values()):
        problems.append(f"WARN route {answer['route']} but no column is key, name or range: nothing to look a row up by")
    if answer["route"] in ("master", "record") and not header:
        problems.append("WARN a table with no header row")
    problems += check_rows(columns, records)
    return {"header_rows": header, "captions": captions, "columns": columns, "records": records, "problems": problems}


def classify(wb: Workbook, data: dict, reasoning: str = "low") -> list[dict]:
    """Adds route, header, roles and row kinds to `data` in place. Returns one log entry per block."""
    _, by_cell, _ = flag_index(wb)
    flags_by_id = {f["id"]: f for f in data["flags"]}
    sheets = {x["name"]: x for x in data["sheets"]}
    log = []
    for s in wb.sheets:
        d = sheets[s.name]
        tables = {x["id"]: x for x in d["blocks"]}
        d["other_blocks"] = []
        for b in s.blocks:
            res = classify_block(s, b, by_cell, reasoning)
            log.append({"block": b.id, **{k: res[k] for k in ("answer", "calls", "problems")}})
            ans = res["answer"]
            if b.kind != "table":
                d["other_blocks"].append({"id": b.id, "range": b.range, "kind": b.kind, "route": ans["route"] if ans else None,
                                          "route_origin": "llm", "what_it_is": ans["what_it_is"] if ans else "",
                                          "problems": res["problems"]})
                continue
            t = tables[b.id]
            t["problems"] = res["problems"]
            if ans is None:
                continue
            t.update(route=ans["route"], route_origin="llm", route_status="inferred", what_it_is=ans["what_it_is"],
                     parser_header_rows=t["header_rows"], header_rows=res["header_rows"], captions=res["captions"],
                     columns=res["columns"], records=res["records"])
            # The parser's "no header row found" is answered when the LLM chose a header that code
            # could read, or said the block is a form (labels and values have no header row).
            if res["header_rows"] or ans["route"] == "form":
                for fid in list(t.get("flags", [])):
                    f = flags_by_id.get(fid)
                    if f and f["kind"] == "layout_ambiguous" and "no header" in f["reason"]:
                        f["status"] = "resolved"
                        f["resolved_by"] = f"M2: header rows {res['header_rows']}" if res["header_rows"] else "M2: route form"
                        t["flags"].remove(fid)
    return log


def main(src: Path, domain: str = "", reasoning: str = "low") -> None:
    import hashlib as _h

    wb = parse_xlsx(src, total_labels(domain) if domain else ())
    data = build(wb, _h.md5(src.read_bytes()).hexdigest())
    log = classify(wb, data, reasoning)
    out = Path("out/store")
    (out / f"{src.stem}.m2.json").write_text(json.dumps({**data, "m2_log": log, "model": llm.MODEL},
                                                        ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (out / f"{src.stem}.m2.txt").write_text(render(data), encoding="utf-8")
    secs = sum(c["meta"].get("seconds") or 0 for x in log for c in x["calls"] if not c["meta"].get("cached"))
    n_calls = sum(len(x["calls"]) for x in log)
    print("\n".join(summary(data)))
    print(f"model {llm.MODEL}: {n_calls} calls ({sum(1 for x in log for c in x['calls'] if c['meta'].get('cached'))} cached), {secs:.0f}s")
    for x in log:
        route = x["answer"]["route"] if x["answer"] else "NO ANSWER"
        print(f"- {x['block']}: {route}" + "".join(f"\n    {p}" for p in x["problems"]))
    print(f"-> {out / (src.stem + '.m2.txt')}")


if __name__ == "__main__":
    args = sys.argv[1:]
    domain = args[args.index("--domain") + 1] if "--domain" in args else ""
    files = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--domain")]
    main(Path(files[0]), domain, "medium" if "--think" in args else "low")
