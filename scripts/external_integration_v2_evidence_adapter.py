"""Pinned adapter for the reviewed 23:59 read-only audit. Disabled without explicit paid approval."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
import os
from pathlib import Path
import subprocess
import threading
import external_integration_v2_driver as D

ROOT=D.ROOT
P=D.P
O=D.preflight
B=D.bridge
require=B.require
SCOPE='EXTERNAL_INTEGRATION_FIXED_11_V2_EVIDENCE_V1'
BASE='target/external-integration-v2-evidence-adapter-20261202'
MANIFEST='prepared-v2.json'
AUDIT='target/external-v2-revalidation-20261201'
ACCOUNT='target/external-v2-account-recheck-20261201/live/report.json'
# Reviewed observations, never regenerated or relabelled as a paid approval.
ANCHORS={AUDIT+'/prepared.json':'faf1559f719f553dc52f97c9d4584c393fc9d8b32c38b8a1bb1372d31beee08d',
         AUDIT+'/live/readiness.json':'d4baf0e2d99307622cb8ef0fdf12bb1a5e78ae694dd780582d2a9a84484d9b98',
         ACCOUNT:'192df9fc2785ebd861cd8c915f2e6d77b8430e769be3a435fd5871df2199eb79'}
FILES=('scripts/external_integration_v2_evidence_adapter.py',
       'scripts/test_external_integration_v2_evidence_adapter.py',
       'scripts/run_external_integration_v2_evidence.ps1',
       'scripts/start_backend_with_user_env.ps1',
       'docs/AI_EXTERNAL_INTEGRATION_V2_EVIDENCE_ADAPTER_2026-12-02.md')
PRIVATE=('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JWT_SECRET',
         'INTEGRATION_V2_OWNER_EMAIL','INTEGRATION_V2_OWNER_PASSWORD',
         'INTEGRATION_V2_OTHER_EMAIL','INTEGRATION_V2_OTHER_PASSWORD')


def audit_integrity(root):
    D.check(root)
    for rel,h in ANCHORS.items():require(P.sha(root/rel)==h,'REVIEWED_EVIDENCE_DRIFT_NO_REPIN')
    prep=P.read_json(root/AUDIT/'prepared.json')
    require(prep['protocol']=='EXPLICIT_READ_ONLY_REVALIDATION_V1' and prep['maxTmdbGets']==4
            and prep['maxDatabaseBatches']==2 and prep['openAiCalls']==prep['serviceDatabaseWrites']==0
            and prep['paidExecutionApproved'] is False and prep['paidAdapterImplemented'] is False
            and prep['driverManifestSha256']==P.sha(root/D.BASE/'prepared-v1.json')
            and prep['priorReadinessSha256']==P.sha(root/D.REFRESH/'readiness-v1.json'),'AUDIT_PARENT_OR_SCOPE_DRIFT')
    # Absolute local dependencies were fixed in the reviewed audit preparation; no code is imported from it.
    require(len(prep['filesSha256'])>100,'AUDIT_RUNTIME_PINS_REQUIRED')
    for path,h in prep['filesSha256'].items():require(P.sha(Path(path))==h,'AUDIT_RUNTIME_DRIFT')
    r=P.read_json(root/AUDIT/'live/readiness.json')
    require(r['preparationSha256']==P.sha(root/AUDIT/'prepared.json') and set(r['evidenceSha256'])==
            {'local-initial/report.json','tmdb/report.json','local-final/report.json'},'AUDIT_EVIDENCE_SET')
    for rel,h in r['evidenceSha256'].items():require(P.sha(root/AUDIT/'live'/rel)==h,'AUDIT_REPORT_DRIFT')
    remote=P.read_json(root/AUDIT/'live/tmdb/report.json')
    require(type(remote['tmdbGets']) is int and remote['tmdbGets']==r['tmdbGets']==4,'AUDIT_GET_COUNT')
    markers=list((root/AUDIT/'live/tmdb').glob('attempt-*.lock'))
    require(len(markers)==4,'AUDIT_RECEIPTS_REQUIRED')
    receipt_times=[]
    for i,kind in enumerate(('SEARCH','TV:261145','MOVIE:1667198','MOVIE:1154154'),1):
        m=P.read_json(root/AUDIT/'live/tmdb'/f'attempt-{i}.lock')
        require(set(m)=={'sequence','kind','reservedAt'} and type(m['sequence']) is int
                and m['sequence']==i and m['kind']==kind,'AUDIT_RECEIPT_SCOPE')
        receipt_times.append(datetime.fromisoformat(m['reservedAt']))
    first=P.read_json(root/AUDIT/'live/local-initial/report.json')
    require(datetime.fromisoformat(first['observedAt'])<=receipt_times[0] and receipt_times==sorted(receipt_times)
            and receipt_times[-1]<=datetime.fromisoformat(remote['finishedAt']),'AUDIT_RECEIPT_ORDER')
    return r


def snapshot(root):
    audit_integrity(root)
    receipts={p.relative_to(root).as_posix():P.sha(p) for p in sorted((root/AUDIT/'live/tmdb').glob('attempt-*.lock'))}
    return dict(scope=SCOPE,status='PREPARED_NOT_APPROVED',sourceSha256={p:P.sha(root/p) for p in FILES},
                driverManifestSha256=P.sha(root/D.BASE/'prepared-v1.json'),reviewedEvidenceSha256=ANCHORS,
                receiptSha256=receipts,paidExecutionApproved=False,liveReady=False)


def prepare(root=ROOT):
    O.OLD.working_only(root)
    data=snapshot(root);p=root/BASE/MANIFEST
    if p.exists():require(P.read_json(p)==data,'ADAPTER_DRIFT_NO_REPIN')
    else:O.write(p,data)
    return data


def check(root=ROOT):
    require(P.read_json(root/BASE/MANIFEST)==snapshot(root),'ADAPTER_DRIFT_NO_REPIN')


def validate_readiness(root):
    check(root)
    r=P.read_json(root/AUDIT/'live/readiness.json')
    require(r['status']=='READ_ONLY_REVALIDATION_READY_NO_PAID_ADAPTER' and r['maxTmdbGets']==4
            and r['databaseBatches']==2 and r['openAiCalls']==r['serviceDatabaseWrites']==0
            and r['paidExecutionApproved'] is False and r['paidAdapterImplemented'] is False
            and r['liveReady'] is False,'AUDIT_HISTORICAL_SCOPE_CHANGED')
    first=P.read_json(root/AUDIT/'live/local-initial/report.json')
    last=P.read_json(root/AUDIT/'live/local-final/report.json')
    remote=P.read_json(root/AUDIT/'live/tmdb/report.json')
    require(all(v=='READY' for v in O.local_checks(first).values()) and all(v=='READY' for v in O.local_checks(last).values())
            and O.facts(first)==O.facts(last),'AUDIT_LOCAL_FACTS')
    stamps=[first['observedAt'],remote['finishedAt'],last['observedAt'],r['observedAt']]
    stamps += [row['fetchedAt'] for row in [*remote['tvCandidates'],remote['movie']]]
    stamps += [P.read_json(root/AUDIT/'live/tmdb'/f'attempt-{i}.lock')['reservedAt'] for i in range(1,5)]
    require(r['initialObservedAt']==first['observedAt'] and all(O.fresh(s) for s in stamps),'AUDIT_STALE_NO_KEY_READ')
    times=[datetime.fromisoformat(s) for s in stamps[:4]]
    require(times==sorted(times) and times[-1]<=O.now(),'AUDIT_EVENT_ORDER')
    a=P.read_json(root/ACCOUNT)
    require(a['status']=='ACCOUNT_AUTH_READINESS_PASS' and a['accountIds']==[16,17]
            and all(type(i) is int for i in a['accountIds']) and a['loginStatuses']==[200,200]
            and a['authenticatedMissingRoomStatuses']==[404,404] and a['unauthenticatedStatus']==401
            and a['jwtSignatureMatchesExistingApplication'] is True and a['distinctServerValidatedAccountIds'] is True
            and a['applicationWriteEndpointsCalled']==a['openAiCalls']==a['tmdbCalls']==a['newLiveReservations']==0
            and a['paidExecutionApproved'] is False,'ACCOUNT_AUTH_EVIDENCE_INVALID')
    return r,a['accountIds']


def validate_approval(a,root):
    r,accounts=validate_readiness(root)
    require(a.get('scope')==SCOPE and a.get('readinessDirectory')==AUDIT and a.get('accountIds')==accounts
            and all(type(i) is int for i in a['accountIds'])
            and a.get('adapterManifestSha256')==P.sha(root/BASE/MANIFEST)
            and a.get('driverManifestSha256')==P.sha(root/D.BASE/'prepared-v1.json')
            and a.get('accountEvidenceSha256')==P.sha(root/ACCOUNT),'ADAPTER_APPROVAL_BINDING')
    fields={'adapterManifestSha256','driverManifestSha256','accountEvidenceSha256','readinessDirectory','accountIds'}
    normalized={k:v for k,v in a.items() if k not in fields};normalized['scope']=B.ledger.SCOPE
    B.ledger.validate_approval(normalized,P.sha(root/AUDIT/'prepared.json'),P.sha(root/AUDIT/'live/readiness.json'))
    require(Decimal(a['confirmedSpendUsd'])>=Decimal('0.94'),'CONFIRMED_SPEND_BELOW_USER_BASELINE')
    return accounts


def prerequisites(root,approval_path):
    O.OLD.working_only(root)
    check(root)
    return validate_approval(P.read_json(approval_path),root)


def approved_entry(root,approval_path):
    accounts=prerequisites(root,approval_path)
    scenarios=P.read_json(root/O.prepared.review.FIXTURE)['scenarios']
    # Same global, permanent one-run slot as v1 and v2. Never a new paid directory.
    lease=B.ledger.CanonicalLease(O.OLD.CANONICAL/B.ledger.LEASE_PATH,scenarios)
    B.ledger.durable(lease.directory/'v2-evidence-binding.json',dict(scope=SCOPE,
                     approvalSha256=P.sha(approval_path),adapterManifestSha256=P.sha(root/BASE/MANIFEST),
                     driverManifestSha256=P.sha(root/D.BASE/'prepared-v1.json')))
    return launch_paid(root,lease,accounts,approval_path)


def child_environment(session):
    child=dict(os.environ)
    for name in ('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS'):
        child.pop(name,None)
    child['INTEGRATION_V2_BRIDGE']='http://127.0.0.1:'+str(session.port)
    child['INTEGRATION_V2_SESSION']=session.secret
    return child


def launch_paid(root,lease,accounts,approval_path):
    server=None;worker=None
    try:
        values={n:os.environ.get(n,'') for n in PRIVATE}
        lease.require(all(v.strip() for v in values.values()),'PRIVATE_EXECUTION_CONFIGURATION_REQUIRED')
        session=B.Session(lease,lease.scenarios,B.RemoteTransport(values['OPENAI_API_KEY'],values['APP_TMDB_READACCESSTOKEN']),'APPROVED',accounts)
        # Maven may compile again. Recheck both old bytecode pins and all new approval/evidence gates before bootstrap.
        session.hello_hook=lambda:prerequisites(root,approval_path)
        server=B.server(session);session.port=server.server_port
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        with (lease.directory/'driver.log').open('x',encoding='utf-8') as log:
            result=subprocess.run([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIntegrationV2DriverCheck',
                                   '-Dexternal.driver.v2.run=APPROVED_V2','test'],cwd=root,env=child_environment(session),
                                  stdout=log,stderr=subprocess.STDOUT,timeout=960)
        require(result.returncode==0 and lease.index==11 and not lease.stopped and lease.calls=={'CLASSIFY':11,'WEB':5}
                and str(lease.reserved)=='1.37' and lease.current is None and lease.pending is None,'DRIVER_STOPPED_REVIEW_REQUIRED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW',calls=lease.calls,reservedUsd=str(lease.reserved),humanReview='PENDING',actualBilling='UNKNOWN')
    except Exception:
        lease.stopped=True;lease.event('DRIVER_STOPPED_REVIEW_REQUIRED',{'reason':'DETAILS_WITHHELD_NO_RESUME'})
        raise P.PreparationError('DRIVER_STOPPED_REVIEW_REQUIRED') from None
    finally:
        if server:server.shutdown();server.server_close()
        if worker:worker.join(timeout=5)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    g.add_argument('--prepare',action='store_true');g.add_argument('--check',action='store_true')
    g.add_argument('--readiness',action='store_true');g.add_argument('--validate-approval',type=Path)
    g.add_argument('--approved-entry',type=Path);g.add_argument('--live',action='store_true');a=p.parse_args(argv)
    try:
        require(not a.live,'EXPLICIT_PAID_APPROVAL_REQUIRED')
        if a.prepare:prepare();status='ADAPTER_PREPARED_NOT_APPROVED'
        elif a.check:check();status='ADAPTER_PINS_UNCHANGED'
        elif a.readiness:validate_readiness(ROOT);status='AUDIT_FRESH_PAID_APPROVAL_STILL_REQUIRED'
        elif a.validate_approval:prerequisites(ROOT,a.validate_approval);status='APPROVAL_VALID_NO_DISPATCH'
        elif a.approved_entry:print(json.dumps(approved_entry(ROOT,a.approved_entry)));return 0
        else:status='DISABLED_NO_KEY_READ_NO_REQUESTS'
        print(json.dumps(dict(status=status,openAiCalls=0,newLiveReservations=0)));return 0
    except (P.PreparationError,OSError,ValueError,KeyError,TypeError):
        print('{"status":"ADAPTER_BLOCKED_NO_RETRY_DETAILS_WITHHELD"}');return 2


if __name__=='__main__':raise SystemExit(main())
