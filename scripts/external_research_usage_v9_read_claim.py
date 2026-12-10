"""Default-disabled single read claim code; no collector, secrets or launch.

Original run.lock schema and authorization bytes stay unchanged. Separate audit
records bind preparation/approval handoffs. Operational entry points stay inert.
"""
from dataclasses import dataclass
from datetime import datetime
import os
from pathlib import Path
import uuid

import external_research_usage_v9_read_approval as A
C,E,G,I,S=A.C,A.E,A.G,A.I,A.S
WORK='target/external-research-usage-v9-read-claim-20261206'
SOURCES=('scripts/external_research_usage_v9_read_claim.py',
         'scripts/test_external_research_usage_v9_read_claim.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_READ_CLAIM_2026-12-06.md')
DIRECTORY='target/external-research-usage-v9-readonly-claim-issuance-v1'
ATTEMPT=DIRECTORY+'/attempt.json'
RECEIPT=DIRECTORY+'/receipt.json'
RUN=C.FRESH+'/run.lock'
AUTH=C.FRESH+'/read-only-authorization.json'
STOP=C.FRESH+'/stopped.json'
FILES=frozenset((ATTEMPT,RECEIPT,RUN,AUTH))
BLOCKED=(C.FRESH,C.REGISTRY,C.PAID,C.PAID_APPROVAL,'target/external-integration-paid-registry-v5')


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_READ_CLAIM_REJECTED')


@dataclass(frozen=True)
class Handoff:
    owner:str
    claim_sha256:str
    receipt_sha256:str
    synthetic_only:bool


class _Reader(A._Reader):
    def _path(self,rel):
        need(rel in FILES|A.FILES|E.FILES or self.fixture and rel==S.MARKER)
        path=I._safe(self.root,self.root/rel);path.lstat();return path

    def inventory(self):
        need(not I._safe(self.root,self.root/STOP).exists())
        directory=I._safe(self.root,self.root/DIRECTORY);found=set()
        with os.scandir(directory) as entries:
            for n,entry in enumerate(entries,1):
                need(n<=2);rel=Path(entry.path).relative_to(self.root).as_posix()
                need(rel in {ATTEMPT,RECEIPT});self._read(rel);found.add(rel)
        need(found=={ATTEMPT,RECEIPT});self._read(RUN);self._read(AUTH)


def _authority(authority):
    local=A._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(local.index['files']))
    return local


def _binding(ph,ah,fixture):
    need(type(ph) is E.Handoff and type(ah) is A.Handoff)
    need(type(ph.synthetic_only) is bool and type(ah.synthetic_only) is bool
         and ph.synthetic_only is fixture and ah.synthetic_only is fixture)
    for h in (ph.prepared_sha256,ph.receipt_sha256,ah.approval_sha256,ah.receipt_sha256):C.hex_value(h)
    return dict(preparedSha256=ph.prepared_sha256,preparationReceiptSha256=ph.receipt_sha256,
                approvalSha256=ah.approval_sha256,approvalReceiptSha256=ah.receipt_sha256)


def _capture(reader,ph,ah,fixture,current):
    _binding(ph,ah,fixture)
    before,prepared=A._preparation(reader,ph,fixture)
    raw={p:reader._read(p) for p in A.FILES}
    need(I.sha(raw[C.READ_APPROVAL])==ah.approval_sha256 and I.sha(raw[A.RECEIPT])==ah.receipt_sha256)
    approval=C.decode(raw[C.READ_APPROVAL]);C.validate_approval(approval,prepared,current)
    return before|raw,prepared,approval


def _claim(owner,approval_sha,started_at):
    # Existing semantic readiness contract requires false even in public fixtures.
    return dict(scope=C.READONLY,owner=owner,syntheticOnly=False,approvalSha256=approval_sha,startedAt=started_at)


def _validate_claim(claim,approval,current,approval_sha):
    C.hex_value(approval_sha)
    C.schema(claim,{'scope','owner','syntheticOnly','approvalSha256','startedAt'});C.hex_value(claim['owner'],32)
    C.exact(claim,_claim(claim['owner'],approval_sha,claim['startedAt']))
    started=S.frozen.V.stamp(claim['startedAt'],current)
    need(datetime.fromisoformat(approval['approvedAt'])<=started<datetime.fromisoformat(approval['expiresAt']))


def _attempt(owner,fixture,binding):
    return dict(scope=C.READONLY,state='READ_CLAIM_ISSUANCE_NO_RESUME',owner=owner,syntheticOnly=fixture,**binding)


def _receipt(owner,fixture,binding,claim_sha,index_digest,attempt_sha):
    return dict(schemaVersion=1,scope=C.READONLY,status='READ_CLAIM_REVIEW_ONLY',owner=owner,syntheticOnly=fixture,
        liveReady=False,paidExecutionApproved=False,claimPath=RUN,authorizationPath=AUTH,claimSha256=claim_sha,
        authorizationSha256=binding['approvalSha256'],indexDigest=index_digest,attemptSha256=attempt_sha,**binding)


