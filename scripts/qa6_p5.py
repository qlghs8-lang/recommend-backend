"""Offline P5. python -B scripts/qa6_p5.py P5_DIR P4_DIR"""
from collections import Counter
import json
from pathlib import Path
import sys
from qa6_p4 import read


def pct(x, n):
    return round(100*x/n, 3) if n else None


def simulate(v, w, genres, mode):
    sql = v['sql']
    band = dict(zip(sql, v['bands']))
    rank = {i: v['bands'][:k].count(band[i]) for k, i in enumerate(sql)}
    # All P4 titles reduce to the same token and all plots are identical.
    def similarity(i, j):
        a, b = genres[i], genres[j]
        return .6 + .2*(len(a & b)/len(a | b)) + .2

    hits = {i: sorted(genres[i] & w.keys()) for i in sql}
    top = max(band.values(), default=0)
    rows, costs = [], []
    for turn in range(100):
        prev = rows[-1] if rows else []
        recent = sum(rows[-6:], [])
        window = 3 if mode == 'R1' else 6
        missing = set(w) if turn >= window else set()
        for i in sum(rows[-window:], []):
            missing.difference_update(hits[i])
        deficit = Counter()
        if mode.startswith('R2'):
            history = sum(rows, []) if mode == 'R2full' else recent
            for g in w:
                actual = sum(1/len(hits[i]) for i in history if g in hits[i])
                deficit[g] = max(0, w[g]/sum(w.values()) - actual/max(1, len(history)))
        chosen = []
        ops = Counter()
        for slot in range(min(3, len(sql))):
            pool = [i for i in sql if i not in chosen]
            if mode != 'R0':
                pool = [i for i in pool if i not in prev] or pool
            if mode in ('R0', 'R1', 'R4'):
                if slot == 2 and mode != 'R0':
                    patch = [i for i in pool if 0 < band[i] < top and missing.intersection(hits[i])]
                    pool = patch or pool
                highest = max(map(band.get, pool))
                pool = [i for i in pool if band[i] == highest]
                pool = [i for i in pool if i not in prev] or pool
            else:
                if any(band[i] < top for i in chosen):
                    pool = [i for i in pool if band[i] == top] or pool
                pool = [i for i in pool if band[i] > 0] or pool

            def score(i):
                ops['scores'] += 1
                ops['pairs'] += slot
                red = max((similarity(i, j) for j in chosen), default=0)
                base = .75*(1-.02*rank[i]-(.25 if i in recent else 0)) - .25*red
                if mode in ('R0', 'R1', 'R4'):
                    return base
                bonus = sum(deficit[g] for g in hits[i])/max(1, len(hits[i]))
                return base - .08*(top-band[i]) + .30*bonus

            best = max(pool, key=score)
            chosen.append(best)
            missing.difference_update(hits[best])
        assert len(set(chosen)) == len(chosen)
        if len(set(sql)-set(prev)) >= 3:
            assert not set(chosen).intersection(prev), (mode, turn, chosen, prev)
        rows.append(chosen)
        costs.append(ops)
    if mode == 'R0':
        assert rows == v['rows'], (sql, next((t, a, b) for t, (a,b) in enumerate(zip(rows,v['rows'])) if a != b))
    return rows, costs


