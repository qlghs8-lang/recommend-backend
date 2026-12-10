"""Opt-in, current-thread timing only. Never a verdict/permission authority."""
from copy import deepcopy
import json
import math
import os
import stat
import sys
import threading
import time
import uuid

import external_research_usage_v9_sdk as K
import external_fresh_artifact_proof as F
import external_registry_gated_offline as G

ROOT = K.O.ROOT
BASE = 'target/external-research-usage-v9-timing-offline'
WORK = 'target/external-research-usage-v9-timing-20261205'
SCOPE = 'V9_SYNTHETIC_SDK_TIMING_V1'
PHASES = ('GATE','BINDING','LIFECYCLE','SEMANTIC','AUTHORITY','PREPARATION',
          'PARENT','ARTIFACT_PROOF','ALLOWANCE','RESERVE','DISPATCH')
FUNCTIONS = (K.SyntheticSession._authorize, K.SyntheticSession._binding, K.L.Driver._unchanged,
             K.S.Consumer._validate, K.C.EvidenceAuthority.verify, G.ReferenceProof.preparation,
             G.ReferenceProof.parent, F.verify, K.O.V.Session.allowance,
             K.O.Lease.reserve, K.O.Lease.dispatch)
_CODES = {id(f.__code__):(f.__code__,name) for f,name in zip(FUNCTIONS,PHASES)}
MAX_EVENTS, MAX_DEPTH, MAX_NS = 128, 16, 900_000_000_000
TOOL_ID, TOOL_NAME = 3, 'v9-synthetic-timing'
STATES = ('OBSERVED','CLOCK_UNOBSERVABLE','EVENT_LIMIT','DEPTH_LIMIT','STACK_UNOBSERVABLE',
          'OBSERVER_ERROR','PROFILE_UNAVAILABLE','PROFILE_CHANGED')


class Recorder:
    """No frame locals, strings, arguments, return values or exceptions inspected."""
    def __init__(self, clock=time.perf_counter_ns):
        self.clock=clock;self.last=None;self.started=None;self.ended=None
        self.status='OBSERVED';self.events=0;self.stack=[]
        self.rows={name:[0,0,0] for name in PHASES}
        self.thread=threading.get_ident()
        self.active=True

    def tick(self):
        if self.status!='OBSERVED':return None
        try:
            value=self.clock()
            if (type(value) is not int or not 0<=value<2**63
                    or self.last is not None and (value<self.last or value-self.started>MAX_NS)):
                self.status='CLOCK_UNOBSERVABLE';return None
            if self.started is None:self.started=value
            self.last=value;return value
        except BaseException:
            self.status='CLOCK_UNOBSERVABLE';return None

    def event(self, frame, event, unused):
        try:
            self.code_event(frame.f_code,event,id(frame))
        except BaseException:self.status='OBSERVER_ERROR'

    def start(self, code, offset):
        self.code_event(code,'call',id(code))

    def leave(self, code, offset, unused):
        # PY_RETURN / PY_UNWIND carry a value/exception: never inspect it.
        self.code_event(code,'return',id(code))

    def code_event(self, code, event, identity):
        try:
            if not self.active or threading.get_ident()!=self.thread:return
            if self.status!='OBSERVED' or event not in ('call','return'):return
            target=_CODES.get(id(code))
            if target is None or code is not target[0]:return
            self.events+=1
            if self.events>MAX_EVENTS:self.status='EVENT_LIMIT';return
            now=self.tick()
            if now is None:return
            name=target[1]
            if event=='call':
                if len(self.stack)>=MAX_DEPTH:self.status='DEPTH_LIMIT';return
                if self.stack:
                    parent=self.stack[-1];self.rows[parent[1]][2]+=now-parent[3]
                self.stack.append([identity,name,now,now])
            else:
                if not self.stack or self.stack[-1][:2]!=[identity,name]:
                    self.status='STACK_UNOBSERVABLE';return
                _,_,started,last=self.stack.pop();row=self.rows[name]
                row[0]+=1;row[1]+=now-started;row[2]+=now-last
                if self.stack:self.stack[-1][3]=now
        except BaseException:
            self.status='OBSERVER_ERROR'

    def snapshot(self, ordinal, outcome):
        good=self.status=='OBSERVED' and self.ended is not None and not self.stack
        status=self.status if not self.stack or self.status!='OBSERVED' else 'STACK_UNOBSERVABLE'
        return dict(schemaVersion=1,scope=SCOPE,sdkOrdinal=ordinal,outcome=outcome,observation=status,
                    totalMs=math.ceil((self.ended-self.started)/1_000_000) if good else None,
                    stages=[dict(phase=name,exits=self.rows[name][0] if good else None,
                                 inclusiveMs=math.ceil(self.rows[name][1]/1_000_000) if good else None,
                                 selfMs=math.ceil(self.rows[name][2]/1_000_000) if good else None) for name in PHASES],
                    syntheticOnly=True,actualCalls=0,operationallyApproved=False,liveReady=False)


