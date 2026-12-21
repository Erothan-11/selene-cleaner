# Selene Cleaner

![Python](https://img.shields.io/badge/Python_3.8+-3776AB?style=flat-square&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-GPL_3.0-blue?style=flat-square)

Metadata cleaner for PDF and DOCX files, for privacy and OPSEC. GUI (Tkinter) and CLI modes.

## Why

Documents carry hidden data: author and company names, software versions, creation and
modification dates, revision IDs, template paths with your user name, EXIF data in
embedded photos (camera, sometimes GPS), comment authors. Selene Cleaner removes the
items listed below and then re-opens every output file to check that they are gone.

## What gets removed

**PDF** (PyMuPDF, full rewrite: never an incremental update, so older revisions and
unreferenced objects stored in the file are dropped too)

- Document information dictionary (title, author, subject, keywords, creator, producer, dates)
- XMP metadata of the document and of individual objects (images, pages, fonts)
- EXIF, XMP, IPTC and comment segments inside embedded JPEG images (lossless: the image
  data itself is not re-encoded; ICC colour profiles are kept)
- Annotation authors, subjects and dates (or every annotation, with `--remove-annotations`)
- Embedded files and file attachments, JavaScript actions, XFA form data, page thumbnails,
  private application data (`/PieceInfo`)
- The file identifier (`/ID`) is replaced with a random one so the copy cannot be matched
  to the original by ID

Form fields and their values, links, bookmarks and all visible content are kept.

**DOCX → PDF** (default for `.docx`): the text (paragraphs, headings, table cells) is
re-typeset into a new PDF with reportlab and then passed through the PDF cleaner. Only
text is carried over: images, layout and formatting are not reproduced. Long lines are
wrapped. A Unicode font is used if one is found (DejaVu Sans, Arial or Liberation Sans);
otherwise Helvetica is used and characters outside Latin-1 will be missing.

**DOCX → DOCX** (`--docx docx`): keeps the document as Word file, with its formatting:

- Core, extended and custom properties (author, last modified by, company, manager,
  template, title, dates, revision count, editing time...)
- Comment and tracked-change authors become `Author`/`A`; their dates are removed; account
  info in `people.xml` is removed
- Revision session IDs (`rsid`), attached template path, EXIF/XMP in embedded JPEGs,
  timestamps of the zip entries

## Limitations

- Visible content is never changed: names in the text, headers, footers, bookmarks or
  form fields stay. If the original author's name still appears anywhere in the output,
  the tool prints a note.
- Images other than JPEG (PNG, JPEG 2000...) are copied as they are.
- Encrypted PDFs must be decrypted first.
- In DOCX output, the text of comments and tracked changes is kept (only their author
  and date are anonymised); `customXml` parts (e.g. SharePoint data) are not touched.
- The DOCX → PDF conversion is text only and does not include tracked insertions.
- No cleaner can guarantee anonymity: check the result with a second tool
  (for example `exiftool -a -G1 file.pdf`) when it matters.

## Usage

```bash
# Install dependencies
pip install -r requirements.txt

# GUI mode
python selene_cleaner.py

# CLI mode (either form works)
python selene_cleaner.py document.pdf report.docx
python -m src document.pdf report.docx

# Options
python -m src --docx both report.docx           # clean PDF and clean DOCX
python -m src --remove-annotations scan.pdf     # also delete comments/highlights
python -m src -o cleaned/ *.pdf                 # choose the output folder
```

The CLI exits with status 1 if any file failed or could not be verified clean.

## Output

Cleaned files are written to `./dist/` (or the folder given with `-o`):

| Input | Output |
|---|---|
| `name.pdf` | `Clean_name.pdf` |
| `name.docx` (PDF mode) | `Clean_name_docx.pdf` |
| `name.docx` (DOCX mode) | `Clean_name.docx` |

If two inputs would produce the same name in one run, `_2`, `_3`... is appended.
Each file is reported as `[OK]` (verified clean), `[WARN]` (written, but something
remained) or `[ERROR]` (not processed).

## Requirements

- Python 3.8+
- PyMuPDF 1.24.3+, python-docx, reportlab 4+

## License

GPL-3.0
