"""Synthetic public records only; operational review and external I/O are unused."""
from contextlib import redirect_stdout
from copy import deepcopy
from dataclasses import replace
from datetime import timedelta
from io import StringIO
import json
import shutil
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import patch

import external_research_usage_v9_paid_review as P
import test_external_research_usage_v9_read_bootstrap as T
import test_external_research_usage_v9_read_collector as Q
import external_fresh_artifact_proof as F
C,B,L,K,A,E,G,I,S=P.C,P.B,P.L,P.K,P.A,P.E,P.G,P.I,P.S
NOW=T.NOW
CANARY='PRIVATE_CANARY_NEVER_PERSIST'


def authority():
    index=deepcopy(T.authority().index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        index['files'].update({str(root/p):'a'*64 for p in P.SOURCES})
    return C.EvidenceAuthority(index,F.digest(index))


def facts(current=NOW):
    # Explicit synthetic input; never inferred from actual settings or billing.
    policy=C.frozen.read(C.frozen.CANONICAL/C.frozen.POLICY_PATH)
    return dict(pricing=dict(model='gpt-6-luna',tier='Standard',regionalProcessing=False,extraPaidOptions=False,
        shortInputPerMillion='0.10',shortOutputPerMillion='0.50',longInputPerMillion='0.20',longOutputPerMillion='0.75',
        webSearchPerCall='0.01',contextWindow=1050000,sourceUrl='https://developers.openai.com/api/docs/pricing',observedAt=current.isoformat()),
        billing=dict(policy=S.frozen.V.POLICY,policySha256=C.POLICY_SHA,confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.89',
            lastConfirmationReceivedAt=policy['lastConfirmationReceivedAt'],currentSpendVerified=False,
            additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED'),
        sourceReview=dict(observedAt=current.isoformat(),allowedDomains={k:sorted(v) for k,v in S.frozen.B.DOMAINS.items()},
            reviewReady=True,humanReview='PENDING'))


def closed_records(root,kh):
    value=dict(state='BOOTSTRAP_NO_RESUME',owner=kh.owner,claimSha256=kh.claim_sha256,syntheticOnly=True,nonceSha256='a'*64)
    for rel,doc in ((B.ATTEMPT,value),(B.READY,dict(scope=C.READONLY,status='V9_READ_APP_READY',owner=kh.owner,
            claimSha256=kh.claim_sha256,nonceSha256='a'*64,syntheticOnly=True,readOnly=True,accountIds=[16,17],port=43123)),
            (B.CLOSED,dict(status='V9_READ_APP_CLOSED',owner=kh.owner,claimSha256=kh.claim_sha256,syntheticOnly=True))):
        p=root/rel;p.parent.mkdir(exist_ok=True);p.write_bytes(G.encode(doc))


class PaidReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Build once through the original chain, then isolate each test's public
        # evidence in a separate UUID root. No external I/O or shared mutations.
        case=SimpleNamespace(a=authority())
        with patch.object(C.EvidenceAuthority,'verify',autospec=True):
            root,ph,ah=Q.T.ClaimTests.fresh(case)
            kh=K.claim_fixture(root,ph,ah,case.a,enabled=True,clock=lambda:NOW)
            adapter=Q.Fake();h=L.collect_fixture(root,ph,ah,kh,case.a,adapter,enabled=True,clock=lambda:NOW)
            closed_records(root,kh)
        cls.seed=(root,ph,ah,kh,h)

    def setUp(self):
        self.a=authority();self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start()
        self.addCleanup(patch.stopall)
        source,self.ph,self.ah,self.kh,self.h=self.seed
        self.root=C.frozen.ROOT/C.OFFLINE/uuid.uuid4().hex
        shutil.copytree(source,self.root)
        self.adapter=Q.Fake();self.raw=G.encode(facts())

    def review(self,raw=None,sha=None,clock=lambda:NOW):
        raw=self.raw if raw is None else raw
        return P.review_fixture(self.root,self.h,self.ph,self.ah,self.kh,raw,I.sha(raw) if sha is None else sha,
                                self.a,enabled=True,clock=clock)

    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    def edit(self,rel,change):
        p=self.root/rel;doc=C.decode(p.read_bytes());change(doc);p.write_bytes(G.encode(doc))

    def test_original_authorities_twice_binding_and_no_execution_permission(self):
        with patch.object(S,'validate_facts',wraps=S.validate_facts) as valid:
            result=self.review();self.assertEqual(2,valid.call_count)
        self.assertEqual(2,self.verify.call_count)
        self.assertEqual('V9_PAID_STAGE_REVIEW_ONLY',result['status'])
        self.assertEqual(I.sha(self.raw),result['binding']['operatorFactsSha256'])
        self.assertEqual(self.h.readiness_sha256,result['binding']['readinessSha256'])
        self.assertEqual(self.kh.claim_sha256,result['binding']['claimSha256'])
        self.assertEqual(self.a.digest,result['binding']['indexDigest'])
        self.assertEqual(I.sha(G.encode(result['binding'])),result['bindingSha256'])
        for key in ('liveReady','paidExecutionApproved','operationallyApproved','currentSpendVerified'):self.assertIs(result[key],False)
        self.assertEqual('PENDING',result['humanReview']);self.assertEqual('UNKNOWN',result['actualBilling'])
        self.assertNotIn('pricing',json.dumps(result))

    def test_repeat_is_read_only_and_never_reexecutes_collectors(self):
        before=self.snapshot();count=len(self.adapter.calls)
        self.assertEqual(self.review(),self.review());self.assertEqual(before,self.snapshot());self.assertEqual(count,len(self.adapter.calls))
        self.assertFalse((self.root/P.FACTS).exists())
        for rel in (C.PAID_APPROVAL,C.PAID,C.REGISTRY):self.assertFalse((self.root/rel).exists())

    def test_exact_disabled_before_io(self):
        with patch.object(P,'_review',side_effect=AssertionError):
            for value in (False,None,0,1,'true',{},[]):
                with self.assertRaises(P.Rejected):P.review(None,None,None,None,None,None,None,enabled=value)
                with self.assertRaises(P.Rejected):P.review_fixture(None,None,None,None,None,None,None,None,enabled=value)

    def test_original_facts_bytes_bound_without_reserialization(self):
        pretty=json.dumps(C.decode(self.raw),ensure_ascii=True,indent=2).encode()
        self.assertNotEqual(I.sha(self.raw),I.sha(pretty))
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_INPUT$'):self.review(pretty,sha=I.sha(self.raw))
        self.assertEqual(I.sha(pretty),self.review(pretty)['binding']['operatorFactsSha256'])

    def test_facts_bounds_digest_and_bytes_types_before_proof(self):
        for raw,sha in ((b'', 'a'*64),(b'x'*(C.MAX_BYTES+1),'a'*64),('text','a'*64),(bytearray(b'{}'),'a'*64),(self.raw,'A'*64),(self.raw,'0'*64)):
            with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_INPUT$'):
                P.review_fixture(self.root,self.h,self.ph,self.ah,self.kh,raw,sha,self.a,enabled=True,clock=lambda:NOW)
        self.assertEqual(0,self.verify.call_count)

    def test_facts_duplicate_unknown_missing_and_private_text_sanitized(self):
        values=[b'{"pricing":{},"pricing":{}}',G.encode(dict(facts(),private=CANARY)),b'{"billing":{}}',b'not-json']
        for raw in values:
            with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_FACTS$') as ctx:self.review(raw)
            self.assertNotIn(CANARY,str(ctx.exception))

    def test_no_billing_or_source_review_claim_upgrade(self):
        for section,key,value in (('billing','currentSpendVerified',True),('billing','confirmedSpendUsd','0.96'),
            ('billing','unresolvedReservationsUsd','0.87'),('billing','allPendingIncluded',True),
            ('billing','additionalExternalUsage','NONE'),('sourceReview','humanReview','APPROVED'),
            ('sourceReview','reviewReady',1),('sourceReview','allowedDomains',{}),('pricing','contextWindow',True)):
            doc=facts();doc[section][key]=value
            with self.subTest(key=key),self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_FACTS$'):self.review(G.encode(doc))

    def test_stale_or_future_facts_rejected_without_repricing(self):
        for current in (NOW-timedelta(days=2),NOW+timedelta(days=2)):
            with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_FACTS$'):self.review(G.encode(facts(current)))

    def test_forged_handoff_mode_or_sha_rejected(self):
        for h in (replace(self.h,synthetic_only=False),replace(self.h,synthetic_only=1),object(),replace(self.h,readiness_sha256='0'*64)):
            with self.assertRaises(P.Rejected):
                P.review_fixture(self.root,h,self.ph,self.ah,self.kh,self.raw,I.sha(self.raw),self.a,enabled=True,clock=lambda:NOW)

    def test_missing_app_close_and_stop_prevent_review(self):
        p=self.root/B.CLOSED;raw=p.read_bytes();p.unlink()
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$'):self.review()
        p.write_bytes(raw);(self.root/B.STOP).write_bytes(b'{}')
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$'):self.review()

    def test_bootstrap_binding_and_exact_types(self):
        for rel,key,value in ((B.READY,'port',True),(B.READY,'readOnly',1),(B.READY,'nonceSha256','0'*64),
            (B.ATTEMPT,'owner','0'*32),(B.CLOSED,'claimSha256','0'*64),(B.CLOSED,'syntheticOnly',False)):
            p=self.root/rel;raw=p.read_bytes();self.edit(rel,lambda d:d.update({key:value}))
            with self.subTest(key=key),self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$'):self.review()
            p.write_bytes(raw)

    def test_claim_stop_and_evidence_tamper_rejected(self):
        p=self.root/L.READINESS;raw=p.read_bytes();p.write_bytes(raw+b' ')
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$'):self.review()
        p.write_bytes(raw);(self.root/K.STOP).write_bytes(b'{}')
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$'):self.review()

    def test_expiry_during_second_proof_is_rejected(self):
        time=[NOW]
        def expire(*_):
            if self.verify.call_count==2:time[0]=NOW+timedelta(minutes=31)
        self.verify.side_effect=expire
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_RECHECK$'):self.review(clock=lambda:time[0])

    def test_bootstrap_mutation_during_facts_validation_rejected(self):
        original=S.validate_facts;raw=(self.root/B.CLOSED).read_bytes()
        for boundary in (1,2):
            calls=[];(self.root/B.CLOSED).write_bytes(raw)
            def mutate(*args):
                original(*args);calls.append(1)
                if len(calls)==boundary:self.edit(B.CLOSED,lambda d:d.update(owner='0'*32))
            with patch.object(S,'validate_facts',side_effect=mutate):
                with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_RECHECK$'):self.review()

    def test_proof_failure_has_sanitized_error_and_no_writes(self):
        before=self.snapshot();self.verify.side_effect=RuntimeError(CANARY)
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_READ_COMPLETION$') as ctx:self.review()
        self.assertNotIn(CANARY,str(ctx.exception));self.assertEqual(before,self.snapshot())

    def test_new_source_coverage_required(self):
        index=deepcopy(self.a.index);del index['files'][str(C.frozen.CANONICAL/P.SOURCES[0])]
        self.a=C.EvidenceAuthority(index,F.digest(index))
        with self.assertRaisesRegex(P.Rejected,'^V9_PAID_REVIEW_INPUT$'):self.review()

    def test_cli_inert(self):
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,P.main())
        self.assertIn('DISABLED',out.getvalue());self.assertIn('"paidExecutionApproved":false',out.getvalue())


if __name__=='__main__':unittest.main()
