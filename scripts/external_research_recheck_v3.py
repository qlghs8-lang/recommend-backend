"""V3 offline protocol and successor gate. Live activation is deliberately unavailable."""
import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import threading
import time
import uuid
import external_research_regression as R
import external_integration_v2_classifier_diagnostics as diagnostic

B, P, D = R.B, R.P, R.D
require = B.require
ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'EXTERNAL_RESEARCH_RECHECK_V3'
ORDER = ('A1', 'A3', 'A4', 'A2', 'A5', 'B1', 'B3', 'B2', 'B4', 'C1', 'D1')
OFFLINE = 'target/external-research-recheck-v3-offline-v1'
REGISTRY = 'target/external-integration-paid-registry-v1'
PAID = 'target/external-research-recheck-v3-approved-v1'
PLAN = 'docs/AI_EXTERNAL_RESEARCH_RECHECK_PLAN_2026-12-02.md'
FILES = ('scripts/external_research_recheck_v3.py', 'scripts/test_external_research_recheck_v3.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchRecheckV3Check.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchRecheckV3Test.java',
         'docs/AI_EXTERNAL_RESEARCH_RECHECK_V3_2026-12-02.md', PLAN)
BASE = 'target/external-research-recheck-v3-preparation-20261202'


def scenarios(root=ROOT):
    rows = P.read_json(root / D.preflight.prepared.review.FIXTURE)['scenarios']
    require(len(rows) == 11 and {r['id'] for r in rows} == set(ORDER), 'FIXTURE_DRIFT')
    by_id = {r['id']: r for r in rows}
    return [by_id[sid] for sid in ORDER]


def snapshot(root=ROOT):
    R.check(root)
    result = R.snapshot(root)
    result['scope'] = SCOPE
    result['status'] = 'OFFLINE_VERIFIED_LIVE_ACTIVATION_UNAVAILABLE'
    result['scenarioOrder'] = list(ORDER)
    result['sourceSha256'].update({r: P.sha(root / r) for r in FILES})
    result['historicalManifestSha256'][R.BASE + '/' + R.MANIFEST] = P.sha(root / R.BASE / R.MANIFEST)
    for prefix in ('ExternalResearchRecheckV3Check', 'ExternalResearchRecheckV3Test'):
        classes = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in classes), 'V3_COMPILED_TEST_REQUIRED')
        result['bytecodeSha256'].update({p.relative_to(root).as_posix(): P.sha(p) for p in classes})
    result['liveActivationImplemented'] = False
    return result


def prepare(root=ROOT):
    value = snapshot(root)
    path = root / BASE / 'prepared-v1.json'
    if path.exists():
        require(P.read_json(path) == value, 'V3_DRIFT_NO_REPIN')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        B.ledger.durable(path, value)
    return value


def check(root=ROOT):
    require(P.read_json(root / BASE / 'prepared-v1.json') == snapshot(root), 'V3_DRIFT_NO_REPIN')


@dataclass(frozen=True)
class ServerLocator:
    owner: int
    room: int
    assistant_id: int
    ordinal: int
    identities: tuple


def identity(s):
    return ('TMDB_EXTERNAL', 'TV', 261145) if s['room'] == 'A' else ('CATALOG', 'MOVIE', 352)


class ContractError(P.PreparationError):
    def __init__(self, reason, field, value=None, expected='V3_FIXED_CONTRACT'):
        self.report = diagnostic._report(reason, field, value, expected)
        super().__init__('CLASSIFICATION_MISMATCH')


def expect(ok, reason, field, value=None, expected='V3_FIXED_CONTRACT'):
    if not ok:
        raise ContractError(reason, field, value, expected)


