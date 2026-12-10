"""Explicit offline acceptance: fresh frozen gates, one attempt, serial checkouts.

This runner grants no operational permission. Children install the existing
network/process/registry audit before creating memory-only synthetic fixtures.
"""
from contextlib import contextmanager
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import uuid

ROOTS = (Path('C:/Users/jaehyeon/recommend-backend'),
         Path('C:/Users/jaehyeon/eclipse-workspace/recommend'))
REL = 'scripts/external_research_usage_v9_acceptance.py'
BASE = 'target/external-research-usage-v9-acceptance'
INDEX_SHA = '54ee1a54b7a080387734c634f15bf6d541dadee3dfcb2099465c51d25fe42995'
INDEX_DIGEST = 'cf32bb09fc3791098081b0afe225cf9c237531f2c31ff6c587075c69e0040b41'
CASES = ('NORMAL', 'INCOMPLETE')


def write_new(path, value):
    with path.open('xb') as out:
        out.write(json.dumps(value, sort_keys=True, indent=2).encode())
        out.flush()
        os.fsync(out.fileno())


@contextmanager
def exclusive():
    # One OS lock for both checkouts. No waiting/retrying or stale-lock deletion.
    import msvcrt
    path = ROOTS[0]/BASE/'active.lock'
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as out:
        if out.tell() == 0:
            out.write(b'0'); out.flush()
        out.seek(0)
        msvcrt.locking(out.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            out.seek(0)
            msvcrt.locking(out.fileno(), msvcrt.LK_UNLCK, 1)


def run_pair():
    """No overlapping checkout/SDK proof workers; no rerun after a failure."""
    with exclusive():
        raw = (ROOTS[0]/REL).read_bytes()
        if (ROOTS[1]/REL).read_bytes() != raw:
            raise ValueError('ACCEPTANCE_SOURCE_MISMATCH')
        run = uuid.uuid4().hex
        env = {k: os.environ[k] for k in ('SystemRoot','WINDIR','PATH','TEMP','TMP') if k in os.environ}
        outcomes = []
        for root in ROOTS:
            work = root/BASE/run
            work.mkdir(parents=True, exist_ok=False)
            write_new(work/'attempt.json', dict(syntheticOnly=True, noResume=True,
                      runnerSha256=hashlib.sha256(raw).hexdigest(), cases=list(CASES)))
            for case in CASES:
                with (work/(case+'.log')).open('xb') as log:
                    result = subprocess.run([sys.executable, '-B', str(root/REL),
                         '--worker', run, case], cwd=root, env=env, stdout=log,
                         stderr=subprocess.STDOUT, timeout=600)
                report = json.loads((work/(case+'.json')).read_bytes())
                outcomes.append(dict(checkout='working' if root == ROOTS[0] else 'eclipse',
                                     case=case, returncode=result.returncode, result=report))
                print(json.dumps(dict(checkout=outcomes[-1]['checkout'], case=case,
                      status=report['status'], sent=report['sent'], received=report['received'],
                      finishedTurns=report['finishedTurns'])), flush=True)
                if result.returncode or report['status'] != 'PASS_SYNTHETIC':
                    write_new(ROOTS[0]/BASE/run/'pair.json', dict(status='STOPPED_NO_RETRY', outcomes=outcomes))
                    return 1
        write_new(ROOTS[0]/BASE/run/'pair.json', dict(status='PASS_SYNTHETIC_PAIR', outcomes=outcomes,
                  actualCalls=0, realClaims=0, newReservationUsd='0.00', liveReady=False))
        print(json.dumps(dict(status='PASS_SYNTHETIC_PAIR', run=run, actualCalls=0)), flush=True)
        return 0


def worker(run, case):
    # Private child mode cannot choose arbitrary roots/paths/inputs.
    if len(run) != 32 or any(c not in '0123456789abcdef' for c in run) or case not in CASES:
        raise ValueError('ACCEPTANCE_ARGUMENT')
    root = Path.cwd().resolve()
    if root not in ROOTS:
        raise ValueError('ACCEPTANCE_ROOT')
    work = root/BASE/run
    attempt = json.loads((work/'attempt.json').read_bytes())
    if hashlib.sha256((root/REL).read_bytes()).hexdigest() != attempt['runnerSha256']:
        raise ValueError('ACCEPTANCE_SOURCE_MISMATCH')
    # Exclusive case start: interrupted attempts are retained and cannot resume.
    write_new(work/(case+'.started.json'), dict(syntheticOnly=True, noResume=True))
    sys.path.insert(0, str(root/'scripts'))
    import test_external_research_usage_v9_sdk as fixture
    K = fixture.K
    C,S,L,O = K.C,K.S,K.L,K.O
    value = dict(status='STOPPED_SYNTHETIC', phase='PREPARATION', sent=0, received=0,
                 finishedTurns=0, actualCalls=0, realClaims=0, newReservationUsd='0.00',
                 liveReady=False, operationallyApproved=False, syntheticOnly=True)
    session = driver = None
    started = time.monotonic()
    try:
        raw = (root/K.WORK/'offline-index-final.json').read_bytes()
        if S.sha(raw) != INDEX_SHA:
            raise ValueError('ACCEPTANCE_INDEX')
        index = json.loads(raw)
        authority = C.EvidenceAuthority(index, INDEX_DIGEST)
        fixtures = fixture.fixtures.fixtures
        _,_,prepared,_,_ = fixtures.base.fixture()
        prepared['executionArtifacts'] = authority.artifacts()
        prepared['contractSha256'] = index['files'][str(root/'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md')]
        parent = json.loads((C.frozen.CANONICAL/'target/external-research-usage-v8-work-20261204/parent-actual-156.json').read_bytes())
        prepared['parentRegistries'] = deepcopy(parent['parentRegistries'])
        prepared['parentTerminals'] = deepcopy(parent['parentTerminals'])
        p = C.frozen.CANONICAL/'target/external-integration-paid-registry-v6/successor.lock'
        claim = C.frozen.read(p)
        prepared['parentRegistries']['v6'] = dict(launchId=claim['launchId'], approvalSha256=claim['approvalSha256'], sha256=S.frozen.sha(p))
        prepared['parentTerminals']['v6'] = dict(stage='DRIVER_STOPPED_REVIEW_REQUIRED', scenario=None,
             reservedUsd='0', journalSha256=S.frozen.sha(C.frozen.CANONICAL/'target/external-research-usage-v8-approved-v1/journal.jsonl'))
        reader,hello,_ = fixtures.fixture(prepared)
        value['fixtureRoot'] = str(reader.root)
        driver = L.Driver(S.Consumer(reader, authority, clock=lambda:fixtures.base.NOW))
        driver.begin(hello); driver.permit('START'); driver.permit('RUN')
        rate = [0.0]
        session = K.SyntheticSession(driver, enabled=True, fault='NONE' if case == 'NORMAL' else 'INCOMPLETE',
            lease_clock=lambda:rate[0]+time.monotonic()-started,
            advance=lambda n:rate.__setitem__(0,rate[0]+n))
        value['journalRoot'] = str(session.lease.directory)
        helper = fixture.SdkTests()
        helper.session,helper.lease,helper.folder = session,session.lease,session.lease.directory
        session.control('/rooms', dict(A=1,B=2,C=3,D=4))
        if case == 'NORMAL':
            for i in range(11):
                value['phase'] = 'CLASSIFY'
                scenario = helper.begin(i)
                session.sdk(fixture.request(scenario))
                if scenario['purpose']:
                    value['phase'] = 'WEB'
                    session.sdk(fixture.request(scenario, True))
                value['phase'] = 'SAVE_FINISH'
                helper.saved(scenario)
                print(json.dumps(dict(finishedTurns=session.lease.index)), flush=True)
            assert len(session.gate_samples) == 16 and session.lease.index == 11
            value['phase'] = 'LIFECYCLE_FINISH'
            driver.permit('FINISH')
            assert driver.finish('NORMAL',0)['status'] == 'COMPLETE_SYNTHETIC'
        else:
            value['phase'] = 'INCOMPLETE'
            scenario = helper.begin(0)
            try:
                session.sdk(fixture.request(scenario))
            except O.B.P.PreparationError:
                pass
            else:
                raise AssertionError('EXPECTED_REJECTION')
            assert session.lease.stopped and len(session.gate_samples) == 1
            driver.abort('PRODUCT_ERROR')
        rows = helper.rows()
        counts = tuple(sum(r['stage'] == stage for r in rows) for stage in ('DISPATCHED','RECEIVED','TURN_FINISHED'))
        assert counts == ((16,16,11) if case == 'NORMAL' else (1,0,0))
        assert str(session.lease.reserved) == ('1.37' if case == 'NORMAL' else '0.02')
        value['status'] = 'PASS_SYNTHETIC'
    except BaseException:
        # No raw exception/string/type, questions, responses or arbitrary values.
        if driver is not None and driver.terminal is None and driver.state not in ('NEW','FINISHED'):
            try:
                driver.abort('PRODUCT_ERROR')
            except BaseException:
                pass
    finally:
        if session is not None:
            rows = [json.loads(line) for line in (session.lease.directory/'journal.jsonl').read_bytes().splitlines()]
            for key,stage in (('sent','DISPATCHED'),('received','RECEIVED'),('finishedTurns','TURN_FINISHED')):
                value[key] = sum(r['stage'] == stage for r in rows)
            value['gateSamples'] = session.report()['gateSamples']
            value['frozenSyntheticReservationUsd'] = str(session.lease.reserved)
        value['elapsedMs'] = round((time.monotonic()-started)*1000)
        write_new(work/(case+'.json'), value)
    return 0 if value['status'] == 'PASS_SYNTHETIC' else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ['--offline']:
        return run_pair()
    if len(argv) == 3 and argv[0] == '--worker':
        return worker(argv[1], argv[2])
    print('{"status":"V9_ACCEPTANCE_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
