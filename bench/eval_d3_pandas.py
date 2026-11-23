"""pandas trên 13 file D3 (phụ lục 9 của reports/d3_complex_rubric.md): cùng chỉ số với calamine + openpyxl."""
import json, sys, time
from collections import defaultdict
sys.path.insert(0, ".")
import pandas as pd
from bench.eval_d3_complex import elements, norm, scope, score_tables_v2

for engine in ("openpyxl", "calamine"):
    cov = defaultdict(lambda: [0, 0]); tab = [0, 0, 0]; errs = []; secs = []
    for x in scope():
        ans = json.loads(x.with_suffix(".json").read_text(encoding="utf-8"))
        els = elements(ans)
        try:
            t0 = time.perf_counter(); sheets = pd.read_excel(x, sheet_name=None, header=None, engine=engine); secs.append(time.perf_counter() - t0)
        except Exception as e:
            errs.append(f"{x.stem[:6]}: {type(e).__name__}: {str(e)[:80]}")
            for k, _, _ in els: cov[k][1] += 1
            tab[0] += len(ans["tables"]); continue
        units = [norm("".join(str(v) for row in df.values.tolist() for v in row if v == v and v not in (None, ""))) for df in sheets.values()]
        text = "".join(units)
        for kind, _, ts in els:
            cov[kind][1] += 1; cov[kind][0] += any(norm(t) in text for t in ts)
        s = score_tables_v2(ans, units, x); tab[0] += s["n"]; tab[1] += s["found"]; tab[2] += s["clean"]
    import statistics
    print(engine, {k: f"{a}/{b}" for k, (a, b) in cov.items()}, "| tables n/found/clean", tab, "| files failed", len(errs), errs[:3], "| median s", round(statistics.median(secs), 2) if secs else None)
