param([switch]$InspectLocal,[switch]$InspectTmdb,[switch]$InspectFinal,[switch]$Summary)
$ErrorActionPreference='Stop'
if(([int]$InspectLocal.IsPresent+[int]$InspectTmdb.IsPresent+[int]$InspectFinal.IsPresent+[int]$Summary.IsPresent) -gt 1){throw 'Choose one read-only phase.'}
Push-Location (Split-Path -Parent $PSScriptRoot)
$tokenTouched=$false
try{
    if($InspectTmdb){
        & python -B scripts/external_integration_v2_preflight.py --tmdb-prerequisites
        if($LASTEXITCODE -ne 0){throw 'Pinned sources/local preflight not ready; no token read.'}
        $existed=Test-Path -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN'
        $before=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','Process');$tokenTouched=$true
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){$env:APP_TMDB_READACCESSTOKEN=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','User')}
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){throw 'Configure the existing TMDB token privately; no request made.'}
        & python -B scripts/external_integration_v2_preflight.py --inspect-tmdb
    }elseif($InspectLocal){& python -B scripts/external_integration_v2_preflight.py --inspect-local}
    elseif($InspectFinal){& python -B scripts/external_integration_v2_preflight.py --inspect-final}
    elseif($Summary){& python -B scripts/external_integration_v2_preflight.py --summary}
    else{& python -B scripts/external_integration_v2_preflight.py}
    if($LASTEXITCODE -ne 0){throw 'Preflight stopped; preserve receipts, no retry. Details withheld.'}
}finally{
    if($tokenTouched){if($existed){Set-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -Value $before}else{Remove-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -ErrorAction SilentlyContinue}}
    Pop-Location
}
