"""Tesseract OCR: finding the program and reading text from image files."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import cv2
import numpy as np
import pytesseract

LANGUAGE = "por"


def find_tesseract() -> str | None:
    """Path to tesseract.exe, or None if it is not installed."""
    candidates = [os.environ.get("TESSERACT_CMD"), shutil.which("tesseract")]
    for base in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                 os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs")):
        if base:
            candidates.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def configure_tesseract(path: str | None = None) -> str | None:
    """Point pytesseract at Tesseract (original default: 'tesseract' in PATH)."""
    path = path or find_tesseract()
    pytesseract.pytesseract.tesseract_cmd = path or "tesseract"
    return path


def has_language(language: str = LANGUAGE) -> bool:
    try:
        return language in pytesseract.get_languages(config="")
    except Exception:
        return False


def read_image(image_path: str):
    """Load an image; works with accented characters in Windows paths."""
    data = np.fromfile(image_path, dtype=np.uint8)
    if data.size == 0:
        return None
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def perform_ocr(image_path: str) -> str:
    """Text found in the image, in lower case ('' if it cannot be opened)."""
    image = read_image(image_path)
    if image is None:
        return ""
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    text = pytesseract.image_to_string(gray, lang=LANGUAGE)
    return text.lower()  # Normalize to lowercase
