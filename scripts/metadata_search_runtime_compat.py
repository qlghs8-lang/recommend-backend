"""Read-only search plans with native duration proofs; execution is OWNED TEST ONLY.

prepare --action enable|disable --reason TEXT --output NEW_DIR
No service-DB apply CLI. apply_owned() rejects the application adapter before queries.
Original compiler, snapshots, release hashes and search event format stay immutable.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import re
import shutil
import sys

import metadata_runtime_dry_run as runtime
from catalog_pool import CatalogError, LocalCatalog, ROOT, digest, sql_value, write_json

search = runtime.search
app = runtime.app
stage = runtime.stage
require = stage.require
POLICY = 'reviewed-metadata-search-native-runtime-dry-run-v2'
ARTIFACTS = ('before.json', 'runtime-packet.json', 'event.json', 'execution.sql')


def code_hashes():
    return runtime.code_hashes() | {'scripts/metadata_search_runtime_compat.py':app.draft.file_sha(Path(__file__))}


def validate_events(events, payload):
    require(events['schema_present'] is True and len(events['rows']) <= 100,
            'Initialize the original search schema before compatible management.')
    prior = []
    for row in events['rows']:
        body = stage.collect.strict_json(row['event_body'])
        expected = search.make_event({'rows':prior}, row['enabled'], payload, body['reason'], body['declared_at'])
        require(digest({k:v for k,v in row.items() if k not in ('event_id','created_at')}) == digest(expected)
                and type(row['event_id']) is int and row['event_id'] > (prior[-1]['event_id'] if prior else 0),
                'Invalid event history; no adoption.')
        prior.append(row)


def validate_state(ctx, expected, data, state, payload):
    status = runtime.validate_state(ctx, expected, data, state)
    validate_events(state['events'], payload)
    return status


def current(db, ctx, compiled, expected, data, payload):
    state, status = runtime.read_current(db, ctx, compiled, expected, data)
    require(validate_state(ctx, expected, data, state, payload) == status)
    return state, status


def transition(before, after, event):
    # Pin actual values/timestamps. Applying durations after preparing a search
    # plan requires a new plan, even if both states normalize to the old baseline.
    protected = lambda s: {k:v for k,v in s.items() if k != 'events'}
    require(digest(protected(before)) == digest(protected(after)), 'Protected runtime/catalog/history state changed.')
    return search.transition({'metadata':{}, 'events':before['events']},
                             {'metadata':{}, 'events':after['events']}, event)


def binary_json(expression):
    return 'HEX(CAST('+expression+' AS CHAR))'


def exact_json(expression, row):
    return binary_json(expression)+'='+binary_json('CAST('+sql_value(stage.canonical(row))+' AS JSON)')


def strict_base_json(sql, before):
    # Serialize both sides using the SAME MySQL server, preserving numeric types.
    for expression in [stage.public_row_json('c'), *[stage.row_json(t,'c') for t in stage.TABLES]]:
        old = 'e.payload <=> '+expression
        require(sql.count(old) == 1, 'Base SQL contract changed; review required.')
        sql = sql.replace(old, binary_json('e.payload')+' <=> '+binary_json(expression), 1)
    groups = [(app.review.row_json(i),len(rows)) for i,rows in enumerate(before['reviews']['rows'])]
    groups.append((search.row_json(),len(before['events']['rows'])))
    for expression, count in groups:
        # Existing sql_value() emits JSON text exclusively as a hex literal.
        pattern = re.escape(expression)+r'=CAST\((CONVERT\(0x[0-9a-f]+ USING utf8mb4\)) AS JSON\)'
        sql, changed = re.subn(pattern,lambda m:binary_json(expression)+'='+binary_json('CAST('+m[1]+' AS JSON)'),sql)
        require(changed == count, 'Base JSON guard contract changed.')
    return sql


def native_schema_guard(before):
    if before['native']['schema_present']:
        return runtime.schema_guard()
    return '(SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME='+sql_value(runtime.TABLE)+')=0'


def execution_sql(ctx, compiled, expected, before, event, replay):
    require(before['events']['schema_present'])
    base = search.execution_sql(ctx, compiled, expected,
        {'metadata':{'raw':before['raw'],'reviews':before['reviews']},'events':before['events']}, before['environment'], event, replay)
    base = strict_base_json(base,before)
    prefix, transaction = base.split('-- DRAFT_METADATA_TRANSACTION',1)
    ending = "COMMIT; SELECT '__SEARCH_EVENT_COMMITTED__';"
    require(transaction.count(ending) == 1)
    transaction = '-- DRAFT_METADATA_TRANSACTION'+transaction.split(ending,1)[0]
    preguard = lambda c: 'INSERT INTO review_apply_gate SELECT 1 WHERE COALESCE(('+c+'),0)=0;\n'
    prefix += preguard(runtime.descriptor_guard(before['descriptors']))+preguard(native_schema_guard(before))
    locks = 'SELECT id FROM contents ORDER BY id LIMIT 5001 FOR UPDATE;\nSELECT content_id FROM catalog_import_sources ORDER BY media_type,tmdb_id LIMIT 5001 FOR UPDATE;\n'
    for table in stage.TABLES: locks += f'SELECT `{stage.pk(table)}` FROM `{table}` ORDER BY `{stage.pk(table)}` LIMIT 5001 FOR UPDATE;\n'
    for i, table in enumerate(app.review.TABLES): locks += f'SELECT `{app.review.KEYS[i]}` FROM `{table}` ORDER BY `{app.review.KEYS[i]}` LIMIT 5001 FOR UPDATE;\n'
    locks += f'SELECT event_id FROM `{search.TABLE}` ORDER BY event_id LIMIT 101 FOR UPDATE;\nSELECT content_id FROM {runtime.review.legacy.TABLE} ORDER BY content_id,target_field LIMIT 5001 FOR UPDATE;\n'
    if before['native']['schema_present']: locks += f'SELECT content_id FROM {runtime.TABLE} ORDER BY content_id LIMIT 41 FOR UPDATE;\n'
    require(transaction.count('START TRANSACTION;\n') == 1)
    gates = stage.guard(runtime.descriptor_guard(before['descriptors']))+stage.guard(native_schema_guard(before))
    for table, rows in [(runtime.review.legacy.TABLE,before['legacy']), (runtime.TABLE,before['native']['rows'])]:
        if table == runtime.TABLE and not before['native']['schema_present']: continue
        gates += stage.guard(f'(SELECT COUNT(*) FROM {table})={len(rows)}')
        for row in rows:
            gates += stage.guard(f'(SELECT COUNT(*) FROM {table} WHERE content_id={row["content_id"]} AND {exact_json(runtime.row_json(table),row)})=1')
    # All locks precede the first consistent read; guards precede the event write.
    transaction = transaction.replace('START TRANSACTION;\n','START TRANSACTION;\n'+locks+gates,1)
    sql = '-- RUNTIME_COMPAT_SEARCH\n'+prefix+transaction+"COMMIT; SELECT '__COMPAT_SEARCH_COMMITTED__'; SELECT RELEASE_LOCK("+sql_value(app.draft.LOCK)+"); SELECT '__COMPAT_SEARCH_ACK__';\n"
    require(len(sql.encode('utf-8')) <= 10_000_000, 'Compatible search SQL exceeds size limit.')
    require('UPDATE contents' not in sql and 'CREATE TABLE `'+runtime.TABLE+'`' not in sql,
            'Compatible management cannot apply durations or create provenance.')
    return sql


def prepare(db, enabled, reason, output, declared_at=None):
    ctx, compiled, expected = search.fixed_context(); data = runtime.review.packet(ctx,compiled)
    payload = search.view_payload(ctx,compiled)
    require(search.RESOURCE.read_bytes() == payload.encode(), 'Search resource differs.')
    before, status = current(db,ctx,compiled,expected,data,payload)
    require(len(before['events']['rows']) < 100, 'Event history limit reached.')
    event = search.make_event(before['events'],enabled,payload,reason,declared_at or datetime.now(timezone.utc).isoformat())
    output = Path(output); output.mkdir(parents=True,exist_ok=False)
    inputs = output/'input'; inputs.mkdir()
    for name in runtime.INPUTS: shutil.copyfile(search.BASE_PLAN.parent/'input'/name,inputs/name)
    copied = app.compile_fixed(inputs/'collection.json',inputs/'decisions.json',inputs/'field-review-plan.json')
    require(runtime.review.packet(copied[0],copied[1]) == data)
    write_json(output/'before.json',before); write_json(output/'runtime-packet.json',data); write_json(output/'event.json',event)
    (output/'execution.sql').write_text(execution_sql(ctx,compiled,expected,before,event,False),encoding='utf-8')
    plan = app.draft.seal({'policy':POLICY,'mode':'DRY_RUN_NO_APPLICATION_APPLY','application_apply_supported':False,
            'target':before['environment']['identity'],'code_sha256':code_hashes(),
            'inputs':{n:app.draft.file_sha(inputs/n) for n in runtime.INPUTS},
            'artifacts':{n:app.draft.file_sha(output/n) for n in ARTIFACTS},'resource_sha256':app.draft.file_sha(search.RESOURCE),
            'before_sha256':digest(before),'packet_sha256':digest(data),'event_sha':event['event_sha'],
            'enabled':enabled,'prepared_runtime_status':status,'content_updates':0,'runtime_entries':0,
            'provider_calls':0,'automatic_retry':False})
    write_json(output/'plan.json',plan)
    return plan


def load_plan(path,pin):
    require(isinstance(pin,str) and re.fullmatch('[a-f0-9]{64}',pin))
    path=Path(path); folder=path.parent; plan=stage.collect.load_json(path)
    require(plan['plan_sha256'] == pin == digest({k:v for k,v in plan.items() if k != 'plan_sha256'})
            and plan['policy']==POLICY and plan['mode']=='DRY_RUN_NO_APPLICATION_APPLY'
            and plan['application_apply_supported'] is False and plan['code_sha256']==code_hashes()
            and plan['resource_sha256']==app.draft.file_sha(search.RESOURCE))
    require(set(plan['inputs'])==set(runtime.INPUTS) and set(plan['artifacts'])==set(ARTIFACTS))
    for name in runtime.INPUTS: require(app.draft.file_sha(folder/'input'/name)==plan['inputs'][name])
    for name in ARTIFACTS: require(app.draft.file_sha(folder/name)==plan['artifacts'][name])
    ctx,compiled,expected=app.compile_fixed(folder/'input/collection.json',folder/'input/decisions.json',folder/'input/field-review-plan.json')
    data=runtime.review.packet(ctx,compiled);payload=search.view_payload(ctx,compiled)
    require(search.RESOURCE.read_bytes()==payload.encode())
    before=stage.collect.load_json(folder/'before.json',12_000_000);event=stage.collect.load_json(folder/'event.json')
    body=stage.collect.strict_json(event['event_body'])
    require(plan['target']==before['environment']['identity'] and plan['before_sha256']==digest(before)
            and plan['packet_sha256']==digest(data) and data==stage.collect.load_json(folder/'runtime-packet.json')
            and plan['prepared_runtime_status']==validate_state(ctx,expected,data,before,payload)
            and event==search.make_event(before['events'],plan['enabled'],payload,body['reason'],body['declared_at'])
            and plan['event_sha']==event['event_sha'])
    require(plan['content_updates']==plan['runtime_entries']==plan['provider_calls']==0 and plan['automatic_retry'] is False)
    require((folder/'execution.sql').read_text(encoding='utf-8')==execution_sql(ctx,compiled,expected,before,event,False))
    return plan,ctx,compiled,expected,data,payload,before,event


def apply_owned(db,path,pin,output):
    require(type(db) is stage.OwnedScratch and db.owned and re.fullmatch(stage.PREFIX+'[a-f0-9]{12}',db.schema),
            'Only a newly owned test schema may execute; application apply unsupported.')
    plan,ctx,compiled,expected,data,payload,prepared,event=load_plan(path,pin)
    before,status=current(db,ctx,compiled,expected,data,payload)
    require(before['environment']['identity']['database']==db.schema==plan['target']['database'])
    replay=transition(prepared,before,event)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    write_json(output/'before.json',before)
    write_json(output/'backup-manifest.json',{'plan_sha256':pin,'before_sha256':digest(before),
        'scope':'PUBLIC_8_FIELDS_MAPPING_RAW_REVIEW_SEARCH_LEGACY_NATIVE_PROOFS_SCHEMA','full_database_backup':False})
    require(digest(stage.collect.load_json(output/'before.json',12_000_000))==digest(before),'Backup readback failed.')
    sql=execution_sql(ctx,compiled,expected,before,event,replay)
    (output/'execution.sql').write_text(sql,encoding='utf-8')
    result={'state':'STARTED_NOT_ACKNOWLEDGED','plan_sha256':pin,'event_sha':event['event_sha'],
            'enabled':event['enabled'],'runtime_status':status,'content_updates':0,'provider_calls':0,
            'application_db_writes':0,'automatic_retry':False}
    write_json(output/'result.json',result)
    try:
        ack=db.run(sql)
        require('__COMPAT_SEARCH_COMMITTED__' in ack and '__COMPAT_SEARCH_ACK__' in ack,'ACK missing; inspect explicitly before replay.')
        after,after_status=current(db,ctx,compiled,expected,data,payload)
        require(after_status==status and transition(prepared,after,event))
        if replay:require(digest(before)==digest(after),'Replay changed state or timestamps.')
        write_json(output/'after.json',after)
        result.update(state='REPLAY_UNCHANGED' if replay else 'SEARCH_ENABLED' if event['enabled'] else 'SEARCH_WITHDRAWN',
                      inserted=0 if replay else 1,postcheck='MATCH')
        write_json(output/'result.json',result);return result
    except (CatalogError,OSError,ValueError,KeyError,TypeError):
        result['state']='FAILED_OR_UNACKNOWLEDGED';write_json(output/'result.json',result);raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare'])
    parser.add_argument('--action',choices=['enable','disable'],required=True)
    parser.add_argument('--reason',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        require(not args.output.exists(),'Existing output is never overwritten.')
        search.fixed_context()
        result=prepare(LocalCatalog(),int(args.action=='enable'),args.reason,args.output)
        print(stage.canonical({k:result[k] for k in ('plan_sha256','enabled','prepared_runtime_status','mode')}));return 0
    except (CatalogError,OSError,ValueError,KeyError,TypeError,RecursionError):
        print('Compatible search plan failed; SQL/credentials/server output withheld. No application apply command.',file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
