"""Explicit V3 activation, fresh read-only receipts and one permanent successor. Default is inert."""
import argparse
import base64
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid
import external_research_recheck_v3 as V

B, P, R, D = V.B, V.P, V.R, V.D
require = V.require
ROOT = Path(__file__).resolve().parents[1]
SCOPE = V.SCOPE
ACTIVATION = 'EXTERNAL_RESEARCH_ACTIVATION_V1'
READONLY = SCOPE + '_READONLY_V1'
BASE = 'target/external-research-activation-preparation-20261202'
FRESH = 'target/external-research-activation-readonly-v1'
OFFLINE = 'target/external-research-activation-offline-v1'
FILES = ('scripts/external_research_activation.py', 'scripts/test_external_research_activation.py',
         'scripts/run_external_research_activation.ps1',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchActivationCheck.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchActivationTest.java',
         'docs/AI_EXTERNAL_RESEARCH_ACTIVATION_2026-12-02.md')
PRIVATE = ('OPENAI_API_KEY', 'APP_TMDB_READACCESSTOKEN', 'JWT_SECRET',
           'INTEGRATION_V2_OWNER_EMAIL', 'INTEGRATION_V2_OWNER_PASSWORD',
           'INTEGRATION_V2_OTHER_EMAIL', 'INTEGRATION_V2_OTHER_PASSWORD')
KINDS = ('SEARCH', 'TV:261145', 'MOVIE:1154154', 'TV:236956')
PATHS = ('/3/search/multi?language=ko-KR&include_adult=false&page=1&query=amazing%20digital%20circus',
         '/3/tv/261145?language=ko-KR&append_to_response=aggregate_credits',
         '/3/movie/1154154?language=ko-KR&append_to_response=credits',
         '/3/tv/236956?language=ko-KR&append_to_response=aggregate_credits')
RECEIPTS = ('run.lock', 'read-only-authorization.json', 'local-initial/attempt.lock', 'local-final/attempt.lock',
            *(f'tmdb/attempt-{i}.lock' for i in range(1,5)), *(f'account-attempt-{i}.lock' for i in range(1,6)))


def now(): return datetime.now(timezone.utc)


def stamp(value, current=None):
    t = datetime.fromisoformat(value)
    require(t.tzinfo is not None and 0 <= ((current or now()) - t).total_seconds() <= 1800, 'FRESH_EVIDENCE_REQUIRED')
    return t


def read(path):
    path = Path(path).absolute()
    require(path.resolve() == path, 'PUBLIC_ARTIFACT_REDIRECT_FORBIDDEN')
    require(path.stat().st_size <= 150000, 'PUBLIC_ARTIFACT_BOUND')
    return B.decode(path.read_bytes())


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    B.ledger.durable(path, value)


def canonical(root):
    require(root.resolve() == R.CANONICAL.resolve(), 'ACTIVATION_CANONICAL_ONLY')


def unclaimed(root):
    require(not (root / V.REGISTRY).exists() and not (root / V.PAID).exists(), 'SUCCESSOR_ALREADY_CONSUMED_NO_RESUME')


def snapshot(root=ROOT):
    V.check(root)
    data = V.snapshot(root)
    data.update(activationScope=ACTIVATION, status='PREPARED_NOT_APPROVED', liveActivationImplemented=True,
                paidExecutionImplemented=True, paidExecutionApproved=False, liveReady=False)
    data['historicalManifestSha256'][V.BASE + '/prepared-v1.json'] = P.sha(root / V.BASE / 'prepared-v1.json')
    data['sourceSha256'].update({r: P.sha(root / r) for r in FILES})
    for prefix in ('ExternalResearchActivationCheck', 'ExternalResearchActivationTest'):
        classes = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in classes), 'ACTIVATION_COMPILED_TEST_REQUIRED')
        data['bytecodeSha256'].update({p.relative_to(root).as_posix(): P.sha(p) for p in classes})
    return data


def prepare(root=ROOT):
    data = snapshot(root); path = root / BASE / 'prepared-v1.json'
    if path.exists(): require(read(path) == data, 'ACTIVATION_DRIFT_NO_REPIN')
    else: write(path, data)
    return data


def check(root=ROOT):
    require(read(root / BASE / 'prepared-v1.json') == snapshot(root), 'ACTIVATION_DRIFT_NO_REPIN')


def validate_readonly(root, approval):
    canonical(root); unclaimed(root); check(root)
    validate_readonly_document(root, approval)


