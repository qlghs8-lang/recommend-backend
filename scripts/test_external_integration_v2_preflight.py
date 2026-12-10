import contextlib
from datetime import timedelta
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_v2_preflight as r
from test_external_integration_readiness import local_rows


def rows():
    data=local_rows([dict(kind='catalog',id=352,media='MOVIE',title='대도시의 사랑법',releaseDate='2024-10-01')])
    data.extend([dict(kind='engine',table='catalog_import_sources',engine='InnoDB'),
                 dict(kind='mapping',contentId=352,media='MOVIE',tmdbId=1154154,title='대도시의 사랑법',catalogMedia='MOVIE',releaseDate='2024-10-01')])
    return data


class V2PreflightTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=r.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        for rel in r.FILES:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/rel).read_bytes())
        p=self.root/r.prepared.PREPARED;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        p=self.root/r.prepared.review.FIXTURE;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/r.prepared.review.FIXTURE).read_bytes())
        for owner,name,value in ((r.prepared,'check',None),(r.OLD,'CANONICAL',self.root)):
            p=patch.object(owner,name,return_value=value) if name=='check' else patch.object(owner,name,value)
            p.start();self.addCleanup(p.stop)
        r.prepare(self.root)

    def local(self,final=False,data=None):
        db=Mock();db.run.return_value='\n'.join(json.dumps(v) for v in (data if data is not None else rows()))
        return r.local(self.root,final,Mock(return_value=db))

    def remote(self):
        now=r.now().isoformat();identities=r.P.read_json(self.root/r.prepared.review.FIXTURE)['identities']
        tv=identities['externalTv'];movie={k:v for k,v in identities['catalogMovie'].items() if k!='contentId'}
        tv=dict(tv,sourceUrl='https://www.themoviedb.org/tv/261145',fetchedAt=now)
        movie=dict(movie,originalTitle='Love in the Big City',sourceUrl='https://www.themoviedb.org/movie/1154154',fetchedAt=now)
        data=dict(status='OBSERVED_V2_PUBLIC_IDENTITIES',openAiCalls=0,databaseCalls=0,tvCandidates=[tv],movie=movie,tmdbGets=3,maxTmdbGets=6,finishedAt=now)
        for i,kind in enumerate(['SEARCH','TV:261145','MOVIE:1154154'],1):r.write(self.root/r.BASE/f'tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=now))
        r.write(self.root/r.BASE/'tmdb/report.json',data);return data

    def test_default_and_live_entry_cannot_read_environment_database_or_launch(self):
        with (patch.object(r,'local') as local,patch.object(r,'tmdb') as tmdb,patch.object(r,'prepare') as prepare,
              patch('os.getenv',side_effect=AssertionError('key read')),patch('socket.socket.connect',side_effect=AssertionError('network'))):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(0,r.main([]));self.assertEqual(2,r.main(['--live']))
            local.assert_not_called();tmdb.assert_not_called();prepare.assert_not_called()

    def test_query_has_only_fixed_public_projections_and_two_read_only_batches(self):
        self.assertIn('READ ONLY',r.SQL);self.assertIn('ROLLBACK',r.SQL);self.assertIn('MAX_EXECUTION_TIME=3000',r.SQL)
        self.assertIn('id=352 OR',r.SQL);self.assertIn('s.tmdb_id=261145',r.SQL)
        self.assertNotRegex(r.SQL,r'(?i)\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|TRUNCATE)\b')
        self.assertNotRegex(r.SQL,r'(?i)FROM\s+(users|chat_messages|chat_rooms)\b')
        result=self.local();self.assertEqual({'READY'},set(result['checks'].values()))
        factory=Mock()
        with self.assertRaises(OSError):r.local(self.root,False,factory)
        factory.assert_not_called()

    def test_external_mapping_alias_duplicate_catalog_and_wrong_movie_are_blocked(self):
        cases=[]
        external=rows();external.append(dict(kind='mapping',contentId=999,media='TV',tmdbId=261145,title='별칭',catalogMedia='TV',releaseDate='2023-10-13'));cases.append((external,'externalTvAbsence'))
        wrong=rows();wrong[0]['releaseDate']='2024-01-01';cases.append((wrong,'catalogMovie'))
        duplicate=rows();duplicate.insert(1,dict(duplicate[0],id=353));cases.append((duplicate,'catalogMovie'))
        unmapped=[v for v in rows() if v.get('kind')!='mapping'];cases.append((unmapped,'catalogMovie'))
        for data,key in cases:
            with self.subTest(key=key):self.assertNotEqual('READY',r.parse_local('\n'.join(map(json.dumps,data)))['checks'][key])

    def test_schema_missing_and_duplicate_projection_are_not_repaired(self):
        data=[v for v in rows() if v.get('column')!='external_references']
        self.assertEqual('BLOCKED_SCHEMA',r.parse_local('\n'.join(map(json.dumps,data)))['checks']['mysqlSchema'])
        data=rows();data.append(next(v for v in data if v.get('kind')=='column'))
        with self.assertRaisesRegex(r.P.PreparationError,'DUPLICATE'):r.parse_local('\n'.join(map(json.dumps,data)))

    def test_failed_database_is_sanitized_consumes_marker_and_prevents_tmdb(self):
        data=r.local(self.root,False,Mock(side_effect=r.CatalogError('private-marker')))
        self.assertEqual('STOPPED_REVIEW_REQUIRED',data['status']);self.assertNotIn('private-marker',json.dumps(data))
        process=Mock()
        with self.assertRaises(r.P.PreparationError):r.tmdb(self.root,process)
        process.assert_not_called();self.assertFalse((self.root/r.BASE/'tmdb/launcher.lock').exists())

    def test_copy_and_source_drift_reject_before_database_or_repin(self):
        factory=Mock()
        with patch.object(r.OLD,'CANONICAL',self.root/'copy'):
            with self.assertRaises(r.P.PreparationError):r.local(self.root,False,factory)
        factory.assert_not_called();p=self.root/r.BASE/'source-v1.json';before=p.read_bytes()
        (self.root/r.FILES[0]).write_text('changed',encoding='utf-8')
        for op in (r.prepare,r.check):
            with self.assertRaises(r.P.PreparationError):op(self.root)
        self.assertEqual(before,p.read_bytes())

    def test_manual_subprocess_is_fixed_and_does_not_copy_secret_environment(self):
        self.local()
        def process(args,**kwargs):
            self.assertEqual(['-o','-q','-Dtest=ExternalIdentityV2PreflightCheck','-Dexternal.identity.v2.run=PUBLIC_READONLY_V2','test'],args[1:])
            self.assertNotIn('env',kwargs);self.assertEqual(120,kwargs['timeout']);self.remote();return Mock(returncode=0)
        self.assertEqual(3,r.tmdb(self.root,process)['tmdbGets']);unused=Mock()
        with self.assertRaises(OSError):r.tmdb(self.root,unused)
        unused.assert_not_called()

    def test_timeout_keeps_lock_blocks_relaunch_and_final_database(self):
        self.local();result=r.tmdb(self.root,Mock(side_effect=subprocess.TimeoutExpired('synthetic',120)))
        self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status'])
        with self.assertRaises(OSError):r.tmdb(self.root,Mock())
        factory=Mock()
        with self.assertRaises(OSError):r.local(self.root,True,factory)
        factory.assert_not_called()

    def test_ready_report_is_not_paid_approval_and_cannot_be_overwritten(self):
        self.local();self.remote();self.local(True);data=r.summary(self.root)
        self.assertEqual('V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED',data['status']);self.assertFalse(data['liveReady']);self.assertFalse(data['paidExecutionApproved'])
        self.assertEqual(3,len(data['evidenceSha256']));self.assertEqual(0,data['serviceDatabaseWrites'])
        with self.assertRaises(OSError):r.summary(self.root)

    def test_changed_final_facts_and_expired_observations_block(self):
        self.local();self.remote();data=rows()
        next(v for v in data if v.get('table')=='users')['engine']='MyISAM'
        self.local(True,data);result=r.summary(self.root)
        self.assertEqual('BLOCKED_PRECONDITION',result['status']);self.assertEqual('BLOCKED_LOCAL_FACTS_CHANGED',result['checks']['stableCatalogAndSchema'])
        self.assertFalse(r.fresh((r.now()-timedelta(minutes=31)).isoformat()))

    def test_attempt_receipt_and_identity_mismatch_cannot_be_certified(self):
        self.local();self.remote();p=self.root/r.BASE/'tmdb/report.json';data=r.P.read_json(p)
        data['movie']['tmdbId']=123;p.write_text(json.dumps(data),encoding='utf-8')
        with self.assertRaisesRegex(r.P.PreparationError,'IDENTITY_MISMATCH'):r.require_valid_tmdb(self.root)
        data['movie']['tmdbId']=1154154;p.write_text(json.dumps(data),encoding='utf-8')
        (self.root/r.BASE/'tmdb/attempt-2.lock').unlink()
        with self.assertRaisesRegex(r.P.PreparationError,'ATTEMPT_COUNT_MISMATCH'):r.require_valid_tmdb(self.root)

    def test_wrapper_preserves_synthetic_token_and_location_on_success_and_failure(self):
        wrapper=r.ROOT/'scripts/check_external_integration_v2_preflight.ps1'
        code="""$ErrorActionPreference='Stop'; $env:APP_TMDB_READACCESSTOKEN='synthetic-only-token'; $before=(Get-Location).Path;
function global:python { $global:calls+=1; if(($args -join ' ').Contains('synthetic-only-token')){throw 'token in arguments'}; $global:LASTEXITCODE=0; if($global:fail -and $global:calls -eq 2){$global:LASTEXITCODE=2} }
foreach($fail in @($false,$true)){ $global:fail=$fail;$global:calls=0;try{& '%s' -InspectTmdb;if($fail){throw 'expected failure'}}catch{if(-not $fail){throw}}
if($env:APP_TMDB_READACCESSTOKEN -ne 'synthetic-only-token' -or (Get-Location).Path -ne $before){throw 'restore failed'} }
Write-Output 'RESTORED_SYNTHETIC_ONLY'
""" % str(wrapper).replace("'","''")
        result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-Command',code],capture_output=True,text=True,timeout=20)
        self.assertEqual(0,result.returncode);self.assertIn('RESTORED_SYNTHETIC_ONLY',result.stdout)


if __name__=='__main__':unittest.main()
