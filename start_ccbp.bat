@echo off
setlocal
set "APPDIR=C:\Users\BGMCOM\.zcode\workspace\default\bank_exam_prep"
set "URL=http://localhost:8770"
set "PY=C:\veighna_studio\python.exe"
if not exist "%PY%" set "PY=python"
set "CURL=%SystemRoot%\System32\curl.exe"
set "WAIT=%SystemRoot%\System32\timeout.exe"

cd /d "%APPDIR%"

rem already running? just open the browser
"%CURL%" -s -o nul -m 2 "%URL%"
if %errorlevel%==0 goto open

rem start server in a minimized window
start "ccbp-streamlit" /min cmd /c ""%PY%" -m streamlit run app.py --server.port 8770 --server.headless true"

set /a tries=0
:wait
"%WAIT%" /t 2 /nobreak >nul
"%CURL%" -s -o nul -m 2 "%URL%"
if %errorlevel%==0 goto open
set /a tries+=1
if %tries% lss 15 goto wait

echo Server did not start. Check the minimized "ccbp-streamlit" window for errors.
pause
exit /b 1

:open
start "" "%URL%"
exit /b 0
