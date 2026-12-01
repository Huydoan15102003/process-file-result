"""D6 / D7 pages for the /days page: each PDF page as an image, beside what each reader returned and how it scored.

    .venv/bin/python -m bench.build_d67_view [d6]
        -> out/d67_view/d6/{summary.json, <key>.json, pages/<key>.png, raw/<tool>/<key>.json}

D6: the pages of CASES (one per kind of page) of the native PDFs (data/excel_fake/pdf/index.json), every tool of bench/run_d6_tools
(out/d6_tools/<tool>/), scored with the rules of bench/eval_d6_tools on the cells of that page. A cell the answer
puts on several pages (its text is printed on each) is shown on the first and counts as found when found on any.
On the page, text cells are found as text, number cells as a whole token (all numbers, short ones too); the
totals of bench/eval_d6_tools only count numbers of 3 digits or more. Each page also keeps the boxes each tool
gave (to draw the page again from them) and the tool's raw output for that page. The sheets of a page come from the
answer: the PDF itself does not name them.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

from bench.eval_d6_tools import KEYS, OUT as D6, cells, cut_by_columns, norm, page_boxes, position, tables
from bench.run_d6_tools import TOOLS as D6_TOOLS

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "excel_fake" / "pdf"
OUT = ROOT / "out" / "d67_view"
DPI = 80  # page images only for looking at

# The pages shown for D6: one per kind of page, picked by what the page holds (from the answer: tables, sheets,
# text boxes, cells printed short), not by how the tools did on it; files with a sheet wider than the paper are
# left out (bench.eval_d6_tools.cut_by_columns)
CASES = [
    ("core/C3_造園工事見積書", 1, "Báo giá kẻ khung: 2 bảng xếp chồng, tiểu kế, giảm giá số âm"),
    ("core/C4_空調保守見積書_方眼紙", 1, "Báo giá trên 方眼紙: 2 bảng đặt cạnh nhau, text box"),
    ("d2_basic/D4_マンション管理費按分", 1, "3 bảng trên một trang"),
    ("d3_complex/C7_展示会ブース施工_御見積書", 1, "Báo giá nhiều khối: 5 bảng trên một trang"),
    ("d3_complex/C5_オフィス移転_御見積書", 1, "2 bảng liền nhau có đường nối (ô gộp trải ngang qua cả hai bảng)"),
    ("d3_complex/C4_設備定期点検見積書", 1, "2 bảng sát nhau, không có cột trống ngăn"),
    ("d3_complex/C6_厨房機器リース_御見積書", 2, "Sheet dài sang trang 2: phần tiếp của báo giá"),
    ("core/B1_文具商品マスタ", 1, "Danh sách sản phẩm, bảng không kẻ khung"),
    ("d2_basic/D2_フィットネス勤務集計", 2, "Bảng chấm công: giờ dạng 06:00, tiêu đề nhiều cột hẹp"),
    ("d2_basic/C1_Translation_Invoice", 1, "Hoá đơn tiếng Anh"),
    ("core/C2_ケータリング請求書", 2, "Hoá đơn trang 2: bảng chi tiết không kẻ khung"),
    ("d2_basic/C3_貸会議室利用明細", 1, "Ô in thiếu: chữ bị cắt, số in thành ###"),
    ("d3_complex/D3_農産物出荷実績_ピボット", 1, "Bảng tổng hợp (pivot)"),
    ("core/A4_経費精算規程", 1, "Văn bản quy định trên 方眼紙, text box"),
    ("core/D4_家具製作見積ルールブック", 1, "Trang trộn: bảng, văn bản, text box trên một sheet"),
    ("d4_formula/C4_工事原価管理表_東町公民館", 1, "File 4 sheet: sheet tổng hợp (trang 1)"),
    ("d4_formula/C4_工事原価管理表_東町公民館", 2, "File 4 sheet: sheet chi tiết 土工事 (trang 2)"),
]


def render(pdf: Path, n: int, dest: Path) -> None:
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(n), "-l", str(n), "-png", str(pdf), f"{t}/p"], check=True)
        shutil.move(next(Path(t).glob("p*.png")), dest)  # /tmp may be another device


def page_blobs(p: dict) -> tuple[str, str, list]:
    tcells = [(ti, ri, ci, norm(v)) for ti, t in enumerate(p.get("tables") or [])
              for ri, row in enumerate(t["rows"]) for ci, v in enumerate(row)]
    raw = [p.get("text") or ""] + [w["text"] for w in p.get("words") or []] + \
        [str(v) for t in p.get("tables") or [] for r in t["rows"] for v in r]
    return "\n".join(norm(x) for x in raw), unicodedata.normalize("NFKC", "\n".join(raw)), tcells


def found(c: dict, blob: str, loose: str) -> bool:
    if c.get("type") == "number":
        return bool(re.search(r"(?<![\d.,])" + re.escape(c["n"]) + r"(?![\d.,])", loose))
    return c["n"] in blob


def raw_page(tool: str, raw: dict, pg: int) -> dict:
    """The part of a tool's raw output (out/d6_tools/<tool>/<sub>/<file>.raw.json) that belongs to page pg."""
    if tool in ("pypdfium2", "pdfplumber"):
        return next((x for x in raw.get("pages") or [] if x["page"] == pg), {})
    if tool == "camelot":
        return {"origin": raw.get("origin"), "tables": [x for x in raw.get("tables") or [] if x["page"] == pg]}
    if tool == "pdf_pages":
        return {"route": next((x for x in raw.get("routes") or [] if x["page"] == pg), None),
                "blocks": next((x["blocks"] for x in raw.get("pages") or [] if x["page"] == pg), [])}
    if tool == "docling":  # every item with a box on the page, as DoclingDocument writes it (refs point into the file)
        on = lambda it: any(pr.get("page_no") == pg for pr in it.get("prov") or [])
        return {"page": (raw.get("pages") or {}).get(str(pg)),
                **{k: [it for it in raw.get(k) or [] if on(it)] for k in ("texts", "tables", "pictures", "key_value_items", "form_items")}}
    return {}


