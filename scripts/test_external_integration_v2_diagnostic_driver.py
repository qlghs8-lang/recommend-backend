import contextlib,io,json,tempfile,types,unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import Mock,patch
import external_integration_v2_diagnostic_driver as x


class DiagnosticDriverTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=x.ROOT/'target');self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        for rel in x.FILES:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic source',encoding='utf-8')
        for rel in (x.parent.BASE+'/'+x.parent.MANIFEST,x.DELEGATE+'/execution-source-v1.json'):
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}',encoding='utf-8')
        self.module=types.SimpleNamespace(SCOPE='APPROVED_EXECUTION_20261202_V1',validate_approval=self.parent_approval)
        for owner,name,value in ((x.parent,'check',Mock()),(x,'delegate',Mock(return_value=self.module)),
                                 (x,'compiled',Mock(return_value={'synthetic.class':'c'*64})),
                                 (x,'prior_paid_hashes',Mock(return_value={'run.lock':'d'*64})),(x.O.OLD,'CANONICAL',self.root)):
            p=patch.object(owner,name,value);p.start();self.addCleanup(p.stop)
        x.prepare(self.root);self.approval=self.root/'synthetic-approval.json';self.approval.write_text(json.dumps(self.good()),encoding='utf-8')
    def parent_approval(self,a,root):
        fields={'adapterManifestSha256','driverManifestSha256','accountEvidenceSha256','readinessDirectory','accountIds'}
        self.assertEqual(self.module.SCOPE,a['scope'])
        n={k:v for k,v in a.items() if k not in fields};n['scope']=x.B.ledger.SCOPE
        x.B.ledger.validate_approval(n,'a'*64,'b'*64)
        return [16,17]
    def good(self):
        now=x.O.now()
        return dict(scope=x.SCOPE,explicitPaidExecution=True,diagnosticDriverManifestSha256=x.P.sha(self.root/x.BASE/'prepared-v1.json'),
                    adapterManifestSha256='parent',driverManifestSha256='driver',accountEvidenceSha256='accounts',readinessDirectory='fixed',accountIds=[16,17],
                    sourceManifestSha256='a'*64,readinessSha256='b'*64,approvedAt=(now-timedelta(seconds=1)).isoformat(),expiresAt=(now+timedelta(minutes=20)).isoformat(),
                    overallLimitUsd='5.00',confirmedSpendUsd='0.94',unresolvedReservationsUsd='0.29',newCapUsd='1.50',budgetReconciled=True,
                    checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')})
    def test_default_live_and_synthetic_switch_do_not_read_keys_or_approve(self):
        def env(n,d=None):
            if n in x.parent.PRIVATE:raise AssertionError('private read')
            return d
        with patch.object(x.os.environ,'get',side_effect=env),patch.object(x,'approved_entry') as entry,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,x.main([]));self.assertEqual(2,x.main(['--live']));self.assertEqual(2,x.main(['--synthetic-a3-rejection']))
            entry.assert_not_called()
    def test_new_approval_binds_new_manifest_and_preserves_parent_common_policy(self):
        good=self.good();self.assertEqual([16,17],x.validate_approval(good,self.root));self.assertEqual(x.SCOPE,good['scope'])
        for key,value in dict(scope=self.module.SCOPE,diagnosticDriverManifestSha256='bad',explicitPaidExecution=False,newCapUsd='2.00',confirmedSpendUsd='4.00',unresolvedReservationsUsd='0.00',unreviewed=True).items():
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.validate_approval(dict(good,**{key:value}),self.root)
    def test_expired_and_unverified_checks_reject(self):
        a=self.good();a['checks']['currentPricing']='PENDING'
        for bad in (a,dict(self.good(),expiresAt=(x.O.now()-timedelta(seconds=1)).isoformat())):
            with self.assertRaises(x.P.PreparationError):x.validate_approval(bad,self.root)
    def test_existing_shared_run_blocks_before_file_or_private_read(self):
        folder=self.root/x.B.ledger.LEASE_PATH;folder.mkdir(parents=True);(folder/'run.lock').write_text('preserved')
        with patch.object(x.P,'read_json',side_effect=AssertionError('approval read')),patch.object(x.os.environ,'get',side_effect=AssertionError('private read')):
            with self.assertRaisesRegex(x.P.PreparationError,'EXISTING_GLOBAL'):x.approved_entry(self.root,self.approval)
        self.assertEqual('preserved',(folder/'run.lock').read_text())
    def test_source_or_bytecode_change_never_repins(self):
        manifest=self.root/x.BASE/'prepared-v1.json';before=manifest.read_bytes()
        (self.root/x.FILES[0]).write_text('changed')
        for op in (x.prepare,x.check):
            with self.assertRaises(x.P.PreparationError):op(self.root)
        self.assertEqual(before,manifest.read_bytes())
    def test_diagnostic_dependency_and_prior_evidence_changes_block(self):
        for key,value in (('compiled',{'changed.class':'e'*64}),('prior_paid_hashes',{'run.lock':'f'*64})):
            with patch.object(x,key,return_value=value),self.assertRaises(x.P.PreparationError):x.check(self.root)
        (self.root/x.FILES[2]).write_text('changed diagnostic')
        with self.assertRaises(x.P.PreparationError):x.check(self.root)
    def test_same_factory_selects_diagnostic_session_for_both_modes(self):
        with patch.object(x.diagnostics,'DiagnosticSession',return_value='synthetic') as factory:
            for mode in ('OFFLINE','APPROVED'):
                lease=types.SimpleNamespace(scenarios=[])
                self.assertEqual('synthetic',x.create_session(lease,'transport',mode,[16,17]));self.assertEqual(mode,factory.call_args.args[3])
        with self.assertRaises(x.P.PreparationError):x.create_session(None,None,'UNREVIEWED')
    def test_paid_launcher_rechecks_handshake_and_strips_provider_keys_without_real_transport(self):
        lease=Mock();lease.directory=self.root;lease.scenarios=[]
        session=types.SimpleNamespace(secret='synthetic');server=Mock(server_port=12345)
        def run(*args,**kw):
            self.assertNotIn('OPENAI_API_KEY',kw['env']);self.assertNotIn('APP_TMDB_READACCESSTOKEN',kw['env'])
            session.hello_hook();raise TimeoutError('synthetic')
        with patch.dict(x.os.environ,{n:'synthetic' for n in x.parent.PRIVATE},clear=True),patch.object(x.B,'RemoteTransport') as remote,patch.object(x,'create_session',return_value=session) as factory,patch.object(x.B,'server',return_value=server),patch.object(x,'prerequisites') as gate,patch.object(x.subprocess,'run',side_effect=run):
            with self.assertRaises(x.P.PreparationError):x.launch_paid(self.root,lease,[16,17],self.approval)
            self.assertEqual('APPROVED',factory.call_args.args[2]);gate.assert_called_once_with(self.root,self.approval);remote.assert_called_once()
        self.assertTrue(lease.stopped);server.shutdown.assert_called_once()
    def test_offline_path_cannot_target_paid_slot_or_other_directory(self):
        for p in (x.ROOT/x.B.ledger.LEASE_PATH,x.ROOT/x.OFFLINE,self.root):
            with self.subTest(path=p),self.assertRaises(x.P.PreparationError):x.offline_bridge(p)
    def test_other_checkout_and_tampered_delegate_are_rejected_before_import(self):
        with self.assertRaises(x.P.PreparationError):x.approved_entry(self.root/'other',self.approval)
        with patch.object(x.P,'sha',return_value='bad'),patch.object(x.importlib.util,'spec_from_file_location') as load:
            with self.assertRaises(x.P.PreparationError):self.real_delegate(self.root)
            load.assert_not_called()
    real_delegate=staticmethod(x.delegate)


if __name__=='__main__':unittest.main()
