"""Default-inert V5 successor. One shared SDK body; explicit approvals precede private access."""
import argparse
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid
import external_research_diagnostic_v4 as V4
import external_transport_diagnostics as X
import followup_classifier_diagnostics as F
import followup_classifier_session as Offline

A, V, B, P = X.A, X.V, X.B, X.P
D = V.D
ROOT = Path(__file__).resolve().parents[1]
CANONICAL = Path('C:/Users/jaehyeon/recommend-backend')
ECLIPSE = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
SCOPE = 'EXTERNAL_RESEARCH_FOLLOWUP_V5'
READONLY = SCOPE + '_READONLY_V1'
BASE = 'target/external-research-followup-v5-preparation-20261202'
MANIFEST = 'prepared-v1.json'
REGISTRY = 'target/external-integration-paid-registry-v3'
PAID = 'target/external-research-followup-v5-approved-v1'
FRESH = 'target/external-research-followup-v5-readonly-v1'
OFFLINE = 'target/external-research-followup-v5-offline-v1'
PLAN = 'docs/AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_PLAN_2026-12-02.md'
FILES = ('scripts/external_research_followup_v5.py', 'scripts/test_external_research_followup_v5.py',
         'scripts/run_external_research_followup_v5.ps1',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchFollowupV5Check.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchFollowupV5Test.java',
         'docs/AI_EXTERNAL_RESEARCH_FOLLOWUP_V5_2026-12-02.md', PLAN)
PARENT_MAP = 'target/external-research-followup-v5-plan-20261202/parent-actual-sha256.json'
PARENT_MAP_SHA = 'ee60314ac5c44a084f8c060850ad60bfe5794d7f22de351f99786219c8d59de9'
POLICY_PATH = 'target/external-research-followup-v5-plan-20261202/user-billing-policy.json'
POLICY_SHA = '0ff4aa86e70580c1165c039bde106a9e18495e242abdd7834681544e601d5a6c'
POLICY = 'USE_LAST_CONFIRMED_NO_RECHECK'
FROZEN = {'working': '7927920026caf7e39c3c003bafa4889508b492eb8cebe295d7d8de8b4fee42c6',
          'eclipse': '4f85e0a563787a51785d7f8f3e248fc0199a83c8afa8e182a90e3fadc5341cf1'}
LIMITS = dict(openAiRequests=16, classifyRequests=11, webRequests=5, tmdbPreflightGets=4,
              tmdbProductGets=33, databaseBatches=2, accountHttpRequests=5, officialGets=4,
              sourceUrls=15, newRooms=4, messages=22, retries=0)
KINDS, PATHS, RECEIPTS = A.KINDS, A.PATHS, A.RECEIPTS
require, read, write, digest, now, stamp = B.require, A.read, A.write, A.digest, A.now, A.stamp
local, public_identity = A.local, A.public_identity
load_private, child_environment = A.load_private, A.child_environment


def fixed(root, rel):
    path = root / rel
    require(root.is_absolute() and root == root.resolve() and path == path.resolve()
            and path.is_relative_to(root), 'CANONICAL_PATH_NO_REDIRECT')
    return path


def canonical(root):
    require(root == CANONICAL and root == root.resolve(), 'V5_CANONICAL_ONLY')


def unclaimed(root):
    require(not fixed(root, REGISTRY).exists() and not fixed(root, PAID).exists(), 'V5_CONSUMED_NO_RESUME')


def billing_policy():
    path = fixed(CANONICAL, POLICY_PATH)
    require(P.sha(path) == POLICY_SHA, 'V5_BILLING_DIRECTIVE_CHANGED')
    value = read(path)
    require(value['policy'] == POLICY and value['lastConfirmedSpendUsd'] == '0.95'
            and value['retainedUnresolvedReservationsUsd'] == '0.85'
            and value['currentSpendVerified'] is False and value['newPaidExecutionApproved'] is False,
            'V5_HISTORICAL_BASIS_ONLY')
    return value


