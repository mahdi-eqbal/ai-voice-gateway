param([switch]$VerifyOnly,[string]$Path=(Join-Path $env:LOCALAPPDATA 'FenmereTunnel.dpapi'))
$ErrorActionPreference='Stop'
function Test-ConnectorSecret([Security.SecureString]$Secret){
    $raw=[Net.NetworkCredential]::new('', $Secret).Password
    if($raw -notmatch '(?:^|\s)(eyJ[A-Za-z0-9+/=_-]{100,})\s*$'){throw 'Invalid tunnel command.'}
    $encoded=$Matches[1]
    $base=$encoded.Replace('-','+').Replace('_','/')
    try {
        $info=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($base.PadRight(4*[Math]::Ceiling($base.Length/4),'='))) | ConvertFrom-Json
        if(!$info.s -or !$info.a -or !$info.t -or !([guid]::Parse($info.t))){throw 'Invalid'}
    } catch {throw 'Expected a Cloudflare connector token.'}
    return ConvertTo-SecureString $encoded -AsPlainText -Force
}
if($VerifyOnly){
    $null=Test-ConnectorSecret (Get-Content -LiteralPath $Path -Raw | ConvertTo-SecureString)
    Write-Host 'Saved token readable by this Windows account.'
    return
}
$inputSecret=Read-Host 'Paste the Windows command for gtmflow-private-demos and press Enter' -AsSecureString
$token=Test-ConnectorSecret $inputSecret
$temp=$Path+'.'+[guid]::NewGuid().ToString()
try {
    $token | ConvertFrom-SecureString | Set-Content -LiteralPath $temp -NoNewline
    $restored=Get-Content -LiteralPath $temp -Raw | ConvertTo-SecureString
    if([Net.NetworkCredential]::new('', $token).Password -cne [Net.NetworkCredential]::new('', $restored).Password){throw 'Verification failed'}
    [IO.File]::Move($temp,$Path,$true)
    Write-Host 'Saved and verified. Keep the current tunnel open.'
} finally {
    if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp}
}
