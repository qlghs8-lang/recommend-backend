"""Opt-in classifier diagnostics. Frozen v2 decisions stay authoritative; no paid entry point."""
import json
import external_integration_v2_bridge as legacy

_MISSING=object()
_ENUMS={
    'output.type':{'message','reasoning'},
    'content.type':{'output_text','refusal'},
    'operation.route':{'DETAIL','RATIONALE','CLARIFY','RECOMMEND','UNSUPPORTED','DENIED'},
    'operation.media':{'ANY','MOVIE','TV'},
}


def _type(value):
    if value is _MISSING:return 'MISSING'
    if value is None:return 'NULL'
    return {bool:'BOOL',int:'INTEGER',float:'NUMBER',str:'STRING',list:'ARRAY',dict:'OBJECT'}.get(type(value),'OTHER')


def _report(reason,field='none',value=_MISSING,expected='NONE',decision='REJECTED'):
    enums=_ENUMS.get(field)
    observed=('KNOWN_'+value.upper() if type(value) is str and enums and value in enums
              else 'OTHER' if enums else 'NOT_APPLICABLE')
    return dict(diagnosticVersion=1,decision=decision,reason=reason,field=field,
                observedType=_type(value),observedEnum=observed,expectedRelation=expected)


class _Mismatch(Exception):
    def __init__(self,report):self.report=report


def _expect(ok,reason,field,value,expected):
    if not ok:raise _Mismatch(_report(reason,field,value,expected))


def _first_rejection(response,scenario):
    """Explain the first frozen predicate using only fixed field names/enums, never raw values."""
    _expect(isinstance(response,dict),'ENVELOPE_TYPE','response',response,'OBJECT')
    output=response.get('output',_MISSING)
    _expect(isinstance(output,list),'OUTPUT_TYPE','output',output,'ARRAY')
    fragments=[];size=0
    for item in output:
        _expect(isinstance(item,dict),'OUTPUT_ITEM_TYPE','output.item',item,'OBJECT')
        kind=item.get('type',_MISSING)
        _expect(kind in ('message','reasoning'),'OUTPUT_ITEM_KIND','output.type',kind,'MESSAGE_OR_REASONING')
        if kind!='message':continue
        content=item.get('content',_MISSING)
        _expect(isinstance(content,list),'CONTENT_TYPE','content',content,'ARRAY')
        for part in content:
            _expect(isinstance(part,dict),'CONTENT_PART_TYPE','content.item',part,'OBJECT')
            kind=part.get('type',_MISSING)
            _expect(kind=='output_text','CONTENT_PART_KIND','content.type',kind,'OUTPUT_TEXT')
            value=part.get('text',_MISSING)
            _expect(isinstance(value,str),'TEXT_TYPE','content.text',value,'STRING')
            size+=len(value)
            if size<=32000:fragments.append(value)
    # The frozen guard checks every output/part shape before its accumulated text limit.
    _expect(size<=32000,'TEXT_LIMIT','content.text','', 'WITHIN_FROZEN_LIMIT')
    try:root=legacy.decode(''.join(fragments))
    except legacy.P.PreparationError:
        raise _Mismatch(_report('DUPLICATE_JSON_FIELD','json','', 'UNIQUE_FIELDS')) from None
    except (ValueError,TypeError,RecursionError):
        raise _Mismatch(_report('JSON_DECODE','json','', 'VALID_JSON')) from None
    _expect(isinstance(root,dict),'ROOT_TYPE','root',root,'OBJECT')
    _expect(set(root)=={'composition','constraints'},'ROOT_FIELDS','root',root,'EXACT_FIELDS')
    constraints=root['constraints']
    _expect(constraints==[],'CONSTRAINTS_NOT_EMPTY','constraints',constraints,'EMPTY_ARRAY')
    c=root['composition']
    _expect(isinstance(c,dict),'COMPOSITION_TYPE','composition',c,'OBJECT')
    _expect(set(c)=={'requests','comparison','splitAfter'},'COMPOSITION_FIELDS','composition',c,'EXACT_FIELDS')
    _expect(c['comparison'] is False,'COMPARISON','composition.comparison',c['comparison'],'FALSE')
    _expect(c['splitAfter'] is None,'SPLIT_AFTER','composition.splitAfter',c['splitAfter'],'NULL')
    requests=c['requests']
    _expect(isinstance(requests,list),'REQUESTS_TYPE','composition.requests',requests,'ARRAY')
    _expect(len(requests)==1,'REQUEST_COUNT','composition.requests',requests,'SINGLE_OPERATION')
    op=requests[0]
    _expect(isinstance(op,dict),'OPERATION_TYPE','operation',op,'OBJECT')
    sid=scenario['id']
    if sid=='C1' and op==dict(route='CLARIFY',reason=None,source=None):return _report('LEGACY_REJECTION_UNEXPLAINED')
    fields={'route','media','title','contentId','releaseYear','referenceTurn','referencePosition'}
    _expect(set(op)==fields,'OPERATION_FIELDS','operation',op,'EXACT_DETAIL_FIELDS')
    _expect(op['route']=='DETAIL','ROUTE','operation.route',op['route'],'DETAIL')
    _expect(op['contentId'] is None,'CONTENT_ID','operation.contentId',op['contentId'],'NULL')
    if sid in {'A1','B1','D1'}:
        for name in ('referenceTurn','referencePosition'):
            _expect(op[name] is None,'TITLE_REFERENCE_LOCATOR','operation.'+name,op[name],'NULL')
        if sid=='A1':
            _expect(op['media'] in ('TV','ANY'),'TITLE_MEDIA','operation.media',op['media'],'TV_OR_ANY')
            _expect(op['releaseYear'] is None,'TITLE_YEAR','operation.releaseYear',op['releaseYear'],'NULL')
            _expect(isinstance(op['title'],str) and op['title'].lower() in
                    {'amazing digital circus','the amazing digital circus','어메이징 디지털 서커스'},
                    'TITLE_IDENTITY','operation.title',op['title'],'FIXED_PUBLIC_TITLE')
        else:
            _expect(op['title']=='대도시의 사랑법','TITLE_IDENTITY','operation.title',op['title'],'FIXED_PUBLIC_TITLE')
            _expect(op['releaseYear']==2024,'TITLE_YEAR','operation.releaseYear',op['releaseYear'],'FIXED_PUBLIC_YEAR')
            _expect(op['media']==('MOVIE' if sid=='B1' else 'ANY'),'TITLE_MEDIA','operation.media',op['media'],'SCENARIO_MEDIA')
    else:
        _expect(op['media']=='ANY','FOLLOWUP_MEDIA','operation.media',op['media'],'ANY')
        _expect(op['title'] is None,'FOLLOWUP_TITLE','operation.title',op['title'],'NULL')
        _expect(op['releaseYear'] is None,'FOLLOWUP_YEAR','operation.releaseYear',op['releaseYear'],'NULL')
        _expect(type(op['referenceTurn']) is int and op['referenceTurn']==1,
                'REFERENCE_TURN','operation.referenceTurn',op['referenceTurn'],'TURN_ONE_INTEGER')
        expected=1 if sid=='A2' else 2 if sid=='C1' else 0
        _expect(type(op['referencePosition']) is int and op['referencePosition']==expected,
                'REFERENCE_POSITION','operation.referencePosition',op['referencePosition'],'SCENARIO_POSITION_INTEGER')
    return _report('LEGACY_REJECTION_UNEXPLAINED')


