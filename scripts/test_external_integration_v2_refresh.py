import contextlib
from datetime import timedelta
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_v2_refresh as r
from test_external_integration_v2_preflight import rows


class RefreshTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=r.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        for rel in r.FILES:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/rel).read_bytes())
        for rel in [r.driver.BASE+'/prepared-v1.json',r.OLD.BASE+'/source-v1.json']:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        p=self.root/r.OLD.prepared.review.FIXTURE;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/r.OLD.prepared.review.FIXTURE).read_bytes())
        for owner,name,value in [(r.driver,'check',None),(r.OLD.OLD,'CANONICAL',self.root)]:
            mock=patch.object(owner,name,return_value=value) if name=='check' else patch.object(owner,name,value)
            mock.start();self.addCleanup(mock.stop)
        r.prepare(self.root)

    def local(self,final=False,data=None):
        db=Mock();db.run.return_value='\n'.join(map(json.dumps,data if data is not None else rows()))
        return r.local(self.root,final,Mock(return_value=db))

    def start(self):r.approve_readonly(self.root);self.local()

    def remote(self):
        ids=r.P.read_json(self.root/r.OLD.prepared.review.FIXTURE)['identities']
        for i,kind in enumerate(['SEARCH','TV:261145','MOVIE:1154154'],1):
            r.write(self.root/r.BASE/f'tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=r.OLD.now().isoformat()))
        tv=dict(ids['externalTv'],sourceUrl='https://www.themoviedb.org/tv/261145',fetchedAt=r.OLD.now().isoformat())
        movie={k:v for k,v in ids['catalogMovie'].items() if k!='contentId'}
        movie.update(originalTitle='Love in the Big City',sourceUrl='https://www.themoviedb.org/movie/1154154',fetchedAt=r.OLD.now().isoformat())
        data=dict(status='OBSERVED_V2_PUBLIC_IDENTITIES',openAiCalls=0,databaseCalls=0,tvCandidates=[tv],movie=movie,
                  tmdbGets=3,maxTmdbGets=6,finishedAt=r.OLD.now().isoformat())
        r.write(self.root/r.BASE/'tmdb/report.json',data);return data

    def test_default_and_live_flag_never_probe_or_lookup_credentials(self):
        # argparse may read locale variables; reject credential lookup specifically.
        import os
        original_get=os.environ.get
        def environment(key,default=None):
            if key in {'OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JWT_SECRET'} or key.startswith('INTEGRATION_V2_'):
                raise AssertionError('secret read')
            return original_get(key,default)
        with patch.object(r,'local') as local,patch.object(r,'tmdb') as tmdb,patch.object(r,'approve_readonly') as approve,patch('os.environ.get',side_effect=environment):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(0,r.main([]));self.assertEqual(2,r.main(['--live']))
            local.assert_not_called();tmdb.assert_not_called();approve.assert_not_called()

    def test_preparation_does_not_allocate_approval_folder_or_repin(self):
        self.assertFalse((self.root/r.BASE).exists());before=(self.root/r.PREPARED).read_bytes()
        self.assertFalse(r.P.read_json(self.root/r.PREPARED)['source']['readOnlyScopeApproved'])
        (self.root/r.FILES[0]).write_text('changed',encoding='utf-8')
        for op in [r.prepare,r.check]:
            with self.assertRaises(r.P.PreparationError):op(self.root)
        self.assertEqual(before,(self.root/r.PREPARED).read_bytes())

    def test_unapproved_entry_blocks_before_database_or_subprocess(self):
        factory=Mock();process=Mock()
        with self.assertRaises(OSError):r.local(self.root,db_factory=factory)
        with self.assertRaises(OSError):r.tmdb(self.root,process)
        factory.assert_not_called();process.assert_not_called()

    def test_readonly_approval_is_canonical_one_shot_and_not_paid(self):
        with patch.object(r.OLD.OLD,'CANONICAL',self.root/'copy'):
            with self.assertRaises(r.P.PreparationError):r.approve_readonly(self.root)
        r.approve_readonly(self.root)
        self.assertTrue(r.P.read_json(self.root/r.BASE/'source-v1.json')['readOnlyScopeApproved'])
        with self.assertRaises(OSError):r.approve_readonly(self.root)
        self.assertFalse((self.root/r.driver.bridge.ledger.LEASE_PATH).exists())

    def test_existing_paid_slot_blocks_readonly_allocation(self):
        (self.root/r.driver.bridge.ledger.LEASE_PATH).mkdir(parents=True)
        with self.assertRaises(r.P.PreparationError):r.approve_readonly(self.root)
        self.assertFalse((self.root/r.BASE).exists())

    def test_failed_database_consumes_stage_and_sanitizes_error(self):
        r.approve_readonly(self.root);result=r.local(self.root,db_factory=Mock(side_effect=r.OLD.CatalogError('private-detail')))
        self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status']);self.assertNotIn('private-detail',json.dumps(result))
        factory=Mock()
        with self.assertRaises(OSError):r.local(self.root,db_factory=factory)
        factory.assert_not_called()
        with self.assertRaises(r.P.PreparationError):r.initial(self.root)

    def test_fixed_read_only_sql_and_two_one_shot_batches(self):
        self.start();self.remote();self.local(True)
        self.assertIn('READ ONLY',r.OLD.SQL);self.assertIn('ROLLBACK',r.OLD.SQL)
        self.assertNotRegex(r.OLD.SQL,r'(?i)\b(INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|TRUNCATE)\b')
        for final in [False,True]:
            factory=Mock()
            with self.assertRaises(OSError):r.local(self.root,final,factory)
            factory.assert_not_called()

    def test_expired_initial_blocks_before_remote_launch(self):
        self.start();p=self.root/r.BASE/'local-initial/report.json';data=r.P.read_json(p)
        data['observedAt']=(r.OLD.now()-timedelta(minutes=31)).isoformat();p.write_text(json.dumps(data),encoding='utf-8')
        process=Mock()
        with self.assertRaises(r.P.PreparationError):r.tmdb(self.root,process)
        process.assert_not_called();self.assertFalse((self.root/r.BASE/'tmdb/launcher.lock').exists())

    def test_remote_command_is_fixed_and_no_secret_in_arguments(self):
        self.start()
        def process(args,**kwargs):
            self.assertEqual(['-o','-q','-Dtest=ExternalIdentityV2RefreshCheck','-Dexternal.identity.v2.refresh.run=PUBLIC_READONLY_REFRESH_V1','test'],args[1:])
            self.assertNotIn('env',kwargs);self.assertEqual(120,kwargs['timeout']);self.remote();return Mock(returncode=0)
        self.assertEqual(3,r.tmdb(self.root,process)['tmdbGets'])
        process=Mock()
        with self.assertRaises(OSError):r.tmdb(self.root,process)
        process.assert_not_called()

    def test_timeout_preserves_launcher_and_blocks_final_and_relaunch(self):
        self.start();result=r.tmdb(self.root,Mock(side_effect=subprocess.TimeoutExpired('fake',120)))
        self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status']);self.assertTrue((self.root/r.BASE/'tmdb/launcher.lock').is_file())
        with self.assertRaises(OSError):r.tmdb(self.root,Mock())
        factory=Mock()
        with self.assertRaises(OSError):r.local(self.root,True,factory)
        factory.assert_not_called()

    def test_summary_passes_existing_real_driver_refresh_contract_only(self):
        self.start();self.remote();self.local(True);data=r.summary(self.root)
        self.assertEqual('V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED',data['status']);self.assertFalse(data['paidExecutionApproved']);self.assertFalse(data['liveReady'])
        self.assertEqual(self.root/r.BASE/'readiness-v1.json',r.driver.validate_readiness(self.root,r.BASE))
        with self.assertRaises(OSError):r.summary(self.root)

    def test_changed_final_facts_are_blocked_without_repair(self):
        self.start();self.remote();data=rows();next(row for row in data if row.get('table')=='users')['engine']='MyISAM'
        self.local(True,data);report=r.summary(self.root)
        self.assertEqual('BLOCKED_PRECONDITION',report['status']);self.assertEqual('BLOCKED_FACTS_CHANGED',report['checks']['stableCatalogAndSchema'])

    def test_wrong_identity_boolean_count_and_extra_field_are_rejected(self):
        self.start();original=self.remote();p=self.root/r.BASE/'tmdb/report.json'
        for key,value in [('tmdbGets',True),('movie',dict(original['movie'],tmdbId=123)),('movie',None),('tvCandidates',[None]),('privateField','not permitted')]:
            data=dict(original);data[key]=value;p.write_text(json.dumps(data),encoding='utf-8')
            with self.assertRaises(r.P.PreparationError):r.remote(self.root)

    def test_missing_duplicate_and_out_of_order_attempts_are_rejected(self):
        self.start();self.remote();p=self.root/r.BASE/'tmdb/attempt-2.lock';original=r.P.read_json(p)
        for change in [dict(original,kind='SEARCH'),dict(original,reservedAt=(r.OLD.now()-timedelta(seconds=20)).isoformat())]:
            p.write_text(json.dumps(change),encoding='utf-8')
            with self.assertRaises(r.P.PreparationError):r.remote(self.root)
        p.unlink()
        with self.assertRaises(r.P.PreparationError):r.remote(self.root)

    def test_driver_or_parent_change_blocks_before_live_probe(self):
        (self.root/r.OLD.BASE/'source-v1.json').write_text('{"changed":1}',encoding='utf-8')
        with self.assertRaises(r.P.PreparationError):r.check(self.root)

    def test_wrapper_restores_synthetic_process_token_and_working_directory(self):
        wrapper=r.ROOT/'scripts/check_external_integration_v2_refresh.ps1'
        code="""$ErrorActionPreference='Stop';$env:APP_TMDB_READACCESSTOKEN='synthetic-refresh-only';$before=(Get-Location).Path;
function global:python { $global:calls+=1;$global:LASTEXITCODE=0;if($global:fail -and $global:calls -eq 2){$global:LASTEXITCODE=2} }
foreach($fail in @($false,$true)){$global:fail=$fail;$global:calls=0;try{& '%s' -InspectTmdb;if($fail){throw 'expected failure'}}catch{if(-not $fail){throw}}
if($env:APP_TMDB_READACCESSTOKEN -ne 'synthetic-refresh-only' -or (Get-Location).Path -ne $before){throw 'restore failed'}}
Write-Output 'RESTORED_SYNTHETIC_ONLY'
""" % str(wrapper).replace("'","''")
        result=subprocess.run(['powershell','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-Command',code],capture_output=True,text=True,timeout=20)
        self.assertEqual(0,result.returncode);self.assertIn('RESTORED_SYNTHETIC_ONLY',result.stdout)


if __name__=='__main__':unittest.main()
