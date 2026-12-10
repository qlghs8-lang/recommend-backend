"""Offline returned-form checks and comparisons; never creates human gold labels.

Default: readiness only. --synthetic-demo: explicitly synthetic demonstration.
--compare: two returned HUMAN forms plus coordinator attestation are mandatory.
"""
import argparse
from collections import Counter
import copy
from datetime import datetime
import json
from pathlib import Path
import unicodedata

import prepare_evidence_responsibility_review as packet_source

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_ROOT = packet_source.CANONICAL_ROOT
BASE = 'target/evidence-responsibility-compare-20261129'
RETURNS = 'target/evidence-responsibility-review-returns-20261129'
PROTOCOL = 'EVIDENCE_RESPONSIBILITY_REVIEW_COMPARISON_V1'
SLOTS = ('A', 'B')
DIMENSIONS = ('decision', 'relationshipAndNegation', 'temporalAndSpatialScope', 'centrality')
MODEL_RESULT = 'target/evidence-responsibility-live-20261129/paid/result.json'
require = packet_source.require
encoded = packet_source.encoded
sha = packet_source.sha
read_json = packet_source.read_json


def shape(value, keys, label):
    require(type(value) is dict and set(value) == set(keys), label + ': fields')


def text(value, label, limit=4000):
    require(type(value) is str and bool(value.strip()) and len(value) <= limit, label + ': nonblank text')


def enum(value, choices, label):
    require(type(value) is str and value in choices, label + ': enum')


def timestamp(value, label):
    text(value, label, 80)
    try:
        parsed = datetime.fromisoformat(value.replace('Z', '+00:00'))
    except ValueError:
        raise ValueError(label + ': ISO-8601 timestamp') from None
    require(parsed.tzinfo is not None and parsed.utcoffset() is not None, label + ': timezone required')
    return parsed


def identity(value):
    text(value, 'reviewerIdentity', 160)
    return ' '.join(unicodedata.normalize('NFKC', value).split()).casefold()


def load_packets(root=ROOT, canonical_root=CANONICAL_ROOT):
    """Rebuild trusted packets, compare original files, never alter blank originals."""
    root = Path(root).resolve()
    artifacts = packet_source.build(*packet_source.load(root, canonical_root))
    for name, expected in artifacts.items():
        actual = root / packet_source.OUTPUT / name
        require(actual.read_bytes() == expected, 'Original packet artifact changed: ' + name)
    packets = {slot: read_json(artifacts['reviewer-' + slot + '/packet.json']) for slot in SLOTS}
    manifest = read_json(artifacts['coordinator/manifest.json'])
    return packets, manifest


def check_quotes(quotes, row, label, required=False, semantic_support=False):
    require(type(quotes) is list and len(quotes) <= 8, label + ': quote list (max 8)')
    require(not required or quotes, label + ': evidence required')
    fields = {'TITLE': 'title', 'GENRES': 'genres', 'OVERVIEW': 'overview'}
    seen = set()
    for q in quotes:
        shape(q, ('field', 'quote', 'explanation'), label + ': quote')
        enum(q['field'], fields, label + ': field')
        text(q['quote'], label + ': quote', 16000)
        text(q['explanation'], label + ': explanation')
        visible = row['visible'][fields[q['field']]]
        require(type(visible) is str and q['quote'] in visible, label + ': quote not in visible evidence')
        key = (q['field'], q['quote'])
        require(key not in seen, label + ': duplicate quote')
        seen.add(key)
    if semantic_support:
        require(any(q['field'] in ('TITLE', 'OVERVIEW') for q in quotes), label + ': semantic evidence required')


def check_status_reason(value, choices, label):
    shape(value, ('status', 'reason'), label)
    enum(value['status'], choices, label)
    text(value['reason'], label + ': reason')


