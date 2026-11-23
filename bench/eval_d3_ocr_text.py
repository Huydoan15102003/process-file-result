"""Chữ của đáp án có trong OCR của bản PDF không (phụ lục 6 của reports/d3_complex_rubric.md)."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, ".")
from bench.eval_d3_complex import norm, in_range, scope, elements

PAGES = Path("out/d3_ocr/pages")


def print_ranges(pa):
    return [r for r in re.split(r"[,;]", (pa or "").replace("$", "").split("!")[-1]) if r]


def main():
    tot = defaultdict(lambda: [0, 0]); tot_in = defaultdict(lambda: [0, 0]); miss_num = []
    for x in scope():
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        ocr = norm("".join(p.read_text(encoding="utf-8") for p in sorted(PAGES.glob(x.stem + "_p*.md"))))
        for s in ans["sheets"]:
            pr = print_ranges(s.get("print_area"))
            def inside(a): return not pr or any(in_range(a, r) for r in pr)
            for c in s["cells"]:
                ts = [str(t) for t in (c.get("display"), c.get("value")) if t not in (None, "")]
                if not ts: continue
                kind = "merged" if any(in_range(c["addr"], m) for m in s["merged"]) else "cell"
                ok = any(norm(t) in ocr for t in ts)
                for T, cond in ((tot, True), (tot_in, inside(c["addr"]))):
                    if cond: T[kind][0] += ok; T[kind][1] += 1
                if not ok and all(re.fullmatch(r"[\d.,¥$%\-]+", norm(t)) for t in ts) and inside(c["addr"]):
                    miss_num.append((x.stem[:3], c["addr"], ts[0]))
        cells = {norm(t) for s in ans["sheets"] for c in s["cells"] for t in (c.get("display"), c.get("value")) if t not in (None, "")}
        for s in ans["sheets"]:
            for sh in s["shapes"] + s["textboxes"]:
                t = sh.get("text")
                if t and norm(t) not in cells:
                    ok = norm(t) in ocr; tot["shape"][0] += ok; tot["shape"][1] += 1; tot_in["shape"][0] += ok; tot_in["shape"][1] += 1
            for im in s["images"] + s["cell_images"]:
                t = im.get("content") or ""
                if not t: continue
                after = t.split(":", 1)[-1].split("：", 1)[-1]
                for key, v in (("image_whole", t), ("image_after_colon", after)):
                    ok = norm(v) in ocr; tot[key][0] += ok; tot[key][1] += 1; tot_in[key][0] += ok; tot_in[key][1] += 1
    for name, T in (("(a) mọi phần tử", tot), ("(b) trong vùng in", tot_in)):
        print(name, {k: f"{v[0]}/{v[1]}" for k, v in T.items()})
    print("ô số trong vùng in bị thiếu:", len(miss_num), miss_num[:15])


main()
