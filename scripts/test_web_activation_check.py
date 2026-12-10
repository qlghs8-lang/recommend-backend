import json
import unittest
from unittest.mock import Mock,patch
import web_activation_check as c
import test_ott_live_recheck as fixtures


class ClosureTest(unittest.TestCase):
    def setUp(self):
        fixtures.RecheckTest.setUp(self)
        self.rootPatch=patch.object(c,'ROOT',self.root);self.rootPatch.start()
        c.write_json(self.root/c.BASE/'preserved-artifacts.json',self.preserved)
        for rel in [c.CHECK,'scripts/web_activation_check.py','scripts/check_web_activation.ps1','src/main/java/com/example/recommend/chat/client/OfficialTitlePageVerifier.java']:
            path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('synthetic',encoding='utf-8')
    def tearDown(self):
        self.rootPatch.stop();fixtures.RecheckTest.tearDown(self)
    def process(self,args,**kwargs):
        self.assertIn('-Dtest=WebActivationCheck',args);self.assertEqual(c.MARKER,kwargs['env']['OTT_PILOT_RUN'])
        folder=c.Path(kwargs['env']['OTT_PILOT_FOLDER'])/'run-v1'
        c.write_json(folder/'report.json',dict(status='PASS',attempts=[dict(reservedUsd='0.10'),dict(reservedUsd='0.10')]))
        return Mock(returncode=0)
    def test_two_fixed_waves_and_no_third_wave(self):
        first,plan=c.prepare(1,self.db);self.assertEqual('PASS',c.execute(first,plan,self.db,self.process)['status'])
        second,nextPlan=c.prepare(2,self.db);self.assertEqual('PASS',c.execute(second,nextPlan,self.db,self.process)['status'])
        with self.assertRaises(c.CatalogError):c.prepare(3,self.db)
        self.assertTrue(all(c.sha(self.root/rel)==h for rel,h in self.preserved.items()))
    def test_wave_two_cannot_start_while_first_outcome_is_unknown(self):
        with self.assertRaises(c.CatalogError):c.prepare(2,self.db)
        self.assertFalse((self.root/c.BASE/'wave-2').exists())
    def test_no_replay_after_a_completed_wave(self):
        folder,plan=c.prepare(1,self.db);c.execute(folder,plan,self.db,self.process)
        with self.assertRaises(c.CatalogError):c.execute(folder,plan,self.db,self.process)
    def test_drift_stops_before_dispatch(self):
        folder,plan=c.prepare(1,self.db);process=Mock()
        (self.root/c.CHECK).write_text('changed',encoding='utf-8')
        with self.assertRaises(c.CatalogError):c.execute(folder,plan,self.db,process)
        process.assert_not_called();self.assertFalse((folder/'run.lock').exists())
    def test_execution_copy_cannot_dispatch(self):
        folder,plan=c.prepare(1,self.db);process=Mock()
        with patch.object(c.prior,'LIVE_ROOT',self.root/'other'):
            with self.assertRaises(c.CatalogError):c.execute(folder,plan,self.db,process)
        process.assert_not_called()
    def test_failure_stays_reserved_and_locked(self):
        folder,plan=c.prepare(1,self.db)
        def process(*args,**kwargs):
            c.write_json(folder/'run-v1/report.json',dict(status='STOPPED_REVIEW_REQUIRED',attempts=[dict(reservedUsd='0.10')]))
            return Mock(returncode=1)
        result=c.execute(folder,plan,self.db,process);self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status'])
        self.assertTrue((folder/'run.lock').exists());self.assertEqual(1,len(result['attempts']))
    def test_changed_prior_records_block_preparation_without_reading_db(self):
        self.db.reset_mock();(self.old/'run-v1/report.json').write_text('changed',encoding='utf-8')
        with self.assertRaises(c.CatalogError):c.prepare(1,self.db)
        self.db.run.assert_not_called()


if __name__=='__main__':unittest.main()
