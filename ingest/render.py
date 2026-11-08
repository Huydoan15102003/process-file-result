"""Render the IR as Markdown with cell addresses, for the admin review screen and for LLM prompts."""

from __future__ import annotations

import datetime as dt

from ingest.excel import Cell, Workbook, _shows_empty


def _show(c: Cell | None) -> str:
    if c is None or _shows_empty(c):
        return ""
    v = c.value
    if isinstance(v, (dt.datetime, dt.date)):
        v = v.isoformat()
    s = "" if v is None else str(v).replace("\n", " ").replace("|", "\\|")
    if c.uncached:
        s = f"⟨{c.formula}⟩"
    flags = []
    if c.strike:
        flags.append("~~")
    if c.formula and not c.uncached:
        flags.append("ƒ")
    if c.comment:
        flags.append("💬")
    if c.row_hidden or c.col_hidden:
        flags.append("hidden")
    if c.number_hint and not isinstance(c.value, (int, float)):
        flags.append(f"num={c.number_hint}")
    return f"{s} `{' '.join(flags)}`" if flags else s


def render_markdown(wb: Workbook) -> str:
    out = [f"# {wb.source}", ""]
    for sh in wb.sheets:
        out.append(f"## Sheet `{sh.name}` ({sh.state}) used {sh.used_range}, merges {len(sh.merged)}")
        for b in sh.blocks:
            if b.kind != "table":
                texts = [_show(sh.cells[a]) for a in sh.cells if _in(sh.cells[a], b.range)]
                out.append(f"- [{b.range}] {b.kind}: " + " / ".join(t for t in texts if t))
                continue
            out.append(f"\n### Table {b.range} (header rows {b.header_rows})")
            for a in b.captions:
                out.append(f"> [{a}] {_show(sh.cells[a])}")
            letters = _letters(b.range)
            out.append("| row | kind | " + " | ".join(f"{l}: {b.columns.get(l, '')}" for l in letters) + " |")
            out.append("|" + "---|" * (len(letters) + 2))
            for r in b.rows:
                if r.kind == "blank":
                    continue
                vals = [
                    f"{_show(sh.cells[r.merged_from[l]])} ↑{r.merged_from[l]}" if l in r.merged_from
                    else _show(sh.cells.get(r.cells.get(l)))
                    for l in letters
                ]
                out.append(f"| {r.row} | {r.kind} | " + " | ".join(vals) + " |")
        if sh.notes:
            out.append("\nNotes:")
            for n in sh.notes:
                refs = f" ← {', '.join(n.referenced_by)}" if n.referenced_by else ""
                out.append(f"- [{n.addr}] ({n.mark or '-'}) {n.text.replace(chr(10), ' ')}{refs}")
        out.append("")
    return "\n".join(out)


def _letters(rng: str) -> list[str]:
    from openpyxl.utils import get_column_letter
    from openpyxl.utils.cell import range_boundaries

    c1, _, c2, _ = range_boundaries(rng)
    return [get_column_letter(c) for c in range(c1, c2 + 1)]


def _in(c: Cell, rng: str) -> bool:
    from openpyxl.utils.cell import range_boundaries

    c1, r1, c2, r2 = range_boundaries(rng)
    return r1 <= c.row <= r2 and c1 <= c.col <= c2
