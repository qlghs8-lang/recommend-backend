"""Pinned native metadata NULL-fill plans; writes ONLY in newly owned test schemas.

plan --output NEW_DIR: read-only application DB preparation. No application apply CLI.
apply_owned(): test-only execution, rejects LocalCatalog before any query.
"""
import argparse
import copy
from pathlib import Path
import re
import shutil
import sys

import review_metadata_runtimes as review
from catalog_pool import CatalogError, LocalCatalog, ROOT, digest, sql_value, write_json

search = review.search
app = search.app
stage = search.stage
require = stage.require
POLICY = 'metadata-native-runtime-null-fill-dry-run-v1'
TABLE = 'catalog_metadata_runtime_enrichments'
COLS = {'content_id':'bigint', 'target_field':'varchar(32)', 'minutes':'int',
        'source_sha':'char(64)', 'release_sha':'char(64)', 'evidence':'json', 'applied_at':'datetime(6)'}
DDL = f'''CREATE TABLE `{TABLE}` (
 content_id BIGINT NOT NULL PRIMARY KEY,
 target_field VARCHAR(32) NOT NULL,
 minutes INT NOT NULL,
 source_sha CHAR(64) NOT NULL,
 release_sha CHAR(64) NOT NULL,
 evidence JSON NOT NULL,
 applied_at DATETIME(6) NOT NULL,
 KEY ix_mdr_source(source_sha), KEY ix_mdr_release(release_sha),
 FOREIGN KEY(content_id) REFERENCES contents(id) ON DELETE CASCADE,
 FOREIGN KEY(source_sha) REFERENCES catalog_metadata_sources(row_sha) ON DELETE CASCADE,
 FOREIGN KEY(release_sha) REFERENCES catalog_metadata_release_candidates(release_sha),
 CHECK(minutes BETWEEN 1 AND 1440),
 CHECK(target_field IN ('runtime_minutes','episode_runtime_minutes'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_bin;
'''
BASE_TABLES = ('contents', 'catalog_import_sources', review.legacy.TABLE, *stage.TABLES, *app.review.TABLES, search.TABLE)
INPUTS = app.INPUTS
ARTIFACTS = ('before.json', 'runtime-packet.json', 'migration.sql', 'execution.sql')


def code_hashes():
    names = set(search.code_hashes()) | {'scripts/review_metadata_runtimes.py',
        'scripts/metadata_runtime_dry_run.py', 'scripts/apply_runtime_enrichment.py',
        'scripts/runtime_detail_dry_run.py', 'scripts/audit_runtime_coverage.py'}
    return {n: app.draft.file_sha(ROOT/n) for n in sorted(names)}


