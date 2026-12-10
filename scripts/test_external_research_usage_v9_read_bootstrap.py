from contextlib import redirect_stdout
from copy import deepcopy
from io import BytesIO,StringIO
from pathlib import Path
from types import SimpleNamespace
import json,subprocess,unittest,uuid
from unittest.mock import patch,Mock
import external_research_usage_v9_read_bootstrap as B
import test_external_research_usage_v9_read_adapters as T
import external_fresh_artifact_proof as F
C,L,K,A,E,G,I,S=B.C,B.L,B.K,B.A,B.E,B.G,B.I,B.S
NOW=T.NOW


def authority():
    a=T.authority();index=deepcopy(a.index)
    for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        index['files'].update({str(r/p):'a'*64 for p in B.SOURCES})
        index['groups'].append(dict(directory=str(r/B.WORK/B.CLASSES),pattern='*.class',members=[]))
    return C.EvidenceAuthority(index,F.digest(index))


class App:
    def __init__(self,ctx,private,nonce):
        self.port=43123;self.closed=False
        self.ready=dict(scope=C.READONLY,status='V9_READ_APP_READY',owner=ctx.kh.owner,claimSha256=ctx.kh.claim_sha256,
            nonceSha256=I.sha(nonce.encode()),syntheticOnly=ctx.fixture,readOnly=True,accountIds=[16,17],port=self.port)
    def close(self):self.closed=True


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.root=C.frozen.ROOT/C.OFFLINE/uuid.uuid4().hex;self.root.mkdir(parents=True)
        (self.root/S.MARKER).write_bytes(G.encode(S.PURPOSE));(self.root/'target').mkdir();self.a=authority();self.calls=[];self.apps=[];self.io=T.FakeIO()
        self.ctx=SimpleNamespace(root=self.root,kh=K.Handoff('a'*32,'b'*64,'c'*64,True),fixture=True,authority=self.a,
            approval=dict(approvedAt=NOW.isoformat(),expiresAt=(NOW+T.timedelta(minutes=30)).isoformat()),gate=Mock())
        self.runtime=B.FixtureRuntime(self.io.value(),self.launch)
        self.adapter=B._LateAdapter(self.ctx,self.lookup,self.runtime)
    def lookup(self,key):
        self.assertTrue((self.root/B.ATTEMPT).is_file());self.calls.append(key);return T.settings()[key]
    def launch(self,ctx,private,nonce):
        self.assertEqual(T.settings(),private);a=App(ctx,private,nonce);self.apps.append(a);return a
    def db(self):return self.adapter.database(S.frozen.D.preflight.SQL)

    def test_lazy_provider_allowlist_and_owned_app_lifecycle(self):
        self.assertEqual([],self.calls);self.db();self.assertEqual(sorted(B.R.SETTINGS),self.calls)
        self.assertEqual(2,self.ctx.gate.call_count);self.assertEqual(1,len(self.apps));self.assertTrue((self.root/B.READY).is_file())
        self.adapter.close();self.assertTrue(self.apps[0].closed);self.assertEqual({},self.adapter.memory);self.assertIsNone(self.adapter.lookup)
        self.assertTrue((self.root/B.CLOSED).is_file());self.assertFalse((self.root/B.STOP).exists())

    def test_wrong_order_rejects_before_lookup_or_slot(self):
        with self.assertRaises(B.Stopped):self.adapter.tmdb(S.frozen.PATHS[0],4)
        self.assertEqual([],self.calls);self.assertFalse((self.root/B.DIRECTORY).exists())

    def test_gate_failure_prevents_private_lookup(self):
        self.ctx.gate.side_effect=ValueError(T.CANARY)
        with self.assertRaisesRegex(B.Stopped,'^V9_READ_BOOTSTRAP_STOPPED_NO_RETRY$'):self.db()
        self.assertEqual([],self.calls);self.assertFalse((self.root/B.DIRECTORY).exists())

    def test_partial_slot_never_resumes_or_reads_settings(self):
        (self.root/B.DIRECTORY).mkdir()
        with self.assertRaises(B.Stopped):self.db()
        self.assertEqual([],self.calls);self.assertEqual([],self.apps)

    def test_failed_lookup_consumes_slot_sanitizes_and_no_retry(self):
        self.adapter.lookup=lambda _:(_ for _ in ()).throw(RuntimeError(T.CANARY))
        with self.assertRaises(B.Stopped):self.db()
        self.assertTrue((self.root/B.STOP).is_file());self.assertEqual([],self.apps)
        with self.assertRaises(B.Stopped):self.db()
        self.assertEqual({},self.adapter.memory)

    def test_invalid_settings_never_launch(self):
        self.adapter.lookup=lambda key:'short' if key=='JWT_SECRET' else T.settings()[key]
        with self.assertRaises(B.Stopped):self.db()
        self.assertEqual([],self.apps);self.assertEqual({},self.adapter.memory)

    def test_launch_exception_closes_settings_and_blocks_sql(self):
        def fail(*_):raise RuntimeError(T.CANARY)
        self.adapter.runtime=B.FixtureRuntime(self.io.value(),fail)
        with self.assertRaises(B.Stopped):self.db()
        self.assertEqual([],self.io.processes);self.assertEqual({},self.adapter.memory)

    def test_bad_ready_binding_is_rejected_and_child_closed(self):
        for key,value in (('owner','0'*32),('claimSha256','0'*64),('nonceSha256','0'*64),('readOnly',1),('port',True),('syntheticOnly',False)):
            good=App(self.ctx,{},'a'*64).ready;good[key]=value
            with self.assertRaises(Exception):B._ready(self.ctx,'a'*64,good)

    def test_expiration_after_ready_closes_app_and_never_calls_mysql(self):
        self.ctx.gate.side_effect=(None,ValueError(T.CANARY))
        with self.assertRaises(B.Stopped):self.db()
        self.assertTrue(self.apps[0].closed);self.assertEqual([],self.io.processes)

    def test_child_close_failure_is_not_success(self):
        self.db();self.apps[0].close=lambda:(_ for _ in ()).throw(RuntimeError(T.CANARY))
        with self.assertRaises(B.Stopped):self.adapter.close()
        self.assertTrue((self.root/B.STOP).is_file());self.assertFalse((self.root/B.CLOSED).exists());self.assertEqual({},self.adapter.memory)

    def test_exact_false_before_any_io_and_fixture_cannot_live_fallback(self):
        with patch.object(B,'_run',side_effect=AssertionError):
            for v in (False,None,0,1,'yes',[],{}):
                with self.assertRaises(B.Stopped):B.collect(None,None,None,None,None,enabled=v)
                with self.assertRaises(B.Stopped):B.collect_fixture(None,None,None,None,None,None,self.runtime,enabled=v)
        live=B.FixtureRuntime(self.io.value(),B._JavaApp)
        with self.assertRaises(B.Stopped):B.collect_fixture(None,None,None,None,None,None,live,enabled=True)

    def test_no_canary_in_bootstrap_records(self):
        self.db();self.adapter.close()
        for p in (self.root/B.DIRECTORY).rglob('*'):
            if p.is_file():self.assertNotIn(T.CANARY.encode(),p.read_bytes())

    def test_java_command_fixed_and_no_private_args(self):
        args=B._command(self.a,True);self.assertEqual('java',args[0]);self.assertIn('SYNTHETIC_V1',args[1]);self.assertEqual(B.JAVA,args[-1])
        self.assertNotIn(T.CANARY,str(args));self.assertNotIn('JWT_SECRET',str(args))

    def test_missing_class_group_or_source_coverage_rejects(self):
        index=deepcopy(self.a.index);index['groups']=[g for g in index['groups'] if Path(g['directory']) not in {r/B.WORK/B.CLASSES for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE)}]
        with self.assertRaises(B.Stopped):B._authority(C.EvidenceAuthority(index,F.digest(index)))

    def test_java_ipc_stdin_only_public_ready_and_stop(self):
        nonce='d'*64;ready=App(self.ctx,{},nonce).ready;captured={}
        class Child:
            def __init__(self):self.stdin=T.Input();self.stdout=BytesIO(G.encode(ready)+b'\n');self.code=None
            def poll(self):return self.code
            def wait(self,timeout):self.code=0;return 0
            def kill(self):self.code=-9
        child=Child()
        def start(args,**kw):captured.update(args=args,**kw);return child
        with patch.object(B.subprocess,'Popen',start),patch.object(B,'_command',return_value=['java',B.JAVA]):
            app=B._JavaApp(self.ctx,T.settings(),nonce);self.assertEqual(43123,app.port);app.close()
        self.assertTrue(set(captured['env'])<=set(B.R.OS_KEYS));self.assertNotIn(T.CANARY,str(captured['args']))
        self.assertIn(b'STOP\n',child.stdin.saved);self.assertIn(T.CANARY.encode(),child.stdin.saved);self.assertEqual(0,child.code)

    def test_cli_inert(self):
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,B.main())
        self.assertIn('DISABLED',out.getvalue());self.assertEqual([],self.calls)


