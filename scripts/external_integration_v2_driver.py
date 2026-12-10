"""Version-2 approved driver preparation; default is disabled. --offline-bridge is synthetic only."""
import argparse
from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
import subprocess
import threading
from urllib.parse import urlsplit
import external_integration_v2_preflight as preflight
import external_integration_v2_bridge as bridge

ROOT=Path(__file__).resolve().parents[1]
P=preflight.P
SCOPE='EXTERNAL_INTEGRATION_FIXED_11_V2'
BASE='target/external-integration-v2-driver-20261201'
REFRESH='target/external-integration-v2-preflight-refresh-20261201'
READINESS_DIRECTORIES={preflight.BASE,REFRESH}
FILES=('scripts/external_integration_v2_driver.py','scripts/external_integration_v2_bridge.py',
       'scripts/test_external_integration_v2_driver.py','scripts/test_external_integration_v2_bridge.py',
       'src/test/java/com/example/recommend/chat/config/ExternalIntegrationV2DriverCheck.java',
       'src/test/java/com/example/recommend/chat/config/ExternalIntegrationV2DriverTest.java',
       'src/test/java/com/example/recommend/chat/tmdb/ExternalIntegrationV2DriverTmdb.java',
       'docs/AI_EXTERNAL_INTEGRATION_V2_DRIVER_2026-12-01.md')


def compiled(root):
    paths=list((root/'target/classes').rglob('*.class'))
    paths+=list((root/'target/test-classes').glob('com/example/recommend/chat/config/ExternalIntegrationV2Driver*.class'))
    paths+=list((root/'target/test-classes').glob('com/example/recommend/chat/tmdb/ExternalIntegrationV2Driver*.class'))
    bridge.require(len(paths)>50 and any(p.name=='ExternalIntegrationV2DriverCheck.class' for p in paths),'COMPILED_DRIVER_REQUIRED')
    return {p.relative_to(root).as_posix():P.sha(p) for p in sorted(paths)}


def snapshot(root):
    preflight.check(root)
    return dict(scope=SCOPE,status='PREPARED_NOT_APPROVED',sourceSha256={p:P.sha(root/p) for p in FILES},
                bytecodeSha256=compiled(root),previousPreflightSourceSha256=P.sha(root/preflight.BASE/'source-v1.json'),
                previousV2PreparationSha256=P.sha(root/preflight.prepared.PREPARED),paidExecutionApproved=False,liveReady=False)


def prepare(root=ROOT):
    data=snapshot(root);path=root/BASE/'prepared-v1.json'
    if path.exists():bridge.require(P.read_json(path)==data,'DRIVER_SOURCE_OR_BYTECODE_DRIFT_NO_REPIN')
    else:preflight.write(path,data)
    return data


def check(root):bridge.require(P.read_json(root/BASE/'prepared-v1.json')==snapshot(root),'DRIVER_SOURCE_OR_BYTECODE_DRIFT_NO_REPIN')


def validate_approval(a,source_hash,readiness_hash,driver_hash,current=None):
    bridge.require(isinstance(a,dict) and a.get('scope')==SCOPE and a.get('driverManifestSha256')==driver_hash
                   and a.get('readinessDirectory') in READINESS_DIRECTORIES
                   and isinstance(a.get('accountIds'),list) and len(a['accountIds'])==2 and len(set(a['accountIds']))==2
                   and all(type(i) is int and i>0 for i in a['accountIds']),'V2_APPROVAL_SCOPE_DRIVER_OR_ACCOUNTS')
    normalized={k:v for k,v in a.items() if k not in {'driverManifestSha256','accountIds','readinessDirectory'}}
    # Reuse the frozen common amount/time/prerequisite policy. The original approval remains V2.
    normalized['scope']=bridge.ledger.SCOPE
    bridge.ledger.validate_approval(normalized,source_hash,readiness_hash,current)


