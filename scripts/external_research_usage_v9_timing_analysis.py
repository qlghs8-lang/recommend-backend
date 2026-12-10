"""Default-disabled, read-only analysis of pinned synthetic timing bytes."""
import hashlib
import json
import os
from pathlib import Path
import re
import stat

ROOT=Path('C:/Users/jaehyeon/recommend-backend')
ECLIPSE=Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
WORK='target/external-research-usage-v9-timing-analysis-20261205'
BASE='target/external-research-usage-v9-timing-offline'
MANIFEST='target/external-research-usage-v9-timing-20261205/synthetic-evidence-hashes.json'
MANIFEST_SHA='22546aa088adf093b9c24e0a18d1f9660b206584fa0e85c45573cb87c33105fd'
PHASES=('GATE','BINDING','LIFECYCLE','SEMANTIC','AUTHORITY','PREPARATION',
        'PARENT','ARTIFACT_PROOF','ALLOWANCE','RESERVE','DISPATCH')
STATES=('OBSERVED','CLOCK_UNOBSERVABLE','EVENT_LIMIT','DEPTH_LIMIT','STACK_UNOBSERVABLE',
        'OBSERVER_ERROR','PROFILE_UNAVAILABLE','PROFILE_CHANGED')
KEYS=frozenset(('schemaVersion','scope','sdkOrdinal','outcome','observation','totalMs','stages',
                'syntheticOnly','actualCalls','operationallyApproved','liveReady'))
ROW_KEYS=frozenset(('phase','exits','inclusiveMs','selfMs'))
MAX_BYTES,MAX_RECORDS,MAX_MS=8192,16,900000
PINS={root/BASE/folder/'01.json':digest for root,folder,digest in (
    (ROOT,'18b97d0e10f94920a3f386d1a625afa1','f03a1402ae1a4492583112e404b6ac7aaeda27d380f5344196e13d5eefa33dbd'),
    (ROOT,'59d067253c0d4c0d863f0408a70e9d97','7a13a6e3b2c4930cf6a1e142c0462cfd08b76255f1c04d6f82eafa8f6f8b3208'),
    (ROOT,'876f70a310ab49febb56bbc76cbef063','e07f6c0fd3224bbfbda1761cdac18a73e4c6f7db3e1611ac42b3a51ae24713ec'),
    (ECLIPSE,'28c11b0d730e408996cd82d062e44be4','97d26676ac9c065c3c04b671b5502c9b2e4fcdb3259efbc5555a6c5e9fccfa52'),
    (ECLIPSE,'4e83d85aa30f42ed82851a2750cc65ce','ba3e01ae967b22b702b7c02a7155ceeb5a83f85dff0ff0b07a062fd7ef1b8bc6'),
    (ECLIPSE,'edf779d744dc42b6b611d71a031ad882','83cb7fbb4b4d7b0425fe421411de67a19fca7c4363f48552206ffbf238636522'))}
CODES=frozenset(('INPUT_BOUND JSON_DUPLICATE JSON_NONFINITE STRUCTURE_BOUND JSON_INVALID RECORD_SHAPE '
    'RECORD_IDENTITY ORDINAL OUTCOME OBSERVATION STAGE_SHAPE STAGE_ORDER UNOBSERVABLE_NUMBERS TOTAL_RANGE '
    'STAGE_RANGE STAGE_RELATION EXIT_RELATION EVENT_BOUND SELF_TOTAL_RELATION NESTING_RELATION NESTING_SUM_RELATION '
    'COMPARISON_BOUND READ_REDIRECT READ_PATH READ_BOUND READ_CHANGED DIRECTORY_BOUND DIRECTORY_SET '
    'CHECKOUT MANIFEST_HASH MANIFEST_SHAPE MANIFEST_SET RECORD_HASH MANIFEST_CHANGED RECORD_VALIDATION').split())


class Rejected(ValueError):pass


def need(ok,code):
    if not ok:raise Rejected(code)


