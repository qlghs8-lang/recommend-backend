"""V6 completion preparation: new isolated artifacts, never repins old preparations."""
from pathlib import Path
import json
import re
import uuid
import external_research_usage_v6_gate as G

ROOT, CANONICAL, ECLIPSE = G.ROOT, G.CANONICAL, G.ECLIPSE
SCOPE, READONLY, REGISTRY, PAID, FRESH = G.SCOPE, G.READONLY, G.REGISTRY, G.PAID, G.FRESH
WORK = 'target/external-research-usage-v6-completion-20261203'
BASE = 'target/external-research-usage-v6-completion-preparation-20261203'
MANIFEST = 'prepared-v1.json'
OFFLINE = 'target/external-research-usage-v6-completion-offline-v1'
CONTRACT = 'docs/AI_EXTERNAL_RESEARCH_USAGE_V6_COMPLETION_2026-12-03.md'
REFERENCE = WORK + '/baseline.json'
REFERENCE_SHA = '4cc35cdd2a1ee01f92c8d322aee1d5bcdf31b5745692f5fd9d42da1edf7f270e'
FILES = ('scripts/external_research_usage_v6_completion.py',
         'scripts/external_research_usage_v6_runtime.py', 'scripts/test_external_research_usage_v6_completion.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6RuntimeCheck.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6RuntimeTest.java', CONTRACT)
RESOURCES = {'src/test/resources/chat/external-integration-v2.json': 'isolated-tests/chat/external-integration-v2.json',
             'src/main/resources/catalog/metadata-search-v1.json': 'isolated-app/catalog/metadata-search-v1.json',
             'src/main/resources/redis/phone-verification.lua': 'isolated-app/redis/phone-verification.lua'}
HELPERS = ('run_java.py', 'run_offline.py', 'CompletionJUnit.java', 'process_race.py', 'check_preparation.py')
require, fixed, sha, digest, read, read_map = G.require, G.fixed, G.sha, G.digest, G.read, G.read_map


def reference():
    path = fixed(CANONICAL, REFERENCE)
    require(sha(path) == REFERENCE_SHA, 'V6_COMPLETION_BASELINE_CHANGED')
    return read_map(path)


def class_files(path):
    return {p.relative_to(path).as_posix(): sha(p) for p in path.rglob('*.class')}


def synthetic_folder(folder):
    require(isinstance(folder, Path) and folder.is_absolute() and folder == folder.resolve()
            and folder.parent == fixed(ROOT, OFFLINE) and re.fullmatch('[a-f0-9]{32}', folder.name),
            'V6_COMPLETION_SYNTHETIC_FOLDER')
    fixed(ROOT, OFFLINE + '/' + folder.name)


def consume_synthetic(folder, fail_after_create=False):
    synthetic_folder(folder)
    try:
        folder.mkdir(parents=True, exist_ok=False)
        if fail_after_create: raise OSError('SYNTHETIC_INJECTED_FAILURE')
        G.V.B.ledger.durable(folder / 'synthetic.lock', dict(scope=SCOPE, syntheticOnly=True,
            state='SYNTHETIC_NO_ACTUAL_CLAIM', owner=uuid.uuid4().hex))
    except OSError: raise G.V.P.PreparationError('V6_SYNTHETIC_CONSUMED_NO_RESUME') from None


def runtime_origin():
    baseline = reference()['sha256']; result = {}
    # Old execution classes are verified against the task-start snapshot and V5's historic pins.
    old = read(CANONICAL / G.V.BASE / G.V.MANIFEST)
    for rel, h in old['bytecodeSha256'].items(): require(sha(fixed(CANONICAL, rel)) == h, 'V6_CANONICAL_HISTORIC_BYTECODE_DRIFT')
    for source, destination in (('target/classes', 'isolated-app'), ('target/test-classes', 'isolated-tests')):
        group = class_files(CANONICAL / source)
        require(group, 'V6_REFERENCE_CLASSES_REQUIRED')
        for rel, h in group.items():
            path = fixed(CANONICAL, source + '/' + rel)
            require(baseline[str(path)] == h, 'V6_REFERENCE_BYTECODE_CHANGED')
            result[destination + '/' + rel] = dict(source=source + '/' + rel, sha256=h)
    for source, destination in RESOURCES.items():
        result[destination] = dict(source=source, sha256=sha(fixed(CANONICAL, source)))
    return result