def validate_readonly_document(root, approval):
    fields = {'scope', 'explicitReadOnly', 'sourceManifestSha256', 'planSha256', 'parentPaidSetSha256',
              'approvedAt', 'expiresAt', 'maxTmdbGets', 'maxDatabaseBatches', 'maxAccountHttpRequests'}
    require(type(approval) is dict and set(approval) == fields and approval['scope'] == READONLY
            and approval['explicitReadOnly'] is True and type(approval['maxTmdbGets']) is int and approval['maxTmdbGets'] == 4
            and type(approval['maxDatabaseBatches']) is int and approval['maxDatabaseBatches'] == 2
            and type(approval['maxAccountHttpRequests']) is int and approval['maxAccountHttpRequests'] == 5,
            'NEW_READONLY_APPROVAL_REQUIRED')
    require(approval['sourceManifestSha256'] == P.sha(root / BASE / 'prepared-v1.json')
            and approval['planSha256'] == P.sha(root / V.PLAN)
            and approval['parentPaidSetSha256'] == V.parent_digest(R.historical_inputs()[2]), 'READONLY_APPROVAL_BINDING')
    start = stamp(approval['approvedAt']); end = datetime.fromisoformat(approval['expiresAt'])
    require(end.tzinfo is not None and start <= now() < end and 0 < (end-start).total_seconds() <= 1800, 'READONLY_APPROVAL_EXPIRED')


def local(lines):
    result = D.preflight.parse_local(lines)
    require(all(v == 'READY' for v in D.preflight.local_checks(result).values()), 'CATALOG_SCHEMA_OR_IDENTITY_CHANGED')
    require(not any(r['media'] == 'TV' and r['title'] == '대도시의 사랑법' and r['releaseDate'].startswith('2024-')
                    for r in result['catalog']), 'CATALOG_SAME_NAME_TV_CHANGED')
    return result


def public_identity(raw, media, tid):
    value = B.decode(raw); tv = media == 'TV'
    title = value.get('name' if tv else 'title'); date = value.get('first_air_date' if tv else 'release_date')
    expected = ('어메이징 디지털 서커스', '2023-10-13') if tid == 261145 else ('대도시의 사랑법', '2024-10-01') if tid == 1154154 else ('대도시의 사랑법', None)
    require(type(value.get('id')) is int and value['id'] == tid and title == expected[0]
            and type(date) is str and (date == expected[1] if expected[1] else date.startswith('2024-')), 'TMDB_IDENTITY_CHANGED')
    datetime.strptime(date, '%Y-%m-%d')
    return dict(media=media, tmdbId=tid, title=title, releaseDate=date,
                sourceUrl='https://www.themoviedb.org/' + ('tv/' if tv else 'movie/') + str(tid), fetchedAt=now().isoformat())


