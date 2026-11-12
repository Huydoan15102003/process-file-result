"""Score OCR runs on the same pages with the same measures, so candidates and LocalAI's HunyuanOCR compare directly.

est10 and pdf23 (truth of each file as out/hunyuan/score15.py takes it; pdf23 totals without h11): numbers found, rows kept, 御見積金額 / 消費税 / 税込金額 groups on
one row, pages cut at the token limit.
manual (truth = the text layer of each one-page PDF; pages without a text layer are only counted): characters of the
layer found (multiset overlap of letters and digits), numbers found, characters not in the layer, pages cut, empty.

A run is either a candidate dir of out/ocr_cand/run.py (<run>/<set>/<page>/page.md, <run>/meta.json) or
localai:<dir>/<chat|rag> of out/localai_hy (final.txt and calls.json per file or per one-page PDF).

    .venv/bin/python out/ocr_cand/score.py <run> [<run> ...]
"""
import json, re, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, ".")
sys.path.insert(0, "out/hunyuan")
from bench.collect_readers import md_blocks  # noqa: E402
from bench.compare_pdf_layer import flat, nums  # noqa: E402
from score15 import GROUP, measure, truth  # noqa: E402

PAGES = json.loads(Path("out/manual_dev/pages.json").read_text(encoding="utf-8"))


def lines_of(text, cleaned=False):
    """text as lines, HTML / markdown tables one row per line; LocalAI's RAG text is already lines"""
    if cleaned:
        return "\n".join(l for l in text.splitlines() if not l.startswith("<!-- page_"))
    out = []
    for b in md_blocks(text):
        out += [" | ".join(c or "" for c in r) for r in b["rows"]] if b["type"] == "table" else [b["text"]]
    return "\n".join(out)


def load(run):
    """{(set, page id): (text, meta)}; LocalAI est10 entries are whole files (page id = stem)"""
    res = {}
    if run.startswith("localai:"):
        d = Path(run[8:])
        for f in sorted(x for x in d.iterdir() if x.is_dir()):
            c = json.loads((f / "calls.json").read_text(encoding="utf-8"))
            # one list of model calls per page: RAG marks pages and may call twice (its retry), chat calls once per page
            per_page = []
            for x in c["calls"]:
                if "page" in x or not per_page or d.name == "chat":
                    per_page.append([])
                if "raw" in x or "error" in x:
                    per_page[-1].append(x)
            per_page = [q for q in per_page if q]
            set_ = "manual" if f.name in PAGES else "pdf23" if "pdf23" in d.parent.name else "est10"
            res[(set_, f.name)] = (lines_of((f / "final.txt").read_text(encoding="utf-8"), d.name == "rag"),
                                   {"cut": sum(q[-1].get("finish") == "length" for q in per_page), "pages": len(per_page),
                                    "retry": sum(len(q) > 1 for q in per_page), "sec": c["sec"], "error": c["error"]})
        return res
    d = Path(run)
    for key, m in json.loads((d / "meta.json").read_text(encoding="utf-8")).items():
        set_, pid = key.split("/", 1)
        f = d / key / "page.md"
        res[(set_, pid)] = (lines_of(f.read_text(encoding="utf-8")) if f.exists() else "",
                            {"cut": int(m.get("finish") == "length"), "pages": 1, "sec": m.get("sec", 0), "error": m.get("error"),
                             "retry": "retry" in m})
    return res


def letters(t):
    """letters and digits only: punctuation such as table-of-contents leader dots would otherwise weigh as text"""
    return [ch for ch in t if unicodedata.category(ch)[0] in "LN"]


