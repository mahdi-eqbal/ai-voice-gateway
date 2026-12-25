# Local smoke check or synthetic browser demo only. Never opens a real microphone.
param([switch]$VerifyBrowser,[switch]$Readiness)
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$base=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies'
if(!(Test-Path "$base/python/python.exe")){$base='C:/Users/BahaRayaneh/.cache/codex-runtimes/codex-primary-runtime/dependencies'}
$env:PYTHONPATH='.deps;.'
$env:NODE_PATH="$base/node/node_modules"
$status=Invoke-RestMethod 'http://127.0.0.1:8765/health' -TimeoutSec 4 -NoProxy -MaximumRedirection 0
if($status.db -ne 1 -or $status.mode -ne 'FIXTURE'){throw 'Expected isolated Gateway'}
'Local Gateway and PostgreSQL are responding'
if($Readiness){
 if($VerifyBrowser){throw 'Use a separate invocation for a synthetic write test'}
 & "$base/python/python.exe" -s readiness.py
 if($LASTEXITCODE -ne 0){throw 'Local checks incomplete. Inspect the failed checks before presenting.'}
}
if($VerifyBrowser){
 node tests/browser.cjs
 if($LASTEXITCODE -ne 0){throw 'Browser regression failed'}
}
