@echo off
setlocal
REM Claude Scheduler v2 build pipeline
REM   Sira: ikon uret -> PyInstaller (windowed) -> Inno Setup
REM   Onceden: pip install pyinstaller pystray pillow customtkinter
REM            winget install JRSoftware.InnoSetup

echo Bagimliliklar kontrol ediliyor...
pip install pyinstaller pystray pillow customtkinter pyautogui pygetwindow pyperclip

echo.
echo Ikon dosyasi olusturuluyor (assets/app.ico)...
python generate_icon.py
if %ERRORLEVEL% NEQ 0 (
    echo HATA: Ikon olusturulamadi.
    pause
    exit /b 1
)

echo.
echo PyInstaller ile exe olusturuluyor (windowed mode - cmd penceresi acilmaz)...
python -m PyInstaller --onefile --noconsole ^
  --name claude_scheduler ^
  --icon assets\app.ico ^
  --add-data "assets;assets" ^
  --hidden-import claude_tray ^
  --hidden-import claude_gui ^
  --hidden-import ui_automation ^
  --hidden-import single_instance ^
  --hidden-import i18n ^
  --hidden-import pystray ^
  --hidden-import pystray._win32 ^
  --hidden-import PIL ^
  --hidden-import PIL.Image ^
  --hidden-import PIL.ImageDraw ^
  --hidden-import customtkinter ^
  --hidden-import pyautogui ^
  --hidden-import pygetwindow ^
  --hidden-import pyperclip ^
  --hidden-import tkinter ^
  --hidden-import tkinter.ttk ^
  --hidden-import tkinter.messagebox ^
  --hidden-import tkinter.filedialog ^
  --collect-all customtkinter ^
  --collect-submodules pyautogui ^
  claude_scheduler.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo HATA: Exe olusturulamadi.
    pause
    exit /b 1
)

echo.
echo Standalone exe hazir: dist\claude_scheduler.exe

echo.
echo Inno Setup compiler aranyor...
set "ISCC="
for %%P in (
    "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    "C:\Program Files\Inno Setup 6\ISCC.exe"
) do if exist "%%~P" set "ISCC=%%~P"

if not defined ISCC (
    where iscc >nul 2>nul
    if not errorlevel 1 set "ISCC=iscc"
)

if not defined ISCC (
    echo.
    echo UYARI: Inno Setup bulunamadi. Installer atlandi.
    echo Yuklemek icin:
    echo   winget install JRSoftware.InnoSetup
    pause
    exit /b 0
)

echo Inno Setup compiler: %ISCC%
echo.
echo Installer derleniyor...
"%ISCC%" installer.iss
if %ERRORLEVEL% EQU 0 (
    echo.
    echo Basarili!
    echo   Standalone exe : dist\claude_scheduler.exe
    echo   Installer      : dist\ClaudeScheduler-Setup.exe
) else (
    echo.
    echo HATA: Installer olusturulamadi.
    exit /b 1
)
pause