def collect(root, approval_path, process=subprocess.run):
    """Explicit one-shot read-only collection. Never invokes OpenAI or creates paid rooms."""
    approval = read(approval_path); validate_readonly(root, approval)
    folder = root / FRESH
    require(folder.resolve() == folder, 'READONLY_REDIRECT_FORBIDDEN')
    folder.mkdir(parents=True, exist_ok=True)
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
        write(folder / 'tmdb/report.json', dict(status='V3_PUBLIC_IDENTITIES_OBSERVED', identities=identities,
                                              tmdbGets=4, finishedAt=now().isoformat()))
        write(folder / 'local-final/attempt.lock', dict(batch=2, reservedAt=now().isoformat()))
        last = local(database.run(D.preflight.SQL)); write(folder / 'local-final/report.json', last)
        require(D.preflight.facts(first) == D.preflight.facts(last), 'PUBLIC_FACTS_CHANGED')
        with (folder / 'account-check.log').open('x', encoding='utf-8') as log:
            result = process([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest=ExternalResearchActivationCheck',
                              '-Dexternal.research.activation.run=READ_ONLY_V1', 'test'], cwd=root,
                             env=child_environment(None, private), stdout=log, stderr=subprocess.STDOUT, timeout=120)
        require(result.returncode == 0, 'READONLY_ACCOUNT_CHECK_FAILED')
        paths = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
        report = dict(scope=READONLY, status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED', observedAt=now().isoformat(),
                      sourceManifestSha256=P.sha(root / BASE / 'prepared-v1.json'), readOnlyApproval=approval,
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
            and report['sourceManifestSha256'] == P.sha(root / BASE / 'prepared-v1.json')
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
            and auth['planSha256'] == P.sha(root / V.PLAN)
            and auth['parentPaidSetSha256'] == V.parent_digest(R.historical_inputs()[2]), 'READONLY_PARENT_BINDING')
    claim = read(folder / 'run.lock')
    require(claim['scope'] == READONLY and claim['approvalSha256'] == digest(auth), 'READONLY_CLAIM_BINDING')
    first, tmdb, last, account = [read(folder / r) for r in paths]
    for data in (first, last):
        require(all(v == 'READY' for v in D.preflight.local_checks(data).values()), 'READINESS_LOCAL_INVALID')
        require(not any(r['media'] == 'TV' and r['title'] == '대도시의 사랑법' and r['releaseDate'].startswith('2024-')
                        for r in data['catalog']), 'CATALOG_SAME_NAME_TV_CHANGED')
        stamp(data['observedAt'], current)
    require(D.preflight.facts(first) == D.preflight.facts(last), 'READINESS_FACTS_CHANGED')
    require(tmdb['status'] == 'V3_PUBLIC_IDENTITIES_OBSERVED' and tmdb['tmdbGets'] == 4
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


def validate_facts(facts, current=None):
    require(set(facts) == {'pricing', 'billing', 'sourceReview'}, 'FACT_FIELDS')
    price, billing, sources = (facts[k] for k in ('pricing','billing','sourceReview'))
    expected = dict(model='gpt-6-luna', tier='Standard', regionalProcessing=False, extraPaidOptions=False,
                    shortInputPerMillion='0.10', shortOutputPerMillion='0.50', longInputPerMillion='0.20',
                    longOutputPerMillion='0.75', webSearchPerCall='0.01', contextWindow=1050000,
                    sourceUrl='https://developers.openai.com/api/docs/pricing')
    require(set(price) == set(expected) | {'observedAt'} and all(price[k] == v and type(price[k]) is type(v) for k,v in expected.items()), 'PRICING_REVIEW_REQUIRED')
    stamp(price['observedAt'], current); stamp(billing['observedAt'], current); stamp(sources['observedAt'], current)
    require(set(billing) == {'observedAt','confirmedSpendUsd','unresolvedReservationsUsd','userConfirmed','allPendingIncluded'}
            and billing['userConfirmed'] is True and billing['allPendingIncluded'] is True, 'CURRENT_BILLING_CONFIRMATION_REQUIRED')
    require(set(sources) == {'observedAt','allowedDomains','reviewReady','humanReview'} and sources['reviewReady'] is True
            and sources['humanReview'] == 'PENDING' and sources['allowedDomains'] == {k:sorted(v) for k,v in B.DOMAINS.items()}, 'SOURCE_REVIEW_PREPARATION_REQUIRED')
    return billing


def prerequisites(root, approval_path, claimed=None):
    canonical(root)
    if claimed is None: unclaimed(root)
    check(root)
    report, accounts = validate_readiness(root)
    facts_path = root / FRESH / 'operator-facts.json'; facts = read(facts_path); billing = validate_facts(facts)
    approval = read(approval_path)
    fields = {'activationScope', 'accountIds', 'operatorFactsSha256', 'readinessDirectory'}
    require(fields <= set(approval) and approval['activationScope'] == ACTIVATION and approval['accountIds'] == accounts
            and all(type(i) is int for i in approval['accountIds']) and approval['operatorFactsSha256'] == P.sha(facts_path)
            and approval['readinessDirectory'] == FRESH, 'ACTIVATION_APPROVAL_BINDING')
    normalized = {k:v for k,v in approval.items() if k not in fields}
    parent = V.parent_digest(R.historical_inputs()[2])
    V.validate_approval(normalized, P.sha(root / BASE / 'prepared-v1.json'), P.sha(root / FRESH / 'readiness.json'), parent, P.sha(root/V.PLAN))
    require(approval['confirmedSpendUsd'] == billing['confirmedSpendUsd']
            and approval['unresolvedReservationsUsd'] == billing['unresolvedReservationsUsd']
            and Decimal(approval['confirmedSpendUsd']) >= Decimal('0.94'), 'BILLING_APPROVAL_MISMATCH')
    if claimed is not None:
        lock = read(root/V.REGISTRY/'successor.lock'); binding = read(root/V.PAID/'activation-binding.json')
        require(lock == claimed and lock['approvalSha256'] == digest(approval) and binding['launchId'] == lock['launchId']
                and binding['owner'] == read(root/V.PAID/'run.lock')['owner'], 'CLAIM_OWNERSHIP_CHANGED')
    return approval, accounts


def claim(root, approval_path):
    approval, accounts = prerequisites(root, approval_path)
    binding = dict(scope=SCOPE, activationScope=ACTIVATION, sourceManifestSha256=approval['sourceManifestSha256'],
                   readinessSha256=approval['readinessSha256'], operatorFactsSha256=approval['operatorFactsSha256'],
                   parentPaidSetSha256=approval['parentPaidSetSha256'], planSha256=approval['planSha256'],
                   approvalSha256=digest(approval), priorState='STOPPED', priorUnresolvedReservationUsd='0.29',
                   canonicalRunPath=V.PAID, launchId=uuid.uuid4().hex, state='CONSUMED_NO_RESUME')
    V._claim(root/V.REGISTRY, binding)
    lease = V.Lease(root/V.PAID, V.scenarios(root))
    write(lease.directory/'activation-binding.json', dict(owner=lease.owner, launchId=binding['launchId'], accountIds=accounts,
                                                       approvalSha256=digest(approval)))
    return lease, binding, accounts


class Session(V.Session):
    def __init__(self, lease, rows, transport, mode, account_ids=None, advance=None, turn_clock=time.monotonic):
        require(mode in {'OFFLINE','APPROVED'}, 'ACTIVATION_MODE')
        self.lease = lease; self.scenarios = rows; self.transport = transport; self.mode = mode
        self.account_ids = account_ids or [1,2]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = self.official = self.turn_tmdb = self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set(); self.latest = {}; self.attested = None
        self.lease.event('BOUND_ACTIVATION_PROTOCOL', dict(scope=SCOPE, activationScope=ACTIVATION, mode=mode))

    def sdk(self, raw):
        if hasattr(self, 'dispatch_hook'): self.dispatch_hook()
        return super().sdk(raw)


def create_session(lease, transport, mode, accounts=None, **kwargs):
    return Session(lease, lease.scenarios, transport, mode, accounts, **kwargs)


def load_private(root, readonly=False):
    """Operational caller invokes only AFTER its durable claim. Values never reach logs/files/argv."""
    import winreg
    names = tuple(n for n in PRIVATE if not readonly or n != 'OPENAI_API_KEY')
    values = {}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, 'Environment') as environment:
        for name in names:
            try: value, kind = winreg.QueryValueEx(environment, name)
            except FileNotFoundError: value = ''
            if not isinstance(value, str) or not value.strip(): value = os.environ.get(name, '')
            values[name] = value
    if not values.get('JWT_SECRET', '').strip():
        # Only the already-pinned lookup function executes. Private stdout is captured in memory.
        helper = (root/'scripts/start_backend_with_user_env.ps1').as_posix().replace("'", "''")
        project = root.as_posix().replace("'", "''")
        script = ("$ErrorActionPreference='Stop';$tok=$null;$err=$null;"
                  f"$ast=[System.Management.Automation.Language.Parser]::ParseFile('{helper}',[ref]$tok,[ref]$err);"
                  "$fn=$ast.Find({param($n) $n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Get-BackendLaunchJwt'},$true);"
                  "if($err.Count -ne 0 -or $null -eq $fn){exit 2};. ([scriptblock]::Create($fn.Extent.Text));"
                  "[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
                  f"[Console]::Write((Get-BackendLaunchJwt -ProjectRoot '{project}'))")
        result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',
                                 base64.b64encode(script.encode('utf-16-le')).decode('ascii')],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        require(result.returncode == 0 and len(result.stdout) <= 65536, 'PRIVATE_JWT_LOOKUP_FAILED')
        values['JWT_SECRET'] = result.stdout.decode('utf-8')
    require(all(isinstance(values.get(n), str) and values[n].strip() for n in names), 'PRIVATE_EXECUTION_CONFIGURATION_REQUIRED')
    return values


