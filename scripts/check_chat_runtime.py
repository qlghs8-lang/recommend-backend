"""Current local HTTP checks linked to immutable, historical model evidence.

Human decisions belong to the user. This command issues no deployment or paid grant.
"""
from pathlib import Path
import argparse
import re
import uuid
import chat_quality_provider as A
import chat_quality_connection as X
import isolated_http_chat_smoke as H

Q=A.Q;B=A.B;V=A.V;P=H.P
ROOT=Path(__file__).resolve().parents[1]
CANONICAL=Path('C:/Users/jaehyeon/recommend-backend')
WORK='target/chat-runtime-checks-20261211'
QUALITY='docs/evaluation/chat-quality-connection-result-v1.json'
SOURCES=('scripts/check_chat_runtime.py','scripts/test_check_chat_runtime.py','docs/AI_CHAT_RUNTIME_CHECKS_2026-12-11.md')
INPUTS=tuple(sorted(set(SOURCES)|set(A.SOURCES)|{H.SOURCE,P.SOURCE,'scripts/isolated_http_chat_smoke.py',
 'scripts/isolated_chat_smoke.py','scripts/isolated_evidence_review.py','scripts/isolated_evidence_build.py',
 'scripts/isolated_evidence_contract.py','scripts/prepare_chat_quality_review.py','scripts/chat_quality_sdk_mock.py',
 'scripts/chat_quality_pilot_plan.py','scripts/isolated_evidence_build_plan.json'}))


class Rejected(ValueError):pass


def need(value):
    if not value:raise Rejected('RUNTIME_CHECK_REJECTED')


def pinned(root,relative,pin):
    need(isinstance(pin,str)and re.fullmatch('[a-f0-9]{64}',pin))
    raw=Q.read(root,relative);Q.exact(Q.sha(raw),pin)
    return Q.decode(raw)


def inputs():return {rel:Q.sha(Q.read(ROOT,rel))for rel in INPUTS}


