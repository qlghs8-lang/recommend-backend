"""Fresh pinned local-service plans for native runtimes and compatible search.

prepare --operation runtime|search [--action enable|disable --reason TEXT] --output NEW
apply --plan PATH --plan-sha256 SHA --output NEW
Original dry-run modules and immutable review/compiler inputs are not modified.
"""
import argparse
from pathlib import Path
import re
import sys

import metadata_search_runtime_compat as compat
from catalog_pool import CatalogError, LocalCatalog, ROOT, digest, sql_value, write_json

runtime = compat.runtime
stage = compat.stage
require = compat.require
POLICY = 'controlled-local-metadata-runtime-search-application-v1'


def code_hashes():
    return compat.code_hashes() | {'scripts/apply_metadata_runtime_release.py':compat.app.draft.file_sha(Path(__file__))}


def bind_adapter(db, target=None):
    if type(db) is LocalCatalog:
        schema = 'myproject'  # LocalCatalog separately fixes localhost:3306.
    else:
        require(type(db) is stage.OwnedScratch and db.owned
                and re.fullmatch(stage.PREFIX+'[a-f0-9]{12}', db.schema), 'Unsupported execution adapter.')
        schema = db.schema
    if target is not None:
        require(target['database'] == schema, 'Plan belongs to a different database.')
    return schema


def runtime_transition(before, after, data):
    runtime.allowed_transition(before, after, data)
    def protected(state):
        result = runtime.normalized(state, data)
        result.pop('native')
        return result
    require(digest(protected(before)) == digest(protected(after)), 'Protected state changed, including JSON types.')


def runtime_sql(ctx, compiled, expected, data, before, status):
    sql = compat.strict_base_json(runtime.execution_sql(ctx,compiled,expected,data,before,status),before)
    # Upgrade only this new service path's legacy/native row guards. Frozen
    # dry-run SQL remains reconstructible with its original module and hashes.
    for table, rows in [(runtime.review.legacy.TABLE,before['legacy']), (runtime.TABLE,before['native']['rows'])]:
        expression = runtime.row_json(table)
        for row in rows:
            old = expression+'=CAST('+sql_value(stage.canonical(row))+' AS JSON)'
            require(sql.count(old)==1, 'Runtime guard contract changed.')
            sql=sql.replace(old,compat.exact_json(expression,row),1)
    # Proof checks after the writes also distinguish INTEGER from DOUBLE.
    for row in runtime.proofs(data):
        old='`evidence`=CAST('+sql_value(stage.canonical(row['evidence']))+' AS JSON)'
        require(sql.count(old)==1)
        sql=sql.replace(old,compat.exact_json('`evidence`',row['evidence']),1)
    require(len(sql.encode('utf-8')) <= 10_000_000)
    return '-- CONTROLLED_LOCAL_RUNTIME_APPLICATION\n'+sql


def execution_sql(operation, ctx, compiled, expected, data, before, event=None, replay=False, status=None):
    if operation == 'runtime':
        return runtime_sql(ctx,compiled,expected,data,before,status)
    require(operation == 'search')
    return compat.execution_sql(ctx,compiled,expected,before,event,replay)


def prepare(db, operation, output, enabled=None, reason=None, declared_at=None):
    bind_adapter(db)
    require(operation in ('runtime','search'))
    require((enabled is None and reason is None) if operation=='runtime' else
            (type(enabled) is int and enabled in (0,1) and isinstance(reason,str)))
    # Always make a fresh validation snapshot. An existing dry-run plan cannot
    # be promoted by the CLI or passed directly to apply().
    output=Path(output)
    if operation=='runtime':
        inner=runtime.prepare(db,output)
    else:
        inner=compat.prepare(db,enabled,reason,output,declared_at)
    (output/'plan.json').rename(output/'validation-plan.json')
    if operation=='runtime':
        _,ctx,compiled,expected,data,before=runtime.load_plan(output/'validation-plan.json',inner['plan_sha256'])
        payload=runtime.search.view_payload(ctx,compiled)
        compat.validate_state(ctx,expected,data,before,payload)
        event=None;status='PENDING'
    else:
        _,ctx,compiled,expected,data,_,before,event=compat.load_plan(output/'validation-plan.json',inner['plan_sha256'])
        status=inner['prepared_runtime_status']
    sql=execution_sql(operation,ctx,compiled,expected,data,before,event,False,status)
    (output/'application.sql').write_text(sql,encoding='utf-8')
    plan=compat.app.draft.seal({'policy':POLICY,'mode':'CONTROLLED_LOCAL_SERVICE_APPLICATION',
        'operation':operation,'target':before['environment']['identity'],'code_sha256':code_hashes(),
        'validation_plan_sha256':inner['plan_sha256'],
        'validation_file_sha256':compat.app.draft.file_sha(output/'validation-plan.json'),
        'application_sql_sha256':compat.app.draft.file_sha(output/'application.sql'),
        'planned_content_updates':20 if operation=='runtime' else 0,
        'planned_search_events':1 if operation=='search' else 0,
        'provider_calls':0,'automatic_retry':False,'ddl_outside_data_transaction':operation=='runtime'})
    write_json(output/'plan.json',plan)
    return plan


