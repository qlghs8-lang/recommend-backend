"""Memory HTTP/frozen receive parity and caller-only, terminal diagnostic lifetime."""
from copy import deepcopy
import ast
import contextlib
import inspect
import io
import json
import runpy
import threading
import unittest
from unittest.mock import Mock, PropertyMock, patch

import external_usage_offline_boundary as S
from test_external_usage_contract_diagnostics import base, CANARY


class LegacyLease:
    def __init__(self):
        self.mutex = threading.RLock()
        self.stopped = False
        self.events = []

    def event(self, stage, values): self.events.append(dict(stage=stage, **deepcopy(values)))


def outcome(call):
    try: return ('RETURNED', call())
    except Exception as error: return ('RAISED', type(error), error.args)


def reply(value): return S.MemoryReply(json.dumps(value).encode())


class BoundaryTests(unittest.TestCase):
    def request(self, maximum=544): return dict(max_output_tokens=maximum)

    def check(self, payload, *, maximum=544, kind='CLASSIFY', expected_reports=None):
        before = deepcopy(payload)
        request = self.request(maximum)
        old_reply, new_reply = reply(payload), reply(payload)
        old_lease = LegacyLease()
        old_transport = S.X.OfflineHttpTransport(lambda *args, **kwargs: old_reply, lambda: 0)
        old = outcome(lambda: S.X.receive(old_transport, b'{}', 20, request, kind, old_lease, lambda: 0))
        boundary = S.OfflineBoundary(enabled=True)
        with contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()) as stderr:
            new = outcome(lambda: boundary.receive(new_reply, request, kind, clock=lambda: 0))
        self.assertEqual(old, new)
        self.assertEqual(tuple(old_lease.events), boundary.legacy_events)
        self.assertEqual(before, payload)
        self.assertEqual(self.request(maximum), request)
        self.assertEqual('', stdout.getvalue() + stderr.getvalue())
        self.assertEqual((1, True), (new_reply.requests, new_reply.closed))
        self.assertEqual(old_reply.requests, new_reply.requests)
        self.assertLessEqual(len(boundary.events), 1)
        if expected_reports is not None: self.assertEqual(expected_reports, len(boundary.events))
        if new[0] == 'RAISED': self.assertTrue(boundary.stopped)
        else: self.assertFalse(boundary.stopped)
        self.assertSafe(boundary)
        return boundary, new

    def assertSafe(self, boundary):
        data = json.dumps(dict(events=boundary.events, legacy=boundary.legacy_events))
        self.assertNotIn('PRIVATE-', data)
        self.assertLess(len(data), 3700)

    def test_original_21_receive_counterexamples_preserve_results_and_legacy_rows(self):
        missing_status = base(); del missing_status['status']
        missing_output = base(); del missing_output['output']
        missing_usage = base(); del missing_usage['usage']
        cases = [
            (base(), 544), (base(), 800),
            (base(status='incomplete', incomplete_details={'reason': 'max_output_tokens'}), 544),
            (base(status='incomplete', incomplete_details={'reason': 'content_filter'}), 544),
            (base(status='failed', error={'message': CANARY}), 544),
            (base(error={'message': CANARY}), 544),
            (base(incomplete_details={'reason': CANARY}), 544),
            (missing_status, 544), (base(status=True), 544),
            (base(output=[{'type': 'web_search_call'}]), 544),
            (missing_output, 544), (base(output=None), 544),
            (base(output=[None]), 544), (base(output=CANARY), 544),
            (base(), 543),
            (base(usage={'input_tokens': True, 'output_tokens': 544, 'total_tokens': 5851}), 544),
            (missing_usage, 544), (base(usage=None), 544),
            (base(usage={'input_tokens': 5307, 'output_tokens': -1, 'total_tokens': 5306}), 544),
            (base(error={}, incomplete_details={}), 544),
            (base(usage={'input_tokens': 5307, 'output_tokens': 544, 'total_tokens': 5850}), 544),
        ]
        self.assertEqual(21, len(cases))
        reports = failures = 0
        for index, (payload, maximum) in enumerate(cases):
            with self.subTest(index=index):
                boundary, result = self.check(payload, maximum=maximum)
                reports += len(boundary.events)
                failures += result[0] == 'RAISED'
        self.assertEqual((17, 16), (failures, reports))

    def test_safe_projection_failure_precedes_usage_and_produces_no_misleading_report(self):
        for payload in (None, [], base(status='incomplete', usage=None),
                        base(tool_usage=None), base(tool_usage={'web_search': None})):
            with patch.object(S.D, 'validate', wraps=S.D.validate) as guard:
                self.check(payload, expected_reports=0)
                guard.assert_not_called()

    def test_usage_authority_runs_once_in_caller_and_report_follows_confirmed_transport(self):
        boundary = S.OfflineBoundary(enabled=True)
        caller = threading.get_ident()
        order = []
        authority = S.B.usage
        legacy_append = boundary._append_legacy
        report_append = boundary._append_report
        def guard(*args):
            order.append(('usage', threading.get_ident()))
            return authority(*args)
        def record_legacy(stage, values):
            order.append((stage, threading.get_ident()))
            legacy_append(stage, values)
        def record_report(report):
            self.assertTrue(boundary.stopped)
            order.append(('new_report', threading.get_ident()))
            report_append(report)
        with patch.object(S.B, 'usage', side_effect=guard) as called, \
             patch.object(boundary, '_append_legacy', side_effect=record_legacy), \
             patch.object(boundary, '_append_report', side_effect=record_report):
            with self.assertRaises(S.X.SafeFailure) as caught:
                boundary.receive(reply(base(status='incomplete')), self.request(), clock=lambda: 0)
            self.assertEqual('USAGE_CONTRACT', caught.exception.code)
            called.assert_called_once()
        self.assertEqual(['SAFE_RESPONSE_DIAGNOSTIC', 'usage', 'SAFE_TRANSPORT_DIAGNOSTIC', 'new_report'],
                         [stage for stage, _ in order])
        self.assertTrue(all(thread == caller for _, thread in order))

    def test_success_keeps_original_usage_identity_and_never_stores_rejection(self):
        value = dict(status='completed', inputTokens=1, outputTokens=1, totalTokens=2, billableSearches=0)
        boundary = S.OfflineBoundary(enabled=True)
        with patch.object(S.B, 'usage', return_value=value) as authority:
            self.assertIs(value, boundary.receive(reply(base()), self.request(), clock=lambda: 0)[2])
            authority.assert_called_once()
        self.assertEqual((), boundary.events)
        for _ in range(5): boundary.receive(reply(base()), self.request(), clock=lambda: 0)
        self.assertEqual(2, len(boundary.legacy_events))

    def test_default_disabled_invalid_scope_and_nonmemory_transport_never_send(self):
        memory = reply(base())
        with patch.object(S.X.OfflineHttpTransport, 'request_observed') as transport:
            with self.assertRaises(S.OfflineClosedError): S.OfflineBoundary().receive(memory, self.request())
            enabled = S.OfflineBoundary(enabled=True)
            with self.assertRaises(S.OfflineClosedError): enabled.receive(Mock(), self.request())
            for request, kind in (({}, 'CLASSIFY'), (self.request(True), 'CLASSIFY'),
                                  (self.request(15), 'CLASSIFY'), (self.request(801), 'CLASSIFY'),
                                  (dict(max_output_tokens=544, private=CANARY), 'CLASSIFY'),
                                  (self.request(), CANARY)):
                with self.assertRaises(S.B.P.PreparationError): enabled.receive(memory, request, kind)
            transport.assert_not_called()
        self.assertEqual(0, memory.requests)

    def test_http_json_and_transport_errors_stop_without_usage_report_or_retry(self):
        for status in (301, 401, 429, 500):
            boundary = S.OfflineBoundary(enabled=True)
            memory = S.MemoryReply(CANARY.encode(), status=status)
            with self.assertRaises(S.X.SafeFailure) as error: boundary.receive(memory, self.request(), clock=lambda: 0)
            self.assertEqual('HTTP_STATUS', error.exception.code)
            self.assertTerminal(boundary, memory)
        for payload, expected in ((b'null', 'USAGE_CONTRACT'), (b'not-json', 'JSON_INVALID'),
                                   (b'{"usage":{},"usage":{}}', 'JSON_INVALID')):
            boundary = S.OfflineBoundary(enabled=True)
            memory = S.MemoryReply(payload)
            with self.assertRaises(S.X.SafeFailure) as error: boundary.receive(memory, self.request(), clock=lambda: 0)
            self.assertEqual(expected, error.exception.code)
            self.assertTerminal(boundary, memory)
        boundary = S.OfflineBoundary(enabled=True)
        memory = reply(base())
        with patch.object(S.MemoryReply, 'connect', side_effect=OSError(CANARY)):
            with self.assertRaises(S.X.SafeFailure) as error: boundary.receive(memory, self.request(), clock=lambda: 0)
            self.assertEqual('OS_IO', error.exception.code)
        self.assertTrue(memory.closed); self.assertTrue(boundary.stopped); self.assertSafe(boundary)

    def assertTerminal(self, boundary, memory, expected_reports=0):
        self.assertTrue(boundary.stopped)
        self.assertEqual(expected_reports, len(boundary.events))
        snapshot = (boundary.events, boundary.legacy_events)
        with self.assertRaises(S.OfflineClosedError): boundary.receive(reply(base()), self.request())
        self.assertEqual(snapshot, (boundary.events, boundary.legacy_events))
        self.assertEqual(1, memory.requests)
        self.assertSafe(boundary)

    def test_first_usage_rejection_is_terminal_and_snapshots_cannot_be_mutated(self):
        boundary, _ = self.check(base(status='incomplete'), expected_reports=1)
        memory = reply(base()); snapshot = (boundary.events, boundary.legacy_events)
        with self.assertRaises(S.OfflineClosedError): boundary.receive(memory, self.request())
        self.assertEqual(0, memory.requests)
        events = boundary.events; events[0]['fields']['status'] = CANARY
        legacy = boundary.legacy_events; legacy[0]['private'] = CANARY
        self.assertEqual(snapshot, (boundary.events, boundary.legacy_events))

    def test_timeout_late_memory_worker_cannot_publish_or_change_diagnostics(self):
        boundary = S.OfflineBoundary(enabled=True)
        memory = reply(base(status='incomplete'))
        started = threading.Event(); release = threading.Event(); finished = threading.Event()
        original = S.MemoryReply.read1
        close = S.MemoryReply.close
        def blocked(instance, count):
            started.set(); release.wait(3)
            return original(instance, count)
        def closed(instance):
            close(instance); finished.set()
        with patch.object(S.MemoryReply, 'read1', blocked), patch.object(S.MemoryReply, 'close', closed), \
             patch.object(S.D, 'validate', wraps=S.D.validate) as guard:
            try:
                with self.assertRaises(S.X.SafeFailure) as error:
                    boundary.receive(memory, self.request(), wait=0.02, clock=lambda: 0)
                self.assertTrue(started.is_set()); self.assertEqual('TIMEOUT', error.exception.code)
                snapshot = (boundary.events, boundary.legacy_events)
                guard.assert_not_called()
            finally: release.set()
            self.assertTrue(finished.wait(3))
            self.assertEqual(snapshot, (boundary.events, boundary.legacy_events))
        self.assertTerminal(boundary, memory)

    def test_stop_during_transport_discards_late_caller_and_worker_results(self):
        boundary = S.OfflineBoundary(enabled=True)
        memory = reply(base(status='incomplete'))
        started = threading.Event(); release = threading.Event(); errors = []
        original = S.MemoryReply.read1
        def blocked(instance, count):
            started.set(); release.wait(3); return original(instance, count)
        def run(): errors.append(outcome(lambda: boundary.receive(memory, self.request(), clock=lambda: 0)))
        with patch.object(S.MemoryReply, 'read1', blocked), patch.object(S.D, 'validate', wraps=S.D.validate) as guard:
            worker = threading.Thread(target=run); worker.start()
            try:
                self.assertTrue(started.wait(3))
                boundary.stop(); snapshot = (boundary.events, boundary.legacy_events)
            finally: release.set(); worker.join(3)
            self.assertFalse(worker.is_alive()); guard.assert_not_called()
        self.assertEqual('RAISED', errors[0][0])
        self.assertEqual(snapshot, (boundary.events, boundary.legacy_events))
        self.assertTerminal(boundary, memory)

    def test_stop_during_authoritative_guard_ignores_late_rejection(self):
        boundary = S.OfflineBoundary(enabled=True)
        started = threading.Event(); release = threading.Event(); errors = []
        original = S.B.usage
        def blocked(*args):
            started.set(); release.wait(3); return original(*args)
        def run(): errors.append(outcome(lambda: boundary.receive(reply(base(status='failed')), self.request(), clock=lambda: 0)))
        with patch.object(S.B, 'usage', side_effect=blocked):
            worker = threading.Thread(target=run); worker.start()
            try:
                self.assertTrue(started.wait(3)); boundary.stop()
                snapshot = (boundary.events, boundary.legacy_events)
            finally: release.set(); worker.join(3)
        self.assertFalse(worker.is_alive()); self.assertEqual('RAISED', errors[0][0])
        self.assertEqual(snapshot, (boundary.events, boundary.legacy_events))
        self.assertEqual((), boundary.events)

    def test_before_and_after_diagnostic_append_failure_keep_original_error_and_stop(self):
        for after in (False, True):
            boundary = S.OfflineBoundary(enabled=True)
            memory = reply(base(status='failed'))
            original = boundary._append_report
            def fail(report):
                if after: original(report)
                raise OSError(CANARY)
            with patch.object(boundary, '_append_report', side_effect=fail) as append:
                with self.assertRaises(S.X.SafeFailure) as error:
                    boundary.receive(memory, self.request(), clock=lambda: 0)
                self.assertEqual('USAGE_CONTRACT', error.exception.code)
                append.assert_called_once()
            self.assertTerminal(boundary, memory, int(after))

    def test_legacy_transport_unconfirmed_write_suppresses_new_report(self):
        for after in (False, True):
            boundary = S.OfflineBoundary(enabled=True)
            memory = reply(base(status='failed'))
            original = boundary._append_legacy
            def fail(stage, values):
                if stage == 'SAFE_TRANSPORT_DIAGNOSTIC':
                    if after: original(stage, values)
                    raise OSError(CANARY)
                original(stage, values)
            with patch.object(boundary, '_append_legacy', side_effect=fail):
                with self.assertRaises(OSError): boundary.receive(memory, self.request(), clock=lambda: 0)
            self.assertTerminal(boundary, memory)
            self.assertEqual(1 + int(after), len(boundary.legacy_events))

    def test_safe_usage_row_write_failure_prevents_authority_and_new_report(self):
        for after in (False, True):
            boundary = S.OfflineBoundary(enabled=True)
            original = boundary._append_legacy
            def fail(stage, values):
                if stage == 'SAFE_RESPONSE_DIAGNOSTIC':
                    if after: original(stage, values)
                    raise OSError(CANARY)
                original(stage, values)
            with patch.object(boundary, '_append_legacy', side_effect=fail), \
                 patch.object(S.D, 'validate', wraps=S.D.validate) as guard:
                with self.assertRaises(S.X.SafeFailure): boundary.receive(reply(base()), self.request(), clock=lambda: 0)
                guard.assert_not_called()
            self.assertEqual((), boundary.events); self.assertTrue(boundary.stopped)

    def test_observation_projection_or_snapshot_failure_does_not_change_frozen_error(self):
        for target, replacement in (('_fields', Mock(side_effect=RuntimeError(CANARY))),
                                     ('_begin', Mock(side_effect=RuntimeError(CANARY))),
                                     ('report', PropertyMock(side_effect=RuntimeError(CANARY)))):
            owner = S.D if target == '_fields' else S.D.Observation
            with patch.object(owner, target, replacement):
                boundary, _ = self.check(base(status='failed'), expected_reports=1 if target == '_fields' else 0)
            if boundary.events: self.assertEqual('UNAVAILABLE', boundary.events[0]['decision'])
        with patch.object(S.D, 'Observation', side_effect=RuntimeError(CANARY)):
            self.check(base(status='failed'), expected_reports=0)

    def test_stop_after_legacy_confirmation_before_publication_leaves_report_absent(self):
        boundary = S.OfflineBoundary(enabled=True)
        getter = S.D.Observation.report.fget
        def stop_then_snapshot(observation):
            boundary.stop()
            return getter(observation)
        with patch.object(S.D.Observation, 'report', new=property(stop_then_snapshot)):
            with self.assertRaises(S.X.SafeFailure) as error:
                boundary.receive(reply(base(status='failed')), self.request(), clock=lambda: 0)
        self.assertEqual('USAGE_CONTRACT', error.exception.code)
        self.assertEqual(2, len(boundary.legacy_events)); self.assertEqual((), boundary.events)
        self.assertTrue(boundary.stopped)

    def test_receive_sibling_matches_frozen_ast_except_reviewed_usage_wrapper(self):
        old = ast.parse(inspect.getsource(S.X.receive)).body[0]
        new = ast.parse(inspect.getsource(S._receive)).body[0]
        class Normalize(ast.NodeTransformer):
            def visit_Attribute(self, node):
                node = self.generic_visit(node)
                if isinstance(node.value, ast.Name) and node.value.id == 'X':
                    return ast.Name(id=node.attr, ctx=node.ctx)
                return node
            def visit_Name(self, node):
                return ast.Constant(value=b'{}') if node.id == 'raw' else node
            def visit_Assign(self, node):
                node = self.generic_visit(node)
                if (isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                        and isinstance(node.value.func.value, ast.Name)
                        and node.value.func.value.id == 'D' and node.value.func.attr == 'validate'):
                    return ast.parse("usage = B.usage(decoded, kind)\nB.require(usage['outputTokens'] <= request['max_output_tokens'], 'REQUEST_OUTPUT_LIMIT')").body
                return node
        def normalized(function):
            function = Normalize().visit(function)
            function.name = 'receive'
            function.args = ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[])
            function.body.pop(0)  # Both have only a different descriptive docstring here.
            return ast.dump(function, include_attributes=False)
        self.assertEqual(normalized(old), normalized(new))

    def test_duplicate_foreign_stale_publication_and_busy_receive_are_rejected(self):
        boundary = S.OfflineBoundary(enabled=True)
        token = boundary._begin(reply(base()))
        foreign = []
        worker = threading.Thread(target=lambda: foreign.append(boundary._fail(token, {'decision': 'REJECTED'})))
        worker.start(); worker.join(3)
        self.assertEqual([False], foreign); self.assertFalse(boundary.stopped)
        with patch.object(S.X.OfflineHttpTransport, 'request_observed') as transport:
            with self.assertRaises(S.OfflineClosedError): boundary.receive(reply(base()), self.request())
            transport.assert_not_called()
        with boundary._lock: boundary._active = None
        fresh = boundary._begin(reply(base()))
        self.assertFalse(boundary._fail(token, {'decision': 'REJECTED'}))
        self.assertTrue(boundary._fail(fresh, {'decision': 'REJECTED'}))
        self.assertFalse(boundary._fail(fresh, {'decision': 'REJECTED'}))
        self.assertEqual(1, len(boundary.events))

    def test_single_use_memory_reply_even_across_independent_boundaries(self):
        memory = reply(base()); barrier = threading.Barrier(2); results = []
        def run():
            boundary = S.OfflineBoundary(enabled=True)
            barrier.wait(3)
            results.append(outcome(lambda: boundary.receive(memory, self.request(), clock=lambda: 0)))
        workers = [threading.Thread(target=run) for _ in range(2)]
        for worker in workers: worker.start()
        for worker in workers: worker.join(3); self.assertFalse(worker.is_alive())
        self.assertEqual((1, 1), (sum(r[0] == 'RETURNED' for r in results), memory.requests))
        self.assertEqual(1, sum(r[0] == 'RAISED' and r[1] is S.OfflineClosedError for r in results))

    def test_web_shape_limits_and_downstream_total_stay_frozen(self):
        web = dict(type='web_search_call', status='completed', action={'type': 'search', 'query': CANARY})
        for payload in (base(output=[web], tool_usage={'web_search': {'num_requests': 1}}),
                        base(output=[web, web], tool_usage={'web_search': {'num_requests': 1}}),
                        base(output=[dict(web, action={'type': 'open_page'})], tool_usage={'web_search': {'num_requests': 1}})):
            self.check(payload, kind='WEB')
        boundary, _ = self.check(base(output=[web] * 33), expected_reports=1)
        self.assertEqual('UNAVAILABLE', boundary.events[0]['decision'])
        self.check(base(usage={'input_tokens': 5307, 'output_tokens': 544, 'total_tokens': 0}), expected_reports=0)

    def test_invalid_wait_stops_without_transport_and_cli_services_stay_inert(self):
        for wait in (0, -1, 21, True, float('nan')):
            boundary = S.OfflineBoundary(enabled=True)
            memory = reply(base())
            with self.assertRaises(S.B.P.PreparationError): boundary.receive(memory, self.request(), wait=wait)
            self.assertTrue(boundary.stopped); self.assertEqual(0, memory.requests)
            self.assertEqual((), boundary.events)
        output = io.StringIO()
        with patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')), \
             patch('subprocess.Popen', side_effect=AssertionError('PROCESS_FORBIDDEN')), \
             patch('os.getenv', side_effect=AssertionError('ENV_FORBIDDEN')), \
             patch('builtins.open', side_effect=AssertionError('FILES_FORBIDDEN')):
            self.check(base()); self.check(base(status='failed'))
        with contextlib.redirect_stdout(output), patch.object(S.OfflineBoundary, 'receive') as receive:
            runpy.run_module('external_usage_offline_boundary', run_name='__main__')
            receive.assert_not_called()
        self.assertEqual('DISABLED_MEMORY_ONLY_NO_INPUT', json.loads(output.getvalue())['status'])


if __name__ == '__main__': unittest.main()
