"""Validate explicit Codex judgments and compare frozen offline pools; never label or apply."""
import argparse
from collections import Counter
import html
from pathlib import Path

import prepare_phrase_candidate_review as packet_tool

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = 'target/phrase-candidate-review-20261127/review-v1'
REVIEW = 'docs/reviews/phrase-codex-provisional-v1.json'
REVIEW_SHA = '1ba10d2a24b0255e046d541ab2f7e76c7b61bc88e5d765e0feb48b5aa97accf4'
PINS = {
    REVIEW: REVIEW_SHA,
    MATERIALS + '/packet.json': '44239f8b83e489e9fd298a815e69882d8c1466e606377aa84956a97fb426b808',
    MATERIALS + '/provenance.json': 'bbf6503af006ba9260461ed923b0a51515215483cb142e7ec94942e7aad3f160',
    MATERIALS + '/reviewer-A.json': '3cba24a26e031bd151c1db761e12779409df740f1e1a328e6b83ef8e81629ca2',
    MATERIALS + '/reviewer-B.json': 'eb90f4f01d7e4fb31889fe7e8aae2ba1ee2698b8f7050dde75d76d5fd1d1085d',
    'scripts/prepare_phrase_candidate_review.py': 'fa17cd64590e2f09fa47cd8ef3649749b9273a66dc36e590eda252a04bf03bd1',
}
need = packet_tool.require
encoded = packet_tool.encoded
sha = packet_tool.sha
parse = packet_tool.read_json
SUPPORT = 'SUPPORTED_FOR_REVIEW'
DIMENSIONS = packet_tool.RUBRIC['dimensions']


def load(root=ROOT):
    for relative, expected in PINS.items():
        path = (root / relative).resolve()
        need(path.is_relative_to(root.resolve()), 'Input escapes checkout')
        need(sha(path.read_bytes()) == expected, 'Pinned input changed: ' + relative)
    packet_tool.load(root)  # Original fixture, production pins and reserved hash only.
    return tuple(parse((root / relative).read_bytes()) for relative in
                 (MATERIALS + '/packet.json', MATERIALS + '/provenance.json', REVIEW,
                  'target/phrase-discovery-prototype-20261127/comparison.json'))


