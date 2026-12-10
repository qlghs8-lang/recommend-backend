"""Code-only V9 claimed-registry -> Grant -> Session. CLI permanently inert.

No approval/claim writer, preparer, collector, server or Java launcher exists here.
Operational functions are future callers only; tests use marked public fixtures.
"""
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path
import stat
import threading
import time
import uuid

import external_research_usage_v9_semantic as S
import external_research_usage_v8_connected as W
C,V,B = S.C,W.V,W.B
WORK='target/external-research-usage-v9-connection-20261205'
SOURCES=('scripts/external_research_usage_v9_connection.py',
         'scripts/test_external_research_usage_v9_connection.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONNECTION_2026-12-05.md')
RUN=C.PAID+'/run.lock'
BIND=C.PAID+'/activation-binding.json'
START=C.PAID+'/driver-start.lock'
STOP=C.PAID+'/stopped.json'
END=C.PAID+'/terminal.json'
CONNECTION=C.REGISTRY+'/connection-start.lock'
INPUTS=S.FILES-{S.MARKER}
_TOKEN=object()


class Stopped(ValueError):pass


def need(ok,code):
    if not ok:raise Stopped('V9_CONNECTION_'+code)


class _Reader(C.PublicReader):
    def _path(self,rel,*,new=False):
        need(rel in INPUTS|{S.MARKER,C.PAID,BIND,START,STOP,END,CONNECTION},'PATH')
        path=self.root/rel
        need(self.root==self.root.resolve() and path==path.resolve(),'REDIRECT')
        for p in (path,*path.parents):
            try:info=p.lstat()
            except FileNotFoundError:
                need(new and (p.is_relative_to(self.root/C.PAID) or p==self.root/CONNECTION),'MISSING');continue
            need(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'REDIRECT')
        return path

    def capture(self,before_run=False):
        if self.fixture:C.exact(C.decode(self._read(S.MARKER)),S.PURPOSE)
        else:need(not (self.root/S.MARKER).exists(),'FIXTURE_IN_OPERATION')
        S.FixtureReader.tree(self)  # Same exact bounded receipt inventory, no record conversion.
        raw={rel:self._read(rel) for rel in sorted(INPUTS-({RUN} if before_run else set()))}
        S.FixtureReader.tree(self)
        return raw

    def write(self,rel,value):
        path=self._path(rel,new=True)
        with path.open('xb') as out:
            out.write(json.dumps(value,sort_keys=True,separators=(',',':')).encode());out.flush();os.fsync(out.fileno())
        C.exact(C.decode(self._read(rel)),value)


