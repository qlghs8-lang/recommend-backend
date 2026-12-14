"""One explicitly approved connectivity probe, then at most one existing pilot.

No network/key access at import or by default. Unknown count billing stays unknown.
"""
from pathlib import Path
from decimal import Decimal
import http.client
import os
import time
import chat_quality_provider as A

Q=A.Q;need=A.need
RESERVATION='0.00035200'
COUNT=dict(model='gpt-6-luna',input='Reply with exactly OK.',reasoning=dict(effort='none'))
BODY=dict(COUNT,max_output_tokens=128,store=False,service_tier='default')
CONSENT_KEYS={'decision','planSha256','userInstruction','countBillingRiskAccepted','combinedCeilingUsd',
              'maxCountAttempts','maxGenerationAttempts','issuedAtMillis','expiresAtMillis'}


class Stop(ValueError):
    def __init__(self,code):super().__init__(code);self.code=code


def durable_write(path,value):
    path=A.B.safe(path);raw=A.canonical(value);need(len(raw)<=65536)
    with path.open('xb')as target:
        target.write(raw);target.flush();os.fsync(target.fileno())


def python_environment():
    # Python rechecks the sealed release; shutil.which must find Git before its own clean child environment.
    import shutil
    git=shutil.which('git');need(git is not None)
    environment=A.B.environment();environment['PATH']=str(Path(git).resolve().parent)
    return environment


def consent(value,plan_pin,now):
    need(isinstance(value,dict)and set(value)==CONSENT_KEYS)
    for key,expected in dict(decision='APPROVE_CONNECTION_THEN_ONE_PILOT',planSha256=plan_pin,
        countBillingRiskAccepted=True,combinedCeilingUsd='0.20',maxCountAttempts=10,maxGenerationAttempts=10).items():Q.exact(value[key],expected)
    need(isinstance(value['userInstruction'],str)and 0<len(value['userInstruction'])<=200)
    issued=value['issuedAtMillis'];expires=value['expiresAtMillis'];A.integer(issued);A.integer(expires)
    need(issued<=now<expires and expires-issued<=86400000)


def preflight(relative,plan_pin,consent_relative,consent_pin,now=None):
    need(A.ROOT==Path('C:/Users/jaehyeon/recommend-backend'))
    directory=Q.local(A.ROOT,relative);need(directory.parent==A.ROOT/A.WORK and A.re.fullmatch('ready-[a-f0-9]{32}',directory.name))
    raw=A.B.read(directory/'execution-plan.json');Q.exact(Q.sha(raw),plan_pin);plan=Q.decode(raw)
    need(plan['kind']=='EXECUTION_PLAN'and plan['offlineVerified']is True)
    Q.exact(plan['sourceSha256'],A.binding()['sourceSha256']);Q.exact(plan['connectivityReservationUsd'],RESERVATION)
    need(A.B.read(directory/'binding.json')==raw)
    consent_path=Q.local(A.ROOT,consent_relative);need(consent_path==directory/'session-consent.json')
    auth_raw=A.B.read(consent_path);Q.exact(Q.sha(auth_raw),consent_pin);auth=Q.decode(auth_raw)
    now=int(time.time()*1000)if now is None else now;consent(auth,plan_pin,now)
    A.integer(plan['pricingCheckedAtMillis']);need(0<=now-plan['pricingCheckedAtMillis']<86400000)
    A.verify_dry_run(plan['dryRun'],plan['dryRunResultSha256'])
    return directory,plan,auth


def _response(value):
    if not isinstance(value,dict):raise Stop('INVALID_RESPONSE')
    output=value.get('output');text=''
    if isinstance(output,list):
        for item in output:
            if not isinstance(item,dict)or item.get('type')!='message':raise Stop('UNEXPECTED_OUTPUT')
            for part in item.get('content',[]):
                if not isinstance(part,dict)or part.get('type')!='output_text'or not isinstance(part.get('text'),str):raise Stop('UNEXPECTED_OUTPUT')
                text+=part['text'];need(len(text)<=512)
    else:raise Stop('INVALID_RESPONSE')
    usage=value.get('usage')
    if isinstance(usage,dict):usage={k:usage.get(k)for k in ('input_tokens','output_tokens','total_tokens')}
    return dict(model=value.get('model'),serviceTier=value.get('service_tier'),status=value.get('status'),usage=usage,text=text.strip())


