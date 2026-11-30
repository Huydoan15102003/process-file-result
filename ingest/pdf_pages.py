"""Read a PDF's own data without a large vision model. Each page is looked at first, then read from what it
has:

  text   a text layer whose characters map to text: Camelot finds the tables (cells from the ruling lines,
         or from the alignment when there are none) and pdfplumber the lines outside them
  image  no text layer, or one whose characters do not map to text: MinerU (on this machine, small models
         and a 1.2B VLM) reads the page image into text blocks and HTML tables
  both   a text layer over a picture that fills the page, as a scanner's OCR leaves it, or a text layer
         with pictures on the page (a ticked box, a stamp, a logo: what they show is not in the layer): read
         both ways and compared, since the layer need not say what the page shows

The result is the page_blocks result of ingest.vlm_pdf, so the /pdf screen shows it and ingest/page_checks.py
checks it; each read names its source, and with two sources the differences are flagged for a person (the
read shown is the one with the fewest failed checks, as in vlm_pdf). Nothing is corrected here.

Output: <out>/result.json, <out>/pages/p<N>.png, and <out>/progress.json while it runs.

    .venv/bin/python -m ingest.pdf_pages <file.pdf> --out <folder> [--domain sales]
"""

from __future__ import annotations

import json
import re
import os
import subprocess
import sys
import tempfile
import time
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import pdfplumber
import pypdfium2 as pdfium

from ingest.vlm_pdf import FORMAT, PdfError, check_reads

DPI = 200  # page images for the screen (the image reads render their own)
# A share of a page's characters that do not map to text ((cid:N), private-use or replacement characters) past
# which the layer is not read as text: a few odd symbols are normal, a tenth of all characters is not a text.
BROKEN_SHARE = 0.1
# A picture under the text covering half the page or more is a page image (a scan with its OCR layer);
# logos, stamps and photos in a document are far smaller.
PAGE_IMAGE_SHARE = 0.5
LINE_GAP = 0.9  # a gap between two lines above this share of the line height starts a new paragraph
MINERU = os.environ.get("MINERU_KIT", str(Path.home() / "venvs/mineru/bin/mineru-kit"))
MINERU_TIER = "standard"
TEXT_SOURCE = "Lớp chữ (Camelot + pdfplumber)"
IMAGE_SOURCE = "Ảnh (MinerU)"


# ---------- looking at a page ----------
def _broken(ch: str) -> bool:
    return "(cid:" in ch or ch == "�" or any(0xE000 <= ord(c) <= 0xF8FF for c in ch)


def probe(page) -> dict:
    """How a page is to be read, and why (said to the person who checks)."""
    chars = [c["text"] for c in page.chars if c["text"].strip()]
    area = float(page.width * page.height) or 1.0
    cover = sum(max(0.0, min(i["x1"], page.width) - max(i["x0"], 0)) * max(0.0, min(i["bottom"], page.height) - max(i["top"], 0))
                for i in page.images) / area
    if not chars:
        return {"route": "image", "why": "trang không có lớp chữ (ảnh scan, FAX, ảnh chụp)"}
    broken = sum(map(_broken, chars)) / len(chars)
    if broken > BROKEN_SHARE:
        return {"route": "image", "why": f"lớp chữ có {broken:.0%} ký tự không đổi được thành chữ"}
    if cover >= PAGE_IMAGE_SHARE:
        return {"route": "both", "why": f"lớp chữ nằm trên một ảnh phủ {cover:.0%} trang: đọc cả lớp chữ lẫn ảnh rồi so"}
    if page.images:
        return {"route": "both", "why": f"trang có lớp chữ và {len(page.images)} hình (ô tích, con dấu, logo...): nội dung trong hình "
                                        "không có trong lớp chữ, nên đọc thêm ảnh rồi so"}
    return {"route": "text", "why": "trang có lớp chữ"}


# ---------- text layer ----------
def _box(xs) -> list[float]:
    return [round(float(x), 2) for x in xs]


def _paragraphs(lines: list[dict]) -> list[tuple[float, dict]]:
    """Lines → text blocks; each keeps its box and the box of every line (PDF points, origin at the top left)."""
    out, para = [], []

    def close():
        out.append((para[0]["top"], {"type": "text", "title": None, "text": "\n".join(x["text"] for x in para),
                                     "bbox": _box([min(x["x0"] for x in para), para[0]["top"],
                                                   max(x["x1"] for x in para), para[-1]["bottom"]]),
                                     "lines": [{"text": x["text"], "bbox": _box([x["x0"], x["top"], x["x1"], x["bottom"]])}
                                               for x in para]}))

    for l in sorted(lines, key=lambda l: (round(l["top"]), l["x0"])):
        if para:
            prev = para[-1]
            if l["top"] - prev["bottom"] > (prev["bottom"] - prev["top"]) * LINE_GAP or l["x0"] < prev["x0"] - 3:
                close()
                para = []
        para.append(l)
    if para:
        close()
    return out


