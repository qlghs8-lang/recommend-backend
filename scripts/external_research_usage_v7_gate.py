"""V7 separate successor validators. No activation or private lookup."""
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
import re,json
import external_research_usage_v6_gate as prior
V=prior.V
ROOT=Path(__file__).resolve().parents[1]
CANONICAL,ECLIPSE=prior.CANONICAL,prior.ECLIPSE
SCOPE='EXTERNAL_RESEARCH_USAGE_V7'
READONLY=SCOPE+'_READONLY_V1'
REGISTRY='target/external-integration-paid-registry-v5'
PAID='target/external-research-usage-v7-approved-v1'
FRESH='target/external-research-usage-v7-readonly-v1'
POLICY_PATH='target/external-research-usage-v7-policy-20261203/historical-billing-policy.json'
PARENT_MAP='target/external-research-usage-v7-work-20261203/parent-actual-142.json'
PARENT_MAP_SHA='c4f1e89070b0c51c719b36abf9c044908c91ed7965d10c64ad3f773be404489a'
READ_KEYS=prior.READ_KEYS
PAID_KEYS=frozenset('explicitSuccessorOfConsumedV1V2V3V4' if k=='explicitSuccessorOfConsumedV1V2V3' else k for k in prior.PAID_KEYS)
POLICY_KEYS=frozenset(k.replace('retainedV5','retainedV6') for k in prior.POLICY_KEYS)
PREPARED_KEYS=prior.PREPARED_KEYS
CHECKS=prior.CHECKS
ORDER=prior.ORDER
require,sha,digest,read,read_map,fixed=prior.require,prior.sha,prior.digest,prior.read,prior.read_map,prior.fixed


def _schema(value, keys):
    require(type(value) is dict and set(value) == keys and type(value['schemaVersion']) is int
            and value['schemaVersion'] == 1, 'V7_EXACT_SCHEMA')


def _sha(value):
    require(type(value) is str and re.fullmatch('[a-f0-9]{64}', value) is not None, 'V7_SHA_REQUIRED')


def _exact(value, expected):
    require(type(value) is type(expected), 'V7_EXACT_TYPE')
    if type(expected) is dict:
        require(set(value) == set(expected), 'V7_EXACT_KEYS')
        for k in expected: _exact(value[k], expected[k])
    elif type(expected) is list:
        require(len(value) == len(expected), 'V7_EXACT_LIST')
        for a, b in zip(value, expected): _exact(a, b)
    else: require(value == expected, 'V7_EXACT_VALUE')


def validity(value, current):
    require(type(current) is datetime and current.tzinfo is not None, 'V7_CURRENT_TIMEZONE')
    try:
        require(type(value['approvedAt']) is str and type(value['expiresAt']) is str, 'V7_TIME_TYPE')
        start, end = (datetime.fromisoformat(value[k]) for k in ('approvedAt', 'expiresAt'))
        require(start.tzinfo is not None and end.tzinfo is not None
                and start <= current < end and 0 < (end - start).total_seconds() <= 1800, 'V7_APPROVAL_EXPIRED')
    except (ValueError, TypeError): raise V.P.PreparationError('V7_APPROVAL_TIME') from None


def validate_document(value, expected, *, paid=False, current=None):
    """Pure validation against a caller's public context; passing never activates anything."""
    _schema(value, PAID_KEYS if paid else READ_KEYS)
    _exact(value['scope'], SCOPE if paid else READONLY)
    require(value['explicitPaidExecution' if paid else 'explicitReadOnly'] is True, 'V7_EXPLICIT_APPROVAL_REQUIRED')
    validity(value, current or datetime.now(timezone.utc))
    common = ('sourceManifestSha256', 'executionArtifacts', 'contractSha256', 'parentEvidenceSha256', 'billingPolicySha256')
    require(type(value['executionArtifacts']) is dict and set(value['executionArtifacts']) == {'working', 'eclipse'}, 'V7_BOTH_ARTIFACTS')
    for h in value['executionArtifacts'].values(): _sha(h)
    require(value['sourceManifestSha256'] == value['executionArtifacts']['working'], 'V7_WORKING_MANIFEST')
    for k in common:
        _exact(value[k], expected[k])
        if k != 'executionArtifacts': _sha(value[k])
    if not paid:
        for k, n in (('maxTmdbGets', 4), ('maxDatabaseBatches', 2), ('maxAccountHttpRequests', 5)): _exact(value[k], n)
        return
    require(value['explicitSuccessorOfConsumedV1V2V3V4'] is True, 'V7_THREE_CONSUMED_PARENTS')
    for k in ('parentRegistries', 'parentTerminals', 'readinessSha256', 'operatorFactsSha256'):
        _exact(value[k], expected[k])
    for k in ('readinessSha256', 'operatorFactsSha256'): _sha(value[k])
    for k in ('parentRegistries', 'parentTerminals'):
        require(set(value[k]) == {'v1', 'v2', 'v3', 'v4'}, 'V7_EXACT_PARENT_SET')
    _exact(value['accountIds'], [16, 17]); _exact(value['limits'], V.LIMITS)
    _exact(value['readinessDirectory'], FRESH)
    _exact(value['checks'], {k: 'READY' for k in CHECKS})
    for k, n in (('overallLimitUsd', '5.00'), ('confirmedSpendUsd', '0.95'),
                 ('unresolvedReservationsUsd', '0.89'), ('newCapUsd', '1.50'),
                 ('budgetBasis', 'USER_SELECTED_HISTORICAL_WITH_UNRESOLVED')): _exact(value[k], n)
    require(Decimal(value['confirmedSpendUsd']) + Decimal(value['unresolvedReservationsUsd'])
            + Decimal(value['newCapUsd']) <= Decimal(value['overallLimitUsd']), 'V7_BUDGET')


