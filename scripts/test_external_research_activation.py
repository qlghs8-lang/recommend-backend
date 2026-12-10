"""Synthetic-only activation gate/receipt tests. Canonical paid paths are never touched."""
import contextlib
from datetime import timedelta
import io
import json
from pathlib import Path
import tempfile
import types
import sys
import unittest
from unittest.mock import Mock, patch
import external_research_activation as x
from test_external_integration_v2_preflight import rows


class ActivationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=x.ROOT/'target',prefix='activation-synthetic-')
        self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name).resolve()
        self.parent = {f'synthetic-{i}':'a'*64 for i in range(13)}
        for owner,name,value in ((x.R,'CANONICAL',self.root),(x,'check',Mock()),
                                 (x.R,'historical_inputs',Mock(return_value=({},None,self.parent,{})))):
            p = patch.object(owner,name,value); p.start(); self.addCleanup(p.stop)
        x.write(self.root/x.BASE/'prepared-v1.json', {'syntheticOnly':True})
        plan = self.root/x.V.PLAN; plan.parent.mkdir(parents=True,exist_ok=True); plan.write_text('synthetic review only',encoding='utf-8')
        fixture = self.root/x.D.preflight.prepared.review.FIXTURE; fixture.parent.mkdir(parents=True,exist_ok=True)
        fixture.write_bytes((x.ROOT/x.D.preflight.prepared.review.FIXTURE).read_bytes())
        self.approval = dict(scope=x.READONLY,explicitReadOnly=True,
                             sourceManifestSha256=x.P.sha(self.root/x.BASE/'prepared-v1.json'),
                             planSha256=x.P.sha(plan),parentPaidSetSha256=x.V.parent_digest(self.parent),
                             approvedAt=(x.now()-timedelta(seconds=2)).isoformat(),expiresAt=(x.now()+timedelta(minutes=20)).isoformat(),
                             maxTmdbGets=4,maxDatabaseBatches=2,maxAccountHttpRequests=5)
        self.approval_path = self.root/'read-only-approval.json'; x.write(self.approval_path,self.approval)

    def collect(self, fail_at=None):
        database = Mock(); database.run.return_value='\n'.join(json.dumps(v) for v in rows())
        count = [0]
        def request(kind,path,body,timeout):
            count[0]+=1; self.assertEqual('TMDB',kind); self.assertEqual(x.PATHS[count[0]-1],path)
            self.assertIsNone(body); self.assertEqual(4,timeout)
            receipt = self.root/x.FRESH/f'tmdb/attempt-{count[0]}.lock'
            self.assertTrue(receipt.is_file())
            if count[0] == fail_at: raise RuntimeError('private-canary')
            if count[0] == 1: return json.dumps({'results':[{'id':261145,'media_type':'tv','adult':False}]}).encode()
            tid = [0,0,261145,1154154,236956][count[0]]
            tv = tid != 1154154
            return json.dumps(dict(id=tid,**{('name' if tv else 'title'):'어메이징 디지털 서커스' if tid==261145 else '대도시의 사랑법',
                                             ('first_air_date' if tv else 'release_date'):'2023-10-13' if tid==261145 else '2024-10-01' if tid==1154154 else '2024-10-21'})).encode()
        transport = Mock(); transport.request.side_effect=request
        def process(args,**kwargs):
            self.assertIn('-Dexternal.research.activation.run=READ_ONLY_V1',args)
            self.assertNotIn('OPENAI_API_KEY',kwargs['env']); self.assertNotIn('APP_TMDB_READACCESSTOKEN',kwargs['env'])
            x.account_phase(self.root)
            folder = self.root/x.FRESH
            for i,(method,path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
                x.write(folder/f'account-attempt-{i}.lock',dict(sequence=i,method=method,path=path))
            x.write(folder/'account-report.json',dict(status='ACCOUNT_AUTH_READINESS_PASS',observedAt=x.now().isoformat(),accountIds=[16,17],loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
            return types.SimpleNamespace(returncode=0)
        def load_private(root,readonly=False):
            self.assertTrue(readonly);self.assertTrue((root/x.FRESH/'run.lock').exists())
            return {k:'synthetic-only' for k in x.PRIVATE if k!='OPENAI_API_KEY'}
        with patch.object(x,'load_private',side_effect=load_private),patch.object(x.D.preflight,'LocalCatalog',return_value=database),patch.object(x.B,'RemoteTransport',return_value=transport),patch.dict(x.os.environ,{},clear=True):
            result=x.collect(self.root,self.approval_path,process)
        return result,database,transport

    def facts(self):
        stamp=x.now().isoformat()
        return dict(pricing=dict(model='gpt-6-luna',tier='Standard',regionalProcessing=False,extraPaidOptions=False,
                                 shortInputPerMillion='0.10',shortOutputPerMillion='0.50',longInputPerMillion='0.20',longOutputPerMillion='0.75',
                                 webSearchPerCall='0.01',contextWindow=1050000,sourceUrl='https://developers.openai.com/api/docs/pricing',observedAt=stamp),
                    billing=dict(observedAt=stamp,confirmedSpendUsd='0.94',unresolvedReservationsUsd='0.29',userConfirmed=True,allPendingIncluded=True),
                    sourceReview=dict(observedAt=stamp,allowedDomains={k:sorted(v) for k,v in x.B.DOMAINS.items()},reviewReady=True,humanReview='PENDING'))

    def paid(self):
        self.collect(); facts=self.facts(); x.write(self.root/x.FRESH/'operator-facts.json',facts)
        approval=dict(scope=x.SCOPE,explicitPaidExecution=True,sourceManifestSha256=x.P.sha(self.root/x.BASE/'prepared-v1.json'),
                      readinessSha256=x.P.sha(self.root/x.FRESH/'readiness.json'),parentPaidSetSha256=x.V.parent_digest(self.parent),planSha256=x.P.sha(self.root/x.V.PLAN),
                      priorUnresolvedReservationUsd='0.29',approvedAt=(x.now()-timedelta(seconds=1)).isoformat(),expiresAt=(x.now()+timedelta(minutes=20)).isoformat(),
                      overallLimitUsd='5.00',confirmedSpendUsd='0.94',unresolvedReservationsUsd='0.29',newCapUsd='1.50',budgetReconciled=True,
                      checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')},
                      activationScope=x.ACTIVATION,accountIds=[16,17],operatorFactsSha256=x.P.sha(self.root/x.FRESH/'operator-facts.json'),readinessDirectory=x.FRESH)
        p=self.root/'paid-approval.json'; x.write(p,approval); return p,approval

    def rewrite(self,path,value): path.write_text(json.dumps(value),encoding='utf-8')

    def test_default_and_implicit_live_do_not_read_files_env_or_claim(self):
        with patch.object(x,'read') as read,patch.object(x,'claim') as claim,patch.object(x.os,'getenv',side_effect=AssertionError('key lookup')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,x.main([])); self.assertEqual(2,x.main(['--live']))
            read.assert_not_called(); claim.assert_not_called()

    def test_readonly_exact_new_scope_bindings_counts_and_expiry(self):
        x.validate_readonly(self.root,self.approval)
        for k,v in (('scope',x.SCOPE),('explicitReadOnly',False),('maxTmdbGets',6),('maxDatabaseBatches',3),('maxAccountHttpRequests',6),('planSha256','wrong'),('parentPaidSetSha256','wrong'),('approvedAt',(x.now()-timedelta(hours=1)).isoformat())):
            with self.subTest(field=k),self.assertRaises(x.P.PreparationError):x.validate_readonly(self.root,dict(self.approval,**{k:v}))

    def test_readonly_rejected_before_database_transport_or_key_lookup(self):
        self.rewrite(self.approval_path,dict(self.approval,scope='OLD_SCOPE'))
        with patch.object(x.D.preflight,'LocalCatalog') as db,patch.object(x.B,'RemoteTransport') as remote,patch.dict(x.os.environ,{},clear=True):
            with self.assertRaises(x.P.PreparationError):x.collect(self.root,self.approval_path)
            db.assert_not_called();remote.assert_not_called()
        self.assertFalse((self.root/x.FRESH).exists())

    def test_readonly_success_exact_four_gets_two_batches_five_account_http_and_no_paid_claim(self):
        result,db,transport=self.collect(); self.assertEqual(4,result['tmdbGets']);self.assertEqual(2,db.run.call_count);self.assertEqual(4,transport.request.call_count)
        report,ids=x.validate_readiness(self.root);self.assertEqual([16,17],ids);self.assertEqual(0,report['openAiCalls'])
        self.assertFalse((self.root/x.V.REGISTRY).exists());self.assertFalse((self.root/x.V.PAID).exists())
        with self.assertRaises(OSError):self.collect()

    def test_readonly_failure_keeps_attempt_and_stops_without_retry_or_private_error(self):
        with self.assertRaises(x.P.PreparationError) as caught:self.collect(fail_at=2)
        self.assertNotIn('private-canary',str(caught.exception));folder=self.root/x.FRESH
        self.assertTrue((folder/'stopped.json').exists());self.assertEqual(2,len(list((folder/'tmdb').glob('attempt-*.lock'))))
        self.assertFalse((folder/'local-final/report.json').exists())
        with self.assertRaises(OSError):self.collect()

    def test_public_sql_is_fixed_readonly_and_has_no_user_or_conversation_select(self):
        self.assertIn('READ ONLY',x.D.preflight.SQL);self.assertIn('ROLLBACK',x.D.preflight.SQL)
        self.assertNotRegex(x.D.preflight.SQL,r'(?i)\b(INSERT|UPDATE|DELETE|ALTER|DROP|CREATE)\b')
        self.assertNotRegex(x.D.preflight.SQL,r'(?i)FROM\s+(users|chat_messages|chat_rooms)\b')

    def test_changed_evidence_receipts_or_stopped_state_are_rejected(self):
        self.collect();folder=self.root/x.FRESH
        p=folder/'tmdb/attempt-1.lock';old=p.read_bytes();self.rewrite(p,dict(sequence=1,kind='OTHER',reservedAt=x.now().isoformat()))
        with self.assertRaises(x.P.PreparationError):x.validate_readiness(self.root)
        p.write_bytes(old);x.write(folder/'stopped.json',dict(status='STOPPED'))
        with self.assertRaises(x.P.PreparationError):x.validate_readiness(self.root)

    def test_stale_and_future_timestamps_never_refresh_automatically(self):
        for t in (x.now()-timedelta(minutes=31),x.now()+timedelta(seconds=1)):
            with self.assertRaises(x.P.PreparationError):x.stamp(t.isoformat())
        self.collect()
        with self.assertRaises(x.P.PreparationError):x.validate_readiness(self.root,x.now()+timedelta(minutes=31))

    def test_pricing_domains_human_review_and_current_billing_are_required(self):
        facts=self.facts();x.validate_facts(facts)
        for group,key,value in (('pricing','tier','Fast'),('pricing','contextWindow',True),('pricing','extraPaidOptions',True),('billing','userConfirmed',False),('sourceReview','humanReview','CERTIFIED'),('sourceReview','allowedDomains',{})):
            changed=json.loads(json.dumps(facts));changed[group][key]=value
            with self.subTest(field=key),self.assertRaises(x.P.PreparationError):x.validate_facts(changed)

    def test_paid_approval_is_bound_to_fresh_facts_accounts_plan_parent_and_new_manifest(self):
        p,a=self.paid();self.assertEqual([16,17],x.prerequisites(self.root,p)[1])
        for k,v in (('scope',x.B.ledger.SCOPE),('activationScope','OLD'),('accountIds',[17,16]),('parentPaidSetSha256','wrong'),('sourceManifestSha256','wrong'),('operatorFactsSha256','wrong'),('readinessDirectory','other'),('confirmedSpendUsd','4.00'),('unresolvedReservationsUsd','0.00')):
            self.rewrite(p,dict(a,**{k:v}))
            with self.subTest(field=k),self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,p)
        self.assertFalse((self.root/x.V.REGISTRY).exists())

    def test_claim_binds_owner_and_approval_then_rechecks_allow_only_same_launch(self):
        p,a=self.paid();lease,binding,accounts=x.claim(self.root,p)
        self.assertEqual([16,17],accounts);self.assertEqual(x.V.SCOPE,binding['scope']);self.assertEqual('0.29',binding['priorUnresolvedReservationUsd'])
        self.assertEqual([16,17],x.prerequisites(self.root,p,binding)[1])
        with self.assertRaises(x.P.PreparationError):x.claim(self.root,p)
        changed=dict(binding,launchId='other')
        with self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,p,changed)
        self.assertEqual('0',str(lease.reserved))

    def test_approval_change_after_claim_rejects_before_sdk(self):
        p,a=self.paid();lease,binding,_=x.claim(self.root,p);self.rewrite(p,dict(a,confirmedSpendUsd='1.00'))
        with self.assertRaises(x.P.PreparationError):x.prerequisites(self.root,p,binding)
        self.assertEqual({'CLASSIFY':0,'WEB':0},lease.calls)

    def test_invalid_approved_entry_never_launches_or_claims(self):
        with patch.object(x,'prerequisites',side_effect=x.P.PreparationError('blocked')),patch.object(x,'launch') as launch:
            with self.assertRaises(x.P.PreparationError):x.approved_entry(self.root,self.approval_path)
            launch.assert_not_called()
        self.assertFalse((self.root/x.V.REGISTRY).exists())

    def test_missing_private_configuration_after_claim_retains_claim_and_no_dispatch(self):
        p,a=self.paid();lease,binding,accounts=x.claim(self.root,p)
        with patch.object(x,'load_private',side_effect=x.P.PreparationError('synthetic missing')),patch.object(x.B,'RemoteTransport') as transport:
            with self.assertRaises(x.P.PreparationError):x.launch(self.root,lease,accounts,p,binding)
            transport.assert_not_called()
        self.assertTrue(lease.stopped);self.assertTrue((self.root/x.V.REGISTRY/'successor.lock').exists())
        self.assertEqual({'CLASSIFY':0,'WEB':0},lease.calls)

    def test_same_session_factory_uses_v3_for_both_modes_and_keeps_manual_review_for_paid(self):
        for mode in ('OFFLINE','APPROVED'):
            lease=x.V.Lease(self.root/('synthetic-'+mode),x.V.scenarios(self.root));transport=Mock()
            session=x.create_session(lease,transport,mode,[16,17]);self.assertIs(type(session),x.Session);self.assertEqual(mode,session.mode)
            self.assertEqual(x.V.SCOPE,session.control('/hello',{})['scope']);self.assertIs(session.transport,transport)

    def test_paid_web_case_waits_for_review_and_unverifiable_stops_all_followups(self):
        lease=x.V.Lease(self.root/'synthetic-paid-review',x.V.scenarios(self.root));lease.index=1;lease.begin(lease.scenarios[1])
        lease.turn_kinds=['CLASSIFY','WEB'];session=x.create_session(lease,Mock(),'APPROVED',[16,17])
        session.saved=True;session.transcript_hash='a'*64;session.source_urls=set()
        self.assertEqual('WAIT_SOURCE_REVIEW',session.control('/finish',{})['status'])
        evidence=lease.directory/'reviews/A3-evidence.json';x.write(evidence,[])
        x.write(lease.directory/'reviews/A3.json',dict(scenario='A3',transcriptSha256='a'*64,assessment='UNVERIFIABLE',urls=[],humanReview='PENDING',claimsReviewed=True,evidenceSha256=x.P.sha(evidence)))
        with self.assertRaises(x.P.PreparationError):session.control('/finish',{})
        self.assertTrue(lease.stopped);self.assertEqual(1,lease.index)

    def test_dispatch_recheck_failure_prevents_new_reservation_or_transport(self):
        lease=x.V.Lease(self.root/'synthetic-dispatch-gate',x.V.scenarios(self.root));lease.begin(lease.scenarios[0])
        transport=Mock();session=x.create_session(lease,transport,'APPROVED',[16,17])
        session.dispatch_hook=Mock(side_effect=x.P.PreparationError('changed'))
        with self.assertRaises(x.P.PreparationError):session.sdk(b'{}')
        transport.request.assert_not_called();self.assertEqual('0',str(lease.reserved))

    def test_prepare_is_immutable_and_never_replaces_existing_manifest(self):
        with patch.object(x,'snapshot',return_value={'syntheticNew':True}):
            before=(self.root/x.BASE/'prepared-v1.json').read_bytes()
            with self.assertRaises(x.P.PreparationError):x.prepare(self.root)
            self.assertEqual(before,(self.root/x.BASE/'prepared-v1.json').read_bytes())

    def test_receipt_hash_change_is_rejected_even_when_its_shape_still_matches(self):
        self.collect();p=self.root/x.FRESH/'tmdb/attempt-1.lock';receipt=x.read(p)
        receipt['reservedAt']=x.now().isoformat();self.rewrite(p,receipt)
        with self.assertRaisesRegex(x.P.PreparationError,'RECEIPT_CHANGED'):x.validate_readiness(self.root)

    def test_child_environment_hides_provider_keys_jvm_injection_and_old_bridge(self):
        with patch.dict(x.os.environ,{k:'synthetic-only' for k in (*x.PRIVATE,'JAVA_TOOL_OPTIONS','INTEGRATION_V2_BRIDGE','INTEGRATION_V2_SESSION')},clear=True):
            env=x.child_environment(None)
            for key in ('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JAVA_TOOL_OPTIONS','INTEGRATION_V2_BRIDGE','INTEGRATION_V2_SESSION'):self.assertNotIn(key,env)
            self.assertIn('JWT_SECRET',env)

    def test_canonical_only_rejects_eclipse_before_check_read_or_claim(self):
        with patch.object(x,'check') as check,patch.object(x,'read') as read:
            with self.assertRaises(x.P.PreparationError):x.prerequisites(x.R.ECLIPSE,self.approval_path)
            check.assert_not_called();read.assert_not_called()

    def test_launcher_has_public_gate_before_private_lookup_and_readonly_excludes_openai_key(self):
        text=(x.ROOT/'scripts/run_external_research_activation.ps1').read_text(encoding='utf-8')
        self.assertLess(text.index('--validate-approval'),text.index('--approved-entry'))
        self.assertNotIn('GetEnvironmentVariable',text);self.assertNotIn('SetEnvironmentVariable',text)
        self.assertIn('finally',text)

    def test_private_loader_reads_only_allowlisted_synthetic_registry_values_and_no_openai_for_readonly(self):
        names=[]
        def query(key,name):names.append(name);return 'synthetic-only-value',1
        registry=types.SimpleNamespace(HKEY_CURRENT_USER=object(),OpenKey=lambda *a:contextlib.nullcontext(object()),QueryValueEx=query)
        with patch.dict(sys.modules,{'winreg':registry}),patch.object(x.subprocess,'run') as process:
            values=x.load_private(self.root,readonly=True)
            process.assert_not_called()
        self.assertNotIn('OPENAI_API_KEY',names);self.assertNotIn('OPENAI_API_KEY',values)
        self.assertEqual(set(x.PRIVATE)-{'OPENAI_API_KEY'},set(names))

    def test_failed_prerequisites_do_not_invoke_private_loader(self):
        with patch.object(x,'prerequisites',side_effect=x.P.PreparationError('blocked')),patch.object(x,'load_private') as load:
            with self.assertRaises(x.P.PreparationError):x.approved_entry(self.root,self.approval_path)
            load.assert_not_called()

    def test_jwt_helper_captures_private_output_without_putting_values_in_process_arguments(self):
        def query(key,name):return ('' if name=='JWT_SECRET' else 'synthetic-private-canary'),1
        registry=types.SimpleNamespace(HKEY_CURRENT_USER=object(),OpenKey=lambda *a:contextlib.nullcontext(object()),QueryValueEx=query)
        result=types.SimpleNamespace(returncode=0,stdout=b'synthetic-jwt-private-canary',stderr=b'')
        with patch.dict(sys.modules,{'winreg':registry}),patch.dict(x.os.environ,{},clear=True),patch.object(x.subprocess,'run',return_value=result) as process:
            values=x.load_private(self.root,readonly=True)
        self.assertEqual('synthetic-jwt-private-canary',values['JWT_SECRET'])
        args=process.call_args.args[0];self.assertNotIn('synthetic-private-canary',str(args));self.assertNotIn('synthetic-jwt-private-canary',str(args))
        self.assertEqual(x.subprocess.PIPE,process.call_args.kwargs['stdout']);self.assertEqual(x.subprocess.PIPE,process.call_args.kwargs['stderr'])

    def test_paid_private_lookup_occurs_after_global_claim_run_lock_and_binding(self):
        p,a=self.paid();lease,binding,accounts=x.claim(self.root,p)
        def load(root):
            self.assertTrue((root/x.V.REGISTRY/'successor.lock').exists())
            self.assertTrue((root/x.V.PAID/'run.lock').exists())
            self.assertTrue((root/x.V.PAID/'activation-binding.json').exists())
            raise x.P.PreparationError('synthetic no credentials')
        with patch.object(x,'load_private',side_effect=load):
            with self.assertRaises(x.P.PreparationError):x.launch(self.root,lease,accounts,p,binding)
        self.assertTrue(lease.stopped)


if __name__ == '__main__':unittest.main()