def validate_readiness(root,directory):
    bridge.require(directory in READINESS_DIRECTORIES,'READINESS_DIRECTORY_NOT_ALLOWLISTED')
    folder=root/directory;path=folder/'readiness-v1.json';r=P.read_json(path)
    bridge.require(r.get('status')=='V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED' and set(r.get('checks',{}))==
                   {'mysqlSchema','catalogMovie','externalTvAbsence','freshness','stableCatalogAndSchema','eventOrder','tmdbIdentities'}
                   and all(v=='READY' for v in r['checks'].values()) and preflight.fresh(r.get('observedAt')),'V2_PREFLIGHT_NOT_READY_OR_STALE_NO_KEY_READ')
    bridge.require(r['sourceManifestSha256']==P.sha(folder/'source-v1.json') and set(r['evidenceSha256'])==
                   {'local-initial/report.json','tmdb/report.json','local-final/report.json'},'V2_PREFLIGHT_HASH_SET')
    for rel,h in r['evidenceSha256'].items():bridge.require(P.sha(folder/rel)==h,'V2_PREFLIGHT_EVIDENCE_DRIFT')
    if directory==preflight.BASE:preflight.require_valid_tmdb(root)
    else:
        source=P.read_json(folder/'source-v1.json')
        bridge.require(set(source)=={'protocol','parentSourceManifestSha256','readOnlyScopeApproved','maxTmdbGets','maxDatabaseBatches','openAiCalls','serviceDatabaseWrites','sourceSha256'}
                       and source.get('protocol')=='V2_READ_ONLY_REFRESH_V1' and source.get('parentSourceManifestSha256')==P.sha(root/preflight.BASE/'source-v1.json')
                       and source.get('readOnlyScopeApproved') is True and source.get('maxTmdbGets')==6 and source.get('maxDatabaseBatches')==2
                       and source.get('openAiCalls')==source.get('serviceDatabaseWrites')==0,'REFRESH_SCOPE_NOT_REVIEWED')
        expected={'scripts/external_integration_v2_refresh.py','scripts/test_external_integration_v2_refresh.py','scripts/check_external_integration_v2_refresh.ps1',
                  'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshCheck.java','src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshTest.java',
                  'docs/AI_EXTERNAL_INTEGRATION_V2_REFRESH_2026-12-01.md'}
        bridge.require(set(source.get('sourceSha256',{}))==expected,'REFRESH_SOURCE_SET')
        for rel,h in source['sourceSha256'].items():bridge.require(P.sha(P.inside(root,rel))==h,'REFRESH_SOURCE_DRIFT')
        first=P.read_json(folder/'local-initial/report.json');last=P.read_json(folder/'local-final/report.json');remote=P.read_json(folder/'tmdb/report.json')
        bridge.require(all(v=='READY' for v in preflight.local_checks(first).values()) and all(v=='READY' for v in preflight.local_checks(last).values())
                       and preflight.facts(first)==preflight.facts(last) and preflight.fresh(first.get('observedAt')) and preflight.fresh(last.get('observedAt'))
                       and remote.get('status')=='OBSERVED_V2_PUBLIC_IDENTITIES' and type(remote.get('tmdbGets')) is int and 3<=remote['tmdbGets']<=6
                       and remote.get('openAiCalls')==remote.get('databaseCalls')==0 and preflight.fresh(remote.get('finishedAt')),'REFRESH_FACTS_OR_FRESHNESS')
        bridge.require(r.get('tmdbGets')==remote['tmdbGets'] and r.get('maxTmdbGets')==6 and r.get('databaseBatches')==2
                       and r.get('openAiCalls')==r.get('serviceDatabaseWrites')==0 and r.get('paidExecutionApproved') is False and r.get('liveReady') is False,'REFRESH_COUNTERS')
        identities=P.read_json(root/preflight.prepared.review.FIXTURE)['identities'];tv=remote.get('tvCandidates',[]);movie=remote.get('movie',{})
        bridge.require(len(tv)==1 and all(tv[0].get(k)==v for k,v in identities['externalTv'].items()) and
                       all(movie.get(k)==v for k,v in identities['catalogMovie'].items() if k!='contentId'),'REFRESH_IDENTITY_MISMATCH')
        for row in [*tv,movie]:
            bridge.require(set(row)=={'media','tmdbId','title','originalTitle','releaseDate','sourceUrl','fetchedAt'} and preflight.fresh(row['fetchedAt'])
                           and datetime.fromisoformat(first['observedAt'])<=datetime.fromisoformat(row['fetchedAt'])<=datetime.fromisoformat(remote['finishedAt'])
                           and row['sourceUrl']=='https://www.themoviedb.org/'+('tv' if row['media']=='TV' else 'movie')+'/'+str(row['tmdbId']),'REFRESH_PUBLIC_PROJECTION')
        bridge.require(datetime.fromisoformat(first['observedAt'])<=datetime.fromisoformat(remote['finishedAt'])<=datetime.fromisoformat(last['observedAt']), 'REFRESH_EVENT_ORDER')
        markers=list((folder/'tmdb').glob('attempt-*.lock'));bridge.require(len(markers)==remote['tmdbGets'],'REFRESH_ATTEMPT_COUNT')
        for i in range(1,remote['tmdbGets']+1):
            m=P.read_json(folder/'tmdb'/f'attempt-{i}.lock');bridge.require(m.get('sequence')==i and preflight.fresh(m.get('reservedAt')),'REFRESH_ATTEMPT_RECEIPT')
    return path


