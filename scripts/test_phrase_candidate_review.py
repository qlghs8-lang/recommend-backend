"""Review scope/grounding, Unicode, non-labeling and artifact preservation contracts."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare_phrase_candidate_review as review


class PhraseCandidateReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = review.load()
        cls.artifacts = review.build(*cls.inputs)

    def test_exact_union_includes_every_policy_baseline_and_displaced_control(self):
        expected = set()
        for observation in self.inputs[1]['observations']:
            expected.update((observation['caseId'], i) for i in observation['baselineIds'])
            expected.update((observation['caseId'], p['id']) for p in observation['result']['proposals'])
        pairs = self.artifacts['packet.json']['pairs']
        self.assertEqual(expected, {(p['caseId'], p['contentId']) for p in pairs})
        self.assertEqual(177, len(pairs))
        self.assertEqual(177, len({p['pairId'] for p in pairs}))
        summary = self.artifacts['summary.json']
        self.assertEqual((141, 36, 43, 54, 134), tuple(summary[k] for k in
                         ('semanticGroupPairs', 'baselineControlPairs', 'outsideOriginalSqlGatePairs',
                          'baselineOnlyPairs', 'uniqueContentCount')))

    def test_empty_and_nonsemantic_cases_and_historical_skips_are_preserved(self):
        cases = {c['caseId']: c for c in self.artifacts['packet.json']['cases']}
        self.assertEqual(['D01', 'D16', 'D20'], self.artifacts['summary.json']['emptyCaseIds'])
        for cid in ('D12', 'D13', 'D15'):
            self.assertEqual([], cases[cid]['requiredSemanticGroups'])
            self.assertEqual('BASELINE_CONTROL_NO_REQUIRED_GROUPS', cases[cid]['scope'])
            self.assertEqual(12, cases[cid]['candidateCount'])
        self.assertEqual(self.inputs[1]['skipped'], self.artifacts['packet.json']['skipped'])
        self.assertIn('D22', self.artifacts['packet.json']['skipped'])

    def test_every_snapshot_is_exact_public_source_and_correct_visible_window(self):
        rows = {r['id']: r for r in self.inputs[0]['rows']}
        for p in self.artifacts['packet.json']['pairs']:
            source = {k: rows[p['contentId']][k] for k in review.PUBLIC_FIELDS}
            self.assertEqual(source, p['fullPublic'])
            self.assertEqual(review.sha(review.encoded(source)), p['publicSnapshotSha256'])
            self.assertEqual((source['overview'] or '')[:400], p['visible']['overview'])

    def test_non_bmp_window_retains_exactly_400_code_points_and_duration_policy(self):
        row = copy.deepcopy(self.inputs[0]['rows'][0])
        row.update(title='😀' * 199 + '주제' + 'x', overview='😀' * 399 + '해양' + 'x',
                   runtime_minutes=True, episode_runtime_minutes=1441)
        v = review.visible(row)
        self.assertEqual('😀' * 199 + '주', v['title'])
        self.assertEqual('😀' * 399 + '해', v['overview'])
        self.assertEqual(400, len(v['overview']))
        self.assertIsNone(v['runtime_minutes'])
        self.assertIsNone(v['episode_runtime_minutes'])

    def test_review_forms_are_blank_packet_bound_and_do_not_imply_independence(self):
        packet = self.artifacts['packet.json']
        digest = review.sha(review.encoded(packet))
        for slot in ('A', 'B'):
            form = self.artifacts['reviewer-' + slot + '.json']
            self.assertEqual(digest, form['packetSha256'])
            self.assertEqual('UNFILLED', form['status'])
            for key in ('reviewerIdentity', 'reviewerKind', 'independentReviewDeclared'):
                self.assertIsNone(form[key])
            self.assertEqual([p['pairId'] for p in packet['pairs']], [j['pairId'] for j in form['judgments']])
            for judgment in form['judgments']:
                self.assertIsNone(judgment['overall'])
                self.assertIsNone(judgment['structuralFacts'])
                for group in judgment['groups']:
                    self.assertTrue(all(group[k] is None for k in review.RUBRIC['dimensions'] if k in group))
                    self.assertEqual([], group['visibleQuotes'])
                    self.assertEqual([], group['fullTextOnlyQuotes'])
        self.assertFalse(packet['applicationEligible'])
        self.assertEqual('UNJUDGED', packet['semanticQuality'])
        self.assertEqual(0, packet['independentHumanReviews'])

    def test_rank_strategy_and_lexical_signals_are_separate_from_review_packet(self):
        neutral = review.encoded(self.artifacts['packet.json']).decode('utf-8')
        for term in ('baselineRank', 'outsideOriginalSqlGate', 'originalVisibleLiteralGateMatches',
                     'normalizedToken', 'weightedTokenMatches'):
            self.assertNotIn('"' + term + '"', neutral)
        provenance = self.artifacts['provenance.json']
        self.assertEqual(177, len(provenance['pairs']))
        self.assertTrue(any(r['proposals'] for r in provenance['pairs']))

    def test_input_order_does_not_change_pair_ids_or_artifact_bytes(self):
        fixture, comparison, manifest = copy.deepcopy(self.inputs)
        fixture['rows'].reverse()
        fixture['cases'].reverse()
        comparison['observations'].reverse()
        manifest['baseline'].reverse()
        self.assertEqual(review.encoded(self.artifacts), review.encoded(review.build(fixture, comparison, manifest)))

    def test_missing_duplicate_or_changed_baseline_observations_fail_closed(self):
        for change in ('missing', 'duplicate', 'baseline', 'strategy'):
            fixture, comparison, manifest = copy.deepcopy(self.inputs)
            if change == 'missing':
                comparison['observations'].pop()
            elif change == 'duplicate':
                comparison['observations'].append(copy.deepcopy(comparison['observations'][0]))
            elif change == 'baseline':
                comparison['observations'][0]['baselineIds'] = [33]
            else:
                comparison['observations'][0]['strategy'] = 'UNREVIEWED_POLICY'
            with self.subTest(change=change), self.assertRaises(ValueError):
                review.build(fixture, comparison, manifest)

    def test_signal_cannot_claim_another_or_truncated_public_field(self):
        fixture, comparison, manifest = copy.deepcopy(self.inputs)
        proposal = next(p for o in comparison['observations'] for p in o['result']['proposals'] if p['signals'])
        proposal['signals'][0]['originalQuote'] += ' fabricated'
        with self.assertRaisesRegex(ValueError, 'Unanchored'):
            review.build(fixture, comparison, manifest)

    def test_hash_mismatch_is_rejected_before_json_parsing(self):
        with tempfile.TemporaryDirectory(dir=review.ROOT / 'target') as directory:
            root = Path(directory)
            path = root / next(iter(review.PINS))
            path.parent.mkdir(parents=True)
            path.write_bytes(b'{}')
            with patch.object(review, 'read_json', side_effect=AssertionError('Must not parse')):
                with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                    review.load(root)

    def test_reserved_validation_is_hashed_but_never_parsed(self):
        original = review.read_json
        parsed = []
        def track(data):
            parsed.append(review.sha(data))
            return original(data)
        with patch.object(review, 'read_json', side_effect=track):
            review.load()
        self.assertEqual([review.PINS[p] for p in (review.FIXTURE, review.COMPARISON, review.MANIFEST)], parsed)
        self.assertNotIn(self.inputs[0]['reserved_validation_sha256'], parsed)

    def test_static_html_escapes_untrusted_content_and_has_no_active_or_remote_assets(self):
        packet = copy.deepcopy(self.artifacts['packet.json'])
        payload = '<img src="https://invalid.test" onerror="alert(1)"><script>evil()</script>'
        packet['cases'][0]['question'] = payload
        packet['pairs'][0]['visible']['title'] = payload
        rendered = review.render(packet).decode('utf-8')
        self.assertNotIn('<script>', rendered)
        self.assertNotIn('<img ', rendered)
        self.assertIn('&lt;script&gt;', rendered)
        self.assertIn("default-src 'none'", rendered)
        self.assertEqual(177, rendered.count('<article>'))

    def test_artifacts_reproduce_checksums_and_existing_reviewer_work_is_never_overwritten(self):
        with tempfile.TemporaryDirectory(dir=review.ROOT / 'target') as directory:
            output = Path(directory) / 'new'
            review.write(output, self.artifacts)
            checksums = json.loads((output / 'checksums.json').read_bytes())
            self.assertEqual(6, len(checksums))
            for name, digest in checksums.items():
                self.assertEqual(digest, review.sha((output / name).read_bytes()))
            protected = output / 'reviewer-A.json'
            protected.write_bytes(b'human work')
            with self.assertRaisesRegex(ValueError, 'already exists'):
                review.write(output, self.artifacts)
            self.assertEqual(b'human work', protected.read_bytes())

    def test_duplicate_keys_and_nonfinite_json_are_rejected(self):
        for data in (b'{"id":1,"id":2}', b'{"id":NaN}', b'{} {}'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                review.read_json(data)


if __name__ == '__main__':
    unittest.main()
