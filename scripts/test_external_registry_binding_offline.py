"""Offline source compatibility regressions; fixtures never claim or contact services."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import sys
import unittest
import external_registry_binding_offline as B

ROOT=Path(__file__).resolve().parents[1]
GATE="SCOPE='EXTERNAL_RESEARCH_USAGE_V8'\nREGISTRY='target/external-integration-paid-registry-v6'\nPAID='target/external-research-usage-v8-approved-v1'\n"
JAVA='var lock=CANONICAL.resolve("target/external-integration-paid-registry-v6/successor.lock"); var run=CANONICAL.resolve("target/external-research-usage-v8-approved-v1/run.lock");'


def deny(event,args):
    if event.startswith(('socket.','winreg.')) or event in ('subprocess.Popen','os.system'):
        raise AssertionError('OFFLINE_TEST_EXTERNAL_ACCESS_FORBIDDEN')
sys.addaudithook(deny)


class RegistrySourceTests(unittest.TestCase):
    def status(self,java=JAVA,gate=GATE):return B.audit(java,gate)['status']
    def test_matching_is_contract_only(self):
        self.assertEqual(dict(status='MATCH_CONTRACT_ONLY',operationallyApproved=False,actualCalls=0),B.audit(JAVA,GATE))
    def test_v5_reference_rejected(self):self.assertEqual('REGISTRY_PATH_MISMATCH',self.status(JAVA.replace('registry-v6/','registry-v5/')))
    def test_prior_run_rejected(self):self.assertEqual('RUN_PATH_MISMATCH',self.status(JAVA.replace('usage-v8-','usage-v7-')))
    def test_first_path_rejection(self):self.assertEqual('REGISTRY_PATH_MISMATCH',self.status(JAVA.replace('registry-v6/','registry-v5/').replace('usage-v8-','usage-v7-')))
    def test_missing_or_duplicate_locations(self):
        for source in ('',JAVA.split(';')[0],JAVA+JAVA):self.assertEqual('JAVA_LOCATIONS_UNSUPPORTED',self.status(source))
    def test_computed_or_escaped_paths_are_unsupported(self):
        for source in (JAVA.replace('"target/','"target/"+"'),JAVA.replace('CANONICAL.resolve(', 'CANONICAL.resolve(prefix+'),JAVA.replace('target/','target\\u002f')):
            self.assertEqual('JAVA_LOCATIONS_UNSUPPORTED',self.status(source))
    def test_comments_cannot_supply_missing_paths(self):
        for source in ('/*'+JAVA+'*/','//'+JAVA,'String text='+json.dumps(JAVA)+';'):
            self.assertEqual('JAVA_LOCATIONS_UNSUPPORTED',self.status(source))
        self.assertEqual('MATCH_CONTRACT_ONLY',self.status('/* CANARY */'+JAVA+'// CANONICAL.resolve(secret)'))
    def test_invalid_gate_shape(self):
        for source in ('',GATE+"REGISTRY='target/other'\n",GATE+"REGISTRY += '/other'\n",GATE+"REGISTRY: str = 'other'\n",GATE+"if True: del REGISTRY\n",GATE.replace("'EXTERNAL_RESEARCH_USAGE_V8'","False"),GATE.replace('usage-v8-', 'usage-v7-'),GATE.replace('registry-v6','../registry-v6')):
            self.assertEqual('PYTHON_CONTRACT_UNSUPPORTED',self.status(gate=source))
    def test_gate_code_is_parsed_never_executed(self):
        self.assertEqual('MATCH_CONTRACT_ONLY',self.status(gate="raise RuntimeError('CANARY_DO_NOT_EMIT')\n"+GATE))
    def test_malformed_sources_and_types(self):
        for value in (None,False,0,[],{}):
            self.assertEqual('SOURCE_UNSUPPORTED',self.status(java=value));self.assertEqual('SOURCE_UNSUPPORTED',self.status(gate=value))
        self.assertEqual('PYTHON_CONTRACT_UNSUPPORTED',self.status(gate='SCOPE = ('))
    def test_bounds(self):
        self.assertEqual('SOURCE_UNSUPPORTED',self.status(java='x'*(B.MAX_SOURCE+1)))
        self.assertEqual('SOURCE_UNSUPPORTED',self.status(gate='x'*(B.MAX_SOURCE+1)))
        self.assertEqual('JAVA_LOCATIONS_UNSUPPORTED',self.status(';'*65537))
    def test_canary_never_in_output(self):
        canary='CANARY_DO_NOT_EMIT'
        for source in (JAVA.replace('registry-v6','registry-'+canary),canary):
            with redirect_stdout(StringIO()) as output:result=B.audit(source,GATE)
            self.assertNotIn(canary,json.dumps(result)+output.getvalue())
    def test_default_is_disabled(self):
        with redirect_stdout(StringIO()) as out:self.assertEqual(0,B.main())
        self.assertEqual(dict(status='OFFLINE_BINDING_DISABLED',actualCalls=0),json.loads(out.getvalue()))
    def test_actual_frozen_v8_contract_detects_confirmed_defect(self):
        java=(ROOT/'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedCheck.java').read_text(encoding='utf-8')
        gate=(ROOT/'scripts/external_research_usage_v8_gate.py').read_text(encoding='utf-8')
        self.assertEqual('REGISTRY_PATH_MISMATCH',self.status(java,gate))
        corrected=java.replace('target/external-integration-paid-registry-v5/successor.lock','target/external-integration-paid-registry-v6/successor.lock')
        self.assertNotEqual(java,corrected)
        self.assertEqual('MATCH_CONTRACT_ONLY',self.status(corrected,gate))
    def test_new_java_boundary_has_no_operational_dependencies(self):
        text=(ROOT/'src/test/java/com/example/recommend/chat/config/ExternalRegistryBindingOffline.java').read_text(encoding='utf-8')
        for forbidden in ('java.io.','java.nio.','java.net.','ProcessBuilder','System.getenv','pythonGate','ExternalResearchUsageV8ConnectedCheck','Grant','SpringApplication'):
            self.assertNotIn(forbidden,text)


if __name__=='__main__':unittest.main()
