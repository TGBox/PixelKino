@echo off
REM Baut dist\PixelKino.exe (eine einzelne Datei) und legt client_secret.json daneben.
cd /d "%~dp0"
python -m pip install -r requirements.txt pyinstaller || goto :error
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PixelKino ^
  --icon assets\PixelKino.ico --add-data "assets\PixelKino.ico;assets" PixelKino.pyw || goto :error
if exist client_secret.json copy /Y client_secret.json dist\ >nul
echo.
echo Fertig: dist\PixelKino.exe
goto :eof
:error
echo Build fehlgeschlagen.
exit /b 1