def _code(error):
    return error.args[0] if len(error.args)==1 and type(error.args[0]) is str and error.args[0] in CODES else 'ANALYSIS_UNAVAILABLE'


def _base(status,code):
    return dict(status=status,code=code,syntheticOnly=True,actualCalls=0,realClaims=0,
                newReservationUsd='0.00',operationallyApproved=False,liveReady=False,
                exceptionOrigin='UNOBSERVED',turnBudgetVerdict='NOT_PROVEN',coldStability='UNVERIFIED')


def _pairs(pairs):
    row={}
    for key,value in pairs:
        need(key not in row,'JSON_DUPLICATE');row[key]=value
    return row


def _decode(raw,cap=MAX_BYTES):
    need(type(raw) is bytes and 0<len(raw)<=cap,'INPUT_BOUND')
    # Bound nesting before asking the JSON parser to allocate containers.
    depth=0;quoted=False;escaped=False
    for char in raw:
        if quoted:
            if escaped:escaped=False
            elif char==92:escaped=True
            elif char==34:quoted=False
        elif char==34:quoted=True
        elif char in (91,123):
            depth+=1;need(depth<=16,'STRUCTURE_BOUND')
        elif char in (93,125):depth-=1
    try:
        value=json.loads(raw,object_pairs_hook=_pairs,
                         parse_constant=lambda _:(_ for _ in ()).throw(Rejected('JSON_NONFINITE')))
    except Rejected:raise
    except Exception:raise Rejected('JSON_INVALID') from None
    return value


def _integer(value,maximum):return type(value) is int and 0<=value<=maximum


def validate(raw):
    value=_decode(raw)
    need(type(value) is dict and set(value)==KEYS,'RECORD_SHAPE')
    for key,expected in dict(schemaVersion=1,scope='V9_SYNTHETIC_SDK_TIMING_V1',syntheticOnly=True,
                             actualCalls=0,operationallyApproved=False,liveReady=False).items():
        need(type(value[key]) is type(expected) and value[key]==expected,'RECORD_IDENTITY')
    need(_integer(value['sdkOrdinal'],16) and value['sdkOrdinal']>=1,'ORDINAL')
    need(type(value['outcome']) is str and value['outcome'] in ('RETURNED','RAISED'),'OUTCOME')
    need(type(value['observation']) is str and value['observation'] in STATES,'OBSERVATION')
    rows=value['stages'];need(type(rows) is list and len(rows)==len(PHASES),'STAGE_SHAPE')
    for name,row in zip(PHASES,rows):
        need(type(row) is dict and set(row)==ROW_KEYS,'STAGE_SHAPE')
        need(type(row['phase']) is str and row['phase']==name,'STAGE_ORDER')
    if value['observation']!='OBSERVED':
        need(value['totalMs'] is None and all(row[k] is None for row in rows
              for k in ('exits','inclusiveMs','selfMs')),'UNOBSERVABLE_NUMBERS')
        return value
    total=value['totalMs'];need(_integer(total,MAX_MS),'TOTAL_RANGE')
    for row in rows:
        need(_integer(row['exits'],64) and _integer(row['inclusiveMs'],MAX_MS)
             and _integer(row['selfMs'],MAX_MS),'STAGE_RANGE')
        need(row['selfMs']<=row['inclusiveMs']<=total,'STAGE_RELATION')
        need(row['exits']>0 or row['inclusiveMs']==row['selfMs']==0,'EXIT_RELATION')
    need(sum(row['exits'] for row in rows)<=64,'EVENT_BOUND')
    # Each ceil-rounded aggregate can contribute less than 1ms error.
    need(sum(row['selfMs'] for row in rows)<=total+len(PHASES)-1,'SELF_TOTAL_RELATION')
    by={r['phase']:r['inclusiveMs'] for r in rows}
    for child,parent in (('BINDING','GATE'),('LIFECYCLE','GATE'),('SEMANTIC','GATE'),
                         ('AUTHORITY','SEMANTIC'),('PREPARATION','AUTHORITY'),
                         ('PARENT','AUTHORITY'),('ARTIFACT_PROOF','AUTHORITY')):
        need(by[child]<=by[parent],'NESTING_RELATION')
    own={r['phase']:r['selfMs'] for r in rows}
    # Known direct children are disjoint. Do not add ARTIFACT_PROOF here:
    # it also nests inside PREPARATION, so that would count it twice.
    for parent,children in (('GATE',('BINDING','LIFECYCLE','SEMANTIC')),
                            ('SEMANTIC',('AUTHORITY',)),('AUTHORITY',('PREPARATION','PARENT'))):
        need(own[parent]+sum(by[child] for child in children)<=by[parent]+len(children),'NESTING_SUM_RELATION')
    return value


