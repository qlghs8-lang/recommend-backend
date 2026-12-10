"""Read-only, default-disabled preflight for the pinned V9 synthetic connection.

Never an approval, preparation writer, credential lookup, claim or launcher.
Only the fixed V9 source namespace is assessed; unrelated code is not certified.
"""
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat

ROOT = Path('C:/Users/jaehyeon/recommend-backend')
ECLIPSE = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
WORK = 'target/external-research-usage-v9-preflight-20261205'
PRIOR = 'target/external-research-usage-v9-lifecycle-20261205'
INDEX_SHA = '937d5de4ed821ab71ce9d6acf7f21fe951b488fee53d52194ddf7dfc4e4242fd'
INDEX_DIGEST = '8355df0ccb4de88a901ef32f99d5495b8056145dcf677cee58c56f99b680759c'
FROZEN_INDEX = 'target/external-research-usage-v8-work-20261204/fresh-index.json'
FROZEN_SHA = '126e6f03451bcc9c1a5edf5d8b6c98721418816e57bdb06eeff1cbae4d2c756b'
TIMING_SHA = {'working':'a07696b07248e36476e649c93c43ba1d061396c54dd5ff2ffa23f45e5fac4d27',
    'eclipse':'d94fd0b55b0732f80882fcd41e13411324efb67d595b11869e580864c6d9f17a'}
JAVA_DIR = 'src/test/java/com/example/recommend/chat/config'
SOURCES = {'contract':'scripts/external_research_usage_v9_contract.py',
    'semantic':'scripts/external_research_usage_v9_semantic.py',
    'lifecycle':'scripts/external_research_usage_v9_lifecycle.py',
    'binding':JAVA_DIR+'/ExternalResearchUsageV9Binding.java',
    'driver':JAVA_DIR+'/ExternalResearchUsageV9Lifecycle.java'}
PRESENCE = {'PREPARATION':'target/external-research-usage-v9-preparation/prepared-v1.json',
    'READ_APPROVAL':'target/external-research-usage-v9-readonly-approval-v1.json',
    'PAID_APPROVAL':'target/external-research-usage-v9-paid-approval-v1.json',
    'REGISTRY':'target/external-integration-paid-registry-v7',
    'RUN':'target/external-research-usage-v9-approved-v1',
    'READINESS':'target/external-research-usage-v9-readonly-v1'}
_LEX = re.compile(r'//[^\r\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_$][\w$]*|[^\s]',re.S)
MAX_SOURCE = 262144


class Rejected(ValueError):
    pass


def need(value):
    if not value:raise Rejected('PREFLIGHT_UNOBSERVABLE')


def _report(codes, *, source=None, presence=None, timing=None):
    return dict(status='BLOCKED_NOT_OPERATIONAL',scope='PINNED_V9_SOURCE_SET',blockers=codes,
        source=source,presence=presence,timing=timing,operationallyApproved=False,
        paidExecutionApproved=False,liveReady=False,actualCalls=0,realClaims=0,newReservationUsd='0.00')


def _tree(source):
    need(type(source) is str and 0<len(source)<=MAX_SOURCE)
    tree=ast.parse(source);need(sum(1 for _ in ast.walk(tree))<=16000)
    return tree


def _constant(tree, name):
    need(sum(isinstance(n,ast.Name) and n.id==name and isinstance(n.ctx,(ast.Store,ast.Del)) for n in ast.walk(tree))==1)
    values=[n.value.value for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1
        and isinstance(n.targets[0],ast.Name) and n.targets[0].id==name and isinstance(n.value,ast.Constant)]
    need(len(values)==1 and type(values[0]) is str)
    return values[0]


def _method(tree, cls, method):
    classes=[n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls];need(len(classes)==1)
    methods=[n for n in classes[0].body if isinstance(n,ast.FunctionDef) and n.name==method];need(len(methods)==1)
    return methods[0]


def _calls(node):
    def dotted(value):
        if isinstance(value,ast.Name):return value.id
        if isinstance(value,ast.Attribute):return dotted(value.value)+'.'+value.attr
        return '?'
    return [(n.lineno,n.col_offset,dotted(n.func)) for n in ast.walk(node) if isinstance(n,ast.Call)]


def _tokens(source):
    need(type(source) is str and 0<len(source)<=MAX_SOURCE)
    tokens=[m[0] for m in _LEX.finditer(source) if not m[0].startswith(('//','/*'))]
    need(len(tokens)<=65536);return tokens


