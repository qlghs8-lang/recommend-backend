"""Default-disabled future operational preparation issuer; no activation CLI.

Only public preparation records, never approval/read/claim/launch or secrets.
Operational entry points are code-only; tests use the same core in UUID fixtures.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import uuid

import external_research_usage_v9_preparation_store as I
C,G,S=I.C,I.G,I.S
WORK='target/external-research-usage-v9-preparation-issuer-20261206'
SOURCES=('scripts/external_research_usage_v9_preparation_issuer.py',
         'scripts/test_external_research_usage_v9_preparation_issuer.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_ISSUER_2026-12-06.md')
DIRECTORY=Path(C.PREPARED).parent.as_posix()
ATTEMPT=DIRECTORY+'/issuance-attempt.json'
RECEIPT=DIRECTORY+'/issuance-receipt.json'
FILES=frozenset((ATTEMPT,RECEIPT,C.PREPARED))
BLOCKED=(C.REGISTRY,C.PAID,C.FRESH,C.READ_APPROVAL,C.PAID_APPROVAL,
         'target/external-integration-paid-registry-v5')


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_PREPARATION_ISSUER_REJECTED')


@dataclass(frozen=True)
class Handoff:
    prepared_sha256:str
    receipt_sha256:str
    synthetic_only:bool


def _route(root,cwd,fixture):
    """Pure path policy, no filesystem observation or caller-selected destination."""
    need(type(root) is type(Path()) and type(fixture) is bool)
    if fixture:
        need(root.parent==C.frozen.ROOT/C.OFFLINE and len(root.name)==32
             and all(c in '0123456789abcdef' for c in root.name))
    else:
        need(root==C.frozen.CANONICAL and cwd==C.frozen.CANONICAL)


class _Reader(C.PublicReader):
    def __init__(self,root,fixture):
        _route(root,None if fixture else Path.cwd().resolve(),fixture)
        super().__init__(root,'a'*64,fixture=fixture)

    def _path(self,rel):
        need(rel in FILES or self.fixture and rel==S.MARKER)
        path=I._safe(self.root,self.root/rel);path.lstat()
        return path

    def marker(self):
        if self.fixture:
            raw=self._read(S.MARKER);C.exact(C.decode(raw),S.PURPOSE);return raw
        need(not I._safe(self.root,self.root/S.MARKER).exists())
        return None

    def inventory(self):
        directory=I._safe(self.root,self.root/DIRECTORY)
        found=set()
        with os.scandir(directory) as entries:
            for n,entry in enumerate(entries,1):
                need(n<=3)
                rel=Path(entry.path).relative_to(self.root).as_posix()
                need(rel in FILES);self._read(rel);found.add(rel)
        need(found==FILES)


def _authority(authority):
    local=I._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(local.index['files']))
    return local


def _attempt(owner,fixture,marker):
    need(type(fixture) is bool)
    return dict(scope=C.SCOPE,owner=owner,state='PREPARATION_ATTEMPT_NO_RESUME',
                syntheticOnly=fixture,fixtureMarkerSha256=I.sha(marker) if fixture else None)


def _receipt(owner,fixture,prepared_sha,index_digest,attempt_sha):
    need(type(fixture) is bool)
    return dict(schemaVersion=1,scope=C.SCOPE,status='PREPARED_NOT_APPROVED',owner=owner,
        syntheticOnly=fixture,liveReady=False,paidExecutionApproved=False,preparedPath=C.PREPARED,
        preparedSha256=prepared_sha,indexDigest=index_digest,attemptSha256=attempt_sha)


def _write(reader,rel,raw):
    need(rel in FILES and type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    path=I._safe(reader.root,reader.root/rel)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno())
        opened=os.fstat(out.fileno())
    final=reader._path(rel).stat()
    identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    need(identity(opened)==identity(final) and reader._read(rel)==raw)


def _issue(root,parents_raw,authority,fixture):
    phase='ROOT'
    try:
        reader=_Reader(root,fixture);marker=reader.marker()
        I._safe(root,root)
        need(all(not I._safe(root,root/p).exists() for p in BLOCKED))
        parent=I._safe(root,root/'target');parent.mkdir(exist_ok=True);I._safe(root,parent)
        phase='CONSUME'
        I._safe(root,root/DIRECTORY).mkdir()  # Exclusive, never delete/repair/resume.
        phase='ATTEMPT';owner=uuid.uuid4().hex
        attempt=G.encode(_attempt(owner,fixture,marker));_write(reader,ATTEMPT,attempt)
        phase='GENERATE';local=_authority(authority)
        raw=G.generate(parents_raw,local,enabled=True)
        phase='WRITE';_write(reader,C.PREPARED,raw)
        receipt=G.encode(_receipt(owner,fixture,I.sha(raw),local.digest,I.sha(attempt)))
        _write(reader,RECEIPT,receipt)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and reader._read(ATTEMPT)==attempt
             and reader._read(C.PREPARED)==raw and reader._read(RECEIPT)==receipt)
        return Handoff(I.sha(raw),I.sha(receipt),fixture)
    except Exception:
        raise Rejected('V9_PREPARATION_ISSUER_'+phase) from None


def _review(root,handoff,authority,fixture):
    phase='HANDOFF'
    try:
        need(type(handoff) is Handoff and type(handoff.synthetic_only) is bool and handoff.synthetic_only is fixture)
        C.hex_value(handoff.prepared_sha256);C.hex_value(handoff.receipt_sha256)
        phase='RECORDS';reader=_Reader(root,fixture);marker=reader.marker();reader.inventory()
        raw={p:reader._read(p) for p in FILES}
        need(I.sha(raw[C.PREPARED])==handoff.prepared_sha256 and I.sha(raw[RECEIPT])==handoff.receipt_sha256)
        attempt=C.decode(raw[ATTEMPT]);C.schema(attempt,{'scope','owner','state','syntheticOnly','fixtureMarkerSha256'})
        C.hex_value(attempt['owner'],32);C.exact(attempt,_attempt(attempt['owner'],fixture,marker))
        local=_authority(authority)
        C.exact(C.decode(raw[RECEIPT]),_receipt(attempt['owner'],fixture,handoff.prepared_sha256,local.digest,I.sha(raw[ATTEMPT])))
        prepared=C.decode(raw[C.PREPARED]);C.validate_prepared(prepared)
        phase='PROOF';local.verify(prepared)
        phase='REREAD';reader.inventory()
        need(reader.marker()==marker and all(reader._read(p)==v for p,v in raw.items()))
        return dict(status='PREPARED_NOT_APPROVED',syntheticOnly=fixture,preparedSha256=handoff.prepared_sha256,
            liveReady=False,operationallyApproved=False,actualCalls=0,realClaims=0)
    except Exception:
        raise Rejected('V9_PREPARATION_ISSUER_'+phase) from None


def issue(parents_raw,authority,*,enabled=False):
    """Future canonical-only public issuance. Not activated in this code task."""
    need(enabled is True)
    return _issue(C.frozen.CANONICAL,parents_raw,authority,False)


def review(handoff,authority,*,enabled=False):
    need(enabled is True)
    return _review(C.frozen.CANONICAL,handoff,authority,False)


def issue_fixture(root,parents_raw,authority,*,enabled=False):
    need(enabled is True)
    return _issue(root,parents_raw,authority,True)


def review_fixture(root,handoff,authority,*,enabled=False):
    need(enabled is True)
    return _review(root,handoff,authority,True)


def main():
    print('{"status":"V9_PREPARATION_ISSUER_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
