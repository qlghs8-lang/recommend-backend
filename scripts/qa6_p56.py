"""P5-6 isolated replay. Arguments: fresh P5, P55 and unused output directories."""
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
    source = read(baseline, 'input')
    ref = read(baseline, 'p55')
    core = sorted(read(folder, 'p5-input').keys()-{'gap','signed','none'})
    assert len(core)==13 and len(source['traces'])==24
    for key, steps in source['traces'].items():
        quality = ref['sharedQuality']
        expected = quality['stress'][key[7:]] if key.startswith('stress-') else quality[key]
        assert len(steps)==100 and [s['cards'] for s in steps]==expected['rows']
    (dest/'input.json').write_text(json.dumps(source),encoding='utf8')
    java(Path(folder).resolve(), dest)
    out = read(dest,'measure')
    for key in source['traces']:
        prepare, gate, sql = out['sql/'+key]
        cost = out[key+'/100']
        assert (prepare,gate)==(600,100)
        assert sql==prepare+gate+4*cost['owners']+cost['sql']
        assert cost==ref['V4/'+key+'/100']
    for n in (20,50,100):
        costs = [out[f'{k}/{n}'] for k in core]
        totals = {k:(max if k.startswith('max') else sum)(a[k] for a in costs) for k in costs[0]}
        for k,val in totals.items():
            assert val==ref[f'V4/total{n}'][k], (k,val)
        out[f'total{n}']=totals
    out['sharedQuality']=ref['sharedQuality']
    (dest/'p56.json').write_text(json.dumps(out,sort_keys=True,indent=1),encoding='utf8')


def java(folder,dest):
    root = Path(__file__).resolve().parents[1]
    # Instrument only the temporary H2 projection. Keep the original paging, CASE,
    # ownership filters, Hibernate binding and getResultList execution.
    src = (root/'scripts/java/Qa6P55.java').read_text(encoding='utf8')
    anchor = 'var q=em.createNativeQuery(sql)'
    assert src.count(anchor)==1
    src = src.replace(anchor, '''if (fault<=-11 && -fault-10==a.pages+1) {
            sql=sql.replace("cast(doc as varchar)", "cast(doc as varchar) || "+
                "(select cast(sum(mod(x,97)) as varchar) from system_range(1,500000000))");
            ms=Math.min(ms,1000);
        }
        '''+anchor)
    (dest/'Qa6P55.java').write_text(src,encoding='utf8')
    jars = []
    for item in json.loads((root/B.PLAN).read_bytes())['dependencies']:
        jar = B.M2 / item['name']
        if hashlib.sha256(jar.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Dependency mismatch')
        jars.append(str(jar))
    cp = os.pathsep.join([str(dest),str(folder/'classes'),str(root/'src/test/resources'),*jars])
    agent = next(j for j in jars if j.endswith('mockito-core-5.20.0.jar'))
    files = [str(root/f'scripts/java/Qa6P{i}.java') for i in (53,54,56)]
    for exe,args in [('javac',['--release','17','-proc:none','-encoding','UTF-8','-cp',cp,'-d',str(dest),
                                *files,str(dest/'Qa6P55.java')]),
                     ('java',['-javaagent:'+agent,'-cp',cp,'com.example.recommend.chat.service.Qa6P56'])]:
        arg = dest/(exe+'.args')
        arg.write_bytes(B.argfile([a.replace(chr(92),'/') for a in args]))
        with (dest/(exe+'.log')).open('w') as log:
            subprocess.run([str(B.JDK/('bin/'+exe+'.exe')),'@'+str(arg)],cwd=dest,
                           stdout=log,stderr=log,env=B.environment(),check=True,timeout=420)


if __name__=='__main__':
    main(*sys.argv[1:])
