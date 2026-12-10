"""Code-only V8 activation implementation. No IO on import and no default execution.

Written with explicit user approval to add connection code, not to invoke actual operations.
Tests use Sandbox roots and syntheticOnly=True; operational approvals are never generated.
"""
from datetime import datetime, timezone
from pathlib import Path
import os
import subprocess
import uuid
import external_research_usage_v8_operational as O
import external_research_usage_driver_launch as launch

G, C, V = O.G, O.C, O.G.V
B, D = V.B, V.D
require, read, sha, digest = O.require, O.read, O.sha, O.digest
SCOPE, READONLY = O.SCOPE, O.READONLY
_TOKEN = object()
READ_APPROVAL = 'target/external-research-usage-v8-readonly-approval-v1.json'
PAID_APPROVAL = 'target/external-research-usage-v8-paid-approval-v1.json'
KINDS, PATHS, RECEIPTS = V.KINDS, V.PATHS, V.RECEIPTS


def _consume(directory, record, filename):
    require(directory.is_absolute() and directory == directory.resolve() and not directory.is_symlink(), 'V8_CLAIM_NO_REDIRECT')
    try:
        directory.mkdir(exist_ok=False)
        B.ledger.durable(directory / filename, record)
    except OSError: raise V.P.PreparationError('V8_CONSUMED_OR_UNWRITABLE_NO_RESUME') from None


