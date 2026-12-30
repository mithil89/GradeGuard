@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe (
  py -m venv venv || python -m venv venv
)
venv\Scripts\python.exe -m pip install -r requirements.txt || goto :fail
start "" cmd /c "timeout /t 3 >nul & start http://127.0.0.1:5000"
venv\Scripts\python.exe app.py
:fail
pause
