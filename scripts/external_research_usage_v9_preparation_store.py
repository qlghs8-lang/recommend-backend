"""Exclusive preparation storage and hash handoff, marked offline fixtures only.

No operational constructor, approval/read/claim issuer or execution entry point.
An attempt directory is consumed even on failure; nothing is removed or repaired.
"""
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import stat
import uuid

import external_research_usage_v9_preparation as G
import external_research_usage_v9_semantic as S
C = G.C
WORK = 'target/external-research-usage-v9-preparation-store-20261206'
SOURCES = ('scripts/external_research_usage_v9_preparation_store.py',
           'scripts/test_external_research_usage_v9_preparation_store.py',
           'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_STORE_2026-12-06.md')
SLOT = 'synthetic-preparation-issuance'
ATTEMPT = SLOT+'/attempt.json'
RECEIPT = SLOT+'/receipt.json'
FILES = frozenset((S.MARKER, ATTEMPT, C.PREPARED, RECEIPT))
DIRECTORIES = frozenset((SLOT, 'target', str(Path(C.PREPARED).parent).replace('\\','/')))


class Rejected(ValueError):
    pass


def need(ok):
    if not ok:
        raise Rejected('V9_PREPARATION_STORE_REJECTED')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class Handoff:
    prepared_sha256: str
    receipt_sha256: str


def _safe(root, path):
    need(root.is_absolute() and root == root.resolve() and path == path.resolve())
    for p in (path, *path.parents):
        try:
            info = p.lstat()
        except FileNotFoundError:
            need(p.is_relative_to(root))
            continue
        need(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400))
    return path


class _Reader(C.PublicReader):
    def __init__(self, root):
        need(type(root) is type(Path()))
        super().__init__(root, 'a'*64, fixture=True)

    def _path(self, rel):
        need(type(rel) is str and rel in FILES)
        path = _safe(self.root, self.root/rel)
        path.lstat()  # Existing regular-file enforcement remains in frozen _read.
        return path

    def marker(self):
        raw = self._read(S.MARKER)
        C.exact(C.decode(raw), S.PURPOSE)
        return raw

    def inventory(self):
        found = set(); pending = [(self.root, 0)]; count = 0
        while pending:
            directory, depth = pending.pop();need(depth <= 5)
            _safe(self.root, directory)
            with os.scandir(directory) as entries:
                for entry in entries:
                    count += 1;need(count <= 16)
                    info = entry.stat(follow_symlinks=False)
                    need(not stat.S_ISLNK(info.st_mode) and not (getattr(info,'st_file_attributes',0) & 0x400))
                    p = Path(entry.path)
                    if stat.S_ISDIR(info.st_mode):
                        need(p.relative_to(self.root).as_posix() in DIRECTORIES)
                        pending.append((p, depth+1))
                    else:
                        need(stat.S_ISREG(info.st_mode));found.add(p.relative_to(self.root).as_posix())
        return found


def _authority(authority):
    need(type(authority) is C.EvidenceAuthority)
    local = C.EvidenceAuthority(authority.index, authority.digest)
    need({str(root/rel) for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE)
          for rel in (*G.SOURCES,*SOURCES)} <= set(local.index['files']))
    return local


def _write(reader, rel, raw):
    need(rel in FILES-{S.MARKER} and type(raw) is bytes and len(raw) <= C.MAX_BYTES)
    path = _safe(reader.root, reader.root/rel)
    directory = reader.root
    for part in Path(rel).parts[:-1]:
        directory = directory/part;_safe(reader.root,directory)
        directory.mkdir(exist_ok=True);_safe(reader.root,directory)
    _safe(reader.root,path)
    with path.open('xb') as out:
        need(out.write(raw) == len(raw));out.flush();os.fsync(out.fileno())
        opened = os.fstat(out.fileno())
    final = reader._path(rel).stat()
    identity = lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    need(identity(opened) == identity(final) and reader._read(rel) == raw)


