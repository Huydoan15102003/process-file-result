"""Gather what every reader tried on the dev PDFs read, per file and page, in the page_blocks shape the /pdf
screen shows, with the same checks run on each and the scores the scorers gave (dev numbers: these files
were looked at). One file per PDF: out/ui/readers/<pdf name>.json; the screen shows one tab per reader.

Readers whose output is markdown (HTML or pipe tables) are cut into blocks here; the ones with blocks or cell
grids keep them. Nothing is read again except the text layer (Camelot + pdfplumber, pdfplumber alone), which
takes a second.

    .venv/bin/python -m bench.collect_readers
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ingest.pdf_pages import html_rows, mineru_blocks, read_text_pages
from ingest.pdf_reader import read_pdf as plumber_read
from ingest.vlm_pdf import check_reads

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "out" / "ui" / "readers"
SETS = {"est10": Path.home() / "Downloads/estimate10_src", "pdf23": Path.home() / "Downloads/data_test_doc_file/02_PDF"}

# What the screen says about each reader: what it reads, the model, GPU and time measured on the dev files
# (machine 44, RTX 5060 Ti; Qwen and Gemma on Vast), the licence, and where it stands.
READERS = [
    ("camelot", "Camelot + pdfplumber", "lớp chữ", "Camelot 2.0 (auto) tìm bảng, pdfplumber đọc chữ ngoài bảng", "0 GB", "khoảng 1 giây/file", "MIT", "Đang dùng cho trang có lớp chữ"),
    ("plumber", "pdfplumber", "lớp chữ", "bộ đọc cũ ingest/pdf_reader.py (bảng từ đường kẻ)", "0 GB", "dưới 1 giây/file", "MIT", "Loại: dựng bảng kém Camelot"),
    ("docling", "Docling", "lớp chữ", "Docling 2.148, tắt OCR, TableFormer dựng bảng", "có dùng", "khoảng 1,7 giây/file", "MIT", "Loại: tách nhóm tổng kém"),
    ("mineru", "MinerU", "ảnh", "MinerU 4.1.7 standard (model nhỏ + VLM 1.2B)", "3,2 GB", "khoảng 3–6 giây/trang", "Apache + điều khoản (dùng nội bộ được)", "Đang dùng cho trang scan"),
    ("paddle_vl", "PaddleOCR-VL", "ảnh", "PaddleOCR-VL 1.6 (0.9B), backend mặc định", "12,7 GB", "khoảng 11 giây/trang", "Apache", "Loại: vượt giới hạn GPU"),
    ("ppst", "PP-Structure", "ảnh", "PP-StructureV3, bộ nhận dạng PP-OCRv6", "6,8 GB", "khoảng 1,5 giây/trang", "Apache", "Loại: mất bảng, chữ Trung giản thể"),
    ("yomitoku", "YomiToku", "ảnh", "YomiToku 0.15.1 (model chuẩn)", "2,6 GB", "khoảng 0,7 giây/trang", "CC BY-NC-SA (phải mua)", "Loại: license"),
    ("hunyuan", "HunyuanOCR", "ảnh", "HunyuanOCR v1.0, prompt và cấu hình của LocalAI", "6,8 GB", "khoảng 14 giây/trang", "điều khoản riêng của Tencent", "Loại: cấu trúc kém, trang dày bị cắt"),
    ("localai", "LocalAI", "ảnh", "LocalAI đọc PDF (HunyuanOCR, chụp trang bằng poppler)", "6,5 GB", "–", "–", "Mốc so sánh: hệ thống đang có"),
    ("qwen27b", "Qwen 27B", "ảnh", "Qwen3.6-27B FP8 đọc ảnh trang", "khoảng 28 GB", "vài phút/trang", "Apache", "Loại: vượt giới hạn GPU"),
    ("gemma31b", "Gemma 31B", "ảnh", "Gemma 4 31B QAT w4a16 đọc ảnh trang", "khoảng 17 GB", "vài phút/trang", "Apache", "Loại: vượt giới hạn GPU"),
]
# score.json of each reader (bench scorers: numbers, rows, total groups against the file's own truth)
SCORES = {"camelot": "out/textlayer/camelot_auto", "plumber": "out/textlayer/plumber", "docling": "out/textlayer/docling",
          "mineru": "out/mineru/mineru_std_ocr", "paddle_vl": "out/paddle/vl16_r1", "ppst": "out/paddle/ppst_v6_r1",
          "yomitoku": "out/yomitoku/std_r1", "hunyuan": "out/hunyuan/r1"}


# ---------- markdown → blocks ----------
def md_blocks(md: str) -> list[dict]:
    """Markdown as a reader wrote it → blocks: headings, paragraphs, tables (HTML, pipe, or ' | ' rows)."""
    tables = []

    def keep(m):
        tables.append(html_rows(m.group(0)))
        return f"\n\x00T{len(tables) - 1}\x00\n"
    md = re.sub(r"<table.*?(</table>|$)", keep, md or "", flags=re.S)
    md = re.sub(r"</?(div|html|body|center)[^>]*>|!\[[^\]]*\]\([^)]*\)", "", md)
    out, para, rows = [], [], []

    def flush():
        nonlocal para, rows
        if para:
            out.append({"type": "text", "title": None, "text": "\n".join(para)})
        if rows:
            out.append({"type": "table", "title": None, "header": [], "rows": rows})
        para, rows = [], []
    for line in md.splitlines():
        s = line.strip()
        m = re.fullmatch(r"\x00T(\d+)\x00", s)
        if m:
            flush()
            if tables[int(m[1])]:
                out.append({"type": "table", "title": None, "header": [], "rows": tables[int(m[1])]})
            continue
        if s.startswith("|") or s.count(" | ") >= 1:
            if para:
                out.append({"type": "text", "title": None, "text": "\n".join(para)})
                para = []
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
                rows.append(cells)
            continue
        if rows:
            flush()
        if not s:
            flush()
        elif s.startswith("#"):
            flush()
            out.append({"type": "heading", "title": None, "text": s.lstrip("#").strip()})
        else:
            para.append(s)
    flush()
    return out


# ---------- each reader: {page: blocks} for one PDF ----------
def page_dirs(base: Path, stem: str) -> dict[int, Path]:
    out = {}
    for d in base.glob(f"{stem}_p*"):
        m = re.fullmatch(rf"{re.escape(stem)}_p(\d+)", d.name)
        if m:
            out[int(m[1])] = d
    return out


def md_pages(base: Path, stem: str, pattern: str = "*.md") -> dict[int, list[dict]]:
    return {p: md_blocks(next(d.glob(pattern)).read_text(encoding="utf-8")) for p, d in page_dirs(base, stem).items() if next(d.glob(pattern), None)}


def camelot(pdf, set_, stem, pages):
    import pdfplumber
    with pdfplumber.open(pdf) as doc:
        text = [i + 1 for i, p in enumerate(doc.pages) if any(c["text"].strip() for c in p.chars)]
    return read_text_pages(pdf, text) if text else {}


def plumber(pdf, set_, stem, pages):
    doc, out = plumber_read(pdf), {}
    for b in doc.blocks:
        pg = b.source.get("page")
        if pg is None:
            continue
        if b.kind == "table":
            out.setdefault(pg, []).append({"type": "table", "title": None, "header": [], "rows": b.rows})
        else:
            out.setdefault(pg, []).append({"type": "heading" if b.kind == "heading" else "footer" if b.kind == "page_furniture" else "text", "title": None, "text": b.text})
    return out


def docling(pdf, set_, stem, pages):
    return {p: b for p, b in md_pages(ROOT / "out/textlayer/docling" / set_, stem, "page.md").items() if b}


def mineru(pdf, set_, stem, pages):
    f = ROOT / "out/mineru/mineru_std_ocr" / set_ / stem / "middle_json.json"
    if not f.exists():
        return None
    return {p["page_idx"] + 1: mineru_blocks(p) for p in json.loads(f.read_text(encoding="utf-8"))["pages"]}


def paddle_vl(pdf, set_, stem, pages):
    return md_pages(ROOT / "out/paddle/vl16_r1" / set_, stem) or None


def ppst(pdf, set_, stem, pages):
    return md_pages(ROOT / "out/paddle/ppst_v6_r1" / set_, stem) or None


def hunyuan(pdf, set_, stem, pages):
    return md_pages(ROOT / "out/hunyuan/r1" / set_, stem, "page.md") or None


def yomitoku(pdf, set_, stem, pages):
    out = {}
    for f in (ROOT / "out/yomitoku/std_r1" / set_ / "json").glob(f"{set_}_{stem}_p*.json"):
        m = re.fullmatch(rf"{re.escape(set_)}_{re.escape(stem)}_p(\d+)\.json", f.name)
        if not m:
            continue
        d, items = json.loads(f.read_text(encoding="utf-8")), []
        for p in d["paragraphs"]:
            kind = {"section_headings": "heading", "page_header": "header", "page_footer": "footer"}.get(p.get("role") or "", "text")
            items.append((p.get("order") or 0, {"type": kind, "title": None, "text": p["contents"]}))
        for t in d["tables"]:
            g = [[""] * t["n_col"] for _ in range(t["n_row"])]
            for c in t["cells"]:
                g[c["row"] - 1][c["col"] - 1] = c["contents"].replace("\n", " ")
            items.append((t.get("order") or 0, {"type": "table", "title": None, "header": [], "rows": g}))
        for fg in d["figures"]:  # what YomiToku saw inside a picture (a whole page taken as one, at times)
            for p in fg.get("paragraphs") or []:
                items.append((fg.get("order") or 0, {"type": "note", "title": None, "text": p["contents"]}))
        out[int(m[1])] = [b for _, b in sorted(items, key=lambda x: x[0])]
    return out or None


def page_blocks_run(folder: str):
    def load(pdf, set_, stem, pages):
        f = ROOT / folder / stem.strip() / "result.json"
        if set_ != "est10" or not f.exists():
            return None
        r = json.loads(f.read_text(encoding="utf-8"))
        return {pg["page"]: (pg["runs"][pg["chosen"]]["data"] or {}).get("blocks", []) for pg in r.get("page_reads") or []}
    return load


def qwen27b(pdf, set_, stem, pages):
    got = page_blocks_run("out/models/qwen36_r1")(pdf, set_, stem, pages)
    if got:
        return got
    f = ROOT / "out/vlm_test/qwen" / f"{stem}.transcribe.json"
    if not f.exists():
        return None
    d = json.loads(f.read_text(encoding="utf-8"))
    if "pages" in d:
        return {i + 1: md_blocks(p.get("answer") or "") for i, p in enumerate(d["pages"])}
    return {1: md_blocks(d.get("answer") or "")}


def localai(pdf, set_, stem, pages, key=None):
    lai = ROOT / "out/localai_test"
    cands = [ROOT / "out/est10/ocr" / f"{key}.localai.md"] if key else []
    cands += [lai / "est" / f"{stem}.localai.md", lai / "hard" / f"{stem}.localai.md", lai / "chat" / f"{stem}.pdf.md"]
    f = next((c for c in cands if c.exists()), None)
    return {1: md_blocks(f.read_text(encoding="utf-8"))} if f else None  # one text for the whole file


LOAD = {"camelot": camelot, "plumber": plumber, "docling": docling, "mineru": mineru, "paddle_vl": paddle_vl, "ppst": ppst,
        "yomitoku": yomitoku, "hunyuan": hunyuan, "localai": localai, "qwen27b": qwen27b, "gemma31b": page_blocks_run("out/models/gemma4_31b_qat_r1")}


def score(rid: str, key: str, stem: str = "") -> dict | None:
    """The reader's score for this file from its score.json (Qwen and LocalAI: the baselines in any of them;
    Gemma: bench.score_page_blocks, the read shown, pages added up)."""
    if rid == "gemma31b":
        f = ROOT / "out/models/gemma4_31b_qat_r1/score.json"
        reads = [x for x in json.loads(f.read_text(encoding="utf-8"))["files"].get(stem.strip(), []) if x.get("chosen")] if f.exists() else []
        add = lambda k: "/".join(str(sum(int(x[k].split("/")[i]) for x in reads)) for i in (0, 1))
        return {"numbers": add("numbers"), "rows": add("rows")} if reads else None
    folder, field = (SCORES.get(rid), "reader") if rid in SCORES else ("out/yomitoku/std_r1", {"qwen27b": "qwen27b", "localai": "localai_ocr"}.get(rid))
    f = ROOT / folder / "score.json" if folder and field else None
    if not f or not f.exists():
        return None
    r = (json.loads(f.read_text(encoding="utf-8"))["files"].get(key) or {}).get(field)
    return {k: r[k] for k in ("numbers", "rows", "groups_in_one_row") if isinstance(r, dict) and k in r} or None


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for set_, src in SETS.items():
        for i, pdf in enumerate(sorted(src.rglob("*.pdf")), 1):
            if pdf.name == "h10_password.pdf":
                continue
            stem, key = pdf.stem, (f"E{i:02d}" if set_ == "est10" else pdf.stem)
            import pypdfium2 as pdfium
            pages = len(pdfium.PdfDocument(str(pdf)))
            readers = []
            for rid, name, kind, model, gpu, speed, lic, verdict in READERS:
                try:
                    got = localai(pdf, set_, stem, pages, key if set_ == "est10" else None) if rid == "localai" else LOAD[rid](pdf, set_, stem, pages)
                except Exception as e:  # a reader's output that cannot be taken in: said on the screen
                    got, note = None, f"{type(e).__name__}: {e}"[:200]
                else:
                    note = None
                reads = None
                if got is not None:
                    reads = [check_reads(p, [{"answer": json.dumps({"blocks": got.get(p, [])}, ensure_ascii=False)}], "sales") for p in range(1, pages + 1)]
                    for pg in reads:
                        pg["runs"][0].pop("answer", None)
                    if rid == "localai" and pages > 1:
                        note = "LocalAI trả về một văn bản cho cả file, không chia trang: tất cả nằm ở trang 1."
                    if kind == "lớp chữ" and not got:
                        note = "File không có lớp chữ (scan): các công cụ đọc lớp chữ không đọc được."
                readers.append({"id": rid, "name": name, "kind": kind, "model": model, "gpu": gpu, "speed": speed, "license": lic,
                                "verdict": verdict, "score": score(rid, key, stem),"note": note or ("Chưa chạy trên file này." if reads is None else None),
                                "page_reads": reads})
            (OUT / f"{pdf.name}.json").write_text(json.dumps({"file": pdf.name, "pages": pages, "readers": readers}, ensure_ascii=False), encoding="utf-8")
            print(pdf.name, " ".join(f"{r['id']}:{'✓' if r['page_reads'] else '–'}" for r in readers), flush=True)


if __name__ == "__main__":
    main()
