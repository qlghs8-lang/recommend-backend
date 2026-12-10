"""Service application code exercised only against newly owned UUID databases."""
import os
import unittest
from unittest.mock import patch
from uuid import uuid4

import apply_metadata_runtime_release as live
from catalog_pool import CatalogError,LocalCatalog,sql_value
from test_metadata_search_runtime_compat_mysql import seed_history


@unittest.skipUnless(os.environ.get('METADATA_STAGE_MYSQL_TEST')=='true','Owned-schema opt-in required')
class MetadataRuntimeApplicationMysqlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx,cls.compiled,cls.expected=live.runtime.search.fixed_context()
        cls.data=live.runtime.review.packet(cls.ctx,cls.compiled);cls.payload=live.runtime.search.view_payload(cls.ctx,cls.compiled)
        cls.saved=live.stage.collect.load_json(live.ROOT/'target/metadata-runtime-review-20261127/live/read-only-state.json',12_000_000)

    def setUp(self):
        self.folder=live.ROOT/'target/metadata-runtime-application-20261127'/('mysql-'+uuid4().hex[:8])
        self.db=live.stage.OwnedScratch(LocalCatalog());self.addCleanup(self.db.close)
        seed_history(self.db,self.ctx,self.saved,self.data,native=self._testMethodName=='test_search_ack_loss_replay_and_later_event_rejects_stale_plan')
        self.before=self.current();self.serial=0

    def current(self):return live.compat.current(self.db,self.ctx,self.compiled,self.expected,self.data,self.payload)[0]

    def prepare(self,name='runtime',enabled=None):
        return live.prepare(self.db,'runtime' if enabled is None else 'search',self.folder/name,enabled,
                            None if enabled is None else 'Owned service-path validation')

    def apply(self,plan,name='runtime'):
        self.serial+=1
        return live.apply_plan(self.db,self.folder/name/'plan.json',plan['plan_sha256'],self.folder/f'attempt-{self.serial}')

    def test_twenty_apply_replay_and_compatible_withdraw_enable_preserve_all_history(self):
        plan=self.prepare();self.assertEqual(20,self.apply(plan)['updated'])
        applied=self.current();live.runtime_transition(self.before,applied,self.data)
        self.assertEqual(20,len(applied['native']['rows']));self.assertEqual(0,self.apply(plan)['updated']);self.assertEqual(applied,self.current())
        off=self.prepare('withdraw',0);self.assertEqual(1,self.apply(off,'withdraw')['inserted'])
        self.assertEqual(0,self.apply(off,'withdraw')['inserted'])
        on=self.prepare('enable',1);self.assertEqual('SEARCH_ENABLED',self.apply(on,'enable')['state'])
        after=self.current()
        self.assertEqual([1,0,1],[r['enabled'] for r in after['events']['rows']])
        self.assertEqual({k:v for k,v in applied.items() if k!='events'},{k:v for k,v in after.items() if k!='events'})

    def test_runtime_rollback_empty_ddl_ack_loss_and_explicit_zero_replay(self):
        plan=self.prepare();original=self.db.run
        def fail(sql):return original(sql.replace("COMMIT; SELECT '__NATIVE_RUNTIME_COMMITTED__'","INSERT INTO metadata_gate VALUES(1); COMMIT; SELECT '__NATIVE_RUNTIME_COMMITTED__'"))
        with patch.object(self.db,'run',side_effect=fail),self.assertRaises(CatalogError):self.apply(plan)
        empty=self.current();self.assertEqual({'schema_present':True,'rows':[]},empty['native'])
        live.runtime_transition(self.before,empty,self.data)
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',live.stage.collect.load_json(self.folder/'attempt-1/result.json')['state'])
        def lose(sql):
            result=original(sql)
            return '' if '__NATIVE_RUNTIME_ACK__' in sql else result
        with patch.object(self.db,'run',side_effect=lose),self.assertRaises(CatalogError):self.apply(plan)
        saved=self.current();self.assertEqual(0,self.apply(plan)['updated']);self.assertEqual(saved,self.current())
        self.assertFalse(live.stage.collect.load_json(self.folder/'attempt-3/result.json')['application_db_writes'])

    def test_preflight_and_sql_races_do_not_apply_unproven_durations(self):
        plan=self.prepare();original=self.db.run
        # A legitimate search change invalidates the prepared runtime plan.
        off=self.prepare('withdraw',0);self.apply(off,'withdraw')
        with self.assertRaises(CatalogError):self.apply(plan)
        fresh=self.prepare('fresh');before=self.current()
        fired=False
        def race(sql):
            nonlocal fired
            if '__NATIVE_RUNTIME_ACK__' in sql and not fired:
                fired=True
                original("UPDATE contents SET genres=CONCAT(genres,',race') WHERE id=156;")
            return original(sql)
        with patch.object(self.db,'run',side_effect=race),self.assertRaises(CatalogError):self.apply(fresh,'fresh')
        self.assertTrue(fired)
        # Restore only the deliberate test-owned mutation, then inspect rollback.
        genres=next(r['genres'] for r in before['raw']['catalog'] if r['id']==156)
        original('UPDATE contents SET genres='+sql_value(genres)+' WHERE id=156;')
        after=self.current();live.runtime_transition(before,after,self.data)
        self.assertEqual([],after['native']['rows']);self.assertEqual(before['events'],after['events'])

    def test_search_ack_loss_replay_and_later_event_rejects_stale_plan(self):
        plan=self.prepare('withdraw',0);original=self.db.run
        def lose(sql):
            result=original(sql)
            return '' if '__COMPAT_SEARCH_ACK__' in sql else result
        with patch.object(self.db,'run',side_effect=lose),self.assertRaises(CatalogError):self.apply(plan,'withdraw')
        after=self.current();self.assertEqual(0,self.apply(plan,'withdraw')['inserted']);self.assertEqual(after,self.current())
        on=self.prepare('enable',1);self.apply(on,'enable')
        with self.assertRaises(CatalogError):self.apply(plan,'withdraw')
        self.assertEqual(self.before['native'],self.current()['native'])

    def test_numeric_proof_race_and_runtime_postcheck_failure_require_explicit_replay(self):
        plan=self.prepare();original=self.db.run;fired=False
        proof=self.before['legacy'][0];ident=proof['content_id'];value=proof['evidence']['source_value']
        self.assertIs(type(value),int)
        def race(sql):
            nonlocal fired
            if '__NATIVE_RUNTIME_ACK__' in sql and not fired:
                fired=True
                # MySQL can skip an equal numeric update; force an intermediate
                # distinct value before storing the same number as JSON DOUBLE.
                for number in (str(value)+'.5',str(value)+'.0'):
                    original('UPDATE '+live.runtime.review.legacy.TABLE+" SET evidence=JSON_SET(evidence,'$.source_value',CAST("+sql_value(number)+f' AS JSON)) WHERE content_id={ident};')
                self.assertEqual('DOUBLE',original('SELECT JSON_TYPE(evidence->\'$.source_value\') FROM '+live.runtime.review.legacy.TABLE+f' WHERE content_id={ident};').strip())
            return original(sql)
        with patch.object(self.db,'run',side_effect=race),self.assertRaises(CatalogError):self.apply(plan)
        self.assertTrue(fired)
        for number in (str(value)+'.5',str(value)):
            original('UPDATE '+live.runtime.review.legacy.TABLE+" SET evidence=JSON_SET(evidence,'$.source_value',CAST("+sql_value(number)+f' AS JSON)) WHERE content_id={ident};')
        after=self.current();live.runtime_transition(self.before,after,self.data)
        self.assertEqual([],after['native']['rows'])
        read=live.compat.current;calls=0
        def fail_postcheck(*args):
            nonlocal calls
            calls+=1
            if calls==2:raise CatalogError('Injected postcheck failure')
            return read(*args)
        with patch.object(live.compat,'current',side_effect=fail_postcheck),self.assertRaises(CatalogError):self.apply(plan)
        saved=self.current();self.assertEqual(20,len(saved['native']['rows']))
        self.assertEqual('FAILED_OR_UNACKNOWLEDGED',live.stage.collect.load_json(self.folder/'attempt-2/result.json')['state'])
        self.assertEqual(0,self.apply(plan)['updated']);self.assertEqual(saved,self.current())


if __name__=='__main__':unittest.main()
