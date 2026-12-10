"""Synthetic writer failures and ownership checks; real javac is run separately."""
from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import os
import unittest
import uuid
from unittest.mock import patch

import isolated_evidence_contract as C
import isolated_evidence_build as B

REAL_COMPILE = B.compile_java


def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True);path.write_bytes(raw)


class BuildTests(unittest.TestCase):
    def setUp(self):
        # Keep this synthetic checkout short enough for Windows' path limit.
        self.base = B.ROOT/'target/ibf'/uuid.uuid4().hex[:12]
        self.root = self.base/'checkout';self.jdk = self.base/'jdk';self.m2 = self.base/'m2'
        self.root.mkdir(parents=True)
        put(self.root/C.MAIN_SOURCE, b'public fixture main')
        put(self.root/'src/main/java/sample/Other.java', b'public fixture other')
        put(self.root/'pom.xml', b'<project/>')
        for name in B.PYTHON_INPUTS:
            put(self.root/name, (B.ROOT/name).read_bytes())
        put(self.root/'src/test/resources'/B.RESOURCE, b'{"syntheticOnly":true}')
        self.tools = {n: b'PUBLIC_JDK_FIXTURE_'+n.encode() for n in
                      ('bin/java.exe', 'bin/javac.exe', 'lib/modules', 'lib/ct.sym', 'release')}
        for n, raw in self.tools.items():put(self.jdk/n, raw)
        for n in (B.PROCESSOR, 'public/other.jar'):put(self.m2/n, b'PUBLIC_JAR_'+n.encode())
        self.plan = dict(schemaVersion=1, scope=B.SCOPE, sourcePolicy='ALL_MAIN_JAVA_PLUS_POM_AND_BUILD_VALIDATORS',
                         resources=[B.RESOURCE], processor=B.PROCESSOR,
                         dependencies=[dict(name=n, sha256=C.sha((self.m2/n).read_bytes())) for n in (B.PROCESSOR, 'public/other.jar')],
                         jdkFiles={n:C.sha(raw) for n,raw in self.tools.items()})
        self.stack = ExitStack();self.addCleanup(self.stack.close)
        for target, value in (('ROOT', self.root), ('JDK', self.jdk), ('M2', self.m2), ('CHECKOUTS', {self.root:'WORKING'})):
            self.stack.enter_context(patch.object(B, target, value))
        self.git = self.stack.enter_context(patch.object(B, 'git_excluded'))
        self.compiler = self.stack.enter_context(patch.object(B, 'compile_java', side_effect=self.fake_compile))

    def fake_compile(self, stage):
        put(stage/'classes'/C.MAIN_CLASS, b'\xca\xfe\xba\xbe\x00\x00\x00\x3dPUBLIC_FIXTURE')
        return 0.01

    def build(self, plan=None):
        raw = C.encode(self.plan if plan is None else plan)
        return B.build(raw, C.sha(raw), enabled=True)

    def rejected(self, phase, plan=None):
        with self.assertRaisesRegex(B.Rejected, '^ISOLATED_BUILD_'+phase+'$'):self.build(plan)

    def test_default_disabled_has_no_io_and_cli_cannot_enable(self):
        with patch.object(B, 'capture') as capture:
            with self.assertRaises(B.Rejected):B.build(b'', 'x')
            with self.assertRaises(B.Rejected):B.build(b'', 'x', enabled=1)
            out = StringIO()
            with redirect_stdout(out):self.assertEqual(0, B.main())
            self.assertIn('ISOLATED_BUILD_DISABLED', out.getvalue());capture.assert_not_called()

    def test_seal_binds_exact_sources_copies_classpath_and_no_grant(self):
        result = self.build();release = self.root/result['location']
        self.assertEqual(2, result['mainSources']);self.assertFalse(result['liveReady'])
        self.assertFalse(result['dependencyResolutionVerified']);self.assertFalse(result['applicationStarted'])
        value = C._decode((release/'manifest.json').read_bytes())
        C._manifest(C.encode(value), result['manifestSha256'], 'WORKING')
        receipt = C._decode((release/'receipt.json').read_bytes())
        self.assertEqual('NONE', receipt['executionAuthority'])
        self.assertEqual(receipt['inputCaptureBefore'], receipt['inputCaptureAfter'])
        self.assertEqual(C.AUTHORIZATION, value['authorization'])
        self.assertEqual(B.OPTIONS, receipt['effectiveOptions'])
        self.assertFalse((self.root/'.ai-evidence/writer.lock').exists())
        self.assertEqual([], list((self.root/'.ai-evidence/staging').iterdir()))
        self.assertIn('-processorpath', (release/'javac.args').read_text())
        self.assertNotIn(str(self.root), (release/'javac.args').read_text())
        self.assertEqual(2, self.git.call_count)

    def test_plan_rejects_tampering_alias_path_processor_and_types(self):
        edits = (lambda p:p.update(schemaVersion=True), lambda p:p.update(processor='other/processor.jar'),
                 lambda p:p['dependencies'][0].update(name='../escape.jar'),
                 lambda p:p['dependencies'].append(deepcopy(p['dependencies'][0])),
                 lambda p:p.update(resources=['application.properties']),
                 lambda p:p.update(scope='EXTERNAL_RESEARCH_USAGE_V9'))
        for edit in edits:
            value = deepcopy(self.plan);edit(value);self.rejected('INPUTS', value)
        self.compiler.assert_not_called();self.assertFalse((self.root/'.ai-evidence').exists())

    def test_unexpected_and_missing_jdk_files_rejected(self):
        put(self.jdk/'extra.dll', b'unexpected');self.rejected('INPUTS')
        (self.jdk/'extra.dll').unlink();(self.jdk/'lib/modules').unlink();self.rejected('INPUTS')

    def test_jar_bytes_and_size_bound_rejected_before_store(self):
        put(self.m2/B.PROCESSOR, b'changed');self.rejected('INPUTS')
        with patch.dict(C.CAPS, dependencies=8):self.rejected('INPUTS')
        self.assertFalse((self.root/'.ai-evidence').exists())

    def test_all_main_source_set_and_resource_drift_during_compile_rejected(self):
        def changed(stage):
            self.fake_compile(stage);put(self.root/'src/main/java/New.java', b'added');return 0.01
        self.compiler.side_effect = changed;self.rejected('COMPILER')
        self.assertEqual([], list((self.root/'.ai-evidence/releases').iterdir()))
        self.assertFalse((self.root/'.ai-evidence/writer.lock').exists())

    def test_copied_input_mutation_rejected_at_seal(self):
        def changed(stage):
            self.fake_compile(stage);put(stage/'inputs/pom.xml', b'changed');return 0.01
        self.compiler.side_effect = changed;self.rejected('SEAL')

    def test_compiler_failure_and_timeout_never_publish(self):
        self.compiler.side_effect = B.Rejected('ISOLATED_BUILD_COMPILER_TIMEOUT')
        self.rejected('COMPILER_TIMEOUT')
        self.assertEqual([], list((self.root/'.ai-evidence/releases').iterdir()))
        stages = list((self.root/'.ai-evidence/staging').iterdir());self.assertEqual(1, len(stages))
        self.assertFalse((stages[0]/'manifest.json').exists())

    def test_duplicate_release_never_overwrites_and_keeps_failed_stage(self):
        result = self.build();release = self.root/result['location']
        before = B.hashes(B.tree(release), C.CAPS['dependencies'], C.MAX_TOTAL)
        self.rejected('SEAL')
        self.assertEqual(before, B.hashes(B.tree(release), C.CAPS['dependencies'], C.MAX_TOTAL))
        self.assertEqual(1, len(list((self.root/'.ai-evidence/staging').iterdir())))

    def test_concurrent_writer_stale_lock_and_wrong_owner_fail_closed(self):
        with B.owned_store(self.root) as store:
            token = (store/'writer.lock').read_bytes()
            self.rejected('STORE');self.assertEqual(token, (store/'writer.lock').read_bytes())
        put(store/'writer.lock', b'stale');self.rejected('STORE')
        (store/'writer.lock').unlink();put(store/'owner.json', C.encode(dict(scope='WRONG')))
        self.rejected('STORE')

    def test_extra_class_empty_directory_or_non_java_output_rejected(self):
        def changed(stage):
            self.fake_compile(stage);(stage/'unexpected-empty').mkdir();return 0.01
        self.compiler.side_effect = changed;self.rejected('SEAL')

    def test_classpath_reordering_changes_manifest_identity(self):
        first = self.build();self.plan['dependencies'].reverse();second = self.build()
        self.assertNotEqual(first['manifestSha256'], second['manifestSha256'])

    def test_private_configuration_is_not_read_or_copied(self):
        canary = b'PRIVATE_FIXTURE_CANARY_NEVER_RUN'
        put(self.root/'src/main/resources/application.properties', canary)
        put(self.root/'.env', canary)
        result = self.build();release = self.root/result['location']
        self.assertFalse(any('application.properties' in n or '.env' in n for n in B.tree(release)))
        self.assertNotIn(canary.decode(), str(result))

    def test_reparse_attribute_rejected_before_read(self):
        path = self.root/'pom.xml';original = Path.lstat
        def fake(p, *args, **kwargs):
            value = original(p, *args, **kwargs)
            return SimpleNamespace(st_mode=value.st_mode, st_file_attributes=0x400) if p == path else value
        with patch.object(Path, 'lstat', fake):
            with self.assertRaises(B.Rejected):B.safe(path)

    def test_git_exclusion_required_and_compiler_environment_stripped(self):
        self.git.side_effect = B.Rejected('not ignored');self.rejected('STORE');self.compiler.assert_not_called()
        with patch.dict(os.environ, JAVA_TOOL_OPTIONS='PRIVATE', JDK_JAVA_OPTIONS='PRIVATE', CLASSPATH='PRIVATE'):
            env = B.environment();self.assertNotIn('JAVA_TOOL_OPTIONS', env);self.assertNotIn('JDK_JAVA_OPTIONS', env)
            self.assertNotIn('CLASSPATH', env);self.assertNotIn('PATH', env)

    def test_real_subprocess_contract_has_timeout_no_shell_and_no_app_launch(self):
        with patch.object(B.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as run:
            REAL_COMPILE(self.root)
            args, kwargs = run.call_args
            self.assertEqual([str(self.jdk/'bin/javac.exe'), '@javac.args'], args[0])
            self.assertEqual(120, kwargs['timeout']);self.assertNotIn('shell', kwargs)
            self.assertEqual(B.subprocess.DEVNULL, kwargs['stderr'])
        with patch.object(B.subprocess, 'run', return_value=SimpleNamespace(returncode=1)):
            with self.assertRaises(B.Rejected):REAL_COMPILE(self.root)
        with patch.object(B.subprocess, 'run', side_effect=B.subprocess.TimeoutExpired('javac', 120)):
            with self.assertRaisesRegex(B.Rejected, 'COMPILER_TIMEOUT'):REAL_COMPILE(self.root)

    def test_jdk_and_resource_mutation_during_compile_rejected(self):
        for path in (self.jdk/'lib/modules', self.root/'src/test/resources'/B.RESOURCE):
            old = path.read_bytes()
            def changed(stage):
                self.fake_compile(stage);put(path, b'changed');return 0.01
            self.compiler.side_effect = changed;self.rejected('COMPILER');put(path, old)

    def test_bad_class_header_and_bytecode_version_never_seal(self):
        for raw in (b'NOT_A_CLASS', b'\xca\xfe\xba\xbe\x00\x00\x00\x41OTHER_JDK'):
            def changed(stage):
                put(stage/'classes'/C.MAIN_CLASS, raw);return 0.01
            self.compiler.side_effect = changed;self.rejected('SEAL')


if __name__ == '__main__':
    unittest.main()
