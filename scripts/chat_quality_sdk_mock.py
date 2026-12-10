"""Explicit local SDK/H2 proof; deliberately no live provider execution path."""
from decimal import Decimal
import os
import re
from pathlib import Path
import uuid
import chat_quality_pilot_plan as P
import chat_quality_evidence_contract as E
import prepare_chat_quality_review as Q
import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V
import isolated_chat_smoke as S

ROOT=Path(__file__).resolve().parents[1]
WORK='target/chat-quality-sdk-20261211'
JAVA='scripts/java/ChatQualitySdkMock.java'
SOURCES=(JAVA,'scripts/chat_quality_sdk_mock.py','scripts/test_chat_quality_sdk_mock.py',
         'docs/AI_CHAT_QUALITY_SDK_MOCK_2026-12-11.md')
PROTOCOL='CHAT_QUALITY_SDK_MOCK_V1'
TOKEN_FIELDS={'model','input','instructions','tools','text','reasoning','tool_choice','parallel_tool_calls'}
FAULTS={'INPUT_LIMIT':'INPUT_LIMIT','COUNT_ERROR':'INPUT_COUNT_ERROR','COUNT_TIMEOUT':'INPUT_COUNT_ERROR',
    'PROVIDER_ERROR':'PROVIDER_ERROR','AUTH_OR_ACCESS':'AUTH_OR_ACCESS','INCOMPLETE_RESPONSE':'INCOMPLETE_RESPONSE',
    'MISSING_USAGE':'MISSING_OR_INVALID_USAGE','INVALID_USAGE':'MISSING_OR_INVALID_USAGE',
    'MODEL_DRIFT':'MODEL_OR_TIER_DRIFT','TIER_DRIFT':'MODEL_OR_TIER_DRIFT','UNEXPECTED_ROUTE':'UNEXPECTED_ROUTE',
    'UNEXPECTED_TOOL':'UNEXPECTED_TOOL','FABRICATED_ID':'SCHEMA_OR_GROUNDING','INVALID_QUOTE':'SCHEMA_OR_GROUNDING',
    'INVALID_SCHEMA':'SCHEMA_OR_GROUNDING'}
POLICIES=['TURN_DEADLINE','RUN_DEADLINE','REPEAT_TURN','EXCLUSIVE_RUN_LOCK','CONCURRENT_SDK',
    'REQUEST_CEILING','SHARED_OUTPUT','OUTPUT_ALLOWANCE','RESERVATION_CEILING','REQUEST_MODEL','REQUEST_TIER',
    'STORE_DISABLED','UNKNOWN_FIELD','UNEXPECTED_STAGE']


