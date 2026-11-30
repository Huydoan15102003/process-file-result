"""Fake Excel set for D5 (relationships between tables): data/excel_fake/d5_tables/.

The D4 set has few sheets with several tables, so a table -> table edge there hardly depends on where a tool puts
the table borders. Each workbook here has two or three tables on one sheet that read each other (a lookup table
next to a detail table, a summary table computed from a detail table, two tables touching with no empty row, a
three-level tree of sums), so the end-to-end table -> table score (rubric B2) depends on the blocks a tool finds.
Trades and numbers are invented and differ from the D4 set and from the names of the held-out set.

Built with the recorder of bench/make_excel_fake_d4.py (XBook / XSheet): every cell is written and recorded in
<file>.json at the same time; `tables` and `regions` give the blocks a reader should find. Data made by the
development agent: dev (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_d5 [data/excel_fake/d5_tables] [--check]
"""

from __future__ import annotations

import datetime as dt
import sys
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

from bench.make_excel_fake import BOX, DATE, DEC1, HDR, INT, PCT
from bench import make_excel_fake_d4 as d4
from bench.make_excel_fake_d4 import XBook, check, header, write_index

OUT = Path("data/excel_fake/d5_tables")


def rd(x: Decimal, q: str = "1") -> int | Decimal:
    v = x.quantize(Decimal(q), rounding=ROUND_HALF_UP)
    return int(v) if q == "1" else v


def e1(out):
    b = XBook(out, "E1_受託開発_見積書.xlsx", group="Semi-structured", level=3, title="システム受託開発 御見積書",
              plan_days=["D5"],
              description="Báo giá phát triển phần mềm: bảng đơn giá theo vai trò nằm bên phải bảng công số (cách 2 cột trống); "
                          "đơn giá của từng dòng tra từ bảng đó bằng VLOOKUP; 3 tiểu kế theo giai đoạn, tổng = cộng 3 tiểu kế; "
                          "ô tóm tắt đầu trang lấy tổng.",
              route="JSON", features=["2 bảng cạnh nhau trên 1 sheet", "VLOOKUP sang bảng bên cạnh", "tiểu kế theo nhóm",
                                      "tổng = cộng tiểu kế", "ô tóm tắt tham chiếu tổng"], tool_notes=[])
    s = b.sheet("見積書")
    s.widths({"A": 14, "B": 12, "C": 8, "D": 12, "E": 14, "F": 3, "G": 3, "H": 12, "I": 12})
    s.v("A1", "御見積書（システム受託開発）", **{"bold": True, "font_size": 14})
    rates = {"PM": 80000, "SE": 65000, "PG": 50000, "テスター": 40000}
    header(s, "H8", ["役割", "日額単価"])
    for i, (k, v) in enumerate(rates.items()):
        s.row(f"H{9 + i}", [k, v], [None, INT], **BOX)
    header(s, "A8", ["工程", "役割", "人日", "単価", "金額"])
    groups = [("要件定義", [("PM", 5), ("SE", 10)]), ("設計開発", [("SE", 20), ("PG", 40), ("PM", 6)]),
              ("テスト", [("テスター", 15), ("SE", 5)])]
    r, subs = 9, []
    for g, lines in groups:
        first = r
        for role, days in lines:
            s.row(f"A{r}", [g, role, days], **BOX)
            s.fx(f"D{r}", f"=VLOOKUP(B{r},$H$9:$I$12,2,FALSE)", rates[role], INT, meaning="単価 = 単価表から役割で検索", **BOX)
            s.fx(f"E{r}", f"=C{r}*D{r}", days * rates[role], INT, meaning="金額 = 人日 × 単価", **BOX)
            r += 1
        sub = sum(d * rates[x] for x, d in lines)
        s.v(f"A{r}", f"{g} 小計", **BOX)
        s.fx(f"E{r}", f"=SUM(E{first}:E{r - 1})", sub, INT, meaning=f"{g} 小計", **BOX)
        subs.append((r, sub))
        r += 1
    total = sum(x for _, x in subs)
    s.v(f"A{r}", "合計", **BOX)
    s.fx(f"E{r}", "=" + "+".join(f"E{x}" for x, _ in subs), total, INT, meaning="合計 = 工程小計の和", **BOX)
    tax = int(Decimal(total) * Decimal("0.1"))
    s.v("A3", "見積金額（税抜）", **BOX)
    s.fx("B3", f"=E{r}", total, INT, meaning="tóm tắt = 合計", rel={"kind": "reference_copy", "same_as": f"見積書!E{r}"}, **BOX)
    s.v("A4", "消費税（10%）", **BOX)
    s.fx("B4", "=ROUNDDOWN(B3*0.1,0)", tax, INT, meaning="消費税 = 税抜 × 10%", **BOX)
    s.v("A5", "合計（税込）", **BOX)
    s.fx("B5", "=B3+B4", total + tax, INT, meaning="税込 = 税抜 + 消費税", **BOX)
    s.table("T1", f"A8:E{r}", 1, ["工程", "役割", "人日", "単価", "金額"], "工数明細", "JSON", r - 8)
    s.table("T2", "H8:I12", 1, ["役割", "日額単価"], "単価表", "JSON", 4)
    s.region("A3:B5", "summary_box", "JSON", "B3 = tổng của 工数明細")
    return b.close()


