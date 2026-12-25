# Local preview only. Keep the relay in the foreground so Ctrl+C closes it.
$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$health=Invoke-RestMethod 'http://127.0.0.1:8765/health' -NoProxy -TimeoutSec 3 -MaximumRedirection 0
if ($health.mode -ne 'FIXTURE' -or $health.db -ne 1) {throw 'Start local FIXTURE first'}
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
& $python -I -S -B -c "import sys,runpy; sys.path.insert(0,'runtime/core-isolated/patched'); runpy.run_path('guest_edge.py',run_name='__main__')"
if ($LASTEXITCODE) {throw 'Local relay failed. Check the isolated core and port 8772.'}
