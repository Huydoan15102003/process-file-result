"""Score readers on the Word feature cases (bench/make_docx_cases.py).

  must      share of required texts found in the output
  marked    required-to-be-marked texts (deleted, hidden, struck): found AND marked / mixed in / lost
  xml       share of all text nodes in the package (body, headers, footers, footnotes, endnotes,
            comments, text boxes, math) that reach the output — the "nothing lost" check

Readers: `ours` (ingest.docx_reader) and `localai` (text LocalAI's chat extractor made, in
out/localai_test/docx_chat/<file>.md).

Usage: .venv/bin/python -m bench.score_docx [ours|localai]
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

CASES = Path("data/input_ladder/docx")
TEXT_NODES = re.compile(r"<(w:t|w:delText|m:t)(?:\s[^>]*)?>([^<]*)</\1>")
PARTS = re.compile(r"word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$")


def norm(t: str) -> str:
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", t))


def inventory(path: Path) -> list[str]:
    with zipfile.ZipFile(path) as z:
        return [m.group(2) for n in z.namelist() if PARTS.search(n)
                for m in TEXT_NODES.finditer(z.read(n).decode("utf-8")) if m.group(2).strip()]


def ours(path: Path) -> tuple[str, list[tuple[str, str]]]:
    from ingest.docx_reader import read_docx
    d = read_docx(path)
    # All blocks, page furniture included (to_markdown leaves running headers out).
    return "\n".join(b.text for b in d.blocks), [(b.kind, b.text) for b in d.blocks]


def localai(path: Path) -> tuple[str, list]:
    f = Path("out/localai_test/docx_chat") / f"{path.name}.md"
    return (f.read_text(encoding="utf-8") if f.exists() else ""), []


MARK_KINDS = ("deleted", "hidden", "struck")


def main(which: str) -> None:
    expected = json.loads((CASES / "expected.json").read_text(encoding="utf-8"))
    read = {"ours": ours, "localai": localai}[which]
    rows = []
    for name, e in expected.items():
        text, blocks = read(CASES / name)
        t = norm(text)
        must = [m for m, _ in e["must"]]
        miss = [m for m in must if norm(m) not in t]
        marked = []
        for m, kind in e.get("marked", []):
            hit = [k for k, bt in blocks if norm(m) in norm(bt)]
            if norm(m) not in t:
                marked.append(f"{m}: lost")
            elif any(k in MARK_KINDS for k in hit) or re.search(rf"(~~|\[(deleted|hidden|struck)\]).{{0,3}}{re.escape(m)}", text):
                marked.append(f"{m}: marked")
            else:
                marked.append(f"{m}: mixed in as normal text")
        inv = inventory(CASES / name)
        lost = [x for x in inv if norm(x) not in t]
        rows.append({"file": name, "must": f"{len(must) - len(miss)}/{len(must)}", "missing": miss, "marked": marked,
                     "xml": f"{len(inv) - len(lost)}/{len(inv)}", "xml_lost": lost[:5]})
    for r in rows:
        print(f"{r['file']:30} must {r['must']:5} xml {r['xml']:9} "
              + (f"missing={r['missing']} " if r["missing"] else "") + (f"marked={r['marked']} " if r["marked"] else "")
              + (f"xml_lost={r['xml_lost']}" if r["xml_lost"] else ""))
    Path(f"out/docx_score_{which}.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "ours")
