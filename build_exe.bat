@echo off
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --version-file version_info.txt --onefile --windowed --name AudioStudio --icon pics/audio_studio.ico --add-data "pics;pics" --add-data "USER_GUIDE.md;." --add-data "LICENSE;." --collect-all miniaudio --collect-all lameenc --collect-all soundfile --collect-all _soundfile_data src/main.py

if errorlevel 1 exit /b 1
python -m pip freeze > dist\build-dependencies.txt
if errorlevel 1 exit /b 1
