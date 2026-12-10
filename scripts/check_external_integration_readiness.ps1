param([switch]$InspectLocal,[switch]$InspectTmdb,[switch]$InspectBindings,[switch]$Summary)
$ErrorActionPreference='Stop'
if(([int]$InspectLocal.IsPresent+[int]$InspectTmdb.IsPresent+[int]$InspectBindings.IsPresent+[int]$Summary.IsPresent) -gt 1){throw 'Choose one read-only check.'}
$existed=Test-Path -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN'
$before=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','Process')
Push-Location (Split-Path -Parent $PSScriptRoot)
try{
    if($InspectTmdb){
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){$env:APP_TMDB_READACCESSTOKEN=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','User')}
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){throw 'Configure the existing TMDB token privately; no request made.'}
        & python -B scripts/external_integration_readiness.py --inspect-tmdb
    }elseif($InspectLocal){& python -B scripts/external_integration_readiness.py --inspect-local}
    elseif($InspectBindings){& python -B scripts/external_integration_readiness.py --inspect-bindings}
    elseif($Summary){& python -B scripts/external_integration_readiness.py --summary}
    else{& python -B scripts/external_integration_readiness.py}
    if($LASTEXITCODE -ne 0){throw 'Readiness stopped; preserve receipts. Values withheld, no automatic retry.'}
}finally{
    if($existed){Set-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -Value $before}else{Remove-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -ErrorAction SilentlyContinue}
    Pop-Location
}
