"""Independent V9 preparation bytes, disabled by default. No record writer.

The caller supplies bounded public parent JSON and an independently pinned
EvidenceAuthority. The original authority still decides authenticity. Returned
bytes are review material, never approval, readiness, a claim or a live Grant.
"""
from copy import deepcopy
import json

import external_research_usage_v9_contract as C

WORK = 'target/external-research-usage-v9-preparation-code-20261206'
SOURCES = ('scripts/external_research_usage_v9_preparation.py',
           'scripts/test_external_research_usage_v9_preparation.py',
           'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PREPARATION_2026-12-06.md')
PARENTS = frozenset(('parentRegistries', 'parentTerminals'))


class Rejected(ValueError):
    pass


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'),
                      ensure_ascii=True, allow_nan=False).encode('ascii')


def generate(parents_raw, authority, *, enabled=False):
    """Return immutable canonical JSON bytes; no destination or persistence API.

    Full proof is performed on every call, without caching, deadline overrides,
    repairs or copying an older preparation. Enablement authorizes this local
    calculation only; all operational flags remain false.
    """
    if enabled is not True:
        raise Rejected('V9_PREPARATION_DISABLED')
    phase = 'INPUT'
    try:
        C.need(type(parents_raw) is bytes, 'BYTES_REQUIRED')
        parents = C.decode(parents_raw)
        C.schema(parents, PARENTS)
        phase = 'AUTHORITY'
        C.need(type(authority) is C.EvidenceAuthority, 'AUTHORITY_REQUIRED')
        # Detach caller-owned mutable index before deriving any fields.
        local = C.EvidenceAuthority(authority.index, authority.digest)
        required = {str(root/rel) for root in (C.frozen.CANONICAL, C.frozen.ECLIPSE)
                    for rel in SOURCES}
        C.need(required <= set(local.index['files']), 'INDEX_COVERAGE')
        contract = 'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md'
        contract_sha = local.index['files'][str(C.frozen.CANONICAL/contract)]
        C.exact(contract_sha, local.index['files'][str(C.frozen.ECLIPSE/contract)])
        prepared = dict(schemaVersion=1, scope=C.SCOPE, status='PREPARED_NOT_APPROVED',
            liveReady=False, paidExecutionApproved=False,
            executionArtifacts=local.artifacts(), contractSha256=contract_sha,
            parentEvidenceSha256=C.PARENT_SHA, billingPolicySha256=C.POLICY_SHA,
            limits=deepcopy(C.frozen.V.LIMITS), registry=C.REGISTRY,
            paidDirectory=C.PAID, readinessDirectory=C.FRESH, **parents)
        phase = 'INPUT'
        C.validate_prepared(prepared)
        expected = encode(prepared)
        phase = 'PROOF'
        local.verify(prepared)  # Frozen preparation/186 parents + fresh index.
        phase = 'RESULT'
        C.validate_prepared(prepared)
        C.need(encode(prepared) == expected, 'RESULT_CHANGED')
        C.need(encode(C.decode(expected)) == expected, 'ROUND_TRIP')
        return expected
    except Exception:
        raise Rejected('V9_PREPARATION_'+phase) from None


def main():
    # Deliberately ignore flags; no command-line activation or file loading.
    print('{"status":"V9_PREPARATION_DISABLED","liveReady":false,"actualCalls":0,"realClaims":0}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
