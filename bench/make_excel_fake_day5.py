"""Simple Excel set for D5 (where each number comes from): data/excel_fake/day5/.

The first D5 sets (d4_formula, d5_tables) had chains of 7 sheets and functions few offices use, too heavy to show.
This set keeps every case D5 has to show, one or two per workbook, in documents a sales office sees (quotes,
invoices, monthly sales, a shared price list), with at most 3 sheets (4 for the quarter), at most 10 rows per table
and round numbers:

    S1  quote with a tree of sums: subtotals, a fee and a tax computed from a subtotal, the total rows right
        under the table (a weak point of automatic table splitting)
    S2  price table on the same sheet, the detail table touching it with no empty row (the other weak point)
    S3  invoice reading the price list on another sheet
    S4  quote reading a shared price list in another workbook (S4s, in the set)
    S5  quarter sales: one formula adds the same cell of 3 month sheets; a month chosen in a cell (INDIRECT)
    S6  same formula on two sheets gives two numbers: a sheet-scoped name next to a workbook name
    S7  budget: a summary table reading the detail table next to it (SUMIF); a reserve computed on a total that
        holds it (circular, iterative calculation on)
    S8  owner report: receipts -> totals per building -> report, 3 sheets in a row

The total row of a table is a region of its own (as in the D4 set), not part of the table. Sheet names and labels are
Japanese; `meta.sheet_vi` gives a Vietnamese name for each sheet, for the page that shows the set.
Trades, names and numbers are invented and differ from the earlier sets and from the names of the held-out set.

Built with the recorder of bench/make_excel_fake_d4.py (XBook / XSheet): every cell is written and recorded in
<file>.json at the same time. Data made by the development agent: dev (data/_usage.md).

Usage: .venv/bin/python -m bench.make_excel_fake_day5 [data/excel_fake/day5] [--check]
"""

from __future__ import annotations

import sys
from pathlib import Path

from bench.make_excel_fake import BOX, INT, PCT
from bench import make_excel_fake_d4 as d4
from bench.make_excel_fake_d4 import XBook, check, header, write_index

OUT = Path("data/excel_fake/day5")
VI = {"会場": "địa điểm", "人件費": "nhân sự", "制作": "làm ấn phẩm", "飲食": "ăn uống", "本店": "cửa hàng chính", "駅前店": "cửa hàng gần ga",
      "公園店": "cửa hàng công viên", "日常清掃": "vệ sinh hằng ngày", "床ワックス": "đánh bóng sàn", "窓ガラス": "lau kính",
      "一般": "khách thường (5%)", "特約店": "đại lý (12%)", "入金額": "Tiền nhận", "管理手数料": "Phí quản lý", "修繕費": "Sửa chữa"}  # Vietnamese for the meanings recorded with each formula


def book(out, file, title, vi, level, description, features, sheet_vi, calc=None):
    b = XBook(out, file, group="Semi-structured", level=level, title=title, plan_days=["D5"], description=description,
              route="JSON", features=features, tool_notes=[], calc=calc)
    b.meta["title_vi"] = vi
    b.meta["sheet_vi"] = sheet_vi
    return b