def e2(out):
    b = XBook(out, "E2_美容室_月次歩合計算.xlsx", group="Structured", level=3, title="美容室 6月 歩合計算",
              plan_days=["D5"],
              description="Tính hoa hồng nhân viên salon: bảng nhân viên (tỷ lệ hoa hồng, lương cơ bản) ở trên; bảng doanh thu "
                          "từng ngày ở dưới; bảng hoa hồng bên phải bảng ngày, cộng doanh thu bằng SUMIF và tra tỷ lệ bằng "
                          "VLOOKUP từ bảng nhân viên.",
              route="JSON", features=["3 bảng trên 1 sheet", "SUMIF từ bảng ngày", "VLOOKUP từ bảng nhân viên",
                                      "dòng tổng của bảng hoa hồng"], tool_notes=[])
    s = b.sheet("6月歩合")
    s.widths({"A": 12, "B": 10, "C": 12, "D": 12, "E": 3, "F": 10, "G": 12, "H": 12, "I": 12})
    s.v("A1", "6月 歩合計算", **{"bold": True, "font_size": 14})
    staff = [("佐藤", Decimal("0.12"), 200000), ("鈴木", Decimal("0.10"), 210000), ("高橋", Decimal("0.15"), 190000)]
    header(s, "A3", ["スタッフ", "歩合率", "基本給"])
    for i, (n, p, base) in enumerate(staff):
        s.row(f"A{4 + i}", [n, float(p), base], [None, PCT, INT], **BOX)
    header(s, "A8", ["日付", "スタッフ", "施術売上", "物販売上"])
    days = [(1, "佐藤", 48000, 3200), (2, "鈴木", 52000, 0), (3, "高橋", 61000, 5400), (6, "佐藤", 39000, 2100),
            (7, "高橋", 57000, 0), (8, "鈴木", 44000, 6300), (9, "佐藤", 51000, 0), (13, "高橋", 66000, 4800),
            (14, "鈴木", 47000, 2500), (15, "佐藤", 43000, 1900), (20, "高橋", 58000, 3600), (21, "鈴木", 50000, 0)]
    for i, (d, n, a, m) in enumerate(days):
        s.row(f"A{9 + i}", [dt.date(2026, 6, d), n, a, m], [DATE, None, INT, INT], **BOX)
    last = 9 + len(days) - 1
    header(s, "F8", ["スタッフ", "売上計", "歩合", "支給額"])
    tot = [0, 0, 0]
    for i, (n, p, base) in enumerate(staff):
        r = 9 + i
        sales = sum(a + m for _, x, a, m in days if x == n)
        comm = rd(Decimal(sales) * p)
        s.v(f"F{r}", n, **BOX)
        s.fx(f"G{r}", f"=SUMIF($B$9:$B${last},F{r},$C$9:$C${last})+SUMIF($B$9:$B${last},F{r},$D$9:$D${last})", sales, INT,
             meaning="売上計 = 施術 + 物販 (SUMIF theo nhân viên)", **BOX)
        s.fx(f"H{r}", f"=ROUND(G{r}*VLOOKUP(F{r},$A$4:$C$6,2,FALSE),0)", comm, INT, meaning="歩合 = 売上計 × 歩合率", **BOX)
        s.fx(f"I{r}", f"=H{r}+VLOOKUP(F{r},$A$4:$C$6,3,FALSE)", comm + base, INT, meaning="支給額 = 歩合 + 基本給", **BOX)
        tot = [tot[0] + sales, tot[1] + comm, tot[2] + comm + base]
    s.v("F12", "合計", **BOX)
    for col, v in zip("GHI", tot):
        s.fx(f"{col}12", f"=SUM({col}9:{col}11)", v, INT, meaning=f"合計 {col}", **BOX)
    s.table("T1", "A3:C6", 1, ["スタッフ", "歩合率", "基本給"], "スタッフ表", "JSON", 3)
    s.table("T2", f"A8:D{last}", 1, ["日付", "スタッフ", "施術売上", "物販売上"], "日別売上", "JSON", len(days))
    s.table("T3", "F8:I12", 1, ["スタッフ", "売上計", "歩合", "支給額"], "歩合計算", "JSON", 4)
    return b.close()


