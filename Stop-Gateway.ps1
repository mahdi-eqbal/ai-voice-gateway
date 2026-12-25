# Local gateway only. Inspection is the default. No database or provider actions.
[CmdletBinding(SupportsShouldProcess)]
param([switch]$Stop)
$ErrorActionPreference='Stop'
$connections=@(Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue)
$listener=@($connections | Where-Object State -eq Listen)
if(!$listener.Count){throw 'No verified gateway listener found'}
if($listener.Count -ne 1 -or $listener[0].LocalAddress -ne '127.0.0.1'){throw 'Unexpected listener'}
$serverId=$listener[0].OwningProcess
$line=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'runtime/gateway-demo.log') -First 1
$line=$line -replace '\x1b\[[0-9;]*m',''
if(!$line.Contains("Started server process [$serverId]")){throw 'Gateway log does not match listener'}
$proc=Get-Process -Id $serverId
$python=Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$info=Get-CimInstance Win32_Process -Filter "ProcessId=$serverId"
if($proc.Path -ne $python -or $info.CommandLine -ne ('"'+$python+'" -s gateway.py')){throw 'Unrecognised executable or command'}
$health=Invoke-RestMethod 'http://127.0.0.1:8765/health' -NoProxy -MaximumRedirection 0 -TimeoutSec 3
if($health.mode -ne 'FIXTURE' -or $health.db -ne 1){throw 'Lab status unverified'}
Write-Output "Local FIXTURE gateway PID $serverId. Database remains untouched."
if(!$Stop){return}
if($PSCmdlet.ShouldProcess("Fenmere Gateway PID $serverId",'Stop idle local process')){
 Start-Sleep -Milliseconds 500
 $now=@(Get-NetTCPConnection -LocalPort 8765)
 if($proc.HasExited -or !($now | Where-Object { $_.State -eq 'Listen' -and $_.OwningProcess -eq $serverId }) -or
   ($now | Where-Object { $_.State -in 'Established','SynReceived','CloseWait' })){throw 'Gateway busy or changed. Leave it running.'}
 Stop-Process -InputObject $proc
 if(!$proc.WaitForExit(5000)){throw 'Exit not verified'}
}
