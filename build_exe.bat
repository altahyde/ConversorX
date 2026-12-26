@echo off
setlocal
py -3 -m pip install -r requirements.txt
if errorlevel 1 exit /b %errorlevel%
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --icon assets\conversorx.ico --add-data "assets;assets" --collect-all tkinterdnd2 --collect-all ttkbootstrap --name ConversorX app.py
if errorlevel 1 exit /b %errorlevel%
echo Executavel criado em dist\ConversorX.exe
