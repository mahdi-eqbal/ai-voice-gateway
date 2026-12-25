$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
& ./Start-Demo.ps1
function Test-PrivateOrigin {
    try {
        $response=Invoke-WebRequest http://127.0.0.1:8773/fenmere/ -Headers @{Host='demo.gtmflow.co.uk'} -NoProxy -MaximumRedirection 0 -SkipHttpErrorCheck -TimeoutSec 3
        return $response.StatusCode -eq 403
    } catch {return $false}
}
if(!(Test-PrivateOrigin)){
    if(Get-NetTCPConnection -LocalPort 8773 -State Listen -ErrorAction SilentlyContinue){throw 'Unexpected portal response'}
    $portal=Start-Process -FilePath (Get-Process -Id $PID).Path -ArgumentList '-NoProfile','-File','./Start-OwnerPortal.ps1' -WorkingDirectory $PSScriptRoot -PassThru
    for($i=0;$i -lt 24 -and !(Test-PrivateOrigin);$i++){
        if($portal.HasExited){throw 'Portal startup failed'}
        Start-Sleep -Milliseconds 500
    }
}
if(!(Test-PrivateOrigin)){throw 'Access check failed'}
function Test-DemoConnector([int]$Port){
    try {
        $listener=Get-NetTCPConnection -LocalPort $Port -State Listen -LocalAddress 127.0.0.1 -ErrorAction Stop
        $proc=Get-Process -Id $listener.OwningProcess -ErrorAction Stop
        if($proc.Path -ne (Resolve-Path ./runtime/cloudflared.exe).Path){return $false}
        $ready=Invoke-RestMethod "http://127.0.0.1:$Port/ready" -NoProxy -TimeoutSec 2 -MaximumRedirection 0
        return $ready.status -eq 200 -and $ready.readyConnections -gt 0
    }catch{return $false}
}
foreach($port in 20241,20242){
    if(Test-DemoConnector $port){
        Write-Output 'Private portal protected. Connector ready.'
        return
    }
}
if(Get-Process cloudflared -ErrorAction SilentlyContinue){throw 'Connector exists but readiness is unconfirmed. Check the tunnel window.'}
& ./Connect-Demo.ps1 -Remember
