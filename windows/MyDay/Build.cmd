@echo off
cd /d "%~dp0"
python -m pip install certifi pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name MyDay --distpath .. app.py
