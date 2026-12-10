"""Read-only frozen-graph diagnosis and a separate layout rehearsal.

Never changes an indexed leaf, Eclipse output, original index or authority.
The staged projection is explicitly not the original authority or a grant.
"""
from copy import deepcopy
import json
from pathlib import Path
import re
import struct
import time
import uuid

import external_fresh_artifact_proof as F
import external_research_usage_v8_operational as O

WORK='target/external-research-usage-v9-proof-recovery-20261206'
ORIGINAL_DIGEST='efc186859923d8f3c20c1e4c5f135aba70726044e997539bcbfb807cebfaf6e7'
MAX_CLASS_BYTES=1024*1024
SOURCES=('scripts/external_research_usage_v9_proof_recovery.py',
         'scripts/test_external_research_usage_v9_proof_recovery.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PROOF_RECOVERY_2026-12-06.md')


class Rejected(ValueError):pass


def need(value):
    if not value:raise Rejected('V9_PROOF_RECOVERY_REJECTED')


def safe(path):
    path=F._path(str(path))
    need(path==path.resolve())
    for part in (path,*path.parents):
        try:F._no_link(part.lstat())
        except FileNotFoundError:continue
    return path


def class_name(raw):
    """Read this_class without decoding unrelated modified-UTF8 string literals."""
    need(type(raw) is bytes and 10<=len(raw)<=MAX_CLASS_BYTES and raw[:4]==b'\xca\xfe\xba\xbe')
    count=struct.unpack_from('>H',raw,8)[0];need(count>0)
    pool={};offset=10;i=1
    def take(n):
        nonlocal offset
        need(offset+n<=len(raw));part=raw[offset:offset+n];offset+=n;return part
    while i<count:
        tag=take(1)[0]
        if tag==1:
            size=int.from_bytes(take(2),'big');pool[i]=(tag,take(size))
        elif tag in (7,8,16,19,20):pool[i]=(tag,int.from_bytes(take(2),'big'))
        elif tag in (3,4,9,10,11,12,17,18):take(4)
        elif tag in (5,6):take(8);i+=1
        elif tag==15:take(3)
        else:need(False)
        i+=1
    take(2);entry=pool.get(int.from_bytes(take(2),'big'));need(entry is not None and entry[0]==7)
    name=pool.get(entry[1]);need(name is not None and name[0]==1)
    text=name[1].decode('ascii');need(re.fullmatch(r'[A-Za-z0-9_$/]+',text) is not None)
    return text


def _assess(index,digest):
    # Authenticate the entire path/hash input before observing any of its leaves.
    need(type(index) is dict and set(index)=={'schemaVersion','files','groups'}
         and type(index['schemaVersion']) is int and index['schemaVersion']==1
         and F.digest(index)==digest and type(index['files']) is dict and 0<len(index['files'])<=F.MAX_FILES)
    groups=F._groups(index);changed=[];missing=[];differences=[]
    for name,expected in index['files'].items():
        need(type(expected) is str and re.fullmatch('[0-9a-f]{64}',expected) is not None)
        path=safe(Path(name))
        if not path.exists():missing.append(name)
        elif F.sha(path)!=expected:changed.append(name)
    for directory,pattern,members in groups:
        safe(directory);observed=F._scan(directory,pattern,lambda:None)
        extra=sorted(observed-members);absent=sorted(members-observed)
        if extra or absent:
            differences.append(dict(directory=str(directory),pattern=pattern,
                extraSha256={p:F.sha(safe(directory/p)) for p in extra},missing=absent,
                expectedMembers=len(members),observedMembers=len(observed)))
    return dict(originalIndexDigest=digest,files=len(index['files']),groups=len(groups),
                changedLeaves=changed,missingLeaves=missing,differences=differences)


def _origins(difference):
    need(difference['directory']==str(F.ECLIPSE/'target/test-classes'))
    result=[]
    for rel,sha in difference['extraSha256'].items():
        path=safe(F.ECLIPSE/'target/test-classes'/rel)
        with path.open('rb') as source:raw=source.read(MAX_CLASS_BYTES+1)
        need(F.hashlib.sha256(raw).hexdigest()==sha and F.sha(path)==sha and class_name(raw)+'.class'==rel)
        source_rel='src/test/java/'+rel.split('$')[0].removesuffix('.class')+'.java'
        sources={}
        for name,root in (('working',F.ROOT),('eclipse',F.ECLIPSE)):
            p=safe(root/source_rel);sources[name]=F.sha(p) if p.is_file() else None
        result.append(dict(classPath=rel,classSha256=sha,sourcePath=source_rel,sourceSha256=sources,
                           compiledFromCurrentSourceVerified=False))
    return result


