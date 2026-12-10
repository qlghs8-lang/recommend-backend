"""Separate compact development evaluation. Default: no input/key/network access.

--prepare is read-only except immutable preparation artifacts. --run additionally
requires the private-terminal launch marker. Never invoke it during preparation.
HTTPS transport is Python stdlib, not the previously tested Java memory SDK.
"""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import http.client
import json
import os
from pathlib import Path
import queue
import re
import ssl
import socket
import threading
import time

import semantic_boundary_compact as c

ROOT = c.ROOT
SOURCE = Path('C:/Users/jaehyeon/recommend-backend')
EXECUTION = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
BASE = 'target/semantic-boundary-live-20261129'
POLICY = 'src/test/resources/chat/semantic-boundary-live-v1.json'
POLICY_SHA = '73ccc48aaf7d3e4acfbc126211f05c30e4b2496f17f54e978dfb39308e703213'
PROTOCOL = 'SEMANTIC_BOUNDARY_LIVE_V1'
MARKER = 'SEMANTIC_BOUNDARY_V1_EXPLICIT'
PRIOR = Decimal('1.994072100')
CAP, APPROVED = Decimal('0.50'), Decimal('3')


class Stop(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__('Compact development evaluation: ' + code)


def need(condition, code):
    if not condition:
        raise Stop(code)


def utc():
    return datetime.now(timezone.utc)


def clean_path(root, rel):
    root = Path(root).resolve()
    path = root / rel
    need(path.resolve().is_relative_to(root), 'PATH_ESCAPE')
    need(not any(p.is_symlink() for p in (path, *path.parents)), 'SYMLINK')
    return path


def pin(root, rel, digest):
    path = clean_path(root, rel)
    need(path.is_file() and path.stat().st_size <= 8_000_000, 'INPUT_SIZE')
    raw = path.read_bytes()
    need(c.sha(raw) == digest, 'INPUT_DRIFT')
    return raw


def schema_audit(schema):
    """Conservative supported subset only; not a provider acceptance certificate."""
    counts = {'properties': 0, 'maxDepth': 0, 'enumValues': 0, 'stringCharacters': 0}
    def visit(node, depth):
        need(type(node) is dict, 'SCHEMA')
        kind = node.get('type')
        allowed = {'type', 'enum'}
        if kind == 'object':
            allowed |= {'properties', 'required', 'additionalProperties'}
            props = node.get('properties')
            need(type(props) is dict and node.get('additionalProperties') is False and
                 type(node.get('required')) is list and len(node['required']) == len(props) and
                 set(node['required']) == set(props), 'SCHEMA_OBJECT')
            counts['properties'] += len(props)
            counts['stringCharacters'] += sum(len(k) for k in props)
            for sub in props.values(): visit(sub, depth + 1)
        elif kind == 'array':
            allowed |= {'items', 'minItems', 'maxItems'}
            need(type(node.get('minItems')) is int and type(node.get('maxItems')) is int and
                 0 <= node['minItems'] <= node['maxItems'] <= 8, 'SCHEMA_ARRAY')
            visit(node['items'], depth + 1)
        elif kind == 'string':
            allowed |= {'minLength', 'maxLength'}
        else:
            need(kind == 'integer', 'SCHEMA_TYPE')
        need(set(node) <= allowed, 'SCHEMA_KEYWORD')
        values = node.get('enum', [])
        need(type(values) is list and all(type(v) in (str, int) for v in values), 'SCHEMA_ENUM')
        counts['enumValues'] += len(values)
        counts['stringCharacters'] += sum(len(v) for v in values if type(v) is str)
        need(len(values) <= 250 or sum(len(v) for v in values if type(v) is str) <= 15000, 'SCHEMA_ENUM_SIZE')
        counts['maxDepth'] = max(depth, counts['maxDepth'])
    need(schema.get('type') == 'object', 'SCHEMA_ROOT')
    visit(schema, 1)  # Counts arrays as levels too, conservatively.
    need(counts['properties'] <= 5000 and counts['maxDepth'] <= 10 and
         counts['enumValues'] <= 1000 and counts['stringCharacters'] <= 120000, 'SCHEMA_LIMIT')
    return counts


def verify_price(price, now):
    try:
        checked = datetime.fromisoformat(price['checkedAtUtc'].replace('Z', '+00:00'))
        expires = datetime.fromisoformat(price['expiresAtUtc'].replace('Z', '+00:00'))
        need(checked <= now < expires and 0 < (expires - checked).total_seconds() <= 86400, 'PRICE_STALE')
        need(price['source'] == 'https://developers.openai.com/api/docs/pricing.md' and
             price['modelSource'] == 'https://developers.openai.com/api/docs/models/gpt-6-luna' and
             price['standardShortInput'] == '0.10' and price['standardShortOutput'] == '0.50' and
             price['standardLongMaxCacheWrite'] == '0.50' and price['standardLongOutput'] == '0.75' and
             price['regionalUplift'] == '0.10' and price['reserveInput'] == '0.55' and
             price['reserveOutput'] == '0.825', 'PRICE_INVALID')
    except Stop:
        raise
    except Exception:
        raise Stop('PRICE_INVALID') from None


def amount(proxy, output):
    return (Decimal(proxy) * Decimal('0.55') + Decimal(output) * Decimal('0.825')) / 1000000


def immutable(directory, files):
    directory = Path(directory)
    need(not any(p.is_symlink() for p in (directory, *directory.parents)), 'SYMLINK')
    if directory.exists():
        need({p.name for p in directory.iterdir()} == set(files) and all(
            not (directory/k).is_symlink() and (directory/k).read_bytes() == v for k,v in files.items()), 'ARTIFACT_CHANGED')
        return
    directory.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        need(Path(name).name == name and name not in ('.', '..'), 'ARTIFACT_PATH')
        with (directory/name).open('xb') as stream:
            stream.write(raw); stream.flush(); os.fsync(stream.fileno())


def prepare(source=SOURCE, execution=EXECUTION, now=None, ceiling=CAP):
    """Heldout/annotations/old paid artifacts: hashes only, never parse bodies."""
    now = now or utc()
    need(Decimal('0') < ceiling <= CAP, 'CEILING_INVALID')
    policy_raw = pin(source, POLICY, POLICY_SHA)
    pin(execution, POLICY, POLICY_SHA)
    policy = c.read_json(policy_raw)
    verify_price(policy['pricing'], now)
    need(policy['protocol'] == PROTOCOL and policy['model'] == 'gpt-6-luna' and
         policy['priorReservedUsd'] == str(PRIOR) and policy['capUsd'] == '0.50' and
         policy['approvedUsd'] == '3' and policy['maxAttempts'] == 17 and
         policy['maxOutputTokens'] == 4096 and policy['automaticRetries'] == 0 and
         policy['requestTimeoutSeconds'] == 20 and policy['runTimeoutSeconds'] == 420, 'POLICY_INVALID')
    for root in (source, execution):
        for rel, digest in policy['inputsSha256'].items(): pin(root, rel, digest)
    for rel, digest in policy['paidSha256'].items(): pin(source, rel, digest)
    files = c.build(source)
    other = c.build(execution)
    need(files == other, 'CHECKOUT_DRIFT')
    need(c.sha(files['memory-plan.json']) == policy['memoryPlanSha256'], 'MEMORY_PLAN_DRIFT')
    for root in (source, execution):
        for name, raw in files.items():
            pin(root, c.BASE+'/prepared-v1/'+name, c.sha(raw))
    pairs, _, instruction = c.inputs(source)
    prepared = [c._prepare(e,s,instruction) for e,s in pairs]
    steps = []
    for p in prepared:
        wire = c.compact(p.wire); proxy = len(wire) + 16384
        need(p.wire['model'] == 'gpt-6-luna' and p.wire['service_tier'] == 'default' and
             p.wire['max_output_tokens'] == 4096 and all(p.wire[k] is False for k in ('store','stream','background')),
             'WIRE_POLICY')
        need(proxy <= 272000, 'TOKEN_PROXY_LIMIT')
        steps.append({'batchId': p.batch_id, 'fingerprint': p.context['fingerprint'], 'wireSha256': c.sha(wire),
                      'wireBytes': len(wire), 'inputTokenProxy': proxy, 'outputAllowance': 4096,
                      'reservedUsd': str(amount(proxy,4096)), 'schemaAudit': schema_audit(p.schema),
                      'syntheticResponseBytes': len(c.compact(c.response(p)))})
    total = sum((Decimal(s['reservedUsd']) for s in steps), Decimal(0))
    need(len(steps) == 17 and sum(len(p.context['candidates']) for p in prepared) == 61 and
         total <= ceiling and PRIOR + total <= APPROVED and
         sum(s['inputTokenProxy']+2*s['outputAllowance'] for s in steps) <= 2000000, 'BUDGET_LIMIT')
    # Pin this new runner/launcher as well. No self-referential policy hash.
    local_pins = {rel: c.sha(clean_path(source,rel).read_bytes()) for rel in
                  ('scripts/semantic_boundary_live.py','scripts/run_semantic_boundary_live.ps1')}
    for rel, digest in local_pins.items(): pin(execution,rel,digest)
    plan = {'protocol': PROTOCOL, 'wireProtocol': c.PROTOCOL, 'policySha256': POLICY_SHA,
            'runnerPins': local_pins, 'priorPaidSha256': policy['paidSha256'],
            'priorReservedUsd': str(PRIOR), 'sessionCeilingUsd': str(ceiling), 'approvedCumulativeUsd': str(APPROVED),
            'sessionWorstReservationUsd': str(total), 'cumulativeWorstReservationUsd': str(PRIOR+total),
            'steps': steps, 'serverOnlyStepsExcluded': ['D15-B01','D15-B02','D15-B03'],
            'outputTokensIncludeReasoning': True, 'outputAdequacy': 'UNVERIFIED',
            'providerSchemaAcceptance': 'UNVERIFIED', 'actualBilledUsd': 'UNKNOWN',
            'transport': 'PYTHON_STDLIB_HTTPS_NOT_JAVA_SDK', 'semanticQuality': 'UNJUDGED',
            'wholeRequestVerified': False, 'applicationEligible': False, 'meaningCertified': False}
    return plan, prepared


class Journal:
    """Exclusive directory claim, forced hash chain. Never resume/refund/reuse."""
    def __init__(self, directory, plan, domain):
        need(domain in ('LIVE','TEST_SYNTHETIC'), 'JOURNAL_DOMAIN')
        self.directory = Path(directory)
        need(not any(p.is_symlink() for p in (self.directory, *self.directory.parents)), 'SYMLINK')
        self.directory.parent.mkdir(parents=True, exist_ok=True)
        try: self.directory.mkdir(exist_ok=False)
        except FileExistsError: raise Stop('ALREADY_STARTED_REVIEW_REQUIRED') from None
        self.stream = (self.directory/'journal.jsonl').open('xb')
        self.previous = '0'*64; self.sequence = 0; self.reserved = Decimal(0)
        self.poisoned = False
        try: self.append('HEADER', {'domain':domain,'plan':plan})
        except BaseException:
            self.close(); raise

    def append(self, kind, data):
        need(not self.poisoned, 'JOURNAL_WRITE_OUTCOME_UNKNOWN')
        content = {'sequence':self.sequence, 'previous':self.previous, 'type':kind, 'data':data}
        digest = c.sha(c.compact(content))
        raw = c.compact(dict(content,sha256=digest)) + b'\n'
        need(self.stream.tell()+len(raw) <= 524288, 'JOURNAL_SIZE')
        try:
            self.stream.write(raw); self.stream.flush(); os.fsync(self.stream.fileno())
        except BaseException:
            self.poisoned = True
            raise Stop('JOURNAL_WRITE_OUTCOME_UNKNOWN') from None
        self.previous = digest; self.sequence += 1

    def reserve(self, step):
        self.append('RESERVE', step)
        self.reserved += Decimal(step['reservedUsd'])

    def close(self):
        self.stream.close()


def decode(status, body, step):
    need(status == 200, 'RATE_LIMITED' if status == 429 else 'PROVIDER_ERROR')
    need(type(body) is bytes and len(body) <= 262144, 'RESPONSE_SIZE')
    try:
        data = c.read_json(body)
        need(data.get('model') == 'gpt-6-luna' and data.get('service_tier') == 'default', 'RESPONSE_MODEL_TIER')
        usage = data['usage']
        tokens = {'input':usage['input_tokens'], 'cached':usage['input_tokens_details']['cached_tokens'],
                  'output':usage['output_tokens'], 'reasoning':usage['output_tokens_details']['reasoning_tokens']}
        need(all(type(v) is int and v >= 0 for v in tokens.values()) and
             tokens['cached'] <= tokens['input'] <= step['inputTokenProxy'] and
             tokens['reasoning'] <= tokens['output'] <= step['outputAllowance'] and
             type(usage['total_tokens']) is int and usage['total_tokens'] == tokens['input']+tokens['output'], 'USAGE_INVALID')
        if data.get('status') != 'completed' or data.get('error') is not None or data.get('incomplete_details') is not None:
            return 'INCOMPLETE_OR_ERROR', None, tokens
        messages = []
        for item in data['output']:
            if item['type'] == 'reasoning': continue
            need(item['type'] == 'message' and item['status'] == 'completed' and item['role'] == 'assistant', 'OUTPUT_INVALID')
            messages.append(item)
        need(len(messages) == 1 and len(messages[0]['content']) == 1, 'OUTPUT_INVALID')
        part = messages[0]['content'][0]
        if part['type'] == 'refusal': return 'REFUSAL', None, tokens
        need(part['type'] == 'output_text' and type(part['text']) is str and bool(part['text'].strip()), 'OUTPUT_INVALID')
        raw = part['text'].encode('utf-8')
        need(len(raw) <= 65536, 'OUTPUT_SIZE')
        return 'DECODED', raw, tokens
    except Stop:
        raise
    except Exception:
        raise Stop('RESPONSE_INVALID') from None


class Provider:
    """One fixed TLS host/path; no redirects/proxies/retries or response logging."""
    def __init__(self, key):
        need(os.environ.get('SEMANTIC_BOUNDARY_LIVE_LAUNCH') == MARKER, 'EXPLICIT_LAUNCH_REQUIRED')
        need(type(key) is str and bool(key.strip()) and '\r' not in key and '\n' not in key, 'KEY_REQUIRED')
        self.key = key; self.connection = None; self.cancelled = threading.Event(); self.guard = threading.Lock()

    def call(self, wire, timeout):
        connection = http.client.HTTPSConnection('api.openai.com',443,timeout=timeout,context=ssl.create_default_context())
        with self.guard:
            need(not self.cancelled.is_set(), 'TRANSPORT_CANCELLED')
            self.connection = connection
        try:
            # DNS/connect may outlive a local timeout. Check cancellation before
            # writing headers and disable http.client's implicit reconnect.
            connection.connect()
            connection.auto_open = 0
            need(not self.cancelled.is_set(), 'TRANSPORT_CANCELLED')
            connection.request('POST','/v1/responses',body=wire,headers={
                'Authorization':'Bearer '+self.key,'Content-Type':'application/json'})
            response = connection.getresponse()
            body = response.read(262145)
            need(len(body) <= 262144, 'RESPONSE_SIZE')
            return response.status, body
        finally:
            connection.close()
            with self.guard: self.connection = None

    def cancel(self):
        self.cancelled.set()
        with self.guard:
            connection = self.connection
        if connection is not None:
            try:
                if connection.sock is not None: connection.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            connection.close()


def bounded(operation, seconds, gateway):
    result = queue.Queue(maxsize=1)
    def work():
        try: result.put((True,operation()))
        except BaseException as error: result.put((False,error))
    thread = threading.Thread(target=work,daemon=True); thread.start()
    try: ok, value = result.get(timeout=seconds)
    except queue.Empty:
        gateway.cancel(); raise Stop('TIMEOUT_OUTCOME_UNKNOWN') from None
    except BaseException:
        gateway.cancel(); raise
    if not ok:
        if isinstance(value,Stop): raise value
        raise Stop('TRANSPORT_OR_CHECK_OUTCOME_UNKNOWN') from None
    return value


def evaluate(plan, prepared, directory, gateway, refresh, domain='TEST_SYNTHETIC', request_seconds=20, run_seconds=420):
    need(0 < request_seconds <= 20 and 0 < run_seconds <= 420 and len(prepared)==len(plan['steps'])==17 and
         len({p.batch_id for p in prepared})==17, 'RUN_LIMIT')
    need(domain in ('LIVE','TEST_SYNTHETIC') and (domain=='LIVE') == isinstance(gateway,Provider), 'TRANSPORT_DOMAIN')
    if domain == 'LIVE':
        need(Path(directory).absolute() == SOURCE/BASE/'paid' and
             os.environ.get('SEMANTIC_BOUNDARY_LIVE_LAUNCH') == MARKER, 'CANONICAL_LAUNCH_REQUIRED')
    refresh()
    journal = Journal(directory,plan,domain)
    rows = []; deadline = time.monotonic()+run_seconds; status = 'COMPLETE_DECLARATIONS_NOT_ENTAILED'
    attempts = 0
    try:
        journal.append('START', {'planSha256':c.sha(c.compact(plan))})
        for p,step in zip(prepared,plan['steps']):
            need(time.monotonic() < deadline, 'RUN_DEADLINE')
            refresh()
            need(time.monotonic() < deadline, 'RUN_DEADLINE')
            wire = c.compact(p.wire)
            need(p.batch_id == step['batchId'] and c.sha(wire) == step['wireSha256'], 'WIRE_DRIFT')
            journal.reserve(step)  # force before any transport; failure/timeout never refunds
            timeout = min(request_seconds,deadline-time.monotonic())
            need(timeout > 0, 'RUN_DEADLINE')
            attempts += 1
            def receive():
                http_status,body = gateway.call(wire,timeout)
                outcome,raw,usage = decode(http_status,body,step)
                checked = None
                if outcome == 'DECODED':
                    try:
                        checked = c.check_response(p,raw,c.prior.snapshots(p))
                        outcome = 'DECLARATIONS_CHECKED_NOT_ENTAILED'
                    except Exception: outcome = 'DECLARATION_OR_SNAPSHOT_INVALID'
                return outcome,raw,usage,checked
            outcome,raw,usage,checked = bounded(receive,timeout,gateway)
            need(time.monotonic() < deadline, 'RUN_DEADLINE_OUTCOME_UNKNOWN')
            refresh()  # changed inputs or stale pricing forbid accepting a late result
            if raw is not None:
                immutable(journal.directory/step['batchId'], {'response.json':raw})
            row = {'batchId':step['batchId'],'status':outcome,'usage':usage,
                   'responseSha256':c.sha(raw) if raw is not None else None,'checked':checked}
            journal.append('RESULT',row); rows.append(row)
            if outcome != 'DECLARATIONS_CHECKED_NOT_ENTAILED':
                status = 'STOPPED_'+outcome; break
    except BaseException as error:
        status = 'STOPPED_'+(error.code if isinstance(error,Stop) else 'INTERRUPTED_OR_LOCAL_FAILURE')
        gateway.cancel()
        # A failed write may leave a partial record: do not attempt to repair/resume it.
    finally:
        try:
            need(not journal.poisoned,'JOURNAL_WRITE_OUTCOME_UNKNOWN')
            journal.append('END',{'status':status})
        finally:
            journal.close(); gateway.cancel()
    report = {'protocol':PROTOCOL,'domain':domain,'status':status,'attempts':attempts,
              'results':rows,'unattemptedBatches':17-attempts,'usageKnown':len([r for r in rows if r['usage'] is not None]),
              'usageUnknown':attempts-len([r for r in rows if r['usage'] is not None]),
              'sessionReservedUsd':str(journal.reserved),'cumulativeReservedUsd':str(PRIOR+journal.reserved),
              'actualBilledUsd':'UNKNOWN','semanticQuality':'UNJUDGED','independentHumans':0,
              'wholeRequestVerified':False,'applicationEligible':False,'meaningCertified':False}
    immutable(journal.directory/'report',{'result.json':c.encoded(report)})
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--prepare',action='store_true'); mode.add_argument('--run',action='store_true')
    args = parser.parse_args(argv)
    if not args.prepare and not args.run:
        print(json.dumps({'protocol':PROTOCOL,'status':'LIVE_NOT_REQUESTED','keyRead':False,'inputsParsed':False,'providerCalls':0}))
        return 0
    key_read = False; dispatch_possible = False
    try:
        if args.run: need(os.environ.get('SEMANTIC_BOUNDARY_LIVE_LAUNCH') == MARKER,'EXPLICIT_LAUNCH_REQUIRED')
        value = os.environ.get('CHAT_EVAL_MAX_USD','0.50')
        need(bool(re.fullmatch(r'(?:0|[1-9][0-9]*)(?:\.[0-9]{1,9})?',value)), 'CEILING_INVALID')
        ceiling = Decimal(value)
        plan,prepared = prepare(ceiling=ceiling)
        need(not (SOURCE/BASE/'paid').exists(),'ALREADY_STARTED_REVIEW_REQUIRED')
        for root in (SOURCE,EXECUTION):
            immutable(clean_path(root,BASE+'/prepared-v1'),{'plan.json':c.encoded(plan)})
        print(json.dumps({'protocol':PROTOCOL,'status':'READY_FOR_EXPLICIT_RUN','keyRead':False,'providerCalls':0,
                          'worstReservationUsd':plan['sessionWorstReservationUsd'],'qualityAccepted':False}))
        if not args.run: return 0
        key = os.environ.get('CHAT_EVAL_OPENAI_API_KEY')
        key_read = True
        gateway = Provider(key)
        def refresh():
            fresh,_ = prepare(ceiling=ceiling)
            need(fresh == plan,'LIVE_PLAN_CHANGED')
        dispatch_possible = True
        report = evaluate(plan,prepared,SOURCE/BASE/'paid',gateway,refresh,domain='LIVE')
        print(json.dumps({k:report[k] for k in ('protocol','status','attempts','sessionReservedUsd','usageUnknown')}))
        return 0 if report['status']=='COMPLETE_DECLARATIONS_NOT_ENTAILED' else 2
    except Stop as error:
        print(json.dumps({'protocol':PROTOCOL,'status':error.code,'keyRead':key_read,
                          'providerCalls':'UNKNOWN' if dispatch_possible else 0,'qualityAccepted':False}))
        return 2
    except Exception:
        print(json.dumps({'protocol':PROTOCOL,'status':'PREPARATION_OR_LOCAL_FAILURE','qualityAccepted':False}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
