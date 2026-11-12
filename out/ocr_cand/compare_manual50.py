"""HunyuanOCR, OvisOCR3 and LightOnOCR-3 1B inside LocalAI's chat and RAG code on the same 50 dev manual pages
(out/manual_dev/pages50.json), from the score.json of each run (out/ocr_cand/score.py: truth = each page's text layer).
Pages without a text layer are left out of the shares. Per page: which model found more of the layer than HunyuanOCR.

    .venv/bin/python out/ocr_cand/compare_manual50.py
"""
import json
from pathlib import Path

PAGES = json.loads(Path("out/manual_dev/pages50.json").read_text())
RUNS = {"HunyuanOCR": "out/localai_hy/manual_dev_r1", "OvisOCR3": "out/localai_hy/manual50_ovis_r1",
        "LightOn 1B": "out/localai_hy/manual50_lighton_r1"}
for mode in ("chat", "rag"):
    files = {n: json.loads(Path(d, mode, "score.json").read_text())["files"] for n, d in RUNS.items() if Path(d, mode, "score.json").exists()}
    pids = [p for p in PAGES if all(p in f for f in files.values()) and files["HunyuanOCR"][p]["layer_chars"]]
    print(f"== {mode}: {len(pids)} trang có lớp chữ")
    for n, f in files.items():
        s = lambda k: sum(f[p][k] for p in pids)
        line = (f"{n:11} chữ tìm thấy {s('chars_found') / s('layer_chars'):6.1%}  chữ ngoài lớp chữ {s('chars_not_in_layer') / s('layer_chars'):6.1%}  "
                f"số {s('numbers_found')}/{s('numbers')}  cắt {s('cut')}  rỗng {s('empty')}  gọi lại {s('retry')}  {s('sec'):.0f}s")
        if n != "HunyuanOCR":
            h = files["HunyuanOCR"]
            better = sum(f[p]["chars_found"] > h[p]["chars_found"] * 1.02 for p in pids)
            worse = sum(f[p]["chars_found"] < h[p]["chars_found"] * 0.98 for p in pids)
            line += f"  | so với Hunyuan: hơn {better}, kém {worse}, ngang {len(pids) - better - worse} trang"
        print(line)
