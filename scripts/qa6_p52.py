"""Offline only: python -B scripts/qa6_p52.py P5_RUN NEW_OUTPUT_DIR (after qa6_p5.py)."""
from collections import Counter
import json
from pathlib import Path
import sys

from qa6_p4 import read
from qa6_p5 import metrics, pct


def select(v, w, genres, history, mode, short):
    sql = v['sql']
    band = dict(zip(sql, v['bands']))
    rank = {i: v['bands'][:k].count(band[i]) for k, i in enumerate(sql)}
    top = max(band.values(), default=0)
    hits = {i: genres[i] & w.keys() for i in sql}
    context = history[-(4 if short else 6):]
    prev = context[-1] if context else []
    recent = set(sum(context, []))
    memory = history[-30:] if mode == 'S4' else context
    ops = Counter(historyIds=sum(map(len, memory)))
    age = {}
    ga = {}
    for distance, row in enumerate(reversed(memory), 1):
        for i in row[:5]:
            age.setdefault(i, distance)
            for g in hits.get(i, ()):
                ga.setdefault(g, distance)
    unseen = len(memory)+1
    lower = [i for i in sql if 0 < band[i] < top]
    due = {}
    for g in sorted(w):
        window = 5 if mode in ('S1', 'S2', 'S3') else 6
        if mode in ('S2', 'S3') and sum(g in hits[i] for i in lower) == 1:
            window = 6
        if ga.get(g, unseen) > window:
            due[g] = ga.get(g, unseen)

    chosen, events = [], {}
    for slot in range(min(3, len(sql))):
        pool = [i for i in sql if i not in chosen]
        pool = [i for i in pool if i not in prev] or pool
        patch = [i for i in pool if i in lower and hits[i] & due.keys()] if slot == 2 else []
        if patch:
            pool = patch
            ops['patchCandidates'] += len(pool)
            if mode == 'S2':
                pool = [i for i in pool if i not in recent] or pool
            if mode in ('S3', 'S4'):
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

        pick = pool[(len(history)//7) % len(pool)] if patch and mode == 'S5' else max(pool, key=score)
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


def rotation(rows, events, g, genres, turns):
    freq, last, gaps = Counter(), {}, Counter()
    patches = []
    for t, row in enumerate(rows[:turns], 1):
        for i in row:
            if g in genres[i]:
                freq[i] += 1
                if i in last:
                    gaps[t-last[i]] += 1
                last[i] = t
        if g in events[t-1]:
            patches.append((t, *events[t-1][g]))
    repeats = [b for a,b in zip(patches, patches[1:]) if a[1] == b[1]]
    return dict(freq=freq, intervals=gaps, patches=patches, repeats=len(repeats),
                repeatPct=pct(len(repeats), len(patches)-1) if patches else None,
                avoidable=sum(n > 1 for _,_,n in repeats))


def run(cases, genres, name, mode, stress=''):
    history, rows, events, costs = [], [], [], []
    for t in range(1, 101):
        if stress == 'rooms':
            history = []
        key = stress if t > 50 and stress in ('gap', 'B-AC') else name
        if stress == 'drop' and t >= 58:
            key = 'signed'
        c = cases[key]
        v = c['variants']['D' if stress == 'one' else 'D2']
        w = {g:x for g,x in c['weights'].items() if x > 0}
        assert not set(v['sql']) & (set(map(int,c['signals'])) | set(c['blocked']))
        if key == 'explicit':
            assert all('Drama' in genres[i] and 'Action' not in genres[i] for i in v['sql'])
        if (stress == 'general' and t % 7 == 0) or (stress == 'pause' and 8 <= t <= 37):
            cards, event, ops = [], {}, Counter()
        else:
            cards, event, ops = select(v, w, genres, history, mode, stress == 'short')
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


def main(folder, destination):
    if not __debug__:
        raise RuntimeError('Assertions required')
    data = read(folder, 'diversity')
    genres = {int(k):set(v.split(',')) for k,v in data['genres'].items()}
    cases = read(folder, 'p5-input')
    ref = read(folder, 'p5')['D2-R4']
    core = sorted(cases.keys()-{'gap','signed','none'})
    assert len(core) == 13 and len(genres) == 49
    output = {}
    for mode in ('S0','S1','S2','S3','S4','S5'):
        runs = {k:run(cases, genres, k, mode) for k in cases}
        if mode == 'S0':
            for k in cases:
                assert runs[k]['rows'] == ref[k]['rows'], k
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
            summary = dict(counts, union=len(union), repeat=pct(39*t-counts['unique'],39*t),
                           overlap=[pct(counts[str(k)],39*(t-k)) for k in (1,3,5)],
                           missed=sum(not d['shown'] for d in weak.values()), strongLoss=loss,
                           avoidable=sum(d['avoidable'] for d in weak.values()),
                           rotated=sum(d['unique'] > 1 for d in weak.values()))
            runs['total'+str(t)] = summary
            print(mode,t,*[summary[k] for k in ('union','unique','repeat','overlap','missed',
                  'strongLoss','avoidable','rotated','single','scores','pairs','historyIds')])
        runs['stress'] = {s:run(cases,genres,'B-CA',mode,s)
                          for s in ('one','rooms','general','short','gap','B-AC')}
        # Boundary probes added after the fixed comparison, without tuning.
        runs['boundary'] = {s:run(cases,genres,'B-CA',mode,s) for s in ('drop','pause')}
        output[mode] = runs
    Path(destination).mkdir()
    with (Path(destination)/'p52.json').open('x', encoding='utf8') as f:
        json.dump(output, f, indent=1)


if __name__ == '__main__':
    main(*sys.argv[1:])
