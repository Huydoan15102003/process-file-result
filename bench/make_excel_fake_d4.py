"""Fake Excel set for Phase 2 / D4 (formulas) and D5 (relationships): data/excel_fake/d4_formula/.

Built on the recorder of bench/make_excel_fake.py (Book / Sheet: every cell is written with xlsxwriter and recorded
in <file>.json at the same time, so the expected output is exact by construction). This module adds what the
formula cases need:

- formulas whose cached value differs from what a recalculation gives (stale values saved in manual calculation
  mode, volatile TODAY()/NOW() saved on a fixed date): the cell keeps `value` (cached, what readers see) and gets
  `value_if_recalculated` (or a `recalc_rule` for volatile cells, whose result depends on the day of the check);
- refs only known at run time (INDIRECT / OFFSET): `refs` is what static parsing of the formula gives,
  `resolved_refs` the cells actually used;
- XML post-processing after xlsxwriter: shared formulas (<f t="shared">, as Excel writes filled-down columns),
  calcPr as Excel writes it (calcId, no fullCalcOnLoad; manual mode; iterative calculation), real external link
  parts (xl/externalLinks/externalLinkN.xml with the cached values of the other workbook);
- dynamic arrays (spill ranges), sheet-scoped names next to workbook names with the same name, named constants and
  named formulas;
- `relations` for every formula cell with `dependency_depth`, relations that exist only through labels
  (`relation_without_formula`), and `table_relations` (lookup table -> transaction table).

The check (--check) opens every file in LibreOffice twice: "always recalculate" (compared with
display_if_recalculated / the recalc rule, else display) and "never recalculate" (compared with the cached display),
and reads the cached values and formulas with openpyxl. Data made by the development agent: dev (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_d4 [data/excel_fake/d4_formula] [--check] [--observe]
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from decimal import ROUND_DOWN, ROUND_HALF_UP, ROUND_UP, Decimal
from pathlib import Path

import openpyxl
from openpyxl.worksheet.formula import ArrayFormula
from xlsxwriter.utility import xl_cell_to_rowcol, xl_col_to_name, xl_rowcol_to_cell

from bench.make_excel_fake import (BOLD, BOX, DATE, HDR, INT, LEVELS, PCT, PCT1, ROUTES, WRAP, Book, Sheet, jval,
                                   kind, rdown, rnd, show, soffice)

OUT = Path("data/excel_fake/d4_formula")
DEC2 = "0.00"
DTM = "yyyy/mm/dd hh:mm"
PLAN = {"D4": "D4: đọc công thức, kiểm giá trị lưu so với tính lại (tất định)",
        "D5": "D5: quan hệ giữa các ô / bảng (ô tổng ← nguồn, chuỗi phụ thuộc, bảng tra cứu)"}
CALC_ID = "191029"  # what Excel 365 writes in <calcPr>
SAME = object()


def show_x(v, nf) -> str:
    """show() of the main set plus the formats used here (2 decimals, date and time)."""
    if nf == DEC2 and isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
        d = Decimal(str(v))
        return ("-" if d < 0 else "") + f"{abs(d).quantize(Decimal('0.01'), ROUND_HALF_UP)}"
    if isinstance(v, dt.datetime):
        if nf == DTM:
            return v.strftime("%Y/%m/%d %H:%M")
        return show(v.date(), nf)
    return show(v, nf)


import bench.make_excel_fake as _base  # noqa: E402

_base.show = show_x  # the recorder of the main set writes plain values through show(); add the formats used here


def cache(v):
    """The value xlsxwriter stores as the cached result of a formula."""
    if isinstance(v, dt.datetime):
        return (v - dt.datetime(1899, 12, 30)).total_seconds() / 86400
    if isinstance(v, dt.date):
        return (v - dt.date(1899, 12, 30)).days
    if isinstance(v, Decimal):
        return float(v)
    return v


def jv(v):
    if isinstance(v, dt.datetime):
        return v.isoformat(timespec="minutes")
    return jval(v)


def cells_of(ref: str, sheets: list[str]) -> list[str]:
    """'S!A1:B2' -> ['S!A1', 'S!A2', 'S!B1', 'S!B2']; 3-D 'S1:S3!A1' -> one cell per sheet."""
    sh, _, rng = ref.rpartition("!")
    if ":" in sh and sh.split(":")[0] in sheets:
        a, z = sh.split(":")
        group = sheets[sheets.index(a):sheets.index(z) + 1]
    else:
        group = [sh]
    a, _, z = rng.partition(":")
    z = z or a
    if not re.fullmatch(r"[A-Z]+\d+", a) or not re.fullmatch(r"[A-Z]+\d+", z):
        return []
    (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(z)
    return [f"{s}!{xl_rowcol_to_cell(r, c)}" for s in group for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]


# ---- recorder ---------------------------------------------------------------------------------------------------

class XBook(Book):
    def __init__(self, out: Path, file: str, *, plan_days: list[str], calc: dict | None = None, **kw):
        super().__init__(out, file, **kw)
        self.meta["plan_days"] = plan_days
        self.calc = {"mode": "auto", "iterate": False, **(calc or {})}
        self.xnames: list[dict] = []
        self.ext: list[dict] = []
        self.table_relations: list[dict] = []
        self.extra_relations: list[dict] = []
        self.shared: list[dict] = []  # {sheet, ref, master, children, si}
        self._scoped: list[tuple[str, str]] = []

    def sheet(self, name: str, hidden: bool = False) -> "XSheet":
        s = XSheet(self, name, hidden)
        self.sheets.append(s)
        return s

    def xname(self, name: str, refers_to: str, kind_: str, scope: str | None = None, deps: list[str] | None = None,
              note: str = ""):
        """kind_: range / constant / formula. scope: sheet name for a sheet-scoped name."""
        if scope is None:
            self.wb.define_name(name, "=" + refers_to)
        else:  # written at close(): xlsxwriter needs the sheet to exist
            self._scoped.append((f"{scope}!{name}", "=" + refers_to))
        if scope is None:
            self.names[name] = refers_to
        self.xnames.append({"name": name, "scope": scope or "workbook", "refers_to": refers_to, "kind": kind_,
                            "depends_on": deps if deps is not None else ([refers_to] if kind_ == "range" else []),
                            "note": note})

    def external(self, target: str, sheet: str, cached: dict[str, object], present_in_set: bool,
                 source_now: dict[str, object] | None = None, note: str = "") -> int:
        """A link to another workbook; returns its index n for formulas '[n]sheet'!A1."""
        self.ext.append({"index": len(self.ext) + 1, "target": target, "sheet": sheet, "present_in_set": present_in_set,
                         "cached_values": {k: jv(v) for k, v in cached.items()},
                         "source_values_now": {k: jv(v) for k, v in (source_now or {}).items()}, "note": note,
                         "_cache": cached})
        return len(self.ext)

    def relation(self, target: str, sources: list[str], meaning: str, **extra):
        self.extra_relations.append({"target": target, "sources": sources, "meaning": meaning, **extra})

    # -- after xlsxwriter: XML post-processing
    def _patch(self):
        z = zipfile.ZipFile(self.path)
        files = {n: z.read(n) for n in z.namelist()}
        z.close()
        w = files["xl/workbook.xml"].decode()
        attrs = f'calcId="{CALC_ID}"'
        if self.calc["mode"] == "manual":
            attrs += ' calcMode="manual"'
        if self.calc["iterate"]:
            attrs += ' iterate="1" iterateCount="100" iterateDelta="0.001"'
        w, n = re.subn(r"<calcPr[^>]*/>", f"<calcPr {attrs}/>", w)
        assert n == 1
        for g in self.shared:
            i = [s.name for s in self.sheets].index(g["sheet"]) + 1
            key = f"xl/worksheets/sheet{i}.xml"
            x = files[key].decode()
            x, n = re.subn(rf'(<c r="{g["master"]}"[^>]*>)<f>', rf'\1<f t="shared" ref="{g["ref"]}" si="{g["si"]}">', x)
            assert n == 1, g
            for ch in g["children"]:
                x, n = re.subn(rf'(<c r="{ch}"[^>]*>)<f>[^<]*</f>', rf'\1<f t="shared" si="{g["si"]}"/>', x)
                assert n == 1, (g, ch)
            files[key] = x.encode()
        if self.ext:
            refs = "".join(f'<externalReference r:id="rIdExt{e["index"]}"/>' for e in self.ext)
            w = w.replace("</sheets>", f"</sheets><externalReferences>{refs}</externalReferences>")
            rels = files["xl/_rels/workbook.xml.rels"].decode()
            ct = files["[Content_Types].xml"].decode()
            for e in self.ext:
                n = e["index"]
                rels = rels.replace("</Relationships>", f'<Relationship Id="rIdExt{n}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLink" Target="externalLinks/externalLink{n}.xml"/></Relationships>')
                ct = ct.replace("</Types>", f'<Override PartName="/xl/externalLinks/externalLink{n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.externalLink+xml"/></Types>')
                rows: dict[int, list[str]] = {}
                for addr, v in sorted(e["_cache"].items(), key=lambda kv: xl_cell_to_rowcol(kv[0])):
                    r = xl_cell_to_rowcol(addr)[0] + 1
                    t = ' t="str"' if isinstance(v, str) else ""
                    rows.setdefault(r, []).append(f'<cell r="{addr}"{t}><v>{cache(v)}</v></cell>')
                data = "".join(f'<row r="{r}">{"".join(c)}</row>' for r, c in rows.items())
                files[f"xl/externalLinks/externalLink{n}.xml"] = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                    '<externalLink xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                    f'<externalBook r:id="rId1"><sheetNames><sheetName val="{e["sheet"]}"/></sheetNames>'
                    f'<sheetDataSet><sheetData sheetId="0">{data}</sheetData></sheetDataSet></externalBook></externalLink>').encode()
                files[f"xl/externalLinks/_rels/externalLink{n}.xml.rels"] = (
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLinkPath" '
                    f'Target="{e["target"]}" TargetMode="External"/></Relationships>').encode()
            files["xl/_rels/workbook.xml.rels"] = rels.encode()
            files["[Content_Types].xml"] = ct.encode()
        files["xl/workbook.xml"] = w.encode()
        with zipfile.ZipFile(self.path, "w", zipfile.ZIP_DEFLATED) as z:
            for n, b in files.items():
                z.writestr(n, b)

    # -- relations with dependency depth
    def _relations(self) -> list[dict]:
        order = [s.name for s in self.sheets]
        name_deps = {}
        for n in self.xnames:
            name_deps[(n["name"], n["scope"])] = n["depends_on"]
        formula_cells, deps = {}, {}
        for s in self.sheets:
            for rec in s.cells.values():
                if "formula" not in rec:
                    continue
                key = f"{s.name}!{rec['addr']}"
                formula_cells[key] = rec
                d = []
                for ref in rec["refs"] + rec.get("resolved_refs", []):
                    if ref.startswith("["):
                        continue  # other workbook
                    if "!" not in ref or not re.search(r"![$A-Z]+\d", ref):  # a name
                        nm, scope = (ref.split("!")[1], ref.split("!")[0]) if "!" in ref else (ref, "workbook")
                        for r2 in name_deps.get((nm, scope), []):
                            d += cells_of(r2.replace("$", "").replace("'", ""), order)
                        continue
                    d += cells_of(ref.replace("$", ""), order)
                deps[key] = d
        depth, circular = {}, set()

        def walk(k, stack):
            if k in depth:
                return depth[k]
            if k in stack:
                circular.add(k)
                return 0
            stack.add(k)
            m = 0
            for d in deps[k]:
                if d == k:
                    circular.add(k)
                    continue
                if d in formula_cells:
                    m = max(m, walk(d, stack))
            stack.discard(k)
            depth[k] = m + 1
            return depth[k]

        out = []
        for s in self.sheets:
            for (r, c) in sorted(s.cells):
                rec = s.cells[(r, c)]
                if "formula" not in rec:
                    continue
                key = f"{s.name}!{rec['addr']}"
                rel = {"target": key, "meaning": rec.pop("_meaning"), "formula": rec["formula"],
                       "sources": rec["refs"] + [x for x in rec.get("resolved_refs", []) if x not in rec["refs"]],
                       "dependency_depth": walk(key, set())}
                if rec.get("resolved_refs"):
                    rel["resolved_at_run_time"] = rec["resolved_refs"]
                if any(x.startswith("[") for x in rec["refs"]):
                    rel["external"] = [e["target"] for e in self.ext]
                if key in circular:
                    rel["circular"] = True
                rel.update(rec.pop("_rel_extra", {}))
                out.append(rel)
        return out + self.extra_relations

    def close(self) -> dict:
        if not self.meta["tool_notes"]:
            self.meta["tool_notes"] = NOTES[self.meta["file"].split("_")[0]]
        for n, r in self._scoped:
            self.wb.define_name(n, r)
        self.wb.close()
        self._patch()
        for s in self.sheets:
            for rec in s.cells.values():
                rec.setdefault("_meaning", "")
        rels = self._relations()
        for e in self.ext:
            e.pop("_cache", None)
        exp = {**self.meta, "calc": self.calc,
               "named_ranges": [{"name": n["name"], "refers_to": n["refers_to"]} for n in self.xnames if n["scope"] == "workbook"],
               "names": self.xnames, "external_links": self.ext,
               "shared_formulas": [{k: g[k] for k in ("sheet", "ref", "master", "si")} for g in self.shared],
               "sheets": [s.expected() for s in self.sheets], "tables": self.tables, "regions": self.regions,
               "relations": rels, "table_relations": self.table_relations}
        for s in exp["sheets"]:
            for c in s["cells"]:
                c.pop("_meaning", None)
        self.path.with_suffix(".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
        return exp


class XSheet(Sheet):
    def _refs(self, formula: str) -> list[str]:
        out = []
        body = re.sub(r'"[^"]*"', '""', formula)
        body = re.sub(r"_xlpm\.\w+", "", body)
        for n in self.b.xnames:
            if re.search(rf"(?<![\w.]){re.escape(n['name'])}(?![\w(])", body):
                local = [m for m in self.b.xnames if m["name"] == n["name"] and m["scope"] == self.name]
                if n["scope"] == "workbook" and not local:
                    out.append(n["name"])
                elif n["scope"] == self.name:
                    out.append(f"{self.name}!{n['name']}")
        body_wo = body
        for m in re.finditer(r"(?<![\w.])(?:'([^']+)'|([^\s'!=(),*+\-/&<>:\[\]\"{}]+))!\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?", body_wo):
            sheet = m.group(1) or m.group(2)
            out.append(f"{sheet}!{m.group(3)}{m.group(4)}" + (f":{m.group(5)}{m.group(6)}" if m.group(5) else ""))
        body_wo = re.sub(r"(?:'[^']+'|[^\s'!=(),*+\-/&<>:\[\]\"{}]+)!\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?", "", body_wo)
        for m in re.finditer(r"(?<![\w.$])\$?([A-Z]{1,3})\$?(\d+)(?::\$?([A-Z]{1,3})\$?(\d+))?(?![\w(])", body_wo):
            out.append(f"{self.name}!{m.group(1)}{m.group(2)}" + (f":{m.group(3)}{m.group(4)}" if m.group(3) else ""))
        return out

    def fx(self, addr, formula, value, nf=None, *, meaning: str, recalc=SAME, rule: dict | None = None,
           resolved: list[str] | None = None, link_updated=SAME, note: str = "", rel: dict | None = None,
           lo_recalc: str | None = None, **style):
        """A formula with its cached value. recalc: value after a full recalculation when it differs (stale);
        rule: how a volatile cell recalculates; resolved: cells an INDIRECT / OFFSET really uses."""
        r, c = xl_cell_to_rowcol(addr)
        self.ws.write_formula(r, c, formula, self.b.fmt(nf, **style), cache(value))
        rec = {"addr": addr, "type": kind(value), "value": jv(value), "display": show_x(value, nf)}
        if isinstance(value, dt.date):
            rec["serial"] = cache(value)
        if nf is not None:
            rec["number_format"] = nf
        rec["formula"] = formula
        rec["refs"] = self._refs(formula)
        if resolved is not None:
            rec["resolved_refs"] = resolved
        if recalc is not SAME and recalc != value:
            rec["stale"] = True
            rec["value_if_recalculated"] = jv(recalc)
            rec["display_if_recalculated"] = show_x(recalc, nf)
        if rule is not None:
            rec["volatile"] = True
            rec["recalc_rule"] = rule
            rec["value_if_recalculated"] = None
        if link_updated is not SAME and link_updated != value:
            rec["value_if_link_updated"] = jv(link_updated)
            rec["display_if_link_updated"] = show_x(link_updated, nf)
        if lo_recalc is not None:
            rec["libreoffice_recalc_display"] = lo_recalc
        if note:
            rec["note"] = note
        rec["_meaning"] = meaning
        if rel:
            rec["_rel_extra"] = rel
        self.cells[(r, c)] = rec
        return rec

    def mx(self, rng, formula, value, nf=None, **kw):
        style = {k: v for k, v in kw.items() if k not in ("meaning", "recalc", "rule", "resolved", "link_updated", "note", "rel", "lo_recalc")}
        r1, c1 = xl_cell_to_rowcol(rng.split(":")[0])
        r2, c2 = xl_cell_to_rowcol(rng.split(":")[1])
        self.ws.merge_range(r1, c1, r2, c2, "", self.b.fmt(nf, **style))
        self.merged.append(rng)
        rec = self.fx(rng.split(":")[0], formula, value, nf, **kw)
        rec["merged"] = rng
        return rec

    def constant_over_formula(self, addr, value, nf, pattern_formula, pattern_value, **style):
        """A number typed over one cell of a formula column (formula inconsistency)."""
        rec = self.v(addr, value, nf, **style)
        rec["formula_inconsistency"] = {"column_formula": pattern_formula, "value_by_column_formula": jv(pattern_value),
                                        "display_by_column_formula": show_x(pattern_value, nf)}
        return rec

    def share(self, rng: str):
        """Turn the formulas already written in rng (one column or row) into one shared formula, as Excel does."""
        a, z = rng.split(":")
        (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(z)
        cells = [xl_rowcol_to_cell(r, c) for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]
        si = len(self.b.shared)
        self.b.shared.append({"sheet": self.name, "ref": rng, "master": cells[0], "children": cells[1:], "si": si})
        for i, ad in enumerate(cells):
            rec = self.cells[xl_cell_to_rowcol(ad)]
            rec["shared_formula"] = {"si": si, "ref": rng, "role": "master" if i == 0 else "child",
                                     "formula_text_in_xml": rec["formula"][1:] if i == 0 else None}

    def spill(self, rng: str, formula: str, values: list[list], nf=None, *, meaning: str, excel_formula: str,
              recalc_values: list[list] | None = None, **style):
        """Dynamic array formula in the top-left cell of rng; the spilled values are stored in the other cells."""
        a, z = rng.split(":")
        (r1, c1), (r2, c2) = xl_cell_to_rowcol(a), xl_cell_to_rowcol(z)
        assert len(values) == r2 - r1 + 1 and all(len(v) == c2 - c1 + 1 for v in values)
        f = self.b.fmt(nf, **style)
        self.ws.write_dynamic_array_formula(r1, c1, r2, c2, formula, f, cache(values[0][0]))
        rec = {"addr": a, "type": kind(values[0][0]), "value": jv(values[0][0]), "display": show_x(values[0][0], nf),
               "formula": formula, "formula_as_shown_in_excel": excel_formula, "refs": self._refs(formula),
               "dynamic_array": {"spill_range": rng}, "_meaning": meaning}
        if nf is not None:
            rec["number_format"] = nf
        self.cells[(r1, c1)] = rec
        for i, row in enumerate(values):
            for j, v in enumerate(row):
                if i == 0 and j == 0:
                    continue
                ad = xl_rowcol_to_cell(r1 + i, c1 + j)
                self.ws.write(r1 + i, c1 + j, cache(v), f)
                self.cells[(r1 + i, c1 + j)] = {"addr": ad, "type": kind(v), "value": jv(v), "display": show_x(v, nf),
                                                "spilled_from": a, **({"number_format": nf} if nf else {})}
        if recalc_values:
            for i, row in enumerate(recalc_values):
                for j, v in enumerate(row):
                    cell = self.cells[(r1 + i, c1 + j)]
                    if v != values[i][j]:
                        cell.update({"stale": True, "value_if_recalculated": jv(v), "display_if_recalculated": show_x(v, nf)})
        return rec


def header(s: XSheet, addr: str, names: list[str]):
    s.row(addr, names, **HDR)


# ---- A: Knowledge / Text ----------------------------------------------------------------------------------------

def a1(out):
    b = XBook(out, "A1_団体傷害保険_保険料のご案内.xlsx", group="Knowledge/Text", level=2,
              title="団体傷害保険 保険料のご案内", plan_days=["D4"],
              description="Tài liệu hướng dẫn phí bảo hiểm tai nạn tập thể: các câu văn trong sheet 「ご案内」 là công thức "
                          "ghép chữ (=\"...\"&TEXT(...)&\"...\") lấy số từ sheet ẩn 「料率」 và hằng số đặt tên; bảng ví dụ "
                          "tính có IFERROR che lỗi #N/A thành chữ 「要確認」 và cột bool là công thức so sánh.",
              route="RAG (văn bản) + Rules (cách tính, bảng hệ số)",
              features=["công thức trả về chữ (câu văn ghép bằng &/TEXT)", "named constant (=0.02)", "named range",
                        "sheet ẩn chứa tham số", "IFERROR che lỗi #N/A", "công thức trả về bool",
                        "chữ so với số trong phép so sánh (\"要確認\">500000 = TRUE)"],
              tool_notes=[])
    s = b.sheet("ご案内")
    p = b.sheet("料率", hidden=True)
    s.widths({"A": 16, "B": 10, "C": 14, "D": 10, "E": 22})
    p.widths({"A": 22, "B": 18, "C": 8})
    p.row("A1", ["項目", "値"], **HDR)
    p.v("A2", "基本保険料（1名・年額）", **BOX)
    p.v("B2", 3600, INT, **BOX)
    p.v("A4", "職種区分表", **BOLD)
    header(p, "A5", ["区分", "内容", "係数"])
    coef = {"A": ("事務・管理", Decimal("1.00")), "B": ("営業・外回り", Decimal("1.25")),
            "C": ("軽作業", Decimal("1.60")), "D": ("建設・高所作業", Decimal("2.20"))}
    for i, (k, (txt, cf)) in enumerate(coef.items()):
        p.row(f"A{6 + i}", [k, txt, cf], [None, None, DEC2], **BOX)
    p.table("T1", "A1:B2", 1, ["項目", "値"], "基本保険料", "Rules", 1, "tham số; named range 基本保険料")
    p.table("T2", "A5:C9", 1, ["区分", "内容", "係数"], "職種区分表", "Rules", 4)
    b.xname("基本保険料", "料率!$B$2", "range")
    b.xname("事務手数料率", "0.02", "constant", note="hằng số đặt tên: không nằm trong ô nào")
    fee = Decimal("0.02")
    s.v("A1", "団体傷害保険　保険料のご案内（2026年度）", **{"bold": True, "font_size": 13})
    s.v("A3", "1. 保険料の計算方法", **BOLD)
    t4 = "保険料は、加入者1名あたりの基本保険料3,600円に、職種区分の係数と加入人数を掛けて計算します。"
    s.fx("A4", '="保険料は、加入者1名あたりの基本保険料"&TEXT(基本保険料,"#,##0")&"円に、職種区分の係数と加入人数を掛けて計算します。"',
         t4, meaning="câu văn ghép chữ: số 3,600 lấy từ named range 基本保険料 (料率!B2)")
    s.fx("A5", '="職種区分は"&COUNTA(料率!A6:A9)&"区分あり、係数は"&TEXT(MIN(料率!C6:C9),"0.00")&"〜"&TEXT(MAX(料率!C6:C9),"0.00")&"です。"',
         "職種区分は4区分あり、係数は1.00〜2.20です。", meaning="câu văn: số区分 và khoảng hệ số lấy từ bảng 職種区分表")
    s.fx("A6", '="事務手数料として、保険料に"&TEXT(事務手数料率,"0%")&"を加算します（1円未満四捨五入）。"',
         "事務手数料として、保険料に2%を加算します（1円未満四捨五入）。", meaning="câu văn: tỷ lệ phí lấy từ named constant 事務手数料率")
    s.v("A7", "区分表にない職種は個別審査となり、計算例では「要確認」と表示されます。")
    s.region("A3:A7", "rule_text", "RAG", "A4–A6 là công thức trả về chữ: giá trị lưu là câu hoàn chỉnh; công thức chứa quy tắc")
    s.v("A9", "2. 計算例", **BOLD)
    header(s, "A10", ["職種区分", "加入人数", "年間保険料", "50万円超", "備考"])
    rows = [("A", 120), ("B", 45), ("D", 80), ("E", 5)]
    total = Decimal(0)
    for i, (k, n) in enumerate(rows):
        r = 11 + i
        s.v(f"A{r}", k, **BOX)
        s.v(f"B{r}", n, INT, **BOX)
        if k in coef:
            prem = rnd(Decimal(3600) * coef[k][1] * n * (1 + fee))
            total += prem
        else:
            prem = "要確認"
        s.fx(f"C{r}", f"=IFERROR(ROUND(基本保険料*VLOOKUP(A{r},料率!$A$6:$C$9,3,FALSE)*B{r}*(1+事務手数料率),0),\"要確認\")",
             prem, INT, meaning="年間保険料 = 基本保険料 × 係数(VLOOKUP) × 人数 × (1+事務手数料率); IFERROR đổi #N/A thành 「要確認」",
             note="" if k in coef else "VLOOKUP không thấy 区分 E → #N/A bị IFERROR che thành chữ 「要確認」", **BOX)
        flag = True if isinstance(prem, str) else prem > 500000
        s.fx(f"D{r}", f"=C{r}>500000", flag, meaning="bool: 年間保険料 > 500,000",
             note="" if k in coef else "C14 là chữ 「要確認」; Excel / LibreOffice coi chữ lớn hơn mọi số nên kết quả TRUE dù không có số tiền",
             **BOX)
    s.v("E14", "区分表にない職種", **BOX)
    s.fx("A16", '="計算例の保険料合計は"&TEXT(SUM(C11:C14),"#,##0")&"円です（要確認分を除く）。"',
         f"計算例の保険料合計は{int(total):,}円です（要確認分を除く）。", meaning="câu văn: tổng C11:C14 (SUM bỏ qua chữ 要確認)")
    s.table("T1", "A10:E14", 1, ["職種区分", "加入人数", "年間保険料", "50万円超", "備考"], "計算例", "Rules", 4,
            "C14 = 「要確認」 (lỗi bị che), D14 = TRUE do so chữ với số")
    b.meta["tool_notes"] = [
        "A4–A6, A16 là công thức trả về chữ: openpyxl(data_only=False) trả chuỗi công thức (=\"保険料は…\"&TEXT(基本保険料,\"#,##0\")&…); data_only=True, pandas, python-calamine trả câu hoàn chỉnh đã lưu. Cho RAG dùng câu đã lưu; quy tắc (số lấy từ đâu) chỉ có trong công thức.",
        "事務手数料率 là named constant (refers_to = 0.02, không trỏ vào ô nào): openpyxl wb.defined_names['事務手数料率'].attr_text = '0.02'; pandas / calamine không đọc tên.",
        "C14: VLOOKUP không thấy 区分 E → #N/A, IFERROR đổi thành chữ 「要確認」: mọi công cụ trả chuỗi '要確認', không ai biết đã có lỗi; cột 年間保険料 lẫn kiểu (số + chữ).",
        "D14 = C14>500000 trả TRUE vì chữ luôn lớn hơn số (Excel và LibreOffice đều vậy; LibreOffice tính lại cũng ra TRUE): bool sai nghĩa nghiệp vụ, đúng theo công thức.",
        "Sheet 「料率」 bị ẩn nhưng là nguồn của mọi số trong câu văn: openpyxl sheet_state='hidden', calamine sheets_metadata có visible; pandas không báo.",
    ]
    return b.close()


def a2(out):
    b = XBook(out, "A2_低圧電力需給約款_料金編.xlsx", group="Knowledge/Text", level=4,
              title="低圧電力需給約款 料金編（抜粋）", plan_days=["D4", "D5"],
              description="Điều khoản cung cấp điện (phần giá): mỗi điều là ô gộp, câu chữ là công thức ghép số lấy qua liên kết "
                          "ngoài tới 「電力料金単価マスタ.xlsx」 (file nguồn KHÔNG có trong bộ); ô 確認日 = TODAY(), 最終更新 = NOW(), "
                          "適用料金 = IF(TODAY()>=改定日, …) đã lưu ngày 2026/03/15 nên giá trị lưu là bảng giá cũ.",
              route="RAG (điều khoản) + Rules (ví dụ tính)",
              features=["liên kết ngoài thật (xl/externalLinks), file nguồn vắng mặt", "công thức trả về chữ lấy số từ file khác",
                        "TODAY() / NOW() giá trị lưu từ ngày cố định", "IF(TODAY()>=…) đổi kết quả khi tính lại",
                        "named range ở sheet ẩn", "ô gộp chứa công thức", "chuỗi phụ thuộc file ngoài → ví dụ tính → tổng"],
              tool_notes=[])
    src = "電力料金単価マスタ.xlsx"
    unit = {"C2": 1210, "C3": Decimal("28.45"), "C4": Decimal("26.10"), "C5": Decimal("-1.52")}
    n = b.external(src, "単価", unit, present_in_set=False,
                   note="File nguồn không có trong bộ. Giá trị trong externalLink1.xml (cache) = giá trị lưu trong ô.")
    s = b.sheet("料金編")
    st = b.sheet("設定", hidden=True)
    st.v("A1", "改定日", **BOX)
    st.v("B1", dt.date(2026, 4, 1), DATE, **BOX)
    b.xname("改定日", "設定!$B$1", "range")
    s.widths({"A": 12, "B": 18, "C:H": 10})
    s.m("A1:H1", "低圧電力需給約款　料金編（抜粋）", **{"bold": True, "font_size": 13})
    saved = dt.date(2026, 3, 15)
    s.v("A2", "確認日", **BOX)
    s.fx("B2", "=TODAY()", saved, DATE, rule={"kind": "today"}, meaning="ngày mở file (volatile); giá trị lưu là ngày lưu 2026/03/15", **BOX)
    s.v("A3", "適用料金", **BOX)
    s.fx("B3", '=IF(TODAY()>=改定日,"2026年4月改定料金","2025年度料金")', "2025年度料金",
         rule={"kind": "if_today_ge", "date": "2026-04-01", "then": "2026年4月改定料金", "else": "2025年度料金"},
         meaning="bảng giá đang áp dụng theo ngày hôm nay so với 改定日 (設定!B1)", **BOX)
    s.v("A4", "最終更新", **BOX)
    s.fx("B4", "=NOW()", dt.datetime(2026, 3, 15, 17, 42), DTM, rule={"kind": "now"},
         meaning="ngày giờ mở file (volatile)", **BOX)
    s.m("A6:H7", "第1条（適用）　この料金編は、低圧で電気の供給を受けるお客さまの料金に適用します。"
                 "料金の単価は別ファイル「電力料金単価マスタ」に定めます。", **WRAP, border=1)
    x = f"'[{n}]単価'!"
    s.mx("A8:H9", f'="第2条（基本料金）　基本料金は、契約電力1キロワットにつき"&TEXT({x}C2,"#,##0")&"円とします。"',
         "第2条（基本料金）　基本料金は、契約電力1キロワットにつき1,210円とします。",
         meaning="điều khoản: số lấy từ file ngoài 電力料金単価マスタ.xlsx 単価!C2", **WRAP, border=1)
    s.mx("A10:H11", f'="第3条（電力量料金）　電力量料金単価は、1キロワット時につき夏季"&TEXT({x}C3,"0.00")&"円、その他季"&TEXT({x}C4,"0.00")&"円とします。"',
         "第3条（電力量料金）　電力量料金単価は、1キロワット時につき夏季28.45円、その他季26.10円とします。",
         meaning="điều khoản: 2 đơn giá lấy từ file ngoài 単価!C3, C4", **WRAP, border=1)
    s.mx("A12:H13", f'="第4条（燃料費調整）　燃料費調整単価は"&TEXT({x}C5,"0.00")&"円／kWhとし、毎月見直します。"',
         "第4条（燃料費調整）　燃料費調整単価は-1.52円／kWhとし、毎月見直します。",
         meaning="điều khoản: đơn giá điều chỉnh nhiên liệu từ file ngoài 単価!C5 (số âm)", **WRAP, border=1)
    s.m("A14:H15", "第5条（支払期日）　料金は、検針日の翌日から起算して30日以内にお支払いいただきます。", **WRAP, border=1)
    s.region("A6:H15", "rule_text", "RAG", "A8, A10, A12 là công thức ghép chữ với số từ file ngoài; A6, A14 là chữ thường")
    s.v("A17", "計算例（夏季・契約電力50kW・使用量12,000kWh）", **BOLD)
    v18, v19, v20 = 50 * 1210, 12000 * Decimal("28.45"), 12000 * Decimal("-1.52")
    for r, lab, f, v, mean in [(18, "基本料金", f"=50*{x}C2", v18, "基本料金 = 50kW × 単価!C2 (file ngoài)"),
                               (19, "電力量料金", f"=12000*{x}C3", v19, "電力量料金 = 12,000kWh × 単価!C3 (file ngoài)"),
                               (20, "燃料費調整額", f"=12000*{x}C5", v20, "燃料費調整額 = 12,000kWh × 単価!C5 (file ngoài, âm)")]:
        s.v(f"A{r}", lab, **BOX)
        s.fx(f"D{r}", f, v, INT, meaning=mean, **BOX)
    s.v("A21", "合計（税抜）", **BOX)
    s.fx("D21", "=SUM(D18:D20)", v18 + v19 + v20, INT, meaning="合計 = 基本料金 + 電力量料金 + 燃料費調整額", **BOX)
    s.table("T1", "A18:D21", 0, ["項目", "金額"], "計算例", "Rules", 4, "không có dòng header; D21 là tổng")
    s.region("A2:B4", "header_kv", "ignore", "B2, B4 volatile (ngày mở file); B3 đổi theo ngày")
    b.meta["tool_notes"] = [
        "Liên kết ngoài thật: xl/externalLinks/externalLink1.xml + rels Target='電力料金単価マスタ.xlsx' (TargetMode External). openpyxl(data_only=False) trả công thức dạng ='[1]単価'!C2 trong chuỗi (chỉ số [1], không có tên file); tên file nằm ở wb._external_links[0].file_link.Target. pandas / calamine trả giá trị lưu, không biết có liên kết.",
        "File nguồn vắng mặt: mọi công cụ đọc (openpyxl data_only, pandas, calamine) vẫn trả giá trị lưu. LibreOffice --convert-to (chế độ luôn tính lại) KHÔNG mở file nguồn, dùng bảng cache trong externalLink1.xml → ra cùng số; ở chế độ không tính lại dùng giá trị lưu trong ô. Excel thật: hỏi cập nhật liên kết; nếu cập nhật mà không thấy file thì báo lỗi và giữ giá trị cũ.",
        "B2 = TODAY(), B4 = NOW(): giá trị lưu là 2026/03/15 (17:42). openpyxl data_only / pandas / calamine trả ngày lưu; LibreOffice tính lại ra ngày hôm nay.",
        "B3 = IF(TODAY()>=改定日,…): giá trị lưu 「2025年度料金」 (lưu trước 2026/04/01); tính lại vào ngày kiểm (sau 2026/04/01) ra 「2026年4月改定料金」. Đây là trường hợp giá trị lưu ≠ tính lại mà không có gì sai trong file.",
        "Câu điều khoản (A8, A10, A12) là công thức nằm ở ô trái-trên của vùng gộp A:H qua 2 dòng: data_only cho câu hoàn chỉnh; nếu file nguồn đổi giá thì câu trong RAG sẽ cũ cho tới khi cập nhật liên kết.",
        "Sheet 「設定」 ẩn chứa 改定日 (named range): pandas không báo sheet ẩn.",
    ]
    return b.close()


# ---- B: Structured ----------------------------------------------------------------------------------------------

def b1(out):
    b = XBook(out, "B1_送風機_部品構成表.xlsx", group="Structured", level=1, title="小型送風機 部品構成表（BOM）",
              plan_days=["D4"],
              description="Bảng định mức vật tư (BOM) của quạt thổi cỡ nhỏ: 1 sheet, 1 bảng từ A1, 20 dòng; cột 金額 và 構成比 "
                          "là công thức điền xuống, lưu dạng shared formula như Excel (chỉ ô đầu có chữ công thức), 構成比 "
                          "dùng tham chiếu tuyệt đối + tương đối ($E$2:$E$21 và E2).",
              route="DB", features=["1 sheet, 1 bảng từ A1", "shared formula (<f t=\"shared\">)", "tham chiếu tuyệt đối / tương đối trộn",
                                    "%"], tool_notes=[])
    s = b.sheet("部品構成表")
    s.widths({"A": 10, "B": 16, "C": 6, "D": 9, "E": 10, "F": 8})
    header(s, "A1", ["品番", "部品名", "員数", "単価", "金額", "構成比"])
    parts = [("FB-M01", "モーター", 1, 2480), ("FB-F02", "ファン羽根", 1, 365), ("FB-C03", "ケース上", 1, 410),
             ("FB-C04", "ケース下", 1, 430), ("FB-G05", "前面ガード", 1, 220), ("FB-G06", "後面ガード", 1, 205),
             ("FB-S07", "スイッチ", 1, 145), ("FB-K08", "電源コード", 1, 190), ("FB-N09", "ネジM4", 12, 3),
             ("FB-N10", "ネジM3", 8, 2), ("FB-W11", "ワッシャー", 12, 1), ("FB-R12", "防振ゴム", 4, 18),
             ("FB-P13", "制御基板", 1, 860), ("FB-E14", "コンデンサ", 2, 42), ("FB-L15", "銘板ラベル", 1, 12),
             ("FB-D16", "取扱説明書", 1, 35), ("FB-B17", "化粧箱", 1, 120), ("FB-B18", "緩衝材", 2, 28),
             ("FB-T19", "脚部", 1, 260), ("FB-H20", "首振りギア", 1, 175)]
    tot = sum(q * p for _, _, q, p in parts)
    for i, (code, name, q, p) in enumerate(parts):
        r = 2 + i
        s.row(f"A{r}", [code, name, q, p], [None, None, INT, INT], **BOX)
        s.fx(f"E{r}", f"=C{r}*D{r}", q * p, INT, meaning="金額 = 員数 × 単価", **BOX)
        s.fx(f"F{r}", f"=E{r}/SUM($E$2:$E$21)", Decimal(q * p) / tot, PCT1, meaning="構成比 = 金額 / 金額合計 (tuyệt đối $E$2:$E$21)", **BOX)
    s.share("E2:E21")
    s.share("F2:F21")
    s.table("T1", "A1:F21", 1, ["品番", "部品名", "員数", "単価", "金額", "構成比"], "部品構成表", "DB", 20,
            "E, F là shared formula: trong XML chỉ E2 / F2 có chữ công thức")
    b.meta["tool_notes"] = []
    return b.close()


def b2(out):
    b = XBook(out, "B2_給与計算一覧_2026年6月.xlsx", group="Structured", level=2, title="給与計算一覧（2026年6月分）",
              plan_days=["D4", "D5"],
              description="Bảng tính lương tháng: sheet 「社員マスタ」 là bảng tra cứu, sheet 「給与計算」 lấy 氏名 / 等級 / 基本給 bằng "
                          "VLOOKUP bọc IFERROR (mã E099 không có trong master → 「未登録」 / 0), 役職手当 bằng CHOOSE theo 等級, cột bool "
                          "残業45h超; các cột điền xuống lưu dạng shared formula; một ô 残業代 bị gõ đè số tay lên cột công thức.",
              route="DB", features=["bảng tra cứu → bảng giao dịch (VLOOKUP)", "IFERROR che #N/A", "CHOOSE", "công thức trả về bool",
                                    "công thức trả về chữ", "shared formula", "tham chiếu trộn ($A4)",
                                    "số gõ đè lên cột công thức (formula inconsistency)", "header ở dòng 3"],
              tool_notes=[])
    m = b.sheet("社員マスタ")
    m.widths({"A": 10, "B": 12, "C": 6, "D": 10})
    header(m, "A1", ["社員番号", "氏名", "等級", "基本給"])
    emp = [("E001", "青木 透", 4, 412000), ("E002", "石田 薫", 3, 356000), ("E003", "上野 誠", 2, 298000),
           ("E004", "江口 舞", 1, 245000), ("E005", "大川 拓", 2, 305000), ("E006", "金子 遥", 1, 238000),
           ("E007", "木下 亮", 3, 349000), ("E008", "工藤 杏", 1, 241000)]
    for i, e in enumerate(emp):
        m.row(f"A{2 + i}", list(e), [None, None, None, INT], **BOX)
    m.table("T1", "A1:D9", 1, ["社員番号", "氏名", "等級", "基本給"], "社員マスタ", "DB", 8, "bảng tra cứu")
    s = b.sheet("給与計算")
    s.widths({"A": 9, "B": 10, "C": 6, "D": 10, "E": 9, "F": 8, "G": 9, "H": 10, "I": 8})
    s.v("A1", "2026年6月分 給与計算", **{"bold": True, "font_size": 12})
    cols = ["社員番号", "氏名", "等級", "基本給", "役職手当", "残業時間", "残業代", "支給額", "45h超"]
    header(s, "A3", cols)
    ids = ["E001", "E002", "E003", "E004", "E005", "E006", "E007", "E008", "E099"]
    hours = [12, 48, 20, 5, 30, 0, 51, 16, 3]
    allow = {1: 0, 2: 15000, 3: 30000, 4: 50000}
    master = {e[0]: e for e in emp}
    tot = {"D": 0, "E": 0, "G": 0, "H": 0}
    lk = "社員マスタ!$A$2:$D$9"
    for i, (eid, h) in enumerate(zip(ids, hours)):
        r = 4 + i
        e = master.get(eid)
        s.v(f"A{r}", eid, **BOX)
        s.fx(f"B{r}", f'=IFERROR(VLOOKUP($A{r},{lk},2,FALSE),"未登録")', e[1] if e else "未登録",
             meaning="氏名 = 社員マスタ から社員番号で検索 (không thấy → 「未登録」)", **BOX)
        g = e[2] if e else 0
        base = e[3] if e else 0
        s.fx(f"C{r}", f"=IFERROR(VLOOKUP($A{r},{lk},3,FALSE),0)", g, meaning="等級 = 社員マスタ から検索 (không thấy → 0)", **BOX)
        s.fx(f"D{r}", f"=IFERROR(VLOOKUP($A{r},{lk},4,FALSE),0)", base, INT, meaning="基本給 = 社員マスタ から検索 (không thấy → 0)", **BOX)
        a = allow.get(g, 0)
        s.fx(f"E{r}", f"=IF(C{r}=0,0,CHOOSE(C{r},0,15000,30000,50000))", a, INT,
             meaning="役職手当 = CHOOSE(等級; 1→0, 2→15,000, 3→30,000, 4→50,000)", **BOX)
        s.v(f"F{r}", h, INT, **BOX)
        ot = int(rnd(Decimal(base) / 160 * Decimal("1.25") * h))
        if eid == "E005":
            typed = 70000
            s.constant_over_formula(f"G{r}", typed, INT, f"=ROUND(D{r}/160*1.25*F{r},0)", ot, **BOX)
            b.relation(f"給与計算!G{r}", [f"給与計算!D{r}", f"給与計算!F{r}"],
                       "残業代 theo công thức của cột = ROUND(基本給/160×1.25×残業時間,0); ô này là số gõ tay 70,000 (công thức sẽ ra "
                       f"{ot:,})", formula=None, relation_without_formula=True, dependency_depth=None,
                       difference={"typed": typed, "by_column_formula": ot, "diff": typed - ot})
            ot = typed
        else:
            s.fx(f"G{r}", f"=ROUND(D{r}/160*1.25*F{r},0)", ot, INT, meaning="残業代 = ROUND(基本給 / 160 × 1.25 × 残業時間, 0)", **BOX)
        s.fx(f"H{r}", f"=D{r}+E{r}+G{r}", base + a + ot, INT, meaning="支給額 = 基本給 + 役職手当 + 残業代", **BOX)
        s.fx(f"I{r}", f"=F{r}>45", h > 45, meaning="bool: 残業時間 > 45", **BOX)
        tot["D"] += base
        tot["E"] += a
        tot["G"] += ot
        tot["H"] += base + a + ot
    s.v("A13", "合計", **BOX)
    for c in "DEGH":
        s.fx(f"{c}13", f"=SUM({c}4:{c}12)", tot[c], INT, meaning=f"合計 {cols['ABCDEFGHI'.index(c)]}", **BOX)
    for c in "BCDEHI":
        s.share(f"{c}4:{c}12")
    s.share("G4:G7")
    s.share("G9:G12")
    s.table("T1", "A3:I12", 1, cols, "給与計算", "DB", 9, "dòng 13 là tổng; E099 không có trong master; G8 là số gõ tay")
    s.region("A13:I13", "total", "ignore", "dòng tổng")
    b.table_relations.append({"lookup_table": "社員マスタ!A1:D9", "key": "社員番号", "transaction_table": "給与計算!A3:I12",
                              "key_column": "給与計算!A4:A12", "via": "VLOOKUP (IFERROR)", "looked_up": ["氏名", "等級", "基本給"],
                              "unmatched_keys": ["E099"], "note": "E099 không có trong master: IFERROR trả 「未登録」 / 0, không có lỗi hiện ra"})
    b.meta["tool_notes"] = []
    return b.close()


def b3(out):
    months = ["4月", "5月", "6月", "7月", "8月", "9月"]
    b = XBook(out, "B3_電力使用量_上期集計.xlsx", group="Structured", level=3, title="拠点別 電力使用量（2026年度上期）",
              plan_days=["D4", "D5"],
              description="Điện năng tiêu thụ theo cơ sở: 6 sheet tháng (4月〜9月) cùng bố cục, sheet 「上期集計」 cộng bằng tham chiếu 3-D "
                          "SUM('4月:9月'!B3), chọn tháng bằng INDIRECT; đơn giá là tên 電力単価 ở cấp workbook (設定!B2) và một tên "
                          "cùng tên ở cấp sheet 「9月」 (設定!B3, đơn giá mới); chuỗi phụ thuộc tháng → tổng tháng → tổng kỳ → so với năm trước.",
              route="DB (số theo tháng) + Rules (đơn giá)",
              features=["tham chiếu 3-D SUM('4月:9月'!B3)", "INDIRECT (tên sheet ở ô)", "tên cấp sheet và cấp workbook trùng tên",
                        "named range", "chuỗi phụ thuộc ≥3 tầng qua nhiều sheet", "nhiều sheet cùng bố cục", "data validation"],
              tool_notes=[])
    cfg = b.sheet("設定")
    cfg.widths({"A": 16, "B": 10})
    header(cfg, "A1", ["項目", "単価（円/kWh）"])
    cfg.v("A2", "標準単価", **BOX)
    cfg.v("B2", Decimal("27.50"), DEC2, **BOX)
    cfg.v("A3", "9月改定単価", **BOX)
    cfg.v("B3", Decimal("29.00"), DEC2, **BOX)
    cfg.table("T1", "A1:B3", 1, ["項目", "単価（円/kWh）"], "単価", "Rules", 2)
    b.xname("電力単価", "設定!$B$2", "range", note="cấp workbook: dùng ở 4月〜8月")
    b.xname("電力単価", "設定!$B$3", "range", scope="9月", note="cấp sheet 「9月」: cùng tên, trỏ đơn giá mới")
    sites = ["第1工場", "第2工場", "研究棟"]
    use = {"4月": [41200, 28650, 9870], "5月": [43800, 29910, 10240], "6月": [47350, 31480, 11960],
           "7月": [52600, 34720, 13850], "8月": [54180, 35290, 14420], "9月": [48930, 32160, 12310]}
    price = {m: Decimal("29.00") if m == "9月" else Decimal("27.50") for m in months}
    mtot = {}
    for mth in months:
        s = b.sheet(mth)
        s.widths({"A": 10, "B": 14, "C": 14})
        s.v("A1", f"{mth} 電力使用量", **BOLD)
        header(s, "A2", ["拠点", "使用量（kWh）", "電気料金"])
        fees = []
        for i, site in enumerate(sites):
            r = 3 + i
            s.v(f"A{r}", site, **BOX)
            s.v(f"B{r}", use[mth][i], INT, **BOX)
            fee = int(rnd(use[mth][i] * price[mth]))
            fees.append(fee)
            s.fx(f"C{r}", f"=ROUND(B{r}*電力単価,0)", fee, INT,
                 meaning="電気料金 = 使用量 × 電力単価" + (" (tên cấp sheet 9月 → 設定!B3)" if mth == "9月" else " (tên cấp workbook → 設定!B2)"),
                 **BOX)
        s.v("A6", "合計", **BOX)
        s.fx("B6", "=SUM(B3:B5)", sum(use[mth]), INT, meaning=f"{mth} 使用量合計", **BOX)
        s.fx("C6", "=SUM(C3:C5)", sum(fees), INT, meaning=f"{mth} 電気料金合計", **BOX)
        mtot[mth] = (use[mth], fees)
        s.table("T1", "A2:C5", 1, ["拠点", "使用量（kWh）", "電気料金"], f"{mth}", "DB", 3, "dòng 6 là tổng")
    sm = b.sheet("上期集計")
    sm.widths({"A": 22, "B": 16, "C": 16})
    sm.v("A1", "上期（4月〜9月）電力集計", **{"bold": True, "font_size": 12})
    header(sm, "A3", ["拠点", "使用量合計（kWh）", "電気料金合計"])
    tu = tf = 0
    for i, site in enumerate(sites):
        r = 4 + i
        sm.v(f"A{r}", site, **BOX)
        u = sum(mtot[m][0][i] for m in months)
        f = sum(mtot[m][1][i] for m in months)
        tu, tf = tu + u, tf + f
        sm.fx(f"B{r}", f"=SUM('4月:9月'!B{3 + i})", u, INT, meaning=f"{site} 使用量: 3-D cộng ô B{3 + i} của 6 sheet 4月〜9月", **BOX)
        sm.fx(f"C{r}", f"=SUM('4月:9月'!C{3 + i})", f, INT, meaning=f"{site} 電気料金: 3-D cộng ô C{3 + i} của 6 sheet 4月〜9月", **BOX)
    sm.v("A7", "合計", **BOX)
    sm.fx("B7", "=SUM(B4:B6)", tu, INT, meaning="上期 使用量合計", **BOX)
    sm.fx("C7", "=SUM(C4:C6)", tf, INT, meaning="上期 電気料金合計", **BOX)
    sm.v("A9", "前年同期 電気料金", **BOX)
    prev = 13650000
    sm.v("B9", prev, INT, **BOX)
    sm.v("A10", "前年比", **BOX)
    sm.fx("B10", "=C7/B9", Decimal(tf) / prev, PCT1, meaning="前年比 = 上期電気料金合計 / 前年同期", **BOX)
    sm.v("A12", "月を選択", **BOX)
    sm.v("B12", "7月", **BOX)
    sm.validation("B12", months)
    sm.v("A13", "選択月の使用量合計", **BOX)
    sm.fx("B13", "=INDIRECT(\"'\"&B12&\"'!B6\")", sum(use["7月"]), INT, resolved=["7月!B6"],
          meaning="INDIRECT: tên sheet lấy từ B12 (「7月」) → '7月'!B6", **BOX)
    sm.v("A14", "選択月の電気料金", **BOX)
    sm.fx("B14", "=INDIRECT(\"'\"&B12&\"'!C6\")", sum(mtot["7月"][1]), INT, resolved=["7月!C6"],
          meaning="INDIRECT: '7月'!C6", **BOX)
    sm.table("T1", "A3:C6", 1, ["拠点", "使用量合計（kWh）", "電気料金合計"], "上期集計", "DB", 3, "dòng 7 là tổng; B4:C6 là 3-D SUM")
    sm.region("A9:B14", "kpi", "Rules", "前年比 và ô chọn tháng (INDIRECT)")
    b.meta["tool_notes"] = []
    return b.close()


def b4(out):
    b = XBook(out, "B4_保険契約台帳_集計.xlsx", group="Structured", level=4, title="損害保険 契約台帳と集計",
              plan_days=["D4"], calc={"mode": "manual"},
              description="Sổ hợp đồng bảo hiểm phi nhân thọ + sheet tổng hợp: UNIQUE / FILTER / SORT (mảng động, spill), LET, "
                          "COUNTA trên tên động OFFSET; file lưu ở chế độ tính tay (calcMode=manual) sau khi sửa phí của 1 hợp "
                          "đồng nên các ô tổng hợp đang lưu số CŨ (stale).",
              route="DB (sổ hợp đồng) + Rules (cách tổng hợp)",
              features=["mảng động UNIQUE / FILTER / SORT (spill)", "LET", "OFFSET trong tên (dynamic named range)", "named formula",
                        "giá trị lưu cũ (stale, calcMode=manual)", "SUMIF / SUMIFS / COUNTIF"],
              tool_notes=[])
    s = b.sheet("契約一覧")
    s.widths({"A": 12, "B": 22, "C": 10, "D": 12, "E": 11, "F": 6})
    cols = ["証券番号", "契約者", "種目", "年間保険料", "始期日", "状態"]
    header(s, "A1", cols)
    data = [("K-26001", "（架空）朝霧食品株式会社", "火災", 186000, dt.date(2026, 4, 1), "有効"),
            ("K-26002", "（架空）川端運輸有限会社", "自動車", 412000, dt.date(2026, 4, 1), "有効"),
            ("K-26003", "（架空）北原歯科医院", "賠償責任", 58000, dt.date(2026, 4, 10), "有効"),
            ("K-26004", "（架空）東雲工業株式会社", "火災", 275000, dt.date(2026, 4, 15), "解約"),
            ("K-26005", "（架空）南風ホテル株式会社", "賠償責任", 132000, dt.date(2026, 4, 20), "有効"),
            ("K-26006", "（架空）白樺建設株式会社", "傷害", 168000, dt.date(2026, 5, 1), "有効"),
            ("K-26007", "（架空）若葉保育園", "傷害", 74000, dt.date(2026, 5, 1), "有効"),
            ("K-26008", "（架空）青山精機株式会社", "火災", 221000, dt.date(2026, 5, 8), "有効"),
            ("K-26009", "（架空）星野商店", "自動車", 96000, dt.date(2026, 5, 12), "解約"),
            ("K-26010", "（架空）緑川農園", "火災", 64000, dt.date(2026, 5, 15), "有効"),
            ("K-26011", "（架空）鈴蘭介護サービス", "賠償責任", 88000, dt.date(2026, 5, 20), "有効"),
            ("K-26012", "（架空）大和田モータース", "自動車", 305000, dt.date(2026, 5, 25), "有効")]
    changed_row, old_prem, new_prem = 7, 168000, 182000  # K-26006 premium amended after the last calculation
    for i, d in enumerate(data):
        r = 2 + i
        vals = list(d)
        if r == changed_row:
            vals[3] = new_prem
        s.row(f"A{r}", vals, [None, None, None, INT, DATE, None], **BOX)
    s.comment(f"D{changed_row}", "5/28 保険料訂正 168,000→182,000（再計算前に保存）")
    s.table("T1", "A1:F13", 1, cols, "契約一覧", "DB", 12, "D7 đã sửa sau lần tính cuối (comment)")
    last = 1 + len(data)
    b.xname("証券範囲", "OFFSET(契約一覧!$A$2,0,0,COUNTA(契約一覧!$A:$A)-1,1)", "formula",
            deps=[f"契約一覧!A2:A{last}"], note="named formula: vùng động bằng OFFSET + COUNTA (đọc lúc chạy = 契約一覧!A2:A13)")
    old = [list(d) for d in data]
    new = [list(d) for d in data]
    new[changed_row - 2][3] = new_prem
    t = b.sheet("集計")
    t.widths({"A": 18, "B": 12, "C": 2, "D": 10, "E": 22, "F": 8, "G": 10, "H": 2, "I": 10})
    t.v("A1", "契約集計（2026年5月末）", **{"bold": True, "font_size": 12})
    t.v("A3", "契約件数", **BOX)
    t.fx("B3", "=COUNTA(証券範囲)", len(data), INT, resolved=[f"契約一覧!A2:A{last}"],
         meaning="契約件数 = COUNTA(証券範囲); 証券範囲 = OFFSET(...) tính lúc chạy → 契約一覧!A2:A13", **BOX)

    def act(rows, kind_=None):
        return [d[3] for d in rows if d[5] == "有効" and (kind_ is None or d[2] == kind_)]

    t.v("A4", "保険料合計（有効）", **BOX)
    rng = f"契約一覧!$D$2:$D${last}"
    st = f"契約一覧!$F$2:$F${last}"
    t.fx("B4", f'=SUMIF({st},"有効",{rng})', sum(act(old)), INT, recalc=sum(act(new)),
         meaning="保険料合計（有効）= SUMIF(状態=有効)", **BOX)
    t.v("A5", "平均保険料（有効）", **BOX)
    avg_o, avg_n = rnd(Decimal(sum(act(old))) / len(act(old))), rnd(Decimal(sum(act(new))) / len(act(new)))
    t.fx("B5", f'=_xlfn.LET(_xlpm.total,SUMIF({st},"有効",{rng}),_xlpm.n,COUNTIF({st},"有効"),ROUND(_xlpm.total/_xlpm.n,0))',
         avg_o, INT, recalc=avg_n, meaning="平均保険料 = LET(total=SUMIF, n=COUNTIF, ROUND(total/n,0))",
         rel={"formula_as_shown_in_excel": f'=LET(total,SUMIF({st},"有効",{rng}),n,COUNTIF({st},"有効"),ROUND(total/n,0))'}, **BOX)
    t.v("A7", "種目", **HDR)
    t.v("B7", "保険料（有効）", **HDR)
    kinds = list(dict.fromkeys(d[2] for d in data))
    t.spill(f"A8:A{7 + len(kinds)}", f"=_xlfn.UNIQUE(契約一覧!C2:C{last})", [[k] for k in kinds], meaning="UNIQUE 種目 (spill)",
            excel_formula=f"=UNIQUE(契約一覧!C2:C{last})", **BOX)
    for i, k in enumerate(kinds):
        r = 8 + i
        t.fx(f"B{r}", f'=SUMIFS({rng},契約一覧!$C$2:$C${last},A{r},{st},"有効")', sum(act(old, k)), INT, recalc=sum(act(new, k)),
             meaning=f"保険料（有効）of 種目 ở A{r} (ô spill của UNIQUE)", **BOX)
    t.v("D7", "解約契約", **HDR)
    canc = [d[:4] for d in data if d[5] == "解約"]
    t.spill(f"D8:G{7 + len(canc)}", f'=_xlfn._xlws.FILTER(契約一覧!A2:D{last},契約一覧!F2:F{last}="解約")',
            [list(c) for c in canc], INT, meaning="FILTER: hợp đồng 状態=解約 (spill 4 cột)",
            excel_formula=f'=FILTER(契約一覧!A2:D{last},契約一覧!F2:F{last}="解約")', **BOX)
    t.v("I7", "有効契約の保険料（高い順）", **HDR)
    so, sn = sorted(act(old), reverse=True), sorted(act(new), reverse=True)
    t.spill(f"I8:I{7 + len(so)}", f'=_xlfn._xlws.SORT(_xlfn._xlws.FILTER({rng},{st}="有効"),1,-1)', [[v] for v in so], INT,
            recalc_values=[[v] for v in sn], meaning="SORT(FILTER(年間保険料, 状態=有効), giảm dần) (spill; 1 ô stale)",
            excel_formula=f'=SORT(FILTER({rng},{st}="有効"),1,-1)', **BOX)
    t.region("A3:B5", "kpi", "Rules", "B4, B5 stale (giá trị lưu cũ)")
    t.region("A7:I17", "dynamic_arrays", "DB", "A8, D8, I8 là công thức mảng động; các ô còn lại trong vùng spill chỉ có giá trị")
    b.meta["tool_notes"] = []
    return b.close()


# ---- C: Semi-structured -----------------------------------------------------------------------------------------

def c1(out):
    b = XBook(out, "C1_工事出来高請求書_第3回.xlsx", group="Semi-structured", level=1, title="出来高請求書（第3回）",
              plan_days=["D5"],
              description="Hoá đơn theo khối lượng hoàn thành (xây dựng): khối thông tin đầu, 1 bảng 工種; tiểu kế 建築 / 設備 bằng "
                          "SUMIF, dòng 端数調整 là số gõ tay nên tổng in ra ≠ tổng các tiểu kế; tổng thuế được tham chiếu lại ở ô "
                          "tóm tắt đầu trang và ô お振込金額 cuối trang (một số xuất hiện 3 lần).",
              route="JSON", features=["khối thông tin đầu (nhãn: giá trị)", "SUMIF tiểu kế theo 区分", "dòng điều chỉnh gõ tay",
                                      "tổng ≠ cộng tiểu kế (do điều chỉnh)", "một tổng được tham chiếu ở nhiều nơi", "thuế 10%"],
              tool_notes=[])
    s = b.sheet("出来高請求書")
    s.widths({"A": 18, "B": 22, "C": 13, "D": 18, "E": 13, "F": 13})
    s.v("A1", "出来高請求書（第3回）", **{"bold": True, "font_size": 14})
    s.v("A3", "請求先", **BOX)
    s.v("B3", "（架空）北山開発株式会社", **BOX)
    s.v("A4", "工事名", **BOX)
    s.v("B4", "（架空）緑ヶ丘集合住宅新築工事", **BOX)
    s.v("A5", "請求日", **BOX)
    s.v("B5", dt.date(2026, 6, 30), DATE, **BOX)
    s.v("A6", "今回ご請求額（税込）", **BOX)
    cols = ["区分", "工種", "契約金額", "前回までの出来高", "今回出来高", "累計出来高"]
    header(s, "A8", cols)
    items = [("建築", "仮設工事", 8400000, 5880000, 1260000), ("建築", "基礎工事", 21600000, 21600000, 0),
             ("建築", "躯体工事", 64800000, 25920000, 15552000), ("設備", "電気設備工事", 18900000, 2835000, 3780000),
             ("設備", "給排水衛生設備工事", 15200000, 1520000, 3040000), ("設備", "昇降機設備工事", 9600000, 0, 2880000)]
    for i, (k, w, c, prev, cur) in enumerate(items):
        r = 9 + i
        s.row(f"A{r}", [k, w, c, prev, cur], [None, None, INT, INT, INT], **BOX)
        s.fx(f"F{r}", f"=D{r}+E{r}", prev + cur, INT, meaning="累計出来高 = 前回まで + 今回", **BOX)
    sub_a = sum(x[4] for x in items if x[0] == "建築")
    sub_b = sum(x[4] for x in items if x[0] == "設備")
    adj = -3400
    net = sub_a + sub_b + adj
    tax = int(rdown(net * Decimal("0.1")))
    tot = net + tax
    lab = {16: "建築工事 小計（今回）", 17: "設備工事 小計（今回）", 18: "端数調整", 19: "今回請求額（税抜）",
           20: "消費税（10%）", 21: "今回請求額（税込）"}
    for r, t in lab.items():
        s.v(f"D{r}", t, **BOX)
    s.fx("E16", '=SUMIF(A9:A14,"建築",E9:E14)', sub_a, INT, meaning="建築 小計 = SUMIF(区分=建築, 今回出来高)", **BOX)
    s.fx("E17", '=SUMIF(A9:A14,"設備",E9:E14)', sub_b, INT, meaning="設備 小計 = SUMIF(区分=設備, 今回出来高)", **BOX)
    s.v("E18", adj, INT, **BOX)
    s.fx("E19", "=E16+E17+E18", net, INT, meaning="税抜 = 建築小計 + 設備小計 + 端数調整 (E18 là số gõ tay)",
         rel={"subtotal_check": {"sum_of_subtotals": sub_a + sub_b, "printed_total": net, "difference": net - (sub_a + sub_b),
                                 "explained_by": "出来高請求書!E18 (端数調整, số gõ tay, không có công thức)"}}, **BOX)
    s.fx("E20", "=ROUNDDOWN(E19*0.1,0)", tax, INT, meaning="消費税 = 税抜 × 10% (cắt lẻ)", **BOX)
    s.fx("E21", "=E19+E20", tot, INT, meaning="税込 = 税抜 + 消費税", **BOX)
    s.fx("B6", "=E21", tot, INT, meaning="ô tóm tắt đầu trang = E21 (cùng một số, không cộng thêm)",
         rel={"kind": "reference_copy", "same_as": "出来高請求書!E21"}, **BOX)
    s.v("A23", "お振込金額", **BOX)
    s.fx("B23", "=E21", tot, INT, meaning="お振込金額 = E21 (cùng một số, không cộng thêm)",
         rel={"kind": "reference_copy", "same_as": "出来高請求書!E21"}, **BOX)
    s.v("A24", "振込先：（架空）みなと銀行 本店営業部 普通 1234567")
    b.relation("出来高請求書!E18", [], "端数調整 là số gõ tay (không có công thức, không có nguồn): giải thích phần chênh "
               f"{adj:,} giữa 小計 cộng lại ({sub_a + sub_b:,}) và 税抜 in ra ({net:,})", formula=None,
               relation_without_formula=True, dependency_depth=0, kind="manual_adjustment")
    s.table("T1", "A8:F14", 1, cols, "出来高明細", "JSON", 6)
    s.region("A3:B6", "header_kv", "JSON", "B6 = E21 (tham chiếu, không phải số mới)")
    s.region("D16:E21", "totals", "JSON", "E18 là điều chỉnh gõ tay; E16+E17 ≠ E19")
    s.region("A23:B24", "footer", "JSON", "B23 = E21")
    b.meta["tool_notes"] = []
    return b.close()


def c2_source(out):
    b = XBook(out, "C2s_電力料金単価表.xlsx", group="Structured", level=1, title="電力料金単価表（C2 の参照先）",
              plan_days=["D4"],
              description="File nguồn của liên kết ngoài trong C2: 1 bảng đơn giá điện. Giá 昼間 đã được sửa (31.20 → 32.05) SAU khi "
                          "C2 được lưu, nên giá trị lưu trong C2 khác file này.",
              route="DB", features=["nguồn của liên kết ngoài", "1 bảng từ A1", "số 2 chữ số thập phân"], tool_notes=[
                  "Mọi công cụ đọc được giá trị; đây là file nguồn của C2 (xl/externalLinks của C2 trỏ tới tên file này).",
                  "C3 hiện là 32.05; cache trong C2 vẫn là 31.20 (liên kết chưa cập nhật)."])
    s = b.sheet("単価")
    s.widths({"A": 18, "B": 8, "C": 10})
    header(s, "A1", ["区分", "単位", "単価"])
    rows = [("基本料金", "円/kW", Decimal("1150.00")), ("電力量料金（昼間）", "円/kWh", Decimal("32.05")),
            ("電力量料金（夜間）", "円/kWh", Decimal("22.40")), ("電力量料金（休日）", "円/kWh", Decimal("24.80")),
            ("再エネ発電賦課金", "円/kWh", Decimal("3.49"))]
    for i, r in enumerate(rows):
        s.row(f"A{2 + i}", list(r), [None, None, DEC2], **BOX)
    s.table("T1", "A1:C6", 1, ["区分", "単位", "単価"], "単価", "DB", 5)
    return b.close()


def c2(out):
    b = XBook(out, "C2_電気料金請求書_2026年4月分.xlsx", group="Semi-structured", level=2, title="電気料金請求書（2026年4月分）",
              plan_days=["D4"],
              description="Hoá đơn tiền điện 2 sheet: đơn giá lấy qua liên kết ngoài tới 「C2s_電力料金単価表.xlsx」 (có trong bộ, nhưng "
                          "đã đổi giá sau khi lưu → giá trị lưu cũ so với nguồn), 使用量 lấy từ sheet 「使用量明細」 bằng tham chiếu trộn "
                          "($B2), 発行日 = TODAY() và お支払期限 = 発行日+30 lưu từ ngày 2026/05/08.",
              route="JSON", features=["liên kết ngoài thật (file nguồn có trong bộ, đã đổi giá)", "TODAY() lưu ngày cố định",
                                      "ngày phụ thuộc TODAY()", "tham chiếu trộn tuyệt đối / tương đối ($C2, $B2)",
                                      "công thức khác sheet", "ROUNDDOWN", "thuế 10%"], tool_notes=[])
    old = {"C2": Decimal("1150.00"), "C3": Decimal("31.20"), "C4": Decimal("22.40"), "C5": Decimal("24.80"), "C6": Decimal("3.49")}
    now = {**old, "C3": Decimal("32.05")}
    n = b.external("C2s_電力料金単価表.xlsx", "単価", old, present_in_set=True, source_now={"C3": now["C3"]},
                   note="Cache trong externalLink1.xml và giá trị lưu trong ô = giá cũ (C3 = 31.20); file nguồn hiện có C3 = 32.05.")
    s = b.sheet("請求書")
    u = b.sheet("使用量明細")
    u.widths({"A": 12, "B": 14})
    header(u, "A1", ["時間帯", "使用量（kWh）"])
    use = [("昼間", 1820), ("夜間", 2450), ("休日", 960)]
    for i, (k, v) in enumerate(use):
        u.row(f"A{2 + i}", [k, v], [None, INT], **BOX)
    u.v("A5", "合計", **BOX)
    u.fx("B5", "=SUM(B2:B4)", 5230, INT, meaning="使用量合計", **BOX)
    u.table("T1", "A1:B4", 1, ["時間帯", "使用量（kWh）"], "使用量明細", "JSON", 3, "dòng 5 là tổng")
    s.widths({"A": 22, "B": 10, "C": 8, "D": 10, "E": 12})
    s.v("A1", "電気料金請求書", **{"bold": True, "font_size": 14})
    s.v("A3", "お客さま", **BOX)
    s.v("B3", "（架空）南浜精工株式会社 様", **BOX)
    saved = dt.date(2026, 5, 8)
    s.v("A4", "発行日", **BOX)
    s.fx("B4", "=TODAY()", saved, DATE, rule={"kind": "today"}, meaning="発行日 = TODAY() (volatile; lưu 2026/05/08)", **BOX)
    s.v("A5", "お支払期限", **BOX)
    s.fx("B5", "=B4+30", saved + dt.timedelta(days=30), DATE, rule={"kind": "today_plus", "days": 30},
         meaning="お支払期限 = 発行日 + 30 (phụ thuộc TODAY())", **BOX)
    s.v("A6", "ご使用期間", **BOX)
    s.v("B6", "2026/04/01〜2026/04/30", **BOX)
    header(s, "A8", ["項目", "数量", "単位", "単価", "金額"])
    x = f"'[{n}]単価'!"
    lines = [("基本料金", None, "kW", "C2"), ("電力量料金（昼間）", 2, "kWh", "C3"), ("電力量料金（夜間）", 3, "kWh", "C4"),
             ("電力量料金（休日）", 4, "kWh", "C5"), ("再エネ発電賦課金", 5, "kWh", "C6")]
    qty = {None: 30, 2: 1820, 3: 2450, 4: 960, 5: 5230}
    amt_old, amt_new = [], []
    for i, (lab, ur, unit, cell) in enumerate(lines):
        r = 9 + i
        s.v(f"A{r}", lab, **BOX)
        q = qty[ur]
        if ur is None:
            s.v(f"B{r}", q, INT, **BOX)
        else:
            s.fx(f"B{r}", f"=使用量明細!$B{ur}", q, INT, meaning=f"数量 = 使用量明細!B{ur}", **BOX)
        s.v(f"C{r}", unit, **BOX)
        s.fx(f"D{r}", f"={x}$C{2 + i}", old[cell], DEC2, link_updated=now[cell],
             meaning=f"単価 = file ngoài C2s_電力料金単価表.xlsx 単価!C{2 + i}", **BOX)
        ao, an = int(rdown(q * old[cell])), int(rdown(q * now[cell]))
        amt_old.append(ao)
        amt_new.append(an)
        s.fx(f"E{r}", f"=ROUNDDOWN($B{r}*$D{r},0)", ao, INT, link_updated=an, meaning="金額 = ROUNDDOWN(数量 × 単価, 0)", **BOX)
    so, sn = sum(amt_old), sum(amt_new)
    to, tn = int(rdown(so * Decimal("0.1"))), int(rdown(sn * Decimal("0.1")))
    s.v("D14", "小計", **BOX)
    s.fx("E14", "=SUM(E9:E13)", so, INT, link_updated=sn, meaning="小計", **BOX)
    s.v("D15", "消費税（10%）", **BOX)
    s.fx("E15", "=ROUNDDOWN(E14*0.1,0)", to, INT, link_updated=tn, meaning="消費税 = 小計 × 10% (cắt lẻ)", **BOX)
    s.v("D16", "ご請求金額", **BOX)
    s.fx("E16", "=E14+E15", so + to, INT, link_updated=sn + tn, meaning="ご請求金額 = 小計 + 消費税", **BOX)
    s.table("T1", "A8:E13", 1, ["項目", "数量", "単位", "単価", "金額"], "明細", "JSON", 5, "dòng 14–16 là tổng")
    s.region("A3:B6", "header_kv", "JSON", "B4, B5 volatile")
    b.meta["tool_notes"] = []
    return b.close()


def c3(out):
    b = XBook(out, "C3_団体所得補償保険_見積書.xlsx", group="Semi-structured", level=3, title="団体所得補償保険 見積書",
              plan_days=["D4"],
              description="Báo giá bảo hiểm bù thu nhập tập thể: bảng 3 プラン header 2 cấp (ô gộp); khối báo giá chọn プラン bằng "
                          "CHOOSE, giảm giá tập thể dùng named constant 団体割引率 (=0.05), 年間保険料 là named formula 年払保険料, "
                          "前年比 dùng IFERROR che #DIV/0! (hợp đồng mới) thành chữ; bảo hiểm không chịu thuế tiêu dùng.",
              route="JSON", features=["header 2 cấp", "ô gộp", "CHOOSE", "named constant (=0.05)", "named formula",
                                      "IFERROR che #DIV/0!", "data validation", "đoạn ghi chú gộp"], tool_notes=[])
    s = b.sheet("見積書")
    s.widths({"A": 12, "B": 12, "C": 12, "D": 14, "E": 4, "F": 4})
    s.m("A1:F1", "団体所得補償保険　お見積書", **{"bold": True, "font_size": 14, "align": "center"})
    s.m("A2:F2", "（架空）港北ソフトウェア株式会社 御中", **{"align": "left"})
    s.m("A4:A5", "プラン", **HDR)
    s.m("B4:C4", "補償内容", **HDR)
    s.m("D4:D5", "1名あたり月額保険料", **HDR, text_wrap=True)
    s.row("B5", ["月額補償額", "補償期間"], **HDR)
    plans = [("プラン1", 100000, "1年", 1240), ("プラン2", 150000, "2年", 1860), ("プラン3", 200000, "2年", 2480)]
    for i, p in enumerate(plans):
        s.row(f"A{6 + i}", list(p), [None, INT, None, INT], **BOX)
    s.table("T1", "A4:D8", 2, ["プラン", "補償内容/月額補償額", "補償内容/補償期間", "1名あたり月額保険料"], "プラン表", "JSON", 3)
    b.xname("団体割引率", "0.05", "constant", note="hằng số đặt tên")
    b.xname("年払保険料", "見積書!$D$16*12", "formula", deps=["見積書!D16"], note="named formula: 割引後月額 × 12")
    sel, people = 2, 42
    p = plans[sel - 1]
    monthly = p[3] * people
    disc = -int(rnd(monthly * Decimal("0.05")))
    after = monthly + disc
    annual = after * 12
    lab = {10: "選択プラン（1〜3）", 11: "加入人数", 12: "月額補償額", 13: "1名あたり月額保険料", 14: "月額保険料",
           15: "団体割引（5%）", 16: "割引後月額保険料", 17: "年間保険料", 18: "前年年間保険料", 19: "前年比"}
    for r, t in lab.items():
        s.m(f"A{r}:C{r}", t, **BOX)
    s.v("D10", sel, **BOX)
    s.validation("D10", ["1", "2", "3"])
    s.v("D11", people, INT, **BOX)
    s.fx("D12", "=CHOOSE(D10,B6,B7,B8)", p[1], INT, meaning="月額補償額 = CHOOSE(選択プラン, プラン1〜3 の月額補償額)", resolved=["見積書!B7"], **BOX)
    s.fx("D13", "=CHOOSE(D10,D6,D7,D8)", p[3], INT, meaning="1名月額 = CHOOSE(選択プラン, …)", resolved=["見積書!D7"], **BOX)
    s.fx("D14", "=D13*D11", monthly, INT, meaning="月額保険料 = 1名月額 × 加入人数", **BOX)
    s.fx("D15", "=-ROUND(D14*団体割引率,0)", disc, INT, meaning="団体割引 = −ROUND(月額 × 団体割引率 (named constant 0.05))", **BOX)
    s.fx("D16", "=D14+D15", after, INT, meaning="割引後月額 = 月額 + 団体割引", **BOX)
    s.fx("D17", "=年払保険料", annual, INT, meaning="年間保険料 = named formula 年払保険料 (= 見積書!$D$16*12)", **BOX)
    s.v("D18", None, **BOX)
    s.fx("D19", '=IFERROR(D17/D18,"新規契約")', "新規契約", meaning="前年比 = 年間 / 前年; D18 trống → #DIV/0! bị IFERROR che thành 「新規契約」",
         note="lỗi #DIV/0! bị che", **BOX)
    s.m("A21:F23", "※保険料は非課税です。団体割引は加入人数20名以上の場合に適用します。"
                   "※本見積の有効期限は発行日から60日です。", **WRAP, border=1)
    s.region("A10:D19", "quote_block", "JSON", "D12, D13 = CHOOSE theo D10; D17 = named formula; D19 lỗi bị che")
    s.region("A21:F23", "note_text", "RAG")
    b.meta["tool_notes"] = []
    return b.close()


def c4(out):
    b = XBook(out, "C4_工事原価管理表_東町公民館.xlsx", group="Semi-structured", level=4, title="工事原価管理表（東町公民館改修工事）",
              plan_days=["D4", "D5"], calc={"mode": "manual", "iterate": True},
              description="Bảng quản lý giá thành công trình: 3 sheet chi tiết theo hạng mục (cột 金額 là shared formula), sheet "
                          "「原価管理」 lấy tổng từng sheet bằng INDIRECT (tên sheet ở cột B); 予備費 là tham chiếu vòng (5% của "
                          "tổng gồm cả chính nó, bật tính lặp); file lưu ở chế độ tính tay sau khi sửa số lượng ở 「躯体工事」 nên "
                          "các ô phụ thuộc đang lưu số cũ (stale).",
              route="JSON + Rules", features=["INDIRECT (tên sheet ở ô)", "tham chiếu vòng + tính lặp (iterate)",
                                             "giá trị lưu cũ (stale, calcMode=manual)", "shared formula",
                                             "chuỗi phụ thuộc ≥3 tầng qua nhiều sheet", "ô gộp", "comment"], tool_notes=[])
    main = b.sheet("原価管理")
    works = {"土工事": [("掘削", 420, "m3", 3800), ("残土処分", 380, "m3", 6200), ("埋戻し", 162, "m3", 2900),
                       ("砕石敷き", 95, "m3", 7600)],
             "躯体工事": [("型枠", 640, "m2", 6800), ("鉄筋", 120, "t", 95000), ("生コン", 310, "m3", 18500),
                       ("鉄骨", 22, "t", 285000)],
             "仕上工事": [("内装ボード", 860, "m2", 4200), ("床仕上", 540, "m2", 7300), ("塗装", 1200, "m2", 1900),
                       ("建具", 18, "箇所", 152000)]}
    changed = ("躯体工事", 1, 132)  # 鉄筋 quantity corrected 120 -> 132 after the last calculation
    tot_old, tot_new = {}, {}
    for name, items in works.items():
        s = b.sheet(name)
        s.widths({"A": 14, "B": 8, "C": 6, "D": 10, "E": 12})
        s.v("A1", f"{name} 原価明細", **BOLD)
        header(s, "A3", ["項目", "数量", "単位", "単価", "金額"])
        to = tn = 0
        for i, (lab, q, unit, pr) in enumerate(items):
            r = 4 + i
            qn = changed[2] if (name, i) == changed[:2] else q
            s.row(f"A{r}", [lab, qn, unit, pr], [None, INT, None, INT], **BOX)
            s.fx(f"E{r}", f"=ROUND(B{r}*D{r},0)", q * pr, INT, recalc=qn * pr, meaning="金額 = 数量 × 単価", **BOX)
            to, tn = to + q * pr, tn + qn * pr
        s.share("E4:E7")
        s.v("A8", "合計", **BOX)
        s.fx("E8", "=SUM(E4:E7)", to, INT, recalc=tn, meaning=f"{name} 合計", **BOX)
        if name == changed[0]:
            s.comment(f"B{5}", "6/12 数量訂正 120→132（手動計算のため未再計算）")
        s.table("T1", "A3:E7", 1, ["項目", "数量", "単位", "単価", "金額"], name, "JSON", 4, "dòng 8 là tổng")
        tot_old[name], tot_new[name] = to, tn
    s = main
    s.widths({"A": 14, "B": 12, "C": 13, "D": 13, "E": 13, "F": 9})
    s.m("A1:F1", "工事原価管理表（（架空）東町公民館改修工事）", **{"bold": True, "font_size": 13})
    s.m("A2:F2", "計算方法：手動（反復計算あり）／最終計算 2026/06/10", **{"italic": True})
    header(s, "A4", ["工種", "参照シート", "実行予算", "原価実績", "差異", "消化率"])
    budget = {"土工事": 6100000, "躯体工事": 26400000, "仕上工事": 13200000}
    for i, name in enumerate(works):
        r = 5 + i
        s.v(f"A{r}", name, **BOX)
        s.v(f"B{r}", name, **BOX)
        s.v(f"C{r}", budget[name], INT, **BOX)
        o, nw = tot_old[name], tot_new[name]
        s.fx(f"D{r}", f"=INDIRECT(\"'\"&B{r}&\"'!E8\")", o, INT, recalc=nw, resolved=[f"{name}!E8"],
             meaning=f"原価実績 = INDIRECT(B{r} & \"!E8\") → '{name}'!E8", **BOX)
        s.fx(f"E{r}", f"=C{r}-D{r}", budget[name] - o, INT, recalc=budget[name] - nw, meaning="差異 = 実行予算 − 原価実績", **BOX)
        s.fx(f"F{r}", f"=D{r}/C{r}", Decimal(o) / budget[name], PCT1, recalc=Decimal(nw) / budget[name], meaning="消化率 = 原価実績 / 実行予算", **BOX)
    bo = sum(budget.values())
    co, cn = sum(tot_old.values()), sum(tot_new.values())
    assert co % 19 == 0 and cn % 19 == 0, (co, cn)
    s.v("A8", "工事原価計", **BOX)
    s.fx("C8", "=SUM(C5:C7)", bo, INT, meaning="実行予算 合計", **BOX)
    s.fx("D8", "=SUM(D5:D7)", co, INT, recalc=cn, meaning="原価実績 合計", **BOX)
    s.fx("E8", "=SUM(E5:E7)", bo - co, INT, recalc=bo - cn, meaning="差異 合計", **BOX)
    s.fx("F8", "=D8/C8", Decimal(co) / bo, PCT1, recalc=Decimal(cn) / bo, meaning="消化率 合計", **BOX)
    ro, rn = co // 19, cn // 19  # x = 0.05 * (D8 + x)  ->  x = D8 / 19
    contract = 52800000
    lab = {10: "予備費（5%）", 11: "原価合計", 12: "請負金額", 13: "粗利", 14: "粗利率"}
    for r, t in lab.items():
        s.m(f"A{r}:C{r}", t, **BOX)
    s.fx("D10", "=0.05*(D8+D10)", ro, INT, recalc=rn, meaning="予備費 = 5% × (原価実績合計 + 予備費): tham chiếu vòng, cần tính lặp",
         note="tham chiếu vòng tới chính nó; nghiệm = D8/19", **BOX)
    s.comment("D10", "予備費は原価合計（予備費を含む）の5%。循環参照のため反復計算をONにしています。")
    s.fx("D11", "=D8+D10", co + ro, INT, recalc=cn + rn, meaning="原価合計 = 原価実績合計 + 予備費", **BOX)
    s.v("D12", contract, INT, **BOX)
    s.fx("D13", "=D12-D11", contract - co - ro, INT, recalc=contract - cn - rn, meaning="粗利 = 請負金額 − 原価合計", **BOX)
    s.fx("D14", "=D13/D12", Decimal(contract - co - ro) / contract, PCT1, recalc=Decimal(contract - cn - rn) / contract,
         meaning="粗利率 = 粗利 / 請負金額", **BOX)
    s.table("T1", "A4:F7", 1, ["工種", "参照シート", "実行予算", "原価実績", "差異", "消化率"], "原価集計", "JSON", 3,
            "D là INDIRECT; dòng 8 là tổng; giá trị lưu cũ (stale)")
    s.region("A10:D14", "totals", "JSON", "D10 tham chiếu vòng; tất cả stale")
    b.meta["tool_notes"] = []
    return b.close()


# ---- D: Mixed ---------------------------------------------------------------------------------------------------

def d1(out):
    b = XBook(out, "D1_部門別予算実績_2026年度上期.xlsx", group="Mixed", level=1, title="部門別 予算実績表（2026年度上期）",
              plan_days=["D5"],
              description="Bảng ngân sách – thực tế theo phòng ban, dán dạng GIÁ TRỊ từ hệ thống kế toán (không có công thức): "
                          "差異, 達成率 và dòng 合計 chỉ là số; quan hệ (合計 = cộng, 差異 = 予算 − 実績, 達成率 = 実績 ÷ 予算) chỉ "
                          "có trong nhãn và các dòng ghi chú bên dưới. 合計 của cột 実績 gõ tay lệch 50,000 so với tổng các dòng.",
              route="DB (bảng) + RAG (ghi chú)", features=["quan hệ không có công thức (chỉ qua nhãn / ghi chú)",
                                                          "dòng tổng gõ tay", "tổng gõ tay lệch với cộng dòng", "bảng + ghi chú trong 1 sheet", "%"],
              tool_notes=[])
    s = b.sheet("予算実績")
    s.widths({"A": 14, "B": 13, "C": 13, "D": 12, "E": 9})
    cols = ["部門", "予算", "実績", "差異", "達成率"]
    header(s, "A1", cols)
    rows = [("営業部", 48000000, 46350000), ("製造部", 126000000, 129870000), ("技術部", 35500000, 33120000),
            ("品質保証部", 12800000, 12410000), ("総務部", 9600000, 9985000), ("情報システム部", 18200000, 16740000)]
    for i, (dep, bud, act) in enumerate(rows):
        r = 2 + i
        rate = (Decimal(act) / bud).quantize(Decimal("0.001"), ROUND_HALF_UP)
        s.row(f"A{r}", [dep, bud, act, bud - act, rate], [None, INT, INT, INT, PCT1], **BOX)
        b.relation(f"予算実績!D{r}", [f"予算実績!B{r}", f"予算実績!C{r}"], "差異 = 予算 − 実績 (theo ghi chú A11; ô là số dán)",
                   formula=None, relation_without_formula=True, dependency_depth=None, holds=True)
        b.relation(f"予算実績!E{r}", [f"予算実績!C{r}", f"予算実績!B{r}"], "達成率 = 実績 ÷ 予算 (theo ghi chú A12; số dán đã làm tròn 3 chữ số)",
                   formula=None, relation_without_formula=True, dependency_depth=None, holds=True, tolerance=0.0005)
    sb = sum(r[1] for r in rows)
    sa = sum(r[2] for r in rows)
    typed_a = sa + 50000
    s.row("A8", ["合計", sb, typed_a, sb - typed_a, (Decimal(typed_a) / sb).quantize(Decimal("0.001"), ROUND_HALF_UP)],
          [None, INT, INT, INT, PCT1], **{**BOX, "bold": True})
    b.relation("予算実績!B8", ["予算実績!B2:B7"], "合計 予算 = cộng B2:B7 (chỉ qua nhãn 「合計」)", formula=None,
               relation_without_formula=True, dependency_depth=None, holds=True)
    b.relation("予算実績!C8", ["予算実績!C2:C7"], "合計 実績 = cộng C2:C7 (chỉ qua nhãn 「合計」) — KHÔNG khớp: gõ tay "
               f"{typed_a:,}, cộng dòng {sa:,}", formula=None, relation_without_formula=True, dependency_depth=None, holds=False,
               difference={"typed": typed_a, "sum_of_rows": sa, "diff": typed_a - sa}, expected_action="gắn cờ cho người kiểm, không tự sửa")
    b.relation("予算実績!D8", ["予算実績!B8", "予算実績!C8"], "合計 差異 = 合計予算 − 合計実績 (khớp với số gõ tay ở C8, "
               "không khớp với cộng D2:D7)", formula=None, relation_without_formula=True, dependency_depth=None, holds=True,
               note=f"cộng D2:D7 = {sum(r[1] - r[2] for r in rows):,}")
    s.v("A10", "※本表は会計システムから値で貼り付けています（数式はありません）。")
    s.v("A11", "※差異＝予算－実績（マイナスは予算超過）。")
    s.v("A12", "※達成率＝実績÷予算（小数第3位で四捨五入）。")
    s.v("A13", "※合計行は経理担当者が手入力しています。")
    s.table("T1", "A1:E7", 1, cols, "予算実績", "DB", 6, "dòng 8 là tổng gõ tay")
    s.region("A8:E8", "total", "DB", "tổng gõ tay; C8 lệch 50,000 so với cộng dòng")
    s.region("A10:A13", "note_text", "RAG", "ghi chú là nơi duy nhất nói quan hệ giữa các cột")
    b.meta["tool_notes"] = []
    return b.close()


def d3(out):
    months = ["4月", "5月", "6月"]
    b = XBook(out, "D3_販管費_予算実績ダッシュボード_Q1.xlsx", group="Mixed", level=3, title="販管費 予算実績ダッシュボード（第1四半期）",
              plan_days=["D4", "D5"],
              description="Báo cáo chi phí bán hàng & quản lý quý 1: 仕訳明細 (giao dịch, 費目名 tra từ 費目マスタ) → 3 sheet tháng "
                          "(SUMIFS) → 「四半期集計」 (3-D SUM('4月:6月'!D4)) → 「ダッシュボード」 (tỷ lệ tiêu ngân sách, tháng mới "
                          "nhất bằng OFFSET + COUNT); tổng quý được dùng ở nhiều nơi; đoạn nhận xét gộp.",
              route="DB (giao dịch, ngân sách) + Rules (cách tổng hợp) + RAG (nhận xét)",
              features=["chuỗi phụ thuộc ≥3 tầng qua nhiều sheet", "tham chiếu 3-D", "OFFSET + COUNT (tháng mới nhất)",
                        "bảng tra cứu → bảng giao dịch (VLOOKUP)", "SUMIFS khác sheet", "một tổng được tham chiếu ở nhiều nơi",
                        "công thức trả về chữ", "shared formula", "đoạn văn gộp"], tool_notes=[])
    mst = b.sheet("費目マスタ")
    mst.widths({"A": 10, "B": 14, "C": 8})
    header(mst, "A1", ["費目コード", "費目名", "区分"])
    codes = [(610, "旅費交通費"), (620, "広告宣伝費"), (630, "通信費"), (640, "消耗品費")]
    for i, (c, nme) in enumerate(codes):
        mst.row(f"A{2 + i}", [c, nme, "販管費"], **BOX)
    mst.table("T1", "A1:C5", 1, ["費目コード", "費目名", "区分"], "費目マスタ", "DB", 4, "bảng tra cứu")
    j = b.sheet("仕訳明細")
    j.widths({"A": 11, "B": 6, "C": 9, "D": 12, "E": 11, "F": 22})
    jc = ["日付", "月", "費目コード", "費目名", "金額", "摘要"]
    header(j, "A1", jc)
    tx = [(dt.date(2026, 4, 3), 610, 84200, "大阪出張"), (dt.date(2026, 4, 10), 620, 350000, "新聞広告"),
          (dt.date(2026, 4, 18), 630, 46800, "回線費4月"), (dt.date(2026, 4, 25), 640, 27350, "事務用品"),
          (dt.date(2026, 4, 28), 610, 15600, "近隣交通費"), (dt.date(2026, 5, 9), 620, 1280000, "展示会出展"),
          (dt.date(2026, 5, 14), 610, 126400, "福岡出張"), (dt.date(2026, 5, 18), 630, 46800, "回線費5月"),
          (dt.date(2026, 5, 22), 640, 61900, "トナー一括"), (dt.date(2026, 5, 30), 620, 98000, "Web広告"),
          (dt.date(2026, 6, 4), 610, 52300, "名古屋出張"), (dt.date(2026, 6, 11), 630, 46800, "回線費6月"),
          (dt.date(2026, 6, 16), 640, 18450, "事務用品"), (dt.date(2026, 6, 20), 620, 240000, "雑誌広告"),
          (dt.date(2026, 6, 27), 610, 9800, "近隣交通費")]
    name_of = dict(codes)
    last = 1 + len(tx)
    for i, (d, c, a, memo) in enumerate(tx):
        r = 2 + i
        j.v(f"A{r}", d, DATE, **BOX)
        j.fx(f"B{r}", f'=MONTH(A{r})&"月"', f"{d.month}月", meaning="月 = MONTH(日付) & \"月\" (chữ)", **BOX)
        j.v(f"C{r}", c, **BOX)
        j.fx(f"D{r}", f"=VLOOKUP(C{r},費目マスタ!$A$2:$B$5,2,FALSE)", name_of[c], meaning="費目名 = 費目マスタ から検索", **BOX)
        j.v(f"E{r}", a, INT, **BOX)
        j.v(f"F{r}", memo, **BOX)
    j.share(f"B2:B{last}")
    j.share(f"D2:D{last}")
    j.table("T1", f"A1:F{last}", 1, jc, "仕訳明細", "DB", len(tx), "B, D là công thức (shared)")
    b.table_relations.append({"lookup_table": "費目マスタ!A1:C5", "key": "費目コード", "transaction_table": f"仕訳明細!A1:F{last}",
                              "key_column": f"仕訳明細!C2:C{last}", "via": "VLOOKUP", "looked_up": ["費目名"], "unmatched_keys": []})
    budget = {"4月": [120000, 400000, 50000, 40000], "5月": [150000, 1000000, 50000, 40000], "6月": [120000, 300000, 50000, 40000]}
    act = {m: [sum(a for d, c, a, _ in tx if f"{d.month}月" == m and c == code) for code, _ in codes] for m in months}
    for m in months:
        s = b.sheet(m)
        s.widths({"A": 10, "B": 14, "C": 12, "D": 12, "E": 12})
        s.v("A1", f"{m} 販管費 予算実績", **BOLD)
        header(s, "A3", ["費目コード", "費目名", "予算", "実績", "差異"])
        for i, (code, nme) in enumerate(codes):
            r = 4 + i
            s.v(f"A{r}", code, **BOX)
            s.fx(f"B{r}", f"=VLOOKUP($A{r},費目マスタ!$A$2:$B$5,2,FALSE)", nme, meaning="費目名 = 費目マスタ から検索", **BOX)
            s.v(f"C{r}", budget[m][i], INT, **BOX)
            s.fx(f"D{r}", f'=SUMIFS(仕訳明細!$E$2:$E${last},仕訳明細!$B$2:$B${last},"{m}",仕訳明細!$C$2:$C${last},$A{r})',
                 act[m][i], INT, meaning=f"実績 = SUMIFS(仕訳明細 金額; 月={m}, 費目コード=A{r})", **BOX)
            s.fx(f"E{r}", f"=C{r}-D{r}", budget[m][i] - act[m][i], INT, meaning="差異 = 予算 − 実績", **BOX)
        s.v("A8", "合計", **BOX)
        s.fx("C8", "=SUM(C4:C7)", sum(budget[m]), INT, meaning=f"{m} 予算合計", **BOX)
        s.fx("D8", "=SUM(D4:D7)", sum(act[m]), INT, meaning=f"{m} 実績合計", **BOX)
        s.fx("E8", "=SUM(E4:E7)", sum(budget[m]) - sum(act[m]), INT, meaning=f"{m} 差異合計", **BOX)
        s.table("T1", "A3:E7", 1, ["費目コード", "費目名", "予算", "実績", "差異"], m, "DB", 4, "dòng 8 là tổng")
    q = b.sheet("四半期集計")
    q.widths({"A": 14, "B": 12, "C": 12, "D": 12})
    q.v("A1", "第1四半期 集計", **BOLD)
    header(q, "A3", ["費目", "予算", "実績", "差異"])
    qb = [sum(budget[m][i] for m in months) for i in range(4)]
    qa = [sum(act[m][i] for m in months) for i in range(4)]
    for i, (code, nme) in enumerate(codes):
        r = 4 + i
        q.fx(f"A{r}", f"=費目マスタ!B{2 + i}", nme, meaning="費目名 = 費目マスタ (chữ)", **BOX)
        q.fx(f"B{r}", f"=SUM('4月:6月'!C{r})", qb[i], INT, meaning=f"予算: 3-D cộng C{r} của 4月〜6月", **BOX)
        q.fx(f"C{r}", f"=SUM('4月:6月'!D{r})", qa[i], INT, meaning=f"実績: 3-D cộng D{r} của 4月〜6月", **BOX)
        q.fx(f"D{r}", f"=B{r}-C{r}", qb[i] - qa[i], INT, meaning="差異 = 予算 − 実績", **BOX)
    q.v("A8", "合計", **BOX)
    q.fx("B8", "=SUM(B4:B7)", sum(qb), INT, meaning="四半期 予算合計", **BOX)
    q.fx("C8", "=SUM(C4:C7)", sum(qa), INT, meaning="四半期 実績合計 (được dùng ở ダッシュボード B3, B4 và bằng tổng B11:D11)", **BOX)
    q.fx("D8", "=SUM(D4:D7)", sum(qb) - sum(qa), INT, meaning="四半期 差異合計", **BOX)
    q.v("A10", "月別推移", **BOX)
    q.row("B10", months, **HDR)
    q.v("A11", "実績合計", **BOX)
    for i, m in enumerate(months):
        q.fx(f"{'BCD'[i]}11", f"='{m}'!D8", sum(act[m]), INT, meaning=f"{m} 実績合計 (tham chiếu lại '{m}'!D8)",
             rel={"kind": "reference_copy", "same_as": f"{m}!D8"}, **BOX)
    q.table("T1", "A3:D7", 1, ["費目", "予算", "実績", "差異"], "四半期集計", "DB", 4, "dòng 8 là tổng")
    q.region("A10:D11", "trend", "DB", "B11:D11 là bản sao tổng tháng; cộng B11:D11 = C8 (không cộng thêm)")
    b.relation("四半期集計!C8", ["四半期集計!B11:D11"], "cùng một tổng theo 2 đường: C8 = SUM(C4:C7) (theo 費目) = B11+C11+D11 "
               "(theo tháng); không được cộng cả hai", formula=None, relation_without_formula=True, dependency_depth=None,
               kind="same_total_two_paths", holds=True)
    dash = b.sheet("ダッシュボード")
    dash.widths({"A": 18, "B": 14, "C:F": 10})
    dash.v("A1", "販管費ダッシュボード（第1四半期）", **{"bold": True, "font_size": 13})
    dash.v("A3", "四半期 実績合計", **BOX)
    dash.fx("B3", "=四半期集計!C8", sum(qa), INT, meaning="= 四半期集計!C8 (tham chiếu, không phải số mới)",
            rel={"kind": "reference_copy", "same_as": "四半期集計!C8"}, **BOX)
    dash.v("A4", "予算消化率", **BOX)
    dash.fx("B4", "=四半期集計!C8/四半期集計!B8", Decimal(sum(qa)) / sum(qb), PCT1, meaning="予算消化率 = 実績合計 / 予算合計", **BOX)
    dash.v("A5", "最新月", **BOX)
    dash.fx("B5", "=OFFSET(四半期集計!$A$10,0,COUNT(四半期集計!$B$11:$D$11))", "6月", resolved=["四半期集計!D10"],
            meaning="最新月 = OFFSET(A10, 0, số tháng có số liệu) → 四半期集計!D10 (tính lúc chạy)", **BOX)
    dash.v("A6", "最新月の実績", **BOX)
    dash.fx("B6", "=OFFSET(四半期集計!$A$11,0,COUNT(四半期集計!$B$11:$D$11))", sum(act["6月"]), INT, resolved=["四半期集計!D11"],
            meaning="最新月の実績 = OFFSET(A11, 0, COUNT) → 四半期集計!D11", **BOX)
    dash.m("A8:F10", "コメント：広告宣伝費は5月の展示会出展により月次予算を超過しましたが、四半期では予算内に収まっています。"
                     "旅費交通費は出張増加により予算をやや上回りました。", **WRAP, border=1)
    dash.region("A3:B6", "kpi", "Rules", "B3 = 四半期集計!C8; B5/B6 dùng OFFSET (vùng tham chiếu chỉ biết lúc chạy)")
    dash.region("A8:F10", "comment_text", "RAG")
    b.meta["tool_notes"] = []
    return b.close()


def d4(out):
    b = XBook(out, "D4_製品原価計算ブック.xlsx", group="Mixed", level=4, title="製品原価計算ブック",
              plan_days=["D4", "D5"],
              description="Sổ tính giá thành sản phẩm: 部品単価 (bảng tra cứu) → BOM (giao dịch) → 原価計算: chọn sản phẩm, FILTER "
                          "lấy các dòng BOM (spill 2 cột), VLOOKUP đơn giá trên các dòng spill, 加工費 bằng LET, giá bán tham khảo "
                          "bằng LAMBDA (LibreOffice không hỗ trợ), danh sách linh kiện SORT theo đơn giá; sheet 「計算ルール」 viết "
                          "cùng quy tắc bằng chữ.",
              route="DB (đơn giá, BOM) + Rules (cách tính) + RAG (quy tắc chữ)",
              features=["mảng động FILTER / SORT (spill nhiều cột)", "LET", "LAMBDA (LibreOffice không hỗ trợ)",
                        "bảng tra cứu → bảng giao dịch (VLOOKUP)", "công thức tham chiếu ô trong vùng spill", "data validation",
                        "quy tắc vừa ở dạng chữ vừa ở công thức"], tool_notes=[])
    pm = b.sheet("部品単価")
    pm.widths({"A": 10, "B": 16, "C": 10})
    header(pm, "A1", ["部品コード", "部品名", "単価"])
    parts = [("PT-01", "アルミフレーム", 1850), ("PT-02", "駆動モーター", 6400), ("PT-03", "制御ユニット", 9200),
             ("PT-04", "樹脂カバー", 720), ("PT-05", "ベアリング", 340), ("PT-06", "配線キット", 480),
             ("PT-07", "センサー", 2650), ("PT-08", "固定金具", 95)]
    for i, p in enumerate(parts):
        pm.row(f"A{2 + i}", list(p), [None, None, INT], **BOX)
    pm.table("T1", "A1:C9", 1, ["部品コード", "部品名", "単価"], "部品単価", "DB", 8, "bảng tra cứu")
    bom = b.sheet("BOM")
    bom.widths({"A": 8, "B": 10, "C": 6})
    header(bom, "A1", ["製品", "部品コード", "員数"])
    lines = [("P-100", "PT-01", 2), ("P-100", "PT-02", 1), ("P-100", "PT-05", 4), ("P-100", "PT-06", 1), ("P-100", "PT-08", 12),
             ("P-200", "PT-01", 3), ("P-200", "PT-03", 1), ("P-200", "PT-04", 2), ("P-200", "PT-07", 2)]
    for i, l in enumerate(lines):
        bom.row(f"A{2 + i}", list(l), [None, None, INT], **BOX)
    bom.table("T1", "A1:C10", 1, ["製品", "部品コード", "員数"], "BOM", "DB", 9)
    b.table_relations.append({"lookup_table": "部品単価!A1:C9", "key": "部品コード", "transaction_table": "BOM!A1:C10",
                              "key_column": "BOM!B2:B10", "via": "FILTER (原価計算!A6) + VLOOKUP (原価計算!C6:C10)",
                              "looked_up": ["単価"], "unmatched_keys": []})
    c = b.sheet("原価計算")
    c.widths({"A": 10, "B": 8, "C": 10, "D": 12, "E": 2, "F": 16, "G": 10})
    c.v("A1", "製品原価計算", **{"bold": True, "font_size": 13})
    c.v("A3", "製品", **BOX)
    c.v("B3", "P-100", **BOX)
    c.validation("B3", ["P-100", "P-200"])
    header(c, "A5", ["部品コード", "員数", "単価", "金額"])
    sel = [l for l in lines if l[0] == "P-100"]
    c.spill(f"A6:B{5 + len(sel)}", '=_xlfn._xlws.FILTER(BOM!B2:C10,BOM!A2:A10=B3)', [[l[1], l[2]] for l in sel],
            meaning="FILTER: các dòng BOM của sản phẩm ở B3 (spill 2 cột)", excel_formula="=FILTER(BOM!B2:C10,BOM!A2:A10=B3)", **BOX)
    price = dict((p[0], p[2]) for p in parts)
    mat = 0
    for i, l in enumerate(sel):
        r = 6 + i
        c.fx(f"C{r}", f"=IFERROR(VLOOKUP(A{r},部品単価!$A$2:$C$9,3,FALSE),0)", price[l[1]], INT,
             meaning=f"単価 = 部品単価 から検索 (A{r} là ô trong vùng spill)", **BOX)
        c.fx(f"D{r}", f"=B{r}*C{r}", l[2] * price[l[1]], INT, meaning="金額 = 員数 × 単価", **BOX)
        mat += l[2] * price[l[1]]
    lr = 5 + len(sel)
    labels = {12: "材料費", 13: "加工費", 14: "製造原価", 15: "販売価格の目安"}
    for r, t in labels.items():
        c.v(f"C{r}", t, **BOX)
    c.fx("D12", f"=SUM(D6:D{lr})", mat, INT, meaning="材料費 = Σ金額", **BOX)
    proc = int(rnd(mat * Decimal("0.35")))
    c.fx("D13", "=_xlfn.LET(_xlpm.mat,D12,_xlpm.rate,0.35,ROUND(_xlpm.mat*_xlpm.rate,0))", proc, INT,
         meaning="加工費 = LET(mat=材料費, rate=0.35, ROUND(mat×rate,0))",
         rel={"formula_as_shown_in_excel": "=LET(mat,D12,rate,0.35,ROUND(mat*rate,0))"}, **BOX)
    cost = mat + proc
    c.fx("D14", "=D12+D13", cost, INT, meaning="製造原価 = 材料費 + 加工費", **BOX)
    price_hint = int((Decimal(cost) * Decimal("1.4") / 100).quantize(Decimal(1), ROUND_UP) * 100)
    c.fx("D15", "=_xlfn.LAMBDA(_xlpm.x,ROUNDUP(_xlpm.x*1.4,-2))(D14)", price_hint, INT, lo_recalc="Err:509",
         meaning="販売価格の目安 = LAMBDA(x, ROUNDUP(x×1.4, −2))(製造原価)",
         rel={"formula_as_shown_in_excel": "=LAMBDA(x,ROUNDUP(x*1.4,-2))(D14)"},
         note="LibreOffice 26.2 không hỗ trợ LAMBDA: tính lại ra Err:509; Excel 365 ra giá trị lưu", **BOX)
    c.v("F5", "部品（単価の高い順）", **HDR)
    srt = sorted([(p[1], p[2]) for p in parts], key=lambda x: -x[1])
    c.spill(f"F6:G{5 + len(srt)}", "=_xlfn._xlws.SORT(部品単価!B2:C9,2,-1)", [list(x) for x in srt], INT,
            meaning="SORT 部品単価 theo đơn giá giảm dần (spill 2 cột)", excel_formula="=SORT(部品単価!B2:C9,2,-1)", **BOX)
    c.region("A5:D15", "calculation", "Rules", "A6 spill (FILTER); D13 LET; D15 LAMBDA")
    c.region(f"F5:G{5 + len(srt)}", "dynamic_array", "ignore", "bản sắp xếp lại của 部品単価 (không phải dữ liệu mới)")
    r_ = b.sheet("計算ルール")
    r_.widths({"A": 80})
    rules = ["1. 材料費は、BOMの員数×部品単価の合計とします。",
             "2. 加工費は、材料費の35%とします（1円未満四捨五入）。",
             "3. 製造原価＝材料費＋加工費。",
             "4. 販売価格の目安は、製造原価×1.4を百円単位に切り上げた額とします。",
             "5. 部品単価は購買部が四半期ごとに見直します。"]
    for i, t in enumerate(rules):
        r_.v(f"A{1 + i}", t)
    r_.region("A1:A5", "rule_text", "RAG", "cùng quy tắc với công thức D12–D15 của 原価計算")
    b.meta["tool_notes"] = []
    return b.close()



# tool_notes: behaviour observed by running openpyxl 3.1.5 (data_only False / True), pandas 3.0 (engine openpyxl and
# calamine), python-calamine 0.9.1 and LibreOffice 26.2 (always / never recalculate) on the built files (--observe).
NOTES = {
    "B1": [
        "Cột 金額 (E2:E21) và 構成比 (F2:F21) lưu dạng shared formula: trong XML chỉ E2 có <f t=\"shared\" ref=\"E2:E21\" si=\"0\">C2*D2</f>, E3…E21 chỉ có <f t=\"shared\" si=\"0\"/>. openpyxl(data_only=False) tự dịch công thức cho ô con: E3 → '=C3*D3', F3 → '=E3/SUM($E$2:$E$21)' (giữ phần tuyệt đối). Bộ đọc tự viết bằng XML mà chỉ lấy chữ trong <f> sẽ thấy ô con không có công thức.",
        "Giá trị lưu có ở mọi ô (kể cả ô con): data_only / pandas / calamine đọc được số. calamine trả float (2480.0), pandas(openpyxl) trả int.",
        "構成比 là tỷ lệ 0.059… hiển thị 5.9%: công cụ trả số thập phân, không phải chữ '5.9%'.",
        "LibreOffice tính lại shared formula đúng (F hiển thị giống giá trị lưu).",
    ],
    "B2": [
        "給与計算!B:D tra 社員マスタ bằng VLOOKUP bọc IFERROR: E099 không có trong master → B12 = '未登録', C12 = D12 = 0. Mọi công cụ trả giá trị đã che, không thấy lỗi; quan hệ bảng tra cứu → bảng giao dịch chỉ đọc được từ công thức (openpyxl data_only=False).",
        "G8 là số 70,000 gõ đè lên cột công thức =ROUND(D/160*1.25*F,0) (theo công thức sẽ ra 71,484): openpyxl(data_only=False) trả int 70000 thay vì chuỗi công thức; data_only / pandas / calamine trả 70000 như các ô khác. Chỉ so sánh với công thức của các ô cùng cột mới phát hiện được (phép kiểm tất định D4). LibreOffice tính lại cũng giữ 70,000 vì ô không có công thức.",
        "Cột B, C, D, E, H, I và G (2 nhóm G4:G7, G9:G12 vì G8 cắt ngang) là shared formula: openpyxl dịch đúng công thức cho ô con (B5 → '=IFERROR(VLOOKUP($A5,…') ; tham chiếu trộn $A5 giữ đúng phần tuyệt đối.",
        "E = IF(C=0,0,CHOOSE(C,0,15000,30000,50000)): bảng phụ cấp theo 等級 chỉ nằm trong công thức, không có ô nào chứa bảng này.",
        "I (45h超) là bool từ công thức: data_only / pandas / calamine trả True/False; LibreOffice hiển thị TRUE/FALSE.",
        "Header ở dòng 3, dòng 13 là tổng.",
    ],
    "B3": [
        "上期集計!B4:C6 dùng tham chiếu 3-D =SUM('4月:9月'!B3): openpyxl trả nguyên chuỗi; muốn biết nguồn phải hiểu '4月:9月' là dải sheet theo THỨ TỰ sheet trong file (thêm sheet vào giữa sẽ đổi kết quả). Giá trị lưu đọc được ở mọi công cụ; LibreOffice tính lại ra cùng số.",
        "B13, B14 = INDIRECT(\"'\"&B12&\"'!B6\"): phân tích tĩnh chỉ thấy ô B12; ô thật sự dùng ('7月'!B6) chỉ biết khi tính (ghi ở resolved_refs). Đổi B12 sang tháng khác thì giá trị đổi, công thức không đổi.",
        "Tên 電力単価 có 2 định nghĩa: cấp workbook (設定!$B$2 = 27.50) và cấp sheet 「9月」 (設定!$B$3 = 29.00). Công thức ở mọi sheet tháng giống hệt nhau (=ROUND(B3*電力単価,0)) nhưng 9月 dùng đơn giá khác. openpyxl: wb.defined_names chỉ có bản workbook; bản cấp sheet nằm ở wb['9月'].defined_names. Bộ đọc chỉ xem wb.defined_names sẽ tính sai 9月.",
        "Chuỗi phụ thuộc: tháng!C3 (1) → tháng!C6 / 上期集計!C4 (2) → 上期集計!C7 (3) → 上期集計!B10 前年比 (4).",
        "calamine / pandas không đọc tên, không đọc công thức: chỉ có số đã lưu.",
    ],
    "B4": [
        "File lưu ở calcMode=manual: openpyxl wb.calculation.calcMode = 'manual' (đọc được); lưu ý openpyxl báo fullCalcOnLoad=True ngay cả khi XML không có thuộc tính này (giá trị mặc định của openpyxl), không dùng được để biết file có tính lại khi mở hay không.",
        "契約一覧!D7 đã sửa 168,000 → 182,000 sau lần tính cuối (comment ở D7): B4, B5, B11 và ô spill I12 đang lưu số cũ. openpyxl data_only / pandas / calamine đều trả số cũ (B4 = 1,708,000; tính lại = 1,722,000). Chỉ tính lại (LibreOffice chế độ luôn tính lại) mới thấy lệch → phép kiểm 'giá trị lưu so với tính lại'.",
        "A8, D8, I8 là mảng động (UNIQUE / FILTER / SORT(FILTER)) có cm=\"1\" và metadata.xml: openpyxl(data_only=False) trả ArrayFormula (ref = vùng spill, text = '=_xlfn.UNIQUE(…)' có tiền tố _xlfn./_xlws.), các ô còn lại trong vùng spill là giá trị thường (không công thức). pandas / calamine chỉ có giá trị; không ai cho biết A9:A11 là kết quả spill chứ không phải dữ liệu nhập.",
        "LibreOffice 26.2 hỗ trợ UNIQUE / FILTER / SORT / LET. Ở chế độ 'không tính lại' LibreOffice vẫn tính lại công thức mảng khi mở: I12 hiện 182,000 (mới) trong khi ô SUMIF thường B4 vẫn giữ số cũ.",
        "B5 dùng LET với tham số _xlpm.total / _xlpm.n: openpyxl trả nguyên chuỗi có tiền tố (=_xlfn.LET(_xlpm.total,…)); Excel hiển thị =LET(total,…).",
        "B3 = COUNTA(証券範囲) với 証券範囲 là named formula OFFSET(契約一覧!$A$2,0,0,COUNTA(契約一覧!$A:$A)-1,1): vùng chỉ biết khi tính (契約一覧!A2:A13). openpyxl: wb.defined_names['証券範囲'].attr_text là chuỗi OFFSET.",
    ],
    "C1": [
        "E19 (税抜) = E16 + E17 + E18 với E18 端数調整 là số gõ tay −3,400: cộng 2 tiểu kế (26,512,000) ≠ tổng in ra (26,508,600). Phép kiểm 'cộng tiểu kế = tổng' sẽ báo lệch; phải nhận ra dòng điều chỉnh (không có công thức) là phần giải thích.",
        "Cùng tổng 29,159,460 xuất hiện 3 lần: B6 (=E21, đầu trang), E21, B23 (=E21, お振込金額). Công thức cho biết đó là tham chiếu (openpyxl data_only=False); pandas / calamine chỉ thấy 3 số bằng nhau → dễ cộng đôi.",
        "Tiểu kế dùng SUMIF theo cột 区分: data_only / pandas / calamine trả số; quy tắc nhóm chỉ có trong công thức.",
        "calamine trả float, pandas(openpyxl) trả int; mọi giá trị lưu đúng với LibreOffice tính lại.",
    ],
    "C2": [
        "Liên kết ngoài thật tới C2s_電力料金単価表.xlsx (có trong thư mục): openpyxl trả công thức ='[1]単価'!$C3 (chỉ số [1]); tên file ở wb._external_links[0].file_link.Target. pandas / calamine trả giá trị lưu 31.2.",
        "File nguồn đã đổi 昼間 31.20 → 32.05 sau khi C2 được lưu: giá trị lưu (và cache trong externalLink1.xml) là 31.20; nếu cập nhật liên kết, D10 = 32.05, E10 = 58,331, 小計 = 189,771, ご請求金額 = 208,748 (ghi ở value_if_link_updated). Không công cụ nào trong 3 công cụ cập nhật liên kết. LibreOffice --convert-to cũng không mở file nguồn (kể cả khi đặt file nguồn cạnh file chính, cả tên ASCII, cả cài đặt cập nhật liên kết 'luôn luôn'): chế độ luôn tính lại dùng cache của externalLink1.xml.",
        "B4 = TODAY() lưu 2026/05/08, B5 = B4+30: data_only / pandas trả datetime cũ, calamine trả date; LibreOffice (cả chế độ 'không tính lại') ra ngày hôm nay và hôm nay+30. Ô B5 không có hàm volatile nhưng vẫn đổi theo ngày.",
        "Tham chiếu trộn ($C3, $B10) ở cột đơn giá / thành tiền: chép công thức sang cột khác sẽ giữ cột.",
    ],
    "C3": [
        "D12, D13 = CHOOSE(D10, B6, B7, B8): ô thật sự dùng phụ thuộc giá trị D10 (=2 → B7, D7, ghi ở resolved_refs).",
        "D15 dùng named constant 団体割引率 (refers_to '0.05'); D17 = 年払保険料 là named formula (見積書!$D$16*12): openpyxl trả '=年払保険料', phải đọc wb.defined_names để biết cách tính. pandas / calamine chỉ có số 890,568.",
        "D19 = IFERROR(D17/D18,\"新規契約\") với D18 trống: #DIV/0! bị che thành chữ; mọi công cụ trả '新規契約'.",
        "Bảng プラン header 2 cấp (補償内容 → 月額補償額 / 補償期間) và nhãn khối báo giá là ô gộp A:C.",
        "Bảo hiểm không chịu thuế tiêu dùng (ghi chú gộp A21:F23): không có dòng 消費税.",
    ],
    "C4": [
        "calcMode=manual + iterate=1 trong <calcPr>: openpyxl wb.calculation.calcMode='manual', iterate=True.",
        "躯体工事!B5 đã sửa 120 → 132 sau lần tính cuối (comment): E5, E8, 原価管理!D6, D8, D10, D11, D13, D14, E/F tương ứng đang lưu số cũ. openpyxl data_only / pandas / calamine trả số cũ (D8 = 45,470,800); LibreOffice tính lại ra 46,610,800, 粗利率 9.3% → 7.1%. Số trên giấy và số tính lại khác nhau mà không có lỗi nào hiện ra.",
        "原価管理!D5:D7 = INDIRECT(\"'\"&B5&\"'!E8\"): phân tích tĩnh chỉ thấy B5; sheet nguồn ghi ở resolved_refs.",
        "D10 予備費 = 0.05*(D8+D10) là tham chiếu vòng: LibreOffice tính lại ra nghiệm D8/19 vì file bật tính lặp; khi thử cùng công thức trong file không bật iterate, LibreOffice ra Err:522. Phân tích phụ thuộc phải chịu được vòng (relations ghi circular).",
        "Cột 金額 ở 3 sheet chi tiết là shared formula (E4:E7).",
    ],
    "D1": [
        "Không có công thức nào: 差異, 達成率 và dòng 合計 là số dán từ hệ thống kế toán. Mọi công cụ đọc ra số; quan hệ giữa các cột chỉ có trong nhãn (合計) và ghi chú A10:A13.",
        "C8 (合計 実績, gõ tay) = 248,525,000 nhưng cộng C2:C7 = 248,475,000 (lệch 50,000). D8 khớp với B8 − C8 gõ tay, không khớp cộng D2:D7. Phép kiểm tất định 'cộng dòng = tổng' phải dựa vào nhãn để chạy, và phải gắn cờ chứ không tự sửa.",
        "達成率 là số đã làm tròn 3 chữ số (0.966) hiển thị 96.6%: so sánh 実績 ÷ 予算 cần dung sai.",
    ],
    "D3": [
        "Chuỗi phụ thuộc 5 tầng qua 5 sheet: 仕訳明細!B (月 = MONTH(日付)&\"月\", 1) → tháng!D4 SUMIFS (2) → 四半期集計!C4 3-D SUM('4月:6月'!D4) (3) → 四半期集計!C8 (4) → ダッシュボード!B4 (5). Chỉ openpyxl (data_only=False) cho thấy chuỗi này; pandas / calamine thấy các số rời nhau.",
        "四半期集計!C8 có 2 đường: SUM(C4:C7) theo 費目 và B11+C11+D11 theo tháng (B11:D11 là ='4月'!D8…); ダッシュボード!B3 lại tham chiếu C8. Cùng một tổng xuất hiện nhiều nơi, không được cộng thêm.",
        "ダッシュボード!B5, B6 = OFFSET(四半期集計!$A$10,0,COUNT(四半期集計!$B$11:$D$11)): ô thật sự dùng (D10 / D11) chỉ biết khi tính; openpyxl trả nguyên chuỗi.",
        "仕訳明細!B (=MONTH(A2)&\"月\", chữ) và D (VLOOKUP sang 費目マスタ) là shared formula: openpyxl dịch đúng ô con (B3 → '=MONTH(A3)&\"月\"').",
        "Đoạn nhận xét gộp A8:F10 ở ダッシュボード là văn bản cho RAG.",
    ],
    "D4": [
        "原価計算!A6 = FILTER(BOM!B2:C10,BOM!A2:A10=B3) spill A6:B10 (2 cột): openpyxl trả ArrayFormula(ref='A6:B10') ở A6, các ô khác trong vùng là giá trị thường; C6:C10 là VLOOKUP thường trỏ vào ô spill. Đổi B3 sang P-200 thì vùng spill đổi kích thước (4 dòng), các công thức C/D ở dòng 10 sẽ trỏ vào ô trống.",
        "D15 = LAMBDA(x,ROUNDUP(x*1.4,-2))(D14): xlsxwriter ghi như mảng động (cm=\"1\"), openpyxl trả ArrayFormula(ref='D15'); giá trị lưu 24,800 đọc được ở data_only / pandas / calamine. LibreOffice 26.2 không hỗ trợ LAMBDA: ra Err:509 ở cả chế độ tính lại lẫn 'không tính lại' (công thức mảng luôn được tính khi mở).",
        "D13 = LET(mat,D12,rate,0.35,…): LibreOffice tính đúng; openpyxl trả chuỗi có tiền tố _xlfn.LET / _xlpm.",
        "F6 = SORT(部品単価!B2:C9,2,-1) spill F6:G13: là bản sắp xếp lại của bảng 部品単価, không phải dữ liệu mới; nhập cả sheet vào DB sẽ nhân đôi danh mục.",
        "Quy tắc tính có ở 2 dạng: chữ (sheet 計算ルール) và công thức (D12–D15); hai dạng khớp nhau.",
    ],
}


BUILDERS = [a1, a2, b1, b2, b3, b4, c1, c2_source, c2, c3, c4, d1, d3, d4]


# ---- check ------------------------------------------------------------------------------------------------------

XCU = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<item oor:path="/org.openoffice.Office.Calc/Formula/Load"><prop oor:name="OOXMLRecalcMode" oor:op="fuse"><value>{mode}</value></prop></item>
<item oor:path="/org.openoffice.Setup/L10N"><prop oor:name="ooSetupSystemLocale" oor:op="fuse"><value>ja-JP</value></prop></item>
</oor:items>
"""


