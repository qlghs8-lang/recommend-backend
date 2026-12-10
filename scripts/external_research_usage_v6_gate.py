"""V6 local preparation and pure document validators. Actual entry is unimplemented/denied.

No private settings, external reads, operational claims, reservations or launch APIs.
"""
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
import re
import uuid

import external_research_followup_v5 as V

ROOT = Path(__file__).resolve().parents[1]
CANONICAL, ECLIPSE = V.CANONICAL, V.ECLIPSE
SCOPE = 'EXTERNAL_RESEARCH_USAGE_V6'
READONLY = SCOPE + '_READONLY_V1'
BASE = 'target/external-research-usage-v6-preparation-20261203'
POLICY_PATH = 'target/external-research-usage-v6-policy-20261203/historical-billing-policy.json'
MANIFEST = 'prepared-v1.json'
REGISTRY = 'target/external-integration-paid-registry-v4'
PAID = 'target/external-research-usage-v6-approved-v1'
FRESH = 'target/external-research-usage-v6-readonly-v1'
OFFLINE = 'target/external-research-usage-v6-offline-v1'
CONTRACT = 'docs/AI_EXTERNAL_RESEARCH_USAGE_V6_CONTRACT_2026-12-03.md'
WORK = 'target/external-research-usage-v6-work-20261203'
PARENT_BASELINE = 'target/external-research-usage-v6-contract-20261203/baseline.json'
PARENT_BASELINE_SHA = '5bf7db2f087303f34b43d0f3866309d57ce76ed390236496b6efc70dc127b850'
FILES = ('scripts/external_research_usage_v6.py', 'scripts/external_research_usage_v6_gate.py',
         'scripts/test_external_research_usage_v6.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6Check.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6Test.java',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V6_2026-12-03.md', CONTRACT)
PREPARED_KEYS = frozenset(('schemaVersion scope checkoutId status liveReady paidExecutionApproved scenarioOrder '
    'sourceSha256 bytecodeSha256 classpathSha256 parentEvidenceSha256 parentRegistries parentTerminals '
    'historicalPolicySha256 billingPolicySha256 contractSha256 limits offlineResultsSha256').split())
READ_KEYS = frozenset(('schemaVersion scope explicitReadOnly sourceManifestSha256 executionArtifacts '
    'contractSha256 parentEvidenceSha256 billingPolicySha256 approvedAt expiresAt maxTmdbGets '
    'maxDatabaseBatches maxAccountHttpRequests').split())
PAID_KEYS = frozenset(('schemaVersion scope explicitPaidExecution explicitSuccessorOfConsumedV1V2V3 '
    'sourceManifestSha256 executionArtifacts contractSha256 parentEvidenceSha256 parentRegistries parentTerminals '
    'billingPolicySha256 readinessSha256 operatorFactsSha256 readinessDirectory accountIds approvedAt expiresAt '
    'budgetBasis overallLimitUsd confirmedSpendUsd unresolvedReservationsUsd newCapUsd limits checks').split())
POLICY_KEYS = frozenset(('schemaVersion policy historicalPolicySha256 lastConfirmedSpendUsd '
    'lastConfirmationReceivedAt priorUnresolvedReservationsUsd retainedV5ReservationUsd retainedV5EvidenceSha256 '
    'retainedUnresolvedReservationsUsd currentSpendVerified additionalExternalUsage allPendingIncluded '
    'newPaidExecutionApproved').split())
CHECKS = frozenset(('currentPricing testAccounts executionArtifactIdentity sourceAccessibility '
    'sharedTransportMockVerified usageDiagnosticMockVerified').split())
ORDER = ('A1', 'A3', 'A4', 'A2', 'A5', 'B1', 'B3', 'B2', 'B4', 'C1', 'D1')
require, sha, digest, read = V.require, V.P.sha, V.digest, V.read


def read_map(path):
    """Large local hash maps only; keep the frozen 150k artifact reader unchanged."""
    require(path.stat().st_size <= 4 * 1024 * 1024, 'V6_LOCAL_MAP_BOUND')
    return json.loads(path.read_text(encoding='utf-8'))


def fixed(root, rel):
    require(type(rel) is str and rel and '\\' not in rel and ':' not in rel
            and not rel.startswith('/') and all(p not in ('', '.', '..') for p in rel.split('/')),
            'V6_RELATIVE_ALLOWLIST_PATH')
    path = root / rel
    require(root.is_absolute() and root == root.resolve() and path == path.resolve(), 'V6_CANONICAL_NO_REDIRECT')
    # resolve() can hide a link to the same destination; explicitly reject every existing component.
    for p in (root, *root.parents, path, *path.parents):
        require(not p.is_symlink() and not (hasattr(p, 'is_junction') and p.is_junction()), 'V6_NO_LINKS')
    return path


def synthetic_folder(folder):
    require(isinstance(folder, Path) and folder.is_absolute() and folder == folder.resolve()
            and folder.parent == fixed(ROOT, OFFLINE)
            and re.fullmatch('[a-f0-9]{32}', folder.name) is not None, 'V6_EXCLUSIVE_SYNTHETIC_FOLDER')
    fixed(ROOT, OFFLINE + '/' + folder.name)


def actual_entry(*args, **kwargs):
    """Fail before IO. This implementation carries no read/paid activation capability."""
    raise V.P.PreparationError('V6_ACTUAL_CONNECTION_NOT_IMPLEMENTED_NOT_AUTHORIZED')


def exclusive_synthetic_claim(folder, *, fail_after_create=False):
    """Race primitive only in the synthetic allowlist, never registry-v4/readiness/paid."""
    synthetic_folder(folder)
    try:
        folder.mkdir(parents=True, exist_ok=False)
        if fail_after_create: raise OSError('SYNTHETIC_INJECTED_FAILURE')
        V.B.ledger.durable(folder / 'synthetic.lock', dict(scope=SCOPE, syntheticOnly=True,
            state='SYNTHETIC_NO_ACTUAL_CLAIM', owner=uuid.uuid4().hex))
    except OSError: raise V.P.PreparationError('V6_SYNTHETIC_CONSUMED_NO_RESUME') from None


def _schema(value, keys):
    require(type(value) is dict and set(value) == keys and type(value['schemaVersion']) is int
            and value['schemaVersion'] == 1, 'V6_EXACT_SCHEMA')


def _sha(value):
    require(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None, 'V6_SHA_REQUIRED')


def _exact(value, expected):
    require(type(value) is type(expected), 'V6_EXACT_TYPE')
    if type(expected) is dict:
        require(set(value) == set(expected), 'V6_EXACT_KEYS')
        for k in expected: _exact(value[k], expected[k])
    elif type(expected) is list:
        require(len(value) == len(expected), 'V6_EXACT_LIST')
        for a, b in zip(value, expected): _exact(a, b)
    else: require(value == expected, 'V6_EXACT_VALUE')


def validity(value, current):
    require(type(current) is datetime and current.tzinfo is not None, 'V6_CURRENT_TIMEZONE')
    try:
        require(type(value['approvedAt']) is str and type(value['expiresAt']) is str, 'V6_TIME_TYPE')
        start, end = (datetime.fromisoformat(value[k]) for k in ('approvedAt', 'expiresAt'))
        require(start.tzinfo is not None and end.tzinfo is not None
                and start <= current < end and 0 < (end - start).total_seconds() <= 1800, 'V6_APPROVAL_EXPIRED')
    except (ValueError, TypeError): raise V.P.PreparationError('V6_APPROVAL_TIME') from None


def validate_document(value, expected, *, paid=False, current=None):
    """Pure validation against a caller's public context; passing never activates anything."""
    _schema(value, PAID_KEYS if paid else READ_KEYS)
    _exact(value['scope'], SCOPE if paid else READONLY)
    require(value['explicitPaidExecution' if paid else 'explicitReadOnly'] is True, 'V6_EXPLICIT_APPROVAL_REQUIRED')
    validity(value, current or datetime.now(timezone.utc))
    common = ('sourceManifestSha256', 'executionArtifacts', 'contractSha256', 'parentEvidenceSha256', 'billingPolicySha256')
    require(type(value['executionArtifacts']) is dict and set(value['executionArtifacts']) == {'working', 'eclipse'}, 'V6_BOTH_ARTIFACTS')
    for h in value['executionArtifacts'].values(): _sha(h)
    require(value['sourceManifestSha256'] == value['executionArtifacts']['working'], 'V6_WORKING_MANIFEST')
    for k in common:
        _exact(value[k], expected[k])
        if k != 'executionArtifacts': _sha(value[k])
    if not paid:
        for k, n in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)): _exact(value[k], n)
        return
    require(value['explicitSuccessorOfConsumedV1V2V3'] is True, 'V6_THREE_CONSUMED_PARENTS')
    for k in ('parentRegistries', 'parentTerminals', 'readinessSha256', 'operatorFactsSha256'):
        _exact(value[k], expected[k])
    for k in ('readinessSha256', 'operatorFactsSha256'): _sha(value[k])
    for k in ('parentRegistries', 'parentTerminals'):
        require(set(value[k]) == {'v1', 'v2', 'v3'}, 'V6_EXACT_PARENT_SET')
    _exact(value['accountIds'], [16, 17]); _exact(value['limits'], V.LIMITS)
    _exact(value['readinessDirectory'], FRESH)
    _exact(value['checks'], {k: 'READY' for k in CHECKS})
    for k, n in (('overallLimitUsd', '5.00'), ('confirmedSpendUsd', '0.95'),
                 ('unresolvedReservationsUsd', '0.87'), ('newCapUsd', '1.50'),
                 ('budgetBasis', 'USER_SELECTED_HISTORICAL_WITH_UNRESOLVED')): _exact(value[k], n)
    require(Decimal(value['confirmedSpendUsd']) + Decimal(value['unresolvedReservationsUsd'])
            + Decimal(value['newCapUsd']) <= Decimal(value['overallLimitUsd']), 'V6_BUDGET')


