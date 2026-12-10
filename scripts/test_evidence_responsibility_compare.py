"""Synthetic-only rejection, quote fidelity, sealing and uncertainty regressions."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import compare_evidence_responsibility_review as review


class EvidenceResponsibilityCompareTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets, cls.manifest = review.load_packets()
        cls.temp_root = review.ROOT / review.BASE / 'test-work'
        cls.temp_root.mkdir(parents=True, exist_ok=True)

    def setUp(self):
        self.raw, self.attestation, self.labels = review.synthetic_inputs(self.packets)
        self.forms = {s: review.read_json(self.raw[s]) for s in review.SLOTS}

    def reseal(self, domain='TEST_SYNTHETIC'):
        self.raw = {s: review.encoded(self.forms[s]) for s in review.SLOTS}
        a = review.read_json(self.attestation)
        a['domain'] = domain
        for s in review.SLOTS:
            a['reviewers'][s].update(reviewerIdentity=self.forms[s]['reviewerIdentity'],
                                    returnedFormSha256=review.sha(self.raw[s]), packetSha256=self.forms[s]['packetSha256'])
        self.attestation = review.encoded(a)

    def run_comparison(self):
        return review.compare(self.packets, self.raw, self.attestation, 'TEST_SYNTHETIC', lambda: self.labels)

    def assert_rejected_before_model(self):
        loader = Mock(return_value=self.labels)
        with self.assertRaises((ValueError, KeyError, TypeError)):
            review.compare(self.packets, self.raw, self.attestation, 'TEST_SYNTHETIC', loader)
        loader.assert_not_called()

    def supported(self, slot, index=0):
        j = self.forms[slot]['judgments'][index]
        row = next(r for r in self.packets[slot]['pairs'] if r['pairId'] == j['pairId'])
        quote = {'field': 'TITLE', 'quote': row['visible']['title'], 'explanation': 'SYNTHETIC format example, not semantic proof'}
        j.update(overall='SUPPORTED', scope='COMPLETE', quotes=[quote])
        for g in j['groups']:
            g.update(decision='SUPPORTED', relationshipAndNegation='SUPPORTED', temporalAndSpatialScope='SUPPORTED',
                     centrality='CENTRAL', quotes=[copy.deepcopy(quote)])
        return j

    def test_synthetic_full_scope_remains_zero_humans_and_unjudged(self):
        r = self.run_comparison()
        self.assertEqual((61, 60, 1), (r['semanticPairs'], r['resolvedPairs'], r['unresolvedPairs']))
        self.assertEqual({'numerator': 60, 'denominator': 61}, r['overallAgreement'])
        self.assertEqual(0, r['independentHumanReviews'])
        self.assertEqual('UNJUDGED', r['semanticQuality'])
        self.assertEqual('SYNTHETIC_COMPARISON_ONLY', r['status'])
        for key in ('meaningCertified', 'wholeRequestVerified', 'applicationEligible', 'quoteEntailmentAutomaticallyVerified'):
            self.assertIs(r[key], False)

    def test_original_blank_forms_cannot_be_counted_as_reviews(self):
        for s in review.SLOTS:
            self.raw[s] = (review.ROOT / review.packet_source.OUTPUT / ('reviewer-' + s) / 'form.json').read_bytes()
        self.assert_rejected_before_model()

    def test_packet_protocol_slot_hash_and_status_drift_rejected(self):
        for key, value in [('packetSha256', '0' * 64), ('slot', 'B'), ('protocol', 'OLD'), ('status', 'UNFILLED')]:
            with self.subTest(key=key):
                self.setUp()
                self.forms['A'][key] = value
                self.reseal()
                self.assert_rejected_before_model()

    def test_missing_duplicate_unknown_pairs_rejected_but_order_is_irrelevant(self):
        for change in ('missing', 'duplicate', 'unknown'):
            with self.subTest(change=change):
                self.setUp()
                js = self.forms['A']['judgments']
                if change == 'missing':
                    js.pop()
                elif change == 'duplicate':
                    js[-1] = copy.deepcopy(js[0])
                else:
                    js[-1]['pairId'] = 'outside-packet'
                self.reseal()
                self.assert_rejected_before_model()
        self.setUp()
        expected = self.run_comparison()['pairs']
        self.forms['A']['judgments'].reverse()
        self.reseal()
        self.assertEqual(expected, self.run_comparison()['pairs'])

    def test_group_coverage_indexes_unknown_enums_and_extra_fields_rejected(self):
        for change in ('missing', 'boolean', 'unknownIndex', 'extra', 'badEnum'):
            with self.subTest(change=change):
                self.setUp()
                j = self.forms['A']['judgments'][0]
                if change == 'missing':
                    j['groups'].pop()
                elif change == 'boolean':
                    j['groups'][0]['index'] = False
                elif change == 'unknownIndex':
                    j['groups'][0]['index'] = 999
                elif change == 'extra':
                    j['modelGold'] = 'SUPPORTED'
                else:
                    j['groups'][0]['centrality'] = 'CERTAIN'
                self.reseal()
                self.assert_rejected_before_model()

    def test_support_quotes_must_be_exact_and_not_genres_only_or_duplicates(self):
        for change in ('forged', 'genreOnly', 'duplicate', 'noExplanation', 'outsideField'):
            with self.subTest(change=change):
                self.setUp()
                j = self.supported('A')
                q = j['quotes'][0]
                if change == 'forged':
                    q['quote'] = 'SYNTHETIC FORGED EVIDENCE OUTSIDE VISIBLE SOURCE'
                elif change == 'genreOnly':
                    row = next(r for r in self.packets['A']['pairs'] if r['pairId'] == j['pairId'])
                    q.update(field='GENRES', quote=row['visible']['genres'])
                elif change == 'duplicate':
                    j['quotes'].append(copy.deepcopy(q))
                elif change == 'noExplanation':
                    q['explanation'] = ' '
                else:
                    q['field'] = 'FULL_OVERVIEW'
                self.reseal()
                self.assert_rejected_before_model()

    def test_whole_support_rejects_unresolved_extraction_scope_groups_or_residual(self):
        for change in ('extraction', 'structural', 'scope', 'residual', 'groupDecision', 'groupScope'):
            with self.subTest(change=change):
                self.setUp()
                j = self.supported('A')
                if change == 'extraction':
                    j['extractionIssue']['status'] = 'ISSUE'
                elif change == 'structural':
                    j['structuralConcern']['status'] = 'ISSUE'
                elif change == 'scope':
                    j['scope'] = 'UNCERTAIN'
                elif change == 'residual':
                    j['residualMeaning']['status'] = 'UNRESOLVED'
                elif change == 'groupDecision':
                    j['groups'][0]['decision'] = 'INSUFFICIENT_EVIDENCE'
                else:
                    j['groups'][0]['temporalAndSpatialScope'] = 'UNKNOWN'
                self.reseal()
                self.assert_rejected_before_model()

    def test_valid_synthetic_support_and_contradiction_are_format_checks_not_entailment(self):
        self.supported('A')
        j = self.supported('A', 1)
        j['overall'] = 'CONTRADICTED'
        j['groups'][0]['decision'] = 'CONTRADICTED'
        self.reseal()
        report = self.run_comparison()
        self.assertEqual(61, report['semanticPairs'])
        self.assertFalse(report['quoteEntailmentAutomaticallyVerified'])
        self.assertEqual('UNJUDGED', report['semanticQuality'])

    def test_contradiction_requires_quotes_and_cannot_be_ignored_overall(self):
        for change in ('noOverallQuote', 'noGroupQuote', 'ignoredGroup'):
            with self.subTest(change=change):
                self.setUp()
                j = self.supported('A')
                j['overall'] = 'CONTRADICTED'
                j['groups'][0]['decision'] = 'CONTRADICTED'
                if change == 'noOverallQuote':
                    j['quotes'] = []
                elif change == 'noGroupQuote':
                    j['groups'][0]['quotes'] = []
                else:
                    j['overall'] = 'INSUFFICIENT_EVIDENCE'
                self.reseal()
                self.assert_rejected_before_model()

    def test_exposure_or_nonboolean_independence_and_incomplete_metadata_block_comparison(self):
        for change in ('modelSeen', 'peerSeen', 'externalUsed', 'numericBoolean', 'noIdentity', 'noTime', 'noTimezone', 'noReason'):
            with self.subTest(change=change):
                self.setUp()
                f = self.forms['A']
                if change == 'modelSeen':
                    f['priorExposure']['modelOrCodexLabelsSeen'] = True
                elif change == 'peerSeen':
                    f['priorExposure']['otherReviewerAnswersSeen'] = True
                elif change == 'externalUsed':
                    f['priorExposure']['externalEvidenceUsed'] = True
                elif change == 'numericBoolean':
                    f['independentReviewDeclared'] = 1
                elif change == 'noIdentity':
                    f['reviewerIdentity'] = ' '
                elif change == 'noTime':
                    f['completedAt'] = None
                elif change == 'noTimezone':
                    f['completedAt'] = '2026-11-29T00:00:00'
                else:
                    f['judgments'][0]['reason'] = None
                self.reseal()
                self.assert_rejected_before_model()

    def test_coordinator_hash_confirmation_and_distinct_identities_required(self):
        for change in ('seal', 'notConfirmed', 'exposed', 'premature', 'sameIdentity'):
            with self.subTest(change=change):
                self.setUp()
                a = review.read_json(self.attestation)
                if change == 'seal':
                    a['reviewers']['A']['returnedFormSha256'] = '0' * 64
                elif change == 'notConfirmed':
                    a['distinctHumansConfirmed'] = False
                elif change == 'exposed':
                    a['reviewers']['A']['unexposedConfirmed'] = False
                elif change == 'premature':
                    a['confirmedAt'] = '2026-11-28T00:00:00Z'
                else:
                    self.forms['B']['reviewerIdentity'] = '  synthetic-a  '
                    self.reseal()
                    self.assert_rejected_before_model()
                    continue
                self.attestation = review.encoded(a)
                self.assert_rejected_before_model()

    def test_synthetic_domain_cannot_enter_real_comparison_and_archival_precedes_model(self):
        loader = Mock(return_value=self.labels)
        with self.assertRaises(ValueError):
            review.compare(self.packets, self.raw, self.attestation, 'HUMAN_REVIEW', loader, Mock())
        loader.assert_not_called()
        # In-memory protocol test only: never written as actual human returns.
        for f in self.forms.values():
            f['reviewerKind'] = 'HUMAN'
        self.reseal('HUMAN_REVIEW')
        with self.assertRaises(ValueError):
            review.compare(self.packets, self.raw, self.attestation, 'HUMAN_REVIEW', loader)
        events = []
        def seal(raw, attestation):
            self.assertEqual(self.raw, raw)
            self.assertEqual(self.attestation, attestation)
            events.append('seal')
        def model():
            events.append('model')
            return self.labels
        result = review.compare(self.packets, self.raw, self.attestation, 'HUMAN_REVIEW', model, seal)
        self.assertEqual(['seal', 'model'], events)
        self.assertEqual('COORDINATOR_ATTESTED_NOT_AUTHENTICATED', result['independenceStatus'])
        self.assertFalse(result['meaningCertified'])

    def test_archival_failure_blocks_model_loader(self):
        for f in self.forms.values():
            f['reviewerKind'] = 'HUMAN'
        self.reseal('HUMAN_REVIEW')
        loader = Mock(return_value=self.labels)
        archive = Mock(side_effect=OSError('SYNTHETIC archive unavailable'))
        with self.assertRaises(OSError):
            review.compare(self.packets, self.raw, self.attestation, 'HUMAN_REVIEW', loader, archive)
        archive.assert_called_once()
        loader.assert_not_called()

    def test_metrics_publish_unresolved_coverage_zero_denominators_and_no_false_accuracy(self):
        self.labels = {pid: 'SUPPORTED' for pid in self.labels}
        report = self.run_comparison()
        metric = report['modelComparison']['SUPPORTED']
        self.assertEqual((61, 60, 1, 0, 0.0), tuple(metric[k] for k in
                         ('modelDeclaredCount', 'resolvedDenominator', 'unresolvedCount', 'numerator', 'fractionOnResolvedOnly')))
        self.assertIsNone(report['modelComparison']['CONTRADICTED']['fractionOnResolvedOnly'])
        self.assertEqual(1, len(metric['unresolvedPairIds']))
        self.assertNotIn('accuracy', report)
        self.assertNotIn('recall', report)

    def test_equal_overall_labels_do_not_hide_dimension_conflicts_and_unknowns(self):
        pid = self.forms['A']['judgments'][0]['pairId']
        a = self.forms['A']['judgments'][0]
        b = next(j for j in self.forms['B']['judgments'] if j['pairId'] == pid)
        a['overall'] = b['overall'] = 'INSUFFICIENT_EVIDENCE'
        a['groups'][0]['temporalAndSpatialScope'] = 'UNKNOWN'
        b['groups'][0]['temporalAndSpatialScope'] = 'SUPPORTED'
        self.reseal()
        row = next(r for r in self.run_comparison()['pairs'] if r['pairId'] == pid)
        self.assertFalse(row['resolvedForComparison'])
        self.assertTrue(any('DISAGREEMENT' in r for r in row['unresolvedReasons']))
        self.assertTrue(any('UNKNOWN' in r for r in row['unresolvedReasons']))

    def test_model_mapping_checks_exact_pair_coverage_without_parsing_actual_model_results(self):
        batches = {}
        for m in self.manifest['pairs']:
            batch = batches.setdefault(m['batchId'], {'batchId': m['batchId'], 'checked': {'candidates': []}})
            batch['checked']['candidates'].append({'id': m['contentId'], 'semanticDecision': 'UNKNOWN'})
        fixture = {'protocol': 'EVIDENCE_RESPONSIBILITY_LIVE_V1', 'domain': 'LIVE',
                   'status': 'EVALUATION_COMPLETE_CONTRACT_ONLY', 'batches': list(batches.values())}
        labels = review.model_rows(fixture, self.manifest)
        self.assertEqual(61, len(labels))
        fixture['batches'][0]['checked']['candidates'].pop()
        with self.assertRaises(ValueError):
            review.model_rows(fixture, self.manifest)

    def test_exact_original_return_bytes_sealed_without_reformatting_and_no_overwrite(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            root = Path(directory).resolve()
            self.assertTrue(root.is_relative_to(self.temp_root.resolve()))
            raw = b'  {"synthetic": true}\r\n'
            artifacts = {'sealed/original.json': raw}
            output = review.write_bundle(root, 'fixture', artifacts)
            self.assertEqual(raw, (output / 'sealed/original.json').read_bytes())
            self.assertEqual(output, review.write_bundle(root, 'fixture', artifacts))
            with self.assertRaises(ValueError):
                review.write_bundle(root, 'fixture', {'sealed/original.json': raw + b' '})
            self.assertEqual(raw, (output / 'sealed/original.json').read_bytes())
            with self.assertRaises(ValueError):
                review.write_bundle(root, '../../outside', artifacts)

    def test_duplicate_json_keys_nonfinite_and_model_pair_drift_block(self):
        self.raw['A'] = b'{"slot":"A","slot":"B"}'
        self.assert_rejected_before_model()
        self.setUp()
        self.raw['A'] = b'{"x": NaN}'
        self.assert_rejected_before_model()
        self.setUp()
        self.labels.pop(next(iter(self.labels)))
        with self.assertRaises(ValueError):
            self.run_comparison()

    def test_default_readiness_does_not_parse_model_result_or_read_returns(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            root = Path(directory).resolve()
            self.assertTrue(root.is_relative_to(self.temp_root.resolve()))
            with patch.object(review, 'ROOT', root), patch('sys.argv', ['compare.py']), \
                    patch.object(review, 'read_return') as read_returns, \
                    patch.object(review, 'model_rows') as models, patch('builtins.print'):
                review.main()
            read_returns.assert_not_called()
            models.assert_not_called()
            result = review.read_json((root / review.BASE / 'readiness-v1/readiness.json').read_bytes())
            self.assertFalse(result['paidResultParsed'])
            self.assertEqual(0, result['independentHumanReviews'])


if __name__ == '__main__':
    unittest.main()
