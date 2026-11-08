"""M3: rules attached to what they apply to, links between files, and flags that need more than one cell.

Works on several workbooks at once (one business's files). Each is read by M1/M2 (store.load,
store.classify; M2 answers come from the cache when the block was asked before). Then code only:

Rules. Every sentence that may state a condition is a rule: ※ lines, notes inside tables, comments,
text blocks the LLM routed as rule, and each row of a table routed as rule. No regex on ※: English
"NB:" lines count the same. A rule is attached by the first step that holds:

    mark      the rule's mark (※1) is written in a cell          -> that record / column   certain
    comment   a cell comment                                     -> that value            certain
    rule_table a row of a table routed as rule                    -> the file              inferred
    inside    the sentence sits inside a table block              -> that block            inferred
    adjacent  a text block right under a business table           -> that table            inferred
    cover_sheet a note on a sheet holding only titles / forms      -> the file              inferred
    sheet     nothing else                                       -> the sheet + flag rule_unscoped

and, whatever step attached it, `mention` adds every record whose key (a code of 3+ characters) the
sentence names, in any loaded file.

Links. same_key: key columns of two blocks that share values (a past quote's codes and the price
list). formula_ref: formulas that read another sheet. doc_ref: a rule that names another loaded file.

Relations. What two linked tables are to each other: derives, copy, version, complement, uses (see
`relations`). Each table's period of validity is read from the title lines above it.

Calculations (store.formulas). How each formula column and formula cell is calculated, with references
named by header, row label or input label; a derives relation lists the lookups that read the other
table (which column, by which key).

Flags (group B, docs/mo_hinh_du_lieu.md): key_conflict (a record whose price is in none of the master
editions it goes with, or two masters that are not editions of one table holding different prices
for a code), key_dangling (a record's key found in no master it links to), expired / not_started (a
row's date span, a date in a column header with 〜, or a price table's period, against `as_of`),
total_mismatch (a typed total row that does not add up), total_skips (a number row no total formula
reads), and lookup_missing / lookup_stale / formula_error (store.formulas). A flag asks; code changes no value.

    python -m store.link --as-of 2026-10-28 --name kintai_ja [--corrections out/corrections.json] <file.xlsx> [...]
        ->  out/store/<name>.m3.json + .txt
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path

from openpyxl.utils.cell import range_boundaries

from openpyxl.formula.tokenizer import Tokenizer
from catalog import match_key, total_labels
from ingest.excel import parse_xlsx
from ingest.version import EDITION, _dates, hint, overlap
from store import corrections, formulas
from store.classify import check_rows, classify
from store.load import build

KEY_MIN = 3  # shorter codes match too much inside sentences
KEY_EDGE = r"[0-9a-z\-_]"
# Marks that open or close a span ("2026/4/1〜", "〜2026/3/31"); script marks, not words of any business.
SPAN_MARKS = ("〜", "~", "～")
ADJACENT_ROWS = 3  # a text block this close under a table belongs to it
KEY_SEP = re.compile(r"\s*[|/:#]\s*")  # code|variant written in one key cell
COMPOSITE = 0.8  # share of a key column's rows that must read code + separator + variant


def _rid(file: str, block: str, row: int) -> str:
    return f"{file}!{block}!r{row}"


def _key_columns(data: dict) -> list[dict]:
    """Key columns of the table blocks: {file, block, sheet, letter, route, keys: {match_key: [record ids]}}.
    A key written as code + variant (L-T480|A) makes the column holding the code alone a key column too."""
    out = []
    for s in data["sheets"]:
        for b in s["blocks"]:
            letters = [c["letter"] for c in b["columns"] if c.get("role") == "key"]
            letters += [x for x in map(lambda k: _code_part(b, k), letters) if x and x not in letters]
            for letter in letters:
                keys: dict[str, list[str]] = {}
                for r in b["records"]:
                    v = r["values"].get(letter)
                    if r["kind"] == "data" and v and v.get("norm") not in (None, ""):
                        keys.setdefault(match_key(v["norm"]), []).append(_rid(data["source"], b["id"], r["row"]))
                if keys and all(k.isdigit() for k in keys):
                    continue  # line numbers (1, 2, 3 ...) name rows of one table, not things across files
                out.append({"file": data["source"], "sheet": s["name"], "block": b["id"], "letter": letter,
                            "route": b.get("route"), "keys": keys})
    return out


def _code_part(b: dict, letter: str) -> str | None:
    """The column whose value is the first part of a composite key (key "L-T480|A", code column "L-T480")."""
    rows = [r for r in b["records"] if r["kind"] == "data" and letter in r["values"]]
    parts = [(r, KEY_SEP.split(str(r["values"][letter]["norm"]), 1)) for r in rows]
    parts = [(r, p[0]) for r, p in parts if len(p) == 2 and p[0]]
    if len(parts) < 2 or len(parts) < COMPOSITE * len(rows):
        return None
    for c in b["columns"]:
        if c["letter"] == letter:
            continue
        same = sum(match_key((r["values"].get(c["letter"]) or {}).get("norm") or "") == match_key(code) for r, code in parts)
        if same >= COMPOSITE * len(parts):
            return c["letter"]
    return None


def _records(datas: list[dict]) -> dict[str, tuple[dict, dict, dict]]:
    """record id -> (file data, block, record)."""
    return {_rid(d["source"], b["id"], r["row"]): (d, b, r) for d in datas for s in d["sheets"] for b in s["blocks"]
            for r in b["records"]}


def _prices(b: dict, r: dict, headers: set[str] | None = None) -> list[Decimal]:
    """Price values of a record; with `headers`, only the price columns whose header is one of them."""
    return [Decimal(r["values"][c["letter"]]["norm"]) for c in b["columns"]
            if c.get("role") == "price" and c["letter"] in r["values"] and r["values"][c["letter"]]["norm_type"] == "decimal"
            and (headers is None or match_key(c.get("header") or "") in headers)]


def _price_headers(b: dict) -> set[str]:
    return {match_key(c.get("header") or "") for c in b["columns"] if c.get("role") == "price" and c.get("header")}


def _in(cell: str, rng: str) -> bool:
    c1, r1, c2, r2 = range_boundaries(rng)
    m = re.match(r"([A-Z]+)(\d+)", cell)
    col = range_boundaries(f"{cell}:{cell}")[0]
    return c1 <= col <= c2 and r1 <= int(m.group(2)) <= r2


def text_units(d: dict) -> list[dict]:
    """Every sentence of one file that may be a rule, once per cell."""
    units: dict[tuple[str, str], dict] = {}
    for s in d["sheets"]:
        routes = {b["id"]: b.get("route") for b in s.get("other_blocks", [])}
        for t in s["texts"]:
            route = routes.get(t["block"])
            if route in ("meta", "form", "ignore") or (route is None and t["block_kind"] not in ("note", "text")):
                continue
            units[(s["name"], t["cell"])] = {"sheet": s["name"], "cell": t["cell"], "text": str(t["text"]),
                                             "source": "knowledge" if route == "knowledge" else "text", "block": t["block"]}
        for b in s["blocks"]:
            for r in b["records"]:
                if r["kind"] == "note":
                    for v in r["values"].values():
                        if v["norm_type"] == "text":
                            units[(s["name"], v["cell"])] = {"sheet": s["name"], "cell": v["cell"], "text": v["raw"],
                                                             "source": "table_note", "block": b["id"]}
            if b.get("route") == "rule":
                heads = {c["letter"]: c["header"] for c in b["columns"]}
                for r in b["records"]:
                    if r["kind"] != "data":
                        continue
                    parts = [f"{heads.get(k) or k}: {v['raw']}" for k, v in r["values"].items() if v.get("raw") not in (None, "")]
                    first = next(iter(r["values"].values()))["cell"]
                    units[(s["name"], first)] = {"sheet": s["name"], "cell": first, "text": "; ".join(parts),
                                                 "source": "rule_table", "block": b["id"], "row": r["row"]}
        for n in s["notes"]:
            key = (s["name"], n["cell"])
            if n["mark"] == "comment":
                units[(s["name"], n["cell"] + "#comment")] = {"sheet": s["name"], "cell": n["cell"], "text": n["text"],
                                                              "source": "comment"}
            elif key in units:
                units[key]["mark"] = n["mark"]
                units[key]["referenced_by"] = [a for a in n["referenced_by"] if a != n["cell"]]
            else:
                units[key] = {"sheet": s["name"], "cell": n["cell"], "text": n["text"], "source": "note", "mark": n["mark"],
                              "referenced_by": [a for a in n["referenced_by"] if a != n["cell"]]}
    return list(units.values())


def _owner(s: dict, cell: str) -> tuple[str, dict | None, dict | None]:
    """Where a cell sits: ('record'|'column'|'caption'|'none', block, record)."""
    for b in s["blocks"]:
        if not _in(cell, b["range"]):
            continue
        for r in b["records"]:
            if any(v["cell"] == cell for v in r["values"].values()):
                return "record", b, r
        if any(cell in c["header_cells"] for c in b["columns"]):
            return "column", b, None
        return "caption", b, None
    return "none", None, None


def attach(datas: list[dict], key_cols: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    """Rules with their scopes, the mention / doc links they make, and rule_unscoped flags."""
    rules, links, flags = [], [], []
    families = {d["source"]: re.sub(r"[・_\s]", "", hint(d["source"]).family) for d in datas}
    key_index: dict[str, list[str]] = {}
    for kc in key_cols:
        for k, rids in kc["keys"].items():
            if len(k) >= KEY_MIN:
                key_index.setdefault(k, []).extend(rids)
    for d in datas:
        f = d["source"]
        sheets = {s["name"]: s for s in d["sheets"]}
        for i, u in enumerate(text_units(d), 1):
            s = sheets[u["sheet"]]
            rid = f"{f}!R{i}"
            scopes = []
            if u.get("referenced_by"):
                for a in u["referenced_by"]:
                    where, b, r = _owner(s, a)
                    if where == "record":
                        scopes.append({"kind": "record", "id": _rid(f, b["id"], r["row"]), "by": "mark", "status": "certain"})
                    elif where == "column":
                        letter = re.match(r"[A-Z]+", a).group()
                        scopes.append({"kind": "column", "id": f"{f}!{b['id']}!{letter}", "by": "mark", "status": "certain"})
                    else:
                        scopes.append({"kind": "value", "id": f"{f}!{u['sheet']}!{a}", "by": "mark", "status": "certain"})
            elif u["source"] == "comment":
                scopes.append({"kind": "value", "id": f"{f}!{u['sheet']}!{u['cell']}", "by": "comment", "status": "certain"})
            elif u["source"] == "rule_table":
                scopes.append({"kind": "file", "id": f, "by": "rule_table", "status": "inferred"})
            else:
                inside = next((b for b in s["blocks"] if _in(u["cell"], b["range"])), None)
                if inside is not None:
                    scopes.append({"kind": "block", "id": f"{f}!{inside['id']}", "by": "inside", "status": "inferred"})
                else:
                    top = next((b["range"].split(":")[0] for b in s.get("other_blocks", []) if b["id"] == u.get("block")), u["cell"])
                    near = _adjacent(s, top if range_boundaries(f"{top}:{top}")[0] == range_boundaries(f"{u['cell']}:{u['cell']}")[0] else u["cell"])
                    if near is not None:
                        scopes.append({"kind": "block", "id": f"{f}!{near['id']}", "by": "adjacent", "status": "inferred"})
                    elif all(b.get("route") in ("meta", "ignore", "form") for b in s["blocks"]):
                        # A cover or template sheet: its notes speak about the whole file.
                        scopes.append({"kind": "file", "id": f, "by": "cover_sheet", "status": "inferred"})
            text_key = match_key(u["text"])
            for k, rids in key_index.items():
                for m in re.finditer(re.escape(k), text_key):
                    before = text_key[m.start() - 1: m.start()]
                    after = text_key[m.end(): m.end() + 1]
                    if re.fullmatch(KEY_EDGE, before or " ") or re.fullmatch(KEY_EDGE, after or " "):
                        continue
                    for target in rids:
                        if target.startswith(f"{f}!") and any(target == x["id"] for x in scopes):
                            continue
                        scopes.append({"kind": "record", "id": target, "by": "mention", "status": "inferred", "key": k})
                        links.append({"kind": "mentions", "from": rid, "to": target, "key": k})
                    break
            plain = re.sub(r"[・_\s]", "", unicodedata.normalize("NFKC", u["text"]))
            for other, fam in families.items():
                if other != f and len(fam) >= 4 and fam in plain:
                    links.append({"kind": "doc_ref", "from": rid, "to": other})
            if not any(x["by"] != "mention" for x in scopes):
                scopes.insert(0, {"kind": "sheet", "id": f"{f}!{u['sheet']}", "by": "sheet", "status": "uncertain"})
                flags.append({"kind": "rule_unscoped", "level": "warn", "target": rid,
                              "reason": "no table found for this rule; attached to its sheet"})
            rules.append({"id": rid, "file": f, "sheet": u["sheet"], "cell": u["cell"], "text": u["text"],
                          "source": u["source"], "mark": u.get("mark"), "scopes": scopes})
    return rules, links, flags


def _adjacent(s: dict, cell: str):
    """The table right above a text cell (a few rows up, overlapping columns), or right beside it."""
    col = range_boundaries(f"{cell}:{cell}")[0]
    row = int(re.search(r"\d+", cell).group())
    best = None
    for b in s["blocks"]:
        if b.get("route") in ("meta", "ignore", "form"):
            continue  # a note under a revision history is about the file, not about the history
        c1, r1, c2, r2 = range_boundaries(b["range"])
        if 0 < row - r2 <= ADJACENT_ROWS and c1 <= col <= c2 and (best is None or r2 > best[1]):
            best = (b, r2)
    return best[0] if best else None


def same_key(key_cols: list[dict]) -> list[dict]:
    """Key columns of different blocks that share values: column links and record links."""
    links = []
    for i, a in enumerate(key_cols):
        for b in key_cols[i + 1:]:
            if (a["file"], a["block"]) == (b["file"], b["block"]):
                continue
            shared = set(a["keys"]) & set(b["keys"])
            if len(shared) >= 2 or (shared and min(len(a["keys"]), len(b["keys"])) <= 3):
                links.append({"kind": "same_key_columns", "from": f"{a['file']}!{a['block']}!{a['letter']}",
                              "to": f"{b['file']}!{b['block']}!{b['letter']}", "shared": len(shared),
                              "routes": [a["route"], b["route"]]})
                for k in sorted(shared):
                    for ra in a["keys"][k]:
                        for rb in b["keys"][k]:
                            links.append({"kind": "same_key", "from": ra, "to": rb, "key": k})
    return links


def _refs(formula: str) -> list[str]:
    """Cell and range references of a formula."""
    try:
        toks = Tokenizer(formula).items
    except Exception:
        return []
    return [t.value for t in toks if t.type == "OPERAND" and t.subtype == "RANGE"]


def formula_refs(workbooks: list) -> list[dict]:
    """Formulas that read another sheet (inside one file)."""
    out = []
    for wb in workbooks:
        for s in wb.sheets:
            for c in s.cells.values():
                if not c.formula:
                    continue
                for ref in _refs(c.formula):
                    if "!" in ref:
                        sheet = ref.rsplit("!", 1)[0].strip("'").replace("''", "'")
                        if sheet != s.name:
                            out.append({"kind": "formula_ref", "from": f"{wb.source}!{s.name}!{c.addr}", "to": f"{wb.source}!{ref}"})
    return out


def _price_status(b: dict, r: dict) -> list[str]:
    return [r["values"][c["letter"]]["status"] for c in b["columns"]
            if c.get("role") == "price" and c["letter"] in r["values"] and r["values"][c["letter"]]["norm_type"] == "decimal"]


def check_keys(links: list[dict], key_cols: list[dict], recs: dict, rels: list[dict] = ()) -> list[dict]:
    """key_conflict, once per key and pair of blocks:
    - a record (a past quote, a contract) whose price is in none of the masters that hold its key;
    - two masters whose same-named price columns share no number for the key (`info` when one side
      is all uncertain: a hidden or struck old table).
    key_dangling: a record's key found in no master its key column links to.
    With `rels`, two masters are compared only when one is a copy of the other (editions may differ,
    and a buy-back list and a sales list are other kinds of price), and a record is compared with the
    editions it goes with; a price found only in another edition is `info`."""
    flags = []
    copies = {tuple(sorted((r["from"], r["to"]))) for r in rels if r["kind"] == "copy"}
    chosen: dict[str, set[str]] = {}
    for r in rels:
        if r["kind"] == "uses":
            chosen.setdefault(r["from"], set()).add(r["to"])
    rec_other: dict[str, set[str]] = {}
    pairs = [(x["from"], x["to"], x["key"]) for x in links if x["kind"] == "same_key"]
    block_of = lambda rid: rid.rsplit("!r", 1)[0]
    rec_side: dict[str, set[str]] = {}  # record id -> master record ids sharing its key
    mm: dict[tuple[str, str, str], tuple[set[str], set[str]]] = {}
    for a, b, k in pairs:
        ra, rb = recs[a][1].get("route"), recs[b][1].get("route")
        if ra == "master" and rb == "master":
            if rels and tuple(sorted((block_of(a), block_of(b)))) not in copies:
                continue
            key = tuple(sorted((block_of(a), block_of(b)))) + (k,)
            side = mm.setdefault(key, (set(), set()))
            (side[0] if block_of(a) == key[0] else side[1]).add(a)
            (side[1] if block_of(b) == key[1] else side[0]).add(b)
        elif "master" in (ra, rb):
            rec, mas = (a, b) if rb == "master" else (b, a)
            if block_of(rec) in chosen and block_of(mas) not in chosen[block_of(rec)]:
                rec_other.setdefault(rec, set()).add(mas)
            else:
                rec_side.setdefault(rec, set()).add(mas)
    for rec, masters in rec_side.items():
        _, b, r = recs[rec]
        mine = set(_prices(b, r))
        if not mine:
            continue
        # A hidden or struck row (an old price list, a dropped item) does not make a price valid: compare
        # with the current rows first, and say so when the price only matches an old one. A master row
        # with no number in its price columns (a price written as text) cannot be compared: skipped.
        def priced(m):
            return [st for st in _price_status(recs[m][1], recs[m][2])]
        old = {m for m in masters if priced(m) and all(st == "uncertain" for st in priced(m))}
        current = {m for m in masters - old if priced(m)}
        now = set().union(*(_prices(recs[m][1], recs[m][2]) for m in current)) if current else set()
        before = set().union(*(_prices(recs[m][1], recs[m][2]) for m in old)) if old else set()
        other = set().union(*(_prices(recs[m][1], recs[m][2]) for m in rec_other.get(rec, ()))) if rec_other.get(rec) else set()
        if current and not mine & now and mine & other:
            flags.append({"kind": "key_conflict", "level": "info", "target": rec, "other": sorted(rec_other[rec]),
                          "reason": f"price {sorted(map(str, mine))} is that of another edition of the master, not of the one this record goes with"})
        elif current and not mine & now:
            why = " it matches only a hidden/old row" if mine & before else " no row holds it"
            flags.append({"kind": "key_conflict", "level": "warn", "target": rec, "other": sorted(current),
                          "reason": f"price {sorted(map(str, mine))} is in none of the {len(current)} current master rows with this key "
                                    f"(they hold {sorted(map(str, now))});{why}"})
        elif old and not (masters - old):
            flags.append({"kind": "key_conflict", "level": "warn", "target": rec, "other": sorted(old),
                          "reason": "this key is only in hidden/old master rows" + (" (price matches the old row)" if mine & before else
                                                                                    f" holding {sorted(map(str, before))}")})
    for (ba, bb, k), (side_a, side_b) in mm.items():
        blk_a, blk_b = recs[next(iter(side_a))][1], recs[next(iter(side_b))][1]
        same = _price_headers(blk_a) & _price_headers(blk_b)
        if not same:
            continue
        pa = set().union(*(_prices(recs[x][1], recs[x][2], same) for x in side_a))
        pb = set().union(*(_prices(recs[x][1], recs[x][2], same) for x in side_b))
        if pa and pb and not pa & pb:
            old = any(all(st == "uncertain" for x in side for st in _price_status(recs[x][1], recs[x][2])) for side in (side_a, side_b))
            flags.append({"kind": "key_conflict", "level": "info" if old else "warn", "target": f"{ba}!{k}", "other": [bb],
                          "reason": f"key {k}: {ba.split('!', 1)[1]} {sorted(map(str, pa))} vs {bb.split('!', 1)[1]} "
                                    f"{sorted(map(str, pb))} share no number" + (" (one side is a hidden/old table)" if old else "")})
    masters = [kc for kc in key_cols if kc["route"] == "master"]
    linked = {(l["from"], l["to"]) for l in links if l["kind"] == "same_key_columns"}
    for kc in key_cols:
        if kc["route"] != "record":
            continue
        me = f"{kc['file']}!{kc['block']}!{kc['letter']}"
        partners = [m for m in masters if (me, f"{m['file']}!{m['block']}!{m['letter']}") in linked
                    or (f"{m['file']}!{m['block']}!{m['letter']}", me) in linked]
        if not partners:
            continue
        known = set().union(*(m["keys"] for m in masters))
        for k, rids in kc["keys"].items():
            if k not in known:
                flags.append({"kind": "key_dangling", "level": "warn", "target": rids[0], "key": k,
                              "reason": f"key {k} is in no master table (linked: {', '.join(m['block'] for m in partners)})"})
    return flags


def _header_span(header: str) -> dict:
    """valid_from / valid_to read from a column header: a date with 〜 after it starts, before it ends."""
    out = {}
    t = unicodedata.normalize("NFKC", header)
    for d in _dates(t, "header"):
        q = unicodedata.normalize("NFKC", d["quote"])
        at = t.find(q)
        if at < 0 or len(d["date"]) < 7:
            continue
        before, after = t[max(0, at - 1): at], t[at + len(q): at + len(q) + 1]
        if after and after in SPAN_MARKS:
            out["valid_from"] = d["date"]
        elif before and before in SPAN_MARKS:
            out["valid_to"] = d["date"]
    return out


def check_dates(datas: list[dict], as_of: str) -> list[dict]:
    flags = []
    for d in datas:
        for s in d["sheets"]:
            for b in s["blocks"]:
                for c in b["columns"]:
                    span = _header_span(c.get("header") or "")
                    if span:
                        c.update(span)
                    if span.get("valid_to") and span["valid_to"] < as_of:
                        flags.append({"kind": "expired", "level": "block", "target": f"{d['source']}!{b['id']}!{c['letter']}",
                                      "reason": f"column header says valid until {span['valid_to']}, before {as_of}"})
                    if span.get("valid_from") and span["valid_from"] > as_of:
                        flags.append({"kind": "not_started", "level": "block", "target": f"{d['source']}!{b['id']}!{c['letter']}",
                                      "reason": f"column header says valid from {span['valid_from']}, after {as_of}"})
                dates = [c["letter"] for c in b["columns"] if c.get("role") == "date"
                         or (c.get("role") is None and c.get("value_type") == "date")]
                if len(dates) < 2:
                    continue
                for r in b["records"]:
                    ds = sorted(r["values"][k]["norm"][:10] for k in dates if k in r["values"] and r["values"][k]["norm_type"] == "date")
                    if len(ds) < 2:
                        continue
                    rid = _rid(d["source"], b["id"], r["row"])
                    if ds[-1] < as_of:
                        flags.append({"kind": "expired", "level": "block", "target": rid,
                                      "reason": f"row's date span {ds[0]}..{ds[-1]} ended before {as_of}"})
                    elif ds[0] > as_of:
                        flags.append({"kind": "not_started", "level": "block", "target": rid,
                                      "reason": f"row's date span {ds[0]}..{ds[-1]} starts after {as_of}"})
    return flags


def check_periods(tabs: dict[str, dict], as_of: str) -> list[dict]:
    """A price table whose period, written above it, ended before or starts after `as_of`."""
    flags = []
    for t in tabs.values():
        p = t["period"]
        if t["route"] != "master" or not p:
            continue
        where = "the file's first sheet" if p.get("source") == "file" else "its title"
        if p.get("valid_to") and p["valid_to"] < as_of:
            flags.append({"kind": "expired", "level": "block", "target": t["id"],
                          "reason": f"table valid until {p['valid_to']} ({where}: {p['quote']}), before {as_of}"})
        elif p.get("valid_from") and p["valid_from"] > as_of:
            flags.append({"kind": "not_started", "level": "block", "target": t["id"],
                          "reason": f"table valid from {p['valid_from']} ({where}: {p['quote']}), after {as_of}"})
    return flags


def check_totals(datas: list[dict]) -> list[dict]:
    """A typed total that is not the sum of the rows above it (check_rows); a total cell holding a formula is
    what its formula says, so instead: rows of a number column that no total formula of the column reads."""
    flags = []
    for d in datas:
        for s in d["sheets"]:
            for b in s["blocks"]:
                at = {v["cell"]: v for r in b["records"] for v in r["values"].values()}
                for p in check_rows(b["columns"], b["records"]):
                    m = re.search(r"\): ([A-Z]+\d+)=", p)
                    if "sum to" in p and not (m and at.get(m[1], {}).get("formula")):
                        flags.append({"kind": "total_mismatch", "level": "warn", "target": f"{d['source']}!{b['id']}", "reason": p})
                for col in b["columns"]:
                    totals = [r for r in b["records"] if r["kind"] in ("subtotal", "total") and r["values"].get(col["letter"], {}).get("formula")]
                    if not totals:
                        continue
                    n = range_boundaries(f"{col['letter']}1")[0]
                    read = set().union(*(formulas.rows_read(r["values"][col["letter"]]["formula"], n) for r in totals))
                    left = [r for r in b["records"] if r["kind"] in ("data", "adjustment") and r["row"] < totals[-1]["row"]
                            and r["row"] not in read and r["values"].get(col["letter"], {}).get("norm_type") == "decimal"]
                    if left:
                        cells = [r["values"][col["letter"]]["cell"] for r in left]
                        flags.append({"kind": "total_skips", "level": "warn", "target": f"{d['source']}!{b['id']}!{col['letter']}", "cells": cells,
                                      "reason": f"no total formula of column {col['letter']} reads {', '.join(cells)}"})
    return flags


# ---------- relations: what two linked tables are to each other ----------
#
# same_key says two tables share codes; it does not say how they relate, and every pair is linked to every
# other one. Here each pair of tables gets one meaning, from what the files hold:
#
#     derives     formulas of one table read cells of the other                     (formula_ref)
#     copy        same columns, same codes, same prices                             (a list pasted into several files)
#     version     same columns, different prices or dates, or one is marked old     (2024 and 2026 price lists)
#     complement  same codes, other columns                                         (a price list and a cost sheet)
#     uses        a record or form table holding codes of a master                  (a past quote and the price list)
#
# A record is linked to one member of each family of versions and copies: the one valid on the record's
# date, else the one in the record's own file, else the newest. Prices are only compared along these links.

DMY = re.compile(r"(?<![\d/.])(\d{1,2})[/.](\d{1,2})[/.](\d{4})(?![\d/.])")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
MON = re.compile(r"(?<![\dA-Za-z])(?:(\d{1,2})\s*)?(" + "|".join(MONTHS) + r")[a-z]*\.?\s*(\d{4})(?!\d)", re.I)
BETWEEN = re.compile(r"[〜~～–—\-]|(?<![A-Za-z])(to|until|till|through)(?![A-Za-z])|から|まで|迄", re.I)
OPENS = re.compile(r"(?<![A-Za-z])(from|effective|eff\.?|since|starting)(?![A-Za-z])|以降|より|から|開始", re.I)
CLOSES = re.compile(r"(?<![A-Za-z])(until|till|through|expires?|expiry|valid to)(?![A-Za-z])|期限|[〜~～]", re.I)
# Words that mark an edition as old or current, read in sheet and file names and in title lines only.
OLD = re.compile(r"(?<![A-Za-z])(old|previous|superseded|obsolete|archived?)(?![A-Za-z])|旧|廃止|終了", re.I)
NEW = re.compile(r"(?<![A-Za-z])(latest|current)(?![A-Za-z])|最新|現行", re.I)
TITLE_CHARS = 80  # a line above a table this short is a title, not a sentence about something else
SAME_COLUMNS = 0.5  # share of value columns two editions of one table have in common
SAME_HEADER = 0.8  # "1–4席" and "座席単価（合計席数で帯を判定） / 1–4席" name one column
VALUE_ROLES = {"price", "percent", "quantity", "date", "period", "range"}  # what a table says about its codes
COPY = 0.9  # share of codes and of prices two copies have in common
EDITION_RATIO = 1.5  # a new edition moves prices, rarely by half or more; a buy-back list sits far below a sales list


def _dated(text: str) -> list[tuple[int, int, str]]:
    """Dates of at least a month in a text, with where they sit: (start, end, iso). Y-M-D and era forms
    (ingest.version), D/M/Y (M/D/Y when the second number cannot be a month), and English month names."""
    t = unicodedata.normalize("NFKC", str(text))
    out = []
    for d in _dates(t, "text"):
        i = t.find(d["quote"])
        if i >= 0 and len(d["date"]) >= 7:
            out.append((i, i + len(d["quote"]), d["date"]))
    for m in DMY.finditer(t):
        a, b = int(m[1]), int(m[2])
        day, mon = (b, a) if b > 12 else (a, b)
        try:
            out.append((m.start(), m.end(), dt.date(int(m[3]), mon, day).isoformat()))
        except ValueError:
            pass
    for m in MON.finditer(t):
        try:
            iso = dt.date(int(m[3]), MONTHS.index(m[2][:3].lower()) + 1, int(m[1] or 1)).isoformat()
        except ValueError:
            continue
        out.append((m.start(), m.end(), iso if m[1] else iso[:7]))
    return sorted(set(out))


def period_of(text: str) -> dict:
    """{valid_from, valid_to, quote} written in a text: "2024-04-01 〜 2026-03-31", "valid until 31/12/2026",
    "eff. 01/09/2026", "2026-04-01 〜 最新版". A lone date with no word around it (a quote date) is no period."""
    t = unicodedata.normalize("NFKC", str(text))
    ds = _dated(t)
    for (s1, e1, d1), (s2, e2, d2) in zip(ds, ds[1:]):
        if e1 <= s2 and len(t[e1:s2]) <= 40 and BETWEEN.search(t[e1:s2]) and d1 <= d2:
            return {"valid_from": d1, "valid_to": d2, "quote": t[s1:e2].strip()}
    for s, e, d in ds:
        before, after = t[max(0, s - 16): s], t[e: e + 6]
        if re.match(r"\s*([〜~～]|から|以降|より)", after) or OPENS.search(before):
            return {"valid_from": d, "quote": t[max(0, s - 16): e + 6].strip()}
        if re.match(r"\s*(まで|迄)", after) or CLOSES.search(before):
            return {"valid_to": d, "quote": t[max(0, s - 16): e + 6].strip()}
    return {}


def _first_row(rng: str) -> int:
    return range_boundaries(rng)[1]


def tables(datas: list[dict]) -> dict[str, dict]:
    """Every table block with what the files say about its edition:
    {id, file, sheet, block, route, heads, period, old, new, stamp, date}.
    period: from title lines above the table on its sheet, else from the file's first sheet;
    old / new: marks in the sheet name, the file name or those title lines;
    stamp: the latest date or edition number found there (orders two editions);
    date: the earliest date on the sheet (a quote's or a contract's own date)."""
    out = {}
    for d in datas:
        f = d["source"]
        first = d["sheets"][0] if d["sheets"] else None
        file_titles = [t["text"] for t in (first["texts"] if first else []) if len(str(t["text"])) <= TITLE_CHARS * 2]
        file_period = next((p for p in map(period_of, file_titles) if p), {})
        for s in d["sheets"]:
            cells = [str(t["text"]) for t in s["texts"]] + [str(v["raw"]) for b in s["blocks"] if b.get("route") == "form"
                                                             for r in b["records"] for v in r["values"].values()]
            sheet_dates = sorted(iso for c in cells for _, _, iso in _dated(c))
            above: dict | None = None
            for b in sorted(s["blocks"], key=lambda b: _first_row(b["range"])):
                top = _first_row(b["range"])
                titles = [str(t["text"]) for t in s["texts"] if int(re.search(r"\d+", t["cell"]).group()) <= top
                          and not any(_in(t["cell"], x["range"]) for x in s["blocks"]) and len(str(t["text"])) <= TITLE_CHARS * 2]
                titles += [str(c) for c in b.get("captions", []) if isinstance(c, str)]
                period = b.get("period_user") or next((p for p in map(period_of, reversed(titles)) if p), {})
                if not period and s is not first:
                    period = dict(file_period, source="file") if file_period else {}
                names = [s["name"], f] + [x for x in titles if len(x) <= TITLE_CHARS]
                stamps = sorted([iso for x in names for _, _, iso in _dated(x)]
                                + [p for p in (period.get("valid_from"), period.get("valid_to")) if p])
                editions = [tuple(map(int, re.findall(r"\d+", m[0]))) for x in names for m in EDITION.finditer(unicodedata.normalize("NFKC", x))]
                heads, headers = _heads(b), {c["letter"]: c.get("header") or "" for c in b["columns"]}
                if not any(c.get("header") for c in b["columns"]) and above and [c["letter"] for c in above["columns"]] == [c["letter"] for c in b["columns"]]:
                    # a table split by section lines: its header row is the one of the part above
                    heads, headers = _heads(above), {c["letter"]: c.get("header") or "" for c in above["columns"]}
                    b["header_from"] = above["id"]
                above = b if any(c.get("header") for c in b["columns"]) else above
                out[f"{f}!{b['id']}"] = {
                    "id": f"{f}!{b['id']}", "file": f, "sheet": s["name"], "block": b, "route": b.get("route"), "heads": heads, "headers": headers,
                    "period": period, "old": any(OLD.search(x) for x in names), "new": any(NEW.search(x) for x in names),
                    "stamp": (period.get("valid_from") or (stamps[-1] if stamps else ""), max(editions) if editions else ()),
                    "date": sheet_dates[0] if sheet_dates else None}
    return out


def _heads(b: dict) -> list[str]:
    """Headers of a table's value columns (all non-key columns when it has none)."""
    return ([match_key(c["header"]) for c in b["columns"] if c.get("header") and c.get("role") in VALUE_ROLES]
            or [match_key(c["header"]) for c in b["columns"] if c.get("header") and c.get("role") != "key"])


