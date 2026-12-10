"""Explicit fake intents only; operational issue/review never enabled."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from contextlib import redirect_stdout
from datetime import datetime,timedelta,timezone
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch

import external_research_usage_v9_read_approval as A
import external_fresh_artifact_proof as F
import test_external_research_usage_v9_preparation_issuer as T
import test_external_research_usage_v9_preparation as B
C,E,G,I=A.C,A.E,A.G,A.I
NOW=datetime(2026,12,6,0,tzinfo=timezone.utc)


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(root/p):'a'*64 for p in A.SOURCES})
    return C.EvidenceAuthority(index,F.digest(index))


def intent(h):
    return dict(scope=C.READONLY,explicitReadOnly=True,preparedSha256=h.prepared_sha256,
        preparationReceiptSha256=h.receipt_sha256,approvedAt=NOW.isoformat(),expiresAt=(NOW+timedelta(minutes=30)).isoformat(),
        maxTmdbGets=4,maxDatabaseBatches=2,maxAccountHttpRequests=5)


class ApprovalTests(unittest.TestCase):
    def setUp(self):
        self.a=authority();self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start();self.addCleanup(patch.stopall)
        self.root,self.ph=self.fresh();self.raw=G.encode(intent(self.ph));self.verify.reset_mock()

    def fresh(self):
        root=T.T.fixture();h=E.issue_fixture(root,G.encode(B.parents()),self.a,enabled=True);return root,h
    def issue(self,raw=None,clock=lambda:NOW):
        return A.issue_fixture(self.root,self.ph,self.raw if raw is None else raw,self.a,enabled=True,clock=clock)
    def review(self,h,clock=lambda:NOW):return A.review_fixture(self.root,h,self.ph,self.a,enabled=True,clock=clock)
    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}

    def test_all_entry_points_default_exact_bool_before_io(self):
        with patch.object(A,'_issue',side_effect=AssertionError),patch.object(A,'_review',side_effect=AssertionError):
            for v in (False,None,0,1,'true',[],{},object()):
                for call in (lambda:A.issue(object(),object(),object(),enabled=v),lambda:A.review(object(),object(),object(),enabled=v),
                             lambda:A.issue_fixture(object(),object(),object(),object(),enabled=v),lambda:A.review_fixture(object(),object(),object(),object(),enabled=v)):
                    with self.assertRaises(A.Rejected):call()

    def test_exact_frozen_document_handoff_and_preparation_preserved(self):
        before=self.snapshot();h=self.issue();raw=(self.root/C.READ_APPROVAL).read_bytes();doc=C.decode(raw)
        self.assertEqual(C.READ_KEYS,set(doc));C.validate_approval(doc,C.decode(before[C.PREPARED]),NOW)
        for p,v in before.items():self.assertEqual(v,self.snapshot()[p])
        result=self.review(h);self.assertIs(result['operationallyApproved'],False);self.assertEqual(2,self.verify.call_count)
        self.assertEqual(h.approval_sha256,I.sha(raw));self.assertEqual('READ_ONLY_APPROVAL_REVIEW_ONLY',result['status'])

    def test_missing_or_extra_intent_fields_rejected_and_canary_not_saved(self):
        for change in ('missing','extra'):
            root,ph=self.fresh();v=intent(ph)
            if change=='missing':v.pop('explicitReadOnly')
            else:v['CANARY_KEY']='CANARY_SECRET_URL'
            with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_INPUT$'):
                A.issue_fixture(root,ph,G.encode(v),self.a,enabled=True,clock=lambda:NOW)
            self.assertFalse((root/C.READ_APPROVAL).exists());self.assertNotIn(b'CANARY',(root/A.ATTEMPT).read_bytes())

    def test_explicit_missing_null_falsy_truthy_not_upgraded(self):
        for value in (None,False,0,1,'true',[],{}):
            root,ph=self.fresh();v=intent(ph);v['explicitReadOnly']=value
            with self.assertRaises(A.Rejected):A.issue_fixture(root,ph,G.encode(v),self.a,enabled=True,clock=lambda:NOW)
            self.assertFalse((root/C.READ_APPROVAL).exists())

    def test_fixed_scope_and_caps_exact_types(self):
        for key,value in (('scope',C.SCOPE),('maxTmdbGets',5),('maxTmdbGets',True),('maxDatabaseBatches',3),('maxAccountHttpRequests',6)):
            root,ph=self.fresh();v=intent(ph);v[key]=value
            with self.assertRaises(A.Rejected):A.issue_fixture(root,ph,G.encode(v),self.a,enabled=True,clock=lambda:NOW)

    def test_frozen_time_expired_future_naive_overlong(self):
        for start,end in ((NOW-timedelta(minutes=30),NOW),(NOW+timedelta(seconds=1),NOW+timedelta(minutes=20)),
                          (NOW.replace(tzinfo=None),NOW+timedelta(minutes=20)),(NOW,NOW+timedelta(minutes=31))):
            root,ph=self.fresh();v=intent(ph);v.update(approvedAt=start.isoformat(),expiresAt=end.isoformat())
            with self.assertRaises(A.Rejected):A.issue_fixture(root,ph,G.encode(v),self.a,enabled=True,clock=lambda:NOW)

    def test_both_preparation_hashes_must_match_explicit_intent(self):
        for key in ('preparedSha256','preparationReceiptSha256'):
            root,ph=self.fresh();v=intent(ph);v[key]='0'*64
            with self.assertRaises(A.Rejected):A.issue_fixture(root,ph,G.encode(v),self.a,enabled=True,clock=lambda:NOW)
        self.assertFalse((self.root/A.DIRECTORY).exists())

    def test_bounded_strict_intent_json(self):
        for raw in (b'',b'null',b'\xff',b'{"scope":1,"scope":2}',b'{"x":NaN}',b' '*(C.MAX_BYTES+1),b'['*20+b'0'+b']'*20):
            root,ph=self.fresh()
            with self.assertRaises(A.Rejected):A.issue_fixture(root,ph,raw,self.a,enabled=True,clock=lambda:NOW)

    def test_expiration_during_proof_stops_before_approval_write(self):
        times=iter((NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_VALIDITY$'):self.issue(clock=lambda:next(times))
        self.assertFalse((self.root/C.READ_APPROVAL).exists());self.assertTrue((self.root/A.ATTEMPT).exists())
        with self.assertRaises(A.Rejected):self.issue()

    def test_expiration_after_write_never_returns_handoff_or_resumes(self):
        times=iter((NOW,NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_VALIDITY$'):self.issue(clock=lambda:next(times))
        before=self.snapshot()
        with self.assertRaises(A.Rejected):self.issue()
        self.assertEqual(before,self.snapshot())

    def test_review_expiration_after_original_proof(self):
        h=self.issue();times=iter((NOW,NOW+timedelta(minutes=31)))
        with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_VALIDITY$'):self.review(h,clock=lambda:next(times))

    def test_duplicate_issuance_and_repeatable_review(self):
        h=self.issue();before=self.snapshot()
        with self.assertRaises(A.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.assertEqual(self.review(h),self.review(h))

    def test_concurrent_one_winner(self):
        def attempt(_):
            try:return self.issue()
            except A.Rejected:return None
        with ThreadPoolExecutor(max_workers=4) as pool:out=list(pool.map(attempt,range(4)))
        good=[v for v in out if v is not None];self.assertEqual(1,len(good));self.review(good[0])

    def test_fsync_failure_retained_and_no_resume(self):
        with patch.object(A.os,'fsync',side_effect=OSError('CANARY_SECRET_URL')):
            with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_ATTEMPT$'):self.issue()
        before=self.snapshot()
        with self.assertRaises(A.Rejected):self.issue()
        self.assertEqual(before,self.snapshot());self.assertFalse((self.root/C.READ_APPROVAL).exists())

    def test_handoff_type_mode_and_hash_rejected(self):
        h=self.issue()
        for bad in (None,{},E.Handoff(h.approval_sha256,h.receipt_sha256,True),A.Handoff(h.approval_sha256,h.receipt_sha256,False),
                    A.Handoff(h.approval_sha256,h.receipt_sha256,1),A.Handoff('0'*64,h.receipt_sha256,True)):
            with self.assertRaises(A.Rejected):self.review(bad)

    def test_approval_receipt_attempt_marker_and_prepared_tampering(self):
        for rel in A.FILES|{C.PREPARED,S.MARKER}:
            root,ph=self.fresh();h=A.issue_fixture(root,ph,G.encode(intent(ph)),self.a,enabled=True,clock=lambda:NOW)
            p=root/rel;p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaises(A.Rejected):A.review_fixture(root,h,ph,self.a,enabled=True,clock=lambda:NOW)

    def test_preparation_changed_during_original_proof_rejected(self):
        def mutate(local,value):(self.root/C.PREPARED).write_bytes((self.root/C.PREPARED).read_bytes()+b' ')
        self.verify.side_effect=mutate
        with self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_PROOF$'):self.issue()
        self.assertFalse((self.root/C.READ_APPROVAL).exists())

    def test_both_root_new_source_coverage(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            index=deepcopy(self.a.index);index['files'].pop(str(root/A.SOURCES[0]));a=C.EvidenceAuthority(index,F.digest(index))
            folder,ph=self.fresh()
            with self.assertRaises(A.Rejected):A.issue_fixture(folder,ph,G.encode(intent(ph)),a,enabled=True,clock=lambda:NOW)

    def test_canonical_fixture_route_rejected_and_unknown_error_withheld(self):
        with self.assertRaises(A.Rejected):A.issue_fixture(C.frozen.CANONICAL,self.ph,self.raw,self.a,enabled=True,clock=lambda:NOW)
        self.verify.side_effect=RuntimeError('CANARY_SECRET_URL');out=StringIO()
        with redirect_stdout(out),self.assertRaisesRegex(A.Rejected,'^V9_READ_APPROVAL_PROOF$') as err:self.issue()
        self.assertEqual('',out.getvalue());self.assertTrue(err.exception.__suppress_context__)

    def test_cli_inert_without_operational_calls(self):
        out=StringIO()
        with patch.object(A,'issue',side_effect=AssertionError),patch.object(A,'review',side_effect=AssertionError),redirect_stdout(out):self.assertEqual(0,A.main())
        self.assertEqual('V9_READ_APPROVAL_DISABLED',C.decode(out.getvalue().encode())['status'])


S=A.S
if __name__=='__main__':unittest.main()
