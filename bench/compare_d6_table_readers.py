"""D6: which reader gets the data inside tables better, Camelot or pdfplumber, on the files bench.eval_d6_tools scores,
split by page kind (Camelot auto's own choice per page: lattice = the page has ruling lines, network = it has none).

    .venv/bin/python -m bench.compare_d6_table_readers      -> out/d6_tools/table_readers.json, table on stdout

Readers (outputs of bench.run_d6_tools): camelot (set up by page kind, ingest.pdf_pages.camelot_tables),
camelot_auto (auto, default), camelot_auto_split (auto, text cut at the cell lines on every page), pdfplumber
(tables from ruling lines). Per page kind:

  cells / rows / cols / split / merged   the table scores of bench.eval_d6_tools (cells with one page)
  wrong       table cells the reader returns whose text is no cell's text on that page (NFKC, no spaces):
                joined   holds the texts of two or more cells of the page
                cut      is part of one cell's text
                other    anything else
  paired      ruled pages: a cell of one reader and the cell of the other under its centre; where the two texts
              differ, which one is a cell's text on the page (both / only A / only B / neither)
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import bench.eval_d6_tools as E

READERS = ["camelot", "camelot_auto", "camelot_auto_split", "pdfplumber"]
OUT = E.OUT / "table_readers.json"


def kinds(raw: dict) -> dict[int, str]:
    return {p["page"]: "lattice" if any(b.get("source", "").endswith("lattice") for b in p["blocks"] if b["type"] == "table")
            else "network" for p in raw["pages"]}


def wrong(tables: list[dict], texts: set[str], s: Counter) -> None:
    for tb in tables:
        for row in tb["rows"]:
            for v in row:
                n = E.norm(v)
                if not n or n in texts:
                    continue
                s["wrong"] += 1
                if sum(t in n for t in texts if len(t) >= 1) >= 2:
                    s["wrong_joined"] += 1
                elif any(n in t for t in texts):
                    s["wrong_cut"] += 1
                else:
                    s["wrong_other"] += 1


def cells_of(tables: list[dict]) -> list[tuple[list[float], str]]:
    return [(box, E.norm(v)) for tb in tables for row, boxes in zip(tb["rows"], tb.get("cells") or [])
            for v, box in zip(row, boxes) if box]


def paired(a: list[dict], b: list[dict], texts: set[str], s: Counter) -> None:
    """Each cell of a with text, against the cell of b under its centre."""
    bs = cells_of(b)
    for box, ta in cells_of(a):
        if not ta:
            continue
        x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        tb = next((t for bx, t in bs if bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]), None)
        if tb is None:
            s["pair_no_cell"] += 1
            continue
        s["pairs"] += 1
        if ta == tb:
            continue
        s["differ"] += 1
        ok_a, ok_b = ta in texts, tb in texts
        s["differ_" + ("both" if ok_a and ok_b else "a" if ok_a else "b" if ok_b else "neither")] += 1


def main() -> None:
    triplets = json.loads((E.PDF / "index.json").read_text(encoding="utf-8"))["triplets"]
    tot = {(r, k): Counter() for r in READERS for k in ("lattice", "network")}
    pair = {k: Counter() for k in ("camelot_vs_plumber", "plumber_vs_camelot", "default_vs_plumber")}
    for t in triplets:
        answer = json.loads((E.ROOT / t["native_expected"]).read_text(encoding="utf-8"))
        if E.cut_by_columns(answer):
            continue
        stem = Path(t["native_pdf"]).stem
        kind = kinds(json.loads((E.OUT / "pdf_pages" / t["sub"] / f"{stem}.raw.json").read_text(encoding="utf-8")))
        cs = E.cells(answer)
        texts = {pg: {c["n"] for c in cs if pg in c["pages"] and c["n"]} for pg in kind}
        res = {r: {p["page"]: p for p in json.loads((E.OUT / r / t["sub"] / f"{stem}.json").read_text(encoding="utf-8")).get("pages") or []}
               for r in READERS}
        one = E.group_by_page(cs)
        for pg, k in kind.items():
            for r in READERS:
                p = res[r].get(pg, {})
                s = tot[(r, k)]
                sc = dict.fromkeys(E.KEYS, 0)
                E.tables(one.get(pg, []), [(ti, ri, ci, E.norm(v)) for ti, tb in enumerate(p.get("tables") or [])
                                           for ri, row in enumerate(tb["rows"]) for ci, v in enumerate(row)], sc)
                s.update({x: sc[x] for x in ("tb_tables", "tb_cells", "tb_cells_ok", "tb_row_pairs", "tb_row_ok",
                                             "tb_col_pairs", "tb_col_ok", "tb_split", "tb_merged")})
                wrong(p.get("tables") or [], texts[pg], s)
            if k == "lattice":
                tab = lambda r: res[r].get(pg, {}).get("tables") or []
                paired(tab("camelot"), tab("pdfplumber"), texts[pg], pair["camelot_vs_plumber"])
                paired(tab("pdfplumber"), tab("camelot"), texts[pg], pair["plumber_vs_camelot"])
                paired(tab("camelot_auto"), tab("pdfplumber"), texts[pg], pair["default_vs_plumber"])
    out = {f"{r}/{k}": dict(v) for (r, k), v in tot.items()} | {f"pairs/{k}": dict(v) for k, v in pair.items()}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    pc = lambda a, b: f"{a}/{b}"
    print("| Cách đọc | Trang | Bảng | Ô khớp | Hàng | Cột | Tách | Gộp | Ô chữ sai (dính / cắt vỡ / khác) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for (r, k), s in tot.items():
        print(f"| {r} | {k} | {s['tb_tables']} | {pc(s['tb_cells_ok'], s['tb_cells'])} | {pc(s['tb_row_ok'], s['tb_row_pairs'])} | "
              f"{pc(s['tb_col_ok'], s['tb_col_pairs'])} | {s['tb_split']} | {s['tb_merged']} | "
              f"{s['wrong']} ({s['wrong_joined']} / {s['wrong_cut']} / {s['wrong_other']}) |")
    for k, s in pair.items():
        print(k, dict(s))


if __name__ == "__main__":
    main()