def exact_quotes(items, pair, full_only=False):
    need(isinstance(items, list) and len(items) <= 4, 'Invalid evidence list')
    for item in items:
        need(set(item) == {'field', 'quote', 'explanation'}, 'Unexpected evidence fields')
        key = {'TITLE': 'title', 'GENRES': 'genres', 'OVERVIEW': 'overview'}.get(item['field'])
        quote = item['quote']
        need(key is not None and isinstance(quote, str) and quote.strip()
             and len(quote.encode('utf-16-le')) // 2 <= 160, 'Invalid evidence quote')
        source = pair['fullPublic' if full_only else 'visible'][key] or ''
        need(quote in source, 'Evidence not in exact source')
        if full_only:
            need(quote not in (pair['visible'][key] or ''), 'Full-only quote is visible')
        need(isinstance(item['explanation'], str) and item['explanation'].strip(), 'Missing evidence explanation')


def snapshot_matches(case, pair):
    """Only the fixed corpus's snapshot constraints; no live DB, reference, ranking or semantic claim."""
    v = pair['visible']
    genres = {g.strip().lower() for g in v['genres'].split(',') if g.strip()}
    canonical = lambda g: 'sci-fi' if g == 'sf' else g
    alternatives = [canonical(c['value']) for c in case['capturedPlan']['constraints'] if c['kind'] == 'GENRE_ANY']
    if alternatives and not genres.intersection(alternatives):
        return False
    for c in case['capturedPlan']['constraints']:
        kind, value = c['kind'], c['value']
        if kind == 'MEDIA' and v['type'] != value:
            return False
        if kind == 'GENRE_ALL' and canonical(value) not in genres:
            return False
        if kind == 'GENRE_EXCLUDE' and (not genres or canonical(value) in genres):
            return False
        if kind == 'EPISODE_MINUTES_MAX':
            duration = v['episode_runtime_minutes']
            if v['type'] != 'TV' or type(duration) is not int or not 1 <= duration <= min(1440, int(value)):
                return False
        need(kind in {'MEDIA', 'GENRE_ANY', 'GENRE_ALL', 'GENRE_EXCLUDE', 'EPISODE_MINUTES_MAX',
                      'TOPIC', 'SETTING', 'MOOD'}, 'Unsupported snapshot check')
    return True


def validate(packet, provenance, review):
    need(review['protocol'] == 'CODEX_PHRASE_SEMANTIC_REVIEW_V1'
         and review['reviewerKind'] == 'CODEX' and review['reviewerIdentity'].strip()
         and review['independentReviewDeclared'] is False and review['blindReview'] is False,
         'Review must remain declared Codex, non-independent and non-blind')
    need(review['status'] == 'CODEX_PROVISIONAL_COMPLETE' and review['independentHumanReviews'] == 0
         and review['requiredIndependentHumanReviews'] == 2 and review['semanticQuality'] == 'UNJUDGED'
         and review['applicationEligible'] is False, 'Invalid review authority/state')
    digest = sha(encoded(packet))
    need(review['packetSha256'] == provenance['packetSha256'] == digest, 'Packet binding mismatch')
    pairs = {p['pairId']: p for p in packet['pairs']}
    cases = {c['caseId']: c for c in packet['cases']}
    need(len(pairs) == len(packet['pairs']) == 177, 'Invalid packet coverage')
    need([r['pairId'] for r in review['judgments']] == list(pairs), 'Missing, duplicate or reordered judgments')
    need([r['pairId'] for r in provenance['pairs']] == list(pairs), 'Provenance coverage mismatch')
    need([c['caseId'] for c in review['caseNotes']] == list(cases), 'Case note coverage mismatch')
    for note in review['caseNotes']:
        need(note['pairCount'] == cases[note['caseId']]['candidateCount'] and note['note'].strip(), 'Invalid case note')
    for row in review['judgments']:
        p = pairs[row['pairId']]
        case = cases[p['caseId']]
        need(row['caseId'] == p['caseId'] and row['contentId'] == p['contentId']
             and row['publicSnapshotSha256'] == p['publicSnapshotSha256'], 'Pair binding mismatch')
        need(row['status'] == 'CODEX_PROVISIONAL_REVIEWED' and row['applicationEligible'] is False,
             'Invalid pair review state')
        for field in ('overall', 'structuralFacts'):
            need(row[field] in DIMENSIONS[field], 'Invalid judgment enum')
        need(row['requestLevelReason'].strip() and row['structuralReason'].strip(), 'Missing pair explanation')
        need(row['structuralFacts'] == 'CONSISTENT' and snapshot_matches(case, p), 'Snapshot facts conflict')
        need(row['extractionIssue'] is None or isinstance(row['extractionIssue'], str)
             and row['extractionIssue'].strip(), 'Invalid extraction issue')
        need(row['requestEvidence'], 'Missing request-level evidence')
        exact_quotes(row['requestEvidence'], p)
        need(len(row['groups']) == len(case['requiredSemanticGroups']), 'Group omitted')
        for index, group in enumerate(row['groups']):
            need(group['index'] == index and group['reason'].strip(), 'Invalid group index/reason')
            for field in ('topicOrSetting', 'relationshipAndNegation', 'centrality', 'visibleEvidence', 'fullTextEvidence'):
                need(group[field] in DIMENSIONS[field], 'Invalid group enum')
            need(group['visibleQuotes'], 'Missing visible context')
            exact_quotes(group['visibleQuotes'], p)
            exact_quotes(group['fullTextOnlyQuotes'], p, full_only=True)
            if group['fullTextEvidence'] == 'SUFFICIENT' and group['visibleEvidence'] != 'SUFFICIENT':
                need(group['fullTextOnlyQuotes'], 'Full-text gain lacks outside-window evidence')
        if row['overall'] == SUPPORT:
            need(row['extractionIssue'] is None and row['cannotJudgeReason'] is None, 'Unresolved supported judgment')
            for group in row['groups']:
                need(group['topicOrSetting'] == 'SUPPORTED'
                     and group['relationshipAndNegation'] in ('SUPPORTED', 'NOT_APPLICABLE')
                     and group['centrality'] in ('CENTRAL', 'SUPPORTING', 'NOT_APPLICABLE')
                     and group['visibleEvidence'] == group['fullTextEvidence'] == 'SUFFICIENT',
                     'Supported judgment has unresolved required group')
        elif row['overall'] in ('UNKNOWN', 'INSUFFICIENT_EVIDENCE'):
            need(isinstance(row['cannotJudgeReason'], str) and row['cannotJudgeReason'].strip(), 'Missing deferral reason')


def compare(packet, provenance, review, comparison):
    validate(packet, provenance, review)
    judgments = {r['pairId']: r for r in review['judgments']}
    pair_for = {(p['caseId'], p['contentId']): p['pairId'] for p in packet['pairs']}
    semantic_cases = {c['caseId'] for c in packet['cases'] if c['requiredSemanticGroups']}
    by_case = {c['caseId']: c for c in packet['cases']}
    def stats(pair_ids):
        pair_ids = sorted(pair_ids)
        supported = [pid for pid in pair_ids if judgments[pid]['overall'] == SUPPORT]
        return {'pairCount': len(pair_ids), 'labelCounts': dict(sorted(Counter(judgments[p]['overall'] for p in pair_ids).items())),
                'provisionalSupportPairIds': supported,
                'caseIdsWithProvisionalSupport': sorted({judgments[p]['caseId'] for p in supported})}
    original = {}
    for o in comparison['observations']:
        original.setdefault(o['caseId'], o['baselineIds'])
    baseline = {pair_for[cid, i] for cid, ids in original.items() for i in ids}
    semantic_baseline = {p for p in baseline if judgments[p]['caseId'] in semantic_cases}
    policies = {}
    for strategy in packet_tool.STRATEGIES:
        observations = [o for o in comparison['observations'] if o['strategy'] == strategy and o['caseId'] in semantic_cases]
        ids = {pair_for[o['caseId'], p['id']] for o in observations for p in o['result']['proposals']}
        outside = {pair_for[o['caseId'], i] for o in observations for i in o['outsideOriginalSqlGateIds']}
        policies[strategy] = {**stats(ids), 'applicableCaseCount': len(semantic_cases),
                              'outsideOriginalSqlGate': stats(outside),
                              'newToBaseline': stats(ids - semantic_baseline),
                              'displacedBaseline': stats(semantic_baseline - ids),
                              'formerlyEmptyCasesWithProvisionalSupport': sorted({judgments[p]['caseId'] for p in ids
                                  if judgments[p]['overall'] == SUPPORT and not original[judgments[p]['caseId']]})}
    return {'protocol': 'CODEX_PHRASE_SEMANTIC_COMPARISON_V1', 'reviewSha256': REVIEW_SHA,
            'packetSha256': review['packetSha256'], 'reviewStatus': review['status'],
            'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0, 'applicationEligible': False,
            'fullCatalogRecallMeasured': False, 'independentGold': False, 'providerCalls': 0, 'applicationDbCalls': 0,
            'reservedValidationContentParsed': False, 'allPairs': stats(judgments),
            'semanticPairs': stats(p for p in judgments if judgments[p]['caseId'] in semantic_cases),
            'baselineAll18': stats(baseline), 'baselineSemantic15': stats(semantic_baseline),
            'baselineControlsOnly': stats(baseline - semantic_baseline), 'policies': policies,
            'cases': [{'caseId': cid, 'scope': by_case[cid]['scope'], **stats(
                p for p in judgments if judgments[p]['caseId'] == cid)} for cid in by_case],
            'skipped': packet['skipped']}


def render(packet, review, summary):
    esc = lambda v: html.escape(str(v), quote=True)
    pairs = {p['pairId']: p for p in packet['pairs']}
    cases = {c['caseId']: c for c in packet['cases']}
    output = ['<!doctype html><html lang="ko"><meta charset="utf-8">',
              '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
              '<title>Codex 후보 잠정 판정</title><style>body{max-width:1000px;margin:2rem auto;padding:1rem;font:16px/1.6 sans-serif}'
              'pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f3f4f6;padding:1rem}article{border-top:1px solid #bbb}</style>',
              '<h1>Codex 후보 잠정 판정 · 177쌍</h1><p>독립·맹검 아님 / 사람 0/2 / 의미 UNJUDGED / 서비스 채택 불가</p>',
              '<p>INSUFFICIENT_EVIDENCE는 작품의 부적합 확정이 아닙니다. 판정은 직접 작성했고 검증기는 인용·구조·집계만 검사합니다.</p>']
    last = None
    for row in review['judgments']:
        if row['caseId'] != last:
            last = row['caseId']
            output += ['<h2>' + esc(last) + '</h2><p>' + esc(cases[last]['question']) + '</p>']
        p = pairs[row['pairId']]
        output += ['<article id="' + esc(row['pairId']) + '"><h3>' + esc(row['pairId']) + ' · '
                   + esc(p['visible']['title']) + ' · ' + esc(row['overall']) + '</h3>',
                   '<p>' + esc(row['requestLevelReason']) + '</p><details><summary>판정·원문'
                   + '</summary><pre>' + esc(encoded({'judgment': row, 'snapshot': p}).decode('utf-8')) + '</pre></details></article>']
    return ('\n'.join(output) + '\n</html>\n').encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('target/phrase-semantic-review-20261127/result-v1'))
    args = parser.parse_args()
    output = args.output.resolve()
    target = (ROOT / 'target').resolve()
    need(output != target and output.is_relative_to(target), 'Output must be a new target/ subdirectory')
    packet, provenance, review, comparison = load()
    summary = compare(packet, provenance, review, comparison)
    packet_tool.write(output, {'packet.json': packet, 'summary.json': summary, 'codex-review.json': review})
    # write() generates the unlabelled source viewer too. Add a distinct read-only judgment viewer.
    with (output / 'codex-review.html').open('xb') as stream:
        stream.write(render(packet, review, summary))
    checksums = {p.name: sha(p.read_bytes()) for p in sorted(output.iterdir()) if p.name != 'checksums.json'}
    (output / 'checksums.json').write_bytes(encoded(checksums))
    print(encoded({k: summary[k] for k in ('allPairs', 'semanticPairs', 'policies')}).decode('utf-8'))


if __name__ == '__main__':
    main()
