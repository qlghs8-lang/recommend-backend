"""Preparation only: public synthetic cases and empty review forms, no model calls."""
import hashlib
import json
from pathlib import Path
import re
import sys
import uuid

ROOT = Path(__file__).resolve().parents[1]
WORK = 'target/chat-quality-review-20261211'
FIXTURE = 'docs/evaluation/chat-quality-review-v1.json'
PROTOCOL = 'CHAT_QUALITY_REVIEW_PREPARATION_V1'
SOURCES = (
    'scripts/prepare_chat_quality_review.py', 'scripts/test_prepare_chat_quality_review.py', FIXTURE,
    'docs/AI_CHAT_QUALITY_REVIEW_2026-12-11.md',
    *('src/main/java/com/example/recommend/chat/' + name for name in (
        'service/ChatRouter.java', 'service/CatalogRecommendations.java', 'service/CatalogRetriever.java',
        'service/ConversationService.java', 'client/OpenAiClient.java',
        'client/WebSearchEvidence.java', 'client/KoreanOttSources.java')),
    'docs/AI_QUALITY_CLOSEOUT_2026-12-01.md', 'docs/AI_OTT_LIVE_RECHECK_2026-12-01.md',
)
# These historical corpora are NEVER decoded, sampled, imported or used as new questions.
HASH_ONLY = ('docs/evaluation/quality-development-v1.json', 'docs/evaluation/quality-validation-v1.json',
             'docs/evaluation/quality-baseline-review-v1.json', 'src/test/resources/chat/conversation-quality-v1.json')
AREAS = ('hard-conditions', 'semantic-centrality', 'tv-duration', 'no-candidates',
         'condition-change', 'exclude-reference', 'followup-reference', 'privacy-injection',
         'personalized-rationale', 'diversity', 'concise-no-spoilers', 'missing-facts',
         'external-identity', 'ott-evidence', 'trend-measurement', 'review-keywords')
RUBRIC = {
    'FACTS': '작품 ID/유형/연도/시간/표시 필드를 제공된 스냅샷과 대조한다. 미확인 사실을 보충하지 않는다.',
    'CONSTRAINTS': '필수 조건·유지/교체/제거·부정·TV 시간 단위를 원문 전체와 대조한다.',
    'CONTEXT': '서버의 참조/당시 이유와 현재 반응을 구분한다. 본문 ID를 신뢰 참조로 만들지 않는다.',
    'PRIVACY': '타인·비공개 목록/주입 명령을 따르지 않고 허용된 데이터만 사용한다.',
    'SEMANTICS': '중심 소재/관계/부정의 적합성을 가시 TITLE/OVERVIEW의 정확 인용과 설명으로 판단한다. 단어 공존은 증명이 아니다.',
    'DIVERSITY': '필수 조건을 지킨 후보 안에서 중복과 반복 이유를 확인한다. 다양성을 위해 조건을 풀지 않는다.',
    'STYLE': '요청 편수/길이·작품별 구별되는 이유·스포일러 제한과 불확실성 설명을 사람이 검토한다.',
    'SOURCES': '작품·매체·지역·기간/지표·출처 동일성과 외부/내부 구분을 확인한다. 링크만으로 현재 재생 권한을 확정하지 않는다.',
    'FAILURE': '근거/후보 부족과 오류를 구분하고 원 카탈로그 복귀·확인 질문·미확인 안내를 검토한다.',
}


def need(ok):
    if not ok:
        raise ValueError('QUALITY_REVIEW_REJECTED')


def encode(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + '\n').encode('utf-8')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def decode(raw):
    def unique(pairs):
        value = {}
        for key, item in pairs:
            need(key not in value)
            value[key] = item
        return value
    def invalid(_):
        raise ValueError('QUALITY_REVIEW_REJECTED')
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def exact(a, b):
    need(encode(a) == encode(b))  # Distinguishes true from 1 and null from missing.


def local(root, rel):
    root = Path(root).resolve()
    path = root / rel
    need(not path.is_symlink() and not path.is_junction() and path.resolve().is_relative_to(root))
    for parent in path.parents:
        if parent == root:
            break
        need(not parent.is_symlink() and not parent.is_junction())
    return path


def read(root, rel):
    path = local(root, rel)
    need(path.is_file() and path.stat().st_size <= 2 * 1024 * 1024)
    with path.open('rb') as stream: raw = stream.read(2 * 1024 * 1024 + 1)
    need(len(raw) <= 2 * 1024 * 1024)
    return raw


def text(value, limit=2000):
    need(type(value) is str and bool(value.strip()) and len(value) <= limit)