def s1(out):
    b = book(out, "S1_看板製作_御見積書.xlsx", "看板製作 御見積書", "Báo giá làm biển hiệu", 2,
             "Báo giá 1 sheet: 5 dòng hàng (số lượng × đơn giá), 2 tiểu kế, 諸経費 10% và 消費税 10% tính từ tiểu kế, tổng; "
             "ô thuế suất đặt tên 税率; các dòng tổng nằm ngay dưới bảng hàng.",
             ["cây Tổng → Tiểu kế → Dòng 3 tầng", "phí và thuế tính từ tiểu kế", "tên đặt cho ô (税率)", "dòng tổng sát dưới bảng"],
             {"見積書": "Báo giá"})
    s = b.sheet("見積書")
    s.widths({"A": 10, "B": 22, "C": 8, "D": 10, "E": 12})
    s.v("A1", "御見積書（看板製作）", **{"bold": True, "font_size": 14})
    header(s, "A6", ["区分", "品名", "数量", "単価", "金額"])
    lines = {7: ("製作", "アクリル切文字", 12, 8500), 8: ("製作", "アルミ複合板", 2, 24000), 9: ("製作", "LED照明ユニット", 4, 15500),
             11: ("施工", "取付工事", 1, 65000), 12: ("施工", "高所作業車", 1, 38000)}
    for r, (g, n, q, p) in lines.items():
        s.row(f"A{r}", [g, n, q, p], [None, None, INT, INT], **BOX)
        s.fx(f"E{r}", f"=C{r}*D{r}", q * p, INT, meaning=f"Thành tiền của {n} = số lượng × đơn giá", **BOX)
    s.v("B10", "製作費 小計", **BOX)
    s.fx("E10", "=SUM(E7:E9)", 212000, INT, meaning="Tiểu kế phần làm biển: cộng 3 dòng hàng", **BOX)
    s.v("B13", "施工費 小計", **BOX)
    s.fx("E13", "=SUM(E11:E12)", 103000, INT, meaning="Tiểu kế phần lắp đặt: cộng 2 dòng hàng", **BOX)
    s.v("B14", "諸経費", **BOX)
    s.v("D14", 0.1, PCT, **BOX)
    s.fx("E14", "=ROUND((E10+E13)*D14,0)", 31500, INT, meaning="Phí chung 10%, tính trên 2 tiểu kế", **BOX)
    s.v("B15", "税抜合計", **BOX)
    s.fx("E15", "=E10+E13+E14", 346500, INT, meaning="Tiền chưa thuế = 2 tiểu kế + phí chung", **BOX)
    s.v("B16", "消費税", **BOX)
    s.v("D16", 0.1, PCT, **BOX)
    b.xname("税率", "見積書!$D$16", "range")
    s.fx("E16", "=ROUNDDOWN(E15*税率,0)", 34650, INT, meaning="Thuế = tiền chưa thuế × thuế suất (ô đặt tên 税率)", **BOX)
    s.v("B17", "合計", **BOX)
    s.fx("E17", "=E15+E16", 381150, INT, meaning="Tổng tiền báo giá có thuế", **BOX)
    s.v("A3", "御見積金額（税込）", **BOX)
    s.fx("B3", "=E17", 381150, INT, meaning="Số tiền báo giá ghi ở đầu trang, chép từ ô tổng", rel={"kind": "reference_copy", "same_as": "見積書!E17"}, **BOX)
    s.table("T1", "A6:E12", 1, ["区分", "品名", "数量", "単価", "金額"], "見積明細", "JSON", 6, "dòng 10 là 小計 giữa bảng")
    s.region("A13:E17", "totals", "JSON", "小計 / 諸経費 / 税 / 合計 ngay dưới bảng, không có dòng trống")
    s.region("A3:B3", "summary_box", "JSON", "B3 = 合計")
    return b.close()


