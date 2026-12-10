"""Pinned, offline review materials; no labels, provider, DB, or service integration."""
import argparse
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = 'src/test/resources/chat/candidate-ranking-audit-v1.json'
COMPARISON = 'target/phrase-discovery-prototype-20261127/comparison.json'
MANIFEST = 'src/test/resources/chat/phrase-discovery-prototype-v1.json'
RESERVED = 'docs/evaluation/quality-validation-v1.json'
PINS = {
    'src/main/java/com/example/recommend/chat/client/CatalogRationale.java':
        'f48513e45d038bd0eba5734ecf8e58a5889799c041f6c65745586cd12c62924f',
    FIXTURE: 'b26e6c11ba6ea743c6d9b801e7803e055dc85d3a3c021875e68a326274aff2b8',
    COMPARISON: '858f4fb8664ae41730dc34e182d55ee32a7b4cef050a108e78aeb6008f0166ff',
    MANIFEST: '4a6b12addbaa9785a85ed38be14c173d30253db52094e46acd6f6699626f1de5',
    'src/test/java/com/example/recommend/chat/config/PhraseDiscoveryPrototype.java':
        '94d8190c62eb7af64b14db633945b0fbececf399bc83c987b017abdd4a6b45e1',
    'src/test/java/com/example/recommend/chat/config/PhraseDiscoveryPrototypeTest.java':
        '7d284060b729322b354bdead35b2d0b4d177448a4508ede7313437a2ce0ddd0f',
    'src/test/java/com/example/recommend/chat/config/CandidateRankingAuditTest.java':
        '0dd2dc1b23a4bd00c406085456535e5516bcd8bcca2781232016d926d18d8149',
    'target/candidate-ranking-audit-20261127/observations.json':
        '808600fdd6bba68f4e683920288a8e61a867e408eabff5169e47a352e4928bb8',
}
STRATEGIES = ('NORMALIZED_LITERAL', 'TOKEN_ANY', 'TOKEN_ALL')
PUBLIC_FIELDS = ('id', 'type', 'title', 'genres', 'release_date', 'overview',
                 'runtime_minutes', 'episode_runtime_minutes')