def validate_form(packet, form, domain):
    require(domain in ('TEST_SYNTHETIC', 'HUMAN_REVIEW'), 'Unknown domain')
    template = packet_source.blank_judgment(packet['pairs'][0])
    shape(form, ('protocol', 'slot', 'packetSha256', 'status', 'reviewerIdentity', 'reviewerKind',
                 'independentReviewDeclared', 'priorExposure', 'completedAt', 'judgments'), 'form')
    require(form['protocol'] == packet['protocol'] and form['slot'] == packet['slot'], 'Packet protocol/slot mismatch')
    require(form['packetSha256'] == sha(encoded(packet)), 'Packet hash mismatch')
    require(form['status'] == 'COMPLETED', 'Form not completed')
    identity(form['reviewerIdentity'])
    require(form['reviewerKind'] == ('SYNTHETIC' if domain == 'TEST_SYNTHETIC' else 'HUMAN'), 'Reviewer kind/domain mismatch')
    require(form['independentReviewDeclared'] is True, 'Independent declaration required')
    exposure = form['priorExposure']
    shape(exposure, ('modelOrCodexLabelsSeen', 'otherReviewerAnswersSeen', 'externalEvidenceUsed', 'notes'), 'priorExposure')
    for key in ('modelOrCodexLabelsSeen', 'otherReviewerAnswersSeen', 'externalEvidenceUsed'):
        require(exposure[key] is False, 'Exposure requires separate review: ' + key)
    text(exposure['notes'], 'priorExposure notes')
    timestamp(form['completedAt'], 'completedAt')
    rows = {r['pairId']: r for r in packet['pairs']}
    judgments = form['judgments']
    require(type(judgments) is list and len(judgments) == len(rows) == 61, 'Expected 61 judgments')
    checked = {}
    rubric = packet['rubric']
    for j in judgments:
        shape(j, template, 'judgment')
        pid = j['pairId']
        require(type(pid) is str and pid in rows and pid not in checked, 'Missing, duplicate or unknown pair')
        row = rows[pid]
        check_status_reason(j['extractionIssue'], rubric['extractionStatus'], pid + ': extraction')
        check_status_reason(j['structuralConcern'], rubric['structuralConcernStatus'], pid + ': structure')
        check_status_reason(j['residualMeaning'], rubric['residualMeaningStatus'], pid + ': residual')
        enum(j['overall'], rubric['decisions'], pid + ': overall')
        enum(j['scope'], rubric['scope'], pid + ': scope')
        text(j['reason'], pid + ': reason')
        supported = j['overall'] == 'SUPPORTED'
        check_quotes(j['quotes'], row, pid, j['overall'] in ('SUPPORTED', 'CONTRADICTED'), supported)
        require(type(j['groups']) is list and len(j['groups']) == len(row['groups']), pid + ': group coverage')
        expected_indexes = {g['index'] for g in row['groups']}
        groups = {}
        for g in j['groups']:
            shape(g, ('index', *DIMENSIONS, 'reason', 'quotes'), pid + ': group')
            index = g['index']
            require(type(index) is int and index in expected_indexes and index not in groups, pid + ': group index')
            enum(g['decision'], rubric['decisions'], pid + ': group decision')
            for dim in DIMENSIONS[1:]:
                enum(g[dim], rubric[dim], pid + ': ' + dim)
            text(g['reason'], pid + ': group reason')
            gs = g['decision'] == 'SUPPORTED'
            check_quotes(g['quotes'], row, pid + ': group', g['decision'] in ('SUPPORTED', 'CONTRADICTED'), gs)
            if gs:
                require(g['relationshipAndNegation'] in ('SUPPORTED', 'NOT_APPLICABLE') and
                        g['temporalAndSpatialScope'] in ('SUPPORTED', 'NOT_APPLICABLE') and
                        g['centrality'] in ('CENTRAL', 'SUPPORTING', 'NOT_APPLICABLE'), pid + ': unresolved supported group')
            groups[index] = copy.deepcopy(g)
        if supported:
            require(j['scope'] == 'COMPLETE' and j['extractionIssue']['status'] == 'CONSISTENT' and
                    j['structuralConcern']['status'] == 'NONE_OBSERVED' and
                    j['residualMeaning']['status'] == 'RESOLVED' and
                    all(g['decision'] == 'SUPPORTED' for g in groups.values()), pid + ': unresolved whole support')
        if any(g['decision'] == 'CONTRADICTED' for g in groups.values()):
            require(j['overall'] in ('CONTRADICTED', 'UNKNOWN'), pid + ': ignored group contradiction')
        checked[pid] = copy.deepcopy(j)
        checked[pid]['groups'] = [groups[i] for i in sorted(groups)]
    return checked