def metrics(rows, costs, genres, w, v, original):
    cards = sum(rows, [])
    n = len(cards)
    sql = v['sql']
    assert set(cards) <= set(sql)
    hits = {i: genres[i] & w.keys() for i in sql}
    by = {}
    for g in w:
        ids = [i for i in cards if g in hits[i]]
        solo = [i for i in ids if len(hits[i]) == 1]
        times = [t for t,row in enumerate(rows,1) if any(g in hits[i] for i in row)]
        split = sum(1/len(hits[i]) for i in ids)
        by[g] = dict(sql=sum(g in hits[i] for i in sql), shown=len(ids), share=pct(len(ids),n),
            first=times[0] if times else None, maxGap=max(b-a-1 for a,b in zip([0]+times,times+[len(rows)+1])),
            solo=len(solo), soloUnique=len(set(solo)), indirect=pct(len(ids)-len(solo),len(ids)),
            split=split, splitShare=pct(split,n), errorPP=pct(split-n*w[g]/sum(w.values()),n),
            peak=max(Counter(ids).values(),default=0), unique=len(set(ids)))
    counts = Counter(unique=len(set(cards)), single=sum(len(genres[i])==1 for i in cards),
        match=sum(bool(hits[i]) for i in cards), kept=len(set(sql)&set(original)), size=len(sql),
        queries=v['queries'], read=v['read'], peak=max(Counter(cards).values(),default=0))
    for k in (1,3,5):
        counts[str(k)] = sum(i in sum(rows[t-k:t],[]) for t in range(k,len(rows)) for i in rows[t])
    for op in costs:
        counts.update(op)
    return dict(counts=counts, repeat=pct(n-counts['unique'],n),
                overlap=[pct(counts[str(k)],3*(len(rows)-k)) if n else None for k in (1,3,5)],
                singlePct=pct(counts['single'],n), matchPct=pct(counts['match'],n),
                keptPct=pct(counts['kept'],len(original)), peakPct=pct(counts['peak'],n), genres=by)


def main(folder, baseline):
    data = read(folder,'diversity')
    assert data == read(baseline,'diversity')
    genres = {int(k):set(v.split(',')) for k,v in data['genres'].items()}
    cases = read(folder,'p5-input')
    old = read(baseline,'p4')
    assert len(old)==13 and cases.keys()-old.keys()=={'gap','signed','none'}
    for name, ref in old.items():
        c = cases[name]
        for key in ('weights','signals','blocked'):
            assert c[key] == ref[key]
        for p, v in ref['variants'].items():
            assert dict(c['variants'][p], rows=c['variants'][p]['rows'][:20]) == v
    out = {}
    for policy in ('D','A','B','D2'):
        for mode in ('R0','R1','R2','R3','R4','R2full'):
            if policy!='D' and mode not in ('R0','R4'):
                continue
            runs = {}
            for name,c in cases.items():
                v = c['variants'][policy]
                sql = v['sql']
                assert len(set(sql))==len(sql)==(0 if name=='none' else 12)
                assert not set(sql).intersection(map(int,c['signals']))
                assert not set(sql).intersection(c['blocked'])
                if name=='explicit':
                    assert all('Drama' in genres[i] and 'Action' not in genres[i] for i in sql)
                w = {g:x for g,x in c['weights'].items() if x>0}
                rows, costs = simulate(v,w,genres,mode)
                runs[name] = dict(rows=rows)
                for t in (20,50,100):
                    m = metrics(rows[:t],costs[:t],genres,w,v,c['variants']['A']['sql'])
                    for g,d in m['genres'].items():
                        d['lossVsR0'] = sum(g in genres[i] for i in sum(v['rows'][:t],[]))-d['shown']
                    runs[name][t] = m
            out[policy+'-'+mode] = runs
            for t in (20,50,100):
                total = Counter()
                union = set()
                weak = []
                loss = 0
                for name in old:
                    m = runs[name][t]
                    total.update(m['counts'])
                    union.update(sum(runs[name]['rows'][:t],[]))
                    w = cases[name]['weights']
                    for g,d in m['genres'].items():
                        if w[g]==max(w.values()):
                            loss += d['lossVsR0']
                        elif name!='explicit':
                            weak.append(d)
                assert len(weak)==8 and total['match']==39*t
                summary = dict(total, union=len(union), repeat=pct(39*t-total['unique'],39*t),
                    overlap=[pct(total[str(k)],39*(t-k)) for k in (1,3,5)],
                    missed=sum(not d['shown'] for d in weak), strongLoss=loss)
                runs['total'+str(t)] = summary
                if t==20 or policy=='D':
                    print(policy,mode,t,*[summary[k] for k in ('union','unique','repeat','overlap','missed','strongLoss','single','scores','pairs')],runs['B-CA'][t]['genres']['Action']['shown'])
    (Path(folder)/'p5.json').write_text(json.dumps(out,indent=1),encoding='utf8')


if __name__ == '__main__':
    main(*sys.argv[1:])
