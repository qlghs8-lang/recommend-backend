"""Separately pinned DiagnosticSession driver. Disabled by default; never resumes a claimed paid run."""
import argparse
from decimal import Decimal
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import threading
import external_integration_v2_classifier_diagnostics as diagnostics
import external_integration_v2_evidence_adapter as parent

ROOT=parent.ROOT
D=parent.D;B=parent.B;P=parent.P;O=parent.O;require=B.require
SCOPE='EXTERNAL_DIAGNOSTIC_DRIVER_V1'
BASE='target/external-v2-diagnostic-driver-preparation-20261202'
DELEGATE='target/external-v2-approved-execution-20261202'
DELEGATE_MANIFEST_SHA256='88c628ce64bab4b994fb518356fb919a58d8e9814742ed8038d646255da5a126'
OFFLINE='target/external-diagnostic-offline-v1'
FILES=('scripts/external_integration_v2_diagnostic_driver.py','scripts/test_external_integration_v2_diagnostic_driver.py',
       'scripts/external_integration_v2_classifier_diagnostics.py','scripts/test_external_integration_v2_classifier_diagnostics.py',
       'src/test/java/com/example/recommend/chat/config/ExternalDiagnosticDriverTest.java',
       'docs/AI_EXTERNAL_DIAGNOSTIC_DRIVER_2026-12-02.md')


