# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# gui_cleaner.py
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
import shutil

from src.docx_to_pdf import convert_docx_to_clean_pdf
from src.pdf_cleaner import clean_pdf_metadata

def process_files(filepaths):
    output_dir = Path("dist")
    output_dir.mkdir(exist_ok=True)

    for path in filepaths:
        p = Path(path)
        if p.suffix.lower() == ".docx":
            convert_docx_to_clean_pdf(p, output_dir)
        elif p.suffix.lower() == ".pdf":
            clean_pdf_metadata(p, output_dir)
        else:
            messagebox.showwarning("Tipo no soportado", f"Archivo no compatible: {p.name}")

    messagebox.showinfo("¡Completado!", "Todos los archivos han sido limpiados. Revisa la carpeta /dist")

def open_files():
    filepaths = filedialog.askopenfilenames(
        title="Selecciona archivos DOCX o PDF",
        filetypes=[("Documentos", "*.docx *.pdf")]
    )
    if filepaths:
        process_files(filepaths)

def main():
    root = tk.Tk()
    root.title("PDFCleaner Pro")
    root.geometry("400x200")
    root.resizable(False, False)

    tk.Label(root, text=" PDFCleaner Pro", font=("Arial", 16)).pack(pady=10)
    tk.Label(root, text="Selecciona uno o más archivos .docx o .pdf\npara generar una versión limpia.").pack(pady=5)

    tk.Button(root, text=" Elegir archivos", font=("Arial", 12), command=open_files).pack(pady=20)

    root.mainloop()

if __name__ == "__main__":
    main()