def validate(raw, fixture):
    """Validate the new selected-turn evidence without changing the legacy MOCK contract."""
    E.shape(raw,'protocol origin executionAuthority actualExternalCalls serviceDatabaseAccessed semanticQuality humanReview scenarios policyChecks')
    for key,value in dict(protocol=PROTOCOL,origin='MOCK_SDK',executionAuthority='NONE',actualExternalCalls=0,
                          serviceDatabaseAccessed=False,semanticQuality='UNJUDGED',humanReview='PENDING').items():Q.exact(raw[key],value)
    Q.exact(raw['policyChecks'],POLICIES)
    E.need(isinstance(raw['scenarios'],list) and len(raw['scenarios'])==len(FAULTS)+1)
    Q.exact([s['scenario'] for s in raw['scenarios']],['NONE',*FAULTS])
    lookup={c['id']:c for c in Q.validate(fixture)['cases']}
    selected=[('Q01',1),('Q03',1),('Q07',1),('Q07',2)]
    envelopes=[]
    for scenario in raw['scenarios']:
        E.shape(scenario,'scenario origin transport turns requests tools stopCode reservationUsd countHttpRequests generationHttpRequests')
        Q.exact(scenario['origin'],'MOCK_SDK');Q.exact(scenario['transport'],'FAKE_LOOPBACK_HTTP')
        fault=scenario['scenario'];expected='' if fault=='NONE' else FAULTS[fault]
        Q.exact(scenario['stopCode'],expected)
        E.need(isinstance(scenario['requests'],list) and 1<=len(scenario['requests'])<=9)
        E.need(isinstance(scenario['tools'],list) and len(scenario['tools'])<=3)
        reserved=Decimal(0);counts=generations=0;outputs={};stages={};previous_turn=-1
        for sequence,request in enumerate(scenario['requests'],1):
            required='sequence turnIndex stage reservedInput reservedOutput reservationUsd reservationRetained status countAttempted generationAttempted countWire'
            optional={'generationWire','responseWire','countedInput','latencyNanos','countLatencyNanos','usage','failureCode'}
            E.need(set(required.split())<=set(request)<=set(required.split())|optional)
            Q.exact(request['sequence'],sequence);Q.exact(request['reservedInput'],20000);Q.exact(request['reservationRetained'],True)
            index=request['turnIndex'];E.need(type(index)is int and 0<=index<4 and index>=previous_turn);previous_turn=index
            maximum=request['reservedOutput'];E.need(type(maximum)is int and 1<=maximum<=800-outputs.get(index,0))
            stages[index]=stages.get(index,0)+1
            stage=request['stage']
            E.need(stage==('chat_intent' if stages[index]==1 else 'catalog_recommendations' if index==0 and stages[index]<=5 else 'catalog_rationale' if index==3 and stages[index]==2 else 'INVALID'))
            if stages[index]==1:Q.exact(maximum,544)
            amount=(Decimal(20000)*Decimal('.25')+Decimal(maximum)*Decimal('.50'))/Decimal(1000000)*Decimal('1.10')
            Q.exact(request['reservationUsd'],str(amount));reserved+=amount
            E.need(reserved<=Decimal('.20'))
            Q.exact(request['countAttempted'],True);counts+=1
            count=request['countWire'];E.need(isinstance(count,dict) and set(count)<=TOKEN_FIELDS)
            Q.exact(count.get('model'),'gpt-6-luna');E.need({'input','instructions','text'}<=set(count))
            Q.exact(count['text']['format']['strict'],True)
            E.need(type(request['generationAttempted'])is bool)
            if request['generationAttempted']:
                generations+=1;body=request['generationWire']
                E.need(set(body)<=TOKEN_FIELDS|{'max_output_tokens','store','service_tier','include'})
                Q.exact(count,{k:v for k,v in body.items() if k in TOKEN_FIELDS})
                Q.exact(body['max_output_tokens'],maximum);Q.exact(body['service_tier'],'default');Q.exact(body['store'],False)
                E.need('reasoning' not in body and type(request['countedInput'])is int and 0<=request['countedInput']<=20000)
            else:E.need(not {'generationWire','responseWire','usage'}&set(request))
            if 'usage' in request:
                usage=request['usage'];E.shape(usage,'inputTokens outputTokens totalTokens')
                E.need(all(type(v)is int and v>=0 for v in usage.values()))
                E.need(usage['inputTokens']<=request['countedInput'] and usage['outputTokens']<=maximum)
                Q.exact(usage['totalTokens'],usage['inputTokens']+usage['outputTokens'])
                outputs[index]=outputs.get(index,0)+usage['outputTokens'];E.need(outputs[index]<=800)
            E.need(request['status'] in ('SDK_VALIDATED','FAILED'))
            if request['status']=='FAILED':Q.exact(request.get('failureCode'),expected)
            for key in ('latencyNanos','countLatencyNanos'):
                E.need(type(request.get(key))is int and 0<=request[key]<20_000_000_000)
        Q.exact(scenario['reservationUsd'],str(reserved))
        Q.exact(scenario['countHttpRequests'],counts);Q.exact(scenario['generationHttpRequests'],generations)
        for tool in scenario['tools']:
            E.shape(tool,'name arguments result');E.need(tool['name'] in ('search_catalog','get_content'))
            E.need(isinstance(tool['arguments'],str) and len(tool['arguments'])<=2048 and isinstance(tool['result'],str) and len(tool['result'])<=24000)
        Q.exact([(t['caseId'],t['turn']) for t in scenario['turns']],selected)
        failed=False;chain='0'*64;turns=[]
        for index,turn in enumerate(scenario['turns']):
            Q.exact(turn['question'],lookup[turn['caseId']]['turns'][turn['turn']-1])
            status='RECORDED' if fault=='NONE' else 'NOT_RUN' if failed else 'FAILED'
            Q.exact(turn['status'],status)
            base={'caseId','turn','question','status'}
            if status=='NOT_RUN':E.need(set(turn)==base)
            else:
                E.need(type(turn['requestStart'])is int and type(turn['requestEnd'])is int and 1<=turn['requestStart']<=turn['requestEnd']<=len(scenario['requests']))
                if status=='FAILED':
                    E.need(set(turn)==base|{'requestStart','requestEnd','failureCode'});Q.exact(turn['failureCode'],expected);failed=True
                else:
                    E.need(set(turn)==base|{'requestStart','requestEnd','answer','selectedContentIds','catalogGrounded','plan','visibleContext','visibleCandidates','trustedProvenance'})
                    E.need(isinstance(turn['answer'],str) and 0<len(turn['answer'])<=4000)
                    Q.exact(turn['selectedContentIds'],[101] if index==0 else [] if index==1 else [102])
                    Q.exact(turn['plan']['route'],['RECOMMEND','CLARIFY','DETAIL','RATIONALE'][index])
                    Q.exact(turn['catalogGrounded'],index!=1)
                    E.need(turn['visibleContext'][-1]['text']==turn['question'])
            row=dict(turn,previousTurnSha256=chain);chain=E.digest(row);row['turnSha256']=chain;turns.append(row)
        if fault=='NONE':
            Q.exact((counts,generations,len(scenario['tools'])),(9,9,3))
            Q.exact(stages,{0:5,1:1,2:1,3:2})
        else:
            E.need(failed and all(t['status']=='NOT_RUN' for t in scenario['turns'][1:]))
            E.need(scenario['requests'][-1]['status']=='FAILED')
            expected_calls=2 if fault in ('UNEXPECTED_TOOL','FABRICATED_ID','INVALID_QUOTE','INVALID_SCHEMA') else 1
            Q.exact(counts,expected_calls)
            Q.exact(generations,0 if fault in ('INPUT_LIMIT','COUNT_ERROR','COUNT_TIMEOUT') else expected_calls)
            Q.exact(scenario['tools'],[])
        for case in fixture['cases']:
            if case['id'] not in {'Q01','Q03','Q07'}:
                for number,question in enumerate(case['turns'],1):
                    turns.append(dict(caseId=case['id'],turn=number,question=question,status='NOT_SELECTED_BY_PLAN'))
        E.need(len(turns)==21)
        requests=[dict(r,requestEvidenceSha256=E.digest(r)) for r in scenario['requests']]
        envelopes.append(dict(scenario=fault,turns=turns,requests=requests,evidenceSha256=E.digest(scenario)))
    return dict(protocol='CHAT_QUALITY_SDK_EVIDENCE_V1',origin='MOCK_SDK',executionAuthority='NONE',
        actualExternalCalls=0,semanticQuality='UNJUDGED',humanReview='PENDING',paidExecutionApproved=False,
        liveReady=False,approvalReady=False,scenarios=envelopes)


