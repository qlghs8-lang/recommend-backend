"""Timing projection and frozen Session deadlines with synthetic costly guards."""
import contextlib
import io
import json
import math
import threading
import unittest
from unittest.mock import Mock, patch

import external_turn_timing_diagnostics as T
import test_external_research_usage_v6_activation as fixtures

CANARY = 'private-canary-clock-argument-result-exception-url'


class ProjectionTests(unittest.TestCase):
    def test_disabled_does_not_sample_or_inspect_result(self):
        result = object(); clock = Mock(side_effect=AssertionError(CANARY))
        call = Mock(return_value=result)
        self.assertIs(result, T.measure(CANARY, call, T.Observation(), clock=clock))
        call.assert_called_once_with(); clock.assert_not_called()
        self.assertIsNone(T.Observation().report())

    def test_exact_same_return_object_and_single_call_enabled(self):
        result = object(); call = Mock(return_value=result)
        obs = T.Observation(enabled=True)
        self.assertIs(result, T.measure('CONTEXT', call, obs, clock=Mock(side_effect=[1., 2.25])))
        call.assert_called_once_with()
        self.assertEqual(dict(stage='CONTEXT', timing='OBSERVED', elapsedMs=1250,
                              clipped=False, operation='RETURNED'), obs.report()['samples'][0])

    def test_exception_identity_is_preserved_without_message_projection(self):
        for error in (ValueError(CANARY), KeyboardInterrupt(CANARY), SystemExit(CANARY)):
            with self.subTest(error=type(error).__name__):
                obs = T.Observation(enabled=True); call = Mock(side_effect=error)
                try:T.measure('WIRE_VALIDATION', call, obs, clock=Mock(side_effect=[0., 1.]))
                except BaseException as caught:self.assertIs(error, caught)
                else:self.fail('EXCEPTION_SWALLOWED')
                call.assert_called_once_with()
                report = obs.report(); self.assertNotIn(CANARY, json.dumps(report))
                self.assertEqual('RAISED', report['samples'][0]['operation'])

    def test_bad_clock_values_do_not_replace_return_or_exception(self):
        cases = [(True, 1.), (0., False), (None, 1.), (float('nan'), 1.),
                 (0., float('inf')), (2., 1.), (-1e308, 1e308)]
        for values in cases:
            with self.subTest(values=values):
                obs = T.Observation(enabled=True)
                self.assertEqual(CANARY, T.measure('ARTIFACTS', lambda: CANARY, obs, clock=Mock(side_effect=values)))
                row = obs.report()['samples'][0]
                self.assertIsNone(row['elapsedMs']); self.assertEqual('UNOBSERVABLE', row['timing'])

    def test_clock_and_diagnostic_failures_never_replace_authority_exception(self):
        error = RuntimeError(CANARY)
        obs = T.Observation(enabled=True)
        with patch.object(obs, '_finish', side_effect=OSError(CANARY)):
            try:T.measure('CONTEXT', Mock(side_effect=error), obs, clock=Mock(side_effect=ValueError(CANARY)))
            except RuntimeError as caught:self.assertIs(error, caught)
            else:self.fail('EXCEPTION_REPLACED')
        self.assertNotIn(CANARY, json.dumps(obs.report()))

    def test_start_failure_does_not_prevent_the_operation(self):
        obs = T.Observation(enabled=True); call = Mock(return_value=17)
        with patch.object(obs, '_start', side_effect=RuntimeError(CANARY)):
            self.assertEqual(17, T.measure('CONTEXT', call, obs))
        call.assert_called_once_with()

    def test_bounded_samples_and_sealing_ignore_later_results(self):
        obs = T.Observation(enabled=True); clock = Mock(return_value=0.)
        call = Mock()
        for _ in range(T.MAX_SAMPLES + 2):T.measure('CONTEXT', call, obs, clock=clock)
        report = obs.report(); self.assertEqual(T.MAX_SAMPLES, len(report['samples']))
        self.assertTrue(report['overflow']); self.assertEqual(2*T.MAX_SAMPLES, clock.call_count)
        T.measure('TRANSPORT_WAIT', call, obs, clock=clock)
        self.assertEqual(report, obs.report()); self.assertEqual(T.MAX_SAMPLES+3, call.call_count)

    def test_unknown_stage_values_are_never_projected(self):
        obs = T.Observation(enabled=True); clock = Mock(side_effect=AssertionError(CANARY))
        for stage in (CANARY, None, {}, ['ARTIFACTS']):
            self.assertEqual(7, T.measure(stage, lambda: 7, obs, clock=clock))
        clock.assert_not_called(); report=obs.report()
        self.assertEqual([], report['samples']); self.assertTrue(report['invalidStageObserved'])
        self.assertNotIn(CANARY, json.dumps(report))

    def test_elapsed_saturates_without_granting_new_budget(self):
        obs=T.Observation(enabled=True)
        T.measure('TRANSPORT_WAIT', lambda: None, obs, clock=Mock(side_effect=[0., 900.]))
        report=obs.report(); row=report['samples'][0]
        self.assertEqual(20000, row['elapsedMs']); self.assertTrue(row['clipped'])
        self.assertFalse(report['deadlineAuthority'])

    def test_report_is_a_copy(self):
        obs=T.Observation(enabled=True);T.measure('CONTEXT', lambda: None, obs, clock=lambda: 0.)
        report=obs.report();report['samples'][0]['stage']=CANARY
        self.assertNotIn(CANARY,json.dumps(obs.report()))

    def test_sealed_pending_observation_does_not_accept_late_worker(self):
        obs=T.Observation(enabled=True);entered=threading.Event();release=threading.Event()
        def operation():entered.set();release.wait(2);return CANARY
        thread=threading.Thread(target=lambda:T.measure('TRANSPORT_WAIT',operation,obs,clock=lambda:0.))
        thread.start();self.assertTrue(entered.wait(2));before=obs.report();release.set();thread.join(2)
        self.assertFalse(thread.is_alive());self.assertEqual(before,obs.report())
        self.assertEqual('UNOBSERVED',before['samples'][0]['operation'])

    def test_invalid_enable_types_reject_without_echo(self):
        for flag in (1, 0, None, CANARY, [], {}):
            with self.assertRaises(ValueError) as caught:T.Observation(enabled=flag)
            self.assertNotIn(CANARY,str(caught.exception))


