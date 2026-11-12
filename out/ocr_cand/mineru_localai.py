"""MinerU in HunyuanOCR's place inside LocalAI (out/ocr_cand/run_mineru_localai.sh), scored with HunyuanOCR, OvisOCR3 and
LightOnOCR-3 1B on the same pages and the same way as manual_regress.py and image_text.py, chat and RAG:
layer letters/digits and numbers found, pages cut at the token limit, RAG retries, text outside the layer (screenshot
text) that HunyuanOCR has and the model also has, pages worse than HunyuanOCR (< 98% of its layer characters or fewer
layer numbers), reading seconds.

    .venv/bin/python out/ocr_cand/mineru_localai.py   -> out/ocr_cand/mineru_localai.json
"""
import json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
import manual_regress as MR  # noqa: E402
from image_text import plain  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters, nums  # noqa: E402

MR.MODELS["MinerU"] = ("manual50_mineru_r1", "doctypes_mineru")
NAMES = list(MR.MODELS)


def secs(d: Path):
    if not (d / "calls.json").exists():
        return 0.0
    return sum(x.get("sec", 0) for x in json.loads((d / "calls.json").read_text())["calls"])


def main():
    rows, seen, cache, sec = [], set(), {}, Counter()
    for set_, label, pdf, p, runs in MR.pages():
        if label in seen:
            continue
        seen.add(label)
        truth = MR.layer(pdf, p)
        a, tn = Counter(letters(flat(truth))), Counter(nums(truth))
        if not a:
            continue
        for mode in ("chat", "rag"):
            got = {}
            for m, (base, stem) in runs.items():
                k = (base, mode, stem)
                if k not in cache:
                    cache[k] = pages_of(base / mode / stem, mode)
                    sec[(m, mode)] += secs(base / mode / stem)
                got[m] = cache[k].get(p, ("", False, False))
            r = {"set": set_, "page": label, "mode": mode, "layer": sum(a.values()), "numbers": sum(tn.values())}
            hy_extra = Counter(letters(flat(plain(got["Hunyuan"][0])))) - a
            r["hy_extra"] = sum(hy_extra.values())
            for m, (t, cut, retried) in got.items():
                c = Counter(letters(flat(plain(t))))
                r[m] = {"chars": sum((a & c).values()), "numbers": sum((tn & Counter(nums(t))).values()), "cut": cut,
                        "retried": retried, "hy_extra": sum((hy_extra & (c - a)).values())}
            rows.append(r)
    Path("out/ocr_cand/mineru_localai.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for mode in ("chat", "rag"):
        rs = [r for r in rows if r["mode"] == mode]
        tot = lambda k: sum(r[k] for r in rs)
        big = [r for r in rs if r["hy_extra"] >= 60]
        print(f"--- {mode}: {len(rs)} trang, {tot('layer')} chữ lớp chữ, {tot('numbers')} số")
        for m in NAMES:
            g = lambda k, m=m: sum(r[m][k] for r in rs)
            worse = sum(r[m]["chars"] < 0.98 * r["Hunyuan"]["chars"] or r[m]["numbers"] < r["Hunyuan"]["numbers"] for r in rs)
            better = sum(r[m]["chars"] > 1.02 * r["Hunyuan"]["chars"] or r[m]["numbers"] > r["Hunyuan"]["numbers"] for r in rs)
            lost = sum(r[m]["hy_extra"] < 0.5 * r["hy_extra"] for r in big)
            print(f"{m:8} thân bài {g('chars') / tot('layer'):.1%}  số {g('numbers')}  cắt {g('cut')}  gọi lại {g('retried')}  "
                  f"chữ ảnh {g('hy_extra') / tot('hy_extra'):.0%}  mất >1/2 chữ ảnh {lost}/{len(big)}  "
                  f"hơn/kém Hunyuan {better}/{worse}  {sec[(m, mode)]:.0f}s")


if __name__ == "__main__":
    main()
