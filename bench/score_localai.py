"""Score what LocalAI read from data/input_ladder (out/localai_test, made by bench/localai_probe.py).

Per file and path (upload = document upload for RAG, chat = chat attachment):
  cer      character error rate against the file's own text (*.ref.txt), after NFKC and with
           spaces and table/markdown marks removed
  cells    share of expected cells (*.cells.json and other expected values) found in the output
  money    the same for cells holding numbers (prices, quantities, totals)
  rows     share of item rows whose code and amount come out on the same line (row kept)

Usage: .venv/bin/python -m bench.score_localai out/localai_test
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

from rapidfuzz.distance import Levenshtein

EXP = Path("data/input_ladder/expected")
MARKS = re.compile(r"<[^>]+>|[|#*`>\-–—_=]|\s")
NUM = re.compile(r"^[¥￥\-+]?[0-9][0-9,]*(\.[0-9]+)?[%\-]?$")


def norm(t: str) -> str:
    return MARKS.sub("", unicodedata.normalize("NFKC", t or ""))


def cer(ref: str, hyp: str) -> float:
    r, h = norm(ref), norm(hyp)
    return round(Levenshtein.distance(r, h) / max(1, len(r)), 3)


def found(values: list[str], text: str) -> tuple[float, float]:
    t = norm(text)
    vals = [v for v in values if norm(v)]
    money = [v for v in vals if NUM.match(v.strip())]
    share = lambda xs: round(sum(norm(x) in t for x in xs) / len(xs), 3) if xs else None
    return share(vals), share(money)


def rows_kept(cells: list[dict], code_col: str, amount_col: str, text: str) -> float | None:
    by_row: dict[str, dict] = {}
    for c in cells:
        col, row = re.match(r"([A-Z]+)(\d+)", c["cell"]).groups()
        by_row.setdefault(row, {})[col] = c["text"]
    items = [r for r in by_row.values() if code_col in r and amount_col in r and NUM.match(r[amount_col])]
    lines = [norm(x) for x in text.splitlines()]
    if not items:
        return None
    ok = sum(any(norm(r[code_col]) in ln and norm(r[amount_col]) in ln for ln in lines) for r in items)
    return round(ok / len(items), 3)


def expected_for(name: str, manifest: dict) -> dict:
    """What to compare a file against: reference text, list of values, row check."""
    e = manifest[name].get("expected")
    out: dict = {}
    if not e:
        return out
    p = Path("data/input_ladder") / e
    if p.suffix == ".txt":
        out["ref"] = p.read_text(encoding="utf-8")
    elif p.name.endswith(".cells.json"):
        cells = json.loads(p.read_text(encoding="utf-8"))
        out["values"] = [c["text"] for c in cells]
        out["rows"] = (cells, "D", "AE") if "quote_daiwa" in p.name else (cells, "B", "E") if "price_face" in p.name else (cells, "B", "H")
    else:
        d = json.loads(p.read_text(encoding="utf-8"))
        if name.startswith("r5_04"):
            q = json.loads((Path("data/input_ladder") / d["page1"]).read_text(encoding="utf-8"))
            pr = json.loads((Path("data/input_ladder") / d["page2"]).read_text(encoding="utf-8"))
            out["values"] = [c["text"] for c in q + pr]
            out["page2"] = [c["text"] for c in pr]
        elif name.startswith("r2_05"):
            out["values"] = [c for t in d["tables"] for row in t for c in row]
            out["ref"] = "\n".join(d["paragraphs"])
        else:
            vals = []
            def walk(x):
                if isinstance(x, dict):
                    for k, v in x.items():
                        if not k.startswith("_") and k not in ("check",):
                            vals.append(k) if isinstance(v, (int, float)) else None
                            walk(v)
                elif isinstance(x, list):
                    for v in x:
                        walk(v)
                elif x is not None and str(x).strip():
                    vals.append(str(x))
            walk(d)
            out["values"] = vals
    return out


def main(run: Path) -> None:
    manifest = {m["file"]: m for m in json.loads(Path("data/input_ladder/manifest.json").read_text(encoding="utf-8"))}
    probe = json.loads((run / "probe.json").read_text(encoding="utf-8"))
    rows = []
    for name, m in manifest.items():
        e = expected_for(name, manifest)
        rec = {"file": name, "level": m["level"], "accepted": probe.get("validate", {}).get(name, {}).get("accepted")}
        for path in ("upload", "chat"):
            info = probe.get(path, {}).get(name, {})
            f = run / path / f"{name}.md"
            if not f.exists():
                rec[path] = {"error": (info.get("error") or "not run")[:80]}
                continue
            text = f.read_text(encoding="utf-8")
            s = {"chars": len(text), "seconds": info.get("seconds"), "pages": info.get("pages")}
            if "ref" in e:
                s["cer"] = cer(e["ref"], text)
            if "values" in e:
                s["cells"], s["money"] = found(e["values"], text)
            if "rows" in e:
                s["rows"] = rows_kept(*e["rows"], text)
            if "page2" in e:
                s["page2_cells"] = found(e["page2"], text)[0]
            rec[path] = s
        rows.append(rec)
    (run / "score.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in rows:
        line = f"{r['file']:38} {r['level']} acc={str(r['accepted'])[0] if r['accepted'] is not None else '-'}"
        for path in ("upload", "chat"):
            s = r[path]
            line += f" | {path}: " + (s["error"] if "error" in s else " ".join(f"{k}={v}" for k, v in s.items() if v is not None))
        print(line)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "out/localai_test"))
