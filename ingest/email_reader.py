"""Email (.eml, or a mail pasted into .txt) → TextDoc.

LocalAI does not take .eml at all and sends .txt through LibreOffice → PDF → OCR, so the
sender, date and subject end up as plain text. Here headers become fields, and the body is
cut into the new message, its signature, and the older mail quoted below it. Every block
points to its lines in the decoded body.
"""

from __future__ import annotations

import datetime as dt
import email
import email.policy
import email.utils
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

from ingest.textdoc import TextDoc

# A line that starts the older mail quoted under a reply or forward.
QUOTE_START = re.compile(
    r"^\s*(-{2,}\s*(Original Message|元のメッセージ|Forwarded message|転送メッセージ)\s*-{2,}"
    r"|On .+ wrote:\s*$"
    r"|.{0,40}\d{4}年\d{1,2}月\d{1,2}日.{0,40}(書きました|wrote)[:：]?\s*$)",
    re.I,
)
# A rule line that opens or closes a signature: 8+ of the same kind of line character.
RULE = re.compile(r"^\s*([━―─＝=＿_\-－~～*＊・]{8,})\s*$")
MOBILE_FOOTER = re.compile(r"^\s*(iPhone|iPad|Android|Galaxy|Xperia).{0,10}(から送信|より送信)|^\s*Sent from my ", re.I)
SIG_DASHES = re.compile(r"^-- ?$")
SIG_SEARCH = 15  # a signature starts within the last lines of the new message
# Header labels of a mail pasted as text (Outlook JP / EN), matched after NFKC.
TXT_HEADERS = {
    "差出人": "from", "from": "from", "送信者": "from",
    "送信日時": "date", "sent": "date", "date": "date", "日付": "date",
    "宛先": "to", "to": "to",
    "cc": "cc", "ｃｃ": "cc",
    "件名": "subject", "subject": "subject",
}
JP_DATE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日(?:\s*\S+曜日)?\s*(\d{1,2}):(\d{2})?")


def _md5(raw: bytes) -> str:
    return hashlib.md5(raw).hexdigest()


def _addresses(value: str | None) -> list[dict]:
    if not value:
        return []
    return [{"name": n, "address": a} for n, a in email.utils.getaddresses([value]) if a or n]


def _txt_date(value: str) -> str | None:
    m = JP_DATE.search(unicodedata.normalize("NFKC", value))
    if not m:
        try:
            return email.utils.parsedate_to_datetime(value).isoformat()
        except (TypeError, ValueError):
            return None
    y, mo, d, h, mi = m.groups()
    # Pasted mails carry no time zone; keep the local time as written.
    return dt.datetime(int(y), int(mo), int(d), int(h), int(mi or 0)).isoformat()


def _header_block(lines: list[str], start: int) -> tuple[dict, int]:
    """Read `label: value` lines from `start`. Returns (fields, index after the block)."""
    fields, i = {}, start
    while i < len(lines):
        m = re.match(r"^\s*([^:：]{1,12})[:：]\s?(.*)$", lines[i])
        key = TXT_HEADERS.get(unicodedata.normalize("NFKC", m.group(1)).strip().casefold()) if m else None
        if key is None:
            break
        fields[key] = m.group(2).strip()
        i += 1
    return fields, i