def child_environment(session, private=None):
    child = dict(os.environ)
    if private:
        child.update({k:v for k,v in private.items() if k not in {'OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN'}})
    for name in ('OPENAI_API_KEY','APP_TMDB_READACCESSTOKEN','JAVA_TOOL_OPTIONS','JDK_JAVA_OPTIONS','_JAVA_OPTIONS',
                 'INTEGRATION_V2_BRIDGE','INTEGRATION_V2_SESSION'):
        child.pop(name, None)
    if session is not None:
        child['INTEGRATION_V2_BRIDGE'] = 'http://127.0.0.1:' + str(session.port)
        child['INTEGRATION_V2_SESSION'] = session.secret
    return child


def launch(root, lease, accounts, approval_path, binding):
    server = worker = None
    try:
        values = load_private(root)
        lease.require(all(v.strip() for v in values.values()), 'PRIVATE_EXECUTION_CONFIGURATION_REQUIRED')
        session = create_session(lease, B.RemoteTransport(values['OPENAI_API_KEY'], values['APP_TMDB_READACCESSTOKEN']), 'APPROVED', accounts)
        verify = lambda: prerequisites(root, approval_path, binding)
        session.hello_hook = verify; session.dispatch_hook = verify
        server = B.server(session); session.port = server.server_port
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        with (lease.directory/'driver.log').open('x',encoding='utf-8') as log:
            result = subprocess.run([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalResearchActivationCheck',
                                     '-Dexternal.research.activation.run=APPROVED_V1','test'], cwd=root,
                                    env=child_environment(session, values), stdout=log, stderr=subprocess.STDOUT, timeout=960)
        require(result.returncode == 0 and lease.index == 11 and not lease.stopped
                and lease.calls == {'CLASSIFY':11,'WEB':5} and str(lease.reserved) == '1.37'
                and lease.current is None and lease.pending is None, 'ACTIVATION_DRIVER_STOPPED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW', calls=lease.calls, reservedUsd=str(lease.reserved), actualBilling='UNKNOWN')
    except Exception:
        if not lease.stopped:
            lease.stopped = True; lease.event('DRIVER_STOPPED_REVIEW_REQUIRED', dict(reason='DETAILS_WITHHELD_NO_RESUME'))
        raise P.PreparationError('ACTIVATION_STOPPED_NO_RESUME_DETAILS_WITHHELD') from None
    finally:
        if server: server.shutdown(); server.server_close()
        if worker: worker.join(timeout=5)


