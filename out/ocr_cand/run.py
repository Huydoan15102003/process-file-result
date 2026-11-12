"""Candidate OCR VLMs on the same pages as the LocalAI HunyuanOCR test, each run the way its own model card says.
Pages: the 10 Estimate files and the PDF test set of the /pdf screen (all pages), and the 200 sampled dev manual
pages (out/manual_dev/pages.json).
Every page is rendered with pdftoppm at 200 dpi, then each model's own input bound and request settings apply.
Per page: raw.txt (the model's answer), page.md (after the model's own post-processing), and meta.json
(finish_reason, tokens, seconds, retry). The model is served by vLLM on --port, under the name "m".

    .venv/bin/python out/ocr_cand/run.py <model> <out dir> [--port 8032] [--only est10|pdf23|manual]
"""
import base64, io, json, re, subprocess, sys, tempfile, time, urllib.error, urllib.request
from collections import Counter
from pathlib import Path

from PIL import Image

EST = Path.home() / "Downloads/estimate10_src"
PDF23 = Path.home() / "Downloads/data_test_doc_file/02_PDF"
DPI = 200


def pages():
    """(set, page id, pdf, page number) for every page: est10 files whole, manual pages as their one-page PDFs"""
    for set_, pdfs in (("est10", sorted(EST.glob("*.pdf"))), ("pdf23", sorted(PDF23.rglob("*.pdf"))),
                       ("doctypes", sorted(Path("out/doctypes_ui").glob("*.pdf")))):  # a few whole files of ~/Downloads/doc_types_test
        for pdf in pdfs:
            if pdf.name == "h10_password.pdf":  # left out by the /pdf screen too: no password is guessed
                continue
            n = int(subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
            for p in range(1, n + 1):
                yield set_, f"{pdf.stem}_p{p}", pdf, p
    for pid in json.loads(Path("out/manual_dev/pages.json").read_text(encoding="utf-8")):
        yield "manual", pid, Path("out/manual_dev/pages") / f"{pid}.pdf", 1


def render(pdf, n, dpi=DPI):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(n), "-l", str(n), "-png", str(pdf), f"{t}/p"], check=True)
        return Image.open(next(Path(t).glob("p*"))).convert("RGB")


def post(port, body, timeout=900):
    req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": f"HTTP {e.code}: {e.read().decode(errors='replace')[:600]}"}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


def png_url(img):
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def otsl_to_html(block):
    """OTSL table (<fcel> text, <ecel> empty, <lcel>/<ucel>/<xcel> span continuations, <nl> row end) -> plain HTML table.
    Spans become empty cells, so columns stay aligned; enough to read rows and numbers."""
    rows = []
    for line in block.split("<nl>"):
        cells = [c.strip() for c in re.split(r"<(?:fcel|ecel|lcel|ucel|xcel)>", line)[1:]]
        if cells:
            rows.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return "<table>" + "".join(rows) + "</table>" if rows else block