class _Engine:
    def __init__(self,root,prepared_sha256,authority,*,fixture=False,clock=None):
        need(type(fixture) is bool and type(authority) is C.EvidenceAuthority,'AUTHORITY')
        required={str(r/rel) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}
        need(required<=set(authority.index['files']),'INDEX_COVERAGE')
        need(fixture or clock is None,'REAL_CLOCK')
        self.reader=_Reader(root,prepared_sha256,fixture=fixture)
        self.authority=authority;self.digest=authority.digest;self.fixture=fixture
        self.clock=clock or (lambda:datetime.now(timezone.utc))
        self.route()
        if fixture:
            try:C.exact(C.decode(self.reader._read(S.MARKER)),S.PURPOSE)
            except BaseException:raise Stopped('V9_CONNECTION_FIXTURE_MARKER') from None

    def route(self):
        if not self.fixture:
            need(V.ROOT==C.frozen.CANONICAL and Path.cwd().resolve()==C.frozen.CANONICAL
                 and self.reader.root==C.frozen.CANONICAL,'CANONICAL_ONLY')
        allowed={'external-integration-paid-registry-v1','external-integration-paid-registry-v2',
            'external-integration-paid-registry-v3','external-integration-paid-registry-v4',
            'external-integration-authorized-v1','external-research-recheck-v3-approved-v1',
            'external-research-diagnostic-v4-approved-v1','external-research-followup-v5-approved-v1',
            'external-research-usage-v6-approved-v1',Path(W.C.REGISTRY).name,Path(W.C.PAID).name,
            Path(C.REGISTRY).name,Path(C.PAID).name}
        for pattern in ('external-integration-paid-registry-*','external-research-*-approved-*','external-integration-authorized-*'):
            entries=list((self.reader.root/'target').glob(pattern))
            need(len(entries)<=32 and all(p.name in allowed for p in entries),'UNREVIEWED_SUCCESSOR')

    def validate(self,*,before_run=False):
        self.route();phase='CAPTURE'
        try:
            if before_run:need(not (self.reader.root/C.PAID).exists(),'RUN_CONSUMED')
            raw=self.reader.capture(before_run);current=self.clock()
            prepared=C.decode(raw[C.PREPARED]);C.validate_prepared(prepared)
            C.exact(S.sha(raw[C.PREPARED]),self.reader.prepared_sha256)
            phase='APPROVAL'
            for rel,paid in ((C.READ_APPROVAL,False),(C.PAID_APPROVAL,True)):
                C.validate_approval(C.decode(raw[rel]),prepared,current,paid=paid)
            phase='READINESS';S.validate_readiness(raw,prepared,current)
            phase='FACTS';S.validate_facts(raw,current)
            phase='CLAIM'
            paid=C.decode(raw[C.PAID_APPROVAL]);claim=C.decode(raw[C.REGISTRY+'/successor.lock'])
            C.schema(claim,C.CLAIM_KEYS);C.hex_value(claim['launchId'],32)
            expected=dict(scope=C.SCOPE,state='CONSUMED_NO_RESUME',canonicalRunPath=C.PAID,
                launchId=claim['launchId'],approvalSha256=S.sha(raw[C.PAID_APPROVAL]),syntheticOnly=False,
                **{k:paid[k] for k in C.CLAIM_KEYS-{'scope','state','canonicalRunPath','launchId','approvalSha256','syntheticOnly'}})
            C.exact(claim,expected)
            phase='PROOF';C.exact(self.authority.digest,self.digest)
            if before_run:self.authority.verify(prepared)
            else:
                run=C.decode(raw[RUN])
                hello=dict(scope=C.SCOPE,mode='APPROVED',accountIds=[16,17],syntheticOnly=False,
                    launchId=claim['launchId'],approvalSha256=claim['approvalSha256'],owner=run['owner'])
                # Original authority and ordered binding proof, exact original records.
                C.PublicReader(self.reader.root,self.reader.prepared_sha256,fixture=self.fixture).inspect_binding(
                    hello,self.authority,**({'current':current} if self.fixture else {}))
            phase='REREAD';C.exact(self.reader.capture(before_run),raw)
            current=self.clock()
            for rel,is_paid in ((C.READ_APPROVAL,False),(C.PAID_APPROVAL,True)):
                C.validate_approval(C.decode(raw[rel]),prepared,current,paid=is_paid)
            S.validate_readiness(raw,prepared,current);S.validate_facts(raw,current)
            return raw,claim
        except BaseException:raise Stopped('V9_CONNECTION_'+phase) from None


