param([ValidateSet("answered","busy","no_answer","caller_cancelled","transfer_failed")]
      [string]$Outcome="transfer_failed",[switch]$Keep)
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
$health=Invoke-RestMethod "http://127.0.0.1:8765/health" -NoProxy -TimeoutSec 3 -MaximumRedirection 0
if ($health.mode -ne "FIXTURE" -or $health.db -ne 1) {throw "Start local FIXTURE first"}
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
@'
import sys,uuid
sys.path.insert(0,'.')
import lab,gateway,voicemail
from src.phone_fixture import finish
with lab.connect() as db:
    result=finish(db,uuid.uuid4(),sys.argv[1])
    if sys.argv[2]!='True':
        db.rollback()
        print('Preview only. Rolled back.')
    else:
        db.commit()
        print('Saved local simulation.',result['ticket'] or 'No desk case')
    print('Simulation only.',sys.argv[1],result['route'])
'@ | & $python -I -B - $Outcome ($Keep.IsPresent.ToString())
if ($LASTEXITCODE) {throw "Phone fixture failed"}
