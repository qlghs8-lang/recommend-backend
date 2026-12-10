"""Read-only compact run audit. No keys, transport, retries or gold labels."""
import argparse
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path

import semantic_boundary_live as live

c = live.c
PROTOCOL = 'SEMANTIC_BOUNDARY_RUN_ANALYSIS_V1'
PLAN_SHA = 'e71064dc226f9910abca6149aa2ae023170b11039dbfb2e76e21ea582e4ac83e'
BASE = 'target/semantic-boundary-live-analysis-20261129'
need = live.need


def same(left, right):
    # Python equality otherwise conflates JSON true/1 and false/0.
    return json.dumps(left,sort_keys=True,ensure_ascii=False,allow_nan=False)==json.dumps(
        right,sort_keys=True,ensure_ascii=False,allow_nan=False)


def load_prepared(root=live.SOURCE):
    # Historical analysis never substitutes a past clock for a new live dispatch.
    plan = c.read_json(live.pin(root,live.BASE+'/prepared-v1/plan.json',PLAN_SHA))
    policy = c.read_json(live.pin(root,live.POLICY,plan['policySha256']))
    for rel,digest in policy['inputsSha256'].items(): live.pin(root,rel,digest)
    for rel,digest in plan['priorPaidSha256'].items(): live.pin(live.SOURCE,rel,digest)
    for rel,digest in plan['runnerPins'].items(): live.pin(root,rel,digest)
    pairs,_,instruction = c.inputs(root)
    prepared = [c._prepare(e,s,instruction) for e,s in pairs]
    need(len(prepared)==len(plan['steps'])==17,'ANALYSIS_PLAN')
    for p,s in zip(prepared,plan['steps']):
        raw = c.compact(p.wire)
        need(p.batch_id == s['batchId'] and c.sha(raw)==s['wireSha256'] and len(raw)==s['wireBytes'] and
             p.context['fingerprint']==s['fingerprint'] and s['inputTokenProxy']==len(raw)+16384 and
             Decimal(s['reservedUsd'])==live.amount(s['inputTokenProxy'],s['outputAllowance']), 'ANALYSIS_WIRE')
    return plan,prepared


def usage_check(usage, step):
    need(type(usage) is dict and set(usage)=={'input','cached','output','reasoning'} and
         all(type(v) is int and v>=0 for v in usage.values()) and
         usage['cached']<=usage['input']<=step['inputTokenProxy'] and
         usage['reasoning']<=usage['output']<=step['outputAllowance'], 'ANALYSIS_USAGE')


