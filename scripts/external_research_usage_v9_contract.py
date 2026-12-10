"""Independent successor public-record inspection. No activation/claim/secret loader.

A matching binding is review evidence, never a Grant or permission to execute.
The CLI is permanently disabled; operational record creation is not implemented.
"""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import stat
import threading

import external_research_usage_v8_gate as frozen

SCOPE = 'EXTERNAL_RESEARCH_USAGE_V9'
READONLY = SCOPE + '_READONLY_V1'
REGISTRY = 'target/external-integration-paid-registry-v7'
PAID = 'target/external-research-usage-v9-approved-v1'
FRESH = 'target/external-research-usage-v9-readonly-v1'
PREPARED = 'target/external-research-usage-v9-preparation/prepared-v1.json'
READ_APPROVAL = 'target/external-research-usage-v9-readonly-approval-v1.json'
PAID_APPROVAL = 'target/external-research-usage-v9-paid-approval-v1.json'
OFFLINE = 'target/external-research-usage-v9-contract-offline'
PARENT_SHA = '46469968aeb8ba97817d7602facb936560881f5412f540723b6139d1d3280398'
POLICY_SHA = '10cd0305e713fbc7efdf193cef8fc8a91b0c02f972b4b1b8734d2c9949cc058e'
SUCCESSOR = 'explicitSuccessorOfConsumedV1V2V3V4V6AndV7V8ReadOnly'
READ_KEYS = frozen.READ_KEYS
PAID_KEYS = (frozen.PAID_KEYS - {'explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly'}) | {SUCCESSOR}
PREPARED_KEYS = frozenset(('schemaVersion scope status liveReady paidExecutionApproved executionArtifacts '
    'contractSha256 parentEvidenceSha256 billingPolicySha256 limits registry paidDirectory readinessDirectory '
    'parentRegistries parentTerminals').split())
CLAIM_KEYS = frozenset(('scope state canonicalRunPath launchId approvalSha256 syntheticOnly '
    'sourceManifestSha256 executionArtifacts contractSha256 parentEvidenceSha256 parentRegistries '
    'parentTerminals billingPolicySha256 readinessSha256 operatorFactsSha256').split())
RUN_KEYS = frozenset(('scope state owner syntheticOnly').split())
HELLO_KEYS = frozenset(('scope mode accountIds syntheticOnly launchId approvalSha256 owner').split())
PATHS = frozenset((PREPARED, READ_APPROVAL, PAID_APPROVAL, REGISTRY+'/successor.lock',
    PAID+'/run.lock', FRESH+'/readiness.json', FRESH+'/operator-facts.json'))
MAX_BYTES, MAX_NODES, MAX_DEPTH = 150000, 4096, 16


class Rejected(ValueError):
    pass


def need(value, code):
    if not value:
        raise Rejected('V9_'+code)


def exact(value, expected):
    # Frozen exact-type authority remains unchanged (bool is not int).
    try:
        frozen._exact(value, expected)
    except Exception:
        raise Rejected('V9_EXACT') from None


def hex_value(value, length=64):
    need(type(value) is str and re.fullmatch('[a-f0-9]{'+str(length)+'}', value) is not None, 'HEX')


def schema(value, keys):
    need(type(value) is dict and set(value) == keys, 'SCHEMA')


def validate_prepared(value):
    schema(value, PREPARED_KEYS)
    for key, expected in dict(schemaVersion=1, scope=SCOPE, status='PREPARED_NOT_APPROVED',
            liveReady=False, paidExecutionApproved=False, registry=REGISTRY, paidDirectory=PAID,
            readinessDirectory=FRESH, parentEvidenceSha256=PARENT_SHA, billingPolicySha256=POLICY_SHA,
            limits=frozen.V.LIMITS).items():
        exact(value[key], expected)
    schema(value['executionArtifacts'], {'working', 'eclipse'})
    for h in value['executionArtifacts'].values():
        hex_value(h)
    hex_value(value['contractSha256'])
    # Parent identities are pinned by the preparation SHA supplied out of band,
    # then checked against the immutable canonical parent by EvidenceAuthority.
    for key in ('parentRegistries', 'parentTerminals'):
        schema(value[key], {'v1', 'v2', 'v3', 'v4', 'v6'})
    for row in value['parentRegistries'].values():
        schema(row, {'launchId', 'approvalSha256', 'sha256'})
        for key, h in row.items():
            hex_value(h, 32 if key == 'launchId' else 64)
    for row in value['parentTerminals'].values():
        schema(row, {'stage', 'scenario', 'reservedUsd', 'journalSha256'})
        hex_value(row['journalSha256'])
        need(row['stage'] in ('REMOTE_OUTCOME_UNKNOWN', 'STOPPED_REVIEW_REQUIRED', 'DRIVER_STOPPED_REVIEW_REQUIRED')
            and row['scenario'] in (None, *frozen.ORDER) and type(row['reservedUsd']) is str
            and row['reservedUsd'] in ('0', '0.02', '0.27', '0.29'), 'PARENT_TERMINAL')