def verify_live(root,quality_pin):
    """No execution and no expiry refresh; review an already consumed historical run."""
    summary=pinned(root,QUALITY,quality_pin)
    for key,value in dict(protocol='CHAT_QUALITY_CONNECTION_RESULT_V1',status='PASS_CONNECTION_AND_SELECTED_PILOT_CONTRACT',
        origin='PROVIDER',executionAuthority='CONSUMED_BOUND_SESSION_APPROVAL',replayAllowed=False,paidExecutionApprovedForAnotherRun=False,
        liveReady=False,serviceDatabaseAccessed=False,productChanged=False,frontendChanged=False,model='gpt-6-luna',serviceTier='default',
        selectedCases=3,selectedTurns=4,selectedTurnsRecorded=4,unselectedTurns=17,countBilling='UNKNOWN',actualBilling='UNKNOWN').items():Q.exact(summary[key],value)
    directory=summary['actualReady'];need(isinstance(directory,str)and re.fullmatch(A.WORK+'/ready-[a-f0-9]{32}',directory))
    actual=Q.local(root,directory);files=B.hashes(B.tree(actual),8*1024*1024,64*1024*1024)
    Q.exact(files,summary['actualReadyFiles'])
    plan=pinned(root,directory+'/execution-plan.json',summary['planSha256'])
    Q.exact(plan['kind'],'EXECUTION_PLAN');Q.exact(plan['offlineVerified'],True)
    # Model evidence belongs to its working source set; Eclipse has its own release.
    need(set(plan['sourceSha256'])==set(A.binding()['sourceSha256']))
    Q.exact(plan['sourceSha256'],{rel:Q.sha(Q.read(root,rel))for rel in plan['sourceSha256']})
    Q.exact(summary['sourceSha256'],{rel:plan['sourceSha256'][rel]for rel in A.SOURCES})
    probe=pinned(root,directory+'/connectivity-report.json',summary['connectionReportSha256'])
    A.validate_connection(probe,summary['planSha256'],probe['finishedAtMillis'])
    Q.exact(X.recover(actual/'connection-journal',probe)['status'],'RECORDED')
    journal=A.journal(actual/'provider-journal',plan,origin='PROVIDER',plan_pin=summary['planSha256'],approval_pin=summary['approvalSha256'])
    Q.exact(journal['status'],'COMPLETE');Q.exact(journal['stopCode'],None)
    Q.exact([turn['status']for turn in journal['selectedTurns']],['RECORDED']*4)
    review=pinned(root,directory+'/provider-review.json',summary['providerReviewSha256'])
    Q.exact(review['processOutcome'],0);Q.exact(review['evidence'],journal)
    Q.exact(journal['lastSha256'],summary['providerJournalLastSha256'])
    rows=[Q.decode(B.read(path))for _,path in sorted(B.tree(actual/'provider-journal').items())]
    turns=[dict(turnIndex=row['payload']['turnIndex'],selectedContentIds=row['payload']['selectedContentIds'],
        answer=row['payload']['answer'],usage=row['payload']['usage'])for row in rows if row['type']=='TURN_RECORDED']
    Q.exact(turns,summary['turns'])
    for key,value in dict(connectionCountAttempts=probe['countAttempts'],connectionGenerationAttempts=probe['generationAttempts'],
        pilotCountAttempts=journal['countAttempts'],pilotGenerationAttempts=journal['generationAttempts'],
        actualCountAttempts=probe['countAttempts']+journal['countAttempts'],actualGenerationAttempts=probe['generationAttempts']+journal['generationAttempts'],
        actualToolCalls=sum(row['type']=='TOOL_ATTEMPTED'for row in rows)).items():Q.exact(summary[key],value)
    consent=pinned(root,directory+'/session-consent.json',summary['consentSha256'])
    approval=pinned(root,directory+'/approval.json',summary['approvalSha256'])
    clearance=pinned(root,directory+'/clearance.json',summary['clearanceSha256'])
    started=rows[0]['payload']['startedAtMillis'];X.consent(consent,summary['planSha256'],started)
    Q.exact(approval['planSha256'],summary['planSha256']);Q.exact(approval['clearanceSha256'],summary['clearanceSha256'])
    Q.exact(approval['countBillingRiskAccepted'],True);Q.exact(approval['connectivityReportSha256'],summary['connectionReportSha256'])
    Q.exact(clearance['countBilling'],'UNKNOWN');Q.exact(clearance['planSha256'],summary['planSha256'])
    A.integer(started);A.integer(approval['issuedAtMillis']);A.integer(approval['expiresAtMillis'])
    need(approval['issuedAtMillis']<=started<approval['expiresAtMillis'])
    return dict(status='HISTORICAL_SELECTED_CONTRACT_VERIFIED',qualitySha256=quality_pin,ready=directory,
        planSha256=summary['planSha256'],journalLastSha256=journal['lastSha256'],files=len(files),selectedTurns=4,
        unselectedTurns=17,previousCountAttempts=summary['actualCountAttempts'],previousGenerationAttempts=summary['actualGenerationAttempts'],
        executionAuthority='NONE',evidenceIsHistorical=True,modelEvidenceSource='WORKING_CHECKOUT'),summary


def verify_local(summary):
    label=B.CHECKOUTS[ROOT];row=summary['offlineEvidence'][label]
    need(re.fullmatch(r'target/chat-quality-connection-20261211/checks-[0-9]+\.json',row['checks']))
    checks=pinned(ROOT,row['checks'],row['checksSha256'])
    Q.exact(checks['status'],'PASS_CONNECTION_POLICY_AND_PREPARATION')
    for key,value in dict(pythonTests=95,failures=0,errors=0,skipped=0,run=row['run'],resultSha256=row['resultSha256']).items():Q.exact(checks[key],value)
    dry=A.verify_dry_run(row['run'],row['resultSha256'])
    Q.exact(dry['origin'],'MOCK_SDK');Q.exact(dry['actualExternalCalls'],0)
    live_plan=pinned(CANONICAL,summary['actualReady']+'/execution-plan.json',summary['planSha256'])
    differences=sorted(rel for rel,pin in live_plan['sourceSha256'].items()if dry['sourceSha256'].get(rel)!=pin)
    return dict(run=row['run'],resultSha256=row['resultSha256'],release=dry['release'],priorPythonTests=95,
        evidenceFiles=len(dry['artifacts']),currentPinnedInputs=len(dry['sourceSha256']),
        historicalModelInputSetMatchesCurrentCheckout=not differences,historicalSourceDifferenceNames=differences)


