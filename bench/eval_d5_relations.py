"""D5: score what each tool says a formula reads against the expected graph (reports/d5_relations_rubric.md).

Reads out/d5_probe/<tool>/<file>.json (bench.run_d5_tools, or ingest.relations for the proposed method) and
out/d5_expected/d4_formula/<file>.json (bench.d5_expected). Writes out/d5_eval/<tool>.json and prints, per tool:

    A1  cell -> cell, static references: found / missing / extra
    A2  cells INDIRECT / OFFSET really read: found / missing
    B1  table -> table (the tool's cell edges lifted onto the answer's tables and regions): found / missing / extra
    B2  table -> table end to end, for tools that return blocks (`blocks`, `table_edges`): each block stands for the
        answer's table / region holding more than half of its cells with a value; an edge of a block that matches
        nothing is extra
    C   sheet -> sheet: found / missing / extra
    D   tree (parent <- child edges, roles): only for tools that return a tree (`tree_edges`, `roles`)

A reference counts by the cells it covers: a tool that writes A1:A2 for A1 and A2 finds both. Every missing or
extra reference gets a cause, from the written reference (name, 3-D, other workbook, INDIRECT / OFFSET) or from
the cell (the formula cell itself, a cell that is not a formula cell in the answer).

Usage: .venv/bin/python -m bench.eval_d5_relations [tool ...] [--check]
       --check compares the counts with bench/baselines/d5_relations.json and fails on any change
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from bench.d5_expected import (Book, DATA, OUT as EXP, _static_refs, cells_of, lift, parse_key, rect, split_ref, unit_of,
                                units_of)

ROOT = Path(__file__).resolve().parent.parent
PROBE = ROOT / "out" / "d5_probe"
OUT = ROOT / "out" / "d5_eval"
BASE = ROOT / "bench" / "baselines" / "d5_relations.json"
SETS = ["day5"]
TOOLS = ["d4_ranges", "tokenizer", "xlcalculator", "formulas", "lo_uno", "ks_deps", "proposed", "proposed_resolve"]


def normalise(ref: str, here: str, book: Book) -> list[str]:
    """A tool's reference as keys of the expected graph."""
    ref = ref.strip()
    if ref.startswith("#"):
        return [ref]
    s, a = split_ref(ref, here)
    m = re.match(r"^\[([^\]]+)\](.*)$", s)
    if m and not m.group(1).isdigit():  # '[file.xlsx]Sheet'!A1: another workbook named by its file
        r = rect(a)
        return [f"[{Path(m.group(1)).name}]{m.group(2)}!{a.replace('$', '')}"] if r else [f"#unknown:{ref}"]
    if rect(a) is None and not s.startswith("["):
        return [f"#name:{a}"]
    return book.ranges_of(f"'{s}'!{a}" if not s.startswith("[") else f"{s}!{a}", here) or [f"#unknown:{ref}"]


def ext_norm(k: str) -> str:
    """[file]Sheet!A1:B2 with the range written as the expected graph writes it."""
    m = re.match(r"^\[([^\]]+)\](.*)!(.*)$", k)
    if not m:
        return k
    r = rect(m.group(3))
    from bench.d5_expected import key
    return f"[{m.group(1)}]{key(m.group(2), r)}" if r else k


def split_keys(keys, book):
    cells, other = set(), set()
    for k in keys:
        if k.startswith(("#", "[")):
            other.add(ext_norm(k))
        else:
            cells.update(cells_of(k, book))
    return cells, other


def cause(written: str, formula: str, resolved: bool) -> str:
    s, a = split_ref(written, "")
    if written.startswith("[") or s.startswith("["):
        return "liên kết ngoài"
    if rect(a) is None:
        return "tên định nghĩa"
    if ":" in s:
        return "tham chiếu 3-D"
    if resolved or re.search(r"\b(INDIRECT|OFFSET)\(", formula):
        return "INDIRECT / OFFSET"
    if re.search(r"_xlfn\.(LET|LAMBDA)|\bLET\(|\bLAMBDA\(", formula):
        return "LET / LAMBDA"
    return "khác"


def block_units(book: Book, blocks: list[dict], units: list[dict]) -> dict[str, str | None]:
    """Each block of the tool -> the answer's table / region holding more than half of the block's cells with a value
    (rubric B2), or None."""
    out = {}
    for b in blocks:
        s, r = b["sheet"], rect(b["range"])
        if r is None:
            continue
        votes = Counter(unit_of(units, (cs, row, col)) for (cs, row, col), c in book.cells.items()
                        if cs == s and r[0] <= row <= r[2] and r[1] <= col <= r[3] and c.get("type") != "empty")
        n = sum(votes.values())
        top = votes.most_common(1)
        out[f"{s}!{b['range']}"] = top[0][0] if top and top[0][1] * 2 > n else None
    return out


