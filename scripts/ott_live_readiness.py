"""Explicit two-work OTT web pilot. Separate journal; never rerun historical evals or enable the app."""
import argparse
from decimal import Decimal
import hashlib
import json
import os
from pathlib import Path
import subprocess

from catalog_pool import CatalogError, LocalCatalog, ROOT, write_json
from tmdb_readiness import read_public

BASE = 'target/ott-live-20261130'
RECHECK_BASE = 'target/ott-recheck-20261201'
LIVE_ROOT = Path('C:/Users/jaehyeon/recommend-backend').resolve()
MODEL = 'gpt-6-luna'
MARKER = 'OTT_TWO_PUBLIC_WORKS_V1'
RECHECK_MARKER = 'OTT_NORMALIZED_RECHECK_V1'
RECHECK_CHECK = 'src/test/java/com/example/recommend/chat/config/OttLiveRecheckCheck.java'
DOMAINS = ['netflix.com', 'tv.apple.com', 'namu.wiki']
PINS = [
    'src/main/java/com/example/recommend/chat/client/OpenAiClient.java',
    'src/main/java/com/example/recommend/chat/client/AiClient.java',
    'src/main/java/com/example/recommend/chat/config/AiConfig.java',
    'src/main/java/com/example/recommend/chat/config/AiProperties.java',
    'src/main/java/com/example/recommend/chat/client/TurnBudget.java',
    'src/main/java/com/example/recommend/chat/client/WebSearchEvidence.java',
    'src/main/java/com/example/recommend/chat/client/WebSearchRequest.java',
    'src/main/java/com/example/recommend/chat/client/KoreanOttSources.java',
    'src/main/java/com/example/recommend/chat/client/RecommendationPersona.java',
    'src/main/java/com/example/recommend/chat/service/OttDetailEnrichment.java',
    'src/test/java/com/example/recommend/chat/config/OttLiveProbe.java',
    'src/test/java/com/example/recommend/chat/config/OttLiveReadinessCheck.java',
]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prior_evidence():
    """Hash-only audit of frozen inputs/paid artifacts. Never parse held-out questions or old model text."""
    manifest = ROOT/'target/ott-source-normalization-20261130/preserved-artifacts.json'
    policy = ROOT/'src/test/resources/chat/semantic-boundary-observed-v1.json'
    try:
        expected = json.loads(manifest.read_text(encoding='utf-8'))
        rules = json.loads(policy.read_text(encoding='utf-8'))
        expected.update(rules['inputsSha256'])
        expected.update(rules['paidSha256'])
        if any(sha(ROOT/rel) != h for rel, h in expected.items()):
            raise CatalogError('Prior evidence changed; no new paid dispatch.')
        previous = json.loads((ROOT/BASE/'run-v1/attempts.json').read_text(encoding='utf-8'))
        if previous['reservedUsd'] != '0.10' or len(previous['attempts']) != 1:
            raise CatalogError('Prior web reservation differs; review before a new pilot.')
        return {**expected, str(manifest.relative_to(ROOT)).replace('\\','/'): sha(manifest),
                str(policy.relative_to(ROOT)).replace('\\','/'): sha(policy)}
    except (OSError, ValueError, KeyError, TypeError):
        raise CatalogError('Prior evidence is unavailable; raw details withheld, no paid dispatch.') from None


def prepare(db=None, *, recheck=False):
    if os.environ.get('AI_MODEL') != MODEL:
        raise CatalogError('Pilot preserves the configured gpt-6-luna model; no implicit model switch.')
    if os.environ.get('APP_AI_WEBSEARCHALLOWEDDOMAINS', '').split(',') != DOMAINS:
        raise CatalogError('Pilot requires the reviewed three-domain list; runtime settings remain unchanged.')
    prior = prior_evidence() if recheck else None
    # Keep the reviewed identities, rather than selecting easier replacement titles after a failure.
    ids = None
    if recheck:
        original = json.loads((ROOT/BASE/'prepared-v1/plan.json').read_text(encoding='utf-8'))
        ids = [w['content_id'] for w in original['works']]
    rows = read_public(db or LocalCatalog(), ids)
    if recheck and rows != original['works']:
        raise CatalogError('Reviewed public snapshot changed; no replacement works or paid dispatch.')
    base = RECHECK_BASE if recheck else BASE
    marker = RECHECK_MARKER if recheck else MARKER
    pins = PINS + [RECHECK_CHECK, 'scripts/ott_live_readiness.py', 'scripts/check_ott_live.ps1'] if recheck else PINS
    folder = ROOT/base/'prepared-v1'
    folder.mkdir(parents=True, exist_ok=True)
    plan = dict(protocol=marker, model=MODEL, works=rows, domains=DOMAINS, maxRequests=2,
                maxOutputTokens=800, timeoutSeconds=20, reserveSeconds=5, automaticRetries=0,
                internalReservationCapUsd='0.25', reservationPerAttemptUsd='0.10',
                userReportedOverallLimitUsd='5', userReportedApproxSpentUsd='0.9',
                spendSource='user report 2026-11-30 KST; approximate, not billing API',
                actualBilling='UNKNOWN', enableBackend=False,
                pricingSources=['https://developers.openai.com/api/docs/pricing.md',
                                'https://developers.openai.com/api/docs/guides/tools-web-search?api-mode=responses'],
                conservativeProxy=dict(inputPerMillionUsd='0.55', outputPerMillionUsd='0.825', toolPerCallUsd='0.011',
                                       inputProxyTokens=151072, rationale='131072 web context + 20000 public request/framing proxy; not a billing ceiling'),
                sourceSha256={rel: sha(ROOT/rel) for rel in pins})
    if recheck:
        plan.update(priorArtifactsSha256=prior, priorWebReservedUsd='0.10',
                    potentialCombinedWebReservationUsd='0.35', pricingVerifiedKst='2026-12-01',
                    recheckScope='same two public works after bounded source normalization; no activation')
    path = folder/'plan.json'
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8')) != plan:
            raise CatalogError('Prepared snapshot changed; preserve existing plan and review instead of overwriting.')
    else:
        write_json(path, plan)
    return folder, plan