def execute(run,release,value,source):
    B.write(run/'ChatQualitySdkMock.java',source);(run/'harness-classes').mkdir();(run/'empty-source').mkdir()
    cp=os.pathsep.join([str(release/'classes').replace('\\','/'),*(str(release/'dependencies'/d['name']).replace('\\','/') for d in value['dependencies'])])
    B.write(run/'javac.args',B.argfile(['--release','17','-encoding','UTF-8','-parameters','-proc:none','-sourcepath','empty-source',
        '-classpath',cp,'-d','harness-classes','ChatQualitySdkMock.java']))
    S.child([str(B.JDK/'bin/javac.exe'),'@javac.args'],run,30)
    compiled=B.hashes(B.tree(run/'harness-classes'),C.CAPS['classes'],8*1024*1024)
    E.need(compiled and all(k.startswith('com/example/recommend/chat/config/ChatQualitySdkMock') for k in compiled))
    B.write(run/'java.args',B.argfile(['-Xmx512m','-XX:+DisableAttachMechanism','-XX:-UsePerfData','-Djava.awt.headless=true',
        '-classpath',str(run/'harness-classes').replace('\\','/')+os.pathsep+cp,'com.example.recommend.chat.config.ChatQualitySdkMock']))
    S.child([str(B.JDK/'bin/java.exe'),'@java.args'],run,60)
    Q.exact(compiled,B.hashes(B.tree(run/'harness-classes'),C.CAPS['classes'],8*1024*1024))
    return compiled


