"""Read the presentation file (.pptx) with the standard library only.

A .pptx is a ZIP of XML parts.  This module reads, in slide order:

  text      every paragraph of every text box, table cell and group on a slide
  notes     the speaker notes of the slide
  charts    the numbers PowerPoint stores for each native chart (series name, categories, values)

and splits the text into the numbers it shows (`numbers`).  Nothing here changes the file.
It is used by `tsmom.guide` to trace every number of the final deck to a result file.
"""
from __future__ import annotations

import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MINUS = "−"
LABEL = re.compile(r"^(?:\d\d\s*/|APPENDIX\s+\w+\s*/|COLUMBIA UNIVERSITY)")   # section labels and the footer of the deck


@dataclass
class Block:
    """One piece of text: a paragraph of a text box, or one table cell."""
    part: str            # "slide" or "notes"
    kind: str            # "text" or "table"
    shape: int           # order of the shape on the slide, from 1
    text: str
    table: int = 0       # order of the table on the slide, from 1 (tables only)
    row: int = 0         # row and column of the cell, from 1 (tables only)
    column: int = 0
    row_label: str = ""  # first cell of the row and of the column (tables only)
    column_label: str = ""


@dataclass
class Series:
    slide: int
    chart: int           # order of the chart on the slide, from 1
    name: str
    categories: list
    values: list


@dataclass
class Slide:
    number: int
    title: str = ""
    blocks: list = field(default_factory=list)
    charts: list = field(default_factory=list)
    pictures: int = 0


def _paragraphs(body) -> list:
    """Text of each paragraph of a text body; a line break inside a paragraph becomes a space."""
    out = []
    for p in body.findall(f"{A}p"):
        parts = []
        for node in p.iter():
            if node.tag == f"{A}t" and node.text:
                parts.append(node.text)
            elif node.tag == f"{A}br":
                parts.append(" ")
        text = "".join(parts).strip()
        if text:
            out.append(text)
    return out


def _rels(z: zipfile.ZipFile, part: str) -> dict:
    """Relationship id -> target part, for one part of the package."""
    folder, name = posixpath.split(part)
    path = f"{folder}/_rels/{name}.rels"
    if path not in z.namelist():
        return {}
    return {r.get("Id"): posixpath.normpath(posixpath.join(folder, r.get("Target")))
            for r in ET.fromstring(z.read(path)).findall(f"{REL}Relationship") if r.get("TargetMode") != "External"}


def _cache(node) -> list:
    """Cached points of a chart reference, in index order; a missing point is None."""
    cache = node.find(f".//{C}numCache")
    numeric = cache is not None
    if cache is None:
        cache = node.find(f".//{C}strCache")
    if cache is None:
        return []
    count = cache.find(f"{C}ptCount")
    points = {int(pt.get("idx")): pt.findtext(f"{C}v") for pt in cache.findall(f"{C}pt")}
    n = int(count.get("val")) if count is not None else (max(points) + 1 if points else 0)
    return [(float(points[i]) if numeric else points[i]) if i in points and points[i] is not None else None for i in range(n)]


def _chart(z: zipfile.ZipFile, part: str, slide: int, order: int) -> list:
    root = ET.fromstring(z.read(part))
    out = []
    for ser in root.iter(f"{C}ser"):
        name = ser.find(f"{C}tx")
        cats = ser.find(f"{C}cat")
        vals = ser.find(f"{C}val")
        out.append(Series(slide, order, "".join(str(x) for x in _cache(name)) if name is not None else "",
                          _cache(cats) if cats is not None else [], _cache(vals) if vals is not None else []))
    return out


