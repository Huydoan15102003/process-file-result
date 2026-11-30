"""LibreOffice's own precedents of every formula cell (D5), through UNO.

Runs under LibreOffice's bundled Python (it needs the `uno` module), not the venv:

    <libreoffice>/program/python bench/d5_lo_precedents.py book.xlsx out.json

Starts a headless LibreOffice with a throw-away profile, opens the workbook (no recalculation asked), and for each
formula cell asks `XFormulaQuery.queryPrecedents(False)`: the cells the formula reads directly, as LibreOffice
resolves them. Writes {"Sheet!A1": ["Sheet!B1:B5", ...]} and the seconds it took.
"""

import json
import os
import subprocess
import sys
import tempfile
import time

import uno
from com.sun.star.beans import PropertyValue
from com.sun.star.connection import NoConnectException

FORMULA = 16  # com.sun.star.sheet.CellFlags.FORMULA


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


def col(n):
    s = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def addr(names, a):
    """CellRangeAddress -> Sheet!A1 or Sheet!A1:B5."""
    s = f"{names[a.Sheet]}!{col(a.StartColumn)}{a.StartRow + 1}"
    if (a.EndColumn, a.EndRow) != (a.StartColumn, a.StartRow):
        s += f":{col(a.EndColumn)}{a.EndRow + 1}"
    return s


def main(book, out):
    soffice = os.path.join(os.path.dirname(sys.executable), "soffice")
    with tempfile.TemporaryDirectory() as t:
        pipe = "d5lo" + str(os.getpid())
        proc = subprocess.Popen([soffice, "--headless", "--invisible", "--norestore", "--nologo",
                                 f"-env:UserInstallation=file://{t}/profile",
                                 f"--accept=pipe,name={pipe};urp;"],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            local = uno.getComponentContext()
            resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
            for _ in range(120):
                try:
                    ctx = resolver.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                    break
                except NoConnectException:
                    time.sleep(0.25)
            else:
                raise RuntimeError("LibreOffice did not start")
            desktop = ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
            t0 = time.time()
            doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(os.path.abspath(book)), "_blank", 0,
                                               (prop("Hidden", True), prop("ReadOnly", True)))
            sheets = doc.Sheets
            names = [sheets.getByIndex(i).Name for i in range(sheets.Count)]
            res = {}
            for i in range(sheets.Count):
                sh = sheets.getByIndex(i)
                ranges = sh.queryContentCells(FORMULA)
                for a in ranges.RangeAddresses:
                    for r in range(a.StartRow, a.EndRow + 1):
                        for c in range(a.StartColumn, a.EndColumn + 1):
                            cell = sh.getCellByPosition(c, r)
                            pre = cell.queryPrecedents(False)
                            res[f"{names[i]}!{col(c)}{r + 1}"] = [addr(names, x) for x in pre.RangeAddresses]
            secs = time.time() - t0
            doc.close(True)
        finally:
            try:
                desktop.terminate()
            except Exception:  # noqa: BLE001 - LibreOffice may already be gone
                pass
            proc.wait(timeout=30)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"precedents": res, "_seconds": round(secs, 3)}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
