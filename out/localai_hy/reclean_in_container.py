"""LocalAI RAG's clean_text, as it is and with one fix, on answers already recorded (no model call). Runs inside
localai-embedding (cwd /workspace) so LocalAI's own functions are used; LocalAI's code is not changed.

Fix: clean_text collapses any run of a repeated piece (remove_continuous_duplicates: "(.+?)\\1{4,}" and a word+separator
form), anywhere in the answer; that also shortens real data (100000 -> 10, a row of five "○" cells -> one). The fix
collapses a repeated piece only where it runs to the end of the answer, which is what a model stuck in a loop leaves
(the answer stops while it is still repeating); same minimum of 5 repeats as LocalAI. Line-block clean-up
(remove_repeated_blocks, remove_repeated_blocks_at_end) is kept as it is.

Input JSON {key: [page answer, ...]} in the file named by the first argument; output JSON {key: {"orig": [...], "fixed": [...], "fixed2": [... + tidy()], "retry_orig": [...],
"retry_fixed": [...]}} on stdout (retry_*: whether LocalAI's loop check would ask again, with each version).
    docker exec -i -w /workspace localai-embedding python - <in.json> < reclean_in_container.py
"""
import json, sys

import ai.utils_HunyanOCR as U

_orig = U.remove_continuous_duplicates


def collapse_tail(text, min_repeats=5):
    """the piece repeated at the very end of the text (an unfinished last copy allowed) -> one copy. Pieces up to 200
    characters: longer repeats span lines and are LocalAI's line-block clean-up's job."""
    t = text.rstrip()
    n = len(t)
    for u in range(1, min(200, n // min_repeats) + 1):
        for r in range(u):  # r: characters of an unfinished last copy
            end = n - r
            unit = t[end - u:end]
            if not unit.strip() or (r and not unit.startswith(t[end:])):
                continue
            k, cur = 1, end - u
            while cur >= u and t[cur - u:cur] == unit:
                k, cur = k + 1, cur - u
            if k >= min_repeats:
                return t[:cur] + unit
    return text


def tidy(text):
    """second part of the fix: what carries no information goes. A run of one punctuation mark used as a leader or a
    rule (. … ・ - ─ = _ ~ * #) is cut to three; a line holding only table bars and spaces (a row of empty cells,
    a markdown table rule "|---|") is dropped. Letters, digits and marks such as ○ × are never touched."""
    import re
    text = re.sub(r"([.…・･·\-─━=_~*#])\1{3,}", r"\1\1\1", text)
    return "\n".join(l for l in text.split("\n") if not re.fullmatch(r"[\s|:\-]*\|[\s|:\-]*", l))


def run(fn, raw):
    U.remove_continuous_duplicates = fn
    try:
        txt = U.remove_repeated_blocks(raw, 5)
        txt = U.remove_repeated_blocks_at_end(txt, 5)
        txt = U.remove_continuous_duplicates(txt, 5)
        return U.clean_text(raw), raw != txt
    finally:
        U.remove_continuous_duplicates = _orig


data = json.loads(open(sys.argv[1], encoding="utf-8").read())
out = {}
for k, pages in data.items():
    o = [run(_orig, p) for p in pages]
    f = [run(collapse_tail, p) for p in pages]
    out[k] = {"orig": [x[0] for x in o], "fixed": [x[0] for x in f], "fixed2": [tidy(x[0]) for x in f], "retry_orig": [x[1] for x in o], "retry_fixed": [x[1] for x in f]}
print(json.dumps(out, ensure_ascii=False))
