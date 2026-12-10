"""V9 readiness/facts and durable single consumption, exclusively offline fixtures.

No operational constructor, transport, private loader, reservation or launch API.
Successful handoff remains a review for the closed Java binding inspector.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import threading
import uuid

import external_research_usage_v9_contract as C
import external_research_usage_v8_activation as frozen

WORK = 'target/external-research-usage-v9-semantic-20261205'
MARKER = 'semantic-fixture.json'
SLOT = 'synthetic-semantic-consumption'
PURPOSE = dict(syntheticOnly=True, purpose='V9_SEMANTIC_CONSUMPTION_ONLY')
EVIDENCE = ('local-initial/report.json', 'tmdb/report.json', 'local-final/report.json', 'account-report.json')
EXTRA = frozenset(C.FRESH+'/'+p for p in (*frozen.RECEIPTS, *EVIDENCE, 'account-driver.lock'))
FILES = C.PATHS | EXTRA | {MARKER}
SOURCES = ('scripts/external_research_usage_v9_semantic.py', 'scripts/test_external_research_usage_v9_semantic.py',
    'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_SEMANTIC_2026-12-05.md')


class Stopped(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Stopped('V9_SEMANTIC_'+code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class FixtureReader(C.PublicReader):
    def __init__(self, root, prepared_sha256):
        super().__init__(root, prepared_sha256, fixture=True)

    def _path(self, rel):
        need(type(rel) is str and rel in FILES | {SLOT+'/consumed.json'}, 'PATH')
        path = self.root/rel
        need(self.root.is_absolute() and self.root == self.root.resolve() and path == path.resolve(), 'REDIRECT')
        for p in (path, *path.parents):
            info = p.lstat()
            need(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400), 'REDIRECT')
        return path

    def tree(self):
        folder = self._path(C.FRESH+'/run.lock').parent
        pending = [(folder, 0)]; found = set(); count = 0
        while pending:
            directory, depth = pending.pop()
            need(depth <= 4, 'TREE_BOUND')
            with os.scandir(directory) as entries:
                for entry in entries:
                    count += 1; need(count <= 64, 'TREE_BOUND')
                    info = entry.stat(follow_symlinks=False)
                    need(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400), 'REDIRECT')
                    p = Path(entry.path)
                    if stat.S_ISDIR(info.st_mode):
                        pending.append((p, depth+1))
                    else:
                        need(stat.S_ISREG(info.st_mode), 'TREE_TYPE')
                        found.add(p.relative_to(self.root).as_posix())
        expected = {p for p in FILES if p.startswith(C.FRESH+'/')}
        need(found == expected, 'TREE_SET')

    def capture(self):
        C.exact(C.decode(self._read(MARKER)), PURPOSE)
        self.tree()
        raw = {rel: self._read(rel) for rel in sorted(FILES)}
        self.tree()
        return raw


def validate_readiness(raw, prepared, current):
    read = lambda rel: C.decode(raw[C.FRESH+'/'+rel])
    report = read('readiness.json'); auth = C.decode(raw[C.READ_APPROVAL])
    C.schema(report, {'scope','status','observedAt','sourceManifestSha256','readOnlyApproval','evidenceSha256',
        'receiptSha256','tmdbGets','databaseBatches','openAiCalls','serviceDatabaseWrites','paidExecutionApproved'})
    for key, expected in dict(scope=C.READONLY, status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED',
            sourceManifestSha256=prepared['executionArtifacts']['working'], readOnlyApproval=auth,
            tmdbGets=4, databaseBatches=2, openAiCalls=0, serviceDatabaseWrites=0, paidExecutionApproved=False).items():
        C.exact(report[key], expected)
    frozen.V.stamp(report['observedAt'], current)
    for key, paths in (('evidenceSha256', EVIDENCE), ('receiptSha256', frozen.RECEIPTS)):
        C.schema(report[key], set(paths))
        for rel in paths:
            C.exact(report[key][rel], sha(raw[C.FRESH+'/'+rel]))
    C.exact(raw[C.FRESH+'/read-only-authorization.json'], raw[C.READ_APPROVAL])
    C.validate_approval(auth, prepared, current)
    claim = read('run.lock')
    C.schema(claim, {'scope','owner','syntheticOnly','approvalSha256','startedAt'})
    C.hex_value(claim['owner'], 32)
    for key, expected in dict(scope=C.READONLY, syntheticOnly=False, approvalSha256=sha(raw[C.READ_APPROVAL])).items():
        C.exact(claim[key], expected)
    started = frozen.V.stamp(claim['startedAt'], current)
    need(datetime.fromisoformat(auth['approvedAt']) <= started < datetime.fromisoformat(auth['expiresAt']), 'READ_CLAIM_TIME')
    C.exact(read('account-driver.lock'), dict(scope=C.READONLY, owner=claim['owner'],
        approvalSha256=claim['approvalSha256'], syntheticOnly=False))
    first, tmdb, last, account = [read(p) for p in EVIDENCE]
    local_keys = {'catalog','checks','columns','engines','mappings','mysqlSchema','observedAt','openAiCalls',
        'serviceDatabaseWrites','status','testAccounts'}
    for data in (first, last):
        C.schema(data, local_keys)
        # Replay the frozen pure public projection parser, never a DB adapter.
        for row in data['columns']:
            C.schema(row, {'kind','table','column','type','length','nullable'})
            need(row['length'] is None or type(row['length']) is int and row['length'] >= 0, 'COLUMN_TYPE')
        rows = [*data['catalog'], *data['columns'], *data['mappings'],
            *(dict(kind='engine',table=k,engine=v) for k,v in data['engines'].items())]
        rebuilt = frozen.D.preflight.parse_local('\n'.join(json.dumps(row) for row in rows))
        C.exact(frozen.D.preflight.facts(data), frozen.D.preflight.facts(rebuilt))
        C.exact(data['checks'], rebuilt['checks'])
        need(all(v == 'READY' for v in frozen.D.preflight.local_checks(data).values()), 'LOCAL_FACTS')
        C.exact(data['openAiCalls'], 0); C.exact(data['serviceDatabaseWrites'], 0)
        need(not any(r['media']=='TV' and r['title']=='대도시의 사랑법' and r['releaseDate'].startswith('2024-')
            for r in data['catalog']), 'CATALOG_TV')
        frozen.V.stamp(data['observedAt'], current)
    C.exact(frozen.D.preflight.facts(first), frozen.D.preflight.facts(last))
    C.schema(tmdb, {'status','identities','tmdbGets','finishedAt'})
    C.exact(tmdb['status'], 'V9_PUBLIC_IDENTITIES_OBSERVED'); C.exact(tmdb['tmdbGets'], 4)
    C.exact([(r['media'],r['tmdbId']) for r in tmdb['identities']], [('TV',261145),('MOVIE',1154154),('TV',236956)])
    for row in tmdb['identities']:
        C.schema(row, {'media','tmdbId','title','releaseDate','sourceUrl','fetchedAt'})
        tid = row['tmdbId']; C.exact(type(tid) is int, True)
        C.exact(row['title'], '어메이징 디지털 서커스' if tid==261145 else '대도시의 사랑법')
        C.exact(row['sourceUrl'], 'https://www.themoviedb.org/'+('tv/' if row['media']=='TV' else 'movie/')+str(tid))
        need(row['releaseDate']=='2023-10-13' if tid==261145 else row['releaseDate']=='2024-10-01' if tid==1154154
            else type(row['releaseDate']) is str and row['releaseDate'].startswith('2024-'), 'IDENTITY_DATE')
        datetime.strptime(row['releaseDate'], '%Y-%m-%d'); frozen.V.stamp(row['fetchedAt'], current)
    times = []
    for i, kind in enumerate(frozen.KINDS, 1):
        receipt = read(f'tmdb/attempt-{i}.lock')
        C.schema(receipt, {'sequence','kind','reservedAt'})
        C.exact(receipt['sequence'], i); C.exact(receipt['kind'], kind)
        times.append(frozen.V.stamp(receipt['reservedAt'], current))
    first_time, finished, last_time, account_time, report_time = [frozen.V.stamp(v,current) for v in
        (first['observedAt'],tmdb['finishedAt'],last['observedAt'],account['observedAt'],report['observedAt'])]
    need(started <= first_time <= times[0] and times==sorted(times) and times[-1] <= finished <= last_time <= account_time <= report_time, 'EVENT_ORDER')
    batches = []
    for i, name in enumerate(('local-initial','local-final'), 1):
        receipt = read(name+'/attempt.lock'); C.schema(receipt, {'batch','reservedAt'})
        C.exact(receipt['batch'], i); batches.append(frozen.V.stamp(receipt['reservedAt'], current))
    need(started <= batches[0] <= first_time and finished <= batches[1] <= last_time, 'DATABASE_ORDER')
    for i,(method,path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),
            ('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
        C.exact(read(f'account-attempt-{i}.lock'), dict(sequence=i, method=method, path=path))
    expected = dict(status='ACCOUNT_AUTH_READINESS_PASS', observedAt=account['observedAt'], accountIds=[16,17],
        loginStatuses=[200,200], authenticatedMissingRoomStatuses=[404,404], unauthenticatedStatus=401, httpRequests=5,
        openAiCalls=0, tmdbCalls=0, applicationWriteEndpointsCalled=0, jwtSignatureVerified=True)
    C.exact(account, expected)


def validate_facts(raw, current):
    # Direct frozen scope-free authority; no V8/V9 approval or record conversion.
    policy = C.frozen.CANONICAL/C.frozen.POLICY_PATH
    C.exact(frozen.sha(C.frozen.fixed(C.frozen.CANONICAL,C.frozen.POLICY_PATH)), C.POLICY_SHA)
    class View:
        synthetic = True
        def now(self): return current
        def path(self, name):
            need(name == 'policy', 'POLICY_PATH')
            return policy
    frozen._Engine.validate_facts(View(), C.decode(raw[C.FRESH+'/operator-facts.json']))


def reserve_fixture(root, record):
    """Durable primitive restricted to marked fixtures. Partial directories stay consumed."""
    reader = FixtureReader(root, '0'*64)
    C.exact(C.decode(reader._read(MARKER)), PURPOSE)
    C.schema(record, {'schemaVersion','state','syntheticOnly','owner','launchId','approvalSha256','evidenceSha256'})
    C.exact(record['schemaVersion'], 1); C.exact(record['state'], 'CONSUMED_NO_RESUME'); C.exact(record['syntheticOnly'], True)
    for key in ('owner','launchId','approvalSha256','evidenceSha256'):
        C.hex_value(record[key], 32 if key in ('owner','launchId') else 64)
    folder = root/SLOT
    need(folder == folder.resolve(), 'CONSUMPTION_REDIRECT')
    try:
        folder.mkdir(exist_ok=False)
        need(folder == folder.resolve() and not folder.is_symlink()
            and not (getattr(folder.lstat(),'st_file_attributes',0) & 0x400), 'CONSUMPTION_REDIRECT')
        with (folder/'consumed.json').open('xb') as out:
            out.write(json.dumps(record,sort_keys=True,separators=(',',':')).encode())
            out.flush(); os.fsync(out.fileno())
    except BaseException:
        raise Stopped('V9_SEMANTIC_CONSUMED_OR_UNWRITABLE_NO_RESUME') from None


class Consumer:
    def __init__(self, reader, authority, *, clock=None):
        need(type(reader) is FixtureReader and reader.fixture is True and type(authority) is C.EvidenceAuthority, 'FIXTURE_ONLY')
        # Enforce new sources in addition to the original V9 index coverage.
        required = {str(root/rel) for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in SOURCES}
        need(required <= set(authority.index['files']), 'INDEX_COVERAGE')
        self.reader, self.authority = reader, authority
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.state = 'NEW'; self.mutex = threading.Lock(); self.record = None

    def _validate(self, hello):
        phase = 'CAPTURE'
        try:
            raw = self.reader.capture(); current = self.clock()
            prepared = C.decode(raw[C.PREPARED]); C.validate_prepared(prepared)
            C.exact(sha(raw[C.PREPARED]), self.reader.prepared_sha256)
            phase = 'APPROVAL'
            C.validate_approval(C.decode(raw[C.READ_APPROVAL]), prepared, current)
            C.validate_approval(C.decode(raw[C.PAID_APPROVAL]), prepared, current, paid=True)
            phase = 'READINESS'; validate_readiness(raw, prepared, current)
            phase = 'FACTS'; validate_facts(raw, current)
            phase = 'BINDING_PROOF'
            binding = C.PublicReader(self.reader.root,self.reader.prepared_sha256,fixture=True).inspect_binding(hello,self.authority,current=current)
            phase = 'REREAD'; C.exact(self.reader.capture(), raw)
            phase = 'APPROVAL'
            current = self.clock()
            C.validate_approval(C.decode(raw[C.READ_APPROVAL]), prepared, current)
            C.validate_approval(C.decode(raw[C.PAID_APPROVAL]), prepared, current, paid=True)
            phase = 'READINESS'; validate_readiness(raw, prepared, current)
            phase = 'FACTS'; validate_facts(raw, current)
            return raw, binding
        except BaseException:
            raise Stopped('V9_SEMANTIC_'+phase) from None

    def consume(self, hello):
        with self.mutex:
            need(self.state == 'NEW', 'INSTANCE_CONSUMED')
            self.state = 'STOPPED'
            raw, binding = self._validate(deepcopy(hello))
            evidence = frozen.digest({p:sha(b) for p,b in raw.items()})
            record = dict(schemaVersion=1,state='CONSUMED_NO_RESUME',syntheticOnly=True,owner=uuid.uuid4().hex,
                launchId=binding['claim']['launchId'],approvalSha256=binding['claim']['approvalSha256'],evidenceSha256=evidence)
            try:
                reserve_fixture(self.reader.root,record)
            except BaseException:
                raise Stopped('V9_SEMANTIC_CONSUMPTION_NO_RESUME') from None
            self.record, self.raw, self.hello = record, raw, deepcopy(hello)
            self.state = 'CONSUMED'

    def handoff(self):
        with self.mutex:
            need(self.state == 'CONSUMED', 'INSTANCE_CONSUMED')
            self.state = 'STOPPED'
            try:
                rel = SLOT+'/consumed.json'
                need(self.reader._path(rel).stat().st_size <= 4096, 'CONSUMPTION_BOUND')
                C.exact(C.decode(self.reader._read(rel)), self.record)
                raw,binding = self._validate(self.hello)
                C.exact(raw, self.raw)
                C.exact(C.decode(self.reader._read(rel)), self.record)
                self.state = 'REVIEWED'
                return dict(status='V9_SEMANTIC_SYNTHETIC_REVIEW_ONLY',syntheticOnly=True,operationallyApproved=False,
                    liveReady=False,actualCalls=0,realClaims=0,bindingReview=binding)
            except BaseException:
                raise Stopped('V9_SEMANTIC_HANDOFF') from None


def main():
    print('{"status":"V9_SEMANTIC_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
