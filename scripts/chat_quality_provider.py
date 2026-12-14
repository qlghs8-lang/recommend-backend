"""Bounded evaluation SDK adapter, durable journal review and complete offline preparation.

Default CLI is disabled. dry_run is explicit and uses fixed fake HTTP/H2 only.
Provider consent/clearance and secrets are never read by the offline path.
"""
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import re
import uuid
import time
from datetime import datetime
import chat_quality_sdk_mock as M
import chat_quality_pilot_plan as P
import prepare_chat_quality_review as Q
import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V
import isolated_chat_smoke as S

ROOT=Path(__file__).resolve().parents[1]
WORK='target/chat-quality-provider-adapter-20261211'
PACKET='docs/evaluation/chat-quality-execution-packet-v1.json'
PACKET_PIN='c8ebc04350936b264714093054edf02196c823392f1032715e092c1cae1ec756'
JAVA=('scripts/java/QualityProviderSession.java','scripts/java/ChatQualityProviderDriver.java')
SOURCES=(*JAVA,'scripts/chat_quality_provider.py','scripts/test_chat_quality_provider.py','docs/AI_CHAT_QUALITY_PROVIDER_ADAPTER_2026-12-11.md',
 'scripts/chat_quality_connection.py','scripts/test_chat_quality_connection.py','docs/AI_CHAT_QUALITY_CONNECTION_2026-12-11.md')
FAULTS={**M.FAULTS,'LATE_ROUTE':'UNEXPECTED_ROUTE','PAYLOAD_DRIFT':'SOURCE_OR_PAYLOAD_DRIFT',
        'AFTER_COUNT_DEADLINE':'DEADLINE','GENERATION_TIMEOUT':'PROVIDER_ERROR'}
KINDS={
 'RUN_STARTED':'origin protocol planSha256 approvalSha256 fixtureSha256 model serviceTier startedAtMillis adapterSha256',
 'TURN_STARTED':'turnIndex visible','CLASSIFICATION_RECORDED':'turnIndex route requests comparison',
 'CANDIDATES_RECORDED':None,'TOOL_ATTEMPTED':'request name arguments','TOOL_RECORDED':'request name result',
 'RESERVED':None,'COUNT_ATTEMPTED':'request','COUNT_RECORDED':'request inputTokens latencyNanos',
 'GENERATION_ATTEMPTED':'request','RESPONSE_RECORDED':None,'PRODUCT_VALIDATED':'request kind',
 'FAILED':'request turnIndex failureCode reservationRetained','OUTCOME_UNKNOWN':'request turnIndex failureCode reservationRetained',
 'TURN_RECORDED':'turnIndex answer selectedContentIds catalogGrounded usage','TURN_FAILED':'turnIndex failureCode',
 'TURN_NOT_RUN':'turnIndex','RUN_ENDED':'reservedUsd requests stopped semanticQuality humanReview'}
KINDS['RUN_ENDED']+=' finishedAtMillis'
KINDS['FAILED_BEFORE_REQUEST']='turnIndex failureCode reservationRetained'

def need(ok):
    if not ok:raise ValueError('PROVIDER_EVIDENCE_REJECTED')

