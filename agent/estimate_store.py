"""M4 (E4): a quotation from a customer's request, on the normalized store that M1-M3 wrote.

The LLM does the work of a salesperson: what is asked, which row prices it, which rules apply, and the
quotation itself. Code only finds what the LLM chooses from, checks that every quote and every number has a
source, and computes the LLM's expressions. Code holds no kind of rule: a discount, a minimum fee, rounding
or tax are expressions the LLM writes from the company's rules ("max(5000, floor(0.15 * (L1 + L4)))").

    T4.1 needs     1 call, thinking   what the customer asks for, each item with a quote of the request
    T4.2 pick      1 call per item    which row of a price table prices it, among <=15 that code found
    T4.3 rules     1 call per <=8     for every rule: does it matter for this quotation, and how
    T4.4 compose   1 call, thinking   the quotation: lines and totals as expressions, conditions, questions

Nothing here knows a business or a company. A line that uses a value the store marks out of date (struck,
hidden, expired) is kept and marked 要確認.

    python -m agent.estimate_store <request.txt> <name.m3.json>
        -> out/estimate_store/<request>.json + .txt
"""

from __future__ import annotations

import ast
import email
import email.policy
import hashlib
import json
import operator
import re
import sys
import unicodedata
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal
from pathlib import Path

import llm
from catalog import match_key

OUT = Path("out/estimate_store")
CACHE = OUT / "llm_cache"
CANDIDATES = 15  # records shown to T4.2 for one item (plan §4)
BATCH = 8  # rules per T4.3 call (plan §4)
CONTEXT_CHARS = 4000  # what the store holds about this customer, put into T4.2 and T4.3
TABLE_ROWS = 25  # rows of a rule-like table shown to T4.3 as one rule
CHARGES = ["one_time", "monthly", "yearly", "other"]


# ---- store -------------------------------------------------------------------------------

def norm(t) -> str:
    """For matching only: NFKC, no spaces, case folded."""
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(t))).casefold()


def in_text(quote: str, text: str) -> bool:
    return bool(norm(quote)) and norm(quote) in norm(text)


def numbers(text: str) -> set[Decimal]:
    out = set()
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", unicodedata.normalize("NFKC", text)):
        out.add(Decimal(m.group().replace(",", "")))
    return out


def bigrams(t: str) -> set[str]:
    t = re.sub(r"[^\w]", "", norm(t))
    return {t[i:i + 2] for i in range(len(t) - 1)} or ({t} if t else set())


class Store:
    """The M3 file, indexed: blocks, records, flags by target, rules."""

    def __init__(self, m3: dict):
        self.m3 = m3
        self.blocks, self.records, self.flags, self.flag_ids = {}, {}, {}, {}
        for f, d in m3["data"].items():
            self.flag_ids.update({(f, x["id"]): x for x in d["flags"]})
            for s in d["sheets"]:
                for b in s["blocks"]:
                    self.blocks[f"{f}!{b['id']}"] = (f, s, b)
                    for r in b["records"]:
                        self.records[f"{f}!{b['id']}!r{r['row']}"] = (f, s, b, r)
        for x in m3["flags"]:
            self.flags.setdefault(x["target"], []).append(x)

    def marks(self, rid: str, letter: str | None = None) -> list[str]:
        """Why a record (or one of its values) must not be used as it is."""
        f, s, b, r = self.records[rid]
        out = [x["reason"] for x in self.flags.get(rid, []) if x["level"] == "block"]
        if s["state"] != "visible":
            out.append(f"sheet {s['name']!r} is {s['state']}")
        if r.get("hidden"):
            out.append("row hidden")
        if r.get("struck"):
            out.append("row struck through")
        if letter:
            bid = f"{f}!{b['id']}"
            out += [x["reason"] for x in self.flags.get(f"{bid}!{letter}", []) if x["level"] == "block"]
            v = r["values"].get(letter)
            if v and v["status"] != "certain":
                why = [self.flag_ids[(f, i)]["reason"] for i in v.get("flags", []) if (f, i) in self.flag_ids]
                out.append(f"value {v['status']}" + (f" ({'; '.join(why)})" if why else ""))
        return list(dict.fromkeys(out))

    def row_text(self, rid: str, price: bool = True) -> str:
        """header=value for every value of the record; comments in brackets."""
        f, s, b, r = self.records[rid]
        parts = []
        for c in b["columns"]:
            v = r["values"].get(c["letter"])
            if not v or v.get("raw") in (None, ""):
                continue
            if c.get("role") == "price" and not price:
                continue
            head = (c.get("header") or c["letter"]).replace("\n", "")
            parts.append(f"{head}={v['raw']}" + (f" [comment: {v['comment']}]" if v.get("comment") else ""))
        return "; ".join(parts)

    def where(self, bid: str) -> str:
        f, s, b = self.blocks[bid]
        cap = " ".join(c["text"] for c in b.get("captions", []))
        return f"{f} / {s['name']} / {b.get('what_it_is') or ''}" + (f" / {cap}" if cap else "")


