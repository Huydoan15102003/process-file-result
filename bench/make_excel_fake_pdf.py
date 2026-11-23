"""PDF side of the fake Excel test set (plan phases 3-4: D6, D7, D8, D9).

D6  native PDF: every workbook data/excel_fake/**/<name>.xlsx that has <name>.json next to it is exported
    with LibreOffice (print areas respected, hidden sheets / rows / columns not printed, formulas recalculated
    like the --check of bench/make_excel_fake.py). <name>.pdf.json says, from the workbook's expected JSON,
    which texts the PDF must contain (cell display text, text boxes), what is printed only as pixels (images)
    and what must NOT be in the PDF, by reason (formula, hidden_sheet, hidden_row_col, outside_print_area,
    comment, validation, hyperlink_target, named_range, sheet_name). The PDF is then checked with pdftotext:
    each present text must be found, each checkable absent text must not; every result is written down.
D7  simulated scans: each native PDF page rendered with pdftoppm and degraded (skew, blur, noise, contrast,
    uneven light, fold shadow, JPEG) at 3 fixed severities into image-only PDFs. Deterministic: the seed and
    every parameter drawn are recorded. These are SIMULATED, not printed and scanned.
D8  index.json: per workbook the triplet xlsx / native PDF / scans with their expected JSONs.
D9  d9_classify/: multi-page PDFs assembled from the above (native, scanned, mixed, table vs text, edge cases:
    large image on a native page, scanned page with a hidden text layer, rotated pages, blank pages) with
    per-page labels; labels come from construction and are checked against pdftotext / pdfimages.

Tools: LibreOffice (MPL), poppler utils (pdftotext, pdftoppm, pdfinfo, pdfimages; run as programs), Pillow,
numpy, pypdf (BSD). No PyMuPDF.

All data comes from the fake workbooks, so the whole set is dev (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_pdf [data/excel_fake] [--jobs 6]
Output: <src>/pdf/ (rebuilt from scratch at each run; nothing else is written).
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, JpegImagePlugin  # noqa: F401  (JPEG writer for PDF)
from pypdf import PdfReader, PdfWriter, Transformation

from bench.make_excel_fake import FONT, RECALC_XCU, lo_58, show, shown_recalculated, soffice

SEED = 20261119
PDF_DIR = "pdf"
D9_DIR = "d9_classify"
CORE = "core"  # folder of the 16 main workbooks (also used for any workbook left at the top of the source folder)

# Fixed before any rendering, from what office scanners commonly produce; not tuned on any reader.
SEVERITIES = {
    "light": {"dpi": 300, "color": False, "skew_deg": (0.1, 0.5), "shift_px": 6, "contrast": 0.95, "paper": 248,
              "blur": 0.3, "noise": 3.0, "speckle": 0.0, "lighting": 0.0, "fold": 0.0, "jpeg_q": 85,
              "tint": (1.0, 1.0, 1.0)},
    "medium": {"dpi": 200, "color": True, "skew_deg": (0.8, 1.2), "shift_px": 10, "contrast": 0.85, "paper": 238,
               "blur": 0.8, "noise": 8.0, "speckle": 0.0005, "lighting": 0.08, "fold": 0.0, "jpeg_q": 60,
               "tint": (1.0, 0.985, 0.95)},
    "heavy": {"dpi": 200, "color": True, "skew_deg": (1.5, 2.5), "shift_px": 16, "contrast": 0.72, "paper": 228,
              "blur": 1.3, "noise": 14.0, "speckle": 0.002, "lighting": 0.25, "fold": 0.35, "jpeg_q": 35,
              "tint": (1.0, 0.97, 0.9)},
}
# content label of a page: share of characters in table cells vs running text; 2/3 = clear majority, fixed a priori
MAJORITY = 2 / 3
NOT_NUMERIC = ("text", "error", "bool", "image_in_cell", None)
MIN_CHECK_LEN = 2
# a business document read as PDF is rarely longer than this; larger exports (speed / memory test workbooks) are
# left out of the PDF set rather than rendered into thousands of scanned pages. Fixed a priori.
MAX_PAGES = 40
BUILT_AT = __import__("datetime").datetime.now().isoformat(timespec="minutes")  # absent texts shorter than this (after normalising) are too common to check

RECOMMENDED_REAL_SCAN = [  # (group, level, why) - the hardest layouts of each group
    ("Semi-structured", 4, "方眼紙, 2 bảng cạnh nhau cùng dòng, text box, logo ảnh: lỗi gộp khối dễ lộ nhất khi quét"),
    ("Semi-structured", 3, "ô gộp, 2 bảng xếp chồng có tiểu kế, số âm (giảm giá): dấu '-' và '¥' dễ mất khi quét"),
    ("Knowledge/Text", 4, "方眼紙 chữ dày, ảnh sơ đồ, text box: chữ nhỏ và chữ trong ảnh"),
    ("Structured", 4, "bảng rộng nhiều cột số, 2 bảng cạnh nhau, ô lỗi #N/A"),
    ("Mixed", 4, "5 loại nội dung trong 1 sheet, ảnh có chữ, text box"),
    ("Structured", 2, "ngày 和暦, số 0 ở đầu, nhiều trang: kiểm OCR số và ngày"),
]


# ---- helpers ------------------------------------------------------------------------------------------------------

def norm(s: str) -> str:
    """Compare form: NFKC (pdftotext may emit compatibility glyphs, e.g. Kangxi radicals), no whitespace."""
    return "".join(unicodedata.normalize("NFKC", s or "").split())


def col_num(col: str) -> int:
    n = 0
    for ch in col.upper():
        n = n * 26 + ord(ch) - 64
    return n


def rc(addr: str) -> tuple[int, int]:
    m = re.fullmatch(r"\$?([A-Za-z]{1,3})\$?(\d+)", addr.strip())
    if not m:
        raise ValueError(addr)
    return int(m.group(2)), col_num(m.group(1))


def parse_ranges(spec: str | None) -> list[tuple[int, int, int, int]] | None:
    if not spec:
        return None
    out = []
    for part in str(spec).split(","):
        part = part.split("!")[-1].strip()
        a, _, b = part.partition(":")
        r1, c1 = rc(a)
        r2, c2 = rc(b) if b else (r1, c1)
        out.append((min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)))
    return out


def inside(addr: str, ranges) -> bool:
    r, c = rc(addr)
    return any(r1 <= r <= r2 and c1 <= c <= c2 for r1, c1, r2, c2 in ranges)


def rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(p)


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, check=True, **kw)


def pdf_pages_text(pdf: Path, mode: str) -> list[str]:
    args = {"raw": ["-raw"], "default": [], "layout": ["-layout"]}[mode]
    txt = run(["pdftotext", *args, "-enc", "UTF-8", str(pdf), "-"]).stdout.decode("utf-8", "replace")
    pages = txt.split("\f")
    n = pdf_info(pdf)["pages"]
    return (pages + [""] * n)[:n]


def pdf_info(pdf: Path) -> dict:
    out = run(["pdfinfo", "-f", "1", "-l", "9999", str(pdf)]).stdout.decode("utf-8", "replace")
    n = int(re.search(r"^Pages:\s+(\d+)", out, re.M).group(1))
    sizes = [[float(w), float(h)] for w, h in re.findall(r"^Page\s+\d+ size:\s+([\d.]+) x ([\d.]+)", out, re.M)]
    rots = [int(r) for r in re.findall(r"^Page\s+\d+ rot:\s+(\d+)", out, re.M)]
    return {"pages": n, "sizes": sizes, "rotations": rots}


def image_coverage(pdf: Path) -> dict[int, float]:
    """Share of each page's area covered by image XObjects, from pdfimages -list (placement size = pixels / ppi)."""
    info = pdf_info(pdf)
    out = run(["pdfimages", "-list", str(pdf)]).stdout.decode("utf-8", "replace").splitlines()[2:]
    area: dict[int, float] = {}
    for line in out:
        f = line.split()
        if len(f) < 14 or f[2] != "image":
            continue
        page, w, h, xppi, yppi = int(f[0]), int(f[3]), int(f[4]), float(f[12]), float(f[13])
        if xppi > 0 and yppi > 0:
            area[page] = area.get(page, 0.0) + (w / xppi * 72) * (h / yppi * 72)
    cov = {}
    for i, (pw, ph) in enumerate(info["sizes"], 1):
        cov[i] = round(min(1.0, area.get(i, 0.0) / (pw * ph)), 3)
    return cov