def descriptor_queries():
    # Static metadata expressions; data/CLI values never become identifiers.
    where = 'TABLE_SCHEMA=DATABASE() AND TABLE_NAME IN ('+','.join(map(sql_value, BASE_TABLES))+')'
    specs = {
        'tables': ('information_schema.TABLES', where,
                   "'table',TABLE_NAME,'engine',ENGINE,'kind',TABLE_TYPE,'collation',TABLE_COLLATION"),
        'columns': ('information_schema.COLUMNS', where,
                    "'table',TABLE_NAME,'name',COLUMN_NAME,'position',ORDINAL_POSITION,'type',COLUMN_TYPE,'nullable',IS_NULLABLE,'default',COLUMN_DEFAULT,'extra',EXTRA,'generation',GENERATION_EXPRESSION,'collation',COLLATION_NAME"),
        'indexes': ('information_schema.STATISTICS', where,
                    "'table',TABLE_NAME,'name',INDEX_NAME,'non_unique',NON_UNIQUE,'position',SEQ_IN_INDEX,'column',COLUMN_NAME,'prefix',SUB_PART,'expression',EXPRESSION"),
        'foreign': ('information_schema.KEY_COLUMN_USAGE k JOIN information_schema.REFERENTIAL_CONSTRAINTS r ON k.CONSTRAINT_SCHEMA=r.CONSTRAINT_SCHEMA AND k.CONSTRAINT_NAME=r.CONSTRAINT_NAME AND k.TABLE_NAME=r.TABLE_NAME',
                    'k.'+where.replace('TABLE_NAME', 'k.TABLE_NAME')+ ' AND k.REFERENCED_TABLE_NAME IS NOT NULL',
                    "'table',k.TABLE_NAME,'name',k.CONSTRAINT_NAME,'column',k.COLUMN_NAME,'parent_schema',k.REFERENCED_TABLE_SCHEMA,'parent',k.REFERENCED_TABLE_NAME,'parent_column',k.REFERENCED_COLUMN_NAME,'delete',r.DELETE_RULE,'update',r.UPDATE_RULE"),
        'checks': ('information_schema.TABLE_CONSTRAINTS t JOIN information_schema.CHECK_CONSTRAINTS c ON t.CONSTRAINT_SCHEMA=c.CONSTRAINT_SCHEMA AND t.CONSTRAINT_NAME=c.CONSTRAINT_NAME',
                   't.'+where.replace('TABLE_NAME', 't.TABLE_NAME')+" AND t.CONSTRAINT_TYPE='CHECK'",
                   "'table',t.TABLE_NAME,'name',t.CONSTRAINT_NAME,'clause',c.CHECK_CLAUSE,'enforced',t.ENFORCED"),
        'triggers': ('information_schema.TRIGGERS', 'TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE IN ('+','.join(map(sql_value, BASE_TABLES))+')',
                     "'table',EVENT_OBJECT_TABLE,'name',TRIGGER_NAME,'timing',ACTION_TIMING,'event',EVENT_MANIPULATION,'action',ACTION_STATEMENT")}
    return {k: (source, cond, 'JSON_OBJECT('+expr+')') for k, (source, cond, expr) in specs.items()}


def read_descriptors(db):
    result = {}
    for key, (source, cond, expr) in descriptor_queries().items():
        rows = [review.strict_json(line) for line in db.run('SET SESSION MAX_EXECUTION_TIME=8000; SELECT '+expr+' FROM '+source+' WHERE '+cond+' LIMIT 5001;').splitlines() if line]
        require(len(rows) <= 5000)
        result[key] = sorted(rows, key=stage.canonical)
    require(not result['triggers'], 'Unexpected triggers; review required before planning.')
    return result


def descriptor_guard(descriptors):
    tests = []
    for key, (source, cond, expr) in descriptor_queries().items():
        tests.append(f'(SELECT COUNT(*) FROM {source} WHERE {cond})={len(descriptors[key])}')
        for row in descriptors[key]:
            tests.append(f'(SELECT COUNT(*) FROM {source} WHERE {cond} AND {expr}=CAST({sql_value(stage.canonical(row))} AS JSON))=1')
    return ' AND '.join('('+t+')' for t in tests)


