"""Offline scope, arithmetic, drift and non-authorization checks. No API calls."""
import copy
from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import prepare_chat_quality_review as Q
import chat_quality_evidence_contract as E
import chat_quality_pilot_plan as P


class PilotDraftTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        self.raw=(P.ROOT/P.SPEC).read_bytes();self.spec=Q.decode(self.raw)
        fixture=(Q.ROOT/Q.FIXTURE).read_bytes()
        for rel in set(Q.SOURCES)|set(Q.HASH_ONLY)|set(P.ADDITIONAL_SOURCES):
            path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(fixture if rel==Q.FIXTURE else self.raw if rel==P.SPEC else b'\xffHASH_ONLY' if rel in Q.HASH_ONLY else b'PUBLIC_SOURCE')
        self.packet=Q.prepare(self.root).relative_to(self.root)
        self.pin=Q.sha((self.root/self.packet/'manifest.json').read_bytes())
        self.fixture,self.plan=E.load_preparation(self.root,self.packet,self.pin)

    def test_stepwise_request_ceiling_includes_tool_continuations_and_token_counts(self):
        b=P.calculate(self.spec,self.fixture)
        self.assertEqual((3,4,13,17),tuple(b[k] for k in ('selectedCases','selectedTurns','unselectedCases','unselectedTurns')))
        self.assertEqual((9,9,18,3),tuple(b[k] for k in ('maxGenerationRequests','maxTokenCountRequests','maxOpenAiHttpRequests','maxLocalReadToolExecutions')))
        counts={}
        for stage in b['stages']:counts[stage['stage']]=counts.get(stage['stage'],0)+stage['maxRequests']
        self.assertEqual(dict(CLASSIFY=4,RECOMMEND_WITH_TOOLS=4,JUSTIFY=1),counts)

    def test_decimal_costs_include_counted_input_and_reserved_request_output_without_cache_discount(self):
        b=P.calculate(self.spec,self.fixture)
        self.assertEqual(180000,b['maxCountedGenerationInput'])
        self.assertEqual(6176,b['reservedRequestOutput'])
        self.assertEqual(Decimal('0.021088'),Decimal(b['nominalGenerationEnvelopeUsd']))
        self.assertEqual(Decimal('0.05289680'),Decimal(b['paddedGenerationEnvelopeUsd']))
        self.assertIs(b['allInBillingCeilingVerified'],False)
        self.assertEqual('UNVERIFIED_NO_FREE_CLAIM',b['tokenCountBilling'])

    def test_shared_turn_output_is_not_multiplied_into_a_false_actual_usage_claim(self):
        b=P.calculate(self.spec,self.fixture)
        self.assertEqual(544,b['classificationAllowance']);self.assertEqual(3200,b['maxSummedValidTurnOutput'])
        self.assertGreater(b['reservedRequestOutput'],b['maxSummedValidTurnOutput'])

    def test_cli_disabled_and_live_flags_do_not_prepare_or_dispatch(self):
        with patch.object(P,'prepare') as prepare:
            out=StringIO()
            with redirect_stdout(out):self.assertEqual(0,P.main([]))
            self.assertIn('DISABLED',out.getvalue())
            for args in (['--run'],['--prepare','x','y','--live']):
                with self.assertRaises(ValueError):P.main(args)
            prepare.assert_not_called()

    def test_case_model_and_tier_substitution_requires_a_new_reviewed_protocol(self):
        for key,value in (('caseIds',['Q01','Q03','Q14']),('model','another-model'),('serviceTier','auto')):
            spec=copy.deepcopy(self.spec);spec[key]=value
            with self.assertRaises(ValueError):P.calculate(spec,self.fixture)

    def test_budget_expansion_retries_parallelism_and_boolean_numeric_values_rejected(self):
        for key,value in (('inputTokensPerGeneration',20001),('outputTokensPerTurn',2048),('turnSeconds',60),
                          ('retries',1),('concurrency',2),('repeats',True),('proposedCeilingUsd','1.00')):
            spec=copy.deepcopy(self.spec);spec['limits'][key]=value
            with self.assertRaises(ValueError):P.validate_spec(spec)

    def test_stale_price_date_rate_and_source_url_cannot_be_silently_replaced(self):
        for key,value in (('checkedOn','2026-01-01'),('inputUsdPerMillion','0'),('outputUsdPerMillion','NaN'),
                          ('pricingSource','https://untrusted.invalid'),('tokenCountBilling','FREE')):
            spec=copy.deepcopy(self.spec);spec['pricing'][key]=value
            with self.assertRaises(ValueError):P.validate_spec(spec)

    def test_hidden_network_calls_and_private_tools_rejected(self):
        for key in ('webSearchCalls','tmdbCalls','fallbackCalls','availabilityProbeCalls','billingLookupCalls'):
            spec=copy.deepcopy(self.spec);spec['networkPolicy'][key]=1
            with self.assertRaises(ValueError):P.validate_spec(spec)
        spec=copy.deepcopy(self.spec);spec['adapterPolicy']['toolAllowlist'].append('get_my_interactions')
        with self.assertRaises(ValueError):P.validate_spec(spec)

    def test_fixture_turn_shape_change_cannot_expand_scope(self):
        fixture=copy.deepcopy(self.fixture);fixture['cases'][0]['turns'].append('추가 질문')
        with self.assertRaises(ValueError):P.calculate(self.spec,fixture)

    def test_generated_draft_never_grants_approval_and_excludes_unselected_cases_explicitly(self):
        artifacts=P.artifacts(self.root,self.packet,self.pin)
        draft=Q.decode(artifacts['draft-plan.json'])
        self.assertEqual('DRAFT_NOT_EXECUTABLE',draft['status'])
        for key in ('paidExecutionApproved','readAuthorized','liveReady','approvalReady','currentSpendVerified'):
            self.assertIs(draft[key],False)
        self.assertEqual('NONE',draft['executionAuthority']);self.assertEqual('NOT_REQUESTED',draft['approvalStatus'])
        self.assertEqual('0.00',draft['newReservationUsd']);self.assertEqual('UNKNOWN',draft['actualBilling'])
        self.assertEqual('NOT_SELECTED_BY_PLAN',draft['unselectedStatus'])
        self.assertEqual('NOT_RUN',draft['nextUnattemptedSelectedStatus'])
        self.assertEqual(0,draft['actualGenerationRequests']);self.assertEqual(0,draft['actualTokenCountRequests'])

    def test_invalid_manifest_pin_and_missing_source_reject_before_writing(self):
        with self.assertRaises(ValueError):P.prepare(self.root,self.packet,'0'*64)
        (self.root/P.ADDITIONAL_SOURCES[0]).unlink()
        with self.assertRaises(ValueError):P.prepare(self.root,self.packet,self.pin)
        self.assertFalse((self.root/P.WORK).exists())

    def test_new_directories_deterministic_bytes_and_old_packet_preserved(self):
        old={p.name:p.read_bytes() for p in (self.root/self.packet).iterdir()}
        one=P.prepare(self.root,self.packet,self.pin);two=P.prepare(self.root,self.packet,self.pin)
        self.assertNotEqual(one,two)
        self.assertEqual({p.name:p.read_bytes() for p in one.iterdir()},{p.name:p.read_bytes() for p in two.iterdir()})
        self.assertEqual(old,{p.name:p.read_bytes() for p in (self.root/self.packet).iterdir()})
        self.assertEqual('DRAFT_PLAN_VERIFIED_NOT_AUTHORIZED',P.verify(self.root,self.packet,self.pin,one.relative_to(self.root))['status'])

    def test_changed_budget_or_approval_extra_or_missing_file_rejected(self):
        out=P.prepare(self.root,self.packet,self.pin);path=out/'draft-plan.json';raw=path.read_bytes()
        for key,value in (('paidExecutionApproved',True),('budget',{})):
            draft=Q.decode(raw);draft[key]=value;path.write_bytes(Q.encode(draft))
            with self.assertRaises(ValueError):P.verify(self.root,self.packet,self.pin,out.relative_to(self.root))
        path.write_bytes(raw);extra=out/'extra.json';extra.write_bytes(b'{}')
        with self.assertRaises(ValueError):P.verify(self.root,self.packet,self.pin,out.relative_to(self.root))
        extra.unlink();(out/'manifest.json').unlink()
        with self.assertRaises(ValueError):P.verify(self.root,self.packet,self.pin,out.relative_to(self.root))

    def test_new_adapter_or_old_product_source_drift_rejects_frozen_draft(self):
        for relative in ('scripts/chat_quality_evidence_contract.py',Q.SOURCES[0]):
            out=P.prepare(self.root,self.packet,self.pin);path=self.root/relative;raw=path.read_bytes()
            path.write_bytes(b'CHANGED')
            with self.assertRaises(ValueError):P.verify(self.root,self.packet,self.pin,out.relative_to(self.root))
            path.write_bytes(raw)

    def test_path_escape_unknown_fields_and_nonfinite_json_rejected(self):
        with self.assertRaises(ValueError):P.verify(self.root,self.packet,self.pin,'../outside')
        spec=copy.deepcopy(self.spec);spec['paidExecutionApproved']=True
        with self.assertRaises(ValueError):P.validate_spec(spec)
        with self.assertRaises(ValueError):Q.decode(b'{"price":NaN}')
        with self.assertRaises(ValueError):Q.decode(b'{"price":1,"price":2}')


if __name__=='__main__':unittest.main()
