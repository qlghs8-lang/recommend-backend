"""Acceptance orchestration only; fresh SDK acceptance is a separate real run."""
from contextlib import nullcontext, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import external_research_usage_v9_acceptance as A

TEMP = Path.cwd()/'target/v9-acceptance-unit'
TEMP.mkdir(parents=True, exist_ok=True)


class AcceptanceTests(unittest.TestCase):
    def test_default_live_and_unknown_flags_never_perform_io_or_launch(self):
        for args in ([], ['--live'], ['--offline','--retry'], ['--worker'], ['CANARY_SECRET']):
            with patch.object(A.Path,'open',side_effect=AssertionError('NO_IO')), \
                 patch.object(A,'run_pair',side_effect=AssertionError('NO_RUN')),redirect_stdout(StringIO()) as out:
                self.assertEqual(0,A.main(args))
            self.assertEqual('V9_ACCEPTANCE_DISABLED',json.loads(out.getvalue())['status'])
            self.assertNotIn('CANARY',out.getvalue())

    def test_malformed_worker_identity_or_case_cannot_read(self):
        for run,case in (('../'+'a'*29,'NORMAL'),('a'*32,'--live'),('A'*32,'NORMAL')):
            with patch.object(A.Path,'open',side_effect=AssertionError('NO_IO')):
                with self.assertRaisesRegex(ValueError,'^ACCEPTANCE_ARGUMENT$'):A.worker(run,case)

    def test_results_are_exclusive_and_cannot_be_replaced(self):
        with tempfile.TemporaryDirectory(dir=TEMP) as folder:
            path=Path(folder)/'result.json';A.write_new(path,{'status':'FIRST'})
            with self.assertRaises(FileExistsError):A.write_new(path,{'status':'SECOND'})
            self.assertEqual({'status':'FIRST'},json.loads(path.read_bytes()))

    def orchestrate(self, fail_at=None, mismatch=False):
        with tempfile.TemporaryDirectory(dir=TEMP) as folder:
            roots=tuple(Path(folder)/n for n in ('working','eclipse'))
            for i,root in enumerate(roots):
                path=root/A.REL;path.parent.mkdir(parents=True)
                path.write_bytes(b'different' if mismatch and i else b'runner')
            calls=[]
            def launch(args,**kw):
                root=kw['cwd'];case=args[-1];run=args[-2]
                self.assertEqual([A.sys.executable,'-B',str(root/A.REL),'--worker',run,case],args)
                self.assertEqual(600,kw['timeout'])
                self.assertFalse(any('KEY' in k or 'TOKEN' in k for k in kw['env']))
                calls.append((roots.index(root),case))
                failed=len(calls)==fail_at
                A.write_new(root/A.BASE/run/(case+'.json'),dict(status='STOPPED_SYNTHETIC' if failed else 'PASS_SYNTHETIC',sent=0,received=0,finishedTurns=0))
                return SimpleNamespace(returncode=int(failed))
            with patch.object(A,'ROOTS',roots),patch.object(A,'exclusive',return_value=nullcontext()), \
                 patch.object(A.subprocess,'run',side_effect=launch),redirect_stdout(StringIO()):
                if mismatch:
                    with self.assertRaisesRegex(ValueError,'^ACCEPTANCE_SOURCE_MISMATCH$'):A.run_pair()
                else:
                    self.assertEqual(int(fail_at is not None),A.run_pair())
            return calls

    def test_checkouts_and_cases_are_serial_fixed_and_run_once(self):
        self.assertEqual([(0,'NORMAL'),(0,'INCOMPLETE'),(1,'NORMAL'),(1,'INCOMPLETE')],self.orchestrate())

    def test_first_failure_stops_without_retry_or_next_checkout(self):
        for fail in range(1,5):
            self.assertEqual(fail,len(self.orchestrate(fail_at=fail)))

    def test_source_mismatch_launches_nothing(self):
        self.assertEqual([],self.orchestrate(mismatch=True))

    def test_explicit_offline_dispatch_only(self):
        with patch.object(A,'run_pair',return_value=7) as run:
            self.assertEqual(7,A.main(['--offline']));run.assert_called_once_with()

    def test_second_coordinator_is_denied_without_wait_or_deletion(self):
        with tempfile.TemporaryDirectory(dir=TEMP) as folder:
            with patch.object(A,'ROOTS',(Path(folder),Path(folder)/'unused')):
                with A.exclusive():
                    with self.assertRaises(OSError):
                        with A.exclusive():self.fail('LOCK_BYPASS')
                self.assertTrue((Path(folder)/A.BASE/'active.lock').exists())
                with A.exclusive():pass


if __name__=='__main__':unittest.main()
