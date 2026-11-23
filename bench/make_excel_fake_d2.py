"""Fake Excel files for Phase 1 / D2 of the extraction plan: basic values, types and sheet structure.

Same recorder as bench/make_excel_fake.py (imported, not changed): every cell is written with xlsxwriter and
recorded at the same time in <file>.json (value, type, text Excel shows, number format, formula, refs, ...).
This module adds what D2 needs and the base recorder lacks:
- time, date-time and duration ([h]:mm) cells, and their display (show2);
- more number formats: (1,000), ▲1,000, scientific, 0.00%, USD / EUR, "0" for 13–16 digit numbers, 0.00 / 0.000;
- Japanese era dates around the 平成 → 令和 change, including the 元年 (gannen) format;
- very hidden sheets, protected sheets, workbook structure protection (passwords are set here and recorded);
- explicit empty cells and empty strings, "used range" (cells formatted far below the data);
- a large Structured file (50,000 rows x 12 columns) whose JSON keeps sampled cells plus checksums.

Every file gets `plan_days` (the plan day(s) it serves). Output: data/excel_fake/d2_basic/.
Data made by the development agent, so the whole set is dev (data/_usage.md). Industries are made up.

Usage: .venv/bin/python -m bench.make_excel_fake_d2 [data/excel_fake/d2_basic] [--check]
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import re
import shutil
import sys
import tempfile
import zipfile
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

import openpyxl
from xlsxwriter.utility import _datetime_to_excel_datetime as datetime_to_excel_datetime, xl_cell_to_rowcol, xl_rowcol_to_cell

from bench.make_excel_fake import (BOLD, BOX, DATE, DEC1, HDR, INT, LEVELS, PCT1, ROUTES, WAREKI, WRAP, Book,
                                   Sheet, check, jval, kind, show, shown_recalculated)

OUT = Path("data/excel_fake/d2_basic")

# ---- formats added for D2 (display rule for each in show2) --------------------------------------------------------
TIME = "h:mm"
TIME0 = "hh:mm"
TIMES = "h:mm:ss"
DTM = "yyyy/mm/dd hh:mm"
DUR = "[h]:mm"
ISO = "yyyy-mm-dd"
GANNEN = '[$-ja-JP-x-gannen]ggge"年"m"月"d"日"'  # Excel shows 令和元年 (first year as 元); WAREKI shows 令和1年
WAREKI_S = '[$-411]ge.m.d'  # R1.5.1 / H31.4.30
ACC = "#,##0;(#,##0)"  # negative in parentheses (accounting style, without the _) padding)
TRI = '#,##0;"▲"#,##0'  # Japanese negative mark
TRIY = '"¥"#,##0;"▲¥"#,##0'
SCI = "0.00E+00"
PCT2 = "0.00%"
USD = '"$"#,##0.00'
USDN = '"$"#,##0.00;("$"#,##0.00)'
EUR = '"€"#,##0.00'
NUM0 = "0"
DEC2 = "0.00"
DEC3 = "0.000"

TIME_LIKE = {TIME: "time", TIME0: "time", TIMES: "time", DTM: "datetime", DUR: "duration"}
EPOCH = dt.datetime(1899, 12, 30)


def as_serial(v) -> float:
    """The number Excel stores for a date / time / duration (same conversion xlsxwriter uses)."""
    if isinstance(v, (dt.date, dt.time, dt.timedelta)):
        return datetime_to_excel_datetime(v, False, True)
    return float(v)


def era(d: dt.date, gannen: bool, short: bool = False) -> tuple[str, str]:
    if d >= dt.date(2019, 5, 1):
        name, y = "令和", d.year - 2018
    elif d >= dt.date(1989, 1, 8):
        name, y = "平成", d.year - 1988
    else:
        raise ValueError(f"era not needed here: {d}")
    if short:
        return {"令和": "R", "平成": "H"}[name], str(y)
    return name, "元" if gannen and y == 1 else str(y)


def _sci(v) -> str:
    d = Decimal(repr(v)) if isinstance(v, float) else Decimal(v)
    if d == 0:
        return "0.00E+00"
    e = d.adjusted()
    m = d.scaleb(-e).quantize(Decimal("0.01"), ROUND_HALF_UP)
    if abs(m) >= 10:
        m, e = (m / 10).quantize(Decimal("0.01"), ROUND_HALF_UP), e + 1
    return f"{m}E{'+' if e >= 0 else '-'}{abs(e):02d}"


def show2(v, nf) -> str:
    """The text Excel (ja-JP) shows for v under nf: the formats added here, else the base show()."""
    if v is None:
        return ""
    if isinstance(v, (bool, str)):
        return show(v, nf)
    if nf in TIME_LIKE:
        secs = int((Decimal(repr(as_serial(v))) * 86400).quantize(1, ROUND_HALF_UP))
        if nf == DTM:
            return (EPOCH + dt.timedelta(seconds=secs)).strftime("%Y/%m/%d %H:%M")
        if nf == DUR:
            return f"{secs // 3600}:{secs % 3600 // 60:02d}"
        secs %= 86400
        h, m, s = secs // 3600, secs % 3600 // 60, secs % 60
        return {TIME: f"{h}:{m:02d}", TIME0: f"{h:02d}:{m:02d}", TIMES: f"{h}:{m:02d}:{s:02d}"}[nf]
    if isinstance(v, dt.date):
        if nf in (GANNEN, WAREKI):
            name, y = era(v, nf == GANNEN)
            return f"{name}{y}年{v.month}月{v.day}日"
        if nf == WAREKI_S:
            name, y = era(v, False, short=True)
            return f"{name}{y}.{v.month}.{v.day}"
        if nf == ISO:
            return v.isoformat()
        return show(v, nf)
    d = Decimal(repr(v)) if isinstance(v, float) else Decimal(v)
    a, neg = abs(d), d < 0
    q = lambda x, p: x.quantize(Decimal(1).scaleb(-p), ROUND_HALF_UP)  # noqa: E731
    if nf is None and isinstance(v, float) and d != d.to_integral():
        return f"{v:.15g}"  # General: 15 significant digits (0.1+0.2 -> 0.3)
    if nf == ACC:
        t = f"{int(q(a, 0)):,}"
        return f"({t})" if neg and q(a, 0) else t
    if nf == TRI:
        t = f"{int(q(a, 0)):,}"
        return "▲" + t if neg and q(a, 0) else t
    if nf == TRIY:
        t = "¥" + f"{int(q(a, 0)):,}"
        return "▲" + t if neg and q(a, 0) else t
    if nf == SCI:
        return _sci(v)
    if nf == PCT2:
        return ("-" if neg else "") + f"{q(a * 100, 2)}%"
    if nf in (USD, USDN, EUR):
        t = ("€" if nf == EUR else "$") + f"{q(a, 2):,.2f}"
        if neg:
            return f"({t})" if nf == USDN else "-" + t
        return t
    if nf == NUM0:
        return ("-" if neg else "") + str(int(q(a, 0)))
    if nf in (DEC2, DEC3):
        return ("-" if neg else "") + str(q(a, 2 if nf == DEC2 else 3))
    return show(v, nf)


def kind2(v, nf) -> str:
    if isinstance(v, (int, float, Decimal, dt.time, dt.timedelta)) and not isinstance(v, bool) and nf in TIME_LIKE:
        return TIME_LIKE[nf]
    if isinstance(v, dt.datetime):
        return "datetime"
    if isinstance(v, (dt.time,)):
        return "time"
    if isinstance(v, dt.timedelta):
        return "duration"
    return kind(v)


def jval2(v, k):
    if k in ("time", "datetime", "duration"):
        secs = int((Decimal(repr(as_serial(v))) * 86400).quantize(1, ROUND_HALF_UP))
        if k == "datetime":
            return (EPOCH + dt.timedelta(seconds=secs)).isoformat()
        if k == "time":
            secs %= 86400
        return f"{secs // 3600:02d}:{secs % 3600 // 60:02d}:{secs % 60:02d}"
    if isinstance(v, float):
        return v
    return jval(v)


def xround(x: float, places: int = 0) -> Decimal:
    """Excel ROUND of a float result; refuses values whose rounding would depend on float noise."""
    d = Decimal(repr(x)).scaleb(places)
    frac = d - d.to_integral_value(ROUND_DOWN)
    if abs(abs(frac) - Decimal("0.5")) < Decimal("1e-6"):
        raise ValueError(f"ROUND too close to .5: {x}")
    return d.quantize(1, ROUND_HALF_UP).scaleb(-places)


def xrounddown(x: float, places: int = 0) -> Decimal:
    d = Decimal(repr(x)).scaleb(places)
    if abs(d - d.to_integral_value(ROUND_HALF_UP)) < Decimal("1e-9") and d != d.to_integral_value():
        raise ValueError(f"ROUNDDOWN too close to an integer: {x}")
    return d.quantize(1, ROUND_DOWN).scaleb(-places)


# ---- recorder extensions ------------------------------------------------------------------------------------------

class Sheet2(Sheet):
    def __init__(self, book, name, hidden=False, very_hidden=False):
        super().__init__(book, name, hidden)
        if very_hidden:
            self.ws.very_hidden()
            self.state = "veryHidden"
        self.protection = None
        self.used_range = None

    def _put(self, addr, value, nf, style, formula=None, cached=True, recalc=None, means=None):
        r, c = xl_cell_to_rowcol(addr)
        f = self.b.fmt(nf, **(style or {}))
        timeish = isinstance(value, (dt.date, dt.time, dt.timedelta))
        if formula is not None:
            if not cached:
                cv = ""
            elif isinstance(value, (str, bool)):
                cv = value
            elif timeish:
                cv = as_serial(value)
            else:
                cv = float(value) if isinstance(value, Decimal) else value
            self.ws.write_formula(r, c, formula, f, cv)
        elif isinstance(value, bool):
            self.ws.write_boolean(r, c, value, f)
        elif isinstance(value, (int, float, Decimal)):
            self.ws.write_number(r, c, value, f)
        elif timeish:
            self.ws.write_datetime(r, c, value, f)
        elif value is None:
            self.ws.write_blank(r, c, None, f)
            rec = {"addr": addr, "type": "empty", "value": None, "display": ""}
            if means:
                rec["means"] = means
            self.cells[(r, c)] = rec
            return rec
        else:
            self.ws.write_string(r, c, value, f)
        k = kind2(value, nf)
        rec = {"addr": addr, "type": k if cached else "formula_no_cached_value",
               "value": jval2(value, k) if cached else None, "display": show2(value, nf) if cached else ""}
        if k in ("date", "time", "datetime", "duration") and cached:
            s = as_serial(value)
            rec["serial"] = int(s) if k == "date" else s
        if nf is not None:
            rec["number_format"] = nf if isinstance(nf, str) else f"built-in {nf}"
        if formula is not None:
            rec["formula"] = formula
            rec["refs"] = self._refs(formula)
            if not cached:
                rec["value_if_recalculated"] = jval2(recalc, k)
                rec["display_if_recalculated"] = show2(recalc, nf)
        if means:
            rec["means"] = means
        self.cells[(r, c)] = rec
        return rec

    def v(self, addr, value, nf=None, means=None, **style):
        return self._put(addr, value, nf, style, means=means)

    def blank(self, addr, means=None, **style):
        """An explicit empty cell (recorded as type 'empty'), formatted if a style is given."""
        return self._put(addr, None, None, style, means=means)

    def protect(self, password: str, **options):
        self.ws.protect(password, options or None)
        self.protection = {"sheet": True, "password": password,
                           "note": "mật khẩu do bộ sinh đặt, ghi ra để kiểm; không cần đoán"}

    def expected(self) -> dict:
        d = super().expected()
        d["protection"] = self.protection
        d["used_range"] = self.used_range
        return d


class Book2(Book):
    def __init__(self, out: Path, file: str, *, plan_days: list[str], **kw):
        super().__init__(out, file, **kw)
        self.meta["plan_days"] = plan_days
        self.extra: dict = {}
        self.wb_password = None

    def sheet(self, name: str, hidden: bool = False, very_hidden: bool = False) -> Sheet2:
        s = Sheet2(self, name, hidden, very_hidden)
        self.sheets.append(s)
        return s

    def protect_structure(self, password: str):
        self.wb_password = password

    def close(self) -> dict:
        exp = super().close()
        if self.wb_password:
            self._lock_structure()
        exp["workbook_protection"] = ({"lock_structure": True, "password": self.wb_password,
                                       "note": "khoá cấu trúc (không thêm / xoá / hiện sheet); mật khẩu do bộ sinh đặt"}
                                      if self.wb_password else None)
        exp.update(self.extra)
        self.path.with_suffix(".json").write_text(json.dumps(exp, ensure_ascii=False, indent=1), encoding="utf-8")
        return exp

    def _lock_structure(self):
        """xlsxwriter has no workbook protection: add <workbookProtection> to xl/workbook.xml after writing."""
        h = self.sheets[0].ws._encode_password(self.wb_password)
        tmp = self.path.with_suffix(".tmp")
        with zipfile.ZipFile(self.path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                data = zin.read(item.filename)
                if item.filename == "xl/workbook.xml":
                    xml = data.decode("utf-8")
                    xml, n = re.subn(r"(<workbookPr[^>]*/>)",
                                     rf'\1<workbookProtection workbookPassword="{h}" lockStructure="1"/>', xml, count=1)
                    assert n == 1, "workbookPr not found"
                    data = xml.encode("utf-8")
                zout.writestr(item, data)
        tmp.replace(self.path)


def table_rows(s: Sheet2, top: int, left: str, header: list[str], rows: list[list], nfs: list, style=BOX):
    """Header at row `top` (1-based) from column `left`, then rows; returns the first and last data row."""
    c0 = xl_cell_to_rowcol(left + "1")[1]
    s.row(xl_rowcol_to_cell(top - 1, c0), header, **HDR)
    for i, vals in enumerate(rows):
        for j, val in enumerate(vals):
            if val is not None:
                s.v(xl_rowcol_to_cell(top + i, c0 + j), val, nfs[j], **style)
    return top + 1, top + len(rows)


def jan13(body12: str) -> str:
    """EAN-13 check digit (made-up numbers)."""
    s = sum(int(ch) * (3 if i % 2 else 1) for i, ch in enumerate(body12))
    return body12 + str((10 - s % 10) % 10)


# ---- tool notes (observed by running openpyxl / pandas / python-calamine on the files, see the README) -----------

NOTES: dict[str, list[str]] = {
    "A1": [
        "Cả 5 cách đọc (openpyxl data_only=False/True, pandas engine openpyxl/calamine, python-calamine) trả nguyên chữ: số toàn góc, ﾜｸﾁﾝ, ㈱ ㈲ ① 〒 không bị đổi.",
        "C2 dùng ～ (U+FF5E), C6 dùng 〜 (U+301C): đọc ra đúng mã gốc, nên tìm '～' sẽ không thấy C6.",
        "NFKC (unicodedata) đổi ～→'~' nhưng giữ 〜, đổi ㈱→'(株)', ①→'1', '９：００'→'9:00', ﾜｸﾁﾝ→'ワクチン': chỉ dùng NFKC cho khoá tìm kiếm, không ghi đè chữ gốc (① mất nghĩa thứ tự).",
        "Không có bẫy kiểu dữ liệu: file mức 1 làm mốc.",
    ],
    "A2": [
        "Giờ h:mm / hh:mm: openpyxl (2 chế độ), python-calamine, pandas (2 engine) đều trả datetime.time; pandas để cột dtype object.",
        "C8:D8 '7:00' / '23:00' và C9 '24時間' là CHỮ: mọi công cụ trả str, cùng cột với datetime.time → so sánh / sắp xếp giờ sai nếu không chuẩn hoá.",
        "D5 = time(1, 0) là 1 giờ sáng HÔM SAU: giá trị không mang thông tin 'hôm sau' (chỉ cột 備考 nói); tính D−C ra âm.",
        "Ô trống (D9, D11, C12): openpyxl None, python-calamine '', pandas NaN.",
        "Khoảng trắng đầu/cuối (' 2F レストラン', '最上階 ', '\\u3000B1F') giữ nguyên ở mọi công cụ; không công cụ nào strip.",
        "お知らせ!A: 5 ô là CHỮ (2025/11/12, 令和7年11月5日, R7.10.28, 2025年10月20日, 2025/9/15) → mọi công cụ trả str; A8 là ngày thật: openpyxl/pandas trả datetime, python-calamine trả date. pandas KHÔNG tự đổi chữ ngày thành ngày (cột object lẫn str và datetime).",
        "pandas mặc định header=0 lấy dòng tiêu đề 1 làm header; phải chỉ header=3 (館内施設) / header=2 (お知らせ).",
    ],
    "A3": [
        "Sheet 規程 bị khoá và workbook khoá cấu trúc: cả 3 công cụ vẫn đọc mọi ô, không cần mật khẩu (khoá chỉ chặn sửa). openpyxl thấy ws.protection.sheet=True và wb.security.lockStructure=True (mật khẩu lưu dạng hash 4 ký tự hex, vd 'BFA6'); pandas / python-calamine không báo khoá.",
        "Ngày ở [$-ja-JP-x-gannen]ggge, [$-411]ggge, [$-411]ge.m.d: openpyxl và pandas trả datetime, python-calamine trả date — đúng ngày, nhưng chữ hiển thị (令和元年5月1日 / 令和1年5月1日 / R1.5.1) mất; muốn trả lời theo 和暦 phải tự đổi niên hiệu (ranh giới 2019-05-01; 平成31年4月30日 là ngày cuối của 平成).",
        "LibreOffice 26.2 không hiểu [$-ja-JP-x-gannen]: hiện số seri (43585, 43586 …) thay cho 平成31年4月30日 / 令和元年5月1日 → công cụ chuyển qua LibreOffice (PDF / CSV) sẽ ra số. Định dạng [$-411]ggge thì LibreOffice hiện đúng 令和1年5月1日.",
        "Cột E 文書上の表記 là chữ ('令和元年5月1日', 'R2.1.6' …): mọi công cụ trả str.",
        "Cột 版 là CHỮ '1.0', '2.0': openpyxl / python-calamine trả str, nhưng pandas (cả 2 engine) đổi cả cột thành float64 (2.0, 1.1) → mất dạng chữ gốc.",
        "Header 2 tầng gộp ô: pandas header=[0,1] tạo MultiIndex có 'Unnamed: 2_level_1'; python-calamine merged_cell_ranges trả ((0,0),(0,1)) …; openpyxl merged_cells.ranges. Comment A5 chỉ openpyxl đọc được.",
    ],
    "B1": [
        "50.000 dòng × 12 cột, file 2,9 MB. Đo 1 lần trên máy dev (chỉ để so thứ tự, RSS tối đa của tiến trình): python-calamine to_python 0,32 s / ~69 MB; pandas engine=calamine 0,69 s / ~161 MB; openpyxl read_only=True + iter_rows 1,8 s / ~72 MB; openpyxl thường (data_only False hay True) 2,4–2,5 s / ~277 MB; pandas engine=openpyxl 3,4 s / ~123 MB.",
        "Mọi công cụ đọc đủ 50.000 dòng dữ liệu, không cắt bớt.",
        "python-calamine trả mọi số dạng float (No 1.0, 単価 32.0, 売電額 17129.0) và ngày dạng date; openpyxl trả int / float và datetime; pandas int64 / float64 và datetime64.",
        "Tổng 発電量 cộng float trong pandas ra 170183181.2, khớp column_sums ở lần chạy này; khi chấm nên cộng bằng Decimal từ giá trị ô.",
    ],
    "B2": [
        "Bảng bắt đầu ở B4: python-calamine to_python() bỏ cột A trống (sheet.start = (0, 1)) nên chỉ số cột lệch 1 so với địa chỉ Excel; openpyxl và pandas (2 engine) giữ cột A (pandas: cột 'Unnamed: 0' toàn NaN). pandas mặc định lấy dòng 1 (tiêu đề) làm header; cần header=3.",
        "管理ID là CHỮ 16 chữ số: openpyxl / python-calamine trả str, nhưng pandas (2 engine) tự đổi cả cột chữ toàn chữ số thành int64. Ở đây int64 còn đủ 16 chữ số, nhưng mã có số 0 đầu sẽ mất; dtype=str giữ được chữ.",
        "管理ID(数値) là số đã mất chữ số cuối (2025110100000010 thay vì …017, như khi gõ 16 chữ số vào Excel): mọi công cụ trả đúng số đã lưu, không công cụ nào biết số gốc; python-calamine trả float 2025110100000010.0.",
        "JANコード số định dạng '0': openpyxl / pandas int, python-calamine float (4512345000011.0). D10 là CHỮ '4512345000066': openpyxl / calamine trả str, pandas đổi thành int (cả cột int64) nên không còn biết ô này là chữ.",
        "濃度 0.00E+00 và 純度 0.00%: mọi công cụ trả số thô (0.001, 6e-06, 0.9999); chữ '1.00E-03', '99.99%' mất. pandas dtype=str cho '6e-06' (repr Python), không phải '6.00E-06'.",
        "品名 katakana nửa góc và khoảng trắng đầu/cuối (' 塩化ナトリウム', 'グルコース\\u3000') giữ nguyên ở mọi công cụ.",
        "I7 là chuỗi rỗng, I8 là ô trống: openpyxl trả '' và None (phân biệt được); python-calamine trả '' cho cả hai; pandas NaN cho cả hai.",
        "K7 =ISBLANK(I7) lưu FALSE, K8 lưu TRUE: mọi công cụ đọc giá trị lưu nên đúng; nhưng LibreOffice khi tính lại cho K7 = TRUE (mất chuỗi rỗng lúc mở) — khác Excel.",
        "J7 / J8 công thức trả \"\": openpyxl data_only=True trả None (giống ô trống, không phải ''), python-calamine '', pandas NaN.",
        "調製記録: D2 =0.1+0.2 → mọi công cụ trả 0.30000000000000004 (Excel hiện 0.3), D4 3.3000000000000003, D5 0.7999999999999999; F (=D=E) lưu TRUE vì Excel so 15 chữ số, còn so float trong Python ra False. G =D/3 trả 0.10000000000000002 (Excel hiện 0.100).",
    ],
    "B3": [
        "12 sheet tháng + 年間: pandas sheet_name=None trả 13 DataFrame cùng cột; openpyxl / python-calamine liệt kê đủ 13 sheet. Không công cụ nào báo các sheet cùng mẫu; phải tự nhận (header giống nhau) để gộp, và không cộng thêm 年間.",
        "Số âm (1,234) và ▲1,234 chỉ là định dạng: mọi công cụ trả số âm thô (-47880, -252960; python-calamine -47880.0). Qua LibreOffice (CSV như hiển thị) thì ra chữ '(47,880)' / '▲252,960', phải đổi ngược.",
        "年間 dùng tham chiếu 3D =SUM('4月:3月'!C4): openpyxl data_only=False trả nguyên chuỗi công thức; giá trị lưu đọc được bằng data_only=True / python-calamine / pandas.",
        "Tiêu đề gộp A1:D1: python-calamine merged_cell_ranges [((0,0),(0,3))]; pandas cần header=2.",
    ],
    "B4": [
        "Ô có viền kéo tới dòng 10000: openpyxl max_row = 10000, dimensions 'A1:I10000' (cả read_only), iter_rows trả 10000 dòng (phần lớn None); python-calamine bỏ ô chỉ có định dạng (end = (45, 8), 46 dòng); pandas (2 engine) bỏ dòng trống cuối (43 dòng với header=2).",
        "開始 / 終了 ngày-giờ: openpyxl, pandas, python-calamine đều trả datetime đủ giờ phút.",
        "作業時間 [h]:mm: openpyxl data_only=True, python-calamine và pandas trả datetime.timedelta; tổng 集計!C5 = timedelta(days=5, seconds=75600) tức 141:00 — pandas in '5 days 21:00:00', không phải '141:00'.",
        "Dòng trống 14, 36 và dòng header lặp 25: pandas giữ là dòng NaN và dòng chữ '作業ID', '開始日時' …; vì có dòng chữ lẫn vào nên cột 開始日時 / 作業時間 thành dtype object (không phải datetime64). Phải bỏ 2 loại dòng này trước khi vào DB.",
        "Cột I (ghi chú nội bộ) nằm ngoài vùng in A1:H46: chỉ openpyxl đọc được vùng in (ws.print_area); pandas đặt cột I là 'Unnamed: 8'.",
    ],
    "C1": [
        "Tiền \"$\"#,##0.00, (\"$\"…) và \"€\"#,##0.00: mọi công cụ trả số thô (1481.4, -70.49, 1797.65); ký hiệu tiền tệ chỉ có trong number_format (chỉ openpyxl đọc được) → chỉ đọc giá trị thì không biết ô nào USD, ô nào EUR.",
        "Giảm giá −70.49 hiển thị ($70.49): chỉ khi đọc chữ hiển thị mới gặp ngoặc.",
        "Ngày yyyy-mm-dd: openpyxl / pandas datetime, python-calamine date. 3.50% trả 0.035; Qty 6.5 trả 6.5.",
    ],
    "C2": [
        "Tên sheet có khoảng trắng / ngoặc / # / &: cả 3 công cụ trả đúng tên ('No.102 鈴木様 #2', 'No.103 & 追加工事'); công thức trên 一覧 có dấu nháy (='No.102 鈴木様 #2'!F5), openpyxl data_only=False trả nguyên chuỗi này.",
        "Ngày báo giá là CHỮ ('令和7年11月12日', 'R7.11.14', '2025年11月20日'): mọi công cụ trả str; cần đổi sang ngày (khoá means trong JSON).",
        "Số toàn góc ('〒９９０－０８１２', 'Ｗ２５５０') và ㈱ giữ nguyên ở mọi công cụ.",
        "Giảm giá −20000 hiển thị ▲20,000: mọi công cụ trả -20000 (python-calamine -20000.0).",
        "Công thức 一覧!B/C/D trả chữ từ sheet khác: data_only=True / python-calamine / pandas trả chuỗi đã lưu ('No.102', 'R7.11.14').",
    ],
    "C3": [
        "Sheet bị khoá: đọc bình thường ở mọi công cụ; chỉ openpyxl thấy ws.protection.sheet=True.",
        "発行日時: datetime(2025, 11, 12, 17, 45) ở cả 3 công cụ. 開始 / 終了 (h:mm): datetime.time.",
        "利用時間 (=D−C, [h]:mm): datetime.timedelta (3:30:00); 合計利用時間 E14 = timedelta(days=1, seconds=27000), Excel hiện '31:30'.",
        "金額 =ROUND(E×24×F): thời lượng là phân số của ngày nên phải ×24 mới ra giờ — bộ đọc trả timedelta thì phải đổi đơn vị trước khi kiểm phép nhân. openpyxl / calamine đọc 15400.0 (float), pandas 15400 (int64).",
        "Hoàn tiền −5000 hiển thị (5,000): mọi công cụ trả -5000.",
        "openpyxl dimensions 'A1:G19' (vùng gộp ghi chú A18:G19) nhưng python-calamine end (17, 6): calamine không tính phần trống của ô gộp. Comment G12 chỉ openpyxl đọc được.",
    ],
    "D2": [
        "14 sheet (ルール, 12 tháng, 年間): pandas sheet_name=None trả 14 DataFrame; không công cụ nào báo 12 sheet cùng mẫu.",
        "基本開始 / 基本終了 hh:mm: datetime.time ở mọi công cụ; pandas cột object, in '06:00:00'.",
        "総勤務時間 [h]:mm (giá trị nhập): openpyxl / python-calamine trả timedelta(days=3, seconds=48600) = 85:30; pandas dtype timedelta64, in '3 days 13:30:00'. Không công cụ nào trả '85:30' như Excel hiện.",
        "時給 trong pandas thành float64 (1200.0) vì dòng 合計 để trống ô 時給 (NaN).",
        "年間!A '2025-04' là chữ; pandas giữ là chữ (không đổi thành ngày).",
    ],
    "D3": [
        "見積② D12 là CHỮ '▲3,000': mọi công cụ trả str '▲3,000'; 小計 =SUM(D7:D12) lưu 37400 (không trừ 3000) → đúng theo công thức nhưng sai theo quy tắc ②. Phép kiểm 'cộng dòng = tiểu kế' chỉ bắt được nếu đổi ô chữ ▲ thành số âm rồi so.",
        "見積① C11 / D11 là số −3000 định dạng ▲: mọi công cụ trả -3000.",
        "単価 lấy từ sheet khác (=料金ルール!B6): giá trị lưu 19000 đọc được ở mọi công cụ; nguồn chỉ thấy với openpyxl data_only=False.",
        "Tên sheet '見積① 軽 (R7-11)', '見積② 小型＆代車' (＆ toàn góc), '見積③-保留(再見積)': đọc đúng ở mọi công cụ.",
        "Header 2 tầng ở 料金ルール (gộp A3:A4, B3:C3, D3:E3): pandas cần header=[2,3].",
    ],
    "D4": [
        "Sheet 原価 very hidden: pandas sheet_name=None vẫn trả cả 3 sheet ('按分計算', '説明', '原価') mà không báo ẩn; python-calamine sheets_metadata ghi VeryHidden; openpyxl sheet_state 'veryHidden'. Bộ đọc không lọc sẽ đưa giá vốn nội bộ ra ngoài.",
        "B5 =原価!B3*12 và B19 =原価!B2: giá trị lưu đọc được ở mọi công cụ; nguồn (sheet very hidden) chỉ thấy khi đọc công thức (openpyxl data_only=False).",
        "2 bảng cạnh nhau trên cùng dòng (A3:C8 và E3:I9, cột D trống): pandas header=2 gộp thành 1 DataFrame 11 cột ('Unnamed: 3' ở giữa) và còn lấy ghi chú K3 làm tên cột; phải tách bảng theo cột trống.",
        "持分割合 0.00%: số thô (0.1890909090909091). B14:B16 =10000/3 trả 3333.3333333333335 (Excel hiện 3,333), B17 = 10000.",
        "I4 công thức trả \"\": openpyxl data_only=True None, python-calamine '', pandas NaN.",
        "住戸 '101' … là chữ: pandas giữ str ở đây chỉ vì cột có chữ '合計' (so với B2: cột chữ toàn chữ số bị đổi thành số).",
        "Ngoài vùng in (K3): chỉ openpyxl biết vùng in '按分計算'!$A$1:$I$19. Sheet bị khoá: đọc bình thường.",
    ],
}


def notes(key: str) -> list[str]:
    return NOTES.get(key, [])


# ---- A: Knowledge / Text ------------------------------------------------------------------------------------------

def a1(out):
    b = Book2(out, "A1_動物病院ご案内.xlsx", group="Knowledge/Text", level=1, title="どうぶつ病院 ご案内",
              description="Trang giới thiệu phòng khám thú y: 1 sheet, 1 bảng Mục – Nội dung từ A1; chữ có số toàn góc "
                          "(９：００～１２：００), katakana nửa góc (ﾜｸﾁﾝ), ký tự đặc biệt ㈱ ㈲ ① 〒 ～ và 〜 (hai ký tự sóng khác nhau).",
              route="RAG", plan_days=["D2"],
              features=["1 sheet", "1 bảng từ A1", "số toàn góc trong chữ", "katakana nửa góc", "ký tự đặc biệt ㈱ ㈲ ① 〒",
                        "～ (U+FF5E) và 〜 (U+301C)"],
              tool_notes=notes("A1"))
    s = b.sheet("ご案内")
    s.widths({"A": 5, "B": 14, "C": 80})
    rows = [("診療時間", "午前　９：００～１２：００／午後　１６：００～１９：００（木曜・祝日休診）"),
            ("所在地", "〒９９８－０１２３　架空県みどり野市さくら町２丁目１５－３"),
            ("駐車場", "病院前に５台分（無料）。満車の際は第２駐車場（３台）をご利用ください。"),
            ("受診の流れ", "①受付 → ②問診票の記入 → ③体重測定 → ④診察 → ⑤お会計"),
            ("予防接種", "混合ﾜｸﾁﾝは年１回、狂犬病予防注射は毎年４月〜６月に実施します。"),
            ("診察券", "診察券番号（例：Ｎｏ．００１２３）をお手元にご用意ください。"),
            ("お支払い", "現金・クレジットカード（ＶＩＳＡ／Ｍａｓｔｅｒ）がご利用いただけます。"),
            ("ペット保険", "提携先：㈱こもれびペット保険、㈲ひだまり共済 の窓口精算に対応しています。"),
            ("夜間救急", "夜間は提携の救急センター（ＴＥＬ　０１２－３４５－６７８９）へお問い合わせください。"),
            ("トリミング", "ﾄﾘﾐﾝｸﾞのご予約は前日１８時までにお願いします。料金は３，５００円～です。")]
    s.row("A1", ["No", "項目", "内容"], **HDR)
    for i, (k, t) in enumerate(rows, 1):
        s.row(f"A{i + 1}", [i, k, t], **WRAP)
    s.table("T1", f"A1:C{len(rows) + 1}", 1, ["No", "項目", "内容"], "ご案内", "RAG", len(rows),
            "C2 dùng ～ (U+FF5E FULLWIDTH TILDE), C6 dùng 〜 (U+301C WAVE DASH): nhìn giống nhau, mã khác nhau")
    s.region(f"A1:C{len(rows) + 1}", "faq_like_table", "RAG", "mỗi dòng là một mục; giữ nguyên chữ gốc, chuẩn hoá (NFKC) chỉ cho tìm kiếm")
    return b.close()


def a2(out):
    b = Book2(out, "A2_ホテル館内案内.xlsx", group="Knowledge/Text", level=2, title="ホテル 館内案内とお知らせ",
              description="Hướng dẫn khách sạn: sheet 館内施設 có giờ mở/đóng là giá trị thời gian (h:mm, hh:mm), một dòng giờ "
                          "gõ dạng chữ, giờ qua nửa đêm (1:00 = hôm sau), chữ có khoảng trắng đầu/cuối; sheet お知らせ có ngày "
                          "đăng lưu dạng CHỮ theo nhiều kiểu (2025/11/12, 令和7年11月12日, R7.11.12, 2025年11月12日) lẫn 1 ngày thật.",
              route="RAG (+ giờ mở cửa có thể vào DB)", plan_days=["D2"],
              features=["thời gian h:mm / hh:mm", "giờ gõ dạng chữ", "giờ qua nửa đêm", "khoảng trắng đầu/cuối",
                        "ngày lưu dạng chữ nhiều kiểu", "cột ngày lẫn kiểu (chữ + ngày thật)", "header không ở dòng 1", "2 sheet"],
              tool_notes=notes("A2"))
    s = b.sheet("館内施設")
    s.widths({"A": 16, "B": 18, "C:D": 8, "E": 40})
    s.v("A1", "館内施設のご案内", **BOLD)
    s.v("A2", "※営業時間は季節により変更になる場合があります。")
    hdr = ["施設", "場所", "開始", "終了", "備考"]
    rows = [("大浴場", "1F", (dt.time(15, 0), TIME), (dt.time(1, 0), TIME), "終了時刻は翌日です。朝は6:00～9:00も営業"),
            ("朝食会場", " 2F レストラン", (dt.time(6, 30), TIME0), (dt.time(9, 30), TIME0), "和洋ビュッフェ"),
            ("ラウンジ", "最上階 ", (dt.time(10, 0), TIME), (dt.time(22, 0), TIME), "ラストオーダー 21:30"),
            ("売店", "1F", ("7:00", None), ("23:00", None), "年中無休"),
            ("コインランドリー", "3F", ("24時間", None), None, "洗剤はフロントで販売"),
            ("フィットネス", "　B1F", (dt.time(6, 0), TIME), (dt.time(23, 0), TIME), "宿泊者のみ・無料"),
            ("チェックイン", "フロント", (dt.time(15, 0), TIME), None, "アーリーチェックインは要予約"),
            ("チェックアウト", "フロント", None, (dt.time(11, 0), TIME), "レイトチェックアウトは1時間1,000円")]
    s.row("A4", hdr, **HDR)
    for i, (fac, place, st, en, note) in enumerate(rows):
        r = 5 + i
        s.v(f"A{r}", fac, **BOX)
        s.v(f"B{r}", place, **BOX)
        for col, x in (("C", st), ("D", en)):
            if x is None:
                s.blank(f"{col}{r}", **BOX)
            else:
                s.v(f"{col}{r}", x[0], x[1], means=(x[0] + ":00" if x[1] is None and ":" in x[0] else None), **BOX)
        s.v(f"E{r}", note, **BOX)
    last = 4 + len(rows)
    s.table("T1", f"A4:E{last}", 1, hdr, "館内施設", "RAG", len(rows),
            "C/D là thời gian (số thập phân của ngày); C8:D8 là CHỮ '7:00'/'23:00'; C9 là chữ '24時間'; D5=1:00 nghĩa là 1 giờ sáng hôm sau; "
            "B6 có khoảng trắng đầu, B7 khoảng trắng cuối, B10 khoảng trắng toàn góc đầu")
    s.region("A1:A2", "title_note", "RAG")
    n = b.sheet("お知らせ")
    n.widths({"A": 18, "B": 26, "C": 60})
    n.v("A1", "お知らせ一覧", **BOLD)
    nh = ["掲載日", "件名", "内容"]
    news = [("2025/11/12", "2025-11-12", "大浴場メンテナンス", "11月18日（火）は15:00～18:00の間、大浴場をご利用いただけません。"),
            ("令和7年11月5日", "2025-11-05", "朝食メニュー変更", "１１月より朝食に郷土料理コーナーを追加しました。"),
            ("R7.10.28", "2025-10-28", "駐車場の工事", "立体駐車場は１０月３１日まで工事のため、提携駐車場をご案内します。"),
            ("2025年10月20日", "2025-10-20", "ラウンジ営業時間", "ラウンジの営業開始を10:00に変更しました。"),
            (dt.date(2025, 10, 1), "2025-10-01", "Wi-Fi更新", "館内Wi-Fiのパスワードを客室の案内カードに記載しています。"),
            ("2025/9/15", "2025-09-15", "連泊プラン", "３泊以上で１泊あたり５００円引き（素泊まりを除く）。")]
    n.row("A3", nh, **HDR)
    for i, (d, iso, t, c) in enumerate(news):
        r = 4 + i
        if isinstance(d, dt.date):
            n.v(f"A{r}", d, DATE, **BOX)
        else:
            n.v(f"A{r}", d, means=iso, **BOX)
        n.v(f"B{r}", t, **BOX)
        n.v(f"C{r}", c, **WRAP)
    n.table("T2", f"A3:C{3 + len(news)}", 1, nh, "お知らせ", "RAG", len(news),
            "cột 掲載日: 5 ô là CHỮ (khoá 'means' = ngày ISO), A8 là ngày thật (số seri) định dạng yyyy/mm/dd")
    return b.close()


def a3(out):
    b = Book2(out, "A3_グループホーム運営規程.xlsx", group="Knowledge/Text", level=3, title="グループホーム 運営規程",
              description="Quy chế vận hành nhà dưỡng lão nhóm (giả): sheet 規程 bị khoá (protected), sheet 改定履歴 có header 2 tầng "
                          "gộp ô, ngày quanh lúc đổi niên hiệu (平成31年4月30日 / 令和元年5月1日) ở 4 cách hiển thị (元年, 1年, R1.5.1, "
                          "yyyy/mm/dd) và dạng chữ; workbook khoá cấu trúc.",
              route="RAG", plan_days=["D2"],
              features=["sheet bị khoá (có mật khẩu)", "workbook khoá cấu trúc", "ô gộp", "header 2 tầng", "ngày đổi niên hiệu",
                        "định dạng 元年 (x-gannen)", "和暦 ggge / ge.m.d", "ngày dạng chữ", "comment", "①②"],
              tool_notes=notes("A3"))
    s = b.sheet("規程")
    s.widths({"A": 8, "B": 14, "C": 80})
    s.m("A1:C1", "グループホーム こもれび荘 運営規程（架空）", align="center", bold=True, font_size=12)
    s.row("A3", ["条", "見出し", "本文"], **HDR)
    arts = [("第1条", "目的", "この規程は、グループホーム こもれび荘（以下「事業所」という。）の運営に関する事項を定める。"),
            ("第2条", "定員", "事業所の定員は、①ユニット1：9名、②ユニット2：9名の計18名とする。"),
            ("第3条", "職員", "管理者1名、計画作成担当者1名、介護職員を置く。夜間は各ユニット1名以上を配置する。"),
            ("第4条", "利用料", "利用料は別表のとおりとし、①家賃、②食費、③光熱水費、④日用品費に分けて請求する。"),
            ("第5条", "面会", "面会時間は9:00～19:00とする。感染症流行期は事前予約制とする。"),
            ("第6条", "非常災害対策", "年2回以上、夜間を想定した避難訓練を行う。"),
            ("附則", "施行日", "この規程は、令和元年5月1日から施行する。平成29年4月1日制定の規程は廃止する。")]
    for i, row in enumerate(arts):
        s.row(f"A{4 + i}", list(row), **WRAP)
    s.protect("komorebi-2025")
    s.table("T1", f"A3:C{3 + len(arts)}", 1, ["条", "見出し", "本文"], "運営規程", "RAG", len(arts))
    h = b.sheet("改定履歴")
    h.widths({"A": 18, "B": 12, "C": 6, "D": 40, "E": 18, "F": 18, "G": 10})
    h.m("A1:B1", "改定日", **HDR)
    h.v("A2", "和暦", **HDR)
    h.v("B2", "西暦", **HDR)
    h.m("C1:C2", "版", **HDR)
    h.m("D1:D2", "改定内容", **HDR)
    h.m("E1:E2", "文書上の表記", **HDR)
    h.m("F1:G1", "和暦（別書式）", **HDR)
    h.v("F2", "ggge年", **HDR)
    h.v("G2", "ge.m.d", **HDR)
    hist = [(dt.date(2017, 4, 1), "1.0", "制定", "平成29年4月1日"),
            (dt.date(2019, 4, 1), "1.1", "利用料の改定", "平成31年4月1日"),
            (dt.date(2019, 4, 30), "1.2", "元号変更前の最終改定（様式の年号欄を修正）", "平成31年4月30日"),
            (dt.date(2019, 5, 1), "2.0", "元号変更に伴う全面改定", "令和元年5月1日"),
            (dt.date(2019, 10, 1), "2.1", "消費税率変更に伴う利用料の改定", "令和元年10月1日"),
            (dt.date(2020, 1, 6), "2.2", "面会時間の変更", "R2.1.6"),
            (dt.date(2025, 4, 1), "3.0", "定員・職員配置の見直し", "令和7年4月1日")]
    for i, (d, ver, what, txt) in enumerate(hist):
        r = 3 + i
        h.v(f"A{r}", d, GANNEN, **BOX)
        h.v(f"B{r}", d, DATE, **BOX)
        h.v(f"C{r}", ver, **BOX)
        h.v(f"D{r}", what, **BOX)
        h.v(f"E{r}", txt, means=d.isoformat(), **BOX)
        h.v(f"F{r}", d, WAREKI, **BOX)
        h.v(f"G{r}", d, WAREKI_S, **BOX)
    h.comment("A5", "改元前日の改定。様式の元号欄は「平成」のまま。")
    last = 2 + len(hist)
    h.table("T2", f"A1:G{last}", 2, ["改定日/和暦", "改定日/西暦", "版", "改定内容", "文書上の表記", "和暦（別書式）/ggge年",
                                     "和暦（別書式）/ge.m.d"], "改定履歴", "RAG", len(hist),
            "A/B/F/G là cùng một ngày thật ở 4 định dạng; A dùng [$-ja-JP-x-gannen] (Excel hiện 令和元年), F dùng [$-411]ggge "
            "(Excel hiện 令和1年); E là chữ; C là chữ '1.0' (không phải số)")
    b.protect_structure("komorebi-book")
    return b.close()


# ---- B: Structured ------------------------------------------------------------------------------------------------

LARGE_ROWS = 50_000
LARGE_SAMPLE_EVERY = 997  # prime step so samples fall on different plants and dates


def b1(out):
    b = Book2(out, "B1_太陽光発電量ログ.xlsx", group="Structured", level=1, title="太陽光発電所 日次発電量ログ",
              description=f"Nhật ký phát điện hằng ngày của 50 nhà máy điện mặt trời (giả) × 1000 ngày: 1 sheet, bảng từ A1, "
                          f"{LARGE_ROWS:,} dòng × 12 cột, kiểu đơn giản. Dùng đo tốc độ / bộ nhớ của bộ đọc. File đáp án chỉ ghi "
                          f"ô mẫu + số dòng + tổng từng cột + checksum.",
              route="DB", plan_days=["D2"],
              features=[f"{LARGE_ROWS:,} dòng × 12 cột", "1 bảng từ A1", "ngày yyyy/mm/dd", "số 0.0 / 0.00 / %", "đáp án dạng mẫu + checksum"],
              tool_notes=notes("B1"))
    s = b.sheet("発電ログ")
    s.widths({"A": 8, "B": 11, "C": 9, "D": 16, "E": 9, "F:I": 11, "J": 11, "K": 8, "L": 8})
    hdr = ["No", "計測日", "発電所コード", "発電所名", "都道府県", "容量(kW)", "発電量(kWh)", "日射量(kWh/㎡)",
           "売電単価(円/kWh)", "売電額(円)", "稼働率", "状態"]
    nfs = [None, DATE, None, None, None, DEC1, DEC1, DEC2, None, INT, PCT1, None]
    s.row("A1", hdr, **HDR)
    rng = random.Random(20251119)
    prefs = ["北海道", "岩手県", "茨城県", "長野県", "岐阜県", "岡山県", "高知県", "熊本県", "宮崎県", "鹿児島県"]
    words = ["みどり", "あおば", "ひかり", "そよかぜ", "はなの", "やまぶき", "ほしぞら", "こはる", "いずみ", "あさひ"]
    plants = []
    for p in range(50):
        cap = Decimal(rng.randrange(4000, 20000)) / 10
        plants.append((f"PV-{p + 1:03d}", f"{words[p % 10]}第{p // 10 + 1}発電所", prefs[(p * 7) % 10], cap,
                       rng.choice([14, 16, 18, 21, 24, 27, 32, 36, 40])))
    start = dt.date(2023, 1, 1)
    sha = hashlib.sha256()
    sha.update(("\t".join(hdr) + "\n").encode("utf-8"))
    sums = {h: Decimal(0) for h in ("容量(kW)", "発電量(kWh)", "日射量(kWh/㎡)", "売電単価(円/kWh)", "売電額(円)", "稼働率")}
    status_count: dict[str, int] = {}
    sampled = []
    n = 0
    for day in range(1000):
        d = start + dt.timedelta(days=day)
        for code, name, pref, cap, price in plants:
            n += 1
            r = n + 1
            sun = Decimal(rng.randrange(30, 720)) / 100
            stop = rng.random() < 0.01
            check_ = not stop and rng.random() < 0.02
            gen = Decimal(0) if stop else (cap * sun * Decimal(rng.randrange(70, 92)) / 100).quantize(Decimal("0.1"), ROUND_HALF_UP)
            if check_:
                gen = (gen / 2).quantize(Decimal("0.1"), ROUND_HALF_UP)
            amount = int((gen * price).quantize(1, ROUND_DOWN))
            avail = Decimal(0) if stop else (Decimal("0.5") if check_ else Decimal(rng.randrange(950, 1001)) / 1000)
            status = "停止" if stop else "点検" if check_ else "正常"
            vals = [n, d, code, name, pref, cap, gen, sun, price, amount, avail, status]
            keep = n <= 5 or n > LARGE_ROWS - 5 or n % LARGE_SAMPLE_EVERY == 0
            for j, val in enumerate(vals):
                rec = s._put(xl_rowcol_to_cell(r - 1, j), val, nfs[j], None)
                if not keep:
                    del s.cells[(r - 1, j)]
            if keep:
                sampled.append(r)
            sha.update(("\t".join(show2(v, nfs[j]) for j, v in enumerate(vals)) + "\n").encode("utf-8"))
            for h_, v in zip(hdr, vals):
                if h_ in sums:
                    sums[h_] += Decimal(v)
            status_count[status] = status_count.get(status, 0) + 1
    assert n == LARGE_ROWS
    s.table("T1", f"A1:L{LARGE_ROWS + 1}", 1, hdr, "発電ログ", "DB", LARGE_ROWS,
            "chỉ ghi ô của các dòng mẫu trong cells[]; xem large_table_check")
    b.extra["large_table_check"] = {
        "sheet": "発電ログ", "range": f"A1:L{LARGE_ROWS + 1}", "header_row": 1, "data_rows": LARGE_ROWS, "columns": 12,
        "cells_recorded": f"chỉ các dòng mẫu: 5 dòng đầu, 5 dòng cuối và mỗi dòng có No chia hết cho {LARGE_SAMPLE_EVERY} "
                          f"({len(sampled)} dòng: {sampled[:6]} …)",
        "sampled_rows": sampled,
        "column_formats": dict(zip(hdr, [nf or "General" for nf in nfs])),
        "column_sums": {k: str(v) for k, v in sums.items()},
        "status_counts": status_count,
        "sha256_display": sha.hexdigest(),
        "sha256_display_rule": "SHA-256 của UTF-8: mỗi dòng (kể cả header) = các ô theo chữ Excel hiển thị (như cột "
                               "column_formats; ngày yyyy/mm/dd, 0.0, 0.00, #,##0, 0.0%) nối bằng TAB, kết thúc bằng LF; "
                               "ô số không định dạng (No, 単価) viết số nguyên.",
        "how_to_grade": "1) số dòng dữ liệu = data_rows; 2) mọi ô của sampled_rows khớp cells[] (value/display); "
                        "3) tổng từng cột số = column_sums (Decimal, cộng giá trị gốc chứ không cộng chữ hiển thị); "
                        "4) đếm 状態 = status_counts; 5) nếu bộ đọc trả chữ hiển thị thì tính sha256_display và so.",
    }
    return b.close()


def b2(out):
    b = Book2(out, "B2_試薬マスタ.xlsx", group="Structured", level=2, title="研究棟 試薬マスタ",
              description="Danh mục hoá chất phòng thí nghiệm (giả): bảng bắt đầu ở B4 (không phải A1), mã quản lý 16 chữ số "
                          "dạng chữ và dạng số (số mất chữ số cuối), JAN 13 chữ số dạng số (1 dòng dạng chữ), nồng độ dạng khoa học, "
                          "độ tinh khiết 0.00%, tên có katakana nửa góc và khoảng trắng đầu/cuối, tồn kho có ô trống thật và ô "
                          "chuỗi rỗng, công thức trả \"\" và ISBLANK; sheet 調製記録 có 0.1+0.2 và 1/3.",
              route="DB", plan_days=["D2"],
              features=["bảng không bắt đầu ở A1", "số 16 chữ số mất độ chính xác", "JAN 13 chữ số: số và chữ", "dạng khoa học 0.00E+00",
                        "% có 2 số lẻ", "katakana nửa góc", "khoảng trắng đầu/cuối", "chuỗi rỗng vs ô trống", "công thức trả \"\"",
                        "ISBLANK", "0.1+0.2", "1/3 hiển thị làm tròn", "so sánh số thực trong công thức"],
              tool_notes=notes("B2"))
    s = b.sheet("試薬一覧")
    s.widths({"A": 2, "B": 19, "C": 19, "D": 16, "E": 22, "F": 11, "G": 9, "H": 9, "I": 8, "J": 11, "K": 8, "L": 18})
    s.v("B1", "試薬マスタ（研究棟B・架空）", **BOLD)
    s.v("B2", "最終更新：2025/10/31　担当：試薬管理係", means="2025-10-31 (ngày nằm trong chữ)")
    hdr = ["管理ID", "管理ID(数値)", "JANコード", "品名", "濃度(mol/L)", "純度", "単価", "在庫数", "在庫金額", "未入力", "備考"]
    s.row("B4", hdr, **HDR)
    items = [("2025110100000017", "4512345000012", "ｴﾀﾉｰﾙ(99.5)", 0.001, 0.995, 1800, 12, ""),
             ("2025110100000025", "4512345000029", " 塩化ナトリウム", 0.05, 0.9999, 950, 30, ""),
             ("2025110100000033", "4512345000036", "炭酸水素ナトリウム ", 0.00025, 0.98, 720, "", "棚卸中（在庫数は空文字）"),
             ("2025110100000041", "4512345000043", "ｱｾﾄﾝ", 1.2, 0.995, 2400, None, "在庫数は未入力（空セル）"),
             ("2025110100000058", "4512345000050", "グルコース　", 0.0001, 0.9995, 3100, 0, "在庫なし"),
             ("2025110100000066", "4512345000067", "ﾘﾝ酸緩衝液 pH7.4", 0.000006, 0.9, 5600, 4, "JANは文字で入力"),
             ("2025110100000074", "4512345000074", "クエン酸", 0.1, 0.995, 1300, 7, "")]
    for i, (mid, jan, name, conc, pur, price, qty, note) in enumerate(items):
        r = 5 + i
        jan = jan13(jan[:12])
        s.v(f"B{r}", mid, **BOX)
        num = int(mid[:15] + "0")  # Excel keeps 15 significant digits: a 16-digit number typed in loses its last digit
        s.v(f"C{r}", num, NUM0, means=f"gõ {mid} dạng số; Excel chỉ giữ 15 chữ số có nghĩa", **BOX)
        if note == "JANは文字で入力":
            s.v(f"D{r}", jan, **BOX)
        else:
            s.v(f"D{r}", int(jan), NUM0, **BOX)
        s.v(f"E{r}", name, **BOX)
        s.v(f"F{r}", conc, SCI, **BOX)
        s.v(f"G{r}", pur, PCT2, **BOX)
        s.v(f"H{r}", price, INT, **BOX)
        if qty is None:
            s.blank(f"I{r}", means="ô trống thật", **BOX)
            val = ""
        else:
            s.v(f"I{r}", qty, INT if qty != "" else None, means="chuỗi rỗng (không phải ô trống)" if qty == "" else None, **BOX)
            val = "" if qty == "" else price * qty
        s.f(f"J{r}", f'=IF(I{r}="","",H{r}*I{r})', val, INT, "在庫金額 = 単価 × 在庫数 (trống nếu 在庫数 trống)", **BOX)
        s.f(f"K{r}", f"=ISBLANK(I{r})", qty is None, **BOX)
        if note:
            s.v(f"L{r}", note, **BOX)
        else:
            s.blank(f"L{r}", **BOX)
    last = 4 + len(items)
    s.table("T1", f"B4:L{last}", 1, hdr, "試薬マスタ", "DB", len(items),
            "C là số đã mất chữ số cuối (khác B); D10 là chữ; I7 là chuỗi rỗng, I8 là ô trống: J cho \"\" ở cả hai, K (ISBLANK) phân biệt")
    s.region("B1:B2", "title_note", "ignore", "tiêu đề + ngày cập nhật nằm trong chữ")
    k = b.sheet("調製記録")
    k.widths({"A": 8, "B:G": 11})
    kh = ["記録No", "試薬A(L)", "試薬B(L)", "合計(L)", "規定量(L)", "規定量と一致", "3等分(L)"]
    k.row("A1", kh, **HDR)
    for i, (a, bb, std) in enumerate([(0.1, 0.2, 0.3), (0.25, 0.5, 0.75), (1.1, 2.2, 3.3), (0.7, 0.1, 0.8)]):
        r = 2 + i
        k.row(f"A{r}", [i + 1, a, bb], **BOX)
        tot = a + bb  # float, like Excel: 0.1+0.2 = 0.30000000000000004
        k.f(f"D{r}", f"=B{r}+C{r}", tot, None, "合計 = A + B", **BOX)
        k.v(f"E{r}", std, **BOX)
        k.f(f"F{r}", f"=D{r}=E{r}", True, None, "so sánh: Excel coi 0.30000000000000004 = 0.3 (so 15 chữ số)", **BOX)
        k.f(f"G{r}", f"=D{r}/3", tot / 3, DEC3, "3等分 = 合計 / 3, hiển thị 3 số lẻ", **BOX)
    k.table("T2", "A1:G5", 1, kh, "調製記録", "DB", 4,
            "D2 = 0.30000000000000004, D4 = 3.3000000000000003, D5 = 0.7999999999999999 (General hiện 0.3 / 3.3 / 0.8); "
            "F (D=E) là TRUE trong Excel nhưng Python so float ra False ở cả 3 dòng; G hiện 3 số lẻ")
    return b.close()


MONTHS = [(2025, m) for m in range(4, 13)] + [(2026, m) for m in range(1, 4)]


def b3(out):
    b = Book2(out, "B3_ベーカリー月次損益.xlsx", group="Structured", level=3, title="ベーカリー 月次損益（12か月）",
              description="Lãi lỗ hằng tháng của chuỗi tiệm bánh (giả): 12 sheet tháng 4月…3月 cùng một mẫu (tiêu đề gộp ô, "
                          "dòng tính bằng công thức), số âm hiển thị (1,234) và ▲1,234; sheet 年間 cộng 12 sheet bằng tham chiếu 3D "
                          "SUM('4月:3月'!C4).",
              route="DB", plan_days=["D2"],
              features=["12 sheet cùng mẫu", "số âm (1,000)", "số âm ▲1,000", "tham chiếu 3D giữa sheet", "ô gộp tiêu đề",
                        "tên sheet bắt đầu bằng số"],
              tool_notes=notes("B3"))
    rng = random.Random(7)
    items = ["売上高", "売上原価", "売上総利益", "人件費", "家賃", "水道光熱費", "販促費", "営業利益"]
    hdr = ["科目", "予算", "実績", "差異(実績−予算)"]
    tot = {k: [0, 0] for k in items}
    names = [f"{m}月" for _, m in MONTHS]

    def block(s, title, budget, actual, formulas=None):
        s.widths({"A": 16, "B:D": 14})
        s.m("A1:D1", title, align="center", bold=True, font_size=12)
        s.v("A2", "単位：円")
        s.row("A3", hdr, **HDR)
        for i, it in enumerate(items):
            r = 4 + i
            s.v(f"A{r}", it, **BOX)
            for col, vals in (("B", budget), ("C", actual)):
                if formulas:
                    s.f(f"{col}{r}", f"=SUM('{names[0]}:{names[-1]}'!{col}{r})", vals[it], ACC, f"年間{it} = 12か月の合計", **BOX)
                elif it == "売上総利益":
                    s.f(f"{col}{r}", f"={col}4-{col}5", vals[it], ACC, "売上総利益 = 売上高 − 売上原価", **BOX)
                elif it == "営業利益":
                    s.f(f"{col}{r}", f"={col}6-SUM({col}7:{col}10)", vals[it], ACC, "営業利益 = 売上総利益 − 販管費", **BOX)
                else:
                    s.v(f"{col}{r}", vals[it], ACC, **BOX)
            s.f(f"D{r}", f"=C{r}-B{r}", actual[it] - budget[it], TRI, "差異 = 実績 − 予算", **BOX)
        s.table("T1", "A3:D11", 1, hdr, title, "DB", len(items), "B/C hiển thị số âm bằng ngoặc, D bằng ▲")

    for (y, m), nm in zip(MONTHS, names):
        bud, act = {}, {}
        for d in (bud, act):
            d["売上高"] = rng.randrange(2_600_000, 3_400_000, 1000)
            d["売上原価"] = int(d["売上高"] * rng.randrange(30, 38) / 100)
            d["売上総利益"] = d["売上高"] - d["売上原価"]
            d["人件費"] = rng.randrange(900_000, 1_200_000, 1000)
            d["家賃"] = 450_000
            d["水道光熱費"] = rng.randrange(120_000, 260_000, 1000)
            d["販促費"] = rng.randrange(30_000, 600_000, 1000)
            d["営業利益"] = d["売上総利益"] - d["人件費"] - d["家賃"] - d["水道光熱費"] - d["販促費"]
        for it in items:
            tot[it][0] += bud[it]
            tot[it][1] += act[it]
        block(b.sheet(nm), f"月次損益計算書　{y}年{m}月", bud, act)
    block(b.sheet("年間"), "年間損益計算書　2025年度", {k: v[0] for k, v in tot.items()}, {k: v[1] for k, v in tot.items()},
          formulas=True)
    neg = [(s.name, c["addr"]) for s in b.sheets for c in s.cells.values() if isinstance(c.get("value"), int) and c["value"] < 0]
    assert any(a.startswith("C") for _, a in neg) and any(a.startswith("D") for _, a in neg), "need negatives in ACC and TRI"
    b.regions.append({"sheet": "*", "range": "A1:D11", "kind": "same_template_x12", "route": "DB",
                      "note": "12 sheet tháng cùng bố cục: nên gộp thành 1 bảng dài (tháng, 科目, 予算, 実績, 差異); 年間 là tổng, không cộng thêm lần nữa"})
    return b.close()


def b4(out):
    b = Book2(out, "B4_清掃作業記録.xlsx", group="Structured", level=4, title="ビル清掃 作業記録（2025年10月）",
              description="Nhật ký công việc vệ sinh toà nhà (giả): bảng bắt đầu ở B3, giờ bắt đầu/kết thúc là ngày-giờ, thời lượng "
                          "[h]:mm tính bằng công thức (ca đêm qua nửa đêm), dòng trống giữa bảng, dòng header lặp lại giữa bảng (bản "
                          "chép từ bản in), ô có định dạng kéo xuống tới dòng 10000 (used range lớn), cột ghi chú nội bộ ngoài vùng in; "
                          "sheet 集計 tổng thời lượng > 24 giờ.",
              route="DB", plan_days=["D2"],
              features=["bảng không bắt đầu ở A1", "ngày-giờ yyyy/mm/dd hh:mm", "thời lượng [h]:mm", "dòng trống giữa bảng",
                        "header lặp giữa bảng", "used range tới dòng 10000", "ngoài vùng in", "COUNTIF / SUMIF", "tổng giờ > 24"],
              tool_notes=notes("B4"))
    s = b.sheet("作業記録")
    s.widths({"A": 2, "B": 9, "C:D": 17, "E": 9, "F": 16, "G": 8, "H": 8, "I": 26})
    s.v("A1", "清掃作業記録（2025年10月）", **BOLD)
    hdr = ["作業ID", "開始日時", "終了日時", "作業時間", "現場", "担当", "区分"]
    rng = random.Random(1010)
    sites = ["駅前第一ビル", "みなと倉庫棟", "さくら医療モール", "北口オフィス"]
    staff = ["佐野", "江口", "宮内", "大森", "千葉"]
    kinds = ["日常", "定期", "特別"]
    s.row("B3", hdr, **HDR)
    r = 4
    first_data, recs, blank_rows, rep_rows = r, [], [], []
    n = 0
    for week in range(4):
        if week == 1 or week == 3:
            for j in range(7):
                s.blank(xl_rowcol_to_cell(r - 1, 1 + j), **BOX)
            blank_rows.append(r)
            r += 1
        elif week == 2:
            s.row(f"B{r}", hdr, **HDR)
            rep_rows.append(r)
            r += 1
        for k in range(10):
            n += 1
            day = dt.date(2025, 10, 1) + dt.timedelta(days=week * 7 + k % 7)
            night = rng.random() < 0.3
            st = dt.datetime.combine(day, dt.time(22, 0) if night else dt.time(rng.choice([7, 8, 9, 13]), rng.choice([0, 30])))
            en = st + dt.timedelta(minutes=rng.choice([90, 150, 210, 270, 300]))
            kd = rng.choice(kinds)
            s.v(f"B{r}", f"C-{n:03d}", **BOX)
            s.v(f"C{r}", st, DTM, **BOX)
            s.v(f"D{r}", en, DTM, **BOX)
            dur = as_serial(en) - as_serial(st)
            s.f(f"E{r}", f"=D{r}-C{r}", dur, DUR, "作業時間 = 終了日時 − 開始日時", **BOX)
            s.row(f"F{r}", [rng.choice(sites), rng.choice(staff), kd], **BOX)
            recs.append((r, kd, dur))
            r += 1
    last = r - 1
    s.v(f"I{recs[3][0]}", "鍵の返却が遅れた（社内メモ）")
    s.v(f"I{recs[17][0]}", "追加請求の可能性あり（社内メモ）")
    for rr in range(last + 1, 10001):  # cells formatted far below the data: the used range ends at row 10000
        for j in range(7):
            s.ws.write_blank(rr - 1, 1 + j, None, b.fmt(None, **BOX))
    s.used_range = "A1:I10000"
    s.print_area(f"A1:H{last}")
    s.table("T1", f"B3:H{last}", 1, hdr, "作業記録", "DB", len(recs),
            f"dòng trống {blank_rows}, dòng header lặp {rep_rows} không phải dữ liệu; E là công thức thời lượng; "
            f"ô B..H từ dòng {last + 1} tới 10000 chỉ có viền (trống)")
    s.region(f"I{first_data}:I{last}", "internal_note_outside_print", "ignore", "cột I ngoài vùng in, ghi chú nội bộ")
    t = b.sheet("集計")
    t.widths({"A": 8, "B": 8, "C": 10})
    t.row("A1", ["区分", "件数", "合計時間"], **HDR)
    R = f"作業記録!$H${first_data}:$H${last}"
    E = f"作業記録!$E${first_data}:$E${last}"
    for i, kd in enumerate(kinds):
        rr = 2 + i
        t.v(f"A{rr}", kd, **BOX)
        t.f(f"B{rr}", f'=COUNTIF({R},A{rr})', sum(1 for x in recs if x[1] == kd), None, f"件数({kd})", **BOX)
        tot = 0.0
        for x in recs:
            if x[1] == kd:
                tot += x[2]
        t.f(f"C{rr}", f'=SUMIF({R},A{rr},{E})', tot, DUR, f"合計時間({kd})", **BOX)
    t.v("A5", "合計", **BOX)
    t.f("B5", "=SUM(B2:B4)", len(recs), None, "件数合計", **BOX)
    allsum = sum(x[2] for x in recs)
    t.f("C5", "=SUM(C2:C4)", allsum, DUR, "合計時間 (>24h nên phải dùng [h]:mm)", **BOX)
    t.table("T2", "A1:C5", 1, ["区分", "件数", "合計時間"], "区分別集計", "DB", 4, "C là thời lượng [h]:mm, tổng > 24 giờ")
    return b.close()


# ---- C: Semi-structured -------------------------------------------------------------------------------------------

def c1(out):
    b = Book2(out, "C1_Translation_Invoice.xlsx", group="Semi-structured", level=1, title="Translation invoice (USD / EUR)",
              description="Hoá đơn dịch thuật bằng tiếng Anh (giả) gửi khách nước ngoài: tiền USD \"$\"#,##0.00, chiết khấu 3.50% "
                          "hiển thị trong ngoặc ($70.49), thuế 0.00%, quy đổi sang EUR \"€\"#,##0.00; ngày yyyy-mm-dd.",
              route="JSON", plan_days=["D2"],
              features=["tiếng Anh", "USD $#,##0.00", "EUR €#,##0.00", "âm trong ngoặc ($...)", "% 2 số lẻ", "ngày yyyy-mm-dd",
                        "số lẻ (0.12 × 12345)"],
              tool_notes=notes("C1"))
    s = b.sheet("Invoice")
    s.widths({"A": 40, "B": 8, "C": 10, "D": 12, "E": 14})
    s.v("A1", "INVOICE", bold=True, font_size=14)
    s.v("A3", "Kitsune Lingua Works (fictitious)")
    s.v("A4", "Bill to: Kestrel Herbal GmbH (fictitious)")
    s.v("D3", "Invoice No.")
    s.v("E3", "KLW-25-0417")
    s.v("D4", "Invoice date")
    s.v("E4", dt.date(2025, 11, 12), ISO)
    s.v("D5", "Due date")
    s.v("E5", dt.date(2025, 12, 12), ISO)
    hdr = ["Description", "Unit", "Qty", "Rate (USD)", "Amount (USD)"]
    s.row("A8", hdr, **HDR)
    items = [("Translation JA>EN, product leaflet", "word", 12345, Decimal("0.12")),
             ("Proofreading by second linguist", "hour", Decimal("6.5"), Decimal("45")),
             ("DTP layout", "page", 8, Decimal("30")),
             ("Terminology list update", "item", 1, Decimal("0"))]
    for i, (d, u, q, rate) in enumerate(items):
        r = 9 + i
        s.row(f"A{r}", [d, u], **BOX)
        s.v(f"C{r}", q, None, **BOX)
        s.v(f"D{r}", rate, USD, **BOX)
        s.f(f"E{r}", f"=C{r}*D{r}", q * rate, USD, "Amount = Qty × Rate", **BOX)
    last = 8 + len(items)
    sub = sum(q * rate for _, _, q, rate in items)
    rate = Decimal("0.035")
    disc = -(sub * rate).quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert abs(sub * rate * 100 % 1 - Decimal("0.5")) > Decimal("0.001")
    s.v(f"D{last + 2}", "Subtotal")
    s.f(f"E{last + 2}", f"=SUM(E9:E{last})", sub, USD, "Subtotal = sum of amounts")
    s.v(f"C{last + 3}", rate, PCT2)
    s.v(f"D{last + 3}", "Discount")
    s.f(f"E{last + 3}", f"=-ROUND(E{last + 2}*C{last + 3},2)", disc, USDN, "Discount = −ROUND(Subtotal × rate, 2)")
    s.v(f"C{last + 4}", Decimal("0"), PCT2)
    s.v(f"D{last + 4}", "Tax")
    s.f(f"E{last + 4}", f"=ROUND((E{last + 2}+E{last + 3})*C{last + 4},2)", Decimal("0.00"), USD, "Tax = (Subtotal + Discount) × rate (export: 0%)")
    total = sub + disc
    s.v(f"D{last + 5}", "Total (USD)", bold=True)
    s.f(f"E{last + 5}", f"=E{last + 2}+E{last + 3}+E{last + 4}", total, USD, "Total = Subtotal + Discount + Tax", bold=True)
    s.v(f"A{last + 7}", "For reference only: EUR equivalent at 0.9250 EUR per USD")
    s.v(f"D{last + 7}", Decimal("0.925"))
    eur = (total * Decimal("0.925")).quantize(Decimal("0.01"), ROUND_HALF_UP)
    assert abs(total * Decimal("0.925") * 100 % 1 - Decimal("0.5")) > Decimal("0.001")
    s.f(f"E{last + 7}", f"=ROUND(E{last + 5}*D{last + 7},2)", eur, EUR, "EUR = ROUND(Total USD × rate, 2)")
    s.v(f"A{last + 9}", "Payment: bank transfer within 30 days. Bank charges are borne by the payer.")
    s.region("A1:E5", "header_block", "JSON", "issuer, client, invoice no., dates")
    s.table("T1", f"A8:E{last}", 1, hdr, "Line items", "JSON", len(items), "Qty E10 = 6.5; D12 = $0.00 (free item)")
    s.region(f"C{last + 2}:E{last + 5}", "totals", "JSON", "discount rate C, tax rate C (0.00%), total")
    s.region(f"A{last + 7}:E{last + 7}", "fx_reference", "JSON", "EUR only for reference; the invoice currency is USD")
    s.region(f"A{last + 9}", "payment_terms", "RAG")
    return b.close()


def quote_jp(s: Sheet2, *, zipcode, addr, to, date_text, date_iso, no, items, discount=None, text_discount=None):
    """One renovation quote on one sheet. Returns (total cell, total)."""
    s.widths({"A": 5, "B": 34, "C": 7, "D": 6, "E": 12, "F": 13})
    s.v("A1", "御見積書", bold=True, font_size=14)
    s.v("A3", zipcode)
    s.v("A4", addr)
    s.v("A5", to, bold=True)
    s.v("E3", "見積日")
    s.v("F3", date_text, means=date_iso)
    s.v("E4", "有効期限")
    s.v("F4", "発行日より３０日")
    s.v("E5", "見積No.")
    s.v("F5", no)
    s.v("A7", "下記の通りお見積り申し上げます。")
    hdr = ["No", "工事項目", "数量", "単位", "単価", "金額"]
    s.row("A9", hdr, **HDR)
    rows = list(items) + ([("お値引き", 1, "式", -discount)] if discount else [])
    r = 10
    for i, (name, q, u, p) in enumerate(rows, 1):
        s.v(f"A{r}", i, **BOX)
        s.v(f"B{r}", name, **BOX)
        s.v(f"C{r}", q, **BOX)
        s.v(f"D{r}", u, **BOX)
        s.v(f"E{r}", p, TRI, **BOX)
        s.f(f"F{r}", f"=C{r}*E{r}", q * p, TRI, "金額 = 数量 × 単価", **BOX)
        r += 1
    if text_discount:
        s.v(f"A{r}", len(rows) + 1, **BOX)
        s.v(f"B{r}", "お値引き", **BOX)
        s.v(f"F{r}", text_discount, **BOX)
        r += 1
    last = r - 1
    sub = sum(q * p for _, q, _, p in rows)
    tax = int(xrounddown(float(sub) * 0.1))
    s.v(f"E{last + 1}", "小計")
    s.f(f"F{last + 1}", f"=SUM(F10:F{last})", sub, TRI, "小計 = 金額の合計" + ("（文字の値引きは含まれない）" if text_discount else ""))
    s.v(f"E{last + 2}", "消費税(10%)")
    s.f(f"F{last + 2}", f"=ROUNDDOWN(F{last + 1}*0.1,0)", tax, TRI, "消費税 = ROUNDDOWN(小計 × 10%)")
    s.v(f"E{last + 3}", "合計", bold=True)
    s.f(f"F{last + 3}", f"=F{last + 1}+F{last + 2}", sub + tax, TRI, "合計 = 小計 + 消費税", bold=True)
    s.region("A1:F7", "header_block", "JSON", "宛先・見積日（文字）・見積No.")
    s.table("T1", f"A9:F{last}", 1, hdr, f"見積明細 {no}", "JSON", len(rows) + (1 if text_discount else 0),
            ("値引きは数値 −" + f"{discount:,}" + "（▲表示）" if discount else "") +
            (f"F{last} là CHỮ '{text_discount}': SUM bỏ qua, tổng KHÔNG trừ khoản này" if text_discount else ""))
    s.region(f"E{last + 1}:F{last + 3}", "totals", "JSON")
    return f"F{last + 3}", sub + tax


def c2(out):
    b = Book2(out, "C2_リフォーム見積書.xlsx", group="Semi-structured", level=2, title="住宅リフォーム 見積書（1シート1件）",
              description="Báo giá sửa nhà (giả): mỗi sheet một báo giá, tên sheet có khoảng trắng và ký hiệu (No.101 (田中様), "
                          "No.102 鈴木様 #2, No.103 & 追加工事); ngày báo giá là CHỮ mỗi sheet một kiểu; địa chỉ số toàn góc, 〒, ㈱; "
                          "giảm giá là số âm hiển thị ▲; sheet 一覧 lấy tổng từ từng sheet bằng tham chiếu có dấu nháy.",
              route="JSON", plan_days=["D2"],
              features=["1 báo giá / 1 sheet", "tên sheet có khoảng trắng / ký hiệu", "ngày lưu dạng chữ", "số toàn góc trong chữ",
                        "〒 ㈱", "▲ số âm", "tham chiếu sheet có dấu nháy", "header không ở dòng 1"],
              tool_notes=notes("C2"))
    lst = b.sheet("一覧")
    q = [dict(name="No.101 (田中様)", zipcode="〒９９０－０８１２", addr="架空県すずらん市あおば町３－１２－５",
              to="田中 一郎 様", date_text="令和7年11月12日", date_iso="2025-11-12", no="No.101",
              items=[("システムキッチン交換（Ｗ２５５０）", 1, "式", 980000), ("給排水管 切替工事", 1, "式", 85000),
                     ("内装（クロス張替）", 24, "㎡", 1500)], discount=20000),
         dict(name="No.102 鈴木様 #2", zipcode="〒９９０－０１０５", addr="架空県すずらん市みなみ台１丁目８番地",
              to="鈴木 花子 様", date_text="R7.11.14", date_iso="2025-11-14", no="No.102",
              items=[("ユニットバス交換（１６１６サイズ）", 1, "台", 720000), ("浴室ドア交換", 1, "枚", 68000),
                     ("既存撤去・処分費", 1, "式", 45000)], discount=15000),
         dict(name="No.103 & 追加工事", zipcode="〒９９０－２２３１", addr="架空県すずらん市かわせみ町５５－２ ㈱みのり商会ビル２Ｆ",
              to="㈱みのり商会 御中", date_text="2025年11月20日", date_iso="2025-11-20", no="No.103",
              items=[("事務所床 タイルカーペット", 48, "㎡", 6200), ("ＬＥＤ照明器具 交換", 12, "台", 14500),
                     ("夜間作業割増", 1, "式", 30000)], discount=None)]
    lst.widths({"A": 22, "B": 10, "C": 20, "D": 18, "E": 14})
    lh = ["シート", "見積No.", "宛名", "見積日（文字）", "合計"]
    lst.row("A1", lh, **HDR)
    totals = []
    for x in q:
        name = x.pop("name")
        cell, total = quote_jp(b.sheet(name), **x)
        totals.append((name, x, cell, total))
    for i, (name, x, cell, total) in enumerate(totals):
        r = 2 + i
        lst.v(f"A{r}", name, **BOX)
        lst.f(f"B{r}", f"='{name}'!F5", x["no"], None, **BOX)
        lst.f(f"C{r}", f"='{name}'!A5", x["to"], None, **BOX)
        lst.f(f"D{r}", f"='{name}'!F3", x["date_text"], None, **BOX)
        lst.f(f"E{r}", f"='{name}'!{cell}", total, TRI, f"合計 ← シート「{name}」", **BOX)
    lst.table("T0", "A1:E4", 1, lh, "見積一覧", "ignore", 3, "bảng phụ lấy lại số từ các sheet báo giá (công thức có dấu nháy quanh tên sheet)")
    return b.close()


def c3(out):
    b = Book2(out, "C3_貸会議室利用明細.xlsx", group="Semi-structured", level=3, title="貸会議室 ご利用明細書",
              description="Bảng kê thuê phòng họp (giả): sheet bị khoá; ngày-giờ phát hành; mỗi lượt có ngày, giờ bắt đầu/kết thúc (h:mm), "
                          "thời lượng [h]:mm bằng công thức, tiền = ROUND(thời lượng×24×đơn giá); 1 dòng hoàn tiền huỷ (−) hiển thị "
                          "(5,000); tổng giờ > 24 ([h]:mm); tiêu đề và ghi chú gộp ô; comment.",
              route="JSON", plan_days=["D2"],
              features=["sheet bị khoá", "ngày-giờ", "thời gian h:mm", "thời lượng [h]:mm", "giờ × 24 × đơn giá", "số âm (5,000)",
                        "ô gộp", "comment", "tổng giờ > 24"],
              tool_notes=notes("C3"))
    s = b.sheet("利用明細")
    s.widths({"A": 12, "B": 14, "C:D": 7, "E": 9, "F": 10, "G": 12})
    s.m("A1:G1", "ご利用明細書", align="center", bold=True, font_size=14)
    s.v("A3", "合同会社ルミナ企画 御中", bold=True)
    s.v("F3", "発行日時")
    s.v("G3", dt.datetime(2025, 11, 12, 17, 45), DTM)
    s.v("F4", "明細No.")
    s.v("G4", "MR-2511-034")
    hdr = ["利用日", "部屋", "開始", "終了", "利用時間", "時間単価", "金額"]
    s.row("A6", hdr, **HDR)
    uses = [(dt.date(2025, 10, 3), "会議室A（12名）", dt.time(9, 30), dt.time(13, 0), 4400),
            (dt.date(2025, 10, 9), "会議室B（30名）", dt.time(13, 0), dt.time(18, 30), 8800),
            (dt.date(2025, 10, 17), "会議室A（12名）", dt.time(10, 0), dt.time(17, 30), 4400),
            (dt.date(2025, 10, 24), "ホール（80名）", dt.time(8, 30), dt.time(20, 0), 16000),
            (dt.date(2025, 10, 30), "会議室B（30名）", dt.time(9, 0), dt.time(12, 30), 8800)]
    durs, amts = [], []
    for i, (d, room, st, en, rate) in enumerate(uses):
        r = 7 + i
        s.v(f"A{r}", d, DATE, **BOX)
        s.v(f"B{r}", room, **BOX)
        s.v(f"C{r}", st, TIME, **BOX)
        s.v(f"D{r}", en, TIME, **BOX)
        dur = as_serial(en) - as_serial(st)
        s.f(f"E{r}", f"=D{r}-C{r}", dur, DUR, "利用時間 = 終了 − 開始", **BOX)
        s.v(f"F{r}", rate, INT, **BOX)
        amt = xround(dur * 24 * rate)
        s.f(f"G{r}", f"=ROUND(E{r}*24*F{r},0)", amt, ACC, "金額 = ROUND(利用時間 × 24 × 時間単価)", **BOX)
        durs.append(dur)
        amts.append(amt)
    r = 7 + len(uses)
    s.v(f"A{r}", dt.date(2025, 10, 31), DATE, **BOX)
    s.v(f"B{r}", "キャンセル返金（10/31分）", **BOX)
    for col in "CDEF":
        s.blank(f"{col}{r}", **BOX)
    s.v(f"G{r}", -5000, ACC, **BOX)
    s.comment(f"G{r}", "前日キャンセルのため利用料の50%を返金")
    amts.append(Decimal(-5000))
    last = r
    tot_dur = 0.0
    for x in durs:
        tot_dur += x
    s.v(f"D{last + 2}", "合計利用時間")
    s.f(f"E{last + 2}", f"=SUM(E7:E{last})", tot_dur, DUR, "合計利用時間 (>24h)")
    sub = sum(amts)
    tax = int(xrounddown(float(sub) * 0.1))
    s.v(f"F{last + 2}", "小計")
    s.f(f"G{last + 2}", f"=SUM(G7:G{last})", sub, ACC, "小計 = 金額の合計（返金を含む）")
    s.v(f"F{last + 3}", "消費税10%")
    s.f(f"G{last + 3}", f"=ROUNDDOWN(G{last + 2}*0.1,0)", tax, ACC, "消費税 = ROUNDDOWN(小計 × 10%)")
    s.v(f"F{last + 4}", "ご請求額", bold=True)
    s.f(f"G{last + 4}", f"=G{last + 2}+G{last + 3}", sub + tax, ACC, "ご請求額 = 小計 + 消費税", bold=True)
    s.m(f"A{last + 6}:G{last + 7}", "※利用時間は30分単位で計算しています。キャンセル料は利用日の前日50%、当日100%です。", **WRAP)
    s.protect("room-lock")
    s.region("A1:G4", "header_block", "JSON", "宛先・発行日時（ngày-giờ）・明細No.")
    s.table("T1", f"A6:G{last}", 1, hdr, "利用明細", "JSON", len(uses) + 1,
            f"dòng {last} là hoàn tiền (số âm, không có giờ); E là thời lượng [h]:mm (số thập phân của ngày)")
    s.region(f"D{last + 2}:G{last + 4}", "totals", "JSON")
    s.region(f"A{last + 6}:G{last + 7}", "note_merged", "Rules", "quy tắc tính giờ và phí huỷ")
    return b.close()


# ---- D: Mixed -----------------------------------------------------------------------------------------------------

def d2(out):
    b = Book2(out, "D2_フィットネス勤務集計.xlsx", group="Mixed", level=2, title="フィットネスクラブ 月次勤務集計",
              description="Tổng hợp giờ làm hằng tháng của câu lạc bộ thể hình (giả): sheet ルール (quy tắc dạng chữ), 12 sheet tháng "
                          "2025-04 … 2026-03 cùng mẫu (giờ ca hh:mm, tổng giờ [h]:mm, lương = ROUND(giờ×24×đơn giá)), sheet 年間 "
                          "lấy dòng tổng của từng tháng.",
              route="Rules (ルール) + DB (12 sheet tháng)", plan_days=["D2"],
              features=["12 sheet cùng mẫu", "thời gian hh:mm", "thời lượng [h]:mm", "giờ × 24 × đơn giá", "quy tắc dạng chữ",
                        "tham chiếu sang sheet tên có dấu -", "header không ở dòng 1"],
              tool_notes=notes("D2"))
    ru = b.sheet("ルール")
    ru.widths({"A": 5, "B": 80})
    ru.row("A1", ["No", "ルール"], **HDR)
    rules = ["支給額は「総勤務時間 × 時給」を円未満四捨五入する。",
             "総勤務時間は15分単位で集計する（タイムカードの端数は切り捨て）。",
             "基本シフトは目安であり、実際の勤務時間は総勤務時間欄で管理する。",
             "時給は4円単位で設定する。",
             "月をまたぐ夜間勤務は開始日の月に計上する。"]
    for i, x in enumerate(rules):
        ru.row(f"A{2 + i}", [i + 1, x], **WRAP)
    ru.table("T1", f"A1:B{1 + len(rules)}", 1, ["No", "ルール"], "勤務ルール", "Rules", len(rules))
    staff = [("高木", dt.time(6, 0), dt.time(15, 0), 1200), ("森", dt.time(9, 30), dt.time(18, 30), 1160),
             ("村井", dt.time(13, 0), dt.time(22, 0), 1100), ("小池", dt.time(16, 0), dt.time(23, 0), 1100),
             ("堀", dt.time(7, 0), dt.time(12, 0), 1080)]
    hdr = ["スタッフ", "基本開始", "基本終了", "勤務日数", "総勤務時間", "時給", "支給額"]
    rng = random.Random(42)
    year = []
    for y, m in MONTHS:
        nm = f"{y}-{m:02d}"
        s = b.sheet(nm)
        s.widths({"A": 10, "B:C": 8, "D": 8, "E": 10, "F": 8, "G": 12})
        s.v("A1", f"勤務集計 {y}年{m}月", **BOLD)
        s.row("A3", hdr, **HDR)
        dsum, hsum, psum = 0, 0.0, Decimal(0)
        for i, (who, st, en, rate) in enumerate(staff):
            r = 4 + i
            days = rng.randrange(8, 23)
            quarters = days * rng.randrange(16, 33)  # 15-minute units
            dur = dt.timedelta(minutes=15 * quarters)
            pay = xround(as_serial(dur) * 24 * rate)
            s.v(f"A{r}", who, **BOX)
            s.v(f"B{r}", st, TIME0, **BOX)
            s.v(f"C{r}", en, TIME0, **BOX)
            s.v(f"D{r}", days, **BOX)
            s.v(f"E{r}", dur, DUR, **BOX)
            s.v(f"F{r}", rate, INT, **BOX)
            s.f(f"G{r}", f"=ROUND(E{r}*24*F{r},0)", pay, INT, "支給額 = ROUND(総勤務時間 × 24 × 時給)", **BOX)
            dsum += days
            hsum += as_serial(dur)
            psum += pay
        s.v("A9", "合計", **BOX)
        s.f("D9", "=SUM(D4:D8)", dsum, None, "勤務日数合計", **BOX)
        s.f("E9", "=SUM(E4:E8)", hsum, DUR, "総勤務時間合計", **BOX)
        s.f("G9", "=SUM(G4:G8)", psum, INT, "支給額合計", **BOX)
        s.table("T1", "A3:G9", 1, hdr, f"勤務集計 {nm}", "DB", 6, "dòng 9 là tổng; B/C là giờ (hh:mm), E là thời lượng [h]:mm")
        year.append((nm, dsum, hsum, psum))
    a = b.sheet("年間")
    a.widths({"A": 10, "B:D": 12})
    ah = ["月", "勤務日数", "総勤務時間", "支給額"]
    a.row("A1", ah, **HDR)
    for i, (nm, dsum, hsum, psum) in enumerate(year):
        r = 2 + i
        a.v(f"A{r}", nm, **BOX)
        a.f(f"B{r}", f"='{nm}'!D9", dsum, None, f"← {nm}!D9", **BOX)
        a.f(f"C{r}", f"='{nm}'!E9", hsum, DUR, f"← {nm}!E9", **BOX)
        a.f(f"D{r}", f"='{nm}'!G9", psum, INT, f"← {nm}!G9", **BOX)
    a.table("T2", "A1:D13", 1, ah, "年間集計", "ignore", 12, "chỉ lấy lại dòng tổng của 12 sheet tháng; cột A là chữ '2025-04' (không phải ngày)")
    b.regions.append({"sheet": "2025-04 … 2026-03", "range": "A3:G9", "kind": "same_template_x12", "route": "DB",
                      "note": "gộp 12 sheet thành 1 bảng dài (tháng lấy từ tên sheet / ô A1)"})
    return b.close()


def d3(out):
    b = Book2(out, "D3_車検整備見積.xlsx", group="Mixed", level=3, title="車検・整備 料金ルールと見積（1シート1件）",
              description="Bảng giá kiểm định – bảo dưỡng xe (giả): sheet 料金ルール có bảng giá header 2 tầng gộp ô + quy tắc dạng chữ "
                          "①②③; 3 sheet báo giá (mỗi sheet một báo giá, tên có khoảng trắng / ngoặc / ＆) lấy giá cơ bản từ sheet "
                          "quy tắc; giảm giá số âm ▲ ở một báo giá, và gõ dạng CHỮ '▲3,000' ở báo giá khác (SUM bỏ qua).",
              route="Rules (料金ルール) + JSON (báo giá)", plan_days=["D2"],
              features=["1 báo giá / 1 sheet", "tên sheet có ký hiệu", "▲ số âm", "▲ gõ dạng chữ (SUM bỏ qua)", "header 2 tầng gộp ô",
                        "công thức khác sheet", "quy tắc dạng chữ ①②③"],
              tool_notes=notes("D3"))
    ru = b.sheet("料金ルール")
    ru.widths({"A": 14, "B:E": 11})
    ru.m("A1:E1", "車検・整備 料金表（税抜・架空）", align="center", bold=True, font_size=12)
    ru.m("A3:A4", "車種区分", **HDR)
    ru.m("B3:C3", "当社手数料", **HDR)
    ru.m("D3:E3", "部品・油脂（目安）", **HDR)
    ru.row("B4", ["基本点検料", "代行手数料", "エンジンオイル", "ワイパー"], **HDR)
    prices = [("軽自動車", 16000, 9000, 3800, 2200), ("小型乗用", 19000, 9000, 4600, 2600),
              ("中型乗用", 22000, 11000, 5400, 2800), ("大型乗用", 26000, 11000, 6800, 3200)]
    for i, row in enumerate(prices):
        ru.v(f"A{5 + i}", row[0], **BOX)
        ru.row(f"B{5 + i}", list(row[1:]), [INT] * 4, **BOX)
    ru.table("T1", "A3:E8", 2, ["車種区分", "当社手数料/基本点検料", "当社手数料/代行手数料", "部品・油脂（目安）/エンジンオイル",
                                "部品・油脂（目安）/ワイパー"], "料金表", "DB", 4)
    rules = ["①見積の基本点検料・代行手数料は上表の車種区分による。",
             "②リピーター割引：前回も当社で車検を受けた場合、3,000円を値引きする。",
             "③代車は1日1,100円（3日目以降は無料）。",
             "④部品・油脂は目安であり、実際の交換内容により変わる。"]
    for i, x in enumerate(rules):
        ru.v(f"A{11 + i}", x)
    ru.region(f"A11:A{10 + len(rules)}", "rules_text", "Rules", "quy tắc dạng chữ; ② tương ứng dòng 値引き trong báo giá")

    def quote(name, cust, car, row, extra, disc_num=None, disc_text=None):
        s = b.sheet(name)
        s.widths({"A": 30, "B": 7, "C": 12, "D": 13})
        s.m("A1:D1", "車検・整備 御見積書", align="center", bold=True, font_size=13)
        s.v("A3", cust, bold=True)
        s.v("A4", f"車種区分：{car}")
        hdr = ["項目", "数量", "単価", "金額"]
        s.row("A6", hdr, **HDR)
        lines = [("基本点検料", 1, f"=料金ルール!B{row}", prices[row - 5][1]),
                 ("代行手数料", 1, f"=料金ルール!C{row}", prices[row - 5][2])] + extra
        r = 7
        sub = 0
        for it, qn, p, pv in lines:
            s.v(f"A{r}", it, **BOX)
            s.v(f"B{r}", qn, **BOX)
            if isinstance(p, str):
                s.f(f"C{r}", p, pv, TRI, f"単価 ← 料金ルール ({car})", **BOX)
            else:
                s.v(f"C{r}", p, TRI, **BOX)
            s.f(f"D{r}", f"=B{r}*C{r}", qn * pv, TRI, "金額 = 数量 × 単価", **BOX)
            sub += qn * pv
            r += 1
        if disc_num:
            s.v(f"A{r}", "リピーター割引", **BOX)
            s.v(f"B{r}", 1, **BOX)
            s.v(f"C{r}", -disc_num, TRI, **BOX)
            s.f(f"D{r}", f"=B{r}*C{r}", -disc_num, TRI, "値引き（数値）", **BOX)
            sub -= disc_num
            r += 1
        if disc_text:
            s.v(f"A{r}", "リピーター割引", **BOX)
            s.v(f"D{r}", disc_text, align="right", **BOX)
            r += 1
        last = r - 1
        tax = int(xrounddown(float(sub) * 0.1))
        s.v(f"C{last + 1}", "小計")
        s.f(f"D{last + 1}", f"=SUM(D7:D{last})", sub, TRI, "小計 = 金額の合計" + ("（文字の▲は加算されない）" if disc_text else ""))
        s.v(f"C{last + 2}", "消費税")
        s.f(f"D{last + 2}", f"=ROUNDDOWN(D{last + 1}*0.1,0)", tax, TRI, "消費税 = ROUNDDOWN(小計 × 10%)")
        s.v(f"C{last + 3}", "合計", bold=True)
        s.f(f"D{last + 3}", f"=D{last + 1}+D{last + 2}", sub + tax, TRI, "合計 = 小計 + 消費税", bold=True)
        note = f"D{last} là CHỮ '{disc_text}': SUM bỏ qua, khoản giảm theo quy tắc ② KHÔNG được trừ — cần gắn cờ" if disc_text else ""
        s.table("T1", f"A6:D{last}", 1, hdr, f"見積明細 {name}", "JSON", len(lines) + (1 if disc_num or disc_text else 0), note)
        s.region("A1:D4", "header_block", "JSON")
        s.region(f"C{last + 1}:D{last + 3}", "totals", "JSON")

    quote("見積① 軽 (R7-11)", "山口 健 様", "軽自動車", 5, [("エンジンオイル交換", 1, 3800, 3800), ("ブレーキフルード交換", 1, 4500, 4500)],
          disc_num=3000)
    quote("見積② 小型＆代車", "有限会社 さくら運送 御中", "小型乗用", 6,
          [("エンジンオイル交換", 1, 4600, 4600), ("ワイパーゴム交換", 2, 1300, 1300), ("代車（3日）", 2, 1100, 1100)],
          disc_text="▲3,000")
    quote("見積③-保留(再見積)", "中村 美咲 様", "中型乗用", 7, [("バッテリー交換", 1, 18500, 18500), ("タイヤ4本交換", 4, 12800, 12800)])
    return b.close()


def d4(out):
    b = Book2(out, "D4_マンション管理費按分.xlsx", group="Mixed", level=4, title="マンション管理費 按分ルールと計算",
              description="Phân bổ phí quản lý chung cư (giả): sheet 按分計算 bị khoá, có 2 bảng nằm cạnh nhau trên cùng các dòng "
                          "(費目 | 住戸), tỷ lệ sở hữu 0.00%, phí tháng = ROUND, chia 3 toà 10000/3 hiển thị 3,333 ×3 nhưng tổng 10,000; "
                          "công thức trả \"\"; một số đơn giá lấy từ sheet 原価 ẩn kiểu very hidden; ghi chú nội bộ ngoài vùng in; "
                          "sheet 説明 là quy tắc dạng chữ.",
              route="Rules (説明, công thức) + DB (住戸) ; 原価 = ignore", plan_days=["D2"],
              features=["sheet very hidden", "sheet bị khoá", "2 bảng cạnh nhau", "% 2 số lẻ", "1/3 hiển thị làm tròn",
                        "tổng hiển thị ≠ cộng các số hiển thị", "công thức trả \"\"", "công thức lấy từ sheet very hidden",
                        "ngoài vùng in", "quy tắc dạng chữ"],
              tool_notes=notes("D4"))
    s = b.sheet("按分計算")
    ex = b.sheet("説明")
    c = b.sheet("原価", very_hidden=True)
    c.widths({"A": 18, "B": 10})
    c.row("A1", ["項目", "単価"], **HDR)
    c.row("A2", ["管理会社手数料率", Decimal("0.085")], [None, DEC3])
    c.row("A3", ["清掃単価(円/月)", 182000], [None, INT])
    c.region("A1:B3", "internal_cost", "ignore", "sheet very hidden: giá vốn nội bộ, không đưa cho người dùng nhưng công thức dùng tới")
    s.widths({"A": 16, "B": 11, "C": 12, "D": 2, "E": 7, "F": 10, "G": 9, "H": 11, "I": 12, "J": 2, "K": 30})
    s.v("A1", "管理費按分計算（2025年度・架空）", **BOLD)
    lh = ["費目", "年額", "按分方法"]
    s.row("A3", lh, **HDR)
    fee_rows = [("管理委託費", 2_400_000, "面積比"), ("清掃費", None, "面積比"), ("共用部電気代", 960_000, "面積比"),
                ("保険料", 300_000, "面積比")]
    year_total = 0
    for i, (nm, amt, how) in enumerate(fee_rows):
        r = 4 + i
        s.v(f"A{r}", nm, **BOX)
        if amt is None:
            amt = 182000 * 12
            s.f(f"B{r}", "=原価!B3*12", amt, INT, "清掃費 = 原価!B3 (sheet very hidden) × 12", **BOX)
        else:
            s.v(f"B{r}", amt, INT, **BOX)
        s.v(f"C{r}", how, **BOX)
        year_total += amt
    s.v("A8", "合計", **BOX)
    s.f("B8", "=SUM(B4:B7)", year_total, INT, "年額合計", **BOX)
    s.blank("C8", **BOX)
    rh = ["住戸", "面積(㎡)", "持分割合", "月額管理費", "備考"]
    s.row("E3", rh, **HDR)
    units = [("101", Decimal("62.40")), ("102", Decimal("71.85")), ("201", Decimal("62.40")), ("202", Decimal("88.10")),
             ("301", Decimal("45.25"))]
    area_sum = sum(a for _, a in units)
    area_sum_f = 0.0
    for _, a in units:
        area_sum_f += float(a)
    for i, (u, a) in enumerate(units):
        r = 4 + i
        share = float(a) / area_sum_f
        monthly = xround(year_total * share / 12)
        s.v(f"E{r}", u, **BOX)
        s.v(f"F{r}", a, DEC2, **BOX)
        s.f(f"G{r}", f"=F{r}/SUM($F$4:$F$8)", share, PCT2, "持分割合 = 面積 / 面積合計", **BOX)
        s.f(f"H{r}", f"=ROUND($B$8*G{r}/12,0)", monthly, INT, "月額管理費 = ROUND(年額合計 × 持分割合 / 12)", **BOX)
        s.f(f"I{r}", f'=IF(F{r}<50,"小規模住戸","")', "小規模住戸" if a < 50 else "", None, "備考: 50㎡未満なら「小規模住戸」, còn lại \"\"", **BOX)
    s.v("E9", "合計", **BOX)
    s.f("F9", "=SUM(F4:F8)", area_sum, DEC2, "面積合計", **BOX)
    s.f("G9", "=SUM(G4:G8)", 1.0, PCT2, "持分合計", **BOX)
    s.blank("H9", **BOX)
    s.blank("I9", **BOX)
    s.v("A11", "共用灯（3棟按分）", **BOLD)
    s.row("A12", ["区分", "金額"], **HDR)
    s.v("A13", "年額", **BOX)
    s.v("B13", 10000, INT, **BOX)
    third = 10000 / 3
    for i, t in enumerate(["A棟", "B棟", "C棟"]):
        r = 14 + i
        s.v(f"A{r}", t, **BOX)
        s.f(f"B{r}", "=$B$13/3", third, INT, "1棟分 = 年額 / 3 (3333.333…, hiển thị 3,333)", **BOX)
    s.v("A17", "3棟合計", **BOX)
    s.f("B17", "=SUM(B14:B16)", 10000, INT, "3棟合計 = 10,000 (cộng 3 số hiển thị 3,333 sẽ ra 9,999)", **BOX)
    s.v("A19", "管理会社手数料率")
    s.f("B19", "=原価!B2", Decimal("0.085"), PCT2, "手数料率 ← 原価!B2 (very hidden)")
    s.v("K3", "社内メモ：清掃単価は原価シートで管理。来期は5%値上げ交渉中。", **WRAP)
    s.print_area("A1:I19")
    s.protect("anbun-lock")
    s.table("T1", "A3:C8", 1, lh, "費目別年額", "DB", 5, "dòng 8 là tổng; B5 lấy từ sheet very hidden 原価")
    s.table("T2", "E3:I9", 1, rh, "住戸別管理費", "DB", 6,
            "nằm cạnh T1 trên cùng dòng 3–8 (cột D trống ngăn cách); dòng 9 là tổng; I là \"\" trừ 301; G là tỷ lệ số thực")
    s.table("T3", "A12:B17", 1, ["区分", "金額"], "共用灯按分", "Rules", 5,
            "B14:B16 = 3333.333…: hiển thị 3,333 nhưng B17 = 10,000")
    s.region("K3", "internal_note_outside_print", "ignore", "ngoài vùng in A1:I19")
    s.region("A19:B19", "rate_from_hidden_sheet", "ignore", "tỷ lệ phí nội bộ lấy từ sheet very hidden")
    ex.widths({"A": 5, "B": 80})
    ex.row("A1", ["No", "按分ルール"], **HDR)
    rules = ["管理費は費目の年額合計を各住戸の専有面積比（持分割合）で按分し、12で割って円未満を四捨五入する。",
             "専有面積が50㎡未満の住戸は「小規模住戸」として備考に表示する（金額は変わらない）。",
             "共用灯の電気代は3棟で均等に按分する。端数は表示上切り捨てられるが、合計は年額と一致させる。",
             "持分割合は小数点以下2桁のパーセントで表示する。"]
    for i, x in enumerate(rules):
        ex.row(f"A{2 + i}", [i + 1, x], **WRAP)
    ex.table("T1", f"A1:B{1 + len(rules)}", 1, ["No", "按分ルール"], "按分ルール", "Rules", len(rules))
    return b.close()


BUILDERS = [a1, a2, a3, b1, b2, b3, b4, c1, c2, c3, d2, d3, d4]


# ---- check --------------------------------------------------------------------------------------------------------

def _gannen_accepted(exp: dict) -> set[str]:
    """LibreOffice 26.2 does not know the [$-ja-JP-x-gannen] locale: it shows the serial number instead of the
    date. Excel (ja-JP) shows 令和元年5月1日 etc. Only these exact problem lines (cell in the gannen format and
    LibreOffice showing exactly that cell's serial) are accepted; any other mismatch still fails."""
    ok = set()
    for sh in exp["sheets"]:
        for c in sh["cells"]:
            if c.get("number_format") == GANNEN:
                ok.add(f"{exp['file']} {sh['name']}!{c['addr']}: expected {c['display']!r}, LibreOffice shows {str(c['serial'])!r}")
    return ok


def _empty_string_accepted(exp: dict) -> set[str]:
    """A cell holding an empty string (shared string "") is text for Excel: ISBLANK() of it is FALSE (the
    well-known "looks blank but is not" cell left by pasting ="" as values). LibreOffice 26.2 drops the empty
    string on import, so ISBLANK() there is TRUE. Accepted only for =ISBLANK(<one cell>) whose target is
    recorded as an empty string; the file itself is checked separately to really contain "" (openpyxl)."""
    ok = set()
    for sh in exp["sheets"]:
        empty_str = {c["addr"] for c in sh["cells"] if c["type"] == "text" and c["value"] == "" and "formula" not in c}
        for c in sh["cells"]:
            m = re.fullmatch(r"=ISBLANK\(([A-Z]+\d+)\)", c.get("formula", ""))
            if m and m.group(1) in empty_str and c["value"] is False:
                ok.add(f"{exp['file']} {sh['name']}!{c['addr']}: expected 'FALSE', LibreOffice shows 'TRUE'")
    return ok


def check_large(xlsx: Path, exp: dict) -> list[str]:
    """Large file: every cell as LibreOffice shows it, rebuilt into rows; the display checksum must match, the
    sampled cells must match exactly, and nothing may sit outside the table."""
    lt = exp["large_table_check"]
    with tempfile.TemporaryDirectory() as t:
        shown = shown_recalculated(xlsx, Path(t))
    got = shown.get(lt["sheet"], {})
    probs = []
    sh = next(s for s in exp["sheets"] if s["name"] == lt["sheet"])
    for c in sh["cells"]:
        if got.get(c["addr"], "") != c["display"]:
            probs.append(f"{xlsx.name} {sh['name']}!{c['addr']}: expected {c['display']!r}, LibreOffice shows {got.get(c['addr'], '')!r}")
    n_rows, n_cols = lt["data_rows"] + 1, lt["columns"]
    sha = hashlib.sha256()
    for r in range(n_rows):
        sha.update(("\t".join(got.get(xl_rowcol_to_cell(r, c), "") for c in range(n_cols)) + "\n").encode("utf-8"))
    if sha.hexdigest() != lt["sha256_display"]:
        probs.append(f"{xlsx.name}: display checksum differs")
    outside = [a for a in got if xl_cell_to_rowcol(a)[0] >= n_rows or xl_cell_to_rowcol(a)[1] >= n_cols]
    if outside:
        probs.append(f"{xlsx.name}: cells outside the table {outside[:5]}")
    print(f"{xlsx.name}: {len(sh['cells'])} sampled cells, checksum over {n_rows} rows x {n_cols} columns compared")
    return probs


def check_d2(out: Path) -> list[str]:
    exps = {js.name: json.loads(js.read_text(encoding="utf-8")) for js in sorted(out.glob("*.json")) if js.name != "index.json"}
    large = {k for k, e in exps.items() if "large_table_check" in e}
    problems: list[str] = []
    accepted = accepted_empty = 0
    with tempfile.TemporaryDirectory() as t:  # the base check on every file except the large one
        tmp = Path(t)
        for k in exps:
            if k not in large:
                for suf in (".json", ".xlsx"):
                    (tmp / Path(k).with_suffix(suf).name).symlink_to((out / Path(k).with_suffix(suf).name).resolve())
        gannen = set().union(*(_gannen_accepted(e) for k, e in exps.items() if k not in large))
        empty = set().union(*(_empty_string_accepted(e) for k, e in exps.items() if k not in large))
        for p in check(tmp):
            if p in gannen:
                accepted += 1
            elif p in empty:
                accepted_empty += 1
            else:
                problems.append(p)
    if accepted:
        print(f"accepted: {accepted} cells in [$-ja-JP-x-gannen] that LibreOffice shows as the serial number (Excel ja-JP shows 元年)")
    if accepted_empty:
        print(f"accepted: {accepted_empty} ISBLANK() of an empty-string cell: LibreOffice TRUE, Excel FALSE")
    for k in large:
        problems += check_large(out / Path(k).with_suffix(".xlsx"), exps[k])
    for k, e in exps.items():  # structure the base check does not cover
        xlsx = out / Path(k).with_suffix(".xlsx")
        wb = openpyxl.load_workbook(xlsx, read_only=k in large)
        if wb.sheetnames != [s["name"] for s in e["sheets"]]:
            problems.append(f"{k}: sheet names / order {wb.sheetnames}")
        lock = bool(wb.security and wb.security.lockStructure)
        if lock != bool(e.get("workbook_protection")):
            problems.append(f"{k}: workbook structure lock {lock}")
        if k in large:
            wb.close()
            continue
        for sh in e["sheets"]:
            ws = wb[sh["name"]]
            if bool(ws.protection.sheet) != bool(sh.get("protection")):
                problems.append(f"{k} {sh['name']}: sheet protection {ws.protection.sheet}")
            if sh.get("used_range") and ws.dimensions != sh["used_range"]:
                problems.append(f"{k} {sh['name']}: used range {ws.dimensions} != {sh['used_range']}")
            if sorted(c for c, d in ws.column_dimensions.items() if d.hidden) != sorted(sh["hidden_cols"]):
                problems.append(f"{k} {sh['name']}: hidden columns differ")
            pa = ws.print_area
            want = sh["print_area"]
            if bool(pa) != bool(want) or (want and want.replace("$", "") not in str(pa).replace("$", "")):
                problems.append(f"{k} {sh['name']}: print area {pa} != {want}")
            for c in sh["cells"]:  # empty string vs empty cell, and the stored type of time-like cells
                cell = ws[c["addr"]]
                if c["type"] == "empty" and cell.value is not None:
                    problems.append(f"{k} {sh['name']}!{c['addr']}: expected an empty cell, file has {cell.value!r}")
                if c["type"] == "text" and c["value"] == "" and "formula" not in c and cell.value != "":
                    problems.append(f"{k} {sh['name']}!{c['addr']}: expected an empty string, file has {cell.value!r}")
                if c["type"] in ("time", "datetime", "duration") and "formula" not in c and cell.number_format != c["number_format"]:
                    problems.append(f"{k} {sh['name']}!{c['addr']}: number format {cell.number_format!r}")
    return problems


# ---- index / README -----------------------------------------------------------------------------------------------

def write_index(out: Path, exps: list[dict]):
    rows = []
    for e in exps:
        rows.append({"file": e["file"], "group": e["group"], "level": e["level"], "title": e["title"], "route": e["route"],
                     "plan_days": e["plan_days"], "sheets": len(e["sheets"]),
                     "cells": sum(len(s["cells"]) for s in e["sheets"]),
                     "formulas": sum(1 for s in e["sheets"] for c in s["cells"] if "formula" in c),
                     "tables": len(e["tables"]), "features": e["features"]})
    (out / "index.json").write_text(json.dumps({"levels": LEVELS, "routes": ROUTES, "files": rows}, ensure_ascii=False, indent=1),
                                    encoding="utf-8")
    L = ["# Bộ Excel giả D2: giá trị, kiểu dữ liệu và cấu trúc sheet cơ bản", "",
         "Sinh bằng `bench/make_excel_fake_d2.py` (dùng lại bộ ghi của `bench/make_excel_fake.py`). **Dev**: do agent phát triển "
         "tạo. Đáp án mỗi file ở `<tên file>.json` cùng thư mục, ghi ra cùng lúc với file nên khớp chính xác; đã kiểm bằng "
         "LibreOffice tính lại toàn bộ công thức (`--check`). Mức độ khó, nơi đưa dữ liệu: giống `data/excel_fake/core/README.md`.", "",
         "## Danh sách file", "",
         "| File | Nhóm | Mức | Ngày KH | Nơi đưa | Sheet | Ô | Công thức | Bảng | Nội dung |", "|---|---|---|---|---|---|---|---|---|---|"]
    for e, r in zip(exps, rows):
        L.append(f"| `{e['file']}` | {e['group']} | {e['level']} | {', '.join(e['plan_days'])} | {e['route']} | {r['sheets']} | "
                 f"{r['cells']} | {r['formulas']} | {r['tables']} | {e['description']} |")
    L += ["", "## Khó khăn cho công cụ trích xuất, theo file", "",
          "Ghi chú dưới đây là hành vi **đã chạy thử** với openpyxl 3.1.5 (`data_only=False` / `True`), pandas 3.1.1 "
          "(`engine='openpyxl'` và `engine='calamine'`) và python-calamine 0.9.1 trên đúng các file này.", ""]
    for e in exps:
        L += [f"### {e['file']} ({e['group']}, mức {e['level']}, {', '.join(e['plan_days'])})", "",
              "Tính năng: " + ", ".join(e["features"]), ""] + [f"- {n}" for n in e["tool_notes"]] + [""]
    L += ["## Khác với file đáp án của bộ chính", "",
          "- `plan_days`: ngày trong kế hoạch mà file phục vụ.",
          "- `cells[].type` thêm `time`, `datetime`, `duration` (số thập phân của ngày, định dạng giờ / ngày-giờ / `[h]:mm`; "
          "`value` là `HH:MM:SS`, ISO, hoặc `H:MM:SS` có thể > 24 giờ; `serial` là số Excel lưu) và `empty` (ô trống được ghi "
          "rõ để phân biệt với chuỗi rỗng: chuỗi rỗng là `type: text, value: \"\"`).",
          "- `cells[].means`: nghĩa của ô khi ô là chữ trông như ngày / giờ (ví dụ `\"R7.11.12\"` → `2025-11-12`) hoặc là số đã mất "
          "độ chính xác.",
          "- `sheets[].state` có thể là `veryHidden`; `sheets[].protection` (khoá sheet + mật khẩu do bộ sinh đặt); "
          "`sheets[].used_range` (vùng openpyxl báo, khi khác xa vùng dữ liệu); `workbook_protection` (khoá cấu trúc workbook).",
          "- `large_table_check` (chỉ file lớn): `cells[]` chỉ chứa các dòng mẫu; thêm số dòng, tổng từng cột số (Decimal), "
          "đếm theo 状態 và SHA-256 của chữ hiển thị. Cách chấm ghi trong `how_to_grade`.", "",
          "## Kiểm (`--check`)", "",
          "- Mọi file trừ file lớn: dùng nguyên `check()` của bộ chính (LibreOffice tính lại, so chữ hiển thị từng ô; ô gộp, "
          "trạng thái sheet, validation, comment, dòng ẩn, text box, ảnh, tên). Thêm: tên/thứ tự sheet, khoá sheet, khoá cấu "
          "trúc workbook, used range, cột ẩn, vùng in, ô trống thật vs chuỗi rỗng, định dạng các ô giờ.",
          "- Khác biệt LibreOffice được chấp nhận (một loại duy nhất): ô định dạng `[$-ja-JP-x-gannen]ggge\"年\"m\"月\"d\"日\"` "
          "(A3 改定履歴 cột A). LibreOffice 26.2 không biết locale này và hiện số seri; Excel ja-JP hiện 令和元年5月1日. Chỉ chấp "
          "nhận khi LibreOffice hiện đúng số seri của ô đó; ngoài ra vẫn báo lỗi. Cột F cùng dòng (định dạng `[$-411]ggge`) "
          "được kiểm bình thường (令和1年…).",
          "- File lớn (B1): LibreOffice xuất toàn bộ 50.001 dòng ra CSV; so từng ô của các dòng mẫu, tính lại SHA-256 chữ hiển "
          "thị của cả bảng và so với `sha256_display`, và kiểm không có ô nào ngoài A1:L50001.", ""]
    (out / "README.md").write_text("\n".join(L), encoding="utf-8")


def build_all(out: Path) -> list[dict]:
    out.mkdir(parents=True, exist_ok=True)
    return [build(out) for build in BUILDERS]


def main(args: list[str]) -> None:
    out = Path(args[0]) if args and not args[0].startswith("--") else OUT
    exps = build_all(out)
    write_index(out, exps)
    print(f"{len(exps)} files -> {out}")
    if "--check" in args:
        problems = check_d2(out)
        print("\n".join(problems) or "check: every cell as shown by LibreOffice (recalculated) matches; structure matches")
        if problems:
            sys.exit(1)


if __name__ == "__main__":
    main(sys.argv[1:])
