# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/docx_to_pdf.py
"""Convert a DOCX into a plain-text PDF with no metadata.

Only the text is carried over (paragraphs, headings and table cells, in
reading order). Images, layout, fonts and formatting are not reproduced:
the goal is a clean copy of the content, not a faithful rendering.
"""
import os
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph as DocxParagraph
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from .pdf_cleaner import clean_pdf_metadata
from .result import Result

_FONT_CANDIDATES = [
    # DejaVu Sans covers Latin, Greek and Cyrillic
    "DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/TTF/DejaVuSans.ttf",
    "/Library/Fonts/DejaVuSans.ttf",
    # Common system fallbacks
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "DejaVuSans.ttf"),
    os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
]

_font_name = None


def _get_font():
    """Register a Unicode TTF font if one is available, otherwise fall back
    to Helvetica (Latin-1 only: other characters will not render)."""
    global _font_name
    if _font_name:
        return _font_name
    here = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    for cand in _FONT_CANDIDATES:
        path = Path(cand)
        if not path.is_absolute():
            path = here / cand
        if path.is_file():
            try:
                pdfmetrics.registerFont(TTFont("CleanSans", str(path)))
                _font_name = "CleanSans"
                return _font_name
            except Exception:
                continue
    _font_name = "Helvetica"
    return _font_name


def _iter_blocks(document):
    """Yield (style_name, text) in document order, including tables."""
    body = document.element.body
    for child in body.iterchildren():
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "p":
            para = DocxParagraph(child, document)
            yield (para.style.name if para.style is not None else ""), para.text
        elif tag == "tbl":
            table = Table(child, document)
            for row in table.rows:
                cells = []
                for cell in row.cells:
                    text = cell.text.strip()
                    if text and (not cells or cells[-1] != text):  # merged cells repeat
                        cells.append(text)
                if cells:
                    yield "Table", " | ".join(cells)


def _styles(font):
    body = ParagraphStyle("body", fontName=font, fontSize=10.5, leading=14,
                          spaceAfter=6)
    return {
        "body": body,
        "Title": ParagraphStyle("title", parent=body, fontSize=20, leading=24,
                                spaceAfter=12),
        "Heading 1": ParagraphStyle("h1", parent=body, fontSize=16, leading=20,
                                    spaceBefore=8, spaceAfter=8),
        "Heading 2": ParagraphStyle("h2", parent=body, fontSize=13.5, leading=17,
                                    spaceBefore=6, spaceAfter=6),
        "Heading 3": ParagraphStyle("h3", parent=body, fontSize=12, leading=15,
                                    spaceBefore=4, spaceAfter=4),
    }


def convert_docx_to_clean_pdf(docx_path, output_path):
    """Convert docx_path to a clean PDF at output_path. Returns a Result."""
    docx_path = Path(docx_path)
    output_path = Path(output_path)
    try:
        document = Document(str(docx_path))
    except Exception as e:
        return Result(docx_path, None, False, [f"cannot open DOCX: {e}"])

    cp = document.core_properties
    needles = {v.strip() for v in (cp.author, cp.last_modified_by) if v and v.strip()}

    font = _get_font()
    styles = _styles(font)
    story = []
    for style_name, text in _iter_blocks(document):
        text = text.strip()
        if not text:
            story.append(Spacer(1, 6))
            continue
        style = styles.get(style_name, styles["body"])
        markup = escape(text).replace("\n", "<br/>").replace("\t", "&nbsp;" * 4)
        story.append(Paragraph(markup, style))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".pdf", dir=output_path.parent)
    os.close(fd)
    try:
        pdf = SimpleDocTemplate(
            tmp, pagesize=A4,
            leftMargin=2 * cm, rightMargin=2 * cm,
            topMargin=2 * cm, bottomMargin=2 * cm,
            invariant=1,  # fixed dates and ID
            title="", author="", subject="", creator="", producer="",
            keywords="",
        )
        pdf.build(story or [Spacer(1, 1)])
        # Second pass: same cleaning and verification as any other PDF
        result = clean_pdf_metadata(tmp, output_path, extra_needles=needles)
    except Exception as e:
        return Result(docx_path, None, False, [f"error while converting: {e}"])
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

    result.source = docx_path
    if font == "Helvetica":
        result.notes.append(
            "no Unicode TTF font found: characters outside Latin-1 may be missing")
    return result
