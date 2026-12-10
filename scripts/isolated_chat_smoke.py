"""Opt-in H2/fake-AI service smoke, using only a freshly reviewed release."""
from pathlib import Path
import os
import subprocess
import uuid
import zipfile

import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V

ROOT=Path(__file__).resolve().parents[1]
WORK='target/isolated-chat-smoke-20261211'
SOURCE='scripts/java/IsolatedChatSmoke.java'
SCOPE='ISOLATED_CHAT_H2_SMOKE_V1'
EXPECTED=dict(schemaVersion=1,status='ISOLATED_CHAT_H2_FAKE_AI_ONLY',checks=7,ownership=True,grounding=True,
    persistence=True,followup=True,detail=True,fabricatedIdRejected=True,providerFailureAtomic=True,delete=True,
    providerOutsideTransaction=True,serverStarted=False,externalCalls=0)


class Rejected(ValueError):pass
def need(ok):
    if not ok:raise Rejected('ISOLATED_CHAT_REJECTED')


def jar_boundary(release,value):
    # JDK classpath may consult these attributes; accept only self-referencing indices.
    indexed=0
    for d in value['dependencies']:
        path=B.safe(release/'dependencies'/d['name'])
        with zipfile.ZipFile(path) as jar:
            names=jar.namelist();need(len(names)<=100000 and len(names)==len(set(names)))
            # Hibernate 7.1.8's pinned OSGi manifest is 162,883 bytes.
            for name,cap in (('META-INF/MANIFEST.MF',256*1024),('META-INF/INDEX.LIST',1024*1024)):
                if name not in names:continue
                need(jar.getinfo(name).file_size<=cap)
                with jar.open(name) as entry:raw=entry.read(cap+1)
                need(len(raw)<=cap)
                if name.endswith('MANIFEST.MF'):
                    unfolded=raw.replace(b'\r\n',b'\n').replace(b'\n ',b'')
                    need(not any(line.lower().startswith((b'class-path:',b'extension-list:')) for line in unfolded.splitlines()))
                else:
                    indexed+=1
                    lines=raw.decode('ascii').splitlines();need(lines and lines[0]=='JarIndex-Version: 1.0')
                    references=[line for line in lines[1:] if line.strip().endswith('.jar')]
                    need(references and all(line==Path(d['name']).name for line in references))
    return indexed


def child(command,run,timeout):
    try:
        result=subprocess.run(command,cwd=run,env=B.environment(),stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=timeout,check=False)
    except subprocess.TimeoutExpired:raise Rejected('ISOLATED_CHAT_CHILD_TIMEOUT') from None
    need(result.returncode==0)


def execute(run,release,value,source):
    B.write(run/'IsolatedChatSmoke.java',source)
    classes=run/'harness-classes';classes.mkdir();(run/'empty-source').mkdir()
    cp=os.pathsep.join([str(release/'classes').replace('\\','/'),
        *(str(release/'dependencies'/d['name']).replace('\\','/') for d in value['dependencies'])])
    compile_args=['--release','17','-encoding','UTF-8','-parameters','-proc:none','-sourcepath','empty-source',
                  '-classpath',cp,'-d','harness-classes','IsolatedChatSmoke.java']
    B.write(run/'javac.args',B.argfile(compile_args))
    child([str(B.JDK/'bin/javac.exe'),'@javac.args'],run,30)
    compiled=B.hashes(B.tree(classes),C.CAPS['classes'],8*1024*1024)
    need(set(compiled)=={'IsolatedChatSmoke.class','IsolatedChatSmoke$Config.class','IsolatedChatSmoke$ScriptedAi.class'})
    java_args=['-Xmx512m','-XX:+DisableAttachMechanism','-XX:-UsePerfData','-Djava.awt.headless=true',
               '-classpath',str(classes).replace('\\','/')+os.pathsep+cp,'IsolatedChatSmoke','chat-result.json']
    B.write(run/'java.args',B.argfile(java_args))
    child([str(B.JDK/'bin/java.exe'),'@java.args'],run,60)
    C.exact(C._decode(B.read(run/'chat-result.json',4096)),EXPECTED)
    need(B.hashes(B.tree(classes),C.CAPS['classes'],8*1024*1024)==compiled)
    return compiled


def smoke(manifest_sha256,plan_sha256,receipt_sha256,harness_sha256,*,enabled=False):
    need(enabled is True);phase='IDENTITY'
    try:
        for pin in (manifest_sha256,plan_sha256,receipt_sha256,harness_sha256):C.hex_value(pin)
        need(ROOT in B.CHECKOUTS and V.ROOT==ROOT)
        source=B.read(ROOT/SOURCE);need(C.sha(source)==harness_sha256)
        phase='PRE_REVIEW';before=V.review(manifest_sha256,plan_sha256,receipt_sha256,enabled=True)
        phase='PREPARE';release=ROOT/C.planned_location(manifest_sha256)
        value=C._manifest(B.read(release/'manifest.json'),manifest_sha256,B.CHECKOUTS[ROOT])
        indexed=jar_boundary(release,value)
        parent=B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True);B.safe(parent)
        run=parent/uuid.uuid4().hex;run.mkdir()
        try:
            phase='JAVA';compiled=execute(run,release,value,source)
            need(B.read(run/'IsolatedChatSmoke.java')==source)
        finally:
            prior=phase;phase='POST_REVIEW'
            after=V.review(manifest_sha256,plan_sha256,receipt_sha256,enabled=True)
            C.exact(before,after);need(B.read(ROOT/SOURCE)==source);phase=prior
        phase='RESULT'
        result=dict(status='ISOLATED_CHAT_SMOKE_ONLY',scope=SCOPE,checkout=B.CHECKOUTS[ROOT],manifestSha256=manifest_sha256,
            planSha256=plan_sha256,receiptSha256=receipt_sha256,harnessSha256=harness_sha256,
            launcherSha256=C.sha(B.read(Path(__file__))),run=run.relative_to(ROOT).as_posix(),harnessClasses=compiled,
            selfOnlyJarIndices=indexed,chatChecks=EXPECTED,preReview=before,postReview=after,
            executionAuthority='NONE',serviceDatabaseAccessed=False,serverStarted=False,actualExternalCalls=0,
            readAuthorized=False,paidExecutionApproved=False,liveReady=False)
        B.write(run/'result.json',C.encode(result));return result
    except Exception as error:
        code='ISOLATED_CHAT_CHILD_TIMEOUT' if str(error)=='ISOLATED_CHAT_CHILD_TIMEOUT' else 'ISOLATED_CHAT_'+phase
        raise Rejected(code) from None


def main():
    print('{"status":"ISOLATED_CHAT_DISABLED","actualCalls":0,"liveReady":false}');return 0
if __name__=='__main__':raise SystemExit(main())
