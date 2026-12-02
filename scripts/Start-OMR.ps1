param(
    [ValidateRange(1,65535)][int]$Port = 18608,
    [ipaddress]$ListenAddress = '127.0.0.1'
)
$ErrorActionPreference = 'Stop'
$rootPath = Split-Path -Parent $PSScriptRoot
$frontendPath = Join-Path $rootPath 'UI/frontend'
$pythonPath = Join-Path $rootPath '.venv/Scripts/python.exe'
if ($ListenAddress.AddressFamily -ne [System.Net.Sockets.AddressFamily]::InterNetwork -or $ListenAddress.Equals([ipaddress]::Any)) {
    throw 'Choose a specific local IPv4 address, such as the Wi-Fi IPv4 address shown by ipconfig.'
}
$bindAddress = $ListenAddress.IPAddressToString
$studioUrl = "http://${bindAddress}:$Port"
try {
    $health = Invoke-RestMethod "$studioUrl/api/health" -TimeoutSec 2
} catch {
    $health = $null
}
if ($health.service -eq 'omr-backend') {
    Write-Host "OMR Assessment Studio is already running at $studioUrl"
    return
}
Push-Location $frontendPath
try {
    & node node_modules/typescript/bin/tsc -b
    if ($LASTEXITCODE) { throw 'TypeScript build failed.' }
    & node node_modules/vite/bin/vite.js build
    if ($LASTEXITCODE) { throw 'Frontend build failed.' }
} finally {
    Pop-Location
}
$previousServe = $env:OMR_SERVE_UI
Push-Location $rootPath
try {
    $env:OMR_SERVE_UI = '1'
    Write-Host "Open $studioUrl and keep this window open while grading."
    & $pythonPath -m uvicorn main:app --app-dir UI/backend --host $bindAddress --port $Port
    if ($LASTEXITCODE) { throw 'OMR server exited with an error.' }
} finally {
    $env:OMR_SERVE_UI = $previousServe
    Pop-Location
}
