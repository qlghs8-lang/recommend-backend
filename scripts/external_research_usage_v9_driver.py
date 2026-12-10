"""V9 Session -> fixed Java driver. Code-only operational API; CLI stays inert.

No claim/preparation/private lookup is provided. The future caller supplies an
already connected exact Session and (real mode only) memory-only Java settings.
"""
import json
import os
from pathlib import Path
import subprocess
import threading
import time

import external_research_usage_v9_connection as P
C,S=P.C,P.S
WORK='target/external-research-usage-v9-driver-20261206'
JAVA='com.example.recommend.chat.config.ExternalResearchUsageV9Driver'
CLASSES='classes-v3'
PROPERTY='external.research.usage.v9.driver'
SOURCES=('scripts/external_research_usage_v9_driver.py',
         'scripts/test_external_research_usage_v9_driver.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9Driver.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9DriverTest.java',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_DRIVER_2026-12-06.md')
JAVA_SETTINGS=frozenset({'JWT_SECRET','INTEGRATION_V2_OWNER_EMAIL','INTEGRATION_V2_OWNER_PASSWORD',
                         'INTEGRATION_V2_OTHER_EMAIL','INTEGRATION_V2_OTHER_PASSWORD'})


class Stopped(ValueError):pass


def need(ok):
    if not ok:raise Stopped('V9_DRIVER_STOPPED_NO_RESUME')


def environment(synthetic,private=None):
    need(type(synthetic) is bool)
    child={k:os.environ[k] for k in ('SystemRoot','WINDIR','PATH','TEMP','TMP') if k in os.environ}
    if synthetic:need(private is None)
    else:
        need(type(private) is dict and set(private)==JAVA_SETTINGS)
        need(all(type(v) is str and 0<len(v.strip())<=8192 and '\0' not in v for v in private.values()))
        child.update(private)
    return child


def coverage(session):
    need(type(session) is P.Session and type(session.lease) is P.Lease and type(session.grant) is P.Grant)
    session._bound()
    index=session.grant.engine.authority.index
    need({str(r/rel) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}<=set(index['files']))
    for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        need(any(g['directory']==str(r/WORK/CLASSES) and g['pattern']=='*.class' for g in index['groups']))
        need(str(r/'target/external-research-usage-v8-work-20261204/classpath.json') in index['files'])


def command(session):
    """Closed property/class/classpath. No caller executable/classpath override."""
    coverage(session)
    root=P.V.ROOT
    path=root/'target/external-research-usage-v8-work-20261204/classpath.json'
    # The original full authority covers these bytes and every class group/jar.
    rows=json.loads(path.read_bytes())
    paths=[str(root/WORK/CLASSES)]+[row['path'] for row in rows]
    need(1<=len(paths)<=256 and all(type(p) is str and Path(p).is_absolute()
         and not any(c in p for c in ('\0','\r','\n',os.pathsep)) for p in paths))
    return ('java','-D'+PROPERTY+'='+('SYNTHETIC_V1' if session.grant.synthetic else 'APPROVED_V1'),
            '-cp',os.pathsep.join(paths),JAVA)


class Broker:
    """New V9 hello/binding only. Original SDK/public/control authorities retained."""
    def __init__(self,session):
        coverage(session);self.session=session;self.binding=dict(session.grant.binding());self.used=False;self.slot=False

    @property
    def secret(self):return self.session.secret
    @property
    def lease(self):return self.session.lease

    def gate(self):
        self.session._bound();self.session.grant.validate()
        C.exact(self.session.grant.binding(),self.binding)
        if self.slot:
            path=self.lease.directory/'java-launch.lock'
            need(not path.is_symlink() and path.resolve()==path)
            C.exact(C.decode(path.read_bytes()),self.binding)

    def control(self,path,data):
        with self.session.mutex,self.session.grant.mutex:
            if path=='/driver-gate':
                C.exact(data,self.binding);self.gate()
                return dict(status='V9_DRIVER_BOUND',binding=self.binding)
            if path=='/driver-start':
                need(not self.used);C.exact(data,self.binding);self.gate();self.used=True
                return dict(status='V9_DRIVER_STARTED',binding=self.binding)
            need(self.used)
            return self.session.control(path,data)

    def sdk(self,raw):
        need(self.used);return self.session.sdk(raw)

    def public(self,*args):
        need(self.used);return self.session.public(*args)


def consume(broker):
    """Durable single launch slot. Existing/partial slot never repaired."""
    broker.gate()
    folder=broker.lease.directory;path=folder/'java-launch.lock'
    need(folder==broker.session.grant.engine.reader._path(C.PAID))
    with path.open('xb') as out:
        out.write(json.dumps(broker.binding,sort_keys=True).encode());out.flush();os.fsync(out.fileno())
    C.exact(C.decode(path.read_bytes()),broker.binding)
    broker.slot=True
    broker.gate()


def bootstrap(broker,port):
    need(type(port) is int and 0<port<=65535)
    return dict(uri='http://127.0.0.1:'+str(port),credential=broker.secret,
                outputDirectory=str(broker.lease.directory),binding=broker.binding)


def run(session,*,enabled=False,private=None):
    """Future caller only. Does not connect, mint claims or load settings.

    All stdout/stderr is discarded; capability is stdin only. On any failure the
    existing Grant/Lease is terminal and the launch slot remains consumed.
    """
    need(enabled is True and type(session) is P.Session)
    with session.mutex:
        need(not getattr(session,'_v9_java_launch_consumed',False))
        session._v9_java_launch_consumed=True
    server=thread=child=None
    try:
        broker=Broker(session);consume(broker)
        args=command(session);env=environment(session.grant.synthetic,private)
        server=P.B.server(broker)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        broker.gate()
        left=900-(session.lease.clock()-session.lease.started)
        need(left>0)
        # No raw output or exception text is retained, including startup failure.
        child=subprocess.Popen(args,cwd=P.V.ROOT,env=env,stdin=subprocess.PIPE,
                               stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        payload=(json.dumps(bootstrap(broker,server.server_port))+'\n').encode('ascii')
        child.communicate(payload,timeout=left)
        need(child.returncode==0 and broker.used)
        session.finish_run()
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW',syntheticOnly=session.grant.synthetic,
                    actualBilling='UNKNOWN',liveReady=False)
    except BaseException:
        session.lease.stopped=True;session.grant.stop()
        raise Stopped('V9_DRIVER_STOPPED_NO_RESUME') from None
    finally:
        if child is not None and child.poll() is None:
            child.kill();child.wait(timeout=10)
        if server is not None:server.shutdown();server.server_close()
        if thread is not None:thread.join(timeout=5)


def main():
    print('{"status":"V9_DRIVER_DISABLED","actualCalls":0,"realClaims":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
