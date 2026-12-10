"""Independent release descriptor design, verified only in marked offline fixtures.

No legacy authority import, release installer, compiler, launcher or credential
reader. Matching declared bytes is review evidence, never execution authority.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import time

ROOT=Path(__file__).resolve().parents[1]
WORK='target/isolated-evidence-contract-20261206'
SCOPE='ISOLATED_EVIDENCE_CONTRACT_V1'
MARKER=dict(scope=SCOPE,purpose='OFFLINE_FIXTURE_ONLY',syntheticOnly=True)
SOURCES=('scripts/isolated_evidence_contract.py','scripts/test_isolated_evidence_contract.py',
         'docs/AI_ISOLATED_EVIDENCE_CONTRACT_2026-12-06.md')
MAIN_SOURCE='src/main/java/com/example/recommend/RecommendApplication.java'
MAIN_CLASS='com/example/recommend/RecommendApplication.class'
AUTHORIZATION=dict(executionAuthority='NONE',inheritedAuthorization=False,readAuthorized=False,paidExecutionApproved=False)
HISTORY=dict(originalIndexDigest='efc186859923d8f3c20c1e4c5f135aba70726044e997539bcbfb807cebfaf6e7',
    namespaceResultSha256='e4341ce61f98814e2f9cdec60d56497235824c707db364d25c9f618bac1ed4ee',
    priorEvidenceSha256='46469968aeb8ba97817d7602facb936560881f5412f540723b6139d1d3280398',
    billingPolicySha256='10cd0305e713fbc7efdf193cef8fc8a91b0c02f972b4b1b8734d2c9949cc058e')
FLAGS=['--release','17','-encoding','UTF-8','-parameters']
MAX_RAW=1024*1024
MAX_TOTAL=512*1024*1024
# The pinned openai-java-core 4.105.0 JAR is 76,320,245 bytes.
CAPS=dict(source=1024*1024,classes=1024*1024,resources=150000,dependencies=96*1024*1024)


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('ISOLATED_EVIDENCE_REJECTED')


def encode(value):return json.dumps(value,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def hex_value(value):need(type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None)
def schema(value,keys):need(type(value) is dict and set(value)==set(keys))
def exact(value,expected):need(encode(value)==encode(expected))  # bool/int remain different JSON tokens.


def planned_location(manifest_sha256):
    hex_value(manifest_sha256);return '.ai-evidence/releases/'+manifest_sha256


def _decode(raw):
    need(type(raw) is bytes and 0<len(raw)<=MAX_RAW)
    def pairs(items):
        result={}
        for key,value in items:need(key not in result);result[key]=value
        return result
    value=json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda _:need(False))
    count=0
    def bound(v,depth):
        nonlocal count
        count+=1;need(count<=12000 and depth<=12)
        if type(v) is dict:
            for key,item in v.items():need(type(key) is str and len(key)<=256);bound(item,depth+1)
        elif type(v) is list:
            for item in v:bound(item,depth+1)
        elif type(v) is str:need(len(v)<=512)
        else:need(type(v) in (bool,int,type(None)))
    bound(value,0);return value


def _name(value,suffix):
    need(type(value) is str and 0<len(value)<=256 and value.endswith(suffix)
         and re.fullmatch('[A-Za-z0-9_.$/-]+',value) is not None
         and all(part not in ('','.','..') and not part.startswith('.') for part in value.split('/')))


def _map(value,suffix,maximum):
    need(type(value) is dict and 0<len(value)<=maximum)
    seen=set()
    for name,digest in value.items():
        _name(name,suffix);hex_value(digest);need(name.casefold() not in seen);seen.add(name.casefold())


def build_input_digest(value):
    return sha(encode(dict(sources=value['sources'],dependencies=value['dependencies'],
        compilerSha256=value['build']['compilerSha256'],runtimeSha256=value['build']['runtimeSha256'],flags=FLAGS)))


def _manifest(raw,expected_sha256,checkout):
    hex_value(expected_sha256);need(type(raw) is bytes and 0<len(raw)<=MAX_RAW and sha(raw)==expected_sha256)
    value=_decode(raw)
    schema(value,('schemaVersion','scope','storagePolicy','checkout','validatorSha256','sources','classes',
                  'resources','dependencies','build','historicalLineage','authorization'))
    exact(value['schemaVersion'],1);exact(value['scope'],SCOPE)
    exact(value['storagePolicy'],'CONTENT_ADDRESSED_OUTSIDE_IDE_AND_TARGET')
    need(checkout in ('WORKING','ECLIPSE'));exact(value['checkout'],checkout)
    exact(value['authorization'],AUTHORIZATION);exact(value['historicalLineage'],HISTORY)
    exact(value['validatorSha256'],sha(Path(__file__).read_bytes()))
    need(type(value['sources']) is dict and 2<=len(value['sources'])<=1024)
    seen=set()
    for name,digest in value['sources'].items():
        need(name=='pom.xml' or name.startswith(('src/main/java/','src/test/java/')) and name.endswith('.java')
             or name.startswith('scripts/') and name.endswith('.py'))
        _name(name,Path(name).suffix);hex_value(digest);need(name.casefold() not in seen);seen.add(name.casefold())
    need({MAIN_SOURCE,'pom.xml'}<=set(value['sources']))
    _map(value['classes'],'.class',2048);need(MAIN_CLASS in value['classes'])
    _map(value['resources'],'.json',128)
    need(all(name.startswith('chat/') for name in value['resources']))
    need(type(value['dependencies']) is list and 0<len(value['dependencies'])<=256)
    seen=set()
    for dependency in value['dependencies']:
        schema(dependency,('name','sha256'));_name(dependency['name'],'.jar');hex_value(dependency['sha256'])
        key=dependency['name'].casefold();need(key not in seen);seen.add(key)
    build=value['build'];schema(build,('jdkMajor','compilerSha256','runtimeSha256','flags','entryPoint','inputsBeforeSha256','inputsAfterSha256'))
    exact(build['jdkMajor'],17);hex_value(build['compilerSha256']);hex_value(build['runtimeSha256'])
    exact(build['flags'],FLAGS);exact(build['entryPoint'],'com.example.recommend.RecommendApplication')
    digest=build_input_digest(value)
    exact(build['inputsBeforeSha256'],digest);exact(build['inputsAfterSha256'],digest)
    return value


def _safe(root,path):
    need(root==root.resolve() and path.is_relative_to(root) and path==path.resolve())
    for part in (path,*path.parents):
        info=part.lstat();need(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400)
    return path


def _tree(root,expected,check):
    pending=[(root/'release',0)];found=set();count=0
    while pending:
        directory,depth=pending.pop();check();_safe(root,directory);need(depth<=20)
        with os.scandir(directory) as entries:
            for entry in entries:
                count+=1;need(count<=6000);path=Path(entry.path);_safe(root,path)
                rel=path.relative_to(root/'release').as_posix();info=entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(info.st_mode):
                    need(any(name.startswith(rel+'/') for name in expected));pending.append((path,depth+1))
                else:
                    need(stat.S_ISREG(info.st_mode) and rel in expected);found.add(rel)
    need(found==set(expected))


def review_fixture(root,raw,expected_sha256,*,enabled=False):
    need(enabled is True)
    phase='MANIFEST'
    try:
        checkout='WORKING' if ROOT==Path('C:/Users/jaehyeon/recommend-backend') else 'ECLIPSE'
        need(ROOT in (Path('C:/Users/jaehyeon/recommend-backend'),Path('C:/Users/jaehyeon/eclipse-workspace/recommend')))
        value=_manifest(raw,expected_sha256,checkout)
        need(type(root) is type(Path()) and root.parent==ROOT/WORK/'fixtures' and re.fullmatch('[0-9a-f]{32}',root.name) is not None)
        phase='FIXTURE'
        with _safe(root,root/'fixture.json').open('rb') as source:marker=source.read(4097)
        need(len(marker)<=4096)
        exact(_decode(marker),MARKER)
        deadline=time.monotonic()+6
        def check():need(time.monotonic()<deadline)
        expected={**{'inputs/'+p:(h,'source') for p,h in value['sources'].items()},
                  **{'classes/'+p:(h,'classes') for p,h in value['classes'].items()},
                  **{'resources/'+p:(h,'resources') for p,h in value['resources'].items()},
                  **{'dependencies/'+d['name']:(d['sha256'],'dependencies') for d in value['dependencies']}}
        def capture():
            _tree(root,expected,check);total=0
            paths=[(root/'release'/p,h,role) for p,(h,role) in expected.items()]
            paths.extend((root/'workspace'/p,h,'source') for p,h in value['sources'].items())
            for path,digest,role in paths:
                check();_safe(root,path);observed=hashlib.sha256();size=0
                with path.open('rb') as source:
                    while chunk:=source.read(65536):
                        check();size+=len(chunk);total+=len(chunk);need(size<=CAPS[role] and total<=MAX_TOTAL);observed.update(chunk)
                need(size>0 and observed.hexdigest()==digest)
            _tree(root,expected,check)
            with _safe(root,root/'fixture.json').open('rb') as source:observed_marker=source.read(4097)
            need(observed_marker==marker)
        phase='FRESH_BYTES';capture();capture();check()
        return dict(status='ISOLATED_EVIDENCE_OFFLINE_REVIEW_ONLY',scope=SCOPE,manifestSha256=expected_sha256,
            plannedLocation=planned_location(expected_sha256),checkout=checkout,declaredFiles=len(expected),
            buildInputSha256=build_input_digest(value),syntheticOnly=True,hashesCachedAcrossCalls=False,
            sourceSetCompleteVerified=False,compiledFromSourcesVerified=False,dependencyClosureVerified=False,
            historicalLineageOnly=True,readAuthorized=False,paidExecutionApproved=False,liveReady=False)
    except Exception:raise Rejected('ISOLATED_EVIDENCE_'+phase) from None


def main():
    print('{"status":"ISOLATED_EVIDENCE_CONTRACT_DISABLED","actualCalls":0,"liveReady":false}');return 0


if __name__=='__main__':raise SystemExit(main())
