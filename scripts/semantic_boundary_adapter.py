"""Separate offline JSON request/response adapter for pinned public development wires.

No SDK client, provider transport, key lookup, DB, billing or historical labels.
Default is readiness. --build replays explicitly synthetic abstentions only.
"""
import argparse
import copy
from dataclasses import dataclass
from pathlib import Path
import json

import evidence_semantic_boundaries as boundary
import prepare_evidence_responsibility_review as source

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = 'OFFLINE_SEMANTIC_BOUNDARY_ADAPTER_V1'
DOMAIN = 'OFFLINE_UNJUDGED_DECLARATION'
BASE = 'target/semantic-boundary-adapter-20261129'
BOUNDARY_CODE = 'scripts/evidence_semantic_boundaries.py'
BOUNDARY_CODE_PIN = '427a56646eae55ffc6be56e3f80abcaa4444b198991bca34232c1fc712d90021'
MAX_WIRE_BYTES, MAX_CONTEXT_BYTES, MAX_RESPONSE_BYTES = 262144, 65536, 65536
MAX_TOTAL_WIRE_BYTES = 2097152
LEGACY_SDK_CONTEXT_UTF16_LIMIT = 196608  # Observed frozen EvidenceResponsibilitySdkAdapter.MAX_REQUEST_CHARS.
require, encoded, compact, sha, read_json = source.require, source.encoded, source.compact, source.sha, source.read_json

BRIDGE = """
ADAPTER OUTPUT CONTRACT (takes precedence over the examples' fixture format):
Return only the supplied new JSON schema, not an example case or the old schema.
For each original semantic group declare all five facets with applicability
REQUIRED, NOT_REQUIRED or UNCERTAIN, and status SUPPORTED, CONTRADICTED, UNKNOWN
or NOT_APPLICABLE. Applicability is your unverified interpretation of the WHOLE
question, not a server assertion. NOT_REQUIRED requires NOT_APPLICABLE;
UNCERTAIN requires UNKNOWN and an AMBIGUOUS whole interpretation/UNKNOWN verdict.
At least one facet per semantic group must be REQUIRED or UNCERTAIN.
Every REQUIRED facet needs support before group SUPPORTED. Do not omit required
subject, time, place, specificity, reciprocity, family context or centrality.
Use the group reason to explain applicability and evidence. Do not treat each
facet as required just because the schema contains it. Do not mark it irrelevant
just because support is absent. Preserve residual meaning of the whole question.
Echo the new protocol/domain/fingerprint and each exact ID/snapshot hash.
No applicability, support or same-scope counterevidence declaration is certified.
"""


@dataclass(frozen=True)
class Prepared:
    batch_id: str
    source_wire_sha256: str
    context: dict
    schema: dict
    wire: dict


def public_inputs(root=ROOT):
    source.pinned(Path(root), BOUNDARY_CODE, BOUNDARY_CODE_PIN)
    wires, plan, policy = source.load(root)
    source.neutral_rows(wires, plan, policy)  # Full pinned plan/wire/context coverage, no labels.
    by_hash = {w['wireSha256']: w for w in wires}
    steps = [s for s in plan['header']['steps'] if not s['serverOnly']]
    require(len(steps) == 17, 'Expected 17 semantic development requests')
    supplement = boundary.artifacts(root)['prompt-supplement.txt'].decode('utf-8') + BRIDGE
    return [(by_hash[s['wireSha256']], s) for s in steps], supplement


def obj(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}


def enum(*values):
    return {'type': 'string', 'enum': list(values)}


def array(items, lo, hi):
    return {'type': 'array', 'items': items, 'minItems': lo, 'maxItems': hi}


def response_schema(context):
    reason = {'type': 'string', 'minLength': 1, 'maxLength': 400}
    facet = obj({'applicability': enum('REQUIRED', 'NOT_REQUIRED', 'UNCERTAIN'), 'status': enum(*boundary.STATES)})
    quote = obj({'field': enum('TITLE', 'OVERVIEW'), 'quote': {'type': 'string', 'minLength': 1, 'maxLength': 160}})
    group = obj({'index': {'type': 'integer', 'enum': [g['index'] for g in context['groups']]},
                 'decision': enum(*boundary.DECISIONS),
                 'facets': obj({f: copy.deepcopy(facet) for f in boundary.FACETS}),
                 'counterevidence': enum('EXPLICIT_INCOMPATIBLE_SAME_SCOPE', 'NOT_ESTABLISHED'),
                 'reason': reason, 'quotes': array(quote, 0, 1)})
    assessment = obj({'interpretation': enum('CLEAR', 'AMBIGUOUS'), 'residualMeaning': enum('RESOLVED', 'UNRESOLVED'),
                      'decision': enum(*boundary.DECISIONS), 'scope': enum('COMPLETE', 'UNCERTAIN'),
                      'groups': array(group, len(context['groups']), len(context['groups'])), 'reason': reason})
    row = obj({'id': {'type': 'integer', 'enum': [c['id'] for c in context['candidates']]},
               'snapshotSha256': enum(*(sha(compact(c)) for c in context['candidates'])), 'assessment': assessment})
    return obj({'protocol': enum(PROTOCOL), 'domain': enum(DOMAIN), 'fingerprint': enum(context['fingerprint']),
                'judgments': array(row, len(context['candidates']), len(context['candidates']))})


