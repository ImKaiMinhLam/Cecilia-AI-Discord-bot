@echo off
cd /d "%~dp0"
setlocal
set CECILIA_PYTHON_VOICE=1
start "" ".venv\Scripts\pythonw.exe" "launcher.pyw"