def parent_evidence():
    V4.parent_evidence()
    path = fixed(CANONICAL, PARENT_MAP)
    require(P.sha(path) == PARENT_MAP_SHA, 'V5_PARENT_MAP_CHANGED')
    pins = read(path); require(len(pins) == 77, 'V5_PARENT_COUNT')
    groups = {}
    for name, expected in pins.items():
        member = fixed(CANONICAL, Path(name).relative_to(CANONICAL))
        require(P.sha(member) == expected, 'V5_PARENT_DRIFT')
        groups.setdefault(member.relative_to(CANONICAL).parts[1], set()).add(member)
    require(len(groups) == 7, 'V5_PARENT_GROUP_COUNT')
    for name, members in groups.items():
        actual = {p for p in fixed(CANONICAL, 'target/' + name).rglob('*') if p.is_file()}
        require(actual == members, 'V5_PARENT_EXACT_SET')
    lock = read(CANONICAL / V4.REGISTRY / 'successor.lock')
    activation = read(CANONICAL / V4.PAID / 'activation-binding.json')
    run = read(CANONICAL / V4.PAID / 'run.lock')
    require(lock['scope'] == V4.SCOPE and lock['state'] == 'CONSUMED_NO_RESUME'
            and lock['launchId'] == activation['launchId']
            and lock['approvalSha256'] == activation['approvalSha256']
            and activation['owner'] == run['owner'], 'V5_PARENT_OWNER')
    head = '0' * 64; rows = []
    for index, line in enumerate((CANONICAL / V4.PAID / 'journal.jsonl').read_text(encoding='utf-8').splitlines()):
        row = B.decode(line)
        require(row['sequence'] == index and row['previousSha256'] == head, 'V5_PARENT_CHAIN')
        head = digest(row); rows.append(row)
    require(rows[-1]['stage'] == 'STOPPED_REVIEW_REQUIRED' and rows[-1]['scenario'] == 'A4'
            and rows[-1]['reason'] == 'CLASSIFICATION_MISMATCH' and rows[-1]['reservedUsd'] == '0.29', 'V5_PARENT_TERMINAL')
    old = read(CANONICAL / V.REGISTRY / 'successor.lock')
    return dict(files=pins, parentRegistries={
        'v1': dict(launchId=old['launchId'], sha256=P.sha(CANONICAL / V.REGISTRY / 'successor.lock')),
        'v2': dict(launchId=lock['launchId'], sha256=P.sha(CANONICAL / V4.REGISTRY / 'successor.lock'))},
        priorStates=['REMOTE_OUTCOME_UNKNOWN', 'STOPPED_REVIEW_REQUIRED'], priorUnresolvedReservationUsd='0.85')


def parent_digest(): return digest(parent_evidence())


def known_runs(root):
    allowed = {'external-integration-paid-registry-v1', 'external-integration-paid-registry-v2', Path(REGISTRY).name,
               'external-integration-authorized-v1', 'external-research-recheck-v3-approved-v1',
               'external-research-diagnostic-v4-approved-v1', Path(PAID).name}
    for pattern in ('external-integration-paid-registry-*', 'external-research-*-approved-*', 'external-integration-authorized-*'):
        require(all(p.name in allowed for p in (root / 'target').glob(pattern)), 'V5_UNREVIEWED_SUCCESSOR')


def snapshot(root=ROOT):
    frozen = V4.artifacts(); require(frozen == FROZEN, 'V5_FROZEN_PREPARATIONS_CHANGED')
    V4.check(root); billing_policy(); known_runs(CANONICAL)
    inherited = read(root / V4.BASE / V4.MANIFEST)
    sources = dict(inherited['sourceSha256'])
    sources.update({rel: P.sha(fixed(root, rel)) for rel in set(FILES) | set(Offline.INPUTS)})
    bytecode = dict(inherited['bytecodeSha256'])
    for prefix in ('ExternalResearchFollowupV5Check', 'ExternalResearchFollowupV5Test',
                   'FollowupClassifierSessionTest', 'FollowupClassifierContextTest'):
        found = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in found), 'V5_COMPILED_DRIVER_REQUIRED')
        bytecode.update({p.relative_to(root).as_posix(): P.sha(p) for p in found})
    return dict(scope=SCOPE, status='PREPARED_NOT_APPROVED', liveReady=False, paidExecutionApproved=False,
                scenarioOrder=list(V.ORDER), sourceSha256=sources, bytecodeSha256=bytecode,
                inheritedPreparationSha256=frozen, parentEvidence=parent_evidence(), billingPolicySha256=POLICY_SHA)


def prepare(root=ROOT):
    data = snapshot(root); path = fixed(root, BASE + '/' + MANIFEST)
    if path.exists(): require(read(path) == data, 'V5_DRIFT_NO_REPIN')
    else: write(path, data)
    return data


def check(root=ROOT):
    require(read(fixed(root, BASE + '/' + MANIFEST)) == snapshot(root), 'V5_INPUT_DRIFT_NO_REPIN')


def artifacts():
    result = {}
    for name, root in (('working', CANONICAL), ('eclipse', ECLIPSE)):
        check(root); result[name] = P.sha(root / BASE / MANIFEST)
    return result


