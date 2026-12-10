"""Separate synthetic Session/durable journal: frozen behavior plus bounded usage rejection."""
import ast
import contextlib
import hashlib
import inspect
import io
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import Mock, patch
import uuid

import external_usage_offline_session as S
import test_external_research_followup_v5 as legacy_tests
from test_followup_classifier_session import request

CANARY = 'private-canary-usage-question-url-exception'


class SessionTests(legacy_tests.FailureLifetimeTests):
    def setUp(self):
        self.folder = S.ROOT / S.OFFLINE / uuid.uuid4().hex
        self.clock = [0.0]
        self.lease = S.Lease(self.folder, lambda: self.clock[0])
        self.transport = S.SyntheticTransport()
        self.session = S.Session(self.lease, self.transport, enabled=True,
            advance=lambda n: self.clock.__setitem__(0, self.clock[0] + n))
        self.session.control('/rooms', dict(A=1, B=2, C=3, D=4))

    def rows(self):
        rows = [json.loads(row) for row in (self.folder / 'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        head = '0' * 64
        for index, row in enumerate(rows):
            self.assertEqual(index, row['sequence']); self.assertEqual(head, row['previousSha256'])
            self.assertEqual(S.SCOPE, row['protocolScope']); self.assertTrue(row['syntheticOnly'])
            head = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertNotIn(CANARY, json.dumps(rows))
        return rows

    def fail_usage(self, fault='INCOMPLETE', index=0):
        self.transport.source.usage_fault = fault
        self.transport.source.scenario = S.SCENARIOS[index]
        self.prefix(index); scenario = self.begin(index)
        with self.assertRaises(S.B.P.PreparationError): self.session.sdk(request(scenario))
        return self.rows()

    def assert_closed(self):
        before = (self.folder / 'journal.jsonl').read_bytes()
        with patch.object(self.transport, 'request_observed') as sdk, patch.object(self.transport, 'request') as public:
            for call in (lambda: self.session.sdk(request(self.lease.current)),
                         lambda: self.session.public('/tmdb/3/tv/261145'),
                         lambda: self.session.control('/begin', {'scenario': 'A1'})):
                with self.assertRaises(S.B.P.PreparationError): call()
            sdk.assert_not_called(); public.assert_not_called()
        self.assertEqual(before, (self.folder / 'journal.jsonl').read_bytes())

    def test_a1_usage_rejection_records_once_before_unknown_and_never_received(self):
        rows = self.fail_usage()
        self.assertEqual(['SAFE_TRANSPORT_DIAGNOSTIC', S.EVENT, 'REMOTE_OUTCOME_UNKNOWN'], [r['stage'] for r in rows[-3:]])
        report = rows[-2]
        self.assertEqual(('STATUS', 'RESPONSE', 'AT'),
                         (report['condition'], report['contractStage'], report['fields']['outputLimitRelation']))
        self.assertEqual('UNSPECIFIED', report['fields']['requestMaximumOrigin'])
        self.assertEqual(1, sum(r['stage'] == S.EVENT for r in rows))
        self.assertEqual(0, sum(r['stage'] in {'RECEIVED', 'TURN_FINISHED'} for r in rows))
        self.assertEqual('0.02', str(self.lease.reserved))
        self.assertFalse(list(self.folder.glob('*-saved.json')))
        self.assert_closed()

    def test_a4_usage_rejection_preserves_prefix_and_prevents_classifier_and_save(self):
        rows = self.fail_usage(index=2)
        self.assertEqual('A4', rows[-2]['scenario'])
        self.assertEqual(3, sum(r['stage'] == 'RECEIVED' for r in rows))
        self.assertEqual(4, sum(r['stage'] == 'DISPATCHED' for r in rows))
        self.assertEqual(2, sum(r['stage'] == 'TURN_FINISHED' for r in rows))
        self.assertFalse(any(r['stage'] == 'FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in rows))
        self.assertFalse((self.folder / 'A4-saved.json').exists())
        self.assertEqual('0.29', str(self.lease.reserved)); self.assert_closed()

    def test_preceding_projection_and_downstream_total_failures_are_not_usage_diagnostics(self):
        for fault, terminal in (('NULL_USAGE', 'REMOTE_OUTCOME_UNKNOWN'), ('BAD_TOTAL', 'STOPPED_REVIEW_REQUIRED')):
            with self.subTest(fault=fault):
                if self.lease.stopped: self.setUp()
                rows = self.fail_usage(fault)
                self.assertEqual(terminal, rows[-1]['stage'])
                self.assertFalse(any(r['stage'] == S.EVENT for r in rows))
                self.assertFalse(any(r['stage'] == 'RECEIVED' for r in rows))
                self.assert_closed()

    def test_usage_diagnostic_before_and_after_append_fault_never_reopens_or_retries(self):
        for after in (False, True):
            if self.lease.stopped: self.setUp()
            original = S.B.ledger.durable
            def fail(path, value, mode='x'):
                if isinstance(value, dict) and value.get('stage') == S.EVENT:
                    if after: original(path, value, mode)
                    raise OSError(CANARY)
                return original(path, value, mode)
            with patch.object(S.B.ledger, 'durable', side_effect=fail): rows = self.fail_usage()
            self.assertEqual(int(after), sum(r['stage'] == S.EVENT for r in rows))
            self.assertEqual('0.02', str(self.lease.reserved)); self.assertTrue(self.lease.stopped)
            self.assertEqual(S.EVENT if after else 'SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage'])
            self.assert_closed()

    def test_legacy_transport_append_fault_prevents_new_usage_row(self):
        original = S.B.ledger.durable
        def fail(path, value, mode='x'):
            if isinstance(value, dict) and value.get('stage') == 'SAFE_TRANSPORT_DIAGNOSTIC':
                original(path, value, mode); raise OSError(CANARY)
            return original(path, value, mode)
        with patch.object(S.B.ledger, 'durable', side_effect=fail): rows = self.fail_usage()
        self.assertEqual('SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage'])
        self.assertFalse(any(r['stage'] == S.EVENT for r in rows)); self.assert_closed()

    def test_stop_after_legacy_confirmation_suppresses_new_usage_row(self):
        original = self.lease.event
        def stop(stage, values):
            original(stage, values)
            if stage == 'SAFE_TRANSPORT_DIAGNOSTIC': self.lease.stopped = True
        with patch.object(self.lease, 'event', side_effect=stop): rows = self.fail_usage()
        self.assertFalse(any(r['stage'] == S.EVENT for r in rows))
        self.assertEqual('SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage']); self.assert_closed()

    def test_worker_timeout_has_no_new_usage_row_after_late_result(self):
        self.test_timeout_late_worker_cannot_publish_classifier_or_change_journal()
        self.assertFalse(any(r['stage'] == S.EVENT for r in self.rows()))

    def test_request_wire_and_budget_guards_still_precede_reservation(self):
        scenario = self.begin(0); value = S.B.decode(request(scenario))
        before = (self.folder / 'journal.jsonl').read_bytes()
        for update in ({'max_output_tokens': 801}, {'store': True}, {'model': CANARY}):
            with self.assertRaises(S.B.P.PreparationError):
                self.session.sdk(json.dumps(dict(value, **update)).encode())
        self.assertEqual(before, (self.folder / 'journal.jsonl').read_bytes())
        self.assertEqual('0', str(self.lease.reserved))

    def test_usage_capture_is_same_caller_and_single_authority_call(self):
        self.transport.source.usage_fault = 'INCOMPLETE'
        scenario = self.begin(0); owner = threading.get_ident(); threads = []
        original = S.B.usage
        def guard(*args): threads.append(threading.get_ident()); return original(*args)
        with patch.object(S.B, 'usage', side_effect=guard) as authority:
            with self.assertRaises(S.B.P.PreparationError): self.session.sdk(request(scenario))
            authority.assert_called_once()
        self.assertEqual([owner], threads)


class GuardTests(unittest.TestCase):
    def test_disabled_and_cli_live_modes_do_not_create_lease_or_load_secrets(self):
        with patch.object(S, 'Lease') as lease, patch.object(S.V, 'load_private') as private, \
             patch.object(S.V, 'claim') as claim, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, S.main([]))
            with self.assertRaises(S.B.P.PreparationError): S.create_session(S.ROOT / S.OFFLINE / uuid.uuid4().hex)
            lease.assert_not_called(); private.assert_not_called(); claim.assert_not_called()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): S.main(['--live'])

    def test_only_exclusive_new_synthetic_directory_and_closed_transport_are_accepted(self):
        for path in (S.ROOT / S.V.PAID, S.ROOT / S.V.REGISTRY,
                     S.ROOT / S.OFFLINE / 'not-a-new-id'):
            with self.assertRaises(S.B.P.PreparationError): S.Lease(path)
        folder = S.ROOT / S.OFFLINE / uuid.uuid4().hex
        lease = S.Lease(folder)
        before = (folder / 'journal.jsonl').read_bytes()
        with self.assertRaises(S.B.P.PreparationError): S.Lease(folder)
        with self.assertRaises(S.B.P.PreparationError): S.Session(lease, Mock(), enabled=True)
        self.assertEqual(before, (folder / 'journal.jsonl').read_bytes())

    def test_sdk_sibling_has_only_offline_gate_and_receive_seam_differences(self):
        old = ast.parse(inspect.getsource(S.V.Session.sdk).lstrip()).body[0]
        new = ast.parse(inspect.getsource(S.Session.sdk).lstrip()).body[0]
        # SDK body uses identical frozen wire/limits/permit/classifier sequence; compare
        # normalized source after removing only APPROVED guard and replacing receive.
        def normalize(node):
            class Norm(ast.NodeTransformer):
                def visit_Attribute(self, item):
                    item = self.generic_visit(item)
                    if isinstance(item.value, ast.Name) and item.value.id == 'V' and item.attr == 'F':
                        return ast.Name(id='F', ctx=ast.Load())
                    if isinstance(item.value, ast.Name) and item.value.id == 'B' and item.attr == 'require':
                        return ast.Name(id='require', ctx=ast.Load())
                    if isinstance(item.value, ast.Name) and item.value.id == 'X' and item.attr == 'receive':
                        return ast.Name(id='receive', ctx=ast.Load())
                    return item
                def visit_If(self, item):
                    if 'APPROVED' in ast.unparse(item.test): return None
                    return self.generic_visit(item)
            return ast.dump(Norm().visit(node), include_attributes=False)
        self.assertEqual(normalize(old), normalize(new))


if __name__ == '__main__': unittest.main()
