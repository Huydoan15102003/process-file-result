"""D2: how correctly do openpyxl, pandas and python-calamine read values, types, cell addresses and hidden sheets /
rows / columns of basic Excel files? Scored as written in reports/d2_excel_readers_rubric.md (written before the first
run). Truth is each workbook's answer file `<file>.json` (data/excel_fake, dev data; the holdout is not used).

    .venv/bin/python -m bench.eval_excel_basic
Writes out/d2_excel_readers/result.json and prints the tables.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import statistics
import sys
import time
import unicodedata
import warnings
from collections import Counter, defaultdict
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.styles.numbers import BUILTIN_FORMATS
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import coordinate_to_tuple

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "excel_fake"
OUT = ROOT / "out" / "d2_excel_readers"
sys.path.append(str(ROOT / "out" / "xlsx_tools_pkgs" / "calamine"))  # installed outside .venv (pip install --target)
from python_calamine import CalamineWorkbook  # noqa: E402

warnings.filterwarnings("ignore")
TOOLS = ["openpyxl", "pandas+openpyxl", "pandas+calamine", "python-calamine", "python-calamine (mặc định)"]
SUBSETS = ["core", "d2_basic", "d3_complex", "d4_formula", "formats", "d2_traps"]
BIG = "d2_basic/B1_太陽光発電量ログ.xlsx"  # 50,000 rows: timing and row count only
PANDAS_NA = {"", "#N/A", "#N/A N/A", "#NA", "-1.#IND", "-1.#QNAN", "-NaN", "-nan", "1.#IND", "1.#QNAN", "<NA>", "N/A",
             "NA", "NULL", "NaN", "None", "n/a", "nan", "null"}
FEATURES = ["error", "bool", "date_old", "date_wareki", "datetime", "date", "time", "duration_long", "duration", "percent",
            "currency", "scientific", "zero_padded_number", "number_decimal", "number_thousands", "number_large", "number_plain",
            "text_leading_zero", "text_numeric", "text_na_like", "text_formula_like", "text_long", "text_edge_space",
            "text_unicode_special", "text_special", "text_multiline", "text_plain"]


# ---- scope --------------------------------------------------------------------------------------------------------

def scope() -> list[dict]:
    files = []
    for sub in SUBSETS:
        for r in json.loads((DATA / sub / "index.json").read_text(encoding="utf-8"))["files"]:
            name = r["file"]
            js = DATA / sub / (name + ".json" if sub == "formats" else Path(name).with_suffix(".json").name)
            exp = json.loads(js.read_text(encoding="utf-8"))
            merged = sum(len(s["merged"]) for s in exp["sheets"]) if "sheets" in exp else 0
            ext = Path(name).suffix
            if f"{sub}/{name}" == BIG or ext not in (".xlsx", ".xls") or "lo-roundtrip" in name:
                continue
            primary = r.get("level", 9) <= 2 and r.get("group") in ("Knowledge/Text", "Structured") and merged == 0
            if sub == "d2_traps":
                files.append({"path": DATA / sub / name, "exp": exp, "name": f"{sub}/{name}", "group": r["group"],
                              "ext": ext, "scope": "bẫy"})
                continue
            if ext == ".xls" and not primary:
                continue
            if sub == "formats" and ext == ".xlsx" and not primary:
                continue
            files.append({"path": DATA / sub / name, "exp": exp, "name": f"{sub}/{name}", "group": r["group"],
                          "ext": ext, "scope": "chính" if primary else "mở rộng"})
    return files


# ---- expected -------------------------------------------------------------------------------------------------------

def skipped(c: dict) -> bool:
    return (c["type"] in ("empty", "image_in_cell", "formula_no_cached_value") or c.get("covered_by_merge")
            or (c["type"] == "text" and c.get("value") == ""))


def feature(c: dict) -> str:
    t, v, nf, disp = c["type"], c.get("value"), str(c.get("number_format") or ""), c.get("display", "")
    if t == "error":
        return "error"
    if t == "bool":
        return "bool"
    if t in ("date", "datetime") and v[:10] < "1900-03-01":
        return "date_old"
    if "ggge" in nf or nf == "built-in 58":
        return "date_wareki"
    if t == "duration" and int(v.split(":")[0]) >= 24:
        return "duration_long"
    if t in ("datetime", "date", "time", "duration"):
        return t
    if t == "number":
        if "%" in nf:
            return "percent"
        if any(m in nf for m in "¥$€"):
            return "currency"
        if "E+" in nf:
            return "scientific"
        if disp.isdigit() and disp.startswith("0") and len(disp) > 1:
            return "zero_padded_number"
        if re.fullmatch(r"0\.0+", nf):
            return "number_decimal"
        if "#,##0" in nf:
            return "number_thousands"
        if abs(v) >= 1e15:
            return "number_large"
        return "number_plain"
    s = v or ""
    if re.fullmatch(r"0\d[\d-]*", s):
        return "text_leading_zero"
    if re.fullmatch(r"[\d-]+", s):
        return "text_numeric"
    if s in PANDAS_NA:
        return "text_na_like"
    if s.startswith("="):
        return "text_formula_like"
    if len(s) > 255:
        return "text_long"
    if s != s.strip(" \t\n\u3000"):
        return "text_edge_space"
    if any(ord(ch) > 0xFFFF or unicodedata.combining(ch) for ch in s):
        return "text_unicode_special"
    if re.search("[０-９Ａ-Ｚａ-ｚ｡-ﾟ㈱㈲①②③〒]", s):
        return "text_special"
    if "\n" in s:
        return "text_multiline"
    return "text_plain"


def expected_value(c: dict):
    t, v = c["type"], c.get("value")
    if t == "date":
        return dt.datetime.fromisoformat(v).date()  # an answer of type date may carry a time (NOW()): the date part is compared
    if t == "datetime":
        return dt.datetime.fromisoformat(v)
    if t == "time":
        return dt.time.fromisoformat(v)
    if t == "duration":
        h, m, s = (int(x) for x in v.split(":"))
        return h * 3600 + m * 60 + s
    return v


# ---- readers ----------------------------------------------------------------------------------------------------------

def py(v):
    """numpy / pandas scalars to plain Python; NaN / NaT to None."""
    if v is None:
        return None
    if not isinstance(v, (str, bytes)):
        try:
            if pd.isna(v):
                return None
        except (TypeError, ValueError):
            pass
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    if hasattr(v, "item") and not isinstance(v, (str, bytes)):
        try:
            return v.item()
        except Exception:
            return v
    return v


def kind_of(v, openpyxl_type: str | None = None) -> str | None:
    if v is None or v == "":
        return None
    if openpyxl_type == "e":
        return "error"
    if isinstance(v, bool):
        return "bool"
    if isinstance(v, (int, float)):
        return "number"
    if isinstance(v, str):
        return "text"
    if isinstance(v, dt.datetime):
        return "date" if v.time() == dt.time(0) else "datetime"
    if isinstance(v, dt.date):
        return "date"
    if isinstance(v, dt.time):
        return "time"
    if isinstance(v, dt.timedelta):
        return "duration"
    return "other"


def read_values(tool: str, path: Path) -> dict[str, dict[tuple[int, int], tuple]]:
    """sheet -> (row, col) -> (value, kind) for every non-empty cell."""
    out = {}
    if tool == "openpyxl":
        wb = openpyxl.load_workbook(path, data_only=True)
        for ws in wb.worksheets:
            out[ws.title] = {(c.row, c.column): (c.value, kind_of(c.value, c.data_type)) for row in ws.iter_rows()
                             for c in row if c.value is not None and c.value != ""}
    elif tool.startswith("pandas"):
        dfs = pd.read_excel(path, sheet_name=None, header=None, engine=tool.split("+")[1])
        for name, df in dfs.items():
            cells = {}
            for i, row in enumerate(df.itertuples(index=False)):
                for j, raw in enumerate(row):
                    v = py(raw)
                    if v is not None and v != "":
                        cells[(i + 1, j + 1)] = (v, kind_of(v))
            out[name] = cells
    else:
        wb = CalamineWorkbook.from_path(str(path))
        for name in wb.sheet_names:
            sh = wb.get_sheet_by_name(name)
            rows = sh.to_python(skip_empty_area=False) if tool == "python-calamine" else sh.to_python()
            out[name] = {(i + 1, j + 1): (v, kind_of(v)) for i, row in enumerate(rows) for j, v in enumerate(row)
                         if v is not None and v != ""}
    return out


def read_structure(tool: str, path: Path) -> dict | None:
    """sheet -> {state, hidden_rows, hidden_cols}; None where the tool has no such feature."""
    if tool == "openpyxl":
        wb = openpyxl.load_workbook(path)
        res = {}
        for ws in wb.worksheets:
            cols = set()
            for d in ws.column_dimensions.values():
                if d.hidden:
                    cols |= {get_column_letter(k) for k in range(d.min, d.max + 1)}
            res[ws.title] = {"state": ws.sheet_state,
                             "hidden_rows": {r for r, d in ws.row_dimensions.items() if d.hidden}, "hidden_cols": cols}
        return res
    if tool.startswith("python-calamine"):
        wb = CalamineWorkbook.from_path(str(path))
        res = {}
        for m in wb.sheets_metadata:
            s = str(m.visible).lower().replace("_", "")
            res[m.name] = {"state": "veryHidden" if "veryhidden" in s else "hidden" if "hidden" in s else "visible",
                           "hidden_rows": None, "hidden_cols": None}
        return res
    return None


# ---- scoring -----------------------------------------------------------------------------------------------------------

def judge(c: dict, got: tuple | None, tool: str) -> tuple[bool, bool, str | None]:
    """(value correct, kind correct, cause code or None)."""
    et = c["type"]
    ev = expected_value(c)
    if got is None:
        if et == "error":
            return False, False, "error_lost"
        if et == "text" and ev in PANDAS_NA and tool.startswith("pandas"):
            return False, False, "pandas_default_na"
        return False, False, "value_missing_other"
    v, tk = got
    if et == "number":
        ok = tk == "number" and math.isclose(v, ev, rel_tol=1e-12, abs_tol=1e-12)
    elif et == "text":
        ok = tk == "text" and v == ev
    elif et == "date":
        ok = tk in ("date", "datetime") and (v.date() if isinstance(v, dt.datetime) else v) == ev
    elif et == "datetime":
        got = v if isinstance(v, dt.datetime) else dt.datetime.combine(v, dt.time()) if isinstance(v, dt.date) else None
        ok = tk in ("date", "datetime") and got is not None and abs((got - ev).total_seconds()) < 1  # a date = midnight
    elif et == "time":
        ok = tk == "time" and v == ev
    elif et == "duration":
        ok = tk == "duration" and abs(v.total_seconds() - ev) < 1
    elif et == "bool":
        ok = tk == "bool" and v == ev
    elif et == "error":
        ok = tk in ("error", "text") and v == ev
    else:
        ok = False
    kind_ok = tk == et or (et in ("date", "datetime") and tk in ("date", "datetime"))
    if ok and kind_ok:
        return True, True, None
    if ok:
        return True, False, "error_as_text" if et == "error" else "kind_other"
    if et in ("date", "datetime") and tk == "number":
        return False, False, "date_as_serial"
    if et == "date" and tk == "time" and v == dt.time(0):
        return False, False, "date_serial_zero_as_time"
    if et == "text" and tk == "number":
        return False, False, "text_to_number"
    if et == "number" and tk == "text":
        return False, False, "number_to_text"
    if et == "bool" and tk == "number":
        return False, False, "bool_as_number"
    if et in ("time", "duration"):
        return False, False, "time_or_duration_other"
    if et == "number" and tk == "number":
        return False, False, "number_mismatch"
    return False, False, "unclassified"


def best_offset(want: dict[tuple[int, int], object], got: dict[tuple[int, int], tuple]) -> tuple[int, int]:
    best, arg = 0, (0, 0)
    for dr in range(0, 12):
        for dc in range(0, 12):
            n = sum(1 for (r, c), v in want.items() if got.get((r - dr, c - dc), (None,))[0] == v)
            if n > best:
                best, arg = n, (dr, dc)
    return arg


def new() -> dict:
    return defaultdict(int)


def show_value(v) -> str:
    """What a reader returned, as short text for the screen."""
    if v is None:
        return ""
    if isinstance(v, (dt.datetime, dt.date, dt.time)):
        return v.isoformat()
    return str(v)[:80]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = scope()
    cnt = defaultdict(new)            # (scope, tool, dimension, key) -> counters
    causes = defaultdict(list)        # (scope, tool, cause) -> examples
    cause_n = Counter()
    struct = defaultdict(new)         # (scope, tool, what) -> counters
    unreadable = defaultdict(list)    # tool -> files it cannot open
    numfmt = defaultdict(new)
    skipped_n = Counter()
    detail: dict = {}  # file name -> sheet -> addr -> cell row for the screen (scope "chính" only)

    def row_of(f: dict, sheet: str, c: dict) -> dict:
        return detail.setdefault(f["name"], {}).setdefault(sheet, {}).setdefault(c["addr"], {
            "cell": c["addr"], "feature": feature(c), "type": c["type"], "expected": show_value(c.get("value")),
            "shown": c["display"], "format": c.get("number_format"), "readers": {}})

    for f in files:
        sc, exp = f["scope"], f["exp"]
        for tool in TOOLS:
            try:
                got = read_values(tool, f["path"])
                st = read_structure(tool, f["path"])
            except Exception as e:  # file the tool cannot open
                unreadable[tool].append(f"{f['name']}: {type(e).__name__}")
                for sh in exp["sheets"]:
                    for c in sh["cells"]:
                        if not skipped(c):
                            if sc == "chính":
                                row_of(f, sh["name"], c)["readers"][tool] = ["", "unreadable", "không mở được file"]
                            for dim, key in (("feature", feature(c)), ("group", f["group"]), ("ext", f["ext"]), ("file", f["name"])):
                                if f["ext"] == ".xls" and dim not in ("ext", "file"):
                                    continue  # .xls is reported in its own table (rubric: "định dạng file")
                                cnt[(sc, tool, dim, key)]["n"] += 1
                                cnt[(sc, tool, dim, key)]["unreadable"] += 1
                continue
            for sh in exp["sheets"]:
                g = got.get(sh["name"], {})
                want = {}
                for c in sh["cells"]:
                    if skipped(c):
                        skipped_n[c["type"] if c["type"] != "text" else "text_empty"] += 1
                        continue
                    want[coordinate_to_tuple(c["addr"])] = c
                shift = (0, 0)
                if tool == "python-calamine (mặc định)":
                    shift = best_offset({k: expected_value(c) for k, c in want.items()}, g)
                for (r, col), c in want.items():
                    got_cell = g.get((r, col))
                    ok, kind_ok, cause = judge(c, got_cell, tool)
                    if cause and shift != (0, 0):  # calamine default: right value, but the leading empty rows / columns are gone
                        moved = g.get((r - shift[0], col - shift[1]))
                        if moved is not None and judge(c, moved, tool)[:2] == (True, True):
                            cause = "address_shift"
                    if sc == "chính":
                        verdict = "missing" if got_cell is None else "ok" if ok and kind_ok else "wrong" if not ok else "kind"
                        row_of(f, sh["name"], c)["readers"][tool] = [show_value(None if got_cell is None else got_cell[0]), verdict, cause]
                    for dim, key in (("feature", feature(c)), ("group", f["group"]), ("ext", f["ext"]), ("file", f["name"])):
                        if f["ext"] == ".xls" and dim not in ("ext", "file"):
                            continue
                        k = cnt[(sc, tool, dim, key)]
                        k["n"] += 1
                        k["present"] += got_cell is not None
                        k["value_ok"] += ok
                        k["kind_ok"] += kind_ok
                        k["both_ok"] += ok and kind_ok
                    if cause:
                        cause_n[(sc, tool, cause)] += 1
                        if len(causes[(sc, tool, cause)]) < 4:
                            causes[(sc, tool, cause)].append(
                                f"{f['name']}!{sh['name']}!{c['addr']}: đáp án {c['type']} {c.get('value')!r}, "
                                f"bộ đọc {None if got_cell is None else (got_cell[1], repr(got_cell[0])[:40])}")
                    if f["ext"] == ".xlsx":
                        if got_cell is not None and str(got_cell[0]) == c["display"]:
                            cnt[(sc, tool, "display", "ok")]["n"] += 1
                        cnt[(sc, tool, "display", "all")]["n"] += 1
                ignored = {coordinate_to_tuple(c["addr"]) for c in sh["cells"] if skipped(c)}
                extra = sum(1 for pos in g if pos not in want and pos not in ignored)
                cnt[(sc, tool, "extra", "all")]["n"] += extra
                # structure (.xlsx only: the .xls files are reported in the format table)
                if f["ext"] != ".xlsx":
                    pass
                elif st is not None:
                    s = st.get(sh["name"])
                    k = struct[(sc, tool, "sheets")]
                    k["n"] += 1
                    k["state_ok"] += bool(s and s["state"] == ("veryHidden" if sh["state"] in ("veryHidden", "very_hidden") else sh["state"]))
                    if sh["state"] != "visible":
                        k["hidden_n"] += 1
                        k["hidden_found"] += bool(s and s["state"] == ("veryHidden" if sh["state"] in ("veryHidden", "very_hidden") else sh["state"]))
                    for what, key in (("hidden_rows", "hidden_rows"), ("hidden_cols", "hidden_cols")):
                        have = s[key] if s else None
                        exp_set = set(sh[key])
                        if have is None:
                            struct[(sc, tool, what)]["unsupported"] += 1
                        if exp_set:
                            struct[(sc, tool, what)]["expected_sheets"] += 1
                            struct[(sc, tool, what)]["found"] += have is not None and have == exp_set
                        elif have:
                            struct[(sc, tool, what)]["false_flags"] += 1
                else:
                    for what in ("sheets", "hidden_rows", "hidden_cols"):
                        struct[(sc, tool, what)]["unsupported"] += 1
                        if what == "sheets" and sh["state"] != "visible":
                            struct[(sc, tool, what)]["hidden_n"] += 1
                        if what != "sheets" and sh[what]:
                            struct[(sc, tool, what)]["expected_sheets"] += 1
        # number formats (openpyxl only)
        if f["ext"] == ".xlsx":
            wb = openpyxl.load_workbook(f["path"])
            for sh in exp["sheets"]:
                ws = wb[sh["name"]]
                for c in sh["cells"]:
                    nfx = c.get("number_format")
                    if nfx is None or skipped(c):
                        continue
                    have = ws[c["addr"]].number_format
                    if nfx.startswith("built-in "):
                        ok = have == BUILTIN_FORMATS.get(int(nfx.split()[1]))
                    else:
                        ok = have == nfx
                    k = numfmt[(sc, feature(c))]
                    k["n"] += 1
                    k["ok"] += ok
                    if not ok and len(causes[("nf", feature(c), nfx)]) < 2:
                        causes[("nf", feature(c), nfx)].append(f"{f['name']}!{sh['name']}!{c['addr']}: đáp án {nfx!r}, openpyxl {have!r}")
    # timing and the 50,000-row file
    timing, big = {}, {}
    for tool in TOOLS:
        ts = []
        for f in files:
            if f["scope"] != "chính" or f["ext"] != ".xlsx":
                continue
            runs = []
            for _ in range(3):
                t0 = time.perf_counter()
                read_values(tool, f["path"])
                runs.append(time.perf_counter() - t0)
            ts.append(statistics.median(runs))
        timing[tool] = round(statistics.median(ts) * 1000, 2)  # ms
        runs, rows = [], None
        for _ in range(3):
            t0 = time.perf_counter()
            got = read_values(tool, DATA / BIG.split("/")[0] / BIG.split("/")[1])
            runs.append(time.perf_counter() - t0)
        rows = max(r for r, _ in next(iter(got.values()))) if got else 0
        big[tool] = {"seconds": round(statistics.median(runs), 2), "last_row": rows}
    res = {"files": [f["name"] for f in files], "scopes": {f["name"]: f["scope"] for f in files},
           "cnt": {"|".join(k): dict(v) for k, v in cnt.items()}, "struct": {"|".join(k): dict(v) for k, v in struct.items()},
           "numfmt": {"|".join(k): dict(v) for k, v in numfmt.items()},
           "cause_counts": {"|".join(k): v for k, v in cause_n.items()},
           "cause_examples": {"|".join(map(str, k)): v for k, v in causes.items()},
           "unreadable": unreadable, "skipped": dict(skipped_n), "timing_median_ms": timing, "big_file": big}
    (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    ui = {"scope": "chính", "tools": TOOLS, "features": FEATURES,
          "files": [{"file": Path(f["name"]).name, "path": f["name"], "group": f["group"], "ext": f["ext"],
                     "sheets": {sh: sorted(rows.values(), key=lambda r: coordinate_to_tuple(r["cell"]))
                                for sh, rows in detail[f["name"]].items()}}
                    for f in files if f["scope"] == "chính"],
          "struct": {k.split("|", 1)[1]: v for k, v in res["struct"].items() if k.startswith("chính|")},
          "numfmt": {k.split("|", 1)[1]: v for k, v in res["numfmt"].items() if k.startswith("chính|")},
          "timing_median_ms": timing, "big_file": big,
          "causes": {k.split("|", 1)[1]: v for k, v in res["cause_counts"].items() if k.startswith("chính|")},
          "unreadable": unreadable}
    (OUT / "ui.json").write_text(json.dumps(ui, ensure_ascii=False), encoding="utf-8")
    print(f"{len(files)} files ({sum(1 for f in files if f['scope'] == 'chính')} chính) -> {OUT / 'result.json'}")


if __name__ == "__main__":
    main()
