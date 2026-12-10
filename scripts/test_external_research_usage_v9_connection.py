"""No real connection/claim/secret reads. Exact new classes over public fixtures."""
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch
import uuid
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import external_research_usage_v9_connection as P
import test_external_research_usage_v9_sdk as fixtures
from test_followup_classifier_session import request
C,S=P.C,P.S
ORIGINAL_PROVIDER=P._provider_values


def authority():
    a=fixtures.authority();index=a.index
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        for rel in P.SOURCES:index['files'][str(root/rel)]='a'*64
    return C.EvidenceAuthority(index,fixtures.fixtures.fixtures.F.digest(index))


def before_run(prepared=None):
    source,hello,_=fixtures.fixtures.fixtures.fixture(prepared)
    target=C.frozen.ROOT/C.OFFLINE/uuid.uuid4().hex;target.mkdir()
    for rel in (P.INPUTS-{P.RUN})|{S.MARKER}:
        path=target/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((source.root/rel).read_bytes())
    return target,source.prepared_sha256,source.root


class ConnectionTests(unittest.TestCase):
    begin=fixtures.SdkTests.begin
    locator=fixtures.SdkTests.locator
    saved=fixtures.SdkTests.saved
    prefix=fixtures.SdkTests.prefix

    def setUp(self):
        self.roots=[];self.wall=[fixtures.fixtures.fixtures.base.NOW];self.turn=[0.0];self.rate=[0.0]
        self.proof=patch.object(C.EvidenceAuthority,'verify',return_value=None).start()
        self.private=patch.object(P,'_provider_values',side_effect=AssertionError('PRIVATE_FORBIDDEN')).start()
        self.addCleanup(patch.stopall);self.addCleanup(self.cleanup)

    def cleanup(self):
        self.private.assert_not_called()
        for root in self.roots:
            if root.exists():shutil.rmtree(root)

    def grant(self):
        root,h,source=before_run();self.roots.extend((source,root));self.root=root
        return P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.wall[0])

    def connect(self,fault='NONE'):
        self.grant_value=self.grant()
        self.session=P._connect(self.grant_value,fault=fault,lease_clock=lambda:self.rate[0],
            turn_clock=lambda:self.turn[0],advance=lambda n:self.rate.__setitem__(0,self.rate[0]+n))
        self.lease=self.session.lease;self.folder=self.lease.directory
        self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))
        return self.session

    def rows(self):return [json.loads(v) for v in (self.folder/'journal.jsonl').read_bytes().splitlines()]

    def test_eleven_turns_use_fresh_authority_each_sdk_and_close_once(self):
        s=self.connect();before=self.proof.call_count;self.prefix(11)
        self.assertEqual(16,self.proof.call_count-before);self.assertEqual(16,s.gates)
        self.assertEqual(16,sum(r['stage']=='RECEIVED' for r in self.rows()));self.assertEqual('1.37',str(self.lease.reserved))
        s.finish_run();self.assertTrue(s.grant.closed)
        with self.assertRaises(Exception):s.control('/counts',{})
        with self.assertRaises(Exception):s.finish_run()
        self.assertFalse((self.root/P.STOP).exists())

    def test_registry_bytes_are_preserved_and_run_records_bind_exact_owner(self):
        grant=self.grant();claim=grant.engine.reader._read(C.REGISTRY+'/successor.lock')
        session=P._connect(grant,lease_clock=lambda:0,turn_clock=lambda:0)
        self.assertEqual(claim,grant.engine.reader._read(C.REGISTRY+'/successor.lock'))
        self.assertEqual(session.lease.owner,grant.owner);self.assertTrue(grant.synthetic)
        self.assertFalse(json.loads((self.root/P.RUN).read_bytes())['syntheticOnly'])
        self.assertTrue(json.loads((self.root/P.BIND).read_bytes())['syntheticOnly'])

    def test_default_and_cli_flags_do_not_read_or_connect(self):
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(StringIO()) as out:
            P.main()
            for enabled in (False,None,0,1,'true',{},[]):
                with self.assertRaises(P.Stopped):P.connect('a'*64,object(),enabled=enabled)
        self.assertEqual('V9_CONNECTION_DISABLED',json.loads(out.getvalue())['status'])

    def test_foreign_or_synthetic_grants_never_enter_real_transport(self):
        grant=self.grant()
        for value in (object(),grant):
            with self.assertRaises(P.Stopped):P.ApprovedTransport(value)
        with self.assertRaises(P.Stopped):P.Grant(object(),grant.engine)
        with self.assertRaises(P.Stopped):P._connect(object())

    def test_real_engine_rejects_fixture_root_and_clock_without_io(self):
        grant=self.grant()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')):
            with self.assertRaises(Exception):P._Engine(self.root,'a'*64,authority())
            with self.assertRaises(P.Stopped):P._Engine(C.frozen.CANONICAL,'a'*64,authority(),clock=lambda:0)

    def test_forged_operational_flag_fails_validation_before_private_import_or_lookup(self):
        grant=self.grant();grant.engine.fixture=False
        registry=SimpleNamespace(OpenKey=Mock(side_effect=AssertionError('NO_PRIVATE')))
        with patch.dict(sys.modules,{'winreg':registry}),patch.object(P.os.environ,'get',side_effect=AssertionError('NO_ENV')) as env:
            with self.assertRaises(P.Stopped):ORIGINAL_PROVIDER(grant)
            registry.OpenKey.assert_not_called();env.assert_not_called()

    def test_unreviewed_registry_blocks_connection_without_touching_it(self):
        root,h,source=before_run();self.roots.extend((root,source));other=root/'target/external-integration-paid-registry-v5';other.mkdir()
        with self.assertRaises(P.Stopped):P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.wall[0])
        self.assertFalse((root/P.CONNECTION).exists());self.assertEqual([],list(other.iterdir()))

    def test_missing_coverage_and_unmarked_fixture_fail_before_run(self):
        root,h,source=before_run();self.roots.extend((source,root));a=authority()
        a.index['files'].pop(str(C.frozen.CANONICAL/P.SOURCES[0]))
        with self.assertRaises(P.Stopped):P.fixture_grant(root,h,a,enabled=True)
        (root/S.MARKER).write_text('{}')
        with self.assertRaises(P.Stopped):P.fixture_grant(root,h,authority(),enabled=True)
        self.assertFalse((root/C.PAID).exists())

    def test_existing_and_partial_run_cannot_be_resumed(self):
        grant=self.grant();folder=self.root/C.PAID;folder.mkdir()
        with self.assertRaises(P.Stopped):P._connect(grant)
        self.assertEqual([],list(folder.iterdir()))
        with self.assertRaises(P.Stopped):P.fixture_grant(self.root,grant.engine.reader.prepared_sha256,authority(),enabled=True,clock=lambda:self.wall[0])

    def test_second_grant_is_rejected_before_run_and_cannot_poison_winner(self):
        first=self.grant();before=(self.root/P.CONNECTION).read_bytes()
        with self.assertRaises(P.Stopped):P.fixture_grant(self.root,first.engine.reader.prepared_sha256,authority(),enabled=True,clock=lambda:self.wall[0])
        self.assertEqual(before,(self.root/P.CONNECTION).read_bytes())
        session=P._connect(first,lease_clock=lambda:0,turn_clock=lambda:0)
        before=(self.root/P.RUN).read_bytes()
        with self.assertRaises(P.Stopped):P.fixture_grant(self.root,first.engine.reader.prepared_sha256,authority(),enabled=True,clock=lambda:self.wall[0])
        self.assertEqual(before,(self.root/P.RUN).read_bytes());self.assertFalse((self.root/P.STOP).exists())
        first.validate();self.assertFalse(session.lease.stopped)

    def test_proof_failure_before_run_still_consumes_connection_attempt(self):
        root,h,source=before_run();self.roots.extend((root,source));self.proof.side_effect=OSError('CANARY_SECRET')
        with self.assertRaisesRegex(P.Stopped,'^V9_CONNECTION_CONSUMED_NO_RESUME$'):P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.wall[0])
        self.assertTrue((root/P.CONNECTION).exists());self.assertFalse((root/C.PAID).exists())
        self.proof.side_effect=None
        with self.assertRaises(P.Stopped):P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.wall[0])

    def test_partial_connection_record_is_not_repaired(self):
        root,h,source=before_run();self.roots.extend((root,source))
        (root/P.CONNECTION).write_bytes(b'')
        with self.assertRaises(P.Stopped):P.fixture_grant(root,h,authority(),enabled=True,clock=lambda:self.wall[0])
        self.assertEqual(b'',(root/P.CONNECTION).read_bytes());self.assertFalse((root/C.PAID).exists())

    def test_wire_guard_precedes_fresh_authorization_and_reserve(self):
        self.connect();s=self.begin(0);before=self.proof.call_count;raw=json.loads(request(s));raw['store']=True
        with self.assertRaises(P.B.P.PreparationError):self.session.sdk(json.dumps(raw).encode())
        self.assertEqual(before,self.proof.call_count);self.assertEqual('0',str(self.lease.reserved));self.assertFalse(self.grant_value.stopped)

    def test_gate_cost_and_web_reserve_share_original_deadline(self):
        self.connect();s=self.begin(0);start=self.session.turn_started;original=self.grant_value.validate
        def slow(**kw):original(**kw);self.turn[0]+=6
        with patch.object(self.grant_value,'validate',side_effect=slow),patch.object(self.session.transport,'request_observed',wraps=self.session.transport.request_observed) as remote:
            self.session.sdk(request(s))
        self.assertEqual(start,self.session.turn_started);self.assertEqual(14,remote.call_args.args[3])
        self.saved(s);s=self.begin(1);self.session.sdk(request(s));self.turn[0]=self.session.turn_started+15
        with self.assertRaises(Exception):self.session.sdk(request(s,True))
        self.assertEqual('0.04',str(self.lease.reserved))

    def test_gate_expiration_stops_before_reserve_and_cannot_resume_after_clock_reset(self):
        self.connect();s=self.begin(0);self.wall[0]+=timedelta(minutes=31)
        with self.assertRaises(P.Stopped):self.session.sdk(request(s))
        self.assertEqual('0',str(self.lease.reserved));self.assertTrue(self.grant_value.stopped)
        self.wall[0]-=timedelta(minutes=31)
        with self.assertRaises(Exception):self.session.sdk(request(s))

    def test_receipt_change_rejected_before_new_reservation(self):
        self.connect();s=self.begin(0);(self.root/C.FRESH/'account-report.json').write_text('{}')
        with self.assertRaises(P.Stopped):self.session.sdk(request(s))
        self.assertEqual(0,self.session.gates);self.assertEqual('0',str(self.lease.reserved))

    def test_control_binding_tamper_is_terminal_and_secret_free(self):
        self.connect();(self.root/P.START).write_text('{"CANARY":"SECRET"}')
        with self.assertRaisesRegex(P.Stopped,'^V9_CONNECTION_BINDING_REJECTED_NO_RESUME$'):self.session.control('/hello',{})
        self.assertTrue(self.lease.stopped);self.assertNotIn('CANARY',(self.root/P.STOP).read_text())

    def test_incomplete_keeps_original_usage_exception_diagnostic_order_and_no_followup(self):
        self.connect('INCOMPLETE');s=self.begin(0)
        with self.assertRaises(P.B.P.PreparationError):self.session.sdk(request(s))
        stages=[r['stage'] for r in self.rows()]
        self.assertEqual(['SAFE_TRANSPORT_DIAGNOSTIC',P.W.EVENT,'REMOTE_OUTCOME_UNKNOWN'],stages[-3:])
        self.assertEqual('0.02',str(self.lease.reserved));self.assertTrue(self.grant_value.stopped)
        before=(self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(Exception):self.session.sdk(request(s))
        self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes())

    def test_projection_unavailable_does_not_invent_usage_reason(self):
        self.connect('NULL_USAGE');s=self.begin(0)
        with self.assertRaises(P.B.P.PreparationError):self.session.sdk(request(s))
        self.assertFalse(any(r['stage']==P.W.EVENT for r in self.rows()))

    def test_classifier_rejection_stays_after_received(self):
        self.connect('A4_UNSUPPORTED');self.prefix(2);s=self.begin(2)
        with self.assertRaises(P.B.P.PreparationError):self.session.sdk(request(s))
        self.assertEqual(['RECEIVED','FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2','STOPPED_REVIEW_REQUIRED'],[r['stage'] for r in self.rows()[-3:]])

    def test_stop_marker_is_attempted_once_and_partial_write_is_not_repaired(self):
        self.connect();original=self.grant_value.engine.reader.write
        def partial(rel,value):
            if rel==P.STOP:(self.root/P.STOP).write_bytes(b'');raise OSError('CANARY')
            return original(rel,value)
        with patch.object(self.grant_value.engine.reader,'write',side_effect=partial) as write:
            self.grant_value.stop();self.grant_value.stop();self.assertEqual(1,write.call_count)
        self.assertEqual(b'',(self.root/P.STOP).read_bytes())
        with self.assertRaises(P.Stopped):self.grant_value.validate()

    def test_run_fsync_failure_leaves_consumed_slot_and_no_private_lookup(self):
        grant=self.grant();original=grant.engine.reader.write
        def fail(rel,value):
            if rel==P.RUN:raise OSError('CANARY')
            return original(rel,value)
        with patch.object(grant.engine.reader,'write',side_effect=fail):
            with self.assertRaises(P.Stopped):P._connect(grant)
        self.assertTrue((self.root/C.PAID).exists())

    def test_early_finish_is_terminal_and_does_not_certify_completion(self):
        self.connect()
        with self.assertRaises(P.Stopped):self.session.finish_run()
        self.assertFalse((self.root/P.END).exists());self.assertTrue(self.grant_value.stopped)

    def test_receive_rejects_foreign_transport_before_any_io(self):
        self.connect()
        with self.assertRaises(P.Stopped):P.receive(object(),b'{}',1,{},'CLASSIFY',self.lease,lambda:0)

    def test_duplicate_session_cannot_rebind_existing_lease(self):
        self.connect();before=(self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(P.Stopped):P.Session(self.lease,self.session.transport,enabled=True,turn_clock=lambda:0)
        self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes());self.assertIs(self.lease._session,self.session)

    def test_replaced_transport_is_rejected_before_reservation(self):
        self.connect();s=self.begin(0);self.session.transport=P.MemoryTransport()
        with self.assertRaises(P.Stopped):self.session.sdk(request(s))
        self.assertEqual('0',str(self.lease.reserved));self.assertFalse(any(r['stage']=='DISPATCHED' for r in self.rows()))


if __name__=='__main__':unittest.main()
