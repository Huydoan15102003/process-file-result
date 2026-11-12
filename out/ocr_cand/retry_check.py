"""Does LocalAI RAG's retry (the same request sent again when its loop check fires) ever give a better answer?
For every recorded RAG page with a retry: first and last answer the same or not; when not, layer letters/digits and layer
numbers found by each (truth: the page's text layer), and whether each was cut at the token limit.

    .venv/bin/python out/ocr_cand/retry_check.py
"""
import json, subprocess, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from score import flat, letters, lines_of, nums  # noqa: E402

L = Path("out/localai_hy")
RUNS = {"Hunyuan": ["run1", "manual_dev_r1", "doctypes_r1"], "Ovis": ["est10_ovis", "manual50_ovis_r1", "doctypes_ovis"],
        "LightOn": ["est10_lighton", "manual50_lighton_r1", "doctypes_lighton"]}


def pdf_of(run, f):
    if run.startswith(("run1", "est10")):
        return Path(f"out/ocr_cand/est10_in/{f}.pdf")
    if run == "manual_dev_r1":
        return Path(f"out/manual_dev/pages/{f}.pdf")
    if run.startswith("manual50"):
        return Path(f"out/manual_dev/pages50/{f}.pdf")
    return Path(f"out/doctypes_ui/{f}.pdf")


def score(text, truth):
    a, tn, t = Counter(letters(flat(truth))), Counter(nums(truth)), lines_of(text)
    return sum((a & Counter(letters(flat(t)))).values()), sum((tn & Counter(nums(t))).values())


for model, runs in RUNS.items():
    c = Counter()
    for run in runs:
        for f in (L / run / "rag").glob("*/calls.json"):
            per = []
            for x in json.loads(f.read_text())["calls"]:
                if "page" in x:
                    per.append([x["page"]])
                elif "raw" in x and per:
                    per[-1].append(x)
            for q in per:
                if len(q) < 3:
                    continue
                first, last = q[1], q[-1]
                c["retried"] += 1
                if first["raw"] == last["raw"]:
                    c["same"] += 1
                    continue
                c["different"] += 1
                truth = subprocess.run(["pdftotext", "-layout", "-f", str(q[0]), "-l", str(q[0]), str(pdf_of(run, f.parent.name)), "-"],
                                       capture_output=True, text=True).stdout
                (c1, n1), (c2, n2) = score(first["raw"] or "", truth), score(last["raw"] or "", truth)
                c["better"] += c2 > c1 * 1.02 or n2 > n1
                c["worse"] += c2 < c1 * 0.98 or n2 < n1
                c["chars first"] += c1
                c["chars last"] += c2
                c["numbers first"] += n1
                c["numbers last"] += n2
                c["cut first"] += first.get("finish") == "length"
                c["cut last"] += last.get("finish") == "length"
                c["sec"] += sum(x["sec"] for x in q[2:])
    print(model, dict(c))
