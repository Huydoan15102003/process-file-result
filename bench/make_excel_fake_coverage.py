"""Coverage of the fake test set against the extraction plan (D1-D10): which files serve which day, how the dev
Excel files spread over content group x difficulty level, what the PDF side holds, and what could not be made.

Reads only the index.json files the generators write (data/excel_fake/**/index.json) and lists the holdout folder by
file name (never its answer key). Writes data/excel_fake/COVERAGE.md.

Usage: .venv/bin/python -m bench.make_excel_fake_coverage
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

ROOT = Path("data/excel_fake")
HOLDOUT = Path("data/holdout_excel")
SUBSETS = [("core", ROOT / "core"), ("d2_basic", ROOT / "d2_basic"), ("d3_complex", ROOT / "d3_complex"),
           ("d4_formula", ROOT / "d4_formula"), ("formats", ROOT / "formats"), ("d2_traps", ROOT / "d2_traps")]
GROUPS = ["Knowledge/Text", "Structured", "Semi-structured", "Mixed"]
DAYS = {"D2": "Excel cơ bản: giá trị, kiểu dữ liệu, sheet", "D3": "Excel phức tạp: ô gộp, nhiều bảng, header nhiều cấp, đối tượng",
        "D4": "Công thức: công thức gốc, giá trị lưu, tính lại, tham chiếu", "D5": "Quan hệ giữa ô, bảng, sheet"}
# Things no generator here could make; each needs real Excel (collected from the subset reports)
NEEDS_EXCEL = ["File .xlsb (LibreOffice chỉ đọc, không ghi được)",
               "File do chính Excel lưu ra (calcChain, shared formula, style, định dạng 58 như Excel ghi)",
               "Pivot đúng kiểu Excel tiếng Nhật (bộ hiện có do LibreOffice tạo: 'Sum - …' thay vì '合計 / …')",
               "Kiểm LAMBDA khi tính lại (LibreOffice: Err:509), lỗi #SPILL!, toán tử A6#",
               "Kiểm giá trị sau khi cập nhật liên kết ngoài (LibreOffice headless không mở file nguồn)",
               "Xác nhận shape, threaded comment, furigana, ảnh trong ô hiển thị đúng trên Excel (tạo bằng sửa XML)",
               "Macro .xlsm chạy thật"]


def core_days(row: dict, exp: dict) -> list[str]:
    """The main set has no plan_days: level 1-2 → D2, 3-4 → D3; D4 when it has formulas; D5 when a relation
    crosses sheets or totals chain (a relation's target is another relation's source)."""
    days = ["D2"] if row["level"] <= 2 else ["D3"]
    if row.get("formulas"):
        days.append("D4")
    rels = exp.get("relations", [])
    targets = {r["target"] for r in rels}
    cross = any(s.split("!")[0] != r["target"].split("!")[0] for r in rels for s in r["sources"] if "!" in s)
    chain = any(s in targets for r in rels for s in r["sources"])
    if cross or chain:
        days.append("D5")
    return days


def load() -> list[dict]:
    rows = []
    for name, folder in SUBSETS:
        idx = folder / "index.json"
        if not idx.exists():
            continue
        for r in json.loads(idx.read_text(encoding="utf-8"))["files"]:
            days = r.get("plan_days")
            if not days:
                exp = json.loads((folder / Path(r["file"]).with_suffix(".json").name).read_text(encoding="utf-8"))
                days = core_days(r, exp)
            rows.append({"subset": name, "file": r["file"], "group": r.get("group"), "level": r.get("level"),
                         "days": days, "features": r.get("features") or [], "format": r.get("format", "xlsx")})
    return rows


def main() -> None:
    rows = load()
    pdf = json.loads((ROOT / "pdf" / "index.json").read_text(encoding="utf-8")) if (ROOT / "pdf" / "index.json").exists() else None
    out = ["# Độ phủ của bộ test theo kế hoạch (D1–D10)", "",
           "Sinh bằng `bench/make_excel_fake_coverage.py` từ các `index.json`. Mọi file trong `data/excel_fake/` là **dev** "
           "(agent phát triển tạo); số đo cuối dùng bộ holdout `data/holdout_excel/` (agent mù tạo, đáp án ở "
           "`data/_answer_key/excel_holdout/`, nhóm phát triển không mở).", ""]

    out += ["## Tổng quan", "", "| Bộ | Thư mục | Số file | Dùng cho |", "|---|---|---|---|"]
    for name, folder in SUBSETS:
        n = sum(1 for r in rows if r["subset"] == name)
        days = sorted({d for r in rows if r["subset"] == name for d in r["days"]})
        out.append(f"| {name} | `{folder}` | {n} | {', '.join(days)} |")
    if pdf:
        t = pdf["totals"]
        out.append(f"| pdf | `{ROOT / 'pdf'}` | {t['native_pdfs']} PDF + {t['scan_pdfs']} scan + {t['d9_pdfs']} D9 | D6, D7, D8, D9 |")
    hold = sorted(p.name for p in HOLDOUT.glob("*.xls*")) if HOLDOUT.exists() else []
    if hold:
        out.append(f"| holdout | `{HOLDOUT}` | {len(hold)} workbook + {len(list((HOLDOUT / 'pdf').glob('*.pdf')))} PDF + "
                   f"{len(list((HOLDOUT / 'scan').glob('*.pdf')))} scan | số đo cuối (chạy 1 lần) |")
    out.append("")

    out += ["## Nhóm nội dung × mức khó (Excel dev, không tính `formats`)", "",
            "| Nhóm | Mức 1 | Mức 2 | Mức 3 | Mức 4 | Tổng |", "|---|---|---|---|---|---|"]
    for g in GROUPS:
        cnt = [sum(1 for r in rows if r["subset"] != "formats" and r["group"] == g and r["level"] == lv) for lv in (1, 2, 3, 4)]
        out.append(f"| {g} | " + " | ".join(map(str, cnt)) + f" | {sum(cnt)} |")
    out.append("")

    out += ["## D1: bộ dữ liệu và đáp án", "",
            "- Mỗi workbook có `<file>.json` cùng thư mục: giá trị, kiểu, chữ hiển thị, công thức, tham chiếu, cấu trúc, "
            "bảng / vùng phải tìm thấy và nơi đưa (DB / RAG / Rules / JSON), quan hệ.",
            "- Đáp án được ghi cùng lúc với file và kiểm bằng LibreOffice tính lại (`--check` của từng script).", ""]
    for day, title in DAYS.items():
        sel = [r for r in rows if day in r["days"]]
        out += [f"## {day}: {title} ({len(sel)} file)", "", "| Bộ | File | Nhóm | Mức | Định dạng |", "|---|---|---|---|---|"]
        for r in sorted(sel, key=lambda r: (r["subset"], r["file"])):
            out.append(f"| {r['subset']} | `{r['file']}` | {r['group']} | {r['level']} | {r['format']} |")
        feats = defaultdict(int)
        for r in sel:
            for f in r["features"]:
                feats[f] += 1
        out += ["", f"Tính năng có trong các file {day} (số file): " +
                "; ".join(f"{f} ({n})" for f, n in sorted(feats.items(), key=lambda x: -x[1])), ""]
    if pdf:
        t = pdf["totals"]
        out += ["## D6: PDF có lớp chữ", "",
                f"- {t['native_pdfs']} PDF xuất bằng LibreOffice ({t['native_pages']} trang), mỗi file có `<file>.pdf.json`: "
                "chữ phải có và `absent_in_pdf` (thứ workbook có nhưng PDF không có, theo lý do).", "",
                "## D7: PDF scan (giả lập)", "",
                f"- {t['scan_pdfs']} file, 3 mức: {', '.join(pdf['severities'])}. Tham số và seed cố định.",
                "- File nên in và scan thật: " + ", ".join(f"`{r['xlsx']}`" for r in pdf.get("recommended_real_scan", [])), "",
                "## D8: bộ ba Excel / PDF / scan", "",
                f"- {len(pdf['triplets'])} bộ ba trong `pdf/index.json` (`triplets`), mỗi bộ có đường dẫn và đáp án.", "",
                "## D9: phân loại PDF", "",
                f"- {t['d9_pdfs']} PDF, {t['d9_pages']} trang, nhãn từng trang ở `*.labels.json`. Loại trang: " +
                ", ".join(f"{k} {v}" for k, v in t["d9_page_kinds"].items()), "",
                "Bỏ qua khi làm PDF: " + "; ".join(f"`{s.get('file', s)}` ({s.get('reason', '')})" if isinstance(s, dict) else str(s)
                                                   for s in pdf.get("skipped", [])), ""]
    out += ["## D10", "", "- Không cần dữ liệu riêng: dùng kết quả D2–D9.", "",
            "## Chưa có, cần Excel thật (Windows)", ""] + [f"- {x}" for x in NEEDS_EXCEL] + [""]
    (ROOT / "COVERAGE.md").write_text("\n".join(out), encoding="utf-8")
    print(f"{len(rows)} workbook rows -> {ROOT / 'COVERAGE.md'}")


if __name__ == "__main__":
    main()
