import contextlib
from datetime import datetime,timedelta
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock,patch
import external_integration_v2_evidence_adapter as A
from test_external_integration_v2_preflight import rows


class AdapterTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=A.ROOT/'target');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for rel in A.FILES:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((A.ROOT/rel).read_bytes())
        for rel in (A.D.BASE+'/prepared-v1.json',A.D.REFRESH+'/readiness-v1.json'):
            self.write(rel,{})
        fixture=A.O.prepared.review.FIXTURE
        p=self.root/fixture;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((A.ROOT/fixture).read_bytes())
        # Entirely synthetic fixtures; neither checkout needs operational target evidence.
        now=A.O.now();stamp=(now-timedelta(seconds=2)).isoformat()
        local=A.O.parse_local('\n'.join(json.dumps(v) for v in rows()));local['observedAt']=stamp
        self.write(A.AUDIT+'/live/local-initial/report.json',local)
        self.write(A.AUDIT+'/live/local-final/report.json',local)
        ids=A.P.read_json(self.root/fixture)['identities']
        tv=dict(ids['externalTv'],originalTitle='Synthetic TV',sourceUrl='https://www.themoviedb.org/tv/261145',fetchedAt=stamp)
        movie=dict({k:v for k,v in ids['catalogMovie'].items() if k!='contentId'},originalTitle='Synthetic movie',sourceUrl='https://www.themoviedb.org/movie/1154154',fetchedAt=stamp)
        self.write(A.AUDIT+'/live/tmdb/report.json',dict(status='OBSERVED_V2_PUBLIC_IDENTITIES',openAiCalls=0,databaseCalls=0,tvCandidates=[tv],movie=movie,tmdbGets=4,maxTmdbGets=4,finishedAt=stamp))
        for i,kind in enumerate(('SEARCH','TV:261145','MOVIE:1667198','MOVIE:1154154'),1):
            self.write(A.AUDIT+f'/live/tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=stamp))
        r=dict(status='READ_ONLY_REVALIDATION_READY_NO_PAID_ADAPTER',observedAt=stamp,initialObservedAt=stamp,
               evidenceSha256={rel:A.P.sha(self.root/A.AUDIT/'live'/rel) for rel in ('local-initial/report.json','tmdb/report.json','local-final/report.json')},
               tmdbGets=4,maxTmdbGets=4,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,paidExecutionApproved=False,paidAdapterImplemented=False,liveReady=False)
        runtime={}
        for i in range(101):
            p=self.root/'synthetic-runtime'/str(i);p.parent.mkdir(exist_ok=True);p.write_bytes(b'fixture');runtime[str(p)]=A.P.sha(p)
        prep=dict(protocol='EXPLICIT_READ_ONLY_REVALIDATION_V1',maxTmdbGets=4,maxDatabaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,
                  paidExecutionApproved=False,paidAdapterImplemented=False,filesSha256=runtime,
                  driverManifestSha256=A.P.sha(self.root/A.D.BASE/'prepared-v1.json'),priorReadinessSha256=A.P.sha(self.root/A.D.REFRESH/'readiness-v1.json'))
        self.write(A.AUDIT+'/prepared.json',prep);r['preparationSha256']=A.P.sha(self.root/A.AUDIT/'prepared.json')
        self.write(A.AUDIT+'/live/readiness.json',r)
        self.write(A.ACCOUNT,dict(status='ACCOUNT_AUTH_READINESS_PASS',accountIds=[16,17],loginStatuses=[200,200],
                   authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,jwtSignatureMatchesExistingApplication=True,
                   distinctServerValidatedAccountIds=True,applicationWriteEndpointsCalled=0,openAiCalls=0,tmdbCalls=0,newLiveReservations=0,paidExecutionApproved=False))
        self.anchors={rel:A.P.sha(self.root/rel) for rel in A.ANCHORS}
        for owner,name,value in ((A,'ANCHORS',self.anchors),(A.D,'check',Mock()),(A.O.OLD,'CANONICAL',self.root)):
            p=patch.object(owner,name,value);p.start();self.addCleanup(p.stop)
        A.prepare(self.root)
        self.approval=self.root/'synthetic-approval.json';self.write('synthetic-approval.json',self.good_approval())

    def write(self,rel,data):
        p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data),encoding='utf-8')

    def good_approval(self):
        now=A.O.now()
        return dict(scope=A.SCOPE,explicitPaidExecution=True,readinessDirectory=A.AUDIT,accountIds=[16,17],
                    adapterManifestSha256=A.P.sha(self.root/A.BASE/A.MANIFEST),driverManifestSha256=A.P.sha(self.root/A.D.BASE/'prepared-v1.json'),
                    accountEvidenceSha256=A.P.sha(self.root/A.ACCOUNT),sourceManifestSha256=A.P.sha(self.root/A.AUDIT/'prepared.json'),
                    readinessSha256=A.P.sha(self.root/A.AUDIT/'live/readiness.json'),approvedAt=(now-timedelta(seconds=1)).isoformat(),
                    expiresAt=(now+timedelta(minutes=20)).isoformat(),overallLimitUsd='5.00',confirmedSpendUsd='0.94',
                    unresolvedReservationsUsd='0.00',newCapUsd='1.50',budgetReconciled=True,
                    checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')})

    def test_default_and_live_never_read_private_settings(self):
        def environment(name,default=None):
            if name in A.PRIVATE:raise AssertionError('private read')
            return default
        with patch.object(A.os.environ,'get',side_effect=environment),patch.object(A,'prepare') as prep:
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(0,A.main([]));self.assertEqual(2,A.main(['--live']))
            prep.assert_not_called()

    def test_fresh_reviewed_evidence_and_strict_approval_pass_without_claim(self):
        with patch.object(A.os.environ,'get',side_effect=AssertionError('private read')):
            self.assertEqual([16,17],A.prerequisites(self.root,self.approval))
        self.assertFalse((self.root/A.B.ledger.LEASE_PATH).exists())

    def test_stale_earliest_evidence_blocks_before_private_read_or_claim(self):
        with patch.object(A.O,'now',return_value=A.O.now()+timedelta(minutes=31)),patch.object(A.os.environ,'get',side_effect=AssertionError('private read')):
            with self.assertRaisesRegex(A.P.PreparationError,'STALE'):A.approved_entry(self.root,self.approval)
        self.assertFalse((self.root/A.B.ledger.LEASE_PATH).exists())

    def test_audit_reports_cannot_be_rebound_or_reprepared(self):
        original=(self.root/A.BASE/A.MANIFEST).read_bytes()
        for rel in self.anchors:
            p=self.root/rel;before=p.read_bytes();p.write_bytes(b'{}')
            for op in (A.prepare,A.check):
                with self.subTest(rel=rel,op=op),self.assertRaisesRegex(A.P.PreparationError,'EVIDENCE_DRIFT'):op(self.root)
            p.write_bytes(before)
        self.assertEqual(original,(self.root/A.BASE/A.MANIFEST).read_bytes())

    def test_report_and_receipt_drift_rejected(self):
        for rel in ('local-initial/report.json','tmdb/report.json','local-final/report.json','tmdb/attempt-2.lock'):
            p=self.root/A.AUDIT/'live'/rel;before=p.read_bytes();p.write_bytes(b'{}')
            with self.subTest(rel=rel),self.assertRaises(A.P.PreparationError):A.check(self.root)
            p.write_bytes(before)

    def test_runtime_dependency_drift_rejected(self):
        (self.root/'synthetic-runtime/0').write_bytes(b'changed')
        with self.assertRaisesRegex(A.P.PreparationError,'RUNTIME_DRIFT'):A.check(self.root)

    def test_adapter_source_and_helper_drift_never_repinned(self):
        for rel in (A.FILES[0],A.FILES[3]):
            p=self.root/rel;before=p.read_bytes();p.write_bytes(b'changed')
            for op in (A.prepare,A.check):
                with self.assertRaisesRegex(A.P.PreparationError,'NO_REPIN'):op(self.root)
            p.write_bytes(before)

    def test_approval_bindings_accounts_and_common_budget_cannot_be_relaxed(self):
        good=self.good_approval()
        mutations={'scope':A.D.SCOPE,'explicitPaidExecution':False,'readinessDirectory':A.D.REFRESH,'accountIds':[16,18],
                   'adapterManifestSha256':'x','driverManifestSha256':'x','accountEvidenceSha256':'x','sourceManifestSha256':'x',
                   'readinessSha256':'x','newCapUsd':'2.00','confirmedSpendUsd':'4.00','unresolvedReservationsUsd':'4.00',
                   'budgetReconciled':False,'expiresAt':(A.O.now()-timedelta(seconds=1)).isoformat(),'unreviewed':True}
        for key,value in mutations.items():
            with self.subTest(key=key),self.assertRaises(A.P.PreparationError):A.validate_approval(dict(good,**{key:value}),self.root)
        for key in good['checks']:
            a=self.good_approval();a['checks'][key]='PENDING'
            with self.subTest(check=key),self.assertRaises(A.P.PreparationError):A.validate_approval(a,self.root)
        with self.assertRaisesRegex(A.P.PreparationError,'USER_BASELINE'):
            A.validate_approval(dict(good,confirmedSpendUsd='0.00'),self.root)

    def test_missing_approval_and_other_checkout_cannot_claim(self):
        self.approval.unlink()
        with self.assertRaises(OSError):A.approved_entry(self.root,self.approval)
        with patch.object(A.O.OLD,'CANONICAL',self.root/'other'):
            with self.assertRaises(A.P.PreparationError):A.approved_entry(self.root,self.approval)
        self.assertFalse((self.root/A.B.ledger.LEASE_PATH).exists())

    def test_existing_global_claim_blocks_new_adapter_before_launch(self):
        A.B.ledger.CanonicalLease(self.root/A.B.ledger.LEASE_PATH,[])
        with patch.object(A,'launch_paid') as launch,patch.object(A.os.environ,'get',side_effect=AssertionError('private read')):
            with self.assertRaises(A.P.PreparationError):A.approved_entry(self.root,self.approval)
            launch.assert_not_called()

    def test_new_adapter_claim_blocks_old_versions_and_records_binding(self):
        with patch.object(A,'launch_paid',return_value={'synthetic':True}) as launch:
            self.assertEqual({'synthetic':True},A.approved_entry(self.root,self.approval));launch.assert_called_once()
        folder=self.root/A.B.ledger.LEASE_PATH
        self.assertEqual(A.SCOPE,A.P.read_json(folder/'v2-evidence-binding.json')['scope'])
        with self.assertRaises(A.P.PreparationError):A.B.ledger.CanonicalLease(folder,[])

    def test_child_receives_private_accounts_but_never_provider_keys_or_java_injection(self):
        env={n:'synthetic' for n in A.PRIVATE};env.update(JAVA_TOOL_OPTIONS='synthetic',JDK_JAVA_OPTIONS='synthetic',_JAVA_OPTIONS='synthetic')
        with patch.dict(A.os.environ,env,clear=True):
            child=A.child_environment(types.SimpleNamespace(port=12345,secret='synthetic-session'))
        for n in ('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS'):self.assertNotIn(n,child)
        self.assertEqual('synthetic',child['JWT_SECRET']);self.assertEqual('synthetic',child['INTEGRATION_V2_OWNER_EMAIL'])

    def test_handshake_revalidates_approval_after_maven_and_failure_freezes(self):
        lease=Mock();lease.directory=self.root;lease.scenarios=[];server=Mock(server_port=12345)
        captured={}
        def session(*args):captured['session']=types.SimpleNamespace(secret='synthetic');return captured['session']
        def run(*args,**kwargs):
            with patch.object(A,'prerequisites',side_effect=A.P.PreparationError('drift')) as gate:
                with self.assertRaises(A.P.PreparationError):captured['session'].hello_hook()
                gate.assert_called_once_with(self.root,self.approval)
            raise TimeoutError('synthetic')
        with patch.dict(A.os.environ,{n:'synthetic' for n in A.PRIVATE},clear=True),patch.object(A.B,'Session',side_effect=session),patch.object(A.B,'RemoteTransport'),patch.object(A.B,'server',return_value=server),patch.object(A.subprocess,'run',side_effect=run):
            with self.assertRaisesRegex(A.P.PreparationError,'DRIVER_STOPPED'):A.launch_paid(self.root,lease,[16,17],self.approval)
        self.assertTrue(lease.stopped);lease.event.assert_called_once();server.shutdown.assert_called_once();server.server_close.assert_called_once()


if __name__=='__main__':unittest.main()
