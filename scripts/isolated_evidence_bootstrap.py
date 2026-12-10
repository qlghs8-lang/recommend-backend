"""Opt-in local metadata smoke test; never launches the Recommend application."""
from pathlib import Path
import subprocess
import uuid

import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V

ROOT = Path(__file__).resolve().parents[1]
WORK = 'target/isolated-evidence-bootstrap-20261206'
SOURCE = 'scripts/java/IsolatedBootstrap.java'
SCOPE = 'ISOLATED_BOOTSTRAP_SMOKE_V1'
PROBE_CLASSES = {'IsolatedBootstrap.class', 'IsolatedBootstrap$ExplicitLoader.class'}


class Rejected(ValueError):
    pass


def need(ok):
    if not ok:raise Rejected('ISOLATED_BOOTSTRAP_REJECTED')


def child(command, directory, timeout):
    try:
        result = subprocess.run(command, cwd=directory, env=B.environment(), stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        raise Rejected('ISOLATED_BOOTSTRAP_CHILD_TIMEOUT') from None
    need(result.returncode == 0)


def compile_probe(run, source_raw):
    B.write(run/'IsolatedBootstrap.java', source_raw)
    classes = B.safe(run/'probe-classes');classes.mkdir()
    child([str(B.JDK/'bin/javac.exe'), '--release', '17', '-encoding', 'UTF-8', '-proc:none',
           '-classpath', str(classes), '-d', str(classes), 'IsolatedBootstrap.java'], run, 30)
    paths = B.tree(classes);need(set(paths) == PROBE_CLASSES)
    return B.hashes(paths, C.CAPS['classes'], 4*1024*1024)


def launch_probe(run, release):
    child([str(B.JDK/'bin/java.exe'), '-Xmx256m', '-XX:+DisableAttachMechanism', '-XX:-UsePerfData',
           '-Djava.awt.headless=true', '-classpath', str(run/'probe-classes'), 'IsolatedBootstrap',
           str(release), str(run/'class-names.txt'), str(run/'jar-names.txt'), str(run/'probe-result.json')], run, 30)
    return C._decode(B.read(run/'probe-result.json', 4096))


def smoke(manifest_sha256, expected_plan_sha256, expected_receipt_sha256, expected_probe_sha256, *, enabled=False):
    need(enabled is True)
    phase = 'IDENTITY'
    try:
        for pin in (manifest_sha256,expected_plan_sha256,expected_receipt_sha256,expected_probe_sha256):C.hex_value(pin)
        need(ROOT in B.CHECKOUTS and V.ROOT == ROOT)
        source_raw = B.read(ROOT/SOURCE,C.CAPS['source']);need(C.sha(source_raw) == expected_probe_sha256)
        phase = 'PRE_REVIEW'
        before = V.review(manifest_sha256,expected_plan_sha256,expected_receipt_sha256,enabled=True)
        phase = 'PREPARE'
        release = ROOT/C.planned_location(manifest_sha256)
        raw = B.read(release/'manifest.json');value = C._manifest(raw,manifest_sha256,B.CHECKOUTS[ROOT])
        parent = B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True);B.safe(parent)
        run = parent/uuid.uuid4().hex;run.mkdir()
        names = sorted(n[:-6].replace('/','.') for n in value['classes'])
        jars = [d['name'] for d in value['dependencies']]
        names_raw = ('\n'.join(names)+'\n').encode('ascii');jars_raw = ('\n'.join(jars)+'\n').encode('ascii')
        B.write(run/'class-names.txt',names_raw);B.write(run/'jar-names.txt',jars_raw)
        try:
            phase = 'COMPILE_PROBE';compiled = compile_probe(run,source_raw)
            need(B.read(ROOT/SOURCE,C.CAPS['source']) == source_raw)
            need(B.read(run/'IsolatedBootstrap.java') == source_raw)
            phase = 'JAVA_PROBE'
            result = launch_probe(run,release)
            expected = dict(schemaVersion=1,status='ISOLATED_BOOTSTRAP_METADATA_ONLY',applicationClassesLoaded=len(names),
                dependencyAnchorsLoaded=5,mainSignatureVerified=True,explicitOriginsVerified=True,
                applicationInitializationRequested=False,mainInvoked=False)
            C.exact(result,expected)
            need(B.hashes(B.tree(run/'probe-classes'),C.CAPS['classes'],4*1024*1024) == compiled)
            need(B.read(run/'class-names.txt') == names_raw and B.read(run/'jar-names.txt') == jars_raw)
        finally:
            prior_phase = phase;phase = 'POST_REVIEW'
            after = V.review(manifest_sha256,expected_plan_sha256,expected_receipt_sha256,enabled=True)
            C.exact(after,before);need(B.read(ROOT/SOURCE,C.CAPS['source']) == source_raw)
            phase = prior_phase
        phase = 'RESULT'
        result = dict(status='ISOLATED_BOOTSTRAP_SMOKE_ONLY',scope=SCOPE,checkout=B.CHECKOUTS[ROOT],
            manifestSha256=manifest_sha256,planSha256=expected_plan_sha256,receiptSha256=expected_receipt_sha256,
            probeSourceSha256=expected_probe_sha256,launcherSha256=C.sha(B.read(Path(__file__))),
            run=run.relative_to(ROOT).as_posix(),probeClassSha256=compiled,javaProbe=expected,
            probeCompilerExecuted=True,probeJvmExecuted=True,
            preReview=before,postReview=after,executionAuthority='NONE',applicationStarted=False,
            readAuthorized=False,paidExecutionApproved=False,liveReady=False)
        B.write(run/'result.json',C.encode(result));return result
    except Exception as error:
        code = 'ISOLATED_BOOTSTRAP_CHILD_TIMEOUT' if str(error) == 'ISOLATED_BOOTSTRAP_CHILD_TIMEOUT' else 'ISOLATED_BOOTSTRAP_'+phase
        raise Rejected(code) from None


def main():
    print('{"status":"ISOLATED_BOOTSTRAP_DISABLED","actualCalls":0,"liveReady":false}');return 0


if __name__=='__main__':raise SystemExit(main())
