"""HunyuanOCR kept as LocalAI's reader, the proposed changes added one at a time (each stage holds the ones before):
  S0  LocalAI as it is
  S1  server max-model-len 16384, max_tokens 4096 per request; RAG: clean_text fixed (reclean_in_container.py: collapse
      only a loop running to the end, tidy), no identical retry
  S2  an answer cut at the limit asked again with repetition_penalty 1.1, kept if it ends on its own (run_e2e.sh)
  S3  a page still cut read by HunyuanOCR as two halves (top 55%, bottom 45%; run_e2e_split.sh). No other model.
  S4  lines of the PDF's text layer the answer lacks, appended (fill(); only when the layer passes its checks)
on the 10 Estimate files and the 151 manual pages of manual_regress.py, LocalAI chat and RAG. S1 and S2 are real runs
through LocalAI's code for the files with a cut page (HunyuanOCR answers the same request the same way; every other page
keeps its baseline answer); S3 and S4 are computed from recorded answers.
Measures: layer letters/digits and numbers found, pages cut, text outside the layer that S0 has and the stage keeps
(screenshot text), pages worse than S0 (< 98% of its layer characters or fewer layer numbers); Estimate also rows and
total groups (out/ocr_cand/score.py). S4's layer measures are circular (the layer is both the source and the truth):
they show what the fill adds, not accuracy. Fill thresholds were set before looking at these results.

    .venv/bin/python out/ocr_cand/e2e_eval.py   -> out/ocr_cand/e2e_eval.json
"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
import manual_regress as MR  # noqa: E402
from image_text import plain  # noqa: E402
from score import GROUP, flat, letters, lines_of, measure, nums, truth  # noqa: E402

L = Path("out/localai_hy")
STAGES = ["S0 hiện tại", "S1 +16k, max_tokens, sửa clean_text", "S2 +gọi lại có phạt lặp", "S3 +chia đôi trang còn cắt", "S4 +bù từ lớp chữ"]
MIN_CELL = 3      # a layer cell shorter than this cannot be checked against the answer (a lone "1" is everywhere)
MAX_BAD = 0.05    # share of unmapped characters above which the layer is not trusted (fonts without a text mapping)
MIN_AGREE = 0.3   # share of the layer's checkable lines the answer must already hold: the two read the same page


def key(t):
    return "".join(letters(flat(t)))


def fill(text, layer_text):
    """(text with the layer lines it lacks appended, status, characters appended)"""
    ok = key(text)
    lines = [[c for c in re.split(r"\s{2,}", l.strip()) if c] for l in layer_text.splitlines() if l.strip()]
    lines = [cs for cs in lines if any(len(key(c)) >= MIN_CELL for c in cs)]
    if not lines:
        return text, "không có lớp chữ", 0
    raw = "".join(layer_text.split())
    if sum(ch == "�" or 0xE000 <= ord(ch) <= 0xF8FF or ord(ch) < 32 for ch in raw) > MAX_BAD * len(raw):
        return text, "lớp chữ nghi hỏng", 0
    missing = [cs for cs in lines if any(len(key(c)) >= MIN_CELL and key(c) not in ok for c in cs)]
    if not missing:
        return text, "đủ", 0
    if 1 - len(missing) / len(lines) < MIN_AGREE:
        return text, "lớp chữ lệch với OCR (gắn cờ)", 0
    add = "\n".join(" | ".join(cs) for cs in missing)
    return text + "\n\n[Bổ sung từ lớp chữ của PDF]\n" + add, "bù", len(add)


def groups_of(d: Path, mode):
    """calls of one file, one list per page"""
    if not (d / "calls.json").exists():
        return []
    per = []
    for x in json.loads((d / "calls.json").read_text(encoding="utf-8"))["calls"]:
        if "page" in x or not per or mode == "chat":
            per.append([])
        if "raw" in x or "error" in x:
            per[-1].append(x)
    return [q for q in per if q]


def items():
    """(set, label, pdf, page, run dir of HunyuanOCR, of Ovis, stem)"""
    for pdf in sorted(Path("out/ocr_cand/est10_in").glob("*.pdf")):
        n = int(subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout.split("Pages:")[1].split()[0])
        for p in range(1, n + 1):
            yield "Estimate", f"{pdf.stem}#p{p}", pdf, p, L / "run1", L / "est10_ovis", pdf.stem
    seen = set()
    for _, label, pdf, p, runs in MR.pages():
        if label not in seen:
            seen.add(label)
            yield "Manual", label, pdf, p, runs["Hunyuan"][0], runs["Ovis"][0], runs["Hunyuan"][1]


def main():
    cache, rows, to_clean = {}, [], {}
    g = lambda d, mode: cache.setdefault((d, mode), groups_of(d, mode))
    for set_, label, pdf, p, hy, ov, stem in items():
        lay = MR.layer(pdf, p)
        for mode in ("chat", "rag"):
            base, new, ovis = g(hy / mode / stem, mode), g(L / "e2e_hy" / mode / stem, mode), g(ov / mode / stem, mode)
            if len(base) < p:
                continue
            b = base[p - 1]
            n = (new[p - 1] if len(new) >= p else b)[0]  # first answer: no identical retry
            fx = n.get("fixed") if isinstance(n.get("fixed"), dict) else None
            s1 = (fx["first_raw"], True) if fx else (n.get("raw") or "", n.get("finish") == "length")
            s2 = (n.get("raw") or "", n.get("finish") == "length")
            sp = g(L / "e2e_hy_split" / mode / stem, mode)  # run_e2e_split.sh: a page still cut read as two halves
            s3 = ((sp[p - 1][0].get("raw") or "", sp[p - 1][0].get("finish") == "length") if s2[1] and len(sp) >= p else s2)
            if mode == "chat":
                s0 = lines_of(b[-1].get("raw") or "")
            else:
                parts = re.split(r"<!-- page_(\d+) -->\n?", (hy / mode / stem / "final.txt").read_text(encoding="utf-8"))
                s0 = dict(zip(map(int, parts[1::2]), parts[2::2])).get(p, "")
            r = {"set": set_, "page": label, "file": stem, "mode": mode, "layer": lay, "text": [s0, s1[0], s2[0], s3[0]],
                 "cut": [b[-1].get("finish") == "length", s1[1], s2[1], s3[1]],
                 "sec": [sum(c.get("sec", 0) for c in b), n.get("sec", 0)], "retried": bool(fx), "ovis": s2[1]}
            if mode == "rag":
                to_clean[f"{len(rows)}"] = r["text"][1:]
            rows.append(r)
    # RAG: the fixed clean_text, with LocalAI's own functions inside its container
    tmp = Path("out/ocr_cand/e2e_clean_in.json")
    tmp.write_text(json.dumps(to_clean, ensure_ascii=False))
    subprocess.run(["docker", "cp", str(tmp), "localai-embedding:/tmp/e2e_clean_in.json"], check=True)
    out = subprocess.run(["docker", "exec", "-i", "-w", "/workspace", "localai-embedding", "python", "-", "/tmp/e2e_clean_in.json"],
                         input=Path("out/localai_hy/reclean_in_container.py").read_text(), capture_output=True, text=True)
    if out.returncode:
        raise SystemExit(out.stderr[-2000:])
    cleaned = json.loads(out.stdout.strip().splitlines()[-1])
    tmp.unlink()
    for i, r in enumerate(rows):
        r["text"][1:] = cleaned[str(i)]["fixed2"] if r["mode"] == "rag" else [lines_of(t) for t in r["text"][1:]]
        t4, r["fill"], r["fill_chars"] = fill(r["text"][3], r["layer"])
        r["text"].append(t4)
        r["cut"].append(r["cut"][3])

    report = {}
    for set_ in ("Estimate", "Manual"):
        for mode in ("chat", "rag"):
            rs = [r for r in rows if r["set"] == set_ and r["mode"] == mode]
            A = [(Counter(letters(flat(r["layer"]))), Counter(nums(r["layer"]))) for r in rs]
            C = [[Counter(letters(flat(plain(t)))) for t in r["text"]] for r in rs]
            N = [[Counter(nums(t)) for t in r["text"]] for r in rs]
            ch = lambda i, s: sum((A[i][0] & C[i][s]).values())
            nu = lambda i, s: sum((A[i][1] & N[i][s]).values())
            ex0 = [C[i][0] - A[i][0] for i in range(len(rs))]
            print(f"\n=== {set_} · {mode}: {len(rs)} trang, {sum(sum(a.values()) for a, _ in A)} chữ lớp chữ, {sum(sum(n.values()) for _, n in A)} số")
            for s, name in enumerate(STAGES):
                d = {"thân bài": f"{sum(ch(i, s) for i in range(len(rs))) / max(1, sum(sum(a.values()) for a, _ in A)):.1%}",
                     "số": sum(nu(i, s) for i in range(len(rs))), "trang cắt": sum(r["cut"][s] for r in rs),
                     "chữ ảnh giữ được": f"{sum(sum((ex0[i] & (C[i][s] - A[i][0])).values()) for i in range(len(rs))) / max(1, sum(sum(e.values()) for e in ex0)):.0%}",
                     "trang kém S0": sum(ch(i, s) < 0.98 * ch(i, 0) or nu(i, s) < nu(i, 0) for i in range(len(rs)))}
                if set_ == "Estimate":
                    tot = Counter()
                    for stem in sorted({r["file"] for r in rs}):
                        text = "\n".join(r["text"][s] for r in rs if r["file"] == stem)
                        ttext, tdict = truth("est10", stem)
                        m = measure(text, ttext, tdict)
                        gs = [tuple(x.replace(",", "") for x in q) for q in GROUP.findall(ttext)]
                        outl = [Counter(nums(l)) for l in text.splitlines()]
                        tot["rows"] += m["rows"][0]; tot["rows n"] += m["rows"][1]
                        tot["groups"] += sum(any(all(c[x] for x in q) for c in outl) for q in gs); tot["groups n"] += len(gs)
                    d["dòng bảng"] = f"{tot['rows']}/{tot['rows n']}"
                    d["nhóm tổng"] = f"{tot['groups']}/{tot['groups n']}"
                report[f"{set_} {mode} {name}"] = d
                print(f"{name:38}", "  ".join(f"{k} {v}" for k, v in d.items()))
            print("  gọi lại có phạt lặp:", sum(r["retried"] for r in rs), "trang; đọc bằng Ovis:", sum(r["ovis"] for r in rs),
                  "trang; bù lớp chữ:", dict(Counter(r["fill"] for r in rs)),
                  f"; chữ thêm vào {sum(r['fill_chars'] for r in rs) / max(1, sum(len(r['text'][3]) for r in rs)):.1%}",
                  f"; giây S0 {sum(r['sec'][0] for r in rs):.0f} -> S2 {sum(r['sec'][1] for r in rs):.0f}")
            for i, r in enumerate(rs):
                if r["cut"][0] or r["cut"][1]:
                    print(f"    {r['page'][:44]:44} số/{sum(A[i][1].values()):3}: " + " -> ".join(str(nu(i, s)) for s in range(5)),
                          " cắt:", "".join("x" if c else "." for c in r["cut"]), r["fill"])
    Path("out/ocr_cand/e2e_eval.json").write_text(json.dumps({"totals": report, "pages": [{k: v for k, v in r.items() if k not in ("layer",)} for r in rows]}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
