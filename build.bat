@echo off
REM Baut dist\PixelKino.exe als einzelne Datei, client_secret.json ist eingebettet.
cd /d "%~dp0"
if not exist client_secret.json (echo client_secret.json fehlt im Projektordner. & exit /b 1)
python -m pip install -r requirements.txt pyinstaller || goto :error
python -m PyInstaller --noconfirm --clean --onefile --windowed --name PixelKino ^
  --icon assets\PixelKino.ico --add-data "assets\PixelKino.ico;assets" --add-data "client_secret.json;." PixelKino.pyw || goto :error
echo.
echo Fertig: dist\PixelKino.exe
goto :eof
:error
echo Build fehlgeschlagen.
exit /b 1
