"""V8 separate successor validators. No activation or private lookup."""
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
import re,json
import external_research_usage_v6_gate as prior
import external_research_usage_v7_gate as frozen_v7
V=prior.V
ROOT=Path(__file__).resolve().parents[1]
CANONICAL,ECLIPSE=prior.CANONICAL,prior.ECLIPSE
SCOPE='EXTERNAL_RESEARCH_USAGE_V8'
READONLY=SCOPE+'_READONLY_V1'
REGISTRY='target/external-integration-paid-registry-v6'
PAID='target/external-research-usage-v8-approved-v1'
FRESH='target/external-research-usage-v8-readonly-v1'
POLICY_PATH=frozen_v7.POLICY_PATH
PARENT_MAP='target/external-research-usage-v8-work-20261204/parent-actual-156.json'
PARENT_MAP_SHA='abc441c0376cda8fefb212f0b6d918581817b02e2c0c8b47ff12770838491e76'
READ_KEYS=prior.READ_KEYS
PAID_KEYS=frozenset('explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly' if k=='explicitSuccessorOfConsumedV1V2V3' else k for k in prior.PAID_KEYS)
POLICY_KEYS=frozenset(k.replace('retainedV5','retainedV6') for k in prior.POLICY_KEYS)
PREPARED_KEYS=prior.PREPARED_KEYS
CHECKS=prior.CHECKS
ORDER=prior.ORDER
require,sha,digest,read,read_map,fixed=prior.require,prior.sha,prior.digest,prior.read,prior.read_map,prior.fixed


def _schema(value, keys):
    require(type(value) is dict and set(value) == keys and type(value['schemaVersion']) is int
            and value['schemaVersion'] == 1, 'V8_EXACT_SCHEMA')


def _sha(value):
    require(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None, 'V8_SHA_REQUIRED')


def _exact(value, expected):
    require(type(value) is type(expected), 'V8_EXACT_TYPE')
    if type(expected) is dict:
        require(set(value) == set(expected), 'V8_EXACT_KEYS')
        for k in expected: _exact(value[k], expected[k])
    elif type(expected) is list:
        require(len(value) == len(expected), 'V8_EXACT_LIST')
        for a, b in zip(value, expected): _exact(a, b)
    else: require(value == expected, 'V8_EXACT_VALUE')


def validity(value, current):
    require(type(current) is datetime and current.tzinfo is not None, 'V8_CURRENT_TIMEZONE')
    try:
        require(type(value['approvedAt']) is str and type(value['expiresAt']) is str, 'V8_TIME_TYPE')
        start, end = (datetime.fromisoformat(value[k]) for k in ('approvedAt', 'expiresAt'))
        require(start.tzinfo is not None and end.tzinfo is not None
                and start <= current < end and 0 < (end - start).total_seconds() <= 1800, 'V8_APPROVAL_EXPIRED')
    except (ValueError, TypeError): raise V.P.PreparationError('V8_APPROVAL_TIME') from None


def validate_document(value, expected, *, paid=False, current=None):
    """Pure validation against a caller's public context; passing never activates anything."""
    _schema(value, PAID_KEYS if paid else READ_KEYS)
    _exact(value['scope'], SCOPE if paid else READONLY)
    require(value['explicitPaidExecution' if paid else 'explicitReadOnly'] is True, 'V8_EXPLICIT_APPROVAL_REQUIRED')
    validity(value, current or datetime.now(timezone.utc))
    common = ('sourceManifestSha256', 'executionArtifacts', 'contractSha256', 'parentEvidenceSha256', 'billingPolicySha256')
    require(type(value['executionArtifacts']) is dict and set(value['executionArtifacts']) == {'working', 'eclipse'}, 'V8_BOTH_ARTIFACTS')
    for h in value['executionArtifacts'].values(): _sha(h)
    require(value['sourceManifestSha256'] == value['executionArtifacts']['working'], 'V8_WORKING_MANIFEST')
    for k in common:
        _exact(value[k], expected[k])
        if k != 'executionArtifacts': _sha(value[k])
    if not paid:
        for k, n in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)): _exact(value[k], n)
        return
    require(value['explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly'] is True, 'V8_THREE_CONSUMED_PARENTS')
    for k in ('parentRegistries', 'parentTerminals', 'readinessSha256', 'operatorFactsSha256'):
        _exact(value[k], expected[k])
    for k in ('readinessSha256', 'operatorFactsSha256'): _sha(value[k])
    for k in ('parentRegistries', 'parentTerminals'):
        require(set(value[k]) == {'v1', 'v2', 'v3', 'v4'}, 'V8_EXACT_PARENT_SET')
    _exact(value['accountIds'], [16, 17]); _exact(value['limits'], V.LIMITS)
    _exact(value['readinessDirectory'], FRESH)
    _exact(value['checks'], {k: 'READY' for k in CHECKS})
    for k, n in (('overallLimitUsd', '5.00'), ('confirmedSpendUsd', '0.95'),
                 ('unresolvedReservationsUsd', '0.89'), ('newCapUsd', '1.50'),
                 ('budgetBasis', 'USER_SELECTED_HISTORICAL_WITH_UNRESOLVED')): _exact(value[k], n)
    require(Decimal(value['confirmedSpendUsd']) + Decimal(value['unresolvedReservationsUsd'])
            + Decimal(value['newCapUsd']) <= Decimal(value['overallLimitUsd']), 'V8_BUDGET')