def audit(plan, prepared, journal_raw, result_raw, responses, expected_domain='LIVE'):
    """Replay local record consistency, not an authenticated billing/HTTP proof."""
    need(c.sha(c.encoded(plan))==PLAN_SHA and expected_domain in ('LIVE','TEST_SYNTHETIC'), 'ANALYSIS_PLAN')
    need(type(journal_raw) is bytes and 0<len(journal_raw)<=524288 and journal_raw.endswith(b'\n'), 'JOURNAL_TRUNCATED')
    need(type(result_raw) is bytes and len(result_raw)<=4_000_000,'ANALYSIS_REPORT_SIZE')
    entries = [c.read_json(line) for line in journal_raw.splitlines()]
    need(len(entries)>=3,'JOURNAL_INCOMPLETE')
    previous='0'*64
    for seq,row in enumerate(entries):
        need(type(row) is dict and set(row)=={'sequence','previous','type','data','sha256'} and
             type(row['sequence']) is int and row['sequence']==seq and row['previous']==previous, 'JOURNAL_CHAIN')
        unsigned={k:v for k,v in row.items() if k!='sha256'}
        need(row['sha256']==c.sha(c.compact(unsigned)),'JOURNAL_CHAIN')
        previous=row['sha256']
    need(entries[0]['type']=='HEADER' and same(entries[0]['data'],{'domain':expected_domain,'plan':plan}) and
         entries[1]['type']=='START' and same(entries[1]['data'],{'planSha256':c.sha(c.compact(plan))}), 'JOURNAL_HEADER')
    pending=None; reserved=Decimal(0); attempts=0; rows=[]; checked_pairs=[]; seen_response=set(); status=None
    decisions=Counter(); group_decisions=Counter(); applicability=Counter(); facet_states=Counter()
    for index,entry in enumerate(entries[2:],2):
        kind,data=entry['type'],entry['data']
        need(status is None,'JOURNAL_AFTER_END')
        if kind=='RESERVE':
            need(pending is None and attempts<17 and all(r['status']=='DECLARATIONS_CHECKED_NOT_ENTAILED' for r in rows), 'JOURNAL_RESERVE_ORDER')
            step=plan['steps'][attempts]
            need(same(data,step),'JOURNAL_RESERVE_BINDING')
            pending=step; reserved+=Decimal(step['reservedUsd']); attempts+=1
            need(reserved<=Decimal(plan['sessionCeilingUsd']) and live.PRIOR+reserved<=live.APPROVED,'JOURNAL_BUDGET')
        elif kind=='RESULT':
            need(pending is not None and type(data) is dict and
                 set(data)=={'batchId','status','usage','responseSha256','checked'} and data['batchId']==pending['batchId'], 'JOURNAL_RESULT_ORDER')
            usage_check(data['usage'],pending)
            p=prepared[attempts-1]; raw=responses.get(p.batch_id)
            outcome=data['status']
            need(outcome in ('DECLARATIONS_CHECKED_NOT_ENTAILED','DECLARATION_OR_SNAPSHOT_INVALID','INCOMPLETE_OR_ERROR','REFUSAL'),'JOURNAL_RESULT_STATUS')
            if outcome in ('DECLARATIONS_CHECKED_NOT_ENTAILED','DECLARATION_OR_SNAPSHOT_INVALID'):
                need(type(raw) is bytes and len(raw)<=65536 and c.sha(raw)==data['responseSha256'],'ANALYSIS_RESPONSE_HASH')
                seen_response.add(p.batch_id)
                try: checked=c.check_response(p,raw,c.prior.snapshots(p))
                except Exception:
                    checked=None
                if outcome=='DECLARATION_OR_SNAPSHOT_INVALID':
                    need(checked is None and data['checked'] is None,'ANALYSIS_INVALID_MISMATCH')
                else:
                    need(checked is not None and same(data['checked'],checked),'ANALYSIS_CHECK_MISMATCH')
                    for row in c.read_json(raw)['judgments']:
                        assessment=row['assessment']; decisions[assessment['decision']]+=1
                        unresolved=[]
                        for group in assessment['groups']:
                            group_decisions[group['decision']]+=1
                            for name,facet in group['facets'].items():
                                applicability[name+':'+facet['applicability']]+=1
                                facet_states[name+':'+facet['status']]+=1
                                if facet['applicability']=='UNCERTAIN' or (facet['applicability']=='REQUIRED' and facet['status']=='UNKNOWN'):
                                    unresolved.append({'group':group['index'],'facet':name,'applicability':facet['applicability'],'status':facet['status']})
                        checked_pairs.append({'batchId':p.batch_id,'contentId':row['id'],'declaredDecision':assessment['decision'],
                            'scope':assessment['scope'],'interpretation':assessment['interpretation'],
                            'residualMeaning':assessment['residualMeaning'],'unresolvedDeclaredFacets':unresolved,
                            'meaningCertified':False})
            else:
                need(raw is None and data['responseSha256'] is None and data['checked'] is None,'ANALYSIS_UNEXPECTED_RESPONSE')
            rows.append(data); pending=None
        elif kind=='END':
            need(index==len(entries)-1 and type(data) is dict and set(data)=={'status'} and type(data['status']) is str,'JOURNAL_END')
            status=data['status']
            if status=='COMPLETE_DECLARATIONS_NOT_ENTAILED':
                need(attempts==17 and pending is None and len(rows)==17 and
                     all(r['status']=='DECLARATIONS_CHECKED_NOT_ENTAILED' for r in rows),'JOURNAL_FALSE_COMPLETE')
            else:
                need(status.startswith('STOPPED_'),'JOURNAL_END_STATUS')
                if rows and rows[-1]['status']!='DECLARATIONS_CHECKED_NOT_ENTAILED':
                    need(status=='STOPPED_'+rows[-1]['status'],'JOURNAL_STOP_STATUS')
        else:
            raise live.Stop('JOURNAL_TRANSITION')
    need(status is not None and set(responses)==seen_response,'JOURNAL_INCOMPLETE_OR_EXTRA_RESPONSES')
    known=len(rows)
    expected={'protocol':live.PROTOCOL,'domain':expected_domain,'status':status,'attempts':attempts,'results':rows,
              'unattemptedBatches':17-attempts,'usageKnown':known,'usageUnknown':attempts-known,
              'sessionReservedUsd':str(reserved),'cumulativeReservedUsd':str(live.PRIOR+reserved),
              'actualBilledUsd':'UNKNOWN','semanticQuality':'UNJUDGED','independentHumans':0,
              'wholeRequestVerified':False,'applicationEligible':False,'meaningCertified':False}
    need(same(c.read_json(result_raw),expected),'ANALYSIS_REPORT_MISMATCH')
    tokens={name:sum(r['usage'][name] for r in rows) for name in ('input','cached','output','reasoning')}
    return {'protocol':PROTOCOL,'domain':expected_domain,'state':'RUN_RECORDS_RECHECKED_NOT_ENTAILED',
            'recordedRunStatus':status,'planSha256':PLAN_SHA,'journalSha256':c.sha(journal_raw),'resultSha256':c.sha(result_raw),
            'recordedTransportAttempts':attempts,'recordedUsageKnown':known,'recordedUsageUnknown':attempts-known,
            'unattemptedBatches':17-attempts,'checkedBatches':len([r for r in rows if r['status']=='DECLARATIONS_CHECKED_NOT_ENTAILED']),
            'checkedCandidateDeclarations':len(checked_pairs),'uncheckedCandidateDeclarations':61-len(checked_pairs),
            'recordedTokens':tokens,'reasoningAlreadyIncludedInOutput':True,
            'sessionReservedUsd':str(reserved),'cumulativeReservedUsd':str(live.PRIOR+reserved),'actualBilledUsd':'UNKNOWN',
            'declaredDecisions':dict(sorted(decisions.items())),'declaredGroupDecisions':dict(sorted(group_decisions.items())),
            'declaredFacetApplicability':dict(sorted(applicability.items())),'declaredFacetStates':dict(sorted(facet_states.items())),
            'candidateDeclarations':checked_pairs,'semanticQuality':'UNJUDGED','accuracy':None,'independentHumans':0,
            'providerHttpIndependentlyObserved':False,'historicalPaidOrAnnotationBodiesParsed':False,
            'wholeRequestVerified':False,'applicationEligible':False,'meaningCertified':False}


