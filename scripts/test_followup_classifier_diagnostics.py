"""Pure synthetic guards/recording; no provider, account, database or canonical paid writes."""
from copy import deepcopy
from dataclasses import replace
import contextlib
import io
import json
import threading
import unittest
from unittest.mock import patch
import followup_classifier_diagnostics as x


def envelope(op):
    body = json.dumps(dict(composition=dict(requests=[op], comparison=False, splitAfter=None), constraints=[]))
    return x.frozen.B.decode(x.frozen.D.envelope(body))


class DiagnosticsBase(unittest.TestCase):
    def setUp(self):
        self.scenario = next(s for s in x.frozen.scenarios() if s['id'] == 'A4')
        self.op = dict(route='DETAIL', media='ANY', title=None, contentId=None, releaseYear=None,
                       referenceTurn=1, referencePosition=1)
        self.loc = x.frozen.ServerLocator(16, 31, 162, 2, (('TMDB_EXTERNAL', 'TV', 261145),))
        self.args = (self.scenario, self.loc, 16, 31, self.loc)

    def report(self, op): return x.diagnose(envelope(op), *self.args)


class DiagnosticsTests(DiagnosticsBase):
    def test_null_string_and_four_object_shapes_are_distinguished_without_changing_rejection(self):
        missing = dict(self.op); missing.pop('media')
        cases = [(None, 'NULL', 'NOT_OBJECT', None, None), ('private-canary', 'STRING', 'NOT_OBJECT', None, None),
                 ({'route': 'UNSUPPORTED'}, 'OBJECT', 'UNSUPPORTED', 6, 0),
                 ({'route': 'CLARIFY', 'reason': None, 'source': None}, 'OBJECT', 'CLARIFY', 6, 2),
                 (missing, 'OBJECT', 'DETAIL', 1, 0), (dict(self.op, canary='private-canary'), 'OBJECT', 'DETAIL', 0, 1)]
        for op, typ, route, missing, extra in cases:
            with self.subTest(type=typ, route=route):
                r = self.report(op)
                self.assertEqual(('REJECTED', 'OPERATION_FIELDS', 'operation'), (r['decision'], r['reason'], r['field']))
                self.assertEqual((typ, route, missing, extra), (r['operationType'], r['operationRoute'], r['missingDetailFields'], r['extraDetailFields']))
                self.assertNotIn('private-canary', json.dumps(r))

    def test_position_zero_and_one_remain_accepted_and_inputs_unchanged(self):
        for pos in (0, 1):
            response = envelope(dict(self.op, referencePosition=pos)); before = deepcopy(response)
            self.assertEqual('ACCEPTED', x.diagnose(response, *self.args)['decision'])
            self.assertEqual(before, response)

    def test_full_decision_first_reason_field_matrix_matches_frozen(self):
        ops = [None, 'private-canary', [], True, 1, 1.5, {}, {'route': 'UNSUPPORTED'},
               {'route': 'CLARIFY', 'reason': None, 'source': None}, self.op]
        for field, values in {'route': ['RATIONALE', 'private-canary', None], 'media': ['TV', False],
                              'title': ['private-canary'], 'contentId': [352], 'releaseYear': [2023],
                              'referenceTurn': [2, True, 1.0, None], 'referencePosition': [0, 2, True, None]}.items():
            ops.extend(dict(self.op, **{field: value}) for value in values)
        locators = [self.loc, None, {}, replace(self.loc, owner=17), replace(self.loc, room=32),
                    replace(self.loc, assistant_id=160), replace(self.loc, ordinal=1),
                    replace(self.loc, identities=()), replace(self.loc, identities=self.loc.identities * 2),
                    replace(self.loc, identities=(('TMDB_EXTERNAL', 'MOVIE', 261145),)),
                    replace(self.loc, identities=(('TMDB_EXTERNAL', 'TV', 1),))]
        for op in ops:
            for loc in locators:
                response = envelope(op); before = deepcopy(response)
                try:
                    x.frozen.classifier(response, self.scenario, loc, 16, 31, self.loc)
                    expected = ('ACCEPTED', 'PASS', 'none')
                except x.frozen.ContractError as error:
                    expected = ('REJECTED', error.report['reason'], error.report['field'])
                r = x.diagnose(response, self.scenario, loc, 16, 31, self.loc)
                self.assertEqual(expected, (r['decision'], r['reason'], r['field']))
                self.assertEqual(before, response); self.assertNotIn('private-canary', json.dumps(r))

    def test_unknown_missing_and_null_route_project_only_fixed_enums(self):
        for op, expected in (({}, 'MISSING'), ({'route': None}, 'NULL'), ({'route': 'private-canary'}, 'UNKNOWN'),
                             ({'route': ['private-canary']}, 'UNKNOWN')):
            self.assertEqual(expected, self.report(op)['operationRoute'])
        r = self.report(dict(self.op, **{f'private-canary-{i}': 'private-canary' for i in range(20)}))
        self.assertEqual(8, r['extraDetailFields']); self.assertLess(len(json.dumps(r)), 500)
        self.assertNotIn('private-canary', json.dumps(r))

    def test_all_known_routes_are_fixed_and_schema_enum_matches_java_source(self):
        for route in x.ROUTES: self.assertEqual(route, self.report({'route': route})['operationRoute'])
        text = (x.frozen.ROOT/'src/main/java/com/example/recommend/chat/client/ChatIntent.java').read_text(encoding='utf-8')
        enums = text.split('public enum Route {', 1)[1].split('}', 1)[0]
        self.assertEqual(x.ROUTES, {value.strip() for value in enums.split(',')})

    def test_malformed_envelopes_duplicate_refusal_and_first_error_remain_authoritative(self):
        values = [None, [], {}, {'output': None}, {'output': [None]}, {'output': [{'type': 'private-canary'}]},
                  {'output': [{'type': 'message', 'content': [{'type': 'refusal', 'text': 'private-canary'}]}]},
                  x.frozen.B.decode(x.frozen.D.envelope('{"constraints":[],"constraints":[]}')),
                  x.frozen.B.decode(x.frozen.D.envelope('private-canary')),
                  x.frozen.B.decode(x.frozen.D.envelope('x'*32001))]
        for value in values:
            with self.assertRaises(x.frozen.ContractError) as e: x.frozen.classifier(value, *self.args)
            r = x.diagnose(value, *self.args)
            self.assertEqual((e.exception.report['reason'], e.exception.report['field']), (r['reason'], r['field']))
            self.assertEqual('UNAVAILABLE', r['operationObservation']); self.assertNotIn('private-canary', json.dumps(r))

    def test_observation_limits_never_turn_a_frozen_pass_into_rejection(self):
        response = envelope(self.op)
        response['output'] = [{'type': 'reasoning'}] * 65 + response['output']
        x.frozen.classifier(response, *self.args)
        r = x.diagnose(response, *self.args)
        self.assertEqual('ACCEPTED', r['decision']); self.assertEqual('UNAVAILABLE', r['operationObservation'])

    def test_projection_failure_does_not_replace_original_rejection_or_leak_exception(self):
        with patch.object(x, '_operation', side_effect=ValueError('private-canary')):
            r = self.report({'route': 'UNSUPPORTED'})
        self.assertEqual('OPERATION_FIELDS', r['reason']); self.assertEqual('UNAVAILABLE', r['operationObservation'])
        self.assertNotIn('private-canary', json.dumps(r))

    def test_all_fixed_scenarios_keep_authoritative_result(self):
        for s in x.frozen.scenarios():
            response = x.frozen.B.decode(x.frozen.D.envelope(x.frozen.D.fake_classification(s)))
            loc = replace(self.loc, identities=(x.frozen.identity(s),))
            try:
                x.frozen.classifier(response, s, loc, 16, 31, loc); expected = 'ACCEPTED'
            except x.frozen.ContractError: expected = 'REJECTED'
            self.assertEqual(expected, x.diagnose(response, s, loc, 16, 31, loc)['decision'])

    def test_attested_but_wrong_owner_room_identity_or_multi_slot_is_still_rejected(self):
        bad = [replace(self.loc, owner=17), replace(self.loc, room=32), replace(self.loc, assistant_id=0),
               replace(self.loc, ordinal=0), replace(self.loc, identities=()),
               replace(self.loc, identities=self.loc.identities * 2),
               replace(self.loc, identities=(('TMDB_EXTERNAL', 'MOVIE', 261145),)),
               replace(self.loc, identities=(('TMDB_EXTERNAL', 'TV', 999),))]
        for locator in bad:
            r = x.diagnose(envelope(self.op), self.scenario, locator, 16, 31, locator)
            self.assertEqual(('REJECTED', 'SERVER_LOCATOR'), (r['decision'], r['reason']))

    def test_explicit_first_ott_reference_keeps_position_one_requirement(self):
        scenario = next(s for s in x.frozen.scenarios() if s['id'] == 'A2')
        for position, decision in ((0, 'REJECTED'), (1, 'ACCEPTED')):
            r = x.diagnose(envelope(dict(self.op, referencePosition=position)), scenario, self.loc, 16, 31, self.loc)
            self.assertEqual(decision, r['decision'])

    def test_diagnostics_and_recording_need_no_network_child_process_or_environment_lookup(self):
        with patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')), \
             patch('subprocess.run', side_effect=AssertionError('CHILD_PROCESS_FORBIDDEN')), \
             patch('os.getenv', side_effect=AssertionError('ENV_LOOKUP_FORBIDDEN')):
            r = self.report({'route': 'UNSUPPORTED'})
            recorder = x.OfflineRecorder(enabled=True)
            with self.assertRaises(x.frozen.ContractError): recorder.classify(envelope({'route': 'UNSUPPORTED'}), *self.args)
            self.assertEqual(r, recorder.events[0])


