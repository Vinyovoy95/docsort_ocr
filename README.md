# DocSort OCR – Fiscal Document Sorter

## Overview

DocSort OCR classifies and organises images of **Brazilian fiscal documents** with Tesseract OCR. It is meant for triage: quickly sorting large numbers of files such as receipts, payment proofs and invoices.

Each image is read with OCR and checked for fiscal terms in Portuguese. Fiscal documents are sent to a `receipts/` or `others/` folder; everything else is left where it is.

Since version 2.0 it has a **graphical window** and a **ready-to-use Windows program (.exe)**. The original flow still works.

> Classification is keyword-based and may also catch unrelated items (for example IDs that contain dates). Manual verification is recommended.

![Window](docs/screenshot.png)

## Features

- OCR text extraction with Tesseract (Portuguese language).
- Sorting:
  - texts with "comprovante", "recibo", "pagamento" or "transferência" go to **`receipts/`**;
  - other fiscal content (e.g. "nota fiscal", "CNPJ:", "Total:", "R$", "PIX", dates) goes to **`others/`**;
  - images without fiscal content stay in the source folder.
- Recognises common Brazilian date formats (`dd/mm/yyyy`, `dd-mm-yy`, `dd/mm`).
- Parallel processing of many images.
- Window with folder pickers, live progress, totals and a table with the result of every file.
- Files are **moved** by default, as in the original tool. A new option **copies** them instead and keeps the originals.

## Using the program (Windows)

1. Install **Tesseract OCR** with the Windows installer from [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki). During installation, open *Additional language data* and tick **Portuguese**. The program finds Tesseract in `C:\Program Files\Tesseract-OCR` automatically; the bottom-right corner of the window shows whether it and the Portuguese language were found.
2. Download or build `DocSortOCR.exe` (see [Building the .exe](#building-the-exe)) and double-click it.
3. **Folder with the images**: the folder with the `.png`, `.jpg`, `.jpeg`, `.tiff` or `.bmp` files (sub-folders are not read).
4. **Destination folder**: where `receipts/` and `others/` will be created.
5. Optionally tick **Copy the files instead of moving them**.
6. Click **Sort documents**. Use **Open destination folder** when it finishes.

> The `.exe` is a single file and does not need Python. Windows SmartScreen may warn the first time because the program is not digitally signed: click *More info → Run anyway*.

### Como usar (português)

1. Instale o Tesseract OCR pelo instalador da UB Mannheim (link acima) e marque o idioma **Portuguese** durante a instalação.
2. Dê dois cliques em `DocSortOCR.exe`.
3. Em **Folder with the images**, escolha a pasta com as imagens; em **Destination folder**, a pasta onde as pastas `receipts` (comprovantes e recibos) e `others` (outros documentos fiscais) serão criadas.
4. Se quiser manter os arquivos originais no lugar, marque **Copy the files instead of moving them**.
5. Clique em **Sort documents**. As imagens que não são documentos fiscais ficam na pasta de origem.

## Example folder structure

```
destination_folder/
├── receipts/
│   ├── comprovante1.jpg
│   └── recibo_loja.png
└── others/
    ├── nota_fiscal_eletronica.jpg
    └── cupom_loja.png
```

If a file with the same name already exists in the destination, the new one is saved as `name (1).ext` instead of failing.

## Running from the source code

Requires Python 3.10 or newer and Tesseract (see above).

```bash
git clone https://github.com/Vinyovoy95/docsort_ocr.git
cd docsort_ocr
python -m venv .venv
.venv\Scripts\activate
pip install -e .
```

- New window: `docsort-gui` (or `python -m docsort`)
- Original flow (two folder dialogs and a summary box): `python fiscal_ocr.py` (or `docsort`)

## Building the .exe

On Windows, from the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File build_exe.ps1
```

The script creates a `.venv`, installs the dependencies, runs the tests and calls PyInstaller. The result is `dist\DocSortOCR.exe` (about 80 MB). Tesseract itself is not bundled: it must be installed on the computer.

To check a build without clicking anything:

```powershell
dist\DocSortOCR.exe --smoke-test                                              # opens and closes the window
dist\DocSortOCR.exe --smoke-test --source C:\imgs --dest C:\sorted --copy     # also sorts (copying)
```

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests replace OCR with a fake, so they do not need Tesseract.

## Project structure (modular monolith)

```
src/docsort/
├── core/rules.py         # rules only: keywords, date pattern, categories
├── adapters/             # input and output
│   ├── ocr.py            #   Tesseract: locate the program, read images
│   └── files.py          #   list images, move/copy into category folders
├── services.py           # the sorting steps (parallel), shared by both interfaces
└── ui/
    ├── gui.py            # graphical window (CustomTkinter)
    ├── theme.py          # colours and shared widgets
    └── cli.py            # original flow with folder dialogs
```

Each layer only depends on the layers below it: `ui` → `services` → `adapters` → `core`.

## Changes in version 2.0

- Code reorganised into the package above; the keywords and the sorting rules are unchanged.
- New graphical window and Windows `.exe`.
- New option to copy instead of move.
- Tesseract is found automatically in its usual install folders.
- Fixed: images with accented characters in their path (e.g. `São Paulo`) could not be opened and were silently skipped.
- Fixed: one unreadable file (or a missing Tesseract) stopped the whole batch; errors are now shown per file.
- Fixed: a file with the same name already in the destination made the run fail; it is now saved with a number.
- The README referred to `fiscal_sorter.py`; the script is `fiscal_ocr.py`.

## Limitations

- Optimised for Brazilian fiscal documents.
- Keyword-only logic may classify unrelated documents.

## Future improvements

- More robust classification logic.
- PDF support and integration with [pdf_anomaly_detector](https://github.com/Vinyovoy95/pdf_anomaly_detector).

## License

MIT License – use freely with attribution.
