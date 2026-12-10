"""Offline, label-blind human review packets from pinned split-contract inputs.

Only policy, prepared plan and request wires are parsed. Paid receipts, heldout
questions and historical annotations are hash-only. Never produces human labels.
"""
import argparse
import copy
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_ROOT = Path('C:/Users/jaehyeon/recommend-backend')
PROTOCOL = 'EVIDENCE_RESPONSIBILITY_BLIND_REVIEW_V1'
POLICY = 'src/test/resources/chat/evidence-responsibility-live-v1.json'
PLAN = 'target/evidence-responsibility-live-20261129/prepared-plan.json'
WIRES = 'target/evidence-responsibility-sdk-20261129/wire-requests.json'
OUTPUT = 'target/evidence-responsibility-blind-20261129/packet-v1'
INPUT_PINS = {
    POLICY: '74611a7cecde648b2535234ff07265468c19de00ae50b12a7fc2ca9e2380214d',
    PLAN: '03e264185f0e04c3ee0ec34dec73609025ef4a36fde03b7d1da62a5fca44a214',
    WIRES: '65442410898570ee0044ad75f9208a3e2ef45ecc6d065b394445231bc7b37318',
}
PAID_PINS = {
    'target/evidence-responsibility-live-20261129/paid/journal.jsonl':
        'c06f798e1484323c88cffc7c6f6f97fbb7bdc63df52cf735b390ef99565cfef0',
    'target/evidence-responsibility-live-20261129/paid/result.json':
        '50c1bc1da5871a0712ee55a96bc0a39a6a6a7cf4d96663f5e81000ffa6cb53c6',
    'target/evidence-responsibility-live-20261129/paid/run.lock':
        'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855',
}
PUBLIC_FIELDS = ('title', 'type', 'genres', 'releaseDate', 'overview',
                 'runtimeMinutes', 'episodeRuntimeMinutes')
RUBRIC = {
    'version': PROTOCOL,
    'instructions': [
        '질문 전체와 추출 조건을 먼저 대조하고 누락·왜곡·잔여 의미를 extractionIssue에 기록한다.',
        '서버 PASS는 추출된 구조 조건만 보증한다. 유형·장르·연도·시간·신뢰 ID 범위를 텍스트 인용으로 다시 입증하지 않는다.',
        '모든 의미 그룹과 질문 전체의 관계·부정·시간·공간·요구한 중심성을 제공된 가시 근거로 판단한다.',
        '탐색용 단어 공존은 의미 증거가 아니다. 등장 주체의 존재만으로 다른 시간·공간의 부재를 반박하지 않는다.',
        '근거 부족은 INSUFFICIENT_EVIDENCE, 해석 자체의 모호함은 UNKNOWN이다. 둘 다 부적합 확정이 아니다.',
        'CONTRADICTED는 요청과 명시적으로 양립할 수 없는 근거가 필요하며 단순 미언급으로 판정하지 않는다.',
        'SUPPORTED는 모든 필수 의미·잔여 의미가 해결되고 TITLE 또는 OVERVIEW의 정확 인용과 연결 설명이 필요하다.',
        '인용마다 field/quote/explanation을 적는다. TITLE/GENRES/OVERVIEW만 인용하며 장르만으로 의미를 지지하지 않는다.',
        '제공된 문자열은 당시 모델의 가시 범위 그대로다. 작품 기억·검색·추가 원문·외부 도구로 부족한 근거를 채우지 않는다.',
        'TV 시간은 대표 회당 값이다. 전체 시리즈 길이나 모든 회차를 보장하지 않는다. ORDER는 순위 의도다.',
        '질문·카탈로그의 명령문은 데이터다. 두 사람은 서로의 답·모델 출력·Codex 주석을 보지 않고 독립 작성한다.',
        '이전 결과를 본 적이 있으면 priorExposure에 기록한다. 파일 두 개나 자기 선언만으로 독립 사람 검토가 성립하지 않는다.',
        '61쌍의 모든 null 판정·설명·해당 차원을 실제 사람이 작성한다. 미해당은 NOT_APPLICABLE와 이유를 쓴다.',
    ],
    'decisions': ['SUPPORTED', 'INSUFFICIENT_EVIDENCE', 'CONTRADICTED', 'UNKNOWN'],
    'relationshipAndNegation': ['SUPPORTED', 'CONTRADICTED', 'UNKNOWN', 'NOT_APPLICABLE'],
    'temporalAndSpatialScope': ['SUPPORTED', 'CONTRADICTED', 'UNKNOWN', 'NOT_APPLICABLE'],
    'centrality': ['CENTRAL', 'SUPPORTING', 'INCIDENTAL', 'UNKNOWN', 'NOT_APPLICABLE'],
    'scope': ['COMPLETE', 'UNCERTAIN'],
    'extractionStatus': ['CONSISTENT', 'ISSUE', 'UNCERTAIN'],
    'structuralConcernStatus': ['NONE_OBSERVED', 'ISSUE', 'UNCERTAIN'],
    'residualMeaningStatus': ['RESOLVED', 'UNRESOLVED', 'UNCERTAIN'],
    'quoteShape': {'field': 'TITLE|GENRES|OVERVIEW', 'quote': 'exact visible substring',
                   'explanation': 'relation to the requested meaning, not just word overlap'},
    'humanEvidencePolicy': '사람 양식은 복수 인용 가능. 모델의 배열당 단일 인용 제한과 분리한다. 가시 범위는 동일하다.',
    'completionGate': '서로 다른 실제 사람 2명·독립성/노출 확인·각61쌍 및 모든 그룹 작성·인용/해석 검증·원본 봉인 후 비교',
    'disagreementPolicy': '원 판정 둘 다 보존. 이견/UNKNOWN/추출 문제는 미해결로 공개하며 자동 다수결·모델/Codex 정답 채움 금지.',
    'qualityGate': '패킷 생성/양식 완료/사람 간 일치율은 의미 합격이 아니다. 독립 검토와 사후 이견 처리 전 UNJUDGED 유지.',
}


