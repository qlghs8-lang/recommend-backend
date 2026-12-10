"""Default-disabled, read-only paid-stage review. No approval or launch authority.

Explicit facts stay in memory; their original bytes are hashed and validated by
the existing semantic authority. The completed collector and owned app closure
are checked before and after validation. No settings discovery or I/O adapters.
"""
import os
from pathlib import Path

import external_research_usage_v9_read_bootstrap as B
C,L,K,A,E,G,I,S=B.C,B.L,B.K,B.A,B.E,B.G,B.I,B.S
WORK='target/external-research-usage-v9-paid-review-20261206'
SOURCES=('scripts/external_research_usage_v9_paid_review.py',
         'scripts/test_external_research_usage_v9_paid_review.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PAID_REVIEW_2026-12-06.md')
FACTS=C.FRESH+'/operator-facts.json'
BOOTSTRAP=frozenset((B.ATTEMPT,B.READY,B.CLOSED))
RECORDS=(L.OUTPUTS|{K.RUN,K.AUTH,L.ATTEMPT,L.RECEIPT}|K.FILES|A.FILES|E.FILES|BOOTSTRAP)


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_PAID_REVIEW_REJECTED')


class _Reader(L._Reader):
    def _path(self,rel):
        need(rel in RECORDS or self.fixture and rel==S.MARKER)
        path=I._safe(self.root,self.root/rel);path.lstat();return path

    def closed_app(self,kh):
        directory=I._safe(self.root,self.root/B.DIRECTORY);found=set()
        with os.scandir(directory) as entries:
            for n,entry in enumerate(entries,1):
                need(n<=3);rel=Path(entry.path).relative_to(self.root).as_posix()
                need(rel in BOOTSTRAP);self._read(rel);found.add(rel)
        need(found==BOOTSTRAP)
        raw={p:self._read(p) for p in BOOTSTRAP}
        attempt,ready,closed=(C.decode(raw[p]) for p in (B.ATTEMPT,B.READY,B.CLOSED))
        nonce=attempt.get('nonceSha256');C.hex_value(nonce)
        C.exact(attempt,dict(state='BOOTSTRAP_NO_RESUME',owner=kh.owner,claimSha256=kh.claim_sha256,
                            syntheticOnly=self.fixture,nonceSha256=nonce))
        need(type(ready.get('port')) is int and 1<=ready['port']<=65535)
        C.exact(ready,dict(scope=C.READONLY,status='V9_READ_APP_READY',owner=kh.owner,
            claimSha256=kh.claim_sha256,nonceSha256=nonce,syntheticOnly=self.fixture,
            readOnly=True,accountIds=[16,17],port=ready['port']))
        C.exact(closed,dict(status='V9_READ_APP_CLOSED',owner=kh.owner,
                           claimSha256=kh.claim_sha256,syntheticOnly=self.fixture))
        return raw


def _authority(authority):
    local=B._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(local.index['files']))
    return local


def _review(root,handoff,ph,ah,kh,facts_raw,facts_sha256,authority,fixture,clock):
    phase='INPUT'
    try:
        need(type(fixture) is bool and type(handoff) is L.Handoff and handoff.synthetic_only is fixture)
        need(type(facts_raw) is bytes and 0<len(facts_raw)<=C.MAX_BYTES)
        C.hex_value(facts_sha256);need(I.sha(facts_raw)==facts_sha256)
        reader=_Reader(root,fixture);marker=reader.marker();local=_authority(authority)
        phase='READ_COMPLETION'
        L._review(root,handoff,ph,ah,kh,local,fixture,clock)
        reader.closed_app(kh)
        before={p:reader._read(p) for p in RECORDS}
        phase='FACTS'
        # No fact correction, repricing, billing lookup, or scope conversion.
        S.validate_facts({FACTS:facts_raw},clock())
        phase='RECHECK'
        L._review(root,handoff,ph,ah,kh,local,fixture,clock)
        reader.closed_app(kh)
        need(reader.marker()==marker and all(reader._read(p)==raw for p,raw in before.items()))
        # Proof can take time; recheck fact freshness after it too.
        current=clock();S.validate_facts({FACTS:facts_raw},current)
        reader.closed_app(kh)
        need(reader.marker()==marker and all(reader._read(p)==raw for p,raw in before.items()))
        binding=dict(**K._binding(ph,ah,fixture),owner=kh.owner,claimSha256=kh.claim_sha256,
            claimReceiptSha256=kh.receipt_sha256,readinessSha256=handoff.readiness_sha256,
            collectorReceiptSha256=handoff.receipt_sha256,operatorFactsSha256=facts_sha256,
            bootstrapSha256={p:I.sha(before[p]) for p in sorted(BOOTSTRAP)},indexDigest=local.digest,
            syntheticOnly=fixture)
        return dict(status='V9_PAID_STAGE_REVIEW_ONLY',binding=binding,bindingSha256=I.sha(G.encode(binding)),
            reviewedAt=current.isoformat(),factsValidated=True,currentSpendVerified=False,
            additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED',humanReview='PENDING',
            actualBilling='UNKNOWN',liveReady=False,paidExecutionApproved=False,operationallyApproved=False)
    except Exception:raise Rejected('V9_PAID_REVIEW_'+phase) from None


def review(handoff,ph,ah,kh,facts_raw,facts_sha256,authority,*,enabled=False):
    need(enabled is True)
    return _review(C.frozen.CANONICAL,handoff,ph,ah,kh,facts_raw,facts_sha256,authority,False,A._now)


def review_fixture(root,handoff,ph,ah,kh,facts_raw,facts_sha256,authority,*,enabled=False,clock=A._now):
    need(enabled is True)
    return _review(root,handoff,ph,ah,kh,facts_raw,facts_sha256,authority,True,clock)


def main():
    print('{"status":"V9_PAID_REVIEW_DISABLED","actualCalls":0,"liveReady":false,"paidExecutionApproved":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
