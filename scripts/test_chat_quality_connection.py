import copy
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
import chat_quality_connection as X
A=X.A;Q=X.Q


class ConnectionTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.base=Path(self.temp.name).resolve();self.calls=[]
        self.response=dict(model='gpt-6-luna',service_tier='default',status='completed',
            usage=dict(input_tokens=8,output_tokens=1,total_tokens=9),
            output=[dict(type='message',content=[dict(type='output_text',text='OK')])])

    def run_probe(self,count=None,response=None,error=None,status=200):
        def transport(path,body,timeout):
            self.calls.append((path,copy.deepcopy(body),timeout))
            if error:raise error
            return (status,count if count is not None else dict(object='response.input_tokens',input_tokens=8))if len(self.calls)==1 else (200,response if response is not None else self.response)
        return X._protocol(self.base/'journal','a'*64,'b'*64,transport,origin='MOCK_HTTP')

    def test_success_exact_request_count_no_tools_and_unknown_billing(self):
        report=self.run_probe();self.assertEqual('PASS_CONNECTION_PROBE',report['status'])
        self.assertEqual('MOCK_HTTP',report['origin']);self.assertEqual('UNKNOWN',report['countBilling'])
        self.assertEqual([X.COUNT,X.BODY],[c[1]for c in self.calls]);self.assertEqual(2,len(self.calls))
        self.assertNotIn('tools',X.BODY);self.assertFalse(X.BODY['store']);self.assertEqual(128,X.BODY['max_output_tokens'])
        self.assertEqual('RECORDED',X.recover(self.base/'journal',report)['status'])

    def test_count_auth_denial_never_generates_or_retries(self):
        report=self.run_probe(status=401);self.assertEqual('AUTH_OR_ACCESS',report['failureCode']);self.assertEqual(1,len(self.calls))

    def test_rate_limit_never_retries(self):
        self.run_probe(status=429);self.assertEqual(1,len(self.calls))

    def test_transport_failure_does_not_leak_message_and_retains_reservation(self):
        report=self.run_probe(error=TimeoutError('SHOULD_NEVER_APPEAR'))
        self.assertEqual('OUTCOME_UNKNOWN',report['status']);self.assertEqual(1,len(self.calls))
        self.assertNotIn('SHOULD_NEVER_APPEAR',str(report));self.assertEqual(X.RESERVATION,report['reservationUsd'])

    def test_count_limit_stops_before_generation(self):
        report=self.run_probe(count=dict(object='response.input_tokens',input_tokens=1025))
        self.assertNotEqual('PASS_CONNECTION_PROBE',report['status']);self.assertEqual(1,len(self.calls))

    def test_boolean_count_is_not_an_integer(self):
        self.run_probe(count=dict(object='response.input_tokens',input_tokens=True));self.assertEqual(1,len(self.calls))

    def test_generation_error_stops_after_one_of_each(self):
        def transport(path,body,timeout):
            self.calls.append(path)
            return (200,dict(object='response.input_tokens',input_tokens=8))if len(self.calls)==1 else (503,None)
        report=X._protocol(self.base/'journal','a'*64,'b'*64,transport,origin='MOCK_HTTP')
        self.assertEqual('GENERATION_HTTP_ERROR',report['failureCode']);self.assertEqual(2,len(self.calls))

    def test_model_tier_usage_output_and_incomplete_are_rejected(self):
        changes=[dict(model='wrong'),dict(service_tier='priority'),dict(status='incomplete'),dict(usage=None),
            dict(usage=dict(input_tokens=8,output_tokens=True,total_tokens=9)),
            dict(usage=dict(input_tokens=8,output_tokens=129,total_tokens=137)),
            dict(output=[dict(type='function_call',name='anything')]),
            dict(output=[dict(type='message',content=[dict(type='output_text',text='wrong')])])]
        for index,change in enumerate(changes):
            with self.subTest(change=change):
                calls=[]
                def transport(path,body,timeout):
                    calls.append(path);return (200,dict(object='response.input_tokens',input_tokens=8))if len(calls)==1 else (200,dict(self.response,**change))
                report=X._protocol(self.base/str(index),'a'*64,'b'*64,transport,origin='MOCK_HTTP')
                self.assertNotEqual('PASS_CONNECTION_PROBE',report['status']);self.assertEqual(2,len(calls))

    def test_completed_probe_cannot_replay_in_same_directory(self):
        self.run_probe()
        with self.assertRaises(FileExistsError):self.run_probe()
        self.assertEqual(2,len(self.calls))

    def test_recovery_prefixes_are_read_only_and_never_replay(self):
        report=self.run_probe();source=self.base/'journal'
        for count in range(1,6):
            directory=self.base/f'prefix-{count}';directory.mkdir()
            for file in sorted(source.iterdir())[:count]:(directory/file.name).write_bytes(file.read_bytes())
            before={p.name:Q.sha(p.read_bytes())for p in directory.iterdir()};result=X.recover(directory)
            self.assertEqual('INCOMPLETE_OR_FAILED_NO_REPLAY',result['status']);self.assertFalse(result['replayAllowed'])
            self.assertEqual(count in (2,4),result['uncertain']);self.assertEqual(before,{p.name:Q.sha(p.read_bytes())for p in directory.iterdir()})

    def test_tamper_and_receipt_substitution_rejected(self):
        report=self.run_probe();directory=self.base/'journal'
        changed=dict(report,usage=dict(input_tokens=8,output_tokens=2,total_tokens=10))
        self.assertEqual('CORRUPT_OR_TAMPERED_NO_REPLAY',X.recover(directory,changed)['status'])
        file=directory/'000003.json';file.write_bytes(file.read_bytes()+b' ')
        self.assertEqual('CORRUPT_OR_TAMPERED_NO_REPLAY',X.recover(directory,report)['status'])

    def test_budget_includes_probe_and_pilot(self):
        self.assertEqual(A.Decimal('0.00035200'),(A.Decimal(1024)*A.Decimal('.25')+A.Decimal(128)*A.Decimal('.50'))/1000000*A.Decimal('1.10'))
        self.assertLess(A.Decimal(X.RESERVATION)+A.Decimal('0.05289680'),A.Decimal('.20'))

    def test_explicit_consent_types_plan_and_expiry(self):
        auth=dict(decision='APPROVE_CONNECTION_THEN_ONE_PILOT',planSha256='a'*64,userInstruction='synthetic parser fixture only',
            countBillingRiskAccepted=True,combinedCeilingUsd='0.20',maxCountAttempts=10,maxGenerationAttempts=10,issuedAtMillis=1000,expiresAtMillis=2000)
        X.consent(auth,'a'*64,1500)
        for key,value in (('countBillingRiskAccepted',1),('maxCountAttempts',True),('maxGenerationAttempts',11),
            ('expiresAtMillis',1400),('issuedAtMillis',1600),('combinedCeilingUsd','5'),('planSha256','b'*64)):
            with self.subTest(key=key),self.assertRaises(ValueError):X.consent(dict(auth,**{key:value}),'a'*64,1500)

    def test_missing_consent_cannot_read_key_or_start_process(self):
        with patch.object(X,'preflight',side_effect=ValueError()),patch.object(X.os,'environ',None):
            with self.assertRaises(ValueError):X.execute_probe('unused','a'*64,'unused','b'*64,enabled=True)
            with self.assertRaises(ValueError):X.probe('unused','a'*64,'unused','b'*64,enabled=True)

    def test_default_entry_is_disabled(self):
        with self.assertRaises(ValueError):X.execute_probe('unused','a'*64,'unused','b'*64)
        with self.assertRaises(ValueError):X.probe('unused','a'*64,'unused','b'*64)
        with self.assertRaises(ValueError):X.permit_pilot('unused','a'*64,'unused','b'*64)

    def test_source_or_expiry_guard_stops_before_first_request(self):
        def guard():raise ValueError('SOURCE_DRIFT')
        def transport(*args):raise AssertionError('NO_REQUEST_ALLOWED')
        result=X._protocol(self.base/'journal','a'*64,'b'*64,transport,origin='MOCK_HTTP',check=guard)
        self.assertEqual(0,result['countAttempts']);self.assertEqual(0,result['generationAttempts'])

    def test_source_change_after_count_stops_generation(self):
        steps=[]
        def guard():
            steps.append(1)
            if len(steps)==2:raise ValueError('SOURCE_DRIFT')
        def transport(*args):self.calls.append(args);return 200,dict(object='response.input_tokens',input_tokens=8)
        result=X._protocol(self.base/'journal','a'*64,'b'*64,transport,origin='MOCK_HTTP',check=guard)
        self.assertEqual(1,result['countAttempts']);self.assertEqual(0,result['generationAttempts']);self.assertEqual(1,len(self.calls))

    def test_parent_timeout_keeps_common_lock_and_cannot_launch_again(self):
        import subprocess
        directory=self.base/'ready';directory.mkdir();(self.base/A.WORK).mkdir(parents=True)
        with patch.object(A,'ROOT',self.base),patch.object(X,'preflight',return_value=(directory,{},{})),\
            patch.object(X,'python_environment',return_value={}),\
            patch.dict(X.os.environ,{'OPENAI_API_KEY':'SYNTHETIC_ONLY'},clear=True),\
            patch.object(subprocess,'run',side_effect=subprocess.TimeoutExpired('synthetic',60))as run:
            result=X.execute_probe('unused','a'*64,'unused','b'*64,enabled=True)
            self.assertEqual('PROCESS_TIMEOUT',result['processOutcome']);self.assertEqual('OUTCOME_UNKNOWN',result['report']['status'])
            self.assertEqual(60,run.call_args.kwargs['timeout']);self.assertTrue(result['report']['reservationRetained'])
            with self.assertRaises(FileExistsError):X.execute_probe('unused','a'*64,'unused','b'*64,enabled=True)
            self.assertEqual(1,run.call_count)

    def test_real_clean_python_bootstrap_can_review_git_without_any_api_key(self):
        import subprocess,sys
        environment=X.python_environment();self.assertNotIn('OPENAI_API_KEY',environment)
        self.assertTrue(set(environment)<= {'SystemRoot','WINDIR','TEMP','TMP','PATH'})
        code='import sys,shutil;sys.path.insert(0,"scripts");import chat_quality_provider as A;assert shutil.which("git");A.B.git_excluded(A.ROOT)'
        completed=subprocess.run([sys.executable,'-B','-c',code],cwd=A.ROOT,env=environment,
            stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=15,check=False)
        self.assertEqual(0,completed.returncode)


if __name__=='__main__':unittest.main()
