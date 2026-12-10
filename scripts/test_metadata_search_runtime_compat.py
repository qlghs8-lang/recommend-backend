"""Proof-based compatibility without changing the frozen v1 compiler or inputs."""
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import metadata_search_runtime_compat as compat
from catalog_pool import CatalogError, digest
from test_metadata_runtime_dry_run import fixture, applied


class SearchRuntimeCompatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx,cls.compiled,cls.expected=compat.search.fixed_context()
        cls.data=compat.runtime.review.packet(cls.ctx,cls.compiled)
        cls.payload=compat.search.view_payload(cls.ctx,cls.compiled)

    def folder(self):
        root=compat.ROOT/'target/search-runtime-compat-unit-tmp';root.mkdir(parents=True,exist_ok=True)
        temp=tempfile.TemporaryDirectory(dir=root);self.addCleanup(temp.cleanup);return Path(temp.name)

    def event(self,state,enabled=0):
        return compat.search.make_event(state['events'],enabled,self.payload,'Offline compatibility test','2026-11-27T03:00:00+00:00')

    def appended(self,state,event):
        after=copy.deepcopy(state)
        after['events']['rows'].append(event|{'event_id':state['events']['rows'][-1]['event_id']+1,'created_at':'2026-11-27T03:00:00.000000Z'})
        return after

    def test_null_baseline_and_complete_twenty_proofs_both_keep_original_catalog_pins(self):
        for state,status in [(fixture(),'PENDING'),(applied(fixture(),self.data),'ALREADY_APPLIED')]:
            self.assertEqual(status,compat.validate_state(self.ctx,self.expected,self.data,state,self.payload))
        self.assertEqual('fa075eb4a7d34cf575eb7013d46bce3ad32cfaed3fcc5f8c3cd0c3d37a648bfb',self.data['release_sha256'])

    def test_partial_missing_unproven_or_typed_corrupt_runtime_values_are_not_normalized(self):
        for mutation in ['partial','missing','unproven','typed']:
            state=copy.deepcopy(applied(fixture(),self.data))
            if mutation=='partial':state['native']['rows'].pop()
            elif mutation=='missing':state['native']['rows']=[]
            elif mutation=='unproven':state=fixture();state['runtime']['contents'][0]['runtime_minutes']=999
            else:
                value=state['native']['rows'][0]['evidence']['candidate'];value['minutes']=float(value['minutes'])
            with self.subTest(mutation=mutation),self.assertRaises(CatalogError):
                compat.validate_state(self.ctx,self.expected,self.data,state,self.payload)

    def test_event_append_replay_and_stale_plan_after_reenable(self):
        before=applied(fixture(),self.data);event=self.event(before);after=self.appended(before,event)
        self.assertTrue(compat.transition(before,after,event));self.assertFalse(compat.transition(after,after,event))
        again=self.appended(after,self.event(after,1))
        with self.assertRaises(CatalogError):compat.transition(before,again,event)
        self.assertEqual(before['native'],after['native'])

    def test_even_legitimate_duration_application_after_search_prepare_requires_new_plan(self):
        before=fixture();event=self.event(before);after=applied(before,self.data)
        with self.assertRaises(CatalogError):compat.transition(before,after,event)

    def test_legacy_native_and_other_protected_timestamps_cannot_change_with_search(self):
        before=applied(fixture(),self.data);event=self.event(before)
        for key in ['legacy','native','reviews','raw']:
            after=self.appended(before,event)
            if key=='legacy':after[key][0]['applied_at']='changed'
            elif key=='native':after[key]['rows'][0]['applied_at']='changed'
            elif key=='reviews':after[key]['rows'][0][0]['created_at']='changed'
            else:after[key]['catalog'][0]['title']+='changed'
            with self.subTest(field=key),self.assertRaises(CatalogError):compat.transition(before,after,event)

    def test_missing_schema_corrupt_latest_and_unrequested_event_body_fields_are_held(self):
        for mutation in ['schema','hash','extra']:
            events=copy.deepcopy(fixture()['events'])
            if mutation=='schema':events['schema_present']=False
            elif mutation=='hash':events['rows'][-1]['event_sha']='f'*64
            else:
                row=events['rows'][-1];body=compat.stage.collect.strict_json(row['event_body']);body['extra']='untrusted'
                row['event_body']=compat.stage.canonical(body)
            with self.subTest(mutation=mutation),self.assertRaises(CatalogError):compat.validate_events(events,self.payload)

    def test_sql_writes_only_search_events_and_locks_before_any_consistent_read(self):
        for before in [fixture(),applied(fixture(),self.data)]:
            sql=compat.execution_sql(self.ctx,self.compiled,self.expected,before,self.event(before),False)
            self.assertEqual(1,sql.count('INSERT INTO `'+compat.search.TABLE+'`'))
            self.assertNotIn('UPDATE contents',sql);self.assertNotIn('CREATE TABLE `'+compat.runtime.TABLE+'`',sql)
            self.assertNotIn('INSERT INTO '+compat.runtime.TABLE,sql)
            self.assertIn('HEX(CAST(e.payload AS CHAR))',sql)
            first_gate=sql.index('COALESCE',sql.index('START TRANSACTION;'))
            self.assertLess(sql.index('FROM '+compat.runtime.review.legacy.TABLE+' ORDER BY'),first_gate)
            if before['native']['schema_present']:
                self.assertLess(sql.index('FROM '+compat.runtime.TABLE+' ORDER BY'),first_gate)
            self.assertEqual(1,sql.count('COMMIT;'))
            self.assertLess(len(sql.encode()),10_000_000)

    def test_replay_has_no_event_insert_and_does_not_create_native_schema(self):
        before=applied(fixture(),self.data);event=self.event(before);after=self.appended(before,event)
        sql=compat.execution_sql(self.ctx,self.compiled,self.expected,after,event,True)
        self.assertNotIn('INSERT INTO `'+compat.search.TABLE+'`',sql)
        self.assertNotIn('CREATE TABLE `'+compat.runtime.TABLE+'`',sql)

    def test_pinned_plan_rebuild_and_input_sql_resource_code_tampering(self):
        out=self.folder()/'plan';state=applied(fixture(),self.data)
        with patch.object(compat,'current',return_value=(state,'ALREADY_APPLIED')):
            plan=compat.prepare(Mock(),0,'Offline synthetic plan',out,'2026-11-27T03:00:00+00:00')
        compat.load_plan(out/'plan.json',plan['plan_sha256'])
        for name in ['input/collection.json','before.json','event.json','execution.sql']:
            file=out/name;old=file.read_bytes();file.write_bytes(old+b' ')
            with self.subTest(file=name),self.assertRaises(CatalogError):compat.load_plan(out/'plan.json',plan['plan_sha256'])
            file.write_bytes(old)
        with patch.object(compat,'code_hashes',return_value={}),self.assertRaises(CatalogError):compat.load_plan(out/'plan.json',plan['plan_sha256'])
        fake=self.folder()/'resource.json';fake.write_bytes(compat.search.RESOURCE.read_bytes()+b' ')
        with patch.object(compat.search,'RESOURCE',fake),self.assertRaises(CatalogError):compat.load_plan(out/'plan.json',plan['plan_sha256'])

    def test_original_runtime_and_review_plans_still_reconstruct_without_changes(self):
        path=compat.ROOT/'target/metadata-runtime-dry-run-20261127/validated-plan/plan.json'
        plan=compat.stage.collect.load_json(path)
        self.assertEqual('0a66f65827409876a30be22acaa9852f16612daf40c5f44f3fad6fa10605ebce',plan['plan_sha256'])
        compat.runtime.load_plan(path,plan['plan_sha256'])
        compat.app.load_plan(compat.search.BASE_PLAN,compat.search.BASE_PLAN_SHA)

    def test_application_or_fake_adapter_rejected_before_query_and_cli_has_no_apply(self):
        for db in [Mock(),object.__new__(compat.LocalCatalog)]:
            with self.assertRaises(CatalogError):compat.apply_owned(db,'unused','f'*64,self.folder()/'attempt')
            if isinstance(db,Mock):db.run.assert_not_called()
        with patch('sys.stderr',new_callable=io.StringIO),self.assertRaises(SystemExit):
            compat.main(['apply','--action','disable','--reason','test','--output','unused'])

    def test_errors_are_sanitized_and_existing_outputs_preserved(self):
        with patch.object(compat,'prepare',side_effect=CatalogError('PRIVATE')),patch.object(compat,'LocalCatalog'),patch('sys.stderr',new_callable=io.StringIO) as err:
            self.assertEqual(1,compat.main(['prepare','--action','disable','--reason','test','--output',str(self.folder()/'out')]))
        self.assertNotIn('PRIVATE',err.getvalue())
        existing=self.folder();marker=existing/'keep';marker.write_text('original')
        with patch.object(compat,'LocalCatalog') as db,patch('sys.stderr',new_callable=io.StringIO):
            self.assertEqual(1,compat.main(['prepare','--action','disable','--reason','test','--output',str(existing)]))
        db.assert_not_called();self.assertEqual('original',marker.read_text())


if __name__=='__main__':unittest.main()
