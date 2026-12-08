@echo off
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title Image Merger
setlocal enabledelayedexpansion

echo.
echo   ========================================
echo         Image Merger / Image Merger
echo   ========================================
echo.
echo   Supported: JPG / PNG / BMP / WEBP / GIF
echo.

if not "%~1"=="" (
    set "Src=%~1"
    goto :check
)

:ask
set "Src="
set /p Src="  Folder path (or drag folder here): "
set "Src=!Src:"=!"
if "!Src!"=="" goto :ask

:check
if "!Src:~-1!"=="\" set "Src=!Src:~0,-1!"
if exist "!Src!" goto :menu
echo   [ERROR] Path not found: !Src!
echo.
goto :ask

:menu
echo.
echo   ---- Layout ----
echo   [1] Auto grid (recommended)
echo   [2] Vertical stack (1 column)
echo   [3] Custom columns
echo   [4] Custom rows
echo   [5] Custom columns AND rows
echo.
set "Choice="
set /p Choice="  Choose [1-5] (Enter=1): "
if "!Choice!"=="" set Choice=1

set "LayoutOpt="
if "!Choice!"=="2" set "LayoutOpt=-Vertical"
if "!Choice!"=="3" (
    set /p Cols="    Columns: "
    set "LayoutOpt=-Columns !Cols!"
)
if "!Choice!"=="4" (
    set /p Rows="    Rows: "
    set "LayoutOpt=-Rows !Rows!"
)
if "!Choice!"=="5" (
    set /p Cols="    Columns: "
    set /p Rows="    Rows: "
    set "LayoutOpt=-Columns !Cols! -Rows !Rows!"
)

echo.
echo   ---- Advanced Settings ----
set /p Adv="  Customize quality/size/title? [y/N]: "
if /i not "!Adv!"=="y" goto :run

echo.
echo   ---- Image Quality (1-100) ----
set "Qual="
set /p Qual="  Quality [92]: "
if "!Qual!"=="" set Qual=92

echo.
echo   ---- Output Size (0 = no limit) ----
set "MW="
set /p MW="  Max width [0]: "
if "!MW!"=="" set MW=0
set "MH="
set /p MH="  Max height [0]: "
if "!MH!"=="" set MH=0

echo.
echo   ---- Title ----
set "TitleText="
set /p TitleText="  Title text (leave empty to skip): "

set "TSize=48"
set "TColor=#000000"
set "TBg=#FFFFFF"
if not "!TitleText!"=="" (
    set /p TSize="  Title font size [48]: "
    if "!TSize!"=="" set TSize=48

    echo.
    echo   ---- Title Text Color ----
    call :pickcolor
    set "TColor=!PickedColor!"

    echo.
    echo   ---- Title Background Color ----
    call :pickcolor
    set "TBg=!PickedColor!"
)

echo.
echo   ---- Summary ----
echo   Folder:    !Src!
echo   Layout:    !LayoutOpt!
echo   Quality:   !Qual!
echo   Max size:  !MW! x !MH!
if not "!TitleText!"=="" echo   Title:     "!TitleText!" (!TSize!px)

echo.
set /p Confirm="  Proceed? [Y/n]: "
if /i "!Confirm!"=="n" goto :menu

:run
if "!Qual!"=="" set Qual=92
if "!MW!"=="" set MW=0
if "!MH!"=="" set MH=0

echo.
echo   Processing, please wait...

set "PS1=%~dp0Merge-Images.ps1"
if not exist "!PS1!" (
    echo   [ERROR] Merge-Images.ps1 not found!
    echo   It should be in: %~dp0
    pause
    exit /b 1
)

:: Write params to temp file (one per line) to avoid CMD command-line quoting issues
set "PF=%TEMP%\img_merger_params.txt"
(echo !Src!) > "!PF!"
(echo !LayoutOpt!) >> "!PF!"
(echo !Qual!) >> "!PF!"
(echo !MW!) >> "!PF!"
(echo !MH!) >> "!PF!"
(echo !TitleText!) >> "!PF!"
(echo !TSize!) >> "!PF!"
(echo !TColor!) >> "!PF!"
(echo !TBg!) >> "!PF!"

powershell -ExecutionPolicy Bypass -File "!PS1!" -ParamFile "!PF!"

if errorlevel 1 (
    echo.
    echo   [ERROR] Merge failed.
)
del "!PF!" 2>nul

echo.
echo   Press any key to exit...
pause >nul
exit /b 0

:: ===== Color Picker =====
:pickcolor
echo   [1] Black     [2] Gold      [3] White
echo   [4] Red       [5] Blue      [6] Custom
echo.
set "ColorChoice="
set /p ColorChoice="  Pick color [1-6]: "
if "!ColorChoice!"=="1" set "PickedColor=#000000" & goto :eof
if "!ColorChoice!"=="2" set "PickedColor=#FFD700" & goto :eof
if "!ColorChoice!"=="3" set "PickedColor=#FFFFFF" & goto :eof
if "!ColorChoice!"=="4" set "PickedColor=#FF3333" & goto :eof
if "!ColorChoice!"=="5" set "PickedColor=#3399FF" & goto :eof
if "!ColorChoice!"=="6" (
    set /p PickedColor="  Enter hex color (e.g. #00FF00): "
    goto :eof
)
echo   Invalid choice, using Black.
set "PickedColor=#000000"
goto :eof
