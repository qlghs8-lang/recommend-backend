"""Grounding/authority/coverage tests, not tests that certify semantic labels as truth."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compare_phrase_semantic_review as audit


class PhraseSemanticReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = audit.load()
        cls.summary = audit.compare(*cls.inputs)

    def test_complete_review_is_separate_from_human_or_service_authority(self):
        review = self.inputs[2]
        self.assertEqual(177, len(review['judgments']))
        self.assertEqual('CODEX_PROVISIONAL_COMPLETE', review['status'])
        self.assertEqual('UNJUDGED', self.summary['semanticQuality'])
        self.assertEqual(0, self.summary['independentHumanReviews'])
        self.assertFalse(self.summary['applicationEligible'])
        self.assertFalse(self.summary['independentGold'])
        self.assertFalse(self.summary['fullCatalogRecallMeasured'])

    def test_human_independence_blindness_or_application_claim_is_rejected(self):
        for key, value in {'reviewerKind': 'HUMAN', 'independentReviewDeclared': True,
                           'blindReview': True, 'independentHumanReviews': 1,
                           'applicationEligible': True, 'semanticQuality': 'PASSED'}.items():
            packet, provenance, review, _ = copy.deepcopy(self.inputs)
            review[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                audit.validate(packet, provenance, review)

    def test_missing_duplicate_or_wrong_pair_is_rejected(self):
        for mode in ('missing', 'duplicate', 'content', 'snapshot', 'packet'):
            packet, provenance, review, _ = copy.deepcopy(self.inputs)
            if mode == 'missing':
                review['judgments'].pop()
            elif mode == 'duplicate':
                review['judgments'][1] = copy.deepcopy(review['judgments'][0])
            elif mode == 'content':
                review['judgments'][0]['contentId'] = 999999
            elif mode == 'snapshot':
                review['judgments'][0]['publicSnapshotSha256'] = '0' * 64
            else:
                review['packetSha256'] = '0' * 64
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                audit.validate(packet, provenance, review)

    def test_quotes_require_exact_visible_substrings_and_explanations(self):
        for mode in ('invented', 'normalized', 'empty', 'field', 'explanation'):
            packet, provenance, review, _ = copy.deepcopy(self.inputs)
            q = review['judgments'][0]['requestEvidence'][0]
            if mode == 'invented':
                q['quote'] = '선수의 팀 합류를 원문이 보장한다'
            elif mode == 'normalized':
                q['quote'] = q['quote'].replace(' ', '')
            elif mode == 'empty':
                q['quote'] = ''
            elif mode == 'field':
                q['field'] = 'PRIVATE_PROFILE'
            else:
                q['explanation'] = ''
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                audit.validate(packet, provenance, review)

    def test_full_only_text_cannot_be_used_as_current_visible_support(self):
        packet, provenance, review, _ = copy.deepcopy(self.inputs)
        pair = next(p for p in packet['pairs'] if p['pairId'] == 'P0030')
        row = next(r for r in review['judgments'] if r['pairId'] == 'P0030')
        tail = pair['fullPublic']['overview'][400:440]
        self.assertNotIn(tail, pair['visible']['overview'])
        row['groups'][0]['visibleQuotes'][0]['quote'] = tail
        with self.assertRaisesRegex(ValueError, 'exact source'):
            audit.validate(packet, provenance, review)

    def test_supported_judgment_must_resolve_all_required_groups_and_extraction_issue(self):
        for mode in ('omitted', 'unresolved', 'extraction', 'full_only'):
            packet, provenance, review, _ = copy.deepcopy(self.inputs)
            row = next(r for r in review['judgments'] if r['pairId'] == 'P0061')
            if mode == 'omitted':
                row['groups'].pop()
            elif mode == 'unresolved':
                row['groups'][1]['relationshipAndNegation'] = 'UNKNOWN'
            elif mode == 'extraction':
                row['extractionIssue'] = 'Unresolved request scope'
            else:
                row['groups'][1]['visibleEvidence'] = 'INSUFFICIENT'
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                audit.validate(packet, provenance, review)

    def test_missing_unknown_reason_and_invalid_enum_are_rejected(self):
        for field, value in (('cannotJudgeReason', None), ('overall', 'FALSE_POSITIVE')):
            packet, provenance, review, _ = copy.deepcopy(self.inputs)
            review['judgments'][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                audit.validate(packet, provenance, review)

    def test_snapshot_genres_or_duration_cannot_be_hidden_by_semantic_label(self):
        packet = self.inputs[0]
        cases = {c['caseId']: c for c in packet['cases']}
        pair = copy.deepcopy(next(p for p in packet['pairs'] if p['caseId'] == 'D15'))
        pair['visible']['genres'] += ',horror'
        self.assertFalse(audit.snapshot_matches(cases['D15'], pair))
        pair = copy.deepcopy(next(p for p in packet['pairs'] if p['caseId'] == 'D17'))
        for duration in (None, True, 31, 0):
            pair['visible']['episode_runtime_minutes'] = duration
            self.assertFalse(audit.snapshot_matches(cases['D17'], pair))
        pair['visible']['episode_runtime_minutes'] = 24
        self.assertTrue(audit.snapshot_matches(cases['D17'], pair))

    def test_post_output_counts_do_not_mix_controls_or_count_three_strategy_occurrences_as_three_pairs(self):
        summary = self.summary
        self.assertEqual(177, summary['allPairs']['pairCount'])
        self.assertEqual(141, summary['semanticPairs']['pairCount'])
        self.assertEqual(36, summary['baselineControlsOnly']['pairCount'])
        # Recompute each count from explicit recorded IDs, without prescribing meaning labels.
        judgments = {r['pairId']: r for r in self.inputs[2]['judgments']}
        for row in [summary['allPairs'], summary['semanticPairs'], *summary['policies'].values()]:
            self.assertEqual(row['pairCount'], sum(row['labelCounts'].values()))
            self.assertTrue(all(judgments[p]['overall'] == audit.SUPPORT for p in row['provisionalSupportPairIds']))
            self.assertEqual(len(set(row['provisionalSupportPairIds'])), len(row['provisionalSupportPairIds']))
        self.assertEqual([80, 122, 84], [r['pairCount'] for r in summary['policies'].values()])
        self.assertEqual([0, 42, 4], [r['outsideOriginalSqlGate']['pairCount'] for r in summary['policies'].values()])

    def test_each_gain_or_displacement_has_a_recorded_pair_label(self):
        judgments = {r['pairId'] for r in self.inputs[2]['judgments']}
        for policy in self.summary['policies'].values():
            for category in ('outsideOriginalSqlGate', 'newToBaseline', 'displacedBaseline'):
                self.assertTrue(set(policy[category]['provisionalSupportPairIds']) <= judgments)
        self.assertEqual(['D01', 'D16', 'D20'], [c['caseId'] for c in self.summary['cases'] if c['pairCount'] == 0])
        self.assertIn('D22', self.summary['skipped'])

    def test_pins_reject_edits_before_parsing_or_accessing_other_inputs(self):
        with tempfile.TemporaryDirectory(dir=audit.ROOT / 'target') as directory:
            root = Path(directory)
            path = root / audit.REVIEW
            path.parent.mkdir(parents=True)
            path.write_bytes(b'{}')
            with patch.object(audit, 'parse', side_effect=AssertionError('Must not parse')):
                with self.assertRaisesRegex(ValueError, 'Pinned input changed'):
                    audit.load(root)

    def test_labels_are_inputs_and_comparison_does_not_rewrite_any_judgment(self):
        inputs = copy.deepcopy(self.inputs)
        audit.compare(*inputs)
        self.assertEqual(self.inputs, inputs)
        reversed_review = copy.deepcopy(self.inputs[2])
        reversed_review['judgments'].reverse()
        with self.assertRaises(ValueError):
            audit.validate(self.inputs[0], self.inputs[1], reversed_review)

    def test_judgment_viewer_escapes_catalog_and_reason_text(self):
        packet, _, review, _ = copy.deepcopy(self.inputs)
        packet['pairs'][0]['visible']['title'] = '<script>bad()</script>'
        review['judgments'][0]['requestLevelReason'] = '<img src=x onerror=bad()>'
        result = audit.render(packet, review, self.summary).decode('utf-8')
        self.assertNotIn('<script>', result)
        self.assertNotIn('<img ', result)
        self.assertIn('&lt;script&gt;', result)
        self.assertEqual(177, result.count('<article '))


if __name__ == '__main__':
    unittest.main()
