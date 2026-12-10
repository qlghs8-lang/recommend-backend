"""New V7 preparation. Fresh file graph per gate; old preparations are immutable."""
from pathlib import Path
import json,re,time
import external_research_usage_v6_operational as prior
import external_research_usage_v7_gate as G
import external_fresh_artifact_proof as proof

C=prior.C
ROOT=Path(__file__).resolve().parents[1]
CANONICAL,ECLIPSE=G.CANONICAL,G.ECLIPSE
SCOPE,READONLY,REGISTRY,PAID,FRESH=G.SCOPE,G.READONLY,G.REGISTRY,G.PAID,G.FRESH
WORK='target/external-research-usage-v7-work-20261203'
BASE='target/external-research-usage-v7-preparation-20261203'
MANIFEST='prepared-v1.json'
OFFLINE='target/external-research-usage-v7-offline-v1'
CONTRACT='docs/AI_EXTERNAL_RESEARCH_USAGE_V7_RETRY_2026-12-03.md'
INDEX='fresh-index.json'
LEGACY_PREPARED=dict(working='5289156a4eead42f89bb2a1312b1e1485ecd2745e412c7b054ce96059297d224',eclipse='9e497f5fce501458faeb9ad3e0087977d996d20b0fcd7d00d2b3890029344753')
LEGACY_INDEX_SHA='31435129de4c38f6e0dfb4b050aab0192b4ef011eed14c9e1f800f7e0aa291d9'
LEGACY_REPORT_SHA='8b7e6fdff8e369ce0fdfdf2e0beb241ca8d168195fec02a2f3e5ebbca6e241a2'
FILES=('scripts/external_research_usage_v7_operational.py','scripts/external_research_usage_v7_gate.py',
       'scripts/external_research_usage_v7_activation.py','scripts/external_research_usage_v7_connected.py',
       'scripts/test_external_research_usage_v7_activation.py','scripts/external_fresh_artifact_proof.py',
       'scripts/test_external_research_usage_v7_preparation.py',
       'scripts/test_external_fresh_artifact_proof.py','scripts/external_turn_timing_diagnostics.py',
       'scripts/test_external_turn_timing_diagnostics.py',
       'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV7ConnectedCheck.java',
       'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV7ConnectedTest.java',CONTRACT)
HELPERS=('run_java.py','run_offline.py','V7JUnit.java','process_race.py','check_preparation.py')
require,sha,digest,read,read_map,fixed=G.require,G.sha,G.digest,G.read,G.read_map,G.fixed


def synthetic_folder(folder):
    require(isinstance(folder,Path) and folder.is_absolute() and folder==folder.resolve()
        and folder.parent==fixed(ROOT,OFFLINE) and re.fullmatch('[a-f0-9]{32}',folder.name),'V7_SYNTHETIC_FOLDER')
    fixed(ROOT,OFFLINE+'/'+folder.name)


def classpath(root=ROOT):
    return [root/WORK/'classes',root/C.WORK/'isolated-tests',root/C.WORK/'isolated-app']+C.jars()


def _verified_json(path,index):
    data=_bytes(path)
    require(proof.hashlib.sha256(data).hexdigest()==index['files'][str(path)],'V7_JSON_CHANGED_AFTER_PROOF')
    return json.loads(data)


def _bytes(path):
    with path.open('rb') as source:data=source.read(4*1024*1024+1)
    require(len(data)<=4*1024*1024,'V7_MAP_BOUND');return data


def _index():
    data=_bytes(fixed(CANONICAL,WORK+'/'+INDEX))
    require(data==_bytes(fixed(ECLIPSE,WORK+'/'+INDEX)),'V7_BOTH_INDEX_IDENTITIES')
    index=json.loads(data);_coverage(index)
    return index,proof.hashlib.sha256(data).hexdigest()


def _extra_rels():
    return FILES+tuple(WORK+'/'+name for name in HELPERS)+(WORK+'/classpath.json',WORK+'/parent-actual-142.json',
        WORK+'/legacy-public-index.json',WORK+'/legacy-proof-equivalence.json',G.POLICY_PATH)+tuple(WORK+'/'+n for n in ('python-result.json','java-result.json','process-race.json','time-budget-result.json'))


