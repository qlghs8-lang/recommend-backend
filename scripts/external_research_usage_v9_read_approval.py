"""Default-disabled read approval issuance code. No collector or claim API.

Explicit bounded operator intent binds a separately supplied preparation handoff.
Operational methods remain inactive; tests exercise the shared core in fixtures.
"""
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime,timezone
import os
from pathlib import Path
import uuid

import external_research_usage_v9_preparation_issuer as E
C,G,I,S=E.C,E.G,E.I,E.S
WORK='target/external-research-usage-v9-read-approval-20261206'
SOURCES=('scripts/external_research_usage_v9_read_approval.py',
         'scripts/test_external_research_usage_v9_read_approval.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_READ_APPROVAL_2026-12-06.md')
DIRECTORY='target/external-research-usage-v9-readonly-approval-issuance-v1'
ATTEMPT=DIRECTORY+'/attempt.json'
RECEIPT=DIRECTORY+'/receipt.json'
FILES=frozenset((ATTEMPT,RECEIPT,C.READ_APPROVAL))
INTENT_KEYS=frozenset(('scope explicitReadOnly preparedSha256 preparationReceiptSha256 approvedAt expiresAt '
    'maxTmdbGets maxDatabaseBatches maxAccountHttpRequests').split())


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_READ_APPROVAL_REJECTED')


@dataclass(frozen=True)
class Handoff:
    approval_sha256:str
    receipt_sha256:str
    synthetic_only:bool


class _Reader(E._Reader):
    def _path(self,rel):
        need(rel in FILES|E.FILES or self.fixture and rel==S.MARKER)
        path=I._safe(self.root,self.root/rel);path.lstat();return path

    def inventory(self):
        directory=I._safe(self.root,self.root/DIRECTORY);found=set()
        with os.scandir(directory) as entries:
            for n,entry in enumerate(entries,1):
                need(n<=2);rel=Path(entry.path).relative_to(self.root).as_posix()
                need(rel in {ATTEMPT,RECEIPT});self._read(rel);found.add(rel)
        need(found=={ATTEMPT,RECEIPT});self._read(C.READ_APPROVAL)


def _authority(authority):
    local=E._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(local.index['files']))
    return local


def _preparation(reader,handoff,fixture):
    need(type(handoff) is E.Handoff and type(handoff.synthetic_only) is bool and handoff.synthetic_only is fixture)
    C.hex_value(handoff.prepared_sha256);C.hex_value(handoff.receipt_sha256)
    raw={p:reader._read(p) for p in E.FILES}
    need(I.sha(raw[C.PREPARED])==handoff.prepared_sha256 and I.sha(raw[E.RECEIPT])==handoff.receipt_sha256)
    prepared=C.decode(raw[C.PREPARED]);C.validate_prepared(prepared)
    return raw,prepared


def _document(intent_raw,prepared,handoff):
    need(type(intent_raw) is bytes)
    intent=C.decode(intent_raw);C.schema(intent,INTENT_KEYS)
    C.exact(intent['preparedSha256'],handoff.prepared_sha256)
    C.exact(intent['preparationReceiptSha256'],handoff.receipt_sha256)
    C.exact(intent['scope'],C.READONLY)
    common={k:deepcopy(prepared[k]) for k in ('executionArtifacts','contractSha256','parentEvidenceSha256','billingPolicySha256')}
    return dict(schemaVersion=1,sourceManifestSha256=prepared['executionArtifacts']['working'],**common,
        **{k:intent[k] for k in INTENT_KEYS-{'preparedSha256','preparationReceiptSha256'}})


def _attempt(owner,fixture,handoff,intent_sha):
    return dict(scope=C.READONLY,state='READ_APPROVAL_ISSUANCE_NO_RESUME',owner=owner,syntheticOnly=fixture,
        preparedSha256=handoff.prepared_sha256,preparationReceiptSha256=handoff.receipt_sha256,intentSha256=intent_sha)


def _receipt(owner,fixture,handoff,approval_sha,index_digest,attempt_sha,intent_sha):
    return dict(schemaVersion=1,scope=C.READONLY,status='READ_ONLY_APPROVAL_REVIEW_ONLY',owner=owner,
        syntheticOnly=fixture,liveReady=False,paidExecutionApproved=False,approvalPath=C.READ_APPROVAL,
        approvalSha256=approval_sha,preparedSha256=handoff.prepared_sha256,preparationReceiptSha256=handoff.receipt_sha256,
        indexDigest=index_digest,attemptSha256=attempt_sha,intentSha256=intent_sha)


def _write(reader,rel,raw):
    need(rel in FILES and type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    path=I._safe(reader.root,reader.root/rel)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno());opened=os.fstat(out.fileno())
    final=reader._path(rel).stat()
    identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    need(identity(opened)==identity(final) and reader._read(rel)==raw)


