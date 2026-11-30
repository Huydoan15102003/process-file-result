"""Checks on a page the vision model read into data (ingest/vlm_pdf.py): the blocks of the page in reading
order, each cut and named by the model (a text, label–value pairs, a table, a list). The aim is to read the file's own data right, so the checks look at the data itself; a
failed check is a flag for a person, never a correction.

  row_math     a table block whose rows mostly hold column A × column B = column C (learnt from the table
               itself, no column names needed): a row where it does not hold
  total_sum    a row labelled as a total (合計, 小計, a domain's own labels): each of its amounts equals
               the sum of the rows above it in that column (since the last total row, or all of them,
               or the total rows above: a grand total, or the last total plus the rows after it). A total
               with only one other total above it and no rows is not a sum of that one: totals side by
               side (one per billing period, say) are not added up
  two_amounts  a table cell of nothing but two or more amounts (written with a currency sign or thousands
               commas): two cells or two rows read as one
  diff         a value one read of the page has and the other does not (compare)
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from decimal import Decimal, InvalidOperation

from ingest.quote_checks import TOLERANCE, _label_words, amount, numbers

# A number written in a cell with a short unit after it: 3 台, 42 ㎡, 1式 → 3, 42, 1.
NUMBER_CELL = re.compile(r"^[¥￥]?\s*-?[0-9][0-9,]*(\.[0-9]+)?\s*\S{0,3}$")
TIME = re.compile(r"[0-9]:[0-5][0-9]")  # 9:30, 123:15: a time or a duration (hours:minutes), not a number of that many units
ROW_MATH_MIN_ROWS = 2  # rows that must hold A × B = C before the table counts as having that pattern
SIMILAR = 0.6  # a value of the other read this alike is taken as its reading of the same cell (half the letters plus some)
# An amount as written in a cell: with a currency sign, or with thousands commas (a bare 3 or 10ch is not one).
AMOUNT = re.compile(r"[¥￥$€]\s*-?[0-9][0-9,]*(?:\.[0-9]+)?|(?<![0-9,.])-?[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?(?![0-9])")


def _norm(t) -> str:
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(t if t is not None else "")))


def _key(t) -> str:
    """What two reads must agree on in a cell: its letters and digits; brackets, punctuation, spaces and
    line breaks are how it was written out, not what was read."""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", str(t if t is not None else ""))).casefold()


def cell_number(v) -> Decimal | None:
    a = amount(v)
    if a is not None:
        return a
    s = unicodedata.normalize("NFKC", str(v or "")).strip()
    if NUMBER_CELL.match(s) and not TIME.search(s):
        try:
            return Decimal(re.match(r"^[¥]?\s*(-?[0-9][0-9,]*(?:\.[0-9]+)?)", s).group(1).replace(",", ""))
        except (InvalidOperation, AttributeError):
            return None
    return None


def _is_total_label(cell: str, words: list[str]) -> bool:
    c = _norm(cell).casefold()
    if not c or cell_number(cell) is not None:
        return False
    # the label itself, or a label made of more words around it (部品 小計, 合計(税込))
    return any(c == w or (len(w) >= 2 and (c.startswith(w) or c.endswith(w))) or c.startswith(w + "(") for w in words)


def _close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= TOLERANCE


def check_table(t: dict, ti: int, words: list[str]) -> list[dict]:
    rows = [r if isinstance(r, list) else [] for r in t.get("rows") or []]
    nums = [[cell_number(c) for c in r] for r in rows]
    out = []
    total_row = [any(_is_total_label(c, words) for c in r if isinstance(c, str)) for r in rows]
    # row_math: the triple (A, B, C) most rows of this table satisfy
    triples = Counter()
    for ri, ns in enumerate(nums):
        if total_row[ri]:
            continue
        idx = [i for i, n in enumerate(ns) if n is not None]
        for x in range(len(idx)):
            for y in range(x + 1, len(idx)):
                for z in range(y + 1, len(idx)):
                    a, b, c = ns[idx[x]], ns[idx[y]], ns[idx[z]]
                    # 1 × c = c says nothing about which columns multiply, so it does not count
                    if c != 0 and _close(a * b, c) and not (a == 1 and b == c) and not (b == 1 and a == c):
                        triples[(idx[x], idx[y], idx[z])] += 1
    pattern = next((k for k, n in triples.most_common() if n >= ROW_MATH_MIN_ROWS), None)
    if pattern:
        i, j, k = pattern
        for ri, ns in enumerate(nums):
            if total_row[ri] or max(i, j, k) >= len(ns) or None in (ns[i], ns[j], ns[k]):
                continue
            if not _close(ns[i] * ns[j], ns[k]):
                out.append({"kind": "row_math", "block": ti, "row": ri, "cols": [i, j, k],
                            "a": str(ns[i]), "b": str(ns[j]), "c": str(ns[k])})
    # total_sum: a total row equals the rows above it in each of its amount columns
    last_total = -1
    totals_above: dict[int, list[Decimal]] = {}
    for ri, r in enumerate(rows):
        if not total_row[ri]:
            continue
        label_at = next(ci for ci, c in enumerate(r) if isinstance(c, str) and _is_total_label(c, words))
        for ci in range(label_at + 1, len(r)):
            v = nums[ri][ci]
            if v is None:
                continue
            col = [nums[x][ci] for x in range(len(rows)) if x < ri and not total_row[x] and ci < len(nums[x]) and nums[x][ci] is not None]
            since = [nums[x][ci] for x in range(last_total + 1, ri) if not total_row[x] and ci < len(nums[x]) and nums[x][ci] is not None]
            subs = totals_above.get(ci, [])
            if not col and len(subs) < 2:  # nothing above to add up: the first total of a summary table, or totals side by side
                totals_above.setdefault(ci, []).append(v)
                continue
            sums = [sum(col, Decimal(0)), sum(since, Decimal(0))] + ([sum(subs, Decimal(0))] if len(subs) >= 2 else [])
            if subs:  # the total above and the rows after it (小計, then 消費税: 合計)
                sums.append(subs[-1] + sum(since, Decimal(0)))
            # the read may set a total one column off: the same sum in another column is a layout slip, not a wrong amount
            width = max((len(x) for x in nums), default=0)
            other_cols = [sum((nums[x][c] for x in range(last_total + 1, ri) if not total_row[x] and c < len(nums[x]) and nums[x][c] is not None), Decimal(0))
                          for c in range(width) if c != ci]
            if not any(_close(v, s) for s in sums + other_cols):
                out.append({"kind": "total_sum", "block": ti, "row": ri, "col": ci, "printed": str(v),
                            "sum": str(sum(since, Decimal(0)) if since else sum(col, Decimal(0)))})
            totals_above.setdefault(ci, []).append(v)
        last_total = ri
    # two_amounts: a cell with two or more amounts in it
    for ri, r in enumerate(rows):
        for ci, c in enumerate(r):
            c = unicodedata.normalize("NFKC", c) if isinstance(c, str) else ""
            found = AMOUNT.findall(c)
            # only a cell of nothing but amounts: a note that names several prices in a sentence is not two cells
            if len(found) >= 2 and not re.search(r"[^\W\d_]", AMOUNT.sub("", c)):
                out.append({"kind": "two_amounts", "block": ti, "row": ri, "col": ci, "values": found})
    return out


def check_page(data: dict, domain: str | None = "sales") -> list[dict]:
    words = _label_words(domain)
    out = []
    for bi, b in enumerate(data.get("blocks") or []):
        if b.get("rows"):
            out += check_table(b, bi, words)
    return out


def values(d: dict) -> list[tuple[dict, str, bool]]:
    """(where, value, free) of everything read on the page, in reading order. where = {block, part, row,
    col}; part = title | text | items | pairs (col 0 label, 1 value) | header | rows. free: running text
    (a title, a text, a list item), which another read may split or join differently."""
    out = []
    for bi, b in enumerate(d.get("blocks") or []):
        if _norm(b.get("title")):
            out.append(({"block": bi, "part": "title"}, b["title"], True))
        if _norm(b.get("text")):
            out.append(({"block": bi, "part": "text"}, b["text"], True))
        for i, x in enumerate(b.get("items") or []):
            if _norm(x):
                out.append(({"block": bi, "part": "items", "row": i}, x, True))
        for i, pr in enumerate(b.get("pairs") or []):
            for c, k in enumerate(("label", "value")):
                if _norm(pr.get(k)):
                    out.append(({"block": bi, "part": "pairs", "row": i, "col": c}, pr[k], False))
        for part in ("header", "rows"):
            for ri, r in enumerate(b.get(part) or []):
                for ci, c in enumerate(r):
                    if _norm(c):
                        out.append(({"block": bi, "part": part, "row": ri, "col": ci}, c, False))
    return out


def _page_numbers(d: dict) -> Counter:
    """Every amount on the page (absolute values; signs are the row checks')."""
    out = Counter()
    for _, v, free in values(d):
        n = None if free else cell_number(v)
        if n is not None:
            out[abs(n)] += 1
        else:
            out.update(numbers(v))
    return out


def _covered(xs: list[str], ys: list[str]) -> tuple[list[bool], list[bool]]:
    """Which values of xs and of ys the other read has in the same order, however it cut them: the letters
    and digits of each read joined in reading order and lined up; a value is covered when all its letters
    line up with the other's (a label and its value read as one cell, a text cut in two, still line up)."""
    jx, jy = "".join(xs), "".join(ys)
    cx, cy = [None] * len(jx), [None] * len(jy)  # where each letter lines up in the other read
    for m in SequenceMatcher(None, jx, jy, autojunk=False).get_matching_blocks():
        cx[m.a:m.a + m.size] = range(m.b, m.b + m.size)
        cy[m.b:m.b + m.size] = range(m.a, m.a + m.size)
    def per_value(keys, c, other):
        out, at = [], 0
        for k in keys:
            pos = c[at:at + len(k)]
            # every letter lines up, next to each other: letters the other read has in between are a difference
            out.append(None not in pos and all(q == p + 1 for p, q in zip(pos, pos[1:])))
            at += len(k)
        # a group of values the other read put elsewhere on the page (blocks in another order): two or more
        # values in a row not lined up, found together, in this order, in the other read
        i = 0
        while i < len(out):
            j = i
            while j < len(out) and not out[j]:
                j += 1
            if j - i >= 2 and "".join(keys[i:j]) in other:
                out[i:j] = [True] * (j - i)
            i = j + 1
        return out
    return per_value(xs, cx, jy), per_value(ys, cy, jx)


def compare(a: dict, b: dict) -> list[dict]:
    """Where two reads of the same page differ in what they read, not in how they laid it out. How the page
    is cut into blocks, and what kind each block is, is the reader's choice: a value the other read has
    anywhere on the page, or in the same order however cut, is not a difference.

      diff            a value of read a that read b does not have; b = the value read b has in its place
                      (its most alike leftover value), else None
      only_other      values read b has that read a does not
      numbers_differ  amounts on the page that only one read has
    """
    va, vb = [x for x in values(a) if _key(x[1])], [x for x in values(b) if _key(x[1])]
    ka, kb = [_key(v) for _, v, _ in va], [_key(v) for _, v, _ in vb]
    in_a, in_b = _covered(ka, kb)
    have_a, have_b = set(ka), set(kb)
    out = [{"kind": "diff", **where, "a": v, "b": None}
           for (where, v, _), k, ok in zip(va, ka, in_a) if not ok and k not in have_b]
    extra = [v for (_, v, _), k, ok in zip(vb, kb, in_b) if not ok and k not in have_a]
    # what read b wrote in place of a differing value: the most alike of its leftover values
    for d in out:
        best = max(extra, key=lambda v: SequenceMatcher(None, _key(d["a"]), _key(v)).ratio(), default=None)
        if best is not None and SequenceMatcher(None, _key(d["a"]), _key(best)).ratio() >= SIMILAR:
            d["b"] = best
            extra.remove(best)
    if extra:
        out.append({"kind": "only_other", "values": extra[:20]})
    na, nb = _page_numbers(a), _page_numbers(b)
    if na != nb:
        out.append({"kind": "numbers_differ", "only_a": [str(x) for x in sorted((na - nb).elements())][:20],
                    "only_b": [str(x) for x in sorted((nb - na).elements())][:20]})
    return out
