"""New public UUID fixtures only. Failed attempts are retained, never repaired."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import FrozenInstanceError
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

import external_research_usage_v9_preparation_store as I
import test_external_research_usage_v9_preparation as T
C,G,S=I.C,I.G,I.S


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        index['files'].update({str(root/rel):'a'*64 for rel in I.SOURCES})
    return C.EvidenceAuthority(index,T.F.digest(index))


def fixture():
    root=C.frozen.ROOT/C.OFFLINE/uuid.uuid4().hex;root.mkdir(parents=True)
    (root/S.MARKER).write_bytes(G.encode(S.PURPOSE))
    return root


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.root=fixture();self.a=authority();self.raw=G.encode(T.parents())
        self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start()
        self.addCleanup(patch.stopall)

    def issue(self,root=None):
        return I.issue_fixture(self.root if root is None else root,self.raw,self.a,enabled=True)

    def review(self,h,root=None):
        return I.review_fixture(self.root if root is None else root,h,self.a,enabled=True)

    def snapshot(self):
        return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_default_requires_exact_true_before_io(self):
        with patch.object(I,'_Reader',side_effect=AssertionError):
            for enabled in (False,None,0,1,'true',[],{},object()):
                with self.assertRaises(I.Rejected):I.issue_fixture(object(),object(),object(),enabled=enabled)
                with self.assertRaises(I.Rejected):I.review_fixture(object(),object(),object(),enabled=enabled)
        self.verify.assert_not_called()

    def test_exact_payload_durable_handoff_then_original_fresh_review(self):
        before=deepcopy(self.a.index)
        h=self.issue();self.assertIs(type(h),I.Handoff)
        with self.assertRaises(FrozenInstanceError):h.prepared_sha256='0'*64
        raw=(self.root/C.PREPARED).read_bytes();C.validate_prepared(C.decode(raw))
        self.assertEqual(I.sha(raw),h.prepared_sha256)
        self.assertEqual(I.sha((self.root/I.RECEIPT).read_bytes()),h.receipt_sha256)
        result=self.review(h)
        self.assertEqual('SYNTHETIC_PREPARATION_REVIEW_ONLY',result['status'])
        self.assertIs(result['operationallyApproved'],False)
        self.assertEqual(2,self.verify.call_count);self.assertEqual(before,self.a.index)
        self.assertEqual(I.FILES,set(self.snapshot()))

    def test_duplicate_issue_denied_without_changing_completed_records(self):
        h=self.issue();before=self.snapshot()
        with self.assertRaises(I.Rejected):self.issue()
        self.assertEqual(before,self.snapshot())
        self.assertEqual(self.review(h),self.review(h));self.assertEqual(3,self.verify.call_count)

    def test_invalid_input_consumes_attempt_without_prepared_or_receipt(self):
        with self.assertRaisesRegex(I.Rejected,'^V9_PREPARATION_STORE_GENERATE$'):
            I.issue_fixture(self.root,b'CANARY_SECRET',self.a,enabled=True)
        self.assertTrue((self.root/I.ATTEMPT).exists())
        self.assertFalse((self.root/C.PREPARED).exists());self.assertFalse((self.root/I.RECEIPT).exists())
        before=self.snapshot()
        with self.assertRaises(I.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.verify.assert_not_called()

    def test_concurrent_issue_only_one_winner(self):
        def attempt(_):
            try:return self.issue()
            except I.Rejected:return None
        with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(attempt,range(4)))
        winners=[x for x in out if x is not None]
        self.assertEqual(1,len(winners));self.review(winners[0]);self.assertEqual(2,self.verify.call_count)

    def test_real_foreign_alias_string_roots_rejected_before_generation(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE,self.root.parent,str(self.root),self.root/'..'/self.root.name):
            with self.assertRaises(I.Rejected):self.issue(root)
        self.verify.assert_not_called()

    def test_missing_null_falsy_truthy_malformed_marker_and_extra_empty_directory(self):
        for marker in (None,False,0,1,True,'true',[],{},dict(S.PURPOSE,extra='CANARY')):
            root=fixture();(root/S.MARKER).write_bytes(G.encode(marker))
            with self.assertRaises(I.Rejected):self.issue(root)
            self.assertFalse((root/I.SLOT).exists())
        root=fixture();(root/S.MARKER).unlink()
        with self.assertRaises(I.Rejected):self.issue(root)
        (self.root/'foreign').mkdir()
        with self.assertRaises(I.Rejected):self.issue()
        self.verify.assert_not_called()

    def test_existing_partial_slot_or_payload_never_overwritten(self):
        (self.root/I.SLOT).mkdir();(self.root/I.ATTEMPT).write_bytes(b'partial CANARY')
        before=self.snapshot()
        with self.assertRaises(I.Rejected):self.issue()
        self.assertEqual(before,self.snapshot())
        root=fixture();path=root/C.PREPARED;path.parent.mkdir(parents=True);path.write_bytes(b'OLD')
        with self.assertRaises(I.Rejected):self.issue(root)
        self.assertEqual(b'OLD',path.read_bytes());self.verify.assert_not_called()

    def test_fsync_failure_leaves_partial_attempt_and_cannot_resume(self):
        with patch.object(I.os,'fsync',side_effect=OSError('CANARY_PATH_SECRET')):
            with self.assertRaisesRegex(I.Rejected,'^V9_PREPARATION_STORE_ATTEMPT$'):self.issue()
        before=self.snapshot()
        with self.assertRaises(I.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.assertFalse((self.root/I.RECEIPT).exists())

    def test_payload_and_receipt_write_failures_leave_consumed_records(self):
        original=I._write
        for rel in (C.PREPARED,I.RECEIPT):
            root=fixture()
            def fail(reader,name,raw):
                if name==rel:raise OSError('CANARY_URL')
                return original(reader,name,raw)
            with patch.object(I,'_write',side_effect=fail),self.assertRaisesRegex(I.Rejected,'^V9_PREPARATION_STORE_WRITE$'):self.issue(root)
            self.assertTrue((root/I.ATTEMPT).exists());self.assertFalse((root/I.RECEIPT).exists())
            with self.assertRaises(I.Rejected):self.issue(root)

    def test_exact_handoff_type_and_hash_required(self):
        h=self.issue()
        for bad in (None,{},(h.prepared_sha256,h.receipt_sha256),I.Handoff('CANARY',h.receipt_sha256),
                    I.Handoff('0'*64,h.receipt_sha256),I.Handoff(h.prepared_sha256,'0'*64)):
            with self.assertRaises(I.Rejected):self.review(bad)
        self.assertEqual(1,self.verify.call_count)

    def test_payload_receipt_attempt_marker_tampering_rejected(self):
        for rel in I.FILES:
            root=fixture();h=self.issue(root);path=root/rel;path.write_bytes(path.read_bytes()+b' ')
            with self.assertRaises(I.Rejected):self.review(h,root)

    def test_receipt_owner_flags_index_and_unknown_field_rejected_even_with_new_hash(self):
        for key,value in (('owner','0'*32),('liveReady',True),('syntheticOnly',1),('paidExecutionApproved',None),
                          ('indexDigest','0'*64),('CANARY_KEY','CANARY_SECRET')):
            root=fixture();h=self.issue(root);p=root/I.RECEIPT;data=C.decode(p.read_bytes());data[key]=value
            raw=G.encode(data);p.write_bytes(raw)
            with self.assertRaises(I.Rejected):self.review(I.Handoff(h.prepared_sha256,I.sha(raw)),root)

    def test_changed_input_during_original_proof_rejected_by_reread(self):
        h=self.issue()
        def mutate(local,value):(self.root/C.PREPARED).write_bytes((self.root/C.PREPARED).read_bytes()+b' ')
        self.verify.side_effect=mutate
        with self.assertRaisesRegex(I.Rejected,'^V9_PREPARATION_STORE_REREAD$'):self.review(h)

    def test_proof_failure_withheld_without_repair(self):
        self.verify.side_effect=RuntimeError('CANARY_SECRET_URL')
        out=StringIO()
        with redirect_stdout(out),self.assertRaisesRegex(I.Rejected,'^V9_PREPARATION_STORE_GENERATE$') as err:self.issue()
        self.assertEqual('',out.getvalue());self.assertTrue(err.exception.__suppress_context__)
        self.assertFalse((self.root/I.RECEIPT).exists())

    def test_both_root_coverage_and_independent_index_digest_required(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            index=deepcopy(self.a.index);index['files'].pop(str(root/I.SOURCES[0]))
            a=C.EvidenceAuthority(index,T.F.digest(index))
            with self.assertRaises(I.Rejected):I.issue_fixture(fixture(),self.raw,a,enabled=True)
        self.verify.assert_not_called()

    def test_inventory_limits_and_reparse_rejected(self):
        h=self.issue();(self.root/'foreign').mkdir()
        with self.assertRaises(I.Rejected):self.review(h)
        root=fixture();h=self.issue(root)
        for n in range(20):(root/I.SLOT/str(n)).write_bytes(b'')
        with self.assertRaises(I.Rejected):self.review(h,root)
        original=Path.lstat
        def redirected(path,*args,**kwargs):
            value=original(path,*args,**kwargs)
            if path==self.root/S.MARKER:
                class Info:
                    st_mode=value.st_mode;st_file_attributes=0x400
                return Info()
            return value
        with patch.object(Path,'lstat',redirected),self.assertRaises(I.Rejected):self.issue()

    def test_cli_always_disabled_without_issuer(self):
        out=StringIO()
        with patch.object(I,'issue_fixture',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,I.main())
        self.assertEqual('V9_PREPARATION_STORE_DISABLED',C.decode(out.getvalue().encode())['status'])


if __name__=='__main__':unittest.main()
