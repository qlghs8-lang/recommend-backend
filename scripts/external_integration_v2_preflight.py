"""One-shot v2 read-only public preflight. Never OpenAI, paid approval, DDL or DML."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import external_integration_v2 as prepared
from catalog_pool import CatalogError,LocalCatalog

ROOT=Path(__file__).resolve().parents[1]
OLD=prepared.review.readiness
P=prepared.review.prior
BASE='target/external-integration-v2-preflight-20261201'
FILES=('scripts/external_integration_v2_preflight.py','scripts/test_external_integration_v2_preflight.py',
       'scripts/check_external_integration_v2_preflight.ps1',
       'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2PreflightCheck.java',
       'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2PreflightTest.java',
       'docs/AI_EXTERNAL_INTEGRATION_V2_PREFLIGHT_2026-12-01.md')
SQL=OLD.SQL.replace("WHERE LOWER(title) IN", "WHERE id=352 OR LOWER(title) IN").replace('ROLLBACK;',"""SELECT JSON_OBJECT('kind','mapping','contentId',s.content_id,'media',s.media_type,'tmdbId',s.tmdb_id,
 'title',c.title,'catalogMedia',c.type,'releaseDate',c.release_date)
 FROM catalog_import_sources s LEFT JOIN contents c ON c.id=s.content_id
 WHERE s.content_id=352 OR (s.media_type='MOVIE' AND s.tmdb_id=1154154) OR (s.media_type='TV' AND s.tmdb_id=261145)
 ORDER BY s.content_id,s.media_type,s.tmdb_id LIMIT 11;