def classifier(response, s, locator=None, owner=None, room=None, latest=None):
    """Validate unchanged response bytes; position equivalence requires trusted server metadata."""
    try:
        fragments = []
        expect(type(response) is dict and type(response.get('output')) is list, 'OUTPUT_TYPE', 'output')
        for item in response['output']:
            expect(type(item) is dict and item.get('type') in ('message', 'reasoning'), 'OUTPUT_ITEM_KIND', 'output.type')
            if item['type'] == 'reasoning':
                continue
            expect(type(item.get('content')) is list, 'CONTENT_TYPE', 'content')
            for part in item['content']:
                expect(type(part) is dict and part.get('type') == 'output_text' and type(part.get('text')) is str,
                       'CONTENT_PART_KIND', 'content.type')
                fragments.append(part['text'])
        expect(sum(map(len, fragments)) <= 32000, 'TEXT_LIMIT', 'content.text')
        value = B.decode(''.join(fragments))
        expect(type(value) is dict and set(value) == {'composition', 'constraints'} and value['constraints'] == [], 'ROOT_FIELDS', 'root')
        c = value['composition']
        expect(type(c) is dict and set(c) == {'requests', 'comparison', 'splitAfter'} and c['comparison'] is False
               and c['splitAfter'] is None and type(c['requests']) is list and len(c['requests']) == 1, 'COMPOSITION_FIELDS', 'composition')
        op = c['requests'][0]
        if s['id'] in {'A1', 'B1', 'D1', 'C1'}:
            # Titles/empty-room clarification keep the frozen contract exactly.
            expect(s['id'] != 'C1' or op == dict(route='CLARIFY', reason=None, source=None), 'ROUTE', 'operation.route')
            try:
                B.classifier(response, s)
            except Exception:
                raise ContractError('TITLE_OR_CLARIFY_CONTRACT', 'operation') from None
            return
        fields = {'route', 'media', 'title', 'contentId', 'releaseYear', 'referenceTurn', 'referencePosition'}
        expect(type(op) is dict and set(op) == fields, 'OPERATION_FIELDS', 'operation')
        expect(op['route'] == 'DETAIL', 'ROUTE', 'operation.route', op['route'])
        for name in ('title', 'contentId', 'releaseYear'):
            expect(op[name] is None, 'FOLLOWUP_FIELDS', 'operation.' + name, op[name], 'NULL')
        expect(op['media'] == 'ANY', 'FOLLOWUP_MEDIA', 'operation.media', op['media'], 'ANY')
        expect(type(op['referenceTurn']) is int and op['referenceTurn'] == 1, 'REFERENCE_TURN', 'operation.referenceTurn', op['referenceTurn'], 'TURN_ONE_INTEGER')
        pos = op['referencePosition']
        expect(type(pos) is int and pos in (0, 1) and (s['id'] != 'A2' or pos == 1), 'REFERENCE_POSITION', 'operation.referencePosition', pos, 'TRUSTED_SINGLE_SLOT')
        expect(type(locator) is ServerLocator and locator == latest and type(owner) is int and type(room) is int
               and locator.owner == owner and locator.room == room and locator.assistant_id > 0 and locator.ordinal > 0
               and locator.identities == (identity(s),), 'SERVER_LOCATOR', 'server.locator', expected='OWNED_IMMEDIATE_SINGLE_EXPECTED_WORK')
    except ContractError:
        raise
    except Exception:
        raise ContractError('SHAPE_OR_JSON', 'json') from None


