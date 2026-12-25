$ErrorActionPreference='Stop'
$email=(Read-Host 'Guest email to revoke').Trim().ToLowerInvariant()
if(!$email){throw 'Missing email'}
$key=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($email))).ToLowerInvariant()
$path=Join-Path $PSScriptRoot "runtime/demo-guests/$key"
$grant=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json
if($grant.invitation -notmatch '^[a-f0-9]{64}$'){throw 'Invalid grant'}
Remove-Item -LiteralPath $path
$headers=@{'x-lab-key'=(Get-Content "$PSScriptRoot/runtime/desk.key" -Raw).Trim()}
Invoke-RestMethod "http://127.0.0.1:8765/v1/invite/$($grant.invitation)/revoke" -NoProxy -Method Post -Headers $headers -Body '' | Select-Object active