def load_plan(path,pin):
    require(isinstance(pin,str) and re.fullmatch('[a-f0-9]{64}',pin))
    path=Path(path);folder=path.parent;plan=stage.collect.load_json(path)
    require(plan['plan_sha256']==pin==digest({k:v for k,v in plan.items() if k!='plan_sha256'})
            and plan['policy']==POLICY and plan['mode']=='CONTROLLED_LOCAL_SERVICE_APPLICATION'
            and plan['code_sha256']==code_hashes())
    op=plan['operation'];require(op in ('runtime','search'))
    require(plan['provider_calls']==0 and plan['automatic_retry'] is False
            and plan['planned_content_updates']==(20 if op=='runtime' else 0)
            and plan['planned_search_events']==(1 if op=='search' else 0)
            and plan['ddl_outside_data_transaction'] is (op=='runtime'))
    require(plan['validation_file_sha256']==compat.app.draft.file_sha(folder/'validation-plan.json')
            and plan['application_sql_sha256']==compat.app.draft.file_sha(folder/'application.sql'))
    if op=='runtime':
        _,ctx,compiled,expected,data,before=runtime.load_plan(folder/'validation-plan.json',plan['validation_plan_sha256'])
        payload=runtime.search.view_payload(ctx,compiled);event=None;status='PENDING'
        compat.validate_state(ctx,expected,data,before,payload)
    else:
        inner,ctx,compiled,expected,data,payload,before,event=compat.load_plan(folder/'validation-plan.json',plan['validation_plan_sha256'])
        status=inner['prepared_runtime_status']
    require(plan['target']==before['environment']['identity'])
    require((folder/'application.sql').read_text(encoding='utf-8')==execution_sql(op,ctx,compiled,expected,data,before,event,False,status))
    return plan,ctx,compiled,expected,data,payload,before,event


def apply_plan(db,path,pin,output):
    plan,ctx,compiled,expected,data,payload,prepared,event=load_plan(path,pin)
    bind_adapter(db,plan['target'])  # Before any DB query; no arbitrary adapters.
    before,status=compat.current(db,ctx,compiled,expected,data,payload)
    require(before['environment']['identity']==plan['target'])
    op=plan['operation']
    if op=='runtime':
        runtime_transition(prepared,before,data)
        replay=status=='ALREADY_APPLIED'
    else:
        replay=compat.transition(prepared,before,event)
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    write_json(output/'before.json',before)
    write_json(output/'backup-manifest.json',{'plan_sha256':pin,'before_sha256':digest(before),
        'scope':'PUBLIC_8_MAPPING_RAW_REVIEW_SEARCH_LEGACY_NATIVE_SCHEMA','full_database_backup':False,
        'native_schema_existed':before['native']['schema_present']})
    require(digest(stage.collect.load_json(output/'before.json',12_000_000))==digest(before),'Backup readback failed.')
    sql=execution_sql(op,ctx,compiled,expected,data,before,event,replay,status)
    (output/'execution.sql').write_text(sql,encoding='utf-8')
    result={'state':'STARTED_NOT_ACKNOWLEDGED','plan_sha256':pin,'operation':op,
        'application_db_writes':'UNKNOWN_UNTIL_POSTCHECK','provider_calls':0,'automatic_retry':False,
        'ddl_outside_data_transaction':op=='runtime','native_schema_may_exist':op=='runtime'}
    write_json(output/'result.json',result)
    marker='__NATIVE_RUNTIME_' if op=='runtime' else '__COMPAT_SEARCH_'
    try:
        ack=db.run(sql)
        require(marker+'COMMITTED__' in ack and marker+'ACK__' in ack,'ACK missing; inspect before explicit replay.')
        after,after_status=compat.current(db,ctx,compiled,expected,data,payload)
        if op=='runtime':
            require(after_status=='ALREADY_APPLIED');runtime_transition(before,after,data)
        else:
            require(after_status==status and compat.transition(prepared,after,event))
        if replay:require(digest(before)==digest(after),'Replay changed data or timestamps.')
        write_json(output/'after.json',after)
        result.update(state='REPLAY_UNCHANGED' if replay else 'RUNTIMES_APPLIED' if op=='runtime' else
                      'SEARCH_ENABLED' if event['enabled'] else 'SEARCH_WITHDRAWN',
            updated=20 if op=='runtime' and not replay else 0,
            inserted=1 if op=='search' and not replay else 0,
            native_proofs=len(after['native']['rows']),postcheck='MATCH',
            application_db_writes=type(db) is LocalCatalog and not replay)
        write_json(output/'result.json',result);return result
    except (CatalogError,OSError,ValueError,KeyError,TypeError,RecursionError):
        result['state']='FAILED_OR_UNACKNOWLEDGED';write_json(output/'result.json',result);raise


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--operation',choices=['runtime','search'],required=True)
    prep.add_argument('--action',choices=['enable','disable']);prep.add_argument('--reason')
    apply=sub.add_parser('apply');apply.add_argument('--plan',type=Path,required=True);apply.add_argument('--plan-sha256',required=True)
    for command in (prep,apply):command.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        require(not args.output.exists(),'Existing output will not be overwritten.')
        if args.command=='prepare':
            enabled=None if args.action is None else int(args.action=='enable')
            require((args.action is None and args.reason is None) if args.operation=='runtime' else
                    (args.action is not None and args.reason is not None))
            result=prepare(LocalCatalog(),args.operation,args.output,enabled,args.reason)
        else:
            load_plan(args.plan,args.plan_sha256)  # Validate before initializing credentials adapter.
            result=apply_plan(LocalCatalog(),args.plan,args.plan_sha256,args.output)
        print(stage.canonical({k:result[k] for k in ('plan_sha256','operation')} |
              {'state':result.get('state',result.get('mode')),'updated':result.get('updated',0),'inserted':result.get('inserted',0)}));return 0
    except (CatalogError,OSError,ValueError,KeyError,TypeError,RecursionError):
        print('Controlled metadata application failed; no automatic retry. SQL/credentials/server output withheld.',file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
