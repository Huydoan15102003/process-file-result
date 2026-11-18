"""Runs agent/excel_qa.py on a question set, once, and saves the answers for a separate grader.

The question file gives, per item, the question and the one file it is about (a grader's key may be passed:
only "question_ja" and the file are read from it, never the answers). Two shapes are read:
    {"items": [{"qid", "file", "question_ja"}]}
    {"quotes": [{"id", "file"}], "items": [{"qid", "quote", "question_ja"}]}   (the file is the quote's file)

    python -m bench.run_excel_qa <questions.json> <out.jsonl> [--par 6] [--mode value|formula]
"""

from __future__ import annotations

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from agent.excel_qa import ask, load

ROOT = Path(__file__).resolve().parent.parent


def jobs(path: str) -> list[dict]:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    quotes = {q["id"]: q["file"] for q in d.get("quotes", [])}
    out = []
    for i, it in enumerate(d["items"]):
        f = it.get("file") or quotes[it["quote"]]
        f = Path(os.path.expanduser(f))
        out.append({"item": i, "qid": it["qid"], "file": str(f if f.is_absolute() else ROOT / f), "question_ja": it["question_ja"]})
    return out


def main(qpath: str, out_path: str, par: int, mode: str = "value") -> None:
    todo = jobs(qpath)
    cache: dict[str, object] = {f: load([f]) for f in sorted({j["file"] for j in todo})}

    def one(j: dict) -> dict:
        t0 = time.perf_counter()
        try:
            res = ask(j["question_ja"], cache[j["file"]], mode)
        except Exception as e:  # a server error is kept as no answer, never as the model's answer
            res = {"status": "error", "error": f"{type(e).__name__}: {e}"}
        return {**j, "file": Path(j["file"]).name, **res, "wall_seconds": round(time.perf_counter() - t0, 1)}

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(par) as ex, out.open("w", encoding="utf-8") as f:
        for n, rec in enumerate(ex.map(one, todo), 1):
            f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
            f.flush()
            if n % 10 == 0:
                print(n, "/", len(todo), flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], a[1], int(a[a.index("--par") + 1]) if "--par" in a else 6, a[a.index("--mode") + 1] if "--mode" in a else "value")
