"""No actual launch/private access in unit suite; fresh Java checks are separate."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import external_research_usage_v9_driver as D
import test_external_research_usage_v9_connection as T
P,C=D.P,D.C


def authority():
    a=T.authority()
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        for rel in D.SOURCES:a.index['files'][str(root/rel)]='a'*64
        a.index['files'][str(root/'target/external-research-usage-v8-work-20261204/classpath.json')]='a'*64
        a.index['groups'].append(dict(directory=str(root/D.WORK/D.CLASSES),pattern='*.class',members=[]))
    return C.EvidenceAuthority(a.index,T.fixtures.fixtures.fixtures.F.digest(a.index))


class DriverTests(unittest.TestCase):
    def setUp(self):
        self.base=T.ConnectionTests();self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.roots=self.base.roots
        root,h,source=T.before_run();self.roots.extend((root,source));self.root=root
        grant=P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.base.wall[0])
        self.session=P._connect(grant,lease_clock=lambda:self.base.rate[0],turn_clock=lambda:self.base.turn[0],advance=lambda n:self.base.rate.__setitem__(0,self.base.rate[0]+n))
        self.base.session=self.session;self.base.lease=self.session.lease;self.base.folder=self.session.lease.directory

    def test_exact_session_and_coverage_required(self):
        with self.assertRaises(D.Stopped):D.Broker(object())
        self.session.grant.engine.authority.index['files'].pop(str(C.frozen.ECLIPSE/D.SOURCES[0]))
        with self.assertRaises(D.Stopped):D.Broker(self.session)

    def test_gate_is_original_fresh_authority_and_start_once(self):
        b=D.Broker(self.session);before=self.base.proof.call_count
        b.control('/driver-start',b.binding);self.assertEqual(before+1,self.base.proof.call_count)
        self.assertEqual(C.SCOPE,b.control('/hello',{})['scope'])
        with self.assertRaises(D.Stopped):b.control('/driver-start',b.binding)

    def test_no_control_sdk_public_before_handshake(self):
        b=D.Broker(self.session)
        for f in (lambda:b.control('/hello',{}),lambda:b.sdk(b'CANARY'),lambda:b.public('/CANARY')):
            with self.assertRaisesRegex(D.Stopped,'^V9_DRIVER_STOPPED_NO_RESUME$'):f()
        self.assertEqual(0,self.session.gates)

    def test_binding_tamper_rejected_without_echo(self):
        b=D.Broker(self.session)
        for value in ({},dict(b.binding,owner='CANARY'),dict(b.binding,syntheticOnly=1),dict(b.binding,extra='CANARY')):
            with self.assertRaises(C.Rejected) as e:b.control('/driver-gate',value)
            self.assertNotIn('CANARY',str(e.exception))

    def test_slot_is_exclusive_and_partial_is_preserved(self):
        b=D.Broker(self.session);path=b.lease.directory/'java-launch.lock';path.write_bytes(b'CANARY_PARTIAL')
        with self.assertRaises(FileExistsError):D.consume(b)
        self.assertEqual(b'CANARY_PARTIAL',path.read_bytes())

    def test_slot_binding_is_rechecked_after_creation(self):
        b=D.Broker(self.session);D.consume(b);(b.lease.directory/'java-launch.lock').write_text('{}')
        with self.assertRaises(C.Rejected):b.gate()

    def test_same_raw_sdk_bytes_and_return_pass_unchanged(self):
        b=D.Broker(self.session);b.control('/driver-start',b.binding);raw=b'CANARY';out=b'RESPONSE'
        with patch.object(self.session,'sdk',return_value=out) as sdk:
            self.assertIs(out,b.sdk(raw));sdk.assert_called_once_with(raw)

    def test_default_false_null_truthy_never_launch_or_touch_slot(self):
        for value in (False,None,0,1,'true',{},[]):
            with patch.object(D.subprocess,'Popen',side_effect=AssertionError('NO_LAUNCH')):
                with self.assertRaises(D.Stopped):D.run(self.session,enabled=value)
        self.assertFalse((self.session.lease.directory/'java-launch.lock').exists())

    def test_spawn_failure_consumes_and_stops_without_message(self):
        server=SimpleNamespace(server_port=1234,serve_forever=lambda:None,shutdown=lambda:None,server_close=lambda:None)
        with patch.object(P.B,'server',return_value=server),patch.object(D.subprocess,'Popen',side_effect=RuntimeError('CANARY_SECRET')) as spawn:
            with self.assertRaisesRegex(D.Stopped,'^V9_DRIVER_STOPPED_NO_RESUME$'):D.run(self.session,enabled=True)
        self.assertEqual(1,spawn.call_count);self.assertTrue(self.session.grant.stopped)
        self.assertTrue((self.session.lease.directory/'java-launch.lock').exists())
        with patch.object(D.subprocess,'Popen',side_effect=AssertionError('NO_RETRY')):
            with self.assertRaises(D.Stopped):D.run(self.session,enabled=True)

    def test_normal_launch_uses_pipe_and_closes_only_after_complete_product(self):
        server=SimpleNamespace(server_port=1234,serve_forever=lambda:None,shutdown=lambda:None,server_close=lambda:None)
        captured={}
        def make_server(broker):captured['broker']=broker;return server
        class Child:
            returncode=0
            def communicate(child,payload,timeout):
                value=json.loads(payload);b=captured['broker']
                self.assertEqual(self.session.secret,value['credential']);self.assertGreater(timeout,0)
                b.control('/driver-start',value['binding']);b.control('/rooms',dict(A=1,B=2,C=3,D=4));self.base.prefix(11)
            def poll(child):return 0
        with patch.object(P.B,'server',side_effect=make_server),patch.object(D.subprocess,'Popen',return_value=Child()) as spawn:
            result=D.run(self.session,enabled=True)
        self.assertTrue(self.session.grant.closed);self.assertFalse(self.session.grant.stopped)
        self.assertEqual('COMPLETED_PENDING_HUMAN_REVIEW',result['status'])
        args,kw=spawn.call_args;self.assertNotIn(self.session.secret,str(args)+str(kw['env']))
        self.assertEqual(D.subprocess.DEVNULL,kw['stdout']);self.assertEqual(D.subprocess.DEVNULL,kw['stderr'])
        with self.assertRaises(D.Stopped):D.run(self.session,enabled=True)
        self.assertFalse(self.session.lease.stopped);self.assertFalse(self.session.grant.stopped)

    def test_timeout_kills_child_and_stops_without_resume(self):
        server=SimpleNamespace(server_port=1234,serve_forever=lambda:None,shutdown=lambda:None,server_close=lambda:None)
        child=unittest.mock.Mock();child.poll.return_value=None;child.communicate.side_effect=D.subprocess.TimeoutExpired('CANARY',1)
        with patch.object(P.B,'server',return_value=server),patch.object(D.subprocess,'Popen',return_value=child):
            with self.assertRaisesRegex(D.Stopped,'^V9_DRIVER_STOPPED_NO_RESUME$'):D.run(self.session,enabled=True)
        child.kill.assert_called_once();child.wait.assert_called_once();self.assertTrue(self.session.grant.stopped)

    def test_fixed_command_never_contains_capability_or_old_property(self):
        args=D.command(self.session)
        self.assertEqual(('java','-D'+D.PROPERTY+'=SYNTHETIC_V1','-cp'),args[:3])
        self.assertEqual(D.JAVA,args[-1]);self.assertNotIn(self.session.secret,' '.join(args))
        self.assertNotIn('usage.v8.run',' '.join(args))


class EntryTests(unittest.TestCase):
    def test_environment_excludes_inherited_private_and_java_options(self):
        with patch.dict(D.os.environ,{'OPENAI_API_KEY':'CANARY','APP_TMDB_READACCESSTOKEN':'CANARY','JAVA_TOOL_OPTIONS':'CANARY','JWT_SECRET':'CANARY'}):
            e=D.environment(True)
        self.assertNotIn('CANARY',json.dumps(e));self.assertTrue(set(e)<={'SystemRoot','WINDIR','PATH','TEMP','TMP'})

    def test_only_exact_memory_java_settings_are_allowed(self):
        valid={k:'MEMORY_ONLY' for k in D.JAVA_SETTINGS}
        self.assertTrue(D.JAVA_SETTINGS<=D.environment(False,valid).keys())
        for data in (None,{},dict(valid,OPENAI_API_KEY='CANARY'),dict(valid,JWT_SECRET=''),dict(valid,JWT_SECRET=True)):
            with self.assertRaises(D.Stopped):D.environment(False,data)
        with self.assertRaises(D.Stopped):D.environment(True,valid)

    def test_cli_always_inert(self):
        with redirect_stdout(StringIO()) as out:self.assertEqual(0,D.main())
        self.assertEqual('V9_DRIVER_DISABLED',json.loads(out.getvalue())['status'])


if __name__=='__main__':unittest.main()
