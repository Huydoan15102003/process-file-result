"""Demo folder of the fake Excel set: a few files to open and show, and a check that the whole set covers the feature
list of the plan (D1) and that the demo folder shows at least one file for every feature.

Reads only the dev set (data/excel_fake/**: workbooks, their answer .json and index.json); never the holdout.
Writes <out>/<group>/<files> (copies, with each file's answer .json) and <out>/COVERAGE_CHECK.md.

Usage: .venv/bin/python -m bench.make_excel_fake_demo [out folder] [--check-only]
Exit code 1 when a feature has no file in the set (the table says which).
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT = Path("data/excel_fake")
SUBSETS = ["core", "d2_basic", "d3_complex", "d4_formula", "formats"]
DEFAULT_OUT = Path.home() / "Downloads" / "excel_demo_samples"

# folder -> [(subset, file, why it is here)]
DEMO = {
    "1_van_ban_kien_thuc": [
        ("core", "A1_社内FAQ.xlsx", "mức 1: bảng chuẩn, chữ dài, xuống dòng trong ô"),
        ("core", "A4_経費精算規程.xlsx", "mức 4: 方眼紙, text box, ảnh có chữ, phần ngoài vùng in"),
    ],
    "2_du_lieu_co_cau_truc_va_kieu_du_lieu": [
        ("core", "B2_顧客リスト.xlsx", "ngày 和暦, số hiện 00101, chữ dạng số, cột ẩn, header ở dòng 4"),
        ("core", "B4_アパレル在庫表.xlsx", "Excel Table, ô lỗi #N/A, 2 bảng cạnh nhau, data validation"),
        ("d2_basic", "A2_ホテル館内案内.xlsx", "giờ h:mm, giờ gõ dạng chữ, giờ qua nửa đêm"),
        ("d2_basic", "D4_マンション管理費按分.xlsx", "sheet very hidden, sheet bị khoá, 2 bảng cạnh nhau"),
        ("d2_basic", "D3_車検整備見積.xlsx", "▲ số âm, ▲ gõ dạng chữ (SUM bỏ qua)"),
    ],
    "3_bao_gia_nhieu_bang_o_gop": [
        ("core", "C3_造園工事見積書.xlsx", "ô gộp, 2 bảng xếp chồng, tiểu kế, giảm giá âm"),
        ("core", "C4_空調保守見積書_方眼紙.xlsx", "方眼紙, 2 bảng cạnh nhau cùng dòng, text box, logo"),
        ("d3_complex", "C6_厨房機器リース_御見積書.xlsx", "306 vùng gộp, 4 bảng dùng chung dòng, 2 bảng ngoài vùng in"),
        ("d3_complex", "C7_展示会ブース施工_御見積書.xlsx", "5 bảng xếp chồng, mỗi bảng chia cột khác nhau, header 2 tầng"),
        ("d3_complex", "C3_動物病院_診療明細書.xlsx", "tổng cũ bị che dưới ô gộp (Excel hiện 1 số, file có 2 số)"),
    ],
    "4_hon_hop": [
        ("core", "D4_家具製作見積ルールブック.xlsx", "5 loại nội dung trong 1 sheet, công thức mảng"),
        ("core", "D2_配送料ルール.xlsx", "bảng ma trận, header là khoảng giá trị, INDEX/MATCH"),
    ],
    "5_doi_tuong_va_dinh_dang_mang_nghia": [
        ("d3_complex", "A4_ホテル客室清掃マニュアル.xlsx", "nội dung chỉ có trong shape, ảnh trong ô, nhóm dòng thu gọn"),
        ("d3_complex", "D4_外来予約枠ルール.xlsx", "threaded comment, định dạng có điều kiện, header 3 cấp"),
        ("d3_complex", "B4_生徒名簿_部活動.xlsx", "furigana, gạch ngang = dòng đã huỷ, 2 bảng sát nhau"),
        ("d3_complex", "D3_農産物出荷実績_ピボット.xlsx", "pivot, outline thu gọn (cộng cột ra gấp 3)"),
    ],
    "6_cong_thuc_va_quan_he": [
        ("d4_formula", "C4_工事原価管理表_東町公民館.xlsx", "tham chiếu vòng, giá trị lưu cũ, INDIRECT, chuỗi nhiều tầng"),
        ("d4_formula", "A2_低圧電力需給約款_料金編.xlsx", "liên kết ngoài (file nguồn vắng mặt), TODAY()"),
        ("d4_formula", "B4_保険契約台帳_集計.xlsx", "mảng động UNIQUE / FILTER, LET, giá trị lưu cũ"),
        ("d4_formula", "B3_電力使用量_上期集計.xlsx", "tham chiếu 3-D, INDIRECT theo tên sheet ở ô, tên trùng nhau"),
        ("d4_formula", "D1_部門別予算実績_2026年度上期.xlsx", "tổng gõ tay lệch với cộng dòng, quan hệ chỉ qua nhãn"),
    ],
    "7_dinh_dang_file_khac": [
        ("formats", "C4_空調保守見積書_方眼紙.xls", ".xls của file 方眼紙"),
        ("formats", "D2_配送料ルール.xlsm", ".xlsm có VBA"),
        ("formats", "C4_空調保守見積書_方眼紙_lo-roundtrip.xlsx", ".xlsx do LibreOffice lưu lại (không phải Excel)"),
    ],
}
# PDF side: (path under data/excel_fake/pdf, why)
DEMO_PDF = [
    ("core/C4_空調保守見積書_方眼紙.pdf", "PDF có lớp chữ xuất từ Excel"),
    ("core/C4_空調保守見積書_方眼紙.scan_light.pdf", "scan nhẹ (300 DPI)"),
    ("core/C4_空調保守見積書_方眼紙.scan_heavy.pdf", "scan nặng (nghiêng, nhiễu, nếp gấp)"),
    ("d9_classify/d9_09_mixed_native_scan.pdf", "D9: PDF trộn trang có lớp chữ và trang scan"),
    ("d9_classify/d9_13_edge_rotated.pdf", "D9: trang xoay"),
]


# ---- facts of one workbook ----------------------------------------------------------------------------------------

def workbook_facts(subset: str, name: str, idx_features: list[str]) -> set[str]:
    base = ROOT / subset / name
    js = base.with_suffix(".json") if (ROOT / subset / name).suffix == ".xlsx" else Path(str(base) + ".json")
    if not js.exists():
        js = Path(str(base) + ".json")
    exp = json.loads(js.read_text(encoding="utf-8"))
    t: set[str] = set()
    sheets = exp.get("sheets", [])
    text = " | ".join(idx_features)
    if len(sheets) > 1:
        t.add("multi_sheet")
    if exp.get("named_ranges"):
        t.add("named_range")
    if exp.get("relations"):
        t.add("relations")
    merged_total = 0
    for s in sheets:
        if s.get("state") == "hidden":
            t.add("sheet_hidden")
        if s.get("state") in ("veryHidden", "very_hidden"):
            t.add("sheet_very_hidden")
        for key, tag in (("hidden_rows", "hidden_rows"), ("hidden_cols", "hidden_cols"), ("print_area", "print_area"),
                         ("merged", "merged"), ("images", "images"), ("textboxes", "textboxes"), ("comments", "comments"),
                         ("validations", "validations"), ("shapes", "shapes"), ("threaded_comments", "threaded_comments"),
                         ("cell_images", "cell_images"), ("pivots", "pivot"), ("conditional_formats", "cond_format"),
                         ("outline_rows", "outline"), ("outline_cols", "outline"), ("excel_tables", "excel_table")):
            if s.get(key):
                t.add(tag)
        merged_total += len(s.get("merged") or [])
        for c in s["cells"]:
            t.add("type:" + c["type"])
            nf = str(c.get("number_format", ""))
            disp = c.get("display", "")
            if "[$-411]" in nf or "built-in 58" in nf:
                t.add("wareki")
            if "%" in nf:
                t.add("percent")
            if any(m in nf for m in ("¥", "$", "€")):
                t.add("currency")
            if nf == "@" and re.fullmatch(r"[\d-]+", str(c.get("value") or "")):
                t.add("text_number")
            if c["type"] == "number" and disp.startswith("0") and disp != str(c.get("value")) and disp.isdigit():
                t.add("zero_padded")
            if "▲" in disp:
                t.add("triangle_negative")
            if c.get("phonetic"):
                t.add("furigana")
            if c.get("covered_by_merge"):
                t.add("covered_by_merge")
            f = c.get("formula")
            if f:
                t.add("formula")
                if "!" in f:
                    t.add("formula_cross_sheet")
                if re.search(r"INDIRECT|OFFSET", f):
                    t.add("indirect_offset")
                if re.search(r"UNIQUE|FILTER|SORT\(|LET\(|LAMBDA", f):
                    t.add("dynamic_array")
                if re.search(r"TODAY|NOW", f):
                    t.add("volatile")
                if re.search(r"\w+\[[^\]]*\]", f):
                    t.add("structured_ref")
                if c["type"] == "error":
                    t.add("error_from_formula")
            if c["type"] == "formula_no_cached_value" or c.get("value_if_recalculated") is not None:
                t.add("no_or_stale_value")
    if merged_total >= 100:
        t.add("merged_100")
    by_sheet = defaultdict(list)
    for tb in exp.get("tables", []):
        by_sheet[tb["sheet"]].append(tb)
        if tb.get("header_rows", 1) >= 2:
            t.add("header_2plus")
    if any(len(v) >= 2 for v in by_sheet.values()):
        t.add("multi_table")
    for r in exp.get("regions", []):
        if r.get("kind") == "out_of_print_area" or "ngoài vùng in" in (r.get("note") or "") + text:
            t.add("outside_print_area")
    for r in exp.get("relations", []):
        if any(s_.split("!")[0] != r["target"].split("!")[0] for s_ in r["sources"] if "!" in s_):
            t.add("relation_cross_sheet")
    for rx, tag in ((r"cạnh nhau|sát nhau|dùng chung dòng", "side_by_side"), (r"xếp chồng", "stacked_tables"),
                    (r"bản ghi cao 2 dòng", "record_2_rows"), (r"3-D", "ref_3d"), (r"tham chiếu vòng", "circular"),
                    (r"≥3 tầng", "chain_3_levels"), (r"tổng gõ tay lệch|tổng ≠ cộng tiểu kế", "manual_total_mismatch"),
                    (r"sheet bị khoá", "sheet_protected"), (r"lưới cột khác nhau", "different_column_grids")):
        if re.search(rx, text):
            t.add(tag)
    if base.suffix in (".xlsx", ".xlsm") and base.exists():
        with zipfile.ZipFile(base) as z:
            names = z.namelist()
            sx = "".join(z.read(n).decode("utf8", "ignore") for n in names if n.startswith("xl/worksheets/sheet"))
            wbx = z.read("xl/workbook.xml").decode("utf8", "ignore")
            if 't="array"' in sx:
                t.add("array_formula")
            if any(re.fullmatch(r"xl/externalLinks/externalLink\d+\.xml", n) for n in names):
                t.add("external_link")
            if "<sheetProtection" in sx:
                t.add("sheet_protected")
            if 'calcMode="manual"' in wbx:
                t.add("calc_manual")
    return t


# (group, label, tag)
CHECKLIST = [
    ("Kiểu dữ liệu", "Ngày 和暦", "wareki"), ("Kiểu dữ liệu", "Bool", "type:bool"),
    ("Kiểu dữ liệu", "Ô lỗi (#N/A, #DIV/0!…)", "type:error"), ("Kiểu dữ liệu", "Phần trăm", "percent"),
    ("Kiểu dữ liệu", "Tiền tệ", "currency"), ("Kiểu dữ liệu", "Số hiện có số 0 ở đầu (00101)", "zero_padded"),
    ("Kiểu dữ liệu", "Chuỗi dạng số (mã, số điện thoại)", "text_number"),
    ("Kiểu dữ liệu", "Giờ, thời lượng", "type:time"), ("Kiểu dữ liệu", "Số âm ▲", "triangle_negative"),
    ("Cấu trúc sheet", "Nhiều sheet", "multi_sheet"), ("Cấu trúc sheet", "Sheet ẩn", "sheet_hidden"),
    ("Cấu trúc sheet", "Sheet very hidden", "sheet_very_hidden"), ("Cấu trúc sheet", "Sheet bị khoá", "sheet_protected"),
    ("Cấu trúc sheet", "Dòng ẩn", "hidden_rows"), ("Cấu trúc sheet", "Cột ẩn", "hidden_cols"),
    ("Cấu trúc sheet", "Vùng in", "print_area"), ("Cấu trúc sheet", "Dữ liệu ngoài vùng in", "outside_print_area"),
    ("Bố cục", "Ô gộp", "merged"), ("Bố cục", "Ô gộp dày (≥100 vùng, 方眼紙)", "merged_100"),
    ("Bố cục", "Giá trị bị che dưới ô gộp", "covered_by_merge"), ("Bố cục", "Nhiều bảng trong 1 sheet", "multi_table"),
    ("Bố cục", "Bảng cạnh nhau / dùng chung dòng", "side_by_side"), ("Bố cục", "Bảng xếp chồng", "stacked_tables"),
    ("Bố cục", "Mỗi bảng chia cột khác nhau", "different_column_grids"), ("Bố cục", "Bản ghi cao 2 dòng", "record_2_rows"),
    ("Bố cục", "Header từ 2 tầng", "header_2plus"),
    ("Đối tượng", "Ảnh", "images"), ("Đối tượng", "Text box", "textboxes"), ("Đối tượng", "Shape", "shapes"),
    ("Đối tượng", "Ảnh trong ô", "cell_images"), ("Đối tượng", "Comment", "comments"),
    ("Đối tượng", "Threaded comment", "threaded_comments"), ("Đối tượng", "Data validation", "validations"),
    ("Đối tượng", "Furigana", "furigana"), ("Đối tượng", "Pivot", "pivot"), ("Đối tượng", "Nhóm dòng (outline)", "outline"),
    ("Đối tượng", "Định dạng có điều kiện", "cond_format"), ("Đối tượng", "Excel Table", "excel_table"),
    ("Công thức", "Công thức cùng sheet", "formula"), ("Công thức", "Công thức khác sheet", "formula_cross_sheet"),
    ("Công thức", "Named range", "named_range"), ("Công thức", "Công thức mảng", "array_formula"),
    ("Công thức", "Mảng động (spill)", "dynamic_array"), ("Công thức", "Liên kết ngoài", "external_link"),
    ("Công thức", "Ô lỗi do công thức", "error_from_formula"),
    ("Công thức", "Không lưu kết quả / giá trị lưu cũ", "no_or_stale_value"),
    ("Công thức", "Chế độ tính thủ công", "calc_manual"), ("Công thức", "INDIRECT / OFFSET", "indirect_offset"),
    ("Công thức", "Structured reference", "structured_ref"), ("Công thức", "TODAY / NOW", "volatile"),
    ("Công thức", "Tham chiếu 3-D", "ref_3d"), ("Công thức", "Tham chiếu vòng", "circular"),
    ("Quan hệ", "Có quan hệ ô tổng ← thành phần", "relations"), ("Quan hệ", "Quan hệ sang sheet khác", "relation_cross_sheet"),
    ("Quan hệ", "Chuỗi phụ thuộc ≥ 3 tầng", "chain_3_levels"), ("Quan hệ", "Tổng gõ tay lệch với cộng dòng", "manual_total_mismatch"),
]
FORMAT_CHECK = [("xls", "xls (BIFF8"), ("xlsm", "xlsm"), ("xlsx do LibreOffice lưu lại", "LibreOffice lưu lại")]


def collect() -> tuple[dict[tuple[str, str], set[str]], dict[str, set[str]]]:
    facts, fmts = {}, defaultdict(set)
    for sub in SUBSETS:
        idx = json.loads((ROOT / sub / "index.json").read_text(encoding="utf-8"))
        for r in idx["files"]:
            facts[(sub, r["file"])] = workbook_facts(sub, r["file"], r.get("features") or [])
            if sub == "formats":
                for label, key in FORMAT_CHECK:
                    if key in r.get("format", ""):
                        fmts[label].add(r["file"])
    return facts, fmts


def report(facts, fmts, demo_files: set[tuple[str, str]]) -> tuple[list[str], list[str]]:
    lines = ["# Kiểm tra độ phủ so với danh sách tính năng của kế hoạch (D1)", "",
             "Sinh bằng `bench/make_excel_fake_demo.py` từ đáp án và `index.json` của bộ dev. "
             "'Bộ dev' đếm file trong core, d2_basic, d3_complex, d4_formula (không đếm bản `formats` để khỏi đếm trùng). "
             "'Folder demo' là các file trong folder này có tính năng đó (không đếm bản `formats`). "
             "Cột 'Mỏng' đánh dấu tính năng chỉ có 1–2 file trong cả bộ dev.", "",
             "| Nhóm | Tính năng | Bộ dev (số file) | Folder demo (số file) | Mỏng? | File demo |", "|---|---|---|---|---|---|"]
    missing_set, missing_demo = [], []
    base = {k: v for k, v in facts.items() if k[0] != "formats"}
    for group, label, tag in CHECKLIST:
        in_set = [k for k, v in base.items() if tag in v]
        in_demo = [k for k in demo_files if tag in facts[k] and k[0] != "formats"]
        if not in_set:
            missing_set.append(label)
        if in_set and not in_demo:
            missing_demo.append(label)
        names = ", ".join(sorted(f"{k[0]}/{k[1].removesuffix('.xlsx')}"[:34] for k in in_demo)[:2]) if in_demo else "—"
        thin = "chỉ 1 file" if len(in_set) == 1 else ("2 file" if len(in_set) == 2 else "")
        lines.append(f"| {group} | {label} | {len(in_set)} | {len(in_demo)} | {thin} | {names} |")
    lines += ["", "## Định dạng file", "", "| Định dạng | Số file | Folder demo |", "|---|---|---|"]
    for label, files in fmts.items():
        d = [f for f in files if ("formats", f) in demo_files]
        lines.append(f"| {label} | {len(files)} | {len(d)} |")
        if not files:
            missing_set.append(label)
    pdf = json.loads((ROOT / "pdf" / "index.json").read_text(encoding="utf-8"))
    t = pdf["totals"]
    lines += ["", "## PDF và scan", "",
              f"- PDF có lớp chữ: {t['native_pdfs']} ({t['native_pages']} trang); scan: {t['scan_pdfs']} ({', '.join(pdf['severities'])}); "
              f"bộ ba Excel / PDF / scan: {len(pdf['triplets'])}.",
              f"- D9: {t['d9_pdfs']} PDF, {t['d9_pages']} trang; loại trang: " +
              ", ".join(f"{k} {v}" for k, v in t["d9_page_kinds"].items()) + "."]
    return lines, missing_set + [f"(demo) {m}" for m in missing_demo]


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else DEFAULT_OUT
    facts, fmts = collect()
    demo_files = {(sub, f) for files in DEMO.values() for sub, f, _ in files if (sub, f) in facts}
    unknown = [(sub, f) for files in DEMO.values() for sub, f, _ in files if (sub, f) not in facts and not f.endswith((".xls", ".xlsm"))]
    lines, problems = report(facts, fmts, demo_files)
    if unknown:
        problems += [f"file demo không có trong index: {u}" for u in unknown]
    if "--check-only" not in args:
        shutil.rmtree(out, ignore_errors=True)
        readme = ["# Folder demo: các file đại diện", "", "Mỗi file có đáp án `.json` cùng tên. Tất cả là dữ liệu dev (giả, tự tạo).", ""]
        for folder, files in DEMO.items():
            (out / folder).mkdir(parents=True, exist_ok=True)
            readme += [f"## {folder}", ""]
            for sub, f, why in files:
                src = ROOT / sub / f
                shutil.copy(src, out / folder / f)
                js = src.with_suffix(".json") if src.suffix == ".xlsx" else Path(str(src) + ".json")
                if not js.exists():
                    js = Path(str(src) + ".json")
                shutil.copy(js, out / folder / js.name)
                readme.append(f"- `{f}` ({sub}): {why}")
            readme.append("")
        (out / "8_pdf_va_scan").mkdir(parents=True, exist_ok=True)
        readme += ["## 8_pdf_va_scan", ""]
        for rel, why in DEMO_PDF:
            src = ROOT / "pdf" / rel
            shutil.copy(src, out / "8_pdf_va_scan" / src.name)
            shutil.copy(Path(str(src) + ".json") if Path(str(src) + ".json").exists() else src.with_suffix(".labels.json"),
                        out / "8_pdf_va_scan" / (src.name + ".json"))
            readme.append(f"- `{src.name}`: {why}")
        (out / "README.md").write_text("\n".join(readme) + "\n", encoding="utf-8")
        (out / "COVERAGE_CHECK.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"{sum(len(v) for v in DEMO.values())} workbooks + {len(DEMO_PDF)} PDF -> {out}")
    print("\n".join(lines[:4] + [l for l in lines if l.startswith("| ") and ("| 0 |" in l)]))
    if problems:
        print("THIẾU:", "; ".join(problems))
        sys.exit(1)
    print("check: mọi tính năng trong danh sách có ít nhất 1 file ở bộ dev và 1 file ở folder demo")


if __name__ == "__main__":
    main(sys.argv[1:])