def lo_view(xlsx: Path, recalc: bool) -> dict[str, dict[str, str]]:
    """Every sheet as LibreOffice shows it (ja-JP) with OOXMLRecalcMode 0 (always recalculate) or 1 (never)."""
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        src = tmp / "book.xlsx"
        shutil.copy(xlsx, src)
        prof = tmp / "profile"
        (prof / "user").mkdir(parents=True)
        (prof / "user" / "registrymodifications.xcu").write_text(XCU.format(mode=0 if recalc else 1))
        env = {**os.environ, "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
        subprocess.run([soffice(), "--headless", f"-env:UserInstallation=file://{prof}", "--convert-to",
                        "csv:Text - txt - csv (StarCalc):44,34,76,1,,1041,false,true,true,false,false,-1",
                        "--outdir", str(tmp), str(src)], env=env, capture_output=True, timeout=300, check=True)
        out = {}
        for f in tmp.glob("book-*.csv"):
            with f.open(encoding="utf-8") as fh:
                out[f.stem[len("book-"):]] = {xl_rowcol_to_cell(r, c): v for r, row in enumerate(csv.reader(fh))
                                                     for c, v in enumerate(row) if v != ""}
        return out


def rule_display(rule: dict, nf, today: dt.date) -> str:
    k = rule["kind"]
    if k == "today":
        return show_x(today, nf)
    if k == "today_plus":
        return show_x(today + dt.timedelta(days=rule["days"]), nf)
    if k == "now":
        return today.strftime("%Y/%m/%d ")  # prefix: the time changes
    if k == "if_today_ge":
        return rule["then"] if today >= dt.date.fromisoformat(rule["date"]) else rule["else"]
    raise ValueError(k)


def same_value(got, want) -> bool:
    if isinstance(got, dt.datetime):
        return want in (got.isoformat(timespec="minutes"), got.date().isoformat())
    if isinstance(got, bool) or isinstance(want, bool):
        return got is want or got == want and type(got) is type(want)
    if isinstance(got, (int, float)) and isinstance(want, (int, float)):
        return abs(Decimal(str(got)) - Decimal(str(want))) <= Decimal("1e-9") * max(1, abs(Decimal(str(want))))
    return got == want


def check(out: Path) -> tuple[list[str], list[str]]:
    problems, accepted = [], []
    today = dt.date.today()
    for js in sorted(out.glob("*.json")):
        if js.name == "index.json":
            continue
        exp = json.loads(js.read_text(encoding="utf-8"))
        xlsx = js.with_suffix(".xlsx")
        name = xlsx.name
        views = {"recalc": lo_view(xlsx, True), "cached": lo_view(xlsx, False)}
        wf = openpyxl.load_workbook(xlsx)
        wv = openpyxl.load_workbook(xlsx, data_only=True)
        for sh in exp["sheets"]:
            for view, shown in views.items():
                got = shown.get(sh["name"], {})
                want_addrs = set()
                for c in sh["cells"]:
                    a = c["addr"]
                    want_addrs.add(a)
                    g = got.get(a, "")
                    if view == "cached":
                        w = c["display"]
                        if c.get("volatile") and g != w:
                            r = rule_display(c["recalc_rule"], c.get("number_format"), today)
                            if g.startswith(r) if c["recalc_rule"]["kind"] == "now" else g == r:
                                accepted.append(f"{name} {sh['name']}!{a} [cached view]: volatile, LibreOffice tính lại dù chế độ 'never' ({g!r}; lưu {w!r})")
                                continue
                        array = c.get("dynamic_array") or c.get("spilled_from") or "libreoffice_recalc_display" in c
                        if array and g != w and g == c.get("libreoffice_recalc_display", c.get("display_if_recalculated")):
                            accepted.append(f"{name} {sh['name']}!{a} [cached view]: công thức mảng, LibreOffice tính lại khi mở dù chế độ 'never' ({g!r}; lưu {w!r})")
                            continue
                        if g != w:
                            problems.append(f"{name} {sh['name']}!{a} [cached view]: expected {w!r}, LibreOffice shows {g!r}")
                        continue
                    if "libreoffice_recalc_display" in c:
                        w = c["libreoffice_recalc_display"]
                        if g == w:
                            accepted.append(f"{name} {sh['name']}!{a} [recalc view]: LibreOffice {g!r}, Excel {c['display']!r} (đã ghi trong JSON)")
                        else:
                            problems.append(f"{name} {sh['name']}!{a} [recalc view]: expected LibreOffice {w!r}, shows {g!r}")
                        continue
                    if c.get("volatile"):
                        w = rule_display(c["recalc_rule"], c.get("number_format"), today)
                        ok = g.startswith(w) if c["recalc_rule"]["kind"] == "now" else g == w
                    else:
                        w = c.get("display_if_recalculated", c["display"])
                        ok = g == w
                    if not ok:
                        problems.append(f"{name} {sh['name']}!{a} [recalc view]: expected {w!r}, LibreOffice shows {g!r}")
                for a in set(got) - want_addrs:
                    problems.append(f"{name} {sh['name']}!{a} [{view} view]: not in expected, LibreOffice shows {got[a]!r}")
            wsf, wsv = wf[sh["name"]], wv[sh["name"]]
            for c in sh["cells"]:
                a = c["addr"]
                gv = wsv[a].value
                if c["value"] is None and gv is None:
                    pass
                elif not same_value(gv, c["value"]):
                    problems.append(f"{name} {sh['name']}!{a} [openpyxl data_only]: expected {c['value']!r}, got {gv!r}")
                fv = wsf[a].value
                if "formula" in c:
                    text = fv.text if isinstance(fv, ArrayFormula) else fv
                    if text != c["formula"]:
                        problems.append(f"{name} {sh['name']}!{a} [openpyxl formula]: expected {c['formula']!r}, got {text!r}")
                    if c.get("dynamic_array") and not (isinstance(fv, ArrayFormula) and fv.ref == c["dynamic_array"]["spill_range"]):
                        problems.append(f"{name} {sh['name']}!{a}: openpyxl does not give ArrayFormula over the spill range")
                elif isinstance(fv, str) and fv.startswith("="):
                    problems.append(f"{name} {sh['name']}!{a}: openpyxl sees a formula, expected a value")
            if sorted(str(m) for m in wsf.merged_cells.ranges) != sorted(sh["merged"]):
                problems.append(f"{name} {sh['name']}: merged ranges differ")
            if wsf.sheet_state != sh["state"]:
                problems.append(f"{name} {sh['name']}: state {wsf.sheet_state} != {sh['state']}")
            comments = sorted(c.coordinate for row in wsf.iter_rows() for c in row if c.comment)
            if comments != sorted(c["addr"] for c in sh["comments"]):
                problems.append(f"{name} {sh['name']}: comments {comments}")
            if len(wsf.data_validations.dataValidation) != len(sh["validations"]):
                problems.append(f"{name} {sh['name']}: validations differ")
            local = {k: v.attr_text for k, v in wsf.defined_names.items()}
            want_local = {n["name"]: n["refers_to"] for n in exp["names"] if n["scope"] == sh["name"]}
            if local != want_local:
                problems.append(f"{name} {sh['name']}: sheet-scoped names {local} != {want_local}")
        glob = {k: v.attr_text for k, v in wf.defined_names.items()}
        want_glob = {n["name"]: n["refers_to"] for n in exp["names"] if n["scope"] == "workbook"}
        if glob != want_glob:
            problems.append(f"{name}: workbook names {glob} != {want_glob}")
        # calcPr, shared formulas and external links as written in the XML
        with zipfile.ZipFile(xlsx) as z:
            wbx = z.read("xl/workbook.xml").decode()
            calc = re.search(r"<calcPr[^>]*/>", wbx).group(0)
            if ('calcMode="manual"' in calc) != (exp["calc"]["mode"] == "manual") or ('iterate="1"' in calc) != exp["calc"]["iterate"] \
                    or "fullCalcOnLoad" in calc:
                problems.append(f"{name}: calcPr {calc}")
            order = [s["name"] for s in exp["sheets"]]
            for g in exp["shared_formulas"]:
                x = z.read(f"xl/worksheets/sheet{order.index(g['sheet']) + 1}.xml").decode()
                n_child = len(re.findall(rf'<f t="shared" si="{g["si"]}"/>', x))
                a, zz = g["ref"].split(":")
                size = len(cells_of(f"x!{a}:{zz}", []))
                if f'<f t="shared" ref="{g["ref"]}" si="{g["si"]}">' not in x or n_child != size - 1:
                    problems.append(f"{name}: shared formula {g} not in the XML as expected")
            links = sorted(n for n in z.namelist() if re.fullmatch(r"xl/externalLinks/externalLink\d+\.xml", n))
            if len(links) != len(exp["external_links"]):
                problems.append(f"{name}: {len(links)} external link parts, expected {len(exp['external_links'])}")
            for e in exp["external_links"]:
                rel = z.read(f"xl/externalLinks/_rels/externalLink{e['index']}.xml.rels").decode()
                if f'Target="{e["target"]}"' not in rel:
                    problems.append(f"{name}: external link {e['index']} target")
                src = out / e["target"]
                if e["present_in_set"] != src.exists():
                    problems.append(f"{name}: external source {e['target']} present={src.exists()}")
                if src.exists():  # the link-updated view: the source file's current values
                    sv = openpyxl.load_workbook(src, data_only=True)[e["sheet"]]
                    for addr, v in {**e["cached_values"], **e["source_values_now"]}.items():
                        if not same_value(sv[addr].value, e["source_values_now"].get(addr, v)):
                            problems.append(f"{name}: source {e['target']}!{addr} = {sv[addr].value!r}, JSON says {v!r}")
            if wf._external_links and [l.file_link.Target for l in wf._external_links] != [e["target"] for e in exp["external_links"]]:
                problems.append(f"{name}: openpyxl external link targets differ")
    return problems, accepted


# ---- observe: what each reader gives for the formula cells (used to write tool_notes) ----------------------------

def observe(out: Path, only: str = "") -> None:
    sys.path.insert(0, str(Path("out/xlsx_tools_pkgs/calamine").resolve()))
    import pandas as pd
    import python_calamine as pc
    for js in sorted(out.glob("*.json")):
        if js.name == "index.json" or only not in js.name:
            continue
        exp = json.loads(js.read_text(encoding="utf-8"))
        x = js.with_suffix(".xlsx")
        print(f"== {x.name}")
        wf = openpyxl.load_workbook(x)
        wv = openpyxl.load_workbook(x, data_only=True)
        print("  openpyxl calc:", wf.calculation.calcMode, "fullCalcOnLoad", wf.calculation.fullCalcOnLoad, "iterate", wf.calculation.iterate)
        print("  openpyxl external:", [l.file_link.Target for l in wf._external_links])
        cb = pc.CalamineWorkbook.from_path(str(x))
        rec = lo_view(x, True)
        cac = lo_view(x, False)
        for sh in exp["sheets"]:
            cal = cb.get_sheet_by_name(sh["name"]).to_python(skip_empty_area=False)
            df = pd.read_excel(x, sheet_name=sh["name"], header=None, engine="openpyxl")
            dfc = pd.read_excel(x, sheet_name=sh["name"], header=None, engine="calamine")
            for c in sh["cells"]:
                if not ("formula" in c or "spilled_from" in c or "formula_inconsistency" in c):
                    continue
                r, col = xl_cell_to_rowcol(c["addr"])
                fv = wf[sh["name"]][c["addr"]].value
                fv = f"ArrayFormula(ref={fv.ref}, text={fv.text})" if isinstance(fv, ArrayFormula) else fv
                calv = cal[r][col] if r < len(cal) and col < len(cal[r]) else "<none>"
                pdv = df.iat[r, col] if r < df.shape[0] and col < df.shape[1] else "<none>"
                pdc = dfc.iat[r, col] if r < dfc.shape[0] and col < dfc.shape[1] else "<none>"
                print(f"  {sh['name']}!{c['addr']}: f={fv!r} | data_only={wv[sh['name']][c['addr']].value!r} | calamine={calv!r} "
                      f"| pandas(openpyxl)={pdv!r} | pandas(calamine)={pdc!r} | LO recalc={rec.get(sh['name'], {}).get(c['addr'])!r} "
                      f"| LO cached={cac.get(sh['name'], {}).get(c['addr'])!r}")


# ---- index / README ---------------------------------------------------------------------------------------------

def write_index(out: Path, exps: list[dict]):
    rows = []
    for e in exps:
        cells = [c for s in e["sheets"] for c in s["cells"]]
        rows.append({"file": e["file"], "group": e["group"], "level": e["level"], "title": e["title"], "route": e["route"],
                     "plan_days": e["plan_days"], "sheets": len(e["sheets"]), "cells": len(cells),
                     "formulas": sum(1 for c in cells if "formula" in c),
                     "stale": sum(1 for c in cells if c.get("stale")), "volatile": sum(1 for c in cells if c.get("volatile")),
                     "relations": len(e["relations"]),
                     "max_dependency_depth": max([r.get("dependency_depth") or 0 for r in e["relations"]] or [0]),
                     "external_links": len(e["external_links"]), "features": e["features"]})
    (out / "index.json").write_text(json.dumps({"levels": LEVELS, "routes": ROUTES, "plan_days": PLAN, "files": rows},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    L = ["# Bộ Excel giả: công thức (D4) và quan hệ (D5)", "",
         "Sinh bằng `bench/make_excel_fake_d4.py` (dùng bộ ghi của `bench/make_excel_fake.py`). **Dev**: do agent phát triển "
         "tạo (xem `data/_usage.md`). Đáp án của mỗi file ở `<tên file>.json`, ghi cùng lúc với file nên khớp chính xác. "
         "`--check` mở từng file trong LibreOffice 2 lần: **luôn tính lại** (so với `display_if_recalculated` / `recalc_rule`, "
         "nếu không có thì `display`) và **không tính lại** (so với `display` = giá trị lưu), và đọc giá trị lưu + chữ công thức "
         "bằng openpyxl.", "",
         "Mức độ khó và nơi đưa dữ liệu giống bộ chính (`data/excel_fake/core/README.md`).", "",
         "## Ngày trong kế hoạch", ""] + [f"- **{k}** – {v}" for k, v in PLAN.items()] + [
         "", "## Danh sách file", "",
         "| File | Nhóm | Mức | Ngày | Nơi đưa | Sheet | Ô | Công thức | Stale | Volatile | Liên kết ngoài | Độ sâu max | Nội dung |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e, r in zip(exps, rows):
        L.append(f"| `{e['file']}` | {e['group']} | {e['level']} | {', '.join(e['plan_days'])} | {e['route']} | {r['sheets']} | "
                 f"{r['cells']} | {r['formulas']} | {r['stale']} | {r['volatile']} | {r['external_links']} | "
                 f"{r['max_dependency_depth']} | {e['description']} |")
    L += ["", "## Khó khăn cho công cụ trích xuất, theo file (hành vi đã chạy thử)", ""]
    for e in exps:
        L += [f"### {e['file']} ({e['group']}, mức {e['level']}, {', '.join(e['plan_days'])})", "",
              "Tính năng: " + ", ".join(e["features"]), ""] + [f"- {n}" for n in e["tool_notes"]] + [""]
    L += ["## Trường mới trong file đáp án (.json) so với bộ chính", "",
          "- `plan_days`: ngày trong kế hoạch (D4 công thức, D5 quan hệ).",
          "- `calc`: `mode` (auto / manual: file lưu ở chế độ tính tay), `iterate` (bật tính lặp cho tham chiếu vòng).",
          "- `names[]`: mọi tên, có `scope` (workbook hoặc tên sheet), `kind` (range / constant / formula), `depends_on`. "
          "`named_ranges[]` chỉ giữ tên cấp workbook như bộ chính.",
          "- `external_links[]`: `target` (tên file nguồn), `sheet`, `present_in_set` (file nguồn có trong thư mục không), "
          "`cached_values` (bảng cache trong `xl/externalLinks/externalLinkN.xml`), `source_values_now` (giá trị hiện tại "
          "trong file nguồn khi khác cache).",
          "- `shared_formulas[]`: các nhóm `<f t=\"shared\">` (sheet, vùng, ô chủ, si).",
          "- `cells[]` thêm: `stale` + `value_if_recalculated` / `display_if_recalculated` (giá trị lưu ≠ tính lại); "
          "`volatile` + `recalc_rule` (TODAY / NOW: kết quả tính lại phụ thuộc ngày kiểm; `value_if_recalculated` = null); "
          "`resolved_refs` (ô INDIRECT / OFFSET / CHOOSE thật sự dùng; `refs` là kết quả phân tích tĩnh); "
          "`value_if_link_updated` (nếu cập nhật liên kết ngoài từ file nguồn hiện tại); `shared_formula` (si, vai master / "
          "child; `formula` của ô con là công thức đã dịch, như Excel hiển thị và openpyxl trả); `dynamic_array.spill_range`, "
          "`spilled_from`, `formula_as_shown_in_excel` (không có tiền tố `_xlfn.`); `formula_inconsistency` (số gõ đè lên cột "
          "công thức: công thức của cột và giá trị nếu theo công thức); `libreoffice_recalc_display` (LibreOffice cho kết quả "
          "khác Excel, vd LAMBDA → Err:509).",
          "- `relations[]`: mọi ô công thức (target ← sources, meaning, formula) với `dependency_depth` (1 = chỉ phụ thuộc "
          "hằng số; n = 1 + độ sâu lớn nhất của các ô công thức nguồn), `resolved_at_run_time`, `circular`, `external`; "
          "thêm quan hệ không có công thức (`relation_without_formula: true`, `holds`, `difference`), `subtotal_check`, "
          "`kind: reference_copy` (cùng một số được tham chiếu lại: không cộng đôi).",
          "- `table_relations[]`: bảng tra cứu → bảng giao dịch (khoá, cột khoá, cách tra, khoá không khớp).", ""]
    (out / "README.md").write_text("\n".join(L), encoding="utf-8")


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else OUT
    out.mkdir(parents=True, exist_ok=True)
    if "--observe-only" not in args:
        exps = [build(out) for build in BUILDERS]
        write_index(out, exps)
        print(f"{len(exps)} files -> {out}")
    if "--observe" in args or "--observe-only" in args:
        observe(out, next((a.split("=", 1)[1] for a in args if a.startswith("--only=")), ""))
    if "--check" in args:
        problems, accepted = check(out)
        for a in accepted:
            print("accepted:", a)
        print("\n".join(problems) or "check: cached view (LibreOffice never-recalculate + openpyxl data_only) and recalculated "
                                     "view (LibreOffice always-recalculate) match the JSON; structure matches")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