def check(quality_pin,checker_pin,*,enabled=False):
    need(enabled is True);phase='IDENTITY';run=None
    try:
        need(ROOT in B.CHECKOUTS and ROOT==A.ROOT==H.ROOT==V.ROOT)
        Q.exact(Q.sha(Q.read(ROOT,SOURCES[0])),checker_pin)
        before=inputs();phase='LIVE_EVIDENCE';live,summary=verify_live(CANONICAL,quality_pin)
        Q.exact(Q.sha(Q.read(ROOT,QUALITY)),quality_pin)
        phase='LOCAL_EVIDENCE';local=verify_local(summary)
        parent=B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True);run=B.safe(parent/uuid.uuid4().hex);run.mkdir()
        X.durable_write(run/'attempt.json',dict(status='STARTED',qualitySha256=quality_pin,checkerSha256=checker_pin,
            inputSha256=before,executionAuthority='NONE',actualExternalCalls=0))
        phase='HTTP_CHECKS';release=local['release']
        http=H.smoke(release['manifestSha256'],release['planSha256'],release['receiptSha256'],
            before[H.SOURCE],before[P.SOURCE],enabled=True)
        Q.exact(http['httpChecks'],H.EXPECTED);Q.exact(http['executionAuthority'],'NONE')
        Q.exact(http['actualExternalCalls'],0);Q.exact(http['serviceDatabaseAccessed'],False)
        phase='POST_REVIEW';Q.exact(inputs(),before)
        live_after,summary_after=verify_live(CANONICAL,quality_pin);Q.exact(live_after,live);Q.exact(summary_after,summary)
        Q.exact(verify_local(summary_after),local)
        http_raw=Q.read(ROOT,http['run']+'/result.json');Q.exact(Q.decode(http_raw),http)
        result=dict(protocol='CHAT_RUNTIME_CHECK_V1',status='TECHNICAL_CHECKS_PASSED',checkout=B.CHECKOUTS[ROOT],
            run=run.relative_to(ROOT).as_posix(),inputSha256=before,checkerSha256=checker_pin,qualitySha256=quality_pin,
            historicalModelEvidence=live,localEvidence=local,httpRun=http['run'],httpResultSha256=Q.sha(http_raw),
            httpChecks=H.EXPECTED,executionAuthority='NONE',paidExecutionApproved=False,liveReady=False,
            actualExternalCalls=0,serviceDatabaseAccessed=False,credentialsPersisted=False,
            userTasks=dict(qualityReview='USER',billingConfirmation='USER',manualAcceptance='USER'),
            humanReview='PENDING_USER',humanReviewBlocksDevelopment=False,actualBilling='UNKNOWN',countBilling='UNKNOWN',
            limitations=['ISOLATED_H2_AND_FAKE_PROVIDER_HTTP','HISTORICAL_LIVE_MODEL_SCOPE_FOUR_TURNS','PRODUCTION_ENVIRONMENT_NOT_TESTED'])
        X.durable_write(run/'result.json',result);return result
    except Exception:
        if run is not None:X.durable_write(run/'failure.json',dict(status='FAILED',phase=phase,executionAuthority='NONE',actualExternalCalls=0))
        raise Rejected('RUNTIME_CHECK_'+phase)from None


def main(argv=None):
    parser=argparse.ArgumentParser(description='Read-only evidence review and isolated local HTTP checks; no paid calls.')
    parser.add_argument('--verify',action='store_true');parser.add_argument('--quality-sha256');parser.add_argument('--checker-sha256')
    args=parser.parse_args(argv)
    if not args.verify:
        print('{"status":"CHAT_RUNTIME_CHECK_DISABLED","actualExternalCalls":0}');return 0
    if not args.quality_sha256 or not args.checker_sha256:parser.error('--verify requires both independently supplied SHA-256 pins')
    try:
        result=check(args.quality_sha256,args.checker_sha256,enabled=True)
        print(Q.encode(dict(status=result['status'],run=result['run'],httpRequests=result['httpChecks']['httpRequests'],
            humanReviewOwner='USER',actualExternalCalls=0)).decode());return 0
    except Rejected as error:print(Q.encode(dict(status='FAILED',failureCode=str(error),actualExternalCalls=0)).decode());return 1


if __name__=='__main__':raise SystemExit(main())
