"""Same claim core in new public fixtures; no operational claim calls."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import redirect_stdout
from datetime import timedelta
from io import StringIO
import json
import unittest
from unittest.mock import patch

import external_research_usage_v9_read_claim as K
import external_fresh_artifact_proof as F
import test_external_research_usage_v9_read_approval as T
C,A,E,G,I,S=K.C,K.A,K.E,K.G,K.I,K.S
NOW=T.NOW


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(root/p):'a'*64 for p in K.SOURCES})
    return C.EvidenceAuthority(index,F.digest(index))


class ClaimTests(unittest.TestCase):
    def setUp(self):
        self.a=authority();self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start();self.addCleanup(patch.stopall)
        self.root,self.ph,self.ah=self.fresh();self.verify.reset_mock()

    def fresh(self):
        root=T.T.T.fixture();ph=E.issue_fixture(root,G.encode(T.B.parents()),self.a,enabled=True)
        ah=A.issue_fixture(root,ph,G.encode(T.intent(ph)),self.a,enabled=True,clock=lambda:NOW)
        return root,ph,ah
    def claim(self,clock=lambda:NOW):return K.claim_fixture(self.root,self.ph,self.ah,self.a,enabled=True,clock=clock)
    def review(self,h,clock=lambda:NOW):return K.review_fixture(self.root,h,self.ph,self.ah,self.a,enabled=True,clock=clock)
    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_all_entries_disabled_before_io_exact_bool(self):
        with patch.object(K,'_issue',side_effect=AssertionError),patch.object(K,'_review',side_effect=AssertionError):
            for v in (False,None,0,1,'true',[],{},object()):
                for call in (lambda:K.claim(object(),object(),object(),enabled=v),lambda:K.review(object(),object(),object(),object(),enabled=v),
                             lambda:K.claim_fixture(object(),object(),object(),object(),enabled=v),lambda:K.review_fixture(object(),object(),object(),object(),object(),enabled=v)):
                    with self.assertRaises(K.Rejected):call()

    def test_original_claim_schema_authorization_bytes_and_bound_handoff(self):
        before=self.snapshot();h=self.claim();claim=C.decode((self.root/K.RUN).read_bytes())
        self.assertEqual({'scope','owner','syntheticOnly','approvalSha256','startedAt'},set(claim))
        self.assertIs(claim['syntheticOnly'],False);self.assertEqual(h.owner,claim['owner']);self.assertIs(h.synthetic_only,True)
        self.assertEqual(before[C.READ_APPROVAL],(self.root/K.AUTH).read_bytes())
        for p,v in before.items():self.assertEqual(v,self.snapshot()[p])
        result=self.review(h);self.assertEqual('READ_CLAIM_REVIEW_ONLY',result['status']);self.assertIs(result['operationallyApproved'],False)
        self.assertEqual(2,self.verify.call_count)

    def test_original_raw_approval_hash_is_used_without_reserialization(self):
        raw=(self.root/C.READ_APPROVAL).read_bytes();doc=C.decode(raw)
        pretty=json.dumps(doc,indent=2).encode();self.assertNotEqual(I.sha(raw),I.sha(pretty))
        claim=K._claim('a'*32,I.sha(pretty),NOW.isoformat())
        K._validate_claim(claim,doc,NOW,I.sha(pretty))
        with self.assertRaises(Exception):K._validate_claim(claim,doc,NOW,I.sha(G.encode(doc)))

    def test_duplicate_claim_preserves_bytes_review_repeatable(self):
        h=self.claim();before=self.snapshot()
        with self.assertRaises(K.Rejected):self.claim()
        self.assertEqual(before,self.snapshot());self.assertEqual(self.review(h),self.review(h))

    def test_concurrent_single_claim_winner(self):
        def attempt(_):
            try:return self.claim()
            except K.Rejected:return None
        with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(attempt,range(4)))
        good=[h for h in results if h is not None];self.assertEqual(1,len(good));self.review(good[0])

    def test_existing_read_directory_never_overwritten(self):
        (self.root/C.FRESH).mkdir();(self.root/K.RUN).write_bytes(b'OLD_PUBLIC_CLAIM')
        before=self.snapshot()
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_ROOT$'):self.claim()
        self.assertEqual(before,self.snapshot());self.assertFalse((self.root/K.DIRECTORY).exists())

    def test_partial_audit_slot_never_resumed(self):
        (self.root/K.DIRECTORY).mkdir();(self.root/K.ATTEMPT).write_bytes(b'PARTIAL')
        before=self.snapshot()
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_CONSUME$'):self.claim()
        self.assertEqual(before,self.snapshot());self.assertFalse((self.root/C.FRESH).exists())

    def test_expired_approval_consumes_audit_without_claim(self):
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_INPUT$'):self.claim(clock=lambda:NOW+timedelta(minutes=31))
        self.assertTrue((self.root/K.ATTEMPT).is_file());self.assertFalse((self.root/C.FRESH).exists())
        with self.assertRaises(K.Rejected):self.claim()

    def test_expiration_in_upstream_proof_never_creates_claim(self):
        times=iter((NOW,NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_PROOF$'):self.claim(clock=lambda:next(times))
        self.assertFalse((self.root/C.FRESH).exists())

    def test_expiration_after_writes_never_hands_off_or_resumes(self):
        times=iter((NOW,NOW,NOW,NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_VALIDITY$'):self.claim(clock=lambda:next(times))
        before=self.snapshot()
        with self.assertRaises(K.Rejected):self.claim()
        self.assertEqual(before,self.snapshot())

    def test_expiration_after_review_proof_rejected(self):
        h=self.claim();times=iter((NOW,NOW,NOW,NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_VALIDITY$'):self.review(h,clock=lambda:next(times))

    def test_fsync_failure_preserves_audit_and_blocks_resume(self):
        with patch.object(K.os,'fsync',side_effect=OSError('CANARY_SECRET')):
            with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_ATTEMPT$'):self.claim()
        before=self.snapshot()
        with self.assertRaises(K.Rejected):self.claim()
        self.assertEqual(before,self.snapshot());self.assertFalse((self.root/C.FRESH).exists())

    def test_authorization_copy_failure_retains_partial_claim(self):
        original=K._write
        def fail(reader,rel,raw):
            if rel==K.AUTH:raise OSError('CANARY_SECRET_URL')
            return original(reader,rel,raw)
        with patch.object(K,'_write',side_effect=fail),self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_WRITE$'):self.claim()
        self.assertTrue((self.root/K.RUN).exists());self.assertFalse((self.root/K.RECEIPT).exists())
        before=self.snapshot()
        with self.assertRaises(K.Rejected):self.claim()
        self.assertEqual(before,self.snapshot())

    def test_original_owner_mode_timestamp_contract(self):
        raw=(self.root/C.READ_APPROVAL).read_bytes();doc=C.decode(raw);good=K._claim('a'*32,I.sha(raw),NOW.isoformat())
        for key,value in (('owner',None),('owner',True),('owner','a'),('syntheticOnly',True),('syntheticOnly',0),
                          ('startedAt',None),('startedAt',NOW.replace(tzinfo=None).isoformat()),
                          ('startedAt',(NOW-timedelta(minutes=1)).isoformat()),('startedAt',(NOW+timedelta(minutes=1)).isoformat())):
            bad=dict(good);bad[key]=value
            with self.assertRaises(Exception):K._validate_claim(bad,doc,NOW,I.sha(raw))

    def test_approval_changes_during_original_proof_rejected(self):
        def mutate(local,value):(self.root/C.READ_APPROVAL).write_bytes((self.root/C.READ_APPROVAL).read_bytes()+b' ')
        self.verify.side_effect=mutate
        with self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_PROOF$'):self.claim()
        self.assertFalse((self.root/C.FRESH).exists())

    def test_both_root_new_code_coverage_required(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            index=deepcopy(self.a.index);index['files'].pop(str(root/K.SOURCES[0]));a=C.EvidenceAuthority(index,F.digest(index))
            folder,ph,ah=self.fresh()
            with self.assertRaises(K.Rejected):K.claim_fixture(folder,ph,ah,a,enabled=True,clock=lambda:NOW)

    def test_stopped_claim_is_not_reviewable_and_claim_does_not_resume(self):
        h=self.claim();(self.root/K.STOP).write_bytes(b'PUBLIC_STOPPED')
        before=self.snapshot()
        with self.assertRaises(K.Rejected):self.review(h)
        with self.assertRaises(K.Rejected):self.claim()
        self.assertEqual(before,self.snapshot())

    def test_tamper_fixed_claim_and_upstream_files_rejected(self):
        for rel in (K.RUN,K.AUTH,K.ATTEMPT,K.RECEIPT,C.READ_APPROVAL,C.PREPARED,S.MARKER):
            root,ph,ah=self.fresh();h=K.claim_fixture(root,ph,ah,self.a,enabled=True,clock=lambda:NOW)
            p=root/rel;p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(K.Rejected):K.review_fixture(root,h,ph,ah,self.a,enabled=True,clock=lambda:NOW)

    def test_handoff_binding_and_canonical_fixture_route_rejected(self):
        h=self.claim()
        for bad in (None,{},K.Handoff('0'*32,h.claim_sha256,h.receipt_sha256,True),K.Handoff(h.owner,'0'*64,h.receipt_sha256,True),
                    K.Handoff(h.owner,h.claim_sha256,h.receipt_sha256,False),K.Handoff(h.owner,h.claim_sha256,h.receipt_sha256,1)):
            with self.assertRaises(K.Rejected):self.review(bad)
        with self.assertRaises(K.Rejected):K.claim_fixture(C.frozen.CANONICAL,self.ph,self.ah,self.a,enabled=True,clock=lambda:NOW)

    def test_cli_inert_and_exception_canary_withheld(self):
        out=StringIO()
        with patch.object(K,'claim',side_effect=AssertionError),patch.object(K,'review',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,K.main())
        self.assertEqual('V9_READ_CLAIM_DISABLED',C.decode(out.getvalue().encode())['status'])
        out=StringIO();self.verify.side_effect=RuntimeError('CANARY_SECRET_URL')
        with redirect_stdout(out),self.assertRaisesRegex(K.Rejected,'^V9_READ_CLAIM_PROOF$') as err:self.claim()
        self.assertEqual('',out.getvalue());self.assertTrue(err.exception.__suppress_context__)


if __name__=='__main__':unittest.main()
