# find_game_main.ps1 - finds game_main address for Prominence Standalone
# Run via find_game_main.bat (as Administrator) or:
#   powershell -ExecutionPolicy Bypass -File find_game_main.ps1

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class WinMem {
    [DllImport("kernel32.dll", SetLastError = true)] public static extern IntPtr OpenProcess(int access, bool inherit, int pid);
    [DllImport("kernel32.dll")] public static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, int size, out int read);
    [DllImport("kernel32.dll", SetLastError = true)] public static extern int VirtualQueryEx(IntPtr h, IntPtr addr, byte[] mbi, int mbiSize);
    [DllImport("kernel32.dll")] public static extern bool CloseHandle(IntPtr h);
}
"@ -ErrorAction SilentlyContinue

$PROCESS_ACCESS  = 0x0410        # VM_READ | QUERY_INFORMATION (VirtualQueryEx needs the second)
$MEM_COMMIT      = 0x1000
$COLLAPSED       = [System.BitConverter]::GetBytes([float]-4.371139e-08)
$CAM_SLOT_FROM_GM = -240          # skyclient_dx11

Write-Host ""
Write-Host "=== Prominence Standalone - game_main finder ===" -ForegroundColor Cyan
Write-Host ""

# -- 1. Get SkyClient PID ------------------------------------------------------
$proc = Get-Process -Name "SkyClient" -ErrorAction SilentlyContinue
if (-not $proc) {
    Write-Host "ERROR: SkyClient.exe is not running. Start the game first." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
$pid2 = $proc.Id
Write-Host "Found SkyClient.exe  pid=$pid2" -ForegroundColor Green

$handle = [WinMem]::OpenProcess($PROCESS_ACCESS, $false, $pid2)
if ($handle -eq [IntPtr]::Zero) {
    Write-Host "ERROR: OpenProcess failed. Run as Administrator." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

$module = $proc.MainModule
if (-not $module) {
    Write-Host "ERROR: cannot read the game's module address. Run as Administrator." -ForegroundColor Red
    [WinMem]::CloseHandle($handle) | Out-Null
    Read-Host "Press Enter to exit"
    exit 1
}
$EXE_BASE      = $module.BaseAddress.ToInt64()
$EXE_SCAN_SIZE = [long]$module.ModuleMemorySize

$mbi  = New-Object byte[] 48
$read = 0

function ReadBytes($addr, $size) {
    $buf = New-Object byte[] $size
    [WinMem]::ReadProcessMemory($handle, [IntPtr]$addr, $buf, $size, [ref]$read) | Out-Null
    return $buf
}

# -- 2. Find cam_slot by scanning for COLLAPSED_PROJ_Y ------------------------
Write-Host ""
Write-Host "Step 1: scanning process memory for COLLAPSED_PROJ_Y (-4.371e-8)..." -ForegroundColor Yellow
Write-Host "        (requires original Prominence POV to have been active)" -ForegroundColor DarkGray

$camSlots = @()
$addr = 0x10000L

while ($addr -lt 0x7FFFFFFF0000L -and $camSlots.Count -lt 8) {
    $r = [WinMem]::VirtualQueryEx($handle, [IntPtr]$addr, $mbi, 48)
    if ($r -eq 0) {
        if ($addr -eq 0x10000L) {
            $code = [Runtime.InteropServices.Marshal]::GetLastWin32Error()
            Write-Host "ERROR: Windows refused to list the game's memory (error $code)." -ForegroundColor Red
            [WinMem]::CloseHandle($handle) | Out-Null
            Read-Host "Press Enter to exit"
            exit 1
        }
        break
    }

    $base  = [System.BitConverter]::ToInt64($mbi, 0)
    $asize = [System.BitConverter]::ToInt64($mbi, 24)
    $state = [System.BitConverter]::ToInt32($mbi, 32)
    $prot  = [System.BitConverter]::ToInt32($mbi, 36) -band 0xFF

    if ($state -eq $MEM_COMMIT -and $prot -in @(2,4,32,64) -and $asize -gt 0 -and $asize -lt 0x10000000) {
        $chunk = New-Object byte[] $asize
        if ([WinMem]::ReadProcessMemory($handle, [IntPtr]$base, $chunk, $asize, [ref]$read) -and $read -ge 4) {
            for ($i = 0; $i -le $read - 4; $i += 4) {
                if ($chunk[$i]   -eq $COLLAPSED[0] -and $chunk[$i+1] -eq $COLLAPSED[1] -and
                    $chunk[$i+2] -eq $COLLAPSED[2] -and $chunk[$i+3] -eq $COLLAPSED[3]) {
                    $pyAddr  = $base + $i
                    $cs      = $pyAddr - 244
                    if ($cs -gt 0x10000) {
                        # Sanity: check FOV at cs+208 is a plausible radian value [I offset]
                        $fovBuf  = ReadBytes ($cs + 208) 4
                        $fov_rad = [System.BitConverter]::ToSingle($fovBuf, 0)
                        $fov_deg = $fov_rad * 180.0 / [Math]::PI
                        $fov_ok  = ($fov_rad -gt 0.2 -and $fov_rad -lt 3.0)
                        $tag     = if ($fov_ok) { "" } else { " [invalid]" }
                        Write-Host ("  cam_slot=0x{0:X}  (proj_y@0x{1:X}  fov_rad={2:F3} = {3:F1}deg [I]{4})" -f $cs, $pyAddr, $fov_rad, $fov_deg, $tag) -ForegroundColor Green
                        $camSlots += $cs
                    }
                }
            }
        }
    }
    $addr = $base + $asize
}

if ($camSlots.Count -eq 0) {
    Write-Host "  No COLLAPSED_PROJ_Y found. Enable POV in original Prominence first, then re-run." -ForegroundColor Red
    [WinMem]::CloseHandle($handle) | Out-Null
    Read-Host "Press Enter to exit"
    exit 1
}

# -- 3. For each cam_slot, scan exe static data for 8-byte pointer -------------
Write-Host ""
Write-Host ("Step 2: scanning exe static data (0x{0:X} + {1:X}) for pointers..." -f $EXE_BASE, $EXE_SCAN_SIZE) -ForegroundColor Yellow

$gameMains = @()
$CHUNK = 0x10000   # 64 KB chunks

foreach ($cs in ($camSlots | Select-Object -Unique)) {
    $ptrBytes = [System.BitConverter]::GetBytes([long]$cs)
    $eAddr    = $EXE_BASE

    while ($eAddr -lt ($EXE_BASE + $EXE_SCAN_SIZE)) {
        $want = [int][Math]::Min($CHUNK, $EXE_BASE + $EXE_SCAN_SIZE - $eAddr)
        $buf = New-Object byte[] $want
        if ([WinMem]::ReadProcessMemory($handle, [IntPtr]$eAddr, $buf, $want, [ref]$read) -and $read -ge 8) {
            for ($i = 0; $i -le $read - 8; $i++) {
                $ok = $true
                for ($j = 0; $j -lt 8; $j++) {
                    if ($buf[$i + $j] -ne $ptrBytes[$j]) { $ok = $false; break }
                }
                if ($ok) {
                    $pAddr = $eAddr + $i
                    $gm    = $pAddr - $CAM_SLOT_FROM_GM   # = pAddr + 240
                    Write-Host ("  *** game_main = 0x{0:X} *** (ptr@0x{1:X}  cam_slot=0x{2:X})" -f $gm, $pAddr, $cs) -ForegroundColor Cyan
                    $gameMains += "0x{0:X}" -f $gm
                }
            }
        }
        $eAddr += $CHUNK
    }
}

[WinMem]::CloseHandle($handle) | Out-Null

# -- 4. Output -----------------------------------------------------------------
Write-Host ""
if ($gameMains.Count -gt 0) {
    Write-Host "=== RESULT ===" -ForegroundColor Green
    $gameMains | Select-Object -Unique | ForEach-Object { Write-Host "  game_main = $_" -ForegroundColor Green }
    Write-Host ""
    Write-Host "Paste the game_main value into Prominence Standalone:" -ForegroundColor Yellow
    Write-Host "  Edit -> Debug Window -> game_main field -> Apply -> Test POV resolve" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Also add it permanently to game_packs\skyclient_dx11.json:" -ForegroundColor Yellow
    $first = $gameMains | Select-Object -Unique -First 1
    $dec   = [Convert]::ToInt64($first.Replace("0x",""), 16)
    Write-Host "  `"bases`": { `"game_main`": $dec }" -ForegroundColor Yellow
} else {
    Write-Host "No game_main found. The pointer to cam_slot was not in exe static data." -ForegroundColor Red
    Write-Host "Try running the diff scan in the Debug Window to find a different cam_slot." -ForegroundColor DarkGray
}

Write-Host ""
Read-Host "Press Enter to exit"