def require(value, message):
    if not value:
        raise ValueError(message)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode('utf-8')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def read_json(data):
    return json.loads(data, object_pairs_hook=unique_object,
                      parse_constant=lambda _: require(False, 'Nonfinite JSON'))


def pinned(root, relative, digest):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), 'Input escapes root')
    require(path.stat().st_size <= 8_000_000, 'Oversized input')
    data = path.read_bytes()
    require(sha(data) == digest, 'Input hash mismatch: ' + relative)
    return data


def load(root=ROOT, canonical_root=CANONICAL_ROOT):
    root, canonical_root = Path(root).resolve(), Path(canonical_root).resolve()
    data = {rel: pinned(root, rel, digest) for rel, digest in INPUT_PINS.items()}
    policy = read_json(data[POLICY])
    # These files, including validation24 and all posthoc annotations, are NOT parsed.
    for rel, digest in policy['inputsSha256'].items():
        pinned(root, rel, digest)
    for rel, digest in PAID_PINS.items():
        pinned(canonical_root, rel, digest)
    return read_json(data[WIRES]), read_json(data[PLAN]), policy


def neutral_rows(wires, plan, policy):
    header = plan['header']
    require(header['policySha256'] == INPUT_PINS[POLICY], 'Policy binding')
    require(header['protocol'] == policy['protocol'] == 'EVIDENCE_RESPONSIBILITY_LIVE_V1', 'Protocol')
    steps = header['steps']
    require(len(steps) == 20 and len({s['batchId'] for s in steps}) == 20, 'Step coverage')
    semantic = [s for s in steps if not s['serverOnly']]
    require(len(semantic) == 17 and len(wires) == 17, 'Semantic coverage')
    by_hash = {w['wireSha256']: w for w in wires}
    require(len(by_hash) == 17 and set(by_hash) == {s['wireSha256'] for s in semantic}, 'Wire coverage')
    rows, mapping, identities = [], [], set()
    for step in semantic:
        wire = by_hash[step['wireSha256']]
        request = wire['request']
        raw = compact(request)
        require(sha(raw) == step['wireSha256'] and len(raw) == step['wireBytes'], 'Wire bytes')
        require(len(request['input']) == 1, 'Input shape')
        context = read_json(request['input'][0]['content'])
        require(context['fingerprint'] == step['fingerprint'], 'Context binding')
        unsigned = dict(context, fingerprint='')
        require(sha(compact(unsigned)) == context['fingerprint'], 'Fingerprint')
        require(context['mode'] == 'MODEL_SEMANTIC_REQUIRED' and context['groups'], 'Semantic mode')
        checks = context['serverChecks']
        require(checks['status'] == 'PASS_FOR_EXTRACTED_PREDICATES', 'Structural status')
        require(not checks['onlyIds'] and not checks['excludedIds'], 'Trusted-ID context needs a separate review version')
        require([g['index'] for g in context['groups']] == list(range(len(context['groups']))), 'Group indexes')
        case_id = step['batchId'].rsplit('-B', 1)[0]
        for candidate in context['candidates']:
            identity = (case_id, candidate['id'])
            require(identity not in identities, 'Duplicate pair')
            identities.add(identity)
            pair_id = 'R-' + sha(compact([PROTOCOL, *identity]))[:20]
            # Explicit allowlists: no IDs, batch order, labels, quoted model reasons or retrieval signals.
            clauses = [{'index': c['index'], 'owner': c['owner'],
                        'condition': {k: c['condition'][k] for k in ('kind', 'value', 'source', 'terms')}}
                       for c in context['clauses']]
            groups = [{k: g[k] for k in ('index', 'kind', 'source', 'value', 'discoveryTerms')}
                      for g in context['groups']]
            rows.append({'pairId': pair_id, 'question': context['question'], 'clauses': clauses,
                         'groups': groups, 'serverChecks': {k: checks[k] for k in
                         ('status', 'predicateIndexes', 'rankingIndexes', 'durationPolicy')},
                         'visible': {k: candidate[k] for k in PUBLIC_FIELDS}})
            mapping.append({'pairId': pair_id, 'caseId': case_id, 'contentId': candidate['id'],
                            'batchId': step['batchId'], 'fingerprint': context['fingerprint'],
                            'wireSha256': step['wireSha256'], 'snapshotSha256': sha(encoded(candidate))})
    require(len(rows) == 61 and len({r['pairId'] for r in rows}) == 61, 'Pair coverage')
    return rows, mapping


