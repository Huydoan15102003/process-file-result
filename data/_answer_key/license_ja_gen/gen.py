#!/usr/bin/env python3
"""Generate the blind test dataset 'license_ja' (fictional reseller and customers).

Writes six .xlsx files and three customer mails into data/raw/license_ja/.
Run with the project venv:  .venv/bin/python gen.py
"""
import datetime as dt
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill

OUT = "/home/valtec/Ai agent build/data/raw/license_ja"
AUTH = "南風ソフトウェア販売 営業企画"
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
BOLD = Font(bold=True)
HFILL = PatternFill("solid", fgColor="DDEBF7")
STRIKE = Font(strike=True, color="7F7F7F")
MONEY = "#,##0"
DATE = "yyyy-mm-dd"
D = dt.date


def cell(ws, r, c, v=None, font=None, fill=None, align=None, fmt=None):
    x = ws.cell(row=r, column=c, value=v)
    if font:
        x.font = font
    if fill:
        x.fill = fill
    if align:
        x.alignment = align
    if fmt:
        x.number_format = fmt
    elif isinstance(v, int) and not isinstance(v, bool):
        x.number_format = MONEY
    elif isinstance(v, dt.date):
        x.number_format = DATE
    return x


def head(ws, r1, c1, r2, c2, text):
    for rr in range(r1, r2 + 1):
        for cc in range(c1, c2 + 1):
            ws.cell(rr, cc).fill = HFILL
    x = cell(ws, r1, c1, text, font=BOLD, align=CENTER)
    if (r1, c1) != (r2, c2):
        ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
    return x


def title(ws, r, c_last, text, size=14):
    cell(ws, r, 1, text, font=Font(bold=True, size=size))
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=c_last)


def row(ws, r, c0, values):
    for i, v in enumerate(values):
        if v is not None:
            cell(ws, r, c0 + i, v)


def note(ws, r, c, text):
    cell(ws, r, c, text, font=Font(size=9, color="595959"))


def comment(ws, ref, text):
    ws[ref].comment = Comment(text, AUTH)


def widths(ws, d):
    for k, v in d.items():
        ws.column_dimensions[k].width = v


