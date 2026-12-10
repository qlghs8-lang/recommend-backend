"""Single canonical approved-run entry and durable request permits. No provider transport or key lookup."""
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import argparse
import hashlib
import json
from pathlib import Path
import re
import threading
import time
import uuid
import external_integration as preparation
import external_integration_readiness as readiness

CANONICAL = Path('C:/Users/jaehyeon/recommend-backend')
LEASE_PATH = 'target/external-integration-authorized-v1'
CAP = Decimal('1.50')
SCOPE = 'EXTERNAL_INTEGRATION_FIXED_11_V1'


def durable(path, value, mode='x'):
    with path.open(mode,encoding='utf-8') as stream:
        stream.write(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
        stream.flush()
        import os
        os.fsync(stream.fileno())


@dataclass(frozen=True)
class Permit:
    owner: str
    sequence: int
    kind: str


class CanonicalLease:
    """Internal building block; approved_entry is the only operational caller and fixes its directory."""
    def __init__(self, directory, scenarios, clock=time.monotonic):
        self.directory=Path(directory);self.scenarios=scenarios;self.clock=clock;self.started=clock()
        self.owner=uuid.uuid4().hex;self.mutex=threading.RLock();self.sequence=0;self.head='0'*64
        self.index=0;self.current=None;self.turn_kinds=[];self.output=0;self.pending=None;self.sent=set()
        self.stopped=False;self.reserved=Decimal('0');self.window=[];self.calls={'CLASSIFY':0,'WEB':0}
        self.directory.mkdir(parents=True,exist_ok=True)
        try:
            durable(self.directory/'run.lock',{'owner':self.owner,'scope':SCOPE,'state':'CLAIMED_NO_REQUESTS'})
            self.event('CLAIMED',{})
        except (OSError,ValueError):
            self.stopped=True
            raise preparation.PreparationError('RUN_ALREADY_CLAIMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        row=dict(sequence=self.sequence,owner=self.owner,stage=stage,scenario=self.current['id'] if self.current else None,
                 previousSha256=self.head,reservedUsd=str(self.reserved),actualBilling='UNKNOWN',**values)
        body=json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
        try:durable(self.directory/'journal.jsonl',row,'x' if self.sequence==0 else 'a')
        except (OSError,ValueError):
            self.stopped=True
            raise preparation.PreparationError('DURABLE_JOURNAL_FAILED') from None
        self.head=hashlib.sha256(body).hexdigest();self.sequence+=1

    def require(self, condition, reason):
        if not condition:
            self.stopped=True
            self.event('STOPPED_REVIEW_REQUIRED',{'reason':reason})
            raise preparation.PreparationError(reason)

    def begin(self, scenario):
        with self.mutex:
            self.require(not self.stopped and self.current is None and self.index<len(self.scenarios),'RUN_STOPPED_OR_ACTIVE')
            self.require(scenario==self.scenarios[self.index],'SCENARIO_DRIFT')
            self.current=scenario;self.turn_kinds=[];self.output=0;self.event('PREPARED',{})

    def reserve(self, kind):
        with self.mutex:
            self.require(not self.stopped and self.current is not None and self.pending is None,'RUN_STOPPED_OR_PENDING')
            expected=['CLASSIFY']+(['WEB'] if self.current['purpose'] else [])
            self.require(len(self.turn_kinds)<len(expected) and kind==expected[len(self.turn_kinds)],'UNEXPECTED_REQUEST_KIND')
            elapsed=self.clock()-self.started;self.require(0<=elapsed<900,'RUN_DEADLINE')
            self.window=[t for t in self.window if self.clock()-t<60]
            self.require(len(self.window)<6,'RATE_LIMIT')
            self.require(self.calls['CLASSIFY']<11 if kind=='CLASSIFY' else self.calls['WEB']<5,'REQUEST_COUNT')
            cost=Decimal('0.02') if kind=='CLASSIFY' else Decimal('0.23')
            self.require(self.reserved+cost<=CAP,'RESERVATION_CAP')
            self.reserved+=cost;self.calls[kind]+=1;self.window.append(self.clock());self.turn_kinds.append(kind)
            permit=Permit(self.owner,self.sequence,kind);self.pending=permit
            self.event('RESERVED_BEFORE_DISPATCH',{'kind':kind,'permit':permit.sequence})
            return permit

    def dispatch(self, permit, transport):
        with self.mutex:
            self.require(not self.stopped and self.pending==permit and permit.owner==self.owner and permit.sequence not in self.sent,'PERMIT_INVALID_OR_REPLAYED')
            self.sent.add(permit.sequence);self.event('DISPATCHED',{'kind':permit.kind,'permit':permit.sequence})
        try:result=transport()
        except Exception:
            with self.mutex:
                self.stopped=True;self.event('REMOTE_OUTCOME_UNKNOWN',{'reason':'TRANSPORT_FAILED_DETAILS_WITHHELD'})
            raise preparation.PreparationError('REMOTE_OUTCOME_UNKNOWN_NO_RETRY') from None
        with self.mutex:
            self.require(not self.stopped,'RUN_STOPPED')
            valid=isinstance(result,dict) and set(result)=={'status','inputTokens','outputTokens','totalTokens','billableSearches'}
            self.require(valid,'USAGE_UNKNOWN')
            valid=(result['status']=='completed' and all(type(result[k]) is int and result[k]>=0 for k in ('inputTokens','outputTokens','totalTokens','billableSearches'))
                   and result['totalTokens']==result['inputTokens']+result['outputTokens'] and result['inputTokens']<=(50000 if permit.kind=='CLASSIFY' else 1050000)
                   and result['outputTokens']<=800-self.output and result['billableSearches']==(1 if permit.kind=='WEB' else 0))
            self.require(valid,'RESPONSE_USAGE_OR_SEARCH_LIMIT')
            self.output+=result['outputTokens'];self.pending=None;self.event('RECEIVED',result)
            return result

    def finish(self, source_review=None):
        with self.mutex:
            expected=2 if self.current and self.current['purpose'] else 1
            self.require(not self.stopped and self.current is not None and self.pending is None and len(self.turn_kinds)==expected,'TURN_NOT_COMPLETE')
            if self.current['purpose']:
                self.require(source_review in {'SUPPORTED','SAFE_ABSTENTION','UNVERIFIABLE'},'SOURCE_REVIEW_REQUIRED')
                self.event('SOURCE_REVIEWED',{'assessment':source_review,'humanCertification':'PENDING'})
            self.event('TURN_FINISHED',{});self.index+=1;self.current=None


def validate_approval(approval, source_hash, readiness_hash, current_time=None):
    fields={'scope','explicitPaidExecution','sourceManifestSha256','readinessSha256','approvedAt','expiresAt',
            'overallLimitUsd','confirmedSpendUsd','unresolvedReservationsUsd','newCapUsd','budgetReconciled','checks'}
    if set(approval)!=fields or approval['scope']!=SCOPE or approval['explicitPaidExecution'] is not True:
        raise preparation.PreparationError('EXPLICIT_PAID_EXECUTION_APPROVAL_REQUIRED')
    if approval['sourceManifestSha256']!=source_hash or approval['readinessSha256']!=readiness_hash:
        raise preparation.PreparationError('APPROVAL_EVIDENCE_DRIFT')
    start=datetime.fromisoformat(approval['approvedAt']);end=datetime.fromisoformat(approval['expiresAt'])
    current_time=current_time or datetime.now(timezone.utc)
    if start.tzinfo is None or end.tzinfo is None or not start<=current_time<end or not 0<(end-start).total_seconds()<=1800:
        raise preparation.PreparationError('APPROVAL_EXPIRED_OR_INVALID')
    values=[]
    for key in ('overallLimitUsd','confirmedSpendUsd','unresolvedReservationsUsd','newCapUsd'):
        if not isinstance(approval[key],str) or not re.fullmatch(r'\d+(?:\.\d{1,9})?',approval[key]):
            raise preparation.PreparationError('BUDGET_NOT_RECONCILED')
        values.append(Decimal(approval[key]))
    limit,spent,unknown,new=values
    if approval['budgetReconciled'] is not True or limit!=Decimal('5') or new!=CAP or spent+unknown+new>limit:
        raise preparation.PreparationError('BUDGET_NOT_RECONCILED')
    required={'currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection'}
    if set(approval['checks'])!=required or any(v!='READY' for v in approval['checks'].values()):
        raise preparation.PreparationError('EXECUTION_PREREQUISITES_UNVERIFIED')


def approved_entry(root, approval_path, driver=None):
    """No caller-selected run folder, no key read. Returns a single-owner lease only after every gate."""
    if root.resolve()!=CANONICAL.resolve():
        raise preparation.PreparationError('APPROVED_RUN_REQUIRES_WORKING_CHECKOUT')
    readiness.check_sources(root)
    report_path=root/readiness.BASE/'readiness-v1.json';report=preparation.read_json(report_path)
    if report.get('status')!='PUBLIC_PREFLIGHT_READY' or any(v!='READY' for v in report.get('checks',{}).values()):
        raise preparation.PreparationError('PUBLIC_PREFLIGHT_BLOCKED_NO_KEY_READ')
    current=datetime.now(timezone.utc);observed=datetime.fromisoformat(report['observedAt'])
    if observed.tzinfo is None or not 0<=(current-observed).total_seconds()<=1800:
        raise preparation.PreparationError('READINESS_STALE')
    expected_evidence={'local-v1/report.json','tmdb-v1/report.json','bindings-v1/report.json'}
    if set(report['evidenceSha256'])!=expected_evidence:raise preparation.PreparationError('READINESS_EVIDENCE_DRIFT')
    for rel,expected in report['evidenceSha256'].items():
        if rel not in expected_evidence or preparation.sha(root/readiness.BASE/rel)!=expected:
            raise preparation.PreparationError('READINESS_EVIDENCE_DRIFT')
    approval=preparation.read_json(approval_path)
    validate_approval(approval,preparation.sha(root/readiness.BASE/'source-v1.json'),preparation.sha(report_path))
    # Actual SDK/MySQL execution must be connected in a separately pinned driver before claiming a paid run.
    # This module deliberately provides no remote API callback and cannot create such a certificate itself.
    expected_driver=root/'scripts/external_integration_live_driver.py'
    manifest=preparation.read_json(root/readiness.BASE/'source-v1.json')
    if driver is None or not callable(driver) or not hasattr(driver,'__code__') or Path(driver.__code__.co_filename).resolve()!=expected_driver.resolve() or 'scripts/external_integration_live_driver.py' not in manifest['sourceSha256']:
        raise preparation.PreparationError('LIVE_DRIVER_NOT_CONNECTED_NO_KEY_READ')
    lease=CanonicalLease(CANONICAL/LEASE_PATH,preparation.protocol(root)['scenarios'])
    return driver(lease)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--approved-entry',type=Path)
    args=parser.parse_args(argv)
    try:
        if args.approved_entry:approved_entry(preparation.ROOT,args.approved_entry)
        print(json.dumps({'status':'DISABLED_NO_PAID_EXECUTION','openAiCalls':0,'newReservations':0}));return 0
    except (OSError,ValueError,KeyError,TypeError,preparation.PreparationError) as error:
        code=str(error) if isinstance(error,preparation.PreparationError) else 'ENTRY_BLOCKED_DETAILS_WITHHELD'
        print(json.dumps({'status':'BLOCKED','reason':code,'openAiCalls':0,'newReservations':0}));return 2


if __name__=='__main__':raise SystemExit(main())