def s2(out):
    b = book(out, "S2_ビル清掃_作業見積.xlsx", "ビル清掃 作業見積", "Báo giá vệ sinh toà nhà", 2,
             "Báo giá 1 sheet: bảng đơn giá theo loại việc (A3:B6) và bảng chi tiết (A7:E12) nằm sát nhau, không có dòng trống, "
             "số cột khác nhau; đơn giá từng dòng tra từ bảng đơn giá bằng VLOOKUP; dòng 13 là tổng, ngay dưới bảng.",
             ["tra bảng trong cùng sheet", "hai bảng sát nhau không dòng trống", "dòng tổng sát dưới bảng"],
             {"見積": "Báo giá"})
    s = b.sheet("見積")
    s.widths({"A": 14, "B": 12, "C": 8, "D": 10, "E": 12})
    s.v("A1", "清掃作業 見積（月額）", **{"bold": True, "font_size": 14})
    header(s, "A3", ["作業区分", "単価"])
    rates = {"日常清掃": 3000, "床ワックス": 12000, "窓ガラス": 8000}
    for i, (k, v) in enumerate(rates.items()):
        s.row(f"A{4 + i}", [k, v], [None, INT], **BOX)
    header(s, "A7", ["作業区分", "場所", "回数", "単価", "金額"])
    jobs = [("日常清掃", "1階ロビー", 20), ("日常清掃", "2階事務所", 20), ("床ワックス", "1階ロビー", 2),
            ("窓ガラス", "外周", 1), ("床ワックス", "2階事務所", 1)]
    total = 0
    for i, (k, place, n) in enumerate(jobs):
        r = 8 + i
        s.row(f"A{r}", [k, place, n], [None, None, INT], **BOX)
        s.fx(f"D{r}", f"=VLOOKUP(A{r},$A$4:$B$6,2,FALSE)", rates[k], INT, meaning=f"Đơn giá của việc {VI[k]}, tra từ bảng đơn giá", **BOX)
        s.fx(f"E{r}", f"=C{r}*D{r}", n * rates[k], INT, meaning=f"Thành tiền việc {VI[k]} ở {place} = số lần × đơn giá", **BOX)
        total += n * rates[k]
    s.v("A13", "合計", **BOX)
    s.fx("E13", "=SUM(E8:E12)", total, INT, meaning="Tổng tiền báo giá", **BOX)
    s.table("T1", "A3:B6", 1, ["作業区分", "単価"], "単価表", "JSON", 3)
    s.table("T2", "A7:E12", 1, ["作業区分", "場所", "回数", "単価", "金額"], "作業明細", "JSON", 5, "sát ngay dưới T1, không dòng trống")
    s.region("A13:E13", "totals", "JSON", "合計 ngay dưới T2")
    return b.close()


def s3(out):
    b = book(out, "S3_印刷_請求書.xlsx", "印刷 請求書", "Hoá đơn in ấn", 2,
             "Hoá đơn 2 sheet: tên hàng và đơn giá trên hoá đơn tra từ sheet 商品マスタ bằng VLOOKUP theo mã hàng; tiểu kế, thuế 10%, tổng.",
             ["tra bảng ở sheet khác", "thuế 10%"], {"請求書": "Hoá đơn", "商品マスタ": "Danh mục hàng"})
    s = b.sheet("請求書")
    m = b.sheet("商品マスタ")
    m.widths({"A": 8, "B": 22, "C": 10})
    header(m, "A1", ["品番", "品名", "単価"])
    items = {"P-01": ("名刺（100枚）", 1800), "P-02": ("チラシA4（1,000枚）", 9800), "P-03": ("封筒（500枚）", 7500),
             "P-04": ("ポスターB2", 2400), "P-05": ("パンフレット（500部）", 68000), "P-06": ("デザイン料", 30000)}
    for i, (k, (n, p)) in enumerate(items.items()):
        m.row(f"A{2 + i}", [k, n, p], [None, None, INT], **BOX)
    m.table("T1", "A1:C7", 1, ["品番", "品名", "単価"], "商品マスタ", "DB", 6)
    s.widths({"A": 10, "B": 22, "C": 8, "D": 10, "E": 12})
    s.v("A1", "御請求書", **{"bold": True, "font_size": 14})
    header(s, "A6", ["品番", "品名", "数量", "単価", "金額"])
    lines = [("P-01", 5), ("P-02", 3), ("P-04", 10), ("P-05", 1), ("P-06", 1)]
    sub = 0
    for i, (k, q) in enumerate(lines):
        r = 7 + i
        s.v(f"A{r}", k, **BOX)
        s.fx(f"B{r}", f"=VLOOKUP(A{r},商品マスタ!$A$2:$C$7,2,FALSE)", items[k][0], meaning="Tên hàng, tra từ danh mục hàng theo mã hàng", **BOX)
        s.v(f"C{r}", q, INT, **BOX)
        s.fx(f"D{r}", f"=VLOOKUP(A{r},商品マスタ!$A$2:$C$7,3,FALSE)", items[k][1], INT, meaning="Đơn giá, tra từ danh mục hàng theo mã hàng", **BOX)
        s.fx(f"E{r}", f"=C{r}*D{r}", q * items[k][1], INT, meaning="Thành tiền = số lượng × đơn giá", **BOX)
        sub += q * items[k][1]
    tax = sub // 10
    s.v("D13", "小計", **BOX)
    s.fx("E13", "=SUM(E7:E11)", sub, INT, meaning="Tiểu kế: cộng các dòng hàng", **BOX)
    s.v("D14", "消費税", **BOX)
    s.fx("E14", "=ROUNDDOWN(E13*0.1,0)", tax, INT, meaning="Thuế 10% của tiểu kế", **BOX)
    s.v("D15", "合計", **BOX)
    s.fx("E15", "=E13+E14", sub + tax, INT, meaning="Tổng tiền hoá đơn có thuế", **BOX)
    s.v("A4", "ご請求金額", **BOX)
    s.fx("B4", "=E15", sub + tax, INT, meaning="Số tiền cần trả ghi ở đầu trang, chép từ ô tổng", rel={"kind": "reference_copy", "same_as": "請求書!E15"}, **BOX)
    s.table("T1", "A6:E11", 1, ["品番", "品名", "数量", "単価", "金額"], "請求明細", "JSON", 5)
    s.region("D13:E15", "totals", "JSON", "小計 / 消費税 / 合計 (cách bảng 1 dòng trống)")
    s.region("A4:B4", "summary_box", "JSON", "B4 = 合計")
    return b.close()


