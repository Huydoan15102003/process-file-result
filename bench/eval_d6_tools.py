"""D6: score the outputs of bench/run_d6_tools against the answer of each native PDF (<file>.pdf.json → present).

    .venv/bin/python -m bench.eval_d6_tools [tool ...]      -> out/d6_tools/scores.json, table on stdout
    (default: the kept tools and the reference ones, bench/run_d6_tools REFERENCE)

Criteria, fixed before the outputs were looked at. Text is compared after NFKC with every whitespace removed; a
cell counts on the page(s) the answer gives for it; a cell printed as '###' (column too narrow, as in Excel) is
left out, a cut cell is looked for by the part that is printed (visible_text). The answer gives the pages its
text is on; text and numbers count when found on any of them, position and tables use the cells on one page only.
    text      every cell of type text: its text is somewhere in what the tool gives for the page (text, boxes,
              table cells)
    numbers   every number cell with at least 3 digits (1–2 digit numbers are on almost every page, so finding
              them says nothing): the same digits, separators and signs as a whole token (no digit, comma or
              point right before or after)
    left out  files with a sheet wider than the paper (cut_by_columns), at the user's request
    position  tools with boxes (text boxes, and table cells with a box: page_boxes): a cell whose text is unique
              on its page and equals the text of exactly one box is placed. Two placed cells of the same Excel row: the boxes overlap vertically (same line) and
              their left-to-right order is the column order. Two of the same Excel column: their top-to-bottom
              order is the row order
    tables    tools with tables, answer tables with at least 4 cells: a cell whose text is unique among the table
              cells of its page (answer) and equals exactly one cell the tool gives on that page is matched.
              found = at least 90 % of the matched cells in one tool table (the threshold of D3); split = matched
              cells in 2 or more tool tables (2 cells or more in each); merged = a tool table holding 3 or more
              matched cells of 2 or more answer tables. Row / column: two matched cells of one Excel row are in
              one tool row, two of one Excel column in one tool column
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "data" / "excel_fake" / "pdf"
OUT = ROOT / "out" / "d6_tools"
TOOLS = ["pypdfium2", "pdfplumber", "camelot", "docling", "pdf_pages"]
REFERENCE = ["pdftotext", "pypdf", "camelot_auto", "camelot_lattice", "camelot_stream", "camelot_auto_split"]  # measured, dropped
NO_TABLES = ("pypdfium2", "pdftotext", "pypdf")


def norm(s) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(s or "")))


def rc(addr: str) -> tuple[int, int]:
    col, row = coordinate_from_string(addr)
    return row, column_index_from_string(col)


def cut_by_columns(answer: dict) -> list[str]:
    """Sheets wider than the paper: one Excel row printed on two pages (its right columns on the next page). Files
    with such a sheet are left out of D6 (user, 2026-11-30): the page holds rows without their key columns."""
    pages = defaultdict(set)
    for x in answer["present"]:
        if len(x["pages"]) == 1 and x.get("addr") and x.get("source") == "cell":
            pages[(x["sheet"], rc(x["addr"])[0])].add(x["pages"][0])
    return sorted({s for (s, _), v in pages.items() if len(v) > 1})


def cells(answer: dict) -> list[dict]:
    out = []
    for x in answer["present"]:
        if x.get("found") == "shown_as_hashes" or x.get("source") != "cell":
            continue
        t = norm(x.get("visible_text") or x["text"])
        if t:
            out.append({**x, "n": t, "rc": rc(x["addr"])})
    return out


def score_file(res: dict, answer: dict, s: dict, boxed: bool) -> None:
    """boxed: the tool gives boxes (on any file), so every page counts for position, a page without boxes too."""
    pages = {p["page"]: p for p in res.get("pages") or []}
    blob, loose, tcells = {}, {}, {}
    for pg, p in pages.items():
        tcells[pg] = [(ti, ri, ci, norm(v)) for ti, t in enumerate(p.get("tables") or [])
                      for ri, row in enumerate(t["rows"]) for ci, v in enumerate(row)]
        raw = [p.get("text") or ""] + [w["text"] for w in p.get("words") or []] + \
            [str(v) for t in p.get("tables") or [] for r in t["rows"] for v in r]
        blob[pg] = "\n".join(norm(x) for x in raw)
        loose[pg] = unicodedata.normalize("NFKC", "\n".join(raw))
    cs = cells(answer)
    for c in cs:  # found on any page the answer gives for the cell
        if c.get("type") == "text":
            s["text"] += 1
            s["text_ok"] += any(c["n"] in blob.get(pg, "") for pg in c["pages"])
        if c.get("type") == "number" and sum(ch.isdigit() for ch in c["n"]) >= 3:
            s["num"] += 1
            pat = re.compile(r"(?<![\d.,])" + re.escape(c["n"]) + r"(?![\d.,])")
            s["num_ok"] += any(pat.search(loose.get(pg, "")) for pg in c["pages"])
    for pg, cp in group_by_page(cs).items():  # position and tables: cells on one page only
        p = pages.get(pg, {})
        if boxed:
            position(cp, page_boxes(p), s)
        if res["tool"] not in NO_TABLES:
            tables(cp, tcells.get(pg, []), s)


def group_by_page(cs: list[dict]) -> dict[int, list[dict]]:
    by = defaultdict(list)
    for c in cs:
        if len(c["pages"]) == 1:
            by[c["pages"][0]].append(c)
    return by


def page_boxes(p: dict) -> list[dict]:
    """The boxes a tool gives on a page: its text boxes, and each table cell with a box and text, unless a text box
    of the same text already lies in it (so one text is not counted twice)."""
    out = list(p.get("words") or [])
    by_text = defaultdict(list)
    for w in out:
        by_text[norm(w["text"])].append(w["bbox"])
    for t in p.get("tables") or []:
        for row, boxes in zip(t["rows"], t.get("cells") or []):
            for v, c in zip(row, boxes):
                n = norm(v)
                if c and n and not any(w[0] >= c[0] - 1 and w[2] <= c[2] + 1 and w[1] >= c[1] - 1 and w[3] <= c[3] + 1
                                       for w in by_text.get(n, [])):
                    out.append({"text": v, "bbox": c})
    return out


def position(cs: list[dict], words: list[dict], s: dict) -> None:
    count = defaultdict(int)
    for c in cs:
        count[c["n"]] += 1
    boxes = defaultdict(list)
    for w in words:
        boxes[norm(w["text"])].append(w["bbox"])
    placed = [(c, boxes[c["n"]][0]) for c in cs if count[c["n"]] == 1 and len(boxes.get(c["n"], [])) == 1]
    s["pos_cells"] += sum(count[c["n"]] == 1 for c in cs)
    s["pos_placed"] += len(placed)
    for i, (a, ba) in enumerate(placed):
        for b, bb in placed[i + 1:]:
            if a["sheet"] != b["sheet"]:
                continue
            (ra, ca), (rb, cb) = a["rc"], b["rc"]
            if ra == rb and ca != cb:
                s["pos_row_pairs"] += 1
                same_line = min(ba[3], bb[3]) - max(ba[1], bb[1]) > 0
                s["pos_row_ok"] += same_line and (ba[0] < bb[0]) == (ca < cb)
            elif ca == cb and ra != rb:
                s["pos_col_pairs"] += 1
                s["pos_col_ok"] += (ba[1] < bb[1]) == (ra < rb)


def tables(cs: list[dict], tcells: list[tuple], s: dict) -> list[dict]:
    """Adds the table counts to s; returns the same counts for each answer table (for the /days page)."""
    tab = [c for c in cs if c.get("table_id")]
    count = defaultdict(int)
    for c in tab:
        count[c["n"]] += 1
    where = defaultdict(list)
    for ti, ri, ci, v in tcells:
        where[v].append((ti, ri, ci))
    by_table = defaultdict(list)
    for c in tab:
        by_table[(c["sheet"], c["table_id"])].append(c)
    holds = defaultdict(lambda: defaultdict(int))  # tool table -> answer table -> matched cells
    detail = {}
    for key, tc in by_table.items():
        if len(tc) < 4:
            continue
        d = {"table": f"{key[0]}!{key[1]}", "cells": sum(count[c["n"]] == 1 for c in tc), "cells_ok": 0, "found": False,
             "split": False, "merged": False, "row_pairs": 0, "row_ok": 0, "col_pairs": 0, "col_ok": 0}
        m = [(c, where[c["n"]][0]) for c in tc if count[c["n"]] == 1 and len(where.get(c["n"], [])) == 1]
        d["cells_ok"] = len(m)
        per = defaultdict(int)
        for _, (ti, _, _) in m:
            per[ti] += 1
            holds[ti][key] += 1
        d["found"] = bool(m) and max(per.values()) >= 0.9 * len(m)
        d["split"] = sum(v >= 2 for v in per.values()) >= 2
        for i, (a, (ta, ra2, ca2)) in enumerate(m):
            for b, (tb, rb2, cb2) in m[i + 1:]:
                (ra, ca), (rb, cb) = a["rc"], b["rc"]
                if ra == rb and ca != cb:
                    d["row_pairs"] += 1
                    d["row_ok"] += ta == tb and ra2 == rb2
                elif ca == cb and ra != rb:
                    d["col_pairs"] += 1
                    d["col_ok"] += ta == tb and ca2 == cb2
        detail[key] = d
    merged = [h for h in holds.values() if sum(v >= 3 for v in h.values()) >= 2]
    for h in merged:
        for key, v in h.items():
            if v >= 3 and key in detail:
                detail[key]["merged"] = True
    for d in detail.values():
        s["tb_tables"] += 1
        for k in ("cells", "cells_ok", "found", "split", "row_pairs", "row_ok", "col_pairs", "col_ok"):
            s["tb_" + k] += d[k]
    s["tb_merged"] += len(merged)
    return list(detail.values())


KEYS = ["text", "text_ok", "num", "num_ok", "pos_cells", "pos_placed", "pos_row_pairs", "pos_row_ok", "pos_col_pairs",
        "pos_col_ok", "tb_tables", "tb_cells", "tb_cells_ok", "tb_found", "tb_split", "tb_merged", "tb_row_pairs",
        "tb_row_ok", "tb_col_pairs", "tb_col_ok"]


def main() -> None:
    triplets = json.loads((PDF / "index.json").read_text(encoding="utf-8"))["triplets"]
    out = {}
    for tool in sys.argv[1:] or TOOLS + REFERENCE:
        tot = dict.fromkeys(KEYS, 0) | {"files": 0, "errors": 0, "seconds": 0.0}
        per = {}
        boxed = any(page_boxes(p) for t in triplets for f in [OUT / tool / t["sub"] / f"{Path(t['native_pdf']).stem}.json"]
                    if f.exists() for p in json.loads(f.read_text(encoding="utf-8")).get("pages") or [])
        for t in triplets:
            f = OUT / tool / t["sub"] / f"{Path(t['native_pdf']).stem}.json"
            if not f.exists():
                continue
            res = json.loads(f.read_text(encoding="utf-8"))
            s = dict.fromkeys(KEYS, 0)
            answer = json.loads((ROOT / t["native_expected"]).read_text(encoding="utf-8"))
            if cut_by_columns(answer):
                tot["left_out"] = tot.get("left_out", 0) + 1
                continue
            tot["files"] += 1
            tot["seconds"] += res.get("_seconds") or 0
            if res.get("ERROR"):
                tot["errors"] += 1
                s["ERROR"] = res["ERROR"]
            score_file(res, answer, s, boxed)  # a file the tool failed on still counts, its cells as not found
            for k in KEYS:
                tot[k] += s[k]
            per[t["id"]] = s
        out[tool] = {"total": tot, "files": per}
    (OUT / "scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    pc = lambda a, b: f"{a}/{b}" if b else "–"
    print("| Công cụ | File | Lỗi | Giây/file | Chữ | Số ≥3 chữ số | Ô đặt được toạ độ | Cùng dòng Excel | Cùng cột Excel |"
          " Ô bảng khớp | Tách | Gộp | Hàng bảng | Cột bảng |")
    print("|" + "---|" * 14)
    for tool, r in out.items():
        x = r["total"]
        print(f"| {tool} | {x['files']} | {x['errors']} | {x['seconds'] / max(x['files'], 1):.2f} | {pc(x['text_ok'], x['text'])} | "
              f"{pc(x['num_ok'], x['num'])} | {pc(x['pos_placed'], x['pos_cells'])} | {pc(x['pos_row_ok'], x['pos_row_pairs'])} | "
              f"{pc(x['pos_col_ok'], x['pos_col_pairs'])} | {pc(x['tb_cells_ok'], x['tb_cells'])} | "
              f"{x['tb_split'] if x['tb_tables'] else '–'} | {x['tb_merged'] if x['tb_tables'] else '–'} | "
              f"{pc(x['tb_row_ok'], x['tb_row_pairs'])} | {pc(x['tb_col_ok'], x['tb_col_pairs'])} |")


if __name__ == "__main__":
    main()