def _key_prices(t: dict, key_cols: list[dict], recs: dict) -> dict[str, set[Decimal]]:
    """code -> price values of the table's rows with that code."""
    out: dict[str, set[Decimal]] = {}
    for kc in key_cols:
        if f"{kc['file']}!{kc['block']}" != t["id"]:
            continue
        for k, rids in kc["keys"].items():
            for rid in rids:
                _, b, r = recs[rid]
                out.setdefault(k, set()).update(_prices(b, r))
    return out


def _same_columns(a: list[str], b: list[str]) -> float:
    """Share of the shorter table's value columns that the other table has too (headers close enough)."""
    small, big = sorted((a, b), key=len)
    if not small:
        return 0.0
    last = lambda x: x.rsplit("/", 1)[-1]  # "offerbycondition/a": a merged parent header, then the column's own
    near = lambda x, y: x == y or last(x) == last(y) or overlap(x, y) >= SAME_HEADER
    return sum(any(near(x, y) for y in big) for x in small) / len(small)


def _variants(t: dict, other: dict) -> tuple[dict, dict] | None:
    """When `t` has one row per code and variant (L-T480 | A | 289) and `other` puts the variants in its
    price columns (L-T480: A 289, B 259, C 219): {(code, variant): price} of each, else None."""
    tb, ob = t["block"], other["block"]
    price = [c for c in tb["columns"] if c.get("role") == "price"]
    # the variant is the header's last word: "Price by grade (excl. VAT) / A", "Grade A"
    wide = {match_key(other["headers"][c["letter"]].rsplit("/", 1)[-1].split()[-1]): c["letter"] for c in ob["columns"]
            if c.get("role") == "price" and other["headers"][c["letter"]].strip()}
    if len(price) != 1 or len(wide) < 2:
        return None
    data = [r for r in tb["records"] if r["kind"] == "data"]
    ovals = {match_key(r["values"][k]["norm"]) for r in ob["records"] if r["kind"] == "data" for k in r["values"]
             if ob["columns"] and any(c["letter"] == k and c.get("role") == "key" for c in ob["columns"])}
    val = lambda r, letter: match_key((r["values"].get(letter) or {}).get("norm") or "")
    code = next((c["letter"] for c in tb["columns"] if c.get("role") != "price"
                 and len({val(r, c["letter"]) for r in data} & ovals) >= 2), None)
    if not code:
        return None
    data = [r for r in data if val(r, code) in ovals]  # a list of every kind of item: only the rows of these codes
    var = next((c["letter"] for c in tb["columns"] if c.get("role") != "price" and c["letter"] != code
                and len({val(r, c["letter"]) for r in data} - {""}) >= 2 and {val(r, c["letter"]) for r in data} - {""} <= set(wide)), None)
    if not var:
        return None
    okey = next(c["letter"] for c in ob["columns"] if c.get("role") == "key")
    mine, theirs = {}, {}
    for r in data:
        v = r["values"]
        if code in v and var in v and price[0]["letter"] in v and v[price[0]["letter"]]["norm_type"] == "decimal":
            mine[(match_key(v[code]["norm"]), match_key(v[var]["norm"]))] = Decimal(v[price[0]["letter"]]["norm"])
    for r in ob["records"]:
        v = r["values"]
        if r["kind"] != "data" or okey not in v:
            continue
        for name, letter in wide.items():
            if letter in v and v[letter]["norm_type"] == "decimal":
                theirs[(match_key(v[okey]["norm"]), name)] = Decimal(v[letter]["norm"])
    return (mine, theirs) if set(mine) & set(theirs) else None


