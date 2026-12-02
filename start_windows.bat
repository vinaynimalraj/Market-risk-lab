@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto checkdeps
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 -m venv .venv
if errorlevel 1 goto failed
goto install
:usepython
python -m venv .venv
if errorlevel 1 goto failed
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
goto run
:checkdeps
".venv\Scripts\python.exe" -c "import numpy, pandas, scipy" >nul 2>nul
if errorlevel 1 goto install
:run
".venv\Scripts\python.exe" app.py
if errorlevel 1 goto failed
goto end
:failed
echo.
echo Setup or startup failed. Read the message above.
echo You need Python 3.10 or newer. See START_HERE.md for manual instructions.
pause
:end
endlocal
