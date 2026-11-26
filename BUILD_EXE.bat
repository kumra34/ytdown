@echo off
title YtDown - EXE Builder
cd /d "%~dp0"
echo [1/3] Python paketleri kuruluyor...
py -3 -m pip install --upgrade pip
if errorlevel 1 goto error
py -3 -m pip install PySide6 yt-dlp pyinstaller
if errorlevel 1 goto error
echo [2/3] Eski derleme dosyalari temizleniyor...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist YtDown.spec del YtDown.spec
echo [3/3] Windows EXE olusturuluyor...
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name YtDown main.py
if errorlevel 1 goto error
echo.
echo TAMAMLANDI: dist\YtDown.exe
pause
exit /b 0
:error
echo.
echo Bir hata olustu. Python kurulumunu ve internet baglantisini kontrol edin.
pause
exit /b 1