def parent_evidence():
    """Pinned historical exact set; no V5 known_runs/check invoked after a successor exists."""
    baseline = fixed(CANONICAL, PARENT_BASELINE)
    require(sha(baseline) == PARENT_BASELINE_SHA, 'V6_HISTORICAL_PIN_CHANGED')
    prior = read_map(baseline)['priorEvidence']
    pins = {**prior['oldParents']['files'], **prior['actualNewEvidenceSha256']}
    require(len(pins) == 107, 'V6_PARENT_107')
    groups = {}
    for name, h in pins.items():
        member = fixed(CANONICAL, Path(name).relative_to(CANONICAL).as_posix())
        require(sha(member) == h, 'V6_PARENT_DRIFT')
        groups.setdefault(member.relative_to(CANONICAL).parts[1], set()).add(member)
    require(len(groups) == 10, 'V6_PARENT_10_FOLDERS')
    for name, members in groups.items():
        actual = {p for p in fixed(CANONICAL, 'target/' + name).rglob('*') if p.is_file()}
        require(actual == members, 'V6_PARENT_EXACT_SET')
    registries, terminals = {}, {}
    scopes = ('EXTERNAL_RESEARCH_RECHECK_V3', 'EXTERNAL_RESEARCH_DIAGNOSTIC_V4', V.SCOPE)
    runs = ('external-research-recheck-v3-approved-v1', 'external-research-diagnostic-v4-approved-v1',
            'external-research-followup-v5-approved-v1')
    for i, (scope, run) in enumerate(zip(scopes, runs), 1):
        lockpath = fixed(CANONICAL, f'target/external-integration-paid-registry-v{i}/successor.lock')
        lock = read(lockpath); folder = fixed(CANONICAL, 'target/' + run)
        binding, owner = read(folder / 'activation-binding.json'), read(folder / 'run.lock')
        require(lock['scope'] == scope and lock['state'] == 'CONSUMED_NO_RESUME'
                and lock['canonicalRunPath'] == 'target/' + run
                and lock['launchId'] == binding['launchId'] and lock['approvalSha256'] == binding['approvalSha256']
                and binding['owner'] == owner['owner'] and owner['scope'] == scope
                and owner['state'] == 'CLAIMED_NO_REQUESTS', 'V6_PARENT_OWNER_BINDING')
        require(set(owner) == ({'owner', 'scope', 'state', 'syntheticOnly'} if i == 3 else {'owner', 'scope', 'state'})
                and (i != 3 or owner['syntheticOnly'] is False), 'V6_PARENT_LOCK_SHAPE')
        head = '0' * 64; rows = []
        for n, line in enumerate((folder / 'journal.jsonl').read_text(encoding='utf-8').splitlines()):
            row = V.B.decode(line)
            require(row['sequence'] == n and row['previousSha256'] == head, 'V6_PARENT_CHAIN')
            head = digest(row); rows.append(row)
        row = rows[-1]
        require(row['stage'] in {'REMOTE_OUTCOME_UNKNOWN', 'STOPPED_REVIEW_REQUIRED'}, 'V6_PARENT_TERMINAL')
        registries['v' + str(i)] = dict(launchId=lock['launchId'], sha256=sha(lockpath), approvalSha256=lock['approvalSha256'])
        terminals['v' + str(i)] = {k: row[k] for k in ('stage', 'scenario', 'reservedUsd')}
        terminals['v' + str(i)]['journalSha256'] = sha(folder / 'journal.jsonl')
    require(terminals['v3']['reservedUsd'] == '0.02' and terminals['v3']['stage'] == 'REMOTE_OUTCOME_UNKNOWN', 'V6_V5_RETAINED')
    return dict(files=pins, parentRegistries=registries, parentTerminals=terminals)


