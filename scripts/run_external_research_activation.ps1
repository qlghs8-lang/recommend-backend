param([string]$ApprovalPath, [string]$ReadOnlyApprovalPath)
$ErrorActionPreference='Stop'
$activationRoot=Split-Path -Parent $PSScriptRoot
$activationScript=Join-Path $PSScriptRoot 'external_research_activation.py'
if(-not $ApprovalPath -and -not $ReadOnlyApprovalPath){ & python -B $activationScript; exit $LASTEXITCODE }
if($ApprovalPath -and $ReadOnlyApprovalPath){ Write-Output '{"status":"SELECT_ONE_EXPLICIT_APPROVAL"}'; exit 2 }
Push-Location $activationRoot
try {
    $activationReadOnly=-not [string]::IsNullOrWhiteSpace($ReadOnlyApprovalPath)
    $activationApproval=(Resolve-Path -LiteralPath $(if($activationReadOnly){$ReadOnlyApprovalPath}else{$ApprovalPath})).Path
    $activationValidate=if($activationReadOnly){'--validate-readonly'}else{'--validate-approval'}
    & python -B $activationScript $activationValidate $activationApproval
    if($LASTEXITCODE -ne 0){throw 'Public approval or evidence gate blocked.'}
    # Python fsyncs its fixed claim before loading private settings. No environment mutation here.
    $activationRun=if($activationReadOnly){'--collect-readonly'}else{'--approved-entry'}
    & python -B $activationScript $activationRun $activationApproval
    if($LASTEXITCODE -ne 0){throw 'Stopped; preserve receipts and do not retry.'}
} catch {
    Write-Output '{"status":"ACTIVATION_LAUNCHER_BLOCKED_OR_STOPPED_NO_RETRY"}'
    exit 2
} finally { Pop-Location }
