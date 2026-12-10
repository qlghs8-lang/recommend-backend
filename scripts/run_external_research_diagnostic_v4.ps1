param([string]$ApprovalPath, [string]$ReadOnlyApprovalPath)
$ErrorActionPreference='Stop'
$v4Root=Split-Path -Parent $PSScriptRoot
$v4Script=Join-Path $PSScriptRoot 'external_research_diagnostic_v4.py'
if(-not $ApprovalPath -and -not $ReadOnlyApprovalPath){ & python -B $v4Script; exit $LASTEXITCODE }
if($ApprovalPath -and $ReadOnlyApprovalPath){ Write-Output '{"status":"SELECT_ONE_NEW_V4_APPROVAL"}'; exit 2 }
Push-Location $v4Root
try {
    $v4ReadOnly=-not [string]::IsNullOrWhiteSpace($ReadOnlyApprovalPath)
    $v4Approval=(Resolve-Path -LiteralPath $(if($v4ReadOnly){$ReadOnlyApprovalPath}else{$ApprovalPath})).Path
    $v4Validate=if($v4ReadOnly){'--validate-readonly'}else{'--validate-approval'}
    & python -B $v4Script $v4Validate $v4Approval
    if($LASTEXITCODE -ne 0){throw 'New V4 public approval gate blocked.'}
    $v4Run=if($v4ReadOnly){'--collect-readonly'}else{'--approved-entry'}
    & python -B $v4Script $v4Run $v4Approval
    if($LASTEXITCODE -ne 0){throw 'Stopped; preserve receipts and do not retry.'}
} catch {
    Write-Output '{"status":"V4_LAUNCHER_BLOCKED_OR_STOPPED_NO_RETRY"}'; exit 2
} finally { Pop-Location }
