"""Frozen full gate + immutable parent/preparation proofs, synthetic Grant only.

No operational constructor, approval generator, transport or process runner.
"""
from copy import deepcopy
import json
from pathlib import Path
import threading
import external_research_usage_v8_activation as A
import external_fresh_artifact_proof as F

ROOT=A.O.ROOT
WORK='target/external-registry-gated-offline-20261205'
PARENT_SHA='46469968aeb8ba97817d7602facb936560881f5412f540723b6139d1d3280398'
PREPARED=dict(working='c005b8b8b1ed359a4503487d9f6e28e0d7d44bc7f932ef7df1daaaa4f78b13d1',eclipse='062570bc77e4391c810c0c06ad6e77ce1936f24d5d489b8b7fb9960c43a6478b')
SOURCES=('scripts/external_registry_gated_offline.py','scripts/test_external_registry_gated_offline.py',
    'src/test/java/com/example/recommend/chat/config/ExternalRegistryGatedCandidate.java',
    'src/test/java/com/example/recommend/chat/config/ExternalRegistryGatedCandidateTest.java',
    'scripts/external_registry_bound_driver.py','scripts/external_registry_binding_offline.py',
    'src/test/java/com/example/recommend/chat/config/ExternalRegistryBoundDriver.java',
    'src/test/java/com/example/recommend/chat/config/ExternalRegistryBindingOffline.java')


class OfflineGateStopped(ValueError):
    pass


def need(value,code):
    if not value:raise OfflineGateStopped(code)


class ReferenceProof:
    def __init__(self,index,expected_digest):
        self.index=deepcopy(index);self.digest=expected_digest
        need(type(expected_digest) is str and F.digest(index)==expected_digest,'OFFLINE_GATE_INDEX')
        required={str(project/rel) for project in (A.O.CANONICAL,A.O.ECLIPSE) for rel in SOURCES}
        groups={(row['directory'],row['pattern']) for row in index['groups']}
        need(required<=set(index['files']) and all((str(project/folder),'*.class') in groups
            for project in (A.O.CANONICAL,A.O.ECLIPSE) for folder in (WORK+'/classes','target/external-registry-bound-driver-20261205/classes')),'OFFLINE_GATE_COVERAGE')

    def preparation(self):
        # Fresh frozen authority, not prepare()/build_index() and not a repin.
        context=A.O.context();A.G._exact(context['executionArtifacts'],PREPARED)

    def parent(self):
        path=A.O.CANONICAL/WORK/'parent-actual-186.json'
        need(A.sha(A.O.fixed(A.O.CANONICAL,WORK+'/parent-actual-186.json'))==PARENT_SHA,'OFFLINE_GATE_PARENT_INDEX')
        value=A.read(path);need(set(value)=={'schemaVersion','files'} and type(value['schemaVersion']) is int and value['schemaVersion']==1 and len(value['files'])==186,'OFFLINE_GATE_PARENT_SCHEMA')
        old=A.G.parent_evidence()
        need(all(value['files'].get(str(Path(p)))==h for p,h in old['files'].items()),'OFFLINE_GATE_PARENT_PREFIX')
        for name,h in value['files'].items():
            p=Path(name);need(p.is_relative_to(A.O.CANONICAL/'target'),'OFFLINE_GATE_PARENT_ROOT')
            need(A.sha(A.O.fixed(A.O.CANONICAL,p.relative_to(A.O.CANONICAL).as_posix()))==h,'OFFLINE_GATE_PARENT_BYTES')
        folder=A.O.CANONICAL/A.O.PAID;rows=[json.loads(line) for line in (folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        need([r['stage'] for r in rows]==['CLAIMED','BOUND_V8_PROTOCOL','DRIVER_STOPPED_REVIEW_REQUIRED'] and all(r['reservedUsd']=='0' and r['syntheticOnly'] is False for r in rows),'OFFLINE_GATE_V8_TERMINAL')
        head='0'*64;owner=A.read(folder/'run.lock')['owner']
        for i,row in enumerate(rows):
            need(row['sequence']==i and row['previousSha256']==head and row['owner']==owner,'OFFLINE_GATE_PARENT_CHAIN');head=F.digest(row)
        lock=A.read(A.O.CANONICAL/A.O.REGISTRY/'successor.lock')
        need(lock['state']=='CONSUMED_NO_RESUME' and lock['approvalSha256']==A.sha(A.O.CANONICAL/A.PAID_APPROVAL),'OFFLINE_GATE_PARENT_CONSUMED')
        need(A.read(folder/'stopped.json')==dict(status='STOPPED_NO_RESUME',syntheticOnly=False,actualBilling='UNKNOWN'),'OFFLINE_GATE_PARENT_STOP')

    def candidate(self):
        F.verify(self.index,expected_digest=self.digest)


class OfflineGate:
    def __init__(self,grant,proof):
        # This check precedes every file read and excludes real/forged grants.
        need(type(grant) is A.Grant and grant.synthetic is True and type(proof) is ReferenceProof,'OFFLINE_GATE_SYNTHETIC_ONLY')
        A.O.synthetic_folder(grant.engine.root)
        self.grant=grant;self.proof=proof;self.sequence=0;self.stopped=False;self.first=None;self.mutex=threading.Lock()

    def check(self,sequence):
        with self.mutex:
            need(not self.stopped,'OFFLINE_GATE_CONSUMED')
            phase='PROTOCOL'
            try:
                need(type(sequence) is int and sequence==self.sequence+1 and 1<=sequence<=4,'OFFLINE_GATE_SEQUENCE')
                phase='APPROVAL';self.grant.validate()
                manifest=A.read(self.grant.engine.path('manifest'))
                A.G._exact(manifest,dict(syntheticOnly=True,status='SYNTHETIC_GATE_COMPATIBILITY_ONLY',parentEvidenceSha256=PARENT_SHA,candidatePreparationSha256=self.proof.digest,frozenPreparedArtifacts=PREPARED))
                need(self.grant.binding['parentEvidenceSha256']==PARENT_SHA,'OFFLINE_GATE_PARENT_APPROVAL')
                phase='PREPARATION';self.proof.preparation()
                phase='PARENT';self.proof.parent()
                phase='CANDIDATE';self.proof.candidate()
                phase='APPROVAL';self.grant.validate()
                fields=(self.grant.binding['approvalSha256'],self.grant.binding['launchId'],self.grant.owner,PARENT_SHA,self.proof.digest)
                need(all(type(v) is str and A.G.re.fullmatch('[a-f0-9]{'+str(32 if i in (1,2) else 64)+'}',v) for i,v in enumerate(fields)),'OFFLINE_GATE_RECEIPT')
                need(self.first is None or self.first==fields,'OFFLINE_GATE_RECEIPT_DRIFT')
                self.first=fields;self.sequence=sequence
                return 'ALLOW|'+str(sequence)+'|'+'|'.join(fields)
            except BaseException:
                self.stopped=True
                raise OfflineGateStopped('OFFLINE_GATE_'+phase) from None


def main():
    print('{"status":"FULL_GATE_OFFLINE_DISABLED","actualCalls":0}')
    return 0


if __name__=='__main__':raise SystemExit(main())
