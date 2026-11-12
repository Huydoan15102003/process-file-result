"""Text a model reads that is not in the page's text layer: on these manual pages mostly words inside screenshots and
pictures (out/ocr_cand/manual_regress.py scores only the layer, so it cannot see them). Per page and model: letters/digits
of the answer, HTML tags, markdown/LaTeX markup and image tags removed, minus the layer's (multiset). Then how much of
HunyuanOCR's such text the other model also has. Pages and runs as manual_regress.py, chat mode.

    .venv/bin/python out/ocr_cand/image_text.py   -> out/ocr_cand/image_text.json
"""
import json, re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from manual_regress import layer, pages  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters  # noqa: E402


def plain(t):
    t = re.sub(r"<!--.*?-->", " ", t, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"\\[a-zA-Z]+", " ", t)  # LaTeX commands (\times, \cdot, \text)
    return t


def main():
    rows, seen, cache = [], set(), {}
    for set_, label, pdf, p, runs in pages():
        if label in seen:
            continue
        seen.add(label)
        a = Counter(letters(flat(layer(pdf, p))))
        got = {}
        for m, (base, stem) in runs.items():
            k = (base, stem)
            if k not in cache:
                cache[k] = pages_of(base / "chat" / stem, "chat")
            got[m] = cache[k].get(p)
        if any(v is None for v in got.values()):
            continue
        extra = {m: Counter(letters(flat(plain(t)))) - a for m, (t, _, _) in got.items()}
        h = extra["Hunyuan"]
        r = {"set": set_, "page": label, "layer": sum(a.values()), "img_tags_ovis": len(re.findall(r"<img ", got["Ovis"][0]))}
        for m in extra:
            r[m] = sum(extra[m].values())
        for m in ("Ovis", "LightOn"):
            r[f"hy_covered_by_{m}"] = sum((h & extra[m]).values())
        rows.append(r)
    Path("out/ocr_cand/image_text.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    s = lambda k, rs=rows: sum(r[k] for r in rs)
    print(f"{len(rows)} trang. Chữ ngoài lớp chữ: Hunyuan {s('Hunyuan')}, Ovis {s('Ovis')}, LightOn {s('LightOn')}")
    for m in ("Ovis", "LightOn"):
        print(f"  phần của Hunyuan mà {m} cũng có: {s(f'hy_covered_by_{m}') / s('Hunyuan'):.0%}")
    big = [r for r in rows if r["Hunyuan"] >= 60]
    for m in ("Ovis", "LightOn"):
        lost = [r for r in big if r[f"hy_covered_by_{m}"] < 0.5 * r["Hunyuan"]]
        print(f"  trang Hunyuan đọc >= 60 chữ ngoài lớp chữ: {len(big)}; {m} có dưới một nửa ở {len(lost)} trang")
        for r in sorted(lost, key=lambda r: -r["Hunyuan"])[:12]:
            print(f"     {r['page'][:60]:60} hy {r['Hunyuan']:4} {m} {r[m]:4} chung {r[f'hy_covered_by_{m}']:4} img {r['img_tags_ovis']}")


if __name__ == "__main__":
    main()
