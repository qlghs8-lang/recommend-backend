param([switch]$Run)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$temporaryKey = $false
$secureKey = $null
$previousLaunch = $env:EVIDENCE_EVAL_LIVE_LAUNCH
Push-Location -LiteralPath $projectRoot
try {
    # Merge stderr in cmd so Windows PowerShell cannot turn harmless JVM stderr into a terminating error.
    $PSNativeCommandUseErrorActionPreference = $false
    & $env:ComSpec /d /c '.\mvnw.cmd -o -Dtest=EvidenceResponsibilityEvaluationAcceptanceTest -DevidenceResponsibilityV1=false test 2>&1'
    if ($LASTEXITCODE -ne 0) { throw 'Read-only preflight failed.' }
    $readiness = Get-Content -Raw -LiteralPath 'target/evidence-responsibility-live-20261129/readiness.json' | ConvertFrom-Json
    $readiness | Select-Object protocol,status,liveRequested,keyRead,providerCalls,qualityAccepted | ConvertTo-Json
    if (-not $Run) { return }
    if ($readiness.status -ne 'READY_FOR_EXPLICIT_RUN') { throw 'Review pricing, inputs, prior reservations and existing journal before a new run.' }
    if ([string]::IsNullOrWhiteSpace($env:CHAT_EVAL_OPENAI_API_KEY)) {
        $secureKey = Read-Host 'Dedicated evaluation API key (hidden; never paste into chat)' -AsSecureString
        if ($secureKey.Length -eq 0) { throw 'A dedicated evaluation key is required.' }
        $env:CHAT_EVAL_OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $secureKey).Password
        $temporaryKey = $true
    }
    $env:EVIDENCE_EVAL_LIVE_LAUNCH = 'EVIDENCE_RESPONSIBILITY_V1_EXPLICIT'
    # Java rechecks current price/history/inputs, then locks the single shared journal before START/RESERVE.
    & $env:ComSpec /d /c '.\mvnw.cmd -o -Dtest=EvidenceResponsibilityEvaluationAcceptanceTest -DevidenceResponsibilityV1=true test 2>&1'
    if ($LASTEXITCODE -ne 0) { throw 'Evaluation stopped. Preserve the shared journal; do not retry automatically.' }
} finally {
    if ($temporaryKey) { Remove-Item Env:CHAT_EVAL_OPENAI_API_KEY -ErrorAction SilentlyContinue }
    if ($null -eq $previousLaunch) { Remove-Item Env:EVIDENCE_EVAL_LIVE_LAUNCH -ErrorAction SilentlyContinue }
    else { $env:EVIDENCE_EVAL_LIVE_LAUNCH = $previousLaunch }
    if ($null -ne $secureKey) { $secureKey.Dispose() }
    Pop-Location
}