def issue_fixture(root, parents_raw, authority, *, enabled=False):
    """Consume a fresh marked fixture; return hashes only after durable readback.

    mkdir is the exclusive attempt boundary, before proof or writes. A failed or
    partial attempt is never resumed. Existing files are never overwritten.
    """
    need(enabled is True)
    phase = 'ROOT'
    try:
        reader = _Reader(root);marker_raw = reader.marker()
        need(set(root.iterdir()) == {root/S.MARKER})
        need(reader.inventory() == {S.MARKER})
        phase = 'CONSUME'
        _safe(root,root/SLOT).mkdir()  # Atomic winner, no exist_ok, no deletion.
        owner = uuid.uuid4().hex
        phase = 'ATTEMPT'
        attempt = G.encode(dict(scope=C.SCOPE,owner=owner,syntheticOnly=True,
                               state='PREPARATION_ATTEMPT_NO_RESUME',markerSha256=sha(marker_raw)))
        _write(reader,ATTEMPT,attempt)
        phase = 'GENERATE'
        local = _authority(authority)
        raw = G.generate(parents_raw,local,enabled=True)
        phase = 'WRITE'
        _write(reader,C.PREPARED,raw)
        receipt = G.encode(dict(schemaVersion=1,scope=C.SCOPE,status='SYNTHETIC_PREPARATION_REVIEW_ONLY',
            owner=owner,syntheticOnly=True,liveReady=False,paidExecutionApproved=False,
            preparedPath=C.PREPARED,preparedSha256=sha(raw),indexDigest=local.digest,attemptSha256=sha(attempt)))
        _write(reader,RECEIPT,receipt)
        phase = 'REREAD'
        need(reader.marker() == marker_raw and reader.inventory() == FILES)
        need(reader._read(ATTEMPT) == attempt and reader._read(C.PREPARED) == raw and reader._read(RECEIPT) == receipt)
        return Handoff(sha(raw),sha(receipt))
    except Exception:
        raise Rejected('V9_PREPARATION_STORE_'+phase) from None


def review_fixture(root, handoff, authority, *, enabled=False):
    """Reread by independently handed-off hashes, then original full fresh proof.

    Read-only and repeatable; success confers no operational permission.
    """
    need(enabled is True)
    phase = 'HANDOFF'
    try:
        need(type(handoff) is Handoff)
        C.hex_value(handoff.prepared_sha256);C.hex_value(handoff.receipt_sha256)
        phase = 'RECORDS'
        reader = _Reader(root);reader.marker();need(reader.inventory() == FILES)
        raw = {rel:reader._read(rel) for rel in FILES}
        need(sha(raw[C.PREPARED]) == handoff.prepared_sha256 and sha(raw[RECEIPT]) == handoff.receipt_sha256)
        attempt = C.decode(raw[ATTEMPT]);receipt = C.decode(raw[RECEIPT]);prepared = C.decode(raw[C.PREPARED])
        C.validate_prepared(prepared)
        C.schema(attempt,{'scope','owner','syntheticOnly','state','markerSha256'});C.hex_value(attempt['owner'],32)
        C.exact(attempt,dict(scope=C.SCOPE,owner=attempt['owner'],syntheticOnly=True,
            state='PREPARATION_ATTEMPT_NO_RESUME',markerSha256=sha(raw[S.MARKER])))
        local = _authority(authority)
        C.exact(receipt,dict(schemaVersion=1,scope=C.SCOPE,status='SYNTHETIC_PREPARATION_REVIEW_ONLY',
            owner=attempt['owner'],syntheticOnly=True,liveReady=False,paidExecutionApproved=False,
            preparedPath=C.PREPARED,preparedSha256=handoff.prepared_sha256,indexDigest=local.digest,attemptSha256=sha(raw[ATTEMPT])))
        phase = 'PROOF'
        local.verify(prepared)
        phase = 'REREAD'
        need(reader.inventory() == FILES and all(reader._read(rel) == data for rel,data in raw.items()))
        return dict(status='SYNTHETIC_PREPARATION_REVIEW_ONLY',syntheticOnly=True,
            preparedSha256=handoff.prepared_sha256,liveReady=False,operationallyApproved=False,actualCalls=0,realClaims=0)
    except Exception:
        raise Rejected('V9_PREPARATION_STORE_'+phase) from None


def main():
    print('{"status":"V9_PREPARATION_STORE_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