def e3(out):
    b = XBook(out, "E3_運送_運賃計算.xlsx", group="Structured", level=3, title="運送 6月 運賃計算",
              plan_days=["D5"],
              description="Tính cước vận chuyển: sheet 運賃表 là bảng cước theo dải khoảng cách × dải trọng lượng; sheet 出荷明細 "
                          "có bảng lô hàng (cước tra bằng INDEX vào bảng cước) và bên phải là bảng tổng theo chủ hàng "
                          "(COUNTIF, SUMIF từ bảng lô hàng).",
              route="JSON", features=["bảng 2 chiều (ma trận)", "INDEX sang sheet khác", "COUNTIF / SUMIF sang bảng bên cạnh",
                                      "2 bảng trên 1 sheet"], tool_notes=[])
    t = b.sheet("運賃表")
    t.widths({"A": 16, "B": 11, "C": 11, "D": 11, "E": 11})
    t.v("A1", "運賃表（税抜・円）", **{"bold": True})
    header(t, "A3", ["距離帯＼重量帯", "〜100kg", "〜300kg", "〜500kg", "〜1000kg"])
    dist = ["〜50km", "〜100km", "〜200km", "〜400km"]
    matrix = [[3200, 4800, 6900, 11500], [4100, 6200, 8800, 14600], [5600, 8300, 11900, 19800],
              [7900, 11600, 16400, 27300]]
    for i, (d, row) in enumerate(zip(dist, matrix)):
        t.row(f"A{4 + i}", [d] + row, [None, INT, INT, INT, INT], **BOX)
    t.table("T1", "A3:E7", 1, ["距離帯＼重量帯", "〜100kg", "〜300kg", "〜500kg", "〜1000kg"], "運賃表", "JSON", 4)
    s = b.sheet("出荷明細")
    s.widths({"A": 12, "B": 14, "C": 10, "D": 10, "E": 12, "F": 3, "G": 3, "H": 14, "I": 8, "J": 12})
    s.v("A1", "6月 出荷明細", **{"bold": True})
    header(s, "A3", ["出荷日", "荷主", "距離帯No", "重量帯No", "運賃"])
    ships = [(2, "青葉食品", 1, 2), (3, "白石工業", 3, 4), (5, "青葉食品", 2, 1), (8, "緑川商事", 4, 3),
             (10, "白石工業", 1, 4), (12, "青葉食品", 3, 2), (15, "緑川商事", 2, 2), (18, "白石工業", 4, 1),
             (22, "青葉食品", 1, 1), (25, "緑川商事", 3, 3)]
    for i, (d, n, di, wi) in enumerate(ships):
        r = 4 + i
        s.row(f"A{r}", [dt.date(2026, 6, d), n, di, wi], [DATE, None, None, None], **BOX)
        s.fx(f"E{r}", f"=INDEX(運賃表!$B$4:$E$7,C{r},D{r})", matrix[di - 1][wi - 1], INT,
             meaning="運賃 = 運賃表[距離帯No, 重量帯No]", **BOX)
    last = 4 + len(ships) - 1
    tot = sum(matrix[di - 1][wi - 1] for _, _, di, wi in ships)
    s.v(f"D{last + 1}", "合計", **BOX)
    s.fx(f"E{last + 1}", f"=SUM(E4:E{last})", tot, INT, meaning="運賃合計", **BOX)
    header(s, "H3", ["荷主", "件数", "運賃計"])
    owners = ["青葉食品", "白石工業", "緑川商事"]
    for i, n in enumerate(owners):
        r = 4 + i
        s.v(f"H{r}", n, **BOX)
        s.fx(f"I{r}", f"=COUNTIF($B$4:$B${last},H{r})", sum(1 for x in ships if x[1] == n), None, meaning="件数", **BOX)
        s.fx(f"J{r}", f"=SUMIF($B$4:$B${last},H{r},$E$4:$E${last})",
             sum(matrix[di - 1][wi - 1] for _, x, di, wi in ships if x == n), INT, meaning="荷主別 運賃計", **BOX)
    s.v("H7", "合計", **BOX)
    s.fx("I7", "=SUM(I4:I6)", len(ships), None, meaning="件数 合計", **BOX)
    s.fx("J7", "=SUM(J4:J6)", tot, INT, meaning="運賃計 合計", **BOX)
    s.table("T2", f"A3:E{last + 1}", 1, ["出荷日", "荷主", "距離帯No", "重量帯No", "運賃"], "出荷明細", "JSON", len(ships))
    s.table("T3", "H3:J7", 1, ["荷主", "件数", "運賃計"], "荷主別請求", "JSON", 3)
    return b.close()