def canonical(value):return (json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def integer(value,low=0,high=10**18):need(type(value)is int and low<=value<=high)


def journal(directory, binding, *, operation=None, origin='MOCK_SDK',plan_pin=None,approval_pin=None):
    """Verify complete/partial evidence without writes, retries, or reservation refunds."""
    directory=B.safe(Path(directory).resolve());paths=B.tree(directory)
    need(paths and len(paths)<=300 and all(re.fullmatch(r'[0-9]{6}\.json',n) for n in paths))
    names=sorted(paths);need(names==[f'{i:06d}.json' for i in range(1,len(names)+1)])
    previous='0'*64;events=[];requests={};turns={};count_attempts=generation_attempts=0;tools=0;reserved=Decimal(0)
    output={};ended=False;active_turn=-1;failure=None
    for number,name in enumerate(names,1):
        raw=B.read(paths[name],524288);row=Q.decode(raw)
        need(set(row)=={'sequence','type','payload','previousSha256','sha256'})
        Q.exact(row['sequence'],number);Q.exact(row['previousSha256'],previous)
        bare={k:v for k,v in row.items() if k!='sha256'};Q.exact(row['sha256'],digest(bare));need(raw==canonical(row));previous=row['sha256']
        kind=row['type'];need(kind in KINDS and isinstance(row['payload'],dict) and not ended);data=row['payload'];shape=KINDS[kind]
        if shape is not None:need(set(data)==set(shape.split()))
        if kind=='RUN_STARTED':
            need(number==1);Q.exact(data['origin'],origin);Q.exact(data['protocol'],'CHAT_QUALITY_PROVIDER_EVIDENCE_V1')
            need(origin in ('MOCK_SDK','PROVIDER'))
            if origin=='PROVIDER':need(plan_pin is not None and approval_pin is not None)
            Q.exact(data['planSha256'],plan_pin or digest(binding));Q.exact(data['fixtureSha256'],binding['fixtureSha256'])
            Q.exact(data['model'],'gpt-6-luna');Q.exact(data['serviceTier'],'default')
            Q.exact(data['adapterSha256'],binding['adapterSha256']);integer(data['startedAtMillis'])
            if operation is not None:Q.exact(data['approvalSha256'],digest({'dryOperation':operation}))
            if approval_pin is not None:Q.exact(data['approvalSha256'],approval_pin)
        else:need(events and events[0]['type']=='RUN_STARTED')
        if kind=='TURN_STARTED':
            integer(data['turnIndex'],0,3);Q.exact(data['turnIndex'],active_turn+1);need(failure is None)
            active_turn=data['turnIndex'];need(active_turn not in turns);turns[active_turn]={'status':'STARTED','visible':data['visible']}
            Q.exact(data['visible']['question'],binding['selectedQuestions'][active_turn])
        if kind=='RESERVED':
            base={'request','turnIndex','stage','reservedInput','reservedOutput','reservationUsd'}
            need(set(data)==base|({'probeOnly'} if data.get('probeOnly')is True else {'countPayload','generationPayload','countPayloadSha256','generationPayloadSha256'}))
            integer(data['request'],1,9);Q.exact(data['request'],len(requests)+1);Q.exact(data['turnIndex'],active_turn)
            if requests:Q.exact(requests[max(requests)]['state'],'PRODUCT_VALIDATED')
            if data.get('probeOnly'):need(origin=='MOCK_SDK' and operation is not None and operation.startswith('crash-'))
            Q.exact(data['reservedInput'],20000);integer(data['reservedOutput'],1,800-output.get(active_turn,0));need(failure is None)
            amount=(Decimal('5000.00')+Decimal(data['reservedOutput'])*Decimal('.50'))/Decimal(1000000)*Decimal('1.10')
            Q.exact(data['reservationUsd'],str(amount));reserved+=amount;need(reserved+Decimal(binding.get('connectivityReservationUsd','0'))<=Decimal('.20'))
            if not data.get('probeOnly'):
                body=data['generationPayload'];count=data['countPayload'];need(set(body)<=M.TOKEN_FIELDS|{'store','service_tier','max_output_tokens','include'})
                Q.exact({k:v for k,v in body.items() if k in M.TOKEN_FIELDS},count)
                Q.exact(data['countPayloadSha256'],digest(count));Q.exact(data['generationPayloadSha256'],digest(body))
                Q.exact(body['model'],'gpt-6-luna');Q.exact(body['service_tier'],'default');Q.exact(body['store'],False)
                Q.exact(body['max_output_tokens'],data['reservedOutput']);need('reasoning' not in body)
                Q.exact(body['text']['format']['strict'],True)
                stages=sum(r['turnIndex']==active_turn for r in requests.values())
                expected='chat_intent' if stages==0 else 'catalog_recommendations' if active_turn==0 and stages<=4 else 'catalog_rationale' if active_turn==3 and stages==1 else 'INVALID'
                Q.exact(data['stage'],expected)
                if stages==0:Q.exact(data['reservedOutput'],544)
            requests[data['request']]=dict(data,state='RESERVED')
        if kind in ('COUNT_ATTEMPTED','COUNT_RECORDED','GENERATION_ATTEMPTED','RESPONSE_RECORDED','PRODUCT_VALIDATED','FAILED','OUTCOME_UNKNOWN'):
            integer(data['request'],1,9);need(data['request']in requests);request=requests[data['request']]
            if kind=='COUNT_ATTEMPTED':Q.exact(request['state'],'RESERVED');count_attempts+=1
            if kind=='COUNT_RECORDED':
                Q.exact(request['state'],'COUNT_ATTEMPTED');integer(data['inputTokens'],-(2**63),2**63-1);integer(data['latencyNanos']);request['countedInput']=data['inputTokens']
            if kind=='GENERATION_ATTEMPTED':
                Q.exact(request['state'],'COUNT_RECORDED');need(0<=request['countedInput']<=20000);generation_attempts+=1
            if kind=='RESPONSE_RECORDED':
                Q.exact(request['state'],'GENERATION_ATTEMPTED')
                need(set(data)=={'request','probeOnly'} if data.get('probeOnly')is True else set(data)=={'request','latencyNanos','model','serviceTier','status','usage','output'})
                request['response']=data
            if kind=='PRODUCT_VALIDATED':
                Q.exact(request['state'],'RESPONSE_RECORDED');response=request['response'];need(not response.get('probeOnly'))
                Q.exact(response['model'],'gpt-6-luna');Q.exact(response['serviceTier'],'default');Q.exact(response['status'],'completed')
                usage=response['usage'];need(isinstance(usage,dict));i=usage['input_tokens'];o=usage['output_tokens'];total=usage['total_tokens']
                integer(i,0,request['countedInput']);integer(o,0,request['reservedOutput']);Q.exact(total,i+o)
                output[active_turn]=output.get(active_turn,0)+o;need(output[active_turn]<=800)
                for item in response['output']:
                    if item['type']=='function_call':need(active_turn==0 and item['name'] in ('search_catalog','get_content'))
            if kind in ('FAILED','OUTCOME_UNKNOWN'):
                need(request['state']not in ('FAILED','OUTCOME_UNKNOWN'));Q.exact(data['reservationRetained'],True)
                need(data['failureCode']in P.STOP_CODES or data['failureCode']in ('EVIDENCE_LIMIT','STALE_APPROVAL','EVIDENCE_WRITE_FAILED'))
                failure=data['failureCode']
            request['state']=kind
        if kind=='CLASSIFICATION_RECORDED':
            Q.exact(data['turnIndex'],active_turn);turns[active_turn]['classification']=data
        if kind=='TOOL_ATTEMPTED':
            need(failure is None and active_turn==0 and data['name']in ('search_catalog','get_content'));tools+=1;need(tools<=3)
            need(isinstance(data['arguments'],str)and len(data['arguments'])<=2048)
        if kind=='TOOL_RECORDED':need(isinstance(data['result'],str)and len(data['result'])<=24000)
        if kind=='TURN_RECORDED':
            Q.exact(data['turnIndex'],active_turn);need(failure is None and turns[active_turn]['status']=='STARTED')
            classification=turns[active_turn]['classification'];Q.exact(classification['route'],['RECOMMEND','CLARIFY','DETAIL','RATIONALE'][active_turn])
            Q.exact(classification['requests'],1);Q.exact(classification['comparison'],False)
            need(isinstance(data['answer'],str)and 0<len(data['answer'])<=4000)
            ids=data['selectedContentIds'];need(isinstance(ids,list)and len(ids)<=3 and len(ids)==len(set(ids)))
            for content in ids:integer(content,101,104)
            if active_turn==1:Q.exact(ids,[])
            if active_turn>=2:Q.exact(ids,[102])
            Q.exact(data['usage']['outputTokens'],output.get(active_turn,0))
            turns[active_turn].update(data,status='RECORDED')
        if kind=='TURN_FAILED':
            Q.exact(data['failureCode'],failure);Q.exact(data['turnIndex'],active_turn);turns[active_turn]['status']='FAILED'
        if kind=='FAILED_BEFORE_REQUEST':
            Q.exact(data['turnIndex'],active_turn);Q.exact(data['reservationRetained'],True);need(failure is None)
            failure=data['failureCode']
        if kind=='TURN_NOT_RUN':
            need(failure is not None);integer(data['turnIndex'],active_turn+1,3);need(data['turnIndex']not in turns);turns[data['turnIndex']]={'status':'NOT_RUN'}
        if kind=='RUN_ENDED':
            Q.exact(data['reservedUsd'],str(reserved));Q.exact(data['requests'],len(requests));Q.exact(data['stopped'],failure is not None)
            Q.exact(data['semanticQuality'],'UNJUDGED');Q.exact(data['humanReview'],'PENDING');need(set(turns)=={0,1,2,3});ended=True
            integer(data['finishedAtMillis'],events[0]['payload']['startedAtMillis'])
        events.append(row)
    if ended:need(all(r['state']in ('PRODUCT_VALIDATED','FAILED','OUTCOME_UNKNOWN') for r in requests.values()))
    uncertain=[n for n,r in requests.items() if r['state']in ('COUNT_ATTEMPTED','GENERATION_ATTEMPTED','OUTCOME_UNKNOWN')]
    selected=[dict(turnIndex=i,status=turns.get(i,{}).get('status','NOT_RUN')) for i in range(4)]
    rows=[];positions={'Q01/1':0,'Q03/1':1,'Q07/1':2,'Q07/2':3}
    for row in binding['caseTurns']:
        key=row['caseId']+'/'+str(row['turn']);status=selected[positions[key]]['status'] if key in positions else 'NOT_SELECTED_BY_PLAN'
        rows.append(dict(row,status=status))
    need(len(rows)==21 and sum(r['status']=='NOT_SELECTED_BY_PLAN'for r in rows)==17)
    return dict(protocol='CHAT_QUALITY_PROVIDER_EVIDENCE_V1',origin=origin,status='COMPLETE' if ended else 'INCOMPLETE_NO_REPLAY',
        executionAuthority='NONE' if origin=='MOCK_SDK' else 'BOUND_EXTERNAL_APPROVAL',
        events=len(events),lastSha256=previous,requests=len(requests),countAttempts=count_attempts,generationAttempts=generation_attempts,
        reservedUsd=str(reserved),reservationRetained=True,uncertainRequests=uncertain,stopCode=failure,
        selectedTurns=selected,turnRows=rows,unselectedCases=13,unselectedTurns=17,semanticQuality='UNJUDGED',humanReview='PENDING')


def recover(directory,binding,**kwargs):
    try:return journal(directory,binding,**kwargs)
    except (ValueError,KeyError,TypeError,OSError,RecursionError):
        return dict(status='CORRUPT_OR_TAMPERED_NO_REPLAY',reservationRetained=True,replayAllowed=False)


def packet():
    raw=Q.read(ROOT,PACKET);need(Q.sha(raw)==PACKET_PIN);value=Q.decode(raw);label=B.CHECKOUTS[ROOT];e=value['evidence'][label]
    M.verify_files(ROOT,e['mockRun'],e['mockResultSha256']);P.verify(ROOT,e['preparation']['packet'],e['preparation']['manifestSha256'],e['draft'])
    for path,pin in value['sourceSha256'][label].items():need(Q.sha(Q.read(ROOT,path))==pin)
    return value,e


def binding(kind='DRY_RUN_BINDING'):
    main=tuple('src/main/java/'+p for p in B.tree(ROOT/'src/main/java'))
    paths=set(main)|set(SOURCES)|set(M.SOURCES)|{PACKET,Q.FIXTURE,P.SPEC,'pom.xml'}
    cases=Q.decode(Q.read(ROOT,Q.FIXTURE))['cases'];rows=[dict(caseId=c['id'],turn=i,question=q)for c in cases for i,q in enumerate(c['turns'],1)]
    return dict(kind=kind,checkoutRoot=str(ROOT),model='gpt-6-luna',serviceTier='default',ceilingUsd='0.20',
        selectedTurns=['Q01/1','Q03/1','Q07/1','Q07/2'],fixtureSha256=Q.sha(Q.read(ROOT,Q.FIXTURE)),
        sourceSha256={path:Q.sha(Q.read(ROOT,path)) for path in sorted(paths)},offlineVerified=False,
        caseTurns=rows,selectedQuestions=[r['question']for r in rows if r['caseId'] in ('Q01','Q03','Q07')],
        adapterSha256=digest({p:Q.sha(Q.read(ROOT,p))for p in SOURCES}))


def execute(run,release,value,*,debug=False):
    for path in JAVA:B.write(run/Path(path).name,Q.read(ROOT,path))
    (run/'harness-classes').mkdir();(run/'empty-source').mkdir()
    cp=os.pathsep.join([str(release/'classes').replace('\\','/'),*(str(release/'dependencies'/d['name']).replace('\\','/')for d in value['dependencies'])])
    B.write(run/'javac.args',B.argfile(['--release','17','-encoding','UTF-8','-parameters','-proc:none','-sourcepath','empty-source',
        '-classpath',cp,'-d','harness-classes',*(Path(p).name for p in JAVA)]))
    S.child([str(B.JDK/'bin/javac.exe'),'@javac.args'],run,30)
    compiled=B.hashes(B.tree(run/'harness-classes'),C.CAPS['classes'],8*1024*1024)
    need(compiled and all(p.startswith(('com/example/recommend/chat/config/QualityProviderSession','com/example/recommend/chat/config/ChatQualityProviderDriver'))for p in compiled))
    B.write(run/'java.args',B.argfile(['-Xmx512m','-XX:+DisableAttachMechanism','-XX:-UsePerfData','-Djava.awt.headless=true',
        '-classpath',str(run/'harness-classes').replace('\\','/')+os.pathsep+cp,'com.example.recommend.chat.config.ChatQualityProviderDriver']))
    S.child([str(B.JDK/'bin/java.exe'),'@java.args'],run,240)
    Q.exact(compiled,B.hashes(B.tree(run/'harness-classes'),C.CAPS['classes'],8*1024*1024));return compiled


def dry_run(*,enabled=False):
    need(enabled is True and ROOT in B.CHECKOUTS);prior,e=packet();release_pin=e['release']
    before=V.review(release_pin['manifestSha256'],release_pin['planSha256'],release_pin['receiptSha256'],enabled=True)
    capture=binding();release=ROOT/C.planned_location(release_pin['manifestSha256']);value=C._manifest(B.read(release/'manifest.json'),release_pin['manifestSha256'],B.CHECKOUTS[ROOT]);S.jar_boundary(release,value)
    parent=B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True);run=B.safe(parent/uuid.uuid4().hex);run.mkdir()
    B.write(run/'binding.json',Q.encode(capture));B.write(run/'fixture.json',Q.read(ROOT,Q.FIXTURE))
    try:
        compiled=execute(run,release,value);driver=Q.decode(B.read(run/'driver-result.json'));Q.exact(driver['origin'],'MOCK_SDK');Q.exact(driver['actualExternalCalls'],0)
        Q.exact([r['scenario']for r in driver['scenarios']],['NONE',*FAULTS]);reports={}
        for row in driver['scenarios']:
            name=row['scenario'];r=journal(run/name,capture,operation=name);Q.exact(r['status'],'COMPLETE')
            Q.exact(r['stopCode'],None if name=='NONE'else FAULTS[name])
            Q.exact((r['countAttempts'],r['generationAttempts']),(row['countHttpRequests'],row['generationHttpRequests']))
            if name=='NONE':Q.exact((r['requests'],r['countAttempts'],r['generationAttempts']),(9,9,9))
            elif name=='LATE_ROUTE':Q.exact([t['status']for t in r['selectedTurns']],['RECORDED','FAILED','NOT_RUN','NOT_RUN'])
            else:Q.exact([t['status']for t in r['selectedTurns']],['FAILED','NOT_RUN','NOT_RUN','NOT_RUN'])
            reports[name]=r
        crashes={stage:journal(run/('child-'+stage),capture,operation='crash-'+stage) for stage in ('RESERVED','COUNT_ATTEMPTED','COUNT_RECORDED','GENERATION_ATTEMPTED','RESPONSE_RECORDED')}
        need(all(r['status']=='INCOMPLETE_NO_REPLAY'and r['reservedUsd']=='0.00579920'for r in crashes.values()))
        Q.exact(Q.decode(B.read(run/'policy-result.json')),dict(missingApprovalKeyReads=0,crossProcessDuplicatesRejected=2,crashStages=5,crashReplaysRejected=5,sourceDriftRejectedBeforeLock=True,dryPlanCannotAuthorizeProvider=True))
    finally:
        after=V.review(release_pin['manifestSha256'],release_pin['planSha256'],release_pin['receiptSha256'],enabled=True);Q.exact(before,after);Q.exact(capture,binding());packet()
    result=dict(status='PASS_PROVIDER_ADAPTER_DRY_RUN_ONLY',origin='MOCK_SDK',executionAuthority='NONE',actualExternalCalls=0,
        serviceDatabaseAccessed=False,paidExecutionApproved=False,liveReady=False,approvalReady=False,
        run=run.relative_to(ROOT).as_posix(),sourceSha256=capture['sourceSha256'],harnessClasses=compiled,
        release=release_pin,preReview=before,postReview=after,reports=reports,crashRecovery=crashes,
        artifacts=B.hashes(B.tree(run),8*1024*1024,64*1024*1024))
    B.write(run/'result.json',Q.encode(result));return result