# ---- LLM ---------------------------------------------------------------------------------

def ask(messages: list[dict], schema: dict, think: bool) -> tuple[dict | None, dict]:
    """One call, cached by everything that goes into it."""
    key = hashlib.sha1(json.dumps([llm.MODEL, think, messages, schema], ensure_ascii=False).encode()).hexdigest()
    f = CACHE / f"{key}.json"
    if f.exists():
        d = json.loads(f.read_text(encoding="utf-8"))
        return d["answer"], {**d["meta"], "cached": True}
    answer, meta = llm.chat_json_messages(messages, schema, max_tokens=16000 if think else 3000,
                                          reasoning="high" if think else "low")
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = {k: v for k, v in meta.items() if k != "reasoning"} | {"reasoning_chars": len(meta.get("reasoning") or "")}
    if answer is not None:  # a failed call is asked again next run, not replayed
        f.write_text(json.dumps({"model": llm.MODEL, "answer": answer, "meta": meta}, ensure_ascii=False, indent=1),
                     encoding="utf-8")
    return answer, meta


def ask_checked(system: str, user: str, schema: dict, check, think: bool, trace: list, step: str):
    """Ask; when code finds ERRORs, send them back once. The second answer is kept with what is still wrong."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    answer, meta = ask(messages, schema, think)
    errors = check(answer) if answer is not None else ["ERROR no JSON answer"]
    trace.append({"step": step, "meta": meta, "errors": errors})
    if errors and answer is not None:
        messages += [{"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
                     {"role": "user", "content": "Code found these problems. Answer again, fixing them:\n" + "\n".join(errors)}]
        again, meta = ask(messages, schema, think)
        if again is not None:
            answer = again
            errors = check(answer)
            trace.append({"step": step + " (retry)", "meta": meta, "errors": errors})
    return answer, errors


# ---- T4.1 needs ---------------------------------------------------------------------------

NEEDS_SYSTEM = """You read a customer's request to a company and list what has to be priced on the quotation.
You also see the list of the company's price tables, so you know what kind of things it sells.
- customer: the customer's organisation name exactly as written in the request, without legal form and without
  honorifics (only the distinctive part). "" if the request does not say.
- options: the alternatives to quote. The first one is what the customer asks for. Add another option only when the
  customer asks to compare with something else; an alternative lists all of its items again.
- items: one per thing to price (a product, a service, a fee, a subscription). Include what the request needs but
  says only indirectly (for example the base product that an add-on is for) with implied=true.
  what: short name in the request's words. quote: the words of the request this item comes from, copied exactly.
  qty: the number to price, null when the request does not give it. qty_quote: the words the number comes from,
  copied exactly ("" when qty is null). When the number is a sum of numbers in the request, qty_quote holds them all.
