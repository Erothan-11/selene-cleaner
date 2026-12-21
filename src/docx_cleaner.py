# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/docx_cleaner.py
"""Remove metadata from a DOCX while keeping it a DOCX (standard library only).

What is removed or anonymised:
  - docProps/core.xml: author, last modified by, title, subject, keywords,
    comments, category, revision, created/modified/printed dates
  - docProps/app.xml: company, manager, template, editing time, app version...
  - docProps/custom.xml: all custom properties
  - comments, tracked changes and people.xml: author names -> "Author",
    initials -> "A", dates and account (presence) info removed
  - revision session IDs (w:rsid* attributes and the w:rsids table)
  - attached template path (often contains the user name)
  - EXIF/XMP/comments in embedded JPEG images (lossless)
  - zip entry timestamps

Text, formatting, images, comments text and tracked changes themselves are
kept. The XML is edited with targeted regular expressions instead of being
re-serialised, so namespaces and markup Word relies on stay untouched.
"""
import os
import re
import tempfile
import zipfile
from pathlib import Path

from .jpeg_strip import strip_jpeg_metadata
from .result import Result

ANON_AUTHOR = "Author"
ANON_INITIALS = "A"
_ZIP_DATE = (1980, 1, 1, 0, 0, 0)

_CORE_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<cp:coreProperties '
    'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
    'xmlns:dc="http://purl.org/dc/elements/1.1/" '
    'xmlns:dcterms="http://purl.org/dc/terms/" '
    'xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
    'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"/>'
).encode("utf-8")

_APP_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<Properties '
    'xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"/>'
).encode("utf-8")

_CUSTOM_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'
    '<Properties '
    'xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"/>'
).encode("utf-8")

_RE_RSID_ATTR = re.compile(rb'\s+w:rsid[A-Za-z]*="[^"]*"')
_RE_RSIDS = re.compile(rb"<w:rsids>.*?</w:rsids>|<w:rsids/>", re.S)
_RE_AUTHOR = re.compile(rb'(\s(?:w|w15):author=")[^"]*(")')
_RE_INITIALS = re.compile(rb'(\sw:initials=")[^"]*(")')
_RE_DATE = re.compile(rb'\s+w:date="[^"]*"')
_RE_DATE_UTC = re.compile(rb'\s+w16du:dateUtc="[^"]*"')
_RE_PRESENCE = re.compile(rb"<w15:presenceInfo\b[^>]*/>")
_RE_TEMPLATE = re.compile(rb"<w:attachedTemplate\b[^>]*/>")
_RE_TEMPLATE_REL = re.compile(
    rb'<Relationship\b[^>]*relationships/attachedTemplate"[^>]*/>')

_JPEG_EXT = (".jpg", ".jpeg", ".jpe", ".jfif")


def _clean_word_xml(data):
    data = _RE_RSID_ATTR.sub(b"", data)
    data = _RE_AUTHOR.sub(rb"\g<1>" + ANON_AUTHOR.encode() + rb"\g<2>", data)
    data = _RE_INITIALS.sub(rb"\g<1>" + ANON_INITIALS.encode() + rb"\g<2>", data)
    data = _RE_DATE.sub(b"", data)
    data = _RE_DATE_UTC.sub(b"", data)
    return data


def _clean_part(name, data):
    lname = name.lower()
    if lname == "docprops/core.xml":
        return _CORE_XML
    if lname == "docprops/app.xml":
        return _APP_XML
    if lname == "docprops/custom.xml":
        return _CUSTOM_XML
    if lname.endswith(_JPEG_EXT):
        return strip_jpeg_metadata(data)[0]
    if lname.startswith("word/_rels/settings.xml.rels"):
        return _RE_TEMPLATE_REL.sub(b"", data)
    if lname.startswith("word/") and lname.endswith(".xml"):
        data = _clean_word_xml(data)
        if lname == "word/settings.xml":
            data = _RE_RSIDS.sub(b"", data)
            data = _RE_TEMPLATE.sub(b"", data)
        if lname == "word/people.xml":
            data = _RE_PRESENCE.sub(b"", data)
        return data
    return data


def verify_docx(docx_path):
    """Return a list of metadata problems still present (empty = clean)."""
    problems = []
    with zipfile.ZipFile(docx_path) as z:
        names = z.namelist()
        for name in names:
            data = z.read(name)
            lname = name.lower()
            if lname in ("docprops/core.xml", "docprops/app.xml", "docprops/custom.xml"):
                if re.search(rb"<(?:dc|cp|dcterms):(?!coreProperties\b)\w+|<Company|<Manager|<property\b", data):
                    problems.append(f"{name} still has properties")
            if lname.startswith("word/") and lname.endswith(".xml"):
                if _RE_RSID_ATTR.search(data) or _RE_RSIDS.search(data):
                    problems.append(f"{name} still has revision IDs (rsid)")
                if _RE_TEMPLATE.search(data):
                    problems.append(f"{name} still has the template path")
                if _RE_DATE.search(data):
                    problems.append(f"{name} still has revision/comment dates")
            if lname.endswith(_JPEG_EXT) and strip_jpeg_metadata(data)[1]:
                problems.append(f"{name} still has EXIF/XMP")
    return problems


def clean_docx(docx_path, output_path):
    """Write a cleaned copy of docx_path to output_path. Returns a Result."""
    docx_path = Path(docx_path)
    output_path = Path(output_path)
    try:
        zin = zipfile.ZipFile(docx_path)
    except (zipfile.BadZipFile, OSError) as e:
        return Result(docx_path, None, False, [f"cannot open DOCX: {e}"])

    needles = set()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=".docx", dir=output_path.parent)
    os.close(fd)
    try:
        with zin:
            core = zin.read("docProps/core.xml") if "docProps/core.xml" in zin.namelist() else b""
            for tag in (b"dc:creator", b"cp:lastModifiedBy"):
                m = re.search(rb"<" + tag + rb">([^<]+)</" + tag + rb">", core)
                if m and m.group(1).strip():
                    needles.add(m.group(1).strip().decode("utf-8", "ignore"))
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    data = _clean_part(info.filename, zin.read(info))
                    zi = zipfile.ZipInfo(info.filename, date_time=_ZIP_DATE)
                    zi.compress_type = zipfile.ZIP_DEFLATED
                    zi.external_attr = 0o644 << 16
                    zout.writestr(zi, data)
    except Exception as e:
        os.unlink(tmp)
        return Result(docx_path, None, False, [f"error while cleaning: {e}"])

    problems = verify_docx(tmp)
    notes = []
    with zipfile.ZipFile(tmp) as z:
        for needle in sorted(needles):
            if len(needle) >= 3 and any(needle.encode("utf-8") in z.read(n)
                                        for n in z.namelist()):
                notes.append(f"the original author {needle!r} still appears in "
                             "the document content")
    os.replace(tmp, output_path)
    return Result(docx_path, output_path, not problems, problems, notes)
