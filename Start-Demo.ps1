$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$bin = Join-Path $PSScriptRoot 'runtime/pg16/pgserver/pginstall/bin'
if (!(Test-Path 'runtime/pg/PG_VERSION')) {throw 'Expected existing lab database'}
function Get-FenmereHealth {
    try { Invoke-RestMethod 'http://127.0.0.1:8765/health' -TimeoutSec 3 -NoProxy }
    catch { return $null }
}
$health = Get-FenmereHealth
if (!$health) {
    & "$bin/pg_isready.exe" -h 127.0.0.1 -p 55487 -q
    if ($LASTEXITCODE -eq 2) {
        & "$bin/pg_ctl.exe" -D runtime/pg status
        if ($LASTEXITCODE -ne 3) {throw 'Inspect the existing database process'}
        & "$bin/pg_ctl.exe" -D runtime/pg -l runtime/pg-demo.log -o '-h 127.0.0.1 -p 55487 -B 2048 -N 24' start
        if ($LASTEXITCODE) {throw 'See runtime/pg-demo.log'}
    } elseif ($LASTEXITCODE) {throw 'Database not ready'}
    $gateway = Start-Process -FilePath $python -ArgumentList '-s','gateway.py' -WindowStyle Hidden -PassThru -RedirectStandardError runtime/gateway-demo.log
    for ($i=0; $i -lt 12 -and !$health; $i++) {
        Start-Sleep -Milliseconds 500
        if ($gateway.HasExited) {throw 'See runtime/gateway-demo.log'}
        $health = Get-FenmereHealth
    }
}
if ($health.mode -ne 'FIXTURE' -or $health.db -ne 1) {throw 'Expected local FIXTURE'}
Write-Output 'Desk ready at http://127.0.0.1:8765/ · Create local guest demo'
