@echo off
cd /d "%~dp0"
title Sprite Sheet Tool

set "PYTHON=%~dp0runtime\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "SCRIPT=%~dp0sprite_sheet_gen.py"

echo.
echo ========================================
echo   Sprite Sheet Generator v1 (Simple)
echo ========================================
echo.

:INPUT_PATH
echo [1] Input folder path (drag folder here):
set SRC_DIR=
set /p SRC_DIR=Path:

for %%a in ("%SRC_DIR%") do set SRC_DIR=%%~a

if not defined SRC_DIR (
    echo Path cannot be empty!
    goto INPUT_PATH
)
if not exist "%SRC_DIR%" (
    echo Directory not found!
    goto INPUT_PATH
)
echo     OK: %SRC_DIR%
echo.

:INPUT_ROWS
echo [2] Rows (Enter=auto):
set ROWS=
set /p ROWS=Rows:
if "%ROWS%"=="" set ROWS=0
echo.

:INPUT_COLS
echo [3] Cols (Enter=auto):
set COLS=
set /p COLS=Cols:
if "%COLS%"=="" set COLS=0
echo.

:INPUT_MAXW
echo [4] Max width in px (Enter=4096, 0=no limit):
set MAXW=
set /p MAXW=MaxWidth:
if "%MAXW%"=="" set MAXW=4096
echo.

:INPUT_MAXH
echo [5] Max height in px (Enter=4096, 0=no limit):
set MAXH=
set /p MAXH=MaxHeight:
if "%MAXH%"=="" set MAXH=4096
echo.

:INPUT_PADDING
echo [6] Gap between frames in px (Enter=0):
set PADDING=
set /p PADDING=Padding:
if "%PADDING%"=="" set PADDING=0
echo.

echo ========================================
echo Generating...
echo ========================================
echo.

if "%MAXW%"=="0" if "%MAXH%"=="0" (
    "%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --rows %ROWS% --cols %COLS% --padding %PADDING% --no-scale
    goto DONE
)
if "%MAXW%"=="0" set MAXW=99999
if "%MAXH%"=="0" set MAXH=99999
"%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --rows %ROWS% --cols %COLS% --padding %PADDING% --max-width %MAXW% --max-height %MAXH%

:DONE
echo.
echo Output: combined.png (in your input folder)
explorer "%SRC_DIR%"
echo.
pause
