"""Read every non-Excel file under a folder once, write TextDoc JSON + markdown, and group versions.

Usage: python -m bench.read_text_docs data/raw out/textdoc
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from ingest.docx_reader import read_docx
from ingest.email_reader import read_eml, read_txt_email
from ingest.pdf_reader import read_pdf
from ingest.version import group, hint

READERS = {".eml": read_eml, ".txt": read_txt_email, ".docx": read_docx, ".pdf": read_pdf}


def holdout_sets() -> set[str]:
    """Data sets marked holdout in data/_usage.md: never read during development."""
    rows = Path("data/_usage.md").read_text(encoding="utf-8").splitlines()
    return {m.group(1) for r in rows if (m := re.match(r"\|\s*`([^`]+)`.*?\|\s*holdout\s*\|", r))}


if __name__ == "__main__":
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    hints, rows = [], []
    skip = holdout_sets()
    for f in sorted(p for p in root.rglob("*") if p.is_file() and not skip & set(p.relative_to(root).parts)):
        reader = READERS.get(f.suffix.lower())
        doc = None
        if reader:
            try:
                doc = reader(f)
            except Exception as e:  # report and go on; one bad file must not stop the run
                rows.append(f"| {f.name} | ERROR | {type(e).__name__}: {e} |")
                continue
        if doc:
            (out / f"{f.stem}.json").write_text(doc.to_json(), encoding="utf-8")
            (out / f"{f.stem}.md").write_text(doc.to_markdown(), encoding="utf-8")
            kinds = {}
            for b in doc.blocks:
                kinds[b.kind] = kinds.get(b.kind, 0) + 1
            rows.append(f"| {f.name} | {doc.kind}{' needs_ocr' if doc.needs_ocr else ''} | {kinds} |")
        h = hint(f.name, (doc.meta.get("head_lines") if doc else None), (doc.meta.get("running_text") if doc else None))
        hints.append(h)
    print("| file | kind | blocks |\n|---|---|---|")
    print("\n".join(rows))
    print("\n## version hints")
    for h in hints:
        print(f"- {h.file}: family={h.family!r} edition={h.edition} latest={h.latest} dates={[(d['date'], d['act'], d['where']) for d in h.dates]}")
    print("\n## groups (proposal: ask the user)")
    for g in group(hints):
        print("- " + "  →  ".join(f"{h.file} [{h.edition or ''} {h.latest or ''}]" for h in g))
    (out / "_version_hints.json").write_text(
        json.dumps([h.__dict__ for h in hints], ensure_ascii=False, indent=1), encoding="utf-8")