def _split_body(doc: TextDoc, body: str, src: dict, first_line: int = 1) -> None:
    """Cut a decoded body into paragraphs, signature and quoted older mail."""
    lines = body.splitlines()
    quote_at = next((i for i, l in enumerate(lines) if QUOTE_START.match(l)), None)
    if quote_at is None:
        # An Outlook reply without a separator: a From:/差出人: header block after the text.
        for i in range(1, len(lines)):
            f, end = _header_block(lines, i)
            if len(f) >= 2 and "from" in f:
                quote_at = i
                break
    new = lines[: quote_at if quote_at is not None else len(lines)]
    while new and not new[-1].strip():
        new.pop()

    sig_at = None
    tail_from = max(0, len(new) - SIG_SEARCH)
    for i in range(tail_from, len(new)):
        if RULE.match(new[i]) or SIG_DASHES.match(new[i]) or MOBILE_FOOTER.match(new[i]):
            sig_at = i
            break

    def span(a: int, b: int) -> dict:
        return {**src, "lines": [first_line + a, first_line + b - 1]}

    body_end = sig_at if sig_at is not None else len(new)
    para: list[int] = []
    for i in range(body_end + 1):
        if i < body_end and new[i].strip():
            para.append(i)
            continue
        if para:
            a, b = para[0], para[-1] + 1
            doc.add("para", "\n".join(new[a:b]), span(a, b))
            para = []
    if sig_at is not None:
        doc.add("signature", "\n".join(new[sig_at:]), span(sig_at, len(new)))
    if quote_at is not None:
        q = lines[quote_at:]
        start = 1 if QUOTE_START.match(q[0]) else 0
        fields, _ = _header_block(q, start)
        b = doc.add("quote", "\n".join(q).strip(), span(quote_at, len(lines)))
        b.source["quoted_headers"] = fields


def read_eml(path: str | Path) -> TextDoc:
    path = Path(path)
    raw = path.read_bytes()
    msg = email.message_from_bytes(raw, policy=email.policy.default)
    date = msg["Date"]
    doc = TextDoc(source=path.name, kind="eml", md5=_md5(raw))
    doc.meta = {
        "message_id": msg["Message-ID"],
        "in_reply_to": msg["In-Reply-To"],
        "references": str(msg["References"]).split() if msg["References"] else [],
        "from": _addresses(msg["From"]),
        "to": _addresses(msg["To"]),
        "cc": _addresses(msg["Cc"]),
        "date": date.datetime.isoformat() if date is not None and date.datetime else None,
        "subject": str(msg["Subject"]) if msg["Subject"] else None,
        "attachments": [
            {"filename": p.get_filename(), "type": p.get_content_type(), "bytes": len(p.get_payload(decode=True) or b"")}
            for p in msg.iter_attachments()
        ],
    }
    part = msg.get_body(("plain", "html"))
    body = part.get_content() if part is not None else ""
    if part is not None and part.get_content_type() == "text/html":
        body = re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>", "\n", body, flags=re.I))
        doc.meta["body_from_html"] = True
    if part is not None:
        doc.meta["charset"] = part.get_content_charset()
    src = {"kind": "email_span", "file": path.name, "message_id": msg["Message-ID"]}
    _split_body(doc, body, src)
    return doc


def _decode_text(raw: bytes) -> tuple[str, str]:
    for enc in ("utf-8-sig", "cp932", "iso-2022-jp"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    raise ValueError("not utf-8, cp932 or iso-2022-jp; refusing to guess")


def read_txt_email(path: str | Path) -> TextDoc | None:
    """A mail pasted as text. None when the file does not start with mail headers."""
    path = Path(path)
    raw = path.read_bytes()
    text, enc = _decode_text(raw)
    lines = text.splitlines()
    fields, end = _header_block(lines, 0)
    if "from" not in fields or len(fields) < 2:
        return None
    doc = TextDoc(source=path.name, kind="txt_email", md5=_md5(raw))
    doc.meta = {
        "message_id": None,
        "from": _addresses(fields.get("from")),
        "to": _addresses(fields.get("to")),
        "cc": _addresses(fields.get("cc")),
        "date": _txt_date(fields["date"]) if fields.get("date") else None,
        "date_raw": fields.get("date"),
        "subject": fields.get("subject") or None,
        "charset": enc,
    }
    for i in range(end):
        doc.add("header_field", lines[i], {"kind": "text_span", "file": path.name, "lines": [i + 1, i + 1]})
    src = {"kind": "text_span", "file": path.name}
    _split_body(doc, "\n".join(lines[end:]), src, first_line=end + 1)
    return doc


if __name__ == "__main__":
    for a in sys.argv[1:]:
        d = read_eml(a) if a.endswith(".eml") else read_txt_email(a)
        print(d.to_markdown() if d else f"{a}: not a mail")