def run(folder, plan, db=None, process=subprocess.run, *, recheck=False):
    # Eclipse receives the diagnostic sources for offline checks, not an independent paid journal.
    if ROOT.resolve() != LIVE_ROOT:
        raise CatalogError('Live dispatch is restricted to the working checkout; review its existing journal. No paid replay from execution copies.')
    if not os.environ.get('OTT_PILOT_API_KEY', '').strip():
        raise CatalogError('Server OpenAI key is missing; no requests were made. Never paste a key into chat.')
    if plan['model'] != MODEL or plan['maxRequests'] != 2 or Decimal(plan['internalReservationCapUsd']) != Decimal('.25'):
        raise CatalogError('Unexpected pilot limits.')
    base = RECHECK_BASE if recheck else BASE
    marker = RECHECK_MARKER if recheck else MARKER
    check = 'OttLiveRecheckCheck' if recheck else 'OttLiveReadinessCheck'
    if recheck and (plan.get('protocol') != marker or plan.get('priorArtifactsSha256') != prior_evidence()
                    or folder.resolve() != (ROOT/base/'prepared-v1').resolve()
                    or json.loads((folder/'plan.json').read_text(encoding='utf-8')) != plan):
        raise CatalogError('Recheck scope or prior evidence changed; no paid dispatch.')
    if any(sha(ROOT/rel) != h for rel, h in plan['sourceSha256'].items()):
        raise CatalogError('Prepared source changed; no paid dispatch.')
    run_folder = ROOT/base/'run-v1'
    run_folder.mkdir(exist_ok=True)
    # An unknown/failed attempt is never silently replayed by another invocation.
    try:
        with (ROOT/base/'run.lock').open('x', encoding='utf-8') as lock:
            lock.write(sha(folder/'plan.json'))
            lock.flush()
            os.fsync(lock.fileno())
    except FileExistsError:
        raise CatalogError('Pilot already started; inspect the preserved journal. No automatic retry/resume.') from None
    receipt = dict(status='STARTED', planSha256=sha(folder/'plan.json'), actualBilling='UNKNOWN',
                   applicationEnabled=False, serviceDatabaseWrites=0, tmdbCalls=0, historicalEvalCalls=0)
    write_json(run_folder/'verification.json', receipt)
    env = {**os.environ, 'OTT_PILOT_RUN': marker, 'OTT_PILOT_FOLDER': str((ROOT/base).resolve())}
    try:
        with (run_folder/'maven.log').open('w', encoding='utf-8') as log:
            result = process([str(ROOT/'mvnw.cmd'), '-o', '-q', '-Dtest='+check, 'test'],
                             cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=150)
        report = json.loads((run_folder/'report.json').read_text(encoding='utf-8'))
        receipt['reportStatus'] = report['status']
        receipt['attempts'] = report.get('attempts', [])
        receipt['catalogUnchanged'] = read_public(db or LocalCatalog(), [w['content_id'] for w in plan['works']]) == plan['works']
        receipt['status'] = 'PASS' if result.returncode == 0 and report['status'] == 'PASS' and receipt['catalogUnchanged'] else 'STOPPED_REVIEW_REQUIRED'
        if recheck:
            receipt['priorArtifactsUnchanged'] = plan['priorArtifactsSha256'] == prior_evidence()
            if not receipt['priorArtifactsUnchanged']:
                receipt['status'] = 'STOPPED_REVIEW_REQUIRED'
    except (OSError, ValueError, subprocess.TimeoutExpired, CatalogError):
        receipt['status'] = 'NOT_COMPLETED_REVIEW_REQUIRED'
    finally:
        write_json(run_folder/'verification.json', receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--recheck', action='store_true', help='Separate fixed 2026-12-01 normalized-source pilot; preserve the first pilot.')
    args = parser.parse_args()
    try:
        folder, plan = prepare(recheck=args.recheck)
        if not args.run:
            print(json.dumps(dict(status='PREPARED', plan=str(folder.relative_to(ROOT)/'plan.json'), maxRequests=2, internalReservationCapUsd='0.25')))
            return 0
        result = run(folder, plan, recheck=args.recheck)
        print(json.dumps(dict(status=result['status'], folder=(RECHECK_BASE if args.recheck else BASE)+'/run-v1', actualBilling='UNKNOWN')))
        return 0 if result['status'] == 'PASS' else 1
    except CatalogError as error:
        print(str(error))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