def _path(directory, filename=None):
    base=ROOT/BASE
    if directory.parent!=base or len(directory.name)!=32 or any(c not in '0123456789abcdef' for c in directory.name):
        raise ValueError('TIMING_PATH')
    if filename is not None and filename not in tuple(f'{n:02}.json' for n in range(1,17)):
        raise ValueError('TIMING_PATH')
    path=directory if filename is None else directory/filename
    if path!=path.resolve():raise ValueError('TIMING_REDIRECT')
    for p in (path,*path.parents):
        try:info=p.lstat()
        except FileNotFoundError:continue
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&0x400:
            raise ValueError('TIMING_REDIRECT')
    return path


class Observer:
    """Wrap one exact memory Session; diagnostic failure never replaces sdk's outcome.

    Fixed-code monitoring filters the calling thread. Existing tools are untouched.
    Disk writing occurs after sdk unwinds, including its failure path. No retry.
    """
    def __init__(self, session, *, enabled=False, clock=time.perf_counter_ns):
        if type(session) is not K.SyntheticSession:raise ValueError('TIMING_SYNTHETIC_ONLY')
        self.session=session;self.enabled=enabled is True;self.clock=clock
        self.directory=None;self.persistence='DISABLED';self.records=[]
        self.lock=threading.Lock()
        if self.enabled:
            self.persistence='FAILED'
            try:
                directory=ROOT/BASE/uuid.uuid4().hex
                _path(directory);directory.parent.mkdir(parents=True,exist_ok=True)
                _path(directory).mkdir(exist_ok=False)
                self.directory=directory;self.persistence='READY'
            except BaseException:pass

    def _persist(self, record):
        if self.persistence!='READY':return
        try:
            raw=json.dumps(record,sort_keys=True,separators=(',',':')).encode()
            if len(raw)>8192:raise ValueError('TIMING_BOUND')
            p=_path(self.directory,f'{record["sdkOrdinal"]:02}.json')
            with p.open('xb') as out:
                out.write(raw);out.flush();os.fsync(out.fileno())
        except BaseException:
            # Keep partial/existing files and disable future writes, never repair.
            self.persistence='FAILED'

    def sdk(self, raw):
        if not self.enabled or not self.lock.acquire(blocking=False):
            return self.session.sdk(raw)
        if len(self.records)>=16:
            self.lock.release();return self.session.sdk(raw)
        recorder=Recorder(self.clock);installed=False;outcome='RAISED';monitor=getattr(sys,'monitoring',None)
        try:
            try:
                if (monitor is None or sys.getprofile() is not None or sys.gettrace() is not None
                        or any(monitor.get_tool(i) is not None for i in range(6))):
                    recorder.status='PROFILE_UNAVAILABLE'
                else:
                    recorder.tick();monitor.use_tool_id(TOOL_ID,TOOL_NAME);installed=True
                    monitor.register_callback(TOOL_ID,monitor.events.PY_START,recorder.start)
                    monitor.register_callback(TOOL_ID,monitor.events.PY_RETURN,recorder.leave)
                    monitor.register_callback(TOOL_ID,monitor.events.PY_UNWIND,recorder.leave)
                    for code,_ in _CODES.values():
                        monitor.set_local_events(TOOL_ID,code,monitor.events.PY_START|monitor.events.PY_RETURN)
                    # Python does not permit local PY_UNWIND. Only exception
                    # unwinds use a global event, immediately filtered by code/thread.
                    monitor.set_events(TOOL_ID,monitor.events.PY_UNWIND)
            except BaseException:recorder.status='PROFILE_UNAVAILABLE'
            result=self.session.sdk(raw);outcome='RETURNED';return result
        finally:
            # Every observer operation is best-effort, including on BaseException.
            try:
                recorder.active=False
                if installed:
                    if monitor.get_tool(TOOL_ID)==TOOL_NAME:
                        try:
                            monitor.set_events(TOOL_ID,0)
                            for code,_ in _CODES.values():monitor.set_local_events(TOOL_ID,code,0)
                        finally:
                            monitor.clear_tool_id(TOOL_ID);monitor.free_tool_id(TOOL_ID)
                    else:recorder.status='PROFILE_CHANGED'
                    if sys.getprofile() is not None or sys.gettrace() is not None:
                        recorder.status='PROFILE_CHANGED'
                recorder.ended=recorder.tick()
                record=recorder.snapshot(len(self.records)+1,outcome)
                self.records.append(record);self._persist(record)
            except BaseException:
                self.persistence='FAILED'
            finally:self.lock.release()

    def report(self):
        return dict(status='SYNTHETIC_TIMING_ONLY',persistence=self.persistence,records=deepcopy(self.records),
                    coverage='OBSERVED_CALLS_ONLY',overheadIncluded=True,exceptionOrigin='UNOBSERVED',coldStability='UNVERIFIED',
                    actualCalls=0,realClaims=0,newReservationUsd='0.00',operationallyApproved=False,liveReady=False)


def main():
    print('{"status":"V9_TIMING_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