def _summary(value):
    result=_base('VALID_UNOBSERVABLE','OBSERVATION_UNAVAILABLE')
    result.update(sdkOrdinal=value['sdkOrdinal'],outcome=value['outcome'],observation=value['observation'])
    if value['observation']!='OBSERVED':return result
    rows=value['stages'];selected=sum(row['selfMs'] for row in rows);total=value['totalMs']
    ranked=sorted(rows,key=lambda row:(-row['selfMs'],PHASES.index(row['phase'])))
    positive=[r for r in ranked if r['selfMs']>0]
    result.update(status='VALID_OBSERVED',code='SELF_TIME_RANKED' if positive else 'NO_MEASURABLE_STAGE',
        totalMs=total,ranking=[dict(phase=r['phase'],selfMs=r['selfMs'],inclusiveMs=r['inclusiveMs'],exits=r['exits']) for r in ranked],
        dominantPhases=[r['phase'] for r in positive if r['selfMs']==positive[0]['selfMs']],
        outsideSelectedMsRange=[max(0,total-1-selected),max(0,total+len(PHASES)-selected)],
        inclusiveTimesAdditive=False,overheadIncluded=True)
    return result


def analyze(raw):
    try:return _summary(validate(raw))
    except Rejected as error:return _base('INVALID_RECORD',_code(error))
    except Exception:return _base('ANALYSIS_UNOBSERVABLE','ANALYSIS_UNAVAILABLE')


def compare(raw_records):
    try:
        need(type(raw_records) is list and 1<=len(raw_records)<=MAX_RECORDS,'COMPARISON_BOUND')
        values=[validate(raw) for raw in raw_records]
        groups=[]
        for outcome in ('RETURNED','RAISED'):
            observed=[v for v in values if v['outcome']==outcome and v['observation']=='OBSERVED']
            if not observed:continue
            ranges=[]
            for index,name in enumerate(PHASES):
                samples=[v['stages'][index]['selfMs'] for v in observed]
                ranges.append(dict(phase=name,minSelfMs=min(samples),maxSelfMs=max(samples)))
            ranges.sort(key=lambda row:(-row['maxSelfMs'],PHASES.index(row['phase'])))
            groups.append(dict(outcome=outcome,samples=len(observed),
                               totalMsRange=[min(v['totalMs'] for v in observed),max(v['totalMs'] for v in observed)],
                               selfTimeRanges=ranges))
        result=_base('VALID_COMPARISON','OBSERVED_OUTCOME_GROUPS_ONLY')
        result.update(records=len(values),unobservableRecords=sum(v['observation']!='OBSERVED' for v in values),
                      groups=groups,sameFailureCauseProven=False,performanceImprovementProven=False)
        return result
    except Rejected as error:return _base('INVALID_COMPARISON',_code(error))
    except Exception:return _base('ANALYSIS_UNOBSERVABLE','ANALYSIS_UNAVAILABLE')


def _components(path):
    need(path==path.resolve(),'READ_REDIRECT')
    for p in (path,*path.parents):
        info=p.lstat()
        need(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'READ_REDIRECT')


