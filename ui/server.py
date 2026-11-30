"""Local web UI: upload a company's Excel files, run M1-M3, see what the system understood from them,
and correct it: a correction (store.corrections) is saved for the file's content and the store is built
again at once (M2 answers come from the cache, so no LLM call).

A second screen (/pdf) reads PDF files (ingest.pdf_pages: the text layer with Camelot and pdfplumber, page
images with MinerU on this machine): the page images next to the data read from them and the points the
checks flag. An Excel file put there is read from its cells into the same blocks (ingest.excel_pages, no OCR).

A third screen (/days) is the daily research log (D1-D10, notes kept in reports/days/days.json). Under D2 and D3 it shows, one tab per tool, what off-the-shelf Excel readers wrote for each file
(bench.xlsx_tools runs them and keeps their output under out/ui/xlsx_tools/<file>/), and the D3 scoring of
openpyxl, pandas and python-calamine (bench.eval_xlsx_readers); the D2 scoring of the same readers on basic
fake workbooks, cell by cell against the answer file (bench.eval_excel_basic); nothing is run from here.

Notes on what was read are kept in git, one file per person and PDF (notes/pdf/<PDF name>/<person>.json,
the person = NOTES_AUTHOR or `git config user.name`), so each one's notes are pushed and pulled without
clashing; the screen shows everyone's, and only one's own can be changed.

One job at a time: jobs wait in a queue, and a job also waits while a CLI run (store.link or
agent.estimate_store started outside the UI) is still talking to the LLM. Standard library only.

    python -m ui.server [--port 8765] [--host 127.0.0.1]   ->  http://127.0.0.1:8765
    (--host 0.0.0.0 opens it to other machines; there is no login, so only on a network you trust)
"""

from __future__ import annotations

import base64
import datetime as dt
import getpass
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "out" / "ui" / "runs"
PDF_RUNS = ROOT / "out" / "ui" / "pdf_runs"
READERS = ROOT / "out" / "ui" / "readers"
NOTES = ROOT / "notes" / "pdf"  # notes on what a reader read: notes/pdf/<PDF name>/<person>.json, kept in git to share
PAGE = Path(__file__).with_name("index.html")
PDF_PAGE = Path(__file__).with_name("pdf.html")
XLSX_TOOLS = ROOT / "out" / "ui" / "xlsx_tools"
XLSX_EVAL = ROOT / "out" / "d3_excel_readers" / "result.json"  # bench.eval_xlsx_readers: openpyxl / pandas / calamine scored
DAYS_PAGE = Path(__file__).with_name("days.html")
D2_DOC_KS = ROOT / "out" / "d2_docling_ks" / "result.json"  # bench.eval_d2_docling_ks
XLSX_VIEW = ROOT / "out" / "d3_view"  # bench.build_d3_view: each D3 workbook's cells and what the tools drew as tables
DAYS_FILE = ROOT / "reports" / "days" / "days.json"  # the daily research log: edited on /days, kept in git
D4_VIEW = ROOT / "out" / "d4_view"  # bench.build_d4_view: each D4 workbook's formula cells, three layers side by side
D5_VIEW = ROOT / "out" / "d5_view"  # bench.build_d5_view: each dev workbook with its relationship graph
D67_VIEW = ROOT / "out" / "d67_view"  # bench.build_d67_view: D6 / D7 pages, image beside each reader's output
XLSX_D2 = ROOT / "out" / "d2_excel_readers" / "ui.json"  # bench.eval_excel_basic: every scored cell, answer next to each reader
XLSX_TOOL_FILE = re.compile(r"[a-z_]+\.(json|md|html|png)")
KIND_OF = {"json": "application/json; charset=utf-8", "md": "text/plain; charset=utf-8", "html": "text/html; charset=utf-8", "png": "image/png"}
M2_CACHE = ROOT / "out" / "store" / "llm_cache"
FIXES = ROOT / "out" / "corrections.json"
KINDS = {"route", "role", "value", "period", "relation", "point"}
EXCEL = {".xlsx", ".xlsm"}

jobs: queue.Queue[tuple[str, str]] = queue.Queue()  # (kind, run id), kind = run | translate | pdf
lock = threading.Lock()


def meta_path(rid: str) -> Path:
    return (PDF_RUNS if rid.startswith("pdf_") else RUNS) / rid / "meta.json"


