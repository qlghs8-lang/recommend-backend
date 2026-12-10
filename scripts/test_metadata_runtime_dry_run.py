"""Native lineage, preservation, generated plans and capability boundaries."""
import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import metadata_runtime_dry_run as run
from catalog_pool import CatalogError, digest


def fixture():
    saved = run.stage.collect.load_json(run.ROOT/'target/metadata-runtime-review-20261127/live/read-only-state.json', 12_000_000)
    return {'environment':saved['environment'], 'raw':saved['metadata']['metadata']['raw'],
            'reviews':saved['metadata']['metadata']['reviews'], 'events':saved['metadata']['events'],
            'runtime':saved['runtime'], 'legacy':saved['legacy_provenance'],
            'native':{'schema_present':False,'rows':[]},
            'descriptors':{k:([{'table':run.review.legacy.TABLE,'enforced':'YES','clause':s} for s in
                ['(`minutes` between 1 and 1440)', "(`target_field` in (_utf8mb4\\'runtime_minutes\\',_utf8mb4\\'episode_runtime_minutes\\'))"]] if k=='checks' else []) for k in run.descriptor_queries()}}


def applied(before, data):
    state = copy.deepcopy(before)
    for key in ['raw','runtime']:
        by_id = {r['id']:r for r in state[key]['catalog' if key=='raw' else 'contents']}
        for row in data['candidates']: by_id[row['content_id']][row['target_field']] = row['minutes']
    state['native'] = {'schema_present':True,'rows':[r|{'applied_at':'2026-11-27T01:00:00.000000Z'} for r in run.proofs(data)]}
    return state


class NativeRuntimeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ctx, cls.compiled, cls.expected = run.search.fixed_context()
        cls.data = run.review.packet(cls.ctx, cls.compiled)

    def folder(self):
        root = run.ROOT/'target/metadata-runtime-dry-run-unit-tmp'; root.mkdir(parents=True,exist_ok=True)
        temp = tempfile.TemporaryDirectory(dir=root); self.addCleanup(temp.cleanup)
        return Path(temp.name)

    def test_native_proofs_retain_exact_original_lineage_and_movie_tv_scopes(self):
        rows = run.proofs(self.data)
        self.assertEqual(20,len(rows))
        for row, candidate in zip(rows,self.data['candidates']):
            self.assertEqual(candidate,row['evidence']['candidate'])
            self.assertEqual(self.data['release_sha256'],row['release_sha'])
            self.assertEqual(self.data['collection_sha256'],row['evidence']['collection_sha256'])
        self.assertNotIn('proposal_sha256',str(rows))

    def test_pending_and_complete_replay_only_normalize_the_twenty_expected_fields(self):
        before = fixture(); after = applied(before,self.data)
        self.assertEqual('PENDING',run.validate_state(self.ctx,self.expected,self.data,before))
        self.assertEqual('ALREADY_APPLIED',run.validate_state(self.ctx,self.expected,self.data,after))
        run.allowed_transition(before,after,self.data)
        normalized = run.normalized(after,self.data)
        self.assertEqual(before['raw'],normalized['raw']); self.assertEqual(before['runtime'],normalized['runtime'])
        self.assertEqual(before['legacy'],after['legacy'])

    def test_partial_missing_modified_and_unrelated_proofs_are_never_adopted(self):
        for mutation in ['partial','missing','minutes','timestamp','extra','json_number_type']:
            before = fixture(); after = applied(before,self.data)
            if mutation == 'partial': after['native']['rows'].pop()
            elif mutation == 'missing': after['native']['rows'] = []
            elif mutation == 'minutes': after['native']['rows'][0]['minutes'] += 1
            elif mutation == 'extra': after['native']['rows'].append(after['native']['rows'][0])
            elif mutation == 'json_number_type':
                row=after['native']['rows'][0]['evidence']['candidate'];row['minutes']=float(row['minutes'])
            else:
                before = copy.deepcopy(after); after['native']['rows'][0]['applied_at'] = 'changed'
            with self.subTest(mutation=mutation),self.assertRaises(CatalogError):
                run.validate_state(self.ctx,self.expected,self.data,after)
                run.allowed_transition(before,after,self.data)

    def test_protected_changes_are_blocked_even_after_complete_application(self):
        for mutation in ['title','mapping','raw','review','event','legacy','schema']:
            before = fixture(); after = applied(before,self.data)
            if mutation == 'title': after['raw']['catalog'][0]['title'] += 'changed'
            elif mutation == 'mapping': after['raw']['mappings'][0]['tmdb_id'] += 1
            elif mutation == 'raw': after['raw']['metadata'][run.stage.TABLES[0]][0]['created_at'] = 'changed'
            elif mutation == 'review': after['reviews']['rows'][0][0]['created_at'] = 'changed'
            elif mutation == 'event': after['events']['rows'][0]['created_at'] = 'changed'
            elif mutation == 'legacy': after['legacy'][0]['applied_at'] = 'changed'
            else: after['descriptors']['tables'].append({'name':'changed'})
            with self.subTest(mutation=mutation),self.assertRaises(CatalogError): run.allowed_transition(before,after,self.data)

    def test_legacy_weakened_checks_are_not_accepted(self):
        state = fixture(); state['descriptors']['checks'][0]['enforced'] = 'NO'
        with self.assertRaises(CatalogError):run.validate_state(self.ctx,self.expected,self.data,state)

    def test_all_locks_and_state_gates_precede_twenty_updates_and_no_legacy_dml(self):
        before = fixture()
        sql = run.execution_sql(self.ctx,self.compiled,self.expected,self.data,before,'PENDING')
        self.assertEqual(20,sql.count('UPDATE contents SET'))
        first_update = sql.index('UPDATE contents SET')
        for table in [*run.app.review.TABLES,run.search.TABLE,run.review.legacy.TABLE,run.TABLE]:
            lock = sql.index('FROM '+('`'+table+'`' if table in run.app.review.TABLES or table==run.search.TABLE else table)+' ORDER BY')
            self.assertLess(lock,sql.index('COALESCE',sql.index('START TRANSACTION;')))
            self.assertLess(lock,first_update)
        self.assertLess(sql.index('GET_LOCK'),sql.index('CREATE TABLE `'+run.TABLE))
        self.assertEqual(1,sql.count('COMMIT;'))
        self.assertNotIn('UPDATE catalog_',sql)
        self.assertNotIn('INSERT INTO catalog_runtime_enrichments',sql)
        self.assertIn('WHERE',sql);self.assertIn('`runtime_minutes` IS NULL',sql)

    def test_replay_sql_contains_no_content_or_proof_writes(self):
        sql = run.execution_sql(self.ctx,self.compiled,self.expected,self.data,applied(fixture(),self.data),'ALREADY_APPLIED')
        self.assertNotIn('UPDATE contents SET',sql)
        self.assertNotIn('INSERT INTO '+run.TABLE,sql)
        self.assertNotIn('CREATE TABLE `'+run.TABLE,sql)

    def test_application_adapter_and_fake_owned_adapter_are_refused_without_query(self):
        for db in [Mock(),Mock(spec=run.stage.OwnedScratch),object.__new__(run.LocalCatalog)]:
            with self.subTest(adapter=type(db)),self.assertRaises(CatalogError):
                run.apply_owned(db,'absent','f'*64,self.folder()/'attempt')
            if isinstance(db,Mock):db.run.assert_not_called()

    def test_generated_plan_reconstructs_offline_and_tampering_is_refused(self):
        out = self.folder()/'plan'
        with patch.object(run,'read_current',return_value=(fixture(),'PENDING')):
            plan = run.prepare(Mock(),out)
        run.load_plan(out/'plan.json',plan['plan_sha256'])
        for name in ['execution.sql','runtime-packet.json','input/decisions.json','before.json']:
            path = out/name; original = path.read_bytes(); path.write_bytes(original+b' ')
            with self.subTest(file=name),self.assertRaises(CatalogError):run.load_plan(out/'plan.json',plan['plan_sha256'])
            path.write_bytes(original)
        with patch.object(run,'code_hashes',return_value={}),self.assertRaises(CatalogError):run.load_plan(out/'plan.json',plan['plan_sha256'])

    def test_read_drift_has_no_success_plan(self):
        with patch.object(run,'read_once',side_effect=[(fixture(),'PENDING'),({},'PENDING')]),self.assertRaises(CatalogError):
            run.read_current(Mock(),self.ctx,self.compiled,self.expected,self.data)

    def test_cli_errors_hide_details_and_has_no_apply_command(self):
        with patch.object(run,'prepare',side_effect=CatalogError('PRIVATE')),patch.object(run,'LocalCatalog'),patch('sys.stderr',new_callable=io.StringIO) as err:
            self.assertEqual(1,run.main(['plan','--output',str(self.folder()/'plan')]))
        self.assertNotIn('PRIVATE',err.getvalue())
        with patch('sys.stderr',new_callable=io.StringIO),self.assertRaises(SystemExit):run.main(['apply','--output','unused'])


if __name__ == '__main__':unittest.main()
