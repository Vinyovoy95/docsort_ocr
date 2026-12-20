"""The original flow: two folder dialogs, a progress bar and a summary box."""

from __future__ import annotations

from tkinter import Tk, filedialog, messagebox

from tqdm import tqdm

from .. import services
from ..adapters.ocr import configure_tesseract


def choose_directory(title: str) -> str:
    root = Tk()
    root.withdraw()
    return filedialog.askdirectory(title=title)


def main() -> int:
    configure_tesseract()
    source = choose_directory("Select the directory with images to analyze")
    if not source:
        messagebox.showinfo("Canceled", "Source directory not selected.")
        return 1
    destination = choose_directory("Select the destination directory")
    if not destination:
        messagebox.showinfo("Canceled", "Destination directory not selected.")
        return 1

    bar = tqdm(desc="Processing", unit="file")

    def progress(done, total, _item):
        bar.total = total
        bar.n = done
        bar.refresh()

    result = services.run(source, destination, progress=progress)
    bar.close()
    totals = result.totals
    messagebox.showinfo(
        "Completed",
        f"Processing complete.\nReceipts/Payments: {totals['receipts']}\nOthers: {totals['others']}"
        + (f"\nErrors: {totals['error']}" if totals["error"] else ""),
    )
    return 0
