"""Read a PDF's own data with the vision model: each page to an image, the model reads the page into
data as it is written, twice: the page cut into blocks in reading order, how to cut it and what each
block is (a heading, a text, label–value pairs, a table, a list, a stamp...) left to the model; code checks the data
(ingest/page_checks.py) and compares the two reads; a person looks at what is flagged. No OCR and no
text layer: the model only sees the page images. Nothing is turned into a quote here: the aim is the
file's data, read right.

Output: <out>/result.json, <out>/pages/p<N>.png, and <out>/progress.json while it runs.

    .venv/bin/python -m ingest.vlm_pdf <file.pdf> --out <folder> [--runs 2] [--domain sales] [--schema | --json-any]
    .venv/bin/python -m ingest.vlm_pdf --recheck <folder>...     checks again, no model call
"""

from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import llm
from ingest.page_checks import _is_total_label, check_page, compare, values
from ingest.quote_checks import _label_words

FORMAT = "page_blocks"  # result.json format; older results (quotes) are shown as such by the screen
OLD_FORMATS = ("page_data",)  # fields / tables / texts / stamps; --recheck turns them into blocks
DPI = 200  # the resolution the reads were measured at
TIMEOUT = 1800  # a dense page with thinking took up to 8 minutes on the test machine
MAX_TOKENS = 16000
THINK_EXPLICIT = "--think-explicit" in sys.argv  # being measured (out/models/thinking_test)
# Thinking off: small models (12B and under) spent the whole token budget thinking and gave no answer
NO_THINK = "--no-think" in sys.argv
PARALLEL = 16  # the server's --max-num-seqs
# Generic words only (no label, layout or wording of a dev file); the keys are the schema's. The block
# kinds are examples, not a list to pick from: the model names what it sees.
READ_PAGE = ("この画像のページに書かれている内容を、すべて書かれているとおりにJSONだけで出力してください。要約・計算・補完・言い換えはしないでください。"
             "ページを内容のまとまり（ブロック）に分け、読む順に並べてください。どう分けるか、各ブロックが何かはあなたが判断してください。"
             "各ブロックは {\"type\": 種類を表す英語の一語（例: heading, text, key_value, table, list, note, stamp, watermark, signature, logo）, "
             "\"title\": ブロックの見出し（なければ null）} に、内容に合う形を一つ付けます: "
             "\"text\": 文字列（文章・見出し・注記・印影の文字など）; "
             "\"pairs\": [{\"label\",\"value\"}]（項目名と値の組）; "
             "\"header\": [[列見出しの行のセル]] と \"rows\": [[各行のセル]]（表。並んでいる別々の表は別々のブロック。合計・小計などの行も rows に。空欄や結合された部分は \"\"）; "
             "\"items\": [文字列]（箇条書きや並んだ項目）。"
             "文字・数字・記号・カンマ・単位は原文どおり。読めない・自信のない文字は[?]とし、推測で埋めないでください。"
             "形式: {\"blocks\":[...]}")


# The shape READ_PAGE asks for, as a JSON grammar the server can hold the answer to (--schema; off by
# default). Under it the answer is always JSON; whether the model then reads as fully is being measured
# (out/models): with the server's no-whitespace option it at times left tables out or empty.
CELLS = {"type": "array", "items": {"type": "array", "items": {"type": "string"}}}
PAGE_SCHEMA = {
    "type": "object",
    "properties": {"blocks": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "type": {"type": "string"},
            "title": {"type": ["string", "null"]},
            "text": {"type": "string"},
            "pairs": {"type": "array", "items": {"type": "object", "properties": {"label": {"type": "string"}, "value": {"type": "string"}},
                                                 "required": ["label", "value"], "additionalProperties": False}},
            "header": CELLS,
            "rows": CELLS,
            "items": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["type"],
        "additionalProperties": False,
    }}},
    "required": ["blocks"],
    "additionalProperties": False,
}


class PdfError(Exception):
    """The file cannot be read; the message says why, for the person who uploaded it."""


def render(pdf: Path, out: Path) -> list[Path]:
    info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True)
    if info.returncode != 0:
        msg = info.stderr.strip()
        if "password" in msg.lower():
            raise PdfError("File PDF có mật khẩu. Mở khoá file rồi tải lên lại.")
        raise PdfError(f"Không mở được file PDF ({msg[:200]}).")
    out.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["pdftoppm", "-r", str(DPI), "-png", str(pdf), str(out / "page")], capture_output=True, text=True)
    if r.returncode != 0:
        raise PdfError(f"Không chụp được trang PDF ({r.stderr.strip()[:200]}).")
    pages = sorted(out.glob("page-*.png"), key=lambda p: int(re.search(r"(\d+)$", p.stem)[1]))
    for i, p in enumerate(pages, 1):
        p.rename(out / f"p{i}.png")
    return [out / f"p{i}.png" for i in range(1, len(pages) + 1)]


