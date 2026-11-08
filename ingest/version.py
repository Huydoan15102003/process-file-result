"""Edition and dates of a document, and which files look like versions of the same document.

LocalAI only warns about similar uploads by comparing content (TF-IDF with English stop
words + Levenshtein). On our files that scores two different scans 100 (both have no text)
and misses a rewritten rule (12.4, see reports/localai_similar_check.md). Here the hint comes
from the name and the first lines, where people write 第N版 / v3.2 / 2026年4月1日改定 / H31.4制定.
The grouping is only a proposal: the user confirms "B is the new version of A".
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from dataclasses import dataclass, field

from catalog import match_key

ERA = {"平成": 1988, "令和": 2018, "昭和": 1925, "H": 1988, "R": 2018, "S": 1925}
ACTS = "制定|改定|改訂|施行|発行|更新|作成|現在"
EDITION = re.compile(r"第([0-9]+)版|改訂([0-9]+)版|(?<![A-Za-z])[vV](?:er\.?)?\s?([0-9]+(?:\.[0-9]+)*)(?![0-9])|(?<![A-Za-z])rev\.?\s?([0-9]+)", re.I)
WEST = re.compile(r"(\d{4})[年/.\-](\d{1,2})(?:[月/.\-](\d{1,2})日?)?月?")
ERA_DATE = re.compile(r"(平成|令和|昭和|H|R|S)(\d{1,2}|元)[年.](\d{1,2})?(?:[月.](\d{1,2})日?)?月?")
COMPACT = re.compile(r"(?<!\d)(20\d{2})(\d{2})(\d{2})(?!\d)")
ACT_AFTER = re.compile(rf"^\s*[）)]?\s*(?:付)?\s*({ACTS})")
FISCAL = re.compile(r"(\d{4})年度")
# Parts of a name that say which version it is, not what it is.
NOISE = re.compile(
    rf"[（(【\[][^）)】\]]*({ACTS}|版|\d{{4}}|旧|最新|原本)[^）)】\]]*[）)】\]]"
    rf"|【[^】]*】|\d{{4}}年度|\d{{4}}年\d{{1,2}}月(\d{{1,2}}日)?|(平成|令和|昭和|[HRS])(\d{{1,2}}|元)[.年]\d{{0,2}}[.月]?\d{{0,2}}日?"
    rf"|(?<!\d)20\d{{6}}(?!\d)|第\d+版|(?<![A-Za-z])[vV](er\.?)?\s?\d+(\.\d+)*|(?<![A-Za-z])rev\.?\s?\d+|({ACTS})|現在|旧|最新|原本|[_\s・]",
    re.I,
)


@dataclass
class VersionHint:
    file: str
    family: str
    title: str
    edition: str | None = None
    dates: list[dict] = field(default_factory=list)  # {"date", "act", "quote", "where"}

    @property
    def latest(self) -> str | None:
        acts = [d["date"] for d in self.dates if d["act"] in ("改定", "改訂", "制定", "施行", "発行", "現在")]
        pool = acts or [d["date"] for d in self.dates]
        return max(pool) if pool else None


def _era_year(era: str, y: str) -> int:
    return ERA[era] + (1 if y == "元" else int(y))


def _dates(text: str, where: str) -> list[dict]:
    t = unicodedata.normalize("NFKC", text)
    # "2005年(平成17年)4月1日" → the Western year already says it; drop the bracketed era.
    t = re.sub(r"(\d{4}年)\s*[(（](平成|令和|昭和)[0-9元]+年[)）]", r"\1", t)
    out = []
    for pat, kind in ((WEST, "west"), (ERA_DATE, "era"), (COMPACT, "compact")):
        for m in pat.finditer(t):
            if kind == "west":
                y, mo, d = int(m.group(1)), m.group(2), m.group(3)
            elif kind == "era":
                y, mo, d = _era_year(m.group(1), m.group(2)), m.group(3), m.group(4)
            else:
                y, mo, d = int(m.group(1)), m.group(2), m.group(3)
            try:
                date = dt.date(y, int(mo or 1), int(d or 1))
            except ValueError:
                continue
            if kind == "west" and t[m.end(): m.end() + 1] == "度":
                continue  # 2026年度 is a fiscal year, handled below
            if t[m.start() - 1: m.start()] == "第" or t[m.end(): m.end() + 1] == "号" or t[m.end(): m.end() + 1].isdigit():
                continue  # a document number such as 人総発第2026-07号 or Q-2026-0188, not a date
            act = ACT_AFTER.match(t[m.end(): m.end() + 6])
            iso = date.isoformat() if d else date.isoformat()[:7] if mo else str(y)
            out.append({"date": iso, "act": act.group(1) if act else ("file_date" if kind == "compact" else None),
                        "quote": t[m.start(): m.end() + (len(act.group(0)) if act else 0)], "where": where})
    for m in FISCAL.finditer(t):
        out.append({"date": m.group(1), "act": "年度", "quote": m.group(0), "where": where})
    return out


def hint(file: str, head_lines: list[str] | None = None, running_text: list[str] | None = None) -> VersionHint:
    stem = re.sub(r"\.[A-Za-z0-9]+$", "", file)
    lines = [stem] + list(head_lines or [])[:6] + list(running_text or [])
    dates, editions = [], []
    n_head = len(list(head_lines or [])[:6])
    for i, line in enumerate(lines):
        where = "filename" if i == 0 else "head" if i <= n_head else "running_text"
        dates += _dates(line, where)
        # A history line lists several editions (第2版 … 第3版); the highest one is this file's.
        editions += [m.group(0) for m in EDITION.finditer(unicodedata.normalize("NFKC", line))]
    nums = lambda e: tuple(int(x) for x in re.findall(r"[0-9]+", e))
    edition = max(editions, key=nums) if editions else None
    seen, uniq = set(), []
    for d in dates:
        k = (d["date"], d["act"])
        if k not in seen:
            seen.add(k)
            uniq.append(d)
    title = NOISE.sub("", unicodedata.normalize("NFKC", stem))
    return VersionHint(file=file, family=match_key(title), title=title, edition=edition, dates=uniq)


def _bigrams(s: str) -> set[str]:
    return {s[i: i + 2] for i in range(len(s) - 1)}


def overlap(a: str, b: str) -> float:
    x, y = _bigrams(a), _bigrams(b)
    if len(x) < 2 or len(y) < 2:
        return 0.0
    return len(x & y) / min(len(x), len(y))


def group(hints: list[VersionHint], threshold: float = 0.8) -> list[list[VersionHint]]:
    """Files whose names (version parts removed) overlap enough. Singletons are left out."""
    parent = list(range(len(hints)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(hints)):
        for j in range(i + 1, len(hints)):
            if overlap(hints[i].family, hints[j].family) >= threshold:
                parent[find(i)] = find(j)
    groups: dict[int, list[VersionHint]] = {}
    for i, h in enumerate(hints):
        groups.setdefault(find(i), []).append(h)
    return [sorted(g, key=lambda h: (h.latest or "", h.edition or "")) for g in groups.values() if len(g) > 1]
