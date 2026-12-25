param([switch]$Remember,[switch]$Replace,[ValidateSet(20241,20242)][int]$MetricsPort=20241)
$ErrorActionPreference='Stop'
$file=Join-Path $env:LOCALAPPDATA 'FenmereTunnel.dpapi'
$request=[Net.HttpWebRequest]::Create('http://127.0.0.1:8773/fenmere/')
$request.Proxy=$null
$request.Host='demo.gtmflow.co.uk'
$request.AllowAutoRedirect=$false
$request.Timeout=3000
$closed=$false
try { $request.GetResponse().Close() }
catch [Net.WebException] { $closed=([int]$_.Exception.Response.StatusCode -eq 403) }
if(!$closed){throw 'Private portal must be running and reject anonymous requests.'}
if($Remember -and !$Replace -and (Test-Path $file)){
    $secret=Get-Content $file -Raw | ConvertTo-SecureString
}else{
    $secret=Read-Host 'Paste the copied Cloudflare tunnel command here and press Enter' -AsSecureString
}
$value=[Net.NetworkCredential]::new('', $secret).Password
if($value -notmatch '(?:^|\s)(eyJ[A-Za-z0-9+/=_-]{100,})\s*$'){throw 'Expected Cloudflare tunnel token'}
if($Remember -and ($Replace -or !(Test-Path $file))){
    ConvertTo-SecureString $Matches[1] -AsPlainText -Force | ConvertFrom-SecureString | Set-Content $file -NoNewline
}
$env:TUNNEL_TOKEN=$Matches[1]
$value=$Matches=$secret=$null
try {
    & "$PSScriptRoot\runtime\cloudflared.exe" tunnel --no-autoupdate --metrics "127.0.0.1:$MetricsPort" --loglevel warn run
} finally { Remove-Item Env:TUNNEL_TOKEN }