def _coverage(index):
    require(type(index) is dict and set(index)=={'schemaVersion','files','groups'},'V7_GRAPH_SCHEMA')
    legacy=_verified_json(CANONICAL/WORK/'legacy-public-index.json',index)
    require(index['files'][str(CANONICAL/WORK/'legacy-public-index.json')]==LEGACY_INDEX_SHA,'V7_LEGACY_INDEX_ANCHOR')
    require(index['files'][str(CANONICAL/WORK/'legacy-proof-equivalence.json')]==LEGACY_REPORT_SHA,'V7_LEGACY_REPORT_ANCHOR')
    for path,h in legacy['files'].items():require(index['files'].get(path)==h,'V7_LEGACY_LEAF_OMITTED')
    G._exact(index['groups'][:len(legacy['groups'])],legacy['groups'])
    require(len(index['groups'])==len(legacy['groups'])+2,'V7_GRAPH_GROUPS')
    expected=set(legacy['files'])
    for i,root in enumerate((CANONICAL,ECLIPSE)):
        expected.update(str(root/rel) for rel in _extra_rels())
        group=index['groups'][len(legacy['groups'])+i]
        require(group['directory']==str(root/WORK/'classes') and group['pattern']=='*.class','V7_DRIVER_GROUP')
        for name in group['members']:
            require(name=='V7JUnit.class' or re.fullmatch(r'com/example/recommend/chat/config/ExternalResearchUsageV7Connected(?:Check|Test)(?:\$[^/]+)?\.class',name),'V7_DRIVER_CLASS_SCOPE')
            expected.add(str(root/WORK/'classes'/name))
    require(set(index['files'])==expected,'V7_GRAPH_EXACT_INPUTS')


def snapshot(root,index,index_sha):
    old=_verified_json(root/prior.BASE/prior.MANIFEST,index)
    require(index['files'][str(root/prior.BASE/prior.MANIFEST)]==LEGACY_PREPARED['working' if root==CANONICAL else 'eclipse'],'V7_LEGACY_PREPARED_ANCHOR')
    sources=dict(old['sourceSha256']);bytecode=dict(old['bytecodeSha256'])
    extra=FILES+tuple(WORK+'/'+name for name in HELPERS)+(WORK+'/classpath.json',WORK+'/parent-actual-142.json',
        WORK+'/legacy-public-index.json',WORK+'/legacy-proof-equivalence.json',G.POLICY_PATH)
    for rel in extra:sources[rel]=index['files'][str(root/rel)]
    sources[WORK+'/'+INDEX]=index_sha
    driver=next(row for row in index['groups'] if row['directory']==str(root/WORK/'classes') and row['pattern']=='*.class')
    required={'com/example/recommend/chat/config/ExternalResearchUsageV7ConnectedCheck.class',
              'com/example/recommend/chat/config/ExternalResearchUsageV7ConnectedTest.class','V7JUnit.class'}
    require(required<=set(driver['members']),'V7_DRIVER_REQUIRED')
    for name in driver['members']:bytecode[WORK+'/classes/'+name]=index['files'][str(root/WORK/'classes'/name)]
    cp=_verified_json(root/WORK/'classpath.json',index)
    expected=[]
    for p in classpath(root):
        if p.suffix=='.jar':value=index['files'][str(p)]
        else:
            group=next(row for row in index['groups'] if row['directory']==str(p))
            value=digest({rel:index['files'][str(p/rel)] for rel in group['members']})
        expected.append(dict(path=str(p),sha256=value))
    G._exact(cp,expected)
    results={}
    for name in ('python-result.json','java-result.json','process-race.json','time-budget-result.json'):
        report=_verified_json(root/WORK/name,index)
        if name=='process-race.json':
            require(report['syntheticOnly'] is True and all(report['each'][k]==dict(workers=4,winners=1,rejected=3) for k in ('read','paid')),'V7_RACE_NOT_PASS')
        elif name=='time-budget-result.json':require(report['status']=='PASS_SYNTHETIC_AND_FRESH_GATE_BUDGET' and report['liveCalls']==0,'V7_TIME_BUDGET_NOT_PASS')
        else:require(report['passed']>0 and report['failed']==report['errors']==report['skipped']==0,'V7_TESTS_NOT_PASS')
        results[name]=index['files'][str(root/WORK/name)]
    parent=_verified_json(CANONICAL/G.PARENT_MAP,index)
    policy=_verified_json(root/G.POLICY_PATH,index)
    require(len(parent['files'])==142 and set(parent['parentRegistries'])=={'v1','v2','v3','v4'},'V7_PARENT_GRAPH')
    require(policy['retainedUnresolvedReservationsUsd']=='0.89' and policy['currentSpendVerified'] is False,'V7_POLICY')
    result=dict(schemaVersion=1,scope=SCOPE,checkoutId='WORKING' if root==CANONICAL else 'ECLIPSE',
        status='PREPARED_NOT_APPROVED',liveReady=False,paidExecutionApproved=False,scenarioOrder=list(G.ORDER),
        sourceSha256=sources,bytecodeSha256=bytecode,classpathSha256=digest(cp),parentEvidenceSha256=digest(parent),
        parentRegistries=parent['parentRegistries'],parentTerminals=parent['parentTerminals'],
        historicalPolicySha256=policy['historicalPolicySha256'],billingPolicySha256=index['files'][str(root/G.POLICY_PATH)],
        contractSha256=index['files'][str(root/CONTRACT)],limits=dict(G.V.LIMITS),offlineResultsSha256=digest(results))
    G._schema(result,G.PREPARED_KEYS);return result


