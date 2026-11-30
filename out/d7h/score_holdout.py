"""D7 on the unopened scan set: score the 26 pages of bench/d7_holdout_pages.txt (HunyuanOCR and OvisOCR3, read
through LocalAI's RAG reading code) against data/_answer_key/excel_holdout, with the locked scoring code
(bench.eval_d7_ocr, bench.analyze_d7_ocr, bench.eval_d6_tools) used as it is.

    .venv/bin/python out/d7h/score_holdout.py      -> out/d7h/scores.json, tables on stdout

The holdout answer (expected_pdf/<name>.pdf.json) lists must_appear[] = {sheet, addr, text} only. It is turned into
the dev answer shape (present[] of the native PDF answer, as bench/make_excel_fake_pdf builds it) like this:
    text      must_appear.text (the text printed in the PDF; the answer checked each one with pdftotext)
    source    "cell" for items with an addr (text boxes and header / footer items are not cells: left out, as dev)
    type      the cell's type in the workbook answer (expected/<file>.json); type_if_recalculated when the answer
              gives it (the PDF shows the recalculated value: formulas without a cached value are 'empty-cached')
    table_id  the index of the workbook answer's tables[] entry whose range holds the cell (same sheet), as dev
              takes tables[].id (holdout tables have no id)
    pages     measured as the dev answer measured them: bench.make_excel_fake_pdf.find_text on the native PDF
              (data/holdout_excel/pdf/<name>.pdf, pdftotext raw / default / layout); the scan is that PDF rendered
              page by page (answer gen/pdfs.py make_scan), so scan page N = native page N
Then bench.eval_d6_tools.cells / cut_by_columns, bench.eval_d7_ocr (text, numbers, tables) and
bench.analyze_d7_ocr.analyse_page, unchanged.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from bench.analyze_d7_ocr import analyse_page, report  # noqa: E402
from bench.eval_d6_tools import KEYS, cells, cut_by_columns, norm, tables  # noqa: E402
from bench.eval_d7_ocr import md_tables  # noqa: E402
from bench.make_excel_fake_pdf import find_text, inside, parse_ranges, pdf_pages_text, visible_part  # noqa: E402
from ingest.quote_checks import _label_words  # noqa: E402

KEY = ROOT / "data" / "_answer_key" / "excel_holdout"
NATIVE = ROOT / "data" / "holdout_excel" / "pdf"
RUNS = ROOT / "out" / "localai_hy"
MODELS = {"hy": "HunyuanOCR", "ovis": "OvisOCR3"}
OUT = ROOT / "out" / "d7h"


def page_list() -> list[tuple[str, int]]:
    out = []
    for line in (ROOT / "bench" / "d7_holdout_pages.txt").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            stem, *pages = line.split()
            out += [(stem, int(p)) for p in pages]
    return out


def answer_for(base: str) -> tuple[dict, dict]:
    """The holdout answer of one file in the dev present[] shape, and notes on the conversion."""
    spec = json.loads((KEY / "expected_pdf" / f"{base}.pdf.json").read_text(encoding="utf-8"))
    wb_file = next((KEY / "expected").glob(f"{base}.*.json"))
    wb = json.loads(wb_file.read_text(encoding="utf-8"))
    types = {(s["name"], c["addr"]): c.get("type_if_recalculated", c["type"]) for s in wb["sheets"] for c in s["cells"]}
    tbl = [(i, t["sheet"], parse_ranges(t["range"])) for i, t in enumerate(wb.get("tables") or []) if t.get("range")]
    by_mode = {m: [norm(p) for p in pdf_pages_text(NATIVE / f"{base}.pdf", m)] for m in ("raw", "default", "layout")}
    present, note = [], Counter()
    for it in spec["must_appear"]:
        if not it.get("addr") or not it.get("text"):
            note["not_a_cell"] += 1
            continue
        how, pages = find_text(it["text"], by_mode)
        x = {"sheet": it["sheet"], "addr": it["addr"], "text": it["text"], "source": "cell",
             "type": types.get((it["sheet"], it["addr"])),
             "table_id": next((f"T{i}" for i, sh, rg in tbl if sh == it["sheet"] and inside(it["addr"], rg)), None),
             "found": how, "pages": pages}
        if how == "missing":
            part, pg = visible_part(it["text"], by_mode)
            if part:
                x.update(found="truncated", pages=pg, visible_text=part)
        if it.get("note"):
            x["note"] = it["note"]
        note["found_" + x["found"]] += 1
        note["type_" + str(x["type"])] += 1
        present.append(x)
    return {"present": present, "pages": spec["pages"]}, dict(note)


def eval_page(text: str, cs: list[dict]) -> tuple[dict, list[str]]:
    """bench.eval_d7_ocr.main's per-page scoring, repeated as it is (it only runs on the dev picks)."""
    s = dict.fromkeys(KEYS, 0)
    tb = md_tables(text)
    blob = norm(text)
    loose = unicodedata.normalize("NFKC", text)
    miss_num = []
    for c in cs:
        if c.get("type") == "text":
            s["text"] += 1
            s["text_ok"] += c["n"] in blob
        if c.get("type") == "number" and sum(ch.isdigit() for ch in c["n"]) >= 3:
            s["num"] += 1
            ok = bool(re.search(r"(?<![\d.,])" + re.escape(c["n"]) + r"(?![\d.,])", loose))
            s["num_ok"] += ok
            if not ok:
                miss_num.append(f"{c['sheet']}!{c['addr']} {c['text']}")
    tcells = [(ti, ri, ci, norm(v)) for ti, t in enumerate(tb) for ri, row in enumerate(t["rows"])
              for ci, v in enumerate(row)]
    tables([c for c in cs if len(c["pages"]) == 1], tcells, s)
    return s, miss_num


