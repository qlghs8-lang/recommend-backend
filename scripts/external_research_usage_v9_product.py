"""Closed loopback product seam over exact V9 memory Session; default inert."""
from datetime import datetime
import json
from pathlib import Path
import sys
import threading
import time

import external_research_usage_v9_sdk as K
C,S,L,O = K.C,K.S,K.L,K.O
WORK = 'target/external-research-usage-v9-product-20261205'
CASES = ('NORMAL','INCOMPLETE','TAMPER_RECEIPT')
SOURCES = ('scripts/external_research_usage_v9_product.py',
           'scripts/test_external_research_usage_v9_product.py',
           'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9Product.java',
           'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9ProductTest.java',
           'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PRODUCT_2026-12-05.md')


def need(ok):
    if not ok:raise ValueError('V9_PRODUCT_REJECTED')


def deny_external(event,args):
    if event.startswith('winreg.') or event in ('subprocess.Popen','os.system'):
        raise RuntimeError('V9_PRODUCT_EXTERNAL_FORBIDDEN')
    if event in ('socket.connect','socket.bind'):
        need(isinstance(args[1],tuple) and args[1][0] in ('127.0.0.1','::1'))
    if event in ('socket.getaddrinfo','socket.gethostbyname','socket.gethostbyaddr'):
        need(args[0] in ('127.0.0.1','::1','localhost'))


class Compatibility:
    """Only legacy *test hello* metadata is projected. SDK bytes pass unchanged.

    The frozen Java harness expects V8 scope/OFFLINE in /hello. /v9-binding
    separately exposes the original V9 RUN permit, checked before that harness.
    Neither endpoint grants operational permission or changes Session.mode.
    """
    def __init__(self,session,permit):
        need(type(session) is K.SyntheticSession and session.lease.synthetic is True)
        need(type(permit) is str and permit.startswith('PERMIT|RUN|') and len(permit)<=3072)
        self.session=session;self.permit=permit

    @property
    def secret(self):return self.session.secret
    @property
    def lease(self):return self.session.lease
    def sdk(self,raw):return self.session.sdk(raw)
    def public(self,*args):return self.session.public(*args)
    def control(self,path,data):
        if path=='/v9-binding':
            need(data=={} and not self.lease.stopped and self.session.driver.state=='RUN_PERMITTED')
            return dict(scope=C.SCOPE,permit=self.permit,syntheticOnly=True,liveReady=False)
        result=self.session.control(path,data)
        if path=='/hello':
            C.exact(result,dict(scope=O.V.SCOPE,mode='OFFLINE',accountIds=[1,2]))
            return dict(scope='EXTERNAL_RESEARCH_USAGE_V8',mode='OFFLINE',accountIds=[1,2],syntheticOnly=True)
        return result


def read_line(stream,limit=8192):
    raw=stream.buffer.readline(limit+1)
    need(len(raw)<=limit and raw.endswith(b'\n'))
    return C.decode(raw)


def create(bootstrap):
    C.schema(bootstrap,{'fixtureRoot','preparedSha256','hello','case'})
    need(bootstrap['case'] in CASES)
    root=O.ROOT
    raw=(root/WORK/'offline-index-v4.json').read_bytes()
    identity=C.decode((root/WORK/'offline-index-v4-identity.json').read_bytes())
    C.exact(S.sha(raw),identity['sha256'])
    # File-index keys are canonical paths, outside the public-record key bound.
    # The pinned bytes/digest and original EvidenceAuthority/F.verify own this schema.
    index=json.loads(raw)
    required={str(r/rel) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}
    need(required<=set(index['files']))
    for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        need(any(g['directory']==str(r/WORK/'classes-v4') and g['pattern']=='*.class' for g in index['groups']))
    authority=C.EvidenceAuthority(index,identity['digest'])
    reader=S.FixtureReader(Path(bootstrap['fixtureRoot']),bootstrap['preparedSha256'])
    # Real elapsed approval time is retained alongside the public fixture anchor.
    anchor=datetime.fromisoformat('2026-12-05T10:00:00+00:00');start=time.monotonic()
    from datetime import timedelta
    driver=L.Driver(S.Consumer(reader,authority,clock=lambda:anchor+timedelta(seconds=time.monotonic()-start)))
    driver.begin(bootstrap['hello']);driver.permit('START');permit=driver.permit('RUN')
    rate=[0.0]
    session=K.SyntheticSession(driver,enabled=True,
        fault='INCOMPLETE' if bootstrap['case']=='INCOMPLETE' else 'NONE',
        lease_clock=lambda:rate[0]+time.monotonic()-start,
        advance=lambda n:rate.__setitem__(0,rate[0]+n))
    return driver,session,Compatibility(session,permit)


