"""Score readers on data/input_ladder/pdf_hard (bench/make_hard_pdfs.py).

For each file and reader (LocalAI's OCR text in out/localai_test/hard, our ingest.pdf_reader):
  numbers   share of the true numbers found, and numbers that are not true (misread / invented /
            taken from a wrong text layer)
  rows      share of the true table lines whose numbers come out on one line
  llm       optional (--llm): Gemma reads LocalAI's text the way LocalAI chat does and returns the
            quote lines and totals; checked against the truth and by arithmetic

Usage: .venv/bin/python -m bench.score_hard_pdfs [--llm]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from bench.compare_pdf_layer import invented, nums, rows_kept

HARD = Path("data/input_ladder/pdf_hard")
RUN = Path("out/localai_test/hard")
ASK = ("この見積書の明細行と合計欄をJSONだけで出力してください。形式: {\"lines\":[{\"name\",\"qty\",\"unit\",\"unit_price\",\"amount\"}],"
       " \"discount\", \"subtotal\", \"tax\", \"total\"}。数値は数字のみ（カンマ・円記号なし）。書かれていない項目は null。")


def layer(pdf: Path) -> str:
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def truth_text(case: dict) -> str | None:
    t = case["truth"]
    if isinstance(t, str) and t.endswith(".pdf"):
        return layer(HARD / f"_orig_{t}")
    if isinstance(t, list):
        return "\n".join(layer(HARD / f"_orig_{x}") for x in t)
    if t == "text layer":
        return layer(HARD / case["file"])
    return None


def truth_numbers(case: dict, text: str | None) -> Counter:
    if text is not None:
        return Counter(nums(text))
    t = case["truth"]
    vals = [str(v) for line in t.get("lines", []) for v in line[1:]]
    vals += [str(t[k]) for k in ("subtotal", "tax", "total") if k in t]
    return Counter(vals)


def ours_text(pdf: Path) -> str:
    from ingest.pdf_reader import read_pdf
    try:
        d = read_pdf(pdf)
    except Exception as e:
        return f"[error] {type(e).__name__}: {e}"
    if d.needs_ocr and not d.blocks:
        return "[needs OCR]"
    return "\n".join(b.text if b.kind != "table" else "\n".join(" | ".join(c or "" for c in r) for r in b.rows or []) for b in d.blocks)


def score(case: dict, text: str, ttext: str | None) -> dict:
    tn = truth_numbers(case, ttext)
    on = Counter(nums(text))
    found = sum(min(k, on[x]) for x, k in tn.items())
    wrong = sorted(x for x in on if x not in tn and len(x.lstrip("-")) >= 3)
    rec = {"numbers": f"{found}/{sum(tn.values())}", "not_true": wrong[:8]}
    if ttext is not None:
        ok, n = rows_kept(ttext, text)
        rec["rows"] = f"{ok}/{n}"
        inv = invented(ttext, text)
        if inv:
            rec["text_not_in_file"] = inv[:5]
    return rec


def llm_lines(name: str, text: str) -> dict:
    from bench.localai_chat_extract import _json, ask, env
    a = _json(ask(env(), name, text, ASK)) or {}
    n = lambda x: None if x in (None, "") else float(str(x).replace(",", ""))
    lines = a.get("lines") or []
    bad = [l.get("name") for l in lines if None not in (n(l.get("qty")), n(l.get("unit_price")), n(l.get("amount")))
           and abs(n(l["qty"]) * n(l["unit_price"]) - n(l["amount"])) > 1]
    return {"lines": len(lines), "qty×price≠amount": bad, "subtotal": a.get("subtotal"), "tax": a.get("tax"), "total": a.get("total"),
            "sum_lines": sum(n(l.get("amount")) or 0 for l in lines)}


def main(use_llm: bool) -> None:
    cases = json.loads((HARD / "manifest.json").read_text(encoding="utf-8"))
    rows = []
    for c in cases:
        pdf = HARD / c["file"]
        ttext = truth_text(c)
        lf = RUN / f"{pdf.stem}.localai.md"
        lai = lf.read_text(encoding="utf-8") if lf.exists() else None
        ours = ours_text(pdf)
        rec = {"file": c["file"], "localai": score(c, lai, ttext) if lai else "no output",
               "ours": score(c, ours, ttext) if not ours.startswith("[") else ours}
        if use_llm and lai and c["file"] not in ("h11_fonts_not_embedded.pdf", "h10_password.pdf"):
            rec["localai+llm"] = llm_lines(c["file"], lai)
        rows.append(rec)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
    (RUN / "score.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main("--llm" in sys.argv)
