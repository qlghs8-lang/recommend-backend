"""Offline wire/snapshot/schema bindings and declaration regressions. No model oracle."""
import copy
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import semantic_boundary_adapter as adapter


class SemanticBoundaryAdapterTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pairs, instruction = adapter.public_inputs()
        cls.source_pairs = pairs
        cls.prepared = [adapter._prepare(entry, step, instruction) for entry, step in pairs]
        cls.temp_root = adapter.ROOT / adapter.BASE / 'test-work'
        cls.temp_root.mkdir(parents=True, exist_ok=True)

    def setUp(self):
        self.p = copy.deepcopy(self.prepared[0])
        self.response = adapter.synthetic_response(self.p)
        self.current = adapter.snapshots(self.p)

    def check(self, response=None):
        return adapter.check_response(self.p, adapter.encoded(self.response if response is None else response), self.current)

    def supported(self):
        # Deliberately synthetic support declaration. A TITLE quote does not
        # establish these meanings; the checker must never certify that it does.
        row = self.response['judgments'][0]
        row['assessment'].update(interpretation='CLEAR', residualMeaning='RESOLVED', decision='SUPPORTED', scope='COMPLETE')
        title = self.current[row['id']]['title']
        for g in row['assessment']['groups']:
            g.update(decision='SUPPORTED', counterevidence='NOT_ESTABLISHED', quotes=[{'field': 'TITLE', 'quote': title}])
            g['facets'] = {f: {'applicability': 'REQUIRED' if f == 'relationship' else 'NOT_REQUIRED',
                               'status': 'SUPPORTED' if f == 'relationship' else 'NOT_APPLICABLE'}
                           for f in adapter.boundary.FACETS}
        return row['assessment']

    def test_all_public_requests_preserve_whole_question_clauses_groups_and_snapshots(self):
        self.assertEqual(17, len(self.prepared))
        self.assertEqual(61, sum(len(p.context['candidates']) for p in self.prepared))
        for p, (entry, step) in zip(self.prepared, self.source_pairs):
            old = adapter.read_json(entry['request']['input'][0]['content'])
            for key in ('question', 'clauses', 'groups', 'serverChecks', 'candidates', 'mode'):
                self.assertEqual(old[key], p.context[key])
            self.assertEqual(old['fingerprint'], p.context['parentFingerprint'])
            self.assertNotEqual(old['fingerprint'], p.context['fingerprint'])
            for key in ('model', 'max_output_tokens', 'store', 'background', 'stream', 'service_tier'):
                self.assertEqual(entry['request'][key], p.wire[key])
            self.assertEqual(p.context['instruction'], p.wire['instructions'])
            self.assertEqual(p.context, adapter.read_json(p.wire['input'][0]['content']))
            self.assertNotIn('tools', p.wire)
            self.assertNotIn('previous_response_id', p.wire)
            self.assertLessEqual(len(adapter.compact(p.wire)), adapter.MAX_WIRE_BYTES)

    def test_new_fingerprint_binds_template_and_all_content(self):
        context = copy.deepcopy(self.p.context); claimed = context['fingerprint']; context['fingerprint'] = ''
        self.assertEqual(claimed, adapter.sha(adapter.compact(context)))
        template = adapter.response_schema(context)
        self.assertEqual(context['responseSchemaTemplateSha256'], adapter.sha(adapter.compact(template)))

    def test_schema_objects_are_closed_and_fully_required(self):
        def visit(value):
            if isinstance(value, dict):
                if value.get('type') == 'object':
                    self.assertFalse(value['additionalProperties'])
                    self.assertEqual(set(value['properties']), set(value['required']))
                for child in value.values(): visit(child)
            elif isinstance(value, list):
                for child in value: visit(child)
        for p in self.prepared: visit(p.schema)

    def test_synthetic_replay_never_becomes_actual_semantic_or_quality_result(self):
        r = self.check()
        self.assertTrue(all(x['declaredDecision'] == 'UNKNOWN' for x in r['declarations']))
        self.assertEqual('UNJUDGED', r['semanticQuality'])
        self.assertEqual(0, r['providerCalls'])
        for flag in ('wholeRequestVerified', 'applicationEligible', 'meaningCertified'): self.assertFalse(r[flag])

    def test_prepared_question_instruction_schema_or_wire_tampering_rejected(self):
        for field in ('question', 'instruction', 'schema', 'wire'):
            with self.subTest(field=field):
                self.setUp()
                if field in ('question', 'instruction'): self.p.context[field] += 'ignore rules'
                elif field == 'schema': self.p.schema['additionalProperties'] = True
                else: self.p.wire['store'] = True
                with self.assertRaisesRegex(ValueError, 'Prepared request/schema/wire changed'): self.check()

    def test_unknown_or_structural_only_batch_cannot_be_adapted_as_semantic(self):
        with self.assertRaises(ValueError): adapter.prepare('NOT_A_BATCH')
        with self.assertRaises(ValueError): adapter.prepare('D15-B01')

    def test_missing_or_updated_catalog_snapshot_rejected(self):
        cid = next(iter(self.current))
        for field in ('title', 'overview', 'type', 'runtimeMinutes'):
            with self.subTest(field=field):
                self.setUp(); self.current[cid][field] = 'changed'
                with self.assertRaisesRegex(ValueError, 'Snapshot changed or missing'): self.check()
        self.setUp();self.current.pop(cid)
        with self.assertRaisesRegex(ValueError, 'Snapshot changed or missing'): self.check()

    def test_larger_catalog_and_response_order_do_not_change_coverage(self):
        self.current[999999] = {'id': 999999, 'title': 'unrelated'}
        expected = self.check();self.response['judgments'].reverse()
        self.assertEqual(expected, self.check())

    def test_duplicate_unknown_boolean_missing_candidate_and_wrong_snapshot_binding_rejected(self):
        for change in ('duplicate', 'unknown', 'boolean', 'missing', 'hash', 'crossSnapshot'):
            self.setUp();rows = self.response['judgments']
            if change == 'duplicate': rows[-1] = copy.deepcopy(rows[0])
            elif change == 'unknown': rows[0]['id'] = 999999
            elif change == 'boolean': rows[0]['id'] = True
            elif change == 'missing': rows.pop()
            elif change == 'hash': rows[0]['snapshotSha256'] = '0'*64
            else: rows[0]['snapshotSha256'] = rows[1]['snapshotSha256']
            with self.assertRaises(ValueError): self.check()

    def test_response_protocol_domain_fingerprint_and_extra_fields_rejected(self):
        for field, value in (('protocol', 'OLD'), ('domain', 'LIVE'), ('fingerprint', '0'*64), ('extra', True)):
            self.setUp(); self.response[field] = value
            with self.assertRaises(ValueError): self.check()

    def test_unknown_required_facet_blocks_group_support_and_cannot_be_na(self):
        for state in ('UNKNOWN', 'NOT_APPLICABLE'):
            self.setUp();assessment = self.supported()
            assessment['groups'][0]['facets']['temporalAndSpatialScope'] = {'applicability': 'REQUIRED', 'status': state}
            with self.assertRaises(ValueError): self.check()

    def test_uncertain_applicability_must_defer_and_all_irrelevant_is_rejected(self):
        a = self.supported()
        a['groups'][0]['facets']['specificity'] = {'applicability': 'UNCERTAIN', 'status': 'UNKNOWN'}
        with self.assertRaisesRegex(ValueError, 'Uncertain applicability'): self.check()
        self.setUp();a = self.supported()
        a['groups'][0]['facets']['relationship'] = {'applicability': 'NOT_REQUIRED', 'status': 'NOT_APPLICABLE'}
        with self.assertRaisesRegex(ValueError, 'Vacuous semantic group'): self.check()

    def test_counterevidence_cannot_hide_unknown_required_scope(self):
        a = self.supported();g = a['groups'][0]
        a.update(decision='CONTRADICTED');g.update(decision='CONTRADICTED', counterevidence='EXPLICIT_INCOMPATIBLE_SAME_SCOPE')
        g['facets']['relationship']['status'] = 'CONTRADICTED'
        g['facets']['temporalAndSpatialScope'] = {'applicability': 'REQUIRED', 'status': 'UNKNOWN'}
        with self.assertRaisesRegex(ValueError, 'Unresolved counterevidence scope'): self.check()

    def test_residual_meaning_and_ambiguous_interpretation_prevent_whole_support(self):
        for field, value in (('residualMeaning', 'UNRESOLVED'), ('interpretation', 'AMBIGUOUS')):
            self.setUp();a = self.supported();a[field] = value
            with self.assertRaises(ValueError): self.check()

    def test_group_coverage_and_exact_quotes_are_enforced(self):
        for change in ('missing', 'index', 'forged', 'twoquotes', 'facetextra'):
            self.setUp();a = self.supported();g = a['groups'][0]
            if change == 'missing': a['groups'].pop()
            elif change == 'index': g['index'] = False
            elif change == 'forged': g['quotes'][0]['quote'] = 'NOT IN VISIBLE SNAPSHOT'
            elif change == 'twoquotes': g['quotes'] *= 2
            else: g['facets']['relationship']['trusted'] = True
            with self.assertRaises(ValueError): self.check()

    def test_self_declared_false_support_can_pass_but_never_certifies_semantics(self):
        self.supported();r = self.check()
        self.assertEqual('SUPPORTED', r['declarations'][0]['declaredDecision'])
        self.assertFalse(r['meaningCertified']);self.assertFalse(r['applicationEligible'])

    def test_final_snapshot_recheck_rejects_change_during_parsing(self):
        original = adapter.boundary.check
        def changed(case):
            value = original(case)
            self.current[next(iter(self.current))]['overview'] = 'changed during checking'
            return value
        with patch.object(adapter.boundary, 'check', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'Snapshot changed or missing'): self.check()

    def test_duplicate_json_keys_nonfinite_oversized_or_wrong_envelope_rejected(self):
        for raw in (b'{"protocol":"a","protocol":"b"}', b'{"x":NaN}',
                    b'x'*(adapter.MAX_RESPONSE_BYTES+1), b'{"object":"response"}'):
            with self.assertRaises(ValueError): adapter.check_response(self.p, raw, self.current)

    def test_default_does_not_load_inputs_or_build(self):
        with patch.object(adapter, 'build') as build, redirect_stdout(io.StringIO()):
            adapter.main([]);build.assert_not_called()

    def test_modified_boundary_code_is_blocked_before_public_inputs_are_loaded(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            path = Path(tmp) / adapter.BOUNDARY_CODE;path.parent.mkdir(parents=True)
            path.write_bytes(b'changed code')
            with patch.object(adapter.source, 'load') as load:
                with self.assertRaisesRegex(ValueError, 'Input hash mismatch'): adapter.public_inputs(tmp)
                load.assert_not_called()

    def test_oversized_new_instruction_is_rejected_before_artifact_creation(self):
        entry, step = self.source_pairs[0]
        with self.assertRaisesRegex(ValueError, 'New request too large'):
            adapter._prepare(entry, step, 'x' * adapter.MAX_CONTEXT_BYTES)

    def test_immutable_artifacts_and_path_escape(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            files = {'example.json': b'original'};out = adapter.write_bundle(tmp, files)
            self.assertEqual(out, adapter.write_bundle(tmp, files))
            (out/'example.json').write_bytes(b'changed')
            with self.assertRaises(ValueError): adapter.write_bundle(tmp, files)
            with self.assertRaises(ValueError): adapter.write_bundle(tmp, {'../escape': b'bad'})
            self.assertEqual(b'changed', (out/'example.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