- unclear: what the request leaves open, each with the words it is about (quote, copied exactly).
Do not guess prices or codes."""


def needs_schema() -> dict:
    item = {"type": "object", "properties": {
        "what": {"type": "string"}, "quote": {"type": "string"}, "qty": {"type": ["number", "null"]},
        "qty_quote": {"type": "string"}, "implied": {"type": "boolean"}},
        "required": ["what", "quote", "qty", "qty_quote", "implied"], "additionalProperties": False}
    return {"type": "object", "properties": {
        "customer": {"type": "string"},
        "options": {"type": "array", "items": {"type": "object", "properties": {
            "name": {"type": "string"}, "items": {"type": "array", "items": item}},
            "required": ["name", "items"], "additionalProperties": False}},
        "unclear": {"type": "array", "items": {"type": "object", "properties": {
            "question": {"type": "string"}, "quote": {"type": "string"}},
            "required": ["question", "quote"], "additionalProperties": False}}},
        "required": ["customer", "options", "unclear"], "additionalProperties": False}


def check_needs(a: dict, request: str) -> list[str]:
    out = []
    if a["customer"] and not in_text(a["customer"], request):
        out.append(f"ERROR customer {a['customer']!r} is not written in the request")
    if not a["options"]:
        out.append("ERROR no option")
    for o in a["options"]:
        for it in o["items"]:
            if not in_text(it["quote"], request):
                out.append(f"ERROR item {it['what']!r}: quote {it['quote']!r} is not in the request")
            if it["qty"] is not None:
                found = numbers(it["qty_quote"])
                parts = [x for x in re.split(r"[,、;；/／]", it["qty_quote"]) if x.strip()]
                if not parts or not all(in_text(x, request) for x in parts):
                    out.append(f"ERROR item {it['what']!r}: qty_quote {it['qty_quote']!r} is not in the request")
                elif Decimal(str(it["qty"])) not in found | {sum(found, Decimal(0))}:
                    out.append(f"ERROR item {it['what']!r}: qty {it['qty']} is not a number of qty_quote, nor their sum")
    return out


def catalog(st: Store) -> str:
    """One line per master table."""
    lines = []
    for bid, (f, s, b) in st.blocks.items():
        if b.get("route") != "master":
            continue
        cols = ", ".join(f"{(c.get('header') or c['letter']).replace(chr(10), '')}({c.get('role') or '-'})"
                         for c in b["columns"])
        names = [r["values"][c["letter"]]["raw"] for r in b["records"][:8] for c in b["columns"]
                 if c.get("role") in ("name", "key") and c["letter"] in r["values"]]
        hidden = "" if s["state"] == "visible" else f" [sheet {s['state']}]"
        lines.append(f"- {st.where(bid)}{hidden}: {len(b['records'])} rows; columns {cols}; e.g. {', '.join(map(str, names[:8]))}")
    return "\n".join(lines)


# ---- customer context --------------------------------------------------------------------

def customer_context(st: Store, name: str) -> tuple[str, set[str]]:
    """Records and forms of the store that name the customer, and the files they are in."""
    if not name:
        return "", set()
    key = norm(name)
    rows, files = [], set()
    for rid, (f, s, b, r) in st.records.items():
        if any(key in norm(v.get("raw") or "") for v in r["values"].values()):
            files.add(f)
            if b.get("route") != "form":
                rows.append(f"- [{st.where(f'{f}!{b['id']}')}] {st.row_text(rid)}")
    for f, d in st.m3["data"].items():
        for s in d["sheets"]:
            if any(key in norm(t["text"]) for t in s["texts"]):
                files.add(f)
                for b in s["blocks"]:
                    if b.get("route") in ("record", "form"):
                        rows += [f"- [{st.where(f'{f}!{b['id']}')}] {st.row_text(f'{f}!{b['id']}!r{r['row']}')}"
                                 for r in b["records"]]
                rows += [f"- [{f} / {s['name']}!{t['cell']}] {t['text']}" for t in s["texts"]]
    text = "\n".join(dict.fromkeys(rows))
    return text[:CONTEXT_CHARS], files


# ---- T4.2 pick ----------------------------------------------------------------------------

PICK_SYSTEM = """You choose which row of the company's price tables prices one item of a quotation.
You get the customer's request, what the store knows about this customer, the item, and the candidate rows that code
found. Each candidate lists its price values as choices "cN:L" (row cN, column L). Pick the one price the quotation
should use for this item, or "none" when no candidate is the item. Prices marked with a warning (struck, hidden,
expired, old sheet) are out of date: pick them only if nothing current fits, and say why.
- price: "cN:L" or "none".
- charge: how the price is charged, from the table's headers and captions: one_time, monthly, yearly or other.
- unit: the unit the price is for, as written in the table ("" if not written).
- reason: one sentence. missing: what you would need to know to be sure ("" if nothing)."""


def candidates(st: Store, query: str, key: str = "") -> list[str]:
    """Data records of master tables that share the most character pairs with the query."""
    q = bigrams(query)
    scored = []
    for rid, (f, s, b, r) in st.records.items():
        if b.get("route") != "master" or r["kind"] != "data":
            continue
        own = bigrams(st.row_text(rid, price=False))
        ctx = bigrams(st.where(f"{f}!{b['id']}"))
        score = len(q & own) + 0.5 * len((q & ctx) - own)
        keys = {match_key(v["norm"]) for c in b["columns"] if c.get("role") == "key"
                for v in [r["values"].get(c["letter"])] if v and v.get("norm")}
        if key and match_key(key) in keys:
            score += 1000
        if score > 0:
            scored.append((score, rid))
    scored.sort(key=lambda x: -x[0])
    return [rid for _, rid in scored[:CANDIDATES]]


def price_choices(st: Store, rids: list[str]) -> tuple[str, dict[str, tuple[str, str]]]:
    lines, choices = [], {}
    for i, rid in enumerate(rids, 1):
        f, s, b, r = st.records[rid]
        bad = st.marks(rid)
        lines.append(f"c{i} [{st.where(f'{f}!{b['id']}')}] {st.row_text(rid, price=False)}"
                     + (f"  ⚠ {'; '.join(bad)}" if bad else ""))
        for c in b["columns"]:
            v = r["values"].get(c["letter"])
            if c.get("role") != "price" or not v or v.get("raw") in (None, ""):
                continue
            cid = f"c{i}:{c['letter']}"
            choices[cid] = (rid, c["letter"])
            warn = st.marks(rid, c["letter"])
            lines.append(f"    {cid} {(c.get('header') or c['letter']).replace(chr(10), '')} = {v['raw']}"
                         + (f"  ⚠ {'; '.join(warn)}" if warn else ""))
    return "\n".join(lines), choices


def pick(st: Store, item: dict, request: str, context: str, trace: list) -> dict:
    """The draft line for one item: the row the LLM picked and its unit price (None when out of date)."""
    rids = candidates(st, f"{item['what']} {item['quote']}", item.get("code", ""))
    shown, choices = price_choices(st, rids)
    line = {**item, "record": None, "unit_price": None, "why": [], "charge": "other"}
    if not choices:
        line["why"].append("no candidate row in the price tables")
        return line
    schema = {"type": "object", "properties": {
        "price": {"type": "string", "enum": list(choices) + ["none"]},
        "charge": {"type": "string", "enum": CHARGES}, "unit": {"type": "string"},
        "reason": {"type": "string"}, "missing": {"type": "string"}},
        "required": ["price", "charge", "unit", "reason", "missing"], "additionalProperties": False}
    user = (f"REQUEST:\n{request}\n\nWHAT THE STORE KNOWS ABOUT THIS CUSTOMER:\n{context or '(nothing)'}\n\n"
            f"ITEM: {item['what']} (request says: {item['quote']!r}; qty {item['qty']})\n\nCANDIDATES:\n{shown}")

    def check(a):
        if a["price"] == "none":
            return []
        rid, letter = choices[a["price"]]
        v = st.records[rid][3]["values"][letter]
        errs = []
        if v["norm_type"] != "decimal":
            errs.append(f"ERROR {a['price']} is not a number ({v['raw']!r}); choose a numeric price or none")
        warn = st.marks(rid, letter)
        if warn:
            errs.append(f"ERROR {a['price']} is marked {'; '.join(warn)}; choose a current price, or keep it and say why "
                        "in reason if nothing current fits")
        return errs

    a, errors = ask_checked(PICK_SYSTEM, user, schema, check, False, trace, f"T4.2 {item['what']}")
    if a is None:
        line["why"].append("no answer from the LLM")
        return line
    line.update(charge=a["charge"], unit=a["unit"], pick_reason=a["reason"], missing=a["missing"])
    if a["price"] == "none":
        line["why"].append("no row fits" + (f": {a['missing']}" if a["missing"] else ""))
        return line
    rid, letter = choices[a["price"]]
    f, s, b, r = st.records[rid]
    v = r["values"][letter]
    col = next(c for c in b["columns"] if c["letter"] == letter)
    line.update(record=rid, cell=f"{f}!{s['name']}!{v['cell']}", row=st.row_text(rid),
                price_header=(col.get("header") or letter).replace("\n", ""))
    line["why"] += [e.removeprefix("ERROR ") for e in errors]
    if v["norm_type"] == "decimal" and not st.marks(rid, letter):
        line["unit_price"] = Decimal(v["norm"])
    return line


# ---- T4.3 rules ---------------------------------------------------------------------------

RULES_SYSTEM = """You check the company's rules against a customer's request and the draft lines of its quotation.
For EVERY rule given, say whether it matters for this quotation.
- applies: yes (it changes a line, adds a line, sets a quantity, a discount, a fee, the tax, or something the
  quotation must state or someone must check), no (it is for other customers, other products, other dates, or it
  changes nothing here), need_info (it would apply depending on something nobody has said yet).
