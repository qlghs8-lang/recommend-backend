"""The successor's actual run_driver function through real Java mode selection.

Only its artifact precheck and route are replaced for pre-seal qualification.
The subprocess wrapper forces a temporary, non-canonical cwd and empty private
environment; the immutable/newly compiled Java gate rejects before private IO.
"""
from pathlib import Path
import json,os,re,shutil,subprocess,tempfile,unittest
from unittest.mock import patch
import external_research_usage_v8_activation as A
import external_research_usage_v8_operational as O
import external_research_usage_driver_launch as launch


class SuccessorLaunchTests(unittest.TestCase):
    def test_actual_successor_launcher_uses_the_shared_command_function(self):
        with tempfile.TemporaryDirectory(prefix='capture-',dir=O.ROOT/O.WORK) as tmp:
            for mode in sorted(launch.MODES):
                with (patch.object(A._Engine,'route'),patch.object(O,'check'),
                      patch.object(launch,'successor_command',wraps=launch.successor_command) as build,
                      patch.object(A.subprocess,'run') as run):
                    run.return_value.returncode=0
                    def accepted(*args,**kwargs):
                        kwargs['stdout'].write(A.json_mode_selected(mode)+'\n')
                        return type('Result',(),{'returncode':0})()
                    run.side_effect=accepted
                    A.run_driver(mode,Path(tmp)/(mode+'.log'),{})
                    build.assert_called_once_with(mode,tuple(str(p) for p in O.classpath()))
                    self.assertEqual('-D'+launch.SUCCESSOR_PROPERTY+'='+mode,run.call_args.args[0][1])
                    self.assertEqual(launch.SUCCESSOR_CLASS,run.call_args.args[0][-1])
                    self.assertEqual(960 if mode=='APPROVED_V1' else 120,run.call_args.kwargs['timeout'])

    def test_new_java_property_and_paths_are_paired_with_new_scope(self):
        src=O.ROOT/'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedCheck.java'
        text=src.read_text(encoding='utf-8')
        self.assertEqual([launch.SUCCESSOR_PROPERTY],re.findall(r'System\.getProperty\("(external\.research\.usage\.[^"]+)"',text))
        self.assertIn('scripts/external_research_usage_v8_connected.py',text)
        self.assertIn(O.FRESH,text);self.assertIn(O.PAID,text)
        for key in ('ExternalResearchUsageV7','usage-v7','usage.v7.run'):
            self.assertNotIn(key,text)

    def test_default_entry_and_old_approval_are_not_new_activation(self):
        import external_research_usage_v8_connected as S
        with patch.object(A,'claim',side_effect=AssertionError('actual activation')):
            self.assertEqual(0,S.main([]))
        import test_external_research_usage_v8_activation as fixture
        engine,_=fixture.fixture();approval=A.read(engine.path('readApproval'))
        approval['scope']='EXTERNAL_RESEARCH_USAGE_V7_READONLY_V1'
        with self.assertRaises(A.V.P.PreparationError):A.G.validate_document(approval,engine.context(),current=engine.now())

    def test_preparation_must_pin_command_module_and_launch_test(self):
        self.assertIn('scripts/external_research_usage_driver_launch.py',O.FILES)
        self.assertIn('scripts/test_external_research_usage_v8_launch.py',O.FILES)
        self.assertIn('run_launch.py',O.HELPERS)

    def test_zero_exit_without_selected_mode_is_not_a_success(self):
        with tempfile.TemporaryDirectory(prefix='capture-',dir=O.ROOT/O.WORK) as tmp:
            with patch.object(A._Engine,'route'),patch.object(O,'check'),patch.object(A.subprocess,'run') as run:
                run.return_value.returncode=0
                with self.assertRaisesRegex(A.V.P.PreparationError,'^V8_DRIVER_MODE_NOT_SELECTED$'):
                    A.run_driver('READ_ONLY_V1',Path(tmp)/'driver.log',{})

    def test_failed_read_is_in_the_fixed_parent_graph(self):
        parent=A.G.parent_evidence()
        self.assertEqual(156,len(parent['files']))
        self.assertIn(str(O.CANONICAL/'target/external-research-usage-v7-readonly-v1/stopped.json'),parent['files'])


class RealSuccessorJavaTests(unittest.TestCase):
    def run_mode(self,mode,wrong=False):
        java=shutil.which('java');self.assertIsNotNone(java)
        java=str(Path(java).resolve());real_run=subprocess.run
        source=(O.ROOT/'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV8ConnectedCheck.java').read_text(encoding='utf-8')
        guard=source.split('static void pythonGate(',1)[1].split('static void readonlyAccounts(',1)[0]
        self.assertLess(guard.index('Canonical V8 gate required'),guard.index('new ProcessBuilder'))
        self.assertIn('if(!Path.of("").toRealPath().equals(CANONICAL)',guard)
        with tempfile.TemporaryDirectory(prefix='java-boundary-',dir=O.ROOT/O.WORK) as tmp:
            folder=Path(tmp).resolve();self.assertNotEqual(O.CANONICAL,folder)
            env={k:os.environ[k] for k in ('SystemRoot','WINDIR') if k in os.environ}
            env.update(PATH=str(Path(java).parent),TEMP=tmp,TMP=tmp)
            calls=[]
            def forced(args,**kw):
                calls.append(tuple(args));args=list(args);args[0]=java
                if wrong:args[1]=args[1].replace('.v8.run=','.v7.run=')
                kw.update(cwd=folder,env=env,executable=java)
                return real_run(args,**kw)
            with patch.object(A._Engine,'route'),patch.object(O,'check'),patch.object(A.subprocess,'run',forced):
                if wrong:
                    with self.assertRaisesRegex(A.V.P.PreparationError,'^V8_DRIVER_MODE_NOT_SELECTED$'):
                        A.run_driver(mode,folder/'driver.log',{})
                else:
                    with self.assertRaisesRegex(A.V.P.PreparationError,'^V8_DRIVER_STOPPED_DETAILS_WITHHELD$'):
                        A.run_driver(mode,folder/'driver.log',{})
            self.assertEqual(1,len(calls))
            self.assertEqual('-D'+launch.SUCCESSOR_PROPERTY+'='+mode,calls[0][1])
            text=(folder/'driver.log').read_text(encoding='utf-8')
            if wrong:self.assertEqual(dict(status='V8_DRIVER_DISABLED'),json.loads(text))
            else:
                self.assertIn('V8_ACTIVATION_STOPPED_DETAILS_WITHHELD',text)
                self.assertNotIn('V8_DRIVER_DISABLED',text)
            files={p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
            self.assertEqual({'driver.log'},files)

    def test_actual_read_launcher_reaches_new_java_guard(self):self.run_mode('READ_ONLY_V1')
    def test_actual_paid_launcher_reaches_new_java_guard(self):self.run_mode('APPROVED_V1')
    def test_old_read_property_reproduces_disabled(self):self.run_mode('READ_ONLY_V1',True)
    def test_old_paid_property_reproduces_disabled(self):self.run_mode('APPROVED_V1',True)


if __name__=='__main__':unittest.main()