ROLLBACK;""")


def require(ok,reason):prepared.review.require(ok,reason)
def write(path,data):OLD.write_new(path,data)
def now():return datetime.now(timezone.utc)
def fresh(value):
    try:return -5<=(now()-datetime.fromisoformat(value)).total_seconds()<=1800
    except (ValueError,TypeError):return False


def source_snapshot(root):
    prepared.check(root)
    return dict(protocol='V2_READ_ONLY_PREFLIGHT_V1',previousPreparationSha256=P.sha(root/prepared.PREPARED),
                sourceSha256={r:P.sha(root/r) for r in FILES},maxTmdbGets=6,maxDatabaseBatches=2,
                openAiCalls=0,serviceDatabaseWrites=0,liveReady=False)


def prepare(root=ROOT):
    data=source_snapshot(root);path=root/BASE/'source-v1.json'
    if path.exists():require(P.read_json(path)==data,'V2_PREFLIGHT_SOURCE_DRIFT_NO_REPIN')
    else:write(path,data)
    return data


def check(root=ROOT):
    require(P.read_json(root/BASE/'source-v1.json')==source_snapshot(root),'V2_PREFLIGHT_SOURCE_DRIFT_NO_REPIN')


def local_checks(data):
    catalog=data.get('catalog',[]);mappings=data.get('mappings',[])
    movie=[r for r in catalog if r.get('id')==352]
    expected=dict(id=352,kind='catalog',media='MOVIE',title='대도시의 사랑법',releaseDate='2024-10-01')
    films=[r for r in catalog if r.get('title')=='대도시의 사랑법' and r.get('media')=='MOVIE'
           and str(r.get('releaseDate','')).startswith('2024-')]
    bound=[r for r in mappings if r['contentId']==352 or r['media']=='MOVIE' and r['tmdbId']==1154154]
    mapping=dict(kind='mapping',contentId=352,media='MOVIE',tmdbId=1154154,title='대도시의 사랑법',catalogMedia='MOVIE',releaseDate='2024-10-01')
    absent=not any(r['title'].lower() in {'amazing digital circus','the amazing digital circus','어메이징 디지털 서커스'} for r in catalog)
    absent=absent and not any(r['media']=='TV' and r['tmdbId']==261145 for r in mappings)
    observed=data.get('status')=='READ_ONLY_OBSERVED'
    return dict(mysqlSchema='READY' if observed and data.get('mysqlSchema')=='READY' and data.get('engines',{}).get('catalog_import_sources')=='InnoDB' else 'BLOCKED_SCHEMA',
                catalogMovie='READY' if observed and movie==[expected] and films==[expected] and bound==[mapping] else 'BLOCKED_CATALOG_IDENTITY_OR_MAPPING',
                externalTvAbsence='READY' if observed and absent else 'BLOCKED_EXTERNAL_TV_REGISTERED_OR_UNOBSERVED')


def parse_local(lines):
    rows=[json.loads(line) for line in lines.splitlines() if line]
    require(len(rows)<=66 and all(isinstance(r,dict) for r in rows),'V2_LOCAL_PROJECTION_INVALID')
    mappings=[r for r in rows if r.get('kind')=='mapping']
    require(len(mappings)<=10,'V2_MAPPING_ROW_BOUND')
    for row in mappings:
        require(set(row)=={'kind','contentId','media','tmdbId','title','catalogMedia','releaseDate'}
                and type(row['contentId']) is int and row['contentId']>0 and type(row['tmdbId']) is int
                and row['media'] in {'MOVIE','TV'} and 1<=row['tmdbId']<=2147483647
                and (row['contentId']==352 or (row['media'],row['tmdbId']) in {('MOVIE',1154154),('TV',261145)}),
                'V2_MAPPING_PROJECTION_INVALID')
    other=[r for r in rows if r.get('kind')!='mapping']
    columns=[(r.get('table'),r.get('column')) for r in other if r.get('kind')=='column']
    engines=[r.get('table') for r in other if r.get('kind')=='engine']
    require(len(columns)==len(set(columns)) and len(engines)==len(set(engines)),'V2_DUPLICATE_SCHEMA_PROJECTION')
    data=OLD.validate_local('\n'.join(json.dumps(r) for r in other))
    data['mappings']=mappings;data['checks']=local_checks(data)
    return data


def local(root=ROOT,final=False,db_factory=LocalCatalog):
    OLD.working_only(root);check(root)
    if final:require_valid_tmdb(root)
    folder=root/BASE/('local-final' if final else 'local-initial')
    write(folder/'run.lock',dict(startedAt=now().isoformat(),scope='fixed public identity / schema only'))
    try:data=parse_local(db_factory().run(SQL))
    except (OSError,ValueError,KeyError,TypeError,CatalogError,P.PreparationError):
        data=dict(status='STOPPED_REVIEW_REQUIRED',reason='V2_LOCAL_QUERY_FAILED_DETAILS_WITHHELD',openAiCalls=0,serviceDatabaseWrites=0)
    write(folder/'report.json',data);return data


def tmdb_prerequisites(root=ROOT):
    OLD.working_only(root);check(root)
    initial=P.read_json(root/BASE/'local-initial/report.json')
    require(fresh(initial.get('observedAt')) and all(v=='READY' for v in local_checks(initial).values()),'V2_INITIAL_LOCAL_NOT_READY_OR_EXPIRED')
    return initial


def tmdb(root=ROOT,process=subprocess.run):
    tmdb_prerequisites(root)
    folder=root/BASE/'tmdb';write(folder/'launcher.lock',dict(startedAt=now().isoformat(),maxTmdbGets=6))
    try:
        with (folder/'maven.log').open('x',encoding='utf-8') as log:
            result=process([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIdentityV2PreflightCheck',
                            '-Dexternal.identity.v2.run=PUBLIC_READONLY_V2','test'],cwd=root,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        require(result.returncode==0,'V2_TMDB_CHECK_STOPPED')
        return require_valid_tmdb(root)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError,P.PreparationError):
        # Keep partial reports/attempt markers. A timeout does not refund or permit a second launch.
        return dict(status='STOPPED_REVIEW_REQUIRED',reason='V2_TMDB_CHECK_STOPPED_DETAILS_WITHHELD',openAiCalls=0)


def require_valid_tmdb(root):
    data=P.read_json(root/BASE/'tmdb/report.json')
    require(set(data)=={'status','openAiCalls','databaseCalls','tvCandidates','movie','tmdbGets','maxTmdbGets','finishedAt'}
            and data['openAiCalls']==data['databaseCalls']==0 and data['maxTmdbGets']==6
            and data.get('status')=='OBSERVED_V2_PUBLIC_IDENTITIES' and type(data.get('tmdbGets')) is int
            and 3<=data['tmdbGets']<=6 and fresh(data.get('finishedAt')),'V2_TMDB_REPORT_NOT_READY_OR_EXPIRED')
    identities=prepared.review.prior.read_json(root/prepared.review.FIXTURE)['identities']
    tv=data.get('tvCandidates',[]);movie=data.get('movie',{})
    expected=identities['externalTv'];film=identities['catalogMovie']
    require(len(tv)==1 and all(tv[0].get(k)==v for k,v in expected.items())
            and all(movie.get(k)==v for k,v in film.items() if k!='contentId'),'V2_TMDB_IDENTITY_MISMATCH')
    for row in [*tv,movie]:
        require(set(row)=={'media','tmdbId','title','originalTitle','releaseDate','sourceUrl','fetchedAt'}
                and fresh(row['fetchedAt']) and isinstance(row['originalTitle'],str) and len(row['originalTitle'])<=200
                and row['sourceUrl']=='https://www.themoviedb.org/'+('tv' if row['media']=='TV' else 'movie')+'/'+str(row['tmdbId']),
                'V2_TMDB_PUBLIC_PROJECTION_INVALID')
    folder=root/BASE/'tmdb';markers=list(folder.glob('attempt-*.lock'))
    require(len(markers)==data['tmdbGets'],'V2_TMDB_ATTEMPT_COUNT_MISMATCH')
    for sequence in range(1,data['tmdbGets']+1):
        row=P.read_json(folder/f'attempt-{sequence}.lock')
        require(set(row)=={'sequence','kind','reservedAt'} and row['sequence']==sequence and fresh(row['reservedAt'])
                and isinstance(row['kind'],str) and len(row['kind'])<=30,'V2_TMDB_ATTEMPT_RECEIPT_INVALID')
    return data


def facts(data):return {k:data.get(k) for k in ('catalog','mappings','columns','engines','mysqlSchema')}


def summary(root=ROOT):
    check(root);initial=tmdb_prerequisites(root);remote=require_valid_tmdb(root)
    final=P.read_json(root/BASE/'local-final/report.json');checks=local_checks(final)
    checks['freshness']='READY' if fresh(final.get('observedAt')) else 'BLOCKED_EXPIRED'
    checks['stableCatalogAndSchema']='READY' if facts(initial)==facts(final) else 'BLOCKED_LOCAL_FACTS_CHANGED'
    try:ordered=datetime.fromisoformat(initial['observedAt'])<=datetime.fromisoformat(remote['finishedAt'])<=datetime.fromisoformat(final['observedAt'])
    except (ValueError,TypeError,KeyError):ordered=False
    checks['eventOrder']='READY' if ordered else 'BLOCKED_EVENT_ORDER'
    checks['tmdbIdentities']='READY'
    result=dict(status='V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED' if all(v=='READY' for v in checks.values()) else 'BLOCKED_PRECONDITION',
                checks=checks,observedAt=now().isoformat(),sourceManifestSha256=P.sha(root/BASE/'source-v1.json'),
                evidenceSha256={p:P.sha(root/BASE/p) for p in ('local-initial/report.json','tmdb/report.json','local-final/report.json')},
                tmdbGets=remote['tmdbGets'],maxTmdbGets=6,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,
                paidExecutionApproved=False,liveReady=False,remainingChecks=['explicitPaidExecutionRequest','v2PaidSdkMysqlDriver',
                    'currentPricing','remainingBudget','testAccounts','runtimeIdentity','originalSources','humanReview'])
    write(root/BASE/'readiness-v1.json',result);return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);g=parser.add_mutually_exclusive_group()
    for name in ('prepare','check','inspect-local','tmdb-prerequisites','inspect-tmdb','inspect-final','summary','live'):g.add_argument('--'+name,action='store_true')
    args=parser.parse_args(argv)
    try:
        require(not args.live,'V2_PREFLIGHT_NEVER_PAID_NO_KEY_READ')
        if args.prepare:prepare();result=dict(status='V2_PREFLIGHT_SOURCES_PINNED')
        elif args.check:check();result=dict(status='V2_PREFLIGHT_SOURCES_UNCHANGED')
        elif args.inspect_local:result=local()
        elif args.tmdb_prerequisites:tmdb_prerequisites();result=dict(status='V2_TMDB_PREREQUISITES_READY')
        elif args.inspect_tmdb:result=tmdb()
        elif args.inspect_final:result=local(final=True)
        elif args.summary:result=summary()
        else:result=dict(status='DISABLED_NO_PROBES_NO_KEY_READ')
        print(json.dumps({k:v for k,v in result.items() if k in {'status','checks','tmdbGets','openAiCalls','serviceDatabaseWrites','liveReady'}},ensure_ascii=True))
        require(result.get('status')!='STOPPED_REVIEW_REQUIRED','V2_PROBE_STOPPED_NO_RETRY');return 0
    except (OSError,ValueError,KeyError,TypeError,P.PreparationError):
        print('{"status":"V2_PREFLIGHT_BLOCKED_NO_RETRY_NO_OPENAI"}');return 2


if __name__=='__main__':raise SystemExit(main())