def _prepare(entry, step, instruction):
    original = entry['request']
    require(sha(compact(original)) == entry['wireSha256'] == step['wireSha256'], 'Source wire hash')
    old = read_json(original['input'][0]['content'])
    require(old['fingerprint'] == step['fingerprint'] and old['groups'], 'Semantic source binding')
    require(1 <= len(old['candidates']) <= 4 and 1 <= len(old['groups']) <= 8, 'Request bounds')
    context = copy.deepcopy(old)
    context.update(protocol=PROTOCOL, fingerprint='', parentFingerprint=old['fingerprint'],
                   sourceParentFingerprint=old['parentFingerprint'], sourceWireSha256=entry['wireSha256'],
                   boundaryFixtureSha256=boundary.FIXTURE_SHA256,
                   facetPolicy='MODEL_DECLARED_APPLICABILITY_NOT_SERVER_ATTESTED', instruction=instruction)
    # Bind the schema template before adding the fingerprint; avoids a circular hash.
    context['responseSchemaTemplateSha256'] = sha(compact(response_schema(context)))
    context['fingerprint'] = sha(compact(context))
    schema = response_schema(context)
    wire = copy.deepcopy(original)
    wire['input'][0]['content'] = compact(context).decode('utf-8')
    wire['instructions'] = instruction
    wire['text']['format'] = {'name': 'offline_semantic_boundaries_v1', 'type': 'json_schema', 'strict': True, 'schema': schema}
    require(not any(wire[k] for k in ('store', 'background', 'stream')), 'Offline wire flags')
    require(len(compact(context)) <= MAX_CONTEXT_BYTES and len(compact(wire)) <= MAX_WIRE_BYTES, 'New request too large')
    return Prepared(step['batchId'], entry['wireSha256'], context, schema, wire)


def prepare(batch_id, root=ROOT):
    pairs, instruction = public_inputs(root)
    matched = [(entry, step) for entry, step in pairs if step['batchId'] == batch_id]
    require(len(matched) == 1, 'Unknown semantic batch')
    return _prepare(*matched[0], instruction)


def snapshots(prepared):
    return {c['id']: copy.deepcopy(c) for c in prepared.context['candidates']}


def check_snapshots(prepared, current):
    require(type(current) is dict, 'Current snapshots must be a dictionary')
    for c in prepared.context['candidates']:
        require(type(current.get(c['id'])) is dict and compact(current[c['id']]) == compact(c), 'Snapshot changed or missing')


def check_assessment(context, candidate, assessment):
    boundary.shape(assessment, ('interpretation', 'residualMeaning', 'decision', 'scope', 'groups', 'reason'), 'assessment')
    require(type(assessment['groups']) is list and len(assessment['groups']) == len(context['groups']), 'Group coverage')
    transformed, requirements, seen = [], [], set()
    for g in assessment['groups']:
        boundary.shape(g, ('index', 'decision', 'facets', 'counterevidence', 'reason', 'quotes'), 'group')
        index = g['index']
        require(type(index) is int and 0 <= index < len(context['groups']) and index not in seen, 'Group index')
        seen.add(index)
        boundary.text(g['reason'], 'group reason', 400)
        boundary.shape(g['facets'], boundary.FACETS, 'facets')
        required, statuses = [], {}
        for name, f in g['facets'].items():
            boundary.shape(f, ('applicability', 'status'), 'facet')
            boundary.enum(f['applicability'], ('REQUIRED', 'NOT_REQUIRED', 'UNCERTAIN'), 'applicability')
            boundary.enum(f['status'], boundary.STATES, 'facet status')
            if f['applicability'] == 'NOT_REQUIRED':
                require(f['status'] == 'NOT_APPLICABLE', 'Irrelevant facet must be NOT_APPLICABLE')
            else:
                required.append(name)
                require(f['status'] != 'NOT_APPLICABLE', 'Applicable facet cannot be NOT_APPLICABLE')
                if f['applicability'] == 'UNCERTAIN':
                    require(f['status'] == 'UNKNOWN' and assessment['interpretation'] == 'AMBIGUOUS',
                            'Uncertain applicability must defer interpretation')
            statuses[name] = f['status']
        require(required, 'Vacuous semantic group')
        requirements.append({'index': index, 'description': context['groups'][index]['source'], 'requiredFacets': required})
        transformed.append(dict(g, facets=statuses))
    boundary.text(assessment['reason'], 'assessment reason', 400)
    view = {'caseId': 'OFFLINE-' + str(candidate['id']), 'family': 'UNJUDGED_MODEL_DECLARATION',
            'contrastSet': 'NOT_GOLD', 'question': context['question'],
            'visible': {'title': candidate['title'], 'overview': candidate['overview']},
            'requirements': requirements, 'assessment': dict(assessment, groups=transformed)}
    return boundary.check(view)


