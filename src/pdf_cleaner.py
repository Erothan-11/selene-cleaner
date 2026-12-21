# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/pdf_cleaner.py
"""Remove metadata from PDF files with PyMuPDF.

The output is always a full rewrite (never an incremental update), so
previous revisions of the file and unreferenced objects are dropped.
"""
import os
import secrets
import tempfile
from pathlib import Path

import pymupdf

from .jpeg_strip import strip_jpeg_metadata, has_jpeg_metadata
from .result import Result

# Keys that carry private application data on pages, images, forms...
_PRIVATE_KEYS = ("Metadata", "PieceInfo", "LastModified")
# Annotation keys that identify the author or editing times
_ANNOT_KEYS = ("T", "Subj", "CreationDate", "M")


def _key_present(doc, xref, key):
    kind, _ = doc.xref_get_key(xref, key)
    return kind != "null"


def _is_annotation(doc, xref):
    kind, value = doc.xref_get_key(xref, "Type")
    if value == "/Annot":
        return True
    # Annotations without /Type: recognise them by a known subtype
    kind, sub = doc.xref_get_key(xref, "Subtype")
    return kind == "name" and sub in _ANNOT_SUBTYPES


_ANNOT_SUBTYPES = {
    "/Text", "/FreeText", "/Line", "/Square", "/Circle", "/Polygon",
    "/PolyLine", "/Highlight", "/Underline", "/Squiggly", "/StrikeOut",
    "/Stamp", "/Caret", "/Ink", "/Popup", "/FileAttachment", "/Sound",
    "/Redact",
}


def _is_jpeg_stream(doc, xref):
    kind, value = doc.xref_get_key(xref, "Filter")
    if kind == "name":
        return value == "/DCTDecode"
    if kind == "array":
        return value.replace(" ", "") in ("[/DCTDecode]",)
    return False


def _is_js_action(doc, xref, key=""):
    path = f"{key}/S" if key else "S"
    return doc.xref_get_key(xref, path)[1] == "/JavaScript"


def _strip_javascript(doc, xref):
    """Neutralise JavaScript actions stored in this object."""
    if _is_js_action(doc, xref):
        doc.xref_set_key(xref, "JS", "null")
        doc.xref_set_key(xref, "S", "null")
    for key in ("A", "OpenAction"):
        if _is_js_action(doc, xref, key):
            doc.xref_set_key(xref, key, "null")
    # Additional actions (triggers on open/close/print/fields) are scripts
    if _key_present(doc, xref, "AA"):
        doc.xref_set_key(xref, "AA", "null")


def _strip_object(doc, xref):
    _strip_javascript(doc, xref)
    for key in _PRIVATE_KEYS:
        if _key_present(doc, xref, key):
            doc.xref_set_key(xref, key, "null")

    if _is_annotation(doc, xref):
        kind, sub = doc.xref_get_key(xref, "Subtype")
        # /T of a form field (Widget) is the field name, not an author
        if sub != "/Widget":
            for key in _ANNOT_KEYS:
                if _key_present(doc, xref, key):
                    doc.xref_set_key(xref, key, "null")

    if doc.xref_is_stream(xref) and _is_jpeg_stream(doc, xref):
        raw = doc.xref_stream_raw(xref)
        new, changed = strip_jpeg_metadata(raw)
        if changed:
            doc.update_stream(xref, new, compress=False)
            # update_stream may reset the filter: restore it
            doc.xref_set_key(xref, "Filter", "/DCTDecode")
            doc.xref_set_key(xref, "DecodeParms", "null")


def _strip_objects(doc, remove_annotations):
    """Walk every object and drop private keys / JPEG metadata."""
    if remove_annotations:
        for page in doc:
            annot = page.first_annot
            while annot:
                nxt = annot.next
                page.delete_annot(annot)
                annot = nxt

    for xref in range(1, doc.xref_length()):
        try:
            _strip_object(doc, xref)
        except Exception:
            continue  # free or non-dictionary object: nothing to strip

    cat = doc.pdf_catalog()
    # Stray /Info in the catalog and document-level scripts
    doc.xref_set_key(cat, "Info", "null")
    _remove_subkey(doc, cat, "Names", "JavaScript")
    if doc.embfile_count() == 0:
        _remove_subkey(doc, cat, "Names", "EmbeddedFiles")
    if doc.xref_get_key(cat, "PageMode")[1] == "/UseAttachments":
        doc.xref_set_key(cat, "PageMode", "null")

    # New random file identifier: the original /ID can link the clean copy
    # to the source file
    doc.xref_set_key(-1, "ID", f"[<{secrets.token_hex(16)}> <{secrets.token_hex(16)}>]")

    # XFA forms keep their own XML data (often with author info)
    _remove_subkey(doc, cat, "AcroForm", "XFA")


def _remove_subkey(doc, xref, key, subkey):
    """Delete key/subkey whether key holds an inline dict or a reference."""
    kind, value = doc.xref_get_key(xref, key)
    if kind == "xref":
        target = int(value.split()[0])
        if _key_present(doc, target, subkey):
            doc.xref_set_key(target, subkey, "null")
    elif kind == "dict":
        if _key_present(doc, xref, f"{key}/{subkey}"):
            doc.xref_set_key(xref, f"{key}/{subkey}", "null")


