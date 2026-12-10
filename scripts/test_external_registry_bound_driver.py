"""Actual Python argv -> Java memory ports -> shared boundary integration, no service adapters."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json,os,shutil,subprocess,sys,unittest
from unittest.mock import patch
import external_registry_bound_driver as D

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'target/external-registry-bound-driver-20261205'
CANARY='CANARY_DO_NOT_EMIT'
_EXPECTED_ARGV=None


def deny(event,args):
    if event.startswith(('socket.','winreg.')):
        raise AssertionError('BOUND_DRIVER_EXTERNAL_ACCESS_FORBIDDEN')
    if event=='subprocess.Popen':
        argv=args[1]
        expected=_EXPECTED_ARGV
        # Windows audits the serialized command line; POSIX audits argv.
        if (expected is None or (argv != list(expected) and argv != subprocess.list2cmdline(expected))
                or Path(expected[0]).name.lower() not in ('java','java.exe') or D.DRIVER not in expected
                or Path(args[2]).resolve()!=WORK or set(args[3])-{'SystemRoot','WINDIR','TEMP','TMP'}):
            raise AssertionError('BOUND_DRIVER_ONLY_ISOLATED_JAVA_ALLOWED')
sys.addaudithook(deny)


class BoundDriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old=(ROOT/'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedCheck.java').read_text(encoding='utf-8')
        cls.candidate=cls.old.replace('target/external-integration-paid-registry-v5/successor.lock','target/external-integration-paid-registry-v6/successor.lock')
        cls.gate=(ROOT/'scripts/external_research_usage_v8_gate.py').read_text(encoding='utf-8')
        cls.cp=(str(WORK/'classes'),)
    def command(self,**kw):return D.command(self.candidate,self.gate,D.MODE,self.cp,**kw)
    def run_java(self,argv):
        global _EXPECTED_ARGV
        java=shutil.which('java');self.assertIsNotNone(java);argv=list(argv);argv[0]=str(Path(java).resolve())
        env={k:os.environ[k] for k in ('SystemRoot','WINDIR','TEMP','TMP') if k in os.environ}
        _EXPECTED_ARGV=tuple(argv)
        try:r=subprocess.run(argv,cwd=WORK,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=15)
        finally:_EXPECTED_ARGV=None
        self.assertNotIn(CANARY,r.stdout+r.stderr);self.assertEqual('',r.stderr)
        value=json.loads(r.stdout);self.assertEqual(0,value['actualCalls']);return r.returncode,value
    def test_command_pairs_only_synthetic_property_and_class(self):
        argv=self.command();self.assertEqual('-D'+D.PROPERTY+'='+D.MODE,argv[1]);self.assertEqual(D.DRIVER,argv[-2]);self.assertEqual('NONE',argv[-1]);self.assertNotIn('ExternalResearchUsageV8ConnectedCheck',repr(argv))
    def test_operational_modes_are_not_available(self):
        for value in (None,False,0,'','APPROVED_V1','READ_ONLY_V1',CANARY):
            with self.assertRaisesRegex(D.BoundDriverError,'^BOUND_DRIVER_MODE$'):D.command(self.candidate,self.gate,value,self.cp)
    def test_fault_allowlist_withholds_values(self):
        for value in (None,False,0,'',CANARY,'NONE\n'):
            with self.assertRaisesRegex(D.BoundDriverError,'^BOUND_DRIVER_FAULT$'):self.command(fault=value)
    def test_actual_frozen_bug_is_blocked_before_command_is_built(self):
        with patch.object(D.launch,'successor_command',side_effect=AssertionError('must not build')):
            with self.assertRaisesRegex(D.BoundDriverError,'^BOUND_DRIVER_SOURCE_CONTRACT$'):D.command(self.old,self.gate,D.MODE,self.cp)
    def test_reference_pair_rejects_other_contract_even_when_candidate_agrees(self):
        java=self.candidate.replace('usage-v8-','usage-v9-').replace('registry-v6','registry-v7')
        gate=self.gate.replace('USAGE_V8','USAGE_V9').replace('usage-v8-','usage-v9-').replace('registry-v6','registry-v7')
        with self.assertRaisesRegex(D.BoundDriverError,'^BOUND_DRIVER_SOURCE_CONTRACT$'):D.command(java,gate,D.MODE,self.cp)
    def test_classpath_validation_is_retained(self):
        for cp in (None,[],(),('relative',),(str(ROOT)+'\n'+CANARY,)):
            with self.assertRaises(D.launch.LaunchContractError):D.command(self.candidate,self.gate,D.MODE,cp)
    def test_command_builder_has_no_io_or_environment_lookup(self):
        with (patch('builtins.open',side_effect=AssertionError('file')),
              patch.object(Path,'stat',side_effect=AssertionError('stat')),
              patch.object(subprocess,'run',side_effect=AssertionError('process')),
              patch.dict(os.environ,{'OPENAI_API_KEY':CANARY},clear=True)):
            self.assertNotIn(CANARY,repr(self.command()))
    def test_default_python_entry_is_disabled(self):
        with redirect_stdout(StringIO()) as output:self.assertEqual(0,D.main())
        self.assertEqual(dict(status='BOUND_DRIVER_DISABLED',actualCalls=0),json.loads(output.getvalue()))
    def test_unregistered_process_is_denied(self):
        self.assertIsNone(_EXPECTED_ARGV)
        with self.assertRaisesRegex(AssertionError,'^BOUND_DRIVER_ONLY_ISOLATED_JAVA_ALLOWED$'):
            deny('subprocess.Popen',('java',['java',D.DRIVER],WORK,{}))
    def test_actual_python_command_to_java_all_synthetic_faults(self):
        expected={'NONE':'SYNTHETIC_BINDING_CONTINUATION_REACHED','OLD_REGISTRY':'BOUND_DRIVER_PATH','BAD_RUN':'BOUND_DRIVER_PATH','GATE_FAILURE':'BOUND_DRIVER_GATE','MISSING_CLAIM':'BOUND_DRIVER_CLAIM','MISSING_RUN':'BOUND_DRIVER_RUN','MISSING_HELLO':'REGISTRY_BINDING_HELLO_SHAPE','WRONG_SCOPE':'REGISTRY_BINDING_SCOPE','APPROVAL_MISMATCH':'REGISTRY_BINDING_APPROVAL','OWNER_MISMATCH':'REGISTRY_BINDING_OWNER','LAUNCH_MISMATCH':'REGISTRY_BINDING_LAUNCH','CLAIM_DRIFT':'REGISTRY_BINDING_APPROVAL','RUN_DRIFT':'REGISTRY_BINDING_OWNER','CONTINUE_FAILURE':'BOUND_DRIVER_START','HELLO_FAILURE':'BOUND_DRIVER_HELLO','MALFORMED_BOOL':'REGISTRY_BINDING_SYNTHETIC'}
        self.assertEqual(D.FAULTS,set(expected))
        for fault,status in expected.items():
            with self.subTest(fault=fault):
                code,r=self.run_java(self.command(fault=fault));self.assertEqual(status,r['status']);self.assertEqual(0 if fault=='NONE' else 2,code)
                self.assertTrue(r['syntheticOnly']);self.assertFalse(r['operationallyApproved']);self.assertEqual(1 if fault in ('NONE','CONTINUE_FAILURE') else 0,r['continuations'])
                if fault=='NONE':self.assertEqual((4,2,2,1),(r['gateChecks'],r['claimReads'],r['runReads'],r['helloCalls']))
                if fault in ('OLD_REGISTRY','BAD_RUN'):self.assertEqual((0,0,0,0),(r['gateChecks'],r['claimReads'],r['runReads'],r['helloCalls']))
                if fault=='GATE_FAILURE':self.assertEqual((0,0,0),(r['claimReads'],r['runReads'],r['helloCalls']))
    def test_java_default_wrong_property_and_operational_mode_are_disabled(self):
        valid=list(self.command())
        for args in (valid[:1]+valid[2:], [valid[0],'-Dexternal.research.usage.v8.run='+D.MODE]+valid[2:], [valid[0],'-D'+D.PROPERTY+'=APPROVED_V1']+valid[2:]):
            code,r=self.run_java(args);self.assertEqual(0,code);self.assertEqual('BOUND_DRIVER_DISABLED',r['status'])
    def test_unknown_java_fault_does_not_emit_input(self):
        args=list(self.command());args[-1]=CANARY;code,r=self.run_java(args);self.assertEqual(2,code);self.assertEqual('BOUND_DRIVER_FAULT',r['status'])
    def test_new_entry_has_no_operational_adapter(self):
        text=(ROOT/'src/test/java/com/example/recommend/chat/config/ExternalRegistryBoundDriver.java').read_text(encoding='utf-8')
        for forbidden in ('java.io.','java.nio.','java.net.','System.getenv','ProcessBuilder','SpringApplication','ExternalResearchUsageV8ConnectedCheck'):
            self.assertNotIn(forbidden,text)


if __name__=='__main__':unittest.main()
