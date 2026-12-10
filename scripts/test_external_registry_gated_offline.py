"""Frozen validators execute in forced synthetic roots; no operational approvals."""
from copy import deepcopy
from datetime import timedelta
from contextlib import redirect_stdout
from io import StringIO
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,sys,unittest
from unittest.mock import Mock,patch
import external_registry_gated_offline as G
import test_external_research_usage_v8_activation as legacy


def deny(event,args):
    if event.startswith(('socket.','winreg.')) or event in ('subprocess.Popen','os.system'):
        raise AssertionError('FULL_GATE_UNIT_EXTERNAL_ACCESS_FORBIDDEN')
sys.addaudithook(deny)


def index_fixture():
    return dict(schemaVersion=1,files={str(project/rel):'a'*64 for project in (G.A.O.CANONICAL,G.A.O.ECLIPSE) for rel in G.SOURCES},groups=[dict(directory=str(project/folder),pattern='*.class',members=[]) for project in (G.A.O.CANONICAL,G.A.O.ECLIPSE) for folder in (G.WORK+'/classes','target/external-registry-bound-driver-20261205/classes')])


def fixture(index=None):
    index=index_fixture() if index is None else index
    proof=G.ReferenceProof(index,G.F.digest(index));e,clock=legacy.fixture();write=G.A.V.write
    manifest=dict(syntheticOnly=True,status='SYNTHETIC_GATE_COMPATIBILITY_ONLY',parentEvidenceSha256=G.PARENT_SHA,candidatePreparationSha256=proof.digest,frozenPreparedArtifacts=G.PREPARED)
    e.path('manifest').write_text(json.dumps(manifest),encoding='utf-8')
    context=G.A.read(e.root/'synthetic-context.json');context.update(sourceManifestSha256=G.A.sha(e.path('manifest')),parentEvidenceSha256=G.PARENT_SHA);context['executionArtifacts']['working']=context['sourceManifestSha256']
    (e.root/'synthetic-context.json').write_text(json.dumps(context),encoding='utf-8')
    read=G.A.read(e.path('readApproval'))
    for key in ('sourceManifestSha256','executionArtifacts','parentEvidenceSha256'):read[key]=deepcopy(context[key])
    e.path('readApproval').write_text(json.dumps(read),encoding='utf-8');legacy.ready(e)
    grant=e.paid_claim();legacy.S.Lease(e.path('paid'),grant=grant);grant.start_driver()
    return G.OfflineGate(grant,proof),clock