def complete(driver,session,case,receipt):
    C.schema(receipt,{'status','case','rooms','messages','ownershipChecked','actualCalls'})
    C.exact(receipt,dict(status='PASS_V9_PRODUCT_SYNTHETIC',case=case,rooms=4,
                       messages=22 if case=='NORMAL' else 0,ownershipChecked=case=='NORMAL',actualCalls=0))
    rows=[C.decode(line) for line in (session.lease.directory/'journal.jsonl').read_bytes().splitlines()]
    counts=tuple(sum(r['stage']==stage for r in rows) for stage in ('DISPATCHED','RECEIVED','TURN_FINISHED'))
    C.exact(counts, (16,16,11) if case=='NORMAL' else (1,0,0) if case=='INCOMPLETE' else (0,0,0))
    need(len(session.gate_samples)==(16 if case=='NORMAL' else 1 if case=='INCOMPLETE' else 0))
    storage=C.decode((session.lease.directory/'java-observed-storage.json').read_bytes())
    need(storage['syntheticOnly'] is True and storage['roomsCreated']==4
         and storage['messageCount']==receipt['messages'])
    if case=='TAMPER_RECEIPT':driver.abort('PRODUCT_ERROR')
    else:
        driver.permit('FINISH');driver.finish(case,0)
    return dict(status='PASS_V9_PRODUCT_SYNTHETIC',case=case,sent=counts[0],received=counts[1],
        finishedTurns=counts[2],rooms=4,messages=receipt['messages'],ownershipChecked=receipt['ownershipChecked'],
        gateSamples=session.report()['gateSamples'],terminal=driver.terminal['state'],
        fixtureRoot=str(driver.root),journalRoot=str(session.lease.directory),
        syntheticOnly=True,actualCalls=0,realClaims=0,newReservationUsd='0.00',liveReady=False)


def serve():
    sys.addaudithook(deny_external)
    driver=session=server=thread=None
    try:
        bootstrap=read_line(sys.stdin)
        driver,session,adapter=create(bootstrap)
        server=O.B.server(adapter)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        # Ephemeral synthetic capability: pipe to owning Java only, never log/store.
        print(json.dumps(dict(uri='http://127.0.0.1:'+str(server.server_port),credential=session.secret,
             outputDirectory=str(session.lease.directory),permit=adapter.permit,case=bootstrap['case'])),flush=True)
        receipt=read_line(sys.stdin)
        result=complete(driver,session,bootstrap['case'],receipt)
        with (session.lease.directory/'v9-product-result.json').open('xb') as out:
            import os
            out.write(json.dumps(result,sort_keys=True,indent=2).encode());out.flush();os.fsync(out.fileno())
        print(json.dumps(result),flush=True)
        return 0
    except BaseException:
        if session is not None:session.lease.stopped=True
        if driver is not None and driver.terminal is None and driver.state not in ('NEW','FINISHED'):
            try:driver.abort('PRODUCT_ERROR')
            except BaseException:pass
        print('{"status":"V9_PRODUCT_STOPPED_NO_RESUME","actualCalls":0}',flush=True)
        return 2
    finally:
        if server is not None:
            server.shutdown();server.server_close()
        if thread is not None:thread.join(timeout=5)


def main(argv=None):
    argv=sys.argv[1:] if argv is None else argv
    if argv==['--fixture-stdio']:return serve()
    print('{"status":"V9_PRODUCT_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
