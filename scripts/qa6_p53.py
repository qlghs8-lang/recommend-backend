"""P5-3 offline. python -B scripts/qa6_p53.py P5_DIR P52_DIR NEW_DIR"""
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import isolated_evidence_build as B
from qa6_p4 import read
from qa6_p5 import metrics, pct
from qa6_p52 import rotation


def select(v, w, genres, history, mode, short, raw, prior):
    sql = v['sql']
    band = dict(zip(sql, v['bands']))
    rank = {i: v['bands'][:k].count(band[i]) for k, i in enumerate(sql)}
    top = max(band.values(), default=0)
    hits = {i: genres[i] & w.keys() for i in sql}
    context = history[-(4 if short else 6):]
    prev = context[-1] if context else []
    recent = set(sum(context, []))
    # raw includes ordinary answer slots. prior contains validated personalized rows.
    ga, age = {}, {}
    clock = raw if mode in (0, 3, 4) else prior
    for distance, row in enumerate(reversed(clock), 1):
        for i, saved in row.items():
            for g in hits.get(i, ()) if mode < 2 else saved:
                ga.setdefault(g, distance)
    for distance, row in enumerate(reversed(prior), 1):
        for i in row:
            age.setdefault(i, distance)
    ops = Counter(historyIds=sum(map(len, prior)))
    unseen = len(prior)+1
    lower = [i for i in sql if 0 < band[i] < top]
    due = {g:ga.get(g,len(clock)+1) for g in sorted(w) if ga.get(g,len(clock)+1)>6}

    chosen, events = [], {}
    for slot in range(min(3, len(sql))):
        pool = [i for i in sql if i not in chosen]
        pool = [i for i in pool if i not in prev] or pool
        patch = [i for i in pool if i in lower and hits[i] & due.keys()] if slot == 2 else []
        if patch:
            pool = patch
            ops['patchCandidates'] += len(pool)
            def priority(i):
                return max(due[g] for g in hits[i] & due.keys()), age.get(i, unseen)
            best = max(map(priority, pool))
            pool = [i for i in pool if priority(i) == best]
        highest = max(map(band.get, pool))
        pool = [i for i in pool if band[i] == highest]

        def score(i):
            ops['scores'] += 1
            ops['pairs'] += slot
            red = max((.6 + .2*(len(genres[i] & genres[j])/len(genres[i] | genres[j])) + .2
                       for j in chosen), default=0)
            return .75*(1-.02*rank[i]-(.25 if i in recent else 0)) - .25*red

        pick = max(pool, key=score)
        if patch:
            for g in sorted(hits[pick] & due.keys()):
                events[g] = (pick, sum(g in hits[i] for i in patch))
        chosen.append(pick)
        for g in hits[pick]:
            due.pop(g, None)
    assert len(set(chosen)) == len(chosen) == min(3, len(sql))
    assert set(chosen) <= set(sql)
    if len(set(sql)-set(prev)) >= 3:
        assert not set(chosen).intersection(prev)
    return chosen, events, ops


def run(cases, genres, name, mode, trace, stress=''):
    saved, history, rows, events, costs = [], [], [], [], []
    for t in range(1, 101):
        if stress == 'rooms':
            history, saved = [], []
        key = stress if t > 50 and stress in ('gap', 'B-AC') else name
        if stress == 'drop' and t >= 58:
            key = 'signed'
        c = cases[key]
        v = c['variants']['D' if stress == 'one' else 'D2']
        w = {g:x for g,x in c['weights'].items() if x > 0}
        assert not set(v['sql']) & (set(map(int,c['signals'])) | set(c['blocked']))
        if key == 'explicit':
            assert all('Drama' in genres[i] and 'Action' not in genres[i] for i in v['sql'])
        short = stress == 'short'
        query = 'skip'
        ordinary = ((stress == 'general' and t % 7 == 0) or
                    (stress in ('pause','six') and 8 <= t <= (37 if stress=='pause' else 13)))
        if ordinary or not v['sql']:
            cards, event, ops = [], {}, Counter()
        else:
            raw = saved[-30:] if mode == 0 else saved[-6:]
            prior = raw if mode == 0 else [row for row in saved if row][-30:]
            if saved:
                query = 'public' if mode == 0 else 'valid'
            if mode >= 3 and short and len(saved)>4:
                query = 'full'
            elif mode == 4:
                local = [row for row in raw if row]
                provisional = select(v,w,genres,history,mode,short,raw,local)
                if len(saved)<=6 or not provisional[1]:
                    query, prior = 'skip', local
            cards, event, ops = select(v,w,genres,history,mode,short,raw,prior)
            if mode == 4 and query=='skip':
                assert not event or len(saved)<=6
            if mode==0 and stress!='six':
                assert cards == reference_row(t, name, stress)
        basis = {i:sorted(genres[i] & w.keys()) for i in cards}
        if stress != 'rooms':
            expected = (saved if query=='full' else prior) if query!='skip' else []
            trace.append(dict(query=query, weights=c['weights'], cards=cards,
                              expected=list(reversed(expected))))
        saved.append(basis)
        history.append(cards)
        rows.append(cards)
        events.append(event)
        costs.append(ops)
    result = dict(rows=rows)
    if stress:
        if stress == 'rooms':
            assert all(row == rows[0] for row in rows)
        for g in ('Action', 'Comedy'):
            result[g] = rotation(rows, events, g, genres, 100)
        return result
    for t in (20, 50, 100):
        m = metrics(rows[:t], costs[:t], genres, w, v, c['variants']['A']['sql'])
        for g,d in m['genres'].items():
            d.update(rotation(rows, events, g, genres, t))
            d.update(usePct=pct(d['unique'], d['sql']), peakShare=pct(d['peak'], d['shown']),
                     lossVsR0=sum(g in genres[i] for i in sum(v['rows'][:t], []))-d['shown'])
        result[str(t)] = m
    return result


