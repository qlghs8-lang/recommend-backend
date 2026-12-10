param([ValidateSet(1,2)][int]$Wave=1, [switch]$Run)
$ErrorActionPreference='Stop'
$oldModel=$env:AI_MODEL; $oldDomains=$env:APP_AI_WEBSEARCHALLOWEDDOMAINS; $oldPilotKey=$env:OTT_PILOT_API_KEY
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $env:AI_MODEL=[Environment]::GetEnvironmentVariable('AI_MODEL','User')
    $env:APP_AI_WEBSEARCHALLOWEDDOMAINS=[Environment]::GetEnvironmentVariable('APP_AI_WEBSEARCHALLOWEDDOMAINS','User')
    $arguments=@('-B','scripts/web_activation_check.py','--wave',"$Wave")
    if ($Run) { $env:OTT_PILOT_API_KEY=[Environment]::GetEnvironmentVariable('OPENAI_API_KEY','User'); $arguments+='--run' }
    & python @arguments
    if ($LASTEXITCODE -ne 0) { throw 'Closeout stopped; preserve the fixed wave and journal. No automatic replay. Key withheld.' }
} finally {
    $env:AI_MODEL=$oldModel; $env:APP_AI_WEBSEARCHALLOWEDDOMAINS=$oldDomains; $env:OTT_PILOT_API_KEY=$oldPilotKey
    Pop-Location
}
