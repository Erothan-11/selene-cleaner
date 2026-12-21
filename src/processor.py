# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/processor.py
"""Dispatch files to the right cleaner and choose output names."""
from pathlib import Path

from .docx_cleaner import clean_docx
from .docx_to_pdf import convert_docx_to_clean_pdf
from .pdf_cleaner import clean_pdf_metadata
from .result import Result

DOCX_MODES = ("pdf", "docx", "both")


class _Namer:
    """Output names: Clean_<name>.pdf for PDFs, Clean_<name>_docx.pdf for
    DOCX converted to PDF and Clean_<name>.docx for cleaned DOCX. If two
    inputs in the same run would produce the same name (same file name in
    different folders), _2, _3... is appended."""

    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)
        self.used = set()

    def get(self, stem, suffix):
        candidate = self.output_dir / f"Clean_{stem}{suffix}"
        n = 2
        while candidate.resolve() in self.used:
            candidate = self.output_dir / f"Clean_{stem}_{n}{suffix}"
            n += 1
        self.used.add(candidate.resolve())
        return candidate


def process_files(paths, output_dir="dist", docx_mode="pdf",
                  remove_annotations=False):
    """Clean every file in paths. Returns a list of Result (one per output)."""
    if docx_mode not in DOCX_MODES:
        raise ValueError(f"docx_mode must be one of {DOCX_MODES}")
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    namer = _Namer(output_dir)
    results = []
    for raw in paths:
        path = Path(raw)
        if not path.is_file():
            results.append(Result(path, None, False, ["file not found"]))
            continue
        ext = path.suffix.lower()
        if ext == ".pdf":
            results.append(clean_pdf_metadata(
                path, namer.get(path.stem, ".pdf"),
                remove_annotations=remove_annotations))
        elif ext == ".docx":
            if docx_mode in ("pdf", "both"):
                results.append(convert_docx_to_clean_pdf(
                    path, namer.get(path.stem + "_docx", ".pdf")))
            if docx_mode in ("docx", "both"):
                results.append(clean_docx(path, namer.get(path.stem, ".docx")))
        else:
            results.append(Result(path, None, False,
                                  [f"unsupported file type: {path.suffix or '(none)'}"]))
    return results
