"""Step 2 of the VLM plan: is the quote question in blocks (out/vlm_block/block) better than the current
one (runs 1–2 in out/vlm_test and out/est10, run 3 in out/vlm_block/base)? Dev data only (27 quote
files); dev numbers.

An answer is right when the final amount of each quote (its total, else its subtotal) is exactly the
expected set, and its sums hold (lines → subtotal, subtotal + tax → total) wherever the right
answer's do (one test page does not add up itself).
Expected amounts:
  Estimates   the printed 御見積金額 / 合計 of each part of the page, read from the text layer
              (out/est10/score.json groups, and the monthly 合計 lines)
  test set    the first run's answer, checked right against the truth in out/vlm_test (score.json);
              h03, wrong in every earlier run, from its text layer by hand

Each configuration: right per run, then with the checks of ingest/quote_checks.py (one run; first
passing of two runs; first passing of three runs, flagged when no run passes or passing runs differ).

    .venv/bin/python -m bench.eval_block
"""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from bench.eval_quote_checks import WRONG_TEST, answer, quotes
from ingest.quote_checks import amount, check_quotes, quote_key

ROOT = Path(__file__).resolve().parent.parent
V, E, B = ROOT / "out/vlm_test", ROOT / "out/est10", ROOT / "out/vlm_block"
# final amount of each part of each Estimate page: tax-included 御見積金額 groups, or the monthly 合計 (税抜)
EXPECTED_EST = {"E01": [9988, 160380], "E03": [9988, 500500], "E04": [30780, 510180], "E05": [18546, 34430],
                "E06": [14564, 426580], "E07": [10180, 339680], "E08": [36200, 1112980], "E09": [23700, 1524380],
                "E10": [70100, 2282060]}
EXPECTED_H03 = [1174883]


def finals(qs: list[dict]) -> list[Decimal]:
    return sorted(Decimal(k[0]) for k in quote_key(qs) if k[0] != "None")


def arithmetic_faults(qs: list[dict]) -> set[str]:
    """Which sums of the answer do not hold: lines → subtotal, subtotal + tax → total."""
    out = set()
    for f in check_quotes(qs, "").flags:
        if "lines" in f and "≠ subtotal" in f: out.add("lines")
        if "≠ total" in f or ("total" in f and "≠ subtotal" in f and "lines" not in f): out.add("total")
    return out


def expected() -> dict[str, tuple[list[Decimal], set[str]]]:
    out = {}
    for f in sorted((V / "qwen").glob("*.quotes.json")):
        s = f.name.split(".")[0]
        if s == "h03_photo":
            out[s] = ([Decimal(x) for x in EXPECTED_H03], set())
        else:
            assert (s, 1) not in WRONG_TEST
            ref = quotes(f)
            out[s] = (finals(ref), arithmetic_faults(ref))
    for s, v in EXPECTED_EST.items():
        out[s] = ([Decimal(x) for x in sorted(v)], set())
    return out


def run_files(s: str) -> dict[str, list[Path]]:
    if s.startswith("E"):
        base = [E / "qwen" / f"{s}.img.quotes.json", E / "qwen" / f"{s}.img.quotes.r2.json", B / "base" / f"{s}.r3.json"]
        tr = E / "qwen" / f"{s}.img.transcribe.json"
    else:
        base = [V / "qwen" / f"{s}.quotes.json", V / "qwen2" / f"{s}.quotes.run2.json", B / "base" / f"{s}.r3.json"]
        tr = V / "qwen" / f"{s}.transcribe.json"
    return {"transcript": tr, "base": base, "block": [B / "block" / f"{s}.r{r}.json" for r in (1, 2, 3)]}


def pick(qs_list, oks, transcript):
    """first run passing every check; flagged when none passes or passing runs give different totals"""
    checks = [check_quotes(q, transcript, "sales") for q in qs_list]
    passing = [i for i, c in enumerate(checks) if c.ok]
    if not passing:
        return oks[0], True
    keys = {str(quote_key(qs_list[i])) for i in passing}
    return oks[passing[0]], len(keys) > 1


def main() -> None:
    exp = expected()
    table, rows = {}, []
    for s, (want, allowed) in exp.items():
        fs = run_files(s); tr = answer(fs["transcript"])
        for conf in ("base", "block"):
            avail = [f for f in fs[conf] if f.exists() and "error" not in json.loads(f.read_text(encoding="utf-8"))]
            qs = [quotes(f) for f in avail]
            oks = [finals(q) == want and arithmetic_faults(q) <= allowed for q in qs]
            t = table.setdefault(conf, {"runs": 0, "right": 0, "one_unflagged_wrong": 0, "one_flagged": 0,
                                        "two_right": 0, "two_flag": 0, "two_wrong_unflagged": 0,
                                        "three_right": 0, "three_flag": 0, "three_wrong_unflagged": 0, "files": 0})
            t["runs"] += len(qs); t["right"] += sum(oks); t["files"] += 1
            for q, ok in zip(qs, oks):
                c = check_quotes(q, tr, "sales")
                t["one_flagged"] += not c.ok
                t["one_unflagged_wrong"] += (not ok) and c.ok
            for n, key in ((2, "two"), (3, "three")):
                if len(qs) >= n:
                    ok, flag = pick(qs[:n], oks[:n], tr)
                    t[f"{key}_right"] += ok and not flag
                    t[f"{key}_flag"] += flag
                    t[f"{key}_wrong_unflagged"] += (not ok) and not flag
            rows.append({"file": s, "conf": conf, "right": oks})
        mark = lambda r: "".join(str(int(x)) for x in r["right"]) or "-"
        print(f"{s:46} base {mark(rows[-2]):3}  block {mark(rows[-1]):3}")
    print()
    for conf, t in table.items():
        print(f"{conf:6} runs {t['runs']:3}  right {t['right']:3} ({100 * t['right'] / max(t['runs'], 1):.0f}%)  "
              f"| one run + checks: flagged {t['one_flagged']}, wrong not flagged {t['one_unflagged_wrong']}  "
              f"| 2 runs: right {t['two_right']}/{t['files']}, flag {t['two_flag']}, wrong not flagged {t['two_wrong_unflagged']}  "
              f"| 3 runs: right {t['three_right']}/{t['files']}, flag {t['three_flag']}, wrong not flagged {t['three_wrong_unflagged']}")
    (ROOT / "out/vlm_block/eval.json").write_text(json.dumps({"table": table, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
