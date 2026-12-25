$ErrorActionPreference='Stop'
$env:FENMERE_ACCESS_TEAM='old-bonus-a03a'
$env:FENMERE_ACCESS_AUD='797d85cec2afca4d1e8a4700b85e976b2016a06331259900f69c759e0c687d5e'
$env:FENMERE_ACCESS_JWKS=[IO.Path]::GetTempFileName()
try {
    $keys=Invoke-RestMethod "https://$env:FENMERE_ACCESS_TEAM.cloudflareaccess.com/cdn-cgi/access/certs" -MaximumRedirection 0 -TimeoutSec 12
    if(!$keys.keys){throw 'Missing keys'}
    $keys | ConvertTo-Json -Depth 8 | Set-Content $env:FENMERE_ACCESS_JWKS
    & "$PSScriptRoot/Start-PrivatePortal.ps1"
} finally { Remove-Item -LiteralPath $env:FENMERE_ACCESS_JWKS }
