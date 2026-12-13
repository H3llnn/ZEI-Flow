@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\python.exe" (
    "%~dp0.venv\Scripts\python.exe" "%~dp0zeiflow_onboarding.py"
) else (
    python "%~dp0zeiflow_onboarding.py"
)
set "ZEIFLOW_SETUP_EXIT=%ERRORLEVEL%"
if not "%ZEIFLOW_SETUP_EXIT%"=="0" pause
exit /b %ZEIFLOW_SETUP_EXIT%