def verify_files(root, relative, result_sha256):
    """Read-only artifact verification with an externally supplied result pin; no execution grant."""
    E.hex_value(result_sha256)
    root=Path(root).resolve();run=Q.local(root,relative)
    E.need(run.parent==root/WORK/'runs' and re.fullmatch('[a-f0-9]{32}',run.name))
    result_raw=B.read(run/'result.json');Q.exact(Q.sha(result_raw),result_sha256)
    result=Q.decode(result_raw)
    for key,value in dict(status='PASS_SDK_MOCK_ONLY',executionAuthority='NONE',actualExternalCalls=0,
        serviceDatabaseAccessed=False,paidExecutionApproved=False,liveReady=False,approvalReady=False).items():Q.exact(result[key],value)
    Q.exact(result['run'],run.relative_to(root).as_posix())
    E.need(set(result['inputs'])==set(SOURCES))
    Q.exact(result['inputs'],{p:Q.sha(Q.read(root,p)) for p in SOURCES})
    paths=B.tree(run);E.need('result.json' in paths);del paths['result.json']
    Q.exact(result['artifacts'],B.hashes(paths,8*1024*1024,32*1024*1024))
    fixture=B.read(run/'fixture.json');E.need(fixture==Q.read(root,Q.FIXTURE))
    raw=B.read(run/'sdk-evidence.json',8*1024*1024)
    evidence=B.read(run/'evidence.json',8*1024*1024)
    Q.exact(result['rawEvidenceSha256'],Q.sha(raw));Q.exact(result['evidenceSha256'],Q.sha(evidence))
    E.need(evidence==Q.encode(validate(Q.decode(raw),Q.decode(fixture))))
    return dict(status='PASS_PINNED_SDK_MOCK_ARTIFACTS',executionAuthority='NONE',files=len(paths),liveReady=False)


def mock(release_pin, preparation_pin, draft, *, enabled=False):
    E.need(enabled is True and ROOT in B.CHECKOUTS and V.ROOT==ROOT)
    E.shape(release_pin,'manifestSha256 planSha256 receiptSha256');E.shape(preparation_pin,'packet manifestSha256')
    for value in release_pin.values():E.hex_value(value)
    inputs={p:Q.sha(Q.read(ROOT,p)) for p in SOURCES}
    def review():
        P.verify(ROOT,preparation_pin['packet'],preparation_pin['manifestSha256'],draft)
        return V.review(release_pin['manifestSha256'],release_pin['planSha256'],release_pin['receiptSha256'],enabled=True)
    before=review();release=ROOT/C.planned_location(release_pin['manifestSha256'])
    value=C._manifest(B.read(release/'manifest.json'),release_pin['manifestSha256'],B.CHECKOUTS[ROOT]);S.jar_boundary(release,value)
    fixture=Q.read(ROOT,Q.FIXTURE)
    parent=B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True)
    run=B.safe(parent/uuid.uuid4().hex);run.mkdir()
    B.write(run/'fixture.json',fixture)
    try:
        compiled=execute(run,release,value,Q.read(ROOT,JAVA))
        evidence=Q.decode(B.read(run/'sdk-evidence.json',8*1024*1024))
        normalized=validate(evidence,Q.decode(fixture))
        B.write(run/'evidence.json',Q.encode(normalized))
    finally:
        after=review();Q.exact(before,after)
        Q.exact(inputs,{p:Q.sha(Q.read(ROOT,p)) for p in inputs})
        E.need(fixture==Q.read(ROOT,Q.FIXTURE) and fixture==B.read(run/'fixture.json'))
    artifacts=B.hashes(B.tree(run),8*1024*1024,32*1024*1024)
    result=dict(status='PASS_SDK_MOCK_ONLY',executionAuthority='NONE',actualExternalCalls=0,serviceDatabaseAccessed=False,
        paidExecutionApproved=False,liveReady=False,approvalReady=False,checkout=B.CHECKOUTS[ROOT],
        inputs=inputs,release=release_pin,preparation=preparation_pin,draft=str(draft),
        draftManifestSha256=Q.sha(Q.read(ROOT,str(draft)+'/manifest.json')),
        fixtureSha256=Q.sha(fixture),harnessClasses=compiled,preReview=before,postReview=after,
        artifacts=artifacts,
        rawEvidenceSha256=Q.sha(B.read(run/'sdk-evidence.json',8*1024*1024)),
        evidenceSha256=Q.sha(B.read(run/'evidence.json',8*1024*1024)),scenarios=16,policyChecks=len(POLICIES),
        run=run.relative_to(ROOT).as_posix())
    result_raw=Q.encode(result);B.write(run/'result.json',result_raw)
    verify_files(ROOT,run.relative_to(ROOT),Q.sha(result_raw));return result


def main():
    print('{"status":"SDK_MOCK_DISABLED","actualExternalCalls":0,"executionAuthority":"NONE"}');return 0


if __name__=='__main__':raise SystemExit(main())
