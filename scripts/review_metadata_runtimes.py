"""Validate the fixed 20 metadata durations; never apply or synthesize a collection.

python scripts/review_metadata_runtimes.py [--live] --output NEW_DIR
Offline checks saved evidence. --live adds repeated read-only catalog/history checks.
The resulting report is not an input accepted by apply_runtime_enrichment.py.
"""
import argparse
from collections import Counter
from pathlib import Path
import sys

import audit_runtime_coverage as coverage
import apply_runtime_enrichment as legacy
import metadata_search_activation as search
from catalog_pool import CatalogError, LocalCatalog, ROOT, digest, write_json
from runtime_detail_dry_run import decision, strict_json

require = search.require
POLICY = 'metadata-runtime-review-only-v1'


def packet(context, compiled):
    candidate = compiled['candidate']
    require(candidate['release_sha'] == search.app.PINS['release']
            and digest({k: v for k, v in candidate.items() if k != 'release_sha'}) == candidate['release_sha']
            and candidate['active'] is False and candidate['content_updates'] == [])
    sources = {r['row_sha']: r for r in context['projected']['rows']['catalog_metadata_sources']}
    records = {digest(r): r for r in compiled['version']['records']}
    entries = [e for e in candidate['entries'] if e['kind'] == 'RUNTIME']
    require(len(entries) == 20 and len({e['content_id'] for e in entries}) == 20)
    result = []
    for entry in entries:
        record = records[entry['record_sha']]
        reason, regenerated = search.app.review.validate_record(context, record)
        require(reason == 'ELIGIBLE' and regenerated == entry
                and entry['use'] == 'NULL_ONLY_DURATION_CANDIDATE')
        table, row = context['rows'][entry['source_row_sha']]
        source = sources[row['source_sha']]
        payload = source['payload']
        media = payload['media_type']
        field = coverage.TIME_FIELDS[media]
        raw = payload['data']['fields'][row['payload']['source_field']]
        minutes, reason = decision(media, {'source_field_present': raw['present'],
                                          'source_value_supported': raw['supported'],
                                          'source_value': raw['value']})
        require(table == 'catalog_metadata_runtime_candidates'
                and row['content_id'] == source['content_id'] == entry['content_id']
                and source['source_kind'] == 'detail' and payload['provider'] == 'TMDB'
                and payload['data']['returned_id'] == payload['tmdb_id']
                and row['target_field'] == field and minutes == row['minutes'] == entry['reviewed_value']['minutes']
                and row['payload']['source_value'] == raw and row['payload']['reason'] == reason
                and row['payload']['expected_existing'] is None
                and context['public'][entry['content_id']][field] is None)
        result.append({'content_id': entry['content_id'], 'title': context['public'][entry['content_id']]['title'],
                       'media_type': media, 'tmdb_id': payload['tmdb_id'], 'target_field': field,
                       'minutes': minutes, 'scope': entry['reviewed_value']['scope'], 'expected_existing': None,
                       'source_row_sha': row['row_sha'], 'source_sha': source['row_sha'],
                       'record_sha': entry['record_sha'], 'endpoint': payload['endpoint'],
                       'fetched_at_utc': payload['fetched_at_utc'], 'response_sha256': payload['response_sha256'],
                       'source_value': raw['value'], 'reason': reason})
    require(Counter(r['media_type'] for r in result) == {'MOVIE': 11, 'TV': 9})
    # Recompute the other eight detail decisions rather than silently dropping them.
    excluded = []
    selected = {r['content_id'] for r in result}
    for source in sources.values():
        if source['source_kind'] != 'detail' or source['content_id'] in selected:
            continue
        payload = source['payload']; media = payload['media_type']
        field = coverage.TIME_FIELDS[media]
        raw = payload['data']['fields']['runtime' if media == 'MOVIE' else 'episode_run_time']
        minutes, reason = decision(media, {'source_field_present': raw['present'],
                                          'source_value_supported': raw['supported'], 'source_value': raw['value']})
        existing = context['public'][source['content_id']][field]
        require((minutes is not None and existing == minutes) or
                (minutes is None and existing is None and reason == 'EMPTY_EPISODE_RUNTIME'))
        excluded.append({'content_id': source['content_id'], 'existing': existing,
                         'reason': 'PRESERVE_EXISTING' if minutes is not None else reason})
    require(Counter(r['reason'] for r in excluded) == {'PRESERVE_EXISTING': 3, 'EMPTY_EPISODE_RUNTIME': 5})
    return {'policy': POLICY, 'collection_sha256': candidate['batch_sha'],
            'review_version_sha256': candidate['version_sha'], 'release_sha256': candidate['release_sha'],
            'candidates': sorted(result, key=lambda r: r['content_id']),
            'excluded_details': sorted(excluded, key=lambda r: r['content_id']),
            'external_fact_check': 'NOT_PERFORMED', 'reviewer_identity': 'DECLARED_NOT_AUTHENTICATED',
            'application_apply_supported': False}


