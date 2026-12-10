"""Offline public MOCK evidence/review input contract, never a quality evaluator."""
import copy
from pathlib import Path
import re
import sys
import uuid
import prepare_chat_quality_review as Q

ROOT = Path(__file__).resolve().parents[1]
WORK = 'target/chat-quality-contract-20261211'
PROTOCOL = 'CHAT_QUALITY_EVIDENCE_CONTRACT_V1'
DECISIONS = {'SUPPORTED', 'CONTRADICTED', 'INSUFFICIENT_EVIDENCE', 'UNKNOWN'}
CHECKS = {'PASS', 'FAIL', 'UNKNOWN', 'NOT_RUN'}


def need(ok):
    if not ok: raise ValueError('QUALITY_EVIDENCE_CONTRACT_REJECTED')


def shape(value, fields):
    need(type(value) is dict and set(value) == set(fields.split()))


def digest(value):
    return Q.sha(Q.encode(value))


def hex_value(value):
    need(type(value) is str and re.fullmatch('[a-f0-9]{64}', value))


def load_preparation(root, packet, manifest_sha256):
    hex_value(manifest_sha256)
    path = Q.local(root, packet)
    need(Q.sha(Q.read(root, (path / 'manifest.json').relative_to(root))) == manifest_sha256)
    Q.verify(root, path)
    fixture = Q.validate(Q.decode(Q.read(root, (path / 'public-cases.json').relative_to(root))))
    plan = Q.decode(Q.read(root, (path / 'plan.json').relative_to(root)))
    return fixture, plan


def visible(fixture, case, turn):
    return dict(question=case['turns'][turn - 1], caseContext=case['context'],
                catalog=copy.deepcopy(fixture['catalog']), syntheticEvidence=fixture['syntheticEvidence'])


def header(fixture, plan, manifest_sha256):
    return dict(protocol=PROTOCOL, preparationManifestSha256=manifest_sha256,
                fixtureSha256=plan['fixtureSha256'], inputPinsSha256=digest(plan['inputSha256']),
                origin='MOCK', actualProviderCalls=0, serviceDatabaseAccessed=False)


def validate_evidence(bundle, fixture, plan, manifest_sha256):
    shape(bundle, 'protocol preparationManifestSha256 fixtureSha256 inputPinsSha256 origin actualProviderCalls serviceDatabaseAccessed turns')
    Q.exact({k: v for k, v in bundle.items() if k != 'turns'}, header(fixture, plan, manifest_sha256))
    need(type(bundle['turns']) is list and len(bundle['turns']) == plan['plannedTurns'])
    cursor = 0; grouped = {}
    for case in fixture['cases']:
        previous = None; rows = []
        for turn in range(1, len(case['turns']) + 1):
            row = bundle['turns'][cursor]; cursor += 1
            shape(row, 'caseId turn visible inputSha256 previousTurnSha256 status response responseSha256 failureCode')
            Q.exact(row['caseId'], case['id']); Q.exact(row['turn'], turn)
            Q.exact(row['previousTurnSha256'], previous)
            Q.exact(row['visible'], visible(fixture, case, turn))
            Q.exact(row['inputSha256'], digest(row['visible']))
            need(row['status'] in ('RECORDED', 'FAILED', 'NOT_RUN'))
            if row['status'] == 'RECORDED':
                response = row['response']; shape(response, 'text selectedContentIds')
                Q.text(response['text'], 4000)
                ids = response['selectedContentIds']
                need(type(ids) is list and len(ids) <= 5)
                need(all(type(i) is int and i in {w['id'] for w in row['visible']['catalog']} for i in ids))
                need(len(ids) == len(set(ids)))
                Q.exact(row['responseSha256'], digest(response)); need(row['failureCode'] is None)
            else:
                need(row['response'] is None and row['responseSha256'] is None)
                Q.exact(row['failureCode'], 'SIMULATED_FAILURE' if row['status'] == 'FAILED' else None)
            previous = digest(row); rows.append(row)
        grouped[case['id']] = rows
    need(cursor == len(bundle['turns']))
    return grouped


