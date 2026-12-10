"""Default-inert V4 diagnostic runner and single successor. Synthetic tests never claim live paths."""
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
import external_transport_diagnostics as X

A, V, B, P = X.A, X.V, X.B, X.P
D = V.D
ROOT = Path(__file__).resolve().parents[1]
CANONICAL = Path('C:/Users/jaehyeon/recommend-backend')
ECLIPSE = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
SCOPE = 'EXTERNAL_RESEARCH_DIAGNOSTIC_V4'
READONLY = SCOPE + '_READONLY_V1'
BASE = 'target/external-research-diagnostic-v4-preparation-20261202'
MANIFEST = 'prepared-v2.json'
REGISTRY = 'target/external-integration-paid-registry-v2'
PAID = 'target/external-research-diagnostic-v4-approved-v1'
FRESH = 'target/external-research-diagnostic-v4-readonly-v1'
OFFLINE = 'target/external-research-diagnostic-v4-offline-v1'
PLAN = 'docs/AI_EXTERNAL_RESEARCH_DIAGNOSTIC_PLAN_2026-12-02.md'
FILES = ('scripts/external_research_diagnostic_v4.py', 'scripts/test_external_research_diagnostic_v4.py',
         'scripts/run_external_research_diagnostic_v4.ps1',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchDiagnosticV4Check.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchDiagnosticV4Test.java',
         'docs/AI_EXTERNAL_RESEARCH_DIAGNOSTIC_V4_2026-12-02.md', PLAN)
ANCHORS = ('ee127b6221a3b08307fe51d469fc6114de0ff8db213e5d9793301c9e3d4e27f1',
           'd7303601f99cde57fcb59725c39fd532bd8ece0a35c606ec3d9c6e755c8ada54')
TRIAL_ANCHORS = ('d9002247374996e9cda196305a127b662d838eba7bf947468749c3086347e4a1',
                 '98fc289ec2dfcd4e870dcd2fddcfdd3de3381899c494edb8637fafea952e91b7')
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
    require(root == CANONICAL and root == root.resolve(), 'V4_CANONICAL_ONLY')


def unclaimed(root):
    require(not fixed(root, REGISTRY).exists() and not fixed(root, PAID).exists(), 'V4_CONSUMED_NO_RESUME')


def parent_evidence():
    pins = None
    for root, anchor in zip((CANONICAL, ECLIPSE), ANCHORS):
        require(P.sha(fixed(root, X.BASE + '/prepared-v1.json')) == anchor, 'FROZEN_PARENT_MANIFEST_CHANGED')
        data = read(root / X.BASE / 'prepared-v1.json')
        require(pins is None or pins == data['historicalEvidenceSha256'], 'PARENT_CHECKOUT_BINDING')
        pins = data['historicalEvidenceSha256']
    for path, expected in pins.items():
        require(P.sha(fixed(CANONICAL, Path(path).relative_to(CANONICAL))) == expected, 'PARENT_PAID_EVIDENCE_CHANGED')
    for rel, count in (('target/external-integration-authorized-v1', 13), (V.PAID, 9), (V.REGISTRY, 1), (A.FRESH, 20)):
        folder = fixed(CANONICAL, rel)
        actual = {p.as_posix() for p in folder.rglob('*') if p.is_file()}
        expected = {p for p in pins if Path(p).is_relative_to(folder)}
        require(actual == expected and len(actual) == count, 'PARENT_FILE_SET_CHANGED')
    lock = read(CANONICAL / V.REGISTRY / 'successor.lock')
    binding = read(CANONICAL / V.PAID / 'activation-binding.json')
    require(lock['scope'] == V.SCOPE and lock['state'] == 'CONSUMED_NO_RESUME'
            and lock['launchId'] == binding['launchId'] and lock['approvalSha256'] == binding['approvalSha256']
            and binding['owner'] == read(CANONICAL / V.PAID / 'run.lock')['owner'], 'PARENT_OWNER_OR_STATE')
    head = '0' * 64; rows = []
    for index, line in enumerate((CANONICAL / V.PAID / 'journal.jsonl').read_text(encoding='utf-8').splitlines()):
        row = B.decode(line)
        require(row['sequence'] == index and row['previousSha256'] == head, 'PARENT_JOURNAL_CHAIN')
        head = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        rows.append(row)
    require(rows and rows[-1]['stage'] == 'REMOTE_OUTCOME_UNKNOWN' and rows[-1]['scenario'] == 'A3'
            and rows[-1]['reservedUsd'] == '0.27', 'PARENT_STOP_REQUIRED')
    return dict(files=pins, parentRegistrySha256=P.sha(CANONICAL / V.REGISTRY / 'successor.lock'),
                parentLaunchId=lock['launchId'], priorState='REMOTE_OUTCOME_UNKNOWN', priorUnresolvedReservationUsd='0.56')