# ---- discovery ----------------------------------------------------------------------------------------------------

def discover(src: Path) -> tuple[list[dict], list[dict]]:
    books, skipped = [], []
    for x in sorted(src.rglob("*")):
        if x.relative_to(src).parts[0] in (PDF_DIR, PDF_DIR + ".building") or not x.is_file():
            continue
        if x.suffix.lower() != ".xlsx":
            if x.suffix.lower() in (".xls", ".xlsm", ".xlsb", ".ods", ".csv") and x.with_name(x.name + ".json").exists():
                skipped.append({"xlsx": rel(x), "reason": f"định dạng {x.suffix} không thuộc phạm vi (chỉ xuất PDF từ "
                                                          ".xlsx; nội dung trùng bản .xlsx gốc)"})
            continue
        js = x.with_suffix(".json")  # <name>.json (core set) or <name>.xlsx.json (formats/)
        if not js.exists():
            js = x.with_name(x.name + ".json")
        if not js.exists():
            skipped.append({"xlsx": rel(x), "reason": "không có file đáp án .json cùng tên"})
            continue
        source = json.loads(js.read_text(encoding="utf-8")).get("source_file")
        if source:  # an .xlsx variant of another workbook (e.g. re-saved by LibreOffice): its PDF would repeat the source's
            skipped.append({"xlsx": rel(x), "reason": f"cùng nội dung với `{source}`, PDF đã có từ file đó"})
            continue
        sub = str(x.parent.relative_to(src)) if x.parent != src else CORE
        books.append({"xlsx": x, "json": js, "sub": sub, "stem": x.stem})
    return books, skipped


# ---- D6: native PDF and its expected content ---------------------------------------------------------------------

def make_profile(tmp: Path) -> Path:
    prof = tmp / "lo_profile"
    (prof / "user").mkdir(parents=True, exist_ok=True)
    (prof / "user" / "registrymodifications.xcu").write_text(RECALC_XCU)  # recalc always + ja-JP locale
    return prof


def export_pdf(xlsx: Path, dest: Path, prof: Path, tmp: Path) -> str | None:
    """LibreOffice -> PDF. Returns an error text or None."""
    work = tmp / "conv"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    src = work / "book.xlsx"  # ASCII path: LibreOffice here does not open paths with spaces / Japanese
    shutil.copy(xlsx, src)
    env = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
    try:
        subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{prof}", "--convert-to",
                        "pdf:calc_pdf_Export", "--outdir", str(work), str(src)],
                       env=env, capture_output=True, timeout=180, check=True)
    except subprocess.TimeoutExpired:
        return "LibreOffice quá thời gian (180 s) – có thể file cần mật khẩu hoặc hỏng"
    except subprocess.CalledProcessError as e:
        return f"LibreOffice lỗi: {e.stderr.decode('utf-8', 'replace')[-300:]}"
    out = work / "book.pdf"
    if not out.exists() or out.stat().st_size == 0:
        return "LibreOffice không tạo ra PDF"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(out, dest)
    return None


def content_kind(sheet: str, addr: str, exp: dict) -> tuple[str, str | None]:
    """table / text / other for a cell, from the workbook's own tables[] and regions[] (by construction)."""
    for t in exp.get("tables", []) or []:
        if t.get("sheet") == sheet and t.get("range") and inside(addr, parse_ranges(t["range"])):
            return ("text" if str(t.get("route", "")).startswith("RAG") else "table"), t.get("id")
    for r in exp.get("regions", []) or []:
        if r.get("sheet") == sheet and r.get("range"):
            try:
                ok = inside(addr, parse_ranges(r["range"]))
            except ValueError:
                continue
            if ok:
                route, kind = str(r.get("route", "")), str(r.get("kind", ""))
                if route.startswith("RAG"):
                    return "text", None
                if "table" in kind:
                    return "table", None
                return "other", None
    return "other", None


HF_CODE = re.compile(r'&[LCR]|&"[^"]*"|&\d+|&[A-Za-z]|&&')


def hf_fragments(code: str) -> list[str]:
    """Literal text of an Excel header / footer code (&P, &N, fonts ... removed)."""
    return [f.strip() for f in HF_CODE.split(code or "") if len(norm(f)) >= MIN_CHECK_LEN]


def lo_note(c: dict) -> str:
    if c.get("volatile"):
        return ("công thức phụ thuộc ngày / giờ (TODAY, NOW): PDF in giá trị tại lúc xuất PDF (`built_at`), "
                "khác giá trị Excel đã lưu")
    if c.get("number_format") == "built-in 58":
        return "định dạng ngày 58: LibreOffice thêm số 0 vào tháng/ngày, Excel (ja-JP) thì không"
    return "LibreOffice hiển thị khác Excel (định dạng hoặc hàm LibreOffice không hỗ trợ)" + \
        (f"; ghi chú của đáp án: {c['note']}" if c.get("note") else "")


def expected_for_pdf(exp: dict, lo_map: dict | None = None) -> dict:
    """What the LibreOffice PDF of this workbook must and must not contain, from the workbook's expected JSON.
    lo_map: every cell as LibreOffice shows it after recalculating (sheet -> addr -> text); where it differs from
    the text Excel shows, the PDF has LibreOffice's text and the item keeps Excel's as excel_display."""
    present, as_image = [], []
    absent = {k: [] for k in ("formula", "hidden_sheet", "hidden_row_col", "outside_print_area", "comment",
                              "validation", "hyperlink_target", "named_range", "sheet_name", "cell_image_not_rendered",
                              "libreoffice_blank", "covered_by_merge")}
    printed_sheets, charts, page_numbers = [], [], False
    for sh in exp["sheets"]:
        name = sh["name"]
        hidden_sheet = sh.get("state", "visible") != "visible"
        area = parse_ranges(sh.get("print_area"))
        hrows = set(sh.get("hidden_rows") or [])
        hcols = {col_num(c) for c in (sh.get("hidden_cols") or [])}
        if not hidden_sheet:
            printed_sheets.append(name)

        covered = []  # merged ranges: only the top-left cell is drawn
        for m in sh.get("merged", []) or []:
            try:
                covered.append(parse_ranges(m)[0])
            except ValueError:
                pass

        def where(addr: str) -> str | None:
            if hidden_sheet:
                return "hidden_sheet"
            r, c = rc(addr)
            if any(r1 <= r <= r2 and c1 <= c <= c2 and (r, c) != (r1, c1) for r1, c1, r2, c2 in covered):
                return "covered_by_merge"
            if r in hrows or c in hcols:
                return "hidden_row_col"
            if area and not inside(addr, area):
                return "outside_print_area"
            return None

        for c in sh.get("cells", []):
            addr = c["addr"]
            if c.get("formula"):
                absent["formula"].append({"sheet": name, "addr": addr, "text": c["formula"]})
            if c.get("covered_by_merge"):  # value stored under a merged range, not its top-left: Excel never shows it
                absent["covered_by_merge"].append({"sheet": name, "addr": addr, "text": show_stored(c),
                                                   "merged": c["covered_by_merge"]})
                continue
            excel_text = c.get("display_if_recalculated", c.get("display")) or ""
            text, note = excel_text, None
            lo_sheet = (lo_map or {}).get(name)
            if lo_sheet is not None:
                if lo_sheet.get(addr, "") != excel_text:
                    text, note = lo_sheet.get(addr, ""), lo_note(c)
            elif c.get("type") == "date" and c.get("number_format") == "built-in 58":
                text, note = lo_58(c["value"]), lo_note(c)
            if "display_if_recalculated" in c and note is None:
                note = "công thức không lưu kết quả: khi in, chương trình tính lại nên PDF có số"
            if text == "" and excel_text == "":
                continue
            item = {"sheet": name, "addr": addr, "text": text}
            if text != excel_text:
                item["excel_display"] = excel_text
            if note:
                item["note"] = note
            if c.get("volatile"):
                item["volatile"] = True
            if text == "":  # Excel shows something, LibreOffice nothing
                if not where(addr):
                    absent["libreoffice_blank"].append({**item, "text": excel_text})
                continue
            reason = where(addr)
            if reason:
                absent[reason].append(item)
                continue
            item["source"] = "cell"
            item["type"] = c.get("type")
            item["content"], item["table_id"] = content_kind(name, addr, exp)
            present.append(item)
            if c.get("hyperlink"):
                absent["hyperlink_target"].append({"sheet": name, "addr": addr, "text": c["hyperlink"]})
        for tb in sh.get("textboxes", []) or []:
            item = {"sheet": name, "addr": tb.get("anchor"), "text": tb["text"]}
            reason = where(tb["anchor"]) if tb.get("anchor") else ("hidden_sheet" if hidden_sheet else None)
            if reason:
                absent[reason].append(item)
            else:
                present.append({**item, "source": "textbox", "content": "text", "table_id": None})
        for im in sh.get("images", []) or []:
            item = {"sheet": name, "anchor": im.get("anchor"), "content": im.get("content")}
            reason = where(im["anchor"]) if im.get("anchor") else ("hidden_sheet" if hidden_sheet else None)
            if reason:
                absent[reason].append({"sheet": name, "addr": im.get("anchor"), "text": im.get("content"),
                                       "note": "ảnh"})
            else:
                as_image.append(item)
        for sp in sh.get("shapes", []) or []:
            if not sp.get("text"):
                continue
            item = {"sheet": name, "addr": sp.get("anchor"), "text": sp["text"]}
            reason = where(sp["anchor"]) if sp.get("anchor") else ("hidden_sheet" if hidden_sheet else None)
            if reason:
                absent[reason].append(item)
            else:
                present.append({**item, "source": "shape", "content": "text", "table_id": None})
        for ch in sh.get("charts", []) or []:
            item = {"sheet": name, "addr": ch.get("anchor"), "text": ch.get("title") or ""}
            reason = where(ch["anchor"]) if ch.get("anchor") else ("hidden_sheet" if hidden_sheet else None)
            if reason:
                if item["text"]:
                    absent[reason].append({**item, "note": "biểu đồ"})
                continue
            charts.append({"sheet": name, "anchor": ch.get("anchor"), "type": ch.get("type"), "title": ch.get("title")})
            if item["text"]:
                present.append({**item, "source": "chart_title", "content": "other", "table_id": None})
        for ci in sh.get("cell_images", []) or []:
            absent["cell_image_not_rendered"].append({
                "sheet": name, "addr": ci.get("addr"), "text": ci.get("content"),
                "note": "ảnh nằm trong ô (IMAGE / Place in cell): LibreOffice 26.2 không vẽ, PDF in giá trị lưu của ô"})
        if not hidden_sheet:
            ps = sh.get("page_setup") or {}
            for part in ("header", "footer"):
                hf = ps.get(part) or {}
                for frag in hf_fragments(hf.get("code", "")):
                    present.append({"sheet": name, "addr": None, "text": frag, "source": part, "content": "other",
                                    "table_id": None})
                if "&P" in (hf.get("code") or "") or "&N" in (hf.get("code") or ""):
                    page_numbers = True
        for cm in (sh.get("comments", []) or []) + (sh.get("threaded_comments", []) or []):
            t = cm.get("text") if isinstance(cm, dict) else str(cm)
            if t:
                absent["comment"].append({"sheet": name, "addr": cm.get("addr") if isinstance(cm, dict) else None,
                                          "text": t})
        for v in sh.get("validations", []) or []:
            for it in v.get("list", []) or []:
                absent["validation"].append({"sheet": name, "addr": v.get("range"), "text": str(it)})
        absent["sheet_name"].append({"sheet": name, "addr": None, "text": name})
    for n in exp.get("named_ranges", []) or []:
        nm = n.get("name") if isinstance(n, dict) else str(n)
        absent["named_range"].append({"sheet": None, "addr": None, "text": nm})
    return {"printed_sheets": printed_sheets, "present": present, "printed_as_image": as_image,
            "printed_charts": charts, "page_numbers_printed": page_numbers, "absent_in_pdf": absent}