def reference_row(t, name, stress):
    group = 'boundary' if stress in ('pause','drop') else 'stress'
    return (reference[group][stress] if stress else reference[name])['rows'][t-1]


def controls(cases, genres):
    c = cases['B-CA']
    v = c['variants']['D2']
    w = {g:x for g,x in c['weights'].items() if x>0}
    # The same public work had only a Drama match in the earlier taste snapshot.
    old = [{7:['Drama']}]
    assert 7 in v['sql'] and 'Action' in genres[7] and 'Drama' in genres[7]
    prior = [[7]] + [[] for _ in range(5)]
    raw = old[:1]+[{} for _ in range(5)]
    mapped = select(v,w,genres,prior,0,False,raw,raw)[1]
    saved = select(v,w,genres,prior,3,False,raw,old[:1])[1]
    assert 'Action' not in mapped and 'Action' in saved
    # Isolation policy for a failed optional read: retain SQL and normal MMR, no patch.
    fallback, events, _ = select(v,{},genres,prior,4,False,[],[])
    assert not events and len(fallback)==3 and set(fallback)<=set(v['sql'])
    assert not select(v,{},genres,[],4,False,[],[])[1]
    assert 7 not in cases['signed']['variants']['D2']['sql']
    return dict(mapped=mapped, historical=saved, fallback=fallback)


def main(folder, baseline, destination):
    global reference
    reference = read(baseline,'p52')['S4']
    dest = Path(destination).resolve()
    dest.mkdir()
    traces = {}
    if not __debug__:
        raise RuntimeError('Assertions required')
    data = read(folder, 'diversity')
    genres = {int(k):set(v.split(',')) for k,v in data['genres'].items()}
    cases = read(folder, 'p5-input')
    core = sorted(cases.keys()-{'gap','signed','none'})
    assert len(core) == 13 and len(genres) == 49
    output = {}
    for mode in range(5):
        label = 'T'+str(mode)
        runs = {k:run(cases,genres,k,mode,traces.setdefault(label+'/'+k,[])) for k in sorted(cases)}
        for t in (20, 50, 100):
            counts, union, weak, loss = Counter(), set(), {}, 0
            for k in core:
                m = runs[k][str(t)]
                counts.update(m['counts'])
                union.update(sum(runs[k]['rows'][:t], []))
                w = cases[k]['weights']
                for g,d in m['genres'].items():
                    if w[g] == max(w.values()):
                        loss += d['lossVsR0']
                    elif k != 'explicit':
                        weak[k+'/'+g] = d
            assert len(weak) == 8 and counts['match'] == 39*t
            assert all(runs[k]['rows']==reference[k]['rows'] for k in core)
            summary = dict(counts, union=len(union), repeat=pct(39*t-counts['unique'],39*t),
                           overlap=[pct(counts[str(k)],39*(t-k)) for k in (1,3,5)],
                           missed=sum(not d['shown'] for d in weak.values()), strongLoss=loss,
                           avoidable=sum(d['avoidable'] for d in weak.values()),
                           rotated=sum(d['unique'] > 1 for d in weak.values()))
            runs['total'+str(t)] = summary
            print(mode,t,*[summary[k] for k in ('union','unique','repeat','overlap','missed',
                  'strongLoss','avoidable','rotated','single','scores','pairs','historyIds')])
        runs['stress'] = {}
        for stress in ('one','rooms','general','short','gap','B-AC','drop','pause','six'):
            trace = []
            result = run(cases,genres,'B-CA',mode,trace,stress)
            runs['stress'][stress] = result
            if trace:
                traces[label+'/stress-'+stress] = trace
        output[label] = runs
    output['controls'] = controls(cases,genres)
    payload = dict(genres=data['genres'], traces=traces)
    (dest/'trace.json').write_text(json.dumps(payload),encoding='utf8')
    java(Path(folder).resolve(),dest)
    output['h2'] = read(dest,'history')
    for mode in range(5):
        label = 'T'+str(mode)
        runs = output[label]
        for t in (20,50,100):
            costs = [output['h2'][f'{label}/{k}/{t}'] for k in core]
            runs['total'+str(t)]['history'] = dict(zip(
                ('sql','rows','bytes','bases','excluded','ownerChecks'),map(sum,zip(*costs))))
        stress = runs['stress']
        assert sum(stress['one']['Action']['freq'].values()) <= 14
        assert stress['short']['Action']['avoidable']==0
        after = next(t for t,_,_ in stress['drop']['Action']['patches'] if t>56)
        assert after == (58 if mode<2 else 63)
        assert stress['pause']['Action']['avoidable']==int(mode==0)
        runs['boundary'] = dict(early=int(after-56<7),afterDrop=after,
            afterPause=stress['pause']['Action']['patches'][1],repeat=stress['pause']['Action']['avoidable'])
    (dest/'p53.json').write_text(json.dumps(output,sort_keys=True,indent=1),encoding='utf8')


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
                                str(root/'scripts/java/Qa6P53.java')]),
                     ('java',['-javaagent:'+agent,'-cp',cp,'com.example.recommend.chat.service.Qa6P53'])]:
        arg = dest/(exe+'.args')
        arg.write_bytes(B.argfile([a.replace(chr(92),'/') for a in args]))
        with (dest/(exe+'.log')).open('w') as log:
            subprocess.run([str(B.JDK/('bin/'+exe+'.exe')),'@'+str(arg)],cwd=dest,
                           stdout=log,stderr=log,env=B.environment(),check=True,timeout=300)


if __name__=='__main__':
    main(*sys.argv[1:])

