"""D6: run the PDF text-layer readers on the native PDFs of data/excel_fake/pdf (index.json → triplets), and keep
what they return.

    .venv/bin/python -m bench.run_d6_tools [tool ...]
        -> out/d6_tools/<tool>/<sub>/<file>.json       the shape below, for scoring and drawing
        -> out/d6_tools/<tool>/<sub>/<file>.raw.json   what the tool itself returns (its own names and coordinates)

The scoring shape, the same for every tool:
    {"tool", "version", "file", "_seconds", "pages": [{"page", "width", "height", "text", "words", "tables"}]}
    text    the page's text as the tool writes it out
    words   [{"text", "bbox": [x0, top, x1, bottom]}]: the smallest piece of text the tool gives a box for
            (a text run, a word or a layout item: named in "unit")
    tables  [{"bbox", "rows": [[cell text]], "cells": [[bbox or None]]}]: as the tool cuts them; Camelot adds
            "edges": [[[left, right, top, bottom]]], the sides of each cell that are ruling lines
Boxes are in PDF points with the origin at the top left of the page (tools that count from the bottom left are
turned over with the page height). The raw file keeps the tool's own coordinates.

Tools (the 4 kept after the first D6 measurement, 2026-11-30; pdftotext, pypdf, Camelot lattice / stream and
Camelot auto + split_text were measured and dropped: reports/d6_bao_cao.md. They stay in REFERENCE, run only when
named, so the report compares every reader on the same files)
    pypdfium2   pypdfium2 (Apache/BSD, PDFium), in place of PyMuPDF (AGPL, not allowed): the text and the text runs
                PDFium boxes (count_rects / get_rect). Raw: the same runs, bottom-left origin
    pdfplumber  pdfplumber (MIT): extract_text, extract_words, find_tables. Raw: words (with font and size), the
                ruling lines and rectangles of the page, and every table's box, cell boxes and rows
    camelot     Camelot (MIT), set up by page kind as ingest/pdf_pages uses it (camelot_tables): flavor "auto" picks
                per page (ruled page: lattice; other: network), a ruled page read again with its text cut at the
                cell lines. Raw: every table's flavor, box, parsing report, rows and cells (box,
                borders, spans), bottom-left origin
    docling     Docling (MIT, ~/venvs/xl_docling, CPU): layout items and TableFormer tables; OCR off (the page
                text is in the text layer; reading the page image is D7). Raw: DoclingDocument.export_to_dict()
    pdf_pages   the current reader, ingest/pdf_pages.py, text-layer part (Camelot auto + pdfplumber lines outside
                the tables): a combination of two of the tools above, keeping where every table, cell and text
                line is. Raw: the page routes it chooses and the blocks of every page. MinerU (the image part) is not run; the pages it would read are in "routes"

Each file runs in its own process with an 8 GB memory cap and a 600 s limit.
"""

from __future__ import annotations

import json
import os
import resource
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "excel_fake" / "pdf"
OUT = ROOT / "out" / "d6_tools"
DOCLING = Path.home() / "venvs" / "xl_docling"


def files() -> list[Path]:
    return [ROOT / t["native_pdf"] for t in json.loads((PDF / "index.json").read_text(encoding="utf-8"))["triplets"]]


def sizes(p: Path) -> list[tuple[float, float]]:
    import pypdfium2 as pdfium
    doc = pdfium.PdfDocument(str(p))
    return [tuple(round(v, 2) for v in doc[i].get_size()) for i in range(len(doc))]


def blank(p: Path) -> list[dict]:
    return [{"page": i + 1, "width": w, "height": h, "text": None, "words": [], "tables": []}
            for i, (w, h) in enumerate(sizes(p))]


def r2(xs) -> list[float]:
    return [round(float(x), 2) for x in xs]


def t_pypdfium2(p: Path) -> tuple[dict, dict]:
    import pypdfium2 as pdfium
    pages, raw = blank(p), []
    doc = pdfium.PdfDocument(str(p))
    for pg in pages:
        tp = doc[pg["page"] - 1].get_textpage()
        pg["text"] = tp.get_text_bounded()
        h, runs = pg["height"], []
        for i in range(tp.count_rects()):
            l, b, r, t = tp.get_rect(i)
            text = tp.get_text_bounded(l, b, r, t)
            runs.append({"left": round(l, 2), "bottom": round(b, 2), "right": round(r, 2), "top": round(t, 2), "text": text})
            pg["words"].append({"text": text, "bbox": r2([l, h - t, r, h - b])})
        raw.append({"page": pg["page"], "size": [pg["width"], pg["height"]], "n_chars": tp.count_chars(),
                    "text": pg["text"], "rects": runs})
    return {"version": metadata.version("pypdfium2"), "unit": "text run", "pages": pages}, {"pages": raw}


