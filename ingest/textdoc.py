"""Common shape for text documents (email, docx, PDF): ordered blocks, each with its source.

The readers know nothing about any business domain. They keep what a person sees, in
reading order, and mark what each block is (heading, paragraph, table, quoted mail,
signature, header field, running header/footer). `to_markdown` gives the text the RAG
chunker expects; the JSON keeps every source pointer.
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field

# Numbering that marks a heading in Japanese business documents, matched after NFKC.
# (pattern, level). Only short lines count, so a numbered sentence is not a heading.
HEADING_PATTERNS = [
    (re.compile(r"^第[0-9一二三四五六七八九十百]+章"), 1),
    (re.compile(r"^第[0-9一二三四五六七八九十百]+条(の[0-9]+)?[(（]"), 2),
    (re.compile(r"^別表[0-9一二三四五六七八九十]*"), 1),
    (re.compile(r"^附則"), 1),
    (re.compile(r"^[0-9]+\.[0-9]+\.?\s"), 2),
    (re.compile(r"^[0-9]+[.．]\s?\S"), 1),
]
HEADING_MAX = 40


@dataclass
class Block:
    id: str
    kind: str  # title | heading | para | table | quote | signature | header_field | page_furniture
    text: str
    level: int | None = None
    rows: list[list[str]] | None = None  # table cells, row by row
    source: dict = field(default_factory=dict)


@dataclass
class TextDoc:
    source: str
    kind: str  # eml | txt_email | docx | pdf
    md5: str
    meta: dict = field(default_factory=dict)
    needs_ocr: bool = False
    blocks: list[Block] = field(default_factory=list)

    def add(self, kind: str, text: str, source: dict, **kw) -> Block:
        b = Block(id=f"b{len(self.blocks) + 1:04d}", kind=kind, text=text, source=source, **kw)
        self.blocks.append(b)
        return b

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=1, default=str)

    def to_markdown(self) -> str:
        out = [f"# {self.source}"]
        for k, v in self.meta.items():
            if v and not isinstance(v, (dict, list)):
                out.append(f"- {k}: {v}")
        if self.needs_ocr:
            out.append("\n(no text layer: needs OCR)")
        for b in self.blocks:
            if b.kind == "page_furniture":
                continue
            if b.kind in ("title", "heading"):
                out.append("\n" + "#" * min((b.level or 1) + 1, 6) + " " + b.text)
            elif b.kind == "table" and b.rows:
                out.append("")
                out.append("| " + " | ".join(_cell(c) for c in b.rows[0]) + " |")
                out.append("|" + "---|" * len(b.rows[0]))
                out += ["| " + " | ".join(_cell(c) for c in r) + " |" for r in b.rows[1:]]
            elif b.kind == "quote":
                out.append("\n" + "\n".join("> " + line for line in b.text.splitlines()))
            elif b.kind == "signature":
                out.append("\n(signature) " + " / ".join(x for x in b.text.splitlines() if x.strip()))
            else:
                out.append("\n" + b.text)
        return "\n".join(out) + "\n"


def _cell(t: str) -> str:
    return t.replace("|", "｜").replace("\n", "<br>")


def heading_level(text: str) -> int | None:
    t = unicodedata.normalize("NFKC", text).strip()
    if not t or len(t) > HEADING_MAX:
        return None
    for pat, level in HEADING_PATTERNS:
        if pat.match(t):
            return level
    return None
