import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_readiness as r


def local_rows(catalog=None):
    rows=list(catalog or [])
    for table,columns in {'chat_messages':['id','room_id','role','text','content_references','recommendation_provenance','external_references','created_at'],
                          'chat_rooms':['id','user_id','title','created_at','updated_at','message_count']}.items():
        for col in columns:rows.append(dict(kind='column',table=table,column=col,type='varchar',length=2000 if col=='external_references' else 80,nullable='YES'))
    rows.extend(dict(kind='engine',table=t,engine='InnoDB') for t in ('contents','users','chat_messages','chat_rooms'))
    return rows


def observed_tmdb():
    return dict(status='OBSERVED_PUBLIC_IDENTITIES',tmdbGets=5,queries=[
        dict(query='amazing digital circus',status='FOUND',candidates=[dict(media='TV',tmdbId=261145,title='어메이징 디지털 서커스',releaseDate='2023-10-13')]),
        dict(query='대도시의 사랑법',status='FOUND',candidates=[dict(media='MOVIE',tmdbId=100,title='대도시의 사랑법',releaseDate='2024-01-01'),dict(media='TV',tmdbId=200,title='대도시의 사랑법',releaseDate='2024-01-02')])])


class ReadinessTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=r.ROOT/'target');self.root=Path(self.tmp.name)
        for name in r.FILES:
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/name).read_bytes())
        p=self.root/r.preparation.BASE/r.preparation.PREPARED;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        self.previous=patch.object(r.preparation,'check',return_value=p);self.previous.start()
        self.canonical=patch.object(r,'CANONICAL',self.root);self.canonical.start();r.prepare_sources(self.root)
    def tearDown(self):self.canonical.stop();self.previous.stop();self.tmp.cleanup()
    def test_default_never_opens_database_or_token_or_subprocess(self):
        with patch.object(r,'inspect_local') as db,patch.object(r,'inspect_tmdb') as tmdb:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(0,r.main([]))
            db.assert_not_called();tmdb.assert_not_called();self.assertIn('DISABLED',out.getvalue())
    def test_fixed_sql_is_read_only_bounded_and_contains_no_user_conversation_reads(self):
        self.assertIn('READ ONLY',r.SQL);self.assertIn('MAX_EXECUTION_TIME=3000',r.SQL);self.assertIn('LIMIT 11',r.SQL)
        self.assertNotRegex(r.SQL,r'(?i)\b(INSERT|UPDATE|DELETE|ALTER|CREATE|DROP|TRUNCATE)\b')
        self.assertNotRegex(r.SQL,r'(?i)FROM\s+(users|chat_messages|chat_rooms)\b')
    def test_local_probe_records_only_schema_and_fixed_public_catalog_once(self):
        db=Mock();db.run.return_value='\n'.join(json.dumps(v) for v in local_rows())
        factory=Mock(return_value=db);result=r.inspect_local(self.root,factory)
        self.assertEqual('READY',result['mysqlSchema']);self.assertEqual(0,result['serviceDatabaseWrites']);db.run.assert_called_once_with(r.SQL)
        with self.assertRaises(OSError):r.inspect_local(self.root,factory)
        factory.assert_called_once()
    def test_missing_or_wrong_external_column_blocks_without_repair(self):
        rows=local_rows();rows=[v for v in rows if v.get('column')!='external_references']
        self.assertEqual('BLOCKED_SCHEMA',r.validate_local('\n'.join(map(json.dumps,rows)))['mysqlSchema'])
        rows=local_rows()
        for v in rows:
            if v.get('column')=='external_references':v['length']=100
        self.assertEqual('BLOCKED_SCHEMA',r.validate_local('\n'.join(map(json.dumps,rows)))['mysqlSchema'])
    def test_query_error_is_sanitized_and_marker_retained(self):
        factory=Mock(side_effect=r.CatalogError('private-db-marker'))
        result=r.inspect_local(self.root,factory);self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status']);self.assertNotIn('private-db-marker',json.dumps(result));self.assertTrue((self.root/r.BASE/'local-v1/run.lock').exists())
    def test_source_or_previous_preparation_change_is_not_re_pinned(self):
        path=self.root/r.BASE/'source-v1.json';before=path.read_bytes();(self.root/r.FILES[0]).write_text('changed',encoding='utf-8')
        with self.assertRaises(r.preparation.PreparationError):r.prepare_sources(self.root)
        with self.assertRaises(r.preparation.PreparationError):r.check_sources(self.root)
        self.assertEqual(before,path.read_bytes())
    def test_execution_copy_rejects_before_database_or_marker(self):
        factory=Mock()
        with patch.object(r,'CANONICAL',self.root/'other'):
            with self.assertRaises(r.preparation.PreparationError):r.inspect_local(self.root,factory)
        factory.assert_not_called();self.assertFalse((self.root/r.BASE/'local-v1/run.lock').exists())
    def test_tmdb_uses_only_manual_identity_test_no_implicit_paid_execution(self):
        def process(args,**kwargs):
            self.assertEqual(['-o','-q','-Dtest=ExternalIdentityReadinessCheck','test'],args[1:]);self.assertEqual('PUBLIC_IDENTITIES_NO_OPENAI_V1',kwargs['env']['EXTERNAL_IDENTITY_RUN'])
            r.write_new(self.root/r.BASE/'tmdb-v1/report.json',observed_tmdb());return Mock(returncode=0)
        result=r.inspect_tmdb(self.root,process);self.assertEqual(5,result['tmdbGets'])
        with self.assertRaises(OSError):r.inspect_tmdb(self.root,Mock())
    def test_failed_tmdb_never_retries_or_overwrites_partial_report(self):
        process=Mock(side_effect=subprocess.TimeoutExpired(['synthetic'],120));result=r.inspect_tmdb(self.root,process)
        self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status']);process.assert_called_once()
    def test_public_preconditions_and_catalog_presence_are_separate(self):
        local=r.validate_local('\n'.join(map(json.dumps,local_rows())));result=r.assess(local,observed_tmdb(),dict(status='READ_ONLY_OBSERVED',matches=[]));self.assertEqual('PUBLIC_PREFLIGHT_READY',result['status']);self.assertFalse(result['liveReady'])
        local['catalog']=[dict(id=1,media='MOVIE',title='대도시의 사랑법',releaseDate='2024-01-01')]
        self.assertEqual('BLOCKED_CATALOG_OR_UNOBSERVED',r.assess(local,observed_tmdb())['checks']['catalogAbsence'])
    def test_missing_ambiguous_candidate_and_unavailable_identity_are_not_passes(self):
        local=r.validate_local('\n'.join(map(json.dumps,local_rows())));tmdb=observed_tmdb();tmdb['queries'][1]['candidates'].pop()
        self.assertEqual('BLOCKED_NOT_TWO_CANDIDATES',r.assess(local,tmdb)['checks']['ambiguousCandidates'])
        tmdb['queries'][0]['status']='UNAVAILABLE';self.assertEqual('BLOCKED_IDENTITY',r.assess(local,tmdb)['checks']['tvIdentity'])
    def test_summary_pins_input_reports_and_is_write_once(self):
        r.write_new(self.root/r.BASE/'local-v1/report.json',r.validate_local('\n'.join(map(json.dumps,local_rows()))));r.write_new(self.root/r.BASE/'tmdb-v1/report.json',observed_tmdb())
        r.write_new(self.root/r.BASE/'bindings-v1/report.json',dict(status='READ_ONLY_OBSERVED',matches=[]))
        result=r.summary(self.root);self.assertEqual(3,len(result['evidenceSha256']))
        with self.assertRaises(OSError):r.summary(self.root)
    def test_bindings_query_is_numeric_allowlisted_read_only_and_one_shot(self):
        local=r.validate_local('\n'.join(map(json.dumps,local_rows())));local['engines']['catalog_import_sources']='InnoDB'
        r.write_new(self.root/r.BASE/'local-v1/report.json',local);r.write_new(self.root/r.BASE/'tmdb-v1/report.json',observed_tmdb())
        db=Mock();db.run.return_value='';factory=Mock(return_value=db)
        report=r.inspect_bindings(self.root,factory);self.assertEqual('READ_ONLY_OBSERVED',report['status']);self.assertIn('READ ONLY',db.run.call_args.args[0]);self.assertIn('s.tmdb_id=261145',db.run.call_args.args[0]);self.assertNotRegex(db.run.call_args.args[0],r'(?i)\b(INSERT|UPDATE|DELETE|ALTER|CREATE|DROP)\b')
        with self.assertRaises(OSError):r.inspect_bindings(self.root,factory)
        factory.assert_called_once()
        report['matches']=[dict(contentId=1,media='TV',tmdbId=261145,title='다른 별칭',releaseDate='2023-10-13')]
        self.assertEqual('BLOCKED_CATALOG_OR_UNOBSERVED',r.assess(local,observed_tmdb(),report)['checks']['catalogAbsence'])
    def test_wrapper_restores_process_environment_and_does_not_pass_token_in_arguments(self):
        wrapper=r.ROOT/'scripts/check_external_integration_readiness.ps1'
        code="""$ErrorActionPreference='Stop'; $env:APP_TMDB_READACCESSTOKEN='synthetic-private-token'; $before=(Get-Location).Path;
function global:python { $global:captured=@($args); $global:LASTEXITCODE=0 }
& '%s' -InspectTmdb
if($env:APP_TMDB_READACCESSTOKEN -ne 'synthetic-private-token' -or (Get-Location).Path -ne $before){throw 'restore failed'}
if(($global:captured -join ' ').Contains('synthetic-private-token')){throw 'token in argv'}
Write-Output 'RESTORED_SYNTHETIC_ONLY'
""" % str(wrapper).replace("'","''")
        result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-Command',code],capture_output=True,text=True,timeout=20)
        self.assertEqual(0,result.returncode);self.assertIn('RESTORED_SYNTHETIC_ONLY',result.stdout)


if __name__=='__main__':unittest.main()
