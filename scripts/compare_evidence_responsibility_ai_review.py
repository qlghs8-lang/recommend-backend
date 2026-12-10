"""Offline AI-return diagnostics. Never admits AI forms to the human comparator.

Default is readiness only. Explicit A/B directories enable raw archival followed
by descriptive comparison against the pinned completed development result.
Consistency violations remain visible; no returned judgment is repaired.
"""
import argparse
from collections import Counter
from pathlib import Path
import json

import compare_evidence_responsibility_review as human

ROOT = Path(__file__).resolve().parents[1]
BASE = 'target/evidence-responsibility-ai-review-20261129'
PROTOCOL = 'EVIDENCE_RESPONSIBILITY_AI_DIAGNOSTIC_V1'
SLOTS = human.SLOTS
DIMENSIONS = human.DIMENSIONS
require = human.require
encoded = human.encoded
sha = human.sha
read_json = human.read_json


def read_small(path):
    require(not path.is_symlink() and path.is_file(), 'Missing file or symlink: ' + path.name)
    require(path.stat().st_size <= 8_000_000, 'Oversized file: ' + path.name)
    return path.read_bytes()


def collect_return(directory, packet, blank):
    """Allowlisted files only; attached Python and prose are archived, never run."""
    directory = Path(directory).resolve()
    slot = packet['slot']
    names = ('form.json', 'SHA256SUMS.txt', 'provenance.json') if slot == 'A' else (
        'form.json', 'SHA256SUMS.txt', 'form.original.json', 'review-metadata.json',
        'validation.json', 'author_review_b.py')
    files = {name: read_small(directory / name) for name in names}
    allowed = dict(files)
    if slot == 'B':
        allowed.update({'../packet.json': encoded(packet), '../form.json': blank})
        require(files['form.original.json'] == blank, 'Original blank form copy differs')
    entries = {}
    for line in files['SHA256SUMS.txt'].decode('utf-8').splitlines():
        parts = line.split(None, 1)
        require(len(parts) == 2, 'Malformed SHA256SUMS line')
        digest, name = parts
        require(name in allowed and name not in entries, 'Unknown or duplicate checksum path')
        require(digest == sha(allowed[name]), 'Return checksum mismatch: ' + name)
        entries[name] = digest
    require(set(entries) == set(allowed) - {'SHA256SUMS.txt'}, 'Incomplete checksum coverage')
    meta = read_json(files['provenance.json' if slot == 'A' else 'review-metadata.json'])
    require(meta['protocol'] == packet['protocol'] and meta['slot'] == slot and
            meta['reviewerKind'] == 'AI', 'AI provenance binding')
    for key, digest in ((('sourcePacketSha256' if slot == 'A' else 'originalPacketSha256'), sha(encoded(packet))),
                        (('sourceFormSha256' if slot == 'A' else 'originalFormSha256'), sha(blank)),
                        (('submissionSha256' if slot == 'A' else 'returnedFormSha256'), sha(files['form.json']))):
        require(meta[key] == digest, 'AI provenance hash mismatch: ' + key)
    return files