def parent_digest(): return digest(parent_evidence())


def trial_preparations():
    pins = {}
    for label, root, expected in zip(('working', 'eclipse'), (CANONICAL, ECLIPSE), TRIAL_ANCHORS):
        path = fixed(root, BASE + '/prepared-v1.json')
        require(P.sha(path) == expected and read(path)['paidExecutionApproved'] is False, 'V4_UNAPPROVED_TRIAL_CHANGED')
        pins[label] = expected
    require(len(pins) == 2, 'V4_TRIAL_ANCHORS_REQUIRED')
    return pins


def history_kind(rel):
    local = {V.R.BASE + '/' + V.R.MANIFEST, V.BASE + '/prepared-v1.json',
             A.BASE + '/prepared-v1.json', X.BASE + '/prepared-v1.json'}
    return 'CHECKOUT' if rel in local else 'CANONICAL'


def history_root(root, rel): return root if history_kind(rel) == 'CHECKOUT' else CANONICAL


def snapshot(root=ROOT):
    X.check(root)
    inherited = read(root / A.BASE / 'prepared-v1.json'); diagnostic = read(root / X.BASE / 'prepared-v1.json')
    sources = dict(inherited['sourceSha256']); sources.update(diagnostic['sourceSha256'])
    sources.update({rel: P.sha(root / rel) for rel in FILES})
    bytecode = dict(inherited['bytecodeSha256']); bytecode.update(diagnostic['bytecodeSha256'])
    for prefix in ('ExternalResearchDiagnosticV4Check', 'ExternalResearchDiagnosticV4Test'):
        classes = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in classes), 'V4_COMPILED_TEST_REQUIRED')
        bytecode.update({p.relative_to(root).as_posix(): P.sha(p) for p in classes})
    history = dict(inherited['historicalManifestSha256'])
    for base in (A.BASE, X.BASE): history[base + '/prepared-v1.json'] = P.sha(root / base / 'prepared-v1.json')
    return dict(scope=SCOPE, status='PREPARED_NOT_APPROVED', liveReady=False, paidExecutionApproved=False,
                scenarioOrder=list(V.ORDER), sourceSha256=sources, bytecodeSha256=bytecode,
                historicalManifestSha256=history,
                historicalManifestRoots={rel: history_kind(rel) for rel in history},
                unapprovedTrialPreparationSha256=trial_preparations(), preparationRevision=2, parentEvidence=parent_evidence())


def prepare(root=ROOT):
    data = snapshot(root); path = fixed(root, BASE + '/' + MANIFEST)
    if path.exists(): require(read(path) == data, 'V4_DRIFT_NO_REPIN')
    else: write(path, data)
    return data


