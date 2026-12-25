# Read-only handoff. No services, credentials or external requests.
$ErrorActionPreference='Stop'
$root=$PSScriptRoot
function Read-FenmereDocument([string]$name) {
    Get-Content -LiteralPath (Join-Path $root $name) -Encoding utf8 -Raw
}
$state=Read-FenmereDocument 'PROJECT_STATE.md'
$log=Read-FenmereDocument 'docs/PROGRESS_LOG_FA.md'
$sections=[regex]::Split($log.TrimEnd(), '(?m)(?=^## )')
if ($sections.Count -lt 2) { throw 'Inspect docs/PROGRESS_LOG_FA.md manually' }
Write-Output (($state -split '<!-- ARCHIVE -->',2)[0].Trim())
Write-Output "Workspace: $root"
$safe='safe.directory='+$root.Replace('\','/')
if (Get-Command git -ErrorAction SilentlyContinue) {
    & git -C $root -c $safe --no-optional-locks log -1 --format='HEAD %h'
    $changes=@(& git -C $root -c $safe --no-optional-locks status -sb --untracked-files=normal)
    if ($LASTEXITCODE -eq 0) {
        Write-Output "$($changes[0]) | pending paths: $($changes.Count-1)"
    } else { Write-Warning 'Inspect Git status manually.' }
}
if (($sections[-1] -split '\n')[-1] -notlike 'ادامه از*') {
    Write-Warning 'Incomplete checkpoint. Compare previous block and local edits.'
    Write-Output $sections[-2]
}
Write-Output $sections[-1]
