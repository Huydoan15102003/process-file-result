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
SETS = {"est10": Path.home() / "Downloads/estimate10_src", "pdf23": Path.home() / "Downloads/data_test_doc_file/02_PDF",
        "manual": ROOT / "out/manual_dev/ui",  # a few of the sampled dev manual pages, as manual_<page id>.pdf
        "doctypes": ROOT / "out/doctypes_ui",  # a few whole files of ~/Downloads/doc_types_test (no truth: shown, not scored)
        "manual50": ROOT / "out/manual_dev/ui50"}  # the 50 pages of out/manual_dev/pages50.json in one PDF, in that order
PAGES50 = json.loads((ROOT / "out/manual_dev/pages50.json").read_text(encoding="utf-8"))

# What the screen says about each reader: what it reads, the model, GPU and time measured on the dev files
# (machine 44, RTX 5060 Ti; Qwen and Gemma on Vast), the licence, and where it stands.
# The text-layer readers (camelot, plumber) are left off the screen at the user's request (2026-11-11): it compares
# readers of page images only.
READERS = [
    ("mineru", "MinerU", "ảnh", "MinerU 4.1.7 standard (model nhỏ + VLM 1.2B)", "3,2 GB", "khoảng 3–6 giây/trang", "Apache + điều khoản (dùng nội bộ được)", "Ứng viên chính: đọc mọi loại trang, bố cục tốt, ổn định; gộp bảng khi có thanh nối"),
    ("paddle_vl", "PaddleOCR-VL", "ảnh", "PaddleOCR-VL 1.6 (0.9B), backend mặc định", "12,7 GB", "khoảng 11 giây/trang", "Apache", "Loại: vượt giới hạn GPU"),
    ("ppst", "PP-Structure", "ảnh", "PP-StructureV3, bộ nhận dạng PP-OCRv6", "6,8 GB", "khoảng 1,5 giây/trang", "Apache", "Loại: mất bảng, chữ Trung giản thể"),
    ("yomitoku", "YomiToku", "ảnh", "YomiToku 0.15.1 (model chuẩn)", "2,6 GB", "khoảng 0,7 giây/trang", "CC BY-NC-SA (phải mua)", "Loại: license"),
    ("hunyuan", "HunyuanOCR", "ảnh", "HunyuanOCR v1.0, prompt và cấu hình của LocalAI", "6,8 GB", "khoảng 14 giây/trang", "điều khoản riêng của Tencent", "Loại: cấu trúc kém, trang dày bị cắt"),
    ("hunyuan15", "HunyuanOCR 1.5", "ảnh", "HunyuanOCR 1.5 trên vLLM 0.32, cờ và ảnh của LocalAI; thêm max_pixels 4.194.304 (như v1.0), "
     "--enforce-eager, prompt doc_parse tiếng Trung chính thức", "khoảng 4,9 GB (giữ 0,4 GPU)", "khoảng 17 giây/trang (RTX 4060 Ti, không CUDA graph)", "điều khoản riêng của Tencent", "Thử 2026-11-10: cấu hình LocalAI nguyên vẹn thì lỗi hết (ảnh 8.752 token > 6.144), prompt tiếng Anh chỉ ra bố cục; với prompt chính thức thì 16/48 trang lặp hàng trống đến hết token, mất tổng (E04–E07, E10)"),
    ("hy_chat", "HunyuanOCR bản cũ (LocalAI chat)", "ảnh", "Code thật của LocalAI (chat/services/file_extractor.py) gọi HunyuanOCR v1.0 trên server localai-vllm: ảnh 300 dpi, max-model-len 6.144; câu trả lời thô từng trang",
     "khoảng 6,5 GB (giữ 0,4 GPU)", "khoảng 10 giây/trang (RTX 4060 Ti)", "điều khoản riêng của Tencent", "Thử 2026-11-10: 5/11 trang Estimate bị cắt ở giới hạn token mà LocalAI không báo; 2 lần chạy giống hệt"),
    ("hy_rag", "HunyuanOCR bản cũ (LocalAI RAG)", "ảnh", "Code thật của LocalAI (embedding/ai/utils_HunyanOCR.py): ảnh 200 dpi, chạy lại khi thấy lặp, rồi clean_text đổi bảng thành dòng chữ; đây là chữ RAG chia đoạn",
     "khoảng 6,5 GB (giữ 0,4 GPU)", "khoảng 15 giây/trang (RTX 4060 Ti)", "điều khoản riêng của Tencent", "Thử 2026-11-10: 5/11 trang bị cắt; lần chạy lại cho câu trả lời giống hệt (9/9 trang), E08 chỉ còn một ô trống"),
    ("hynew_chat", "HunyuanOCR bản cải thiện (LocalAI chat)", "ảnh", "Code LocalAI đã sửa (nhánh ocr-hunyuan-improve, chat/services/file_extractor.py): max-model-len 16.384, max_tokens 4.096; "
     "trang bị cắt thì đọc lại 1 lần với repetition_penalty 1,1, vẫn bị cắt thì bỏ phần lặp ở cuối và ghi log", "khoảng 5,7 GB (giữ 0,35 GPU)", "", "điều khoản riêng của Tencent",
     "Thử 2026-11-12, 1 lần chạy: Estimate còn 1/11 trang bị cắt (bản cũ 5/11), số đọc đúng 703/783 (bản cũ 672)"),
    ("hynew_rag", "HunyuanOCR bản cải thiện (LocalAI RAG)", "ảnh", "Code LocalAI đã sửa (nhánh ocr-hunyuan-improve, embedding/ai/utils_HunyanOCR.py): như bản chat, thêm clean_text bỏ phần lặp ở cuối và thẻ rỗng",
     "khoảng 5,7 GB (giữ 0,35 GPU)", "", "điều khoản riêng của Tencent", "Thử 2026-11-12, 1 lần chạy: Estimate không còn trang bị cắt (bản cũ 5/11), số đọc đúng 694/783 (bản cũ 569)"),
    ("hy15cur_chat", "HunyuanOCR 1.5, cấu hình hiện tại (LocalAI chat)", "ảnh", "Code LocalAI hiện tại (nhánh ocr-hunyuan-improve: đọc stream, dừng khi lặp, đọc lại 1 lần với "
     "repetition_penalty 1,1), chỉ thay model trên server bằng HunyuanOCR 1.5: prompt tiếng Anh và cờ vLLM của compose (max-model-len 16.384, max_new_tokens 4.096, "
     "0,4 GPU, max-num-seqs 1), thêm --enforce-eager (chung GPU thì không chụp được CUDA graph); vLLM 0.32; ảnh 300 dpi", "khoảng 3,6 GB (giữ 0,4 GPU)",
     "khoảng 16 giây/trang (RTX 4060 Ti, chung GPU)", "điều khoản riêng của Tencent",
     "Thử 2026-11-13, 1 lần chạy: chỉ trả về khung bố cục (layout_type + bbox), không có chữ: 0/783 số. Không thay thẳng được vào LocalAI"),
    ("hy15cur_rag", "HunyuanOCR 1.5, cấu hình hiện tại (LocalAI RAG)", "ảnh", "Như bản chat, với code RAG của LocalAI (embedding/ai/utils_HunyanOCR.py) và ảnh 300 dpi "
     "của Reader.read_file như RAG thật", "khoảng 3,6 GB (giữ 0,4 GPU)", "khoảng 15 giây/trang (RTX 4060 Ti, chung GPU)", "điều khoản riêng của Tencent",
     "Thử 2026-11-13, 1 lần chạy: chỉ trả về khung bố cục, không có chữ: 0/783 số"),
    ("hy15zh_chat", "HunyuanOCR 1.5, prompt chính thức (LocalAI chat)", "ảnh", "Như bản cấu hình hiện tại, thêm 2 thay đổi tối thiểu để 1.5 ra chữ: prompt tiếng Trung "
     "chính thức của 1.5 (cùng ý với prompt của LocalAI) và max_pixels 4.194.304 (như v1.0)", "khoảng 3,6 GB (giữ 0,4 GPU)",
     "khoảng 29 giây/trang (RTX 4060 Ti, chung GPU)", "điều khoản riêng của Tencent",
     "Thử 2026-11-13, 1 lần chạy: 624/783 số (HunyuanOCR 1.0 với code cải thiện: 724, OvisOCR3: 780); E04, E06, E07 lặp ở cả 2 lượt đọc"),
    ("hy15zh_rag", "HunyuanOCR 1.5, prompt chính thức (LocalAI RAG)", "ảnh", "Như bản chat, với code RAG của LocalAI và ảnh 300 dpi của Reader.read_file như RAG thật",
     "khoảng 3,6 GB (giữ 0,4 GPU)", "khoảng 30 giây/trang (RTX 4060 Ti, chung GPU)", "điều khoản riêng của Tencent",
     "Thử 2026-11-13, 1 lần chạy: 624/783 số (HunyuanOCR 1.0 với code cải thiện: 676, OvisOCR3: 782); câu trả lời của model giống hệt bản chat "
     "(cùng ảnh, cùng prompt); E04, E06, E07 lặp ở cả 2 lượt đọc"),
    ("ovis_chat", "OvisOCR3 (thay vào LocalAI chat)", "ảnh", "Code thật của LocalAI chat, chỉ thay HunyuanOCR bằng OvisOCR3: cùng ảnh 300 dpi xám LocalAI tạo; prompt và cài đặt của Ovis (model card); câu trả lời thô từng trang",
     "dưới 4,7 GB (giữ 0,3 GPU)", "", "Apache 2.0", "Thử 2026-11-11: Estimate không trang nào bị cắt, số và dòng bảng tốt nhất; 2 lần chạy giống hệt"),
    ("ovis_rag", "OvisOCR3 (thay vào LocalAI RAG)", "ảnh", "Code thật của LocalAI RAG, chỉ thay HunyuanOCR bằng OvisOCR3: cùng ảnh 200 dpi, cùng lần chạy lại khi lặp và clean_text của LocalAI",
     "dưới 4,7 GB (giữ 0,3 GPU)", "", "Apache 2.0", "Thử 2026-11-11: Estimate không trang nào bị cắt, số và dòng bảng tốt nhất; 2 lần chạy giống hệt"),
    ("lighton_chat", "LightOnOCR-3 1B (thay vào LocalAI chat)", "ảnh", "Code thật của LocalAI chat, chỉ thay HunyuanOCR bằng LightOnOCR-3 1B: cùng ảnh 300 dpi xám; chế độ chép chữ, temperature 0,2 (model card)",
     "dưới 4,7 GB (giữ 0,3 GPU)", "", "Apache 2.0", "Thử 2026-11-11: Estimate đủ số nhưng vỡ dòng bảng nhiều hơn Ovis; sai chữ Hán nhiều hơn HunyuanOCR; lấy mẫu ngẫu nhiên nên mỗi lần chạy khác nhau"),
    ("lighton_rag", "LightOnOCR-3 1B (thay vào LocalAI RAG)", "ảnh", "Code thật của LocalAI RAG, chỉ thay HunyuanOCR bằng LightOnOCR-3 1B: cùng ảnh 200 dpi, cùng lần chạy lại khi lặp và clean_text của LocalAI",
     "dưới 4,7 GB (giữ 0,3 GPU)", "", "Apache 2.0", "Thử 2026-11-11: Estimate đủ số nhưng vỡ dòng bảng nhiều hơn Ovis; sai chữ Hán nhiều hơn HunyuanOCR; lấy mẫu ngẫu nhiên nên mỗi lần chạy khác nhau"),
    ("ovis", "OvisOCR3", "ảnh", "OvisOCR3 0.8B trên vLLM 0.32, prompt document_markdown, temperature 0, như model card", "dưới 4,7 GB (giữ 0,3 GPU)",
     "khoảng 7 giây/trang (RTX 4060 Ti, chung GPU)", "Apache 2.0", "Thử 2026-11-10: tốt nhất (782/783 số, 201/211 dòng, 0 trang cắt); 2 lần chạy giống hệt"),
    ("lighton1b", "LightOnOCR-3 1B", "ảnh", "LightOnOCR-3 1B trên vLLM 0.32, chế độ chép chữ, temperature 0,2, như model card (lần chạy 1/3)", "dưới 4,7 GB (giữ 0,3 GPU)",
     "khoảng 9 giây/trang (RTX 4060 Ti, chung GPU)", "Apache 2.0", "Thử 2026-11-10: số rất tốt (766–783/783 qua 3 lần), dòng bảng kém hơn; lặp ký tự đến hết token ở 3/200 trang manual"),
    ("lighton4b", "LightOnOCR-3 4B", "ảnh", "LightOnOCR-3 4B trên vLLM 0.32, 400 dpi, cạnh dài 2.048 px, temperature 0,2, như model card (lần chạy 1/3)", "khoảng 11,7 GB (không chạy được với 10,1 GB)",
     "khoảng 22 giây/trang (RTX 4060 Ti)", "Apache 2.0", "Thử 2026-11-10: đọc đủ chữ nhất trên manual nhưng một mình đã gần hết giới hạn GPU; chậm"),
    ("sarashina", "Sarashina2.2-OCR", "ảnh", "Sarashina2.2-OCR 3B bằng Transformers 4.57.1 (vLLM không chạy được), như model card", "khoảng 8 GB",
     "khoảng 20 giây/trang (RTX 4060 Ti)", "MIT", "Thử 2026-11-10: chuyên tiếng Nhật, không trang nào bị cắt; khó đưa vào LocalAI vì không có vLLM"),
    ("xiaomi", "Xiaomi-OCR-0", "ảnh", "Xiaomi-OCR-0 0.8B trên vLLM 0.32, prompt chính thức (bảng OTSL đổi sang HTML), temperature 0", "dưới 4,7 GB (giữ 0,3 GPU)",
     "khoảng 4 giây/trang (RTX 4060 Ti, chung GPU)", "Apache 2.0", "Thử 2026-11-10: không trang nào bị cắt, nhưng bỏ đầu trang (số báo giá, ngày) theo prompt; kém ở trang manual có hình"),
    ("qwen27b", "Qwen 27B", "ảnh", "Qwen3.6-27B FP8 đọc ảnh trang", "khoảng 28 GB", "vài phút/trang", "Apache", "Loại: vượt giới hạn GPU"),
    ("gemma31b", "Gemma 31B", "ảnh", "Gemma 4 31B QAT w4a16 đọc ảnh trang", "khoảng 17 GB", "vài phút/trang", "Apache", "Loại: vượt giới hạn GPU"),
]
# The readers the screen shows, at the user's request (2026-11-12): HunyuanOCR as LocalAI runs it now, HunyuanOCR with the
# edited LocalAI code, and OvisOCR3 and LightOnOCR-3 1B in its place, each for chat and RAG. The others stay in READERS and
# LOAD (their outputs are kept) but are not gathered. Files: the ones with a run in out/ui/pdf_runs (the rest was moved to
# out/ui/pdf_runs_trash the same day: the Estimate files and a few manual files are kept as evidence).
SHOWN = ["hy_chat", "hy_rag", "hynew_chat", "hynew_rag", "hy15cur_chat", "hy15cur_rag", "hy15zh_chat", "hy15zh_rag", "ovis_chat", "ovis_rag", "lighton_chat", "lighton_rag"]
# score.json of each reader (bench scorers: numbers, rows, total groups against the file's own truth)
SCORES = {"camelot": "out/textlayer/camelot_auto", "plumber": "out/textlayer/plumber",
          "mineru": "out/mineru/mineru_std_ocr", "paddle_vl": "out/paddle/vl16_r1", "ppst": "out/paddle/ppst_v6_r1",
          "yomitoku": "out/yomitoku/std_r1", "hunyuan": "out/hunyuan/r1"}
