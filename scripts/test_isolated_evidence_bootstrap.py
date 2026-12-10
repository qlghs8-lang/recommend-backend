"""Mocked orchestration plus real, public Java initialization/loading canaries."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import os
import shutil
import unittest
import uuid
import zipfile
from unittest.mock import patch

import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V
import isolated_evidence_bootstrap as S
import test_isolated_evidence_build as Fixtures


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture=Fixtures.BuildTests('test_seal_binds_exact_sources_copies_classpath_and_no_grant')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root;self.built=self.fixture.build();self.release=self.root/self.built['location']
        source=(S.ROOT/S.SOURCE).read_bytes();Fixtures.put(self.root/S.SOURCE,source)
        self.pins=(self.built['manifestSha256'],C.sha((self.release/'build-plan.json').read_bytes()),
                   C.sha((self.release/'receipt.json').read_bytes()),C.sha(source))
        for module in (S,V):
            p=patch.object(module,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        p=patch.object(V,'review',return_value=dict(status='REVIEW_FIXTURE',executionAuthority='NONE'))
        self.review=p.start();self.addCleanup(p.stop)
        p=patch.object(S,'compile_probe',side_effect=self.compile);self.compiler=p.start();self.addCleanup(p.stop)
        p=patch.object(S,'launch_probe',side_effect=self.launch);self.java=p.start();self.addCleanup(p.stop)

    def compile(self,run,raw):
        Fixtures.put(run/'IsolatedBootstrap.java',raw)
        for name in S.PROBE_CLASSES:Fixtures.put(run/'probe-classes'/name,b'PUBLIC_PROBE_FIXTURE')
        return B.hashes(B.tree(run/'probe-classes'),C.CAPS['classes'],4*1024*1024)

    def launch(self,run,release):
        value=dict(schemaVersion=1,status='ISOLATED_BOOTSTRAP_METADATA_ONLY',applicationClassesLoaded=1,
                   dependencyAnchorsLoaded=5,mainSignatureVerified=True,explicitOriginsVerified=True,
                   applicationInitializationRequested=False,mainInvoked=False)
        Fixtures.put(run/'probe-result.json',C.encode(value));return value

    def smoke(self,pins=None):return S.smoke(*(self.pins if pins is None else pins),enabled=True)

    def rejected(self,phase,pins=None):
        with self.assertRaisesRegex(S.Rejected,'^ISOLATED_BOOTSTRAP_'+phase+'$'):self.smoke(pins)

    def test_default_disabled_and_cli_cannot_enable(self):
        for enabled in (False,1,'true'):
            with self.assertRaises(S.Rejected):S.smoke(*self.pins,enabled=enabled)
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,S.main())
        self.assertIn('ISOLATED_BOOTSTRAP_DISABLED',out.getvalue());self.review.assert_not_called()

    def test_success_pre_post_review_no_authority_and_release_unchanged(self):
        before=B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL)
        result=self.smoke();self.assertEqual(2,self.review.call_count)
        self.assertEqual(result['preReview'],result['postReview']);self.assertEqual('NONE',result['executionAuthority'])
        for key in ('applicationStarted','readAuthorized','paidExecutionApproved','liveReady'):self.assertIs(result[key],False)
        self.assertFalse(result['javaProbe']['mainInvoked']);self.assertFalse(result['javaProbe']['applicationInitializationRequested'])
        self.assertEqual(before,B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL))
        self.assertTrue((self.root/result['run']/'result.json').is_file())

    def test_bad_probe_pin_and_paths_rejected_before_review(self):
        self.rejected('IDENTITY',(*self.pins[:3],'0'*64))
        self.rejected('IDENTITY',('../escape',*self.pins[1:]));self.review.assert_not_called()

    def test_pre_review_failure_prevents_all_child_execution(self):
        self.review.side_effect=V.Rejected('PRIVATE_CANARY');self.rejected('PRE_REVIEW')
        self.compiler.assert_not_called();self.java.assert_not_called()
        self.assertFalse((self.root/S.WORK/'runs').exists())

    def test_compile_failure_still_performs_post_review(self):
        self.compiler.side_effect=ValueError('PRIVATE_CANARY');self.rejected('COMPILE_PROBE')
        self.assertEqual(2,self.review.call_count);self.java.assert_not_called()

    def test_java_timeout_still_performs_post_review(self):
        self.java.side_effect=S.Rejected('ISOLATED_BOOTSTRAP_CHILD_TIMEOUT');self.rejected('CHILD_TIMEOUT')
        self.assertEqual(2,self.review.call_count)

    def test_post_review_failure_never_writes_success(self):
        self.review.side_effect=[dict(status='REVIEW_FIXTURE',executionAuthority='NONE'),V.Rejected('changed')]
        self.rejected('POST_REVIEW')
        self.assertFalse(list((self.root/S.WORK/'runs').glob('*/result.json')))

    def test_child_type_and_unknown_fields_do_not_pass(self):
        def invalid(run,release):
            value=self.launch(run,release);value['mainInvoked']=0;return value
        self.java.side_effect=invalid;self.rejected('JAVA_PROBE')

    def test_compiled_probe_or_lists_drift_rejected(self):
        def invalid(run,release):
            value=self.launch(run,release);Fixtures.put(run/'probe-classes/IsolatedBootstrap.class',b'changed');return value
        self.java.side_effect=invalid;self.rejected('JAVA_PROBE')

    def test_probe_source_drift_prevents_launch(self):
        def changed(run,raw):
            value=self.compile(run,raw);Fixtures.put(self.root/S.SOURCE,b'changed');return value
        self.compiler.side_effect=changed;self.rejected('POST_REVIEW');self.java.assert_not_called()

    def test_child_environment_timeout_and_output_contract(self):
        with patch.dict(os.environ,JAVA_TOOL_OPTIONS='PRIVATE',JDK_JAVA_OPTIONS='PRIVATE',CLASSPATH='PRIVATE'), \
             patch.object(S.subprocess,'run',return_value=SimpleNamespace(returncode=0)) as run:
            S.child(['PUBLIC_FIXTURE'],self.root,30)
            args,kw=run.call_args;self.assertNotIn('shell',kw);self.assertEqual(30,kw['timeout'])
            self.assertEqual(S.subprocess.DEVNULL,kw['stdout']);self.assertEqual(S.subprocess.DEVNULL,kw['stderr'])
            for key in ('JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','CLASSPATH','PATH'):self.assertNotIn(key,kw['env'])
        with patch.object(S.subprocess,'run',side_effect=S.subprocess.TimeoutExpired('fixture',30)):
            with self.assertRaisesRegex(S.Rejected,'CHILD_TIMEOUT'):S.child(['PUBLIC_FIXTURE'],self.root,30)


class RealJavaProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base=S.ROOT/'target/ibj'/uuid.uuid4().hex[:12];cls.base.mkdir(parents=True)
        cls.probe=cls.base/'probe';cls.probe.mkdir()
        cls.probe_hashes=S.compile_probe(cls.probe,(S.ROOT/S.SOURCE).read_bytes())
        cls.sources=cls.base/'source';cls.apps=cls.base/'app';cls.deps=cls.base/'deps'
        cls.apps.mkdir();cls.deps.mkdir();sources=[]
        guard='static { if (!Boolean.getBoolean("fixture.allow.initialization")) throw new AssertionError(); }'
        cls.main='com.example.recommend.RecommendApplication';cls.names=[cls.main,'sample.Extra']
        anchors=['org.springframework.boot.SpringApplication','org.springframework.boot.autoconfigure.SpringBootApplication',
                 'jakarta.persistence.Entity','com.openai.client.OpenAIClient','io.jsonwebtoken.Jwts']
        for name in cls.names+anchors:
            package,simple=name.rsplit('.',1)
            main='public static void main(String[] args) { throw new AssertionError(); }' if name==cls.main else ''
            p=cls.sources/(name.replace('.','/')+'.java');Fixtures.put(p,('package '+package+'; public class '+simple+' {'+guard+main+'}').encode())
            sources.append(p)
        S.child([str(B.JDK/'bin/javac.exe'),'--release','17','-proc:none','-d',str(cls.deps),*[str(p) for p in sources]],cls.base,30)
        for name in cls.names:
            path=name.replace('.','/')+'.class';Fixtures.put(cls.apps/path,(cls.deps/path).read_bytes());(cls.deps/path).unlink()

    def setUp(self):
        self.run=self.base/uuid.uuid4().hex[:8];self.run.mkdir()
        self.release=self.run/'release';self.release.mkdir();shutil.copytree(self.apps,self.release/'classes')
        (self.release/'dependencies').mkdir()
        self.make_jar(self.release/'dependencies/public.jar')
        Fixtures.put(self.run/'class-names.txt',('\n'.join(self.names)+'\n').encode())
        Fixtures.put(self.run/'jar-names.txt',b'public.jar\n')

    def make_jar(self,path,omit=None,manifest=None,index=None):
        with zipfile.ZipFile(path,'w') as jar:
            for p in self.deps.rglob('*.class'):
                name=p.relative_to(self.deps).as_posix()
                if name!=omit:jar.writestr(name,p.read_bytes())
            if manifest is not None:jar.writestr('META-INF/MANIFEST.MF',manifest)
            if index is not None:jar.writestr('META-INF/INDEX.LIST',index)

    def invoke(self,ambient=None):
        cp=str(self.probe/'probe-classes')+(os.pathsep+str(ambient) if ambient else '')
        S.child([str(B.JDK/'bin/java.exe'),'-Xmx256m','-classpath',cp,'IsolatedBootstrap',str(self.release),
                 str(self.run/'class-names.txt'),str(self.run/'jar-names.txt'),str(self.run/'probe-result.json')],self.run,30)
        return C._decode((self.run/'probe-result.json').read_bytes())

    def test_real_jvm_loads_all_without_initializers_or_main(self):
        result=self.invoke();self.assertEqual(2,result['applicationClassesLoaded'])
        self.assertTrue(result['mainSignatureVerified']);self.assertFalse(result['mainInvoked'])
        self.assertFalse(result['applicationInitializationRequested'])

    def test_initialization_canary_negative_control_is_active(self):
        with self.assertRaises(S.Rejected):
            S.child([str(B.JDK/'bin/java.exe'),'-classpath',str(self.release/'classes'),self.main],self.run,30)
        self.assertFalse((self.run/'probe-result.json').exists())

    def test_missing_dependency_does_not_fall_back_to_ambient_manifest_or_index(self):
        external=self.run/'external.jar';self.make_jar(external)
        self.make_jar(self.release/'dependencies/public.jar',omit='com/openai/client/OpenAIClient.class',
                      manifest=('Manifest-Version: 1.0\r\nClass-Path: '+external.as_uri()+'\r\n\r\n').encode(),
                      index=b'JarIndex-Version: 1.0\n\n../external.jar\ncom/openai/client\n')
        with self.assertRaises(S.Rejected):self.invoke(ambient=external)

    def test_existing_jar_index_and_classpath_do_not_expand_loader(self):
        self.make_jar(self.release/'dependencies/public.jar',manifest=b'Manifest-Version: 1.0\r\nClass-Path: missing.jar\r\n\r\n',
                      index=b'JarIndex-Version: 1.0\n\nmissing.jar\nelsewhere\n')
        self.assertTrue(self.invoke()['explicitOriginsVerified'])

    def test_missing_application_class_is_rejected(self):
        (self.release/'classes/sample/Extra.class').unlink()
        with self.assertRaises(S.Rejected):self.invoke()

    def test_wrong_main_signature_is_rejected(self):
        p=self.run/'src/com/example/recommend/RecommendApplication.java'
        Fixtures.put(p,b'package com.example.recommend; public class RecommendApplication { public void main(String[] args) {} }')
        S.child([str(B.JDK/'bin/javac.exe'),'--release','17','-proc:none','-d',str(self.release/'classes'),str(p)],self.run,30)
        with self.assertRaises(S.Rejected):self.invoke()

    def test_application_cannot_impersonate_dependency_jar_origin(self):
        name='com/openai/client/OpenAIClient.class';Fixtures.put(self.release/'classes'/name,(self.deps/name).read_bytes())
        Fixtures.put(self.run/'class-names.txt',('\n'.join([*self.names,'com.openai.client.OpenAIClient'])+'\n').encode())
        with self.assertRaises(S.Rejected):self.invoke()

    def test_traversal_in_jar_list_is_rejected(self):
        Fixtures.put(self.run/'jar-names.txt',b'../outside.jar\n')
        with self.assertRaises(S.Rejected):self.invoke()


if __name__=='__main__':unittest.main()
