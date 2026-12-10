"""Separate, default-disabled observed reevaluation. Preparation makes no API calls."""
import argparse
import copy
from decimal import Decimal
import http.client
import json
import os
from pathlib import Path
import queue
import re
import socket
import ssl
import threading
import time

import analyze_semantic_boundary_live as history

old=history.live; c=old.c; need=old.need
ROOT=c.ROOT
BASE='target/semantic-boundary-observed-20261130'
POLICY='src/test/resources/chat/semantic-boundary-observed-v1.json'
POLICY_SHA='cee7f2ad5a9937c13899c981e574adf5032de558e32ed73f1f53395d2718b98a'
PROTOCOL='SEMANTIC_BOUNDARY_OBSERVED_V1'
MARKER='SEMANTIC_BOUNDARY_OBSERVED_V1_EXPLICIT'
PRIOR=Decimal('2.165221650')
HISTORY_RECEIPT='target/semantic-boundary-live-analysis-20261129/verification.json'
HISTORY_SHA='4e3bf88d84ae892e583797721761126b125e35a82961610c5b60abb1c18815cc'
PHASES=('BIND_WIRE','CONNECT_DNS_TCP_TLS','SEND_REQUEST','WAIT_HEADERS','READ_BODY','PROJECT_METADATA','DECODE','CHECK_DECLARATIONS','REFRESH_AFTER')
REASONS={'max_output_tokens','max_messages','content_filter','steered'}
ERROR_CODES={'rate_limit_exceeded','insufficient_quota','invalid_api_key','model_not_found','invalid_json_schema',
             'context_length_exceeded','server_error'}


def paid_inventory(source,pins):
    # Another protocol's new/partial run must not silently escape the cumulative budget.
    source=Path(source);own=source/BASE/'paid'
    roots={p for p in (source/'target').glob('*/paid') if p!=own}
    expected_roots={source/rel.split('/paid/',1)[0]/'paid' for rel in pins}
    files={p.relative_to(source).as_posix() for directory in roots for p in directory.rglob('*') if p.is_file()}
    need(roots==expected_roots and files==set(pins),'UNREVIEWED_PAID_RUN')


def prepare(source=old.SOURCE, execution=old.EXECUTION, now=None, ceiling=Decimal('0.50')):
    need(Decimal('0')<ceiling<=Decimal('0.50'),'CEILING_INVALID')
    policy=c.read_json(old.pin(source,POLICY,POLICY_SHA));old.pin(execution,POLICY,POLICY_SHA)
    old.verify_price(policy['pricing'],now or old.utc())
    need(policy['protocol']==PROTOCOL and policy['model']=='gpt-6-luna' and policy['approvedUsd']=='3' and
         policy['maxAttempts']==12 and policy['priorReservedUsd']==str(PRIOR) and
         policy['requestTimeoutSeconds']==20 and policy['runTimeoutSeconds']==420 and
         policy['maxOutputTokens']==4096 and policy['automaticRetries']==0 and policy['capUsd']=='0.50', 'OBSERVED_POLICY')
    for root in (source,execution):
        for rel,digest in policy['inputsSha256'].items():old.pin(root,rel,digest)
    for rel,digest in policy['paidSha256'].items():old.pin(source,rel,digest)
    paid_inventory(source,policy['paidSha256'])
    receipt=c.read_json(old.pin(source,HISTORY_RECEIPT,HISTORY_SHA))
    need(receipt['actualRunStatus']=='STOPPED_TIMEOUT_OUTCOME_UNKNOWN' and receipt['checkedRequests']==5 and
         receipt['usageUnknown']==1 and receipt['cumulativeReservedUsd']==str(PRIOR),'OBSERVED_HISTORY')
    parent,all_prepared=history.load_prepared(source)
    other_parent,other_prepared=history.load_prepared(execution)
    need(parent==other_parent and all_prepared==other_prepared,'OBSERVED_CHECKOUT_DRIFT')
    prepared=all_prepared[5:]  # New plan, not a continuation of the stopped journal.
    steps=copy.deepcopy(parent['steps'][5:])
    need(len(prepared)==12 and sum(len(p.context['candidates']) for p in prepared)==42 and
         steps[0]['batchId']=='D06-B01','OBSERVED_COVERAGE')
    total=sum((Decimal(s['reservedUsd']) for s in steps),Decimal(0))
    need(total<=ceiling and PRIOR+total<=Decimal('3'),'OBSERVED_BUDGET')
    pins={rel:c.sha(old.clean_path(source,rel).read_bytes()) for rel in
          ('scripts/semantic_boundary_observed.py','scripts/run_semantic_boundary_observed.ps1')}
    for rel,digest in pins.items():old.pin(execution,rel,digest)
    plan={'protocol':PROTOCOL,'wireProtocol':c.PROTOCOL,'policySha256':POLICY_SHA,'runnerPins':pins,
          'historyReceiptSha256':HISTORY_SHA,'priorReservedUsd':str(PRIOR),'steps':steps,
          'excludedAlreadyCheckedBatches':[p.batch_id for p in all_prepared[:5]],
          'requestTimeoutSeconds':20,'runTimeoutSeconds':420,'maxOutputTokens':4096,'automaticRetries':0,
          'sessionCeilingUsd':str(ceiling),'sessionWorstReservationUsd':str(total),'cumulativeWorstReservationUsd':str(PRIOR+total),
          'schemaAcceptance':'UNVERIFIED_FOR_THIS_RUN','outputAdequacy':'UNVERIFIED','semanticQuality':'UNJUDGED',
          'wholeRequestVerified':False,'applicationEligible':False,'meaningCertified':False}
    return plan,prepared