def parent_evidence():
    path=fixed(CANONICAL,PARENT_MAP)
    require(sha(path)==PARENT_MAP_SHA,'V7_PARENT_INDEX_CHANGED')
    value=read_map(path)
    require(set(value)=={'files','parentRegistries','parentTerminals'} and len(value['files'])==142,'V7_PARENT_142')
    old=prior.parent_evidence()
    for key in ('parentRegistries','parentTerminals'):
        require(set(value[key])=={'v1','v2','v3','v4'},'V7_FOUR_PARENTS')
        for k,v in old[key].items():_exact(value[key][k],v)
    dirs={}
    for name,h in value['files'].items():
        path=Path(name);require(path.is_relative_to(CANONICAL/'target'),'V7_PARENT_ROOT')
        require(sha(fixed(CANONICAL,path.relative_to(CANONICAL).as_posix()))==h,'V7_PARENT_DRIFT')
        if len(path.relative_to(CANONICAL/'target').parts)>1:
            dirs.setdefault(path.relative_to(CANONICAL/'target').parts[0],set()).add(path)
    require(len(dirs)==13,'V7_PARENT_13_FOLDERS')
    for name,members in dirs.items():require({p for p in (CANONICAL/'target'/name).rglob('*') if p.is_file()}==members,'V7_PARENT_EXACT_SET')
    registry=read(CANONICAL/prior.REGISTRY/'successor.lock');folder=CANONICAL/prior.PAID
    binding,owner=read(folder/'activation-binding.json'),read(folder/'run.lock')
    require(registry['scope']==prior.SCOPE and registry['state']=='CONSUMED_NO_RESUME'
        and registry['launchId']==binding['launchId'] and registry['approvalSha256']==binding['approvalSha256']
        and binding['owner']==owner['owner'] and owner['syntheticOnly'] is False,'V7_V6_PARENT_BINDING')
    head='0'*64;rows=[]
    for n,line in enumerate((folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()):
        row=json.loads(line);require(row['sequence']==n and row['previousSha256']==head,'V7_PARENT_CHAIN');head=digest(row);rows.append(row)
    last=rows[-1];require(last['stage']=='REMOTE_OUTCOME_UNKNOWN' and last['reservedUsd']=='0.02','V7_V6_PARENT_TERMINAL')
    _exact(value['parentRegistries']['v4'],dict(launchId=registry['launchId'],approvalSha256=registry['approvalSha256'],sha256=sha(CANONICAL/prior.REGISTRY/'successor.lock')))
    _exact(value['parentTerminals']['v4'],dict(stage=last['stage'],scenario=last['scenario'],reservedUsd='0.02',journalSha256=sha(folder/'journal.jsonl')))
    return value


def policy(parent):
    oldpath=fixed(CANONICAL,prior.POLICY_PATH);old=read(oldpath)
    require(old['retainedUnresolvedReservationsUsd']=='0.87' and old['currentSpendVerified'] is False,'V7_HISTORICAL_POLICY')
    result=dict(schemaVersion=1,policy=V.POLICY,historicalPolicySha256=sha(oldpath),lastConfirmedSpendUsd='0.95',
        lastConfirmationReceivedAt=old['lastConfirmationReceivedAt'],priorUnresolvedReservationsUsd='0.87',
        retainedV6ReservationUsd='0.02',retainedV6EvidenceSha256=parent['parentTerminals']['v4']['journalSha256'],
        retainedUnresolvedReservationsUsd='0.89',currentSpendVerified=False,additionalExternalUsage='UNVERIFIED',
        allPendingIncluded='UNVERIFIED',newPaidExecutionApproved=False)
    _schema(result,POLICY_KEYS);return result


def known_runs(root,claimed=False):
    allowed={'external-integration-paid-registry-v1','external-integration-paid-registry-v2',
        'external-integration-paid-registry-v3','external-integration-paid-registry-v4','external-integration-authorized-v1',
        'external-research-recheck-v3-approved-v1','external-research-diagnostic-v4-approved-v1',
        'external-research-followup-v5-approved-v1','external-research-usage-v6-approved-v1'}
    if claimed:allowed|={Path(REGISTRY).name,Path(PAID).name}
    for pattern in ('external-integration-paid-registry-*','external-research-*-approved-*','external-integration-authorized-*'):
        require(all(p.name in allowed for p in (root/'target').glob(pattern)),'V7_UNREVIEWED_SUCCESSOR')


_new_or_equal=prior._new_or_equal
