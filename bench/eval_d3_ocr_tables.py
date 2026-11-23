"""Tách bảng từ ảnh render (phụ lục 3 của reports/d3_complex_rubric.md): PDF của từng file -> OvisOCR3 -> bảng -> score_tables."""
import json, subprocess, sys, tempfile, time
from pathlib import Path
sys.path.insert(0, "out/ocr_cand"); sys.path.insert(0, ".")
from PIL import Image
from run import Ovis
from bench.eval_d3_complex import html_tables, md_blocks, score_tables

D = Path("data/excel_fake/d3_complex"); P = Path("out/d3_ocr/pdf"); O = Path("out/d3_ocr/pages"); O.mkdir(exist_ok=True)
ov = Ovis(); res, tot = {}, [0, 0, 0]
for jf in sorted(D.glob("*.json")):
    if jf.name == "index.json": continue
    ans = json.loads(jf.read_text(encoding="utf-8"))
    if "D3" not in ans.get("plan_days", []): continue
    pdf = P / (jf.stem + ".pdf"); texts, cut = [], 0
    n = int(subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
    for p in range(1, n + 1):
        out = O / f"{jf.stem}_p{p}.md"
        if out.exists(): texts.append(out.read_text(encoding="utf-8")); continue
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["pdftoppm", "-r", "200", "-f", str(p), "-l", str(p), "-png", str(pdf), f"{t}/p"], check=True)
            img = Image.open(next(Path(t).glob("p*"))).convert("RGB")
        raw, meta = ov.run(8032, img)
        cut += (meta.get("finish") != "stop")
        txt = ov.finish(raw or ""); out.write_text(txt, encoding="utf-8"); texts.append(txt)
    units = [u for t in texts for u in html_tables(t) + md_blocks(t)]
    s = score_tables(ans, units); s["units"] = len(units); s["cut_pages"] = cut
    res[jf.stem] = s; tot[0] += s["n"]; tot[1] += s["found"]; tot[2] += s["clean"]
    print(jf.stem, "tables", s["n"], "found", s["found"], "clean", s["clean"], "units", len(units), "cut", cut, flush=True)
print("TOTAL tables", tot[0], "found", tot[1], "clean", tot[2])
Path("out/d3_ocr/result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
