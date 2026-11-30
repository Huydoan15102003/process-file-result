"""Expected relationship graph of every dev Excel file (D5), derived from its answer key <file>.json.

The answer key was written together with the file (bench/make_excel_fake*.py): every formula cell has `formula`
and `refs` (what the formula refers to, as the generator wrote it), INDIRECT / OFFSET cells also `resolved_refs`;
`named_ranges` / `names`, `tables`, `regions`, `external_links` and `relations` complete it. Nothing here is
edited by hand; the rules are those of reports/d5_relations_rubric.md:

    cell edges     target cell -> each reference of its formula; a reference is a list of alternatives that count
                   as found (a defined name: the name itself or the cells it refers to; a 3-D reference: one
                   reference per sheet); `resolved` = the cells INDIRECT / OFFSET actually read
    units          each table and region of the key; cells outside all of them belong to the sheet's rest
    table edges    source unit -> target unit when a cell edge joins two different units
    sheet edges    source sheet -> target sheet when a cell edge joins two different sheets (another workbook
                   is one node)
    tree           parent <- child when the parent formula is a plain sum (SUM, SUBTOTAL 9/109, AGGREGATE 9, or
                   references joined by +) and the child is a number cell in a summed range; a cell that only
                   copies another cell (=X) is not a level: as a child it stands for X. Roles: total (a sum that
                   no sum takes), subtotal (a sum another sum takes), line (a child that is not a sum)

`--audit` compares the key's `refs` with openpyxl's formula Tokenizer and lists every difference.

Usage: .venv/bin/python -m bench.d5_expected [--audit]   -> out/d5_expected/<set>/<file>.json, summary.json
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from openpyxl.formula.tokenizer import Tokenizer
from openpyxl.utils import column_index_from_string, get_column_letter

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "excel_fake"
SETS = ["day5"]  # the simple D5 set (user, 2026-11-27: the first sets were too heavy to present); earlier: d4_formula, d5_tables
OUT = ROOT / "out" / "d5_expected"
BIG = 1_048_576

CELL = re.compile(r"\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?$")
COLS = re.compile(r"\$?([A-Z]{1,3}):\$?([A-Z]{1,3})$")
ROWS = re.compile(r"\$?(\d+):\$?(\d+)$")


def norm_sheet(s: str) -> str:
    s = s.strip()
    if s.startswith("'") and s.endswith("'"):
        s = s[1:-1].replace("''", "'")
    return unicodedata.normalize("NFKC", s)


def split_ref(ref: str, here: str) -> tuple[str, str]:
    """'Sheet'!A1 -> (Sheet, A1); a reference without sheet belongs to `here`."""
    if "!" in ref:
        s, _, a = ref.rpartition("!")
        return norm_sheet(s), a
    return here, ref


def rect(addr: str) -> tuple[int, int, int, int] | None:
    """A1 / A1:B5 / A:A / 3:3 -> (r1, c1, r2, c2)."""
    a = addr.replace("$", "")
    m = CELL.match(a)
    if m:
        r1, c1 = int(m.group(2)), column_index_from_string(m.group(1))
        r2 = int(m.group(4)) if m.group(4) else r1
        c2 = column_index_from_string(m.group(3)) if m.group(3) else c1
        return min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)
    m = COLS.match(a)
    if m:
        c1, c2 = column_index_from_string(m.group(1)), column_index_from_string(m.group(2))
        return 1, min(c1, c2), BIG, max(c1, c2)
    m = ROWS.match(a)
    if m:
        return int(m.group(1)), 1, int(m.group(2)), 16384
    return None


def key(sheet: str, r: tuple[int, int, int, int]) -> str:
    """Printable reference: Sheet!A1 or Sheet!A1:B5."""
    a = f"{get_column_letter(r[1])}{r[0]}"
    if r[2:] != r[:2]:
        a += f":{get_column_letter(r[3])}{r[2]}"
    return f"{sheet}!{a}"


def parse_key(k: str) -> tuple[str, tuple[int, int, int, int]]:
    s, a = k.rsplit("!", 1)
    return s, rect(a)


class Book:
    """The parts of one answer key the graph needs."""

    def __init__(self, path: Path):
        self.path = path
        self.d = d = json.loads(path.read_text(encoding="utf-8"))
        self.sheets = [norm_sheet(s["name"]) for s in d["sheets"]]
        self.cells: dict[tuple[str, int, int], dict] = {}
        for s in d["sheets"]:
            for c in s.get("cells", []):
                r = rect(c["addr"])
                self.cells[(norm_sheet(s["name"]), r[0], r[1])] = c
        self.extent = defaultdict(lambda: (0, 0))
        for (s, r, c) in self.cells:
            mr, mc = self.extent[s]
            self.extent[s] = (max(mr, r), max(mc, c))
        self.ext = {str(e["index"]): Path(e["target"]).name for e in d.get("external_links", [])}
        # names: (scope, name) -> refers_to; scope None = workbook
        self.names: dict[tuple[str | None, str], dict] = {}
        for n in d.get("names") or []:
            scope = None if n.get("scope", "workbook") == "workbook" else norm_sheet(n["scope"])
            self.names[(scope, n["name"])] = n
        for n in d.get("named_ranges") or []:
            self.names.setdefault((None, n["name"]), {"name": n["name"], "refers_to": n["refers_to"],
                                                      "depends_on": []})

    def name(self, sheet: str, n: str) -> dict | None:
        return self.names.get((sheet, n)) or self.names.get((None, n))

    def clip(self, sheet: str, r: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
        """A whole-column / whole-row range cut to the used part of the sheet."""
        mr, mc = self.extent.get(sheet, (0, 0))
        return r[0], r[1], min(r[2], max(mr, r[0])), min(r[3], max(mc, r[1]))

    def ranges_of(self, ref: str, here: str) -> list[str]:
        """Normalised references for one written reference: a 3-D reference gives one per sheet; another workbook
        gives '[file]Sheet!A1'; a name gives []."""
        s, a = split_ref(ref, here)
        m = re.match(r"\[(\d+)\](.*)$", s)
        if m:
            r = rect(a)
            return [f"[{self.ext.get(m.group(1), m.group(1))}]{key(norm_sheet(m.group(2)), r)}"] if r else []
        r = rect(a)
        if r is None:
            return []
        if ":" in s:
            a1, a2 = (norm_sheet(x) for x in s.split(":", 1))
            if a1 in self.sheets and a2 in self.sheets:
                i, j = sorted((self.sheets.index(a1), self.sheets.index(a2)))
                return [key(x, self.clip(x, r)) for x in self.sheets[i:j + 1]]
        return [key(s, self.clip(s, r))]

    def alternatives(self, ref: str, here: str) -> list[list[str]]:
        """What counts as finding one written reference: each alternative is a list of normalised references."""
        s, a = split_ref(ref, here)
        if rect(a) is None and not s.startswith("["):  # a defined name (Sheet!Name: the sheet's own name)
            ref, here = a, s
            n = self.name(here, ref)
            alts = [[f"#name:{ref}"]]
            if n:
                for deps in (n.get("depends_on") or [], _static_refs(n["refers_to"])):
                    got = [k for d in deps for k in self.ranges_of(d, here)]
                    if got and got not in alts:
                        alts.append(got)
            return alts
        return [[k] for k in self.ranges_of(ref, here)] or [[f"#unknown:{ref}"]]


def _static_refs(formula: str) -> list[str]:
    """References in a formula by openpyxl's Tokenizer (operands of type RANGE)."""
    f = formula if formula.startswith("=") else "=" + formula
    try:
        toks = Tokenizer(f).items
    except Exception:
        return []
    return [t.value for t in toks if t.type == "OPERAND" and t.subtype == "RANGE"]