def approved_entry(root,approval_path):
    preflight.OLD.working_only(root);check(root)
    a=P.read_json(approval_path);directory=a.get('readinessDirectory');path=validate_readiness(root,directory)
    manifest=root/BASE/'prepared-v1.json'
    validate_approval(a,P.sha(root/directory/'source-v1.json'),P.sha(path),P.sha(manifest))
    scenarios=P.read_json(root/preflight.prepared.review.FIXTURE)['scenarios']
    # Exactly the original global allocation path. Any v1/v2 claim blocks either protocol permanently.
    lease=bridge.ledger.CanonicalLease(preflight.OLD.CANONICAL/bridge.ledger.LEASE_PATH,scenarios)
    bridge.ledger.durable(lease.directory/'v2-binding.json',dict(scope=SCOPE,approvalSha256=P.sha(approval_path),driverManifestSha256=P.sha(manifest)))
    return launch_paid(root,lease,a['accountIds'])


def launch_paid(root,lease,accounts):
    # Called only after the explicit approval, freshness, source/bytecode and shared-claim gates.
    key=os.environ.get('OPENAI_API_KEY','');token=os.environ.get('APP_TMDB_READACCESSTOKEN','')
    lease.require(bool(key.strip()) and bool(token.strip()),'PRIVATE_PROVIDER_CONFIGURATION_REQUIRED')
    session=bridge.Session(lease,lease.scenarios,bridge.RemoteTransport(key,token),'APPROVED',accounts)
    session.hello_hook=lambda:check(root)
    server=bridge.server(session);worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    child=dict(os.environ);child.pop('OPENAI_API_KEY',None);child.pop('APP_TMDB_READACCESSTOKEN',None)
    child['INTEGRATION_V2_BRIDGE']='http://127.0.0.1:'+str(server.server_port);child['INTEGRATION_V2_SESSION']=session.secret
    try:
        with (lease.directory/'driver.log').open('x',encoding='utf-8') as log:
            result=subprocess.run([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIntegrationV2DriverCheck',
                                   '-Dexternal.driver.v2.run=APPROVED_V2','test'],cwd=root,env=child,stdout=log,stderr=subprocess.STDOUT,timeout=960)
        bridge.require(result.returncode==0 and lease.index==11 and not lease.stopped and lease.calls=={'CLASSIFY':11,'WEB':5}
                       and str(lease.reserved)=='1.37' and lease.current is None and lease.pending is None,'DRIVER_STOPPED_REVIEW_REQUIRED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW',calls=lease.calls,reservedUsd=str(lease.reserved),humanReview='PENDING',actualBilling='UNKNOWN')
    except Exception:
        lease.stopped=True;lease.event('DRIVER_STOPPED_REVIEW_REQUIRED',{'reason':'DETAILS_WITHHELD_NO_RESUME'});raise P.PreparationError('DRIVER_STOPPED_REVIEW_REQUIRED') from None
    finally:server.shutdown();server.server_close();worker.join(timeout=5)


def fake_classification(s):
    sid=s['id'];title='amazing digital circus' if sid=='A1' else '대도시의 사랑법' if sid in {'B1','D1'} else None
    op=dict(route='DETAIL',media='MOVIE' if sid=='B1' else 'ANY',title=title,contentId=None,
            releaseYear=2024 if sid in {'B1','D1'} else None,referenceTurn=None if title else 1,
            referencePosition=None if title else 1 if sid=='A2' else 0)
    if sid=='C1':op=dict(route='CLARIFY',reason=None,source=None)
    return json.dumps(dict(composition=dict(requests=[op],comparison=False,splitAfter=None),constraints=[]),ensure_ascii=False)


def envelope(text,search=None,citation=None):
    part=dict(type='output_text',text=text,annotations=[] if citation is None else [citation])
    output=[] if search is None else [search]
    output.append(dict(id='msg_synthetic',type='message',status='completed',role='assistant',content=[part]))
    r=dict(id='resp_synthetic',object='response',created_at=1,model='gpt-6-luna',status='completed',output=output,
           usage=dict(input_tokens=10,output_tokens=3,total_tokens=13))
    if search:r['tool_usage']={'web_search':{'num_requests':1}}
    return json.dumps(r,ensure_ascii=False).encode()


