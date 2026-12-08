@echo off
cd /d "%~dp0"
title Sprite Sheet Tool v5

set "PYTHON=%~dp0runtime\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "SCRIPT=%~dp0sprite_sheet_gen_v5.py"

echo.
echo ========================================
echo   Sprite Sheet Generator v5
echo   Multi-Sheet + Multi-Size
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
echo     0 = ALL (4096+2048+1024+512+256)
echo     1 = 4096 x 4096
echo     2 = 2048 x 2048
echo     3 = 1024 x 1024
echo     4 = 512 x 512
echo     5 = 256 x 256
set SZ=
set /p SZ=Choose (Enter=0=ALL):
if "%SZ%"=="" set SZ=0
echo.

:INPUT_SHEETS
echo [3] Number of sheets:
echo     0 = Auto (min sheets at original res)
echo     1 = All in 1 sheet
echo     2 = Split into 2 sheets
echo     ... any number
set SHEETS=
set /p SHEETS=Sheets (Enter=1):
if "%SHEETS%"=="" set SHEETS=1
echo     Sheets: %SHEETS%
echo.

:INPUT_NAME
echo [4] Output filename prefix (Enter=spritesheet):
set NAME=
set /p NAME=Name:
if "%NAME%"=="" set NAME=spritesheet
echo     Prefix: %NAME%
echo.

:: Build command
set CMD="%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --sheets %SHEETS% --name "%NAME%"

if "%SZ%"=="0" (
    set CMD=%CMD% --all-sizes
) else (
    if "%SZ%"=="1" set CMD=%CMD% --size 4096
    if "%SZ%"=="2" set CMD=%CMD% --size 2048
    if "%SZ%"=="3" set CMD=%CMD% --size 1024
    if "%SZ%"=="4" set CMD=%CMD% --size 512
    if "%SZ%"=="5" set CMD=%CMD% --size 256
)

echo ========================================
echo Generating...
echo ========================================
echo.

%CMD%

echo.
echo ========================================
echo Done! Output folder:
echo %SRC_DIR%\output_v5
echo ========================================
explorer "%SRC_DIR%\output_v5"
echo.
pause
