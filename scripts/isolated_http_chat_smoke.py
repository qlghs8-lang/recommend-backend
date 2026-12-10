"""Opt-in loopback HTTP/JWT/H2 smoke with ephemeral in-memory credentials."""
from pathlib import Path
import os
import uuid
import isolated_chat_smoke as P
import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V

ROOT=Path(__file__).resolve().parents[1]
WORK='target/isolated-http-chat-20261211'
SOURCE='scripts/java/IsolatedHttpChatSmoke.java'
SCOPE='ISOLATED_HTTP_CHAT_SMOKE_V1'
EXPECTED=dict(schemaVersion=1,status='ISOLATED_HTTP_JWT_H2_FAKE_ONLY',httpRequests=26,authenticationCases=6,
    ownership=True,identityOverrideRejected=True,grounding=True,history=True,followup=True,failureAtomic=True,
    delete=True,loopbackOnly=True,serverClosed=True,credentialsPersisted=False,externalCalls=0)
CLASS_NAMES={'IsolatedChatSmoke.class','IsolatedChatSmoke$Config.class','IsolatedChatSmoke$ScriptedAi.class',
             'IsolatedHttpChatSmoke.class','IsolatedHttpChatSmoke$Config.class','IsolatedHttpChatSmoke$DirectProxy.class'}

class Rejected(ValueError):pass
def need(ok):
    if not ok:raise Rejected('ISOLATED_HTTP_REJECTED')

def execute(run,release,value,sources):
    for name,raw in sources.items():B.write(run/Path(name).name,raw)
    classes=run/'harness-classes';classes.mkdir();(run/'empty-source').mkdir()
    cp=os.pathsep.join([str(release/'classes').replace('\\','/'),
       *(str(release/'dependencies'/d['name']).replace('\\','/') for d in value['dependencies'])])
    compiler=['--release','17','-encoding','UTF-8','-parameters','-proc:none','-sourcepath','empty-source',
              '-classpath',cp,'-d','harness-classes',*[Path(n).name for n in sources]]
    B.write(run/'javac.args',B.argfile(compiler));P.child([str(B.JDK/'bin/javac.exe'),'@javac.args'],run,30)
    compiled=B.hashes(B.tree(classes),C.CAPS['classes'],8*1024*1024);need(set(compiled)==CLASS_NAMES)
    java=['-Xmx512m','-XX:+DisableAttachMechanism','-XX:-UsePerfData','-Djava.awt.headless=true','-classpath',
          str(classes).replace('\\','/')+os.pathsep+cp,'IsolatedHttpChatSmoke','http-result.json']
    B.write(run/'java.args',B.argfile(java));P.child([str(B.JDK/'bin/java.exe'),'@java.args'],run,90)
    C.exact(C._decode(B.read(run/'http-result.json',4096)),EXPECTED)
    need(B.hashes(B.tree(classes),C.CAPS['classes'],8*1024*1024)==compiled);return compiled

def smoke(manifest_sha256,plan_sha256,receipt_sha256,harness_sha256,service_harness_sha256,*,enabled=False):
    need(enabled is True);phase='IDENTITY'
    try:
        for pin in (manifest_sha256,plan_sha256,receipt_sha256,harness_sha256,service_harness_sha256):C.hex_value(pin)
        need(ROOT in B.CHECKOUTS and V.ROOT==ROOT)
        sources={SOURCE:B.read(ROOT/SOURCE),P.SOURCE:B.read(ROOT/P.SOURCE)}
        need(C.sha(sources[SOURCE])==harness_sha256 and C.sha(sources[P.SOURCE])==service_harness_sha256)
        phase='PRE_REVIEW';before=V.review(manifest_sha256,plan_sha256,receipt_sha256,enabled=True)
        phase='PREPARE';release=ROOT/C.planned_location(manifest_sha256)
        value=C._manifest(B.read(release/'manifest.json'),manifest_sha256,B.CHECKOUTS[ROOT]);indexed=P.jar_boundary(release,value)
        parent=B.safe(ROOT/WORK/'runs');parent.mkdir(parents=True,exist_ok=True);B.safe(parent)
        run=parent/uuid.uuid4().hex;run.mkdir()
        try:
            phase='JAVA';compiled=execute(run,release,value,sources)
            need(all(B.read(run/Path(n).name)==raw for n,raw in sources.items()))
        finally:
            prior=phase;phase='POST_REVIEW';after=V.review(manifest_sha256,plan_sha256,receipt_sha256,enabled=True)
            C.exact(before,after);need(all(B.read(ROOT/n)==raw for n,raw in sources.items()));phase=prior
        phase='RESULT'
        result=dict(status='ISOLATED_HTTP_CHAT_SMOKE_ONLY',scope=SCOPE,checkout=B.CHECKOUTS[ROOT],manifestSha256=manifest_sha256,
            planSha256=plan_sha256,receiptSha256=receipt_sha256,harnessSha256=harness_sha256,serviceHarnessSha256=service_harness_sha256,
            launcherSha256=C.sha(B.read(Path(__file__))),boundaryValidatorSha256=C.sha(B.read(Path(P.__file__))),
            run=run.relative_to(ROOT).as_posix(),harnessClasses=compiled,selfOnlyJarIndices=indexed,httpChecks=EXPECTED,
            preReview=before,postReview=after,executionAuthority='NONE',serviceDatabaseAccessed=False,actualExternalCalls=0,
            credentialsPersisted=False,readAuthorized=False,paidExecutionApproved=False,liveReady=False)
        B.write(run/'result.json',C.encode(result));return result
    except Exception as error:
        code='ISOLATED_HTTP_CHILD_TIMEOUT' if str(error)=='ISOLATED_CHAT_CHILD_TIMEOUT' else 'ISOLATED_HTTP_'+phase
        raise Rejected(code) from None

def main():
    print('{"status":"ISOLATED_HTTP_CHAT_DISABLED","actualCalls":0,"liveReady":false}');return 0
if __name__=='__main__':raise SystemExit(main())
