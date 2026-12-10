"""Safe fixed phase projection, durable failure snapshot, original authority unchanged."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import external_research_usage_v9_timing as T
import test_external_research_usage_v9_sdk as fixtures

CANARY='CANARY_QUESTION_URL_KEY_EXCEPTION'


class RecorderTests(unittest.TestCase):
    def frame(self,n=0):return SimpleNamespace(f_code=T.FUNCTIONS[n].__code__)
    def test_fixed_nested_inclusive_and_selected_child_exclusive_times(self):
        ticks=iter((0,1_000_000,2_000_000,5_000_000,7_000_000,8_000_000))
        r=T.Recorder(lambda:next(ticks));r.tick();outer=self.frame();child=self.frame(4)
        for f,e in ((outer,'call'),(child,'call'),(child,'return'),(outer,'return')):r.event(f,e,CANARY)
        r.ended=r.tick();v=r.snapshot(1,'RAISED')
        self.assertEqual('OBSERVED',v['observation']);self.assertEqual(8,v['totalMs'])
        self.assertEqual(dict(phase='GATE',exits=1,inclusiveMs=6,selfMs=3),v['stages'][0])
        self.assertEqual(dict(phase='AUTHORITY',exits=1,inclusiveMs=3,selfMs=3),v['stages'][4])
        self.assertNotIn(CANARY,json.dumps(v))
    def test_null_bool_nan_infinity_negative_and_huge_clocks_are_unobservable(self):
        for value in (None,True,False,float('nan'),float('inf'),-1,2**63,'1'):
            r=T.Recorder(lambda:value);r.tick();v=r.snapshot(1,'RAISED')
            self.assertEqual('CLOCK_UNOBSERVABLE',v['observation']);self.assertIsNone(v['totalMs'])
    def test_zero_valid_backwards_and_over900_seconds_are_unobservable(self):
        for last in (-1,T.MAX_NS+1):
            ticks=iter((0,last));r=T.Recorder(lambda:next(ticks));self.assertEqual(0,r.tick());r.tick()
            self.assertEqual('CLOCK_UNOBSERVABLE',r.status)
    def test_clock_exception_is_withheld_and_not_retried(self):
        with patch.object(T.time,'perf_counter_ns',side_effect=RuntimeError(CANARY)) as clock:
            r=T.Recorder(clock);r.tick();r.tick();self.assertEqual(1,clock.call_count)
        self.assertNotIn(CANARY,json.dumps(r.snapshot(1,'RAISED')))
    def test_unknown_frames_arguments_and_event_types_are_never_inspected(self):
        r=T.Recorder(lambda:0);r.tick()
        r.event(SimpleNamespace(f_code=(lambda:None).__code__),'call',CANARY)
        r.event(object(),'c_call',CANARY)
        self.assertEqual(0,r.events)
    def test_event_and_depth_limits_are_fixed_and_hide_partial_numbers(self):
        for bound in ('events','depth'):
            r=T.Recorder(lambda:0);r.tick()
            if bound=='events':
                frame=self.frame()
                for _ in range(T.MAX_EVENTS):r.event(frame,'call' if not r.stack else 'return',CANARY)
                r.event(frame,'call',CANARY)
            else:
                frames=[self.frame() for _ in range(T.MAX_DEPTH+1)]
                for frame in frames:r.event(frame,'call',CANARY)
            v=r.snapshot(1,'RAISED');self.assertEqual('EVENT_LIMIT' if bound=='events' else 'DEPTH_LIMIT',v['observation'])
            self.assertTrue(all(row['selfMs'] is None for row in v['stages']))
    def test_unbalanced_stack_and_observer_errors_are_not_success(self):
        r=T.Recorder(lambda:0);r.tick();r.event(self.frame(),'return',None)
        self.assertEqual('STACK_UNOBSERVABLE',r.status)
        r=T.Recorder(lambda:0);r.event(object(),'call',CANARY)
        self.assertEqual('OBSERVER_ERROR',r.status)
    def test_incomplete_stack_snapshot_is_unobservable(self):
        r=T.Recorder(lambda:0);r.tick();r.event(self.frame(),'call',None);r.ended=r.tick()
        self.assertEqual('STACK_UNOBSERVABLE',r.snapshot(1,'RAISED')['observation'])


class ObserverTests(unittest.TestCase):
    def new(self, session=None, **kwargs):
        session=session or T.K.SyntheticSession.__new__(T.K.SyntheticSession)
        observer=T.Observer(session,**kwargs)
        if observer.directory:
            def cleanup():
                p=observer.directory
                self.assertTrue(p.resolve().is_relative_to((T.ROOT/T.BASE).resolve()))
                if p.exists():shutil.rmtree(p)
            self.addCleanup(cleanup)
        return observer
    def actual(self):
        h=fixtures.SdkTests();h.setUp();self.addCleanup(h.doCleanups)
        return h,self.new(h.session,enabled=True)
    def test_disabled_missing_null_falsy_truthy_has_no_io_or_profile_hook(self):
        for value in (None,False,0,1,'true',{},[]):
            with patch.object(Path,'mkdir',side_effect=AssertionError('NO_IO')),patch.object(T.sys,'setprofile') as profile:
                o=self.new(enabled=value)
                with patch.object(T.K.SyntheticSession,'sdk',return_value=CANARY) as sdk:
                    self.assertEqual(CANARY,o.sdk(b'raw-canary'));sdk.assert_called_once_with(b'raw-canary')
                profile.assert_not_called();self.assertEqual([],o.report()['records'])
    def test_only_exact_synthetic_session_allowed_before_io(self):
        with patch.object(Path,'mkdir',side_effect=AssertionError('NO_IO')):
            for value in (None,{},object()):
                with self.assertRaisesRegex(ValueError,'^TIMING_SYNTHETIC_ONLY$'):T.Observer(value,enabled=True)
    def test_result_identity_and_raw_request_not_in_record(self):
        o=self.new(enabled=True);answer=object()
        with patch.object(T.K.SyntheticSession,'sdk',return_value=answer) as sdk:
            self.assertIs(answer,o.sdk(CANARY));sdk.assert_called_once_with(CANARY)
        self.assertIsNone(sys.getprofile());v=json.loads((o.directory/'01.json').read_text())
        self.assertEqual('RETURNED',v['outcome']);self.assertNotIn(CANARY,json.dumps(v))
    def test_original_exception_instance_is_reraised_and_persisted_in_finally(self):
        o=self.new(enabled=True);error=ValueError(CANARY)
        with patch.object(T.K.SyntheticSession,'sdk',side_effect=error):
            with self.assertRaises(ValueError) as caught:o.sdk(CANARY)
        self.assertIs(error,caught.exception);self.assertEqual('RAISED',o.report()['records'][0]['outcome'])
        self.assertNotIn(CANARY,(o.directory/'01.json').read_text());self.assertIsNone(sys.getprofile())
    def test_baseexception_is_preserved_and_snapshot_written(self):
        o=self.new(enabled=True);error=KeyboardInterrupt(CANARY)
        with patch.object(T.K.SyntheticSession,'sdk',side_effect=error):
            with self.assertRaises(KeyboardInterrupt) as caught:o.sdk(b'{}')
        self.assertIs(error,caught.exception);self.assertTrue((o.directory/'01.json').is_file())
    def test_save_failure_does_not_replace_success_or_exception_and_never_retries(self):
        for error in (None,ValueError(CANARY)):
            o=self.new(enabled=True)
            with patch.object(T.os,'fsync',side_effect=OSError(CANARY)) as sync,patch.object(T.K.SyntheticSession,'sdk',side_effect=error,return_value='ok'):
                if error:
                    with self.assertRaises(ValueError) as caught:o.sdk(b'{}')
                    self.assertIs(error,caught.exception)
                else:self.assertEqual('ok',o.sdk(b'{}'))
                self.assertEqual('FAILED',o.persistence)
                if error:
                    with self.assertRaises(ValueError):o.sdk(b'{}')
                else:o.sdk(b'{}')
                self.assertEqual(1,sync.call_count)
            self.assertTrue((o.directory/'01.json').exists());self.assertFalse((o.directory/'02.json').exists())
    def test_existing_profile_is_not_replaced(self):
        o=self.new(enabled=True);previous=lambda *args:None
        sys.setprofile(previous)
        try:
            with patch.object(T.K.SyntheticSession,'sdk',return_value='ok'):self.assertEqual('ok',o.sdk(b'{}'))
            self.assertIs(previous,sys.getprofile());self.assertEqual('PROFILE_UNAVAILABLE',o.records[0]['observation'])
        finally:sys.setprofile(None)
    def test_profile_setup_failure_does_not_prevent_sdk(self):
        o=self.new(enabled=True)
        with patch.object(T.sys.monitoring,'use_tool_id',side_effect=RuntimeError(CANARY)),patch.object(T.K.SyntheticSession,'sdk',return_value=7):
            self.assertEqual(7,o.sdk(b'{}'))
        self.assertEqual('PROFILE_UNAVAILABLE',o.records[0]['observation'])
    def test_changed_profile_is_left_intact_and_observation_unavailable(self):
        o=self.new(enabled=True);foreign=lambda *args:None
        def change(raw):sys.setprofile(foreign);return 'ok'
        try:
            with patch.object(T.K.SyntheticSession,'sdk',side_effect=change):self.assertEqual('ok',o.sdk(b'{}'))
            self.assertIs(foreign,sys.getprofile());self.assertEqual('PROFILE_CHANGED',o.records[0]['observation'])
        finally:sys.setprofile(None)
    def test_existing_partial_file_is_not_overwritten_or_repaired(self):
        o=self.new(enabled=True);p=o.directory/'01.json';p.write_bytes(b'partial')
        with patch.object(T.K.SyntheticSession,'sdk',return_value='ok'):
            self.assertEqual('ok',o.sdk(b'{}'));self.assertEqual('ok',o.sdk(b'{}'))
        self.assertEqual(b'partial',p.read_bytes());self.assertEqual('FAILED',o.persistence)
        self.assertFalse((o.directory/'02.json').exists())
    def test_busy_observer_still_delegates_without_changing_original_result(self):
        o=self.new(enabled=True);o.lock.acquire()
        try:
            with patch.object(T.K.SyntheticSession,'sdk',return_value='ok') as sdk:
                self.assertEqual('ok',o.sdk(b'{}'));sdk.assert_called_once()
            self.assertEqual([],o.records)
        finally:o.lock.release()
    def test_folder_failure_is_nonfatal_and_does_not_retry(self):
        with patch.object(Path,'mkdir',side_effect=OSError(CANARY)) as mkdir:o=self.new(enabled=True)
        with patch.object(T.K.SyntheticSession,'sdk',return_value='ok'):self.assertEqual('ok',o.sdk(b'{}'))
        self.assertEqual('FAILED',o.persistence);self.assertEqual(1,mkdir.call_count)
    def test_sixteen_record_bound_still_delegates_original_sdk_once_each(self):
        o=self.new(enabled=True)
        with patch.object(T.K.SyntheticSession,'sdk',return_value='ok') as sdk:
            for _ in range(18):self.assertEqual('ok',o.sdk(b'{}'))
        self.assertEqual(18,sdk.call_count);self.assertEqual(16,len(o.records));self.assertEqual(16,len(list(o.directory.glob('*.json'))))
    def test_unknown_path_and_reparse_are_rejected(self):
        o=self.new(enabled=True)
        with self.assertRaises(ValueError):T._path(o.directory,'../canary')
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaises(ValueError):T._path(o.directory,'01.json')
    def test_report_is_detached_and_does_not_contain_request_or_response(self):
        o=self.new(enabled=True)
        with patch.object(T.K.SyntheticSession,'sdk',return_value=CANARY):o.sdk(CANARY)
        report=o.report();report['records'].clear();self.assertEqual(1,len(o.records))
        self.assertNotIn(CANARY,json.dumps(o.report()))
    def test_actual_gate_exhaustion_persists_failure_with_original_exception_and_no_dispatch(self):
        h,o=self.actual();s=h.begin(0);original=h.driver.consumer._validate
        def slow(hello):value=original(hello);h.turn[0]=20;return value
        with patch.object(h.driver.consumer,'_validate',side_effect=slow):
            with self.assertRaisesRegex(T.K.Stopped,'^V9_SDK_AUTHORIZATION_REJECTED_NO_RESUME$'):o.sdk(fixtures.request(s))
        v=json.loads((o.directory/'01.json').read_text());self.assertEqual('RAISED',v['outcome']);self.assertEqual('OBSERVED',v['observation'])
        self.assertGreaterEqual(v['stages'][0]['exits'],1);self.assertEqual('0',str(h.lease.reserved))
        self.assertFalse(any(r['stage']=='DISPATCHED' for r in h.rows()))
    def test_actual_wire_rejection_is_unchanged_and_gate_was_not_observed(self):
        h,o=self.actual();s=h.begin(0);request=json.loads(fixtures.request(s));request['store']=True
        with self.assertRaises(T.K.O.B.P.PreparationError):o.sdk(json.dumps(request).encode())
        self.assertEqual(0,o.records[0]['stages'][0]['exits']);self.assertEqual('0',str(h.lease.reserved))
    def test_actual_incomplete_keeps_frozen_usage_diagnostic_order(self):
        h,o=self.actual();h.transport.source.usage_fault='INCOMPLETE';s=h.begin(0)
        with self.assertRaises(T.K.O.B.P.PreparationError):o.sdk(fixtures.request(s))
        self.assertEqual(['SAFE_TRANSPORT_DIAGNOSTIC',T.K.O.EVENT,'REMOTE_OUTCOME_UNKNOWN'],[r['stage'] for r in h.rows()[-3:]])
        self.assertEqual('RAISED',o.records[0]['outcome']);self.assertEqual('0.02',str(h.lease.reserved))
    def test_default_cli_has_no_file_or_profile_activity(self):
        output=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),patch.object(T.sys,'setprofile') as hook,redirect_stdout(output):
            self.assertEqual(0,T.main());hook.assert_not_called()
        self.assertIn('V9_TIMING_DISABLED',output.getvalue())
    def test_monitoring_tool_and_local_events_are_released(self):
        h,o=self.actual();s=h.begin(0);o.sdk(fixtures.request(s))
        self.assertIsNone(sys.monitoring.get_tool(T.TOOL_ID))
        self.assertEqual(0,sys.monitoring.get_events(T.TOOL_ID))
        self.assertTrue(all(sys.monitoring.get_local_events(T.TOOL_ID,f.__code__)==0 for f in T.FUNCTIONS))
    def test_monitoring_tool_conflict_is_not_overwritten(self):
        o=self.new(enabled=True);sys.monitoring.use_tool_id(T.TOOL_ID,'synthetic-other-tool')
        try:
            with patch.object(T.K.SyntheticSession,'sdk',return_value=7):self.assertEqual(7,o.sdk(b'{}'))
            self.assertEqual('synthetic-other-tool',sys.monitoring.get_tool(T.TOOL_ID))
            self.assertEqual('PROFILE_UNAVAILABLE',o.records[0]['observation'])
        finally:sys.monitoring.clear_tool_id(T.TOOL_ID);sys.monitoring.free_tool_id(T.TOOL_ID)


if __name__=='__main__':unittest.main()
