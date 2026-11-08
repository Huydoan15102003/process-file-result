"""Score page-block reads (ingest/vlm_pdf.py, result.json format page_blocks) against the PDF's own text
layer, the same measures as bench/compare_pdf_layer: for every read of every page
  numbers   the layer's numbers found in the read (as a multiset) / all of the layer's numbers
  extra     numbers in the read that the layer does not have (misread or invented)
  rows      layer lines with 2+ numbers found whole in one line of the read (a table row kept together)
and whether the read could be used at all (JSON read, not empty) and was asked again.
Only for PDFs with a text layer (exported from Excel and the like); dev data gives dev numbers.

    .venv/bin/python -m bench.score_page_blocks <pdf folder> <run folder>...
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from bench.compare_pdf_layer import nums, rows_kept


def layer(pdf: Path, page: int) -> str:
    return subprocess.run(["pdftotext", "-layout", "-f", str(page), "-l", str(page), str(pdf), "-"],
                          capture_output=True, text=True).stdout


def read_text(d: dict) -> str:
    """The read as lines: a table row, a label with its value, a list item or a text per line."""
    lines = []
    for b in d.get("blocks") or []:
        if b.get("title"):
            lines.append(b["title"])
        if b.get("text"):
            lines += b["text"].splitlines()
        lines += [f"{p.get('label', '')}  {p.get('value', '')}" for p in b.get("pairs") or []]
        lines += list(b.get("items") or [])
        lines += ["  ".join(r) for r in (b.get("header") or []) + (b.get("rows") or [])]
    return "\n".join(lines)


def score_run(pdfs: Path, run: Path) -> dict:
    tot = Counter()
    files = {}
    for res_f in sorted(run.glob("*/result.json")):
        res = json.loads(res_f.read_text(encoding="utf-8"))
        pdf = next(p for p in pdfs.glob("*.pdf") if p.stem.strip() == res_f.parent.name)
        per = []
        for pg in res.get("page_reads") or []:
            lay = layer(pdf, pg["page"])
            want = Counter(nums(lay))
            for i, x in enumerate(pg["runs"]):
                tot["reads"] += 1
                tot["retried"] += "first_try" in x
                if not want:  # a blank page: nothing to score but whether the read invented something
                    got = Counter(nums(read_text(x["data"]))) if x["data"] else Counter()
                    tot["extra"] += sum(got.values())
                    continue
                if not x["data"] or not read_text(x["data"]).strip():
                    tot["unusable"] += 1
                    per.append({"page": pg["page"], "read": i + 1, "usable": False})
                    continue
                text = read_text(x["data"])
                got = Counter(nums(text))
                found = sum((want & got).values())
                extra = sum((got - want).values())
                ok, rows = rows_kept(lay, text)
                tot["usable_reads"] += 1
                tot["num_found"] += found; tot["num_all"] += sum(want.values()); tot["extra"] += extra
                tot["rows_ok"] += ok; tot["rows_all"] += rows
                per.append({"page": pg["page"], "read": i + 1, "usable": True, "numbers": f"{found}/{sum(want.values())}",
                            "extra": extra, "rows": f"{ok}/{rows}", "chosen": i == pg["chosen"]})
        files[res_f.parent.name] = per
    return {"total": dict(tot), "files": files}


def main(args: list[str]) -> None:
    pdfs, runs = Path(args[0]), [Path(a) for a in args[1:]]
    for run in runs:
        s = score_run(pdfs, run)
        t = s["total"]
        (run / "score.json").write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
        pct = lambda a, b: f"{100 * t.get(a, 0) / t[b]:.1f}%" if t.get(b) else "-"
        print(f"{run.name:28} reads {t.get('reads', 0):3}  unusable {t.get('unusable', 0):2}  retried {t.get('retried', 0):2}  "
              f"numbers {t.get('num_found', 0)}/{t.get('num_all', 0)} ({pct('num_found', 'num_all')})  "
              f"extra {t.get('extra', 0)}  rows {t.get('rows_ok', 0)}/{t.get('rows_all', 0)} ({pct('rows_ok', 'rows_all')})")


if __name__ == "__main__":
    main(sys.argv[1:])
