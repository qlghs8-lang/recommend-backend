"""Synthetic JSON and frozen predicates only: no Session, paid claim or service reads."""
from copy import deepcopy
import contextlib
import io
import json
import runpy
import threading
import unittest
from unittest.mock import patch

import external_usage_contract_diagnostics as d

CANARY = 'PRIVATE-QUESTION-URL-KEY-EXCEPTION-CANARY-' + 'x' * 10000
MISSING = object()


def base(**updates):
    value = dict(status='completed', error=None, incomplete_details=None,
                 usage=dict(input_tokens=5307, output_tokens=544, total_tokens=5851),
                 tool_usage=dict(web_search=dict(num_requests=0)),
                 output=[dict(type='message', content=[dict(type='output_text', text=CANARY)])])
    value.update(updates)
    return value


def legacy(value, kind, request):
    result = d.frozen.usage(value, kind)
    d.frozen.require(result['outputTokens'] <= request['max_output_tokens'], 'REQUEST_OUTPUT_LIMIT')
    return result


def outcome(call):
    try: return ('RETURNED', call())
    except Exception as error: return ('RAISED', type(error), error.args)


class DiagnosticTests(unittest.TestCase):
    def check(self, value, *, kind='CLASSIFY', maximum=544, condition=None,
              reason=None, decision='REJECTED', origin='UNSPECIFIED'):
        before = deepcopy(value)
        request = dict(max_output_tokens=maximum)
        expected = outcome(lambda: legacy(value, kind, request))
        observation = d.Observation(enabled=True)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            actual = outcome(lambda: d.validate(value, kind, request, observation=observation,
                                               request_origin=origin))
        self.assertEqual(expected, actual)
        self.assertEqual(before, value)
        self.assertEqual(dict(max_output_tokens=maximum), request)
        self.assertEqual('', out.getvalue())
        report = observation.report
        if expected[0] == 'RETURNED': self.assertIsNone(report)
        else:
            self.assertIsNotNone(report)
            self.assertEqual(decision, report['decision'])
            self.assertEqual('REJECTED', report['authorityDecision'])
            if condition: self.assertEqual(condition, report['condition'])
            if reason: self.assertEqual(reason, report['legacyReason'])
            wire = json.dumps(report, sort_keys=True)
            self.assertNotIn('PRIVATE-', wire)
            self.assertLess(len(wire), 2600)
        return report

    def test_original_21_counterexamples(self):
        missing_status = base(); del missing_status['status']
        missing_output = base(); del missing_output['output']
        missing_usage = base(); del missing_usage['usage']
        cases = [
            (base(), 544, None, None), (base(), 800, None, None),
            (base(status='incomplete', incomplete_details=dict(reason='max_output_tokens')), 544, 'STATUS', 'INCOMPLETE_RESPONSE'),
            (base(status='incomplete', incomplete_details=dict(reason='content_filter')), 544, 'STATUS', 'INCOMPLETE_RESPONSE'),
            (base(status='failed', error=dict(message=CANARY)), 544, 'STATUS', 'INCOMPLETE_RESPONSE'),
            (base(error=dict(message=CANARY)), 544, 'ERROR_TRUTHY', 'INCOMPLETE_RESPONSE'),
            (base(incomplete_details=dict(reason=CANARY)), 544, 'INCOMPLETE_TRUTHY', 'INCOMPLETE_RESPONSE'),
            (missing_status, 544, 'STATUS', 'INCOMPLETE_RESPONSE'),
            (base(status=True), 544, 'STATUS', 'INCOMPLETE_RESPONSE'),
            (base(output=[dict(type='web_search_call')]), 544, 'UNEXPECTED_WEB', 'UNEXPECTED_TOOL_OUTPUT'),
            (missing_output, 544, 'OUTPUT_MISSING', 'KEY_ERROR'),
            (base(output=None), 544, 'OUTPUT_ITERATION', 'TYPE_ERROR'),
            (base(output=[None]), 544, 'OUTPUT_ITEM_GET', 'ATTRIBUTE_ERROR'),
            (base(output=CANARY), 544, 'OUTPUT_ITEM_GET', 'ATTRIBUTE_ERROR'),
            (base(), 543, 'OUTPUT_ABOVE_MAXIMUM', 'REQUEST_OUTPUT_LIMIT'),
            (base(usage=dict(input_tokens=True, output_tokens=544, total_tokens=5851)), 544, 'INPUT_TOKENS', 'USAGE_UNKNOWN'),
            (missing_usage, 544, 'USAGE_MISSING', 'KEY_ERROR'),
            (base(usage=None), 544, 'USAGE_GET', 'ATTRIBUTE_ERROR'),
            (base(usage=dict(input_tokens=5307, output_tokens=-1, total_tokens=5306)), 544, 'OUTPUT_TOKENS', 'USAGE_UNKNOWN'),
            (base(error={}, incomplete_details={}), 544, None, None),
            # Sum consistency belongs to downstream Lease, never this diagnostic.
            (base(usage=dict(input_tokens=5307, output_tokens=544, total_tokens=5850)), 544, None, None),
        ]
        self.assertEqual(21, len(cases))
        for index, (value, maximum, condition, reason) in enumerate(cases):
            with self.subTest(index=index):
                self.check(value, maximum=maximum, condition=condition, reason=reason)

    def test_missing_null_falsy_truthy_shapes_preserve_python_semantics(self):
        for field, condition in (('error', 'ERROR_TRUTHY'), ('incomplete_details', 'INCOMPLETE_TRUTHY')):
            for value, state, kind in ((MISSING, 'MISSING', 'MISSING'), (None, 'NULL', 'NULL'),
                    ({}, 'FALSY', 'OBJECT'), ([], 'FALSY', 'ARRAY'), (False, 'FALSY', 'BOOL'),
                    (0, 'FALSY', 'INTEGER'), (0.0, 'FALSY', 'NUMBER'), ('', 'FALSY', 'STRING'),
                    ({'private': CANARY}, 'TRUTHY', 'OBJECT'), ([CANARY], 'TRUTHY', 'ARRAY'),
                    (True, 'TRUTHY', 'BOOL'), (1, 'TRUTHY', 'INTEGER'), (1.5, 'TRUTHY', 'NUMBER'),
                    (CANARY, 'TRUTHY', 'STRING')):
                with self.subTest(field=field, state=state, kind=kind):
                    payload = base()
                    if value is MISSING: del payload[field]
                    else: payload[field] = value
                    if state == 'TRUTHY': self.check(payload, condition=condition)
                    else: self.check(payload)
                    # Force an earlier rejection to observe shape even for otherwise accepted falsy inputs.
                    payload['status'] = 'failed'
                    report = self.check(payload, condition='STATUS')
                    self.assertEqual(dict(state=state, type=kind), report['fields'][
                        'incomplete' if field == 'incomplete_details' else 'error'])

    def test_status_and_incomplete_reason_only_fixed_enums(self):
        for value, expected in ((MISSING, 'MISSING'), (None, 'NULL'), (True, 'TYPE_MISMATCH'),
                                ([], 'TYPE_MISMATCH'), (CANARY, 'OTHER'),
                                ('incomplete', 'INCOMPLETE'), ('failed', 'FAILED')):
            payload = base(status=value)
            if value is MISSING: del payload['status']
            self.assertEqual(expected, self.check(payload)['fields']['status'])
        for value, expected in ((MISSING, 'MISSING'), (None, 'NULL'), (False, 'TYPE_MISMATCH'),
                                (CANARY, 'OTHER'), ('max_output_tokens', 'MAX_OUTPUT_TOKENS'),
                                ('content_filter', 'CONTENT_FILTER')):
            detail = {} if value is MISSING else dict(reason=value, **{CANARY: CANARY})
            report = self.check(base(status='incomplete', incomplete_details=detail))
            self.assertEqual(expected, report['fields']['incompleteReason'])

    def test_token_mask_bounded_values_and_no_coercion_or_added_validation(self):
        for index, name in enumerate(d._TOKENS):
            for value, state in ((MISSING, 'MISSING'), (None, 'NULL'), (False, 'BOOL'),
                                 (-1, 'NEGATIVE'), (CANARY, 'TYPE_MISMATCH'), (1.0, 'TYPE_MISMATCH'),
                                 (2_000_000_001, 'ABOVE_BOUND'), (0, 'VALID'), (2_000_000_000, 'VALID')):
                payload = base(status='failed')
                if value is MISSING: del payload['usage'][name]
                else: payload['usage'][name] = value
                report = self.check(payload)
                token = report['fields']['tokens'][name]
                self.assertEqual(state, token['state'])
                self.assertEqual(state == 'VALID', 'value' in token)
                expected_mask = 7 if state == 'VALID' else 7 ^ (1 << index)
                self.assertEqual(expected_mask, report['fields']['validTokenMask'])
        # Observer integer caps do not become a new frozen acceptance policy.
        self.check(base(usage=dict(input_tokens=2_000_000_001, output_tokens=1, total_tokens=0)))

    def test_first_failure_order_including_list_comprehension_before_tool_predicate(self):
        payload = base(status='failed', error=True, incomplete_details=True, usage={}, output=None)
        self.check(payload, maximum=16, condition='STATUS')
        payload['status'] = 'completed'; self.check(payload, condition='ERROR_TRUTHY')
        payload['error'] = False; self.check(payload, condition='INCOMPLETE_TRUTHY')
        payload['incomplete_details'] = {}; self.check(payload, condition='INPUT_TOKENS')
        payload['usage'] = dict(input_tokens=1); self.check(payload, condition='OUTPUT_TOKENS')
        payload['usage']['output_tokens'] = 544; self.check(payload, condition='TOTAL_TOKENS')
        payload['usage']['total_tokens'] = 545; self.check(payload, condition='OUTPUT_ITERATION')
        payload['output'] = [dict(type='web_search_call'), None]
        self.check(payload, maximum=16, condition='OUTPUT_ITEM_GET')
        payload['output'].pop(); self.check(payload, maximum=16, condition='UNEXPECTED_WEB')
        payload['output'] = []; self.check(payload, maximum=16, condition='OUTPUT_ABOVE_MAXIMUM')

    def test_malformed_output_observation_and_authoritative_exceptions(self):
        for value, shape in ((MISSING, 'MISSING'), (None, 'NULL'), ('bad', 'TYPE_MISMATCH'),
                             (True, 'TYPE_MISMATCH'), (3, 'TYPE_MISMATCH'), ([None], 'LIST'),
                             ([CANARY], 'LIST')):
            payload = base(output=value)
            if value is MISSING: del payload['output']
            self.assertEqual(shape, self.check(payload)['fields']['output']['shape'])
        # Odd but accepted frozen inputs must remain accepted.
        for value in ('', {}, []): self.check(base(output=value))
        report = self.check(base(output={CANARY: CANARY}), decision='UNAVAILABLE')
        self.assertEqual('ATTRIBUTE_ERROR', report['exceptionType'])

    def test_output_32_boundary_overflow_and_web_count_saturation(self):
        web = dict(type='web_search_call', status='completed', action=dict(type='search', query=CANARY))
        for count in (0, 1, 2, 32, 33, 1000):
            payload = base(output=[deepcopy(web) for _ in range(count)])
            report = self.check(payload, decision='UNAVAILABLE' if count > 32 else 'REJECTED')
            if count == 0: continue
            observed = report['fields']['output']
            self.assertEqual(min(count, 32), observed['inspectedItems'])
            self.assertEqual(min(count, 2), observed['webSearchCountSaturated'])
            self.assertEqual(min(count, 2), len(observed['webSearch']))
            self.assertEqual(count > 32, observed['truncated'])
            if count > 32: self.assertEqual('OUTPUT_LIMIT', report['unavailableReason'])
        self.check(base(output=[dict(type='message')] * 1000))
        # A malformed suffix defeats the earlier tool failure in frozen code.
        payload = base(output=[deepcopy(web)] * 32 + [None])
        report = self.check(payload, decision='UNAVAILABLE')
        self.assertEqual('ATTRIBUTE_ERROR', report['exceptionType'])
        # Frozen may visit the suffix; the observer must never visit it or rescan output.
        class Suffix(dict):
            reads = 0
            def get(self, *args):
                self.reads += 1
                raise RuntimeError(CANARY)
        suffix = Suffix()
        observation = d.Observation(enabled=True)
        with patch.object(d, '_output', wraps=d._output) as scan:
            with self.assertRaises(RuntimeError):
                d.validate(base(output=[web] * 32 + [suffix]), 'CLASSIFY',
                           {'max_output_tokens': 544}, observation=observation)
            scan.assert_called_once()
        self.assertEqual(1, suffix.reads)
        self.assertEqual(32, observation.report['fields']['output']['inspectedItems'])

    def test_web_first_conditions_action_access_and_safe_enums(self):
        web = dict(type='web_search_call', status='completed', action=dict(type='search', query=CANARY))
        payload = base(output=[web], tool_usage=dict(web_search=dict(num_requests=1)))
        self.check(payload, kind='WEB')
        for tools, condition, reason in ((None, 'TOOL_USAGE_GET', 'ATTRIBUTE_ERROR'),
                ({'web_search': None}, 'WEB_SEARCH_GET', 'ATTRIBUTE_ERROR'),
                ({}, 'BILLING_TYPE', 'WEB_CONTRACT_OR_BILLING'),
                ({'web_search': {'num_requests': True}}, 'BILLING_TYPE', 'WEB_CONTRACT_OR_BILLING'),
                ({'web_search': {'num_requests': 0}}, 'BILLING_COUNT', 'WEB_CONTRACT_OR_BILLING')):
            self.check(dict(payload, tool_usage=tools), kind='WEB', condition=condition, reason=reason)
        self.check(dict(payload, output=[]), kind='WEB', condition='WEB_OUTPUT_COUNT')
        self.check(dict(payload, output=[web, web]), kind='WEB', condition='WEB_OUTPUT_COUNT')
        for status in (None, False, CANARY):
            self.check(dict(payload, output=[dict(web, status=status)]), kind='WEB', condition='WEB_STATUS')
        for action, condition in ((None, 'ACTION_GET'), ({}, 'ACTION_TYPE'),
                                   ({'type': 'open_page'}, 'ACTION_TYPE'), ({'type': CANARY}, 'ACTION_TYPE')):
            self.check(dict(payload, output=[dict(web, action=action)]), kind='WEB', condition=condition)
        report = self.check(dict(payload, output=[dict(web, action={'type': 'find_in_page'})]),
                            kind='WEB', condition='ACTION_TYPE')
        self.assertEqual('FIND_IN_PAGE', report['fields']['output']['webSearch'][0]['action'])

    def test_request_range_relation_and_provenance_never_infer_wire(self):
        for maximum in (16, 544, 800):
            for output, relation in ((maximum - 1, 'BELOW'), (maximum, 'AT'), (maximum + 1, 'ABOVE')):
                for origin in ('CAPTURED_WIRE', 'CODE_RECONSTRUCTED', 'UNSPECIFIED'):
                    payload = base(status='failed', usage=dict(input_tokens=0, output_tokens=output, total_tokens=output))
                    report = self.check(payload, maximum=maximum, origin=origin)
                    self.assertEqual((maximum, origin, relation), tuple(report['fields'][key] for key in
                        ('requestMaxOutputTokens', 'requestMaximumOrigin', 'outputLimitRelation')))
                    payload['status'] = 'completed'
                    self.check(payload, maximum=maximum)
        for maximum in (None, True, 15, 801, CANARY):
            report = self.check(base(status='failed'), maximum=maximum, origin=CANARY)
            self.assertIsNone(report['fields']['requestMaxOutputTokens'])
            self.assertEqual('UNAVAILABLE', report['fields']['outputLimitRelation'])
            self.assertEqual('OTHER', report['fields']['requestMaximumOrigin'])

    def test_default_disabled_pass_no_diagnosis_and_single_use_lifetime(self):
        observation = d.Observation()
        with patch.object(d, '_diagnose', side_effect=AssertionError(CANARY)) as diagnose:
            outcome(lambda: d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=observation))
            self.assertIsNone(observation.report); diagnose.assert_not_called()
            enabled = d.Observation(enabled=True)
            d.validate(base(), 'CLASSIFY', {'max_output_tokens': 544}, observation=enabled)
            outcome(lambda: d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=enabled))
            self.assertIsNone(enabled.report); diagnose.assert_not_called()
        enabled = d.Observation(enabled=True)
        for payload in (base(status='failed'), base(error=True)):
            outcome(lambda: d.validate(payload, 'CLASSIFY', {'max_output_tokens': 544}, observation=enabled))
        report = enabled.report
        self.assertEqual('STATUS', report['condition'])
        report['fields']['status'] = CANARY
        self.assertEqual('FAILED', enabled.report['fields']['status'])

    def test_original_exception_identity_result_identity_and_projection_failure(self):
        for error in (d.frozen.P.PreparationError(CANARY), KeyError(CANARY),
                      TypeError(CANARY), AttributeError(CANARY), RuntimeError(CANARY)):
            with patch.object(d.frozen, 'usage', side_effect=error) as authority:
                observation = d.Observation(enabled=True)
                with self.assertRaises(type(error)) as caught:
                    d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=observation)
                self.assertIs(error, caught.exception)
                authority.assert_called_once()
                self.assertNotIn('PRIVATE-', json.dumps(observation.report))
        result = dict(outputTokens=0)
        with patch.object(d.frozen, 'usage', return_value=result):
            self.assertIs(result, d.validate(base(), 'CLASSIFY', {'max_output_tokens': 16}, observation=d.Observation(enabled=True)))
        with patch.object(d, '_fields', side_effect=RuntimeError(CANARY)):
            report = self.check(base(status='failed'), decision='UNAVAILABLE')
            self.assertEqual('PROJECTION_FAILURE', report['unavailableReason'])
        with patch.object(d.Observation, '_capture', side_effect=RuntimeError(CANARY)):
            self.assertEqual(outcome(lambda: legacy(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544})),
                outcome(lambda: d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=d.Observation(enabled=True))))
        with patch.object(d.Observation, '_begin', side_effect=RuntimeError(CANARY)):
            self.assertEqual(outcome(lambda: legacy(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544})),
                outcome(lambda: d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=d.Observation(enabled=True))))

    def test_no_exception_text_args_or_service_access_and_cli_is_disabled(self):
        class NoText(Exception):
            @property
            def args(self): raise AssertionError('exception args must not be accessed')
            def __str__(self): raise AssertionError('exception text must not be accessed')
        error = NoText()
        with patch.object(d.frozen, 'usage', side_effect=error):
            observation = d.Observation(enabled=True)
            with self.assertRaises(NoText) as caught:
                d.validate(base(status='failed'), 'CLASSIFY', {'max_output_tokens': 544}, observation=observation)
            self.assertIs(error, caught.exception)
            self.assertEqual('OTHER', observation.report['exceptionType'])
        with patch('socket.socket', side_effect=AssertionError('network forbidden')), \
             patch('subprocess.Popen', side_effect=AssertionError('process forbidden')), \
             patch('os.getenv', side_effect=AssertionError('environment lookup forbidden')), \
             patch('builtins.open', side_effect=AssertionError('file access forbidden')):
            self.check(base())
            self.check(base(status='failed'))
        output = io.StringIO()
        with patch.object(d.frozen, 'usage') as authority, contextlib.redirect_stdout(output):
            runpy.run_module('external_usage_contract_diagnostics', run_name='__main__')
            authority.assert_not_called()
        self.assertEqual(dict(status='DISABLED_OFFLINE_ONLY_NO_INPUT', providerCalls=0,
                              newClaims=0, newReservations=0), json.loads(output.getvalue()))

    def test_single_observation_concurrent_reuse_cannot_publish_second_report(self):
        started = threading.Event(); release = threading.Event()
        original = d.frozen.usage
        def blocked(value, kind):
            if value['status'] == 'failed':
                started.set(); release.wait(2)
            return original(value, kind)
        observation = d.Observation(enabled=True)
        results = []
        def run(value):
            results.append(outcome(lambda: d.validate(value, 'CLASSIFY', {'max_output_tokens': 544}, observation=observation)))
        with patch.object(d.frozen, 'usage', side_effect=blocked):
            worker = threading.Thread(target=run, args=(base(status='failed'),))
            worker.start()
            try:
                self.assertTrue(started.wait(2))
                run(base(error=True))
                self.assertIsNone(observation.report)
            finally:
                release.set(); worker.join(2)
            self.assertFalse(worker.is_alive())
        self.assertEqual(2, len(results))
        self.assertEqual('STATUS', observation.report['condition'])

    def test_envelope_unavailable_and_no_arbitrary_python_object_introspection(self):
        for value in (None, [], CANARY):
            report = self.check(value, decision='UNAVAILABLE')
            self.assertEqual('ENVELOPE_TYPE', report['unavailableReason'])
        class Poison:
            def __bool__(self): raise RuntimeError(CANARY)
            def __repr__(self): raise AssertionError('must not render')
        value = base(error=Poison())
        observation = d.Observation(enabled=True)
        with self.assertRaises(RuntimeError):
            d.validate(value, 'CLASSIFY', {'max_output_tokens': 544}, observation=observation)
        self.assertEqual('FIELD_TYPE', observation.report['unavailableReason'])
        self.assertNotIn('PRIVATE-', json.dumps(observation.report))


if __name__ == '__main__': unittest.main()
