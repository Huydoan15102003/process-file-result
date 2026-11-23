"""Chữ trong hình vẽ / text box của .xlsx, đọc thẳng XML drawing (kể cả hình trong nhóm hình)."""
import re
import zipfile
import xml.etree.ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
XDR = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"


def read(path: str) -> dict:
    """Trả {'shapes': [chữ từng hình], 'pictures': số ảnh}."""
    shapes, pics = [], 0
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if not re.fullmatch(r"xl/drawings/drawing\d+\.xml", n):
                continue
            root = ET.fromstring(z.read(n))
            for el in root.iter():
                if el.tag == XDR + "sp":
                    paras = ["".join(t.text or "" for t in p.iter(A + "t")) for p in el.iter(A + "p")]
                    text = "\n".join(x for x in paras if x)
                    if text:
                        shapes.append(text)
                elif el.tag == XDR + "pic":
                    pics += 1
    return {"shapes": shapes, "pictures": pics}
