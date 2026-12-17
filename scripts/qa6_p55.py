"""Offline P5-5. P5 folder, P54 folder, unused destination."""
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
    ref=read(baseline,'p54')
    source=read(baseline,'input')
    for key,steps in source['traces'].items():
        quality=ref['sharedQuality']
        expected=quality['stress'][key[7:]] if key.startswith('stress-') else quality[key]
        assert [step['cards'] for step in steps]==expected['rows']
        assert len(steps)==100
    assert len(source['traces'])==24
    (dest/'input.json').write_text(json.dumps(source),encoding='utf8')
    java(Path(folder).resolve(),dest)
    out=read(dest,'measure')
    for v in range(5):
        for n in (20,50,100):
            core=sorted(cases.keys()-{'gap','signed','none'})
            assert len(core)==13
            costs=[out[f'V{v}/{k}/{n}'] for k in core]
            totals={k:(max if k.startswith('max') else sum)(a[k] for a in costs) for k in costs[0]}
            totals['totalSQL']=totals['owners']+totals['sql']
            totals['bodySQL']=totals['sql']-totals['metaSQL']
            out[f'V{v}/total{n}']=totals
            if v==0:
                for k in ('owners','sql','rows','bytes','bases'):
                    assert totals[k]==ref[f'U4/total{n}'][k]
            assert totals['caps']==totals['post']==0
    out['sharedQuality']=ref['sharedQuality']
    assert out['sat/true/98/4']['cards'][-1]==7
    assert out['size/2001/0']['bytes']==1034670
    for key,a in out.items():
        if not isinstance(a,dict) or not a.get('flags'):
            continue
        assert a['bytes']==a['jsonBytes']+a['csvBytes']+a['flags']+a['metaBytes'], key
        assert a['maxRequest']<=262144 and not a['post'], key
    assert out['clockExact/0/4']['bytes']==262144
    assert out['clockExact/1/4']['pre']==1
    assert out['corrupt/0']['caps']==0 and out['corrupt/0']['excess']>0
    assert out['rejections']['sql']==0
    for n in (0,1,2,4,5,6):
        assert out[f'context/{n}/100']['action']==14
    (dest/'p55.json').write_text(json.dumps(out,sort_keys=True,indent=1),encoding='utf8')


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
                                str(root/'scripts/java/Qa6P53.java'), str(root/'scripts/java/Qa6P54.java'),
                                str(root/'scripts/java/Qa6P55.java')]),
                     ('java',['-javaagent:'+agent,'-cp',cp,'com.example.recommend.chat.service.Qa6P55'])]:
        arg = dest/(exe+'.args')
        arg.write_bytes(B.argfile([a.replace(chr(92),'/') for a in args]))
        with (dest/(exe+'.log')).open('w') as log:
            subprocess.run([str(B.JDK/('bin/'+exe+'.exe')),'@'+str(arg)],cwd=dest,
                           stdout=log,stderr=log,env=B.environment(),check=True,timeout=300)


if __name__=='__main__':
    main(*sys.argv[1:])