def build_d6() -> None:
    out = OUT / "d6"
    if out.exists():
        shutil.rmtree(out)
    (out / "pages").mkdir(parents=True)
    for tool in D6_TOOLS:
        (out / "raw" / tool).mkdir(parents=True, exist_ok=True)
    triplets = {t["id"]: t for t in json.loads((PDF / "index.json").read_text(encoding="utf-8"))["triplets"]}
    f = D6 / "checks.json"
    checks = json.loads(f.read_text(encoding="utf-8"))["fails"] if f.exists() else []
    files = []
    for fid in dict.fromkeys(c[0] for c in CASES):
        t = triplets[fid]
        stem = Path(t["native_pdf"]).stem
        answer = json.loads((ROOT / t["native_expected"]).read_text(encoding="utf-8"))
        assert not cut_by_columns(answer), fid
        cs = cells(answer)
        res, raws = {}, {}
        for tool in D6_TOOLS:
            f = D6 / tool / t["sub"] / f"{stem}.json"
            res[tool] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"ERROR": "chưa chạy"}
            f = D6 / tool / t["sub"] / f"{stem}.raw.json"
            raws[tool] = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        f = D6 / "excel_map" / t["sub"] / f"{stem}.json"
        excel_map = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        f = D6 / "store" / t["sub"] / f"{stem}.json"  # the structured output (ingest/pdf_store.py via bench.eval_d6_store)
        store = json.loads(f.read_text(encoding="utf-8")) if f.exists() else None
        blobs = {tool: {p["page"]: page_blobs(p) for p in r.get("pages") or []} for tool, r in res.items()}
        for _, pg, case in [c for c in CASES if c[0] == fid]:
            key = f"{t['sub']}__{stem}__p{pg}"
            here = [c for c in cs if c["pages"] and c["pages"][0] == pg]
            one = [c for c in here if len(c["pages"]) == 1]
            tools = {}
            for tool, r in res.items():
                p = next((x for x in r.get("pages") or [] if x["page"] == pg), {})
                miss = []
                text_ok = num_ok = 0
                for c in here:
                    ok = any(found(c, *blobs[tool].get(q, ("", "", []))[:2]) for q in c["pages"])
                    if c.get("type") == "number":
                        num_ok += ok
                    else:
                        text_ok += ok
                    if not ok:
                        miss.append(f"{c['sheet']}!{c['addr']}")
                s = dict.fromkeys(KEYS, 0)
                v = {"text_ok": text_ok, "num_ok": num_ok, "missing": miss, "error": r.get("ERROR"),
                     "text": p.get("text") or "", "tables": [tb["rows"] for tb in p.get("tables") or []],
                     "unit": r.get("unit"), "words": [[*w["bbox"], w["text"]] for w in p.get("words") or []],
                     "tboxes": [{"bbox": tb.get("bbox"), "cells": tb.get("cells"), "edges": tb.get("edges")}
                                for tb in p.get("tables") or []]}
                (out / "raw" / tool / f"{key}.json").write_text(
                    json.dumps(raw_page(tool, raws[tool], pg), ensure_ascii=False, indent=1, default=str), encoding="utf-8")
                if tool == "pdf_pages":
                    blocks = raw_page(tool, raws[tool], pg).get("blocks") or []
                    tno = {bi: n + 1 for n, bi in enumerate(i for i, x in enumerate(blocks) if x["type"] == "table")}
                    # the cells where Camelot and pdfplumber read a ruled table differently
                    v["flags"] = [{"table": tno[bi], **d} for bi, bl in enumerate(blocks) if bi in tno for d in bl.get("diffs") or []]
                    # the Excel cell of every table cell, and its flags (ingest/pdf_excel.py via bench.eval_d6_excel_map)
                    mp = (excel_map.get(str(pg)) or {}) if excel_map else {}
                    v["excel_sheet"] = mp.get("sheet")
                    v["excel"] = [(mp.get("blocks") or [None] * len(blocks))[bi] and mp["blocks"][bi]["excel"] for bi in tno]
                    v["excel_flags"] = [{"table": tno.get(f["block"]), **f} for f in mp.get("flags") or []]
                    # the arithmetic checks of ingest/page_checks.py that fail on this page (bench.eval_d6_checks)
                    v["checks"] = [{"table": tno.get(f["block"]), **{k: f[k] for k in f if k not in ("file", "page", "row_text")}}
                                   for f in checks if f["file"] == t["id"] and f["page"] == pg]
                    sp = next((x for x in (store or {}).get("pages") or [] if x["page"] == pg), None)
                    if sp:  # the page as later steps get it: tables with named columns, values with source and status
                        used = {i for b in sp["blocks"] for r in b["records"] for x in r["values"].values() for i in x.get("flags", [])}
                        used |= {i for b in sp["blocks"] for i in b.get("header_flags", [])}
                        v["store"] = {**sp, "flags": {x["id"]: x for x in store["flags"] if x["id"] in used}}
                if any(page_boxes(x) for x in r.get("pages") or []):
                    position(one, page_boxes(p), s)
                    v["pos"] = {"cells": s["pos_cells"], "placed": s["pos_placed"], "row_pairs": s["pos_row_pairs"],
                                "row_ok": s["pos_row_ok"], "col_pairs": s["pos_col_pairs"], "col_ok": s["pos_col_ok"]}
                if tool != "pypdfium2":
                    v["struct"] = tables(one, blobs[tool].get(pg, ("", "", []))[2], s)
                tools[tool] = v
            render(ROOT / t["native_pdf"], pg, out / "pages" / f"{key}.png")
            sheets = list(dict.fromkeys(c["sheet"] for c in one or here))  # a text printed on many pages names many sheets
            size = next((x for x in res["pypdfium2"].get("pages") or [] if x["page"] == pg), {})
            page = {"key": key, "id": t["id"], "page": pg, "pages": t["pages"], "title": answer.get("title"), "case": case,
                    "w": size.get("width"), "h": size.get("height"), "sheets": sheets,
                    "printed_sheets": answer.get("printed_sheets"),
                    "img": f"d6/pages/{key}.png",
                    "cells": [{"addr": f"{c['sheet']}!{c['addr']}", "text": c.get("visible_text") or c["text"],
                               "type": c.get("type"), "table": c.get("table_id")} for c in here],
                    "tools": tools}
            (out / f"{key}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
            files.append({"key": key, "id": t["id"], "page": pg, "cells": len(here), "sheets": sheets, "case": case})
        print(t["id"], t["pages"], flush=True)
    scores, emap, ch, st = D6 / "scores.json", D6 / "excel_map" / "scores.json", D6 / "checks.json", D6 / "store" / "scores.json"
    load = lambda f: json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    (out / "summary.json").write_text(json.dumps({
        "files": files, "totals": {k: v["total"] for k, v in load(scores).items()},
        "excel_map": load(emap), "checks": load(ch).get("totals", {}),
        "store": load(st).get("groups", {})}, ensure_ascii=False), encoding="utf-8")


D7H = ROOT / "out" / "d7h"
D7_RUNS = {"hy": ROOT / "out" / "localai_hy" / "d7h_hy" / "rag", "ovis": ROOT / "out" / "localai_hy" / "d7h_ovis" / "rag"}
GROUPS = {"A": "văn bản", "B": "danh sách", "C": "hoá đơn / báo giá / đơn hàng", "D": "trộn bảng và văn bản"}


def ocr_blocks(text: str) -> list[dict]:
    """final.txt as text blocks and tables (markdown or HTML), in order; nothing else of it is rendered as HTML."""
    from ingest.pdf_pages import html_rows
    out, buf, md = [], [], []

    def flush_text():
        t = "\n".join(buf).strip()
        if t:
            out.append({"type": "text", "text": t})
        buf.clear()

    def flush_md():
        if md:
            out.append({"type": "table", "rows": [r for r in md if not all(re.fullmatch(r":?-{3,}:?", c) for c in r if c)]})
        md.clear()

    for part in re.split(r"(<table.*?</table>)", text, flags=re.S):
        if part.startswith("<table"):
            flush_md(); flush_text()
            out.append({"type": "table", "rows": html_rows(part)})
            continue
        for line in part.splitlines():
            st = line.strip()
            if st.startswith("|") and st.endswith("|"):
                flush_text()
                md.append([c.strip() for c in st[1:-1].split("|")])
            else:
                flush_md()
                if not re.fullmatch(r"<!--.*-->", st):
                    buf.append(line)
    flush_md(); flush_text()
    return out


# Measured on top of the 26 pages: scans of workbooks where two tables sit side by side, joined by bordered merged
# cells (the joined tables of D3 / D6), read by both models through LocalAI at the medium scan level
# (out/localai_hy/d7_*_medium) and scored by bench.eval_d7_ocr (out/d7/scores.json)
D7_EXTRA = ["d3_complex__C5_オフィス移転_御見積書__p1", "d3_complex__C6_厨房機器リース_御見積書__p1", "d3_complex__B4_生徒名簿_部活動__p1"]
D7_EXTRA_NAME = "bảng có đường nối"


def build_d7_extra(out: Path) -> list[dict]:
    sc = json.loads((ROOT / "out" / "d7" / "scores.json").read_text(encoding="utf-8"))
    files = []
    for key in D7_EXTRA:
        models = {}
        for m in D7_RUNS:
            d = ROOT / "out" / "localai_hy" / f"d7_{m}_medium" / "rag" / key
            text = (d / "final.txt").read_text(encoding="utf-8")
            calls = json.loads((d / "calls.json").read_text(encoding="utf-8"))
            r = sc[f"{m}_medium"]["pages"][key]
            # the same keys as the 26 pages; this scorer does not sort the misses by kind, so they are one count
            c = {"text": r["text"], "text_miss": r["text"] - r["text_ok"], "num": r["num"], "num_miss": r["num"] - r["num_ok"],
                 **{k: v for k, v in r.items() if k.startswith("tb_")}}
            models[m] = {"text": text, "blocks": ocr_blocks(text), "counts": c, "examples": {"num_miss": r.get("missed_numbers", [])},
                         "sec": calls.get("sec"), "cut": sum(x.get("finish") not in (None, "stop") for x in calls.get("calls", []) if "finish" in x),
                         "wrong": c["text_miss"] + c["num_miss"]}
        render(ROOT / "out" / "d7" / "in" / "medium" / f"{key}.pdf", 1, out / "pages" / f"{key}.png")
        name, pg = key.split("__")[1], int(key.rsplit("__p", 1)[1])
        page = {"key": key, "file": name, "page": pg, "group": name[0], "group_name": GROUPS.get(name[0], ""), "main": False,
                "extra": D7_EXTRA_NAME, "img": f"d7/pages/{key}.png", "models": models}
        (out / f"{key}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
        files.append({"key": key, "file": name, "page": pg, "group": name[0], "main": False, "extra": D7_EXTRA_NAME,
                      "merged": {m: v["counts"].get("tb_merged", 0) for m, v in models.items()},
                      "wrong": {m: v["wrong"] for m, v in models.items()}})
        print(key, flush=True)
    return files


def build_d7() -> None:
    """D7 on the unopened scan set: each page read by HunyuanOCR and OvisOCR3 through LocalAI (out/localai_hy/d7h_*),
    with the counts and missed cells the separate scorer wrote (out/d7h/scores.json). The answer is not read here."""
    out = OUT / "d7"
    if out.exists():
        shutil.rmtree(out)
    (out / "pages").mkdir(parents=True)
    sc = json.loads((D7H / "scores.json").read_text(encoding="utf-8"))
    left = set(sc.get("left_out_files") or [])
    files = []
    for f in sorted((D7H / "in").glob("*.pdf"), key=lambda x: (x.stem.split("__p")[0], int(x.stem.split("__p")[1]))):
        key, stem, pg = f.stem, f.stem.split("__p")[0], int(f.stem.split("__p")[1])
        name = stem.removesuffix("_scan")
        main = name not in left
        models = {}
        for m, run in D7_RUNS.items():
            d = run / key
            text = (d / "final.txt").read_text(encoding="utf-8") if (d / "final.txt").exists() else ""
            calls = json.loads((d / "calls.json").read_text(encoding="utf-8")) if (d / "calls.json").exists() else {}
            r = (sc[m]["pages"] if main else sc[m].get("left_out_pages", {}).get("pages", {})).get(key, {})
            c = r.get("counts", {})
            miss = lambda kind: sum(c.get(f"{kind}_{k}", 0) for k in ("format", "digit_swap", "digit_count", "not_read", "chinese", "kanji_swap", "char_swap", "part_read"))
            models[m] = {"text": text, "blocks": ocr_blocks(text), "counts": c, "examples": r.get("examples", {}),
                         "sec": calls.get("sec"), "cut": sum(x.get("finish") not in (None, "stop") for x in calls.get("calls", []) if "finish" in x),
                         "wrong": miss("num") + miss("text")}
        render(f, 1, out / "pages" / f"{key}.png")
        page = {"key": key, "file": name, "page": pg, "group": name[0], "group_name": GROUPS.get(name[0], ""), "main": main,
                "img": f"d7/pages/{key}.png", "models": models}
        (out / f"{key}.json").write_text(json.dumps(page, ensure_ascii=False), encoding="utf-8")
        files.append({"key": key, "file": name, "page": pg, "group": name[0], "main": main,
                      "wrong": {m: v["wrong"] for m, v in models.items()}})
        print(key, flush=True)
    files += build_d7_extra(out)
    tot = {m: {"main": sc[m]["total"], "main_eval": sc[m].get("eval_total", {}),
               "left": sc[m].get("left_out_pages", {}).get("total", {}),
               "left_eval": sc[m].get("left_out_pages", {}).get("eval_total", {})} for m in D7_RUNS}
    (out / "summary.json").write_text(json.dumps({"files": files, "totals": tot, "left_out_files": sorted(left)},
                                                 ensure_ascii=False), encoding="utf-8")


def main() -> None:
    for v in sys.argv[1:] or ["d6"]:
        {"d6": build_d6, "d7": build_d7}[v]()


if __name__ == "__main__":
    main()