def _original():
    index,_=O._index();need(F.digest(index)==ORIGINAL_DIGEST);return index


def inspect(*,enabled=False):
    need(enabled is True)
    try:
        index=_original();result=_assess(index,ORIGINAL_DIGEST)
        result['origins']=[origin for difference in result['differences'] for origin in _origins(difference)]
        return result
    except Exception:raise Rejected('V9_PROOF_RECOVERY_INSPECTION') from None


def _stage(index,digest,group,folder):
    need(F.digest(index)==digest and group in index['groups'] and group['pattern']=='*.class')
    F._groups(index)
    need(folder.parent==O.ROOT/WORK/'rehearsals' and re.fullmatch('[a-f0-9]{32}',folder.name) is not None)
    safe(folder);folder.mkdir(parents=True,exist_ok=False)
    source=safe(Path(group['directory']));derived=deepcopy(index)
    for rel in group['members']:
        need(rel.endswith('.class') and str(source/rel) in index['files'])
        p=safe(source/rel)
        with p.open('rb') as original:raw=original.read(MAX_CLASS_BYTES+1)
        need(0<len(raw)<=MAX_CLASS_BYTES and F.hashlib.sha256(raw).hexdigest()==index['files'][str(p)])
        destination=safe(folder/rel);destination.parent.mkdir(parents=True,exist_ok=True);safe(destination)
        with destination.open('xb') as out:
            need(out.write(raw)==len(raw));out.flush()
        need(F.sha(destination)==index['files'][str(p)])
        derived['files'][str(destination)]=derived['files'].pop(str(p))
    derived['groups'][index['groups'].index(group)]=dict(directory=str(folder),pattern='*.class',members=list(group['members']))
    return derived


def rehearse(*,enabled=False):
    need(enabled is True)
    try:
        index=_original();before=inspect(enabled=True)
        need(not before['changedLeaves'] and not before['missingLeaves'] and len(before['differences'])==1)
        difference=before['differences'][0]
        need(difference['directory']==str(F.ECLIPSE/'target/test-classes') and not difference['missing']
             and 0<len(difference['extraSha256'])<=256)
        group=next(g for g in index['groups'] if g['directory']==difference['directory'])
        folder=O.ROOT/WORK/'rehearsals'/uuid.uuid4().hex
        derived=_stage(index,ORIGINAL_DIGEST,group,folder)
        projection_digest=F.digest(derived)
        proof=F.verify(derived,expected_digest=projection_digest,deadline=time.monotonic()+6.)
        need(inspect(enabled=True)==before)
        # The live namespace is deliberately untouched and must still fail closed.
        error=None
        try:F.verify(index,expected_digest=ORIGINAL_DIGEST,deadline=time.monotonic()+6.)
        except F.ProofError as exc:error=str(exc)
        need(error=='PROOF_EXACT_SET')
        result=dict(status='FROZEN_LAYOUT_REHEARSAL_ONLY',originalAuthorityPassed=False,
            originalAuthorityError=error,originalIndexDigest=ORIGINAL_DIGEST,
            projectionIndexDigest=projection_digest,projectionProof=proof,stagedDirectory=str(folder),
            copiedClasses=len(group['members']),preservedExtraClasses=len(difference['extraSha256']),
            liveNamespaceUnchanged=True,liveReady=False,paidExecutionApproved=False,actualCalls=0)
        with (folder.parent/(folder.name+'-projection.json')).open('x') as out:json.dump(derived,out,indent=2)
        with (folder.parent/(folder.name+'-result.json')).open('x') as out:json.dump(result,out,indent=2)
        return result
    except Exception:raise Rejected('V9_PROOF_RECOVERY_REHEARSAL') from None


def main():
    print('{"status":"V9_PROOF_RECOVERY_DISABLED","actualCalls":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