def build_index():
    G.known_runs(CANONICAL)
    require(not fixed(CANONICAL,REGISTRY).exists() and not fixed(CANONICAL,PAID).exists(),'V7_CONSUMED_NO_REPIN')
    original=read_map(CANONICAL/WORK/'legacy-public-index.json')
    report=read(CANONICAL/WORK/'legacy-proof-equivalence.json')
    require(prior.artifacts()==LEGACY_PREPARED and report['legacyPrepared']==LEGACY_PREPARED,'V7_LEGACY_AUTHORITY')
    require(sha(CANONICAL/WORK/'legacy-public-index.json')==report['indexFileSha256']==LEGACY_INDEX_SHA
        and sha(CANONICAL/WORK/'legacy-proof-equivalence.json')==LEGACY_REPORT_SHA,'V7_LEGACY_INDEX_CHANGED')
    proof.verify(original,expected_digest=report['indexDigest'])
    index=dict(schemaVersion=1,files=dict(original['files']),groups=list(original['groups']))
    for root in (CANONICAL,ECLIPSE):
        rels=_extra_rels()
        for rel in rels:index['files'][str(root/rel)]=sha(fixed(root,rel))
        folder=fixed(root,WORK+'/classes');members=sorted(p.relative_to(folder).as_posix() for p in folder.rglob('*.class'))
        index['groups'].append(dict(directory=str(folder),pattern='*.class',members=members))
        for name in members:index['files'][str(folder/name)]=sha(fixed(root,WORK+'/classes/'+name))
    _coverage(index);proof.verify(index,expected_digest=digest(index))
    return index


def prepare(root=ROOT):
    G.known_runs(CANONICAL)
    require(not fixed(CANONICAL,REGISTRY).exists() and not fixed(CANONICAL,PAID).exists(),'V7_CONSUMED_NO_REPIN')
    index,index_sha=_index();proof.verify(index,expected_digest=digest(index))
    value=snapshot(root,index,index_sha);G._new_or_equal(fixed(root,BASE+'/'+MANIFEST),value);return value


def _bundle():
    index,index_sha=_index()
    # The bound index is an input of each independently approved manifest.
    values={};pins={}
    for name,root in (('working',CANONICAL),('eclipse',ECLIPSE)):
        data=_bytes(fixed(root,BASE+'/'+MANIFEST));value=json.loads(data)
        require(value['sourceSha256'][WORK+'/'+INDEX]==index_sha,'V7_INDEX_NOT_PREPARED')
        values[name]=value;pins[name]=proof.hashlib.sha256(data).hexdigest()
    proof.verify(index,expected_digest=digest(index),deadline=time.monotonic()+6.)
    for name,root in (('working',CANONICAL),('eclipse',ECLIPSE)):G._exact(values[name],snapshot(root,index,index_sha))
    parent=_verified_json(CANONICAL/G.PARENT_MAP,index)
    policy=_verified_json(CANONICAL/G.POLICY_PATH,index)
    return pins,parent,policy


def context():
    pins,parent,policy=_bundle()
    return dict(sourceManifestSha256=pins['working'],executionArtifacts=pins,contractSha256=sha(fixed(CANONICAL,CONTRACT)),
        parentEvidenceSha256=digest(parent),billingPolicySha256=sha(fixed(CANONICAL,G.POLICY_PATH)),
        parentRegistries=parent['parentRegistries'],parentTerminals=parent['parentTerminals'],_parent=parent,_policy=policy)


def artifacts():return _bundle()[0]


def check(root=ROOT):
    require(root in (CANONICAL,ECLIPSE) and root==root.resolve(),'V7_KNOWN_CHECKOUT');artifacts()
