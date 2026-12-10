"""Default-disabled fixed V9 read adapters. No environment/config discovery.

Only a future caller may supply an already authorized in-memory settings provider
and its own validated inspection-app port. This module never starts an app.
"""
import base64
from dataclasses import dataclass
from datetime import datetime,timezone
import hashlib
import hmac
import http.client
import os
import re
import subprocess
import threading
import time

import external_research_usage_v9_read_collector as L
from catalog_pool import MYSQL_BIN
C,K,A,E,G,I,S=L.C,L.K,L.A,L.E,L.G,L.I,L.S
WORK='target/external-research-usage-v9-read-adapters-20261206'
SOURCES=('scripts/external_research_usage_v9_read_adapters.py',
         'scripts/test_external_research_usage_v9_read_adapters.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_READ_ADAPTERS_2026-12-06.md')
DEPENDENCIES=('scripts/catalog_pool.py','src/main/java/com/example/recommend/config/JwtUtil.java',
 'src/main/java/com/example/recommend/controller/UserController.java',
 'src/main/java/com/example/recommend/controller/dto/LoginResponse.java')
SETTINGS=frozenset(('SPRING_DATASOURCE_URL','SPRING_DATASOURCE_USERNAME','SPRING_DATASOURCE_PASSWORD',
 'APP_TMDB_READACCESSTOKEN','JWT_SECRET','INTEGRATION_V2_OWNER_EMAIL','INTEGRATION_V2_OWNER_PASSWORD',
 'INTEGRATION_V2_OTHER_EMAIL','INTEGRATION_V2_OTHER_PASSWORD'))
OS_KEYS=('SystemRoot','WINDIR','PATH','TEMP','TMP')


class Stopped(ValueError):pass


def need(ok):
    if not ok:raise Stopped('V9_READ_ADAPTER_STOPPED_NO_RETRY')


def _connection(tls,host,port,timeout):
    return (http.client.HTTPSConnection if tls else http.client.HTTPConnection)(host,port,timeout=timeout)


@dataclass(frozen=True)
class FixtureIO:
    connection:object
    process:object
    monotonic:object
    now:object


def _segment(value):
    need(type(value) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,8192}',value) is not None)
    raw=base64.urlsafe_b64decode(value+'='*((-len(value))%4))
    need(base64.urlsafe_b64encode(raw).decode().rstrip('=')==value);return raw


def _jwt(token,secret,email,uid,current):
    need(type(token) is str and len(token)<=8192)
    parts=token.split('.');need(len(parts)==3)
    header,claims=C.decode(_segment(parts[0])),C.decode(_segment(parts[1]))
    need(set(header) in ({'alg'},{'alg','typ'}) and header['alg']=='HS256' and header.get('typ','JWT')=='JWT')
    signature=hmac.new(secret.encode(),('.'.join(parts[:2])).encode('ascii'),hashlib.sha256).digest()
    need(hmac.compare_digest(signature,_segment(parts[2])))
    C.schema(claims,{'uid','ver','sub','iat','exp'})
    need(type(claims['uid']) is int and claims['uid']==uid and claims['sub']==email
         and type(claims['ver']) is int and claims['ver']>=0)
    start,end=claims['iat'],claims['exp'];now=current.timestamp()
    need(type(start) is int and type(end) is int and start<=now<end and 0<end-start<=3600)


