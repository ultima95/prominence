# pov.ps1 — Simple POV/FOV override for SkyClient DX11
# Double-click pov.bat to run. No game_main needed.
#
# What it does:
#   1. Finds camera in game memory (scans for COLLAPSED_PROJ_Y marker)
#   2. Restores the collapsed projection (un-zooms)
#   3. Writes your chosen FOV and keeps it active in a loop
#
# Usage: runs interactively — enter FOV when prompted

param([float]$TargetFOV = 0)

Add-Type -TypeDefinition @"
using System; using System.Runtime.InteropServices;
public class M {
    [DllImport("kernel32.dll")] public static extern IntPtr OpenProcess(int a, bool b, int pid);
    [DllImport("kernel32.dll")] public static extern bool ReadProcessMemory(IntPtr h, IntPtr a, byte[] buf, int s, out int r);
    [DllImport("kernel32.dll")] public static extern bool WriteProcessMemory(IntPtr h, IntPtr a, byte[] buf, int s, out int w);
    [DllImport("kernel32.dll")] public static extern int VirtualQueryEx(IntPtr h, IntPtr a, byte[] mbi, int s);
    [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
}
"@ -ErrorAction SilentlyContinue

$COLLAPSED_F = -4.371139e-08
$PROJ_Y_NORMAL = 1.027    # normal proj_y for 120° FOV on 16:9
$VIEW_OFFSET  = 80        # FOV float at cam_slot + 80
$PROJ_Y_OFF   = 244       # proj_y at cam_slot + 244

function ToBytes4([float]$v) { [System.BitConverter]::GetBytes($v) }
function ToBytes8([long]$v)  { [System.BitConverter]::GetBytes($v) }
function ReadF32($h, $addr) {
    $b = New-Object byte[] 4; $r = 0
    [M]::ReadProcessMemory($h, [IntPtr]$addr, $b, 4, [ref]$r) | Out-Null
    if ($r -eq 4) { [System.BitConverter]::ToSingle($b, 0) } else { [float]::NaN }
}
function WriteF32($h, $addr, [float]$val) {
    $b = ToBytes4 $val; $w = 0
    [M]::WriteProcessMemory($h, [IntPtr]$addr, $b, 4, [ref]$w) | Out-Null
    $w -eq 4
}

Write-Host ""
Write-Host "=== Prominence POV Tool ===" -ForegroundColor Cyan
Write-Host "Simple FOV writer for SkyClient DX11. No complex setup needed." -ForegroundColor DarkGray
Write-Host ""

# ── Get process ───────────────────────────────────────────────────────────────
$proc = Get-Process -Name "SkyClient" -ErrorAction SilentlyContinue
if (-not $proc) { Write-Host "ERROR: SkyClient.exe not running." -ForegroundColor Red; Read-Host; exit }
$h = [M]::OpenProcess(0x0038, $false, $proc.Id)   # VM_READ | VM_WRITE | VM_OPERATION
if ($h -eq [IntPtr]::Zero) {
    Write-Host "ERROR: Cannot open process. Run as Administrator." -ForegroundColor Red; Read-Host; exit
}
Write-Host "Attached to SkyClient.exe (pid $($proc.Id))" -ForegroundColor Green

# ── Find camera via COLLAPSED_PROJ_Y scan ─────────────────────────────────────
Write-Host "Scanning for camera... (requires original Prominence POV to have been active)" -ForegroundColor Yellow
$cpBytes = ToBytes4 $COLLAPSED_F
$mbi = New-Object byte[] 48
$camSlot = $null
$addr = 0x10000L

while ($addr -lt 0x7FFFFFFF0000L -and -not $camSlot) {
    $r = [M]::VirtualQueryEx($h, [IntPtr]$addr, $mbi, 48)
    if ($r -eq 0) { break }
    $base  = [System.BitConverter]::ToInt64($mbi, 0)
    $asize = [System.BitConverter]::ToInt64($mbi, 24)
    $state = [System.BitConverter]::ToInt32($mbi, 32)
    $prot  = [System.BitConverter]::ToInt32($mbi, 36) -band 0xFF
    if ($state -eq 0x1000 -and $prot -in @(2,4,32,64) -and $asize -gt 0 -and $asize -lt 0x4000000) {
        $chunk = New-Object byte[] $asize; $rd = 0
        if ([M]::ReadProcessMemory($h, [IntPtr]$base, $chunk, $asize, [ref]$rd)) {
            for ($i = 0; $i -le $rd - 4; $i += 4) {
                if ($chunk[$i] -eq $cpBytes[0] -and $chunk[$i+1] -eq $cpBytes[1] -and
                    $chunk[$i+2] -eq $cpBytes[2] -and $chunk[$i+3] -eq $cpBytes[3]) {
                    $cs = $base + $i - 244
                    if ($cs -gt 0x10000) {
                        $fov = ReadF32 $h ($cs + $VIEW_OFFSET)
                        Write-Host ("  Found! cam_slot=0x{0:X}  current_fov={1:F1}deg" -f $cs, $fov) -ForegroundColor Green
                        $camSlot = $cs
                        break
                    }
                }
            }
        }
    }
    $addr = $base + $asize
}

if (-not $camSlot) {
    Write-Host ""
    Write-Host "Camera not found via COLLAPSED scan." -ForegroundColor Red
    Write-Host "Enter cam_slot manually (from previous diff scan, e.g. 0x49BE67D0):" -ForegroundColor Yellow
    $input = Read-Host "cam_slot (hex)"
    try { $camSlot = [Convert]::ToInt64($input.Trim().Replace("0x",""), 16) }
    catch { Write-Host "Invalid. Exiting."; [M]::CloseHandle($h); exit }
}

# ── Restore proj_y (un-collapse camera) ───────────────────────────────────────
$curProjY = ReadF32 $h ($camSlot + $PROJ_Y_OFF)
Write-Host ("Restoring proj_y: {0:F6} → {1:F3}" -f $curProjY, $PROJ_Y_NORMAL) -ForegroundColor Yellow
WriteF32 $h ($camSlot + $PROJ_Y_OFF) $PROJ_Y_NORMAL | Out-Null

# ── Ask for FOV ───────────────────────────────────────────────────────────────
if ($TargetFOV -eq 0) {
    Write-Host ""
    $inp = Read-Host "Enter target FOV in degrees (e.g. 65 for narrow zoom, 120 for normal)"
    try { $TargetFOV = [float]$inp } catch { $TargetFOV = 90.0 }
}
Write-Host "Setting FOV = $TargetFOV degrees and keeping it active. Press Ctrl+C to stop." -ForegroundColor Cyan

# ── Write loop ────────────────────────────────────────────────────────────────
while ($true) {
    $ok = WriteF32 $h ($camSlot + $VIEW_OFFSET) $TargetFOV
    Start-Sleep -Milliseconds 200
}
