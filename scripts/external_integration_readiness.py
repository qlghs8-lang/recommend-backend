"""Narrow read-only local schema/catalog and bounded public TMDB identity readiness. Never OpenAI."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import external_integration as preparation
from catalog_pool import CatalogError, LocalCatalog

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = Path('C:/Users/jaehyeon/recommend-backend')
BASE = 'target/external-integration-readiness-20261201'
FILES = ('scripts/external_integration_readiness.py','scripts/test_external_integration_readiness.py',
         'scripts/external_integration_gate.py','scripts/test_external_integration_gate.py',
         'scripts/check_external_integration_readiness.ps1',
         'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityReadinessCheck.java',
         'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityReadinessTest.java')
SQL = """SET SESSION MAX_EXECUTION_TIME=3000;
START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;
SELECT JSON_OBJECT('kind','catalog','id',id,'media',type,'title',title,'releaseDate',release_date)
 FROM contents WHERE LOWER(title) IN ('amazing digital circus','the amazing digital circus','어메이징 디지털 서커스','대도시의 사랑법') ORDER BY id LIMIT 11;
SELECT JSON_OBJECT('kind','column','table',TABLE_NAME,'column',COLUMN_NAME,'type',DATA_TYPE,'length',CHARACTER_MAXIMUM_LENGTH,'nullable',IS_NULLABLE)
 FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('chat_messages','chat_rooms') ORDER BY TABLE_NAME,ORDINAL_POSITION LIMIT 40;
SELECT JSON_OBJECT('kind','engine','table',TABLE_NAME,'engine',ENGINE)
 FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('contents','users','chat_messages','chat_rooms','catalog_import_sources') ORDER BY TABLE_NAME LIMIT 6;
ROLLBACK;
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write('\n');stream.flush()
        import os
        os.fsync(stream.fileno())


def working_only(root):
    if root.resolve() != CANONICAL.resolve():
        raise preparation.PreparationError('READINESS_REQUIRES_WORKING_CHECKOUT')


def source_snapshot(root):
    preparation.check(root)
    return dict(previousPreparationSha256=preparation.sha(root/preparation.BASE/preparation.PREPARED),
                sourceSha256={p:preparation.sha(root/p) for p in FILES},openAiCalls=0)


def prepare_sources(root=ROOT):
    data=source_snapshot(root);path=root/BASE/'source-v1.json'
    if path.exists():
        if preparation.read_json(path)!=data:raise preparation.PreparationError('READINESS_SOURCE_DRIFT_NO_REPIN')
    else:write_new(path,data)
    return data


def check_sources(root=ROOT):
    if preparation.read_json(root/BASE/'source-v1.json')!=source_snapshot(root):
        raise preparation.PreparationError('READINESS_SOURCE_DRIFT_NO_REPIN')


def validate_local(lines):
    rows = [json.loads(line) for line in lines.splitlines() if line]
    if len(rows)>55 or any(r.get('kind') not in {'catalog','column','engine'} for r in rows):
        raise preparation.PreparationError('LOCAL_PROJECTION_INVALID')
    catalog = [r for r in rows if r['kind']=='catalog']
    if len(catalog)>10:
        raise preparation.PreparationError('CATALOG_MATCH_BOUND')
    for r in catalog:
        if set(r)!={'kind','id','media','title','releaseDate'} or type(r['id']) is not int or r['id']<1 or r['media'] not in {'MOVIE','TV'}:
            raise preparation.PreparationError('CATALOG_PROJECTION_INVALID')
    columns = {(r['table'],r['column']):r for r in rows if r['kind']=='column'}
    engines = {r['table']:r['engine'] for r in rows if r['kind']=='engine'}
    external = columns.get(('chat_messages','external_references'),{})
    required = {'chat_messages':{'id','room_id','role','text','content_references','recommendation_provenance','external_references','created_at'},
                'chat_rooms':{'id','user_id','title','created_at','updated_at','message_count'}}
    schema = (external.get('type')=='varchar' and external.get('length')==2000 and external.get('nullable')=='YES'
              and all((table,col) in columns for table, cols in required.items() for col in cols)
              and all(engines.get(t)=='InnoDB' for t in ('contents','users','chat_messages','chat_rooms')))
    return dict(status='READ_ONLY_OBSERVED',observedAt=now(),catalog=catalog,columns=list(columns.values()),engines=engines,
                mysqlSchema='READY' if schema else 'BLOCKED_SCHEMA',serviceDatabaseWrites=0,openAiCalls=0,
                testAccounts='UNVERIFIED_NO_PRIVATE_ACCOUNT_READ')


