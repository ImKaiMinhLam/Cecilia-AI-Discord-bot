@echo off
cd /d "%~dp0Discord"
py -3.12 -m venv .venv || goto fail
call .venv\Scripts\activate.bat || goto fail
python -m pip install pywin32 "py-cord[voice]==2.8.1" yt-dlp ytmusicapi==1.12.5 pystray piper-tts==1.9.2 numpy av==19.1.0 faster-whisper==1.2.1 sounddevice pillow beautifulsoup4 certifi || goto fail
python -m piper.download_voices vi_VN-vais1000-medium || goto fail
python -m piper.download_voices vi_VN-vivos-x_low || goto fail
python -c "from faster_whisper import WhisperModel; WhisperModel('small',device='cpu',compute_type='int8')" || goto fail
call npm ci || goto fail
if not exist Music mkdir Music
ollama pull qwen3.5:4b || goto fail
call ..\Cecilia-Studio.cmd
exit /b 0
:fail
pause
exit /b 1