HY15 = "out/hunyuan/v15_docparse_r1"  # out/hunyuan/score15.py: its own format, by file stem
# out/ocr_cand/score.py: score.json by file stem; LocalAI's own code run on the Estimate files (out/localai_hy)
CAND = {"ovis": "out/ocr_cand/ovis_r1", "lighton1b": "out/ocr_cand/lighton1b_r1", "lighton4b": "out/ocr_cand/lighton4b_r1",
        "sarashina": "out/ocr_cand/sarashina_r1", "xiaomi": "out/ocr_cand/xiaomi_r1",
        "hy_chat": "out/localai_hy/run1/chat", "hy_rag": "out/localai_hy/run1/rag"}
LOCALAI = {"est10": "out/localai_hy/run1", "pdf23": "out/localai_hy/pdf23_r1", "manual": "out/localai_hy/manual_dev_r1",
           "doctypes": "out/localai_hy/doctypes_r1", "manual50": "out/localai_hy/manual_dev_r1"}
# other models put in HunyuanOCR's place inside LocalAI's own code (out/ocr_cand/run_doctypes.sh, run_manual_swap.sh,
# run_pdf_screen.sh), and HunyuanOCR with the edited LocalAI code (hynew: run_pdf_screen.sh, with run_localai_patch.sh's files)
SWAPPED = {m: {"est10": f"out/localai_hy/est10_{m}", "pdf23": f"out/localai_hy/pdf23_{m}", "manual": f"out/localai_hy/manual4_{m}",
               "doctypes": f"out/localai_hy/doctypes_{m}", "manual50": f"out/localai_hy/manual50_{m}_r1"} for m in ("ovis", "lighton")}
