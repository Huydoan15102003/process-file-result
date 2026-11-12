"""HunyuanOCR fixes (out/ocr_cand/run_hyfix.sh) against LocalAI as it is and against OvisOCR3 / LightOnOCR-3 1B put in its
place, on the same 10 Estimate files + 50 dev manual pages, scored by out/ocr_cand/score.py.
Each run is completed to the full set before scoring: a fix run only on the files whose baseline was cut (split, penalty)
takes the baseline answer for every other file (HunyuanOCR answers the same request the same way every time). The 16k run
too: a page that ended below 6,144 tokens gets the same greedy answer with more room; it was run on all Estimate pages and
the pages cut in the baseline.
Output: one row per run and mode, and out/ocr_cand/hyfix_report.md.

    .venv/bin/python out/ocr_cand/compare_hyfix.py
"""
import json, shutil, subprocess
from pathlib import Path

L = Path("out/localai_hy")
P50 = json.loads(Path("out/manual_dev/pages50.json").read_text())
EST = [f.stem for f in Path("out/ocr_cand/est10_in").glob("*.pdf")]
BASE = {**{s: L / "run1" for s in EST}, **{p: L / "manual_dev_r1" for p in P50}}
RUNS = [("LocalAI hiện tại (HunyuanOCR v1.0)", None, BASE),
        ("Sửa 1: giới hạn token 6.144 → 16.384", "hyfix_ctx16k", BASE),
        ("Sửa 2: ảnh tối đa 2,1 MP (một nửa)", "hyfix_px2m", None),
        ("Sửa 3: trang bị cắt → chia đôi, đọc lại", "hyfix_split", BASE),
        ("Sửa 4: trang bị cắt → hỏi lại, repetition_penalty 1,05", "hyfix_penalty", BASE),
        ("OvisOCR3 thay vào", None, {**{s: L / "est10_ovis" for s in EST}, **{p: L / "manual50_ovis_r1" for p in P50}}),
        ("LightOnOCR-3 1B thay vào", None, {**{s: L / "est10_lighton" for s in EST}, **{p: L / "manual50_lighton_r1" for p in P50}})]


def build(name, run, fill):
    """out/localai_hy/hyfix_full/<name>/<mode>/<file>: the run's own answers, the rest from fill"""
    out = L / "hyfix_full" / name
    shutil.rmtree(out, ignore_errors=True)
    for mode in ("chat", "rag"):
        for f in EST + P50:
            src = L / run / mode / f if run and (L / run / mode / f).exists() else (fill[f] / mode / f if fill else None)
            if src and src.exists():
                shutil.copytree(src, out / mode / f)
    return out


def main():
    rows = []
    for i, (label, run, fill) in enumerate(RUNS):
        d = build(f"r{i}", run, fill)
        for mode in ("chat", "rag"):
            if not (d / mode).exists():  # not run yet
                continue
            subprocess.run([".venv/bin/python", "out/ocr_cand/score.py", f"localai:{d}/{mode}"], capture_output=True)
            t = json.loads((d / mode / "score.json").read_text())["total"]
            e, m = t.get("est10", {}), t.get("manual", {})
            rows.append((label, mode, e.get("numbers"), e.get("rows"), e.get("groups"), e.get("pages cut"),
                         m.get("chars found"), m.get("numbers"), m.get("cut"), e.get("retried", 0) + m.get("retried", 0),
                         round(m.get("sec", 0) / max(1, m.get("pages", 1)), 1)))
    head = ("Cách", "Luồng", "Estimate: số", "dòng bảng", "nhóm tổng", "trang cắt", "Manual: chữ", "số", "trang cắt", "gọi lại", "giây/trang manual")
    md = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    Path("out/ocr_cand/hyfix_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
