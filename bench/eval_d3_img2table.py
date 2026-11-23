"""img2table (khung bảng) + OvisOCR3 (chữ trong khung) trên PDF render của D3 (phụ lục 5 của reports/d3_complex_rubric.md)."""
import json, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, "out/ocr_cand"); sys.path.insert(0, ".")
from PIL import Image
from run import Ovis
from bench.eval_d3_complex import PKGS, html_tables, md_blocks, norm, run_child, scope, score_tables

PDF = Path("out/d3_ocr/pdf"); OUT = Path("out/d3_more"); OUT.mkdir(exist_ok=True)
CODE = """
import sys, json
from img2table.document import Image
ts = Image(sys.argv[1]).extract_tables()
print(json.dumps([[t.bbox.x1, t.bbox.y1, t.bbox.x2, t.bbox.y2] for t in ts]))
"""
ov = Ovis(); res, tot = {}, [0, 0, 0]
for x in scope():
    ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8")); pdf = PDF / (x.stem + ".pdf")
    r = {"n": len(ans["tables"]), "found": 0, "clean": 0, "error": None}; units = []; boxes = 0; cut = 0
    try:
        t0 = time.time()
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["pdftoppm", "-r", "200", "-png", str(pdf), f"{t}/p"], check=True)
            for png in sorted(Path(t).glob("p*.png")):
                bb = json.loads(run_child("img2table", CODE, str(png)).strip().splitlines()[-1]); boxes += len(bb)
                img = Image.open(png).convert("RGB")
                for b in bb:
                    raw, meta = ov.run(8032, img.crop(tuple(b)))
                    cut += meta.get("finish") != "stop"
                    txt = ov.finish(raw or ""); units.append(norm(txt))
        r["seconds"] = round(time.time() - t0, 1); r.update(score_tables(ans, units)); r["units"] = len(units); r["cut"] = cut
    except Exception as e:
        r["error"] = f"{type(e).__name__}: {e}"[:300]
    res[x.stem] = r; tot = [tot[0] + r["n"], tot[1] + r["found"], tot[2] + r["clean"]]
    print(x.stem, "n", r["n"], "found", r["found"], "clean", r["clean"], "units", r.get("units"), "cut", r.get("cut"), r["error"] or "", flush=True)
print("TOTAL img2table tables", tot[0], "found", tot[1], "clean", tot[2], "errors", sum(bool(r["error"]) for r in res.values()))
(OUT / "img2table.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
