"""Shared issuance core in marked UUIDs; operational issue/review never enabled."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import redirect_stdout
from dataclasses import FrozenInstanceError
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

import external_research_usage_v9_preparation_issuer as E
import external_fresh_artifact_proof as F
import test_external_research_usage_v9_preparation_store as T
C,G,I=E.C,E.G,E.I


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(root/rel):'a'*64 for rel in E.SOURCES})
    return C.EvidenceAuthority(index,F.digest(index))


class IssuerTests(unittest.TestCase):
    def setUp(self):
        self.root=T.fixture();self.a=authority();self.raw=G.encode(T.T.parents())
        self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start();self.addCleanup(patch.stopall)

    def issue(self,root=None):return E.issue_fixture(self.root if root is None else root,self.raw,self.a,enabled=True)
    def review(self,h,root=None):return E.review_fixture(self.root if root is None else root,h,self.a,enabled=True)
    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_all_public_entries_default_exact_bool_before_io(self):
        with patch.object(E,'_issue',side_effect=AssertionError),patch.object(E,'_review',side_effect=AssertionError):
            for enabled in (False,None,0,1,'true',[],{},object()):
                for call in (lambda:E.issue(object(),object(),enabled=enabled),lambda:E.review(object(),object(),enabled=enabled),
                             lambda:E.issue_fixture(object(),object(),object(),enabled=enabled),lambda:E.review_fixture(object(),object(),object(),enabled=enabled)):
                    with self.assertRaises(E.Rejected):call()

    def test_pure_operational_route_accepts_only_fixed_root_and_cwd(self):
        E._route(C.frozen.CANONICAL,C.frozen.CANONICAL,False)
        for root,cwd in ((C.frozen.ECLIPSE,C.frozen.ECLIPSE),(C.frozen.CANONICAL,C.frozen.ECLIPSE),
                         (self.root,C.frozen.CANONICAL),(C.frozen.CANONICAL,Path('.'))):
            with self.assertRaises(E.Rejected):E._route(root,cwd,False)
        with self.assertRaises(E.Rejected):E._route(C.frozen.CANONICAL,C.frozen.CANONICAL,1)

    def test_pure_operational_metadata_has_false_mode_and_no_approval(self):
        attempt=E._attempt('a'*32,False,None);receipt=E._receipt('a'*32,False,'b'*64,'c'*64,'d'*64)
        self.assertIs(attempt['syntheticOnly'],False);self.assertIsNone(attempt['fixtureMarkerSha256'])
        self.assertIs(receipt['syntheticOnly'],False);self.assertIs(receipt['liveReady'],False)
        self.assertIs(receipt['paidExecutionApproved'],False);self.assertEqual('PREPARED_NOT_APPROVED',receipt['status'])

    def test_shared_core_issue_readback_handoff_and_original_authority(self):
        h=self.issue();self.assertIs(type(h),E.Handoff);self.assertIs(h.synthetic_only,True)
        with self.assertRaises(FrozenInstanceError):h.synthetic_only=False
        value=C.decode((self.root/C.PREPARED).read_bytes());C.validate_prepared(value)
        self.assertEqual(h.prepared_sha256,I.sha((self.root/C.PREPARED).read_bytes()))
        result=self.review(h);self.assertIs(result['operationallyApproved'],False);self.assertIs(result['syntheticOnly'],True)
        self.assertEqual(2,self.verify.call_count)
        self.assertEqual(E.FILES|{E.S.MARKER},set(self.snapshot()))

    def test_duplicate_issue_preserves_records_and_review_is_repeatable(self):
        h=self.issue();before=self.snapshot()
        with self.assertRaises(E.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.assertEqual(self.review(h),self.review(h))
        self.assertEqual(3,self.verify.call_count)

    def test_concurrent_shared_core_single_winner(self):
        def attempt(_):
            try:return self.issue()
            except E.Rejected:return None
        with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(attempt,range(4)))
        good=[h for h in out if h is not None];self.assertEqual(1,len(good));self.review(good[0])

    def test_invalid_input_and_proof_failure_leave_consumed_attempt(self):
        with self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_GENERATE$'):
            E.issue_fixture(self.root,b'CANARY_SECRET',self.a,enabled=True)
        self.assertTrue((self.root/E.ATTEMPT).exists());self.assertFalse((self.root/E.RECEIPT).exists())
        before=self.snapshot()
        with self.assertRaises(E.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.verify.assert_not_called()

    def test_existing_empty_or_partial_directory_not_resumed(self):
        p=self.root/E.DIRECTORY;p.mkdir(parents=True)
        with self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_CONSUME$'):self.issue()
        (self.root/E.ATTEMPT).write_bytes(b'PARTIAL')
        with self.assertRaises(E.Rejected):self.issue()
        self.assertEqual(b'PARTIAL',(self.root/E.ATTEMPT).read_bytes())

    def test_blocked_successor_paths_stop_before_consumption(self):
        for rel in E.BLOCKED:
            root=T.fixture();p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'OLD_PUBLIC')
            with self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_ROOT$'):self.issue(root)
            self.assertEqual(b'OLD_PUBLIC',p.read_bytes());self.assertFalse((root/E.DIRECTORY).exists())

    def test_fsync_and_payload_write_failures_no_repair_or_handoff(self):
        with patch.object(E.os,'fsync',side_effect=OSError('CANARY')):
            with self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_ATTEMPT$'):self.issue()
        before=self.snapshot()
        with self.assertRaises(E.Rejected):self.issue()
        self.assertEqual(before,self.snapshot())
        root=T.fixture();original=E._write
        def fail(reader,rel,raw):
            if rel==C.PREPARED:raise OSError('CANARY')
            return original(reader,rel,raw)
        with patch.object(E,'_write',side_effect=fail),self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_WRITE$'):self.issue(root)
        self.assertFalse((root/E.RECEIPT).exists())

    def test_mode_hash_and_handoff_type_cannot_be_substituted(self):
        h=self.issue()
        for bad in (None,{},I.Handoff(h.prepared_sha256,h.receipt_sha256),E.Handoff(h.prepared_sha256,h.receipt_sha256,False),
                    E.Handoff(h.prepared_sha256,h.receipt_sha256,1),E.Handoff('0'*64,h.receipt_sha256,True)):
            with self.assertRaises(E.Rejected):self.review(bad)
        self.assertEqual(1,self.verify.call_count)

    def test_payload_marker_attempt_and_receipt_tampering_rejected(self):
        for rel in E.FILES|{E.S.MARKER}:
            root=T.fixture();h=self.issue(root);p=root/rel;p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(E.Rejected):self.review(h,root)

    def test_receipt_exact_shape_mode_flags_and_owner_even_with_changed_hash(self):
        for key,value in (('syntheticOnly',False),('liveReady',True),('owner','0'*32),('indexDigest','0'*64),('CANARY_KEY','CANARY_VALUE')):
            root=T.fixture();h=self.issue(root);p=root/E.RECEIPT;v=C.decode(p.read_bytes());v[key]=value;raw=G.encode(v);p.write_bytes(raw)
            with self.assertRaises(E.Rejected):self.review(E.Handoff(h.prepared_sha256,I.sha(raw),True),root)

    def test_record_changes_during_proof_rejected(self):
        h=self.issue()
        def mutate(local,value):(self.root/C.PREPARED).write_bytes((self.root/C.PREPARED).read_bytes()+b' ')
        self.verify.side_effect=mutate
        with self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_REREAD$'):self.review(h)

    def test_missing_null_falsy_truthy_markers_and_real_alias_roots_rejected(self):
        for value in (None,False,0,1,True,'true',[],{}):
            root=T.fixture();(root/E.S.MARKER).write_bytes(G.encode(value))
            with self.assertRaises(E.Rejected):self.issue(root)
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE,self.root.parent,str(self.root),self.root/'..'/self.root.name):
            with self.assertRaises(E.Rejected):self.issue(root)
        self.verify.assert_not_called()

    def test_both_root_new_source_coverage_required(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            index=deepcopy(self.a.index);index['files'].pop(str(root/E.SOURCES[0]));a=C.EvidenceAuthority(index,F.digest(index))
            with self.assertRaises(E.Rejected):E.issue_fixture(T.fixture(),self.raw,a,enabled=True)
        self.verify.assert_not_called()

    def test_bounded_inventory_and_unknown_exception_canary_not_exposed(self):
        h=self.issue();(self.root/E.DIRECTORY/'foreign.json').write_bytes(b'CANARY')
        with self.assertRaises(E.Rejected):self.review(h)
        self.verify.side_effect=RuntimeError('CANARY_SECRET_URL')
        out=StringIO()
        with redirect_stdout(out),self.assertRaisesRegex(E.Rejected,'^V9_PREPARATION_ISSUER_GENERATE$') as err:self.issue(T.fixture())
        self.assertEqual('',out.getvalue());self.assertTrue(err.exception.__suppress_context__)

    def test_cli_never_activates_operational_issuer(self):
        out=StringIO()
        with patch.object(E,'issue',side_effect=AssertionError),patch.object(E,'review',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,E.main())
        self.assertEqual('V9_PREPARATION_ISSUER_DISABLED',C.decode(out.getvalue().encode())['status'])


if __name__=='__main__':unittest.main()