def verify_dry_run(relative,result_pin):
    need(ROOT in B.CHECKOUTS);run=Q.local(ROOT,relative);need(run.parent==ROOT/WORK/'runs'and re.fullmatch('[a-f0-9]{32}',run.name))
    raw=B.read(run/'result.json');Q.exact(Q.sha(raw),result_pin);result=Q.decode(raw)
    Q.exact(result['status'],'PASS_PROVIDER_ADAPTER_DRY_RUN_ONLY');Q.exact(result['origin'],'MOCK_SDK');Q.exact(result['actualExternalCalls'],0)
    paths=B.tree(run);del paths['result.json'];Q.exact(result['artifacts'],B.hashes(paths,8*1024*1024,64*1024*1024))
    capture=Q.decode(B.read(run/'binding.json'));Q.exact(capture,binding());Q.exact(result['sourceSha256'],capture['sourceSha256'])
    for name,report in result['reports'].items():Q.exact(report,journal(run/name,capture,operation=name))
    for stage,report in result['crashRecovery'].items():Q.exact(report,journal(run/('child-'+stage),capture,operation='crash-'+stage))
    return result


def prepare_execution(relative,result_pin,*,pricing_checked_at):
    """All executable materials in one preparation; no clearance, approval, key, or SDK calls."""
    result=verify_dry_run(relative,result_pin);run=ROOT/relative
    checked=int(datetime.fromisoformat(pricing_checked_at).timestamp()*1000);need(0<=int(time.time()*1000)-checked<86400000)
    plan=binding('EXECUTION_PLAN');plan.update(offlineVerified=True,adapterClasses=result['harnessClasses'],
        dryRun=relative,dryRunResultSha256=result_pin,release=result['release'],pricingCheckedAtMillis=checked,
        pricing=dict(inputUsdPerMillion='0.10',outputUsdPerMillion='0.50',conservativeInputUsdPerMillion='0.25',bufferMultiplier='1.10',
         source='https://developers.openai.com/api/docs/pricing.md',countBilling='UNVERIFIED'),
        externalConditions=['ACCOUNT_ACCESS_AND_COUNT_BILLING_CLEARANCE','NEW_BOUND_USER_APPROVAL'],
        approvalStatus='NOT_REQUESTED',paidExecutionApproved=False,executionAuthority='NONE',connectivityReservationUsd='0.00035200')
    parent=B.safe(ROOT/WORK);ready=B.safe(parent/('ready-'+uuid.uuid4().hex));ready.mkdir()
    raw=Q.encode(plan);B.write(ready/'execution-plan.json',raw);B.write(ready/'binding.json',raw);B.write(ready/'fixture.json',Q.read(ROOT,Q.FIXTURE))
    B.write(ready/'clearance-template.json',Q.encode(dict(planSha256=Q.sha(raw),accountAccess='UNVERIFIED',countBilling='UNVERIFIED',pricing='UNVERIFIED',checkedAtMillis=None)))
    B.write(ready/'approval-template.json',Q.encode(dict(decision='NOT_REQUESTED',planSha256=Q.sha(raw),clearanceSha256=None,issuedAtMillis=None,expiresAtMillis=None)))
    manifest=dict(status='OFFLINE_COMPLETE_AWAITING_EXTERNAL_CLEARANCE',ready=ready.relative_to(ROOT).as_posix(),
        planSha256=Q.sha(raw),dryRunResultSha256=result_pin,files={p.name:Q.sha(p.read_bytes())for p in ready.iterdir()},
        actualExternalCalls=0,executionAuthority='NONE',approvalReady=False,liveReady=False)
    B.write(ready/'preparation.json',Q.encode(manifest));return manifest