def cells_of(k: str, book: Book) -> list[tuple[str, int, int]]:
    """Cells of a normalised reference (not names, not other workbooks)."""
    if k.startswith(("#", "[")):
        return []
    s, r = parse_key(k)
    return [(s, row, col) for row in range(r[0], r[2] + 1) for col in range(r[1], r[3] + 1)]


def is_number(c: dict | None) -> bool:
    if not c:
        return False
    if c["type"] == "number":
        return True
    return c["type"] == "formula_no_cached_value" and isinstance(c.get("value_if_recalculated"), (int, float))


def sum_shape(formula: str) -> list[str] | None:
    """The summed references when the formula is a plain sum, else None."""
    f = formula.replace("_xlfn.", "")
    try:
        toks = [t for t in Tokenizer(f if f.startswith("=") else "=" + f).items if t.type != "WHITE-SPACE"]
    except Exception:
        return None
    if not toks:
        return None
    if toks[0].type == "FUNC" and toks[0].subtype == "OPEN" and toks[-1].type == "FUNC" and toks[-1].subtype == "CLOSE":
        fn = toks[0].value[:-1].upper()
        inner = toks[1:-1]
        args, cur = [], []
        for t in inner:
            if t.type == "SEP" and t.subtype == "ARG":
                args.append(cur)
                cur = []
            else:
                cur.append(t)
        args.append(cur)
        plain = lambda a: len(a) == 1 and a[0].type == "OPERAND" and a[0].subtype == "RANGE"
        if fn == "SUM" and all(plain(a) for a in args):
            return [a[0].value for a in args]
        if fn == "SUBTOTAL" and len(args) >= 2 and len(args[0]) == 1 and args[0][0].value in ("9", "109") \
                and all(plain(a) for a in args[1:]):
            return [a[0].value for a in args[1:]]
        if fn == "AGGREGATE" and len(args) >= 3 and len(args[0]) == 1 and args[0][0].value == "9" \
                and all(plain(a) for a in args[2:]):
            return [a[0].value for a in args[2:]]
        return None
    refs = []
    for t in toks:
        if t.type == "OPERAND" and t.subtype == "RANGE":
            refs.append(t.value)
        elif t.type == "OPERATOR-INFIX" and t.value == "+":
            continue
        elif t.type == "PAREN":
            continue
        else:
            return None
    return refs if len(refs) >= 2 else None


