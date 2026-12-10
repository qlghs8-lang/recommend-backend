param([string]$ApprovalPath)
$ErrorActionPreference='Stop'
$adapterRoot=Split-Path -Parent $PSScriptRoot
$adapterScript=Join-Path $PSScriptRoot 'external_integration_v2_evidence_adapter.py'
if([string]::IsNullOrWhiteSpace($ApprovalPath)){
    & python -B $adapterScript
    exit $LASTEXITCODE
}
$adapterApproval=(Resolve-Path -LiteralPath $ApprovalPath -ErrorAction Stop).Path
$adapterNames=@('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JWT_SECRET','INTEGRATION_V2_OWNER_EMAIL','INTEGRATION_V2_OWNER_PASSWORD','INTEGRATION_V2_OTHER_EMAIL','INTEGRATION_V2_OTHER_PASSWORD')
$adapterBefore=@{};$adapterPresent=@{};$adapterValue=$null
Push-Location $adapterRoot
try {
    # All public gates pass before reading any private setting. Validation creates no paid claim.
    & python -B $adapterScript --validate-approval $adapterApproval
    if($LASTEXITCODE -ne 0){throw 'Approval or evidence gate blocked.'}
    foreach($adapterName in $adapterNames){
        $adapterPresent[$adapterName]=Test-Path -LiteralPath ('Env:'+$adapterName)
        $adapterBefore[$adapterName]=[Environment]::GetEnvironmentVariable($adapterName,'Process')
    }
    . (Join-Path $PSScriptRoot 'start_backend_with_user_env.ps1') -CheckOnly | Out-Null
    foreach($adapterName in $adapterNames){
        $adapterValue=[Environment]::GetEnvironmentVariable($adapterName,'User')
        if([string]::IsNullOrWhiteSpace($adapterValue)){$adapterValue=$adapterBefore[$adapterName]}
        if($adapterName -eq 'JWT_SECRET' -and [string]::IsNullOrWhiteSpace($adapterValue)){
            $adapterValue=Get-BackendLaunchJwt -ProjectRoot $adapterRoot
        }
        if([string]::IsNullOrWhiteSpace($adapterValue)){throw 'Private execution configuration missing; values withheld.'}
        [Environment]::SetEnvironmentVariable($adapterName,$adapterValue,'Process');$adapterValue=$null
    }
    & python -B $adapterScript --approved-entry $adapterApproval
    if($LASTEXITCODE -ne 0){throw 'Execution blocked or stopped; preserve evidence, no retry.'}
} catch {
    Write-Output '{"status":"PRIVATE_LAUNCHER_BLOCKED_OR_STOPPED_NO_RETRY"}'
    exit 2
} finally {
    foreach($adapterName in $adapterBefore.Keys){
        if($adapterPresent[$adapterName]){Set-Item -LiteralPath ('Env:'+$adapterName) -Value $adapterBefore[$adapterName]}
        else{Remove-Item -LiteralPath ('Env:'+$adapterName) -ErrorAction SilentlyContinue}
    }
    $adapterValue=$null;$adapterBefore.Clear();Pop-Location
}
