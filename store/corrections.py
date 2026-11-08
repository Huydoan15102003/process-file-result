"""What a person corrected on the screen, applied when the store is built again.

The corrections file is one JSON list for every company; an item names a file by the md5 of its content,
so a correction comes back whenever the same file is read again, under any name. Kinds:

    route     {file, block, value}               what the table is (master, record, rule, form, ...)
    role      {file, block, letter, value}       what a column holds (key, price, ...)
    value     {file, sheet, cell, value}         what a cell says ("from 90" read as 90)
    period    {file, block, valid_from, valid_to} when a table is valid
    relation  {a: {file, block}, b: {file, block}, value: none | flip}   a relation that is wrong
    point     {group, files, value: ok}          a point to check the person looked at and found fine

A correction changes what code reads, never the files. Reading with no corrections file (the measured
runs) gives what the system finds alone.
"""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation
from pathlib import Path


def load(path: Path | None) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path and path.exists() else []


def _blocks(d: dict) -> dict[str, dict]:
    return {b["id"]: b for s in d["sheets"] for b in s["blocks"] + s.get("other_blocks", [])}


def apply_data(datas: list[dict], items: list[dict]) -> None:
    """route, role, value and period corrections, on the files read by M1/M2 (before M3 links them)."""
    by_md5 = {d["md5"]: d for d in datas}
    for it in items:
        d = by_md5.get(it.get("file"))
        if d is None:
            continue
        b = _blocks(d).get(it.get("block"))
        if it["kind"] == "route" and b is not None:
            b.update(route=it["value"], route_status="confirmed", route_origin="user")
        elif it["kind"] == "role" and b is not None:
            for c in b.get("columns", []):
                if c["letter"] == it["letter"]:
                    c.update(role=it["value"], role_status="confirmed")
        elif it["kind"] == "period" and b is not None:
            b["period_user"] = {k: it[k] for k in ("valid_from", "valid_to") if it.get(k)} | {"quote": "", "source": "user"}
        elif it["kind"] == "value":
            for s in d["sheets"]:
                if s["name"] != it["sheet"]:
                    continue
                for b in s["blocks"]:
                    for r in b["records"]:
                        for v in r["values"].values():
                            if v["cell"] == it["cell"]:
                                _set_value(v, it["value"])


def _set_value(v: dict, text: str) -> None:
    before = {"norm": v.get("norm"), "norm_type": v.get("norm_type")}
    try:
        n = Decimal(str(text).replace(",", "").strip())
        v.update(norm=str(n), norm_type="decimal")
    except InvalidOperation:
        v.update(norm=str(text), norm_type="text")
    v.update(status="confirmed", corrected=before)


def apply_relations(rels: list[dict], items: list[dict], names: dict[str, str]) -> list[dict]:
    """Relations a person said are wrong (none) or the wrong way round (flip). `names`: md5 -> file name."""
    out = list(rels)
    for it in items:
        if it["kind"] != "relation":
            continue
        a, b = (f"{names.get(x['file'], '?')}!{x['block']}" for x in (it["a"], it["b"]))
        for r in [r for r in out if {r["from"], r["to"]} == {a, b}]:
            if it["value"] == "none":
                out.remove(r)
            elif it["value"] == "flip" and r.get("newer"):
                r["newer"] = r["to"] if r["newer"] == r["from"] else r["from"]
                r["corrected"] = True
    return out


def apply_points(datas: list[dict], flags: list[dict], items: list[dict]) -> None:
    """Points to check a person looked at and found fine: shown as such, not counted."""
    ok = {it["group"] for it in items if it["kind"] == "point" and it["value"] == "ok"}
    for fl in flags + [f for d in datas for f in d["flags"]]:
        if fl.get("group") in ok and fl.get("show") != "none":
            fl.update(show="none", why="looked at by a person: fine", dismissed=True)
