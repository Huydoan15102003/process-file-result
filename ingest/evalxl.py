"""A small Excel formula evaluator in Decimal.

Two uses: values of formula cells that have no saved result (a file written by a program, never opened in Excel;
never used when Excel saved a result), and formulas an LLM writes to answer a question about a workbook
(agent/excel_qa.py), so that the number comes from code. Excel's own rules are followed where they are known:
criteria strings ("<>x", ">=5", wildcards * and ?), text compared without case, VLOOKUP approximate by default.
A function or form it does not know raises Unsupported; no guess is made.
"""

import datetime as dt
import math
import re
from decimal import ROUND_DOWN, ROUND_HALF_UP, ROUND_UP, Decimal, InvalidOperation

from openpyxl.formula.tokenizer import Token, Tokenizer
from openpyxl.utils import range_boundaries


class Unsupported(Exception):
    pass


EPOCH = dt.datetime(1899, 12, 30)  # Excel's day 0 (serial 1 = 1900-01-01, counting its 1900-02-29)


def _serial(v) -> Decimal:
    """A date or datetime as Excel's serial number."""
    if not isinstance(v, dt.datetime):
        v = dt.datetime(v.year, v.month, v.day)
    d = v - EPOCH
    days = d.days if d.days > 60 else d.days - 1  # before 1900-03-01 Excel counts its false 1900-02-29
    return Decimal(days) + (Decimal(d.seconds) / 86400 if d.seconds else 0)


def _num(v):
    if v is None or v == "":
        return Decimal(0)
    if isinstance(v, bool):
        return Decimal(int(v))
    if isinstance(v, (dt.date, dt.datetime)):
        return _serial(v)
    if isinstance(v, Decimal):
        return v
    if isinstance(v, (int, float)):
        return Decimal(str(v)) if isinstance(v, int) else Decimal(format(v, ".15g"))
    try:
        return Decimal(str(v))
    except InvalidOperation:
        raise Unsupported(f"not a number: {v!r}")


def _round(mode):
    def f(x, n=Decimal(0)):
        q = Decimal(1).scaleb(-int(_num(n)))
        return _num(x).quantize(q, rounding=mode)
    return f


def _flat(args):
    for a in args:
        if isinstance(a, list):
            yield from (x for x in a if isinstance(x, Decimal))
        elif a is not None and a != "":
            yield _num(a)


class Grid(list):
    """A range of cells: its values row by row, with its shape."""

    def __init__(self, values, rows, cols):
        super().__init__(values)
        self.rows, self.cols = rows, cols

    def at(self, r, c):  # 1-based
        if not (1 <= r <= self.rows and 1 <= c <= self.cols):
            raise Unsupported("index out of range")
        return self[(r - 1) * self.cols + (c - 1)]


def _grid(x):
    return x if isinstance(x, Grid) else Grid([x], 1, 1)


def _is_number(v):
    return isinstance(v, (Decimal, int, float)) and not isinstance(v, bool)


def _date_text(t):
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", t.strip())
    return dt.datetime(int(m[1]), int(m[2]), int(m[3])) if m else None


def _criterion(c):
    """Excel's criteria (COUNTIF, SUMIFS, ...): a value, or a text such as ">=5", "<>done", "abc*", "" (blank)."""
    if _is_number(c) or isinstance(c, (bool, dt.date)):
        target = _num(c)
        return lambda v: (_is_number(v) or isinstance(v, dt.date)) and _num(v) == target
    text = "" if c is None else str(c)
    m = re.match(r"(<=|>=|<>|<|>|=)?(.*)", text, re.S)
    op, rest = m.group(1) or "=", m.group(2)
    num = None
    try:
        num = Decimal(rest.replace(",", "")) if rest.strip() else None
    except InvalidOperation:
        d = _date_text(rest)
        num = _serial(d) if d else None
    if num is not None:
        def numeric(v):
            if not (_is_number(v) or isinstance(v, dt.date)):
                return op == "<>"
            a = _num(v)
            return {"=": a == num, "<>": a != num, "<": a < num, ">": a > num, "<=": a <= num, ">=": a >= num}[op]
        return numeric
    if op in ("=", "<>"):
        if rest == "":
            blank = lambda v: v is None or v == ""
            return blank if op == "=" else (lambda v: not blank(v))
        pat = _wildcard(rest)
        eq = lambda v: isinstance(v, str) and bool(pat.fullmatch(v))
        return eq if op == "=" else (lambda v: not eq(v))
    return lambda v: isinstance(v, str) and {"<": v.casefold() < rest.casefold(), ">": v.casefold() > rest.casefold(),
                                              "<=": v.casefold() <= rest.casefold(), ">=": v.casefold() >= rest.casefold()}[op]