def read_legacy(db):
    require(legacy.schema_status(db), 'Existing runtime provenance table required; no creation.')
    output = db.run("SET SESSION MAX_EXECUTION_TIME=8000; "
                    "START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY; "
                    "SELECT JSON_OBJECT('content_id',content_id,'target_field',target_field,'minutes',minutes,"
                    "'collection_sha256',collection_sha256,'proposal_sha256',proposal_sha256,'evidence',evidence,"
                    "'applied_at',DATE_FORMAT(applied_at,'%Y-%m-%dT%H:%i:%s.%fZ')) "
                    "FROM catalog_runtime_enrichments ORDER BY content_id,target_field LIMIT 5001; ROLLBACK;")
    rows = [strict_json(line) for line in output.splitlines() if line]
    require(len(rows) <= 5000)
    return rows


def validate_current(context, data, snapshot, provenance):
    baseline = context['bundle']['baseline'][1]
    require(coverage.snapshot_hash(snapshot) == coverage.snapshot_hash(baseline),
            'Runtime/schema/mapping baseline changed; no adoption.')
    audit = coverage.analyze(snapshot)
    require(not audit['blockers'] and not audit['manual_review'])
    current = {r['id']: r for r in snapshot['contents']}
    mappings = {r['content_id']: r for r in snapshot['sources']}
    known = {(r['id'], coverage.TIME_FIELDS[r['type']]): r[coverage.TIME_FIELDS[r['type']]]
             for r in snapshot['contents'] if r[coverage.TIME_FIELDS[r['type']]] is not None}
    require(len(known) == len(provenance) == 21
            and len({(r['content_id'], r['target_field']) for r in provenance}) == 21,
            'Existing runtime provenance is incomplete or conflicting.')
    require({(r['content_id'], r['target_field']): r['minutes'] for r in provenance} == known,
            'Existing runtime provenance disagrees with Content.')
    proof_ids = {r['content_id'] for r in provenance}
    for row in data['candidates']:
        ident = row['content_id']
        require(current[ident]['type'] == row['media_type']
                and current[ident][row['target_field']] is None
                and mappings[ident] == {'content_id': ident, 'media_type': row['media_type'], 'tmdb_id': row['tmdb_id']}
                and ident not in proof_ids, 'Duration candidate has a current value, mapping or provenance conflict.')
    return audit['coverage']


def live_state(db, context, compiled, expected, data):
    env, metadata = search.current(db, context, expected, search.view_payload(context, compiled))
    snapshot = coverage.read_snapshot(db)
    provenance = read_legacy(db)
    validate_current(context, data, snapshot, provenance)
    return {'environment': env, 'metadata': metadata, 'runtime': snapshot, 'legacy_provenance': provenance}


def run(output, live=False, db=None):
    output = Path(output)
    require(not output.exists(), 'Existing output is never overwritten.')
    context, compiled, expected = search.fixed_context()
    data = packet(context, compiled)
    state = None
    if live:
        db = db if db is not None else LocalCatalog()
        state = live_state(db, context, compiled, expected, data)
        require(state == live_state(db, context, compiled, expected, data),
                'Target changed during review; refresh and review again.')
    code_files = set(search.code_hashes()) | {'scripts/review_metadata_runtimes.py',
        'scripts/apply_runtime_enrichment.py', 'scripts/runtime_detail_dry_run.py', 'scripts/audit_runtime_coverage.py'}
    report = {'policy': POLICY, 'gate': 'VALIDATED_FOR_PATH_DESIGN' if live else 'OFFLINE_VALIDATED_LIVE_NOT_CHECKED',
              'packet_sha256': digest(data), 'candidate_count': 20, 'movie_count': 11, 'tv_count': 9,
              'preserved_existing_details': 3, 'empty_tv_details': 5,
              'current_null_candidates': 20 if live else None, 'existing_known_durations': 21 if live else None,
              'state_sha256': digest(state) if live else None,
              'code_sha256': {n: search.app.draft.file_sha(ROOT/n) for n in sorted(code_files)},
              'application_apply_supported': False, 'application_db_writes': 0, 'provider_calls': 0,
              'next_path_requirements': [
                  'Native metadata lineage; do not fabricate a legacy runtime collection or re-fetch evidence.',
                  'Pin target, code, inputs, full public state, raw/review/search history and all legacy proofs.',
                  'Back up before writes; use shared advisory lock plus locked NULL/mapping/history checks.',
                  'Atomic 20 Content fills and native lineage proofs; preserve the 21 existing proofs byte-for-byte.',
                  'Explicit receipt/replay for lost acknowledgement; refuse partial/conflicting application.',
                  'Separate isolated rollback/race/replay tests before application DB execution.'
              ]}
    output.mkdir(parents=True, exist_ok=False)
    write_json(output/'runtime-review.json', data)
    if state is not None:
        write_json(output/'read-only-state.json', state)
    write_json(output/'report.json', report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true')
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        report = run(args.output, args.live)
        print(search.stage.canonical({k: report[k] for k in ('gate', 'packet_sha256', 'candidate_count', 'application_db_writes')}))
        return 0
    except (CatalogError, ValueError, KeyError, TypeError, OSError, RecursionError):
        print('Runtime review failed; SQL, credentials and server output withheld. No apply command.', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