def check(root=ROOT):
    # Flattened pins avoid recursively rehashing the same frozen ancestors within the 20s turn.
    data = read(fixed(root, BASE + '/' + MANIFEST))
    require(data['scope'] == SCOPE and data['scenarioOrder'] == list(V.ORDER)
            and data['liveReady'] is data['paidExecutionApproved'] is False, 'V4_MANIFEST_SCOPE')
    require(data['preparationRevision'] == 2 and data['unapprovedTrialPreparationSha256'] == trial_preparations(), 'V4_PREPARATION_REVISION')
    diagnostic = read(root / X.BASE / 'prepared-v1.json')
    anchor = ANCHORS[0] if root == CANONICAL else ANCHORS[1] if root == ECLIPSE else None
    require(anchor is not None and P.sha(root / X.BASE / 'prepared-v1.json') == anchor
            and P.sha(root / A.BASE / 'prepared-v1.json') == diagnostic['activationManifestSha256'], 'V4_PARENT_ANCHOR')
    inherited = read(root / A.BASE / 'prepared-v1.json')
    frozen_sources = dict(inherited['sourceSha256']); frozen_sources.update(diagnostic['sourceSha256'])
    frozen_classes = dict(inherited['bytecodeSha256']); frozen_classes.update(diagnostic['bytecodeSha256'])
    history = dict(inherited['historicalManifestSha256'])
    for base in (A.BASE, X.BASE): history[base + '/prepared-v1.json'] = P.sha(root / base / 'prepared-v1.json')
    classes = set()
    for prefix in ('ExternalResearchDiagnosticV4Check', 'ExternalResearchDiagnosticV4Test'):
        found = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in found), 'V4_COMPILED_TEST_REQUIRED')
        classes.update(p.relative_to(root).as_posix() for p in found)
    require(set(data['sourceSha256']) == set(frozen_sources) | set(FILES)
            and set(data['bytecodeSha256']) == set(frozen_classes) | classes
            and data['historicalManifestSha256'] == history
            and all(data['sourceSha256'][k] == v for k, v in frozen_sources.items())
            and all(data['bytecodeSha256'][k] == v for k, v in frozen_classes.items()), 'V4_EXACT_PIN_SET_REQUIRED')
    require(data['historicalManifestRoots'] == {rel: history_kind(rel) for rel in history}, 'V4_EXPLICIT_HISTORY_ROOTS')
    for key in ('sourceSha256', 'bytecodeSha256', 'historicalManifestSha256'):
        for rel, expected in data[key].items():
            owner = history_root(root, rel) if key == 'historicalManifestSha256' else root
            require(P.sha(fixed(owner, rel)) == expected, 'V4_INPUT_DRIFT')
    require(data['parentEvidence'] == parent_evidence(), 'V4_PARENT_DRIFT')


def artifacts():
    result = {}
    for name, root in (('working', CANONICAL), ('eclipse', ECLIPSE)):
        check(root); result[name] = P.sha(root / BASE / MANIFEST)
    return result


class Lease(V.Lease):
    def __init__(self, folder, rows, clock=time.monotonic):
        self.directory = Path(folder); self.scenarios = rows; self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        self.directory.mkdir(parents=True, exist_ok=True)
        try:
            B.ledger.durable(self.directory / 'run.lock', dict(owner=self.owner, scope=SCOPE, state='CLAIMED_NO_REQUESTS'))
            self.event('CLAIMED', {})
        except (OSError, ValueError):
            self.stopped = True; raise P.PreparationError('V4_RUN_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE))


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
                and 0 < len(body) <= 50000 and 0 < timeout <= 20, 'V4_HTTP_SCOPE')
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
            require(type(status) is int and 100 <= status <= 599, 'V4_HTTP_STATUS_BOUND')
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
        require(mode in {'OFFLINE', 'APPROVED'}, 'V4_MODE')
        self.lease = lease; self.scenarios = rows; self.transport = transport; self.mode = mode
        self.account_ids = account_ids or [1, 2]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = self.official = self.turn_tmdb = self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set(); self.latest = {}; self.attested = None
        self.lease.event('BOUND_V4_PROTOCOL', dict(scope=SCOPE, mode=mode))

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
                room = self.rooms[s['room']]
                try: V.classifier(box['decoded'], s, self.attested, self.account_ids[0], room, self.latest.get(room))
                except V.ContractError as error:
                    self.lease.event('CLASSIFIER_CONTRACT_DIAGNOSTIC', error.report); self.stop('CLASSIFICATION_MISMATCH')
            if self.advance: self.advance(11)
            return box['body']


