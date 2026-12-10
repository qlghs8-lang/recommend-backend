param([switch]$ApproveReadOnly,[switch]$InspectLocal,[switch]$InspectTmdb,[switch]$InspectFinal,[switch]$Summary)
$ErrorActionPreference='Stop'
if(([int]$ApproveReadOnly.IsPresent+[int]$InspectLocal.IsPresent+[int]$InspectTmdb.IsPresent+[int]$InspectFinal.IsPresent+[int]$Summary.IsPresent) -gt 1){throw 'Choose one phase.'}
Push-Location (Split-Path -Parent $PSScriptRoot)
$tokenTouched=$false
try{
    if($InspectTmdb){
        & python -B scripts/external_integration_v2_refresh.py --tmdb-prerequisites
        if($LASTEXITCODE -ne 0){throw 'Reviewed read-only scope/local preflight required; no token read.'}
        $existed=Test-Path -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN'
        $before=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','Process');$tokenTouched=$true
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){$env:APP_TMDB_READACCESSTOKEN=[Environment]::GetEnvironmentVariable('APP_TMDB_READACCESSTOKEN','User')}
        if([string]::IsNullOrWhiteSpace($env:APP_TMDB_READACCESSTOKEN)){throw 'Configure the TMDB token privately; no request made.'}
        & python -B scripts/external_integration_v2_refresh.py --inspect-tmdb
    }elseif($ApproveReadOnly){& python -B scripts/external_integration_v2_refresh.py --approve-readonly}
    elseif($InspectLocal){& python -B scripts/external_integration_v2_refresh.py --inspect-local}
    elseif($InspectFinal){& python -B scripts/external_integration_v2_refresh.py --inspect-final}
    elseif($Summary){& python -B scripts/external_integration_v2_refresh.py --summary}
    else{& python -B scripts/external_integration_v2_refresh.py}
    if($LASTEXITCODE -ne 0){throw 'Refresh stopped; preserve receipts, no retry. Details withheld.'}
}finally{
    if($tokenTouched){if($existed){Set-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -Value $before}else{Remove-Item -LiteralPath 'Env:APP_TMDB_READACCESSTOKEN' -ErrorAction SilentlyContinue}}
    Pop-Location
}
