import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import ott_live_readiness as r
from test_tmdb_readiness import rows


class PilotTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'target')
        self.root=Path(self.tmp.name)
        self.patch=patch.object(r,'ROOT',self.root);self.patch.start()
        self.live_patch=patch.object(r,'LIVE_ROOT',self.root);self.live_patch.start()
        for rel in r.PINS:
            p=self.root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('synthetic source',encoding='utf-8')
        self.env=patch.dict(os.environ,{'AI_MODEL':r.MODEL,'APP_AI_WEBSEARCHALLOWEDDOMAINS':','.join(r.DOMAINS),'OTT_PILOT_API_KEY':'synthetic'},clear=True);self.env.start()
        self.db=Mock();self.db.run.return_value='\n'.join(json.dumps(row) for row in rows())
    def tearDown(self):
        self.env.stop();self.live_patch.stop();self.patch.stop();self.tmp.cleanup()
    def test_execution_copy_cannot_open_an_independent_paid_run(self):
        folder,plan=r.prepare(self.db);process=Mock()
        with patch.object(r,'LIVE_ROOT',self.root/'different-checkout'):
            with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process)
        self.assertFalse((self.root/r.BASE/'run.lock').exists());process.assert_not_called()
    def test_wrong_model_does_not_open_db_or_make_implicit_switch(self):
        os.environ['AI_MODEL']='other'
        with self.assertRaises(r.CatalogError):r.prepare(self.db)
        self.db.run.assert_not_called()
    def test_preparation_pins_public_snapshot_without_reading_key(self):
        os.environ.pop('OTT_PILOT_API_KEY');folder,plan=r.prepare(self.db)
        self.assertEqual(2,plan['maxRequests']);self.assertFalse(plan['enableBackend']);self.assertEqual('0.25',plan['internalReservationCapUsd'])
        self.assertNotIn('synthetic-key',(folder/'plan.json').read_text(encoding='utf-8'))
        r.prepare(self.db)
    def test_changed_prepared_source_is_not_silently_repinned(self):
        folder,plan=r.prepare(self.db);original=(folder/'plan.json').read_bytes()
        (self.root/r.PINS[0]).write_text('changed',encoding='utf-8')
        with self.assertRaises(r.CatalogError):r.prepare(self.db)
        self.assertEqual(original,(folder/'plan.json').read_bytes())
    def test_missing_key_and_source_drift_do_not_lock_or_launch(self):
        folder,plan=r.prepare(self.db);process=Mock();os.environ.pop('OTT_PILOT_API_KEY')
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process)
        self.assertFalse((self.root/r.BASE/'run.lock').exists());process.assert_not_called()
    def test_changed_source_or_budget_stops_before_lock_and_dispatch(self):
        folder,plan=r.prepare(self.db);process=Mock()
        changed=dict(plan);changed['internalReservationCapUsd']='1.00'
        with self.assertRaises(r.CatalogError):r.run(folder,changed,self.db,process)
        (self.root/r.PINS[0]).write_text('changed',encoding='utf-8')
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,process)
        self.assertFalse((self.root/r.BASE/'run.lock').exists());process.assert_not_called()
    def fake_process(self,args,**kwargs):
        folder=Path(kwargs['env']['OTT_PILOT_FOLDER'])/'run-v1'
        r.write_json(folder/'report.json',dict(status='PASS',attempts=[dict(reservedUsd='0.10'),dict(reservedUsd='0.10')]))
        self.assertEqual(r.MARKER,kwargs['env']['OTT_PILOT_RUN']);self.assertFalse(any('synthetic' in str(a) for a in args))
        return Mock(returncode=0)
    def test_one_successful_run_keeps_lock_and_prevents_replay(self):
        folder,plan=r.prepare(self.db);result=r.run(folder,plan,self.db,self.fake_process)
        self.assertEqual('PASS',result['status']);self.assertTrue(result['catalogUnchanged'])
        with self.assertRaises(r.CatalogError):r.run(folder,plan,self.db,self.fake_process)
    def test_failure_retains_lock_and_receipt_for_review(self):
        folder,plan=r.prepare(self.db)
        def process(*args,**kwargs):
            r.write_json(Path(kwargs['env']['OTT_PILOT_FOLDER'])/'run-v1/report.json',dict(status='STOPPED_REVIEW_REQUIRED',attempts=[dict(reservedUsd='0.10')]))
            return Mock(returncode=1)
        result=r.run(folder,plan,self.db,process);self.assertEqual('STOPPED_REVIEW_REQUIRED',result['status'])
        self.assertTrue((self.root/r.BASE/'run.lock').exists());self.assertFalse(result['applicationEnabled'])


if __name__=='__main__':
    unittest.main()
