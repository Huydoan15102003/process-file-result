"""Run LocalAI's own input code on data/input_ladder and save what comes out (no scoring here).

Runs inside the harness container (see reports/localai_input_limits.md for the docker command):
LocalAI mounted read-only at /localai, the test set at /ladder, output at /out, HunyuanOCR served
by vLLM with LocalAI's settings. Nothing is written to LocalAI's DB or Milvus.

Steps per file (each one isolated: an error is recorded, the run goes on):
  validate  dispatcher/helper/file_validate.file_check_content_type_and_page_length (5 MB, 50 pages)
  upload    embedding/ai/parsers.Reader.read_file → page images → utils_HunyanOCR.ocr_with_hunyanOCR_vllm
  chat      chat/services/file_extractor.extract_text (chat attachments)
  similar   embedding/main.py extract_text + overall_score on chosen pairs (/check-files)
"""

from __future__ import annotations

import ast
import asyncio
import json
import mimetypes
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

DATA, OUT, LAI = Path("/ladder"), Path("/out"), Path("/localai")  # not /data: LocalAI makes /data/documents on import
mimetypes.add_type("text/markdown", ".md")
# What a browser sends for Office files (the slim image's mimetypes table lacks them).
for ext, t in ((".docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
               (".pptx", "application/vnd.openxmlformats-officedocument.presentationml.presentation"),
               (".xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")):
    mimetypes.add_type(t, ext)
PAIRS = [("r5_01_fax_order_original.pdf", "r5_02_leave_form_scan.pdf"),
         ("r3_02_price_list_v3.1.xlsx", "r3_01_price_list_v3.2.xlsx"),
         ("r4_02_quote_borderless.pdf", "r5_03_quote_scan.pdf"),
         ("r2_01_request_utf8.txt", "r2_02_request_cp932.txt")]


def _module(path: Path, names: list[str], extra: dict) -> dict:
    """Load only the named top-level functions of a LocalAI file (its imports pull in the whole service)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    keep = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom)) or
            (isinstance(n, ast.FunctionDef) and n.name in names)]
    ns = dict(extra)
    for node in keep:
        try:
            exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), "exec"), ns)
        except Exception:
            pass  # an import the chosen functions do not need
    return ns


def validate(files: list[Path]) -> dict:
    sys.path.insert(0, str(LAI / "dispatcher"))
    sys.path.insert(0, str(LAI))
    from helper.file_validate import file_check_content_type_and_page_length
    out = {}
    for f in files:
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        tmp = Path(tempfile.mkdtemp())
        try:
            fail = asyncio.run(file_check_content_type_and_page_length(ctype, f.read_bytes(), f.name, 5, 50, str(tmp)))
            out[f.name] = {"content_type": ctype, "accepted": fail is None,
                           "reason": None if fail is None else str(getattr(fail, "message", fail))}
        except Exception as e:
            out[f.name] = {"content_type": ctype, "accepted": False, "reason": f"crash: {e!r}"}
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def upload(files: list[Path]) -> dict:
    sys.path.insert(0, str(LAI / "embedding"))
    sys.path.insert(0, str(LAI / "embedding" / "ai"))
    from parsers import Reader
    from utils_HunyanOCR import ocr_with_hunyanOCR_vllm
    out, reader = {}, Reader()
    (OUT / "upload").mkdir(parents=True, exist_ok=True)
    for f in files:
        t0, rec = time.time(), {}
        work = Path(tempfile.mkdtemp())
        try:
            pages = reader.read_file(shutil.copy2(f, work / f.name), str(work / "pages"))
            texts = []
            for i, p in enumerate(pages, 1):
                texts.append(f"<!-- page_{i} -->\n" + (ocr_with_hunyanOCR_vllm(str(p)) or ""))
            (OUT / "upload" / f"{f.name}.md").write_text("\n\n".join(texts), encoding="utf-8")
            rec = {"pages": len(pages), "chars": sum(len(t) for t in texts)}
        except Exception as e:
            rec = {"error": repr(e), "trace": traceback.format_exc(limit=3)}
        rec["seconds"] = round(time.time() - t0, 1)
        out[f.name] = rec
        print("upload", f.name, rec.get("pages"), rec.get("error", ""), rec["seconds"], flush=True)
        shutil.rmtree(work, ignore_errors=True)
    return out


def chat(files: list[Path]) -> dict:
    sys.path.insert(0, str(LAI / "chat"))
    from services.file_extractor import SUPPORTED_EXTENSIONS, extract_text
    out = {}
    (OUT / "chat").mkdir(parents=True, exist_ok=True)
    for f in files:
        if f.suffix.lower() not in SUPPORTED_EXTENSIONS:
            out[f.name] = {"error": "not a supported attachment type"}
            continue
        t0 = time.time()
        try:
            text = extract_text(f.name, f.read_bytes())
            (OUT / "chat" / f"{f.name}.md").write_text(text, encoding="utf-8")
            rec = {"chars": len(text)}
        except Exception as e:
            rec = {"error": repr(e), "trace": traceback.format_exc(limit=3)}
        rec["seconds"] = round(time.time() - t0, 1)
        out[f.name] = rec
        print("chat", f.name, rec.get("error", ""), rec["seconds"], flush=True)
    return out


def similar() -> dict:
    ns = _module(LAI / "embedding" / "main.py",
                 ["extract_text", "normalize", "cosine_score", "levenshtein_score", "overall_score", "compare_documents"], {"logger": __import__("logging").getLogger("similar")})
    out = {}
    for a, b in PAIRS:
        try:
            ta, tb = ns["extract_text"](str(DATA / a)), ns["extract_text"](str(DATA / b))
            out[f"{a} ~ {b}"] = {"chars": [len(ta or ""), len(tb or "")], "result": ns["compare_documents"](str(DATA / a), str(DATA / b))}
        except Exception as e:
            out[f"{a} ~ {b}"] = {"error": repr(e)}
    return out


def main(steps: list[str]) -> None:
    files = sorted(p for p in DATA.iterdir() if p.is_file() and p.name[:2] in ("r1", "r2", "r3", "r4", "r5", "r6", "r7"))
    OUT.mkdir(parents=True, exist_ok=True)
    result_path = OUT / "probe.json"
    result = json.loads(result_path.read_text()) if result_path.exists() else {}
    for step in steps:
        result[step] = {"validate": lambda: validate(files), "upload": lambda: upload(files),
                        "chat": lambda: chat(files), "similar": similar}[step]()
        result_path.write_text(json.dumps(result, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:] or ["validate", "similar", "chat", "upload"])
