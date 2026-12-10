"""Fixed public evidence and failure contracts; optional strictly read-only MySQL."""
import copy
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import review_metadata_runtimes as review
from catalog_pool import CatalogError, digest


class RuntimeReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.context, cls.compiled, cls.expected = review.search.fixed_context()
        cls.data = review.packet(cls.context, cls.compiled)
        cls.snapshot = cls.context['bundle']['baseline'][1]

    def proofs(self):
        return [{'content_id': r['id'], 'target_field': review.coverage.TIME_FIELDS[r['type']],
                 'minutes': r[review.coverage.TIME_FIELDS[r['type']]], 'evidence': {'synthetic': True}}
                for r in self.snapshot['contents'] if r[review.coverage.TIME_FIELDS[r['type']]] is not None]

    def test_all_twenty_values_and_scope_are_recomputed_from_actual_evidence(self):
        expected = {59:156,76:120,117:101,136:129,156:111,177:176,190:100,199:121,257:78,268:92,359:103,
                    188:24,205:60,258:24,309:22,322:69,332:60,410:11,428:30,456:23}
        self.assertEqual(expected, {r['content_id']: r['minutes'] for r in self.data['candidates']})
        for row in self.data['candidates']:
            self.assertEqual('MOVIE_TOTAL' if row['media_type'] == 'MOVIE' else 'REPRESENTATIVE_EPISODE', row['scope'])
            self.assertIsNone(row['expected_existing'])
            self.assertEqual(64, len(row['response_sha256']))
        self.assertFalse(self.data['application_apply_supported'])
        self.assertEqual('NOT_PERFORMED', self.data['external_fact_check'])
        self.assertEqual('DECLARED_NOT_AUTHENTICATED', self.data['reviewer_identity'])

    def test_existing_three_and_empty_five_are_accounted_for_without_new_proposals(self):
        excluded = {r['content_id']: r for r in self.data['excluded_details']}
        self.assertEqual({45,47,53,78,405,441,466,476}, set(excluded))
        self.assertEqual([100,100,81], [excluded[i]['existing'] for i in [45,47,53]])
        self.assertTrue(all(excluded[i]['reason'] == 'EMPTY_EPISODE_RUNTIME' for i in [78,405,441,466,476]))

    def test_release_mutation_and_unsupported_scope_are_not_accepted(self):
        for mutate in ('minutes', 'active', 'scope'):
            compiled = copy.deepcopy(self.compiled)
            if mutate == 'active':
                compiled['candidate']['active'] = True
            else:
                entry = next(e for e in compiled['candidate']['entries'] if e['kind'] == 'RUNTIME')
                entry['reviewed_value'][mutate] = 999 if mutate == 'minutes' else 'SERIES_TOTAL'
            with self.subTest(mutation=mutate), self.assertRaises(CatalogError):
                review.packet(self.context, compiled)

    def test_source_identity_and_raw_duration_must_agree_with_reviewed_entry(self):
        for mutation in ('identity', 'duration', 'multi_tv', 'bool_movie'):
            ctx = copy.deepcopy(self.context)
            ident = 188 if mutation == 'multi_tv' else 156
            source = next(r for r in ctx['projected']['rows']['catalog_metadata_sources']
                          if r['content_id'] == ident and r['source_kind'] == 'detail')
            if mutation == 'identity':
                source['payload']['data']['returned_id'] += 1
            else:
                field = 'episode_run_time' if mutation == 'multi_tv' else 'runtime'
                source['payload']['data']['fields'][field]['value'] = {
                    'duration': 112, 'multi_tv': [24,48], 'bool_movie': True}[mutation]
            with self.subTest(mutation=mutation), self.assertRaises(CatalogError):
                review.packet(ctx, self.compiled)

    def test_excluded_empty_value_cannot_silently_become_a_new_duration(self):
        ctx = copy.deepcopy(self.context)
        source = next(r for r in ctx['projected']['rows']['catalog_metadata_sources']
                      if r['content_id'] == 78 and r['source_kind'] == 'detail')
        source['payload']['data']['fields']['episode_run_time']['value'] = [22]
        with self.assertRaises(CatalogError):
            review.packet(ctx, self.compiled)

    def test_complete_current_null_state_preserves_the_existing_twenty_one(self):
        before = digest(self.snapshot)
        result = review.validate_current(self.context, self.data, self.snapshot, self.proofs())
        self.assertEqual(20, result['MOVIE']['valid'])
        self.assertEqual(1, result['TV']['valid'])
        self.assertEqual(before, digest(self.snapshot))

    def test_current_value_mapping_type_schema_and_partial_fill_drift_fail_closed(self):
        for mutation in ('value', 'same_value_without_proof', 'mapping', 'type', 'schema', 'missing'):
            state = copy.deepcopy(self.snapshot)
            row = next(r for r in state['contents'] if r['id'] == 156)
            if mutation in ('value', 'same_value_without_proof'):
                row['runtime_minutes'] = 111 if mutation == 'same_value_without_proof' else 999
            elif mutation == 'mapping':
                next(r for r in state['sources'] if r['content_id'] == 156)['tmdb_id'] += 1
            elif mutation == 'type':
                row['type'] = 'TV'
            elif mutation == 'schema':
                state['schema']['columns'][0]['nullable'] = 'CHANGED'
            else:
                state['contents'].remove(row)
            with self.subTest(mutation=mutation), self.assertRaises(CatalogError):
                review.validate_current(self.context, self.data, state, self.proofs())

    def test_missing_duplicate_conflicting_and_candidate_provenance_block(self):
        for mutation in ('missing', 'duplicate', 'value', 'candidate'):
            rows = self.proofs()
            if mutation == 'missing': rows.pop()
            elif mutation == 'duplicate': rows[-1] = rows[0]
            elif mutation == 'value': rows[0]['minutes'] += 1
            else: rows.append({'content_id':156, 'target_field':'runtime_minutes', 'minutes':111})
            with self.subTest(mutation=mutation), self.assertRaises(CatalogError):
                review.validate_current(self.context, self.data, self.snapshot, rows)

    def folder(self):
        root = review.ROOT/'target/metadata-runtime-review-unit-tmp'
        root.mkdir(parents=True, exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=root)
        self.addCleanup(temp.cleanup)
        return Path(temp.name)

    def test_offline_path_never_constructs_database_and_does_not_overwrite_outputs(self):
        out = self.folder()/'offline'
        with patch.object(review, 'LocalCatalog') as db:
            report = review.run(out)
        db.assert_not_called()
        self.assertEqual('OFFLINE_VALIDATED_LIVE_NOT_CHECKED', report['gate'])
        self.assertIsNone(report['current_null_candidates'])
        before = (out/'report.json').read_bytes()
        with self.assertRaises(CatalogError): review.run(out)
        self.assertEqual(before, (out/'report.json').read_bytes())
        self.assertFalse((out/'execution.sql').exists())

    def test_live_drift_between_reads_produces_no_success_artifact_or_retry(self):
        out = self.folder()/'drift'
        with patch.object(review, 'live_state', side_effect=[{'state':1}, {'state':2}]) as read:
            with self.assertRaises(CatalogError): review.run(out, True, Mock())
        self.assertEqual(2, read.call_count)
        self.assertFalse(out.exists())

    def test_old_apply_loader_rejects_native_packet_instead_of_fabricating_legacy_evidence(self):
        out = self.folder()/'native'
        report = review.run(out)
        with self.assertRaises(CatalogError):
            review.legacy.load_review(out/'runtime-review.json', report['packet_sha256'], 20)

    def test_cli_withholds_database_error_details(self):
        with patch.object(review, 'run', side_effect=CatalogError('PRIVATE_SENTINEL')), patch('sys.stderr', new_callable=io.StringIO) as err:
            self.assertEqual(1, review.main(['--live', '--output', 'unused']))
        self.assertNotIn('PRIVATE_SENTINEL', err.getvalue())