class GuardBudgetTests(unittest.TestCase):
    """Real frozen sdk/Lease/receive paths; only costs and HTTP are synthetic."""
    setUp = fixtures.GrantedSessionTests.setUp
    rows = fixtures.GrantedSessionTests.rows
    begin = fixtures.legacy_tests.FailureLifetimeTests.begin

    def sdk(self, guard_cost, *, transport_cost=0., reserve_cost=0., dispatch_cost=0., timeout=False):
        self.session.turn_clock=lambda:self.clock[0]
        self.transport._http.clock=lambda:self.clock[0]
        scenario=self.begin(0);original_guard=self.lease.guard;original_event=self.lease.event
        self.waits=[];self.trace=T.Observation(enabled=True);calls=[0]
        def guard(*args,**kwargs):
            stage='BEFORE_RESERVE_GUARD' if calls[0]==0 else 'BEFORE_SEND_GUARD';calls[0]+=1
            def run():
                original_guard(*args,**kwargs);self.clock[0]+=guard_cost
            return T.measure(stage,run,self.trace,clock=lambda:self.clock[0])
        def event(stage,values):
            original_event(stage,values)
            if stage=='RESERVED_BEFORE_DISPATCH':self.clock[0]+=reserve_cost
            if stage=='DISPATCHED':self.clock[0]+=dispatch_cost
        original_http=self.transport.request_observed
        def http(kind,path,body,wait,probe):
            self.waits.append(wait)
            if timeout:
                probe.observe('HEADERS');self.clock[0]+=wait+transport_cost
                raise TimeoutError(CANARY)
            self.clock[0]+=transport_cost
            return original_http(kind,path,body,wait,probe)
        with patch.object(self.lease,'guard',side_effect=guard),patch.object(self.lease,'event',side_effect=event),patch.object(self.transport,'request_observed',side_effect=http):
            return self.session.sdk(fixtures.request(scenario))

    def test_zero_cost_control_has_full_original_budget(self):
        self.sdk(0.)
        self.assertEqual([20.],self.waits);self.assertEqual('0.02',str(self.lease.reserved))
        self.assertEqual(1,sum(r['stage']=='RECEIVED' for r in self.rows()))

    def test_two_guard_costs_reduce_shared_budget_without_reset(self):
        self.sdk(7.75)
        self.assertEqual([4.5],self.waits)
        self.assertEqual([7750,7750],[r['elapsedMs'] for r in self.trace.report()['samples']])

    def test_first_guard_exhaustion_prevents_reservation_and_send(self):
        with self.assertRaises(fixtures.S.B.P.PreparationError):self.sdk(20.)
        self.assertEqual([],self.waits);self.assertEqual('0',str(self.lease.reserved))
        self.assertFalse(any(r['stage']=='DISPATCHED' for r in self.rows()))

    def test_second_guard_exhaustion_preserves_reservation_without_http(self):
        with self.assertRaises(fixtures.S.B.P.PreparationError):self.sdk(10.)
        self.assertEqual([],self.waits);self.assertEqual('0.02',str(self.lease.reserved))
        rows=self.rows();self.assertEqual(1,sum(r['stage']=='DISPATCHED' for r in rows))
        self.assertFalse(any(r['stage']=='SAFE_TRANSPORT_DIAGNOSTIC' for r in rows))

    def test_both_fsync_costs_are_in_the_same_budget(self):
        self.sdk(2.,reserve_cost=1.,dispatch_cost=3.)
        self.assertEqual([12.],self.waits)

    def test_dispatch_fsync_and_guards_can_exhaust_before_http(self):
        with self.assertRaises(fixtures.S.B.P.PreparationError):self.sdk(7.5,dispatch_cost=5.)
        self.assertEqual([],self.waits);self.assertEqual('0.02',str(self.lease.reserved))

    def test_measured_residual_shape_reproduces_timeout_without_usage(self):
        with self.assertRaises(fixtures.S.B.P.PreparationError):
            self.sdk(7.7575,transport_cost=.007,timeout=True)
        self.assertEqual(1,len(self.waits));self.assertAlmostEqual(4.485,self.waits[0])
        rows=self.rows();diag=next(r for r in rows if r['stage']=='SAFE_TRANSPORT_DIAGNOSTIC')
        self.assertEqual(('TIMEOUT','HEADERS',None),(diag['error'],diag['phase'],diag['httpStatus']))
        self.assertEqual('REMOTE_OUTCOME_UNKNOWN',rows[-1]['stage'])
        self.assertFalse(any(r['stage'] in ('RECEIVED',fixtures.S.EVENT) for r in rows))
        self.assertNotIn(CANARY,json.dumps(rows));self.assertEqual('0.02',str(self.lease.reserved))


if __name__=='__main__':unittest.main()
