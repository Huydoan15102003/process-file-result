"""Run LocalAI's own document-reading code on PDFs, inside the LocalAI container, with no change to LocalAI.

    chat  (in localai-chat, cwd /app):            services.file_extractor.extract_text -> the text the chat LLM gets
    rag   (in localai-embedding, cwd /workspace): ai.vision_toc._render_pdf_pages_to_images (200 dpi) then
                                                  ai.utils_HunyanOCR.ocr_with_hunyanOCR_vllm per page -> the page text RAG chunks

The OpenAI client's create() is wrapped only to record what LocalAI does not keep (raw answer, finish_reason, tokens).
With HY_SWAP=ovis|lighton (and HY_SWAP_URL, the model's vLLM server; HY_SWAP_PROMPT for Ovis), each call goes to that
model instead of HunyuanOCR: LocalAI's own page image, nothing else of LocalAI's request; the model's own prompt and
settings from its model card. Everything before and after the call (rendering, RAG retry, clean_text) stays LocalAI's.
With HY_SWAP=hunyuan, LocalAI's request goes unchanged to another HunyuanOCR server (HY_SWAP_URL: other server flags).
HY_FIX (comma list; maxtok=N sets max_tokens; penalty=x: an answer cut at the limit is asked again with that
repetition_penalty and the retry kept if it ends on its own) changes the call itself, as a fix LocalAI could make around its call:
  maxpx=<N>      page image scaled down to at most N pixels before sending (fewer image tokens, more room for the answer)
  split          an answer cut at the token limit is redone as the top and bottom halves of the page (5% overlap), joined
  penalty=<x>    an answer cut at the token limit is asked again with repetition_penalty x; the second answer is kept
Writes <out>/<mode>/<stem>/: final.txt (what LocalAI passes on), calls.json (one entry per model call, in order).

    python - <mode> <out dir> <pdf> [<pdf> ...]  < in_container.py
"""
import base64, copy, io, json, os, sys, tempfile, time
from pathlib import Path

from openai import OpenAI
from openai.resources.chat.completions import Completions

CALLS = []
_create = Completions.create
SWAP = os.environ.get("HY_SWAP")
SWAP_CLIENT = OpenAI(api_key="EMPTY", base_url=os.environ["HY_SWAP_URL"], timeout=3600) if SWAP else None
FIX = dict((f.split("=") + [""])[:2] for f in os.environ.get("HY_FIX", "").split(",") if f)


def image_part(kw):
    return next(c for m in kw["messages"] if isinstance(m["content"], list) for c in m["content"] if c["type"] == "image_url")


def with_image(kw, fn):
    """kw with its page image replaced by fn(PIL image), sent as PNG under the same data URL prefix"""
    from PIL import Image
    kw = copy.deepcopy(kw)
    part = image_part(kw)
    head, b64 = part["image_url"]["url"].split(",", 1)
    img = fn(Image.open(io.BytesIO(base64.b64decode(b64))))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    part["image_url"]["url"] = head + "," + base64.b64encode(buf.getvalue()).decode()
    return kw


def shrink(n):
    def fn(img):
        k = (n / (img.width * img.height)) ** 0.5
        return img if k >= 1 else img.resize((int(img.width * k), int(img.height * k)))
    return fn


def half(top):
    def fn(img):
        h = img.height
        return img.crop((0, 0, img.width, int(h * 0.55))) if top else img.crop((0, int(h * 0.45), img.width, h))
    return fn


def swapped(kw):
    """LocalAI's request -> the same page image for the swapped-in model, with that model's own prompt and settings
    (as out/ocr_cand/run.py: Ovis document_markdown prompt, temperature 0, 16384 tokens, no thinking;
    LightOnOCR-3 transcription mode, the image alone, temperature 0.2, top_p 0.9, 4096 tokens)"""
    img = next(c for m in kw["messages"] if isinstance(m["content"], list) for c in m["content"] if c["type"] == "image_url")
    if SWAP == "ovis":
        return {"model": "m", "messages": [{"role": "user", "content": [img, {"type": "text", "text": os.environ["HY_SWAP_PROMPT"]}]}],
                "max_tokens": 16384, "temperature": 0.0, "extra_body": {"chat_template_kwargs": {"enable_thinking": False}}}
    return {"model": "m", "messages": [{"role": "user", "content": [img]}], "max_tokens": 4096, "temperature": 0.2, "top_p": 0.9}