def check_response(prepared, raw, current, root=ROOT):
    require(isinstance(prepared, Prepared), 'Prepared request required')
    expected = prepare(prepared.batch_id, root)
    require(prepared == expected, 'Prepared request/schema/wire changed')
    check_snapshots(expected, current)
    require(type(raw) is bytes and len(raw) <= MAX_RESPONSE_BYTES, 'Response byte bound')
    response = read_json(raw)
    boundary.shape(response, ('protocol', 'domain', 'fingerprint', 'judgments'), 'response')
    require(response['protocol'] == PROTOCOL and response['domain'] == DOMAIN and
            response['fingerprint'] == expected.context['fingerprint'], 'Response protocol/fingerprint')
    require(type(response['judgments']) is list, 'Candidate coverage')
    allowed = snapshots(expected)
    # current may be a larger catalog; response still covers exactly this request.
    require(len(response['judgments']) == len(allowed), 'Candidate coverage')
    checked = {}
    for row in response['judgments']:
        boundary.shape(row, ('id', 'snapshotSha256', 'assessment'), 'judgment')
        cid = row['id']
        require(type(cid) is int and cid in allowed and cid not in checked, 'Candidate ID')
        require(row['snapshotSha256'] == sha(compact(allowed[cid])), 'Response snapshot binding')
        checked[cid] = check_assessment(expected.context, allowed[cid], row['assessment'])
    require(prepared == expected, 'Prepared changed during checking')
    check_snapshots(expected, current)
    return {'protocol': PROTOCOL, 'state': 'OFFLINE_DECLARATIONS_CHECKED_NOT_ENTAILED',
            'batchId': prepared.batch_id, 'candidateIds': list(allowed),
            'declarations': [checked[cid] for cid in allowed], 'semanticQuality': 'UNJUDGED',
            'wholeRequestVerified': False, 'applicationEligible': False, 'meaningCertified': False,
            'providerCalls': 0}


def synthetic_response(prepared):
    rows = []
    for c in prepared.context['candidates']:
        groups = [{'index': g['index'], 'decision': 'UNKNOWN',
                   'facets': {f: {'applicability': 'UNCERTAIN', 'status': 'UNKNOWN'} for f in boundary.FACETS},
                   'counterevidence': 'NOT_ESTABLISHED', 'reason': 'TEST_SYNTHETIC: no semantic inference', 'quotes': []}
                  for g in prepared.context['groups']]
        rows.append({'id': c['id'], 'snapshotSha256': sha(compact(c)), 'assessment': {
            'interpretation': 'AMBIGUOUS', 'residualMeaning': 'UNRESOLVED', 'decision': 'UNKNOWN',
            'scope': 'UNCERTAIN', 'groups': groups, 'reason': 'TEST_SYNTHETIC: codec replay, not a model judgment'}})
    return {'protocol': PROTOCOL, 'domain': DOMAIN, 'fingerprint': prepared.context['fingerprint'], 'judgments': rows}