def sanity(cs: list[dict], native_loose: str) -> dict:
    """Answer cells that the native page itself does not hold the way the metric looks for them (scoring check only:
    nothing is changed in the metrics)."""
    out = {"num_not_token_on_native": [], "multi_page": 0}
    for c in cs:
        if len(c["pages"]) > 1:
            out["multi_page"] += 1
        if c.get("type") == "number" and sum(ch.isdigit() for ch in c["n"]) >= 3:
            if not re.search(r"(?<![\d.,])" + re.escape(c["n"]) + r"(?![\d.,])", native_loose):
                out["num_not_token_on_native"].append(f"{c['sheet']}!{c['addr']} {c['text']} pages={c['pages']}")
    return out


def main() -> None:
    words = _label_words("sales")
    plist = page_list()
    answers, conv, left_out, cell_dump, native_text = {}, {}, {}, {}, {}
    for stem, _ in plist:
        base = stem.removesuffix("_scan")
        if base in answers:
            continue
        answers[base], conv[base] = answer_for(base)
        cut = cut_by_columns(answers[base])
        if cut:
            left_out[base] = cut
        native_text[base] = [unicodedata.normalize("NFKC", p) for p in pdf_pages_text(NATIVE / f"{base}.pdf", "layout")]
    out = {"answer_conversion": conv, "left_out_files": left_out}
    for m, name in MODELS.items():
        blocks = {}
        for part in ("main", "left_out"):  # left_out: the same scoring on the pages the wide-sheet rule leaves out
            tot = Counter()
            etot = dict.fromkeys(KEYS, 0) | {"pages": 0, "cut": 0, "seconds": 0.0, "missing": 0}
            pairs, per = Counter(), {}
            for stem, pg in plist:
                base = stem.removesuffix("_scan")
                if (base in left_out) != (part == "left_out"):
                    continue
                pname = f"{stem}__p{pg}"
                d = RUNS / f"d7h_{m}" / "rag" / pname
                if not (d / "final.txt").exists():
                    etot["missing"] += 1
                    continue
                calls = json.loads((d / "calls.json").read_text(encoding="utf-8"))
                cutc = sum(c.get("finish") not in (None, "stop") for c in calls["calls"] if "finish" in c)
                text = (d / "final.txt").read_text(encoding="utf-8")
                cs = [c for c in cells(answers[base]) if pg in c["pages"]]
                cell_dump.setdefault(pname, cs)
                r = analyse_page(text, cs, words, md_tables)
                s, miss = eval_page(text, cs)
                tot.update(r["counts"])
                pairs.update(r["digit_pairs"])
                tot["pages"] += 1
                for k in KEYS:
                    etot[k] += s[k]
                etot["pages"] += 1
                etot["cut"] += bool(cutc)
                etot["seconds"] += calls.get("sec") or 0
                per[pname] = {**r, "eval": s, "group": stem[0], "cut": cutc, "sec": calls.get("sec"),
                              "missed_numbers": miss, "answer_cells": len(cs),
                              "sanity": sanity(cs, native_text[base][pg - 1])}
                if part == "left_out":
                    per[pname]["left_out"] = f"sheet wider than the paper: {left_out[base]}"
            etot["sec_per_page"] = round(etot["seconds"] / etot["pages"], 1) if etot["pages"] else None
            if part == "main":
                tot["left_out"] = sum(stem.removesuffix("_scan") in left_out for stem, _ in plist)
            blocks[part] = {"model": name, "level": "holdout" if part == "main" else "holdout_left_out",
                            "total": dict(tot), "eval_total": etot, "digit_pairs": dict(pairs), "pages": per}
        out[m] = blocks["main"] | {"left_out_pages": blocks["left_out"]}
    (OUT / "scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("left out:", left_out)
    print("conversion:", json.dumps(conv, ensure_ascii=False))
    pc = lambda a, b: f"{a}/{b}" if b else "–"
    for part in ("main", "left_out"):
        rows = {m: (out[m] if part == "main" else out[m]["left_out_pages"]) for m in MODELS}
        print(f"\n== {part} ==")
        print("| Model | Trang | Trang bị cắt | Giây/trang | Chữ | Số ≥3 chữ số | Ô bảng khớp | Bảng tìm thấy | Tách | Gộp | Hàng | Cột |")
        for m, r in rows.items():
            x = r["eval_total"]
            print(f"| {r['model']} | {x['pages']} | {x['cut']} | {x['seconds'] / max(x['pages'], 1):.1f} | "
                  f"{pc(x['text_ok'], x['text'])} | {pc(x['num_ok'], x['num'])} | {pc(x['tb_cells_ok'], x['tb_cells'])} | "
                  f"{pc(x['tb_found'], x['tb_tables'])} | {x['tb_split']} | {x['tb_merged']} | "
                  f"{pc(x['tb_row_ok'], x['tb_row_pairs'])} | {pc(x['tb_col_ok'], x['tb_col_pairs'])} |")
        report(rows)

if __name__ == "__main__":
    main()
