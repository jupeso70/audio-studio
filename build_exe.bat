@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --onefile --windowed --name AudioStudio --icon pics/audio_studio.ico --add-data "pics;pics" --add-data "USER_GUIDE.md;." --add-data "LICENSE;." --collect-all miniaudio --collect-all lameenc --collect-all soundfile --collect-all _soundfile_data src/main.py