def stage_runtime(root=ROOT):
    require(root in (CANONICAL, ECLIPSE), 'V6_KNOWN_CHECKOUT')
    origin = runtime_origin()
    for rel, item in origin.items():
        target = fixed(root, WORK + '/' + rel)
        if target.exists(): require(sha(target) == item['sha256'], 'V6_ISOLATED_NO_REPIN')
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as out: out.write(fixed(CANONICAL, item['source']).read_bytes())
        require(sha(target) == item['sha256'], 'V6_ISOLATED_COPY_HASH')
    G._new_or_equal(fixed(root, WORK + '/runtime-origin.json'), origin)
    return origin


def jars():
    result = [p for p in (CANONICAL / 'target/external-v2-approved-preflight-20261202/classpath.txt').read_text().strip().split(';') if p.endswith('.jar')]
    result.append('C:/Users/jaehyeon/.m2/repository/org/junit/platform/junit-platform-launcher/6.0.1/junit-platform-launcher-6.0.1.jar')
    return [Path(p) for p in result]


def classpath(root=ROOT):
    return [root / WORK / n for n in ('classes', 'isolated-tests', 'isolated-app')] + jars()


def known_runs(root, claimed=False):
    allowed = {'external-integration-paid-registry-v1', 'external-integration-paid-registry-v2',
        'external-integration-paid-registry-v3', 'external-integration-authorized-v1',
        'external-research-recheck-v3-approved-v1', 'external-research-diagnostic-v4-approved-v1',
        'external-research-followup-v5-approved-v1'}
    if claimed: allowed |= {Path(REGISTRY).name, Path(PAID).name}
    for pattern in ('external-integration-paid-registry-*', 'external-research-*-approved-*', 'external-integration-authorized-*'):
        require(all(p.name in allowed for p in (root / 'target').glob(pattern)), 'V6_UNREVIEWED_SUCCESSOR')