def build(root=ROOT):
    pairs, instruction = public_inputs(root)
    prepared = [_prepare(entry, step, instruction) for entry, step in pairs]
    requests, replays, schemas, measurements = [], [], [], []
    total = 0
    for p in prepared:
        wire_raw, context_raw = compact(p.wire), compact(p.context)
        total += len(wire_raw)
        require(total <= MAX_TOTAL_WIRE_BYTES, 'Aggregate wire bound')
        response = synthetic_response(p)
        checked = check_response(p, encoded(response), snapshots(p), root)
        requests.append({'batchId': p.batch_id, 'sourceWireSha256': p.source_wire_sha256,
                         'wireSha256': sha(wire_raw), 'wireBytes': len(wire_raw), 'request': p.wire})
        replays.append({'batchId': p.batch_id, 'origin': 'TEST_SYNTHETIC_NOT_MODEL_OUTPUT', 'response': response, 'checked': checked})
        schemas.append({'batchId': p.batch_id, 'schema': p.schema, 'valid': response})
        measurements.append({'batchId': p.batch_id, 'candidates': len(p.context['candidates']),
                             'groups': len(p.context['groups']), 'contextBytes': len(context_raw),
                             'contextUtf16': len(context_raw.decode('utf-8').encode('utf-16-le')) // 2,
                             'wireBytes': len(wire_raw), 'syntheticResponseBytes': len(encoded(response)),
                             'inheritedOutputTokenCap': p.wire['max_output_tokens']})
    report = {'protocol': PROTOCOL, 'state': 'LOCAL_JSON_WIRE_RESPONSE_COMPATIBILITY_ONLY',
              'semanticRequests': len(prepared), 'semanticCandidates': sum(m['candidates'] for m in measurements),
              'sourcePlanServerOnlyStepsNotAdapted': 3, 'syntheticUnknownDeclarations': 61,
              'measurements': measurements, 'totalWireBytes': total,
              'totalContextUtf16': sum(m['contextUtf16'] for m in measurements),
              'legacySdkContextUtf16Limit': LEGACY_SDK_CONTEXT_UTF16_LIMIT,
              'legacySdkContextLimitExceeded': sum(m['contextUtf16'] for m in measurements) > LEGACY_SDK_CONTEXT_UTF16_LIMIT,
              'maxContextBytes': max(m['contextBytes'] for m in measurements),
              'maxWireBytes': max(m['wireBytes'] for m in measurements),
              'limits': {'wireBytes': MAX_WIRE_BYTES, 'contextBytes': MAX_CONTEXT_BYTES,
                         'responseBytes': MAX_RESPONSE_BYTES, 'aggregateWireBytes': MAX_TOTAL_WIRE_BYTES},
              'sourceInputPins': source.INPUT_PINS, 'boundaryCodeSha256': BOUNDARY_CODE_PIN,
              'boundaryFixtureSha256': boundary.FIXTURE_SHA256,
              'facetApplicabilitySource': 'MODEL_SELF_DECLARATION_NOT_SERVER_ATTESTED',
              'schemaValidation': 'STRICT_LOCAL_SHAPE_AND_DECLARATION_CHECKS',
              'sdkCompatibilityVerified': False, 'providerSchemaAcceptanceVerified': False,
              'tokenAdequacyLatencyOrCostMeasured': False, 'modelQualityMeasured': False,
              'semanticQuality': 'UNJUDGED', 'accuracy': None, 'independentHumanReviews': 0,
              'wholeRequestVerified': False, 'applicationEligible': False, 'meaningCertified': False,
              'providerCalls': 0, 'serviceDbWrites': 0, 'newCostReservations': 0,
              'heldoutParsed': False, 'heldoutExecuted': False, 'historicalLabelsUsedAsGold': False}
    return {'requests.json': encoded(requests), 'synthetic-replay.json': encoded(replays),
            'schema-cases.json': encoded(schemas), 'compatibility.json': encoded(report)}


def write_bundle(root, files):
    root = Path(root).resolve()
    require(type(files) is dict and bool(files) and all(type(k) is str and Path(k).name == k and
            k not in ('.', '..') and type(v) is bytes for k, v in files.items()), 'Invalid artifact')
    boundary_path = root / BASE
    require(boundary_path.resolve().is_relative_to(root), 'Output escapes checkout')
    output = boundary_path / ('adapter-' + sha(encoded({k: sha(v) for k, v in files.items()})))
    if output.exists():
        require(not output.is_symlink() and not any(p.is_symlink() for p in output.rglob('*')), 'Output symlink')
        require({p.name for p in output.iterdir()} == set(files) and
                all((output / k).read_bytes() == v for k, v in files.items()), 'Existing adapter artifacts differ; preserved')
        return output
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        with (output / name).open('xb') as stream:
            stream.write(raw)
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', action='store_true')
    args = parser.parse_args(argv)
    if not args.build:
        print(json.dumps({'protocol': PROTOCOL, 'state': 'OFFLINE_ADAPTER_NOT_REQUESTED',
                          'inputsParsed': False, 'providerCalls': 0}))
        return
    files = build()
    out = write_bundle(ROOT, files)
    print(json.dumps({'protocol': PROTOCOL, 'output': str(out), 'semanticRequests': 17,
                      'syntheticUnknownDeclarations': 61, 'providerCalls': 0}))


if __name__ == '__main__':
    main()