class FullGateTests(unittest.TestCase):
    def setUp(self):
        self.private=patch.object(legacy.S.V,'load_private',side_effect=AssertionError('NO_PRIVATE_LOADER')).start();self.addCleanup(patch.stopall)
        for method in ('preparation','parent','candidate'):patch.object(G.ReferenceProof,method,return_value=None).start()
    def rewrite(self,p,value):p.write_text(json.dumps(value),encoding='utf-8')
    def test_frozen_full_gate_runs_before_each_of_four_receipts(self):
        gate,_=fixture()
        with patch.object(gate.grant,'validate',wraps=gate.grant.validate) as validate:
            for n in range(1,5):
                parts=gate.check(n).split('|');self.assertEqual(['ALLOW',str(n)],parts[:2]);self.assertEqual(gate.grant.binding['approvalSha256'],parts[2])
            self.assertEqual(8,validate.call_count)
        self.assertEqual(4,gate.proof.parent.call_count);self.private.assert_not_called()
    def test_constructor_rejects_forged_or_real_mode_before_io(self):
        proof=G.ReferenceProof(index_fixture(),G.F.digest(index_fixture()))
        for value in (None,Mock(),object()):
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_SYNTHETIC_ONLY$'):G.OfflineGate(value,proof)
        gate,_=fixture();gate.grant.engine.synthetic=False
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_SYNTHETIC_ONLY$'):G.OfflineGate(gate.grant,proof)
    def test_expiry_and_future_time_block_before_proofs(self):
        for delta in (timedelta(minutes=21),timedelta(minutes=-2)):
            gate,clock=fixture();clock[0]+=delta
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
        self.assertEqual(0,gate.proof.preparation.call_count)
    def test_approval_bytes_cannot_be_repaired_after_failure(self):
        gate,_=fixture();p=gate.grant.engine.path('paidApproval');original=p.read_bytes();p.write_bytes(original+b' ')
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
        p.write_bytes(original)
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_CONSUMED$'):gate.check(1)
    def test_read_receipt_drift_is_still_frozen_rejection(self):
        gate,_=fixture();p=gate.grant.engine.path('fresh')/'tmdb/attempt-1.lock';p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
    def test_facts_budget_model_or_parent_changes_cannot_rebind_claim(self):
        for key,value in (('newCapUsd','1.51'),('confirmedSpendUsd','0.96'),('parentEvidenceSha256','0'*64),('scope','EXTERNAL_RESEARCH_USAGE_V7'),('accountIds',[1,2])):
            gate,_=fixture();p=gate.grant.engine.path('paidApproval');doc=G.A.read(p);doc[key]=value;self.rewrite(p,doc)
            with self.subTest(key=key),self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
    def test_stale_facts_remain_rejected_even_with_refreshed_synthetic_hashes(self):
        gate,_=fixture();e=gate.grant.engine;p=e.path('fresh')/'operator-facts.json';doc=G.A.read(p);doc['pricing']['observedAt']='2026-12-02T00:00:00+00:00';self.rewrite(p,doc)
        approval=G.A.read(e.path('paidApproval'));approval['operatorFactsSha256']=G.A.sha(p);self.rewrite(e.path('paidApproval'),approval)
        with patch.object(e,'validate_facts',wraps=e.validate_facts) as validate:
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
            validate.assert_called_once()
    def test_manifest_candidate_index_rebinding_rejected(self):
        gate,_=fixture();p=gate.grant.engine.path('manifest');doc=G.A.read(p);doc['candidatePreparationSha256']='0'*64;self.rewrite(p,doc)
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
    def test_each_proof_failure_has_fixed_phase_and_sticky_stop(self):
        for method,phase in (('preparation','PREPARATION'),('parent','PARENT'),('candidate','CANDIDATE')):
            gate,_=fixture()
            with patch.object(gate.proof,method,side_effect=RuntimeError('CANARY_DO_NOT_EMIT')):
                with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_'+phase+'$') as error:gate.check(1)
            self.assertNotIn('CANARY',str(error.exception));self.assertIsNone(error.exception.__cause__)
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_CONSUMED$'):gate.check(1)
    def test_proof_order_stops_before_later_checks(self):
        gate,_=fixture();gate.proof.preparation.side_effect=RuntimeError()
        with self.assertRaises(G.OfflineGateStopped):gate.check(1)
        self.assertEqual(0,gate.proof.parent.call_count);self.assertEqual(0,gate.proof.candidate.call_count)
    def test_owner_launch_and_terminal_tampering_are_frozen_failures(self):
        for kind in ('owner','launch','terminal'):
            gate,_=fixture();folder=gate.grant.engine.path('paid')
            if kind=='terminal':self.rewrite(folder/'stopped.json',dict(syntheticOnly=True))
            else:
                p=folder/'activation-binding.json';value=G.A.read(p);value['owner' if kind=='owner' else 'launchId']='0'*32;self.rewrite(p,value)
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_APPROVAL$'):gate.check(1)
    def test_sequence_bool_gap_and_repeated_request_reject(self):
        for value in (True,0,2,5,None):
            gate,_=fixture()
            with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_PROTOCOL$'):gate.check(value)
        gate,_=fixture();gate.check(1)
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_PROTOCOL$'):gate.check(1)
    def test_receipt_remains_stable_and_fifth_request_stops(self):
        gate,_=fixture();values=[gate.check(n).split('|')[2:] for n in range(1,5)];self.assertTrue(all(v==values[0] for v in values))
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_PROTOCOL$'):gate.check(5)
    def test_same_sequence_concurrency_has_one_winner(self):
        gate,_=fixture()
        def attempt(_):
            try:gate.check(1);return 1
            except G.OfflineGateStopped:return 0
        with ThreadPoolExecutor(max_workers=2) as pool:self.assertEqual(1,sum(pool.map(attempt,range(2))))
    def test_digest_and_coverage_are_not_optional(self):
        index=index_fixture()
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_INDEX$'):G.ReferenceProof(index,'0'*64)
        index['files'].pop(next(iter(index['files'])))
        with self.assertRaisesRegex(G.OfflineGateStopped,'^OFFLINE_GATE_COVERAGE$'):G.ReferenceProof(index,G.F.digest(index))
    def test_proof_index_is_copied(self):
        index=index_fixture();proof=G.ReferenceProof(index,G.F.digest(index));index['files'].clear();self.assertTrue(proof.index['files'])
    def test_default_entry_cannot_claim_or_load_private_values(self):
        with patch.object(G.A,'claim',side_effect=AssertionError('NO_CLAIM')),redirect_stdout(StringIO()) as out:self.assertEqual(0,G.main())
        self.assertEqual(dict(status='FULL_GATE_OFFLINE_DISABLED',actualCalls=0),json.loads(out.getvalue()));self.private.assert_not_called()


if __name__=='__main__':unittest.main()