def layer(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def score(run):
    res, tot, files = load(run), Counter(), {}
    est = {}
    for (set_, pid), (text, m) in res.items():
        if set_ in ("est10", "pdf23"):
            stem = pid.rsplit("_p", 1)[0] if re.search(r"_p\d+$", pid) and not run.startswith("localai:") else pid
            e = est.setdefault((set_, stem), {"text": [], "cut": 0, "pages": 0, "sec": 0, "error": 0, "retry": 0})
            e["text"].append(text)
            for k in ("cut", "pages", "sec"):
                e[k] += m[k]
            e["error"] += bool(m["error"])
            e["retry"] += int(m.get("retry", 0))
    for (set_, stem), e in sorted(est.items()):
        ttext, tdict = truth(set_, stem)
        text = "\n".join(e["text"])
        r = measure(text, ttext, tdict)
        if set_ == "est10":
            groups = [tuple(x.replace(",", "") for x in g) for g in GROUP.findall(ttext)]
            outl = [Counter(nums(l)) for l in text.splitlines()]
            r["groups_in_one_row"] = (sum(any(all(c[x] for x in g) for c in outl) for g in groups), len(groups))
        # pdf23 totals leave out h11, whose truth is its own broken text layer (as out/hunyuan/score15.py)
        g = set_ if stem != "h11_fonts_not_embedded" else "h11"
        for k in ("numbers", "rows", "groups_in_one_row"):
            if k in r:
                tot[f"{g} {k} ok"] += r[k][0]
                tot[f"{g} {k} n"] += r[k][1]
        for k in ("cut", "pages", "sec", "error", "retry"):
            tot[f"{g} {k}"] += e[k]
        r.update(cut=e["cut"], pages=e["pages"])
        files[stem] = {k: ("{}/{}".format(*v) if isinstance(v, tuple) else v) for k, v in r.items() if k != "text_not_in_file"}
    for (set_, pid), (text, m) in sorted(res.items()):
        if set_ != "manual":
            continue
        t = layer(Path("out/manual_dev/pages") / f"{pid}.pdf")
        a, b = Counter(letters(flat(t))), Counter(letters(flat(text)))
        tn, on = Counter(nums(t)), Counter(nums(text))
        p = {"layer_chars": sum(a.values()), "chars_found": sum((a & b).values()), "chars_not_in_layer": sum((b - a).values()),
             "numbers_found": sum((tn & on).values()), "numbers": sum(tn.values()), "cut": m["cut"], "error": bool(m["error"]),
             "empty": not text.strip(), "sec": m["sec"], "retry": bool(m.get("retry"))}
        files[pid] = p
        g = "manual" if p["layer_chars"] else "manual_no_layer"
        tot[f"{g} pages"] += 1
        for k in ("layer_chars", "chars_found", "chars_not_in_layer", "numbers_found", "numbers", "cut", "error", "empty", "sec", "retry"):
            tot[f"{g} {k}"] += p[k]
    total = {}
    for g, name in (("est10", "est10"), ("pdf23", "pdf23-h11")):
        if tot[f"{g} pages"]:
            total[name] = {m: f"{tot[f'{g} {k} ok']}/{tot[f'{g} {k} n']}" for m, k in (("numbers", "numbers"), ("rows", "rows"), ("groups", "groups_in_one_row"))
                           if tot[f"{g} {k} n"]}
            total[name].update({"pages cut": f"{tot[f'{g} cut']}/{tot[f'{g} pages']}", "errors": tot[f"{g} error"],
                                "retried": tot[f"{g} retry"], "sec": round(tot[f"{g} sec"], 1)})
    if tot["manual pages"]:
        total["manual"] = {"pages": tot["manual pages"],
                           "chars found": f"{tot['manual chars_found'] / tot['manual layer_chars']:.1%}",
                           "chars not in layer": f"{tot['manual chars_not_in_layer'] / tot['manual layer_chars']:.1%}",
                           "numbers": f"{tot['manual numbers_found']}/{tot['manual numbers']}",
                           "cut": tot["manual cut"], "errors": tot["manual error"], "empty": tot["manual empty"],
                           "retried": tot["manual retry"], "sec": round(tot["manual sec"], 1),
                           "no-layer pages (cut/empty)": f"{tot['manual_no_layer pages']} ({tot['manual_no_layer cut']}/{tot['manual_no_layer empty']})"}
    out = Path(run[8:] if run.startswith("localai:") else run)
    (out / "score.json").write_text(json.dumps({"total": total, "files": files}, ensure_ascii=False, indent=1), encoding="utf-8")
    return total


if __name__ == "__main__":
    for r in sys.argv[1:]:
        print(r, json.dumps(score(r), ensure_ascii=False))