@unittest.skipUnless(os.environ.get('METADATA_RUNTIME_READ_TEST') == 'true', 'Read-only local MySQL opt-in required')
class RuntimeReviewReadOnlyMysqlTest(unittest.TestCase):
    def test_actual_public_state_and_histories_match_with_only_read_statements(self):
        context, compiled, expected = review.search.fixed_context()
        data = review.packet(context, compiled)
        db = review.LocalCatalog(); original = db.run
        calls = []
        def read_only(sql):
            for statement in sql.split(';'):
                if statement.strip():
                    self.assertRegex(statement.strip(), r'\A(?:SELECT\b|SET (?:SESSION|TRANSACTION)\b|START TRANSACTION\b|ROLLBACK\b)')
            calls.append(1)
            return original(sql)
        with patch.object(db, 'run', side_effect=read_only):
            first = review.live_state(db, context, compiled, expected, data)
            self.assertEqual(first, review.live_state(db, context, compiled, expected, data))
        self.assertGreater(len(calls), 1)
        self.assertEqual(21, len(first['legacy_provenance']))
        self.assertEqual(468, len(first['runtime']['contents']))
        self.assertEqual(1048, sum(len(r) for r in first['metadata']['metadata']['raw']['metadata'].values()))
        self.assertEqual(1537, sum(len(r) for r in first['metadata']['metadata']['reviews']['rows']))


if __name__ == '__main__':
    unittest.main()
