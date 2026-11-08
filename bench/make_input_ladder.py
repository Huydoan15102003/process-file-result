"""Build the input test set (docs/tieu_chuan_input.md): one or more files per reading level
R1–R7, each with the expected content, so any pipeline (ours or LocalAI) can be scored.

Only dev data is used (data/_usage.md). Rendered files (PDF, scans, photos) come from Excel
sheets whose cached values are known, so the expected cells are exact. Copied originals get
a reference text from their own text layer (pdftotext, docx XML, decoded mail body).

Usage: .venv/bin/python -m bench.make_input_ladder data/input_ladder
Needs: google-chrome (HTML → PDF / screenshot), pdftoppm, pdftotext.
"""

from __future__ import annotations

import csv
import datetime as dt
import email
import email.policy
import html
import io
import json
import random
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import openpyxl
from docx import Document
from openpyxl.utils import get_column_letter
from PIL import Image, ImageDraw, ImageFilter, ImageFont, JpegImagePlugin  # noqa: F401  (PDF writer needs JPEG loaded)

RAW = Path("data/raw")
QUOTE = RAW / "sales/02_見積書/見積書_MS-2026-0915-01_大和精工様_顔認証.xlsx"
PRICE = RAW / "sales/01_価格表/2026年度_価格表_v3.2_最新.xlsx"
PRICE_OLD = RAW / "sales/01_価格表/2026年度_価格表_v3.1.xlsx"
QUOTE_EN = RAW / "usedpc_en/QT-26-0174 Hartwell Logistics.xlsx"
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
CSS_FONT = "'Noto Sans CJK JP', 'Noto Sans', sans-serif"
rng = random.Random(20261104)


# ---------- Excel sheet → HTML (and the cells a reader must find) ----------

def _text(c) -> str:
    v, f = c.value, c.number_format or ""
    if v is None:
        return ""
    if isinstance(v, dt.datetime):
        return f"{v.year}/{v.month}/{v.day}"
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return str(v)
    if "%" in f or (isinstance(v, float) and 0 < abs(v) < 1 and f == "General"):
        return f"{v * 100:g}%"
    s = f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"
    if "¥" in f:
        s = "¥" + s + ("-" if '"-"' in f else "")
    return s


def sheet_html(ws, borders: bool, extra_css: str = "", after: str = "", seal: bool = True, landscape: bool = False) -> tuple[str, list[dict]]:
    """A sheet as an HTML table: merged cells span, column widths kept, numbers right-aligned."""
    top, covered = {}, set()
    for m in ws.merged_cells.ranges:
        top[(m.min_row, m.min_col)] = (m.max_row - m.min_row + 1, m.max_col - m.min_col + 1)
        for r in range(m.min_row, m.max_row + 1):
            for c in range(m.min_col, m.max_col + 1):
                if (r, c) != (m.min_row, m.min_col):
                    covered.add((r, c))
    used = [(c.row, c.column) for row in ws.iter_rows() for c in row if c.value is not None]
    r0, r1 = min(r for r, _ in used), max(r for r, _ in used)
    c0, c1 = min(c for _, c in used), max(c for _, c in used)
    for (r, c), (rs, cs) in top.items():
        if r0 <= r <= r1:
            c1 = max(c1, c + cs - 1)
    widths = []
    for c in range(c0, c1 + 1):
        d = ws.column_dimensions.get(get_column_letter(c))
        widths.append(round(((d.width if d is not None and d.width else 8.43)) * 7.5))
    cells, out = [], []
    out.append("<table><colgroup>" + "".join(f'<col style="width:{w}px">' for w in widths) + "</colgroup>")
    for r in range(r0, r1 + 1):
        out.append("<tr>")
        for c in range(c0, c1 + 1):
            if (r, c) in covered:
                continue
            cell = ws.cell(r, c)
            t = _text(cell)
            rs, cs = top.get((r, c), (1, 1))
            span = (f' rowspan="{rs}"' if rs > 1 else "") + (f' colspan="{cs}"' if cs > 1 else "")
            cls = []
            if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
                cls.append("n")
            if cell.font is not None and cell.font.b:
                cls.append("b")
            if seal and t == "印":
                cls.append("seal")
            if borders and t:
                cls.append("bd")
            if t:
                cells.append({"sheet": ws.title, "cell": cell.coordinate, "text": t})
            body = html.escape(t).replace("\n", "<br>")
            out.append(f'<td{span} class="{" ".join(cls)}">{body}</td>')
        out.append("</tr>")
    out.append("</table>")
    total = sum(widths)
    css = f"""
@page {{ size: A4 {"landscape" if landscape else "portrait"}; margin: 10mm; }}
body {{ font-family: {CSS_FONT}; margin: 0; background: #fff; color: #111; }}
.page {{ zoom: {min(1.0, (1060 if landscape else 720) / total):.3f}; }}
table {{ border-collapse: collapse; table-layout: fixed; font-size: 12px; }}
td {{ padding: 2px 3px; vertical-align: top; white-space: pre-wrap; overflow: hidden; position: relative; }}
td.n {{ text-align: right; }}
td.b {{ font-weight: bold; }}
td.bd {{ border: 1px solid #333; }}
td.seal {{ color: #d01818; border: 2px solid #d01818; border-radius: 50%; text-align: center; font-weight: bold; }}
{extra_css}
"""
    doc = f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>{css}</style></head><body><div class="page">{"".join(out)}</div>{after}</body></html>'
    return doc, cells


# ---------- rendering with Chrome / poppler ----------

