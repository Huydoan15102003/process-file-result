"""D7: what goes wrong in an OCR reading of a scanned page, and what the arithmetic checks catch of it.

    analyse_page(text, cells, words) -> dict      text: final.txt (what LocalAI keeps for the page)
                                                   cells: the answer's cells printed on that page, each
                                                          {"text", "n" (NFKC, no spaces), "type": "text" | "number" | ...,
                                                           "table_id" (None outside tables), "pages"}
    .venv/bin/python -m bench.analyze_d7_ocr       -> out/d7/analysis.json, tables on stdout (the pages of
                                                      out/d7/picks.json, both models, every scan level)

Pages of files with a sheet wider than the paper are left out, as in D6 (bench.eval_d6_tools.cut_by_columns).
Character errors, on the answer's cells the reading does not hold exactly:
  numbers (3 digits or more) compared on their digits with the number tokens of the reading that are no other
  answer number of the page (a right number elsewhere is not taken as the misread one):
    format         the same digits, written otherwise (separator, currency mark, sign)
    digit_swap     as many digits, 1 or 2 of them different (the pairs are kept: 8 -> 6 ...)
    digit_count    one digit more or less
    not_read       nothing that close
  texts (2 characters or more), searched in the reading without spaces:
    char_swap      (texts of 4 characters or more) a stretch of the reading as long as the text, at most a quarter
                   of its characters different, each a letter on both sides; kanji_swap when a CJK ideograph is
                   among them, chinese when a character read is in no Japanese encoding (Shift_JIS-2004); the pairs
                   are kept
    part_read      half of the text or more found in one piece (3-character texts: 2 of them)
    not_read       less
Table structure: the cell, row and column scores and split / merged tables of bench.eval_d6_tools, the HTML tables
and the <img> tags the reading holds.
Checks: ingest.page_checks.check_table on every table of the reading. A table row holds a misread number when one
of its number cells (any length) is no number printed on the page. Such a row is caught by row_math when its own
row fails, by total_sum when a total row of its table fails; a failing check on a row (row_math) or a table
(total_sum) with no misread number is a false alarm. Numbers of 1 or 2 digits are often printed elsewhere on the
page too, so a misread short number can go unseen: the counts are a floor.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

from bench.eval_d6_tools import KEYS, norm, tables
from ingest.page_checks import ROW_MATH_MIN_ROWS, _close, _is_total_label, cell_number, check_table
from ingest.quote_checks import _label_words

ROOT = Path(__file__).resolve().parent.parent
TOKEN = re.compile(r"-?\d[\d,.]*\d|\d")
CJK = re.compile(r"[㐀-鿿豈-﫿]")


def digits(s) -> str:
    return re.sub(r"\D", "", unicodedata.normalize("NFKC", str(s or "")))


def lev(a: str, b: str) -> int:
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]


def number_error(want: str, tokens: list[str]) -> tuple[str, dict]:
    a = digits(want)
    if a in tokens:
        return "format", {}
    best = None
    for b in tokens:
        if abs(len(a) - len(b)) > 1:
            continue
        d = lev(a, b)
        if d <= 2 and d <= max(1, len(a) // 3) and (best is None or d < best[0]):
            best = (d, b)
    if best is None:
        return "not_read", {}
    b = best[1]
    if len(a) == len(b):
        return "digit_swap", {"read": b, "pairs": [f"{x}->{y}" for x, y in zip(a, b) if x != y]}
    return "digit_count", {"read": b}


def _jis(ch: str) -> bool:
    try:
        ch.encode("shift_jis_2004")
        return True
    except UnicodeEncodeError:
        return False


def text_error(want: str, blob: str) -> tuple[str, dict]:
    """A stretch of the reading as long as the text counts as the misread text only for texts of 4 characters or
    more, and only when every changed character is a letter on both sides (a short text matches by chance)."""
    n = len(want)
    best = None
    if n < 4:
        return ("part_read" if any(want[i:i + n - 1] in blob for i in range(2)) and n == 3 else "not_read"), {}
    for i in range(0, max(len(blob) - n + 1, 0)):
        w = blob[i:i + n]
        d = sum(x != y for x, y in zip(want, w))
        if best is None or d < best[0]:
            best = (d, w)
            if d == 1:
                break
    if best and best[0] <= max(1, n // 4):
        diff = [(x, y) for x, y in zip(want, best[1]) if x != y]
        if all(unicodedata.category(x).startswith("L") and unicodedata.category(y).startswith("L") for x, y in diff):
            pairs = [f"{x}->{y}" for x, y in diff]
            if any(not _jis(y) for _, y in diff):  # a character no Japanese encoding has: simplified Chinese
                return "chinese", {"read": best[1], "pairs": pairs}
            kanji = any(CJK.match(x) or CJK.match(y) for x, y in diff)
            return ("kanji_swap" if kanji else "char_swap"), {"read": best[1], "pairs": pairs}
    # the longest piece of the text found as it is
    for k in range(n - 1, 0, -1):
        if k * 2 < n:
            break
        if any(want[i:i + k] in blob for i in range(0, n - k + 1)):
            return "part_read", {}
    return "not_read", {}


def row_math_pattern(rows: list[list], words: list[str]):
    """The (A, B, C) columns check_table takes for row_math, or None (its own choice, repeated)."""
    nums = [[cell_number(c) for c in r] for r in rows]
    total = [any(_is_total_label(c, words) for c in r if isinstance(c, str)) for r in rows]
    triples = Counter()
    for ri, ns in enumerate(nums):
        if total[ri]:
            continue
        idx = [i for i, n in enumerate(ns) if n is not None]
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                for z in range(y + 1, len(idx)):
                    a, b, c = ns[idx[x]], ns[idx[y]], ns[idx[z]]
                    if c != 0 and _close(a * b, c) and not (a == 1 and b == c) and not (b == 1 and a == c):
                        triples[(idx[x], idx[y], idx[z])] += 1
    return next((k for k, n in triples.most_common() if n >= ROW_MATH_MIN_ROWS), None), nums, total


def analyse_page(text: str, cells: list[dict], words: list[str], md_tables) -> dict:
    s = Counter()
    ex: dict[str, list] = {}
    pairs = Counter()
    loose = unicodedata.normalize("NFKC", text)
    blob = norm(text)
    answer_digits = {digits(c["text"]) for c in cells if c.get("type") == "number" and digits(c["text"])}
    tokens = [digits(t) for t in TOKEN.findall(loose)]
    free = [t for t in tokens if t not in answer_digits]  # tokens that are no right number of the page
    for c in cells:
        if c.get("type") == "number" and sum(ch.isdigit() for ch in c["n"]) >= 3:
            s["num"] += 1
            if re.search(r"(?<![\d.,])" + re.escape(c["n"]) + r"(?![\d.,])", loose):
                continue
            kind, d = number_error(c["text"], free if digits(c["text"]) not in tokens else tokens)
            s["num_" + kind] += 1
            pairs.update(d.get("pairs", []))
            ex.setdefault("num_" + kind, []).append({"want": c["text"], **d})
        elif c.get("type") == "text" and len(c["n"]) >= 2:
            s["text"] += 1
            if c["n"] in blob:
                continue
            kind, d = text_error(c["n"], blob)
            s["text_" + kind] += 1
            ex.setdefault("text_" + kind, []).append({"want": c["text"], **d})
    # table structure
    tb = md_tables(text)
    tc = dict.fromkeys(KEYS, 0)
    tables([c for c in cells if len(c["pages"]) == 1], [(ti, ri, ci, norm(v)) for ti, t in enumerate(tb)
                                                     for ri, row in enumerate(t["rows"]) for ci, v in enumerate(row)], tc)
    s.update({k: tc[k] for k in ("tb_tables", "tb_cells", "tb_cells_ok", "tb_split", "tb_merged", "tb_row_pairs",
                                 "tb_row_ok", "tb_col_pairs", "tb_col_ok")})
    s["html_tables"] += len(re.findall(r"<table", text))
    s["img_tags"] += len(re.findall(r"<img", text))
    s["ocr_tables"] += len(tb)
    # checks
    allnum = answer_digits | {digits(c["text"]) for c in cells if cell_number(c["text"]) is not None}
    for ti, t in enumerate(tb):
        rows = t["rows"]
        pattern, nums, total = row_math_pattern(rows, words)
        fails = check_table({"rows": rows}, ti, words)
        rm = {f["row"] for f in fails if f["kind"] == "row_math"}
        ts = {f["row"] for f in fails if f["kind"] == "total_sum"}
        wrong = {ri for ri, r in enumerate(rows) for v in r
                 if cell_number(v) is not None and digits(v) and digits(v) not in allnum}
        if pattern or any(total):
            s["tables_checkable"] += 1
        if pattern:
            s["row_math_rows"] += sum(1 for ri, ns in enumerate(nums) if not total[ri] and max(pattern) < len(ns)
                                      and None not in (ns[pattern[0]], ns[pattern[1]], ns[pattern[2]]))
        s["total_rows"] += sum(total)
        s["wrong_rows"] += len(wrong)
        for ri in wrong:
            if ri in rm:
                s["caught_row_math"] += 1
            elif ts:
                s["caught_total"] += 1
            else:
                s["not_caught"] += 1
                ex.setdefault("not_caught", []).append(" | ".join(map(str, rows[ri]))[:120])
        s["fail_row_math"] += len(rm)
        s["fail_total"] += len(ts)
        s["false_row_math"] += len(rm - wrong)
        s["false_total"] += len(ts) if not wrong else 0
        for f in fails:
            if f["kind"] in ("row_math", "total_sum") and (f["row"] not in wrong if f["kind"] == "row_math" else not wrong):
                ex.setdefault("false_alarm", []).append(" | ".join(map(str, rows[f["row"]]))[:120])
    return {"counts": dict(s), "digit_pairs": dict(pairs), "examples": ex}


def main() -> None:
    from bench.eval_d6_tools import cells as answer_cells, cut_by_columns
    from bench.eval_d7_ocr import MODELS, PICKS, RUNS, md_tables

    picks = json.loads(PICKS.read_text(encoding="utf-8"))["picks"]
    triplets = {t["id"]: t for t in json.loads((ROOT / "data/excel_fake/pdf/index.json").read_text(encoding="utf-8"))["triplets"]}
    words = _label_words("sales")
    out = {}
    for m, name in MODELS.items():
        for lv in ("light", "medium", "heavy"):
            tot, pairs, per = Counter(), Counter(), {}
            for pk in [p for p in picks if p["level"] == lv]:
                f = RUNS / f"d7_{m}_{lv}" / "rag" / pk["name"] / "final.txt"
                if not f.exists():
                    continue
                answer = json.loads((ROOT / triplets[pk["id"]]["native_expected"]).read_text(encoding="utf-8"))
                if cut_by_columns(answer):  # a sheet wider than the paper: its cells are put on the wrong pages (D6)
                    tot["left_out"] += 1
                    continue
                cs = [c for c in answer_cells(answer) if pk["page"] in c["pages"]]
                r = analyse_page(f.read_text(encoding="utf-8"), cs, words, md_tables)
                tot.update(r["counts"])
                pairs.update(r["digit_pairs"])
                per[pk["name"]] = r
                tot["pages"] += 1
            out[f"{m}_{lv}"] = {"model": name, "level": lv, "total": dict(tot), "digit_pairs": dict(pairs), "pages": per}
    (ROOT / "out" / "d7" / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    report(out)


def report(out: dict) -> None:
    g = lambda x, k: x.get(k, 0)
    print("| Model | Mức | Trang | Số (định dạng / nhầm chữ số / thiếu-thừa chữ số / không đọc) | Chữ (chữ Trung / nhầm Hán / nhầm ký tự khác / đọc một phần / không đọc) |")
    print("|---|---|---|---|---|")
    for r in out.values():
        x = r["total"]
        if not x.get("pages"):
            continue
        print(f"| {r['model']} | {r['level']} | {x['pages']} | {g(x,'num') - sum(g(x, 'num_' + k) for k in ('format','digit_swap','digit_count','not_read'))}/{g(x,'num')} đúng "
              f"({g(x,'num_format')} / {g(x,'num_digit_swap')} / {g(x,'num_digit_count')} / {g(x,'num_not_read')}) | "
              f"{g(x,'text') - sum(g(x, 'text_' + k) for k in ('chinese','kanji_swap','char_swap','part_read','not_read'))}/{g(x,'text')} đúng "
              f"({g(x,'text_chinese')} / {g(x,'text_kanji_swap')} / {g(x,'text_char_swap')} / {g(x,'text_part_read')} / {g(x,'text_not_read')}) |")
    print("\n| Model | Mức | Ô bảng khớp | Gộp / tách | Bảng HTML | Thẻ ảnh | Dòng có số sai | Bắt bởi SL×ĐG | Bắt bởi dòng tổng | Không bắt | Báo nhầm |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in out.values():
        x = r["total"]
        if not x.get("pages"):
            continue
        print(f"| {r['model']} | {r['level']} | {g(x,'tb_cells_ok')}/{g(x,'tb_cells')} | {g(x,'tb_merged')} / {g(x,'tb_split')} | "
              f"{g(x,'html_tables')} | {g(x,'img_tags')} | {g(x,'wrong_rows')} | {g(x,'caught_row_math')} | {g(x,'caught_total')} | "
              f"{g(x,'not_caught')} | {g(x,'false_row_math') + g(x,'false_total')} |")
    for r in out.values():
        if r["digit_pairs"]:
            print(r["model"], r["level"], "nhầm chữ số:", dict(Counter(r["digit_pairs"]).most_common(8)))


if __name__ == "__main__":
    main()
