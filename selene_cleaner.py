# Copyright (c) 2025-2026 Fran Rudes (@Erothan-11)
# SPDX-License-Identifier: GPL-3.0-or-later
# selene_cleaner.py
"""Selene Cleaner entry point.

  python selene_cleaner.py               -> graphical interface
  python selene_cleaner.py FILE... [opt] -> command line (same as python -m src)
"""
import sys
from pathlib import Path

APP_NAME = "Selene Cleaner"


def run_gui():
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext

    from src.processor import process_files

    output_dir = Path("dist").resolve()

    root = tk.Tk()
    root.title(APP_NAME)
    root.geometry("560x420")
    icon = Path(__file__).with_name("Selene_cleaner.ico")
    if sys.platform == "win32" and icon.exists():
        try:
            root.iconbitmap(str(icon))
        except tk.TclError:
            pass

    make_pdf = tk.BooleanVar(value=True)
    make_docx = tk.BooleanVar(value=False)
    drop_annots = tk.BooleanVar(value=False)

    def log(text):
        out.configure(state="normal")
        out.insert("end", text + "\n")
        out.see("end")
        out.configure(state="disabled")

    def open_files():
        paths = filedialog.askopenfilenames(
            title="Selecciona archivos DOCX o PDF",
            filetypes=[("Documentos", "*.docx *.pdf"), ("Todos", "*.*")],
        )
        if not paths:
            return
        if make_pdf.get() and make_docx.get():
            mode = "both"
        elif make_docx.get():
            mode = "docx"
        elif make_pdf.get():
            mode = "pdf"
        else:
            messagebox.showwarning(APP_NAME, "Marca al menos una salida para los DOCX.")
            return

        root.config(cursor="watch")
        root.update()
        try:
            results = process_files(paths, output_dir, mode, drop_annots.get())
        finally:
            root.config(cursor="")

        for r in results:
            log(r.summary())
        ok = sum(1 for r in results if r.ok)
        failed = len(results) - ok
        log(f"-- {ok} de {len(results)} archivo(s) limpios. Carpeta: {output_dir}\n")
        if failed == 0:
            messagebox.showinfo(APP_NAME, f"{ok} archivo(s) limpiados y verificados.\n\n"
                                          f"Carpeta de salida:\n{output_dir}")
        else:
            messagebox.showwarning(
                APP_NAME,
                f"{ok} correcto(s), {failed} con errores o limpieza incompleta.\n"
                "Revisa el detalle en la ventana.")

    tk.Label(root, text=APP_NAME, font=("Arial", 16)).pack(pady=(10, 2))
    tk.Label(root, text="Selecciona uno o más archivos .docx o .pdf\n"
                        "para generar una versión sin metadatos.").pack()

    opts = tk.LabelFrame(root, text="Opciones")
    opts.pack(padx=12, pady=6, fill="x")
    tk.Checkbutton(opts, text="DOCX: crear PDF limpio (solo texto)",
                   variable=make_pdf).pack(anchor="w")
    tk.Checkbutton(opts, text="DOCX: crear DOCX limpio (conserva formato)",
                   variable=make_docx).pack(anchor="w")
    tk.Checkbutton(opts, text="PDF: eliminar todas las anotaciones y comentarios",
                   variable=drop_annots).pack(anchor="w")

    tk.Button(root, text="Elegir archivos", font=("Arial", 12),
              command=open_files).pack(pady=6)

    out = scrolledtext.ScrolledText(root, height=10, state="disabled",
                                    font=("Consolas", 9))
    out.pack(padx=12, pady=(0, 10), fill="both", expand=True)

    root.mainloop()


def main():
    if len(sys.argv) > 1:
        from src.cli import main as cli_main
        return cli_main(sys.argv[1:])
    run_gui()
    return 0


if __name__ == "__main__":
    sys.exit(main())
