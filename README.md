# Selene Cleaner

![Python](https://img.shields.io/badge/Python_3-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-GPL_3.0-blue?style=flat-square)

Metadata cleaner for PDF and DOCX files. Strips all metadata (author, creation date, software, XMP, EXIF) for privacy and OPSEC. GUI (Tkinter) and CLI modes.

## Why

Every document you send carries hidden metadata: your name, software version, OS, creation/modification dates, GPS coordinates (in some cases). Selene Cleaner removes all of it.

## Features

- **PDF cleaning** — Removes all metadata via PyMuPDF + deep XMP cleaning with exiftool (if available)
- **DOCX to clean PDF** — Converts Word documents to clean PDFs with zero metadata
- **GUI mode** — Simple Tkinter interface, select files and clean
- **CLI mode** — Drag & drop files onto the script or pass as arguments
- **Batch processing** — Process multiple files at once

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# GUI mode
python selene_cleaner.py

# CLI mode
python src/__init__.py document.pdf report.docx
```

## Optional

Install [exiftool](https://exiftool.org/) for deep XMP/EXIF metadata cleaning on PDFs. Without it, PyMuPDF handles standard metadata but some embedded XMP may remain.

## Output

Cleaned files are saved to `./dist/` as `Clean_<original_name>.pdf`.

## Requirements

- Python 3.6+
- PyMuPDF, python-docx, reportlab
- Optional: exiftool

## License

GPL-3.0