def schema_guard():
    where = 'TABLE_SCHEMA=DATABASE() AND TABLE_NAME='+sql_value(TABLE)
    tests = [f"(SELECT COUNT(*) FROM information_schema.TABLES WHERE {where} AND ENGINE='InnoDB' AND TABLE_TYPE='BASE TABLE' AND TABLE_COLLATION='utf8mb4_bin')=1",
             f'(SELECT COUNT(*) FROM information_schema.COLUMNS WHERE {where})={len(COLS)}']
    for name, typ in COLS.items():
        cond = where+' AND COLUMN_NAME='+sql_value(name)+' AND COLUMN_TYPE='+sql_value(typ)
        cond += " AND IS_NULLABLE='NO' AND COLUMN_DEFAULT IS NULL AND EXTRA='' AND GENERATION_EXPRESSION=''"
        if typ.startswith(('char','varchar')): cond += " AND COLLATION_NAME='utf8mb4_bin'"
        tests.append(f'(SELECT COUNT(*) FROM information_schema.COLUMNS WHERE {cond})=1')
    tests += [f'(SELECT COUNT(*) FROM information_schema.STATISTICS WHERE {where})=3',
              f'(SELECT COUNT(*) FROM information_schema.STATISTICS WHERE {where} AND (SUB_PART IS NOT NULL OR EXPRESSION IS NOT NULL))=0']
    for name, column, unique in [('PRIMARY','content_id',0), ('ix_mdr_source','source_sha',1), ('ix_mdr_release','release_sha',1)]:
        tests.append(f'(SELECT COUNT(*) FROM information_schema.STATISTICS WHERE {where} AND INDEX_NAME={sql_value(name)} AND COLUMN_NAME={sql_value(column)} AND SEQ_IN_INDEX=1 AND NON_UNIQUE={unique})=1')
    fk = ('FROM information_schema.KEY_COLUMN_USAGE k JOIN information_schema.REFERENTIAL_CONSTRAINTS r ON k.CONSTRAINT_SCHEMA=r.CONSTRAINT_SCHEMA AND k.CONSTRAINT_NAME=r.CONSTRAINT_NAME AND k.TABLE_NAME=r.TABLE_NAME '
          'WHERE k.TABLE_SCHEMA=DATABASE() AND k.TABLE_NAME='+sql_value(TABLE)+' AND k.REFERENCED_TABLE_NAME IS NOT NULL')
    tests.append(f'(SELECT COUNT(*) {fk})=3')
    for column, parent, parent_column in [('content_id','contents','id'),('source_sha',stage.TABLES[1],'row_sha'),('release_sha',app.review.TABLES[2],'release_sha')]:
        delete = "r.DELETE_RULE='CASCADE'" if column != 'release_sha' else "r.DELETE_RULE IN ('NO ACTION','RESTRICT')"
        tests.append(f"(SELECT COUNT(*) {fk} AND k.COLUMN_NAME={sql_value(column)} AND k.REFERENCED_TABLE_SCHEMA=DATABASE() AND k.REFERENCED_TABLE_NAME={sql_value(parent)} AND k.REFERENCED_COLUMN_NAME={sql_value(parent_column)} AND {delete} AND r.UPDATE_RULE IN ('NO ACTION','RESTRICT'))=1")
    checks = ('FROM information_schema.TABLE_CONSTRAINTS t JOIN information_schema.CHECK_CONSTRAINTS c ON t.CONSTRAINT_SCHEMA=c.CONSTRAINT_SCHEMA AND t.CONSTRAINT_NAME=c.CONSTRAINT_NAME '
              f"WHERE t.TABLE_SCHEMA=DATABASE() AND t.TABLE_NAME={sql_value(TABLE)} AND t.CONSTRAINT_TYPE='CHECK'")
    tests += [f'(SELECT COUNT(*) {checks})=2', f"(SELECT COUNT(*) {checks} AND t.ENFORCED='YES')=2"]
    # Exact expressions are checked by read_native(); pin them again in execution.
    for expression in ['minutesbetween1and1440', "target_fieldin'runtime_minutes','episode_runtime_minutes'"]:
        norm = "LOWER(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(c.CHECK_CLAUSE,'`',''),' ',''),'(',''),')',''),'_utf8mb4',''),CHAR(92),''))"
        tests.append(f'(SELECT COUNT(*) {checks} AND {norm}={sql_value(expression)})=1')
    tests.append('(SELECT COUNT(*) FROM information_schema.TRIGGERS WHERE TRIGGER_SCHEMA=DATABASE() AND EVENT_OBJECT_TABLE='+sql_value(TABLE)+')=0')
    return ' AND '.join('('+t+')' for t in tests)


def row_json(table=TABLE):
    cols = COLS if table == TABLE else review.legacy.COLS
    return 'JSON_OBJECT('+','.join(sql_value(f)+','+("DATE_FORMAT(applied_at,'%Y-%m-%dT%H:%i:%s.%fZ')" if f == 'applied_at' else '`'+f+'`') for f in cols)+')'