def approved_entry(root, approval_path):
    lease, binding, accounts = claim(root, approval_path)
    return launch(root, lease, accounts, approval_path, binding)


def offline_bridge(folder, reject=False):
    base = ROOT / OFFLINE
    require(base.resolve() == base and folder.resolve().parent == base and len(folder.name) == 32
            and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    binding = snapshot(ROOT)
    if (ROOT/BASE/'prepared-v1.json').exists(): check(ROOT)
    clock = [0.0]; lease = V.Lease(folder, V.scenarios(ROOT), lambda:clock[0])
    write(folder/'offline-binding.json', binding)
    transport = V.SyntheticTransport(reject)
    session = create_session(lease, transport, 'OFFLINE', advance=lambda n:clock.__setitem__(0,clock[0]+n)); transport.session = session
    session.hello_hook = lambda: require(snapshot(ROOT) == binding, 'ACTIVATION_INPUTS_CHANGED')
    server = B.server(session)
    print(json.dumps(dict(uri='http://127.0.0.1:'+str(server.server_port),credential=session.secret)),flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__); g = p.add_mutually_exclusive_group()
    g.add_argument('--prepare',action='store_true'); g.add_argument('--check',action='store_true'); g.add_argument('--live',action='store_true')
    g.add_argument('--account-phase',action='store_true')
    g.add_argument('--validate-readonly',type=Path); g.add_argument('--collect-readonly',type=Path)
    g.add_argument('--validate-approval',type=Path); g.add_argument('--approved-entry',type=Path); g.add_argument('--offline-bridge',type=Path)
    p.add_argument('--synthetic-a3-rejection',action='store_true'); a = p.parse_args(argv)
    try:
        require(not a.live, 'EXPLICIT_NEW_APPROVAL_REQUIRED')
        require(not a.synthetic_a3_rejection or a.offline_bridge is not None, 'SYNTHETIC_OFFLINE_ONLY')
        status = 'DISABLED_NO_KEY_READ_NO_REQUESTS'
        if a.prepare: prepare(); status = 'ACTIVATION_PREPARED_NOT_APPROVED'
        elif a.check: check(); status = 'ACTIVATION_PINS_UNCHANGED'
        elif a.account_phase: account_phase(ROOT); status = 'READONLY_ACCOUNT_PHASE_VALID'
        elif a.validate_readonly: validate_readonly(ROOT,read(a.validate_readonly)); status = 'READONLY_APPROVAL_VALID_NO_PROBES'
        elif a.collect_readonly: print(json.dumps(collect(ROOT,a.collect_readonly))); return 0
        elif a.validate_approval: prerequisites(ROOT,a.validate_approval); status = 'APPROVAL_VALID_NO_DISPATCH'
        elif a.approved_entry: print(json.dumps(approved_entry(ROOT,a.approved_entry))); return 0
        elif a.offline_bridge: offline_bridge(a.offline_bridge,a.synthetic_a3_rejection); return 0
        print(json.dumps(dict(status=status,openAiCalls=0,newPaidClaims=0))); return 0
    except (P.PreparationError,OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):
        print('{"status":"ACTIVATION_BLOCKED_OR_STOPPED_NO_RETRY_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__': raise SystemExit(main())