def validate_approval(value, prepared, current, *, paid=False):
    validate_prepared(prepared)
    schema(value, PAID_KEYS if paid else READ_KEYS)
    exact(value['schemaVersion'], 1)
    exact(value['scope'], SCOPE if paid else READONLY)
    exact(value['explicitPaidExecution' if paid else 'explicitReadOnly'], True)
    try:
        frozen.validity(value, current)
    except Exception:
        raise Rejected('V9_APPROVAL_TIME') from None
    for key in ('executionArtifacts', 'contractSha256', 'parentEvidenceSha256', 'billingPolicySha256'):
        exact(value[key], prepared[key])
    exact(value['sourceManifestSha256'], prepared['executionArtifacts']['working'])
    if not paid:
        for key, n in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)):
            exact(value[key], n)
        return
    exact(value[SUCCESSOR], True)
    for key in ('parentRegistries', 'parentTerminals', 'limits'):
        exact(value[key], prepared[key])
    for key in ('readinessSha256', 'operatorFactsSha256'):
        hex_value(value[key])
    for key, expected in dict(accountIds=[16, 17], readinessDirectory=FRESH,
            checks={k: 'READY' for k in frozen.CHECKS}, overallLimitUsd='5.00', confirmedSpendUsd='0.95',
            unresolvedReservationsUsd='0.89', newCapUsd='1.50',
            budgetBasis='USER_SELECTED_HISTORICAL_WITH_UNRESOLVED').items():
        exact(value[key], expected)


def verify_binding(claim, run, hello):
    """Same ordered projected checks as the prior Java boundary, independent V9 paths."""
    schema(claim, CLAIM_KEYS); schema(run, RUN_KEYS); schema(hello, HELLO_KEYS)
    exact(claim['state'], 'CONSUMED_NO_RESUME'); exact(claim['canonicalRunPath'], PAID)
    exact(run['state'], 'CLAIMED_NO_REQUESTS'); exact(hello['mode'], 'APPROVED')
    for record in (claim, run, hello):
        exact(record['syntheticOnly'], False)
    exact(hello['accountIds'], [16, 17])
    for record, keys in ((claim, ('launchId', 'approvalSha256')), (run, ('owner',)),
                         (hello, ('launchId', 'approvalSha256', 'owner'))):
        for key in keys:
            hex_value(record[key], 64 if key == 'approvalSha256' else 32)
    for record in (claim, run, hello):
        exact(record['scope'], SCOPE)
    for key in ('launchId', 'approvalSha256'):
        exact(hello[key], claim[key])
    exact(hello['owner'], run['owner'])


def decode(raw):
    """Strict, bounded JSON. No input text/key/value enters an error message."""
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, 'JSON_DUPLICATE')
            value[key] = item
        return value
    try:
        need(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, 'JSON_BOUND')
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(Rejected('V9_JSON_CONSTANT')))
        pending = [(value, 0)]; count = 0
        while pending:
            item, depth = pending.pop(); count += 1
            need(count <= MAX_NODES and depth <= MAX_DEPTH, 'JSON_BOUND')
            if type(item) is dict:
                need(all(type(k) is str and len(k) <= 128 for k in item), 'JSON_BOUND')
                pending.extend((v, depth+1) for v in item.values())
            elif type(item) is list:
                pending.extend((v, depth+1) for v in item)
            elif type(item) is str:
                need(len(item) <= 4096, 'JSON_BOUND')
        need(type(value) is dict, 'JSON_OBJECT')
        return value
    except Exception:
        raise Rejected('V9_JSON_REJECTED') from None