S4S = {"C2": 980, "C3": 450, "C4": 1200, "C5": 3600}


def s4_source(out):
    b = book(out, "S4s_共通単価表.xlsx", "共通単価表", "Bảng giá chung (file nguồn của S4)", 1,
             "File bảng giá chung: 1 bảng mã hàng / tên / đơn giá. Báo giá S4 lấy đơn giá từ file này qua liên kết ngoài.",
             ["nguồn của liên kết ngoài", "1 bảng từ A1"], {"単価": "Bảng giá"})
    s = b.sheet("単価")
    s.widths({"A": 8, "B": 20, "C": 10})
    header(s, "A1", ["品番", "品名", "単価"])
    names = {"C2": ("K-01", "コピー用紙A4（500枚）"), "C3": ("K-02", "ボールペン（10本）"), "C4": ("K-03", "クリアファイル（50枚）"),
             "C5": ("K-04", "トナーカートリッジ")}
    for i, (cell, (k, n)) in enumerate(names.items()):
        s.row(f"A{2 + i}", [k, n, S4S[cell]], [None, None, INT], **BOX)
    s.table("T1", "A1:C5", 1, ["品番", "品名", "単価"], "共通単価", "DB", 4)
    return b.close()


def s4(out):
    b = book(out, "S4_事務用品_御見積書.xlsx", "事務用品 御見積書", "Báo giá văn phòng phẩm", 2,
             "Báo giá 1 sheet: đơn giá từng dòng lấy từ file bảng giá chung 「S4s_共通単価表.xlsx」 (có trong bộ) qua liên kết ngoài; "
             "tiểu kế, thuế 10%, tổng.", ["lấy số từ file khác (liên kết ngoài thật)", "thuế 10%"], {"見積書": "Báo giá"})
    n = b.external("S4s_共通単価表.xlsx", "単価", S4S, present_in_set=True, note="Cache trong externalLink1.xml = giá trị hiện tại của file nguồn.")
    s = b.sheet("見積書")
    s.widths({"A": 22, "B": 8, "C": 10, "D": 12})
    s.v("A1", "御見積書（事務用品）", **{"bold": True, "font_size": 14})
    header(s, "A5", ["品名", "数量", "単価", "金額"])
    lines = [("コピー用紙A4（500枚）", 40, "C2"), ("ボールペン（10本）", 20, "C3"), ("クリアファイル（50枚）", 10, "C4"), ("トナーカートリッジ", 5, "C5")]
    sub = 0
    for i, (name, q, cell) in enumerate(lines):
        r = 6 + i
        s.row(f"A{r}", [name, q], [None, INT], **BOX)
        s.fx(f"C{r}", f"='[{n}]単価'!${cell[0]}${cell[1:]}", S4S[cell], INT, meaning=f"Đơn giá của {name}, lấy từ file bảng giá chung", **BOX)
        s.fx(f"D{r}", f"=B{r}*C{r}", q * S4S[cell], INT, meaning="Thành tiền = số lượng × đơn giá", **BOX)
        sub += q * S4S[cell]
    tax = sub // 10
    s.v("C11", "小計", **BOX)
    s.fx("D11", "=SUM(D6:D9)", sub, INT, meaning="Tiểu kế: cộng các dòng hàng", **BOX)
    s.v("C12", "消費税", **BOX)
    s.fx("D12", "=ROUNDDOWN(D11*0.1,0)", tax, INT, meaning="Thuế 10% của tiểu kế", **BOX)
    s.v("C13", "合計", **BOX)
    s.fx("D13", "=D11+D12", sub + tax, INT, meaning="Tổng tiền báo giá có thuế", **BOX)
    s.table("T1", "A5:D9", 1, ["品名", "数量", "単価", "金額"], "見積明細", "JSON", 4)
    s.region("C11:D13", "totals", "JSON", "小計 / 消費税 / 合計")
    return b.close()


