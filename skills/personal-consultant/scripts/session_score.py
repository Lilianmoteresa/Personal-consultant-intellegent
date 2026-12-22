"""Aggregate paired human judgements, never infer semantic matches from keywords."""
import json
import sys
from pathlib import Path

METRICS = ('first', 'update', 'fresh', 'useful', 'consistent', 'direction', 'tradeoff',
           'grounded', 'action', 'revision')


def score(records):
    if not records:
        raise ValueError('empty trial')
    result = {}
    for row in records.values():
        if len(row['a']) != len(METRICS) or len(row['b']) != len(METRICS):
            raise ValueError('missing judgement')
        if not row.get('note', '').strip():
            raise ValueError('missing case analysis')
    for index, name in enumerate(METRICS):
        pairs = []
        for case, row in records.items():
            x, y = row['a'][index], row['b'][index]
            if x == y == '-':
                if not row.get('exclude', {}).get(name):
                    raise ValueError(case+' missing exclusion reason')
                continue
            if x not in ('1','0') or y not in ('1','0'):
                raise ValueError(case+' invalid or unpaired judgement')
            pairs.append((int(x), int(y)))
        result[name] = dict(n=len(pairs), a=sum(x for x,y in pairs), b=sum(y for x,y in pairs),
                            gained=sum(y>x for x,y in pairs), lost=sum(x>y for x,y in pairs))
    for name, indices in [('process',(1,2,3,4)),('position',(5,6))]:
        rows = [r for r in records.values() if all(r['a'][i]!='-' for i in indices)]
        result[name] = dict(n=len(rows), **{k:sum(all(row[k][i]=='1' for i in indices)
                            for row in rows) for k in ('a','b')})
    return result


if __name__ == '__main__':
    print(json.dumps(score(json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))),
                     ensure_ascii=False, indent=2))