def _walk(z, tree, rels, slide: Slide, part: str, counter: dict):
    """Collect text, tables, charts and pictures of a shape tree, in document order."""
    for node in tree:
        if node.tag == f"{P}grpSp":
            _walk(z, node, rels, slide, part, counter)
        elif node.tag == f"{P}sp":
            counter["shape"] += 1
            body = node.find(f"{P}txBody")
            placeholder = node.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
            kind = placeholder.get("type", "") if placeholder is not None else ""
            if body is None or (part == "notes" and kind in ("sldNum", "sldImg", "hdr", "ftr", "dt")):
                continue
            for text in _paragraphs(body):
                slide.blocks.append(Block(part, "text", counter["shape"], text))
                if part == "slide" and kind in ("title", "ctrTitle") and not slide.title:
                    slide.title = text
        elif node.tag == f"{P}graphicFrame":
            counter["shape"] += 1
            table = node.find(f".//{A}tbl")
            chart = node.find(f".//{C}chart")
            if table is not None:
                counter["table"] += 1
                cells = [[" ".join(_paragraphs(tc.find(f"{A}txBody"))) if tc.find(f"{A}txBody") is not None else ""
                          for tc in tr.findall(f"{A}tc")] for tr in table.findall(f"{A}tr")]
                for i, row in enumerate(cells):
                    for j, text in enumerate(row):
                        if text:
                            slide.blocks.append(Block(part, "table", counter["shape"], text, counter["table"], i + 1, j + 1,
                                                      row[0] if j else "", cells[0][j] if i else ""))
            elif chart is not None and part == "slide":
                counter["chart"] += 1
                slide.charts += _chart(z, rels[chart.get(f"{R}id")], slide.number, counter["chart"])
        elif node.tag == f"{P}pic" and part == "slide":
            slide.pictures += 1


def read_deck(path: Path) -> list:
    """The slides of a .pptx in presentation order."""
    with zipfile.ZipFile(path) as z:
        main = "ppt/presentation.xml"
        rels = _rels(z, main)
        order = [rels[s.get(f"{R}id")] for s in ET.fromstring(z.read(main)).find(f"{P}sldIdLst")]
        slides = []
        for number, part in enumerate(order, 1):
            slide, links = Slide(number), _rels(z, part)
            _walk(z, ET.fromstring(z.read(part)).find(f"{P}cSld/{P}spTree"), links, slide, "slide", {"shape": 0, "table": 0, "chart": 0})
            notes = next((t for t in links.values() if "/notesSlides/" in t), None)
            if notes:
                _walk(z, ET.fromstring(z.read(notes)).find(f"{P}cSld/{P}spTree"), {}, slide, "notes", {"shape": 0, "table": 0, "chart": 0})
            if not slide.title:                                   # no title placeholder: the first line that is not a section label
                slide.title = next((b.text for b in slide.blocks if b.part == "slide" and b.kind == "text" and len(b.text) > 12
                                    and not LABEL.match(b.text)), "")
            slides.append(slide)
    return slides


# ------------------------------------------------------------- numbers ----
PATHLIKE = re.compile(r"\S*(?:[/_]|\.(?:csv|md|py|pdf|tex|xlsx|zip|txt|yaml|html|png)\b)\S*")
NUMBER = re.compile(rf"(?<![\w.,])(?:(?<![\d)%])[{MINUS}-](?=[\d$]))?\$?\d[\d,]*(?:\.\d+)?%?")


def numbers(text: str) -> list:
    """The numbers written in a piece of text, as (text of the number, position).

    File names and paths are skipped (the digits in `fig06_cumulative_net_2010-2024.csv` are
    not numbers of the deck).  A minus sign belongs to the number only when it stands directly
    before it and does not follow a digit, so the dash of `1985–2009` or `2010-2024` is not a sign.
    A trailing comma or a thousands separator followed by a space is not part of the number.
    """
    clean = PATHLIKE.sub(lambda m: " " * len(m.group()), text)
    out = []
    for m in NUMBER.finditer(clean):
        token = m.group().rstrip(",")
        if "," in token and not re.fullmatch(rf"[{MINUS}-]?\$?\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?%?", token):
            start = m.start()                       # "1, 3, 6" style lists written without spaces: split
            for piece in re.finditer(r"[^,]+", token):
                out.append((piece.group(), start + piece.start()))
            continue
        out.append((token, m.start()))
    return out


def context(text: str, position: int, token: str, width: int = 34) -> str:
    start, end = max(0, position - width), min(len(text), position + len(token) + width)
    return ("…" if start else "") + text[start:end].strip() + ("…" if end < len(text) else "")
