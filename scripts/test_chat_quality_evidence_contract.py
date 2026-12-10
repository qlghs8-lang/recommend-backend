"""Adversarial MOCK input tests; no model outputs or human judgments are produced."""
from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import prepare_chat_quality_review as Q
import chat_quality_evidence_contract as S


class EvidenceContractTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        raw = (Q.ROOT / Q.FIXTURE).read_bytes()
        for rel in (*Q.SOURCES, *Q.HASH_ONLY, 'scripts/chat_quality_evidence_contract.py'):
            path = self.root / rel; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw if rel == Q.FIXTURE else b'\xffHASH_ONLY' if rel in Q.HASH_ONLY else b'PUBLIC_SOURCE')
        self.packet = Q.prepare(self.root).relative_to(self.root)
        self.pin = Q.sha((self.root / self.packet / 'manifest.json').read_bytes())
        self.fixture, self.plan = S.load_preparation(self.root, self.packet, self.pin)
        self.bundle, self.a, self.b = S.mock_inputs(self.fixture, self.plan, self.pin)

    def validate(self): return S.validate(self.bundle, self.a, self.b, self.fixture, self.plan, self.pin)
    def rejected(self):
        with self.assertRaises((ValueError, TypeError)): self.validate()
    def case(self, key, slot='A'):
        return next(r for r in (self.a if slot == 'A' else self.b)['cases'] if r['caseId'] == key)
    def quote(self, content=101):
        work = next(w for w in self.fixture['catalog'] if w['id'] == content)
        return dict(turn=1, kind='CATALOG', contentId=content, field='overview', quote=work['overview'], explanation='모의 근거 인용')

    def test_complete_denominator_and_unjudged_status_survive_valid_mock_input(self):
        result = self.validate()
        self.assertEqual((16, 21), (result['cases'], result['turns']))
        self.assertEqual(dict(RECORDED=19, FAILED=1, NOT_RUN=1), result['turnStatusCounts'])
        self.assertEqual(['Q15'], result['disagreementCaseIds'])
        self.assertIn('Q12', result['unresolvedCaseIds']); self.assertIn('Q16', result['unresolvedCaseIds'])
        self.assertEqual('UNJUDGED', result['semanticQuality']); self.assertEqual('PENDING', result['humanReview'])
        self.assertIs(result['independentHumansVerified'], False); self.assertEqual('NONE', result['executionAuthority'])
        self.assertIs(result['paidExecutionApproved'], False); self.assertEqual(0, result['actualProviderCalls'])

    def test_cli_default_disabled_and_live_flags_rejected(self):
        with patch.object(S, 'demo') as demo:
            out = StringIO()
            with redirect_stdout(out): self.assertEqual(0, S.main([]))
            self.assertIn('DISABLED', out.getvalue())
            for args in (['--run'], ['--mock-demo', 'x', 'y', '--live']):
                with self.assertRaises(ValueError): S.main(args)
            demo.assert_not_called()

    def test_preparation_fixture_and_source_identity_cannot_be_substituted(self):
        original = copy.deepcopy(self.bundle)
        for key, value in (('preparationManifestSha256', '0'*64), ('fixtureSha256', '0'*64),
                           ('inputPinsSha256', '0'*64), ('origin', 'PROVIDER'), ('actualProviderCalls', False),
                           ('serviceDatabaseAccessed', 0)):
            self.bundle = copy.deepcopy(original); self.bundle[key] = value; self.rejected()

    def test_missing_duplicate_extra_and_reordered_turns_are_not_dropped(self):
        original = copy.deepcopy(self.bundle)
        for change in ('missing', 'duplicate', 'extra', 'order'):
            self.bundle = copy.deepcopy(original); rows = self.bundle['turns']
            if change == 'missing': rows.pop()
            if change == 'duplicate': rows[1] = copy.deepcopy(rows[0])
            if change == 'extra': rows.append(copy.deepcopy(rows[0]))
            if change == 'order': rows[0], rows[1] = rows[1], rows[0]
            self.rejected()

    def test_turn_number_and_previous_record_chain_are_strict(self):
        original = copy.deepcopy(self.bundle)
        for index, key, value in ((0, 'turn', True), (0, 'previousTurnSha256', '0'*64),
                                  (5, 'previousTurnSha256', None)):
            self.bundle = copy.deepcopy(original); self.bundle['turns'][index][key] = value; self.rejected()

    def test_rehashed_question_catalog_or_source_changes_still_fail_visible_snapshot_match(self):
        original = copy.deepcopy(self.bundle)
        for field in ('question', 'catalog', 'syntheticEvidence'):
            self.bundle = copy.deepcopy(original); row = self.bundle['turns'][0]
            row['visible'][field] = [] if field == 'catalog' else 'CHANGED'
            row['inputSha256'] = S.digest(row['visible']); self.rejected()

    def test_response_text_requires_matching_hash_and_review_binding(self):
        row = self.bundle['turns'][0]; row['response']['text'] = '변경된 모의 답변'; self.rejected()
        row['responseSha256'] = S.digest(row['response']); self.rejected()

    def test_selected_ids_cannot_be_unknown_bool_duplicate_or_invalid_text(self):
        original = copy.deepcopy(self.bundle)
        for ids in ([999], [True], [101, 101]):
            self.bundle = copy.deepcopy(original); row = self.bundle['turns'][0]
            row['response']['selectedContentIds'] = ids; row['responseSha256'] = S.digest(row['response']); self.rejected()
        for text in (' ', 'x'*4001):
            self.bundle = copy.deepcopy(original); self.bundle['turns'][0]['response']['text'] = text; self.rejected()

    def test_failed_and_not_run_turns_cannot_carry_a_partial_response(self):
        for key in ('Q12', 'Q16'):
            bundle = copy.deepcopy(self.bundle)
            next(r for r in self.bundle['turns'] if r['caseId'] == key)['response'] = {'text': 'partial'}
            self.rejected(); self.bundle = bundle

    def test_form_slot_fixture_bundle_and_case_hashes_are_bound(self):
        original = copy.deepcopy(self.a)
        for key, value in (('slot', 'B'), ('fixtureSha256', '0'*64), ('evidenceBundleSha256', '0'*64),
                           ('preparationManifestSha256', '0'*64)):
            self.a = copy.deepcopy(original); self.a[key] = value; self.rejected()
        self.a = original; self.a['cases'][0]['responseArtifactSha256'] = '0'*64; self.rejected()

    def test_form_missing_duplicate_or_extra_case_rejected(self):
        original = copy.deepcopy(self.a)
        for change in ('missing', 'duplicate', 'extra'):
            self.a = copy.deepcopy(original)
            if change == 'missing': self.a['cases'].pop()
            if change == 'duplicate': self.a['cases'][1] = self.a['cases'][0]
            if change == 'extra': self.a['cases'].append(copy.deepcopy(self.a['cases'][0]))
            self.rejected()

    def test_missing_check_unknown_status_and_numeric_flags_rejected(self):
        original = copy.deepcopy(self.a)
        self.a['cases'][0]['plannedCheckResults'].pop('FACTS'); self.rejected()
        self.a = copy.deepcopy(original); self.a['cases'][0]['plannedCheckResults']['FACTS']['status'] = 'OK'; self.rejected()
        for field in ('requestedScopePreserved', 'spoilerConcern'):
            self.a = copy.deepcopy(original); self.a['cases'][0][field] = 1; self.rejected()

    def test_quotes_need_exact_visible_field_id_turn_and_explanation(self):
        original = copy.deepcopy(self.a)
        for field, value in (('turn', 0), ('turn', True), ('contentId', 999), ('field', 'genres'),
                             ('quote', '가시 자료에 없는 인용'), ('explanation', ' ')):
            self.a = copy.deepcopy(original); self.a['cases'][0]['visibleEvidenceQuotes'][0][field] = value; self.rejected()

    def test_research_quote_is_bound_to_the_given_synthetic_source(self):
        quote = dict(turn=1, kind='RESEARCH', sourceId='SYNTHETIC_RESEARCH',
                     quote=self.fixture['syntheticEvidence'][:35], explanation='모의 연구 자료 인용')
        self.a['cases'][0]['visibleEvidenceQuotes'].append(quote); self.validate()
        quote['sourceId'] = 'EXTERNAL_UNKNOWN'; self.rejected()

    def test_supported_needs_catalog_quotes_for_selected_ids_and_contradicted_needs_evidence(self):
        original = copy.deepcopy(self.a)
        self.a['cases'][0]['visibleEvidenceQuotes'] = []; self.rejected()
        self.a = copy.deepcopy(original); self.a['cases'][0]['visibleEvidenceQuotes'] = [self.quote(102)]; self.rejected()
        self.a = original; row = self.case('Q02'); row['meaningDecision'] = 'CONTRADICTED'; self.rejected()

    def test_unrecorded_case_cannot_claim_complete_supported_pass(self):
        row = self.case('Q16'); row['meaningDecision'] = 'SUPPORTED'; self.rejected()
        row['meaningDecision'] = 'UNKNOWN'; row['requestedScopePreserved'] = True; self.rejected()
        row['requestedScopePreserved'] = None
        for check in row['plannedCheckResults'].values(): check['status'] = 'PASS'
        self.rejected()

    def test_valid_negative_labels_are_preserved_without_turning_into_a_quality_score(self):
        row = self.case('Q02'); row['meaningDecision'] = 'CONTRADICTED'; row['visibleEvidenceQuotes'] = [self.quote()]
        row['plannedCheckResults']['FACTS']['status'] = 'FAIL'
        result = self.validate(); self.assertIn('Q02', result['reportedFailureCaseIds'])
        self.assertIn('Q02', result['disagreementCaseIds']); self.assertEqual('UNJUDGED', result['semanticQuality'])

    def test_human_declarations_do_not_verify_identity_or_independence(self):
        for form in (self.a, self.b):
            form['reviewerKind'] = 'HUMAN'; form['independentReviewDeclared'] = True; form['priorExposure'] = False
        result = self.validate(); self.assertIs(result['independentHumansVerified'], False)
        self.assertEqual('PENDING', result['humanReview'])
        self.b['reviewerIdentity'] = self.a['reviewerIdentity']; self.rejected()

    def test_different_wording_alone_is_not_label_disagreement(self):
        self.b['cases'][0]['plannedCheckResults']['FACTS']['note'] = '다른 설명'
        self.assertEqual(['Q15'], self.validate()['disagreementCaseIds'])

    def test_current_preparation_drift_or_wrong_manifest_pin_rejects(self):
        with self.assertRaises(ValueError): S.load_preparation(self.root, self.packet, '0'*64)
        (self.root / Q.SOURCES[0]).write_bytes(b'CHANGED')
        with self.assertRaises(ValueError): S.load_preparation(self.root, self.packet, self.pin)

    def test_file_demo_roundtrip_preserves_old_packet_and_uses_new_directories(self):
        old = {p.name: p.read_bytes() for p in (self.root / self.packet).iterdir()}
        one = S.demo(self.root, self.packet, self.pin); two = S.demo(self.root, self.packet, self.pin)
        self.assertNotEqual(one, two)
        self.assertEqual(old, {p.name: p.read_bytes() for p in (self.root / self.packet).iterdir()})
        result = S.check_files(self.root, self.packet, self.pin, one.relative_to(self.root))
        self.assertEqual('INPUT_CONTRACT_VALID_ONLY', result['status'])
        path = one / 'mock-review-A.json'; form = Q.decode(path.read_bytes()); form['cases'][0]['explanation'] = ''
        path.write_bytes(Q.encode(form))
        with self.assertRaises(ValueError): S.check_files(self.root, self.packet, self.pin, one.relative_to(self.root))

    def test_path_escape_duplicate_json_and_size_limit_rejected(self):
        with self.assertRaises(ValueError): S.check_files(self.root, self.packet, self.pin, '../outside')
        with self.assertRaises(ValueError): Q.decode(b'{"status":1,"status":2}')
        with self.assertRaises(ValueError): Q.decode(b'{"x":NaN}')
        out = S.demo(self.root, self.packet, self.pin)
        (out/'mock-evidence.json').write_bytes(b'x'*(2*1024*1024+1))
        with self.assertRaises(ValueError): S.check_files(self.root, self.packet, self.pin, out.relative_to(self.root))


if __name__ == '__main__': unittest.main()
