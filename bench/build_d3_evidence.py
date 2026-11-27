"""Evidence pictures for the D3 report: the file's cells with the real tables, the blocks ks-xlsx-parser returned and the merged cells that join them.
    .venv/bin/python -m bench.build_d3_evidence    -> out/d3_evidence/<name>.html (then screenshot each page)
Reads out/d3_view/<file>.json (bench.build_d3_view) and the table ranges of the answer; nothing is scored here."""
import html, json
from pathlib import Path
from openpyxl.utils import column_index_from_string as ci, get_column_letter as L, range_boundaries

OUT = Path("out/d3_evidence"); OUT.mkdir(parents=True, exist_ok=True)
D = Path("data/excel_fake/d3_complex")
RH, MAXW = 24, 1360
ov = lambda a, b: not (a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1])

CASES = [
    ("01_C5_hai_bang_noi_bang_o_gop", "C5_オフィス移転_御見積書", (1, 17, 42, 34),
     "Hai bảng cách nhau một cột trống (X) nhưng bị nối bằng các ô gộp A:AP; ks-xlsx-parser trả một khối", ["T1", "T2"], "bridge"),
    ("02_C6_hai_bang_noi_bang_o_gop", "C6_厨房機器リース_御見積書", (1, 27, 42, 46),
     "Hai bảng giá bán cách nhau một cột trống (X) nhưng bị nối bằng các ô gộp A:AP; ks-xlsx-parser trả một khối", ["T2", "T3"], "bridge"),
    ("03_C6_nhan_gop_sat_bang", "C6_厨房機器リース_御見積書", (1, 13, 42, 24),
     "Nhãn gộp A16:G21 nằm sát bảng H16:AP21 và bị kéo vào khối của ks-xlsx-parser", ["T1"], "bridge"),
    ("04_C6_tach_dung_khi_khong_noi", "C6_厨房機器リース_御見積書", (ci("AO"), 27, ci("BO"), 40),
     "Hai bảng giá vốn cách nhau một cột trống, không có ô gộp bắc qua: ks-xlsx-parser tách đúng", ["T4", "T5"], "ok"),
    ("05_B5_tach_dung_bang_xep_doc", "B5_ビル清掃_年間作業計画表", (1, 1, 17, 23),
     "Hai bảng xếp dọc: ks-xlsx-parser tách đúng", ["T1", "T2"], "ok"),
]


