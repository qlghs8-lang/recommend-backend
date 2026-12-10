"""Local preparation of code-only V6 operational implementation. No activation on default."""
from pathlib import Path
import external_research_usage_v6_completion as C

G = C.G
ROOT, CANONICAL, ECLIPSE = C.ROOT, C.CANONICAL, C.ECLIPSE
SCOPE, READONLY, REGISTRY, PAID, FRESH = C.SCOPE, C.READONLY, C.REGISTRY, C.PAID, C.FRESH
WORK = 'target/external-research-usage-v6-operational-work-20261203'
BASE = 'target/external-research-usage-v6-operational-preparation-20261203'
MANIFEST = 'prepared-v1.json'
OFFLINE = 'target/external-research-usage-v6-operational-offline-v1'
CONTRACT = 'docs/AI_EXTERNAL_RESEARCH_USAGE_V6_OPERATIONAL_CODE_2026-12-03.md'
FILES = ('scripts/external_research_usage_v6_operational.py', 'scripts/external_research_usage_v6_activation.py',
         'scripts/external_research_usage_v6_connected.py', 'scripts/test_external_research_usage_v6_activation.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6ConnectedCheck.java',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV6ConnectedTest.java', CONTRACT)
FROZEN = dict(working='b440f7b523d0f4ecfd02ec3bdf63af6573a4605217018b23f6cfcc63e4611e6f',
              eclipse='3badbd16bebfe2fd47b0cd44b2dd91aaca73bef459aa738c84c0da894072d2d2')
HELPERS = ('run_java.py', 'run_offline.py', 'ConnectedJUnit.java', 'process_race.py', 'check_preparation.py')
require, sha, digest, read, read_map, fixed = C.require, C.sha, C.digest, C.read, C.read_map, C.fixed


def synthetic_folder(folder):
    require(isinstance(folder, Path) and folder.is_absolute() and folder == folder.resolve()
            and folder.parent == fixed(ROOT, OFFLINE) and C.re.fullmatch('[a-f0-9]{32}', folder.name), 'V6_CONNECTED_SYNTHETIC_FOLDER')
    fixed(ROOT, OFFLINE + '/' + folder.name)


def classpath(root=ROOT):
    return [root / WORK / 'classes', root / C.WORK / 'isolated-tests', root / C.WORK / 'isolated-app'] + C.jars()


def snapshot(root=ROOT, *, _prior=None):
    require(root in (CANONICAL,ECLIPSE) and root==root.resolve(), 'V6_CONNECTED_KNOWN_CHECKOUT')
    require((_prior if _prior is not None else C.artifacts()) == FROZEN, 'V6_PRIOR_ISOLATED_PREPARATIONS_CHANGED')
    # Those exact manifests have just been fully checked; do not hash the same base a third time.
    value = read_map(fixed(root, C.BASE + '/' + C.MANIFEST))
    sources = dict(value['sourceSha256']); bytecode = dict(value['bytecodeSha256'])
    for rel in FILES + (C.BASE + '/' + C.MANIFEST, WORK + '/classpath.json', *(WORK + '/' + h for h in HELPERS)):
        sources[rel] = sha(fixed(root, rel))
    driver = fixed(root, WORK + '/classes'); compiled = C.class_files(driver)
    require({'com/example/recommend/chat/config/ExternalResearchUsageV6ConnectedCheck.class',
             'com/example/recommend/chat/config/ExternalResearchUsageV6ConnectedTest.class', 'ConnectedJUnit.class'} <= set(compiled),
             'V6_CONNECTED_DRIVER_REQUIRED')
    bytecode.update({WORK + '/classes/' + name: h for name, h in compiled.items()})
    expected = []
    for p in classpath(root):
        require(p == p.resolve() and not p.is_symlink(), 'V6_CONNECTED_CLASSPATH_REDIRECT')
        files = {q.relative_to(p).as_posix(): sha(q) for q in p.rglob('*') if q.is_file()} if p.is_dir() else None
        expected.append(dict(path=str(p), sha256=digest(files) if files is not None else sha(p)))
    G._exact(read(fixed(root, WORK + '/classpath.json')), expected)
    results = {}
    for rel in ('python-result.json', 'java-result.json', 'process-race.json'):
        report = read(fixed(root, WORK + '/' + rel))
        if rel == 'process-race.json': require(report['syntheticOnly'] is True and report['winners'] == 1 and report['rejected'] == 3, 'V6_RACE_NOT_PASS')
        else: require(report['passed'] > 0 and report['failed'] == report['errors'] == report['skipped'] == 0, 'V6_CONNECTED_TESTS_NOT_PASS')
        results[rel] = sha(root / WORK / rel)
    value.update(sourceSha256=sources, bytecodeSha256=bytecode, classpathSha256=digest(expected),
                 contractSha256=sha(root / CONTRACT), offlineResultsSha256=digest(results))
    G._schema(value, G.PREPARED_KEYS)
    return value


def prepare(root=ROOT):
    C.known_runs(CANONICAL)
    require(not fixed(CANONICAL, REGISTRY).exists() and not fixed(CANONICAL, PAID).exists(), 'V6_CONSUMED_NO_REPIN')
    value = snapshot(root); G._new_or_equal(fixed(root, BASE + '/' + MANIFEST), value)
    return value


def check(root=ROOT):
    G._exact(read_map(fixed(root, BASE + '/' + MANIFEST)), snapshot(root))


def artifacts():
    prior = C.artifacts()
    result = {}
    for name, root in (('working', CANONICAL), ('eclipse', ECLIPSE)):
        G._exact(read_map(fixed(root, BASE + '/' + MANIFEST)), snapshot(root, _prior=prior))
        result[name] = sha(root / BASE / MANIFEST)
    return result
