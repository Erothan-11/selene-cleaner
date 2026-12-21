# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/cli.py
"""Command line interface: python -m src [options] FILE..."""
import argparse
import sys

from .processor import DOCX_MODES, process_files


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="selene_cleaner",
        description="Selene Cleaner: remove metadata from PDF and DOCX files.",
    )
    parser.add_argument("files", nargs="+", help=".pdf or .docx files")
    parser.add_argument("-o", "--output-dir", default="dist",
                        help="output folder (default: ./dist)")
    parser.add_argument("--docx", choices=DOCX_MODES, default="pdf",
                        help="DOCX output: pdf = plain-text clean PDF (default), "
                             "docx = cleaned DOCX, both = both files")
    parser.add_argument("--remove-annotations", action="store_true",
                        help="delete all PDF annotations (comments, highlights...)"
                             " instead of only removing their author")
    args = parser.parse_args(argv)

    results = process_files(args.files, args.output_dir, args.docx,
                            args.remove_annotations)
    for r in results:
        print(r.summary())
    failed = [r for r in results if not r.ok]
    print(f"\n{len(results) - len(failed)} of {len(results)} file(s) cleaned and verified.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
