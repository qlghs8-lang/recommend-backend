"""Inert V9 memory-settings + owned read-only Java app lifecycle.

No automatic environment/config/registry lookup. The caller supplies a setting
reader. It is invoked only inside the collector's first guarded DB callback.
"""
from dataclasses import dataclass
import json,os,secrets,subprocess,threading,time
from pathlib import Path
from types import SimpleNamespace
import external_research_usage_v9_read_adapters as R
C,L,K,A,E,G,I,S=R.C,R.L,R.K,R.A,R.E,R.G,R.I,R.S
WORK='target/external-research-usage-v9-read-bootstrap-20261206'
CLASSES='classes-v3'
JAVA='com.example.recommend.chat.config.ExternalResearchUsageV9ReadApp'
PROPERTY='external.research.usage.v9.read.app'
SOURCES=('scripts/external_research_usage_v9_read_bootstrap.py','scripts/test_external_research_usage_v9_read_bootstrap.py',
 'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9ReadApp.java',
 'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9ReadAppTest.java',
 'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_READ_BOOTSTRAP_2026-12-06.md')
DIRECTORY='target/external-research-usage-v9-read-bootstrap-v1'
ATTEMPT=DIRECTORY+'/attempt.json';READY=DIRECTORY+'/ready.json';CLOSED=DIRECTORY+'/closed.json';STOP=DIRECTORY+'/stopped.json'
FILES=frozenset((ATTEMPT,READY,CLOSED,STOP))


class Stopped(ValueError):pass
def need(ok):
    if not ok:raise Stopped('V9_READ_BOOTSTRAP_STOPPED_NO_RETRY')


def _authority(authority):
    a=R._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in SOURCES}<=set(a.index['files']))
    for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        need(any(g['directory']==str(r/WORK/CLASSES) and g['pattern']=='*.class' for g in a.index['groups']))
    return a


def _record(ctx,rel,value):
    need(rel in FILES);raw=G.encode(value);need(len(raw)<=4096)
    path=I._safe(ctx.root,ctx.root/rel)
    with path.open('xb') as out:
        need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno());opened=os.fstat(out.fileno())
    final=I._safe(ctx.root,path).stat();identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    with path.open('rb') as source:observed=source.read(4097)
    need(identity(opened)==identity(final) and observed==raw)


def _ready(ctx,nonce,value):
    need(type(value) is dict and type(value.get('port')) is int and 1<=value['port']<=65535)
    C.exact(value,dict(scope=C.READONLY,status='V9_READ_APP_READY',owner=ctx.kh.owner,claimSha256=ctx.kh.claim_sha256,
        nonceSha256=I.sha(nonce.encode()),syntheticOnly=ctx.fixture,readOnly=True,accountIds=[16,17],port=value['port']))


def _command(authority,fixture):
    a=_authority(authority);root=C.frozen.ROOT
    with (root/'target/external-research-usage-v8-work-20261204/classpath.json').open('rb') as source:raw=source.read(C.MAX_BYTES+1)
    rows=C.decode(b'{"rows":'+raw+b'}')['rows'];need(type(rows) is list)
    paths=[str(root/WORK/CLASSES)]+[row['path'] for row in rows]
    need(1<=len(paths)<=256 and all(type(p) is str and Path(p).is_absolute() and not any(c in p for c in ('\0','\r','\n',os.pathsep)) for p in paths))
    return ['java','-D'+PROPERTY+'='+('SYNTHETIC_V1' if fixture else 'APPROVED_V1'),'-cp',os.pathsep.join(paths),JAVA]