def create_session(lease, transport, mode, accounts=None, **kwargs):
    return Session(lease, lease.scenarios, transport, mode, accounts, **kwargs)


class SyntheticConnection:
    """In-memory HTTP connection, preserving the SDK's exact request/response bytes."""
    def __init__(self, transport, fail_web):
        self.transport = transport; self.fail_web = fail_web; self.sock = None; self.status = 200; self.payload = b''
    def connect(self): pass
    def request(self, method, path, body, headers):
        require(method == 'POST' and path == '/v1/responses' and headers['Authorization'] == 'Bearer synthetic-v4-only', 'SYNTHETIC_HTTP_WIRE')
        self.failed = self.fail_web and self.transport.session.lease.current['id'] == 'A3' and 'tools' in B.decode(body)
        self.payload = self.transport.request('SDK', path, body, self.timeout)
    def getresponse(self): return self
    def getheader(self, name, default=''): return 'application/json'
    def read1(self, n):
        if self.failed: raise TimeoutError('synthetic private message withheld')
        part = self.payload[:n]; self.payload = self.payload[n:]; return part
    def close(self): pass


def synthetic_transport(fail_web=False):
    public = V.SyntheticTransport()
    transport = HttpTransport(lambda host, timeout: SyntheticConnection(public, fail_web), 'synthetic-v4-only', public)
    return transport, public


def validate_readonly_document(root, approval):
    fields = {'scope', 'explicitReadOnly', 'sourceManifestSha256', 'planSha256', 'parentPaidSetSha256',
              'executionArtifacts', 'approvedAt', 'expiresAt', 'maxTmdbGets', 'maxDatabaseBatches', 'maxAccountHttpRequests'}
    require(type(approval) is dict and set(approval) == fields and approval['scope'] == READONLY and approval['explicitReadOnly'] is True,
            'V4_NEW_READONLY_APPROVAL_REQUIRED')
    for key, count in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)):
        require(type(approval[key]) is int and approval[key] == count, 'READONLY_LIMITS')
    require(approval['sourceManifestSha256'] == P.sha(root / BASE / MANIFEST)
            and approval['executionArtifacts'] == artifacts() and approval['planSha256'] == P.sha(root / PLAN)
            and approval['parentPaidSetSha256'] == parent_digest(), 'V4_READONLY_BINDING')
    start = stamp(approval['approvedAt']); end = datetime.fromisoformat(approval['expiresAt'])
    require(end.tzinfo is not None and start <= now() < end and 0 < (end - start).total_seconds() <= 1800, 'READONLY_APPROVAL_EXPIRED')


def validate_readonly(root, approval):
    canonical(root); unclaimed(root)
    require(not fixed(root, FRESH).exists(), 'V4_READONLY_CONSUMED_NO_RESUME')
    check(root); validate_readonly_document(root, approval)


def validate_facts(facts):
    billing = A.validate_facts(facts)
    import re
    require(all(type(billing[k]) is str and re.fullmatch(r'\d+(?:\.\d{1,9})?', billing[k])
                for k in ('confirmedSpendUsd', 'unresolvedReservationsUsd')), 'V4_BILLING_AMOUNT_REQUIRED')
    require(Decimal(billing['confirmedSpendUsd']) >= Decimal('0.95')
            and Decimal(billing['unresolvedReservationsUsd']) >= Decimal('0.56'), 'V4_UNSETTLED_RESERVATIONS_REQUIRED')
    return billing