def _mysql(private,process,clock):
    """Fixed mysql child; bounded stdout/stderr, fixed SQL, no inherited secrets."""
    args=[str(MYSQL_BIN/'mysql.exe'),'--protocol=TCP','--host=127.0.0.1','--port=3306','--connect-timeout=5',
          '--default-character-set=utf8mb4','--user='+private['SPRING_DATASOURCE_USERNAME'],
          '--database=myproject','--batch','--raw','--skip-column-names']
    env={k:os.environ[k] for k in OS_KEYS if k in os.environ};env['MYSQL_PWD']=private['SPRING_DATASOURCE_PASSWORD']
    child=None;threads=[];failed=threading.Event();result={};deadline=clock()+60
    try:
        child=process(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env)
        def drain(name,stream):
            try:
                chunks=[];size=0
                while True:
                    chunk=stream.read1(min(8192,C.MAX_BYTES-size+1))
                    if not chunk:break
                    need(type(chunk) is bytes);size+=len(chunk);need(size<=C.MAX_BYTES)
                    if name=='stdout':chunks.append(chunk)
                if name=='stdout':result[name]=b''.join(chunks)
            except BaseException:
                failed.set()
                try:child.kill()
                except BaseException:pass
        def send():
            try:
                raw=S.frozen.D.preflight.SQL.encode('utf-8');need(child.stdin.write(raw)==len(raw));child.stdin.close()
            except BaseException:
                failed.set()
                try:child.kill()
                except BaseException:pass
        threads=[threading.Thread(target=drain,args=(name,stream),daemon=True) for name,stream in (('stdout',child.stdout),('stderr',child.stderr))]
        threads.append(threading.Thread(target=send,daemon=True))
        for thread in threads:thread.start()
        remaining=deadline-clock();need(remaining>0);code=child.wait(timeout=remaining)
        for thread in threads:thread.join(max(0,deadline-clock()))
        need(clock()<deadline and not failed.is_set() and not any(t.is_alive() for t in threads) and code==0 and 'stdout' in result)
        return result['stdout']
    finally:
        env.clear()
        if child is not None:
            if child.poll() is None:
                child.kill()
                try:child.wait(timeout=2)
                except BaseException:pass
            for stream in (child.stdin,child.stdout,child.stderr):
                try:stream.close()
                except BaseException:pass
            for thread in threads:thread.join(1)


