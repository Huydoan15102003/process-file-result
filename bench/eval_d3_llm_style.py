"""LLM đề xuất ranh giới bảng từ ô + vùng gộp (phụ lục 5 của reports/d3_complex_rubric.md)."""
import json, re, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, ".")
import openpyxl
from openpyxl.utils import range_boundaries
from bench.eval_d3_complex import norm, score_tables

URL = "http://10.0.0.44:8000/v1/chat/completions"; MODEL = "openai/gpt-oss-20b"; BUDGET = 11000
D = Path("data/excel_fake/d3_complex"); OUT = Path("out/d3_llm_style"); OUT.mkdir(exist_ok=True)
PROMPT = """You are given the cells of an Excel workbook: for each sheet, every non-empty cell as ADDRESS=value, and the merged ranges.
A sheet may hold one table or several independent tables (side by side, stacked, or separated by titles, notes and totals).
Find every table: a rectangular block with its header row(s), the data rows beneath, and its own total rows if any.
A title or note line above a table that belongs to it may be included; free text that is not part of any table must not be.
Two tables must never share a cell.
Cells may carry style hints: [bold], [fill=RRGGBB] and [border=LRTB] (sides that have a ruled line); they can mark where a table starts or ends.
Answer with JSON only, no explanation: {"tables":[{"sheet":"<sheet name>","range":"A1:F20"}]}"""


def hints(c):
    h = ""
    if c.font and c.font.b: h += "[bold]"
    f = c.fill
    if f and f.fill_type == "solid" and isinstance(f.fgColor.rgb, str) and f.fgColor.rgb not in ("00000000", "FFFFFFFF"): h += f"[fill={f.fgColor.rgb[-6:]}]"
    b = c.border; sides = "".join(k for k, x in zip("LRTB", (b.left, b.right, b.top, b.bottom)) if x is not None and x.style)
    if sides: h += f"[border={sides}]"
    return h


def render(path):
    wb = openpyxl.load_workbook(path, data_only=True); parts = []
    for ws in wb.worksheets:
        cells = [f"{c.coordinate}={str(c.value).strip()}{hints(c)}" for row in ws.iter_rows() for c in row if c.value not in (None, "")]
        parts.append(f"### sheet: {ws.title}\nmerged: {', '.join(map(str, ws.merged_cells.ranges)) or '-'}\ncells:\n" + "\n".join(cells))
    return "\n\n".join(parts), wb


def ask(text):
    body = {"model": MODEL, "temperature": 0, "max_tokens": 6000,
            "messages": [{"role": "system", "content": PROMPT}, {"role": "user", "content": text}]}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        j = json.loads(r.read())
    return j["choices"][0]["message"].get("content") or "", j["choices"][0]["finish_reason"], j["usage"]


def main():
    res, tot = {}, [0, 0, 0]
    for jf in sorted(D.glob("*.json")):
        if jf.name == "index.json": continue
        ans = json.loads(jf.read_text(encoding="utf-8"))
        if "D3" not in ans.get("plan_days", []): continue
        stem = jf.stem; text, wb = render(jf.with_suffix(".xlsx")); est = len(text) // 2  # CJK ≈ 1 token per 1–2 chars: cautious
        r = {"n": len(ans["tables"]), "found": 0, "clean": 0, "error": None, "flags": {}}
        try:
            if est > BUDGET * 2:  # est counts half chars; budget in tokens ≈ chars/2 for CJK-heavy text
                raise RuntimeError(f"over budget: {len(text)} chars")
            t0 = time.time(); raw, fin, usage = ask(text); r["seconds"] = round(time.time() - t0, 1)
            (OUT / f"{stem}.raw.txt").write_text(raw, encoding="utf-8")
            m = re.search(r"\{.*\}", raw, re.S); tabs = json.loads(m.group(0))["tables"]
            units, boxes, claimed = [], [], {}
            for t in tabs:
                ws = wb[t["sheet"]]; c1, r1, c2, r2 = range_boundaries(t["range"])
                units.append(norm("".join(str(c.value) for row in ws.iter_rows(min_row=r1, max_row=r2, min_col=c1, max_col=c2) for c in row if c.value not in (None, ""))))
                boxes.append((t["sheet"], c1, r1, c2, r2))
            s = score_tables(ans, units); r.update(found=s["found"], clean=s["clean"], detail=s["detail"], units=len(units), finish=fin, tokens=usage["total_tokens"])
            uncovered = overlap = 0
            for ws in wb.worksheets:
                for row in ws.iter_rows():
                    for c in row:
                        if c.value in (None, ""): continue
                        k = sum(b[0] == ws.title and b[1] <= c.column <= b[3] and b[2] <= c.row <= b[4] for b in boxes)
                        uncovered += k == 0; overlap += k > 1
            r["flags"] = {"uncovered_cells": uncovered, "overlap_cells": overlap}
        except Exception as e:
            r["error"] = f"{type(e).__name__}: {e}"
        res[stem] = r; tot[0] += r["n"]; tot[1] += r["found"]; tot[2] += r["clean"]
        print(stem, "n", r["n"], "found", r["found"], "clean", r["clean"], r["flags"], r["error"] or "", flush=True)
    print("TOTAL", tot)
    Path(OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


main()