def validate_ai_form(packet, form):
    """Reject malformed evidence; collect (rather than hide) consistency failures.

    Header acceptance is explicitly AI-only. No HUMAN/SYNTHETIC conversion and
    no fabricated exposure or coordinator attestations occur here.
    """
    human.shape(form, ('protocol', 'slot', 'packetSha256', 'status', 'reviewerIdentity',
                      'reviewerKind', 'independentReviewDeclared', 'priorExposure',
                      'completedAt', 'judgments'), 'AI form')
    require(form['protocol'] == packet['protocol'] and form['slot'] == packet['slot'] and
            form['packetSha256'] == sha(encoded(packet)), 'AI packet binding')
    require(form['reviewerKind'] == 'AI', 'AI returns only')
    require(form['status'] in ('COMPLETED', 'COMPLETED_AI_ONLY'), 'AI form incomplete')
    require(type(form['independentReviewDeclared']) is bool, 'AI declaration must be boolean')
    human.identity(form['reviewerIdentity'])
    human.text(form['priorExposure'], 'AI exposure declaration')
    human.timestamp(form['completedAt'], 'AI completedAt')
    rows = {r['pairId']: r for r in packet['pairs']}
    require(type(form['judgments']) is list and len(form['judgments']) == len(rows) == 61,
            'Expected 61 AI judgments')
    checked, violations = {}, []
    rubric = packet['rubric']
    for j in form['judgments']:
        human.shape(j, human.packet_source.blank_judgment(packet['pairs'][0]), 'AI judgment')
        pid = j['pairId']
        require(type(pid) is str and pid in rows and pid not in checked, 'Duplicate/unknown AI pair')
        row = rows[pid]
        for field, choices in (('extractionIssue', 'extractionStatus'),
                               ('structuralConcern', 'structuralConcernStatus'),
                               ('residualMeaning', 'residualMeaningStatus')):
            human.check_status_reason(j[field], rubric[choices], pid + ':' + field)
        human.enum(j['overall'], rubric['decisions'], pid + ':overall')
        human.enum(j['scope'], rubric['scope'], pid + ':scope')
        human.text(j['reason'], pid + ':reason')
        human.check_quotes(j['quotes'], row, pid, j['overall'] in ('SUPPORTED', 'CONTRADICTED'),
                           j['overall'] == 'SUPPORTED')
        require(type(j['groups']) is list and len(j['groups']) == len(row['groups']), 'AI group coverage')
        expected = {g['index'] for g in row['groups']}
        groups = {}
        for g in j['groups']:
            human.shape(g, ('index', *DIMENSIONS, 'reason', 'quotes'), pid + ':group')
            index = g['index']
            require(type(index) is int and index in expected and index not in groups, 'AI group index')
            for dim in DIMENSIONS:
                human.enum(g[dim], rubric['decisions' if dim == 'decision' else dim], pid + ':' + dim)
            human.text(g['reason'], pid + ':group reason')
            human.check_quotes(g['quotes'], row, pid, g['decision'] in ('SUPPORTED', 'CONTRADICTED'),
                               g['decision'] == 'SUPPORTED')
            if g['decision'] == 'SUPPORTED' and not (
                    g['relationshipAndNegation'] in ('SUPPORTED', 'NOT_APPLICABLE') and
                    g['temporalAndSpatialScope'] in ('SUPPORTED', 'NOT_APPLICABLE') and
                    g['centrality'] in ('CENTRAL', 'SUPPORTING', 'NOT_APPLICABLE')):
                violations.append({'pairId': pid, 'groupIndex': index,
                                   'code': 'UNRESOLVED_SUPPORTED_GROUP'})
            groups[index] = g
        if j['overall'] == 'SUPPORTED' and not (
                j['scope'] == 'COMPLETE' and j['extractionIssue']['status'] == 'CONSISTENT' and
                j['structuralConcern']['status'] == 'NONE_OBSERVED' and
                j['residualMeaning']['status'] == 'RESOLVED' and
                all(g['decision'] == 'SUPPORTED' for g in groups.values())):
            violations.append({'pairId': pid, 'groupIndex': None, 'code': 'UNRESOLVED_WHOLE_SUPPORT'})
        if any(g['decision'] == 'CONTRADICTED' for g in groups.values()) and j['overall'] not in ('CONTRADICTED', 'UNKNOWN'):
            violations.append({'pairId': pid, 'groupIndex': None, 'code': 'IGNORED_GROUP_CONTRADICTION'})
        checked[pid] = dict(j, groups=[groups[i] for i in sorted(groups)])
    return checked, violations


