"""Marked public fixtures, mocked file authority in units; no real execution."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

import external_research_usage_v9_preparation_chain as J
import test_external_research_usage_v9_preparation_store as T
import test_external_research_usage_v9_connection as K
C,I,G=J.C,J.I,J.G


def authority():
    a=T.authority();index=deepcopy(a.index)
    for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(r/p):'a'*64 for p in J.SOURCES})
    return C.EvidenceAuthority(index,T.T.F.digest(index))


class ChainTests(unittest.TestCase):
    def setUp(self):
        self.a=authority();self.root=T.fixture()
        self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start();self.addCleanup(patch.stopall)
        self.h=I.issue_fixture(self.root,G.encode(T.T.parents()),self.a,enabled=True)
        self.template,_,self.unused=K.before_run(C.decode((self.root/C.PREPARED).read_bytes()))

    def attach(self,template=None):
        return J.attach_fixture(self.root,self.h,self.template if template is None else template,self.a,enabled=True)

    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_disabled_exact_bool_before_review_or_copy(self):
        with patch.object(I,'review_fixture',side_effect=AssertionError):
            for v in (False,None,0,1,'true',[],{},object()):
                with self.assertRaises(J.Rejected):J.attach_fixture(object(),object(),object(),object(),enabled=v)

    def test_attachment_preserves_issued_bytes_and_copies_only_fixed_inputs(self):
        before=self.snapshot();v=self.attach();after=self.snapshot()
        self.assertEqual('SYNTHETIC_PREPARATION_ATTACHED_REVIEW_ONLY',v['status']);self.assertFalse(v['operationallyApproved'])
        for rel,raw in before.items():self.assertEqual(raw,after[rel])
        self.assertEqual(I.FILES|J.COPIED,set(after))
        for rel in J.COPIED:self.assertEqual((self.template/rel).read_bytes(),after[rel])
        self.assertNotEqual((self.template/C.PREPARED).read_bytes(),after[C.PREPARED])
        self.assertEqual(2,self.verify.call_count)

    def test_duplicate_attachment_cannot_rewrite(self):
        self.attach();before=self.snapshot()
        with self.assertRaises(J.Rejected):self.attach()
        self.assertEqual(before,self.snapshot())

    def test_template_preparation_mismatch_consumes_slot_without_copy(self):
        p=self.template/C.PREPARED;v=C.decode(p.read_bytes());v['executionArtifacts']['working']='0'*64;p.write_bytes(G.encode(v))
        with self.assertRaisesRegex(J.Rejected,'^V9_PREPARATION_CHAIN_TEMPLATE$'):self.attach()
        self.assertTrue((self.root/J.SLOT).is_dir());self.assertEqual(I.FILES,set(self.snapshot()))
        with self.assertRaises(J.Rejected):self.attach()

    def test_partial_copy_failure_no_resume_and_canary_withheld(self):
        original=J._copy;calls=[]
        def fail(root,rel,raw):
            calls.append(rel)
            if len(calls)==2:raise OSError('CANARY_SECRET_URL')
            original(root,rel,raw)
        with patch.object(J,'_copy',side_effect=fail),self.assertRaisesRegex(J.Rejected,'^V9_PREPARATION_CHAIN_COPY$'):self.attach()
        before=self.snapshot()
        with self.assertRaises(J.Rejected):self.attach()
        self.assertEqual(before,self.snapshot())

    def test_source_changes_during_copy_rejected(self):
        original=J._copy;changed=[]
        def mutate(root,rel,raw):
            original(root,rel,raw)
            if not changed:(self.template/C.READ_APPROVAL).write_bytes(b'{}');changed.append(True)
        with patch.object(J,'_copy',side_effect=mutate),self.assertRaisesRegex(J.Rejected,'^V9_PREPARATION_CHAIN_REREAD$'):self.attach()

    def test_canonical_foreign_and_alias_template_never_copied(self):
        with self.assertRaises(J.Rejected):self.attach(C.frozen.CANONICAL)
        self.assertEqual(I.FILES,set(self.snapshot()))
        with patch.object(J,'_copy',side_effect=AssertionError),self.assertRaises(J.Rejected):self.attach()

    def test_issued_payload_or_wrong_handoff_rejected_before_consumption(self):
        with self.assertRaises(J.Rejected):J.attach_fixture(self.root,I.Handoff('0'*64,self.h.receipt_sha256),self.template,self.a,enabled=True)
        self.assertFalse((self.root/J.SLOT).exists())
        p=self.root/C.PREPARED;p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaises(J.Rejected):self.attach()
        self.assertFalse((self.root/J.SLOT).exists())

    def test_both_root_coverage_required(self):
        for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            index=deepcopy(self.a.index);index['files'].pop(str(r/J.SOURCES[0]))
            a=C.EvidenceAuthority(index,T.T.F.digest(index))
            with self.assertRaises(J.Rejected):J.attach_fixture(self.root,self.h,self.template,a,enabled=True)
        self.assertFalse((self.root/J.SLOT).exists())

    def test_cli_is_inert(self):
        out=StringIO()
        with patch.object(J,'attach_fixture',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,J.main())
        self.assertEqual('V9_PREPARATION_CHAIN_DISABLED',C.decode(out.getvalue().encode())['status'])


if __name__=='__main__':unittest.main()