def load_meta(rid: str) -> dict:
    return json.loads(meta_path(rid).read_text(encoding="utf-8"))


def save_meta(m: dict) -> None:
    with lock:
        meta_path(m["id"]).write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")


def update(rid: str, **kw) -> dict:
    m = load_meta(rid)
    m.update(kw)
    save_meta(m)
    return m


def safe_name(name: str) -> str:
    name = Path(name.replace("\\", "/")).name
    return re.sub(r'[<>:"|?*\x00-\x1f]', "_", name) or "file"


def other_llm_job() -> bool:
    """A CLI run started outside the UI that still uses the LLM."""
    r = subprocess.run(["pgrep", "-f", r"-m (store\.link|agent\.estimate_store)( |$)"], capture_output=True, text=True)
    return bool(r.stdout.strip())


def files_since(folder: Path, t: float) -> int:
    return sum(1 for f in folder.glob("**/*") if f.is_file() and f.stat().st_mtime >= t) if folder.exists() else 0


def run_step(rid: str, stage: str, cmd: list[str], cache: Path) -> bool:
    while other_llm_job():
        update(rid, stage=f"chờ job khác dùng LLM xong ({stage})")
        time.sleep(5)
    t = time.time()
    update(rid, stage=stage, stage_started=t)
    log = RUNS / rid / "log.txt"
    with log.open("a", encoding="utf-8") as fh:
        fh.write(f"\n$ {' '.join(cmd[1:])}\n")
        fh.flush()
        p = subprocess.Popen(cmd, cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
        while p.poll() is None:
            update(rid, calls=files_since(cache, t))
            time.sleep(3)
    update(rid, calls=files_since(cache, t))
    return p.returncode == 0


def translate_step(rid: str) -> None:
    while other_llm_job():
        time.sleep(5)
    update(rid, translate="running")
    with (RUNS / rid / "log.txt").open("a", encoding="utf-8") as fh:
        p = subprocess.run([sys.executable, "-m", "ui.translate", str(RUNS / rid)], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
    update(rid, translate="done" if p.returncode == 0 else "error")


def work() -> None:
    while True:
        kind, rid = jobs.get()
        if kind == "translate":
            translate_step(rid)
            continue
        if kind == "pdf":
            pdf_step(rid)
            continue
        m = update(rid, status="running", started=time.time())
        run = RUNS / rid
        py = sys.executable
        ok = run_step(rid, "M1–M3: đọc Excel, phân loại khối, gắn quy tắc", link_cmd(m), M2_CACHE)
        if ok:
            shutil.copy(ROOT / "out" / "store" / f"{rid}.m3.json", run / "store.m3.json")
        update(rid, status="done" if ok else "error", stage="", finished=time.time())
        if ok:
            translate_step(rid)


def pdf_step(rid: str) -> None:
    m = update(rid, status="running", stage="", started=time.time())
    run = PDF_RUNS / rid
    with (run / "log.txt").open("a", encoding="utf-8") as fh:
        # an Excel file is read from its cells into the same page blocks (ingest.excel_pages), without OCR
        reader = "ingest.excel_pages" if Path(m["file"]).suffix.lower() in EXCEL else "ingest.pdf_pages"
        p = subprocess.run([sys.executable, "-m", reader, str(run / "input" / m["file"]), "--out", str(run)],
                           cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT)
    res = run / "result.json"
    ok = p.returncode == 0 and res.exists() and json.loads(res.read_text(encoding="utf-8")).get("status") == "done"
    update(rid, status="done" if ok else "error", finished=time.time())


def new_pdf_runs(body: dict) -> list[dict]:
    """One run per PDF uploaded."""
    files = [f for f in body.get("files", []) if Path(f["name"]).suffix.lower() in {".pdf"} | EXCEL]
    if not files:
        raise ValueError("Cần ít nhất 1 file PDF hoặc Excel")
    out = []
    for f in files:
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        rid, n = f"pdf_{stamp}", 1
        while (PDF_RUNS / rid).exists():
            n += 1
            rid = f"pdf_{stamp}_{n}"
        (PDF_RUNS / rid / "input").mkdir(parents=True)
        name = safe_name(f["name"])
        (PDF_RUNS / rid / "input" / name).write_bytes(base64.b64decode(f["data"]))
        m = {"id": rid, "file": name, "created": time.time(), "status": "queued", "stage": ""}
        save_meta(m)
        jobs.put(("pdf", rid))
        out.append(m)
    return out


def pdf_summary(rid: str) -> dict | None:
    f = PDF_RUNS / rid / "result.json"
    if not f.exists():
        return None
    r = json.loads(f.read_text(encoding="utf-8"))
    if r.get("status") != "done":
        return {"error": r.get("error")}
    if r.get("format") != "page_blocks":  # an older result (quotes, or fields and tables: --recheck turns those into blocks)
        return {"pages": r.get("pages"), "old": True, "flagged": r.get("flagged")}
    chosen = [pg["runs"][pg["chosen"]]["data"] or {} for pg in r["page_reads"]]
    return {"pages": r["pages"], "blocks": sum(len(d.get("blocks") or []) for d in chosen),
            "tables": sum(1 for d in chosen for b in d.get("blocks") or [] if b.get("rows")), "flagged": r["flagged"],
            "checks": sum(len(pg["checks"]) + len(pg["diffs"]) for pg in r["page_reads"])}


def pdf_runs() -> list[dict]:
    out = []
    for p in PDF_RUNS.glob("*/meta.json"):
        m = json.loads(p.read_text(encoding="utf-8"))
        m["summary"] = pdf_summary(m["id"]) if m["status"] in ("done", "error") else None
        out.append(m)
    waiting = sorted((m for m in out if m["status"] == "queued"), key=lambda m: m["created"])
    for i, m in enumerate(waiting):
        m["queue_pos"] = i + 1
    return sorted(out, key=lambda m: -m["created"])


def _me() -> str:
    """Whose notes this server writes: NOTES_AUTHOR, else the git user name of this machine, else the login."""
    name = os.environ.get("NOTES_AUTHOR") or subprocess.run(["git", "config", "user.name"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return name or getpass.getuser()


ME = _me()
_slug = lambda name: re.sub(r"[^\w.-]+", "_", name).strip("_") or "user"


def notes_of(file: str) -> list[dict]:
    """Everyone's notes on a file (one json per person, so pulls do not clash), each with its author and
    whether it is this server's own."""
    out = []
    for f in sorted((NOTES / safe_name(file)).glob("*.json")):
        for n in json.loads(f.read_text(encoding="utf-8")):
            n.setdefault("author", f.stem)
            out.append({**n, "mine": f.stem == _slug(ME)})
    return out


def note(file: str, body: dict) -> list[dict]:
    """Add, change (same id) or delete one of this person's notes on a file; everyone's notes come back.
    Another person's note cannot be changed here."""
    f = NOTES / safe_name(file) / f"{_slug(ME)}.json"
    ns, n = (json.loads(f.read_text(encoding="utf-8")) if f.exists() else []), body.get("note") or {}
    if body.get("action") == "delete":
        if not any(x["id"] == n.get("id") for x in ns):
            raise ValueError("Chỉ xoá được ghi chú của chính mình")
        ns = [x for x in ns if x["id"] != n.get("id")]
    elif body.get("action") == "set":
        if not n.get("key"):
            raise ValueError("Ghi chú thiếu vị trí")
        keep = {k: str(n.get(k) or "")[:2000] for k in ("key", "where", "value", "kind", "quote", "text", "right")}
        old = next((x for x in ns if x["id"] == n.get("id")), None)
        if n.get("id") and not old:
            raise ValueError("Chỉ sửa được ghi chú của chính mình")
        if old:
            old.update(keep, changed=time.time())
        else:
            ns.append({"id": f"{_slug(ME)}-{int(time.time() * 1000)}", "author": ME, **keep, "created": time.time()})
    else:
        raise ValueError("action phải là set hoặc delete")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(ns, ensure_ascii=False, indent=1), encoding="utf-8")
    return notes_of(file)


def link_cmd(m: dict) -> list[str]:
    return [sys.executable, "-m", "store.link", "--as-of", m["as_of"], "--name", m["id"], "--corrections", str(FIXES),
            *[str(RUNS / m["id"] / "input" / f) for f in m["files"]]]


def fixes_of(store: dict | None) -> list[dict]:
    """The corrections that touch this run's files."""
    if not store or not FIXES.exists():
        return []
    md5s = {d["md5"] for d in store["data"].values()}
    touch = lambda it: it.get("file") in md5s or any(x.get("file") in md5s for x in (it.get("a") or {}, it.get("b") or {})) \
        or bool(set(it.get("files", [])) & md5s)
    return [it for it in json.loads(FIXES.read_text(encoding="utf-8")) if touch(it)]


def fix(rid: str, body: dict) -> dict:
    """Adds a correction (or removes one: {"undo": id}) and builds this run's store again."""
    m = load_meta(rid)
    with lock:
        items = json.loads(FIXES.read_text(encoding="utf-8")) if FIXES.exists() else []
        if body.get("undo"):
            items = [it for it in items if it.get("id") != body["undo"]]
        else:
            it = body["item"]
            if it.get("kind") not in KINDS:
                raise ValueError(f"unknown correction {it.get('kind')!r}")
            same = lambda x: {k: v for k, v in x.items() if k not in ("value", "valid_from", "valid_to", "id", "at")}
            items = [x for x in items if same(x) != same(it)]  # a new answer to the same question replaces the old one
            items.append({**it, "id": f"{time.time():.6f}", "at": dt.datetime.now().isoformat(timespec="seconds")})
        FIXES.parent.mkdir(parents=True, exist_ok=True)
        FIXES.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    p = subprocess.run(link_cmd(m), cwd=ROOT, capture_output=True, text=True, timeout=900)
    if p.returncode != 0:
        raise RuntimeError(p.stderr[-2000:])
    shutil.copy(ROOT / "out" / "store" / f"{rid}.m3.json", RUNS / rid / "store.m3.json")
    return {"ok": True}


def new_run(body: dict) -> dict:
    files = [f for f in body.get("files", []) if Path(f["name"]).suffix.lower() in EXCEL]
    if not files:
        raise ValueError("Cần ít nhất 1 file Excel (.xlsx)")
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    rid, n = f"ui_{stamp}", 1
    while (RUNS / rid).exists():  # two uploads in the same second
        n += 1
        rid = f"ui_{stamp}_{n}"
    inp = RUNS / rid / "input"
    inp.mkdir(parents=True)
    names = []
    for f in files:
        n = safe_name(f["name"])
        (inp / n).write_bytes(base64.b64decode(f["data"]))
        names.append(n)
    as_of = (body.get("as_of") or "").strip() or dt.date.today().isoformat()
    m = {"id": rid, "label": (body.get("label") or "").strip() or names[0], "created": time.time(),
         "as_of": as_of, "files": names, "status": "queued", "stage": "", "calls": 0}
    save_meta(m)
    jobs.put(("run", rid))
    return m


def summary(rid: str) -> dict | None:
    """What the list shows: tables and rules found, and the points to check (flags shown as `check`, one
    per group, the same list as the page's checklist)."""
    f = RUNS / rid / "store.m3.json"
    if not f.exists():
        return None
    st = json.loads(f.read_text(encoding="utf-8"))
    sheets = [sh for d in st["data"].values() for sh in d["sheets"]]
    return {"files": len(st["files"]), "tables": sum(len(sh["blocks"]) for sh in sheets), "rules": len(st["rules"]),
            "checks": len({f.get("group", id(f)) for f in st["flags"] + [f for d in st["data"].values() for f in d["flags"]]
                           if f.get("show", "check" if f["level"] != "info" else "none") == "check"})}


def runs() -> list[dict]:
    out = []
    for p in RUNS.glob("*/meta.json"):
        m = json.loads(p.read_text(encoding="utf-8"))
        m["queue_pos"] = None
        m["summary"] = summary(m["id"]) if m["status"] == "done" else None
        out.append(m)
    waiting = sorted((m for m in out if m["status"] == "queued"), key=lambda m: m["created"])
    for i, m in enumerate(waiting):
        m["queue_pos"] = i + 1
    return sorted(out, key=lambda m: -m["created"])


def xlsx_tool_files() -> list[dict]:
    """One entry per file bench.xlsx_tools has run on: its meta.json (tools, versions, counts, errors)."""
    out = []
    for p in sorted(XLSX_TOOLS.glob("*/meta.json")):
        m = json.loads(p.read_text(encoding="utf-8"))
        m["stem"] = p.parent.name
        out.append(m)
    return out


class Handler(BaseHTTPRequestHandler):
    def send(self, code: int, body: bytes, kind: str, sandbox: bool = False) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        if sandbox:  # a tool's own HTML: shown in a frame, never allowed to run scripts
            self.send_header("Content-Security-Policy", "sandbox")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj, code: int = 200) -> None:
        self.send(code, json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = self.path.split("?")[0]
        if path == "/":
            return self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/pdf":
            return self.send(200, PDF_PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/d2-docling-ks" and D2_DOC_KS.exists():
            return self.send(200, D2_DOC_KS.read_bytes(), "application/json; charset=utf-8")
        if path == "/api/xlsx-view":
            return self.json([p.stem for p in sorted(XLSX_VIEW.glob("*.json"))])
        m = re.fullmatch(r"/api/xlsx-view/([^/]+)", path)
        if m and (XLSX_VIEW / (urllib.parse.unquote(m[1]) + ".json")).parent == XLSX_VIEW and (XLSX_VIEW / (urllib.parse.unquote(m[1]) + ".json")).exists():
            return self.send(200, (XLSX_VIEW / (urllib.parse.unquote(m[1]) + ".json")).read_bytes(), "application/json; charset=utf-8")
        if path == "/api/d4-view" and (D4_VIEW / "summary.json").exists():
            return self.send(200, (D4_VIEW / "summary.json").read_bytes(), "application/json; charset=utf-8")
        m = re.fullmatch(r"/api/d4-view/([^/]+)", path)
        if m and (D4_VIEW / (urllib.parse.unquote(m[1]) + ".json")).parent == D4_VIEW and (D4_VIEW / (urllib.parse.unquote(m[1]) + ".json")).exists():
            return self.send(200, (D4_VIEW / (urllib.parse.unquote(m[1]) + ".json")).read_bytes(), "application/json; charset=utf-8")
        if path == "/api/d5-view" and (D5_VIEW / "summary.json").exists():
            return self.send(200, (D5_VIEW / "summary.json").read_bytes(), "application/json; charset=utf-8")
        m = re.fullmatch(r"/api/d5-view/([^/]+)", path)
        if m and (D5_VIEW / (urllib.parse.unquote(m[1]) + ".json")).parent == D5_VIEW and (D5_VIEW / (urllib.parse.unquote(m[1]) + ".json")).exists():
            return self.send(200, (D5_VIEW / (urllib.parse.unquote(m[1]) + ".json")).read_bytes(), "application/json; charset=utf-8")
        m = re.fullmatch(r"/api/d67/(d6|d7)/(.+)", path)
        if m:
            f = (D67_VIEW / m[1] / urllib.parse.unquote(m[2])).resolve()
            if f.is_relative_to(D67_VIEW.resolve() / m[1]) and f.is_file() and f.suffix in (".json", ".png"):
                return self.send(200, f.read_bytes(), "image/png" if f.suffix == ".png" else "application/json; charset=utf-8")
        if path == "/days":
            return self.send(200, DAYS_PAGE.read_bytes(), "text/html; charset=utf-8")
        if path == "/api/days":
            return self.send(200, DAYS_FILE.read_bytes() if DAYS_FILE.exists() else b'{"days": []}', "application/json; charset=utf-8")
        if path == "/api/xlsx-tools":
            return self.json(xlsx_tool_files())
        if path == "/api/xlsx-tools-eval":
            if XLSX_EVAL.exists():
                return self.send(200, XLSX_EVAL.read_bytes(), "application/json; charset=utf-8")
            return self.send(404, b"run bench.eval_xlsx_readers first", "text/plain")
        if path == "/api/xlsx-tools-d2":
            if XLSX_D2.exists():
                return self.send(200, XLSX_D2.read_bytes(), "application/json; charset=utf-8")
            return self.send(404, b"run bench.eval_excel_basic first", "text/plain")
        m = re.fullmatch(r"/api/xlsx-tools/([^/]+)/([^/]+)", path)
        if m:
            stem, name = urllib.parse.unquote(m[1]), m[2]
            f = XLSX_TOOLS / stem / name
            if XLSX_TOOL_FILE.fullmatch(name) and f.parent.parent == XLSX_TOOLS and f.exists():
                ext = name.rsplit(".", 1)[1]
                return self.send(200, f.read_bytes(), KIND_OF[ext], sandbox=ext == "html")
        if path == "/api/pdf/runs":
            return self.json(pdf_runs())
        m = re.fullmatch(r"/api/pdf/runs/(pdf_[\w-]+)/p(\d+)\.png", path)
        if m and (PDF_RUNS / m[1] / "pages" / f"p{m[2]}.png").exists():
            return self.send(200, (PDF_RUNS / m[1] / "pages" / f"p{m[2]}.png").read_bytes(), "image/png")
        m = re.fullmatch(r"/api/pdf/runs/(pdf_[\w-]+)", path)
        if m and meta_path(m[1]).exists():
            run = PDF_RUNS / m[1]
            read = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
            meta = load_meta(m[1])  # what the other readers tried on this file (bench.collect_readers), if gathered
            return self.json({"meta": meta, "result": read(run / "result.json"), "progress": read(run / "progress.json"),
                              "readers": read(READERS / f"{meta['file']}.json"), "notes": notes_of(meta["file"])})
        if path == "/api/runs":
            return self.json(runs())
        m = re.fullmatch(r"/api/runs/([\w-]+)", path)
        if m and meta_path(m[1]).exists():
            rid = m[1]
            run, meta = RUNS / rid, load_meta(rid)
            read = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
            log = run / "log.txt"
            store = read(run / "store.m3.json")
            return self.json({"meta": meta, "store": store, "fixes": fixes_of(store), "translation": read(run / "translation.json") or {},
                              "log": log.read_text(encoding="utf-8")[-20000:] if log.exists() else ""})
        self.send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        if self.path == "/api/days":
            try:
                body = json.loads(self.rfile.read(min(int(self.headers["Content-Length"]), 2_000_000)))
                if not isinstance(body, dict) or not isinstance(body.get("days"), list):
                    raise ValueError("expected {days: [...]}")
                tmp = DAYS_FILE.with_suffix(".tmp")
                tmp.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
                tmp.replace(DAYS_FILE)
                return self.json({"saved": True})
            except Exception as e:
                return self.json({"error": str(e)}, 400)
        m = re.fullmatch(r"/api/runs/([\w-]+)/translate", self.path)
        if m and meta_path(m[1]).exists():
            if load_meta(m[1]).get("translate") not in ("queued", "running"):
                update(m[1], translate="queued")
                jobs.put(("translate", m[1]))
            return self.json(load_meta(m[1]))
        m = re.fullmatch(r"/api/runs/([\w-]+)/fix", self.path)
        if m and meta_path(m[1]).exists():
            try:
                return self.json(fix(m[1], json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            except Exception as e:
                return self.json({"error": str(e)}, 400)
        m = re.fullmatch(r"/api/pdf/notes/(.+)", self.path)
        if m:
            try:
                return self.json(note(urllib.parse.unquote(m[1]), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            except Exception as e:
                return self.json({"error": str(e)}, 400)
        if self.path == "/api/pdf/runs":
            try:
                return self.json(new_pdf_runs(json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
            except Exception as e:
                return self.json({"error": str(e)}, 400)
        if self.path != "/api/runs":
            return self.send(404, b"not found", "text/plain")
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.json(new_run(body))
        except Exception as e:
            self.json({"error": str(e)}, 400)

    def log_message(self, *args) -> None:
        pass


def main(args: list[str]) -> None:
    port = int(args[args.index("--port") + 1]) if "--port" in args else 8765
    host = args[args.index("--host") + 1] if "--host" in args else "127.0.0.1"
    RUNS.mkdir(parents=True, exist_ok=True)
    PDF_RUNS.mkdir(parents=True, exist_ok=True)
    for m in runs():  # a job cut off by a restart goes back in the queue
        if m["status"] in ("queued", "running"):
            update(m["id"], status="queued", stage="")
    for m in sorted(runs(), key=lambda m: m["created"]):
        if m["status"] == "queued":
            jobs.put(("run", m["id"]))
        if m.get("translate") in ("queued", "running"):
            jobs.put(("translate", m["id"]))
    for m in sorted(pdf_runs(), key=lambda m: m["created"]):  # PDF jobs cut off by a restart
        if m["status"] in ("queued", "running"):
            update(m["id"], status="queued", stage="")
            jobs.put(("pdf", m["id"]))
    threading.Thread(target=work, daemon=True).start()
    print(f"http://{host}:{port}  (ghi chú đứng tên: {ME})")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    main(sys.argv[1:])
