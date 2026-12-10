"""Bounded live TMDB diagnostic; public catalog SELECTs only, no running chat or LLM."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
from uuid import uuid4

from catalog_pool import CatalogError, LocalCatalog, ROOT, write_json

MARKER = 'TMDB_READINESS_TWO_WORKS_V1'
FIELDS = ('content_id', 'media', 'tmdb_id', 'title', 'overview', 'genres',
          'release_date', 'runtime_minutes', 'episode_runtime_minutes')
PROJECTION = "JSON_OBJECT('content_id',c.id,'media',c.type,'tmdb_id',s.tmdb_id," \
    "'title',c.title,'overview',c.overview,'genres',c.genres,'release_date',c.release_date," \
    "'runtime_minutes',c.runtime_minutes,'episode_runtime_minutes',c.episode_runtime_minutes)"
JOIN = ' FROM contents c JOIN catalog_import_sources s ON s.content_id=c.id AND s.media_type=c.type '
PREFIX = 'SET SESSION MAX_EXECUTION_TIME=3000; START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY;\n'


def validate(rows):
    if not isinstance(rows, list) or len(rows) != 2:
        raise CatalogError('Exactly one public movie and one TV work are required.')
    if {r.get('media') for r in rows} != {'MOVIE', 'TV'}:
        raise CatalogError('Both MOVIE and TV are required.')
    for row in rows:
        if set(row) != set(FIELDS):
            raise CatalogError('Unexpected public snapshot fields.')
        for key, limit in [('content_id', 2**63 - 1), ('tmdb_id', 2**31 - 1)]:
            if type(row[key]) is not int or not 1 <= row[key] <= limit:
                raise CatalogError('Invalid public identity.')
        for key, limit in [('title', 255), ('overview', 2000), ('genres', 200)]:
            value = row[key]
            if (value is None and key != 'title'):
                continue
            if not isinstance(value, str) or len(value) > limit or (key == 'title' and not value.strip()):
                raise CatalogError('Invalid public metadata.')
        try:
            from datetime import date
            date.fromisoformat(row['release_date'])
        except (ValueError, TypeError):
            raise CatalogError('Public release date is required.') from None
        for key in ['runtime_minutes', 'episode_runtime_minutes']:
            if row[key] is not None and (type(row[key]) is not int or not -2**31 <= row[key] < 2**31):
                raise CatalogError('Invalid runtime field.')
    if len({r['content_id'] for r in rows}) != 2:
        raise CatalogError('Duplicate public identity.')
    return sorted(rows, key=lambda r: r['content_id'])


def read_public(db, ids=None):
    if ids is None:
        sql = PREFIX + '\n'.join(
            f"SELECT {PROJECTION}{JOIN}WHERE c.type='{media}' AND c.release_date IS NOT NULL "
            "AND c.title IS NOT NULL AND TRIM(c.title)<>'' AND s.tmdb_id BETWEEN 1 AND 2147483647 "
            'ORDER BY c.id LIMIT 1;' for media in ['MOVIE', 'TV']) + '\nCOMMIT;'
    else:
        if len(ids) != 2 or any(type(i) is not int or not 1 <= i <= 2**63-1 for i in ids):
            raise CatalogError('Invalid final snapshot scope.')
        sql = PREFIX + f'SELECT {PROJECTION}{JOIN}WHERE c.id IN ({",".join(map(str, ids))}) ORDER BY c.id LIMIT 3;\nCOMMIT;'
    try:
        return validate([json.loads(line) for line in db.run(sql).splitlines() if line])
    except (ValueError, KeyError, AttributeError, TypeError):
        raise CatalogError('Invalid public catalog response; raw output withheld.') from None


def execute(run, db=None, process=subprocess.run):
    # Missing token never opens the database or makes a provider call.
    if not os.environ.get('APP_TMDB_READACCESSTOKEN', '').strip():
        raise CatalogError('TMDB token is missing; configure it privately in the Windows user environment.')
    db = db or LocalCatalog()
    rows = read_public(db)
    folder = ROOT/'target/tmdb-readiness-20261130'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid4().hex[:8])
    folder.mkdir(parents=True)
    snapshot = folder/'public-snapshot.json'
    write_json(snapshot, rows)
    receipt = {'status': 'PREPARED', 'scope': 'two public catalog snapshots + standalone metadata/detail tool; not running chat',
               'publicContentIds': [r['content_id'] for r in rows], 'maxRemoteCalls': 2,
               'snapshotSha256': hashlib.sha256(snapshot.read_bytes()).hexdigest(),
               'llmCalls': 0, 'serviceDatabaseWrites': 0, 'backendActivated': False}
    write_json(folder/'verification.json', receipt)
    if not run:
        return folder, receipt
    env = {**os.environ, 'TMDB_READINESS_RUN': MARKER, 'TMDB_READINESS_FOLDER': str(folder.resolve())}
    # One invocation, no application retry, no token in arguments or properties.
    receipt['status'] = 'STARTED'
    write_json(folder/'verification.json', receipt)
    try:
        with (folder/'maven.log').open('w', encoding='utf-8') as log:
            result = process([str(ROOT/'mvnw.cmd'), '-o', '-q', '-Dtest=TmdbLiveReadinessCheck', 'test'],
                             cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=150)
        report = json.loads((folder/'provider-report.json').read_text(encoding='utf-8'))
        receipt['provider'] = report
        receipt['catalogUnchanged'] = read_public(db, receipt['publicContentIds']) == rows
        if result.returncode != 0 or report.get('status') != 'PASS' or not receipt['catalogUnchanged']:
            raise CatalogError('Live diagnostic did not pass; keep disabled and inspect the sanitized report.')
        receipt['status'] = 'PASS'
    except (OSError, ValueError, subprocess.TimeoutExpired):
        receipt['status'] = 'NOT_COMPLETED'
        raise CatalogError('Live diagnostic stopped; no automatic retry. See the diagnostic folder.') from None
    except CatalogError:
        receipt['status'] = 'FAIL'
        raise
    finally:
        write_json(folder/'verification.json', receipt)
    return folder, receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true', help='Explicitly allow at most two live TMDB GETs')
    args = parser.parse_args()
    try:
        folder, receipt = execute(args.run)
        print(json.dumps({'status': receipt['status'], 'folder': str(folder.relative_to(ROOT))}))
        return 0
    except CatalogError as error:
        print(str(error))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