def delegate(root):
    # Verify the historical adapter code before importing it. Its old approval is never consumed.
    require(P.sha(root/DELEGATE/'execution-source-v1.json')==DELEGATE_MANIFEST_SHA256,'DELEGATE_MANIFEST_DRIFT')
    data=P.read_json(root/DELEGATE/'execution-source-v1.json')
    expected={DELEGATE+'/'+n for n in ('entry.py','run-paid.ps1','test_entry.py','user-authorization.json')}
    require(set(data['sourceSha256'])==expected,'DELEGATE_SOURCE_SET')
    for rel,h in data['sourceSha256'].items():require(P.sha(P.inside(root,rel))==h,'DELEGATE_SOURCE_DRIFT')
    spec=importlib.util.spec_from_file_location('diagnostic_readiness_delegate',root/DELEGATE/'entry.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.check(root)
    return module


def compiled(root):
    paths=list((root/'target/test-classes/com/example/recommend/chat/config').glob('ExternalDiagnosticDriverTest*.class'))
    require(any(p.name=='ExternalDiagnosticDriverTest.class' for p in paths),'COMPILED_DIAGNOSTIC_TEST_REQUIRED')
    return {p.relative_to(root).as_posix():P.sha(p) for p in sorted(paths)}


def prior_paid_hashes(root):
    folder=root/B.ledger.LEASE_PATH
    require((folder/'run.lock').is_file(),'STOPPED_PARENT_RUN_REQUIRED')
    return {p.relative_to(folder).as_posix():P.sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def snapshot(root):
    parent.check(root);delegate(root)
    return dict(scope=SCOPE,status='PREPARED_NOT_APPROVED',sourceSha256={p:P.sha(root/p) for p in FILES},
                bytecodeSha256=compiled(root),parentAdapterSha256=P.sha(root/parent.BASE/parent.MANIFEST),
                delegateManifestSha256=P.sha(root/DELEGATE/'execution-source-v1.json'),
                priorPaidSha256=prior_paid_hashes(root),priorReservationUsd='0.29',actualBilling='UNKNOWN',
                paidExecutionApproved=False,liveReady=False)


def prepare(root=ROOT):
    O.OLD.working_only(root);data=snapshot(root);path=root/BASE/'prepared-v1.json'
    if path.exists():require(P.read_json(path)==data,'DIAGNOSTIC_DRIVER_DRIFT_NO_REPIN')
    else:O.write(path,data)
    return data


def check(root):require(P.read_json(root/BASE/'prepared-v1.json')==snapshot(root),'DIAGNOSTIC_DRIVER_DRIFT_NO_REPIN')


def validate_approval(a,root):
    check(root)
    require(isinstance(a,dict) and a.get('scope')==SCOPE
            and a.get('diagnosticDriverManifestSha256')==P.sha(root/BASE/'prepared-v1.json'),'NEW_DIAGNOSTIC_APPROVAL_REQUIRED')
    normalized={k:v for k,v in a.items() if k!='diagnosticDriverManifestSha256'}
    module=delegate(root);normalized['scope']=module.SCOPE
    accounts=module.validate_approval(normalized,root)
    # The prior $0.29 remains unresolved; this preparation contains no new billing reconciliation.
    require(Decimal(a['confirmedSpendUsd'])+Decimal(a['unresolvedReservationsUsd'])>=Decimal('1.23'),
            'PRIOR_UNRESOLVED_RESERVATION_MUST_REMAIN')
    return accounts


def prerequisites(root,approval_path):
    O.OLD.working_only(root)
    return validate_approval(P.read_json(approval_path),root)


def approved_entry(root,approval_path):
    O.OLD.working_only(root)
    # Reject the consumed global slot before approval parsing, provider keys, or journal mutation.
    require(not (O.OLD.CANONICAL/B.ledger.LEASE_PATH).exists(),'EXISTING_GLOBAL_PAID_RUN_NO_RESUME')
    accounts=prerequisites(root,approval_path)
    scenarios=P.read_json(root/O.prepared.review.FIXTURE)['scenarios']
    lease=B.ledger.CanonicalLease(O.OLD.CANONICAL/B.ledger.LEASE_PATH,scenarios)
    B.ledger.durable(lease.directory/'diagnostic-binding.json',dict(scope=SCOPE,approvalSha256=P.sha(approval_path),
                     diagnosticDriverManifestSha256=P.sha(root/BASE/'prepared-v1.json')))
    return launch_paid(root,lease,accounts,approval_path)


def create_session(lease,transport,mode,accounts=None,**kwargs):
    require(mode in {'APPROVED','OFFLINE'},'DIAGNOSTIC_MODE')
    return diagnostics.DiagnosticSession(lease,lease.scenarios,transport,mode,accounts,**kwargs)


def launch_paid(root,lease,accounts,approval_path):
    server=None;worker=None
    try:
        values={n:os.environ.get(n,'') for n in parent.PRIVATE}
        lease.require(all(v.strip() for v in values.values()),'PRIVATE_EXECUTION_CONFIGURATION_REQUIRED')
        session=create_session(lease,B.RemoteTransport(values['OPENAI_API_KEY'],values['APP_TMDB_READACCESSTOKEN']),'APPROVED',accounts)
        session.hello_hook=lambda:prerequisites(root,approval_path)
        server=B.server(session);session.port=server.server_port
        worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
        with (lease.directory/'driver.log').open('x',encoding='utf-8') as log:
            result=subprocess.run([str(root/'mvnw.cmd'),'-o','-q','-Dtest=ExternalIntegrationV2DriverCheck',
                                   '-Dexternal.driver.v2.run=APPROVED_V2','test'],cwd=root,env=parent.child_environment(session),
                                  stdout=log,stderr=subprocess.STDOUT,timeout=960)
        require(result.returncode==0 and lease.index==11 and not lease.stopped and lease.calls=={'CLASSIFY':11,'WEB':5}
                and str(lease.reserved)=='1.37' and lease.current is None and lease.pending is None,'DRIVER_STOPPED_REVIEW_REQUIRED')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW',calls=lease.calls,reservedUsd=str(lease.reserved),humanReview='PENDING',actualBilling='UNKNOWN')
    except Exception:
        lease.stopped=True;lease.event('DRIVER_STOPPED_REVIEW_REQUIRED',{'reason':'DETAILS_WITHHELD_NO_RESUME'})
        raise P.PreparationError('DRIVER_STOPPED_REVIEW_REQUIRED') from None
    finally:
        if server:server.shutdown();server.server_close()
        if worker:worker.join(timeout=5)


class SyntheticTransport(D.SyntheticTransport):
    def __init__(self,reject_a3):self.reject_a3=reject_a3
    def request(self,kind,path,body,timeout):
        if self.reject_a3 and kind=='SDK' and self.session.lease.current['id']=='A3' and 'tools' not in B.decode(body):
            plan=json.loads(D.fake_classification(self.session.lease.current));plan['composition']['requests'][0]['referenceTurn']=2
            return D.envelope(json.dumps(plan))
        return super().request(kind,path,body,timeout)


def offline_bridge(folder,reject_a3=False):
    folder=folder.resolve();base=(ROOT/OFFLINE).resolve()
    require(folder!=base and folder.is_relative_to(base),'OFFLINE_DIAGNOSTIC_FOLDER_REQUIRED')
    scenarios=P.read_json(ROOT/O.prepared.review.FIXTURE)['scenarios'];clock=[0.0]
    lease=B.ledger.CanonicalLease(folder,scenarios,lambda:clock[0]);transport=SyntheticTransport(reject_a3)
    session=create_session(lease,transport,'OFFLINE',advance=lambda n:clock.__setitem__(0,clock[0]+n));transport.session=session
    server=B.server(session)
    # Synthetic ephemeral credential is captured only by the Java test process, not Maven logs.
    print(json.dumps(dict(uri='http://127.0.0.1:'+str(server.server_port),credential=session.secret)),flush=True)
    try:server.serve_forever()
    finally:server.server_close()


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group()
    g.add_argument('--prepare',action='store_true');g.add_argument('--check',action='store_true')
    g.add_argument('--approved-entry',type=Path);g.add_argument('--offline-bridge',type=Path);g.add_argument('--live',action='store_true')
    p.add_argument('--synthetic-a3-rejection',action='store_true');a=p.parse_args(argv)
    try:
        require(not a.live,'NO_IMPLICIT_PAID_EXECUTION')
        require(not a.synthetic_a3_rejection or a.offline_bridge is not None,'SYNTHETIC_SWITCH_OFFLINE_ONLY')
        if a.offline_bridge:offline_bridge(a.offline_bridge,a.synthetic_a3_rejection);return 0
        if a.prepare:prepare();result=dict(status='DIAGNOSTIC_DRIVER_PREPARED_NOT_APPROVED')
        elif a.check:check(ROOT);result=dict(status='DIAGNOSTIC_DRIVER_PINS_UNCHANGED')
        elif a.approved_entry:result=approved_entry(ROOT,a.approved_entry)
        else:result=dict(status='DISABLED_NO_KEY_READ_NO_REQUESTS',openAiCalls=0,newReservations=0)
        print(json.dumps(result));return 0
    except (P.PreparationError,OSError,ValueError,KeyError,TypeError):
        print('{"status":"DIAGNOSTIC_DRIVER_BLOCKED_NO_RETRY_DETAILS_WITHHELD"}');return 2


if __name__=='__main__':raise SystemExit(main())
