"""M1: workbook IR → normalized JSON, with source, status and flags on every value (no LLM).

What a person sees in the file stays as `raw`; `norm` is the shared form code computes with:
Decimal as text (never float), a percent as its fraction (0.1 for 10%), dates in ISO. Each value
carries a status:

    certain    taken from a fact of the file, no flag on it
    inferred   read out of text (a number written as text) or carrying a warning flag
    uncertain  a flag says it may be out of date or wrong (hidden, struck, no saved result, text
               where the column holds numbers): not to be used for amounts until someone confirms

Nothing is dropped: every non-empty cell of the IR ends up as a value, a header cell, a caption
or a text. `check()` proves it. Which block is a master, which column a price, which note applies
to which table: later steps (M2, M3) add that; here only the parser's guess is kept.

    python -m store.load <file.xlsx> [--domain sales]  ->  out/store/<stem>.json + .txt
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import unicodedata
from collections import Counter
from decimal import Decimal
from pathlib import Path

from openpyxl.utils.cell import range_boundaries

from catalog import total_labels
from ingest.excel import Cell, Sheet, Workbook, _json_default, _shows_empty, parse_xlsx
from ingest.flags import flags as file_flags
from ingest.version import _dates

# Flags that make a value unusable for amounts until confirmed; the others only ask for a look.
BLOCKING = {"hidden", "struck", "uncached", "type_odd"}
CURRENCY = {"¥": "JPY", "￥": "JPY", "円": "JPY", "$": "USD"}
# A number followed by one of these means "from N on" ("1,200,000～"); script marks, not business words.
FROM_MARKS = ("～", "~", "〜")


def _decimal(v) -> str:
    """A number as Decimal text, rounded to the 15 significant digits Excel keeps."""
    d = Decimal(v) if isinstance(v, (int, Decimal)) else Decimal(format(v, ".15g"))
    return f"{d:f}"


def normalize(c: Cell) -> dict:
    """norm_type, norm (text or None), unit, qualifier, and how sure it is (before flags)."""
    v = c.value
    if c.uncached:
        return {"norm_type": "unknown", "norm": None, "sure": "uncertain"}
    if _shows_empty(c) or v is None:
        return {"norm_type": "empty", "norm": None, "sure": "certain"}
    if isinstance(v, bool):
        return {"norm_type": "bool", "norm": "true" if v else "false", "sure": "certain"}
    if isinstance(v, (int, float, Decimal)):
        kind = "percent" if "%" in (c.number_format or "") else "decimal"
        return {"norm_type": kind, "norm": _decimal(v), "sure": "certain"}
    if isinstance(v, dt.datetime):
        iso = v.date().isoformat() if v.time() == dt.time() else v.isoformat()
        return {"norm_type": "date", "norm": iso, "sure": "certain"}
    if isinstance(v, dt.date):
        return {"norm_type": "date", "norm": v.isoformat(), "sure": "certain"}
    text = str(v)
    date = _text_date(text)
    if date:
        return {"norm_type": "date", "norm": date, "sure": "inferred"}
    if c.number_hint is not None:
        out = {"norm_type": "decimal", "norm": c.number_hint, "sure": "inferred"}
        unit = next((u for sym, u in CURRENCY.items() if sym in text), None)
        if unit:
            out["unit"] = unit
        if text.strip().endswith(FROM_MARKS):
            out["qualifier"] = "from"
        return out
    return {"norm_type": "text", "norm": text, "sure": "certain"}


def _text_date(text: str) -> str | None:
    """A cell whose whole text is one full date (2026年10月1日, 2026/10/1, 令和8年10月1日), maybe followed by
    an act word the version reader knows (現在, 改定 ...). Partial dates and dates inside a sentence stay text."""
    t = unicodedata.normalize("NFKC", text).strip()
    found = _dates(t, "cell")
    if len(found) != 1 or len(found[0]["date"]) != 10:
        return None
    rest = t.replace(unicodedata.normalize("NFKC", found[0]["quote"]), "", 1).strip(" ()（）")
    return found[0]["date"] if not rest else None


def _raw(c: Cell):
    return None if c.value is None else c.value if isinstance(c.value, str) else _json_default(c.value) if not isinstance(
        c.value, (int, float, bool)) else str(c.value)


def _status(sure: str, flag_kinds: set[str]) -> str:
    if sure == "uncertain" or flag_kinds & BLOCKING:
        return "uncertain"
    if sure == "inferred" or flag_kinds:
        return "inferred"
    return "certain"


def _cells_of(s: Sheet, refs: list[str]) -> list[str]:
    """Flag targets as cell addresses; a range stands for the non-empty cells inside it."""
    out = []
    for ref in refs:
        if ":" not in ref:
            out.append(ref)
            continue
        c1, r1, c2, r2 = range_boundaries(ref)
        out += [a for a, c in s.cells.items() if r1 <= c.row <= r2 and c1 <= c.col <= c2]
    return out


def flag_index(wb: Workbook) -> tuple[list[dict], dict[tuple[str, str], list[dict]], dict[str, list[str]]]:
    """The file's flags, and which cell (sheet, address) or block each one is about."""
    flag_list = []
    by_cell: dict[tuple[str, str], list[dict]] = {}
    by_block: dict[str, list[str]] = {}
    sheets = {s.name: s for s in wb.sheets}
    for i, f in enumerate(file_flags(wb), 1):
        fid = f"F{i}"
        flag_list.append({"id": fid, "kind": f.kind, "level": "block" if f.kind in BLOCKING else "warn",
                          "sheet": f.sheet, "cells": f.cells, "reason": f.reason, "block": f.block, "detail": f.detail})
        if f.kind == "layout_ambiguous" and f.block:
            by_block.setdefault(f.block, []).append(fid)
            continue
        for a in _cells_of(sheets[f.sheet], f.cells):
            by_cell.setdefault((f.sheet, a), []).append(flag_list[-1])
    return flag_list, by_cell, by_block