def _wildcard(text):
    """Excel's text pattern: * any run, ? one character, ~ escapes the next; case is ignored."""
    out, i = [], 0
    while i < len(text):
        ch = text[i]
        if ch == "~" and i + 1 < len(text):
            out.append(re.escape(text[i + 1]))
            i += 2
            continue
        out.append(".*" if ch == "*" else "." if ch == "?" else re.escape(ch))
        i += 1
    return re.compile("".join(out), re.I | re.S)


def _ifs(sum_range, pairs):
    """Values of sum_range (or None) on the rows where every (range, criterion) pair holds."""
    if len(pairs) % 2:
        raise Unsupported("criteria come in pairs")
    ranges = [_grid(pairs[k]) for k in range(0, len(pairs), 2)]
    tests = [_criterion(pairs[k + 1]) for k in range(0, len(pairs), 2)]
    n = len(ranges[0])
    if any(len(r) != n for r in ranges) or (sum_range is not None and len(_grid(sum_range)) != n):
        raise Unsupported("ranges of different sizes")
    hit = [i for i in range(n) if all(t(r[i]) for r, t in zip(ranges, tests))]
    return hit if sum_range is None else [_grid(sum_range)[i] for i in hit]


def _nums(vals):
    return [_num(v) for v in vals if _is_number(v)]


def _avg(vals):
    vals = _nums(vals)
    if not vals:
        raise ZeroDivisionError
    return sum(vals, Decimal(0)) / len(vals)


def _match(value, grid, mode=Decimal(1)):
    """1-based position of value in a one-row or one-column range (Excel's MATCH)."""
    vals, mode = list(_grid(grid)), int(_num(mode))
    if mode == 0:
        test = _criterion(value) if isinstance(value, str) else (lambda v: _is_number(v) and _num(v) == _num(value))
        for i, v in enumerate(vals, 1):
            if test(v):
                return Decimal(i)
        raise Unsupported("no match")
    best = None
    for i, v in enumerate(vals, 1):  # sorted data assumed, as Excel does
        if (isinstance(value, str)) != isinstance(v, str) or v is None:
            continue
        a, b = (v.casefold(), value.casefold()) if isinstance(v, str) else (_num(v), _num(value))
        if (mode == 1 and a <= b) or (mode == -1 and a >= b):
            best = i
        else:
            break
    if best is None:
        raise Unsupported("no match")
    return Decimal(best)


def _index(grid, r, c=None):
    g = _grid(grid)
    r = int(_num(r))
    if c is None:
        if g.rows == 1:
            return g.at(1, r)
        if g.cols == 1:
            return g.at(r, 1)
        raise Unsupported("INDEX needs a column")
    return g.at(r, int(_num(c)))


def _vlookup(value, grid, col, approx=True, horizontal=False):
    g = _grid(grid)
    if horizontal:
        keys = [g.at(1, k) for k in range(1, g.cols + 1)]
    else:
        keys = [g.at(k, 1) for k in range(1, g.rows + 1)]
    i = int(_match(value, Grid(keys, 1, len(keys)), Decimal(1) if (approx is True or (not isinstance(approx, bool) and _num(approx) != 0)) else Decimal(0)))
    return g.at(int(_num(col)), i) if horizontal else g.at(i, int(_num(col)))


