"""Command capture and real immutable Java main, always outside canonical cwd.

Correct modes must reach the frozen canonical-path rejection before its first
Python child, configuration loader, account phase, or application starts.
No operational approval or private configuration is read by this suite.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import external_research_usage_driver_launch as launch

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'target/external-driver-launch-contract-20261204'
V7_WORK = ROOT / 'target/external-research-usage-v7-work-20261203'
INDEX_SHA = '28fb037029e1c35260878b1b091526b692766e103720d4dca859d81226bd3e9b'
CANARY = 'private-launch-canary-do-not-echo'


def sha(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(chunk)
    return value.hexdigest()


class CommandTests(unittest.TestCase):
    def test_two_modes_keep_property_and_driver_paired(self):
        cp = (str(ROOT / 'target/public classes'), str(ROOT / 'target/public.jar'))
        for mode in sorted(launch.MODES):
            self.assertEqual(('java', '-Dexternal.research.usage.v7.run=' + mode,
                              '-cp', os.pathsep.join(cp), launch.DRIVER_CLASS), launch.command(mode, cp))

    def test_unknown_and_non_string_modes_are_closed(self):
        for mode in (None, False, True, 0, 1, '', 'OFFLINE', 'READ_ONLY', CANARY, [], {}):
            with self.assertRaisesRegex(launch.LaunchContractError, '^DRIVER_LAUNCH_MODE$'):
                launch.command(mode, (str(ROOT),))

    def test_classpath_shape_and_argument_injection_are_closed(self):
        for cp in (None, False, str(ROOT), [str(ROOT)], (), (False,),
                   ('relative',), (str(ROOT) + os.pathsep + CANARY,),
                   (str(ROOT) + '\n' + CANARY,), (str(ROOT) + '\0' + CANARY,),
                   (str(ROOT) + '\r' + CANARY,), (str(ROOT),) * 257,
                   (str(ROOT) + 'x' * 4097,)):
            with self.assertRaisesRegex(launch.LaunchContractError, '^DRIVER_LAUNCH_CLASSPATH$'):
                launch.command('READ_ONLY_V1', cp)

    def test_command_does_not_read_files_environment_or_start_process(self):
        with (patch('builtins.open', side_effect=AssertionError('file access')),
              patch.object(Path, 'stat', side_effect=AssertionError('file access')),
              patch.object(subprocess, 'run', side_effect=AssertionError('process')),
              patch.dict(os.environ, {'OPENAI_API_KEY': CANARY}, clear=True)):
            value = launch.command('APPROVED_V1', (str(ROOT),))
        self.assertNotIn(CANARY, repr(value))

    def test_default_entry_is_inert(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output), patch.object(subprocess, 'run', side_effect=AssertionError('process')):
            launch.main()
        self.assertEqual(dict(status='DRIVER_LAUNCH_COMPONENT_DISABLED', actualCalls=0), json.loads(output.getvalue()))

    def test_historical_actual_command_reproduces_both_wrong_properties(self):
        import external_research_usage_v7_activation as old
        with tempfile.TemporaryDirectory(prefix='capture-', dir=WORK) as tmp:
            for mode in sorted(launch.MODES):
                commands = []
                def capture(args, **kwargs):
                    commands.append(args)
                    return SimpleNamespace(returncode=0)
                with patch.object(old._Engine, 'route'), patch.object(old.O, 'check'), patch.object(old.subprocess, 'run', capture):
                    old.run_driver(mode, Path(tmp) / (mode + '.log'), {})
                self.assertEqual(1, len(commands))
                self.assertEqual('-Dexternal.research.usage.v6.run=' + mode, commands[0][1])
                self.assertEqual('-Dexternal.research.usage.v7.run=' + mode,
                                 launch.command(mode, (str(ROOT),))[1])


class RealJavaBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Verify immutable public source, executable classes and all classpath
        # dependencies before invoking that exact historical Java main.
        if sha(V7_WORK / 'fresh-index.json') != INDEX_SHA:
            raise AssertionError('PUBLIC_INDEX_CHANGED')
        index = json.loads((V7_WORK / 'fresh-index.json').read_text(encoding='utf-8'))
        cp_report = V7_WORK / 'classpath.json'
        if sha(cp_report) != index['files'][str(cp_report)]:
            raise AssertionError('PUBLIC_CLASSPATH_CHANGED')
        cls.cp = tuple(row['path'] for row in json.loads(cp_report.read_text(encoding='utf-8')))
        for entry in cls.cp:
            path = Path(entry)
            if path.suffix == '.jar':
                if sha(path) != index['files'][str(path)]:
                    raise AssertionError('PUBLIC_DEPENDENCY_CHANGED')
            else:
                group = next(g for g in index['groups'] if g['directory'] == entry)
                members = sorted(p.relative_to(path).as_posix() for p in path.rglob(group['pattern']) if p.is_file())
                if members != sorted(group['members']):
                    raise AssertionError('PUBLIC_CLASS_SET_CHANGED')
                if any(sha(path / name) != index['files'][str(path / name)] for name in members):
                    raise AssertionError('PUBLIC_CLASS_BYTES_CHANGED')
        java_source = ROOT / 'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV7ConnectedCheck.java'
        if sha(java_source) != index['files'][str(java_source)]:
            raise AssertionError('PUBLIC_DRIVER_SOURCE_CHANGED')
        cls.source = java_source.read_text(encoding='utf-8')
        cls.java = shutil.which('java')
        if cls.java is None:
            raise AssertionError('LOCAL_JAVA_REQUIRED')
        cls.java = str(Path(cls.java).resolve())
        # Frozen path guard is before ProcessBuilder and all private loaders.
        guard = cls.source.split('static void pythonGate(', 1)[1].split('static void readonlyAccounts(', 1)[0]
        if not re.search(r'if\(!Path\.of\(""\)\.toRealPath\(\)\.equals\(CANONICAL\)', guard):
            raise AssertionError('CANONICAL_GUARD_REQUIRED')
        if guard.index('Canonical V7 gate required') >= guard.index('new ProcessBuilder'):
            raise AssertionError('CANONICAL_GUARD_ORDER')
        readonly = cls.source.split('static void readonlyAccounts()', 1)[1]
        if readonly.index('pythonGate("--account-phase")') >= readonly.index('configurationLocation()'):
            raise AssertionError('PRIVATE_CONFIGURATION_GUARD_ORDER')

    def invoke(self, args):
        with tempfile.TemporaryDirectory(prefix='java-boundary-', dir=WORK) as temp:
            cwd = Path(temp).resolve()
            self.assertNotEqual(Path('C:/Users/jaehyeon/recommend-backend').resolve(), cwd)
            self.assertFalse((cwd / 'src/main/resources/application.properties').exists())
            # No inherited provider/auth/DB/JVM-option values. PATH excludes
            # Python; frozen canonical rejection must precede any child start.
            env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR') if k in os.environ}
            env.update(PATH=str(Path(self.java).parent), TEMP=temp, TMP=temp)
            self.assertTrue(set(env) <= {'SystemRoot', 'WINDIR', 'PATH', 'TEMP', 'TMP'})
            result = subprocess.run([self.java, *args[1:]], executable=self.java, cwd=cwd, env=env,
                                    capture_output=True, timeout=20)
            # HotSpot may leave an empty hsperfdata_<user> directory under
            # TEMP. Application/configuration/claim artifacts are forbidden.
            for child in cwd.iterdir():
                self.assertRegex(child.name, r'^hsperfdata_[\w.-]+$')
                self.assertTrue(child.is_dir())
                self.assertEqual([], list(child.iterdir()))
            self.assertNotIn(CANARY.encode(), result.stdout + result.stderr)
            return result

    def test_java_reads_the_property_owned_by_the_new_builder(self):
        keys = re.findall(r'System\.getProperty\("(external\.research\.usage\.[^"]+)"', self.source)
        self.assertEqual([launch.RUN_PROPERTY], keys)

    def recognized(self, mode):
        result = self.invoke(launch.command(mode, self.cp))
        self.assertNotEqual(0, result.returncode)
        self.assertEqual(b'', result.stdout)
        self.assertIn(b'V7_ACTIVATION_STOPPED_DETAILS_WITHHELD', result.stderr)
        self.assertNotIn(b'V7_DRIVER_DISABLED', result.stdout + result.stderr)

    def test_read_only_command_reaches_canonical_guard(self):
        self.recognized('READ_ONLY_V1')

    def test_approved_command_reaches_canonical_guard(self):
        self.recognized('APPROVED_V1')

    def disabled(self, mode):
        args = list(launch.command(mode, self.cp))
        args[1] = args[1].replace('.v7.run=', '.v6.run=')
        result = self.invoke(args)
        self.assertEqual(0, result.returncode)
        self.assertEqual(dict(status='V7_DRIVER_DISABLED'), json.loads(result.stdout))
        self.assertEqual(b'', result.stderr)

    def test_wrong_read_only_property_reproduces_disabled(self):
        self.disabled('READ_ONLY_V1')

    def test_wrong_approved_property_reproduces_disabled(self):
        self.disabled('APPROVED_V1')

    def test_missing_property_stays_inert(self):
        args = launch.command('READ_ONLY_V1', self.cp)
        result = self.invoke((args[0], *args[2:]))
        self.assertEqual(0, result.returncode)
        self.assertEqual(dict(status='V7_DRIVER_DISABLED'), json.loads(result.stdout))

    def test_parent_canary_environment_is_not_forwarded(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY': CANARY, 'JWT_SECRET': CANARY,
                                    'JAVA_TOOL_OPTIONS': '-Dlaunch.secret=' + CANARY}):
            self.recognized('READ_ONLY_V1')


if __name__ == '__main__':
    WORK.mkdir(parents=True, exist_ok=True)
    unittest.main()