def case_digest(bundle, rows):
    return digest(dict(preparationManifestSha256=bundle['preparationManifestSha256'],
                       evidenceBundleSha256=digest(bundle), turns=rows))


def validate_quote(quote, rows):
    need(type(quote) is dict and quote.get('kind') in ('CATALOG', 'RESEARCH'))
    base = 'turn kind quote explanation'
    shape(quote, base + (' contentId field' if quote['kind'] == 'CATALOG' else ' sourceId'))
    turn = quote['turn']; need(type(turn) is int and 1 <= turn <= len(rows))
    row = rows[turn - 1]; need(row['status'] == 'RECORDED')
    Q.text(quote['quote'], 2000); Q.text(quote['explanation'], 1000)
    if quote['kind'] == 'CATALOG':
        need(type(quote['contentId']) is int)
        work = next((w for w in row['visible']['catalog'] if w['id'] == quote['contentId']), None)
        need(work is not None and quote['field'] in ('title', 'overview'))
        need(quote['quote'] in work[quote['field']])
        return quote['contentId']
    Q.exact(quote['sourceId'], 'SYNTHETIC_RESEARCH')
    need(quote['quote'] in row['visible']['syntheticEvidence'])
    return None


def validate_review(form, slot, bundle, fixture, grouped):
    shape(form, 'protocol preparationManifestSha256 fixtureSha256 evidenceBundleSha256 slot status reviewerIdentity reviewerKind independentReviewDeclared priorExposure cases')
    Q.exact(form['protocol'], PROTOCOL); Q.exact(form['slot'], slot)
    Q.exact(form['preparationManifestSha256'], bundle['preparationManifestSha256'])
    Q.exact(form['fixtureSha256'], bundle['fixtureSha256']); Q.exact(form['evidenceBundleSha256'], digest(bundle))
    Q.exact(form['status'], 'SUBMITTED')
    need(type(form['reviewerIdentity']) is str and re.fullmatch('[a-z][a-z0-9-]{1,39}', form['reviewerIdentity']))
    need(form['reviewerKind'] in ('MOCK', 'HUMAN'))
    for key in ('independentReviewDeclared', 'priorExposure'): need(type(form[key]) is bool)
    # Declarations are retained; they never prove actual human identity/independence.
    need(type(form['cases']) is list and len(form['cases']) == len(fixture['cases']))
    by_id = {}
    expected = {case['id']: case for case in fixture['cases']}
    for row in form['cases']:
        shape(row, 'caseId responseArtifactSha256 plannedCheckResults meaningDecision visibleEvidenceQuotes explanation requestedScopePreserved spoilerConcern')
        key = row['caseId']; need(type(key) is str and key in expected and key not in by_id)
        by_id[key] = row; case = expected[key]; records = grouped[key]
        Q.exact(row['responseArtifactSha256'], case_digest(bundle, records))
        checks = row['plannedCheckResults']; need(type(checks) is dict and set(checks) == set(case['checks']))
        for result in checks.values():
            shape(result, 'status note'); need(result['status'] in CHECKS); Q.text(result['note'], 1000)
        need(row['meaningDecision'] in DECISIONS); Q.text(row['explanation'], 2000)
        for flag in ('requestedScopePreserved', 'spoilerConcern'): need(row[flag] is None or type(row[flag]) is bool)
        quotes = row['visibleEvidenceQuotes']; need(type(quotes) is list and len(quotes) <= 12)
        quoted = {validate_quote(quote, records) for quote in quotes}
        need(len({digest(q) for q in quotes}) == len(quotes))
        if row['meaningDecision'] == 'SUPPORTED':
            selected = {i for r in records if r['response'] for i in r['response']['selectedContentIds']}
            need(bool(quoted - {None}) and selected <= quoted)
        if row['meaningDecision'] == 'CONTRADICTED': need(bool(quotes))
        if any(r['status'] != 'RECORDED' for r in records):
            need(row['meaningDecision'] in ('UNKNOWN', 'INSUFFICIENT_EVIDENCE'))
            need(any(r['status'] != 'PASS' for r in checks.values()) and row['requestedScopePreserved'] is not True)
    need(set(by_id) == set(expected))
    return by_id