def cell_diffs(rows: list[list[str]], cells: list[list[dict]], page) -> list[dict]:
    """A second reading of a Camelot table: the cells pdfplumber cuts from the ruling lines of the page. Each
    pdfplumber cell with text is looked up in the Camelot cell under its centre; a different text there (two
    cells read as one, a cell left empty, text in the wrong cell) is a diff for a person to look at. Nothing is
    corrected and neither side is taken as right. A Camelot cell that is part of a merged range (hspan / vspan)
    holds its text in another cell of the range, so it is not compared. pdfplumber finds only ruled tables: a
    table without ruling lines has no second reading."""
    norm = lambda v: re.sub(r"\s+", "", v or "")
    out = []
    for t in page.find_tables():
        for prow, trow in zip(t.rows, t.extract()):
            for pc, ptext in zip(prow.cells, trow):
                if not pc or not norm(ptext):
                    continue
                x, y = (pc[0] + pc[2]) / 2, (pc[1] + pc[3]) / 2
                hit = next(((r, k) for r, row in enumerate(cells) for k, c in enumerate(row)
                            if c["bbox"][0] <= x <= c["bbox"][2] and c["bbox"][1] <= y <= c["bbox"][3]), None)
                if hit is None:
                    continue  # another table, or outside this one
                c = cells[hit[0]][hit[1]]
                if c["hspan"] or c["vspan"]:
                    continue
                if norm(rows[hit[0]][hit[1]]) != norm(ptext):
                    out.append({"row": hit[0], "col": hit[1], "camelot": rows[hit[0]][hit[1]],
                                "pdfplumber": ptext.replace("\n", " "), "bbox": _box(pc)})
    return out


def camelot_tables(pdf: Path, pages: list[int]) -> dict[int, list]:
    """Camelot's tables of the pages, set up by page kind. Camelot auto picks per page: lattice when the page has
    ruling lines, network when it has none. On a ruled page the text of each cell is cut at the cell's lines
    (split_text), so two texts printed close together across a line are not read as one cell; on a page without
    lines the default is kept, since there the columns are guessed from the text and cutting splits words.
    Measured on the dev text-layer files (bench.compare_d6_table_readers): ruled pages 1525/1546 table cells
    against 1450 with the default and 1525 with pdfplumber; pages without lines 192/222 against 189 cut and 20."""
    import camelot  # only needed here

    out: dict[int, list] = {}
    for t in camelot.read_pdf(str(pdf), pages=",".join(map(str, pages)), flavor="auto"):
        out.setdefault(int(t.page), []).append(t)
    ruled = sorted(p for p, ts in out.items() if any(t.flavor == "lattice" for t in ts))
    if ruled:
        for p in ruled:
            del out[p]
        for t in camelot.read_pdf(str(pdf), pages=",".join(map(str, ruled)), flavor="lattice", split_text=True):
            out.setdefault(int(t.page), []).append(t)
    return out


def read_text_pages(pdf: Path, pages: list[int]) -> dict[int, list[dict]]:
    """Blocks of each page from the text layer: Camelot's tables (camelot_tables), pdfplumber's lines outside them. Every block keeps
    where it is on the page (bbox, PDF points, origin at the top left): a table its box and the box of every cell
    (`cells`, the grid of `rows`, with Camelot's own hspan / vspan: part of a cell merged across columns / rows, and
    edges: which of its left / right / top / bottom sides is a ruling line on the page), a text
    block its box and the box of every line (`lines`). `diffs` of a table: where pdfplumber's reading of the same
    ruled table gives another cell text (cell_diffs), for a person to check."""
    tables = camelot_tables(pdf, pages)
    out = {}
    with pdfplumber.open(pdf) as doc:
        for pno in pages:
            page = doc.pages[pno - 1]
            h = page.height
            boxes = []
            for t in tables.get(pno, []):
                x1, y1, x2, y2 = t._bbox  # PDF coordinates, origin at the bottom left
                rows = [[str(c).replace("\n", " ").strip() for c in r] for r in t.df.values.tolist()]
                cells = [[{"bbox": _box([c.x1, h - c.y2, c.x2, h - c.y1]), "hspan": c.hspan, "vspan": c.vspan,
                           "edges": [c.left, c.right, c.top, c.bottom]} for c in row] for row in t.cells]
                boxes.append((h - y2, h - y1, x1, x2, rows, cells, t.flavor))
            # a line wholly in a table's box is the table's (its cells hold that text). Measured on the dev text-layer
            # files: "most of the line in the box" dropped the text of cells Camelot leaves empty (10 numbers lost),
            # and checking the line's words against the cells changed nothing; numbers read twice come from tables
            # Camelot returns one inside another, not from these lines
            inside = lambda l: any(b[2] - 3 <= l["x0"] and l["x1"] <= b[3] + 3 and b[0] - 3 <= l["top"] and l["bottom"] <= b[1] + 3 for b in boxes)
            lines = [l for l in page.extract_text_lines() if l["text"].strip() and not inside(l)]
            items = _paragraphs(lines)
            items += [(b[0], {"type": "table", "title": None, "header": [], "rows": b[4], "bbox": _box([b[2], b[0], b[3], b[1]]),
                              "cells": b[5], "source": f"camelot {b[6]}", "diffs": cell_diffs(b[4], b[5], page)}) for b in boxes]
            out[pno] = [b for _, b in sorted(items, key=lambda x: x[0])]
    return out