class _Adapter:
    def __init__(self,provider,port,io):
        need(callable(provider) and type(port) is int and 1<=port<=65535 and type(io) is FixtureIO)
        need(all(callable(v) for v in (io.connection,io.process,io.monotonic,io.now)))
        self._provider,self._port,self._io=provider,port,io
        self._private={};self._tokens={};self._step=0;self._stopped=False;self._mutex=threading.Lock()

    def _load(self):
        if self._private:return
        value=self._provider();need(type(value) is dict and set(value)==SETTINGS)
        need(all(type(v) is str and 0<len(v.strip())<=8192 and not any(c in v for c in ('\0','\r','\n')) for v in value.values()))
        need(value['SPRING_DATASOURCE_URL'].split('?',1)[0]=='jdbc:mysql://localhost:3306/myproject'
             and len(value['JWT_SECRET'].encode())>=32
             and value['INTEGRATION_V2_OWNER_EMAIL']!=value['INTEGRATION_V2_OTHER_EMAIL'])
        self._private=dict(value);self._provider=None

    def _clear(self):
        self._private.clear();self._tokens.clear();self._provider=None;self._stopped=True

    def close(self):
        with self._mutex:self._clear()

    def _http(self,tls,host,port,method,path,headers,body,timeout,json_required):
        start=self._io.monotonic();connection=self._io.connection(tls,host,port,timeout)
        def remaining():
            left=timeout-(self._io.monotonic()-start);need(left>0)
            if connection.sock is not None:connection.sock.settimeout(left)
        try:
            connection.request(method,path,body,headers);remaining();response=connection.getresponse();remaining()
            if json_required:need(response.getheader('Content-Type','').lower().split(';',1)[0].strip()=='application/json')
            chunks=[];size=0
            while True:
                remaining();part=response.read1(min(8192,C.MAX_BYTES-size+1))
                if not part:break
                need(type(part) is bytes);size+=len(part);need(size<=C.MAX_BYTES);chunks.append(part)
            remaining();need(type(response.status) is int)
            return response.status,b''.join(chunks)
        finally:connection.close()

    def _perform(self,kind,args):
        with self._mutex:
            try:
                need(not self._stopped)
                expected=[('DATABASE',(S.frozen.D.preflight.SQL,)),*(('TMDB',(p,4)) for p in S.frozen.PATHS),
                          ('DATABASE',(S.frozen.D.preflight.SQL,)),*(('ACCOUNT',(i,m,p)) for i,(m,p) in enumerate(L.METHODS,1))]
                need(self._step<len(expected));entry=expected[self._step]
                C.exact([kind,list(args)],[entry[0],list(entry[1])]);self._step+=1
                self._load()
                if kind=='DATABASE':return _mysql(self._private,self._io.process,self._io.monotonic)
                if kind=='TMDB':
                    status,raw=self._http(True,'api.themoviedb.org',443,'GET',args[0],
                        {'Accept':'application/json','Authorization':'Bearer '+self._private['APP_TMDB_READACCESSTOKEN']},None,4,True)
                    need(status==200);C.decode(raw);return raw
                i,method,path=args;headers={'Accept':'application/json'};body=None
                prefix='OWNER' if i in (2,3) else 'OTHER';uid=16 if prefix=='OWNER' else 17
                email=self._private['INTEGRATION_V2_'+prefix+'_EMAIL']
                if i in (2,4):
                    body=G.encode(dict(email=email,password=self._private['INTEGRATION_V2_'+prefix+'_PASSWORD']))
                    headers['Content-Type']='application/json'
                elif i in (3,5):
                    token=self._tokens[uid];_jwt(token,self._private['JWT_SECRET'],email,uid,self._io.now())
                    headers['Authorization']='Bearer '+token
                status,raw=self._http(False,'127.0.0.1',self._port,method,path,headers,body,8,i in (2,4))
                need(status==(401,200,404,200,404)[i-1])
                if i in (2,4):
                    value=C.decode(raw);C.schema(value,{'token','email','nickname'});need(value['email']==email)
                    _jwt(value['token'],self._private['JWT_SECRET'],email,uid,self._io.now());self._tokens[uid]=value['token']
                result=G.encode(dict(status=status,jwtSignatureVerified=i>1))
                if self._step==11:self._clear()
                return result
            except BaseException:
                self._clear();raise Stopped('V9_READ_ADAPTER_STOPPED_NO_RETRY') from None

    def database(self,sql):return self._perform('DATABASE',(sql,))
    def tmdb(self,path,timeout):return self._perform('TMDB',(path,timeout))
    def account(self,sequence,method,path):return self._perform('ACCOUNT',(sequence,method,path))


def _authority(authority):
    local=L._authority(authority)
    need({str(r/p) for r in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for p in (*SOURCES,*DEPENDENCIES)}<=set(local.index['files']))
    return local


def _run(root,ph,ah,kh,authority,provider,port,fixture,clock,io):
    adapter=None
    try:
        local=_authority(authority);adapter=_Adapter(provider,port,io)
        return L._collect(root,ph,ah,kh,local,adapter,fixture,clock)
    finally:
        if adapter is not None:adapter.close()


def collect(ph,ah,kh,authority,provider,port,*,enabled=False):
    need(enabled is True)
    io=FixtureIO(_connection,subprocess.Popen,time.monotonic,lambda:datetime.now(timezone.utc))
    return _run(C.frozen.CANONICAL,ph,ah,kh,authority,provider,port,False,A._now,io)


def collect_fixture(root,ph,ah,kh,authority,provider,port,io,*,enabled=False,clock=A._now):
    need(enabled is True)
    # Fixture calls must explicitly provide their I/O; no implicit live fallback.
    need(type(io) is FixtureIO and io.connection is not _connection and io.process is not subprocess.Popen)
    return _run(root,ph,ah,kh,authority,provider,port,True,clock,io)


def main():
    print('{"status":"V9_READ_ADAPTERS_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