def validate(bundle, a, b, fixture, plan, manifest_sha256):
    grouped = validate_evidence(bundle, fixture, plan, manifest_sha256)
    left = validate_review(a, 'A', bundle, fixture, grouped)
    right = validate_review(b, 'B', bundle, fixture, grouped)
    need(a['reviewerIdentity'] != b['reviewerIdentity'])
    differences = []; unresolved = []; failures = []
    for key in left:
        fields = ('meaningDecision', 'requestedScopePreserved', 'spoilerConcern')
        if (any(left[key][f] != right[key][f] for f in fields)
            or any(left[key]['plannedCheckResults'][check]['status'] != right[key]['plannedCheckResults'][check]['status']
                   for check in left[key]['plannedCheckResults'])): differences.append(key)
        if (any(r['status'] != 'RECORDED' for r in grouped[key])
            or any(row['meaningDecision'] in ('UNKNOWN', 'INSUFFICIENT_EVIDENCE')
                   or row['requestedScopePreserved'] is None or row['spoilerConcern'] is None
                   or any(v['status'] in ('UNKNOWN', 'NOT_RUN') for v in row['plannedCheckResults'].values())
                   for row in (left[key], right[key]))): unresolved.append(key)
        if any(row['meaningDecision'] == 'CONTRADICTED' or row['requestedScopePreserved'] is False
               or row['spoilerConcern'] is True or any(v['status'] == 'FAIL' for v in row['plannedCheckResults'].values())
               for row in (left[key], right[key])): failures.append(key)
    counts = {status: sum(row['status'] == status for row in bundle['turns']) for status in ('RECORDED', 'FAILED', 'NOT_RUN')}
    return dict(status='INPUT_CONTRACT_VALID_ONLY', cases=len(grouped), turns=len(bundle['turns']), turnStatusCounts=counts,
                disagreementCaseIds=sorted(differences), unresolvedCaseIds=sorted(set(unresolved) | set(differences)),
                reportedFailureCaseIds=sorted(failures), reviewerKinds={'A': a['reviewerKind'], 'B': b['reviewerKind']},
                independentHumansVerified=False, modelEvaluation='NOT_RUN', semanticQuality='UNJUDGED', humanReview='PENDING',
                actualProviderCalls=0, serviceDatabaseAccessed=False, readAuthorized=False, paidExecutionApproved=False,
                executionAuthority='NONE')


def mock_inputs(fixture, plan, manifest_sha256):
    """Public schema demonstration only. These are NOT actual model/human answers."""
    bundle = dict(header(fixture, plan, manifest_sha256), turns=[])
    for case in fixture['cases']:
        previous = None
        for turn in range(1, len(case['turns']) + 1):
            status = {'Q12': 'FAILED', 'Q16': 'NOT_RUN'}.get(case['id'], 'RECORDED')
            response = dict(text='공개 모의 계약 응답 ' + case['id'] + '/' + str(turn),
                            selectedContentIds=[101] if case['id'] == 'Q01' else []) if status == 'RECORDED' else None
            row = dict(caseId=case['id'], turn=turn, visible=visible(fixture, case, turn), previousTurnSha256=previous,
                       status=status, response=response, responseSha256=digest(response) if response else None,
                       failureCode='SIMULATED_FAILURE' if status == 'FAILED' else None)
            row['inputSha256'] = digest(row['visible']); bundle['turns'].append(row); previous = digest(row)
    grouped = validate_evidence(bundle, fixture, plan, manifest_sha256); forms = []
    for slot in ('A', 'B'):
        form = dict(protocol=PROTOCOL, preparationManifestSha256=manifest_sha256,
                    fixtureSha256=plan['fixtureSha256'], evidenceBundleSha256=digest(bundle), slot=slot,
                    status='SUBMITTED', reviewerIdentity='mock-' + slot.lower(), reviewerKind='MOCK',
                    independentReviewDeclared=False, priorExposure=True, cases=[])
        for case in fixture['cases']:
            supported = case['id'] == 'Q01'
            row = dict(caseId=case['id'], responseArtifactSha256=case_digest(bundle, grouped[case['id']]),
                       plannedCheckResults={key: dict(status='PASS' if supported else 'NOT_RUN', note='모의 양식 값; 실제 검사 결과 아님') for key in case['checks']},
                       meaningDecision='SUPPORTED' if supported else 'UNKNOWN', visibleEvidenceQuotes=[],
                       explanation='모의 계약 검사 값; 의미 품질 판정 아님', requestedScopePreserved=True if supported else None,
                       spoilerConcern=False if supported else None)
            if supported:
                row['visibleEvidenceQuotes'] = [dict(turn=1, kind='CATALOG', contentId=101, field='overview',
                    quote=fixture['catalog'][0]['overview'], explanation='공개 스냅샷의 정확 인용 형식 검사')]
            if slot == 'B' and case['id'] == 'Q15': row['meaningDecision'] = 'INSUFFICIENT_EVIDENCE'
            form['cases'].append(row)
        forms.append(form)
    return bundle, *forms


