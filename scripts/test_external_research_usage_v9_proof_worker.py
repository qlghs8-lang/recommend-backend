"""No scheduling/network/private calls; exact fake kernel interaction checks."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import Mock,patch,call
import external_research_usage_v9_proof_worker as W
import test_external_research_usage_v9_connection as T


class WorkerTests(unittest.TestCase):
    def enter(self,api):
        return patch.object(W,'_Windows',return_value=api)

    def test_disabled_falsy_truthy_never_read_fixture_or_kernel(self):
        for value in (False,None,0,1,'true',[],{}):
            with patch.object(W,'fixture',side_effect=AssertionError('NO_READ')),patch.object(W,'_Windows',side_effect=AssertionError('NO_KERNEL')):
                with self.assertRaises(W.Rejected):
                    with W.scheduled(Path('CANARY'),enabled=value):pass

    def test_real_foreign_relative_alias_and_missing_marker_fail_before_kernel(self):
        values=(W.C.frozen.CANONICAL,W.C.frozen.ECLIPSE,Path('relative'),W.P.V.ROOT/W.C.OFFLINE/'..'/'x',W.P.V.ROOT/W.C.OFFLINE/('a'*32))
        with patch.object(W,'_Windows',side_effect=AssertionError('NO_KERNEL')):
            for value in values:
                with self.assertRaises((W.Rejected,W.C.Rejected)):
                    with W.scheduled(value,enabled=True):pass

    def test_exact_marker_boundary_with_own_new_fixture(self):
        root,_,unused=T.before_run()
        import shutil
        self.addCleanup(shutil.rmtree,root);self.addCleanup(shutil.rmtree,unused)
        W.fixture(root)
        (root/W.S.MARKER).write_text('{"syntheticOnly":true,"purpose":"CANARY"}')
        with self.assertRaises(W.Rejected):W.fixture(root)

    def test_normal_only_and_exact_restore(self):
        api=Mock();api.get.side_effect=(W.NORMAL,W.ABOVE_NORMAL,W.NORMAL)
        with patch.object(W,'fixture'),self.enter(api):
            with W.scheduled(Path('unused'),enabled=True):api.body()
        self.assertEqual([call.get(),call.set(W.ABOVE_NORMAL),call.get(),call.body(),call.set(W.NORMAL),call.get()],api.mock_calls)

    def test_original_body_exception_identity_is_preserved_after_restore(self):
        api=Mock();api.get.side_effect=(W.NORMAL,W.ABOVE_NORMAL,W.NORMAL);error=RuntimeError('CANARY')
        with patch.object(W,'fixture'),self.enter(api):
            with self.assertRaises(RuntimeError) as e:
                with W.scheduled(Path('unused'),enabled=True):raise error
        self.assertIs(error,e.exception);self.assertEqual(call.set(W.NORMAL),api.mock_calls[-2])

    def test_unsupported_prior_priority_never_changed(self):
        for value in (0,0x80,0x100,0x40,W.ABOVE_NORMAL):
            api=Mock();api.get.return_value=value
            with patch.object(W,'fixture'),self.enter(api):
                with self.assertRaises(W.Rejected):
                    with W.scheduled(Path('unused'),enabled=True):pass
            api.set.assert_not_called()

    def test_failed_update_or_readback_attempts_restore(self):
        for failed_update in (True,False):
            api=Mock();api.get.side_effect=(W.NORMAL,W.NORMAL) if failed_update else (W.NORMAL,0,W.NORMAL)
            if failed_update:api.set.side_effect=(W.Rejected('FIXED'),None)
            with patch.object(W,'fixture'),self.enter(api):
                with self.assertRaises(W.Rejected):
                    with W.scheduled(Path('unused'),enabled=True):pass
            self.assertEqual(call(W.NORMAL),api.set.call_args_list[-1])

    def test_failed_restore_cannot_report_success(self):
        api=Mock();api.get.side_effect=(W.NORMAL,W.ABOVE_NORMAL,0)
        with patch.object(W,'fixture'),self.enter(api):
            with self.assertRaisesRegex(W.Rejected,'^V9_OFFLINE_PROOF_WORKER_REJECTED$'):
                with W.scheduled(Path('unused'),enabled=True):pass

    def test_main_inert_without_fixture_or_kernel(self):
        with patch.object(W,'_Windows',side_effect=AssertionError('NO_KERNEL')),redirect_stdout(StringIO()) as out:W.main()
        self.assertIn('V9_OFFLINE_PROOF_WORKER_DISABLED',out.getvalue())

    def test_original_expired_deadline_still_precedes_index_validation(self):
        import external_fresh_artifact_proof as F
        import time
        with self.assertRaisesRegex(F.ProofError,'^PROOF_DEADLINE$'):
            F.verify({},expected_digest='a'*64,deadline=time.monotonic()-1)


if __name__=='__main__':unittest.main()