SWAPPED["hynew"] = {s: f"out/localai_hy/hynew_{'manual' if s == 'manual50' else s}" for s in ("est10", "pdf23", "manual", "doctypes", "manual50")}
# HunyuanOCR 1.5 in v1.0's place under the current LocalAI code (2026-11-13, the LocalAI session's run_new3.sh): hy15cur with
# LocalAI's prompt and compose flags as they are, hy15zh with 1.5's official prompt and max_pixels 4,194,304; Estimate only
SWAPPED.update({m: {s: f"out/localai_hy/{m}_{s}" for s in ("est10", "pdf23", "manual", "doctypes", "manual50")} for m in ("hy15cur", "hy15zh")})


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


def hunyuan15(pdf, set_, stem, pages):
    return md_pages(ROOT / HY15 / set_, stem, "page.md") or None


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


def candidate(rid: str):
    def load(pdf, set_, stem, pages):
        if set_ in ("manual", "manual50"):  # one sampled page per PDF: <run>/manual/<page id>/page.md
            fs = [ROOT / CAND[rid] / "manual" / pid / "page.md" for pid in (PAGES50 if set_ == "manual50" else [stem.removeprefix("manual_")])]
            return {i: md_blocks(f.read_text(encoding="utf-8")) for i, f in enumerate(fs, 1) if f.exists()} or None
        return md_pages(ROOT / CAND[rid] / set_, stem, "page.md") or None
    return load


