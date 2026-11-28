@echo off
setlocal
cd /d "%~dp0"
set "BANK_PREP_PY=python"
if exist ".venv\Scripts\python.exe" set "BANK_PREP_PY=%CD%\.venv\Scripts\python.exe"
"%BANK_PREP_PY%" -c "import streamlit, openpyxl" >nul 2>&1
if errorlevel 1 (
  echo Install Python dependencies first:
  echo python -m pip install -r requirements.txt
  pause
  exit /b 1
)
"%BANK_PREP_PY%" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8770 --server.headless false
if errorlevel 1 pause
