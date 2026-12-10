import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import tmdb_readiness as r


def rows():
    return [dict(content_id=i, media=media, tmdb_id=i+100, title='공개 작품', overview='공개 줄거리',
                 genres='drama', release_date='2020-01-02', runtime_minutes=None, episode_runtime_minutes=None)
            for i, media in [(1, 'MOVIE'), (2, 'TV')]]


class ReadinessTest(unittest.TestCase):
    def test_missing_key_never_opens_database(self):
        with patch.dict(os.environ, {}, clear=True), patch.object(r, 'LocalCatalog') as db:
            with self.assertRaises(r.CatalogError):
                r.execute(True)
            db.assert_not_called()

    def test_validation_bounds_and_duplicate_identities(self):
        for change in [dict(tmdb_id=True), dict(tmdb_id=2**31), dict(content_id=0), dict(title=''),
                       dict(title='x'*256), dict(release_date=None), dict(media='OTHER'), dict(runtime_minutes='90')]:
            sample=rows(); sample[0].update(change)
            with self.assertRaises(r.CatalogError): r.validate(sample)
        sample=rows();sample[1]['content_id']=1
        with self.assertRaises(r.CatalogError):r.validate(sample)
        self.assertEqual(rows(),r.validate(rows()))

    def test_prepare_is_read_only_and_never_launches_maven(self):
        db=Mock();db.run.return_value='\n'.join(json.dumps(x) for x in rows());process=Mock()
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"target") as tmp, patch.object(r,'ROOT',Path(tmp)), patch.dict(os.environ,{'APP_TMDB_READACCESSTOKEN':'synthetic'}):
            folder,receipt=r.execute(False,db,process)
            self.assertEqual('PREPARED',receipt['status']);process.assert_not_called()
            sql=db.run.call_args.args[0]
            self.assertIn('READ ONLY',sql);self.assertEqual(2,sql.count('LIMIT 1'))
            self.assertNotIn('synthetic',(folder/'verification.json').read_text(encoding='utf-8'))

    def test_success_uses_one_process_and_rechecks_original_public_rows(self):
        db=Mock();db.run.return_value='\n'.join(json.dumps(x) for x in rows())
        def process(args,**kwargs):
            folder=Path(kwargs['env']['TMDB_READINESS_FOLDER'])
            r.write_json(folder/'provider-report.json',{'status':'PASS','remoteCalls':2})
            self.assertEqual(r.MARKER,kwargs['env']['TMDB_READINESS_RUN'])
            self.assertFalse(any('synthetic' in str(arg) for arg in args))
            return Mock(returncode=0)
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"target") as tmp, patch.object(r,'ROOT',Path(tmp)), patch.dict(os.environ,{'APP_TMDB_READACCESSTOKEN':'synthetic'}):
            folder,receipt=r.execute(True,db,process)
            self.assertEqual('PASS',receipt['status']);self.assertTrue(receipt['catalogUnchanged']);self.assertEqual(2,db.run.call_count)

    def test_catalog_mutation_fails_and_keeps_receipt(self):
        changed=copy.deepcopy(rows());changed[0]['title']='수정된 작품'
        db=Mock();db.run.side_effect=['\n'.join(json.dumps(x) for x in sample) for sample in [rows(),changed]]
        def process(args,**kwargs):
            r.write_json(Path(kwargs['env']['TMDB_READINESS_FOLDER'])/'provider-report.json',{'status':'PASS','remoteCalls':2})
            return Mock(returncode=0)
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/"target") as tmp, patch.object(r,'ROOT',Path(tmp)), patch.dict(os.environ,{'APP_TMDB_READACCESSTOKEN':'synthetic'}):
            with self.assertRaises(r.CatalogError):r.execute(True,db,process)
            receipts=list(Path(tmp).rglob('verification.json'));self.assertEqual(1,len(receipts))
            report=json.loads(receipts[0].read_text(encoding='utf-8'))
            self.assertEqual('FAIL',report['status']);self.assertFalse(report['catalogUnchanged'])


if __name__=='__main__':
    unittest.main()