def make_value(s: Sheet, addr: str, attached: list[dict], at: str | None = None) -> dict:
    """One value: where it is, what the file shows, its normalized form, status and flags."""
    c = s.cells[addr]
    n = normalize(c)
    out = {"cell": addr, "raw": _raw(c)}
    if at and at != addr:
        out["at"], out["via_merge"] = at, True
    if c.formula:
        out["formula"] = c.formula
    out.update({k: v for k, v in n.items() if k != "sure"})
    out["status"] = _status(n["sure"], {f["kind"] for f in attached})
    if attached:
        out["flags"] = [f["id"] for f in attached]
    if c.comment:
        out["comment"] = c.comment
    return out


def build(wb: Workbook, md5: str) -> dict:
    flag_list, by_cell, by_block = flag_index(wb)

    def value(s: Sheet, addr: str, at: str | None = None) -> dict:
        return make_value(s, addr, by_cell.get((s.name, addr), []), at)

    out_sheets = []
    for s in wb.sheets:
        blocks, texts = [], []
        for b in s.blocks:
            c1, r1, c2, r2 = range_boundaries(b.range)
            inside = sorted((c for c in s.cells.values() if r1 <= c.row <= r2 and c1 <= c.col <= c2),
                            key=lambda c: (c.row, c.col))
            if b.kind != "table":
                texts += [{"cell": c.addr, "text": _raw(c), "block": b.id, "block_kind": b.kind,
                           **({"flags": [f["id"] for f in by_cell[(s.name, c.addr)]]} if (s.name, c.addr) in by_cell else {})}
                          for c in inside if c.value is not None and not _shows_empty(c) or c.comment]
                continue
            header_cells = {}
            for c in inside:
                if c.row in b.header_rows:
                    header_cells.setdefault(c.addr.rstrip("0123456789"), []).append(c.addr)
            records = []
            for r in b.rows:
                if r.kind == "blank":
                    continue
                vals = {letter: value(s, addr) for letter, addr in r.cells.items()}
                for letter, anchor in r.merged_from.items():
                    if letter not in vals:
                        vals[letter] = value(s, anchor, at=f"{letter}{r.row}")
                row_cells = [s.cells[a] for a in r.cells.values()]
                records.append({"row": r.row, "kind": r.kind,
                                "hidden": any(c.row_hidden for c in row_cells),
                                "struck": bool(row_cells) and all(c.strike for c in row_cells),
                                "values": dict(sorted(vals.items(), key=lambda kv: (len(kv[0]), kv[0])))})
            columns = []
            for letter in sorted({*b.columns, *header_cells, *(k for r in records for k in r["values"])},
                                 key=lambda k: (len(k), k)):
                types = Counter(r["values"][letter]["norm_type"] for r in records
                                if r["kind"] == "data" and letter in r["values"]
                                and r["values"][letter]["norm_type"] not in ("empty", "unknown"))
                columns.append({"letter": letter, "header": b.columns.get(letter), "header_cells": header_cells.get(letter, []),
                                "value_type": types.most_common(1)[0][0] if types else None,
                                "value_types": dict(types)})
            blocks.append({"id": b.id, "range": b.range, "kind": b.kind, "header_rows": b.header_rows,
                           "captions": [{"cell": a, "text": _raw(s.cells[a])} for a in b.captions],
                           "columns": columns, "records": records,
                           **({"flags": by_block[b.id]} if b.id in by_block else {})})
        notes = [{"cell": n.addr, "text": n.text, "mark": n.mark, "referenced_by": n.referenced_by} for n in s.notes]
        out_sheets.append({"name": s.name, "state": s.state, "used_range": s.used_range,
                           "blocks": blocks, "texts": texts, "notes": notes})
    return {"source": wb.source, "md5": md5, "defined_names": wb.defined_names, "sheets": out_sheets, "flags": flag_list}