def _save_kwargs():
    """Save options for a full, compacted rewrite. Some options only exist
    in newer PyMuPDF releases, so pass only the ones that are supported."""
    import inspect
    wanted = dict(garbage=4, clean=True, deflate=True, incremental=False,
                  preserve_metadata=0, no_new_id=True)
    params = inspect.signature(pymupdf.Document.save).parameters
    return {k: v for k, v in wanted.items() if k in params}


def find_strings(path, needles):
    """Search the raw bytes of a file for the given strings (e.g. the
    original author). Hits are reported as notes: after cleaning they can
    only come from content such as bookmarks, links or form fields."""
    notes = []
    raw = Path(path).read_bytes()
    for needle in needles:
        if not needle or len(needle) < 3:
            continue
        for enc in (needle.encode("utf-8", "ignore"),
                    needle.encode("utf-16-be", "ignore")):
            if enc and enc in raw:
                notes.append(f"the original author/creator {needle!r} still appears "
                             "in the file content (text, bookmarks or form fields)")
                break
    return notes


def verify_pdf(pdf_path):
    """Reopen a PDF and list metadata that is still present.

    Returns a list of problems (empty = clean).
    """
    problems = []
    doc = pymupdf.open(pdf_path)
    try:
        for key, value in (doc.metadata or {}).items():
            if key in ("format", "encryption"):
                continue
            if value:
                problems.append(f"metadata '{key}' = {value!r}")
        if doc.get_xml_metadata():
            problems.append("document XMP metadata present")
        if doc.embfile_count():
            problems.append(f"{doc.embfile_count()} embedded file(s)")
        if _key_present(doc, -1, "Info") or _key_present(doc, doc.pdf_catalog(), "Info"):
            kind, info = doc.xref_get_key(-1, "Info")
            problems.append("document /Info dictionary present")
        for xref in range(1, doc.xref_length()):
            try:
                is_stream = doc.xref_is_stream(xref)
                for key in _PRIVATE_KEYS:
                    if _key_present(doc, xref, key):
                        problems.append(f"object {xref} has /{key}")
                if _is_annotation(doc, xref):
                    kind, sub = doc.xref_get_key(xref, "Subtype")
                    if sub != "/Widget" and _key_present(doc, xref, "T"):
                        problems.append(f"annotation {xref} has an author (/T)")
                if (_is_js_action(doc, xref) or _is_js_action(doc, xref, "A")
                        or _is_js_action(doc, xref, "OpenAction")):
                    problems.append(f"object {xref} has a JavaScript action")
                if is_stream and _is_jpeg_stream(doc, xref):
                    if has_jpeg_metadata(doc.xref_stream_raw(xref)):
                        problems.append(f"image {xref} still has EXIF/XMP/comments")
            except Exception:
                continue
    finally:
        doc.close()

    return problems


def _collect_needles(doc):
    """Original metadata values, used to double-check the output."""
    needles = set()
    for key in ("author", "creator", "producer"):
        value = (doc.metadata or {}).get(key) or ""
        if value.strip():
            needles.add(value.strip())
    for page in doc:
        for annot in page.annots() or []:
            title = annot.info.get("title", "").strip()
            if title:
                needles.add(title)
    return needles


def clean_pdf_metadata(pdf_path, output_path, remove_annotations=False,
                       extra_needles=()):
    """Clean pdf_path and write the result to output_path.

    Returns a Result with ok=True only if the verification of the output
    found nothing left.
    """
    pdf_path = Path(pdf_path)
    output_path = Path(output_path)
    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        return Result(pdf_path, None, False, [f"cannot open PDF: {e}"])

    try:
        if doc.needs_pass:
            return Result(pdf_path, None, False,
                          ["PDF is password protected; decrypt it first"])
        if not doc.is_pdf:
            return Result(pdf_path, None, False, ["not a PDF file"])

        needles = _collect_needles(doc) | set(extra_needles)

        doc.set_metadata({})
        doc.del_xml_metadata()
        doc.scrub(
            attached_files=True,   # file attachment annotations
            clean_pages=True,
            embedded_files=True,
            hidden_text=False,     # would delete OCR text layers
            javascript=True,
            metadata=True,
            redactions=False,      # do not alter visible content
            remove_links=False,
            reset_fields=False,    # keep filled-in form values
            reset_responses=True,  # annotation replies
            thumbnails=True,
            xml_metadata=True,
        )
        _strip_objects(doc, remove_annotations)

        # Write to a temp file in the target folder, then move into place
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(suffix=".pdf", dir=output_path.parent)
        os.close(fd)
        try:
            doc.save(tmp, **_save_kwargs())
        except Exception:
            os.unlink(tmp)
            raise
    except Exception as e:
        return Result(pdf_path, None, False, [f"error while cleaning: {e}"])
    finally:
        doc.close()

    problems = verify_pdf(tmp)
    notes = find_strings(tmp, needles)
    os.replace(tmp, output_path)
    return Result(pdf_path, output_path, not problems, problems, notes)
