@echo off
cd /d "%~dp0"
if not exist "..\Cecilia-Sweet.wav" (
  echo Place your own reference recording at ..\Cecilia-Sweet.wav first.
  pause
  exit /b 1
)
py -3.12 -m venv .sweet || goto fail
.sweet\Scripts\python.exe -m pip install --no-compile vieneu==3.9.1 av==19.1.0 faster-whisper==1.2.1 sounddevice || goto fail
set HF_HUB_DISABLE_XET=1
set HF_HUB_DISABLE_TELEMETRY=1
set HF_HUB_DOWNLOAD_TIMEOUT=120
.sweet\Scripts\python.exe -X utf8 -c "from vieneu import Vieneu; m=Vieneu(mode='v3turbo',backend='onnx',precision='int8'); m.add_voice('Cecilia Sweet','../Cecilia-Sweet.wav',denoise=False)" || goto fail
.sweet\Scripts\python.exe -X utf8 -c "import sweet_mic; sweet_mic.load()" || goto fail
echo Ready. Open Cecilia Studio.
pause
exit /b 0
:fail
echo Setup failed. Check the messages above.
pause
exit /b 1
