"""Synthetic public parents only; no network, registry or subprocess access."""
from copy import deepcopy
from contextlib import redirect_stdout
import hashlib
from io import StringIO
import unittest
from unittest.mock import patch

import external_research_usage_v9_preparation as G
import test_external_research_usage_v9_contract as T
import external_fresh_artifact_proof as F
C = G.C


def authority():
    index = T.authority_index()
    for root in (C.frozen.CANONICAL, C.frozen.ECLIPSE):
        index['files'].update({str(root/rel): 'a'*64 for rel in G.SOURCES})
    return C.EvidenceAuthority(index, F.digest(index))


def parents():
    return dict(parentRegistries={k: dict(launchId='d'*32, approvalSha256='e'*64, sha256='f'*64)
        for k in ('v1','v2','v3','v4','v6')},
        parentTerminals={k: dict(stage='DRIVER_STOPPED_REVIEW_REQUIRED', scenario=None,
            reservedUsd='0', journalSha256='1'*64) for k in ('v1','v2','v3','v4','v6')})


class PreparationTests(unittest.TestCase):
    def setUp(self):
        self.authority = authority()
        self.raw = G.encode(parents())
        self.verify = patch.object(C.EvidenceAuthority, 'verify', autospec=True).start()
        self.addCleanup(patch.stopall)

    def generate(self, raw=None, authority=None):
        return G.generate(self.raw if raw is None else raw,
                          self.authority if authority is None else authority, enabled=True)

    def test_disabled_exact_bool_before_any_input_or_authority_access(self):
        with patch.object(C, 'decode', side_effect=AssertionError), patch.object(C.EvidenceAuthority, 'artifacts', side_effect=AssertionError):
            for enabled in (False, None, 0, 1, 'true', [], {}, object()):
                with self.subTest(enabled=type(enabled).__name__), self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_DISABLED$'):
                    G.generate(object(), object(), enabled=enabled)
        self.verify.assert_not_called()

    def test_independent_exact_preparation_and_round_trip(self):
        raw = self.generate()
        self.assertIs(type(raw), bytes)
        value = C.decode(raw); C.validate_prepared(value)
        self.assertEqual(C.PREPARED_KEYS, set(value))
        self.assertIs(value['liveReady'], False); self.assertIs(value['paidExecutionApproved'], False)
        self.assertEqual(parents(), {k:value[k] for k in G.PARENTS})
        self.assertEqual(self.authority.artifacts(), value['executionArtifacts'])
        self.assertEqual(G.encode(value), raw)
        self.assertEqual(64, len(hashlib.sha256(raw).hexdigest()))
        self.verify.assert_called_once()
        self.assertIsNot(self.verify.call_args.args[0], self.authority)

    def test_deterministic_no_cache_every_call_original_authority(self):
        before = deepcopy(self.authority.index)
        self.assertEqual(self.generate(), self.generate())
        self.assertEqual(2, self.verify.call_count)
        self.assertEqual(before, self.authority.index)
        self.assertEqual(G.encode(parents()), self.raw)

    def test_generator_has_no_file_creation_or_writer(self):
        from pathlib import Path
        with patch('builtins.open',side_effect=AssertionError), \
             patch.object(Path,'open',side_effect=AssertionError), \
             patch.object(Path,'mkdir',side_effect=AssertionError), \
             patch.object(Path,'write_bytes',side_effect=AssertionError), \
             patch.object(Path,'write_text',side_effect=AssertionError):
            C.validate_prepared(C.decode(self.generate()))

    def test_missing_extra_parent_and_unknown_fields_rejected(self):
        values = []
        for key in G.PARENTS:
            p=parents();p.pop(key);values.append(p)
            p=parents();p[key].pop('v6');values.append(p)
            p=parents();p[key]['v5']=deepcopy(p[key]['v4']);values.append(p)
        p=parents();p['CANARY_SECRET']='CANARY_URL';values.append(p)
        for p in values:
            with self.assertRaises(G.Rejected) as err:self.generate(G.encode(p))
            self.assertNotIn('CANARY', str(err.exception))
        self.verify.assert_not_called()

    def test_null_falsy_truthy_and_wrong_parent_types(self):
        for value in (None, False, 0, 1, True, '', 'true', [], {}):
            for key in G.PARENTS:
                p=parents();p[key]=value
                with self.subTest(key=key, value=value), self.assertRaises(G.Rejected):self.generate(G.encode(p))
        self.verify.assert_not_called()

    def test_terminal_and_hash_constraints_unchanged(self):
        for key,value in (('reservedUsd',0),('reservedUsd','0.30'),('scenario',True),('stage','READY'),('journalSha256','CANARY')):
            p=parents();p['parentTerminals']['v6'][key]=value
            with self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_INPUT$'):self.generate(G.encode(p))
        p=parents();p['parentRegistries']['v1']['launchId']='f'*64
        with self.assertRaises(G.Rejected):self.generate(G.encode(p))
        self.verify.assert_not_called()

    def test_malformed_duplicate_nan_depth_nodes_and_bytes_bounds(self):
        samples=[b'', b'null', b'[]', b'\xff', b'{"parentRegistries":{},"parentRegistries":{}}',
            b'{"x":NaN}', b' '* (C.MAX_BYTES+1), b'['*20+b'0'+b']'*20,
            G.encode({'x':[0]*(C.MAX_NODES+1)}), G.encode({'x':'a'*4097})]
        for raw in samples:
            with self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_INPUT$'):self.generate(raw)
        for raw in (bytearray(self.raw), 'CANARY', {}, None):
            with self.assertRaises(G.Rejected):G.generate(raw,self.authority,enabled=True)
        self.verify.assert_not_called()

    def test_authority_exact_type_digest_and_both_root_coverage(self):
        class Impostor(C.EvidenceAuthority):pass
        for item in (object(), object.__new__(Impostor)):
            with self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_AUTHORITY$'):self.generate(authority=item)
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            for rel in G.SOURCES:
                index=deepcopy(self.authority.index);index['files'].pop(str(root/rel))
                a=C.EvidenceAuthority(index,F.digest(index))
                with self.assertRaises(G.Rejected):self.generate(authority=a)
        self.authority.index['files'].clear()
        with self.assertRaises(G.Rejected):self.generate()
        self.verify.assert_not_called()

    def test_contract_hashes_must_match_between_checkouts(self):
        index=deepcopy(self.authority.index)
        index['files'][str(C.frozen.ECLIPSE/'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md')]='b'*64
        with self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_AUTHORITY$'):
            self.generate(authority=C.EvidenceAuthority(index,F.digest(index)))
        self.verify.assert_not_called()

    def test_authenticity_failure_canary_not_exposed_and_no_stdout(self):
        self.verify.side_effect=RuntimeError('CANARY_SECRET_URL_QUERY')
        out=StringIO()
        with redirect_stdout(out), self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_PROOF$') as err:self.generate()
        self.assertEqual('',out.getvalue());self.assertTrue(err.exception.__suppress_context__)

    def test_result_mutation_rejected(self):
        def mutate(local, value):value['parentRegistries']['v1']['sha256']='0'*64
        self.verify.side_effect=mutate
        with self.assertRaisesRegex(G.Rejected, '^V9_PREPARATION_RESULT$'):self.generate()

    def test_caller_index_mutation_does_not_change_local_snapshot(self):
        expected=self.authority.artifacts()
        def mutate(local,value):self.authority.index['files'].clear()
        self.verify.side_effect=mutate
        self.assertEqual(expected,C.decode(self.generate())['executionArtifacts'])

    def test_cli_always_disabled_without_generate(self):
        out=StringIO()
        with patch.object(G,'generate',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,G.main())
        self.assertEqual('V9_PREPARATION_DISABLED',C.decode(out.getvalue().encode())['status'])


if __name__=='__main__':unittest.main()