def snapshot(root=ROOT):
    require(root in (CANONICAL, ECLIPSE), 'V6_KNOWN_CHECKOUT')
    parent = G.parent_evidence(); origin = runtime_origin()
    require(read_map(fixed(root, WORK + '/runtime-origin.json')) == origin, 'V6_ORIGIN_CHANGED')
    expected = set(origin)
    actual = {p.relative_to(root / WORK).as_posix() for n in ('isolated-tests', 'isolated-app')
              for p in fixed(root, WORK + '/' + n).rglob('*') if p.is_file()}
    require(actual == expected, 'V6_ISOLATED_EXACT_SET')
    bytecode = {}
    for rel, item in origin.items():
        require(sha(fixed(root, WORK + '/' + rel)) == item['sha256'], 'V6_ISOLATED_DRIFT')
        bytecode[WORK + '/' + rel] = item['sha256']
    driver = fixed(root, WORK + '/classes'); compiled = class_files(driver)
    require({'com/example/recommend/chat/config/ExternalResearchUsageV6RuntimeCheck.class',
             'com/example/recommend/chat/config/ExternalResearchUsageV6RuntimeTest.class', 'CompletionJUnit.class'} <= set(compiled), 'V6_COMPILED_DRIVER_REQUIRED')
    bytecode.update({WORK + '/classes/' + rel: h for rel, h in compiled.items()})
    cp = read(fixed(root, WORK + '/classpath.json'))
    expected_cp = []
    for p in classpath(root):
        require(p == p.resolve() and not p.is_symlink(), 'V6_CLASSPATH_NO_REDIRECT')
        files = {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()} if p.is_dir() else None
        expected_cp.append(dict(path=str(p), sha256=digest(files) if files is not None else sha(p)))
    G._exact(cp, expected_cp)
    old = read(root / G.V.BASE / G.V.MANIFEST)
    require(sha(root / G.V.BASE / G.V.MANIFEST) == reference()['sha256'][str(root / G.V.BASE / G.V.MANIFEST)], 'V6_OLD_PREPARATION_CHANGED')
    sources = dict(old['sourceSha256'])
    for rel, h in sources.items(): require(sha(fixed(root, rel)) == h, 'V6_FROZEN_SOURCE_CHANGED')
    # Old immutable V6 files, the original design, new inputs, resources and local helpers.
    for rel in set(G.FILES) | set(FILES) | set(RESOURCES) | {
        'scripts/external_usage_contract_diagnostics.py', 'scripts/external_usage_offline_boundary.py',
        'scripts/external_usage_offline_session.py', 'scripts/test_external_usage_contract_diagnostics.py',
        'scripts/test_external_usage_offline_boundary.py', 'scripts/test_external_usage_offline_session.py',
        G.CONTRACT, G.V.BASE + '/' + G.V.MANIFEST,
        WORK + '/runtime-origin.json', WORK + '/classpath.json', *(WORK + '/' + n for n in HELPERS)}:
        sources[rel] = sha(fixed(root, rel))
    results = {}
    for rel in ('python-result.json', 'java-result.json'):
        value = read(fixed(root, WORK + '/' + rel))
        require(value['passed'] > 0 and value['failed'] == value['errors'] == value['skipped'] == 0, 'V6_COMPLETION_TESTS_NOT_PASS')
        results[rel] = sha(root / WORK / rel)
    race = read(fixed(root, WORK + '/process-race.json'))
    require(race['syntheticOnly'] is True and race['winners'] == 1 and race['rejected'] == 3, 'V6_PROCESS_RACE_REQUIRED')
    results['process-race.json'] = sha(root / WORK / 'process-race.json')
    policy = G.policy(parent); G._exact(read(fixed(root, G.POLICY_PATH)), policy)
    value = dict(schemaVersion=1, scope=SCOPE, checkoutId='WORKING' if root == CANONICAL else 'ECLIPSE',
        status='PREPARED_NOT_APPROVED', liveReady=False, paidExecutionApproved=False, scenarioOrder=list(G.ORDER),
        sourceSha256=sources, bytecodeSha256=bytecode, classpathSha256=digest(cp), parentEvidenceSha256=digest(parent),
        parentRegistries=parent['parentRegistries'], parentTerminals=parent['parentTerminals'],
        historicalPolicySha256=G.V.POLICY_SHA, billingPolicySha256=sha(root / G.POLICY_PATH),
        contractSha256=sha(root / CONTRACT), limits=dict(G.V.LIMITS), offlineResultsSha256=digest(results))
    G._schema(value, G.PREPARED_KEYS)
    return value


def prepare(root=ROOT):
    known_runs(CANONICAL)
    require(not fixed(CANONICAL, REGISTRY).exists() and not fixed(CANONICAL, PAID).exists(), 'V6_ALREADY_CONSUMED')
    value = snapshot(root)
    G._new_or_equal(fixed(root, BASE + '/' + MANIFEST), value)
    return value


def check(root=ROOT):
    G._exact(read_map(fixed(root, BASE + '/' + MANIFEST)), snapshot(root))


def artifacts():
    result = {}
    for name, root in (('working', CANONICAL), ('eclipse', ECLIPSE)):
        check(root); result[name] = sha(root / BASE / MANIFEST)
    return result


if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage-isolated', action='store_true'); p.add_argument('--prepare', action='store_true'); p.add_argument('--check', action='store_true')
    a = p.parse_args()
    try:
        require(sum((a.stage_isolated, a.prepare, a.check)) <= 1, 'V6_ONE_LOCAL_ACTION')
        if a.stage_isolated: stage_runtime()
        elif a.prepare: prepare()
        elif a.check: check()
        else: print('{"status":"DISABLED_NO_ACTUAL_ENTRY"}')
    except Exception:
        print('{"status":"V6_COMPLETION_BLOCKED_DETAILS_WITHHELD"}'); raise SystemExit(2)
