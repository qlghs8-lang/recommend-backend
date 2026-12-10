"""Opt-in, read-only fresh review of one independently pinned local release.

Hash agreement and a matching compiler receipt are not execution authority or
proof that the compiler ran. No compiler, installer or legacy gate is called.
"""
import hashlib
import os
from pathlib import Path
import stat
import time

import isolated_evidence_contract as C
import isolated_evidence_build as B

ROOT = Path(__file__).resolve().parents[1]
WORK = 'target/isolated-evidence-review-20261206'
SCOPE = 'ISOLATED_EVIDENCE_FRESH_REVIEW_V1'
MAX_SECONDS = 120


class Rejected(ValueError):
    pass


def need(ok):
    if not ok:
        raise Rejected('ISOLATED_REVIEW_REJECTED')


def read(path, cap, check):
    check();B.safe(path);need(stat.S_ISREG(path.lstat().st_mode))
    with path.open('rb') as source:
        raw = source.read(cap+1)
    check();need(0 < len(raw) <= cap);return raw


def tree(root, check, *, expected=None):
    check();B.safe(root);need(root.is_dir())
    found = {};seen = set();pending = [(root, 0)];nodes = 0
    while pending:
        directory, depth = pending.pop();check();need(depth <= 32)
        with os.scandir(directory) as entries:
            for entry in entries:
                check();nodes += 1;need(nodes <= 6000)
                path = B.safe(Path(entry.path));name = path.relative_to(root).as_posix()
                C._name(name, Path(name).suffix);need(name.casefold() not in seen);seen.add(name.casefold())
                info = path.lstat()
                if stat.S_ISDIR(info.st_mode):
                    if expected is not None:
                        need(any(n.startswith(name+'/') for n in expected))
                    pending.append((path, depth+1))
                else:
                    need(stat.S_ISREG(info.st_mode));found[name] = path
    check();return dict(sorted(found.items()))


def hashes(paths, total_limit, check):
    result = {};total = 0
    for name, (path, limit) in paths.items():
        check();B.safe(path);need(stat.S_ISREG(path.lstat().st_mode))
        need(0 < path.stat().st_size <= limit)
        digest = hashlib.sha256();size = 0
        with path.open('rb') as source:
            while chunk := source.read(1024*1024):
                check();size += len(chunk);total += len(chunk)
                need(size <= limit and total <= total_limit);digest.update(chunk)
        need(size > 0);result[name] = digest.hexdigest()
    check();return result


def uniform(paths, cap, total_limit, check):
    return hashes({n:(p, cap) for n,p in paths.items()}, total_limit, check)


def guard(root, checkout, check):
    check();store = B.safe(root/'.ai-evidence')
    need(store.is_dir() and {p.name for p in store.iterdir()} == {'owner.json', 'staging', 'releases'})
    for name in ('staging', 'releases'):
        need(B.safe(store/name).is_dir())
    owner = read(store/'owner.json', 4096, check)
    C.exact(C._decode(owner), {**B.OWNER, 'checkout':checkout})
    need(owner == C.encode({**B.OWNER, 'checkout':checkout}))


def current_inputs(root, plan, check):
    main = tree(root/'src/main/java', check)
    need(0 < len(main) <= 1000 and all(n.endswith('.java') for n in main))
    paths = {**{'src/main/java/'+n:p for n,p in main.items()},
             **{n:root/n for n in ('pom.xml', *B.PYTHON_INPUTS)}}
    sources = uniform(paths, C.CAPS['source'], C.MAX_TOTAL, check)
    jars = uniform({d['name']:B.M2/d['name'] for d in plan['dependencies']}, C.CAPS['dependencies'], C.MAX_TOTAL, check)
    need(jars == {d['name']:d['sha256'] for d in plan['dependencies']})
    tools = uniform(tree(B.JDK, check), 256*1024*1024, 1024*1024*1024, check)
    need(tools == plan['jdkFiles'])
    resources = uniform({n:root/'src/test/resources'/n for n in plan['resources']}, C.CAPS['resources'], C.MAX_TOTAL, check)
    return dict(sources=sources, resources=resources, jdkSha256=C.sha(C.encode(tools)))


def snapshot(directory, value, raw, plan_raw, receipt_raw, args_raw, check):
    expected = B.expected_files(value, plan_raw, receipt_raw, raw, args_raw)
    paths = tree(directory, check, expected=expected);need(set(paths) == set(expected))
    caps = {'inputs':C.CAPS['source'], 'classes':C.CAPS['classes'],
            'resources':C.CAPS['resources'], 'dependencies':C.CAPS['dependencies']}
    actual = hashes({n:(p,caps.get(n.split('/')[0],C.MAX_RAW)) for n,p in paths.items()}, C.MAX_TOTAL, check)
    need(actual == expected)
    for name in value['classes']:
        header = read(directory/'classes'/name, C.CAPS['classes'], check)[:8]
        need(len(header) == 8 and header[:4] == b'\xca\xfe\xba\xbe' and int.from_bytes(header[6:8], 'big') == 61)
    need(set(tree(directory, check, expected=expected)) == set(expected))
    return expected


