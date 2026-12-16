param([switch]$CheckOnly)
$ErrorActionPreference='Stop'
$adb=Join-Path $PSScriptRoot 'runtime\platform-tools\adb.exe'
$phone='192.168.0.7'
function Read-PhonePort([string]$Label){
    $number=Read-Host $Label
    if($number -notmatch '^[1-9][0-9]{3,4}$' -or [int]$number -gt 65535){throw 'Invalid port'}
    return "${phone}:$number"
}
if((Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8771/' -TimeoutSec 3).StatusCode -ne 200){throw 'Local test unavailable'}
if($CheckOnly){ & $adb version; if($LASTEXITCODE -ne 0){throw "ADB unavailable"}; Write-Host 'Local test ready. No phone actions taken.';return}
if(!(Test-Path -LiteralPath $adb)){throw 'Official Android Platform Tools not staged.'}
Write-Host "Continue only if Wireless debugging shows $phone on your trusted phone. Otherwise close this window."
$target=Read-PhonePort 'Main Wireless debugging port (currently 38773)'
$pair=Read-PhonePort 'Tap Pair device with pairing code. Enter only the PORT after the colon'
if($pair -eq $target){throw 'Use the separate pairing port'}
Write-Host 'Enter the six-digit code at the adb prompt privately. Do not send it in chat.'
& $adb pair $pair
if($LASTEXITCODE -ne 0){throw 'Pairing failed'}
& $adb connect $target
if($LASTEXITCODE -ne 0){throw 'Connection failed'}
if((& $adb -s $target get-state) -ne 'device'){throw 'Phone not connected'}
try {
    & $adb -s $target reverse --no-rebind tcp:8771 tcp:8771
    if($LASTEXITCODE -ne 0){throw 'Forwarding unavailable'}
    try{
        Write-Host 'Open http://127.0.0.1:8771/ in Chrome on your phone.'
        Read-Host 'Press Enter after testing to disconnect' | Out-Null
    }finally{& $adb -s $target reverse --remove tcp:8771}
}finally{& $adb disconnect $target}
Write-Host 'Forget this computer on the phone and turn off Wireless debugging.'


