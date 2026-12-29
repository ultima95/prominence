# pov.ps1 - Camera zoom for SkyClient via zoom.py
# Requires Python in PATH. Run via pov.bat (auto-elevates) or directly.
#
#   pov.bat             interactive: asks for FOV
#   pov.bat 72          set 72 degrees vertical FOV
#   pov.bat reset       restore normal view (if window was closed early)
#
# Smaller degrees = more zoomed in. Range: 1-1000.
# Ctrl+C restores normal view automatically.

param([string]$Arg1 = "")

$ErrorActionPreference = "Stop"
$script_dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$zoom       = Join-Path $script_dir "zoom.py"

Write-Host ""
Write-Host "=== Prominence POV Tool ===" -ForegroundColor Cyan
Write-Host ""

if (-not (Test-Path $zoom)) {
    Write-Host "ERROR: $zoom not found." -ForegroundColor Red
    Write-Host "Put zoom.py and probe.py in the same folder as pov.bat." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

$python = $null
foreach ($candidate in @("python", "python3", "py")) {
    try {
        $v = & $candidate --version 2>&1
        if ($v -match "Python 3") { $python = $candidate; break }
    } catch {}
}
if (-not $python) {
    Write-Host "ERROR: Python 3 not found in PATH." -ForegroundColor Red
    Write-Host "Install Python from https://python.org and add it to PATH." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Using: $python" -ForegroundColor DarkGray
Write-Host ""

if ($Arg1 -eq "reset") {
    Write-Host "Restoring normal view..." -ForegroundColor Yellow
    & $python $zoom --reset
    exit $LASTEXITCODE
}

if ($Arg1 -match "^\d+(\.\d+)?$") {
    $fov = [float]$Arg1
    if ($fov -lt 1 -or $fov -gt 1000) {
        Write-Host "ERROR: FOV must be 1-1000 degrees." -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "Setting FOV = $fov degrees. Ctrl+C to restore normal." -ForegroundColor Cyan
    & $python $zoom --fov $fov
    exit $LASTEXITCODE
}

Write-Host "Enter target FOV in degrees (1-1000)." -ForegroundColor Yellow
Write-Host "  Smaller = more zoomed in.  72 = default game FOV.  40 = sniper zoom." -ForegroundColor DarkGray
$inp = Read-Host "FOV"
try { $fov = [float]$inp } catch { Write-Host "Invalid input. Exiting."; exit 1 }
if ($fov -lt 1 -or $fov -gt 1000) {
    Write-Host "ERROR: FOV must be 1-1000." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""
Write-Host "Setting FOV = $fov degrees. Ctrl+C to restore normal." -ForegroundColor Cyan
& $python $zoom --fov $fov