class Grant:
    def __init__(self,token,engine):
        need(token is _TOKEN and type(engine) is _Engine,'PRIVATE_GRANT')
        self.engine=engine;self.mutex=threading.RLock();self.owner=None;self.started=False
        self.stopped=False;self.closed=False
        # The registry must already exist. Never make/repair a claim here.
        raw=engine.reader._read(C.REGISTRY+'/successor.lock');claim=C.decode(raw)
        C.schema(claim,C.CLAIM_KEYS)
        for key,value in dict(scope=C.SCOPE,state='CONSUMED_NO_RESUME',canonicalRunPath=C.PAID,syntheticOnly=False).items():
            C.exact(claim[key],value)
        C.hex_value(claim['launchId'],32)
        self.connection=dict(scope=C.SCOPE,state='CONNECTION_CONSUMED_NO_RESUME',owner=uuid.uuid4().hex,
            claimSha256=S.sha(raw),preparedSha256=engine.reader.prepared_sha256,
            evidenceIndexSha256=engine.digest,syntheticOnly=engine.fixture)
        try:
            engine.reader.write(CONNECTION,self.connection)
            self.raw,self.claim=engine.validate(before_run=True)
        except BaseException:
            self.stop();raise Stopped('V9_CONNECTION_CONSUMED_NO_RESUME') from None

    @property
    def synthetic(self):return self.engine.fixture

    def binding(self):
        return dict(scope=C.SCOPE,owner=self.owner,launchId=self.claim['launchId'],
            approvalSha256=self.claim['approvalSha256'],evidenceSha256=S.frozen.digest({p:S.sha(b) for p,b in self.raw.items()}),
            preparationSha256=self.engine.digest,syntheticOnly=self.synthetic)

    def _live(self,*,before_run=False,require_driver=True):
        need(not self.stopped and not self.closed,'STOPPED_NO_RESUME')
        self.engine.route();reader=self.engine.reader
        C.exact(C.decode(reader._read(CONNECTION)),self.connection)
        raw=reader.capture(before_run)
        C.exact({k:v for k,v in raw.items() if k!=RUN},self.raw)
        prepared=C.decode(raw[C.PREPARED]);current=self.engine.clock()
        for rel,paid in ((C.READ_APPROVAL,False),(C.PAID_APPROVAL,True)):
            C.validate_approval(C.decode(raw[rel]),prepared,current,paid=paid)
        if before_run:need(self.owner is None and not (reader.root/C.PAID).exists(),'RUN_CONSUMED')
        else:
            C.exact(C.decode(raw[RUN]),dict(scope=C.SCOPE,owner=self.owner,state='CLAIMED_NO_REQUESTS',syntheticOnly=False))
            C.exact(C.decode(reader._read(BIND)),self.binding())
            need(not (reader.root/STOP).exists() and not (reader.root/END).exists(),'TERMINAL')
            if require_driver:
                need(self.started,'DRIVER_REQUIRED');C.exact(C.decode(reader._read(START)),self.binding())

    def validate(self,*,before_run=False,require_driver=True):
        with self.mutex:
            try:
                self._live(before_run=before_run,require_driver=require_driver)
                raw,claim=self.engine.validate(before_run=before_run)
                C.exact({k:v for k,v in raw.items() if k!=RUN},self.raw);C.exact(claim,self.claim)
                self._live(before_run=before_run,require_driver=require_driver)
            except BaseException:
                self.stop();raise Stopped('V9_CONNECTION_GRANT_REJECTED_NO_RESUME') from None

    def stop(self):
        if self.stopped or self.closed:return
        self.stopped=True
        if self.owner is not None:
            try:self.engine.reader.write(STOP,dict(status='STOPPED_NO_RESUME',syntheticOnly=self.synthetic,actualBilling='UNKNOWN'))
            except BaseException:pass  # Partial/existing slot remains consumed; never overwrite/retry.


class Lease(V.Lease):
    def __init__(self,grant,clock=time.monotonic):
        need(type(grant) is Grant and type(self) is Lease,'EXACT_GRANT')
        need(grant.synthetic or clock is time.monotonic,'REAL_CLOCK')
        grant.validate(before_run=True)
        self.grant=grant;self.directory=grant.engine.reader._path(C.PAID,new=True)
        self.scenarios=V.V.scenarios(V.ROOT);self.clock=clock;self.started=clock()
        self.owner=uuid.uuid4().hex;self.mutex=threading.RLock();self.sequence=0;self.head='0'*64
        self.index=0;self.current=None;self.turn_kinds=[];self.output=0;self.pending=None;self.sent=set()
        self.stopped=False;self.reserved=Decimal('0');self.window=[];self.calls={'CLASSIFY':0,'WEB':0}
        self.synthetic=grant.synthetic
        self._session=None
        try:
            self.directory.mkdir(exist_ok=False)
            grant.engine.reader.write(RUN,dict(scope=C.SCOPE,owner=self.owner,state='CLAIMED_NO_REQUESTS',syntheticOnly=False))
            grant.owner=self.owner;grant.engine.reader.write(BIND,grant.binding())
            self.event('CLAIMED',{})
            grant.validate(require_driver=False)
            grant.engine.reader.write(START,grant.binding());grant.started=True;grant.validate()
        except BaseException:
            self.stopped=True;grant.stop();raise Stopped('V9_CONNECTION_RUN_CONSUMED_NO_RESUME') from None

    def event(self,stage,values):
        B.ledger.CanonicalLease.event(self,stage,dict(values,protocolScope=C.SCOPE,syntheticOnly=self.synthetic))