def attestation_template():
    return {'protocol': PROTOCOL, 'domain': 'HUMAN_REVIEW', 'status': 'PENDING',
            'confirmedBy': None, 'confirmedAt': None, 'distinctHumansConfirmed': None,
            'reviewers': {slot: {'reviewerIdentity': None, 'returnedFormSha256': None,
                                'packetSha256': None, 'independenceConfirmed': None,
                                'unexposedConfirmed': None} for slot in SLOTS}}


def validate_attestation(forms, raw_forms, attestation, domain):
    shape(attestation, attestation_template(), 'attestation')
    require(attestation['protocol'] == PROTOCOL and attestation['domain'] == domain and
            attestation['status'] == 'CONFIRMED', 'Coordinator confirmation/domain required')
    text(attestation['confirmedBy'], 'confirmedBy', 160)
    confirmed_at = timestamp(attestation['confirmedAt'], 'confirmedAt')
    require(attestation['distinctHumansConfirmed'] is True, 'Distinct reviewers must be confirmed')
    shape(attestation['reviewers'], SLOTS, 'attested reviewers')
    require(identity(forms['A']['reviewerIdentity']) != identity(forms['B']['reviewerIdentity']), 'Same reviewer identity')
    for slot in SLOTS:
        a, f = attestation['reviewers'][slot], forms[slot]
        shape(a, ('reviewerIdentity', 'returnedFormSha256', 'packetSha256', 'independenceConfirmed', 'unexposedConfirmed'), 'attested reviewer')
        require(a['reviewerIdentity'] == f['reviewerIdentity'], 'Attested identity mismatch')
        require(a['returnedFormSha256'] == sha(raw_forms[slot]) and a['packetSha256'] == f['packetSha256'], 'Attested seal mismatch')
        require(a['independenceConfirmed'] is True and a['unexposedConfirmed'] is True, 'Independence/exposure not confirmed')
        require(confirmed_at >= timestamp(f['completedAt'], 'completedAt'), 'Confirmation precedes completion')
        # Canonicalization is never used for raw seals; preserve returned bytes exactly.


def unresolved_reasons(a, b):
    reasons = []
    if a['overall'] != b['overall']:
        reasons.append('OVERALL_DISAGREEMENT')
    if a['scope'] != b['scope']:
        reasons.append('SCOPE_DISAGREEMENT')
    if 'UNKNOWN' in (a['overall'], b['overall']):
        reasons.append('UNKNOWN_OVERALL')
    for name, clean in (('extractionIssue', 'CONSISTENT'), ('structuralConcern', 'NONE_OBSERVED'), ('residualMeaning', 'RESOLVED')):
        if any(j[name]['status'] != clean for j in (a, b)):
            reasons.append(name + '_UNRESOLVED')
    for ga, gb in zip(a['groups'], b['groups']):
        for dim in DIMENSIONS:
            if ga[dim] != gb[dim]:
                reasons.append('GROUP_' + str(ga['index']) + '_' + dim + '_DISAGREEMENT')
            if 'UNKNOWN' in (ga[dim], gb[dim]):
                reasons.append('GROUP_' + str(ga['index']) + '_' + dim + '_UNKNOWN')
    return reasons


def model_rows(result, manifest):
    require(result['protocol'] == 'EVIDENCE_RESPONSIBILITY_LIVE_V1' and result['domain'] == 'LIVE' and
            result['status'] == 'EVALUATION_COMPLETE_CONTRACT_ONLY', 'Completed model result required')
    mapping = {(m['batchId'], m['contentId']): m['pairId'] for m in manifest['pairs']}
    labels = {}
    for batch in result['batches']:
        for candidate in batch['checked']['candidates']:
            key = (batch['batchId'], candidate['id'])
            if key in mapping:
                pid = mapping[key]
                require(pid not in labels, 'Duplicate model pair')
                enum(candidate['semanticDecision'], packet_source.RUBRIC['decisions'], 'Model decision')
                labels[pid] = candidate['semanticDecision']
    require(len(labels) == len(mapping) == 61, 'Model comparison coverage')
    return labels


