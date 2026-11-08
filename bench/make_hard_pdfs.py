"""Hard PDFs made from real quote PDFs whose text layer is the truth (see `truth` in manifest).

Each case damages a quote the way real files are damaged: scanned with skew, faxed in black and
white, photographed, scanned at low resolution, rotated, mixed text and scan pages, an image whose
hidden text layer says something else, a watermark and a seal over the numbers, vertical text,
a password. Two real files are added as they are: a rules PDF with fonts not embedded, and a FAX
order with handwriting.

Usage: .venv/bin/python -m bench.make_hard_pdfs <folder with the real PDFs> data/input_ladder/pdf_hard
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
from pypdf import PdfReader, PdfWriter

from bench.make_input_ladder import CSS_FONT, chrome, fax, pdf_pages, photo, scan


def image_pdf(images: list[Image.Image], out: Path, dpi: int) -> None:
    rgb = [im.convert("RGB") if im.mode not in ("L", "RGB") else im for im in images]
    rgb[0].save(out, save_all=True, append_images=rgb[1:], resolution=dpi)


def main(src: Path, out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    work = out / "_work"
    work.mkdir(parents=True)
    cases = []

    def add(name, what, truth, check):
        cases.append({"file": name, "what": what, "truth": truth, "check": check})

    def page(name: str, dpi: int) -> Image.Image:
        return pdf_pages(src / name, dpi, work)[0]

    q1, q2, q3 = "estimate-of-construction.pdf", "construction_estimate_discount_available.pdf", "estimate_details_of_statutory_welfare_expenses.pdf"
    q4, q5, q6 = "construction_estimate_with_cost_calculation.pdf", "estimate_template1_1.pdf", "Basic.pdf"

    image_pdf([scan(page(q1, 300), angle=1.2, noise=10)], out / "h01_scan_skew.pdf", 300)
    add("h01_scan_skew.pdf", "scan 300 dpi, grey, 1.2° skew, noise; no text layer", q1, "numbers and rows as the original")

    image_pdf([fax(page(q2, 200))], out / "h02_fax_bw.pdf", 200)
    add("h02_fax_bw.pdf", "fax: 200×100 dpi look, black and white, speckles", q2, "numbers; the red discount -200,000 is now black")

    image_pdf([photo(page(q3, 200))], out / "h03_photo.pdf", 150)
    add("h03_photo.pdf", "phone photo of the page put into a PDF (perspective, uneven light, blur)", q3, "numbers; merged ¥73,075")

    lo = page(q4, 100)
    image_pdf([scan(lo, angle=0.3, noise=6)], out / "h04_lowres_100dpi.pdf", 100)
    add("h04_lowres_100dpi.pdf", "scan at 100 dpi", q4, "numbers or a warning that the scan is too coarse")

    w = PdfWriter()
    w.append(str(src / q5))
    w.pages[0].rotate(90)
    w.write(out / "h05_rotated90.pdf")
    add("h05_rotated90.pdf", "text PDF with the page turned 90° (/Rotate)", q5, "text layer still read in order; rows kept")

    image_pdf([scan(page(q4, 200), angle=-0.6, noise=8)], work / "scan_q4.pdf", 200)
    w = PdfWriter()
    for f in (src / q2, work / "scan_q4.pdf", src / q3):
        w.append(str(f))
    w.write(out / "h06_mixed_text_and_scan.pdf")
    add("h06_mixed_text_and_scan.pdf", "3 pages: text, scan, text (three different quotes)", [q2, q4, q3],
        "each page read by the right method; page 2 needs OCR; nothing mixed between pages")

    img = work / "q1.png"
    page(q1, 150).save(img)
    wrong = (src / f"{Path(q1).stem}.txt").read_text(encoding="utf-8") if (src / f"{Path(q1).stem}.txt").exists() else \
        subprocess.run(["pdftotext", "-layout", str(src / q1), "-"], capture_output=True, text=True).stdout
    wrong = wrong.replace("1,608,950", "1,806,950").replace("1,769,845", "1,987,645").replace("¥285,600", "¥258,600")
    (work / "bad.html").write_text(
        f"""<!doctype html><html><head><meta charset="utf-8"><style>@page{{size:A4;margin:0}}body{{margin:0}}
img{{width:210mm;height:297mm;display:block}}pre{{position:absolute;top:0;left:0;margin:0;color:transparent;font:8px {CSS_FONT}}}</style></head>
<body><img src="{img.resolve().as_uri()}"><pre>{wrong}</pre></body></html>""", encoding="utf-8")
    chrome(work / "bad.html", pdf=out / "h07_wrong_text_layer.pdf")
    add("h07_wrong_text_layer.pdf", "page image of the quote with a hidden text layer whose totals and one amount are wrong "
        "(as from a bad scanner OCR): 1,608,950→1,806,950, 1,769,845→1,987,645, 285,600→258,600 once", q1,
        "the image is the truth: a reader that trusts the layer gets wrong numbers; a cross-check should notice")

    (work / "wm.html").write_text(
        f"""<!doctype html><html><head><meta charset="utf-8"><style>@page{{size:A4;margin:0}}body{{margin:0;width:210mm;height:297mm;position:relative}}