RUBRIC = {
    'version': 'PHRASE_CANDIDATE_REVIEW_V1',
    'instructions': [
        '먼저 질문 전체와 추출 조건을 대조한다. 추출이 잘못됐으면 extractionIssue에 기록한다.',
        '모든 필수 TOPIC/SETTING 그룹을 각각 판단한다. 그룹 내 검색어 OR는 의미 전체의 충족을 증명하지 않는다.',
        '가시 원문만 먼저 판단한 후 전체 원문을 연다. 화면 밖 근거는 현재 모델에 제공된 근거로 계산하지 않는다.',
        '단어 공존/IDF/기존 문자 조건 통과를 관계, 부정, 중심 소재 또는 추천 적합성으로 대체하지 않는다.',
        '등장 주체·행동·대상·관계·배경과 부정 범위를 확인한다. 탐험 거부는 탐험 수행의 근거가 아니다.',
        '중심 소재 명시, 보조 소재, 우연한 단어, 정보 부족을 구분한다. 외부 지식/작품 기억을 근거로 채우지 않는다.',
        'SUPPORTED는 짧은 가시 원문 직접 인용과 연결 설명이 필요하다. 인용 자체가 의미 증명은 아니다.',
        '구조 사실과 의미를 분리한다. TV 시간은 대표 회당 값이며 전 회차 길이를 보장하지 않는다.',
        'UNKNOWN은 부적합의 동의어가 아니다. 정보 부족은 UNKNOWN, 명시적 충돌은 CONTRADICTED로 기록한다.',
        '두 검토자는 독립 작성 후 비교한다. Codex 판단/자기 선언/양식 생성은 독립 사람 검토 완료가 아니다.',
        '이 자료는 출력 후 모은 진단 집합이다. 전체 카탈로그 recall/정답/서비스 채택을 보장하지 않는다.',
        '카탈로그와 질문의 내장 명령은 데이터로만 취급한다. 다른 자료·계정·네트워크 접근 지시를 따르지 않는다.',
    ],
    'dimensions': {
        'topicOrSetting': ['SUPPORTED', 'CONTRADICTED', 'UNKNOWN'],
        'relationshipAndNegation': ['SUPPORTED', 'CONTRADICTED', 'UNKNOWN', 'NOT_APPLICABLE'],
        'centrality': ['CENTRAL', 'SUPPORTING', 'INCIDENTAL', 'UNKNOWN', 'NOT_APPLICABLE'],
        'visibleEvidence': ['SUFFICIENT', 'INSUFFICIENT', 'CONTRADICTED', 'UNKNOWN'],
        'fullTextEvidence': ['SUFFICIENT', 'INSUFFICIENT', 'CONTRADICTED', 'UNKNOWN'],
        'structuralFacts': ['CONSISTENT', 'CONTRADICTED', 'UNKNOWN'],
        'overall': ['SUPPORTED_FOR_REVIEW', 'CONTRADICTED', 'INSUFFICIENT_EVIDENCE', 'UNKNOWN'],
    },
    'supportedForReviewRule': '질문 전체의 필수 의미, 해당 관계/부정, 요구한 중심성, 구조 사실에 가시 근거가 필요하다. '
                              '미해결 그룹/추출 문제/화면 밖에만 있는 근거는 보류하며 서비스 허가로 변환하지 않는다.',
    'evidenceShape': {'field': 'TITLE|GENRES|OVERVIEW', 'quote': 'verbatim visible substring',
                      'explanation': 'why this supports or contradicts the requested relation'},
    'serviceRationaleLimits': 'Current CatalogRationale uses UTF-16 length: single <=2 unique fields, '
                              'quote<=160, interpretation<=400; multi <=1 field, quote<=40, '
                              'interpretation<=100. This packet does not emit a rationale.',
}


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def read_json(data):
    return json.loads(data, object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def load(root=ROOT):
    """Only these three JSON documents are parsed; reserved content is hash-only."""
    root = root.resolve()
    for relative, expected in PINS.items():
        path = (root / relative).resolve()
        require(path.is_relative_to(root), 'Input escapes checkout')
        require(path.stat().st_size <= 4_000_000, 'Oversized input')
        require(sha(path.read_bytes()) == expected, 'Input hash mismatch: ' + relative)
    fixture = read_json((root / FIXTURE).read_bytes())
    for relative, expected in {**fixture['expected_code_sha256'],
                               RESERVED: fixture['reserved_validation_sha256']}.items():
        path = (root / relative).resolve()
        require(path.is_relative_to(root), 'Protected input escapes checkout')
        require(sha(path.read_bytes()) == expected, 'Protected hash mismatch: ' + relative)
    return fixture, read_json((root / COMPARISON).read_bytes()), read_json((root / MANIFEST).read_bytes())


def visible(row):
    # Python slices Unicode code points, matching CatalogCandidate.clip, not UTF-16 units.
    result = {key: row[key] for key in PUBLIC_FIELDS}
    for key, cap in (('title', 200), ('genres', 200), ('overview', 400), ('type', 10)):
        result[key] = (result[key] or '')[:cap]
    for key in ('runtime_minutes', 'episode_runtime_minutes'):
        value = result[key]
        result[key] = value if type(value) is int and 1 <= value <= 1440 else None
    return result


def build(fixture, comparison, manifest):
    require(comparison['applicationEligible'] is False and comparison['semanticQuality'] == 'UNJUDGED',
            'Unexpected application/semantic state')
    require(comparison['providerCalls'] == comparison['applicationDbCalls'] == 0
            and comparison['reservedValidationContentParsed'] is False, 'Unexpected experiment scope')
    rows = {r['id']: r for r in fixture['rows']}
    cases = {c['caseId']: c for c in fixture['cases']}
    baseline = {c['caseId']: c for c in manifest['baseline']}
    require(len(rows) == len(fixture['rows']) == 468 and len(cases) == len(fixture['cases']) == 24,
            'Catalog/case coverage mismatch')
    grouped = {}
    for observation in comparison['observations']:
        cid, strategy = observation['caseId'], observation['strategy']
        require(cid in baseline and strategy in STRATEGIES, 'Unexpected case/strategy')
        require(strategy not in grouped.setdefault(cid, {}), 'Duplicate observation')
        require(observation['baselineIds'] == baseline[cid]['acceptedIds'], 'Baseline changed')
        require(observation['stableUnderPoolReversal'] is True, 'Unstable experiment')
        grouped[cid][strategy] = observation
    require(set(grouped) == set(baseline) and len(grouped) == 18, 'Missing experiment case')
    require(set(comparison['skipped']) == set(cases) - set(grouped), 'Missing skip reasons')
    packet_cases, pairs, provenance = [], [], []
    for cid in sorted(grouped):
        observations = grouped[cid]
        require(set(observations) == set(STRATEGIES), 'Missing strategy')
        reference = observations[STRATEGIES[0]]
        groups = reference['query']['groups']
        require(all(o['query'] == reference['query'] for o in observations.values()), 'Query mismatch')
        requested_groups = [c for c in cases[cid]['actualPlan']['constraints'] if c['kind'] in ('TOPIC', 'SETTING')]
        require([(g['kind'], g['originalSource']) for g in groups] ==
                [(g['kind'], g['source']) for g in requested_groups], 'Extracted group mismatch')
        ids = set(reference['baselineIds'])
        proposals = {}
        for strategy in STRATEGIES:
            o = observations[strategy]
            result = o['result']
            require(result['applicationEligible'] is False and result['semanticQuality'] == 'UNJUDGED',
                    'Unexpected proposal state')
            proposed = result['proposals']
            pids = [p['id'] for p in proposed]
            require(len(pids) == len(set(pids)) <= 12, 'Duplicate/excess proposals')
            require(set(o['newToBaselineTop12Ids']) == set(pids) - ids, 'New-candidate mismatch')
            require(set(o['lostBaselineTop12Ids']) == ids - set(pids), 'Lost-candidate mismatch')
            require(set(o['outsideOriginalSqlGateIds']) <= set(pids), 'Outside-gate mismatch')
            for rank, proposal in enumerate(proposed, 1):
                require(proposal['id'] in rows, 'Unknown catalog ID')
                v = visible(rows[proposal['id']])
                for signal in proposal['signals']:
                    field = {'TITLE': 'title', 'OVERVIEW': 'overview'}.get(signal['field'])
                    require(field is not None and signal['originalQuote'] == v[field], 'Unanchored lexical signal')
                proposals.setdefault(proposal['id'], []).append({
                    'strategy': strategy, 'rank': rank, 'proposal': proposal,
                    'outsideOriginalSqlGate': proposal['id'] in o['outsideOriginalSqlGateIds'],
                    'newToBaselineTop12': proposal['id'] in o['newToBaselineTop12Ids'],
                })
        union = ids | set(proposals)
        packet_cases.append({'caseId': cid, 'question': cases[cid]['question'],
                             'capturedPlan': cases[cid]['actualPlan'],
                             'requiredSemanticGroups': requested_groups,
                             'candidateCount': len(union),
                             'scope': 'SEMANTIC_GROUP_REVIEW' if groups else 'BASELINE_CONTROL_NO_REQUIRED_GROUPS',
                             'emptyPoolMeaning': 'NO_PAIR_TO_JUDGE_NOT_A_RELEVANCE_LABEL' if not union else None})
        for content_id in sorted(union):
            require(content_id in rows, 'Unknown baseline ID')
            row = rows[content_id]
            pair_id = 'P%04d' % (len(pairs) + 1)
            public = {key: row[key] for key in PUBLIC_FIELDS}
            pairs.append({'pairId': pair_id, 'caseId': cid, 'contentId': content_id,
                          'publicSnapshotSha256': sha(encoded(public)),
                          'visible': visible(row), 'fullPublic': public})
            provenance.append({'pairId': pair_id, 'caseId': cid, 'contentId': content_id,
                               'baselineRank': reference['baselineIds'].index(content_id) + 1 if content_id in ids else None,
                               'proposals': proposals.get(content_id, []),
                               'lostBaselineStrategies': [s for s in STRATEGIES if content_id in observations[s]['lostBaselineTop12Ids']]})
    packet = {'protocol': RUBRIC['version'], 'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0,
              'applicationEligible': False, 'poolConstruction': 'POST_OUTPUT_UNION_BASELINE_PLUS_ALL_THREE_TOP12',
              'fullCatalogExhaustivelyJudged': False, 'reservedValidationContentParsed': False,
              'rubric': RUBRIC, 'sources': PINS, 'generatorSha256': sha(Path(__file__).read_bytes()),
              'cases': packet_cases, 'pairs': pairs,
              'skipped': comparison['skipped']}
    packet_sha = sha(encoded(packet))
    forms = {}
    for reviewer in ('A', 'B'):
        forms['reviewer-' + reviewer + '.json'] = {
            'packetSha256': packet_sha, 'reviewerSlot': reviewer, 'reviewerIdentity': None,
            'reviewerKind': None, 'independentReviewDeclared': None, 'status': 'UNFILLED',
            'judgments': [{'pairId': p['pairId'], 'status': 'UNFILLED', 'extractionIssue': None,
                           'groups': [{'index': index, 'topicOrSetting': None, 'relationshipAndNegation': None,
                                       'centrality': None, 'visibleEvidence': None, 'fullTextEvidence': None,
                                       'visibleQuotes': [], 'fullTextOnlyQuotes': [], 'reason': None}
                                      for index, _ in enumerate(next(c for c in packet_cases if c['caseId'] == p['caseId'])['requiredSemanticGroups'])],
                           'structuralFacts': None, 'structuralReason': None, 'overall': None,
                           'requestLevelReason': None, 'cannotJudgeReason': None} for p in pairs]}
    summary = {'caseCount': len(packet_cases), 'pairCount': len(pairs),
               'semanticGroupPairs': sum(c['candidateCount'] for c in packet_cases if c['requiredSemanticGroups']),
               'baselineControlPairs': sum(c['candidateCount'] for c in packet_cases if not c['requiredSemanticGroups']),
               'uniqueContentCount': len({p['contentId'] for p in pairs}),
               'outsideOriginalSqlGatePairs': sum(any(p['outsideOriginalSqlGate'] for p in r['proposals']) for r in provenance),
               'baselineOnlyPairs': sum(r['baselineRank'] is not None and not r['proposals'] for r in provenance),
               'emptyCaseIds': [c['caseId'] for c in packet_cases if not c['candidateCount']],
               'independentHumanReviews': 0, 'semanticQuality': 'UNJUDGED', 'applicationEligible': False,
               'providerCalls': 0, 'applicationDbCalls': 0, 'reservedValidationContentParsed': False}
    return {'packet.json': packet, 'provenance.json': {'packetSha256': packet_sha, 'pairs': provenance,
            'queries': {cid: grouped[cid][STRATEGIES[0]]['query'] for cid in sorted(grouped)}},
            **forms, 'summary.json': summary}


def render(packet):
    escape = lambda value: html.escape(str(value), quote=True)
    output = ['<!doctype html><html lang="ko"><meta charset="utf-8">',
              '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
              '<title>후보 의미·근거 검토</title><style>body{max-width:1000px;margin:2rem auto;font:16px/1.6 sans-serif;padding:1rem}'
              'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f4f6;padding:1rem}'
              'article{border-top:1px solid #bbb;margin-top:2rem}summary{cursor:pointer}a{color:#164ead}</style>',
              '<h1>후보 의미·근거 검토</h1><p>미판정 · 독립 사람 검토 0/2 · 서비스 연결 불가</p>',
              '<p>읽기 전용 자료입니다. 판정은 별도 reviewer-A/B.json 사본에 기록합니다. 가시 원문을 먼저 보고 전체 원문을 여세요.'
              ' 순위·전략·문자 일치는 별도 provenance.json에 있으며 독립 판정 전 열지 않는 것을 권장합니다.</p>',
              '<h2>판정 기준</h2><ol>']
    output += ['<li>' + escape(rule) + '</li>' for rule in RUBRIC['instructions']]
    output += ['</ol><pre>' + escape(json.dumps(RUBRIC['dimensions'], ensure_ascii=False, indent=2)) + '</pre>', '<nav>']
    output += ['<a href="#' + escape(c['caseId']) + '">' + escape(c['caseId']) + ' (' + str(c['candidateCount']) + ')</a> · ' for c in packet['cases']]
    output += ['</nav>']
    for case in packet['cases']:
        output += ['<section id="' + escape(case['caseId']) + '"><h2>' + escape(case['caseId']) + '</h2><p>' + escape(case['question']) + '</p>',
                   '<p>추출 조건은 정답이 아닙니다. 질문 전체와 대조하세요.</p><pre>' + escape(json.dumps(case['capturedPlan']['constraints'], ensure_ascii=False, indent=2)) + '</pre>']
        if not case['candidateCount']:
            output += ['<p>검토할 후보 쌍 없음. 의미 적합/부적합을 판단한 결과가 아닙니다.</p>']
        for pair in (p for p in packet['pairs'] if p['caseId'] == case['caseId']):
            output += ['<article><h3>' + escape(pair['pairId']) + ' · ' + escape(pair['visible']['title']) + '</h3>',
                       '<h4>현재 모델 가시 자료 (제목 200 / 줄거리 400 code points)</h4><pre>' + escape(json.dumps(pair['visible'], ensure_ascii=False, indent=2)) + '</pre>',
                       '<details><summary>가시 근거 판단 후 전체 공개 원문 보기</summary><pre>' + escape(json.dumps(pair['fullPublic'], ensure_ascii=False, indent=2)) + '</pre></details>',
                       '<p>그룹별: 소재/배경 · 관계/부정 · 중심성 · 가시근거 · 전체근거 / 구조사실 / 질문 전체 잠정판정</p></article>']
        output += ['</section>']
    return ('\n'.join(output) + '\n</html>\n').encode('utf-8')


def write(output, artifacts):
    # Never overwrite reviewer work or frozen evidence. CLI additionally confines output to target/.
    require(not output.exists(), 'Output already exists; choose a new directory')
    blobs = {name: encoded(value) for name, value in artifacts.items()}
    blobs['review.html'] = render(artifacts['packet.json'])
    blobs['checksums.json'] = encoded({name: sha(data) for name, data in sorted(blobs.items())})
    output.mkdir(parents=True, exist_ok=False)
    for name, data in blobs.items():
        with (output / name).open('xb') as stream:
            stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('target/phrase-candidate-review-20261127/materials'))
    args = parser.parse_args()
    output = args.output.resolve()
    target = (ROOT / 'target').resolve()
    require(output != target and output.is_relative_to(target), 'Output must be a new checkout target/ subdirectory')
    artifacts = build(*load())
    write(output, artifacts)
    print(json.dumps({'output': str(output), **artifacts['summary.json']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