class PublicReader:
    """Read-only fixed allowlist. No arbitrary path/secret lookup or file creation.

    Even canonical inspection returns review evidence only. Future readiness,
    facts, durable claims and activation require a separate implementation.
    """
    def __init__(self, root, prepared_sha256, *, fixture=False):
        hex_value(prepared_sha256)
        need(type(fixture) is bool and isinstance(root, Path), 'ROOT')
        if fixture:
            need(root.parent == frozen.ROOT/OFFLINE and re.fullmatch('[a-f0-9]{32}', root.name), 'FIXTURE_ROOT')
        else:
            need(root == frozen.CANONICAL, 'CANONICAL_ONLY')
        self.root, self.prepared_sha256 = root, prepared_sha256
        self.fixture, self.stopped, self.used = fixture, False, False
        self.mutex = threading.Lock()

    def _path(self, rel):
        need(rel in PATHS, 'PATH_ALLOWLIST')
        path = self.root/rel
        need(self.root.is_absolute() and self.root == self.root.resolve() and path == path.resolve(), 'REDIRECT')
        for part in (path, *path.parents):
            info = part.lstat()
            need(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400), 'REDIRECT')
        return path

    def _read(self, rel):
        def identity(info):
            # Reading may update atime; identity/content-change fields must remain stable.
            # Windows path-stat and handle-fstat report ctime differently; do not
            # use that field as file identity. Byte hashes + rereads bind content.
            return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns)
        path = self._path(rel)
        before = path.stat()
        need(stat.S_ISREG(before.st_mode) and before.st_size <= MAX_BYTES, 'FILE_BOUND')
        with path.open('rb') as source:
            import os
            opened = os.fstat(source.fileno())
            need(identity(opened) == identity(before), 'FILE_CHANGED')
            raw = source.read(MAX_BYTES+1)
            after = os.fstat(source.fileno())
        self._path(rel)
        final = path.stat()
        need(identity(before) == identity(after) == identity(final) and len(raw) == before.st_size, 'FILE_CHANGED')
        return raw

    def inspect_binding(self, hello, authority, *, current=None):
        with self.mutex:
            need(not self.stopped and not self.used, 'INSPECTION_CONSUMED')
            phase = 'PREPARED'
            try:
                need(type(authority) is EvidenceAuthority, 'AUTHORITY_REQUIRED')
                need(self.fixture or current is None, 'REAL_CLOCK_OVERRIDE_FORBIDDEN')
                current = datetime.now(timezone.utc) if current is None else current
                selected = (PREPARED, READ_APPROVAL, PAID_APPROVAL, REGISTRY+'/successor.lock', PAID+'/run.lock',
                            FRESH+'/readiness.json', FRESH+'/operator-facts.json')
                raw = {rel: self._read(rel) for rel in selected}
                need(hashlib.sha256(raw[PREPARED]).hexdigest() == self.prepared_sha256, 'PREPARED_HASH')
                prepared = decode(raw[PREPARED]); validate_prepared(prepared)
                phase = 'APPROVAL'
                validate_approval(decode(raw[READ_APPROVAL]), prepared, current)
                paid = decode(raw[PAID_APPROVAL]); validate_approval(paid, prepared, current, paid=True)
                for rel, key in ((FRESH+'/readiness.json', 'readinessSha256'), (FRESH+'/operator-facts.json', 'operatorFactsSha256')):
                    need(hashlib.sha256(raw[rel]).hexdigest() == paid[key], 'EVIDENCE_HASH')
                phase = 'BINDING'
                claim, run = decode(raw[REGISTRY+'/successor.lock']), decode(raw[PAID+'/run.lock'])
                hello = deepcopy(hello); verify_binding(claim, run, hello)
                exact(claim['approvalSha256'], hashlib.sha256(raw[PAID_APPROVAL]).hexdigest())
                for key in CLAIM_KEYS - {'scope', 'state', 'canonicalRunPath', 'launchId', 'approvalSha256', 'syntheticOnly'}:
                    exact(claim[key], paid[key])
                phase = 'PROOF'; authority.verify(prepared)
                phase = 'REREAD'
                need(all(self._read(rel) == raw[rel] for rel in selected), 'RECORD_CHANGED')
                phase = 'APPROVAL'
                # Recheck wall-clock validity after fresh proof; deterministic time only in fixtures.
                now = current if self.fixture else datetime.now(timezone.utc)
                validate_approval(paid, prepared, now, paid=True)
                validate_approval(decode(raw[READ_APPROVAL]), prepared, now)
                self.used = True
                return dict(status='V9_BINDING_REVIEW_ONLY', syntheticOnly=self.fixture,
                    operationallyApproved=False, liveReady=False, actualCalls=0,
                    registry=REGISTRY+'/successor.lock', runPath=PAID+'/run.lock',
                    claim=claim, run=run, hello=hello)
            except BaseException:
                self.stopped = True
                raise Rejected('V9_INSPECTION_'+phase) from None


