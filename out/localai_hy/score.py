"""Score what LocalAI's own code passed on (final.txt of in_container.py) for the 10 Estimate files, with the measures of
out/hunyuan/score15.py: numbers found, rows kept, 御見積金額 / 消費税 / 税込金額 groups on one row, against the text layer.
chat: final.txt is the raw model answer, its HTML tables read one row per line (md_blocks), as score15 does.
rag:  final.txt is LocalAI's cleaned text (tables already turned into text lines), taken as it is.
From calls.json: model calls, pages cut at the token limit, pages retried by RAG, errors, seconds.

    .venv/bin/python out/localai_hy/score.py <run dir>
"""
import json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "out/hunyuan")
from bench.collect_readers import md_blocks  # noqa: E402
from bench.compare_pdf_layer import nums  # noqa: E402
from score15 import GROUP, measure, truth  # noqa: E402


def text_of(mode, final):
    if mode == "rag":
        return "\n".join(l for l in final.splitlines() if not l.startswith("<!-- page_"))
    lines = []
    for b in md_blocks(final):
        lines += [" | ".join(c or "" for c in r) for r in b["rows"]] if b["type"] == "table" else [b["text"]]
    return "\n".join(lines)


def score(run: Path):
    out = {}
    for mode in ("chat", "rag"):
        if not (run / mode).exists():
            continue
        res, tot = {}, Counter()
        for d in sorted((run / mode).iterdir()):
            ttext, _ = truth("est10", d.name)
            text = text_of(mode, (d / "final.txt").read_text(encoding="utf-8"))
            r = measure(text, ttext, None)
            groups = [tuple(x.replace(",", "") for x in g) for g in GROUP.findall(ttext)]
            outl = [Counter(nums(l)) for l in text.splitlines()]
            r["groups_in_one_row"] = (sum(any(all(c[x] for x in g) for c in outl) for g in groups), len(groups))
            c = json.loads((d / "calls.json").read_text(encoding="utf-8"))
            calls = [x for x in c["calls"] if "raw" in x or "error" in x]
            pages = sum("page" in x for x in c["calls"]) or len(calls)
            r.update(error=c["error"], calls=len(calls), pages=pages, cut=sum(x.get("finish") == "length" for x in calls),
                     sec=c["sec"])
            res[d.name] = r
            for m in ("numbers", "rows", "groups_in_one_row"):
                tot[m + " ok"] += r[m][0]
                tot[m + " n"] += r[m][1]
            for m in ("calls", "pages", "cut", "sec"):
                tot[m] += r[m]
            tot["files with error"] += bool(r["error"])
        total = {m: f"{tot[m + ' ok']}/{tot[m + ' n']}" for m in ("numbers", "rows", "groups_in_one_row")}
        total.update({m: round(tot[m], 1) for m in ("pages", "calls", "cut", "files with error", "sec")})
        out[mode] = {"total": total, "files": {k: {m: ("{}/{}".format(*v) if isinstance(v, tuple) else v) for m, v in r.items()}
                                               for k, r in res.items()}}
    (run / "score.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    for d in sys.argv[1:]:
        for mode, r in score(Path(d)).items():
            print(d, mode, json.dumps(r["total"], ensure_ascii=False))