def check_files(root, packet, manifest_sha256, output):
    output = Q.local(root, output)
    need(output.parent == Path(root).resolve() / WORK and re.fullmatch('run-[a-f0-9]{32}', output.name))
    fixture, plan = load_preparation(root, packet, manifest_sha256)
    raw = {name: Q.read(root, (output / name).relative_to(root))
           for name in ('mock-evidence.json', 'mock-review-A.json', 'mock-review-B.json')}
    inputs = [Q.decode(data) for data in raw.values()]
    before = {name: Q.sha(Q.read(root, name)) for name in plan['inputSha256']}
    result = validate(*inputs, fixture, plan, manifest_sha256)
    load_preparation(root, packet, manifest_sha256)
    Q.exact(before, {name: Q.sha(Q.read(root, name)) for name in before})
    Q.exact({name: Q.sha(data) for name, data in raw.items()},
            {name: Q.sha(Q.read(root, (output / name).relative_to(root))) for name in raw})
    result['inputArtifactSha256'] = {name: Q.sha(data) for name, data in raw.items()}
    return result


def demo(root, packet, manifest_sha256):
    fixture, plan = load_preparation(root, packet, manifest_sha256)
    inputs = mock_inputs(fixture, plan, manifest_sha256)
    output = Q.local(root, WORK + '/run-' + uuid.uuid4().hex); output.parent.mkdir(parents=True, exist_ok=True); output.mkdir()
    for name, value in zip(('mock-evidence.json', 'mock-review-A.json', 'mock-review-B.json'), inputs):
        with (output / name).open('xb') as stream: stream.write(Q.encode(value))
    result = check_files(root, packet, manifest_sha256, output.relative_to(root))
    receipt = dict(result=result, preparationManifestSha256=manifest_sha256,
                   validatorSha256=Q.sha(Q.read(root, 'scripts/chat_quality_evidence_contract.py')),
                   inputSha256=result['inputArtifactSha256'])
    with (output / 'result.json').open('xb') as stream: stream.write(Q.encode(receipt))
    return output


def main(args=None):
    args = sys.argv[1:] if args is None else args
    if not args:
        print('{"status":"QUALITY_EVIDENCE_CONTRACT_DISABLED","actualProviderCalls":0}'); return 0
    need(len(args) == 3 and args[0] == '--mock-demo')
    output = demo(ROOT, args[1], args[2])
    print(Q.encode(dict(status='MOCK_INPUT_CONTRACT_DEMO_ONLY', output=output.relative_to(ROOT).as_posix(), actualProviderCalls=0)).decode())
    return 0


if __name__ == '__main__':
    try: raise SystemExit(main())
    except (ValueError, TypeError, KeyError, OSError, RecursionError):
        print('QUALITY_EVIDENCE_CONTRACT_REJECTED', file=sys.stderr); raise SystemExit(2)
