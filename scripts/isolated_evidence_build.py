"""Opt-in local javac build and exclusive evidence seal; never an execution grant.

Only public, fixed-profile inputs are read. No Maven resolution, application
launcher, legacy authority, credentials or provider client is imported.
"""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import stat
import subprocess
import time
import uuid

import isolated_evidence_contract as C

ROOT = Path(__file__).resolve().parents[1]
CHECKOUTS = {Path('C:/Users/jaehyeon/recommend-backend'): 'WORKING',
             Path('C:/Users/jaehyeon/eclipse-workspace/recommend'): 'ECLIPSE'}
JDK = Path('C:/Program Files/Eclipse Adoptium/jdk-17.0.17.10-hotspot')
M2 = Path('C:/Users/jaehyeon/.m2/repository')
WORK = 'target/isolated-evidence-build-20261206'
PLAN = 'scripts/isolated_evidence_build_plan.json'
SCOPE = 'ISOLATED_JAVAC_BUILD_V1'
PROCESSOR = 'org/projectlombok/lombok/1.18.42/lombok-1.18.42.jar'
RESOURCE = 'chat/title-boundary-v1.json'
PYTHON_INPUTS = ('scripts/isolated_evidence_contract.py', 'scripts/isolated_evidence_build.py')
OPTIONS = C.FLAGS + ['-implicit:none', '-processor', 'lombok.launch.AnnotationProcessorHider$AnnotationProcessor']
OWNER = dict(scope=SCOPE, purpose='LOCAL_COMPILE_EVIDENCE_ONLY', executionAuthority='NONE')


class Rejected(ValueError):
    pass


def need(ok):
    if not ok:
        raise Rejected('ISOLATED_BUILD_REJECTED')


def safe(path):
    # Reject junctions/symlinks, including parents of a not-yet-created file.
    need(path.is_absolute() and path == path.resolve())
    for part in (path, *path.parents):
        if part.exists() or part.is_symlink():
            info = part.lstat()
            need(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400)
    return path


def tree(root, *, maximum=6000, expected=None):
    safe(root);need(root.is_dir())
    found = {}; seen = set(); pending = [(root, 0)]; nodes = 0
    while pending:
        directory, depth = pending.pop();need(depth <= 32)
        with os.scandir(directory) as entries:
            for entry in entries:
                nodes += 1;need(nodes <= maximum)
                path = safe(Path(entry.path));name = path.relative_to(root).as_posix()
                C._name(name, Path(name).suffix)
                need(name.casefold() not in seen);seen.add(name.casefold())
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    if expected is not None:
                        need(any(n.startswith(name+'/') for n in expected))
                    pending.append((path, depth + 1))
                else:
                    need(stat.S_ISREG(info.st_mode));found[name] = path
    return dict(sorted(found.items()))


def hashes(paths, limit, total_limit):
    result = {};total = 0
    for name, path in paths.items():
        safe(path);need(path.is_file());h = hashlib.sha256();size = 0
        with path.open('rb') as source:
            while chunk := source.read(1024 * 1024):
                size += len(chunk);total += len(chunk)
                need(size <= limit and total <= total_limit);h.update(chunk)
        need(size > 0);result[name] = h.hexdigest()
    return result


def read(path, cap=C.MAX_RAW):
    safe(path)
    with path.open('rb') as source:
        raw = source.read(cap + 1)
    need(0 < len(raw) <= cap);return raw


def write(path, raw):
    safe(path);path.parent.mkdir(parents=True, exist_ok=True);safe(path.parent)
    with path.open('xb') as out:
        out.write(raw);out.flush();os.fsync(out.fileno())


def parse_plan(raw, expected):
    C.hex_value(expected);need(C.sha(raw) == expected)
    p = C._decode(raw);need(raw == C.encode(p))
    C.schema(p, ('schemaVersion', 'scope', 'sourcePolicy', 'resources', 'processor', 'dependencies', 'jdkFiles'))
    C.exact(p['schemaVersion'], 1);C.exact(p['scope'], SCOPE)
    C.exact(p['sourcePolicy'], 'ALL_MAIN_JAVA_PLUS_POM_AND_BUILD_VALIDATORS')
    C.exact(p['resources'], [RESOURCE]);C.exact(p['processor'], PROCESSOR)
    C._map(p['jdkFiles'], '', 2048)
    need({'bin/java.exe', 'bin/javac.exe', 'lib/modules', 'lib/ct.sym', 'release'} <= set(p['jdkFiles']))
    need(type(p['dependencies']) is list and 0 < len(p['dependencies']) <= 256)
    seen = set()
    for item in p['dependencies']:
        C.schema(item, ('name', 'sha256'));C._name(item['name'], '.jar');C.hex_value(item['sha256'])
        need(item['name'].casefold() not in seen);seen.add(item['name'].casefold())
    need(PROCESSOR in seen)
    return p


