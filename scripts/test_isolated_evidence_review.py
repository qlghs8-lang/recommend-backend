"""Generated public releases only; no real release is mutated by these tests."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import isolated_evidence_contract as C
import isolated_evidence_build as B
import isolated_evidence_review as V
import test_isolated_evidence_build as Fixtures


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.fixture = Fixtures.BuildTests('test_seal_binds_exact_sources_copies_classpath_and_no_grant')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root = self.fixture.root
        self.result = self.fixture.build();self.release = self.root/self.result['location']
        self.put(self.root/B.PLAN,(self.release/'build-plan.json').read_bytes())
        self.pins = (self.result['manifestSha256'], C.sha((self.release/'build-plan.json').read_bytes()),
                     C.sha((self.release/'receipt.json').read_bytes()))
        self.root_patch = patch.object(V, 'ROOT', self.root);self.root_patch.start();self.addCleanup(self.root_patch.stop)
        self.fixture.compiler.reset_mock();self.fixture.git.reset_mock()

    def review(self, pins=None):return V.review(*(self.pins if pins is None else pins), enabled=True)

    def rejected(self, phase, pins=None):
        with self.assertRaisesRegex(V.Rejected, '^ISOLATED_REVIEW_'+phase+'$'):self.review(pins)

    def put(self, path, raw):Fixtures.put(path, raw)

    def edit_receipt(self, change):
        path = self.release/'receipt.json';value = C._decode(path.read_bytes());change(value)
        raw = C.encode(value);self.put(path, raw)
        return (*self.pins[:2], C.sha(raw))

    def test_default_disabled_and_cli_inert_without_io(self):
        with patch.object(V, 'guard') as guard:
            for enabled in (False, 1, 'true'):
                with self.assertRaises(V.Rejected):V.review(*self.pins, enabled=enabled)
            out = StringIO()
            with redirect_stdout(out):self.assertEqual(0,V.main())
            self.assertIn('ISOLATED_REVIEW_DISABLED',out.getvalue());guard.assert_not_called()

    def test_fresh_review_has_no_compiler_writes_or_execution_grant(self):
        before = B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL)
        with patch.object(B,'write',side_effect=AssertionError('write forbidden')), \
             patch.object(B,'build',side_effect=AssertionError('build forbidden')), \
             patch.object(B,'owned_store',side_effect=AssertionError('writer lock forbidden')):
            result = self.review()
        self.assertEqual('ISOLATED_RELEASE_FRESH_REVIEW_ONLY',result['status'])
        self.assertEqual(2,result['passes']);self.assertTrue(result['compilerReceiptMatches'])
        self.assertTrue(result['allMainJavaSetVerified']);self.assertEqual('NONE',result['executionAuthority'])
        for key in ('hashesCachedAcrossCalls','compiledFromSourcesVerified','dependencyClosureVerified',
                    'compilerExecuted','applicationStarted','readAuthorized','paidExecutionApproved','liveReady'):
            self.assertIs(result[key],False)
        self.fixture.compiler.assert_not_called();self.assertEqual(2,self.fixture.git.call_count)
        self.assertEqual(before,B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL))

    def test_bad_identity_pins_and_path_injection_rejected_before_read(self):
        with patch.object(V,'guard') as guard:
            for bad in ('../escape','A'*64,True,'a'*63):
                self.rejected('IDENTITY',(bad,*self.pins[1:]))
            guard.assert_not_called()

    def test_independent_metadata_pins_are_required(self):
        for index in (1,2):
            pins = list(self.pins);pins[index]='0'*64;self.rejected('METADATA',pins)
        raw=(self.release/'receipt.json').read_bytes();self.put(self.release/'receipt.json',raw+b' ')
        self.rejected('METADATA')

    def test_manifest_mutation_and_checkout_scope_grants_rejected(self):
        path=self.release/'manifest.json';original=path.read_bytes()
        for change in (lambda v:v.update(checkout='ECLIPSE'),lambda v:v.update(scope='EXTERNAL_RESEARCH_USAGE_V9'),
                       lambda v:v['authorization'].update(readAuthorized=True)):
            value=C._decode(original);change(value);raw=C.encode(value)
            self.put(path,raw);self.rejected('METADATA')
        self.put(path,original)

    def test_receipt_semantics_do_not_become_valid_by_repinning(self):
        original=(self.release/'receipt.json').read_bytes()
        for change in (lambda v:v.update(readAuthorized=0),lambda v:v.update(outcome='FAILED'),
                       lambda v:v.update(executionAuthority='RUN'),lambda v:v.update(writerSha256='0'*64),
                       lambda v:v.update(paidExecutionApproved=True),lambda v:v.update(extra='unknown'),
                       lambda v:v['inputCaptureAfter']['sources'].update({'pom.xml':'0'*64}),
                       lambda v:v['effectiveOptions'].append('-proc:none')):
            self.put(self.release/'receipt.json',original)
            self.rejected('RECEIPT',self.edit_receipt(change))

    def test_duplicate_receipt_fields_and_noncanonical_json_rejected(self):
        path=self.release/'receipt.json';original=path.read_bytes()
        raw=original[:-1]+b',"schemaVersion":1}';self.put(path,raw)
        self.rejected('METADATA',(*self.pins[:2],C.sha(raw)))
        raw=original+b' ';self.put(path,raw)
        self.rejected('RECEIPT',(*self.pins[:2],C.sha(raw)))

    def test_effective_argfile_must_equal_fixed_processor_and_classpath(self):
        self.put(self.release/'javac.args',b'"-proc:none"\n');self.rejected('METADATA')

    def test_current_source_change_and_added_main_java_rejected(self):
        path=self.root/'pom.xml';old=path.read_bytes();self.put(path,b'<changed/>');self.rejected('CURRENT_INPUTS')
        self.put(path,old);self.put(self.root/'src/main/java/New.java',b'new source');self.rejected('CURRENT_INPUTS')

    def test_current_main_source_removal_rejected(self):
        (self.root/'src/main/java/sample/Other.java').unlink();self.rejected('CURRENT_INPUTS')

    def test_current_jar_and_resource_changes_rejected(self):
        for path in (self.fixture.m2/B.PROCESSOR,self.root/'src/test/resources'/B.RESOURCE):
            old=path.read_bytes();self.put(path,b'changed');self.rejected('CURRENT_INPUTS');self.put(path,old)

    def test_current_jdk_change_or_added_file_rejected(self):
        path=self.fixture.jdk/'lib/modules';old=path.read_bytes()
        self.put(path,b'changed');self.rejected('CURRENT_INPUTS');self.put(path,old)
        self.put(self.fixture.jdk/'extra.dll',b'extra');self.rejected('CURRENT_INPUTS')

    def test_local_plan_drift_rejected_even_with_intact_release(self):
        self.put(self.root/B.PLAN,b'{}')
        self.rejected('METADATA')

    def test_copied_source_class_jar_resource_drift_rejected(self):
        for name in ('inputs/pom.xml','classes/'+C.MAIN_CLASS,'dependencies/'+B.PROCESSOR,'resources/'+B.RESOURCE):
            path=self.release/name;old=path.read_bytes();self.put(path,b'changed');self.rejected('SNAPSHOT');self.put(path,old)

    def test_extra_missing_file_and_empty_directory_rejected(self):
        extra=self.release/'classes/Extra.class';self.put(extra,b'extra');self.rejected('SNAPSHOT');extra.unlink()
        path=self.release/'resources'/B.RESOURCE;old=path.read_bytes();path.unlink();self.rejected('SNAPSHOT');self.put(path,old)
        (self.release/'unexpected-empty').mkdir();self.rejected('SNAPSHOT')

    def test_owner_lock_and_unknown_store_entries_rejected(self):
        store=self.root/'.ai-evidence';owner=store/'owner.json';old=owner.read_bytes()
        self.put(owner,C.encode({'scope':'WRONG'}));self.rejected('STORE');self.put(owner,old)
        for path in (store/'writer.lock',store/'unknown.json'):
            self.put(path,b'unknown');self.rejected('STORE');path.unlink()

    def test_wrong_classpath_order_rejected_even_if_plan_rehashed(self):
        path=self.release/'build-plan.json';value=C._decode(path.read_bytes());value['dependencies'].reverse()
        raw=C.encode(value);self.put(path,raw);self.put(self.root/B.PLAN,raw)
        self.rejected('METADATA',(self.pins[0],C.sha(raw),self.pins[2]))

    def test_two_passes_detect_current_input_change_between_passes(self):
        real=V.snapshot;calls=[]
        def snapshot(*args):
            result=real(*args);calls.append(1)
            if len(calls)==1:self.put(self.root/'pom.xml',b'changed between passes')
            return result
        with patch.object(V,'snapshot',side_effect=snapshot):self.rejected('CURRENT_INPUTS')

    def test_second_call_rehashes_after_mutation(self):
        self.review();self.put(self.release/'resources'/B.RESOURCE,b'changed after first call');self.rejected('SNAPSHOT')

    def test_time_and_size_limits_fail_closed(self):
        with patch.object(V,'MAX_SECONDS',-1):self.rejected('TIMEOUT')
        with patch.dict(C.CAPS,source=4):self.rejected('CURRENT_INPUTS')
        with patch.object(C,'MAX_TOTAL',8):self.rejected('CURRENT_INPUTS')

    def test_reparse_and_case_alias_are_rejected(self):
        path=self.release/'receipt.json';original=Path.lstat
        def fake(p,*args,**kwargs):
            value=original(p,*args,**kwargs)
            return SimpleNamespace(st_mode=value.st_mode,st_file_attributes=0x400) if p==path else value
        with patch.object(Path,'lstat',fake):self.rejected('METADATA')
        value=C._decode((self.release/'build-plan.json').read_bytes())
        item=deepcopy(value['dependencies'][0]);item['name']=item['name'].upper().replace('.JAR','.jar')
        value['dependencies'].append(item);raw=C.encode(value);self.put(self.release/'build-plan.json',raw)
        self.rejected('METADATA',(self.pins[0],C.sha(raw),self.pins[2]))

    def test_private_canary_and_shared_ide_outputs_are_not_inputs(self):
        canary=b'PRIVATE_FIXTURE_CANARY_DO_NOT_EXECUTE'
        self.put(self.root/'.env',canary);self.put(self.root/'src/main/resources/application.properties',canary)
        self.put(self.root/'target/classes/Extra.class',canary);self.put(self.root/'target/test-classes/Extra.class',canary)
        original=V.read
        def read(path,*args):
            self.assertNotIn(path.name,('.env','application.properties'));return original(path,*args)
        with patch.object(V,'read',side_effect=read):result=self.review()
        self.assertNotIn(canary.decode(),str(result));self.fixture.compiler.assert_not_called()

    def test_git_exclusion_failure_and_sanitized_errors(self):
        self.fixture.git.side_effect=ValueError('PRIVATE_CANARY')
        self.rejected('GIT')


if __name__=='__main__':unittest.main()