def t_pdfplumber(p: Path) -> tuple[dict, dict]:
    import pdfplumber
    pages, raw = blank(p), []
    keep = ("x0", "top", "x1", "bottom", "width", "height", "stroking_color", "non_stroking_color", "linewidth")
    with pdfplumber.open(p) as doc:
        for pg, page in zip(pages, doc.pages):
            pg["text"] = page.extract_text()
            words = page.extract_words(extra_attrs=["fontname", "size"])
            pg["words"] = [{"text": w["text"], "bbox": r2([w["x0"], w["top"], w["x1"], w["bottom"]])} for w in words]
            rt = []
            for t in page.find_tables():
                rows = t.extract()
                cells = [[r2(c) if c else None for c in row.cells] for row in t.rows]
                pg["tables"].append({"bbox": r2(t.bbox), "rows": rows, "cells": cells})
                rt.append({"bbox": r2(t.bbox), "cells": [r2(c) for c in t.cells], "rows": rows})
            raw.append({"page": pg["page"], "width": page.width, "height": page.height, "words": words,
                        "lines": [{k: x.get(k) for k in keep} for x in page.lines],
                        "rects": [{k: x.get(k) for k in keep} for x in page.rects], "tables": rt})
    return {"version": metadata.version("pdfplumber"), "unit": "word", "pages": pages}, {"pages": raw}


def t_camelot(p: Path) -> tuple[dict, dict]:
    from ingest.pdf_pages import camelot_tables
    pages, raw = blank(p), []
    found = camelot_tables(p, [pg["page"] for pg in pages])
    for t in [t for n in sorted(found) for t in found[n]]:
        pg = pages[int(t.page) - 1]
        h = pg["height"]
        x1, y1, x2, y2 = t._bbox  # origin at the bottom left
        rows = [[str(c) for c in r] for r in t.df.values.tolist()]
        pg["tables"].append({"bbox": r2([x1, h - y2, x2, h - y1]), "rows": rows,
                             "cells": [[r2([c.x1, h - c.y2, c.x2, h - c.y1]) for c in row] for row in t.cells],
                             "edges": [[[c.left, c.right, c.top, c.bottom] for c in row] for row in t.cells]})
        raw.append({"page": int(t.page), "flavor": t.flavor, "bbox": r2(t._bbox), "shape": list(t.shape),
                    "parsing_report": t.parsing_report, "rows": rows,
                    "cells": [[{"x1": round(c.x1, 2), "y1": round(c.y1, 2), "x2": round(c.x2, 2), "y2": round(c.y2, 2),
                                "left": c.left, "right": c.right, "top": c.top, "bottom": c.bottom,
                                "hspan": c.hspan, "vspan": c.vspan, "text": c.text} for c in row] for row in t.cells]})
    return ({"version": metadata.version("camelot-py"), "unit": None, "flavor": "auto, set up by page kind (ingest.pdf_pages.camelot_tables)",
             "pages": pages},
            {"origin": "bottom-left", "tables": raw})


def t_docling(p: Path) -> tuple[dict, dict]:
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    from docling_core.types.doc import TableItem
    opts = PdfPipelineOptions(do_ocr=False, do_table_structure=True)
    doc = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)}).convert(str(p)).document
    pages = blank(p)
    for pg in pages:
        pg["text"] = doc.export_to_markdown(page_no=pg["page"])

    def box(b, h):
        b = b.to_top_left_origin(page_height=h)
        return r2([b.l, b.t, b.r, b.b])

    for item, _ in doc.iterate_items():
        for prov in getattr(item, "prov", None) or []:
            pg = pages[prov.page_no - 1]
            if isinstance(item, TableItem):
                g = item.data.grid
                pg["tables"].append({"bbox": box(prov.bbox, pg["height"]), "rows": [[c.text for c in row] for row in g],
                                     "cells": [[box(c.bbox, pg["height"]) if c.bbox else None for c in row] for row in g]})
            elif getattr(item, "text", None):
                pg["words"].append({"text": item.text, "bbox": box(prov.bbox, pg["height"]), "label": str(item.label)})
    return {"version": metadata.version("docling"), "unit": "layout item", "pages": pages}, doc.export_to_dict()


def t_pdf_pages(p: Path) -> tuple[dict, dict]:
    import pdfplumber
    from ingest.pdf_pages import probe, read_text_pages
    with pdfplumber.open(p) as doc:
        routes = [{"page": i + 1, **probe(pg)} for i, pg in enumerate(doc.pages)]
    text = [r["page"] for r in routes if r["route"] in ("text", "both")]
    blocks = read_text_pages(p, text) if text else {}
    pages = blank(p)
    for pg in pages:
        bl = blocks.get(pg["page"], [])
        pg["text"] = "\n".join(b["text"] if b["type"] == "text" else "\n".join(" | ".join(r) for r in b["rows"]) for b in bl)
        pg["tables"] = [{"bbox": b["bbox"], "rows": b["rows"], "cells": [[c["bbox"] for c in row] for row in b["cells"]],
                         "edges": [[c["edges"] for c in row] for row in b["cells"]]} for b in bl if b["type"] == "table"]
        pg["words"] = [{"text": ln["text"], "bbox": ln["bbox"]} for b in bl if b["type"] == "text" for ln in b["lines"]]
    return ({"version": "ingest/pdf_pages.py (text-layer part)", "unit": "line outside tables", "pages": pages},
            {"routes": routes, "pages": [{"page": k, "blocks": v} for k, v in sorted(blocks.items())]})