def create(self, *a, **kw):
    if SWAP in ("ovis", "lighton"):
        self, kw = SWAP_CLIENT.chat.completions, swapped(kw)
    elif SWAP == "hunyuan":
        self = SWAP_CLIENT.chat.completions
    if "maxtok" in FIX and SWAP not in ("ovis", "lighton"):
        kw = {**kw, "max_tokens": int(FIX["maxtok"])}
    if "maxpx" in FIX:
        kw = with_image(kw, shrink(int(FIX["maxpx"])))
    t = time.time()
    fixed = None
    try:
        r = _create(self, *a, **kw)
        c = r.choices[0]
        if c.finish_reason == "length" and "penalty" in FIX:
            kw2 = copy.deepcopy(kw)
            kw2.setdefault("extra_body", {})["repetition_penalty"] = float(FIX["penalty"])
            r2 = _create(self, *a, **kw2)
            fixed = {"penalty_finish": r2.choices[0].finish_reason, "first_tokens": r.usage.completion_tokens,
                     "first_raw": c.message.content, "retry_tokens": r2.usage.completion_tokens}
            if r2.choices[0].finish_reason == "stop":  # the retry is kept only when it ends on its own
                r = r2
        c = r.choices[0]
        if c.finish_reason == "length" and "split" in FIX:  # still cut: the page in two halves, HunyuanOCR on each
            fixed = {**(fixed or {}), "split": True}
            parts = [_create(self, *a, **with_image(kw, half(top))) for top in (True, False)]
            c.message.content = "\n\n".join(x.choices[0].message.content or "" for x in parts)
            c.finish_reason = "length" if any(x.choices[0].finish_reason == "length" for x in parts) else "stop"
            r.usage.completion_tokens = sum(x.usage.completion_tokens for x in parts)
    except Exception as e:  # LocalAI lets these propagate; record and re-raise
        CALLS.append({"error": f"{type(e).__name__}: {str(e)[:500]}", "sec": round(time.time() - t, 1)})
        raise
    c = r.choices[0]
    CALLS.append({"finish": c.finish_reason, "prompt_tokens": r.usage.prompt_tokens, "tokens": r.usage.completion_tokens,
                  "sec": round(time.time() - t, 1), "raw": c.message.content, **({"fixed": fixed} if fixed else {})})
    return r


Completions.create = create

# HY_PATCH="module=file,...": LocalAI modules replaced by edited copies (files inside the container), to run a
# change to LocalAI's code without rebuilding its images
for _item in filter(None, os.environ.get("HY_PATCH", "").split(",")):
    import importlib, importlib.util
    _name, _path = _item.split("=")
    _parent = importlib.import_module(_name.rpartition(".")[0])
    _spec = importlib.util.spec_from_file_location(_name, _path)
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[_name] = _mod
    _spec.loader.exec_module(_mod)
    setattr(_parent, _name.rpartition(".")[2], _mod)


def chat(pdf: Path):
    from services.file_extractor import extract_text
    return extract_text(pdf.name, pdf.read_bytes())


def rag(pdf: Path):
    from ai.vision_toc import _render_pdf_pages_to_images
    from ai.utils_HunyanOCR import ocr_with_hunyanOCR_vllm
    with tempfile.TemporaryDirectory() as t:
        pages = []
        for p in _render_pdf_pages_to_images(str(pdf), t, pdf.stem):
            CALLS.append({"page": int(p.stem.split("_")[-1])})
            pages.append(f"<!-- page_{p.stem.split('_')[-1]} -->\n" + (ocr_with_hunyanOCR_vllm(image_path=p) or ""))
        return "\n\n".join(pages)


def main(mode, out, pdfs):
    for pdf in map(Path, pdfs):
        CALLS.clear()
        d = Path(out) / mode / pdf.stem
        d.mkdir(parents=True, exist_ok=True)
        t = time.time()
        try:
            text, err = {"chat": chat, "rag": rag}[mode](pdf), None
        except Exception as e:
            text, err = "", f"{type(e).__name__}: {str(e)[:500]}"
        (d / "final.txt").write_text(text, encoding="utf-8")
        (d / "calls.json").write_text(json.dumps({"error": err, "sec": round(time.time() - t, 1), "calls": CALLS},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
        n = [c for c in CALLS if "raw" in c or "error" in c]
        print(mode, pdf.stem, "calls", len(n), "cut", sum(c.get("finish") == "length" for c in n), "err", err, flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
