"""File system work: listing images and moving them into category folders."""

from __future__ import annotations

import os
import shutil

from ..core.rules import is_image


def list_images(source: str) -> list[str]:
    """Image files directly inside ``source`` (sub-folders are not read)."""
    return sorted(f for f in os.listdir(source)
                  if os.path.isfile(os.path.join(source, f)) and is_image(f))


def free_name(folder: str, file_name: str) -> str:
    """``file_name`` or, if it is taken, ``name (1).ext``, ``name (2).ext``..."""
    target = os.path.join(folder, file_name)
    stem, ext = os.path.splitext(file_name)
    n = 1
    while os.path.exists(target):
        target = os.path.join(folder, f"{stem} ({n}){ext}")
        n += 1
    return target


def send_to_category(file_path: str, destination: str, category: str, copy: bool = False) -> str:
    """Move (or copy) the file into ``destination/category``. Returns the new path."""
    category_path = os.path.join(destination, category)
    os.makedirs(category_path, exist_ok=True)
    target = free_name(category_path, os.path.basename(file_path))
    if copy:
        shutil.copy2(file_path, target)
    else:
        shutil.move(file_path, target)
    return target