def parent_evidence():
    path=fixed(CANONICAL,PARENT_MAP)
    require(sha(path)==PARENT_MAP_SHA,'V8_PARENT_INDEX_CHANGED')
    value=read_map(path);old=frozen_v7.parent_evidence()
    require(set(value)=={'files','parentRegistries','parentTerminals'} and len(value['files'])==156,'V8_PARENT_156')
    for key in ('parentRegistries','parentTerminals'):_exact(value[key],old[key])
    for name,h in old['files'].items():require(value['files'].get(name)==h,'V8_OLD_PARENT_CHANGED')
    folder=fixed(CANONICAL,frozen_v7.FRESH)
    extra={p for p in folder.rglob('*') if p.is_file()}
    approval=fixed(CANONICAL,'target/external-research-usage-v7-readonly-approval-v1.json')
    extra.add(approval)
    require(len(extra)==14 and set(value['files'])==set(old['files'])|{str(p) for p in extra},'V8_READ_PARENT_EXACT')
    for name,h in value['files'].items():
        candidate=Path(name)
        require(candidate.is_relative_to(CANONICAL/'target'),'V8_PARENT_ROOT')
        require(sha(fixed(CANONICAL,candidate.relative_to(CANONICAL).as_posix()))==h,'V8_PARENT_DRIFT')
    _exact(read(folder/'stopped.json'),dict(status='STOPPED_NO_RETRY',syntheticOnly=False,actualBilling='UNKNOWN',openAiCalls=0))
    lock=read(folder/'run.lock');doc=read(approval)
    require(lock['scope']==frozen_v7.READONLY and lock['syntheticOnly'] is False
        and lock['approvalSha256']==sha(approval)==sha(folder/'read-only-authorization.json')
        and doc['scope']==frozen_v7.READONLY and doc['explicitReadOnly'] is True,'V8_READ_PARENT_BINDING')
    require((folder/'account-check.log').read_text(encoding='utf-8').strip()=='{"status":"V7_DRIVER_DISABLED"}'
        and not (folder/'account-report.json').exists() and not (folder/'readiness.json').exists()
        and not list(folder.glob('account-attempt-*.lock')),'V8_READ_PARENT_TERMINAL')
    for rel in (frozen_v7.REGISTRY,frozen_v7.PAID,'target/external-research-usage-v7-paid-approval-v1.json'):
        require(not fixed(CANONICAL,rel).exists(),'V8_PREVIOUS_PAID_MUST_REMAIN_ABSENT')
    return value


def policy(parent):
    # The failed V7 read reserved no paid amount; preserve the immutable U0.89 policy.
    return frozen_v7.policy(parent)


def known_runs(root,claimed=False):
    allowed={'external-integration-paid-registry-v1','external-integration-paid-registry-v2',
        'external-integration-paid-registry-v3','external-integration-paid-registry-v4','external-integration-authorized-v1',
        'external-research-recheck-v3-approved-v1','external-research-diagnostic-v4-approved-v1',
        'external-research-followup-v5-approved-v1','external-research-usage-v6-approved-v1'}
    if claimed:allowed|={Path(REGISTRY).name,Path(PAID).name}
    for pattern in ('external-integration-paid-registry-*','external-research-*-approved-*','external-integration-authorized-*'):
        require(all(p.name in allowed for p in (root/'target').glob(pattern)),'V8_UNREVIEWED_SUCCESSOR')


_new_or_equal=prior._new_or_equal
