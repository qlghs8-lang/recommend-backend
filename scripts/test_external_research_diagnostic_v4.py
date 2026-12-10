"""V4 isolated gates/connection factories. No live paths, real credentials or external services."""
import contextlib
from datetime import timedelta
import io
import json
import shutil
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from unittest.mock import Mock, patch
import external_research_diagnostic_v4 as x
from test_external_integration_v2_preflight import rows
from test_external_integration_v2_bridge import request
from test_external_transport_diagnostics import Connection, CANARY


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-synthetic-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.parent=dict(files={'synthetic':'a'*64},parentRegistrySha256='c'*64,parentLaunchId='d'*32,
                         priorState='REMOTE_OUTCOME_UNKNOWN',priorUnresolvedReservationUsd='0.56')
        self.mocks={}
        for name,value in [('CANONICAL',self.root),('check',Mock()),('parent_evidence',Mock(return_value=self.parent))]:
            p=patch.object(x,name,value);p.start();self.addCleanup(p.stop);self.mocks[name]=value
        x.write(self.root/x.BASE/x.MANIFEST,{'syntheticOnly':True})
        self.pins=dict(working=x.P.sha(self.root/x.BASE/x.MANIFEST),eclipse='b'*64)
        p=patch.object(x,'artifacts',Mock(return_value=self.pins));p.start();self.addCleanup(p.stop)
        (self.root/x.PLAN).parent.mkdir(parents=True,exist_ok=True);(self.root/x.PLAN).write_text('synthetic plan',encoding='utf-8')
        fixture=self.root/x.D.preflight.prepared.review.FIXTURE;fixture.parent.mkdir(parents=True,exist_ok=True)
        fixture.write_bytes((x.ROOT/x.D.preflight.prepared.review.FIXTURE).read_bytes())
        self.readonly=dict(scope=x.READONLY,explicitReadOnly=True,sourceManifestSha256=self.pins['working'],executionArtifacts=self.pins,
            planSha256=x.P.sha(self.root/x.PLAN),parentPaidSetSha256=x.parent_digest(),approvedAt=(x.now()-timedelta(seconds=1)).isoformat(),
            expiresAt=(x.now()+timedelta(minutes=20)).isoformat(),maxTmdbGets=4,maxDatabaseBatches=2,maxAccountHttpRequests=5)
        self.readonly_path=self.root/'readonly.json';x.write(self.readonly_path,self.readonly)

    def collect(self,fail_at=None):
        database=Mock();database.run.return_value='\n'.join(json.dumps(v) for v in rows());count=[0]
        def remote(kind,path,body,timeout):
            count[0]+=1;i=count[0];self.assertEqual(('TMDB',x.PATHS[i-1],None,4),(kind,path,body,timeout))
            self.assertTrue((self.root/x.FRESH/f'tmdb/attempt-{i}.lock').is_file())
            if i==fail_at:raise RuntimeError(CANARY)
            if i==1:return json.dumps({'results':[dict(id=261145,media_type='tv',adult=False)]}).encode()
            tid=[0,0,261145,1154154,236956][i];tv=tid!=1154154
            return json.dumps(dict(id=tid,**{('name' if tv else 'title'):'어메이징 디지털 서커스' if tid==261145 else '대도시의 사랑법',
                ('first_air_date' if tv else 'release_date'):'2023-10-13' if tid==261145 else '2024-10-01' if tid==1154154 else '2024-10-21'})).encode()
        transport=Mock();transport.request.side_effect=remote
        def process(args,**kwargs):
            self.assertIn('-Dtest=ExternalResearchDiagnosticV4Check',args)
            self.assertIn('-Dexternal.research.diagnostic.v4.run=READ_ONLY_V1',args)
            self.assertNotIn('OPENAI_API_KEY',kwargs['env']);self.assertNotIn('APP_TMDB_READACCESSTOKEN',kwargs['env'])
            x.account_phase(self.root);out=self.root/x.FRESH
            for i,(method,path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
                x.write(out/f'account-attempt-{i}.lock',dict(sequence=i,method=method,path=path))
            x.write(out/'account-report.json',dict(status='ACCOUNT_AUTH_READINESS_PASS',observedAt=x.now().isoformat(),accountIds=[16,17],loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
            return types.SimpleNamespace(returncode=0)
        def private(root,readonly=False):
            self.assertTrue(readonly);self.assertTrue((root/x.FRESH/'run.lock').exists())
            return {k:'synthetic-only' for k in x.A.PRIVATE if k!='OPENAI_API_KEY'}
        with patch.object(x,'load_private',side_effect=private),patch.object(x.D.preflight,'LocalCatalog',return_value=database),patch.object(x.B,'RemoteTransport',return_value=transport):
            result=x.collect(self.root,self.readonly_path,process)
        return result,database,transport

    def paid(self):
        self.collect();stamp=x.now().isoformat()
        facts=dict(pricing=dict(model='gpt-6-luna',tier='Standard',regionalProcessing=False,extraPaidOptions=False,shortInputPerMillion='0.10',shortOutputPerMillion='0.50',longInputPerMillion='0.20',longOutputPerMillion='0.75',webSearchPerCall='0.01',contextWindow=1050000,sourceUrl='https://developers.openai.com/api/docs/pricing',observedAt=stamp),
            billing=dict(observedAt=stamp,confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.56',userConfirmed=True,allPendingIncluded=True),
            sourceReview=dict(observedAt=stamp,allowedDomains={k:sorted(v) for k,v in x.B.DOMAINS.items()},reviewReady=True,humanReview='PENDING'))
        x.write(self.root/x.FRESH/'operator-facts.json',facts)
        approval=dict(scope=x.SCOPE,explicitPaidExecution=True,explicitSuccessorOfConsumedV1=True,sourceManifestSha256=self.pins['working'],executionArtifacts=self.pins,
            readinessSha256=x.P.sha(self.root/x.FRESH/'readiness.json'),parentPaidSetSha256=x.parent_digest(),
            **{k:self.parent[k] for k in ('parentRegistrySha256','parentLaunchId','priorState','priorUnresolvedReservationUsd')},
            planSha256=x.P.sha(self.root/x.PLAN),approvedAt=(x.now()-timedelta(seconds=1)).isoformat(),expiresAt=(x.now()+timedelta(minutes=20)).isoformat(),
            overallLimitUsd='5.00',confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.56',newCapUsd='1.50',budgetReconciled=True,
            checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')},
            operatorFactsSha256=x.P.sha(self.root/x.FRESH/'operator-facts.json'),accountIds=[16,17],readinessDirectory=x.FRESH)
        p=self.root/'paid.json';x.write(p,approval);return p,approval,facts
    def replace(self,path,value):path.write_text(json.dumps(value),encoding='utf-8')

    def test_default_and_live_switch_never_read_or_claim_or_lookup(self):
        with patch.object(x,'read') as read,patch.object(x,'claim') as claim,patch.object(x,'load_private') as private,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,x.main([]));self.assertEqual(2,x.main(['--live']))
            read.assert_not_called();claim.assert_not_called();private.assert_not_called()

    def test_old_scope_rejected_before_private_database_or_claim(self):
        self.replace(self.readonly_path,dict(self.readonly,scope=x.V.SCOPE))
        with patch.object(x,'load_private') as private,patch.object(x.D.preflight,'LocalCatalog') as db,self.assertRaises(x.P.PreparationError):self.collect()
        private.assert_not_called();db.assert_not_called();self.assertFalse((self.root/x.FRESH).exists())

    def test_readonly_exact_counts_receipts_accounts_and_no_paid_claim(self):
        result,db,transport=self.collect();self.assertEqual(4,result['tmdbGets']);self.assertEqual(2,db.run.call_count);self.assertEqual(4,transport.request.call_count)
        report,ids=x.validate_readiness(self.root);self.assertEqual([16,17],ids);self.assertEqual(13,len(report['receiptSha256']))
        self.assertFalse((self.root/x.REGISTRY).exists());self.assertFalse((self.root/x.PAID).exists())
        with self.assertRaises(x.P.PreparationError):self.collect()

    def test_readonly_failure_consumes_slot_without_retry_or_error_text(self):
        with self.assertRaises(x.P.PreparationError) as caught:self.collect(2)
        self.assertNotIn(CANARY,str(caught.exception));out=self.root/x.FRESH
        self.assertEqual(2,len(list((out/'tmdb').glob('*.lock'))));self.assertTrue((out/'stopped.json').exists())
        with self.assertRaises(x.P.PreparationError):self.collect()

    def test_even_empty_partial_directories_consume_readonly_and_successor_slots(self):
        (self.root/x.FRESH).mkdir(parents=True)
        with patch.object(x,'load_private') as private,self.assertRaises(x.P.PreparationError):x.collect(self.root,self.readonly_path)
        private.assert_not_called()
        directory=self.root/'partial-successor';directory.mkdir()
        with self.assertRaises(x.P.PreparationError):x._claim(directory,{'scope':x.SCOPE})
        self.assertEqual([],list(directory.iterdir()))

    def test_freshness_limits_and_artifact_parent_plan_bindings(self):
        x.validate_readonly(self.root,self.readonly)
        for key,value in [('scope',x.A.READONLY),('maxTmdbGets',True),('maxAccountHttpRequests',6),('executionArtifacts',{}),('parentPaidSetSha256','bad'),('planSha256','bad'),('approvedAt',(x.now()-timedelta(hours=1)).isoformat())]:
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.validate_readonly_document(self.root,dict(self.readonly,**{key:value}))

    def test_readiness_receipt_tamper_and_stop_are_not_refreshed(self):
        self.collect();out=self.root/x.FRESH;p=out/'account-attempt-1.lock';old=p.read_bytes();self.replace(p,dict(sequence=1,method='POST',path=CANARY))
        with self.assertRaises(x.P.PreparationError):x.validate_readiness(self.root)
        p.write_bytes(old);x.write(out/'stopped.json',{'status':'STOPPED'})
        with self.assertRaises(x.P.PreparationError):x.validate_readiness(self.root)

    def test_paid_contract_allows_one_new_fixed_successor_and_rejects_old_or_changed_approval(self):
        path,a,facts=self.paid();self.assertEqual([16,17],x.prerequisites(self.root,path)[1])
        for key,value in [('scope',x.V.SCOPE),('explicitSuccessorOfConsumedV1',False),('parentRegistrySha256','bad'),('parentLaunchId','bad'),('priorState','SUCCESS'),('priorUnresolvedReservationUsd','0.29'),('executionArtifacts',{}),('operatorFactsSha256','bad'),('accountIds',[17,16]),('newCapUsd','2.00'),('readinessDirectory',x.A.FRESH),('extraUnreviewed',True)]:
            self.replace(path,dict(a,**{key:value}))
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,path)

    def test_budget_current_facts_and_unsettled_reservations_cannot_be_released(self):
        path,a,facts=self.paid()
        for amount in ('0.29','0.55'):
            changed=json.loads(json.dumps(facts));changed['billing']['unresolvedReservationsUsd']=amount
            with self.assertRaises(x.P.PreparationError):x.validate_facts(changed)
        changed=json.loads(json.dumps(facts));changed['billing']['confirmedSpendUsd']='3.00'
        self.replace(self.root/x.FRESH/'operator-facts.json',changed)
        self.replace(path,dict(a,confirmedSpendUsd='3.00',operatorFactsSha256=x.P.sha(self.root/x.FRESH/'operator-facts.json')))
        with self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,path)

    def test_malformed_billing_is_rejected_without_echo_or_raw_decimal_error(self):
        _,_,facts=self.paid()
        for value in (CANARY,True,None,'NaN','-1','1e9'):
            changed=json.loads(json.dumps(facts));changed['billing']['confirmedSpendUsd']=value
            with self.assertRaises(x.P.PreparationError) as caught:x.validate_facts(changed)
            self.assertNotIn(CANARY,str(caught.exception))

    def test_claim_precedes_private_lookup_and_is_permanent_with_owner_binding(self):
        path,a,_=self.paid()
        with patch.object(x,'load_private') as private:
            lease,binding,ids=x.claim(self.root,path);private.assert_not_called()
        self.assertEqual(x.SCOPE,x.read(self.root/x.REGISTRY/'successor.lock')['scope']);self.assertEqual([16,17],ids)
        x.prerequisites(self.root,path,binding)
        with self.assertRaises(x.P.PreparationError):x.claim(self.root,path)
        self.replace(self.root/x.PAID/'activation-binding.json',dict(owner='forged',launchId=binding['launchId'],accountIds=ids,approvalSha256=x.digest(a)))
        with self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,path,binding)

    def test_partial_registry_write_and_key_failure_do_not_free_slot(self):
        path,_,_=self.paid()
        with patch('os.fsync',side_effect=OSError(CANARY)),self.assertRaises(x.P.PreparationError):x.claim(self.root,path)
        self.assertTrue((self.root/x.REGISTRY/'successor.lock').exists())
        with self.assertRaises(x.P.PreparationError):x.claim(self.root,path)

    def test_private_failure_after_claim_keeps_reservation_slot_and_no_provider(self):
        path,_,_=self.paid();lease,binding,ids=x.claim(self.root,path)
        with patch.object(x,'load_private',side_effect=RuntimeError(CANARY)),patch.object(x,'tls_factory') as wire,self.assertRaises(x.P.PreparationError):x.launch(self.root,lease,ids,path,binding)
        wire.assert_not_called();self.assertTrue(lease.stopped);self.assertEqual('0',str(lease.reserved))
        with self.assertRaises(x.P.PreparationError):x.claim(self.root,path)

    def test_invalid_approved_cli_rejects_before_private_load(self):
        old=self.root/'old.json';x.write(old,dict(scope=x.V.SCOPE))
        with patch.object(x,'load_private') as private,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(2,x.main(['--approved-entry',str(old)]));private.assert_not_called()

    def test_eclipse_and_alias_roots_reject(self):
        with self.assertRaises(x.P.PreparationError):x.canonical(x.ECLIPSE)
        with self.assertRaises(x.P.PreparationError):x.fixed(self.root,Path('target')/'..'/'escape')

    def test_thread_and_process_races_allow_only_one_slot(self):
        folder=self.root/'thread';results=[]
        def claim():
            try:x._claim(folder,dict(scope=x.SCOPE));results.append(True)
            except x.P.PreparationError:results.append(False)
        workers=[threading.Thread(target=claim) for _ in range(8)]
        for worker in workers:worker.start()
        for worker in workers:worker.join()
        self.assertEqual(1,sum(results))
        script="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import external_research_diagnostic_v4 as x\ntry:x._claim(Path(sys.argv[2]),{'scope':x.SCOPE})\nexcept Exception:sys.exit(2)"
        jobs=[subprocess.Popen([sys.executable,'-B','-c',script,str(x.ROOT/'scripts'),str(self.root/'process')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for _ in range(4)]
        codes=[job.wait(20) for job in jobs];self.assertEqual(1,codes.count(0));self.assertEqual(3,codes.count(2))


class TransportAndSessionTests(unittest.TestCase):
    def test_unapproved_trial_preparations_are_preserved_and_not_reused(self):
        pins=x.trial_preparations();self.assertEqual(dict(zip(('working','eclipse'),x.TRIAL_ANCHORS)),pins)
        self.assertEqual('prepared-v2.json',x.MANIFEST)
        with patch.object(x,'TRIAL_ANCHORS',('0'*64,'0'*64)),self.assertRaises(x.P.PreparationError):x.trial_preparations()

    def test_fixed_tls_factory_uses_default_verification_and_no_custom_context(self):
        with patch.object(x.http.client,'HTTPSConnection') as connection:
            x.tls_factory('api.openai.com',2);connection.assert_called_once_with('api.openai.com',port=443,timeout=2)
            with self.assertRaises(x.P.PreparationError):x.tls_factory('attacker.invalid',2)

    def http(self,conn,clock=lambda:0):
        factory=Mock(return_value=conn);transport=x.HttpTransport(factory,CANARY,Mock(),clock);probe=x.X.Probe(15,clock)
        try:body=transport.request_observed('SDK','/v1/responses',b'{}',15,probe);report=probe.seal()
        except Exception as error:body=None;report=probe.seal(error)
        self.assertNotIn(CANARY,json.dumps(report));return body,report,factory

    def test_bearer_only_sent_to_fixed_sdk_endpoint_and_bytes_are_unchanged(self):
        conn=Connection(payload=b'{"ok":true}');original=conn.request;conn.request=Mock(side_effect=original)
        body,report,factory=self.http(conn)
        self.assertEqual(b'{"ok":true}',body);self.assertEqual('NONE',report['error']);self.assertTrue(conn.closed)
        factory.assert_called_once_with('api.openai.com',timeout=15)
        self.assertEqual(('POST','/v1/responses',b'{}'),conn.request.call_args.args[:3])
        self.assertEqual('Bearer '+CANARY,conn.request.call_args.args[3]['Authorization'])

    def test_http_auth_redirect_rate_server_failures_and_tls_have_no_retry(self):
        for status in (301,401,403,429,500,503):
            conn=Connection(status=status);_,report,factory=self.http(conn)
            self.assertEqual(('HTTP_STATUS',status,'HEADERS'),tuple(report[k] for k in ('error','httpStatus','phase')))
            self.assertEqual(0,conn.reads);self.assertEqual(1,factory.call_count)
        _,report,_=self.http(Connection(fail=('CONNECT',ssl.SSLCertVerificationError(CANARY))))
        self.assertEqual(('TLS','CONNECT'),tuple(report[k] for k in ('error','phase')))

    def test_connect_request_headers_and_body_timeouts(self):
        for phase in ('CONNECT','REQUEST','HEADERS','BODY'):
            _,report,_=self.http(Connection(fail=(phase,TimeoutError(CANARY))))
            self.assertEqual(('TIMEOUT',phase),tuple(report[k] for k in ('error','phase')))

    def test_content_type_size_and_whole_deadline_remain_bounded(self):
        _,report,_=self.http(Connection(content_type=CANARY));self.assertEqual('CONTENT_TYPE',report['error'])
        _,report,_=self.http(Connection(payload=b'x'*(4*1024*1024+1)));self.assertEqual('BODY_LIMIT',report['error'])
        clock=[0.0]
        class Delayed(Connection):
            def getresponse(self):clock[0]=14;return self
            def read1(self,n):clock[0]+=2;return b'x'
        _,report,_=self.http(Delayed(),lambda:clock[0]);self.assertEqual('DEADLINE',report['error'])

    def test_no_alternative_path_method_or_header_injection_reaches_factory(self):
        factory=Mock();transport=x.HttpTransport(factory,CANARY,Mock())
        for kind,path in (('SDK','/v1/chat/completions'),('SDK','https://evil.invalid'),('OTHER','/v1/responses')):
            with self.assertRaises(x.P.PreparationError):transport.request_observed(kind,path,b'{}',1,x.X.Probe(1))
        factory.assert_not_called()
        with self.assertRaises(x.P.PreparationError):x.HttpTransport(factory,'key\r\nInjected: true',Mock())

    def test_backwards_nonfinite_and_expired_clock_cannot_allow_io(self):
        for start,current,end in ((0,-1,20),(0,float('nan'),20),(0,float('inf'),20),(0,20,20),(0,1,21),(True,1,20)):
            with self.assertRaises(x.X.SafeFailure):x.seconds_left(lambda:current,start,end)

    def test_same_session_class_and_body_for_offline_and_approved_without_gate_never_sends(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-session-') as tmp:
            lease=x.Lease(Path(tmp),x.V.scenarios());remote=Mock();session=x.create_session(lease,remote,'APPROVED')
            self.assertIs(type(session),x.Session);session.control('/rooms',dict(A=1,B=2,C=3,D=4));s=lease.scenarios[0];session.control('/begin',{'scenario':s['id']})
            with self.assertRaises(x.P.PreparationError):session.sdk(request(s))
            self.assertEqual('0',str(lease.reserved));remote.request.assert_not_called()

    def test_source_gate_and_reservation_fsync_time_are_part_of_turn_deadline(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-deadline-') as tmp:
            clock=[0.0];lease=x.Lease(Path(tmp),x.V.scenarios(),lambda:clock[0]);remote=Mock()
            session=x.create_session(lease,remote,'APPROVED',turn_clock=lambda:clock[0]);session.control('/rooms',dict(A=1,B=2,C=3,D=4));s=lease.scenarios[0];session.control('/begin',{'scenario':s['id']})
            session.dispatch_hook=lambda:clock.__setitem__(0,20)
            with self.assertRaises(x.P.PreparationError):session.sdk(request(s))
            self.assertEqual('0',str(lease.reserved));remote.request.assert_not_called()

    def test_both_modes_use_same_sdk_http_and_validation_with_synthetic_credentials(self):
        for mode in ('OFFLINE','APPROVED'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-shared-wire-') as tmp:
                lease=x.Lease(Path(tmp),x.V.scenarios());s=lease.scenarios[0]
                payload=x.D.envelope(x.D.fake_classification(s));connection=Connection(payload=payload)
                connection.request=Mock(wraps=connection.request)
                transport=x.HttpTransport(lambda *args,**kwargs:connection,CANARY,Mock())
                session=x.create_session(lease,transport,mode);session.control('/rooms',dict(A=1,B=2,C=3,D=4));session.control('/begin',{'scenario':s['id']})
                session.dispatch_hook=Mock();raw=request(s);self.assertEqual(payload,session.sdk(raw))
                session.dispatch_hook.assert_called_once_with();self.assertEqual(raw,connection.request.call_args.args[2])
                journal=(Path(tmp)/'journal.jsonl').read_text(encoding='utf-8')
                self.assertNotIn(CANARY,journal);self.assertIn('SAFE_TRANSPORT_DIAGNOSTIC',journal)
                self.assertEqual(1,lease.calls['CLASSIFY']);self.assertIsNone(lease.pending)

    def test_dispatch_fsync_exhaustion_preserves_reservation_without_entering_transport(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-fsync-budget-') as tmp:
            clock=[0.0];lease=x.Lease(Path(tmp),x.V.scenarios(),lambda:clock[0]);remote=Mock()
            session=x.create_session(lease,remote,'OFFLINE',turn_clock=lambda:clock[0]);session.control('/rooms',dict(A=1,B=2,C=3,D=4))
            s=lease.scenarios[0];session.control('/begin',{'scenario':s['id']});original=lease.event
            def event(stage,values):
                original(stage,values)
                if stage=='DISPATCHED':clock[0]=20
            lease.event=event
            with self.assertRaises(x.P.PreparationError):session.sdk(request(s))
            self.assertEqual('0.02',str(lease.reserved));self.assertTrue(lease.stopped)
            remote.request.assert_not_called();remote.request_observed.assert_not_called()

    def test_child_environment_has_no_provider_keys_or_jvm_injection(self):
        fake=types.SimpleNamespace(port=12345,secret='a'*64)
        with patch.dict(x.os.environ,{'OPENAI_API_KEY':CANARY,'APP_TMDB_READACCESSTOKEN':CANARY,'JAVA_TOOL_OPTIONS':CANARY},clear=True):
            child=x.child_environment(fake,{'JWT_SECRET':'synthetic-jwt','OPENAI_API_KEY':CANARY})
            self.assertNotIn('OPENAI_API_KEY',child);self.assertNotIn('APP_TMDB_READACCESSTOKEN',child);self.assertNotIn('JAVA_TOOL_OPTIONS',child)
            self.assertEqual('synthetic-jwt',child['JWT_SECRET']);self.assertEqual('http://127.0.0.1:12345',child['INTEGRATION_V2_BRIDGE'])


class ManifestTests(unittest.TestCase):
    def test_exact_pin_sets_prevent_omission_and_repin_of_frozen_inputs(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v4-manifest-') as tmp:
            root=(Path(tmp)/'working').resolve();root.mkdir();eclipse=Path(tmp)/'eclipse'
            def put(rel,value):
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(value);return x.P.sha(p)
            sources={'frozen.py':put('frozen.py',b'frozen')};classes={'target/classes/Frozen.class':put('target/classes/Frozen.class',b'frozen')}
            history={'target/old.json':put('target/old.json',b'{}')}
            inherited=dict(sourceSha256=sources,bytecodeSha256=classes,historicalManifestSha256=history)
            x.write(root/x.A.BASE/'prepared-v1.json',inherited)
            diagnostic=dict(activationManifestSha256=x.P.sha(root/x.A.BASE/'prepared-v1.json'),sourceSha256={'diagnostic.py':put('diagnostic.py',b'diagnostic')},bytecodeSha256={})
            x.write(root/x.X.BASE/'prepared-v1.json',diagnostic)
            sources=dict(sources,**diagnostic['sourceSha256']);sources.update({r:put(r,b'synthetic') for r in x.FILES})
            for name in ('ExternalResearchDiagnosticV4Check','ExternalResearchDiagnosticV4Test'):
                r='target/test-classes/com/example/recommend/chat/config/'+name+'.class';classes[r]=put(r,b'synthetic')
            for base in (x.A.BASE,x.X.BASE):history[base+'/prepared-v1.json']=x.P.sha(root/base/'prepared-v1.json')
            data=dict(scope=x.SCOPE,scenarioOrder=list(x.V.ORDER),liveReady=False,paidExecutionApproved=False,sourceSha256=sources,bytecodeSha256=classes,historicalManifestSha256=history,historicalManifestRoots={rel:x.history_kind(rel) for rel in history},preparationRevision=2,unapprovedTrialPreparationSha256={'working':'a'*64,'eclipse':'b'*64},parentEvidence={'syntheticOnly':True})
            path=root/x.BASE/x.MANIFEST;x.write(path,data)
            shutil.copytree(root,eclipse)
            with patch.object(x,'CANONICAL',root),patch.object(x,'ECLIPSE',eclipse),patch.object(x,'ANCHORS',(x.P.sha(root/x.X.BASE/'prepared-v1.json'),x.P.sha(eclipse/x.X.BASE/'prepared-v1.json'))),patch.object(x,'parent_evidence',return_value={'syntheticOnly':True}),patch.object(x,'trial_preparations',return_value={'working':'a'*64,'eclipse':'b'*64}):
                x.check(root);x.check(eclipse)
                (eclipse/'target/old.json').unlink();x.check(eclipse)
                (root/'target/old.json').write_bytes(b'changed')
                with self.assertRaises(x.P.PreparationError):x.check(eclipse)
                (root/'target/old.json').write_bytes(b'{}')
                for section,key in [('sourceSha256',x.FILES[0]),('bytecodeSha256',next(iter(classes))),('historicalManifestSha256','target/old.json')]:
                    changed=json.loads(json.dumps(data));changed[section].pop(key);path.write_text(json.dumps(changed),encoding='utf-8')
                    with self.subTest(section=section),self.assertRaises(x.P.PreparationError):x.check(root)
                path.write_text(json.dumps(data),encoding='utf-8');(root/'frozen.py').write_bytes(b'changed')
                with self.assertRaises(x.P.PreparationError):x.check(root)


if __name__=='__main__':unittest.main()
