"""Prepare/check fixed integration evidence and run loopback tests. No live dispatch implementation."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import uuid

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'src/test/resources/chat/external-integration-v1.json'
BASE = 'target/external-integration-preparation-20261201'
PREPARED = 'prepared-v2.json'
TESTS = 'ExternalIntegrationGuardTest,ExternalIntegrationOfflineTest'
PRESERVED = ('target/quality-closeout-20261201/preserved-artifacts.json',
             'target/quality-closeout-20261201/preserved-new-waves.json')
POLICY = 'src/test/resources/chat/semantic-boundary-observed-v1.json'
OWN_FILES = (FIXTURE, 'scripts/external_integration.py', 'scripts/test_external_integration.py',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationGuard.java',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationGuardTest.java',
             'src/test/java/com/example/recommend/chat/config/ExternalIntegrationOfflineTest.java',
             'src/test/java/com/example/recommend/chat/config/OttDetailAcceptanceTest.java',
             'src/test/java/com/example/recommend/chat/tmdb/ExternalIntegrationTmdbClient.java',
             'docs/AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md', 'pom.xml')


class PreparationError(Exception):
    pass


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inside(root, relative):
    path = (root / relative).resolve()
    if not path.is_relative_to(root.resolve()) or path.is_symlink():
        raise PreparationError('PATH_OUTSIDE_WORKSPACE')
    return path


def read_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise PreparationError('DUPLICATE_JSON_KEY')
            result[key] = value
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def protocol(root):
    data = read_json(root / FIXTURE)
    limits = data['limits']
    expected = {'classification': 11, 'web': 5, 'openAiHttp': 16, 'tmdbGet': 39,
                'officialPageGet': 4, 'sourceUrls': 15, 'outputTokensPerTurn': 800,
                'timeoutSeconds': 20, 'classificationRequestBytes': 50000,
                'reservationCapUsd': '1.50', 'classificationReservationUsd': '0.02',
                'webReservationUsd': '0.23'}
    if (data['protocol'] != 'EXTERNAL_INTEGRATION_OFFLINE_V1' or data['model'] != 'gpt-6-luna'
            or data['liveDispatchImplemented'] is not False or limits != expected):
        raise PreparationError('PROTOCOL_OR_LIMIT_DRIFT')
    scenarios = data['scenarios']
    document = (root / 'docs/AI_EXTERNAL_INTEGRATION_PLAN_2026-12-01.md').read_text(encoding='utf-8')
    rows = re.findall(r'^\| ([ABCD]\d) / ([ABCD]) \| `([^`]+)` \| .*? \| 1 / ([01]) \|$', document, re.M)
    if len(rows) != 11 or len(scenarios) != 11 or len({s['id'] for s in scenarios}) != 11:
        raise PreparationError('SCENARIO_COUNT')
    for scenario, (sid, room, question, web) in zip(scenarios, rows):
        if (scenario['id'], scenario['room'], scenario['question'], str(int(scenario['purpose'] is not None))) != (sid, room, question, web):
            raise PreparationError('QUESTION_DRIFT')
    amount = Decimal('0.02')*len(scenarios) + Decimal('0.23')*sum(s['purpose'] is not None for s in scenarios)
    if amount != Decimal('1.37') or amount > Decimal(limits['reservationCapUsd']):
        raise PreparationError('RESERVATION_MISMATCH')
    return data


def protected(root):
    """Only manifests are parsed. Paid responses, held-out questions and annotations are hashed as bytes."""
    policy = read_json(root / POLICY)
    groups = {'frozenInputs': policy['inputsSha256'], 'historicalPaid': policy['paidSha256']}
    for name in PRESERVED:
        groups[name] = read_json(root / name)
    merged = {}
    for group in groups.values():
        if not isinstance(group, dict) or not group:
            raise PreparationError('PRESERVATION_MANIFEST_EMPTY')
        for relative, expected in group.items():
            if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
                raise PreparationError('INVALID_PRESERVATION_DIGEST')
            if sha(inside(root, relative)) != expected:
                raise PreparationError('PREVIOUS_EVIDENCE_CHANGED')
            merged[relative] = expected
    for relative in (*PRESERVED, POLICY):
        merged[relative] = sha(root / relative)
    return merged, {name: len(group) for name, group in groups.items()}


def snapshot(root):
    data = protocol(root)
    pins = set(OWN_FILES)
    # Hash Java/security/repositories and configuration without displaying or copying their contents.
    for pattern in ('src/main/java/**/*.java', 'src/main/resources/**/*'):
        pins.update(p.relative_to(root).as_posix() for p in root.glob(pattern) if p.is_file())
    evidence, counts = protected(root)
    earlier = root / BASE / 'prepared-v1.json'
    return dict(protocol=data, preparationVersion=2,
                priorPreparationsSha256={'prepared-v1.json': sha(earlier)} if earlier.exists() else {},
                sourceSha256={r: sha(inside(root, r)) for r in sorted(pins)},
                priorEvidenceSha256=evidence, preservationCounts=counts,
                status='OFFLINE_PREPARED_LIVE_BLOCKED', liveDispatchImplemented=False,
                liveReadiness={name: 'UNVERIFIED' for name in ('explicitPaidExecutionRequest', 'currentPricing',
                    'remainingOverallBudget', 'catalogAbsence', 'tmdbIdentity', 'ambiguousCandidates',
                    'mysqlSchema', 'testAccounts', 'executionArtifactIdentity', 'sourceAccessibility')},
                actualProviderCalls=0, serviceDatabaseCalls=0, keyReads=0, newLiveReservations=0)


def prepare(root=ROOT):
    root = root.resolve()
    plan = snapshot(root)
    folder = inside(root, BASE)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / PREPARED
    # Existing snapshots are immutable. Changed sources require a separately reviewed preparation version.
    if path.exists():
        if read_json(path) != plan:
            raise PreparationError('PREPARATION_DRIFT_NO_AUTOMATIC_REPIN')
    else:
        with path.open('x', encoding='utf-8', newline='\n') as stream:
            json.dump(plan, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            import os
            os.fsync(stream.fileno())
    return path, plan


def check(root=ROOT):
    path = root / BASE / PREPARED
    if not path.is_file() or read_json(path) != snapshot(root):
        raise PreparationError('PREPARATION_DRIFT_NO_AUTOMATIC_REPIN')
    return path


def offline(root=ROOT, process=subprocess.run):
    path = check(root)
    folder = root / BASE / ('offline-' + uuid.uuid4().hex)
    folder.mkdir()
    with (folder / 'maven.log').open('x', encoding='utf-8') as log:
        result = process([str(root / 'mvnw.cmd'), '-o', '-q', '-Dtest='+TESTS, 'test'],
                         cwd=root, stdout=log, stderr=subprocess.STDOUT, timeout=180)
    check(root)
    if result.returncode:
        raise PreparationError('OFFLINE_TESTS_FAILED_REVIEW_LOG')
    return dict(status='OFFLINE_PASS_LIVE_BLOCKED', planSha256=sha(path), log=str(folder / 'maven.log'),
                actualProviderCalls=0, serviceDatabaseCalls=0, newLiveReservations=0)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--prepare', action='store_true')
    modes.add_argument('--check', action='store_true')
    modes.add_argument('--offline', action='store_true')
    modes.add_argument('--live', action='store_true', help='Always rejected in this preparation-only version')
    args = parser.parse_args(argv)
    try:
        if args.live:
            # Deliberately before environment lookup, manifest reads, reservations, locks or subprocesses.
            raise PreparationError('LIVE_DISPATCH_NOT_IMPLEMENTED_NO_CALLS')
        if args.check:
            check()
            result = dict(status='OFFLINE_PREPARATION_VALID_LIVE_BLOCKED')
        elif args.offline:
            result = offline()
        else:
            _, plan = prepare()
            result = {k: plan[k] for k in ('status', 'actualProviderCalls', 'serviceDatabaseCalls', 'keyReads', 'newLiveReservations', 'preservationCounts')}
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (PreparationError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        code = str(error) if isinstance(error, PreparationError) else 'PREPARATION_FAILED_DETAILS_WITHHELD'
        print(json.dumps({'status': 'BLOCKED', 'reason': code, 'actualProviderCalls': 0}, ensure_ascii=False))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
