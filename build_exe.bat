@echo off
REM PyFinder Build Script
REM Builds a single executable using PyInstaller

set PROJECT_DIR=%~dp0
cd /d "%PROJECT_DIR%"

echo.
echo ========================================
echo  Building PyFinder Executable
echo ========================================
echo.

REM Clean previous builds
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist *.spec del /q *.spec

echo [1/3] Installing dependencies...
REM pip install -r requirements.txt --quiet

echo.
echo [2/3] Building with PyInstaller...
pyinstaller ^
    --onefile ^
    --noconsole ^
    --icon=resources/finder_256x256.ico ^
    --add-data "resources/finder_256x256.ico;resources" ^
    --add-data "resources/contacts.json.enc;resources" ^
    --name PeopleFinder ^
    --hidden-import=win32com ^
    --hidden-import=win32com.client ^
    --hidden-import=pythoncom ^
    --exclude-module=tzdata ^
    --exclude-module=tkinter ^
    --exclude-module=unittest ^
    --exclude-module=matplotlib ^
    --exclude-module=scipy ^
    main.py

echo.
echo [3/3] Build complete!
echo.

if exist "dist\PeopleFinder.exe" (
    echo SUCCESS: Executable created at dist\PeopleFinder.exe
    echo.
    echo File size:
    for %%F in (dist\PeopleFinder.exe) do echo %%~zF bytes (%%~zF / 1024 / 1024 MB)
) else (
    echo ERROR: Build failed - executable not found
    exit /b 1
)

echo.
echo ========================================
pause