- note: for yes and need_info, what it means for this quotation, in one sentence in the language of the request.
- quote: the words of the rule that say this, copied exactly ("" for no).
Out-of-date rows (marked ⚠ expired / not started / struck / hidden) do not apply."""


def rule_pool(st: Store, lines: list[dict], customer_files: set[str]) -> list[dict]:
    """Rules, rule-like tables and forms of the files that hold prices or name the customer; the ones attached
    to the lines' rows and tables first."""
    used_rows = {l["record"] for l in lines if l.get("record")}
    used_blocks = {"!".join(r.split("!")[:2]) for r in used_rows}
    used_files = {r.split("!")[0] for r in used_rows}
    used_cells = set()
    for rid in used_rows:
        f, s, b, r = st.records[rid]
        used_cells |= {f"{f}!{s['name']}!{v['cell']}" for v in r["values"].values()}
    files = {f for f, s, b in st.blocks.values() if b.get("route") == "master"} | customer_files
    pool = []
    for r in st.m3["rules"]:
        if r["file"] not in files:
            continue
        targets = {sc["id"] for sc in r["scopes"]}
        rank = 0 if targets & (used_rows | used_cells) else 1 if targets & used_blocks else 2 if r["file"] in used_files else 3
        pool.append({"rank": rank, "where": f"{r['file']} / {r['sheet']}!{r['cell']}", "text": r["text"]})
    for bid, (f, s, b) in st.blocks.items():
        roles = {c.get("role") for c in b["columns"]}
        if f in files and (b.get("route") == "form" or b.get("route") == "master" and bid not in used_blocks
                           and roles & {"percent", "range", "date"}):
            rows = []
            for r in b["records"][:TABLE_ROWS]:
                rid = f"{bid}!r{r['row']}"
                bad = st.marks(rid)
                rows.append(f"  {st.row_text(rid)}" + (f"  ⚠ {'; '.join(bad)}" if bad else ""))
            pool.append({"rank": 2 if f in used_files else 3, "where": st.where(bid), "text": "\n".join(rows)})
    for f in files:
        for s in st.m3["data"][f]["sheets"]:
            for o in s["other_blocks"]:
                texts = [t["text"] for t in s["texts"] if t.get("block") == o["id"]]
                if o.get("route") == "form" and texts:
                    pool.append({"rank": 2 if f in used_files else 3, "text": " | ".join(texts),
                                 "where": f"{f} / {s['name']} / {o.get('what_it_is') or ''}"})
    pool.sort(key=lambda x: x["rank"])
    for i, p in enumerate(pool, 1):
        p["rid"] = f"R{i}"
    return pool


