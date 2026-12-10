"""Offline coverage, label separation, snapshot fidelity and preservation checks."""
import copy
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import prepare_evidence_responsibility_review as review


class CardParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cards, self.active = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article':
            self.cards.append(attrs['data-pair'])
        if tag in ('script', 'iframe', 'img', 'link', 'form', 'object', 'embed'):
            self.active.append(tag)
        if any(k.startswith('on') or k in ('href', 'src', 'action') for k in attrs):
            self.active.append(attrs)


class EvidenceResponsibilityReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_root = review.ROOT / 'target/evidence-responsibility-blind-20261129/test-work'
        cls.temp_root.mkdir(parents=True, exist_ok=True)
        cls.inputs = review.load()
        cls.artifacts = review.build(*cls.inputs)
        cls.manifest = review.read_json(cls.artifacts['coordinator/manifest.json'])

    def packet(self, slot='A'):
        return review.read_json(self.artifacts['reviewer-' + slot + '/packet.json'])

    def form(self, slot='A'):
        return review.read_json(self.artifacts['reviewer-' + slot + '/form.json'])

    def test_all_and_only_actual_semantic_pairs_once_no_server_only_rows(self):
        mapping = self.manifest['pairs']
        expected = set()
        wires, plan, _ = self.inputs
        lookup = {w['wireSha256']: w for w in wires}
        for step in plan['header']['steps']:
            if not step['serverOnly']:
                ctx = review.read_json(lookup[step['wireSha256']]['request']['input'][0]['content'])
                expected.update((step['batchId'].rsplit('-B', 1)[0], c['id']) for c in ctx['candidates'])
        self.assertEqual(expected, {(m['caseId'], m['contentId']) for m in mapping})
        self.assertEqual((61, 6, 17, 3), tuple(self.manifest[k] for k in
                         ('semanticPairs', 'semanticCases', 'semanticBatches', 'excludedServerOnlyBatches')))
        for slot in ('A', 'B'):
            self.assertEqual(61, len({r['pairId'] for r in self.packet(slot)['pairs']}))
        self.assertEqual({m['pairId'] for m in mapping}, {r['pairId'] for r in self.packet()['pairs']})

    def test_question_conditions_groups_and_every_visible_character_are_exact(self):
        contexts = {review.read_json(w['request']['input'][0]['content'])['fingerprint']:
                    review.read_json(w['request']['input'][0]['content']) for w in self.inputs[0]}
        mapping = {m['pairId']: m for m in self.manifest['pairs']}
        for row in self.packet()['pairs']:
            m = mapping[row['pairId']]
            ctx = contexts[m['fingerprint']]
            candidate = next(c for c in ctx['candidates'] if c['id'] == m['contentId'])
            self.assertEqual(ctx['question'], row['question'])
            self.assertEqual(ctx['clauses'], row['clauses'])
            self.assertEqual(ctx['groups'], row['groups'])
            self.assertEqual({k: candidate[k] for k in review.PUBLIC_FIELDS}, row['visible'])
            self.assertEqual(review.sha(review.encoded(candidate)), m['snapshotSha256'])

    def test_slot_orders_differ_but_content_and_repeat_bytes_match(self):
        a, b = self.packet('A')['pairs'], self.packet('B')['pairs']
        self.assertNotEqual([r['pairId'] for r in a], [r['pairId'] for r in b])
        self.assertEqual(sorted(a, key=lambda r: r['pairId']), sorted(b, key=lambda r: r['pairId']))
        wires, plan, policy = copy.deepcopy(self.inputs)
        wires.reverse()
        plan['header']['steps'].reverse()
        self.assertEqual(self.artifacts, review.build(wires, plan, policy))

    def test_forms_are_completely_blank_bound_and_not_human_acceptance(self):
        for slot in ('A', 'B'):
            packet, form = self.packet(slot), self.form(slot)
            self.assertEqual(review.sha(self.artifacts['reviewer-' + slot + '/packet.json']), form['packetSha256'])
            self.assertEqual('UNFILLED', form['status'])
            for key in ('reviewerIdentity', 'reviewerKind', 'independentReviewDeclared', 'priorExposure', 'completedAt'):
                self.assertIsNone(form[key])
            self.assertEqual([r['pairId'] for r in packet['pairs']], [j['pairId'] for j in form['judgments']])
            for row, judgment in zip(packet['pairs'], form['judgments']):
                for key in ('overall', 'scope', 'reason'):
                    self.assertIsNone(judgment[key])
                for key in ('extractionIssue', 'structuralConcern', 'residualMeaning'):
                    self.assertEqual({'status': None, 'reason': None}, judgment[key])
                self.assertEqual([], judgment['quotes'])
                self.assertEqual([g['index'] for g in row['groups']], [g['index'] for g in judgment['groups']])
                for g in judgment['groups']:
                    self.assertEqual([], g['quotes'])
                    self.assertTrue(all(v is None for k, v in g.items() if k not in ('index', 'quotes')))
            self.assertEqual('UNJUDGED', packet['semanticQuality'])
            self.assertEqual(0, packet['independentHumanReviews'])
            for key in ('applicationEligible', 'meaningCertified', 'wholeRequestVerified'):
                self.assertIs(packet[key], False)

    def test_reviewer_payloads_have_no_ids_batches_model_or_codex_annotations(self):
        forbidden = {'id', 'contentId', 'caseId', 'batchId', 'fingerprint', 'wireSha256',
                     'modelDeclaration', 'semanticDecision', 'baselineRank', 'proposals',
                     'codexReview', 'declaredSupportedIds', 'localHttpCallsStarted'}
        def check(value):
            if isinstance(value, dict):
                self.assertFalse(forbidden.intersection(value))
                for v in value.values():
                    check(v)
            elif isinstance(value, list):
                for v in value:
                    check(v)
        for slot in ('A', 'B'):
            check(self.packet(slot))
            check(self.form(slot))
            page = self.artifacts['reviewer-' + slot + '/review.html'].decode()
            self.assertNotIn('D03-B01', page)
            self.assertNotIn('modelDeclaration', page)
        self.assertEqual(0, self.manifest['providerCalls'])
        self.assertFalse(self.manifest['annotationOraclesUsed'])

    def test_load_parses_only_three_allowlisted_documents_not_heldout_or_paid(self):
        parsed = []
        original = review.read_json
        def record(data):
            parsed.append(review.sha(data))
            return original(data)
        with patch.object(review, 'read_json', side_effect=record):
            review.load()
        self.assertCountEqual(review.INPUT_PINS.values(), parsed)
        self.assertFalse(self.manifest['heldoutParsed'])

    def test_pins_fail_closed_before_any_packet_write(self):
        original = review.pinned
        def mismatch(root, relative, digest):
            if relative.endswith('quality-validation-v1.json'):
                raise ValueError('Input hash mismatch')
            return original(root, relative, digest)
        with patch.object(review, 'pinned', side_effect=mismatch), self.assertRaises(ValueError):
            review.load()
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            self.assertTrue(Path(directory).resolve().is_relative_to(self.temp_root.resolve()))
            p = Path(directory) / 'input.json'
            p.write_bytes(b'{}')
            with self.assertRaises(ValueError):
                review.pinned(Path(directory), 'input.json', '0' * 64)
            with self.assertRaises(ValueError):
                review.pinned(Path(directory), '../escape.json', '0' * 64)

    def test_missing_duplicate_drifted_or_extra_wire_and_wrong_plan_are_rejected(self):
        for change in ('missing', 'duplicate', 'extra', 'wireDrift', 'stepDrift', 'policyDrift'):
            wires, plan, policy = copy.deepcopy(self.inputs)
            if change == 'missing':
                wires.pop()
            elif change == 'duplicate':
                wires[-1] = copy.deepcopy(wires[0])
            elif change == 'extra':
                wires.append(copy.deepcopy(wires[0]))
            elif change == 'wireDrift':
                wires[0]['request']['input'][0]['content'] += ' '
            elif change == 'stepDrift':
                plan['header']['steps'][0]['fingerprint'] = '0' * 64
            else:
                plan['header']['policySha256'] = '0' * 64
            with self.subTest(change=change), self.assertRaises(ValueError):
                review.build(wires, plan, policy)

    def test_untrusted_unicode_markup_stays_data_in_offline_html(self):
        packet = self.packet()
        text = '<script>alert("x")</script>😀\u2028 & 질문'
        packet['pairs'][0]['question'] = text
        packet['pairs'][0]['visible']['overview'] = text
        page = review.viewer(packet).decode('utf-8')
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('😀', page)
        parser = CardParser()
        parser.feed(page)
        self.assertEqual([], parser.active)
        self.assertEqual([r['pairId'] for r in packet['pairs']], parser.cards)
        for slot in ('A', 'B'):
            parser = CardParser()
            parser.feed(self.artifacts['reviewer-' + slot + '/review.html'].decode('utf-8'))
            self.assertEqual(61, len(parser.cards))
            self.assertEqual([], parser.active)

    def test_existing_outputs_and_filled_forms_are_never_overwritten(self):
        with tempfile.TemporaryDirectory(dir=self.temp_root) as directory:
            self.assertTrue(Path(directory).resolve().is_relative_to(self.temp_root.resolve()))
            root = Path(directory)
            output = root / review.OUTPUT
            self.assertEqual('CREATED', review.write_artifacts(root, output, self.artifacts))
            self.assertEqual('IDENTICAL_PRESERVED', review.write_artifacts(root, output, self.artifacts))
            form = output / 'reviewer-A/form.json'
            completed = b'{"status":"HUMAN_RETURNED"}\n'
            form.write_bytes(completed)
            with self.assertRaises(ValueError):
                review.write_artifacts(root, output, self.artifacts)
            self.assertEqual(completed, form.read_bytes())
            (output / 'extra.txt').write_text('preserve', encoding='utf-8')
            with self.assertRaises(ValueError):
                review.write_artifacts(root, output, self.artifacts)
            with self.assertRaises(ValueError):
                review.write_artifacts(root, root / 'docs/unsafe', self.artifacts)

    def test_duplicate_json_keys_and_nonfinite_values_are_rejected(self):
        for raw in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                review.read_json(raw)


if __name__ == '__main__':
    unittest.main()
