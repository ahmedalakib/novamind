@echo off
title NovaMind - Your Personal AI. Your Private Intelligence.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [NovaMind] Virtual environment not found. Run:
    echo   python -m venv .venv
    echo   .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m myai.main
