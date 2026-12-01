@echo off
rem Double-click this file to start OfferteMotor and open the dashboard.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo First start: setting up, this takes a minute...
    python -m venv .venv || goto :error
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
)
if not exist ".env" copy ".env.example" ".env" >nul
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
".venv\Scripts\python.exe" -m offertemotor app
pause
exit /b

:error
echo Something went wrong during setup. Take a screenshot of this window.
pause
