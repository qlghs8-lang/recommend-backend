"""Bounded closeout: at most two reviewed waves, two public-work requests each, no replay."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from catalog_pool import CatalogError, LocalCatalog, ROOT, write_json
from tmdb_readiness import read_public
import ott_live_readiness as prior

BASE='target/quality-closeout-20261201'
MARKER='WEB_ACTIVATION_CLOSEOUT_V1'
CHECK='src/test/java/com/example/recommend/chat/config/WebActivationCheck.java'


def sha(path):
    return prior.sha(path)


def prepare(wave,db=None):
    if wave not in (1,2):raise CatalogError('Only two fixed closeout waves are authorized; at most four requests / $0.40 internal reservations.')
    if os.environ.get('AI_MODEL')!=prior.MODEL:raise CatalogError('Configured model changed; no implicit switch.')
    if not set(prior.DOMAINS).issubset(os.environ.get('APP_AI_WEBSEARCHALLOWEDDOMAINS','').split(',')):
        raise CatalogError('Reviewed OTT domains are unavailable.')
    preservedPath=ROOT/BASE/'preserved-artifacts.json'
    try:
        preserved=json.loads(preservedPath.read_text(encoding='utf-8'))
        policyPath=ROOT/'src/test/resources/chat/semantic-boundary-observed-v1.json'
        policy=json.loads(policyPath.read_text(encoding='utf-8'))
        preserved.update(policy['inputsSha256']);preserved.update(policy['paidSha256'])
        if any(sha(ROOT/rel)!=h for rel,h in preserved.items()):raise CatalogError('Historical evidence changed.')
        original=json.loads((ROOT/prior.BASE/'prepared-v1/plan.json').read_text(encoding='utf-8'))
        if wave==2:
            previous=ROOT/BASE/'wave-1/run-v1/verification.json'
            if not previous.exists() or json.loads(previous.read_text(encoding='utf-8')).get('status') not in ('PASS','STOPPED_REVIEW_REQUIRED'):
                raise CatalogError('Wave 1 must have a terminal reviewed receipt before wave 2.')
            preserved.update({p.relative_to(ROOT).as_posix():sha(p) for p in (ROOT/BASE/'wave-1').rglob('*') if p.is_file()})
        works=read_public(db or LocalCatalog(),[w['content_id'] for w in original['works']])
        if works!=original['works']:raise CatalogError('The same public snapshots are required; no replacement titles.')
    except (OSError,ValueError,KeyError,TypeError):raise CatalogError('Closeout evidence unavailable; no request, raw details withheld.') from None
    pins=prior.PINS+[CHECK,'scripts/web_activation_check.py','scripts/check_web_activation.ps1',
                     'src/main/java/com/example/recommend/chat/client/OfficialTitlePageVerifier.java']
    plan=dict(protocol=MARKER,wave=wave,model=prior.MODEL,works=works,domains=prior.DOMAINS,maxRequests=2,
              maxTotalNewRequests=4,reservationPerAttemptUsd='0.10',waveReservationCapUsd='0.20',allWavesCapUsd='0.40',
              maxOutputTokens=800,timeoutSeconds=20,automaticRetries=0,enableBackend=False,
              actualBilling='UNKNOWN',historicalSha256=preserved,sourceSha256={rel:sha(ROOT/rel) for rel in pins})
    folder=ROOT/BASE/f'wave-{wave}';folder.mkdir(parents=True,exist_ok=True);path=folder/'plan.json'
    if path.exists():
        if json.loads(path.read_text(encoding='utf-8'))!=plan:raise CatalogError('Closeout plan changed; preserve the fixed wave instead of repinning.')
    else:write_json(path,plan)
    return folder,plan


def execute(folder,plan,db=None,process=subprocess.run):
    if ROOT.resolve()!=prior.LIVE_ROOT:raise CatalogError('Paid dispatch is restricted to the working checkout.')
    if not os.environ.get('OTT_PILOT_API_KEY','').strip():raise CatalogError('Server key unavailable; never paste it in chat.')
    if plan['protocol']!=MARKER or plan['wave'] not in (1,2) or plan['maxRequests']!=2 or plan['allWavesCapUsd']!='0.40':
        raise CatalogError('Closeout bounds changed.')
    if folder.resolve()!=(ROOT/BASE/f"wave-{plan['wave']}").resolve():raise CatalogError('Unexpected wave folder.')
    if json.loads((folder/'plan.json').read_text(encoding='utf-8'))!=plan:raise CatalogError('Fixed plan changed.')
    if any(sha(ROOT/rel)!=h for field in ['sourceSha256','historicalSha256'] for rel,h in plan[field].items()):
        raise CatalogError('Pinned inputs changed; no dispatch.')
    try:
        with (folder/'run.lock').open('x',encoding='utf-8') as lock:
            lock.write(sha(folder/'plan.json'));lock.flush();os.fsync(lock.fileno())
    except FileExistsError:raise CatalogError('Wave already started; no replay or automatic retry.') from None
    run=folder/'run-v1';run.mkdir(exist_ok=True)
    result=dict(status='STARTED',wave=plan['wave'],planSha256=sha(folder/'plan.json'),actualBilling='UNKNOWN',
                serviceDatabaseWrites=0,historicalEvalCalls=0,activationChanged=False)
    write_json(run/'verification.json',result)
    env={**os.environ,'OTT_PILOT_RUN':MARKER,'OTT_PILOT_FOLDER':str(folder.resolve())}
    try:
        with (run/'maven.log').open('w',encoding='utf-8') as log:
            p=process([str(ROOT/'mvnw.cmd'),'-o','-q','-Dtest=WebActivationCheck','test'],cwd=ROOT,env=env,
                      stdout=log,stderr=subprocess.STDOUT,timeout=150)
        report=json.loads((run/'report.json').read_text(encoding='utf-8'));result['reportStatus']=report['status'];result['attempts']=report['attempts']
        result['catalogUnchanged']=read_public(db or LocalCatalog(),[w['content_id'] for w in plan['works']])==plan['works']
        result['historyUnchanged']=all(sha(ROOT/rel)==h for rel,h in plan['historicalSha256'].items())
        result['status']='PASS' if p.returncode==0 and report['status']=='PASS' and result['catalogUnchanged'] and result['historyUnchanged'] else 'STOPPED_REVIEW_REQUIRED'
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired,CatalogError):result['status']='NOT_COMPLETED_REVIEW_REQUIRED'
    finally:write_json(run/'verification.json',result)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--wave',type=int,choices=[1,2],default=1);parser.add_argument('--run',action='store_true')
    args=parser.parse_args()
    try:
        folder,plan=prepare(args.wave)
        if not args.run:print(json.dumps(dict(status='PREPARED',wave=args.wave,maxRequests=2,allWavesCapUsd='0.40')));return 0
        r=execute(folder,plan);print(json.dumps(dict(status=r['status'],wave=args.wave,actualBilling='UNKNOWN')));return 0 if r['status']=='PASS' else 1
    except CatalogError as error:print(str(error));return 1


if __name__=='__main__':raise SystemExit(main())
