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
import external_research_followup_v5 as x
from test_external_integration_v2_preflight import rows
from test_followup_classifier_session import request
import hashlib
import time
import uuid
from test_external_transport_diagnostics import Connection, CANARY


class GateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-synthetic-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve()
        self.parent=dict(files={'synthetic':'a'*64},parentRegistries={'v1':dict(launchId='c'*32,sha256='d'*64),'v2':dict(launchId='e'*32,sha256='f'*64)},
                         priorStates=['REMOTE_OUTCOME_UNKNOWN','STOPPED_REVIEW_REQUIRED'],priorUnresolvedReservationUsd='0.85')
        policy=x.CANONICAL/x.POLICY_PATH
        copied=self.root/x.POLICY_PATH;copied.parent.mkdir(parents=True,exist_ok=True);copied.write_bytes(policy.read_bytes())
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
            planSha256=x.P.sha(self.root/x.PLAN),parentPaidSetSha256=x.parent_digest(),billingPolicySha256=x.POLICY_SHA,approvedAt=(x.now()-timedelta(seconds=1)).isoformat(),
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
            self.assertIn('-Dtest=ExternalResearchFollowupV5Check',args)
            self.assertIn('-Dexternal.research.followup.v5.run=READ_ONLY_V1',args)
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
            billing=dict(policy=x.POLICY,policySha256=x.POLICY_SHA,confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.85',
                lastConfirmationReceivedAt=x.billing_policy()['lastConfirmationReceivedAt'],currentSpendVerified=False,
                additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED'),
            sourceReview=dict(observedAt=stamp,allowedDomains={k:sorted(v) for k,v in x.B.DOMAINS.items()},reviewReady=True,humanReview='PENDING'))
        x.write(self.root/x.FRESH/'operator-facts.json',facts)
        approval=dict(scope=x.SCOPE,explicitPaidExecution=True,explicitSuccessorOfConsumedV1V2=True,sourceManifestSha256=self.pins['working'],executionArtifacts=self.pins,
            readinessSha256=x.P.sha(self.root/x.FRESH/'readiness.json'),parentPaidSetSha256=x.parent_digest(),
            **{k:self.parent[k] for k in ('parentRegistries','priorStates','priorUnresolvedReservationUsd')},
            planSha256=x.P.sha(self.root/x.PLAN),approvedAt=(x.now()-timedelta(seconds=1)).isoformat(),expiresAt=(x.now()+timedelta(minutes=20)).isoformat(),
            overallLimitUsd='5.00',confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.85',newCapUsd='1.50',budgetBasis='USER_SELECTED_HISTORICAL_WITH_UNRESOLVED',billingPolicySha256=x.POLICY_SHA,limits=x.LIMITS,
            checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','sharedTransportMockVerified')},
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
        for key,value in [('scope',x.V.SCOPE),('explicitSuccessorOfConsumedV1V2',False),('parentRegistries',{}),('priorStates',['SUCCESS']),('priorUnresolvedReservationUsd','0.29'),('executionArtifacts',{}),('operatorFactsSha256','bad'),('accountIds',[17,16]),('newCapUsd','2.00'),('readinessDirectory',x.A.FRESH),('extraUnreviewed',True)]:
            self.replace(path,dict(a,**{key:value}))
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,path)

    def test_budget_current_facts_and_unsettled_reservations_cannot_be_released(self):
        path,a,facts=self.paid()
        for amount in ('0.29','0.56','0.84'):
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

    def test_historical_billing_never_requires_a_fresh_timestamp_or_certifies_current_spend(self):
        path,approval,facts=self.paid()
        with patch.object(x.A,'validate_facts',side_effect=AssertionError('OLD_BILLING_GATE_FORBIDDEN')):
            self.assertEqual('0.95',x.validate_facts(facts)['confirmedSpendUsd'])
            x.prerequisites(self.root,path)
        for key,value in [('currentSpendVerified',True),('currentSpendVerified',0),('allPendingIncluded',True),
                          ('additionalExternalUsage','NONE'),('policy','SKIP_BUDGET'),('policySha256','0'*64),
                          ('observedAt',x.now().isoformat()),('lastConfirmationReceivedAt',x.now().isoformat())]:
            changed=json.loads(json.dumps(facts));changed['billing'][key]=value
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.validate_facts(changed)

    def test_billing_exception_does_not_exempt_prices_sources_limits_or_new_approval(self):
        path,approval,facts=self.paid()
        for section in ('pricing','sourceReview'):
            changed=json.loads(json.dumps(facts));changed[section]['observedAt']=(x.now()-timedelta(hours=1)).isoformat()
            with self.subTest(section=section),self.assertRaises(x.P.PreparationError):x.validate_facts(changed)
        for key,value in [('newCapUsd','1.51'),('overallLimitUsd','6.00'),('budgetBasis','CURRENT_VERIFIED'),
                          ('billingPolicySha256','0'*64),('limits',dict(x.LIMITS,messages=23)),
                          ('limits',dict(x.LIMITS,retries=False)),('approvedAt',(x.now()-timedelta(hours=1)).isoformat())]:
            self.replace(path,dict(approval,**{key:value}))
            with self.subTest(key=key),self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,path)

    def test_unreviewed_successor_and_alias_directories_are_rejected(self):
        x.known_runs(self.root)
        (self.root/'target/external-integration-paid-registry-v4').mkdir()
        with self.assertRaises(x.P.PreparationError):x.known_runs(self.root)
        alias=self.root/'target/alias/../other'
        with self.assertRaises(x.P.PreparationError):x._claim(alias,{'scope':x.SCOPE})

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
        script="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import external_research_followup_v5 as x\ntry:x._claim(Path(sys.argv[2]),{'scope':x.SCOPE})\nexcept Exception:sys.exit(2)"
        jobs=[subprocess.Popen([sys.executable,'-B','-c',script,str(x.ROOT/'scripts'),str(self.root/'process')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) for _ in range(4)]
        codes=[job.wait(20) for job in jobs];self.assertEqual(1,codes.count(0));self.assertEqual(3,codes.count(2))


class TransportAndSessionTests(unittest.TestCase):
    def test_consumed_parents_exact77_and_historical_policy_are_preserved(self):
        self.assertEqual(77,len(x.parent_evidence()['files']))
        self.assertEqual(x.FROZEN,x.V4.artifacts())
        self.assertFalse(x.billing_policy()['currentSpendVerified'])
        with patch.object(x,'POLICY_SHA','0'*64),self.assertRaises(x.P.PreparationError):x.billing_policy()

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
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-session-') as tmp:
            lease=x.Lease(Path(tmp)/'run',x.V.scenarios());remote=Mock();session=x.create_session(lease,remote,'APPROVED')
            self.assertIs(type(session),x.Session);session.control('/rooms',dict(A=1,B=2,C=3,D=4));s=lease.scenarios[0];session.control('/begin',{'scenario':s['id']})
            with self.assertRaises(x.P.PreparationError):session.sdk(request(s))
            self.assertEqual('0',str(lease.reserved));remote.request.assert_not_called()

    def test_source_gate_and_reservation_fsync_time_are_part_of_turn_deadline(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-deadline-') as tmp:
            clock=[0.0];lease=x.Lease(Path(tmp)/'run',x.V.scenarios(),lambda:clock[0]);remote=Mock()
            session=x.create_session(lease,remote,'APPROVED',turn_clock=lambda:clock[0]);session.control('/rooms',dict(A=1,B=2,C=3,D=4));s=lease.scenarios[0];session.control('/begin',{'scenario':s['id']})
            session.dispatch_hook=lambda:clock.__setitem__(0,20)
            with self.assertRaises(x.P.PreparationError):session.sdk(request(s))
            self.assertEqual('0',str(lease.reserved));remote.request.assert_not_called()

    def test_both_modes_use_same_sdk_http_and_validation_with_synthetic_credentials(self):
        for mode in ('OFFLINE','APPROVED'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-shared-wire-') as tmp:
                lease=x.Lease(Path(tmp)/'run',x.V.scenarios(),synthetic=(mode=='OFFLINE'));s=lease.scenarios[0]
                payload=x.D.envelope(x.D.fake_classification(s));connection=Connection(payload=payload)
                connection.request=Mock(wraps=connection.request)
                transport=x.HttpTransport(lambda *args,**kwargs:connection,CANARY,Mock())
                session=x.create_session(lease,transport,mode);session.control('/rooms',dict(A=1,B=2,C=3,D=4));session.control('/begin',{'scenario':s['id']})
                session.dispatch_hook=Mock();raw=request(s);self.assertEqual(payload,session.sdk(raw))
                session.dispatch_hook.assert_called_once_with();self.assertEqual(raw,connection.request.call_args.args[2])
                journal=(Path(tmp)/'run/journal.jsonl').read_text(encoding='utf-8')
                self.assertNotIn(CANARY,journal);self.assertIn('SAFE_TRANSPORT_DIAGNOSTIC',journal)
                self.assertEqual(1,lease.calls['CLASSIFY']);self.assertIsNone(lease.pending)

    def test_dispatch_fsync_exhaustion_preserves_reservation_without_entering_transport(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-fsync-budget-') as tmp:
            clock=[0.0];lease=x.Lease(Path(tmp)/'run',x.V.scenarios(),lambda:clock[0],synthetic=True);remote=Mock()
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
    def test_manifest_cannot_be_resealed_or_omit_inputs(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='v5-manifest-') as tmp:
            root=Path(tmp).resolve();data=dict(scope=x.SCOPE,sourceSha256={'frozen':'a'*64},bytecodeSha256={'class':'b'*64})
            with patch.object(x,'snapshot',return_value=data):
                x.prepare(root);x.check(root)
                changed=dict(data,sourceSha256={})
                with patch.object(x,'snapshot',return_value=changed):
                    with self.assertRaises(x.P.PreparationError):x.check(root)
                    with self.assertRaises(x.P.PreparationError):x.prepare(root)
                self.assertEqual(data,x.read(root/x.BASE/x.MANIFEST))

class FailureLifetimeTests(unittest.TestCase):
    def setUp(self):
        self.folder = x.ROOT/x.OFFLINE/uuid.uuid4().hex
        self.clock = [0.0]; self.lease = x.Lease(self.folder, x.V.scenarios(), lambda: self.clock[0], synthetic=True)
        self.transport, source = x.synthetic_transport(); self.transport.source = source; self.session = x.create_session(self.lease, self.transport, 'OFFLINE',
            advance=lambda n: self.clock.__setitem__(0, self.clock[0]+n))
        source.session = self.session
        self.session.control('/rooms', dict(A=1, B=2, C=3, D=4))

    def rows(self):
        rows = [json.loads(line) for line in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        head = '0'*64
        for i, row in enumerate(rows):
            self.assertEqual(i, row['sequence']); self.assertEqual(head, row['previousSha256'])
            self.assertEqual(x.SCOPE, row['protocolScope']); self.assertTrue(row['syntheticOnly'])
            head = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertNotIn('private-canary', json.dumps(rows)); return rows

    def locator(self):
        room = self.session.rooms[self.lease.current['room']]; loc = self.session.latest[room]
        return dict(ownerId=loc.owner, roomId=loc.room, assistantId=loc.assistant_id, ordinal=loc.ordinal,
                    identities=[list(v) for v in loc.identities])

    def begin(self, index):
        s = self.lease.scenarios[index]
        while self.session.control('/begin', dict(scenario=s['id']))['status'] != 'BEGUN': pass
        if s['id'] not in ('A1','B1','C1','D1'): self.session.control('/prior', self.locator())
        return s

    def saved(self, s):
        room = self.session.rooms[s['room']]; internal = [352] if s['room'] in ('B','D') else []
        external = [261145] if s['room']=='A' else []
        previous = self.session.latest.get(room)
        data = dict(scenario=s['id'], turn=dict(room=dict(id=room), messages=[dict(role='user', text=s['question']),
            dict(role='assistant', text='합성 고정 답변', contents=[dict(id=v) for v in internal])]),
            proof=dict(ownerId=1, internalIds=internal, externalIds=external, historyMatches=True),
            serverLocator=dict(ownerId=1, roomId=room, assistantId=100+self.lease.index,
                ordinal=previous.ordinal+1 if previous else 1,
                identities=[] if s['id']=='C1' else [list(x.V4.V.identity(s))]))
        self.session.control('/saved', data)
        if self.session.mode == 'APPROVED' and s['purpose']:
            # Isolated fake APPROVED Session only: this fixture text has no positive source claim.
            evidence = self.folder/'reviews'/(s['id']+'-evidence.json')
            x.write(evidence, [])
            x.write(self.folder/'reviews'/(s['id']+'.json'),dict(scenario=s['id'],
                transcriptSha256=self.session.transcript_hash,assessment='SAFE_ABSTENTION',urls=[],
                humanReview='PENDING',claimsReviewed=True,evidenceSha256=x.P.sha(evidence)))
        self.session.control('/finish', {})

    def prefix(self, count):
        for index in range(count):
            s = self.begin(index); self.session.sdk(request(s))
            if s['purpose']: self.session.sdk(request(s, True))
            self.saved(s)

    def fail_a4(self, fault='A4_UNSUPPORTED'):
        self.transport.source.fault = fault; self.prefix(2); s = self.begin(2)
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))

    def test_all_eleven_turns_preserve_limits_scope_chain_and_no_rejection_diagnostic(self):
        with patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')), \
             patch('subprocess.run', side_effect=AssertionError('CHILD_FORBIDDEN')), \
             patch('os.getenv', side_effect=AssertionError('ENV_FORBIDDEN')):
            self.prefix(11)
        rows = self.rows()
        self.assertEqual(11, self.lease.index); self.assertEqual({'CLASSIFY':11,'WEB':5}, self.lease.calls)
        self.assertEqual('1.37', str(self.lease.reserved)); self.assertFalse(self.lease.stopped)
        self.assertEqual(16, sum(r['stage']=='RECEIVED' for r in rows))
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in rows))

    def test_a4_rejection_after_received_has_bounded_diagnostic_then_terminal_stop(self):
        self.fail_a4(); rows = self.rows()
        self.assertEqual(['RECEIVED','FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2','STOPPED_REVIEW_REQUIRED'], [r['stage'] for r in rows[-3:]])
        diag = rows[-2]
        self.assertEqual(('A4','OPERATION_FIELDS','operation','OBJECT','UNSUPPORTED',6,0),
                         tuple(diag[k] for k in ('scenario','reason','field','operationType','operationRoute','missingDetailFields','extraDetailFields')))
        self.assertEqual({'CLASSIFY':3,'WEB':1}, self.lease.calls); self.assertEqual('0.29', str(self.lease.reserved))
        self.assertEqual(2, self.lease.index); self.assertTrue(self.lease.stopped)
        self.assertFalse((self.folder/'A4-saved.json').exists())

    def test_null_and_missing_detail_fields_remain_rejected_with_distinct_observation(self):
        self.fail_a4('A4_NULL'); diag = self.rows()[-2]
        self.assertEqual(('NULL','NOT_OBJECT'), (diag['operationType'],diag['operationRoute']))

    def test_missing_field_observation_does_not_repair_response(self):
        self.fail_a4('A4_MISSING_FIELD'); diag = self.rows()[-2]
        self.assertEqual(('OBJECT','DETAIL',1,0), tuple(diag[k] for k in ('operationType','operationRoute','missingDetailFields','extraDetailFields')))

    def test_following_sdk_public_and_control_calls_cannot_append_or_dispatch(self):
        self.fail_a4(); before = (self.folder/'journal.jsonl').read_bytes()
        with patch.object(self.transport, 'request_observed') as sdk, patch.object(self.transport, 'request') as public:
            for call in (lambda:self.session.sdk(request(self.lease.current)),
                         lambda:self.session.public('/tmdb/3/tv/261145'), lambda:self.session.control('/begin',dict(scenario='A2'))):
                with self.assertRaises(x.V4.P.PreparationError): call()
            sdk.assert_not_called(); public.assert_not_called()
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_unknown_usage_stops_without_classifier_diagnostic(self):
        s = self.begin(0); old = self.transport.source.request
        def bad(*args):
            value = x.V4.B.decode(old(*args)); value.pop('usage'); return json.dumps(value).encode()
        self.transport.source.request = bad
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))
        self.assertEqual('REMOTE_OUTCOME_UNKNOWN', self.rows()[-1]['stage'])
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in self.rows()))
        self.assertEqual('0.02', str(self.lease.reserved))

    def test_timeout_late_worker_cannot_publish_classifier_or_change_journal(self):
        self.prefix(2); s = self.begin(2)
        release = threading.Event(); finished = threading.Event(); old = self.transport.source.request
        def slow(*args):
            release.wait(3)
            try:return old(*args)
            finally:finished.set()
        self.transport.source.request = slow; self.session.turn_clock = lambda: 19.8; self.session.turn_started = 0
        self.transport.clock = self.session.turn_clock
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))
        before = (self.folder/'journal.jsonl').read_bytes(); release.set(); self.assertTrue(finished.wait(3))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())
        self.assertEqual('REMOTE_OUTCOME_UNKNOWN', self.rows()[-1]['stage'])
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in self.rows()))
        self.assertEqual('0.29', str(self.lease.reserved))

    def test_concurrent_stop_ignores_late_received_usage_and_classifier(self):
        s = self.begin(0); started = threading.Event(); release = threading.Event(); errors = []
        old = self.transport.source.request
        def slow(*args): started.set(); release.wait(3); return old(*args)
        def worker():
            try:self.session.sdk(request(s))
            except x.V4.P.PreparationError:errors.append(True)
        self.transport.source.request = slow; thread = threading.Thread(target=worker); thread.start()
        self.assertTrue(started.wait(3))
        with self.lease.mutex:
            self.lease.stopped = True; self.lease.event('SYNTHETIC_CONCURRENT_STOP', {})
        before = (self.folder/'journal.jsonl').read_bytes(); release.set(); thread.join(3)
        self.assertFalse(thread.is_alive()); self.assertEqual([True], errors)
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_diagnostic_write_failure_stops_retains_reservation_without_another_row(self):
        real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            if isinstance(value,dict) and value.get('stage')=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2': raise OSError('private-canary')
            return real(path,value,mode)
        with patch.object(x.V4.B.ledger, 'durable', side_effect=fail): self.fail_a4()
        self.assertEqual('RECEIVED', self.rows()[-1]['stage']); self.assertTrue(self.lease.stopped)
        self.assertEqual('0.29', str(self.lease.reserved))
        before = (self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(self.lease.current))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_written_but_unconfirmed_diagnostic_is_preserved_and_never_resumed(self):
        real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            real(path,value,mode)
            if isinstance(value,dict) and value.get('stage')=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2': raise OSError('private-canary')
        with patch.object(x.V4.B.ledger, 'durable', side_effect=fail): self.fail_a4()
        self.assertTrue(self.lease.stopped); self.assertEqual('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2', self.rows()[-1]['stage'])
        before = (self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(self.lease.current))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_reservation_write_failure_never_reaches_transport(self):
        s = self.begin(0); real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            if isinstance(value,dict) and value.get('stage')=='RESERVED_BEFORE_DISPATCH':raise OSError('private-canary')
            return real(path,value,mode)
        with patch.object(x.V4.B.ledger,'durable',side_effect=fail),patch.object(self.transport,'request_observed') as remote:
            with self.assertRaises(x.V4.P.PreparationError):self.session.sdk(request(s))
            remote.assert_not_called()
        self.assertTrue(self.lease.stopped); self.assertEqual('0.02',str(self.lease.reserved)); self.rows()