TOOLS = {"pypdfium2": t_pypdfium2, "pdfplumber": t_pdfplumber, "camelot": t_camelot, "docling": t_docling,
         "pdf_pages": t_pdf_pages}


# Measured in the first round and dropped; kept only so the report compares every reader on the same files. Not run
# by default, not on the /days page. No raw file: what they return is the scoring shape already.
def t_pdftotext(p: Path) -> tuple[dict, None]:
    import xml.etree.ElementTree as ET
    pages = blank(p)
    text = subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout
    for pg, t in zip(pages, text.split("\f")):
        pg["text"] = t
    x = subprocess.run(["pdftotext", "-bbox-layout", str(p), "-"], capture_output=True, text=True, check=True).stdout
    ns = "{http://www.w3.org/1999/xhtml}"
    for pg, page in zip(pages, ET.fromstring(x).iter(ns + "page")):
        pg["words"] = [{"text": w.text or "", "bbox": r2([w.get("xMin"), w.get("yMin"), w.get("xMax"), w.get("yMax")])}
                       for w in page.iter(ns + "word")]
    return {"version": subprocess.run(["pdftotext", "-v"], capture_output=True, text=True).stderr.split("\n")[0],
            "unit": "word", "pages": pages}, None


def t_pypdf(p: Path) -> tuple[dict, None]:
    from pypdf import PdfReader
    pages = blank(p)
    for pg, page in zip(pages, PdfReader(str(p)).pages):
        pg["text"] = page.extract_text()
    return {"version": metadata.version("pypdf"), "unit": None, "pages": pages}, None


def _camelot_ref(p: Path, flavor: str, **kw) -> tuple[dict, None]:
    import camelot
    pages = blank(p)
    for t in camelot.read_pdf(str(p), pages="all", flavor=flavor, **kw):
        pg = pages[int(t.page) - 1]
        h = pg["height"]
        x1, y1, x2, y2 = t._bbox
        pg["tables"].append({"bbox": r2([x1, h - y2, x2, h - y1]), "rows": [[str(c) for c in r] for r in t.df.values.tolist()],
                             "cells": [[r2([c.x1, h - c.y2, c.x2, h - c.y1]) for c in row] for row in t.cells]})
    return {"version": metadata.version("camelot-py"), "unit": None, "flavor": flavor, "options": kw, "pages": pages}, None


REFERENCE = {"pdftotext": t_pdftotext, "pypdf": t_pypdf, "camelot_auto": lambda p: _camelot_ref(p, "auto"),
             "camelot_lattice": lambda p: _camelot_ref(p, "lattice"), "camelot_stream": lambda p: _camelot_ref(p, "stream"),
             "camelot_auto_split": lambda p: _camelot_ref(p, "auto", split_text=True)}
ALL = {**TOOLS, **REFERENCE}


def target(tool: str, p: Path, raw: bool = False) -> Path:
    return OUT / tool / p.parent.name / f"{p.stem}{'.raw' if raw else ''}.json"


def one(tool: str, p: Path) -> None:
    """Child process: one tool on one PDF."""
    resource.setrlimit(resource.RLIMIT_AS, (8 << 30, 8 << 30))
    t0 = time.time()
    raw = None
    try:
        res, raw = ALL[tool](p)
    except Exception as e:  # noqa: BLE001 - the tool's own error is the result
        res = {"ERROR": f"{type(e).__name__}: {str(e)[:300]}"}
    res = {"tool": tool, "file": str(p.relative_to(ROOT)), **res, "_seconds": round(time.time() - t0, 3)}
    target(tool, p).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    if raw is not None:
        target(tool, p, True).write_text(json.dumps(raw, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def main() -> None:
    if len(sys.argv) == 4 and sys.argv[1] == "--one":
        return one(sys.argv[2], Path(sys.argv[3]).resolve())
    for tool in sys.argv[1:] or list(TOOLS):
        env = {**os.environ, "PYTHONPATH": str(DOCLING)} if tool == "docling" else None
        for p in files():
            target(tool, p).parent.mkdir(parents=True, exist_ok=True)
            try:
                subprocess.run([sys.executable, "-m", "bench.run_d6_tools", "--one", tool, str(p)], cwd=ROOT,
                               env=env, timeout=600)
            except subprocess.TimeoutExpired:
                target(tool, p).write_text(json.dumps({"tool": tool, "file": str(p.relative_to(ROOT)),
                                                       "ERROR": "timeout 600 s"}), encoding="utf-8")
            r = json.loads(target(tool, p).read_text(encoding="utf-8"))
            print(tool, p.parent.name, p.name, r.get("_seconds"), r.get("ERROR") or "", flush=True)


if __name__ == "__main__":
    main()
