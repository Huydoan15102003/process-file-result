"""D3: how well off-the-shelf Excel tools recover text, objects, merged ranges and separate tables on complex workbooks.

Criteria were written first: reports/d3_complex_rubric.md. Run:
    .venv/bin/python -m bench.eval_d3_complex            (tools of bench.xlsx_tools must have run on the 13 files)
Writes out/d3_complex/result.json. Third-party packages live in out/xlsx_tools_pkgs/<name> and are loaded per tool.
"""
from __future__ import annotations

import json
import re
import statistics
import subprocess
import sys
import tempfile
import time
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "excel_fake" / "d3_complex"
UI = ROOT / "out" / "ui" / "xlsx_tools"
PKGS = ROOT / "out" / "xlsx_tools_pkgs"
OUT = ROOT / "out" / "d3_complex"
sys.path.append(str(PKGS / "calamine"))

import openpyxl  # noqa: E402
from python_calamine import CalamineWorkbook  # noqa: E402

TOOLS = ["openpyxl", "python-calamine", "calamine + openpyxl", "ExStruct", "docling", "unstructured", "markitdown",
         "xldown", "excel2md", "ks-xlsx-parser", "gridgulp"]
THRESHOLD = 0.9  # share of a table's record values that must be in one unit (rubric, set before the run)


def norm(s) -> str:
    s = unicodedata.normalize("NFKC", str(s))
    return re.sub(r"\s+", "", s).replace(",", "")


def scope() -> list[Path]:
    out = []
    for js in sorted(DATA.glob("*.json")):
        if js.name == "index.json":
            continue
        d = json.loads(js.read_text(encoding="utf-8"))
        x = js.with_suffix(".xlsx")
        if x.exists() and "D3" in (d.get("plan_days") or []):
            out.append(x)
    return out


# ---- the answer ------------------------------------------------------------------------------------------------------

def addr_rc(a: str) -> tuple[int, int]:
    m = re.fullmatch(r"([A-Z]+)(\d+)", a)
    n = 0
    for ch in m[1]:
        n = n * 26 + ord(ch) - 64
    return int(m[2]), n


def in_range(a: str, rng: str) -> bool:
    r, c = addr_rc(a)
    p = rng.split(":")
    r1, c1 = addr_rc(p[0]); r2, c2 = addr_rc(p[-1])
    return r1 <= r <= r2 and c1 <= c <= c2


def strings_under(o, keys=("text",)):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in keys and isinstance(v, str):
                yield v
            else:
                yield from strings_under(v, keys)
    elif isinstance(o, list):
        for v in o:
            yield from strings_under(v, keys)


def elements(ans: dict) -> list[tuple[str, str, list[str]]]:
    """(kind, sheet, [display, value]) for every element that has text; found if either is in the output. Images are
    left out (their text needs OCR). Shape / comment text that also sits in a cell is left out: a reader that only reads
    cells would "find" it."""
    out = []
    for s in ans["sheets"]:
        for c in s["cells"]:
            ts = [str(t) for t in (c.get("display"), c.get("value")) if t not in (None, "")]
            if not ts:
                continue
            kind = "merged" if any(in_range(c["addr"], m) for m in s["merged"]) else "cell"
            out.append((kind, s["name"], ts))
        for sh in s["shapes"] + s["textboxes"]:
            if sh.get("text"):
                out.append(("shape", s["name"], [sh["text"]]))
        for cm in s["comments"] + s["threaded_comments"]:
            for t in strings_under(cm, ("text", "comment", "content")):
                if t.strip() and not t.startswith("[Threaded comment]"):
                    out.append(("comment", s["name"], [t]))
    cell_text = {norm(t) for k, _, ts in out if k in ("cell", "merged") for t in ts}
    return [e for e in out if e[0] in ("cell", "merged") or not any(norm(t) in cell_text for t in e[2])]


# ---- table units ----------------------------------------------------------------------------------------------------