class _JavaApp:
    def __init__(self,ctx,private,nonce):
        self.child=None;self.ready=None;self.threads=[]
        payload=dict(scope=C.READONLY,owner=ctx.kh.owner,claimSha256=ctx.kh.claim_sha256,nonce=nonce,syntheticOnly=ctx.fixture,
            approvedAt=ctx.approval['approvedAt'],expiresAt=ctx.approval['expiresAt'],root=str(ctx.root),settings=private)
        raw=(json.dumps(payload,ensure_ascii=True,separators=(',',':'))+'\n').encode('ascii');need(len(raw)<=65536)
        env={k:os.environ[k] for k in R.OS_KEYS if k in os.environ};result={};deadline=time.monotonic()+120
        try:
            self.child=subprocess.Popen(_command(ctx.authority,ctx.fixture),cwd=C.frozen.ROOT,env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
            def send():
                try:need(self.child.stdin.write(raw)==len(raw));self.child.stdin.flush();result['sent']=True
                except BaseException:result['failed']=True
            def read():
                try:result['line']=self.child.stdout.readline(4097)
                except BaseException:result['failed']=True
            self.threads=[threading.Thread(target=fn,daemon=True) for fn in (send,read)]
            for t in self.threads:t.start()
            for t in self.threads:t.join(max(0,deadline-time.monotonic()))
            need(not any(t.is_alive() for t in self.threads) and not result.get('failed') and result.get('sent'))
            line=result.get('line',b'');need(len(line)<=4096 and line.endswith(b'\n') and self.child.poll() is None)
            value=C.decode(line);_ready(ctx,nonce,value);self.ready=value;self.port=value['port']
        except BaseException:
            self._kill();raise Stopped('V9_READ_BOOTSTRAP_STOPPED_NO_RETRY') from None
        finally:env.clear()

    def _kill(self):
        if self.child is not None:
            if self.child.poll() is None:
                self.child.kill()
                try:self.child.wait(timeout=2)
                except BaseException:pass
            for stream in (self.child.stdin,self.child.stdout):
                try:stream.close()
                except BaseException:pass
            for t in self.threads:t.join(1)

    def close(self):
        try:
            need(self.child is not None and self.child.poll() is None)
            self.child.stdin.write(b'STOP\n');self.child.stdin.flush();self.child.stdin.close()
            need(self.child.wait(timeout=10)==0)
        finally:self._kill()


@dataclass(frozen=True)
class FixtureRuntime:
    io:object
    launch:object


class _LateAdapter:
    def __init__(self,ctx,lookup,runtime):
        need(callable(lookup) and type(runtime) is FixtureRuntime and type(runtime.io) is R.FixtureIO and callable(runtime.launch))
        self.ctx,self.lookup,self.runtime=ctx,lookup,runtime;self.inner=self.app=None;self.memory={};self.consumed=False;self.closed=False;self.lock=threading.RLock()

    def _ensure(self):
        self.ctx.gate();I._safe(self.ctx.root,self.ctx.root/DIRECTORY).mkdir();self.consumed=True
        nonce=secrets.token_hex(32)
        _record(self.ctx,ATTEMPT,dict(state='BOOTSTRAP_NO_RESUME',owner=self.ctx.kh.owner,claimSha256=self.ctx.kh.claim_sha256,
            syntheticOnly=self.ctx.fixture,nonceSha256=I.sha(nonce.encode())))
        values={name:self.lookup(name) for name in sorted(R.SETTINGS)};self.lookup=None
        validator=R._Adapter(lambda:values,1,self.runtime.io)
        try:validator._load();self.memory=dict(validator._private)
        finally:validator.close();values.clear()
        self.app=self.runtime.launch(self.ctx,self.memory,nonce);_ready(self.ctx,nonce,self.app.ready)
        _record(self.ctx,READY,self.app.ready);self.ctx.gate()
        self.inner=R._Adapter(lambda:dict(self.memory),self.app.port,self.runtime.io)

    def _fail(self):
        if self.consumed:
            try:_record(self.ctx,STOP,dict(status='STOPPED_NO_RETRY',owner=self.ctx.kh.owner,syntheticOnly=self.ctx.fixture))
            except BaseException:pass

    def _call(self,name,*args):
        with self.lock:
            try:
                need(not self.closed)
                if self.inner is None:
                    need(name=='database');C.exact(list(args),[S.frozen.D.preflight.SQL]);self._ensure()
                return getattr(self.inner,name)(*args)
            except BaseException:
                self._fail()
                try:self.close()
                except BaseException:pass
                raise Stopped('V9_READ_BOOTSTRAP_STOPPED_NO_RETRY') from None

    def database(self,sql):return self._call('database',sql)
    def tmdb(self,path,timeout):return self._call('tmdb',path,timeout)
    def account(self,i,method,path):return self._call('account',i,method,path)

    def close(self):
        with self.lock:
            if self.closed:return
            self.closed=True
            try:
                if self.inner is not None:self.inner.close()
                if self.app is not None:
                    self.app.close();_record(self.ctx,CLOSED,dict(status='V9_READ_APP_CLOSED',owner=self.ctx.kh.owner,claimSha256=self.ctx.kh.claim_sha256,syntheticOnly=self.ctx.fixture))
            except BaseException:
                self._fail();raise Stopped('V9_READ_BOOTSTRAP_STOPPED_NO_RETRY') from None
            finally:self.memory.clear();self.lookup=None


def _run(root,ph,ah,kh,authority,lookup,fixture,clock,runtime):
    adapter=None
    try:
        a=_authority(authority);reader=K._Reader(root,fixture);reader.marker()
        _,_,approval=K._capture(reader,ph,ah,fixture,clock())
        ctx=SimpleNamespace(root=root,kh=kh,approval=approval,fixture=fixture,authority=a,
            gate=lambda:K._review(root,kh,ph,ah,a,fixture,clock))
        adapter=_LateAdapter(ctx,lookup,runtime)
        result=L._collect(root,ph,ah,kh,a,adapter,fixture,clock);adapter.close();ctx.gate();return result
    except BaseException:
        if adapter is not None and adapter.consumed:
            adapter._fail()
            try:L._write(L._Reader(root,fixture),K.STOP,G.encode(dict(status='STOPPED_NO_RETRY',syntheticOnly=fixture,actualBilling='UNKNOWN',openAiCalls=0)))
            except BaseException:pass
        raise Stopped('V9_READ_BOOTSTRAP_STOPPED_NO_RETRY') from None
    finally:
        if adapter is not None:
            try:adapter.close()
            except BaseException:pass


def collect(ph,ah,kh,authority,lookup,*,enabled=False):
    need(enabled is True)
    io=R.FixtureIO(R._connection,subprocess.Popen,time.monotonic,A._now)
    return _run(C.frozen.CANONICAL,ph,ah,kh,authority,lookup,False,A._now,FixtureRuntime(io,_JavaApp))


def collect_fixture(root,ph,ah,kh,authority,lookup,runtime,*,enabled=False,clock=A._now):
    need(enabled is True and type(runtime) is FixtureRuntime and runtime.launch is not _JavaApp
         and type(runtime.io) is R.FixtureIO and runtime.io.connection is not R._connection and runtime.io.process is not subprocess.Popen)
    return _run(root,ph,ah,kh,authority,lookup,True,clock,runtime)


def main():
    print('{"status":"V9_READ_BOOTSTRAP_DISABLED","actualCalls":0,"liveReady":false}');return 0


if __name__=='__main__':raise SystemExit(main())
