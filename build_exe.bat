@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --onefile --windowed --name AudioStudio --collect-all miniaudio --collect-all lameenc --collect-all soundfile --collect-all _soundfile_data src/main.py
