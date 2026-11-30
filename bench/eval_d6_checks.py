"""D6: the arithmetic checks of ingest/page_checks.py (row_math: quantity × price = amount; total_sum: the rows add up
to the total; two_amounts) on the tables of ingest/pdf_pages (out/d6_tools/pdf_pages/<sub>/<file>.raw.json), for the
files bench.eval_d6_tools scores.

    .venv/bin/python -m bench.eval_d6_checks      -> out/d6_tools/checks.json, counts on stdout

Counted: the tables where row_math finds its columns (the A × B = C most rows of the table hold) and the rows it
checks there; the total rows total_sum checks; every failed check, with the cell texts of its row and whether the
two-reader comparison (cell_diffs) flagged a cell of that row.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from bench.eval_d6_tools import cut_by_columns
from ingest.page_checks import ROW_MATH_MIN_ROWS, _close, _is_total_label, _label_words, cell_number, check_table

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "excel_fake" / "pdf"
D6 = ROOT / "out" / "d6_tools"


def row_math_rows(rows: list[list[str]], words: list[str]) -> int:
    """Rows row_math checks in a table: the same column choice as check_table (0 when it finds none)."""
    nums = [[cell_number(c) for c in r] for r in rows]
    total = [any(_is_total_label(c, words) for c in r if isinstance(c, str)) for r in rows]
    triples = Counter()
    for ri, ns in enumerate(nums):
        if total[ri]:
            continue
        idx = [i for i, n in enumerate(ns) if n is not None]
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                for z in range(y + 1, len(idx)):
                    a, b, c = ns[idx[x]], ns[idx[y]], ns[idx[z]]
                    if c != 0 and _close(a * b, c) and not (a == 1 and b == c) and not (b == 1 and a == c):
                        triples[(idx[x], idx[y], idx[z])] += 1
    pattern = next((k for k, n in triples.most_common() if n >= ROW_MATH_MIN_ROWS), None)
    if not pattern:
        return 0
    i, j, k = pattern
    return sum(1 for ri, ns in enumerate(nums) if not total[ri] and max(i, j, k) < len(ns) and None not in (ns[i], ns[j], ns[k]))


def main() -> None:
    words = _label_words("sales")
    triplets = json.loads((PDF / "index.json").read_text(encoding="utf-8"))["triplets"]
    tot, fails = Counter(), []
    for t in triplets:
        if cut_by_columns(json.loads((ROOT / t["native_expected"]).read_text(encoding="utf-8"))):
            continue
        raw = json.loads((D6 / "pdf_pages" / t["sub"] / f"{Path(t['native_pdf']).stem}.raw.json").read_text(encoding="utf-8"))
        for p in raw["pages"]:
            for bi, b in enumerate(p["blocks"]):
                if b["type"] != "table":
                    continue
                tot["tables"] += 1
                n = row_math_rows(b["rows"], words)
                tot["row_math_tables"] += bool(n)
                tot["row_math_rows"] += n
                tot["total_rows"] += sum(any(_is_total_label(c, words) for c in r) for r in b["rows"])
                flagged_rows = {d["row"] for d in b.get("diffs") or []}
                for f in check_table(b, bi, words):
                    tot[f["kind"]] += 1
                    fails.append({"file": t["id"], "page": p["page"], **f, "row_text": b["rows"][f["row"]],
                                  "two_reader_flag_on_row": f["row"] in flagged_rows})
    (D6 / "checks.json").write_text(json.dumps({"totals": tot, "fails": fails}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(tot, ensure_ascii=False))
    for f in fails:
        print(f["file"], f["page"], f["kind"], f.get("printed") or f.get("c") or f.get("values"), "| cờ hai nguồn:", f["two_reader_flag_on_row"], "|", " / ".join(x for x in f["row_text"] if x)[:110])


if __name__ == "__main__":
    main()
