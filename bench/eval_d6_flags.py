"""D6: the flags of the combined reading (ingest/pdf_pages: Camelot tables, the pdfplumber second reading of ruled
tables) against the answer, for the files bench.eval_d6_tools scores. Run after bench.eval_d6_excel_map.

    .venv/bin/python -m bench.eval_d6_flags      -> out/d6_tools/flags.json, counts on stdout

  Camelot wrong   a table cell with text that is no answer cell's text on that page (NFKC, no spaces), by page
                  kind (ruled: the table is read with ruling lines; other)
  flagged         such a cell has a two-reader flag (cell_diffs) or a not_in_excel flag (ingest/pdf_excel), or either
  two-reader      every flag: Camelot's text wrong and pdfplumber's right (a right flag), Camelot right and pdfplumber
                  wrong, both wrong, both right (texts that differ only in what NFKC without spaces removes)
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from bench.eval_d6_tools import cells, cut_by_columns, norm

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "excel_fake" / "pdf"
D6 = ROOT / "out" / "d6_tools"


def main() -> None:
    triplets = json.loads((PDF / "index.json").read_text(encoding="utf-8"))["triplets"]
    s = Counter()
    for t in triplets:
        answer = json.loads((ROOT / t["native_expected"]).read_text(encoding="utf-8"))
        if cut_by_columns(answer):
            continue
        stem = Path(t["native_pdf"]).stem
        raw = json.loads((D6 / "pdf_pages" / t["sub"] / f"{stem}.raw.json").read_text(encoding="utf-8"))
        emap = json.loads((D6 / "excel_map" / t["sub"] / f"{stem}.json").read_text(encoding="utf-8"))
        cs = cells(answer)
        for p in raw["pages"]:
            texts = {c["n"] for c in cs if p["page"] in c["pages"] and c["n"]}
            not_in = {(f["block"], f["row"], f["col"]) for f in (emap.get(str(p["page"])) or {}).get("flags") or []
                      if f["kind"] == "not_in_excel"}
            for bi, b in enumerate(p["blocks"]):
                if b["type"] != "table":
                    continue
                kind = "ruled" if b.get("source", "").endswith("lattice") else "other"
                diffs = {(d["row"], d["col"]): d for d in b.get("diffs") or []}
                for d in diffs.values():
                    a, q = norm(d["camelot"]) in texts, norm(d["pdfplumber"]) in texts
                    s["two_reader"] += 1
                    s["two_reader_" + ("right" if q and not a else "camelot_right" if a and not q else "both_wrong" if not a else "both_right")] += 1
                for r, row in enumerate(b["rows"]):
                    for c, v in enumerate(row):
                        n = norm(v)
                        if not n or n in texts:
                            continue
                        two, ex = (r, c) in diffs, (bi, r, c) in not_in
                        s[f"wrong_{kind}"] += 1
                        s[f"wrong_{kind}_two_reader"] += two
                        s[f"wrong_{kind}_excel"] += ex
                        s[f"wrong_{kind}_any"] += two or ex
    (D6 / "flags.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("ruled", "other"):
        print(f"Camelot wrong, {k}: {s[f'wrong_{k}']} | two-reader flag {s[f'wrong_{k}_two_reader']} | "
              f"not_in_excel {s[f'wrong_{k}_excel']} | any flag {s[f'wrong_{k}_any']}")
    print(f"two-reader flags {s['two_reader']}: right {s['two_reader_right']}, Camelot right {s['two_reader_camelot_right']}, "
          f"both wrong {s['two_reader_both_wrong']}, both right {s['two_reader_both_right']}")


if __name__ == "__main__":
    main()
