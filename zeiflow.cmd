@echo off
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0zeiflow_launcher.py" %*
) else (
    python "%~dp0zeiflow_launcher.py" %*
)
if errorlevel 1 pause