def s5(out):
    b = book(out, "S5_カフェ_第1四半期売上.xlsx", "カフェ 第1四半期売上", "Doanh thu quý 1 chuỗi cà phê", 3,
             "4 sheet: 四半期集計 và 3 sheet tháng giống nhau (doanh thu 3 cửa hàng + tổng). Tổng quý theo cửa hàng = SUM('4月:6月'!B4) "
             "(một công thức cộng cùng ô của 3 sheet); ô B9 chọn tháng, B10 lấy tổng tháng đó bằng INDIRECT.",
             ["một công thức cộng cùng ô của 3 sheet", "chọn tháng trong ô (INDIRECT)"],
             {"四半期集計": "Tổng hợp quý", "4月": "Tháng 4", "5月": "Tháng 5", "6月": "Tháng 6"})
    q = b.sheet("四半期集計")
    sales = {"4月": [1820000, 2350000, 960000], "5月": [1950000, 2410000, 1180000], "6月": [1760000, 2290000, 1050000]}
    shops = ["本店", "駅前店", "公園店"]
    for mon, v in sales.items():
        s = b.sheet(mon)
        s.widths({"A": 10, "B": 14})
        s.v("A1", f"{mon} 売上", **{"bold": True})
        header(s, "A3", ["店舗", "売上"])
        for i, (shop, x) in enumerate(zip(shops, v)):
            s.row(f"A{4 + i}", [shop, x], [None, INT], **BOX)
        s.v("A7", "合計", **BOX)
        s.fx("B7", "=SUM(B4:B6)", sum(v), INT, meaning=f"Tổng doanh thu tháng {mon[:-1]} của 3 cửa hàng", **BOX)
        s.table("T1", "A3:B6", 1, ["店舗", "売上"], f"{mon}売上", "JSON", 3)
        s.region("A7:B7", "totals", "JSON", "合計")
    q.widths({"A": 12, "B": 14})
    q.v("A1", "第1四半期 売上集計", **{"bold": True, "font_size": 14})
    header(q, "A3", ["店舗", "四半期計"])
    for i, shop in enumerate(shops):
        r = 4 + i
        q.v(f"A{r}", shop, **BOX)
        q.fx(f"B{r}", f"=SUM('4月:6月'!B{r})", sum(v[i] for v in sales.values()), INT,
             meaning=f"Doanh thu quý của {shop} ({VI[shop]}) = cộng 3 tháng", **BOX)
    q.v("A7", "合計", **BOX)
    q.fx("B7", "=SUM(B4:B6)", sum(sum(v) for v in sales.values()), INT, meaning="Tổng doanh thu quý của 3 cửa hàng", **BOX)
    q.v("A9", "月を選択", **BOX)
    q.v("B9", "5月", **BOX)
    q.fx("B10", "=INDIRECT(\"'\"&B9&\"'!B7\")", sum(sales["5月"]), INT, resolved=["5月!B7"],
         meaning="Doanh thu của tháng ghi ở ô B9 (đổi tháng thì đổi số)", **BOX)
    q.v("A10", "選択月の売上", **BOX)
    q.table("T1", "A3:B6", 1, ["店舗", "四半期計"], "四半期集計", "JSON", 3)
    q.region("A7:B7", "totals", "JSON", "合計")
    q.region("A9:B10", "selector", "JSON", "ô chọn tháng và kết quả")
    return b.close()