def _xlookup(value, look, ret, if_not_found=None, mode=Decimal(0), search=Decimal(1)):
    keys, out = _grid(look), _grid(ret)
    if int(_num(mode)) != 0 or abs(int(_num(search))) != 1:
        raise Unsupported("XLOOKUP: only exact match")
    order = range(len(keys)) if int(_num(search)) == 1 else range(len(keys) - 1, -1, -1)
    if isinstance(value, str):
        test = lambda v: isinstance(v, str) and v.casefold() == value.casefold()
    else:
        test = lambda v: (_is_number(v) or isinstance(v, dt.date)) and _num(v) == _num(value)
    for i in order:
        if test(keys[i]):
            if len(out) == len(keys):
                return out[i]
            if keys.cols == 1 and out.rows == keys.rows:  # several return columns: the row's first
                return out.at(i + 1, 1)
            if keys.rows == 1 and out.cols == keys.cols:
                return out.at(1, i + 1)
            raise Unsupported("XLOOKUP: ranges of different sizes")
    if if_not_found is not None:
        return if_not_found
    raise Unsupported("no match")


def _sumproduct(*grids):
    gs = [_grid(g) for g in grids]
    if any(len(g) != len(gs[0]) for g in gs):
        raise Unsupported("ranges of different sizes")
    total = Decimal(0)
    for i in range(len(gs[0])):
        p = Decimal(1)
        for g in gs:
            p *= _num(g[i]) if _is_number(g[i]) or isinstance(g[i], bool) else Decimal(0)
        total += p
    return total


def _date_part(v, part):
    if isinstance(v, (dt.date, dt.datetime)):
        d = v
    else:
        d = EPOCH + dt.timedelta(days=int(_num(v)) + (1 if 0 < _num(v) <= 60 else 0))
    return Decimal(getattr(d, part))


