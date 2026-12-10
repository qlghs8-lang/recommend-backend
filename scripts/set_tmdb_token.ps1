$ErrorActionPreference = 'Stop'
$secureToken = $null
$plainToken = $null
try {
    $secureToken = Read-Host 'Paste TMDB API Read Access Token (hidden), then press Enter' -AsSecureString
    $plainToken = [System.Net.NetworkCredential]::new('', $secureToken).Password
    if ($plainToken -notmatch '^[A-Za-z0-9._-]{20,4096}$') {
        throw 'Token format is invalid. User environment was not changed. Use API Read Access Token, not a URL.'
    }
    [Environment]::SetEnvironmentVariable('APP_TMDB_READACCESSTOKEN', $plainToken, 'User')
    $configured = -not [string]::IsNullOrWhiteSpace([Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN', 'User'))
    Write-Output "TMDB token configured=$configured (value hidden; backend activation unchanged)"
} finally {
    $plainToken = $null
    if ($null -ne $secureToken) { $secureToken.Dispose() }
}
