"""Offline scenario-v2 review only. Never connects a provider, reads credentials or enables v1 gates."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import external_integration as prior
import external_integration_readiness as readiness

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'src/test/resources/chat/external-integration-v2.json'
DOCUMENT = 'docs/AI_EXTERNAL_INTEGRATION_PLAN_V2_2026-12-01.md'
FILES = (FIXTURE, DOCUMENT, 'scripts/external_integration_review_v2.py',
         'scripts/test_external_integration_review_v2.py')
RECEIPT = 'target/external-integration-review-v2-20261201/review-v2.json'
EXPECTED = [('A1','A','EXTERNAL_TITLE',None), ('A2','A','EXTERNAL_REFERENCE','OTT_KR'),
            ('A3','A','EXTERNAL_REFERENCE','REVIEW_KEYWORDS_KR'),
            ('A4','A','EXTERNAL_REFERENCE','TREND_KR'), ('A5','A','EXTERNAL_MIXED_CLARIFY',None),
            ('B1','B','CATALOG_TITLE',None), ('B2','B','CATALOG_REFERENCE','OTT_KR'),
            ('B3','B','CATALOG_REFERENCE','TREND_KR'), ('B4','B','CATALOG_REFERENCE',None),
            ('C1','C','EMPTY_REFERENCE_CLARIFY',None), ('D1','D','CATALOG_FIRST',None)]
LIMITS = dict(classification=11, web=5, openAiHttp=16, tmdbGetPerTurn=3,
              futurePreflightTmdbGet=6, productTmdbGet=33, futureTotalTmdbGet=39,
              alreadyObservedTmdbGet=6, officialPageGet=4, sourceUrls=15,
              outputTokensPerTurn=800, timeoutSeconds=20, completionReserveSeconds=5,
              classificationRequestBytes=50000, requestsPerMinute=6, dispatchWindowMinutes=15,
              reservationCapUsd='1.50', classificationReservationUsd='0.02',
              webReservationUsd='0.23', maximumReservationUsd='1.37',
              overallCapUsd='5.00', retries=0, rooms=4, messages=22)


def require(ok, reason):
    if not ok:
        raise prior.PreparationError(reason)


def review(root=ROOT):
    prior.check(root)
    readiness.check_sources(root)
    data = prior.read_json(root/FIXTURE)
    require(data['protocol']=='EXTERNAL_INTEGRATION_REVIEW_V2' and data['model']=='gpt-6-luna'
            and data['status']=='REVIEW_ONLY_NOT_APPROVED'
            and data['liveDispatchImplemented'] is False and data['paidExecutionApproved'] is False,
            'V2_REVIEW_ONLY_REQUIRED')
    require(data['limits']==LIMITS, 'V2_LIMIT_DRIFT')
    require(data['coverageGaps']==['EXTERNAL_MOVIE','EXTERNAL_AMBIGUOUS_SELECTION'], 'V2_COVERAGE_DRIFT')
    for relative, digest in data['basisSha256'].items():
        require(prior.sha(prior.inside(root,relative))==digest, 'V2_BASIS_CHANGED')
    expected_basis = {f'{readiness.BASE}/{r}' for r in
                      ('source-v1.json','local-v1/report.json','tmdb-v1/report.json',
                       'bindings-v1/report.json','readiness-v1.json')}
    require(set(data['basisSha256'])==expected_basis, 'V2_BASIS_SET_DRIFT')
    local = prior.read_json(root/readiness.BASE/'local-v1/report.json')
    bindings = prior.read_json(root/readiness.BASE/'bindings-v1/report.json')
    tmdb = prior.read_json(root/readiness.BASE/'tmdb-v1/report.json')
    blocked = prior.read_json(root/readiness.BASE/'readiness-v1.json')
    require(blocked['status']=='BLOCKED_PRECONDITION', 'V1_FAILURE_MUST_REMAIN')
    require(local['mysqlSchema']=='READY' and tmdb['tmdbGets']==6, 'V2_OBSERVATION_MISMATCH')
    movie = data['identities']['catalogMovie']
    tv = data['identities']['externalTv']
    require(movie==dict(contentId=352,media='MOVIE',tmdbId=1154154,title='대도시의 사랑법',releaseDate='2024-10-01')
            and tv==dict(media='TV',tmdbId=261145,title='어메이징 디지털 서커스',
                         originalTitle='The Amazing Digital Circus',releaseDate='2023-10-13'), 'V2_IDENTITY_DRIFT')
    require(any(all(row.get(k)==v for k,v in movie.items()) for row in bindings['matches']), 'V2_CATALOG_MAPPING_REQUIRED')
    require(any(row['id']==352 and row['media']=='MOVIE' and row['title']==movie['title']
                and row['releaseDate']==movie['releaseDate'] for row in local['catalog']), 'V2_CATALOG_ROW_REQUIRED')
    require(not any(row['media']=='TV' and row['tmdbId']==261145 for row in bindings['matches'])
            and not any(row['title'].lower() in {'amazing digital circus','the amazing digital circus','어메이징 디지털 서커스'}
                        for row in local['catalog']), 'V2_EXTERNAL_TV_SNAPSHOT_CONFLICT')
    require(any(all(row.get(k)==v for k,v in tv.items()) for query in tmdb['queries']
                for row in query['candidates']), 'V2_PUBLIC_TV_REQUIRED')
    rows = re.findall(r'^\| ([ABCD]\d) / ([ABCD]) \| `([^`]+)` \| ([A-Z_]+) \| (NONE|OTT_KR|TREND_KR|REVIEW_KEYWORDS_KR) \|',
                      (root/DOCUMENT).read_text(encoding='utf-8'), re.M)
    scenarios = data['scenarios']
    require(len(scenarios)==len(rows)==11, 'V2_SCENARIO_COUNT')
    for s, row, expected in zip(scenarios,rows,EXPECTED):
        require((s['id'],s['room'],s['route'],s['purpose'])==expected, 'V2_ROUTE_DRIFT')
        require((s['id'],s['room'],s['question'],s['route'],s['purpose'] or 'NONE')==row, 'V2_QUESTION_DOCUMENT_DRIFT')
        require(s['dependsOn']==({'A':'A1','B':'B1'}.get(s['room']) if s['id'] not in {'A1','B1'} else None), 'V2_DEPENDENCY_DRIFT')
    web = sum(s['purpose'] is not None for s in scenarios)
    reserved = Decimal('0.02')*len(scenarios)+Decimal('0.23')*web
    require(web==5 and reserved==Decimal(LIMITS['maximumReservationUsd'])
            and reserved<=Decimal(LIMITS['reservationCapUsd']), 'V2_RESERVATION_MISMATCH')
    result = dict(status='OFFLINE_REVIEW_PASS_LIVE_BLOCKED', scenarioCount=11,
                plannedClassification=11, plannedWeb=web, maximumReservationUsd=str(reserved),
                actualProviderCallsThisReview=0, serviceDatabaseCallsThisReview=0,
                newLiveReservations=0, paidExecutionApproved=False, liveReady=False,
                humanReview='PENDING', pricing='UNREFRESHED_PROPOSAL_NOT_EXECUTION_QUOTE',
                v1Status='BLOCKED_PRECONDITION', coverageGaps=data['coverageGaps'],
                sourceSha256={p:prior.sha(root/p) for p in FILES}, basisSha256=data['basisSha256'],
                previousPreparationSha256=prior.sha(root/prior.BASE/prior.PREPARED))
    path = root/RECEIPT
    if path.exists():
        require(prior.read_json(path)==result, 'V2_REVIEW_DRIFT_NO_REPIN')
    return result


def freeze(root=ROOT):
    result = review(root)
    path = root/RECEIPT
    if path.exists():
        require(prior.read_json(path)==result, 'V2_REVIEW_DRIFT_NO_REPIN')
    else:
        readiness.write_new(path,result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--freeze',action='store_true')
    group.add_argument('--live',action='store_true')
    args = parser.parse_args(argv)
    try:
        require(not args.live, 'V2_LIVE_NOT_IMPLEMENTED_NO_KEY_READ')
        result = freeze() if args.freeze else review()
        print(json.dumps({k:v for k,v in result.items() if not k.endswith('Sha256')},ensure_ascii=True))
        return 0
    except (prior.PreparationError,KeyError,ValueError,OSError):
        print('V2_REVIEW_BLOCKED_NO_KEY_READ; preserve receipts and inspect plan/source differences')
        return 2


if __name__=='__main__':
    raise SystemExit(main())
