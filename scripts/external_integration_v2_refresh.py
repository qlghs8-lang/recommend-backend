"""One-shot read-only refresh preparation. Default has no probes or credential reads."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import external_integration_v2_driver as driver

OLD=driver.preflight
P=driver.P
ROOT=Path(__file__).resolve().parents[1]
BASE=driver.REFRESH
PREPARED='target/external-integration-v2-refresh-preparation-20261201/prepared-v1.json'
FILES=('scripts/external_integration_v2_refresh.py','scripts/test_external_integration_v2_refresh.py',
       'scripts/check_external_integration_v2_refresh.ps1',
       'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshCheck.java',
       'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshTest.java',
       'docs/AI_EXTERNAL_INTEGRATION_V2_REFRESH_2026-12-01.md')
require=OLD.require
write=OLD.write


def source(root,approved=False):
    driver.check(root)
    return dict(protocol='V2_READ_ONLY_REFRESH_V1',parentSourceManifestSha256=P.sha(root/OLD.BASE/'source-v1.json'),
                readOnlyScopeApproved=approved,maxTmdbGets=6,maxDatabaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,
                sourceSha256={rel:P.sha(root/rel) for rel in FILES})


def snapshot(root):
    return dict(status='PREPARED_NOT_APPROVED',driverManifestSha256=P.sha(root/driver.BASE/'prepared-v1.json'),
                source=source(root),paidExecutionApproved=False,liveReady=False)


def prepare(root=ROOT):
    data=snapshot(root);path=root/PREPARED
    if path.exists():require(P.read_json(path)==data,'REFRESH_SOURCE_DRIFT_NO_REPIN')
    else:write(path,data)
    return data


def check(root=ROOT):
    require(P.read_json(root/PREPARED)==snapshot(root),'REFRESH_SOURCE_DRIFT_NO_REPIN')


def approve_readonly(root=ROOT):
    """Separate explicit operator step after scope review; never called by prepare/check."""
    OLD.OLD.working_only(root);check(root)
    require(not (root/driver.bridge.ledger.LEASE_PATH).exists(),'PAID_SLOT_ALREADY_CLAIMED')
    write(root/BASE/'source-v1.json',source(root,True))
    return dict(status='READ_ONLY_SCOPE_APPROVED_NOT_PAID',liveReady=False)


def authorized(root):
    OLD.OLD.working_only(root);check(root)
    require(not (root/driver.bridge.ledger.LEASE_PATH).exists(),'PAID_SLOT_ALREADY_CLAIMED')
    require(P.read_json(root/BASE/'source-v1.json')==source(root,True),'REFRESH_READ_ONLY_APPROVAL_REQUIRED')


def initial(root):
    authorized(root)
    data=P.read_json(root/BASE/'local-initial/report.json')
    require(OLD.fresh(data.get('observedAt')) and all(v=='READY' for v in OLD.local_checks(data).values()),'REFRESH_INITIAL_NOT_READY_OR_EXPIRED')
    return data


def local(root=ROOT,final=False,db_factory=None):
    authorized(root)
    if final:initial(root);remote(root)
    folder=root/BASE/('local-final' if final else 'local-initial')
    write(folder/'run.lock',dict(startedAt=OLD.now().isoformat(),scope='fixed public metadata read only'))
    try:
        data=OLD.parse_local((db_factory or OLD.LocalCatalog)().run(OLD.SQL))
    except (OSError,ValueError,KeyError,TypeError,OLD.CatalogError,P.PreparationError):
        data=dict(status='STOPPED_REVIEW_REQUIRED',reason='REFRESH_LOCAL_FAILED_DETAILS_WITHHELD',openAiCalls=0,serviceDatabaseWrites=0)
    write(folder/'report.json',data)
    return data


def remote(root):
    data=P.read_json(root/BASE/'tmdb/report.json')
    require(set(data)=={'status','openAiCalls','databaseCalls','tvCandidates','movie','tmdbGets','maxTmdbGets','finishedAt'}
            and data['status']=='OBSERVED_V2_PUBLIC_IDENTITIES' and type(data['tmdbGets']) is int and 3<=data['tmdbGets']<=6
            and data['maxTmdbGets']==6 and type(data['maxTmdbGets']) is int
            and type(data['openAiCalls']) is int and type(data['databaseCalls']) is int
            and data['openAiCalls']==data['databaseCalls']==0 and OLD.fresh(data['finishedAt']),'REFRESH_TMDB_NOT_READY_OR_EXPIRED')
    identities=P.read_json(root/OLD.prepared.review.FIXTURE)['identities']
    tv=data['tvCandidates'];movie=data['movie'];start=initial(root)['observedAt']
    require(isinstance(tv,list) and len(tv)==1 and isinstance(tv[0],dict) and isinstance(movie,dict) and all(tv[0].get(k)==v for k,v in identities['externalTv'].items())
            and all(movie.get(k)==v for k,v in identities['catalogMovie'].items() if k!='contentId'),'REFRESH_IDENTITY_MISMATCH')
    for row in [*tv,movie]:
        require(set(row)=={'media','tmdbId','title','originalTitle','releaseDate','sourceUrl','fetchedAt'}
                and type(row['tmdbId']) is int and isinstance(row['originalTitle'],str) and 0<len(row['originalTitle'])<=200
                and OLD.fresh(row['fetchedAt']) and datetime.fromisoformat(start)<=datetime.fromisoformat(row['fetchedAt'])<=datetime.fromisoformat(data['finishedAt'])
                and row['sourceUrl']=='https://www.themoviedb.org/'+('tv' if row['media']=='TV' else 'movie')+'/'+str(row['tmdbId']), 'REFRESH_PUBLIC_PROJECTION')
    folder=root/BASE/'tmdb';markers=list(folder.glob('attempt-*.lock'));require(len(markers)==data['tmdbGets'],'REFRESH_ATTEMPT_COUNT')
    kinds=[];times=[]
    for i in range(1,data['tmdbGets']+1):
        m=P.read_json(folder/f'attempt-{i}.lock')
        require(set(m)=={'sequence','kind','reservedAt'} and type(m['sequence']) is int and m['sequence']==i and OLD.fresh(m['reservedAt']), 'REFRESH_ATTEMPT_RECEIPT')
        require(isinstance(m['kind'],str) and len(m['kind'])<=30,'REFRESH_ATTEMPT_KIND')
        kinds.append(m['kind']);times.append(datetime.fromisoformat(m['reservedAt']))
    require(kinds[0]=='SEARCH' and kinds[-1]=='MOVIE:1154154' and 'TV:261145' in kinds and len(kinds)==len(set(kinds)), 'REFRESH_ATTEMPT_SCOPE')
    require(all(re.fullmatch(r'(TV|MOVIE):[1-9][0-9]{0,9}',k) for k in kinds[1:]),'REFRESH_ATTEMPT_SCOPE')
    require(datetime.fromisoformat(start)<=times[0] and times==sorted(times) and times[-1]<=datetime.fromisoformat(data['finishedAt']), 'REFRESH_ATTEMPT_ORDER')
    return data


def tmdb(root=ROOT,process=subprocess.run):
    initial(root);folder=root/BASE/'tmdb'
    write(folder/'launcher.lock',dict(startedAt=OLD.now().isoformat(),maxTmdbGets=6))
    try:
        with (folder/'maven.log').open('x',encoding='utf-8') as log:
            result=process([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIdentityV2RefreshCheck',
                            '-Dexternal.identity.v2.refresh.run=PUBLIC_READONLY_REFRESH_V1','test'],cwd=root,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        require(result.returncode==0,'REFRESH_TMDB_STOPPED')
        return remote(root)
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError,P.PreparationError):
        return dict(status='STOPPED_REVIEW_REQUIRED',reason='REFRESH_TMDB_STOPPED_DETAILS_WITHHELD',openAiCalls=0)


def summary(root=ROOT):
    first=initial(root);tm=remote(root);last=P.read_json(root/BASE/'local-final/report.json')
    checks=OLD.local_checks(last)
    checks['freshness']='READY' if OLD.fresh(last.get('observedAt')) else 'BLOCKED_EXPIRED'
    checks['stableCatalogAndSchema']='READY' if OLD.facts(first)==OLD.facts(last) else 'BLOCKED_FACTS_CHANGED'
    checks['eventOrder']='READY' if datetime.fromisoformat(first['observedAt'])<=datetime.fromisoformat(tm['finishedAt'])<=datetime.fromisoformat(last['observedAt'])<=OLD.now() else 'BLOCKED_EVENT_ORDER'
    checks['tmdbIdentities']='READY'
    report=dict(status='V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED' if all(v=='READY' for v in checks.values()) else 'BLOCKED_PRECONDITION',
                checks=checks,observedAt=OLD.now().isoformat(),sourceManifestSha256=P.sha(root/BASE/'source-v1.json'),
                evidenceSha256={p:P.sha(root/BASE/p) for p in ('local-initial/report.json','tmdb/report.json','local-final/report.json')},
                tmdbGets=tm['tmdbGets'],maxTmdbGets=6,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,
                paidExecutionApproved=False,liveReady=False)
    write(root/BASE/'readiness-v1.json',report)
    if report['status']=='V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED':driver.validate_readiness(root,BASE)
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);group=parser.add_mutually_exclusive_group()
    for name in ('prepare','check','approve-readonly','inspect-local','tmdb-prerequisites','inspect-tmdb','inspect-final','summary','live'):
        group.add_argument('--'+name,action='store_true')
    a=parser.parse_args(argv)
    try:
        require(not a.live,'REFRESH_NEVER_PAID_NO_KEY_READ')
        if a.prepare:prepare();result=dict(status='REFRESH_PREPARED_NOT_APPROVED')
        elif a.check:check();result=dict(status='REFRESH_PINS_UNCHANGED')
        elif a.approve_readonly:result=approve_readonly()
        elif a.inspect_local:result=local()
        elif a.tmdb_prerequisites:initial(ROOT);result=dict(status='REFRESH_PREREQUISITES_READY')
        elif a.inspect_tmdb:result=tmdb()
        elif a.inspect_final:result=local(final=True)
        elif a.summary:result=summary()
        else:result=dict(status='DISABLED_NO_PROBES_NO_KEY_READ')
        print(json.dumps({k:v for k,v in result.items() if k in {'status','checks','tmdbGets','openAiCalls','serviceDatabaseWrites','liveReady'}}))
        require(result.get('status') not in {'STOPPED_REVIEW_REQUIRED','BLOCKED_PRECONDITION'},'REFRESH_STOPPED_NO_RETRY')
        return 0
    except (OSError,ValueError,KeyError,TypeError,P.PreparationError):
        print('{"status":"REFRESH_BLOCKED_NO_RETRY_NO_OPENAI"}');return 2


if __name__=='__main__':raise SystemExit(main())