def _protocol(directory,plan_pin,consent_pin,transport,*,origin,check=lambda:None):
    """Transport injection exists only here for offline tests; public entry fixes HTTPS."""
    need(origin in ('PROVIDER','MOCK_HTTP'));directory=A.B.safe(directory);directory.mkdir()
    previous='0'*64;sequence=0;last='';counted=0;counts=0;generations=0;started=time.monotonic()
    def event(kind,payload):
        nonlocal previous,sequence,last
        sequence+=1;row=dict(sequence=sequence,type=kind,payload=payload,previousSha256=previous)
        row['sha256']=A.digest(row);durable_write(directory/f'{sequence:06d}.json',row);previous=row['sha256'];last=kind
    def remaining(cap):
        check();left=30-(time.monotonic()-started)
        if left<=0:raise Stop('DEADLINE')
        return min(cap,left)
    response=None;code=None
    event('RESERVED',dict(protocol='CHAT_QUALITY_CONNECTION_V1',origin=origin,planSha256=plan_pin,consentSha256=consent_pin,
        reservationUsd=RESERVATION,countPayload=COUNT,generationPayload=BODY,countBilling='UNKNOWN',actualBilling='UNKNOWN'))
    try:
        timeout=remaining(3);event('COUNT_ATTEMPTED',dict(attempt=1));counts=1
        status,value=transport('/v1/responses/input_tokens',COUNT,timeout)
        if status!=200:raise Stop('AUTH_OR_ACCESS'if status in (401,403)else 'COUNT_HTTP_ERROR')
        if not isinstance(value,dict)or value.get('object')!='response.input_tokens':raise Stop('INVALID_COUNT')
        counted=value.get('input_tokens');A.integer(counted,1,1024)
        event('COUNT_RECORDED',dict(inputTokens=counted))
        timeout=remaining(20);event('GENERATION_ATTEMPTED',dict(attempt=1));generations=1
        status,value=transport('/v1/responses',BODY,timeout)
        if status!=200:raise Stop('AUTH_OR_ACCESS'if status in (401,403)else 'GENERATION_HTTP_ERROR')
        response=_response(value);event('RESPONSE_RECORDED',response)
        remaining(30)
        report=dict(protocol='CHAT_QUALITY_CONNECTION_V1',origin=origin,status='PASS_CONNECTION_PROBE',planSha256=plan_pin,
            model=response['model'],serviceTier=response['serviceTier'],countAttempts=counts,generationAttempts=generations,
            countedInput=counted,usage=response['usage'],text=response['text'],reservationUsd=RESERVATION,countBilling='UNKNOWN',
            actualBilling='UNKNOWN',finishedAtMillis=int(time.time()*1000))
        # The same strict receipt validator is used by real pilot preflight. Mock never becomes provider evidence.
        A.validate_connection(dict(report,origin='PROVIDER'),plan_pin,int(time.time()*1000))
        if response['status']!='completed':raise Stop('INCOMPLETE_RESPONSE')
        event('PROBE_ENDED',dict(status='PASS_CONNECTION_PROBE',reservationRetained=True,reportSha256=A.digest(report)))
        return report
    except Exception as error:
        code=error.code if isinstance(error,Stop)else 'VALIDATION_OR_TRANSPORT_ERROR'
        uncertain=last in ('COUNT_ATTEMPTED','GENERATION_ATTEMPTED')
        event('PROBE_FAILED',dict(failureCode=code,outcomeUnknown=uncertain,reservationRetained=True))
        return dict(protocol='CHAT_QUALITY_CONNECTION_V1',origin=origin,status='OUTCOME_UNKNOWN'if uncertain else 'FAILED',
            countAttempts=counts,generationAttempts=generations,failureCode=code,reservationUsd=RESERVATION,
            reservationRetained=True,countBilling='UNKNOWN',actualBilling='UNKNOWN',replayAllowed=False)