def compare(packets, raw_forms, model_loader, archive):
    require(set(raw_forms) == set(SLOTS), 'Both AI returns required')
    checked, violations = {}, {}
    for slot in SLOTS:
        checked[slot], violations[slot] = validate_ai_form(packets[slot], read_json(raw_forms[slot]))
    require(callable(archive), 'AI archival required')
    archive()  # Fail closed: no model labels are parsed if archival fails.
    labels = model_loader()
    require(set(labels) == set(checked['A']) == set(checked['B']), 'AI/model pair coverage')
    for label in labels.values():
        human.enum(label, human.packet_source.RUBRIC['decisions'], 'Model label')
    invalid = {slot: {v['pairId'] for v in violations[slot]} for slot in SLOTS}
    packet_rows = {r['pairId']: r for r in packets['A']['pairs']}
    rows, matrix, group_stats = [], Counter(), {d: Counter() for d in DIMENSIONS}
    for pid in sorted(checked['A']):
        a, b = checked['A'][pid], checked['B'][pid]
        reasons = human.unresolved_reasons(a, b)
        if any(j['scope'] != 'COMPLETE' for j in (a, b)):
            reasons.append('INCOMPLETE_OR_UNCERTAIN_SCOPE')
        for slot in SLOTS:
            if pid in invalid[slot]:
                reasons.append(slot + '_CONSISTENCY_VIOLATION')
        matrix[(a['overall'], b['overall'])] += 1
        for ga, gb in zip(a['groups'], b['groups']):
            for dim in DIMENSIONS:
                group_stats[dim]['denominator'] += 1
                group_stats[dim]['numerator'] += int(ga[dim] == gb[dim])
        rows.append({'pairId': pid, 'title': packet_rows[pid]['visible']['title'],
                     'question': packet_rows[pid]['question'],
                     'model': labels[pid], 'A': a['overall'], 'B': b['overall'],
                     'consistencyValid': {s: pid not in invalid[s] for s in SLOTS},
                     'resolvedForDiagnosticComparison': not reasons, 'unresolvedReasons': reasons})
    return {'protocol': PROTOCOL, 'domain': 'AI_REVIEW_DIAGNOSTIC',
            'status': 'AI_RETURNS_COMPARED_WITH_UNRESOLVED_ITEMS',
            'analysisContext': 'POST_OUTPUT_NOT_BLIND_NOT_INDEPENDENT_GOLD',
            'semanticQuality': 'UNJUDGED', 'independentHumanReviews': 0,
            'independenceStatus': 'AI_SELF_DECLARATIONS_NOT_AUTHENTICATED',
            'applicationEligible': False, 'meaningCertified': False, 'wholeRequestVerified': False,
            'quoteEntailmentAutomaticallyVerified': False, 'automaticAdjudication': False,
            'semanticPairs': 61, 'groupCountPerReviewer': sum(len(j['groups']) for j in checked['A'].values()),
            'overallAgreementIncludingFlaggedPairs': {'numerator': sum(r['A'] == r['B'] for r in rows),
                                                       'denominator': 61},
            'overallMatrix': [{'A': a, 'B': b, 'count': n} for (a, b), n in sorted(matrix.items())],
            'overallCounts': {s: dict(Counter(j['overall'] for j in checked[s].values())) for s in SLOTS},
            'groupAgreementIncludingFlaggedPairs': {d: dict(v) for d, v in group_stats.items()},
            'fieldAgreement': {d: {'numerator': sum((checked['A'][pid][d] if d == 'scope' else
                 checked['A'][pid][d]['status']) == (checked['B'][pid][d] if d == 'scope' else
                 checked['B'][pid][d]['status']) for pid in checked['A']), 'denominator': 61}
                 for d in ('extractionIssue', 'structuralConcern', 'residualMeaning', 'scope')},
            'consistencyViolations': violations,
            'validPairs': sum(all(r['consistencyValid'].values()) for r in rows),
            'resolvedPairs': sum(r['resolvedForDiagnosticComparison'] for r in rows),
            'unresolvedPairs': sum(not r['resolvedForDiagnosticComparison'] for r in rows),
            'modelDifferences': [r for r in rows if r['model'] != r['A'] or r['model'] != r['B']],
            'modelCrossTab': [{'model': label, 'A': a, 'B': b, 'count': n} for (label, a, b), n in
                sorted(Counter((r['model'], r['A'], r['B']) for r in rows).items())],
            'modelComparisonCoverage': {label: {
                'declaredCount': sum(r['model'] == label for r in rows),
                'resolvedDenominator': sum(r['model'] == label and r['resolvedForDiagnosticComparison'] for r in rows),
                'unresolvedCount': sum(r['model'] == label and not r['resolvedForDiagnosticComparison'] for r in rows),
                'accuracy': None} for label in human.packet_source.RUBRIC['decisions']},
            'pairs': rows, 'returnedFormSha256': {s: sha(raw_forms[s]) for s in SLOTS},
            'providerCalls': 0, 'serviceDbWrites': 0, 'newCostReservations': 0,
            'heldoutParsed': False, 'heldoutExecuted': False, 'annotationOraclesUsed': False}


