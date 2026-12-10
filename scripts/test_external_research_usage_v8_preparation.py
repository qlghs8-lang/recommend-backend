from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import external_research_usage_v8_operational as O
import external_research_usage_v8_gate as G
import test_external_research_usage_v8_activation as fixtures


class GraphCoverageTests(unittest.TestCase):
    def setUp(self):
        self.legacy=O.read_map(O.CANONICAL/O.WORK/'legacy-public-index.json')
        self.index=deepcopy(self.legacy)
        self.index['files'].update(O._parent_hashes(G.read_map(O.CANONICAL/G.PARENT_MAP)))
        for root in (O.CANONICAL,O.ECLIPSE):
            for rel in O._extra_rels():self.index['files'].setdefault(str(root/rel),'1'*64)
            names=['V8JUnit.class','com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedCheck.class',
                   'com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedTest.class']
            self.index['groups'].append(dict(directory=str(root/O.WORK/'classes'),pattern='*.class',members=names))
            for name in names:self.index['files'][str(root/O.WORK/'classes'/name)]='2'*64
        self.index['groups'].append(O._read_parent_group(G.read_map(O.CANONICAL/G.PARENT_MAP)))
        self.index['files'][str(O.CANONICAL/O.WORK/'legacy-public-index.json')]=O.LEGACY_INDEX_SHA
        self.index['files'][str(O.CANONICAL/O.WORK/'legacy-proof-equivalence.json')]=O.LEGACY_REPORT_SHA

    def rejects(self):
        with self.assertRaises((G.V.P.PreparationError,KeyError,ValueError)):O._coverage(self.index)

    def test_complete_declared_graph_has_no_undeclared_inputs(self):O._coverage(self.index)

    def test_omitted_legacy_leaf_rejected_even_if_new_index_digest_is_refreshed(self):
        del self.index['files'][next(iter(self.legacy['files']))];self.rejects()

    def test_legacy_leaf_hash_cannot_be_repinned(self):
        self.index['files'][next(iter(self.legacy['files']))]='0'*64;self.rejects()

    def test_legacy_exact_group_cannot_be_deleted(self):
        self.index['groups'].pop(0);self.rejects()

    def test_unknown_file_or_class_injection_rejected(self):
        self.index['files'][str(O.CANONICAL/'target/arbitrary.json')]='a'*64;self.rejects()
        del self.index['files'][str(O.CANONICAL/'target/arbitrary.json')]
        group=self.index['groups'][-1];group['members'].append('com/example/recommend/chat/client/OpenAiClient.class')
        self.index['files'][str(Path(group['directory'])/group['members'][-1])]='b'*64;self.rejects()

    def test_missing_new_source_or_extra_group_rejected(self):
        del self.index['files'][str(O.CANONICAL/O.FILES[0])];self.rejects()
        self.index['files'][str(O.CANONICAL/O.FILES[0])]='1'*64
        self.index['groups'].append(deepcopy(self.index['groups'][-1]));self.rejects()

    def test_fixed_legacy_index_and_report_anchors_cannot_be_refreshed(self):
        key=str(O.CANONICAL/O.WORK/'legacy-proof-equivalence.json')
        self.index['files'][key]='0'*64;self.rejects()

    def test_actual_parent_map_digest_is_fixed_before_any_parent_walk(self):
        original=G.sha
        with patch.object(G,'sha',side_effect=lambda p:'0'*64 if p==O.CANONICAL/G.PARENT_MAP else original(p)):
            with self.assertRaises(G.V.P.PreparationError):G.parent_evidence()

    def test_consumed_read_leaf_and_exact_group_cannot_be_omitted(self):
        key=str(O.CANONICAL/G.frozen_v7.FRESH/'stopped.json')
        original=self.index['files'].pop(key);self.rejects()
        self.index['files'][key]=original
        self.index['groups'][-1]['members'].pop();self.rejects()

    def test_parent_projection_uses_canonical_spelling_without_repinning(self):
        parent=G.read_map(O.CANONICAL/G.PARENT_MAP)
        normalized=O._parent_hashes(parent)
        self.assertEqual(156,len(normalized))
        for path,h in parent['files'].items():self.assertEqual(h,normalized[str(Path(path))])
        self.assertTrue(all(str(Path(p))==p for p in normalized))
        alias=O.CANONICAL/'target'
        with self.assertRaises(G.V.P.PreparationError):
            O._parent_hashes(dict(files={str(alias):'a'*64,alias.as_posix():'a'*64}))


class NewSuccessorContractTests(unittest.TestCase):
    def setUp(self):self.engine,_=fixtures.fixture();_,_,self.paid=fixtures.ready(self.engine)

    def test_earlier_three_parent_approval_is_rejected(self):
        value=deepcopy(self.paid);value['explicitSuccessorOfConsumedV1V2V3']=True
        del value['explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly']
        with self.assertRaises(G.V.P.PreparationError):G.validate_document(value,self.engine.context(),paid=True,current=self.engine.now())

    def test_fourth_parent_cannot_be_omitted_from_matching_expected_context(self):
        value=deepcopy(self.paid);del value['parentRegistries']['v4']
        expected=dict(self.engine.context(),readinessSha256=value['readinessSha256'],operatorFactsSha256=value['operatorFactsSha256'],parentRegistries=value['parentRegistries'])
        with self.assertRaises(G.V.P.PreparationError):G.validate_document(value,expected,paid=True,current=self.engine.now())

    def test_prior_087_cannot_replace_retained_089(self):
        value=deepcopy(self.paid);value['unresolvedReservationsUsd']='0.87'
        expected=dict(self.engine.context(),readinessSha256=value['readinessSha256'],operatorFactsSha256=value['operatorFactsSha256'])
        with self.assertRaises(G.V.P.PreparationError):G.validate_document(value,expected,paid=True,current=self.engine.now())

    def test_future_real_paths_are_absent_and_fake_claims_are_synthetic(self):
        for root in (O.CANONICAL,O.ECLIPSE):
            for rel in (O.REGISTRY,O.PAID,O.FRESH):self.assertFalse((root/rel).exists())
        grant=self.engine.paid_claim();self.assertTrue(grant.synthetic)
        self.assertTrue(G.read(self.engine.path('registry')/'successor.lock')['syntheticOnly'])


if __name__=='__main__':unittest.main()