def prerequisites(root, approval_path, claimed=None):
    canonical(root)
    approval = read(approval_path)
    require(type(approval) is dict and approval.get('scope') == SCOPE and approval.get('explicitPaidExecution') is True
            and approval.get('explicitSuccessorOfConsumedV1') is True, 'V4_NEW_SUCCESSOR_APPROVAL_REQUIRED')
    if claimed is None: unclaimed(root)
    pins = artifacts(); parent = parent_evidence()
    report, accounts = validate_readiness(root)
    facts_path = root / FRESH / 'operator-facts.json'; billing = validate_facts(read(facts_path))
    extra = {'explicitSuccessorOfConsumedV1', 'parentPaidSetSha256', 'parentRegistrySha256', 'parentLaunchId',
             'priorState', 'priorUnresolvedReservationUsd', 'planSha256', 'executionArtifacts', 'operatorFactsSha256', 'accountIds', 'readinessDirectory'}
    require(extra <= set(approval) and approval['scope'] == SCOPE and approval['explicitSuccessorOfConsumedV1'] is True
            and approval['parentPaidSetSha256'] == digest(parent) and approval['executionArtifacts'] == pins
            and all(approval[key] == parent[key] for key in ('parentRegistrySha256', 'parentLaunchId', 'priorState', 'priorUnresolvedReservationUsd'))
            and approval['planSha256'] == P.sha(root / PLAN) and approval['operatorFactsSha256'] == P.sha(facts_path)
            and approval['accountIds'] == accounts and all(type(i) is int for i in approval['accountIds'])
            and approval['readinessDirectory'] == FRESH, 'V4_NEW_SUCCESSOR_APPROVAL_REQUIRED')
    normalized = {k: v for k, v in approval.items() if k not in extra}; normalized['scope'] = B.ledger.SCOPE
    B.ledger.validate_approval(normalized, pins['working'], P.sha(root / FRESH / 'readiness.json'))
    require(all(approval[k] == billing[k] for k in ('confirmedSpendUsd', 'unresolvedReservationsUsd')), 'BILLING_APPROVAL_MISMATCH')
    if claimed is not None:
        require(read(fixed(root, REGISTRY + '/successor.lock')) == claimed, 'CLAIM_CHANGED')
        binding = read(fixed(root, PAID + '/activation-binding.json')); lock = read(root / PAID / 'run.lock')
        require(binding == dict(owner=lock['owner'], launchId=claimed['launchId'], accountIds=accounts, approvalSha256=digest(approval))
                and claimed['approvalSha256'] == digest(approval), 'V4_CLAIM_OWNER_CHANGED')
    return approval, accounts


def _claim(directory, binding):
    # Internal primitive for isolated race/failure tests; operational caller supplies fixed canonical path.
    require(directory.is_absolute() and directory == directory.resolve(), 'REGISTRY_REDIRECT_FORBIDDEN')
    try:
        directory.mkdir(parents=True, exist_ok=False)
        B.ledger.durable(directory / 'successor.lock', binding)
    except OSError: raise P.PreparationError('V4_SUCCESSOR_CONSUMED_OR_UNWRITABLE') from None


def claim(root, approval_path):
    approval, accounts = prerequisites(root, approval_path)
    binding = dict(scope=SCOPE, state='CONSUMED_NO_RESUME', launchId=uuid.uuid4().hex,
                   approvalSha256=digest(approval), sourceManifestSha256=approval['sourceManifestSha256'],
                   readinessSha256=approval['readinessSha256'], operatorFactsSha256=approval['operatorFactsSha256'],
                   executionArtifacts=approval['executionArtifacts'], parentPaidSetSha256=approval['parentPaidSetSha256'],
                   parentRegistrySha256=approval['parentRegistrySha256'], parentLaunchId=approval['parentLaunchId'],
                   priorState=approval['priorState'], priorUnresolvedReservationUsd='0.56', planSha256=approval['planSha256'], canonicalRunPath=PAID)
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
            result = subprocess.run([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest=ExternalResearchDiagnosticV4Check',
                                     '-Dexternal.research.diagnostic.v4.run=APPROVED_V1', 'test'], cwd=root,
                                    env=child_environment(session, values), stdout=log, stderr=subprocess.STDOUT, timeout=960)
        require(result.returncode == 0 and lease.index == 11 and not lease.stopped and lease.calls == {'CLASSIFY': 11, 'WEB': 5}
                and str(lease.reserved) == '1.37' and lease.current is None and lease.pending is None, 'V4_DRIVER_STOPPED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW', calls=lease.calls, reservedUsd=str(lease.reserved), actualBilling='UNKNOWN')
    except Exception:
        if not lease.stopped:
            lease.stopped = True; lease.event('DRIVER_STOPPED_REVIEW_REQUIRED', dict(reason='DETAILS_WITHHELD_NO_RESUME'))
        raise P.PreparationError('V4_STOPPED_NO_RESUME_DETAILS_WITHHELD') from None
    finally:
        if server: server.shutdown(); server.server_close()
        if worker: worker.join(timeout=5)