def _date(y, m, d):
    """DATE(y, m, d) with Excel's carry: month 13 is January of the next year, day 0 the last of the month before."""
    return dt.datetime(y + (m - 1) // 12, (m - 1) % 12 + 1, 1) + dt.timedelta(days=d - 1)


def _kth(vals, k, largest):
    vals = sorted(_nums(_grid(vals)), reverse=largest)
    k = int(_num(k))
    if not 1 <= k <= len(vals):
        raise Unsupported("k out of range")
    return vals[k - 1]


def _multiple(x, sig, mode):
    x, sig = _num(x), _num(sig)
    return Decimal(0) if sig == 0 else (x / sig).to_integral_value(rounding=mode) * sig


def _subtotal(k, args):
    vals = list(_flat(args))
    if k == 9:
        return sum(vals, Decimal(0))
    if k == 1 and vals:
        return sum(vals, Decimal(0)) / len(vals)
    if k in (4, 5) and vals:
        return max(vals) if k == 4 else min(vals)
    raise Unsupported(f"SUBTOTAL {k}")


FUNCS = {
    "SUM": lambda *a: sum(_flat(a), Decimal(0)),
    "MIN": lambda *a: min(_flat(a), default=Decimal(0)),
    "MAX": lambda *a: max(_flat(a), default=Decimal(0)),
    "ABS": lambda x: abs(_num(x)),
    "INT": lambda x: _num(x).to_integral_value(rounding="ROUND_FLOOR"),
    "ROUND": _round(ROUND_HALF_UP),
    "ROUNDDOWN": _round(ROUND_DOWN),
    "ROUNDUP": _round(ROUND_UP),
    "CEILING": lambda x, sig=Decimal(1): _multiple(x, sig, "ROUND_CEILING"),
    "FLOOR": lambda x, sig=Decimal(1): _multiple(x, sig, "ROUND_FLOOR"),
    "MROUND": lambda x, sig: _multiple(x, sig, ROUND_HALF_UP),
    "SUBTOTAL": lambda k, *a: _subtotal(int(_num(k)) % 100, a),
    "PRODUCT": lambda *a: math.prod(_flat(a), start=Decimal(1)),
    "MOD": lambda x, y: _num(x) - _num(y) * (_num(x) / _num(y)).to_integral_value(rounding="ROUND_FLOOR"),
    "AVERAGE": lambda *a: _avg([v for x in a for v in _grid(x)]),
    "MEDIAN": lambda *a: (lambda v: (v[len(v) // 2] + v[(len(v) - 1) // 2]) / 2)(sorted(_nums([v for x in a for v in _grid(x)]))),
    "COUNT": lambda *a: Decimal(sum(1 for x in a for v in _grid(x) if _is_number(v) or isinstance(v, dt.date))),
    "COUNTA": lambda *a: Decimal(sum(1 for x in a for v in _grid(x) if v is not None and v != "")),
    "COUNTBLANK": lambda g: Decimal(sum(1 for v in _grid(g) if v is None or v == "")),
    "COUNTIF": lambda g, c: Decimal(len(_ifs(None, [g, c]))),
    "COUNTIFS": lambda *p: Decimal(len(_ifs(None, list(p)))),
    "SUMIF": lambda g, c, s=None: sum(_nums(_ifs(s if s is not None else g, [g, c])), Decimal(0)),
    "SUMIFS": lambda s, *p: sum(_nums(_ifs(s, list(p))), Decimal(0)),
    "AVERAGEIF": lambda g, c, s=None: _avg(_ifs(s if s is not None else g, [g, c])),
    "AVERAGEIFS": lambda s, *p: _avg(_ifs(s, list(p))),
    "MAXIFS": lambda s, *p: max(_nums(_ifs(s, list(p))), default=Decimal(0)),
    "MINIFS": lambda s, *p: min(_nums(_ifs(s, list(p))), default=Decimal(0)),
    "LARGE": lambda g, k: _kth(g, k, True),
    "SMALL": lambda g, k: _kth(g, k, False),
    "SUMPRODUCT": _sumproduct,
    "AND": lambda *a: all(bool(_num(v)) if not isinstance(v, bool) else v for x in a for v in _grid(x) if v is not None),
    "OR": lambda *a: any(bool(_num(v)) if not isinstance(v, bool) else v for x in a for v in _grid(x) if v is not None),
    "NOT": lambda x: not (x if isinstance(x, bool) else bool(_num(x))),
    "MATCH": _match,
    "INDEX": _index,
    "VLOOKUP": lambda v, g, c, a=True: _vlookup(v, g, c, a),
    "HLOOKUP": lambda v, g, r, a=True: _vlookup(v, g, r, a, horizontal=True),
    "XLOOKUP": _xlookup,
    "DATE": lambda y, m, d: _date(int(_num(y)), int(_num(m)), int(_num(d))),
    "YEAR": lambda v: _date_part(v, "year"),
    "MONTH": lambda v: _date_part(v, "month"),
    "DAY": lambda v: _date_part(v, "day"),
    "LEN": lambda t: Decimal(len("" if t is None else str(t))),
    "TRIM": lambda t: re.sub(" +", " ", str(t or "")).strip(),
    "UPPER": lambda t: str(t or "").upper(),
    "LOWER": lambda t: str(t or "").lower(),
    "LEFT": lambda t, n=Decimal(1): str(t or "")[: int(_num(n))],
    "RIGHT": lambda t, n=Decimal(1): str(t or "")[-int(_num(n)):] if int(_num(n)) else "",
    "MID": lambda t, a, n: str(t or "")[int(_num(a)) - 1: int(_num(a)) - 1 + int(_num(n))],
    "VALUE": lambda t: _num(str(t).replace(",", "")) if isinstance(t, str) else _num(t),
}


class Book:
    """values[sheet][(r, c)] -> saved value; formulas[sheet][(r, c)] -> '=...'."""

    def __init__(self, values, formulas):
        self.values, self.formulas, self.computed = values, formulas, {}

    def extent(self, sheet):
        """Last used row and column of a sheet: where a whole-column (B:B) or whole-row (3:3) range ends."""
        keys = list(self.values.get(sheet, {})) + list(self.formulas.get(sheet, {}))
        return (max((r for r, _ in keys), default=1), max((c for _, c in keys), default=1))

    def evaluate(self, sheet, fx):
        """The value of a formula written against this book, as if typed in a cell of `sheet`. Raises Unsupported."""
        if not fx.startswith("="):
            fx = "=" + fx
        return _Parser(self, sheet, fx, 1).run()

    def value(self, sheet, rc, depth=0):
        if (sheet, rc) in self.computed:
            return self.computed[(sheet, rc)]
        v = self.values.get(sheet, {}).get(rc)
        fx = self.formulas.get(sheet, {}).get(rc)
        if v is not None or not (isinstance(fx, str) and fx.startswith("=")):
            return v
        if depth > 50:
            raise Unsupported("too deep")
        self.computed[(sheet, rc)] = None
        try:
            out = _Parser(self, sheet, fx, depth + 1).run()
        except (Unsupported, InvalidOperation, ZeroDivisionError, IndexError):
            out = None
        if isinstance(out, list):
            out = None
        self.computed[(sheet, rc)] = out
        return out


class _Parser:
    def __init__(self, book, sheet, fx, depth):
        self.book, self.sheet, self.depth = book, sheet, depth
        self.toks = [t for t in Tokenizer(fx).items if t.type != Token.WSPACE]
        self.i = 0
        self.in_subtotal = 0  # SUBTOTAL skips the SUBTOTAL cells inside its ranges, as Excel does

    def run(self):
        v = self.expr()
        if self.i != len(self.toks):
            raise Unsupported("trailing tokens")
        return v

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else None

    def take(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def is_op(self, *ops):
        t = self.peek()
        return t is not None and t.type == Token.OP_IN and t.value in ops

    def expr(self):  # comparison
        a = self.concat()
        while self.is_op("=", "<>", "<", ">", "<=", ">="):
            op, b = self.take().value, self.concat()
            a = self.compare(op, a, b)
        return a

    def compare(self, op, a, b):
        if isinstance(a, str) or isinstance(b, str) or a is None or b is None:
            a, b = ("" if a is None else str(a)), ("" if b is None else str(b))
        else:
            a, b = _num(a), _num(b)
        return {"=": a == b, "<>": a != b, "<": a < b, ">": a > b, "<=": a <= b, ">=": a >= b}[op]

    def concat(self):
        a = self.add()
        while self.is_op("&"):
            self.take()
            b = self.add()
            a = ("" if a is None else str(a)) + ("" if b is None else str(b))
        return a

    def add(self):
        a = self.mul()
        while self.is_op("+", "-"):
            op, b = self.take().value, self.mul()
            a = _num(a) + _num(b) if op == "+" else _num(a) - _num(b)
        return a

    def mul(self):
        a = self.power()
        while self.is_op("*", "/"):
            op, b = self.take().value, self.power()
            a = _num(a) * _num(b) if op == "*" else _num(a) / _num(b)
        return a

    def power(self):
        a = self.unary()
        while self.is_op("^"):
            self.take()
            a = _num(a) ** int(_num(self.unary()))
        return a

    def unary(self):
        t = self.peek()
        if t is not None and t.type == Token.OP_PRE:
            self.take()
            v = self.unary()
            return -_num(v) if t.value == "-" else _num(v)
        v = self.primary()
        t = self.peek()
        if t is not None and t.type == Token.OP_POST and t.value == "%":
            self.take()
            v = _num(v) / 100
        return v

    def primary(self):
        t = self.take()
        if t.type == Token.OPERAND:
            if t.subtype == Token.NUMBER:
                return Decimal(t.value)
            if t.subtype == Token.TEXT:
                return t.value[1:-1].replace('""', '"')
            if t.subtype == Token.LOGICAL:
                return t.value.upper() == "TRUE"
            if t.subtype == Token.RANGE:
                return self.ref(t.value)
            raise Unsupported(t.value)
        if t.type == Token.PAREN and t.subtype == Token.OPEN:
            v = self.expr()
            self.take()
            return v
        if t.type == Token.FUNC and t.subtype == Token.OPEN:
            name = t.value[:-1].upper().replace("_XLFN.", "")
            if name in ("IF", "IFERROR"):
                return self.lazy(name)
            self.in_subtotal += name == "SUBTOTAL"
            args = self.args()
            self.in_subtotal -= name == "SUBTOTAL"
            if name not in FUNCS:
                raise Unsupported(name)
            return FUNCS[name](*args)
        raise Unsupported(t.value)

    def args(self):
        out = []
        if self.peek().type == Token.FUNC and self.peek().subtype == Token.CLOSE:
            self.take()
            return out
        while True:
            out.append(self.expr())
            t = self.take()
            if t.type == Token.FUNC and t.subtype == Token.CLOSE:
                return out
            if t.type != Token.SEP:
                raise Unsupported(t.value)

    def lazy(self, name):
        """IF / IFERROR: every argument is parsed (to move past it), errors only matter for the branch taken."""
        vals = []
        while True:
            start = self.i
            try:
                vals.append(("ok", self.expr()))
            except (Unsupported, InvalidOperation, ZeroDivisionError) as e:
                self.i = start
                self.skip_arg()
                vals.append(("err", e))
            t = self.take()
            if t.type == Token.FUNC and t.subtype == Token.CLOSE:
                break
        get = lambda k: vals[k][1] if vals[k][0] == "ok" else (_ for _ in ()).throw(vals[k][1])
        if name == "IFERROR":
            return vals[0][1] if vals[0][0] == "ok" else get(1)
        cond = get(0)
        if isinstance(cond, str):
            raise Unsupported("text condition")
        k = 1 if (cond if isinstance(cond, bool) else _num(cond) != 0) else 2
        return get(k) if k < len(vals) else False

    def skip_arg(self):
        depth = 0
        while self.i < len(self.toks):
            t = self.toks[self.i]
            opens = (t.type in (Token.FUNC, Token.PAREN)) and t.subtype == Token.OPEN
            closes = (t.type in (Token.FUNC, Token.PAREN)) and t.subtype == Token.CLOSE
            if depth == 0 and (t.type == Token.SEP or closes):
                return
            depth += opens - closes
            self.i += 1

    def ref(self, text):
        sheet = self.sheet
        if "!" in text:
            sheet, text = text.rsplit("!", 1)
            sheet = sheet.strip("'").replace("''", "'")
        try:
            c1, r1, c2, r2 = range_boundaries(text.replace("$", ""))
        except (ValueError, TypeError):
            raise Unsupported(text)
        if sheet not in self.book.values and sheet not in self.book.formulas:
            raise Unsupported(f"sheet {sheet}")
        if None in (c1, r1, c2, r2):  # whole column or whole row: up to the last used row or column
            last_r, last_c = self.book.extent(sheet)
            c1, r1, c2, r2 = c1 or 1, r1 or 1, c2 or last_c, r2 or last_r
        cells = []
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                v = self.book.value(sheet, (r, c), self.depth)
                fx = self.book.formulas.get(sheet, {}).get((r, c))
                if self.in_subtotal and r1 != r2 and isinstance(fx, str) and "SUBTOTAL(" in fx.upper():
                    continue
                if v is None and isinstance(fx, str) and fx.startswith("="):
                    raise Unsupported(f"depends on {sheet}!{r},{c} which has no value")
                cells.append(v)
        if len(cells) == 1:
            v = cells[0]
            return _num(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v
        return Grid([_num(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for v in cells],
                    r2 - r1 + 1, c2 - c1 + 1)