def read_native(db):
    count = int(db.run('SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='+sql_value(TABLE)+';').strip())
    if not count: return {'schema_present':False, 'rows':[]}
    require(count == 1 and db.run('SELECT ('+schema_guard()+');').strip() == '1', 'Incompatible native runtime schema; no repair.')
    rows = [review.strict_json(line) for line in db.run('SET SESSION MAX_EXECUTION_TIME=8000; SELECT '+row_json()+f' FROM `{TABLE}` ORDER BY content_id LIMIT 41;').splitlines() if line]
    require(len(rows) <= 20, 'Unexpected native runtime proofs.')
    return {'schema_present':True, 'rows':rows}


def proofs(data):
    return [{'content_id':r['content_id'], 'target_field':r['target_field'], 'minutes':r['minutes'],
             'source_sha':r['source_sha'], 'release_sha':data['release_sha256'],
             'evidence':{'policy':POLICY, 'collection_sha256':data['collection_sha256'],
                         'review_version_sha256':data['review_version_sha256'], 'candidate':r}}
            for r in data['candidates']]


def normalized(state, data):
    result = copy.deepcopy(state)
    rows = state['native']['rows']
    require(not rows or digest([{k:v for k,v in r.items() if k != 'applied_at'} for r in rows]) == digest(proofs(data)),
            'Partial or conflicting native proof history; no adoption.')
    if rows:
        require(state['native']['schema_present'])
        for key in ('runtime', 'raw'):
            catalog = result[key]['contents' if key == 'runtime' else 'catalog']
            by_id = {r['id']:r for r in catalog}
            for row in data['candidates']:
                require(by_id[row['content_id']][row['target_field']] == row['minutes'], 'Native proof/Content mismatch.')
                by_id[row['content_id']][row['target_field']] = None
    return result


def validate_state(ctx, expected, data, state):
    norm = normalized(state, data)
    require(stage.check_state(ctx['bundle'], ctx['projected'], norm['raw']) == 'ALREADY_STORED_UNREVIEWED')
    require(app.status_of(ctx, expected, state['reviews']) == 'ALREADY_STORED_INACTIVE')
    review.validate_current(ctx, data, norm['runtime'], state['legacy'])
    require(state['raw']['mappings'] == state['runtime']['sources'])
    # Only established legacy checks are accepted; never weaken/alter them.
    checks = [r for r in state['descriptors']['checks'] if r['table'] == review.legacy.TABLE]
    clean = lambda s: re.sub(r'[`()\s]', '', s.lower()).replace('_utf8mb4', '').replace('\\', '')
    require(len(checks) == 2 and all(r['enforced'] == 'YES' for r in checks)
            and {clean(r['clause']) for r in checks} == {'minutesbetween1and1440', "target_fieldin'runtime_minutes','episode_runtime_minutes'"}, 'Legacy runtime constraints differ.')
    return 'ALREADY_APPLIED' if state['native']['rows'] else 'PENDING'


def read_once(db, ctx, compiled, expected, data):
    env = app.draft.environment(db)
    state = {'environment':env, 'raw':stage.read_state(db), 'reviews':app.read_review_state(db),
             'events':search.read_events(db, search.view_payload(ctx, compiled)),
             'runtime':review.coverage.read_snapshot(db), 'legacy':review.read_legacy(db),
             'descriptors':read_descriptors(db), 'native':read_native(db)}
    status = validate_state(ctx, expected, data, state)
    return state, status


def read_current(db, ctx, compiled, expected, data):
    first, status = read_once(db, ctx, compiled, expected, data)
    require(first == read_once(db, ctx, compiled, expected, data)[0], 'Target changed during preflight.')
    return first, status


def allowed_transition(before, after, data):
    a, b = normalized(before, data), normalized(after, data)
    a.pop('native'); b.pop('native')
    require(a == b, 'Prepared target or protected state changed.')
    require(not before['native']['schema_present'] or after['native']['schema_present'], 'Native schema disappeared.')
    if before['native']['rows']:
        require(before['native'] == after['native'], 'Applied proofs or timestamps changed.')


