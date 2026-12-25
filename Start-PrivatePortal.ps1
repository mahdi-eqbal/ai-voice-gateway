$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
foreach($name in 'FENMERE_ACCESS_TEAM','FENMERE_ACCESS_AUD','FENMERE_ACCESS_JWKS'){
    if(![Environment]::GetEnvironmentVariable($name)){throw "Missing private Access setting $name"}
}
$health=Invoke-RestMethod 'http://127.0.0.1:8765/health' -NoProxy -TimeoutSec 3 -MaximumRedirection 0
if ($health.mode -ne 'FIXTURE' -or $health.db -ne 1) {throw 'Expected local FIXTURE'}
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $python -I -B -c "import sys,runpy; sys.path[:0]=['.','runtime/core-isolated/patched','runtime/portal-wheels/pyjwt-2.15.1-py3-none-any.whl']; runpy.run_path('private_portal.py',run_name='__main__')"
if ($LASTEXITCODE) {throw 'Private portal stopped with an error'}