class EvidenceAuthority:
    """Fresh frozen preparation + canonical 186 parents + separately pinned new index.

    Construction is not an approval. No preparation writer or claim API exists.
    """
    def __init__(self, index, expected_digest):
        import external_fresh_artifact_proof as proof
        self.index, self.digest = deepcopy(index), expected_digest
        hex_value(expected_digest)
        need(proof.digest(self.index) == expected_digest, 'INDEX_IDENTITY')
        sources = ('scripts/external_research_usage_v9_contract.py', 'scripts/test_external_research_usage_v9_contract.py',
            'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9Binding.java',
            'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9BindingTest.java',
            'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md')
        required = {str(root/rel) for root in (frozen.CANONICAL, frozen.ECLIPSE) for rel in sources}
        need(type(index) is dict and required <= set(index['files']), 'INDEX_COVERAGE')
        groups = {(row['directory'], row['pattern']) for row in index['groups']}
        need(all((str(root/'target/external-research-usage-v9-contract-20261205/classes'), '*.class') in groups
            for root in (frozen.CANONICAL, frozen.ECLIPSE)), 'INDEX_BYTECODE')

    def artifacts(self):
        import external_fresh_artifact_proof as proof
        return {name: proof.digest(dict(files={p: h for p, h in self.index['files'].items()
                    if Path(p).is_relative_to(root) or Path(p).is_relative_to(proof.JARS)},
                groups=[row for row in self.index['groups'] if Path(row['directory']).is_relative_to(root)]))
            for name, root in (('working', frozen.CANONICAL), ('eclipse', frozen.ECLIPSE))}

    def verify(self, prepared):
        import external_registry_gated_offline as old
        import external_fresh_artifact_proof as proof
        # Reuse read-only authorities, never old prepare/build_index or consumed gate.
        old.ReferenceProof.preparation(self)
        old.ReferenceProof.parent(self)
        parent = frozen.parent_evidence()
        registries, terminals = deepcopy(parent['parentRegistries']), deepcopy(parent['parentTerminals'])
        registry_path = frozen.CANONICAL/'target/external-integration-paid-registry-v6/successor.lock'
        registry = frozen.read(registry_path)
        registries['v6'] = dict(launchId=registry['launchId'], approvalSha256=registry['approvalSha256'], sha256=frozen.sha(registry_path))
        terminals['v6'] = dict(stage='DRIVER_STOPPED_REVIEW_REQUIRED', scenario=None, reservedUsd='0',
            journalSha256=frozen.sha(frozen.CANONICAL/'target/external-research-usage-v8-approved-v1/journal.jsonl'))
        exact(prepared['parentRegistries'], registries); exact(prepared['parentTerminals'], terminals)
        proof.verify(self.index, expected_digest=self.digest)
        exact(prepared['executionArtifacts'], self.artifacts())
        for root in (frozen.CANONICAL, frozen.ECLIPSE):
            exact(prepared['contractSha256'], self.index['files'][str(root/'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md')])


def binding_wire(snapshot):
    """Bounded fixed public projection for the independent Java verifier. No rewriting."""
    need(type(snapshot) is dict and snapshot.get('status') == 'V9_BINDING_REVIEW_ONLY'
        and snapshot.get('operationallyApproved') is False, 'WIRE_REVIEW_ONLY')
    claim, run, hello = (snapshot[key] for key in ('claim', 'run', 'hello'))
    verify_binding(claim, run, hello)
    exact(snapshot['registry'], REGISTRY+'/successor.lock'); exact(snapshot['runPath'], PAID+'/run.lock')
    fields = [snapshot['registry'], snapshot['runPath'], claim['scope'], claim['state'], claim['canonicalRunPath'],
        claim['launchId'], claim['approvalSha256'], run['scope'], run['state'], run['owner'],
        hello['scope'], hello['mode'], hello['launchId'], hello['approvalSha256'], hello['owner'],
        *('true' if row['syntheticOnly'] else 'false' for row in (claim, run, hello)),
        ','.join(str(n) for n in hello['accountIds'])]
    need(all(type(v) is str and '|' not in v and '\n' not in v and '\r' not in v for v in fields), 'WIRE')
    return 'V9_BINDING|'+ '|'.join(fields)


def main():
    print('{"status":"V9_PREPARATION_DISABLED","operationallyApproved":false,"actualCalls":0}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
