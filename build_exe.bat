@echo off
setlocal
py -3 -m pip install -r requirements.txt
if errorlevel 1 exit /b %errorlevel%
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --collect-all tkinterdnd2 --name ConversorX app.py
if errorlevel 1 exit /b %errorlevel%
echo Executavel criado em dist\ConversorX.exe
