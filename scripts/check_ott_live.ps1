param([switch]$Run, [switch]$Recheck)
$ErrorActionPreference = 'Stop'
$previousModel = $env:AI_MODEL
$previousDomains = $env:APP_AI_WEBSEARCHALLOWEDDOMAINS
$previousPilotKey = $env:OTT_PILOT_API_KEY
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $env:AI_MODEL = [Environment]::GetEnvironmentVariable('AI_MODEL', 'User')
    $env:APP_AI_WEBSEARCHALLOWEDDOMAINS = [Environment]::GetEnvironmentVariable('APP_AI_WEBSEARCHALLOWEDDOMAINS', 'User')
    if ($Run) { $env:OTT_PILOT_API_KEY = [Environment]::GetEnvironmentVariable('OPENAI_API_KEY', 'User') }
    $pilotArguments = @('-B', 'scripts/ott_live_readiness.py')
    if ($Recheck) { $pilotArguments += '--recheck' }
    if ($Run) { $pilotArguments += '--run' }
    & python @pilotArguments
    if ($LASTEXITCODE -ne 0) { throw 'OTT pilot stopped. Preserve report/journal; do not retry automatically. Key value withheld.' }
} finally {
    $env:AI_MODEL = $previousModel
    $env:APP_AI_WEBSEARCHALLOWEDDOMAINS = $previousDomains
    $env:OTT_PILOT_API_KEY = $previousPilotKey
    Pop-Location
}