# ---------- page image ----------
class _Grid(HTMLParser):
    """HTML tables → grids (a spanned cell's text in its top-left cell, the rest empty)."""

    def __init__(self):
        super().__init__()
        self.tables, self.t, self.cell = [], None, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self.t = {"rows": 0, "taken": {}}
        elif tag == "tr" and self.t is not None:
            self.t["rows"] += 1
        elif tag in ("td", "th") and self.t is not None and self.t["rows"]:
            self.cell = {"text": "", "rs": int(a.get("rowspan") or 1), "cs": int(a.get("colspan") or 1)}

    def handle_data(self, d):
        if self.cell is not None:
            self.cell["text"] += d

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.cell is not None:
            t, r, col = self.t, self.t["rows"] - 1, 0
            while (r, col) in t["taken"]:
                col += 1
            for dr in range(self.cell["rs"]):
                for dc in range(self.cell["cs"]):
                    t["taken"][(r + dr, col + dc)] = self.cell["text"].strip() if dr == dc == 0 else ""
            self.cell = None
        elif tag == "table" and self.t is not None:
            keys = self.t["taken"]
            n, w = max([r for r, _ in keys] + [-1]) + 1, max([c for _, c in keys] + [-1]) + 1
            self.tables.append([[keys.get((r, c), "") for c in range(w)] for r in range(n)])
            self.t = None


def html_rows(html: str) -> list[list[str]]:
    """The cells of the first table in an HTML string; markup cut off before its end keeps what was read."""
    g = _Grid()
    g.feed(html)
    if g.cell is not None:
        g.handle_endtag("td")
    if g.t is not None:
        g.handle_endtag("table")
    return g.tables[0] if g.tables else []


KIND = {"doc_title": "heading", "paragraph_title": "heading", "title": "heading", "header": "header",
        "footer": "footer", "page_number": "footer", "page_footnote": "note"}


def _parts(b: dict) -> list[dict]:
    c = b.get("content")
    return c if isinstance(c, list) else [{"type": "text", "content": c or ""}]


def _flat(c) -> str:
    """A part's content: a text, or (in captions and footnotes) a list of parts holding texts."""
    if isinstance(c, list):
        return "\n".join(filter(None, (_flat(x.get("content") if isinstance(x, dict) else x) for x in c)))
    return "" if c is None else str(c)


def mineru_blocks(page: dict) -> list[dict]:
    """A page of MinerU's middle_json as blocks."""
    out = []
    for b in sorted(page.get("blocks") or [], key=lambda b: b.get("index", 0)):
        parts = _parts(b)
        if b["type"] == "table":
            body = next((p for p in parts if p.get("type") == "table_body"), None)
            cap = " ".join(_flat(p.get("content")) for p in parts if p.get("type") == "table_caption").strip()
            out.append({"type": "table", "title": cap or None, "header": [], "rows": html_rows(_flat(body.get("content"))) if body else []})
            out += [{"type": "note", "title": None, "text": _flat(p.get("content"))} for p in parts if p.get("type") == "table_footnote" and p.get("content")]
        elif b["type"] == "image":
            out += [{"type": "note", "title": None, "text": _flat(p.get("content"))} for p in parts
                    if p.get("type") in ("image_caption", "image_footnote") and p.get("content")]
        else:
            text = "\n".join(_flat(p.get("content")) for p in parts).strip()
            if text:
                out.append({"type": KIND.get(b["type"], "text"), "title": None, "text": text})
    return out


