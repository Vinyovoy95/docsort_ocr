"""Business rules: what makes an image a fiscal document, and its category.

Kept exactly as in the original ``fiscal_ocr.py``. The OCR text given to
these functions is already in lower case.
"""

from __future__ import annotations

import re

# Simplified list of fiscal keywords (in Portuguese - BR)
FISCAL_KEYWORDS = [
    "R$", "$", "NF", "Data:", "Hora:", "CPF:", "CNPJ:", "Nº", "Valor:", "Total:",
    "Desconto:", "Forma de Pagamento:", "PIX", "Cartão", "Dinheiro",
    "Nota Fiscal", "Recibo", "Comprovante", "Transação:", "Autenticação:",
    "Código:", "Chave de Acesso:",
]

# Keywords for category-specific grouping
RECEIPT_KEYWORDS = ["comprovante", "recibo", "pagamento", "transferência"]

# Dates such as 31/12/2024, 31-12-24 or 31/12
DATE_PATTERN = re.compile(r"\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b")

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tiff", ".bmp")

RECEIPTS = "receipts"
OTHERS = "others"
CATEGORIES = (RECEIPTS, OTHERS)


def contains_fiscal_elements(text: str) -> bool:
    """True if the text has a fiscal keyword or a date."""
    return any(word.lower() in text for word in FISCAL_KEYWORDS) or bool(DATE_PATTERN.search(text))


def get_category(text: str) -> str:
    if any(word in text for word in RECEIPT_KEYWORDS):
        return RECEIPTS
    return OTHERS


def classify(text: str) -> str | None:
    """Category folder for a document, or None if it is not fiscal."""
    return get_category(text) if contains_fiscal_elements(text) else None


def is_image(file_name: str) -> bool:
    return file_name.lower().endswith(IMAGE_EXTENSIONS)
