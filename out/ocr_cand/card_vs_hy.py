"""Every OCR candidate run the model card's way (out/ocr_cand/run.py: 200 dpi colour, the model's own prompt and settings,
out of LocalAI) on the 50 dev manual pages, against HunyuanOCR as LocalAI's chat runs it: layer letters/digits and numbers
found, text outside the layer that HunyuanOCR has and the model also has (screenshot text, as image_text.py), pages worse
than HunyuanOCR (as manual_regress.py). Ovis and LightOn 1B in LocalAI too, to see how far the card way is from LocalAI's.

    .venv/bin/python out/ocr_cand/card_vs_hy.py
"""
import json, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from image_text import plain  # noqa: E402
from manual_regress import layer  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import flat, letters, nums  # noqa: E402

C, L = Path("out/ocr_cand"), Path("out/localai_hy")
CARD = {"Ovis (card)": "ovis_r1", "LightOn 1B (card)": "lighton1b_r1", "LightOn 4B (card)": "lighton4b_r1",
        "Sarashina2.2 (card)": "sarashina_r1", "Xiaomi-OCR-0 (card)": "xiaomi_r1"}
LOCAL = {"Ovis (LocalAI)": "manual50_ovis_r1", "LightOn 1B (LocalAI)": "manual50_lighton_r1"}


def main():
    tot, n = Counter(), 0
    for pid in json.loads(Path("out/manual_dev/pages50.json").read_text()):
        t = layer(Path(f"out/manual_dev/pages50/{pid}.pdf"), 1)
        a, tn = Counter(letters(flat(t))), Counter(nums(t))
        if not a:
            continue
        n += 1
        got = {"Hunyuan (LocalAI)": (pages_of(L / "manual_dev_r1" / "chat" / pid, "chat").get(1) or ("",))[0]}
        got |= {m: (pages_of(L / d / "chat" / pid, "chat").get(1) or ("",))[0] for m, d in LOCAL.items()}
        got |= {m: (C / d / "manual" / pid / "raw.txt").read_text() for m, d in CARD.items()}
        hy = got["Hunyuan (LocalAI)"]
        hy_extra = Counter(letters(flat(plain(hy)))) - a
        hy_c, hy_n = sum((a & Counter(letters(flat(plain(hy))))).values()), sum((tn & Counter(nums(hy))).values())
        tot["layer"] += sum(a.values()); tot["numbers"] += sum(tn.values()); tot["hy_extra"] += sum(hy_extra.values())
        for m, txt in got.items():
            c = Counter(letters(flat(plain(txt))))
            ch, nu, ex = sum((a & c).values()), sum((tn & Counter(nums(txt))).values()), sum((hy_extra & (c - a)).values())
            tot[m, "chars"] += ch; tot[m, "numbers"] += nu; tot[m, "hy_extra"] += ex
            tot[m, "worse"] += ch < 0.98 * hy_c or nu < hy_n
            if sum(hy_extra.values()) >= 60:
                tot["big"] += m == "Hunyuan (LocalAI)"
                tot[m, "lost"] += ex < 0.5 * sum(hy_extra.values())
    print(f"{n} trang, {tot['layer']} chữ lớp chữ, {tot['numbers']} số; trang có >= 60 chữ trong ảnh (Hunyuan): {tot['big']}")
    for m in ["Hunyuan (LocalAI)", *LOCAL, *CARD]:
        print(f"{m:22} thân bài {tot[m, 'chars'] / tot['layer']:.1%}  số {tot[m, 'numbers']:4}  chữ ảnh {tot[m, 'hy_extra'] / tot['hy_extra']:4.0%}"
              f"  mất >1/2 chữ ảnh {tot[m, 'lost']}/{tot['big']}  kém Hunyuan {tot[m, 'worse']} trang")


if __name__ == "__main__":
    main()
