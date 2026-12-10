"""Synthetic-only driver lifecycle. No process/network/private loader or operational Grant."""
from copy import deepcopy
import json
import os
from pathlib import Path
import stat
import threading

import external_research_usage_v9_semantic as S
import external_research_usage_driver_launch as launch
C = S.C
WORK = 'target/external-research-usage-v9-lifecycle-20261205'
SLOT = 'synthetic-driver-lifecycle'
JAVA = 'com.example.recommend.chat.config.ExternalResearchUsageV9Lifecycle'
SOURCES = ('scripts/external_research_usage_v9_lifecycle.py','scripts/test_external_research_usage_v9_lifecycle.py',
    'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9Lifecycle.java',
    'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9LifecycleTest.java',
    'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_LIFECYCLE_2026-12-05.md')


class Stopped(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Stopped('V9_LIFECYCLE_'+code)


def command(mode, classpath):
    need(type(mode) is str and mode in ('NORMAL','INCOMPLETE'), 'MODE')
    try:
        checked = launch.successor_command('APPROVED_V1',classpath)
    except Exception:
        raise Stopped('V9_LIFECYCLE_CLASSPATH') from None
    return ('java','-Dexternal.usage.v9.lifecycle=SYNTHETIC_LIFECYCLE_V1','-cp',checked[3],JAVA,mode)


class _Reader(C.PublicReader):
    def _path(self, rel):
        need(rel in (SLOT+'/start.json',SLOT+'/terminal.json'), 'PATH')
        return _fixed(self.root,rel)


def _fixed(root, rel, *, new=False):
    C.PublicReader(root,'0'*64,fixture=True)  # Exact UUID fixture root, before IO.
    need(rel in (SLOT,SLOT+'/start.json',SLOT+'/terminal.json'), 'PATH')
    path = root/rel
    need(root==root.resolve() and path==path.resolve(), 'REDIRECT')
    for p in (path,*path.parents):
        if p==path and new and not p.exists():
            continue
        info=p.lstat()
        need(not stat.S_ISLNK(info.st_mode) and not (getattr(info,'st_file_attributes',0)&0x400), 'REDIRECT')
    return path


class Driver:
    def __init__(self, consumer):
        need(type(consumer) is S.Consumer and type(consumer.reader) is S.FixtureReader
            and consumer.reader.fixture is True, 'FIXTURE_ONLY')
        required={str(root/rel) for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}
        index=consumer.authority.index
        need(required <= set(index['files']), 'INDEX_COVERAGE')
        groups={(r['directory'],r['pattern']) for r in index['groups']}
        need(all((str(root/WORK/'classes'),'*.class') in groups for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE)), 'BYTECODE_COVERAGE')
        self.consumer=consumer;self.root=consumer.reader.root;self.state='NEW';self.start=None
        self.reader=_Reader(self.root,consumer.reader.prepared_sha256,fixture=True)
        self.mutex=threading.Lock();self.terminal=None

    def _read(self, name):
        rel=SLOT+'/'+name+'.json'
        need(self.reader._path(rel).stat().st_size <= 4096,'RECORD_BOUND')
        return C.decode(self.reader._read(rel))

    def _write(self, name, record):
        p=_fixed(self.root,SLOT+'/'+name+'.json',new=True)
        with p.open('xb') as out:
            out.write(json.dumps(record,sort_keys=True,separators=(',',':')).encode())
            out.flush();os.fsync(out.fileno())
        C.exact(self._read(name),record)

    def _close(self, state, reason):
        self.state='STOPPED'
        if self.start is None:
            return
        record=dict(self.start,state=state,reason=reason)
        try:
            self._write('terminal',record)
            self.terminal=record
        except BaseException:
            raise Stopped('V9_LIFECYCLE_TERMINAL_UNWRITABLE_NO_RESUME') from None

    def begin(self, hello):
        with self.mutex:
            need(self.state=='NEW','INSTANCE_CONSUMED');self.state='STOPPED'
            try:
                self.consumer.consume(hello)
                review=self.consumer.handoff()
                binding=review['bindingReview']
                record=dict(schemaVersion=1,scope=C.SCOPE,syntheticOnly=True,state='START_BOUND_NO_PRODUCT',
                    owner=self.consumer.record['owner'],bindingOwner=binding['run']['owner'],
                    launchId=binding['claim']['launchId'],approvalSha256=binding['claim']['approvalSha256'],
                    evidenceSha256=self.consumer.record['evidenceSha256'],preparationSha256=self.consumer.authority.digest)
                folder=_fixed(self.root,SLOT,new=True);folder.mkdir(exist_ok=False)
                self.start=record;self._write('start',record)
                self.state='BOUND'
            except BaseException:
                # Retain even partial semantic/lifecycle slots. Never repair or resume.
                raise Stopped('V9_LIFECYCLE_START_FAILED_NO_RESUME') from None

    def _unchanged(self):
        C.exact(self._read('start'),self.start)
        need(not _fixed(self.root,SLOT+'/terminal.json',new=True).exists(),'TERMINAL_PRESENT')
        C.exact(C.decode(self.consumer.reader._read(S.SLOT+'/consumed.json')),self.consumer.record)

    def permit(self, phase):
        with self.mutex:
            expected={'BOUND':'START','START_PERMITTED':'RUN','RUN_PERMITTED':'FINISH'}.get(self.state)
            need(self.state not in ('NEW','STOPPED','FINISHED'),'INSTANCE_CONSUMED')
            self.state='STOPPED'
            try:
                need(type(phase) is str and phase==expected,'SEQUENCE')
                self._unchanged()
                raw,binding=self.consumer._validate(self.consumer.hello)
                C.exact(raw,self.consumer.raw);self._unchanged()
                line=C.binding_wire(binding)+'|'+self.start['owner']+'|'+self.start['evidenceSha256']+'|'+self.start['preparationSha256']
                self.state=phase+'_PERMITTED'
                return 'PERMIT|'+phase+'|'+line
            except BaseException:
                self._close('STOPPED_SYNTHETIC','GATE_REJECTED')
                raise Stopped('V9_LIFECYCLE_GATE_REJECTED_NO_RESUME') from None

    def finish(self, outcome, returncode):
        with self.mutex:
            need(self.state=='FINISH_PERMITTED','INSTANCE_CONSUMED')
            try:
                need(type(outcome) is str and outcome in ('NORMAL','INCOMPLETE') and type(returncode) is int and returncode==0,'RESULT')
                self._unchanged()
                C.exact(self.consumer.reader.capture(),self.consumer.raw)
                prepared=C.decode(self.consumer.raw[C.PREPARED]);current=self.consumer.clock()
                C.validate_approval(C.decode(self.consumer.raw[C.READ_APPROVAL]),prepared,current)
                C.validate_approval(C.decode(self.consumer.raw[C.PAID_APPROVAL]),prepared,current,paid=True)
                self._close('COMPLETE_SYNTHETIC' if outcome=='NORMAL' else 'STOPPED_SYNTHETIC',
                    'NORMAL' if outcome=='NORMAL' else 'INCOMPLETE')
                self.state='FINISHED'
                return dict(status=self.terminal['state'],reason=self.terminal['reason'],syntheticOnly=True,
                    operationallyApproved=False,liveReady=False,actualCalls=0,realClaims=0)
            except BaseException:
                if self.terminal is None:
                    self._close('STOPPED_SYNTHETIC','OUTPUT_REJECTED')
                raise Stopped('V9_LIFECYCLE_RESULT_REJECTED_NO_RESUME') from None

    def abort(self, reason):
        with self.mutex:
            need(self.state not in ('NEW','FINISHED') and self.terminal is None,'INSTANCE_CONSUMED')
            need(type(reason) is str and reason in ('PROCESS_LOST','PROTOCOL','PRODUCT_ERROR','OUTPUT_REJECTED'),'REASON')
            self._close('STOPPED_SYNTHETIC',reason)


def main():
    print('{"status":"V9_LIFECYCLE_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__=='__main__':
    raise SystemExit(main())