def draft_text(lines: list[dict]) -> str:
    out = []
    for l in lines:
        price = f"{l['unit_price']} ({l.get('price_header', '')})" if l["unit_price"] is not None else "not found"
        out.append(f"- [{l['option']}] {l['what']}: qty {l['qty']}, unit price {price}, {l['charge']}"
                   + (f"; row: {l['row']}" if l.get("row") else "") + (f"; open: {'; '.join(l['why'])}" if l["why"] else ""))
    return "\n".join(out)


def rules(pool: list[dict], lines: list[dict], request: str, context: str, trace: list) -> list[dict]:
    """Every rule with the LLM's answer for it."""
    one = {"type": "object", "properties": {
        "applies": {"type": "string", "enum": ["yes", "no", "need_info"]},
        "note": {"type": "string"}, "quote": {"type": "string"}},
        "required": ["applies", "note", "quote"], "additionalProperties": False}
    for k in range(0, len(pool), BATCH):
        batch = pool[k:k + BATCH]
        ids = [p["rid"] for p in batch]
        shown = "\n\n".join(f"{p['rid']} ({p['where']}):\n{p['text']}" for p in batch)
        user = (f"REQUEST:\n{request}\n\nWHAT THE STORE KNOWS ABOUT THIS CUSTOMER:\n{context or '(nothing)'}\n\n"
                f"DRAFT LINES:\n{draft_text(lines)}\n\nRULES:\n{shown}")

        def check(a, batch=batch):
            return [f"ERROR {p['rid']}: quote {a[p['rid']]['quote']!r} is not in the rule" for p in batch
                    if a[p["rid"]]["applies"] != "no" and not in_text(a[p["rid"]]["quote"], p["text"])]

        a, errors = ask_checked(RULES_SYSTEM, user, {"type": "object", "properties": {i: one for i in ids},
                                                     "required": ids, "additionalProperties": False},
                                check, True, trace, f"T4.3 {ids[0]}-{ids[-1]}")
        for p in batch:
            p["answer"] = (a or {}).get(p["rid"])
            p["errors"] = [e for e in errors if e.startswith(f"ERROR {p['rid']}:")]
    return pool


# ---- T4.4 compose -------------------------------------------------------------------------

COMPOSE_SYSTEM = """You write the quotation. You get the customer's request, what the store knows about the customer,
the items asked for, the draft lines (the price rows code and you found), the VALUES you may use (numbers read from
the company's tables, each with an id), and the company's rules that apply to this quotation.
Code does the arithmetic: you write each number as an expression and code computes it.
- options: the alternatives (the first is what the customer asked for). groups: parts of an option that are totalled
  separately (for example one-time and monthly charges), each with its own tax.
- lines: what, code (as in the table, "" if none), qty, unit_price, amount. qty, unit_price and amount are
  expressions. amount "" means qty * unit_price. A discount or a fee is a line too (negative amount for a discount).
- Expressions use numbers, + - * / ( ), min(), max(), ceil(), floor(), round(), value ids (V12), and the amounts of
  earlier lines (L1, L2 ...: lines are numbered in the order you write them, across all options and groups).
  Every number must be written in the request, a VALUE, or a rule; a price must be a VALUE id, never a typed price.
- tax of a group: an expression of `subtotal` (the sum of the group's lines), following the company's tax rule.
- summaries of an option: other totals the rules or the request ask for, as expressions of S1, S2 ... (subtotals of
  the groups, numbered in order across all options) and T1, T2 ... (their taxes).
- sources: the value ids and rule ids each line is based on. note: why, in a few words.
- conditions: what the quotation must tell the customer; internal: approvals or checks before sending; each with
  the rule id. questions: what must be asked before sending (to the customer or internal), only what the request and
  the files do not answer. Write texts in the language of the request.
Do not use a VALUE marked ⚠ (out of date) unless nothing else fits, and then say so in a question."""

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}
FUNCS = {"min": min, "max": max,
         "ceil": lambda x: x.to_integral_value(rounding=ROUND_CEILING),
         "floor": lambda x: x.to_integral_value(rounding=ROUND_FLOOR),
         "round": lambda x: x.to_integral_value(rounding=ROUND_HALF_UP)}