def _java_constant(tokens, name):
    prefix=['static','final','String',name,'=']
    values=[tokens[i+5] for i in range(len(tokens)-6) if tokens[i:i+5]==prefix and tokens[i+6]==';']
    need(len(values)==1 and re.fullmatch('"[A-Za-z0-9_./-]+"',values[0]) is not None)
    return values[0][1:-1]


def assess_projection(p):
    """Pure exact contract comparison; even matching input is never ready."""
    try:
        need(type(p) is dict and set(p)=={'scope','registry','run','javaScope','javaRegistry','javaRun','property','mode','class','pythonOrder','javaOrder'})
        need(all(type(p[k]) is str for k in set(p)-{'pythonOrder','javaOrder'}))
        need(type(p['pythonOrder']) is list and type(p['javaOrder']) is list)
        checks=(('SCOPE_MISMATCH',p['scope']==p['javaScope']=='EXTERNAL_RESEARCH_USAGE_V9'),
            ('REGISTRY_MISMATCH',p['registry']=='target/external-integration-paid-registry-v7' and p['javaRegistry']==p['registry']+'/successor.lock'),
            ('RUN_PATH_MISMATCH',p['run']=='target/external-research-usage-v9-approved-v1' and p['javaRun']==p['run']+'/run.lock'),
            ('LAUNCH_MODE_MISMATCH',p['property']=='external.usage.v9.lifecycle' and p['mode']=='SYNTHETIC_LIFECYCLE_V1'
                and p['class']=='com.example.recommend.chat.config.ExternalResearchUsageV9Lifecycle'),
            ('CHECK_ORDER_MISMATCH',p['pythonOrder']==['consume','handoff','write_start'] and p['javaOrder']==['START','RUN','PRODUCT','FINISH']))
        codes=[code for code,ok in checks if not ok]
        return codes or ['MATCH_SYNTHETIC_CONTRACT_ONLY']
    except BaseException:return ['CONTRACT_UNOBSERVABLE']


def audit_sources(sources, pins):
    """Parse data only. Pins come from the independently fixed prior index in collection."""
    try:
        need(type(sources) is dict and type(pins) is dict and set(sources)==set(pins)==set(SOURCES))
        need(all(type(s) is str and 0<len(s)<=MAX_SOURCE for s in sources.values()))
        if not all(type(pins[k]) is str and re.fullmatch('[a-f0-9]{64}',pins[k]) and hashlib.sha256(sources[k].encode('utf-8')).hexdigest()==pins[k] for k in SOURCES):
            return dict(status='SOURCE_UNREVIEWED',codes=['SOURCE_UNREVIEWED'])
        contract=_tree(sources['contract']);semantic=_tree(sources['semantic']);life=_tree(sources['lifecycle'])
        binding=_tokens(sources['binding']);driver=_tokens(sources['driver'])
        calls=sorted(_calls(_method(life,'Driver','begin')))
        ordered=[{'self.consumer.consume':'consume','self.consumer.handoff':'handoff','self._write':'write_start'}[name]
            for _,_,name in calls if name in ('self.consumer.consume','self.consumer.handoff','self._write')]
        command=[n for n in life.body if isinstance(n,ast.FunctionDef) and n.name=='command'];need(len(command)==1)
        returns=[n.value for n in ast.walk(command[0]) if isinstance(n,ast.Return)];need(len(returns)==1 and isinstance(returns[0],ast.Tuple))
        vals=returns[0].elts;need(len(vals)==6 and isinstance(vals[1],ast.Constant)
            and type(vals[1].value) is str and vals[1].value.startswith('-D'))
        prop,mode=vals[1].value[2:].split('=');klass=_constant(life,'JAVA')
        java_order=[]
        for i in range(len(driver)-5):
            if driver[i:i+2]==['gate','('] and driver[i+2] in ('"START"','"RUN"','"FINISH"'):
                java_order.append(driver[i+2][1:-1])
            if driver[i:i+4]==['product','.','run','(']:java_order.append('PRODUCT')
        p=dict(scope=_constant(contract,'SCOPE'),registry=_constant(contract,'REGISTRY'),run=_constant(contract,'PAID'),
            javaScope=_java_constant(binding,'SCOPE'),javaRegistry=_java_constant(binding,'REGISTRY'),javaRun=_java_constant(binding,'RUN'),
            property=prop,mode=mode,**{'class':klass},pythonOrder=ordered,javaOrder=java_order)
        codes=assess_projection(p)
        if codes!=['MATCH_SYNTHETIC_CONTRACT_ONLY']:return dict(status='CONTRACT_BLOCKED',codes=codes)
        literals={n.value for tree in (semantic,life) for n in ast.walk(tree) if isinstance(n,ast.Constant) and type(n.value) is str}
        need('FIXTURE_ONLY' in literals and 'FIXTURE_ROOT' in sources['contract'])
        need('"com.example.recommend.chat.config.ExternalResearchUsageV8ConnectedTest"' in driver)
        need('"external.usage.v9.lifecycle"' in driver and '"SYNTHETIC_LIFECYCLE_V1"' in driver)
        classes={n.name for tree in (contract,semantic,life) for n in ast.walk(tree) if isinstance(n,ast.ClassDef)}
        need(not {'Grant','Session','Lease'} & classes)
        return dict(status='MATCH_PINNED_SYNTHETIC_ONLY',codes=codes,
            operationalConstructor='MISSING_IN_PINNED_V9_PATH',grant='MISSING_IN_PINNED_V9_PATH',
            session='MISSING_IN_PINNED_V9_PATH',perSdkGate='FROZEN_V8_SYNTHETIC_NOT_V9',
            operationalMode='ABSENT_IN_PINNED_DRIVER',order='OBSERVED_PINNED_SEQUENCE_NOT_RUNTIME_PROOF')
    except BaseException:return dict(status='SOURCE_UNOBSERVABLE',codes=['SOURCE_UNOBSERVABLE'])


