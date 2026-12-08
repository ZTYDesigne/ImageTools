@echo off
title Sprite Sheet Tool v7
set "PYTHON=%~dp0runtime\python\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "SCRIPT=%~dp0sprite_sheet_gen_v7.py"

echo.
echo ========================================
echo   Sprite Sheet Generator v7
echo   Exact Grid + Padding + Extrude
echo ========================================
echo.

:INPUT_PATH
echo [1] Input folder path (drag folder here):
set "SRC_DIR="
set /p "SRC_DIR=Path: "

for %%a in ("%SRC_DIR%") do set "SRC_DIR=%%~a"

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

:INPUT_NAME
echo [2] Output filename prefix (Enter=spritesheet):
set "NAME="
set /p "NAME=Name: "
if "%NAME%"=="" set "NAME=spritesheet"
echo     Prefix: %NAME%
echo.

:INPUT_PADDING
echo [3] Frame padding (px per side):
echo     Reserve transparent padding around each frame.
echo     Fixes white-edge / color-bleeding in Unity / HMI playback.
echo     Gap between adjacent frames = 2 x padding.
echo     Recommended: 4 or more (Enter=4).
set "PADDING="
set /p "PADDING=Padding [4]: "
if "%PADDING%"=="" set "PADDING=4"
echo     Padding: %PADDING% px per side
echo.

:INPUT_EXTRUDE
echo [4] Extrude edge pixels (px):
echo     Spread each frame's edge color outward into the padding.
echo     Fixes ASTC / compression edge fringing (jagged / white edges).
echo     Must be <= padding. Recommended: 4 for ASTC. 0 = off.
set "EXTRUDE="
set /p "EXTRUDE=Extrude [0]: "
if "%EXTRUDE%"=="" set "EXTRUDE=0"
echo     Extrude: %EXTRUDE% px
echo.

:INPUT_BLEED
echo [5] Color bleed (px) - extend edge color into transparent area:
echo     Fills each frame's transparent halo with its own edge color.
echo     Fixes BLACK/WHITE edge on ASTC (straight alpha). 0 = off.
echo     Recommended: 2. Fine/dense structure (twigs/hair) use 1-2.
set "BLEED="
set /p "BLEED=Bleed [2]: "
if "%BLEED%"=="" set "BLEED=2"
echo     Bleed: %BLEED% px
echo.

:INPUT_FRAMES
echo [6] Export single frames? (Y/N):
echo     Y = Also export each resized frame as PNG to a "frames_WxH" subfolder
echo     N = No (default)
set "EXPORT="
set "EXPFRAMES="
set /p "EXPFRAMES=Export frames (Enter=N): "
if /i "%EXPFRAMES%"=="Y" (
    set "EXPORT=--export-frames"
    echo     Export: YES
) else (
    set "EXPORT="
    echo     Export: NO
)
echo.

:INPUT_FORMAT
echo [7] Output format:
echo     P = PNG (default, keeps transparency)
echo     J = JPG (smaller file, no transparency)
set "FMT="
set /p "FMT=Choose (Enter=P=PNG): "
if /i "%FMT%"=="J" goto INPUT_JPG
if /i "%FMT%"=="JPG" goto INPUT_JPG
set "FMT=PNG"
set "FORMAT="
goto FMT_DONE

:INPUT_JPG
set "FMT=JPG"
set "QUAL="
set /p "QUAL=JPEG quality 1-100 (Enter=95): "
if "%QUAL%"=="" set "QUAL=95"
echo     Background: 0 = black   1 = white
set "BG="
set /p "BG=Choose (Enter=0=black): "
if "%BG%"=="1" (set "FORMAT=--format jpg --quality %QUAL% --bg 255 255 255") else (set "FORMAT=--format jpg --quality %QUAL% --bg 0 0 0")
goto FMT_DONE

:FMT_DONE
echo     Format: %FMT%
echo.

:INPUT_SIZE
echo [8] Canvas size:
echo     0 = ALL (16384 + 8192 + 4096 + 2048 + 1024 + 512 + 256)
echo     1 = 4096 x 4096
echo     2 = 2048 x 2048
echo     3 = 1024 x 1024
echo     4 = 512 x 512
echo     5 = 256 x 256
echo     6 = 8192 x 8192
echo     7 = 16384 x 16384
set "SZ="
set /p "SZ=Choose (Enter=0=ALL): "
if "%SZ%"=="" set "SZ=0"

if "%SZ%"=="0" goto ALL_SIZES
if "%SZ%"=="1" set "SIZE=4096"
if "%SZ%"=="2" set "SIZE=2048"
if "%SZ%"=="3" set "SIZE=1024"
if "%SZ%"=="4" set "SIZE=512"
if "%SZ%"=="5" set "SIZE=256"
if "%SZ%"=="6" set "SIZE=8192"
if "%SZ%"=="7" set "SIZE=16384"
if not defined SIZE goto INPUT_SIZE

echo     Canvas: %SIZE% x %SIZE%
echo.
echo ========================================
echo Generating...
echo ========================================
echo.

"%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --size %SIZE% --name %NAME% --padding %PADDING% --extrude %EXTRUDE% --bleed %BLEED% %EXPORT% %FORMAT%
goto DONE

:ALL_SIZES
echo     Canvas: ALL (16384 + 8192 + 4096 + 2048 + 1024 + 512 + 256)
echo.
echo ========================================
echo Generating all sizes...
echo ========================================
echo.

for %%s in (16384 8192 4096 2048 1024 512 256) do (
    echo.
    echo ---- Size: %%s ----
    "%PYTHON%" "%SCRIPT%" "%SRC_DIR%" --size %%s --name %NAME% --padding %PADDING% --extrude %EXTRUDE% --bleed %BLEED% %EXPORT% %FORMAT%
)

:DONE
echo.
echo ========================================
echo Done! Output folder:
echo %SRC_DIR%\%NAME%_output_v7
echo ========================================
explorer "%SRC_DIR%\%NAME%_output_v7"
echo.
pause
