"""Synthetic regression inputs, not semantic judgments about catalog titles."""
import copy
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import compare_evidence_responsibility_ai_review as ai


class AiReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.packets, _ = ai.human.load_packets()
        cls.temp_root = ai.ROOT / ai.BASE / 'test-work'
        cls.temp_root.mkdir(parents=True, exist_ok=True)

    def setUp(self):
        raw, _, self.labels = ai.human.synthetic_inputs(self.packets)
        self.forms = {s: ai.read_json(raw[s]) for s in ai.SLOTS}
        for s, f in self.forms.items():
            f.update(reviewerKind='AI', status='COMPLETED_AI_ONLY',
                     independentReviewDeclared=(s == 'A'), priorExposure='TEST AI declaration only')
        self.loader = Mock(return_value=self.labels)
        self.archive = Mock()

    def compare(self):
        return ai.compare(self.packets, {s: ai.encoded(f) for s, f in self.forms.items()},
                          self.loader, self.archive)

    def reject(self):
        with self.assertRaises((ValueError, TypeError, KeyError)):
            self.compare()
        self.loader.assert_not_called()
        self.archive.assert_not_called()

    def support(self, s='B'):
        j = self.forms[s]['judgments'][0]
        row = next(r for r in self.packets[s]['pairs'] if r['pairId'] == j['pairId'])
        quote = {'field': 'TITLE', 'quote': row['visible']['title'], 'explanation': 'TEST format only'}
        j.update(overall='SUPPORTED', scope='COMPLETE', quotes=[quote])
        for g in j['groups']:
            g.update(decision='SUPPORTED', relationshipAndNegation='SUPPORTED',
                     temporalAndSpatialScope='SUPPORTED', centrality='CENTRAL', quotes=[copy.deepcopy(quote)])
        return j

    def test_ai_only_flags_and_original_metadata_preserved(self):
        before = copy.deepcopy(self.forms)
        r = self.compare()
        self.assertEqual(before, self.forms)
        self.assertEqual('AI_REVIEW_DIAGNOSTIC', r['domain'])
        self.assertEqual(0, r['independentHumanReviews'])
        self.assertEqual('UNJUDGED', r['semanticQuality'])
        for key in ('applicationEligible', 'meaningCertified', 'wholeRequestVerified',
                    'quoteEntailmentAutomaticallyVerified', 'automaticAdjudication'):
            self.assertIs(r[key], False)
        self.archive.assert_called_once()

    def test_ai_forms_still_fail_the_unchanged_human_gate(self):
        for s in ai.SLOTS:
            with self.assertRaises(ValueError):
                ai.human.validate_form(self.packets[s], self.forms[s], 'HUMAN_REVIEW')

    def test_duplicate_json_keys_and_nonfinite_values_rejected_before_archive(self):
        for raw in (b'{"reviewerKind":"AI","reviewerKind":"HUMAN"}', b'{"x":NaN}'):
            with self.assertRaises(ValueError):
                ai.compare(self.packets, {'A': raw, 'B': ai.encoded(self.forms['B'])},
                           self.loader, self.archive)
            self.archive.assert_not_called()
            self.loader.assert_not_called()

    def test_human_and_synthetic_headers_rejected_before_archival(self):
        for kind in ('HUMAN', 'SYNTHETIC'):
            with self.subTest(kind=kind):
                self.forms['A']['reviewerKind'] = kind
                self.reject()

    def test_bad_packet_and_incomplete_status_rejected(self):
        for key, value in (('packetSha256', '0'*64), ('slot', 'B'), ('status', 'UNFILLED')):
            with self.subTest(key=key):
                self.setUp();self.forms['A'][key] = value;self.reject()

    def test_missing_duplicate_and_boolean_group_index_rejected(self):
        for mutation in ('missing', 'duplicate', 'boolean'):
            with self.subTest(mutation=mutation):
                self.setUp()
                js = self.forms['A']['judgments']
                if mutation == 'missing': js.pop()
                elif mutation == 'duplicate': js[-1] = copy.deepcopy(js[0])
                else: js[0]['groups'][0]['index'] = False
                self.reject()

    def test_nonvisible_quote_rejected_before_model_and_archive(self):
        self.support()['quotes'][0]['quote'] = 'FORGED NONVISIBLE TEST QUOTE'
        self.reject()

    def test_supported_unknown_scope_is_flagged_and_excluded_without_repair(self):
        j = self.support()
        j['groups'][0]['temporalAndSpatialScope'] = 'UNKNOWN'
        before = copy.deepcopy(j)
        r = self.compare()
        self.assertEqual(before, j)
        self.assertEqual('UNRESOLVED_SUPPORTED_GROUP', r['consistencyViolations']['B'][0]['code'])
        row = next(x for x in r['pairs'] if x['pairId'] == j['pairId'])
        self.assertFalse(row['consistencyValid']['B'])
        self.assertFalse(row['resolvedForDiagnosticComparison'])
        self.assertEqual('SUPPORTED', row['B'])

    def test_whole_support_and_ignored_contradiction_flagged(self):
        j = self.support()
        j['residualMeaning']['status'] = 'UNRESOLVED'
        r = self.compare()
        self.assertIn('UNRESOLVED_WHOLE_SUPPORT', [v['code'] for v in r['consistencyViolations']['B']])
        j.update(overall='INSUFFICIENT_EVIDENCE')
        j['groups'][0]['decision'] = 'CONTRADICTED'
        r = self.compare()
        self.assertIn('IGNORED_GROUP_CONTRADICTION', [v['code'] for v in r['consistencyViolations']['B']])

    def test_archive_failure_prevents_model_loading(self):
        self.archive.side_effect = OSError('TEST archive failure')
        with self.assertRaises(OSError): self.compare()
        self.loader.assert_not_called()

    def test_model_loading_occurs_after_archival(self):
        calls = []
        self.archive.side_effect = lambda: calls.append('archive')
        self.loader.side_effect = lambda: (calls.append('model') or self.labels)
        self.compare()
        self.assertEqual(['archive', 'model'], calls)

    def test_model_coverage_and_enum_are_checked(self):
        for bad in ({}, dict(self.labels, **{next(iter(self.labels)): 'BOGUS'})):
            self.loader.return_value = bad
            with self.assertRaises(ValueError): self.compare()

    def test_order_is_irrelevant_and_denominators_remain_explicit(self):
        expected = self.compare()
        for f in self.forms.values():
            f['judgments'].reverse()
            for j in f['judgments']: j['groups'].reverse()
        actual = self.compare()
        self.assertEqual(expected['pairs'], actual['pairs'])
        self.assertEqual(61, actual['overallAgreementIncludingFlaggedPairs']['denominator'])
        self.assertEqual(61, actual['resolvedPairs'] + actual['unresolvedPairs'])
        self.assertTrue(all(v['denominator'] == 73 for v in actual['groupAgreementIncludingFlaggedPairs'].values()))
        for counts in actual['modelComparisonCoverage'].values():
            self.assertEqual(counts['declaredCount'], counts['resolvedDenominator'] + counts['unresolvedCount'])
            self.assertIsNone(counts['accuracy'])

    def test_immutable_bundle_and_path_escape(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            out = ai.write_bundle(tmp, 'sealed-test', {'A/form.json': b'original'})
            self.assertEqual(out, ai.write_bundle(tmp, 'sealed-test', {'A/form.json': b'original'}))
            for name, files in (('../escape', {'x': b'x'}), ('sealed-test', {'A/form.json': b'changed'}),
                                ('bad', {'../escape': b'x'})):
                with self.assertRaises(ValueError): ai.write_bundle(tmp, name, files)
            self.assertEqual(b'original', (out/'A/form.json').read_bytes())

    def test_readiness_never_loads_packets_or_paid_results(self):
        with patch.object(ai.human, 'load_packets') as loader, redirect_stdout(io.StringIO()):
            ai.main([])
            loader.assert_not_called()
            with self.assertRaises(ValueError): ai.main(['--reviewer-a-dir', 'only-one'])

    def test_return_checksum_paths_and_metadata_are_validated(self):
        packet = self.packets['A']
        blank = (ai.ROOT/ai.human.packet_source.OUTPUT/'reviewer-A/form.json').read_bytes()
        form = ai.encoded(self.forms['A'])
        meta = ai.encoded({'protocol': packet['protocol'], 'slot': 'A', 'reviewerKind': 'AI',
                          'sourcePacketSha256': ai.sha(ai.encoded(packet)), 'sourceFormSha256': ai.sha(blank),
                          'submissionSha256': ai.sha(form)})
        with tempfile.TemporaryDirectory(dir=self.temp_root) as tmp:
            root = Path(tmp)
            (root/'form.json').write_bytes(form);(root/'provenance.json').write_bytes(meta)
            sums = (ai.sha(form)+'  form.json\n'+ai.sha(meta)+'  provenance.json\n').encode()
            (root/'SHA256SUMS.txt').write_bytes(sums)
            self.assertEqual(form, ai.collect_return(root, packet, blank)['form.json'])
            for bad in (sums+b'0  ../../private\n', sums.splitlines(keepends=True)[0],
                        sums.replace(ai.sha(form).encode(), b'0'*64)):
                (root/'SHA256SUMS.txt').write_bytes(bad)
                with self.assertRaises(ValueError): ai.collect_return(root, packet, blank)


if __name__ == '__main__':
    unittest.main()
