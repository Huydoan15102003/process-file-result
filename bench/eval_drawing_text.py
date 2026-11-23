"""Chấm bench/xlsx_drawing_text.py trên d3_complex theo phụ lục 2 của reports/d3_complex_rubric.md."""
import json
import statistics
import time
from pathlib import Path

from bench.eval_d3_complex import norm
from bench.xlsx_drawing_text import read

D = Path("data/excel_fake/d3_complex")
tot = hit = pics_exp = pics_got = 0
times, rows = [], []
for jf in sorted(D.glob("*.json")):
    if jf.name == "index.json":
        continue
    ans = json.loads(jf.read_text(encoding="utf-8"))
    if "D3" not in ans.get("plan_days", []):
        continue
    t0 = time.perf_counter()
    got = read(str(jf.with_suffix(".xlsx")))
    times.append(time.perf_counter() - t0)
    out = norm("".join(got["shapes"]))
    exp = [x["text"] for s in ans["sheets"] for x in s["shapes"] + s["textboxes"] if x.get("text")]
    ok = sum(norm(t) in out for t in exp)
    tot += len(exp); hit += ok
    pe = sum(len(s["images"]) + len(s.get("cell_images", [])) for s in ans["sheets"])
    pics_exp += pe; pics_got += got["pictures"]
    if exp or pe:
        rows.append((jf.stem, ok, len(exp), got["pictures"], pe))
for r in rows:
    print(r)
print("hình có chữ tìm thấy", hit, "/", tot, "| ảnh đếm được", pics_got, "/ khai báo", pics_exp,
      "| median s", round(statistics.median(times), 4))