def copy_of(formula: str) -> str | None:
    """The one cell a formula only copies (=X), else None."""
    try:
        toks = [t for t in Tokenizer(formula if formula.startswith("=") else "=" + formula).items
                if t.type != "WHITE-SPACE"]
    except Exception:
        return None
    if len(toks) == 1 and toks[0].type == "OPERAND" and toks[0].subtype == "RANGE":
        r = rect(split_ref(toks[0].value, "")[1])
        if r and r[:2] == r[2:]:
            return toks[0].value
    return None


def units_of(book: Book) -> list[dict]:
    """Tables and regions of the key, each with its sheet and rectangle; smaller first, so a cell goes to the
    smallest unit that holds it."""
    out = []
    for kind, items in (("table", book.d.get("tables", [])), ("region", book.d.get("regions", []))):
        for i, u in enumerate(items):
            r = rect(u["range"])
            if r is None:
                continue
            s = norm_sheet(u["sheet"])
            out.append({"id": f"{s}!{u['range'].replace('$', '')}", "kind": kind, "sheet": s, "rect": r,
                        "what": u.get("title") or u.get("kind") or u.get("id") or ""})
    out.sort(key=lambda u: (u["rect"][2] - u["rect"][0] + 1) * (u["rect"][3] - u["rect"][1] + 1))
    return out


def unit_of(units: list[dict], cell: tuple[str, int, int]) -> str:
    s, r, c = cell
    for u in units:
        x = u["rect"]
        if u["sheet"] == s and x[0] <= r <= x[2] and x[1] <= c <= x[3]:
            return u["id"]
    return f"{s}!*"


def lift(cell_edges: dict[str, list[str]], book: Book, units: list[dict]) -> tuple[set, set]:
    """Table edges and sheet edges of a cell graph {target: [normalised references]}."""
    tab, sh = set(), set()
    for tgt, refs in cell_edges.items():
        ts, tr = parse_key(tgt)
        tcell = (ts, tr[0], tr[1])
        tu = unit_of(units, tcell)
        for k in refs:
            if k.startswith("#"):
                continue
            if k.startswith("["):
                f = k[1:k.index("]")]
                sh.add((f"[{f}]", ts))
                tab.add((f"[{f}]", tu))
                continue
            s, _ = parse_key(k)
            if s != ts:
                sh.add((s, ts))
            for u in {unit_of(units, c) for c in cells_of(k, book)}:
                if u != tu:
                    tab.add((u, tu))
    return tab, sh


def tree_of(formulas: dict[str, str], book: Book) -> tuple[set, dict]:
    """Sum edges (parent, child) and roles from {target: formula}."""
    copies = {}
    for t, f in formulas.items():
        c = copy_of(f)
        if c:
            ts = t.rsplit("!", 1)[0]
            ks = book.ranges_of(c, ts)
            if ks:
                copies[t] = ks[0]

    def through(k: str) -> str:
        seen = set()
        while k in copies and k not in seen:
            seen.add(k)
            k = copies[k]
        return k

    edges = set()
    sums = set()
    for t, f in formulas.items():
        refs = sum_shape(f)
        if refs is None:
            continue
        ts = t.rsplit("!", 1)[0]
        sums.add(t)
        for ref in refs:
            ns, na = split_ref(ref, ts)
            if rect(na) is None and not ns.startswith("["):  # a defined name
                n = book.name(ns, na)
                ks = [k for d in ((n or {}).get("depends_on") or _static_refs((n or {}).get("refers_to", "")))
                      for k in book.ranges_of(d, ts)]
            else:
                ks = book.ranges_of(ref, ts)
            for k in ks:
                for cell in cells_of(k, book):
                    if is_number(book.cells.get(cell)):
                        child = through(f"{cell[0]}!{get_column_letter(cell[2])}{cell[1]}")
                        if child != t:
                            edges.add((t, child))
    children_sums = {c for _, c in edges if c in sums}
    roles = {}
    for p, c in edges:
        roles[p] = "subtotal" if p in children_sums else "total"
        if c not in sums:
            roles[c] = "line"
    return edges, roles