class Tables(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth = 0; self.cur = []; self.out = []
    def handle_starttag(self, tag, a):
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.cur = []
    def handle_endtag(self, tag):
        if tag == "table":
            if self.depth == 1:
                self.out.append(norm("".join(self.cur)))
            self.depth = max(0, self.depth - 1)
    def handle_data(self, d):
        if self.depth:
            self.cur.append(d)


def html_tables(text: str) -> list[str]:
    p = Tables(); p.feed(text); return p.out


def md_blocks(text: str, fenced=False) -> list[str]:
    blocks, cur = [], []
    for line in text.split("\n"):
        if line.lstrip().startswith("|"):
            cur.append(line)
        else:
            if cur:
                blocks.append(norm("".join(cur)))
            cur = []
    if cur:
        blocks.append(norm("".join(cur)))
    if fenced:
        blocks += [norm(m) for m in re.findall(r"```.*?\n(.*?)```", text, flags=re.S)]
    return blocks


def sheet_texts_calamine(path: Path) -> dict[str, str]:
    wb = CalamineWorkbook.from_path(str(path))
    return {n: "".join(str(v) for row in wb.get_sheet_by_name(n).to_python(skip_empty_area=False) for v in row if v not in (None, ""))
            for n in wb.sheet_names}


def run_child(pkg: str, code: str, *args) -> str:
    code = f"import sys; sys.path.insert(0, {str(PKGS / pkg)!r})\n" + code  # -I ignores PYTHONPATH, so the path is set here
    r = subprocess.run([sys.executable, "-I", "-c", code, *args], capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise RuntimeError(r.stderr.strip().splitlines()[-1][:200] if r.stderr.strip() else "exit %d" % r.returncode)
    return r.stdout


XLDOWN = """
import sys, json, tempfile, pathlib
from xldown import excel_to_markdown
d = tempfile.mkdtemp(); excel_to_markdown(sys.argv[1], d)
print(pathlib.Path(d, 'output.md').read_text(encoding='utf-8'))
"""
EXCEL2MD = """
import sys, shutil, tempfile, pathlib, excel2md
d = pathlib.Path(tempfile.mkdtemp()); src = d / 'in.xlsx'; shutil.copy(sys.argv[1], src)
r = excel2md.convert_to_markdown(str(src), str(d / 'out.md')); print(r['markdown'] if isinstance(r, dict) else r)
"""
KS = """
import sys, json, ks_xlsx_parser as k
r = k.parse_workbook(path=sys.argv[1])
print(json.dumps([{'sheet': c.sheet_name, 'range': c.cell_range and f'{c.top_left_cell}:{c.bottom_right_cell}', 'type': str(c.block_type), 'text': c.render_text} for c in r.chunks], ensure_ascii=False))
"""
GRIDGULP = """
import sys, asyncio, json, logging
logging.disable(logging.CRITICAL)
from gridgulp import GridGulp
async def main():
    r = await GridGulp().detect_tables(sys.argv[1])
    print(json.dumps([{'sheet': s.name, 'ranges': [t.range.excel_range for t in s.tables]} for s in r.sheets]))
asyncio.run(main())
"""


def cells_in(path: Path, sheet: str, rng: str) -> str:
    ws = openpyxl.load_workbook(path, data_only=True)[sheet]
    return norm("".join(str(c.value) for row in ws[rng] for c in row if c.value not in (None, "")))


def adapt(tool: str, path: Path) -> dict:
    """-> {text, units (normalised strings), whole_sheet (bool: no table concept), merged (int|None), seconds}"""
    stem = path.stem
    t0 = time.perf_counter()
    if tool in ("openpyxl", "python-calamine", "calamine + openpyxl"):
        wb = openpyxl.load_workbook(path, data_only=True)
        merged = sum(len(ws.merged_cells.ranges) for ws in wb.worksheets)
        if tool == "openpyxl":
            sheets = {ws.title: "".join(str(c.value) for row in ws.iter_rows() for c in row if c.value not in (None, "")) for ws in wb.worksheets}
        else:
            sheets = sheet_texts_calamine(path)
        if tool != "python-calamine":  # openpyxl reads cell comments through its API; calamine has none
            wbc = openpyxl.load_workbook(path)
            sheets["__comments__"] = "".join(c.comment.text for ws in wbc.worksheets for row in ws.iter_rows() for c in row if c.comment)
        return {"text": "".join(sheets.values()), "units": [norm(v) for k, v in sheets.items() if k != "__comments__"], "whole": True,
                "merged": merged if tool != "python-calamine" else sum(len(CalamineWorkbook.from_path(str(path)).get_sheet_by_name(n).merged_cell_ranges or []) for n in CalamineWorkbook.from_path(str(path)).sheet_names),
                "seconds": time.perf_counter() - t0}
    if tool == "ExStruct":
        j = json.loads((UI / stem / "exstruct_lo.json").read_text(encoding="utf-8"))
        jl = json.loads((UI / stem / "exstruct_light.json").read_text(encoding="utf-8"))  # light mode also lists shapes
        sheets = j["sheets"] if isinstance(j["sheets"], list) else [dict(v, name=k) for k, v in j["sheets"].items()]
        shapes_api = norm("".join(strings_under(j, ("text",))) + "".join(strings_under(jl, ("text",))))
        text = "".join(strings_under(j, ("text",))) + "".join(strings_under(jl, ("text",))) + "".join(
            str(v) for s in sheets for r in s.get("rows", []) for v in r["c"].values())
        units = []
        for s in sheets:
            for rng in s.get("table_candidates", []):
                try:
                    units.append(cells_in(path, s.get("name") or s.get("sheet_name"), rng))
                except Exception:
                    pass
        merged = sum(len(s.get("merged_ranges", [])) for s in sheets)
        return {"text": text, "units": units, "whole": False, "merged": merged, "shapes_api": shapes_api,
                "seconds": json.loads((UI / stem / "meta.json").read_text())["tools"]["exstruct_lo"]["seconds"]}
    if tool == "docling":
        h = (UI / stem / "docling.html").read_text(encoding="utf-8")
        return {"text": h, "units": html_tables(h), "whole": False, "merged": None,
                "seconds": json.loads((UI / stem / "meta.json").read_text())["tools"]["docling"]["seconds"]}
    if tool == "unstructured":
        els = json.loads((UI / stem / "unstructured.json").read_text(encoding="utf-8"))
        units = [norm(e["text"]) for e in els if e["type"] == "Table"]
        return {"text": "".join(e["text"] for e in els), "units": units, "whole": False, "merged": None,
                "seconds": json.loads((UI / stem / "meta.json").read_text())["tools"]["unstructured"]["seconds"]}
    if tool == "markitdown":
        m = (UI / stem / "markitdown.md").read_text(encoding="utf-8")
        return {"text": m, "units": md_blocks(m), "whole": False, "merged": None,
                "seconds": json.loads((UI / stem / "meta.json").read_text())["tools"]["markitdown"]["seconds"]}
    if tool == "xldown":
        m = run_child("xldown", XLDOWN, str(path))
        parts = re.split(r"\n(?=## Table \d+)", m)
        return {"text": m, "units": [norm(p) for p in parts[1:]], "whole": False, "merged": None, "seconds": time.perf_counter() - t0}
    if tool == "excel2md":
        m = run_child("excel2md", EXCEL2MD, str(path))
        return {"text": m, "units": md_blocks(m, fenced=True), "whole": False, "merged": None, "seconds": time.perf_counter() - t0}
    if tool == "ks-xlsx-parser":
        ch = json.loads(run_child("ks_xlsx_parser", KS, str(path)))
        return {"text": "".join(c["text"] for c in ch), "units": [norm(c["text"]) for c in ch], "whole": False, "merged": None,
                "seconds": time.perf_counter() - t0, "chunks": [(c["sheet"], c["type"]) for c in ch]}
    if tool == "gridgulp":
        g = json.loads(run_child("gridgulp", GRIDGULP, str(path)))
        units = [cells_in(path, s["sheet"], r) for s in g for r in s["ranges"]]
        return {"text": "", "units": units, "whole": False, "merged": None, "seconds": time.perf_counter() - t0, "no_text": True}
    raise ValueError(tool)


# ---- scoring --------------------------------------------------------------------------------------------------------

def value_strings(rec: dict) -> list[str]:
    return [norm(v) for k, v in rec.items() if k != "rows" and v not in (None, "")]


def score_tables(ans: dict, units: list[str]) -> dict:
    found = clean = 0
    detail = []
    for t in ans["tables"]:
        names = [norm(c) for c in t["columns"] if c]
        vals = [v for rec in t.get("records", []) for v in value_strings(rec)]
        others = [norm(c) for o in ans["tables"] if o is not t and o["sheet"] == t["sheet"] for c in o["columns"] if c and norm(c) not in names]
        best = None
        for u in units:
            if all(n in u for n in names) and (not vals or sum(v in u for v in vals) / len(vals) >= THRESHOLD):
                pure = not any(o in u for o in others)
                if best is None or pure:
                    best = pure
                if pure:
                    break
        found += best is not None; clean += bool(best)
        detail.append({"table": t["id"], "found": best is not None, "clean": bool(best)})
    return {"n": len(ans["tables"]), "found": found, "clean": clean, "detail": detail}


def range_text(path: Path, sheet: str, rng: str) -> str:
    from openpyxl.utils import range_boundaries
    ws = openpyxl.load_workbook(path, data_only=True)[sheet]
    c1, r1, c2, r2 = range_boundaries(rng)
    return norm("".join(str(c.value) for row in ws.iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2) for c in row if c.value not in (None, "")))


def score_tables_v2(ans: dict, units: list[str], xlsx: Path) -> dict:
    """Appendix 7 of reports/d3_complex_rubric.md: header paths split on '/', values only if text of the own range, foreign names only if not in the own range."""
    found = clean = 0
    detail = []
    for t in ans["tables"]:
        own = range_text(xlsx, t["sheet"], t["range"])
        parts = lambda c: [norm(p) for p in str(c).split("/") if p.strip()]
        names = [p for c in t["columns"] if c for p in parts(c)]
        vals = [v for v in (v for rec in t.get("records", []) for v in value_strings(rec)) if v in own]
        others = [p for o in ans["tables"] if o is not t and o["sheet"] == t["sheet"] for c in o["columns"] if c for p in parts(c)
                  if p not in names and p not in own]
        best = None
        for u in units:
            if all(n in u for n in names) and (not vals or sum(v in u for v in vals) / len(vals) >= THRESHOLD):
                pure = not any(o in u for o in others)
                if best is None or pure:
                    best = pure
                if pure:
                    break
        found += best is not None; clean += bool(best)
        detail.append({"table": t["id"], "found": best is not None, "clean": bool(best)})
    return {"n": len(ans["tables"]), "found": found, "clean": clean, "detail": detail}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = scope()
    res = {t: {"files": 0, "errors": [], "cov": {}, "merged": [0, 0], "tables": [0, 0, 0], "units": 0, "seconds": []} for t in TOOLS}
    for x in files:
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        els = elements(ans)
        exp_merged = sum(len(s["merged"]) for s in ans["sheets"])
        for tool in TOOLS:
            r = res[tool]
            try:
                a = adapt(tool, x)
            except Exception as e:
                r["errors"].append(f"{x.name}: {e}")
                for kind, _, _ in els:
                    r["cov"].setdefault(kind, [0, 0])[1] += 1
                r["tables"][0] += len(ans["tables"]); r["merged"][1] += exp_merged
                continue
            r["files"] += 1
            r["seconds"].append(a["seconds"]); r["units"] += len(a["units"])
            if not a.get("no_text"):
                text = norm(a["text"])
                for kind, _, t in els:
                    c = r["cov"].setdefault(kind, [0, 0]); c[1] += 1; c[0] += any(norm(v) in text for v in t)
            else:
                for kind, _, _ in els:
                    r["cov"].setdefault(kind, [0, 0])[1] += 0
            if "shapes_api" in a:  # every answer shape, text found in ExStruct's own shapes list (cell duplicates not excluded)
                sh = [x2["text"] for sd in ans["sheets"] for x2 in sd["shapes"] + sd["textboxes"] if x2.get("text")]
                c = r.setdefault("shapes_api", [0, 0]); c[1] += len(sh); c[0] += sum(norm(t) in a["shapes_api"] for t in sh)
            if a["merged"] is not None:
                r["merged"][0] += min(a["merged"], exp_merged)
            r["merged"][1] += exp_merged
            tb = score_tables(ans, a["units"])
            r["tables"][0] += tb["n"]; r["tables"][1] += tb["found"]; r["tables"][2] += tb["clean"]
    for tool, r in res.items():
        r["median_seconds"] = round(statistics.median(r["seconds"]), 2) if r["seconds"] else None
        r.pop("seconds")
    (OUT / "result.json").write_text(json.dumps({"files": [f.name for f in files], "tools": res}, ensure_ascii=False, indent=1), encoding="utf-8")
    for tool, r in res.items():
        print(tool, "| files", r["files"], "| cov", {k: f"{a}/{b}" for k, (a, b) in r["cov"].items()}, "| merged", r["merged"],
              "| tables found/clean", r["tables"][1], r["tables"][2], "/", r["tables"][0], "| shapes_api", r.get("shapes_api"), "| units", r["units"], "| s", r["median_seconds"], "| err", len(r["errors"]))


if __name__ == "__main__":
    main()