def ask(image: Path, question: str, schema: dict | str | None = None) -> dict:
    content = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode()}},
               {"type": "text", "text": question}]
    t0 = time.time()
    # Thinking on for every model: Qwen thinks by default (the prompt is the same with or without this),
    # Gemma 4 only when asked.
    body = {"model": llm.MODEL, "messages": [{"role": "user", "content": content}], "max_tokens": MAX_TOKENS,
            "chat_template_kwargs": {"enable_thinking": True}}
    if NO_THINK:
        body["chat_template_kwargs"] = {"enable_thinking": False}
    elif THINK_EXPLICIT:  # thinking asked for by name; the prompt the template makes is the same either way
        body["chat_template_kwargs"] = {"enable_thinking": True, "reasoning_effort": "xhigh"}
    if schema == "any":  # any valid JSON, no shape
        body["structured_outputs"] = {"json_object": True}
    elif schema:
        body["structured_outputs"] = {"json": schema}
    d = llm._post(llm.URL, body, TIMEOUT)
    m = d["choices"][0]["message"]
    return {"answer": m.get("content") or "", "finish": d["choices"][0].get("finish_reason"),
            "sec": round(time.time() - t0, 1), "tokens": (d.get("usage") or {}).get("completion_tokens"),
            "thinking_tokens": ((d.get("usage") or {}).get("completion_tokens_details") or {}).get("reasoning_tokens")}


def read_page(image: Path, schema: dict | str | None = None) -> dict:
    """One read of a page; asked once more when the answer cannot be read (a bracket or a quote wrong), holds
    nothing, or ran out of tokens (a loop). A blank page answers empty twice."""
    a = ask(image, READ_PAGE, schema)
    d = parse_page(a["answer"])
    if d is None or not values(d) or a["finish"] == "length":
        b = ask(image, READ_PAGE, schema)
        return {**b, "first_try": {k: a[k] for k in ("finish", "sec", "tokens")} | {"empty": d is not None and not values(d)}}
    return a


def _text(x, sep: str = " ") -> str:
    """A value the model wrote as a list (the parts of one line, the lines of a text) is joined back."""
    if isinstance(x, list):
        return sep.join(filter(None, (_text(y, sep) for y in x)))
    return "" if x is None else x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)


def _block(b) -> dict | None:
    """One block as the screen and the checks take it; any other key the model added is kept as text."""
    if isinstance(b, str):
        return {"type": "text", "title": None, "text": b}
    if not isinstance(b, dict):
        return None
    cells = lambda rows: [[_text(c) for c in r] if isinstance(r, list) else [_text(r)] for r in rows or []]
    out = {"type": _text(b.get("type")) or "text", "title": _text(b.get("title")) or None}
    if b.get("text") not in (None, "", []):
        out["text"] = _text(b["text"], "\n")
    if isinstance(b.get("pairs"), list):
        out["pairs"] = [{"label": _text(x.get("label")), "value": _text(x.get("value"))} if isinstance(x, dict) else {"label": "", "value": _text(x)}
                        for x in b["pairs"]]
    if isinstance(b.get("rows"), list) or isinstance(b.get("header"), list):
        out["header"], out["rows"] = cells(b.get("header")), cells(b.get("rows"))
    if isinstance(b.get("items"), list):
        out["items"] = [_text(x) for x in b["items"]]
    rest = {k: v for k, v in b.items() if k not in ("type", "title", "text", "pairs", "header", "rows", "items") and v not in (None, "", [], {})}
    if rest:
        out["text"] = "\n".join(filter(None, [out.get("text"), *(f"{k}: {_text(v)}" for k, v in rest.items())]))
    return out


def parse_page(answer: str) -> dict | None:
    m = re.search(r"\{.*\}", answer or "", re.S)
    try:
        d = json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict):
        return None
    if "blocks" not in d:  # an answer to the earlier question: fields, tables, texts, stamps
        d = {"blocks": ([{"type": "key_value", "pairs": d["fields"]}] if d.get("fields") else [])
             + [{"type": "table", **t} for t in d.get("tables") or [] if isinstance(t, dict)]
             + [{"type": "text", "text": _text(x)} for x in d.get("texts") or []]
             + [{"type": "stamp", "text": _text(x)} for x in d.get("stamps") or []]}
    return {"blocks": [b for b in map(_block, d.get("blocks") or []) if b]}