class SyntheticTransport:
    def request(self,kind,path,body,timeout):
        if kind=='SDK':
            r=bridge.decode(body);s=self.session.lease.current
            if 'tools' not in r:return envelope(fake_classification(s))
            w=bridge.work(s);purpose=s['purpose'];tv=s['room']=='A'
            url='https://www.netflix.com/kr/title/123' if purpose=='OTT_KR' else 'https://namu.wiki/w/'+w['title'] if purpose=='REVIEW_KEYWORDS_KR' else 'https://www.netflix.com/tudum/top10/south-korea/tv' if tv else 'https://www.kobis.or.kr/kobis/business/stat/boxs/findDailyBoxOfficeList.do'
            text='합성 출처 자료'
            if purpose!='OTT_KR':
                day=(datetime.now(timezone(timedelta(hours=9)))-timedelta(days=1)).date().isoformat();review=purpose=='REVIEW_KEYWORDS_KR'
                text=json.dumps(dict(title=w['title'],year=2023 if tv else 2024,region='KR',metric='REVIEW_KEYWORDS' if review else 'PLATFORM_RANK' if tv else 'AUDIENCE',
                    periodStart=None if review else day,periodEnd=None if review else day,points=[dict(keyword='합성',text='합성 검사 자료입니다.',sourceUrl=url)]),ensure_ascii=False)
            cite=dict(type='url_citation',start_index=0,end_index=1,url=url,title=w['title']+(' - 나무위키' if purpose=='REVIEW_KEYWORDS_KR' else ' | 넷플릭스'))
            search=dict(id='ws_synthetic',type='web_search_call',status='completed',action=dict(type='search',query='synthetic',sources=[dict(type='url',url=url)]))
            return envelope(text,search,cite)
        if kind=='TMDB':
            p=urlsplit(path).path
            if p=='/3/search/multi':data={'page':1,'results':[dict(id=261145,adult=False,media_type='tv',name='어메이징 디지털 서커스',first_air_date='2023-10-13'),dict(id=888888,adult=False,media_type='tv',name='다른 합성 작품',first_air_date='2023-01-01')]}
            else:
                tv='/tv/' in p;other=p.endswith('/888888');title='다른 합성 작품' if other else '어메이징 디지털 서커스' if tv else '대도시의 사랑법'
                data=dict(id=int(p.rsplit('/',1)[1]),overview='합성 줄거리',genres=[dict(id=1,name='드라마')]);data['name' if tv else 'title']=title
                data['original_name' if tv else 'original_title']='Other' if other else 'The Amazing Digital Circus' if tv else 'Love in the Big City'
                data['first_air_date' if tv else 'release_date']='2023-01-01' if other else '2023-10-13' if tv else '2024-10-01'
                data['aggregate_credits' if tv else 'credits']=dict(cast=[dict(id=1,name='합성 배우')],crew=[])
            return json.dumps(data,ensure_ascii=False).encode()
        raise AssertionError('Synthetic driver cannot contact a real service')


def offline_bridge(folder):
    folder=folder.resolve()
    bridge.require(folder.is_relative_to(ROOT/'target') and not folder.is_relative_to(ROOT/bridge.ledger.LEASE_PATH),'OFFLINE_FOLDER_SCOPE')
    scenarios=P.read_json(ROOT/preflight.prepared.review.FIXTURE)['scenarios'];clock=[0.0]
    lease=bridge.ledger.CanonicalLease(folder,scenarios,lambda:clock[0]);transport=SyntheticTransport()
    session=bridge.Session(lease,scenarios,transport,'OFFLINE',advance=lambda n:clock.__setitem__(0,clock[0]+n));transport.session=session
    server=bridge.server(session)
    # Captured privately by the Java test process, never inherited into the Maven log.
    print(json.dumps(dict(uri='http://127.0.0.1:'+str(server.server_port),credential=session.secret)),flush=True)
    try:server.serve_forever()
    finally:server.server_close()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);g=parser.add_mutually_exclusive_group()
    g.add_argument('--prepare',action='store_true');g.add_argument('--check',action='store_true');g.add_argument('--approved-entry',type=Path)
    g.add_argument('--offline-bridge',type=Path);g.add_argument('--live',action='store_true');a=parser.parse_args(argv)
    try:
        bridge.require(not a.live,'USE_EXPLICIT_V2_APPROVAL_NO_KEY_READ')
        if a.offline_bridge:offline_bridge(a.offline_bridge);return 0
        if a.prepare:prepare();result=dict(status='DRIVER_PREPARED_NOT_APPROVED')
        elif a.check:check(ROOT);result=dict(status='DRIVER_PINS_UNCHANGED')
        elif a.approved_entry:result=approved_entry(ROOT,a.approved_entry)
        else:result=dict(status='DISABLED_NO_KEY_READ_NO_DATABASE',openAiCalls=0,newLiveReservations=0)
        print(json.dumps(result));return 0
    except (P.PreparationError,OSError,ValueError,KeyError,TypeError):print('{"status":"DRIVER_BLOCKED_NO_RETRY_DETAILS_WITHHELD"}');return 2


if __name__=='__main__':raise SystemExit(main())
