"""Pass / Partial / Fail per reader and file (dev), from the scorers' score.json. Bands set before computing:
  Pass     numbers >= 98% and rows >= 90% and every total group in one row (when the file has groups and the
           reader's score has them)
  Partial  numbers >= 90% and rows >= 70%
  Fail     below
  NA       text-layer tool on a scan, not run, password file, no numeric truth
Writes reports/ocr_vlm_eval_per_file.json. Dev numbers (these files were looked at).

    .venv/bin/python bench/classify_readers.py
"""
import json
from collections import Counter
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

OUT = ROOT / "reports/ocr_vlm_eval_per_file.json"
SC = {"camelot": "out/textlayer/camelot_auto", "plumber": "out/textlayer/plumber",
      "mineru": "out/mineru/mineru_std_ocr", "paddle_vl": "out/paddle/vl16_r1", "ppst": "out/paddle/ppst_v6_r1",
      "yomitoku": "out/yomitoku/std_r1", "hunyuan": "out/hunyuan/r1"}
F = {k: json.loads((ROOT / v / "score.json").read_text())["files"] for k, v in SC.items()}
base = F["yomitoku"]
gem = json.loads((ROOT / "out/models/gemma4_31b_qat_r1/score.json").read_text())["files"]
E10 = sorted((Path.home() / "Downloads/estimate10_src").glob("*.pdf"))
key_of = {p.name: f"E{i:02d}" for i, p in enumerate(E10, 1)}
TEXT_TOOLS = {"camelot", "plumber"}
SCANS = {"h01_scan_skew", "h02_fax_bw", "h03_photo", "h04_lowres_100dpi", "h12_fax_handwriting", "r5_03_quote_scan", "r5_02_leave_form_scan"}

def frac(s):
    a, b = map(int, s.split("/")); return a / b if b else None

def band(r, groups_needed=True):
    if not isinstance(r, dict) or "numbers" not in r: return "NA"
    n = frac(r["numbers"]); rw = frac(r["rows"]) if r.get("rows") and r["rows"] != "-" else None
    g = frac(r["groups_in_one_row"]) if groups_needed and r.get("groups_in_one_row") and r["groups_in_one_row"] != "0/0" else None
    if n >= 0.98 and (rw is None or rw >= 0.90) and (g is None or g == 1): return "Pass"
    if n >= 0.90 and (rw is None or rw >= 0.70): return "Partial"
    return "Fail"

READERS = ["camelot", "plumber", "mineru", "paddle_vl", "ppst", "yomitoku", "hunyuan", "qwen27b", "gemma31b"]
files = [(p.name, key_of[p.name]) for p in E10] + [(k + ".pdf", k) for k in base if not k.startswith("E")]
table = {}
for fname, key in files:
    row = {}
    for rid in READERS:
        if rid == "qwen27b": sc = (base.get(key) or {}).get("qwen27b")
        elif rid == "gemma31b":
            reads = [x for x in gem.get(fname[:-4].strip(), []) if x.get("chosen")]
            sc = {"numbers": "/".join(str(sum(int(x["numbers"].split("/")[i]) for x in reads)) for i in (0, 1)),
                  "rows": "/".join(str(sum(int(x["rows"].split("/")[i]) for x in reads)) for i in (0, 1))} if reads else None
        else:
            sc = (F[rid].get(key) or {}).get("reader")
            if rid in TEXT_TOOLS and key in SCANS: sc = None
        if isinstance(sc, dict) and "numbers" not in sc: sc = None  # no numeric truth (r5_02)
        row[rid] = {"band": band(sc, rid not in ("qwen27b", "gemma31b")), "score": sc}
    table[fname] = row

summ = {}
for rid in READERS:
    c = Counter(table[f][rid]["band"] for f in table)
    tot = Counter()
    for f in table:
        sc = table[f][rid]["score"]
        if isinstance(sc, dict):
            for m in ("numbers", "rows", "groups_in_one_row"):
                if sc.get(m) and sc[m] not in ("-", "0/0"): a, b = map(int, sc[m].split("/")); tot[m + "0"] += a; tot[m + "1"] += b
    summ[rid] = {"tested": sum(v for k, v in c.items() if k != "NA"), **{k: c.get(k, 0) for k in ("Pass", "Partial", "Fail", "NA")},
                 "numbers": f"{tot['numbers0']}/{tot['numbers1']}", "rows": f"{tot['rows0']}/{tot['rows1']}",
                 "groups": f"{tot['groups_in_one_row0']}/{tot['groups_in_one_row1']}" if tot["groups_in_one_row1"] else "–"}
OUT.write_text(json.dumps({"table": table, "summary": summ}, ensure_ascii=False, indent=1), encoding="utf-8")
for rid, s in summ.items(): print(f"{rid:10s} tested {s['tested']:2d} Pass {s['Pass']:2d} Partial {s['Partial']:2d} Fail {s['Fail']:2d} NA {s['NA']:2d}  số {s['numbers']:10s} dòng {s['rows']:8s} nhóm {s['groups']}")
print()
for f, row in table.items(): print(f"{f[:34]:34s} " + " ".join(f"{rid[:6]}:{row[rid]['band'][:4]}" for rid in READERS))