def _provider_values(grant):
    need(type(grant) is Grant and not grant.synthetic,'REAL_GRANT_REQUIRED')
    grant.validate()
    try:
        import winreg  # Only a future explicitly approved operational caller reaches here.
        values={}
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,'Environment') as source:
            for name in ('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN'):
                try:value,_=winreg.QueryValueEx(source,name)
                except FileNotFoundError:value=''
                if not isinstance(value,str) or not value.strip():value=os.environ.get(name,'')
                need(type(value) is str and bool(value.strip()),'PROVIDER_CONFIGURATION')
                values[name]=value
        grant.validate()
        return values
    except BaseException:
        grant.stop();raise Stopped('V9_CONNECTION_PROVIDER_UNAVAILABLE') from None


class ApprovedTransport:
    def __init__(self,grant):
        need(type(grant) is Grant and not grant.synthetic,'REAL_GRANT_REQUIRED')
        values=_provider_values(grant)
        self.grant=grant;self.session=None
        self._http=V.HttpTransport(V.tls_factory,values['OPENAI_API_KEY'],B.RemoteTransport('',values['APP_TMDB_READACCESSTOKEN']))
        # No DB/JWT/account setting is queried. Provider values stay in transport memory.

    def request_observed(self,*args):return self._http.request_observed(*args)

    def request(self,kind,path,body,timeout):
        need(type(self.session) is Session and self.session.transport is self,'BOUND_TRANSPORT')
        left=V.seconds_left(time.monotonic,self.session.turn_started,self.session.turn_started+20)-5
        need(left>0,'DRIVER_DEADLINE')
        return self._http.request(kind,path,body,min(timeout,left))


class MemoryTransport(W.SyntheticTransport):pass


def receive(transport,raw,wait,request,kind,lease,clock):
    need(type(lease) is Lease and (lease.synthetic and type(transport) is MemoryTransport or
         not lease.synthetic and type(transport) is ApprovedTransport and transport.grant is lease.grant),'TRANSPORT')
    need(type(lease._session) is Session and lease._session.transport is transport,'BOUND_TRANSPORT')
    B.require(type(raw) is bytes and B.decode(raw)==request,'V9_VALIDATED_WIRE_IDENTITY')
    with lease.mutex:
        B.require(not lease.stopped and lease.pending is not None and lease.pending.owner==lease.owner
                  and lease.pending.sequence in lease.sent,'V9_DISPATCHED_CALL_REQUIRED')
    call=W._JournalCall(lease)
    try:observation=W.D.Observation(enabled=True)
    except Exception:observation=None
    try:return W._receive(transport,raw,wait,request,kind,call,observation,clock)
    except Exception:call.reject(observation);raise
    finally:call.sealed=True