def header_metadata(status,request_id):
    need(type(status) is int and 100<=status<=599,'HTTP_STATUS')
    # Only this header, not Authorization, cookies, error text or arbitrary headers.
    rid=request_id if type(request_id) is str and re.fullmatch(r'req_[A-Za-z0-9_-]{1,96}',request_id) else None
    return {'httpStatus':status,'requestId':rid}


def body_metadata(body,step):
    need(type(body) is bytes and len(body)<=262144,'RESPONSE_SIZE')
    meta={'bodyBytes':len(body),'jsonState':'INVALID','responseId':None,'responseStatus':'UNKNOWN',
          'incompleteReason':None,'errorPresent':False,'errorCode':None,'refusalPresent':False,
          'modelMatches':False,'tierMatches':False,'usageState':'UNKNOWN','usage':None}
    try:data=c.read_json(body)
    except Exception:return meta
    if type(data) is not dict:return meta
    meta['jsonState']='OBJECT'
    rid=data.get('id')
    if type(rid) is str and re.fullmatch(r'resp_[A-Za-z0-9_-]{1,96}',rid):meta['responseId']=rid
    status=data.get('status')
    if type(status) is str and status in ('completed','incomplete','failed','cancelled','queued','in_progress'):
        meta['responseStatus']=status
    detail=data.get('incomplete_details')
    if type(detail) is dict:
        value=detail.get('reason');meta['incompleteReason']=value if type(value) is str and value in REASONS else 'OTHER'
    error=data.get('error');meta['errorPresent']=error is not None
    if error is not None:
        code=error.get('code') if type(error) is dict else None
        meta['errorCode']=code if type(code) is str and code in ERROR_CODES else 'OTHER'
    output=data.get('output',[])
    if type(output) is list:
        meta['refusalPresent']=any(type(item) is dict and type(item.get('content')) is list and
            any(type(part) is dict and part.get('type')=='refusal' for part in item['content']) for item in output)
    meta['modelMatches']=data.get('model')=='gpt-6-luna';meta['tierMatches']=data.get('service_tier')=='default'
    usage=data.get('usage')
    if usage is not None:
        meta['usageState']='INVALID'
        try:
            tokens={'input':usage['input_tokens'],'cached':usage['input_tokens_details']['cached_tokens'],
                    'output':usage['output_tokens'],'reasoning':usage['output_tokens_details']['reasoning_tokens']}
            history.usage_check(tokens,step)
            need(type(usage['total_tokens']) is int and usage['total_tokens']==tokens['input']+tokens['output'],'USAGE_TOTAL')
            meta.update(usageState='VALID',usage=tokens)
        except Exception:pass
    return meta


