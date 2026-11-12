"""HunyuanOCR pages that end cut at the token limit in LocalAI (chat runs: 10 Estimate files, manual pages of
manual_regress.py), asked again of LocalAI's own HunyuanOCR server (localai-vllm, as it runs) with LocalAI's RAG image
(200 dpi, grey) and prompt and settings, repetition_penalty 1.0 / 1.05 / 1.1. Per page and penalty: how the answer ends,
tokens, seconds, layer numbers found. Whether a penalty is a way out of HunyuanOCR's loops, and what it costs.

    .venv/bin/python out/ocr_cand/hy_penalty.py   -> out/ocr_cand/hy_penalty.json
"""
import base64, io, json, subprocess, sys, time, urllib.request
from collections import Counter
from pathlib import Path

import pypdfium2 as pdfium

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
import manual_regress as MR  # noqa: E402
from report_doctypes import pages_of  # noqa: E402
from score import nums  # noqa: E402

L = Path("out/localai_hy")
PROMPT = ("Extract all information from the main body of the document image and represent it in markdown format, ignoring "
          "headers and footers.Tables should be expressed in HTML format, formulas in the document should be represented "
          "using LaTeX format, and the parsing should be organized according to the reading order.")
URL = "http://localhost:8030/v1/chat/completions"


def ask(body):
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=3600).read())


def cut_pages():
    for pdf in sorted(Path("out/ocr_cand/est10_in").glob("*.pdf")):
        for p, (_, cut, _) in pages_of(L / "run1" / "chat" / pdf.stem, "chat").items():
            if cut:
                yield pdf.stem, pdf, p
    seen = set()
    for _, label, pdf, p, runs in MR.pages():
        base, stem = runs["Hunyuan"]
        if label not in seen and pages_of(base / "chat" / stem, "chat").get(p, ("", False))[1]:
            seen.add(label)
            yield label, pdf, p


def image(pdf, p):
    buf = io.BytesIO()
    pdfium.PdfDocument(str(pdf))[p - 1].render(scale=200 / 72).to_pil().convert("L").save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def main():
    rows = []
    for label, pdf, p in cut_pages():
        tn = Counter(nums(MR.layer(pdf, p)))
        img = image(pdf, p)
        for pen in (1.0, 1.05, 1.1):
            t = time.time()
            c = ask({"model": "/workspace/HunyuanOCR", "temperature": 0, "top_p": 0.95, "seed": 1234, "top_k": 1,
                     "repetition_penalty": pen,
                     "messages": [{"role": "system", "content": ""},
                                  {"role": "user", "content": [{"type": "image_url", "image_url": {"url": img}},
                                                               {"type": "text", "text": PROMPT}]}]})
            txt = c["choices"][0]["message"]["content"] or ""
            r = {"page": label, "penalty": pen, "finish": c["choices"][0]["finish_reason"], "tokens": c["usage"]["completion_tokens"],
                 "sec": round(time.time() - t, 1), "numbers": f"{sum((tn & Counter(nums(txt))).values())}/{sum(tn.values())}",
                 "raw": txt}
            rows.append(r)
            print(f"{label[:45]:45} pen {pen:<4} {r['finish']:6} {r['tokens']:5} tok {r['sec']:6}s số {r['numbers']}", flush=True)
    Path("out/ocr_cand/hy_penalty.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
