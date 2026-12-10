"""Real fixed public evidence; all DDL/DML only in new UUID-owned schemas."""
from datetime import datetime
import os
import threading
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

import metadata_runtime_dry_run as run
from catalog_pool import CatalogError,LocalCatalog,sql_value,write_json
from test_metadata_storage_mysql import seed


@unittest.skipUnless(os.environ.get('METADATA_STAGE_MYSQL_TEST')=='true','Owned-schema opt-in required')
class NativeRuntimeMysqlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx,cls.compiled,cls.expected = run.search.fixed_context()
        cls.data = run.review.packet(cls.ctx,cls.compiled)
        cls.saved = run.stage.collect.load_json(run.ROOT/'target/metadata-runtime-review-20261127/live/read-only-state.json',12_000_000)

    def setUp(self):
        self.folder = run.ROOT/'target/metadata-runtime-dry-run-20261127'/('mysql-'+uuid4().hex[:8])
        self.db = run.stage.OwnedScratch(LocalCatalog());self.addCleanup(self.db.close)
        seed(self.db,self.ctx['bundle'])
        # Match the real coverage schema, not the older nullable seed helper.
        self.db.run('ALTER TABLE contents MODIFY type VARCHAR(10) NOT NULL;')
        # Replay the already verified public histories directly. Earlier storage
        # tools have their own tests; each runtime test owns a fresh schema.
        sql='DROP TABLE catalog_runtime_enrichments;\n'+run.review.legacy.DDL
        sql+=run.stage.schema_sql()+'\n'+run.app.review.schema_sql()+'\n'+run.search.DDL
        def insert(table,columns,rows):
            text=''
            for row in rows:
                self.assertEqual(set(columns),set(row))
                values=[]
                for k,kind in columns.items():
                    if isinstance(kind,tuple):kind=kind[0]
                    value=row[k]
                    if kind.lower()=='json':values.append('CAST('+sql_value(run.stage.canonical(value))+' AS JSON)')
                    elif k in ('created_at','applied_at'):values.append(sql_value(datetime.fromisoformat(value.replace('Z','+00:00')).strftime('%Y-%m-%d %H:%M:%S.%f')))
                    else:values.append(sql_value(value))
                text+='INSERT INTO '+table+' ('+','.join('`'+k+'`' for k in columns)+') VALUES ('+','.join(values)+');\n'
            return text
        sql+=insert(run.review.legacy.TABLE,run.review.legacy.COLS,self.saved['legacy_provenance'])
        for table in run.stage.TABLES:sql+=insert(table,run.stage.COLS[table],self.saved['metadata']['metadata']['raw']['metadata'][table])
        for i,table in enumerate(run.app.review.TABLES):
            rows=self.saved['metadata']['metadata']['reviews']['rows'][i]
            if i==0:rows=sorted(rows,key=lambda r:r['parent_sha'] is not None)
            sql+=insert(table,run.app.review.COLS[i]|{'created_at':'datetime(6)'},rows)
        sql+=insert(run.search.TABLE,run.search.COLS,self.saved['metadata']['events']['rows'])
        self.db.run(sql)
        self.plan=run.prepare(self.db,self.folder/'plan');self.serial=0
        self.before=run.stage.collect.load_json(self.folder/'plan/before.json',12_000_000)

    def apply(self):
        self.serial+=1
        return run.apply_owned(self.db,self.folder/'plan/plan.json',self.plan['plan_sha256'],self.folder/f'attempt-{self.serial}')

    def test_actual_twenty_atomic_fills_replay_and_all_protected_state_preserved(self):
        self.assertEqual(20,self.apply()['updated'])
        after,status=run.read_current(self.db,self.ctx,self.compiled,self.expected,self.data)
        self.assertEqual('ALREADY_APPLIED',status)
        self.assertEqual(0,self.apply()['updated'])
        self.assertEqual(after,run.read_current(self.db,self.ctx,self.compiled,self.expected,self.data)[0])
        run.allowed_transition(self.before,after,self.data)
        self.assertEqual(self.before['legacy'],after['legacy'])
        self.assertEqual('77\t77',self.db.run('SELECT MIN(view_count),MAX(view_count) FROM contents;').strip())
        self.assertEqual('2026-01-01 00:00:00\t2026-01-01 00:00:00',self.db.run('SELECT MIN(fetched_at),MAX(fetched_at) FROM catalog_import_sources;').strip())
        self.assertEqual(41,sum(r['runtime_minutes'] is not None or r['episode_runtime_minutes'] is not None for r in after['raw']['catalog']))
        # Existing management commands intentionally pin the old runtime baseline.
        # Surface this compatibility requirement before any application apply.
        with self.assertRaises(CatalogError):
            run.search.current(self.db,self.ctx,self.expected,run.search.view_payload(self.ctx,self.compiled))
        write_json(self.folder/'verification.json',{'state':'PASS','updated':20,'replay':0,'legacy_preserved':21,'raw_preserved':1048,'reviews_preserved':1537,'catalog':468,'known_after':41,'application_db_writes':0})

    def test_error_after_writes_rolls_back_every_fill_and_proof_keeps_empty_ddl(self):
        original=self.db.run
        def fail(sql):return original(sql.replace('-- NATIVE_RUNTIME_WRITES_DONE','INSERT INTO metadata_gate VALUES(1);'))
        with patch.object(self.db,'run',side_effect=fail),self.assertRaises(CatalogError):self.apply()
        state,status=run.read_current(self.db,self.ctx,self.compiled,self.expected,self.data)
        self.assertEqual('PENDING',status);self.assertTrue(state['native']['schema_present']);self.assertEqual([],state['native']['rows'])
        run.allowed_transition(self.before,state,self.data)
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',run.stage.collect.load_json(self.folder/'attempt-1/result.json')['state'])
        self.assertEqual(20,self.apply()['updated'])

    def test_lost_acknowledgement_and_postcheck_failure_require_explicit_zero_replay(self):
        original=self.db.run
        def lose(sql):
            value=original(sql)
            return '' if '__NATIVE_RUNTIME_ACK__' in sql else value
        with patch.object(self.db,'run',side_effect=lose),self.assertRaises(CatalogError):self.apply()
        saved=run.read_native(self.db)
        self.assertEqual(0,self.apply()['updated']);self.assertEqual(saved,run.read_native(self.db))
        original_read=run.read_current;calls=0
        def fail(*args):
            nonlocal calls
            calls+=1
            if calls==2:raise CatalogError('Injected postcheck failure')
            return original_read(*args)
        with patch.object(run,'read_current',side_effect=fail),self.assertRaises(CatalogError):self.apply()
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',run.stage.collect.load_json(self.folder/f'attempt-{self.serial}/result.json')['state'])
        self.assertEqual(0,self.apply()['updated']);self.assertEqual(saved,run.read_native(self.db))

    def test_after_preflight_drift_of_catalog_mapping_or_legacy_is_rejected_under_locks(self):
        original=self.db.run
        for mutation,restore in [
            ("UPDATE contents SET genres='CHANGED' WHERE id=156;",'UPDATE contents SET genres='+sql_value(self.ctx['public'][156]['genres'])+' WHERE id=156;'),
            ('UPDATE catalog_import_sources SET tmdb_id=999999999 WHERE content_id=156;','UPDATE catalog_import_sources SET tmdb_id=62439 WHERE content_id=156;'),
            ("UPDATE catalog_runtime_enrichments SET applied_at=DATE_ADD(applied_at,INTERVAL 1 SECOND);", "UPDATE catalog_runtime_enrichments SET applied_at=DATE_SUB(applied_at,INTERVAL 1 SECOND);")]:
            raced=False
            def race(sql):
                nonlocal raced
                if '-- NATIVE_RUNTIME_DRY_RUN' in sql and not raced:raced=True;original(mutation)
                return original(sql)
            with self.subTest(mutation=mutation),patch.object(self.db,'run',side_effect=race),self.assertRaises(CatalogError):self.apply()
            self.assertTrue(raced);self.assertEqual([],run.read_native(self.db)['rows']);original(restore)
        self.assertEqual(20,self.apply()['updated'])

    def test_review_and_search_event_races_are_rejected_without_overwriting_them(self):
        original=self.db.run
        for table in [run.app.review.TABLES[0],run.search.TABLE]:
            raced=False
            def race(sql):
                nonlocal raced
                if '-- NATIVE_RUNTIME_DRY_RUN' in sql and not raced:
                    raced=True;original(f'UPDATE {table} SET created_at=DATE_ADD(created_at,INTERVAL 1 SECOND);')
                return original(sql)
            with self.subTest(table=table),patch.object(self.db,'run',side_effect=race),self.assertRaises(CatalogError):self.apply()
            self.assertTrue(raced);self.assertEqual([],run.read_native(self.db)['rows'])
            original(f'UPDATE {table} SET created_at=DATE_SUB(created_at,INTERVAL 1 SECOND);')

    def test_current_values_partial_application_and_proof_corruption_are_refused(self):
        self.db.run('UPDATE contents SET runtime_minutes=111 WHERE id=156;')
        with self.assertRaises(CatalogError):self.apply()
        self.assertFalse(run.read_native(self.db)['schema_present'])
        self.db.run('UPDATE contents SET runtime_minutes=NULL WHERE id=156;');self.apply()
        # MySQL may skip an equal-valued INTEGER -> DOUBLE update. Force an
        # intermediate different value, then assert the stored JSON type.
        self.db.run(f"UPDATE {run.TABLE} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111.5) WHERE content_id=156;")
        self.db.run(f"UPDATE {run.TABLE} SET evidence=JSON_SET(evidence,'$.candidate.minutes',CAST('111.0' AS JSON)) WHERE content_id=156;")
        self.assertEqual('DOUBLE',self.db.run(f"SELECT JSON_TYPE(JSON_EXTRACT(evidence,'$.candidate.minutes')) FROM {run.TABLE} WHERE content_id=156;").strip())
        with self.assertRaises(CatalogError):self.apply()
        self.db.run(f"UPDATE {run.TABLE} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111.5) WHERE content_id=156;")
        self.db.run(f"UPDATE {run.TABLE} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111) WHERE content_id=156;")
        self.db.run(f'DELETE FROM {run.TABLE} WHERE content_id=156;')
        with self.assertRaises(CatalogError):self.apply()
        self.assertEqual(19,len(run.read_native(self.db)['rows']))

    def test_native_provenance_does_not_block_existing_content_delete_cascade(self):
        self.apply()
        self.db.run('DELETE FROM contents WHERE id=156;')
        self.assertEqual('0',self.db.run(f'SELECT COUNT(*) FROM {run.TABLE} WHERE content_id=156;').strip())
        self.assertEqual('0',self.db.run('SELECT COUNT(*) FROM catalog_metadata_sources WHERE content_id=156;').strip())
        self.assertEqual('21',self.db.run('SELECT COUNT(*) FROM catalog_runtime_enrichments;').strip())

    def test_incompatible_schema_and_weakened_check_are_preserved_and_refused(self):
        self.db.run(run.DDL)
        name=self.db.run("SELECT CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME="+sql_value(run.TABLE)+" AND CONSTRAINT_TYPE='CHECK' ORDER BY CONSTRAINT_NAME LIMIT 1;").strip()
        self.assertRegex(name,r'^catalog_metadata_runtime_enrichments_chk_\d+$')
        self.db.run(f'ALTER TABLE {run.TABLE} DROP CHECK `{name}`;')
        with self.assertRaises(CatalogError):self.apply()
        self.assertEqual('0',self.db.run(f'SELECT COUNT(*) FROM {run.TABLE};').strip())

    def test_input_sql_and_code_tampering_are_rejected_before_any_database_query(self):
        for name in ['input/collection.json','execution.sql','before.json']:
            file=self.folder/'plan'/name;content=file.read_bytes();file.write_bytes(content+b' ')
            with self.subTest(file=name),patch.object(self.db,'run') as query,self.assertRaises(CatalogError):self.apply()
            query.assert_not_called();file.write_bytes(content)
        with patch.object(run,'code_hashes',return_value={}),patch.object(self.db,'run') as query,self.assertRaises(CatalogError):self.apply()
        query.assert_not_called()

    def test_shared_advisory_lock_blocks_creation_and_has_no_automatic_retry(self):
        errors=[]
        def hold():
            try:self.db.run('SELECT GET_LOCK('+sql_value(run.app.draft.LOCK)+',0); SELECT SLEEP(35); SELECT RELEASE_LOCK('+sql_value(run.app.draft.LOCK)+');')
            except CatalogError:errors.append('holder-failed')
        thread=threading.Thread(target=hold);thread.start()
        try:
            acquired=False
            for _ in range(25):
                if self.db.run('SELECT IS_USED_LOCK('+sql_value(run.app.draft.LOCK)+') IS NOT NULL;').strip()=='1':acquired=True;break
                time.sleep(.1)
            self.assertTrue(acquired)
            with self.assertRaises(CatalogError):self.apply()
            self.assertFalse(run.read_native(self.db)['schema_present'])
        finally:thread.join(timeout=40)
        self.assertFalse(thread.is_alive());self.assertEqual([],errors)


if __name__=='__main__':unittest.main()