def source_paths(root):
    main = tree(root/'src/main/java')
    need(0 < len(main) <= 1000 and all(name.endswith('.java') for name in main))
    return {**{'src/main/java/'+n: p for n, p in main.items()},
            **{n: root/n for n in ('pom.xml', *PYTHON_INPUTS)}}


def capture(root, plan):
    sources = hashes(source_paths(root), C.CAPS['source'], C.MAX_TOTAL)
    jars = {d['name']: M2/d['name'] for d in plan['dependencies']}
    need(hashes(jars, C.CAPS['dependencies'], C.MAX_TOTAL) == {d['name']: d['sha256'] for d in plan['dependencies']})
    tools = hashes(tree(JDK), 256*1024*1024, 1024*1024*1024)
    need(tools == plan['jdkFiles'])
    resources = hashes({n: root/'src/test/resources'/n for n in plan['resources']}, C.CAPS['resources'], C.MAX_TOTAL)
    return dict(sources=sources, resources=resources, jdkSha256=C.sha(C.encode(tools)))


def environment():
    # In particular exclude JAVA_TOOL_OPTIONS, JDK_JAVA_OPTIONS and CLASSPATH.
    return {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'TEMP', 'TMP') if k in os.environ}


def git_excluded(root, additional_paths=()):
    # Resolve git before removing PATH; no shell and no credential-capable command.
    import shutil
    git = shutil.which('git');need(git is not None)
    kwargs = dict(cwd=root, env=environment(), capture_output=True, timeout=10, check=False)
    tracked = subprocess.run([git, 'ls-files', '--', '.ai-evidence'], **kwargs)
    need(tracked.returncode == 0 and not tracked.stdout)
    paths = ['.ai-evidence/owner.json', '.ai-evidence/staging/probe/input.java', '.ai-evidence/releases/probe/manifest.json', *additional_paths]
    ignored = subprocess.run([git, 'check-ignore', '--no-index', '--stdin'], input=('\n'.join(paths)+'\n').encode(), **kwargs)
    need(ignored.returncode == 0 and ignored.stdout.decode().splitlines() == paths)


@contextmanager
def owned_store(root):
    git_excluded(root)
    store = safe(root/'.ai-evidence')
    if not store.exists():
        store.mkdir();write(store/'owner.json', C.encode({**OWNER, 'checkout': CHECKOUTS[root]}))
    C.exact(C._decode(read(store/'owner.json')), {**OWNER, 'checkout': CHECKOUTS[root]})
    token = uuid.uuid4().hex.encode('ascii');lock = store/'writer.lock'
    write(lock, token)  # A second writer fails; a crash leaves a visible stale lock.
    try:
        for name in ('staging', 'releases'):
            safe(store/name).mkdir(exist_ok=True);safe(store/name)
        need({p.name for p in store.iterdir()} == {'owner.json', 'writer.lock', 'staging', 'releases'})
        yield store
    finally:
        # Never remove somebody else's lock or any partial build directory.
        if read(lock) == token:
            lock.unlink()


def copy_checked(source, destination, digest, limit):
    raw = read(source, limit);need(C.sha(raw) == digest);write(destination, raw)


def command_args(value):
    cp = os.pathsep.join('dependencies/'+d['name'] for d in value['dependencies'])
    return OPTIONS + ['-processorpath', 'dependencies/'+PROCESSOR,
                      '-sourcepath', 'inputs/src/main/java', '-classpath', cp, '-d', 'classes'] + [
        'inputs/'+n for n in sorted(value['sources']) if n.startswith('src/main/java/')]


def argfile(args):
    need(all('\n' not in v and '\r' not in v and '"' not in v and '\\' not in v for v in args))
    return ('\n'.join('"'+v+'"' for v in args)+'\n').encode('utf-8')