def validate_connection(report,plan_pin,now):
    """A trusted externally pinned probe receipt; not a claim about billing or identity."""
    need(set(report)=={'protocol','origin','status','planSha256','model','serviceTier','countAttempts','generationAttempts',
        'countedInput','usage','text','reservationUsd','countBilling','actualBilling','finishedAtMillis'})
    for key,value in dict(protocol='CHAT_QUALITY_CONNECTION_V1',origin='PROVIDER',status='PASS_CONNECTION_PROBE',planSha256=plan_pin,
        model='gpt-6-luna',serviceTier='default',countAttempts=1,generationAttempts=1,text='OK',reservationUsd='0.00035200',
        countBilling='UNKNOWN',actualBilling='UNKNOWN').items():Q.exact(report[key],value)
    integer(report['countedInput'],1,1024);integer(report['finishedAtMillis']);need(0<=now-report['finishedAtMillis']<86400000)
    usage=report['usage'];need(isinstance(usage,dict)and set(usage)=={'input_tokens','output_tokens','total_tokens'})
    integer(usage['input_tokens'],1,report['countedInput']);integer(usage['output_tokens'],1,128)
    integer(usage['total_tokens']);Q.exact(usage['total_tokens'],usage['input_tokens']+usage['output_tokens'])


def provider_preflight(relative,plan_pin,clearance_pin,approval_pin,*,now_millis=None):
    """No keys or processes. Pins must come from the trusted caller's new clearance/consent."""
    need(ROOT==Path('C:/Users/jaehyeon/recommend-backend'))
    directory=Q.local(ROOT,relative);need(directory.parent==ROOT/WORK and re.fullmatch('ready-[a-f0-9]{32}',directory.name))
    def read_pin(name,pin):
        need(isinstance(pin,str)and re.fullmatch('[a-f0-9]{64}',pin)is not None)
        raw=B.read(directory/name);Q.exact(Q.sha(raw),pin);return Q.decode(raw)
    plan=read_pin('execution-plan.json',plan_pin);need(plan['kind']=='EXECUTION_PLAN'and plan['offlineVerified']is True)
    Q.exact(plan['sourceSha256'],binding()['sourceSha256']);need(B.read(directory/'binding.json')==B.read(directory/'execution-plan.json'))
    clearance=read_pin('clearance.json',clearance_pin);approval=read_pin('approval.json',approval_pin)
    now=int(time.time()*1000)if now_millis is None else now_millis
    need(set(clearance)=={'planSha256','accountAccess','countBilling','pricing','checkedAtMillis'})
    Q.exact(clearance['planSha256'],plan_pin)
    for key in ('accountAccess','pricing'):Q.exact(clearance[key],'VERIFIED')
    need(clearance['countBilling']in ('VERIFIED','UNKNOWN'))
    for checked in (clearance['checkedAtMillis'],plan['pricingCheckedAtMillis']):integer(checked);need(0<=now-checked<86400000)
    expected={'decision','planSha256','clearanceSha256','issuedAtMillis','expiresAtMillis'}
    if clearance['countBilling']=='UNKNOWN':
        expected|={'countBillingRiskAccepted','connectivityReportSha256'}
        need(approval.get('countBillingRiskAccepted')is True)
        report=read_pin('connectivity-report.json',approval['connectivityReportSha256']);validate_connection(report,plan_pin,now)
        Q.exact(plan.get('connectivityReservationUsd'),'0.00035200')
    need(set(approval)==expected)
    Q.exact(approval['decision'],'APPROVE_SINGLE_RUN');Q.exact(approval['planSha256'],plan_pin);Q.exact(approval['clearanceSha256'],clearance_pin)
    issued=approval['issuedAtMillis'];expires=approval['expiresAtMillis'];integer(issued);integer(expires);need(issued<=now<expires and expires-issued<=86400000)
    verify_dry_run(plan['dryRun'],plan['dryRunResultSha256']);return directory,plan


