"""Sample pages of the dev product manuals (data/manual_split.json) for testing the document readers.
Rule fixed before opening: 3 pages per file, chosen by random.Random(f"20261110/{file}"), all pages if fewer.
Each sampled page is cut into its own one-page PDF (pdfseparate) under out/manual_dev/pages/<id>.pdf, and described
by checks that need no model: characters in the text layer, images on the page, landscape or not.
Writes out/manual_dev/pages.json.

    .venv/bin/python -m bench.sample_manual_pages
"""
import json, random, re, subprocess
from pathlib import Path

split = json.loads(Path("data/manual_split.json").read_text(encoding="utf-8"))
SRC, OUT = Path(split["source"]), Path("out/manual_dev/pages")
OUT.mkdir(parents=True, exist_ok=True)


def run(*a): return subprocess.run(a, capture_output=True, text=True).stdout


pages = {}
for i, f in enumerate(f for g in sorted(split["dev"]) for f in split["dev"][g]):
    pdf = SRC / f
    info = run("pdfinfo", str(pdf))
    n = int(re.search(r"^Pages:\s+(\d+)", info, re.M).group(1)) if "Pages:" in info else 0
    if not n:
        pages[f"m{i:03d}"] = {"file": f, "error": "pdfinfo: no page count (encrypted or broken)"}
        continue
    for p in sorted(random.Random(f"20261110/{f}").sample(range(1, n + 1), min(3, n))):
        pid = f"m{i:03d}_p{p}"
        subprocess.run(["pdfseparate", "-f", str(p), "-l", str(p), str(pdf), str(OUT / f"{pid}.pdf")], check=True)
        pi = run("pdfinfo", "-f", str(p), "-l", str(p), str(pdf))
        w, h = map(float, re.search(r"size:\s+([\d.]+) x ([\d.]+)", pi).groups())
        if int((re.search(r"rot:\s+(\d+)", pi) or [0, "0"])[1]) % 180:
            w, h = h, w
        imgs = run("pdfimages", "-list", "-f", str(p), "-l", str(p), str(pdf)).splitlines()[2:]
        pages[pid] = {"file": f, "page": p, "of": n, "text_chars": len(re.sub(r"\s", "", run("pdftotext", "-f", str(p), "-l", str(p), str(pdf), "-"))),
                      "images": len(imgs), "landscape": w > h}
Path("out/manual_dev/pages.json").write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
ok = [v for v in pages.values() if "page" in v]
print(len(ok), "pages from", len({v["file"] for v in ok}), "files;", sum("error" in v for v in pages.values()), "files unreadable;",
      sum(v["text_chars"] == 0 for v in ok), "with no text layer;", sum(v["images"] > 0 for v in ok), "with images;",
      sum(v["landscape"] for v in ok), "landscape")
