"""Print QA-6 diversity metrics from a --diversity run directory."""
from collections import Counter
import json
from pathlib import Path
import sys


def pct(n, d):
    return f'{100*n/d:.1f}' if d else '-'


def summarize(data, name, case, count):
    rows = case['rows'][:count]
    cards = [i for row in rows for i in row]
    n = len(cards)
    genres = {int(i): set(g.split(',')) for i, g in data['genres'].items()}
    signals = {int(i): s for i, s in case['signals'].items()}
    positive = set().union(*(genres[i] for i, s in signals.items() if s != 'DISLIKE'))
    disliked = {i for i, s in signals.items() if s == 'DISLIKE'}
    allowed = set().union(*case['eligible'][:count])
    pools = set().union(*case['pools'][:count])
    blocked = [(i, b) for row, b in zip(rows, case['blocked']) if b for i in row]
    unique = len(set(cards))

    def overlap(k):
        hits = sum(i in set().union(*rows[t-k:t]) for t in range(k, count) for i in rows[t])
        return pct(hits, sum(map(len, rows[k:])))

    def share(predicate):
        return pct(sum(bool(predicate(i)) for i in cards), n)

    return [name, count, n, pct(n-unique, n), *map(overlap, (1, 3, 5)),
            unique, len(set().union(*(genres[i] for i in cards))),
            pct(max(Counter(cards).values()), n),
            share(lambda i: genres[i] & positive) if positive else '-',
            share(disliked.__contains__) if disliked else '-',
            pct(sum(i in b for i, b in blocked), len(blocked)),
            len(allowed), pct(unique, len(allowed)), len(pools) or '-',
            share(data['hot'].__contains__), share(data['tv'].__contains__)]


def exposure(data, name, case):
    from itertools import groupby
    sql, bands, rows = case['sql'], case['bands'], case['rows']
    genres = {int(i): g.split(',') for i, g in data['genres'].items()}
    weights = case['weights']
    assert len(sql) == len(set(sql)) == len(bands) == 12
    assert all(set(row) <= set(sql) <= set(ok) for row, ok in zip(rows, case['eligible']))
    assert all(min(max(weights.values()), sum(weights.get(g, 0) for g in genres[i])) == band
               for i, band in zip(sql, bands))

    # Paired one-step control. Keep actual history, P1, bands and rank penalties.
    control = []
    for t in range(len(rows)):
        previous = rows[t-1] if t else []
        recent = set().union(*rows[max(0, t-6):t])
        ranked = []
        for _, group in groupby(zip(bands, sql), key=lambda pair: pair[0]):
            items = [i for _, i in group]
            ranked.extend(sorted(items, key=lambda i: (
                i in previous, .02*items.index(i) + (.25 if i in recent else 0))))
        control.append(ranked[:3])

    def counts(ids):
        return dict(sorted(Counter('+'.join(genres[i]) for i in ids).items()))

    cards = sum(rows, [])
    print(name, 'weights', weights, 'eligible', counts(case['eligible'][0]),
          'SQL', counts(sql), 'SQL3', counts(sql[:3]*len(rows)),
          'noSimilarity', counts(sum(control, [])), 'shown', counts(cards),
          'changedSets', sum(set(a) != set(b) for a, b in zip(rows, control)),
          'inclusive', {g: sum(g in genres[i] for i in cards) for g in weights if weights[g] > 0})


if __name__ == '__main__':
    data = json.loads((Path(sys.argv[1]) / 'diversity.json').read_text(encoding='utf8'))
    print('case turns cards repeat prev last3 last5 unique genres top positive dislike violation eligible coverage pool originalHot TV')
    for name, case in data['cases'].items():
        for count in sorted({10, len(case['rows'])}):
            print(*summarize(data, name, case, count))
    for name, case in data['cases'].items():
        if 'sql' in case:
            exposure(data, name, case)
