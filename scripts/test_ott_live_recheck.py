import json
import os
import subprocess
import unittest
from unittest.mock import Mock, patch

import ott_live_readiness as r
import test_ott_live_readiness as original
from test_tmdb_readiness import rows


class RecheckTest(unittest.TestCase):
    def setUp(self):
        original.PilotTest.setUp(self)
        for rel in [r.RECHECK_CHECK, 'scripts/ott_live_readiness.py', 'scripts/check_ott_live.ps1']:
            path=self.root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('synthetic source',encoding='utf-8')
        r.prepare(self.db)
        self.old=self.root/r.BASE
        (self.old/'run-v1').mkdir()
        (self.old/'run.lock').write_text('previous lock',encoding='utf-8')
        r.write_json(self.old/'run-v1/attempts.json',dict(reservedUsd='0.10',attempts=[dict(status='RESPONSE_RECEIVED')]))
        for name in ['report.json','verification.json']:
            r.write_json(self.old/'run-v1'/name,dict(status='STOPPED_REVIEW_REQUIRED'))
        (self.old/'run-v1/maven.log').write_text('previous diagnostic',encoding='utf-8')
        observed=self.root/'target/semantic-boundary-observed-20261130/prepared-v1/plan.json'
        observed.parent.mkdir(parents=True);observed.write_text('previous plan',encoding='utf-8')
        self.preserved={p.relative_to(self.root).as_posix():r.sha(p) for p in self.old.rglob('*') if p.is_file()}
        self.preserved[observed.relative_to(self.root).as_posix()]=r.sha(observed)
        r.write_json(self.root/'target/ott-source-normalization-20261130/preserved-artifacts.json',self.preserved)
        heldout=self.root/'docs/evaluation/quality-validation-v1.json'
        heldout.parent.mkdir(parents=True);heldout.write_text('not JSON; hash only, never parse questions',encoding='utf-8')
        paid=self.root/'target/historical-paid/journal.jsonl'
        paid.parent.mkdir(parents=True);paid.write_text('historical journal',encoding='utf-8')
        r.write_json(self.root/'src/test/resources/chat/semantic-boundary-observed-v1.json',dict(
            inputsSha256={heldout.relative_to(self.root).as_posix():r.sha(heldout)},
            paidSha256={paid.relative_to(self.root).as_posix():r.sha(paid)}))
        self.db.reset_mock()

    def tearDown(self):
        original.PilotTest.tearDown(self)

    def assert_prior_unchanged(self):
        self.assertTrue(all(r.sha(self.root/rel)==h for rel,h in self.preserved.items()))

    def test_prepare_is_separate_repeatable_keyless_and_hashes_heldout_only(self):
        os.environ.pop('OTT_PILOT_API_KEY')
        folder,plan=r.prepare(self.db,recheck=True)
        self.assertEqual(self.root/r.RECHECK_BASE/'prepared-v1',folder)
        self.assertEqual(r.RECHECK_MARKER,plan['protocol']);self.assertEqual('0.10',plan['priorWebReservedUsd'])
        self.assertEqual('0.35',plan['potentialCombinedWebReservationUsd']);self.assertEqual(15,len(plan['sourceSha256']))
        self.assertEqual((folder,plan),r.prepare(self.db,recheck=True));self.assert_prior_unchanged()

    def test_changed_prior_evidence_blocks_before_db_and_dispatch(self):
        (self.old/'run-v1/report.json').write_text('changed',encoding='utf-8')
        with self.assertRaises(r.CatalogError):r.prepare(self.db,recheck=True)
        self.db.run.assert_not_called();self.assertFalse((self.root/r.RECHECK_BASE).exists())

    def test_changed_public_work_is_not_replaced_or_reselected(self):
        changed=rows();changed[0]=dict(changed[0],title='replacement')
        self.db.run.return_value='\n'.join(json.dumps(row) for row in changed)
        with self.assertRaises(r.CatalogError):r.prepare(self.db,recheck=True)
        self.assertFalse((self.root/r.RECHECK_BASE).exists());self.assert_prior_unchanged()

    def test_prior_change_after_prepare_blocks_without_new_lock(self):
        folder,plan=r.prepare(self.db,recheck=True);process=Mock()
        (self.old/'run.lock').write_text('changed',encoding='utf-8')
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process,recheck=True)
        process.assert_not_called();self.assertFalse((self.root/r.RECHECK_BASE/'run.lock').exists())

    def test_source_budget_or_protocol_change_blocks_without_dispatch(self):
        folder,plan=r.prepare(self.db,recheck=True);process=Mock()
        for field,value in [('internalReservationCapUsd','5'),('protocol',r.MARKER)]:
            with self.assertRaises(r.CatalogError):r.run(folder,dict(plan,**{field:value}),self.db,process,recheck=True)
        (self.root/r.RECHECK_CHECK).write_text('changed',encoding='utf-8')
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process,recheck=True)
        process.assert_not_called();self.assertFalse((self.root/r.RECHECK_BASE/'run.lock').exists())

    def fake_process(self,args,**kwargs):
        self.assertIn('-Dtest=OttLiveRecheckCheck',args);self.assertEqual(r.RECHECK_MARKER,kwargs['env']['OTT_PILOT_RUN'])
        self.assertEqual(str((self.root/r.RECHECK_BASE).resolve()),kwargs['env']['OTT_PILOT_FOLDER'])
        self.assertEqual(150,kwargs['timeout'])
        r.write_json(self.root/r.RECHECK_BASE/'run-v1/report.json',dict(status='PASS',attempts=[dict(reservedUsd='0.10'),dict(reservedUsd='0.10')]))
        return Mock(returncode=0)

    def test_new_run_uses_own_lock_preserves_old_and_rejects_replay(self):
        folder,plan=r.prepare(self.db,recheck=True)
        result=r.run(folder,plan,self.db,self.fake_process,recheck=True)
        self.assertEqual('PASS',result['status']);self.assertTrue(result['priorArtifactsUnchanged']);self.assertTrue(result['catalogUnchanged'])
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,self.fake_process,recheck=True)
        self.assert_prior_unchanged()

    def test_failure_stops_and_keeps_fresh_lock_and_old_reservations(self):
        folder,plan=r.prepare(self.db,recheck=True)
        def process(*args,**kwargs):
            r.write_json(self.root/r.RECHECK_BASE/'run-v1/report.json',dict(status='STOPPED_REVIEW_REQUIRED',attempts=[dict(reservedUsd='0.10')]))
            return Mock(returncode=1)
        result=r.run(folder,plan,self.db,process,recheck=True)
        self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status']);self.assertEqual(1,len(result['attempts']))
        self.assertTrue((self.root/r.RECHECK_BASE/'run.lock').exists());self.assert_prior_unchanged()

    def test_timeout_has_no_automatic_replay_and_preserves_receipt(self):
        folder,plan=r.prepare(self.db,recheck=True)
        process=Mock(side_effect=subprocess.TimeoutExpired('synthetic',150))
        result=r.run(folder,plan,self.db,process,recheck=True)
        self.assertEqual('NOT_COMPLETED_REVIEW_REQUIRED',result['status']);process.assert_called_once()
        self.assertTrue((self.root/r.RECHECK_BASE/'run.lock').exists());self.assert_prior_unchanged()

    def test_execution_copy_cannot_open_new_paid_journal(self):
        folder,plan=r.prepare(self.db,recheck=True);process=Mock()
        with patch.object(r,'LIVE_ROOT',self.root/'different-checkout'):
            with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process,recheck=True)
        process.assert_not_called();self.assertFalse((self.root/r.RECHECK_BASE/'run.lock').exists())


if __name__=='__main__':
    unittest.main()