def capture(plan, directory):
    directory=Path(directory)
    files={}
    names={'journal.jsonl':('journal.jsonl',524288),'result.json':('report/result.json',4_000_000)}
    for step in plan['steps']:
        batch=step['batchId']; path=directory/batch/'response.json'
        if path.exists(): names['response-'+batch+'.json']=(batch+'/response.json',65536)
    for name,(rel,limit) in names.items():
        path=live.clean_path(directory,rel)
        need(path.is_file() and path.stat().st_size<=limit,'RUN_FILES_INCOMPLETE')
        files[name]=path.read_bytes()
    return files


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--analyze',action='store_true')
    args=parser.parse_args(argv)
    if not args.analyze:
        print(json.dumps({'protocol':PROTOCOL,'status':'ANALYSIS_NOT_REQUESTED','inputsParsed':False,'providerCalls':0}))
        return 0
    directory=live.SOURCE/live.BASE/'paid'
    if not directory.exists():
        print(json.dumps({'protocol':PROTOCOL,'status':'LIVE_NOT_STARTED','providerCalls':0,'newReservationsUsd':'0'}))
        return 0
    try:
        plan,prepared=load_prepared()
        files=capture(plan,directory)
        manifest={name:c.sha(raw) for name,raw in files.items()}
        dest=live.SOURCE/BASE/('run-'+c.sha(c.encoded(manifest)))
        live.immutable(dest/'raw',files)  # Preserve originals before parsing model records.
        result=audit(plan,prepared,files['journal.jsonl'],files['result.json'],{
            step['batchId']:files['response-'+step['batchId']+'.json'] for step in plan['steps']
            if 'response-'+step['batchId']+'.json' in files})
        need(capture(plan,directory)==files,'RUN_CHANGED_DURING_ANALYSIS')
        live.immutable(dest/'analysis',{'manifest.json':c.encoded(manifest),'analysis.json':c.encoded(result)})
        print(json.dumps({'protocol':PROTOCOL,'status':result['state'],'recordedRunStatus':result['recordedRunStatus'],
                          'checkedDeclarations':result['checkedCandidateDeclarations'],'output':str(dest),'providerCallsByAnalyzer':0}))
        return 0
    except Exception as error:
        print(json.dumps({'protocol':PROTOCOL,'status':error.code if isinstance(error,live.Stop) else 'ANALYSIS_BLOCKED',
                          'preserveOriginals':True,'providerCallsByAnalyzer':0}))
        return 2


if __name__=='__main__': raise SystemExit(main())
