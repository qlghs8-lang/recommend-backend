param([switch]$Run)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$previousLaunch = $env:SEMANTIC_BOUNDARY_LIVE_LAUNCH
$temporaryKey = $false
$secureKey = $null
Push-Location $projectRoot
try {
    & python -B scripts/semantic_boundary_live.py --prepare
    if ($LASTEXITCODE -ne 0) { throw 'Preparation blocked. Preserve artifacts; do not retry a started run.' }
    if (-not $Run) { return }
    if ([string]::IsNullOrWhiteSpace($env:CHAT_EVAL_OPENAI_API_KEY)) {
        $secureKey = Read-Host 'Dedicated evaluation API key (hidden; never paste into chat)' -AsSecureString
        $env:CHAT_EVAL_OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
        $temporaryKey = $true
    }
    $env:SEMANTIC_BOUNDARY_LIVE_LAUNCH = 'SEMANTIC_BOUNDARY_V1_EXPLICIT'
    & python -B scripts/semantic_boundary_live.py --run
    if ($LASTEXITCODE -ne 0) { throw 'Evaluation stopped. Preserve the canonical journal; no automatic retry.' }
} finally {
    if ($temporaryKey) { Remove-Item Env:CHAT_EVAL_OPENAI_API_KEY -ErrorAction SilentlyContinue }
    $env:SEMANTIC_BOUNDARY_LIVE_LAUNCH = $previousLaunch
    if ($null -ne $secureKey) { $secureKey.Dispose() }
    Pop-Location
}
