param([switch]$CheckOnly,[switch]$Offline)
$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
$preview=Join-Path $PWD 'runtime/voice-preview/Start.html'
$desk='http://127.0.0.1:8765/'
$portal='http://127.0.0.1:8772'
$backup=(Test-Path $preview -PathType Leaf) -and (Test-Path 'runtime/voice-preview/Fenmere-brief.pdf' -PathType Leaf)
if ($backup) {Write-Host "Offline presentation available at $preview"}
else {Write-Warning 'Offline kit incomplete. Rebuild with tests/showcase.py.'}
if ($Offline) {
    if (!$backup) {throw 'Missing offline files'}
    if (!$CheckOnly) {Invoke-Item -LiteralPath $preview}
    return
}
$relay=$null
try {
    if (!$CheckOnly) { & ./Start-Demo.ps1 }
    $options=@{NoProxy=$true;TimeoutSec=4;MaximumRedirection=0}
    $status=Invoke-RestMethod ($desk+'health') @options
    if ($status.mode -ne 'FIXTURE' -or $status.db -ne 1) {throw 'Local fixture unavailable'}
    $deskPage=Invoke-WebRequest $desk @options
    if (!$deskPage.Content.Contains('id="portalLink"')) {throw 'Desk invitation control unavailable'}
    try { $marker=Invoke-WebRequest "$portal/portal-ready" @options }
    catch {
        if ($CheckOnly) {throw}
        Write-Host 'Starting local guest portal...'
        $relay=Start-Job -ScriptBlock {param($scriptPath) & $scriptPath} -ArgumentList (Join-Path $PWD 'Start-GuestPortal.ps1')
        $limit=[Diagnostics.Stopwatch]::StartNew()
        do {
            if ($relay.State -in 'Failed','Stopped','Completed') {throw 'Guest relay exited before startup'}
            Start-Sleep -Milliseconds 350
            try { $marker=Invoke-WebRequest "$portal/portal-ready" @options } catch { $marker=$null }
        } until ($marker -or $limit.Elapsed.TotalSeconds -ge 20)
        if (!$marker) {throw 'Guest portal startup timed out'}
    }
    if ([Text.Encoding]::UTF8.GetString($marker.RawContentStream.ToArray()) -ne 'Fenmere local guest only') {throw 'Unexpected relay'}
    $guest=Invoke-WebRequest "$portal/guest" @options
    if (!$guest.Content.Contains('Fenmere')) {throw 'Guest page unavailable'}
    if ($relay -and $relay.State -ne 'Running') {throw 'Relay no longer running'}
    Write-Host "Guest portal ready. Open $desk and choose Create local guest demo."
    if ($relay) {
        Write-Host 'Keep this window open. Ctrl+C stops this relay.'
        Wait-Job $relay | Out-Null
        throw 'Guest relay stopped'
    }
} catch {
    Write-Warning $_.Exception.Message
    if ($CheckOnly -or !$backup) {throw}
    Write-Host 'Switching to offline playback.'
    Invoke-Item -LiteralPath $preview
} finally {
    if ($relay) {Remove-Job $relay -Force}
}