class Session(V.Session):
    def __init__(self,lease,transport,*,enabled=False,advance=None,turn_clock=time.monotonic):
        need(enabled is True and type(self) is Session and type(lease) is Lease,'SESSION_DISABLED')
        need(lease.synthetic and type(transport) is MemoryTransport or not lease.synthetic
             and type(transport) is ApprovedTransport and transport.grant is lease.grant,'TRANSPORT')
        need(lease.synthetic or turn_clock is time.monotonic and advance is None,'REAL_CLOCK')
        need(lease._session is None,'SESSION_CONSUMED');lease._session=self
        self.grant=lease.grant;self.grant.validate()
        super().__init__(lease,lease.scenarios,transport,'OFFLINE' if lease.synthetic else 'APPROVED',
                         [1,2] if lease.synthetic else [16,17],advance=advance,turn_clock=turn_clock)
        if lease.synthetic:transport.source.session=self;transport.clock=turn_clock
        else:transport.session=self
        self.gates=0

    def _authorize(self):
        try:self._bound();self.grant.validate();self.allowance();self.gates+=1
        except BaseException:
            self.lease.stopped=True;self.grant.stop()
            raise Stopped('V9_CONNECTION_AUTHORIZATION_REJECTED_NO_RESUME') from None

    def _live(self):
        try:self._bound();self.grant._live()
        except BaseException:
            self.lease.stopped=True;self.grant.stop()
            raise Stopped('V9_CONNECTION_BINDING_REJECTED_NO_RESUME') from None

    def _bound(self):
        need(type(self.lease) is Lease and self.lease._session is self and self.lease.grant is self.grant,'SESSION_BINDING')
        need(self.lease.synthetic and type(self.transport) is MemoryTransport and self.transport.source.session is self
             or not self.lease.synthetic and type(self.transport) is ApprovedTransport
             and self.transport.grant is self.grant and self.transport.session is self,'TRANSPORT_BINDING')

    def control(self,path,data):
        with self.mutex,self.grant.mutex:
            self._live()
            result=super().control(path,data)
            if path=='/hello':
                result.update(scope=C.SCOPE,syntheticOnly=self.lease.synthetic,owner=self.lease.owner,
                              launchId=self.grant.claim['launchId'],approvalSha256=self.grant.claim['approvalSha256'])
            return result

    def public(self,*args):
        with self.mutex,self.grant.mutex:
            self._live();return super().public(*args)

    def sdk(self,raw):
        with self.mutex,self.grant.mutex:
            try:
                B.require(not self.lease.stopped,'V5_STOPPED_NO_APPEND')
                self.allowance();s=self.lease.current
                request,kind=B.wire_request(raw,s,self.lease.output)
                B.require(datetime.now(B.timezone(B.timedelta(hours=9))).date()==self.evaluation_date,'EVALUATION_DATE_CHANGED')
                B.require((kind=='WEB')==(len(self.lease.turn_kinds)==1 and s['purpose'] is not None),'SDK_KIND_DRIFT')
                self._authorize()  # Original seam: after wire/kind/date, before reserve.
                reserve=5 if kind=='WEB' else 0
                self.allowance(reserve);permit=self.lease.reserve(kind);box={}
                def send():
                    wait=self.allowance(reserve)
                    body,decoded,usage=receive(self.transport,raw,wait,request,kind,self.lease,self.turn_clock)
                    box.update(body=body,decoded=decoded);return usage
                self.lease.dispatch(permit,send)
                if kind=='CLASSIFY':
                    with self.lease.mutex:
                        B.require(not self.lease.stopped,'V5_STOPPED_NO_APPEND')
                        report=V.F.diagnose(box['decoded'],s,self.attested,self.account_ids[0],self.rooms[s['room']],self.latest.get(self.rooms[s['room']]))
                        if report['decision']=='REJECTED':
                            self.lease.event('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2',report);self.stop('CLASSIFICATION_MISMATCH')
                if self.advance:self.advance(11)
                return box['body']
            finally:
                if self.lease.stopped:self.grant.stop()

    def finish_run(self):
        with self.mutex,self.grant.mutex:
            try:
                need(not self.lease.stopped and self.lease.index==11 and self.lease.current is None
                     and self.lease.pending is None and self.lease.calls=={'CLASSIFY':11,'WEB':5}
                     and self.gates==16 and str(self.lease.reserved)=='1.37','INCOMPLETE')
                self.grant.validate()
                self.grant.engine.reader.write(END,dict(status='COMPLETED_PENDING_HUMAN_REVIEW',syntheticOnly=self.lease.synthetic,actualBilling='UNKNOWN'))
                self.grant.closed=True
            except BaseException:
                self.lease.stopped=True;self.grant.stop();raise


def _connect(grant,*,fault='NONE',scenario='A1',lease_clock=time.monotonic,turn_clock=time.monotonic,advance=None):
    need(type(grant) is Grant,'EXACT_GRANT')
    need(grant.synthetic or (fault,scenario,lease_clock,turn_clock,advance)==('NONE','A1',time.monotonic,time.monotonic,None),'REAL_ARGUMENT')
    try:
        lease=Lease(grant,lease_clock)
        transport=MemoryTransport(fault,scenario) if grant.synthetic else ApprovedTransport(grant)
        return Session(lease,transport,enabled=True,advance=advance,turn_clock=turn_clock)
    except BaseException:grant.stop();raise


def connect(prepared_sha256,authority,*,enabled=False):
    """Future independently claimed canonical run only. NOT invoked by this task."""
    need(enabled is True,'DISABLED')
    return _connect(Grant(_TOKEN,_Engine(C.frozen.CANONICAL,prepared_sha256,authority)))


def fixture_grant(root,prepared_sha256,authority,*,enabled=False,clock=None):
    need(enabled is True,'FIXTURE_DISABLED')
    return Grant(_TOKEN,_Engine(root,prepared_sha256,authority,fixture=True,clock=clock))


def main():
    print('{"status":"V9_CONNECTION_DISABLED","actualCalls":0,"realClaims":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