def read_image_pages(pdf: Path, pages: list[int]) -> dict[int, list[dict]]:
    """Blocks of each page from its image, by MinerU on this machine (never its remote service; no telemetry)."""
    env = {**os.environ, "MINERU_TELEMETRY_DISABLED": "1"}
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([MINERU, "parse", str(pdf), "-o", tmp, "--tier", MINERU_TIER, "--ocr-mode", "ocr", "-f", "zip"],
                           capture_output=True, text=True, env=env)
        z = next(Path(tmp).glob("*.zip"), None)
        if r.returncode != 0 or z is None:
            raise RuntimeError(f"MinerU: {(r.stderr or r.stdout).strip()[-300:]}")
        with zipfile.ZipFile(z) as f:
            mid = json.loads(f.read("middle_json.json"))
    by_page = {p["page_idx"] + 1: p for p in mid.get("pages") or []}
    return {pno: mineru_blocks(by_page.get(pno, {})) for pno in pages}


# ---------- one file ----------
def render(pdf: Path, out: Path) -> int:
    try:
        doc = pdfium.PdfDocument(str(pdf))
    except pdfium.PdfiumError as e:
        if "password" in str(e).lower():
            raise PdfError("File PDF có mật khẩu. Mở khoá file rồi tải lên lại.") from e
        raise PdfError(f"Không mở được file PDF ({str(e)[:200]}).") from e
    out.mkdir(parents=True, exist_ok=True)
    for i in range(len(doc)):
        doc[i].render(scale=DPI / 72).to_pil().save(out / f"p{i + 1}.png")
    return len(doc)


def read_pdf(pdf: Path, out: Path, domain: str | None = "sales") -> dict:
    out.mkdir(parents=True, exist_ok=True)
    prog = out / "progress.json"
    step = lambda stage, done=0, total=0: prog.write_text(json.dumps({"stage": stage, "done": done, "total": total}), encoding="utf-8")
    res = {"format": FORMAT, "reader": "pages", "file": pdf.name, "dpi": DPI, "runs_asked": 1, "started": time.time(),
           "model": f"lớp chữ: Camelot + pdfplumber; ảnh: MinerU ({MINERU_TIER}, trên máy này)"}
    try:
        step("probe")
        res["pages"] = render(pdf, out / "pages")
        with pdfplumber.open(pdf) as doc:
            routes = [probe(p) for p in doc.pages]
        res["routes"] = [{"page": i + 1, **r} for i, r in enumerate(routes)]
        step("read", 0, res["pages"])
        text_pages = [i + 1 for i, r in enumerate(routes) if r["route"] in ("text", "both")]
        image_pages = [i + 1 for i, r in enumerate(routes) if r["route"] in ("image", "both")]
        t0 = time.time()
        text = read_text_pages(pdf, text_pages) if text_pages else {}
        t_text = (time.time() - t0) / max(1, len(text_pages))
        t0 = time.time()
        image = read_image_pages(pdf, image_pages) if image_pages else {}
        t_image = (time.time() - t0) / max(1, len(image_pages))
        step("check")
        reads = []
        for pno in range(1, res["pages"] + 1):
            srcs = [(TEXT_SOURCE, text[pno], t_text)] if pno in text else []
            srcs += [(IMAGE_SOURCE, image[pno], t_image)] if pno in image else []
            pg = check_reads(pno, [{"answer": json.dumps({"blocks": b}, ensure_ascii=False), "sec": round(s, 1)} for _, b, s in srcs], domain)
            for run, (name, _, _) in zip(pg["runs"], srcs):
                run["source"] = name
            if pg["runs"][pg["chosen"]].get("source") == TEXT_SOURCE:  # the cells pdfplumber reads otherwise than Camelot
                pg["diffs"] += [{"kind": "diff", "block": bi, "part": "rows", "row": d["row"], "col": d["col"],
                                 "a": d["camelot"], "b": d["pdfplumber"], "by": "Camelot và pdfplumber"}
                                for bi, bl in enumerate(text[pno]) for d in bl.get("diffs") or []]
            reads.append(pg)
        res["runs_asked"] = max(len(pg["runs"]) for pg in reads)
        res["page_reads"] = reads
        res["flagged"] = any(pg["checks"] or pg["diffs"] for pg in reads)
        res["status"] = "done"
    except PdfError as e:
        res.update(status="error", error=str(e))
    except Exception as e:  # a reader failed; said as it is
        res.update(status="error", error=f"{type(e).__name__}: {e}"[:500])
    res["finished"] = time.time()
    (out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    prog.unlink(missing_ok=True)
    return res


def main(args: list[str]) -> int:
    pdf = Path(args[0])
    out = Path(args[args.index("--out") + 1]) if "--out" in args else Path("out/pdf_pages") / pdf.stem
    domain = args[args.index("--domain") + 1] if "--domain" in args else "sales"
    r = read_pdf(pdf, out, domain)
    print(json.dumps({k: r.get(k) for k in ("status", "error", "pages", "flagged")}, ensure_ascii=False))
    return 0 if r["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