def write_bundle(root, name, files):
    # Separate immutable output boundary; human comparison artifacts stay untouched.
    boundary = Path(root).resolve() / BASE
    require(not boundary.is_symlink() and boundary.resolve().is_relative_to(Path(root).resolve()),
            'AI output escapes checkout')
    require(name and Path(name).name == name and name not in ('.', '..'), 'Invalid AI bundle name')
    for rel in files:
        require(not Path(rel).is_absolute() and '..' not in Path(rel).parts, 'Invalid artifact path')
    output = boundary / name
    if output.exists():
        require(not output.is_symlink() and not any(p.is_symlink() for p in output.rglob('*')), 'Symlink in AI bundle')
        actual = {p.relative_to(output).as_posix() for p in output.rglob('*') if p.is_file()}
        require(actual == set(files) and all((output / rel).read_bytes() == raw for rel, raw in files.items()),
                'Existing AI bundle differs; preserved')
        return output
    output.mkdir(parents=True, exist_ok=False)
    for rel, raw in files.items():
        path = output / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reviewer-a-dir', type=Path)
    parser.add_argument('--reviewer-b-dir', type=Path)
    args = parser.parse_args(argv)
    require(bool(args.reviewer_a_dir) == bool(args.reviewer_b_dir), 'Both AI return directories required')
    if args.reviewer_a_dir is None:
        print(json.dumps({'protocol': PROTOCOL, 'status': 'AI_COMPARISON_NOT_REQUESTED',
                          'paidResultParsed': False, 'providerCalls': 0, 'independentHumanReviews': 0}))
        return
    packets, manifest = human.load_packets(ROOT)
    bundles = {}
    for slot, directory in (('A', args.reviewer_a_dir), ('B', args.reviewer_b_dir)):
        blank = (ROOT / human.packet_source.OUTPUT / ('reviewer-' + slot) / 'form.json').read_bytes()
        bundles[slot] = collect_return(directory, packets[slot], blank)
    seals = {s: {name: sha(raw) for name, raw in files.items()} for s, files in bundles.items()}
    bundle_id = sha(encoded(seals))
    originals = {slot + '/' + name: raw for slot, files in bundles.items() for name, raw in files.items()}
    originals['seal.json'] = encoded({'protocol': PROTOCOL, 'domain': 'AI_REVIEW_DIAGNOSTIC',
                                     'filesSha256': seals, 'identityAuthenticated': False})
    def archive():
        write_bundle(ROOT, 'sealed-' + bundle_id, originals)
    def model_loader():
        raw = human.packet_source.pinned(human.CANONICAL_ROOT, human.MODEL_RESULT,
                                        human.packet_source.PAID_PINS[human.MODEL_RESULT])
        return human.model_rows(read_json(raw), manifest)
    report = compare(packets, {s: bundles[s]['form.json'] for s in SLOTS}, model_loader, archive)
    report['sealedBundle'] = 'sealed-' + bundle_id
    report['modelResultSha256'] = human.packet_source.PAID_PINS[human.MODEL_RESULT]
    output = write_bundle(ROOT, 'comparison-' + sha(encoded(report)), {'comparison.json': encoded(report)})
    print(json.dumps({'status': report['status'], 'output': str(output), 'consistencyViolations':
        {s: len(v) for s, v in report['consistencyViolations'].items()},
        'modelDifferences': len(report['modelDifferences']), 'independentHumanReviews': 0, 'providerCalls': 0}))


if __name__ == '__main__':
    main()
