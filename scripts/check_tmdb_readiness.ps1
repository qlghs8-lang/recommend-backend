param([switch]$Run)
$ErrorActionPreference = 'Stop'
$previousToken = $env:APP_TMDB_READACCESSTOKEN
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if ([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)) {
        $env:APP_TMDB_READACCESSTOKEN = [Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN', 'User')
    }
    if ($Run) { & python -B scripts/tmdb_readiness.py --run }
    else { & python -B scripts/tmdb_readiness.py }
    if ($LASTEXITCODE -ne 0) { throw 'TMDB readiness check stopped; no automatic retry. Token value withheld.' }
} finally {
    $env:APP_TMDB_READACCESSTOKEN = $previousToken
    Pop-Location
}