def s6(out):
    b = book(out, "S6_文具卸_注文書.xlsx", "文具卸 注文書", "Đơn đặt hàng văn phòng phẩm (2 loại khách)", 3,
             "3 sheet: 設定 (2 mức chiết khấu), 一般 và 特約店 có cùng bảng và cùng công thức =-ROUND(D7*割引率,0). Tên 割引率 cấp file "
             "trỏ 設定!B2 (5%); sheet 特約店 có tên 割引率 riêng trỏ 設定!B3 (12%), nên cùng công thức ra số khác.",
             ["tên cấp sheet trùng tên cấp file", "cùng công thức khác kết quả", "tham chiếu sheet khác qua tên"],
             {"設定": "Cài đặt", "一般": "Khách thường", "特約店": "Đại lý"})
    st = b.sheet("設定")
    st.widths({"A": 14, "B": 8})
    st.v("A1", "割引設定", **{"bold": True})
    st.row("A2", ["標準割引率", 0.05], [None, PCT], **BOX)
    st.row("A3", ["特約店割引率", 0.12], [None, PCT], **BOX)
    b.xname("割引率", "設定!$B$2", "range")
    b.xname("割引率", "設定!$B$3", "range", scope="特約店")
    st.region("A2:B3", "settings", "JSON", "2 mức chiết khấu")
    for name, rate, title in [("一般", 0.05, "注文書（一般）"), ("特約店", 0.12, "注文書（特約店）")]:
        s = b.sheet(name)
        s.widths({"A": 18, "B": 8, "C": 10, "D": 12})
        s.v("A1", title, **{"bold": True, "font_size": 14})
        header(s, "A3", ["品名", "数量", "単価", "金額"])
        for i, (n, q, p) in enumerate([("ボールペン（10本）", 20, 1000), ("コピー用紙（5箱）", 4, 12500), ("ファイル（10冊）", 15, 2000)]):
            r = 4 + i
            s.row(f"A{r}", [n, q, p], [None, INT, INT], **BOX)
            s.fx(f"D{r}", f"=B{r}*C{r}", q * p, INT, meaning="Thành tiền = số lượng × đơn giá", **BOX)
        disc = -round(100000 * rate)
        net = 100000 + disc
        tax = net // 10
        s.v("A7", "小計", **BOX)
        s.fx("D7", "=SUM(D4:D6)", 100000, INT, meaning="Tiểu kế: cộng các dòng hàng", **BOX)
        s.v("A8", "割引", **BOX)
        s.fx("D8", "=-ROUND(D7*割引率,0)", disc, INT, meaning=f"Chiết khấu = tiểu kế × tỉ lệ chiết khấu của {VI[name]}", **BOX)
        s.v("A9", "割引後", **BOX)
        s.fx("D9", "=D7+D8", net, INT, meaning="Tiền sau chiết khấu", **BOX)
        s.v("A10", "消費税", **BOX)
        s.fx("D10", "=ROUNDDOWN(D9*0.1,0)", tax, INT, meaning="Thuế 10% của tiền sau chiết khấu", **BOX)
        s.v("A11", "合計", **BOX)
        s.fx("D11", "=D9+D10", net + tax, INT, meaning="Tổng tiền đơn hàng có thuế", **BOX)
        s.table("T1", "A3:D6", 1, ["品名", "数量", "単価", "金額"], f"注文明細（{name}）", "JSON", 3)
        s.region("A7:D11", "totals", "JSON", "小計 / 割引 / 税 / 合計 ngay dưới bảng")
    return b.close()