def e4(out):
    b = XBook(out, "E4_研修会社_予算実績.xlsx", group="Structured", level=4, title="研修 予算・実績（上期）",
              plan_days=["D5"],
              description="Ngân sách và thực tế các khoá đào tạo: bảng ngân sách (4 cột) và bảng thực tế (5 cột) nằm sát nhau, "
                          "không có dòng trống ở giữa, lưới cột khác nhau; cột 予算差異 của bảng thực tế tra ngân sách bằng "
                          "VLOOKUP từ bảng phía trên.",
              route="JSON", features=["2 bảng sát nhau không dòng trống", "số cột khác nhau", "VLOOKUP sang bảng phía trên",
                                      "dòng tổng của mỗi bảng", "chênh lệch tổng = tổng thực tế − tổng ngân sách"],
              tool_notes=[])
    s = b.sheet("研修予算実績")
    s.widths({"A": 18, "B": 10, "C": 12, "D": 14, "E": 14})
    s.v("A1", "研修 予算・実績（2026年度 上期）", **{"bold": True, "font_size": 13})
    header(s, "A3", ["研修名", "回数", "単価", "予算額"])
    plan = [("新人研修", 2, 450000), ("管理職研修", 3, 380000), ("営業研修", 4, 220000), ("安全衛生研修", 2, 150000)]
    for i, (n, k, p) in enumerate(plan):
        r = 4 + i
        s.row(f"A{r}", [n, k, p], [None, None, INT], **BOX)
        s.fx(f"D{r}", f"=B{r}*C{r}", k * p, INT, meaning="予算額 = 回数 × 単価", **BOX)
    budget = sum(k * p for _, k, p in plan)
    s.v("C8", "予算計", **BOX)
    s.fx("D8", "=SUM(D4:D7)", budget, INT, meaning="予算計", **BOX)
    header(s, "A9", ["研修名", "実施回数", "参加者数", "実績額", "予算差異"])
    act = [("新人研修", 2, 38, 912000), ("管理職研修", 2, 21, 744000), ("営業研修", 4, 55, 861000),
           ("安全衛生研修", 3, 64, 228000)]
    pmap = {n: k * p for n, k, p in plan}
    for i, (n, k, ppl, amt) in enumerate(act):
        r = 10 + i
        s.row(f"A{r}", [n, k, ppl, amt], [None, None, None, INT], **BOX)
        s.fx(f"E{r}", f"=D{r}-VLOOKUP(A{r},$A$4:$D$7,4,FALSE)", amt - pmap[n], INT, meaning="予算差異 = 実績額 − 予算額", **BOX)
    actual = sum(x[3] for x in act)
    s.v("C14", "実績計", **BOX)
    s.fx("D14", "=SUM(D10:D13)", actual, INT, meaning="実績計", **BOX)
    s.fx("E14", "=D14-D8", actual - budget, INT, meaning="差異計 = 実績計 − 予算計", **BOX)
    s.table("T1", "A3:D8", 1, ["研修名", "回数", "単価", "予算額"], "予算", "JSON", 4, "dòng 8 là tổng")
    s.table("T2", "A9:E14", 1, ["研修名", "実施回数", "参加者数", "実績額", "予算差異"], "実績", "JSON", 4,
            "tiêu đề ở dòng 9, ngay dưới dòng tổng của bảng 予算")
    return b.close()


