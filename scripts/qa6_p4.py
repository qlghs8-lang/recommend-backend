"""Run after check_chat_streams.py --p4. Arguments: P4 directory, independent P3 directory."""
from collections import Counter
import json
from pathlib import Path
import sys
from qa6_diversity import pct


def read(folder, name):
    return json.loads((Path(folder) / (name + '.json')).read_text(encoding='utf8'))


def evaluate(folder, baseline):
    data = read(folder, 'diversity')
    assert data == read(baseline, 'diversity')
    cases = read(folder, 'p4')
    genres = {int(i): set(g.split(',')) for i, g in data['genres'].items()}
    original = {k for k, v in data['cases'].items() if 'sql' in v}
    assert len(original) == 9 and set(cases) == original | {'few', 'negative', 'three', 'explicit'}
    for policy in 'ABCD':
        totals = Counter()
        union = set()
        for name, case in cases.items():
            base = case['variants']['A']
            v = case['variants'][policy]
            sql, rows = v['sql'], v['rows']
            cards = sum(rows, [])
            w = case['weights']
            if name in original:
                ref = data['cases'][name]
                assert all(base[k] == ref[k] for k in ('sql', 'rows', 'bands'))
                assert w == ref['weights'] and case['signals'] == ref['signals']
            assert len(rows) == 20 and all(len(set(row)) == len(row) == 3 for row in rows)
            assert set(cards) <= set(sql) and len(set(sql)) == len(sql) <= 12
            assert not set(sql).intersection(map(int, case['signals']))
            assert not set(sql).intersection(case['blocked'])
            if name == 'explicit':
                assert all('Drama' in genres[i] and 'Action' not in genres[i] for i in sql)
            assert [min(max(w.values()), sum(w.get(g, 0) for g in genres[i])) for i in sql] == v['bands']
            positive = {g for g in w if w[g] > 0}
            weak = {g for g in positive if w[g] < max(w.values())}
            def counts(ids):
                return {g: sum(g in genres[i] for i in ids) for g in sorted(positive)}
            def overlap(k):
                return sum(i in set().union(*rows[t-k:t]) for t in range(k, 20) for i in rows[t])
            pool, shown = counts(sql), counts(cards)
            m = Counter(unique=len(set(cards)), prev=overlap(1), last3=overlap(3), last5=overlap(5),
                        match=sum(bool(genres[i] & positive) for i in cards),
                        single=sum(len(genres[i]) == 1 for i in cards),
                        kept=len(set(sql) & set(base['sql'])), size=len(sql),
                        queries=v['queries'], read=v['read'], weak=len(weak),
                        missingSQL=sum(not pool[g] for g in weak), missingShown=sum(not shown[g] for g in weak))
            union.update(cards)
            totals.update(m)
            print(policy, name, pool, shown, dict(m), dict(Counter('+'.join(sorted(genres[i])) for i in cards)))
            if name == 'few' and policy == 'C':
                assert pool['Horror'] == 3
            if name in ('B-CA', 'B-AC'):
                g, = weak
                assert pool[g] == dict(A=0, B=2, C=5, D=1)[policy] and shown[g] == 0
        n = len(cases)
        print(policy, 'TOTAL', dict(totals), 'union', len(union), 'repeat', pct(n*60-totals['unique'], n*60),
              'overlap', [pct(totals[key], n*den) for key, den in zip(('prev','last3','last5'), (57,51,45))])


if __name__ == '__main__':
    evaluate(*sys.argv[1:])