def execution_sql(ctx, compiled, expected, data, before, status):
    env = before['environment']
    base = app.execution_sql(ctx, compiled, expected, {'raw':before['raw'], 'reviews':before['reviews']}, env)
    prefix, transaction = base.split('-- DRAFT_METADATA_TRANSACTION', 1)
    ending = "COMMIT; SELECT '__REVIEW_CANDIDATE_COMMITTED__';\n"
    transaction = '-- DRAFT_METADATA_TRANSACTION'+transaction.split(ending, 1)[0]
    preguard = lambda c: 'INSERT INTO review_apply_gate SELECT 1 WHERE COALESCE(('+c+'),0)=0;\n'
    prefix += preguard(descriptor_guard(before['descriptors']))
    if not before['native']['schema_present']:
        prefix += preguard('(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='+sql_value(TABLE)+')=0')+DDL
    prefix += preguard(schema_guard())
    # Acquire ALL data locks before the first consistent read, including review,
    # search and legacy proofs. Duplicate base locks are harmless.
    locks = 'SELECT id FROM contents ORDER BY id LIMIT 5001 FOR UPDATE;\nSELECT content_id FROM catalog_import_sources ORDER BY media_type,tmdb_id LIMIT 5001 FOR UPDATE;\n'
    for table in stage.TABLES: locks += f'SELECT `{stage.pk(table)}` FROM `{table}` ORDER BY `{stage.pk(table)}` LIMIT 5001 FOR UPDATE;\n'
    for i, table in enumerate(app.review.TABLES): locks += f'SELECT `{app.review.KEYS[i]}` FROM `{table}` ORDER BY `{app.review.KEYS[i]}` LIMIT 5001 FOR UPDATE;\n'
    if before['events']['schema_present']: locks += f'SELECT event_id FROM `{search.TABLE}` ORDER BY event_id LIMIT 101 FOR UPDATE;\n'
    locks += f'SELECT content_id FROM {review.legacy.TABLE} ORDER BY content_id,target_field LIMIT 5001 FOR UPDATE;\nSELECT content_id FROM {TABLE} ORDER BY content_id LIMIT 41 FOR UPDATE;\n'
    require(transaction.count('START TRANSACTION;\n') == 1)
    transaction = transaction.replace('START TRANSACTION;\n', 'START TRANSACTION;\n'+locks, 1)
    transaction += stage.guard(descriptor_guard(before['descriptors']))+stage.guard(schema_guard())
    if before['events']['schema_present']:
        transaction += stage.guard(search.schema_guard())+stage.guard(f'(SELECT COUNT(*) FROM {search.TABLE})={len(before["events"]["rows"])}')
        for row in before['events']['rows']:
            transaction += stage.guard(f'(SELECT COUNT(*) FROM {search.TABLE} WHERE event_id={row["event_id"]} AND {search.row_json()}=CAST({sql_value(stage.canonical(row))} AS JSON))=1')
    else:
        transaction += stage.guard('(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='+sql_value(search.TABLE)+')=0')
    for table, rows in [(review.legacy.TABLE, before['legacy']), (TABLE, before['native']['rows'])]:
        transaction += stage.guard(f'(SELECT COUNT(*) FROM {table})={len(rows)}')
        for row in rows:
            transaction += stage.guard(f'(SELECT COUNT(*) FROM {table} WHERE content_id={row["content_id"]} AND {row_json(table)}=CAST({sql_value(stage.canonical(row))} AS JSON))=1')
    if status == 'PENDING':
        transaction += 'SET @native_runtime_at=UTC_TIMESTAMP(6);\n'
        for row in proofs(data):
            transaction += f'UPDATE contents SET `{row["target_field"]}`={row["minutes"]} WHERE id={row["content_id"]} AND `{row["target_field"]}` IS NULL;\n'+stage.guard('ROW_COUNT()=1')
            fields = list(row)
            values = [sql_value(v) if k != 'evidence' else 'CAST('+sql_value(stage.canonical(v))+' AS JSON)' for k,v in row.items()]
            transaction += f'INSERT INTO {TABLE} ('+','.join(fields)+',applied_at) VALUES ('+','.join(values)+',@native_runtime_at);\n'
        transaction += '-- NATIVE_RUNTIME_WRITES_DONE\n'
    transaction += stage.guard(f'(SELECT COUNT(*) FROM {TABLE})=20')
    for row in proofs(data):
        match = ' AND '.join('`'+k+'`='+('CAST('+sql_value(stage.canonical(v))+' AS JSON)' if k == 'evidence' else sql_value(v)) for k,v in row.items())
        if status == 'PENDING': match += ' AND applied_at=@native_runtime_at'
        transaction += stage.guard(f'(SELECT COUNT(*) FROM {TABLE} WHERE {match})=1')
        transaction += stage.guard(f'(SELECT COUNT(*) FROM contents WHERE id={row["content_id"]} AND `{row["target_field"]}`={row["minutes"]})=1')
    sql = '-- NATIVE_RUNTIME_DRY_RUN\n'+prefix+transaction+"COMMIT; SELECT '__NATIVE_RUNTIME_COMMITTED__'; SELECT RELEASE_LOCK("+sql_value(app.draft.LOCK)+"); SELECT '__NATIVE_RUNTIME_ACK__';\n"
    require(len(sql.encode()) <= 10_000_000, 'Native runtime SQL exceeds size limit.')
    return sql


