"""Word files that each hold one feature where text is often lost, with what a reader must return.

Every case lists `must`: text that has to come out (with the kind it should come out as), and
`marked`: text that must come out marked (deleted, hidden, struck) rather than mixed into the
body. Built with python-docx plus raw WordprocessingML for what python-docx cannot write.

Usage: .venv/bin/python -m bench.make_docx_cases data/input_ladder/docx
"""

from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import parse_xml
from docx.shared import Pt, RGBColor

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
NS = (W + ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
      ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
      ' xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"'
      ' xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
      ' xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"'
      ' xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"'
      ' xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
      ' xmlns:v="urn:schemas-microsoft-com:vml"')


def body_xml(doc, xml: str) -> None:
    doc.element.body.insert(len(doc.element.body) - 1, parse_xml(f"<w:root {NS}>{xml}</w:root>")[0])


def run(t: str, props: str = "") -> str:
    return f'<w:r>{f"<w:rPr>{props}</w:rPr>" if props else ""}<w:t xml:space="preserve">{t}</w:t></w:r>'


def para(inner: str, style: str = "") -> str:
    return f'<w:p>{f"<w:pPr><w:pStyle w:val=\"{style}\"/></w:pPr>" if style else ""}{inner}</w:p>'


def add_part(doc, name: str, ctype: str, rel: str, xml: str) -> None:
    part = Part(PackURI(f"/word/{name}"), ctype, xml.encode("utf-8"), doc.part.package)
    doc.part.relate_to(part, rel)