def validate_metadata(meta):
    if type(meta) is dict and set(meta)=={'httpStatus','requestId'}:
        need(history.same(meta,header_metadata(meta['httpStatus'],meta['requestId'])),'METADATA_HEADER')
        return
    keys={'bodyBytes','jsonState','responseId','responseStatus','incompleteReason','errorPresent','errorCode',
          'refusalPresent','modelMatches','tierMatches','usageState','usage'}
    need(type(meta) is dict and set(meta)==keys and type(meta['bodyBytes']) is int and 0<=meta['bodyBytes']<=262144,
         'METADATA_FIELDS')
    need(meta['jsonState'] in ('INVALID','OBJECT') and meta['responseStatus'] in
         ('UNKNOWN','completed','incomplete','failed','cancelled','queued','in_progress') and
         meta['incompleteReason'] in (None,'OTHER',*REASONS) and meta['errorCode'] in (None,'OTHER',*ERROR_CODES),
         'METADATA_ENUM')
    need(meta['responseId'] is None or (type(meta['responseId']) is str and
         re.fullmatch(r'resp_[A-Za-z0-9_-]{1,96}',meta['responseId'])),'METADATA_ID')
    need(all(type(meta[k]) is bool for k in ('errorPresent','refusalPresent','modelMatches','tierMatches')),
         'METADATA_BOOLEAN')
    need(meta['usageState'] in ('UNKNOWN','INVALID','VALID'),'METADATA_USAGE')
    if meta['usageState']=='VALID':history.usage_check(meta['usage'],{'inputTokenProxy':272000,'outputAllowance':4096})
    else:need(meta['usage'] is None,'METADATA_USAGE')


class Trace:
    """Durable allowlisted events; freeze prevents accepting late worker updates."""
    def __init__(self,batch,sink,clock=time.monotonic):
        self.batch=batch;self.sink=sink;self.clock=clock;self.started=clock();self.lock=threading.RLock()
        self.events=[];self.active=None;self.frozen=False;self.frozen_ms=None;self.metadata={}
    def emit(self,kind,phase=None,metadata=None):
        with self.lock:
            if self.frozen:return False
            need(kind in ('ENTER','EXIT','FAILED','METADATA') and (phase is None or phase in PHASES) and len(self.events)<48,'TRACE_LIMIT')
            event={'batchId':self.batch,'sequence':len(self.events),'elapsedMs':max(0,int((self.clock()-self.started)*1000)),
                   'kind':kind,'phase':phase}
            if metadata is not None:
                validate_metadata(metadata);event['metadata']=copy.deepcopy(metadata)
            self.sink(event)  # fsync before the blocking phase begins
            self.events.append(event)
            if kind=='ENTER':self.active=phase
            elif kind=='EXIT':self.active=None
            if metadata is not None:self.metadata.update(copy.deepcopy(metadata))
            return True
    def stage(self,name,operation):
        need(self.emit('ENTER',name),'TRACE_FROZEN')
        try:result=operation()
        except BaseException:
            self.emit('FAILED',name)
            raise
        need(self.emit('EXIT',name),'TRACE_FROZEN')
        return result
    def freeze(self):
        with self.lock:
            if self.frozen_ms is None:self.frozen_ms=max(0,int((self.clock()-self.started)*1000))
            self.frozen=True
            return {'events':copy.deepcopy(self.events),'activePhase':self.active,'metadata':copy.deepcopy(self.metadata),
                    'elapsedMs':self.frozen_ms,'remoteCancellationConfirmed':False}


class Gateway:
    def __init__(self,factory,key,live=False):
        self.factory=factory;self.key=key;self.live=live;self.connection=None;self.cancelled=threading.Event()
    @classmethod
    def offline(cls,factory):return cls(factory,'synthetic-observed-key')
    @classmethod
    def provider(cls,key):
        need(os.environ.get('SEMANTIC_BOUNDARY_OBSERVED_LAUNCH')==MARKER,'EXPLICIT_LAUNCH_REQUIRED')
        need(type(key) is str and bool(key.strip()) and '\r' not in key and '\n' not in key,'KEY_REQUIRED')
        return cls(lambda seconds:http.client.HTTPSConnection('api.openai.com',443,timeout=seconds,
                       context=ssl.create_default_context()),key,live=True)
    def call(self,wire,seconds,trace,step):
        need(not self.cancelled.is_set(),'CANCELLED')
        connection=None
        try:
            def connect():
                nonlocal connection
                connection=self.factory(seconds);self.connection=connection
                need(not self.cancelled.is_set(),'CANCELLED');connection.connect()
            trace.stage('CONNECT_DNS_TCP_TLS',connect)
            connection.auto_open=0;need(not self.cancelled.is_set(),'CANCELLED')
            trace.stage('SEND_REQUEST',lambda:connection.request('POST','/v1/responses',body=wire,headers={
                'Authorization':'Bearer '+self.key,'Content-Type':'application/json'}))
            response=trace.stage('WAIT_HEADERS',connection.getresponse)
            trace.emit('METADATA',metadata=header_metadata(response.status,response.getheader('x-request-id')))
            body=trace.stage('READ_BODY',lambda:response.read(262145))
            # Sanitized metadata is forced before decoding/contract rejection.
            trace.emit('METADATA',metadata=trace.stage('PROJECT_METADATA',lambda:body_metadata(body,step)))
            return response.status,body
        finally:
            if connection is not None:connection.close()
            self.connection=None
    def cancel(self):
        self.cancelled.set();connection=self.connection
        if connection is not None:
            try:
                if connection.sock is not None:connection.sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
            connection.close()