def policy(parent):
    require(sha(fixed(CANONICAL, V.POLICY_PATH)) == V.POLICY_SHA, 'V6_HISTORICAL_POLICY')
    old = read(CANONICAL / V.POLICY_PATH)
    require(old['lastConfirmedSpendUsd'] == '0.95' and old['retainedUnresolvedReservationsUsd'] == '0.85'
            and old['currentSpendVerified'] is False and old['newPaidExecutionApproved'] is False, 'V6_HISTORICAL_BASIS')
    result = dict(schemaVersion=1, policy=V.POLICY, historicalPolicySha256=V.POLICY_SHA,
        lastConfirmedSpendUsd='0.95', lastConfirmationReceivedAt=old['lastConfirmationReceivedAt'],
        priorUnresolvedReservationsUsd='0.85', retainedV5ReservationUsd='0.02',
        retainedV5EvidenceSha256=parent['parentTerminals']['v3']['journalSha256'],
        retainedUnresolvedReservationsUsd='0.87', currentSpendVerified=False,
        additionalExternalUsage='UNVERIFIED', allPendingIncluded='UNVERIFIED', newPaidExecutionApproved=False)
    _schema(result, POLICY_KEYS)
    return result


def _new_or_equal(path, value):
    if path.exists(): _exact(read_map(path), value)
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        V.B.ledger.durable(path, value)