def _write(reader,rel,raw):
    need(rel in FILES and type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    path=I._safe(reader.root,reader.root/rel)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno());opened=os.fstat(out.fileno())
    final=reader._path(rel).stat();identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    need(identity(opened)==identity(final) and reader._read(rel)==raw)


def _issue(root,ph,ah,authority,fixture,clock):
    phase='ROOT'
    try:
        reader=_Reader(root,fixture);marker=reader.marker()
        need(all(not I._safe(root,root/p).exists() for p in BLOCKED))
        phase='CONSUME';I._safe(root,root/DIRECTORY).mkdir()
        phase='ATTEMPT';binding=_binding(ph,ah,fixture);owner=uuid.uuid4().hex
        attempt=G.encode(_attempt(owner,fixture,binding));_write(reader,ATTEMPT,attempt)
        phase='INPUT';before,prepared,approval=_capture(reader,ph,ah,fixture,clock())
        phase='PROOF';local=_authority(authority);A._review(root,ah,ph,local,fixture,clock)
        phase='VALIDITY';current=clock();C.validate_approval(approval,prepared,current)
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in before.items()))
        claim=_claim(owner,ah.approval_sha256,current.isoformat())
        _validate_claim(claim,approval,current,ah.approval_sha256)
        phase='WRITE';I._safe(root,root/C.FRESH).mkdir()
        raw=G.encode(claim);_write(reader,RUN,raw);_write(reader,AUTH,before[C.READ_APPROVAL])
        receipt=G.encode(_receipt(owner,fixture,binding,I.sha(raw),local.digest,I.sha(attempt)))
        _write(reader,RECEIPT,receipt)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in before.items())
             and reader._read(RUN)==raw and reader._read(AUTH)==before[C.READ_APPROVAL]
             and reader._read(ATTEMPT)==attempt and reader._read(RECEIPT)==receipt)
        phase='VALIDITY';current=clock();C.validate_approval(approval,prepared,current);_validate_claim(claim,approval,current,ah.approval_sha256)
        return Handoff(owner,I.sha(raw),I.sha(receipt),fixture)
    except Exception:
        raise Rejected('V9_READ_CLAIM_'+phase) from None


def _review(root,handoff,ph,ah,authority,fixture,clock):
    phase='HANDOFF'
    try:
        need(type(handoff) is Handoff and type(handoff.synthetic_only) is bool and handoff.synthetic_only is fixture)
        C.hex_value(handoff.owner,32);C.hex_value(handoff.claim_sha256);C.hex_value(handoff.receipt_sha256)
        binding=_binding(ph,ah,fixture)
        phase='RECORDS';reader=_Reader(root,fixture);marker=reader.marker();reader.inventory()
        before,prepared,approval=_capture(reader,ph,ah,fixture,clock());raw={p:reader._read(p) for p in FILES}
        need(I.sha(raw[RUN])==handoff.claim_sha256 and I.sha(raw[RECEIPT])==handoff.receipt_sha256
             and raw[AUTH]==before[C.READ_APPROVAL])
        claim=C.decode(raw[RUN]);_validate_claim(claim,approval,clock(),ah.approval_sha256);C.exact(claim['owner'],handoff.owner)
        C.exact(C.decode(raw[ATTEMPT]),_attempt(handoff.owner,fixture,binding))
        local=_authority(authority)
        C.exact(C.decode(raw[RECEIPT]),_receipt(handoff.owner,fixture,binding,handoff.claim_sha256,local.digest,I.sha(raw[ATTEMPT])))
        phase='PROOF';A._review(root,ah,ph,local,fixture,clock)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in (before|raw).items()))
        phase='VALIDITY';current=clock();C.validate_approval(approval,prepared,current);_validate_claim(claim,approval,current,ah.approval_sha256)
        return dict(status='READ_CLAIM_REVIEW_ONLY',syntheticOnly=fixture,owner=handoff.owner,
            claimSha256=handoff.claim_sha256,preparedSha256=ph.prepared_sha256,approvalSha256=ah.approval_sha256,
            liveReady=False,operationallyApproved=False,actualCalls=0,realClaims=0)
    except Exception:
        raise Rejected('V9_READ_CLAIM_'+phase) from None


def claim(ph,ah,authority,*,enabled=False):
    need(enabled is True)
    return _issue(C.frozen.CANONICAL,ph,ah,authority,False,A._now)


def review(handoff,ph,ah,authority,*,enabled=False):
    need(enabled is True)
    return _review(C.frozen.CANONICAL,handoff,ph,ah,authority,False,A._now)


def claim_fixture(root,ph,ah,authority,*,enabled=False,clock=A._now):
    need(enabled is True)
    return _issue(root,ph,ah,authority,True,clock)


def review_fixture(root,handoff,ph,ah,authority,*,enabled=False,clock=A._now):
    need(enabled is True)
    return _review(root,handoff,ph,ah,authority,True,clock)


def main():
    print('{"status":"V9_READ_CLAIM_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