def prepare(db, output):
    ctx, compiled, expected = search.fixed_context(); data = review.packet(ctx, compiled)
    before, status = read_current(db, ctx, compiled, expected, data)
    require(status == 'PENDING', 'New plans require the original NULL baseline.')
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    inputs = output/'input'; inputs.mkdir()
    for name in INPUTS: shutil.copyfile(search.BASE_PLAN.parent/'input'/name, inputs/name)
    copied = app.compile_fixed(inputs/'collection.json', inputs/'decisions.json', inputs/'field-review-plan.json')
    require(review.packet(copied[0], copied[1]) == data)
    write_json(output/'before.json', before); write_json(output/'runtime-packet.json', data)
    (output/'migration.sql').write_text(DDL, encoding='utf-8')
    (output/'execution.sql').write_text(execution_sql(ctx, compiled, expected, data, before, status), encoding='utf-8')
    plan = app.draft.seal({'policy':POLICY, 'mode':'DRY_RUN_NO_APPLICATION_APPLY', 'target':before['environment']['identity'],
            'code_sha256':code_hashes(), 'inputs':{n:app.draft.file_sha(inputs/n) for n in INPUTS},
            'artifacts':{n:app.draft.file_sha(output/n) for n in ARTIFACTS}, 'before_sha256':digest(before),
            'packet_sha256':digest(data), 'planned_content_updates':20, 'application_db_writes':0,
            'application_apply_supported':False, 'provider_calls':0, 'automatic_retry':False})
    write_json(output/'plan.json', plan)
    return plan