def wait_operation(operation,seconds,gateway,trace):
    out=queue.Queue(maxsize=1)
    def work():
        try:out.put((True,operation()))
        except BaseException as error:out.put((False,error))
    worker=threading.Thread(target=work,daemon=True);worker.start()
    try:ok,value=out.get(timeout=seconds)
    except queue.Empty:
        trace.freeze();gateway.cancel();raise old.Stop('TIMEOUT_OUTCOME_UNKNOWN') from None
    except BaseException:
        trace.freeze();gateway.cancel();raise
    if not ok:
        if isinstance(value,old.Stop):raise value
        raise old.Stop('TRANSPORT_OR_LOCAL_FAILURE') from None
    return value


def evaluate(plan,prepared,directory,gateway,refresh,request_seconds=20,run_seconds=420):
    need(0<request_seconds<=20 and 0<run_seconds<=420 and len(prepared)==len(plan['steps'])==12,'OBSERVED_LIMIT')
    need(all(p.batch_id==s['batchId'] for p,s in zip(prepared,plan['steps'])),'OBSERVED_ORDER')
    if gateway.live:
        need(Path(directory).absolute()==old.SOURCE/BASE/'paid' and os.environ.get('SEMANTIC_BOUNDARY_OBSERVED_LAUNCH')==MARKER,'CANONICAL_LAUNCH_REQUIRED')
    refresh()
    domain='LIVE' if gateway.live else 'TEST_SYNTHETIC'
    journal=old.Journal(directory,plan,domain);rows=[];attempts=0;trace=None;batch=None;status='COMPLETE_DECLARATIONS_NOT_ENTAILED'
    deadline=time.monotonic()+run_seconds
    try:
        journal.append('START',{'planSha256':c.sha(c.compact(plan))})
        for p,step in zip(prepared,plan['steps']):
            batch=p.batch_id
            refresh();need(time.monotonic()<deadline,'RUN_DEADLINE')
            journal.reserve(step)
            trace=Trace(p.batch_id,lambda event:journal.append('OBSERVATION',event))
            timeout=min(request_seconds,deadline-time.monotonic());need(timeout>0,'RUN_DEADLINE')
            attempts+=1
            def receive():
                wire=trace.stage('BIND_WIRE',lambda:c.compact(p.wire))
                need(c.sha(wire)==step['wireSha256'],'WIRE_CHANGED')
                http_status,body=gateway.call(wire,timeout,trace,step)
                outcome,raw,usage=trace.stage('DECODE',lambda:old.decode(http_status,body,step))
                checked=None
                if outcome=='DECODED':
                    try:
                        checked=trace.stage('CHECK_DECLARATIONS',lambda:c.check_response(p,raw,c.prior.snapshots(p)))
                        outcome='DECLARATIONS_CHECKED_NOT_ENTAILED'
                    except Exception as error:
                        if journal.poisoned:raise error
                        outcome='DECLARATION_OR_SNAPSHOT_INVALID'
                return outcome,raw,usage,checked
            outcome,raw,usage,checked=wait_operation(receive,timeout,gateway,trace)
            trace.stage('REFRESH_AFTER',refresh);need(time.monotonic()<deadline,'RUN_DEADLINE')
            snapshot=trace.freeze()
            if raw is not None:old.immutable(journal.directory/p.batch_id,{'response.json':raw})
            row={'batchId':p.batch_id,'status':outcome,'usage':usage,'checked':checked,
                 'responseSha256':c.sha(raw) if raw is not None else None,'observation':snapshot}
            journal.append('RESULT',row);rows.append(row)
            if outcome!='DECLARATIONS_CHECKED_NOT_ENTAILED':status='STOPPED_'+outcome;break
            trace=None
    except BaseException as error:
        status='STOPPED_'+(error.code if isinstance(error,old.Stop) else 'INTERRUPTED_OR_LOCAL_FAILURE')
        snapshot=trace.freeze() if trace is not None else None
        gateway.cancel()
        if not journal.poisoned:journal.append('STOP',{'status':status,'observation':snapshot,'cancelRequested':True})
    finally:
        try:
            need(not journal.poisoned,'JOURNAL_WRITE_OUTCOME_UNKNOWN')
            journal.append('END',{'status':status})
        finally:journal.close();gateway.cancel()
    recorded=[r['usage'] for r in rows if r['usage'] is not None]
    # Even if the main operation failed, validated usage may already be durable.
    if trace is not None:
        metadata=trace.freeze()['metadata']
        if len(rows)<attempts and metadata.get('usageState')=='VALID':recorded.append(metadata['usage'])
    report={'protocol':PROTOCOL,'domain':domain,'status':status,'attempts':attempts,'results':rows,
            'stoppedBatchId':batch if status.startswith('STOPPED_') else None,
            'lastObservation':trace.freeze() if trace is not None else None,
            'unattemptedBatches':12-attempts,'usageKnown':len(recorded),'usageUnknown':attempts-len(recorded),
            'knownTokens':{k:sum(u[k] for u in recorded) for k in ('input','cached','output','reasoning')},
            'sessionReservedUsd':str(journal.reserved),'cumulativeReservedUsd':str(PRIOR+journal.reserved),
            'actualBilledUsd':'UNKNOWN','semanticQuality':'UNJUDGED','independentHumans':0,
            'wholeRequestVerified':False,'applicationEligible':False,'meaningCertified':False}
    old.immutable(journal.directory/'report',{'result.json':c.encoded(report)})
    return report


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group();mode.add_argument('--prepare',action='store_true');mode.add_argument('--run',action='store_true')
    args=parser.parse_args(argv)
    if not args.prepare and not args.run:
        print(json.dumps({'protocol':PROTOCOL,'status':'OBSERVED_NOT_REQUESTED','inputsParsed':False,'keyRead':False,'providerCalls':0}));return 0
    key_read=False;dispatch_possible=False
    try:
        if args.run:need(os.environ.get('SEMANTIC_BOUNDARY_OBSERVED_LAUNCH')==MARKER,'EXPLICIT_LAUNCH_REQUIRED')
        value=os.environ.get('CHAT_EVAL_MAX_USD','0.50')
        need(bool(re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]{1,9})?',value)),'CEILING_INVALID')
        ceiling=Decimal(value)
        plan,prepared=prepare(ceiling=ceiling)
        need(not (old.SOURCE/BASE/'paid').exists(),'ALREADY_STARTED_REVIEW_REQUIRED')
        for root in (old.SOURCE,old.EXECUTION):old.immutable(root/BASE/'prepared-v1',{'plan.json':c.encoded(plan)})
        print(json.dumps({'protocol':PROTOCOL,'status':'PREPARED_EXPLICIT_RUN_REQUIRED','requests':12,'candidates':42,
                          'keyRead':False,'providerCalls':0,'newWorstReservationUsd':plan['sessionWorstReservationUsd']}))
        if not args.run:return 0
        key=os.environ.get('CHAT_EVAL_OPENAI_API_KEY');key_read=True;gateway=Gateway.provider(key)
        def refresh():
            fresh,_=prepare(ceiling=ceiling);need(history.same(plan,fresh),'OBSERVED_PLAN_CHANGED')
        dispatch_possible=True
        report=evaluate(plan,prepared,old.SOURCE/BASE/'paid',gateway,refresh)
        print(json.dumps({k:report[k] for k in ('protocol','status','attempts','usageKnown','usageUnknown','sessionReservedUsd')}))
        return 0 if report['status']=='COMPLETE_DECLARATIONS_NOT_ENTAILED' else 2
    except Exception as error:
        print(json.dumps({'protocol':PROTOCOL,'status':error.code if isinstance(error,old.Stop) else 'PREPARATION_OR_LOCAL_FAILURE',
                          'keyRead':key_read,'providerCalls':'UNKNOWN' if dispatch_possible else 0}));return 2


if __name__=='__main__':raise SystemExit(main())