class IntegrationTests(unittest.TestCase):
    def test_original_collector_with_fake_bootstrap_and_private_lookup(self):
        a=authority();case=T.T.CollectorTests();case.a=a;io=T.FakeIO();apps=[];lookups=[]
        def launch(ctx,private,nonce):app=App(ctx,private,nonce);apps.append(app);return app
        def lookup(key):
            self.assertTrue((case.root/L.ATTEMPT).is_file());self.assertTrue((case.root/C.FRESH/'local-initial/attempt.lock').is_file())
            lookups.append(key);return T.settings()[key]
        with patch.object(C.EvidenceAuthority,'verify',autospec=True):
            case.new();h=B.collect_fixture(case.root,case.ph,case.ah,case.kh,a,lookup,B.FixtureRuntime(io.value(),launch),enabled=True,clock=lambda:NOW)
            result=L.review_fixture(case.root,h,case.ph,case.ah,case.kh,a,enabled=True,clock=lambda:NOW)
            self.assertFalse(result['operationallyApproved']);self.assertEqual(9,len(lookups));self.assertTrue(apps[0].closed)
            self.assertEqual(2,len(io.processes));self.assertEqual(9,len(io.connections));self.assertTrue((case.root/B.CLOSED).is_file())
            for p in case.root.rglob('*'):
                if p.is_file():self.assertNotIn(T.CANARY.encode(),p.read_bytes())


if __name__=='__main__':unittest.main()