def load_plan(path, expected_sha):
    require(isinstance(expected_sha, str) and re.fullmatch('[a-f0-9]{64}', expected_sha))
    path = Path(path); folder = path.parent; plan = stage.collect.load_json(path)
    require(plan['plan_sha256'] == expected_sha == digest({k:v for k,v in plan.items() if k != 'plan_sha256'}))
    require(plan['policy'] == POLICY and plan['mode'] == 'DRY_RUN_NO_APPLICATION_APPLY'
            and plan['code_sha256'] == code_hashes() and plan['application_apply_supported'] is False
            and plan['planned_content_updates'] == 20 and plan['application_db_writes'] == plan['provider_calls'] == 0
            and plan['automatic_retry'] is False)
    require(set(plan['inputs']) == set(INPUTS) and set(plan['artifacts']) == set(ARTIFACTS))
    for name in INPUTS: require(app.draft.file_sha(folder/'input'/name) == plan['inputs'][name])
    for name in ARTIFACTS: require(app.draft.file_sha(folder/name) == plan['artifacts'][name])
    ctx, compiled, expected = app.compile_fixed(folder/'input/collection.json', folder/'input/decisions.json', folder/'input/field-review-plan.json')
    data = review.packet(ctx, compiled); before = stage.collect.load_json(folder/'before.json', 12_000_000)
    require(plan['target'] == before['environment']['identity'] and plan['before_sha256'] == digest(before)
            and plan['packet_sha256'] == digest(data) and data == stage.collect.load_json(folder/'runtime-packet.json'))
    require(validate_state(ctx, expected, data, before) == 'PENDING')
    require((folder/'migration.sql').read_text(encoding='utf-8') == DDL
            and (folder/'execution.sql').read_text(encoding='utf-8') == execution_sql(ctx, compiled, expected, data, before, 'PENDING'))
    return plan, ctx, compiled, expected, data, before


def apply_owned(db, path, expected_sha, output):
    # This is a hard capability boundary, not just an operator convention.
    require(type(db) is stage.OwnedScratch and db.owned and re.fullmatch(stage.PREFIX+'[a-f0-9]{12}', db.schema), 'Only a newly owned test schema may execute; application apply unsupported.')
    plan, ctx, compiled, expected, data, prepared = load_plan(path, expected_sha)
    before, status = read_current(db, ctx, compiled, expected, data)
    allowed_transition(prepared, before, data)
    require(before['environment']['identity']['database'] == db.schema == plan['target']['database'])
    output = Path(output); output.mkdir(parents=True, exist_ok=False)
    write_json(output/'before.json', before)
    write_json(output/'backup-manifest.json', {'before_sha256':digest(before), 'plan_sha256':expected_sha, 'full_database_backup':False})
    require(digest(stage.collect.load_json(output/'before.json', 12_000_000)) == digest(before), 'Backup readback failed.')
    sql = execution_sql(ctx, compiled, expected, data, before, status)
    (output/'execution.sql').write_text(sql, encoding='utf-8')
    result = {'state':'STARTED_NOT_ACKNOWLEDGED', 'plan_sha256':expected_sha, 'automatic_retry':False,
              'ddl_outside_data_transaction':True, 'application_db_writes':0, 'provider_calls':0}
    write_json(output/'result.json', result)
    try:
        ack = db.run(sql)
        require('__NATIVE_RUNTIME_COMMITTED__' in ack and '__NATIVE_RUNTIME_ACK__' in ack, 'Commit acknowledgement missing.')
        after, after_status = read_current(db, ctx, compiled, expected, data)
        require(after_status == 'ALREADY_APPLIED')
        allowed_transition(before, after, data)
        if status == 'ALREADY_APPLIED': require(before == after, 'Replay changed rows or timestamps.')
        write_json(output/'after.json', after)
        result.update(state='APPLIED_OWNED_ONLY' if status == 'PENDING' else 'ALREADY_APPLIED', updated=20 if status == 'PENDING' else 0, proofs=20, postcheck='MATCH')
        write_json(output/'result.json', result)
        return result
    except (CatalogError, OSError, ValueError, KeyError, TypeError):
        result['state'] = 'FAILED_OR_UNACKNOWLEDGED'; write_json(output/'result.json', result)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['plan'])
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        require(not args.output.exists(), 'Existing output is never overwritten.')
        search.fixed_context()
        plan = prepare(LocalCatalog(), args.output)
        print(stage.canonical({k:plan[k] for k in ('plan_sha256','mode','planned_content_updates','application_db_writes')}))
        return 0
    except (CatalogError, OSError, ValueError, KeyError, TypeError, RecursionError):
        print('Native runtime dry-run failed; SQL/credentials/server output withheld. No application apply command.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
