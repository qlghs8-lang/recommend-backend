"""Fake socket/process and synthetic credentials only. No real configuration."""
import base64
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import timedelta
import hashlib
import hmac
from io import BytesIO,StringIO
import json
import subprocess
import time
import unittest
from unittest.mock import patch

import external_research_usage_v9_read_adapters as R
import test_external_research_usage_v9_read_collector as T
import external_fresh_artifact_proof as F
C,K,A,E,G,I,S,L=R.C,R.K,R.A,R.E,R.G,R.I,R.S,R.L
NOW=T.NOW;CANARY=T.CANARY


def settings():
    return dict(SPRING_DATASOURCE_URL='jdbc:mysql://localhost:3306/myproject',SPRING_DATASOURCE_USERNAME='synthetic_user',
        SPRING_DATASOURCE_PASSWORD=CANARY,APP_TMDB_READACCESSTOKEN=CANARY,JWT_SECRET=CANARY*2,
        INTEGRATION_V2_OWNER_EMAIL='owner@example.invalid',INTEGRATION_V2_OWNER_PASSWORD=CANARY,
        INTEGRATION_V2_OTHER_EMAIL='other@example.invalid',INTEGRATION_V2_OTHER_PASSWORD=CANARY)


def token(uid=16,**changes):
    value=dict(uid=uid,ver=0,sub=settings()['INTEGRATION_V2_'+('OWNER' if uid==16 else 'OTHER')+'_EMAIL'],iat=int(NOW.timestamp()),exp=int(NOW.timestamp())+3600)
    value.update(changes)
    encode=lambda b:base64.urlsafe_b64encode(b).decode().rstrip('=')
    signed=encode(G.encode(dict(alg='HS256')))+'.'+encode(G.encode(value))
    return signed+'.'+encode(hmac.new(settings()['JWT_SECRET'].encode(),signed.encode(),hashlib.sha256).digest())


class Input(BytesIO):
    def close(self):
        self.saved=self.getvalue();super().close()


class Process:
    def __init__(self,raw,stderr=b'',code=0):
        self.stdin=Input();self.stdout=BytesIO(raw);self.stderr=BytesIO(stderr);self.code=code;self.killed=False;self.timeout=None
    def wait(self,timeout):self.timeout=timeout;return self.code
    def poll(self):return self.code
    def kill(self):self.killed=True


class Response(BytesIO):
    def __init__(self,status,raw,content_type='application/json'):super().__init__(raw);self.status=status;self.content_type=content_type
    def getheader(self,name,default=''):return self.content_type if name=='Content-Type' else default


class Connection:
    def __init__(self,owner,target):self.owner=owner;self.target=target;self.sock=self;self.closed=False;self.timeouts=[]
    def settimeout(self,value):self.timeouts.append(value)
    def request(self,method,path,body,headers):self.requested=(method,path,body,headers);self.owner.requests.append((self.target,self.requested))
    def getresponse(self):
        if self.owner.response is not None:return self.owner.response(self)
        tls,host,port,timeout=self.target;method,path,body,headers=self.requested
        if tls:return Response(200,T.Fake().tmdb(path,4))
        if method=='POST':
            value=C.decode(body);uid=16 if value['email']==settings()['INTEGRATION_V2_OWNER_EMAIL'] else 17
            return Response(200,G.encode(dict(token=token(uid),email=value['email'],nickname=CANARY)))
        return Response(404 if 'Authorization' in headers else 401,CANARY.encode())
    def close(self):self.closed=True


class FakeIO:
    def __init__(self):self.requests=[];self.connections=[];self.processes=[];self.process_args=[];self.response=None;self.db_override=None
    def connection(self,tls,host,port,timeout):
        c=Connection(self,(tls,host,port,timeout));self.connections.append(c);return c
    def process(self,args,**kwargs):
        self.process_args.append((list(args),dict(kwargs,env=dict(kwargs['env']))))
        p=self.db_override() if self.db_override else Process('\n'.join(json.dumps(r) for r in T.rows()).encode())
        self.processes.append(p);return p
    def value(self):return R.FixtureIO(self.connection,self.process,time.monotonic,lambda:NOW)


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(root/p):'a'*64 for p in (*R.SOURCES,*R.DEPENDENCIES)})
    return C.EvidenceAuthority(index,F.digest(index))


