"""What each step of LocalAI's reading code does to a model's output, the same model on the same pages read four ways:
  card      the model card's way, out of LocalAI (out/ocr_cand/run.py: 200 dpi colour, the model's own settings; Ovis:
            its raw answer, image tags kept)
  rag_raw   LocalAI RAG's image (200 dpi, grey), the model's answer before LocalAI touches it  -> card vs rag_raw = grey
  chat      LocalAI chat's image (300 dpi, grey), the model's answer as the chat LLM gets it  -> rag_raw vs chat = 300 dpi
  rag       what LocalAI RAG passes on to chunking, after its clean_text                       -> rag_raw vs rag = clean_text
Pages: the 50 dev manual pages (pages50.json) and the 10 Estimate files. Truth: the text layer of each page/file.
Also: numbers clean_text breaks, with examples (a number in the answer that is no longer in what RAG passes on).

    .venv/bin/python out/ocr_cand/localai_logic.py   -> out/ocr_cand/localai_logic.json
"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from score import flat, letters, lines_of, nums  # noqa: E402

L, C = Path("out/localai_hy"), Path("out/ocr_cand")
P50 = json.loads(Path("out/manual_dev/pages50.json").read_text())
EST = sorted(f.stem for f in Path("out/ocr_cand/est10_in").glob("*.pdf"))
RUNS = {"Hunyuan": {"card": None, "manual": "manual_dev_r1", "est10": "run1"},
        "Ovis": {"card": "ovis_r1", "manual": "manual50_ovis_r1", "est10": "est10_ovis"},
        "LightOn": {"card": "lighton1b_r1", "manual": "manual50_lighton_r1", "est10": "est10_lighton"}}


def layer(pdf):
    return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout


def answers(d: Path, mode):
    """per page: the model's last answer (LocalAI keeps the last of a RAG retry)"""
    per = []
    for x in json.loads((d / "calls.json").read_text())["calls"]:
        if "page" in x or not per or mode == "chat":
            per.append([])
        if "raw" in x:
            per[-1].append(x["raw"] or "")
    return [q[-1] for q in per if q]


def variants(model, set_, f):
    r = RUNS[model]
    d = L / r[set_ if set_ == "est10" else "manual"]
    out = {"chat": "\n".join(answers(d / "chat" / f, "chat")), "rag_raw": "\n".join(answers(d / "rag" / f, "rag")),
           "rag": (d / "rag" / f / "final.txt").read_text()}
    if r["card"]:
        sub = "est10" if set_ == "est10" else "manual"
        ps = sorted((C / r["card"] / sub).glob(f"{f}_p*")) if set_ == "est10" else [C / r["card"] / sub / f]
        out["card"] = "\n".join((p / "raw.txt").read_text() for p in ps if (p / "raw.txt").exists())
    return out


def main():
    res, broken = {}, {}
    for model in RUNS:
        for set_, files in (("manual", P50), ("est10", EST)):
            tot = Counter()
            for f in files:
                pdf = Path(f"out/manual_dev/pages50/{f}.pdf") if set_ == "manual" else Path(f"out/ocr_cand/est10_in/{f}.pdf")
                t = layer(pdf)
                a, tn = Counter(letters(flat(t))), Counter(nums(t))
                if not a:
                    continue
                v = variants(model, set_, f)
                tot["chars"] += sum(a.values())
                tot["numbers"] += sum(tn.values())
                for k, text in v.items():
                    text = lines_of(text, k == "rag")
                    tot[f"{k} chars"] += sum((a & Counter(letters(flat(text)))).values())
                    tot[f"{k} numbers"] += sum((tn & Counter(nums(text))).values())
                # numbers of the layer the raw RAG answer had and clean_text's output lacks
                raw_n, fin_n = Counter(nums(lines_of(v["rag_raw"]))) & tn, Counter(nums(lines_of(v["rag"], True))) & tn
                lost = raw_n - fin_n
                if lost:
                    broken.setdefault(model, []).append({"set": set_, "file": f, "lost": sorted(lost.elements())[:12],
                                                         "n": sum(lost.values())})
            res[f"{model} {set_}"] = dict(tot)
    Path("out/ocr_cand/localai_logic.json").write_text(json.dumps({"totals": res, "clean_text_lost": broken}, ensure_ascii=False, indent=1))
    for k, t in res.items():
        row = [f"{v}: {t[v + ' chars'] / t['chars']:.1%} · {t[v + ' numbers']}/{t['numbers']}" for v in ("card", "rag_raw", "chat", "rag") if v + " chars" in t]
        print(f"{k:16}", " | ".join(row))
    for m, b in broken.items():
        print(m, "clean_text làm mất", sum(x["n"] for x in b), "số ở", len(b), "file:", [(x["file"], x["lost"][:5]) for x in b[:5]])


if __name__ == "__main__":
    main()
