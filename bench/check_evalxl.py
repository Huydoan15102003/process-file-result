"""Code-only checks of the formula evaluator (ingest/evalxl.py) on made-up cells: Excel's documented behaviour
of each function, not the files of any data set.

    python -m bench.check_evalxl
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal as D

from ingest.evalxl import Book, Unsupported

# A made-up record table: header row, then items (name, kind, qty, price, date, note)
ROWS = [
    ["Name", "Kind", "Qty", "Price", "Date", "Note"],
    ["Alpha", "tool", 3, 1200, dt.datetime(2026, 1, 15), None],
    ["Beta", "part", 10, 80, dt.datetime(2026, 2, 1), "old"],
    ["Gamma", "tool", 1, 5000, dt.datetime(2026, 3, 9), None],
    ["delta", "part", 4, 80.5, dt.datetime(2025, 12, 31), "x*y"],
]
book = Book({"S": {(r + 1, c + 1): v for r, row in enumerate(ROWS) for c, v in enumerate(row) if v is not None}},
            {"S": {(7, 1): "=SUM(C2:C5)"}})


def ev(fx):
    return book.evaluate("S", fx)


CASES = [
    ("=COUNTIF(B2:B5,\"tool\")", D(2)),
    ("=COUNTIF(B:B,\"TOOL\")", D(2)),                       # whole column, case ignored
    ("=COUNTIFS(B2:B5,\"part\",D2:D5,\">80\")", D(1)),
    ("=SUMIF(B2:B5,\"part\",C2:C5)", D(14)),
    ("=SUMIFS(C2:C5,B2:B5,\"<>tool\")", D(14)),
    ("=SUMIF(D2:D5,\">=1000\")", D(6200)),
    ("=COUNTIF(A2:A5,\"?eta\")", D(1)),                     # wildcard
    ("=COUNTIF(A2:A5,\"*a\")", D(4)),
    ("=COUNTIF(F2:F5,\"x~*y\")", D(1)),                     # ~ escapes *
    ("=COUNTIF(F2:F5,\"\")", D(2)),                         # blank
    ("=COUNTIF(E2:E5,\">=2026-02-01\")", D(2)),             # date criterion
    ("=AVERAGEIF(B2:B5,\"part\",D2:D5)", D("80.25")),
    ("=MAXIFS(D2:D5,B2:B5,\"tool\")", D(5000)),
    ("=MINIFS(C2:C5,B2:B5,\"part\")", D(4)),
    ("=AVERAGE(C2:C5)", D("4.5")),
    ("=COUNT(C:C)", D(4)),
    ("=COUNTA(A:A)", D(6)),                                  # A7 holds a formula
    ("=MEDIAN(C2:C5)", D("3.5")),
    ("=LARGE(D2:D5,2)", D(1200)),
    ("=SMALL(D2:D5,1)", D(80)),
    ("=SUMPRODUCT(C2:C5,D2:D5)", D(3600 + 800 + 5000 + 322)),
    ("=INDEX(D2:D5,MATCH(\"Gamma\",A2:A5,0))", D(5000)),
    ("=INDEX(A1:F5,3,4)", D(80)),
    ("=MATCH(\"beta\",A2:A5,0)", D(2)),
    ("=VLOOKUP(\"Gamma\",A2:D5,4,FALSE)", D(5000)),
    ("=VLOOKUP(\"Delta\",A2:D5,3,0)", D(4)),
    ("=XLOOKUP(\"Beta\",A2:A5,D2:D5)", D(80)),
    ("=XLOOKUP(\"Zeta\",A2:A5,D2:D5,\"none\")", "none"),
    ("=XLOOKUP(\"Alpha\",A2:A5,B2:D5)", "tool"),             # several return columns: first one
    ("=SUM(C2:C5)-C3", D(8)),
    ("=ROUND(D5*1.1,0)", D(89)),
    ("=MOD(-7,3)", D(2)),
    ("=YEAR(E3)", D(2026)),
    ("=MONTH(DATE(2026,13,1))", D(1)),
    ("=DAY(DATE(2026,3,0))", D(28)),
    ("=E3-E2", D(17)),
    ("=IF(AND(C2>1,B2=\"tool\"),\"yes\",\"no\")", "yes"),
    ("=IF(OR(C2>5,NOT(B2=\"tool\")),1,0)", D(0)),
    ("=LEFT(A2,3)&RIGHT(A3,2)", "Alpta"),
    ("=MID(A4,2,3)", "amm"),
    ("=LEN(A2)", D(5)),
    ("=VALUE(\"1,200\")+1", D(1201)),
    ("=PRODUCT(C2:C3)", D(30)),
    ("=SUM(C2:C5)", D(18)),
]

UNSUPPORTED = ["=TODAY()", "=VLOOKUP(\"Zeta\",A2:D5,2,FALSE)", "=XLOOKUP(1,A2:A5,B2:B5,,1)", "=FOO(1)"]


def main() -> None:
    bad = []
    for fx, want in CASES:
        try:
            got = ev(fx)
        except Exception as e:  # noqa: BLE001
            got = f"{type(e).__name__}: {e}"
        if got != want:
            bad.append(f"{fx}: got {got!r}, want {want!r}")
    for fx in UNSUPPORTED:
        try:
            got = ev(fx)
            bad.append(f"{fx}: got {got!r}, want Unsupported")
        except Unsupported:
            pass
    print("\n".join(bad) if bad else f"all {len(CASES) + len(UNSUPPORTED)} checks passed")
    if bad:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