def s7(out):
    b = book(out, "S7_イベント運営_実施予算.xlsx", "イベント運営 実施予算", "Ngân sách tổ chức sự kiện", 3,
             "1 sheet: bảng chi tiết chi phí (A3:C11) và bảng tổng theo nhóm (E3:F7) bên phải, cách 1 cột trống; mỗi nhóm = SUMIF trên bảng chi tiết. "
             "予備費 = 5% của 総予算, mà 総予算 = 小計 + 予備費 (tham chiếu vòng, file bật tính lặp).",
             ["bảng → bảng trên cùng sheet (SUMIF)", "ô tự tham chiếu (vòng), tính lặp"], {"予算": "Ngân sách"},
             calc={"iterate": True})
    s = b.sheet("予算")
    s.widths({"A": 8, "B": 14, "C": 12, "D": 3, "E": 16, "F": 12})
    s.v("A1", "イベント実施予算", **{"bold": True, "font_size": 14})
    header(s, "A3", ["区分", "項目", "金額"])
    rows = [("会場", "会場使用料", 450000), ("会場", "音響・照明", 180000), ("人件費", "スタッフ", 240000), ("人件費", "司会", 80000),
            ("制作", "パンフレット", 95000), ("制作", "看板・装飾", 130000), ("飲食", "ケータリング", 270000), ("飲食", "ドリンク", 75000)]
    for i, r in enumerate(rows):
        s.row(f"A{4 + i}", list(r), [None, None, INT], **BOX)
    header(s, "E3", ["区分", "金額"])
    groups = ["会場", "人件費", "制作", "飲食"]
    for i, g in enumerate(groups):
        r = 4 + i
        s.v(f"E{r}", g, **BOX)
        s.fx(f"F{r}", f"=SUMIF($A$4:$A$11,E{r},$C$4:$C$11)", sum(x for k, _, x in rows if k == g), INT,
             meaning=f"Tổng chi phí nhóm {g} ({VI[g]}) = cộng các dòng nhóm này ở bảng chi tiết", **BOX)
    s.v("E8", "小計", **BOX)
    s.fx("F8", "=SUM(F4:F7)", 1520000, INT, meaning="Tổng chi phí 4 nhóm", **BOX)
    s.v("E9", "予備費（総予算の5%）", **BOX)
    s.fx("F9", "=ROUND(F10*0.05,0)", 80000, INT, meaning="Dự phòng = 5% tổng ngân sách (tổng ngân sách lại có chứa dự phòng)", **BOX)
    s.v("E10", "総予算", **BOX)
    s.fx("F10", "=F8+F9", 1600000, INT, meaning="Tổng ngân sách = tổng chi phí + dự phòng", **BOX)
    s.table("T1", "A3:C11", 1, ["区分", "項目", "金額"], "予算明細", "JSON", 8)
    s.table("T2", "E3:F7", 1, ["区分", "金額"], "区分別集計", "JSON", 4)
    s.region("E8:F10", "totals", "JSON", "小計 / 予備費 / 総予算 ngay dưới T2")
    return b.close()


