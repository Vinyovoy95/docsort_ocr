# Builds dist\DocSortOCR.exe (a single file, no console window).
# Run from the repository folder:  powershell -ExecutionPolicy Bypass -File build_exe.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (-not (Test-Path ".venv")) { python -m venv .venv }
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed `
    --name DocSortOCR `
    --paths src `
    --collect-data customtkinter `
    packaging\app_entry.py
Write-Host "Done: dist\DocSortOCR.exe"
