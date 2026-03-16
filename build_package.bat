@echo off
setlocal EnableExtensions

set "PY=py -3.8"

%PY% -V >nul 2>nul
if errorlevel 1 (
  echo Python 3.8 not found.
  echo Please install Python 3.8 x64 and ensure "py -3.8" works, then rerun this script.
  exit /b 1
)

echo Cleaning previous build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__
if exist *.spec del /q *.spec

echo Installing PyInstaller (Windows 7 compatible)...
%PY% -m pip install --upgrade pip
%PY% -m pip install "pyinstaller==4.10"

echo Running PyInstaller...
%PY% -m PyInstaller --noconfirm --clean --onefile --windowed --name Pomodoro --add-data "pomodoro_tasks.json;." pomodoro.py

if errorlevel 1 (
    echo Build failed!
    exit /b 1
)

echo Build finished. executable is in dist folder.
endlocal
