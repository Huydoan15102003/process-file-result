"""Word (.docx) → TextDoc, read from the WordprocessingML itself, in document order.

LocalAI renders docx to PDF, then to images, then OCRs them, so the text Word already has is
read again by a model and tables come back flattened. python-docx's `paragraph.text` misses
much of what a person sees in Word: text boxes, content controls (form fields, check boxes,
drop-downs), tracked insertions, field results, footnotes, endnotes, comments, list numbers,
first-page and even-page headers, ruby and equations. Here the XML is walked directly:

- paragraphs carry their list label (1. / (1) / ア …, computed from numbering.xml and styles);
- tables keep rows/columns; a vertically merged cell repeats its text on each row it spans;
  a table inside a cell is also given as its own table;
- deleted (tracked), hidden and struck-through text come out as separate `deleted` / `hidden`
  / `struck` blocks, not mixed into the paragraph;
- text boxes, image alt text, footnotes, endnotes and comments come right after the paragraph
  they belong to; headers and footers (every type, every section) are `page_furniture`;
- a field keeps the result saved in the file (a DATE field is not re-evaluated) and its code;
- every text node of the package is accounted for: any that the walk did not place comes out
  as an `unplaced` block and is counted in `meta["unplaced_text"]`, so nothing is lost silently.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import parse_xml
from docx.oxml.ns import qn

from ingest.textdoc import TextDoc, heading_level

STYLE_LEVEL = re.compile(r"^(Heading|見出し)\s*([1-9])$", re.I)
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
W14 = "{http://schemas.microsoft.com/office/word/2010/wordml}"
TEXT_TAGS = (qn("w:t"), qn("w:delText"), f"{M}t")
SKIP = {qn(t) for t in ("w:pPr", "w:rPr", "w:sectPr", "w:tblPr", "w:tblGrid", "w:trPr", "w:tcPr", "w:sdtPr", "w:sdtEndPr",
                        "w:proofErr", "w:bookmarkStart", "w:bookmarkEnd", "w:commentRangeStart", "w:commentRangeEnd",
                        "w:lastRenderedPageBreak", "w:instrText", "w:fldChar", "w:permStart", "w:permEnd")}
# Symbol-font characters (w:sym) that carry meaning in forms.
SYMBOLS = {("wingdings", "F0FC"): "✓", ("wingdings", "F0FB"): "✗", ("wingdings", "F0A8"): "☐", ("wingdings", "F0FE"): "☒",
           ("wingdings", "F06C"): "●", ("wingdings", "F0A7"): "▪", ("wingdings", "F09F"): "•", ("symbol", "F0B7"): "•"}
KANJI_NUM = "〇一二三四五六七八九"


# ---------- list numbers ----------

def _roman(n: int) -> str:
    out = ""
    for v, s in ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
                 (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= v:
            out, n = out + s, n - v
    return out


def _kanji(n: int) -> str:
    if n < 10:
        return KANJI_NUM[n]
    tens, ones = divmod(n, 10)
    return ("" if tens == 1 else KANJI_NUM[tens]) + "十" + (KANJI_NUM[ones] if ones else "")


def _fmt(n: int, fmt: str) -> str:
    seq = {"aiueoFullWidth": "アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン",
           "aiueo": "ｱｲｳｴｵｶｷｸｹｺｻｼｽｾｿﾀﾁﾂﾃﾄﾅﾆﾇﾈﾉﾊﾋﾌﾍﾎﾏﾐﾑﾒﾓﾔﾕﾖﾗﾘﾙﾚﾛﾜｦﾝ",
           "iroha": "ｲﾛﾊﾆﾎﾍﾄﾁﾘﾇﾙｦﾜｶﾖﾀﾚｿﾂﾈﾅﾗﾑｳｰﾉｵｸﾔﾏｹﾌｺｴﾃｱｻｷﾕﾒﾐｼｴﾋﾓｾｽ",
           "irohaFullWidth": "イロハニホヘトチリヌルヲワカヨタレソツネナラムウヰノオクヤマケフコエテアサキユメミシヱヒモセス",
           "ideographTraditional": "甲乙丙丁戊己庚辛壬癸", "upperLetter": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
           "lowerLetter": "abcdefghijklmnopqrstuvwxyz"}
    if fmt in seq:
        s = seq[fmt]
        return s[(n - 1) % len(s)] * (1 + (n - 1) // len(s) if "Letter" in fmt else 1)
    if fmt == "decimalFullWidth":
        return str(n).translate(str.maketrans("0123456789", "０１２３４５６７８９"))
    if fmt == "decimalEnclosedCircle":
        return chr(0x245F + n) if 1 <= n <= 20 else f"({n})"
    if fmt in ("upperRoman", "lowerRoman"):
        return _roman(n) if fmt == "upperRoman" else _roman(n).lower()
    if fmt in ("japaneseCounting", "chineseCounting", "chineseCountingThousand", "ideographDigital"):
        return _kanji(n)
    if fmt == "decimalZero":
        return f"{n:02d}"
    if fmt == "none":
        return ""
    return str(n)


class Numbering:
    """List labels: numbering.xml levels, the paragraph's (or its style's) numPr, running counters."""

    def __init__(self, num_xml, styles_xml):
        self.levels, self.num_abs, self.start_over = {}, {}, {}
        if num_xml is not None:
            for a in num_xml.findall(qn("w:abstractNum")):
                aid = a.get(qn("w:abstractNumId"))
                for lvl in a.findall(qn("w:lvl")):
                    get = lambda tag: (lvl.find(qn(tag)).get(qn("w:val")) if lvl.find(qn(tag)) is not None else None)
                    self.levels[(aid, int(lvl.get(qn("w:ilvl"))))] = (get("w:numFmt") or "decimal", get("w:lvlText") or "",
                                                                       int(get("w:start") or 1))
            for n in num_xml.findall(qn("w:num")):
                nid = n.get(qn("w:numId"))
                self.num_abs[nid] = n.find(qn("w:abstractNumId")).get(qn("w:val"))
                for o in n.findall(qn("w:lvlOverride")):
                    so = o.find(qn("w:startOverride"))
                    if so is not None:
                        self.start_over[(nid, int(o.get(qn("w:ilvl"))))] = int(so.get(qn("w:val")))
        self.style_num, self.style_based, self.style_name, self.default_style = {}, {}, {}, None
        if styles_xml is not None:
            for s in styles_xml.findall(qn("w:style")):
                sid = s.get(qn("w:styleId"))
                if s.get(qn("w:type")) == "paragraph" and s.get(qn("w:default")) == "1":
                    self.default_style = sid
                b, nm, np_ = s.find(qn("w:basedOn")), s.find(qn("w:name")), s.find(f"{qn('w:pPr')}/{qn('w:numPr')}")
                self.style_based[sid] = b.get(qn("w:val")) if b is not None else None
                self.style_name[sid] = nm.get(qn("w:val")) if nm is not None else sid
                if np_ is not None:
                    self.style_num[sid] = np_
        self.count = {}

    def style_of(self, p) -> str | None:
        ps = p.find(f"{qn('w:pPr')}/{qn('w:pStyle')}")
        return ps.get(qn("w:val")) if ps is not None else self.default_style

    def _numpr(self, p):
        np_ = p.find(f"{qn('w:pPr')}/{qn('w:numPr')}")
        sid, seen = self.style_of(p), set()
        while np_ is None and sid and sid not in seen:
            seen.add(sid)
            np_, sid = self.style_num.get(sid), self.style_based.get(sid)
        return np_

    def label(self, p) -> str:
        np_ = self._numpr(p)
        if np_ is None:
            return ""
        nid_el, il_el = np_.find(qn("w:numId")), np_.find(qn("w:ilvl"))
        nid = nid_el.get(qn("w:val")) if nid_el is not None else None
        ilvl = int(il_el.get(qn("w:val"))) if il_el is not None else 0
        if not nid or nid == "0" or nid not in self.num_abs:
            return ""
        aid = self.num_abs[nid]
        fmt, text, start = self.levels.get((aid, ilvl), ("decimal", f"%{ilvl + 1}.", 1))
        counters = self.count.setdefault(nid, {})
        counters[ilvl] = counters.get(ilvl, self.start_over.get((nid, ilvl), start) - 1) + 1
        for deeper in [k for k in counters if k > ilvl]:
            del counters[deeper]
        if fmt == "bullet":
            return "・" if not text or ord(text[0]) >= 0xF000 else text
        def sub(m):
            lv = int(m.group(1)) - 1
            f2, _, s2 = self.levels.get((aid, lv), ("decimal", "", 1))
            return _fmt(counters.get(lv, s2), f2)
        return re.sub(r"%([1-9])", sub, text)


# ---------- walking the XML ----------

class Reader:
    def __init__(self, path: Path, d):
        self.path, self.d = path, d
        self.doc = TextDoc(source=path.name, kind="docx", md5=hashlib.md5(path.read_bytes()).hexdigest())
        part = d.part
        rel = lambda rt: next((r.target_part for r in part.rels.values() if r.reltype == rt and not r.is_external), None)
        xml = lambda p: None if p is None else (p._element if hasattr(p, "_element") else parse_xml(p.blob))
        self.numbering = Numbering(xml(rel(RT.NUMBERING)), xml(rel(RT.STYLES)))
        self.notes = {kind: {n.get(qn("w:id")): n for n in (el.findall(qn(f"w:{kind}")) if el is not None else [])
                             if n.get(qn("w:type")) in (None, "normal")}
                      for kind, el in (("footnote", xml(rel(RT.FOOTNOTES))), ("endnote", xml(rel(RT.ENDNOTES))))}
        cm = xml(rel(RT.COMMENTS))
        self.comments = {c.get(qn("w:id")): c for c in (cm.findall(qn("w:comment")) if cm is not None else [])}
        self.parts = [("document", part.element)]
        self.parts += [(f"footnotes", xml(rel(RT.FOOTNOTES)))] if rel(RT.FOOTNOTES) else []
        self.parts += [(f"endnotes", xml(rel(RT.ENDNOTES)))] if rel(RT.ENDNOTES) else []
        self.parts += [("comments", cm)] if cm is not None else []
        self.hf = []
        for r in part.rels.values():
            if r.reltype in (RT.HEADER, RT.FOOTER):
                el = xml(r.target_part)
                self.hf.append((r.rId, "header" if r.reltype == RT.HEADER else "footer", str(r.target_part.partname), el))
                self.parts.append((str(r.target_part.partname), el))
        # id → element; holding the element keeps lxml from reusing its proxy (and id) for another node.
        self.placed: dict[int, object] = {}
        self.n_para = self.n_table = 0
        self.done_notes: set[tuple[str, str]] = set()

    # -- inline content of one paragraph: list of (mode, text) + side records
    def inline(self, el, mode: str, side: dict, fmt_hidden=False, fmt_strike=False) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        for c in el:
            tag = c.tag
            if not isinstance(tag, str) or tag in SKIP:
                continue
            if tag == qn("w:r"):
                rpr = c.find(qn("w:rPr"))
                on = lambda t: rpr is not None and rpr.find(qn(t)) is not None and rpr.find(qn(t)).get(qn("w:val")) not in ("0", "false")
                hidden, strike = fmt_hidden or on("w:vanish"), fmt_strike or on("w:strike") or on("w:dstrike")
                m = mode if mode == "deleted" else "hidden" if hidden else "struck" if strike else mode
                out += self.run(c, m, side)
            elif tag in (qn("w:del"), qn("w:moveFrom")):
                out += self.inline(c, "deleted", side)
            elif tag == qn("w:ruby"):
                base = self.inline(c.find(qn("w:rubyBase")), mode, side) if c.find(qn("w:rubyBase")) is not None else []
                rt = self.inline(c.find(qn("w:rt")), mode, side) if c.find(qn("w:rt")) is not None else []
                out += base + ([(mode, "《" + "".join(t for _, t in rt) + "》")] if rt else [])
            elif tag in (f"{M}oMath", f"{M}oMathPara"):
                ts = [t for t in c.iter(f"{M}t")]
                self.placed.update((id(t), t) for t in ts)
                out.append((mode, "".join(t.text or "" for t in ts)))
            elif tag == f"{MC}AlternateContent":
                ch = c.find(f"{MC}Choice")
                self._mark_fallback(c)
                if ch is not None:
                    out += self.inline(ch, mode, side, fmt_hidden, fmt_strike)
            elif tag == qn("w:fldSimple"):
                side.setdefault("fields", []).append(c.get(qn("w:instr"), "").strip())
                out += self.inline(c, mode, side, fmt_hidden, fmt_strike)
            elif tag == qn("w:sdt"):
                self._sdt(c, side)
                content = c.find(qn("w:sdtContent"))
                if content is not None:
                    out += self.inline(content, mode, side, fmt_hidden, fmt_strike)
            else:  # ins, moveTo, hyperlink, smartTag, customXml, sdtContent, drawing parts …
                out += self.inline(c, mode, side, fmt_hidden, fmt_strike)
        return out

    def run(self, r, mode: str, side: dict) -> list[tuple[str, str]]:
        out = []
        for c in r.iter():
            tag = c.tag
            if c is r or not isinstance(tag, str):
                continue
            if tag in (qn("w:t"), qn("w:delText")):
                if self._in_skipped(c, r):
                    continue
                self.placed[id(c)] = c
                out.append((mode, c.text or ""))
            elif tag == qn("w:tab") and c.getparent() is r:
                out.append((mode, "\t"))
            elif tag in (qn("w:br"), qn("w:cr")) and c.getparent() is r:
                out.append((mode, "\n"))
            elif tag == qn("w:noBreakHyphen"):
                out.append((mode, "-"))
            elif tag == qn("w:sym"):
                font, ch = (c.get(qn("w:font")) or "").lower(), (c.get(qn("w:char")) or "").upper()
                out.append((mode, SYMBOLS.get((font, ch), chr(int(ch, 16) - 0xF000) if ch.startswith("F0") and font not in ("wingdings", "symbol") else f"[{font}:{ch}]")))
            elif tag == qn("w:instrText"):
                side.setdefault("fields", []).append((c.text or "").strip())
            elif tag in (qn("w:footnoteReference"), qn("w:endnoteReference")):
                kind = "footnote" if tag == qn("w:footnoteReference") else "endnote"
                nid = c.get(qn("w:id"))
                side.setdefault("notes", []).append((kind, nid))
                out.append((mode, f"[^{'' if kind == 'footnote' else 'e'}{nid}]"))
            elif tag == qn("w:commentReference"):
                side.setdefault("comments", []).append(c.get(qn("w:id")))
            elif tag == f"{WP}docPr":
                alt = " ".join(x for x in (c.get("title"), c.get("descr")) if x)
                if alt:
                    side.setdefault("images", []).append(alt)
            elif tag == qn("w:txbxContent") and not self._in_fallback(c):
                side.setdefault("textboxes", []).append(c)
            elif tag == f"{MC}Fallback":
                self._mark_fallback(c.getparent())
            elif tag == qn("w:object"):
                side.setdefault("objects", []).append("embedded object")
        return out

    def _in_fallback(self, el) -> bool:
        return any(a.tag == f"{MC}Fallback" for a in el.iterancestors())

    def _in_skipped(self, t, r) -> bool:
        """Text inside a text box or a Fallback copy is not run text (the box is read on its own)."""
        for a in t.iterancestors():
            if a is r:
                return False
            if a.tag in (qn("w:txbxContent"), f"{MC}Fallback"):
                return True
        return False

    def _mark_fallback(self, alt) -> None:
        """Fallback content repeats the Choice (an old-Word copy of a text box): count it as placed."""
        for fb in alt.findall(f"{MC}Fallback"):
            self.placed.update((id(t), t) for t in fb.iter(*TEXT_TAGS))

    def _sdt(self, sdt, side: dict) -> None:
        pr = sdt.find(qn("w:sdtPr"))
        if pr is None:
            return
        alias = pr.find(qn("w:alias"))
        tag = pr.find(qn("w:tag"))
        name = (alias if alias is not None else tag).get(qn("w:val")) if (alias is not None or tag is not None) else None
        cb = pr.find(f"{W14}checkbox")
        value = "".join(t.text or "" for t in sdt.iter(qn("w:t")))
        if cb is not None:
            chk = cb.find(f"{W14}checked")
            value = "checked" if chk is not None and chk.get(f"{W14}val") in ("1", "true") else "unchecked"
        side.setdefault("form", []).append((name, value))

    # -- blocks
    def blocks(self, container, where: dict, furniture: bool = False) -> None:
        for el in container:
            if el.tag == qn("w:p"):
                self.para(el, where, furniture)
            elif el.tag == qn("w:tbl"):
                self.table(el, where, furniture)
            elif el.tag == qn("w:sdt"):
                side: dict = {}
                self._sdt(el, side)
                content = el.find(qn("w:sdtContent"))
                if content is not None:
                    self.blocks(content, where, furniture)
                for name, value in side.get("form", []):
                    self.doc.add("form_field", f"{name}: {value}" if name else value, {**where, "control": True})
            elif el.tag == qn("w:customXml"):
                self.blocks(el, where, furniture)
            elif el.tag == f"{MC}AlternateContent":
                self._mark_fallback(el)
                ch = el.find(f"{MC}Choice")
                if ch is not None:
                    self.blocks(ch, where, furniture)

    def para(self, p, where: dict, furniture: bool) -> None:
        self.n_para += 1
        side: dict = {}
        pieces = self.inline(p, "text", side)
        label = self.numbering.label(p)
        text = "".join(t for m, t in pieces if m == "text")
        src = {**where, "para": self.n_para}
        if side.get("fields"):
            src["fields"] = side["fields"]
        if text.strip():
            text = (label + " " if label else "") + text
            if furniture:
                self.doc.add("page_furniture", text, src)
            else:
                sid = self.numbering.style_of(p)
                m = STYLE_LEVEL.match(self.numbering.style_name.get(sid, "") or "")
                if self.numbering.style_name.get(sid) in ("Title", "表題"):
                    kind, level = "title", 0
                elif m:
                    kind, level = "heading", int(m.group(2))
                else:
                    level = heading_level(text)
                    kind = "heading" if level else "para"
                self.doc.add(kind, text, src, level=level)
        for mode in ("deleted", "hidden", "struck"):
            t = "".join(x for m, x in pieces if m == mode)
            if t.strip():
                self.doc.add(mode, t, src)
        for name, value in side.get("form", []):
            self.doc.add("form_field", f"{name}: {value}" if name else value, src)
        for alt in side.get("images", []):
            self.doc.add("image", alt, src)
        for box in side.get("textboxes", []):
            self.blocks(box, {**where, "in_textbox_of_para": self.n_para}, furniture)
        for kind, nid in side.get("notes", []):
            self.note(kind, nid, where)
        for cid in side.get("comments", []):
            c = self.comments.get(cid)
            if c is not None:
                txt = self._plain(c)
                self.doc.add("comment", f"{c.get(qn('w:author')) or ''}: {txt}", {**src, "comment": cid, "date": c.get(qn("w:date"))})

    def note(self, kind: str, nid: str, where: dict) -> None:
        n = self.notes[kind].get(nid)
        if n is None or (kind, nid) in self.done_notes:
            return
        self.done_notes.add((kind, nid))
        self.doc.add(kind, f"[^{'' if kind == 'footnote' else 'e'}{nid}] {self._plain(n)}", {"kind": "docx_note", "file": self.path.name, kind: nid})

    def _plain(self, el) -> str:
        side: dict = {}
        return "\n".join("".join(t for m, t in self.inline(p, "text", side) if m == "text") for p in el.iter(qn("w:p")))

    def cell_text(self, tc) -> str:
        parts = []
        for el in tc:
            if el.tag == qn("w:p"):
                side: dict = {}
                pieces = self.inline(el, "text", side)
                label = self.numbering.label(el)
                t = "".join(x for m, x in pieces if m == "text")
                if t.strip():
                    parts.append((label + " " if label else "") + t)
                for mode in ("deleted", "hidden", "struck"):
                    x = "".join(y for m, y in pieces if m == mode)
                    if x.strip():
                        parts.append(f"[{mode}] {x}")
                for box in side.get("textboxes", []):
                    parts.append(self._plain(box))
            elif el.tag == qn("w:tbl"):
                parts.append(" / ".join(" | ".join(r) for r in self.grid(el)))
            elif el.tag == qn("w:sdt") and el.find(qn("w:sdtContent")) is not None:
                parts.append(self.cell_text(el.find(qn("w:sdtContent"))))
        return "\n".join(p for p in parts if p)

    def grid(self, tbl) -> list[list[str]]:
        rows, above = [], {}
        for tr in tbl.findall(qn("w:tr")):
            cells, col = [], 0
            for tc in tr.findall(qn("w:tc")):
                pr = tc.find(qn("w:tcPr"))
                span = pr.find(qn("w:gridSpan")) if pr is not None else None
                vm = pr.find(qn("w:vMerge")) if pr is not None else None
                n = int(span.get(qn("w:val"))) if span is not None else 1
                if vm is not None and vm.get(qn("w:val")) in (None, "continue"):
                    text = above.get(col, "")
                    self.cell_text(tc)  # count its (normally empty) text as placed
                else:
                    text = self.cell_text(tc)
                above[col] = text
                cells.append(text)
                col += n
            rows.append(cells)
        return rows

    def table(self, tbl, where: dict, furniture: bool) -> None:
        self.n_table += 1
        n = self.n_table
        rows = self.grid(tbl)
        text = "\n".join(" | ".join(r) for r in rows)
        if furniture:
            self.doc.add("page_furniture", text, {**where, "table": n})
        else:
            self.doc.add("table", text, {"kind": "docx_table", "file": self.path.name, "table": n, "after_para": self.n_para, **where}, rows=rows)
        for inner in tbl.iter(qn("w:tbl")):
            if inner is not tbl and not furniture:
                self.n_table += 1
                r2 = self.grid(inner)
                self.doc.add("table", "\n".join(" | ".join(r) for r in r2),
                             {"kind": "docx_table", "file": self.path.name, "table": self.n_table, "inside_table": n}, rows=r2)

    def read(self) -> TextDoc:
        d, name = self.d, self.path.name
        cp = d.core_properties
        # Core properties are often left at a template's defaults; kept only as a weak hint.
        self.doc.meta = {"core_title": cp.title or None, "core_author": cp.author or None,
                         "core_modified": str(cp.modified) if cp.modified else None}
        types = {}
        for sp in d.element.body.iter(qn("w:sectPr")):
            for ref in sp:
                if ref.tag in (qn("w:headerReference"), qn("w:footerReference")):
                    types[ref.get(qn("r:id"))] = ref.get(qn("w:type")) or "default"
        for rid, where, partname, el in self.hf:
            self.blocks(el, {"kind": "docx_span", "file": name, "part": partname, "type": f"{where}:{types.get(rid, 'default')}"}, furniture=True)
        self.blocks(d.element.body, {"kind": "docx_span", "file": name})
        for kind in ("footnote", "endnote"):
            for nid in self.notes[kind]:
                self.note(kind, nid, {})
        for cid, c in self.comments.items():
            if not any(b.kind == "comment" and b.source.get("comment") == cid for b in self.doc.blocks):
                self.doc.add("comment", f"{c.get(qn('w:author')) or ''}: {self._plain(c)}", {"kind": "docx_comment", "file": name, "comment": cid})
        lost = 0
        for partname, el in self.parts:
            for t in el.iter(*TEXT_TAGS):
                if id(t) not in self.placed and (t.text or "").strip() and not self._in_fallback(t):
                    lost += 1
                    self.doc.add("unplaced", t.text, {"kind": "docx_span", "file": name, "part": partname,
                                                      "xpath": t.getroottree().getpath(t)})
        self.doc.meta["unplaced_text"] = lost
        self.doc.meta["head_lines"] = [b.text for b in self.doc.blocks if b.kind in ("title", "heading", "para")][:8]
        return self.doc


def read_docx(path: str | Path) -> TextDoc:
    path = Path(path)
    return Reader(path, Document(path)).read()


if __name__ == "__main__":
    for a in sys.argv[1:]:
        print(read_docx(a).to_markdown())