def localai(mode: str, runs: dict = LOCALAI):
    """LocalAI's own output per page: chat, the raw answer of each page's call (one call per page, in order);
    RAG, the cleaned text it passes on, cut at its <!-- page_N --> marks."""
    def load(pdf, set_, stem, pages):
        if set_ == "manual50":  # one LocalAI run per page: page i of the PDF is the i-th page id
            got = {i: one(ROOT / runs.get(set_, "-") / mode / pid) for i, pid in enumerate(PAGES50, 1)}
            return {i: g.get(1, []) for i, g in got.items() if g is not None} or None
        return one(ROOT / runs.get(set_, "-") / mode / stem.removeprefix("manual_"))

    def one(d):
        if not d.exists():
            return None
        if mode == "chat":
            calls = [c for c in json.loads((d / "calls.json").read_text(encoding="utf-8"))["calls"] if "raw" in c]
            return {p: md_blocks(c["raw"] or "") for p, c in enumerate(calls, 1)}
        parts = re.split(r"<!-- page_(\d+) -->\n?", (d / "final.txt").read_text(encoding="utf-8"))
        return {int(n): md_blocks(t) for n, t in zip(parts[1::2], parts[2::2])}
    return load


LOAD = {"camelot": camelot, "plumber": plumber, "mineru": mineru, "paddle_vl": paddle_vl, "ppst": ppst,
        "yomitoku": yomitoku, "hunyuan": hunyuan, "hunyuan15": hunyuan15, "qwen27b": qwen27b, "gemma31b": page_blocks_run("out/models/gemma4_31b_qat_r1"),
        "hy_chat": localai("chat"), "hy_rag": localai("rag"),
        **{f"{m}_{mode}": localai(mode, SWAPPED[m]) for m in SWAPPED for mode in ("chat", "rag")}, **{k: candidate(k) for k in ("ovis", "lighton1b", "lighton4b", "sarashina", "xiaomi")}}