def execute_provider(relative,plan_pin,clearance_pin,approval_pin,*,enabled=False):
    """Explicit later paid execution. Offline code never calls this function."""
    need(enabled is True);directory,plan=provider_preflight(relative,plan_pin,clearance_pin,approval_pin)
    release=plan['release'];V.review(release['manifestSha256'],release['planSha256'],release['receiptSha256'],enabled=True)
    release_dir=ROOT/C.planned_location(release['manifestSha256']);value=C._manifest(B.read(release_dir/'manifest.json'),release['manifestSha256'],B.CHECKOUTS[ROOT]);S.jar_boundary(release_dir,value)
    # A durable launch claim precedes any key access, including across new ready directories.
    locks=B.safe(ROOT/WORK/'provider-launch-locks');locks.mkdir(exist_ok=True)
    from chat_quality_connection import durable_write
    durable_write(locks/('approval-'+approval_pin+'.lock'),dict(planSha256=plan_pin,approvalSha256=approval_pin))
    classes=ROOT/plan['dryRun']/'harness-classes'
    cp=os.pathsep.join([str(classes).replace('\\','/'),str(release_dir/'classes').replace('\\','/'),*(str(release_dir/'dependencies'/d['name']).replace('\\','/')for d in value['dependencies'])])
    B.write(directory/'provider.args',B.argfile(['-Xmx512m','-XX:+DisableAttachMechanism','-XX:-UsePerfData','-Djava.awt.headless=true','-classpath',cp,
        'com.example.recommend.chat.config.ChatQualityProviderDriver','--provider',plan_pin,clearance_pin,approval_pin]))
    # Only after clearance/consent and fresh source/class review; never printed or put in a file.
    environment=B.environment();need(bool(os.environ.get('OPENAI_API_KEY')));environment['OPENAI_API_KEY']=os.environ['OPENAI_API_KEY']
    import subprocess
    try:
        completed=subprocess.run([str(B.JDK/'bin/java.exe'),'@provider.args'],cwd=directory,env=environment,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=180,check=False)
        outcome=completed.returncode
    except subprocess.TimeoutExpired:outcome='PROCESS_TIMEOUT'
    finally:
        V.review(release['manifestSha256'],release['planSha256'],release['receiptSha256'],enabled=True)
    report=recover(directory/'provider-journal',plan,origin='PROVIDER',plan_pin=plan_pin,approval_pin=approval_pin)
    B.write(directory/'provider-review.json',Q.encode(dict(processOutcome=outcome,evidence=report,actualBilling='UNKNOWN')))
    return report


def main():
    print('{"status":"PROVIDER_ADAPTER_DISABLED","actualExternalCalls":0,"executionAuthority":"NONE"}');return 0

if __name__=='__main__':raise SystemExit(main())