.wm{{position:absolute;top:120mm;left:10mm;font:bold 64pt {CSS_FONT};color:rgba(200,0,0,.25);transform:rotate(-30deg)}}
.seal{{position:absolute;top:226mm;left:150mm;width:28mm;height:28mm;border:3px solid rgba(220,0,0,.8);border-radius:50%;
color:rgba(220,0,0,.8);font:bold 13pt {CSS_FONT};display:flex;align-items:center;justify-content:center;text-align:center}}</style></head>
<body><div class="wm">社外秘・複製禁止</div><div class="seal">未来建設<br>承認</div></body></html>""", encoding="utf-8")
    chrome(work / "wm.html", pdf=work / "wm.pdf")
    base = PdfReader(str(src / q1))
    w = PdfWriter()
    pg = base.pages[0]
    pg.merge_page(PdfReader(str(work / "wm.pdf")).pages[0])
    w.add_page(pg)
    w.write(out / "h08_watermark_seal.pdf")
    add("h08_watermark_seal.pdf", "text PDF with a diagonal watermark 社外秘・複製禁止 and a red seal over the totals", q1,
        "numbers; watermark and seal text kept apart from the quote content")

    (work / "vert.html").write_text(
        f"""<!doctype html><html lang="ja"><head><meta charset="utf-8"><style>@page{{size:A4 landscape;margin:15mm}}
body{{font:14pt {CSS_FONT};writing-mode:vertical-rl;height:170mm}}h1{{font-size:22pt}}</style></head><body>
<h1>御見積書</h1><p>青空商事株式会社　御中</p><p>令和八年十一月四日</p>
<p>一、仮設・養生工事　一式　金八万五千円</p><p>二、既存内装撤去工事　一式　金十八万円</p>
<p>三、軽量鉄骨下地工事　四十二平米　単価六千八百円　金二十八万五千六百円</p>
<p>小計　金百六十万八千九百五十円</p><p>消費税　金十六万八百九十五円</p><p>合計　金百七十六万九千八百四十五円</p>
<p>以上</p></body></html>""", encoding="utf-8")
    chrome(work / "vert.html", pdf=out / "h09_vertical_kanji_numbers.pdf")
    add("h09_vertical_kanji_numbers.pdf", "vertical Japanese (縦書き) with amounts in kanji numerals (金百六十万八千九百五十円)",
        {"lines": [["仮設・養生工事", 85000], ["既存内装撤去工事", 180000], ["軽量鉄骨下地工事", 285600]],
         "subtotal": 1608950, "tax": 160895, "total": 1769845},
        "reading order top-to-bottom, right-to-left; kanji amounts turned into numbers")

    w = PdfWriter()
    w.append(str(src / q6))
    w.encrypt(user_password="mitsumori2026", owner_password="owner2026", algorithm="AES-256")
    w.write(out / "h10_password.pdf")
    add("h10_password.pdf", "PDF that needs a password to open (AES-256)", q6, "refused with a clear reason (password), not empty text")

    for real, name, what in ((Path("data/raw/hr/就業規則（2026年4月1日改定）.pdf"), "h11_fonts_not_embedded.pdf",
                              "real 12-page rules PDF whose Japanese fonts are not embedded (renders blank without poppler-data)"),
                             (Path("data/raw/sales/05_受注書類/FAX注文書_やまびこ建設_20261024.pdf"), "h12_fax_handwriting.pdf",
                              "real FAX order with handwritten changes (qty 4→6, note ※HDDは2台で！)")):
        shutil.copy2(real, out / name)
        add(name, what, "text layer" if "fonts" in name else
            {"lines": [["屋外カメラ CM-B400", 6, 65000, 390000], ["録画機 NVR-16", 1, 248000, 248000], ["HDD 4TB（増設）", 1, 38000, 38000],
                       ["PoEハブ16ポート", 1, 72000, 72000], ["設置工事一式", 1, 180000, 180000]], "total": 928000,
             "notes": ["※HDDは2台で！（施主さん要望）", "単価は前回の見積どおり"]},
            "text: CER vs text layer" if "fonts" in name else "lines, total 928,000, the handwritten note and the changed quantity")

    for f in (q1, q2, q3, q4, q5, q6):
        shutil.copy2(src / f, out / f"_orig_{f}")
    shutil.rmtree(work)
    (out / "manifest.json").write_text(json.dumps(cases, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(cases), "hard PDFs →", out)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2] if len(sys.argv) > 2 else "data/input_ladder/pdf_hard"))
