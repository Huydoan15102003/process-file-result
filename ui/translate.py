"""Vietnamese for what a person reads about a company's Excel files: sheet and table names, column
headers, rules, notes, texts on the sheets, then cell texts until the budget is used. Display only:
nothing here feeds the store.

    python -m ui.translate <run folder>   ->  <run folder>/translation.json  {original: vietnamese}
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import llm

CODE = re.compile(r"[\W\d_]*|[A-Za-z0-9_.\-/#]+")  # no letters, or one code-like token (NCP-01): nothing to translate

BATCH_CHARS = 3000  # one call per ~3000 characters
CELL_CHARS = 30000  # cell texts after the structure, most repeated first, up to this many characters
SYSTEM = (
    "You translate a sales quotation tool's texts into Vietnamese for a Vietnamese salesperson who reads no Japanese "
    "or English. Translate each text faithfully and plainly; keep numbers, amounts, dates, product codes, cell "
    "addresses and company or product names exactly as written (a Japanese company name may get a reading in "
    "brackets). Do not add, judge or summarise. Answer with one item per input id."
)


def texts(run: Path) -> list[str]:
    st = json.loads((run / "store.m3.json").read_text(encoding="utf-8"))
    out: list[str] = []
    add = lambda t: out.append(t) if isinstance(t, str) and t.strip() and len(t) < 4000 and not CODE.fullmatch(t.strip()) else None
    cells: dict[str, int] = {}
    for d in st["data"].values():
        for sh in d["sheets"]:
            add(sh["name"])
            for b in sh["blocks"] + sh.get("other_blocks", []):
                add(b.get("what_it_is"))
            for b in sh["blocks"]:
                for c in b["columns"]:
                    add(c.get("header"))
                for r in b["records"]:
                    for v in r["values"].values():
                        if v["norm_type"] == "text" and isinstance(v["raw"], str):
                            cells[v["raw"]] = cells.get(v["raw"], 0) + 1
                        add(v.get("comment"))
            for t in sh.get("texts", []) + sh.get("notes", []):
                add(t["text"])
    for r in st["rules"]:
        add(r["text"])
    used = 0
    for t in sorted(cells, key=lambda t: -cells[t]):
        if used + len(t) > CELL_CHARS:
            break
        before = len(out)
        add(t)
        used += len(t) if len(out) > before else 0
    return list(dict.fromkeys(out))


def translate(items: list[str]) -> dict[str, str]:
    schema = {"type": "object", "properties": {"items": {"type": "array", "items": {
        "type": "object", "properties": {"id": {"type": "integer"}, "vi": {"type": "string"}}, "required": ["id", "vi"]}}},
        "required": ["items"]}
    done: dict[str, str] = {}
    batches: list[list[str]] = [[]]
    for t in items:
        if batches[-1] and sum(map(len, batches[-1])) + len(t) > BATCH_CHARS:
            batches.append([])
        batches[-1].append(t)
    for part in batches:
        user = "\n".join(f"[{k}] {t}" for k, t in enumerate(part))
        answer, _ = llm.chat_json(SYSTEM, user, schema, max_tokens=12000, reasoning="low")
        for it in (answer or {}).get("items", []):
            if 0 <= it["id"] < len(part) and it["vi"].strip():
                done[part[it["id"]]] = it["vi"].strip()
    return done


def main(args: list[str]) -> None:
    run = Path(args[0])
    out = run / "translation.json"
    have = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    todo = [t for t in texts(run) if t not in have]
    have.update(translate(todo))
    out.write_text(json.dumps(have, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(todo)} texts asked, {len(have)} translated in all")


if __name__ == "__main__":
    main(sys.argv[1:])