FREE = {Decimal(0), Decimal(1), Decimal(100)}  # zero, one and percent need no source


def evaluate(expr: str, env: dict[str, Decimal], allowed: set[Decimal]) -> tuple[Decimal | None, list[str], set[str]]:
    """The value of an expression of numbers, names in env and FUNCS; problems; names used."""
    names: set[str] = set()
    problems: list[str] = []

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            v = Decimal(str(n.value))
            if v not in allowed | FREE and v * 100 not in allowed:  # 0.15 for a written 15%
                problems.append(f"number {n.value} is written nowhere in the request, the values or the rules")
            return v
        if isinstance(n, ast.Name):
            if n.id not in env:
                raise ValueError(f"unknown name {n.id}")
            names.add(n.id)
            return env[n.id]
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            return OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in FUNCS and not n.keywords:
            return FUNCS[n.func.id](*[ev(x) for x in n.args])
        raise ValueError(f"not allowed: {ast.unparse(n)}")

    try:
        return ev(ast.parse(expr.strip(), mode="eval")), problems, names
    except (SyntaxError, ValueError, TypeError, ArithmeticError) as e:
        return None, [f"{expr!r}: {e}"], names


def values_for(st: Store, lines: list[dict], applying: list[dict]) -> tuple[list[dict], dict[str, dict]]:
    """Price values of the draft rows and of the rows whose key an applying rule names."""
    rids = list(dict.fromkeys(l["record"] for l in lines if l.get("record")))
    text = norm(" ".join(p["text"] for p in applying))
    for rid, (f, s, b, r) in st.records.items():
        if b.get("route") == "master" and rid not in rids and any(
                c.get("role") == "key" and len(norm(r["values"].get(c["letter"], {}).get("norm") or "")) >= 3
                and norm(r["values"][c["letter"]]["norm"]) in text for c in b["columns"]):
            rids.append(rid)
    vals = []
    for rid in rids:
        f, s, b, r = st.records[rid]
        for c in b["columns"]:
            v = r["values"].get(c["letter"])
            if c.get("role") in ("price", "percent", "quantity") and v and v["norm_type"] == "decimal":
                vals.append({"id": f"V{len(vals) + 1}", "value": Decimal(v["norm"]), "cell": f"{f}!{s['name']}!{v['cell']}",
                             "header": (c.get("header") or c["letter"]).replace("\n", ""), "row": st.row_text(rid, price=False),
                             "warn": st.marks(rid, c["letter"])})
    return vals, {v["id"]: v for v in vals}


def compose_schema(vids: list[str], rids: list[str]) -> dict:
    line = {"type": "object", "properties": {
        "what": {"type": "string"}, "code": {"type": "string"}, "qty": {"type": "string"},
        "unit_price": {"type": "string"}, "amount": {"type": "string"},
        "sources": {"type": "array", "items": {"type": "string", "enum": vids + rids or ["none"]}},
        "note": {"type": "string"}},
        "required": ["what", "code", "qty", "unit_price", "amount", "sources", "note"], "additionalProperties": False}
    text = {"type": "object", "properties": {"text": {"type": "string"},
                                             "rule": {"type": "string", "enum": rids + ["none"]}},
            "required": ["text", "rule"], "additionalProperties": False}
    return {"type": "object", "properties": {
        "options": {"type": "array", "items": {"type": "object", "properties": {
            "name": {"type": "string"},
            "groups": {"type": "array", "items": {"type": "object", "properties": {
                "name": {"type": "string"}, "lines": {"type": "array", "items": line}, "tax": {"type": "string"}},
                "required": ["name", "lines", "tax"], "additionalProperties": False}},
            "summaries": {"type": "array", "items": {"type": "object", "properties": {
                "label": {"type": "string"}, "expr": {"type": "string"}},
                "required": ["label", "expr"], "additionalProperties": False}}},
            "required": ["name", "groups", "summaries"], "additionalProperties": False}},
        "conditions": {"type": "array", "items": text}, "internal": {"type": "array", "items": text},
        "questions": {"type": "array", "items": {"type": "object", "properties": {
            "to": {"type": "string", "enum": ["customer", "internal"]}, "question": {"type": "string"}},
            "required": ["to", "question"], "additionalProperties": False}}},
        "required": ["options", "conditions", "internal", "questions"], "additionalProperties": False}


