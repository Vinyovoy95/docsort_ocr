"""Use cases: sorting a folder, shared by the window and the original flow."""

from __future__ import annotations

import concurrent.futures
import os
from dataclasses import dataclass, field
from typing import Callable, Optional

from .adapters import files
from .core.rules import CATEGORIES, classify

Ocr = Callable[[str], str]
Progress = Callable[[int, int, "FileResult"], None]

NOT_FISCAL = "not fiscal"
ERROR = "error"


@dataclass
class FileResult:
    file: str
    outcome: str            # "receipts", "others", "not fiscal" or "error"
    detail: str = ""        # new path, or the error message


@dataclass
class SortResult:
    source: str
    destination: str
    files: list[FileResult] = field(default_factory=list)

    def count(self, outcome: str) -> int:
        return sum(1 for f in self.files if f.outcome == outcome)

    @property
    def totals(self) -> dict:
        """Same keys as the original summary, plus the new ones."""
        totals = {c: self.count(c) for c in CATEGORIES}
        totals[NOT_FISCAL] = self.count(NOT_FISCAL)
        totals[ERROR] = self.count(ERROR)
        return totals


def _default_ocr(path: str) -> str:
    from .adapters.ocr import perform_ocr
    return perform_ocr(path)


def process_file(file_path: str, destination: str, ocr: Ocr = _default_ocr,
                 copy: bool = False) -> FileResult:
    name = os.path.basename(file_path)
    try:
        category = classify(ocr(file_path))
        if category is None:
            return FileResult(name, NOT_FISCAL)
        new_path = files.send_to_category(file_path, destination, category, copy=copy)
        return FileResult(name, category, new_path)
    except Exception as e:  # one bad file no longer stops the whole batch
        return FileResult(name, ERROR, str(e))


def run(source: str, destination: str, ocr: Ocr = _default_ocr, copy: bool = False,
        progress: Optional[Progress] = None, max_workers: int | None = None) -> SortResult:
    """OCR every image in ``source`` in parallel and sort the fiscal ones."""
    result = SortResult(os.path.abspath(source), os.path.abspath(destination))
    names = files.list_images(source)
    paths = [os.path.join(source, n) for n in names]
    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
        for i, item in enumerate(executor.map(
                lambda p: process_file(p, destination, ocr, copy), paths)):
            result.files.append(item)
            if progress:
                progress(i + 1, len(paths), item)
    return result
