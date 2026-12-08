@echo off
cd /d "%~dp0"
title Sprite Sheet Tool v3

set "PYTHON=%~dp0runtime\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "SCRIPT=%~dp0sprite_sheet_gen_v3.py"

echo.
echo ========================================
echo   Sprite Sheet Generator v3
echo   Multi-Size + Filename Info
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

:INPUT_SIZE
echo [2] Canvas size:
echo     1 = 4096 x 4096
echo     2 = 2048 x 2048
echo     3 = 1024 x 1024
echo     4 = 512 x 512
echo     5 = 256 x 256
set SZ=
set /p SZ=Choose (Enter=1):
if "%SZ%"=="" set SZ=1
if "%SZ%"=="1" set SIZE=4096
if "%SZ%"=="2" set SIZE=2048
if "%SZ%"=="3" set SIZE=1024
if "%SZ%"=="4" set SIZE=512
if "%SZ%"=="5" set SIZE=256
if not defined SIZE goto INPUT_SIZE
echo     Canvas: %SIZE% x %SIZE%
echo.

:INPUT_ROWS
echo [3] Rows (Enter=auto):
set ROWS=
set /p ROWS=Rows:
if "%ROWS%"=="" set ROWS=0
echo.

:INPUT_COLS
echo [4] Cols (Enter=auto):
set COLS=
set /p COLS=Cols:
if "%COLS%"=="" set COLS=0
echo.

echo ========================================
echo Generating...
echo ========================================
echo.

"%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --size %SIZE% --rows %ROWS% --cols %COLS%

echo.
echo Output folder: %SRC_DIR%\output
explorer "%SRC_DIR%\output"
echo.
pause
