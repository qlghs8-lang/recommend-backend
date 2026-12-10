import contextlib
from datetime import timedelta
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_v2_driver as d


class DriverEntryTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=d.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        for rel in d.FILES:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((d.ROOT/rel).read_bytes())
        for rel in (d.preflight.BASE+'/source-v1.json',d.preflight.prepared.PREPARED):
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        p=self.root/d.preflight.prepared.review.FIXTURE;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((d.ROOT/d.preflight.prepared.review.FIXTURE).read_bytes())
        self.evidence={}
        for rel in ('local-initial/report.json','tmdb/report.json','local-final/report.json'):
            p=self.root/d.preflight.BASE/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8');self.evidence[rel]=d.P.sha(p)
        self.report=self.root/d.preflight.BASE/'readiness-v1.json'
        self.report.write_text(json.dumps(dict(status='V2_PUBLIC_PREFLIGHT_READY_LIVE_BLOCKED',checks={k:'READY' for k in ('mysqlSchema','catalogMovie','externalTvAbsence','freshness','stableCatalogAndSchema','eventOrder','tmdbIdentities')},observedAt=d.preflight.now().isoformat(),sourceManifestSha256=d.P.sha(self.root/d.preflight.BASE/'source-v1.json'),evidenceSha256=self.evidence)),encoding='utf-8')
        for owner,name,value in ((d.preflight,'check',None),(d.preflight,'require_valid_tmdb',{}),(d,'compiled',{'synthetic-class':'a'*64})):
            p=patch.object(owner,name,return_value=value);p.start();self.addCleanup(p.stop)
        p=patch.object(d.preflight.OLD,'CANONICAL',self.root);p.start();self.addCleanup(p.stop)
        d.prepare(self.root);self.approval=self.root/'synthetic-approval.json';self.approval.write_text(json.dumps(self.approved()),encoding='utf-8')
    def approved(self):
        now=d.preflight.now()
        return dict(scope=d.SCOPE,explicitPaidExecution=True,readinessDirectory=d.preflight.BASE,driverManifestSha256=d.P.sha(self.root/d.BASE/'prepared-v1.json'),sourceManifestSha256=d.P.sha(self.root/d.preflight.BASE/'source-v1.json'),readinessSha256=d.P.sha(self.report),approvedAt=now.isoformat(),expiresAt=(now+timedelta(minutes=20)).isoformat(),overallLimitUsd='5.00',confirmedSpendUsd='1.00',unresolvedReservationsUsd='0.50',newCapUsd='1.50',budgetReconciled=True,accountIds=[1,2],checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')})
    def validate(self,a):d.validate_approval(a,d.P.sha(self.root/d.preflight.BASE/'source-v1.json'),d.P.sha(self.report),d.P.sha(self.root/d.BASE/'prepared-v1.json'))

    def test_default_and_live_flag_do_not_read_key_prepare_or_create_lease(self):
        def environment(name,default=None):
            if name in {'OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN'}:raise AssertionError('provider key read')
            return default
        with (patch.object(d,'prepare') as prepare,patch.object(d,'approved_entry') as entry,
              patch.object(d.os.environ,'get',side_effect=environment)):
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(0,d.main([]));self.assertEqual(2,d.main(['--live']))
            prepare.assert_not_called();entry.assert_not_called()

    def test_approval_keeps_v2_scope_and_strict_common_budget_and_expiry(self):
        good=self.approved();self.validate(good);self.assertEqual(d.SCOPE,good['scope'])
        for key,value in [('scope',d.bridge.ledger.SCOPE),('explicitPaidExecution',False),('newCapUsd','2.00'),('confirmedSpendUsd','4.00'),('driverManifestSha256','b'*64),('accountIds',[1,1]),('accountIds',[True,2]),('expiresAt',(d.preflight.now()-timedelta(seconds=1)).isoformat())]:
            with self.subTest(key=key),self.assertRaises(d.P.PreparationError):self.validate(dict(good,**{key:value}))

    def test_pending_execution_checks_and_unknown_fields_are_rejected(self):
        a=self.approved();a['checks']['currentPricing']='UNVERIFIED'
        with self.assertRaises(d.P.PreparationError):self.validate(a)
        with self.assertRaises(d.P.PreparationError):self.validate(dict(self.approved(),unreviewed=True))

    def test_expired_preflight_rejects_before_approval_file_key_or_claim(self):
        r=d.P.read_json(self.report);r['observedAt']=(d.preflight.now()-timedelta(minutes=31)).isoformat();self.report.write_text(json.dumps(r),encoding='utf-8')
        with patch.object(d,'launch_paid') as launch,patch.object(d.os.environ,'get',side_effect=AssertionError('key read')):
            with self.assertRaisesRegex(d.P.PreparationError,'STALE'):d.approved_entry(self.root,self.approval)
            launch.assert_not_called()
        self.assertFalse((self.root/d.bridge.ledger.LEASE_PATH).exists())

    def test_modified_evidence_and_other_checkout_cannot_claim(self):
        p=self.root/d.preflight.BASE/'local-initial/report.json';p.write_text('{"changed":true}',encoding='utf-8')
        with self.assertRaisesRegex(d.P.PreparationError,'EVIDENCE_DRIFT'):d.approved_entry(self.root,self.approval)
        with patch.object(d.preflight.OLD,'CANONICAL',self.root/'other'):
            with self.assertRaises(d.P.PreparationError):d.approved_entry(self.root,self.approval)
        self.assertFalse((self.root/d.bridge.ledger.LEASE_PATH).exists())

    def test_existing_v1_claim_blocks_v2_without_key_lookup(self):
        scenarios=d.P.read_json(self.root/d.preflight.prepared.review.FIXTURE)['scenarios']
        d.bridge.ledger.CanonicalLease(self.root/d.bridge.ledger.LEASE_PATH,scenarios)
        with patch.object(d.os.environ,'get',side_effect=AssertionError('key read')),patch.object(d,'launch_paid') as launch:
            with self.assertRaises(d.P.PreparationError):d.approved_entry(self.root,self.approval)
            launch.assert_not_called()

    def test_v2_claim_uses_same_global_directory_and_blocks_v1(self):
        with patch.object(d,'launch_paid',return_value={'synthetic':'no dispatch'}) as launch:
            self.assertEqual({'synthetic':'no dispatch'},d.approved_entry(self.root,self.approval));self.assertEqual(1,launch.call_count)
        p=self.root/d.bridge.ledger.LEASE_PATH;binding=d.P.read_json(p/'v2-binding.json');self.assertEqual(d.SCOPE,binding['scope'])
        with self.assertRaises(d.P.PreparationError):d.bridge.ledger.CanonicalLease(p,[])

    def test_source_and_bytecode_drift_do_not_repin(self):
        path=self.root/d.BASE/'prepared-v1.json';before=path.read_bytes();(self.root/d.FILES[0]).write_text('changed',encoding='utf-8')
        for op in (d.prepare,d.check):
            with self.assertRaises(d.P.PreparationError):op(self.root)
        self.assertEqual(before,path.read_bytes())
        (self.root/d.FILES[0]).write_bytes((d.ROOT/d.FILES[0]).read_bytes())
        with patch.object(d,'compiled',return_value={'synthetic-class':'b'*64}):
            with self.assertRaises(d.P.PreparationError):d.check(self.root)

    def test_offline_folder_cannot_consume_real_paid_allocation(self):
        with self.assertRaises(d.P.PreparationError):d.offline_bridge(d.ROOT/d.bridge.ledger.LEASE_PATH)

    def test_readiness_directory_is_a_fixed_allowlist_and_requires_separate_review(self):
        with self.assertRaises(d.P.PreparationError):self.validate(dict(self.approved(),readinessDirectory='target/arbitrary-new-run'))
        folder=self.root/d.REFRESH;folder.mkdir(parents=True)
        for rel in ('local-initial/report.json','tmdb/report.json','local-final/report.json'):
            p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        source=folder/'source-v1.json';source.write_text('{}',encoding='utf-8')
        r=d.P.read_json(self.report);r['sourceManifestSha256']=d.P.sha(source);r['evidenceSha256']={rel:d.P.sha(folder/rel) for rel in self.evidence}
        (folder/'readiness-v1.json').write_text(json.dumps(r),encoding='utf-8')
        with self.assertRaisesRegex(d.P.PreparationError,'REFRESH_SCOPE_NOT_REVIEWED'):d.validate_readiness(self.root,d.REFRESH)
        self.assertFalse((self.root/d.bridge.ledger.LEASE_PATH).exists())

    def test_separately_reviewed_refresh_preserves_parent_and_checks_real_projections(self):
        from test_external_integration_v2_preflight import rows
        folder=self.root/d.REFRESH;folder.mkdir(parents=True);now=d.preflight.now()
        first=d.preflight.parse_local('\n'.join(map(json.dumps,rows())));last=dict(first)
        first['observedAt']=(now-timedelta(seconds=2)).isoformat();last['observedAt']=now.isoformat()
        identities=d.P.read_json(self.root/d.preflight.prepared.review.FIXTURE)['identities']
        fetched=(now-timedelta(seconds=1.5)).isoformat()
        tv=dict(identities['externalTv'],sourceUrl='https://www.themoviedb.org/tv/261145',fetchedAt=fetched)
        movie={k:v for k,v in identities['catalogMovie'].items() if k!='contentId'};movie.update(originalTitle='Love in the Big City',sourceUrl='https://www.themoviedb.org/movie/1154154',fetchedAt=fetched)
        remote=dict(status='OBSERVED_V2_PUBLIC_IDENTITIES',tmdbGets=3,openAiCalls=0,databaseCalls=0,finishedAt=(now-timedelta(seconds=1)).isoformat(),tvCandidates=[tv],movie=movie)
        evidence={}
        for rel,data in [('local-initial/report.json',first),('tmdb/report.json',remote),('local-final/report.json',last)]:
            p=folder/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data),encoding='utf-8');evidence[rel]=d.P.sha(p)
        for i in range(1,4):(folder/'tmdb'/f'attempt-{i}.lock').write_text(json.dumps(dict(sequence=i,reservedAt=now.isoformat())),encoding='utf-8')
        files=['scripts/external_integration_v2_refresh.py','scripts/test_external_integration_v2_refresh.py','scripts/check_external_integration_v2_refresh.ps1',
               'src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshCheck.java','src/test/java/com/example/recommend/chat/tmdb/ExternalIdentityV2RefreshTest.java','docs/AI_EXTERNAL_INTEGRATION_V2_REFRESH_2026-12-01.md']
        pins={}
        for rel in files:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic planned refresh',encoding='utf-8');pins[rel]=d.P.sha(p)
        source=dict(protocol='V2_READ_ONLY_REFRESH_V1',parentSourceManifestSha256=d.P.sha(self.root/d.preflight.BASE/'source-v1.json'),readOnlyScopeApproved=True,maxTmdbGets=6,maxDatabaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,sourceSha256=pins)
        (folder/'source-v1.json').write_text(json.dumps(source),encoding='utf-8')
        report=d.P.read_json(self.report);report.update(sourceManifestSha256=d.P.sha(folder/'source-v1.json'),evidenceSha256=evidence,tmdbGets=3,maxTmdbGets=6,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,paidExecutionApproved=False,liveReady=False)
        (folder/'readiness-v1.json').write_text(json.dumps(report),encoding='utf-8');self.assertEqual(folder/'readiness-v1.json',d.validate_readiness(self.root,d.REFRESH))
        (self.root/files[0]).write_text('changed',encoding='utf-8')
        with self.assertRaisesRegex(d.P.PreparationError,'REFRESH_SOURCE_DRIFT'):d.validate_readiness(self.root,d.REFRESH)


if __name__=='__main__':unittest.main()
