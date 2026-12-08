# Image Merger Tool - v3
param(
    [string]$Folder = "",
    [int]$Columns = 0,
    [int]$Rows = 0,
    [string]$Output = "",
    [ValidateSet("jpg","png","bmp")][string]$Format = "jpg",
    [int]$Quality = 92,
    [int]$MaxWidth = 0,
    [int]$MaxHeight = 0,
    [string]$Title = "",
    [int]$TitleSize = 48,
    [string]$TitleColor = "#000000",
    [string]$TitleBg = "#FFFFFF",
    [string]$TitleFont = "Microsoft YaHei",
    [switch]$Vertical,
    [switch]$NoTitle,
    [string]$ParamFile = ""
)

$Host.UI.RawUI.WindowTitle = "Image Merger"

# ========== Load params from file if provided ==========
if ($ParamFile -and (Test-Path $ParamFile)) {
    Write-Host "  Loading params from: $ParamFile" -ForegroundColor DarkGray
    $lines = Get-Content $ParamFile -Encoding UTF8
    if ($lines.Count -ge 1 -and $lines[0]) { $Folder = $lines[0] }
    if ($lines.Count -ge 2 -and $lines[1]) {
        $lo = $lines[1]
        if ($lo -eq "-Vertical") { $Vertical = $true }
        elseif ($lo -match '-Columns\s+(\d+)') { $Columns = [int]$Matches[1] }
        if ($lo -match '-Rows\s+(\d+)') { $Rows = [int]$Matches[1] }
    }
    if ($lines.Count -ge 3 -and $lines[2]) { $Quality = [int]$lines[2] }
    if ($lines.Count -ge 4 -and $lines[3]) { $MaxWidth = [int]$lines[3] }
    if ($lines.Count -ge 5 -and $lines[4]) { $MaxHeight = [int]$lines[4] }
    if ($lines.Count -ge 6 -and $lines[5]) { $Title = $lines[5] }
    if ($lines.Count -ge 7 -and $lines[6]) { $TitleSize = [int]$lines[6] }
    if ($lines.Count -ge 8 -and $lines[7]) { $TitleColor = $lines[7] }
    if ($lines.Count -ge 9 -and $lines[8]) { $TitleBg = $lines[8] }
}

