"""Checks on the quotes a vision model reads from page images. The model can be wrong without saying
so, and two runs on the same page can differ, so its answer is checked by code; a failed check is a
flag for a person, never a correction.

The quotes answer has the shape {"quotes": [{"title", "lines": [{"name", "qty", "unit", "unit_price",
"amount"}], "subtotal", "discount", "tax", "total"}]}. The transcript is the same model's write-out of
the same pages, asked separately: two answers to two questions, so a number made up in one is not
there in the other.

  arithmetic   qty × unit price = amount; the lines add up to the subtotal (or to it before the
               discount); subtotal (less the discount) + tax = total; the tax matches a rate printed
               on the page
  provenance   every total, tax, subtotal, discount and line amount is a number written on the page
  coverage     every number on a total line of the page (合計, 小計, a domain's own labels) is in the
               answer: a total left out means a block or a quote left out
  agreement    two runs give the same quotes (same totals)
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal, InvalidOperation

from catalog import total_labels
from ingest.excel import BASE_TOTAL_WORDS

# One yen either way: amounts printed after rounding a product or a rate.
TOLERANCE = Decimal(1)
# A rate (16.57%) is not an amount.
NUMBER = re.compile(r"(?<![0-9.])[-−▲△]?\s*[¥￥]?\s*([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)(?:\.[0-9]+)?(?![.0-9])(?!\s*%)")
RATE = re.compile(r"([0-9]{1,2}(?:\.[0-9]+)?)\s*%")
# A tax rate is read only from a line about tax, not from any percentage on the page (a cancellation fee).
TAX_LINE = re.compile(r"税|tax", re.I)
KANJI_DIGIT = {"〇": 0, "零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
KANJI_SMALL = {"十": 10, "百": 100, "千": 1000}
KANJI_BIG = {"万": 10 ** 4, "億": 10 ** 8}
# A kanji numeral written as an amount: 金三万二千円. Bare kanji (一式, 二重) are left alone.
KANJI_AMOUNT = re.compile(r"(金)?([〇零一二三四五六七八九十百千万億]+)(円)")


def _nfkc(t: str) -> str:
    return unicodedata.normalize("NFKC", t or "")


def kanji_number(s: str) -> int | None:
    total, big, num = 0, 0, 0
    for ch in s:
        if ch in KANJI_DIGIT:
            num = KANJI_DIGIT[ch]
        elif ch in KANJI_SMALL:
            big += (num or 1) * KANJI_SMALL[ch]; num = 0
        elif ch in KANJI_BIG:
            total += (big + num) * KANJI_BIG[ch]; big = num = 0
        else:
            return None
    return total + big + num


def _kanji_to_digits(text: str) -> str:
    def rep(m: re.Match) -> str:
        n = kanji_number(m.group(2))
        return f"{m.group(1) or ''}{n}{m.group(3)}" if n is not None else m.group(0)
    return KANJI_AMOUNT.sub(rep, text)


def numbers(text: str) -> list[Decimal]:
    """Amounts written in a text, absolute values (signs are the arithmetic check's business)."""
    out = []
    for m in NUMBER.finditer(_kanji_to_digits(_nfkc(text))):
        try:
            out.append(Decimal(m.group(1).replace(",", "")))
        except InvalidOperation:
            pass
    return out


def amount(v) -> Decimal | None:
    """A number of the answer: 1,234 / ¥1,234 / -500 / 1234.0; None when not a number (一式, 10%)."""
    if v is None or isinstance(v, bool):
        return None
    t = re.sub(r"[,¥￥円\s]", "", _nfkc(str(v))).replace("−", "-").replace("▲", "-").replace("△", "-")
    try:
        return Decimal(t)
    except InvalidOperation:
        return None


def _label_words(domain: str | None) -> list[str]:
    extra = total_labels(domain) if domain else []
    words = [re.sub(r"\s+", "", _nfkc(w)).casefold() for w in BASE_TOTAL_WORDS + extra]
    return sorted({w for w in words if w}, key=len, reverse=True)


def _is_total_label(cell: str, words: list[str]) -> bool:
    c = re.sub(r"\s+", "", _nfkc(cell)).casefold()
    # the label itself (合計, 合計(税込)), or starting with a word of two or more letters (小計 A)
    return any(c == w or (len(w) >= 2 and c.startswith(w)) or (c.startswith(w) and c[len(w):len(w) + 1] in "(（")
               for w in words)


def printed_totals(transcript: str, domain: str | None = None) -> set[Decimal]:
    """Amounts on the total lines of a page. In a table row with a total label, the rightmost amount
    (a table's amount column is its last; numbers left of it are bases, counts, rates). In a line of
    text that starts with a total label, the first amount after it (later ones are dates, notes)."""
    words = _label_words(domain)
    out: set[Decimal] = set()
    for line in _kanji_to_digits(_nfkc(transcript)).splitlines():
        s = line.strip()
        if s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            for i, c in enumerate(cells):
                if _is_total_label(c, words):
                    found = [n for rest in cells[i + 1:] for n in numbers(rest)]
                    out.update(found[-1:])
                    break
        else:
            m = re.match(r"^[#*\s]*([^0-9¥￥]+)", s)
            if m and _is_total_label(m.group(1).strip(), words):
                out.update(numbers(s[m.end():])[:1])
    return {x for x in out if x > 0}


@dataclass
class QuoteCheck:
    flags: list[str] = field(default_factory=list)  # one line per finding, for logs and bench scripts
    items: list[dict] = field(default_factory=list)  # the same findings as data, for a screen to word

    @property
    def ok(self) -> bool:
        return not self.flags

    def add(self, text: str, kind: str, **data) -> None:
        self.flags.append(text)
        self.items.append({"kind": kind, **{k: (str(v) if isinstance(v, Decimal) else v) for k, v in data.items()}})


def _close(a: Decimal, b: Decimal) -> bool:
    return abs(a - b) <= TOLERANCE


def check_quotes(quotes: list[dict], transcript: str, domain: str | None = None) -> QuoteCheck:
    res = QuoteCheck()
    page = set(numbers(transcript))
    rates = {Decimal(r) / 100 for line in _nfkc(transcript).splitlines() if TAX_LINE.search(line)
             for r in RATE.findall(line) if 0 < Decimal(r) < 100}
    seen: set[Decimal] = set()
    runs: set[Decimal] = set()  # sums of consecutive lines: a section's own subtotal printed on the page
    if not quotes:
        res.add("no quote", "no_quote")
    for qi, q in enumerate(quotes):
        lines = q.get("lines") or []
        sub, disc, tax, total = (amount(q.get(k)) for k in ("subtotal", "discount", "tax", "total"))
        amounts = [amount(l.get("amount")) for l in lines]
        for li, (l, a) in enumerate(zip(lines, amounts)):
            qty, price = amount(l.get("qty")), amount(l.get("unit_price"))
            if None not in (qty, price, a) and not _close(qty * price, a):
                res.add(f"q{qi}: qty×price≠amount ({l.get('name')})", "line_math", quote=qi, line=li,
                        qty=qty, unit_price=price, amount=a)
        s = sum((a for a in amounts if a is not None), Decimal(0))
        d = abs(disc) if disc is not None else Decimal(0)
        if sub is not None and lines and not (_close(s, sub) or (d and _close(s - d, sub))):
            res.add(f"q{qi}: lines {s} ≠ subtotal {sub}", "lines_sum", quote=qi, sum=s, subtotal=sub)
        bases = [b for b in {sub, sub - d if sub is not None and d else None} if b is not None]
        if not bases and lines:
            bases = [s]
        if total is not None and bases:
            if tax is not None:
                if not any(_close(b + tax, total) for b in bases):
                    res.add(f"q{qi}: subtotal + tax ≠ total {total}", "total_math", quote=qi, base=bases[0], tax=tax, total=total)
                if rates and not any(_close(tax, (b * r).quantize(Decimal(1), rounding=m)) for b in bases for r in rates
                                     for m in (ROUND_FLOOR, ROUND_HALF_UP, ROUND_CEILING)):
                    res.add(f"q{qi}: tax {tax} matches no printed rate", "tax_rate", quote=qi, tax=tax, base=bases[0],
                            rates=sorted(str(r * 100) for r in rates))
            elif not any(_close(b, total) for b in bases):
                res.add(f"q{qi}: total {total} ≠ subtotal", "total_math", quote=qi, base=bases[0], tax=None, total=total)
        for k, v in (("subtotal", sub), ("discount", disc), ("tax", tax), ("total", total)):
            if v is not None and v != 0 and abs(v) not in page:
                res.add(f"q{qi}: {k} {v} not on the page", "not_on_page", quote=qi, field=k, value=v)
        for li, (l, a) in enumerate(zip(lines, amounts)):
            if a is not None and a != 0 and abs(a) not in page:
                res.add(f"q{qi}: amount {a} not on the page ({l.get('name')})", "not_on_page", quote=qi, field="amount",
                        line=li, value=a)
        seen.update(abs(v) for v in [sub, disc, tax, total, *amounts] if v is not None)
        vals = [a for a in amounts if a is not None]
        for i in range(len(vals)):
            acc = vals[i]
            for j in range(i + 1, len(vals)):
                acc += vals[j]; runs.add(abs(acc))
    for t in sorted(printed_totals(transcript, domain) - seen - runs):
        res.add(f"printed total {t} not in the answer", "missed_total", value=t)
    return res


def quote_key(quotes: list[dict]) -> list[tuple]:
    """What two runs must agree on: each quote's final amount (its total, else its subtotal) and tax,
    in no particular order. A run that also fills a subtotal equal to the total still agrees."""
    key = []
    for q in quotes:
        total, sub = amount(q.get("total")), amount(q.get("subtotal"))
        key.append((str(total if total is not None else sub), str(amount(q.get("tax")))))
    return sorted(key)
