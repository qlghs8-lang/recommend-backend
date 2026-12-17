"""P5-4 offline only. Arguments: P5 folder, P53 folder, unused output path."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import isolated_evidence_build as B
from qa6_p4 import read


def main(folder, baseline, destination):
    if not __debug__:
        raise RuntimeError('Assertions required')
    dest = Path(destination).resolve()
    dest.mkdir()
    cases = read(folder, 'p5-input')
    oracle = read(baseline, 'p53')['T4']
    raw = read(baseline, 'trace')
    traces = {}
    for key, steps in raw['traces'].items():
        if not key.startswith('T4/'):
            continue
        name = key[3:]
        stress = name.removeprefix('stress-') if name.startswith('stress-') else ''
        expected = oracle['stress'][stress] if stress else oracle[name]
        assert [s['cards'] for s in steps] == expected['rows']
        trace = traces[name] = []
        for t, s in enumerate(steps, 1):
            k = 'B-CA' if stress else name
            if stress in ('gap', 'B-AC') and t > 50:
                k = stress
            if stress == 'drop' and t >= 58:
                k = 'signed'
            c = cases[k]
            v = c['variants']['D' if stress == 'one' else 'D2']
            assert s['weights'] == c['weights']
            assert not set(v['sql']) & (set(map(int, c['signals'])) | set(c['blocked']))
            ordinary = (stress == 'general' and t % 7 == 0 or
                        stress in ('pause', 'six') and 8 <= t <= (37 if stress == 'pause' else 13))
            trace.append(dict(cards=s['cards'], query=s['query'], weights=s['weights'],
                              sql=[] if ordinary else v['sql'], bands=v['bands']))
    (dest/'input.json').write_text(json.dumps(dict(genres=raw['genres'], traces=traces)), encoding='utf8')
    java(Path(folder).resolve(), dest)
    out = read(dest, 'measure')
    core = sorted(cases.keys() - {'gap', 'signed', 'none'})
    assert len(core) == 13
    for u in range(5):
        for n in (20, 50, 100):
            costs = [out[f'U{u}/{k}/{n}'] for k in core]
            total = {k: (max if k.startswith('max') else sum)(a[k] for a in costs) for k in costs[0]}
            total['totalSQL'] = total['sql'] + total['owners']
            if u == 0:
                ref = oracle[f'total{n}']['history']
                assert all(total[k] == ref[k] for k in ('sql', 'bytes', 'bases', 'rows'))
            out[f'U{u}/total{n}'] = total
    # T4 counts describe the Python reference, never the Java projection cost.
    out['sharedQuality'] = oracle
    for n in (20, 50, 100):
        del out['sharedQuality'][f'total{n}']['history']
    for n in (0, 1, 2, 4, 5, 6):
        assert out[f'context/{n}/100']['action'] == 14
    assert out['U4/total100']['totalSQL'] <= out['U0/total100']['totalSQL']
    assert out['U4/stress-short/100']['rows'] < out['U0/stress-short/100']['rows']
    assert out['sat/true/30/4']['cards'][-1] == 7
    assert out['sat/true/60/4']['status'] == 'fallback'
    assert out['size/2001/4']['caps'] == out['preflight/2001']['caps'] == 1
    (dest/'p54.json').write_text(json.dumps(out, sort_keys=True, indent=1), encoding='utf8')


def java(folder,dest):
    root = Path(__file__).resolve().parents[1]
    jars = []
    for item in json.loads((root/B.PLAN).read_bytes())['dependencies']:
        jar = B.M2 / item['name']
        if hashlib.sha256(jar.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Dependency mismatch')
        jars.append(str(jar))
    cp = os.pathsep.join([str(dest),str(folder/'classes'),str(root/'src/test/resources'),*jars])
    agent = next(j for j in jars if j.endswith('mockito-core-5.20.0.jar'))
    for exe,args in [('javac',['--release','17','-proc:none','-encoding','UTF-8','-cp',cp,'-d',str(dest),
                                str(root/'scripts/java/Qa6P53.java'), str(root/'scripts/java/Qa6P54.java')]),
                     ('java',['-javaagent:'+agent,'-cp',cp,'com.example.recommend.chat.service.Qa6P54'])]:
        arg = dest/(exe+'.args')
        arg.write_bytes(B.argfile([a.replace(chr(92),'/') for a in args]))
        with (dest/(exe+'.log')).open('w') as log:
            subprocess.run([str(B.JDK/('bin/'+exe+'.exe')),'@'+str(arg)],cwd=dest,
                           stdout=log,stderr=log,env=B.environment(),check=True,timeout=300)


if __name__=='__main__':
    main(*sys.argv[1:])

