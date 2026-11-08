"""How many wrong quote answers of the vision model the checks of ingest/quote_checks.py catch, on the
outputs already made (no model call). Dev data only: the 23-file PDF test set (out/vlm_test) and the
10 Estimate PDFs (out/est10); numbers here are dev numbers.

Which answers are right comes from scoring against each PDF's text layer: out/est10/quote_verdicts.json
for the Estimates; for the test set, the quote scoring of out/vlm_test (score.json, score_extra.json)
checked by hand: every answer right except h03 (both runs), h06 and h09 (second run).

  one run     each run alone: wrong and not flagged / wrong and flagged / right but flagged
  two runs    keep a run that passes every check (the first if both do); flag when none passes,
              or when both pass but give different totals

    .venv/bin/python -m bench.eval_quote_checks
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ingest.quote_checks import check_quotes, quote_key

ROOT = Path(__file__).resolve().parent.parent
V, E = ROOT / "out/vlm_test", ROOT / "out/est10"
WRONG_TEST = {("h03_photo", 1), ("h03_photo", 2), ("h06_mixed_text_and_scan", 2), ("h09_vertical_kanji_numbers", 2)}


def answer(f: Path) -> str:
    return json.loads(f.read_text(encoding="utf-8")).get("answer") or ""


def quotes(f: Path) -> list[dict]:
    m = re.search(r"\{.*\}", answer(f), re.S)
    try:
        return (json.loads(m.group(0)) if m else {}).get("quotes") or []
    except json.JSONDecodeError:
        return []


def cases():
    """(set, file, transcript, run1 file, run2 file, right1, right2)"""
    for f in sorted((V / "qwen").glob("*.quotes.json")):
        s = f.name.split(".")[0]
        yield ("test", s, answer(V / "qwen" / f"{s}.transcribe.json"), f, V / "qwen2" / f"{s}.quotes.run2.json",
               (s, 1) not in WRONG_TEST, (s, 2) not in WRONG_TEST)
    verdicts = json.loads((E / "quote_verdicts.json").read_text(encoding="utf-8"))
    for s in sorted(verdicts["img.quotes"]):
        yield ("estimate", s, answer(E / "qwen" / f"{s}.img.transcribe.json"), E / "qwen" / f"{s}.img.quotes.json",
               E / "qwen" / f"{s}.img.quotes.r2.json", verdicts["img.quotes"][s] == "OK", verdicts["img.quotes.r2"][s] == "OK")


def main() -> None:
    rows, tally = [], {}

    def add(key: str, right: bool, flagged: bool) -> None:
        t = tally.setdefault(key, {"right": 0, "right_flagged": 0, "wrong_flagged": 0, "wrong_unflagged": 0})
        t["right" if right and not flagged else "right_flagged" if right else "wrong_flagged" if flagged else "wrong_unflagged"] += 1

    for st, s, tr, f1, f2, ok1, ok2 in cases():
        q1, q2 = quotes(f1), quotes(f2)
        c1, c2 = check_quotes(q1, tr, "sales"), check_quotes(q2, tr, "sales")
        for run, (ok, c) in enumerate(((ok1, c1), (ok2, c2)), 1):
            for k in (st, "all"):
                add(f"{k} one run", ok, not c.ok)
        agree = quote_key(q1) == quote_key(q2)
        if c1.ok and c2.ok:
            pick, ok, flagged = 1, ok1, not agree
        elif c1.ok or c2.ok:
            pick = 1 if c1.ok else 2; ok, flagged = (ok1, False) if c1.ok else (ok2, False)
        else:
            pick, ok, flagged = 1, ok1, True
        for k in (st, "all"):
            add(f"{k} two runs", ok, flagged)
        rows.append({"set": st, "file": s, "right": [ok1, ok2], "flags1": c1.flags, "flags2": c2.flags,
                     "agree": agree, "pick": pick, "picked_right": ok, "flagged": flagged})
        print(f"{st:8} {s:42} right {int(ok1)}{int(ok2)}  pass {int(c1.ok)}{int(c2.ok)}  agree {int(agree)}  "
              f"-> run {pick} {'right' if ok else 'WRONG'}{' (flag)' if flagged else ''}")
        for n, c in ((1, c1), (2, c2)):
            for fl in c.flags[:4]:
                print(f"{'':10}run{n}: {fl}")
    print()
    for k, v in sorted(tally.items()):
        n = sum(v.values())
        print(f"{k:22} n={n:3}  right {v['right']:3}  right but flagged {v['right_flagged']:3}  "
              f"wrong flagged {v['wrong_flagged']:3}  WRONG NOT FLAGGED {v['wrong_unflagged']:3}")
    (ROOT / "out/quote_checks_eval.json").write_text(json.dumps({"tally": tally, "rows": rows},
                                                                 ensure_ascii=False, indent=1, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