def compare(packets, raw_forms, raw_attestation, domain, model_loader, seal_callback=None):
    """Model loader is not invoked until both forms AND coordinator seals pass."""
    require(set(raw_forms) == set(SLOTS), 'Both returned forms required')
    forms = {slot: read_json(raw_forms[slot]) for slot in SLOTS}
    checked = {slot: validate_form(packets[slot], forms[slot], domain) for slot in SLOTS}
    attestation = read_json(raw_attestation)
    validate_attestation(forms, raw_forms, attestation, domain)
    if domain == 'HUMAN_REVIEW':
        require(callable(seal_callback), 'Original-return archival required before model comparison')
    if seal_callback is not None:
        seal_callback(raw_forms, raw_attestation)
    labels = model_loader()
    require(set(labels) == set(checked['A']) == set(checked['B']), 'Model pair set mismatch')
    for label in labels.values():
        enum(label, packet_source.RUBRIC['decisions'], 'Model decision')
    rows, matrix, group_stats = [], Counter(), {d: Counter() for d in DIMENSIONS}
    for pid in sorted(checked['A']):
        a, b = checked['A'][pid], checked['B'][pid]
        matrix[(a['overall'], b['overall'])] += 1
        conflicts = unresolved_reasons(a, b)
        groups = []
        for ga, gb in zip(a['groups'], b['groups']):
            groups.append({'index': ga['index'], 'A': {d: ga[d] for d in DIMENSIONS},
                           'B': {d: gb[d] for d in DIMENSIONS}})
            for d in DIMENSIONS:
                group_stats[d]['total'] += 1
                group_stats[d]['agreement'] += int(ga[d] == gb[d])
        rows.append({'pairId': pid, 'A': a['overall'], 'B': b['overall'],
                     'modelDeclaration': labels[pid], 'groups': groups,
                     'resolvedForComparison': not conflicts, 'unresolvedReasons': conflicts,
                     'unanimousReviewDecision': a['overall'] if not conflicts else None})
    metrics = {}
    for declared, target in [('SUPPORTED', 'SUPPORTED'), ('CONTRADICTED', 'CONTRADICTED'),
                             ('INSUFFICIENT_EVIDENCE', 'SUPPORTED'), ('UNKNOWN', 'SUPPORTED')]:
        subset = [r for r in rows if r['modelDeclaration'] == declared]
        resolved = [r for r in subset if r['resolvedForComparison']]
        numerator = sum(r['unanimousReviewDecision'] == target for r in resolved)
        metrics[declared] = {'modelDeclaredCount': len(subset), 'resolvedDenominator': len(resolved),
                             'unresolvedCount': len(subset) - len(resolved), 'referenceDecisionCounted': target,
                             'numerator': numerator, 'fractionOnResolvedOnly': numerator / len(resolved) if resolved else None,
                             'resolvedPairIds': [r['pairId'] for r in resolved],
                             'unresolvedPairIds': [r['pairId'] for r in subset if not r['resolvedForComparison']]}
    report = {'protocol': PROTOCOL, 'domain': domain,
              'status': 'SYNTHETIC_COMPARISON_ONLY' if domain == 'TEST_SYNTHETIC' else 'ATTESTED_FORMS_COMPARED_UNJUDGED',
              'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0 if domain == 'TEST_SYNTHETIC' else 2,
              'independenceStatus': 'SYNTHETIC_NOT_HUMANS' if domain == 'TEST_SYNTHETIC' else 'COORDINATOR_ATTESTED_NOT_AUTHENTICATED',
              'meaningCertified': False, 'wholeRequestVerified': False, 'applicationEligible': False,
              'technicalChecksOnly': True, 'quoteEntailmentAutomaticallyVerified': False,
              'modelDeclarationsSource': 'SYNTHETIC' if domain == 'TEST_SYNTHETIC' else 'PINNED_COMPLETED_RESULT',
              'semanticPairs': 61, 'resolvedPairs': sum(r['resolvedForComparison'] for r in rows),
              'unresolvedPairs': sum(not r['resolvedForComparison'] for r in rows),
              'overallAgreement': {'numerator': sum(n for (a, b), n in matrix.items() if a == b), 'denominator': 61},
              'overallMatrix': [{'A': a, 'B': b, 'count': n} for (a, b), n in sorted(matrix.items())],
              'groupAgreement': {d: dict(c) for d, c in group_stats.items()},
              'modelComparison': metrics, 'pairs': rows,
              'seals': {'returnedFormSha256': {s: sha(raw_forms[s]) for s in SLOTS},
                        'packetSha256': {s: forms[s]['packetSha256'] for s in SLOTS},
                        'coordinatorAttestationSha256': sha(raw_attestation)},
              'providerCalls': 0, 'serviceDbWrites': 0, 'heldoutParsed': False, 'heldoutExecuted': False,
              'annotationOraclesUsed': False}
    return report