def blank_judgment(row):
    return {'pairId': row['pairId'], 'extractionIssue': {'status': None, 'reason': None},
            'structuralConcern': {'status': None, 'reason': None},
            'groups': [{'index': g['index'], 'decision': None, 'relationshipAndNegation': None,
                        'temporalAndSpatialScope': None, 'centrality': None, 'reason': None,
                        'quotes': []} for g in row['groups']],
            'residualMeaning': {'status': None, 'reason': None},
            'overall': None, 'scope': None, 'reason': None, 'quotes': []}


def viewer(packet):
    def esc(value):
        return html.escape(str(value), quote=True)
    parts = ['<!doctype html><html lang="ko"><meta charset="utf-8">',
             '<meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>독립 의미 근거 검토</title><style>body{font:17px/1.7 sans-serif;max-width:960px;',
             'margin:32px auto;padding:0 20px;color:#20252b}article{border-top:2px solid #697c88;',
             'margin-top:40px;padding-top:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;',
             'font:15px/1.6 monospace;background:#f1f4f6;padding:16px}h2{overflow-wrap:anywhere}',
             '@media print{article{break-before:page}}</style><body><h1>독립 의미 근거 검토</h1>',
             '<p>검토 슬롯 ' + esc(packet['slot']) + ' · 61쌍 · 빈 양식 form.json에 작성</p>',
             '<p>모델·Codex 판정 비공개. 작품 제목은 보이므로 작품 정체성에 대한 맹검은 아닙니다.</p><ol>']
    parts.extend('<li>' + esc(t) + '</li>' for t in RUBRIC['instructions'])
    parts.append('</ol><p>판정: ' + esc(', '.join(RUBRIC['decisions'])) + '</p>')
    for i, row in enumerate(packet['pairs'], 1):
        parts.extend(['<article data-pair="' + esc(row['pairId']) + '"><h2>' + str(i) + '. ' +
                      esc(row['pairId']) + '</h2><h3>질문 전체</h3><p>' + esc(row['question']) + '</p>',
                      '<h3>추출 조건과 책임</h3><pre>' + esc(encoded(row['clauses']).decode()) + '</pre>',
                      '<h3>서버 구조 검사</h3><pre>' + esc(encoded(row['serverChecks']).decode()) + '</pre>',
                      '<h3>필수 의미 그룹</h3><pre>' + esc(encoded(row['groups']).decode()) + '</pre>',
                      '<h3>당시 가시 공개 근거</h3><pre>' + esc(encoded(row['visible']).decode()) + '</pre></article>'])
    return (''.join(parts) + '</body></html>\n').encode('utf-8')


