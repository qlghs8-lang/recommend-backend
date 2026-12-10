"""Fresh service-plan authority, immutable dry runs and exact preservation gates."""
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

import apply_metadata_runtime_release as live
from catalog_pool import CatalogError
from test_metadata_runtime_dry_run import fixture,applied


class MetadataRuntimeApplicationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx,cls.compiled,cls.expected=live.runtime.search.fixed_context()
        cls.data=live.runtime.review.packet(cls.ctx,cls.compiled)
        cls.payload=live.runtime.search.view_payload(cls.ctx,cls.compiled)

    def folder(self):
        root=live.ROOT/'target/metadata-runtime-application-unit';root.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=root);self.addCleanup(temp.cleanup)
        return Path(temp.name)/'plan'

    def runtime_plan(self):
        folder=self.folder()
        with patch.object(live.runtime,'read_current',return_value=(fixture(),'PENDING')):
            plan=live.prepare(object.__new__(live.LocalCatalog),'runtime',folder)
        return folder,plan

    def test_fresh_runtime_plan_pins_new_authority_and_original_validation(self):
        folder,plan=self.runtime_plan()
        loaded=live.load_plan(folder/'plan.json',plan['plan_sha256'])
        self.assertEqual(20,plan['planned_content_updates']);self.assertEqual('runtime',loaded[0]['operation'])
        self.assertEqual('CONTROLLED_LOCAL_SERVICE_APPLICATION',plan['mode'])
        inner=live.runtime.load_plan(folder/'validation-plan.json',plan['validation_plan_sha256'])[0]
        self.assertFalse(inner['application_apply_supported'])
        self.assertEqual(13,len([p for p in folder.rglob('*') if p.is_file()]))
        with self.assertRaises(CatalogError):live.load_plan(folder/'validation-plan.json',inner['plan_sha256'])

    def test_search_plan_supports_exact_twenty_proofs_and_keeps_v1_event(self):
        folder=self.folder();before=applied(fixture(),self.data)
        with patch.object(live.compat,'current',return_value=(before,'ALREADY_APPLIED')):
            plan=live.prepare(object.__new__(live.LocalCatalog),'search',folder,0,'Owned test','2026-11-27T05:00:00Z')
        loaded=live.load_plan(folder/'plan.json',plan['plan_sha256'])
        self.assertEqual(0,plan['planned_content_updates']);self.assertEqual(1,plan['planned_search_events'])
        self.assertEqual(0,loaded[-1]['enabled']);self.assertEqual(self.payload,loaded[-1]['payload'])
        self.assertEqual(live.runtime.search.POLICY,live.stage.collect.strict_json(loaded[-1]['event_body'])['policy'])

    def test_sql_and_validation_and_code_tampering_stop_before_query(self):
        folder,plan=self.runtime_plan();db=Mock()
        for name in ['application.sql','validation-plan.json','input/collection.json','before.json']:
            file=folder/name;old=file.read_bytes();file.write_bytes(old+b' ')
            with self.subTest(name=name),self.assertRaises(CatalogError):live.apply_plan(db,folder/'plan.json',plan['plan_sha256'],self.folder())
            db.run.assert_not_called();file.write_bytes(old)
        with patch.object(live,'code_hashes',return_value={}),self.assertRaises(CatalogError):live.load_plan(folder/'plan.json',plan['plan_sha256'])

    def test_adapters_and_target_binding_reject_before_queries(self):
        folder,plan=self.runtime_plan()
        with self.assertRaises(CatalogError):live.apply_plan(Mock(),folder/'plan.json',plan['plan_sha256'],self.folder())
        scratch=object.__new__(live.stage.OwnedScratch);scratch.owned=False;scratch.schema=live.stage.PREFIX+'a'*12
        with self.assertRaises(CatalogError):live.bind_adapter(scratch)
        scratch.owned=True
        with self.assertRaises(CatalogError):live.bind_adapter(scratch,plan['target'])
        with self.assertRaises(CatalogError):live.bind_adapter(object.__new__(live.LocalCatalog),{'database':scratch.schema})

    def test_runtime_transition_preserves_json_numeric_types_and_timestamps(self):
        before=fixture();after=applied(before,self.data)
        live.runtime_transition(before,after,self.data)
        bad=copy.deepcopy(after);bad['legacy'][0]['evidence']['typed_marker']=1
        other=copy.deepcopy(before);other['legacy'][0]['evidence']['typed_marker']=1.0
        with self.assertRaises(CatalogError):live.runtime_transition(other,bad,self.data)
        other=copy.deepcopy(after);other['native']['rows'][0]['applied_at']='2026-11-27T09:00:00.000000Z'
        with self.assertRaises(CatalogError):live.runtime_transition(after,other,self.data)

    def test_runtime_sql_has_exact_json_guards_all_locks_and_zero_update_replay(self):
        before=fixture()
        sql=live.runtime_sql(self.ctx,self.compiled,self.expected,self.data,before,'PENDING')
        self.assertEqual(20,sql.count('UPDATE contents SET'))
        self.assertIn('HEX(CAST(`evidence` AS CHAR))',sql)
        self.assertLess(sql.index('SELECT content_id FROM '+live.runtime.TABLE),sql.index('SELECT COUNT(*)',sql.index('START TRANSACTION;')))
        after=applied(before,self.data)
        replay=live.runtime_sql(self.ctx,self.compiled,self.expected,self.data,after,'ALREADY_APPLIED')
        self.assertNotIn('UPDATE contents SET',replay)
        self.assertNotIn(live.runtime.DDL,replay)

    def test_cli_validates_before_adapter_and_sanitizes_errors_and_output(self):
        with patch.object(live,'LocalCatalog') as db,patch('sys.stderr',new_callable=io.StringIO) as err:
            self.assertEqual(1,live.main(['apply','--plan','missing','--plan-sha256','bad','--output',str(self.folder())]))
            db.assert_not_called();self.assertNotIn('password',err.getvalue())
        folder=self.folder();folder.mkdir();(folder/'keep').write_text('same')
        with patch.object(live,'LocalCatalog') as db,patch('sys.stderr',new_callable=io.StringIO):
            self.assertEqual(1,live.main(['prepare','--operation','runtime','--output',str(folder)]));db.assert_not_called()
        self.assertEqual('same',(folder/'keep').read_text())


if __name__=='__main__':unittest.main()
