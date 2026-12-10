"""Default-disabled V9 read orchestration. Adapters are supplied, never discovered.

No configuration loader, credentials, network client, DB constructor or launcher.
The same core accepts explicitly marked fixtures; original claim/proof/readiness
authorities remain responsible for their original decisions.
"""
from dataclasses import dataclass
import os
from pathlib import Path
import stat

import external_research_usage_v9_read_claim as K
C,A,E,G,I,S=K.C,K.A,K.E,K.G,K.I,K.S
WORK='target/external-research-usage-v9-read-collector-20261206'
SOURCES=('scripts/external_research_usage_v9_read_collector.py',
         'scripts/test_external_research_usage_v9_read_collector.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_READ_COLLECTOR_2026-12-06.md')
DIRECTORY='target/external-research-usage-v9-readonly-collector-v1'
ATTEMPT=DIRECTORY+'/attempt.json'
RECEIPT=DIRECTORY+'/receipt.json'
METHODS=(('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),
         ('POST','/login'),('GET','/api/chat/rooms/0/messages'))
READINESS=C.FRESH+'/readiness.json'
OUTPUTS=frozenset(C.FRESH+'/'+p for p in (*S.EVIDENCE,*S.frozen.RECEIPTS,'account-driver.lock','readiness.json'))-{K.RUN,K.AUTH}
FILES=K.FILES|A.FILES|E.FILES|OUTPUTS|{ATTEMPT,RECEIPT,K.STOP}


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_READ_COLLECTOR_REJECTED')


@dataclass(frozen=True)
class Handoff:
    readiness_sha256:str
    receipt_sha256:str
    synthetic_only:bool


class _Reader(K._Reader):
    def _path(self,rel):
        need(rel in FILES or self.fixture and rel==S.MARKER)
        path=I._safe(self.root,self.root/rel);path.lstat();return path

    def tree(self,expected):
        """Bound both collector trees, including unexpected empty directories."""
        found=set();count=0
        for rel in (C.FRESH,DIRECTORY):
            pending=[(I._safe(self.root,self.root/rel),0)]
            while pending:
                directory,depth=pending.pop();need(depth<=3)
                with os.scandir(directory) as entries:
                    for entry in entries:
                        count+=1;need(count<=48)
                        p=Path(entry.path);I._safe(self.root,p)
                        info=entry.stat(follow_symlinks=False)
                        name=p.relative_to(self.root).as_posix()
                        if stat.S_ISDIR(info.st_mode):
                            need(any(v.startswith(name+'/') for v in expected));pending.append((p,depth+1))
                        else:
                            need(stat.S_ISREG(info.st_mode) and name in expected)
                            self._read(name);found.add(name)
        need(found==set(expected))


def _authority(authority):
    local=K._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(local.index['files']))
    return local


def _write(reader,rel,raw):
    need(rel in OUTPUTS|{ATTEMPT,RECEIPT,K.STOP} and type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    path=I._safe(reader.root,reader.root/rel)
    path.parent.mkdir(parents=True,exist_ok=True);I._safe(reader.root,path)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno());opened=os.fstat(out.fileno())
    final=reader._path(rel).stat();identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    need(identity(opened)==identity(final) and reader._read(rel)==raw)


def _local(raw,current):
    # Bound/decode before invoking the unchanged original public SQL parser.
    need(type(raw) is bytes and len(raw)<=C.MAX_BYTES)
    lines=raw.decode('utf-8').splitlines();need(len(lines)<=66)
    columns={'chat_messages':{'id','room_id','role','text','content_references','recommendation_provenance','external_references','created_at'},
             'chat_rooms':{'id','user_id','title','created_at','updated_at','message_count'}}
    for line in lines:
        row=C.decode(line.encode());kind=row.get('kind')
        if kind=='column':
            C.schema(row,{'kind','table','column','type','length','nullable'})
            need(row['table'] in columns and row['column'] in columns[row['table']]
                 and row['type'] in {'bigint','int','varchar','text','longtext','datetime','timestamp','enum','json'}
                 and row['nullable'] in {'YES','NO'}
                 and (row['length'] is None or type(row['length']) is int and 0<=row['length']<=4294967295))
        elif kind=='engine':
            C.schema(row,{'kind','table','engine'})
            need(row['table'] in {*columns,'contents','users','catalog_import_sources'} and row['engine']=='InnoDB')
        else:
            need(kind in {'catalog','mapping'})
            # Only the fixed public work can pass the frozen catalog contract.
            expected=dict(kind='catalog',id=352,media='MOVIE',title='대도시의 사랑법',releaseDate='2024-10-01') if kind=='catalog' else dict(
                kind='mapping',contentId=352,media='MOVIE',tmdbId=1154154,title='대도시의 사랑법',catalogMedia='MOVIE',releaseDate='2024-10-01')
            C.exact(row,expected)
    value=S.frozen.V.local('\n'.join(lines))
    value['observedAt']=current.isoformat()  # collector observation, never a response field
    return value