class _Engine:
    def __init__(self, root, *, synthetic=False, clock=None):
        require(type(synthetic) is bool, 'V8_MODE_BOOL')
        self.root = root; self.synthetic = synthetic
        require(synthetic or clock is None, 'V8_NO_OPERATIONAL_CLOCK_OVERRIDE')
        self._clock = clock or V.now
        self.route()

    def route(self):
        if self.synthetic: O.synthetic_folder(self.root)
        else:
            require(O.ROOT == O.CANONICAL and self.root == O.CANONICAL
                    and Path.cwd().resolve() == O.CANONICAL, 'V8_WORKING_CHECKOUT_ONLY')
            O.fixed(self.root, 'target')

    def path(self, name):
        self.route()
        real = dict(registry=O.REGISTRY, paid=O.PAID, fresh=O.FRESH,
            readApproval=READ_APPROVAL, paidApproval=PAID_APPROVAL, manifest=O.BASE + '/' + O.MANIFEST,
            contract=O.CONTRACT, policy=G.POLICY_PATH)
        fake = dict(registry='synthetic-registry', paid='synthetic-paid', fresh='synthetic-readonly',
            readApproval='synthetic-read-approval.json', paidApproval='synthetic-paid-approval.json',
            manifest='synthetic-manifest.json', contract='synthetic-contract.md', policy='synthetic-policy.json')
        return O.fixed(self.root, (fake if self.synthetic else real)[name])

    def now(self): return self._clock()

    def context(self):
        self.route()
        if self.synthetic:
            require(read(self.root / 'synthetic-only.json') == dict(syntheticOnly=True), 'V8_SYNTHETIC_MARKER')
            value = read(self.root / 'synthetic-context.json')
            require(value['sourceManifestSha256'] == sha(self.path('manifest'))
                    and value['billingPolicySha256'] == sha(self.path('policy'))
                    and value['contractSha256'] == sha(self.path('contract')), 'V8_SYNTHETIC_PINS')
            return value
        return O.context()

    def known_runs(self, claimed=False):
        self.route()
        if not self.synthetic: G.known_runs(self.root, claimed)
        else:
            allowed = set() if not claimed else {'synthetic-registry', 'synthetic-paid'}
            for pattern in ('synthetic-registry*', 'synthetic-paid*'):
                require(all(p.name in allowed or p.name == 'synthetic-paid-approval.json'
                            for p in self.root.glob(pattern)), 'V8_UNREVIEWED_SYNTHETIC_SUCCESSOR')

    def unclaimed(self):
        require(not self.path('registry').exists() and not self.path('paid').exists(), 'V8_ALREADY_CONSUMED_NO_RESUME')

    def read_document(self, approval, _context=None):
        G.validate_document(approval, self.context() if _context is None else _context, current=self.now())

    def read_gate(self, claimed=False, allow_paid=False, _context=None):
        self.route()
        if not allow_paid: self.unclaimed(); self.known_runs()
        approval = read(self.path('readApproval')); self.read_document(approval, _context)
        folder = self.path('fresh')
        if not claimed: require(not folder.exists(), 'V8_READ_ALREADY_CONSUMED')
        else:
            lock = read(folder / 'run.lock')
            require(set(lock) == {'scope', 'owner', 'syntheticOnly', 'approvalSha256', 'startedAt'}
                    and lock['scope'] == READONLY and lock['syntheticOnly'] is self.synthetic
                    and type(lock['owner']) is str and G.re.fullmatch('[a-f0-9]{32}', lock['owner'])
                    and lock['approvalSha256'] == sha(self.path('readApproval'))
                    and sha(folder / 'read-only-authorization.json') == sha(self.path('readApproval'))
                    and not (folder / 'stopped.json').exists(), 'V8_READ_CLAIM_CHANGED')
            started=V.stamp(lock['startedAt'],self.now())
            require(datetime.fromisoformat(approval['approvedAt']) <= started < datetime.fromisoformat(approval['expiresAt']), 'V8_READ_CLAIM_TIME')
        return approval

    def read_claim(self):
        approval = self.read_gate()
        folder = self.path('fresh')
        _consume(folder, dict(scope=READONLY, owner=uuid.uuid4().hex, syntheticOnly=self.synthetic,
            approvalSha256=sha(self.path('readApproval')), startedAt=self.now().isoformat()), 'run.lock')
        with (folder / 'read-only-authorization.json').open('xb') as out:
            out.write(self.path('readApproval').read_bytes()); out.flush(); os.fsync(out.fileno())
        self.read_gate(claimed=True)
        return approval

    def validate_facts(self, facts, _parent=None):
        require(type(facts) is dict and set(facts) == {'pricing', 'billing', 'sourceReview'}, 'V8_FACT_FIELDS')
        price, billing, sources = (facts[k] for k in ('pricing', 'billing', 'sourceReview'))
        expected = dict(model='gpt-6-luna', tier='Standard', regionalProcessing=False, extraPaidOptions=False,
            shortInputPerMillion='0.10', shortOutputPerMillion='0.50', longInputPerMillion='0.20',
            longOutputPerMillion='0.75', webSearchPerCall='0.01', contextWindow=1050000,
            sourceUrl='https://developers.openai.com/api/docs/pricing')
        require(type(price) is dict and set(price) == set(expected) | {'observedAt'}, 'V8_PRICING_FIELDS')
        G._exact({k: price[k] for k in expected}, expected); V.stamp(price['observedAt'], self.now())
        policy = read(self.path('policy')); G._schema(policy, G.POLICY_KEYS)
        if not self.synthetic: G._exact(policy, G.policy(G.parent_evidence() if _parent is None else _parent))
        G._exact({k:policy[k] for k in ('policy','historicalPolicySha256','lastConfirmedSpendUsd',
            'lastConfirmationReceivedAt','priorUnresolvedReservationsUsd','retainedV6ReservationUsd',
            'retainedUnresolvedReservationsUsd','currentSpendVerified','additionalExternalUsage','allPendingIncluded','newPaidExecutionApproved')},
            dict(policy=V.POLICY,historicalPolicySha256=sha(O.CANONICAL / G.prior.POLICY_PATH),lastConfirmedSpendUsd='0.95',
                lastConfirmationReceivedAt=V.billing_policy()['lastConfirmationReceivedAt'],priorUnresolvedReservationsUsd='0.87',
                retainedV6ReservationUsd='0.02',retainedUnresolvedReservationsUsd='0.89',currentSpendVerified=False,
                additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED',newPaidExecutionApproved=False))
        G._sha(policy['retainedV6EvidenceSha256'])
        G._exact(billing, dict(policy=V.POLICY, policySha256=sha(self.path('policy')), confirmedSpendUsd='0.95',
            unresolvedReservationsUsd='0.89', lastConfirmationReceivedAt=policy['lastConfirmationReceivedAt'],
            currentSpendVerified=False, additionalExternalUsage='UNVERIFIED', allPendingIncluded='UNVERIFIED'))
        require(type(sources) is dict and set(sources) == {'observedAt', 'allowedDomains', 'reviewReady', 'humanReview'}, 'V8_SOURCE_FIELDS')
        G._exact({k: sources[k] for k in ('allowedDomains', 'reviewReady', 'humanReview')},
            dict(allowedDomains={k: sorted(v) for k, v in B.DOMAINS.items()}, reviewReady=True, humanReview='PENDING'))
        V.stamp(sources['observedAt'], self.now())

    def validate_readiness(self, _context=None):
        context = self.context() if _context is None else _context
        folder = self.path('fresh'); report = read(folder / 'readiness.json'); current = self.now()
        require(folder.resolve() == folder, 'READINESS_REDIRECT_FORBIDDEN')
        self.read_gate(claimed=True, allow_paid=True, _context=context)
        require(type(report) is dict and set(report) == {'scope','status','observedAt','sourceManifestSha256','readOnlyApproval','evidenceSha256','receiptSha256','tmdbGets','databaseBatches','openAiCalls','serviceDatabaseWrites','paidExecutionApproved'}, 'V8_READINESS_EXACT_SCHEMA')
        require(all(type(report[k]) is int for k in ('tmdbGets','databaseBatches','openAiCalls','serviceDatabaseWrites')), 'READINESS_COUNTER_TYPES')
        require(report['scope'] == READONLY and report['status'] == 'READ_ONLY_READY_PAID_APPROVAL_REQUIRED'
                and report['sourceManifestSha256'] == context['sourceManifestSha256']
                and report['tmdbGets'] == 4 and report['databaseBatches'] == 2 and report['openAiCalls'] == report['serviceDatabaseWrites'] == 0
                and report['paidExecutionApproved'] is False, 'READINESS_SCOPE_OR_COUNTS')
        V.stamp(report['observedAt'], current)
        paths = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
        require(set(report['evidenceSha256']) == set(paths), 'READINESS_EVIDENCE_SET')
        for rel, h in report['evidenceSha256'].items(): require(sha(folder / rel) == h, 'READINESS_EVIDENCE_CHANGED')
        require(set(report['receiptSha256']) == set(RECEIPTS), 'READINESS_RECEIPT_SET')
        for rel, h in report['receiptSha256'].items(): require(sha(folder/rel) == h, 'READINESS_RECEIPT_CHANGED')
        auth = report['readOnlyApproval']
        require(read(folder/'read-only-authorization.json') == auth, 'READONLY_AUTHORIZATION_CHANGED')
        self.read_document(auth, context)
        require(auth['scope'] == READONLY and auth['explicitReadOnly'] is True
                and auth['sourceManifestSha256'] == report['sourceManifestSha256']
                and auth['contractSha256'] == sha(self.path('contract'))
                and auth['parentEvidenceSha256'] == context['parentEvidenceSha256'], 'READONLY_PARENT_BINDING')
        claim = read(folder / 'run.lock')
        require(claim['scope'] == READONLY and claim['approvalSha256'] == sha(self.path('readApproval')) and claim['syntheticOnly'] is self.synthetic, 'READONLY_CLAIM_BINDING')
        G._exact(read(folder/'account-driver.lock'),dict(scope=READONLY,owner=claim['owner'],
            approvalSha256=claim['approvalSha256'],syntheticOnly=self.synthetic))
        first, tmdb, last, account = [read(folder / r) for r in paths]
        for data in (first, last):
            require(all(v == 'READY' for v in D.preflight.local_checks(data).values()), 'READINESS_LOCAL_INVALID')
            require(not any(r['media'] == 'TV' and r['title'] == '대도시의 사랑법' and r['releaseDate'].startswith('2024-')
                            for r in data['catalog']), 'CATALOG_SAME_NAME_TV_CHANGED')
            V.stamp(data['observedAt'], current)
        require(D.preflight.facts(first) == D.preflight.facts(last), 'READINESS_FACTS_CHANGED')
        require(tmdb['status'] == 'V8_PUBLIC_IDENTITIES_OBSERVED' and tmdb['tmdbGets'] == 4
                and [(r['media'], r['tmdbId']) for r in tmdb['identities']] == [('TV',261145),('MOVIE',1154154),('TV',236956)], 'READINESS_TMDB_SCOPE')
        require(type(tmdb['tmdbGets']) is int and set(tmdb)=={'status','identities','tmdbGets','finishedAt'}, 'V8_TMDB_REPORT_SCHEMA')
        for row in tmdb['identities']:
            tid = row['tmdbId']; tv = row['media'] == 'TV'
            require(set(row) == {'media','tmdbId','title','releaseDate','sourceUrl','fetchedAt'}, 'READINESS_IDENTITY_FIELDS')
            require(type(tid) is int and row['title'] == ('어메이징 디지털 서커스' if tid == 261145 else '대도시의 사랑법')
                    and row['sourceUrl'] == 'https://www.themoviedb.org/' + ('tv/' if tv else 'movie/') + str(tid)
                    and (row['releaseDate'] == '2023-10-13' if tid == 261145 else row['releaseDate'] == '2024-10-01' if tid == 1154154 else row['releaseDate'].startswith('2024-')),
                    'READINESS_TMDB_IDENTITY')
            datetime.strptime(row['releaseDate'], '%Y-%m-%d')
            V.stamp(row['fetchedAt'], current)
        times = []
        for i, kind in enumerate(KINDS, 1):
            row = read(folder / f'tmdb/attempt-{i}.lock')
            require(type(row['sequence']) is int and row['sequence'] == i and row['kind'] == kind, 'READINESS_ATTEMPT_SCOPE')
            times.append(V.stamp(row['reservedAt'], current))
        require(len(list((folder/'tmdb').glob('attempt-*.lock'))) == 4, 'READINESS_ATTEMPT_COUNT')
        require(V.stamp(first['observedAt'], current) <= times[0] and times == sorted(times)
                and times[-1] <= V.stamp(tmdb['finishedAt'], current) <= V.stamp(last['observedAt'], current)
                <= V.stamp(account['observedAt'], current) <= V.stamp(report['observedAt'], current), 'READINESS_EVENT_ORDER')
        for i, name in enumerate(('local-initial', 'local-final'), 1):
            receipt = read(folder / name / 'attempt.lock')
            require(type(receipt['batch']) is int and receipt['batch'] == i, 'READINESS_DATABASE_RECEIPT')
            V.stamp(receipt['reservedAt'], current)
        initial_receipt = V.stamp(read(folder / 'local-initial/attempt.lock')['reservedAt'], current)
        final_receipt = V.stamp(read(folder / 'local-final/attempt.lock')['reservedAt'], current)
        require(initial_receipt <= V.stamp(first['observedAt'], current)
                and V.stamp(tmdb['finishedAt'], current) <= final_receipt <= V.stamp(last['observedAt'], current),
                'V8_DATABASE_RECEIPT_ORDER')
        require(len(list(folder.glob('local-*/attempt.lock'))) == 2, 'READINESS_DATABASE_COUNT')
        require(len(list(folder.glob('account-attempt-*.lock'))) == 5, 'ACCOUNT_ATTEMPT_COUNT')
        for i, (method, path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
            receipt = read(folder/f'account-attempt-{i}.lock')
            G._exact(receipt, dict(sequence=i,method=method,path=path))
        require(account['status'] == 'ACCOUNT_AUTH_READINESS_PASS' and account['accountIds'] == [16,17]
                and all(type(i) is int for i in account['accountIds']) and account['loginStatuses'] == [200,200]
                and account['authenticatedMissingRoomStatuses'] == [404,404] and account['unauthenticatedStatus'] == 401
                and account['httpRequests'] == 5 and account['openAiCalls'] == account['tmdbCalls'] == account['applicationWriteEndpointsCalled'] == 0,
                'ACCOUNT_READINESS_INVALID')
        require(account['jwtSignatureVerified'] is True, 'ACCOUNT_JWT_SIGNATURE_REQUIRED')
        require(not (folder/'stopped.json').exists(), 'READONLY_PREVIOUSLY_STOPPED')
        G._exact({k:account[k] for k in ('accountIds','loginStatuses','authenticatedMissingRoomStatuses','unauthenticatedStatus','httpRequests','openAiCalls','tmdbCalls','applicationWriteEndpointsCalled','jwtSignatureVerified')}, dict(accountIds=[16,17],loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
        require(set(account)=={'status','observedAt','accountIds','loginStatuses','authenticatedMissingRoomStatuses','unauthenticatedStatus','httpRequests','openAiCalls','tmdbCalls','applicationWriteEndpointsCalled','jwtSignatureVerified'}, 'V8_ACCOUNT_EXACT_SCHEMA')
        return report, account['accountIds']

    def paid_gate(self, claimed=None):
        self.route()
        if claimed is None: self.unclaimed()
        self.known_runs(claimed is not None)
        approval = read(self.path('paidApproval')); expected = self.context()
        folder = self.path('fresh')
        expected.update(readinessSha256=sha(folder / 'readiness.json'), operatorFactsSha256=sha(folder / 'operator-facts.json'))
        G.validate_document(approval, expected, paid=True, current=self.now())
        self.validate_readiness(expected); self.validate_facts(read(folder / 'operator-facts.json'), _parent=expected.get('_parent'))
        if claimed is not None:
            G._exact(read(self.path('registry') / 'successor.lock'), claimed)
            require(type(claimed['launchId']) is str and G.re.fullmatch('[a-f0-9]{32}',claimed['launchId']), 'V8_LAUNCH_ID')
            G._exact(claimed,dict(scope=SCOPE,syntheticOnly=self.synthetic,state='CONSUMED_NO_RESUME',launchId=claimed['launchId'],
                approvalSha256=sha(self.path('paidApproval')),canonicalRunPath='SYNTHETIC_PAID' if self.synthetic else O.PAID,
                **{k:approval[k] for k in ('sourceManifestSha256','executionArtifacts','contractSha256','parentEvidenceSha256',
                    'parentRegistries','parentTerminals','billingPolicySha256','readinessSha256','operatorFactsSha256')}))
            require(claimed['approvalSha256'] == sha(self.path('paidApproval'))
                    and claimed['scope'] == SCOPE and claimed['syntheticOnly'] is self.synthetic
                    and claimed['state'] == 'CONSUMED_NO_RESUME'
                    and claimed['canonicalRunPath'] == ('SYNTHETIC_PAID' if self.synthetic else O.PAID), 'V8_PAID_BINDING_CHANGED')
        return approval

    def paid_claim(self):
        approval = self.paid_gate()
        binding = dict(scope=SCOPE, syntheticOnly=self.synthetic, state='CONSUMED_NO_RESUME', launchId=uuid.uuid4().hex,
            approvalSha256=sha(self.path('paidApproval')), canonicalRunPath='SYNTHETIC_PAID' if self.synthetic else O.PAID,
            **{k: approval[k] for k in ('sourceManifestSha256', 'executionArtifacts', 'contractSha256', 'parentEvidenceSha256',
               'parentRegistries', 'parentTerminals', 'billingPolicySha256', 'readinessSha256', 'operatorFactsSha256')})
        _consume(self.path('registry'), binding, 'successor.lock')
        return Grant(_TOKEN, self, binding)

    def start_account_phase(self):
        self.read_gate(claimed=True)
        folder=self.path('fresh')
        require(not (folder/'account-report.json').exists(), 'V8_ACCOUNT_PHASE_CONSUMED')
        first,last=(read(folder/rel) for rel in ('local-initial/report.json','local-final/report.json'))
        remote=read(folder/'tmdb/report.json')
        require(all(v=='READY' for row in (first,last) for v in D.preflight.local_checks(row).values())
                and D.preflight.facts(first)==D.preflight.facts(last)
                and remote['tmdbGets']==4 and remote['status']=='V8_PUBLIC_IDENTITIES_OBSERVED', 'V8_ACCOUNT_PUBLIC_FACTS')
        for value in (first['observedAt'],last['observedAt'],remote['finishedAt']):V.stamp(value,self.now())
        claim=read(folder/'run.lock')
        B.ledger.durable(folder/'account-driver.lock',dict(scope=READONLY,owner=claim['owner'],
            approvalSha256=claim['approvalSha256'],syntheticOnly=self.synthetic))
        self.read_gate(claimed=True)


class Grant:
    def __init__(self, token, engine, binding):
        require(token is _TOKEN and type(engine) is _Engine, 'V8_PRIVATE_GRANT_CONSTRUCTOR')
        self.engine = engine; self.binding = binding; self.owner = None

    @property
    def synthetic(self): return self.engine.synthetic

    def validate(self, before_run=False):
        self.engine.paid_gate(self.binding)
        folder = self.engine.path('paid')
        if before_run: require(self.owner is None and not folder.exists(), 'V8_PAID_RUN_ALREADY_CONSUMED')
        else:
            require(self.owner is not None, 'V8_PAID_OWNER_REQUIRED')
            G._exact(read(folder / 'run.lock'), dict(owner=self.owner, scope=SCOPE, syntheticOnly=self.synthetic, state='CLAIMED_NO_REQUESTS'))
            G._exact(read(folder / 'activation-binding.json'), dict(owner=self.owner, launchId=self.binding['launchId'],
                accountIds=[1, 2] if self.synthetic else [16, 17], approvalSha256=self.binding['approvalSha256'], syntheticOnly=self.synthetic))
            require(not (folder / 'stopped.json').exists(), 'V8_STOPPED_NO_RESUME')
            if (folder/'driver-start.lock').exists():G._exact(read(folder/'driver-start.lock'),self.driver_binding())
            journal = folder / 'journal.jsonl'
            if journal.exists():
                require(journal.stat().st_size <= 2 * 1024 * 1024, 'V8_JOURNAL_BOUND')
                last = B.decode(journal.read_text(encoding='utf-8').splitlines()[-1])
                require(last['stage'] not in {'REMOTE_OUTCOME_UNKNOWN', 'STOPPED_REVIEW_REQUIRED', 'DRIVER_STOPPED_REVIEW_REQUIRED'}, 'V8_TERMINAL_NO_RESUME')

    def bind_owner(self, owner):
        require(self.owner is None and type(owner) is str and G.re.fullmatch('[a-f0-9]{32}', owner), 'V8_SINGLE_OWNER')
        self.owner = owner
        V.write(self.engine.path('paid') / 'activation-binding.json', dict(owner=owner, launchId=self.binding['launchId'],
            accountIds=[1, 2] if self.synthetic else [16, 17], approvalSha256=self.binding['approvalSha256'], syntheticOnly=self.synthetic))
        self.validate()

    def driver_binding(self):
        return dict(scope=SCOPE,owner=self.owner,launchId=self.binding['launchId'],
            approvalSha256=self.binding['approvalSha256'],syntheticOnly=self.synthetic)

    def start_driver(self):
        self.validate()
        B.ledger.durable(self.engine.path('paid')/'driver-start.lock',self.driver_binding())
        self.validate()


def sandbox(root, clock=None):
    return _Engine(root, synthetic=True, clock=clock)


def claim():
    """Future separately paid-approved entry. NOT invoked in code-only implementation work."""
    return _Engine(O.ROOT).paid_claim()


def run_driver(mode, log_path, environment):
    _Engine(O.ROOT).route()
    require(mode in {'APPROVED_V1', 'READ_ONLY_V1'}, 'V8_DRIVER_MODE')
    O.check()
    args = launch.successor_command(mode, tuple(str(p) for p in O.classpath()))
    with log_path.open('x', encoding='utf-8') as log:
        result = subprocess.run(args, cwd=O.CANONICAL, env=environment, stdout=log, stderr=subprocess.STDOUT,
                                timeout=960 if mode == 'APPROVED_V1' else 120)
    require(result.returncode == 0, 'V8_DRIVER_STOPPED_DETAILS_WITHHELD')
    with log_path.open('r', encoding='utf-8') as log:
        selected = log.readline(256).rstrip('\r\n')
    require(selected == json_mode_selected(mode), 'V8_DRIVER_MODE_NOT_SELECTED')


def json_mode_selected(mode):
    require(type(mode) is str and mode in launch.MODES, 'V8_DRIVER_MODE')
    return '{"status":"V8_DRIVER_MODE_SELECTED","mode":"' + mode + '"}'


def _driver_grant():
    engine = _Engine(O.ROOT)
    binding = read(engine.path('registry') / 'successor.lock')
    grant = Grant(_TOKEN, engine, binding); grant.owner = read(engine.path('paid') / 'run.lock')['owner']
    grant.validate(); return grant


def driver_start():
    _driver_grant().start_driver()


def driver_gate():
    grant=_driver_grant()
    G._exact(read(grant.engine.path('paid')/'driver-start.lock'),grant.driver_binding())


def account_phase():
    _Engine(O.ROOT).start_account_phase()


def collect():
    """Future explicitly read-approved collection only. Never invoked during code-only work."""
    engine = _Engine(O.ROOT); approval = engine.read_claim(); folder = engine.path('fresh')
    try:
        engine.read_gate(claimed=True)
        private = V.load_private(O.ROOT, readonly=True)
        engine.read_gate(claimed=True)
        database = D.preflight.LocalCatalog()
        engine.read_gate(claimed=True)
        V.write(folder / 'local-initial/attempt.lock', dict(batch=1, reservedAt=engine.now().isoformat()))
        engine.read_gate(claimed=True)
        first = V.local(database.run(D.preflight.SQL)); V.write(folder / 'local-initial/report.json', first)
        transport = B.RemoteTransport('', private['APP_TMDB_READACCESSTOKEN']); identities = []
        for sequence, (kind, path) in enumerate(zip(KINDS, PATHS), 1):
            engine.read_gate(claimed=True)
            V.write(folder / f'tmdb/attempt-{sequence}.lock', dict(sequence=sequence, kind=kind, reservedAt=engine.now().isoformat()))
            engine.read_gate(claimed=True)
            raw = transport.request('TMDB', path, None, 4)
            if sequence == 1:
                candidates = B.decode(raw).get('results', [])[:2]
                require(any(v.get('media_type') == 'tv' and type(v.get('id')) is int and v['id'] == 261145
                            and v.get('adult') is False for v in candidates), 'FIXED_TV_SEARCH_CHANGED')
            else:
                media, tid = kind.split(':'); identities.append(V.public_identity(raw, media, int(tid)))
        V.write(folder / 'tmdb/report.json', dict(status='V8_PUBLIC_IDENTITIES_OBSERVED', identities=identities,
            tmdbGets=4, finishedAt=engine.now().isoformat()))
        engine.read_gate(claimed=True)
        V.write(folder / 'local-final/attempt.lock', dict(batch=2, reservedAt=engine.now().isoformat()))
        engine.read_gate(claimed=True)
        last = V.local(database.run(D.preflight.SQL)); V.write(folder / 'local-final/report.json', last)
        require(D.preflight.facts(first) == D.preflight.facts(last), 'V8_PUBLIC_FACTS_CHANGED')
        run_driver('READ_ONLY_V1', folder / 'account-check.log', V.child_environment(None, private))
        paths = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
        report = dict(scope=READONLY, status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED', observedAt=engine.now().isoformat(),
            sourceManifestSha256=sha(engine.path('manifest')), readOnlyApproval=approval,
            evidenceSha256={r: sha(folder / r) for r in paths}, receiptSha256={r: sha(folder / r) for r in RECEIPTS},
            tmdbGets=4, databaseBatches=2, openAiCalls=0, serviceDatabaseWrites=0, paidExecutionApproved=False)
        V.write(folder / 'readiness.json', report); engine.validate_readiness()
        return dict(status=report['status'], tmdbGets=4, databaseBatches=2, openAiCalls=0)
    except Exception:
        V.write(folder / 'stopped.json', dict(status='STOPPED_NO_RETRY', syntheticOnly=False, actualBilling='UNKNOWN', openAiCalls=0))
        raise V.P.PreparationError('V8_READONLY_STOPPED_NO_RETRY_DETAILS_WITHHELD') from None