def recover(directory,report=None):
    """Read-only crash/tamper review; never submits requests or releases reservations."""
    try:
        paths=A.B.tree(directory);need(paths and len(paths)<=7)
        previous='0'*64;types=[];rows=[]
        allowed=['RESERVED','COUNT_ATTEMPTED','COUNT_RECORDED','GENERATION_ATTEMPTED','RESPONSE_RECORDED','PROBE_ENDED']
        for index,name in enumerate(sorted(paths),1):
            need(name==f'{index:06d}.json');raw=A.B.read(paths[name],65536);row=Q.decode(raw)
            need(raw==A.canonical(row));need(set(row)=={'sequence','type','payload','previousSha256','sha256'})
            Q.exact(row['sequence'],index);Q.exact(row['previousSha256'],previous)
            Q.exact(row['sha256'],A.digest({k:v for k,v in row.items()if k!='sha256'}));previous=row['sha256']
            kind=row['type'];need(not types or types[-1]not in ('PROBE_ENDED','PROBE_FAILED'))
            need(kind=='PROBE_FAILED'and index>1 or index<=len(allowed)and kind==allowed[index-1])
            types.append(kind);rows.append(row)
        first=rows[0]['payload'];need(first['protocol']=='CHAT_QUALITY_CONNECTION_V1'and first['origin']in ('PROVIDER','MOCK_HTTP'))
        Q.exact(first['countPayload'],COUNT);Q.exact(first['generationPayload'],BODY);Q.exact(first['reservationUsd'],RESERVATION)
        ended=types[-1]=='PROBE_ENDED'
        if ended and report is not None:
            Q.exact(rows[-1]['payload'],dict(status='PASS_CONNECTION_PROBE',reservationRetained=True,reportSha256=A.digest(report)))
            Q.exact(report['origin'],first['origin']);Q.exact(report['planSha256'],first['planSha256'])
            Q.exact(report['countedInput'],rows[2]['payload']['inputTokens'])
            response=rows[4]['payload']
            for key in ('model','serviceTier','usage','text'):Q.exact(report[key],response[key])
            Q.exact(response['status'],'completed')
        return dict(status='RECORDED'if ended else 'INCOMPLETE_OR_FAILED_NO_REPLAY',events=len(types),
            uncertain=types[-1]in ('COUNT_ATTEMPTED','GENERATION_ATTEMPTED'),reservationRetained=True,replayAllowed=False,lastSha256=previous)
    except (ValueError,KeyError,TypeError,OSError):
        return dict(status='CORRUPT_OR_TAMPERED_NO_REPLAY',reservationRetained=True,replayAllowed=False)


