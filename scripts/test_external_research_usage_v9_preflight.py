"""Fixed public sources only; proof mock tests and actual read-only checks are separate."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

import external_research_usage_v9_preflight as P


def deny(event,args):
    if event.startswith(('socket.','winreg.')) or event in ('subprocess.Popen','os.system'):
        raise AssertionError('PREFLIGHT_EXTERNAL_FORBIDDEN')
sys.addaudithook(deny)


def sources():
    root=Path(__file__).resolve().parents[1]
    data={k:(root/rel).read_text(encoding='utf-8') for k,rel in P.SOURCES.items()}
    return data,{k:hashlib.sha256(v.encode()).hexdigest() for k,v in data.items()}


def projection():
    return dict(scope='EXTERNAL_RESEARCH_USAGE_V9',registry='target/external-integration-paid-registry-v7',
        run='target/external-research-usage-v9-approved-v1',javaScope='EXTERNAL_RESEARCH_USAGE_V9',
        javaRegistry='target/external-integration-paid-registry-v7/successor.lock',
        javaRun='target/external-research-usage-v9-approved-v1/run.lock',property='external.usage.v9.lifecycle',
        mode='SYNTHETIC_LIFECYCLE_V1',**{'class':'com.example.recommend.chat.config.ExternalResearchUsageV9Lifecycle'},
        pythonOrder=['consume','handoff','write_start'],javaOrder=['START','RUN','PRODUCT','FINISH'])


def timing():
    return dict(status='PASS',case='NORMAL',gateSeconds=[dict(phase=p,seconds=n) for p,n in zip(('BEGIN','START','RUN','FINISH'),(11.1,5.4,5.4,5.4))],elapsedSeconds=44.5)


class PreflightTests(unittest.TestCase):
    def test_actual_pinned_shape_is_synthetic_only_and_never_ready(self):
        data,pins=sources();result=P.assess(data,pins,{k:'ABSENT' for k in P.PRESENCE},timing())
        self.assertEqual('MATCH_PINNED_SYNTHETIC_ONLY',result['source']['status'])
        self.assertEqual('BLOCKED_NOT_OPERATIONAL',result['status']);self.assertFalse(result['operationallyApproved']);self.assertFalse(result['liveReady'])
        self.assertEqual('OPERATIONAL_CONSTRUCTOR_MISSING',result['blockers'][0]);self.assertIn('PER_SDK_V9_GATE_UNCONNECTED',result['blockers'])
    def test_exact_v9_registry_scope_and_run_contract(self):
        self.assertEqual(['MATCH_SYNTHETIC_CONTRACT_ONLY'],P.assess_projection(projection()))
        for key,value,code in (('javaScope','EXTERNAL_RESEARCH_USAGE_V8','SCOPE_MISMATCH'),('javaRegistry','target/external-integration-paid-registry-v6/successor.lock','REGISTRY_MISMATCH'),('javaRun','target/other/run.lock','RUN_PATH_MISMATCH')):
            p=projection();p[key]=value;self.assertIn(code,P.assess_projection(p))
    def test_mode_property_and_class_pair_are_closed(self):
        for key,value in (('mode','APPROVED'),('property','external.research.usage.v8.run'),('class','CANARY_PRIVATE')):
            p=projection();p[key]=value;self.assertEqual(['LAUNCH_MODE_MISMATCH'],P.assess_projection(p))
    def test_order_and_first_rejection_are_explicit(self):
        p=projection();p['pythonOrder'].reverse();p['javaOrder']=['START','PRODUCT','RUN','FINISH'];self.assertEqual(['CHECK_ORDER_MISMATCH'],P.assess_projection(p))
        p['scope']='other';p['javaRegistry']='other';self.assertEqual(['SCOPE_MISMATCH','REGISTRY_MISMATCH','CHECK_ORDER_MISMATCH'],P.assess_projection(p))
    def test_missing_null_falsy_truthy_projection_types(self):
        for value in (None,False,0,1,'true',[],{}):
            p=projection();p['scope']=value;self.assertEqual(['CONTRACT_UNOBSERVABLE'] if type(value) is not str else ['SCOPE_MISMATCH'],P.assess_projection(p))
        p=projection();p.pop('scope');self.assertEqual(['CONTRACT_UNOBSERVABLE'],P.assess_projection(p))
    def test_changed_sources_and_wrong_sha_are_not_self_approved(self):
        data,pins=sources();data['lifecycle']+='\nraise RuntimeError("CANARY_PRIVATE")\n'
        r=P.audit_sources(data,pins);self.assertEqual('SOURCE_UNREVIEWED',r['status']);self.assertNotIn('CANARY',json.dumps(r))
        data,pins=sources();pins['contract']='0'*64;self.assertEqual('SOURCE_UNREVIEWED',P.audit_sources(data,pins)['status'])
    def test_no_source_execution_even_when_pure_test_caller_supplies_new_pin(self):
        data,pins=sources();data['contract']+='\nraise RuntimeError("CANARY_DO_NOT_EXECUTE")\n';pins['contract']=hashlib.sha256(data['contract'].encode()).hexdigest()
        r=P.audit_sources(data,pins);self.assertFalse(P._report(r['codes'])['operationallyApproved']);self.assertNotIn('CANARY',json.dumps(r))
    def test_comment_or_string_spoof_and_duplicate_assignment_fail(self):
        data,pins=sources()
        for suffix in ('\nSCOPE="EXTERNAL_RESEARCH_USAGE_V9"\n','\nSCOPE = str("EXTERNAL_RESEARCH_USAGE_V9")\n'):
            copy=deepcopy(data);copy['contract']+=suffix;new=deepcopy(pins);new['contract']=hashlib.sha256(copy['contract'].encode()).hexdigest()
            self.assertEqual('SOURCE_UNOBSERVABLE',P.audit_sources(copy,new)['status'])
        self.assertEqual('EXTERNAL_RESEARCH_USAGE_V9',P._java_constant(P._tokens('// static final String SCOPE="FAKE";\nstatic final String SCOPE="EXTERNAL_RESEARCH_USAGE_V9";'),'SCOPE'))
    def test_new_grant_class_is_unreviewed_not_operational_evidence(self):
        data,pins=sources();data['contract']+='\nclass Grant: pass\n';pins['contract']=hashlib.sha256(data['contract'].encode()).hexdigest()
        self.assertEqual('SOURCE_UNOBSERVABLE',P.audit_sources(data,pins)['status'])
    def test_source_shapes_syntax_and_limits(self):
        data,pins=sources()
        for value in (None,'','x'*(P.MAX_SOURCE+1),'def invalid('):
            copy=deepcopy(data);copy['semantic']=value
            self.assertIn(P.audit_sources(copy,pins)['status'],('SOURCE_UNOBSERVABLE','SOURCE_UNREVIEWED'))
        with self.assertRaises(P.Rejected):P._tree('\n'.join('a=1' for _ in range(6000)))
    def test_presence_absent_present_and_unobservable_are_distinct(self):
        data,pins=sources()
        for state,code in (('ABSENT','PREPARATION_ABSENT'),('PRESENT_UNVALIDATED','PREPARATION_PRESENT_REVIEW_REQUIRED'),('UNOBSERVABLE','PREPARATION_UNOBSERVABLE')):
            presence={k:'ABSENT' for k in P.PRESENCE};presence['PREPARATION']=state
            result=P.assess(data,pins,presence,timing());self.assertIn(code,result['blockers']);self.assertFalse(result['liveReady'])
    def test_arbitrary_presence_values_not_returned(self):
        data,pins=sources()
        for value in (None,False,0,True,'CANARY_URL_SECRET'):
            presence={k:'ABSENT' for k in P.PRESENCE};presence['READ_APPROVAL']=value
            result=P.assess(data,pins,presence,timing());self.assertIn('PRESENCE_UNOBSERVABLE',result['blockers']);self.assertNotIn('CANARY',json.dumps(result))
    def test_timing_is_archive_sample_not_real_turn_certification(self):
        result=P.timing_projection(timing());self.assertEqual('ARCHIVED_SAMPLE_OBSERVED',result['status']);self.assertEqual(44500,result['totalMs'])
        self.assertEqual('NOT_PROVEN',result['budgetVerdict']);self.assertEqual(20000,result['sharedTurnMs']);self.assertIsNone(result['perSdkGateMs']);self.assertIsNone(result['providerLatencyMs'])
        t=timing();t['gateSeconds']=[dict(phase=p,seconds=.001) for p in ('BEGIN','START','RUN','FINISH')];t['elapsedSeconds']=.01
        self.assertEqual('NOT_PROVEN',P.timing_projection(t)['budgetVerdict'])
    def test_timing_negative_nan_inf_bool_null_and_missing_are_unobservable(self):
        for value in (None,False,True,-1,0,float('nan'),float('inf'),'CANARY'):
            t=timing();t['gateSeconds'][1]['seconds']=value
            r=P.timing_projection(t);self.assertEqual('TIMING_UNOBSERVABLE',r['status']);self.assertNotIn('CANARY',json.dumps(r))
        self.assertEqual('TIMING_UNOBSERVABLE',P.timing_projection({})['status'])
    def test_timing_wrong_order_duplicate_and_inconsistent_total(self):
        for change in (lambda t:t['gateSeconds'].reverse(),lambda t:t['gateSeconds'][1].update(phase='BEGIN'),lambda t:t.update(elapsedSeconds=1),lambda t:t.update(elapsedSeconds=901)):
            t=timing();change(t);self.assertEqual('TIMING_UNOBSERVABLE',P.timing_projection(t)['status'])
    def test_millisecond_projection_rounds_up_and_input_is_unchanged(self):
        t=timing();t['gateSeconds'][1]['seconds']=.0001;copy=deepcopy(t)
        self.assertEqual(1,P.timing_projection(t)['phaseMs']['START']);self.assertEqual(copy,t)
    def test_fixed_path_public_allowlist_excludes_secrets_and_traversal(self):
        for rel in ('../secret','src/main/resources/application.properties','.env','target/arbitrary.json',*P.PRESENCE.values()):
            with patch.object(Path,'open',side_effect=AssertionError('NO_IO')):
                with self.assertRaises(P.Rejected):P._read(P.ROOT,rel,100)
        self.assertEqual(['READ_ONLY_INSPECTION_UNOBSERVABLE'],P.inspect_checkout(P.ROOT/'other')['blockers'])
    def test_presence_never_opens_approval_or_preparation_contents(self):
        path=P.ROOT/P.PRESENCE['READ_APPROVAL']
        with patch.object(P,'_fixed',return_value=path),patch.object(Path,'lstat',return_value=object()),patch.object(Path,'open',side_effect=AssertionError('NO_CONTENT')):
            self.assertEqual('PRESENT_UNVALIDATED',P._presence(P.ROOT,P.PRESENCE['READ_APPROVAL']))
        with patch.object(P,'_fixed',side_effect=PermissionError('CANARY')):self.assertEqual('UNOBSERVABLE',P._presence(P.ROOT,P.PRESENCE['READ_APPROVAL']))
        with patch.object(P,'_fixed',side_effect=FileNotFoundError()):self.assertEqual('ABSENT',P._presence(P.ROOT,P.PRESENCE['READ_APPROVAL']))
    def test_reparse_and_bounded_file_change_are_closed(self):
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaises(P.Rejected):P._fixed(P.ROOT,P.SOURCES['contract'])
        with self.assertRaises(P.Rejected):P._read(P.ROOT,P.SOURCES['contract'],1)
        with patch.object(P.os,'fstat',side_effect=OSError('CANARY')):
            with self.assertRaises(OSError):P._read(P.ROOT,P.SOURCES['contract'],P.MAX_SOURCE)
    def test_inventory_rejects_unreviewed_namespace(self):
        with patch.object(Path,'glob',return_value=iter(())):
            with self.assertRaises(P.Rejected):P._inventory(P.ROOT)
    def test_duplicate_json_and_nonfinite_constants_are_rejected(self):
        for raw in (b'{"x":1,"x":2}',b'{"x":NaN}',b'{"x":Infinity}'):
            with self.assertRaises(P.Rejected):P._decode(raw)
    def test_collector_unknown_exception_and_default_are_sanitized(self):
        with patch.object(P,'_inventory',side_effect=RuntimeError('CANARY_SECRET_URL')):
            self.assertNotIn('CANARY',json.dumps(P.inspect_checkout(P.ROOT)))
        out=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(out):self.assertEqual(0,P.main())
        self.assertEqual('V9_PREFLIGHT_DISABLED',json.loads(out.getvalue())['status'])


if __name__=='__main__':unittest.main()
