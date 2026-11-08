"""Checks before a commit that code holds nothing taken from the test data (docs/quy_trinh_chong_overfit.md §7).

1. Strings of the data in the code's logic: the distinctive strings of data/raw (text cells, sheet names,
   file names: Japanese text of 4+ characters, codes and versions holding a digit or a dash, phrases of
   15+ characters) are looked for in the string constants the code uses. Comments and docstrings are
   not logic and are not checked; plain English words ("note", "Total") are too common to mean anything.
   Words that are general on purpose (total labels any business uses) are listed with a reason in
   bench/allowed_words.txt.
2. Code that reads the answer key.
3. New numeric constants in store/ without a comment saying why.

    .venv/bin/python -m bench.check_no_overfit      exit 1 when something is found
"""

from __future__ import annotations

import ast
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
CODE_DIRS = ["store", "ingest", "agent", "llm", "catalog"]
DATA = ROOT / "data" / "raw"
ALLOWED = ROOT / "bench" / "allowed_words.txt"
MIN_LEN = 4
CONSTANT = re.compile(r"^([A-Z][A-Z0-9_]+)\s*=\s*[-0-9.(]")


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKC", t).strip()


def data_strings() -> set[str]:
    out = set()
    for f in DATA.rglob("*"):
        if not f.is_file():
            continue
        out.add(_norm(f.stem))
        if f.suffix.lower() != ".xlsx":
            continue
        wb = openpyxl.load_workbook(f, read_only=True)
        for ws in wb.worksheets:
            out.add(_norm(ws.title))
            for row in ws.iter_rows(values_only=True):
                out.update(_norm(v) for v in row if isinstance(v, str))
    return {s for s in out if _distinctive(s)}


def _distinctive(s: str) -> bool:
    if len(s) < MIN_LEN or s.isdigit():
        return False
    if not s.isascii():
        return True
    return bool(re.search(r"[0-9]", s) and re.search(r"[A-Za-z]", s)) or "-" in s.strip("-") or len(s) >= 15


def code_strings(tree: ast.AST) -> list[tuple[int, str]]:
    """String constants the code uses, without docstrings."""
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                docs.add(id(first.value))
    return [(n.lineno, n.value) for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]


def allowed() -> set[str]:
    if not ALLOWED.exists():
        return set()
    return {_norm(line.split("#", 1)[0]) for line in ALLOWED.read_text(encoding="utf-8").splitlines() if line.split("#", 1)[0].strip()}


def main() -> int:
    words = data_strings() - allowed()
    problems = []
    for d in CODE_DIRS:
        for f in sorted((ROOT / d).rglob("*.py")):
            rel = f.relative_to(ROOT)
            src = f.read_text(encoding="utf-8")
            lines = src.splitlines()
            for n, const in code_strings(ast.parse(src)):
                text = _norm(const)
                for w in words:
                    if w in text:
                        problems.append(f"DATA   {rel}:{n}: {w!r}")
            for n, line in enumerate(lines, 1):
                if "_answer_key" in line and not line.lstrip().startswith("#"):
                    problems.append(f"ANSWER {rel}:{n}: mentions the answer key")
                if d == "store" and CONSTANT.match(line) and "#" not in line:
                    prev = lines[n - 2] if n > 1 else ""
                    if not prev.strip().startswith("#"):
                        problems.append(f"CONST  {rel}:{n}: {line.strip()[:60]} has no comment saying why")
    print("\n".join(problems) or "OK nothing from the test data in the code, no answer key read, constants explained")
    print(f"({len(words)} data strings checked against {', '.join(CODE_DIRS)})")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
