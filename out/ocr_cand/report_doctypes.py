"""One row per type of the Notion "Document Type" page: HunyuanOCR, OvisOCR3 and LightOnOCR-3 1B inside LocalAI's chat and
RAG code (out/localai_hy/doctypes_{r1,ovis,lighton}) on the file picked for the type (out/ocr_cand/doctypes_picks.json;
long files as their 3-page excerpts in out/doctypes_ui). Truth = each page's text layer (as out/ocr_cand/score.py for manual
pages): letters and digits of the layer found, numbers of the layer found, pages cut at the token limit, RAG retries.
Only pages every model has read are counted. Text inside pictures is not in the layer: reading it counts as "not in layer".

    .venv/bin/python out/ocr_cand/report_doctypes.py [--md out.md]
"""
import json, re, subprocess, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "out/ocr_cand")
sys.path.insert(0, ".")
from score import flat, letters, lines_of, nums  # noqa: E402

RUNS = {"Hunyuan": "out/localai_hy/doctypes_r1", "Ovis": "out/localai_hy/doctypes_ovis", "LightOn": "out/localai_hy/doctypes_lighton"}
UI = Path("out/doctypes_ui")


def pages_of(d: Path, mode: str):
    """{page: (text, cut, retried)} of one LocalAI run of one file"""
    if not (d / "calls.json").exists():
        return {}
    calls = json.loads((d / "calls.json").read_text(encoding="utf-8"))["calls"]
    per = []
    for x in calls:
        if "page" in x or not per or mode == "chat":
            per.append([])
        if "raw" in x or "error" in x:
            per[-1].append(x)
    per = [q for q in per if q]
    if mode == "chat":
        texts = {i: lines_of(q[-1].get("raw") or "") for i, q in enumerate(per, 1)}
    else:
        parts = re.split(r"<!-- page_(\d+) -->\n?", (d / "final.txt").read_text(encoding="utf-8"))
        texts = {int(n): lines_of(t, True) for n, t in zip(parts[1::2], parts[2::2])}
    return {i: (texts.get(i, ""), q[-1].get("finish") == "length", len(q) > 1) for i, q in enumerate(per, 1)}


def layer(pdf: Path, p: int) -> str:
    return subprocess.run(["pdftotext", "-layout", "-f", str(p), "-l", str(p), str(pdf), "-"], capture_output=True, text=True).stdout


def main(md_out=None):
    picks = json.loads(Path("out/ocr_cand/doctypes_picks.json").read_text(encoding="utf-8"))
    rows, tot = [], {(m, mode): Counter() for m in RUNS for mode in ("chat", "rag")}
    for pk in picks:
        stem = Path(pk["file"]).stem
        pdf = UI / pk["file"] if (UI / pk["file"]).exists() else next(UI.glob(f"*__{stem}__p*.pdf"), None)
        if pdf is None:
            continue
        got = {(m, mode): pages_of(Path(d) / mode / pdf.stem, mode) for m, d in RUNS.items() for mode in ("chat", "rag")}
        common = sorted(set.intersection(*(set(g) for g in got.values())))
        row = {"loai": pk["loai"], "mo_ta": pk["mo_ta"], "file": pdf.name, "pages": len(common)}
        if common:
            truth = {p: layer(pdf, p) for p in common}
            for k, g in got.items():
                c = Counter()
                for p in common:
                    t, (text, cut, retry) = truth[p], g[p]
                    a, b = Counter(letters(flat(t))), Counter(letters(flat(text)))
                    tn, on = Counter(nums(t)), Counter(nums(text))
                    c.update(layer=sum(a.values()), found=sum((a & b).values()), extra=sum((b - a).values()),
                             nums=sum(tn.values()), nums_found=sum((tn & on).values()), cut=cut, retry=retry, empty=not text.strip())
                row[k] = c
                tot[k].update(c)
        rows.append(row)
    pct = lambda c: f"{c['found'] / c['layer']:.0%}" if c["layer"] else "–"
    cell = lambda c: f"{pct(c)} · {c['nums_found']}/{c['nums']} số" + (f" · cắt {c['cut']}" if c["cut"] else "") + (f" · rỗng {c['empty']}" if c["empty"] else "")
    out = ["| Loại | Trang | " + " | ".join(f"{m} {mode}" for m in RUNS for mode in ("chat", "rag")) + " |",
           "|---|---|" + "---|" * 6]
    for r in rows:
        out.append(f"| {r['loai'][:2]} {r['mo_ta'].split(' (')[0].split('. ')[0]} | {r['pages']} | " +
                   " | ".join(cell(r[(m, mode)]) if (m, mode) in r else "chưa chạy" for m in RUNS for mode in ("chat", "rag")) + " |")
    out.append("| **Tổng** | " + str(sum(r["pages"] for r in rows)) + " | " +
               " | ".join(f"**{cell(tot[(m, mode)])}**" for m in RUNS for mode in ("chat", "rag")) + " |")
    out.append("")
    for m in RUNS:
        for mode in ("chat", "rag"):
            c = tot[(m, mode)]
            if c["layer"]:
                out.append(f"- {m} {mode}: chữ của lớp chữ tìm thấy {pct(c)}, chữ ngoài lớp chữ {c['extra'] / c['layer']:.0%}, "
                           f"số {c['nums_found']}/{c['nums']}, trang bị cắt {c['cut']}, trang rỗng {c['empty']}, RAG gọi lại {c['retry']}")
    text = "\n".join(out)
    print(text)
    if md_out:
        Path(md_out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--md") + 1] if "--md" in sys.argv else None)
