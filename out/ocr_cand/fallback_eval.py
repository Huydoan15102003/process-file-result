"""HunyuanOCR first, another model only on the pages HunyuanOCR leaves cut at the token limit (finish_reason "length"),
from LocalAI runs already recorded (chat mode, same page images): the 10 Estimate files and the manual pages of
manual_regress.py. Per set: layer letters/digits and numbers found, pages cut, pages read by the second model, and for
the manual pages the text outside the layer HunyuanOCR has (screenshot text) that the result keeps.

    .venv/bin/python out/ocr_cand/fallback_eval.py
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
import manual_regress as MR  # noqa: E402
from image_text import plain  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters, nums  # noqa: E402

L = Path("out/localai_hy")
EST = {"Hunyuan": "run1", "Ovis": "est10_ovis", "LightOn": "est10_lighton"}
WAYS = ["Hunyuan", "Ovis", "LightOn", "Hunyuan→Ovis", "Hunyuan→LightOn"]


def combine(per):
    """{way: [(text, cut)] per page} from {model: {page: (text, cut, retried)}}"""
    pg = sorted(per["Hunyuan"])
    out = {m: [per[m].get(p, ("", False))[:2] for p in pg] for m in ("Hunyuan", "Ovis", "LightOn")}
    for m in ("Ovis", "LightOn"):
        out[f"Hunyuan→{m}"] = [b if a[1] else a for a, b in zip(out["Hunyuan"], out[m])]
    return out


def add(tot, a, tn, ways, hy_extra=None):
    for w, pages in ways.items():
        t = "\n".join(x for x, _ in pages)
        c = Counter(letters(flat(plain(t))))
        tot[w, "chars"] += sum((a & c).values())
        tot[w, "numbers"] += sum((tn & Counter(nums(t))).values())
        tot[w, "cut"] += sum(cut for _, cut in pages)
        tot[w, "second"] += sum(h[1] for h in ways["Hunyuan"]) if "→" in w else 0
        if hy_extra is not None:
            tot[w, "hy_extra"] += sum((hy_extra & (c - a)).values())


def show(name, tot, extra):
    print(f"--- {name}: {tot['files']} file/trang, {tot['layer']} chữ lớp chữ, {tot['numbers']} số")
    for w in WAYS:
        s = f"{w:16} thân bài {tot[w, 'chars'] / tot['layer']:.1%}  số {tot[w, 'numbers']}  trang bị cắt {tot[w, 'cut']}"
        s += f"  trang đọc bằng model thứ hai {tot[w, 'second']}" if "→" in w else ""
        s += f"  chữ ảnh của Hunyuan {tot[w, 'hy_extra'] / tot['hy_extra']:.0%}" if extra else ""
        print(s)


def main():
    tot = Counter()
    for pdf in sorted(Path("out/ocr_cand/est10_in").glob("*.pdf")):
        t = MR.layer(pdf, 1) if False else __import__("subprocess").run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True).stdout
        a, tn = Counter(letters(flat(t))), Counter(nums(t))
        per = {m: pages_of(L / d / "chat" / pdf.stem, "chat") for m, d in EST.items()}
        tot["files"] += 1; tot["layer"] += sum(a.values()); tot["numbers"] += sum(tn.values())
        add(tot, a, tn, combine(per))
    show("Estimate (10 file)", tot, False)

    tot, seen, cache = Counter(), set(), {}
    for _, label, pdf, p, runs in MR.pages():
        if label in seen:
            continue
        seen.add(label)
        t = MR.layer(pdf, p)
        a, tn = Counter(letters(flat(t))), Counter(nums(t))
        if not a:
            continue
        per = {}
        for m, (base, stem) in runs.items():
            if (base, stem) not in cache:
                cache[base, stem] = pages_of(base / "chat" / stem, "chat")
            per[m] = {1: cache[base, stem].get(p, ("", False, False))}
        hy_extra = Counter(letters(flat(plain(per["Hunyuan"][1][0])))) - a
        tot["files"] += 1; tot["layer"] += sum(a.values()); tot["numbers"] += sum(tn.values())
        tot["hy_extra"] += sum(hy_extra.values())
        add(tot, a, tn, combine(per), hy_extra)
    show("Manual", tot, True)


if __name__ == "__main__":
    main()