def approved_entry(root, approval_path):
    lease, binding, accounts = claim(root, approval_path)
    return launch(root, lease, accounts, approval_path, binding)


def offline_bridge(folder, fail_web=False):
    base = ROOT / OFFLINE
    require(base == base.resolve() and folder == folder.resolve() and folder.parent == base and len(folder.name) == 32
            and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    binding = snapshot(ROOT)
    if (ROOT / BASE / MANIFEST).exists(): check(ROOT)
    clock = [0.0]; lease = Lease(folder, V.scenarios(ROOT), lambda: clock[0]); write(folder / 'offline-binding.json', binding)
    transport, synthetic = synthetic_transport(fail_web)
    session = create_session(lease, transport, 'OFFLINE', advance=lambda n: clock.__setitem__(0, clock[0] + n)); synthetic.session = session
    session.hello_hook = lambda: require(snapshot(ROOT) == binding, 'OFFLINE_INPUTS_CHANGED')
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
    parser.add_argument('--synthetic-a3-web-failure', action='store_true'); args = parser.parse_args(argv)
    try:
        require(not args.live, 'EXPLICIT_NEW_V4_APPROVAL_REQUIRED')
        require(not args.synthetic_a3_web_failure or args.offline_bridge is not None, 'SYNTHETIC_OFFLINE_ONLY')
        if args.prepare: prepare()
        elif args.check: check()
        elif args.validate_approval: prerequisites(ROOT, args.validate_approval)
        elif args.validate_readonly: validate_readonly(ROOT, read(args.validate_readonly))
        elif args.account_phase: account_phase(ROOT)
        elif args.approved_entry: print(json.dumps(approved_entry(ROOT, args.approved_entry))); return 0
        elif args.collect_readonly: print(json.dumps(collect(ROOT, args.collect_readonly))); return 0
        elif args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_a3_web_failure); return 0
        print(json.dumps(dict(status='V4_DISABLED_OR_PREPARED_NOT_APPROVED', actualProviderCalls=0, newPaidClaims=0))); return 0
    except (P.PreparationError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print('{"status":"V4_BLOCKED_OR_STOPPED_NO_RETRY_DETAILS_WITHHELD"}'); return 2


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
        write(folder / 'tmdb/report.json', dict(status='V4_PUBLIC_IDENTITIES_OBSERVED', identities=identities,
                                              tmdbGets=4, finishedAt=now().isoformat()))
        write(folder / 'local-final/attempt.lock', dict(batch=2, reservedAt=now().isoformat()))
        last = local(database.run(D.preflight.SQL)); write(folder / 'local-final/report.json', last)
        require(D.preflight.facts(first) == D.preflight.facts(last), 'PUBLIC_FACTS_CHANGED')
        with (folder / 'account-check.log').open('x', encoding='utf-8') as log:
            result = process([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest=ExternalResearchDiagnosticV4Check',
                              '-Dexternal.research.diagnostic.v4.run=READ_ONLY_V1', 'test'], cwd=root,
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
    require(tmdb['status'] == 'V4_PUBLIC_IDENTITIES_OBSERVED' and tmdb['tmdbGets'] == 4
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