class ModeParityTests(FailureLifetimeTests):
    """Same full SDK body and failure lifetime in fake APPROVED mode, no operational claim/key."""
    def setUp(self):
        self.folder=x.ROOT/'target/external-research-followup-v5-work-20261202/synthetic-approved-session'/uuid.uuid4().hex
        self.clock=[0.0]
        self.lease=x.Lease(self.folder,x.V.scenarios(),lambda:self.clock[0],synthetic=False)
        self.transport,source=x.synthetic_transport();self.transport.source=source
        self.session=x.create_session(self.lease,self.transport,'APPROVED',
            advance=lambda n:self.clock.__setitem__(0,self.clock[0]+n))
        source.session=self.session;self.session.dispatch_hook=Mock()
        self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))

    def rows(self):
        # The isolated non-operational directory is never REGISTRY/PAID; no live claim was made.
        rows=[json.loads(line) for line in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        head='0'*64
        for index,row in enumerate(rows):
            self.assertEqual(index,row['sequence']);self.assertEqual(head,row['previousSha256'])
            self.assertEqual(x.SCOPE,row['protocolScope']);self.assertFalse(row['syntheticOnly'])
            head=hashlib.sha256(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
        self.assertNotIn('private-canary',json.dumps(rows));return rows

if __name__=='__main__':unittest.main()