def suspicious(text, finish):
    """Repetition check of the Xiaomi-OCR-0 evaluation pipeline (postprocess/repetition_guard.py, its defaults):
    cut at the token limit, or the end of the text is one unit repeated >= 8 times over >= 512 chars and >= half the text,
    or one line makes >= 80% of the lines (>= 8 times, >= 512 chars)."""
    if finish == "length":
        return "finish_reason_length"
    t = " ".join(text.split())
    for u in range(1, min(256, len(t) // 8) + 1):
        unit, cur, k = t[-u:], len(t) - u, 1
        while cur >= u and t[cur - u:cur] == unit:
            cur, k = cur - u, k + 1
        if k >= 8 and k * u >= 512 and k * u / len(t) >= 0.5:
            return "repeating_suffix"
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(lines) >= 8:
        line, k = Counter(lines).most_common(1)[0]
        if k >= 8 and len(line) * k >= 512 and k / len(lines) >= 0.8:
            return "dominant_repeated_line"
    return None


class Xiaomi:
    """Xiaomi-OCR-0, as evaluation_pipeline/e2e_img2md.py of github.com/SeerRay-Lab/Xiaomi-OCR-0 (read, not run):
    image fit in 2048 x 2048, the document prompt, temperature 0, top_p 0.8, no thinking, max_tokens 16384 (lowered
    to what the context leaves when needed), one retry with presence_penalty 1.5 when its repetition check flags the
    answer (kept only if the retry is not flagged), then OTSL tables turned into HTML. Its LaTeX delimiter clean-up
    and tail-repeat trimming are not reproduced."""
    PROMPT = ("Extract all information from the main body of the document image and represent it in markdown format, "
              "ignoring headers and footers. Tables should be expressed in OTSL format, formulas in the document should be "
              "represented using LATEX format, and the parsing should be organized according to the reading order.")

    def ask(self, port, img, presence, max_tokens=16384):
        img = img.copy()
        img.thumbnail((2048, 2048), Image.Resampling.LANCZOS)
        body = {"model": "m", "messages": [{"role": "user", "content": [{"type": "text", "text": self.PROMPT},
                                                                         {"type": "image_url", "image_url": {"url": png_url(img)}}]}],
                "temperature": 0.0, "top_p": 0.8, "presence_penalty": presence, "repetition_penalty": 1.0,
                "max_tokens": max_tokens, "chat_template_kwargs": {"enable_thinking": False}}
        r = post(port, body)
        m = re.search(r"(\d+) input tokens|prompt contains at least (\d+)|has (\d+) input", r.get("error", ""))
        if m and max_tokens == 16384:  # the card's 16384 does not fit next to the image in a 16384 context
            used = int(next(g for g in m.groups() if g))
            return self.ask(port, img, presence, 16384 - used - 16)
        return r

    def run(self, port, img):
        r = self.ask(port, img, 0.0)
        if "error" in r:
            return None, {"error": r["error"]}
        c = r["choices"][0]
        raw = c["message"]["content"] or ""
        meta = {"finish": c["finish_reason"], "prompt_tokens": r["usage"]["prompt_tokens"], "tokens": r["usage"]["completion_tokens"]}
        why = suspicious(raw, c["finish_reason"])
        if why:
            r2 = self.ask(port, img, 1.5)
            meta["retry"] = {"reason": why}
            if "error" not in r2:
                c2 = r2["choices"][0]
                raw2 = c2["message"]["content"] or ""
                ok = not suspicious(raw2, c2["finish_reason"])
                meta["retry"].update(finish=c2["finish_reason"], tokens=r2["usage"]["completion_tokens"], adopted=ok)
                if ok:
                    raw = raw2
                    meta.update(finish=c2["finish_reason"], tokens=r2["usage"]["completion_tokens"])
        return raw, meta

    def finish(self, raw):
        return re.sub(r"(?:<(?:fcel|ecel|lcel|ucel|xcel)>[^\n]*?)+(?:<nl>[^\n]*?)*(?=\n\n|\Z)",
                      lambda m: otsl_to_html(m.group(0)), raw, flags=re.S)


class LightOn:
    """LightOnOCR-3, as its model card says: page at 200 dpi scaled to a longest side of 1540 px, transcription mode
    (the image alone, no prompt), max_tokens 4096, temperature 0.2, top_p 0.9. No retry and no post-processing
    in the card. Sampling at 0.2, so runs differ: run it 3 times.
    The 4B card differs: 400 dpi scaled to a longest side of 2048 px, and thinking off."""
    dpi, edge, extra = DPI, 1540, {}

    def run(self, port, img):
        img = img.copy()
        k = self.edge / max(img.size)
        img = img.resize((round(img.width * k), round(img.height * k)), Image.Resampling.LANCZOS)
        r = post(port, {"model": "m", "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": png_url(img)}}]}],
                        "max_tokens": 4096, "temperature": 0.2, "top_p": 0.9, **self.extra})
        if "error" in r:
            return None, {"error": r["error"]}
        c = r["choices"][0]
        return c["message"]["content"] or "", {"finish": c["finish_reason"], "prompt_tokens": r["usage"]["prompt_tokens"],
                                               "tokens": r["usage"]["completion_tokens"]}

    def finish(self, raw):
        return raw


class LightOn4B(LightOn):
    dpi, edge, extra = 400, 2048, {"chat_template_kwargs": {"enable_thinking": False}}


class Ovis:
    """OvisOCR3, as its model card says: the document_markdown prompt (prompts/document_markdown.txt of the model),
    thinking off, temperature 0, max_tokens 16384, image between 448^2 and 2880^2 pixels (a 200 dpi A4 page fits as is;
    set on the server with --mm-processor-kwargs, since vLLM refuses it per request).
    Post-processing kept from the card: strip, drop image-tag blocks. Its repeated-tail clean-up is not reproduced."""
    PROMPT = (Path.home() / "models/OvisOCR3/prompts/document_markdown.txt").read_text(encoding="utf-8").strip()

    def run(self, port, img):
        r = post(port, {"model": "m", "messages": [{"role": "user", "content": [{"type": "image_url", "image_url": {"url": png_url(img)}},
                                                                                {"type": "text", "text": self.PROMPT}]}],
                        "max_tokens": 16384, "temperature": 0.0, "chat_template_kwargs": {"enable_thinking": False}})
        if "error" in r:
            return None, {"error": r["error"]}
        c = r["choices"][0]
        return c["message"]["content"] or "", {"finish": c["finish_reason"], "prompt_tokens": r["usage"]["prompt_tokens"],
                                               "tokens": r["usage"]["completion_tokens"]}

    def finish(self, raw):
        return "\n\n".join(b for b in re.split(r"\n\s*\n", raw.strip()) if not re.fullmatch(r"\s*<img [^>]*/?>\s*", b))


MODELS = {"xiaomi": Xiaomi, "lighton": LightOn, "lighton4b": LightOn4B, "ovis": Ovis}


def main(model, out, port, only):
    m = MODELS[model]()
    meta_f = out / "meta.json"
    meta = json.loads(meta_f.read_text(encoding="utf-8")) if meta_f.exists() else {}
    for set_, pid, pdf, n in pages():
        key = f"{set_}/{pid}"
        if (only and set_ != only) or key in meta:
            continue
        img = render(pdf, n, getattr(m, "dpi", DPI))
        t = time.time()
        raw, mm = m.run(port, img)
        mm.update(sec=round(time.time() - t, 1), size=img.size)
        d = out / set_ / pid
        d.mkdir(parents=True, exist_ok=True)
        if raw is not None:
            (d / "raw.txt").write_text(raw, encoding="utf-8")
            (d / "page.md").write_text(m.finish(raw), encoding="utf-8")
        meta[key] = mm
        meta_f.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(key, json.dumps(mm, ensure_ascii=False)[:250], flush=True)


if __name__ == "__main__":
    a = sys.argv
    main(a[1], Path(a[2]), int(a[a.index("--port") + 1]) if "--port" in a else 8032, a[a.index("--only") + 1] if "--only" in a else None)
