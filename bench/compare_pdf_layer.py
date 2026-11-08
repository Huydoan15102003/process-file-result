"""Compare what a reader got from a PDF that has a text layer against that text layer itself.

The text layer is what the PDF really says, so for every reader output:
  numbers   share of the layer's numbers (¥1,000 / 9.15% / 2026 …) found, and numbers in the
            output that are NOT in the layer (misread or invented)
  text      characters of the layer missing from the output, and runs of 2+ characters in the
            output that do not occur in the layer (invented or misread text)
  rows      share of the layer's table lines (a line with 2+ numbers) whose numbers all come out
            on one line of the output (row kept together)

Usage: .venv/bin/python -m bench.compare_pdf_layer out/localai_test/est
  reads <name>.layer.txt (pdftotext -layout) and <name>.localai.md; our reader runs on <name>.pdf
"""

from __future__ import annotations

import difflib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

NUM = re.compile(r"[¥￥]?-?\d[\d,]*(?:\.\d+)?%?")
MARKUP = re.compile(r"<[^>]+>|[|#*`\-–—_=:]|\s")


def nk(t: str) -> str:
    return unicodedata.normalize("NFKC", t)


def nums(t: str) -> list[str]:
    return [re.sub(r"[¥,]", "", m) for m in NUM.findall(nk(t)) if re.search(r"\d", m)]


def flat(t: str) -> str:
    return MARKUP.sub("", nk(t)).replace("¥", "")


def invented(layer: str, out: str) -> list[str]:
    a, b = flat(layer), flat(out)
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    runs = [b[j1:j2] for op, i1, i2, j1, j2 in sm.get_opcodes() if op in ("insert", "replace")]
    out = []
    for r in runs:  # a run that is only moved text is made of pieces of the layer; keep what is not
        i, bad = 0, ""
        while i < len(r):
            k = len(r)
            while k > i + 1 and r[i:k] not in a:
                k -= 1
            if k - i >= 2 or (k - i == 1 and r[i] in a and len(r) == 1):
                if bad:
                    out.append(bad)
                    bad = ""
                i = k
            else:
                bad += r[i]
                i += 1
        if bad:
            out.append(bad)
    return [x for x in out if len(x) >= 2 or not x.isascii()]


def rows_kept(layer: str, out: str) -> tuple[int, int]:
    lines = [nums(l) for l in layer.splitlines()]
    rows = [n for n in lines if len(n) >= 2]
    outl = [Counter(nums(l)) for l in out.splitlines()]
    ok = sum(any(all(c[x] >= k for x, k in Counter(r).items()) for c in outl) for r in rows)
    return ok, len(rows)


def report(name: str, layer: str, out: str) -> str:
    ln, on = Counter(nums(layer)), Counter(nums(out))
    found = sum(min(k, on[x]) for x, k in ln.items())
    extra = sorted(x for x in on if x not in ln)
    miss = sorted(x for x in ln if x not in on)
    a, b = Counter(flat(layer)), Counter(flat(out))
    lost_chars = sum((a - b).values())
    inv = invented(layer, out)
    ok, n = rows_kept(layer, out)
    return (f"  {name:8} numbers {found}/{sum(ln.values())}"
            + (f" missing={miss[:8]}" if miss else "") + (f" NOT IN PDF={extra[:8]}" if extra else "")
            + f" | chars lost {lost_chars}/{sum(a.values())} | rows kept {ok}/{n}"
            + (f" | text not in PDF: {inv[:6]}" if inv else ""))


def main(d: Path) -> None:
    from ingest.pdf_reader import read_pdf
    for layer_f in sorted(d.glob("*.layer.txt")):
        stem = layer_f.name[: -len(".layer.txt")]
        layer = layer_f.read_text(encoding="utf-8")
        print(stem)
        ours = read_pdf(d / f"{stem}.pdf")
        ours_text = "\n".join(b.text if b.kind != "table" else "\n".join(" | ".join(c or "" for c in r) for r in b.rows or []) for b in ours.blocks)
        print(report("ours", layer, ours_text))
        lf = d / f"{stem}.localai.md"
        if lf.exists():
            print(report("localai", layer, lf.read_text(encoding="utf-8")))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/localai_test/est"))