def compile_java(stage):
    started = time.monotonic()
    try:
        result = subprocess.run([str(JDK/'bin/javac.exe'), '@javac.args'], cwd=stage,
                                env=environment(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                timeout=120, check=False)
    except subprocess.TimeoutExpired:
        raise Rejected('ISOLATED_BUILD_COMPILER_TIMEOUT') from None
    need(result.returncode == 0)
    return round(time.monotonic()-started, 3)


def expected_files(value, plan_raw, receipt_raw, manifest_raw, args_raw):
    result = {**{'inputs/'+n: h for n, h in value['sources'].items()},
              **{'classes/'+n: h for n, h in value['classes'].items()},
              **{'resources/'+n: h for n, h in value['resources'].items()},
              **{'dependencies/'+d['name']: d['sha256'] for d in value['dependencies']}}
    result.update({'build-plan.json': C.sha(plan_raw), 'receipt.json': C.sha(receipt_raw),
                   'manifest.json': C.sha(manifest_raw), 'javac.args': C.sha(args_raw)})
    return result


def check_snapshot(directory, value, expected):
    paths = tree(directory, expected=expected)
    need(set(paths) == set(expected))
    actual = hashes(paths, C.CAPS['dependencies'], C.MAX_TOTAL);need(actual == expected)
    for name in value['classes']:
        header = read(directory/'classes'/name, C.CAPS['classes'])[:8]
        need(len(header) == 8 and header[:4] == b'\xca\xfe\xba\xbe' and int.from_bytes(header[6:8], 'big') == 61)


def build(plan_raw, expected_plan_sha256, *, enabled=False):
    need(enabled is True)
    phase = 'INPUTS'
    try:
        need(ROOT in CHECKOUTS);plan = parse_plan(plan_raw, expected_plan_sha256)
        before = capture(ROOT, plan)
        phase = 'STORE'
        with owned_store(ROOT) as store:
            stage = safe(store/'staging'/uuid.uuid4().hex);stage.mkdir()
            (stage/'classes').mkdir()
            for name, digest in before['sources'].items():
                copy_checked(ROOT/name, stage/'inputs'/name, digest, C.CAPS['source'])
            for d in plan['dependencies']:
                copy_checked(M2/d['name'], stage/'dependencies'/d['name'], d['sha256'], C.CAPS['dependencies'])
            for name, digest in before['resources'].items():
                copy_checked(ROOT/'src/test/resources'/name, stage/'resources'/name, digest, C.CAPS['resources'])
            need(capture(ROOT, plan) == before)
            args_raw = argfile(command_args(dict(sources=before['sources'], dependencies=plan['dependencies'])))
            write(stage/'javac.args', args_raw)
            phase = 'COMPILER';elapsed = compile_java(stage)
            need(capture(ROOT, plan) == before)
            classes = hashes(tree(stage/'classes'), C.CAPS['classes'], C.MAX_TOTAL)
            tool_sha = before['jdkSha256']
            value = dict(schemaVersion=1, scope=C.SCOPE, storagePolicy='CONTENT_ADDRESSED_OUTSIDE_IDE_AND_TARGET',
                checkout=CHECKOUTS[ROOT], validatorSha256=before['sources'][PYTHON_INPUTS[0]],
                sources=before['sources'], classes=classes, resources=before['resources'], dependencies=plan['dependencies'],
                build=dict(jdkMajor=17, compilerSha256=tool_sha, runtimeSha256=tool_sha, flags=list(C.FLAGS),
                           entryPoint='com.example.recommend.RecommendApplication', inputsBeforeSha256='', inputsAfterSha256=''),
                historicalLineage=dict(C.HISTORY), authorization=dict(C.AUTHORIZATION))
            digest = C.build_input_digest(value)
            value['build'].update(inputsBeforeSha256=digest, inputsAfterSha256=digest)
            raw = C.encode(value);identity = C.sha(raw);C._manifest(raw, identity, CHECKOUTS[ROOT])
            receipt = dict(schemaVersion=1, scope=SCOPE, manifestSha256=identity, planSha256=expected_plan_sha256,
                           writerSha256=before['sources'][PYTHON_INPUTS[1]], javacArgsSha256=C.sha(args_raw),
                           outcome='JAVAC_EXIT_ZERO', inputCaptureBefore=before, inputCaptureAfter=before,
                           sourceProfile=plan['sourcePolicy'], effectiveOptions=OPTIONS,
                           executionAuthority='NONE', readAuthorized=False, paidExecutionApproved=False)
            receipt_raw = C.encode(receipt)
            for name, content in (('manifest.json', raw), ('build-plan.json', plan_raw), ('receipt.json', receipt_raw)):
                write(stage/name, content)
            phase = 'SEAL'
            expected = expected_files(value, plan_raw, receipt_raw, raw, args_raw)
            check_snapshot(stage, value, expected);need(capture(ROOT, plan) == before)
            destination = safe(ROOT/C.planned_location(identity));need(not destination.exists())
            need(stage.parent == store/'staging' and destination.parent == store/'releases')
            git_excluded(ROOT, [(directory/name).relative_to(ROOT).as_posix()
                                for directory in (stage, destination) for name in expected])
            C.exact(C._decode(read(store/'owner.json')), {**OWNER, 'checkout': CHECKOUTS[ROOT]})
            stage.rename(destination)  # Windows rename refuses an existing destination.
            check_snapshot(destination, value, expected)
            return dict(status='ISOLATED_JAVAC_BUILD_SEALED', manifestSha256=identity,
                        location=C.planned_location(identity), checkout=CHECKOUTS[ROOT],
                        mainSources=len(before['sources'])-3, classes=len(classes), dependencies=len(plan['dependencies']),
                        jdkFiles=len(plan['jdkFiles']), compilerElapsedSeconds=elapsed,
                        allMainJavaSetVerified=True, javacExitZeroObserved=True, dependencyResolutionVerified=False,
                        applicationStarted=False, executionAuthority='NONE', liveReady=False)
    except Exception as error:
        code = 'ISOLATED_BUILD_COMPILER_TIMEOUT' if str(error) == 'ISOLATED_BUILD_COMPILER_TIMEOUT' else 'ISOLATED_BUILD_'+phase
        raise Rejected(code) from None


def main():
    print('{"status":"ISOLATED_BUILD_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