def cases() -> list[tuple[str, callable, dict]]:
    out = []

    def case(name, expect):
        def deco(fn):
            out.append((name, fn, expect))
            return fn
        return deco

    @case("d01_basic.docx", {"must": [["顔認証システム 導入ガイド", "title|heading"], ["1. 概要", "heading"],
                                      ["本書は顔認証端末の導入条件をまとめたものです。", "para"], ["1.1 対象製品", "heading"]]})
    def _(d):
        d.add_heading("顔認証システム 導入ガイド", 0)
        d.add_heading("1. 概要", 1)
        d.add_paragraph("本書は顔認証端末の導入条件をまとめたものです。")
        d.add_heading("1.1 対象製品", 2)
        d.add_paragraph("FG-700、FG-700W")

    @case("d02_numbering.docx", {"must": [["1.", "list label"], ["2.", "list label"], ["管理サーバーを1台設置する", "para"],
                                          ["端末はPoE+で給電する", "para"], ["両開き扉はEL-ML300Dを使う", "para"]]})
    def _(d):
        d.add_paragraph("設置ルール")
        for t in ("管理サーバーを1台設置する", "端末はPoE+で給電する", "両開き扉はEL-ML300Dを使う"):
            d.add_paragraph(t, style="List Number")
        d.add_paragraph("・注意：屋外は防雨ハウジングが必要", style="List Bullet")

    @case("d03_tables_merged.docx", {"must": [["区分", "table cell"], ["顔認証端末", "table cell (merged across 2 rows)"],
                                              ["FG-700", "table cell"], ["268,000", "table cell"], ["FG-700W", "table cell"],
                                              ["328,000", "table cell"], ["工事費（税抜・1台あたり）", "table cell (merged across 3 columns)"],
                                              ["内訳", "nested table cell"], ["設置費 38,000", "nested table cell"]],
                                     "rows": [["区分", "品番", "価格"], ["顔認証端末", "FG-700", "268,000"], ["顔認証端末", "FG-700W", "328,000"]]})
    def _(d):
        t = d.add_table(rows=4, cols=3)
        t.style = "Table Grid"
        for i, row in enumerate([["区分", "品番", "価格"], ["顔認証端末", "FG-700", "268,000"], ["", "FG-700W", "328,000"]]):
            for j, v in enumerate(row):
                t.cell(i, j).text = v
        t.cell(1, 0).merge(t.cell(2, 0))
        t.cell(1, 0).text = "顔認証端末"
        top = t.cell(3, 0).merge(t.cell(3, 2))
        top.text = "工事費（税抜・1台あたり）"
        inner = top.add_table(rows=1, cols=2)
        inner.cell(0, 0).text = "内訳"
        inner.cell(0, 1).text = "設置費 38,000"

    @case("d04_headers_footers.docx", {"must": [["社外秘", "header (first page)"], ["導入ガイド 第4版", "header"],
                                                ["2026年4月1日改定", "footer"], ["第2章 保守", "header (section 2)"],
                                                ["本文1ページ目", "para"], ["本文2章", "para"]]})
    def _(d):
        s = d.sections[0]
        s.different_first_page_header_footer = True
        s.first_page_header.paragraphs[0].text = "社外秘"
        s.header.paragraphs[0].text = "導入ガイド 第4版"
        s.footer.paragraphs[0].text = "2026年4月1日改定"
        d.add_paragraph("本文1ページ目")
        d.add_page_break()
        d.add_paragraph("本文2ページ目")
        s2 = d.add_section(WD_SECTION.NEW_PAGE)
        s2.header.is_linked_to_previous = False
        s2.header.paragraphs[0].text = "第2章 保守"
        d.add_paragraph("本文2章")

    @case("d05_footnotes_comments.docx", {"must": [["キャンペーン価格は228,000円です", "para"],
                                                   ["12月26日受注分まで", "footnote"], ["価格表v3.2を優先", "endnote"],
                                                   ["この価格で良いか営業部長に確認", "comment"]]})
    def _(d):
        body_xml(d, para(run("キャンペーン価格は228,000円です") + '<w:r><w:rPr><w:vertAlign w:val="superscript"/></w:rPr><w:footnoteReference w:id="1"/></w:r>'
                         + '<w:r><w:endnoteReference w:id="1"/></w:r>'))
        add_part(d, "footnotes.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml", RT.FOOTNOTES,
                 f'<w:footnotes {W}><w:footnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:footnote>'
                 f'<w:footnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>'
                 f'<w:footnote w:id="1"><w:p>{run("12月26日受注分まで")}</w:p></w:footnote></w:footnotes>')
        add_part(d, "endnotes.xml", "application/vnd.openxmlformats-officedocument.wordprocessingml.endnotes+xml", RT.ENDNOTES,
                 f'<w:endnotes {W}><w:endnote w:type="separator" w:id="-1"><w:p><w:r><w:separator/></w:r></w:p></w:endnote>'
                 f'<w:endnote w:type="continuationSeparator" w:id="0"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:endnote>'
                 f'<w:endnote w:id="1"><w:p>{run("価格表v3.2を優先")}</w:p></w:endnote></w:endnotes>')
        p = d.add_paragraph("保守はベーシック")
        d.add_comment(p.runs, text="この価格で良いか営業部長に確認", author="田中", initials="T")

    @case("d06_tracked_changes.docx", {"must": [["FG-700の価格は", "para"], ["228,000円", "inserted (tracked)"],
                                                ["に変更", "para"]],
                                       "marked": [["268,000円", "deleted (tracked)"]]})
    def _(d):
        body_xml(d, para(run("FG-700の価格は")
                         + '<w:del w:id="1" w:author="中村" w:date="2026-10-01T09:00:00Z"><w:r><w:delText>268,000円</w:delText></w:r></w:del>'
                         + '<w:ins w:id="2" w:author="中村" w:date="2026-10-01T09:00:00Z">' + run("228,000円") + "</w:ins>"
                         + run("に変更")))

    @case("d07_textbox.docx", {"must": [["構成例", "para"], ["注意：ガラス扉は現地調査が必要です", "text box"]]})
    def _(d):
        d.add_paragraph("構成例")
        box = ('<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" '
               'relativeHeight="1" behindDoc="0" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
               '<wp:positionH relativeFrom="column"><wp:posOffset>0</wp:posOffset></wp:positionH><wp:positionV relativeFrom="paragraph"><wp:posOffset>0</wp:posOffset></wp:positionV>'
               '<wp:extent cx="3000000" cy="600000"/><wp:wrapSquare wrapText="bothSides"/><wp:docPr id="1" name="TextBox 1"/>'
               '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape"><wps:wsp><wps:spPr>'
               '<a:xfrm><a:off x="0" y="0"/><a:ext cx="3000000" cy="600000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></wps:spPr>'
               f'<wps:txbx><w:txbxContent><w:p>{run("注意：ガラス扉は現地調査が必要です")}</w:p></w:txbxContent></wps:txbx><wps:bodyPr/></wps:wsp>'
               '</a:graphicData></a:graphic></wp:anchor></w:drawing></mc:Choice><mc:Fallback><w:pict><v:shape style="width:236pt;height:47pt">'
               f'<v:textbox><w:txbxContent><w:p>{run("注意：ガラス扉は現地調査が必要です")}</w:p></w:txbxContent></v:textbox></v:shape></w:pict>'
               '</mc:Fallback></mc:AlternateContent></w:r>')
        body_xml(d, para(box))

    @case("d08_form_controls.docx", {"must": [["申込者", "para"], ["株式会社ABC", "form field value"],
                                              ["☒", "checkbox (checked)"], ["LAN配線あり", "para"], ["☐", "checkbox (unchecked)"],
                                              ["夜間作業", "para"], ["Aプラン", "dropdown value"]]})
    def _(d):
        sdt_text = ('<w:sdt><w:sdtPr><w:alias w:val="会社名"/><w:tag w:val="company"/></w:sdtPr><w:sdtContent>'
                    + run("株式会社ABC") + "</w:sdtContent></w:sdt>")
        body_xml(d, para(run("申込者：") + sdt_text))
        for mark, val, label in (("☒", "1", "LAN配線あり"), ("☐", "0", "夜間作業")):
            body_xml(d, para(f'<w:sdt><w:sdtPr><w14:checkbox><w14:checked w14:val="{val}"/></w14:checkbox></w:sdtPr>'
                             f'<w:sdtContent>{run(mark, "<w:rFonts w:ascii=\"MS Gothic\" w:eastAsia=\"MS Gothic\" w:hAnsi=\"MS Gothic\"/>")}</w:sdtContent></w:sdt>'
                             + run(" " + label)))
        body_xml(d, f'<w:sdt><w:sdtPr><w:alias w:val="プラン"/><w:dropDownList><w:listItem w:displayText="Aプラン" w:value="A"/>'
                    f'<w:listItem w:displayText="Bプラン" w:value="B"/></w:dropDownList></w:sdtPr><w:sdtContent>{para(run("Aプラン"))}</w:sdtContent></w:sdt>')

    @case("d09_hidden_struck.docx", {"must": [["標準価格", "para"], ["228,000円", "para"]],
                                     "marked": [["268,000円", "struck"], ["社内メモ：原価118,000円", "hidden"]]})
    def _(d):
        body_xml(d, para(run("標準価格 ") + run("268,000円", "<w:strike/>") + run(" 228,000円", '<w:color w:val="FF0000"/>')))
        body_xml(d, para(run("社内メモ：原価118,000円", "<w:vanish/>")))

    @case("d10_fields_links.docx", {"must": [["詳細は", "para"], ["製品ページ", "hyperlink text"], ["発行日：2026年10月15日", "field result"],
                                             ["税込価格\t294,800円", "tab kept"], ["1行目", "para"], ["2行目", "line break"], ["✓", "symbol"]]})
    def _(d):
        rel = d.part.relate_to("https://example.jp/fg700", RT.HYPERLINK, is_external=True)
        body_xml(d, para(run("詳細は") + f'<w:hyperlink r:id="{rel}">{run("製品ページ")}</w:hyperlink>' + run("を参照")))
        body_xml(d, para(run("発行日：") + '<w:fldSimple w:instr=" DATE \\@ &quot;yyyy年M月d日&quot; ">' + run("2026年10月15日") + "</w:fldSimple>"))
        body_xml(d, para(run("税込価格") + "<w:r><w:tab/></w:r>" + run("294,800円")))
        body_xml(d, para(run("1行目") + "<w:r><w:br/></w:r>" + run("2行目")))
        body_xml(d, para(run("確認済み ") + '<w:r><w:sym w:font="Wingdings" w:char="F0FC"/></w:r>'))

    @case("d11_image_alt.docx", {"must": [["図1 構成図", "para"], ["東京本社と大阪支社をVPNで接続した構成図", "image alt text"]]})
    def _(d):
        from PIL import Image
        img = Path("/tmp") / "aab_docx_img.png"
        Image.new("RGB", (200, 80), (230, 230, 250)).save(img)
        d.add_picture(str(img))
        d.inline_shapes[0]._inline.docPr.set("descr", "東京本社と大阪支社をVPNで接続した構成図")
        img.unlink()
        d.add_paragraph("図1 構成図")

    @case("d12_ruby_math.docx", {"must": [["顔認証", "ruby base"], ["かおにんしょう", "ruby reading"], ["金額", "math"], ["単価", "math"], ["数量", "math"]]})
    def _(d):
        body_xml(d, para('<w:r><w:ruby><w:rubyPr><w:rubyAlign w:val="center"/><w:hps w:val="10"/><w:hpsRaise w:val="18"/><w:hpsBaseText w:val="21"/><w:lid w:val="ja-JP"/></w:rubyPr>'
                         f'<w:rt>{run("かおにんしょう")}</w:rt><w:rubyBase>{run("顔認証")}</w:rubyBase></w:ruby></w:r>' + run("システム")))
        body_xml(d, para('<m:oMath><m:r><m:t>金額</m:t></m:r><m:r><m:t>=</m:t></m:r><m:r><m:t>単価</m:t></m:r><m:r><m:t>×</m:t></m:r><m:r><m:t>数量</m:t></m:r></m:oMath>'))

    @case("d13_long_60pages.docx", {"must": [["第60章", "heading"], ["この章の最後の行です。60", "para"]]})
    def _(d):
        for i in range(1, 61):
            d.add_heading(f"第{i}章", 1)
            for k in range(30):
                d.add_paragraph(f"第{i}章の説明文です。行{k + 1}。顔認証端末の設置条件と注意事項を記載します。")
            d.add_paragraph(f"この章の最後の行です。{i}")
            d.add_page_break()

    return out


def main(out: Path) -> None:
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    expected = {}
    for name, build, expect in cases():
        d = Document()
        st = d.styles["Normal"].font
        st.name, st.size = "Yu Gothic", Pt(10.5)
        build(d)
        d.save(out / name)
        expected[name] = expect
    (out / "expected.json").write_text(json.dumps(expected, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(expected), "docx →", out)


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "data/input_ladder/docx"))