def timing_projection(value):
    unknown=dict(status='TIMING_UNOBSERVABLE',basis='ARCHIVED_SYNTHETIC_ONLY',budgetVerdict='NOT_PROVEN',
        sharedTurnMs=20000,wholeRunMs=900000,perSdkGateMs=None,providerLatencyMs=None,coldStability='UNVERIFIED')
    try:
        need(type(value) is dict and set(value)=={'status','case','gateSeconds','elapsedSeconds'})
        need(value['status']=='PASS' and value['case']=='NORMAL' and type(value['gateSeconds']) is list and len(value['gateSeconds'])==4)
        phases=['BEGIN','START','RUN','FINISH'];times=[]
        for row,phase in zip(value['gateSeconds'],phases):
            need(type(row) is dict and set(row)=={'phase','seconds'} and row['phase']==phase)
            n=row['seconds'];need(type(n) in (int,float) and math.isfinite(n) and 0<n<=900);times.append(n)
        total=value['elapsedSeconds'];need(type(total) in (int,float) and math.isfinite(total) and sum(times)<=total<=900)
        return dict(unknown,status='ARCHIVED_SAMPLE_OBSERVED',phaseMs={k:math.ceil(n*1000) for k,n in zip(phases,times)},totalMs=math.ceil(total*1000))
    except BaseException:return unknown


def assess(sources, pins, presence, timing):
    source=audit_sources(sources,pins)
    if source['status']!='MATCH_PINNED_SYNTHETIC_ONLY':return _report(source['codes'],source=source,timing=timing_projection(timing))
    codes=['OPERATIONAL_CONSTRUCTOR_MISSING','OPERATIONAL_GRANT_MISSING','OPERATIONAL_SESSION_MISSING',
        'PER_SDK_V9_GATE_UNCONNECTED','OPERATIONAL_MODE_MISSING']
    if type(presence) is not dict or set(presence)!=set(PRESENCE) or any(type(v) is not str or v not in ('ABSENT','PRESENT_UNVALIDATED','UNOBSERVABLE') for v in presence.values()):
        return _report(codes+['PRESENCE_UNOBSERVABLE'],source=source,timing=timing_projection(timing))
    codes += [key+('_ABSENT' if presence[key]=='ABSENT' else '_PRESENT_REVIEW_REQUIRED' if presence[key]=='PRESENT_UNVALIDATED' else '_UNOBSERVABLE') for key in PRESENCE]
    codes += ['TURN_BUDGET_NOT_PROVEN','EXECUTION_NOT_AUTHORIZED']
    return _report(codes,source=source,presence=dict(presence),timing=timing_projection(timing))