def review(manifest_sha256, expected_plan_sha256, expected_receipt_sha256, *, enabled=False):
    need(enabled is True)
    phase = 'IDENTITY';deadline = time.monotonic()+MAX_SECONDS
    def check():
        if time.monotonic() >= deadline:
            raise Rejected('ISOLATED_REVIEW_TIMEOUT')
    try:
        for pin in (manifest_sha256, expected_plan_sha256, expected_receipt_sha256):C.hex_value(pin)
        need(ROOT in B.CHECKOUTS);checkout = B.CHECKOUTS[ROOT]
        directory = ROOT/C.planned_location(manifest_sha256)
        baseline = None
        for _ in range(2):
            phase = 'STORE';guard(ROOT, checkout, check);need(B.safe(directory).is_dir())
            phase = 'METADATA'
            raw = read(directory/'manifest.json', C.MAX_RAW, check)
            value = C._manifest(raw, manifest_sha256, checkout);need(raw == C.encode(value))
            plan_raw = read(directory/'build-plan.json', C.MAX_RAW, check)
            plan = B.parse_plan(plan_raw, expected_plan_sha256)
            need(plan_raw == read(ROOT/B.PLAN, C.MAX_RAW, check))
            C.exact(value['dependencies'], plan['dependencies'])
            args_raw = B.argfile(B.command_args(value))
            need(read(directory/'javac.args', C.MAX_RAW, check) == args_raw)
            receipt_raw = read(directory/'receipt.json', C.MAX_RAW, check)
            need(C.sha(receipt_raw) == expected_receipt_sha256)
            receipt = C._decode(receipt_raw)  # Reject duplicate fields/floats/type confusion before comparison.
            phase = 'CURRENT_INPUTS';fresh = current_inputs(ROOT, plan, check)
            C.exact(value['sources'], fresh['sources']);C.exact(value['resources'], fresh['resources'])
            need(value['build']['compilerSha256'] == value['build']['runtimeSha256'] == fresh['jdkSha256'])
            phase = 'RECEIPT'
            expected_receipt = dict(schemaVersion=1, scope=B.SCOPE, manifestSha256=manifest_sha256,
                planSha256=expected_plan_sha256, writerSha256=fresh['sources'][B.PYTHON_INPUTS[1]],
                javacArgsSha256=C.sha(args_raw), outcome='JAVAC_EXIT_ZERO', inputCaptureBefore=fresh,
                inputCaptureAfter=fresh, sourceProfile=plan['sourcePolicy'], effectiveOptions=B.OPTIONS,
                executionAuthority='NONE', readAuthorized=False, paidExecutionApproved=False)
            C.exact(receipt, expected_receipt);need(receipt_raw == C.encode(expected_receipt))
            phase = 'SNAPSHOT'
            expected = snapshot(directory, value, raw, plan_raw, receipt_raw, args_raw, check)
            phase = 'GIT';B.git_excluded(ROOT, [(directory/n).relative_to(ROOT).as_posix() for n in expected]);check()
            phase = 'STORE';guard(ROOT, checkout, check)
            observed = (raw, plan_raw, receipt_raw, fresh, expected)
            need(baseline is None or observed == baseline);baseline = observed
        check()
        return dict(status='ISOLATED_RELEASE_FRESH_REVIEW_ONLY', scope=SCOPE, checkout=checkout,
            manifestSha256=manifest_sha256, planSha256=expected_plan_sha256, receiptSha256=expected_receipt_sha256,
            readerSha256=C.sha(read(Path(__file__), C.CAPS['source'], check)), files=len(expected),
            mainSources=len(fresh['sources'])-3, classes=len(value['classes']), dependencies=len(plan['dependencies']),
            jdkFiles=len(plan['jdkFiles']), passes=2, hashesCachedAcrossCalls=False, currentInputsMatch=True,
            allMainJavaSetVerified=True, compilerReceiptMatches=True, compiledFromSourcesVerified=False,
            dependencyClosureVerified=False, historicalLineageOnly=True, compilerExecuted=False,
            executionAuthority='NONE', applicationStarted=False, readAuthorized=False, paidExecutionApproved=False, liveReady=False)
    except Exception as error:
        code = 'ISOLATED_REVIEW_TIMEOUT' if str(error) == 'ISOLATED_REVIEW_TIMEOUT' else 'ISOLATED_REVIEW_'+phase
        raise Rejected(code) from None


def main():
    print('{"status":"ISOLATED_REVIEW_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
