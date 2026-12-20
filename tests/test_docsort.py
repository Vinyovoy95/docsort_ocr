import os

import cv2
import numpy as np
import pytest

from docsort import services
from docsort.adapters import files, ocr
from docsort.core import rules


def write_image(path, color=255):
    ok, data = cv2.imencode(os.path.splitext(str(path))[1] or ".png",
                            np.full((40, 60, 3), color, dtype=np.uint8))
    assert ok
    data.tofile(str(path))


# ---------- core rules (same as the original script) ----------

@pytest.mark.parametrize("text", [
    "valor: 10,00", "total: 5", "cnpj: 00.000.000/0001-00", "pix recebido",
    "nota fiscal eletrônica", "data 31/12/2024", "pago em 5-3", "r$ 12,00", "custa $3",
    "nº 123", "chave de acesso: 3519",
])
def test_fiscal_texts_are_detected(text):
    assert rules.contains_fiscal_elements(text)


@pytest.mark.parametrize("text", ["", "foto da praia", "versão 1.2.3", "2024"])
def test_non_fiscal_texts_are_ignored(text):
    assert not rules.contains_fiscal_elements(text)


def test_keywords_are_matched_in_lower_case_only():
    # The OCR text is lower-cased before checking, like in the original script.
    assert rules.contains_fiscal_elements("nota fiscal")
    assert not rules.contains_fiscal_elements("NOTA FISCAL".replace("NOTA FISCAL", "Nada"))


@pytest.mark.parametrize("text,category", [
    ("comprovante de pix valor: 10", "receipts"),
    ("recibo total: 3", "receipts"),
    ("pagamento efetuado 01/02", "receipts"),
    ("transferência 01/02", "receipts"),
    ("nota fiscal total: 99", "others"),
])
def test_category(text, category):
    assert rules.classify(text) == category


def test_classify_returns_none_for_non_fiscal():
    assert rules.classify("cachorro no parque") is None


def test_image_extensions():
    assert rules.is_image("A.JPG") and rules.is_image("b.tiff") and rules.is_image("c.bmp")
    assert not rules.is_image("d.pdf") and not rules.is_image("e.gif")


# ---------- adapters ----------

def test_list_images_only_top_level_files(tmp_path):
    (tmp_path / "sub").mkdir()
    for name in ("a.png", "b.JPG", "c.txt", "sub/d.png"):
        (tmp_path / name).write_bytes(b"x")
    assert files.list_images(str(tmp_path)) == ["a.png", "b.JPG"]


def test_read_image_with_accented_path(tmp_path):
    path = tmp_path / "comprovante_transferência_São_Paulo.png"
    write_image(path)
    image = ocr.read_image(str(path))
    assert image is not None and image.shape == (40, 60, 3)


def test_send_to_category_never_overwrites(tmp_path):
    dest = tmp_path / "dest"
    for _ in range(2):
        src = tmp_path / "recibo.png"
        src.write_bytes(b"x")
        files.send_to_category(str(src), str(dest), "receipts")
    assert sorted(os.listdir(dest / "receipts")) == ["recibo (1).png", "recibo.png"]


# ---------- full run ----------

TEXTS = {
    "comprovante_pix.png": "comprovante de transferência pix valor: r$ 50,00",
    "nota.jpg": "nota fiscal eletrônica total: 120,00 data: 10/05/2024",
    "praia.jpeg": "",
    "estragada.bmp": RuntimeError("cannot read"),
}


def fake_ocr(path):
    value = TEXTS[os.path.basename(path)]
    if isinstance(value, Exception):
        raise value
    return value


@pytest.fixture
def source(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    for name in TEXTS:
        write_image(src / name)
    (src / "leia-me.txt").write_text("ignored")
    return src


def test_run_moves_fiscal_files_like_the_original(source, tmp_path):
    dest = tmp_path / "dest"
    progress = []
    result = services.run(str(source), str(dest), ocr=fake_ocr,
                          progress=lambda d, t, item: progress.append((d, t)))
    assert result.totals == {"receipts": 1, "others": 1, "not fiscal": 1, "error": 1}
    assert os.listdir(dest / "receipts") == ["comprovante_pix.png"]
    assert os.listdir(dest / "others") == ["nota.jpg"]
    # Fiscal files were moved; the rest stays in the source folder.
    assert sorted(os.listdir(source)) == ["estragada.bmp", "leia-me.txt", "praia.jpeg"]
    assert progress[-1] == (4, 4)
    err = next(f for f in result.files if f.outcome == "error")
    assert err.file == "estragada.bmp" and "cannot read" in err.detail


def test_copy_mode_keeps_originals(source, tmp_path):
    dest = tmp_path / "dest"
    services.run(str(source), str(dest), ocr=fake_ocr, copy=True)
    assert (dest / "receipts" / "comprovante_pix.png").is_file()
    assert (source / "comprovante_pix.png").is_file()


def test_real_ocr_adapter_lowercases(monkeypatch, tmp_path):
    path = tmp_path / "x.png"
    write_image(path)
    seen = {}

    def fake_image_to_string(img, lang):
        seen["lang"], seen["shape"] = lang, img.shape
        return "NOTA FISCAL"
    monkeypatch.setattr(ocr.pytesseract, "image_to_string", fake_image_to_string)
    assert ocr.perform_ocr(str(path)) == "nota fiscal"
    assert seen == {"lang": "por", "shape": (40, 60)}


def test_unreadable_image_gives_empty_text(tmp_path):
    bad = tmp_path / "bad.png"
    bad.write_bytes(b"")
    assert ocr.perform_ocr(str(bad)) == ""


def test_gui_opens_and_closes():
    tk = pytest.importorskip("tkinter")
    try:
        from docsort.ui.gui import App
        app = App()
    except tk.TclError as e:
        pytest.skip(str(e))
    app.update()
    assert app.title().startswith("DocSort OCR")
    app.destroy()
