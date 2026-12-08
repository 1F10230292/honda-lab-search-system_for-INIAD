@echo off
rem Starts the thesis search server. Keep this file ASCII only
rem (Japanese text in a .bat can break depending on the console code page).
rem The Japanese guidance is printed by backend\serve.py.
setlocal
cd /d "%~dp0backend"
chcp 65001 >nul
title Thesis Search (shared on LAN)
set PYTHONIOENCODING=utf-8
if not exist ".venv\Scripts\python.exe" (
  echo Python environment not found: backend\.venv
  echo See README.md, section 1.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" serve.py --shared
echo.
pause
