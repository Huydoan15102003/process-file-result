"""Recompute what LocalAI RAG passes on, for every recorded RAG run, with LocalAI's clean_text as it is and with the fix
of out/localai_hy/reclean_in_container.py, plus no identical retry (the first answer of each page is kept: for a model
that answers the same request the same way, LocalAI's retry gives the same answer back).
Writes out/localai_hy/fix_clean/<run>/rag/<file>/{final.txt, calls.json} (fixed; fix_clean2: fixed + tidy) and checks that the recomputed
"as it is" text equals LocalAI's own final.txt. Then: what changed, retries LocalAI would make, seconds the retries took.

    .venv/bin/python out/ocr_cand/reclean.py
"""
import json, shutil, subprocess
from pathlib import Path

L = Path("out/localai_hy")
RUNS = ["run1", "manual_dev_r1", "doctypes_r1", "est10_ovis", "manual50_ovis_r1", "doctypes_ovis",
        "est10_lighton", "manual50_lighton_r1", "doctypes_lighton"]


def pages(calls):
    per = []
    for x in calls:
        if "page" in x:
            per.append([x["page"]])
        elif "raw" in x and per:
            per[-1].append(x)
    return [(q[0], q[1:]) for q in per if len(q) > 1]


def main():
    data, meta = {}, {}
    for run in RUNS:
        for d in sorted((L / run / "rag").iterdir()):
            if not (d / "calls.json").exists():
                continue
            ps = pages(json.loads((d / "calls.json").read_text())["calls"])
            key = f"{run}/{d.name}"
            data[key + "#last"] = [q[-1]["raw"] or "" for _, q in ps]
            data[key + "#first"] = [q[0]["raw"] or "" for _, q in ps]
            meta[key] = {"pages": [n for n, _ in ps], "extra_sec": sum(c["sec"] for _, q in ps for c in q[1:]),
                         "retried": sum(len(q) > 1 for _, q in ps), "dir": d}
    script = Path("out/localai_hy/reclean_in_container.py").read_text()
    tmp = L / "fix_clean" / "in.json"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps(data, ensure_ascii=False))
    subprocess.run(["docker", "cp", str(tmp), "localai-embedding:/tmp/reclean_in.json"], check=True)
    p = subprocess.run(["docker", "exec", "-i", "-w", "/workspace", "localai-embedding", "python", "-", "/tmp/reclean_in.json"],
                       input=script, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit(p.stderr[-2000:])
    out = json.loads(p.stdout.strip().splitlines()[-1])
    join = lambda nums, texts: "\n\n".join(f"<!-- page_{n} -->\n" + t for n, t in zip(nums, texts))
    stats = {}
    for key, m in meta.items():
        run = key.split("/")[0]
        same = join(m["pages"], out[key + "#last"]["orig"]) == (m["dir"] / "final.txt").read_text()
        fixed = out[key + "#first"]["fixed"]
        for name, texts in (("fix_clean", fixed), ("fix_clean2", out[key + "#first"]["fixed2"])):
            dst = L / name / run / "rag" / m["dir"].name
            dst.mkdir(parents=True, exist_ok=True)
            (dst / "final.txt").write_text(join(m["pages"], texts))
            shutil.copy(m["dir"] / "calls.json", dst / "calls.json")
        s = stats.setdefault(run, {"files": 0, "recomputed_equal": 0, "pages": 0, "pages_changed": 0, "retry_now": 0,
                                   "retry_fixed_check": 0, "retry_sec": 0.0, "chars_orig": 0, "chars_fixed": 0, "chars_fixed2": 0})
        s["files"] += 1
        s["recomputed_equal"] += same
        s["pages"] += len(fixed)
        s["pages_changed"] += sum(a != b for a, b in zip(out[key + "#last"]["orig"], fixed))
        s["retry_now"] += m["retried"]
        s["retry_fixed_check"] += sum(out[key + "#first"]["retry_fixed"])
        s["retry_sec"] += m["extra_sec"]
        s["chars_orig"] += sum(map(len, out[key + "#last"]["orig"]))
        s["chars_fixed"] += sum(map(len, fixed))
        s["chars_fixed2"] += sum(map(len, out[key + "#first"]["fixed2"]))
    Path("out/localai_hy/fix_clean/stats.json").write_text(json.dumps(stats, indent=1))
    for run, s in stats.items():
        print(run, s)


if __name__ == "__main__":
    main()
