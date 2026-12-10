"""Offline, non-executable pilot draft. No API clients, secrets or authorization."""
from decimal import Decimal
from pathlib import Path
import re
import sys
import uuid
import prepare_chat_quality_review as Q
import chat_quality_evidence_contract as E

ROOT = Path(__file__).resolve().parents[1]
WORK = 'target/chat-quality-pilot-plan-20261211'
SPEC = 'docs/evaluation/chat-quality-pilot-plan-v1.json'
PROTOCOL = 'CHAT_QUALITY_PILOT_DRAFT_V1'
ADDITIONAL_SOURCES = (
    'scripts/chat_quality_pilot_plan.py', 'scripts/test_chat_quality_pilot_plan.py', SPEC,
    'docs/AI_CHAT_QUALITY_PILOT_PLAN_2026-12-11.md',
    'scripts/chat_quality_evidence_contract.py', 'scripts/test_chat_quality_evidence_contract.py',
    'docs/AI_CHAT_QUALITY_CONTRACT_2026-12-11.md', 'pom.xml',
    *('src/main/java/com/example/recommend/chat/' + name for name in (
        'config/AiConfig.java', 'config/AiProperties.java', 'client/TurnBudget.java',
        'client/AiMessage.java', 'client/ChatIntent.java', 'client/ChatPlan.java',
        'client/Clarification.java', 'client/RecommendationPersona.java', 'client/CatalogCandidate.java',
        'domain/RecommendationProvenance.java', 'service/CatalogToolService.java', 'service/CatalogDetails.java')),
)
STOP_CODES = ('INPUT_COUNT_ERROR', 'INPUT_LIMIT', 'RESERVATION_LIMIT', 'DEADLINE', 'MODEL_OR_TIER_DRIFT',
              'UNEXPECTED_ROUTE', 'UNEXPECTED_TOOL', 'AUTH_OR_ACCESS', 'PROVIDER_ERROR', 'INCOMPLETE_RESPONSE',
              'MISSING_OR_INVALID_USAGE', 'SCHEMA_OR_GROUNDING', 'SOURCE_OR_PAYLOAD_DRIFT', 'DUPLICATE_RUN')


def validate_spec(value):
    E.shape(value, 'protocol model serviceTier caseIds limits pricing networkPolicy adapterPolicy')
    Q.exact(value['protocol'], PROTOCOL); Q.exact(value['model'], 'gpt-6-luna')
    Q.exact(value['serviceTier'], 'default'); Q.exact(value['caseIds'], ['Q01', 'Q03', 'Q07'])
    Q.exact(value['limits'], dict(inputTokensPerGeneration=20000, outputTokensPerTurn=800,
             turnSeconds=20, countSeconds=3, runSeconds=150, betweenTurnsMillis=1000,
             concurrency=1, repeats=1, retries=0, proposedCeilingUsd='0.20'))
    Q.exact(value['pricing'], dict(checkedOn='2026-12-11', inputUsdPerMillion='0.10', outputUsdPerMillion='0.50',
             conservativeInputUsdPerMillion='0.25', bufferMultiplier='1.10', tokenCountBilling='UNVERIFIED_NO_FREE_CLAIM',
             modelSource='https://developers.openai.com/api/docs/models/gpt-6-luna',
             pricingSource='https://developers.openai.com/api/docs/pricing.md',
             countSource='https://developers.openai.com/api/docs/guides/token-counting',
             tierSource='https://developers.openai.com/api/reference/resources/responses/methods/create'))
    Q.exact(value['networkPolicy'], dict(generationEndpoint='https://api.openai.com/v1/responses',
             countEndpoint='https://api.openai.com/v1/responses/input_tokens', webSearchCalls=0, tmdbCalls=0,
             fallbackCalls=0, availabilityProbeCalls=0, billingLookupCalls=0))
    Q.exact(value['adapterPolicy'], dict(status='NOT_IMPLEMENTED', transport='TEST_ONLY_GUARD_AROUND_PRODUCT_SDK',
             tokenCounting='EXACT_FINAL_PAYLOAD_BEFORE_EACH_GENERATION', reasoningEffort='OMITTED_PRODUCT_DEFAULT',
             data='PUBLIC_SYNTHETIC_H2_ONLY', toolAllowlist=['search_catalog', 'get_content'], seedIds=[101,102,103,104],
             providerEvidence='NEW_VERSION_REQUIRED_KEEP_MOCK_CONTRACT_UNCHANGED'))
    return value


