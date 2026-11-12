"""MinerU (standard tier, on this machine, as ingest/pdf_pages.py calls it) on the manual pages scored for HunyuanOCR,
OvisOCR3 and LightOnOCR-3 1B (out/ocr_cand/manual_regress.py pages()), scored the same way: layer letters/digits found,
layer numbers found; text outside the layer (screenshot text, image_text.py) and how much of HunyuanOCR's it has;
images MinerU leaves as a picture. HunyuanOCR, Ovis, LightOn: chat-mode answers already recorded.

    .venv/bin/python out/ocr_cand/mineru_pages.py   -> out/ocr_cand/mineru_pages.json
"""
import json, os, subprocess, sys, tempfile, zipfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from image_text import plain  # noqa: E402
from ingest.pdf_pages import MINERU, mineru_blocks  # noqa: E402
from manual_regress import layer, pages  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters, nums  # noqa: E402

OUT = Path("out/ocr_cand/mineru_pages")


def text_of(blocks):
    return "\n".join(b["text"] if "text" in b else "\n".join(" | ".join(r) for r in b["rows"]) for b in blocks)


def main():
    todo, seen = [], set()
    for set_, label, pdf, p, runs in pages():
        if label not in seen:
            seen.add(label)
            todo.append((set_, label, pdf, p, runs))
    OUT.mkdir(parents=True, exist_ok=True)
    one = []
    for i, (_, _, pdf, p, _) in enumerate(todo):
        f = OUT / f"in_{i:03}.pdf"
        subprocess.run(["pdfseparate", "-f", str(p), "-l", str(p), str(pdf), str(f)], check=True, capture_output=True)
        one.append(str(f))
    allpdf = OUT / "all.pdf"
    subprocess.run(["pdfunite", *one, str(allpdf)], check=True, capture_output=True)
    env = {**os.environ, "MINERU_TELEMETRY_DISABLED": "1"}
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run([MINERU, "parse", str(allpdf), "-o", tmp, "--tier", "standard", "--ocr-mode", "ocr", "-f", "zip"],
                           capture_output=True, text=True, env=env)
        z = next(Path(tmp).glob("*.zip"))
        with zipfile.ZipFile(z) as f:
            mid = json.loads(f.read("middle_json.json"))
            (OUT / "markdown.md").write_bytes(f.read("markdown.md"))
    by = {pg["page_idx"]: pg for pg in mid["pages"]}
    rows, cache = [], {}
    for i, (set_, label, pdf, p, runs) in enumerate(todo):
        truth = layer(pdf, p)
        a, tn = Counter(letters(flat(truth))), Counter(nums(truth))
        if not a:
            continue
        got = {}
        for m, (base, stem) in runs.items():
            k = (base, stem)
            if k not in cache:
                cache[k] = pages_of(base / "chat" / stem, "chat")
            got[m] = (cache[k].get(p) or ("",))[0]
        pg = by.get(i, {})
        got["MinerU"] = text_of(mineru_blocks(pg))
        r = {"set": set_, "page": label, "layer": sum(a.values()), "numbers": sum(tn.values()),
             "mineru_images": sum(b.get("type") == "image" for b in pg.get("blocks") or [])}
        hy_extra = Counter(letters(flat(plain(got["Hunyuan"])))) - a
        for m, t in got.items():
            c = Counter(letters(flat(plain(t))))
            r[f"{m} chars"] = sum((a & c).values())
            r[f"{m} numbers"] = sum((tn & Counter(nums(t))).values())
            r[f"{m} extra"] = sum((c - a).values())
            r[f"{m} hy_extra_covered"] = sum((hy_extra & (c - a)).values())
        rows.append(r)
    (OUT.parent / "mineru_pages.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    s = lambda k, rs=rows: sum(x[k] for x in rs)
    print(f"{len(rows)} trang, lớp chữ {s('layer')} chữ, {s('numbers')} số")
    hy = s("Hunyuan extra")
    big = [x for x in rows if x["Hunyuan extra"] >= 60]
    for m in ("Hunyuan", "Ovis", "LightOn", "MinerU"):
        lost = sum(x[f"{m} hy_extra_covered"] < 0.5 * x["Hunyuan extra"] for x in big)
        worse = sum(x[f"{m} chars"] < 0.98 * x["Hunyuan chars"] or x[f"{m} numbers"] < x["Hunyuan numbers"] for x in rows)
        print(f"{m:8} thân bài {s(m + ' chars') / s('layer'):.1%}  số {s(m + ' numbers')}  chữ trong ảnh so với Hunyuan "
              f"{s(m + ' hy_extra_covered') / hy:.0%}  mất >1/2 chữ ảnh: {lost}/{len(big)} trang  kém Hunyuan: {worse} trang")
    print("MinerU để nguyên ảnh:", s("mineru_images"), "ảnh ở", sum(x["mineru_images"] > 0 for x in rows), "trang")


if __name__ == "__main__":
    main()
