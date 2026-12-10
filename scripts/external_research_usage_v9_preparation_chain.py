"""Attach existing public test records to a freshly issued offline preparation.

No operational records, collectors, private loaders or execution entry points.
Copies only fixed fixture inputs, preserving preparation and receipt bytes.
"""
import os
from pathlib import Path

import external_research_usage_v9_preparation_store as I
import external_research_usage_v9_connection as P
C,G,S=I.C,I.G,I.S
WORK='target/external-research-usage-v9-preparation-chain-20261206'
SOURCES=('scripts/external_research_usage_v9_preparation_chain.py',
         'scripts/test_external_research_usage_v9_preparation_chain.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_CHAIN_2026-12-06.md')
SLOT='synthetic-preparation-attachment'
COPIED=P.INPUTS-{P.RUN,C.PREPARED}


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_PREPARATION_CHAIN_REJECTED')


def _copy(root,rel,raw):
    need(rel in COPIED and type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    path=I._safe(root,root/rel);directory=root
    for part in Path(rel).parts[:-1]:
        directory=directory/part;I._safe(root,directory)
        directory.mkdir(exist_ok=True);I._safe(root,directory)
    I._safe(root,path)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno())
    reader=P._Reader(root,'a'*64,fixture=True)
    need(reader._read(rel)==raw)


def attach_fixture(root,handoff,template,authority,*,enabled=False):
    """One fixture attachment only. Failed/partial slots remain consumed.

    Full original preparation review precedes copying. Template preparation is
    compared semantically, never copied: its fixture JSON formatting may differ.
    The independently handed-off stored bytes remain the sole prepared identity.
    Original Grant/Session subsequently validates every copied record unchanged.
    """
    need(enabled is True)
    phase='REVIEW'
    try:
        local=I._authority(authority)
        need({str(r/rel) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}<=set(local.index['files']))
        I.review_fixture(root,handoff,local,enabled=True)
        reader=I._Reader(root);before={rel:reader._read(rel) for rel in I.FILES}
        phase='CONSUME'
        I._safe(root,root/SLOT).mkdir()
        phase='TEMPLATE'
        need(type(template) is type(Path()) and template!=root)
        source=P._Reader(template,handoff.prepared_sha256,fixture=True)
        inputs=source.capture(before_run=True)
        C.exact(C.decode(inputs[C.PREPARED]),C.decode(before[C.PREPARED]))
        need(set(inputs)==COPIED|{C.PREPARED})
        phase='COPY'
        for rel in sorted(COPIED):_copy(root,rel,inputs[rel])
        phase='REREAD'
        C.exact(source.capture(before_run=True),inputs)
        need(all(reader._read(rel)==raw for rel,raw in before.items()))
        destination=P._Reader(root,handoff.prepared_sha256,fixture=True).capture(before_run=True)
        need(all(destination[rel]==inputs[rel] for rel in COPIED))
        need(I.sha(destination[C.PREPARED])==handoff.prepared_sha256)
        return dict(status='SYNTHETIC_PREPARATION_ATTACHED_REVIEW_ONLY',syntheticOnly=True,
            preparedSha256=handoff.prepared_sha256,receiptSha256=handoff.receipt_sha256,
            copiedFiles=len(COPIED),liveReady=False,operationallyApproved=False,actualCalls=0,realClaims=0)
    except Exception:
        raise Rejected('V9_PREPARATION_CHAIN_'+phase) from None


def main():
    print('{"status":"V9_PREPARATION_CHAIN_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