def check(wb: Workbook, data: dict) -> list[str]:
    """What M1 promises: no cell lost, raw as in the file, no float, every value addressed, all flags kept."""
    out = []
    by_sheet = {s["name"]: s for s in data["sheets"]}
    lost, bad_raw, floats, unaddressed = [], [], [], 0
    for s in wb.sheets:
        d = by_sheet[s.name]
        seen: set[str] = set()
        for b in d["blocks"]:
            seen.update(x["cell"] for x in b["captions"])
            for col in b["columns"]:
                seen.update(col["header_cells"])
            for r in b["records"]:
                for v in r["values"].values():
                    if not v.get("cell"):
                        unaddressed += 1
                    seen.add(v["cell"])
                    if v["raw"] != _raw(s.cells[v["cell"]]):
                        bad_raw.append(f"{s.name}!{v['cell']}")
                    if isinstance(v.get("norm"), float):
                        floats.append(f"{s.name}!{v['cell']}")
        seen.update(t["cell"] for t in d["texts"])
        lost += [f"{s.name}!{a}" for a, c in s.cells.items()
                 if a not in seen and ((c.value is not None and not _shows_empty(c)) or c.comment or c.uncached)]
    n_flags = len(file_flags(wb))
    out.append(("OK" if not lost else "ERROR") + f" cells lost: {len(lost)}" + (f" {lost[:10]}" if lost else ""))
    out.append(("OK" if not bad_raw else "ERROR") + f" raw differs from the file: {len(bad_raw)}" + (f" {bad_raw[:10]}" if bad_raw else ""))
    out.append(("OK" if not floats else "ERROR") + f" float in norm: {len(floats)}")
    out.append(("OK" if not unaddressed else "ERROR") + f" values without a cell: {unaddressed}")
    out.append(("OK" if n_flags == len(data["flags"]) else "ERROR") + f" flags kept: {len(data['flags'])} of {n_flags}")
    return out


def _short(v: dict) -> str:
    raw = "" if v["raw"] is None else str(v["raw"]).replace("\n", " ")
    raw = raw if len(raw) <= 30 else raw[:30] + "…"
    s = raw
    if v.get("formula"):
        s += "ƒ"
    if v["norm_type"] == "percent":
        s += f"(={Decimal(v['norm']) * 100:f}%)".replace(".00%", "%").replace(".0%", "%")
    elif v.get("norm") is not None and v["norm"] != v["raw"]:
        s += f"→{v['norm']}" + (f" {v['unit']}" if v.get("unit") else "") + ("+" if v.get("qualifier") == "from" else "")
    mark = {"inferred": "~", "uncertain": "?"}.get(v["status"], "")
    if v.get("via_merge"):
        s += f"↑{v['cell']}"
    return s + (f" [{mark}{','.join(v.get('flags', []))}]" if mark else "")