def probe(relative,plan_pin,consent_relative,consent_pin,*,enabled=False):
    need(enabled is True);directory,plan,auth=preflight(relative,plan_pin,consent_relative,consent_pin)
    release=plan['release'];A.V.review(release['manifestSha256'],release['planSha256'],release['receiptSha256'],enabled=True)
    locks=A.B.safe(A.ROOT/A.WORK/'connection-locks');locks.mkdir(exist_ok=True)
    durable_write(locks/('consent-'+consent_pin+'.lock'),dict(planSha256=plan_pin,consentSha256=consent_pin))
    # The first key value access happens only after the externally pinned consent and durable common claim.
    key=os.environ.get('OPENAI_API_KEY');need(isinstance(key,str)and bool(key))
    def check():
        need(int(time.time()*1000)<auth['expiresAtMillis'])
        Q.exact(plan['sourceSha256'],A.binding()['sourceSha256'])
    def transport(path,body,timeout):
        need(path in ('/v1/responses/input_tokens','/v1/responses'))
        conn=http.client.HTTPSConnection('api.openai.com',443,timeout=timeout)
        try:
            conn.request('POST',path,body=A.canonical(body),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
            response=conn.getresponse();status=response.status
            if status!=200:return status,None
            raw=response.read(65537);need(len(raw)<=65536)
            return status,Q.decode(raw)
        finally:conn.close()
    report=_protocol(directory/'connection-journal',plan_pin,consent_pin,transport,origin='PROVIDER',check=check)
    durable_write(directory/'connectivity-report.json',report)
    return report


def permit_pilot(relative,plan_pin,consent_relative,consent_pin,*,enabled=False):
    """Derive one pilot authorization from this session's already approved complete scope."""
    need(enabled is True);directory,plan,auth=preflight(relative,plan_pin,consent_relative,consent_pin)
    report_raw=A.B.read(directory/'connectivity-report.json');report=Q.decode(report_raw);now=int(time.time()*1000)
    A.validate_connection(report,plan_pin,now);need(recover(directory/'connection-journal',report)['status']=='RECORDED')
    need(Decimal(RESERVATION)+Decimal('0.05289680')<=Decimal(auth['combinedCeilingUsd']))
    clearance=dict(planSha256=plan_pin,accountAccess='VERIFIED',countBilling='UNKNOWN',pricing='VERIFIED',checkedAtMillis=now)
    durable_write(directory/'clearance.json',clearance);clearance_pin=Q.sha(A.B.read(directory/'clearance.json'))
    approval=dict(decision='APPROVE_SINGLE_RUN',planSha256=plan_pin,clearanceSha256=clearance_pin,issuedAtMillis=now,
        expiresAtMillis=auth['expiresAtMillis'],countBillingRiskAccepted=True,connectivityReportSha256=Q.sha(report_raw))
    durable_write(directory/'approval.json',approval);approval_pin=Q.sha(A.B.read(directory/'approval.json'))
    A.provider_preflight(relative,plan_pin,clearance_pin,approval_pin)
    return clearance_pin,approval_pin


def execute_probe(relative,plan_pin,consent_relative,consent_pin,*,enabled=False):
    """A hard parent-process deadline also bounds HTTP header/body trickle stalls."""
    need(enabled is True);directory,_,_=preflight(relative,plan_pin,consent_relative,consent_pin)
    locks=A.B.safe(A.ROOT/A.WORK/'connection-launch-locks');locks.mkdir(exist_ok=True)
    durable_write(locks/('consent-'+consent_pin+'.lock'),dict(planSha256=plan_pin,consentSha256=consent_pin))
    import subprocess,sys
    environment=python_environment();need(bool(os.environ.get('OPENAI_API_KEY')));environment['OPENAI_API_KEY']=os.environ['OPENAI_API_KEY']
    try:
        result=subprocess.run([sys.executable,'-B',str(Path(__file__)),'--probe',str(relative),plan_pin,str(consent_relative),consent_pin],
            cwd=A.ROOT,env=environment,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=60,check=False)
        outcome=result.returncode
    except subprocess.TimeoutExpired:outcome='PROCESS_TIMEOUT'
    if (directory/'connectivity-report.json').is_file():report=Q.decode(A.B.read(directory/'connectivity-report.json'))
    else:report=dict(status='OUTCOME_UNKNOWN',reservationRetained=True,replayAllowed=False,actualBilling='UNKNOWN')
    review=dict(processOutcome=outcome,report=report,recovery=recover(directory/'connection-journal',report if report.get('status')=='PASS_CONNECTION_PROBE'else None))
    durable_write(directory/'connection-process-review.json',review);return review


if __name__=='__main__':
    import sys
    if len(sys.argv)==6 and sys.argv[1]=='--probe':probe(*sys.argv[2:],enabled=True)
    else:print('{"status":"CONNECTION_PROBE_DISABLED","actualExternalCalls":0}')
