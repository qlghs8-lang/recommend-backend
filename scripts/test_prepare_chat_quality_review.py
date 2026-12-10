"""Offline packet integrity; these tests do not grade model or human responses."""
from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare_chat_quality_review as Q


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (Q.ROOT / Q.FIXTURE).read_bytes()
        cls.fixture = Q.decode(cls.raw)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        for rel in (*Q.SOURCES, *Q.HASH_ONLY):
            path = self.root / rel; path.parent.mkdir(parents=True, exist_ok=True)
            # Hash-only inputs are intentionally not valid JSON/UTF-8.
            path.write_bytes(self.raw if rel == Q.FIXTURE else b'PUBLIC_SOURCE' if rel in Q.SOURCES else b'\xffHOLDOUT_HASH_ONLY')

    def pins(self):
        return {rel: Q.sha(Q.read(self.root, rel)) for rel in (*Q.SOURCES, *Q.HASH_ONLY)}

    def test_public_development_coverage_is_not_a_new_benchmark_score(self):
        value = Q.validate(copy.deepcopy(self.fixture))
        self.assertEqual(16, len(value['cases']))
        self.assertEqual(set(Q.AREAS), {c['area'] for c in value['cases']})
        self.assertEqual('PUBLIC_SYNTHETIC_DEVELOPMENT_ONLY', value['datasetRole'])

    def test_default_and_unknown_live_flags_start_no_work(self):
        with patch.object(Q, 'prepare') as prepare:
            out = StringIO()
            with redirect_stdout(out): self.assertEqual(0, Q.main([]))
            self.assertIn('DISABLED', out.getvalue())
            for args in (['--run'], ['--prepare', '--live'], ['--api-key', 'PUBLIC_CANARY']):
                with self.assertRaises(ValueError): Q.main(args)
            prepare.assert_not_called()

    def test_duplicate_keys_and_nonfinite_values_rejected(self):
        for raw in (b'{"id":1,"id":2}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.assertRaises(ValueError): Q.decode(raw)

    def test_missing_duplicate_or_uncovered_cases_rejected(self):
        for change in ('missing', 'duplicate', 'area'):
            value = copy.deepcopy(self.fixture)
            if change == 'missing': value['cases'].pop()
            if change == 'duplicate': value['cases'][1] = value['cases'][0]
            if change == 'area': value['cases'][1]['area'] = value['cases'][0]['area']
            with self.assertRaises(ValueError): Q.validate(value)

    def test_invalid_catalog_id_runtime_and_unknown_fields_rejected(self):
        for key, replacement in (('id', True), ('runtimeMinutes', -1), ('id', 102), ('type', 'PERSON')):
            value = copy.deepcopy(self.fixture); value['catalog'][0][key] = replacement
            with self.assertRaises(ValueError): Q.validate(value)
        value = copy.deepcopy(self.fixture); value['paidExecutionApproved'] = True
        with self.assertRaises(ValueError): Q.validate(value)

    def test_check_ids_and_question_bounds_rejected(self):
        for key, replacement in (('checks', ['UNKNOWN']), ('checks', ['FACTS', 'FACTS']),
                                 ('turns', []), ('turns', ['x' * 2001])):
            value = copy.deepcopy(self.fixture); value['cases'][0][key] = replacement
            with self.assertRaises(ValueError): Q.validate(value)

    def test_empty_forms_differ_in_order_and_make_no_human_or_model_claim(self):
        artifacts = Q.build(self.raw, self.pins())
        a, b = (Q.decode(artifacts[f'reviewer-{slot}.json']) for slot in ('A', 'B'))
        self.assertEqual(list(reversed([r['caseId'] for r in a['cases']])), [r['caseId'] for r in b['cases']])
        for form in (a, b):
            self.assertEqual('PENDING', form['status'])
            self.assertIsNone(form['reviewerIdentity']); self.assertIsNone(form['independentReviewDeclared'])
            for row in form['cases']:
                self.assertIsNone(row['meaningDecision']); self.assertIsNone(row['responseArtifactSha256'])
                self.assertEqual([], row['visibleEvidenceQuotes'])
                self.assertTrue(all(v is None for v in row['plannedCheckResults'].values()))
        plan = Q.decode(artifacts['plan.json'])
        self.assertEqual('NOT_RUN', plan['evaluationStatus']); self.assertEqual('UNJUDGED', plan['semanticQuality'])
        self.assertEqual('NONE', plan['executionAuthority']); self.assertEqual(0, plan['maxAllowedProviderCalls'])
        self.assertIsNone(plan['model']); self.assertIs(plan['paidExecutionApproved'], False)

    def test_plan_pin_shape_and_fixture_mismatch_rejected(self):
        for change in ('missing', 'digest', 'fixture'):
            pins = self.pins()
            if change == 'missing': pins.pop(Q.SOURCES[0])
            if change == 'digest': pins[Q.SOURCES[0]] = 'not-a-sha'
            if change == 'fixture': pins[Q.FIXTURE] = '0' * 64
            with self.assertRaises(ValueError): Q.build(self.raw, pins)

    def test_prepare_is_deterministic_but_each_directory_is_new_and_hash_only_stays_opaque(self):
        before = self.pins(); first = Q.prepare(self.root); second = Q.prepare(self.root)
        self.assertNotEqual(first, second)
        self.assertEqual({p.name: p.read_bytes() for p in first.iterdir()}, {p.name: p.read_bytes() for p in second.iterdir()})
        self.assertEqual(before, self.pins())
        self.assertEqual('PREPARATION_VERIFIED_NOT_EVALUATED', Q.verify(self.root, first)['status'])

    def test_current_source_drift_rejects_old_pack_without_repin(self):
        output = Q.prepare(self.root); (self.root / Q.SOURCES[0]).write_bytes(b'CHANGED')
        with self.assertRaises(ValueError): Q.verify(self.root, output)

    def test_result_tampering_or_human_completion_never_passes_preparation_verification(self):
        output = Q.prepare(self.root); path = output / 'reviewer-A.json'
        form = Q.decode(path.read_bytes()); form['status'] = 'COMPLETED'; form['cases'][0]['meaningDecision'] = 'SUPPORTED'
        path.write_bytes(Q.encode(form))
        with self.assertRaises(ValueError): Q.verify(self.root, output)

    def test_extra_missing_output_and_path_escape_rejected(self):
        output = Q.prepare(self.root); (output / 'extra.json').write_bytes(b'{}')
        with self.assertRaises(ValueError): Q.verify(self.root, output)
        (output / 'extra.json').unlink(); (output / 'reviewer-B.json').unlink()
        with self.assertRaises(ValueError): Q.verify(self.root, output)
        with self.assertRaises(ValueError): Q.local(self.root, '../escape')
        with self.assertRaises(ValueError): Q.verify(self.root, self.root / 'target/other')

    def test_read_size_bound_and_strict_scalar_identity(self):
        path = self.root / Q.HASH_ONLY[0]; path.write_bytes(b'x' * (2 * 1024 * 1024 + 1))
        with self.assertRaises(ValueError): Q.read(self.root, Q.HASH_ONLY[0])
        with self.assertRaises(ValueError): Q.exact(False, 0)


if __name__ == '__main__':
    unittest.main()