def synthetic_inputs(packets):
    """Fabricated declarations only; no inference/gold labels for the public works."""
    forms = {}
    for slot in SLOTS:
        packet = packets[slot]
        form = {'protocol': packet['protocol'], 'slot': slot, 'packetSha256': sha(encoded(packet)),
                'status': 'COMPLETED', 'reviewerIdentity': 'SYNTHETIC-' + slot, 'reviewerKind': 'SYNTHETIC',
                'independentReviewDeclared': True,
                'priorExposure': {'modelOrCodexLabelsSeen': False, 'otherReviewerAnswersSeen': False,
                                  'externalEvidenceUsed': False, 'notes': 'SYNTHETIC TEST ONLY; not a human assertion'},
                'completedAt': '2026-11-29T00:00:00Z', 'judgments': []}
        for row in packet['pairs']:
            j = packet_source.blank_judgment(row)
            j.update(overall='INSUFFICIENT_EVIDENCE', scope='UNCERTAIN', reason='SYNTHETIC TEST ONLY; no semantic judgment')
            for key, state in [('extractionIssue', 'CONSISTENT'), ('structuralConcern', 'NONE_OBSERVED'), ('residualMeaning', 'RESOLVED')]:
                j[key] = {'status': state, 'reason': 'SYNTHETIC placeholder, not a semantic conclusion'}
            for g in j['groups']:
                g.update(decision='INSUFFICIENT_EVIDENCE', relationshipAndNegation='NOT_APPLICABLE',
                         temporalAndSpatialScope='NOT_APPLICABLE', centrality='NOT_APPLICABLE', reason='SYNTHETIC placeholder')
            form['judgments'].append(j)
        forms[slot] = form
    # Explicitly exercise disagreement and unknown; do not use actual model labels.
    first = min(j['pairId'] for j in forms['A']['judgments'])
    next(j for j in forms['B']['judgments'] if j['pairId'] == first)['overall'] = 'UNKNOWN'
    raw = {s: encoded(forms[s]) for s in SLOTS}
    attestation = attestation_template()
    attestation.update(domain='TEST_SYNTHETIC', status='CONFIRMED', confirmedBy='SYNTHETIC COORDINATOR',
                       confirmedAt='2026-11-29T00:01:00Z', distinctHumansConfirmed=True)
    for slot in SLOTS:
        attestation['reviewers'][slot] = {'reviewerIdentity': forms[slot]['reviewerIdentity'],
                                        'returnedFormSha256': sha(raw[slot]), 'packetSha256': forms[slot]['packetSha256'],
                                        'independenceConfirmed': True, 'unexposedConfirmed': True}
    labels = {pid: ['SUPPORTED', 'CONTRADICTED', 'INSUFFICIENT_EVIDENCE', 'UNKNOWN'][i % 4]
              for i, pid in enumerate(sorted(j['pairId'] for j in forms['A']['judgments']))}
    return raw, encoded(attestation), labels


def read_return(path):
    canonical = Path(CANONICAL_ROOT).resolve()
    boundary = (canonical / RETURNS).resolve()
    require(boundary.is_relative_to(canonical), 'Returns directory escapes canonical checkout')
    require(not path.is_symlink() and path.resolve().is_relative_to(boundary), 'Return path escapes directory')
    require(path.stat().st_size <= 8_000_000, 'Returned file too large')
    return path.read_bytes()


