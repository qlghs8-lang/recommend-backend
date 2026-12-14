"""Opt-in F06: capture the isolated fake-AI HTTP product and compare fixed captures in Promptfoo.
No live-provider mode, production URL, credential input, LLM judge or automatic paid replay exists.
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import check_chat_streams as S
import isolated_evidence_build as B

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'scripts/evaluation/promptfoo'
CORPUS = ASSETS / 'cases.json'
JAVA = ROOT / 'scripts/java/ChatComparisonCapture.java'

def sha(data): return hashlib.sha256(data).hexdigest()
def write(path, value): path.write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def runtime(tool_root):
    tool_root = Path(tool_root).resolve()
    if (tool_root/'package-lock.json').read_bytes() != (ASSETS/'package-lock.json').read_bytes():
        raise ValueError('TOOL_LOCK_MISMATCH')
    node = tool_root/'node_modules/node/bin/node.exe'
    cli = tool_root/'node_modules/promptfoo/dist/src/entrypoint.js'
    package = json.loads((tool_root/'node_modules/promptfoo/package.json').read_text())
    if package['version'] != '0.127.0' or not node.is_file() or not cli.is_file(): raise ValueError('PINNED_TOOL_REQUIRED')
    if subprocess.check_output([str(node),'--version'],env=B.environment(),timeout=15,text=True).strip()!='v24.15.0':
        raise ValueError('PINNED_NODE_REQUIRED')
    return node,cli

def checked_product(product):
    if not product.is_relative_to(ROOT/'target'): raise ValueError('PRODUCT_PATH')
    result=json.loads((product/'result.json').read_text())
    if result['status']!='PASS' or any(sha((ROOT/p).read_bytes())!=h for p,h in result['inputHashes'].items()):
        raise ValueError('STALE_PRODUCT_CHECK')
    return result

def run(tool_root=None, baseline=None, product_check=None):
    tool_root = Path(tool_root).resolve() if tool_root else ASSETS
    runtime(tool_root)
    assets = [JAVA, Path(__file__).resolve(), *[ASSETS/n for n in ('cases.json','package.json','package-lock.json','replay.cjs','assertion.js','network-off.cjs')]]
    pins = {str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in assets}
    # Reuse the current source compiler, dependency integrity checks and fixed product/security regressions.
    product = Path(product_check).resolve() if product_check else S.run()
    product_result=checked_product(product)
    output = ROOT/'target/chat-comparison-20261211/runs'/uuid.uuid4().hex
    output.mkdir(parents=True)
    plan = json.loads((ROOT/B.PLAN).read_text())
    if any(sha((B.M2/d['name']).read_bytes())!=d['sha256'] for d in plan['dependencies']): raise ValueError('DEPENDENCY_CHANGED')
    cp = os.pathsep.join([str(product/'classes'), str(ROOT/'src/test/resources'), *[str(B.M2/d['name']) for d in plan['dependencies']]])
    classes=output/'classes';classes.mkdir()
    def java(stage,args):
        argfile=output/(stage+'.args');argfile.write_bytes(B.argfile([str(a).replace('\\','/') for a in args]))
        with (output/(stage+'.log')).open('w',encoding='utf-8') as log:
            result=subprocess.run([str(B.JDK/('bin/javac.exe' if stage=='compile' else 'bin/java.exe')),'@'+str(argfile)],cwd=output,env=B.environment(),stdout=log,stderr=log,timeout=180)
        if result.returncode: raise RuntimeError(f'{stage} failed: {output}')
    java('compile',['--release','17','-encoding','UTF-8','-cp',cp,'-d',classes,JAVA])
    java('capture',['-cp',str(classes)+os.pathsep+cp,'ChatComparisonCapture',CORPUS,output/'capture.json'])
    corpus=json.loads(CORPUS.read_text(encoding='utf-8'));capture=json.loads((output/'capture.json').read_text(encoding='utf-8'))
    if capture['origin']!='H2_FAKE_AI_HTTP' or capture['externalCalls']!=0: raise ValueError('CAPTURE_ORIGIN')
    product_result=json.loads((product/'result.json').read_text())
    pins.update(product_result['inputHashes'])
    if any(sha((ROOT/p).read_bytes())!=h for p,h in pins.items()): raise ValueError('INPUT_CHANGED')
    packet=dict(version=1,origin=capture['origin'],semanticQuality='UNJUDGED',externalCalls=0,
                corpusSha256=sha(CORPUS.read_bytes()),capture='capture.json',captureSha256=sha((output/'capture.json').read_bytes()),inputHashes=pins)
    write(output/'packet.json',packet)
    return evaluate(output/'packet.json', output, tool_root, baseline, product)


def evaluate(capture_packet, output, tool_root, baseline=None, product=None):
    corpus=json.loads(CORPUS.read_text(encoding='utf-8'))
    packet=json.loads(capture_packet.read_text(encoding='utf-8'))
    if packet['origin']!='H2_FAKE_AI_HTTP' or packet['corpusSha256']!=sha(CORPUS.read_bytes()) or packet['capture']!=Path(packet['capture']).name:
        raise ValueError('PACKET_BINDING')
    raw=(capture_packet.parent/packet['capture']).read_bytes()
    if sha(raw)!=packet['captureSha256']: raise ValueError('CAPTURE_HASH')
    capture=json.loads(raw)
    node,cli=runtime(tool_root)
    pins={str(p.relative_to(ROOT)):sha(p.read_bytes()) for p in [Path(__file__).resolve(),*[ASSETS/n for n in ('cases.json','package-lock.json','replay.cjs','assertion.js','network-off.cjs')]]}
    baseline=Path(baseline).resolve() if baseline else capture_packet
    baseline_packet=json.loads(baseline.read_text(encoding='utf-8'))
    baseline_raw=(baseline.parent/baseline_packet['capture']).read_bytes() if baseline_packet['capture']==Path(baseline_packet['capture']).name else b''
    if baseline_packet['corpusSha256']!=packet['corpusSha256'] or sha(baseline_raw)!=baseline_packet['captureSha256']:
        raise ValueError('BASELINE_BINDING')
    baseline_capture=json.loads(baseline_raw)
    if baseline_capture['catalog']!=capture['catalog']:raise ValueError('CATALOG_MISMATCH')
    providers=[dict(id='file://'+str(ASSETS/'replay.cjs').replace('\\','/'),config=dict(packet=str(p),corpus=str(CORPUS),label=label))
               for p,label in ((baseline,'A_CAPTURE'),(capture_packet,'B_CAPTURE'))]
    tests=[dict(description=c['id'],vars=dict(caseId=c['id'],expected=[t['expect'] for t in c['turns']])) for c in corpus['cases']]
    # Promptfoo's external assertion syntax uses ':' to select a named function.
    # Relative paths avoid interpreting a Windows drive letter as that separator.
    assertion_path=os.path.relpath(ASSETS/'assertion.js',output).replace('\\','/')
    assertions=[dict(type='javascript',value='file://'+assertion_path,config=dict(metric=m),metric=m)
                for m in ('grounding','conditions','clarification','persistence')]
    write(output/'promptfooconfig.json',dict(description='F06 fixed public captures; semantic quality UNJUDGED',prompts=['{{caseId}}'],providers=providers,tests=tests,
          defaultTest={'assert':assertions}))
    env=B.environment();env.update(PROMPTFOO_DISABLE_TELEMETRY='1',PROMPTFOO_DISABLE_UPDATE_CHECK='1',PROMPTFOO_CONFIG_DIR=str(output/'promptfoo-home'),
                                  PROMPTFOO_DISABLE_REMOTE_GENERATION='1',CI='1',PATH=str(node.parent))
    (output/'empty.env').write_text('',encoding='utf-8')
    command=[str(node),'--require',str(ASSETS/'network-off.cjs'),str(cli),'eval','-c',str(output/'promptfooconfig.json'),
             '--env-file',str(output/'empty.env'),'--safe-mode','--no-share','--no-cache','--no-write','--no-progress-bar','--no-table','--max-concurrency','1','-o',str(output/'comparison.json'),'-o',str(output/'comparison.html')]
    with (output/'promptfoo.log').open('w',encoding='utf-8') as log:
        result=subprocess.run(command,cwd=output,env=env,stdout=log,stderr=log,timeout=180)
    if result.returncode not in (0,100): raise RuntimeError(f'Promptfoo failed: {output}')
    report=json.loads((output/'comparison.json').read_text(encoding='utf-8'))
    stats=report['results']['stats']
    if stats.get('errors',0) or stats['successes']+stats['failures']!=80: raise ValueError('EVALUATION_INCOMPLETE')
    observations=[]
    for label,data in (('A_CAPTURE',baseline_capture),('B_CAPTURE',capture)):
        for case in data['cases']:
            previous=[]
            for index,t in enumerate(case['turns']):
                answer=t['reply']['messages'][1];ids=[c['id'] for c in answer['contents']]
                observations.append(dict(caseId=case['id'],turn=index+1,capture=label,question=t['question'],answer=answer['text'],contentIds=ids,
                    characters=len(answer['text']),latencyMs=t['latencyMs'],
                    repeatedIds=sorted(set(ids)&set(previous)),repeatedAnswer=index>0 and answer['text']==case['turns'][index-1]['reply']['messages'][1]['text'],
                    relevance='PENDING_USER',style='PENDING_USER',spoilers='PENDING_USER'))
                previous.extend(ids)
    write(output/'observations.json',observations)
    with (output/'human-review.csv').open('w',newline='',encoding='utf-8-sig') as file:
        writer=csv.writer(file);writer.writerow(['caseId','turn','capture','question','answer','contentIds','relevance','style','spoilers','notes'])
        for row in observations:writer.writerow([row['caseId'],row['turn'],row['capture'],row['question'],row['answer'],json.dumps(row['contentIds']),'','','',''])
    if any(sha((ROOT/p).read_bytes())!=h for p,h in pins.items()): raise ValueError('INPUT_CHANGED')
    summary=dict(status='CONTRACT_FAILURES' if stats['failures'] else 'OFFLINE_CONNECTOR_PASS',comparisonKind='SAME_CAPTURE_SMOKE' if baseline==capture_packet else 'FIXED_CAPTURE_COMPARISON',
        cases=40,turns=60,providerCaseChecks=80,httpRequests=capture['httpRequests'],semanticQuality='UNJUDGED',humanReview='PENDING_USER',
        actualModelCalls=0,serviceDatabaseAccessed=False,executionAuthority='NONE',productChecks=str(product) if product else None,promptfooVersion='0.127.0',
        capturePackets={'A_CAPTURE':str(baseline),'B_CAPTURE':str(capture_packet)},stats=stats)
    write(output/'result.json',summary);print(json.dumps(summary));print('Comparison results:',output)
    if stats['failures']:raise RuntimeError(f'CONTRACT_FAILURES; reports retained: {output}')
    return output

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run-offline',action='store_true');parser.add_argument('--tool-root');parser.add_argument('--baseline');parser.add_argument('--product-check');parser.add_argument('--replay-packet')
    args=parser.parse_args()
    if not args.run_offline: print('CHAT_COMPARISON_DISABLED')
    elif args.replay_packet:
        output=ROOT/'target/chat-comparison-20261211/runs'/uuid.uuid4().hex;output.mkdir(parents=True)
        evaluate(Path(args.replay_packet).resolve(),output,Path(args.tool_root).resolve() if args.tool_root else ASSETS,args.baseline)
    else: run(args.tool_root,args.baseline,args.product_check)
