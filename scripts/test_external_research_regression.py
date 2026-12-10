import contextlib
import io
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import Mock, patch
import external_research_regression as x


class OfflineRegressionTest(unittest.TestCase):
    def test_default_and_paid_switches_never_inspect_inputs(self):
        with patch.object(x, 'snapshot', side_effect=AssertionError('input read')), \
                patch.object(x, 'offline_bridge', side_effect=AssertionError('bridge start')), \
                patch.object(x.P, 'read_json', side_effect=AssertionError('approval read')), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(0, x.main([]))
            for argv in (['--live'], ['--approved-entry', 'nonexistent-private-approval.json'], ['--synthetic-a3-rejection']):
                self.assertEqual(2, x.main(argv))
        self.assertIn('DISABLED_NO_KEY_READ_NO_REQUESTS', out.getvalue())

    def test_immutable_preparation_is_idempotent_and_never_repins(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target') as tmp:
            root = Path(tmp)
            with patch.object(x, 'checked_root', side_effect=lambda p: p), patch.object(x, 'snapshot', return_value={'pin': 'first'}):
                x.prepare(root); before = (root / x.BASE / x.MANIFEST).read_bytes()
                x.prepare(root); x.check(root)
                with patch.object(x, 'snapshot', return_value={'pin': 'changed'}):
                    for operation in (x.prepare, x.check):
                        with self.assertRaisesRegex(x.P.PreparationError, 'NO_REPIN'):
                            operation(root)
                self.assertEqual(before, (root / x.BASE / x.MANIFEST).read_bytes())

    def test_only_dedicated_uuid_child_can_hold_a_synthetic_run(self):
        root = x.ROOT.resolve()
        valid = root / x.OFFLINE / ('a' * 32)
        self.assertEqual(valid, x.offline_folder(root, valid))
        for folder in (root / x.B.ledger.LEASE_PATH, root / x.OFFLINE, root / 'target' / ('a' * 32),
                       valid / 'nested', root / x.OFFLINE / 'not-a-uuid', root / x.OFFLINE / ('a' * 31 + 'z')):
            with self.subTest(path=folder), self.assertRaises(x.P.PreparationError):
                x.offline_folder(root, folder)

    def test_unknown_checkout_is_rejected(self):
        with self.assertRaisesRegex(x.P.PreparationError, 'CHECKOUT'):
            x.checked_root(x.ROOT / 'target/unreviewed-checkout')

    def test_eclipse_baseline_never_overrides_reviewed_chat_product(self):
        baseline = {'sourceOverrides': {x.MAIN: 'bad'}, 'bytecodeSha256': {}}
        with patch.object(x.P, 'read_json', return_value=baseline):
            with self.assertRaisesRegex(x.P.PreparationError, 'UNREVIEWED_ECLIPSE_OVERRIDE'):
                x.checkout_inputs(x.ECLIPSE.resolve(), {x.MAIN: 'reviewed'})
        current = {x.MAIN: 'reviewed'}
        self.assertEqual((current, None), x.checkout_inputs(x.CANONICAL.resolve(), current))

    def test_current_session_has_no_remote_or_approved_mode(self):
        lease = types.SimpleNamespace(scenarios=[])
        with patch.object(x.diagnostics, 'DiagnosticSession', return_value='synthetic') as factory:
            transport = x.SyntheticTransport()
            self.assertEqual('synthetic', x.create_session(lease, transport))
            self.assertEqual('OFFLINE', factory.call_args.args[3])
            with self.assertRaisesRegex(x.P.PreparationError, 'SYNTHETIC_TRANSPORT_ONLY'):
                x.create_session(lease, Mock())
            factory.assert_called_once()

    def test_hash_verification_fails_on_source_change_and_escape(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target') as tmp:
            root = Path(tmp); file = root / 'source.py'; file.write_text('before')
            bindings = {'source.py': x.P.sha(file)}
            x.verify_hashes(root, bindings, 'SOURCE_CHANGED')
            file.write_text('after')
            with self.assertRaisesRegex(x.P.PreparationError, 'SOURCE_CHANGED'):
                x.verify_hashes(root, bindings, 'SOURCE_CHANGED')
            with self.assertRaisesRegex(x.P.PreparationError, 'OUTSIDE'):
                x.verify_hashes(root, {'../escape': 'bad'}, 'SOURCE_CHANGED')

    def test_historical_anchor_mismatch_stops_before_manifest_parsing(self):
        with patch.object(x.P, 'sha', return_value='changed'), patch.object(x.P, 'read_json') as read:
            with self.assertRaisesRegex(x.P.PreparationError, 'HISTORICAL_MANIFEST_DRIFT'):
                x.historical_inputs()
            read.assert_not_called()

    def test_transport_checks_new_capabilities_before_returning_synthetic_output(self):
        transport = x.SyntheticTransport()
        transport.session = types.SimpleNamespace(lease=types.SimpleNamespace(current={'id': 'A3'}))
        body = json.dumps({'instructions': 'old catalog-only prompt'}).encode()
        with self.assertRaisesRegex(x.P.PreparationError, 'CURRENT_RESEARCH_PROMPT_REQUIRED'):
            transport.request('SDK', '/v1/responses', body, 20)
        with self.assertRaises(AssertionError):
            transport.request('UNREVIEWED', '/anything', None, 20)


if __name__ == '__main__':
    unittest.main()