def write_bundle(root, name, artifacts):
    root = Path(root).resolve()
    boundary = (root / BASE).resolve()
    require(boundary.is_relative_to(root), 'Comparison directory escapes checkout')
    output = (boundary / name).resolve()
    require(output != boundary and output.is_relative_to(boundary), 'Output escapes comparison directory')
    require(all((output / p).resolve().is_relative_to(output) for p in artifacts), 'Artifact path escapes output')
    if output.exists():
        require(not any(p.is_symlink() for p in output.rglob('*')), 'Symlink in existing bundle')
        require({p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()} == set(artifacts), 'Existing bundle differs; preserved')
        require(all((output / p).read_bytes() == raw for p, raw in artifacts.items()), 'Existing bundle differs; preserved')
        return output
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in artifacts.items():
        dest = output / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as stream:
            stream.write(raw)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--synthetic-demo', action='store_true')
    mode.add_argument('--compare', action='store_true')
    args = parser.parse_args()
    packets, manifest = load_packets()
    if args.synthetic_demo:
        raw, attestation, labels = synthetic_inputs(packets)
        report = compare(packets, raw, attestation, 'TEST_SYNTHETIC', lambda: labels)
        name = 'synthetic-v1'
    elif args.compare:
        # Work from source canonical returns in both checkouts; no auto-seeding/filling.
        returns = Path(CANONICAL_ROOT) / RETURNS
        raw = {s: read_return(returns / ('reviewer-' + s + '.json')) for s in SLOTS}
        attestation = read_return(returns / 'coordinator-attestation.json')
        def paid_labels_after_seal_validation():
            data = packet_source.pinned(Path(CANONICAL_ROOT), MODEL_RESULT, packet_source.PAID_PINS[MODEL_RESULT])
            return model_rows(read_json(data), manifest)
        def archive_originals_before_model(forms_raw, attestation_raw):
            seal = {'protocol': PROTOCOL, 'domain': 'HUMAN_REVIEW',
                    'returnedFormSha256': {s: sha(forms_raw[s]) for s in SLOTS},
                    'coordinatorAttestationSha256': sha(attestation_raw)}
            write_bundle(ROOT, 'sealed-' + sha(encoded(seal)), {'seal.json': encoded(seal),
                         'reviewer-A.original.json': forms_raw['A'], 'reviewer-B.original.json': forms_raw['B'],
                         'coordinator-attestation.original.json': attestation_raw})
        report = compare(packets, raw, attestation, 'HUMAN_REVIEW', paid_labels_after_seal_validation,
                         archive_originals_before_model)
        name = 'completed-' + sha(encoded(report['seals']))
    else:
        readiness = {'protocol': PROTOCOL, 'status': 'RETURN_COMPARISON_NOT_REQUESTED',
                     'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0, 'applicationEligible': False,
                     'meaningCertified': False, 'wholeRequestVerified': False, 'providerCalls': 0,
                     'returnsSourceCanonicalRelativePath': RETURNS, 'paidResultParsed': False,
                     'humanReturnValidationPerformed': False}
        output = write_bundle(ROOT, 'readiness-v1', {'readiness.json': encoded(readiness),
                              'coordinator-attestation.template.json': encoded(attestation_template())})
        print(json.dumps({'status': readiness['status'], 'output': str(output), 'providerCalls': 0}))
        return
    output = write_bundle(ROOT, name, {'comparison.json': encoded(report), 'sealed/reviewer-A.original.json': raw['A'],
                          'sealed/reviewer-B.original.json': raw['B'], 'sealed/coordinator-attestation.original.json': attestation})
    print(json.dumps({'status': report['status'], 'domain': report['domain'], 'semanticPairs': report['semanticPairs'],
                      'independentHumanReviews': report['independentHumanReviews'], 'semanticQuality': 'UNJUDGED',
                      'providerCalls': 0, 'output': str(output)}))


if __name__ == '__main__':
    main()
