"""Graphical window (CustomTkinter) for DocSort OCR."""

from __future__ import annotations

import os
import sys
from tkinter import messagebox

import customtkinter as ctk

from .. import __version__, services
from ..adapters import ocr
from ..core.rules import OTHERS, RECEIPTS
from . import theme

LABELS = {
    RECEIPTS: ("Receipt / payment", "ok"),
    OTHERS: ("Other fiscal document", "ok"),
    services.NOT_FISCAL: ("Not fiscal (left in place)", "warn"),
    services.ERROR: ("Error", "bad"),
}


class StatTile(ctk.CTkFrame):
    def __init__(self, parent, title: str, color):
        super().__init__(parent, fg_color=theme.CARD, corner_radius=12)
        self.value = ctk.CTkLabel(self, text="0", font=theme.font(24, "bold"), text_color=color)
        self.value.pack(padx=16, pady=(10, 0), anchor="w")
        ctk.CTkLabel(self, text=title, font=theme.font(12), text_color=theme.MUTED
                     ).pack(padx=16, pady=(0, 10), anchor="w")

    def set(self, n: int) -> None:
        self.value.configure(text=str(n))


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        theme.setup()
        self.title(f"DocSort OCR {__version__}")
        self.geometry("920x760")
        self.minsize(780, 620)
        self.configure(fg_color=theme.BG)
        self.result: services.SortResult | None = None
        self.quiet = False   # True during the automatic build check (no pop-ups)
        self.counts: dict[str, int] = {}
        self.tesseract = ocr.configure_tesseract()
        self.portuguese = bool(self.tesseract) and ocr.has_language()
        self._build()

    def _build(self) -> None:
        pad = {"padx": 24}
        theme.header(self, "DocSort OCR",
                     "Reads images of Brazilian fiscal documents with OCR and sorts them: "
                     "receipts and payment proofs go to \"receipts\", other fiscal documents "
                     "to \"others\". Images without fiscal content stay where they are."
                     ).pack(fill="x", pady=(20, 12), **pad)

        box = theme.card(self)
        box.pack(fill="x", **pad)
        inner = ctk.CTkFrame(box, fg_color="transparent")
        inner.pack(fill="x", padx=18, pady=16)
        self.source = theme.FolderPicker(inner, "Folder with the images",
                                         "Select the directory with images to analyze")
        self.source.pack(fill="x")
        self.dest = theme.FolderPicker(inner, "Destination folder",
                                       "Select the destination directory")
        self.dest.pack(fill="x", pady=(10, 0))

        self.copy_var = ctk.BooleanVar(value=False)
        self.copy_check = ctk.CTkCheckBox(
            inner, variable=self.copy_var,
            text="Copy the files instead of moving them (keeps the originals)")
        self.copy_check.pack(anchor="w", pady=(12, 0))

        run_row = ctk.CTkFrame(inner, fg_color="transparent")
        run_row.pack(fill="x", pady=(14, 0))
        self.run_button = ctk.CTkButton(run_row, text="Sort documents", height=40, width=170,
                                        font=theme.font(14, "bold"), command=self.start)
        self.run_button.pack(side="left")
        self.progress = ctk.CTkProgressBar(run_row, height=10)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True, padx=(16, 0))

        tiles = ctk.CTkFrame(self, fg_color="transparent")
        tiles.pack(fill="x", pady=(12, 0), **pad)
        self.tiles = {
            RECEIPTS: StatTile(tiles, "Receipts / payments", theme.OK),
            OTHERS: StatTile(tiles, "Other fiscal", theme.ACCENT),
            services.NOT_FISCAL: StatTile(tiles, "Not fiscal", theme.MUTED),
            services.ERROR: StatTile(tiles, "Errors", theme.BAD),
        }
        for i, tile in enumerate(self.tiles.values()):
            tiles.grid_columnconfigure(i, weight=1, uniform="tiles")
            tile.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 8, 0))

        self.status = ctk.CTkLabel(self, text="Choose the two folders and click \"Sort documents\".",
                                   anchor="w", text_color=theme.MUTED, font=theme.font(12))
        self.status.pack(fill="x", pady=(10, 4), **pad)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", pady=(10, 16), **pad)
        self.open_dest = ctk.CTkButton(bottom, text="Open destination folder", state="disabled",
                                       fg_color="transparent", border_width=1,
                                       text_color=("#111827", "#e5e7eb"),
                                       command=lambda: theme.open_path(self.result.destination))
        self.open_dest.pack(side="left")
        if not self.tesseract:
            ocr_text, color = "Tesseract OCR: not found - install it to use this program", theme.BAD
        elif not self.portuguese:
            ocr_text, color = "Tesseract OCR: found, but the Portuguese language (por) is missing", theme.WARN
        else:
            ocr_text, color = "Tesseract OCR: found (Portuguese installed)", theme.OK
        ctk.CTkLabel(bottom, text=ocr_text, font=theme.font(11), text_color=color).pack(side="right")

        table_card = theme.card(self)
        table_card.pack(fill="both", expand=True, **pad)
        self.table = theme.results_table(table_card, [("file", "File", 420),
                                                      ("result", "Result", 320)])
        self.table.frame.pack(fill="both", expand=True, padx=10, pady=10)

    def set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self.run_button.configure(state=state, text="Sorting..." if busy else "Sort documents")
        self.copy_check.configure(state=state)
        self.source.set_enabled(not busy)
        self.dest.set_enabled(not busy)

    def start(self) -> None:
        source, dest = self.source.get(), self.dest.get()
        if not os.path.isdir(source):
            self.warn("Folder not found", "Choose a valid folder with the images.")
            return
        if not dest:
            self.warn("Destination missing", "Choose the destination folder.")
            return
        if not self.copy_var.get() and not self.quiet and not messagebox.askokcancel(
                "Move files?", "Fiscal documents will be MOVED out of the source folder "
                "into the destination folder. Continue?"):
            return
        self.table.delete(*self.table.get_children())
        self.counts = {k: 0 for k in self.tiles}
        for tile in self.tiles.values():
            tile.set(0)
        self.progress.set(0)
        self.set_busy(True)
        copy = self.copy_var.get()

        def work(post):
            os.makedirs(dest, exist_ok=True)
            return services.run(source, dest, copy=copy,
                                progress=lambda d, t, item: post("progress", (d, t, item)))

        theme.BackgroundTask(self, work, self.on_message).start()

    def warn(self, title: str, text: str) -> None:
        self.status.configure(text=f"Error: {text}")
        if not self.quiet:
            messagebox.showwarning(title, text)

    def on_message(self, kind: str, payload) -> None:
        if kind == "progress":
            done, total, item = payload
            self.progress.set(done / total if total else 1)
            self.status.configure(text=f"Processed {done} of {total}")
            label, tag = LABELS[item.outcome]
            if item.outcome == services.ERROR:
                label = f"Error: {item.detail}"
            self.table.insert("", "end", values=(item.file, label), tags=(tag,))
            self.counts[item.outcome] += 1
            self.tiles[item.outcome].set(self.counts[item.outcome])
        elif kind == "error":
            self.set_busy(False)
            self.warn("Error", str(payload))
        elif kind == "done":
            self.result = payload
            self.set_busy(False)
            self.progress.set(1)
            t = payload.totals
            verb = "copied" if self.copy_var.get() else "moved"
            self.status.configure(
                text=f"Processing complete: {len(payload.files)} image(s). "
                     f"{t['receipts'] + t['others']} {verb} to {payload.destination}")
            self.open_dest.configure(state="normal")
            if not payload.files and not self.quiet:
                messagebox.showinfo("No images", "No .png, .jpg, .jpeg, .tiff or .bmp files "
                                    "were found in the source folder.")


def main(argv=None) -> int:
    """Open the window.

    ``--source PATH`` / ``--dest PATH`` fill in the folders and ``--copy``
    ticks the copy option. ``--smoke-test`` is used by the build check: it
    opens and closes the window; with both folders it also runs the sorting.
    """
    argv = sys.argv[1:] if argv is None else list(argv)
    app = App()
    exit_code = 0
    for flag, picker in (("--source", app.source), ("--dest", app.dest)):
        if flag in argv:
            picker.var.set(argv[argv.index(flag) + 1])
    if "--copy" in argv:
        app.copy_var.set(True)
    if "--smoke-test" in argv:
        app.quiet = True
        if "--source" in argv and "--dest" in argv:
            def wait_for_result():
                nonlocal exit_code
                if app.result is not None:
                    app.after(500, app.destroy)
                elif app.status.cget("text").startswith("Error"):
                    exit_code = 1
                    app.destroy()
                else:
                    app.after(200, wait_for_result)
            app.after(500, app.start)
            app.after(800, wait_for_result)
        else:
            app.after(1500, app.destroy)
    app.mainloop()
    return exit_code
