"""Fixed public histories; all writes exclusively in newly owned UUID schemas."""
from datetime import datetime
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import metadata_search_runtime_compat as compat
from catalog_pool import CatalogError,LocalCatalog,sql_value,write_json
from test_metadata_storage_mysql import seed


def insert_rows(table,columns,rows):
    sql=''
    for row in rows:
        compat.require(set(row)==set(columns))
        values=[]
        for key,kind in columns.items():
            if isinstance(kind,tuple):kind=kind[0]
            value=row[key]
            if kind.lower()=='json':values.append('CAST('+sql_value(compat.stage.canonical(value))+' AS JSON)')
            elif key in ('created_at','applied_at'):values.append(sql_value(datetime.fromisoformat(value.replace('Z','+00:00')).strftime('%Y-%m-%d %H:%M:%S.%f')))
            else:values.append(sql_value(value))
        sql+='INSERT INTO '+table+' ('+','.join('`'+k+'`' for k in columns)+') VALUES ('+','.join(values)+');\n'
    return sql


def add_native_fixture(db,data):
    compat.require(type(db) is compat.stage.OwnedScratch and db.owned)
    sql=compat.runtime.DDL
    for row in data['candidates']:
        sql+=f'UPDATE contents SET `{row["target_field"]}`={row["minutes"]} WHERE id={row["content_id"]} AND `{row["target_field"]}` IS NULL;\n'
    # Explicit synthetic application timestamp; source HTTP evidence stays real.
    rows=[r|{'applied_at':'2026-11-27T04:00:00.000000Z'} for r in compat.runtime.proofs(data)]
    sql+=insert_rows(compat.runtime.TABLE,compat.runtime.COLS,rows)
    db.run(sql)


def seed_history(db,ctx,saved,data,native=True):
    compat.require(type(db) is compat.stage.OwnedScratch and db.owned)
    seed(db,ctx['bundle'])
    sql='ALTER TABLE contents MODIFY type VARCHAR(10) NOT NULL;\nDROP TABLE catalog_runtime_enrichments;\n'
    sql+=compat.runtime.review.legacy.DDL+compat.stage.schema_sql()+compat.app.review.schema_sql()+compat.search.DDL
    sql+=insert_rows(compat.runtime.review.legacy.TABLE,compat.runtime.review.legacy.COLS,saved['legacy_provenance'])
    for table in compat.stage.TABLES:sql+=insert_rows(table,compat.stage.COLS[table],saved['metadata']['metadata']['raw']['metadata'][table])
    for i,table in enumerate(compat.app.review.TABLES):
        rows=saved['metadata']['metadata']['reviews']['rows'][i]
        if i==0:rows=sorted(rows,key=lambda r:r['parent_sha'] is not None)
        sql+=insert_rows(table,compat.app.review.COLS[i]|{'created_at':'datetime(6)'},rows)
    sql+=insert_rows(compat.search.TABLE,compat.search.COLS,saved['metadata']['events']['rows'])
    db.run(sql)
    if native:add_native_fixture(db,data)


