import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_v2 as r


class PreparationV2Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=r.ROOT/'target');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for rel in (*r.OWN_FILES,*r.review.FILES):
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((r.ROOT/rel).read_bytes())
        self.synthetic=dict(status='OFFLINE_REVIEW_PASS_LIVE_BLOCKED',previousPreparationSha256='a'*64,basisSha256={'synthetic':'b'*64})
        p=self.root/r.review.RECEIPT;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(self.synthetic),encoding='utf-8')
        p=patch.object(r.review,'review',return_value=self.synthetic);self.review=p.start();self.addCleanup(p.stop)

    def test_default_and_live_entry_never_prepare_read_environment_or_launch(self):
        with (patch.object(r,'prepare') as prepare,patch.object(r,'check') as check,patch.object(r,'offline') as offline,
              patch('os.getenv',side_effect=AssertionError('key read')),patch('socket.socket.connect',side_effect=AssertionError('network'))):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(0,r.main([]));self.assertEqual(2,r.main(['--live']))
            prepare.assert_not_called();check.assert_not_called();offline.assert_not_called();self.review.assert_not_called()

    def test_snapshot_is_not_live_approval_or_public_readiness(self):
        result=r.prepare(self.root)
        self.assertFalse(result['paidExecutionApproved']);self.assertFalse(result['liveReady'])
        self.assertFalse(result['liveDispatchImplemented']);self.assertEqual(0,result['newLiveReservations'])
        self.assertIn('v2PublicPreflight',result['unverified'])
        self.assertEqual(result,r.check(self.root))

    def test_old_frozen_review_must_exist_and_match(self):
        (self.root/r.review.RECEIPT).write_text('{}',encoding='utf-8')
        with self.assertRaisesRegex(r.review.prior.PreparationError,'V2_REVIEW_FREEZE_REQUIRED'):r.prepare(self.root)
        self.assertFalse((self.root/r.PREPARED).exists())

    def test_source_change_refuses_check_and_automatic_repin(self):
        r.prepare(self.root);p=self.root/r.PREPARED;before=p.read_bytes()
        (self.root/r.OWN_FILES[2]).write_text('changed',encoding='utf-8')
        for op in (r.prepare,r.check):
            with self.assertRaisesRegex(r.review.prior.PreparationError,'V2_PREPARATION_DRIFT_NO_REPIN'):op(self.root)
        self.assertEqual(before,p.read_bytes())

    def test_prior_evidence_failure_is_propagated_before_preparation(self):
        self.review.side_effect=r.review.prior.PreparationError('PREVIOUS_EVIDENCE_CHANGED')
        with self.assertRaisesRegex(r.review.prior.PreparationError,'PREVIOUS_EVIDENCE_CHANGED'):r.prepare(self.root)
        self.assertFalse((self.root/r.PREPARED).exists())

    def test_offline_runs_only_fixed_tests_and_preserves_preparation(self):
        r.prepare(self.root);p=self.root/r.PREPARED;before=p.read_bytes();process=Mock(return_value=Mock(returncode=0))
        result=r.offline(self.root,process);args,kwargs=process.call_args
        self.assertEqual([str(self.root/'mvnw.cmd'),'-o','-q','-Dtest='+r.TESTS,'test'],args[0]);self.assertEqual(self.root,kwargs['cwd'])
        self.assertEqual(180,kwargs['timeout']);self.assertNotIn('env',kwargs);self.assertEqual(before,p.read_bytes())
        self.assertEqual('OFFLINE_PASS_LIVE_BLOCKED',result['status'])

    def test_offline_failure_and_timeout_never_become_pass(self):
        r.prepare(self.root)
        with self.assertRaisesRegex(r.review.prior.PreparationError,'V2_OFFLINE_FAILED'):r.offline(self.root,Mock(return_value=Mock(returncode=1)))
        with self.assertRaises(r.subprocess.TimeoutExpired):r.offline(self.root,Mock(side_effect=r.subprocess.TimeoutExpired('synthetic',180)))


if __name__=='__main__':unittest.main()