def check_reads(page: int, answers: list[dict], domain: str | None) -> dict:
    """The reads of one page: parsed, checked, the one to show chosen, the others compared with it."""
    words = _label_words(domain)
    runs = []
    for a in answers:
        data = parse_page(a["answer"])
        if data:  # which rows are total rows, for the screen to set them apart (same labels as the checks)
            for b in data["blocks"]:
                if b.get("rows"):
                    b["total_rows"] = [i for i, r in enumerate(b["rows"]) if any(_is_total_label(c, words) for c in r)]
        keep = {k: a.get(k) for k in ("answer", "finish", "sec", "tokens", "thinking_tokens", "first_try") if k in a}
        runs.append({**keep, "data": data, "checks": check_page(data, domain) if data else [{"kind": "no_json"}]})
    # show the read with the fewest failed checks, then the one that read the most (a read can pass every
    # check by leaving things out); compare it with the others
    size = lambda d: len(values(d)) if d else 0
    chosen = min(range(len(runs)), key=lambda r: (runs[r]["data"] is None, len(runs[r]["checks"]), -size(runs[r]["data"]), r))
    diffs = []
    for r in range(len(runs)):
        if r != chosen and runs[r]["data"] and runs[chosen]["data"]:
            diffs += [{**d, "other": r} for d in compare(runs[chosen]["data"], runs[r]["data"])]
    return {"page": page, "runs": runs, "chosen": chosen, "checks": runs[chosen]["checks"], "diffs": diffs}


def recheck(out: Path, domain: str | None = "sales") -> dict:
    """Check a finished read again from the answers it kept (after the checks change); no model call."""
    f = out / "result.json"
    res = json.loads(f.read_text(encoding="utf-8"))
    if res.get("format") in (FORMAT, *OLD_FORMATS) and res.get("status") == "done":
        res["format"] = FORMAT
        res["page_reads"] = [check_reads(pg["page"], pg["runs"], domain) for pg in res["page_reads"]]
        res["flagged"] = any(pg["checks"] or pg["diffs"] for pg in res["page_reads"])
        f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def read_pdf(pdf: Path, out: Path, n_runs: int = 2, domain: str | None = "sales", schema: bool | str = False) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    prog = out / "progress.json"
    step = lambda stage, done=0, total=0: prog.write_text(json.dumps({"stage": stage, "done": done, "total": total}), encoding="utf-8")
    res = {"format": FORMAT, "file": pdf.name, "model": llm.MODEL, "dpi": DPI, "runs_asked": n_runs, "schema": schema, "started": time.time()}
    try:
        step("render")
        images = render(pdf, out / "pages")
        res["pages"] = len(images)
        jobs = [(p, r) for p in range(len(images)) for r in range(n_runs)]
        step("read", 0, len(jobs))
        answers: dict[tuple[int, int], dict] = {}
        with ThreadPoolExecutor(min(PARALLEL, len(jobs))) as ex:  # the server answers them side by side
            futs = {ex.submit(read_page, images[p], "any" if schema == "any" else PAGE_SCHEMA if schema else None): (p, r) for p, r in jobs}
            for i, f in enumerate(as_completed(futs)):
                answers[futs[f]] = f.result()
                step("read", i + 1, len(jobs))
        step("check")
        res["page_reads"] = [check_reads(p + 1, [answers[(p, r)] for r in range(n_runs)], domain) for p in range(len(images))]
        res["flagged"] = any(pg["checks"] or pg["diffs"] for pg in res["page_reads"])
        res["status"] = "done"
    except PdfError as e:
        res.update(status="error", error=str(e))
    except Exception as e:  # the server or the model failed; said as it is
        res.update(status="error", error=f"{type(e).__name__}: {e}"[:500])
    res["finished"] = time.time()
    (out / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    prog.unlink(missing_ok=True)
    return res


def main(args: list[str]) -> int:
    if args and args[0] == "--recheck":  # --recheck <folder>...
        for d in args[1:]:
            r = recheck(Path(d))
            print(d, r.get("status"), "flagged" if r.get("flagged") else "ok")
        return 0
    pdf = Path(args[0])
    out = Path(args[args.index("--out") + 1]) if "--out" in args else Path("out/vlm_pdf") / pdf.stem
    n = int(args[args.index("--runs") + 1]) if "--runs" in args else 2
    domain = args[args.index("--domain") + 1] if "--domain" in args else "sales"
    r = read_pdf(pdf, out, n, domain, schema="any" if "--json-any" in args else "--schema" in args)
    print(json.dumps({k: r.get(k) for k in ("status", "error", "pages", "flagged")}, ensure_ascii=False))
    return 0 if r["status"] == "done" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