def score_file(st: str, stem: str, got: dict) -> dict:
    book = Book(DATA / st / f"{stem}.json")
    e = json.loads((EXP / st / f"{stem}.json").read_text(encoding="utf-8"))
    written = e["written"]
    res = {"a1": Counter(), "a2": Counter(), "found": {}, "missing": [], "extra": [], "miss_cause": Counter(),
           "extra_cause": Counter()}
    refs = {} if "ERROR" in got else {t.replace("'", ""): v for t, v in got["refs"].items()
                                      if parse_key(t.replace("'", ""))[1] if "!" in t}  # names some tools list as nodes are not cells
    tool_keys = {t: [k for r in v for k in normalise(r, t.rsplit("!", 1)[0], book)] for t, v in refs.items()}
    for t, items in e["cell_edges"].items():
        here = t.rsplit("!", 1)[0]
        resolved = e["resolved"].get(t, [])
        allowed_cells, allowed_other = split_keys([k for it in items for alt in it for k in alt] + resolved, book)
        tc, to = split_keys(tool_keys.get(t, []), book)
        for i, it in enumerate(items):
            ok = any(split_keys(alt, book)[0] <= tc and split_keys(alt, book)[1] <= to for alt in it)
            res["a1"]["found" if ok else "missing"] += 1
            res["found"].setdefault(t, []).append(ok)
            if not ok:
                w = written[t][i] if i < len(written[t]) else "?"
                c = cause(w, e["formulas"][t], False) if t in refs else "công cụ không trả ô này"
                res["miss_cause"][c] += 1
                res["missing"].append({"cell": t, "ref": w, "cause": c})
        for k in resolved:
            ok = split_keys([k], book)[0] <= tc
            res["a2"]["found" if ok else "missing"] += 1
            res.setdefault("found_resolved", {}).setdefault(t, []).append(ok)
        tcell = parse_key(t)
        for k in tool_keys.get(t, []):
            kc, ko = split_keys([k], book)
            if kc <= allowed_cells and ko <= allowed_other:
                continue
            c = "chính ô công thức" if (here, tcell[1][0], tcell[1][1]) in kc and len(kc - allowed_cells) == 1 \
                else "không đọc được" if k.startswith("#unknown") else cause(k, e["formulas"][t], False) \
                if k.startswith(("#name", "[")) else "vùng rộng hơn / ô khác"
            res["a1"]["extra"] += 1
            res["extra_cause"][c] += 1
            res["extra"].append({"cell": t, "ref": k, "cause": c})
    for t, ks in tool_keys.items():
        if t not in e["cell_edges"]:
            for k in ks:
                res["a1"]["extra"] += 1
                res["extra_cause"]["ô không phải công thức trong đáp án"] += 1
                res["extra"].append({"cell": t, "ref": k, "cause": "ô không phải công thức trong đáp án"})
    # table and sheet edges from the tool's cell edges; a name is followed to what it refers to in the file
    flat = {}
    for t, ks in tool_keys.items():
        here = t.rsplit("!", 1)[0]
        out = []
        for k in ks:
            if k.startswith("#name:"):
                n = book.name(here, k[6:])
                out += [x for d in _static_refs((n or {}).get("refers_to", "")) for x in book.ranges_of(d, here)]
            elif k.startswith("["):
                out.append(ext_norm(k))
            elif not k.startswith("#"):
                out.append(k)
        flat[t] = out
    tab, sh = lift(flat, book, units_of(book))
    for name, want, have in (("b1", e["table_edges"], tab), ("c", e["sheet_edges"], sh)):
        want = {tuple(x) for x in want}
        have = {tuple(x) for x in have}
        res[name] = Counter(found=len(want & have), missing=len(want - have), extra=len(have - want))
        res[name + "_missing"] = sorted(want - have)
        res[name + "_extra"] = sorted(have - want)
    if "blocks" in got and "table_edges" in got:  # B2: the tool's own blocks, matched to the answer's units
        units = units_of(book)
        match = block_units(book, got["blocks"], units)
        want = {tuple(x) for x in e["table_edges"]}
        have, unmatched = set(), []
        for a, b in got["table_edges"]:
            ma = a if a.startswith("[") or a.endswith("!*") else match.get(a)
            mb = b if b.endswith("!*") else match.get(b)
            if ma is None or mb is None:
                unmatched.append((a, b))
            elif ma != mb:
                have.add((ma, mb))
        res["b2"] = Counter(found=len(want & have), missing=len(want - have), extra=len(have - want) + len(unmatched))
        res["b2_missing"], res["b2_extra"] = sorted(want - have), sorted(have - want) + unmatched
        res["blocks"] = [{**b, "unit": match.get(f"{b['sheet']}!{b['range']}")} for b in got["blocks"]]
    if "tree_edges" in got:
        want = {tuple(x) for x in e["tree_edges"]}
        have = {tuple(x) for x in got["tree_edges"]}
        res["d1"] = Counter(found=len(want & have), missing=len(want - have), extra=len(have - want))
        res["d1_missing"], res["d1_extra"] = sorted(want - have), sorted(have - want)
        roles = got.get("roles", {})
        res["d2"] = Counter(found=sum(1 for k, r in e["roles"].items() if roles.get(k) == r),
                            missing=sum(1 for k, r in e["roles"].items() if roles.get(k) != r))
    res["keys"] = tool_keys
    res["error"] = got.get("ERROR")
    res["seconds"] = got.get("_seconds")
    return res


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    tools = args or [t for t in TOOLS if (PROBE / t).exists()]
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {}
    for tool in tools:
        per, tot = {}, defaultdict(Counter)
        by_set = {st: defaultdict(Counter) for st in SETS}
        causes = {"miss": Counter(), "extra": Counter()}
        secs, errors = [], []
        for st, p in ((st, p) for st in SETS for p in sorted((EXP / st).glob("*.json"))):
            f = PROBE / tool / f"{p.stem}.json"
            got = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"ERROR": "no output"}
            r = score_file(st, p.stem, got)
            r["set"] = st
            per[p.stem] = r
            for k in ("a1", "a2", "b1", "b2", "c", "d1", "d2"):
                if k in r:
                    tot[k].update(r[k])
                    by_set[st][k].update(r[k])
            causes["miss"].update(r["miss_cause"])
            causes["extra"].update(r["extra_cause"])
            if r["error"]:
                errors.append(f"{p.stem}: {r['error'][:100]}")
            elif r["seconds"] is not None:
                secs.append(r["seconds"])
        summary[tool] = {k: dict(v) for k, v in tot.items()} | {
            "sets": {st: {k: dict(v) for k, v in t.items()} for st, t in by_set.items()},
            "miss_causes": dict(causes["miss"]), "extra_causes": dict(causes["extra"]), "errors": errors,
            "mean_seconds": round(sum(secs) / len(secs), 3) if secs else None}
        (OUT / f"{tool}.json").write_text(json.dumps({"summary": summary[tool], "files": per}, ensure_ascii=False,
                                                     indent=1, default=list), encoding="utf-8")
        s = summary[tool]
        line = lambda k: (f"{s[k].get('found', 0)} đúng / {s[k].get('missing', 0)} thiếu / {s[k].get('extra', 0)} thừa"
                          if k in s else "-")
        print(f"== {tool}  ({len(errors)} file lỗi, {s['mean_seconds']} s/file)")
        print(f"   A1 ô→ô       {line('a1')}")
        print(f"   A2 INDIRECT  {s['a2'].get('found', 0)} đúng / {s['a2'].get('missing', 0)} thiếu")
        print(f"   B1 bảng→bảng {line('b1')}")
        if "b2" in s:
            print(f"   B2 khối ks   {line('b2')}")
        for st, t in s["sets"].items():
            print(f"     {st:11s} " + "  ".join(f"{k.upper()} {v.get('found', 0)}/{v.get('found', 0) + v.get('missing', 0)}"
                                                 f"+{v.get('extra', 0)}" for k, v in t.items()))
        print(f"   C  sheet     {line('c')}")
        if "d1" in s:
            print(f"   D1 cây       {line('d1')}")
            print(f"   D2 vai trò   {s['d2'].get('found', 0)} đúng / {s['d2'].get('missing', 0)} sai")
        print(f"   thiếu do: {dict(causes['miss'])}")
        print(f"   thừa do:  {dict(causes['extra'])}")
        for x in errors:
            print(f"   lỗi: {x}")
    if "--check" in sys.argv:
        base = json.loads(BASE.read_text(encoding="utf-8"))
        keys = ("a1", "a2", "b1", "b2", "c", "d1", "d2")
        bad = [t for t in summary if t in base and {k: base[t].get(k) for k in keys} != {k: summary[t].get(k) for k in keys}]
        print("REGRESSION CHECK:", "same as baseline" if not bad else f"changed: {bad}")
        sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