def compute(a: dict, vals: dict[str, dict], allowed: set[Decimal]) -> tuple[list[dict], list[str]]:
    """Evaluates every expression in order. Code rounds nothing: rounding is a company rule the LLM writes.
    Lines that use an out-of-date value are marked, not dropped."""
    env = {k: v["value"] for k, v in vals.items()}
    problems, quotes, n_line, n_group = [], [], 0, 0
    for o in a["options"]:
        groups = []
        for g in o["groups"]:
            n_group += 1
            glines = []
            for l in g["lines"]:
                n_line += 1
                lid, used, errs, out = f"L{n_line}", set(), [], {}
                for k in ("qty", "unit_price", "amount"):
                    expr = l[k].strip() or ("qty * unit_price" if k == "amount" else "0")
                    v, p, names = evaluate(expr, {**env, "qty": out.get("qty"), "unit_price": out.get("unit_price")}, allowed)
                    out[k], used = v, used | (names - {"qty", "unit_price"})
                    errs += [f"{lid} {k}: {x}" for x in p]
                warn = [f"{u} {'; '.join(vals[u]['warn'])}" for u in sorted(used) if u in vals and vals[u]["warn"]]
                env[lid] = out["amount"] if out["amount"] is not None else Decimal(0)
                problems += errs
                glines.append({"id": lid, **l, "qty_expr": l["qty"], "unit_price_expr": l["unit_price"],
                               "amount_expr": l["amount"], **out, "used": sorted(used), "problems": errs, "warn": warn})
            subtotal = sum((x["amount"] for x in glines if x["amount"] is not None), Decimal(0))
            tax, p, _ = evaluate(g["tax"] or "0", {**env, "subtotal": subtotal}, allowed)
            problems += [f"S{n_group} tax: {x}" for x in p]
            env[f"S{n_group}"], env[f"T{n_group}"] = subtotal, tax or Decimal(0)
            groups.append({"id": f"S{n_group}", "name": g["name"], "lines": glines, "subtotal": subtotal,
                           "tax_expr": g["tax"], "tax": tax, "total": subtotal + tax if tax is not None else None,
                           "open": [x["id"] for x in glines if x["amount"] is None or x["problems"] or x["warn"]]})
        sums = []
        for sm in o["summaries"]:
            v, p, _ = evaluate(sm["expr"], env, allowed)
            problems += [f"summary {sm['label']!r}: {x}" for x in p]
            sums.append({**sm, "value": v})
        quotes.append({"option": o["name"], "groups": groups, "summaries": sums})
    return quotes, problems


def compose(st: Store, needs: dict, lines: list[dict], pool: list[dict], request: str, context: str, trace: list):
    applying = [p for p in pool if p.get("answer") and p["answer"]["applies"] != "no" and not p["errors"]]
    vals, by_id = values_for(st, lines, applying)
    allowed = numbers(request) | numbers(context) | {v["value"] for v in vals}
    for p in applying:
        allowed |= numbers(p["text"])
    shown_vals = "\n".join(f"{v['id']} = {v['value']}  ({v['header']}; {v['row']}; {v['cell']})"
                           + (f"  ⚠ {'; '.join(v['warn'])}" if v["warn"] else "") for v in vals)
    shown_rules = "\n".join(f"{p['rid']} [{p['answer']['applies']}] ({p['where']}): {p['text']}\n    -> {p['answer']['note']}"
                            for p in applying)
    items = "\n".join(f"- [{o['name']}] {it['what']}: qty {it['qty']} (request: {it['quote']!r}"
                      f"{', ' + repr(it['qty_quote']) if it['qty_quote'] else ''})" for o in needs["options"] for it in o["items"])
    unclear = "\n".join(f"- {u['question']} ({u['quote']!r})" for u in needs["unclear"])
    user = (f"REQUEST:\n{request}\n\nWHAT THE STORE KNOWS ABOUT THIS CUSTOMER:\n{context or '(nothing)'}\n\n"
            f"ITEMS:\n{items}\n\nUNCLEAR IN THE REQUEST:\n{unclear or '(nothing)'}\n\nDRAFT LINES:\n{draft_text(lines)}\n\n"
            f"VALUES:\n{shown_vals or '(none)'}\n\nRULES THAT APPLY:\n{shown_rules or '(none)'}")

    def check(a):
        return [f"ERROR {x}" for x in compute(a, by_id, allowed)[1]]

    a, errors = ask_checked(COMPOSE_SYSTEM, user, compose_schema([v["id"] for v in vals], [p["rid"] for p in applying]),
                            check, True, trace, "T4.4 compose")
    if a is None:
        return None, [], vals, errors
    quotes, problems = compute(a, by_id, allowed)
    return a, quotes, vals, problems


# ---- text --------------------------------------------------------------------------------