def _close(pa: dict, pb: dict, keys: list) -> bool:
    """Whether two tables' prices for the same codes are of one kind (median ratio within EDITION_RATIO)."""
    ratios = sorted(max(pa[k]) / max(pb[k]) for k in keys if max(pa[k]) > 0 and max(pb[k]) > 0)  # the top price: tiers and grades start there
    if not ratios:
        return True
    mid = ratios[len(ratios) // 2]
    return 1 / EDITION_RATIO <= mid <= EDITION_RATIO


def _newer(a: dict, b: dict) -> dict | None:
    """Which of two editions is the newer one, or None when the files do not say."""
    if a["old"] != b["old"]:
        return b if a["old"] else a
    if a["new"] != b["new"]:
        return a if a["new"] else b
    if a["stamp"] != b["stamp"] and all(x["stamp"][0] or x["stamp"][1] for x in (a, b)):
        return a if a["stamp"] > b["stamp"] else b
    return None


def relations(datas: list[dict], links: list[dict], key_cols: list[dict], recs: dict, as_of: str) -> tuple[list[dict], dict[str, dict]]:
    """Relations between tables (see above) and the table index they were read from."""
    tabs = tables(datas)
    out = []
    # derives: formulas, counted per pair of tables (or sheets when a cell is in no table)
    def where(file: str, sheet: str, cell: str) -> str:
        s = next((x for x in datas if x["source"] == file), {"sheets": []})
        sh = next((x for x in s["sheets"] if x["name"] == sheet), None)
        b = next((b for b in (sh["blocks"] if sh else []) if _in(cell, b["range"])), None)
        return f"{file}!{b['id']}" if b else f"{file}!{sheet}"
    count: Counter = Counter()
    for l in links:
        if l["kind"] != "formula_ref":
            continue
        f, sheet, cell = l["from"].split("!", 1)[0], *l["from"].split("!", 1)[1].rsplit("!", 1)
        ref = l["to"].split("!", 1)[1]
        to_sheet, to_cell = ref.rsplit("!", 1)
        to_sheet = to_sheet.strip("'").replace("''", "'")
        if to_sheet.startswith("["):
            continue  # another workbook
        to_cell = to_cell.replace("$", "").split(":")[0]
        if not re.fullmatch(r"[A-Z]{1,3}\d+", to_cell):
            continue
        count[(where(f, sheet, cell), where(f, to_sheet, to_cell))] += 1
    reads: dict[str, set[str]] = {}
    for (a, b), n in sorted(count.items()):
        if a != b:
            out.append({"kind": "derives", "from": a, "to": b, "cells": n})
            reads.setdefault(a, set()).add(b)
    # pairs of tables that share codes
    shared: dict[tuple[str, str], int] = {}
    for l in links:
        if l["kind"] == "same_key_columns":
            a, b = (x.rsplit("!", 1)[0] for x in (l["from"], l["to"]))
            if a in tabs and b in tabs and a != b:
                key = tuple(sorted((a, b)))
                shared[key] = max(shared.get(key, 0), l["shared"])
    prices = {t: _key_prices(tabs[t], key_cols, recs) for t in {x for p in shared for x in p}}
    family: dict[str, str] = {}  # union-find over copies and versions
    def root(x):
        while family.get(x, x) != x:
            x = family[x]
        return x
    users: dict[str, set[str]] = {}
    for (a, b), n in sorted(shared.items()):
        ta, tb = tabs[a], tabs[b]
        if ta["route"] == "master" and tb["route"] == "master":
            heads = _same_columns(ta["heads"], tb["heads"])
            ka, kb = set(prices[a]), set(prices[b])
            both = [k for k in ka & kb if prices[a][k] and prices[b][k]]
            same = sum(prices[a][k] == prices[b][k] for k in both)
            codes = len(ka & kb) / max(1, min(len(ka), len(kb)))
            shape = _variants(ta, tb) or _variants(tb, ta)
            if shape:  # one row per code and variant against variants in columns: compare cell by cell
                pa, pb = shape
                both = [k for k in pa if k in pb]
                same, codes, heads = sum(pa[k] == pb[k] for k in both), len(both) / max(1, min(len(pa), len(pb))), 1.0
                prices_ab = ({k: {pa[k]} for k in both}, {k: {pb[k]} for k in both})
            else:
                prices_ab = (prices[a], prices[b])
            if n < 2:
                out.append({"kind": "complement", "from": a, "to": b, "shared": n})
                continue
            # same prices for the shared codes: copied, even when one table holds only part of the other
            if heads >= SAME_COLUMNS and (same / len(both) >= COPY if both else codes >= COPY):
                new = _newer(ta, tb)
                rel = {"kind": "copy", "from": a, "to": b, "shared": n, "newer": new["id"] if new else None}
                if shape:
                    rel["shape"] = "rows_vs_columns"
                if len(ka & kb) < COPY * max(len(ka), len(kb)):
                    rel["part"] = True  # the same prices, but one table holds only some of the other's codes
            elif heads >= SAME_COLUMNS and _close(*prices_ab, both):
                new = _newer(ta, tb)
                rel = {"kind": "version", "from": a, "to": b, "shared": n, "compared": len(both), "changed": len(both) - same,
                       "newer": new["id"] if new else None}
            else:
                out.append({"kind": "complement", "from": a, "to": b, "shared": n})
                continue
            out.append(rel)
            family[root(a)] = root(b)
        elif {ta["route"], tb["route"]} in ({"master", "record"}, {"master", "form"}):
            rec, mas = (a, b) if tb["route"] == "master" else (b, a)
            users.setdefault(rec, set()).add(mas)
    for a, targets in reads.items():
        for b in targets:
            if a in tabs and b in tabs and tabs[a]["route"] in ("record", "form") and tabs[b]["route"] == "master":
                users.setdefault(a, set()).add(b)
    for rel in out:
        if rel["kind"] in ("copy", "version"):
            for x in (rel["from"], rel["to"]):
                tabs[x]["current"] = _current(x, out, tabs, as_of)
    for rec, masters in sorted(users.items()):
        groups: dict[str, list[str]] = {}
        for m in sorted(masters):
            groups.setdefault(root(m), []).append(m)
        for members in groups.values():
            pick, why = _pick(tabs[rec], [tabs[m] for m in members], out, tabs, as_of, reads.get(rec, set()))
            out.append({"kind": "uses", "from": rec, "to": pick, "others": [m for m in members if m != pick], "chosen_by": why})
    return out, tabs


def _current(t: str, rels: list[dict], tabs: dict, as_of: str) -> bool:
    """Whether a table is the current edition among the versions it is linked to."""
    for r in rels:
        if r["kind"] == "version" and t in (r["from"], r["to"]) and r["newer"] and r["newer"] != t:
            return False
    p = tabs[t]["period"]
    return not (p.get("valid_to") and p["valid_to"] < as_of)


def _pick(rec: dict, members: list[dict], rels: list[dict], tabs: dict, as_of: str, reads: set[str]) -> tuple[str, str]:
    """The member of a family of editions a record goes with, and why."""
    if len(members) == 1:
        return members[0]["id"], "only"
    read = [m for m in members if m["id"] in reads]
    if len(read) == 1:
        return read[0]["id"], "formula"
    day = rec["date"]
    if day:
        covering = [m for m in members if m["period"] and m["period"].get("valid_from", "") <= day <= m["period"].get("valid_to", "9999")]
        if covering:  # an edition ends when the next one starts
            return max(covering, key=lambda m: m["period"].get("valid_from", ""))["id"], f"valid on {day}"
    own = [m for m in members if m["file"] == rec["file"]]
    if len(own) == 1:
        return own[0]["id"], "same file"
    current = [m for m in members if _current(m["id"], rels, tabs, as_of)]
    if len(current) == 1:
        return current[0]["id"], "current"
    return sorted(members, key=lambda m: m["stamp"])[-1]["id"], "newest"


# Flags that can make a price wrong: a person looks at them. The others say something about the file.
CHECK = {"key_conflict", "total_mismatch", "total_skips", "lookup_missing", "lookup_stale", "formula_error", "expired", "not_started", "key_dangling", "formula_odd", "typed_over",
         "number_as_text", "percent_mixed"}


def triage(datas: list[dict], flags: list[dict], tabs: dict[str, dict], rels: list[dict], as_of: str) -> None:
    """Sets on every flag `show` (check: to look at; note: about the file; none: explained, with `why`) and
    `group` (flags of one row, one column or one code are one point to look at)."""
    def put(fl, show, group, why=None):
        fl.update(show=show, group=group, **({"why": why} if why else {}))
    for d in datas:
        f = d["source"]
        sheets = {s["name"]: s for s in d["sheets"]}
        for fl in d["flags"]:
            s = sheets.get(fl["sheet"], {"blocks": []})
            row = re.search(r"\d+", fl["cells"][0]).group() if fl.get("cells") else ""
            col = re.match(r"[A-Z]+", fl["cells"][0]).group() if fl.get("cells") else ""
            group = f"{f}!{fl['sheet']}!" + {"struck": f"r{row}", "typed_over": f"r{row}", "percent_mixed": col}.get(fl["kind"], fl["id"])
            b = next((x for x in s["blocks"] + s.get("other_blocks", []) if x["id"] == fl.get("block")), None)
            tables_here = [tabs[f"{f}!{x['id']}"] for x in s["blocks"] if f"{f}!{x['id']}" in tabs]
            if fl["level"] == "info":
                put(fl, "none", group, "info")
            elif fl["kind"] == "hidden" and "sheet" in fl["reason"] and all(t["route"] not in ("master", "record") for t in tables_here):
                put(fl, "none", group, "no price or record table on the sheet")
            elif fl["kind"] == "hidden" and "sheet" in fl["reason"] and tables_here and all(not _current(t["id"], rels, tabs, as_of) for t in tables_here):
                put(fl, "none", group, "an old edition, shown with the relations")
            elif fl["kind"] == "layout_ambiguous" and b is not None and b.get("header_from"):
                put(fl, "none", group, "header row of the table part above")
            elif fl["kind"] == "layout_ambiguous" and b is not None and b.get("route") in ("rule", "meta", "knowledge", "form", "ignore"):
                put(fl, "none", group, "a list of label and text needs no header row")
            elif fl["kind"] == "typed_over" and any(v["cell"] in fl["cells"] and v.get("comment") for x in s["blocks"]
                                                     for r in x["records"] for v in r["values"].values()):
                put(fl, "note", group, "explained by a comment in the cell")
            else:
                put(fl, "check" if fl["kind"] in CHECK else "note", group)
    for fl in flags:
        group = f"{fl['target'].split('!', 1)[0]}!{fl['key']}" if fl["kind"] == "key_dangling" else fl["target"]
        put(fl, "none" if fl["level"] == "info" else "check" if fl["kind"] in CHECK else "note", group, "info" if fl["level"] == "info" else None)


def link(files: list[Path], as_of: str, domain: str = "", fixes: Path | None = None) -> dict:
    """M1-M3 for one business's files. `fixes`: a corrections file (store.corrections) applied on top."""
    workbooks, datas = [], []
    for f in files:
        wb = parse_xlsx(f, total_labels(domain) if domain else ())
        data = build(wb, hashlib.md5(f.read_bytes()).hexdigest())
        classify(wb, data)
        workbooks.append(wb)
        datas.append(data)
    items = corrections.load(fixes)
    corrections.apply_data(datas, items)
    key_cols = _key_columns_all(datas)
    recs = _records(datas)
    rules, rule_links, flags = attach(datas, key_cols)
    links = same_key(key_cols) + rule_links + formula_refs(workbooks)
    rels, tabs = relations(datas, links, key_cols, recs, as_of)
    calcs, calc_flags = formulas.read(workbooks, datas)  # after relations: a table part takes the header row above it
    _lookups_on(rels, calcs)
    rels = corrections.apply_relations(rels, items, {d["md5"]: d["source"] for d in datas})
    for t in tabs.values():
        if t["period"]:
            t["block"]["period"] = t["period"]
        if t["old"]:
            t["block"]["marked_old"] = True
    flags += check_keys(links, key_cols, recs, rels) + check_dates(datas, as_of) + check_periods(tabs, as_of) + check_totals(datas) + calc_flags
    triage(datas, flags, tabs, rels, as_of)
    corrections.apply_points(datas, flags, items)
    return {"as_of": as_of, "files": [d["source"] for d in datas], "rules": rules, "links": links, "relations": rels,
            "calcs": calcs, "flags": flags, "data": {d["source"]: d for d in datas}}


def _lookups_on(rels: list[dict], calcs: list[dict]) -> None:
    """A derives relation says which columns its lookups read, and by which key."""
    for c in calcs:
        for p in c["expr"]:
            if not (isinstance(p, dict) and "lookup" in p) or not c["block"]:
                continue
            lk = p["lookup"]
            r = next((r for r in rels if r["kind"] == "derives" and r["from"] == f"{c['file']}!{c['block']}" and r["to"] == lk["to"]), None)
            if r is not None:
                r.setdefault("lookups", []).append({"letter": c["letter"], "header": c["header"], "cells": c["cells"], "value": lk["value"],
                                                    "value_letter": lk["value_letter"], "key": lk["key"], "key_letter": lk["key_letter"],
                                                    "by": formulas.text(lk["by"]), "match": lk["match"]})


def _key_columns_all(datas: list[dict]) -> list[dict]:
    return [kc for d in datas for kc in _key_columns(d)]


def render(m3: dict) -> str:
    out = [f"# M3 links, as of {m3['as_of']}", "files: " + ", ".join(m3["files"])]
    by = Counter(x["scopes"][0]["by"] if x["scopes"] else "-" for x in m3["rules"])
    out.append(f"\n## rules ({len(m3['rules'])}): first step " + ", ".join(f"{k} {n}" for k, n in by.most_common()))
    for r in m3["rules"]:
        main = [x for x in r["scopes"] if x["by"] != "mention"]
        ment = sorted({x["key"] for x in r["scopes"] if x["by"] == "mention"})
        where = "; ".join(f"{x['by']}→{x['kind']} {x['id'].split('!', 1)[-1]}" + ("?" if x["status"] == "uncertain" else "") for x in main)
        out.append(f"- [{r['file'][:12]}…!{r['sheet']}!{r['cell']}] {r['text'][:60].replace(chr(10), ' ')}"
                   f"\n    {where}" + (f" | mentions {', '.join(ment)}" if ment else ""))
    cols = [x for x in m3["links"] if x["kind"] == "same_key_columns"]
    out.append(f"\n## same key columns ({len(cols)})")
    out += [f"- {x['from']} ↔ {x['to']}  ({x['shared']} shared keys, {x['routes'][0]}/{x['routes'][1]})" for x in cols]
    rels = m3.get("relations", [])
    out.append(f"\n## relations ({len(rels)}): " + ", ".join(f"{k} {n}" for k, n in Counter(r["kind"] for r in rels).most_common()))
    for r in rels:
        extra = {"derives": lambda: f"{r['cells']} cells", "copy": lambda: f"{r['shared']} codes, newer {r['newer'] or '?'}",
                 "version": lambda: f"{r['shared']} codes, {r['changed']} changed, newer {r['newer'] or '?'}",
                 "complement": lambda: f"{r['shared']} codes", "uses": lambda: f"by {r['chosen_by']}" + (f", not {r['others']}" if r["others"] else "")}[r["kind"]]()
        out.append(f"- {r['kind']} {r['from']} → {r['to']}  ({extra})")
    calcs = m3.get("calcs", [])
    out.append(f"\n## calculations ({len(calcs)})")
    for c in calcs:
        where = f"{c['file']}!{c['block'] or c['sheet']}!{c['letter']}" + (f" r{c['row']}" if c.get("row") else "")
        what = f"«{c['header'] or c['letter']}»" if c["cells"] > 1 else f"«{c.get('label') or c['cell']}»"
        out.append(f"- {where} ({c['cells']}{'/' + str(c['of']) if c.get('of') else ''}) {what} = {formulas.text(c['expr'])}"
                   + "".join(f" | {k} {len(c[k])}/{c['checked']}" for k in ("missing", "stale") if c.get(k)))
    kinds = Counter(x["kind"] for x in m3["links"])
    out.append("\n## links: " + ", ".join(f"{k} {n}" for k, n in kinds.most_common()))
    out += [f"- doc_ref {x['from']} → {x['to']}" for x in m3["links"] if x["kind"] == "doc_ref"]
    out.append(f"\n## flags ({len(m3['flags'])}): " + ", ".join(f"{k} {n}" for k, n in Counter(f["kind"] for f in m3["flags"]).most_common()))
    out += [f"- {f['kind']} ({f['level']}) {f['target']}: {f['reason']}" for f in m3["flags"]]
    return "\n".join(out)


def main(args: list[str]) -> None:
    opt = {k: args[args.index(k) + 1] for k in ("--as-of", "--name", "--domain", "--corrections") if k in args}
    files = [Path(a) for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] not in opt)]
    as_of = opt.get("--as-of") or dt.date.today().isoformat()
    m3 = link(files, as_of, opt.get("--domain", ""), Path(opt["--corrections"]) if "--corrections" in opt else None)
    name = opt.get("--name", files[0].stem)
    out = Path("out/store")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.m3.json").write_text(json.dumps(m3, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    text = render(m3)
    (out / f"{name}.m3.txt").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