def _fixed(root, rel):
    allowed=set(SOURCES.values()) | set(PRESENCE.values()) | {'scripts',JAVA_DIR,FROZEN_INDEX,
        PRIOR+'/offline-index.json',PRIOR+'/integration-NORMAL.json'}
    need(root in (ROOT,ECLIPSE) and type(rel) is str and rel and '\\' not in rel and ':' not in rel
        and rel in allowed and all(p not in ('','.','..') for p in rel.split('/')))
    path=root/rel;need(root==root.resolve() and path==path.resolve())
    for p in (path,*path.parents):
        try:info=p.lstat()
        except FileNotFoundError:continue
        need(not stat.S_ISLNK(info.st_mode) and not (getattr(info,'st_file_attributes',0)&0x400))
    return path


def _read(root, rel, bound):
    readable=set(SOURCES.values())|{FROZEN_INDEX,PRIOR+'/offline-index.json',PRIOR+'/integration-NORMAL.json'}
    need(type(rel) is str and rel in readable)
    path=_fixed(root,rel);before=path.stat();need(stat.S_ISREG(before.st_mode) and before.st_size<=bound)
    identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns)
    with path.open('rb') as inp:
        need(identity(os.fstat(inp.fileno()))==identity(before));raw=inp.read(bound+1)
        need(identity(os.fstat(inp.fileno()))==identity(before))
    _fixed(root,rel);need(identity(path.stat())==identity(before) and len(raw)==before.st_size)
    return raw


def _decode(raw):
    def pairs(items):
        out={}
        for k,v in items:need(k not in out);out[k]=v
        return out
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _:need(False))


def _presence(root, rel):
    try:
        _fixed(root,rel).lstat();return 'PRESENT_UNVALIDATED'
    except FileNotFoundError:return 'ABSENT'
    except BaseException:return 'UNOBSERVABLE'


def _inventory(root):
    _fixed(root,'scripts');_fixed(root,JAVA_DIR)
    names={'external_research_usage_v9_'+s+'.py' for s in ('contract','semantic','lifecycle','preflight')}
    expected=names|{'test_'+s for s in names}
    actual={p.name for pattern in ('external_research_usage_v9_*.py','test_external_research_usage_v9_*.py') for p in (root/'scripts').glob(pattern)}
    need(actual==expected)
    java={'ExternalResearchUsageV9'+s+'.java' for s in ('Binding','BindingTest','Lifecycle','LifecycleTest')}
    need({p.name for p in (root/JAVA_DIR).glob('ExternalResearchUsageV9*.java')}==java)


def inspect_checkout(root):
    """Explicit read-only inspection; no approval/preparation/registry content is opened."""
    try:
        need(type(root) is type(ROOT) and root in (ROOT,ECLIPSE));_inventory(root)
        import external_fresh_artifact_proof as F
        raw=_read(root,PRIOR+'/offline-index.json',2*1024*1024);need(hashlib.sha256(raw).hexdigest()==INDEX_SHA)
        index=_decode(raw);F.verify(index,expected_digest=INDEX_DIGEST)
        raw=_read(ROOT,FROZEN_INDEX,4*1024*1024);need(hashlib.sha256(raw).hexdigest()==FROZEN_SHA)
        frozen=_decode(raw);F.verify(frozen,expected_digest=F.digest(frozen))
        sources={key:_read(root,rel,MAX_SOURCE).decode('utf-8') for key,rel in SOURCES.items()}
        pins={key:index['files'][str(root/rel)] for key,rel in SOURCES.items()}
        checkout='working' if root==ROOT else 'eclipse'
        raw=_read(root,PRIOR+'/integration-NORMAL.json',150000);need(hashlib.sha256(raw).hexdigest()==TIMING_SHA[checkout]);archive=_decode(raw)
        timing={k:archive[k] for k in ('status','case','gateSeconds','elapsedSeconds')}
        presence={key:_presence(root,rel) for key,rel in PRESENCE.items()}
        result=assess(sources,pins,presence,timing)
        result['provenance']=dict(sourcePins='PRIOR_FROZEN_INDEX_164',frozenFiles=3940,timing='PRIOR_PINNED_SYNTHETIC_NORMAL',hashesCachedAcrossCalls=False)
        return result
    except BaseException:return _report(['READ_ONLY_INSPECTION_UNOBSERVABLE'])


def main():
    print('{"status":"V9_PREFLIGHT_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