def _identity(info):return (info.st_dev,info.st_ino,info.st_mode,info.st_size,info.st_mtime_ns)


def _read(path,allowed,cap):
    need(path in allowed and path in ({ROOT/MANIFEST}|set(PINS)),'READ_PATH')
    need(type(cap) is int and 0<cap<=(100000 if path==ROOT/MANIFEST else MAX_BYTES),'READ_BOUND')
    _components(path);before=path.stat()
    need(stat.S_ISREG(before.st_mode) and 0<before.st_size<=cap,'READ_BOUND')
    with path.open('rb') as source:
        need(_identity(os.fstat(source.fileno()))==_identity(before),'READ_CHANGED')
        raw=source.read(cap+1);after=os.fstat(source.fileno())
    _components(path)
    need(_identity(before)==_identity(after)==_identity(path.stat()) and len(raw)==before.st_size,'READ_CHANGED')
    return raw


def _inventory(directory):
    _components(directory)
    with os.scandir(directory) as entries:
        names=[]
        for entry in entries:
            need(len(names)<16,'DIRECTORY_BOUND')
            info=entry.stat(follow_symlinks=False)
            need(stat.S_ISREG(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,'READ_REDIRECT')
            names.append(entry.name)
    need(names==['01.json'],'DIRECTORY_SET')


def collect(checkout):
    """Only the three pinned historical snapshots per fixed checkout; no execution."""
    try:
        need(type(checkout) is type(ROOT) and checkout in (ROOT,ECLIPSE),'CHECKOUT')
        manifest_path=ROOT/MANIFEST
        raw=_read(manifest_path,{manifest_path},100000)
        need(hashlib.sha256(raw).hexdigest()==MANIFEST_SHA,'MANIFEST_HASH')
        manifest=_decode(raw,100000)
        need(type(manifest) is dict and set(manifest)=={'files','syntheticOnly'}
             and manifest['syntheticOnly'] is True and type(manifest['files']) is dict
             and len(manifest['files'])==192,'MANIFEST_SHAPE')
        selected=[]
        for name,pin in manifest['files'].items():
            need(type(name) is str and type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin),'MANIFEST_SHAPE')
            path=Path(name)
            if not path.is_relative_to(checkout/BASE):continue
            parts=path.relative_to(checkout/BASE).parts
            need(len(parts)==2 and re.fullmatch('[a-f0-9]{32}',parts[0]) and parts[1]=='01.json','READ_PATH')
            selected.append((path,pin))
        need(len(selected)==3,'MANIFEST_SET')
        need(dict(selected)=={p:h for p,h in PINS.items() if p.is_relative_to(checkout/BASE)},'MANIFEST_SET')
        selected.sort(key=lambda row:str(row[0]));allowed={p for p,_ in selected};records=[]
        for path,pin in selected:
            _inventory(path.parent);body=_read(path,allowed,MAX_BYTES)
            need(hashlib.sha256(body).hexdigest()==pin,'RECORD_HASH')
            records.append(body);_inventory(path.parent)
        need(_read(manifest_path,{manifest_path},100000)==raw,'MANIFEST_CHANGED')
        comparison=compare(records);need(comparison['status']=='VALID_COMPARISON','RECORD_VALIDATION')
        result=_base('PINNED_HISTORY_ANALYZED','READ_ONLY_SHA_VERIFIED')
        result.update(checkout='WORKING' if checkout==ROOT else 'ECLIPSE',sha256VerifiedRecords=3,
                      records=[analyze(body) for body in records],comparison=comparison)
        return result
    except Rejected as error:return _base('COLLECTION_REJECTED',_code(error))
    except FileNotFoundError:return _base('COLLECTION_UNOBSERVABLE','FILE_MISSING')
    except Exception:return _base('COLLECTION_UNOBSERVABLE','READ_UNAVAILABLE')


def main():
    print('{"status":"V9_TIMING_ANALYSIS_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