def score(rid: str, key: str, stem: str = "", set_: str = "") -> dict | None:
    """The reader's score for this file from its score.json (Qwen and LocalAI: the baselines in any of them;
    Gemma: bench.score_page_blocks, the read shown, pages added up)."""
    if rid == "gemma31b":
        f = ROOT / "out/models/gemma4_31b_qat_r1/score.json"
        reads = [x for x in json.loads(f.read_text(encoding="utf-8"))["files"].get(stem.strip(), []) if x.get("chosen")] if f.exists() else []
        add = lambda k: "/".join(str(sum(int(x[k].split("/")[i]) for x in reads)) for i in (0, 1))
        return {"numbers": add("numbers"), "rows": add("rows")} if reads else None
    if rid == "hunyuan15":
        f = ROOT / HY15 / "score15.json"
        r = json.loads(f.read_text(encoding="utf-8"))["files"].get(stem) if f.exists() else None
        return {k: r[k] for k in ("numbers", "rows", "groups_in_one_row") if r and k in r} or None
    if set_ == "doctypes":
        return None
    swapped = next((m for m in SWAPPED if rid.startswith(m + "_")), None)
    if set_ == "manual50":  # numbers of each page's text layer found, added up over the pages scored
        d = (f"{SWAPPED[swapped][set_]}/{rid.split('_')[1]}" if swapped else f"{LOCALAI[set_]}/{rid[3:]}" if rid.startswith("hy_")
             else CAND.get(rid))
        f = ROOT / d / "score.json" if d else None
        if not f or not f.exists():
            return None
        files = json.loads(f.read_text(encoding="utf-8"))["files"]
        rs = [files[p] for p in PAGES50 if p in files and "numbers" in files[p]]
        return {"numbers": f"{sum(r['numbers_found'] for r in rs)}/{sum(r['numbers'] for r in rs)}"} if rs else None
    if rid in CAND or swapped:
        f = ROOT / (f"{SWAPPED[swapped][set_]}/{rid.split('_')[1]}" if swapped else f"{LOCALAI[set_]}/{rid[3:]}" if rid.startswith("hy_") else CAND[rid]) / "score.json"
        r = json.loads(f.read_text(encoding="utf-8"))["files"].get(stem.removeprefix("manual_")) if f.exists() else None
        if set_ == "manual":  # truth: the page's own text layer, numbers only
            return {"numbers": f"{r['numbers_found']}/{r['numbers']}"} if r else None
        return {k: r[k] for k in ("numbers", "rows", "groups_in_one_row") if r and k in r} or None
    folder, field = (SCORES.get(rid), "reader") if rid in SCORES else ("out/yomitoku/std_r1", {"qwen27b": "qwen27b"}.get(rid))
    f = ROOT / folder / "score.json" if folder and field else None
    if not f or not f.exists():
        return None
    r = (json.loads(f.read_text(encoding="utf-8"))["files"].get(key) or {}).get(field)
    return {k: r[k] for k in ("numbers", "rows", "groups_in_one_row") if isinstance(r, dict) and k in r} or None


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    on_screen = {json.loads(p.read_text(encoding="utf-8"))["file"] for p in (ROOT / "out/ui/pdf_runs").glob("*/meta.json")}
    for set_, src in SETS.items():
        for i, pdf in enumerate(sorted(src.rglob("*.pdf")), 1):
            if pdf.name == "h10_password.pdf" or pdf.name not in on_screen:  # only the files the screen lists
                continue
            stem, key = pdf.stem, (f"E{i:02d}" if set_ == "est10" else pdf.stem)
            import pypdfium2 as pdfium
            pages = len(pdfium.PdfDocument(str(pdf)))
            readers = []
            for rid, name, kind, model, gpu, speed, lic, verdict in sorted((r for r in READERS if r[0] in SHOWN), key=lambda r: SHOWN.index(r[0])):
                try:
                    got = LOAD[rid](pdf, set_, stem, pages)
                except Exception as e:  # a reader's output that cannot be taken in: said on the screen
                    got, note = None, f"{type(e).__name__}: {e}"[:200]
                else:
                    note = None
                reads = None
                if got is not None:
                    reads = [check_reads(p, [{"answer": json.dumps({"blocks": got.get(p, [])}, ensure_ascii=False)}], "sales") for p in range(1, pages + 1)]
                    for pg in reads:
                        pg["runs"][0].pop("answer", None)
                    if kind == "lớp chữ" and not got:
                        note = "File không có lớp chữ (scan): các công cụ đọc lớp chữ không đọc được."
                readers.append({"id": rid, "name": name, "kind": kind, "model": model, "gpu": gpu, "speed": speed, "license": lic,
                                "verdict": verdict, "score": score(rid, key, stem, set_),"note": note or ("Chưa chạy trên file này." if reads is None else None),
                                "page_reads": reads})
            (OUT / f"{pdf.name}.json").write_text(json.dumps({"file": pdf.name, "pages": pages, "readers": readers}, ensure_ascii=False), encoding="utf-8")
            print(pdf.name, " ".join(f"{r['id']}:{'✓' if r['page_reads'] else '–'}" for r in readers), flush=True)


if __name__ == "__main__":
    main()