def e5(out):
    b = XBook(out, "E5_洋菓子工房_製造原価.xlsx", group="Structured", level=4, title="洋菓子 製造原価（ショートケーキ・ロール）",
              plan_days=["D5"],
              description="Giá thành sản xuất bánh: bảng chi phí có cây tổng 3 tầng (生地 小計, クリーム 小計 → 材料費計; "
                          "加工費計; 総原価 = 材料費計 + 加工費計); bảng phân bổ theo sản phẩm bên dưới lấy 総原価 × tỷ lệ.",
              route="JSON", features=["cây tổng 3 tầng", "tiểu kế của tiểu kế", "bảng dưới lấy tổng của bảng trên",
                                      "giá 1 sản phẩm có 1 chữ số thập phân"], tool_notes=[])
    s = b.sheet("原価計算")
    s.widths({"A": 10, "B": 14, "C": 10, "D": 10, "E": 14})
    s.v("A1", "製造原価計算（6月）", **{"bold": True, "font_size": 13})
    header(s, "A3", ["区分", "項目", "数量", "単価", "金額"])
    rows = {"生地": [("小麦粉", 120, 260), ("バター", 45, 1450), ("砂糖", 60, 230)],
            "クリーム": [("生クリーム", 80, 980), ("いちご", 30, 1800)]}
    r, subs = 4, {}
    for g, items in rows.items():
        first = r
        for n, q, p in items:
            s.row(f"A{r}", ["材料費", n, q, p], [None, None, None, INT], **BOX)
            s.fx(f"E{r}", f"=C{r}*D{r}", q * p, INT, meaning="金額 = 数量 × 単価", **BOX)
            r += 1
        subs[g] = (r, sum(q * p for _, q, p in items))
        s.v(f"B{r}", f"{g} 小計", **BOX)
        s.fx(f"E{r}", f"=SUM(E{first}:E{r - 1})", subs[g][1], INT, meaning=f"{g} 小計", **BOX)
        r += 1
    mat = sum(v for _, v in subs.values())
    s.v(f"A{r}", "材料費計", **BOX)
    s.fx(f"E{r}", f"=E{subs['生地'][0]}+E{subs['クリーム'][0]}", mat, INT, meaning="材料費計 = 生地小計 + クリーム小計", **BOX)
    mat_row = r
    r += 1
    proc = [("人件費", 160, 1250), ("光熱費", 1, 48000)]
    first = r
    for n, q, p in proc:
        s.row(f"A{r}", ["加工費", n, q, p], [None, None, None, INT], **BOX)
        s.fx(f"E{r}", f"=C{r}*D{r}", q * p, INT, meaning="金額 = 数量 × 単価", **BOX)
        r += 1
    pc = sum(q * p for _, q, p in proc)
    s.v(f"A{r}", "加工費計", **BOX)
    s.fx(f"E{r}", f"=SUM(E{first}:E{r - 1})", pc, INT, meaning="加工費計", **BOX)
    proc_row = r
    r += 1
    total = mat + pc
    s.v(f"A{r}", "総原価", **BOX)
    s.fx(f"E{r}", f"=E{mat_row}+E{proc_row}", total, INT, meaning="総原価 = 材料費計 + 加工費計", **BOX)
    tot_row = r
    s.table("T1", f"A3:E{tot_row}", 1, ["区分", "項目", "数量", "単価", "金額"], "原価明細", "JSON", tot_row - 3)
    h = tot_row + 2
    header(s, f"A{h}", ["製品", "生産数", "配分比", "原価配分", "1個原価"])
    prods = [("ショートケーキ", 420, Decimal("0.6")), ("ロールケーキ", 260, Decimal("0.4"))]
    alloc_sum = 0
    for i, (n, k, ratio) in enumerate(prods):
        rr = h + 1 + i
        alloc = rd(Decimal(total) * ratio)
        alloc_sum += alloc
        s.row(f"A{rr}", [n, k, float(ratio)], [None, None, PCT], **BOX)
        s.fx(f"D{rr}", f"=ROUND($E${tot_row}*C{rr},0)", alloc, INT, meaning="原価配分 = 総原価 × 配分比", **BOX)
        s.fx(f"E{rr}", f"=ROUND(D{rr}/B{rr},1)", float(rd(Decimal(alloc) / Decimal(k), "0.1")), DEC1,
             meaning="1個原価 = 原価配分 ÷ 生産数", **BOX)
    end = h + len(prods) + 1
    s.v(f"A{end}", "合計", **BOX)
    s.fx(f"D{end}", f"=SUM(D{h + 1}:D{end - 1})", alloc_sum, INT, meaning="原価配分 合計", **BOX)
    s.table("T2", f"A{h}:E{end}", 1, ["製品", "生産数", "配分比", "原価配分", "1個原価"], "製品別原価", "JSON", len(prods))
    return b.close()


BUILDERS = [e1, e2, e3, e4, e5]


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else OUT
    out.mkdir(parents=True, exist_ok=True)
    for b in BUILDERS:  # the D4 recorder looks up observed tool notes by file prefix; none yet for this set
        d4.NOTES.setdefault(b.__name__.upper(), [])
    exps = [build(out) for build in BUILDERS]
    write_index(out, exps)
    print(f"{len(exps)} files -> {out}")
    if "--check" in args:
        problems, accepted = check(out)
        for a in accepted:
            print("accepted:", a)
        print("\n".join(problems) or "check: LibreOffice (recalculated and saved views) and openpyxl match the JSON")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