def diagnose(response,scenario):
    """Bounded JSON-safe projection. Its explanation never changes the legacy accept/reject decision."""
    try:legacy.classifier(response,scenario)
    except Exception:
        try:return _first_rejection(response,scenario)
        except _Mismatch as mismatch:return mismatch.report
        except Exception:return _report('PROJECTION_UNAVAILABLE')
    return _report('PASS',decision='ACCEPTED')


class _ObservedTransport:
    def __init__(self,transport,scenario,box):self.transport=transport;self.scenario=scenario;self.box=box
    def request(self,kind,path,body,timeout):
        result=self.transport.request(kind,path,body,timeout)
        # Per-invocation box only. Late workers cannot emit events or update a later call's box.
        if kind=='SDK' and 'tools' not in legacy.decode(body):
            self.box['diagnostic']=diagnose(legacy.decode(result),self.scenario)
        return result


class DiagnosticSession(legacy.Session):
    """Opt-in sibling session; no monkeypatch and no modification of the frozen bridge or paid run."""
    def sdk(self,raw):
        with self.mutex:
            transport=self.transport;box={}
            self._classifier_diagnostic=box
            self.transport=_ObservedTransport(transport,self.lease.current,box)
            try:return super().sdk(raw)
            finally:self.transport=transport;self._classifier_diagnostic=None

    def stop(self,code):
        if code=='CLASSIFICATION_MISMATCH':
            box=getattr(self,'_classifier_diagnostic',None) or {}
            report=box.get('diagnostic',_report('PROJECTION_UNAVAILABLE'))
            # Called by the frozen classifier rejection on the session thread AFTER RECEIVED.
            # No journal writes occur from the network observer or on late timeout completion.
            self.lease.event('CLASSIFIER_CONTRACT_DIAGNOSTIC',report)
        return super().stop(code)


if __name__=='__main__':
    print(json.dumps(dict(status='DISABLED_NO_REQUESTS_NO_PAID_ENTRY',openAiCalls=0,newReservations=0)))
