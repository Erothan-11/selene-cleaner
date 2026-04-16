# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/pdf_cleaner.py
import fitz  # PyMuPDF
from pathlib import Path
import subprocess
import shutil
import os

def clean_pdf_metadata(pdf_path: Path, output_dir: Path):
    try:
        # Cargar y reescribir sin metadatos con PyMuPDF
        doc = fitz.open(pdf_path)
        doc.set_metadata({})  # Borrar metadatos

        clean_name = f"Clean_{pdf_path.stem}.pdf"
        output_path = output_dir / clean_name
        doc.save(str(output_path))
        doc.close()

        print(f" Metadatos eliminados con PyMuPDF: {output_path.name}")

        # Si exiftool está disponible, limpiar XMP embebido también
        if shutil.which("exiftool"):
            subprocess.run([
                "exiftool", "-all=", "-XMP:All=", "-overwrite_original", str(output_path)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            print(f" Limpieza profunda completada con exiftool: {output_path.name}")
        else:
            print(" exiftool no encontrado: limpieza parcial aplicada (XMP puede quedar)")

    except Exception as e:
        print(f" Error al procesar {pdf_path.name}: {e}")