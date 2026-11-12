"""Product manual pages: OvisOCR3 and LightOnOCR-3 1B put in HunyuanOCR's place inside LocalAI's chat and RAG code, against
HunyuanOCR as LocalAI runs it, on the same page images. Pages: the 50 dev manual pages (out/manual_dev/pages50.json) and the
doc-type pages (out/ocr_cand/doctypes_picks.json, as out/ocr_cand/report_doctypes.py). Truth = each page's text layer.
Per page: letters/digits of the layer found, numbers of the layer found, cut at the token limit, <img> tags.
A page is "worse than HunyuanOCR" when the model finds < 98% of the layer characters HunyuanOCR found, or fewer layer
numbers. For those pages, evidence: layer lines HunyuanOCR's answer has and the model's lacks (letters/digits compared).

    .venv/bin/python out/ocr_cand/manual_regress.py   -> out/ocr_cand/manual_regress.json
"""
import json, re, subprocess, sys, unicodedata
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters, nums  # noqa: E402

L = Path("out/localai_hy")
MODELS = {"Hunyuan": ("manual_dev_r1", "doctypes_r1"), "Ovis": ("manual50_ovis_r1", "doctypes_ovis"),
          "LightOn": ("manual50_lighton_r1", "doctypes_lighton")}


def layer(pdf, p):
    return subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(pdf), "-"], capture_output=True, text=True).stdout


def key(t):
    return "".join(letters(flat(t)))


def pages():
    """(set, label, pdf, page in pdf, {model: run dir stem})"""
    for pid in json.loads(Path("out/manual_dev/pages50.json").read_text()):
        yield "manual50", pid, Path(f"out/manual_dev/pages50/{pid}.pdf"), 1, {m: (L / d[0], pid) for m, d in MODELS.items()}
    for pk in json.loads(Path("out/ocr_cand/doctypes_picks.json").read_text()):
        ui = Path("out/doctypes_ui")
        pdf = ui / pk["file"] if (ui / pk["file"]).exists() else next(ui.glob(f"*__{Path(pk['file']).stem}__p*.pdf"), None)
        if pdf is None:
            continue
        n = int(subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
        for p in range(1, n + 1):
            yield f"loai{pk['loai'][:2]}", f"{pdf.stem}#p{p}", pdf, p, {m: (L / d[1], pdf.stem) for m, d in MODELS.items()}


def main():
    seen, rows = set(), []
    cache = {}
    for set_, label, pdf, p, runs in pages():
        if label in seen:  # a file picked for two types
            continue
        seen.add(label)
        truth = layer(pdf, p)
        a, tn = Counter(letters(flat(truth))), Counter(nums(truth))
        if not a:
            continue
        for mode in ("chat", "rag"):
            got = {}
            for m, (base, stem) in runs.items():
                k = (base, mode, stem)
                if k not in cache:
                    cache[k] = pages_of(base / mode / stem, mode)
                got[m] = cache[k].get(p)
            if any(v is None for v in got.values()):
                continue
            r = {"set": set_, "page": label, "mode": mode, "layer_chars": sum(a.values()), "layer_numbers": sum(tn.values())}
            for m, (text, cut, retry) in got.items():
                b = Counter(letters(flat(text)))
                r[m] = {"chars": sum((a & b).values()), "numbers": sum((tn & Counter(nums(text))).values()), "cut": cut,
                        "img": len(re.findall(r"<img ", text)), "text": text}
            h = r["Hunyuan"]
            for m in ("Ovis", "LightOn"):
                x = r[m]
                x["worse"] = x["chars"] < 0.98 * h["chars"] or x["numbers"] < h["numbers"]
                x["better"] = x["chars"] > 1.02 * h["chars"] or x["numbers"] > h["numbers"]
                if x["worse"]:  # layer lines HunyuanOCR read and this model did not
                    hk, xk = key(h["text"]), key(x["text"])
                    lines = [l.strip() for l in truth.splitlines() if len(key(l)) >= 6]
                    x["missing"] = [l for l in lines if key(l) in hk and key(l) not in xk][:6]
            rows.append(r)
    for r in rows:
        for m in MODELS:
            r[m].pop("text")
    Path("out/ocr_cand/manual_regress.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for mode in ("chat", "rag"):
        rs = [r for r in rows if r["mode"] == mode]
        lc, ln = sum(r["layer_chars"] for r in rs), sum(r["layer_numbers"] for r in rs)
        print(f"== {mode}: {len(rs)} trang")
        for m in MODELS:
            s = lambda k: sum(r[m][k] for r in rs)
            extra = "" if m == "Hunyuan" else f" | hơn Hunyuan {sum(r[m]['better'] for r in rs)}, kém {sum(r[m]['worse'] for r in rs)}"
            print(f"  {m:8} chữ {s('chars') / lc:.1%}  số {s('numbers')}/{ln}  cắt {s('cut')}  trang có <img> {sum(r[m]['img'] > 0 for r in rs)}{extra}")


if __name__ == "__main__":
    main()
