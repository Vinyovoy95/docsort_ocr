"""Old entry point, kept so ``python fiscal_ocr.py`` still works.

The code now lives in the ``src/docsort`` package. This runs the original
flow (two folder dialogs and a summary). Use ``python -m docsort`` (or the
.exe) for the new window.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from docsort.ui.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