class AdapterTests(unittest.TestCase):
    def setUp(self):self.io=FakeIO();self.loads=0;self.private=settings();self.adapter=R._Adapter(self.provider,43123,self.io.value())
    def provider(self):self.loads+=1;return self.private
    def db(self):return self.adapter.database(S.frozen.D.preflight.SQL)
    def before_accounts(self):
        self.db()
        for path in S.frozen.PATHS:self.adapter.tmdb(path,4)
        self.db()
    def complete(self):
        self.before_accounts()
        return [C.decode(self.adapter.account(i,m,p)) for i,(m,p) in enumerate(L.METHODS,1)]

    def test_constructor_is_lazy_and_complete_order_counts_fixed_targets(self):
        self.assertEqual(0,self.loads);out=self.complete();self.assertEqual(1,self.loads)
        self.assertEqual([401,200,404,200,404],[v['status'] for v in out]);self.assertEqual(2,len(self.io.processes));self.assertEqual(9,len(self.io.requests))
        self.assertEqual([(True,'api.themoviedb.org',443,4)]*4, [c.target for c in self.io.connections[:4]])
        self.assertEqual([(False,'127.0.0.1',43123,8)]*5,[c.target for c in self.io.connections[4:]])
        self.assertTrue(all(c.closed for c in self.io.connections));self.assertEqual({},self.adapter._private);self.assertEqual({},self.adapter._tokens)

    def test_fixed_sql_child_environment_and_no_password_in_argv(self):
        self.db();args,kw=self.io.process_args[0]
        self.assertEqual(str(R.MYSQL_BIN/'mysql.exe'),args[0]);self.assertIn('--database=myproject',args);self.assertIn('--host=127.0.0.1',args)
        self.assertNotIn(CANARY,str(args));self.assertEqual(CANARY,kw['env']['MYSQL_PWD'])
        self.assertTrue(set(kw['env'])<=set(R.OS_KEYS)|{'MYSQL_PWD'})
        self.assertEqual(S.frozen.D.preflight.SQL.encode(),self.io.processes[0].stdin.saved)
        self.assertTrue(0<self.io.processes[0].timeout<=60)

    def test_tmdb_and_loopback_secrets_are_separate_and_not_in_projection(self):
        out=self.complete()
        for target,(method,path,body,headers) in self.io.requests:
            if target[0]:self.assertEqual('Bearer '+CANARY,headers['Authorization']);self.assertIsNone(body)
            else:
                self.assertNotEqual('Bearer '+CANARY,headers.get('Authorization'))
                if method=='POST':self.assertEqual({'email','password'},set(C.decode(body)))
        self.assertNotIn(CANARY,str(out));self.assertEqual(settings(),self.private)

    def test_invalid_order_or_scope_consumes_adapter_before_provider(self):
        for action in (lambda a:a.tmdb(S.frozen.PATHS[0],4),lambda a:a.database('SELECT 1'),lambda a:a.account(1,*L.METHODS[0])):
            a=R._Adapter(self.provider,43123,self.io.value())
            with self.assertRaises(R.Stopped):action(a)
            with self.assertRaises(R.Stopped):a.database(S.frozen.D.preflight.SQL)
        self.assertEqual(0,self.loads);self.assertEqual([],self.io.requests)

    def test_bool_sequence_and_timeout_and_foreign_path_reject(self):
        self.db()
        with self.assertRaises(R.Stopped):self.adapter.tmdb(S.frozen.PATHS[0],True)
        self.adapter=R._Adapter(self.provider,43123,self.io.value());self.before_accounts()
        with self.assertRaises(R.Stopped):self.adapter.account(True,*L.METHODS[0])
        self.adapter=R._Adapter(self.provider,43123,self.io.value());self.db()
        with self.assertRaises(R.Stopped):self.adapter.tmdb('https://elsewhere.invalid/',4)

    def test_missing_extra_openai_wrong_database_or_header_injection_settings(self):
        values=[]
        for key,val in (('OPENAI_API_KEY',CANARY),('SPRING_DATASOURCE_URL','jdbc:mysql://remote/myproject'),('APP_TMDB_READACCESSTOKEN','x\r\nY: z'),('JWT_SECRET','short')):
            value=settings();value[key]=val;values.append(value)
        value=settings();del value['JWT_SECRET'];values.append(value)
        for value in values:
            a=R._Adapter(lambda:value,43123,self.io.value())
            with self.assertRaises(R.Stopped):a.database(S.frozen.D.preflight.SQL)
        self.assertEqual([],self.io.processes)

    def test_bad_port_type_and_range(self):
        for p in (True,0,65536,'43123'):
            with self.assertRaises(R.Stopped):R._Adapter(self.provider,p,self.io.value())
        self.assertEqual(0,self.loads)

    def test_database_nonzero_stderr_and_output_overflow_are_sanitized(self):
        for build in (lambda:Process(b'',CANARY.encode(),1),lambda:Process(b'x'*(C.MAX_BYTES+1)),lambda:Process(b'',b'x'*(C.MAX_BYTES+1))):
            self.io.db_override=build;a=R._Adapter(self.provider,43123,self.io.value())
            with self.assertRaisesRegex(R.Stopped,'^V9_READ_ADAPTER_STOPPED_NO_RETRY$'):a.database(S.frozen.D.preflight.SQL)
            self.assertEqual({},a._private)

    def test_process_timeout_kills_without_retry(self):
        class Timeout(Process):
            def wait(self,timeout):raise subprocess.TimeoutExpired(CANARY,timeout)
            def poll(self):return None if not self.killed else -9
        p=Timeout(b'');self.io.db_override=lambda:p
        with self.assertRaisesRegex(R.Stopped,'^V9_READ_ADAPTER_STOPPED_NO_RETRY$'):self.db()
        self.assertTrue(p.killed);self.assertEqual(1,len(self.io.processes))

    def test_remote_redirect_content_type_status_and_size_fail_closed(self):
        for response in (lambda _:Response(302,b'{}'),lambda _:Response(200,b'{}','text/html'),
                         lambda _:Response(200,b'x'*(C.MAX_BYTES+1)),lambda _:Response(200,b'{"a":1,"a":2}')):
            a=R._Adapter(self.provider,43123,self.io.value());a.database(S.frozen.D.preflight.SQL);self.io.response=response
            with self.assertRaises(R.Stopped):a.tmdb(S.frozen.PATHS[0],4)
            self.assertTrue(self.io.connections[-1].closed)

    def test_elapsed_deadline_checked_and_connection_closed(self):
        self.db();ticks=iter((0,5));self.adapter._io=R.FixtureIO(self.io.connection,self.io.process,lambda:next(ticks),lambda:NOW)
        with self.assertRaises(R.Stopped):self.adapter.tmdb(S.frozen.PATHS[0],4)
        self.assertTrue(self.io.connections[-1].closed)

    def test_network_exception_never_exposes_message_or_retries(self):
        self.db();self.io.response=lambda _:(_ for _ in ()).throw(RuntimeError(CANARY))
        with self.assertRaisesRegex(R.Stopped,'^V9_READ_ADAPTER_STOPPED_NO_RETRY$'):self.adapter.tmdb(S.frozen.PATHS[0],4)
        count=len(self.io.requests)
        with self.assertRaises(R.Stopped):self.adapter.tmdb(S.frozen.PATHS[0],4)
        self.assertEqual(count,len(self.io.requests));self.assertEqual({},self.adapter._private)

    def test_jwt_valid_both_dedicated_users(self):
        for uid in (16,17):R._jwt(token(uid),settings()['JWT_SECRET'],settings()['INTEGRATION_V2_'+('OWNER' if uid==16 else 'OTHER')+'_EMAIL'],uid,NOW)

    def test_jwt_wrong_key_identity_bool_version_expiry_future_and_duration(self):
        for value in (token(uid=True),token(ver=True),token(ver=-1),token(sub=CANARY),token(exp=int(NOW.timestamp())),
                      token(iat=int(NOW.timestamp())+1),token(exp=int(NOW.timestamp())+3601),token(uid=17)):
            with self.assertRaises(Exception):R._jwt(value,settings()['JWT_SECRET'],settings()['INTEGRATION_V2_OWNER_EMAIL'],16,NOW)
        with self.assertRaises(Exception):R._jwt(token(),'wrong'*8,settings()['INTEGRATION_V2_OWNER_EMAIL'],16,NOW)

    def test_jwt_none_algorithm_padding_duplicate_and_malformed_reject(self):
        for value in ('x.y.z',token()+'.x',token().replace('.','=. ',1),'eyJhbGciOiJub25lIn0.e30.eA',False,None):
            with self.assertRaises(Exception):R._jwt(value,settings()['JWT_SECRET'],settings()['INTEGRATION_V2_OWNER_EMAIL'],16,NOW)

    def test_login_invalid_token_and_no_bearer_on_unauthenticated_request(self):
        self.before_accounts();self.adapter.account(1,*L.METHODS[0]);self.assertNotIn('Authorization',self.io.requests[-1][1][3])
        self.io.response=lambda _:Response(200,G.encode(dict(token=CANARY,email=settings()['INTEGRATION_V2_OWNER_EMAIL'],nickname='synthetic')))
        with self.assertRaises(R.Stopped):self.adapter.account(2,*L.METHODS[1])
        self.assertEqual({},self.adapter._tokens)

    def test_expired_token_blocks_authenticated_get_before_network(self):
        self.before_accounts()
        for i in (1,2):self.adapter.account(i,*L.METHODS[i-1])
        count=len(self.io.requests);self.adapter._io=R.FixtureIO(self.io.connection,self.io.process,time.monotonic,lambda:NOW+timedelta(hours=2))
        with self.assertRaises(R.Stopped):self.adapter.account(3,*L.METHODS[2])
        self.assertEqual(count,len(self.io.requests))

    def test_completion_and_close_never_reuse(self):
        self.complete()
        with self.assertRaises(R.Stopped):self.db()
        self.adapter.close();self.assertEqual({},self.adapter._private)

    def test_entrypoints_exact_disabled_before_io(self):
        with patch.object(R,'_run',side_effect=AssertionError):
            for flag in (False,None,0,1,'yes',[],{}):
                with self.assertRaises(R.Stopped):R.collect(None,None,None,None,None,None,enabled=flag)
                with self.assertRaises(R.Stopped):R.collect_fixture(None,None,None,None,None,None,None,None,enabled=flag)

    def test_fixture_cannot_implicitly_use_real_io(self):
        io=R.FixtureIO(R._connection,subprocess.Popen,time.monotonic,lambda:NOW)
        with self.assertRaises(R.Stopped):R.collect_fixture(None,None,None,None,None,self.provider,43123,io,enabled=True)
        self.assertEqual(0,self.loads)

    def test_cli_is_inert(self):
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,R.main())
        self.assertIn('DISABLED',out.getvalue());self.assertEqual(0,self.loads)


class IntegrationTests(unittest.TestCase):
    def test_original_collector_and_readiness_with_fake_low_level_io(self):
        a=authority();case=T.CollectorTests();case.a=a
        with patch.object(C.EvidenceAuthority,'verify',autospec=True):
            case.new();io=FakeIO();loads=[]
            def provider():
                self.assertTrue((case.root/L.ATTEMPT).is_file());self.assertTrue((case.root/C.FRESH/'local-initial/attempt.lock').is_file())
                loads.append(1);return settings()
            h=R.collect_fixture(case.root,case.ph,case.ah,case.kh,a,provider,43123,io.value(),enabled=True,clock=lambda:NOW)
            result=L.review_fixture(case.root,h,case.ph,case.ah,case.kh,a,enabled=True,clock=lambda:NOW)
            self.assertFalse(result['operationallyApproved']);self.assertEqual([1],loads)
            self.assertEqual(2,len(io.processes));self.assertEqual(9,len(io.requests))
            for p in case.root.rglob('*'):
                if p.is_file():self.assertNotIn(CANARY.encode(),p.read_bytes())


if __name__=='__main__':unittest.main()
