"""Pure public fixtures and frozen memory transport; network/process audit inherited."""
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import json
from pathlib import Path
import shutil
import threading
import unittest
from unittest.mock import patch

import external_research_usage_v9_sdk as K
import test_external_research_usage_v9_lifecycle as fixtures
import test_followup_classifier_session as helpers
from test_followup_classifier_session import request

L,S,C,O = K.L,K.S,K.C,K.O


def authority():
    a=fixtures.authority();index=a.index
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        for rel in K.SOURCES:index['files'][str(root/rel)]='a'*64
    return C.EvidenceAuthority(index,fixtures.fixtures.F.digest(index))


class SdkTests(unittest.TestCase):
    begin=helpers.SessionTests.begin
    locator=helpers.SessionTests.locator
    saved=helpers.SessionTests.saved
    prefix=helpers.SessionTests.prefix

    def setUp(self):
        self.roots=[];self.turn=[0.0];self.rate=[0.0];self.wall=[fixtures.fixtures.base.NOW]
        self.proof=patch.object(C.EvidenceAuthority,'verify',return_value=None).start()
        self.addCleanup(patch.stopall);self.addCleanup(self.cleanup)
        reader,h,_=fixtures.fixtures.fixture();self.roots.append(reader.root)
        self.driver=L.Driver(S.Consumer(reader,authority(),clock=lambda:self.wall[0]))
        self.driver.begin(h);self.driver.permit('START');self.driver.permit('RUN')
        self.session=K.SyntheticSession(self.driver,enabled=True,turn_clock=lambda:self.turn[0],
            lease_clock=lambda:self.rate[0],advance=lambda n:self.rate.__setitem__(0,self.rate[0]+n))
        self.folder=self.session.lease.directory;self.roots.append(self.folder)
        self.lease=self.session.lease;self.transport=self.session.transport
        self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))

    def cleanup(self):
        for root in self.roots:
            if root.exists():shutil.rmtree(root)

    def rows(self):
        return [json.loads(r) for r in (self.folder/'journal.jsonl').read_text().splitlines()]

    def assert_gate_denied(self):
        s=self.begin(0)
        with patch.object(self.transport,'request_observed') as remote:
            with self.assertRaisesRegex(K.Stopped,'^V9_SDK_AUTHORIZATION_REJECTED_NO_RESUME$'):
                self.session.sdk(request(s))
            remote.assert_not_called()
        self.assertEqual('0',str(self.lease.reserved));self.assertTrue(self.lease.stopped)
        self.assertFalse(any(r['stage']=='DISPATCHED' for r in self.rows()))
        with self.assertRaises(Exception):self.session.sdk(request(s))

    def test_sixteen_sdk_calls_each_run_full_fresh_check_with_frozen_limits(self):
        before=self.proof.call_count
        self.prefix(11)
        self.assertEqual(16,self.proof.call_count-before)
        self.assertEqual(16,len(self.session.report()['gateSamples']))
        self.assertEqual({'CLASSIFY':11,'WEB':5},self.lease.calls)
        self.assertEqual('1.37',str(self.lease.reserved));self.assertEqual(11,self.lease.index)
        self.assertEqual(16,sum(r['stage']=='RECEIVED' for r in self.rows()))
        self.assertFalse(self.session.report()['liveReady'])

    def test_wire_guard_precedes_v9_gate_and_reservation(self):
        s=self.begin(0);before=self.proof.call_count;raw=json.loads(request(s))
        for update in ({'max_output_tokens':801},{'store':True},{'model':'CANARY_SECRET'}):
            with self.assertRaises(O.B.P.PreparationError):self.session.sdk(json.dumps(dict(raw,**update)).encode())
        self.assertEqual(before,self.proof.call_count);self.assertEqual('0',str(self.lease.reserved))

    def test_gate_cost_reduces_same_turn_and_transport_timeout(self):
        s=self.begin(0);original=self.driver.consumer._validate
        def slow(h):
            result=original(h);self.turn[0]+=6;return result
        with patch.object(self.driver.consumer,'_validate',side_effect=slow),patch.object(self.transport,'request_observed',wraps=self.transport.request_observed) as remote:
            self.session.sdk(request(s))
        self.assertEqual(14,remote.call_args.args[3])
        self.assertEqual([dict(gateMs=6000,remainingMs=14000)],self.session.report()['gateSamples'])
        self.assertEqual(0,self.session.turn_started)

    def test_gate_exhaustion_stops_before_reservation(self):
        original=self.driver.consumer._validate
        def slow(h):result=original(h);self.turn[0]=20;return result
        with patch.object(self.driver.consumer,'_validate',side_effect=slow):self.assert_gate_denied()

    def test_web_five_second_reserve_shares_classification_deadline(self):
        self.prefix(1);s=self.begin(1);self.session.sdk(request(s));self.turn[0]=15
        with patch.object(self.transport,'request_observed') as remote:
            with self.assertRaises(O.B.P.PreparationError):self.session.sdk(request(s,True))
            remote.assert_not_called()
        self.assertEqual('0.04',str(self.lease.reserved));self.assertEqual(3,len(self.session.gate_samples))

    def test_dispatch_fsync_cost_rechecked_without_transport_or_new_budget(self):
        s=self.begin(0);event=self.lease.event
        def slow(stage,values):
            event(stage,values)
            if stage=='DISPATCHED':self.turn[0]=20
        with patch.object(self.lease,'event',side_effect=slow),patch.object(self.transport,'request_observed') as remote:
            with self.assertRaises(O.B.P.PreparationError):self.session.sdk(request(s))
            remote.assert_not_called()
        self.assertEqual('0.02',str(self.lease.reserved));self.assertTrue(self.lease.stopped)

    def test_expired_approval_after_run_is_checked_per_sdk(self):
        self.wall[0]+=timedelta(minutes=31);self.assert_gate_denied()

    def test_receipt_tamper_after_run_is_rejected_per_sdk(self):
        fixtures.fixtures.base.put(self.driver.root,C.FRESH+'/account-report.json',{})
        self.assert_gate_denied()

    def test_source_proof_failure_is_fixed_and_withholds_canary(self):
        self.proof.side_effect=OSError('CANARY_SECRET_URL');self.assert_gate_denied()
        self.assertNotIn('CANARY',json.dumps(self.session.report()))

    def test_owner_binding_and_consumed_record_are_checked(self):
        self.lease.owner='f'*32;self.assert_gate_denied()

    def test_binding_tamper_is_rejected(self):
        fixtures.fixtures.base.put(self.driver.root,K.SLOT+'/binding.json',{'CANARY':'SECRET'})
        self.assert_gate_denied()

    def test_start_record_tamper_is_rejected(self):
        fixtures.fixtures.base.put(self.driver.root,L.SLOT+'/start.json',{})
        self.assert_gate_denied()

    def test_finish_phase_cannot_issue_sdk_authorization(self):
        self.driver.permit('FINISH');self.assert_gate_denied()

    def test_second_session_consumes_no_new_lease_and_keeps_binding(self):
        path=self.driver.root/K.SLOT/'binding.json';before=path.read_bytes()
        with patch.object(O,'Lease') as lease:
            with self.assertRaisesRegex(K.Stopped,'^V9_SDK_BINDING_FAILED_NO_RESUME$'):
                K.SyntheticSession(self.driver,enabled=True)
            lease.assert_not_called()
        self.assertEqual(before,path.read_bytes())

    def test_false_missing_null_truthy_enable_never_performs_io(self):
        for enabled in (False,None,0,1,'true',{},[]):
            with patch.object(Path,'open',side_effect=AssertionError('NO_IO')):
                with self.assertRaisesRegex(K.Stopped,'^V9_SDK_SYNTHETIC_DISABLED$'):
                    K.SyntheticSession(self.driver,enabled=enabled)
        with self.assertRaises(K.Stopped):K.SyntheticSession(object(),enabled=True)

    def test_missing_new_index_coverage_fails_before_slot(self):
        self.driver.consumer.authority.index['files'].pop(str(C.frozen.CANONICAL/K.SOURCES[0]))
        with self.assertRaisesRegex(K.Stopped,'^V9_SDK_INDEX_COVERAGE$'):
            K.SyntheticSession(self.driver,enabled=True)

    def test_reentry_or_hook_replacement_never_calls_transport(self):
        s=self.begin(0);self.session._entered=True
        with self.assertRaisesRegex(K.Stopped,'^V9_SDK_REENTRY_OR_HOOK$'):self.session.sdk(request(s))
        self.session._entered=False;self.session.dispatch_hook=lambda:None
        with self.assertRaises(K.Stopped):self.session.sdk(request(s))
        self.assertEqual('0',str(self.lease.reserved))

    def test_nonfinite_and_backwards_gate_clock_fail_closed(self):
        self.session._last_clock=1;self.assert_gate_denied()

    def test_nonfinite_clock_rejected_by_original_pre_gate_deadline(self):
        s=self.begin(0);self.turn[0]=float('nan');before=self.proof.call_count
        with self.assertRaises(O.B.P.PreparationError):self.session.sdk(request(s))
        self.assertEqual(before,self.proof.call_count);self.assertEqual('0',str(self.lease.reserved))

    def test_partial_binding_creation_is_not_repaired_or_reused(self):
        path=self.driver.root/K.SLOT/'binding.json';path.unlink()
        with self.assertRaises(K.Stopped):K.SyntheticSession(self.driver,enabled=True)
        self.assertFalse(path.exists());self.assert_gate_denied()

    def test_lifecycle_mutex_held_through_frozen_transport(self):
        s=self.begin(0);original=self.transport.request_observed
        def receive(*args):
            self.assertFalse(self.driver.mutex.acquire(blocking=False))
            return original(*args)
        with patch.object(self.transport,'request_observed',side_effect=receive):self.session.sdk(request(s))
        self.assertTrue(self.driver.mutex.acquire(blocking=False));self.driver.mutex.release()

    def test_binding_path_and_redirect_fail_closed(self):
        with self.assertRaises(K.Stopped):K._path(self.driver.root,'../secret')
        path=self.driver.root/K.SLOT/'binding.json';path.write_bytes(b'x'*4097)
        self.assert_gate_denied()

    def test_incomplete_retains_original_frozen_first_rejection_and_no_retry(self):
        self.transport.source.usage_fault='INCOMPLETE';s=self.begin(0)
        with self.assertRaises(O.B.P.PreparationError):self.session.sdk(request(s))
        rows=self.rows();self.assertEqual(['SAFE_TRANSPORT_DIAGNOSTIC',O.EVENT,'REMOTE_OUTCOME_UNKNOWN'],[r['stage'] for r in rows[-3:]])
        self.assertEqual('STATUS',rows[-2]['condition']);self.assertEqual(1,len(self.session.gate_samples))
        self.assertEqual(0,sum(r['stage']=='RECEIVED' for r in rows));self.assertEqual('0.02',str(self.lease.reserved))

    def test_default_and_live_switch_are_inert_without_io(self):
        output=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(output):
            self.assertEqual(0,K.main())
        self.assertIn('V9_SDK_DISABLED',output.getvalue())


if __name__=='__main__':unittest.main()