class Lease(V.Lease):
    def __init__(self, folder, rows, clock=time.monotonic, synthetic=False):
        self.directory = Path(folder); self.scenarios = rows; self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        self.synthetic = synthetic
        try:
            self.directory.mkdir(parents=True, exist_ok=False)
            B.ledger.durable(self.directory / 'run.lock', dict(owner=self.owner, scope=SCOPE, syntheticOnly=synthetic, state='SYNTHETIC_NO_PAID_CLAIM' if synthetic else 'CLAIMED_NO_REQUESTS'))
            self.event('CLAIMED', {})
        except (OSError, ValueError):
            self.stopped = True; raise P.PreparationError('V5_RUN_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE, syntheticOnly=self.synthetic))


def seconds_left(clock, start, deadline):
    current = clock()
    if not all(type(n) in (int, float) and math.isfinite(n) for n in (start, deadline, current)):
        raise X.SafeFailure('DEADLINE')
    if not start <= current < deadline or deadline - start > 20: raise X.SafeFailure('DEADLINE')
    return deadline - current


class HttpTransport:
    """Identical HTTP core in both modes. Only fixed factory/auth and public transport differ."""
    def __init__(self, factory, key, public, clock=time.monotonic):
        require(type(key) is str and 0 < len(key) <= 4096 and not any(c in key for c in '\r\n'), 'PRIVATE_HEADER_REQUIRED')
        self.factory = factory; self._key = key; self.public = public; self.clock = clock

    def request(self, kind, path, body, timeout):
        require(kind in {'TMDB', 'OFFICIAL'}, 'SDK_REQUIRES_OBSERVED_BOUNDARY')
        return self.public.request(kind, path, body, timeout)

    def request_observed(self, kind, path, body, timeout, probe):
        require(kind == 'SDK' and path == '/v1/responses' and type(body) is bytes
                and 0 < len(body) <= 50000 and 0 < timeout <= 20, 'V5_HTTP_SCOPE')
        start = probe.start; deadline = start + timeout; connection = None
        def remaining(): return seconds_left(self.clock, start, deadline)
        def adjust():
            left = remaining(); connection.timeout = left
            if connection.sock: connection.sock.settimeout(left)
        try:
            probe.observe('CONNECT'); connection = self.factory('api.openai.com', timeout=remaining())
            adjust(); connection.connect()
            probe.observe('REQUEST'); adjust()
            connection.request('POST', '/v1/responses', body,
                               {'Accept': 'application/json', 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + self._key})
            probe.observe('HEADERS'); adjust(); response = connection.getresponse()
            status = response.status
            require(type(status) is int and 100 <= status <= 599, 'V5_HTTP_STATUS_BOUND')
            probe.observe('HEADERS', status)
            if status != 200: raise X.SafeFailure('HTTP_STATUS')
            if not response.getheader('Content-Type', '').lower().startswith('application/json'): raise X.SafeFailure('CONTENT_TYPE')
            probe.observe('BODY'); chunks = []; size = 0; cap = 4 * 1024 * 1024
            while True:
                adjust(); part = response.read1(min(8192, cap - size + 1))
                if not part: break
                size += len(part)
                if size > cap: raise X.SafeFailure('BODY_LIMIT')
                chunks.append(part)
            remaining(); probe.observe('BODY_COMPLETE'); return b''.join(chunks)
        finally:
            if connection is not None:
                try: connection.close()
                except Exception: pass


def tls_factory(host, timeout):
    require(host == 'api.openai.com', 'FIXED_TLS_HOST')
    # No caller-supplied context, proxy, redirect or retry. HTTPSConnection verifies by default.
    return http.client.HTTPSConnection(host, port=443, timeout=timeout)


class Session(V.Session):
    def __init__(self, lease, rows, transport, mode='OFFLINE', account_ids=None, advance=None, turn_clock=time.monotonic):
        require(mode in {'OFFLINE', 'APPROVED'} and (mode == 'OFFLINE') is lease.synthetic, 'V5_MODE_LEASE')
        self.lease = lease; self.scenarios = rows; self.transport = transport; self.mode = mode
        self.account_ids = account_ids or [1, 2]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = self.official = self.turn_tmdb = self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set(); self.latest = {}; self.attested = None
        self.lease.event('BOUND_V5_PROTOCOL', dict(scope=SCOPE, mode=mode))

    def allowance(self, reserve=0):
        self.active()
        try: left = seconds_left(self.turn_clock, self.turn_started, self.turn_started + 20)
        except X.SafeFailure: self.stop('DRIVER_DEADLINE')
        self.lease.require(left > reserve and 0 <= self.lease.clock() - self.lease.started < 900, 'DRIVER_DEADLINE')
        return left - reserve

    def control(self, path, data):
        if path == '/counts':
            with self.mutex:
                require(data == {} and not self.lease.stopped and self.lease.index == 11
                        and self.lease.current is None, 'FINAL_COUNTS_ONLY')
                return dict(self.lease.calls)
        result = super().control(path, data)
        if path == '/hello': result['scope'] = SCOPE
        return result

    def sdk(self, raw):
        with self.mutex:
            require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
            self.allowance(); s = self.lease.current
            request, kind = B.wire_request(raw, s, self.lease.output)
            require(datetime.now(B.timezone(B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            if self.mode == 'APPROVED': require(callable(getattr(self, 'dispatch_hook', None)), 'APPROVED_GUARD_REQUIRED')
            if hasattr(self, 'dispatch_hook'): self.dispatch_hook()
            reserve = 5 if kind == 'WEB' else 0
            self.allowance(reserve); permit = self.lease.reserve(kind); box = {}
            def send():
                # Recompute AFTER journal fsync; no new 20s budget for connection/thread/body.
                wait = self.allowance(reserve)
                body, decoded, usage = X.receive(self.transport, raw, wait, request, kind, self.lease, self.turn_clock)
                box.update(body=body, decoded=decoded); return usage
            self.lease.dispatch(permit, send)
            if kind == 'CLASSIFY':
                with self.lease.mutex:
                    require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
                    room = self.rooms[s['room']]
                    report = F.diagnose(box['decoded'], s, self.attested, self.account_ids[0], room, self.latest.get(room))
                    if report['decision'] == 'REJECTED':
                        self.lease.event('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2', report)
                        self.stop('CLASSIFICATION_MISMATCH')
            if self.advance: self.advance(11)
            return box['body']


    def public(self, *args):
        require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
        return super().public(*args)


def create_session(lease, transport, mode, accounts=None, **kwargs):
    return Session(lease, lease.scenarios, transport, mode, accounts, **kwargs)


class SyntheticConnection:
    """In-memory HTTP connection, preserving the SDK's exact request/response bytes."""
    def __init__(self, transport, fail_web):
        self.transport = transport; self.fail_web = fail_web; self.sock = None; self.status = 200; self.payload = b''
    def connect(self): pass
    def request(self, method, path, body, headers):
        require(method == 'POST' and path == '/v1/responses' and headers['Authorization'] == 'Bearer synthetic-v5-only', 'SYNTHETIC_HTTP_WIRE')
        self.failed = self.fail_web and self.transport.session.lease.current['id'] == 'A3' and 'tools' in B.decode(body)
        self.payload = self.transport.request('SDK', path, body, self.timeout)
    def getresponse(self): return self
    def getheader(self, name, default=''): return 'application/json'
    def read1(self, n):
        if self.failed: raise TimeoutError('synthetic private message withheld')
        part = self.payload[:n]; self.payload = self.payload[n:]; return part
    def close(self): pass


def synthetic_transport(fault='NONE'):
    require(fault in Offline.FAULTS, 'V5_SYNTHETIC_FAULT')
    synthetic = Offline._SyntheticSource(fault)
    transport = HttpTransport(lambda *args, **kwargs: SyntheticConnection(synthetic, False), 'synthetic-v5-only', synthetic)
    return transport, synthetic


def validate_readonly_document(root, approval):
    fields = {'scope', 'explicitReadOnly', 'sourceManifestSha256', 'planSha256', 'parentPaidSetSha256', 'billingPolicySha256',
              'executionArtifacts', 'approvedAt', 'expiresAt', 'maxTmdbGets', 'maxDatabaseBatches', 'maxAccountHttpRequests'}
    require(type(approval) is dict and set(approval) == fields and approval['scope'] == READONLY and approval['explicitReadOnly'] is True,
            'V5_NEW_READONLY_APPROVAL_REQUIRED')
    for key, count in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)):
        require(type(approval[key]) is int and approval[key] == count, 'READONLY_LIMITS')
    require(approval['sourceManifestSha256'] == P.sha(root / BASE / MANIFEST)
            and approval['executionArtifacts'] == artifacts() and approval['planSha256'] == P.sha(root / PLAN)
            and approval['parentPaidSetSha256'] == parent_digest() and approval['billingPolicySha256'] == POLICY_SHA, 'V5_READONLY_BINDING')
    start = stamp(approval['approvedAt']); end = datetime.fromisoformat(approval['expiresAt'])
    require(end.tzinfo is not None and start <= now() < end and 0 < (end - start).total_seconds() <= 1800, 'READONLY_APPROVAL_EXPIRED')


def validate_readonly(root, approval):
    canonical(root); unclaimed(root)
    require(not fixed(root, FRESH).exists(), 'V5_READONLY_CONSUMED_NO_RESUME')
    check(root); validate_readonly_document(root, approval)


def validate_facts(facts, current=None):
    require(type(facts) is dict and set(facts) == {'pricing','billing','sourceReview'}, 'V5_FACT_FIELDS')
    price, billing, sources = (facts[k] for k in ('pricing','billing','sourceReview'))
    expected = dict(model='gpt-6-luna', tier='Standard', regionalProcessing=False, extraPaidOptions=False,
                    shortInputPerMillion='0.10', shortOutputPerMillion='0.50', longInputPerMillion='0.20',
                    longOutputPerMillion='0.75', webSearchPerCall='0.01', contextWindow=1050000,
                    sourceUrl='https://developers.openai.com/api/docs/pricing')
    require(type(price) is dict and set(price) == set(expected) | {'observedAt'}
            and all(price[k] == v and type(price[k]) is type(v) for k,v in expected.items()), 'V5_FRESH_PRICING_REQUIRED')
    stamp(price['observedAt'], current)
    policy = billing_policy()
    expected_billing = dict(policy=POLICY, policySha256=POLICY_SHA, confirmedSpendUsd='0.95',
        unresolvedReservationsUsd='0.85', lastConfirmationReceivedAt=policy['lastConfirmationReceivedAt'],
        currentSpendVerified=False, additionalExternalUsage='UNVERIFIED', allPendingIncluded='UNVERIFIED')
    require(type(billing) is dict and billing == expected_billing
            and billing.get('currentSpendVerified') is False, 'V5_HISTORICAL_BILLING_POLICY_REQUIRED')
    require(type(sources) is dict and set(sources) == {'observedAt','allowedDomains','reviewReady','humanReview'}
            and sources['reviewReady'] is True and sources['humanReview'] == 'PENDING'
            and sources['allowedDomains'] == {k:sorted(v) for k,v in B.DOMAINS.items()}, 'V5_SOURCE_REVIEW_REQUIRED')
    stamp(sources['observedAt'], current)
    return billing


def prerequisites(root, approval_path, claimed=None):
    canonical(root)
    approval = read(approval_path)
    fields = {'scope','explicitPaidExecution','explicitSuccessorOfConsumedV1V2','sourceManifestSha256',
              'readinessSha256','approvedAt','expiresAt','overallLimitUsd','confirmedSpendUsd',
              'unresolvedReservationsUsd','newCapUsd','budgetBasis','checks','parentPaidSetSha256',
              'parentRegistries','priorStates','priorUnresolvedReservationUsd','planSha256',
              'executionArtifacts','operatorFactsSha256','accountIds','readinessDirectory','billingPolicySha256','limits'}
    require(type(approval) is dict and set(approval) == fields and approval['scope'] == SCOPE
            and approval['explicitPaidExecution'] is True and approval['explicitSuccessorOfConsumedV1V2'] is True,
            'V5_NEW_SUCCESSOR_APPROVAL_REQUIRED')
    if claimed is None: unclaimed(root)
    known_runs(root)
    pins = artifacts(); parent = parent_evidence()
    report, accounts = validate_readiness(root)
    facts_path = root / FRESH / 'operator-facts.json'; billing = validate_facts(read(facts_path))
    require(approval['sourceManifestSha256'] == pins['working'] and approval['executionArtifacts'] == pins
            and approval['readinessSha256'] == P.sha(root / FRESH / 'readiness.json')
            and approval['parentPaidSetSha256'] == digest(parent)
            and all(approval[k] == parent[k] for k in ('parentRegistries','priorStates','priorUnresolvedReservationUsd'))
            and approval['planSha256'] == P.sha(root / PLAN) and approval['operatorFactsSha256'] == P.sha(facts_path)
            and approval['accountIds'] == accounts and all(type(i) is int for i in approval['accountIds'])
            and approval['readinessDirectory'] == FRESH and approval['billingPolicySha256'] == POLICY_SHA,
            'V5_SUCCESSOR_BINDING')
    require(approval['limits'] == LIMITS and all(type(v) is int for v in approval['limits'].values()), 'V5_EXACT_LIMITS')
    start = stamp(approval['approvedAt']); end = datetime.fromisoformat(approval['expiresAt'])
    require(end.tzinfo is not None and start <= now() < end and 0 < (end-start).total_seconds() <= 1800, 'V5_APPROVAL_EXPIRED')
    require(approval['budgetBasis'] == 'USER_SELECTED_HISTORICAL_WITH_UNRESOLVED'
            and approval['overallLimitUsd'] == '5.00' and approval['newCapUsd'] == '1.50'
            and all(approval[k] == billing[k] for k in ('confirmedSpendUsd','unresolvedReservationsUsd'))
            and Decimal(billing['confirmedSpendUsd']) + Decimal(billing['unresolvedReservationsUsd']) + Decimal('1.50') <= Decimal('5'),
            'V5_BUDGET_BASIS_OR_CAP')
    checks = {'currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','sharedTransportMockVerified'}
    require(type(approval['checks']) is dict and set(approval['checks']) == checks
            and all(v == 'READY' for v in approval['checks'].values()), 'V5_CHECKS_REQUIRED')
    if claimed is not None:
        require(read(fixed(root, REGISTRY + '/successor.lock')) == claimed, 'V5_CLAIM_CHANGED')
        binding = read(fixed(root, PAID + '/activation-binding.json')); lock = read(root / PAID / 'run.lock')
        require(binding == dict(owner=lock['owner'], launchId=claimed['launchId'], accountIds=accounts, approvalSha256=digest(approval))
                and claimed['scope'] == SCOPE and claimed['state'] == 'CONSUMED_NO_RESUME'
                and claimed['canonicalRunPath'] == PAID and lock['scope'] == SCOPE and lock['syntheticOnly'] is False
                and claimed['approvalSha256'] == digest(approval), 'V5_CLAIM_OWNER_CHANGED')
    return approval, accounts


def _claim(directory, binding):
    # Internal primitive for isolated race/failure tests; operational caller supplies fixed canonical path.
    require(directory.is_absolute() and directory == directory.resolve(), 'REGISTRY_REDIRECT_FORBIDDEN')
    try:
        directory.mkdir(parents=True, exist_ok=False)
        B.ledger.durable(directory / 'successor.lock', binding)
    except OSError: raise P.PreparationError('V5_SUCCESSOR_CONSUMED_OR_UNWRITABLE') from None


def claim(root, approval_path):
    approval, accounts = prerequisites(root, approval_path)
    binding = dict(scope=SCOPE, state='CONSUMED_NO_RESUME', launchId=uuid.uuid4().hex,
                   approvalSha256=digest(approval), canonicalRunPath=PAID,
                   **{k:approval[k] for k in ('sourceManifestSha256','readinessSha256','operatorFactsSha256',
                       'executionArtifacts','parentPaidSetSha256','parentRegistries','priorStates',
                       'priorUnresolvedReservationUsd','planSha256','billingPolicySha256')})
    _claim(fixed(root, REGISTRY), binding)
    lease = Lease(fixed(root, PAID), V.scenarios(root))
    write(lease.directory / 'activation-binding.json', dict(owner=lease.owner, launchId=binding['launchId'], accountIds=accounts, approvalSha256=digest(approval)))
    return lease, binding, accounts


def launch(root, lease, accounts, approval_path, binding):
    server = worker = None
    try:
        values = load_private(root)
        transport = HttpTransport(tls_factory, values['OPENAI_API_KEY'], B.RemoteTransport('', values['APP_TMDB_READACCESSTOKEN']))
        session = create_session(lease, transport, 'APPROVED', accounts)
        session.hello_hook = session.dispatch_hook = lambda: prerequisites(root, approval_path, binding)
        server = B.server(session); session.port = server.server_port
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        with (lease.directory / 'driver.log').open('x', encoding='utf-8') as log:
            result = subprocess.run([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest=ExternalResearchFollowupV5Check',
                                     '-Dexternal.research.followup.v5.run=APPROVED_V1', 'test'], cwd=root,
                                    env=child_environment(session, values), stdout=log, stderr=subprocess.STDOUT, timeout=960)
        require(result.returncode == 0 and lease.index == 11 and not lease.stopped and lease.calls == {'CLASSIFY': 11, 'WEB': 5}
                and str(lease.reserved) == '1.37' and lease.current is None and lease.pending is None, 'V5_DRIVER_STOPPED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW', calls=lease.calls, reservedUsd=str(lease.reserved), actualBilling='UNKNOWN')
    except Exception:
        if not lease.stopped:
            lease.stopped = True; lease.event('DRIVER_STOPPED_REVIEW_REQUIRED', dict(reason='DETAILS_WITHHELD_NO_RESUME'))
        raise P.PreparationError('V5_STOPPED_NO_RESUME_DETAILS_WITHHELD') from None
    finally:
        if server: server.shutdown(); server.server_close()
        if worker: worker.join(timeout=5)


def approved_entry(root, approval_path):
    lease, binding, accounts = claim(root, approval_path)
    return launch(root, lease, accounts, approval_path, binding)


def offline_bridge(folder, fault='NONE'):
    base = ROOT / OFFLINE
    require(base == base.resolve() and folder == folder.resolve() and folder.parent == base and len(folder.name) == 32
            and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    binding = snapshot(ROOT)
    binding = dict(binding, mode='OFFLINE', syntheticOnly=True, fault=fault)
    if (ROOT / BASE / MANIFEST).exists(): check(ROOT)
    clock = [0.0]; lease = Lease(folder, V.scenarios(ROOT), lambda: clock[0], synthetic=True); write(folder / 'offline-binding.json', binding)
    transport, synthetic = synthetic_transport(fault)
    session = create_session(lease, transport, 'OFFLINE', advance=lambda n: clock.__setitem__(0, clock[0] + n)); synthetic.session = session
    session.hello_hook = session.dispatch_hook = lambda: require(dict(snapshot(ROOT), mode='OFFLINE', syntheticOnly=True, fault=fault) == binding, 'OFFLINE_INPUTS_CHANGED')
    server = B.server(session)
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__); group = parser.add_mutually_exclusive_group()
    group.add_argument('--prepare', action='store_true'); group.add_argument('--check', action='store_true'); group.add_argument('--live', action='store_true')
    group.add_argument('--approved-entry', type=Path); group.add_argument('--validate-approval', type=Path)
    group.add_argument('--collect-readonly', type=Path); group.add_argument('--validate-readonly', type=Path)
    group.add_argument('--account-phase', action='store_true'); group.add_argument('--offline-bridge', type=Path)
    parser.add_argument('--synthetic-fault', choices=Offline.FAULTS, default='NONE'); args = parser.parse_args(argv)
    try:
        require(not args.live, 'EXPLICIT_NEW_V5_APPROVAL_REQUIRED')
        require(args.synthetic_fault == 'NONE' or args.offline_bridge is not None, 'SYNTHETIC_OFFLINE_ONLY')
        if args.prepare: prepare()
        elif args.check: check()
        elif args.validate_approval: prerequisites(ROOT, args.validate_approval)
        elif args.validate_readonly: validate_readonly(ROOT, read(args.validate_readonly))
        elif args.account_phase: account_phase(ROOT)
        elif args.approved_entry: print(json.dumps(approved_entry(ROOT, args.approved_entry))); return 0
        elif args.collect_readonly: print(json.dumps(collect(ROOT, args.collect_readonly))); return 0
        elif args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_fault); return 0
        print(json.dumps(dict(status='V5_DISABLED_OR_PREPARED_NOT_APPROVED', actualProviderCalls=0, newPaidClaims=0))); return 0
    except (P.PreparationError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print('{"status":"V5_BLOCKED_OR_STOPPED_NO_RETRY_DETAILS_WITHHELD"}'); return 2


def collect(root, approval_path, process=subprocess.run):
    """Explicit one-shot read-only collection. Never invokes OpenAI or creates paid rooms."""
    approval = read(approval_path); validate_readonly(root, approval)
    folder = root / FRESH
    require(folder.resolve() == folder, 'READONLY_REDIRECT_FORBIDDEN')
    folder.mkdir(parents=True, exist_ok=False)
    B.ledger.durable(folder / 'run.lock', dict(scope=READONLY, approvalSha256=digest(approval), startedAt=now().isoformat()))
    try:
        write(folder / 'read-only-authorization.json', approval)
        # No private configuration is accessed before all public gates and the one-shot claim.
        private = load_private(root, readonly=True)
        database = D.preflight.LocalCatalog()
        write(folder / 'local-initial/attempt.lock', dict(batch=1, reservedAt=now().isoformat()))
        first = local(database.run(D.preflight.SQL)); write(folder / 'local-initial/report.json', first)
        token = private['APP_TMDB_READACCESSTOKEN']
        require(bool(token.strip()), 'PRIVATE_TMDB_CONFIGURATION_REQUIRED')
        transport = B.RemoteTransport('', token); identities = []
        for sequence, (kind, path) in enumerate(zip(KINDS, PATHS), 1):
            stamp(approval['approvedAt']); require(now() < datetime.fromisoformat(approval['expiresAt']), 'READONLY_APPROVAL_EXPIRED')
            write(folder / f'tmdb/attempt-{sequence}.lock', dict(sequence=sequence, kind=kind, reservedAt=now().isoformat()))
            raw = transport.request('TMDB', path, None, 4)
            if sequence == 1:
                candidates = B.decode(raw).get('results', [])[:2]
                require(any(v.get('media_type') == 'tv' and type(v.get('id')) is int and v['id'] == 261145
                            and v.get('adult') is False for v in candidates), 'FIXED_TV_SEARCH_CHANGED')
            else:
                media, tid = kind.split(':'); identities.append(public_identity(raw, media, int(tid)))
        write(folder / 'tmdb/report.json', dict(status='V5_PUBLIC_IDENTITIES_OBSERVED', identities=identities,
                                              tmdbGets=4, finishedAt=now().isoformat()))
        write(folder / 'local-final/attempt.lock', dict(batch=2, reservedAt=now().isoformat()))
        last = local(database.run(D.preflight.SQL)); write(folder / 'local-final/report.json', last)
        require(D.preflight.facts(first) == D.preflight.facts(last), 'PUBLIC_FACTS_CHANGED')
        with (folder / 'account-check.log').open('x', encoding='utf-8') as log:
            result = process([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest=ExternalResearchFollowupV5Check',
                              '-Dexternal.research.followup.v5.run=READ_ONLY_V1', 'test'], cwd=root,
                             env=child_environment(None, private), stdout=log, stderr=subprocess.STDOUT, timeout=120)
        require(result.returncode == 0, 'READONLY_ACCOUNT_CHECK_FAILED')
        paths = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
        report = dict(scope=READONLY, status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED', observedAt=now().isoformat(),
                      sourceManifestSha256=P.sha(root / BASE / MANIFEST), readOnlyApproval=approval,
                      evidenceSha256={r: P.sha(folder / r) for r in paths},
                      receiptSha256={r: P.sha(folder/r) for r in RECEIPTS}, tmdbGets=4, databaseBatches=2,
                      openAiCalls=0, serviceDatabaseWrites=0, paidExecutionApproved=False)
        write(folder / 'readiness.json', report)
        validate_readiness(root)
        return dict(status=report['status'], tmdbGets=4, databaseBatches=2, openAiCalls=0)
    except Exception:
        write(folder / 'stopped.json', dict(status='STOPPED_NO_RETRY', actualBilling='UNKNOWN', openAiCalls=0))
        raise P.PreparationError('READONLY_STOPPED_NO_RETRY_DETAILS_WITHHELD') from None


def validate_readiness(root, current=None):
    folder = root / FRESH; report = read(folder / 'readiness.json'); current = current or now()
    require(folder.resolve() == folder, 'READINESS_REDIRECT_FORBIDDEN')
    require(all(type(report[k]) is int for k in ('tmdbGets','databaseBatches','openAiCalls','serviceDatabaseWrites')), 'READINESS_COUNTER_TYPES')
    require(report['scope'] == READONLY and report['status'] == 'READ_ONLY_READY_PAID_APPROVAL_REQUIRED'
            and report['sourceManifestSha256'] == P.sha(root / BASE / MANIFEST)
            and report['tmdbGets'] == 4 and report['databaseBatches'] == 2 and report['openAiCalls'] == report['serviceDatabaseWrites'] == 0
            and report['paidExecutionApproved'] is False, 'READINESS_SCOPE_OR_COUNTS')
    stamp(report['observedAt'], current)
    paths = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
    require(set(report['evidenceSha256']) == set(paths), 'READINESS_EVIDENCE_SET')
    for rel, h in report['evidenceSha256'].items(): require(P.sha(folder / rel) == h, 'READINESS_EVIDENCE_CHANGED')
    require(set(report['receiptSha256']) == set(RECEIPTS), 'READINESS_RECEIPT_SET')
    for rel, h in report['receiptSha256'].items(): require(P.sha(folder/rel) == h, 'READINESS_RECEIPT_CHANGED')
    auth = report['readOnlyApproval']
    require(read(folder/'read-only-authorization.json') == auth, 'READONLY_AUTHORIZATION_CHANGED')
    validate_readonly_document(root, auth)
    require(auth['scope'] == READONLY and auth['explicitReadOnly'] is True
            and auth['sourceManifestSha256'] == report['sourceManifestSha256']
            and auth['planSha256'] == P.sha(root / PLAN)
            and auth['parentPaidSetSha256'] == parent_digest(), 'READONLY_PARENT_BINDING')
    claim = read(folder / 'run.lock')
    require(claim['scope'] == READONLY and claim['approvalSha256'] == digest(auth), 'READONLY_CLAIM_BINDING')
    first, tmdb, last, account = [read(folder / r) for r in paths]
    for data in (first, last):
        require(all(v == 'READY' for v in D.preflight.local_checks(data).values()), 'READINESS_LOCAL_INVALID')
        require(not any(r['media'] == 'TV' and r['title'] == '대도시의 사랑법' and r['releaseDate'].startswith('2024-')
                        for r in data['catalog']), 'CATALOG_SAME_NAME_TV_CHANGED')
        stamp(data['observedAt'], current)
    require(D.preflight.facts(first) == D.preflight.facts(last), 'READINESS_FACTS_CHANGED')
    require(tmdb['status'] == 'V5_PUBLIC_IDENTITIES_OBSERVED' and tmdb['tmdbGets'] == 4
            and [(r['media'], r['tmdbId']) for r in tmdb['identities']] == [('TV',261145),('MOVIE',1154154),('TV',236956)], 'READINESS_TMDB_SCOPE')
    for row in tmdb['identities']:
        tid = row['tmdbId']; tv = row['media'] == 'TV'
        require(set(row) == {'media','tmdbId','title','releaseDate','sourceUrl','fetchedAt'}, 'READINESS_IDENTITY_FIELDS')
        require(type(tid) is int and row['title'] == ('어메이징 디지털 서커스' if tid == 261145 else '대도시의 사랑법')
                and row['sourceUrl'] == 'https://www.themoviedb.org/' + ('tv/' if tv else 'movie/') + str(tid)
                and (row['releaseDate'] == '2023-10-13' if tid == 261145 else row['releaseDate'] == '2024-10-01' if tid == 1154154 else row['releaseDate'].startswith('2024-')),
                'READINESS_TMDB_IDENTITY')
        datetime.strptime(row['releaseDate'], '%Y-%m-%d')
        stamp(row['fetchedAt'], current)
    times = []
    for i, kind in enumerate(KINDS, 1):
        row = read(folder / f'tmdb/attempt-{i}.lock')
        require(type(row['sequence']) is int and row['sequence'] == i and row['kind'] == kind, 'READINESS_ATTEMPT_SCOPE')
        times.append(stamp(row['reservedAt'], current))
    require(len(list((folder/'tmdb').glob('attempt-*.lock'))) == 4, 'READINESS_ATTEMPT_COUNT')
    require(stamp(first['observedAt'], current) <= times[0] and times == sorted(times)
            and times[-1] <= stamp(tmdb['finishedAt'], current) <= stamp(last['observedAt'], current)
            <= stamp(account['observedAt'], current) <= stamp(report['observedAt'], current), 'READINESS_EVENT_ORDER')
    for i, name in enumerate(('local-initial', 'local-final'), 1):
        receipt = read(folder / name / 'attempt.lock')
        require(type(receipt['batch']) is int and receipt['batch'] == i, 'READINESS_DATABASE_RECEIPT')
        stamp(receipt['reservedAt'], current)
    require(len(list(folder.glob('local-*/attempt.lock'))) == 2, 'READINESS_DATABASE_COUNT')
    require(len(list(folder.glob('account-attempt-*.lock'))) == 5, 'ACCOUNT_ATTEMPT_COUNT')
    for i, (method, path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
        receipt = read(folder/f'account-attempt-{i}.lock')
        require(receipt == dict(sequence=i,method=method,path=path), 'ACCOUNT_ATTEMPT_SCOPE')
    require(account['status'] == 'ACCOUNT_AUTH_READINESS_PASS' and account['accountIds'] == [16,17]
            and all(type(i) is int for i in account['accountIds']) and account['loginStatuses'] == [200,200]
            and account['authenticatedMissingRoomStatuses'] == [404,404] and account['unauthenticatedStatus'] == 401
            and account['httpRequests'] == 5 and account['openAiCalls'] == account['tmdbCalls'] == account['applicationWriteEndpointsCalled'] == 0,
            'ACCOUNT_READINESS_INVALID')
    require(account['jwtSignatureVerified'] is True, 'ACCOUNT_JWT_SIGNATURE_REQUIRED')
    require(not (folder/'stopped.json').exists(), 'READONLY_PREVIOUSLY_STOPPED')
    return report, account['accountIds']


def account_phase(root=ROOT):
    canonical(root); unclaimed(root); check(root)
    folder = root / FRESH
    approval = read(folder/'read-only-authorization.json')
    validate_readonly_document(root, approval)
    require(read(folder/'run.lock')['approvalSha256'] == digest(approval)
            and not (folder/'stopped.json').exists() and not (folder/'account-report.json').exists(), 'READONLY_ACCOUNT_PHASE_BLOCKED')
    first = read(folder/'local-initial/report.json'); last = read(folder/'local-final/report.json')
    remote = read(folder/'tmdb/report.json')
    require(all(v == 'READY' for row in (first,last) for v in D.preflight.local_checks(row).values())
            and D.preflight.facts(first) == D.preflight.facts(last) and remote['tmdbGets'] == 4, 'READONLY_ACCOUNT_PREREQUISITES')
    for value in (first['observedAt'],last['observedAt'],remote['finishedAt']): stamp(value)


if __name__ == '__main__': raise SystemExit(main())