def expected(book: Book) -> dict:
    formulas, cell, resolved, written = {}, {}, {}, {}
    for s in book.d["sheets"]:
        here = norm_sheet(s["name"])
        for c in s.get("cells", []):
            if not c.get("formula"):
                continue
            t = f"{here}!{c['addr'].replace('$', '')}"
            formulas[t] = c["formula"]
            cell[t], written[t] = [], []
            for r in c.get("refs", []):
                alts = book.alternatives(r, here)
                three_d = ":" in split_ref(r, here)[0] and not r.startswith("[")
                items = [[alt] for alt in alts] if three_d else [alts]  # 3-D: one reference per sheet
                cell[t] += items
                written[t] += [r] * len(items)
            if c.get("resolved_refs"):
                resolved[t] = [k for r in c["resolved_refs"] for k in book.ranges_of(r, here)]
    units = units_of(book)
    # one alternative per reference for lifting: the last one (cells of a name when known, else the reference)
    flat = {t: [k for item in items for k in (item[-1] if item else [])] for t, items in cell.items()}
    for t, ks in resolved.items():
        flat[t] = flat.get(t, []) + ks
    tab, sh = lift(flat, book, units)
    tree, roles = tree_of(formulas, book)
    wof = [r for r in book.d.get("relations", []) if r.get("relation_without_formula")]
    return {"file": book.d["file"], "sheets": book.sheets, "formulas": formulas, "cell_edges": cell, "written": written,
            "resolved": resolved,
            "units": [{k: v for k, v in u.items() if k != "rect"} for u in units],
            "table_edges": sorted(tab), "sheet_edges": sorted(sh), "tree_edges": sorted(tree), "roles": roles,
            "without_formula": [{"target": r["target"], "sources": r["sources"], "holds": r.get("holds"),
                                 "difference": r.get("difference"), "kind": r.get("kind")} for r in wof]}


def key_files() -> list[tuple[str, Path]]:
    out = []
    for s in SETS:
        for j in sorted((DATA / s).glob("*.json")):
            if j.name != "index.json":
                out.append((s, j))
    return out


def audit(book: Book) -> list[str]:
    """Differences between the key's refs and openpyxl's Tokenizer on the key's formulas."""
    out = []
    for s in book.d["sheets"]:
        for c in s.get("cells", []):
            if not c.get("formula"):
                continue
            here = norm_sheet(s["name"])
            a = sorted(norm_ref(r, here) for r in c.get("refs", []))
            b = sorted(norm_ref(r, here) for r in _static_refs(c["formula"]))
            if a != b:
                out.append(f"{s['name']}!{c['addr']}  {c['formula'][:90]}\n      key {a}\n      tok {b}")
    return out


def norm_ref(r: str, here: str) -> str:
    """A written reference with its sheet, without $ (names and other workbooks as written)."""
    r = r.replace("$", "")
    if "!" in r:
        s, _, a = r.rpartition("!")
        return f"{norm_sheet(s)}!{a}"
    return f"{here}!{r}" if rect(r) else r


def main():
    totals = defaultdict(lambda: defaultdict(int))
    if "--audit" in sys.argv:
        n = 0
        for st, j in key_files():
            diffs = audit(Book(j))
            if diffs:
                print(f"== {st}/{j.stem} ({len(diffs)})")
                for x in diffs:
                    print("   " + x)
                n += len(diffs)
        print(f"{n} formula cells differ")
        return
    for st, j in key_files():
        e = expected(Book(j))
        o = OUT / st / (j.stem + ".json")
        o.parent.mkdir(parents=True, exist_ok=True)
        o.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
        t = totals[st]
        t["files"] += 1
        t["formula_cells"] += len(e["formulas"])
        t["cell_refs"] += sum(len(v) for v in e["cell_edges"].values())
        t["resolved"] += sum(len(v) for v in e["resolved"].values())
        t["table_edges"] += len(e["table_edges"])
        t["sheet_edges"] += len(e["sheet_edges"])
        t["tree_edges"] += len(e["tree_edges"])
        for r in e["roles"].values():
            t["role_" + r] += 1
        t["without_formula"] += len(e["without_formula"])
    allt = defaultdict(int)
    for st, t in totals.items():
        print(st, dict(t))
        for k, v in t.items():
            allt[k] += v
    print("all", dict(allt))
    (OUT / "summary.json").write_text(json.dumps({"sets": totals, "all": allt}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")


if __name__ == "__main__":
    main()