class RecorderTests(DiagnosticsBase):
    def test_disabled_default_and_cli_cannot_start_any_classification(self):
        with patch.object(x.frozen, 'classifier') as guard:
            with self.assertRaises(x.OfflineClosedError): x.OfflineRecorder().classify(envelope(self.op), *self.args)
            guard.assert_not_called()
        out = io.StringIO()
        with contextlib.redirect_stdout(out): self.assertEqual(0, x.main([]))
        self.assertEqual('OFFLINE_DIAGNOSTICS_DISABLED', json.loads(out.getvalue())['status'])
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e: x.main(['--live'])
        self.assertEqual(2, e.exception.code)

    def test_rejection_records_once_rethrows_same_error_then_blocks_further_calls(self):
        recorder = x.OfflineRecorder(enabled=True)
        error = x.frozen.ContractError('OPERATION_FIELDS', 'operation')
        with patch.object(x.frozen, 'classifier', side_effect=error) as guard:
            with self.assertRaises(x.frozen.ContractError) as e: recorder.classify(envelope({'route': 'UNSUPPORTED'}), *self.args)
            self.assertIs(error, e.exception); self.assertEqual(1, len(recorder.events))
            with self.assertRaises(x.OfflineClosedError): recorder.classify(envelope(self.op), *self.args)
            self.assertEqual(1, guard.call_count)
        returned = recorder.events; returned[0]['reason'] = 'private-canary'
        self.assertEqual('OPERATION_FIELDS', recorder.events[0]['reason'])

    def test_pass_closes_invocation_without_diagnostic_and_allows_next_call(self):
        recorder = x.OfflineRecorder(enabled=True)
        for _ in range(2): self.assertIsNone(recorder.classify(envelope(self.op), *self.args))
        self.assertEqual((), recorder.events)

    def test_stop_during_late_worker_rejection_never_appends(self):
        recorder = x.OfflineRecorder(enabled=True); started = threading.Event(); release = threading.Event(); errors = []
        error = x.frozen.ContractError('OPERATION_FIELDS', 'operation')
        def slow(*args):
            started.set(); self.assertTrue(release.wait(3)); raise error
        def worker():
            try: recorder.classify(envelope({'route': 'UNSUPPORTED'}), *self.args)
            except x.frozen.ContractError as caught: errors.append(caught)
        with patch.object(x.frozen, 'classifier', side_effect=slow):
            t = threading.Thread(target=worker); t.start(); self.assertTrue(started.wait(3))
            recorder.stop(); before = recorder.events; release.set(); t.join(3)
        self.assertFalse(t.is_alive()); self.assertEqual([error], errors); self.assertEqual(before, recorder.events)

    def test_other_thread_duplicate_and_stale_publication_are_ignored(self):
        recorder = x.OfflineRecorder(enabled=True); token = recorder._begin(); result = []
        report = self.report({'route': 'UNSUPPORTED'})
        t = threading.Thread(target=lambda: result.append(recorder._finish(token, report))); t.start(); t.join(3)
        self.assertEqual([False], result); self.assertEqual((), recorder.events)
        self.assertTrue(recorder._finish(token, report)); self.assertFalse(recorder._finish(token, report))
        self.assertEqual(1, len(recorder.events))

    def test_busy_invocation_and_stop_deny_work_before_frozen_guard(self):
        recorder = x.OfflineRecorder(enabled=True); token = recorder._begin()
        with patch.object(x.frozen, 'classifier') as guard:
            with self.assertRaises(x.OfflineClosedError): recorder.classify(envelope(self.op), *self.args)
            recorder.stop()
            with self.assertRaises(x.OfflineClosedError): recorder.classify(envelope(self.op), *self.args)
            guard.assert_not_called()
        self.assertFalse(recorder._finish(token, self.report({'route': 'UNSUPPORTED'})))


if __name__ == '__main__': unittest.main()
