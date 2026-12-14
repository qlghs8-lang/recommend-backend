from contextlib import redirect_stdout
import copy
from io import StringIO
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import check_chat_runtime as R
Q=R.Q


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.real_root=R.ROOT;self.raw=Q.read(R.CANONICAL,R.QUALITY);self.summary=Q.decode(self.raw);self.pin=Q.sha(self.raw)
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name).resolve()
        p=self.root/R.QUALITY;p.parent.mkdir(parents=True);p.write_bytes(self.raw)
        shutil.copytree(R.CANONICAL/self.summary['actualReady'],self.root/self.summary['actualReady'])
        plan=Q.decode(Q.read(R.CANONICAL,self.summary['actualReady']+'/execution-plan.json'))
        for rel in plan['sourceSha256']:
            path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(Q.read(R.CANONICAL,rel))

    def changed_summary(self,change):
        value=copy.deepcopy(self.summary);change(value);raw=Q.encode(value);(self.root/R.QUALITY).write_bytes(raw);return Q.sha(raw)

    def verify(self,pin=None):return R.verify_live(self.root,pin or self.pin)

    def test_real_recorded_fixture_is_historical_evidence_not_a_new_grant(self):
        proof,value=self.verify();self.assertEqual('HISTORICAL_SELECTED_CONTRACT_VERIFIED',proof['status'])
        self.assertTrue(proof['evidenceIsHistorical']);self.assertEqual('NONE',proof['executionAuthority'])
        self.assertEqual(4,proof['selectedTurns']);self.assertEqual('PENDING',value['humanReview'])

    def test_human_pending_does_not_prevent_technical_proof(self):
        self.assertEqual('PENDING',self.verify()[1]['humanReview'])
        self.assertEqual('UNJUDGED',self.verify()[1]['semanticQuality'])

    def test_wrong_external_pin_rejected_before_scanning_any_artifact(self):
        with patch.object(R.B,'tree',side_effect=AssertionError('NO_SCAN'))as tree:
            with self.assertRaises(ValueError):self.verify('0'*64)
            tree.assert_not_called()

    def test_ready_path_escape_rejected(self):
        pin=self.changed_summary(lambda v:v.update(actualReady='../private'))
        with patch.object(R.B,'tree',side_effect=AssertionError('NO_SCAN'))as tree:
            with self.assertRaises(ValueError):self.verify(pin)
            tree.assert_not_called()

    def test_forged_authority_and_mock_promotion_are_rejected(self):
        for key,value in (('origin','MOCK_SDK'),('executionAuthority','DEPLOY'),('liveReady',True),
            ('paidExecutionApprovedForAnotherRun',True),('replayAllowed',True),('countBilling','VERIFIED')):
            pin=self.changed_summary(lambda v:v.update(**{key:value}))
            with self.subTest(key=key),self.assertRaises(ValueError):self.verify(pin)

    def test_altered_turn_or_counts_fail_even_when_summary_is_rehashed(self):
        for change in (lambda v:v['turns'][0].update(answer='forged answer'),lambda v:v.update(actualCountAttempts=7.0),
            lambda v:v.update(selectedTurnsRecorded=True),lambda v:v.update(pilotGenerationAttempts=9)):
            pin=self.changed_summary(change)
            with self.assertRaises(ValueError):self.verify(pin)

    def test_added_missing_or_changed_actual_file_is_rejected(self):
        directory=self.root/self.summary['actualReady'];extra=directory/'extra.json';extra.write_bytes(b'{}')
        with self.assertRaises(ValueError):self.verify()
        extra.unlink();file=directory/'fixture.json';raw=file.read_bytes();file.unlink()
        with self.assertRaises(ValueError):self.verify()
        file.write_bytes(raw+b' ')
        with self.assertRaises(ValueError):self.verify()

    def test_current_source_drift_rejects_historical_result_as_current_coverage(self):
        path=self.root/'src/main/java/com/example/recommend/chat/client/OpenAiClient.java'
        path.write_bytes(path.read_bytes()+b' ')
        with self.assertRaises(ValueError):self.verify()

    def test_review_does_not_refresh_expired_approval_or_read_key(self):
        approval=self.root/self.summary['actualReady']/'approval.json';before=approval.read_bytes()
        with patch.object(R.X.os,'environ',None),patch.object(R.X.time,'time',return_value=10**12),\
            patch.object(R.A,'execute_provider',side_effect=AssertionError('NO_API')),patch.object(R.X,'probe',side_effect=AssertionError('NO_API')):
            self.verify()
        self.assertEqual(before,approval.read_bytes())

    def setup_orchestration(self):
        for rel in R.INPUTS:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(Q.read(self.real_root,rel))
        proof,_=self.verify()
        self.local=dict(run='synthetic',resultSha256='a'*64,release=dict(manifestSha256='b'*64,planSha256='c'*64,receiptSha256='d'*64),
            priorPythonTests=95,evidenceFiles=1,currentPinnedInputs=142)
        http_rel='target/isolated-http-chat-20261211/runs/'+'e'*32
        self.http=dict(run=http_rel,httpChecks=R.H.EXPECTED,executionAuthority='NONE',actualExternalCalls=0,serviceDatabaseAccessed=False)
        output=self.root/http_rel/'result.json';output.parent.mkdir(parents=True);output.write_bytes(Q.encode(self.http))
        for module in (R,R.A,R.H,R.V):
            p=patch.object(module,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        p=patch.dict(R.B.CHECKOUTS,{self.root:'WORKING'});p.start();self.addCleanup(p.stop)
        for name,value in (('verify_live',(proof,self.summary)),('verify_local',self.local)):
            p=patch.object(R,name,return_value=value);mock=p.start();self.addCleanup(p.stop);setattr(self,name+'_mock',mock)
        p=patch.object(R.H,'smoke',return_value=self.http);self.smoke=p.start();self.addCleanup(p.stop)
        self.checker_pin=Q.sha((self.root/R.SOURCES[0]).read_bytes())

    def check(self):return R.check(self.pin,self.checker_pin,enabled=True)

    def test_default_api_and_cli_do_not_execute_checks(self):
        with patch.object(R.H,'smoke',side_effect=AssertionError('NO_EXECUTION')):
            for enabled in (False,1,'true'):
                with self.assertRaises(ValueError):R.check(self.pin,'a'*64,enabled=enabled)
            out=StringIO()
            with redirect_stdout(out):self.assertEqual(0,R.main([]))
            self.assertIn('DISABLED',out.getvalue())

    def test_success_separates_user_tasks_without_grant_or_secret_access(self):
        self.setup_orchestration()
        with patch.object(R.X.os,'environ',None):result=self.check()
        self.assertEqual('TECHNICAL_CHECKS_PASSED',result['status']);self.assertFalse(result['humanReviewBlocksDevelopment'])
        self.assertEqual({'USER'},set(result['userTasks'].values()));self.assertEqual('PENDING_USER',result['humanReview'])
        self.assertEqual('NONE',result['executionAuthority']);self.assertFalse(result['liveReady']);self.assertEqual(0,result['actualExternalCalls'])
        self.assertEqual(2,self.verify_live_mock.call_count);self.assertEqual(2,self.verify_local_mock.call_count)

    def test_bad_checker_pin_prevents_http(self):
        self.setup_orchestration();self.checker_pin='0'*64
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_IDENTITY'):self.check()
        self.smoke.assert_not_called()

    def test_bad_local_proof_prevents_http(self):
        self.setup_orchestration();self.verify_local_mock.side_effect=ValueError('PRIVATE_SENTINEL')
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_LOCAL_EVIDENCE'):self.check()
        self.smoke.assert_not_called()

    def test_http_failure_is_sanitized_and_never_publishes_success(self):
        self.setup_orchestration();self.smoke.side_effect=ValueError('PRIVATE_SENTINEL')
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_HTTP_CHECKS'):self.check()
        files=list((self.root/R.WORK/'runs').glob('*/failure.json'));self.assertEqual(1,len(files))
        self.assertNotIn('PRIVATE_SENTINEL',files[0].read_text());self.assertFalse(list((self.root/R.WORK/'runs').glob('*/result.json')))

    def test_post_check_source_drift_never_publishes_success(self):
        self.setup_orchestration()
        def changed(*args,**kwargs):
            (self.root/R.SOURCES[2]).write_bytes(b'changed');return self.http
        self.smoke.side_effect=changed
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_POST_REVIEW'):self.check()
        self.assertFalse(list((self.root/R.WORK/'runs').glob('*/result.json')))

    def test_post_check_live_proof_drift_never_publishes_success(self):
        self.setup_orchestration();self.verify_live_mock.side_effect=[self.verify_live_mock.return_value,ValueError('DRIFT')]
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_POST_REVIEW'):self.check()
        self.assertFalse(list((self.root/R.WORK/'runs').glob('*/result.json')))

    def test_local_checks_metadata_tampering_is_not_accepted_as_prior_tests(self):
        label=R.B.CHECKOUTS[self.real_root];row=self.summary['offlineEvidence'][label]
        original=Q.decode(Q.read(self.real_root,row['checks']));path=self.root/row['checks'];path.parent.mkdir(parents=True,exist_ok=True)
        with patch.object(R,'ROOT',self.root),patch.dict(R.B.CHECKOUTS,{self.root:label}),patch.object(R.A,'verify_dry_run')as dry:
            for key,value in (('pythonTests',95.0),('failures',1),('skipped',1),('status','FORGED'),('run','../private')):
                raw=Q.encode(dict(original,**{key:value}));path.write_bytes(raw)
                summary=copy.deepcopy(self.summary);summary['offlineEvidence'][label]['checksSha256']=Q.sha(raw)
                with self.subTest(key=key),self.assertRaises(ValueError):R.verify_local(summary)
            dry.assert_not_called()

    def test_local_check_reference_cannot_escape_to_another_file(self):
        label=R.B.CHECKOUTS[self.real_root];summary=copy.deepcopy(self.summary)
        summary['offlineEvidence'][label]['checks']='../private'
        with patch.object(R,'ROOT',self.root),patch.dict(R.B.CHECKOUTS,{self.root:label}),self.assertRaises(ValueError):R.verify_local(summary)

    def test_http_success_with_changed_security_contract_does_not_pass(self):
        self.setup_orchestration();self.smoke.return_value=dict(self.http,httpChecks=dict(R.H.EXPECTED,ownership=False))
        with self.assertRaisesRegex(R.Rejected,'RUNTIME_CHECK_HTTP_CHECKS'):self.check()
        self.assertFalse(list((self.root/R.WORK/'runs').glob('*/result.json')))

    def test_checkout_difference_is_reported_and_does_not_relabel_model_coverage(self):
        label=R.B.CHECKOUTS[self.real_root];row=self.summary['offlineEvidence'][label]
        path=self.root/row['checks'];path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(Q.read(self.real_root,row['checks']))
        plan=Q.decode(Q.read(R.CANONICAL,self.summary['actualReady']+'/execution-plan.json'))
        sources=dict(plan['sourceSha256']);name='src/main/java/com/example/recommend/domain/Content.java';sources[name]='0'*64
        dry=dict(origin='MOCK_SDK',actualExternalCalls=0,sourceSha256=sources,artifacts={},release={})
        with patch.object(R,'ROOT',self.root),patch.dict(R.B.CHECKOUTS,{self.root:label}),patch.object(R.A,'verify_dry_run',return_value=dry):
            local=R.verify_local(self.summary)
        self.assertFalse(local['historicalModelInputSetMatchesCurrentCheckout']);self.assertEqual([name],local['historicalSourceDifferenceNames'])


if __name__=='__main__':unittest.main()