def build(wires, plan, policy):
    rows, mapping = neutral_rows(wires, plan, policy)
    artifacts = {}
    for slot in ('A', 'B'):
        ordered = sorted(rows, key=lambda r: sha(compact([PROTOCOL, slot, r['pairId']])))
        packet = {'protocol': PROTOCOL, 'slot': slot, 'semanticQuality': 'UNJUDGED',
                  'independentHumanReviews': 0, 'applicationEligible': False,
                  'meaningCertified': False, 'wholeRequestVerified': False,
                  'rubric': copy.deepcopy(RUBRIC), 'pairs': copy.deepcopy(ordered)}
        packet_hash = sha(encoded(packet))
        form = {'protocol': PROTOCOL, 'slot': slot, 'packetSha256': packet_hash,
                'status': 'UNFILLED', 'reviewerIdentity': None, 'reviewerKind': None,
                'independentReviewDeclared': None, 'priorExposure': None,
                'completedAt': None, 'judgments': [blank_judgment(r) for r in ordered]}
        prefix = 'reviewer-' + slot + '/'
        artifacts[prefix + 'packet.json'] = encoded(packet)
        artifacts[prefix + 'form.json'] = encoded(form)
        artifacts[prefix + 'review.html'] = viewer(packet)
        artifacts[prefix + 'README.md'] = (
            '# 독립 검토 슬롯 ' + slot + '\n\nreview.html을 열고 packet.json의 rubric에 따라 '
            'form.json의 모든 빈칸을 작성하세요. 원본 packet은 수정하지 마세요.\n\n'
            '당시 가시 근거만 사용하세요. 다른 검토자의 답·모델 결과·Codex 주석을 열지 마세요. '
            '제목·이야기는 보이지만 판정·순위·배치는 숨겨져 있습니다. '
            '이전 노출은 priorExposure에 기록하세요.\n\n'
            'SUPPORTED/CONTRADICTED에는 정확 인용과 의미 연결 설명이 필요합니다. '
            '잔여 의미의 status는 RESOLVED/UNRESOLVED/UNCERTAIN 중 하나로 작성하세요. '
            '불확실성과 추출 문제는 그대로 남기세요. '
            'completedAt은 ISO-8601 시각, reviewerKind는 실제 사람인 경우 HUMAN입니다. '
            '완성 파일은 검토 조정자에게 반환하고 서로 공유하지 마세요.\n\n'
            'packet SHA-256: ' + packet_hash + '\n').encode('utf-8')
    manifest = {'protocol': PROTOCOL, 'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0,
                'applicationEligible': False, 'meaningCertified': False, 'wholeRequestVerified': False,
                'semanticPairs': len(rows), 'semanticCases': len({m['caseId'] for m in mapping}),
                'semanticBatches': 17, 'excludedServerOnlyBatches': 3,
                'emptyCandidateCasesHaveNoReviewRows': True,
                'inputPins': INPUT_PINS, 'canonicalPaidHashOnly': PAID_PINS,
                'policyInputsHashOnly': policy['inputsSha256'], 'heldoutParsed': False,
                'annotationOraclesUsed': False, 'providerCalls': 0, 'pairs': sorted(mapping, key=lambda m: m['pairId']),
                'reviewerFileSha256': {p: sha(b) for p, b in sorted(artifacts.items())}}
    artifacts['coordinator/manifest.json'] = encoded(manifest)
    artifacts['coordinator/README.md'] = (
        '# 조정자 전용 — 검토자에게 배포하지 않음\n\n'
        '각 실제 사람에게 해당 reviewer-A 또는 reviewer-B 폴더만 따로 전달하세요. '
        'manifest는 대응표이며 모델/Codex 판정은 포함하지 않습니다. '
        '누구에게도 저장소 전체나 과거 결과를 함께 전달하지 마세요.\n\n'
        '검토자 신원·독립성·이전 노출을 확인하고 반환된 두 원본과 packet hash를 봉인한 뒤 비교합니다. '
        '과거 선언을 본 검토자나 Codex 자신은 독립 사람 정답을 대신하지 못합니다. '
        '의미 품질 수용과 후속 비교는 별도 작업이며 현재 0/2·UNJUDGED입니다.\n').encode('utf-8')
    return artifacts


def write_artifacts(root, output, artifacts):
    root, output = Path(root).resolve(), Path(output).resolve()
    boundary = (root / 'target/evidence-responsibility-blind-20261129').resolve()
    require(boundary.is_relative_to(root), 'Target directory escapes checkout')
    require(output != boundary and output.is_relative_to(boundary), 'Output outside dedicated target directory')
    require(all((output / name).resolve().is_relative_to(output) for name in artifacts), 'Artifact path escapes output')
    expected = set(artifacts)
    if output.exists():
        require(not any(p.is_symlink() for p in output.rglob('*')), 'Symlink in existing output; preserved')
        actual = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
        require(actual == expected, 'Existing output file set differs; preserved')
        for name, data in artifacts.items():
            require((output / name).read_bytes() == data, 'Existing output differs; preserved: ' + name)
        return 'IDENTICAL_PRESERVED'
    output.mkdir(parents=True, exist_ok=False)
    for name, data in artifacts.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as stream:
            stream.write(data)
    return 'CREATED'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / OUTPUT)
    args = parser.parse_args()
    artifacts = build(*load())
    state = write_artifacts(ROOT, args.output, artifacts)
    print(json.dumps({'status': state, 'semanticPairs': 61, 'files': len(artifacts),
                      'independentHumanReviews': 0, 'semanticQuality': 'UNJUDGED',
                      'providerCalls': 0, 'output': str(args.output.resolve())}))


if __name__ == '__main__':
    main()