# ========== Validate Params ==========
if ($Quality -lt 1 -or $Quality -gt 100) {
    Write-Host "ERROR: Quality must be 1-100, got: $Quality" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
if ($Columns -lt 0) {
    Write-Host "ERROR: Columns must be >= 0, got: $Columns" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
if ($Rows -lt 0) {
    Write-Host "ERROR: Rows must be >= 0, got: $Rows" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
if ($TitleSize -lt 8 -or $TitleSize -gt 500) {
    Write-Host "ERROR: TitleSize must be 8-500, got: $TitleSize" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# ========== Helper Functions ==========

function Parse-HexColor($hex) {
    $hex = $hex -replace '^#', ''
    if ($hex.Length -eq 6) {
        return [System.Drawing.Color]::FromArgb(
            [Convert]::ToInt32($hex.Substring(0,2), 16),
            [Convert]::ToInt32($hex.Substring(2,2), 16),
            [Convert]::ToInt32($hex.Substring(4,2), 16)
        )
    }
    return [System.Drawing.Color]::Black
}

# ========== Main ==========

if ($Folder -eq "") { $Folder = Get-Location }
$Folder = (Resolve-Path $Folder).Path

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Image Merger Tool v3" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Folder: $Folder" -ForegroundColor Yellow

# Find images
$extensions = @("*.jpg", "*.jpeg", "*.png", "*.bmp", "*.webp", "*.gif")
$imageFiles = @()
foreach ($ext in $extensions) {
    $imageFiles += Get-ChildItem -Path $Folder -Filter $ext -File -ErrorAction SilentlyContinue
}
$imageFiles = @($imageFiles | Sort-Object Name)

if ($imageFiles.Count -eq 0) {
    Write-Host "  ERROR: No image files found!" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "  Found $($imageFiles.Count) images" -ForegroundColor Green

Add-Type -AssemblyName System.Drawing

# Read all images
$entries = New-Object System.Collections.ArrayList
$maxW = 0

foreach ($f in $imageFiles) {
    try {
        $bmp = [System.Drawing.Bitmap]::FromFile($f.FullName)
        $entry = @{ File = $f; Bitmap = $bmp; Width = $bmp.Width; Height = $bmp.Height }
        [void]$entries.Add($entry)
        if ($bmp.Width -gt $maxW) { $maxW = $bmp.Width }
        Write-Host "    [$($entries.Count)/$($imageFiles.Count)] $($f.Name) ($($bmp.Width)x$($bmp.Height))"
    } catch {
        Write-Host "  WARNING: Cannot read $($f.Name), skipping..." -ForegroundColor Yellow
    }
}

if ($entries.Count -eq 0) {
    Write-Host "  ERROR: Cannot read any images!" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

$n = $entries.Count

# ========== Layout ==========

if ($Vertical) { $Columns = 1; $Rows = 0 }

# Determine columns
if ($Columns -le 0 -and $Rows -le 0) {
    # Auto grid
    if ($n -le 2)       { $Columns = $n }
    elseif ($n -le 4)   { $Columns = 2 }
    elseif ($n -le 9)   { $Columns = 3 }
    elseif ($n -le 16)  { $Columns = 4 }
    elseif ($n -le 25)  { $Columns = 5 }
    else                 { $Columns = [Math]::Min(8, [Math]::Ceiling([Math]::Sqrt($n))) }
    $Rows = [Math]::Ceiling($n / $Columns)
} elseif ($Columns -gt 0 -and $Rows -le 0) {
    $Rows = [Math]::Ceiling($n / $Columns)
} elseif ($Rows -gt 0 -and $Columns -le 0) {
    $Columns = [Math]::Ceiling($n / $Rows)
}
# else both set, use as-is

if ($Columns -gt $n) { $Columns = $n }
if ($Rows -gt $n) { $Rows = $n }

# Calculate row heights
$rowHeights = @()
for ($r = 0; $r -lt $Rows; $r++) {
    $rowMax = 0
    for ($c = 0; $c -lt $Columns; $c++) {
        $idx = $r * $Columns + $c
        if ($idx -lt $n) {
            if ($entries[$idx].Height -gt $rowMax) { $rowMax = $entries[$idx].Height }
        }
    }
    $rowHeights += $rowMax
}

$canvasW = $Columns * $maxW
$canvasH = 0
foreach ($h in $rowHeights) { $canvasH += $h }

# ========== Title ==========
$titleHeight = 0
$hasTitle = (!$NoTitle -and $Title -ne "")

if ($hasTitle) {
    # Calculate title height based on font size + padding
    $titleHeight = $TitleSize + 40  # font size + top/bottom padding
    $canvasH += $titleHeight
    Write-Host "  Title: $Title (height: ${titleHeight}px)" -ForegroundColor Cyan
}

Write-Host "  Layout: $Columns x $Rows, canvas $canvasW x $canvasH px" -ForegroundColor Cyan

# ========== Scaling ==========
$scale = 1.0
if ($MaxWidth -gt 0 -and $canvasW -gt $MaxWidth) {
    $scale = $MaxWidth / $canvasW
    $canvasW = $MaxWidth
    $canvasH = [Math]::Floor($canvasH * $scale)
    $titleHeight = [Math]::Floor($titleHeight * $scale)
    Write-Host "  Scaled to width: $MaxWidth px (ratio: $($scale.ToString('0.00')))" -ForegroundColor Yellow
}
if ($MaxHeight -gt 0 -and $canvasH -gt $MaxHeight) {
    $scale2 = $MaxHeight / $canvasH
    if ($scale2 -lt $scale) {
        $scale = $scale2
        $canvasH = $MaxHeight
        $canvasW = [Math]::Floor($canvasW * $scale)
        $titleHeight = [Math]::Floor($titleHeight * $scale)
        Write-Host "  Scaled to height: $MaxHeight px (ratio: $($scale.ToString('0.00')))" -ForegroundColor Yellow
    }
}

# ========== Create Output Bitmap ==========
Write-Host "  Creating merged image..." -ForegroundColor Yellow
$outBmp = New-Object System.Drawing.Bitmap($canvasW, $canvasH)
$g = [System.Drawing.Graphics]::FromImage($outBmp)
$g.Clear([System.Drawing.Color]::White)
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::HighQuality
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAlias

$yOff = 0

# Draw title
if ($hasTitle) {
    $bgColor = Parse-HexColor $TitleBg
    $fgColor = Parse-HexColor $TitleColor

    # Title background
    $titleRect = New-Object System.Drawing.Rectangle(0, 0, $canvasW, $titleHeight)
    $bgBrush = New-Object System.Drawing.SolidBrush($bgColor)
    $g.FillRectangle($bgBrush, $titleRect)
    $bgBrush.Dispose()

    # Title text
    $titleScale = 1.0; if ($scale -ne 1.0) { $titleScale = $scale }
    $titleFontSize = [Math]::Max(12, [Math]::Floor($TitleSize * $titleScale))
    try {
        $font = New-Object System.Drawing.Font($TitleFont, $titleFontSize, [System.Drawing.FontStyle]::Bold)
    } catch {
        $font = New-Object System.Drawing.Font("Arial", $titleFontSize, [System.Drawing.FontStyle]::Bold)
    }
    $textBrush = New-Object System.Drawing.SolidBrush($fgColor)
    $sf = New-Object System.Drawing.StringFormat
    $sf.Alignment = [System.Drawing.StringAlignment]::Center
    $sf.LineAlignment = [System.Drawing.StringAlignment]::Center
    $titleRectF = New-Object System.Drawing.RectangleF(0, 0, $canvasW, $titleHeight)
    $g.DrawString($Title, $font, $textBrush, $titleRectF, $sf)
    $font.Dispose()
    $textBrush.Dispose()
    $sf.Dispose()

    $yOff = $titleHeight
    Write-Host "    Title drawn: $Title"
}

# Draw images
for ($r = 0; $r -lt $Rows; $r++) {
    $rh = $rowHeights[$r]
    $rhScaled = if ($scale -ne 1.0) { [Math]::Floor($rh * $scale) } else { $rh }

    for ($c = 0; $c -lt $Columns; $c++) {
        $idx = $r * $Columns + $c
        if ($idx -ge $n) { break }

        $entry = $entries[$idx]
        $xPos = $c * [Math]::Floor($maxW * $scale)
        $dw = if ($scale -ne 1.0) { [Math]::Floor($entry.Width * $scale) } else { $entry.Width }
        $dh = if ($scale -ne 1.0) { [Math]::Floor($entry.Height * $scale) } else { $entry.Height }

        $g.DrawImage($entry.Bitmap, $xPos, $yOff, $dw, $dh)
    }
    $yOff += $rhScaled
    Write-Host "    Row $($r+1)/$Rows done"
}

$g.Dispose()

# ========== Output ==========
if ($Output -eq "") {
    $folderName = Split-Path $Folder -Leaf
    $Output = Join-Path (Join-Path $Folder "Output") "${folderName}_merged.$Format"
}
$Output = [System.IO.Path]::GetFullPath($Output)

$outDir = Split-Path $Output -Parent
if (-not (Test-Path $outDir)) {
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
}

# Save
if ($Format -eq "jpg" -or $Format -eq "jpeg") {
    $encoder = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.FormatID -eq [System.Drawing.Imaging.ImageFormat]::Jpeg.Guid }
    $encParams = New-Object System.Drawing.Imaging.EncoderParameters(1)
    $encParams.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, $Quality)
    $outBmp.Save($Output, $encoder, $encParams)
} elseif ($Format -eq "png") {
    $outBmp.Save($Output, [System.Drawing.Imaging.ImageFormat]::Png)
} else {
    $outBmp.Save($Output, [System.Drawing.Imaging.ImageFormat]::Bmp)
}

# Cleanup
foreach ($e in $entries) {
    try { $e.Bitmap.Dispose() } catch {}
}
$outBmp.Dispose()

$fileSizeKb = [Math]::Round((Get-Item $Output).Length / 1KB, 1)

Write-Host ""
Write-Host "  ========================================" -ForegroundColor Green
Write-Host "  DONE! $($entries.Count) images merged." -ForegroundColor Green
Write-Host "  Output: $Output" -ForegroundColor Green
Write-Host "  Size:   $canvasW x $canvasH px ($fileSizeKb KB)" -ForegroundColor Green
if ($hasTitle) {
    Write-Host "  Title:  $Title" -ForegroundColor Green
}
Write-Host "  ========================================" -ForegroundColor Green
Write-Host ""

if (Test-Path $Output) {
    Start-Process $Output
}

Read-Host "Press Enter to exit"