def snapshot(root):
    require(root in (CANONICAL, ECLIPSE), 'V6_CHECKOUT')
    parent = parent_evidence()
    require(all(not fixed(r, rel).exists() for r in (CANONICAL, ECLIPSE)
                for rel in (REGISTRY, PAID, FRESH)), 'V6_ACTUAL_PATHS_MUST_REMAIN_ABSENT')
    allowed = {'external-integration-paid-registry-v1', 'external-integration-paid-registry-v2',
               'external-integration-paid-registry-v3', 'external-integration-authorized-v1',
               'external-research-recheck-v3-approved-v1', 'external-research-diagnostic-v4-approved-v1',
               'external-research-followup-v5-approved-v1'}
    for pattern in ('external-integration-paid-registry-*', 'external-research-*-approved-*', 'external-integration-authorized-*'):
        require(all(p.name in allowed for p in (CANONICAL / 'target').glob(pattern)), 'V6_UNREVIEWED_SUCCESSOR')
    inherited_path = fixed(root, V.BASE + '/' + V.MANIFEST)
    historical = read_map(CANONICAL / PARENT_BASELINE)['sha256']
    require(sha(inherited_path) == historical[str(inherited_path)], 'V6_OLD_MANIFEST_CHANGED')
    inherited = read(inherited_path)
    # Validate frozen pins as bytes, without invoking old approval authority or recompiling.
    sources = dict(inherited['sourceSha256']); bytecode = dict(inherited['bytecodeSha256'])
    for mapping in (sources, bytecode):
        for rel, h in mapping.items(): require(sha(fixed(root, rel)) == h, 'V6_FROZEN_INPUT_CHANGED')
    sources[V.BASE + '/' + V.MANIFEST] = sha(inherited_path)
    for rel in FILES + ('scripts/external_usage_contract_diagnostics.py', 'scripts/external_usage_offline_boundary.py',
                        'scripts/external_usage_offline_session.py', 'scripts/test_external_usage_contract_diagnostics.py',
                        'scripts/test_external_usage_offline_boundary.py', 'scripts/test_external_usage_offline_session.py'):
        sources[rel] = sha(fixed(root, rel))
    cp_path = fixed(root, WORK + '/classpath.json'); cp = read(cp_path)
    require(type(cp) is list and len(cp) > 3 and len({v['path'] for v in cp}) == len(cp), 'V6_CLASSPATH_ORDER')
    require([v['path'] for v in cp[:3]] == [str(root / WORK / 'classes'), str(root / 'target/test-classes'), str(root / 'target/classes')], 'V6_CLASSPATH_HEAD')
    jars = [p for p in (CANONICAL / 'target/external-v2-approved-preflight-20261202/classpath.txt').read_text().strip().split(';') if p.endswith('.jar')]
    jars.append('C:/Users/jaehyeon/.m2/repository/org/junit/platform/junit-platform-launcher/6.0.1/junit-platform-launcher-6.0.1.jar')
    require([Path(v['path']) for v in cp[3:]] == [Path(p) for p in jars], 'V6_EXACT_JAR_ORDER')
    for item in cp:
        require(type(item) is dict and set(item) == {'path', 'sha256'}, 'V6_CLASSPATH_FIELDS')
        p = Path(item['path']); require(p.is_absolute() and p == p.resolve(), 'V6_CLASSPATH_CANONICAL')
        if p.is_dir():
            files = {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()}
            require(files and digest(files) == item['sha256'], 'V6_CLASS_DIRECTORY_CHANGED')
            for rel, h in files.items(): bytecode[p.relative_to(root).as_posix() + '/' + rel] = h
        else:
            require(p.suffix == '.jar' and sha(p) == item['sha256'], 'V6_JAR_CHANGED')
    result_files = ('python-result.json', 'java-result.json')
    results = {rel: sha(fixed(root, WORK + '/' + rel)) for rel in result_files}
    for rel in result_files:
        result = read(root / WORK / rel)
        require(result['failed'] == 0 and result['errors'] == 0 and result['skipped'] == 0 and result['passed'] > 0, 'V6_TESTS_NOT_PASS')
    race = read(fixed(root, WORK + '/process-race.json'))
    _exact(race, dict(status='PASS_SYNTHETIC_PROCESS_RACE', workers=4, winners=1, rejected=3,
                      syntheticOnly=True, newActualClaims=0))
    results['process-race.json'] = sha(root / WORK / 'process-race.json')
    # All exact pin maps and classpath bytes are themselves in the source map.
    for rel in (WORK + '/classpath.json', WORK + '/run_java.py', WORK + '/run_offline.py', WORK + '/V6JUnit.java',
                WORK + '/process_race.py', WORK + '/check_preparation.py'):
        sources[rel] = sha(fixed(root, rel))
    result = dict(schemaVersion=1, scope=SCOPE, checkoutId='WORKING' if root == CANONICAL else 'ECLIPSE',
        status='PREPARED_NOT_APPROVED', liveReady=False, paidExecutionApproved=False, scenarioOrder=list(ORDER),
        sourceSha256=sources, bytecodeSha256=bytecode, classpathSha256=digest(cp),
        parentEvidenceSha256=digest(parent), parentRegistries=parent['parentRegistries'], parentTerminals=parent['parentTerminals'],
        historicalPolicySha256=V.POLICY_SHA, billingPolicySha256=sha(fixed(root, POLICY_PATH)),
        contractSha256=sha(root / CONTRACT), limits=dict(V.LIMITS), offlineResultsSha256=digest(results))
    _schema(result, PREPARED_KEYS)
    _exact(read(root / POLICY_PATH), policy(parent))
    return result


def prepare(root=ROOT):
    parent = parent_evidence()
    _new_or_equal(fixed(root, POLICY_PATH), policy(parent))
    value = snapshot(root)
    _new_or_equal(fixed(root, BASE + '/' + MANIFEST), value)
    return value


def check(root=ROOT):
    _exact(read_map(fixed(root, BASE + '/' + MANIFEST)), snapshot(root))


def artifacts():
    result = {}
    for name, root in (('working', CANONICAL), ('eclipse', ECLIPSE)):
        check(root); result[name] = sha(root / BASE / MANIFEST)
    return result