def _issue(root,prepared_handoff,intent_raw,authority,fixture,clock):
    phase='ROOT'
    try:
        reader=_Reader(root,fixture);marker=reader.marker()
        need(all(not I._safe(root,root/p).exists() for p in E.BLOCKED))
        phase='CONSUME';I._safe(root,root/DIRECTORY).mkdir()
        phase='ATTEMPT';need(type(intent_raw) is bytes and len(intent_raw)<=C.MAX_BYTES)
        need(type(prepared_handoff) is E.Handoff and type(prepared_handoff.synthetic_only) is bool and prepared_handoff.synthetic_only is fixture)
        C.hex_value(prepared_handoff.prepared_sha256);C.hex_value(prepared_handoff.receipt_sha256)
        owner=uuid.uuid4().hex;intent_sha=I.sha(intent_raw)
        attempt=G.encode(_attempt(owner,fixture,prepared_handoff,intent_sha));_write(reader,ATTEMPT,attempt)
        phase='INPUT';before,prepared=_preparation(reader,prepared_handoff,fixture)
        document=_document(intent_raw,prepared,prepared_handoff)
        C.validate_approval(document,prepared,clock())
        phase='PROOF';local=_authority(authority);E._review(root,prepared_handoff,local,fixture)
        phase='VALIDITY';C.validate_approval(document,prepared,clock())
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in before.items()))
        phase='WRITE';raw=G.encode(document);_write(reader,C.READ_APPROVAL,raw)
        receipt=G.encode(_receipt(owner,fixture,prepared_handoff,I.sha(raw),local.digest,I.sha(attempt),intent_sha))
        _write(reader,RECEIPT,receipt)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in before.items())
             and reader._read(ATTEMPT)==attempt and reader._read(C.READ_APPROVAL)==raw and reader._read(RECEIPT)==receipt)
        phase='VALIDITY';C.validate_approval(document,prepared,clock())
        return Handoff(I.sha(raw),I.sha(receipt),fixture)
    except Exception:
        raise Rejected('V9_READ_APPROVAL_'+phase) from None


def _review(root,handoff,prepared_handoff,authority,fixture,clock):
    phase='HANDOFF'
    try:
        need(type(handoff) is Handoff and type(handoff.synthetic_only) is bool and handoff.synthetic_only is fixture)
        C.hex_value(handoff.approval_sha256);C.hex_value(handoff.receipt_sha256)
        phase='RECORDS';reader=_Reader(root,fixture);marker=reader.marker();reader.inventory()
        before,prepared=_preparation(reader,prepared_handoff,fixture);raw={p:reader._read(p) for p in FILES}
        need(I.sha(raw[C.READ_APPROVAL])==handoff.approval_sha256 and I.sha(raw[RECEIPT])==handoff.receipt_sha256)
        attempt=C.decode(raw[ATTEMPT]);C.schema(attempt,{'scope','state','owner','syntheticOnly','preparedSha256','preparationReceiptSha256','intentSha256'})
        C.hex_value(attempt['owner'],32);C.hex_value(attempt['intentSha256'])
        C.exact(attempt,_attempt(attempt['owner'],fixture,prepared_handoff,attempt['intentSha256']))
        local=_authority(authority)
        C.exact(C.decode(raw[RECEIPT]),_receipt(attempt['owner'],fixture,prepared_handoff,handoff.approval_sha256,
            local.digest,I.sha(raw[ATTEMPT]),attempt['intentSha256']))
        document=C.decode(raw[C.READ_APPROVAL]);C.validate_approval(document,prepared,clock())
        phase='PROOF';E._review(root,prepared_handoff,local,fixture)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in (before|raw).items()))
        phase='VALIDITY';C.validate_approval(document,prepared,clock())
        return dict(status='READ_ONLY_APPROVAL_REVIEW_ONLY',syntheticOnly=fixture,approvalSha256=handoff.approval_sha256,
            preparedSha256=prepared_handoff.prepared_sha256,liveReady=False,operationallyApproved=False,actualCalls=0,realClaims=0)
    except Exception:
        raise Rejected('V9_READ_APPROVAL_'+phase) from None


def _now():return datetime.now(timezone.utc)


def issue(prepared_handoff,intent_raw,authority,*,enabled=False):
    need(enabled is True)
    return _issue(C.frozen.CANONICAL,prepared_handoff,intent_raw,authority,False,_now)


def review(handoff,prepared_handoff,authority,*,enabled=False):
    need(enabled is True)
    return _review(C.frozen.CANONICAL,handoff,prepared_handoff,authority,False,_now)


def issue_fixture(root,prepared_handoff,intent_raw,authority,*,enabled=False,clock=_now):
    need(enabled is True)
    return _issue(root,prepared_handoff,intent_raw,authority,True,clock)


def review_fixture(root,handoff,prepared_handoff,authority,*,enabled=False,clock=_now):
    need(enabled is True)
    return _review(root,handoff,prepared_handoff,authority,True,clock)


def main():
    print('{"status":"V9_READ_APPROVAL_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
