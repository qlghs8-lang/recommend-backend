"""Mock orchestration and real ZIP-boundary negatives; real H2 run is separate."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import os
import unittest
import uuid
import zipfile
from unittest.mock import patch
import isolated_chat_smoke as S
import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V
import test_isolated_evidence_build as Fixtures


class ChatSmokeTests(unittest.TestCase):
    def setUp(self):
        self.fixture=Fixtures.BuildTests('test_seal_binds_exact_sources_copies_classpath_and_no_grant')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root;built=self.fixture.build();self.release=self.root/built['location']
        source=(S.ROOT/S.SOURCE).read_bytes();Fixtures.put(self.root/S.SOURCE,source)
        self.pins=(built['manifestSha256'],C.sha((self.release/'build-plan.json').read_bytes()),
                   C.sha((self.release/'receipt.json').read_bytes()),C.sha(source))
        for module in (S,V):
            p=patch.object(module,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        for name,value in (('review',dict(status='SYNTHETIC_REVIEW',executionAuthority='NONE')),):
            p=patch.object(V,name,return_value=value);self.review=p.start();self.addCleanup(p.stop)
        p=patch.object(S,'jar_boundary',return_value=13);self.boundary=p.start();self.addCleanup(p.stop)
        p=patch.object(S,'execute',side_effect=self.execute);self.executor=p.start();self.addCleanup(p.stop)

    def execute(self,run,release,value,source):
        Fixtures.put(run/'IsolatedChatSmoke.java',source)
        return {'SYNTHETIC_HARNESS.class':'a'*64}

    def smoke(self,pins=None):return S.smoke(*(self.pins if pins is None else pins),enabled=True)
    def rejected(self,phase):
        with self.assertRaisesRegex(S.Rejected,'^ISOLATED_CHAT_'+phase+'$'):self.smoke()

    def test_disabled_cli_and_api_have_no_effects(self):
        for flag in (False,1,'true'):
            with self.assertRaises(S.Rejected):S.smoke(*self.pins,enabled=flag)
        out=StringIO()
        with redirect_stdout(out):S.main()
        self.assertIn('ISOLATED_CHAT_DISABLED',out.getvalue());self.review.assert_not_called()

    def test_success_preserves_release_and_grants_no_authority(self):
        before=B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL);result=self.smoke()
        self.assertEqual(2,self.review.call_count);self.assertEqual(result['preReview'],result['postReview'])
        self.assertEqual('NONE',result['executionAuthority']);self.assertEqual(0,result['actualExternalCalls'])
        for key in ('serviceDatabaseAccessed','serverStarted','readAuthorized','paidExecutionApproved','liveReady'):
            self.assertIs(result[key],False)
        self.assertEqual(before,B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL))

    def test_wrong_harness_pin_prevents_reader(self):
        with self.assertRaisesRegex(S.Rejected,'IDENTITY'):self.smoke((*self.pins[:3],'0'*64))
        self.review.assert_not_called()

    def test_pre_review_failure_prevents_java(self):
        self.review.side_effect=ValueError('PRIVATE_CANARY');self.rejected('PRE_REVIEW');self.executor.assert_not_called()

    def test_boundary_failure_prevents_java(self):
        self.boundary.side_effect=ValueError('outside jar');self.rejected('PREPARE');self.executor.assert_not_called()

    def test_java_failure_and_timeout_still_run_post_review(self):
        self.executor.side_effect=ValueError('PRIVATE_CANARY');self.rejected('JAVA');self.assertEqual(2,self.review.call_count)
        self.review.reset_mock();self.executor.side_effect=S.Rejected('ISOLATED_CHAT_CHILD_TIMEOUT')
        self.rejected('CHILD_TIMEOUT');self.assertEqual(2,self.review.call_count)

    def test_post_review_drift_or_source_change_does_not_write_success(self):
        self.review.side_effect=[dict(status='A'),dict(status='B')];self.rejected('POST_REVIEW')
        self.assertFalse(list((self.root/S.WORK/'runs').glob('*/result.json')))

    def test_result_types_are_strict(self):
        wrong=dict(S.EXPECTED,serverStarted=0)
        with self.assertRaises(C.Rejected):C.exact(wrong,S.EXPECTED)

    def test_environment_timeout_and_nonzero_exit(self):
        with patch.dict(os.environ,JAVA_TOOL_OPTIONS='PRIVATE',JDK_JAVA_OPTIONS='PRIVATE',CLASSPATH='PRIVATE'), \
             patch.object(S.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
            S.child(['PUBLIC_FIXTURE'],self.root,60);args,kw=run.call_args
            self.assertEqual(60,kw['timeout']);self.assertNotIn('shell',kw)
            self.assertEqual(S.subprocess.DEVNULL,kw['stderr'])
            for name in ('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH','PATH'):self.assertNotIn(name,kw['env'])
        with patch.object(S.subprocess,'run',return_value=SimpleNamespace(returncode=2)):
            with self.assertRaises(S.Rejected):S.child(['PUBLIC_FIXTURE'],self.root,60)


class JarBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.root=S.ROOT/'target/icj'/uuid.uuid4().hex[:12];self.root.mkdir(parents=True)
        (self.root/'dependencies').mkdir()

    def check(self,manifest=b'Manifest-Version: 1.0\r\n\r\n',index=None):
        path=self.root/'dependencies/public.jar'
        with zipfile.ZipFile(path,'w') as jar:
            jar.writestr('META-INF/MANIFEST.MF',manifest)
            if index is not None:jar.writestr('META-INF/INDEX.LIST',index)
        return S.jar_boundary(self.root,dict(dependencies=[dict(name='public.jar')]))

    def test_plain_and_self_index_are_accepted(self):
        self.assertEqual(0,self.check());self.assertEqual(1,self.check(index=b'JarIndex-Version: 1.0\n\npublic.jar\npublic/package\n'))

    def test_manifest_classpath_extension_and_folded_case_are_rejected(self):
        for raw in (b'Class-Path: ../external.jar\r\n',b'cLaSs-PaTh: exter\r\n nal.jar\r\n',b'Extension-List: external\r\n'):
            with self.assertRaises(S.Rejected):self.check(manifest=b'Manifest-Version: 1.0\r\n'+raw+b'\r\n')

    def test_index_cannot_reference_parent_or_another_jar(self):
        for name in ('../public.jar','other.jar','file:///outside.jar'):
            with self.assertRaises(S.Rejected):self.check(index=('JarIndex-Version: 1.0\n\n'+name+'\npkg\n').encode())

    def test_metadata_size_is_bounded(self):
        with self.assertRaises(S.Rejected):self.check(manifest=b'x'*(256*1024+1))


if __name__=='__main__':unittest.main()
