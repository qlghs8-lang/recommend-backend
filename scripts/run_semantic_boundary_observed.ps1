param([switch]$Run)
$ErrorActionPreference = 'Stop'
$previousLaunch = $env:SEMANTIC_BOUNDARY_OBSERVED_LAUNCH
$temporaryKey = $false
$secureKey = $null
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    & python -B scripts/semantic_boundary_observed.py --prepare
    if ($LASTEXITCODE -ne 0) { throw 'Observed preparation blocked; preserve the plan and journal.' }
    if (-not $Run) { return }
    if ([string]::IsNullOrWhiteSpace($env:CHAT_EVAL_OPENAI_API_KEY)) {
        $secureKey = Read-Host 'Dedicated evaluation key (hidden; never paste into chat)' -AsSecureString
        $env:CHAT_EVAL_OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
        $temporaryKey = $true
    }
    $env:SEMANTIC_BOUNDARY_OBSERVED_LAUNCH = 'SEMANTIC_BOUNDARY_OBSERVED_V1_EXPLICIT'
    & python -B scripts/semantic_boundary_observed.py --run
    if ($LASTEXITCODE -ne 0) { throw 'Observed run stopped; no automatic retry or resume.' }
} finally {
    if ($temporaryKey) { Remove-Item Env:CHAT_EVAL_OPENAI_API_KEY -ErrorAction SilentlyContinue }
    $env:SEMANTIC_BOUNDARY_OBSERVED_LAUNCH = $previousLaunch
    if ($null -ne $secureKey) { $secureKey.Dispose() }
    Pop-Location
}