def s8(out):
    b = book(out, "S8_賃貸管理_オーナー報告_10月.xlsx", "賃貸管理 オーナー報告（10月）", "Báo cáo chủ nhà (quản lý cho thuê)", 3,
             "3 sheet nối nhau: 入金明細 (tiền thuê từng phòng) → 物件別集計 (cộng theo toà nhà bằng SUMIF, trừ phí quản lý 5% và sửa chữa) "
             "→ オーナー報告 (lấy 3 số tổng, ra số chuyển khoản).",
             ["chuỗi 3 sheet", "cộng theo điều kiện từ sheet khác", "trang báo cáo chép số tổng"],
             {"入金明細": "Tiền thuê nhận được", "物件別集計": "Tổng theo toà nhà", "オーナー報告": "Báo cáo chủ nhà"})
    rp = b.sheet("オーナー報告")
    sm = b.sheet("物件別集計")
    rc = b.sheet("入金明細")
    rc.widths({"A": 14, "B": 6, "C": 10, "D": 10, "E": 12})
    header(rc, "A1", ["物件", "部屋", "家賃", "共益費", "入金額"])
    rooms = [("さくら荘", "101", 62000, 3000), ("さくら荘", "102", 60000, 3000), ("さくら荘", "201", 64000, 3000), ("さくら荘", "202", 63000, 3000),
             ("けやきハイツ", "101", 78000, 5000), ("けやきハイツ", "102", 76000, 5000), ("けやきハイツ", "201", 80000, 5000), ("けやきハイツ", "202", 79000, 5000)]
    for i, (p, room, rent, fee) in enumerate(rooms):
        r = 2 + i
        rc.row(f"A{r}", [p, room, rent, fee], [None, None, INT, INT], **BOX)
        rc.fx(f"E{r}", f"=C{r}+D{r}", rent + fee, INT, meaning="Tiền nhận của phòng = tiền thuê + phí chung", **BOX)
    rc.v("A10", "合計", **BOX)
    rc.fx("E10", "=SUM(E2:E9)", sum(x + y for *_, x, y in rooms), INT, meaning="Tổng tiền nhận của tất cả các phòng", **BOX)
    rc.table("T1", "A1:E9", 1, ["物件", "部屋", "家賃", "共益費", "入金額"], "入金明細", "JSON", 8)
    rc.region("A10:E10", "totals", "JSON", "合計")
    sm.widths({"A": 14, "B": 12, "C": 12, "D": 10, "E": 12})
    header(sm, "A1", ["物件", "入金額", "管理手数料", "修繕費", "差引"])
    repair = {"さくら荘": 18000, "けやきハイツ": 25000}
    tot = {"in": 0, "fee": 0, "rep": 0, "net": 0}
    for i, p in enumerate(repair):
        r = 2 + i
        got = sum(x + y for q, _, x, y in rooms if q == p)
        fee = round(got * 0.05)
        sm.v(f"A{r}", p, **BOX)
        sm.fx(f"B{r}", f"=SUMIF(入金明細!$A$2:$A$9,A{r},入金明細!$E$2:$E$9)", got, INT, meaning=f"Tiền nhận của toà {p} = cộng các phòng của toà này ở sheet tiền thuê", **BOX)
        sm.fx(f"C{r}", f"=ROUND(B{r}*$B$6,0)", fee, INT, meaning="Phí quản lý = tiền nhận × 5%", **BOX)
        sm.v(f"D{r}", repair[p], INT, **BOX)
        sm.fx(f"E{r}", f"=B{r}-C{r}-D{r}", got - fee - repair[p], INT, meaning="Còn lại = tiền nhận − phí quản lý − sửa chữa", **BOX)
        for k, v in zip(tot, [got, fee, repair[p], got - fee - repair[p]]):
            tot[k] += v
    sm.v("A4", "合計", **BOX)
    for col, k in zip("BCDE", tot):
        sm.fx(f"{col}4", f"=SUM({col}2:{col}3)", tot[k], INT, meaning="Tổng của 2 toà", **BOX)
    sm.row("A6", ["管理手数料率", 0.05], [None, PCT], **BOX)
    sm.table("T1", "A1:E3", 1, ["物件", "入金額", "管理手数料", "修繕費", "差引"], "物件別集計", "JSON", 2)
    sm.region("A4:E4", "totals", "JSON", "合計")
    sm.region("A6:B6", "settings", "JSON", "tỉ lệ phí quản lý")
    rp.widths({"A": 16, "B": 14})
    rp.v("A1", "オーナー様 収支報告（10月）", **{"bold": True, "font_size": 14})
    for r, (lab, col, key) in enumerate([("入金額", "B", "in"), ("管理手数料", "C", "fee"), ("修繕費", "D", "rep")], start=3):
        rp.v(f"A{r}", lab, **BOX)
        rp.fx(f"B{r}", f"=物件別集計!{col}4", tot[key], INT, meaning=f"{VI[lab]} của 2 toà, chép từ dòng tổng của sheet tổng theo toà",
              rel={"kind": "reference_copy", "same_as": f"物件別集計!{col}4"}, **BOX)
    rp.v("A6", "お振込金額", **BOX)
    rp.fx("B6", "=B3-B4-B5", tot["net"], INT, meaning="Số tiền chuyển khoản cho chủ nhà = tiền nhận − phí quản lý − sửa chữa", **BOX)
    rp.region("A3:B6", "summary_box", "JSON", "3 số lấy từ 物件別集計 và số chuyển khoản")
    return b.close()


BUILDERS = [s1, s2, s3, s4_source, s4, s5, s6, s7, s8]


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else OUT
    out.mkdir(parents=True, exist_ok=True)
    for b in BUILDERS:  # the D4 recorder looks up observed tool notes by file prefix; none for this set
        d4.NOTES.setdefault(b.__name__.upper().replace("_SOURCE", "s"), [])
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