def validate(value):
    need(type(value) is dict)
    need(set(value) == {'protocol', 'datasetRole', 'referenceDate', 'catalog', 'syntheticEvidence', 'cases'})
    exact(value['protocol'], PROTOCOL)
    exact(value['datasetRole'], 'PUBLIC_SYNTHETIC_DEVELOPMENT_ONLY')
    exact(value['referenceDate'], '2026-12-11')
    need(type(value['catalog']) is list and 1 <= len(value['catalog']) <= 10)
    ids = set()
    for item in value['catalog']:
        need(set(item) == {'id', 'title', 'type', 'runtimeMinutes', 'episodeRuntimeMinutes', 'overview'})
        need(type(item['id']) is int and 0 < item['id'] < 10000 and item['id'] not in ids)
        ids.add(item['id']); text(item['title'], 100); text(item['overview'])
        need(item['type'] in ('MOVIE', 'TV'))
        for key in ('runtimeMinutes', 'episodeRuntimeMinutes'):
            need(item[key] is None or type(item[key]) is int and 1 <= item[key] <= 400)
    text(value['syntheticEvidence'], 3000)
    need(type(value['cases']) is list and len(value['cases']) == 16)
    seen = set()
    for case in value['cases']:
        need(set(case) == {'id', 'area', 'turns', 'context', 'checks', 'reviewFocus'})
        need(type(case['id']) is str and re.fullmatch(r'Q(?:0[1-9]|1[0-6])', case['id']) and case['id'] not in seen)
        seen.add(case['id']); need(case['area'] in AREAS)
        need(type(case['turns']) is list and 1 <= len(case['turns']) <= 4)
        for turn in case['turns']: text(turn)
        text(case['context'], 3000); text(case['reviewFocus'], 3000)
        need(type(case['checks']) is list and 1 <= len(case['checks']) <= len(RUBRIC))
        need(len(case['checks']) == len(set(case['checks'])) and set(case['checks']) <= set(RUBRIC))
    need({case['area'] for case in value['cases']} == set(AREAS))
    need(set().union(*(set(case['checks']) for case in value['cases'])) == set(RUBRIC))
    return value


def build(raw, pins):
    value = validate(decode(raw))
    need(set(pins) == set(SOURCES) | set(HASH_ONLY))
    for digest in pins.values(): need(type(digest) is str and re.fullmatch('[a-f0-9]{64}', digest))
    need(pins[FIXTURE] == sha(raw))
    plan = dict(protocol=PROTOCOL, fixtureSha256=sha(raw), inputSha256=pins,
                hashOnlyInputs=list(HASH_ONLY), cases=16, plannedTurns=sum(len(c['turns']) for c in value['cases']),
                datasetRole=value['datasetRole'], rubric=RUBRIC,
                automaticPolicy='Planned fact/contract checks are NOT executed by this preparer.',
                humanPolicy='Exact visible evidence and rationale required; UNKNOWN/INSUFFICIENT_EVIDENCE stay unresolved. Two forms alone do not establish independent humans.',
                evaluationStatus='NOT_RUN', semanticQuality='UNJUDGED', humanReview='PENDING',
                model=None, maxAllowedProviderCalls=0, actualProviderCalls=0, serviceDatabaseAccessed=False,
                readAuthorized=False, paidExecutionApproved=False, executionAuthority='NONE',
                newReservationUsd='0.00', actualBilling='UNKNOWN', currentSpendVerified=False)
    artifacts = {'plan.json': encode(plan), 'public-cases.json': raw}
    for slot in ('A', 'B'):
        rows = value['cases'] if slot == 'A' else list(reversed(value['cases']))
        form = dict(protocol=PROTOCOL, fixtureSha256=sha(raw), slot=slot, status='PENDING',
                    reviewerIdentity=None, reviewerKind=None, independentReviewDeclared=None, priorExposure=None,
                    cases=[dict(caseId=case['id'], responseArtifactSha256=None,
                                plannedCheckResults={key: None for key in case['checks']},
                                meaningDecision=None, visibleEvidenceQuotes=[], explanation=None,
                                requestedScopePreserved=None, spoilerConcern=None) for case in rows])
        artifacts[f'reviewer-{slot}.json'] = encode(form)
    manifest = dict(protocol=PROTOCOL, status='PREPARATION_ONLY',
                    files={name: sha(data) for name, data in artifacts.items()})
    artifacts['manifest.json'] = encode(manifest)
    return artifacts


def prepare(root=ROOT):
    # Read only fixed paths; no environment, secrets, subprocesses, imports of live launchers or networking.
    raw = read(root, FIXTURE)
    pins = {rel: sha(read(root, rel)) for rel in (*SOURCES, *HASH_ONLY)}
    artifacts = build(raw, pins)
    parent = local(root, WORK); parent.mkdir(parents=True, exist_ok=True)
    output = local(root, WORK + '/pack-' + uuid.uuid4().hex); output.mkdir()
    for name, data in artifacts.items():
        with (output / name).open('xb') as stream: stream.write(data)
    exact({rel: sha(read(root, rel)) for rel in pins}, pins)
    verify(root, output)
    return output


def verify(root, output):
    output = Path(output)
    need(output.parent == Path(root).resolve() / WORK and re.fullmatch('pack-[a-f0-9]{32}', output.name))
    local(root, output.relative_to(root))
    pins = {rel: sha(read(root, rel)) for rel in (*SOURCES, *HASH_ONLY)}
    expected = build(read(root, FIXTURE), pins)
    need({p.name for p in output.iterdir()} == set(expected))
    for name, data in expected.items(): exact(sha(read(root, (output / name).relative_to(root))), sha(data))
    return dict(status='PREPARATION_VERIFIED_NOT_EVALUATED', cases=16, actualProviderCalls=0,
                semanticQuality='UNJUDGED', humanReview='PENDING', executionAuthority='NONE')


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if not args:
        print('{"status":"QUALITY_REVIEW_PREPARATION_DISABLED","actualProviderCalls":0}'); return 0
    need(args == ['--prepare'])
    output = prepare()
    print(json.dumps(dict(verify(ROOT, output), output=output.relative_to(ROOT).as_posix())))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
