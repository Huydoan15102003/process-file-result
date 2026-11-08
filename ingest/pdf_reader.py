"""PDF with a text layer → TextDoc. Lines keep page + bbox; no OCR.

LocalAI renders every PDF page to an image and OCRs it, even when the PDF already holds the
exact text, and its OCR prompt drops headers and footers. Here the text layer is read as is;
a page without text is flagged `needs_ocr` (handled later by the OCR path). Lines repeated at
the top or bottom of most pages are kept as `page_furniture`, because that is often where the
document's name and revision date sit.
"""

from __future__ import annotations

import hashlib
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

import pdfplumber

from ingest.textdoc import TextDoc, heading_level

EDGE = 0.07  # top/bottom share of the page where running headers and footers sit
# A line that starts a new paragraph or item in Japanese documents (after NFKC).
ITEM_START = re.compile(r"^([0-9]+\s|[一二三四五六七八九十]+\s|[(（][0-9一二三四五六七八九十]+[)）]|[・※①-⑳■●○◆□]|第[0-9]+条)")
TOC_TAIL = re.compile(r"\s[0-9]{1,3}$")


def _key(text: str) -> str:
    return re.sub(r"[0-9]+", "#", unicodedata.normalize("NFKC", text)).replace(" ", "")


def _inside(line: dict, bbox, tol: float = 3) -> bool:
    """The whole line lies in the table's box, so the table holds all of its text."""
    return (line["x0"] >= bbox[0] - tol and line["x1"] <= bbox[2] + tol
            and line["top"] >= bbox[1] - tol and line["bottom"] <= bbox[3] + tol)


def _beside(line: dict, bbox) -> bool:
    """The line is at the table's height but runs past its box: the grid missed some columns."""
    cy = (line["top"] + line["bottom"]) / 2
    return bbox[1] <= cy <= bbox[3] and not _inside(line, bbox)


def _box(lines: list[dict]) -> list[float]:
    return [round(min(l["x0"] for l in lines), 1), round(min(l["top"] for l in lines), 1),
            round(max(l["x1"] for l in lines), 1), round(max(l["bottom"] for l in lines), 1)]


def read_pdf(path: str | Path) -> TextDoc:
    path = Path(path)
    raw = path.read_bytes()
    doc = TextDoc(source=path.name, kind="pdf", md5=hashlib.md5(raw).hexdigest())
    with pdfplumber.open(path) as pdf:
        pages = []
        for p in pdf.pages:
            lines = [l for l in p.extract_text_lines() if l["text"].strip()]
            pages.append((p, lines, p.find_tables()))
        doc.meta = {"pages": len(pages), "pdf_title": (pdf.metadata or {}).get("Title")}

    if sum(len(l["text"]) for _, lines, _ in pages for l in lines) == 0:
        doc.needs_ocr = True
        return doc

    # Running header/footer: same text (digits masked) near the page edge on at least half the pages.
    edge_count = Counter()
    for p, lines, _ in pages:
        for k in {_key(l["text"]) for l in lines if l["top"] < p.height * EDGE or l["bottom"] > p.height * (1 - EDGE)}:
            edge_count[k] += 1
    furniture = {k for k, n in edge_count.items() if len(pages) >= 2 and n >= max(2, len(pages) / 2)}

    for pno, (p, lines, tables) in enumerate(pages, start=1):
        src = lambda ls: {"kind": "pdf_region", "file": path.name, "page": pno, "bbox": _box(ls),
                          "lines": [[round(l["x0"], 1), round(l["top"], 1), round(l["x1"], 1), round(l["bottom"], 1)] for l in ls]}
        placed = set()
        items = []  # (top, kind, payload) in reading order
        for t in tables:
            rows = [[c or "" for c in r] for r in t.extract()]
            if len(rows) < 2 or max(len(r) for r in rows) < 2:
                continue
            covered = [l for l in lines if _inside(l, t.bbox)]
            beside = [l for l in lines if _beside(l, t.bbox)]
            placed |= {id(l) for l in covered}
            box = [round(x, 1) for x in t.bbox]
            items.append((t.bbox[1], "table", (rows, box, bool(beside))))
        para: list[dict] = []

        def flush():
            if para:
                items.append((para[0]["top"], "para", list(para)))
                para.clear()

        for l in lines:
            if id(l) in placed:
                continue
            text = l["text"]
            if _key(text) in furniture and (l["top"] < p.height * EDGE or l["bottom"] > p.height * (1 - EDGE)):
                flush()
                items.append((l["top"], "page_furniture", [l]))
                continue
            short = unicodedata.normalize("NFKC", text).replace(" ", "") if len(text) <= 14 else text
            level = heading_level(text) or heading_level(short)
            if level and TOC_TAIL.search(text):
                flush()
                items.append((l["top"], "toc", [l]))
                continue
            if level:
                flush()
                items.append((l["top"], "heading", [l]))
                continue
            if para:
                prev = para[-1]
                gap = l["top"] - prev["bottom"]
                height = prev["bottom"] - prev["top"]
                if gap > height * 0.9 or ITEM_START.match(unicodedata.normalize("NFKC", text)) or l["x0"] < prev["x0"] - 3:
                    flush()
            para.append(l)
        flush()

        for _, kind, payload in sorted(items, key=lambda x: x[0]):
            if kind == "table":
                rows, box, partial = payload
                b = doc.add("table", "\n".join(" | ".join(r) for r in rows),
                            {"kind": "pdf_region", "file": path.name, "page": pno, "bbox": box}, rows=rows)
                if partial:
                    # The detected grid is narrower than the printed table: the text left outside is
                    # kept as separate lines next to it, so nothing is lost; the admin sees the flag.
                    b.source["partial_table"] = True
            else:
                ls = payload
                text = "".join(l["text"] if i == 0 else _join(ls[i - 1]["text"], l["text"]) for i, l in enumerate(ls))
                level = None
                if kind == "heading":
                    level = heading_level(text) or heading_level(unicodedata.normalize("NFKC", text).replace(" ", ""))
                doc.add(kind, text, src(ls), level=level)

    doc.meta["head_lines"] = [b.text for b in doc.blocks if b.kind in ("heading", "para")][:8]
    doc.meta["running_text"] = sorted({b.text for b in doc.blocks if b.kind == "page_furniture" and not re.fullmatch(r"[-\s0-9]+", b.text)})
    return doc


def _join(prev: str, nxt: str) -> str:
    # Japanese lines wrap without a space; keep a space only between two Latin/digit ends.
    if prev and nxt and prev[-1].isascii() and prev[-1].isalnum() and nxt[0].isascii() and nxt[0].isalnum():
        return " " + nxt
    return nxt


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(read_pdf(a).to_markdown())
