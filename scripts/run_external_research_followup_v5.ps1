param([string]$ApprovalPath, [string]$ReadOnlyApprovalPath)
$ErrorActionPreference='Stop'
$v5Root=Split-Path -Parent $PSScriptRoot
$v5Script=Join-Path $PSScriptRoot 'external_research_followup_v5.py'
if(-not $ApprovalPath -and -not $ReadOnlyApprovalPath){ & python -B $v5Script; exit $LASTEXITCODE }
if($ApprovalPath -and $ReadOnlyApprovalPath){ Write-Output '{"status":"SELECT_ONE_NEW_V5_APPROVAL"}'; exit 2 }
Push-Location $v5Root
try {
    $v5ReadOnly=-not [string]::IsNullOrWhiteSpace($ReadOnlyApprovalPath)
    $v5Approval=(Resolve-Path -LiteralPath $(if($v5ReadOnly){$ReadOnlyApprovalPath}else{$ApprovalPath})).Path
    $v5Validate=if($v5ReadOnly){'--validate-readonly'}else{'--validate-approval'}
    & python -B $v5Script $v5Validate $v5Approval
    if($LASTEXITCODE -ne 0){throw 'New V5 public approval gate blocked.'}
    $v5Run=if($v5ReadOnly){'--collect-readonly'}else{'--approved-entry'}
    & python -B $v5Script $v5Run $v5Approval
    if($LASTEXITCODE -ne 0){throw 'Stopped; preserve receipts and do not retry.'}
} catch {
    Write-Output '{"status":"V5_LAUNCHER_BLOCKED_OR_STOPPED_NO_RETRY"}'; exit 2
} finally { Pop-Location }
