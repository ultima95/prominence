# fetch_gamepack.ps1
# Downloads the GamePack from daat-admin-web.vercel.app using saved credentials.
# Run from the prominence-standalone folder: .\tools\fetch_gamepack.ps1
# Output: game_packs\skyclient_dx11.json (place next to prominence-standalone.exe)

param(
    [string]$Profile   = "skyclient_dx11",
    [string]$Version   = "3.6.0",
    [string]$OutDir    = "game_packs",
    [string]$OutFile   = "skyclient_dx11.json"
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

# ── 1. Decrypt secrets.bin via DPAPI ─────────────────────────────────────────
Add-Type -AssemblyName System.Security
$secretsPath = Join-Path $env:APPDATA "Prominence\secrets.bin"
if (-not (Test-Path $secretsPath)) {
    Write-Error "secrets.bin not found at $secretsPath — run original Prominence once to create it."
    exit 1
}
$encrypted = [System.IO.File]::ReadAllBytes($secretsPath)
$decBytes  = [System.Security.Cryptography.ProtectedData]::Unprotect($encrypted, $null, 'CurrentUser')
$secrets   = [System.Text.Encoding]::UTF8.GetString($decBytes) | ConvertFrom-Json
$refreshToken = $secrets.prominence.refresh_token
Write-Host "Refresh token: $($refreshToken.Substring(0,8))..." -ForegroundColor Cyan

# ── 2. Get physical MAC address ───────────────────────────────────────────────
$adapter = Get-NetAdapter | Where-Object {
    $_.Status -eq "Up" -and
    $_.MacAddress -and
    $_.InterfaceDescription -notmatch "VMware|VirtualBox|Hyper-V|Bluetooth|WAN|Miniport|Loopback|TAP|WSL"
} | Select-Object -First 1

if (-not $adapter) {
    Write-Error "Could not find a physical network adapter."
    exit 1
}
$pcMac = $adapter.MacAddress.ToLower().Replace("-", ":")
Write-Host "PC MAC: $pcMac" -ForegroundColor Cyan

# ── 3. Refresh token → access token ──────────────────────────────────────────
$authBase = "https://daat-admin-web.vercel.app"
$refreshBody = @{
    refresh_token    = $refreshToken
    pc_mac           = $pcMac
    client_version   = $Version
    expired_session_ok = $false
} | ConvertTo-Json

Write-Host "Calling /api/v1/auth/refresh ..." -ForegroundColor Cyan
try {
    $authResp = Invoke-RestMethod `
        -Uri "$authBase/api/v1/auth/refresh" `
        -Method POST `
        -ContentType "application/json" `
        -Body $refreshBody
} catch {
    Write-Error "Auth refresh failed: $_"
    exit 1
}

$accessToken = $authResp.access_token
if (-not $accessToken) {
    Write-Host "Auth response: $($authResp | ConvertTo-Json)" -ForegroundColor Yellow
    Write-Error "No access_token in response. Check the JSON above."
    exit 1
}
Write-Host "Access token: $($accessToken.Substring(0,12))..." -ForegroundColor Green

# ── 4. Fetch GamePack ─────────────────────────────────────────────────────────
$gpUrl = "$authBase/api/v1/game-pack?profile=$Profile&ship=1"
Write-Host "Fetching $gpUrl ..." -ForegroundColor Cyan
try {
    $gpResp = Invoke-RestMethod `
        -Uri $gpUrl `
        -Method GET `
        -Headers @{ Authorization = "Bearer $accessToken" }
} catch {
    Write-Error "GamePack fetch failed: $_"
    exit 1
}

# ── 5. Strip signature field and save ─────────────────────────────────────────
$gpObj = $gpResp | Select-Object * -ExcludeProperty signature

if (-not (Test-Path $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir | Out-Null
}
$outPath = Join-Path $OutDir $OutFile
$gpObj | ConvertTo-Json -Depth 20 | Set-Content -Encoding UTF8 $outPath

Write-Host ""
Write-Host "GamePack saved to: $outPath" -ForegroundColor Green
Write-Host "Profile: $($gpObj.profile)  Game: $($gpObj.game)" -ForegroundColor Green
Write-Host "Restart the standalone app — it will load the new GamePack automatically." -ForegroundColor Green
