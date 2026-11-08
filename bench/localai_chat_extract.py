"""Ask the LLM the way LocalAI chat does (chat/services/llm_client.build_messages: system prompt +
the attachment's extracted text), to see what a sales user would get when asking it to pull a
request or the quote lines out of a file. The text is what LocalAI's chat extractor produced
(out/localai_test/chat). The LLM is our Gemma 4 31B (LocalAI's default is gpt-oss-20b).

Every value must come with the quote it was read from; the quote is checked against the
original file, so values the model made up or misread show as `quote_not_in_file`.

Usage: .venv/bin/python -m bench.localai_chat_extract out/localai_test
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import ssl
import urllib.request

SYSTEM = "You are a helpful assistant. Answer clearly and concisely."  # chat/config.py default
FILE_INSTRUCTION = (  # chat/services/llm_client.py _FILE_CONTEXT_INSTRUCTION
    "The user has uploaded a file. Its full content is provided below. Use this content as the primary "
    "source when answering the user's question. Tasks may include summarizing, translating, rewriting, "
    "or analyzing the file. Respond only with the final result — no diff or markup showing what changed."
)
ASK_REQUEST = (
    "この依頼内容から、見積依頼書の作成に必要な情報をJSONだけで出力してください。キー: customer, contact, products "
    "(配列: name, qty, site), sites, dates, other_requests, missing_info。各値は {\"value\":…, \"quote\":\"根拠の原文そのまま\"} "
    "の形にし、原文に書かれていない情報は value を null にしてください。"
)
ASK_LINES = (
    "この見積書の明細行と合計欄をJSONだけで出力してください。形式: {\"lines\":[{\"code\",\"name\",\"qty\",\"unit\","
    "\"unit_price\",\"amount\"}], \"subtotal\", \"discount\", \"tax\", \"total\"}。数値は数字のみ（カンマなし）。"
)
CASES = [("r2_01_request_utf8.txt", ASK_REQUEST), ("r2_02_request_cp932.txt", ASK_REQUEST),
         ("r2_09_request_en.txt", ASK_REQUEST), ("r5_03_quote_scan.pdf", ASK_LINES),
         ("r6_01_quote_photo.jpg", ASK_LINES), ("r6_02_annotated_screenshot.png", ASK_LINES),
         ("r5_04_fax_2pages.tif", ASK_LINES)]


def env() -> dict:
    return dict(l.split("=", 1) for l in Path("llm.env").read_text().splitlines() if "=" in l and not l.startswith("#"))


def ask(cfg: dict, filename: str, text: str, question: str) -> str:
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "system", "content": f"{FILE_INSTRUCTION}\n\n--- File: {filename} ---\n{text}\n--- End of file ---"},
                {"role": "user", "content": question}]
    req = urllib.request.Request(
        cfg["LLM_BASE_URL"].rstrip("/") + "/v1/chat/completions",  # LLM_BASE_URL is the server root (llm.env)
        data=json.dumps({"model": cfg["LLM_MODEL"], "messages": messages, "max_tokens": 3000}).encode(),
        headers={"Authorization": f"Bearer {cfg['LLM_API_KEY']}", "Content-Type": "application/json"})
    ctx = ssl._create_unverified_context() if cfg.get("LLM_INSECURE", "").lower() in ("1", "true") else None
    with urllib.request.urlopen(req, timeout=float(cfg.get("LLM_TIMEOUT", 300)), context=ctx) as r:
        return json.loads(r.read())["choices"][0]["message"]["content"]


def _json(text: str):
    m = re.search(r"\{.*\}", text, re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def _n(t) -> str:
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", str(t)))


def check_quotes(answer, original: str) -> dict:
    """Every {"value","quote"} pair: is the quote in the original file (not just in the OCR text)?"""
    src, ok, bad = _n(original), [], []
    def walk(x):
        if isinstance(x, dict):
            if "quote" in x and x.get("value") is not None:
                (ok if x["quote"] and _n(x["quote"]) in src else bad).append(x)
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(answer)
    return {"quotes_ok": len(ok), "quote_not_in_file": bad}


def check_lines(answer, cells: list[dict]) -> dict:
    """Quote lines against the Excel cells the image was made from (rows 20–33, totals 40–44)."""
    by = {c["cell"]: c["text"] for c in cells}
    want = [(by[f"D{r}"], by[f"V{r}"], by[f"Z{r}"], by[f"AE{r}"]) for r in range(20, 34) if f"D{r}" in by]
    got = [(_n(l.get("code")), _n(l.get("qty")), _n(l.get("unit_price")), _n(l.get("amount"))) for l in (answer or {}).get("lines", [])]
    num = lambda s: _n(s).replace(",", "")
    exact = sum(any(g == (_n(c), num(q), num(p), num(a)) for g in got) for c, q, p, a in want)
    totals = {k: (str((answer or {}).get(k)), num(by[cell])) for k, cell in
              (("subtotal", "AE40"), ("discount", "AE41"), ("tax", "AE43"), ("total", "AE44"))}
    return {"lines_expected": len(want), "lines_returned": len(got), "lines_exact": exact,
            "totals_exact": sum(num(a) == b for a, b in totals.values()), "totals": totals}


def main(run: Path) -> None:
    cfg = env()
    cells = json.loads(Path("data/input_ladder/expected/quote_daiwa.cells.json").read_text(encoding="utf-8"))
    out = {}
    for name, question in CASES:
        f = run / "chat" / f"{name}.md"
        if not f.exists():
            out[name] = {"error": "no chat text"}
            continue
        answer_text = ask(cfg, name, f.read_text(encoding="utf-8"), question)
        answer = _json(answer_text)
        rec = {"answer": answer if answer is not None else answer_text}
        if question is ASK_REQUEST:
            src = Path("data/input_ladder") / name
            original = src.read_bytes().decode("cp932" if "cp932" in name else "utf-8")
            rec["check"] = check_quotes(answer, original)
        else:
            rec["check"] = check_lines(answer, cells)
        out[name] = rec
        print(name, json.dumps(rec["check"], ensure_ascii=False)[:300], flush=True)
    (run / "chat_extract.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/localai_test"))