def render(data: dict) -> str:
    """A view to read the result by eye. ~ inferred, ? uncertain, [F..] the flags on the value."""
    out = [f"# {data['source']}  (md5 {data['md5'][:8]})", "legend: raw→norm, ƒ formula, (=5%) a percent cell, ~ inferred, ? uncertain, [F..] flags"]
    for s in data["sheets"]:
        out.append(f"\n## {s['name']} ({s['state']}) {s['used_range']}")
        for b in s.get("other_blocks", []):
            out.append(f"  [{b['id']} {b['range']} {b['kind']}] route: {b['route']} ({b.get('route_origin')}) {b.get('what_it_is', '')}")
        for b in s["blocks"]:
            out.append(f"\n### {b['id']} {b['range']} header rows {b['header_rows']}" + (f" flags {b['flags']}" if b.get("flags") else ""))
            if b.get("route"):
                out.append(f"  route: {b['route']} ({b.get('route_origin')}) {b.get('what_it_is', '')}")
            out += [f"  {p}" for p in b.get("problems", [])]
            out += [f"  caption {x['cell']}: {x['text']}" for x in b["captions"]]
            out.append("  columns: " + " | ".join(
                f"{c['letter']}={c['header'] or '-'} ({c['value_type'] or '-'}"
                + (f", {c['role']}{'?' if c.get('role_status') == 'uncertain' else ''}" if c.get("role") else "")
                + (f"+{'+'.join(c['key_with'])}" if c.get("key_with") else "") + ")"
                for c in b["columns"]))
            for r in b["records"]:
                tag = r["kind"] + (f"(parser: {r['parser_kind']})" if r.get("parser_kind", r["kind"]) != r["kind"] else "") \
                    + (" hidden" if r["hidden"] else "") + (" struck" if r["struck"] else "")
                out.append(f"  r{r['row']} {tag}: " + " | ".join(f"{k}={_short(v)}" for k, v in r["values"].items()))
        if s["texts"]:
            out.append("\n  texts outside tables:")
            out += [f"  - {t['cell']} ({t['block_kind']}): {str(t['text'])[:80]}" + (f" {t['flags']}" if t.get("flags") else "")
                    for t in s["texts"]]
        if s["notes"]:
            out.append("\n  notes:")
            out += [f"  - {n['cell']} ({n['mark'] or '-'}) {n['text'][:80]}" + (f" ← {n['referenced_by']}" if n["referenced_by"] else "")
                    for n in s["notes"]]
    out.append("\n## flags")
    out += [f"- {f['id']} {f['kind']} ({f['level']}) {f['sheet']}!{','.join(f['cells'])}: {f['reason']}" for f in data["flags"]]
    return "\n".join(out)


def summary(data: dict) -> list[str]:
    values = [v for s in data["sheets"] for b in s["blocks"] for r in b["records"] for v in r["values"].values()]
    status = Counter(v["status"] for v in values)
    types = Counter(v["norm_type"] for v in values)
    return [f"blocks: {sum(len(s['blocks']) for s in data['sheets'])} tables, "
            f"{sum(len(b['records']) for s in data['sheets'] for b in s['blocks'])} rows, {len(values)} values, "
            f"{sum(len(s['texts']) for s in data['sheets'])} texts outside tables, {sum(len(s['notes']) for s in data['sheets'])} notes",
            "status: " + ", ".join(f"{k} {n}" for k, n in status.most_common()),
            "norm_type: " + ", ".join(f"{k} {n}" for k, n in types.most_common()),
            "flags: " + ", ".join(f"{k} {n}" for k, n in Counter(f["kind"] for f in data["flags"]).most_common())]


def main(src: Path, domain: str = "") -> None:
    wb = parse_xlsx(src, total_labels(domain) if domain else ())
    data = build(wb, hashlib.md5(src.read_bytes()).hexdigest())
    out = Path("out/store")
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{src.stem}.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (out / f"{src.stem}.txt").write_text(render(data), encoding="utf-8")
    print("\n".join(summary(data) + check(wb, data)))
    print(f"-> {out / (src.stem + '.json')}, {out / (src.stem + '.txt')}")


if __name__ == "__main__":
    args = sys.argv[1:]
    domain = args[args.index("--domain") + 1] if "--domain" in args else ""
    files = [a for i, a in enumerate(args) if a != "--domain" and (i == 0 or args[i - 1] != "--domain")]
    main(Path(files[0]), domain)
