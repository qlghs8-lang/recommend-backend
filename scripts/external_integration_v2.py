"""Immutable v2 offline preparation. No live driver, key lookup, public probe or paid lease."""
import argparse
import json
from pathlib import Path
import subprocess
import uuid
import external_integration_review_v2 as review

ROOT = Path(__file__).resolve().parents[1]
BASE = 'target/external-integration-v2-preparation-20261201'
PREPARED = BASE+'/prepared-v1.json'
TESTS = ('ExternalIntegrationV2GuardTest,ExternalIntegrationV2OfflineTest,'
         'ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest,ExternalIdentityReadinessTest')
OWN_FILES = ('scripts/external_integration_v2.py','scripts/test_external_integration_v2.py',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationV2Guard.java',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationV2GuardTest.java',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationV2OfflineTest.java',
             'src/test/java/com/example/recommend/chat/tmdb/ExternalIntegrationV2TmdbClient.java',
             'docs/AI_EXTERNAL_INTEGRATION_V2_PREPARATION_2026-12-01.md')


def snapshot(root=ROOT):
    result=review.review(root)
    frozen=review.prior.read_json(root/review.RECEIPT)
    review.require(result==frozen,'V2_REVIEW_FREEZE_REQUIRED')
    return dict(protocol='EXTERNAL_INTEGRATION_V2_OFFLINE_PREPARATION_V1',
                status='OFFLINE_PREPARED_LIVE_BLOCKED',liveDispatchImplemented=False,
                paidExecutionApproved=False,liveReady=False,
                sourceSha256={r:review.prior.sha(root/r) for r in (*OWN_FILES,*review.FILES)},
                reviewReceiptSha256=review.prior.sha(root/review.RECEIPT),
                previousPreparationSha256=result['previousPreparationSha256'],
                basisSha256=result['basisSha256'], tests=TESTS,
                actualProviderCalls=0,serviceDatabaseCalls=0,newLiveReservations=0,
                unverified=['v2PublicPreflight','v2PaidSdkMysqlDriver','currentPricing',
                            'remainingBudget','testAccounts','runtimeIdentity','originalSources','humanReview'])


def prepare(root=ROOT):
    result=snapshot(root);path=root/PREPARED
    if path.exists():review.require(review.prior.read_json(path)==result,'V2_PREPARATION_DRIFT_NO_REPIN')
    else:review.readiness.write_new(path,result)
    return result


def check(root=ROOT):
    result=snapshot(root)
    review.require(review.prior.read_json(root/PREPARED)==result,'V2_PREPARATION_DRIFT_NO_REPIN')
    return result


def offline(root=ROOT,process=subprocess.run):
    check(root)
    folder=root/BASE/('offline-'+uuid.uuid4().hex);folder.mkdir(parents=True)
    with (folder/'maven.log').open('x',encoding='utf-8') as log:
        completed=process([str(root/'mvnw.cmd'),'-o','-q','-Dtest='+TESTS,'test'],
                          cwd=root,stdout=log,stderr=subprocess.STDOUT,timeout=180)
    check(root)
    review.require(completed.returncode==0,'V2_OFFLINE_FAILED_REVIEW_LOG')
    return dict(status='OFFLINE_PASS_LIVE_BLOCKED',actualProviderCalls=0,serviceDatabaseCalls=0,
                newLiveReservations=0,log=str(folder/'maven.log'))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group()
    for name in ('prepare','check','offline','live'):group.add_argument('--'+name,action='store_true')
    args=parser.parse_args(argv)
    try:
        review.require(not args.live,'V2_LIVE_NOT_IMPLEMENTED_NO_KEY_READ')
        if args.prepare:result=prepare()
        elif args.check:result=check()
        elif args.offline:result=offline()
        else:result=dict(status='DISABLED_NO_KEY_READ',actualProviderCalls=0,serviceDatabaseCalls=0,newLiveReservations=0)
        print(json.dumps({k:v for k,v in result.items() if not k.endswith('Sha256')},ensure_ascii=True))
        return 0
    except (review.prior.PreparationError,ValueError,KeyError,OSError,subprocess.SubprocessError) as error:
        code=str(error) if isinstance(error,review.prior.PreparationError) else 'V2_PREPARATION_FAILED_DETAILS_WITHHELD'
        print(json.dumps(dict(status='BLOCKED_NO_KEY_READ',reason=code)));return 2


if __name__=='__main__':raise SystemExit(main())