def render(name, stem, reg, title, tids, kind):
    v = json.loads((Path("out/d3_view") / f"{stem}.json").read_text(encoding="utf-8")); sh = v["sheets"][0]
    ans = json.loads((D / f"{stem}.json").read_text(encoding="utf-8")); T = {t["id"]: range_boundaries(t["range"]) for t in ans["tables"]}
    c1, r1, c2, r2 = reg; w = {c: max(14, round((float(sh["widths"].get(str(c), 8.43))) * 7)) for c in range(c1, c2 + 1)}
    sc = min(1.0, (MAXW - 40) / sum(w.values())); w = {c: max(9, round(x * sc)) for c, x in w.items()}
    X = {c: 40 + sum(w[k] for k in range(c1, c)) for c in range(c1, c2 + 2)}; Y = lambda r: 22 + (r - r1) * RH
    cells = {(c[0], c[1]): c for c in sh["cells"]}; skip = set(); parts = []
    mer = [range_boundaries(m) for m in sh["merged"]]
    bridge = [m for m in mer if ov(m, (c1, r1, c2, r2)) and sum(ov(m, T[t]) for t in T) >= 2] if kind == "bridge" else []
    span = {}
    for m in mer:
        if m[2] < c1 or m[0] > c2 or m[3] < r1 or m[1] > r2: continue
        span[(m[1], m[0])] = m
        for r in range(m[1], m[3] + 1):
            for c in range(m[0], m[2] + 1):
                if (r, c) != (m[1], m[0]): skip.add((r, c))
    box = lambda x, y, wd, h, cls, txt="", st="": parts.append(f'<div class="{cls}" style="left:{x}px;top:{y}px;width:{wd}px;height:{h}px;{st}">{txt}</div>')
    for c in range(c1, c2 + 1): box(X[c], 0, w[c], 22, "hd", L(c))
    for r in range(r1, r2 + 1): box(0, Y(r), 40, RH, "hd", str(r))
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            if (r, c) in skip: continue
            m = span.get((r, c)); rr2, cc2 = (min(m[3], r2), min(m[2], c2)) if m else (r, c)
            o = cells.get((r, c)); isb = bool(m) and m in bridge
            st = (f"background:{o[3]};" if o and o[3] else "") + ("font-weight:700;" if o and o[4] else "") + ("background:#ffd9a0;" if isb else "")
            box(X[c], Y(r), X[cc2 + 1] - X[c], (rr2 - r + 1) * RH, "ce", html.escape(o[2]) if o else "", st)
    for tid in tids:
        b = T[tid]; x1, y1 = X[max(b[0], c1)], Y(max(b[1], r1)); x2, y2 = X[min(b[2], c2) + 1], Y(min(b[3], r2) + 1)
        box(x1, y1, x2 - x1, y2 - y1, "tb", f'<span>bảng thật {tid}: {L(b[0])}{b[1]}:{L(b[2])}{b[3]}</span>')
    for k in v["tools"]["ks"]:
        kb = range_boundaries(k["range"])
        if k["kind"] == "chữ" or not ov(kb, reg) or (kind == "ok" and (kb[0] < c1 or kb[2] > c2)): continue
        x1, y1 = X[max(kb[0], c1)], Y(max(kb[1], r1)); x2, y2 = X[min(kb[2], c2) + 1], Y(min(kb[3], r2) + 1)
        box(x1 - 3, y1 - 3, x2 - x1 + 6, y2 - y1 + 6, "kb", f'<span>khối ks-xlsx-parser: {k["range"]}</span>')
    W, H = X[c2 + 1] + 20, Y(r2 + 1) + 20
    leg = '<span class="l1">▭ bảng thật</span><span class="l2">▭ khối ks-xlsx-parser</span>' + ('<span class="l3">■ ô gộp nối hai bảng</span>' if bridge else "")
    (OUT / f"{name}.html").write_text(f'''<!doctype html><meta charset="utf-8"><style>
body{{margin:0;background:#fff;font:12px/1.2 "Noto Sans CJK JP","Noto Sans JP",system-ui,sans-serif}}
h1{{font-size:17px;margin:12px 16px 4px}} p{{margin:0 16px 8px;font-size:13px;color:#333}} .leg span{{margin-right:18px;font-weight:600}}
.l1{{color:#1d4ed8}}.l2{{color:#dc2626}}.l3{{color:#b45309}}
.g{{position:relative;margin:0 16px;width:{W}px;height:{H}px}} .g div{{position:absolute;box-sizing:border-box}}
.hd{{background:#eef0f4;border:1px solid #d7dae0;font-size:10px;text-align:center;line-height:22px;color:#555}}
.ce{{border:1px solid #dfe2e8;padding:2px 3px;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;font-size:11px}}
.tb{{border:2px solid #1d4ed8;z-index:2}} .tb span{{position:absolute;left:2px;top:-17px;background:#1d4ed8;color:#fff;font-size:11px;padding:0 5px;white-space:nowrap}}
.kb{{border:3px dashed #dc2626;z-index:3}} .kb span{{position:absolute;right:2px;bottom:-19px;background:#dc2626;color:#fff;font-size:11px;padding:0 5px;white-space:nowrap}}
</style><h1>{html.escape(stem)}</h1><p>{html.escape(title)}</p><p class="leg">{leg}</p><div class="g">{"".join(parts)}</div>''', encoding="utf-8")
    return name, W + 32, H + 80


if __name__ == "__main__":
    import sys
    for case in CASES: print(*render(*case))