def find_text(t: str, pages_by_mode: dict[str, list[str]]) -> tuple[str, list[int]]:
    """Where a text is in the PDF: (how, pages). how = exact | lines | split_pages | missing."""
    n = norm(t)
    hit = sorted({i + 1 for mode in pages_by_mode.values() for i, p in enumerate(mode) if n in p})
    if hit:
        return "exact", hit
    lines = [norm(x) for x in t.split("\n") if norm(x)]
    if len(lines) > 1:
        hit = sorted({i + 1 for mode in pages_by_mode.values() for i, p in enumerate(mode)
                      if all(x in p for x in lines)})
        if hit:
            return "lines", hit
    for mode in pages_by_mode.values():
        if n in "".join(mode):
            return "split_pages", []
    return "missing", []


def visible_part(t: str, pages_by_mode: dict[str, list[str]]) -> tuple[str, list[int]]:
    """Longest prefix or suffix of a missing text that is on one page (text clipped by the cell width)."""
    n = norm(t)
    best, pages = "", []
    for k in range(len(n) - 1, max(2, len(n) // 2) - 1, -1):
        for part in (n[:k], n[-k:]):
            hit = sorted({i + 1 for mode in pages_by_mode.values() for i, p in enumerate(mode) if part in p})
            if hit:
                return part, hit
    return best, pages


def common(a: str, b: str) -> int:
    """Length of the longest common substring."""
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def spaced(s: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", s or "").split())


def verify_native(pdf: Path, pexp: dict) -> dict:
    by_mode = {m: [norm(p) for p in pdf_pages_text(pdf, m)] for m in ("raw", "default", "layout")}
    raw_layout = pdf_pages_text(pdf, "layout")
    sp_mode = {m: [spaced(p) for p in pdf_pages_text(pdf, m)] for m in ("raw", "default", "layout")}
    present_texts = [norm(x["text"]) for x in pexp["present"]]
    missing, truncated, numeric_missing, how_count = [], [], [], {}
    for it in pexp["present"]:
        how, pages = find_text(it["text"], by_mode)
        it["found"] = how
        it["pages"] = pages
        how_count[how] = how_count.get(how, 0) + 1
        if how == "missing" and it.get("source") == "cell" and it.get("type") not in NOT_NUMERIC:
            numeric_missing.append(it)
            continue
        if how == "missing":
            part, pages = visible_part(it["text"], by_mode)
            if part:
                it["found"], it["pages"], it["visible_text"] = "truncated", pages, part
                how_count["missing"] -= 1
                how_count["truncated"] = how_count.get("truncated", 0) + 1
                it["note"] = (it.get("note", "") + " " if it.get("note") else "") + \
                    "PDF chỉ in một phần chữ: ô (hoặc vùng gộp) hẹp hơn chữ và không được tràn sang ô bên"
                truncated.append({"sheet": it["sheet"], "addr": it["addr"], "text": it["text"], "visible": part,
                                  "pages": pages})
                continue
            missing.append({"sheet": it["sheet"], "addr": it["addr"], "text": it["text"], "hint": []})
    # numbers / dates wider than their column print as ###: confirmed when the count of ### runs matches
    hashes = sum(len(re.findall(r"#{2,}", p)) for p in raw_layout)
    hash_pages = [i + 1 for i, p in enumerate(raw_layout) if re.search(r"#{2,}", p)]
    for it in numeric_missing:
        if numeric_missing and hashes == len(numeric_missing):
            it["found"], it["pages"] = "shown_as_hashes", []
            it["note"] = (it.get("note", "") + " " if it.get("note") else "") + \
                "cột hẹp hơn số / ngày nên chương trình in '###' thay cho giá trị (Excel cũng vậy): PDF không có giá trị này"
            how_count["missing"] -= 1
            how_count["shown_as_hashes"] = how_count.get("shown_as_hashes", 0) + 1
        else:
            missing.append({"sheet": it["sheet"], "addr": it["addr"], "text": it["text"],
                            "hint": [f"PDF có {hashes} chuỗi '###' ở trang {hash_pages}"] if hashes else []})
    hash_info = {"hash_runs_in_pdf": hashes, "numeric_cells_not_found": len(numeric_missing), "pages": hash_pages}
    leaks, absent_stats = [], {}
    for reason, items in pexp["absent_in_pdf"].items():
        st = {"total": len(items), "checked": 0, "not_checkable": 0, "found_in_pdf": 0, "only_across_cells": 0}
        for it in items:
            n = norm(it.get("text") or "")
            if len(n) < MIN_CHECK_LEN or any(n in p for p in present_texts):
                it["checkable"] = False
                st["not_checkable"] += 1
                continue
            it["checkable"] = True
            st["checked"] += 1
            pages = sorted({i + 1 for mode in by_mode.values() for i, p in enumerate(mode) if n in p})
            sp = spaced(it["text"])
            real = sorted({i + 1 for mode in sp_mode.values() for i, p in enumerate(mode) if sp in p})
            if pages and not real:  # only when the spaces between neighbouring cells are dropped
                it["found_in_pdf"] = "only_across_cells"
                st["only_across_cells"] += 1
                continue
            pages = real
            it["found_in_pdf"] = bool(pages)
            if pages:
                st["found_in_pdf"] += 1
                leaks.append({"reason": reason, "sheet": it.get("sheet"), "addr": it.get("addr"),
                              "text": it["text"], "pages": pages})
        absent_stats[reason] = st
    # text in the PDF not explained by any present text (headers / footers, truncated text ...)
    extra = []
    pieces = sorted([t for t in present_texts if t] +
                    [norm(x) for it in pexp["present"] if it.get("found") == "lines" for x in it["text"].split("\n")
                     if norm(x)] +
                    [it["visible_text"] for it in pexp["present"] if it.get("visible_text")], key=len, reverse=True)
    if pexp.get("page_numbers_printed"):
        n = len(by_mode["default"])
        pieces += [f"{a}/{b}" for b in range(n, 0, -1) for a in range(b, 0, -1)] + [str(a) for a in range(n, 0, -1)]
    chart_pages = {pg for it in pexp["present"] if it.get("source") == "chart_title" for pg in it.get("pages", [])}
    for i in range(len(by_mode["default"])):
        rests = []
        for mode in by_mode.values():  # the reading order that explains the most text
            rest = mode[i]
            for t in pieces:
                rest = rest.replace(t, "", 1)
            rests.append(rest)
        rest = min(rests, key=len)
        if hash_info["numeric_cells_not_found"] and hash_info["hash_runs_in_pdf"] == hash_info["numeric_cells_not_found"]:
            rest = re.sub(r"#{2,}", "", rest)
        if rest:
            e = {"page": i + 1, "chars": len(rest), "sample": rest[:120]}
            if i + 1 in chart_pages:
                e["note"] = "trang có biểu đồ: nhãn trục / nhãn dữ liệu / chú giải của biểu đồ nằm trong lớp chữ"
            for it in pexp["present"]:  # piece of a text found on another page: a cell cut by a page break
                n = norm(it["text"])
                if it.get("pages") and i + 1 not in it["pages"] and common(n, rest) >= 4:
                    it["split_by_page_break"] = True
                    it["note"] = (it.get("note", "") + " " if it.get("note") else "") + \
                        ("ô (gộp) nằm vắt qua ranh giới trang: lớp chữ có cả chuỗi ở trang đầu, một phần lặp lại "
                         f"ở trang {i + 1}; hình in ở mỗi trang chỉ hiện phần nằm trong trang nên bản quét có thể thiếu chữ")
                    e.setdefault("explained_by", []).append({"sheet": it["sheet"], "addr": it["addr"]})
            extra.append(e)
    return {"present_total": len(pexp["present"]), "present_found": how_count, "missing": missing,
            "truncated": truncated, "hashes": hash_info,
            "absent": absent_stats, "absent_found_in_pdf": leaks, "unexplained_text": extra}


# ---- D7: simulated scans ------------------------------------------------------------------------------------------

def degrade(img: Image.Image, p: dict, rng: np.random.Generator) -> tuple[Image.Image, dict]:
    color = p["color"]
    img = img.convert("RGB" if color else "L")
    a = np.asarray(img, dtype=np.float32)
    paper = float(p["paper"])
    a = paper - (paper - a) * p["contrast"]  # ink lighter, paper darker
    drawn = {}
    lo, hi = p["skew_deg"]
    angle = float(rng.uniform(lo, hi) * rng.choice([-1, 1]))
    sx, sy = (int(v) for v in rng.integers(-p["shift_px"], p["shift_px"] + 1, size=2))
    drawn.update(skew_deg=round(angle, 3), shift_px=[sx, sy])
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB" if color else "L")
    fill = (int(paper),) * 3 if color else int(paper)
    im = im.rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=fill, translate=(sx, sy))
    a = np.asarray(im, dtype=np.float32)
    h, w = a.shape[:2]
    field = np.ones((h, w), np.float32)
    if p["lighting"] > 0:
        t = float(rng.uniform(0, 2 * np.pi))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        ramp = (xx / w - 0.5) * np.cos(t) + (yy / h - 0.5) * np.sin(t)
        ramp = (ramp - ramp.min()) / max(1e-6, float(ramp.max() - ramp.min()))
        field *= 1 - p["lighting"] * ramp
        drawn["lighting_dir_rad"] = round(t, 3)
    if p["fold"] > 0:
        vertical = bool(rng.integers(0, 2))
        pos = float(rng.uniform(0.35, 0.65))
        width = 0.02 * (w if vertical else h)
        coord = np.arange(w if vertical else h, dtype=np.float32)
        band = 1 - p["fold"] * np.exp(-((coord - pos * (w if vertical else h)) ** 2) / (2 * width ** 2))
        field *= band[None, :] if vertical else band[:, None]
        drawn["fold"] = {"vertical": vertical, "pos": round(pos, 3)}
    a = a * (field[..., None] if color else field)
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB" if color else "L")
    if p["blur"] > 0:
        im = im.filter(ImageFilter.GaussianBlur(p["blur"] * p["dpi"] / 200))
    a = np.asarray(im, dtype=np.float32)
    if p["noise"] > 0:
        n = rng.normal(0, p["noise"], (h, w)).astype(np.float32)
        a = a + (n[..., None] if color else n)
    if p["speckle"] > 0:
        mask = rng.random((h, w)) < p["speckle"]
        a[mask] = 40.0
    if color:
        a = a * np.array(p["tint"], np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB" if color else "L"), drawn


def render(pdf: Path, dpi: int, color: bool, tmp: Path) -> list[Path]:
    tmp.mkdir(parents=True, exist_ok=True)
    run(["pdftoppm", "-r", str(dpi), *([] if color else ["-gray"]), "-png", str(pdf), str(tmp / "p")])
    return sorted(tmp.glob("p-*.png"), key=lambda f: int(f.stem.split("-")[-1]))


def scan_seed(key: str, sev: str) -> list[int]:
    return [SEED, zlib.crc32(key.encode("utf-8")), list(SEVERITIES).index(sev)]


def make_scan(job: tuple) -> dict:
    try:
        return _make_scan(job)
    except Exception as e:  # noqa: BLE001 - reported, the rest of the set is still built
        return {"error": f"{type(e).__name__}: {e}"}


def _make_scan(job: tuple) -> dict:
    native, dest, key, sev = job
    p = SEVERITIES[sev]
    seed = scan_seed(key, sev)
    rng = np.random.default_rng(seed)
    with tempfile.TemporaryDirectory() as t:
        imgs, per_page = [], []
        for i, f in enumerate(render(Path(native), p["dpi"], p["color"], Path(t)), 1):
            im, drawn = degrade(Image.open(f), p, rng)
            imgs.append(im)
            per_page.append({"page": i, **drawn})
        dest = Path(dest)
        imgs[0].save(dest, "PDF", save_all=True, append_images=imgs[1:], resolution=float(p["dpi"]),
                     quality=p["jpeg_q"])
    return {"severity": sev, "seed": seed, "params": p, "pages": per_page}


# ---- D9: classification set ---------------------------------------------------------------------------------------

def big_image(w=1600, h=1000) -> Image.Image:
    """Invented floor-plan style picture with labels (the labels exist only as pixels)."""
    rng = np.random.default_rng(SEED)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = 225 + 20 * np.sin(xx / 170) * np.cos(yy / 130) + rng.normal(0, 6, (h, w))
    rgb = np.stack([base, base * 0.97, base * 0.9], -1)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im)
    f_big, f = ImageFont.truetype(FONT, 44), ImageFont.truetype(FONT, 32)
    d.text((40, 24), "店舗フロア図（サンプル）", font=f_big, fill=(30, 30, 30))
    rooms = [((60, 110, 560, 500), "受付・待合"), ((600, 110, 1100, 500), "撮影スペースA"),
             ((1140, 110, 1540, 500), "控室"), ((60, 540, 760, 940), "撮影スペースB"),
             ((800, 540, 1540, 940), "倉庫・機材")]
    for (x1, y1, x2, y2), label in rooms:
        d.rectangle((x1, y1, x2, y2), outline=(40, 40, 40), width=6, fill=(250, 248, 240))
        d.text((x1 + 30, y1 + 30), label, font=f, fill=(20, 20, 120))
    d.line((560, 300, 600, 300), fill=(200, 40, 40), width=10)
    return im


def image_pdf_page(im: Image.Image, dpi: float, q: int = 80):
    buf = io.BytesIO()
    im.save(buf, "PDF", resolution=dpi, quality=q)
    return PdfReader(io.BytesIO(buf.getvalue())).pages[0]


def page_content(pexp: dict, page: int) -> dict:
    """table / text share of the characters printed on one native page (texts found on exactly that page)."""
    chars = {"table": 0, "text": 0, "other": 0}
    for it in pexp["present"]:
        if it.get("pages") == [page]:
            chars[it["content"]] += len(norm(it["text"]))
    tt = chars["table"] + chars["text"]
    if tt == 0:
        label = "other"
    elif chars["table"] / tt >= MAJORITY:
        label = "table"
    elif chars["text"] / tt >= MAJORITY:
        label = "text"
    else:
        label = "mixed"
    return {"content": label, "chars": chars}


def pick(books: list[dict], group: str, level: int) -> dict | None:
    cands = [b for b in books if b["group"] == group and b["level"] == level]
    cands.sort(key=lambda b: (b["sub"] != CORE, b["sub"], b["stem"]))
    return cands[0] if cands else None


def build_d9(books: list[dict], out: Path) -> tuple[list[dict], list[str]]:
    """Each spec: list of page sources. kind: native | scan:<sev> | sandwich | native_rot90 | scan_sideways |
    blank | blank_scan | native_big_image. page = 1-based page of the workbook's native PDF (None = all)."""
    G = {"A": "Knowledge/Text", "B": "Structured", "C": "Semi-structured", "D": "Mixed"}

    def b(code):
        return pick(books, G[code[0]], int(code[1]))

    specs = [
        ("d9_01_native_table", [("native", "B1", None), ("native", "B3", None)]),
        ("d9_02_native_text", [("native", "A1", None), ("native", "A3", None)]),
        ("d9_03_native_mixed_content", [("native", "D3", None), ("native", "D4", None)]),
        ("d9_04_native_quotes", [("native", "C1", None), ("native", "C3", None), ("native", "C4", None)]),
        ("d9_05_scan_table_light", [("scan:light", "B2", None), ("scan:light", "B4", None)]),
        ("d9_06_scan_text_medium", [("scan:medium", "A2", None), ("scan:medium", "A4", None)]),
        ("d9_07_scan_quotes_heavy", [("scan:heavy", "C2", None), ("scan:heavy", "C4", None)]),
        ("d9_08_scan_mixed_medium", [("scan:medium", "D1", None), ("scan:medium", "D2", None)]),
        ("d9_09_mixed_native_scan", [("native", "C1", None), ("scan:medium", "C3", None), ("native", "B1", None)]),
        ("d9_10_mixed_native_scan", [("scan:light", "A1", None), ("native", "A4", None), ("scan:heavy", "D4", None),
                                     ("native", "D1", None)]),
        ("d9_11_edge_large_image", [("native", "D1", None), ("native_big_image", "C1", 1), ("native", "B1", None)]),
        ("d9_12_edge_scan_text_layer", [("sandwich", "C4", 1), ("scan:light", "C4", 1), ("sandwich", "A3", 1)]),
        ("d9_13_edge_rotated", [("native_rot90", "C1", 1), ("scan_sideways", "B1", 1), ("native", "C3", 1)]),
        ("d9_14_edge_blank", [("native", "A1", 1), ("blank", "A1", 1), ("native", "A1", 2), ("blank_scan", "A1", 1)]),
        ("d9_15_edge_all", [("native", "B2", 1), ("sandwich", "D3", 1), ("native_rot90", "A4", 1), ("blank", "A4", 1),
                            ("scan:heavy", "D2", 1), ("native_big_image", "D1", 1), ("scan_sideways", "C2", 1)]),
    ]
    d9 = out / D9_DIR
    d9.mkdir(parents=True, exist_ok=True)
    docs, problems = [], []
    cache: dict[str, bytes] = {}

    def reader(path: Path) -> PdfReader:  # fresh reader each time: merging changes pages in place
        k = str(path)
        if k not in cache:
            cache[k] = path.read_bytes()
        return PdfReader(io.BytesIO(cache[k]))

    for name, parts in specs:
        w = PdfWriter()
        labels = []
        ok = True
        for kind, code, page in parts:
            bk = b(code)
            if bk is None or not bk.get("native_pdf"):
                problems.append(f"{name}: không có workbook nhóm {G[code[0]]} mức {code[1]}")
                ok = False
                break
            npages = bk["pages"]
            pages = [page] if page else list(range(1, npages + 1))
            for pg in pages:
                src_native = out / bk["native_pdf_rel"]
                base = {"source_xlsx": rel(bk["xlsx"]), "source_page": pg, "construction": kind}
                content = page_content(bk["pexp"], pg)
                lab = {**base, "content": content["content"], "content_chars": content["chars"], "rotation": 0,
                       "rotate_attr": 0}
                if kind == "native":
                    w.add_page(reader(src_native).pages[pg - 1])
                    lab.update(kind="native", has_text_layer_construction=True)
                elif kind.startswith("scan:"):
                    sev = kind.split(":")[1]
                    w.add_page(reader(out / bk["scans"][sev]["pdf_rel"]).pages[pg - 1])
                    lab.update(kind="scanned", severity=sev, has_text_layer_construction=False)
                elif kind == "sandwich":
                    nat = reader(src_native).pages[pg - 1]
                    pw, ph = float(nat.mediabox.width), float(nat.mediabox.height)
                    p = dict(SEVERITIES["light"], skew_deg=(0.0, 0.0), shift_px=0)
                    with tempfile.TemporaryDirectory() as t:
                        img = Image.open(render_one(src_native, pg, p["dpi"], Path(t)))
                        im, drawn = degrade(img, p, np.random.default_rng(scan_seed(f"{bk['sub']}/{bk['stem']}#sandwich", "light")))
                    top = image_pdf_page(im, p["dpi"], p["jpeg_q"])
                    nat.merge_transformed_page(top, Transformation().scale(pw / float(top.mediabox.width),
                                                                           ph / float(top.mediabox.height)))
                    w.add_page(nat)
                    lab.update(kind="scanned_with_text_layer", has_text_layer_construction=True,
                               note="ảnh quét nhẹ (không nghiêng) phủ kín trang, bên dưới là lớp chữ gốc của PDF native "
                                    "(chữ đúng 100%, khác lớp OCR thật vốn có lỗi)")
                elif kind == "native_rot90":
                    w.add_page(reader(src_native).pages[pg - 1])
                    w.pages[-1].rotate(90)
                    lab.update(kind="native", has_text_layer_construction=True, rotation=90, rotate_attr=90,
                               note="trang native đặt /Rotate 90: hiển thị xoay 90° theo chiều kim đồng hồ")
                elif kind == "scan_sideways":
                    p = SEVERITIES["light"]
                    with tempfile.TemporaryDirectory() as t:
                        img = Image.open(render_one(src_native, pg, p["dpi"], Path(t))).transpose(Image.ROTATE_270)
                        im, drawn = degrade(img, p, np.random.default_rng(scan_seed(f"{bk['sub']}/{bk['stem']}#side", "light")))
                    w.add_page(image_pdf_page(im, p["dpi"], p["jpeg_q"]))
                    lab.update(kind="scanned", severity="light", has_text_layer_construction=False, rotation=90,
                               rotate_attr=0, scan_drawn=drawn,
                               note="giấy đặt ngang khi quét: nội dung ảnh xoay 90° theo chiều kim đồng hồ, /Rotate 0")
                elif kind == "blank":
                    nat = reader(src_native).pages[pg - 1]
                    w.add_blank_page(float(nat.mediabox.width), float(nat.mediabox.height))
                    lab.update(kind="blank", content="blank", content_chars={}, has_text_layer_construction=False,
                               source_xlsx=None, source_page=None, note="trang trống không có nội dung")
                elif kind == "blank_scan":
                    p = SEVERITIES["medium"]
                    nat = reader(src_native).pages[pg - 1]
                    wpx = round(float(nat.mediabox.width) / 72 * p["dpi"])
                    hpx = round(float(nat.mediabox.height) / 72 * p["dpi"])
                    im, drawn = degrade(Image.new("RGB", (wpx, hpx), "white"), p,
                                        np.random.default_rng(scan_seed("blank_scan", "medium")))
                    w.add_page(image_pdf_page(im, p["dpi"], p["jpeg_q"]))
                    lab.update(kind="blank_scanned", content="blank", content_chars={}, severity="medium",
                               has_text_layer_construction=False, source_xlsx=None, source_page=None,
                               note="ảnh quét một tờ giấy trắng (nhiễu, ánh sáng không đều): ảnh phủ kín nhưng không có nội dung")
                elif kind == "native_big_image":
                    nat = reader(src_native).pages[pg - 1]
                    pw, ph = float(nat.mediabox.width), float(nat.mediabox.height)
                    im = big_image()
                    top = image_pdf_page(im, 150)
                    s = (pw - 72) / float(top.mediabox.width)
                    nat.merge_transformed_page(top, Transformation().scale(s, s).translate(36, 36))
                    w.add_page(nat)
                    lab.update(kind="native", has_text_layer_construction=True, large_image=True,
                               image_text="店舗フロア図（サンプル）: 受付・待合, 撮影スペースA, 控室, 撮影スペースB, 倉庫・機材",
                               note="trang native thêm 1 ảnh lớn (sơ đồ có chữ chỉ trong ảnh) ở nửa dưới trang")
                labels.append(lab)
        if not ok:
            continue
        pdf = d9 / f"{name}.pdf"
        with pdf.open("wb") as fh:
            w.write(fh)
        # measured labels
        layout = pdf_pages_text(pdf, "layout")
        cov = image_coverage(pdf)
        info = pdf_info(pdf)
        for i, lab in enumerate(labels, 1):
            lab["page"] = i
            lab["has_text_layer"] = bool(norm(layout[i - 1]))
            lab["text_layer_chars"] = len(norm(layout[i - 1]))
            lab["image_coverage"] = cov.get(i, 0.0)
            lab["rotate_attr_measured"] = info["rotations"][i - 1] if i - 1 < len(info["rotations"]) else None
            if lab["has_text_layer"] != lab["has_text_layer_construction"]:
                problems.append(f"{name} trang {i}: has_text_layer đo được {lab['has_text_layer']} "
                                f"≠ theo cách dựng {lab['has_text_layer_construction']}")
            if lab["rotate_attr_measured"] != lab["rotate_attr"]:
                problems.append(f"{name} trang {i}: /Rotate {lab['rotate_attr_measured']} ≠ {lab['rotate_attr']}")
        kinds = {l["kind"] for l in labels if not l["kind"].startswith("blank")}
        if kinds <= {"native"}:
            tl = "native"
        elif kinds <= {"scanned", "scanned_with_text_layer"}:
            tl = "scanned"
        else:
            tl = "mixed"
        ch = {"table": 0, "text": 0}
        for l in labels:
            for k in ch:
                ch[k] += (l.get("content_chars") or {}).get(k, 0)
        tot = sum(ch.values())
        cc = ("table_heavy" if tot and ch["table"] / tot >= MAJORITY else
              "text_heavy" if tot and ch["text"] / tot >= MAJORITY else "mixed_content")
        doc = {"file": rel(pdf), "pages": len(labels), "class": tl, "content_class": cc, "content_chars": ch,
               "edge_cases": sorted({l["construction"] for l in labels} - {"native"} - {f"scan:{s}" for s in SEVERITIES}),
               "page_labels": labels}
        (d9 / f"{name}.labels.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        docs.append(doc)
    return docs, problems


def render_one(pdf: Path, page: int, dpi: int, tmp: Path) -> Path:
    run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-singlefile", "-png", str(pdf),
         str(tmp / "one")])
    return tmp / "one.png"


def show_stored(c: dict) -> str:
    """The stored value of a covered cell as text, to check it does not leak into the PDF."""
    v = c.get("stored_value")
    if isinstance(v, (int, float)) and c.get("number_format"):
        try:
            return show(v, c["number_format"])
        except Exception:
            pass
    return str(v) if v is not None else ""


# ---- README -------------------------------------------------------------------------------------------------------

REASONS_VI = {
    "formula": "chuỗi công thức (PDF chỉ có kết quả)",
    "hidden_sheet": "nằm trên sheet ẩn (không in)",
    "hidden_row_col": "nằm trên dòng / cột ẩn (không in)",
    "outside_print_area": "nằm ngoài vùng in",
    "comment": "comment (mặc định không in)",
    "validation": "danh sách data validation (không in; giá trị đang chọn thì có trong ô)",
    "hyperlink_target": "đích của hyperlink (chỉ chữ hiển thị được in)",
    "named_range": "tên named range (không in)",
    "sheet_name": "tên sheet (không in, trừ khi header/footer có &A)",
    "cell_image_not_rendered": "ảnh nằm trong ô (IMAGE / Place in cell): LibreOffice không vẽ, Excel thì in",
    "libreoffice_blank": "Excel hiển thị chữ nhưng LibreOffice để trống ô",
    "covered_by_merge": "giá trị lưu trong vùng gộp nhưng không ở ô trái-trên: Excel không hiển thị, không in",
}


def write_readme(out: Path, index: dict) -> None:
    t = index["totals"]
    L = ["# Bộ PDF từ Excel giả (D6, D7, D8, D9)", "",
         "Sinh bằng `bench/make_excel_fake_pdf.py` từ các workbook trong `data/excel_fake/**` (file `.xlsx` có `<tên>.json` hoặc `<tên>.xlsx.json` "
         "đáp án cùng tên). **Dev**: dữ liệu do agent phát triển tạo, cùng nguồn với bộ Excel giả (xem `data/_usage.md`). "
         "Chạy lại toàn bộ (thư mục `pdf/` được tạo lại từ đầu):", "",
         "```", ".venv/bin/python -m bench.make_excel_fake_pdf data/excel_fake", "```", "",
         f"Lần chạy này: {t['workbooks']} workbook, {t['skipped']} bỏ qua, {t['native_pdfs']} PDF native "
         f"({t['native_pages']} trang), {t['scan_pdfs']} PDF quét giả lập, {t['d9_pdfs']} PDF D9 ({t['d9_pages']} trang).", "",
         "## D6 – PDF native", "",
         "- Xuất bằng LibreOffice (`calc_pdf_Export`), hồ sơ riêng mỗi lần chạy, ngôn ngữ hệ thống ja-JP, **luôn tính lại "
         "công thức** khi mở (giống `--check` của `make_excel_fake.py`). Vùng in được tôn trọng; sheet / dòng / cột ẩn "
         "không in; comment không in; không có header/footer.",
         "- Khổ giấy: file có vùng in (xlsxwriter ghi `fitToPage` nhưng không ghi khổ giấy) ra Letter theo chuẩn OOXML; "
         "file khác ra A4. Ghi trong `page_sizes`.",
         "- `<tên>.pdf.json`:",
         "  - `present[]`: chữ phải có trong lớp chữ của PDF (`sheet`, `addr`, `text`, `source` = cell / textbox, "
         "`content` = table / text / other theo `tables[]` và `regions[]` của đáp án Excel). Ngày định dạng 58: `text` là "
         "chữ LibreOffice in (tháng/ngày có số 0), `excel_display` là chữ Excel hiển thị.",
         "  - Chữ của ô lấy từ chính LibreOffice (xuất CSV \"như hiển thị\" cùng cấu hình, tính lại công thức). Chỗ khác "
         "Excel thì `text` là chữ trong PDF, `excel_display` là chữ Excel hiển thị, `note` ghi lý do: định dạng ngày 58 "
         "(số 0 ở tháng/ngày), định dạng LibreOffice không hỗ trợ (vd. `[$-ja-JP-x-gannen]` in ra số seri), hàm không "
         "hỗ trợ (LAMBDA → Err:509), pivot do LibreOffice dựng lại (\"Total Result\" thay cho 総計), ảnh trong ô "
         "(in #VALUE!), và công thức TODAY/NOW (`volatile`: PDF in giá trị lúc xuất, `built_at`).",
         "  - Ngoài ô: text box, chữ trong shape, tiêu đề biểu đồ (`chart_title`; nhãn trục / dữ liệu của biểu đồ cũng có "
         "trong lớp chữ nhưng không liệt kê), chữ cố định của header/footer (`header` / `footer`; số trang &P/&N có in).",
         "  - `printed_as_image[]`: ảnh trong workbook có in ra, nhưng chữ của ảnh chỉ là điểm ảnh, không có trong lớp chữ "
         "(cần OCR / VLM).",
         "  - `absent_in_pdf{lý do: [...]}`: thứ có trong workbook nhưng không có trong PDF. Dùng cho D8 để tách "
         "\"định dạng không có thông tin này\" với \"đọc sai\". Lý do:"] + [
        f"    - `{k}`: {v}" for k, v in REASONS_VI.items()] + [
         "    - Mỗi mục có `checkable`: chữ quá ngắn (< 2 ký tự) hoặc trùng với một chữ có in thì không kiểm được vắng mặt.",
         "  - `verification`: kết quả kiểm bằng pdftotext (3 chế độ raw / mặc định / layout, bỏ khoảng trắng, NFKC). "
         "`found` = exact (liền một chuỗi trên 1 trang), lines (chữ xuống dòng trong ô: từng dòng có trên cùng trang), "
         "split_pages (bị cắt qua 2 trang), truncated (chỉ in một phần chữ vì ô hẹp, `visible_text`), shown_as_hashes "
         "(số / ngày rộng hơn cột nên in '###' – Excel cũng vậy; chỉ nhận khi số chuỗi ### trong PDF bằng số ô số không "
         "tìm thấy), missing. `pages` là trang đo được. `split_by_page_break`: ô gộp vắt qua ranh giới trang – lớp chữ có "
         "đủ chuỗi ở trang đầu nhưng hình in chỉ hiện phần trong trang, nên bản quét có thể thiếu chữ. "
         "`unexplained_text`: chữ trong PDF không khớp chữ nào phải có.",
         "- Những trường hợp truncated / shown_as_hashes / split_by_page_break là **PDF thật sự in thiếu**, không phải "
         "lỗi đọc: khi chấm D8 phải tính theo `visible_text`, coi ô ### là không có giá trị.", "",
         "## D7 – PDF quét **giả lập**", "",
         "Đây là bản quét **mô phỏng** bằng xử lý ảnh, không phải in rồi quét thật. Mỗi trang PDF native được render bằng "
         "pdftoppm rồi làm xấu theo 3 mức; PDF chỉ có ảnh (không lớp chữ). Tham số cố định trước khi chạy, không chỉnh "
         "theo kết quả đọc. Hạt giống: `[SEED, crc32(\"<thư mục con>/<tên>\"), mức]`, các giá trị bốc ngẫu nhiên (góc nghiêng, "
         "dịch, hướng ánh sáng, vị trí nếp gấp) ghi theo từng trang trong `<tên>.scan_<mức>.pdf.json` → `scan.pages`.", "",
         "| Mức | dpi | Màu | Nghiêng (°) | Mờ (Gauss) | Nhiễu σ | Tương phản | Ánh sáng không đều | Nếp gấp | JPEG q |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for k, p in SEVERITIES.items():
        L.append(f"| {k} | {p['dpi']} | {'RGB ngả vàng' if p['color'] else 'xám'} | {p['skew_deg'][0]}–{p['skew_deg'][1]} | "
                 f"{p['blur']} | {p['noise']} | {p['contrast']} | {p['lighting']} | {p['fold']} | {p['jpeg_q']} |")
    L += ["", "Đáp án của bản quét = đáp án của PDF native (cùng nội dung) + khối `scan`. Mọi chữ trong `present` "
          "chỉ còn là điểm ảnh.", "",
          "### Nên in và quét thật (cần người và máy quét)", ""]
    for r in index["recommended_real_scan"]:
        L.append(f"- `{r['xlsx']}` ({r['group']}, mức {r['level']}): {r['why']}")
    L += ["", "Đề nghị: in khổ A4 từ PDF native, quét 200 và 300 dpi, một lần đặt thẳng và một lần hơi nghiêng; "
          "đặt cùng tên `<tên>.scan_real_<dpi>.pdf` cạnh các file trong `pdf/`.", "",
          "## D8 – bộ ba so sánh", "",
          "`index.json` → `triplets[]`: mỗi workbook có `xlsx` + `xlsx_expected`, `native_pdf` + `native_expected`, "
          "`scans{light, medium, heavy}` (`pdf`, `expected`). Một vòng lặp qua `triplets` là đủ để chạy so sánh "
          "Excel ↔ PDF native ↔ PDF quét. `skipped[]` liệt kê file không xử lý được và lý do.", "",
          "## D9 – bộ phân loại PDF (`d9_classify/`)", "",
          "Mỗi `<tên>.pdf` có `<tên>.labels.json`: `class` (native / scanned / mixed), `content_class` "
          "(table_heavy / text_heavy / mixed_content), `edge_cases`, và `page_labels[]` theo từng trang:",
          "- `kind`: native / scanned / scanned_with_text_layer / blank / blank_scanned — **theo cách dựng**.",
          "- `has_text_layer`: **đo** bằng pdftotext (có ký tự khác khoảng trắng); `has_text_layer_construction` là theo "
          "cách dựng; hai giá trị phải trùng (lệch thì ghi trong `index.json` → `d9_problems`).",
          "- `image_coverage`: **đo** bằng `pdfimages -list` (diện tích ảnh = điểm ảnh / ppi, chia diện tích trang, tối đa 1).",
          "- `content`: table / text / mixed / other / blank — tính từ chữ của trang PDF native gốc: ký tự của các ô nằm "
          "trong bảng (tuyến DB / JSON / Rules) so với văn bản (tuyến RAG, text box); ≥ 2/3 là table hoặc text, còn lại "
          "mixed; ngưỡng 2/3 (đa số rõ) đặt trước. Trang quét lấy nhãn của trang native gốc.",
          "- `rotation`: góc nội dung hiển thị bị xoay (theo chiều kim đồng hồ); `rotate_attr` là /Rotate của trang "
          "(theo cách dựng), `rotate_attr_measured` đo bằng pdfinfo.",
          "- Trường hợp biên: trang native có ảnh lớn (`native_big_image`), trang quét có lớp chữ ẩn (`sandwich`: ảnh quét "
          "phủ lên trang native, lớp chữ là chữ gốc nên đúng 100% — lớp OCR thật sẽ có lỗi), trang native /Rotate 90 "
          "(`native_rot90`), ảnh quét giấy đặt ngang (`scan_sideways`), trang trống (`blank`) và ảnh quét giấy trắng "
          "(`blank_scan`).", "",
          "| File | Trang | Class | Content | Trường hợp biên |", "|---|---|---|---|---|"]
    for d in index["d9"]:
        L.append(f"| `{Path(d['file']).name}` | {d['pages']} | {d['class']} | {d['content_class']} | "
                 f"{', '.join(d['edge_cases']) or '–'} |")
    L += ["", "## Kết quả kiểm PDF native (pdftotext)", "",
          "| Workbook | Trang | Chữ phải có | Tìm thấy đủ | Bị cắt | In thành ### | Thiếu | Vắng mặt kiểm được | Lộ ra | Chữ thừa |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for tr in index["triplets"]:
        v = tr["verification"]
        found = sum(n for k, n in v["present_found"].items() if k not in ("missing", "truncated", "shown_as_hashes"))
        chk = sum(s["checked"] for s in v["absent"].values())
        leak = sum(s["found_in_pdf"] for s in v["absent"].values())
        extra = sum(e["chars"] for e in v["unexplained_text"])
        L.append(f"| `{tr['sub']}/{Path(tr['xlsx']).name}` | {tr['pages']} | {v['present_total']} | {found} | "
                 f"{len(v['truncated'])} | {v['present_found'].get('shown_as_hashes', 0)} | {len(v['missing'])} | {chk} | {leak} | "
                 f"{extra} |")
    if index["skipped"]:
        L += ["", "## File bỏ qua", ""] + [f"- `{s['xlsx']}`: {s['reason']}" for s in index["skipped"]]
    L += ["", "## Giới hạn", "",
          "- Bản quét là mô phỏng; nhiễu thật của máy quét (moiré, bóng gáy sách, giấy cong) không có đủ.",
          "- PDF do LibreOffice tạo, không phải Excel: khác Excel ở định dạng ngày 58 (số 0 ở tháng/ngày), khổ giấy "
          "mặc định và cách ngắt trang; ghi rõ trong đáp án.",
          "- Chỉ xử lý `.xlsx`; `.xlsm` (VBA), `.xls`, `.ods`, `.csv` không xuất PDF ở đây.",
          "- Lớp chữ ẩn của trang `sandwich` là chữ gốc, không phải kết quả OCR.", ""]
    (out / "README.md").write_text("\n".join(L), encoding="utf-8")


# ---- main ---------------------------------------------------------------------------------------------------------

def main(args: list[str]) -> None:
    src = Path(args[0]) if args and not args[0].startswith("--") else Path("data/excel_fake")
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 6
    final = src / PDF_DIR
    out = src / (PDF_DIR + ".building")
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    books, skipped = discover(src)
    print(f"{len(books)} workbooks, {len(skipped)} skipped at discovery")
    done = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        prof = make_profile(tmp)
        for bk in books:
            try:
                exp = json.loads(bk["json"].read_text(encoding="utf-8"))
                if not isinstance(exp.get("sheets"), list) or not any(sh.get("cells") for sh in exp["sheets"]):
                    raise ValueError("đáp án không có sheets[] / cells[]")
                if not zipfile.is_zipfile(bk["xlsx"]) or "xl/workbook.xml" not in zipfile.ZipFile(bk["xlsx"]).namelist():
                    skipped.append({"xlsx": rel(bk["xlsx"]), "reason": "không phải gói OOXML (.xlsx hỏng hoặc có mật khẩu)"})
                    continue
                pexp = None
            except Exception as e:  # noqa: BLE001 - other agents' files may follow another schema
                skipped.append({"xlsx": rel(bk["xlsx"]), "reason": f"không đọc được đáp án: {e}"})
                continue
            try:
                with tempfile.TemporaryDirectory() as t2:
                    lo_map = shown_recalculated(bk["xlsx"], Path(t2))
            except Exception as e:  # noqa: BLE001 - fall back to Excel's display text
                lo_map = None
                print(f"  {bk['stem']}: no LibreOffice CSV ({e})")
            pexp = expected_for_pdf(exp, lo_map)
            pdf = out / bk["sub"] / f"{bk['stem']}.pdf"
            err = export_pdf(bk["xlsx"], pdf, prof, tmp)
            if err:
                skipped.append({"xlsx": rel(bk["xlsx"]), "reason": err})
                continue
            info = pdf_info(pdf)
            if info["pages"] > MAX_PAGES:
                skipped.append({"xlsx": rel(bk["xlsx"]), "reason": f"PDF native có {info['pages']} trang > {MAX_PAGES} "
                                f"(workbook đo tốc độ / dung lượng): không đưa vào bộ PDF"})
                pdf.unlink()
                continue
            ver = verify_native(pdf, pexp)
            doc = {"source_xlsx": rel(bk["xlsx"]), "source_expected": rel(bk["json"]),
                   "pdf": rel(final / bk["sub"] / pdf.name), "group": exp.get("group"), "level": exp.get("level"),
                   "title": exp.get("title"),
                   "producer": "LibreOffice calc_pdf_Export (ja-JP, tính lại công thức), bench/make_excel_fake_pdf.py",
                   "built_at": BUILT_AT, "lo_display_source": "CSV 'as shown' của LibreOffice (cùng cấu hình)" if lo_map
                   else "không có – dùng chữ Excel", "pages": info["pages"], "page_sizes": info["sizes"], **pexp,
                   "verification": ver}
            (pdf.parent / f"{bk['stem']}.pdf.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                                                               encoding="utf-8")
            bk.update(group=exp.get("group"), level=exp.get("level"), pexp=pexp, pages=info["pages"], native_pdf=pdf,
                      native_pdf_rel=pdf.relative_to(out), doc=doc, verification=ver)
            done.append(bk)
            v = ver
            print(f"  {bk['sub']}/{bk['stem']}: {info['pages']} p, present {v['present_total']} "
                  f"missing {len(v['missing'])}, absent leaks {len(v['absent_found_in_pdf'])}")
    # D7
    joblist = [(str(bk["native_pdf"]), str(bk["native_pdf"].with_name(f"{bk['stem']}.scan_{sev}.pdf")),
                f"{bk['sub']}/{bk['stem']}", sev) for bk in done for sev in SEVERITIES]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        results = list(ex.map(make_scan, joblist))
    by = {(j[0], j[3]): r for j, r in zip(joblist, results)}
    for bk in list(done):
        errs = [by[(str(bk["native_pdf"]), sev)]["error"] for sev in SEVERITIES if "error" in by[(str(bk["native_pdf"]), sev)]]
        if errs:
            skipped.append({"xlsx": rel(bk["xlsx"]), "reason": "không tạo được bản quét: " + "; ".join(errs)})
            for f in bk["native_pdf"].parent.glob(bk["stem"] + ".*"):
                f.unlink()
            done.remove(bk)
    for bk in done:
        bk["scans"] = {}
        for sev in SEVERITIES:
            spdf = bk["native_pdf"].with_name(f"{bk['stem']}.scan_{sev}.pdf")
            scan = by[(str(bk["native_pdf"]), sev)]
            sdoc = {**{k: v for k, v in bk["doc"].items() if k != "verification"},
                    "pdf": rel(final / bk["sub"] / spdf.name), "native_pdf": bk["doc"]["pdf"],
                    "simulated_scan": True,
                    "note": "Bản quét GIẢ LẬP từ PDF native (render + làm xấu), không phải in và quét thật. "
                            "Nội dung giống PDF native; không có lớp chữ: mọi chữ trong present chỉ là điểm ảnh.",
                    "scan": scan}
            spdf.with_name(spdf.name + ".json").write_text(json.dumps(sdoc, ensure_ascii=False, indent=1),
                                                          encoding="utf-8")
            bk["scans"][sev] = {"pdf_rel": spdf.relative_to(out), "pdf": rel(final / bk["sub"] / spdf.name),
                                "expected": rel(final / bk["sub"] / (spdf.name + ".json"))}
        print(f"  scans {bk['sub']}/{bk['stem']}")
    # D9
    d9_docs, d9_problems = build_d9(done, out)
    for d in d9_docs:  # paths as they will be after the swap
        d["file"] = rel(final / D9_DIR / Path(d["file"]).name)
        d["labels"] = rel(final / D9_DIR / (Path(d["file"]).stem + ".labels.json"))
        lf = out / D9_DIR / (Path(d["file"]).stem + ".labels.json")
        lf.write_text(json.dumps({k: v for k, v in d.items() if k != "labels"}, ensure_ascii=False, indent=1),
                      encoding="utf-8")
    # D8 index
    triplets = []
    for bk in done:
        triplets.append({"id": f"{bk['sub']}/{bk['stem']}", "sub": bk["sub"], "group": bk["group"],
                         "level": bk["level"], "xlsx": rel(bk["xlsx"]), "xlsx_expected": rel(bk["json"]),
                         "native_pdf": bk["doc"]["pdf"],
                         "native_expected": rel(final / bk["sub"] / f"{bk['stem']}.pdf.json"), "pages": bk["pages"],
                         "scans": {s: {"pdf": v["pdf"], "expected": v["expected"]} for s, v in bk["scans"].items()},
                         "verification": {k: bk["verification"][k] for k in
                                          ("present_total", "present_found", "missing", "truncated", "hashes", "absent",
                                           "absent_found_in_pdf", "unexplained_text")}})
    rec = []
    for g, lv, why in RECOMMENDED_REAL_SCAN:
        bk = pick(done, g, lv)
        if bk:
            rec.append({"xlsx": rel(bk["xlsx"]), "native_pdf": bk["doc"]["pdf"], "group": g, "level": lv, "why": why})
    page_kinds: dict[str, int] = {}
    for d in d9_docs:
        for l in d["page_labels"]:
            page_kinds[l["kind"]] = page_kinds.get(l["kind"], 0) + 1
    index = {"note": "Dev. Bản quét là giả lập. Sinh bằng bench/make_excel_fake_pdf.py.",
             "severities": SEVERITIES, "seed": SEED,
             "totals": {"workbooks": len(done), "skipped": len(skipped), "native_pdfs": len(done),
                        "native_pages": sum(b["pages"] for b in done),
                        "scan_pdfs": len(done) * len(SEVERITIES),
                        "d9_pdfs": len(d9_docs), "d9_pages": sum(d["pages"] for d in d9_docs),
                        "d9_page_kinds": page_kinds},
             "triplets": triplets, "skipped": skipped, "recommended_real_scan": rec,
             "d9": [{k: d[k] for k in ("file", "labels", "pages", "class", "content_class", "edge_cases")}
                    for d in d9_docs], "d9_problems": d9_problems}
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    write_readme(out, index)
    shutil.rmtree(final, ignore_errors=True)
    out.rename(final)
    print(json.dumps(index["totals"], ensure_ascii=False))
    print("skipped:", json.dumps(skipped, ensure_ascii=False))
    print("d9 problems:", d9_problems)


if __name__ == "__main__":
    main(sys.argv[1:])