def inspect_bindings(root=ROOT, db_factory=LocalCatalog):
    working_only(root);check_sources(root)
    local=preparation.read_json(root/BASE/'local-v1/report.json')
    tmdb=preparation.read_json(root/BASE/'tmdb-v1/report.json')
    if local.get('status')!='READ_ONLY_OBSERVED' or tmdb.get('status')!='OBSERVED_PUBLIC_IDENTITIES':
        raise preparation.PreparationError('IDENTITY_AND_LOCAL_SNAPSHOT_REQUIRED')
    keys=set()
    for row in tmdb.get('queries',[]):
        for candidate in row.get('candidates',[]):
            media=candidate.get('media');tmdb_id=candidate.get('tmdbId')
            if media not in {'MOVIE','TV'} or type(tmdb_id) is not int or not 1<=tmdb_id<=2147483647:
                raise preparation.PreparationError('MAPPING_IDENTITY_INVALID')
            keys.add((media,tmdb_id))
    if not 1<=len(keys)<=4:raise preparation.PreparationError('MAPPING_SCOPE_INVALID')
    folder=root/BASE/'bindings-v1';write_new(folder/'run.lock',{'startedAt':now(),'identityCount':len(keys)})
    if 'catalog_import_sources' not in local.get('engines',{}):
        report=dict(status='OPTIONAL_MAPPING_TABLE_ABSENT',matches=[],serviceDatabaseWrites=0,openAiCalls=0)
    else:
        predicates=' OR '.join("(s.media_type='%s' AND s.tmdb_id=%d)" % k for k in sorted(keys))
        sql="SET SESSION MAX_EXECUTION_TIME=3000; START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;\n"
        sql+="SELECT JSON_OBJECT('contentId',c.id,'media',c.type,'title',c.title,'releaseDate',c.release_date,'tmdbId',s.tmdb_id) FROM catalog_import_sources s JOIN contents c ON c.id=s.content_id AND c.type=s.media_type WHERE "+predicates+" ORDER BY c.id LIMIT 9;\nROLLBACK;"
        try:
            matches=[json.loads(line) for line in db_factory().run(sql).splitlines() if line]
            if len(matches)>8 or any(set(r)!={'contentId','media','title','releaseDate','tmdbId'} or (r['media'],r['tmdbId']) not in keys for r in matches):
                raise preparation.PreparationError('MAPPING_PROJECTION_INVALID')
            report=dict(status='READ_ONLY_OBSERVED',matches=matches,observedAt=now(),serviceDatabaseWrites=0,openAiCalls=0)
        except (OSError,ValueError,KeyError,TypeError,CatalogError,preparation.PreparationError):
            report=dict(status='STOPPED_REVIEW_REQUIRED',reason='MAPPING_QUERY_FAILED_DETAILS_WITHHELD',matches=[],serviceDatabaseWrites=0,openAiCalls=0)
    write_new(folder/'report.json',report);return report


def inspect_local(root=ROOT, db_factory=LocalCatalog):
    working_only(root);check_sources(root)
    folder=root/BASE/'local-v1';folder.mkdir(parents=True,exist_ok=True)
    # This marker is consumed even on connection failure. No automatic retry or overwritten receipt.
    write_new(folder/'run.lock',{'scope':'fixed public titles and chat metadata only','startedAt':now()})
    try:
        report=validate_local(db_factory().run(SQL))
    except (OSError,ValueError,KeyError,TypeError,CatalogError,preparation.PreparationError):
        report=dict(status='STOPPED_REVIEW_REQUIRED',reason='LOCAL_QUERY_FAILED_DETAILS_WITHHELD',serviceDatabaseWrites=0,openAiCalls=0)
    write_new(folder/'report.json',report)
    return report