@unittest.skipUnless(os.environ.get('METADATA_STAGE_MYSQL_TEST')=='true','Owned-schema opt-in required')
class SearchRuntimeCompatMysqlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx,cls.compiled,cls.expected=compat.search.fixed_context()
        cls.data=compat.runtime.review.packet(cls.ctx,cls.compiled);cls.payload=compat.search.view_payload(cls.ctx,cls.compiled)
        cls.saved=compat.stage.collect.load_json(compat.ROOT/'target/metadata-runtime-review-20261127/live/read-only-state.json',12_000_000)

    def setUp(self):
        self.folder=compat.ROOT/'target/metadata-search-runtime-compat-20261127'/('mysql-'+uuid4().hex[:8])
        self.db=compat.stage.OwnedScratch(LocalCatalog());self.addCleanup(self.db.close)
        native=self._testMethodName!='test_null_baseline_and_new_duration_application_require_separate_plans'
        seed_history(self.db,self.ctx,self.saved,self.data,native)
        self.before=self.current();self.serial=0

    def current(self):return compat.current(self.db,self.ctx,self.compiled,self.expected,self.data,self.payload)[0]

    def prepare(self,enabled=0,name='withdraw'):
        return compat.prepare(self.db,enabled,'Owned compatibility validation',self.folder/name)

    def apply(self,plan,name='withdraw'):
        self.serial+=1
        return compat.apply_owned(self.db,self.folder/name/'plan.json',plan['plan_sha256'],self.folder/f'attempt-{self.serial}')

    def test_applied_twenty_supports_withdraw_reenable_replay_and_preserves_all_proofs(self):
        with self.assertRaises(CatalogError):compat.search.current(self.db,self.ctx,self.expected,self.payload)
        off=self.prepare();self.assertEqual('ALREADY_APPLIED',off['prepared_runtime_status'])
        self.assertEqual(1,self.apply(off)['inserted']);saved=self.current()
        self.assertEqual(0,self.apply(off)['inserted']);self.assertEqual(saved,self.current())
        on=self.prepare(1,'enable');self.assertEqual('SEARCH_ENABLED',self.apply(on,'enable')['state'])
        off2=self.prepare(0,'withdraw-again');self.assertEqual(1,self.apply(off2,'withdraw-again')['inserted'])
        with self.assertRaises(CatalogError):self.apply(off)
        after=self.current();self.assertEqual([1,0,1,0],[r['enabled'] for r in after['events']['rows']])
        for field in after:
            if field!='events':self.assertEqual(self.before[field],after[field])
        self.assertEqual(20,len(after['native']['rows']));self.assertEqual(21,len(after['legacy']))
        self.assertEqual('77\t77',self.db.run('SELECT MIN(view_count),MAX(view_count) FROM contents;').strip())
        self.assertEqual(self.payload,after['events']['rows'][-1]['payload'])
        write_json(self.folder/'verification.json',{'state':'PASS','event_states':[1,0,1,0],'replay':0,'native_preserved':20,'legacy_preserved':21,'raw_preserved':1048,'reviews_preserved':1537,'application_db_writes':0})

    def test_null_baseline_and_new_duration_application_require_separate_plans(self):
        off=self.prepare();self.assertEqual('PENDING',off['prepared_runtime_status'])
        self.assertEqual(1,self.apply(off)['inserted']);self.assertFalse(compat.runtime.read_native(self.db)['schema_present'])
        on=self.prepare(1,'pending-enable');add_native_fixture(self.db,self.data)
        with self.assertRaises(CatalogError):self.apply(on,'pending-enable')
        fresh=self.prepare(1,'fresh-enable');self.assertEqual('ALREADY_APPLIED',fresh['prepared_runtime_status'])
        self.assertEqual(1,self.apply(fresh,'fresh-enable')['inserted'])

    def test_event_rollback_lost_ack_and_postcheck_failure_explicit_replay(self):
        plan=self.prepare();original=self.db.run
        def fail(sql):return original(sql.replace("COMMIT; SELECT '__COMPAT_SEARCH_COMMITTED__'","INSERT INTO metadata_gate VALUES(1); COMMIT; SELECT '__COMPAT_SEARCH_COMMITTED__'"))
        with patch.object(self.db,'run',side_effect=fail),self.assertRaises(CatalogError):self.apply(plan)
        self.assertEqual(self.before,self.current())
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',compat.stage.collect.load_json(self.folder/'attempt-1/result.json')['state'])
        def lose(sql):
            result=original(sql)
            return '' if '__COMPAT_SEARCH_ACK__' in sql else result
        with patch.object(self.db,'run',side_effect=lose),self.assertRaises(CatalogError):self.apply(plan)
        saved=self.current();self.assertEqual(0,self.apply(plan)['inserted']);self.assertEqual(saved,self.current())
        read=compat.current;calls=0
        def unavailable(*args):
            nonlocal calls
            calls+=1
            if calls==2:raise CatalogError('Injected postcheck failure')
            return read(*args)
        with patch.object(compat,'current',side_effect=unavailable),self.assertRaises(CatalogError):self.apply(plan)
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',compat.stage.collect.load_json(self.folder/f'attempt-{self.serial}/result.json')['state'])
        self.assertEqual(0,self.apply(plan)['inserted']);self.assertEqual(saved,self.current())

    def test_post_preflight_numeric_proof_and_catalog_history_races_are_held(self):
        plan=self.prepare();original=self.db.run
        target=compat.runtime.TABLE
        cases=[
            (f"UPDATE {target} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111.5) WHERE content_id=156; UPDATE {target} SET evidence=JSON_SET(evidence,'$.candidate.minutes',CAST('111.0' AS JSON)) WHERE content_id=156;",
             f"UPDATE {target} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111.5) WHERE content_id=156; UPDATE {target} SET evidence=JSON_SET(evidence,'$.candidate.minutes',111) WHERE content_id=156;"),
            ("UPDATE contents SET genres='CHANGED' WHERE id=156;",'UPDATE contents SET genres='+sql_value(self.ctx['public'][156]['genres'])+' WHERE id=156;'),
            ("UPDATE catalog_runtime_enrichments SET applied_at=DATE_ADD(applied_at,INTERVAL 1 SECOND);","UPDATE catalog_runtime_enrichments SET applied_at=DATE_SUB(applied_at,INTERVAL 1 SECOND);"),
            (f'UPDATE {compat.search.TABLE} SET created_at=DATE_ADD(created_at,INTERVAL 1 SECOND);',f'UPDATE {compat.search.TABLE} SET created_at=DATE_SUB(created_at,INTERVAL 1 SECOND);')]
        for index,(mutation,restore) in enumerate(cases):
            raced=False
            def race(sql):
                nonlocal raced
                if '-- RUNTIME_COMPAT_SEARCH' in sql and not raced:raced=True;original(mutation)
                return original(sql)
            with self.subTest(case=index),patch.object(self.db,'run',side_effect=race),self.assertRaises(CatalogError):self.apply(plan)
            self.assertTrue(raced);self.assertEqual(1,len(compat.search.read_events(self.db,self.payload)['rows']))
            original(restore);self.assertEqual(self.before,self.current())

    def test_plan_tampering_partial_proofs_and_weakened_native_schema_are_not_adopted(self):
        plan=self.prepare()
        for name in ['input/decisions.json','execution.sql','before.json']:
            file=self.folder/'withdraw'/name;old=file.read_bytes();file.write_bytes(old+b' ')
            with self.subTest(file=name),patch.object(self.db,'run') as query,self.assertRaises(CatalogError):self.apply(plan)
            query.assert_not_called();file.write_bytes(old)
        with patch.object(compat,'code_hashes',return_value={}),patch.object(self.db,'run') as query,self.assertRaises(CatalogError):self.apply(plan)
        query.assert_not_called()
        self.db.run(f'DELETE FROM {compat.runtime.TABLE} WHERE content_id=156;')
        with self.assertRaises(CatalogError):self.prepare(0,'partial')
        self.assertEqual(1,len(compat.search.read_events(self.db,self.payload)['rows']))
        row=next(r for r in self.before['native']['rows'] if r['content_id']==156)
        self.db.run(insert_rows(compat.runtime.TABLE,compat.runtime.COLS,[row]))
        self.assertEqual(self.before,self.current())
        name=self.db.run("SELECT CONSTRAINT_NAME FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME="+sql_value(compat.runtime.TABLE)+" AND CONSTRAINT_TYPE='CHECK' ORDER BY CONSTRAINT_NAME LIMIT 1;").strip()
        self.assertRegex(name,r'^catalog_metadata_runtime_enrichments_chk_\d+$')
        self.db.run(f'ALTER TABLE {compat.runtime.TABLE} DROP CHECK `{name}`;')
        with self.assertRaises(CatalogError):self.prepare(0,'weakened-native-schema')
        self.assertEqual(1,len(compat.search.read_events(self.db,self.payload)['rows']))


if __name__=='__main__':unittest.main()
