"""D7: score the OCR of the scanned pages of out/d7/picks.json, read by LocalAI's RAG reading code with HunyuanOCR
(as LocalAI runs it) and with OvisOCR3 in its place (out/d7/run_ocr.sh), against the answer of the native PDF.

    .venv/bin/python -m bench.eval_d7_ocr      -> out/d7/scores.json, tables on stdout

What is scored is final.txt, the text LocalAI keeps for the page (after its own post-processing), with the
criteria of bench/eval_d6_tools (text, numbers of 3 digits or more, tables), on the cells the answer gives for
that page. Tables are the markdown tables of final.txt; LocalAI writes a spanned cell's text into every column it
spans, so runs of one text side by side in a row are taken as one cell. HTML tables left in final.txt count too. cut = a model call that stopped on the
token limit (finish != "stop").
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from bench.eval_d6_tools import KEYS, cells, norm, tables

ROOT = Path(__file__).resolve().parent.parent
PICKS = ROOT / "out" / "d7" / "picks.json"
RUNS = ROOT / "out" / "localai_hy"
MODELS = {"hy": "HunyuanOCR", "ovis": "OvisOCR3"}


def md_tables(text: str) -> list[dict]:
    """Markdown tables, and the HTML tables LocalAI's post-processing leaves as they are."""
    from ingest.pdf_pages import html_rows
    out = [{"rows": html_rows(h)} for h in re.findall(r"<table.*?</table>", text, flags=re.S)]
    cur = []
    for line in text.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            row = [c.strip() for c in s[1:-1].split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in row if c):
                merged = [c for i, c in enumerate(row) if i == 0 or c != row[i - 1]]
                cur.append(merged)
        elif cur:
            out.append({"rows": cur})
            cur = []
    return out


def main() -> None:
    picks = json.loads(PICKS.read_text(encoding="utf-8"))["picks"]
    triplets = {t["id"]: t for t in json.loads((ROOT / "data/excel_fake/pdf/index.json").read_text(encoding="utf-8"))["triplets"]}
    out = {}
    for m, name in MODELS.items():
        for lv in ("light", "medium", "heavy"):
            tot = dict.fromkeys(KEYS, 0) | {"pages": 0, "cut": 0, "seconds": 0.0, "missing": 0}
            per = {}
            for pk in picks:
                if pk["level"] != lv:
                    continue
                d = RUNS / f"d7_{m}_{lv}" / "rag" / pk["name"]
                if not (d / "final.txt").exists():
                    tot["missing"] += 1
                    continue
                text = (d / "final.txt").read_text(encoding="utf-8")
                calls = json.loads((d / "calls.json").read_text(encoding="utf-8"))
                cut = sum(c.get("finish") not in (None, "stop") for c in calls["calls"] if "finish" in c)
                answer = json.loads((ROOT / triplets[pk["id"]]["native_expected"]).read_text(encoding="utf-8"))
                cs = [c for c in cells(answer) if pk["page"] in c["pages"]]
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
                for k in KEYS:
                    tot[k] += s[k]
                tot["pages"] += 1
                tot["cut"] += bool(cut)
                tot["seconds"] += calls.get("sec") or 0
                per[pk["name"]] = {**s, "kind": pk["kind"], "cut": cut, "sec": calls.get("sec"), "missed_numbers": miss_num}
            out[f"{m}_{lv}"] = {"model": name, "level": lv, "total": tot, "pages": per}
    (ROOT / "out" / "d7" / "scores.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    pc = lambda a, b: f"{a}/{b}" if b else "–"
    print("| Model | Mức quét | Trang | Trang bị cắt | Giây/trang | Chữ | Số ≥3 chữ số | Ô bảng khớp | Bảng tìm thấy | Tách | Gộp | Hàng bảng | Cột bảng |")
    print("|" + "---|" * 13)
    for r in out.values():
        x = r["total"]
        if not x["pages"]:
            continue
        print(f"| {r['model']} | {r['level']} | {x['pages']} | {x['cut']} | {x['seconds'] / x['pages']:.1f} | "
              f"{pc(x['text_ok'], x['text'])} | {pc(x['num_ok'], x['num'])} | {pc(x['tb_cells_ok'], x['tb_cells'])} | "
              f"{pc(x['tb_found'], x['tb_tables'])} | {x['tb_split']} | {x['tb_merged']} | "
              f"{pc(x['tb_row_ok'], x['tb_row_pairs'])} | {pc(x['tb_col_ok'], x['tb_col_pairs'])} |")
    by_kind = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    for key, r in out.items():
        for p in r["pages"].values():
            v = by_kind[p["kind"]][key]
            v[0] += p["text_ok"]; v[1] += p["text"]; v[2] += p["num_ok"]; v[3] += p["num"]
    print("\nTheo nhóm trang (chữ · số):")
    for kind, d in by_kind.items():
        print(kind, {k: f"{v[0]}/{v[1]} · {v[2]}/{v[3]}" for k, v in d.items()})


if __name__ == "__main__":
    main()