class Lease(B.ledger.CanonicalLease):
    """Same durable permits/limits, new scope and stricter source-review stop."""
    def __init__(self, directory, rows, clock=time.monotonic):
        self.directory = Path(directory); self.scenarios = rows; self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        self.directory.mkdir(parents=True, exist_ok=True)
        try:
            B.ledger.durable(self.directory / 'run.lock', dict(owner=self.owner, scope=SCOPE, state='CLAIMED_NO_REQUESTS'))
            self.event('CLAIMED', {})
        except (OSError, ValueError):
            self.stopped = True
            raise P.PreparationError('RUN_ALREADY_CLAIMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        super().event(stage, dict(values, protocolScope=SCOPE))

    def dispatch(self, permit, transport):
        with self.mutex:
            self.require(not self.stopped and self.pending == permit and permit.owner == self.owner
                         and permit.sequence not in self.sent, 'PERMIT_INVALID_OR_REPLAYED')
            self.sent.add(permit.sequence)
            self.event('DISPATCHED', dict(kind=permit.kind, permit=permit.sequence))
        try:
            result = transport()
        except Exception:
            with self.mutex:
                if not self.stopped:
                    self.stopped = True
                    self.event('REMOTE_OUTCOME_UNKNOWN', dict(reason='TRANSPORT_FAILED_DETAILS_WITHHELD'))
            raise P.PreparationError('REMOTE_OUTCOME_UNKNOWN_NO_RETRY') from None
        with self.mutex:
            # A concurrently stopped invocation cannot append even a second stop event.
            require(not self.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
            fields = {'status', 'inputTokens', 'outputTokens', 'totalTokens', 'billableSearches'}
            self.require(type(result) is dict and set(result) == fields, 'USAGE_UNKNOWN')
            valid = (result['status'] == 'completed'
                     and all(type(result[k]) is int and result[k] >= 0 for k in fields - {'status'})
                     and result['totalTokens'] == result['inputTokens'] + result['outputTokens']
                     and result['inputTokens'] <= (50000 if permit.kind == 'CLASSIFY' else 1050000)
                     and result['outputTokens'] <= 800 - self.output
                     and result['billableSearches'] == (1 if permit.kind == 'WEB' else 0))
            self.require(valid, 'RESPONSE_USAGE_OR_SEARCH_LIMIT')
            self.output += result['outputTokens']; self.pending = None
            self.event('RECEIVED', result)
            return result

    def finish(self, source_review=None):
        if self.current and self.current['purpose']:
            self.require(source_review in {'SUPPORTED', 'SAFE_ABSTENTION'}, 'UNVERIFIABLE_SOURCE_STOP')
        return super().finish(source_review)


class Session(B.Session):
    def __init__(self, lease, rows, transport, mode='OFFLINE', account_ids=None,
                 advance=None, turn_clock=time.monotonic):
        require(mode == 'OFFLINE', 'V3_SESSION_LIVE_ACTIVATION_UNAVAILABLE')
        self.lease = lease; self.scenarios = rows; self.transport = transport; self.mode = mode
        self.account_ids = account_ids or [1, 2]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = 0; self.official = 0; self.turn_tmdb = 0; self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set()
        self.latest = {}
        self.attested = None
        self.lease.event('BOUND_V3_PROTOCOL', dict(scope=SCOPE, mode=mode))

    def control(self, path, data):
        with self.mutex:
            if path == '/prior':
                self.active()
                require(not self.lease.turn_kinds and self.lease.pending is None, 'PRIOR_REQUIRED_BEFORE_CLASSIFIER')
                s = self.lease.current
                require(set(data) == {'ownerId', 'roomId', 'assistantId', 'ordinal', 'identities'}, 'PRIOR_FIELDS')
                require(all(type(data[k]) is int and data[k] > 0 for k in ('ownerId', 'roomId', 'assistantId', 'ordinal')),
                        'PRIOR_TYPES')
                room = self.rooms[s['room']]
                prior = self.latest.get(room)
                require(prior is not None and data == dict(ownerId=prior.owner, roomId=prior.room,
                        assistantId=prior.assistant_id, ordinal=prior.ordinal, identities=[list(i) for i in prior.identities]),
                        'PRIOR_NOT_IMMEDIATE_OWNED_SLOT')
                self.attested = prior
                return dict(status='PRIOR_ATTESTED')
            if path == '/hello':
                result = super().control(path, data)
                result['scope'] = SCOPE
                return result
            locator = None
            if path == '/saved':
                require(set(data) == {'scenario', 'turn', 'proof', 'serverLocator'}, 'SERVER_PROOF_REQUIRED')
                loc = data['serverLocator']; s = self.lease.current
                require(type(loc) is dict and set(loc) == {'ownerId', 'roomId', 'assistantId', 'ordinal', 'identities'}
                        and all(type(loc[k]) is int and loc[k] > 0 for k in ('ownerId', 'roomId', 'assistantId', 'ordinal')),
                        'SERVER_PROOF_SHAPE')
                require(loc['ownerId'] == self.account_ids[0] and loc['roomId'] == self.rooms[s['room']], 'SERVER_PROOF_OWNER')
                expected = [] if s['id'] == 'C1' else [list(identity(s))]
                require(loc['identities'] == expected, 'SERVER_PROOF_IDENTITIES')
                previous = self.latest.get(loc['roomId'])
                require(loc['ordinal'] == (previous.ordinal + 1 if previous else 1)
                        and (previous is None or loc['assistantId'] > previous.assistant_id), 'SERVER_PROOF_STALE')
                locator = ServerLocator(loc['ownerId'], loc['roomId'], loc['assistantId'], loc['ordinal'], tuple(tuple(i) for i in loc['identities']))
                data = {k: v for k, v in data.items() if k != 'serverLocator'}
            result = super().control(path, data)
            if path == '/begin' and result['status'] == 'BEGUN':
                self.attested = None
            if locator is not None:
                self.latest[locator.room] = locator
                self.lease.event('SERVER_LOCATOR_BOUND', dict(slotCount=len(locator.identities), assistantOrdinal=locator.ordinal))
            return result

    def sdk(self, raw):
        # Separate implementation avoids changing frozen globals/bytes or weakening the old guard.
        with self.mutex:
            self.allowance(); s = self.lease.current; r, kind = B.wire_request(raw, s, self.lease.output)
            require(datetime.now(B.timezone(B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            wait = self.allowance(5 if kind == 'WEB' else 0); permit = self.lease.reserve(kind); box = {}
            def send():
                body = B.bounded(self.transport, 'SDK', '/v1/responses', raw, wait)
                decoded = B.decode(body); box.update(body=body, decoded=decoded)
                safe = {k: v for k, v in decoded.get('usage', {}).items()
                        if k in {'input_tokens', 'output_tokens', 'total_tokens'} and type(v) is int and 0 <= v <= 2_000_000_000}
                billed = decoded.get('tool_usage', {}).get('web_search', {}).get('num_requests')
                if type(billed) is int and 0 <= billed <= 2_000_000_000:
                    safe['reportedBillableSearches'] = billed
                with self.lease.mutex:
                    require(not self.lease.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
                    self.lease.event('SAFE_RESPONSE_DIAGNOSTIC', safe)
                usage = B.usage(decoded, kind)
                require(usage['outputTokens'] <= r['max_output_tokens'], 'REQUEST_OUTPUT_LIMIT')
                return usage
            self.lease.dispatch(permit, send)
            if kind == 'CLASSIFY':
                room = self.rooms[s['room']]; locator = self.attested
                try:
                    classifier(box['decoded'], s, locator, self.account_ids[0], room, self.latest.get(room))
                except ContractError as error:
                    self.lease.event('CLASSIFIER_CONTRACT_DIAGNOSTIC', error.report)
                    self.stop('CLASSIFICATION_MISMATCH')
            if self.advance:
                self.advance(11)
            return box['body']


class SyntheticTransport(R.SyntheticTransport):
    def __init__(self, reject_a3=False, position=1):
        super().__init__(reject_a3); self.position = position

    def request(self, kind, path, body, timeout):
        result = super().request(kind, path, body, timeout)
        if kind == 'SDK' and 'tools' not in B.decode(body):
            s = self.session.lease.current
            if s['id'] not in {'A1', 'B1', 'D1', 'C1', 'A2'}:
                value = B.decode(result); op = B.decode(value['output'][-1]['content'][0]['text'])
                op['composition']['requests'][0]['referencePosition'] = self.position
                value['output'][-1]['content'][0]['text'] = json.dumps(op)
                return json.dumps(value).encode()
        return result


def offline_bridge(folder, reject=False, position=1):
    base = ROOT / OFFLINE
    require(base.resolve() == base and folder.resolve().parent == base and len(folder.name) == 32
            and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    binding = snapshot(ROOT)
    if (ROOT / BASE / 'prepared-v1.json').exists():
        check(ROOT)
    clock = [0.0]; lease = Lease(folder, scenarios(), lambda: clock[0])
    B.ledger.durable(folder / 'offline-binding.json', binding)
    transport = SyntheticTransport(reject, position)
    session = Session(lease, lease.scenarios, transport, 'OFFLINE', advance=lambda n: clock.__setitem__(0, clock[0] + n))
    transport.session = session
    session.hello_hook = lambda: require(snapshot(ROOT) == binding, 'V3_INPUTS_CHANGED_BEFORE_HELLO')
    server = B.server(session)
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def validate_approval(approval, manifest_sha, readiness_sha, parent_sha, plan_sha, now=None):
    """V3/parent/plan binding first. Old scope never becomes a V3 approval."""
    extra = {'parentPaidSetSha256', 'planSha256', 'priorUnresolvedReservationUsd'}
    require(type(approval) is dict and approval.get('scope') == SCOPE and extra <= set(approval)
            and approval['parentPaidSetSha256'] == parent_sha and approval['planSha256'] == plan_sha
            and approval['priorUnresolvedReservationUsd'] == '0.29', 'V3_NEW_APPROVAL_REQUIRED')
    copied = {k: v for k, v in approval.items() if k not in extra}
    copied['scope'] = B.ledger.SCOPE
    B.ledger.validate_approval(copied, manifest_sha, readiness_sha, now)
    require(Decimal(copied['unresolvedReservationsUsd']) >= Decimal('0.29'), 'PRIOR_RESERVATION_MUST_REMAIN')


def parent_digest(paid):
    return hashlib.sha256(json.dumps(paid, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _claim(directory, binding):
    """Exclusive process-safe permanent slot; even partial writes consume the slot. No cleanup/resume."""
    require(directory.resolve() == directory, 'REGISTRY_REDIRECT_FORBIDDEN')
    directory.mkdir(parents=True, exist_ok=True)
    try:
        B.ledger.durable(directory / 'successor.lock', dict(binding, scope=SCOPE, state='CONSUMED_NO_RESUME'))
    except OSError:
        raise P.PreparationError('SUCCESSOR_ALREADY_CONSUMED_OR_UNWRITABLE') from None


def _validated_claim(directory, approval, manifest_sha, readiness_sha, parent_sha, plan_sha, now=None):
    """Offline-testable gate composition. Only a future canonical activation may invoke this live."""
    validate_approval(approval, manifest_sha, readiness_sha, parent_sha, plan_sha, now)
    for value in (manifest_sha, readiness_sha, parent_sha, plan_sha):
        require(type(value) is str and len(value) == 64 and all(c in '0123456789abcdef' for c in value),
                'CLAIM_HASH_BINDING_REQUIRED')
    approval_sha = hashlib.sha256(json.dumps(approval, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    _claim(directory, dict(sourceManifestSha256=manifest_sha, readinessSha256=readiness_sha,
           parentPaidSetSha256=parent_sha, planSha256=plan_sha, approvalSha256=approval_sha,
           priorState='STOPPED', priorUnresolvedReservationUsd='0.29', actualBilling='UNKNOWN',
           canonicalRunPath=PAID))


def claim_successor(root, approval, manifest_sha, readiness_sha, now=None):
    require(root.resolve() == R.CANONICAL.resolve(), 'CANONICAL_CHECKOUT_REQUIRED')
    check(root)
    _, _, paid, _ = R.historical_inputs()
    validate_approval(approval, manifest_sha, readiness_sha, parent_digest(paid), P.sha(root / PLAN), now)
    require(manifest_sha == P.sha(root / BASE / 'prepared-v1.json'), 'V3_MANIFEST_BINDING')
    # This preparation is offline-only. A separate reviewed activation must replace this gate,
    # validate fresh read-only evidence, and connect the pinned paid Java transport before claim.
    require(False, 'LIVE_ACTIVATION_NOT_IMPLEMENTED_NO_CLAIM_NO_KEY_READ')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--prepare', action='store_true'); group.add_argument('--check', action='store_true')
    group.add_argument('--offline-bridge', type=Path); group.add_argument('--approved-entry', type=Path)
    group.add_argument('--live', action='store_true')
    parser.add_argument('--synthetic-a3-rejection', action='store_true')
    parser.add_argument('--synthetic-position', type=int, choices=(0, 1), default=1)
    args = parser.parse_args(argv)
    try:
        require(not args.live and args.approved_entry is None, 'LIVE_ACTIVATION_NOT_IMPLEMENTED_NO_CLAIM_NO_KEY_READ')
        require(not args.synthetic_a3_rejection or args.offline_bridge is not None, 'SYNTHETIC_SWITCH_OFFLINE_ONLY')
        if args.offline_bridge:
            offline_bridge(args.offline_bridge, args.synthetic_a3_rejection, args.synthetic_position); return 0
        if args.prepare:
            prepare()
        elif args.check:
            check()
        print(json.dumps(dict(status='DISABLED_LIVE_ACTIVATION_UNAVAILABLE', actualProviderCalls=0, newPaidClaims=0)))
        return 0
    except (P.PreparationError, OSError, ValueError, KeyError, TypeError):
        print('{"status":"V3_BLOCKED_DETAILS_WITHHELD","actualProviderCalls":0,"newPaidClaims":0}')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