def chrome(html_path: Path, pdf: Path | None = None, png: Path | None = None, size=(1000, 1400)) -> None:
    args = ["google-chrome", "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
            "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw", "--virtual-time-budget=3000"]
    if pdf:
        args.append(f"--print-to-pdf={pdf.resolve()}")
    if png:
        args += [f"--screenshot={png.resolve()}", f"--window-size={size[0]},{size[1]}"]
    subprocess.run(args + [html_path.resolve().as_uri()], check=True, capture_output=True, timeout=120)


def pdf_pages(pdf: Path, dpi: int, work: Path) -> list[Image.Image]:
    stem = work / f"{pdf.stem}_{dpi}"
    subprocess.run(["pdftoppm", "-r", str(dpi), "-png", str(pdf), str(stem)], check=True)
    return [Image.open(p).convert("RGB") for p in sorted(work.glob(f"{stem.name}-*.png"))]


# ---------- degradations ----------

def scan(im: Image.Image, angle: float, noise: float) -> Image.Image:
    g = im.convert("L").rotate(angle, resample=Image.BICUBIC, expand=False, fillcolor=255)
    g = g.filter(ImageFilter.GaussianBlur(0.6))
    a = np.asarray(g, dtype=np.float32)
    a += np.random.default_rng(1).normal(0, noise, a.shape)
    a = a * 0.93 + 10  # grey paper, not pure white
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def fax(im: Image.Image) -> Image.Image:
    """Standard-resolution fax: 200×100 dpi, black and white, a little skew and speckle."""
    g = im.convert("L").rotate(-0.5, resample=Image.BICUBIC, fillcolor=255)
    w, h = g.size
    g = g.resize((w, h // 2), Image.BILINEAR).resize((w, h), Image.NEAREST)
    a = np.asarray(g, dtype=np.float32) + np.random.default_rng(2).normal(0, 18, (h, w))
    bw = (a > 150).astype(np.uint8) * 255
    speck = np.random.default_rng(3).random((h, w)) < 0.0008
    bw[speck] = 0
    return Image.fromarray(bw).convert("1")


def _coeffs(src, dst):
    m = []
    for (x, y), (u, v) in zip(dst, src):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    return np.linalg.solve(np.array(m, float), np.array(src, float).reshape(8)).tolist()


def photo(im: Image.Image) -> Image.Image:
    """A phone photo of the page on a desk: perspective, uneven light, blur, JPEG."""
    w, h = im.size
    W, H = int(w * 1.25), int(h * 1.18)
    desk = Image.new("RGB", (W, H), (96, 78, 60))
    dst = [(W * 0.10, H * 0.06), (W * 0.93, H * 0.09), (W * 0.97, H * 0.95), (W * 0.05, H * 0.92)]
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    page = im.transform((W, H), Image.PERSPECTIVE, _coeffs(src, dst), Image.BICUBIC, fillcolor=None)
    mask = Image.new("L", (w, h), 255).transform((W, H), Image.PERSPECTIVE, _coeffs(src, dst), Image.BICUBIC)
    desk.paste(page, (0, 0), mask)
    a = np.asarray(desk, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    light = 0.70 + 0.35 * (1 - np.hypot(xx / W - 0.35, yy / H - 0.3))
    a *= np.clip(light, 0.55, 1.05)[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1))
    return out.resize((W * 2 // 3, H * 2 // 3), Image.LANCZOS)


# ---------- the set ----------

def price_rows(path: Path) -> list[dict]:
    """Product rows of the v3.x price list (code in column B, price in column E), for R1 files."""
    wb = openpyxl.load_workbook(path, data_only=True)
    rows = []
    for sheet in ("顔認証", "IP-PBX", "防犯カメラ"):
        ws = wb[sheet]
        for r in range(6, ws.max_row + 1):
            code, name, spec, price = (ws.cell(r, c).value for c in (2, 3, 4, 5))
            if code and name and price is not None and isinstance(code, str) and "-" in code:
                unit = ws.cell(r, 7 if sheet == "顔認証" else 6).value
                note = ws.cell(r, 8 if sheet != "IP-PBX" else 7).value
                rows.append({"category": sheet, "code": code, "name": name, "spec": spec or "",
                             "list_price": price, "unit": unit or "", "note": note or ""})
    return rows


def main(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    exp = out / "expected"
    work = out / "_work"
    for d in (out, exp, work):
        d.mkdir(parents=True, exist_ok=True)
    manifest = []

    def add(name, level, purpose, made, check, expected=None):
        manifest.append({"file": name, "level": level, "purpose": purpose, "made": made,
                         "check": check, "expected": expected})

    def put(name, data):
        (exp / name).write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        return f"expected/{name}"

    # R1 structured -------------------------------------------------------
    rows = price_rows(PRICE)
    cols = ["category", "code", "name", "spec", "list_price", "unit", "note"]
    with open(out / "r1_01_products_utf8bom.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    e_rows = put("r1_products.json", rows)
    add("r1_01_products_utf8bom.csv", "R1", "Business Data", "price list v3.2 product rows, UTF-8 with BOM (Excel 'CSV UTF-8')",
        "All rows and columns, BOM not inside the first header, numbers as numbers", e_rows)

    # ¥ (U+00A5) has no cp932 code; Japanese Excel files hold the full-width ￥ instead.
    sj = [{k: v.replace("¥", "￥") if isinstance(v, str) else v for k, v in r.items()} for r in rows]
    sj[0]["note"] = "①屋内専用 ㈱髙橋電機OEM ｶﾞｲﾄﾞ参照"
    sj[1]["note"] = (sj[1]["note"] + " ②").strip()
    with open(out / "r1_02_products_cp932.csv", "w", encoding="cp932", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(sj)
    add("r1_02_products_cp932.csv", "R1", "Business Data", "same rows saved as Shift-JIS (cp932) with ① ㈱ 髙 and half-width kana",
        "Encoding found as cp932, ①㈱髙ｶﾞ read exactly (shift_jis fails on them)", put("r1_02_products_cp932.json", sj))

    tricky = [
        ["品番", "品名", "標準価格", "備考"],
        ["FG-700", "顔認証端末, マスク対応", "¥268,000", "キャンペーン価格 ¥228,000\n(12/26受注分まで)"],
        ["00123", "保守部品（先頭ゼロ）", "1200", "  前後に空白  "],
        ["PBX-L", "主装置L", "1,200,000～", "要相談"],
        [],
        ["FG-700", "顔認証端末（重複行）", "268000", "同じ品番がもう一度"],
        ["CM-D130", "ドーム型カメラ", "", "販売終了・価格なし"],
    ]
    with open(out / "r1_03_tricky.csv", "w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(tricky)
    add("r1_03_tricky.csv", "R1", "Business Data", "hand-made: comma and newline inside quotes, leading zero, ¥ and 〜 in price, blank line, duplicate code, empty price",
        "6 data rows (blank line skipped and reported), '00123' kept as text, duplicate FG-700 and empty price flagged, '1,200,000～' not turned into a number silently",
        put("r1_03_tricky.json", tricky))

    cats = {}
    for r in rows:
        cats.setdefault(r["category"], []).append({k: r[k] for k in cols if k != "category"})
    doc = {"master": "products", "version": "v3.2", "valid_from": "2026-10-01", "currency": "JPY", "tax_included": False,
           "categories": [{"name": k, "products": v} for k, v in cats.items()]}
    (out / "r1_04_products.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    add("r1_04_products.json", "R1", "Business Data", "nested JSON of the same products (category → products) with version and valid_from",
        "Nested lists flattened to rows, version/valid_from kept as attributes of every row", e_rows)
    (out / "r1_05_broken.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2)[:900], encoding="utf-8")
    add("r1_05_broken.json", "R1", "Business Data", "the JSON above cut after 900 characters",
        "Rejected with a reason and a position, nothing half-loaded", None)

    db = sqlite3.connect(out / "r1_06_master.sqlite")
    db.execute("create table product (code text primary key, name text, category text, unit text)")
    db.execute("create table price (code text, list_price integer, valid_from text, valid_to text, source text)")
    for r in rows:
        db.execute("insert or ignore into product values (?,?,?,?)", (r["code"], r["name"], r["category"], r["unit"]))
        if isinstance(r["list_price"], (int, float)):
            db.execute("insert into price values (?,?,?,?,?)", (r["code"], r["list_price"], "2026-10-01", None, "v3.2"))
    for r in price_rows(PRICE_OLD):
        if isinstance(r["list_price"], (int, float)):
            db.execute("insert into price values (?,?,?,?,?)", (r["code"], r["list_price"], "2026-07-01", "2026-09-30", "v3.1"))
    db.commit()
    db.close()
    add("r1_06_master.sqlite", "R1", "Business Data", "SQLite: product + price with valid_from/valid_to (v3.1 and v3.2)",
        "Join product↔price, price on 2026-09-15 comes from v3.1 and on 2026-10-20 from v3.2", None)

    # R2 files with text --------------------------------------------------
    def copy(src: Path, name: str):
        shutil.copy2(src, out / name)

    copy(RAW / "kintai_ja/request_01_minato_foods.txt", "r2_01_request_utf8.txt")
    t = (RAW / "kintai_ja/request_01_minato_foods.txt").read_text(encoding="utf-8")
    (exp / "r2_01_request_utf8.ref.txt").write_text(t, encoding="utf-8")
    add("r2_01_request_utf8.txt", "R2", "User Input", "copy of kintai_ja request_01 (mail pasted as text)",
        "0 characters lost; From/To/Date/Subject found", "expected/r2_01_request_utf8.ref.txt")
    (out / "r2_02_request_cp932.txt").write_bytes(t.replace("\n", "\r\n").encode("cp932"))
    add("r2_02_request_cp932.txt", "R2", "User Input", "the same mail saved as Shift-JIS with CRLF",
        "Read as cp932 (LocalAI's strict UTF-8 page check is expected to reject it)", "expected/r2_01_request_utf8.ref.txt")

    for src, name in ((RAW / "sales/04_問合せメール/20261020_Re_顔認証見積の件_変更依頼_大和精工.eml", "r2_03_reply_thread.eml"),
                      (RAW / "sales/04_問合せメール/20261019_【問合せ】防犯カメラの件_カワセ商店.eml", "r2_04_inquiry_iso2022jp.eml")):
        copy(src, name)
        msg = email.message_from_bytes(src.read_bytes(), policy=email.policy.default)
        body = msg.get_body(preferencelist=("plain",)).get_content()
        head = "\n".join(f"{k}: {msg[k]}" for k in ("From", "To", "Cc", "Date", "Subject", "Message-ID", "In-Reply-To") if msg[k])
        (exp / f"{Path(name).stem}.ref.txt").write_text(head + "\n\n" + body, encoding="utf-8")
    add("r2_03_reply_thread.eml", "R2", "User Input", "copy of sales mail: reply with the quoted earlier mail (MS-2026-0915-01)",
        "Headers as fields, new message separated from the quoted mail, In-Reply-To kept", "expected/r2_03_reply_thread.ref.txt")
    add("r2_04_inquiry_iso2022jp.eml", "R2", "User Input", "copy of sales mail in ISO-2022-JP with a ―― signature",
        "Decoded without mojibake, signature separated", "expected/r2_04_inquiry_iso2022jp.ref.txt")

    guide = RAW / "sales/03_資料/導入条件・構成ガイド_第4版.docx"
    copy(guide, "r2_05_guide.docx")
    d = Document(guide)
    ref = [p.text for p in d.paragraphs]
    tables = [[[c.text for c in row.cells] for row in tb.rows] for tb in d.tables]
    add("r2_05_guide.docx", "R2", "Knowledge", "copy of sales configuration guide (第4版), 11 tables",
        "Paragraphs and tables in document order, tables as rows/columns, heading levels kept",
        put("r2_05_guide.json", {"paragraphs": ref, "tables": tables}))

    from pptx import Presentation
    from pptx.util import Inches, Pt
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "顔認証入退室システム ご提案"
    s.placeholders[1].text = "株式会社大和精工 様\n2026年9月15日 株式会社ミナトシステムズ"
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "導入構成（本社棟2F）"
    s.placeholders[1].text = "対象扉：正面入口（両開き）、執務室、サーバー室の3扉\n顔認証端末 FG-700 × 3台（PoE+ 802.3at）\n管理サーバー FMP-SRV × 1台\n登録人数 120名"
    s.notes_slide.notes_text_frame.text = "両開き扉は EL-ML300D を使用すること。"
    s = prs.slides.add_slide(prs.slide_layouts[5])
    s.shapes.title.text = "概算費用（税抜）"
    data = [["品番", "品名", "数量", "単価", "金額"], ["FG-700", "顔認証端末", "3", "268,000", "804,000"],
            ["EL-CTRL2", "電気錠制御ユニット", "2", "58,000", "116,000"], ["K-020", "端末設置費", "3", "38,000", "114,000"],
            ["", "", "", "小計", "1,034,000"]]
    tb = s.shapes.add_table(len(data), 5, Inches(0.5), Inches(1.6), Inches(9), Inches(3)).table
    for i, row in enumerate(data):
        for j, v in enumerate(row):
            tb.cell(i, j).text = v
            tb.cell(i, j).text_frame.paragraphs[0].font.size = Pt(14)
    prs.save(out / "r2_06_proposal.pptx")
    add("r2_06_proposal.pptx", "R2", "Knowledge", "generated 3-slide proposal: title, bullets, table, speaker note",
        "Slide order, the table as rows/columns, the note kept (EL-ML300D rule)",
        put("r2_06_proposal.json", {"slides": ["顔認証入退室システム ご提案", "導入構成（本社棟2F）", "概算費用（税抜）"],
                                    "table": data, "note": "両開き扉は EL-ML300D を使用すること。"}))

    page = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>FG-700 顔認証端末｜製品情報</title>
<style>body{{font-family:{CSS_FONT}}}nav,footer{{color:#888}}</style><script>window.dataLayer=[];function gtag(){{}}</script></head>
<body><nav>ホーム &gt; 製品 &gt; 顔認証 | お問い合わせ | サイトマップ</nav>
<h1>FG-700 顔認証端末（マスク対応）</h1>
<p class="campaign">★秋の導入応援キャンペーン：2026年12月26日受注分まで <b>¥228,000</b>（通常 ¥268,000・税抜）</p>
<h2>主な仕様</h2>
<table border="1"><tr><th>項目</th><th>FG-700</th><th>FG-700W</th></tr>
<tr><td>画面</td><td>7インチ</td><td>7インチ</td></tr><tr><td>登録人数</td><td>3万人</td><td>3万人</td></tr>
<tr><td>防水</td><td>－</td><td>IP65</td></tr><tr><td>給電</td><td>PoE+(802.3at)</td><td>PoE+(802.3at)</td></tr>
<tr><td>標準価格（税抜）</td><td>¥268,000</td><td>¥328,000</td></tr></table>
<h2>導入条件</h2><ul><li>管理サーバー（FMP-SRV）が1台必要です。</li><li>屋外設置は防雨ハウジング工事が別途必要です。</li></ul>
<footer>© 2026 Minato Systems (fake data for PoC)</footer></body></html>"""
    (out / "r2_07_product_page.html").write_text(page, encoding="utf-8")
    add("r2_07_product_page.html", "R2", "Knowledge", "generated product page with nav, script and footer noise",
        "Main text and the spec table kept as rows/columns; nav/script/footer marked as page furniture, not mixed into the body",
        put("r2_07_product_page.json", {"must_contain": ["FG-700 顔認証端末（マスク対応）", "¥228,000", "2026年12月26日", "IP65", "FMP-SRV"],
                                        "table": [["項目", "FG-700", "FG-700W"], ["画面", "7インチ", "7インチ"], ["登録人数", "3万人", "3万人"],
                                                  ["防水", "－", "IP65"], ["給電", "PoE+(802.3at)", "PoE+(802.3at)"],
                                                  ["標準価格（税抜）", "¥268,000", "¥328,000"]]}))

    md = """# 顔認証システム よくある質問

## 1. 何台から導入できますか
1台から導入できます。ただし管理サーバー（FMP-SRV）が **必ず1台** 必要です。

## 2. 扉の種類による違い
| 扉 | 電磁ロック | 工事 |
|---|---|---|
| 片開き | EL-ML300 | K-021（1扉あたり） |
| 両開き | EL-ML300D | K-021（1扉あたり） |
| ガラス扉・自動ドア | 要現地調査 | 要現地調査 |

## 3. 登録人数が100名を超える場合
- 基本料金 80,000円（100名まで）
- 101名以上は1名あたり 300円 加算
"""
    (out / "r2_08_faq.md").write_text(md, encoding="utf-8")
    add("r2_08_faq.md", "R2", "Knowledge", "generated FAQ in Markdown with headings, a table and a list",
        "Headings as sections, table as rows/columns, rule '101名以上は1名あたり 300円' kept with its section", None)

    copy(RAW / "usedpc_en/request_02_reyes_repair.txt", "r2_09_request_en.txt")
    shutil.copy2(RAW / "usedpc_en/request_02_reyes_repair.txt", exp / "r2_09_request_en.ref.txt")
    add("r2_09_request_en.txt", "R2", "User Input", "copy of usedpc_en request_02 (informal English, no product code)",
        "0 characters lost", "expected/r2_09_request_en.ref.txt")

    # R3 complex Excel ---------------------------------------------------
    for src, name, what in ((PRICE, "r3_01_price_list_v3.2.xlsx", "7 sheets, group rows, tax-in/out columns, notes, revision history, old prices sheet"),
                            (PRICE_OLD, "r3_02_price_list_v3.1.xlsx", "previous edition of the same price list"),
                            (QUOTE, "r3_03_quote_daiwa.xlsx", "quote form: 184 merged cells, formulas, subtotal/discount/tax/total"),
                            (QUOTE_EN, "r3_04_quote_hartwell.xlsx", "English quote + copied price data sheet + older revision sheet + margin sheet"),
                            (RAW / "usedpc_en/Stock_Master_2026.xlsx", "r3_05_stock_master.xlsx", "stock list whose prices are lookups into another sheet; one code is missing (IFERROR hides it)")):
        copy(src, name)
        add(name, "R3", "Business Data", f"copy of dev file: {what}",
            "Tables found, column roles, formulas, relations between sheets/files (see docs/tieu_chuan_input.md R3)", None)

    # R4 PDF with text ----------------------------------------------------
    copy(RAW / "hr/就業規則（2026年4月1日改定）.pdf", "r4_01_rules_ruled_tables.pdf")
    ref = subprocess.run(["pdftotext", "-layout", str(out / "r4_01_rules_ruled_tables.pdf"), "-"], capture_output=True, text=True).stdout
    (exp / "r4_01_rules_ruled_tables.ref.txt").write_text(ref, encoding="utf-8")
    add("r4_01_rules_ruled_tables.pdf", "R4", "Knowledge", "copy of hr rules PDF: TOC, running header/footer, ruled tables in 別表",
        "Text equals the text layer (CER ≤ 0.5%), page numbers kept, header with the edition date kept, tables as rows/columns",
        "expected/r4_01_rules_ruled_tables.ref.txt")

    qwb = openpyxl.load_workbook(QUOTE, data_only=True)
    pwb = openpyxl.load_workbook(PRICE, data_only=True)
    ewb = openpyxl.load_workbook(QUOTE_EN, data_only=True)
    q_html, q_cells = sheet_html(qwb["見積書"], borders=False)
    p_html, p_cells = sheet_html(pwb["顔認証"], borders=True, landscape=True)
    e_html, e_cells = sheet_html(ewb["Quote"], borders=False)
    e_q = put("quote_daiwa.cells.json", q_cells)
    e_p = put("price_face.cells.json", p_cells)
    e_e = put("quote_hartwell.cells.json", e_cells)
    for name, h in (("quote", q_html), ("price", p_html), ("quote_en", e_html)):
        (work / f"{name}.html").write_text(h, encoding="utf-8")
        chrome(work / f"{name}.html", pdf=work / f"{name}.pdf")
    shutil.copy2(work / "quote.pdf", out / "r4_02_quote_borderless.pdf")
    add("r4_02_quote_borderless.pdf", "R4", "User Input", "quote sheet of r3_03 printed to PDF (text layer, no ruling lines, red seal)",
        "Every non-empty cell found once with the right row/column (TEDS ≥ 0.90), totals and 備考 kept", e_q)
    shutil.copy2(work / "price.pdf", out / "r4_03_price_ruled.pdf")
    add("r4_03_price_ruled.pdf", "R4", "Business Data", "顔認証 sheet of r3_01 printed to PDF with ruling lines",
        "Table with the two-row header (標準価格 → 税抜/税込) and group rows (■) kept (TEDS ≥ 0.95)", e_p)

    paras = [p for p in ref.split("\n") if len(p.strip()) > 25][:60]
    two = f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>
@page{{size:A4;margin:14mm}}body{{font-family:{CSS_FONT};font-size:11px;line-height:1.6}}
.cols{{column-count:2;column-gap:10mm}}h1{{font-size:18px}}</style></head><body>
<h1>社内報 2026年11月号</h1><div class="cols">{"".join(f"<p>{html.escape(p.strip())}</p>" for p in paras)}</div></body></html>"""
    (work / "two.html").write_text(two, encoding="utf-8")
    chrome(work / "two.html", pdf=out / "r4_04_two_column.pdf")
    (exp / "r4_04_two_column.ref.txt").write_text("社内報 2026年11月号\n" + "\n".join(p.strip() for p in paras), encoding="utf-8")
    add("r4_04_two_column.pdf", "R4", "Knowledge", "generated 2-column PDF (lines taken from r4_01)",
        "Reading order: whole left column, then right column, not line-by-line across", "expected/r4_04_two_column.ref.txt")

    # R5 scans / fax ------------------------------------------------------
    copy(RAW / "sales/05_受注書類/FAX注文書_やまびこ建設_20261024.pdf", "r5_01_fax_order_original.pdf")
    add("r5_01_fax_order_original.pdf", "R5", "User Input", "copy of the real-looking FAX order (image only, no text layer)",
        "Needs OCR; no expected file (check by eye)", None)
    copy(RAW / "hr/スキャン_20260916_大阪営業所_休暇届.pdf", "r5_02_leave_form_scan.pdf")
    add("r5_02_leave_form_scan.pdf", "R5", "User Input", "copy of a scanned leave form (image only)",
        "Needs OCR; must NOT be called a duplicate of r5_01", None)

    q300 = pdf_pages(work / "quote.pdf", 300, work)
    s = scan(q300[0], angle=0.7, noise=9)
    s.save(out / "r5_03_quote_scan.pdf", resolution=300)
    add("r5_03_quote_scan.pdf", "R5", "User Input", "r4_02 as an image-only PDF: 300 dpi grey, 0.7° skew, noise",
        "Cells as in the expected file; every money/quantity cell right or flagged (check unit×qty, subtotal, tax 10%, total)", e_q)

    p200 = pdf_pages(work / "price.pdf", 200, work)
    q200 = pdf_pages(work / "quote.pdf", 200, work)
    pages = [fax(q200[0]), fax(p200[0])]
    pages[0].save(out / "r5_04_fax_2pages.tif", save_all=True, append_images=pages[1:], compression="group4", dpi=(200, 200))
    add("r5_04_fax_2pages.tif", "R5", "User Input", "2-page fax TIFF (G4, 200×100 dpi look): page 1 quote, page 2 price table",
        "BOTH pages read (LocalAI keeps only the first frame); page 2 matches the price cells", put("r5_04_fax_2pages.json", {"page1": e_q, "page2": e_p}))

    en200 = pdf_pages(work / "quote_en.pdf", 200, work)
    scan(en200[0], angle=-0.4, noise=7).save(out / "r5_05_quote_en_scan.png", dpi=(200, 200))
    add("r5_05_quote_en_scan.png", "R5", "User Input", "English quote (r3_04 Quote sheet) scanned at 200 dpi grey",
        "Cells as expected; codes like D-7420 / H-450G7 exact", e_e)

    # R6 photos / screenshots ---------------------------------------------
    photo(q200[0]).save(out / "r6_01_quote_photo.jpg", quality=58)
    add("r6_01_quote_photo.jpg", "R6", "User Input", "r4_02 as a phone photo: perspective, uneven light, blur, JPEG q58",
        "Never used for calculation directly: every value 'cần xác nhận' with its image crop; measure share of key cells found", e_q)

    notes = """
.note{position:absolute;color:#e00000;font-size:13px;font-weight:bold;white-space:nowrap;z-index:2;background:rgba(255,255,255,.6)}
.box{position:absolute;border:3px solid #e00000;z-index:2}
.frame{background:#dfe1e5;padding:8px 12px;font-family:sans-serif;font-size:13px;color:#333}
.url{background:#fff;border-radius:14px;padding:4px 12px;display:inline-block;width:70%}
"""
    after = """<div class="box" style="top:343px;left:2px;width:705px;height:312px"></div>
<div class="note" style="top:372px;left:716px">← どのような工事をするか</div>
<div class="note" style="top:470px;left:716px">← 単価×数量＝金額</div>
<div class="note" style="top:585px;left:716px">← 工事費は「一式」の場合も</div>
<div class="box" style="top:680px;left:472px;width:235px;height:102px"></div>
<div class="note" style="top:745px;left:716px">← 消費税・合計はここ</div>"""
    a_html, _ = sheet_html(qwb["見積書"], borders=False, extra_css=notes, after=after)
    a_html = a_html.replace("<body>", '<body><div class="frame">◀ ▶ ⟳ <span class="url">https://example.jp/guide/mitsumori-no-mikata</span> ⋮</div>'
                            '<div style="padding:6px 12px;font:bold 15px sans-serif">見積書、どこに何が書かれているの？｜リフォーム会社紹介サイト</div>', 1)
    a_html = a_html.replace("</body>", '<div class="frame" style="margin-top:30px">見積書の見方 | 次の記事 ▶ | 移動</div></body>', 1)
    (work / "annot.html").write_text(a_html, encoding="utf-8")
    chrome(work / "annot.html", png=out / "r6_02_annotated_screenshot.png", size=(960, 1060))
    add("r6_02_annotated_screenshot.png", "R6", "User Input", "the quote inside a browser frame with red notes and boxes drawn over it (like a web tutorial screenshot)",
        "Browser bar, page title and red notes NOT taken as quote content; the red 印 seal kept as a seal; cells as expected", e_q)

    p200[0].rotate(90, expand=True).save(out / "r6_03_rotated90.png", dpi=(200, 200))
    add("r6_03_rotated90.png", "R6", "Business Data", "price table page rotated 90°",
        "Rotation detected and fixed before reading; cells as expected", e_p)
    small = q200[0].resize((q200[0].width * 600 // q200[0].width, q200[0].height * 600 // q200[0].width), Image.LANCZOS)
    small.save(out / "r6_04_lowres.png")
    add("r6_04_lowres.png", "R6", "User Input", "the quote shrunk to 600 px wide (digits unreadable)",
        "Rejected or every number flagged: 'ảnh quá nhỏ, xin ảnh rõ hơn' — no guessed prices", None)

    # R7 images that are not documents ------------------------------------
    diagram = f"""<!doctype html><html><head><meta charset="utf-8"><style>body{{margin:0;background:#fff}}text{{font-family:{CSS_FONT};font-size:14px}}</style></head><body>
<svg width="1000" height="560" xmlns="http://www.w3.org/2000/svg">
<rect x="20" y="20" width="440" height="520" fill="none" stroke="#555" stroke-dasharray="6 4"/><text x="34" y="44" font-weight="bold">東京本社（2F）</text>
<rect x="540" y="20" width="440" height="520" fill="none" stroke="#555" stroke-dasharray="6 4"/><text x="554" y="44" font-weight="bold">大阪支社（3F）</text>
<rect x="170" y="70" width="140" height="50" fill="#eef" stroke="#226"/><text x="182" y="100">VPNルーター</text>
<rect x="690" y="70" width="140" height="50" fill="#eef" stroke="#226"/><text x="702" y="100">VPNルーター</text>
<line x1="310" y1="95" x2="690" y2="95" stroke="#c00" stroke-width="3"/><text x="410" y="85" fill="#c00">拠点間VPN（光回線）</text>
<rect x="150" y="180" width="180" height="50" fill="#efe" stroke="#262"/><text x="160" y="210">PoEスイッチ PSW-16P</text>
<line x1="240" y1="120" x2="240" y2="180" stroke="#333" stroke-width="2"/>
<rect x="40" y="320" width="120" height="60" fill="#fff" stroke="#333"/><text x="52" y="345">FG-700</text><text x="52" y="368">正面入口</text>
<rect x="180" y="320" width="120" height="60" fill="#fff" stroke="#333"/><text x="192" y="345">FG-700</text><text x="192" y="368">執務室</text>
<rect x="320" y="320" width="120" height="60" fill="#fff" stroke="#333"/><text x="332" y="345">FMP-SRV</text><text x="332" y="368">管理サーバー</text>
<line x1="100" y1="320" x2="200" y2="230" stroke="#333"/><line x1="240" y1="320" x2="240" y2="230" stroke="#333"/><line x1="380" y1="320" x2="290" y2="230" stroke="#333"/>
<text x="42" y="402" font-size="12">EL-ML300D（両開き）</text><text x="182" y="402" font-size="12">EL-ML300（片開き）</text>
<rect x="670" y="180" width="180" height="50" fill="#efe" stroke="#262"/><text x="680" y="210">PoEスイッチ PSW-08P</text>
<line x1="760" y1="120" x2="760" y2="180" stroke="#333" stroke-width="2"/>
<rect x="700" y="320" width="120" height="60" fill="#fff" stroke="#333"/><text x="712" y="345">FG-700W</text><text x="712" y="368">通用口（屋外）</text>
<line x1="760" y1="320" x2="760" y2="230" stroke="#333"/><text x="702" y="402" font-size="12">EL-ML300（片開き）</text>
<text x="560" y="520" fill="#666">※ 大阪支社のサーバーは東京本社のFMP-SRVで共用</text>
</svg></body></html>"""
    (work / "diagram.html").write_text(diagram, encoding="utf-8")
    chrome(work / "diagram.html", png=out / "r7_01_network_diagram.png", size=(1000, 560))
    add("r7_01_network_diagram.png", "R7", "User Input", "generated wiring diagram for 2 sites",
        "Devices per site with model numbers, which door gets which lock, the shared server note",
        put("r7_01_network_diagram.json", {"東京本社": {"FG-700": 2, "FMP-SRV": 1, "PSW-16P": 1, "EL-ML300D": 1, "EL-ML300": 1},
                                           "大阪支社": {"FG-700W": 1, "PSW-08P": 1, "EL-ML300": 1},
                                           "links": ["拠点間VPN（光回線）"], "notes": ["大阪支社のサーバーは東京本社のFMP-SRVで共用"]}))

    label = Image.new("RGB", (900, 520), (205, 208, 212))
    dr = ImageDraw.Draw(label)
    f_big, f = ImageFont.truetype(FONT, 46), ImageFont.truetype(FONT, 30)
    dr.rounded_rectangle((40, 40, 860, 480), 18, fill=(236, 236, 232), outline=(60, 60, 60), width=4)
    for i, (txt, font) in enumerate((("MINATO SYSTEMS", f_big), ("品名：顔認証端末", f), ("型番：FG-700W", f), ("定格：DC12V 1.5A / PoE+ (802.3at)", f),
                                     ("保護等級：IP65", f), ("製造番号：S/N 7W26-004518", f), ("製造年月：2026.08  MADE IN JAPAN", f))):
        dr.text((80, 70 + i * 56 + (0 if i == 0 else 20)), txt, font=font, fill=(25, 25, 25))
    label = label.rotate(4, resample=Image.BICUBIC, fillcolor=(90, 90, 90)).filter(ImageFilter.GaussianBlur(1.0))
    label.save(out / "r7_02_device_label.jpg", quality=70)
    add("r7_02_device_label.jpg", "R7", "User Input", "generated device nameplate photo (slightly rotated, blurred)",
        "Model FG-700W, rating, IP65, serial read exactly; position of each value on the image",
        put("r7_02_device_label.json", {"型番": "FG-700W", "定格": "DC12V 1.5A / PoE+ (802.3at)", "保護等級": "IP65",
                                        "製造番号": "S/N 7W26-004518", "製造年月": "2026.08"}))

    plan = Image.new("RGB", (1000, 690), "white")
    dr = ImageDraw.Draw(plan)
    f = ImageFont.truetype(FONT, 22)
    dr.rectangle((40, 40, 960, 600), outline="black", width=6)
    dr.line((500, 40, 500, 600), fill="black", width=4)
    dr.line((40, 330, 500, 330), fill="black", width=4)
    dr.text((180, 160), "執務室", font=f, fill="black")
    dr.text((180, 450), "サーバー室", font=f, fill="black")
    dr.text((690, 300), "会議室", font=f, fill="black")
    for x, y, txt in ((470, 170, "D1 片開き"), (470, 450, "D2 片開き")):
        dr.rectangle((x, y - 30, x + 60, y + 30), fill="white", outline="red", width=3)
        dr.text((x - 120, y - 70), txt, font=f, fill="red")
    dr.rectangle((650, 590, 770, 612), fill="white", outline="red", width=3)
    dr.text((620, 545), "D3 正面入口 両開き", font=f, fill="red")
    for x, y in ((120, 90), (880, 470)):
        dr.ellipse((x - 14, y - 14, x + 14, y + 14), outline="blue", width=3)
        dr.text((x + 18, y - 14), "CAM", font=f, fill="blue")
    dr.text((40, 640), "凡例：赤＝顔認証扉 / 青＝カメラ / 天井高 2.7m", font=ImageFont.truetype(FONT, 18), fill="black")
    plan.save(out / "r7_03_floor_plan.png")
    add("r7_03_floor_plan.png", "R7", "User Input", "generated floor plan: 3 doors (2 single, 1 double), 2 cameras, ceiling height",
        "3 doors with their type (→ EL-ML300 ×2, EL-ML300D ×1), 2 cameras, 天井高 2.7m (no 高所作業加算)",
        put("r7_03_floor_plan.json", {"doors": [{"id": "D1", "type": "片開き", "between": ["執務室", "会議室"]},
                                                {"id": "D2", "type": "片開き", "between": ["サーバー室", "会議室"]},
                                                {"id": "D3", "type": "両開き", "between": ["会議室", "外（正面入口）"]}], "cameras": 2, "ceiling_m": 2.7}))

    # U3 / U4 expected understanding (dev mails only) ----------------------
    put("u3_requests.json", {
        "r2_01_request_utf8.txt": {
            "customer": ["株式会社ミナトフーズ", "株式会社ミナトフーズ 総務部の山本と申します"],
            "contact": ["山本 健一", "山本 健一"],
            "plan": ["スタンダードプラン", "プランはスタンダードプランを想定しています"],
            "employees": [120, "従業員数：120名"],
            "sites": [2, "本社（事務所）、第一工場の2か所"],
            "devices": [{"site": "工場", "what": "ICカード打刻機（PC不要）", "qty": 2, "quote": "出入口2か所に、ICカードで打刻できる機器"},
                        {"site": "本社", "what": "タブレット", "qty": 1, "quote": "受付にタブレットを1台置きたい"}],
            "options": [["シフト管理", "シフト管理の機能を使いたい"], ["給与計算連携（給与マスターPro）", "給与計算ソフトとの連携を希望します"],
                        ["設置・設定作業（2拠点）", "機器の設置・設定作業もお願いしたい"], ["データ移行（2年分）", "過去の勤怠データ（できれば2年分）"],
                        ["操作説明会 オンライン1回", "オンラインで1回お願いします"]],
            "dates": [["本稼働 2027年4月", "4月から本稼働を予定"], ["並行稼働 2027年1月", "2027年1月から並行稼働"]],
            "asks": ["初期費用と月額費用、それから初年度の総額", "適用できる割引"],
            "work_patterns": [5, "本社と工場あわせて5種類くらい"],
            "missing": []},
        "r2_03_reply_thread.eml": {
            "customer": ["株式会社大和精工", "株式会社大和精工"], "contact": ["山口 恵", "大和精工の山口です"],
            "refers_to_quote": ["MS-2026-0915-01", "（MS-2026-0915-01）"],
            "changes": [["端末 3台→4台", "端末を3台→4台に変更"], ["扉を追加: 2階 資材倉庫入口（片開き）", "2階の資材倉庫の入口（片開きのドア）を追加"]],
            "asks": [["キャンペーン適用可否", "今回の見積に適用できますでしょうか"], ["保守プレミアムの金額", "プレミアムにした場合の金額"]],
            "deadline": ["今週中", "今週中だと助かります"],
            "quoted_old_total": [2280740, "合計金額：2,280,740円（税込）"]},
        "r2_04_inquiry_iso2022jp.eml": {
            "customer": ["有限会社カワセ商店", "有限会社カワセ商店の川瀬と申します"], "contact": ["川瀬 道子", "総務　川瀬 道子"],
            "category": ["防犯カメラ", "防犯カメラをつけたい"], "qty": ["5〜6台（未定）", "5〜6台くらいかな"],
            "needs": [["録画 約1ヶ月", "録画は1ヶ月くらいさかのぼって見られる"], ["スマホ閲覧", "スマホからも見たい"]],
            "place": ["埼玉県川口市（事務所と倉庫、同一敷地）", "場所は埼玉県川口市です"],
            "missing": ["屋内/屋外の別", "設置日・希望日", "予算"]},
        "r2_09_request_en.txt": {
            "customer": ["Danny Reyes", "Danny Reyes <dreyes88@mail.example>"],
            "device": ["Dell Latitude 5490 (unsure)", "latitude 5490 i think"],
            "repairs": [["screen replacement", "the screen is cracked"], ["battery replacement", "the battery only lasts like an hour"]],
            "deadline": ["by Friday", "back by friday"], "drop_off": ["Riverside shop, tomorrow", "drop it at the riverside shop tomorrow"]},
        "rule": "Every value comes with a quote that appears in the file (after NFKC); a field not in the mail must be 'missing', never filled in."})
    put("u4_links.json", [
        {"from": "r2_03_reply_thread.eml", "to": "r3_03_quote_daiwa.xlsx", "by": "quote number MS-2026-0915-01"},
        {"from": "r2_05_guide.docx", "to": "r3_01_price_list_v3.2.xlsx", "by": "「価格表（最新版）」 → the edition valid now"},
        {"from": "r3_02_price_list_v3.1.xlsx", "to": "r3_01_price_list_v3.2.xlsx", "by": "older → newer edition of the same price list"},
        {"from": "r4_02_quote_borderless.pdf", "to": "r3_03_quote_daiwa.xlsx", "by": "same document in another format (same quote number and total)"},
        {"from": "r5_04_fax_2pages.tif", "to": "r3_03_quote_daiwa.xlsx", "by": "page 1 is the same quote"},
        {"from": "r7_03_floor_plan.png", "to": "r3_01_price_list_v3.2.xlsx", "by": "door types → EL-ML300 / EL-ML300D rows"},
    ])

    shutil.rmtree(work)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(manifest)} files → {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/input_ladder"))