def calculate(value, fixture):
    value = validate_spec(value)
    lookup = {case['id']: case for case in Q.validate(fixture)['cases']}
    selected = [lookup[key] for key in value['caseIds']]
    Q.exact([len(case['turns']) for case in selected], [1, 1, 2])
    total_output = value['limits']['outputTokensPerTurn']
    classify = min(1024, max(16, total_output - min(256, total_output // 3)))
    stages = [dict(caseId=case['id'], turn=turn, stage='CLASSIFY', maxRequests=1, perRequestMaxOutput=classify)
              for case in selected for turn in range(1, len(case['turns'])+1)]
    stages += [dict(caseId='Q01', turn=1, stage='RECOMMEND_WITH_TOOLS', maxRequests=4, perRequestMaxOutput=total_output),
               dict(caseId='Q07', turn=2, stage='JUSTIFY', maxRequests=1, perRequestMaxOutput=total_output)]
    requests = sum(stage['maxRequests'] for stage in stages)
    turns = sum(len(case['turns']) for case in selected)
    reserved_output = sum(stage['maxRequests'] * stage['perRequestMaxOutput'] for stage in stages)
    input_total = requests * value['limits']['inputTokensPerGeneration']
    price = value['pricing']; million = Decimal(1000000)
    nominal = (input_total * Decimal(price['inputUsdPerMillion']) + reserved_output * Decimal(price['outputUsdPerMillion'])) / million
    padded = ((input_total * Decimal(price['conservativeInputUsdPerMillion']) + reserved_output * Decimal(price['outputUsdPerMillion'])) / million
              * Decimal(price['bufferMultiplier']))
    E.need(padded < Decimal(value['limits']['proposedCeilingUsd']))
    return dict(selectedCases=len(selected), selectedTurns=turns,
                unselectedCases=len(lookup)-len(selected), unselectedTurns=sum(len(c['turns']) for c in fixture['cases'])-turns,
                stages=stages, maxGenerationRequests=requests, maxTokenCountRequests=requests,
                maxOpenAiHttpRequests=requests*2, maxLocalReadToolExecutions=3,
                classificationAllowance=classify, maxSummedValidTurnOutput=turns*total_output,
                reservedRequestOutput=reserved_output, maxCountedGenerationInput=input_total,
                nominalGenerationEnvelopeUsd=str(nominal), paddedGenerationEnvelopeUsd=str(padded),
                proposedCeilingUsd=value['limits']['proposedCeilingUsd'],
                allInBillingCeilingVerified=False, tokenCountBilling=price['tokenCountBilling'])


def build(spec_raw, fixture, plan, manifest_sha256, pins):
    spec = validate_spec(Q.decode(spec_raw)); budget = calculate(spec, fixture)
    E.hex_value(manifest_sha256)
    E.need(set(pins) == set(ADDITIONAL_SOURCES))
    for pin in pins.values(): E.hex_value(pin)
    Q.exact(pins[SPEC], Q.sha(spec_raw))
    case_rows = [dict(caseId=case['id'], turns=case['turns'], context=case['context'], reviewFocus=case['reviewFocus'])
                 for key in spec['caseIds'] for case in fixture['cases'] if case['id']==key]
    draft = dict(protocol=PROTOCOL, status='DRAFT_NOT_EXECUTABLE', spec=spec, budget=budget, cases=case_rows,
                 preparationManifestSha256=manifest_sha256, preparationInputSha256=plan['inputSha256'], additionalInputSha256=pins,
                 dispatchGates=[dict(caseId='Q01', turn=1, route='RECOMMEND', requests=1, comparison=False),
                                dict(caseId='Q03', turn=1, route='CLARIFY', reason='TV_DURATION_UNIT', requests=1, comparison=False),
                                dict(caseId='Q07', turn=1, route='DETAIL', trustedReferenceIds=[101,102], requests=1, comparison=False),
                                dict(caseId='Q07', turn=2, route='RATIONALE', requests=1, comparison=False)],
                 stopOn=list(STOP_CODES), nextUnattemptedSelectedStatus='NOT_RUN', unselectedStatus='NOT_SELECTED_BY_PLAN',
                 executionCheckout='WORKING_ONLY_AFTER_NEW_APPROVAL', approvalStatus='NOT_REQUESTED', approvalReady=False,
                 blockers=['ADAPTER_NOT_IMPLEMENTED', 'PROVIDER_EVIDENCE_SCHEMA_NOT_IMPLEMENTED',
                           'TOKEN_COUNT_BILLING_UNVERIFIED', 'ACCOUNT_ACCESS_UNVERIFIED', 'FRESH_EXECUTION_APPROVAL_REQUIRED'],
                 actualGenerationRequests=0, actualTokenCountRequests=0, newReservationUsd='0.00', actualBilling='UNKNOWN',
                 currentSpendVerified=False, serviceDatabaseAccessed=False, executionAuthority='NONE',
                 readAuthorized=False, paidExecutionApproved=False, liveReady=False,
                 modelEvaluation='NOT_RUN', semanticQuality='UNJUDGED', humanReview='PENDING')
    artifacts = {'draft-plan.json': Q.encode(draft)}
    artifacts['manifest.json'] = Q.encode(dict(protocol=PROTOCOL, status='DRAFT_NOT_EXECUTABLE',
                                              files={name: Q.sha(raw) for name,raw in artifacts.items()}))
    return artifacts


def artifacts(root, packet, manifest_sha256):
    fixture, plan = E.load_preparation(root, packet, manifest_sha256)
    pins = {rel: Q.sha(Q.read(root, rel)) for rel in ADDITIONAL_SOURCES}
    result = build(Q.read(root, SPEC), fixture, plan, manifest_sha256, pins)
    E.load_preparation(root, packet, manifest_sha256)
    Q.exact(pins, {rel: Q.sha(Q.read(root, rel)) for rel in pins})
    return result


def prepare(root, packet, manifest_sha256):
    result = artifacts(root, packet, manifest_sha256)
    out = Q.local(root, WORK + '/draft-' + uuid.uuid4().hex); out.parent.mkdir(parents=True, exist_ok=True); out.mkdir()
    for name, raw in result.items():
        with (out/name).open('xb') as stream: stream.write(raw)
    verify(root, packet, manifest_sha256, out.relative_to(root))
    return out


def verify(root, packet, manifest_sha256, output):
    out=Q.local(root, output)
    E.need(out.parent==Path(root).resolve()/WORK and re.fullmatch('draft-[a-f0-9]{32}',out.name))
    expected=artifacts(root,packet,manifest_sha256)
    E.need({p.name for p in out.iterdir()}==set(expected))
    for name,raw in expected.items(): Q.exact(Q.sha(Q.read(root,(out/name).relative_to(root))),Q.sha(raw))
    return dict(status='DRAFT_PLAN_VERIFIED_NOT_AUTHORIZED',maxGenerationRequests=9,maxTokenCountRequests=9,
                actualGenerationRequests=0,actualTokenCountRequests=0,executionAuthority='NONE',paidExecutionApproved=False)


def main(args=None):
    args=sys.argv[1:] if args is None else args
    if not args:
        print('{"status":"QUALITY_PILOT_PLAN_DISABLED","actualGenerationRequests":0}');return 0
    E.need(len(args)==3 and args[0]=='--prepare')
    out=prepare(ROOT,args[1],args[2])
    print(Q.encode(dict(verify(ROOT,args[1],args[2],out.relative_to(ROOT)),output=out.relative_to(ROOT).as_posix())).decode())
    return 0


if __name__=='__main__':
    try:raise SystemExit(main())
    except (ValueError,TypeError,KeyError,OSError,RecursionError):
        print('QUALITY_PILOT_PLAN_REJECTED',file=sys.stderr);raise SystemExit(2)