def inspect_tmdb(root=ROOT, process=subprocess.run):
    working_only(root);check_sources(root)
    folder=root/BASE/'tmdb-v1';folder.mkdir(parents=True,exist_ok=True)
    write_new(folder/'launcher.lock',{'startedAt':now(),'maxTmdbGets':6,'openAiCalls':0})
    # The PowerShell wrapper supplies only the TMDB token in the child process environment.
    import os
    env={**os.environ,'EXTERNAL_IDENTITY_RUN':'PUBLIC_IDENTITIES_NO_OPENAI_V1'}
    try:
        with (folder/'maven.log').open('x',encoding='utf-8') as log:
            result=process([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIdentityReadinessCheck','test'],cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
        report=preparation.read_json(folder/'report.json')
        if result.returncode or report.get('status')!='OBSERVED_PUBLIC_IDENTITIES' or not 0<=report.get('tmdbGets',99)<=6:
            raise preparation.PreparationError('PUBLIC_IDENTITY_CHECK_STOPPED')
        return report
    except (OSError,ValueError,subprocess.SubprocessError,preparation.PreparationError):
        # Do not overwrite a partial provider report or attempt another request.
        return dict(status='STOPPED_REVIEW_REQUIRED',reason='PUBLIC_IDENTITY_CHECK_STOPPED',openAiCalls=0)


def assess(local, tmdb, bindings=None):
    rows=tmdb.get('queries',[])
    by_query={r['query']:r for r in rows if isinstance(r,dict) and 'query' in r}
    tv=by_query.get('amazing digital circus',{}).get('candidates',[])
    shared=by_query.get('대도시의 사랑법',{}).get('candidates',[])
    tv=[r for r in tv if r.get('media')=='TV' and r.get('tmdbId')==261145 and r.get('releaseDate')=='2023-10-13']
    movie=[r for r in shared if r.get('media')=='MOVIE' and str(r.get('releaseDate','')).startswith('2024-')]
    series=[r for r in shared if r.get('media')=='TV' and str(r.get('releaseDate','')).startswith('2024-')]
    catalog=local.get('catalog',[])
    tv_catalog=[r for r in catalog if r['title'].lower() in {'amazing digital circus','the amazing digital circus','어메이징 디지털 서커스'}]
    film_catalog=[r for r in catalog if r['title']=='대도시의 사랑법' and str(r.get('releaseDate','')).startswith('2024-')]
    observed=(local.get('status')=='READ_ONLY_OBSERVED' and tmdb.get('status')=='OBSERVED_PUBLIC_IDENTITIES'
              and len(rows)==2 and set(by_query)=={'amazing digital circus','대도시의 사랑법'}
              and all(r.get('status')=='FOUND' for r in rows))
    checks=dict(mysqlSchema=local.get('mysqlSchema','UNVERIFIED'),
                tvIdentity='READY' if observed and len(tv)==1 else 'BLOCKED_IDENTITY',movieIdentity='READY' if observed and len(movie)==1 else 'BLOCKED_IDENTITY',
                ambiguousCandidates='READY' if observed and len(movie)==1 and len(series)==1 else 'BLOCKED_NOT_TWO_CANDIDATES',
                catalogAbsence='READY' if observed and not tv_catalog and not film_catalog and bindings is not None
                    and bindings.get('status') in {'READ_ONLY_OBSERVED','OPTIONAL_MAPPING_TABLE_ABSENT'} and not bindings.get('matches') else 'BLOCKED_CATALOG_OR_UNOBSERVED')
    return dict(status='PUBLIC_PREFLIGHT_READY' if all(v=='READY' for v in checks.values()) else 'BLOCKED_PRECONDITION',
                checks=checks,identities=dict(tv=tv,movie=movie,series=series),catalogMatches=catalog,mappingMatches=(bindings or {}).get('matches',[]),
                observedAt=now(),liveReady=False,openAiCalls=0,serviceDatabaseWrites=0,
                remainingChecks=['explicitPaidExecutionRequest','currentPricing','remainingOverallBudget','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection'])


def summary(root=ROOT):
    check_sources(root)
    local=preparation.read_json(root/BASE/'local-v1/report.json')
    tmdb=preparation.read_json(root/BASE/'tmdb-v1/report.json')
    bindings=preparation.read_json(root/BASE/'bindings-v1/report.json')
    result=assess(local,tmdb,bindings)
    result['evidenceSha256']={p:preparation.sha(root/BASE/p) for p in ('local-v1/report.json','tmdb-v1/report.json','bindings-v1/report.json')}
    path=root/BASE/'readiness-v1.json';write_new(path,result)
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);m=parser.add_mutually_exclusive_group()
    m.add_argument('--inspect-local',action='store_true');m.add_argument('--inspect-tmdb',action='store_true');m.add_argument('--inspect-bindings',action='store_true');m.add_argument('--summary',action='store_true');m.add_argument('--prepare',action='store_true')
    args=parser.parse_args(argv)
    try:
        if args.prepare:prepare_sources();result=dict(status='READINESS_SOURCES_PINNED',openAiCalls=0)
        elif args.inspect_local:result=inspect_local()
        elif args.inspect_tmdb:result=inspect_tmdb()
        elif args.inspect_bindings:result=inspect_bindings()
        elif args.summary:result=summary()
        else:result=dict(status='DISABLED_READ_ONLY_PROBES_REQUIRE_EXPLICIT_FLAGS',openAiCalls=0,serviceDatabaseWrites=0)
        # Public data may be inspected in the local reports; keep console output small and sanitized.
        print(json.dumps({k:v for k,v in result.items() if k in {'status','checks','mysqlSchema','openAiCalls','serviceDatabaseWrites','tmdbGets'}},ensure_ascii=False));return 0
    except (OSError,ValueError,KeyError,TypeError,preparation.PreparationError):
        print(json.dumps(dict(status='BLOCKED_NO_RETRY',openAiCalls=0)));return 2


if __name__=='__main__':raise SystemExit(main())
