@echo off
cd /d "%~dp0"
title Sprite Sheet Tool v2

set "PYTHON=%~dp0runtime\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "SCRIPT=%~dp0sprite_sheet_gen_v2.py"

echo.
echo ========================================
echo   Sprite Sheet Generator v2 (Advanced)
echo ========================================
echo.

:INPUT_MODE
echo [0] Mode:
echo     1 = Normal (with padding/margin)
echo     2 = Unity  (perfect grid, no gap)
set MODE=
set /p MODE=Choose (Enter=1):
if "%MODE%"=="" set MODE=1
if not "%MODE%"=="1" if not "%MODE%"=="2" goto INPUT_MODE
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

:INPUT_CANVAS_W
echo [2] Canvas width in px (Enter=4096):
set CANVAS_W=
set /p CANVAS_W=Width:
if "%CANVAS_W%"=="" set CANVAS_W=4096
echo.

:INPUT_CANVAS_H
echo [3] Canvas height in px (Enter=4096):
set CANVAS_H=
set /p CANVAS_H=Height:
if "%CANVAS_H%"=="" set CANVAS_H=4096
echo.

if "%MODE%"=="2" goto UNITY_MODE

:: === Normal Mode ===
:INPUT_PADDING
echo [4] Gap between frames in px (Enter=2):
set PADDING=
set /p PADDING=Padding:
if "%PADDING%"=="" set PADDING=2
echo.

:INPUT_MARGIN
echo [5] Outer margin in px (Enter=2):
set MARGIN=
set /p MARGIN=Margin:
if "%MARGIN%"=="" set MARGIN=2
echo.

:INPUT_ROWS
echo [6] Rows (Enter=auto):
set ROWS=
set /p ROWS=Rows:
if "%ROWS%"=="" set ROWS=0
echo.

:INPUT_COLS
echo [7] Cols (Enter=auto):
set COLS=
set /p COLS=Cols:
if "%COLS%"=="" set COLS=0
echo.

echo ========================================
echo Generating...
echo ========================================
echo.

"%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --canvas %CANVAS_W% %CANVAS_H% --padding %PADDING% --margin %MARGIN% --rows %ROWS% --cols %COLS%
goto DONE

:: === Unity Mode ===
:UNITY_MODE
echo     [Unity Mode: padding=0, margin=0]
echo.

:INPUT_UROWS
echo [4] Rows (Enter=auto):
set ROWS=
set /p ROWS=Rows:
if "%ROWS%"=="" set ROWS=0
echo.

:INPUT_UCOLS
echo [5] Cols (Enter=auto):
set COLS=
set /p COLS=Cols:
if "%COLS%"=="" set COLS=0
echo.

echo ========================================
echo Generating (Unity Mode)...
echo ========================================
echo.

"%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --unity --canvas %CANVAS_W% %CANVAS_H% --rows %ROWS% --cols %COLS%

:DONE
echo.
echo Output folder: %SRC_DIR%\output
explorer "%SRC_DIR%\output"
echo.
pause
