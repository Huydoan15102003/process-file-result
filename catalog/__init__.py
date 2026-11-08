"""What every company of a domain shares, kept as config (`config/<domain>/`), and the key used to
match texts."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / "config"
DASHES = re.compile(r"[‐‑‒–—―−]")


def match_key(text: str) -> str:
    """Key for matching only; the original text is always kept as is.

    NFKC (全角→半角), dashes unified, spaces removed, case folded. LocalAI lowercases the
    stored value itself (`normalize_data.py:33`); here only the key changes.
    """
    t = unicodedata.normalize("NFKC", str(text))
    t = DASHES.sub("-", t)
    return re.sub(r"\s+", "", t).casefold()


def total_labels(domain: str, root: Path = CONFIG) -> list[str]:
    """Labels of total lines this domain uses besides the common ones (合計, total ...)."""
    f = root / domain / "layout.json"
    return json.loads(f.read_text(encoding="utf-8")).get("total_labels", []) if f.exists() else []