# ---------------------------------------------------------------- 01 current price list
def build_price_2026(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "価格表"
    title(ws, 1, 13, "価格表 2026年度版（NexaCAD 製品群）")
    cell(ws, 2, 1, "適用期間: 2026-04-01 〜 2026-12-31　（単価はすべて税抜・円）")
    ws.merge_cells("A2:M2")

    # left table: 2-row header, band columns grouped under one header
    head(ws, 4, 1, 5, 1, "製品コード")
    head(ws, 4, 2, 5, 2, "ライセンス区分")
    head(ws, 4, 3, 5, 3, "製品名")
    head(ws, 4, 4, 4, 6, "座席単価（合計席数で帯を判定）")
    head(ws, 5, 4, 5, 4, "1–4席")
    head(ws, 5, 5, 5, 5, "5–19席")
    head(ws, 5, 6, 5, 6, "20席以上")
    head(ws, 4, 7, 5, 7, "備考")
    head(ws, 4, 8, 5, 8, "変更前（旧定価）")

    row(ws, 6, 1, ["NCP-01", "買切", "NexaCAD Pro", 500000, 430000, 370000, "永続ライセンス"])
    cell(ws, 6, 8, 550000, font=STRIKE)
    comment(ws, "D6", "帯は今回購入席数に既存保有席数を加えた合計席数で判定する（販売条件 R02）。")
    row(ws, 7, 1, ["NCP-01", "年間", "NexaCAD Pro", 180000, 155000, 130000, "1席・1年（保守を含む）"])
    row(ws, 8, 1, ["NCP-01", "ネットワーク", "NexaCAD Pro", "座席単価×3.0", "座席単価×3.0", "座席単価×3.0", "フローティング版（1本）"])
    row(ws, 9, 1, ["NCP-02", "買切", "NexaCAD Standard", 300000, 260000, 230000, "永続ライセンス"])
    row(ws, 10, 1, ["NCP-02", "年間", "NexaCAD Standard", 110000, 95000, 85000, "1席・1年（保守を含む）"])

    cell(ws, 12, 1, "■ 販売終了品・参考", font=BOLD)
    row(ws, 13, 1, ["NCP-00", "買切", "NexaCAD Lite（販売終了）", 200000, 180000, 160000, "2025-03-31 販売終了"])
    row(ws, 14, 1, ["NCP-00", "年間", "NexaCAD Lite（販売終了）", 90000, 80000, 70000, "2025-03-31 販売終了"])
    ws.row_dimensions[13].hidden = True
    ws.row_dimensions[14].hidden = True

    note(ws, 16, 1, "※ 座席単価の帯は、今回購入席数＋既存保有席数（同一製品・同一区分）の合計で判定する。")
    note(ws, 17, 1, "※ ネットワーク版は、同じ帯の買切座席単価の3.0倍（1本あたり）。")
    note(ws, 18, 1, "※ 保守料・オプションは本表の対象外。右側の表および販売条件(05)を参照。")
    note(ws, 19, 1, "※ 価格は税抜。消費税は別途計算する。")

    # right table, side by side with the left one (column I is the gap)
    head(ws, 4, 10, 5, 10, "製品コード")
    head(ws, 4, 11, 5, 11, "区分")
    head(ws, 4, 12, 5, 12, "単価（税抜）")
    head(ws, 4, 13, 5, 13, "保守料（年・1席）")
    row(ws, 6, 10, ["OPT-RND", "買切（席単位）", 120000, "定価の20%"])
    row(ws, 7, 10, ["OPT-DWG", "買切（席単位）", "要見積", "要見積"])
    row(ws, 8, 10, ["NCP-01", "保守", "買切定価×20%", "最低80,000円/席"])
    row(ws, 9, 10, ["NCP-02", "保守", "買切定価×20%", "最低80,000円/席"])
    note(ws, 11, 10, "※ オプションは購入席数分の数量で計上する（席単位）。")
    note(ws, 12, 10, "※ 保守料の計算方法は販売条件 R04 による。")
    widths(ws, {"A": 12, "B": 14, "C": 22, "D": 14, "E": 14, "F": 14, "G": 24, "H": 16,
                "I": 3, "J": 12, "K": 16, "L": 16, "M": 18})

    # hidden sheet with internal cost data (must never reach a quote)
    ws2 = wb.create_sheet("社内_原価率")
    ws2.sheet_state = "hidden"
    title(ws2, 1, 5, "社内用 仕入原価率（社外秘・見積書に記載不可）")
    head(ws2, 3, 1, 3, 1, "製品コード")
    head(ws2, 3, 2, 3, 2, "区分")
    head(ws2, 3, 3, 3, 3, "仕入原価率")
    head(ws2, 3, 4, 3, 4, "想定粗利率")
    head(ws2, 3, 5, 3, 5, "備考")
    costs = [("NCP-01", "買切", 0.58, 0.42, "代理店仕入"),
             ("NCP-01", "年間", 0.60, 0.40, ""),
             ("NCP-02", "買切", 0.61, 0.39, ""),
             ("OPT-RND", "買切（席単位）", 0.50, 0.50, "")]
    for i, (a, b, c, d_, e) in enumerate(costs):
        r = 4 + i
        row(ws2, r, 1, [a, b, c, d_, e])
        ws2.cell(r, 3).number_format = "0%"
        ws2.cell(r, 4).number_format = "0%"
    widths(ws2, {"A": 14, "B": 16, "C": 14, "D": 14, "E": 18})
    wb.save(path)


# ---------------------------------------------------------------- 02 superseded price list
def build_price_2024(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "価格表2024"
    title(ws, 1, 7, "価格表 2024年度版（終了）")
    cell(ws, 2, 1, "適用期間: 2024-04-01 〜 2026-03-31")
    ws.merge_cells("A2:G2")
    heads = ["製品コード", "区分", "製品名", "1–4席", "5–19席", "20席以上", "保守料率"]
    for i, h in enumerate(heads):
        head(ws, 4, 1 + i, 4, 1 + i, h)
    row(ws, 5, 1, ["NCP-01", "買切", "NexaCAD Pro", 550000, 470000, 400000, "25%（最低60,000円）"])
    row(ws, 6, 1, ["NCP-01", "年間", "NexaCAD Pro", 190000, 165000, 140000, "—"])
    row(ws, 7, 1, ["NCP-02", "買切", "NexaCAD Standard", 320000, 280000, 250000, "25%（最低60,000円）"])
    row(ws, 8, 1, ["NCP-02", "年間", "NexaCAD Standard", 120000, 100000, 90000, "—"])
    note(ws, 10, 1, "※ 保守料率は買切定価に対する割合。")
    widths(ws, {"A": 14, "B": 10, "C": 22, "D": 14, "E": 14, "F": 14, "G": 22})
    wb.save(path)


# ---------------------------------------------------------------- 03 campaigns and discounts
def build_campaign(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "キャンペーン"
    title(ws, 1, 12, "キャンペーン・割引一覧（2026年度）")
    cell(ws, 2, 1, "※ 申込期間は見積発行日で判定する。期間外は適用不可。")
    ws.merge_cells("A2:L2")
    for i, h in enumerate(["名称", "コード", "対象", "割引内容", "申込開始", "申込終了", "備考"]):
        head(ws, 4, 1 + i, 4, 1 + i, h)
    row(ws, 5, 1, ["秋の新規導入キャンペーン", "CMP-A26", "NCP-01 買切", "買切定価 10%OFF",
                   D(2026, 7, 1), D(2026, 9, 30), "学術・NPO割引と併用不可"])
    comment(ws, "F5", "申込は2026-09-30で締切。")
    row(ws, 6, 1, ["年度末 乗り換え応援キャンペーン", "CMP-B26", "NCP-01 買切", "買切定価 15%OFF",
                   D(2026, 11, 1), D(2026, 12, 31), "証明書類の提出が必要"])
    cell(ws, 8, 1, "■ 割引（キャンペーンとは別枠）", font=BOLD)
    row(ws, 9, 1, ["学術・NPO割引", "DISC-AC", "大学・研究機関・NPO", "本体価格（買切・年間）30%OFF",
                   "常時", "常時", "キャンペーン・乗り換えと併用不可"])
    comment(ws, "G9", "併用不可。所属証明（学校・研究室・NPO登記）が必要。保守・オプションは対象外。")
    note(ws, 11, 1, "※ 割引率は本体価格（買切・年間の単価）に対する割合。")

    for i, h in enumerate(["項目", "条件", "単価", "必要書類"]):
        head(ws, 4, 9 + i, 4, 9 + i, h)
    row(ws, 5, 9, ["乗り換え（競合製品から）", "競合製品の保有証明がある場合のみ",
                   "買切定価の70%", "競合製品のライセンス証明書"])
    comment(ws, "K5", "証明書がなければ適用不可。学術・NPO割引と併用不可（販売条件 R08）。")
    note(ws, 7, 9, "※ 乗り換えは買切のみ。")
    widths(ws, {"A": 26, "B": 12, "C": 20, "D": 28, "E": 13, "F": 13, "G": 28,
                "H": 3, "I": 22, "J": 26, "K": 16, "L": 24})
    wb.save(path)


# ---------------------------------------------------------------- 04 customer contracts
def build_contracts(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "保有契約一覧"
    title(ws, 1, 8, "顧客別 保有ライセンス一覧（2026-10-01 時点）")
    cell(ws, 2, 1, "※ 保守終了日が見積日より前のものは失効扱い。年間ライセンスは保守を含む。")
    ws.merge_cells("A2:H2")
    head(ws, 4, 1, 4, 2, "顧客")
    head(ws, 4, 3, 4, 5, "ライセンス")
    head(ws, 4, 6, 4, 7, "保守")
    head(ws, 4, 8, 5, 8, "担当")
    for i, h in enumerate(["顧客ID", "会社名", "製品コード", "区分", "保有席数", "保守開始", "保守終了"]):
        head(ws, 5, 1 + i, 5, 1 + i, h)
    row(ws, 6, 1, ["C-10023", "東和メカニクス株式会社", "NCP-01", "買切", 4, D(2025, 7, 1), D(2026, 6, 30), "営業A"])
    row(ws, 7, 1, ["C-10023", "東和メカニクス株式会社", "NCP-02", "買切", 2, D(2025, 7, 1), "2026/09/30", "営業A"])
    row(ws, 8, 1, ["C-10040", "小森建築設計", "NCP-02", "年間", 6, "—", "—", "営業A"])
    cell(ws, 10, 1, "■ 2025年度 解約・停止（参考）", font=BOLD)
    row(ws, 11, 1, ["C-10031", "南部精機株式会社", "NCP-01", "買切", 3, D(2024, 4, 1), D(2025, 3, 31), "営業B"])
    ws.row_dimensions[11].hidden = True
    note(ws, 13, 1, "※ 保有席数は台帳上の数量。")
    widths(ws, {"A": 10, "B": 24, "C": 12, "D": 8, "E": 10, "F": 13, "G": 13, "H": 10})
    wb.save(path)


# ---------------------------------------------------------------- 05 sales rules
def build_rules(path):
    wb = Workbook()
    ws = wb.active
    ws.title = "販売条件"
    title(ws, 1, 5, "販売条件（社内共通・2026年度）")
    cell(ws, 2, 1, "適用期間: 2026-04-01 〜　最新版")
    ws.merge_cells("A2:E2")
    for i, h in enumerate(["番号", "項目", "内容", "例外・併用", "備考"]):
        head(ws, 4, 1 + i, 4, 1 + i, h)
    rules = [
        ("R01", "ライセンス区分", "買切（永続）と年間（サブスクリプション）は別の価格。製品コードと区分の組み合わせで単価を照合する。", "—", ""),
        ("R02", "座席単価の帯", "合計席数 = 今回の購入席数 ＋ 既存保有席数（同一製品・同一区分）。1–4席／5–19席／20席以上の帯の単価を、全購入席に適用する。", "保有席の保守更新・再加入料も、合計席数の帯の保守単価で算出する。", "保有席数は 04_customer_contracts で確認する。"),
        ("R03", "ネットワーク（フローティング）版", "1本の単価 = 同じ帯の買切座席単価 × 3.0。", "年間版にはなし。", ""),
        ("R04", "保守料", "保守単価（1席・1年）= 買切定価単価 × 20%。ただし最低80,000円（1ライセンスあたり）。保守は購入初年度から1年単位。", "年間ライセンスは保守を含むため保守料なし。オプションの保守は最低額を適用しない（定価の20%）。学術・NPO割引は保守料に掛けない。", "ネットワーク版の保守は、ネットワーク版の単価（座席単価×3.0）に20%を掛けて算出する。"),
        ("R05", "保守失効時の再加入", "保守終了日が見積日より前の場合、(a) 失効中の保有席数分の保守更新料（1年分）と、(b) 再加入料 = 保有席数 × 保守単価 × 30% を加算する。", "保守更新料・再加入料の単価は R02 の合計席数の帯で算出する。", "再加入料は、失効中の保有席数全てが対象（追加席だけではない）。"),
        ("R06", "学術・NPO割引", "本体価格（買切・年間の単価）の30%OFF。", "キャンペーン・乗り換えと併用不可。所属証明が必要。保守・オプションは対象外。", ""),
        ("R07", "キャンペーン", "見積発行日が申込期間内のものだけ適用する。期間外は適用しない。", "学術・NPO割引と併用不可。", ""),
        ("R08", "乗り換え", "競合製品の保有証明書（ライセンス証明）がある場合のみ、買切定価の70%。", "証明書がない場合は不可。学術・NPO割引と併用不可（どちらか一方）。", ""),
        ("R09", "オプション", "席単位。購入席数分の数量で計上する。単価は価格表の単価。", "保守の最低額は適用しない。", ""),
        ("R10", "消費税", "10%。税額 = 税抜小計 × 10%、円未満切捨て。", "—", ""),
        ("R11", "金額の端数", "明細金額・割引後単価は円未満切捨て。", "—", ""),
        ("R12", "社内情報", "仕入原価・粗利率などの社内原価情報は、見積書を含む顧客向け資料に一切記載しない。", "—", ""),
        ("R13", "価格表の版", "見積日に適用期間内の最新版を使う。", "—", ""),
        ("R14", "見積有効期限", "発行日から30日。", "—", ""),
    ]
    for i, rr in enumerate(rules):
        row(ws, 5 + i, 1, list(rr))
        for c in range(1, 6):
            ws.cell(5 + i, c).alignment = Alignment(wrap_text=True, vertical="top")
    # rule rows: R01=5, R02=6, R03=7, R04=8, R05=9 ...
    comment(ws, "C6", "帯は『今回の購入席数』だけでなく『既存保有席数を含む合計』で判定する。")
    comment(ws, "C8", "保守料は本体（買切）の定価単価の20%。年間ライセンスは保守を含む。")
    comment(ws, "C9", "再加入料は失効中の保有席数全てに掛ける。")
    note(ws, 20, 1, "※ 本表に無い例外は営業企画に確認する。")
    widths(ws, {"A": 8, "B": 26, "C": 62, "D": 46, "E": 40})
    wb.save(path)


# ---------------------------------------------------------------- 06 past quotes
def quote_sheet(ws, qno, qdate, valid, cust, cust_id, owner, lines, typed_sub=None):
    title(ws, 1, 6, "御 見 積 書", size=16)
    ws["A1"].alignment = CENTER
    cell(ws, 2, 1, "株式会社 南風ソフトウェア販売", font=BOLD)
    cell(ws, 3, 1, "〒100-0001 東京都千代田区（サンプル）　TEL 03-0000-0000")
    cell(ws, 5, 1, "見積番号"); cell(ws, 5, 2, qno)
    cell(ws, 6, 1, "見積日"); cell(ws, 6, 2, qdate)
    cell(ws, 7, 1, "有効期限"); cell(ws, 7, 2, valid)
    cell(ws, 9, 1, "宛先"); cell(ws, 9, 2, cust + " 御中")
    cell(ws, 10, 1, "顧客ID"); cell(ws, 10, 2, cust_id)
    cell(ws, 11, 1, "担当"); cell(ws, 11, 2, owner)
    for i, h in enumerate(["No.", "製品コード", "ライセンス区分", "数量", "単価", "金額"]):
        head(ws, 13, 1 + i, 13, 1 + i, h)
    for i, (code, typ, qty, unit) in enumerate(lines):
        r = 14 + i
        row(ws, r, 1, [i + 1, code, typ, qty, unit, qty * unit])
    last = 14 + len(lines) - 1
    sub_r, tax_r, tot_r = last + 1, last + 2, last + 3
    cell(ws, sub_r, 5, "小計", font=BOLD)
    if typed_sub is None:
        cell(ws, sub_r, 6, f"=SUM(F14:F{last})")
    else:
        cell(ws, sub_r, 6, typed_sub)
    cell(ws, tax_r, 5, "消費税（10%）")
    cell(ws, tax_r, 6, f"=ROUNDDOWN(F{sub_r}*0.1,0)")
    cell(ws, tot_r, 5, "合計（税込）", font=BOLD)
    cell(ws, tot_r, 6, f"=F{sub_r}+F{tax_r}")
    widths(ws, {"A": 12, "B": 14, "C": 16, "D": 8, "E": 14, "F": 16})


def build_quotes(path):
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "見積 Q-2025-0412"
    quote_sheet(ws1, "Q-2025-0412", D(2025, 6, 10), D(2025, 7, 10),
                "東和メカニクス株式会社", "C-10023", "営業A",
                [("NCP-01", "買切", 4, 550000), ("NCP-01", "保守", 4, 137500)],
                typed_sub=2700000)
    ws2 = wb.create_sheet("見積 Q-2026-0188")
    quote_sheet(ws2, "Q-2026-0188", D(2026, 5, 20), D(2026, 6, 20),
                "小森建築設計", "C-10040", "営業A",
                [("NCP-02", "年間", 6, 95000)])
    wb.save(path)


# ---------------------------------------------------------------- mails
MAIL1 = """From: 山田 健一 <k.yamada@aoba-eng.example.jp>
To: 南風ソフトウェア販売 営業企画 <sales@minakaze.example.jp>
Date: 2026-10-05 09:12
Subject: NexaCAD Pro 導入のお見積りについて（6席・オプション）

南風ソフトウェア販売 御中

株式会社青葉エンジニアリングの山田と申します。
弊社で NexaCAD Pro の導入を検討しております。

設計担当は6名です。買い切りの座席ライセンスを6席お願いできますか。
オプションのレンダリング拡張（OPT-RND）も6席分付けたいと考えています。
保守も初年度から付けたいです。

同時に使うのは多くても4名程度です。ネットワーク版（フローティング）の場合の価格も比較したいので、併せてご提示をお願いします。

先日案内を受けた「秋の新規導入キャンペーン」が使えるなら、適用してほしいです。

社内稟議に使いますので、税抜・税込の金額と見積の有効期限を明記した見積書をお願いします。

よろしくお願いいたします。

青葉エンジニアリング株式会社
山田 健一
"""

MAIL2 = """From: 佐藤 美咲 <m.sato@towa-mech.example.jp>
To: 南風ソフトウェア販売 営業企画 <sales@minakaze.example.jp>
Date: 2026-10-19 14:03
Subject: NexaCAD Pro 追加3席のご依頼と保守の件

南風ソフトウェア販売 御中

東和メカニクスの佐藤です。いつもお世話になっております。

NexaCAD Pro を現在4席保有しておりますが、新たに3席追加したいと考えております。
追加の見積をお願いします。

それから、保守の契約期間が6月末で終わっていることに先日気づきました。
保守を再開する場合、いくらかかるのか、内訳もあわせて教えてください。
今回追加する3席と合わせて、更新の手続きができれば助かります。

NexaCAD Standard も2席保有しております。こちらも保守の期限が過ぎていないか確認してください。

以前いただいた4席の見積（2025年6月）と比べて、単価がどう変わるのかも知りたいです。

よろしくお願いします。

東和メカニクス株式会社
佐藤 美咲
"""

MAIL3 = """From: 高橋 誠 <t.takahashi@hokuyo-tech.example.ac.jp>
To: 南風ソフトウェア販売 営業企画 <sales@minakaze.example.jp>
Date: 2026-10-28 10:40
Subject: NexaCAD Pro の3年間の費用比較（サブスクリプション／買い切り）

南風ソフトウェア販売 御中

北陽工科大学 機械工学研究室の高橋です。

研究室で NexaCAD Pro を3名が使う予定です。
3年間の総額で、年間サブスクリプションと買い切り＋保守のどちらが有利か比較したいので、それぞれの見積をお願いします。
研究室は学術利用になりますので、学術向けの割引が使えるかも確認させてください。

現在は競合の AlphaDraft を使っています。乗り換えの価格があれば知りたいです。
ライセンスの証明が必要であれば、必要な書類を教えてください。

よろしくお願いいたします。

北陽工科大学 機械工学研究室
高橋 誠
"""


# ---------------------------------------------------------------- verification of the totals
def verify():
    def band(n):
        return 0 if n <= 4 else (1 if n <= 19 else 2)

    P = {"NCP-01|買切": [500000, 430000, 370000],
         "NCP-01|年間": [180000, 155000, 130000]}
    OPT = 120000

    def maint(lp):
        return max(lp * 20 // 100, 80000)

    def tax(s):
        return s * 10 // 100

    out = {}
    # mail 1: 6 seats perpetual + OPT-RND x6 + maintenance x6
    b = P["NCP-01|買切"][band(6)]
    s1 = 6 * b + 6 * OPT + 6 * maint(b)
    assert (b, s1, tax(s1), s1 + tax(s1)) == (430000, 3816000, 381600, 4197600)
    out["m1"] = (s1, tax(s1), s1 + tax(s1))
    net = 3 * b
    s1n = net + maint(net)
    assert (net, s1n, tax(s1n), s1n + tax(s1n)) == (1290000, 1548000, 154800, 1702800)
    out["m1_network"] = (s1n, tax(s1n), s1n + tax(s1n))

    # mail 2: owned 4 + added 3 = 7 -> band 5-19
    b = P["NCP-01|買切"][band(7)]
    m = maint(b)
    re_fee = 4 * m * 30 // 100
    s2 = 3 * b + 4 * m + re_fee + 3 * m
    assert (b, m, re_fee, s2, tax(s2), s2 + tax(s2)) == (430000, 86000, 103200, 1995200, 199520, 2194720)
    out["m2"] = (s2, tax(s2), s2 + tax(s2))

    # mail 3: 3 seats, academic 30% on license price only
    sub_y = P["NCP-01|年間"][0] * 70 // 100
    sA = 9 * sub_y
    assert (sub_y, sA, tax(sA), sA + tax(sA)) == (126000, 1134000, 113400, 1247400)
    pl = P["NCP-01|買切"][0] * 70 // 100
    sB = 3 * pl + 9 * maint(P["NCP-01|買切"][0])
    assert (pl, sB, tax(sB), sB + tax(sB)) == (350000, 1950000, 195000, 2145000)
    out["m3A"] = (sA, tax(sA), sA + tax(sA))
    out["m3B"] = (sB, tax(sB), sB + tax(sB))

    # past quotes
    q1 = 4 * 550000 + 4 * 137500
    assert (q1, tax(q1), q1 + tax(q1)) == (2750000, 275000, 3025000)
    q2 = 6 * 95000
    assert (q2, tax(q2), q2 + tax(q2)) == (570000, 57000, 627000)
    out["past1_true_sub"] = q1
    out["past1_typed_sub"] = 2700000
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    build_price_2026(os.path.join(OUT, "01_price_list_2026.xlsx"))
    build_price_2024(os.path.join(OUT, "02_price_list_2024.xlsx"))
    build_campaign(os.path.join(OUT, "03_campaign_discount.xlsx"))
    build_contracts(os.path.join(OUT, "04_customer_contracts.xlsx"))
    build_rules(os.path.join(OUT, "05_sales_rules.xlsx"))
    build_quotes(os.path.join(OUT, "06_past_quotes.xlsx"))
    for name, text in [("mail_01_aoba_new_company.txt", MAIL1),
                       ("mail_02_towa_add_seats.txt", MAIL2),
                       ("mail_03_hokuyo_university_lab.txt", MAIL3)]:
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(text)
    print(verify())
    print("written to", OUT)


if __name__ == "__main__":
    main()
