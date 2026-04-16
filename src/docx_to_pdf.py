# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# src/docx_to_pdf.py
from docx import Document
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from pathlib import Path
import os

def convert_docx_to_clean_pdf(docx_path: Path, output_dir: Path):
    try:
        document = Document(docx_path)
        text_lines = []

        for para in document.paragraphs:
            line = para.text.strip()
            if line:
                text_lines.append(line)

        # Output file path
        clean_name = f"Clean_{docx_path.stem}.pdf"
        output_path = output_dir / clean_name

        # Create clean PDF
        c = canvas.Canvas(str(output_path), pagesize=A4)
        width, height = A4
        y_position = height - 50

        for line in text_lines:
            if y_position < 50:
                c.showPage()
                y_position = height - 50
            c.drawString(50, y_position, line)
            y_position -= 15

        c.save()
        print(f" DOCX convertido y limpiado: {output_path}")

    except Exception as e:
        print(f" Error al procesar {docx_path.name}: {e}")