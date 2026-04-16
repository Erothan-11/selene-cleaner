# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
import os
import sys
import shutil
from pathlib import Path

from src.docx_to_pdf import convert_docx_to_clean_pdf
from src.pdf_cleaner import clean_pdf_metadata


def ensure_output_dir():
    output_dir = Path("dist")
    output_dir.mkdir(exist_ok=True)
    return output_dir


def process_file(file_path):
    file_path = Path(file_path)
    if not file_path.exists():
        print(f" Archivo no encontrado: {file_path}")
        return

    output_dir = ensure_output_dir()
    
    if file_path.suffix.lower() == ".docx":
        convert_docx_to_clean_pdf(file_path, output_dir)
    elif file_path.suffix.lower() == ".pdf":
        clean_pdf_metadata(file_path, output_dir)
    else:
        print(f" Tipo de archivo no soportado: {file_path.suffix}")


def main():
    if len(sys.argv) < 2:
        print("\n RudesPDFCleaner Pro")
        print("Arrastra archivos .docx o .pdf sobre este script para limpiarlos.")
        return

    for arg in sys.argv[1:]:
        process_file(arg)

    print("\n Limpieza completada. Archivos guardados en /dist\n")


if __name__ == "__main__":
    main()