def quote_text(a: dict, quotes: list[dict], vals: dict[str, dict], pool: list[dict]) -> str:
    where = {p["rid"]: p["where"] for p in pool}
    out = []
    for q in quotes:
        out.append(f"\n== OPTION: {q['option']}")
        for g in q["groups"]:
            out.append(f"  -- {g['id']} {g['name']}")
            for l in g["lines"]:
                amount = l["amount"] if l["amount"] is not None else "未確定"
                expr = f"qty {l['qty']} [{l['qty_expr']}] x {l['unit_price']} [{l['unit_price_expr']}]"
                if l["amount_expr"].strip():
                    expr += f" ; amount [{l['amount_expr']}]"
                out.append(f"  {l['id']} {l['what']} {l['code']}: {amount}   {expr}")
                src = [f"{s}={vals[s]['cell']}" if s in vals else f"{s}={where.get(s, '?')}" for s in l["sources"]]
                out.append(f"      sources: {', '.join(src) or '-'}; {l['note']}")
                for w in l["problems"] + l["warn"]:
                    out.append(f"      ⚠ {w}")
            tax = g["tax"] if g["tax"] is not None else "?"
            out.append(f"  subtotal {g['subtotal']}; tax {tax} [{g['tax_expr']}]; total {g['total'] if g['total'] is not None else '-'}"
                       + (f"; 要確認: {g['open']}" if g["open"] else ""))
        for sm in q["summaries"]:
            out.append(f"  {sm['label']}: {sm['value'] if sm['value'] is not None else '?'} [{sm['expr']}]")
    for name, key in (("CONDITIONS", "conditions"), ("INTERNAL CHECKS", "internal")):
        out.append(f"\n{name}")
        out += [f"  - {c['text']}   <- {c['rule']} {where.get(c['rule'], '')}" for c in a[key]]
    out.append("\nQUESTIONS")
    out += [f"  - [{q['to']}] {q['question']}" for q in a["questions"]]
    return "\n".join(out)


# ---- main --------------------------------------------------------------------------------

def estimate(request: str, st: Store) -> dict:
    trace: list = []
    needs, needs_errors = ask_checked(NEEDS_SYSTEM, f"PRICE TABLES OF THE COMPANY:\n{catalog(st)}\n\nREQUEST:\n{request}",
                                needs_schema(), lambda a: check_needs(a, request), True, trace, "T4.1")
    if needs is None:
        return {"needs": None, "needs_errors": needs_errors, "trace": trace}
    context, cfiles = customer_context(st, needs["customer"])
    lines = []
    for o in needs["options"]:
        for it in o["items"]:
            line = pick(st, it, request, context, trace)
            line.update(option=o["name"])
            line["why"] += [e for e in needs_errors if e.startswith(f"ERROR item {it['what']!r}")]
            lines.append(line)
    pool = rules(rule_pool(st, lines, cfiles), lines, request, context, trace)
    a, quotes, vals, problems = compose(st, needs, lines, pool, request, context, trace)
    return {"needs": needs, "needs_errors": needs_errors, "customer_files": sorted(cfiles), "draft": lines, "rules": pool,
            "values": vals, "answer": a, "quotes": quotes, "problems": problems, "trace": trace}


def request_text(path: Path) -> str:
    """The request as text; an .eml is decoded (headers that matter + plain body)."""
    if path.suffix.lower() != ".eml":
        return path.read_text(encoding="utf-8")
    msg = email.message_from_bytes(path.read_bytes(), policy=email.policy.default)
    body = msg.get_body(preferencelist=("plain", "html"))
    head = "\n".join(f"{k}: {msg[k]}" for k in ("From", "To", "Cc", "Date", "Subject") if msg[k])
    return head + "\n\n" + (body.get_content() if body else "")


def main(args: list[str]) -> None:
    request, store = Path(args[0]), Path(args[1])
    st = Store(json.loads(store.read_text(encoding="utf-8")))
    d = estimate(request_text(request), st)
    calls = d["trace"]
    head = [f"REQUEST {request.name}  STORE {store.name} (as of {st.m3['as_of']})",
            f"LLM calls {len(calls)} ({sum(1 for c in calls if c['meta'].get('cached'))} cached), "
            f"{sum(c['meta'].get('seconds', 0) for c in calls if not c['meta'].get('cached')):.0f} s"]
    if not d.get("answer"):
        body = "NO QUOTATION (T4.1 or T4.4 gave no answer)"
    else:
        vals = {v["id"]: v for v in d["values"]}
        body = quote_text(d["answer"], d["quotes"], vals, d["rules"])
        if d["problems"]:
            body += "\n\nCODE CHECK (still wrong after one retry)\n" + "\n".join(f"  - {p}" for p in d["problems"])
        used = [p for p in d["rules"] if p.get("answer") and p["answer"]["applies"] != "no"]
        body += f"\n\nRULES: {len(d['rules'])} checked, {len(used)} apply or need info"
        body += "".join(f"\n  {p['rid']} {p['answer']['applies']} {p['where']}: {p['answer']['note'][:90]}" for p in used)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{request.stem}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    (OUT / f"{request.stem}.txt").write_text("\n".join(head) + "\n" + body, encoding="utf-8")
    print("\n".join(head) + "\n" + body)


if __name__ == "__main__":
    main(sys.argv[1:])