def _tmdb(raw,sequence,current):
    value=C.decode(raw)
    if sequence==1:
        candidates=value.get('results',[])[:2]
        need(any(v.get('media_type')=='tv' and type(v.get('id')) is int and v['id']==261145 and v.get('adult') is False for v in candidates))
        return None
    media,tid=S.frozen.KINDS[sequence-1].split(':')
    result=S.frozen.V.public_identity(raw,media,int(tid))
    result['fetchedAt']=current.isoformat()  # collector observation
    return result


def _receipt(kh,ph,ah,fixture,authority,expected):
    return dict(status='READ_COLLECTOR_REVIEW_ONLY',syntheticOnly=fixture,owner=kh.owner,
        claimSha256=kh.claim_sha256,claimReceiptSha256=kh.receipt_sha256,
        **K._binding(ph,ah,fixture),indexDigest=authority.digest,
        evidenceSha256={p:I.sha(raw) for p,raw in expected.items()},liveReady=False,paidExecutionApproved=False)


def _collect(root,ph,ah,kh,authority,adapter,fixture,clock):
    phase='ROOT';consumed=False;reader=None
    try:
        reader=_Reader(root,fixture);reader.marker();local=_authority(authority)
        need(type(kh) is K.Handoff and kh.synthetic_only is fixture)
        need(all(callable(getattr(adapter,n,None)) for n in ('database','tmdb','account')))
        # Existing partial output is never adopted, overwritten or resumed.
        need(not I._safe(root,root/DIRECTORY).exists())
        phase='CLAIM';K._review(root,kh,ph,ah,local,fixture,clock)
        phase='CONSUME';I._safe(root,root/DIRECTORY).mkdir();consumed=True
        expected={p:reader._read(p) for p in (K.RUN,K.AUTH)}
        upstream={p:reader._read(p) for p in K.FILES|A.FILES|E.FILES}
        marker=reader.marker();prepared=C.decode(upstream[C.PREPARED])

        def put(rel,value):
            raw=G.encode(value);_write(reader,rel,raw);expected[rel]=raw

        put(ATTEMPT,dict(scope=C.READONLY,state='READ_COLLECTOR_NO_RESUME',owner=kh.owner,
            syntheticOnly=fixture,claimSha256=kh.claim_sha256,claimReceiptSha256=kh.receipt_sha256,**K._binding(ph,ah,fixture)))

        def gate():
            reader.tree(expected)
            need(reader.marker()==marker and all(reader._read(p)==b for p,b in upstream.items()))
            K._review(root,kh,ph,ah,local,fixture,clock)
            reader.tree(expected)
            need(reader.marker()==marker and all(reader._read(p)==b for p,b in upstream.items()))

        def call(callback):
            gate();raw=callback();gate();return raw

        phase='DATABASE_INITIAL'
        put(C.FRESH+'/local-initial/attempt.lock',dict(batch=1,reservedAt=clock().isoformat()))
        first=_local(call(lambda:adapter.database(S.frozen.D.preflight.SQL)),clock())
        put(C.FRESH+'/local-initial/report.json',first)
        identities=[]
        phase='TMDB'
        for i,(kind,path) in enumerate(zip(S.frozen.KINDS,S.frozen.PATHS),1):
            put(C.FRESH+f'/tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=clock().isoformat()))
            identity=_tmdb(call(lambda:adapter.tmdb(path,4)),i,clock())
            if identity is not None:identities.append(identity)
        put(C.FRESH+'/tmdb/report.json',dict(status='V9_PUBLIC_IDENTITIES_OBSERVED',identities=identities,tmdbGets=4,finishedAt=clock().isoformat()))
        phase='DATABASE_FINAL'
        put(C.FRESH+'/local-final/attempt.lock',dict(batch=2,reservedAt=clock().isoformat()))
        last=_local(call(lambda:adapter.database(S.frozen.D.preflight.SQL)),clock())
        C.exact(S.frozen.D.preflight.facts(first),S.frozen.D.preflight.facts(last))
        put(C.FRESH+'/local-final/report.json',last)
        phase='ACCOUNT'
        put(C.FRESH+'/account-driver.lock',dict(scope=C.READONLY,owner=kh.owner,approvalSha256=ah.approval_sha256,syntheticOnly=False))
        for i,(method,path) in enumerate(METHODS,1):
            put(C.FRESH+f'/account-attempt-{i}.lock',dict(sequence=i,method=method,path=path))
            result=C.decode(call(lambda:adapter.account(i,method,path)))
            # Adapter verifies JWT internally; token/email/password never cross this boundary.
            C.exact(result,dict(status=(401,200,404,200,404)[i-1],jwtSignatureVerified=i>1))
        put(C.FRESH+'/account-report.json',dict(status='ACCOUNT_AUTH_READINESS_PASS',observedAt=clock().isoformat(),accountIds=[16,17],
            loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,
            openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
        phase='READINESS'
        put(READINESS,dict(scope=C.READONLY,status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED',observedAt=clock().isoformat(),
            sourceManifestSha256=prepared['executionArtifacts']['working'],readOnlyApproval=C.decode(upstream[C.READ_APPROVAL]),
            evidenceSha256={p:I.sha(expected[C.FRESH+'/'+p]) for p in S.EVIDENCE},
            receiptSha256={p:I.sha(expected[C.FRESH+'/'+p]) for p in S.frozen.RECEIPTS},
            tmdbGets=4,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,paidExecutionApproved=False))
        S.validate_readiness(upstream|expected,prepared,clock())
        gate();put(RECEIPT,_receipt(kh,ph,ah,fixture,local,expected));gate()
        return Handoff(I.sha(expected[READINESS]),I.sha(expected[RECEIPT]),fixture)
    except BaseException:
        if consumed:
            try:_write(reader,K.STOP,G.encode(dict(status='STOPPED_NO_RETRY',syntheticOnly=fixture,actualBilling='UNKNOWN',openAiCalls=0)))
            except BaseException:pass  # consumed slot still blocks re-entry, even if STOP cannot be written
        raise Rejected('V9_READ_COLLECTOR_'+phase) from None


def _review(root,handoff,ph,ah,kh,authority,fixture,clock):
    phase='HANDOFF'
    try:
        need(type(handoff) is Handoff and handoff.synthetic_only is fixture)
        C.hex_value(handoff.readiness_sha256);C.hex_value(handoff.receipt_sha256)
        reader=_Reader(root,fixture);marker=reader.marker();local=_authority(authority)
        phase='RECORDS'
        paths=OUTPUTS|{K.RUN,K.AUTH,ATTEMPT,RECEIPT}
        reader.tree(paths);raw={p:reader._read(p) for p in paths}
        upstream={p:reader._read(p) for p in K.FILES|A.FILES|E.FILES}
        need(I.sha(raw[READINESS])==handoff.readiness_sha256 and I.sha(raw[RECEIPT])==handoff.receipt_sha256)
        C.exact(C.decode(raw[ATTEMPT]),dict(scope=C.READONLY,state='READ_COLLECTOR_NO_RESUME',owner=kh.owner,
            syntheticOnly=fixture,claimSha256=kh.claim_sha256,claimReceiptSha256=kh.receipt_sha256,**K._binding(ph,ah,fixture)))
        C.exact(C.decode(raw[RECEIPT]),_receipt(kh,ph,ah,fixture,local,{p:b for p,b in raw.items() if p!=RECEIPT}))
        phase='PROOF';K._review(root,kh,ph,ah,local,fixture,clock)
        phase='READINESS';S.validate_readiness(upstream|raw,C.decode(upstream[C.PREPARED]),clock())
        phase='REREAD';reader.tree(paths)
        need(reader.marker()==marker and all(reader._read(p)==b for p,b in (upstream|raw).items()))
        return dict(status='READ_COLLECTOR_REVIEW_ONLY',syntheticOnly=fixture,readinessSha256=handoff.readiness_sha256,
            liveReady=False,paidExecutionApproved=False,operationallyApproved=False)
    except Exception:raise Rejected('V9_READ_COLLECTOR_'+phase) from None


def collect(ph,ah,kh,authority,adapter,*,enabled=False):
    need(enabled is True)
    return _collect(C.frozen.CANONICAL,ph,ah,kh,authority,adapter,False,A._now)


def collect_fixture(root,ph,ah,kh,authority,adapter,*,enabled=False,clock=A._now):
    need(enabled is True)
    return _collect(root,ph,ah,kh,authority,adapter,True,clock)


def review(handoff,ph,ah,kh,authority,*,enabled=False):
    need(enabled is True)
    return _review(C.frozen.CANONICAL,handoff,ph,ah,kh,authority,False,A._now)


def review_fixture(root,handoff,ph,ah,kh,authority,*,enabled=False,clock=A._now):
    need(enabled is True)
    return _review(root,handoff,ph,ah,kh,authority,True,clock)


def main():
    print('{"status":"V9_READ_COLLECTOR_DISABLED","liveReady":false,"actualCalls":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
